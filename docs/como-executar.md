# Como executar

**Português** · [English](how-to-run.md) · [Voltar ao projeto](../README.md)

## Preparar o ambiente

Requisitos: Python 3.11 e Java 17, com `JAVA_HOME` configurado. Em PowerShell, na raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

No Windows, o Spark também precisa dos utilitários Hadoop (`winutils.exe` e `hadoop.dll`), aqui em `C:\hadoop\bin`:

```powershell
$env:HADOOP_HOME = "C:\hadoop"
$env:PATH = "C:\hadoop\bin;$env:PATH"
```

Informe também ao Spark qual Python usar. Sem isso, parte dos testes falha com `Python worker failed to connect back`:

```powershell
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
$env:PYSPARK_PYTHON = "python"
```

O dashboard com dados sintéticos só precisa do Python. Java e Hadoop são para os testes e o pipeline.

## Abrir o dashboard

Com dados sintéticos:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

## Rodar os testes

Lint e testes, sem a base real:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/playwright
```

Para testar sem consultar o Maven, informe em `LAKEHOUSE_TEST_DELTA_JARS` os caminhos dos JARs do Delta, separados por vírgula. Os testes de navegador precisam de `pytest-playwright`, do Chromium e do dashboard aberto na porta 8504:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/playwright/test_pages_simple.py --browser chromium
```

## Rodar o pipeline completo

É preciso já ter a base do Instacart, porque ela não é distribuída aqui. Copie os seis CSVs para `data/raw/` e use 8 GiB de memória, porque a configuração padrão falhou na Silver. Sem as duas variáveis de caminho, o comando substitui as tabelas de `data/`:

```powershell
$env:PYSPARK_SUBMIT_ARGS = "--driver-memory 8g pyspark-shell"
$env:DATA_BASE_PATH = "F:/lakehouse-instacart"
$env:RAW_PATH = "data/raw"
.\.venv\Scripts\python.exe -c "from src.common.spark import get_spark_session; from src.pipelines.run import run_pipeline; spark = get_spark_session('Instacart'); spark.conf.set('spark.sql.shuffle.partitions', '64'); print(run_pipeline('full', spark=spark)); spark.stop()"
```

## Repetir no Databricks

Para repetir no Databricks, siga o [passo a passo](databricks_execution.md#como-repetir).

## Regras de uso da base do Instacart

Resumo dos [termos de 15/05/2017](https://gist.github.com/jeremystan/582eba13d6ee27ed465c43dc78934700), lidos em 27/12/2026 em uma cópia no GitHub. A página oficial não abriu (erro 404). A página da competição no Kaggle também não abria em 01/01/2027, e as regras da competição não foram lidas.

| Tema | O que os termos dizem | Como o projeto trata |
|---|---|---|
| Finalidade | Só uso não comercial | Projeto pessoal de estudo |
| Repasse | Proibido fornecer a base a terceiros | CSVs e tabelas ficam fora do GitHub e da nuvem |
| Identificação | Proibido tentar identificar pessoas | O projeto não faz isso |
| Publicar resultados | Não é mencionado | Ficam só contagens e indicadores de validação já publicados; novos resultados dependem de autorização do Instacart |
