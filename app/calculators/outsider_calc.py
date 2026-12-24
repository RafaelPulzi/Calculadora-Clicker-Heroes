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
import math

from app.data.builds import DEFAULT_BUILD, build_name, get_build
from app.data.game_data import (
    OUTSIDER_EFFECTS,
    OUTSIDER_LINEAR_COST,
    OUTSIDER_MAX_LEVEL,
    OUTSIDER_NAMES,
    OUTSIDER_SOFT_CAP,
    outsider_image,
    outsider_name,
)

#: Fração das AS restantes destinada a cada outsider, por estilo.
#: Valores normalizados depois das alocações fixas.
RATIOS = {
    "idle": {3: 0.34, 5: 0.18, 6: 0.30, 7: 0.10, 10: 0.08},
    "active": {3: 0.46, 5: 0.22, 6: 0.14, 7: 0.10, 10: 0.08},
    "hybrid": {3: 0.40, 5: 0.20, 6: 0.22, 7: 0.10, 10: 0.08},
}

#: ── Perfil de end-game ───────────────────────────────────────────────
#: A cada 500 zonas o jogo aplica, cumulativamente:
#:   +0,1 monstro por zona · +0,4 monstro de vida no boss
#:   -2% de chance de primal (piso 5%) · -2s no tempo de boss (piso 2s)
#:   chance de baú × 0,994
#: Na zona 1.000.000 isso são +200 monstros por zona e +800 monstros de
#: vida no boss. Nesse regime quem decide a corrida não é DPS puro
#: (Phandoryss é linear: 1e6 AS valem só ~32 zonas), e sim os outsiders
#: que desfazem essas penalidades. Fórmulas dos ancients correspondentes
#: (wiki):
#:   Kumawakamaru  -8 × (1 - e^-0,025n) × Borb
#:   Bubos         -5 × (1 - e^-0,002n) × K'Ariqua      ← converge devagar
#:   Atman        +75 × (1 - e^-0,013n) × Rhageist
#: Rhageist precisa de pouquíssimos níveis: com Atman na assíntota
#: (+73,9%) bastam ~2 níveis para levar a chance de primal ao teto de
#: 100%, mesmo com a base no piso de 5%. Por isso ele sai dos pesos e
#: vira alvo fixo. Borb, ao contrário, tem alvo exato — ver
#: ``borb_target_for_zone``. Os pesos restantes são ponto de partida para
#: teste, não um ótimo provado: ver ``docs/BUILDS-ENDGAME.md``.
ENDGAME_RATIOS = {
    "idle": {6: 0.38, 8: 0.24, 3: 0.18, 5: 0.12, 10: 0.05, 9: 0.03},
    "active": {6: 0.30, 8: 0.20, 3: 0.30, 5: 0.12, 10: 0.05, 9: 0.03},
    "hybrid": {6: 0.34, 8: 0.22, 3: 0.24, 5: 0.12, 10: 0.05, 9: 0.03},
}

#: Rhageist (alvo fixo no end-game). 10 níveis custam 55 AS e já deixam
#: a chance de primal no teto com folga.
RHAGEIST_ENDGAME_LEVEL = 10

#: Monstros por zona que o jogo acrescenta a cada 500 zonas.
MONSTERS_PER_500_ZONES = 0.1

#: Cada nível de Borb soma +12,5% à eficácia de Kumawakamaru, cuja
#: redução satura em -8 monstros: ``8 × 0,125 = 1`` monstro a mais por
#: nível. Um monstro equivale a ``500 / 0,1 = 5.000`` zonas de
#: penalidade acumulada.
ZONES_PER_BORB_LEVEL = int(8 * 0.125 * 500 / MONSTERS_PER_500_ZONES)  # 5.000


def borb_target_for_zone(hze) -> int:
    """Nível de Borb que anula o acréscimo de monstros por zona até ``hze``.

    O jogo soma 0,1 monstro por zona a cada 500 zonas. Kumawakamaru
    satura em -8 monstros e cada nível de Borb soma 12,5% disso, ou seja
    1 monstro inteiro. Então ``Borb ≈ HZE / 5.000``.
    """
    try:
        zone = max(0.0, float(hze or 0))
    except (TypeError, ValueError):
        return 0
    return int(zone // ZONES_PER_BORB_LEVEL)


#: A partir desta zona o plano usa ``ENDGAME_RATIOS``.
ENDGAME_HZE = 150_000

#: Níveis fixos baratos que valem a pena em qualquer build.
#: Xyliqil (1) escala muito mal e fica em 0 em qualquer perfil.
BASELINE = {8: 0, 9: 0, 1: 0}

#: Borb só compensa com HZE alto (muitos monstros por zona).
BORB_MIN_HZE = 12_000

#: Transcendent Power: ``TP = 25 - 23 * e^(-0.0003 * AS)``, teto de 25%.
TP_MAX = 25.0


def transcendent_power(ancient_souls: float) -> float:
    """Transcendent Power (%) para um total de Ancient Souls."""
    try:
        total = max(0.0, float(ancient_souls))
    except (TypeError, ValueError):
        return 0.0
    return TP_MAX - 23.0 * math.exp(-0.0003 * total)


def ancient_souls_from_run(hero_souls: float) -> int:
    """AS ganhas em uma transcensão: ``floor(5 * log10(HS sacrificadas))``."""
    try:
        hs = float(hero_souls)
    except (TypeError, ValueError):
        return 0
    if hs < 10:
        return 0
    return int(5 * math.log10(hs))


PLAYSTYLES = ("idle", "active", "hybrid")


def outsider_cost(outsider_id: int, level: int) -> int:
    """Custo total em AS do nível 0 até ``level``."""
    try:
        level = int(level)
    except (TypeError, ValueError):
        return 0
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
    for caps in (OUTSIDER_SOFT_CAP, OUTSIDER_MAX_LEVEL):
        cap = caps.get(int(outsider_id))
        if cap is not None:
            lo = min(lo, cap)
    return lo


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
    playstyle = build_name(playstyle)
    build = get_build(playstyle)
    total_as = max(0, int(float(ancient_souls or 0)))
    use_borb = int(float(hze or 0)) >= BORB_MIN_HZE

    # 1) Chor'gorloth primeiro: barateia todos os ancients.
    chor_target = affordable_level(2, total_as * build["chor_share"])
    plan: dict[int, int] = {2: chor_target}
    plan.update(BASELINE)

    spent = sum(outsider_cost(oid, lvl) for oid, lvl in plan.items())
    remaining = max(0, total_as - spent)

    # 2) Divide o restante pelos pesos do estilo escolhido. Acima de
    #    ENDGAME_HZE vale o perfil de end-game.
    endgame = int(float(hze or 0)) >= ENDGAME_HZE
    weights = dict(build["outsiders"] if endgame else build["outsiders_classic"])
    if endgame:
        # Rhageist: alvo fixo, barato, fora da divisão por peso.
        plan[7] = build["rhageist"]
        remaining = max(0, remaining - outsider_cost(7, plan[7]))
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

    # Borb tem alvo exato: passar dele não compra zona nenhuma, então a
    # sobra volta para o bolo e é reinvestida em Phandoryss mais abaixo.
    if endgame and plan.get(6, 0) > 0:
        plan[6] = min(plan[6], max(1, borb_target_for_zone(hze)))

    # Outsider que a build não usa tem alvo 0, e não o nível atual: ao
    # contrário dos Hero Souls, as Ancient Souls voltam inteiras no respec
    # (grátis, no próprio jogo). Sem isto o plano herdaria níveis que a
    # build descartou e o orçamento estouraria.
    for oid in OUTSIDER_NAMES:
        plan.setdefault(oid, 0)

    # 3) Sobra de AS por arredondamento vai para Phandoryss (custo linear).
    planned_cost = sum(outsider_cost(oid, lvl) for oid, lvl in plan.items())
    leftover = total_as - planned_cost
    if leftover > 0:
        plan[3] = affordable_level(3, outsider_cost(3, plan.get(3, 0)) + leftover)

    return _build_result(plan, current_outsiders, total_as, playstyle,
                         use_borb, hze, endgame, build)





def _build_result(plan, current, total_as, playstyle, use_borb, hze,
                  endgame, build) -> dict:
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
            "image": outsider_image(oid),
            "effect": OUTSIDER_EFFECTS.get(oid, ""),
            "current": cur_level,
            "recommended": new_level,
            "delta": new_level - cur_level,
            "cost": outsider_cost(oid, new_level),
            "cost_delta": outsider_cost(oid, new_level) - outsider_cost(oid, cur_level),
        })

    total_spent = sum(r["cost"] for r in recommendations)
    tp = transcendent_power(total_as)
    return {
        "recommendations": recommendations,
        "total_as": total_as,
        "total_as_spent": total_spent,
        "as_remaining": total_as - total_spent,
        "playstyle": playstyle,
        "build": playstyle,
        "build_label": build["label"],
        "experimental": build["experimental"],
        "use_borb": use_borb,
        "endgame_model": endgame,
        "transcendent_power": round(tp, 3),
        "hze": int(float(hze or 0)),
        "notes": _notes(use_borb, playstyle, endgame, total_as, tp, hze, build,
                        [r["name"] for r in recommendations if r["delta"] < 0]),
    }


def _notes(use_borb: bool, playstyle: str, endgame: bool,
           total_as: float, tp: float, hze: float = 0,
           build: dict | None = None,
           lowered: list[str] | None = None) -> list[str]:
    build = build or get_build(playstyle)
    lowered = lowered or []
    notes = [
        f"Transcendent Power: {tp:.2f}% de {TP_MAX:.0f}% "
        + ("(no teto — AS extras só valem como nível de outsider)."
           if tp >= 24.99 else
           f"(o teto chega perto dos 30.000 AS; você tem "
           f"{int(total_as):,}).".replace(",", "."))
    ]
    if endgame:
        target = borb_target_for_zone(hze)
        notes.append(
            f"Borb ideal para a zona {int(hze):,}".replace(",", ".")
            + f": nível {target} ({outsider_cost(6, target):,} AS)".replace(",", ".")
            + " — é o que anula os +0,1 monstro por zona que o jogo soma a cada 500 zonas."
        )
        notes.append(
            "Perfil de end-game: a cada 500 zonas o jogo soma +0,1 monstro por "
            "zona e +0,4 monstro de vida no boss, e corta 2% de chance de primal "
            "e 2s do timer. Borb, K'Ariqua, Rhageist e Orphalas existem para "
            "desfazer isso — por isso recebem peso aqui e não no perfil clássico."
        )
    if not use_borb:
        notes.append(
            f"Borb fica em 0: ele só compensa acima da zona {BORB_MIN_HZE:,}".replace(",", ".")
        )
    else:
        notes.append("Borb recebe parte grande das AS — reduzir monstros por zona é o maior ganho no late game.")
    if lowered:
        notes.append(
            "O plano baixa " + ", ".join(lowered)
            + ". As Ancient Souls voltam inteiras: use o botão de respec de "
            "outsiders no jogo, que é grátis — diferente dos Hero Souls, que "
            "não voltam."
        )
    notes.append(f"Build {build['label']}: {build['summary']}")
    notes.append(f"Quando usar: {build['when']}")
    if build["experimental"] and build["hypothesis"]:
        notes.append("Hipótese a medir: " + build["hypothesis"])
    if endgame:
        notes.append("Xyliqil escala mal (1,5^nível sobre bônus de idle) e fica em 0.")
    else:
        notes.append("Xyliqil, K'Ariqua e Orphalas rendem pouco antes do end-game e ficam fora do plano.")
    chor_cost = f"{outsider_cost(2, OUTSIDER_MAX_LEVEL[2]):,}".replace(",", ".")
    notes.append(
        f"Chor'gorloth trava no nível {OUTSIDER_MAX_LEVEL[2]} ({chor_cost} AS); "
        f"o plano para em {OUTSIDER_SOFT_CAP[2]}, onde o desconto já passa de 95%."
    )
    return notes
