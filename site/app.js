/* SQL Hero – runs SQLite (sql.js/WASM) fully in the browser. Tables are re-created from seed.sql on every load. */
let SQL, db, refDb, DATA, SEED;
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const store = {
  get: (k, d) => { try { return JSON.parse(localStorage.getItem('sqlhero.' + k)) ?? d; } catch { return d; } },
  set: (k, v) => localStorage.setItem('sqlhero.' + k, JSON.stringify(v)),
};
const solved = new Set(store.get('solved', []));

/* ---------- database ---------- */
function newDb() { const d = new SQL.Database(); d.exec(SEED); return d; }
function runSQL(d, sql) {
  const res = d.exec(sql);
  if (!res.length) return { cols: [], rows: [], empty: true };
  const r = res[res.length - 1];
  return { cols: r.columns, rows: r.values };
}
const nv = v => (typeof v === 'number' ? Math.round(v * 100) / 100 : v);
function norm(rows, ordered) {
  const r = rows.map(x => x.map(nv));
  if (!ordered) {
    const k = a => JSON.stringify(a.map(String));
    r.sort((a, b) => (k(a) < k(b) ? -1 : k(a) > k(b) ? 1 : 0));
  }
  return r;
}
function tableHTML(cols, rows, max = 200) {
  if (!cols.length) return '<div class="muted">Statement executed (no result set).</div>';
  const head = cols.map(c => `<th>${esc(c)}</th>`).join('');
  const body = rows.slice(0, max).map(r => '<tr>' + r.map(v => v === null ? '<td class="null">NULL</td>' : `<td>${esc(v)}</td>`).join('') + '</tr>').join('');
  const more = rows.length > max ? `<div class="muted">Showing ${max} of ${rows.length} rows</div>` : `<div class="muted">${rows.length} row(s)</div>`;
  return `<table><tr>${head}</tr>${body}</table>${more}`;
}

/* ---------- boot ---------- */
async function boot() {
  try {
    SQL = await initSqlJs({ locateFile: f => 'vendor/' + f });
    [DATA, SEED] = await Promise.all([fetch('data.json').then(r => r.json()), fetch('seed.sql').then(r => r.text())]);
    db = newDb(); refDb = newDb();
    const tables = DATA.schema.length, rows = DATA.schema.reduce((a, t) => a + t.rows, 0);
    setStatus(`✔ Database created fresh: ${tables} tables, ${rows} rows loaded`, 'ok');
    buildNav(); updateProgress(); route();
    window.addEventListener('hashchange', route);
  } catch (e) { setStatus('Failed to start: ' + e.message + ' (open via serve.py, not file://)', 'err'); console.error(e); }
}
function setStatus(t, cls = '') { const s = $('#dbstatus'); s.textContent = t; s.className = 'status ' + cls; }
function updateProgress() {
  const total = Object.keys(DATA.questions).length;
  $('#pbar').style.width = (100 * solved.size / total) + '%';
  $('#ptext').textContent = `${solved.size}/${total} solved`;
  buildNav();
}

/* ---------- navigation ---------- */
function buildNav() {
  const cur = location.hash || '#/home';
  const a = (href, label, cnt = '') => `<a href="${href}" class="${cur === href ? 'active' : ''}"><span>${label}</span><span class="cnt">${cnt}</span></a>`;
  let h = '<div class="sec">Start</div>' + a('#/home', '🏠 Overview') + a('#/schema', '🗂 Schema & tables') + a('#/playground', '⌨ Playground');
  h += '<div class="sec">Topics</div>';
  for (const t of DATA.topics) {
    const done = t.questions.filter(q => solved.has(q)).length;
    h += a('#/topic/' + t.id, esc(t.title.replace(/^\d+\s*·\s*/, '').trim()), t.questions.length ? `${done}/${t.questions.length}` : '📖');
  }
  $('#nav').innerHTML = h;
}
function route() {
  const h = location.hash || '#/home';
  const main = $('#main');
  buildNav();
  window.scrollTo(0, 0);
  if (h.startsWith('#/topic/')) renderTopic(DATA.topics.find(t => t.id === h.slice(8)), main);
  else if (h === '#/schema') renderSchemaPage(main);
  else if (h === '#/playground') renderPlayground(main);
  else renderHome(main);
}

function renderHome(main) {
  main.innerHTML = `<h1>Welcome to SQL Hero 🦸</h1>
  <p>Interview prep for <b>SQL / Data Engineer</b> roles: learn each topic, then practise on a live database that is
  <b>re-created and re-loaded from scratch every time this page loads</b>. Write a query, <b>Run</b> it, <b>Validate</b> it against the reference result, or reveal the answer.</p>
  <p class="muted">Dialect: SQLite. Tip: press <code>Ctrl/⌘ + Enter</code> in any editor to run. Keep the <b>🗂 Schema</b> drawer open for table relations.</p>
  <div class="home-grid">${DATA.topics.map(t => {
    const done = t.questions.filter(q => solved.has(q)).length;
    return `<a class="tile" href="#/topic/${t.id}"><b>${esc(t.title)}</b><br><small>${t.questions.length ? `${done}/${t.questions.length} solved` : 'theory + drills'}</small></a>`;
  }).join('')}</div>`;
}

/* ---------- topic page ---------- */
function renderTopic(t, main) {
  if (!t) return renderHome(main);
  const qs = t.questions.map(id => DATA.questions[id]);
  main.innerHTML = `<h1>${esc(t.title)}</h1>
    <div class="article">${marked.parse(t.theory)}</div>
    <h2>✍ Practice (${qs.length} question${qs.length === 1 ? '' : 's'})</h2>
    ${qs.length ? qs.map(questionCard).join('') : '<p class="muted">No runnable SQL checks for this topic — use the Playground and the drills below.</p>'}
    ${t.extra ? `<details class="extra" open><summary>🧠 Concepts to explain &amp; hands-on drills</summary>${marked.parse(t.extra)}</details>` : ''}`;
  qs.forEach(q => wireCard(q));
}
function questionCard(q) {
  const draft = store.get('draft.' + q.id, '');
  return `<section class="qcard ${solved.has(q.id) ? 'solved' : ''}" id="card-${q.id}">
    <div class="qhead"><span class="badge L${q.level}">Level ${q.level}</span><h3>${esc(q.id)} · ${esc(q.title)}</h3>
      <span class="tick">${solved.has(q.id) ? '✔ solved' : ''}</span></div>
    <p>${esc(q.prompt)}</p>
    <textarea class="editor" spellcheck="false" placeholder="-- write your SQL here  (Ctrl/⌘+Enter to run)">${esc(draft)}</textarea>
    <div class="btns">
      <button data-act="run">▶ Run</button><button class="ok" data-act="validate">✔ Validate</button>
      <button class="warn" data-act="answer">💡 Show answer</button><button class="ghost" data-act="schema">🗂 Schema</button>
      <button class="ghost" data-act="clear">Clear</button>
      <span class="hint">${q.ordered ? 'Row order matters here' : 'Row order is ignored'} · column names may differ</span>
    </div>
    <div class="out"></div><div class="answer" hidden></div></section>`;
}
function wireCard(q) {
  const card = $('#card-' + q.id), ta = $('.editor', card), out = $('.out', card), ans = $('.answer', card);
  ta.addEventListener('input', () => store.set('draft.' + q.id, ta.value));
  ta.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); doRun(); }
    if (e.key === 'Tab') { e.preventDefault(); const s = ta.selectionStart; ta.setRangeText('  ', s, ta.selectionEnd, 'end'); }
  });
  const doRun = () => {
    try { const r = runSQL(db, ta.value); out.innerHTML = `<div class="result"><div class="lbl">Your output</div>${tableHTML(r.cols, r.rows)}</div>`; return r; }
    catch (e) { out.innerHTML = `<div class="verdict fail">SQL error: ${esc(e.message)}</div>`; return null; }
  };
  card.addEventListener('click', e => {
    const act = e.target.dataset.act; if (!act) return;
    if (act === 'run') doRun();
    if (act === 'clear') { ta.value = ''; store.set('draft.' + q.id, ''); out.innerHTML = ''; }
    if (act === 'schema') openDrawer();
    if (act === 'copy') { ta.value = q.solution; store.set('draft.' + q.id, ta.value); ta.focus(); }
    if (act === 'answer') {
      const exp = runSQL(refDb, q.solution);
      ans.hidden = false;
      ans.innerHTML = `<div class="verdict info">Reference solution</div><pre><code>${esc(q.solution)}</code></pre>
        <button class="ghost" data-act="copy">Copy into editor</button>
        <div class="result"><div class="lbl">Expected output</div>${tableHTML(exp.cols, exp.rows)}</div>`;
    }
    if (act === 'validate') validate(q, ta.value, out, card);
  });
}
function validate(q, sql, out, card) {
  if (!sql.trim()) { out.innerHTML = '<div class="verdict info">Write a query first.</div>'; return; }
  let got;
  try { got = runSQL(db, sql); } catch (e) { out.innerHTML = `<div class="verdict fail">❌ SQL error: ${esc(e.message)}</div>`; return; }
  const exp = runSQL(refDb, q.solution);
  const g = norm(got.rows, q.ordered), x = norm(exp.rows, q.ordered);
  const yours = `<div class="result"><div class="lbl">Your output</div>${tableHTML(got.cols, got.rows, 8)}</div>`;
  const want = `<div class="result"><div class="lbl">Expected output</div>${tableHTML(exp.cols, exp.rows, 8)}</div>`;
  let msg;
  if (got.cols.length !== exp.cols.length) msg = `❌ Expected ${exp.cols.length} column(s) [${exp.cols.join(', ')}], got ${got.cols.length} [${got.cols.join(', ')}].`;
  else if (JSON.stringify(g) !== JSON.stringify(x)) msg = `❌ Output differs: expected ${x.length} row(s), got ${g.length}. Compare below.`;
  if (msg) { out.innerHTML = `<div class="verdict fail">${esc(msg)}</div>${yours}${want}`; return; }
  const names = got.cols.map(c => c.toLowerCase()).join() === exp.cols.map(c => c.toLowerCase()).join();
  out.innerHTML = `<div class="verdict pass">✅ Correct! ${names ? '' : `(column names differ from reference: ${esc(exp.cols.join(', '))})`}</div>${yours}`;
  solved.add(q.id); store.set('solved', [...solved]);
  card.classList.add('solved'); $('.tick', card).textContent = '✔ solved';
  updateProgress();
}

/* ---------- schema / ER ---------- */
const POS = {
  departments: [50, 20], employees: [50, 130], stock_prices: [50, 320], raw_users: [50, 430],
  customers: [330, 20], customer_dim: [330, 210], subscriptions: [330, 360],
  orders: [610, 20], events: [610, 170], logins: [610, 320],
  order_items: [890, 20], products: [890, 170],
};
const BW = 200, RH = 18, HD = 26;
function erSVG() {
  const T = Object.fromEntries(DATA.schema.map(t => [t.name, t]));
  const colY = (t, c) => POS[t][1] + HD + T[t].columns.findIndex(x => x.name === c) * RH + RH / 2;
  let paths = '', boxes = '';
  for (const [ft, fc, tt, tc] of DATA.relations) {
    const [ax, ] = POS[ft], [bx, ] = POS[tt], ay = colY(ft, fc), by = colY(tt, tc);
    let d, lx1, lx2;
    if (ft === tt) { d = `M${ax + BW},${ay} H${ax + BW + 24} V${by} H${ax + BW}`; lx1 = ax + BW + 4; lx2 = ax + BW + 4; }
    else if (ax === bx) { d = `M${ax},${ay} H${ax - 24} V${by} H${ax}`; lx1 = ax - 14; lx2 = ax - 14; }
    else {
      const x1 = ax > bx ? ax : ax + BW, x2 = ax > bx ? bx + BW : bx, m = (x1 + x2) / 2;
      d = `M${x1},${ay} C${m},${ay} ${m},${by} ${x2},${by}`; lx1 = x1 + (ax > bx ? -12 : 4); lx2 = x2 + (ax > bx ? 4 : -12);
    }
    paths += `<path d="${d}"/><text class="card" x="${lx1}" y="${ay - 4}">N</text><text class="card" x="${lx2}" y="${by - 4}">1</text>`;
  }
  for (const t of DATA.schema) {
    const [x, y] = POS[t.name], h = HD + t.columns.length * RH + 6;
    boxes += `<g class="tbl" data-t="${t.name}"><rect class="box" x="${x}" y="${y}" width="${BW}" height="${h}" rx="6"/>
      <rect class="hd" x="${x}" y="${y}" width="${BW}" height="${HD - 4}" rx="6"/><text class="tname" x="${x + 8}" y="${y + 16}">${t.name}</text>
      ${t.columns.map((c, i) => `<text class="${c.pk ? 'pk' : ''}" x="${x + 8}" y="${y + HD + i * RH + 13}">${c.pk ? '🔑 ' : ''}${c.name}</text>
        <text class="typ" x="${x + BW - 8}" y="${y + HD + i * RH + 13}" text-anchor="end">${c.type.toLowerCase()}</text>`).join('')}</g>`;
  }
  return `<div class="er"><svg viewBox="0 0 1120 560" width="1120" height="560" xmlns="http://www.w3.org/2000/svg">${paths}${boxes}</svg></div>`;
}
function schemaHTML() {
  const rel = DATA.relations.map(([a, b, c, d]) => `<li><code>${a}.${b}</code> → <code>${c}.${d}</code></li>`).join('');
  return `<p class="muted">N = many side (foreign key), 1 = referenced key. Click a table to preview its rows. (Relations are logical; no FK constraints are enforced.)</p>
    ${erSVG()}<div id="preview" class="result"></div>
    <h3>Tables</h3>${DATA.schema.map(t => `<div class="tdesc"><b>${t.name}</b> <span class="muted">(${t.rows} rows)</span> — ${esc(t.description)}<br>
      <code>${t.columns.map(c => c.name + ' ' + c.type).join(', ')}</code></div>`).join('')}
    <h3>Relationships</h3><ul>${rel}</ul>`;
}
function wireSchema(root) {
  root.addEventListener('click', e => {
    const g = e.target.closest('g.tbl'); if (!g) return;
    const r = runSQL(db, `SELECT * FROM ${g.dataset.t} LIMIT 8`);
    $('#preview', root).innerHTML = `<div class="lbl">${g.dataset.t} (first 8 rows)</div>` + tableHTML(r.cols, r.rows);
  });
}
function renderSchemaPage(main) { main.innerHTML = `<h1>🗂 Schema &amp; table relations</h1>${schemaHTML()}`; wireSchema(main); }
function openDrawer() { const d = $('#drawer'); $('#drawerBody').innerHTML = schemaHTML(); wireSchema($('#drawerBody')); d.classList.remove('hidden'); }

/* ---------- playground ---------- */
const SAMPLES = [
  'SELECT * FROM employees LIMIT 10;',
  'SELECT dept_id, COUNT(*) n, AVG(salary) avg_sal FROM employees GROUP BY dept_id;',
  "SELECT name, sql FROM sqlite_master WHERE type='table';",
  'EXPLAIN QUERY PLAN SELECT * FROM orders WHERE customer_id = 5;',
  'CREATE INDEX idx_orders_cust ON orders(customer_id);',
];
function renderPlayground(main) {
  main.innerHTML = `<h1>⌨ Playground</h1><p class="muted">Free SQL console on the same database. DDL/DML allowed (use ↺ Reset DB in the header to restore).</p>
   <div class="samples">${SAMPLES.map((s, i) => `<button class="ghost" data-s="${i}">${esc(s.slice(0, 38))}…</button>`).join('')}</div>
   <textarea id="pgEditor" class="editor" style="min-height:180px" spellcheck="false">${esc(store.get('pg', SAMPLES[0]))}</textarea>
   <div class="btns"><button id="pgRun">▶ Run</button><button class="ghost" id="pgSchema">🗂 Schema</button><span class="hint">Ctrl/⌘+Enter · runs all statements, shows the last result</span></div>
   <div id="pgOut"></div>`;
  const ta = $('#pgEditor'), out = $('#pgOut');
  const run = () => {
    store.set('pg', ta.value);
    try { const r = runSQL(db, ta.value); out.innerHTML = `<div class="result">${tableHTML(r.cols, r.rows, 500)}</div>`; }
    catch (e) { out.innerHTML = `<div class="verdict fail">SQL error: ${esc(e.message)}</div>`; }
  };
  $('#pgRun').onclick = run; $('#pgSchema').onclick = openDrawer;
  ta.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); run(); }
    if (e.key === 'Tab') { e.preventDefault(); ta.setRangeText('  ', ta.selectionStart, ta.selectionEnd, 'end'); }
  });
  main.querySelectorAll('[data-s]').forEach(b => b.onclick = () => { ta.value = SAMPLES[b.dataset.s]; run(); });
}

/* ---------- header buttons ---------- */
$('#btnSchema').onclick = () => $('#drawer').classList.contains('hidden') ? openDrawer() : $('#drawer').classList.add('hidden');
$('#drawerClose').onclick = () => $('#drawer').classList.add('hidden');
$('#btnReset').onclick = () => {
  if (!confirm('Drop all tables and re-create + reload the data from scratch?')) return;
  db = newDb(); setStatus('✔ Database re-created and data reloaded', 'ok'); route();
};
const closeMenu = () => { $('#nav').classList.remove('open'); $('#scrim').classList.add('hidden'); };
$('#btnMenu').onclick = () => { $('#nav').classList.toggle('open'); $('#scrim').classList.toggle('hidden'); };
$('#scrim').onclick = closeMenu;
$('#nav').addEventListener('click', e => { if (e.target.closest('a')) closeMenu(); });
boot();
