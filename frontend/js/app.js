const API = {
  suggestions: 'http://127.0.0.1:8003/suggestions',
  validate:    'http://127.0.0.1:8004/validate',
  validations: 'http://127.0.0.1:8004/validations',
  export:      'http://127.0.0.1:8004/export/xlsx',
};

let allSuggestions = [];
let allValidations = [];
let validatedIds   = new Set();

const palette = ['#00e5ff','#ff2d55','#ffe600','#a855f7','#ff8c00','#00ff9d','#ff6ec7','#39ff14'];
const companyColors = {};
let colorIdx = 0;

function getColor(id) {
  if (!companyColors[id]) companyColors[id] = palette[colorIdx++ % palette.length];
  return companyColors[id];
}

// ── RELOJ ──
function updateClock() {
  document.getElementById('sysTime').textContent = new Date().toLocaleTimeString('es-CO');
}
setInterval(updateClock, 1000);
updateClock();

// ── TOAST ──
function showToast(msg, type = 'success') {
  const t = document.getElementById('toast');
  t.className = `toast ${type} show`;
  t.textContent = (type === 'success' ? '> OK: ' : type === 'error' ? '> ERR: ' : '> ') + msg;
  setTimeout(() => t.className = 'toast', 3200);
}

// ── TABS ──
function switchTab(tab, btn) {
  document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('tabSugerencias').style.display = tab === 'sugerencias' ? 'block' : 'none';
  document.getElementById('tabValidadas').style.display   = tab === 'validadas'   ? 'block' : 'none';
  if (tab === 'validadas') renderValidadas();
}

// ── LOAD ALL ──
async function loadAll() {
  await Promise.all([loadSuggestions(), loadValidations()]);
  updateStats();
}

// ── LOAD SUGGESTIONS ──
async function loadSuggestions() {
  try {
    const res = await fetch(API.suggestions);
    if (!res.ok) throw new Error(res.status);
    const data = await res.json();
    allSuggestions = data.suggestions || [];

    document.getElementById('statEmpresas').textContent    = data.company_count ?? '--';
    document.getElementById('statClusters').textContent    = data.cluster_count ?? '--';
    document.getElementById('statSugerencias').textContent = allSuggestions.length;

    const empresas = [...new Map(allSuggestions.map(s => [s.company_id, s.company_name])).entries()];
    const sel = document.getElementById('empresaFilter');
    const cur = sel.value;
    sel.innerHTML = '<option value="">[ TODAS ]</option>';
    empresas.forEach(([id, name]) => {
      const o = document.createElement('option');
      o.value = id;
      o.textContent = (name || 'SIN NOMBRE').toUpperCase();
      sel.appendChild(o);
    });
    sel.value = cur;

    renderSugerencias();
  } catch(e) {
    document.getElementById('sugerenciasContent').innerHTML = `
      <div class="error-box">
        > ERR: NO SE PUDO CONECTAR AL SERVICIO 8003<br>
        > Verifica que suggestion_service.py está corriendo.
      </div>`;
  }
}

// ── LOAD VALIDATIONS ──
async function loadValidations() {
  try {
    const res = await fetch(API.validations);
    if (!res.ok) throw new Error();
    allValidations = await res.json();
    validatedIds = new Set(allValidations.map(v => v.suggestion_id));
  } catch { allValidations = []; }
}

// ── STATS ──
function updateStats() {
  document.getElementById('statAprobadas').textContent  = allValidations.filter(v => v.status === 'approved').length;
  document.getElementById('statRechazadas').textContent = allValidations.filter(v => v.status === 'rejected').length;
}

function getStatus(id) {
  const v = allValidations.find(v => v.suggestion_id === id);
  return v ? v.status : 'pending';
}

// ── RENDER SUGERENCIAS ──
function renderSugerencias() {
  const empresa = document.getElementById('empresaFilter').value;
  const estado  = document.getElementById('estadoFilter').value;

  const filtered = allSuggestions.filter(s =>
    (!empresa || s.company_id === empresa) &&
    (!estado  || getStatus(s.id) === estado)
  );

  document.getElementById('visibleCount').textContent = filtered.length;

  if (!filtered.length) {
    document.getElementById('sugerenciasContent').innerHTML = `
      <div class="empty">
        <div class="empty-icon">[ NULL ]</div>
        NO HAY RESULTADOS CON ESTE FILTRO
      </div>`;
    return;
  }

  const html = filtered.map((s, i) => {
    const color  = getColor(s.company_id);
    const status = getStatus(s.id);
    const statusBadge = {
      approved: '<span class="badge badge-ok">✓ APROBADA</span>',
      rejected: '<span class="badge badge-fail">✕ RECHAZADA</span>',
      pending:  '<span class="badge badge-pend">· PENDIENTE</span>',
    }[status];

    const chips = (s.support_examples || []).map(ex =>
      `<span class="chip" title="${ex}">${ex}</span>`
    ).join('');

    const disabled = validatedIds.has(s.id) ? 'disabled' : '';

    return `
      <div class="faq-card ${status}" id="card-${s.id}" style="animation-delay:${i * 0.035}s">
        <div class="card-header">
          <div class="company-id">
            <span class="company-dot" style="background:${color};box-shadow:0 0 8px ${color}"></span>
            <span style="color:${color};text-shadow:0 0 8px ${color}66">${(s.company_name || 'SIN NOMBRE').toUpperCase()}</span>
            <span>// ID:${s.company_id}</span>
          </div>
          <div class="card-badges">
            <span class="badge badge-cluster">N:${s.cluster_size}</span>
            <span class="badge badge-score">${(s.cluster_score || 0).toFixed(1)}%</span>
            ${statusBadge}
          </div>
        </div>
        <div class="card-body">
          <div class="question">> ${s.question}</div>
          <div class="answer">${s.answer}</div>
          ${chips ? `<div class="examples-label">// ejemplos del cluster:</div><div class="examples">${chips}</div>` : ''}
          <div class="card-actions">
            <button class="btn btn-approve" onclick="validar('${s.id}','approved')" ${disabled}>[ APROBAR ]</button>
            <button class="btn btn-reject"  onclick="validar('${s.id}','rejected')" ${disabled}>[ RECHAZAR ]</button>
          </div>
        </div>
      </div>`;
  }).join('');

  document.getElementById('sugerenciasContent').innerHTML = `<div class="faq-grid">${html}</div>`;
}

// ── VALIDAR ──
async function validar(id, status) {
  const reviewer = document.getElementById('reviewerInput').value.trim() || 'ANON';
  const card = document.getElementById(`card-${id}`);
  card.querySelectorAll('.btn').forEach(b => b.disabled = true);

  try {
    const res = await fetch(API.validate, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ suggestion_id: id, reviewer, status, notes: '' })
    });
    if (!res.ok) throw new Error();

    allValidations = allValidations.filter(v => v.suggestion_id !== id);
    allValidations.push({ suggestion_id: id, reviewer, status, reviewed_at: new Date().toISOString() });
    validatedIds.add(id);
    updateStats();

    card.className = `faq-card ${status}`;
    const badges = card.querySelector('.card-badges');
    badges.querySelector('.badge-ok,.badge-fail,.badge-pend')?.remove();
    badges.insertAdjacentHTML('beforeend',
      status === 'approved'
        ? '<span class="badge badge-ok">✓ APROBADA</span>'
        : '<span class="badge badge-fail">✕ RECHAZADA</span>'
    );

    showToast(status === 'approved' ? 'FAQ APROBADA' : 'FAQ RECHAZADA', status === 'approved' ? 'success' : 'error');
  } catch(e) {
    card.querySelectorAll('.btn').forEach(b => b.disabled = false);
    showToast('ERROR AL GUARDAR', 'error');
  }
}

// ── EXPORT XLSX ──
async function exportCSV() {
  showToast('GENERANDO XLSX...', 'info');
  try {
    const res = await fetch(API.export);
    if (!res.ok) throw new Error();
    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = `faqs_aprobadas_${new Date().toISOString().slice(0, 10)}.xlsx`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('XLSX DESCARGADO', 'success');
  } catch(e) {
    showToast('ERROR AL EXPORTAR XLSX', 'error');
  }
}

// ── RENDER VALIDADAS ──
function renderValidadas() {
  if (!allValidations.length) {
    document.getElementById('validadasContent').innerHTML = `
      <div class="empty"><div class="empty-icon">[ NULL ]</div>NO HAY VALIDACIONES AÚN</div>`;
    return;
  }

  const rows = allValidations.map(v => {
    const s     = allSuggestions.find(x => x.id === v.suggestion_id);
    const color = s ? getColor(s.company_id) : '#4a7a56';
    const badge = {
      approved:     '<span class="badge badge-ok">✓ OK</span>',
      rejected:     '<span class="badge badge-fail">✕ FAIL</span>',
      needs_changes:'<span class="badge badge-score">⚠ CHG</span>',
    }[v.status] || v.status;
    const fecha = new Date(v.reviewed_at).toLocaleString('es-CO', { dateStyle: 'short', timeStyle: 'short' });

    return `<tr>
      <td class="id-cell">${v.suggestion_id.slice(0, 8)}…</td>
      <td><span style="color:${color};text-shadow:0 0 6px ${color}66;font-size:11px">${s ? (s.company_name || 'SIN NOMBRE').toUpperCase() : 'N/A'}</span></td>
      <td style="font-size:11px;color:var(--text)">${s ? s.question : '—'}</td>
      <td>${badge}</td>
      <td style="color:var(--muted)">${v.reviewer.toUpperCase()}</td>
      <td style="color:var(--muted);white-space:nowrap">${fecha}</td>
    </tr>`;
  }).join('');

  document.getElementById('validadasContent').innerHTML = `
    <table class="val-table">
      <thead><tr>
        <th>ID</th><th>Empresa</th><th>Pregunta</th><th>Estado</th><th>Revisor</th><th>Fecha</th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
}

// ── INGEST ──
async function runIngest() {

  const limit     = Math.min(parseInt(document.getElementById('ingestLimit').value) || 5000, 35000);
  const sinceDays = Math.min(parseInt(document.getElementById('ingestDays').value)  || 365, 730);
  const btn       = document.getElementById('btnIngest');
  const status    = document.getElementById('pipelineStatus');

  btn.disabled = true;
  status.textContent = '> INGESTING...';
  status.style.color = 'var(--cyan)';

  try {
    const res = await fetch('http://127.0.0.1:8001/ingest', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ limit, since_days: sinceDays })
    });
    if (!res.ok) throw new Error();
    const data = await res.json();
    status.textContent = `> INGEST OK · ${data.imported_records} registros`;
    status.style.color = 'var(--green)';
    showToast(`INGEST COMPLETO · ${data.imported_records} registros`, 'success');
  } catch(e) {
    status.textContent = '> ERR: INGEST FAILED';
    status.style.color = 'var(--red)';
    showToast('ERROR EN INGEST', 'error');
  } finally {
    btn.disabled = false;
  }
}

// ── SUGGEST ──
async function runSuggest() {
  const btn    = document.getElementById('btnSuggest');
  const status = document.getElementById('pipelineStatus');

  btn.disabled = true;
  status.textContent = '> GENERANDO SUGERENCIAS...';
  status.style.color = 'var(--yellow)';

  try {
    const res = await fetch('http://127.0.0.1:8003/suggest', { method: 'POST' });
    if (!res.ok) throw new Error();
    const data = await res.json();
    status.textContent = `> SUGGEST OK · ${data.cluster_count} clusters · ${data.suggestions.length} FAQs`;
    status.style.color = 'var(--green)';
    showToast(`SUGGEST COMPLETO · ${data.suggestions.length} FAQs generadas`, 'success');
    await loadAll();
  } catch(e) {
    status.textContent = '> ERR: SUGGEST FAILED';
    status.style.color = 'var(--red)';
    showToast('ERROR EN SUGGEST', 'error');
  } finally {
    btn.disabled = false;
  }
}


// ── INIT ──
loadAll();
