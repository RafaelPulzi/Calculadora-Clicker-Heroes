# -*- coding: utf-8 -*-
"""Utilidades numéricas para os números gigantes do Clicker Heroes."""


def clean_number(value):
    """Converte entrada (string ou número) para int/float.

    Aceita ``"1000"``, ``"1e100"``, ``"1.5e25"``, ``"1,5"``, ``42``.
    Devolve ``int`` quando o valor é inteiro e cabe com segurança.
    """
    if value is None or value == "":
        return 0
    try:
        text = str(value).strip().replace(" ", "")
        if "," in text and "." not in text:
            text = text.replace(",", ".")
        val = float(text)
    except (ValueError, TypeError):
        return 0

    if val != val or val in (float("inf"), float("-inf")):
        return 0
    if val.is_integer() and abs(val) < 1e15:
        return int(val)
    return val


def to_float(value, default: float = 0.0) -> float:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


def format_number(value) -> str:
    """Formata números grandes para exibição."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    if f >= 1e15:
        return f"{f:.2e}".replace("e+", "e")
    if f >= 1e9:
        return f"{f / 1e9:.1f}B"
    if f >= 1e6:
        return f"{f / 1e6:.1f}M"
    if f >= 1e3:
        return f"{f / 1e3:.1f}K"
    return f"{f:,.0f}".replace(",", ".")
