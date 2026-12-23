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
    3: "+5% a +1% Hero Souls por boss primal, por nível",
    4: "+25% a +15% de ouro em idle, por nível",
    5: "+25% a +15% de DPS em idle, por nível",
    6: "Ouro inicial após ascensão",
    7: "Melhora a habilidade Metal Detector",
    8: "+5% de todo o ouro, por nível",
    9: "+50% de ouro de baús, por nível",
    10: "+15% de ouro de bosses primais, por nível",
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
    23: "+2s em Powersurge",
    24: "+2s em Super Clicks",
    25: "+2s em Lucky Strikes",
    26: "+2s em Metal Detector",
    27: "+2s em Golden Clicks",
    28: "+15% no bônus de gild, por nível",
    29: "+1% de DPS por nível enquanto clica",
    30: "Começa a run em uma zona mais alta",
    31: "+ chance de rubi dobrado em clickables",
    32: "+10% de DPS por Auto Clicker ocioso, por nível",
}

#: Ancients cujo custo por nível é ``nível`` HS (cumulativo n(n+1)/2).
#: Morgulis é o único linear (1 HS por nível, bônus proporcional).
ANCIENT_LINEAR_COST = {16}

#: Ancients de habilidade — nível é escolha do jogador, o otimizador não mexe.
SKILL_ANCIENTS = {20, 22, 23, 24, 25, 26, 27, 31, 6, 7, 30}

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

#: Teto prático recomendado pela comunidade.
OUTSIDER_SOFT_CAP = {2: 60}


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
