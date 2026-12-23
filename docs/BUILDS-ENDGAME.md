# Builds de end-game — como empurrar o teto

Este projeto existe para **testar builds novas de end-game**. Este documento
monta as builds a partir das fórmulas do jogo, diz exatamente onde está a
parede, e propõe três configurações para atacá-la — com o procedimento de
medição para saber se funcionaram.

Nada aqui é "o ótimo provado". São hipóteses derivadas das fórmulas
publicadas, prontas para serem rodadas no otimizador e comparadas.

---

## Índice

- [Onde fica o teto, de verdade](#onde-fica-o-teto-de-verdade)
- [As cinco equações que governam o end-game](#as-cinco-equações-que-governam-o-end-game)
- [Por que a progressão converge](#por-que-a-progressão-converge)
- [As penalidades por zona, em números](#as-penalidades-por-zona-em-números)
- [Build A — Supressão de monstros](#build-a--supressão-de-monstros)
- [Build B — Troca Hero Souls por Ancient Souls](#build-b--troca-hero-souls-por-ancient-souls)
- [Build C — Timer longo](#build-c--timer-longo)
- [O que *não* funciona](#o-que-não-funciona)
- [As builds no otimizador](#as-builds-no-otimizador)
- [A fatia de Morgulis: a conta que ninguém faz](#a-fatia-de-morgulis-a-conta-que-ninguém-faz)
- [O preço de cada zona, em ordens de grandeza](#o-preço-de-cada-zona-em-ordens-de-grandeza)
- [Os gráficos de análise](#os-gráficos-de-análise)
- [Como testar no projeto](#como-testar-no-projeto)

---

## Onde fica o teto, de verdade

Há três "tetos" diferentes e é importante não confundi-los:

| Teto | Zona | O que é |
|---|---|---|
| Prático | varia | onde a sua build para de avançar |
| **Soft cap** | **≈ 5.460.000** | limite de precisão numérica do jogo; a progressão desacelera até parar |
| Hard cap | 2.147.483.635 | `2³¹ − 13`: a zona é um inteiro de 32 bits; além disso o jogo trava |

O soft cap de ~5,46M é o número que vale como alvo. Quanto ao recorde da
comunidade: **não existe placar oficial nem recorde verificado**. O que se
acha são relatos avulsos em fórum (de 25 mil a 46 mil zonas em threads de
2021) e conquistas do jogo que param em *Point of No Return* — zona
1.000.000. Então "ultrapassar o teto da comunidade" aqui significa, de forma
mensurável:

1. passar das conquistas máximas do jogo (250 mil → 1 milhão);
2. depois disso, maximizar o **ganho de zona por transcensão**, que é a única
   métrica que ainda se move perto do soft cap.

---

## As cinco equações que governam o end-game

Todas conferidas na wiki oficial e já implementadas no projeto.

**1. Vida dos monstros**

```
HP(zona+1) / HP(zona) = 1,545      (a partir da zona 200.000)
```

→ **cada ×10 de DPS compra 5,29 zonas**. Esse é o câmbio que importa.

**2. Ancient Souls por transcensão**

```
AS = floor( 5 × log10(Hero Souls sacrificadas) )
```

→ logarítmico. Sacrificar `1e100` HS rende **500 AS**. Sacrificar `1e200`
rende 1.000. Dobrar o expoente dobra as AS; dobrar as HS não faz quase nada.

**3. Transcendent Power**

```
TP = 25 − 23 × e^(−0,0003 × AS)      (teto: 25%)
```

| AS | TP | AS | TP |
|---|---|---|---|
| 1.100 | 8,47% | 15.000 | 24,74% |
| 2.500 | 14,14% | 20.000 | 24,94% |
| 5.000 | 19,87% | 25.000 | 24,99% |
| 10.000 | 23,86% | 30.000 | **25,00%** |

→ **TP satura em ~30.000 AS**. Toda AS depois disso só vale como nível de
outsider.

**4. Hero Souls por boss primal**

```
BonusSouls = 20 × (1 + 10 × Ponyboy²) × (1 + TP%)^(zona/5 − 20)
```

→ com TP no teto, as HS de uma run multiplicam por 10 a cada **51,6 zonas**
de HZE. Com TP em 8,47% (o save de exemplo deste repositório), são 141,6
zonas para o mesmo ×10 — **2,7× mais lento**.

**5. Os ancients de decaimento exponencial**

```
Kumawakamaru:  −8  × (1 − e^(−0,025·n)) × Borb
Bubos:         −5  × (1 − e^(−0,002·n)) × K'Ariqua
Atman:        +75  × (1 − e^(−0,013·n)) × Rhageist
```

Custo `2ⁿ` por nível. Repare na constante de decaimento: Bubos converge
**12,5× mais devagar** que Kumawakamaru. É o ancient mais caro do jogo em
termos de efeito por Hero Soul, e é justamente o que importa no end-game.

---

## Por que a progressão converge

Junte as equações 1 e 4:

- ganhar 51,6 zonas de HZE → ×10 nas Hero Souls da próxima run;
- ×10 nas HS → Morgulis dá ×10 de DPS, Siyalatas/Argaiv/Libertas/Mammon/
  Mimzee sobem `√10 ≈ 3,2` em nível cada (regra de ordem de grandeza, coef.
  0,5). Somando tudo, o DPS fica em torno de `HS^2,5`;
- `10^2,5 ≈ 316` de DPS → `log(316)/log(1,545) ≈ 13,2` zonas.

**51,6 zonas investidas devolvem ~13,2 zonas.** O fator é ~0,26: a série
converge, e o ponto de convergência é o soft cap. Esse é o teto, e ele não
é uma parede — é uma assíntota.

Daí sai a única estratégia que funciona: **não dá para vencer o 1,545 por
zona, dá para reduzir quantas vezes você paga por ele.** É isso que os
outsiders de supressão fazem.

---

## As penalidades por zona, em números

A cada 500 zonas o jogo soma, cumulativamente: +0,1 monstro por zona,
+0,4 monstro de vida no boss, −2% de chance de primal (piso 5%), −2s no
timer do boss (piso 2s), e multiplica a chance de baú por 0,994.

| Zona | +monstros/zona | +vida do boss | Primal base | Timer | Chance de baú | **Borb necessário** |
|---|---|---|---|---|---|---|
| 100.000 | +20 | +80 | 5% | 2s | ×0,30 | 20 (210 AS) |
| 300.000 | +60 | +240 | 5% | 2s | ×0,027 | 60 (1.830 AS) |
| 1.000.000 | +200 | +800 | 5% | 2s | ×5,9e−6 | **200 (20.100 AS)** |
| 5.460.000 | +1.092 | +4.368 | 5% | 2s | ×2,9e−29 | 1.092 (596.778 AS) |

A coluna do Borb sai da álgebra: Kumawakamaru satura em −8 monstros, cada
nível de Borb soma 12,5% disso (= 1 monstro inteiro), e 1 monstro equivale a
`500 / 0,1 = 5.000` zonas de penalidade. Logo:

```
Borb ideal = HZE / 5.000
```

O otimizador do projeto agora calcula e mostra esse alvo, e **para** nele:
Borb acima do alvo não compra zona nenhuma, e a sobra vai para Phandoryss.

---

## Build A — Supressão de monstros

**Para quem já tem TP no teto (≥ 25.000 AS) e HZE acima de 300 mil.**

A tese: no regime acima, 80% do tempo de uma run é gasto matando os
`10 + HZE/5000` monstros de cada zona normal e os `5 + 0,4·HZE/500` monstros
de vida de cada boss. DPS não resolve isso — tempo resolve, e os supressores
compram tempo.

```
Ancients   (fatia de 10% das HS para o grupo 2ⁿ, resto nos multiplicadores)
  Siyalatas / Libertas / Mammon / Mimzee / Argaiv ... 10^(0,5 × log10 HS)
  Nogardnit .......................................... 10^(0,4 × log10 HS)
  Kumawakamaru / Atman / Dora / Chronos / Dogcog / Fortuna ... assíntota
  Bubos ............. o mais alto que as HS permitirem (prioridade absoluta)
  Morgulis .......................................... toda a sobra

Outsiders  (perfil "end-game" do otimizador, HZE ≥ 150.000)
  Chor'gorloth ...... 60      (desconto já passa de 95%)
  Rhageist .......... 10      (alvo fixo: leva o primal a 100%)
  Borb .............. HZE / 5.000
  K'Ariqua .......... 24% das AS restantes
  Phandoryss ........ 18% + toda a sobra
  Ponyboy ........... 12%
  Sen-Akhan ......... 5%
  Orphalas .......... 3%
  Xyliqil ........... 0
```

**Exemplo concreto** — 60.000 AS, HZE 1.000.000, idle. O otimizador devolve:

| Outsider | Nível | Custo |
|---|---|---|
| Chor'gorloth | 60 | 1.830 AS |
| Phandoryss | 12.690 | 12.690 AS |
| Ponyboy | 117 | 6.903 AS |
| **Borb** | **200** | **20.100 AS** |
| Rhageist | 10 | 55 AS |
| **K'Ariqua** | **166** | **13.861 AS** |
| Orphalas | 58 | 1.711 AS |
| Sen-Akhan | 75 | 2.850 AS |

**O que mudou em relação ao plano clássico:** K'Ariqua e Orphalas saíam
zerados ("rendem pouco"). Na zona 1 milhão o boss carrega +800 monstros de
vida; Bubos sozinho, no nível 325 que `1e100` HS pagam, tira só −2,39. Sem
K'Ariqua, cada boss custa 335× mais tempo do que precisaria.

**Hipótese a testar:** mover 10 pontos percentuais de Phandoryss para
K'Ariqua rende mais zonas por transcensão do que o inverso, em qualquer
HZE acima de 300 mil.

---

## Build B — Troca Hero Souls por Ancient Souls

**Para quem ainda está abaixo de 25.000 AS.** É o caso do save de exemplo
deste repositório: 1.100 AS, TP de 8,47%.

Com TP em 8,47% você precisa de 141,6 zonas de HZE para multiplicar as HS por
10. Com TP no teto, 51,6. **Antes de 25.000 AS, nada rende mais do que AS.**

A alavanca está na equação 2: `AS = 5 × log10(HS)`. Ela é logarítmica, então
o que maximiza AS por hora **não é** a run mais longa — é a frequência.

```
Regra:
  TP < 24%  →  transcender a cada 3–4 ascensões que gerem AS novas
  TP ≥ 24%  →  parar de transcender por calendário e passar para a Build A
```

Em números, com 1.100 AS e `1e100` HS por run (500 AS por transcensão):
chegar a 25.000 AS são ~48 transcensões. Cada uma devolve as AS do respec
inteiras, então não há perda — só tempo.

```
Ancients durante a fase B (barato de propósito)
  Siyalatas / Libertas / Mammon / Mimzee / Argaiv ... regra de √HS
  Atman + Kumawakamaru .............................. assíntota (baratos)
  Bubos / Chronos ................................... o mínimo
  Morgulis .......................................... sobra

Outsiders durante a fase B
  Chor'gorloth ...... 60
  Ponyboy ........... peso alto — entra ao quadrado em BonusSouls
  Phandoryss ........ resto
  Borb .............. HZE / 5.000
  K'Ariqua / Orphalas / Sen-Akhan ... 0 (ainda não compensam)
```

**Por que Ponyboy aqui e não na Build A:** ele entra como `(1 + 10·nível²)`,
quadrático, enquanto Phandoryss é linear. Com AS escassas o quadrático ganha;
com AS abundantes o Ponyboy já está alto o bastante e a margem vai para os
supressores.

**Hipótese a testar:** abaixo de 25.000 AS, a build que maximiza
AS-por-hora bate qualquer build que maximize HZE, mesmo perdendo zonas no
curto prazo.

---

## Build C — Timer longo

**Experimental. Troca tempo de relógio por zonas.**

O timer do boss está no piso de 2s desde a zona 7.000. Chronos soma até +30s,
e Orphalas multiplica **esse acréscimo** em +75% por nível. Com Orphalas em
100, o boss ganha `30 × 76 = 2.280s` — 38 minutos por boss.

Dobrar o tempo de boss equivale a metade do DPS exigido, ou seja
`log(2)/log(1,545) = 1,59` zona. Orphalas 100 vale `log(76)/log(1,545) ≈ 11,3`
zonas de graça. Orphalas 500 vale ~14,6 zonas.

É pouco por nível, mas é **cumulativo com tudo** e não depende de HS. O custo
é que as runs ficam lentas — a própria wiki recomenda desligar Orphalas nas
configurações quando se quer ascender rápido.

```
Quando faz sentido:
  ✔ você joga idle e deixa rodando de madrugada
  ✔ TP já está no teto (não há pressa para transcender)
  ✘ você está na Build B, onde frequência de transcensão é tudo
```

**Hipótese a testar:** em uma sessão idle de 8+ horas sem supervisão, Orphalas
alto rende mais HZE final do que a mesma quantidade de AS em Phandoryss.
Em sessões curtas, o inverso.

---

## O que *não* funciona

| Ideia | Por que não |
|---|---|
| **Despejar AS em Phandoryss** | +100% DPS por nível é **linear**. 1e6 AS = ×1e6 de DPS = `log(1e6)/log(1,545)` = **31,8 zonas**. Um milhão de Ancient Souls por 32 zonas. |
| **Acumular AS além de 30.000 por causa do TP** | TP satura em 25,000%. De 30.000 para 1 milhão de AS o TP não muda. |
| **Xyliqil** | `1,5^nível` sobre os bônus de *idle*, não sobre o DPS. Escala mal e o cálculo da comunidade o zera. |
| **Chor'gorloth acima de 60** | O desconto é `1 − 0,95^nível`: no 60 já são 95,4%, no 150 (teto do jogo) são 99,95%. Os 90 níveis extras custam 9.495 AS por 4,5 pontos percentuais. |
| **Solomon, Khrysos, Thusia, Iris** | Removidos do jogo (patches 1.0 e 1.0e10). Hero Souls neles são perdidos. |
| **Rhageist alto** | Com Atman na assíntota (+73,9%) e a base no piso de 5%, bastam **2 níveis** de Rhageist para cravar os 100% de chance de primal. O projeto usa 10 por segurança — 55 AS. |
| **Subir Kumawakamaru além de ~400** | `−8 × (1 − e^(−0,025n))`: no nível 400 o efeito já é −7,9996 de um máximo de −8. O nível 401 custa `2^401` Hero Souls por 0,00001 monstro. |

---

## A troca que ninguém faz: Bubos contra K'Ariqua

Esta é a decisão mais rentável do end-game e vale um parágrafo próprio.

Bubos e K'Ariqua atacam o mesmo problema (vida do boss) com moedas
diferentes: Bubos custa Hero Souls (`2ⁿ`), K'Ariqua custa Ancient Souls
(`n(n+1)/2`). Para anular os +800 monstros de vida da zona 1.000.000:

| Bubos | Efeito de Bubos | K'Ariqua necessário | Custo em AS |
|---|---|---|---|
| 325 (≈ `1e100` HS) | −2,39 | 668 | **223.125 AS** |
| 600 (≈ `1e181` HS) | −3,49 | 456 | **104.161 AS** |

**275 níveis a mais de Bubos economizam 119.000 Ancient Souls.** Como Hero
Souls são abundantes no end-game (`1e100` por run) e Ancient Souls são
logarítmicas e escassas, essa troca é quase sempre vantajosa — e é
exatamente por isso que o peso de Bubos (2,8) é o maior da tabela
`LOG_SCALED` no otimizador.

**Hipótese a testar:** elevar o peso de Bubos de 2,8 para 4,0 (ou subir
`SUPPORT_HS_SHARE` de 10% para 20%) libera AS suficiente para compensar o
Morgulis perdido.

---

## As builds no otimizador

As três builds deste documento viraram presets selecionáveis, junto com
mais duas. Na aba **Otimizador** o seletor **Build** troca de uma vez
todos os parâmetros dos dois otimizadores, e o painel abaixo lista os
passos para construí-la no jogo. Builds marcadas *experimental* são
hipóteses a medir, não consenso.

Fonte única: [`app/data/builds.py`](../app/data/builds.py). As duas
versões do site leem o mesmo arquivo, serializado para JavaScript por
`tools/gamedata_js.py`, então nunca divergem.

| Build | Tipo | Aposta | Quando usar |
|---|---|---|---|
| **Idle** | consenso | — | padrão, linha de base |
| **Híbrido** | consenso | — | clica nos bosses, idle no farm |
| **Active** | consenso | — | auto clicker nos heróis |
| **Equilíbrio Morgulis** | experimental | Morgulis merece 1/4 de tudo | qualquer fase de end-game |
| **Colheita de AS** | experimental | runs curtas rendem mais AS/hora | TP < 24% |
| **Supressão** | experimental | tempo vale mais que DPS | TP no teto, HZE > 300 mil |
| **Timer longo** | experimental | Orphalas paga em sessão de 8h+ | idle sem supervisão |
| **Fronteira** | experimental | só Borb e K'Ariqua não convergem | HZE > 1 milhão |

### O eixo que importa: `main_share`

Cada build define três coisas que mexem no plano de Hero Souls:

- **`oom`** — quais ancients recebem investimento e com que coeficiente
  sobre a ordem de grandeza (`nível = 10^(coef × log10 HS)`);
- **`main_share`** — que fatia das Hero Souls o grupo multiplicativo pode
  consumir; o resto é de Morgulis;
- **`support` / `support_share`** — os ancients de custo `2^n`.

Medindo com 1e100 Hero Souls, o terceiro item **quase não muda nada**:

| `support_share` | Nível de Bubos |
|---|---|
| 5% | 322 |
| 10% | 325 |
| 22% | 327 |
| 30% | 328 |

Triplicar a fatia compra 3 níveis. É o custo `2^n` funcionando: o nível
que um orçamento compra é `log2(orçamento)`. **Mexer nos pesos de suporte
no end-game é perda de tempo** — a diferença real entre builds está em
`oom` e em `main_share`.

---

## A fatia de Morgulis: a conta que ninguém faz

Este é o achado mais barato de testar do documento.

Um ancient de custo triangular com fatia `B` dos Hero Souls chega ao
nível `√(2B)`, e o bônus dele é proporcional ao nível — ou seja, rende
`∝ √B`. Morgulis custa **1 Hero Soul por nível**, então rende `∝ B`,
linear.

Maximizando o produto de `k` raízes por um termo linear, com
`B₁ + … + B_k + B_m = B`:

```
maximizar   0,5·ln B₁ + … + 0,5·ln B_k + ln B_m
⇒ cada raiz fica com   0,5 / (0,5k + 1)   do bolo
⇒ Morgulis fica com      1 / (0,5k + 1)
```

Com `k = 6` (Siyalatas, Libertas, Mammon, Mimzee, Argaiv, Nogardnit):
o grupo leva **75%** e **Morgulis leva 25%**.

As builds clássicas dão a Morgulis **3,4%** — ele só recebe o troco
depois que todo o resto subiu. Medido no otimizador com 1e100 HS:

| Build | Morgulis | Siyalatas |
|---|---|---|
| Idle | 3,4% das HS | 5,64e49 |
| Equilíbrio | 23,2% das HS | 4,99e49 |

Siyalatas cai 12%, Morgulis sobe 7×. Em multiplicador de DPS a conta dá
**≈ ×6**, ou **+4 zonas por transcensão** — de graça, sem mudar um único
ancient de lugar. É um A/B limpo: mesma lista, divisão diferente.

Se a medição não confirmar, a hipótese que cai é a de que o bônus de
Morgulis (+11% de DPS por nível) seja mesmo multiplicativo com os
demais. Vale medir antes de acreditar.

---

## O preço de cada zona, em ordens de grandeza

Juntando as duas pernas do modelo:

- **Hero Souls → zona.** Com expoente de DPS `E` (soma dos coeficientes
  `oom` mais 1 de Morgulis), cada ×10 de Hero Souls vale
  `E / log10(1,545) = E / 0,1889` zonas. Para a build Idle, `E = 3,9` →
  **20,6 zonas por ×10 HS**.
- **Zona → Hero Souls.** `BonusSouls ∝ (1 + TP%)^(zona/5)`. Com o TP no
  teto, são `log10(1,25)/5 = 0,0194` ordens de grandeza por zona, ou
  **51,6 zonas para cada ×10 HS**.

A razão `20,6 / 51,6 = 0,40` é menor que 1, e é por isso que a
progressão converge: cada ciclo devolve 40% do que custou.

Invertendo a primeira perna, as Hero Souls necessárias para uma zona
alvo, partindo de onde você está:

```
log10(HS) = log10(HS_atual) + (zona − HZE_atual) × 0,1889 / E
```

Com HZE 101.027 e 1e100 Hero Souls, build Idle, o soft cap de 5.460.000
pede **10^272.931 Hero Souls**. Não é exagero de notação: é um número
com 272 mil dígitos.

A assimetria com as Ancient Souls é o ponto:

| Para a zona 5.460.000 | Precisa de |
|---|---|
| Hero Souls | ~10^272.931 |
| Ancient Souls (Borb no alvo 1.092) | 596.778 |

As Ancient Souls são **alcançáveis**. As Hero Souls não são — e nenhuma
build muda isso, porque `E` entra dividindo um expoente. Dobrar `E` só
corta o expoente pela metade: 10^136.000 continua inalcançável.

**A conclusão honesta: não existe build que leve alguém à zona
5.460.000.** O soft cap não é um alvo de build, é o ponto em que a
representação numérica do jogo deixa de acompanhar `1,545^zona`. O que
as builds deste documento disputam é a faixa em que o jogo ainda
responde — dezenas de milhares de zonas, não milhões.

---

## Os gráficos de análise

A aba **Gráficos** ganhou uma seção *Análise de end-game*, calculada das
fórmulas acima e do seu save, sem depender de histórico:

| Gráfico | O que responde |
|---|---|
| **O preço de cada zona** | quantas HS e AS cada zona custa, até o soft cap |
| **O mesmo orçamento, build a build** | o que cada build faz de diferente com o seu saldo de hoje |
| **Saturação dos outsiders** | quem trava (Chor'gorloth, Rhageist) e quem não trava (Borb, K'Ariqua) |
| **Transcendent Power** | em que ponto da curva você está e quanto falta para o teto |
| **Penalidades por zona** | monstros, vida de boss, primal e timer ao longo da progressão |
| **Para onde vão os Hero Souls** | a divisão do plano atual — é aqui que a fatia de Morgulis aparece |
| **Custo por nível de ancient** | os quatro modelos em escala log, lado a lado |

O gráfico de saturação é o que mais vale olhar antes de gastar AS:
Ponyboy sobe linear nas AS (inclinação 1 no log-log), Borb, K'Ariqua e
Orphalas sobem com a raiz (inclinação 0,5) e **nunca saturam**, e
Chor'gorloth vira uma linha horizontal depois de 11.325 AS, o nível 150.

---

## Como testar no projeto

O ponto de tudo isto é que as builds sejam **medíveis**, não opináveis.

1. **Fixe a linha de base.** Importe o save, abra *Gráficos* e anote HZE,
   HS da run e AS. Cada alteração aplicada grava um snapshot — a série
   temporal é o seu experimento.
2. **Troque de build no seletor**, ou crie a sua. Todas as builds estão
   em [`app/data/builds.py`](../app/data/builds.py) — copie a entrada mais
   próxima, mude um campo e dê um nome novo. Depois de editar, rode:

   ```bash
   python tools/build_template.py && python tools/build_static.py
   ```

   As duas versões saem das mesmas fontes, então a build nova aparece
   nas duas, já no seletor e já com os passos que você escreveu em
   `steps`.
3. **Rode o otimizador, aplique, copie o save** e jogue uma transcensão
   inteira com a build.
4. **Compare a métrica certa:**

   | Fase | Métrica |
   |---|---|
   | TP < 24% | **AS ganhas por hora** |
   | TP ≥ 24% | **zonas de HZE ganhas por transcensão** |

   HZE bruto não serve como métrica na fase B: a Build B perde zonas de
   propósito.
5. **Uma transcensão não é amostra.** A chance de primal é estocástica
   (mesmo em 100% os bosses primais não são garantidos abaixo da zona 105).
   Três transcensões por configuração é o mínimo defensável.

### Checagem rápida de sanidade

Antes de confiar num plano, confira na aba Otimizador:

- o rodapé diz **"cabe no seu saldo"** (se não, o plano está estourado);
- a barra de uso das AS está em 100% (AS parada não dá bônus nenhum);
- **Transcendent Power** aparece nas notas — é ele que diz em qual fase
  você está;
- nenhum ancient marcado **removido do jogo** tem delta positivo;
- quando o plano **baixa** um outsider, isso é intencional: Ancient Souls
  voltam inteiras no respec, que é grátis no jogo. Hero Souls não voltam,
  e por isso o plano nunca baixa um ancient.

---

## Fontes

As fórmulas e tabelas vêm da wiki oficial:
[Ancients](https://clickerheroes.fandom.com/wiki/Ancients) ·
[Outsiders](https://clickerheroes.fandom.com/wiki/Outsiders) ·
[Transcension](https://clickerheroes.fandom.com/wiki/Transcension) ·
[Ancient Souls](https://clickerheroes.fandom.com/wiki/Ancient_Souls) ·
[Zones](https://clickerheroes.fandom.com/wiki/Zones) ·
[Kumawakamaru](https://clickerheroes.fandom.com/wiki/Kumawakamaru,_Ancient_of_Shadows) ·
[Bubos](https://clickerheroes.fandom.com/wiki/Bubos,_Ancient_of_Diseases) ·
[Atman](https://clickerheroes.fandom.com/wiki/Atman,_Ancient_of_Souls)

Os relatos de zona máxima alcançada por jogadores são de fórum e não são
verificáveis:
[TrueAchievements](https://www.trueachievements.com/forum/viewthread.aspx?tid=1223743) ·
[Steam](https://steamcommunity.com/app/363970/discussions/0/3601219829877427508).
