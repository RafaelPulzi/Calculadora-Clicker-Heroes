# Análise de bugs — Calculadora Clicker Heroes

Varredura completa do projeto (backend Flask, versão estática, dados do jogo
e interface), feita contra um save real de end-game
(`heroSouls = 1e100`, HZE 101.027, 1.100 AS) e conferida com a
[wiki oficial do Clicker Heroes](https://clickerheroes.fandom.com/wiki/Ancients).

Legenda: **[corrigido]** já está no código · **[anotado]** fica registrado,
sem mudança.

---

## Índice

- [Críticos](#críticos)
- [Altos](#altos)
- [Médios — dados do jogo errados](#médios--dados-do-jogo-errados)
- [Interface](#interface)
- [Baixos e dívidas](#baixos-e-dívidas)
- [Como os bugs foram confirmados](#como-os-bugs-foram-confirmados)

---

## Críticos

### 1. Custo de ancients errado para 17 dos 30 ancients **[corrigido]**

`ancient_cost()` usava `n(n+1)/2` para todo mundo, com Morgulis como única
exceção (`n`). O jogo usa **quatro** modelos diferentes:

| Modelo | Incremental | Cumulativo até `n` | Ancients |
|---|---|---|---|
| Triangular | `n` | `n(n+1)/2 − 1` | Libertas, Siyalatas, Mammon, Mimzee, Pluto, Bhaal, Fragsworth, Argaiv |
| **Exponencial** | `2^n` | `2^(n+1) − 4` | Dogcog, Fortuna, Atman, Dora, Chronos, Bubos, Vaagur, Kumawakamaru, Chawedo, Hecatoncheir, Berserker, Sniperino, Kleptos, Energon, Revolc |
| Morgulis | `1` | `n − 1` | Morgulis |
| Potência | `n^1.5` | `0,4n^2,5 + 0,5n^1,5 + 0,125n^0,5` | Juggernaut, Nogardnit |

O erro era enorme no grupo exponencial: Atman nível 30 custava `465` HS pela
conta antiga e custa `2.147.483.644` no jogo — um fator de 4,6 milhões. Como
esse número é gravado de volta em `spentHeroSouls`, o save exportado dizia ao
jogo que o jogador tinha gasto quase nada, e o jogo devolvia Hero Souls
inexistentes. Havia ainda o `−1` de todos os modelos: o nível 1 vem junto com
a invocação e custa 0.

Corrigido em `app/data/game_data.py` (`ANCIENT_COST_MODEL`) e
`app/calculators/ancient_calc.py`, com o mesmo porte em `web_src/standalone.js`.

### 2. O custo de invocação era apagado a cada edição **[corrigido]**

`spentHeroSouls` de um ancient é **custo de invocação + custo cumulativo de
nível**. A invocação custa 1, 2, 4, 8, 16, 35, 70, 125 … HS conforme a ordem
(184.161 HS no total para os 26). `_resync_ancients()` reescrevia o campo só
com o custo de nível, apagando a invocação e **criando Hero Souls do nada** a
cada edição.

Confirmado no save real: Libertas nível 1 tem `spentHeroSouls = 1`,
Siyalatas nível 1 tem `2`, Mammon nível 1 tem `4` — exatamente a tabela de
invocação, e a soma dos 26 dá 184.161, o número que a wiki publica.

Agora a tabela `ANCIENT_SUMMON_COSTS` é aplicada pela ordem de invocação
(`purchaseTime`, com desempate por ID — que é a ordem em que o jogo grava).

### 3. Recarregar a página apagava todas as edições **[corrigido]**

`dashboard.index()` chamava `generate_json(latest)` a cada `GET /`, o que
redecodificava o `.txt` mais recente de `game_saves/` por cima de
`decoded_saves/latest_save.json`. Qualquer F5 — ou a própria navegação do
app — descartava tudo o que tinha sido editado e ainda não copiado para o
jogo.

`generate_json()` agora só reescreve se o arquivo do jogo for **mais novo**
que o JSON decodificado. Regressão coberta por
`test_reloading_the_dashboard_keeps_edits`.

### 4. O plano de ancients não cabia no orçamento **[corrigido]**

O modelo usava razões sobre o *nível* do ancient principal (Siyalatas 1,00 ·
Libertas 0,93 · Argaiv 1,00 · Mammon 0,93 · Mimzee 0,93 · Nogardnit 0,90).
Como o custo triangular é ≈ `n²/2`, só Siyalatas já consome metade dos Hero
Souls; os seis juntos custavam **2,7× o total disponível**. Com o save real
(1e100 HS) o otimizador devolvia um plano de 2,702e+100 HS e o marcava como
"acima do seu saldo atual" — ou seja, nunca servia para nada.

Dois ajustes:

- **Modelo de ordem de grandeza** acima de 1e12 HS: `nível = 10^(coef ×
  log10 HS)`, com os coeficientes da tabela "Rule of thumb, optimal ratios"
  da wiki (Siyalatas/Libertas/Mammon/Mimzee/Argaiv 0,5; Juggernaut/Nogardnit
  0,4). Abaixo disso continua valendo a regra clássica `Siyalatas ≈ √HS − 1`.
- **`_fit_to_budget()`**: encolhe os ancients de custo triangular/potência
  até o plano caber, e só então Morgulis recebe a sobra.

Teste `test_ancient_plan_never_costs_more_than_the_souls_available` cobre
1e2 … 1e100 nos três estilos.

### 5. Ancients removidos do jogo entravam no plano **[corrigido]**

Solomon (ID 3) recebia nível em toda build (`SOLOMON_COEF × main^0,80`), mas
foi removido no patch 1.0e10. Khrysos (6), Thusia (7) e Iris (30) saíram no
patch 1.0. Nenhum dos quatro pode ser invocado hoje; subir o nível deles num
save só queima Hero Souls.

Agora `REMOVED_ANCIENTS` tira os quatro do plano, e eles aparecem na tabela
com a marca **removido do jogo** — o nível existente é preservado, nunca
alterado.

---

## Altos

### 6. `heroSoulsSpent` nulo virava a string `"None"` na tela **[corrigido]**

O save real traz `"heroSoulsSpent": null`. `parse_stats()` fazia
`str(data.get("heroSoulsSpent", 0))` — o `default` do `get` nunca entra
quando a chave existe com valor `None`, então saía `"None"`, e o dashboard
exibia *Gastos: None*. Mesmo problema potencial em `gold`, `heroSouls` e
`spentHeroSouls`. Resolvido com um helper `_big()` (e `big()` no JS).

### 7. A versão estática exportava um save com a contabilidade quebrada **[corrigido]**

A versão Flask refaz `spentHeroSouls` / `spentAncientSouls` e o saldo a cada
edição (`_resync_*`). A versão estática (`standalone.js`) gravava só o nível.
As duas são anunciadas como idênticas no README, mas o save exportado pela
versão web dizia ao jogo que um Phandoryss nível 400 tinha custado 0 AS.
`resyncAncients()` / `resyncOutsiders()` foram portadas para o JS.

### 8. Imagens quebradas na versão publicada **[corrigido]**

`renderHeroes()` montava `src="/static/heroes/${id}.png"` — caminho
**absoluto**. No Flask funciona (a página é servida em `/`); no GitHub Pages,
servido em `/Calculadora-Clicker-Heroes/`, nenhum sprite carregava. Todos os
caminhos passaram a ser relativos (`static/heroes/1.png`), o que funciona nos
dois casos.

### 9. Editar o total de Ancient Souls não refazia o saldo **[corrigido]**

`/edit/stats` escrevia `ancientSoulsTotal` e parava aí. O jogo mantém
`ancientSouls + Σ spentAncientSouls = ancientSoulsTotal`; sem refazer a
conta, o save importado ou presenteava ou roubava AS. Agora mexer no total
dispara `_resync_outsiders()`.

### 10. O cache devolvia o dicionário por referência **[corrigido]**

`load_current_save()` devolvia o mesmo objeto guardado em `_CACHE`. O editor
muta esse dicionário no lugar; se a edição falhasse no meio (entrada
corrompida, erro de validação), o cache em memória já estava sujo e a próxima
leitura via `/api/save` mostrava um estado que nunca foi gravado. Agora
devolve `deepcopy`.

### 11. Tetos reais de nível não eram respeitados **[corrigido]**

- **Chor'gorloth** trava no nível 150 (11.325 AS) — `OUTSIDER_MAX_LEVEL`.
- **Khrysos** é o único ancient que manteve nível máximo (10) — `ANCIENT_MAX_LEVEL`.

O `OUTSIDER_SOFT_CAP = {2: 60}` que existia é uma recomendação da
comunidade, não o limite do jogo; os dois agora convivem.

---

## Médios — dados do jogo errados

Conferidos um a um contra a tabela da wiki. **[corrigido]** em
`ANCIENT_EFFECTS`.

| ID | Ancient | Estava | É |
|---|---|---|---|
| 23 | Hecatoncheir | +2s em Powersurge | **+2s em Super Clicks** |
| 24 | Berserker | +2s em Super Clicks | **+2s em Powersurge** |
| 26 | Kleptos | +2s em Metal Detector | **+2s em Golden Clicks** |
| 27 | Energon | +2s em Golden Clicks | **+2s em Metal Detector** |
| 10 | Pluto | +15% de ouro de bosses primais | **+% de ouro de Golden Clicks** |
| 28 | Argaiv | +15% no bônus de gild | **+2% de DPS de gild por gild** |
| 7 | Thusia | Melhora Metal Detector | **+% vida dos baús durante Golden Clicks** |
| 29 | Juggernaut | +1% de DPS por nível enquanto clica | **+0,01% por combo de cliques** |

Dois pares **trocados entre si** (Hecatoncheir ↔ Berserker e Kleptos ↔
Energon) — o tipo de erro que faz o jogador subir o ancient errado.

Os nomes dos 54 heróis, dos 30 ancients e dos 9 outsiders estavam todos
corretos, assim como os IDs.

### Sprites com nome corrompido **[corrigido]**

`static/ancients/` tinha quatro arquivos fora do padrão —
`Ancient0000.png`, `Ancient00000.png`, `Ancient000000.png`,
`Ancient0000000.png` — e faltavam justamente os IDs 3, 6, 7 e 30. Comparando
cada sprite com a arte da wiki:

| Arquivo antigo | É | ID | Novo nome |
|---|---|---|---|
| `Ancient00000.png` | Solomon (pirâmide cinza com olho) | 3 | `Ancient0003.png` |
| `Ancient000000.png` | Khrysos (mão azul com esfera dourada) | 6 | `Ancient0006.png` |
| `Ancient0000000.png` | Thusia (pirâmides com gema vermelha) | 7 | `Ancient0007.png` |
| `Ancient0000.png` | Iris (crescente coberto de olhos, com asas) | 30 | `Ancient0030.png` |
| `outsiders/Outsider000.png` | slot de outsider que não existe no jogo | 4 | `Outsider0004.png` |

Agora a regra é uniforme: `Ancient{id:04d}.png` e `Outsider{id:04d}.png`,
sem exceções e sem tabela de apelidos.

---

## Interface

### 12. Nome do herói se sobrepunha ao "ID · Gilds" **[corrigido]**

`extra.css` tinha:

```css
.hero-name {
  overflow: visible;        /* ← aqui */
  display: -webkit-box;
  -webkit-line-clamp: 2;
}
```

`-webkit-line-clamp` **só corta com `overflow: hidden`**. Com `visible`, o
texto é posicionado como se tivesse duas linhas mas desenhado inteiro: em
"Orntchya Gladeye, Didensy Banana" a palavra *Banana* caía exatamente em cima
de *ID 31 · Gilds: 0*.

A correção vai além do `overflow`: `.hero-info` virou coluna flex com `gap`
próprio, `.hero-name` ganhou `max-height` de duas linhas com reticências e
`title` com o nome inteiro, os cartões têm `min-height: 74px` para a grade
ficar regular, e avatar/badge/botão receberam `flex-shrink: 0`.

### 13. `HAS_SAVE` nunca mudava depois de importar **[corrigido]**

Na versão Flask era `const`, calculado uma vez no carregamento. Depois de
importar um save, a aba Heróis sem resultado de busca ainda dizia *"Importe
um save para ver seus heróis"*. Virou `let`, atualizado em `adoptSave()`.

### 14. Validação que não validava nada **[corrigido]**

Duas das oito checagens — *"Zona é numérica"* e *"Ancient Souls é numérico"* —
testavam apenas `"chave" in data`. Um save com `"highestFinishedZonePersist":
"abc"` passava. Agora usam `_is_number()`.

### 15. Rótulo de Ancient Souls enganoso **[corrigido]**

O dashboard mostrava `ancientSoulsTotal` (total já ganho) no lugar onde se
espera o saldo livre. Agora o campo `ancientSoulsAvailable` vem no view model
e o subtítulo mostra *investidas* e *livres* separadamente.

### 16. Tabelas sem a imagem das entidades **[corrigido]**

Pedido do usuário, mas também um problema de identificação: as abas Ancients
e Outsiders eram só texto. Cada linha agora traz o sprite do jogo, e as
linhas do Otimizador também. A coluna "Nome" ganhou largura mínima para os
nomes não quebrarem no meio da palavra ("Siyalat / as").

---

## Baixos e dívidas

| # | Item | Status |
|---|---|---|
| 17 | `heroSouls = "Infinity"` fazia `math.sqrt(inf)` → `OverflowError` 500 | **[corrigido]** via `_safe_float()` |
| 18 | `GILD_TARGETS` em `game_data.py` não é usado em lugar nenhum | **[anotado]** código morto |
| 19 | `refactored_codebase.py` (38 KB na raiz) é uma cópia antiga de todo o projeto | **[anotado]** candidato a remoção |
| 20 | `app.py` e `decoder.py` são entradas legadas que só reexportam | **[anotado]** intencional |
| 21 | `_hs_text()` usa `repr(float)` → grava `1e+100`; o save do jogo usa `1e100` | **[anotado]** o jogo aceita os dois |
| 22 | O otimizador de heróis sugere "subir Amenhotep até 150" e logo abaixo "Amenhotep → nível 10" | **[anotado]** redundante, não é erro |
| 23 | K'Ariqua e Orphalas eram tratados como inúteis | **[corrigido]** — ver [BUILDS-ENDGAME.md](BUILDS-ENDGAME.md) |

---

## Como os bugs foram confirmados

- **Custos e tetos**: comparação linha a linha entre `spentHeroSouls` /
  `spentAncientSouls` do save real e as fórmulas da wiki. Os 26 ancients
  invocados batem com a tabela de invocação; os outsiders batem com
  `n(n+1)/2` (Chor'gorloth 15 → 120, Ponyboy 18 → 171, Borb 23 → 276) e com
  `n` para Phandoryss (364 → 364).
- **Sprites**: cada imagem sem nome foi comparada com o arquivo equivalente
  da wiki, lado a lado no navegador.
- **Orçamento do otimizador**: `optimize_ancients()` executado de 1e2 a 1e100
  HS, comparando `plan_cost` com o total disponível.
- **Sobreposição no cartão de herói**: medida no navegador com
  `getBoundingClientRect()` — antes o `bottom` do nome passava do `top` do
  meta; depois sobram 3 px de folga.
- **Suíte**: 48 testes passando (`pytest -q`), incluindo as regressões novas
  para persistência de edições, orçamento do plano, ancients removidos,
  Transcendent Power e perfil de end-game.
