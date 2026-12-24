(() => {
"use strict";
const D = window.DATA, $ = id => document.getElementById(id);
if (!D) { $("wait").hidden = false; return; }
$("app").hidden = false;

const BLUE = "#257de0", ORANGE = "#f47230", GREEN = "#00b894", INK = "#191919", MUTED = "#666", COLORS = [BLUE, ORANGE, GREEN, INK];
const S = D.skills, no = Object.fromEntries(S.map((s, i) => [s, i]));
const f0 = n => n.toLocaleString("en-GB"), f1 = n => n.toFixed(1), month = ym => new Date(ym + "-15").toLocaleDateString("en-GB", {month: "long", year: "numeric"});
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const GROUPS = {language: "Languages", data: "Data engineering", analytics: "Analytics", database: "Databases", cloud: "Cloud", devops: "DevOps", ai: "AI", framework: "Frameworks", business: "Business systems"};

// Jobs open now come in their own file with their own numbering
const O = window.OPEN, open = O ? O.jobs.map(j => [O.roles[j[0]], j[1], j[2], ...j.slice(3).map(i => no[O.skills[i]])]) : [];
const recent = D.jobs_12m.map(j => [D.roles[j[0]], ...j.slice(1)]);

const state = {role: D.roles.includes("Data Engineer") ? "Data Engineer" : D.roles[0], have: new Set(["Python", "SQL"].map(s => no[s])), lines: []};
const chosen = jobs => {
  const level = $("level").value, lang = $("lang").value;
  return jobs.filter(j => (state.role === "All tech" || j[0] === state.role) && (lang === "any" || j[1]) &&
    (level === "any" || (level === "junior" ? j[2] === 1 : j[2] !== 2)));
};
// The same rule as next_skills() in src/compass/export.py
function count(jobs, have, need) {
  let match = 0; const gain = new Map();
  for (const j of jobs) {
    let known = 0; const n = j.length - 3;
    for (let i = 3; i < j.length; i++) if (have.has(j[i])) known++;
    if (known >= need * n - 1e-9) match++;
    else if (known + 1 >= need * n - 1e-9) for (let i = 3; i < j.length; i++) if (!have.has(j[i])) gain.set(j[i], (gain.get(j[i]) || 0) + 1);
  }
  return [match, gain];
}
function demand(jobs) { const c = new Map(); for (const j of jobs) for (let i = 3; i < j.length; i++) c.set(j[i], (c.get(j[i]) || 0) + 1); return c; }

function drawPicker() {
  const jobs = chosen(recent), need = +$("need").value, wanted = demand(jobs), order = [...wanted].sort((a, b) => b[1] - a[1] || a[0] - b[0]).map(x => x[0]);
  const show = new Set([...order.slice(0, 34), ...state.have]), box = $("chips"); box.replaceChildren();
  for (const [key, title] of Object.entries(GROUPS)) {
    const list = [...show].filter(i => D.category[i] === key).sort((a, b) => (wanted.get(b) || 0) - (wanted.get(a) || 0));
    if (!list.length) continue;
    box.append(el("p", {className: "group", textContent: title}), el("div", {className: "chips"}, ...list.map(i => {
      const b = el("button", {className: "chip", type: "button", textContent: S[i], onclick: () => toggle(i)});
      b.setAttribute("aria-pressed", state.have.has(i)); return b;
    })));
  }
  $("more").replaceChildren(el("option", {textContent: "Choose a skill", value: ""}),
    ...S.map((s, i) => [s, i]).filter(([, i]) => !show.has(i) && D.category[i] !== "practice").sort((a, b) => a[0].localeCompare(b[0])).map(([s, i]) => el("option", {value: i, textContent: s})));

  const [match, gain] = count(jobs, state.have, need), total = jobs.length;
  if (total < 20) {
    $("match").textContent = "–"; $("matchtext").textContent = `Only ${total} jobs fit these choices. That is too few to say anything. Widen the choices above.`;
    $("route").replaceChildren(); $("routenote").textContent = ""; $("single").textContent = ""; return;
  }
  $("match").textContent = Math.round(100 * match / total) + "%";
  const now = chosen(open);
  $("matchtext").textContent = `${f0(match)} of ${f0(total)} jobs from the last 12 months` + (O && now.length ? `, and ${f0(count(now, state.have, need)[0])} of the ${f0(now.length)} open on ${new Date(O.as_of).toLocaleDateString("en-GB", {day: "numeric", month: "long", year: "numeric"})}.` : ".");

  // The route: take the skill that opens most jobs, add it, look again. When no single skill opens a job, take the most wanted one.
  const have = new Set(state.have), steps = []; let at = match, g = gain;
  for (let k = 0; k < 5; k++) {
    const next = [...(g.size ? g : new Map([...wanted].filter(([i]) => !have.has(i))))].sort((a, b) => b[1] - a[1] || (wanted.get(b[0]) || 0) - (wanted.get(a[0]) || 0) || a[0] - b[0])[0];
    if (!next) break;
    have.add(next[0]); const [m, g2] = count(jobs, have, need);
    steps.push([next[0], at, m]); at = m; g = g2;
  }
  $("routenote").textContent = steps.length ? "The skill that opens the most new jobs, then the best one after that, and so on. Click one when you have it." : "You already have every skill these ads name.";
  $("route").replaceChildren(...steps.map(([i, a, b]) => {
    const old = el("i"), add = el("i"); old.style.width = 100 * a / total + "%"; add.style.width = 100 * (b - a) / total + "%";
    return el("li", {}, el("button", {type: "button", textContent: S[i], onclick: () => toggle(i)}), el("div", {className: "track"}, old, add),
      el("span", {className: "num", textContent: `${Math.round(100 * b / total)}%  (+${f0(b - a)})`}));
  }));
  const first = [...gain].sort((a, b) => b[1] - a[1]).slice(0, 4);
  $("single").textContent = first.length > 1 ? "On their own, today: " + first.map(([i, n]) => `${S[i]} +${n}`).join(", ") + " jobs." : "";
}
function toggle(i) { state.have.has(i) ? state.have.delete(i) : state.have.add(i); drawPicker(); drawMap(); }

const grid = {color: "#eee"}, tick = {color: MUTED, font: {size: 13}};
Chart.defaults.font.family = 'system-ui,-apple-system,"Segoe UI",sans-serif';
const charts = {};
function lineChart(id, legend, labels, sets) {
  charts[id]?.destroy();
  $(legend).replaceChildren(...sets.map((s, k) => { const i = el("i"); i.style.background = COLORS[k]; return el("span", {}, i, s.name); }));
  charts[id] = new Chart($(id), {type: "line", data: {labels, datasets: sets.map((s, k) => ({label: s.name, data: s.data, borderColor: COLORS[k], backgroundColor: COLORS[k], borderWidth: 2, pointRadius: 0, pointHoverRadius: 5, tension: .2}))},
    options: {responsive: true, maintainAspectRatio: false, animation: false, interaction: {mode: "index", intersect: false},
      plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => ` ${c.dataset.label}: ${f1(c.parsed.y)}%`}}},
      scales: {x: {grid: {display: false}, ticks: {...tick, maxRotation: 0, autoSkip: true, maxTicksLimit: 8}}, y: {beginAtZero: true, grid, border: {display: false}, ticks: {...tick, callback: v => v + "%"}}}}});
}
const rolling = a => a.map((_, i) => i < 3 ? null : (a[i] + a[i - 1] + a[i - 2] + a[i - 3]) / 4);

function drawTrend(reset) {
  const role = state.role, T = D.trend[role] || {}, rows = D.change.filter(r => r[0] === role), long = D.quarters.length > 8;
  const base = r => r[6] ?? r[5];
  if (reset) {
    const move = rows.filter(r => T[r[1]] && base(r) != null && D.category[r[1]] !== "practice" && Math.max(r[4], base(r)) >= 3).sort((a, b) => (b[4] - base(b)) - (a[4] - base(a)));
            // A short history has nothing to compare with. Then show the four most wanted skills
    const start = move.length ? [...move.slice(0, 2), ...move.slice(-2)] : rows.filter(r => T[r[1]] && D.category[r[1]] !== "practice").slice(0, 4);
    state.lines = [...new Set(start.map(r => r[1]))];
  }
  $("trendnote").textContent = `Share of ${role === "All tech" ? "tech" : role} jobs that name each skill` + (long ? ", as an average of four quarters." : ", by quarter.");
  const names = Object.keys(T).map(Number).sort((a, b) => S[a].localeCompare(S[b]));
  $("lines").replaceChildren(...[0, 1, 2, 3].map(k => {
    const s = el("select", {onchange: e => { state.lines[k] = +e.target.value; drawTrend(false); }}, ...names.map(i => el("option", {value: i, textContent: S[i]})));
    s.value = state.lines[k] ?? names[k]; return el("label", {}, `Line ${k + 1}`, s);
  }));
  const from = long ? 3 : 0;
  lineChart("trend", "trendlegend", D.quarters.slice(from), state.lines.filter(i => T[i]).map(i => ({name: S[i], data: (long ? rolling(T[i]) : T[i]).slice(from)})));
  const has19 = rows.some(r => r[6] != null), hasPrev = rows.some(r => r[5] != null);
  const top = rows.filter(r => D.category[r[1]] !== "practice").slice(0, 10);
  $("changehead").textContent = `Ten most wanted, ${role === "All tech" ? "all tech jobs" : role + " jobs"}`;
  $("change").replaceChildren(el("tr", {}, ...["Skill", has19 && "2019", hasPrev && "Year before", "Last 12 months"].filter(Boolean).map(t => el("th", {textContent: t}))),
    ...top.map(r => el("tr", {}, ...[S[r[1]], has19 && f1(r[6]) + "%", hasPrev && f1(r[5]) + "%",
      f1(r[4]) + "%" + (hasPrev && Math.abs(r[4] - r[5]) > r[7] ? (r[4] > r[5] ? " ▲" : " ▼") : "")].filter(Boolean).map(t => el("td", {textContent: t})))));
  $("changenote").textContent = rows.length ? `From ${f0(rows[0][3])} jobs in the last 12 months.` + (hasPrev ? " ▲ and ▼ mark changes in a year that are larger than chance." : "") : "";
}

function drawAI() {
  const q = {}; for (const [scope, m, ...n] of D.ai) if (scope === "Tech jobs") { const k = m.slice(0, 4) + " Q" + Math.ceil(+m.slice(5) / 3); q[k] = (q[k] || [0, 0, 0, 0, 0]).map((v, i) => v + n[i]); }
  const labels = Object.keys(q), pick = i => labels.map(k => 100 * q[k][i] / q[k][0]);
  lineChart("ai", "ailegend", labels, [{name: "Mention AI", data: pick(1)}, {name: "Name an AI skill", data: pick(3)}, {name: "AI in the headline", data: pick(4)}]);
  const last = labels.at(-1), [jobs, m, , asks] = q[last], a = 100 * m / jobs, b = 100 * asks / jobs;
  $("aihead").textContent = `AI is in ${Math.round(a)}% of tech ads, but fewer ask you to know it`;
  $("aitext").textContent = `In ${last}, ${f1(a)}% of tech jobs mentioned AI. ${f1(b)}% named an AI skill, such as machine learning, PyTorch or RAG. The rest is about the company, its product or tools that everyone uses.`;
  const F = D.ai_field.slice(0, 12), EN = {"Data/IT": "IT", "Kultur, media, design": "Culture, media, design", "Transport, distribution, lager": "Transport, warehouses", "Naturvetenskap": "Science", "Administration, ekonomi, juridik": "Office, finance, law", "Yrken med teknisk inriktning": "Engineering", "Chefer och verksamhetsledare": "Managers", "Försäljning, inköp, marknadsföring": "Sales, marketing", "Pedagogik": "Education", "Säkerhet och bevakning": "Security guards", "Industriell tillverkning": "Manufacturing", "Hantverk": "Crafts", "Naturbruk": "Farming, forestry", "Installation, drift, underhåll": "Installation, repair", "Kropps- och skönhetsvård": "Beauty care", "Bygg och anläggning": "Construction", "Hälso- och sjukvård": "Health care", "Yrken med social inriktning": "Social care", "Sanering och renhållning": "Cleaning", "Hotell, restaurang, storhushåll": "Hotels, restaurants"};
  $("fieldhead").textContent = `Jobs that mention AI, by trade, ${D.to.slice(0, 4)}`;
  charts.field?.destroy();
  charts.field = new Chart($("field"), {type: "bar", data: {labels: F.map(r => EN[r[0]] || r[0]), datasets: [
    {label: "About the job or the company", data: F.map(r => 100 * (r[2] - r[3]) / r[1]), backgroundColor: BLUE, borderWidth: {right: 2}, borderColor: "#fff"},
    {label: "Only about recruiting", data: F.map(r => 100 * r[3] / r[1]), backgroundColor: ORANGE}]},
    options: {indexAxis: "y", responsive: true, maintainAspectRatio: false, animation: false, interaction: {mode: "index", axis: "y", intersect: false}, plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => ` ${c.dataset.label}: ${f1(c.parsed.x)}%`}}},
      scales: {x: {stacked: true, grid, border: {display: false}, ticks: {...tick, callback: v => v + "%"}}, y: {stacked: true, grid: {display: false}, ticks: {...tick, color: INK}}}, barPercentage: .75}});
}

// Skill map: a small spring layout, always from the same start so the picture stays put
const M = (() => {
  const all = D.change.filter(r => r[0] === "All tech" && D.category[r[1]] !== "practice"), nodes = all.slice(0, 46).map(r => ({i: r[1], n: r[2]})), at = new Map(nodes.map((n, k) => [n.i, k]));
  const cand = D.pairs.filter(p => at.has(p[0]) && at.has(p[1]) && p[3] >= 1.6), deg = {}, links = [];
  for (const p of [...cand].sort((a, b) => b[2] * Math.log(b[3]) - a[2] * Math.log(a[3]))) {
    if ((deg[p[0]] || 0) >= 4 && (deg[p[1]] || 0) >= 4) continue;
    if (links.length >= 95) break;
    deg[p[0]] = (deg[p[0]] || 0) + 1; deg[p[1]] = (deg[p[1]] || 0) + 1; links.push({a: at.get(p[0]), b: at.get(p[1]), w: p[3]});
  }
  const max = Math.max(...nodes.map(n => n.n));
  const linked = new Set(links.flatMap(l => [l.a, l.b])), kept = nodes.filter((_, k) => linked.has(k)), place = new Map(kept.map((n, k) => [nodes.indexOf(n), k]));
  for (const l of links) { l.a = place.get(l.a); l.b = place.get(l.b); }
  nodes.splice(0, nodes.length, ...kept);
  nodes.forEach((n, k) => { const t = k * 2.399963, r = 26 * Math.sqrt(k + 1); n.x = 410 + r * Math.cos(t); n.y = 280 + r * .7 * Math.sin(t); n.r = 5 + 15 * Math.sqrt(n.n / max); });
  for (let step = 0; step < 500; step++) {
    const heat = 1 - step / 500;
    for (const n of nodes) { n.fx = (410 - n.x) * .016; n.fy = (280 - n.y) * .034; }
    for (let a = 0; a < nodes.length; a++) for (let b = a + 1; b < nodes.length; b++) {
      const p = nodes[a], q = nodes[b]; let dx = p.x - q.x, dy = (p.y - q.y) * 1.5; const d2 = dx * dx + dy * dy + 1, f = 1700 / d2;
      p.fx += dx * f * .05; p.fy += dy * f * .05; q.fx -= dx * f * .05; q.fy -= dy * f * .05;
    }
    for (const l of links) { const p = nodes[l.a], q = nodes[l.b], dx = q.x - p.x, dy = q.y - p.y, d = Math.hypot(dx, dy) || 1, f = (d - 70) * .02; p.fx += dx / d * f; p.fy += dy / d * f; q.fx -= dx / d * f; q.fy -= dy / d * f; }
    for (const n of nodes) { n.x = Math.min(760, Math.max(60, n.x + n.fx * 4 * heat)); n.y = Math.min(515, Math.max(24, n.y + n.fy * 4 * heat)); }
  }
  return {nodes, links};
})();
let focus = null;
function drawMap() {
  const NS = "http://www.w3.org/2000/svg", svg = $("map"), make = (t, a) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); return e; };
  svg.replaceChildren();
  const near = new Set(); if (focus != null) { near.add(focus); for (const l of M.links) { if (l.a === focus) near.add(l.b); if (l.b === focus) near.add(l.a); } }
  for (const l of M.links) { const p = M.nodes[l.a], q = M.nodes[l.b], on = focus == null || l.a === focus || l.b === focus; svg.append(make("line", {x1: p.x, y1: p.y, x2: q.x, y2: q.y, stroke: on && focus != null ? INK : "#c3c8cf", "stroke-width": Math.min(4, .6 + l.w * .35), class: on ? "" : "off"})); }
  M.nodes.forEach((n, k) => {
    const g = make("g", {class: focus == null || near.has(k) ? "" : "off", tabindex: 0, role: "button", "aria-label": S[n.i]});
    const c = make("circle", {cx: n.x, cy: n.y, r: n.r, fill: state.have.has(n.i) ? BLUE : "#9aa3ad", stroke: "#fff", "stroke-width": 2}), t = make("text", {x: n.x, y: n.y + n.r + 13, "text-anchor": "middle"});
    t.textContent = S[n.i]; g.append(c, t); const go = () => { focus = focus === k ? null : k; drawMap(); }; g.onclick = go; g.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } }; svg.append(g);
  });
  const side = $("mapside"); side.replaceChildren();
  if (focus == null) { side.append(el("p", {className: "note", textContent: "Blue dots are the skills you picked at the top. Grey dots are the rest."})); return; }
  const me = M.nodes[focus].i, rows = D.pairs.filter(p => p[0] === me || p[1] === me).sort((a, b) => b[3] - a[3]).slice(0, 10);
  side.append(el("h3", {textContent: `Often together with ${S[me]}`}), el("table", {}, el("tr", {}, el("th", {textContent: "Skill"}), el("th", {textContent: "Times chance"}), el("th", {textContent: "Jobs"})),
    ...rows.map(p => el("tr", {}, el("td", {textContent: S[p[0] === me ? p[1] : p[0]]}), el("td", {textContent: f1(p[3])}), el("td", {textContent: f0(p[2])})))));
}

$("intro").textContent = `Pick the skills you have. See how many tech jobs you match, and which skill opens the most new ones. Built from ${f0(D.ads)} job ads in Sweden, ${month(D.from)} to ${month(D.to)}.`;
$("method").textContent = `Skills are found by rules in the ad text, in Swedish and English. The same ad posted again within 60 days counts once, which turns ${f0(D.ads)} ads into ${f0(D.jobs)} jobs, ${f0(D.tech_jobs)} of them in tech. "Jobs I match" uses ads that name at least two skills, and treats every named skill as equally important, because ads rarely say which ones are a must. Methods such as Scrum and GDPR do not count as skills there. A match says nothing about experience or language.`;
$("role").append(...["All tech", ...D.roles].map(r => el("option", {value: r, textContent: r}))); $("role").value = state.role;
$("role").onchange = e => { state.role = e.target.value; drawPicker(); drawTrend(true); };
for (const id of ["level", "lang", "need"]) $(id).onchange = drawPicker;
$("more").onchange = e => { if (e.target.value) toggle(+e.target.value); };
drawPicker(); drawTrend(true); drawAI(); drawMap();
})();
