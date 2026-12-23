# -*- coding: utf-8 -*-
"""Otimizador de distribuição de Ancient Souls entre os Outsiders.

Custos reais do jogo:
  * Phandoryss  → 1 AS por nível  (cumulativo = nível)
  * Demais      → nível+1 AS      (cumulativo = n(n+1)/2)

As prioridades por estilo de jogo seguem o consenso da comunidade:
Phandoryss (DPS) e Ponyboy (Hero Souls primais) carregam o início;
Borb (menos monstros por zona) domina o late game; Chor'gorloth tem
teto prático; Xyliqil, K'Ariqua e Orphalas rendem pouco.
"""
from app.data.game_data import (
    OUTSIDER_EFFECTS,
    OUTSIDER_LINEAR_COST,
    OUTSIDER_NAMES,
    OUTSIDER_SOFT_CAP,
    outsider_name,
)

#: Fração das AS restantes destinada a cada outsider, por estilo.
#: Valores normalizados depois das alocações fixas.
RATIOS = {
    "idle": {3: 0.34, 5: 0.18, 6: 0.30, 7: 0.10, 10: 0.08},
    "active": {3: 0.46, 5: 0.22, 6: 0.14, 7: 0.10, 10: 0.08},
    "hybrid": {3: 0.40, 5: 0.20, 6: 0.22, 7: 0.10, 10: 0.08},
}

#: Níveis fixos baratos que valem a pena em qualquer build.
BASELINE = {8: 0, 9: 0, 1: 0}

#: Borb só compensa com HZE alto (muitos monstros por zona).
BORB_MIN_HZE = 12_000

PLAYSTYLES = ("idle", "active", "hybrid")


def outsider_cost(outsider_id: int, level: int) -> int:
    """Custo total em AS do nível 0 até ``level``."""
    if level <= 0:
        return 0
    if int(outsider_id) in OUTSIDER_LINEAR_COST:
        return int(level)
    return int(level) * (int(level) + 1) // 2


def affordable_level(outsider_id: int, budget: float) -> int:
    """Maior nível que cabe no orçamento (busca binária)."""
    if budget <= 0:
        return 0
    lo, hi = 0, 10_000_000
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if outsider_cost(outsider_id, mid) <= budget:
            lo = mid
        else:
            hi = mid - 1
    cap = OUTSIDER_SOFT_CAP.get(int(outsider_id))
    return min(lo, cap) if cap else lo


def optimize_outsiders(
    ancient_souls: float,
    current_outsiders: dict | None = None,
    hze: int = 0,
    playstyle: str = "idle",
) -> dict:
    """Calcula a distribuição recomendada de Ancient Souls.

    Args:
        ancient_souls: total de AS disponíveis (``ancientSoulsTotal``).
        current_outsiders: ``{"3": {"level": 10}, ...}`` vindo do save.
        hze: maior zona alcançada na transcensão atual.
        playstyle: ``idle`` | ``active`` | ``hybrid``.
    """
    current_outsiders = current_outsiders or {}
    playstyle = playstyle if playstyle in PLAYSTYLES else "idle"
    total_as = max(0, int(float(ancient_souls or 0)))
    use_borb = int(float(hze or 0)) >= BORB_MIN_HZE

    # 1) Chor'gorloth primeiro: barateia todos os ancients.
    chor_target = affordable_level(2, total_as * 0.12)
    plan: dict[int, int] = {2: chor_target}
    plan.update(BASELINE)

    spent = sum(outsider_cost(oid, lvl) for oid, lvl in plan.items())
    remaining = max(0, total_as - spent)

    # 2) Divide o restante pelos pesos do estilo escolhido.
    weights = dict(RATIOS[playstyle])
    if not use_borb:
        # Sem HZE para Borb, o peso dele vai para DPS e Hero Souls.
        borb_weight = weights.pop(6, 0)
        weights[3] = weights.get(3, 0) + borb_weight * 0.6
        weights[5] = weights.get(5, 0) + borb_weight * 0.4
        plan[6] = 0

    total_weight = sum(weights.values()) or 1.0
    for oid, weight in weights.items():
        budget = remaining * (weight / total_weight)
        plan[oid] = affordable_level(oid, budget)

    # 3) Sobra de AS por arredondamento vai para Phandoryss (custo linear).
    planned_cost = sum(outsider_cost(oid, lvl) for oid, lvl in plan.items())
    leftover = total_as - planned_cost
    if leftover > 0:
        plan[3] = affordable_level(3, outsider_cost(3, plan.get(3, 0)) + leftover)

    return _build_result(plan, current_outsiders, total_as, playstyle, use_borb, hze)


def _build_result(plan, current, total_as, playstyle, use_borb, hze) -> dict:
    recommendations = []
    for oid in sorted(OUTSIDER_NAMES):
        raw = current.get(str(oid)) or current.get(oid) or {}
        try:
            cur_level = int(float(raw.get("level", 0)))
        except (TypeError, ValueError):
            cur_level = 0
        new_level = int(plan.get(oid, cur_level))

        recommendations.append({
            "id": oid,
            "name": outsider_name(oid),
            "effect": OUTSIDER_EFFECTS.get(oid, ""),
            "current": cur_level,
            "recommended": new_level,
            "delta": new_level - cur_level,
            "cost": outsider_cost(oid, new_level),
            "cost_delta": outsider_cost(oid, new_level) - outsider_cost(oid, cur_level),
        })

    total_spent = sum(r["cost"] for r in recommendations)
    return {
        "recommendations": recommendations,
        "total_as": total_as,
        "total_as_spent": total_spent,
        "as_remaining": total_as - total_spent,
        "playstyle": playstyle,
        "use_borb": use_borb,
        "hze": int(float(hze or 0)),
        "notes": _notes(use_borb, playstyle),
    }


def _notes(use_borb: bool, playstyle: str) -> list[str]:
    notes = []
    if not use_borb:
        notes.append(
            f"Borb fica em 0: ele só compensa acima da zona {BORB_MIN_HZE:,}".replace(",", ".")
        )
    else:
        notes.append("Borb recebe parte grande das AS — reduzir monstros por zona é o maior ganho no late game.")
    if playstyle == "idle":
        notes.append("Build idle: Phandoryss e Borb priorizados; Ponyboy acelera as primeiras ascensões.")
    elif playstyle == "active":
        notes.append("Build active: Phandoryss carrega o DPS; Borb entra com menos peso.")
    else:
        notes.append("Build híbrida: equilíbrio entre DPS (Phandoryss) e progressão de zona (Borb).")
    notes.append("Xyliqil, K'Ariqua e Orphalas rendem pouco e ficam fora do plano.")
    return notes
