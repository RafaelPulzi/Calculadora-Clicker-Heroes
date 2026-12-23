// ─────────────────────────────────────────────────────────────
//  Estado — injetado pelo Flask
// ─────────────────────────────────────────────────────────────

let SAVE_DATA     = window.__SAVE_DATA__ || {};
let SAVE_HISTORY  = window.__SAVE_HISTORY__ || [];
const HAS_SAVE    = Boolean(SAVE_DATA && (SAVE_DATA.heroes || []).length);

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
  if (f >= 1e15) return f.toExponential(2);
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
    if (el) el.textContent = value;
  };

  set('stat-zone',     fmt(d.zone));
  set('stat-zone-sub', 'Maior zona: ' + fmt(d.highestZone));
  set('stat-gold',     fmt(d.gold));
  set('stat-rubies',   'Rubis: ' + fmt(d.rubies));
  set('stat-hs',       fmt(d.heroSouls));
  set('stat-hs-sub',   'Gastos: ' + fmt(d.heroSoulsSpent));
  set('stat-as',       fmt(d.ancientSouls));
  set('stat-as-sub',   'Investidas: ' + fmt((d.outsiders || []).reduce((s, o) => s + (o.spentAS || 0), 0)));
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
        <img src="/static/heroes/${h.id}.png" alt="" loading="lazy"
             onerror="this.style.display='none';this.nextElementSibling.style.display='flex'">
        <div style="display:none;align-items:center;justify-content:center;width:100%;height:100%;font-size:9px;color:var(--text-muted)">#${h.id}</div>
      </div>
      <div class="hero-info">
        <div class="hero-name">${esc(h.name)}</div>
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
      <td style="font-weight:500">${esc(a.name)}</td>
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
      <td style="font-weight:500">${esc(o.name)}</td>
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

function setPlaystyle(ps, btn) {
  currentPlaystyle = ps;
  document.querySelectorAll('.playstyle-tab').forEach(t => t.classList.remove('active'));
  btn.classList.add('active');
  runOptimizer();
}

async function runOptimizer() {
  const el = document.getElementById('optimizer-results');
  el.innerHTML = '<div class="empty-state"><span class="spinner"></span> Calculando…</div>';

  try {
    const plan = await api('/api/optimize?playstyle=' + currentPlaystyle);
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
          <span class="optimizer-name" title="${esc(r.effect || '')}">${esc(r.name)}</span>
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
