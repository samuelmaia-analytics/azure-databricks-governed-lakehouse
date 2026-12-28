"""Gera os diagramas de arquitetura em SVG, Draw.io, HTML, PNG e GIF.

Uso:
    python scripts/generate_architecture_diagrams.py               # todos os formatos
    python scripts/generate_architecture_diagrams.py --text-only   # sem PNG e GIF

PNG e GIF exigem Pillow e Playwright com o Chromium instalado. Nada é enviado para fora.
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

from architecture_spec import DASHBOARD, DIAGRAMS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "architecture"
DASHBOARD_OUTPUT = ROOT / "app" / "assets" / "diagrams"
TEMPLATE = Path(__file__).with_name("architecture_template.html")
FONT = "'Segoe UI', 'Source Sans 3', Arial, sans-serif"
GIF_WIDTH = 1280
FRAME_MS = 100

# Mesmos tons do dashboard (app/design_system.py), mais as camadas.
THEMES = {
    "light": {
        "bg": "#FFFFFF", "panel": "#F5F7F9", "card": "#FFFFFF", "border": "#C9D2DB",
        "line": "#7B8A99", "text": "#17212C", "muted": "#51606F", "accent": "#0B62B0",
        "ok": "#166534", "bad": "#B3261E", "bronze": "#9A5B2C", "silver": "#5C6B7A",
        "gold": "#856300", "on": "#FFFFFF",
    },
    "dark": {
        "bg": "#0F1720", "panel": "#131D28", "card": "#1B2733", "border": "#3A4958",
        "line": "#7F90A1", "text": "#E8EDF2", "muted": "#A9B6C4", "accent": "#5BA7EE",
        "ok": "#5CC98A", "bad": "#F0938A", "bronze": "#D08B55", "silver": "#B4C0CC",
        "gold": "#E0B93F", "on": "#0F1720",
    },
}

# Símbolos próprios, em uma grade de 24 px. Não são logotipos dos produtos.
ICONS = {
    "file": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "table": "M4 6c0-4 16-4 16 0v12c0 4-16 4-16 0zM4 6c0 4 16 4 16 0M4 12c0 4 16 4 16 0",
    "checks": "M4 6l2 2 3-4M4 13l2 2 3-4M4 20l2 2 3-4M13 6h7M13 13h7M13 20h7",
    "shield": "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5",
    "alert": "M12 4l9 16H3zM12 10v5M12 17.5v.5",
    "package": "M12 3l8 4v10l-8 4-8-4V7zM4 7l8 4 8-4M12 11v10",
    "monitor": "M3 4h18v12H3zM9 20h6M12 16v4M7 13V10M11 13V7M15 13V9",
    "play": "M12 3a9 9 0 1 0 .01 0M10 8l6 4-6 4z",
    "clock": "M12 3a9 9 0 1 0 .01 0M12 7v5l4 2",
    "bell": "M6 17V11a6 6 0 0 1 12 0v6l2 1H4zM10 21h4",
    "search": "M10 4a6 6 0 1 0 .01 0M15 15l6 6",
    "flask": "M9 3h6M10 3v6l-5 10c0 2 14 2 14 0L14 9V3M8 14h8",
    "cloud": "M7 18a4 4 0 0 1 0-8 5 5 0 0 1 10-1 4 4 0 0 1 0 9z",
}
DASHES = {"data": "", "control": "3 6", "inactive": "12 8"}
LEGEND = (
    ("data", "Dados"),
    ("control", "Comando ou registro"),
    ("inactive", "Existe no código, não ativada"),
)
LEGEND_EN = {
    "Dados": "Data",
    "Comando ou registro": "Command or record",
    "Aprovado": "Approved",
    "Erro ou recusa": "Error or refusal",
}
# Textos da página HTML.
LABELS = {
    "pt": {
        "html_lang": "pt-BR", "controls": "Controles da animação", "play": "Iniciar",
        "pause": "Pausar", "restart": "Reiniciar", "previous": "Etapa anterior",
        "next": "Próxima etapa", "speed": "Velocidade", "slow": "Lenta", "normal": "Normal",
        "fast": "Rápida", "dark": "Tema escuro", "light": "Tema claro",
        "reduced": "Movimento reduzido", "diagram": "Diagrama", "details": "Detalhes",
        "hint": "Selecione um componente do diagrama para ver o que ele faz.",
        "steps": "Etapas em texto", "of": "de", "where": "Onde está: ", "open": "ver detalhes",
    },
    "en": {
        "html_lang": "en", "controls": "Animation controls", "play": "Play",
        "pause": "Pause", "restart": "Restart", "previous": "Previous step",
        "next": "Next step", "speed": "Speed", "slow": "Slow", "normal": "Normal",
        "fast": "Fast", "dark": "Dark theme", "light": "Light theme",
        "reduced": "Reduced motion", "diagram": "Diagram", "details": "Details",
        "hint": "Select a component in the diagram to see what it does.",
        "steps": "Steps as text", "of": "of", "where": "Where: ", "open": "see details",
    },
}


def place(diagram):
    """Devolve a caixa (x, y, largura, altura) de cada nó."""
    size = diagram["node"]
    return {
        node["id"]: (
            diagram["columns"][node["at"][0]],
            diagram["rows"][node["at"][1]],
            size["w"],
            size["h"],
        )
        for node in diagram["nodes"]
    }


def route(edge, boxes):
    """Pontos da ligação: reta entre vizinhos, ou com uma dobra horizontal em ``bend``."""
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


def path_data(points):
    return "M" + " L".join(f"{x:g} {y:g}" for x, y in points)


def text(x, y, content, size, color="text", weight=400, extra=""):
    return (
        f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" '
        f'fill="var(--{color})"{extra}>{escape(content)}</text>'
    )


def node_svg(node, box, size):
    x, y, w, h = box
    title_y = y + 38
    parts = [
        f'<g class="node" id="n-{node["id"]}" data-id="{node["id"]}">',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="var(--card)" '
        'stroke="var(--border)" stroke-width="1.5"/>',
        f'<rect x="{x}" y="{y + 14}" width="5" height="{h - 28}" rx="2" '
        f'fill="var(--{node["tone"]})"/>',
        f'<rect class="glow" x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="none" '
        'stroke="none" stroke-width="3.5"/>',
        f'<path d="{ICONS[node["icon"]]}" transform="translate({x + 16} {title_y - 20}) scale(1.08)" '
        f'fill="none" stroke="var(--{node["tone"]})" stroke-width="1.7" stroke-linecap="round" '
        'stroke-linejoin="round"/>',
        text(x + 50, title_y, node["title"], size["title"], weight=600),
    ]
    line_y = title_y + 16
    if node.get("tech"):
        line_y = title_y + 27
        parts.append(text(x + 18, line_y, node["tech"], size["tech"], node["tone"], 600))
    step = size["line"] + 5
    for number, line in enumerate(node["lines"], start=1):
        offset = 5 if node.get("tech") else 14
        parts.append(text(x + 18, line_y + offset + step * number, line, size["line"], "muted"))
    return "".join(parts) + "</g>"


def band_svg(band):
    x, y, w, h = band["box"]
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="var(--panel)" '
        'stroke="var(--border)"/>'
    ]
    if h <= 40:
        parts.append(
            f'<text x="{x + 16}" y="{y + 26}" font-size="16" fill="var(--muted)">'
            f'<tspan font-weight="600" fill="var(--text)">{escape(band["title"])}:</tspan> '
            f'{escape(band["text"])}</text>'
        )
        return "".join(parts)
    lines = band["text"].split("|")
    small = h < 80
    size, gap, first = (16, 22, 26) if small else (19, 27, 38)
    parts.append(text(x + 18, y + first, band["title"], 17 if small else 22, weight=600))
    parts += [
        text(x + 18, y + first + gap * n + (0 if small else 6), line, size, "muted")
        for n, line in enumerate(lines, start=1)
    ]
    return "".join(parts)


def build_svg(diagram):
    """Desenho com cores em variáveis; cada saída resolve ou herda o tema."""
    width, height = diagram["size"]
    boxes = place(diagram)
    parts = [
        f'<rect width="{width}" height="{height}" fill="var(--bg)"/>',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" '
        'fill="var(--line)"/></marker></defs>',
    ]
    if not diagram.get("embed"):  # No dashboard, a página já traz o título.
        parts.append(text(35, 48, diagram["title"], 30, weight=700))
        parts.append(text(35, 80, diagram["subtitle"], 19, "muted"))
    for group in diagram["groups"]:
        x, y, w, h = group["box"]
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="var(--panel)" '
            'stroke="var(--border)" stroke-width="1.5"/>'
        )
        parts.append(text(group.get("label_x", x + 22), y + 28, group["label"], 17, "muted", 600))
    parts += [band_svg(band) for band in diagram["bands"]]
    for edge in diagram["edges"]:
        d = path_data(route(edge, boxes))
        dash = DASHES[edge["kind"]]
        parts.append(
            f'<path d="{d}" fill="none" stroke="var(--line)" stroke-width="2.2" '
            f'stroke-dasharray="{dash or "none"}" marker-end="url(#arrow)"/>'
            f'<path class="lit" id="e-{edge["id"]}" d="{d}" fill="none" stroke="none" '
            'stroke-width="4"/>'
        )
    parts += [node_svg(node, boxes[node["id"]], diagram["node"]) for node in diagram["nodes"]]
    parts.append('<g id="particles"></g><g id="pill"></g>')

    margin = 10 if diagram.get("embed") else 19
    translate = LEGEND_EN if diagram.get("lang") == "en" else {}
    bar = height - 126
    title, caption = diagram["static_caption"]
    parts.append(
        f'<rect x="{margin}" y="{bar}" width="{width - 2 * margin}" height="68" rx="10" fill="var(--panel)" '
        'stroke="var(--border)"/>'
        '<g id="caption">'
        + text(40, bar + 28, title, 20, weight=700, extra=' id="caption-title"')
        + text(40, bar + 54, caption, 18, "muted", extra=' id="caption-text"')
        + "</g>"
    )
    x, y = 35, height - 26
    used = {edge["kind"] for edge in diagram["edges"]}
    for kind, label in LEGEND:
        if kind not in used:
            continue
        label = translate.get(label, label)
        parts.append(
            f'<path d="M{x} {y - 5}h44" stroke="var(--line)" stroke-width="2.2" fill="none" '
            f'stroke-dasharray="{DASHES[kind] or "none"}" marker-end="url(#arrow)"/>'
        )
        parts.append(text(x + 54, y, label, 16, "muted"))
        x += 54 + len(label) * 8.5 + 40
    for tone, label in (("ok", "Aprovado"), ("bad", "Erro ou recusa")):
        label = translate.get(label, label)
        parts.append(f'<circle cx="{x + 7}" cy="{y - 5}" r="7" fill="var(--{tone})"/>')
        parts.append(text(x + 22, y, label, 16, "muted"))
        x += 22 + len(label) * 8.5 + 32
    return "".join(parts)


def svg_document(diagram, body, attributes=""):
    width, height = diagram["size"]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'font-family="{FONT}"{attributes}>{body}</svg>'
    )


def static_svg(diagram, theme="light"):
    """SVG para documentos: cores fixas, porque nem todo programa entende variáveis CSS."""
    width, height = diagram["size"]
    head = f'<title>{escape(diagram["title"])}</title><desc>{escape(diagram["subtitle"])}</desc>'
    body = re.sub(r"var\(--(\w+)\)", lambda m: THEMES[theme][m[1]], build_svg(diagram))
    attributes = f' width="{width}" height="{height}" role="img"'
    return svg_document(diagram, head + body, attributes) + "\n"


def html_page(diagram):
    boxes = place(diagram)
    labels = LABELS[diagram.get("lang", "pt")]
    data = {
        "labels": labels,
        "nodes": {
            node["id"]: {
                "title": node["title"],
                "tech": node.get("tech", ""),
                "detail": node["detail"],
                "code": node.get("code", ""),
                "box": boxes[node["id"]],
            }
            for node in diagram["nodes"]
        },
        "scenes": diagram["scenes"],
    }
    themes = "".join(
        f':root[data-theme="{name}"]{{color-scheme:{name};'
        + "".join(f"--{key}:{value};" for key, value in colors.items())
        + "}"
        for name, colors in THEMES.items()
    )
    steps = "".join(
        f"<li><strong>{escape(scene['title'])}.</strong> {escape(scene['text'])}</li>"
        for scene in diagram["scenes"]
    )
    values = {
        "TITLE": escape(diagram["title"]),
        "SUBTITLE": escape(diagram["subtitle"]),
        "THEMES": themes,
        "SVG": svg_document(diagram, build_svg(diagram), ' id="stage" role="group"'),
        "STEPS": steps,
        "EMBED": " data-embed" if diagram.get("embed") else "",
        **{f"L_{key}": escape(value) for key, value in labels.items()},
        "DATA": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"),
    }
    template = TEMPLATE.read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], template)


def drawio(diagram):
    """Arquivo editável: caixas, grupos e ligações são objetos nativos do Draw.io."""
    colors = THEMES["light"]
    width, height = diagram["size"]
    boxes = place(diagram)
    file = ET.Element("mxfile", host="app.diagrams.net")
    page = ET.SubElement(file, "diagram", id=diagram["id"], name=diagram["title"])
    model = ET.SubElement(
        page, "mxGraphModel", grid="1", gridSize="10", page="1", pageScale="1",
        pageWidth=str(width), pageHeight=str(height), background=colors["bg"],
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    def vertex(identifier, box, style, value=""):
        cell = ET.SubElement(
            root, "mxCell", id=identifier, value=value, style=style, vertex="1", parent="1"
        )
        x, y, w, h = (f"{number:g}" for number in box)
        ET.SubElement(cell, "mxGeometry", {"x": x, "y": y, "width": w, "height": h, "as": "geometry"})

    label = "text;html=1;align=left;verticalAlign=middle;whiteSpace=wrap;fontFamily=Segoe UI;"
    base = "rounded=1;arcSize=6;html=1;whiteSpace=wrap;align=left;fontFamily=Segoe UI;"
    panel = f"{base}fillColor={colors['panel']};strokeColor={colors['border']};"
    vertex("title", (35, 14, 1500, 44), f"{label}fontSize=30;fontStyle=1;fontColor={colors['text']};",
           escape(diagram["title"]))
    vertex("subtitle", (35, 58, 1500, 30), f"{label}fontSize=19;fontColor={colors['muted']};",
           escape(diagram["subtitle"]))
    for number, group in enumerate(diagram["groups"]):
        vertex(f"group-{number}", group["box"],
               f"{panel}verticalAlign=top;spacingLeft=18;spacingTop=6;fontSize=17;fontStyle=1;"
               f"fontColor={colors['muted']};", escape(group["label"]))
    for number, band in enumerate(diagram["bands"]):
        separator = ": " if band["box"][3] <= 40 else "<br>"
        content = "<br>".join(escape(line) for line in band["text"].split("|"))
        vertex(f"band-{number}", band["box"],
               f"{panel}verticalAlign=middle;spacingLeft=14;fontSize=16;fontColor={colors['muted']};",
               f"<b>{escape(band['title'])}</b>{separator}{content}")
    size = diagram["node"]
    for node in diagram["nodes"]:
        x, y, w, h = boxes[node["id"]]
        tone = colors[node["tone"]]
        tech = f'<br><b><font color="{tone}">{escape(node["tech"])}</font></b>' if node.get("tech") else ""
        lines = "<br>".join(escape(line) for line in node["lines"])
        vertex(f"n-{node['id']}", boxes[node["id"]],
               f"{base}verticalAlign=middle;spacingLeft=16;fillColor={colors['card']};"
               f"strokeColor={tone};strokeWidth=2;fontSize={size['line']};fontColor={colors['muted']};",
               f'<font color="{colors["text"]}" style="font-size:{size["title"]}px"><b>'
               f'{escape(node["title"])}</b></font>{tech}<br>{lines}')
        icon = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">'
            f'<path d="{ICONS[node["icon"]]}" fill="none" stroke="{tone}" stroke-width="1.7"/></svg>'
        )
        # O Draw.io separa estilos por ";" e, por isso, usa data URI sem o trecho ";base64".
        image = "data:image/svg+xml," + base64.b64encode(icon.encode()).decode()
        vertex(f"icon-{node['id']}", (x + w - 36, y + 12, 24, 24), f"shape=image;image={image};")
    dashes = {"data": "", "control": "dashed=1;dashPattern=1 3;", "inactive": "dashed=1;dashPattern=8 6;"}
    for edge in diagram["edges"]:
        points = route(edge, boxes)
        anchors = ""
        for name, (px, py), box in (
            ("exit", points[0], boxes[edge["from"]]), ("entry", points[-1], boxes[edge["to"]])
        ):
            anchors += (
                f"{name}X={(px - box[0]) / box[2]:g};{name}Y={(py - box[1]) / box[3]:g};"
                f"{name}Dx=0;{name}Dy=0;"
            )
        animated = "" if edge["kind"] == "inactive" else "flowAnimation=1;"
        cell = ET.SubElement(
            root, "mxCell", id=f"e-{edge['id']}", edge="1", parent="1",
            source=f"n-{edge['from']}", target=f"n-{edge['to']}",
            style=f"edgeStyle=orthogonalEdgeStyle;html=1;endArrow=block;strokeWidth=2;"
            f"strokeColor={colors['line']};{anchors}{dashes[edge['kind']]}{animated}",
        )
        geometry = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
        if len(points) > 2:
            array = ET.SubElement(geometry, "Array", {"as": "points"})
            for x, y in points[1:-1]:
                ET.SubElement(array, "mxPoint", x=f"{x:g}", y=f"{y:g}")
    x = 35
    for kind, name in LEGEND:
        if kind in {edge["kind"] for edge in diagram["edges"]}:
            cell = ET.SubElement(
                root, "mxCell", id=f"legend-{kind}", edge="1", parent="1",
                style=f"html=1;endArrow=block;strokeWidth=2;strokeColor={colors['line']};{dashes[kind]}",
            )
            geometry = ET.SubElement(cell, "mxGeometry", {"relative": "1", "as": "geometry"})
            y = str(height - 31)
            ET.SubElement(geometry, "mxPoint", {"x": f"{x:g}", "y": y, "as": "sourcePoint"})
            ET.SubElement(geometry, "mxPoint", {"x": f"{x + 44:g}", "y": y, "as": "targetPoint"})
            vertex(f"legend-text-{kind}", (x + 54, height - 46, 260, 30),
                   f"{label}fontSize=16;fontColor={colors['muted']};", escape(name))
            x += 330
    ET.indent(file)
    return ET.tostring(file, encoding="unicode") + "\n"


def text_outputs(diagram):
    return {
        "architecture.svg": static_svg(diagram),
        "architecture.html": html_page(diagram),
        "architecture.drawio": drawio(diagram),
    }


def dashboard_outputs():
    return {f"architecture.{lang}.html": html_page(item) for lang, item in DASHBOARD.items()}


def render_images(diagram, folder):
    """PNG a partir do SVG; GIF quadro a quadro, com o mesmo desenho e tempo do HTML."""
    from PIL import Image
    from playwright.sync_api import sync_playwright

    width, height = diagram["size"]
    gif_height = round(height * GIF_WIDTH / width)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
        page.goto((folder / "architecture.svg").as_uri())
        page.screenshot(path=str(folder / "architecture.png"))

        page = browser.new_page(viewport={"width": GIF_WIDTH, "height": gif_height})
        page.goto((folder / "architecture.html").as_uri())
        page.evaluate("diagram.prepareExport('dark')")
        total = sum(scene["seconds"] for scene in diagram["scenes"])
        frames = []
        palette = None
        # A paleta única reúne uma amostra de cada cena, para as cores não oscilarem.
        samples, start = [], 0
        for scene in diagram["scenes"]:
            page.evaluate("t => diagram.seek(t)", start + scene["seconds"] / 2)
            samples.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB"))
            start += scene["seconds"]
        sheet = Image.new("RGB", (GIF_WIDTH, gif_height * len(samples)))
        for number, sample in enumerate(samples):
            sheet.paste(sample, (0, gif_height * number))
        palette = sheet.quantize(128, dither=Image.Dither.NONE)
        for number in range(round(total * 1000 / FRAME_MS)):
            page.evaluate("t => diagram.seek(t)", number * FRAME_MS / 1000)
            frame = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
            frames.append(frame.quantize(palette=palette, dither=Image.Dither.NONE))
        browser.close()
    frames[0].save(
        folder / "architecture.gif", save_all=True, append_images=frames[1:],
        duration=FRAME_MS, loop=0, optimize=False,
    )


def main():
    parser = argparse.ArgumentParser(description="Gera os diagramas de arquitetura.")
    parser.add_argument("--text-only", action="store_true", help="Não gera PNG nem GIF.")
    parser.add_argument("--only", choices=[diagram["id"] for diagram in DIAGRAMS])
    args = parser.parse_args()
    DASHBOARD_OUTPUT.mkdir(exist_ok=True)
    for name, content in dashboard_outputs().items():
        (DASHBOARD_OUTPUT / name).write_text(content, encoding="utf-8", newline="\n")
    print(f"Gerado: {DASHBOARD_OUTPUT.relative_to(ROOT)}")
    for diagram in DIAGRAMS:
        if args.only not in (None, diagram["id"]):
            continue
        folder = OUTPUT / diagram["id"]
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in text_outputs(diagram).items():
            (folder / name).write_text(content, encoding="utf-8", newline="\n")
        if not args.text_only:
            render_images(diagram, folder)
        print(f"Gerado: {folder.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
