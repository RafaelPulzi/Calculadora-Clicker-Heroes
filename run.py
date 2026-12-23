"""Ponto de entrada da Calculadora Clicker Heroes.

Uso:
    python run.py
Depois abra http://127.0.0.1:5000
"""
import os
import webbrowser
from threading import Timer

from app import create_app

config_name = os.environ.get("CH_CONFIG", "config.DevelopmentConfig")
app = create_app(config_name)


def _open_browser():
    webbrowser.open_new("http://127.0.0.1:5000/")


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true" and not os.environ.get("CH_NO_BROWSER"):
        Timer(1.2, _open_browser).start()
    app.run(host="127.0.0.1", port=5000, debug=app.config.get("DEBUG", False))
