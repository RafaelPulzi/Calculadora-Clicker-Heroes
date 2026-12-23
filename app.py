# -*- coding: utf-8 -*-
"""Entrada legada.

A aplicação foi reorganizada no pacote ``app/`` na versão 1.0.
Este arquivo existe só para quem ainda roda ``python app.py``.
"""
from run import app  # noqa: F401

if __name__ == "__main__":
    print("app.py foi substituído por run.py — iniciando mesmo assim.\n")
    app.run(host="127.0.0.1", port=5000, debug=True)
