// ─────────────────────────────────────────────────────────────
//  Estado — injetado pelo Flask
// ─────────────────────────────────────────────────────────────

let SAVE_DATA     = window.__SAVE_DATA__ || {};
let SAVE_HISTORY  = window.__SAVE_HISTORY__ || [];
let HAS_SAVE      = Boolean(SAVE_DATA && (SAVE_DATA.heroes || []).length);

const TAB_LABELS = {
  dashboard: ['Dashboard',   'Resumo do save atual'],
  heroes:    ['Heróis',      'Níveis e gilds'],
  ancients:  ['Ancients',    'Distribuição de Hero Souls'],
  outsiders: ['Outsiders',   'Distribuição de Ancient Souls'],
  optimizer: ['Otimizador',  'O que subir agora'],
  graphs:    ['Gráficos',    'Evolução ao longo do tempo'],
  editor:    ['Importar / Exportar', 'Entrada e saída do save'],
};

let chartsLoaded    = false;
let optimizerLoaded = false;
let currentPlaystyle = 'idle';
let lastPlan = null;
const chartInstances = {};

// ─────────────────────────────────────────────────────────────
//  Utilidades
// ─────────────────────────────────────────────────────────────

function fmt(n) {
  const f = parseFloat(n);
  if (!isFinite(f)) return String(n ?? '—');
  if (f >= 1e15) return f.toExponential(2).replace('e+', 'e');
  if (f >= 1e9)  return (f / 1e9).toFixed(1) + 'B';
  if (f >= 1e6)  return (f / 1e6).toFixed(1) + 'M';
  if (f >= 1e3)  return (f / 1e3).toFixed(1) + 'K';
  return Math.round(f).toLocaleString('pt-BR');
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
}

/** Sprite de uma entidade. Caminho relativo: funciona no Flask (servido
 *  em "/") e na versão estática publicada em um subdiretório. Some sozinho
 *  se o arquivo não existir. */
function sprite(path, name) {
  if (!path) return '';
  return `<img class="entity-sprite" src="${esc(path)}" alt="${esc(name || '')}"
               loading="lazy" decoding="async"
               onerror="this.style.visibility='hidden'">`;
}

function busy(id, on) {
  const el = document.getElementById(id);
  if (el) el.classList.toggle('is-busy', Boolean(on));
}

async function api(url, options) {
  const res = await fetch(url, options);
  let body = {};
  try { body = await res.json(); } catch (_) { /* resposta sem JSON */ }
  if (!res.ok || body.ok === false) {
    throw new Error(body.error || (body.errors || []).join(' · ') || `HTTP ${res.status}`);
  }
  return body;
}

function postJSON(url, payload) {
  return api(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload || {}),
  });
}

/** Atualiza o estado local a partir da resposta do servidor e redesenha. */
function adoptSave(save) {
  if (!save) return;
  SAVE_DATA = save;
  HAS_SAVE = Boolean((save.heroes || []).length);
  renderAll();
}

// ─────────────────────────────────────────────────────────────
//  Navegação
// ─────────────────────────────────────────────────────────────

function switchTab(name, navEl) {
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  (navEl || document.querySelector(`.nav-item[data-tab="${name}"]`))?.classList.add('active');

  const [title, sub] = TAB_LABELS[name] || [name, ''];
  document.getElementById('topbar-title').textContent = title;
  document.getElementById('topbar-sub').textContent = sub;
  closeSidebar();

  if (name === 'graphs' && !chartsLoaded) { chartsLoaded = true; loadCharts(); }
  if (name === 'optimizer' && !optimizerLoaded) { optimizerLoaded = true; runOptimizer(); }
}

function toggleSidebar() {
  document.getElementById('sidebar').classList.toggle('is-open');
  document.getElementById('sidebar-backdrop').classList.toggle('is-open');
}

function closeSidebar() {
  document.getElementById('sidebar').classList.remove('is-open');
  document.getElementById('sidebar-backdrop').classList.remove('is-open');
}

// ─────────────────────────────────────────────────────────────
//  Dashboard
// ─────────────────────────────────────────────────────────────

function renderDashboard() {
  const d = SAVE_DATA;
  const set = (id, value) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = value;
    // "1.00e100" não cabe no corpo de 22px: encolhe por comprimento e
    // guarda o valor inteiro no title.
    if (el.classList.contains('stat-value')) {
      el.classList.toggle('is-long', String(value).length > 7);
      el.title = String(value);
    }
  };

  set('stat-zone',     fmt(d.zone));
  set('stat-zone-sub', 'Maior zona: ' + fmt(d.highestZone));
  set('stat-gold',     fmt(d.gold));
  set('stat-rubies',   'Rubis: ' + fmt(d.rubies));
  set('stat-hs',       fmt(d.heroSouls));
  set('stat-hs-sub',   'Gastos: ' + fmt(d.heroSoulsSpent));
  const asSpent = (d.outsiders || []).reduce((s, o) => s + (o.spentAS || 0), 0);
  set('stat-as',       fmt(d.ancientSouls));
  set('stat-as-sub',   'Investidas: ' + fmt(asSpent) + ' · livres: ' +
                       fmt(d.ancientSoulsAvailable ?? Math.max(0, (d.ancientSouls || 0) - asSpent)));
  set('stat-trans',    fmt(d.transcensions));
  set('stat-htz',      'Ascensões na run: ' + fmt(d.ascensions));
  set('stat-levels',   fmt(d.totalHeroLevels));
  set('stat-gilds',    'Gilds: ' + fmt(d.gilds));

  const field = (id, value) => {
    const el = document.getElementById(id);
    if (el && document.activeElement !== el) el.value = value ?? '';
  };
  field('qe-hs',   d.heroSouls);
  field('qe-as',   d.ancientSouls);
  field('qe-zone', d.zone);
  field('qe-gold', d.gold);

  document.getElementById('hero-count-badge').textContent    = (d.heroes || []).length;
  document.getElementById('ancient-count-badge').textContent = (d.ancients || []).length;

  renderHistory();
}

function renderHistory() {
  const el = document.getElementById('history-timeline');
  document.getElementById('history-count').textContent = SAVE_HISTORY.length + ' snapshots';

  if (!SAVE_HISTORY.length) {
    el.innerHTML = '<div class="empty-state">Nenhum snapshot ainda. Cada alteração aplicada grava um ponto aqui.</div>';
    return;
  }

  el.innerHTML = SAVE_HISTORY.slice(-6).reverse().map(s => `
    <div class="timeline-item">
      <div class="timeline-dot"></div>
      <div class="timeline-content">
        <div class="timeline-ts">${esc(s.ts)}</div>
        <div class="timeline-stats">
          <div class="tstat"><span class="tstat-label">Zona </span><span class="tstat-val">${fmt(s.zone)}</span></div>
          <div class="tstat"><span class="tstat-label">HS </span><span class="tstat-val">${fmt(s.heroSouls)}</span></div>
          <div class="tstat"><span class="tstat-label">AS </span><span class="tstat-val">${fmt(s.ancientSouls)}</span></div>
          <div class="tstat"><span class="tstat-label">Trans </span><span class="tstat-val">${fmt(s.transcensions)}</span></div>
        </div>
      </div>
    </div>
  `).join('');
}

async function applyQuickEdit() {
  const payload = {
    heroSouls:    document.getElementById('qe-hs').value.trim(),
    ancientSouls: document.getElementById('qe-as').value.trim(),
    zone:         document.getElementById('qe-zone').value.trim(),
    gold:         document.getElementById('qe-gold').value.trim(),
  };

  busy('btn-quick', true);
  try {
    const res = await postJSON('/edit/stats', payload);
    adoptSave(res.save);
    await refreshHistory();
    toast('Alterações aplicadas. Agora é só copiar o save.', 'success');
  } catch (err) {
    toast('Falha ao salvar: ' + err.message, 'error');
  } finally {
    busy('btn-quick', false);
  }
}

function maxGold() {
  document.getElementById('qe-gold').value = '1e200';
  toast('Ouro preenchido com 1e200 — clique em Aplicar.', 'gold');
}

function maxHeroSouls() {
  document.getElementById('qe-hs').value = '1e100';
  toast('Hero Souls preenchidos com 1e100 — clique em Aplicar.', 'gold');
}

// ─────────────────────────────────────────────────────────────
//  Heróis
// ─────────────────────────────────────────────────────────────

function renderHeroes(filter) {
  const grid  = document.getElementById('heroes-grid');
  const term  = (filter ?? document.getElementById('hero-search')?.value ?? '').toLowerCase();
  const list  = (SAVE_DATA.heroes || []).filter(h => !term || h.name.toLowerCase().includes(term));

  if (!list.length) {
    grid.innerHTML = `<div class="empty-state">${HAS_SAVE ? 'Nenhum herói com esse nome.' : 'Importe um save para ver seus heróis.'}</div>`;
    return;
  }

  grid.innerHTML = list.map(h => `
    <div class="hero-card" id="hero-card-${h.id}">
      <div class="hero-avatar">
        <img src="${esc(h.image || ('static/heroes/' + h.id + '.png'))}" alt="" loading="lazy"
             onerror="this.style.display='none';this.nextElementSibling.style.display='flex'">
        <div style="display:none;align-items:center;justify-content:center;width:100%;height:100%;font-size:9px;color:var(--text-muted)">#${h.id}</div>
      </div>
      <div class="hero-info">
        <div class="hero-name" title="${esc(h.name)}">${esc(h.name)}</div>
        <div class="hero-meta">ID ${h.id} · Gilds: ${h.epicLevel}</div>
      </div>
      <div class="hero-level-badge">${h.level === 0 ? 'Bloqueado' : 'Nv ' + fmt(h.level)}</div>
      <div class="inline-edit">
        <input type="number" min="0" value="${h.level}" id="hero-${h.id}"
               onkeydown="if(event.key==='Enter')applyEntity('hero',${h.id});if(event.key==='Escape')cancelHeroEdit(${h.id})">
        <div class="apply-btn" onclick="applyEntity('hero',${h.id})" title="Salvar">✓</div>
      </div>
      <div class="hero-edit-btn" onclick="startHeroEdit(${h.id})" title="Editar nível">
        <svg width="10" height="10" viewBox="0 0 16 16" fill="currentColor"><path d="M11.5 2a1.5 1.5 0 012.122 2.121L5 12.743 2 14l1.258-3L11.5 2z"/></svg>
      </div>
    </div>
  `).join('');
}

function startHeroEdit(id) {
  const card = document.getElementById('hero-card-' + id);
  if (!card) return;
  card.classList.add('editing');
  const input = document.getElementById('hero-' + id);
  input?.focus();
  input?.select();
}

function cancelHeroEdit(id) {
  document.getElementById('hero-card-' + id)?.classList.remove('editing');
}

// ─────────────────────────────────────────────────────────────
//  Ancients e Outsiders
// ─────────────────────────────────────────────────────────────

function renderAncients() {
  const tbody = document.getElementById('ancients-body');
  const list = SAVE_DATA.ancients || [];

  const spent = list.reduce((s, a) => s + (parseFloat(a.spentHeroSouls) || 0), 0);
  document.getElementById('hs-summary').textContent =
    `${fmt(spent)} HS investidos · ${fmt(SAVE_DATA.heroSouls)} disponíveis`;

  if (!list.length) {
    tbody.innerHTML = `<tr><td colspan="6"><div class="empty-state">${HAS_SAVE ? 'Nenhum ancient invocado ainda.' : 'Importe um save para ver seus ancients.'}</div></td></tr>`;
    return;
  }

  tbody.innerHTML = list.map(a => `
    <tr>
      <td class="mono" style="color:var(--text-muted)">${a.id}</td>
      <td>
        <div class="entity-cell">
          ${sprite(a.image, a.name)}
          <div class="entity-label">
            <div class="entity-name">${esc(a.name)}</div>
            ${a.removed ? '<span class="entity-tag">removido do jogo</span>' : ''}
          </div>
        </div>
      </td>
      <td class="mono" style="color:var(--gold)">${fmt(a.level)}</td>
      <td class="mono" style="color:var(--text-muted)">${fmt(a.spentHeroSouls)}</td>
      <td style="font-size:11px;color:var(--text-muted)">${esc(a.effect)}</td>
      <td>
        <div class="inline-edit">
          <input type="number" min="0" value="${a.level}" id="ancient-${a.id}"
                 onkeydown="if(event.key==='Enter')applyEntity('ancient',${a.id})">
          <div class="apply-btn" onclick="applyEntity('ancient',${a.id})">✓</div>
        </div>
      </td>
    </tr>
  `).join('');
}

function renderOutsiders() {
  const tbody = document.getElementById('outsiders-body');
  const list = SAVE_DATA.outsiders || [];
  const spent = list.reduce((s, o) => s + (o.spentAS || 0), 0);

  document.getElementById('as-summary').textContent =
    `${fmt(spent)} AS investidas de ${fmt(SAVE_DATA.ancientSouls)} no total`;

  if (!list.length) {
    tbody.innerHTML = '<tr><td colspan="6"><div class="empty-state">Importe um save para ver seus outsiders.</div></td></tr>';
    return;
  }

  tbody.innerHTML = list.map(o => `
    <tr>
      <td class="mono" style="color:var(--text-muted)">${o.id}</td>
      <td>
        <div class="entity-cell">
          ${sprite(o.image, o.name)}
          <div class="entity-label"><div class="entity-name">${esc(o.name)}</div></div>
        </div>
      </td>
      <td class="mono" style="color:var(--teal)">${fmt(o.level)}</td>
      <td class="mono" style="color:var(--text-muted)">${fmt(o.spentAS)}</td>
      <td style="font-size:11px;color:var(--text-muted)">${esc(o.effect)}</td>
      <td>
        <div class="inline-edit">
          <input type="number" min="0" value="${o.level}" id="outsider-${o.id}"
                 onkeydown="if(event.key==='Enter')applyEntity('outsider',${o.id})">
          <div class="apply-btn" onclick="applyEntity('outsider',${o.id})">✓</div>
        </div>
      </td>
    </tr>
  `).join('');
}

async function applyEntity(kind, id) {
  const input = document.getElementById(`${kind}-${id}`);
  if (!input) return;

  const level = parseInt(input.value, 10);
  if (isNaN(level) || level < 0) { toast('Nível inválido.', 'error'); return; }

  try {
    const res = await postJSON('/edit/' + kind, { id, level });
    adoptSave(res.save);
    await refreshHistory();
    toast('Nível atualizado para ' + fmt(level) + '.', 'success');
  } catch (err) {
    toast('Falha ao salvar: ' + err.message, 'error');
  }
}

// ─────────────────────────────────────────────────────────────
//  Otimizador
// ─────────────────────────────────────────────────────────────

function buildCatalog() {
  // BUILD_CATALOG vem de tools/gamedata_js.py, igual nas duas versões.
  return (typeof BUILD_CATALOG !== 'undefined' && BUILD_CATALOG.length)
    ? BUILD_CATALOG
    : [{ id: 'idle', label: 'Idle', short: 'Idle', experimental: false,
         summary: '', when: '', hypothesis: '', steps: [] }];
}

function buildById(id) {
  return buildCatalog().find(b => b.id === id) || buildCatalog()[0];
}

function fillBuildSelect() {
  const sel = document.getElementById('build-select');
  if (!sel) return;
  const groups = [
    ['Clássicas (consenso da comunidade)', buildCatalog().filter(b => !b.experimental)],
    ['Experimentais (hipóteses a medir)',  buildCatalog().filter(b =>  b.experimental)],
  ];
  sel.innerHTML = groups.filter(([, list]) => list.length).map(([name, list]) => `
    <optgroup label="${esc(name)}">
      ${list.map(b => `<option value="${esc(b.id)}">${esc(b.label)}</option>`).join('')}
    </optgroup>
  `).join('');
  sel.value = currentPlaystyle;
}

function setBuild(id) {
  currentPlaystyle = id;
  const sel = document.getElementById('build-select');
  if (sel && sel.value !== id) sel.value = id;
  renderBuildGuide();
  runOptimizer();
  // Os índices e a projeção dependem da build escolhida.
  if (chartsLoaded) loadCharts();
}

// Mantido para compatibilidade com links e atalhos antigos.
function setPlaystyle(ps) { setBuild(ps); }

function renderBuildGuide() {
  const host = document.getElementById('build-guide');
  if (!host) return;
  const b = buildById(currentPlaystyle);
  const meta = [];
  if (b.when) meta.push(`<b>Quando usar:</b> ${esc(b.when)}`);
  if (b.experimental && b.hypothesis) {
    meta.push(`<b>Hipótese:</b> ${esc(b.hypothesis)}`);
  }
  host.innerHTML = `
    <div class="build-guide">
      <div class="build-guide-head">
        <span class="build-guide-title">${esc(b.label)}</span>
        <span class="build-guide-flag ${b.experimental ? 'is-exp' : 'is-std'}">
          ${b.experimental ? 'experimental' : 'consenso'}
        </span>
      </div>
      <div class="build-guide-summary">${esc(b.summary)}</div>
      ${meta.length ? `<div class="build-guide-meta">${meta.join('<br>')}</div>` : ''}
      ${b.steps && b.steps.length ? `
        <ol class="build-guide-steps">
          ${b.steps.map(st => `<li>${esc(st)}</li>`).join('')}
        </ol>` : ''}
    </div>
  `;
}

async function runOptimizer() {
  const el = document.getElementById('optimizer-results');
  el.innerHTML = '<div class="empty-state"><span class="spinner"></span> Calculando…</div>';

  try {
    const plan = await api('/api/optimize?build=' + encodeURIComponent(currentPlaystyle));
    lastPlan = plan;
    el.innerHTML = renderPlan(plan);
    document.getElementById('optimizer-actions').style.display = 'flex';
  } catch (err) {
    lastPlan = null;
    el.innerHTML = `<div class="empty-state">Não foi possível calcular: ${esc(err.message)}</div>`;
    document.getElementById('optimizer-actions').style.display = 'none';
  }
}

function renderPlan(plan) {
  return [
    renderHeroPlan(plan.heroes),
    renderLevelCard('Ancients', plan.ancients.recommendations.filter(r => r.in_plan), {
      subtitle: `${plan.ancients.main_name} ideal: ${fmt(plan.ancients.main_level)}`,
      footer: plan.ancients.total_hs_needed > 0
        ? `Custo das mudanças: ${fmt(plan.ancients.total_hs_needed)} HS ` +
          `(${plan.ancients.affordable ? 'cabe no seu saldo' : 'acima do seu saldo atual'})`
        : 'Sem mudanças pendentes',
      notes: plan.ancients.notes,
    }),
    renderLevelCard('Outsiders', plan.outsiders.recommendations, {
      subtitle: `${fmt(plan.outsiders.total_as_spent)} de ${fmt(plan.outsiders.total_as)} AS alocadas`,
      budget: plan.outsiders.total_as
        ? plan.outsiders.total_as_spent / plan.outsiders.total_as
        : 0,
      footer: `Sobra: ${fmt(plan.outsiders.as_remaining)} AS`,
      notes: plan.outsiders.notes,
    }),
  ].join('');
}

function renderHeroPlan(heroes) {
  if (!heroes || !heroes.actions || !heroes.actions.length) return '';
  const icons = { gild: '◈', hire: '+', level: '↑', skill: '★' };

  return `
    <div class="optimizer-card">
      <div class="optimizer-card-header">
        <span class="optimizer-card-title">Heróis</span>
        <span class="mono" style="font-size:10px;color:var(--text-muted)">
          ${fmt(heroes.owned_count)} contratados · ${fmt(heroes.gilds_total)} gilds
        </span>
      </div>
      <div class="plan-actions">
        ${heroes.actions.map(a => `
          <div class="plan-action ${a.done ? 'is-done' : ''}">
            <div class="plan-action-icon icon-${esc(a.kind)}">${icons[a.kind] || '•'}</div>
            <div>
              <div class="plan-action-title">${esc(a.title)}</div>
              <div class="plan-action-detail">${esc(a.detail)}</div>
            </div>
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

function renderLevelCard(title, rows, opts) {
  const o = opts || {};
  const changed = rows.filter(r => r.delta !== 0);

  return `
    <div class="optimizer-card">
      <div class="optimizer-card-header">
        <span class="optimizer-card-title">${esc(title)}</span>
        <span class="mono" style="font-size:10px;color:var(--text-muted)">${esc(o.subtitle || '')}</span>
      </div>

      ${o.budget !== undefined ? `
        <div class="budget">
          <span>uso das AS</span>
          <div class="progress-bar"><div class="progress-fill" style="width:${Math.min(100, o.budget * 100).toFixed(1)}%"></div></div>
          <span>${(o.budget * 100).toFixed(0)}%</span>
        </div>` : ''}

      ${rows.length ? rows.map(r => `
        <div class="optimizer-row">
          <span class="optimizer-name" title="${esc(r.effect || '')}">${sprite(r.image, r.name)}<span>${esc(r.name)}</span></span>
          <span class="optimizer-current">${fmt(r.current)}</span>
          <span class="optimizer-arrow">→</span>
          <span class="optimizer-target">${fmt(r.recommended)}</span>
          <span class="optimizer-delta ${r.delta > 0 ? 'delta-up' : r.delta < 0 ? 'delta-down' : 'delta-same'}">
            ${r.delta > 0 ? '+' : ''}${fmt(r.delta)}
          </span>
        </div>
      `).join('') : '<div class="empty-state">Nada a ajustar aqui.</div>'}

      <div class="chart-card-label" style="margin-top:10px">
        ${esc(o.footer || '')}${changed.length ? ` · ${changed.length} ajuste(s)` : ''}
      </div>

      ${(o.notes || []).length ? `
        <ul class="optimizer-notes">
          ${o.notes.map(n => `<li>${esc(n)}</li>`).join('')}
        </ul>` : ''}
    </div>
  `;
}

async function applyOptimizer() {
  if (!lastPlan) return;

  const changes = [];
  lastPlan.ancients.recommendations
    .filter(r => r.in_plan && r.delta !== 0)
    .forEach(r => changes.push({ kind: 'ancient', id: r.id, level: r.recommended }));
  lastPlan.outsiders.recommendations
    .filter(r => r.delta !== 0)
    .forEach(r => changes.push({ kind: 'outsider', id: r.id, level: r.recommended }));

  if (!changes.length) { toast('Nada para aplicar.', 'info'); return; }

  busy('apply-optimizer-btn', true);
  try {
    const res = await postJSON('/edit/bulk', { changes });
    adoptSave(res.save);
    await refreshHistory();
    await runOptimizer();
    toast(`${res.applied} níveis aplicados. Não esqueça de copiar o save.`, 'success');
  } catch (err) {
    toast('Falha ao aplicar: ' + err.message, 'error');
  } finally {
    busy('apply-optimizer-btn', false);
  }
}

// ─────────────────────────────────────────────────────────────
//  Gráficos
// ─────────────────────────────────────────────────────────────

async function refreshHistory() {
  try {
    SAVE_HISTORY = await api('/api/history');
    renderHistory();
    if (chartsLoaded) loadCharts();
  } catch (_) { /* histórico é opcional */ }
}

function loadCharts() {
  loadHistoryCharts();
  loadEndgameCharts();
}

/** Comparação entre builds. A versão Flask pergunta ao servidor; a
 *  estática calcula no próprio navegador (ver web_src/standalone.js). */
async function buildComparison() {
  return await api('/api/compare');
}

function loadHistoryCharts() {
  const empty = document.getElementById('charts-empty');
  const grid  = document.getElementById('charts-grid');

  if (SAVE_HISTORY.length < 2) {
    empty.style.display = 'block';
    grid.style.display = 'none';
    document.getElementById('charts-info').textContent = SAVE_HISTORY.length + ' snapshot(s)';
    return;
  }

  empty.style.display = 'none';
  grid.style.display = '';
  document.getElementById('charts-info').textContent = SAVE_HISTORY.length + ' snapshots';

  const labels = SAVE_HISTORY.map(s => (s.ts || '').slice(5, 16));

  const defs = [
    { id: 'chart-zone',  label: 'Zona',          color: '#4f86f7', type: 'line',
      data: SAVE_HISTORY.map(s => parseFloat(s.zone) || 0) },
    { id: 'chart-hs',    label: 'Hero Souls',    color: '#f0b429', type: 'line', log: true,
      data: SAVE_HISTORY.map(s => parseFloat(s.heroSouls) || 0) },
    { id: 'chart-as',    label: 'Ancient Souls', color: '#9b72f7', type: 'bar',
      data: SAVE_HISTORY.map(s => parseFloat(s.ancientSouls) || 0) },
    { id: 'chart-trans', label: 'Níveis',        color: '#34d399', type: 'line',
      data: SAVE_HISTORY.map(s => parseFloat(s.totalHeroLevels) || 0) },
  ];

  const base = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 400 },
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: '#1a1d26', borderColor: 'rgba(255,255,255,0.1)', borderWidth: 1,
        titleColor: '#8b909e', bodyColor: '#e8eaf0', padding: 10,
        mode: 'index', intersect: false,
      },
    },
    scales: {
      x: { ticks: { color: '#555b6e', font: { size: 10 }, maxTicksLimit: 8 },
           grid: { color: 'rgba(255,255,255,0.04)' } },
      y: { ticks: { color: '#555b6e', font: { size: 10 } },
           grid: { color: 'rgba(255,255,255,0.04)' } },
    },
  };

  defs.forEach(def => {
    const ctx = document.getElementById(def.id);
    if (!ctx) return;
    chartInstances[def.id]?.destroy();

    const opts = JSON.parse(JSON.stringify(base));
    if (def.log && def.data.every(v => v > 0)) opts.scales.y.type = 'logarithmic';

    chartInstances[def.id] = new Chart(ctx, {
      type: def.type,
      data: {
        labels,
        datasets: [{
          label: def.label,
          data: def.data,
          borderColor: def.color,
          backgroundColor: def.type === 'bar' ? def.color + '55' : def.color + '18',
          fill: def.type === 'line',
          tension: 0.35,
          pointRadius: SAVE_HISTORY.length > 30 ? 0 : 3,
          pointBackgroundColor: def.color,
          borderWidth: 2,
        }],
      },
      options: opts,
    });
  });
}

// ─────────────────────────────────────────────────────────────
//  Análise de end-game
//  Tudo aqui sai das fórmulas do jogo (ver docs/BUILDS-ENDGAME.md).
//  As constantes vêm de tools/gamedata_js.py, iguais nas duas versões.
// ─────────────────────────────────────────────────────────────

/** Paleta dos gráficos de end-game, cíclica. */
function egColor(i) {
  const palette = ['#4f86f7', '#f0b429', '#9b72f7', '#2dd4bf',
                   '#f04b4b', '#34d399', '#e879a8', '#8b909e'];
  return palette[((i % palette.length) + palette.length) % palette.length];
}

/** Opções comuns dos gráficos de end-game. */
function egBase(over) {
  const axis = {
    ticks: { color: '#555b6e', font: { size: 10 }, maxTicksLimit: 8 },
    grid: { color: 'rgba(255,255,255,0.04)' },
  };
  const base = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 350 },
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: {
        display: true, position: 'bottom',
        labels: { color: '#8b909e', boxWidth: 9, boxHeight: 9,
                  font: { size: 10 }, padding: 9, usePointStyle: true },
      },
      tooltip: {
        backgroundColor: '#1a1d26', borderColor: 'rgba(255,255,255,0.1)',
        borderWidth: 1, titleColor: '#8b909e', bodyColor: '#e8eaf0', padding: 10,
      },
    },
    scales: { x: JSON.parse(JSON.stringify(axis)), y: JSON.parse(JSON.stringify(axis)) },
  };
  return Object.assign(base, over || {});
}

function egDraw(id, config) {
  const ctx = document.getElementById(id);
  if (!ctx) return;
  chartInstances[id]?.destroy();
  chartInstances[id] = new Chart(ctx, config);
}

/** Expoente de DPS da build: d log10(DPS) / d log10(HS).
 *
 *  Cada ancient de custo triangular chega ao nível ``10^(coef·log10 HS)``,
 *  e o bônus dele é proporcional ao nível — logo contribui ``coef``.
 *  Morgulis custa 1 HS por nível, então o nível é linear nas HS e ele
 *  contribui 1. Somando dá o expoente da build.
 *
 *  Ressalva: builds que listam mais ancients ganham expoente maior, mas
 *  só realizam isso se você usar as duas fontes de dano (idle e clique).
 */
function dpsExponent(buildId) {
  const b = (typeof BUILDS !== 'undefined' && BUILDS[buildId]) || null;
  if (!b) return 3.9;
  let e = 1;                                   // Morgulis
  Object.values(b.oom).forEach(c => { e += c; });
  return e;
}

/** Zonas ganhas por cada ×10 de Hero Souls. */
function zonesPerDecade(buildId) {
  return dpsExponent(buildId) / Math.log10(HP_RATIO);
}

/** log10 das Hero Souls necessárias para a zona ``z``.
 *
 *  Calibrado pelo seu save: a curva passa pelo seu par (HZE, HS) atual.
 *  A vida do monstro cresce 1,545× por zona, então o DPS exigido cresce
 *  com ``1,545^Δzona`` e as Hero Souls com a raiz ``1/expoente`` disso.
 */
function logHsForZone(z, refZone, refLogHs, buildId) {
  return refLogHs + (z - refZone) * Math.log10(HP_RATIO) / dpsExponent(buildId);
}

/** Penalidades acumuladas na zona ``z`` (a cada 500 zonas, cumulativas). */
function penaltyAt(z) {
  const steps = Math.floor(Math.max(0, z) / PENALTY_STEP);
  return {
    monsters: 10 + PEN_MONSTERS * steps,
    bossHp: 10 + PEN_BOSS_HP * steps,
    primal: Math.max(PRIMAL_FLOOR, 25 - PEN_PRIMAL * steps),
    timer: Math.max(TIMER_FLOOR, BOSS_TIMER_BASE - PEN_TIMER * steps),
  };
}

/** Nível que ``as`` Ancient Souls compram em um outsider. */
function outsiderLevelFor(oid, as) {
  if (as <= 0) return 0;
  if ((OUTSIDER_LINEAR_COST || []).indexOf(Number(oid)) >= 0) return Math.floor(as);
  return Math.floor((Math.sqrt(1 + 8 * as) - 1) / 2);
}

/** Multiplicador do efeito de um outsider depois de ``as`` Ancient Souls.
 *  Coeficientes da wiki; serve para ver quem satura e quem não satura.
 */
function outsiderEffect(oid, as) {
  const n = outsiderLevelFor(oid, as);
  switch (Number(oid)) {
    case 2:  return 1 / Math.pow(0.95, Math.min(150, n));  // Chor'gorloth
    case 3:  return 1 + n;                                  // Phandoryss
    case 5:  return 1 + 10 * n * n;                         // Ponyboy
    case 6:  return 1 + 0.125 * n;                          // Borb
    case 7:  return 1 + 0.50 * n;                           // Rhageist
    case 8:  return 1 + 0.50 * n;                           // K'Ariqua
    case 9:  return 1 + 0.75 * n;                           // Orphalas
    case 10: return 1 + 0.25 * n;                           // Sen-Akhan
    default: return 1;
  }
}

/** Custo cumulativo de um ancient, pelos quatro modelos do jogo. */
function ancientCostModel(model, n) {
  if (n <= 0) return 0;
  if (model === 'morgulis') return n - 1;
  if (model === 'exponencial') return Math.pow(2, n + 1) - 4;
  if (model === 'potencia') {
    const r = Math.sqrt(n);
    return Math.max(0, 0.4 * n * n * r + 0.5 * n * r + 0.125 * r - 1.025);
  }
  return n * (n + 1) / 2 - 1;
}

async function loadEndgameCharts() {
  const grid = document.getElementById('endgame-grid');
  if (!grid || typeof Chart === 'undefined' || typeof BUILDS === 'undefined') return;

  const hze = Math.max(1, parseFloat(SAVE_DATA.highestZone) || 0);
  const hs = parseFloat(SAVE_DATA.heroSouls) || 0;
  const spent = parseFloat(SAVE_DATA.heroSoulsSpent) || 0;
  const logHs = Math.log10(Math.max(10, hs + spent));
  const as = parseFloat(SAVE_DATA.ancientSouls) || 0;
  const build = currentPlaystyle;

  const info = document.getElementById('endgame-info');
  if (info) {
    const br = n => n.toFixed(1).replace('.', ',');
    info.textContent = `HZE ${hze.toLocaleString('pt-BR')} · expoente de DPS `
      + br(dpsExponent(build)) + ` · ${br(zonesPerDecade(build))} zonas por ×10 HS`;
  }

  egProjection(hze, logHs, build);
  egPenalties(hze);
  egTranscendentPower(as);
  egSaturation(as);
  egCostModels();
  egAllocation();
  await egBuildComparison();
}

/** 1) Hero Souls e Ancient Souls necessárias para cada zona. */
function egProjection(hze, logHs, build) {
  const from = hze;
  const to = Math.max(ZONE_SOFT_CAP * 1.05, hze * 1.5);
  const zones = [];
  for (let i = 0; i <= 40; i++) zones.push(Math.round(from + (to - from) * i / 40));

  const hsLine = zones.map(z => logHsForZone(z, hze, logHs, build));
  // Borb precisa de HZE/5.000 níveis, a n(n+1)/2 AS.
  const asLine = zones.map(z => {
    const n = Math.floor(z / ZONES_PER_BORB_LEVEL);
    return Math.log10(Math.max(1, n * (n + 1) / 2));
  });

  // Marcadores: onde você está hoje e onde fica o soft cap.
  const nearest = target => {
    let best = 0;
    zones.forEach((z, i) => {
      if (Math.abs(z - target) < Math.abs(zones[best] - target)) best = i;
    });
    return best;
  };
  const iCap = nearest(ZONE_SOFT_CAP);
  const capPoint = zones.map((_, i) => (i === iCap ? hsLine[iCap] : null));
  const herePoint = zones.map((_, i) => (i === 0 ? hsLine[0] : null));

  egDraw('chart-proj', {
    type: 'line',
    data: {
      labels: zones.map(z => z >= 1e6 ? (z / 1e6).toFixed(2) + ' M' : Math.round(z / 1000) + ' k'),
      datasets: [
        { label: 'Hero Souls necessárias (log₁₀)', data: hsLine,
          borderColor: egColor(1), backgroundColor: egColor(1) + '18',
          borderWidth: 2, pointRadius: 0, tension: 0.1, fill: true, yAxisID: 'y' },
        { label: 'Ancient Souls para o Borb ideal (log₁₀)', data: asLine,
          borderColor: egColor(3), borderWidth: 2, pointRadius: 0,
          borderDash: [5, 4], tension: 0.1, yAxisID: 'y1' },
        { label: 'você está aqui', data: herePoint,
          borderColor: egColor(5), backgroundColor: egColor(5),
          pointRadius: 5, showLine: false, yAxisID: 'y' },
        { label: 'soft cap (5.460.000)', data: capPoint,
          borderColor: egColor(4), backgroundColor: egColor(4),
          pointRadius: 6, pointStyle: 'rectRot', showLine: false, yAxisID: 'y' },
      ],
    },
    options: egBase({
      plugins: {
        legend: { display: true, position: 'bottom',
                  labels: { color: '#8b909e', boxWidth: 9, boxHeight: 9,
                            font: { size: 10 }, padding: 9, usePointStyle: true } },
        tooltip: {
          backgroundColor: '#1a1d26', borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1, titleColor: '#8b909e', bodyColor: '#e8eaf0', padding: 10,
          callbacks: {
            title: c => 'zona ' + zones[c[0].dataIndex].toLocaleString('pt-BR'),
            label: c => ` ${c.dataset.label}: 10^${Math.round(c.parsed.y).toLocaleString('pt-BR')}`,
          },
        },
      },
      scales: {
        x: { title: { display: true, text: 'zona', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 }, maxTicksLimit: 9 },
             grid: { color: 'rgba(255,255,255,0.04)' } },
        y: { position: 'left',
             title: { display: true, text: 'Hero Souls, log₁₀', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 } },
             grid: { color: 'rgba(255,255,255,0.04)' } },
        y1: { position: 'right', min: 0,
              title: { display: true, text: 'Ancient Souls, log₁₀', color: '#555b6e', font: { size: 10 } },
              ticks: { color: '#555b6e', font: { size: 10 } }, grid: { display: false } },
      },
    }),
  });
}

/** 2) O que o jogo acrescenta a cada 500 zonas. */
function egPenalties(hze) {
  const to = Math.max(20000, hze);
  const zones = [];
  for (let i = 0; i <= 40; i++) zones.push(Math.round(to * i / 40));
  const pen = zones.map(penaltyAt);

  egDraw('chart-penalty', {
    type: 'line',
    data: {
      labels: zones.map(z => z >= 1e6 ? (z / 1e6).toFixed(1) + ' M' : Math.round(z / 1000) + ' k'),
      datasets: [
        { label: 'monstros por zona', data: pen.map(p => p.monsters),
          borderColor: egColor(0), borderWidth: 2, pointRadius: 0, tension: 0.1, yAxisID: 'y' },
        { label: 'vida do boss (em monstros)', data: pen.map(p => p.bossHp),
          borderColor: egColor(2), borderWidth: 2, pointRadius: 0, tension: 0.1, yAxisID: 'y' },
        { label: 'chance de primal (%)', data: pen.map(p => p.primal),
          borderColor: egColor(1), borderWidth: 2, pointRadius: 0,
          borderDash: [5, 4], tension: 0.1, yAxisID: 'y1' },
        { label: 'tempo de boss (s)', data: pen.map(p => p.timer),
          borderColor: egColor(4), borderWidth: 2, pointRadius: 0,
          borderDash: [5, 4], tension: 0.1, yAxisID: 'y1' },
      ],
    },
    options: egBase({
      scales: {
        x: { ticks: { color: '#555b6e', font: { size: 10 }, maxTicksLimit: 8 },
             grid: { color: 'rgba(255,255,255,0.04)' } },
        y: { position: 'left', type: 'logarithmic',
             title: { display: true, text: 'monstros', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 } },
             grid: { color: 'rgba(255,255,255,0.04)' } },
        y1: { position: 'right', min: 0,
              title: { display: true, text: '% e segundos', color: '#555b6e', font: { size: 10 } },
              ticks: { color: '#555b6e', font: { size: 10 } }, grid: { display: false } },
      },
    }),
  });
}

/** 3) Transcendent Power = 25 − 23·e^(−0,0003·AS). */
function egTranscendentPower(as) {
  const xs = [];
  for (let i = 0; i <= 40; i++) xs.push(Math.round(40000 * i / 40));
  const curve = xs.map(a => TP_MAX - 23 * Math.exp(-0.0003 * a));
  const here = xs.map(a => (Math.abs(a - as) <= 500 ? TP_MAX - 23 * Math.exp(-0.0003 * as) : null));

  egDraw('chart-tp', {
    type: 'line',
    data: {
      labels: xs.map(a => (a / 1000) + ' k'),
      datasets: [
        { label: 'Transcendent Power (%)', data: curve,
          borderColor: egColor(3), backgroundColor: egColor(3) + '20',
          borderWidth: 2, pointRadius: 0, tension: 0.3, fill: true },
        { label: 'você', data: here, borderColor: egColor(1),
          backgroundColor: egColor(1), pointRadius: 5, showLine: false },
        { label: 'teto (25%)', data: xs.map(() => TP_MAX),
          borderColor: egColor(7), borderWidth: 1, borderDash: [3, 3],
          pointRadius: 0, fill: false },
      ],
    },
    options: egBase({
      scales: {
        x: { title: { display: true, text: 'Ancient Souls', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 }, maxTicksLimit: 8 },
             grid: { color: 'rgba(255,255,255,0.04)' } },
        y: { min: 0, max: 27, ticks: { color: '#555b6e', font: { size: 10 } },
             grid: { color: 'rgba(255,255,255,0.04)' } },
      },
    }),
  });
}

/** 4) Quem satura e quem não satura conforme as AS entram. */
function egSaturation(as) {
  const xs = [];
  for (let i = 0; i <= 36; i++) xs.push(Math.pow(10, 1 + i / 36 * 6));   // 10 … 1e7 AS
  const who = [
    [5,  'Ponyboy — linear nas AS'],
    [3,  'Phandoryss — linear'],
    [8,  "K'Ariqua — raiz, sem teto"],
    [9,  'Orphalas — raiz, sem teto'],
    [6,  'Borb — raiz, sem teto'],
    [2,  "Chor'gorloth — satura no 150"],
    [7,  'Rhageist — basta nível 10'],
  ];

  egDraw('chart-marginal', {
    type: 'line',
    data: {
      labels: xs.map(a => '1e' + Math.log10(a).toFixed(1)),
      datasets: who.map(([oid, label], i) => ({
        label,
        data: xs.map(a => outsiderEffect(oid, a)),
        borderColor: egColor(i),
        borderWidth: 2, pointRadius: 0, tension: 0.1,
      })),
    },
    options: egBase({
      scales: {
        x: { title: { display: true, text: 'Ancient Souls investidas', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 }, maxTicksLimit: 7 },
             grid: { color: 'rgba(255,255,255,0.04)' } },
        y: { type: 'logarithmic',
             title: { display: true, text: 'multiplicador do efeito', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 } },
             grid: { color: 'rgba(255,255,255,0.04)' } },
      },
    }),
  });
}

/** 5) Os quatro modelos de custo de ancient. */
function egCostModels() {
  const xs = [];
  for (let n = 1; n <= 60; n++) xs.push(n);
  const models = [
    ['morgulis',    'Morgulis — n − 1'],
    ['triangular',  'Triangular — n(n+1)/2 − 1'],
    ['potencia',    'Potência — 0,4·n^2,5 + …'],
    ['exponencial', 'Exponencial — 2^(n+1) − 4'],
  ];

  egDraw('chart-costs', {
    type: 'line',
    data: {
      labels: xs,
      datasets: models.map(([m, label], i) => ({
        label,
        data: xs.map(n => Math.max(1, ancientCostModel(m, n))),
        borderColor: egColor(i), borderWidth: 2, pointRadius: 0, tension: 0.1,
      })),
    },
    options: egBase({
      scales: {
        x: { title: { display: true, text: 'nível', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 }, maxTicksLimit: 10 },
             grid: { color: 'rgba(255,255,255,0.04)' } },
        y: { type: 'logarithmic',
             title: { display: true, text: 'Hero Souls acumuladas', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 } },
             grid: { color: 'rgba(255,255,255,0.04)' } },
      },
    }),
  });
}

/** 6) Divisão das Hero Souls no plano atual. */
function egAllocation() {
  const ctx = document.getElementById('chart-alloc');
  if (!ctx) return;
  const rows = (lastPlan && lastPlan.ancients && lastPlan.ancients.recommendations) || [];
  const inPlan = rows.filter(r => r.in_plan && r.cost > 0);
  if (!inPlan.length) {
    chartInstances['chart-alloc']?.destroy();
    delete chartInstances['chart-alloc'];
    const parent = ctx.parentElement;
    if (parent) {
      parent.innerHTML = '<div class="empty-state" style="padding:20px;font-size:11.5px">'
        + 'Abra o Otimizador para calcular o plano — a divisão aparece aqui.</div>';
    }
    return;
  }

  const total = inPlan.reduce((sum, r) => sum + r.cost, 0) || 1;
  const sorted = inPlan.slice().sort((a, b) => b.cost - a.cost);
  const top = sorted.slice(0, 7);
  const rest = sorted.slice(7).reduce((sum, r) => sum + r.cost, 0);
  const labels = top.map(r => r.name.split(',')[0]);
  const values = top.map(r => 100 * r.cost / total);
  if (rest > 0) { labels.push('outros'); values.push(100 * rest / total); }

  egDraw('chart-alloc', {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: labels.map((_, i) => egColor(i)),
        borderColor: '#1a1d26', borderWidth: 2,
      }],
    },
    options: egBase({
      cutout: '58%',
      scales: {},
      plugins: {
        legend: { display: true, position: 'right',
                  labels: { color: '#8b909e', boxWidth: 9, boxHeight: 9,
                            font: { size: 10 }, padding: 7, usePointStyle: true } },
        tooltip: {
          backgroundColor: '#1a1d26', borderColor: 'rgba(255,255,255,0.1)',
          borderWidth: 1, titleColor: '#8b909e', bodyColor: '#e8eaf0', padding: 10,
          callbacks: { label: c => ` ${c.label}: ${c.parsed.toFixed(1)}% das Hero Souls` },
        },
      },
    }),
  });
}

/** 7) O mesmo orçamento, dividido por cada build. */
async function egBuildComparison() {
  let data = null;
  try { data = await buildComparison(); } catch (err) { data = null; }
  if (!data || !data.builds || !data.builds.length) return;

  const metrics = [
    ['Morgulis (% das HS)', b => 100 * (b.ancient_costs[16] || 0) / Math.max(1, b.total_hs)],
    ['Bubos (nível)',       b => b.ancients[18] || 0],
    ['Borb (nível)',        b => b.outsiders[6] || 0],
    ["K'Ariqua (nível)",    b => b.outsiders[8] || 0],
    ['Ponyboy (nível)',     b => b.outsiders[5] || 0],
    ['Orphalas (nível)',    b => b.outsiders[9] || 0],
  ];

  // Cada eixo tem unidade própria, então vira % da melhor build naquele eixo.
  const datasets = data.builds.map((b, i) => ({
    label: b.short + (b.experimental ? ' ·' : ''),
    data: metrics.map(([, pick]) => {
      const best = Math.max(...data.builds.map(x => pick(x)));
      return best > 0 ? 100 * pick(b) / best : 0;
    }),
    backgroundColor: egColor(i) + 'cc',
    borderColor: egColor(i),
    borderWidth: 1,
  }));

  egDraw('chart-builds', {
    type: 'bar',
    data: { labels: metrics.map(([name]) => name), datasets },
    options: egBase({
      scales: {
        x: { ticks: { color: '#555b6e', font: { size: 9 }, maxRotation: 40, minRotation: 0 },
             grid: { display: false } },
        y: { min: 0, max: 105,
             title: { display: true, text: '% da melhor build no eixo', color: '#555b6e', font: { size: 10 } },
             ticks: { color: '#555b6e', font: { size: 10 } },
             grid: { color: 'rgba(255,255,255,0.04)' } },
      },
    }),
  });
}

// ─────────────────────────────────────────────────────────────
//  Validação
// ─────────────────────────────────────────────────────────────

async function validateSave() {
  const el = document.getElementById('validation-list');
  el.innerHTML = '<div class="empty-state"><span class="spinner"></span> Validando…</div>';
  busy('btn-validate', true);

  try {
    const res = await api('/api/validate');
    el.innerHTML = res.checks.map(c => `
      <div class="validation-item">
        <div class="v-icon ${c.ok ? 'v-ok' : c.warn ? 'v-warn' : 'v-err'}">${c.ok ? '✓' : '!'}</div>
        <span style="color:${c.ok ? 'var(--text-secondary)' : 'var(--red)'}">${esc(c.label)}</span>
      </div>
    `).join('');
    toast(res.ok ? 'Save válido.' : 'A validação encontrou problemas — veja a aba Importar / Exportar.',
          res.ok ? 'success' : 'error');
  } catch (err) {
    el.innerHTML = `<div class="empty-state">${esc(err.message)}</div>`;
    toast('Falha na validação: ' + err.message, 'error');
  } finally {
    busy('btn-validate', false);
  }
}

// ─────────────────────────────────────────────────────────────
//  Importar / exportar
// ─────────────────────────────────────────────────────────────

async function importSave() {
  const encoded = document.getElementById('import-box').value.trim();
  if (!encoded) { toast('Cole o save exportado do jogo.', 'error'); return; }

  busy('btn-import', true);
  try {
    const res = await postJSON('/export/import', { encoded });
    adoptSave(res.save);
    await refreshHistory();
    document.getElementById('save-filename').textContent = 'save colado';
    document.getElementById('save-status').textContent = 'Save carregado';
    toast('Save importado.', 'success');
    switchTab('dashboard');
  } catch (err) {
    toast('Não foi possível ler esse save: ' + err.message, 'error');
  } finally {
    busy('btn-import', false);
  }
}

let encodedSave = '';

async function showClipboardModal() {
  const modal   = document.getElementById('clipboard-modal');
  const preview = document.getElementById('clipboard-preview');
  const btn     = document.getElementById('copy-btn');

  modal.classList.add('open');
  preview.textContent = 'Codificando…';
  btn.textContent = 'Copiar';
  btn.disabled = true;
  encodedSave = '';

  try {
    const res = await api('/export/clipboard');
    encodedSave = res.encoded;
    preview.textContent = encodedSave.slice(0, 260) + (encodedSave.length > 260 ? '…' : '');
    btn.disabled = false;
    btn.textContent = `Copiar (${fmt(res.length)} caracteres)`;
  } catch (err) {
    preview.textContent = err.message;
  }
}

function closeClipboardModal() {
  document.getElementById('clipboard-modal').classList.remove('open');
}

async function doCopy() {
  const btn = document.getElementById('copy-btn');
  if (!encodedSave) { toast('O save ainda não está pronto.', 'error'); return; }

  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(encodedSave);
    } else {
      const ta = document.createElement('textarea');
      ta.value = encodedSave;
      ta.style.cssText = 'position:fixed;top:-9999px;opacity:0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
    }
    btn.textContent = '✓ Copiado';
    btn.disabled = true;
    toast('Save copiado. Cole em Options → Import Save.', 'success');
    setTimeout(closeClipboardModal, 1600);
  } catch (err) {
    toast('Falha ao copiar: ' + err.message, 'error');
  }
}

async function exportSave() {
  busy('btn-export', true);
  try {
    const res = await postJSON('/export/save', {});
    toast(`Save gravado em ${res.path} (${fmt(res.length)} caracteres).`, 'success');
  } catch (err) {
    toast('Falha ao exportar: ' + err.message, 'error');
  } finally {
    busy('btn-export', false);
  }
}

// ─────────────────────────────────────────────────────────────
//  Toast
// ─────────────────────────────────────────────────────────────

function toast(msg, type) {
  const container = document.getElementById('toast-container');
  const el = document.createElement('div');
  el.className = 'toast ' + (type || 'info');
  el.textContent = msg;
  container.appendChild(el);
  requestAnimationFrame(() => el.classList.add('visible'));
  setTimeout(() => {
    el.classList.remove('visible');
    setTimeout(() => el.remove(), 300);
  }, 4200);
}

// ─────────────────────────────────────────────────────────────
//  Init
// ─────────────────────────────────────────────────────────────

function renderAll() {
  renderDashboard();
  renderHeroes();
  renderAncients();
  renderOutsiders();
  fillBuildSelect();
  renderBuildGuide();
}

document.addEventListener('DOMContentLoaded', () => {
  renderAll();
  if (!HAS_SAVE) {
    document.getElementById('save-dot').style.background = 'var(--red)';
  }
});

document.getElementById('clipboard-modal').addEventListener('click', function (e) {
  if (e.target === this) closeClipboardModal();
});

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { closeClipboardModal(); closeSidebar(); }
});
