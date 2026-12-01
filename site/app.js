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
  let h = '<div class="sec">Start</div>' + a('#/home', '🏠 Overview') + a('#/schema', '🗂 Schema & tables') + a('#/playground', '⌨ Playground') + a('#/mocks', '🎯 Mock interviews');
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
  else if (h === '#/mocks') renderMocks(main);
  else if (h.startsWith('#/mock/')) renderMock(DATA.mocks.find(m => m.id === h.slice(7)), main);
  else if (h === '#/playground') renderPlayground(main);
  else renderHome(main);
}

function renderHome(main) {
  main.innerHTML = `<h1>Welcome to SQL Hero 🦸</h1>
  <p>Interview prep for <b>SQL / Data Engineer</b> roles: learn each topic, then practise on a live database that is
  <b>re-created and re-loaded from scratch every time this page loads</b>. Write a query, <b>Run</b> it, <b>Validate</b> it against the reference result, or reveal the answer.</p>
  <p>Every topic goes <b>Easy → Medium → Hard → Expert</b>, includes written interview Q&amp;A, real <b>Amazon / Google / Meta / Uber / Netflix / Airbnb</b> style scenarios and pipeline (CDC, late data, reconciliation) problems. Try the <a href="#/mocks"><b>🎯 timed mock interviews</b></a> when ready.</p>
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
    ${qs.length ? levelFilter(qs) : ''}
    ${qs.length ? qs.map(questionCard).join('') : '<p class="muted">No runnable SQL checks for this topic — use the Playground and the drills below.</p>'}
    ${t.qa && t.qa.length ? `<h2>🎤 Interview Q&amp;A (${t.qa.length})</h2><p class="muted">Say your answer out loud first, then tap to reveal.</p>${t.qa.map(qaCard).join('')}` : ''}
    ${t.extra ? `<details class="extra" open><summary>🧠 Concepts to explain &amp; hands-on drills</summary>${marked.parse(t.extra)}</details>` : ''}`;
  qs.forEach(q => wireCard(q));
  wireFilter(main);
}
function levelFilter(qs) {
  const lv = [...new Set(qs.map(q => q.level))].sort();
  return `<div class="filters"><button class="chip on" data-lv="0">All</button>${lv.map(l => `<button class="chip" data-lv="${l}">${DATA.levels[l]}</button>`).join('')}</div>`;
}
function wireFilter(root) {
  root.querySelectorAll('.chip').forEach(c => c.onclick = () => {
    root.querySelectorAll('.chip').forEach(x => x.classList.toggle('on', x === c));
    root.querySelectorAll('.qcard').forEach(card => { card.hidden = c.dataset.lv !== '0' && !card.classList.contains('lv' + c.dataset.lv); });
  });
}
function qaCard(x) {
  return `<details class="qa"><summary><span class="badge QA-${x.level}">${esc(x.level)}</span> ${esc(x.q)}</summary><div class="qa-a">${esc(x.a)}</div></details>`;
}
function renderMocks(main) {
  main.innerHTML = `<h1>🎯 Mock interviews</h1><p>Curated, timed rounds that mimic a ${'50 LPA – 1 Cr (≈10 yrs)'} data-engineer loop. Pick a round, start the timer and solve without peeking.</p>
   <div class="home-grid">${DATA.mocks.map(m => {
    const done = m.ids.filter(i => solved.has(i)).length;
    return `<a class="tile" href="#/mock/${m.id}"><b>${esc(m.title)}</b><br><small>${m.minutes} min · ${m.ids.length} questions · ${esc(m.level)}<br>${done}/${m.ids.length} solved</small></a>`;
  }).join('')}</div>`;
}
let mockTimer;
function renderMock(m, main) {
  if (!m) return renderMocks(main);
  clearInterval(mockTimer);
  const qs = m.ids.map(id => DATA.questions[id]);
  main.innerHTML = `<h1>${esc(m.title)}</h1><p class="muted">${m.minutes} minutes · ${esc(m.level)} · ${qs.length} questions</p>
   <div class="timer"><span id="tm">${m.minutes}:00</span> <button id="tmGo">▶ Start timer</button> <a href="#/mocks" class="ghost">← All rounds</a></div>
   ${qs.map(questionCard).join('')}`;
  qs.forEach(q => wireCard(q));
  let left = m.minutes * 60;
  $('#tmGo').onclick = () => {
    clearInterval(mockTimer);
    mockTimer = setInterval(() => {
      left--; const el = $('#tm'); if (!el) return clearInterval(mockTimer);
      el.textContent = `${Math.floor(Math.abs(left) / 60)}:${String(Math.abs(left) % 60).padStart(2, '0')}`;
      el.classList.toggle('over', left < 0);
    }, 1000);
  };
}
function questionCard(q) {
  const draft = store.get('draft.' + q.id, '');
  return `<section class="qcard lv${q.level} ${solved.has(q.id) ? 'solved' : ''}" id="card-${q.id}">
    <div class="qhead"><span class="badge L${q.level}">${DATA.levels[q.level]}</span>${q.company ? `<span class="badge co">${esc(q.company)}</span>` : ''}<h3>${esc(q.id)} · ${esc(q.title)}</h3>
      <span class="tick">${solved.has(q.id) ? '✔ solved' : ''}</span></div>
    <p>${esc(q.prompt)}</p>
    ${q.terms && q.terms.length ? `<details class="terms"><summary>📘 Key terms &amp; abbreviations (${q.terms.length})</summary><ul>${q.terms.map(([t, f, e]) => `<li><b>${esc(t)}</b>${f === 'SQL' ? '' : ' - ' + esc(f)}: ${esc(e)}</li>`).join('')}</ul></details>` : ''}
    <textarea class="editor" spellcheck="false" placeholder="-- write your SQL here  (Ctrl/⌘+Enter to run · Ctrl+Space = suggestions)">${esc(draft)}</textarea>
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
  attachAC(ta);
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


/* ---------- autocomplete (tables, columns, keywords from the live schema) ---------- */
const KW = ('SELECT FROM WHERE GROUP BY ORDER HAVING LIMIT OFFSET JOIN LEFT RIGHT INNER OUTER FULL CROSS ON USING AS AND OR NOT IN EXISTS BETWEEN LIKE IS NULL ' +
  'CASE WHEN THEN ELSE END DISTINCT UNION ALL INTERSECT EXCEPT WITH RECURSIVE OVER PARTITION ROWS RANGE UNBOUNDED PRECEDING FOLLOWING CURRENT ROW ' +
  'COUNT SUM AVG MIN MAX ROW_NUMBER RANK DENSE_RANK LAG LEAD NTILE FIRST_VALUE LAST_VALUE COALESCE NULLIF CAST DATE STRFTIME JULIANDAY SUBSTR ROUND ABS ' +
  'UPPER LOWER LENGTH REPLACE INSERT INTO VALUES UPDATE SET DELETE CREATE TABLE INDEX DROP ASC DESC').split(' ');
let acBox, acItems = [], acSel = 0, acTa = null, acStart = 0;
function acModel() {
  if (!acModel.m) acModel.m = Object.fromEntries(DATA.schema.map(t => [t.name.toLowerCase(), t]));
  return acModel.m;
}
function acSuggest(ta, force) {
  const text = ta.value, pos = ta.selectionStart, before = text.slice(0, pos);
  const m = before.match(/([A-Za-z_][\w]*)\.([\w]*)$/), w = before.match(/[A-Za-z_][\w]*$/);
  const T = acModel(), out = [];
  const aliases = {};
  for (const x of text.matchAll(/\b(?:from|join)\s+([A-Za-z_]\w*)(?:\s+(?:as\s+)?([A-Za-z_]\w*))?/gi)) {
    const t = x[1].toLowerCase(); if (!T[t]) continue;
    aliases[t] = t; if (x[2] && !KW.includes(x[2].toUpperCase())) aliases[x[2].toLowerCase()] = t;
  }
  if (m) {
    const t = T[aliases[m[1].toLowerCase()] || m[1].toLowerCase()]; if (!t) return null;
    const p = m[2].toLowerCase(); acStart = pos - m[2].length;
    for (const c of t.columns) if (c.name.toLowerCase().startsWith(p)) out.push({ v: c.name, k: 'col', d: c.type.toLowerCase() + (c.pk ? ' · pk' : '') });
    return out;
  }
  const p = w ? w[0].toLowerCase() : '';
  if (!p && !force) return null;
  acStart = pos - p.length;
  const used = Object.values(aliases);
  for (const t of DATA.schema) if (t.name.toLowerCase().startsWith(p)) out.push({ v: t.name, k: 'table', d: `${t.columns.length} cols` });
  const seen = new Set();
  const cols = [...used, ...DATA.schema.map(t => t.name.toLowerCase())];
  for (const tn of cols) for (const c of T[tn].columns) {
    if (!c.name.toLowerCase().startsWith(p) || seen.has(c.name + tn)) continue;
    seen.add(c.name + tn); out.push({ v: c.name, k: 'col', d: tn, pri: used.includes(tn) ? 0 : 1 });
  }
  const kws = KW.filter(k => k.toLowerCase().startsWith(p) && k.toLowerCase() !== p).map(k => ({ v: k, k: 'kw', d: '' }));
  const cs = out.filter(o => o.k === 'col').sort((a, b) => a.pri - b.pri), ts = out.filter(o => o.k === 'table');
  const uniq = []; const sv = new Set();
  for (const o of [...(used.length ? cs : ts), ...(used.length ? ts : cs), ...kws]) { const key = o.k + o.v + (o.d || ''); if (!sv.has(key)) { sv.add(key); uniq.push(o); } }
  return uniq.filter(o => !(o.v.toLowerCase() === p));
}
function acClose() { if (acBox) acBox.hidden = true; acTa = null; }
function acRender(ta) {
  if (!acBox) {
    acBox = document.createElement('div'); acBox.id = 'acbox'; document.body.appendChild(acBox);
    acBox.addEventListener('mousedown', e => {
      e.preventDefault(); const li = e.target.closest('[data-i]'); if (li) acAccept(+li.dataset.i);
    });
  }
  acBox.innerHTML = acItems.slice(0, 12).map((o, i) =>
    `<div data-i="${i}" class="${i === acSel ? 'sel' : ''}"><span class="k ${o.k}">${o.k === 'table' ? 'T' : o.k === 'col' ? 'C' : 'K'}</span><b>${esc(o.v)}</b><small>${esc(o.d)}</small></div>`).join('');
  const r = ta.getBoundingClientRect(), W = Math.min(300, window.innerWidth - 16);
  acBox.style.width = W + 'px';
  acBox.style.left = Math.max(8, Math.min(r.left + 12, window.innerWidth - W - 8)) + 'px';
  const below = r.bottom + 4, h = Math.min(acItems.length, 12) * 30 + 6;
  acBox.style.top = (below + h > window.innerHeight ? Math.max(8, r.bottom - h - 8) : below) + 'px';
  acBox.hidden = false;
}
function acAccept(i) {
  const o = acItems[i], ta = acTa; if (!o || !ta) return;
  const end = ta.selectionStart;
  ta.setRangeText(o.v, acStart, end, 'end'); ta.dispatchEvent(new Event('input')); acClose(); ta.focus();
}
function attachAC(ta) {
  const update = force => {
    const r = acSuggest(ta, force);
    if (!r || !r.length) return acClose();
    acTa = ta; acItems = r; acSel = 0; acRender(ta);
  };
  ta.addEventListener('input', e => { if (e.inputType && e.inputType.startsWith('delete') && !/\.$/.test(ta.value.slice(0, ta.selectionStart))) return acClose(); update(false); });
  ta.addEventListener('blur', () => setTimeout(acClose, 120));
  ta.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.code === 'Space') { e.preventDefault(); return update(true); }
    if (!acBox || acBox.hidden || acTa !== ta) return;
    const n = Math.min(acItems.length, 12);
    if (e.key === 'ArrowDown') { e.preventDefault(); acSel = (acSel + 1) % n; acRender(ta); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); acSel = (acSel - 1 + n) % n; acRender(ta); }
    else if (e.key === 'Enter' && !e.ctrlKey && !e.metaKey || e.key === 'Tab') { e.preventDefault(); e.stopImmediatePropagation(); acAccept(acSel); }
    else if (e.key === 'Escape') acClose();
  });
  ta.addEventListener('scroll', acClose);
}

/* ---------- schema / ER ---------- */
const POS = {
  departments: [50, 20], employees: [50, 130], stock_prices: [50, 320], raw_users: [50, 430],
  customers: [330, 20], customer_dim: [330, 210], subscriptions: [330, 360],
  orders: [610, 20], events: [610, 170], logins: [610, 320],
  order_items: [890, 20], products: [890, 170],
};
const BW = 200, RH = 18, HD = 26;
const AUTO = ['users_ride', 'trips', 'ads', 'ad_events', 'titles', 'watch_history', 'listings', 'bookings', 'payments', 'product_reviews',
  'categories', 'friend_requests', 'friends', 'inventory_moves', 'cdc_log', 'daily_metrics', 'user_activity', 'raw_orders_load'];
function layoutExtra() {
  const xs = [50, 330, 610, 890], ys = xs.map(() => 600);
  for (const n of AUTO) {
    const t = DATA.schema.find(x => x.name === n); if (!t || POS[n]) continue;
    const i = ys.indexOf(Math.min(...ys));
    POS[n] = [xs[i], ys[i]]; ys[i] += HD + t.columns.length * RH + 30;
  }
  return Math.max(560, ...ys) + 10;
}
function erSVG() {
  const H = layoutExtra();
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
  return `<div class="er"><svg viewBox="0 0 1120 ${H}" width="1120" height="${H}" xmlns="http://www.w3.org/2000/svg">${paths}${boxes}</svg></div>`;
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
  attachAC(ta);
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
