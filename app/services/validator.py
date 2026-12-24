# -*- coding: utf-8 -*-
"""Validação da estrutura de um save decodificado."""
from app.utils.numbers import to_float

REQUIRED_FIELDS = [
    "heroCollection",
    "ancients",
    "outsiders",
    "heroSouls",
    "ancientSoulsTotal",
    "highestFinishedZonePersist",
    "gold",
]

NUMERIC_FIELDS = [
    "heroSouls",
    "ancientSoulsTotal",
    "highestFinishedZonePersist",
    "gold",
]


def _is_number(value) -> bool:
    if value is None or value == "":
        return False
    try:
        return float(str(value)) == float(str(value))  # descarta NaN
    except (TypeError, ValueError):
        return False


def validate_save(data: dict) -> list[str]:
    """Devolve a lista de erros. Lista vazia = save válido."""
    errors: list[str] = []

    if not isinstance(data, dict):
        return ["O save decodificado não é um objeto JSON."]

    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"Campo obrigatório ausente: '{field}'")

    for container, inner in (
        ("heroCollection", "heroes"),
        ("ancients", "ancients"),
        ("outsiders", "outsiders"),
    ):
        node = data.get(container)
        if node is None:
            continue
        if not isinstance(node, dict):
            errors.append(f"'{container}' deveria ser um objeto.")
            continue
        collection = node.get(inner)
        if collection is not None and not isinstance(collection, dict):
            errors.append(f"'{container}.{inner}' deveria ser um objeto.")

    for field in NUMERIC_FIELDS:
        if field not in data:
            continue
        raw = data[field]
        try:
            float(str(raw))
        except (TypeError, ValueError):
            errors.append(f"'{field}' deveria ser numérico (valor atual: {raw!r})")

    zone = to_float(data.get("highestFinishedZonePersist", 0))
    if zone < 0:
        errors.append("A zona não pode ser negativa.")

    for hid, hero in (data.get("heroCollection", {}).get("heroes", {}) or {}).items():
        if isinstance(hero, dict) and to_float(hero.get("level", 0)) < 0:
            errors.append(f"Herói {hid} com nível negativo.")

    return errors


def validation_report(data: dict) -> list[dict]:
    """Versão amigável para a interface: lista de checagens com status."""
    errors = validate_save(data)
    heroes = (data.get("heroCollection", {}) or {}).get("heroes", {}) or {}
    ancients = (data.get("ancients", {}) or {}).get("ancients", {}) or {}
    outsiders = (data.get("outsiders", {}) or {}).get("outsiders", {}) or {}

    checks = [
        ("Coleção de heróis presente", len(heroes) > 0, False),
        ("Dados de ancients presentes", isinstance(ancients, dict), False),
        ("Dados de outsiders presentes", isinstance(outsiders, dict), False),
        ("Zona é numérica", _is_number(data.get("highestFinishedZonePersist")), False),
        ("Ancient Souls é numérico", _is_number(data.get("ancientSoulsTotal")), False),
        ("Campo de ouro presente", data.get("gold") not in (None, ""), False),
        ("Transcensões válidas", to_float(data.get("numberOfTranscensions", 0)) >= 0, True),
        ("Estrutura sem erros", not errors, False),
    ]

    return [
        {"label": label, "ok": bool(ok), "warn": warn}
        for label, ok, warn in checks
    ]
