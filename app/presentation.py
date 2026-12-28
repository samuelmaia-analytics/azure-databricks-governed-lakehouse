"""Presentation-only labels and formatters for the dashboard UI."""

import re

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


def format_number(value, lang="pt_BR", decimals=0):
    """1.234,5 em português e 1,234.5 em inglês."""
    formatted = f"{value:,.{decimals}f}"
    if lang == "pt_BR":
        formatted = formatted.replace(",", "_").replace(".", ",").replace("_", ".")
    return formatted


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


# Pares (português, inglês) dos nomes usados pelos dados e pelas verificações.
DATASETS = {
    "orders": ("Pedidos", "Orders"),
    "products": ("Produtos", "Products"),
    "aisles": ("Corredores", "Aisles"),
    "departments": ("Departamentos", "Departments"),
    "order_products_prior": ("Itens do histórico", "Prior order items"),
    "order_products_train": ("Itens de treino", "Train order items"),
}

VERIFICATIONS = {
    "order_id_not_null": ("Pedido preenchido", "Order ID is present"),
    "order_id_positive": ("Pedido com ID positivo", "Order ID is positive"),
    "user_id_not_null": ("Usuário preenchido", "User ID is present"),
    "user_id_positive": ("Usuário com ID positivo", "User ID is positive"),
    "eval_set_allowed": ("Conjunto prior, train ou test", "Set is prior, train or test"),
    "order_number_min": ("Número do pedido a partir de 1", "Order number starts at 1"),
    "order_dow_range": ("Dia da semana entre 0 e 6", "Day of week from 0 to 6"),
    "order_hour_range": ("Hora entre 0 e 23", "Hour from 0 to 23"),
    "days_since_prior_order_nonnegative": (
        "Intervalo ausente ou a partir de 0",
        "Interval missing or at least 0",
    ),
    "product_id_not_null": ("Produto preenchido", "Product ID is present"),
    "product_id_positive": ("Produto com ID positivo", "Product ID is positive"),
    "product_name_not_null": ("Nome do produto preenchido", "Product name is present"),
    "product_name_not_blank": ("Nome do produto não vazio", "Product name is not blank"),
    "aisle_id_not_null": ("Corredor preenchido", "Aisle ID is present"),
    "aisle_id_positive": ("Corredor com ID positivo", "Aisle ID is positive"),
    "aisle_not_null": ("Nome do corredor preenchido", "Aisle name is present"),
    "aisle_not_blank": ("Nome do corredor não vazio", "Aisle name is not blank"),
    "department_id_not_null": ("Departamento preenchido", "Department ID is present"),
    "department_id_positive": ("Departamento com ID positivo", "Department ID is positive"),
    "department_not_null": ("Nome do departamento preenchido", "Department name is present"),
    "department_not_blank": ("Nome do departamento não vazio", "Department name is not blank"),
    "add_to_cart_order_min": ("Posição no carrinho a partir de 1", "Cart position starts at 1"),
    "reordered_allowed": ("Recompra igual a 0 ou 1", "Reordered is 0 or 1"),
    "aisle_exists": ("Corredor existe no cadastro", "Aisle exists in its table"),
    "department_exists": ("Departamento existe no cadastro", "Department exists in its table"),
    "product_exists": ("Produto existe no cadastro", "Product exists in its table"),
    "order_exists": ("Pedido existe no cadastro", "Order exists in its table"),
    "order_eval_set_matches": ("Pedido pertence ao mesmo conjunto", "Order belongs to the same set"),
    "primary_key_unique": ("Chave sem repetição", "Key has no duplicates"),
}

PUBLICATION_STATUS = {
    "APPROVED": ("ok", "Aprovado", "Approved"),
    "NEEDS_REVIEW": ("warn", "Requer revisão", "Needs review"),
    "BLOCKED": ("error", "Bloqueado", "Blocked"),
}

GATE_REASONS = {
    "Nenhuma falha ou aviso informado": ("Nenhuma falha encontrada", "No failures found"),
    "Há registros inválidos dentro do limite de revisão": (
        "Há linhas inválidas, dentro do limite de revisão",
        "Invalid rows found, within the review limit",
    ),
    "Há registros com WARNING": ("Há linhas com aviso", "Some rows have warnings"),
    "Dataset vazio requer revisão": ("O conjunto está vazio", "The dataset is empty"),
}


# Recusas são decisões do pipeline para proteger os dados; as demais categorias são falhas.
REFUSALS = ("GATE_REJECTED", "MIXED_BATCHES", "MIXED_RUNS")

FAILURE_REASONS = {
    "GATE_REJECTED": ("O Publication Gate recusou os dados", "The Publication Gate refused the data"),
    "MIXED_BATCHES": (
        "As tabelas da Bronze eram de lotes diferentes",
        "The Bronze tables came from different batches",
    ),
    "MIXED_RUNS": (
        "As tabelas de origem eram de execuções diferentes",
        "The source tables came from different runs",
    ),
    "SOURCE_NOT_FOUND": ("Um arquivo ou tabela não foi encontrado", "A file or table was not found"),
    "EMPTY_SOURCE": ("Uma tabela de origem estava vazia", "A source table was empty"),
    "INVALID_SOURCE": ("O arquivo de origem está fora do formato", "The source file has the wrong format"),
    "PERMISSION_DENIED": ("Acesso negado", "Access denied"),
    "OUT_OF_MEMORY": ("Faltou memória", "Out of memory"),
    "DISK_FULL": ("Faltou espaço em disco", "Out of disk space"),
    "CONNECTION_LOST": ("A conexão com o Spark caiu", "The Spark connection was lost"),
    "UNKNOWN": ("Causa não reconhecida", "Unrecognized cause"),
}


# Alertas do comando src.pipelines.alerts: nome, significado e o que fazer.
ALERTS = {
    "FAILED_STAGE": (
        ("Falha", "Failure"),
        ("A última tentativa dessa etapa não terminou", "The latest attempt of this stage did not finish"),
        ("Corrigir a causa e executar a etapa de novo", "Fix the cause and run the stage again"),
    ),
    "OUTDATED_SERVING": (
        ("Serving atrasada", "Outdated Serving"),
        ("Há uma Gold mais nova que a publicada", "There is a newer Gold than the published one"),
        ("Publicar a Serving de novo", "Publish the Serving again"),
    ),
    "SLOW_RUN": (
        ("Lentidão", "Slowness"),
        ("Levou mais que o dobro do normal", "It took more than twice the usual time"),
        ("Conferir o volume e a memória", "Check volume and memory"),
    ),
    "MISSING_RUN": (
        ("Sem execução", "No recent run"),
        ("Nada rodou dentro do prazo", "Nothing ran within the deadline"),
        ("Conferir o agendamento", "Check the schedule"),
    ),
}


def run_result(status, category, lang="pt_BR"):
    """Par (tipo, texto) do resultado de uma execução."""
    if status == "SUCCESS":
        return "ok", localized(("Concluída", "Completed"), lang)
    if category in REFUSALS:
        return "warn", localized(("Recusada", "Refused"), lang)
    return "error", localized(("Falhou", "Failed"), lang)


def failure_reason(category, lang="pt_BR"):
    return localized(FAILURE_REASONS.get(category, (category, category)), lang)


def localized(pair, lang="pt_BR"):
    return pair[0] if lang == "pt_BR" else pair[1]


def publication_status(value, lang="pt_BR"):
    """Par (tipo, texto) do status; um valor desconhecido aparece como está, em alerta."""
    kind, *texts = PUBLICATION_STATUS.get(value, ("warn", value, value))
    return kind, localized(texts, lang)


def gate_reason(reason, lang="pt_BR"):
    """Escreve no idioma escolhido o motivo registrado pelo Gate, sem mudar seu conteúdo."""

    def translate(part):
        if part in GATE_REASONS:
            return localized(GATE_REASONS[part], lang)
        if rate := re.fullmatch(r"Taxa de erro ([\d.]+)% excede ([\d.]+)%", part):
            found, limit = (f"{format_number(float(n), lang, 2)}%" for n in rate.groups())
            return localized(
                (f"{found} das linhas com erro; o limite é {limit}",
                 f"{found} of rows have errors; the limit is {limit}"),
                lang,
            )
        name = part.partition(": ")[2]
        if name in VERIFICATIONS:
            return localized(("Não passou em", "Did not pass"), lang) + f": {localized(VERIFICATIONS[name], lang)}"
        return part

    return "; ".join(translate(part) for part in reason.split("; "))
