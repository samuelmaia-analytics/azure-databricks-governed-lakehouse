"""Gera o diagrama animado de granularidade dos READMEs, em dois idiomas e dois temas.

Na raiz do repositório:

    python scripts/generate_grain_diagram.py

As regras desenhadas vêm de src/gold/fact_orders.py e de run_gold, em src/pipelines/stages.py.
Os pedidos são fictícios. A animação ilustra dois exemplos, não uma execução. Usa só a
biblioteca padrão, e o SVG não tem scripts nem recursos externos.
"""

from html import escape
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "architecture" / "grain"

WIDTH, HEIGHT = 960, 800
SANS = "-apple-system,Segoe UI,Helvetica,Arial,sans-serif"
MONO = "ui-monospace,Consolas,Menlo,monospace"

THEMES = {
    "dark": {
        "background": "#0d1626",
        "band": "#121f33",
        "card": "#1a2b45",
        "line": "#35507a",
        "text": "#f2f6fc",
        "muted": "#a9bad3",
        "flow": "#7fb2ff",
        "ok": "#4cd08d",
        "warn": "#f0bf4f",
        "bad": "#ff8a80",
    },
    "light": {
        "background": "#ffffff",
        "band": "#f3f6fb",
        "card": "#ffffff",
        "line": "#b9c8de",
        "text": "#14233a",
        "muted": "#4c5f7b",
        "flow": "#2563c9",
        "ok": "#137a47",
        "warn": "#8a5a00",
        "bad": "#b3261e",
    },
}

ORDERS = [("101", "prior"), ("102", "train"), ("103", "test")]
ITEMS = [("101", "A"), ("101", "B"), ("101", "C"), ("102", "A"), ("102", "D")]
DIRECT_JOIN = [*ITEMS, ("103", "NULL")]
ITEMS_PER_ORDER = [("101", "3"), ("102", "2")]
FACT_ORDERS = [*ITEMS_PER_ORDER, ("103", "NULL")]
ORDER_COLORS = {"101": "flow", "102": "warn", "103": "muted"}

LEFT, RIGHT, FACT_X = 28, 508, 690
SOURCE_Y, RESULT_Y, GROUPED_Y, CHECK_Y = 82, 382, 393, 632
ROW_STEP, ROW_H = 26, 22
TABLE_W, GROUPED_W, FACT_W = 424, 152, 242
CHECK_X = [28 + index * 184 for index in range(4)]
CHECK_W, CHECK_H = 168, 92
END_X, END_H = 764, 44

ARROWS = [
    ("M240 254V296", "bad"),
    ("M720 254V296", "ok"),
    ("M664 419H686", "ok"),
    ("M720 574V594", "ok"),
    ("M196 678H210", "ok"),
    ("M380 678H394", "ok"),
    ("M564 678H578", "ok"),
    ("M748 678H756V655H762", "ok"),
    ("M748 678H756V703H762", "bad"),
]

TEXTS = {
    "pt": {
        "title": "Lakehouse: agregar os itens antes do join mantém uma linha por pedido",
        "description": (
            "Três pedidos e cinco itens. No join direto, os três pedidos viram seis linhas. "
            "No projeto, os itens são agregados por pedido antes do join, e o resultado "
            "continua com três linhas; o pedido sem itens informados fica com contagem nula. "
            "Chaves, linhas, totais e produtos são conferidos antes da gravação. Se algo "
            "falha, nenhuma tabela Gold é gravada."
        ),
        "orders": ("Pedidos", "uma linha por pedido", 76),
        "items": ("Itens", "uma linha por produto no pedido", 56),
        "direct": (
            "Join direto",
            "Só para comparação. O projeto não faz isso.",
            "3 pedidos viram 6 linhas",
        ),
        "project": (
            "O que o projeto faz",
            "Agrega por pedido e só depois junta.",
            "3 pedidos, 3 linhas",
        ),
        "unknown": "Sem itens informados: nulo, não zero",
        "grouped": "itens por pedido",
        "checks_title": "Conferir tudo antes de gravar a Gold",
        "checks": [
            ("chave", "Sem repetição", "Uma linha por chave"),
            ("linhas", "3 = 3", "Iguais às da Silver"),
            ("totais", "3 + 2 = 5", "Nenhum item perdido"),
            ("produtos", "Todos existem", "Na dim_product"),
        ],
        "write": ("Gravar", "4 tabelas Gold"),
        "stop": ("Parar", "Gold não é gravada"),
        "legend": "Pedidos e produtos fictícios. As regras são as do código.",
        "example_ok": "Exemplo 1: as contagens fecham, e a Gold é gravada.",
        "example_bad": (
            "Exemplo 2: um item repetido chega à Gold. A chave falha, e a Gold não é gravada."
        ),
    },
    "en": {
        "title": "Lakehouse: aggregating items before the join keeps one row per order",
        "description": (
            "Three orders and five items. With a direct join, the three orders become six "
            "rows. In the project, items are aggregated per order before the join, and the "
            "result still has three rows; the order with no item data gets a null count. "
            "Keys, rows, totals and products are checked before writing. If anything fails, "
            "no Gold table is written."
        ),
        "orders": ("Orders", "one row per order", 76),
        "items": ("Items", "one row per product in the order", 56),
        "direct": (
            "Direct join",
            "For comparison only. The project does not do this.",
            "3 orders become 6 rows",
        ),
        "project": (
            "What the project does",
            "Aggregates per order, and only then joins.",
            "3 orders, 3 rows",
        ),
        "unknown": "No item data: null, not zero",
        "grouped": "items per order",
        "checks_title": "Check everything before writing Gold",
        "checks": [
            ("key", "No duplicates", "One row per key"),
            ("rows", "3 = 3", "Same as in Silver"),
            ("totals", "3 + 2 = 5", "No item lost"),
            ("products", "All exist", "In dim_product"),
        ],
        "write": ("Write", "4 Gold tables"),
        "stop": ("Stop", "Gold is not written"),
        "legend": "Made-up orders and products. The rules are the ones in the code.",
        "example_ok": "Example 1: the counts match, and Gold is written.",
        "example_bad": (
            "Example 2: a repeated item reaches Gold. The key check fails, and Gold is not written."
        ),
    },
}


class Canvas:
    """Reúne os elementos SVG de um tema."""

    def __init__(self, colors):
        self.colors = colors
        self.parts = []

    def add(self, markup):
        self.parts.append(markup)

    def text(self, x, y, value, size, color="text", weight=400, font=SANS):
        self.add(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{self.colors[color]}" font-family="{font}">{escape(value)}</text>'
        )

    def box(self, x, y, width, height, fill, stroke=None, stroke_width=1.2, radius=10, extra=""):
        paint = "none" if fill == "none" else self.colors[fill]
        border = f' stroke="{self.colors[stroke]}" stroke-width="{stroke_width}"' if stroke else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" '
            f'fill="{paint}"{border}{extra}/>'
        )

    def header(self, x, labels):
        y = 70 if x[1] == SOURCE_Y else 372
        for offset, label in labels:
            self.text(x[0] + offset, y, label, 12, "muted", 600, MONO)

    def row(self, x, y, width, cells, color, hidden_id=None):
        """Linha de tabela; com hidden_id, só aparece durante a animação."""
        attributes = f' class="hidden" id="{hidden_id}"' if hidden_id else ""
        self.add(f"<g{attributes}>")
        border, thickness = (color, 1.6) if hidden_id else ("line", 1)
        self.box(x, y, width, ROW_H, "card", border, thickness, 5)
        self.box(x, y, 5, ROW_H, color, radius=2)
        for offset, value in cells:
            tone = "muted" if value == "NULL" else "text"
            self.text(x + offset, y + 16, value, 13, tone, 600, MONO)
        self.add("</g>")

    def table(self, x, y, width, rows, second_column):
        for index, (order, value) in enumerate(rows):
            cells = [(16, order), (second_column, value)]
            self.row(x, y + index * ROW_STEP, width, cells, ORDER_COLORS[order])

    def outline(self, name, x, y, width, height, color, radius=6):
        extra = f' class="hidden" id="{name}"'
        self.box(x, y, width, height, "none", color, 3.2, radius, extra)


def draw_sources(canvas, text):
    for x, key, column, rows in (
        (LEFT, "orders", "eval_set", ORDERS),
        (RIGHT, "items", "product_id", ITEMS),
    ):
        heading, grain, offset = text[key]
        canvas.box(x - 16, 12, 456, 242, "band", radius=14)
        canvas.text(x, 38, heading, 16.5, weight=700)
        canvas.text(x + offset, 38, grain, 13.5, "muted")
        canvas.header((x, SOURCE_Y), [(16, "order_id"), (150, column)])
        canvas.table(x, SOURCE_Y, TABLE_W, rows, 150)


def draw_joins(canvas, text):
    dashed = ' stroke-dasharray="6 4"'
    for x, key, color, extra in ((LEFT, "direct", "bad", dashed), (RIGHT, "project", "ok", "")):
        heading, detail, result = text[key]
        canvas.box(x - 16, 298, 456, 276, "band", color, 1.8, 14, extra)
        canvas.text(x, 324, heading, 16.5, color, 700)
        canvas.text(x, 345, detail, 13, "muted")
        canvas.text(x, 560, result, 15.5, color, 700)
    canvas.header((LEFT, RESULT_Y), [(16, "order_id"), (150, "product_id")])
    canvas.table(LEFT, RESULT_Y, TABLE_W, DIRECT_JOIN, 150)
    canvas.header((RIGHT, RESULT_Y), [(16, text["grouped"])])
    canvas.table(RIGHT, GROUPED_Y, GROUPED_W, ITEMS_PER_ORDER, 100)
    canvas.header((FACT_X, RESULT_Y), [(16, "order_id"), (110, "item_count")])
    canvas.table(FACT_X, RESULT_Y, FACT_W, FACT_ORDERS, 110)
    canvas.text(FACT_X, 482, "fact_orders", 13, "ok", 600, MONO)
    canvas.text(RIGHT, 534, text["unknown"], 14)


def draw_checks(canvas, text):
    canvas.box(12, 596, 936, 152, "band", radius=14)
    canvas.text(LEFT, 620, text["checks_title"], 15.5, weight=700)
    for x, (name, heading, detail) in zip(CHECK_X, text["checks"], strict=True):
        canvas.box(x, CHECK_Y, CHECK_W, CHECK_H, "card", "line")
        canvas.text(x + 13, CHECK_Y + 24, name, 12, "flow", 600, MONO)
        canvas.text(x + 13, CHECK_Y + 49, heading, 15.5, weight=700)
        canvas.text(x + 13, CHECK_Y + 72, detail, 12.5, "muted")
    for y, key, color in ((CHECK_Y, "write", "ok"), (CHECK_Y + 48, "stop", "bad")):
        heading, detail = text[key]
        canvas.box(END_X, y, CHECK_W, END_H, "card", color, 1.8, 9)
        canvas.text(END_X + 13, y + 19, heading, 14.5, color, 700)
        canvas.text(END_X + 13, y + 36, detail, 12.5, "muted")


def draw_arrows(canvas):
    for color in ("ok", "bad"):
        canvas.add(
            f'<defs><marker id="arrow-{color}" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M0 0L10 5L0 10z" fill="{canvas.colors[color]}"/></marker></defs>'
        )
    canvas.add(f'<path d="M240 275H720" stroke="{canvas.colors["line"]}" stroke-width="2.2"/>')
    for path, color in ARROWS:
        canvas.add(
            f'<path d="{path}" fill="none" stroke="{canvas.colors[color]}" stroke-width="2.2" '
            f'marker-end="url(#arrow-{color})"/>'
        )


def draw_highlights(canvas, text):
    """Camada visível só durante a animação."""
    canvas.add('<g class="legend">')
    canvas.text(LEFT, 778, text["legend"], 13.5, "muted")
    canvas.add("</g>")
    for name in ("example_ok", "example_bad"):
        canvas.add(f'<g class="hidden" id="{name}">')
        canvas.text(LEFT, 778, text[name], 14, weight=600)
        canvas.add("</g>")
    for name, x, y, width, count, color in (
        ("direct", LEFT, RESULT_Y, TABLE_W, 6, "bad"),
        ("grouped", RIGHT, GROUPED_Y, GROUPED_W, 2, "ok"),
        ("fact", FACT_X, RESULT_Y, FACT_W, 3, "ok"),
    ):
        for index in range(count):
            canvas.outline(f"{name}{index}", x, y + index * ROW_STEP, width, ROW_H, color)
    for index, x in enumerate(CHECK_X):
        canvas.outline(f"check{index}", x, CHECK_Y, CHECK_W, CHECK_H, "ok", 10)
    canvas.outline("key-failed", CHECK_X[0], CHECK_Y, CHECK_W, CHECK_H, "bad", 10)
    canvas.outline("write", END_X, CHECK_Y, CHECK_W, END_H, "ok", 9)
    canvas.outline("stop", END_X, CHECK_Y + 48, CHECK_W, END_H, "bad", 9)
    repeated = [(16, "101"), (150, "A")]
    canvas.row(RIGHT, SOURCE_Y + 5 * ROW_STEP, TABLE_W, repeated, "bad", "repeated")
    canvas.outline("original", RIGHT, SOURCE_Y, TABLE_W, ROW_H, "bad")


def moving_rows():
    """Devolve {id: (pedido, origem, destino)} das linhas que se deslocam."""
    moves = {}
    for index, (order, _product) in enumerate(ITEMS):
        source = (RIGHT, SOURCE_Y + index * ROW_STEP)
        group = [grouped for grouped, _count in ITEMS_PER_ORDER].index(order)
        moves[f"to-direct{index}"] = (order, source, (LEFT, RESULT_Y + index * ROW_STEP))
        moves[f"to-group{index}"] = (order, source, (RIGHT, GROUPED_Y + group * ROW_STEP))
    for index, (order, _eval_set) in enumerate(ORDERS):
        source = (LEFT, SOURCE_Y + index * ROW_STEP)
        moves[f"to-fact{index}"] = (order, source, (FACT_X, RESULT_Y + index * ROW_STEP))
    last_order = (LEFT, SOURCE_Y + 2 * ROW_STEP)
    moves["to-direct5"] = ("103", last_order, (LEFT, RESULT_Y + 5 * ROW_STEP))
    return moves


def timeline():
    """Devolve (id, início, fim), em segundos, e a duração do ciclo."""
    first_end, second, second_end = 19.0, 20.0, 28.5
    steps = [("example_ok", 0, first_end)]
    for index in range(6):
        start = 0.6 + index * 0.55
        steps.append((f"to-direct{index}", start, start + 0.9))
        steps.append((f"direct{index}", start + 0.9, 6.2))
    for index in range(5):
        start = 6.6 + index * 0.45
        steps.append((f"to-group{index}", start, start + 0.9))
    steps += [("grouped0", 8.4, first_end), ("grouped1", 9.3, first_end)]
    for index in range(3):
        start = 9.9 + index * 0.55
        steps.append((f"to-fact{index}", start, start + 1))
        steps.append((f"fact{index}", start + 1, first_end))
    steps += [(f"check{index}", 12.6 + index * 0.75, first_end) for index in range(4)]
    steps.append(("write", 15.8, first_end))
    for name, delay in (
        ("example_bad", 0),
        ("repeated", 0.8),
        ("original", 1.6),
        ("key-failed", 3),
        ("stop", 4),
    ):
        steps.append((name, second + delay, second_end))
    return steps, second_end + 1


def animation_css(moves):
    steps, total = timeline()

    def at(moment):
        return f"{min(100.0, moment / total * 100):.2f}%"

    rules = [".legend{opacity:0}"]
    for name, start, end in steps:
        if name in moves:
            _order, (x0, y0), (x1, y1) = moves[name]
            there = f"transform:translate({x1 - x0}px,{y1 - y0}px)"
            here = "transform:translate(0,0)"
            keys = (
                f"0%,{at(start)}{{opacity:0;{here}}}{at(start + 0.12)}{{opacity:1;{here}}}"
                f"{at(end - 0.06)}{{opacity:1;{there}}}{at(end + 0.1)},100%{{opacity:0;{there}}}"
            )
            timing = "ease-in-out"
        else:
            keys = (
                f"0%,{at(start)}{{opacity:0}}{at(start + 0.25)},{at(end)}{{opacity:1}}"
                f"{at(end + 0.5)},100%{{opacity:0}}"
            )
            timing = "linear"
        rules.append(
            f"@keyframes k-{name}{{{keys}}}#{name}{{animation:k-{name} {total}s {timing} infinite}}"
        )
    motion = "".join(rules)
    return f".hidden{{opacity:0}}@media (prefers-reduced-motion:no-preference){{{motion}}}"


def render(text, colors):
    canvas = Canvas(colors)
    canvas.add(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="t d">'
        f'<title id="t">{escape(text["title"])}</title>'
        f'<desc id="d">{escape(text["description"])}</desc>'
    )
    canvas.box(0, 0, WIDTH, HEIGHT, "background", radius=16)
    draw_sources(canvas, text)
    draw_joins(canvas, text)
    draw_checks(canvas, text)
    draw_arrows(canvas)
    draw_highlights(canvas, text)
    moves = moving_rows()
    for name, (order, (x, y), _target) in moves.items():
        canvas.row(x, y, 64, [(16, order)], ORDER_COLORS[order], name)
    canvas.add(f"<style>{animation_css(moves)}</style></svg>")
    return "\n".join(canvas.parts) + "\n"


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for language, text in TEXTS.items():
        for theme, colors in THEMES.items():
            target = OUTPUT / f"grain-{language}-{theme}.svg"
            target.write_text(render(text, colors), encoding="utf-8", newline="\n")
            print(target.name)


if __name__ == "__main__":
    main()
