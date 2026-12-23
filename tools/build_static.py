# -*- coding: utf-8 -*-
"""Gera o index.html estático (GitHub Pages) a partir das mesmas fontes
usadas pela versão Flask.

    python tools/build_static.py

A página resultante roda inteira no navegador: decodifica e codifica o
save com pako, e guarda o histórico no localStorage.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "web_src")
sys.path.insert(0, ROOT)


def read(name: str) -> str:
    with open(os.path.join(SRC, name), encoding="utf-8") as fh:
        return fh.read()


def game_data_js() -> str:
    from app.calculators.ancient_calc import (
        LOG_SCALED, RATIO_TO_MAIN, SOLOMON_COEF, SOLOMON_EXP,
    )
    from app.calculators.hero_calc import (
        ASCENSION_HERO_ID, ASCENSION_HERO_LEVEL, UPGRADE_MILESTONES,
    )
    from app.calculators.outsider_calc import BASELINE, BORB_MIN_HZE, RATIOS
    from app.data import game_data as g

    def const(name, value):
        return f"const {name} = {json.dumps(value, ensure_ascii=False)};\n"

    out = "// Gerado por tools/build_static.py a partir de app/ — não editar à mão.\n"
    out += const("HERO_NAMES", g.HERO_NAMES)
    out += const("ANCIENT_NAMES", g.ANCIENT_NAMES)
    out += const("ANCIENT_EFFECTS", g.ANCIENT_EFFECTS)
    out += const("OUTSIDER_NAMES", g.OUTSIDER_NAMES)
    out += const("OUTSIDER_EFFECTS", g.OUTSIDER_EFFECTS)
    out += const("ANCIENT_LINEAR_COST", sorted(g.ANCIENT_LINEAR_COST))
    out += const("OUTSIDER_LINEAR_COST", sorted(g.OUTSIDER_LINEAR_COST))
    out += const("OUTSIDER_SOFT_CAP", g.OUTSIDER_SOFT_CAP)
    out += const("SKILL_ANCIENTS", sorted(g.SKILL_ANCIENTS))
    out += const("OUT_RATIOS", RATIOS)
    out += const("OUT_BASELINE", BASELINE)
    out += const("BORB_MIN_HZE", BORB_MIN_HZE)
    out += const("ANC_RATIOS", RATIO_TO_MAIN)
    out += const("ANC_LOG", LOG_SCALED)
    out += f"const SOLOMON_COEF = {SOLOMON_COEF}, SOLOMON_EXP = {SOLOMON_EXP};\n"
    out += const("MILESTONES", list(UPGRADE_MILESTONES))
    out += (f"const ASCENSION_HERO_ID = {ASCENSION_HERO_ID}, "
            f"ASCENSION_HERO_LEVEL = {ASCENSION_HERO_LEVEL};\n")
    return out


def shared_ui_js() -> str:
    """Extrai do app.js as funções de interface compartilhadas."""
    raw = read("app.js")

    regexes: list[str] = []

    def stash(match):
        regexes.append(match.group(0))
        return f"__RE{len(regexes) - 1}__"

    src = re.sub(r"/\[[^\]]*\]/[gimsuy]*", stash, raw)

    wanted = [
        "fmt", "esc", "busy", "switchTab", "toggleSidebar", "closeSidebar",
        "renderDashboard", "renderHistory", "renderHeroes", "startHeroEdit",
        "cancelHeroEdit", "renderAncients", "renderOutsiders", "renderPlan",
        "renderHeroPlan", "renderLevelCard", "loadCharts", "toast", "renderAll",
        "closeClipboardModal", "doCopy",
    ]

    def grab(name: str) -> str:
        match = re.search(r"^(?:async\s+)?function\s+" + name + r"\s*\(", src, re.M)
        if not match:
            raise SystemExit(f"função não encontrada em app.js: {name}")
        start = src.index("{", match.end() - 1)
        depth, pos, quote = 0, start, None
        while pos < len(src):
            char = src[pos]
            if quote:
                if char == "\\":
                    pos += 2
                    continue
                if char == quote:
                    quote = None
            elif char in "\"'`":
                quote = char
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return src[match.start():pos + 1]
            pos += 1
        raise SystemExit(f"chaves desbalanceadas em {name}")

    body = "\n\n".join(grab(name) for name in wanted)
    return re.sub(r"__RE(\d+)__", lambda m: regexes[int(m.group(1))], body)


def static_body() -> str:
    body = read("body.html")
    body = (body
            .replace("{{ save_name }}", "nenhum save carregado")
            .replace("{% if load_error %}Sem save{% else %}Save carregado{% endif %}", "Sem save")
            .replace("{{ app_version }}", version()))
    body = re.sub(r"\{%\s*if load_error\s*%\}.*?\{%\s*endif\s*%\}", "", body, flags=re.S)

    if "{{" in body or "{%" in body:
        raise SystemExit("sobrou marcação Jinja no HTML estático")

    body = body.replace(
        '<a class="btn" href="/export/download">Baixar .txt</a>',
        '<button class="btn" onclick="exportSave()">Baixar .txt</button>')
    body = body.replace(
        """<button class="btn" onclick="document.getElementById('import-box').value=''">Limpar</button>""",
        """<button class="btn" onclick="document.getElementById('import-box').value=''">Limpar</button>
        <button class="btn" onclick="clearHistory()">Apagar histórico</button>""")
    body = body.replace("Gravar em exported_saves/", "Baixar arquivo do save")

    banner = """      <div class="banner">
        <svg class="banner-icon" width="15" height="15" viewBox="0 0 16 16" fill="currentColor"><path d="M8 1a7 7 0 100 14A7 7 0 008 1zm-.75 3h1.5v1.5h-1.5V4zm0 3h1.5v5h-1.5V7z"/></svg>
        <div>
          <strong>Versão web.</strong> Tudo roda no seu navegador — nenhum save é enviado para servidor algum.
          Cole o save na aba <strong>Importar / Exportar</strong> para começar.
          O histórico fica salvo só neste navegador.
        </div>
      </div>

"""
    return body.replace('      <div class="stats-grid">', banner + '      <div class="stats-grid">', 1)


def version() -> str:
    from app import __version__
    return __version__


def main() -> None:
    css = read("base.css") + read("extra.css")
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="dark">
<meta name="description" content="Editor e calculadora de save do Clicker Heroes: veja heróis, ancients e outsiders e descubra o que subir conforme o seu estilo de jogo. Roda inteiro no navegador.">
<title>Calculadora Clicker Heroes</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>&#9876;</text></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js" defer></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/pako/2.1.0/pako.min.js" defer></script>
<style>
{css}</style>
</head>
<body>

{static_body()}
<script>
{game_data_js()}
</script>
<script>
const TAB_LABELS = {{
  dashboard: ['Dashboard',   'Resumo do save atual'],
  heroes:    ['Heróis',      'Níveis e gilds'],
  ancients:  ['Ancients',    'Distribuição de Hero Souls'],
  outsiders: ['Outsiders',   'Distribuição de Ancient Souls'],
  optimizer: ['Otimizador',  'O que subir agora'],
  graphs:    ['Gráficos',    'Evolução ao longo do tempo'],
  editor:    ['Importar / Exportar', 'Entrada e saída do save'],
}};

let chartsLoaded = false, optimizerLoaded = false;
let HAS_SAVE = false;
const chartInstances = {{}};

{shared_ui_js()}

{read("standalone.js")}

document.addEventListener('DOMContentLoaded', () => {{
  renderAll();
  document.getElementById('save-dot').style.background = 'var(--red)';
}});

document.getElementById('clipboard-modal').addEventListener('click', function (e) {{
  if (e.target === this) closeClipboardModal();
}});

document.addEventListener('keydown', e => {{
  if (e.key === 'Escape') {{ closeClipboardModal(); closeSidebar(); }}
}});
</script>
</body>
</html>
"""
    out = os.path.join(ROOT, "index.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"index.html gerado ({len(html):,} bytes)".replace(",", "."))


if __name__ == "__main__":
    main()
