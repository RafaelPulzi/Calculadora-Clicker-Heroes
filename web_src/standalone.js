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

/** Número gigante do save como texto; null/vazio viram "0". */
function big(v) { return (v === null || v === undefined || v === '') ? '0' : String(v); }

function buildView(data) {
  const heroesRaw    = (data.heroCollection || {}).heroes || {};
  const ancientsRaw  = (data.ancients || {}).ancients || {};
  const outsidersRaw = (data.outsiders || {}).outsiders || {};

  const heroes = Object.entries(heroesRaw).map(([hid, h]) => {
    const id = num((h || {}).id ?? hid);
    return {
      id,
      name: HERO_NAMES[id] || ('Hero #' + id),
      image: HERO_NAMES[id] ? 'static/heroes/' + id + '.png' : '',
      level: num((h || {}).level),
      epicLevel: num((h || {}).epicLevel),
    };
  }).sort((a, b) => a.id - b.id);

  const ancients = Object.entries(ancientsRaw).map(([aid, a]) => {
    const id = num((a || {}).id ?? aid);
    return {
      id,
      name: ANCIENT_NAMES[id] || ('Ancient #' + id),
      image: ANCIENT_IMAGES[id] || '',
      effect: ANCIENT_EFFECTS[id] || '',
      removed: REMOVED_ANCIENTS.includes(id),
      level: num((a || {}).level),
      spentHeroSouls: big((a || {}).spentHeroSouls),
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
      image: OUTSIDER_IMAGES[id] || '',
      effect: OUTSIDER_EFFECTS[id] || '',
      level: num((o || {}).level),
      spentAS: num((o || {}).spentAncientSouls),
    };
  }).filter(Boolean);

  Object.keys(OUTSIDER_NAMES).map(Number).forEach(id => {
    if (!seen.has(id)) {
      outsiders.push({ id, name: OUTSIDER_NAMES[id], image: OUTSIDER_IMAGES[id] || '',
                       effect: OUTSIDER_EFFECTS[id] || '', level: 0, spentAS: 0 });
    }
  });
  outsiders.sort((a, b) => a.id - b.id);

  return {
    zone: num(data.highestFinishedZonePersist),
    highestZone: num(data.transcendentHighestFinishedZone),
    pretransHZ: num(data.pretranscendentHighestFinishedZone),
    heroSouls: big(data.heroSouls),
    heroSoulsSpent: big(data.heroSoulsSpent),
    ancientSouls: num(data.ancientSoulsTotal),
    ancientSoulsAvailable: num(data.ancientSouls),
    gold: big(data.gold),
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
  [OUTSIDER_SOFT_CAP, OUTSIDER_MAX_LEVEL].forEach(caps => {
    const cap = caps[id];
    if (cap !== undefined) lo = Math.min(lo, cap);
  });
  return lo;
}

/** Transcendent Power (%): TP = 25 - 23 * e^(-0.0003 * AS), teto de 25%. */
function transcendentPower(as) {
  return TP_MAX - 23 * Math.exp(-0.0003 * Math.max(0, as || 0));
}

/** AS ganhas em uma transcensão: floor(5 * log10(HS sacrificadas)). */
function ancientSoulsFromRun(heroSouls) {
  const hs = parseFloat(heroSouls);
  return (isFinite(hs) && hs >= 10) ? Math.floor(5 * Math.log10(hs)) : 0;
}

/** Nível de Borb que anula o acréscimo de monstros por zona até `hze`. */
function borbTargetForZone(hze) {
  return Math.max(0, Math.floor((parseFloat(hze) || 0) / ZONES_PER_BORB_LEVEL));
}

function optimizeOutsiders(totalAS, current, hze, playstyle) {
  totalAS = Math.max(0, Math.trunc(totalAS || 0));
  const useBorb = (hze || 0) >= BORB_MIN_HZE;

  const build = (typeof BUILDS !== 'undefined' && BUILDS[playstyle]) || null;
  const plan = { 2: affordableLevel(2, totalAS * (build ? build.chor_share : 0.12)) };
  Object.entries(OUT_BASELINE).forEach(([id, lvl]) => { plan[id] = lvl; });

  let spent = Object.entries(plan).reduce((s, [id, l]) => s + outsiderCost(id, l), 0);
  const remaining = Math.max(0, totalAS - spent);

  const endgame = (hze || 0) >= ENDGAME_HZE;
  const table = endgame ? OUT_ENDGAME_RATIOS : OUT_RATIOS;
  const weights = Object.assign({},
    build ? (endgame ? build.outsiders : build.outsiders_classic)
          : (table[playstyle] || table.idle));
  let left = remaining;
  if (endgame) {
    // Rhageist: alvo fixo e barato, fora da divisão por peso.
    plan[7] = build ? build.rhageist : RHAGEIST_ENDGAME_LEVEL;
    left = Math.max(0, left - outsiderCost(7, plan[7]));
  }
  if (!useBorb) {
    const w = weights[6] || 0;
    delete weights[6];
    weights[3] = (weights[3] || 0) + w * 0.6;
    weights[5] = (weights[5] || 0) + w * 0.4;
    plan[6] = 0;
  }

  const totalWeight = Object.values(weights).reduce((a, b) => a + b, 0) || 1;
  Object.entries(weights).forEach(([id, w]) => {
    plan[id] = affordableLevel(id, left * (w / totalWeight));
  });

  // Borb tem alvo exato: HZE / 5.000. Passar dele não compra zona nenhuma.
  if (endgame && (plan[6] || 0) > 0) {
    plan[6] = Math.min(plan[6], Math.max(1, borbTargetForZone(hze)));
  }

  // Outsider que a build não usa tem alvo 0, e não o nível atual: as
  // Ancient Souls voltam inteiras no respec, que é grátis no jogo.
  Object.keys(OUTSIDER_NAMES).forEach(id => {
    if (plan[id] === undefined) plan[id] = 0;
  });

  const planned = Object.entries(plan).reduce((s, [id, l]) => s + outsiderCost(id, l), 0);
  const leftover = totalAS - planned;
  if (leftover > 0) plan[3] = affordableLevel(3, outsiderCost(3, plan[3] || 0) + leftover);

  const recommendations = Object.keys(OUTSIDER_NAMES).map(Number).sort((a, b) => a - b).map(id => {
    const cur = (current.find(o => o.id === id) || {}).level || 0;
    const rec = Math.trunc(plan[id] ?? cur);
    return {
      id, name: OUTSIDER_NAMES[id], image: OUTSIDER_IMAGES[id] || '',
      effect: OUTSIDER_EFFECTS[id] || '',
      current: cur, recommended: rec, delta: rec - cur, cost: outsiderCost(id, rec),
    };
  });

  const totalSpent = recommendations.reduce((s, r) => s + r.cost, 0);
  const tp = transcendentPower(totalAS);
  const notes = [
    `Transcendent Power: ${tp.toFixed(2)}% de ${TP_MAX}% ` + (tp >= 24.99
      ? '(no teto — AS extras só valem como nível de outsider).'
      : `(o teto chega perto dos 30.000 AS; você tem ${Math.trunc(totalAS).toLocaleString('pt-BR')}).`),
  ];
  if (endgame) {
    const target = borbTargetForZone(hze);
    notes.push(`Borb ideal para a zona ${Math.trunc(hze).toLocaleString('pt-BR')}: nível ${target} `
      + `(${outsiderCost(6, target).toLocaleString('pt-BR')} AS) — é o que anula os +0,1 monstro `
      + 'por zona que o jogo soma a cada 500 zonas.');
    notes.push('Perfil de end-game: a cada 500 zonas o jogo soma +0,1 monstro por zona e '
      + '+0,4 monstro de vida no boss, e corta 2% de chance de primal e 2s do timer. '
      + "Borb, K'Ariqua, Rhageist e Orphalas existem para desfazer isso — por isso "
      + 'recebem peso aqui e não no perfil clássico.');
  }
  notes.push(useBorb
    ? 'Borb recebe parte grande das AS — reduzir monstros por zona é o maior ganho no late game.'
    : `Borb fica em 0: ele só compensa acima da zona ${BORB_MIN_HZE.toLocaleString('pt-BR')}.`);
  notes.push(endgame
    ? 'Xyliqil escala mal (1,5^nível sobre bônus de idle) e fica em 0.'
    : "Xyliqil, K'Ariqua e Orphalas rendem pouco antes do end-game e ficam fora do plano.");
  notes.push("Chor'gorloth trava no nível " + OUTSIDER_MAX_LEVEL[2]
    + ' (' + outsiderCost(2, OUTSIDER_MAX_LEVEL[2]).toLocaleString('pt-BR') + ' AS); o plano para em '
    + OUTSIDER_SOFT_CAP[2] + ', onde o desconto já passa de 95%.');

  return {
    recommendations, total_as: totalAS, total_as_spent: totalSpent,
    as_remaining: totalAS - totalSpent, playstyle, use_borb: useBorb,
    endgame_model: endgame, transcendent_power: Math.round(tp * 1000) / 1000, notes,
  };
}

/** Custo cumulativo em HS, pelas fórmulas reais do jogo. Sem o custo
 *  de invocação (ver ancientSummonCost). */
function ancientCost(id, level) {
  level = Math.trunc(level);
  if (!isFinite(level) || level <= 0) return 0;
  switch (ANCIENT_COST_MODEL[Number(id)] || 'triangular') {
    case 'morgulis':    return level - 1;
    case 'exponencial': return Math.pow(2, level + 1) - 4;
    case 'potencia': {
      const r = Math.sqrt(level);
      return Math.max(0, Math.round(0.4 * level * level * r + 0.5 * level * r + 0.125 * r - 1.025));
    }
    default:            return level * (level + 1) / 2 - 1;
  }
}

function ancientSummonCost(nth) {
  if (nth <= 0) return 0;
  return ANCIENT_SUMMON_COSTS[Math.min(nth, ANCIENT_SUMMON_COSTS.length) - 1];
}

/** Maior nível de um ancient que cabe no orçamento. */
function ancientMaxLevel(id, budget) {
  if (!(budget > 0)) return 0;
  const cap = ANCIENT_MAX_LEVEL[Number(id)];
  const model = ANCIENT_COST_MODEL[Number(id)] || 'triangular';
  let hi;
  if (cap) hi = cap;
  else if (model === 'exponencial') hi = Math.max(1, Math.floor(Math.log2(budget + 4)) + 2);
  else if (model === 'morgulis')    hi = Math.floor(budget) + 1;
  else if (model === 'potencia')    hi = Math.max(1, Math.floor(Math.pow(budget / 0.4, 0.4)) + 2);
  else                              hi = Math.max(1, Math.floor(Math.sqrt(budget * 2)) + 2);
  let lo = 0;
  while (lo < hi) {
    const mid = Math.floor((lo + hi + 1) / 2);
    if (ancientCost(id, mid) <= budget) lo = mid; else hi = mid - 1;
  }
  return lo;
}

function optimizeAncients(heroSouls, current, playstyle, spentHS) {
  const unspent = Math.max(0, parseFloat(heroSouls) || 0);
  const totalHS = unspent + Math.max(0, spentHS || 0);
  const main = totalHS > 1 ? Math.max(0, Math.floor(Math.sqrt(totalHS)) - 1) : 0;
  const endgame = totalHS >= ENDGAME_HS_THRESHOLD;

  const build = (typeof BUILDS !== 'undefined' && BUILDS[playstyle]) || null;
  const oom = build ? build.oom : (ANC_OOM[playstyle] || ANC_OOM.idle);
  const ratios = build ? build.ratio : (ANC_RATIOS[playstyle] || ANC_RATIOS.idle);
  const support = build ? build.support : ANC_LOG;
  const supportShare = build ? build.support_share : SUPPORT_HS_SHARE;

  const plan = {};
  if (endgame) {
    const logHS = Math.log10(totalHS);
    Object.entries(oom).forEach(([id, coef]) => {
      plan[id] = Math.max(0, Math.floor(Math.pow(10, coef * logHS)));
    });
  } else {
    Object.entries(ratios).forEach(([id, ratio]) => {
      plan[id] = Math.max(0, Math.trunc(main * ratio));
    });
  }

  // Suporte (custo 2^n): fatia fixa do orçamento, dividida por peso.
  const pool = totalHS * supportShare;
  const weightSum = Object.values(support).reduce((a, b) => a + b, 0) || 1;
  Object.entries(support).forEach(([id, w]) => {
    plan[id] = ancientMaxLevel(id, pool * w / weightSum);
  });

  REMOVED_ANCIENTS.forEach(id => { delete plan[id]; });
  Object.entries(ANCIENT_MAX_LEVEL).forEach(([id, cap]) => {
    if (plan[id] !== undefined) plan[id] = Math.min(plan[id], cap);
  });

  fitToBudget(plan, totalHS, endgame && build ? build.main_share : null);

  const planned = Object.keys(plan).reduce((s, id) => s + ancientCost(id, plan[id]), 0);
  const leftover = Math.max(0, totalHS - planned) * 0.999;
  plan[16] = leftover >= 1 ? Math.floor(leftover) + 1 : 0;

  const ids = new Set(Object.keys(plan).map(Number));
  current.forEach(a => ids.add(a.id));

  let totalNeeded = 0;
  const recommendations = [...ids]
    .filter(id => plan[id] !== undefined || !SKILL_ANCIENTS.includes(id))
    .map(id => {
      const cur = (current.find(a => a.id === id) || {}).level || 0;
      const inPlan = plan[id] !== undefined;
      // Hero Souls gastos não voltam: nunca sugerir rebaixar um ancient.
      const rec = inPlan ? Math.max(cur, Math.trunc(plan[id])) : cur;
      const cost = Math.max(0, ancientCost(id, rec) - ancientCost(id, cur));
      totalNeeded += cost;
      return {
        id, name: ANCIENT_NAMES[id] || ('Ancient #' + id),
        image: ANCIENT_IMAGES[id] || '',
        effect: ANCIENT_EFFECTS[id] || '',
        removed: REMOVED_ANCIENTS.includes(id),
        current: cur, recommended: rec, delta: rec - cur,
        hs_cost: cost, cost: ancientCost(id, rec),
        affordable: cost <= unspent, in_plan: inPlan,
      };
    }).sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta));

  const notes = endgame
    ? ['Modelo de end-game: cada ancient recebe uma fração da ordem de grandeza do total de Hero Souls (nível = 10^(coef × log10 HS)).']
    : ['Base do cálculo: Hero Souls não gastos ≈ (nível do principal + 1)².'];
  notes.push('Ancients de custo 2^n (Atman, Bubos, Dora, Kumawakamaru, Chronos, Dogcog, Fortuna) sobem com o logaritmo do principal — o custo dobra a cada nível.');
  notes.push('Ancients de habilidade (Vaagur, Chawedo, Berserker…) ficam a seu critério.');
  notes.push('Solomon, Khrysos, Thusia e Iris foram removidos do jogo e nunca entram no plano.');

  return {
    recommendations,
    main_level: main,
    main_name: (ANCIENT_NAMES[build ? build.main : 5] || 'Siyalatas').split(',')[0],
    build: playstyle,
    build_label: build ? build.label : playstyle,
    experimental: !!(build && build.experimental),
    hs_available: unspent, hs_total: totalHS, plan_cost: planned + ancientCost(16, plan[16]),
    total_hs_needed: totalNeeded, affordable: totalNeeded <= unspent,
    endgame_model: endgame, playstyle, notes,
  };
}

/** Encolhe os ancients de custo triangular/potência até o plano caber. */
function fitToBudget(plan, totalHS, mainShare) {
  if (!(totalHS > 0)) { Object.keys(plan).forEach(id => { plan[id] = 0; }); return; }
  const scalable = Object.keys(plan).filter(id => {
    const m = ANCIENT_COST_MODEL[Number(id)] || 'triangular';
    return m === 'triangular' || m === 'potencia';
  });
  if (!scalable.length) return;

  const fixed = Object.keys(plan)
    .filter(id => !scalable.includes(id))
    .reduce((s, id) => s + ancientCost(id, plan[id]), 0);
  // Com mainShare a fatia do grupo multiplicativo é fixada no que sobra
  // depois do suporte 2^n; o resto é de Morgulis por construção.
  let budget = totalHS - fixed;
  if (mainShare != null) budget = budget * mainShare;
  if (budget <= 0) { scalable.forEach(id => { plan[id] = 0; }); return; }

  let cost = scalable.reduce((s, id) => s + ancientCost(id, plan[id]), 0);
  for (let i = 0; i < 6; i++) {
    if (!(cost > 0)) break;
    if (mainShare == null && cost <= budget) break;
    if (mainShare != null && cost >= budget * 0.99 && cost <= budget) break;
    const factor = Math.sqrt(budget / cost) * 0.999;
    scalable.forEach(id => { plan[id] = Math.max(0, Math.floor(plan[id] * factor)); });
    cost = scalable.reduce((s, id) => s + ancientCost(id, plan[id]), 0);
  }
}

/** Comparação entre builds, calculada no próprio navegador.
 *  Mesma forma de resposta que /api/compare na versão Flask. */
function buildComparison() {
  if (!RAW_SAVE || typeof BUILDS === 'undefined') return null;
  const spentHS = SAVE_DATA.ancients.reduce(
    (s, a) => s + (parseFloat(a.spentHeroSouls) || 0), 0);
  const hze = parseFloat(SAVE_DATA.highestZone) || 0;

  const rows = BUILD_ORDER.map(key => {
    const anc = optimizeAncients(SAVE_DATA.heroSouls, SAVE_DATA.ancients, key, spentHS);
    const out = optimizeOutsiders(SAVE_DATA.ancientSouls, SAVE_DATA.outsiders, hze, key);
    const ancients = {}, ancientCosts = {}, outsiders = {}, outsiderCosts = {};
    anc.recommendations.filter(r => r.in_plan).forEach(r => {
      ancients[r.id] = r.recommended;
      ancientCosts[r.id] = r.cost;
    });
    out.recommendations.forEach(r => {
      outsiders[r.id] = r.recommended;
      outsiderCosts[r.id] = r.cost;
    });
    return {
      id: key, label: BUILDS[key].label, short: BUILDS[key].short,
      experimental: BUILDS[key].experimental,
      ancients, ancient_costs: ancientCosts,
      plan_cost: anc.plan_cost, total_hs: anc.hs_total,
      outsiders, outsider_costs: outsiderCosts, total_as: out.total_as,
    };
  });
  return { builds: rows, hze };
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

// ── Contabilidade das almas ───────────────────────────────────
// O jogo mantém `livres + Σ gastos = total ganho`. Gravar só o nível
// quebra essa identidade e o jogo recusa (ou presenteia) almas na
// importação. Espelha _resync_ancients / _resync_outsiders do backend.

function resyncAncients() {
  const coll = (RAW_SAVE.ancients || {}).ancients || {};
  const entries = Object.entries(coll).filter(([, e]) => e && typeof e === 'object');
  if (!entries.length) return;

  // Ordem de invocação: purchaseTime e, no empate, o ID.
  const order = entries.slice().sort((a, b) =>
    (parseFloat(a[1].purchaseTime) || 0) - (parseFloat(b[1].purchaseTime) || 0) ||
    Number(a[1].id ?? a[0]) - Number(b[1].id ?? b[0]));
  const summon = {};
  order.forEach(([key], i) => { summon[key] = ancientSummonCost(i + 1); });

  const oldSpent = entries.reduce((s, [, e]) => s + (parseFloat(e.spentHeroSouls) || 0), 0);
  const earned = (parseFloat(RAW_SAVE.heroSouls) || 0) + oldSpent;

  let spent = 0;
  entries.forEach(([key, e]) => {
    const id = Number(e.id ?? key);
    const cost = ancientCost(id, Math.trunc(parseFloat(e.level) || 0)) + summon[key];
    e.spentHeroSouls = String(cost);
    spent += cost;
  });

  RAW_SAVE.heroSouls = String(Math.max(0, earned - spent));
  if (RAW_SAVE.heroSoulsSpent !== null && RAW_SAVE.heroSoulsSpent !== undefined) {
    RAW_SAVE.heroSoulsSpent = String(spent);
  }
}

function resyncOutsiders() {
  const coll = (RAW_SAVE.outsiders || {}).outsiders || {};
  let spent = 0;
  Object.entries(coll).forEach(([key, e]) => {
    if (!e || typeof e !== 'object') return;
    const id = Number(e.id ?? key);
    const cost = outsiderCost(id, Math.trunc(parseFloat(e.level) || 0));
    e.spentAncientSouls = cost;
    spent += cost;
  });

  let earned = parseFloat(RAW_SAVE.ancientSoulsTotal) || 0;
  if (earned <= 0) {
    earned = (parseFloat(RAW_SAVE.ancientSouls) || 0) + spent;
    RAW_SAVE.ancientSoulsTotal = earned;
  }
  RAW_SAVE.ancientSouls = Math.max(0, earned - spent);
}

const RESYNC = { ancient: resyncAncients, outsider: resyncOutsiders };

function applyEntity(kind, id) {
  if (!requireSave()) return;
  const input = document.getElementById(`${kind}-${id}`);
  const level = parseInt(input?.value, 10);
  if (isNaN(level) || level < 0) { toast('Nível inválido.', 'error'); return; }

  setEntityLevel(kind, id, level);
  if (RESYNC[kind]) RESYNC[kind]();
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
  // Mexer no total de AS muda o saldo livre; refaz a conta.
  if (as_) resyncOutsiders();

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

  resyncAncients();
  resyncOutsiders();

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
let currentPlaystyle = (typeof DEFAULT_BUILD !== 'undefined') ? DEFAULT_BUILD : 'idle';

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
