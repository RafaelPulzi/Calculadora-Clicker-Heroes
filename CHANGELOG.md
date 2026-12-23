# Changelog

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
