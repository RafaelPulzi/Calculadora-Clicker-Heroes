# -*- coding: utf-8 -*-
"""Builds do otimizador — definição única, usada pelas duas versões.

Cada build é um conjunto completo de parâmetros para os dois
otimizadores. Trocar de build troca *todos* eles de uma vez, o que é o
ponto: builds só são comparáveis se forem aplicadas inteiras.

Campos de uma build
-------------------

``label`` / ``short``
    Nome na interface.
``experimental``
    ``True`` marca as builds que são hipóteses a testar, não consenso.
``main``
    ID do ancient principal (5 = Siyalatas, 19 = Fragsworth). Só rotula.
``ratio``
    Modelo clássico (até 1e12 HS): nível = fração do nível do principal.
``oom``
    Modelo de end-game: ``nível = 10^(coef × log10 HS)``.
``support`` / ``support_share``
    Ancients de custo ``2^n``. ``support_share`` é a fatia do total de
    Hero Souls reservada ao grupo; ``support`` é o peso de cada um
    dentro dessa fatia.

    **Importante:** no end-game esses dois campos quase não mudam nada.
    Com custo ``2^n``, o nível que um orçamento compra é
    ``log2(orçamento)`` — triplicar a fatia compra +1,6 nível. Medido
    com 1e100 HS, ir de 10% para 30% de fatia move Bubos de 325 para
    328. Eles importam de verdade só antes do end-game, quando o bolo é
    pequeno. A diferença real entre builds está em ``oom`` e
    ``main_share``.

``main_share``
    Fatia dos Hero Souls **restantes depois do suporte ``2^n``** que o
    grupo multiplicativo (custo triangular e ``n^1.5``) pode consumir no
    modelo de end-game. O resto vai para Morgulis. ``None`` mantém o comportamento clássico: gasta o
    que der e Morgulis fica com as migalhas.

    O ótimo sai de uma conta curta. Um ancient triangular com fatia
    ``B`` chega ao nível ``√(2B)`` e dá um multiplicador ``∝ √B``;
    Morgulis dá ``∝ B``, linear. Maximizando o produto com ``k``
    ancients triangulares, a fatia ideal do grupo é
    ``0,5k / (0,5k + 1)`` — com ``k = 6`` dá 0,75, ou seja **um quarto
    de todos os Hero Souls deveria ir para Morgulis**. As builds
    clássicas deixam Morgulis com ~3%.
``outsiders`` / ``outsiders_classic``
    Pesos das Ancient Souls, no perfil de end-game e no clássico.
``chor_share``
    Fatia das AS para Chor'gorloth antes de tudo.
``rhageist``
    Nível fixo de Rhageist no perfil de end-game.
``hypothesis`` / ``when`` / ``steps``
    O que a build aposta, quando usar e como construí-la no jogo.

Os IDs: ancients 4 Libertas · 5 Siyalatas · 8 Mammon · 9 Mimzee ·
10 Pluto · 11 Dogcog · 12 Fortuna · 13 Atman · 14 Dora · 15 Bhaal ·
17 Chronos · 18 Bubos · 19 Fragsworth · 21 Kumawakamaru · 28 Argaiv ·
29 Juggernaut · 32 Nogardnit. Outsiders 2 Chor'gorloth · 3 Phandoryss ·
5 Ponyboy · 6 Borb · 7 Rhageist · 8 K'Ariqua · 9 Orphalas ·
10 Sen-Akhan.
"""

# Pesos de suporte de referência (proporção das tabelas da comunidade).
_SUPPORT_PADRAO = {21: 2.0, 13: 2.0, 14: 2.4, 18: 2.8, 17: 1.2, 11: 1.6, 12: 1.6}


BUILDS: dict[str, dict] = {

    # ── Clássicas ────────────────────────────────────────────────────
    "idle": {
        "label": "Idle",
        "short": "Idle",
        "experimental": False,
        "main": 5,
        "summary": "O consenso da comunidade para quem deixa o jogo rodando.",
        "when": "Padrão. Serve em qualquer fase e é a linha de base para "
                "comparar as builds experimentais.",
        "hypothesis": "",
        "ratio": {5: 1.00, 4: 0.93, 28: 1.00, 8: 0.93, 9: 0.93, 32: 0.90},
        "oom": {5: 0.50, 4: 0.50, 8: 0.50, 9: 0.50, 28: 0.50, 32: 0.40},
        "support": dict(_SUPPORT_PADRAO),
        "support_share": 0.10,
        "main_share": None,
        "outsiders": {6: 0.38, 8: 0.24, 3: 0.18, 5: 0.12, 10: 0.05, 9: 0.03},
        "outsiders_classic": {3: 0.34, 5: 0.18, 6: 0.30, 7: 0.10, 10: 0.08},
        "chor_share": 0.12,
        "rhageist": 10,
        "steps": [
            "Siyalatas, Libertas, Mammon, Mimzee e Argaiv na mesma ordem de grandeza.",
            "Nogardnit um pouco atrás — só rende com Auto Clickers ociosos.",
            "Atman e Kumawakamaru até a assíntota; o resto do suporte acompanha.",
            "Morgulis recebe tudo o que sobrar, sempre por último.",
        ],
    },

    "hybrid": {
        "label": "Híbrido",
        "short": "Híbrido",
        "experimental": False,
        "main": 19,
        "summary": "Clica nos bosses e deixa idle no farm.",
        "when": "Quando você acompanha a run mas não fica clicando o tempo todo.",
        "hypothesis": "",
        "ratio": {5: 0.70, 4: 0.65, 19: 1.00, 15: 0.80, 29: 0.80,
                  28: 1.00, 8: 0.93, 9: 0.93},
        "oom": {5: 0.50, 4: 0.50, 19: 0.50, 15: 0.50, 29: 0.40, 32: 0.40,
                8: 0.50, 9: 0.50, 10: 0.50, 28: 0.50},
        "support": dict(_SUPPORT_PADRAO),
        "support_share": 0.10,
        "main_share": None,
        "outsiders": {6: 0.34, 8: 0.22, 3: 0.24, 5: 0.12, 10: 0.05, 9: 0.03},
        "outsiders_classic": {3: 0.40, 5: 0.20, 6: 0.22, 7: 0.10, 10: 0.08},
        "chor_share": 0.12,
        "rhageist": 10,
        "steps": [
            "Fragsworth e Siyalatas lado a lado.",
            "Bhaal acompanha Fragsworth; Juggernaut fica uma ordem de grandeza atrás.",
            "Pluto entra porque os Golden Clicks passam a valer.",
            "Morgulis por último.",
        ],
    },

    "active": {
        "label": "Active",
        "short": "Active",
        "experimental": False,
        "main": 19,
        "summary": "Build de clique, com auto clicker em cima do boss.",
        "when": "Quando você usa Auto Clickers nos heróis e não em idle.",
        "hypothesis": "",
        "ratio": {19: 1.00, 15: 0.80, 29: 0.80, 28: 1.00,
                  8: 0.93, 9: 0.93, 10: 0.80},
        "oom": {19: 0.50, 15: 0.50, 29: 0.40, 8: 0.50, 9: 0.50,
                10: 0.50, 28: 0.50},
        "support": dict(_SUPPORT_PADRAO),
        "support_share": 0.10,
        "main_share": None,
        "outsiders": {6: 0.30, 8: 0.20, 3: 0.30, 5: 0.12, 10: 0.05, 9: 0.03},
        "outsiders_classic": {3: 0.46, 5: 0.22, 6: 0.14, 7: 0.10, 10: 0.08},
        "chor_share": 0.12,
        "rhageist": 10,
        "steps": [
            "Fragsworth é o principal; Siyalatas e Libertas ficam fora.",
            "Bhaal acompanha Fragsworth, Juggernaut um pouco atrás.",
            "Auto Clickers todos nos heróis, nenhum ocioso.",
            "Morgulis por último.",
        ],
    },

    # ── Experimentais ────────────────────────────────────────────────
    "colheita": {
        "label": "Colheita de Ancient Souls",
        "short": "Colheita",
        "experimental": True,
        "main": 5,
        "summary": "Abre mão de zona para maximizar Ancient Souls por hora.",
        "when": "Transcendent Power abaixo de 24% (menos de ~25.000 AS). "
                "É a fase em que nada rende mais do que AS.",
        "hypothesis": "AS = 5·log10(HS) é logarítmico: o que maximiza AS por "
                      "hora não é a run mais longa, é a mais frequente. "
                      "Abaixo de 25.000 AS esta build deve bater qualquer "
                      "outra em AS/hora, mesmo perdendo HZE no curto prazo.",
        "ratio": {5: 1.00, 4: 0.93, 28: 1.00, 8: 0.93, 9: 0.93, 32: 0.90},
        "oom": {5: 0.50, 4: 0.50, 8: 0.50, 9: 0.50, 28: 0.50, 32: 0.40},
        # Suporte enxuto: só o que acelera a run. Bubos e Chronos são
        # coisa de boss e ficam no mínimo — o HS poupado vira Morgulis.
        "support": {21: 3.0, 13: 3.0, 14: 1.5, 11: 1.0, 12: 1.0, 17: 0.4, 18: 0.4},
        "support_share": 0.05,
        "main_share": 0.82,
        "outsiders": {5: 0.40, 3: 0.25, 6: 0.25, 10: 0.06, 8: 0.02, 9: 0.02},
        "outsiders_classic": {5: 0.40, 3: 0.30, 6: 0.22, 10: 0.08},
        "chor_share": 0.12,
        "rhageist": 10,
        "steps": [
            "Transcenda a cada 3–4 ascensões que gerem AS novas — não espere "
            "a run longa.",
            "Marque sempre 'Respec on Transcension': as AS voltam inteiras.",
            "Ponyboy é a prioridade das AS: entra como (1 + 10·nível²) nos "
            "Hero Souls primais, é o único efeito quadrático do jogo.",
            "Atman e Kumawakamaru na assíntota — primal garantido e zona rápida.",
            "Deixe Bubos e Chronos no mínimo: boss lento não importa quando a "
            "run é curta.",
            "Pare quando o TP passar de 24% e troque para Supressão ou Fronteira.",
        ],
    },

    "equilibrio": {
        "label": "Equilíbrio Morgulis",
        "short": "Equilíbrio",
        "experimental": True,
        "main": 5,
        "summary": "Divide os Hero Souls na proporção que maximiza o produto "
                   "dos multiplicadores. Morgulis fica com um quarto.",
        "when": "Qualquer fase de end-game. É a variação mais barata de testar: "
                "muda só a divisão, não a lista de ancients.",
        "hypothesis": "Um ancient triangular com fatia B rende multiplicador "
                      "∝ √B; Morgulis rende ∝ B. Maximizando o produto com k "
                      "ancients triangulares, a fatia ideal do grupo é "
                      "0,5k/(0,5k+1) = 0,75 para k=6 — Morgulis deveria levar "
                      "25% de tudo. As builds clássicas dão ~3% a ele. "
                      "A conta prevê ×6 de DPS, ou +4 zonas por transcensão.",
        "ratio": {5: 1.00, 4: 0.93, 28: 1.00, 8: 0.93, 9: 0.93, 32: 0.90},
        "oom": {5: 0.50, 4: 0.50, 8: 0.50, 9: 0.50, 28: 0.50, 32: 0.40},
        "support": dict(_SUPPORT_PADRAO),
        "support_share": 0.10,
        "main_share": 0.75,
        "outsiders": {6: 0.38, 8: 0.24, 3: 0.18, 5: 0.12, 10: 0.05, 9: 0.03},
        "outsiders_classic": {3: 0.34, 5: 0.18, 6: 0.30, 7: 0.10, 10: 0.08},
        "chor_share": 0.12,
        "rhageist": 10,
        "steps": [
            "Nada muda na lista de ancients — muda quanto cada um leva.",
            "Suba Siyalatas, Libertas, Mammon, Mimzee e Argaiv até gastarem "
            "juntos 75% dos seus Hero Souls, e não 100%.",
            "Todo o resto vai para Morgulis, de uma vez, no fim.",
            "Confira na aba Gráficos: a barra de Morgulis deve ficar perto de "
            "um quarto do total.",
            "Compare com a build Idle na mesma transcensão — é um A/B limpo.",
        ],
    },

    "supressao": {
        "label": "Supressão de monstros",
        "short": "Supressão",
        "experimental": True,
        "main": 5,
        "summary": "Compra tempo em vez de DPS: menos monstros, bosses mais fracos.",
        "when": "TP no teto (≥ 25.000 AS) e HZE acima de 300.000.",
        "hypothesis": "Acima de 300.000 a run é limitada por quantos monstros "
                      "você precisa matar, não por DPS. Mover 10 pontos de "
                      "Phandoryss para K'Ariqua deve render mais zonas por "
                      "transcensão do que o inverso.",
        "ratio": {5: 1.00, 4: 0.93, 28: 1.00, 8: 0.93, 9: 0.93, 32: 0.90},
        "oom": {5: 0.50, 4: 0.50, 8: 0.50, 9: 0.50, 28: 0.50, 32: 0.40},
        # Bubos pesado: cada nível dele economiza centenas de AS em K'Ariqua.
        "support": {18: 4.0, 21: 2.2, 13: 2.0, 14: 2.0, 17: 1.4, 11: 1.2, 12: 1.2},
        "support_share": 0.22,
        "main_share": 0.72,
        "outsiders": {6: 0.34, 8: 0.34, 3: 0.14, 5: 0.10, 10: 0.05, 9: 0.03},
        "outsiders_classic": {3: 0.30, 5: 0.16, 6: 0.34, 8: 0.12, 10: 0.08},
        "chor_share": 0.12,
        "rhageist": 10,
        "steps": [
            "Borb exatamente no alvo HZE/5.000 — nem um nível a mais, ele não "
            "compra zona nenhuma depois disso.",
            "K'Ariqua com a mesma fatia de Borb: na zona 1.000.000 o boss "
            "carrega +800 monstros de vida e Bubos sozinho tira 2,39.",
            "Bubos é o ancient mais caro em Hero Souls por efeito — leve-o o "
            "mais alto que o orçamento permitir antes de encher Morgulis.",
            "Rhageist em 10 níveis (55 AS) crava o primal em 100%.",
            "Xyliqil fica em 0.",
        ],
    },

    "timer": {
        "label": "Timer longo",
        "short": "Timer",
        "experimental": True,
        "main": 5,
        "summary": "Troca tempo de relógio por zonas: bosses com minutos de prazo.",
        "when": "Sessões idle longas (8h+) sem ninguém olhando, com TP no teto.",
        "hypothesis": "Dobrar o tempo de boss equivale a metade do DPS exigido "
                      "(+1,59 zona). Orphalas 100 dá 38 minutos por boss, "
                      "~11 zonas de graça, e não custa Hero Souls. Em sessão "
                      "longa deve bater a mesma quantidade de AS em Phandoryss; "
                      "em sessão curta deve perder.",
        "ratio": {5: 1.00, 4: 0.93, 28: 1.00, 8: 0.93, 9: 0.93, 32: 0.90},
        "oom": {5: 0.50, 4: 0.50, 8: 0.50, 9: 0.50, 28: 0.50, 32: 0.40},
        "support": {17: 4.0, 18: 3.0, 21: 2.0, 13: 2.0, 14: 1.6, 11: 1.0, 12: 1.0},
        "support_share": 0.18,
        "main_share": 0.75,
        "outsiders": {9: 0.30, 6: 0.26, 8: 0.20, 3: 0.12, 5: 0.08, 10: 0.04},
        "outsiders_classic": {3: 0.30, 5: 0.16, 6: 0.26, 9: 0.20, 10: 0.08},
        "chor_share": 0.12,
        "rhageist": 10,
        "steps": [
            "Chronos o mais alto possível: ele sozinho satura em +30s.",
            "Orphalas multiplica esses 30s em +75% por nível — é aqui que o "
            "tempo aparece de verdade.",
            "Confira que Orphalas NÃO está desligado nas configurações do jogo.",
            "Deixe a run virar a noite: a build só paga se ninguém interromper.",
            "Para ascender rápido, desligue Orphalas nas configurações e volte "
            "para Supressão.",
        ],
    },

    "fronteira": {
        "label": "Fronteira",
        "short": "Fronteira",
        "experimental": True,
        "main": 5,
        "summary": "Só o que não converge: Borb e K'Ariqua, no alvo exato da zona.",
        "when": "HZE acima de 1.000.000, rumo ao soft cap de 5.460.000.",
        "hypothesis": "Todo ganho de DPS converge: ×10 de Hero Souls devolve "
                      "~13 zonas de 51,6 investidas. Borb e K'Ariqua são os "
                      "únicos efeitos lineares e sem teto do jogo — eles "
                      "anulam penalidade em vez de comprar dano. Esta build "
                      "aposta que perto do soft cap é a única alocação cujo "
                      "retorno não converge.",
        "ratio": {5: 1.00, 4: 0.93, 28: 1.00, 8: 0.93, 9: 0.93, 32: 0.90},
        "oom": {5: 0.50, 4: 0.50, 8: 0.50, 9: 0.50, 28: 0.50, 32: 0.40},
        # Bubos ao máximo: 275 níveis dele economizam ~119.000 AS de K'Ariqua.
        "support": {18: 6.0, 21: 2.4, 13: 1.6, 14: 1.6, 17: 1.2, 11: 0.8, 12: 0.8},
        "support_share": 0.30,
        "main_share": 0.68,
        "outsiders": {6: 0.45, 8: 0.40, 3: 0.07, 5: 0.05, 10: 0.02, 9: 0.01},
        "outsiders_classic": {6: 0.40, 8: 0.30, 3: 0.18, 5: 0.08, 10: 0.04},
        "chor_share": 0.12,
        "rhageist": 10,
        "steps": [
            "Borb no alvo HZE/5.000. Na zona 5.460.000 isso é nível 1.092 "
            "(596.778 AS) — some esse número ao seu planejamento de AS.",
            "K'Ariqua logo atrás: ele é o único jeito de escalar a redução de "
            "vida de boss, que cresce +0,4 monstro a cada 500 zonas.",
            "Despeje Hero Souls em Bubos até doer: é a troca mais rentável do "
            "jogo (HS são abundantes, AS são logarítmicas).",
            "Phandoryss vira depósito da sobra — 1e6 AS nele valem 32 zonas, "
            "então não é prioridade, mas AS parada não rende nada.",
            "Não acumule AS além do necessário: o TP já está no teto e AS "
            "guardada não dá bônus nenhum.",
        ],
    },
}

#: Ordem de exibição na interface.
BUILD_ORDER = ("idle", "hybrid", "active", "equilibrio", "colheita",
               "supressao", "timer", "fronteira")

#: Builds clássicas, mantidas como valores aceitos de ``playstyle``.
PLAYSTYLES = ("idle", "active", "hybrid")

DEFAULT_BUILD = "idle"


def get_build(name) -> dict:
    """Devolve a definição de uma build, caindo na padrão se não existir."""
    if isinstance(name, str) and name in BUILDS:
        return BUILDS[name]
    return BUILDS[DEFAULT_BUILD]


def build_name(name) -> str:
    """Normaliza o nome de uma build."""
    return name if isinstance(name, str) and name in BUILDS else DEFAULT_BUILD


def build_catalog() -> list[dict]:
    """Resumo de todas as builds, para a interface."""
    return [
        {
            "id": key,
            "label": BUILDS[key]["label"],
            "short": BUILDS[key]["short"],
            "experimental": BUILDS[key]["experimental"],
            "summary": BUILDS[key]["summary"],
            "when": BUILDS[key]["when"],
            "hypothesis": BUILDS[key]["hypothesis"],
            "steps": BUILDS[key]["steps"],
        }
        for key in BUILD_ORDER
    ]
