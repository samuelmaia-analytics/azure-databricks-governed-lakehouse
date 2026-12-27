"""Testes dos indicadores: Gold sintética em qualquer clone e totais reais só localmente."""

import warnings
from pathlib import Path

import pytest

from src.common.paths import to_spark_path
from src.common.runtime import RuntimeConfig
from src.indicators import IndicatorsLayer

# Cinco pedidos de três usuários. O pedido 4 (test) não tem itens conhecidos.
ORDERS = [(1, 1, "prior"), (2, 1, "train"), (3, 2, "prior"), (4, 2, "test"), (5, 3, "prior")]
ORDERS_SCHEMA = "order_id INT, user_id INT, eval_set STRING"

# Nove itens: 2 no pedido 1, 3 no pedido 2, 1 no pedido 3 e 3 no pedido 5.
# A Gold real rejeita "reordered" nulo; o nulo daqui testa só o indicador.
ITEMS = [
    (1, 10, "prior", 0),
    (1, 20, "prior", 0),
    (2, 10, "train", 1),
    (2, 20, "train", 1),
    (2, 30, "train", 0),
    (3, 10, "prior", 0),
    (5, 10, "prior", 0),
    (5, 20, "prior", 0),
    (5, 30, "prior", None),
]
ITEMS_SCHEMA = "order_id INT, product_id INT, eval_set STRING, reordered INT"

# Quatro produtos; o 40 nunca foi vendido e não tem nome.
PRODUCTS = [(10, "A"), (20, "B"), (30, "C"), (40, None)]
PRODUCTS_SCHEMA = "product_id INT, product_name STRING"

# Uma linha por usuário e conjunto, mais uma linha sem usuário.
USERS = [(1, "prior"), (1, "train"), (2, "prior"), (2, "test"), (3, "prior"), (None, "prior")]
USERS_SCHEMA = "user_id INT, eval_set STRING"

# Valores calculados à mão a partir das listas acima.
EXPECTED = {
    "total_orders": 5,  # pedidos 1, 2, 3, 4 e 5
    "total_items": 9,  # 2 + 3 + 1 + 3
    "distinct_users": 3,  # usuários 1, 2 e 3; a linha nula não conta
    "distinct_products": 4,  # inclui o produto sem venda
    # 2 recomprados / 9 itens = 22,22%. O nulo fica no denominador; sem ele seria 2/8 = 25%.
    "reorder_rate": 22.2222,
    # 9 itens / 4 pedidos com itens = 2,25. O pedido 4 não entra; com ele seria 9/5 = 1,8.
    "avg_items_per_order": 2.25,
    "coverage_by_eval_set": 9,  # prior 2 + 1 + 3 = 6; train 3; test 0
    # Usuários 1 e 2 têm dois pedidos: 2/3 = 66,67%.
    "repurchase_rate": 66.6667,
}


def write_gold(spark, base: Path, orders=ORDERS, items=ITEMS) -> None:
    for name, rows, schema in (
        ("gold_fact_orders", orders, ORDERS_SCHEMA),
        ("gold_fact_order_items", items, ITEMS_SCHEMA),
        ("gold_dim_product", PRODUCTS, PRODUCTS_SCHEMA),
        ("gold_user_behavior", USERS, USERS_SCHEMA),
    ):
        path = to_spark_path(base / "gold" / name)
        spark.createDataFrame(rows, schema).coalesce(1).write.format("delta").save(path)


def load_layer(spark, base: Path) -> tuple[IndicatorsLayer, bool]:
    """O carregador lê os caminhos do ambiente, por isso a base é definida aqui."""
    layer = IndicatorsLayer()
    layer.spark = spark
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RUNTIME_ENV", "LOCAL")
        patch.setenv("DATA_BASE_PATH", str(base))
        patch.delenv("GOLD_PATH", raising=False)
        loaded = layer.load_gold_tables(str(base / "gold"))
    return layer, loaded


@pytest.fixture(scope="module")
def synthetic_layer(spark, tmp_path_factory):
    base = tmp_path_factory.mktemp("indicators")
    write_gold(spark, base)
    layer, loaded = load_layer(spark, base)
    assert loaded, "Failed to load synthetic Gold tables"
    return layer


@pytest.mark.parametrize("name", EXPECTED)
def test_indicator_matches_manual_calculation(synthetic_layer, name):
    indicator = getattr(synthetic_layer, f"indicator_{name}")()
    assert indicator is not None
    assert indicator.name == name
    assert indicator.value == pytest.approx(EXPECTED[name], abs=1e-4)


def test_compute_all_returns_every_indicator(synthetic_layer):
    indicators = synthetic_layer.compute_all()
    assert {name: item.value for name, item in indicators.items()} == pytest.approx(
        EXPECTED, abs=1e-4
    )


def test_indicators_without_denominator(spark, tmp_path):
    """Sem pedidos nem itens, taxas e média não existem: ausência não vira zero (README)."""
    write_gold(spark, tmp_path, orders=[], items=[])
    layer, loaded = load_layer(spark, tmp_path)
    assert loaded
    ratios = {"reorder_rate", "repurchase_rate", "avg_items_per_order"}
    assert all(getattr(layer, f"indicator_{name}")() is None for name in ratios)
    # As contagens continuam conhecidas: zero pedidos é um valor, não uma ausência.
    computed = layer.compute_all()
    assert ratios.isdisjoint(computed)
    assert computed["total_orders"].value == 0


def gold_exists(gold: Path) -> bool:
    """Qualquer conteúdo além do .gitkeep conta como Gold existente, mesmo incompleta."""
    return gold.is_dir() and any(entry.name != ".gitkeep" for entry in gold.iterdir())


def test_only_missing_gold_is_skipped(spark, tmp_path):
    gold = tmp_path / "gold"
    assert not gold_exists(gold)
    gold.mkdir()
    (gold / ".gitkeep").touch()
    assert not gold_exists(gold)

    # Pasta de tabela sem dados: existe, mas é ilegível, então o carregamento falha.
    (gold / "gold_fact_orders").mkdir()
    assert gold_exists(gold)
    assert load_layer(spark, tmp_path)[1] is False


@pytest.fixture(scope="module")
def real_layer(spark):
    """Gold completa do Instacart, que não é versionada."""
    gold = RuntimeConfig.from_env().gold
    if not gold_exists(Path(gold)):
        reason = "Gold real do Instacart ausente: totais reais conferidos só localmente"
        warnings.warn(reason, stacklevel=1)  # visível também com pytest -q
        pytest.skip(reason)
    layer = IndicatorsLayer()
    layer.spark = spark
    assert layer.load_gold_tables(gold), "Gold real incompleta ou ilegível"
    yield layer
    for frame in (layer.orders_df, layer.items_df, layer.products_df, layer.users_df):
        frame.unpersist()


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("total_orders", 3421083),
        ("total_items", 33819106),
        ("distinct_users", 206209),
        ("distinct_products", 49688),
        ("repurchase_rate", 100.0),  # todos os usuários do Instacart têm mais de um pedido
    ],
)
def test_real_gold_totals(real_layer, name, expected):
    indicator = getattr(real_layer, f"indicator_{name}")()
    assert indicator is not None
    assert indicator.name == name
    assert indicator.value == expected


@pytest.mark.parametrize(
    ("name", "low", "high"), [("reorder_rate", 55, 65), ("avg_items_per_order", 9, 11)]
)
def test_real_gold_rates(real_layer, name, low, high):
    indicator = getattr(real_layer, f"indicator_{name}")()
    assert indicator is not None
    assert indicator.name == name
    assert low < indicator.value < high


def test_real_gold_compute_all(real_layer):
    indicators = real_layer.compute_all()
    assert len(indicators) >= 7
    assert all(indicator.value >= 0 for indicator in indicators.values())
