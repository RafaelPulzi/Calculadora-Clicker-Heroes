# -*- coding: utf-8 -*-
"""Normalização do save bruto para as estruturas usadas pela interface."""
from app.data.game_data import (
    ANCIENT_EFFECTS,
    ANCIENT_NAMES,
    OUTSIDER_EFFECTS,
    OUTSIDER_NAMES,
    ancient_name,
    hero_name,
    outsider_name,
)
from app.utils.numbers import to_float


def _int(value, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def parse_heroes(data: dict) -> list[dict]:
    raw = (data.get("heroCollection", {}) or {}).get("heroes", {}) or {}
    heroes = []
    for hid, hero in raw.items() if isinstance(raw, dict) else []:
        hero = hero if isinstance(hero, dict) else {}
        hero_id = _int(hero.get("id", hid))
        heroes.append({
            "id": hero_id,
            "name": hero_name(hero_id),
            "level": _int(hero.get("level", 0)),
            "epicLevel": _int(hero.get("epicLevel", 0)),
            "locked": bool(hero.get("locked", False)),
        })
    heroes.sort(key=lambda h: h["id"])
    return heroes


def parse_ancients(data: dict) -> list[dict]:
    raw = (data.get("ancients", {}) or {}).get("ancients", {}) or {}
    ancients = []
    for aid, ancient in raw.items() if isinstance(raw, dict) else []:
        ancient = ancient if isinstance(ancient, dict) else {}
        ancient_id = _int(ancient.get("id", aid))
        ancients.append({
            "id": ancient_id,
            "name": ancient_name(ancient_id),
            "effect": ANCIENT_EFFECTS.get(ancient_id, ""),
            "level": _int(ancient.get("level", 0)),
            "spentHeroSouls": str(ancient.get("spentHeroSouls", 0)),
        })
    ancients.sort(key=lambda a: -a["level"])
    return ancients


def parse_outsiders(data: dict) -> list[dict]:
    raw = (data.get("outsiders", {}) or {}).get("outsiders", {}) or {}
    outsiders = []
    seen = set()
    for oid, outsider in raw.items() if isinstance(raw, dict) else []:
        outsider = outsider if isinstance(outsider, dict) else {}
        outsider_id = _int(outsider.get("id", oid))
        if outsider_id not in OUTSIDER_NAMES:
            continue
        seen.add(outsider_id)
        outsiders.append({
            "id": outsider_id,
            "name": outsider_name(outsider_id),
            "effect": OUTSIDER_EFFECTS.get(outsider_id, ""),
            "level": _int(outsider.get("level", 0)),
            "spentAS": _int(outsider.get("spentAncientSouls", 0)),
        })
    for outsider_id in OUTSIDER_NAMES:
        if outsider_id not in seen:
            outsiders.append({
                "id": outsider_id,
                "name": outsider_name(outsider_id),
                "effect": OUTSIDER_EFFECTS.get(outsider_id, ""),
                "level": 0,
                "spentAS": 0,
            })
    outsiders.sort(key=lambda o: o["id"])
    return outsiders


def parse_stats(data: dict) -> dict:
    heroes = parse_heroes(data)
    return {
        "zone": _int(data.get("highestFinishedZonePersist", 0)),
        "highestZone": _int(data.get("transcendentHighestFinishedZone", 0)),
        "pretransHZ": _int(data.get("pretranscendentHighestFinishedZone", 0)),
        "heroSouls": str(data.get("heroSouls", 0)),
        "heroSoulsSpent": str(data.get("heroSoulsSpent", 0)),
        "ancientSouls": _int(data.get("ancientSoulsTotal", 0)),
        "gold": str(data.get("gold", 0)),
        "transcensions": _int(data.get("numberOfTranscensions", 0)),
        "ascensions": _int(data.get("numAscensionsThisTranscension", 0)),
        "rubies": _int(data.get("rubies", 0)),
        "totalHeroLevels": sum(h["level"] for h in heroes),
        "ownedHeroes": sum(1 for h in heroes if h["level"] > 0),
        "gilds": sum(h["epicLevel"] for h in heroes),
        "autoclickers": _int(data.get("autoclickers", 0)),
    }


def build_view_model(data: dict) -> dict:
    """Tudo o que o front precisa, em um único dicionário."""
    return {
        **parse_stats(data),
        "heroes": parse_heroes(data),
        "ancients": parse_ancients(data),
        "outsiders": parse_outsiders(data),
    }


def spent_hero_souls_total(data: dict) -> float:
    raw = (data.get("ancients", {}) or {}).get("ancients", {}) or {}
    total = 0.0
    for ancient in raw.values() if isinstance(raw, dict) else []:
        if isinstance(ancient, dict):
            total += to_float(ancient.get("spentHeroSouls", 0))
    return total
