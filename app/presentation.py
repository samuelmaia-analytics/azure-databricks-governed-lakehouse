"""Presentation-only labels and formatters for the dashboard UI."""

EVAL_SET_LABELS = {
    "prior": "Histórico",
    "train": "Treino",
    "test": "Teste",
}

EVAL_SET_ORDER = ("prior", "train", "test")

PUBLICATION_STATUS_LABELS = {
    "APPROVED": "Aprovado",
    "NEEDS_REVIEW": "Em revisão",
    "BLOCKED": "Bloqueado",
}

RUNTIME_LABELS = {
    "LOCAL": "Local",
    "DATABRICKS": "Azure Databricks",
}

DEPARTMENT_LABELS = {
    "frozen": "Congelados",
    "other": "Outros",
    "bakery": "Padaria",
    "produce": "Hortifrúti",
    "alcohol": "Bebidas alcoólicas",
    "international": "Produtos internacionais",
    "beverages": "Bebidas",
    "pets": "Animais de estimação",
    "dry goods pasta": "Alimentos secos e massas",
    "bulk": "Produtos a granel",
    "personal care": "Cuidados pessoais",
    "meat seafood": "Carnes e frutos do mar",
    "pantry": "Despensa",
    "breakfast": "Café da manhã",
    "canned goods": "Enlatados",
    "dairy eggs": "Laticínios e ovos",
    "household": "Itens para o lar",
    "babies": "Bebês",
    "snacks": "Lanches",
    "deli": "Frios e delicatessen",
    "missing": "Não informado",
}

COLUMN_LABELS = {
    "eval_set": "Conjunto de avaliação",
    "count": "Pedidos",
    "order_hour_of_day": "Hora do pedido",
    "product_id": "ID do produto",
    "product_name": "Produto",
    "orders": "Pedidos",
    "department": "Departamento",
    "item_occurrences": "Ocorrências",
    "users": "Usuários",
    "avg_orders_observed": "Média de pedidos",
    "avg_total_items": "Média de itens",
    "avg_reorder_rate": "Taxa média de recompra",
}


def eval_set_label(value):
    """Translate a source coverage value without changing its internal representation."""
    return EVAL_SET_LABELS.get(value, value)


def publication_status_label(value):
    """Translate known Publication Gate states and preserve unknown states visibly."""
    normalized = str(value).strip().upper().replace(" ", "_")
    return PUBLICATION_STATUS_LABELS.get(normalized, value)


def runtime_label(value):
    """Translate the execution environment for display."""
    return RUNTIME_LABELS.get(str(value).strip().upper(), value)


def department_label(value):
    """Translate verified Instacart department values for display."""
    if value is None:
        return "Não informado"
    return DEPARTMENT_LABELS.get(value, value)


def sort_eval_sets(values):
    """Keep the source coverage in its semantic prior/train/test order."""
    order = {value: index for index, value in enumerate(EVAL_SET_ORDER)}
    return sorted(values, key=lambda value: (order.get(value, len(order)), value))


def format_integer(value):
    return "Sem dados" if value is None else f"{int(value):,}".replace(",", ".")


def format_decimal(value):
    if value is None:
        return "Sem dados"
    formatted = f"{value:,.2f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def format_percentage(value):
    if value is None:
        return "Sem dados"
    # value is a fraction (0-1 range), convert to percentage
    # Using .2% format which multiplies by 100 and adds %
    formatted = f"{value:.2%}".replace(".", ",")
    return formatted


def format_hour(value):
    return "Sem dados" if value is None else f"{int(value):02d}:00"
