# Calculadora Clicker Heroes

Editor e calculadora de save do [Clicker Heroes](https://www.clickerheroes.com/).
Lê o save exportado pelo jogo, mostra heróis, ancients e outsiders em uma
interface única, recomenda **o que subir** de acordo com o seu estilo de jogo
e devolve o save editado pronto para colar de volta no jogo.

> Projeto pessoal e não oficial, sem vínculo com a Playsaurus.

## Duas formas de usar

| | Versão web | Versão local (Flask) |
|---|---|---|
| Onde roda | navegador, via GitHub Pages | sua máquina |
| Instalação | nenhuma | Python 3.11+ |
| Lê o save do jogo sozinho | não (você cola) | sim, lê a pasta de export |
| Histórico | `localStorage` do navegador | arquivos em `save_history/` |
| Privacidade | nada sai do seu navegador | nada sai da sua máquina |

### Versão web

Acesse a página publicada, vá em **Importar / Exportar**, cole o save
(`Options → Export Save` dentro do jogo) e pronto.

### Versão local

```bash
git clone https://github.com/RafaelPulzi/Calculadora-Clicker-Heroes.git
cd Calculadora-Clicker-Heroes
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS
pip install -r requirements.txt
python run.py
```

A aplicação abre em <http://127.0.0.1:5000> e procura os saves em
`%USERPROFILE%\AppData\LocalLow\Playsaurus\Clicker Heroes\export`.
Para apontar para outra pasta:

```bash
set CH_SAVE_FOLDER=D:\caminho\para\export      # Windows
export CH_SAVE_FOLDER=/caminho/para/export     # Linux / macOS
```

## O que ela faz

**Dashboard** — zona, ouro, Hero Souls, Ancient Souls, transcensões, níveis de
herói e gilds, com edição rápida dos valores principais (aceita notação
científica: `1e100`).

**Heróis / Ancients / Outsiders** — listas completas com nomes reais e edição
de nível direto na linha.

**Otimizador** — a parte principal. Escolha *idle*, *híbrido* ou *active* e ele
responde o que subir:

- **Heróis**: em quem colocar os gilds, quem contratar em seguida, quais heróis
  estão perto do próximo upgrade e quando Amenhotep libera a Ascensão.
- **Ancients**: níveis-alvo ancorados na regra clássica
  `Hero Souls não gastos ≈ (nível do principal + 1)²`, com o custo em HS de
  cada ajuste. Nunca sugere rebaixar um ancient — HS gastos não voltam.
- **Outsiders**: distribuição das Ancient Souls respeitando o orçamento real,
  com os custos corretos do jogo (Phandoryss custa 1 AS por nível; os demais,
  `nível + 1`).

**Gráficos** — evolução de zona, Hero Souls, Ancient Souls e níveis de herói ao
longo dos snapshots gravados a cada alteração.

**Importar / Exportar** — cola o save do jogo, valida a estrutura, e devolve o
save codificado por clipboard, arquivo ou download. Antes de exportar, a
aplicação faz uma verificação de ida e volta (`codifica → decodifica`) e
recusa a exportação se o resultado não bater.

## Como o save funciona

```
[prefixo de 32 caracteres] + base64( raw deflate( JSON em UTF-8 ) )
```

O prefixo é a string mágica do Unity `7e8bb5a89f2842ac4af01b3b7e228592`.
Saves antigos da versão Flash (com o separador `Fe12NAfA3R6z4k0z`) também são
aceitos na importação.

## Estrutura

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
├── index.html           # gerado — versão web (GitHub Pages)
├── static/              # sprites de heróis, ancients e outsiders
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
| `/api/optimize?playstyle=idle` | GET | plano completo |
| `/api/optimize/{heroes,ancients,outsiders}` | GET | plano por seção |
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

Os otimizadores usam fórmulas e proporções consolidadas pela comunidade, não
um ótimo matemático provado. Os custos de ancients e outsiders são os do jogo;
as proporções entre ancients e a divisão das Ancient Souls são heurísticas —
um bom ponto de partida, e todas ajustáveis em `app/calculators/`.

Os IDs de ancients e outsiders foram conferidos contra os sprites em `static/`
e contra projetos de referência da comunidade. Se algum nome aparecer trocado
no seu save, o ajuste é uma linha em `app/data/game_data.py`.

## Aviso

Editar o save tira a graça do jogo se você exagerar, e um save mal colado pode
sobrescrever o seu progresso. **Faça backup antes de importar qualquer coisa
no jogo.** Use por sua conta e risco.

## Licença

MIT — veja [LICENSE](LICENSE).
