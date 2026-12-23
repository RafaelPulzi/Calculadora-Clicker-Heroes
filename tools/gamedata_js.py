# -*- coding: utf-8 -*-
"""Serializa as constantes de ``app/`` como JavaScript.

Fonte única das duas páginas: a versão Flask e a estática recebem
exatamente os mesmos números, então os gráficos e o otimizador podem ser
escritos uma vez só em ``web_src/app.js``.

    from tools.gamedata_js import game_data_js
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _const(name, value) -> str:
    return f"const {name} = {json.dumps(value, ensure_ascii=False)};\n"


def game_data_js() -> str:
    from app.calculators.ancient_calc import (
        ENDGAME_HS_THRESHOLD, LOG_SCALED, OOM_RATIOS, RATIO_TO_MAIN,
        SOLOMON_COEF, SOLOMON_EXP, SUPPORT_HS_SHARE,
    )
    from app.calculators.hero_calc import (
        ASCENSION_HERO_ID, ASCENSION_HERO_LEVEL, UPGRADE_MILESTONES,
    )
    from app.calculators.outsider_calc import (
        BASELINE, BORB_MIN_HZE, ENDGAME_HZE, ENDGAME_RATIOS,
        MONSTERS_PER_500_ZONES, RATIOS, RHAGEIST_ENDGAME_LEVEL, TP_MAX,
        ZONES_PER_BORB_LEVEL,
    )
    from app.data import builds as b
    from app.data import game_data as g

    const = _const
    out = "// Gerado por tools/gamedata_js.py a partir de app/ — não editar à mão.\n"
    out += const("HERO_NAMES", g.HERO_NAMES)
    out += const("ANCIENT_NAMES", g.ANCIENT_NAMES)
    out += const("ANCIENT_EFFECTS", g.ANCIENT_EFFECTS)
    out += const("OUTSIDER_NAMES", g.OUTSIDER_NAMES)
    out += const("OUTSIDER_EFFECTS", g.OUTSIDER_EFFECTS)
    out += const("ANCIENT_IMAGES", g.ANCIENT_IMAGES)
    out += const("OUTSIDER_IMAGES", g.OUTSIDER_IMAGES)
    out += const("ANCIENT_COST_MODEL", g.ANCIENT_COST_MODEL)
    out += const("ANCIENT_SUMMON_COSTS", list(g.ANCIENT_SUMMON_COSTS))
    out += const("REMOVED_ANCIENTS", sorted(g.REMOVED_ANCIENTS))
    out += const("ANCIENT_MAX_LEVEL", g.ANCIENT_MAX_LEVEL)
    out += const("OUTSIDER_MAX_LEVEL", g.OUTSIDER_MAX_LEVEL)
    out += const("ANCIENT_LINEAR_COST", sorted(g.ANCIENT_LINEAR_COST))
    out += const("OUTSIDER_LINEAR_COST", sorted(g.OUTSIDER_LINEAR_COST))
    out += const("OUTSIDER_SOFT_CAP", g.OUTSIDER_SOFT_CAP)
    out += const("SKILL_ANCIENTS", sorted(g.SKILL_ANCIENTS))

    # ── Builds (fonte única: app/data/builds.py) ──────────────────────
    out += const("BUILDS", b.BUILDS)
    out += const("BUILD_ORDER", list(b.BUILD_ORDER))
    out += const("BUILD_CATALOG", b.build_catalog())
    out += f"const DEFAULT_BUILD = {json.dumps(b.DEFAULT_BUILD)};\n"

    # ── Compatibilidade / legado ──────────────────────────────────────
    out += const("OUT_RATIOS", RATIOS)
    out += const("OUT_BASELINE", BASELINE)
    out += const("BORB_MIN_HZE", BORB_MIN_HZE)
    out += const("OUT_ENDGAME_RATIOS", ENDGAME_RATIOS)
    out += f"const ENDGAME_HZE = {ENDGAME_HZE}, TP_MAX = {TP_MAX};\n"
    out += (f"const RHAGEIST_ENDGAME_LEVEL = {RHAGEIST_ENDGAME_LEVEL}, "
            f"ZONES_PER_BORB_LEVEL = {ZONES_PER_BORB_LEVEL};\n")
    out += f"const MONSTERS_PER_500_ZONES = {MONSTERS_PER_500_ZONES!r};\n"
    out += const("ANC_RATIOS", RATIO_TO_MAIN)
    out += const("ANC_LOG", LOG_SCALED)
    out += const("ANC_OOM", OOM_RATIOS)
    out += f"const ENDGAME_HS_THRESHOLD = {ENDGAME_HS_THRESHOLD!r};\n"
    out += f"const SUPPORT_HS_SHARE = {SUPPORT_HS_SHARE!r};\n"
    out += f"const SOLOMON_COEF = {SOLOMON_COEF}, SOLOMON_EXP = {SOLOMON_EXP};\n"
    out += const("MILESTONES", list(UPGRADE_MILESTONES))
    out += (f"const ASCENSION_HERO_ID = {ASCENSION_HERO_ID}, "
            f"ASCENSION_HERO_LEVEL = {ASCENSION_HERO_LEVEL};\n")

    # ── Constantes do modelo de end-game (ver docs/BUILDS-ENDGAME.md) ──
    out += ("// Progressão de zona: vida do monstro × 1,545 por zona acima de 200.000;\n"
            "// a cada 500 zonas o jogo soma penalidades fixas.\n")
    out += ("const HP_RATIO = 1.545, ZONE_SOFT_CAP = 5460000, "
            "ZONE_HARD_CAP = 2147483635, PENALTY_STEP = 500;\n")
    out += ("const PEN_MONSTERS = 0.1, PEN_BOSS_HP = 0.4, PEN_PRIMAL = 2, "
            "PRIMAL_FLOOR = 5, PEN_TIMER = 2, TIMER_FLOOR = 2, "
            "BOSS_TIMER_BASE = 30;\n")
    return out
