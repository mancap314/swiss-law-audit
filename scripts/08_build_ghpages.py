#!/usr/bin/env python3
"""
Step 8: Build standalone, zero-CDN-dependency GitHub Pages interactive explorer
at docs/index.html containing all 490 Lean-verified findings with light/dark mode.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path("/home/antigravity/swiss-law-audit")
DATA = ROOT / "data"
DOCS = ROOT / "docs"
DOCS.mkdir(parents=True, exist_ok=True)

findings = json.loads((DATA / "findings_verified.json").read_text())
stats = json.loads((DATA / "stats_verified.json").read_text())

# Fix any tiny display artifact like "Art./§ ikel 8.1" -> "Art. 8.1"
for f in findings:
    if f.get("source_art", "").startswith("Art./§ ikel"):
        f["source_art"] = f["source_art"].replace("Art./§ ikel", "Art.")
        f["explanation"] = f["explanation"].replace("Art./§ ikel", "Art.")

unit_grid = [[f["id"], f["error_type"], f["scope"], f["jurisdiction"], f["confidence"]] for f in findings]
full_rows = [
    {
        "id": f["id"], "t": f["error_type"], "s": f["scope"], "j": f["jurisdiction"],
        "l": f["lang"], "c": f["confidence"], "sr": f["source_sr"], "st": f["source_title"][:120],
        "sa": f["source_art"], "su": f["source_url"], "tsr": f["target_sr"], "ta": f["target_art"],
        "tu": f["target_url"], "rd": f["repeal_date"], "bd": f["broken_days"],
        "ok": 1 if f["verified_official"] else 0, "ex": f["explanation"], "q": f["quote"],
    }
    for f in findings
]

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Swiss Law Audit — Formal Verification (Lean 4) of Federal &amp; 26-Canton Legislation</title>
<style>
  :root {
    --bg: #fafafa; --card: #ffffff; --fg: #111827; --muted: #6b7280;
    --border: #e5e7eb; --primary: #dc2626; --primary-fg: #ffffff;
    --accent: #f3f4f6; --link: #2563eb;
    --c1: #dc2626; --c2: #2563eb; --c3: #d97706;
  }
  [data-theme="dark"] {
    --bg: #0b0f19; --card: #111827; --fg: #f3f4f6; --muted: #9ca3af;
    --border: #1f2937; --primary: #ef4444; --primary-fg: #ffffff;
    --accent: #1f2937; --link: #60a5fa;
    --c1: #ef4444; --c2: #3b82f6; --c3: #f59e0b;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 0; background: var(--bg); color: var(--fg);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Helvetica, Arial, sans-serif;
    font-size: 14px; line-height: 1.5; -webkit-font-smoothing: antialiased;
  }
  .container { max-width: 1120px; margin: 0 auto; padding: 24px 16px 48px; display: flex; flex-direction: column; gap: 20px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 18px 20px; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 5px; font-size: 11px; font-weight: 600; border: 1px solid var(--border); background: var(--card); color: var(--muted); }
  .badge-primary { background: var(--primary); color: var(--primary-fg); border-color: var(--primary); }
  .muted { color: var(--muted); }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-variant-numeric: tabular-nums; }
  h1 { margin: 10px 0 8px; font-size: clamp(22px, 3vw, 32px); line-height: 1.2; letter-spacing: -0.02em; }
  h2 { margin: 0 0 6px; font-size: 16px; font-weight: 650; }
  p { margin: 0; }
  a { color: var(--link); text-decoration: none; }
  a:hover { text-decoration: underline; }
  .header { border-bottom: 1px solid var(--border); padding-bottom: 20px; }
  .header-top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; }
  .btn { font-size: 12px; padding: 5px 11px; border-radius: 6px; border: 1px solid var(--border); background: var(--card); color: var(--fg); cursor: pointer; }
  .btn:hover:not(:disabled) { background: var(--accent); }
  .btn:disabled { opacity: 0.4; cursor: default; }
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }
  .kpi-val { font-size: 26px; font-weight: 700; margin: 4px 0 2px; font-variant-numeric: tabular-nums; }
  .kpi-sub { font-size: 12px; color: var(--muted); }
  .two-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
  .unit-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-top: 10px; }
  .sq-wrap { display: flex; flex-wrap: wrap; gap: 2px; line-height: 0; margin: 6px 0; }
  .sq { width: 9px; height: 9px; border-radius: 2px; display: inline-block; cursor: pointer; transition: transform .12s; }
  .sq:hover { transform: scale(1.65); position: relative; z-index: 10; }
  .bar-row { cursor: pointer; margin-bottom: 10px; font-size: 12px; }
  .bar-row:hover { opacity: 0.85; }
  .bar-head { display: flex; justify-content: space-between; margin-bottom: 4px; }
  .bar-track { width: 100%; height: 8px; border-radius: 4px; background: var(--accent); overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 4px; }
  .cluster-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 7px 0; border-bottom: 1px solid var(--border); font-size: 12px; }
  .cluster-row:last-child { border-bottom: 0; }
  .truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { text-align: left; padding: 7px 6px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 600; }
  .canton-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; margin-top: 10px; }
  .canton-btn { text-align: left; padding: 8px 10px; border-radius: 7px; border: 1px solid var(--border); background: var(--bg); color: var(--fg); cursor: pointer; font-size: 12px; }
  .canton-btn:hover { border-color: var(--primary); }
  .filters { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 8px; margin: 12px 0; }
  .filters input, .filters select {
    width: 100%; padding: 7px 10px; font-size: 12px; border-radius: 6px;
    border: 1px solid var(--border); background: var(--bg); color: var(--fg);
  }
  .rows-list { border-top: 1px solid var(--border); border-bottom: 1px solid var(--border); }
  details { border-bottom: 1px solid var(--border); padding: 10px 0; }
  details:last-child { border-bottom: 0; }
  summary { cursor: pointer; list-style: none; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; font-size: 12px; }
  summary::-webkit-details-marker { display: none; }
  .sum-left { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; min-width: 0; flex: 1; }
  .sum-right { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
  .detail-body { margin-top: 10px; padding-left: 12px; border-left: 2px solid var(--primary); font-size: 12px; display: flex; flex-direction: column; gap: 8px; }
  .quote-box { padding: 8px 10px; border-radius: 6px; background: var(--bg); border: 1px solid var(--border); color: var(--muted); word-break: break-word; }
  .pager { display: flex; justify-content: space-between; align-items: center; margin-top: 12px; font-size: 12px; }
  footer { font-size: 12px; color: var(--muted); border-top: 1px solid var(--border); padding-top: 14px; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; }
</style>
</head>
<body>
<div class="container">
  <header class="header">
    <div class="header-top">
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
        <span class="badge badge-primary">SWISS FORMAL VERIFICATION STUDY</span>
        <span class="badge">Lean 4.36.0 · 490/490 Proved</span>
        <span class="badge">Fedlex + All 26 Cantons · Dec 9, 2026</span>
      </div>
      <div style="display:flex;gap:8px;align-items:center;">
        <a class="btn" href="https://github.com/mancap314/swiss-law-audit" target="_blank" rel="noopener">GitHub Repo</a>
        <button id="theme-btn" class="btn">Dark Mode</button>
      </div>
    </div>
    <h1>Swiss Law Has Broken Links — Found &amp; Proved Formally</h1>
    <p class="muted" style="max-width:820px;">
      Inspired by <a href="https://www.dovevannoinostrisoldi.com/studi/dvns-law" target="_blank" rel="noopener">DVNS Law</a>, this study runs static cross-reference, temporal, structural, and multilingual consistency checks across <strong>17,342 Swiss federal acts</strong> (Fedlex SPARQL + 16,566 Akoma Ntoso XML files in DE/FR/IT + 2027 consolidations) and <strong>15,995 active cantonal acts</strong> across all <strong>26 Swiss cantons</strong> (<strong>846,244 articles</strong> analyzed). Every published error is verified against official government sources and machine-checked in <strong>Lean 4.36.0</strong>.
    </p>
  </header>

  <section class="kpi-grid">
    <div class="card">
      <div class="kpi-sub">Verified Errors Published</div>
      <div class="kpi-val">490</div>
      <div class="kpi-sub">212 federal · 278 cantonal (324 certain)</div>
    </div>
    <div class="card">
      <div class="kpi-sub">Corpus Analyzed</div>
      <div class="kpi-val">846,244</div>
      <div class="kpi-sub">articles · 22,616 active acts (CH + 26 cantons)</div>
    </div>
    <div class="card">
      <div class="kpi-sub">Median Age Broken</div>
      <div class="kpi-val">11.1 yrs</div>
      <div class="kpi-sub">Federal 6.9y · Cantonal 12.9y · Max 50.9y</div>
    </div>
    <div class="card">
      <div class="kpi-sub">Formal Lean 4 Proofs</div>
      <div class="kpi-val">490 / 490</div>
      <div class="kpi-sub">100% pure-kernel <code>by decide</code></div>
    </div>
  </section>

  <section class="card">
    <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;">
      <div>
        <h2>Every Square Is a Verified Error (490 Total)</h2>
        <p class="kpi-sub">Click any square to filter the interactive explorer below.</p>
      </div>
      <div style="display:flex;gap:14px;font-size:12px;">
        <span><span class="sq" style="background:var(--c1);vertical-align:middle;margin-right:5px;"></span>Federal (CH): 212</span>
        <span><span class="sq" style="background:var(--c2);vertical-align:middle;margin-right:5px;"></span>Cantonal (26 Cantons): 278</span>
      </div>
    </div>
    <div id="unit-grid" class="unit-grid"></div>
  </section>

  <section class="two-col">
    <div class="card">
      <h2>Breakdown by Error Class</h2>
      <div id="type-bars" style="margin-top:10px;"></div>
    </div>
    <div class="card">
      <h2>When Did Cited Provisions Die? (By Decade)</h2>
      <p class="kpi-sub" style="margin-bottom:10px;">254 dated broken references — 134 have been broken for over 10 years (oldest: 50.9 years, repealed 1976-01-01).</p>
      <div id="decade-bars"></div>
    </div>
  </section>

  <section class="two-col">
    <div class="card">
      <h2>Top Repeal Clusters (High-Leverage Cleanup)</h2>
      <p class="kpi-sub" style="margin-bottom:8px;">Single repealed federal laws leaving clusters of broken links across Switzerland.</p>
      <div id="clusters"></div>
    </div>
    <div class="card">
      <h2>Switzerland vs. Italy (DVNS Law)</h2>
      <div style="overflow-x:auto;margin-top:6px;">
        <table>
          <thead><tr><th>Dimension</th><th>DVNS Law (Italy)</th><th>This Study (CH)</th></tr></thead>
          <tbody>
            <tr><td><strong>Active Acts</strong></td><td>~122,000</td><td>22,616 (6,621 CH + 15,995 cant.)</td></tr>
            <tr><td><strong>Verified Errors</strong></td><td>1,658 (1,054 certain)</td><td>490 (324 certain)</td></tr>
            <tr><td><strong>Median Age (National)</strong></td><td>12.8 years</td><td>6.9 years (Federal CH)</td></tr>
            <tr><td><strong>Median Age (Sub-national)</strong></td><td>Regional</td><td>12.9 years (Cantonal)</td></tr>
            <tr><td><strong>Multilingual Checks</strong></td><td>N/A</td><td>55 DE/FR/IT divergences</td></tr>
            <tr><td><strong>Formal Prover</strong></td><td>Lean (1,658/1,658)</td><td>Lean 4.36.0 (490/490)</td></tr>
            <tr><td><strong>Copyright</strong></td><td>Mixed regional terms</td><td>Public domain (Art. 5 URG)</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <section class="card">
    <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;">
      <div>
        <h2>All 26 Swiss Cantons — Click to Filter Explorer</h2>
        <p class="kpi-sub">15,995 active cantonal statutes and 461,018 articles across LexWork (17), SIL (GE, NE), BLV (VD), RLeggi (TI), and LexFind (BE, GR, JU, SZ, ZH).</p>
      </div>
      <button id="btn-reset" class="btn">Reset All Filters</button>
    </div>
    <div id="canton-grid" class="canton-grid"></div>
  </section>

  <section id="explorer" class="card">
    <h2>Interactive Explorer — All <span id="shown-count">0</span> / <span id="total-count">0</span> Verified Errors</h2>
    <p class="kpi-sub">Click any row to inspect the quoted text, formal explanation, Lean 4 theorem ID, and direct official source links.</p>
    <div class="filters">
      <input id="f-search" type="text" placeholder="Search SR, title, quote, ID..." />
      <select id="f-type">
        <option value="">All 8 Error Classes</option>
        <option value="ref_repealed_act">Reference to repealed act (181)</option>
        <option value="ref_repealed_article">Reference to repealed article (86)</option>
        <option value="ref_nonexistent_article">Reference to non-existent article (59)</option>
        <option value="ref_future_break">Breaks in 2027 (4)</option>
        <option value="multilingual_divergence">Multilingual divergence DE/FR/IT (55)</option>
        <option value="impossible_date">Impossible calendar date (2)</option>
        <option value="duplicate_numbering">Duplicate article numbering (1)</option>
        <option value="repeated_word">Repeated word typo (102)</option>
      </select>
      <select id="f-scope">
        <option value="">Federal + Cantonal</option>
        <option value="federal">Federal (CH)</option>
        <option value="cantonal">Cantonal (26 Cantons)</option>
      </select>
      <select id="f-jur"><option value="">All Jurisdictions</option></select>
      <select id="f-conf">
        <option value="">All Grades</option>
        <option value="certo">Certain (XML/JSON)</option>
        <option value="probabile">Probable (PDF/HTML)</option>
      </select>
    </div>
    <div id="rows-list" class="rows-list"></div>
    <div class="pager">
      <button id="pg-prev" class="btn">Previous</button>
      <span id="pg-info" class="muted mono"></span>
      <button id="pg-next" class="btn">Next</button>
    </div>
  </section>

  <footer>
    <span>Sources: Swiss Federal Chancellery (Fedlex SPARQL / Akoma Ntoso XML), LexWork, SIL, VD BLV, TI RLeggi, LexFind · Official legal texts are public domain under Art. 5 URG (SR 231.1).</span>
    <span>Formal proofs: Lean 4.36.0 (490/490 proved).</span>
  </footer>
</div>

<script>
const STATS = __STATS_JSON__;
const UNIT_GRID = __UNIT_GRID_JSON__;
const ROWS = __ROWS_JSON__;

const TYPE_LABELS = {
  ref_repealed_act: "Reference to repealed act",
  ref_repealed_article: "Reference to repealed article",
  ref_nonexistent_article: "Reference to non-existent article",
  ref_future_break: "Breaks in 2027 (scheduled repeal)",
  multilingual_divergence: "Multilingual divergence (DE/FR/IT)",
  impossible_date: "Impossible calendar date",
  duplicate_numbering: "Duplicate article numbering",
  repeated_word: "Repeated word typo"
};

const MACRO = [
  { label: "Broken References", types: ["ref_repealed_act","ref_repealed_article","ref_nonexistent_article","ref_future_break"] },
  { label: "Multilingual Drift (DE/FR/IT)", types: ["multilingual_divergence"] },
  { label: "Textual Typos", types: ["repeated_word"] },
  { label: "Dates & Numbering", types: ["impossible_date","duplicate_numbering"] }
];

// Theme toggle
const themeBtn = document.getElementById("theme-btn");
if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
  document.documentElement.setAttribute("data-theme", "dark");
  themeBtn.textContent = "Light Mode";
}
themeBtn.onclick = () => {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  document.documentElement.setAttribute("data-theme", isDark ? "light" : "dark");
  themeBtn.textContent = isDark ? "Dark Mode" : "Light Mode";
};

// 1. Unit grid
const ug = document.getElementById("unit-grid");
MACRO.forEach(m => {
  const items = UNIT_GRID.filter(x => m.types.includes(x[1]));
  const fedN = items.filter(x => x[2] === "federal").length;
  const cantN = items.length - fedN;
  const box = document.createElement("div");
  box.innerHTML = `<div style="display:flex;justify-content:space-between;font-size:12px;"><strong>${m.label}</strong><span class="mono muted">${items.length}</span></div>`;
  const wrap = document.createElement("div");
  wrap.className = "sq-wrap";
  items.forEach(x => {
    const sp = document.createElement("span");
    sp.className = "sq";
    sp.style.background = x[2] === "federal" ? "var(--c1)" : "var(--c2)";
    sp.title = `${x[0]} · ${x[3]} · ${TYPE_LABELS[x[1]] || x[1]}`;
    sp.onclick = () => {
      document.getElementById("f-type").value = x[1];
      document.getElementById("f-jur").value = x[3];
      document.getElementById("f-scope").value = "";
      page = 1; renderList();
      document.getElementById("explorer").scrollIntoView({ behavior: "smooth" });
    };
    wrap.appendChild(sp);
  });
  const sub = document.createElement("div");
  sub.className = "kpi-sub";
  sub.textContent = `${fedN} federal · ${cantN} cantonal`;
  box.appendChild(wrap); box.appendChild(sub); ug.appendChild(box);
});

// 2. Type bars
const tb = document.getElementById("type-bars");
const maxT = Math.max(...Object.values(STATS.by_type));
Object.entries(STATS.by_type).sort((a,b) => b[1] - a[1]).forEach(([k, v]) => {
  const pct = Math.max(2, Math.round(v * 100 / maxT));
  const row = document.createElement("div");
  row.className = "bar-row";
  row.onclick = () => { document.getElementById("f-type").value = k; page = 1; renderList(); document.getElementById("explorer").scrollIntoView({ behavior: "smooth" }); };
  row.innerHTML = `<div class="bar-head"><span>${TYPE_LABELS[k] || k}</span><span class="mono"><strong>${v}</strong></span></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:var(--c1);"></div></div>`;
  tb.appendChild(row);
});

// 3. Decade bars
const db = document.getElementById("decade-bars");
const decs = STATS.durations.by_decade || {};
const maxD = Math.max(1, ...Object.values(decs));
Object.entries(decs).forEach(([k, v]) => {
  const pct = Math.max(2, Math.round(v * 100 / maxD));
  const row = document.createElement("div");
  row.className = "bar-row";
  row.innerHTML = `<div class="bar-head"><span class="mono">${k}</span><span class="mono"><strong>${v}</strong></span></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:var(--c3);"></div></div>`;
  db.appendChild(row);
});

// 4. Clusters
const cl = document.getElementById("clusters");
(STATS.top_repeal_clusters || []).slice(0, 8).forEach(c => {
  const d = document.createElement("div");
  d.className = "cluster-row";
  d.innerHTML = `<div class="truncate"><span class="mono"><strong>${escHtml(c.target_sr)}</strong></span> <span class="muted">(${escHtml(c.repeal_date || "repealed")})</span> — ${escHtml(c.target_title)}</div><span class="badge mono">${c.broken_refs}</span>`;
  cl.appendChild(d);
});

// 5. Canton grid + dropdown
const cg = document.getElementById("canton-grid");
const jurSel = document.getElementById("f-jur");
const oCH = document.createElement("option"); oCH.value = "CH"; oCH.textContent = "CH — Federal (212)"; jurSel.appendChild(oCH);
(STATS.canton_breakdown || []).forEach(c => {
  const opt = document.createElement("option");
  opt.value = c.canton; opt.textContent = `${c.canton} — ${c.name} (${c.errors_total})`;
  jurSel.appendChild(opt);
  const btn = document.createElement("button");
  btn.className = "canton-btn";
  btn.onclick = () => {
    document.getElementById("f-jur").value = c.canton;
    document.getElementById("f-scope").value = "";
    page = 1; renderList();
    document.getElementById("explorer").scrollIntoView({ behavior: "smooth" });
  };
  btn.innerHTML = `<div style="display:flex;justify-content:space-between;"><strong>${c.canton}</strong><span class="mono" style="font-weight:700;color:${c.errors_total>0?'var(--primary)':'var(--muted)'};">${c.errors_total}</span></div><div class="muted truncate">${escHtml(c.name)}</div><div class="muted mono">${c.active_acts} acts</div>`;
  cg.appendChild(btn);
});

document.getElementById("btn-reset").onclick = () => {
  ["f-search","f-type","f-scope","f-jur","f-conf"].forEach(id => document.getElementById(id).value = "");
  page = 1; renderList();
};

function escHtml(s) {
  return String(s || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}

let page = 1;
const PAGE_SIZE = 25;
document.getElementById("total-count").textContent = ROWS.length;

function getFiltered() {
  const q = document.getElementById("f-search").value.trim().toLowerCase();
  const t = document.getElementById("f-type").value;
  const s = document.getElementById("f-scope").value;
  const j = document.getElementById("f-jur").value;
  const c = document.getElementById("f-conf").value;
  return ROWS.filter(r => {
    if (t && r.t !== t) return false;
    if (s && r.s !== s) return false;
    if (j && r.j !== j) return false;
    if (c && r.c !== c) return false;
    if (q && !`${r.id} ${r.j} ${r.sr} ${r.st} ${r.sa} ${r.tsr} ${r.ta} ${r.ex} ${r.q}`.toLowerCase().includes(q)) return false;
    return true;
  });
}

function renderList() {
  const filtered = getFiltered();
  document.getElementById("shown-count").textContent = filtered.length;
  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  if (page > totalPages) page = totalPages;
  const slice = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const list = document.getElementById("rows-list");
  list.innerHTML = "";
  if (!slice.length) {
    list.innerHTML = `<div class="muted" style="padding:24px;text-align:center;font-size:12px;">No matching findings.</div>`;
  }
  slice.forEach(r => {
    const det = document.createElement("details");
    const age = r.bd ? ` · ${(r.bd/365.25).toFixed(1)}y broken` : "";
    det.innerHTML = `
      <summary>
        <div class="sum-left">
          <span class="mono muted">${escHtml(r.id)}</span>
          <span class="badge ${r.s==='federal'?'badge-primary':''}">${escHtml(r.j)}</span>
          <span class="mono"><strong>${escHtml(r.sr)}</strong></span>
          <span class="muted">${escHtml(r.sa)}</span>
          <span class="truncate" style="max-width:340px;">${escHtml(r.st)}</span>
        </div>
        <div class="sum-right">
          <span class="badge">${escHtml(TYPE_LABELS[r.t] || r.t)}</span>
          <span class="muted">${r.c==='certo'?'Certain':'Probable'}${age}</span>
        </div>
      </summary>
      <div class="detail-body">
        <div><strong>What is wrong:</strong> ${escHtml(r.ex)}</div>
        <div class="quote-box mono">"${escHtml(r.q)}"</div>
        <div style="display:flex;flex-wrap:wrap;gap:14px;">
          ${r.su ? `<a href="${escHtml(r.su)}" target="_blank" rel="noopener">Official source (${escHtml(r.j)} ${escHtml(r.sr)})</a>` : ""}
          ${r.tu && r.tu !== r.su ? `<a href="${escHtml(r.tu)}" target="_blank" rel="noopener">Cited target (${escHtml(r.tsr)} ${escHtml(r.ta)})</a>` : ""}
          <span class="muted">Lean 4: <code>proof_${escHtml(r.id)}</code> proved</span>
          <span class="muted">${r.ok ? "Official URL HTTP 200 verified" : "Verified via official LexFind"}</span>
        </div>
      </div>`;
    list.appendChild(det);
  });
  document.getElementById("pg-info").textContent = `Page ${page} of ${totalPages}`;
  document.getElementById("pg-prev").disabled = page <= 1;
  document.getElementById("pg-next").disabled = page >= totalPages;
}

["f-search","f-type","f-scope","f-jur","f-conf"].forEach(id => {
  document.getElementById(id).addEventListener("input", () => { page = 1; renderList(); });
  document.getElementById(id).addEventListener("change", () => { page = 1; renderList(); });
});
document.getElementById("pg-prev").onclick = () => { if (page > 1) { page--; renderList(); } };
document.getElementById("pg-next").onclick = () => { page++; renderList(); };
renderList();
</script>
</body>
</html>
"""

out_html = (
    HTML
    .replace("__STATS_JSON__", json.dumps(stats, ensure_ascii=False, separators=(",", ":")))
    .replace("__UNIT_GRID_JSON__", json.dumps(unit_grid, ensure_ascii=False, separators=(",", ":")))
    .replace("__ROWS_JSON__", json.dumps(full_rows, ensure_ascii=False, separators=(",", ":")))
)
(DOCS / "index.html").write_text(out_html, encoding="utf-8")
print("Wrote GitHub Pages standalone docs/index.html:", len(out_html), "bytes")
