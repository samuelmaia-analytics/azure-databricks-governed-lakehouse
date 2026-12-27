# Databricks notebook source
# MAGIC %md
# MAGIC # Validação do pipeline no Databricks
# MAGIC
# MAGIC Executa Bronze, Silver e Gold com dados sintéticos e confere o resultado.
# MAGIC
# MAGIC 1. Crie uma pasta Git com o repositório na sua pasta de usuário.
# MAGIC 2. Importe este notebook, conecte ao compute e use **Run all**.
# MAGIC 3. Copie o JSON da última célula ou a mensagem de erro.
# MAGIC
# MAGIC Cria um volume chamado `lakehouse_validacao` no catálogo e schema atuais e grava só nele.

# COMMAND ----------

# ruff: noqa: E402
# 1. Localiza o código do projeto
import csv
import glob
import json
import os
import platform
import sys

sys.dont_write_bytecode = True
spark = globals()["spark"]  # sessão fornecida pelo Databricks

user = spark.sql("SELECT current_user()").first()[0]
candidates = [os.getcwd(), os.path.dirname(os.getcwd())]
candidates += glob.glob(f"/Workspace/Users/{user}/*")
project = next((p for p in candidates if os.path.isfile(f"{p}/src/demo_data.py")), None)
if project is None:
    raise FileNotFoundError(
        "Projeto não encontrado. Crie a pasta Git na sua pasta de usuário e "
        "use uma branch que tenha src/demo_data.py."
    )
if project not in sys.path:
    sys.path.insert(0, project)
print("Projeto encontrado")

# COMMAND ----------

# 2. Cria o volume da validação
from src.common.runtime import RuntimeConfig, RuntimeEnv

RUNTIME = RuntimeEnv.DATABRICKS
catalog, schema = spark.sql("SELECT current_catalog(), current_schema()").first()
spark.sql(f"CREATE VOLUME IF NOT EXISTS `{catalog}`.`{schema}`.lakehouse_validacao")
BASE = f"/Volumes/{catalog}/{schema}/lakehouse_validacao"
print(BASE)

# COMMAND ----------

# 3. Gera os seis CSVs sintéticos (seed fixa, sem dados do Instacart)
from src.bronze.ingest import DATASETS
from src.demo_data import generate_demo_aggregates

demo = generate_demo_aggregates()
origin = {order["order_id"]: order["eval_set"] for order in demo["orders_snapshot"]}
items = demo["items_snapshot"]
sources = {
    "orders": demo["orders_snapshot"],
    "products": demo["products_snapshot"],
    "aisles": demo["aisles_snapshot"],
    "departments": demo["departments_snapshot"],
    "order_products_prior": [i for i in items if origin[i["order_id"]] == "prior"],
    "order_products_train": [i for i in items if origin[i["order_id"]] == "train"],
}


def make_config(name):
    layers = ("raw", "bronze", "silver", "gold", "quarantine", "history")
    return RuntimeConfig(runtime=RUNTIME, **{x: f"{BASE}/{name}/{x}" for x in layers})


def write_sources(config, rows_by_dataset):
    os.makedirs(config.raw, exist_ok=True)
    for name, dataset in DATASETS.items():
        with open(f"{config.raw}/{dataset.filename}", "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, dataset.schema.fieldNames(), extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows_by_dataset[name])


valid = make_config("valido")
write_sources(valid, sources)
print({name: len(rows) for name, rows in sources.items()})

# COMMAND ----------

# 4. Executa o pipeline duas vezes: a segunda confere que repetir não duplica linhas
from src.pipelines.run import PipelineFailure, run_pipeline


def execute(config):
    try:
        return run_pipeline("full", config=config, spark=spark)
    except PipelineFailure as failure:
        print(json.dumps(failure.report, ensure_ascii=False, indent=2))
        raise


first = execute(valid)
second = execute(valid)
print(json.dumps(second, ensure_ascii=False, indent=2))

# COMMAND ----------

# 5. Confere a Gold gravada com totais calculados fora do Spark
from pyspark.sql import functions as F


def gold(name):
    return spark.read.format("delta").load(valid.dataset("gold", name))


totals = gold("gold_fact_order_items").agg(F.count("*"), F.sum("reordered")).first()
found = {
    "itens": totals[0],
    "recompras": totals[1],
    "pedidos": gold("gold_fact_orders").count(),
    "produtos": gold("gold_dim_product").count(),
    "usuarios": gold("gold_user_behavior").select("user_id").distinct().count(),
}
expected = {
    "itens": len(items),
    "recompras": sum(i["reordered"] for i in items),
    "pedidos": len(demo["orders_snapshot"]),
    "produtos": len(demo["products_snapshot"]),
    "usuarios": len({o["user_id"] for o in demo["orders_snapshot"]}),
}
print({"encontrado": found, "esperado": expected})

# COMMAND ----------

# 6. Segue a origem da Gold até os arquivos, a partir do histórico das tabelas
from src.pipelines.trace import format_trace, trace_table

origin_tree = trace_table(spark, valid, "gold.gold_fact_orders")
print(format_trace(origin_tree))
files = {
    raw["file"]
    for silver in origin_tree.get("inputs", [])
    for bronze in silver.get("inputs", [])
    for raw in bronze.get("inputs", [])
}
lineage_ok = origin_tree.get("run_id") == second["run_id"] and files == {
    DATASETS[name].filename for name in ("orders", "order_products_prior", "order_products_train")
}

# COMMAND ----------

# 7. Repete um item de propósito: o Gate deve recusar e nada pode chegar à Silver
invalid = make_config("invalido")
damaged = {**sources, "order_products_prior": [*sources["order_products_prior"], items[0]]}
write_sources(invalid, damaged)
try:
    run_pipeline("full", config=invalid, spark=spark)
    refusal = {"recusado": False}
except PipelineFailure as failure:
    refusal = {
        "recusado": failure.report["failed_stage"] == "silver" and "gates" in failure.report,
        "etapa": failure.report["failed_stage"],
        "erro": failure.report["error_type"],
        "gates": failure.report.get("gates"),
        "silver_gravada": os.path.exists(invalid.silver),
        "gold_gravada": os.path.exists(invalid.gold),
    }
print(json.dumps(refusal, ensure_ascii=False, indent=2))

# COMMAND ----------

# 8. Troca o lote de uma tabela Bronze: a Silver deve recusar a mistura
from src.bronze.ingest import ingest_dataset

mixed = make_config("lotes")
write_sources(mixed, sources)
run_pipeline("bronze", config=mixed, spark=spark)
ingest_dataset(spark, "orders", mixed.raw, mixed.bronze, "outro-lote")
try:
    run_pipeline("silver", config=mixed, spark=spark)
    mixed_refused = False
except PipelineFailure as failure:
    mixed_refused = failure.report["error_type"] == "MixedBatches"
mixed_refused = mixed_refused and not os.path.exists(mixed.silver)
print({"lotes_misturados_recusados": mixed_refused})

# COMMAND ----------

# 9. Troca a execução de uma tabela Silver: a Gold deve recusar a mistura
from src.bronze.ingest import write_delta
from src.common.lineage import commit_metadata

runs = make_config("execucoes")
write_sources(runs, sources)
run_pipeline("bronze", config=runs, spark=spark)
run_pipeline("silver", config=runs, spark=spark)
silver_orders = runs.dataset("silver", "orders")
write_delta(
    spark.read.format("delta").load(silver_orders),
    silver_orders,
    commit_metadata("outra-execucao", {"bronze.orders": 0}),
)
try:
    run_pipeline("gold", config=runs, spark=spark)
    runs_refused = False
except PipelineFailure as failure:
    runs_refused = failure.report["error_type"] == "MixedRuns"
runs_refused = runs_refused and not os.path.exists(runs.gold)
print({"execucoes_misturadas_recusadas": runs_refused})

# COMMAND ----------

# 10. Confere o histórico: duas execuções aprovadas e uma recusada, com os horários
from src.pipelines.history import history_path


def recorded_runs(config):
    frame = spark.read.format("delta").load(history_path(config)).orderBy("started_at")
    return [(row["run_id"], row["status"], row["error_category"]) for row in frame.collect()]


history_ok = recorded_runs(valid) == [
    (first["run_id"], "SUCCESS", None),
    (second["run_id"], "SUCCESS", None),
] and [run[1:] for run in recorded_runs(invalid)] == [("FAILED", "GATE_REJECTED")]
print({"segundos_por_etapa": {k: v["seconds"] for k, v in second["timings"].items()}})
print({"linhas_da_bronze": second["stages"]["bronze"]["rows"], "historico": history_ok})

# COMMAND ----------

# 11. Resultado para copiar
checks = {
    "pipeline_completo": first["status"] == second["status"] == "SUCCESS",
    "repeticao_sem_duplicar": first["stages"]["gold"] == second["stages"]["gold"],
    "totais_da_gold": found == expected,
    "gate_recusa_repetidos": refusal["recusado"]
    and not refusal["silver_gravada"]
    and not refusal["gold_gravada"],
    "origem_ate_os_arquivos": lineage_ok,
    "lotes_misturados_recusados": mixed_refused,
    "execucoes_misturadas_recusadas": runs_refused,
    "historico_das_execucoes": history_ok,
}
result = {
    "resultado": "APROVADO" if all(checks.values()) else "REPROVADO",
    "verificacoes": checks,
    "totais": found,
    "spark": spark.version,
    "python": platform.python_version(),
    "runtime": os.environ.get("DATABRICKS_RUNTIME_VERSION", "não informado"),
}
print(json.dumps(result, ensure_ascii=False, indent=2))
if not all(checks.values()):
    raise AssertionError("A validação encontrou divergências; veja o JSON acima.")
