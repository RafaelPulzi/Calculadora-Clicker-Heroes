// ─────────────────────────────────────────────────────────────
//  Versão estática (GitHub Pages) — tudo roda no navegador.
//  Decodificação/codificação do save com pako (raw deflate).
// ─────────────────────────────────────────────────────────────

const MAGIC_PREFIX = '7e8bb5a89f2842ac4af01b3b7e228592';
const LEGACY_SEPARATOR = 'Fe12NAfA3R6z4k0z';

let RAW_SAVE   = null;   // JSON completo do save
let SAVE_DATA  = emptyView();
let SAVE_HISTORY = loadHistory();

function emptyView() {
  return {
    zone: 0, highestZone: 0, pretransHZ: 0, heroSouls: '0', heroSoulsSpent: '0',
    ancientSouls: 0, gold: '0', transcensions: 0, ascensions: 0, rubies: 0,
    totalHeroLevels: 0, ownedHeroes: 0, gilds: 0,
    heroes: [], ancients: [], outsiders: [],
  };
}

// ─────────────────────────────────────────────────────────────
//  Codec
// ─────────────────────────────────────────────────────────────

function decodeSave(encoded) {
  const text = (encoded || '').trim().replace(/[\r\n\s]/g, '');
  if (!text) throw new Error('Save vazio.');

  if (text.includes(LEGACY_SEPARATOR)) {
    const body = text.split(LEGACY_SEPARATOR)[0];
    const sanitized = body.split('').filter((_, i) => i % 2 === 0).join('');
    return JSON.parse(decodeURIComponent(escape(atob(pad(sanitized)))));
  }

  const payload = text.startsWith(MAGIC_PREFIX) ? text.slice(MAGIC_PREFIX.length) : text;

  let bytes;
  try {
    const bin = atob(pad(payload));
    bytes = Uint8Array.from(bin, c => c.charCodeAt(0));
  } catch (e) {
    throw new Error('Base64 inválido — confira se o save foi copiado inteiro.');
  }

  let inflated;
  try {
    inflated = pako.inflateRaw(bytes);
  } catch (e) {
    try { inflated = pako.inflate(bytes); }
    catch (e2) { throw new Error('Falha na descompressão — o save parece corrompido.'); }
  }

  // Decodifica os bytes aqui em vez de usar a opção `to: 'string'` do pako,
  // que não existe em todas as versões da biblioteca.
  const json = typeof inflated === 'string'
    ? inflated
    : new TextDecoder('utf-8').decode(inflated);

  return JSON.parse(json);
}

function encodeSave(data) {
  const json = JSON.stringify(data);
  const deflated = pako.deflateRaw(new TextEncoder().encode(json), { level: 9 });
  let bin = '';
  const chunk = 0x8000;
  for (let i = 0; i < deflated.length; i += chunk) {
    bin += String.fromCharCode.apply(null, deflated.subarray(i, i + chunk));
  }
  return MAGIC_PREFIX + btoa(bin);
}

function pad(s) { return s + '='.repeat((4 - (s.length % 4)) % 4); }

// ─────────────────────────────────────────────────────────────
//  Parsing
// ─────────────────────────────────────────────────────────────

function num(v, d) { const f = parseFloat(v); return isFinite(f) ? Math.trunc(f) : (d || 0); }

function buildView(data) {
  const heroesRaw    = (data.heroCollection || {}).heroes || {};
  const ancientsRaw  = (data.ancients || {}).ancients || {};
  const outsidersRaw = (data.outsiders || {}).outsiders || {};

  const heroes = Object.entries(heroesRaw).map(([hid, h]) => {
    const id = num((h || {}).id ?? hid);
    return {
      id,
      name: HERO_NAMES[id] || ('Hero #' + id),
      level: num((h || {}).level),
      epicLevel: num((h || {}).epicLevel),
    };
  }).sort((a, b) => a.id - b.id);

  const ancients = Object.entries(ancientsRaw).map(([aid, a]) => {
    const id = num((a || {}).id ?? aid);
    return {
      id,
      name: ANCIENT_NAMES[id] || ('Ancient #' + id),
      effect: ANCIENT_EFFECTS[id] || '',
      level: num((a || {}).level),
      spentHeroSouls: String((a || {}).spentHeroSouls ?? 0),
    };
  }).sort((a, b) => b.level - a.level);

  const seen = new Set();
  const outsiders = Object.entries(outsidersRaw).map(([oid, o]) => {
    const id = num((o || {}).id ?? oid);
    if (!OUTSIDER_NAMES[id]) return null;
    seen.add(id);
    return {
      id,
      name: OUTSIDER_NAMES[id],
      effect: OUTSIDER_EFFECTS[id] || '',
      level: num((o || {}).level),
      spentAS: num((o || {}).spentAncientSouls),
    };
  }).filter(Boolean);

  Object.keys(OUTSIDER_NAMES).map(Number).forEach(id => {
    if (!seen.has(id)) {
      outsiders.push({ id, name: OUTSIDER_NAMES[id], effect: OUTSIDER_EFFECTS[id] || '', level: 0, spentAS: 0 });
    }
  });
  outsiders.sort((a, b) => a.id - b.id);

  return {
    zone: num(data.highestFinishedZonePersist),
    highestZone: num(data.transcendentHighestFinishedZone),
    pretransHZ: num(data.pretranscendentHighestFinishedZone),
    heroSouls: String(data.heroSouls ?? 0),
    heroSoulsSpent: String(data.heroSoulsSpent ?? 0),
    ancientSouls: num(data.ancientSoulsTotal),
    gold: String(data.gold ?? 0),
    transcensions: num(data.numberOfTranscensions),
    ascensions: num(data.numAscensionsThisTranscension),
    rubies: num(data.rubies),
    totalHeroLevels: heroes.reduce((s, h) => s + h.level, 0),
    ownedHeroes: heroes.filter(h => h.level > 0).length,
    gilds: heroes.reduce((s, h) => s + h.epicLevel, 0),
    heroes, ancients, outsiders,
  };
}

// ─────────────────────────────────────────────────────────────
//  Otimizadores (porte do backend)
// ─────────────────────────────────────────────────────────────

function outsiderCost(id, level) {
  if (level <= 0) return 0;
  if (OUTSIDER_LINEAR_COST.includes(Number(id))) return Math.trunc(level);
  return Math.trunc(level) * (Math.trunc(level) + 1) / 2;
}

function affordableLevel(id, budget) {
  if (budget <= 0) return 0;
  let lo = 0, hi = 10000000;
  while (lo < hi) {
    const mid = Math.floor((lo + hi + 1) / 2);
    if (outsiderCost(id, mid) <= budget) lo = mid; else hi = mid - 1;
  }
  const cap = OUTSIDER_SOFT_CAP[id];
  return cap ? Math.min(lo, cap) : lo;
}

function optimizeOutsiders(totalAS, current, hze, playstyle) {
  totalAS = Math.max(0, Math.trunc(totalAS || 0));
  const useBorb = (hze || 0) >= BORB_MIN_HZE;

  const plan = { 2: affordableLevel(2, totalAS * 0.12) };
  Object.entries(OUT_BASELINE).forEach(([id, lvl]) => { plan[id] = lvl; });

  let spent = Object.entries(plan).reduce((s, [id, l]) => s + outsiderCost(id, l), 0);
  const remaining = Math.max(0, totalAS - spent);

  const weights = Object.assign({}, OUT_RATIOS[playstyle] || OUT_RATIOS.idle);
  if (!useBorb) {
    const w = weights[6] || 0;
    delete weights[6];
    weights[3] = (weights[3] || 0) + w * 0.6;
    weights[5] = (weights[5] || 0) + w * 0.4;
    plan[6] = 0;
  }

  const totalWeight = Object.values(weights).reduce((a, b) => a + b, 0) || 1;
  Object.entries(weights).forEach(([id, w]) => {
    plan[id] = affordableLevel(id, remaining * (w / totalWeight));
  });

  const planned = Object.entries(plan).reduce((s, [id, l]) => s + outsiderCost(id, l), 0);
  const leftover = totalAS - planned;
  if (leftover > 0) plan[3] = affordableLevel(3, outsiderCost(3, plan[3] || 0) + leftover);

  const recommendations = Object.keys(OUTSIDER_NAMES).map(Number).sort((a, b) => a - b).map(id => {
    const cur = (current.find(o => o.id === id) || {}).level || 0;
    const rec = Math.trunc(plan[id] ?? cur);
    return {
      id, name: OUTSIDER_NAMES[id], effect: OUTSIDER_EFFECTS[id] || '',
      current: cur, recommended: rec, delta: rec - cur, cost: outsiderCost(id, rec),
    };
  });

  const totalSpent = recommendations.reduce((s, r) => s + r.cost, 0);
  const notes = [
    useBorb
      ? 'Borb recebe parte grande das AS — reduzir monstros por zona é o maior ganho no late game.'
      : `Borb fica em 0: ele só compensa acima da zona ${BORB_MIN_HZE.toLocaleString('pt-BR')}.`,
    'Xyliqil, K\'Ariqua e Orphalas rendem pouco e ficam fora do plano.',
  ];

  return {
    recommendations, total_as: totalAS, total_as_spent: totalSpent,
    as_remaining: totalAS - totalSpent, playstyle, use_borb: useBorb, notes,
  };
}

function ancientCost(id, level) {
  level = Math.trunc(level);
  if (level <= 0) return 0;
  if (ANCIENT_LINEAR_COST.includes(Number(id))) return level;
  return level * (level + 1) / 2;
}

function optimizeAncients(heroSouls, current, playstyle, spentHS) {
  const unspent = Math.max(0, parseFloat(heroSouls) || 0);
  const totalHS = unspent + Math.max(0, spentHS || 0);
  const main = totalHS > 1 ? Math.max(0, Math.floor(Math.sqrt(totalHS)) - 1) : 0;

  const plan = {};
  Object.entries(ANC_RATIOS[playstyle] || ANC_RATIOS.idle).forEach(([id, ratio]) => {
    plan[id] = Math.max(0, Math.trunc(main * ratio));
  });

  if (main > 1) {
    const lnMain = Math.log(main);
    Object.entries(ANC_LOG).forEach(([id, coef]) => {
      plan[id] = Math.max(0, Math.trunc(coef * lnMain));
    });
    plan[3] = Math.max(0, Math.trunc(SOLOMON_COEF * Math.pow(main, SOLOMON_EXP)));
  }

  const planned = Object.entries(plan).reduce((s, [id, l]) => s + ancientCost(id, l), 0);
  plan[16] = Math.max(0, Math.trunc(totalHS - planned));

  const ids = new Set(Object.keys(plan).map(Number));
  current.forEach(a => ids.add(a.id));

  let totalNeeded = 0;
  const recommendations = [...ids].filter(id => plan[id] !== undefined || !SKILL_ANCIENTS.includes(id)).map(id => {
    const cur = (current.find(a => a.id === id) || {}).level || 0;
    const inPlan = plan[id] !== undefined;
    // Hero Souls gastos não voltam: nunca sugerir rebaixar um ancient.
    const rec = inPlan ? Math.max(cur, Math.trunc(plan[id])) : cur;
    const cost = Math.max(0, ancientCost(id, rec) - ancientCost(id, cur));
    totalNeeded += cost;
    return {
      id, name: ANCIENT_NAMES[id] || ('Ancient #' + id), effect: ANCIENT_EFFECTS[id] || '',
      current: cur, recommended: rec, delta: rec - cur,
      hs_cost: cost, affordable: cost <= unspent, in_plan: inPlan,
    };
  }).sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta));

  return {
    recommendations,
    main_level: main,
    main_name: playstyle === 'active' ? 'Fragsworth' : 'Siyalatas',
    hs_available: unspent, hs_total: totalHS,
    total_hs_needed: totalNeeded, affordable: totalNeeded <= unspent, playstyle,
    notes: [
      'Base do cálculo: Hero Souls não gastos ≈ (nível do principal + 1)².',
      'Ancients de habilidade (Vaagur, Chawedo, Berserker…) ficam a seu critério.',
    ],
  };
}

function nextMilestone(level) {
  return MILESTONES.find(m => level < m) ?? null;
}

function optimizeHeroes(heroes) {
  const owned = heroes.filter(h => h.level > 0);
  const highest = owned.reduce((m, h) => Math.max(m, h.id), 0);
  const gildsTotal = heroes.reduce((s, h) => s + h.epicLevel, 0);
  const onTarget = (heroes.find(h => h.id === highest) || {}).epicLevel || 0;
  const misplaced = gildsTotal - onTarget;
  const nextHire = Object.keys(HERO_NAMES).map(Number).sort((a, b) => a - b).find(id => id > highest) ?? null;

  const quickWins = owned.slice().sort((a, b) => b.id - a.id).slice(0, 12)
    .map(h => ({ h, m: nextMilestone(h.level) }))
    .filter(x => x.m && x.m - x.h.level <= 25)
    .map(x => ({ name: x.h.name, missing: x.m - x.h.level, target: x.m }))
    .sort((a, b) => a.missing - b.missing);

  const actions = [];
  if (highest) {
    actions.push({
      kind: 'gild',
      title: `Mover os gilds para ${HERO_NAMES[highest]}`,
      detail: misplaced > 0
        ? `${misplaced} de ${gildsTotal} gilds estão em outros heróis. Segure Q e clique no herói para mover todos.`
        : `Todos os ${gildsTotal} gilds já estão no herói certo.`,
      done: misplaced === 0 && gildsTotal > 0,
    });
  }

  const amen = heroes.find(h => h.id === ASCENSION_HERO_ID);
  if (amen && amen.level < ASCENSION_HERO_LEVEL) {
    actions.push({
      kind: 'skill',
      title: `Subir ${HERO_NAMES[ASCENSION_HERO_ID]} até o nível ${ASCENSION_HERO_LEVEL}`,
      detail: `Nível atual: ${amen.level}. É o que libera a habilidade de Ascensão.`,
      done: false,
    });
  }

  if (nextHire) {
    actions.push({
      kind: 'hire',
      title: `Contratar ${HERO_NAMES[nextHire]}`,
      detail: 'Cada herói novo entrega mais DPS que subir muito o anterior.',
      done: false,
    });
  }

  quickWins.slice(0, 4).forEach(w => actions.push({
    kind: 'level',
    title: `${w.name} → nível ${w.target}`,
    detail: `Faltam ${w.missing} níveis para o próximo upgrade.`,
    done: false,
  }));

  return {
    actions, owned_count: owned.length, gilds_total: gildsTotal,
    gild_target: highest, gild_target_name: highest ? HERO_NAMES[highest] : null,
    gilds_misplaced: misplaced, next_hire: nextHire,
  };
}

// ─────────────────────────────────────────────────────────────
//  Histórico (localStorage)
// ─────────────────────────────────────────────────────────────

const HISTORY_KEY = 'ch-calc-history-v1';

function loadHistory() {
  try { return JSON.parse(localStorage.getItem(HISTORY_KEY)) || []; }
  catch (e) { return []; }
}

function pushHistory() {
  if (!RAW_SAVE) return;
  const d = SAVE_DATA;
  SAVE_HISTORY.push({
    ts: new Date().toISOString().replace('T', ' ').slice(0, 19),
    zone: d.zone, highestZone: d.highestZone,
    heroSouls: d.heroSouls, ancientSouls: d.ancientSouls,
    transcensions: d.transcensions, totalHeroLevels: d.totalHeroLevels,
  });
  SAVE_HISTORY = SAVE_HISTORY.slice(-200);
  try { localStorage.setItem(HISTORY_KEY, JSON.stringify(SAVE_HISTORY)); } catch (e) { /* cota cheia */ }
  renderHistory();
  if (chartsLoaded) loadCharts();
}

function clearHistory() {
  SAVE_HISTORY = [];
  try { localStorage.removeItem(HISTORY_KEY); } catch (e) { /* nada a fazer */ }
  renderHistory();
  if (chartsLoaded) loadCharts();
  toast('Histórico apagado.', 'info');
}

// ─────────────────────────────────────────────────────────────
//  Mutações locais
// ─────────────────────────────────────────────────────────────

function requireSave() {
  if (!RAW_SAVE) { toast('Importe um save primeiro.', 'error'); return false; }
  return true;
}

function setEntityLevel(kind, id, level) {
  const map = { hero: ['heroCollection', 'heroes'], ancient: ['ancients', 'ancients'], outsider: ['outsiders', 'outsiders'] }[kind];
  const container = RAW_SAVE[map[0]] = RAW_SAVE[map[0]] || {};
  const collection = container[map[1]] = container[map[1]] || {};
  const key = String(id);
  collection[key] = collection[key] || { id: Number(id), level: 0 };
  collection[key].level = level;
  collection[key].id = collection[key].id ?? Number(id);
}

function applyEntity(kind, id) {
  if (!requireSave()) return;
  const input = document.getElementById(`${kind}-${id}`);
  const level = parseInt(input?.value, 10);
  if (isNaN(level) || level < 0) { toast('Nível inválido.', 'error'); return; }

  setEntityLevel(kind, id, level);
  SAVE_DATA = buildView(RAW_SAVE);
  renderAll();
  pushHistory();
  toast('Nível atualizado para ' + fmt(level) + '.', 'success');
}

function applyQuickEdit() {
  if (!requireSave()) return;
  const read = id => document.getElementById(id).value.trim();
  const hs = read('qe-hs'), as_ = read('qe-as'), zone = read('qe-zone'), gold = read('qe-gold');

  if (hs)   RAW_SAVE.heroSouls = String(hs);
  if (as_)  RAW_SAVE.ancientSoulsTotal = parseFloat(as_) || 0;
  if (zone) RAW_SAVE.highestFinishedZonePersist = parseInt(zone, 10) || 0;
  if (gold) RAW_SAVE.gold = String(gold);

  SAVE_DATA = buildView(RAW_SAVE);
  renderAll();
  pushHistory();
  toast('Alterações aplicadas. Agora é só copiar o save.', 'success');
}

function applyOptimizer() {
  if (!lastPlan || !requireSave()) return;
  let applied = 0;

  lastPlan.ancients.recommendations.filter(r => r.in_plan && r.delta !== 0)
    .forEach(r => { setEntityLevel('ancient', r.id, r.recommended); applied++; });
  lastPlan.outsiders.recommendations.filter(r => r.delta !== 0)
    .forEach(r => { setEntityLevel('outsider', r.id, r.recommended); applied++; });

  if (!applied) { toast('Nada para aplicar.', 'info'); return; }

  SAVE_DATA = buildView(RAW_SAVE);
  renderAll();
  pushHistory();
  runOptimizer();
  toast(`${applied} níveis aplicados. Não esqueça de copiar o save.`, 'success');
}

// ─────────────────────────────────────────────────────────────
//  Otimizador / validação / clipboard
// ─────────────────────────────────────────────────────────────

let lastPlan = null;
let currentPlaystyle = 'idle';

function setPlaystyle(ps, btn) {
  currentPlaystyle = ps;
  document.querySelectorAll('.playstyle-tab').forEach(t => t.classList.remove('active'));
  btn.classList.add('active');
  runOptimizer();
}

function runOptimizer() {
  const el = document.getElementById('optimizer-results');
  if (!RAW_SAVE) {
    el.innerHTML = '<div class="empty-state">Importe um save para ver as recomendações.</div>';
    document.getElementById('optimizer-actions').style.display = 'none';
    return;
  }

  const spentHS = SAVE_DATA.ancients.reduce((s, a) => s + (parseFloat(a.spentHeroSouls) || 0), 0);
  lastPlan = {
    playstyle: currentPlaystyle,
    outsiders: optimizeOutsiders(SAVE_DATA.ancientSouls, SAVE_DATA.outsiders, SAVE_DATA.highestZone, currentPlaystyle),
    ancients: optimizeAncients(SAVE_DATA.heroSouls, SAVE_DATA.ancients, currentPlaystyle, spentHS),
    heroes: optimizeHeroes(SAVE_DATA.heroes),
  };

  el.innerHTML = renderPlan(lastPlan);
  document.getElementById('optimizer-actions').style.display = 'flex';
}

function validateSave() {
  const el = document.getElementById('validation-list');
  if (!RAW_SAVE) {
    el.innerHTML = '<div class="empty-state">Importe um save primeiro.</div>';
    toast('Importe um save primeiro.', 'error');
    return;
  }

  const d = RAW_SAVE;
  const checks = [
    { label: 'Coleção de heróis presente', ok: SAVE_DATA.heroes.length > 0 },
    { label: 'Dados de ancients presentes', ok: Boolean((d.ancients || {}).ancients) },
    { label: 'Dados de outsiders presentes', ok: Boolean((d.outsiders || {}).outsiders) },
    { label: 'Zona é numérica', ok: isFinite(parseFloat(d.highestFinishedZonePersist)) },
    { label: 'Ancient Souls é numérico', ok: isFinite(parseFloat(d.ancientSoulsTotal)) },
    { label: 'Campo de ouro presente', ok: d.gold !== undefined && d.gold !== '' },
    { label: 'Transcensões válidas', ok: (parseFloat(d.numberOfTranscensions) || 0) >= 0, warn: true },
    { label: 'Codificação de ida e volta', ok: roundTripOk() },
  ];

  el.innerHTML = checks.map(c => `
    <div class="validation-item">
      <div class="v-icon ${c.ok ? 'v-ok' : c.warn ? 'v-warn' : 'v-err'}">${c.ok ? '✓' : '!'}</div>
      <span style="color:${c.ok ? 'var(--text-secondary)' : 'var(--red)'}">${esc(c.label)}</span>
    </div>
  `).join('');

  const allOk = checks.every(c => c.ok);
  toast(allOk ? 'Save válido.' : 'A validação encontrou problemas.', allOk ? 'success' : 'error');
}

function roundTripOk() {
  try {
    return JSON.stringify(decodeSave(encodeSave(RAW_SAVE))) === JSON.stringify(RAW_SAVE);
  } catch (e) { return false; }
}

function importSave() {
  const encoded = document.getElementById('import-box').value.trim();
  if (!encoded) { toast('Cole o save exportado do jogo.', 'error'); return; }

  try {
    RAW_SAVE = decodeSave(encoded);
    SAVE_DATA = buildView(RAW_SAVE);
    HAS_SAVE = true;
    renderAll();
    pushHistory();
    document.getElementById('save-filename').textContent = 'save colado';
    document.getElementById('save-status').textContent = 'Save carregado';
    document.getElementById('save-dot').style.background = 'var(--green)';
    optimizerLoaded = false;
    toast('Save importado.', 'success');
    switchTab('dashboard');
  } catch (err) {
    toast('Não foi possível ler esse save: ' + err.message, 'error');
  }
}

let encodedSave = '';

function showClipboardModal() {
  if (!requireSave()) return;
  const modal = document.getElementById('clipboard-modal');
  const preview = document.getElementById('clipboard-preview');
  const btn = document.getElementById('copy-btn');

  modal.classList.add('open');
  btn.disabled = true;

  try {
    encodedSave = encodeSave(RAW_SAVE);
    preview.textContent = encodedSave.slice(0, 260) + (encodedSave.length > 260 ? '…' : '');
    btn.disabled = false;
    btn.textContent = `Copiar (${fmt(encodedSave.length)} caracteres)`;
  } catch (err) {
    preview.textContent = 'Falha ao codificar: ' + err.message;
  }
}

function exportSave() {
  if (!requireSave()) return;
  const blob = new Blob([encodeSave(RAW_SAVE)], { type: 'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'clicker_heroes_edited_save.txt';
  a.click();
  URL.revokeObjectURL(url);
  toast('Arquivo baixado.', 'success');
}

function maxGold() {
  document.getElementById('qe-gold').value = '1e200';
  toast('Ouro preenchido com 1e200 — clique em Aplicar.', 'gold');
}

function maxHeroSouls() {
  document.getElementById('qe-hs').value = '1e100';
  toast('Hero Souls preenchidos com 1e100 — clique em Aplicar.', 'gold');
}
