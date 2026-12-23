# Changelog

## 1.2.0 — 2026-12-23

Builds experimentais selecionáveis e sete gráficos de análise de end-game.
Derivações em [docs/BUILDS-ENDGAME.md](docs/BUILDS-ENDGAME.md).

### Adicionado

- **Builds no otimizador.** Um seletor troca de uma vez todos os parâmetros
  dos dois otimizadores, e um painel lista os passos para construir a build
  no jogo. Oito builds: as três clássicas (Idle, Híbrido, Active) e cinco
  experimentais:

  | Build | Aposta |
  |---|---|
  | Equilíbrio Morgulis | Morgulis merece 1/4 de todos os Hero Souls |
  | Colheita de AS | runs curtas rendem mais AS por hora (TP < 24%) |
  | Supressão | tempo vale mais que DPS acima da zona 300.000 |
  | Timer longo | Orphalas paga em sessão de 8h+ sem supervisão |
  | Fronteira | só Borb e K'Ariqua têm retorno que não converge |

  Cada build experimental declara a hipótese que está testando, para poder
  ser derrubada. Fonte única em [`app/data/builds.py`](app/data/builds.py),
  lida pelas duas versões do site.

- **`main_share`, o eixo que faltava.** Novo parâmetro: a fatia das Hero
  Souls que o grupo multiplicativo pode consumir, com o resto indo para
  Morgulis. O ótimo sai de uma conta curta — um ancient triangular rende
  `∝ √B`, Morgulis rende `∝ B`, logo com `k` ancients triangulares o grupo
  deveria ficar com `0,5k/(0,5k+1)`, ou 75% para `k = 6`. As builds
  clássicas davam 3,4% a Morgulis; a build Equilíbrio dá 23,2%.

- **Sete gráficos de análise de end-game**, calculados das fórmulas do jogo
  e do save, sem depender de histórico: o preço de cada zona em Hero Souls
  e Ancient Souls até o soft cap, comparação de todas as builds no mesmo
  orçamento, saturação dos outsiders em log-log, curva de Transcendent
  Power, penalidades por zona, divisão das Hero Souls do plano atual e os
  quatro modelos de custo de ancient lado a lado.

- **`GET /api/builds`** com o catálogo e os passos de construção, e
  **`GET /api/compare`** com o mesmo orçamento resolvido por todas as
  builds. `GET /api/optimize` passa a aceitar `build=`; `playstyle=`
  continua valendo.

### Corrigido

- **Orçamento de Ancient Souls estourado.** Um outsider que a build nova
  descartava herdava o nível que já estava no save, e o plano passava do
  total disponível (1.191 AS de 1.100, medido). Agora quem a build não usa
  tem alvo 0 — as Ancient Souls voltam inteiras no respec, que é grátis no
  jogo, e o plano diz isso na nota. Hero Souls não voltam, então o plano
  continua nunca baixando um ancient.

### Mudado

- `tools/gamedata_js.py` passa a ser a fonte única das constantes em
  JavaScript, injetada nas duas páginas. Antes só a versão estática recebia
  os dados do jogo, o que obrigava a escrever a análise duas vezes.

### Medido

- No end-game, `support_share` e os pesos de suporte **quase não importam**:
  com custo `2^n`, triplicar a fatia move Bubos de 325 para 328. A diferença
  entre builds está em `oom` e `main_share`. Registrado no documento para
  evitar que alguém perca tempo ajustando esses pesos.
- O soft cap de 5.460.000 pede ~10^272.931 Hero Souls a partir de 1e100 e
  HZE 101.027, contra 596.778 Ancient Souls para o Borb no alvo. Nenhuma
  build fecha essa diferença: o expoente de DPS entra dividindo, então
  dobrá-lo só corta o expoente pela metade.

## 1.1.0 — 2026-12-23

Varredura completa de bugs (ver [docs/ANALISE-BUGS.md](docs/ANALISE-BUGS.md))
e modelo de end-game (ver [docs/BUILDS-ENDGAME.md](docs/BUILDS-ENDGAME.md)).

### Corrigido

- **Custo dos ancients.** O projeto usava `n(n+1)/2` para todos. O jogo usa
  quatro modelos: triangular `n(n+1)/2 − 1`, exponencial `2^(n+1) − 4`
  (Atman, Bubos, Dora, Kumawakamaru, Chronos, Dogcog, Fortuna, Revolc e os
  de habilidade), `n − 1` (Morgulis) e `0,4n^2,5 + 0,5n^1,5 + 0,125n^0,5`
  (Juggernaut, Nogardnit). O erro chegava a um fator de 4,6 milhões em Atman
  nível 30, e ia direto para o `spentHeroSouls` do save exportado.
- **Custo de invocação.** `spentHeroSouls` é invocação + níveis. A
  reescrita apagava a parte da invocação (1, 2, 4, 8, 16, 35 … HS, 184.161
  no total), criando Hero Souls do nada a cada edição.
- **Edições perdidas no F5.** O dashboard redecodificava o save do jogo a
  cada visita, por cima do que estava editado. Agora só regenera se o
  arquivo do jogo for mais novo.
- **Plano que não cabia no orçamento.** As proporções sobre o nível do
  ancient principal produziam um plano de 2,7× os Hero Souls disponíveis —
  inútil em qualquer save de end-game. Acima de 1e12 HS o otimizador passa
  a usar razões sobre a ordem de grandeza, e o plano é encolhido até caber.
- **Ancients removidos do jogo.** Solomon, Khrysos, Thusia e Iris saíram nos
  patches 1.0 e 1.0e10 e não entram mais no plano. Aparecem marcados, com o
  nível preservado.
- **Efeitos trocados.** Hecatoncheir ↔ Berserker (Super Clicks ↔ Powersurge)
  e Kleptos ↔ Energon (Golden Clicks ↔ Metal Detector). Também corrigidos
  Pluto, Argaiv, Thusia e Juggernaut.
- **`heroSoulsSpent` nulo** aparecia como `"None"` no dashboard.
- **Versão estática** não refazia a contabilidade das almas ao editar, então
  exportava um save inconsistente — ao contrário da versão Flask.
- **Sprites quebrados no GitHub Pages:** os caminhos eram absolutos
  (`/static/...`) e a página é servida em um subdiretório.
- **Nome do herói sobrepondo o "ID · Gilds".** `-webkit-line-clamp` com
  `overflow: visible` não corta nada: a terceira linha era desenhada por
  cima da linha de baixo.
- **Tetos de nível do jogo:** Chor'gorloth trava em 150, Khrysos em 10.
- Editar o total de Ancient Souls agora refaz o saldo livre.
- O cache de save devolvia o dicionário por referência; uma edição abortada
  contaminava o estado em memória.
- As checagens "Zona é numérica" e "Ancient Souls é numérico" testavam só a
  presença da chave.
- `HAS_SAVE` era `const` e nunca mudava depois de importar um save.
- `heroSouls = "Infinity"` derrubava o otimizador com `OverflowError`.

### Adicionado

- **Imagem de cada ancient e de cada outsider** ao lado do nome, nas tabelas
  e nas linhas do otimizador. Os quatro sprites com nome corrompido
  (`Ancient0000.png`, `Ancient00000.png`, `Ancient000000.png`,
  `Ancient0000000.png`) foram identificados comparando com a arte do jogo e
  renomeados para `Ancient0003/0006/0007/0030.png`; o padrão agora é
  `Ancient{id:04d}.png` e `Outsider{id:04d}.png`, sem exceções.
- **Modelo de end-game para outsiders** (HZE ≥ 150.000): Borb com alvo
  derivado `HZE / 5.000`, K'Ariqua e Orphalas com peso real, Rhageist com
  alvo fixo de 10 níveis.
- **Transcendent Power** (`25 − 23·e^(−0,0003·AS)`) e **AS por transcensão**
  (`5·log10(HS)`) calculados e mostrados nas notas do otimizador.
- `docs/ANALISE-BUGS.md` e `docs/BUILDS-ENDGAME.md`.
- Cobertura nova: orçamento do plano de 1e2 a 1e100 HS, persistência de
  edições, ancients removidos, Transcendent Power e perfil de end-game.
  48 testes no total.

### Alterado

- Cartões de herói com altura regular, nome em duas linhas com reticências e
  `title` com o nome inteiro.
- Dashboard separa Ancient Souls *investidas* de *livres*.

## 1.0.1 — 2026-12-23

### Corrigido
- Editar o nível de um outsider ou de um ancient agora reescreve também o
  custo gravado no save (`spentAncientSouls` / `spentHeroSouls`) e o saldo de
  almas (`ancientSouls` / `heroSouls`). Antes só o nível era gravado, e o save
  resultante ficava inconsistente: o jogo recusava a importação ou recalculava
  por cima dos níveis.
- `/edit/<kind>` e `/edit/bulk` passaram a devolver um objeto `budget` com o
  total gasto, o saldo e um sinalizador `over_budget`.

### Documentação
- README com passo a passo e capturas de tela de cada etapa, feitas sobre um
  save real do jogo.

## 1.0.0 — 2026-12-22

Primeira versão completa.

### Adicionado
- Cópia do save editado direto para a área de transferência, além de gravação
  em arquivo e download.
- Importação de save colado, com suporte ao formato atual e aos saves antigos
  da versão Flash.
- Otimizador por estilo de jogo (idle, híbrido, active) para heróis, ancients
  e outsiders, com aplicação em lote das recomendações.
- Gráficos de zona, Hero Souls, Ancient Souls e níveis de herói a partir do
  histórico, que agora grava um snapshot a cada alteração.
- Versão web estática, publicável no GitHub Pages, que roda inteira no
  navegador — nenhum save sai da máquina do usuário.
- Validação do save com verificação de ida e volta antes de exportar.
- API JSON (`/api/...`) e suíte de testes em pytest.
- Nomes e efeitos reais dos 54 heróis, 30 ancients e 9 outsiders.

### Corrigido
- IDs de ancients e outsiders estavam trocados; agora batem com o save do jogo.
- Custo dos outsiders: Phandoryss é linear (1 AS por nível) e os demais são
  triangulares — antes estava invertido.
- Níveis de herói eram gravados como texto no JSON do save.
- A pasta de save não é mais um caminho fixo da máquina do autor; usa o perfil
  do usuário e aceita a variável `CH_SAVE_FOLDER`.
- O otimizador não sugere mais rebaixar um ancient (Hero Souls gastos não voltam).
- A interface não trabalha mais com dados de demonstração: tudo vem do save real.

### Mudado
- Código reorganizado no pacote `app/` com blueprints, serviços e calculadores.
- `app.py` e `decoder.py` viraram atalhos para a nova estrutura.
- Interface em português, responsiva, com estados vazios e mensagens de erro.
