# -*- coding: utf-8 -*-
"""Otimizador de níveis de Ancients.

Âncora do modelo: a regra clássica da comunidade
``Hero Souls não gastos = (nível de Siyalatas + 1)²``
— ou seja, ``Siyalatas ≈ √HS − 1``. Para builds active a mesma âncora
vale para Fragsworth.

Os ancients de suporte (Atman, Dora, Bubos, Chronos, Dogcog, Fortuna,
Kumawakamaru) têm ganho decrescente e por isso crescem com o logaritmo
do ancient principal, e não proporcionalmente. Os coeficientes abaixo
são uma aproximação prática das tabelas de referência: servem como
ponto de partida, não como ótimo matemático.
"""
import math

from app.data.game_data import (
    ANCIENT_EFFECTS,
    ANCIENT_LINEAR_COST,
    ANCIENT_NAMES,
    SKILL_ANCIENTS,
    ancient_name,
)

PLAYSTYLES = ("idle", "active", "hybrid")

#: Proporções em relação ao ancient principal.
RATIO_TO_MAIN = {
    "idle": {5: 1.00, 4: 0.93, 28: 1.00, 8: 0.93, 9: 0.93, 32: 0.90},
    "active": {19: 1.00, 15: 0.80, 29: 0.80, 28: 1.00, 8: 0.93, 9: 0.93, 10: 0.80},
    "hybrid": {5: 0.70, 4: 0.65, 19: 1.00, 15: 0.80, 29: 0.80, 28: 1.00, 8: 0.93, 9: 0.93},
}

#: Ancients de ganho decrescente: nível ≈ coef × ln(principal).
LOG_SCALED = {
    21: 2.0,   # Kumawakamaru
    13: 2.0,   # Atman
    14: 2.4,   # Dora
    18: 2.8,   # Bubos
    17: 1.2,   # Chronos
    11: 1.6,   # Dogcog
    12: 1.6,   # Fortuna
}

#: Solomon escala sublinearmente com o principal.
SOLOMON_COEF = 1.15
SOLOMON_EXP = 0.80


def ancient_cost(ancient_id: int, level: int) -> int:
    """Custo total em Hero Souls do nível 0 até ``level``."""
    level = int(level)
    if level <= 0:
        return 0
    if int(ancient_id) in ANCIENT_LINEAR_COST:
        return level
    return level * (level + 1) // 2


def main_level_from_hs(hero_souls: float) -> int:
    """``Siyalatas/Fragsworth ≈ √HS − 1``."""
    hs = float(hero_souls or 0)
    if hs <= 1:
        return 0
    return max(0, int(math.sqrt(hs)) - 1)


def optimize_ancients(
    hero_souls: float,
    current_ancients: dict | None = None,
    playstyle: str = "idle",
    spent_hero_souls: float = 0.0,
) -> dict:
    """Calcula os níveis recomendados de ancients.

    Args:
        hero_souls: Hero Souls não gastos (``heroSouls`` do save).
        current_ancients: ``{"5": {"level": 100}, ...}``.
        playstyle: ``idle`` | ``active`` | ``hybrid``.
        spent_hero_souls: HS já investidos nos ancients.
    """
    current_ancients = current_ancients or {}
    playstyle = playstyle if playstyle in PLAYSTYLES else "idle"

    unspent = max(0.0, float(hero_souls or 0))
    spent = max(0.0, float(spent_hero_souls or 0))
    total_hs = unspent + spent

    main = main_level_from_hs(total_hs)
    plan: dict[int, int] = {}

    for aid, ratio in RATIO_TO_MAIN[playstyle].items():
        plan[aid] = max(0, int(main * ratio))

    if main > 1:
        ln_main = math.log(main)
        for aid, coef in LOG_SCALED.items():
            plan[aid] = max(0, int(coef * ln_main))
        plan[3] = max(0, int(SOLOMON_COEF * (main ** SOLOMON_EXP)))

    # Morgulis recebe toda a sobra (1 HS por nível, bônus proporcional).
    planned_cost = sum(ancient_cost(aid, lvl) for aid, lvl in plan.items())
    leftover = int(max(0.0, total_hs - planned_cost))
    plan[16] = leftover

    return _build_result(plan, current_ancients, main, unspent, total_hs, playstyle)


def _build_result(plan, current, main, unspent, total_hs, playstyle) -> dict:
    recommendations = []
    total_delta_cost = 0

    for aid in sorted(set(plan) | set(_int_keys(current))):
        if aid in SKILL_ANCIENTS and aid not in plan:
            continue
        raw = current.get(str(aid)) or current.get(aid) or {}
        try:
            cur_level = int(float(raw.get("level", 0)))
        except (TypeError, ValueError):
            cur_level = 0

        if aid not in plan:
            # Ancient existente fora do plano: mantém como está.
            new_level = cur_level
        else:
            # Hero Souls gastos não voltam: nunca sugerir rebaixar um ancient.
            new_level = max(cur_level, int(plan[aid]))

        delta_cost = max(0, ancient_cost(aid, new_level) - ancient_cost(aid, cur_level))
        total_delta_cost += delta_cost

        recommendations.append({
            "id": aid,
            "name": ancient_name(aid),
            "effect": ANCIENT_EFFECTS.get(aid, ""),
            "current": cur_level,
            "recommended": new_level,
            "delta": new_level - cur_level,
            "hs_cost": delta_cost,
            "affordable": delta_cost <= unspent,
            "in_plan": aid in plan,
        })

    recommendations.sort(key=lambda r: (-abs(r["delta"]), r["name"]))

    return {
        "recommendations": recommendations,
        "main_level": main,
        "main_name": "Fragsworth" if playstyle == "active" else "Siyalatas",
        "hs_available": unspent,
        "hs_total": total_hs,
        "total_hs_needed": total_delta_cost,
        "affordable": total_delta_cost <= unspent,
        "playstyle": playstyle,
        "notes": _notes(playstyle, main),
    }


def _int_keys(mapping) -> list[int]:
    out = []
    for key in mapping or {}:
        try:
            out.append(int(key))
        except (TypeError, ValueError):
            continue
    return [k for k in out if k in ANCIENT_NAMES]


def _notes(playstyle: str, main: int) -> list[str]:
    notes = [
        "Base do cálculo: Hero Souls não gastos ≈ (nível do principal + 1)².",
    ]
    if playstyle == "idle":
        notes.append("Idle: Siyalatas e Argaiv puxam a build; Libertas, Mammon e Mimzee seguem em 93%.")
    elif playstyle == "active":
        notes.append("Active: Fragsworth é o principal; Bhaal e Juggernaut ficam em 80% dele.")
    else:
        notes.append("Híbrida: Fragsworth como principal e os ancients idle em cerca de 70%.")
    notes.append("Ancients de habilidade (Vaagur, Chawedo, Berserker…) ficam a seu critério.")
    if main == 0:
        notes.append("Com os Hero Souls atuais ainda não dá para montar uma build — ascenda primeiro.")
    return notes
