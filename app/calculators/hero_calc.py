# -*- coding: utf-8 -*-
"""Recomendações de heróis: em quem subir nível e onde colocar os gilds."""
from app.data.game_data import HERO_NAMES, hero_name

#: Níveis em que cada herói ganha um upgrade.
UPGRADE_MILESTONES = (10, 25, 50, 75, 100, 125, 150, 175, 200)

#: Amenhotep no nível 150 libera a habilidade Ascensão.
ASCENSION_HERO_ID = 20
ASCENSION_HERO_LEVEL = 150


def next_milestone(level: int) -> int | None:
    for milestone in UPGRADE_MILESTONES:
        if level < milestone:
            return milestone
    return None


def optimize_heroes(heroes: list[dict], playstyle: str = "idle") -> dict:
    """Monta o plano de heróis a partir da lista já normalizada do save."""
    owned = [h for h in heroes if _level(h) > 0]
    highest_owned = max((int(h["id"]) for h in owned), default=0)

    # Gilds vão todos para o herói mais avançado disponível.
    gild_target = highest_owned
    gilded = [h for h in heroes if _epic(h) > 0]
    gilds_total = sum(_epic(h) for h in heroes)
    gilds_on_target = next((_epic(h) for h in heroes if int(h["id"]) == gild_target), 0)
    gilds_misplaced = gilds_total - gilds_on_target

    # Próximo herói a contratar.
    next_hire = next(
        (hid for hid in sorted(HERO_NAMES) if hid > highest_owned),
        None,
    )

    # Heróis perto de um upgrade — ganho barato imediato.
    quick_wins = []
    for hero in sorted(owned, key=lambda h: -int(h["id"]))[:12]:
        level = _level(hero)
        milestone = next_milestone(level)
        if milestone and milestone - level <= 25:
            quick_wins.append({
                "id": int(hero["id"]),
                "name": hero_name(hero["id"]),
                "level": level,
                "target": milestone,
                "missing": milestone - level,
            })
    quick_wins.sort(key=lambda q: q["missing"])

    actions = []
    if gild_target:
        actions.append({
            "kind": "gild",
            "title": f"Mover os gilds para {hero_name(gild_target)}",
            "detail": (
                f"{gilds_misplaced} de {gilds_total} gilds estão em outros heróis. "
                "Segure Q e clique no herói para mover todos de uma vez."
            ) if gilds_misplaced > 0 else
            f"Todos os {gilds_total} gilds já estão no herói certo.",
            "done": gilds_misplaced == 0 and gilds_total > 0,
        })

    amen = next((h for h in heroes if int(h["id"]) == ASCENSION_HERO_ID), None)
    if amen is not None and _level(amen) < ASCENSION_HERO_LEVEL:
        actions.append({
            "kind": "skill",
            "title": f"Subir {hero_name(ASCENSION_HERO_ID)} até o nível {ASCENSION_HERO_LEVEL}",
            "detail": (
                f"Nível atual: {_level(amen)}. É o que libera a habilidade de Ascensão."
            ),
            "done": False,
        })

    if next_hire:
        actions.append({
            "kind": "hire",
            "title": f"Contratar {hero_name(next_hire)}",
            "detail": "Cada herói novo entrega mais DPS que subir muito o anterior.",
            "done": False,
        })

    for win in quick_wins[:4]:
        actions.append({
            "kind": "level",
            "title": f"{win['name']} → nível {win['target']}",
            "detail": f"Faltam {win['missing']} níveis para o próximo upgrade.",
            "done": False,
        })

    return {
        "gild_target": gild_target,
        "gild_target_name": hero_name(gild_target) if gild_target else None,
        "gilds_total": gilds_total,
        "gilds_on_target": gilds_on_target,
        "gilds_misplaced": gilds_misplaced,
        "gilded_count": len(gilded),
        "next_hire": next_hire,
        "next_hire_name": hero_name(next_hire) if next_hire else None,
        "owned_count": len(owned),
        "quick_wins": quick_wins,
        "actions": actions,
        "playstyle": playstyle,
    }


def _level(hero: dict) -> int:
    try:
        return int(float(hero.get("level", 0)))
    except (TypeError, ValueError):
        return 0


def _epic(hero: dict) -> int:
    try:
        return int(float(hero.get("epicLevel", 0)))
    except (TypeError, ValueError):
        return 0
