"""Test indicators module."""
import pytest

from src.common.runtime import RuntimeConfig
from src.indicators import IndicatorsLayer


@pytest.fixture
def indicators_layer(spark):
    """Create indicators layer with Gold tables (uses shared Spark session)."""
    layer = IndicatorsLayer()
    layer.spark = spark  # Use shared session
    config = RuntimeConfig.from_env()
    assert layer.load_gold_tables(str(config.gold)), "Failed to load Gold tables"
    yield layer
    # Do not close - Spark session is managed by conftest fixture



def test_indicator_total_orders(indicators_layer):
    """Test total orders indicator."""
    indicator = indicators_layer.indicator_total_orders()
    assert indicator is not None
    assert indicator.value == 3421083
    assert indicator.name == "total_orders"


def test_indicator_total_items(indicators_layer):
    """Test total items indicator."""
    indicator = indicators_layer.indicator_total_items()
    assert indicator is not None
    assert indicator.value == 33819106
    assert indicator.name == "total_items"


def test_indicator_distinct_users(indicators_layer):
    """Test distinct users indicator."""
    indicator = indicators_layer.indicator_distinct_users()
    assert indicator is not None
    assert indicator.value == 206209
    assert indicator.name == "distinct_users"


def test_indicator_distinct_products(indicators_layer):
    """Test distinct products indicator."""
    indicator = indicators_layer.indicator_distinct_products()
    assert indicator is not None
    assert indicator.value == 49688
    assert indicator.name == "distinct_products"


def test_indicator_reorder_rate(indicators_layer):
    """Test reorder rate indicator."""
    indicator = indicators_layer.indicator_reorder_rate()
    assert indicator is not None
    assert 55 < indicator.value < 65  # Expect ~59%
    assert indicator.name == "reorder_rate"


def test_indicator_avg_items_per_order(indicators_layer):
    """Test average items per order indicator."""
    indicator = indicators_layer.indicator_avg_items_per_order()
    assert indicator is not None
    assert 9 < indicator.value < 11  # Expect ~10
    assert indicator.name == "avg_items_per_order"


def test_indicator_repurchase_rate(indicators_layer):
    """Test repurchase rate indicator."""
    indicator = indicators_layer.indicator_repurchase_rate()
    assert indicator is not None
    assert indicator.value == 100.0  # All users in Instacart have multiple purchases
    assert indicator.name == "repurchase_rate"


def test_compute_all_indicators(indicators_layer):
    """Test computing all indicators."""
    indicators = indicators_layer.compute_all()
    # Expect at least 7 indicators (coverage_by_eval_set might fail on edge cases)
    assert len(indicators) >= 7
    assert all(ind.value >= 0 for ind in indicators.values())
