from app.presentation import (
    department_label,
    eval_set_label,
    format_decimal,
    format_hour,
    format_integer,
    format_percentage,
    publication_status_label,
    runtime_label,
    sort_eval_sets,
)


def test_translates_ui_categories_without_changing_unknown_values():
    assert eval_set_label("prior") == "Histórico"
    assert department_label("dairy eggs") == "Laticínios e ovos"
    assert publication_status_label("NEEDS_REVIEW") == "Em revisão"
    assert runtime_label("LOCAL") == "Local"
    assert publication_status_label("CUSTOM") == "CUSTOM"


def test_preserves_semantic_eval_set_order():
    assert sort_eval_sets(["test", "prior", "train"]) == ["prior", "train", "test"]


def test_formats_numbers_and_missing_values_for_pt_br():
    assert format_integer(12500) == "12.500"
    assert format_decimal(12500.75) == "12.500,75"
    assert format_percentage(0.243) == "24,30%"
    assert format_hour(8) == "08:00"
    assert format_decimal(None) == "Sem dados"
