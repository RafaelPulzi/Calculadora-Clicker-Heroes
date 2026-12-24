# -*- coding: utf-8 -*-
"""Gera templates/index.html (versão Flask) a partir de web_src/.

    python tools/build_template.py
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "web_src")
sys.path.insert(0, ROOT)

from tools.gamedata_js import game_data_js  # noqa: E402


def read(name: str) -> str:
    with open(os.path.join(SRC, name), encoding="utf-8") as fh:
        return fh.read()


def main() -> None:
    css = read("base.css") + read("extra.css")
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="dark">
<title>Calculadora Clicker Heroes</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>&#9876;</text></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js" defer></script>
<style>
{css}</style>
</head>
<body>

{read("body.html")}
<script>
window.__SAVE_DATA__    = {{{{ save_data | tojson }}}};
window.__SAVE_HISTORY__ = {{{{ history | tojson }}}};
</script>
<script>
{game_data_js()}</script>
<script>
{read("app.js")}</script>
</body>
</html>
"""
    out = os.path.join(ROOT, "templates", "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"templates/index.html gerado ({len(html):,} bytes)".replace(",", "."))


if __name__ == "__main__":
    main()
