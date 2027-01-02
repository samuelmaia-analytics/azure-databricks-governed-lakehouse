"""Valida os artefatos gerados e grava VALIDATION.md. Termina com erro se algo reprovar.

Uso, com o ambiente de arquitetura:
    python scripts/validate_architecture_diagrams.py

As quantidades são lidas do código com o Python do projeto (.venv); nenhuma sessão Spark é aberta.
"""

import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

import generate_architecture_diagrams as build
from architecture_spec import DASHBOARD, DIAGRAMS, EXECUTIVE_EN, TECHNICAL
from PIL import Image, ImageChops, ImageStat
from PIL import __version__ as pillow_version
from playwright.sync_api import sync_playwright

ROOT, OUTPUT = build.ROOT, build.OUTPUT
SVG_NS = "http://www.w3.org/2000/svg"
RESULTS = []
PAGES = {name: build.DASHBOARD_OUTPUT / name for name in build.dashboard_outputs()}
ENGLISH_PAGE = OUTPUT / "executive" / "architecture.en.html"
SOURCES = [*Path(__file__).parent.glob("*architecture*")]

COUNTS = """
import json
from src.bronze.ingest import DATASETS
from src.gold_to_serving import AGGREGATES, GOLD_TABLES
from src.quality.checks import REFERENTIAL_CHECKS, UNIQUENESS_CHECKS
from src.quality.publication_gate import DEFAULT_POLICY, PublicationStatus
from src.quality.rules import get_rules
print(json.dumps({
    "datasets": len(DATASETS), "rules": sum(len(get_rules(name)) for name in DATASETS),
    "references": len(REFERENTIAL_CHECKS), "keys": len(UNIQUENESS_CHECKS),
    "gold": len(GOLD_TABLES), "aggregates": len(AGGREGATES),
    "rate": DEFAULT_POLICY.max_error_rate, "status": [item.value for item in PublicationStatus],
}))
"""

# Categorias de conteúdo que não podem aparecer em nenhum artefato.
RESTRICTED = {
    "e-mail": r"[\w.+-]+@[\w-]+\.[a-z]{2,}",
    "caminho de usuário": r"[A-Za-z]:[\\/]+Users|/home/\w|/Users/\w",
    "chave ou token": r"sk-[A-Za-z0-9]{16,}|gh[pousr]_\w{20,}|dapi[0-9a-f]{20,}|AKIA[0-9A-Z]{16}|"
    r"AccountKey=|BEGIN [A-Z ]*PRIVATE KEY|eyJ[\w-]{20,}\.",
    "GUID": r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    "host de nuvem": r"adb-\d+|\w+\.(?:azuredatabricks|core\.windows|cloud\.databricks)\.\w+",
    "endereço IP": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
}
REAL_RESULT = r"\b\d{1,3}(?:\.\d{3})+\b"


def check(name, passed, detail):
    RESULTS.append((name, bool(passed), detail))
    print(("APROVADA  " if passed else "REPROVADA ") + f"{name}: {detail}")


def luminance(value):
    channels = [int(value[n:n + 2], 16) / 255 for n in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first, second):
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def blend(front, back, alpha):
    pairs = ((int(front[n:n + 2], 16), int(back[n:n + 2], 16)) for n in (1, 3, 5))
    return "#" + "".join(f"{round(a * alpha + b * (1 - alpha)):02X}" for a, b in pairs)


def check_model():
    count = 0

    def visit(value):
        nonlocal count
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "evidence":
                    for reference in [item] if isinstance(item, tuple) else item:
                        build.locate(reference)
                        count += 1
                else:
                    visit(item)
        elif isinstance(value, list | tuple):
            for item in value:
                visit(item)

    visit(DIAGRAMS)
    check("Evidências no código", True, f"{count} referências localizadas")

    problems = []
    for diagram in (*DIAGRAMS, EXECUTIVE_EN, *DASHBOARD.values()):
        nodes = {node["id"] for node in diagram["nodes"]}
        edges = {edge["id"]: edge for edge in diagram["edges"]}
        problems += [e for e, edge in edges.items() if not {edge["from"], edge["to"]} <= nodes]
        for scene in diagram["scenes"]:
            problems += [scene["title"]] * (not set(scene["nodes"]) <= nodes)
            problems += [name for name in scene["edges"] if edges[name]["kind"] == "off"]
        moving = {name for scene in diagram["scenes"] for name in scene["edges"]}
        problems += [e for e, edge in edges.items() if edge["kind"] != "off" and e not in moving]
    check("Coerência do modelo", not problems,
          problems or "toda ligação ativa aparece na animação; ligação desligada nunca anima")

    python = ROOT / ".venv" / "Scripts" / "python.exe"
    run = subprocess.run([python, "-c", COUNTS], cwd=ROOT, capture_output=True, text=True, timeout=60)
    found = json.loads(run.stdout)
    nodes = {node["id"]: " ".join([node["tech"], *node["lines"], node["detail"]])
             for node in TECHNICAL["nodes"]}
    expected = [
        ("source", f"{found['datasets']} conjuntos"), ("bronze", f"{found['datasets']} tabelas"),
        ("quality", f"{found['rules']} regras"), ("quality", f"{found['references']} referências"),
        ("quality", f"{found['keys']} chaves"), ("gate", f"{found['rate']:.0%}"),
        *(("gate", status) for status in found["status"]), ("silver", f"{found['datasets']} tabelas"),
        ("gold", f"{found['gold']} tabelas"), ("serving", f"{found['aggregates']} agregados"),
    ]
    wrong = [item for item in expected if item[1] not in nodes[item[0]]]
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    label = TECHNICAL["groups"][0]["label"]
    for package, name in (("pyspark", "PySpark"), ("delta-spark", "Delta Lake")):
        version = re.search(rf"^{package}==(\S+)", requirements, re.M)[1]
        wrong += [] if f"{name} {version}" in label else [(package, version)]
    check("Quantidades e versões iguais às do código", not wrong,
          wrong or f"{len(expected) + 2} valores lidos de src/ e requirements.txt")


def check_files():
    stale, external, broken = [], [], []
    for diagram in DIAGRAMS:
        folder = OUTPUT / diagram["id"]
        for name, content in build.text_outputs(diagram).items():
            if (folder / name).read_text(encoding="utf-8") != content:
                stale.append(f"{diagram['id']}/{name}")
        svg = (folder / "architecture.svg").read_text(encoding="utf-8")
        page = (folder / "architecture.html").read_text(encoding="utf-8")
        root = ET.fromstring(svg)
        if list(root.iter(f"{{{SVG_NS}}}script")) or "<!--" in svg:
            broken.append("SVG com script ou comentário")
        cells = list(ET.parse(folder / "architecture.drawio").iter("mxCell"))
        identifiers = [cell.get("id") for cell in cells]
        links = {cell.get(end) for cell in cells for end in ("source", "target", "parent")} - {None}
        if len(set(identifiers)) != len(identifiers) or not links <= set(identifiers):
            broken.append("Draw.io com ID repetido ou ligação sem destino")
        for text in (svg, page):
            external += re.findall(r"https?://[^\s\"'<]+|@import|url\((?!#)", text.replace(SVG_NS, ""))
    pages = {ENGLISH_PAGE: build.english_outputs()[ENGLISH_PAGE.name],
             **{PAGES[name]: content for name, content in build.dashboard_outputs().items()}}
    for path, content in pages.items():
        page = path.read_text(encoding="utf-8")
        stale += [] if page == content else [path.name]
        external += re.findall(r"https?://[^\s\"'<]+|@import|url\((?!#)", page.replace(SVG_NS, ""))
    if (OUTPUT / "EVIDENCE.md").read_text(encoding="utf-8") != build.evidence_report():
        stale.append("EVIDENCE.md")
    check("Saídas iguais ao gerador", not stale, stale or "SVG, HTML, Draw.io, D2, dashboard e EVIDENCE.md")
    check("Estrutura de SVG e Draw.io", not broken, broken or "XML válido, IDs únicos, SVG sem scripts")
    check("Sem recurso externo", not external, external or "nenhuma URL carregável em SVG e HTML")

    d2 = shutil.which("d2") or r"C:\Program Files\D2\d2.exe"
    with tempfile.TemporaryDirectory() as folder:
        codes = [
            subprocess.run([d2, OUTPUT / diagram["id"] / "architecture.d2",
                            Path(folder) / f"{diagram['id']}.svg"], capture_output=True).returncode
            for diagram in DIAGRAMS
        ]
    version = subprocess.run([d2, "--version"], capture_output=True, text=True).stdout.strip()
    check("Compilação do D2", codes == [0, 0], f"D2 {version}, códigos de saída {codes}")


def check_restricted():
    found, scanned = [], 0
    for path in sorted([*OUTPUT.rglob("*"), *PAGES.values(), *SOURCES]):
        if path.is_dir() or "__pycache__" in path.parts or path.name == "VALIDATION.md":
            continue
        scanned += 1
        if path.suffix in (".png", ".gif"):
            with Image.open(path) as image:
                extra = set(image.info) - {"version", "background", "duration", "extension", "loop",
                                           "srgb", "gamma", "dpi", "transparency", "chromaticity",
                                           "disposal"}
            found += [f"{path.name}: metadado {name}" for name in extra]
            continue
        text = path.read_text(encoding="utf-8")
        # Números da base real são procurados só em texto: coordenadas também têm três decimais.
        if path.suffix != ".py" and path.parent.name != "icons":
            prose = re.sub(r'data:image/[^"\')]+|\b(?:d|transform)="[^"]*"|="[\d.]+"', "", text)
            found += [f"{path.name}: resultado da base real"] * bool(re.search(REAL_RESULT, prose))
        # O conteúdo dos ícones incorporados também é examinado.
        for encoded in set(re.findall(r"data:image/svg\+xml(?:;base64)?,([A-Za-z0-9+/=]+)", text)):
            text += base64.b64decode(encoded).decode("utf-8")
        text = re.sub(r"data:image/png(?:;base64)?,[A-Za-z0-9+/=]+", "", text)
        if path.suffix == ".py":
            text = re.sub(r"(?s)RESTRICTED = \{.*?\n\}", "", text)
        for label, pattern in RESTRICTED.items():
            found += [f"{path.name}: {label}"] * bool(re.search(pattern, text))
    check("Sem conteúdo restrito", not found, sorted(set(found)) or
          f"{scanned} arquivos, com metadados e ícones incorporados; {len(RESTRICTED) + 1} categorias")


def check_contrast():
    tones = ("accent", "teal", "ok", "bad", "warn", "bronze", "silver", "gold")
    lowest = (99, "")
    marks = (99, "")
    palettes = [(f"{theme}{' no dashboard' * embed}", colors)
                for embed in (False, True) for theme, colors in build.page_themes(embed).items()]
    for theme, colors in palettes:
        surfaces = {name: colors[name] for name in ("bg", "panel", "inner", "card")}
        for tone in ("accent", "ok", "bad"):  # Cartão com o destaque da cena.
            surfaces[f"destaque {tone}"] = blend(colors[tone], colors["card"], 0.1)
        for surface, back in surfaces.items():
            for front in ("text", "muted"):
                lowest = min(lowest, (contrast(colors[front], back), f"{theme}: {front} em {surface}"))
            marks = min(marks, (contrast(colors["line"], back), f"{theme}: linha em {surface}"))
        for tone in tones:
            for surface in ("card", "destaque accent", "destaque ok", "destaque bad"):
                lowest = min(lowest, (contrast(colors[tone], surfaces[surface]),
                                      f"{theme}: {tone} em {surface}"))
        for group in (g for diagram in DIAGRAMS for g in diagram["groups"]):
            back = colors["inner" if group.get("inner") else "panel"]
            lowest = min(lowest, (contrast(colors[group["tone"]], back), f"{theme}: título de grupo"))
        for tone in ("ok", "bad", "accent"):
            lowest = min(lowest, (contrast(colors["on"], colors[tone]), f"{theme}: selo {tone}"))
    check("Contraste de texto (mínimo 4,5:1)", lowest[0] >= 4.5, f"menor valor {lowest[0]:.2f}:1 ({lowest[1]})")
    check("Contraste das linhas (mínimo 3:1)", marks[0] >= 3, f"menor valor {marks[0]:.2f}:1 ({marks[1]})")


def check_images():
    for diagram in DIAGRAMS:
        folder = OUTPUT / diagram["id"]
        width, height = diagram["size"]
        with Image.open(folder / "architecture.png") as png:
            check(f"PNG {diagram['id']}", png.format == "PNG" and png.size == (2 * width, 2 * height),
                  f"{png.size[0]}×{png.size[1]}")
    for diagram, path in (*((item, OUTPUT / item["id"] / "architecture.gif") for item in DIAGRAMS),
                          (EXECUTIVE_EN, ENGLISH_PAGE.with_suffix(".gif"))):
        width, height = diagram["size"]
        seconds = sum(scene["seconds"] for scene in diagram["scenes"])
        with Image.open(path) as gif:
            durations, changed, largest, previous, first = [], 0, 0, None, None
            for number in range(gif.n_frames):
                gif.seek(number)
                frame = gif.convert("L").resize((400, round(400 * height / width)))
                durations.append(gif.info["duration"])
                if previous is not None:
                    change = ImageStat.Stat(ImageChops.difference(frame, previous)).mean[0]
                    changed += change > 0
                    largest = max(largest, change)
                previous, first = frame, first or frame
            loop = ImageStat.Stat(ImageChops.difference(first, previous)).mean[0]
            size = path.stat().st_size / 1_048_576
            good = (gif.format == "GIF" and gif.info.get("loop") == 0
                    and gif.size[0] == build.GIF_WIDTH and set(durations) == {build.FRAME_MS}
                    and abs(sum(durations) / 1000 - seconds) < 0.2 and changed > 0.95 * (gif.n_frames - 1))
            check(f"GIF {diagram['id']}", good,
                  f"{gif.size[0]}×{gif.size[1]}, {gif.n_frames} quadros de {build.FRAME_MS} ms "
                  f"({sum(durations) / 1000:.1f} s), {changed} mudanças entre quadros, ciclo infinito, "
                  f"{size:.1f} MB")
            # Escala de 0 a 255; um clarão de tela inteira passaria de 25 (10%).
            check(f"GIF {diagram['id']} sem clarões e sem corte", largest < 25 and loop < 25,
                  f"maior variação média entre quadros {largest:.2f} e, na volta do ciclo, {loop:.2f}, "
                  "em 255")


OVERFLOW = """[...document.querySelectorAll('[data-fit]')].filter(e => {
  const [low, high] = e.dataset.fit.split(',').map(Number), box = e.getBBox();
  return box.x < low - 0.5 || box.x + box.width > high + 0.5;
}).map(e => e.textContent)"""


def check_page(browser, diagram, path):
    name, embed = diagram["id"], diagram.get("embed", False)
    url = path.as_uri()
    requests, errors = [], []

    def watch(page):
        page.on("request", lambda r: requests.append(r.url)
                if not r.url.startswith(("file:", "data:")) else None)
        page.on("console", lambda message: errors.append(message.text))
        page.on("pageerror", lambda error: errors.append(str(error)))

    context = browser.new_context(viewport={"width": 1920, "height": 1200}, offline=True)
    page = context.new_page()
    watch(page)
    page.goto(url)
    state = lambda: page.evaluate("diagram.state()")  # noqa: E731
    failures = []

    def expect(label, passed):
        if not passed:
            failures.append(label)

    before = state()["time"]
    page.wait_for_function("t => diagram.state().time > t + 0.2", arg=before)
    page.click("#play")
    stopped = state()
    page.wait_for_timeout(250)
    expect("pausa", state()["time"] == stopped["time"] and not stopped["playing"])
    page.click("#restart")
    expect("reinício", state()["playing"] and state()["time"] < 1)
    page.click("#next")
    expect("próxima etapa", state()["scene"] == 1 and not state()["playing"])
    page.click("#previous")
    expect("etapa anterior", state()["scene"] == 0)
    page.locator("#seek").focus()
    page.keyboard.press("End")
    expect("seletor de etapa", state()["scene"] == len(diagram["scenes"]) - 1)

    def advance(speed):
        page.select_option("#speed", speed)
        page.click("#restart")
        page.wait_for_timeout(700)
        return state()["time"]

    expect("velocidade", advance("2") > 1.5 * advance("0.5"))
    page.click("#play")
    if embed:  # O dashboard escolhe o tema, e todos os componentes têm o mesmo estado.
        expect("controles ocultos", not any(page.is_visible(f"#{item}") for item in ("theme", "filter", "full")))
    else:
        theme = page.evaluate("document.documentElement.dataset.theme")
        page.click("#theme")
        expect("tema", page.evaluate("document.documentElement.dataset.theme") != theme)
        page.select_option("#filter", "run")
        expect("destaque por estado", page.get_attribute("#stage", "data-filter") == "run")
        page.select_option("#filter", "")
    page.evaluate("document.activeElement.blur()")
    page.keyboard.press("Space")
    expect("tecla espaço", state()["playing"])
    scene = state()["scene"]
    page.keyboard.press("ArrowRight")
    expect("tecla seta", state()["scene"] == scene + 1)
    node = page.locator(".node").first
    node.focus()
    page.keyboard.press("Enter")
    expect("detalhe por teclado", node.get_attribute("aria-pressed") == "true"
           and page.locator("#detail li").count() > 0)
    page.locator("#play").focus()
    page.keyboard.press("Tab")
    expect("foco visível", page.evaluate(
        "getComputedStyle(document.activeElement).outlineStyle") == "solid")
    unnamed = page.evaluate("""[...document.querySelectorAll('button,select,input,.node')].filter(e =>
      !(e.getAttribute('aria-label') || e.textContent.trim() || e.closest('label'))).length""")
    expect("nome acessível", unnamed == 0)
    check(f"HTML {name}: controles e teclado", not failures, failures or
          "pausa, reinício, etapas, seletor, velocidade, teclas, detalhes e foco"
          + ("" if embed else ", além de tema e destaque"))

    overflow = []
    for step in range(len(diagram["scenes"])):
        page.evaluate("n => diagram.seek(n)", sum(s["seconds"] for s in diagram["scenes"][:step]) + 1)
        overflow += page.evaluate(OVERFLOW)
    check(f"HTML {name}: textos dentro dos limites", not overflow, sorted(set(overflow)) or
          f"{page.locator('[data-fit]').count()} textos medidos em {len(diagram['scenes'])} cenas")

    images = page.evaluate("""Promise.all([...new Set([...document.querySelectorAll('image')].map(e =>
      e.getAttribute('href')))].map(src => new Promise(done => { const i = new Image();
      i.onload = () => done(i.naturalWidth > 0); i.onerror = () => done(false); i.src = src; })))""")
    check(f"HTML {name}: ícones carregados", images and all(images), f"{len(images)} logotipos distintos")

    wide = []
    for size in ((1920, 1080), (1366, 768), (768, 1024), (390, 844)):
        page.set_viewport_size({"width": size[0], "height": size[1]})
        if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
            wide.append(size)
    check(f"HTML {name}: larguras de tela", not wide, wide or
          "1920, 1366, 768 e 390 px; em telas estreitas, só o diagrama rola na horizontal")

    context = browser.new_context(reduced_motion="reduce", offline=True)
    page = context.new_page()
    watch(page)
    page.goto(url)
    first = page.evaluate("diagram.state()")
    page.wait_for_timeout(300)
    still = page.evaluate("diagram.state()")
    visible = page.evaluate("""[...document.querySelectorAll('#particles circle')].filter(e =>
      Number(e.getAttribute('opacity')) > 0).length""")
    check(f"HTML {name}: movimento reduzido",
          first["reduced"] and not first["playing"] and first["time"] == still["time"] and not visible,
          "segue a preferência do sistema: sem reprodução automática nem partículas")
    check(f"HTML {name}: funciona offline", not requests and not errors, (requests + errors) or
          "aberto do disco, sem rede; 0 tentativas de requisição e 0 erros de console")


def digest(path):
    """SHA-256 com quebra LF nos textos, como no repositório; o Git usa CRLF no Windows."""
    content = path.read_bytes()
    if path.suffix not in (".png", ".gif"):
        content = content.replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def report(browser_version):
    passed = sum(result[1] for result in RESULTS)
    lines = [
        "# Relatório de validação",
        "",
        "Gerado por `scripts/validate_architecture_diagrams.py`. A revisão visual, que depende de uma pessoa ou agente, está no",
        "[README](README.md#revisão-visual).",
        "",
        f"**{passed} de {len(RESULTS)} verificações aprovadas.** Python {sys.version.split()[0]}, "
        f"Pillow {pillow_version}, Chromium {browser_version}.",
        "",
        "| Verificação | Resultado | Detalhe |",
        "|---|---|---|",
        *(f"| {name} | {'APROVADA' if good else 'REPROVADA'} | {detail} |"
          for name, good, detail in RESULTS),
        "",
        "## Integridade dos artefatos",
        "",
        "O SHA-256 identifica o conteúdo validado, com quebra de linha LF nos textos, como no repositório.",
        "Ele não autoriza publicação.",
        "",
        "| Arquivo | SHA-256 |",
        "|---|---|",
    ]
    for diagram in DIAGRAMS:
        for path in sorted((OUTPUT / diagram["id"]).glob("architecture.*")):
            lines.append(f"| `{path.relative_to(OUTPUT).as_posix()}` | `{digest(path)}` |")
    for path in PAGES.values():
        lines.append(f"| `{path.relative_to(ROOT).as_posix()}` | `{digest(path)}` |")
    (OUTPUT / "VALIDATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return passed == len(RESULTS)


def main():
    check_model()
    check_files()
    check_restricted()
    check_contrast()
    check_images()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for diagram in DIAGRAMS:
            check_page(browser, diagram, OUTPUT / diagram["id"] / "architecture.html")
        check_page(browser, EXECUTIVE_EN, ENGLISH_PAGE)
        for lang, diagram in DASHBOARD.items():
            check_page(browser, diagram, PAGES[f"architecture.{lang}.html"])
        version = browser.version
        browser.close()
    raise SystemExit(0 if report(version) else 1)


if __name__ == "__main__":
    main()
