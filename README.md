# Calculadora Clicker Heroes

Editor e calculadora de save do [Clicker Heroes](https://www.clickerheroes.com/).
Lê o save exportado pelo jogo, mostra heróis, ancients e outsiders em uma
interface única, recomenda **o que subir** de acordo com o seu estilo de jogo
e devolve o save editado pronto para colar de volta no jogo.

> Projeto pessoal e não oficial, sem vínculo com a Playsaurus.

![Dashboard com o save carregado](docs/img/03-dashboard.jpg)

---

## Índice

- [Duas formas de usar](#duas-formas-de-usar)
- [Instalação](#instalação)
- [Passo a passo](#passo-a-passo)
  - [1. Exportar o save do jogo](#1-exportar-o-save-do-jogo)
  - [2. Colar o save na calculadora](#2-colar-o-save-na-calculadora)
  - [3. Ler o Dashboard](#3-ler-o-dashboard)
  - [4. Conferir heróis, ancients e outsiders](#4-conferir-heróis-ancients-e-outsiders)
  - [5. Pedir o plano ao Otimizador](#5-pedir-o-plano-ao-otimizador)
  - [6. Aplicar as recomendações](#6-aplicar-as-recomendações)
  - [7. Acompanhar nos gráficos](#7-acompanhar-nos-gráficos)
  - [8. Validar antes de exportar](#8-validar-antes-de-exportar)
  - [9. Copiar o save de volta para o jogo](#9-copiar-o-save-de-volta-para-o-jogo)
- [Referência das funcionalidades](#referência-das-funcionalidades)
- [Como o save funciona](#como-o-save-funciona)
- [Estrutura do projeto](#estrutura-do-projeto)
- [API](#api)
- [Testes](#testes)
- [Sobre as recomendações](#sobre-as-recomendações)
- [Documentos](#documentos)
- [Aviso](#aviso)

---

## Duas formas de usar

| | Versão web | Versão local (Flask) |
|---|---|---|
| Onde roda | navegador, página estática | sua máquina |
| Instalação | nenhuma | Python 3.11+ |
| Lê o save do jogo sozinho | não (você cola) | sim, lê a pasta de export |
| Histórico | `localStorage` do navegador | arquivos em `save_history/` |
| Privacidade | nada sai do seu navegador | nada sai da sua máquina |

As duas têm exatamente as mesmas telas e as mesmas contas — são geradas das
mesmas fontes em `web_src/`. As capturas deste README são da versão local.
O save usado nelas tem valores de teste (zona 90, 1e100 Hero Souls, 28
ancients invocados) para que todas as telas apareçam preenchidas.

## Instalação

### Versão web

Abra o `index.html` no navegador. Não precisa de servidor nem de instalação.

### Versão local (Flask)

```bash
git clone https://github.com/RafaelPulzi/Calculadora-Clicker-Heroes.git
cd Calculadora-Clicker-Heroes
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS
pip install -r requirements.txt
python run.py
```

A aplicação abre sozinha em <http://127.0.0.1:5000> e procura os saves em
`%USERPROFILE%\AppData\LocalLow\Playsaurus\Clicker Heroes\export`.
Para apontar para outra pasta:

```bash
set CH_SAVE_FOLDER=D:\caminho\para\export      # Windows
export CH_SAVE_FOLDER=/caminho/para/export     # Linux / macOS
```

---

## Passo a passo

Ao abrir sem nenhum save carregado, a tela começa zerada e o indicador no
canto inferior esquerdo fica em **Sem save**.

### 1. Exportar o save do jogo

Dentro do Clicker Heroes: **Options → Export Save**. O jogo copia uma string
longa para a área de transferência. Guarde uma cópia dessa string em um arquivo
de texto — é o seu backup.

### 2. Colar o save na calculadora

No menu lateral, abra **Importar / Exportar**, cole a string na caixa
*Save exportado* e clique em **Importar save**.

![Aba Importar / Exportar com a caixa de save](docs/img/02-importar.jpg)

A caixa aceita o formato atual e também os saves antigos da versão Flash.
Se a string estiver truncada ou corrompida, a importação é recusada e nada é
alterado.

### 3. Ler o Dashboard

Importado o save, o indicador vira **Save carregado** e o Dashboard preenche os
seis cartões: zona atual, ouro, Hero Souls, Ancient Souls, transcensões e
níveis de herói.

![Dashboard preenchido com os dados do save](docs/img/03-dashboard.jpg)

Abaixo, a **Edição rápida** permite trocar Hero Souls, Ancient Souls, zona e
ouro direto, inclusive em notação científica (`1e100`). Os botões
**Ouro máximo** e **Hero Souls máximo** preenchem o teto de cada campo.
Cada clique em **Aplicar alterações** grava um ponto no *Histórico recente*,
que é o que alimenta os gráficos.

### 4. Conferir heróis, ancients e outsiders

**Heróis** lista os 54 heróis com sprite, ID, nível e gilds. O campo
*Filtrar heróis* procura pelo nome, e o lápis de cada cartão edita o nível
daquele herói. Heróis ainda não contratados aparecem como **Bloqueado**.

![Lista de heróis](docs/img/04-herois.jpg)

**Ancients** lista os ancients invocados com sprite, nível, Hero Souls gastos
e o efeito de cada um, com edição por linha. O cabeçalho mostra quanto já foi
investido e quanto ainda está disponível. Ancients que você ainda não invocou
não aparecem — o jogo só grava os que existem no save.

![Aba de ancients](docs/img/12-ancients.jpg)

**Outsiders** traz os 9 outsiders com nível, AS gastas e efeito, e um campo de
edição por linha. Repare nos custos: Phandoryss no nível 364 custou 364 AS
(1 AS por nível), enquanto Ponyboy no nível 18 custou 171 AS (custo
triangular, `n(n+1)/2`). O cabeçalho mostra quanto do total já está investido.

![Aba de outsiders](docs/img/05-outsiders.jpg)

### 5. Pedir o plano ao Otimizador

É a parte principal. Escolha uma **build** no seletor do topo e o painel
responde o que subir, em três colunas.

São oito: três clássicas (**Idle**, **Híbrido**, **Active**) e cinco
experimentais (**Equilíbrio Morgulis**, **Colheita de AS**, **Supressão**,
**Timer longo**, **Fronteira**). Logo abaixo do seletor aparece um painel
com o que a build aposta, quando usar e os passos para construí-la no jogo.
As experimentais são hipóteses a medir, não consenso da comunidade — cada
uma diz explicitamente o que está apostando, para você poder derrubar a
hipótese. As definições ficam todas em
[`app/data/builds.py`](app/data/builds.py), e
[`docs/BUILDS-ENDGAME.md`](docs/BUILDS-ENDGAME.md) explica a derivação de
cada uma.

![Otimizador na build Idle, com o painel da build e as três colunas](docs/img/06-otimizador-idle.jpg)

- **Heróis** — próxima contratação, onde colocar os gilds, quais heróis estão
  perto do próximo upgrade e quando Amenhotep nível 150 libera a Ascensão.
- **Ancients** — nível atual → nível alvo → custo em HS, ancorado na regra
  clássica `Hero Souls não gastos ≈ (nível do principal + 1)²`.
  Nunca sugere rebaixar um ancient, porque HS gastos não voltam.
- **Outsiders** — distribuição das Ancient Souls dentro do orçamento real, com
  a barra de *uso das AS* e uma justificativa curta do plano.

O plano nunca estoura o orçamento: o que ele distribui é o total de Ancient
Souls (ou de Hero Souls, no caso dos ancients) que você já tem, somando o que
está no banco e o que já está investido.

Trocar de build muda o plano inteiro. No **Active**, os ancients de clique
entram no lugar dos de idle — Fragsworth, Juggernaut, Pluto e Bhaal aparecem
no topo, e a divisão das AS acompanha. Na **Fronteira**, K'Ariqua sai do zero
e Phandoryss encolhe. Nas builds experimentais o painel do topo troca o selo
**CONSENSO** por **EXPERIMENTAL** e passa a mostrar a hipótese em teste: em
**Equilíbrio Morgulis**, por exemplo, Morgulis sai de 3,35e98 para 2,32e99 no
mesmo orçamento.

Quando o plano **baixa** um outsider, é de propósito: Ancient Souls voltam
inteiras no respec, que é grátis no jogo. Hero Souls não voltam, e por isso
o plano nunca baixa um ancient.

![Build experimental Equilíbrio Morgulis, com a hipótese e os passos](docs/img/07-otimizador-build.jpg)

### 6. Aplicar as recomendações

**Aplicar recomendações** grava o plano inteiro no save de uma vez. O aviso
confirma quantos níveis foram aplicados, as colunas passam a mostrar delta
zero (nada mais pendente) e o save fica marcado como alterado.

Junto com os níveis, a aplicação **reescreve o saldo de almas**: o custo de
cada outsider (`spentAncientSouls`) e de cada ancient (`spentHeroSouls`) é
recalculado pelo nível novo, e o que sobra volta para `ancientSouls` /
`heroSouls`. O jogo guarda esse custo em dois lugares e confere a soma na
importação — gravar só o nível produz um save que o jogo recusa ou recalcula
por cima. No Dashboard dá para ver o efeito: o cartão de Ancient Souls passa a
mostrar *Investidos* igual ao total quando o plano usa 100% do orçamento.

![Recomendações aplicadas, deltas zerados](docs/img/08-otimizador-aplicado.jpg)

**Recalcular** refaz o plano sem alterar nada — útil depois de editar algum
valor na mão.

### 7. Acompanhar nos gráficos

**Gráficos** tem duas seções.

**Evolução** desenha zona, Hero Souls (escala logarítmica), Ancient Souls e
níveis de herói ao longo dos snapshots. Cada alteração aplicada grava um
snapshot, então o gráfico vai ganhando pontos conforme você usa.

**Análise de end-game** sai das fórmulas do jogo e do seu save, sem depender
de histórico — aparece já na primeira visita:

| Gráfico | O que responde |
|---|---|
| O preço de cada zona | quantas HS e AS cada zona custa, até o soft cap de 5.460.000 |
| O mesmo orçamento, build a build | o que cada build faz de diferente com o seu saldo de hoje |
| Saturação dos outsiders | quem trava (Chor'gorloth, Rhageist) e quem nunca trava (Borb, K'Ariqua) |
| Transcendent Power | onde você está na curva e quanto falta para o teto de 25% |
| Penalidades por zona | monstros, vida de boss, chance de primal e timer ao longo da progressão |
| Para onde vão os Hero Souls | a divisão do plano atual, em % do total |
| Custo por nível de ancient | os quatro modelos de custo em escala logarítmica |

![Evolução por snapshot e o preço de cada zona](docs/img/09-graficos.jpg)

![Os demais gráficos de análise de end-game](docs/img/13-graficos-endgame.jpg)

### 8. Validar antes de exportar

O botão **Validar**, no topo de qualquer tela, roda oito checagens de
estrutura no save: presença das coleções de heróis, ancients e outsiders,
zona e Ancient Souls numéricos, campo de ouro, transcensões não negativas e,
por último, **Estrutura sem erros**, que concentra as verificações mais finas
(tipos errados, zona negativa, herói com nível negativo).

![Validação com as oito checagens aprovadas](docs/img/11-validacao.jpg)

### 9. Copiar o save de volta para o jogo

**Copiar save** abre o save já codificado e informa o tamanho da string.

![Modal do save codificado](docs/img/10-copiar-save.jpg)

Clique em **Copiar**, volte ao jogo e use **Options → Import Save**. O jogo
lê da área de transferência, então não copie mais nada entre uma coisa e
outra — se o clipboard mudar, ele responde "Invalid save data".

A aba Importar / Exportar ainda oferece **Gravar em exported_saves/** e
**Baixar .txt** se preferir guardar em disco.

> **Faça backup do save original antes de importar qualquer coisa no jogo.**

---

## Referência das funcionalidades

| Tela | Para quê |
|---|---|
| Dashboard | resumo do save e edição rápida dos valores principais |
| Heróis | 54 heróis com nível, gilds, filtro por nome e edição por cartão |
| Ancients | ancients invocados, HS gastos, efeito e edição de nível |
| Outsiders | 9 outsiders, AS gastas, efeito e edição de nível |
| Otimizador | plano de upgrade por build, com o painel da build e aplicação em lote |
| Gráficos | evolução por snapshot e sete gráficos de análise de end-game |
| Importar / Exportar | entrada do save, validação, clipboard, arquivo e download |

Botões fixos no topo: **Validar**, **Copiar save** e **Exportar**.

## Como o save funciona

```
[prefixo de 32 caracteres] + base64( raw deflate( JSON em UTF-8 ) )
```

O prefixo é a string mágica do Unity `7e8bb5a89f2842ac4af01b3b7e228592`.
Saves antigos da versão Flash (com o separador `Fe12NAfA3R6z4k0z`) também são
aceitos na importação.

## Estrutura do projeto

```
.
├── app/
│   ├── calculators/     # otimizadores de heróis, ancients e outsiders
│   ├── data/            # nomes, efeitos e custos do jogo
│   ├── routes/          # dashboard, editor, export, api
│   ├── services/        # codec, gerência de saves, validação
│   └── utils/           # números gigantes e formatação
├── web_src/             # fontes da interface (CSS, HTML, JS)
├── tools/               # geradores das duas páginas
├── templates/index.html # gerado — versão Flask
├── index.html           # gerado — versão web
├── static/              # sprites de heróis, ancients e outsiders
├── docs/
│   ├── ANALISE-BUGS.md   # levantamento de bugs e correções
│   ├── BUILDS-ENDGAME.md # builds de end-game e protocolo de teste
│   └── img/              # capturas usadas neste README
├── tests/               # suíte em pytest
├── config.py
└── run.py
```

As duas interfaces saem das mesmas fontes em `web_src/`. Depois de mexer em
qualquer arquivo lá, regenere as páginas:

```bash
python tools/build_template.py   # templates/index.html
python tools/build_static.py     # index.html
```

Os dados do jogo e os pesos dos otimizadores vivem só no lado Python
(`app/data/`, `app/calculators/`) — `tools/build_static.py` os traduz para
JavaScript, então não existe risco de as duas versões divergirem.

## API

| Rota | Método | O que faz |
|---|---|---|
| `/api/save` | GET | save atual já normalizado |
| `/api/history` | GET | pontos do histórico |
| `/api/validate` | GET | checagens de estrutura |
| `/api/builds` | GET | catálogo de builds, com os passos de construção |
| `/api/optimize?build=fronteira` | GET | plano completo (`playstyle=` ainda funciona) |
| `/api/optimize/{heroes,ancients,outsiders}` | GET | plano por seção |
| `/api/compare` | GET | o mesmo orçamento resolvido por todas as builds |
| `/edit/stats` | POST | zona, ouro, HS, AS, rubis |
| `/edit/{hero,ancient,outsider}` | POST | nível de uma entidade |
| `/edit/bulk` | POST | várias mudanças de uma vez |
| `/export/clipboard` | GET | save codificado em JSON |
| `/export/save` | POST | grava em `exported_saves/` |
| `/export/download` | GET | baixa o `.txt` |
| `/export/import` | POST | importa um save colado |

## Testes

```bash
pip install pytest
pytest
```

## Sobre as recomendações

**Os custos são os do jogo, conferidos um a um.** Ancients usam quatro
modelos diferentes, e não um só: triangular `n(n+1)/2 − 1` (Siyalatas,
Libertas, Mammon, Mimzee, Pluto, Bhaal, Fragsworth, Argaiv), exponencial
`2^(n+1) − 4` (Atman, Bubos, Dora, Kumawakamaru e os de habilidade),
`n − 1` (Morgulis) e `0,4n^2,5 + 0,5n^1,5 + 0,125n^0,5` (Juggernaut,
Nogardnit). O `spentHeroSouls` gravado no save inclui ainda o custo de
invocação (1, 2, 4, 8, 16, 35 … HS; 184.161 no total).

**As proporções são heurísticas**, e ajustáveis em `app/calculators/`. O
otimizador escolhe o modelo sozinho:

| Situação | Modelo |
|---|---|
| até 1e12 Hero Souls | clássico — `Siyalatas ≈ √HS − 1`, os outros como fração do nível dele |
| acima de 1e12 | ordem de grandeza — `nível = 10^(coef × log10 HS)` |
| HZE abaixo de 150.000 | perfil de outsiders clássico |
| HZE acima de 150.000 | perfil de end-game — Borb no alvo `HZE/5.000`, K'Ariqua e Orphalas entram |

Em qualquer caso o plano **cabe no orçamento**: se os níveis ideais custarem
mais Hero Souls do que você tem, tudo é reduzido proporcionalmente antes de
Morgulis receber a sobra.

Solomon, Khrysos, Thusia e Iris foram removidos do jogo e nunca entram no
plano — aparecem marcados na tabela, com o nível preservado.

Para a derivação completa, as builds de end-game e o protocolo de teste, veja
**[docs/BUILDS-ENDGAME.md](docs/BUILDS-ENDGAME.md)**. Para o levantamento de
bugs e o que foi corrigido, **[docs/ANALISE-BUGS.md](docs/ANALISE-BUGS.md)**.

## Documentos

| Arquivo | O que tem |
|---|---|
| [docs/BUILDS-ENDGAME.md](docs/BUILDS-ENDGAME.md) | onde fica o teto real do jogo, as cinco equações que governam o end-game, três builds para atacá-lo e como medir se funcionaram |
| [docs/ANALISE-BUGS.md](docs/ANALISE-BUGS.md) | varredura completa do projeto: 23 problemas encontrados, como foram confirmados e o que mudou |
| [CHANGELOG.md](CHANGELOG.md) | histórico de versões |

## Aviso

Editar o save tira a graça do jogo se você exagerar, e um save mal colado pode
sobrescrever o seu progresso. **Faça backup antes de importar qualquer coisa
no jogo.** Use por sua conta e risco.

## Licença

MIT — veja [LICENSE](LICENSE).
