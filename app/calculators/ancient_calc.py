# -*- coding: utf-8 -*-
"""Otimizador de níveis de Ancients.

Dois modelos, escolhidos automaticamente pela quantidade de Hero Souls:

**Clássico** (``HS`` até ~1e12, antes/no começo da transcendência)
    Regra da comunidade ``HS = (Siyalatas + 1)²`` — ou seja
    ``Siyalatas ≈ √HS − 1`` — e os demais ancients como uma fração
    *do nível* do principal (Libertas 0,93·Siya e assim por diante).

**Ordem de grandeza** (``HS`` acima de 1e12, end-game)
    A partir daí a regra de fração de nível quebra: ela gera planos que
    custam várias vezes o total de Hero Souls disponível. O jogo e a
    comunidade passam a usar razões sobre o **expoente**:
    ``nível = 10^(coef × log10(HS))``. Com Siyalatas em 0,5 isso dá
    ``√HS``, igual à regra clássica, mas Libertas/Mammon/Mimzee também
    ficam em 0,5 (e não em 0,93 do nível do Siyalatas), o que é a
    diferença que faz o plano caber no orçamento.

Custos conferidos na wiki (página "Ancients"); ver
``app.data.game_data.ANCIENT_COST_MODEL``.
"""
import math

from app.data.builds import DEFAULT_BUILD, build_name, get_build
from app.data.game_data import (
    ANCIENT_COST_MODEL,
    ANCIENT_EFFECTS,
    ANCIENT_MAX_LEVEL,
    ANCIENT_NAMES,
    ANCIENT_SUMMON_COSTS,
    REMOVED_ANCIENTS,
    SKILL_ANCIENTS,
    ancient_image,
    ancient_name,
)

PLAYSTYLES = ("idle", "active", "hybrid")

#: Acima deste total de Hero Souls o plano usa o modelo de ordem de grandeza.
ENDGAME_HS_THRESHOLD = 1e12

#: Modelo clássico: proporções em relação ao *nível* do ancient principal.
RATIO_TO_MAIN = {
    "idle": {5: 1.00, 4: 0.93, 28: 1.00, 8: 0.93, 9: 0.93, 32: 0.90},
    "active": {19: 1.00, 15: 0.80, 29: 0.80, 28: 1.00, 8: 0.93, 9: 0.93, 10: 0.80},
    "hybrid": {5: 0.70, 4: 0.65, 19: 1.00, 15: 0.80, 29: 0.80, 28: 1.00, 8: 0.93, 9: 0.93},
}

#: Modelo de end-game: coeficiente sobre a **ordem de grandeza** do total
#: de Hero Souls (``nível = 10^(coef × log10(HS))``). Valores da tabela
#: "Rule of thumb, optimal ratios" da wiki.
OOM_RATIOS = {
    "idle": {5: 0.50, 4: 0.50, 8: 0.50, 9: 0.50, 28: 0.50, 32: 0.40},
    "active": {19: 0.50, 15: 0.50, 29: 0.40, 8: 0.50, 9: 0.50, 10: 0.50, 28: 0.50},
    "hybrid": {5: 0.50, 4: 0.50, 19: 0.50, 15: 0.50, 29: 0.40, 32: 0.40,
               8: 0.50, 9: 0.50, 10: 0.50, 28: 0.50},
}

#: Ancients de suporte, todos de custo exponencial (2^n por nível): cada
#: nível custa o dobro do anterior, então o nível útil cresce com o
#: logaritmo do orçamento. Os números abaixo são o peso de cada um na
#: fatia de Hero Souls reservada ao suporte — a proporção entre eles
#: reproduz as tabelas de referência da comunidade.
LOG_SCALED = {
    21: 2.0,   # Kumawakamaru
    13: 2.0,   # Atman
    14: 2.4,   # Dora
    18: 2.8,   # Bubos
    17: 1.2,   # Chronos
    11: 1.6,   # Dogcog
    12: 1.6,   # Fortuna
}

#: Fatia do total de Hero Souls reservada aos ancients de suporte.
#: O custo deles é exponencial, então uma fatia pequena já compra quase
#: todo o nível útil — o resto vale mais em Siyalatas/Argaiv e Morgulis.
SUPPORT_HS_SHARE = 0.10

#: Compatibilidade com a versão 1.0 (Solomon saiu do jogo no patch 1.0e10).
SOLOMON_COEF = 1.15
SOLOMON_EXP = 0.80

#: Morgulis é o depósito final: recebe a sobra, mas nunca mais do que isto
#: da sobra, para não estourar o orçamento por erro de arredondamento.
_MORGULIS_SAFETY = 0.999


# ─────────────────────────────────────────────────────────────
#  Custos
# ─────────────────────────────────────────────────────────────

def ancient_cost(ancient_id, level) -> int:
    """Custo cumulativo em Hero Souls para levar um ancient ao ``level``.

    Fórmulas reais do jogo (``n`` = nível de destino):

    ===========  ==============  ==========================================
    modelo       incremental     cumulativo
    ===========  ==============  ==========================================
    triangular   ``n``           ``n(n+1)/2 − 1``
    exponencial  ``2^n``         ``2^(n+1) − 4``
    morgulis     ``1``           ``n − 1``
    potencia     ``n^1.5``       ``0.4n^2.5 + 0.5n^1.5 + 0.125n^0.5``
    ===========  ==============  ==========================================

    Não inclui o custo de invocação — ver :func:`ancient_summon_cost`.
    """
    try:
        level = int(level)
    except (TypeError, ValueError):
        return 0
    if level <= 0:
        return 0

    try:
        aid = int(ancient_id)
    except (TypeError, ValueError):
        aid = -1

    model = ANCIENT_COST_MODEL.get(aid, "triangular")

    if model == "morgulis":
        return level - 1
    if model == "exponencial":
        # 2^(n+1) − 4; inteiro exato, sem passar por float.
        return (1 << (level + 1)) - 4
    if model == "potencia":
        # f(n) − f(1): o nível 1 vem junto com a invocação e custa 0.
        root = math.sqrt(level)
        total = 0.4 * level ** 2 * root + 0.5 * level * root + 0.125 * root
        return max(0, int(round(total - 1.025)))
    return level * (level + 1) // 2 - 1


def ancient_summon_cost(nth: int) -> int:
    """Custo para invocar o ``nth``-ésimo ancient (1 = o primeiro)."""
    if nth <= 0:
        return 0
    if nth <= len(ANCIENT_SUMMON_COSTS):
        return ANCIENT_SUMMON_COSTS[nth - 1]
    return ANCIENT_SUMMON_COSTS[-1]


def max_level_for(ancient_id, budget: float) -> int:
    """Maior nível de um ancient que cabe em ``budget`` HS (busca binária)."""
    if budget <= 0:
        return 0
    cap = ANCIENT_MAX_LEVEL.get(int(ancient_id))
    lo, hi = 0, cap if cap else _upper_bound(ancient_id, budget)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if ancient_cost(ancient_id, mid) <= budget:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _upper_bound(ancient_id, budget: float) -> int:
    """Teto seguro para a busca binária, por modelo de custo."""
    model = ANCIENT_COST_MODEL.get(int(ancient_id), "triangular")
    if model == "exponencial":
        # 2^(n+1) ≈ budget  →  n ≈ log2(budget)
        return max(1, int(math.log2(budget + 4)) + 2)
    if model == "morgulis":
        return int(budget) + 1
    if model == "potencia":
        return max(1, int((budget / 0.4) ** 0.4) + 2)
    return max(1, int(math.isqrt(int(budget) * 2)) + 2)


def main_level_from_hs(hero_souls: float) -> int:
    """``Siyalatas/Fragsworth ≈ √HS − 1``."""
    hs = _safe_float(hero_souls)
    if hs <= 1:
        return 0
    return max(0, math.isqrt(int(hs)) - 1)


def _safe_float(value, default: float = 0.0) -> float:
    """``float`` finito; ``inf``/``nan``/lixo viram ``default``."""
    try:
        out = float(value)
    except (TypeError, ValueError):
        return default
    if out != out or out in (float("inf"), float("-inf")):
        return default
    return out


# ─────────────────────────────────────────────────────────────
#  Plano
# ─────────────────────────────────────────────────────────────

def optimize_ancients(
    hero_souls: float,
    current_ancients: dict | None = None,
    playstyle: str = DEFAULT_BUILD,
    spent_hero_souls: float = 0.0,
) -> dict:
    """Calcula os níveis recomendados de ancients.

    Args:
        hero_souls: Hero Souls não gastos (``heroSouls`` do save).
        current_ancients: ``{"5": {"level": 100}, ...}``.
        playstyle: nome de uma build (``idle``, ``fronteira``, …).
        spent_hero_souls: HS já investidos nos ancients.
    """
    current_ancients = current_ancients or {}
    playstyle = build_name(playstyle)
    build = get_build(playstyle)

    unspent = max(0.0, _safe_float(hero_souls))
    spent = max(0.0, _safe_float(spent_hero_souls))
    total_hs = unspent + spent

    endgame = total_hs >= ENDGAME_HS_THRESHOLD
    main = main_level_from_hs(total_hs)
    plan: dict[int, int] = {}

    if endgame:
        log_hs = math.log10(total_hs)
        for aid, coef in build["oom"].items():
            plan[aid] = _pow10_level(coef * log_hs)
    else:
        for aid, ratio in build["ratio"].items():
            plan[aid] = max(0, int(main * ratio))

    # Suporte (custo 2^n): fatia fixa do orçamento, dividida por peso.
    support = build["support"]
    support_pool = total_hs * build["support_share"]
    weight_sum = sum(support.values()) or 1.0
    for aid, weight in support.items():
        plan[aid] = max_level_for(aid, support_pool * weight / weight_sum)

    # Nunca planejar um ancient que não existe mais no jogo.
    for aid in REMOVED_ANCIENTS:
        plan.pop(aid, None)

    # Respeita o limite de nível dos poucos ancients que têm um.
    for aid, cap in ANCIENT_MAX_LEVEL.items():
        if aid in plan:
            plan[aid] = min(plan[aid], cap)

    # O plano precisa caber no total de Hero Souls: se estourar, encolhe
    # todos os ancients principais pelo mesmo fator até caber. Builds com
    # ``main_share`` fixam a fatia do grupo multiplicativo, para cima ou
    # para baixo, e o resto é de Morgulis por construção.
    main_share = build.get("main_share") if endgame else None
    plan = _fit_to_budget(plan, total_hs, main_share)

    # Morgulis recebe toda a sobra (1 HS por nível, bônus proporcional).
    planned_cost = sum(ancient_cost(aid, lvl) for aid, lvl in plan.items())
    leftover = max(0.0, total_hs - planned_cost) * _MORGULIS_SAFETY
    plan[16] = max(0, int(leftover) + 1 if leftover >= 1 else 0)

    return _build_result(plan, current_ancients, main, unspent, total_hs,
                         playstyle, endgame, build)


def _pow10_level(exponent: float) -> int:
    """``10^exponent`` como nível inteiro, sem estourar em expoentes altos."""
    if exponent <= 0:
        return 0
    if exponent < 15:
        return max(0, int(10 ** exponent))
    # Acima disso o float perde os dígitos finais: monta o inteiro exato.
    whole = int(exponent)
    frac = exponent - whole
    return int(10 ** frac * 10 ** 15) * 10 ** (whole - 15)


def default_main_share(plan_or_count) -> float:
    """Fatia ideal do grupo multiplicativo: ``0,5k / (0,5k + 1)``.

    Um ancient triangular com fatia ``B`` chega ao nível ``√(2B)`` e dá
    um multiplicador ``∝ √B``. Morgulis dá ``∝ B``. Maximizando o produto
    de ``k`` raízes por um termo linear, cada raiz fica com
    ``0,5 / (0,5k + 1)`` do bolo e Morgulis com ``1 / (0,5k + 1)``.
    """
    k = plan_or_count if isinstance(plan_or_count, int) else len(plan_or_count)
    if k <= 0:
        return 0.0
    return (0.5 * k) / (0.5 * k + 1.0)


def _fit_to_budget(plan: dict[int, int], total_hs: float,
                   main_share: float | None = None) -> dict[int, int]:
    """Ajusta o grupo multiplicativo ao orçamento.

    Sem ``main_share``, só encolhe quando o plano estoura o total de Hero
    Souls. Com ``main_share``, leva o grupo exatamente a essa fatia — para
    cima ou para baixo — e o que sobra fica para Morgulis.

    Os ancients de custo exponencial nunca entram no ajuste: o custo deles
    é desprezível perto dos triangulares e cortá-los só destrói bônus.
    """
    if total_hs <= 0:
        return {aid: 0 for aid in plan}

    scalable = [aid for aid in plan
                if ANCIENT_COST_MODEL.get(aid) in ("triangular", "potencia")]
    if not scalable:
        return plan

    fixed_cost = sum(ancient_cost(aid, lvl) for aid, lvl in plan.items()
                     if aid not in scalable)
    budget = total_hs - fixed_cost
    if main_share is not None:
        # A fatia é do que sobra depois do suporte 2^n, que é o bolo que
        # o grupo multiplicativo e Morgulis realmente dividem.
        budget = budget * main_share
    if budget <= 0:
        return {aid: (0 if aid in scalable else lvl) for aid, lvl in plan.items()}

    cost = sum(ancient_cost(aid, plan[aid]) for aid in scalable)
    if cost <= budget and main_share is None:
        return plan

    # Custo triangular ≈ n²/2, então escalar os níveis por √(budget/cost)
    # escala o custo por budget/cost. Quatro iterações convergem na prática.
    out = dict(plan)
    for _ in range(6):
        if cost <= 0:
            break
        # Fora do modo main_share, só interessa encolher.
        if main_share is None and cost <= budget:
            break
        # Com main_share, para quando já está dentro e a menos de 1% do alvo.
        if main_share is not None and budget * 0.99 <= cost <= budget:
            break
        factor = math.sqrt(budget / cost) * 0.999
        for aid in scalable:
            out[aid] = max(0, int(out[aid] * factor))
        cost = sum(ancient_cost(aid, out[aid]) for aid in scalable)
    return out


def _build_result(plan, current, main, unspent, total_hs, playstyle,
                  endgame, build) -> dict:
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
            # Ancient fora do plano (removido do jogo ou de habilidade):
            # mantém como está.
            new_level = cur_level
        else:
            # Hero Souls gastos não voltam: nunca sugerir rebaixar um ancient.
            new_level = max(cur_level, int(plan[aid]))

        delta_cost = max(0, ancient_cost(aid, new_level) - ancient_cost(aid, cur_level))
        total_delta_cost += delta_cost

        recommendations.append({
            "id": aid,
            "name": ancient_name(aid),
            "image": ancient_image(aid),
            "effect": ANCIENT_EFFECTS.get(aid, ""),
            "removed": aid in REMOVED_ANCIENTS,
            "current": cur_level,
            "recommended": new_level,
            "delta": new_level - cur_level,
            "hs_cost": delta_cost,
            "cost": ancient_cost(aid, new_level),
            "affordable": delta_cost <= unspent,
            "in_plan": aid in plan,
        })

    recommendations.sort(key=lambda r: (-abs(r["delta"]), r["name"]))

    planned_cost = sum(ancient_cost(aid, lvl) for aid, lvl in plan.items())

    return {
        "recommendations": recommendations,
        "main_level": main,
        "main_name": ancient_name(build["main"]).split(",")[0],
        "build": playstyle,
        "build_label": build["label"],
        "experimental": build["experimental"],
        "hs_available": unspent,
        "hs_total": total_hs,
        "plan_cost": planned_cost,
        "total_hs_needed": total_delta_cost,
        "affordable": total_delta_cost <= unspent,
        "endgame_model": endgame,
        "playstyle": playstyle,
        "notes": _notes(playstyle, main, endgame, build),
    }


def _int_keys(mapping) -> list[int]:
    out = []
    for key in mapping or {}:
        try:
            out.append(int(key))
        except (TypeError, ValueError):
            continue
    return [k for k in out if k in ANCIENT_NAMES]


def _notes(playstyle: str, main: int, endgame: bool, build: dict) -> list[str]:
    if endgame:
        notes = [
            "Modelo de end-game: cada ancient recebe uma fração da ordem de "
            "grandeza do total de Hero Souls (nível = 10^(coef × log10 HS)).",
        ]
    else:
        notes = [
            "Base do cálculo: Hero Souls não gastos ≈ (nível do principal + 1)².",
        ]
    notes.append(f"Build {build['label']}: {build['summary']}")
    if build["experimental"]:
        notes.append("Build experimental — é uma hipótese a medir, não consenso. "
                     + build["hypothesis"])
    notes.append(
        f"Fatia de Hero Souls no suporte 2^n: {build['support_share'] * 100:.0f}%. "
        "Como o custo dobra a cada nível, dobrar essa fatia compra só +1 nível."
    )
    notes.append(
        "Ancients de custo 2^n (Atman, Bubos, Dora, Kumawakamaru, Chronos, "
        "Dogcog, Fortuna) sobem com o logaritmo do principal — o custo dobra "
        "a cada nível."
    )
    notes.append("Ancients de habilidade (Vaagur, Chawedo, Berserker…) ficam a seu critério.")
    notes.append("Solomon, Khrysos, Thusia e Iris foram removidos do jogo e nunca entram no plano.")
    if main == 0:
        notes.append("Com os Hero Souls atuais ainda não dá para montar uma build — ascenda primeiro.")
    return notes
