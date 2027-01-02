"""Gera as vistas animadas da arquitetura a partir de architecture_spec.py.

Uso, com o ambiente de arquitetura (Pillow e Playwright):
    python scripts/generate_architecture_diagrams.py                    # todos os formatos
    python scripts/generate_architecture_diagrams.py --text-only        # sem PNG e GIF
    python scripts/generate_architecture_diagrams.py --only executive   # uma vista

Nada é enviado para fora: os ícones são locais e o navegador abre só arquivos do disco.
"""

import argparse
import base64
import io
import json
import re
import sys
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))

from architecture_spec import (  # noqa: E402
    DASHBOARD,
    DIAGRAMS,
    ENVIRONMENTS,
    EXECUTIVE_EN,
    KINDS,
    KINDS_EN,
    STATES,
    STATES_EN,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUTPUT = ROOT / "docs" / "architecture"
DASHBOARD_OUTPUT = ROOT / "app" / "assets" / "diagrams"
ICON_DIR = OUTPUT / "icons"
FONT = "'Segoe UI', 'Source Sans 3', Arial, sans-serif"
GIF_WIDTH = 1600
FOOTER = 100  # Faixa da legenda animada e dos símbolos, no pé do desenho.
FRAME_MS = 100

THEMES = {
    "light": {
        "bg": "#F4F7FB", "panel": "#E9EFF6", "inner": "#DFEDEC", "card": "#FFFFFF",
        "border": "#C3CFDB", "line": "#64768A", "text": "#101B28", "muted": "#475667",
        "accent": "#0B5CAD", "teal": "#0B6B68", "ok": "#166534", "bad": "#B3261E",
        "warn": "#8A4B00", "bronze": "#8F4E1F", "silver": "#4F6072", "gold": "#7A5B00",
        "on": "#FFFFFF", "chip": "#FFFFFF",
    },
    "dark": {
        "bg": "#0A111C", "panel": "#101B2A", "inner": "#10292F", "card": "#182536",
        "border": "#34465A", "line": "#8397AB", "text": "#EDF3F9", "muted": "#B0BFCE",
        "accent": "#6DB4F5", "teal": "#4FCFC6", "ok": "#62D394", "bad": "#FF9A90",
        "warn": "#F5B45C", "bronze": "#E09A62", "silver": "#C2CFDB", "gold": "#EAC54F",
        "on": "#0A111C", "chip": "#FFFFFF",
    },
}
# Fundo do dashboard (app/design_system.py), para o diagrama não formar um retângulo na página.
EMBED_BG = {"light": "#FFFFFF", "dark": "#0F1720"}
STATES_IN = {"pt": STATES, "en": STATES_EN}
KINDS_IN = {"pt": KINDS, "en": KINDS_EN}
# Textos da página HTML.
LABELS = {
    "pt": {
        "html_lang": "pt-BR", "controls": "Controles da animação", "play": "Iniciar",
        "pause": "Pausar", "restart": "Reiniciar", "previous": "Etapa anterior",
        "next": "Próxima etapa", "step": "Etapa", "speed": "Velocidade", "slow": "Lenta",
        "normal": "Normal", "fast": "Rápida", "highlight": "Destacar", "all": "Tudo",
        "dark": "Tema escuro", "light": "Tema claro", "full": "Tela cheia",
        "reduced": "Movimento reduzido", "diagram": "Diagrama", "details": "Detalhes",
        "hint": "Selecione um componente do diagrama para ver o que ele faz e onde está a evidência.",
        "steps": "Etapas em texto", "states": "O que significa cada estado",
        "note": "A animação ilustra a ordem das etapas; não mede tempo nem volume. Teclas: espaço "
        "pausa, setas mudam de etapa.",
        "of": "de", "evidence": "Evidências", "open": "ver detalhes", "to": "para", "links": "Ligações",
    },
    "en": {
        "html_lang": "en", "controls": "Animation controls", "play": "Play",
        "pause": "Pause", "restart": "Restart", "previous": "Previous step",
        "next": "Next step", "step": "Step", "speed": "Speed", "slow": "Slow",
        "normal": "Normal", "fast": "Fast", "highlight": "Highlight", "all": "Everything",
        "dark": "Dark theme", "light": "Light theme", "full": "Full screen",
        "reduced": "Reduced motion", "diagram": "Diagram", "details": "Details",
        "hint": "Select a component in the diagram to see what it does and where the evidence is.",
        "steps": "Steps as text", "states": "What each status means",
        "note": "The animation shows the order of the steps; it does not measure time or volume. "
        "Keys: space pauses, arrows change the step.",
        "of": "of", "evidence": "Evidence", "open": "see details", "to": "to", "links": "Links",
    },
}

# Símbolos próprios em grade de 24 px. Delta Lake, DuckDB e Parquet não têm logotipo licenciado
# disponível localmente e, por isso, aparecem por nome, nunca por imitação da marca.
GLYPHS = {
    "file": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "database": "M4 6c0-4 16-4 16 0v12c0 4-16 4-16 0zM4 6c0 4 16 4 16 0M4 12c0 4 16 4 16 0",
    "checks": "M4 6l2 2 3-4M4 13l2 2 3-4M4 20l2 2 3-4M13 6h7M13 13h7M13 20h7",
    "check_big": "M12 3a9 9 0 1 0 .01 0M7.5 12.5l3 3 6-7",
    "shield": "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5",
    "alert": "M12 4l9 16H3zM12 10v5M12 17.5v.5",
    "star": "M4 20h16M6 20v-7h4v7M10 20V5h4v15M14 20v-10h4v10",
    "package": "M12 3l8 4v10l-8 4-8-4V7zM4 7l8 4 8-4M12 11v10",
    "monitor": "M3 4h18v12H3zM9 20h6M12 16v4M7 13V10M11 13V7M15 13V9",
    "play": "M12 3a9 9 0 1 0 .01 0M10 8l6 4-6 4z",
    "clock": "M12 3a9 9 0 1 0 .01 0M12 7v5l4 2",
    "bell": "M6 17V11a6 6 0 0 1 12 0v6l2 1H4zM10 21h4",
    "search": "M10 4a6 6 0 1 0 .01 0M15 15l6 6",
    "flask": "M9 3h6M10 3v6l-5 10c0 2 14 2 14 0L14 9V3M8 14h8",
    "cloud": "M7 18a4 4 0 0 1 0-8 5 5 0 0 1 10-1 4 4 0 0 1 0 9z",
    "route": "M6 4a2.5 2.5 0 1 0 .01 0M18 15a2.5 2.5 0 1 0 .01 0M8.5 6.5H15a3.5 3.5 0 0 1 0 7H9"
    "a3.5 3.5 0 0 0 0 7h6",
    "spark_ai": "M4 5h16v11H11l-5 4v-4H4zM8 9h8M8 12h5",
    "lock": "M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4M12 15v2",
    "eye": "M2 12c4-8 16-8 20 0-4 8-16 8-20 0zM12 9a3 3 0 1 0 .01 0M4 21L20 3",
    "folders": "M3 8h7l2 2h9v11H3zM6 5h6l2 2h7",
    "hash": "M9 3L7 21M17 3l-2 18M4 9h17M3 15h17",
    "flag": "M5 21V4h13l-3 4 3 4H5",
}
# Marcas de terceiros, em arquivos locais. Proporção (largura / altura) do selo branco.
LOGOS = {
    "python": ("python.svg", 1.0, "Python"),
    "github": ("github.svg", 1.0, "GitHub"),
    "windows": ("windows.svg", 1.0, "Windows"),
    "openai": ("openai.svg", 1.0, "OpenAI"),
    "databricks": ("databricks.svg", 1.0, "Databricks"),
    "streamlit": ("streamlit.png", 1.0, "Streamlit"),
    "spark": ("spark.png", 1.54, "Apache Spark"),
}
DASHES = {"data": "", "control": "2 7", "off": "12 8"}
CREDITS = (
    "Logotipos: Font Awesome Free 7.3.1 (Python, GitHub, Windows e OpenAI; CC BY 4.0, cores "
    "alteradas), PySpark e Streamlit (Apache-2.0) e biblioteca do Draw.io (Databricks). As marcas "
    "pertencem aos seus titulares; o uso só identifica a tecnologia. Os demais símbolos são próprios."
)
CREDITS_EN = (
    "Logos: Font Awesome Free 7.3.1 (Python, GitHub, Windows and OpenAI; CC BY 4.0, colors changed), "
    "PySpark and Streamlit (Apache-2.0) and the Draw.io library (Databricks). Trademarks belong to "
    "their owners and only identify the technology. The other symbols were drawn for this project."
)


def language(diagram):
    return diagram.get("lang", "pt")


def locate(evidence):
    """Troca (arquivo, trecho) por "arquivo:linha"; falha se o trecho não existir."""
    path, needle = evidence
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, start=1):
        if needle in line:
            return f"{path}:{number}"
    raise ValueError(f"Evidência não encontrada: {path} · {needle!r}")


def data_uri(name, separator=";base64,"):
    path = ICON_DIR / name
    # SVG lido como texto: a quebra de linha do Windows mudaria o resultado entre sistemas.
    content = path.read_bytes() if name.endswith(".png") else path.read_text(encoding="utf-8").encode()
    kind = "image/png" if name.endswith(".png") else "image/svg+xml"
    return f"data:{kind}{separator}{base64.b64encode(content).decode()}"


def place(diagram):
    """Caixa (x, y, largura, altura) de cada nó."""
    width, height = diagram["card"]
    boxes = {}
    for node in diagram["nodes"]:
        column, row = node["at"]
        last = column + node.get("span", 1) - 1
        x = diagram["columns"][column]
        boxes[node["id"]] = (x, diagram["rows"][row], diagram["columns"][last] + width - x, height)
    return boxes


def route(edge, boxes):
    (ax, ay, aw, ah), (bx, by, bw, bh) = boxes[edge["from"]], boxes[edge["to"]]
    if ay == by:
        y = ay + ah / 2
        return [(ax + aw, y), (bx, y)] if ax < bx else [(ax, y), (bx + bw, y)]
    down = ay < by
    start = (ax + aw * edge.get("exit", 0.5), ay + ah if down else ay)
    end = (bx + bw / 2, by if down else by + bh)
    if start[0] == end[0]:
        return [start, end]
    return [start, (start[0], edge["bend"]), (end[0], edge["bend"]), end]


def path_data(points, radius=12):
    """Linha com cantos arredondados."""
    parts = [f"M{points[0][0]:g} {points[0][1]:g}"]
    for before, corner, after in zip(points, points[1:], points[2:], strict=False):
        near = []
        for other in (before, after):
            dx, dy = other[0] - corner[0], other[1] - corner[1]
            length = abs(dx) + abs(dy)
            near.append((corner[0] + dx / length * radius, corner[1] + dy / length * radius))
        parts.append(f"L{near[0][0]:g} {near[0][1]:g}Q{corner[0]:g} {corner[1]:g} "
                     f"{near[1][0]:g} {near[1][1]:g}")
    parts.append(f"L{points[-1][0]:g} {points[-1][1]:g}")
    return "".join(parts)


def text(x, y, content, size, color="text", weight=400, limit=None, extra=""):
    """Texto; ``limit`` é a faixa horizontal que a validação confere no navegador."""
    fit = f' data-fit="{limit[0]:g},{limit[1]:g}"' if limit else ""
    return (
        f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" '
        f'fill="var(--{color})"{fit}{extra}>{escape(content)}</text>'
    )


def rect(box, radius, fill, stroke, width=1.5, extra=""):
    x, y, w, h = box
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius}" fill="var(--{fill})" '
        f'stroke="var(--{stroke})" stroke-width="{width}"{extra}/>'
    )


def glyph(name, x, y, size, tone):
    scale = size / 24
    return (
        f'<path d="{GLYPHS[name]}" transform="translate({x:g} {y:g}) scale({scale:g})" fill="none" '
        f'stroke="var(--{tone})" stroke-width="{1.7 / scale ** 0.5:.2f}" stroke-linecap="round" '
        'stroke-linejoin="round"/>'
    )


def badge(name, x, y, size, tone):
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{size}" height="{size}" rx="{size * 0.26:g}" '
        f'fill="var(--{tone})" fill-opacity=".14" stroke="var(--{tone})" stroke-opacity=".45"/>'
        + glyph(name, x + size * 0.18, y + size * 0.18, size * 0.64, tone)
    )


def logo(name, right, bottom, height):
    """Selo branco alinhado pela direita, para o logotipo manter as cores em qualquer tema."""
    file, ratio, label = LOGOS[name]
    inner = height - 9
    width = max(height, inner * ratio + 10)
    x, y = right - width, bottom - height
    return (
        f'<g><title>{label}</title><rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height}" '
        'rx="7" fill="var(--chip)" stroke="var(--border)"/>'
        f'<image x="{x + (width - inner * ratio) / 2:g}" y="{y + 4.5:g}" width="{inner * ratio:g}" '
        f'height="{inner}" href="{data_uri(file)}"/></g>'
    )


def state_mark(state, x, y, r=7):
    """Forma diferente por estado, para a leitura não depender da cor."""
    if state == "run":
        return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="var(--ok)"/>'
                f'<path d="M{x - 3.2} {y + .2}l2.4 2.4 4-4.8" fill="none" stroke="var(--on)" '
                'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>')
    if state == "impl":
        return (f'<circle cx="{x}" cy="{y}" r="{r - .8}" fill="none" stroke="var(--accent)" '
                f'stroke-width="1.8"/><path d="M{x} {y - r + .8}a{r - .8} {r - .8} 0 0 0 0 '
                f'{2 * (r - .8):g}z" fill="var(--accent)"/>')
    if state == "off":
        return (f'<circle cx="{x}" cy="{y}" r="{r - .8}" fill="none" stroke="var(--warn)" '
                f'stroke-width="1.8"/><path d="M{x - 3} {y}h6" stroke="var(--warn)" '
                'stroke-width="2" stroke-linecap="round"/>')
    return (f'<path d="M{x} {y - r}l{r} {r}l-{r} {r}l-{r}-{r}z" fill="none" stroke="var(--muted)" '
            'stroke-width="1.8" stroke-dasharray="3 2"/>')


def node_svg(node, box, font, states, compact=False):
    x, y, w, h = box
    tone = node["tone"]
    limit = (x + 12, x + w - 10)
    parts = [
        f'<g class="node" id="n-{node["id"]}" data-id="{node["id"]}" data-state="{node["state"]}">',
        rect(box, 12, "card", "border"),
        # Filete na cor da camada, para o cartão ser reconhecido de longe.
        f'<path d="M{x + 14:g} {y + 1.5:g}H{x + w - 14:g}" stroke="var(--{tone})" stroke-width="3" '
        'stroke-linecap="round"/>',
        f'<rect class="glow" x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" '
        'stroke="none" stroke-width="3.5"/>',
        badge(node["icon"], x + 12, y + 13, 38, tone),
        text(x + 60, y + 30, node["title"], font["title"], weight=650, limit=(x + 58, limit[1])),
        text(x + 60, y + 48, node["tech"], font["tech"] - 1, tone, 600, limit=(x + 58, limit[1])),
    ]
    if "rows" in node:
        wide = w > 300
        for number, (icon, name, note) in enumerate(node["rows"]):
            top = y + 58 + number * ((h - 62) / 3)
            parts.append(logo(icon, x + 42, top + 28, 28))
            if wide:
                parts.append(text(x + 60, top + 20, name, font["line"], weight=600, limit=limit))
                parts.append(text(x + 230, top + 20, note, font["line"], "muted", limit=limit))
                parts.append(state_mark("run", x + w - 24, top + 14))
            else:
                parts.append(text(x + 54, top + 12, name, 13, weight=600, limit=limit))
                parts.append(text(x + 54, top + 27, note, 13, "muted", limit=limit))
        return "".join(parts) + "</g>"
    step = font["line"] + 5
    # Centraliza as linhas entre o cabeçalho e o estado.
    first = y + (56 + h - 34) / 2 - step * (len(node["lines"]) - 1) / 2 + font["line"] * 0.36
    parts += [
        text(x + 15, first + step * number, line, font["line"], "muted", limit=limit)
        for number, line in enumerate(node["lines"])
    ]
    base = y + h - 18
    parts.append(state_mark(node["state"], x + 22, base))
    end = limit[1] - (42 if node.get("logo") == "spark" else 28 if node.get("logo") else 0)
    if not compact:  # No cartão estreito, a legenda explica o símbolo.
        parts.append(text(x + 34, base + 4.5, states[node["state"]][0], font["chip"], "text", 600,
                          limit=(x + 30, end)))
    if node.get("logo"):
        parts.append(logo(node["logo"], x + w - 8, y + h - 6, 26))
    return "".join(parts) + "</g>"


def group_svg(group):
    x, y, w, h = group["box"]
    fill = "inner" if group.get("inner") else "panel"
    dash = ' stroke-dasharray="7 6"' if group.get("dashed") or group.get("inner") else ""
    label_x = group.get("label_x", x + 20)
    return (
        rect(group["box"], 16, fill, group["tone"] if dash else "border", 1.6, dash)
        + text(label_x, y + 22, group["label"], 15, group["tone"], 650, limit=(x + 8, x + w - 8))
    )


def panel_svg(panel):
    x, y, w, h = panel["box"]
    parts = [rect(panel["box"], 14, "card", "border"),
             badge(panel["icon"], x + 14, y + 15, 36, panel["tone"]),
             text(x + 62, y + 30, panel["title"], 19, weight=650, limit=(x + 60, x + w - 14))]
    parts += [
        text(x + 62, y + 54 + 21 * number, line, 16, "muted", limit=(x + 60, x + w - 14))
        for number, line in enumerate(panel["lines"])
    ]
    return "".join(parts)


def controls_svg(controls):
    x, y, w, h = controls["box"]
    parts = [rect(controls["box"], 16, "panel", "border"),
             text(x + 20, y + 22, controls["label"], 15, "teal", 650)]
    step = (w - 20) / len(controls["items"])
    for number, item in enumerate(controls["items"]):
        left = x + 20 + number * step
        parts.append(badge(item["icon"], left, y + 34, 38, "teal"))
        limit = (left + 46, left + step - 8)
        parts.append(text(left + 50, y + 50, item["title"], 16, weight=650, limit=limit))
        parts.append(text(left + 50, y + 69, item["text"], 15, "muted", limit=limit))
    return "".join(parts)


def edge_label(edge, points):
    """Texto acima da linha horizontal ou ao lado da vertical."""
    if not edge.get("label"):
        return ""
    (ax, ay), (bx, by) = points[-2:] if len(points) == 2 else points[1:3]
    middle = ' text-anchor="middle"'
    if ay == by:
        # "free" é o trecho sem bordas de grupo, para o rótulo não cruzar nenhuma linha.
        low, high = edge.get("free") or sorted((ax, bx))
        return text((low + high) / 2, ay - 10, edge["label"], 12.5 if "free" in edge else 13.5, "text",
                    600, limit=(low, high), extra=middle)
    return text(ax + 11, edge.get("label_y", (ay + by) / 2) + 5, edge["label"], 13.5, "text", 600, limit=(ax, ax + 135))


def build_svg(diagram):
    """Desenho com cores em variáveis CSS; o SVG final troca cada uma pelo valor do tema."""
    width, height = diagram["size"]
    boxes = place(diagram)
    parts = [
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" '
        'markerHeight="6.5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" '
        'fill="var(--line)"/></marker></defs>',
        f'<rect width="{width}" height="{height}" fill="var(--bg)"/>',
    ]
    embed = diagram.get("embed", False)
    if not embed:  # No dashboard, a página já traz o título.
        parts += [
            logo("databricks", 68, 68, 50),
            text(82, 41, diagram["title"], 29, weight=700, limit=(80, width - 30)),
            text(82, 65, diagram["subtitle"], 17, "muted", limit=(80, width - 30)),
        ]
    parts += [group_svg(group) for group in diagram["groups"]]
    for strip in diagram["strips"]:
        x, y, w, h = strip["box"]
        parts.append(rect(strip["box"], 8, "card", "border", 1.2))
        parts.append(glyph("route", x + 10, y + 4, 20, "accent"))
        parts.append(
            f'<text x="{x + 40}" y="{y + 19.5}" font-size="15" fill="var(--muted)" '
            f'data-fit="{x + 38},{x + w - 10}"><tspan font-weight="650" fill="var(--text)">'
            f'{escape(strip["title"])}:</tspan> {escape(strip["text"])}</text>'
        )
    labels = []
    for edge in diagram["edges"]:
        points = route(edge, boxes)
        d = path_data(points)
        parts.append(
            f'<path d="{d}" fill="none" stroke="var(--line)" stroke-width="2.4" stroke-linecap="round" '
            f'stroke-dasharray="{DASHES[edge["kind"]] or "none"}" marker-end="url(#arrow)"/>'
            f'<path class="lit" id="e-{edge["id"]}" d="{d}" fill="none" stroke="none" '
            'stroke-width="5" stroke-linecap="round"/>'
        )
        labels.append(edge_label(edge, points))
    parts.append('<g id="particles"></g>')
    parts += [  # Sombra discreta, fora do cartão para não entrar no foco nem no destaque.
        f'<rect x="{x:g}" y="{y + 3:g}" width="{w:g}" height="{h:g}" rx="12" fill="var(--line)" '
        'fill-opacity=".2"/>' for x, y, w, h in boxes.values()
    ]
    states = STATES_IN[language(diagram)]
    parts += [node_svg(node, boxes[node["id"]], diagram["font"], states, embed) for node in diagram["nodes"]]
    parts += labels
    parts += [panel_svg(panel) for panel in diagram.get("panels", [])]
    if "controls" in diagram:
        parts.append(controls_svg(diagram["controls"]))
    if "planned" in diagram:
        planned = diagram["planned"]
        x, y, w, h = planned["box"]
        parts.append(rect(planned["box"], 14, "bg", "muted", 1.6, ' stroke-dasharray="7 6"'))
        parts.append(state_mark("plan", x + 28, y + 29, 9))
        parts.append(text(x + 50, y + 35, planned["title"], 17, weight=650, limit=(x + 48, x + 300)))
        parts += [
            text(x + 320, y + 25 + 21 * number, line, 16, "muted", limit=(x + 318, x + w - 12))
            for number, line in enumerate(planned["lines"])
        ]
    parts.append('<g id="pill"></g>')

    bar = height - FOOTER
    title, caption = diagram["caption"]
    parts.append(
        rect((18, bar, width - 36, 52), 12, "panel", "border")
        + '<g id="progress"></g>'
        + f'<text id="caption" x="36" y="{bar + 36}" font-size="17" fill="var(--muted)" '
        + f'data-fit="34,{width - 34}"><tspan id="caption-title" font-weight="700" fill="var(--text)">'
        + f'{escape(title)}</tspan><tspan id="caption-text" dx="14">{escape(caption)}</tspan></text>'
    )
    x, y = 26, height - 17
    used = {edge["kind"] for edge in diagram["edges"]}
    for kind, label in KINDS_IN[language(diagram)].items():
        if kind in used:
            parts.append(
                f'<path d="M{x} {y - 5}h42" stroke="var(--line)" stroke-width="2.4" fill="none" '
                f'stroke-dasharray="{DASHES[kind] or "none"}" marker-end="url(#arrow)"/>'
            )
            parts.append(text(x + 52, y, label, 15, "muted"))
            x += 52 + len(label) * 8 + 34
    states = {node["state"] for node in diagram["nodes"]} | ({"plan"} if "planned" in diagram else set())
    for state, (label, _) in STATES_IN[language(diagram)].items():
        if state in states:
            parts.append(state_mark(state, x + 8, y - 5, 8))
            parts.append(text(x + 24, y, label, 15, "muted", limit=(x, width - 20)))
            x += 24 + len(label) * 8 + 30
    return "".join(parts)


def svg_document(diagram, body, attributes=""):
    width, height = diagram["size"]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'font-family="{FONT}"{attributes}>{body}</svg>'
    )


def describe(diagram):
    """Descrição textual do fluxo, para leitores de tela e para o SVG."""
    titles = {node["id"]: node["title"] for node in diagram["nodes"]}
    words, kinds = LABELS[language(diagram)], KINDS_IN[language(diagram)]
    links = "; ".join(
        f"{titles[edge['from']]} {words['to']} {titles[edge['to']]} ({kinds[edge['kind']].lower()})"
        for edge in diagram["edges"]
    )
    return f"{diagram['subtitle']}. {words['links']}: {links}."


def static_svg(diagram, theme="light"):
    width, height = diagram["size"]
    body = re.sub(r"var\(--(\w+)\)", lambda m: THEMES[theme][m[1]], build_svg(diagram))
    body = re.sub(r' data-(?:fit|id|state)="[^"]*"', "", body)
    head = (f'<title>{escape(diagram["title"])}</title><desc>{escape(describe(diagram))} '
            f'{escape(CREDITS)}</desc>')
    attributes = f' width="{width}" height="{height}" role="img"'
    return svg_document(diagram, head + body, attributes) + "\n"


def page_themes(embed):
    """Cores da página; no dashboard, com o fundo dele."""
    return {name: {**colors, "bg": EMBED_BG[name]} if embed else colors
            for name, colors in THEMES.items()}


def html_page(diagram):
    boxes = place(diagram)
    lang, embed = language(diagram), diagram.get("embed", False)
    words, states = LABELS[lang], STATES_IN[lang]
    data = {
        "nodes": {
            node["id"]: {
                "title": node["title"], "tech": node["tech"], "detail": node["detail"],
                "state": states[node["state"]], "box": boxes[node["id"]],
                # Só o arquivo: a linha muda a cada edição do código e fica em EVIDENCE.md.
                "evidence": sorted({locate(item).rsplit(":", 1)[0] for item in node["evidence"]}),
            }
            for node in diagram["nodes"]
        },
        "scenes": diagram["scenes"],
        "width": diagram["size"][0],
        "bar": diagram["size"][1] - FOOTER,
        "labels": words,
    }
    themes = "".join(
        f':root[data-theme="{name}"]{{color-scheme:{name};'
        + "".join(f"--{key}:{value};" for key, value in colors.items()) + "}"
        for name, colors in page_themes(embed).items()
    )
    values = {
        "TITLE": escape(diagram["title"]),
        "SUBTITLE": escape(describe(diagram)),
        "THEMES": themes,
        "SVG": svg_document(diagram, build_svg(diagram), ' id="stage" role="group"'),
        "STEPS": "".join(
            f"<li><strong>{escape(scene['title'])}.</strong> {escape(scene['text'])}</li>"
            for scene in diagram["scenes"]
        ),
        "STATES": "".join(f"<li><strong>{escape(name)}:</strong> {escape(note.lower())}.</li>"
                          for name, note in states.values()),
        "CREDITS": escape(CREDITS_EN if lang == "en" else CREDITS),
        "EMBED": " data-embed" if embed else "",
        **{f"L_{key}": escape(value) for key, value in words.items()},
        **{f"S_{key}": escape(name) for key, (name, _) in states.items()},
        "DATA": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"),
    }
    template = (HERE / "architecture_template.html").read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], template)


def glyph_file(name, tone):
    """SVG independente do símbolo, usado pelo D2 e pelo Draw.io."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="48" height="48">'
        f'<path d="{GLYPHS[name]}" fill="none" stroke="{THEMES["light"][tone]}" stroke-width="1.7" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>\n'
    )


def drawio(diagram):
    """Arquivo editável: caixas, grupos, ícones e ligações são objetos nativos do Draw.io."""
    colors = THEMES["light"]
    width, height = diagram["size"]
    boxes = place(diagram)
    file = ET.Element("mxfile", host="app.diagrams.net")
    page = ET.SubElement(file, "diagram", id=diagram["id"], name=diagram["id"])
    model = ET.SubElement(
        page, "mxGraphModel", grid="1", gridSize="10", page="1", pageScale="1",
        pageWidth=str(width), pageHeight=str(height), background=colors["bg"],
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    def vertex(identifier, box, style, value=""):
        cell = ET.SubElement(root, "mxCell", id=identifier, value=value, style=style, vertex="1",
                             parent="1")
        x, y, w, h = (f"{number:g}" for number in box)
        ET.SubElement(cell, "mxGeometry", {"x": x, "y": y, "width": w, "height": h, "as": "geometry"})

    def picture(identifier, box, uri):
        # O Draw.io separa estilos por ";" e, por isso, usa data URI sem o trecho ";base64".
        vertex(identifier, box, f"shape=image;imageAspect=1;aspect=fixed;image={uri};")

    plain = "text;html=1;align=left;verticalAlign=middle;whiteSpace=wrap;fontFamily=Segoe UI;"
    base = "rounded=1;html=1;whiteSpace=wrap;align=left;fontFamily=Segoe UI;absoluteArcSize=1;arcSize=24;"

    def heading(identifier, box, content, size, color="text", bold=False):
        vertex(identifier, box, f"{plain}fontSize={size};fontStyle={int(bold)};"
               f"fontColor={colors[color]};", escape(content))

    def boxed(identifier, box, title, lines, tone, dashed=False, size=16):
        content = "<br>".join(escape(line) for line in lines)
        vertex(identifier, box, f"{base}fillColor={colors['card']};strokeColor={colors[tone]};"
               f"dashed={int(dashed)};spacingLeft=16;fontSize={size};fontColor={colors['muted']};",
               f'<font color="{colors["text"]}"><b>{escape(title)}</b></font><br>{content}')

    picture("brand", (20, 18, 46, 50), data_uri("databricks.svg", ","))
    heading("title", (80, 10, width - 110, 40), diagram["title"], 29, bold=True)
    heading("subtitle", (80, 46, width - 110, 28), diagram["subtitle"], 17, "muted")
    for number, group in enumerate(diagram["groups"]):
        fill = colors["inner"] if group.get("inner") else colors["panel"]
        dashed = int(bool(group.get("dashed") or group.get("inner")))
        indent = group.get("label_x", group["box"][0] + 18) - group["box"][0] - 4
        vertex(f"group-{number}", group["box"],
               f"{base}fillColor={fill};strokeColor={colors[group['tone'] if dashed else 'border']};"
               f"dashed={dashed};verticalAlign=top;spacingLeft={indent};spacingTop=0;"
               f"fontSize=15;fontStyle=1;fontColor={colors[group['tone']]};", escape(group["label"]))
    for number, strip in enumerate(diagram["strips"]):
        vertex(f"strip-{number}", strip["box"],
               f"{base}fillColor={colors['card']};strokeColor={colors['border']};spacingLeft=14;"
               f"fontSize=15;fontColor={colors['muted']};",
               f"<b>{escape(strip['title'])}:</b> {escape(strip['text'])}")
    font = diagram["font"]
    for node in diagram["nodes"]:
        x, y, w, h = boxes[node["id"]]
        if "rows" in node:
            separator = ": " if w > 300 else "\n"
            lines = "\n".join(f"{name}{separator}{note}" for _, name, note in node["rows"]).split("\n")
        else:
            lines = node["lines"]
        content = "<br>".join(escape(line) for line in lines)
        size = 12 if len(lines) > 4 else font["line"]
        vertex(f"n-{node['id']}", boxes[node["id"]],
               f"{base}verticalAlign=top;spacingLeft=12;spacingTop=4;fillColor={colors['card']};"
               f"strokeColor={colors[node['tone']]};strokeWidth=1.6;fontSize={size};"
               f"fontColor={colors['muted']};",
               f'<div style="padding-left:50px;white-space:nowrap"><font color="{colors["text"]}" '
               f'style="font-size:{font["title"]}px"><b>{escape(node["title"])}</b></font><br>'
               f'<font color="{colors[node["tone"]]}" style="font-size:{font["tech"] - 2}px">'
               f'<b>{escape(node["tech"])}</b></font></div>'
               f'<div style="padding-top:4px">{content}</div>')
        if "rows" not in node:
            # Texto do estado em objeto próprio, para continuar editável.
            heading(f"state-{node['id']}", (x + 12, y + h - 31, w - 56, 26),
                    f"● {STATES[node['state']][0]}", font["chip"],
                    {"run": "ok", "impl": "accent", "off": "warn"}[node["state"]], True)
        encoded = base64.b64encode(glyph_file(node["icon"], node["tone"]).encode()).decode()
        picture(f"icon-{node['id']}", (x + 13, y + 12, 34, 34), f"data:image/svg+xml,{encoded}")
        if node.get("logo"):
            name, ratio, _ = LOGOS[node["logo"]]
            picture(f"logo-{node['id']}", (x + w - 10 - 20 * ratio, y + h - 28, 20 * ratio, 20),
                    data_uri(name, ","))
    dashes = {"data": "", "control": "dashed=1;dashPattern=1 3;", "off": "dashed=1;dashPattern=8 6;"}
    for edge in diagram["edges"]:
        points = route(edge, boxes)
        anchors = ""
        for name, (px, py), box in (("exit", points[0], boxes[edge["from"]]),
                                    ("entry", points[-1], boxes[edge["to"]])):
            anchors += (f"{name}X={(px - box[0]) / box[2]:g};{name}Y={(py - box[1]) / box[3]:g};"
                        f"{name}Dx=0;{name}Dy=0;")
        # Sem flowAnimation: ele traceja a linha e confundiria dados com ligação desligada.
        if len(points) > 2:
            position = f"labelBackgroundColor={colors['bg']};"
        elif points[0][1] == points[-1][1]:
            position = "labelBackgroundColor=none;verticalAlign=bottom;"
        else:
            position = "labelBackgroundColor=none;align=left;spacingLeft=8;"
        cell = ET.SubElement(
            root, "mxCell", id=f"e-{edge['id']}", edge="1", parent="1", value=edge.get("label", ""),
            source=f"n-{edge['from']}", target=f"n-{edge['to']}",
            style=f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;strokeWidth=2;"
            f"strokeColor={colors['line']};fontFamily=Segoe UI;fontSize=13;fontStyle=1;"
            f"fontColor={colors['text']};{position}{anchors}"
            f"{dashes[edge['kind']]}",
        )
        geometry = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        if "free" in edge:
            shift = sum(edge["free"]) / 2 - (points[0][0] + points[-1][0]) / 2
            ET.SubElement(geometry, "mxPoint", {"x": f"{shift:g}", "y": "0", "as": "offset"})
        if len(points) > 2:
            array = ET.SubElement(geometry, "Array", {"as": "points"})
            for x, y in points[1:-1]:
                ET.SubElement(array, "mxPoint", x=f"{x:g}", y=f"{y:g}")
    for number, panel in enumerate(diagram.get("panels", [])):
        boxed(f"panel-{number}", panel["box"], panel["title"], panel["lines"], panel["tone"], size=16)
    if "controls" in diagram:
        x, y, w, h = diagram["controls"]["box"]
        heading("controls-title", (x + 12, y, 700, 30), diagram["controls"]["label"], 16, "teal", True)
        items = diagram["controls"]["items"]
        step = w / len(items)
        for number, item in enumerate(items):
            boxed(f"control-{number}", (x + 8 + number * step, y + 32, step - 16, 46), item["title"],
                  [item["text"]], "teal", size=14)
    if "planned" in diagram:
        boxed("planned", diagram["planned"]["box"], diagram["planned"]["title"],
              diagram["planned"]["lines"], "muted", True, 15)
    boxed("caption", (18, height - FOOTER, width - 36, 52), diagram["caption"][0],
          [diagram["caption"][1]], "border", size=15)
    legend = "Linha cheia: dados · pontilhada: comando, registro ou consulta · tracejada: existe no código, "
    heading("legend", (26, height - 40, width - 50, 30), legend + "desligada por padrão", 15, "muted")
    ET.indent(file)
    return ET.tostring(file, encoding="unicode") + "\n"


def d2(diagram):
    """Fonte D2: mesmos nós, ligações e estados, com posicionamento automático."""
    colors = THEMES["light"]
    boxes = place(diagram)
    groups = [group["box"] for group in diagram["groups"]]

    def inside(box, outer):
        return (outer[0] <= box[0] and outer[1] <= box[1] and box is not outer
                and box[0] + box[2] <= outer[0] + outer[2] and box[1] + box[3] <= outer[1] + outer[3])

    def owner(box):
        """Menor grupo que contém a caixa."""
        found = [(g[2] * g[3], number) for number, g in enumerate(groups) if inside(box, g)]
        return min(found)[1] if found else None

    def group_path(number):
        parent = owner(groups[number])
        return f"g{number}" if parent is None else f"{group_path(parent)}.g{number}"

    def quote(value):
        return json.dumps(value, ensure_ascii=False)

    lines = [
        "# Gerado por scripts/generate_architecture_diagrams.py a partir de scripts/architecture_spec.py. Edite o modelo, não este arquivo,",
        "# se a mudança precisar chegar às demais saídas.",
        "vars: { d2-config: { layout-engine: elk; pad: 40 } }",
        "direction: right",
        "classes: {",
        f"  data: {{ style: {{ stroke: \"{colors['accent']}\"; stroke-width: 3; font-size: 20 }} }}",
        f"  control: {{ style: {{ stroke: \"{colors['line']}\"; stroke-width: 2; stroke-dash: 3; "
        "font-size: 20 } }",
        f"  off: {{ style: {{ stroke: \"{colors['warn']}\"; stroke-width: 2; stroke-dash: 9; "
        "font-size: 20 } }",
        "}",
        f"title: {quote(diagram['title'])} {{ shape: text; near: top-center; "
        "style: { font-size: 44; bold: true } }",
    ]
    for number, group in enumerate(diagram["groups"]):
        dash = "; stroke-dash: 5" if group.get("dashed") or group.get("inner") else ""
        lines += [
            f"{group_path(number)}: {quote(group['label'])} {{",
            f"  style: {{ fill: \"{colors['inner' if group.get('inner') else 'panel']}\"; "
            f"stroke: \"{colors[group['tone']]}\"; border-radius: 12; font-size: 24{dash} }}",
            "}",
        ]
    paths = {}
    for node in diagram["nodes"]:
        group = owner(boxes[node["id"]])
        paths[node["id"]] = node["id"] if group is None else f"{group_path(group)}.{node['id']}"
        rows = [f"{name}: {note}" for _, name, note in node.get("rows", [])] or node["lines"]
        label = "\n".join([node["title"], node["tech"], "", *rows, "", f"[{STATES[node['state']][0]}]"])
        lines += [
            f"{paths[node['id']]}: {quote(label)} {{",
            f"  icon: ../icons/glyph-{node['icon']}-{node['tone']}.svg",
            "  icon.near: top-left",
            "  label.near: center-center",
            "  width: 330",
            "  height: 230",
            f"  style: {{ fill: \"{colors['card']}\"; stroke: \"{colors[node['tone']]}\"; "
            f"font-color: \"{colors['text']}\"; border-radius: 10; font-size: 20 }}",
            "}",
        ]
    for edge in diagram["edges"]:
        label = f" {quote(edge['label'])}" if edge.get("label") else ""
        lines.append(f"{paths[edge['from']]} -> {paths[edge['to']]}:{label} {{ class: {edge['kind']} }}")
    return "\n".join(lines) + "\n"


def evidence_report():
    """Registro de evidências, com a linha atual de cada trecho."""
    lines = [
        "# Evidências da arquitetura",
        "",
        "Gerado por `scripts/generate_architecture_diagrams.py`. Cada linha foi localizada no código no momento da geração; se o",
        "trecho deixar de existir, a geração falha.",
        "",
        "| Estado | O que a evidência sustenta |",
        "|---|---|",
        *(f"| {name} | {note} |" for name, note in STATES.values()),
        "",
        "Nenhum estado significa operação contínua em produção.",
        "",
        "Os ambientes registrados são três, todos por execução manual: "
        + "; ".join(f"{name} ({note})" for _, name, note in ENVIRONMENTS) + ".",
    ]
    for diagram in reversed(DIAGRAMS):
        titles = {node["id"]: node["title"] for node in diagram["nodes"]}
        name = "técnica" if diagram["id"] == "technical" else "executiva"
        lines += ["", f"## Vista {name}", "", "### Componentes", "",
                  "| ID | Componente | Estado | Evidência |", "|---|---|---|---|"]
        for number, node in enumerate(diagram["nodes"], start=1):
            found = "<br>".join(f"`{locate(item)}`" for item in dict.fromkeys(node["evidence"]))
            lines.append(f"| C{number:02} | {node['title']} | {STATES[node['state']][0]} | {found} |")
        lines += ["", "### Ligações", "", "| ID | De | Para | Tipo | Evidência |", "|---|---|---|---|---|"]
        for number, edge in enumerate(diagram["edges"], start=1):
            lines.append(f"| L{number:02} | {titles[edge['from']]} | {titles[edge['to']]} | "
                         f"{KINDS[edge['kind']]} | `{locate(edge['evidence'])}` |")
        extra = diagram.get("controls", {}).get("items") or diagram.get("panels")
        lines += ["", "### Controles" if "controls" in diagram else "### Quadros", "",
                  "| Item | Evidência |", "|---|---|"]
        for item in extra:
            found = "<br>".join(f"`{locate(reference)}`" for reference in item["evidence"])
            lines.append(f"| {item['title']} | {found} |")
        lines += ["", "### Roteiro da animação", "", "| Cena | Título | Duração | Ligações ativas | Texto |",
                  "|---|---|---|---|---|"]
        for number, scene in enumerate(diagram["scenes"], start=1):
            lines.append(f"| {number} | {scene['title']} | {scene['seconds']:g} s | "
                         f"{', '.join(scene['edges'])} | {scene['text']} |")
    return "\n".join(lines) + "\n"


def text_outputs(diagram):
    return {
        "architecture.svg": static_svg(diagram),
        "architecture.html": html_page(diagram),
        "architecture.drawio": drawio(diagram),
        "architecture.d2": d2(diagram),
    }


def english_outputs():
    """Vista executiva em inglês, na mesma pasta da versão em português."""
    return {"architecture.en.html": html_page(EXECUTIVE_EN)}


def dashboard_outputs():
    return {f"architecture.{lang}.html": html_page(item) for lang, item in DASHBOARD.items()}


def save_gif(frames, path):
    """Grava em cada quadro só os pixels que mudaram; os demais ficam transparentes.

    Os quadros usam a mesma paleta, com o índice 255 livre para a transparência.
    """
    from PIL import GifImagePlugin, Image, ImageChops

    clear = 255
    with path.open("wb") as stream:
        header, _ = GifImagePlugin.getheader(frames[0], info={"loop": 0, "duration": FRAME_MS})
        stream.writelines(header)
        previous = None
        for frame in frames:
            image, offset, extra = frame, (0, 0), {}
            if previous is not None:
                left, right = (Image.frombytes("L", item.size, item.tobytes())
                               for item in (previous, frame))
                changed = ImageChops.difference(left, right).point(lambda value: 255 * (value > 0))
                box = changed.getbbox() or (0, 0, 1, 1)
                delta = Image.new("L", frame.size, clear)
                delta.paste(right, mask=changed)
                image = Image.frombytes("P", (box[2] - box[0], box[3] - box[1]),
                                        delta.crop(box).tobytes())
                offset, extra = box[:2], {"transparency": clear}
            stream.writelines(GifImagePlugin.getdata(image, offset, duration=FRAME_MS, disposal=1,
                                                     **extra))
            previous = frame
        stream.write(b";")


def render_png(diagram, folder):
    """PNG a partir do SVG."""
    from playwright.sync_api import sync_playwright

    width, height = diagram["size"]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport={"width": width, "height": height},
                                      device_scale_factor=2, offline=True)
        page = context.new_page()
        page.goto((folder / "architecture.svg").as_uri())
        page.screenshot(path=str(folder / "architecture.png"))
        browser.close()


def render_gif(diagram, html):
    """GIF quadro a quadro, com o mesmo desenho e tempo do HTML."""
    from PIL import Image
    from playwright.sync_api import sync_playwright

    width, height = diagram["size"]
    gif_height = round(height * GIF_WIDTH / width)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        # O desenho é ampliado pelo navegador, e não a imagem, para o texto do GIF ficar nítido.
        context = browser.new_context(viewport={"width": GIF_WIDTH, "height": gif_height}, offline=True)
        page = context.new_page()
        page.goto(html.as_uri())
        page.evaluate("diagram.prepareExport('dark')")

        def shot(second):
            page.evaluate("t => diagram.seek(t)", second)
            return Image.open(io.BytesIO(page.screenshot())).convert("RGB")

        # A paleta única reúne uma amostra de cada cena, para as cores não oscilarem.
        samples, start = [], 0
        for scene in diagram["scenes"]:
            samples.append(shot(start + scene["seconds"] / 2))
            start += scene["seconds"]
        sheet = Image.new("RGB", (GIF_WIDTH, gif_height * len(samples)))
        for number, sample in enumerate(samples):
            sheet.paste(sample, (0, gif_height * number))
        # As cores do tema entram exatas; as demais posições ficam para bordas e transições.
        fixed = sorted({*THEMES["dark"].values(), "#FF3621", "#3776AB", "#0078D4"})
        values = [int(color[n:n + 2], 16) for color in fixed for n in (1, 3, 5)]
        values += sheet.quantize(255 - len(fixed), dither=Image.Dither.NONE).getpalette()
        palette = Image.new("P", (1, 1))
        palette.putpalette((values + values[:3] * 256)[:255 * 3] + values[:3])
        frames = [
            shot(number * FRAME_MS / 1000).quantize(palette=palette, dither=Image.Dither.NONE)
            for number in range(round(start * 1000 / FRAME_MS))
        ]
        browser.close()
    save_gif(frames, html.with_suffix(".gif"))


def main():
    parser = argparse.ArgumentParser(description="Gera as vistas animadas da arquitetura.")
    parser.add_argument("--text-only", action="store_true", help="Não gera PNG nem GIF.")
    parser.add_argument("--only", choices=[diagram["id"] for diagram in DIAGRAMS])
    args = parser.parse_args()
    for diagram in DIAGRAMS:
        for node in diagram["nodes"]:
            target = ICON_DIR / f"glyph-{node['icon']}-{node['tone']}.svg"
            target.write_text(glyph_file(node["icon"], node["tone"]), encoding="utf-8", newline="\n")
    (OUTPUT / "EVIDENCE.md").write_text(evidence_report(), encoding="utf-8", newline="\n")
    for name, content in dashboard_outputs().items():
        (DASHBOARD_OUTPUT / name).write_text(content, encoding="utf-8", newline="\n")
    for diagram in DIAGRAMS:
        if args.only not in (None, diagram["id"]):
            continue
        folder = OUTPUT / diagram["id"]
        folder.mkdir(parents=True, exist_ok=True)
        outputs = text_outputs(diagram) | (english_outputs() if diagram["id"] == "executive" else {})
        for name, content in outputs.items():
            (folder / name).write_text(content, encoding="utf-8", newline="\n")
        if not args.text_only:
            render_png(diagram, folder)
            render_gif(diagram, folder / "architecture.html")
            if diagram["id"] == "executive":
                render_gif(EXECUTIVE_EN, folder / "architecture.en.html")
        print(f"Gerado: {folder.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
