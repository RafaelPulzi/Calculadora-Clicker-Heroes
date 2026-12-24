# -*- coding: utf-8 -*-
"""Tabelas de dados do Clicker Heroes.

Os IDs abaixo são os usados dentro do arquivo de save do jogo e foram
conferidos contra os sprites em ``static/`` e contra projetos de
referência da comunidade (ClickerHeroesTracker). Se algum nome aparecer
trocado no seu save, corrija apenas aqui.
"""

# ─────────────────────────────────────────────────────────────
#  HEROES (54, na ordem de contratação)
# ─────────────────────────────────────────────────────────────

HERO_NAMES = {
    1: "Cid, the Helpful Adventurer",
    2: "Treebeast",
    3: "Ivan, the Drunken Brawler",
    4: "Brittany, Beach Princess",
    5: "The Wandering Fisherman",
    6: "Betty Clicker",
    7: "The Masked Samurai",
    8: "Leon",
    9: "The Great Forest Seer",
    10: "Alexa, Assassin",
    11: "Natalia, Ice Apprentice",
    12: "Mercedes, Duchess of Blades",
    13: "Bobby, Bounty Hunter",
    14: "Broyle Lindeoven, Fire Mage",
    15: "Sir George II, King's Guard",
    16: "King Midas",
    17: "Referi Jerator, Ice Wizard",
    18: "Abaddon",
    19: "Ma Zhu",
    20: "Amenhotep",
    21: "Beastlord",
    22: "Athena, Goddess of War",
    23: "Aphrodite, Goddess of Love",
    24: "Shinatobe, Wind Deity",
    25: "Grant, The General",
    26: "Frostleaf",
    27: "Dread Knight",
    28: "Atlas",
    29: "Terra",
    30: "Phthalo",
    31: "Orntchya Gladeye, Didensy Banana",
    32: "Lilin",
    33: "Cadmia",
    34: "Alabaster",
    35: "Astraea",
    36: "Chiron",
    37: "Moloch",
    38: "Bomber Max",
    39: "Gog",
    40: "Wepwawet",
    41: "Tsuchi",
    42: "Skogur",
    43: "Moeru",
    44: "Zilar",
    45: "Madzi",
    46: "Xavira",
    47: "Cadu, Tomb Guardian",
    48: "Ceus, Tomb Guardian",
    49: "The Maw",
    50: "Yachiyl, The Primordial Soul",
    51: "Ace Scout Rose",
    52: "Ace Scout Sophia",
    53: "Ace Scout Blanche",
    54: "Ace Scout Dorothy",
}

#: Heróis que costumam receber gilds nas builds idle / active.
GILD_TARGETS = {
    "idle": [50, 46, 44, 41],
    "active": [50, 46, 44, 41],
    "hybrid": [50, 46, 44, 41],
}

# ─────────────────────────────────────────────────────────────
#  ANCIENTS (IDs do save)
# ─────────────────────────────────────────────────────────────

ANCIENT_NAMES = {
    3: "Solomon",
    4: "Libertas",
    5: "Siyalatas",
    6: "Khrysos",
    7: "Thusia",
    8: "Mammon",
    9: "Mimzee",
    10: "Pluto",
    11: "Dogcog",
    12: "Fortuna",
    13: "Atman",
    14: "Dora",
    15: "Bhaal",
    16: "Morgulis",
    17: "Chronos",
    18: "Bubos",
    19: "Fragsworth",
    20: "Vaagur",
    21: "Kumawakamaru",
    22: "Chawedo",
    23: "Hecatoncheir",
    24: "Berserker",
    25: "Sniperino",
    26: "Kleptos",
    27: "Energon",
    28: "Argaiv",
    29: "Juggernaut",
    30: "Iris",
    31: "Revolc",
    32: "Nogardnit",
}

ANCIENT_EFFECTS = {
    3: "[removido do jogo] +5% a +1% Hero Souls por boss primal, por nível",
    4: "+25% a +15% de ouro em idle, por nível",
    5: "+25% a +15% de DPS em idle, por nível",
    6: "[removido do jogo] Ouro inicial após ascensão (nível máx. 10)",
    7: "[removido do jogo] +% vida dos baús durante Golden Clicks",
    8: "+5% de todo o ouro, por nível",
    9: "+50% de ouro de baús, por nível",
    10: "+% de ouro vindo de Golden Clicks, por nível",
    11: "-2% no custo de upgrade de heróis, por nível",
    12: "+2.5% de chance de ouro x10, por nível",
    13: "+ chance de boss primal, por nível",
    14: "+20% de chance de monstro com tesouro, por nível",
    15: "+15% de dano crítico, por nível",
    16: "+11% de DPS por Hero Soul gasto nele",
    17: "+5s no tempo de luta contra boss, por nível",
    18: "- multiplicador de vida dos bosses, por nível",
    19: "+20% de dano de clique, por nível",
    20: "-5% no cooldown das habilidades, por nível",
    21: "-1 monstro por zona, por nível",
    22: "+2s em Clickstorm",
    23: "+2s em Super Clicks",
    24: "+2s em Powersurge",
    25: "+2s em Lucky Strikes",
    26: "+2s em Golden Clicks",
    27: "+2s em Metal Detector",
    28: "+2% de DPS de gild por gild, por nível",
    29: "+0.01% de DPS por combo de cliques, por nível",
    30: "[removido do jogo] +1 zona inicial disponível após ascender",
    31: "+ chance de rubi dobrado em clickables",
    32: "+10% de DPS por Auto Clicker ocioso, por nível",
}

# ─────────────────────────────────────────────────────────────
#  CUSTOS REAIS (conferidos na wiki oficial — página "Ancients")
#
#  n = nível de destino.
#
#   "triangular"  incremental n       cumulativo n(n+1)/2 - 1
#   "exponencial" incremental 2^n     cumulativo 2^(n+1) - 4
#   "morgulis"    incremental 1       cumulativo n - 1
#   "potencia"    incremental n^1.5   cumulativo 0.4n^2.5 + 0.5n^1.5 + 0.125n^0.5
#
#  Atenção: o ``spentHeroSouls`` gravado no save é
#  ``custo de invocação + custo cumulativo de nível`` — ver
#  ``ANCIENT_SUMMON_COSTS``.
# ─────────────────────────────────────────────────────────────

ANCIENT_COST_MODEL = {
    # triangular (n por nível)
    4: "triangular",   # Libertas
    5: "triangular",   # Siyalatas
    8: "triangular",   # Mammon
    9: "triangular",   # Mimzee
    10: "triangular",  # Pluto
    15: "triangular",  # Bhaal
    19: "triangular",  # Fragsworth
    28: "triangular",  # Argaiv
    # exponencial (2^n por nível)
    11: "exponencial",  # Dogcog
    12: "exponencial",  # Fortuna
    13: "exponencial",  # Atman
    14: "exponencial",  # Dora
    17: "exponencial",  # Chronos
    18: "exponencial",  # Bubos
    20: "exponencial",  # Vaagur
    21: "exponencial",  # Kumawakamaru
    22: "exponencial",  # Chawedo
    23: "exponencial",  # Hecatoncheir
    24: "exponencial",  # Berserker
    25: "exponencial",  # Sniperino
    26: "exponencial",  # Kleptos
    27: "exponencial",  # Energon
    31: "exponencial",  # Revolc
    # 1 HS por nível
    16: "morgulis",     # Morgulis
    # n^1.5 por nível
    29: "potencia",     # Juggernaut
    32: "potencia",     # Nogardnit
    # removidos do jogo — mantidos só para saves antigos
    3: "triangular",    # Solomon
    6: "triangular",    # Khrysos
    7: "triangular",    # Thusia
    30: "exponencial",  # Iris
}

#: Custo em HS para invocar o 1º, 2º, … 26º ancient.
#: O save soma esse valor ao ``spentHeroSouls`` da entidade.
ANCIENT_SUMMON_COSTS = (
    1, 2, 4, 8, 16, 35, 70, 125, 250, 500, 800, 1_200, 1_700, 2_200,
    2_750, 3_400, 4_100, 5_000, 6_000, 7_500, 10_000, 12_500, 16_000,
    25_000, 35_000, 50_000,
)

#: Ancients retirados do jogo (patch 1.0 e 1.0e10). Só aparecem em saves
#: antigos; o otimizador nunca recomenda subir nenhum deles.
REMOVED_ANCIENTS = {3, 6, 7, 30}

#: Khrysos é o único ancient que ficou com nível máximo.
ANCIENT_MAX_LEVEL = {6: 10}

#: Compatibilidade: ancients cujo custo por nível é 1 HS.
ANCIENT_LINEAR_COST = {16}

#: Ancients de habilidade — nível é escolha do jogador, o otimizador não mexe.
SKILL_ANCIENTS = {20, 22, 23, 24, 25, 26, 27, 31}

#: Caminho do sprite de cada ancient, relativo à raiz do site.
ANCIENT_IMAGES = {
    aid: f"static/ancients/Ancient{aid:04d}.png" for aid in ANCIENT_NAMES
}

# ─────────────────────────────────────────────────────────────
#  OUTSIDERS (9 no total; o ID 4 não existe no jogo)
# ─────────────────────────────────────────────────────────────

OUTSIDER_NAMES = {
    1: "Xyliqil",
    2: "Chor'gorloth",
    3: "Phandoryss",
    5: "Ponyboy",
    6: "Borb",
    7: "Rhageist",
    8: "K'Ariqua",
    9: "Orphalas",
    10: "Sen-Akhan",
}

OUTSIDER_EFFECTS = {
    1: "Melhora os bônus de idle",
    2: "Reduz o custo dos ancients (-5% por nível, cumulativo)",
    3: "+100% de DPS por nível (custo linear: 1 AS/nível)",
    5: "Mais Hero Souls de bosses primais",
    6: "Melhora Kumawakamaru (menos monstros por zona)",
    7: "Melhora Atman (chance de primal)",
    8: "Melhora Bubos (vida dos bosses)",
    9: "Melhora Chronos (tempo de boss)",
    10: "Melhora Dora (monstros com tesouro)",
}

#: Outsiders cujo custo por nível é 1 AS (cumulativo = nível).
OUTSIDER_LINEAR_COST = {3}

#: Teto prático recomendado pela comunidade (não é limite do jogo).
OUTSIDER_SOFT_CAP = {2: 60}

#: Limite real do jogo. Chor'gorloth trava no nível 150 (11.325 AS).
OUTSIDER_MAX_LEVEL = {2: 150}

#: Caminho do sprite de cada outsider, relativo à raiz do site.
#: ``Outsider0004.png`` existe nos assets mas o ID 4 não é um outsider.
OUTSIDER_IMAGES = {
    oid: f"static/outsiders/Outsider{oid:04d}.png" for oid in OUTSIDER_NAMES
}


def hero_name(hero_id) -> str:
    try:
        return HERO_NAMES.get(int(hero_id), f"Hero #{hero_id}")
    except (TypeError, ValueError):
        return f"Hero #{hero_id}"


def ancient_name(ancient_id) -> str:
    try:
        return ANCIENT_NAMES.get(int(ancient_id), f"Ancient #{ancient_id}")
    except (TypeError, ValueError):
        return f"Ancient #{ancient_id}"


def outsider_name(outsider_id) -> str:
    try:
        return OUTSIDER_NAMES.get(int(outsider_id), f"Outsider #{outsider_id}")
    except (TypeError, ValueError):
        return f"Outsider #{outsider_id}"


def ancient_image(ancient_id) -> str:
    try:
        return ANCIENT_IMAGES.get(int(ancient_id), "")
    except (TypeError, ValueError):
        return ""


def outsider_image(outsider_id) -> str:
    try:
        return OUTSIDER_IMAGES.get(int(outsider_id), "")
    except (TypeError, ValueError):
        return ""


def hero_image(hero_id) -> str:
    try:
        hid = int(hero_id)
    except (TypeError, ValueError):
        return ""
    return f"static/heroes/{hid}.png" if hid in HERO_NAMES else ""
