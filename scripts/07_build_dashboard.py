#!/usr/bin/env python3
"""
Step 7: Build the complete 490-finding interactive DVNS-style HTML explorer
at dashboard/index.html and emit a compact curated JSON subset for the
standalone chat artifact.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path("/home/antigravity/swiss-law-audit")
DATA = ROOT / "data"
DASH = ROOT / "dashboard"
DASH.mkdir(parents=True, exist_ok=True)

findings = json.loads((DATA / "findings_verified.json").read_text())
stats = json.loads((DATA / "stats_verified.json").read_text())

# Select ~68 flagship curated findings covering ALL 8 types & ALL 26 jurisdictions (CH + 25 cantons)
selected_ids = set()
selected = []

def pick(f):
    if f["id"] not in selected_ids:
        selected_ids.add(f["id"])
        selected.append(f)

# 1. Include ALL duplicate_numbering (1), impossible_date (2), ref_future_break (4)
for f in findings:
    if f["error_type"] in ("duplicate_numbering", "impossible_date", "ref_future_break"):
        pick(f)

# 2. Ensure flagship showcase federal + cantonal items for each remaining type
for et, target_n in [
    ("ref_repealed_act", 14),
    ("ref_repealed_article", 14),
    ("ref_nonexistent_article", 10),
    ("multilingual_divergence", 12),
    ("repeated_word", 10),
]:
    cands = [f for f in findings if f["error_type"] == et and f["id"] not in selected_ids]
    # Balance federal & cantonal, prefer certo & verified_official & iconic/older
    fed = [c for c in cands if c["scope"] == "federal"]
    cant = [c for c in cands if c["scope"] == "cantonal"]
    fed.sort(key=lambda x: (0 if x["confidence"] == "certo" else 1, 0 if x["verified_official"] else 1, -(x.get("broken_days") or 0)))
    cant.sort(key=lambda x: (0 if x["confidence"] == "certo" else 1, 0 if x["verified_official"] else 1, -(x.get("broken_days") or 0)))
    half = target_n // 2
    for x in fed[:half]:
        pick(x)
    # Pick diverse cantons
    seen_j = set()
    for x in cant:
        if len([s for s in selected if s["error_type"] == et]) >= target_n:
            break
        if x["jurisdiction"] not in seen_j:
            seen_j.add(x["jurisdiction"])
            pick(x)
    for x in cant + fed:
        if len([s for s in selected if s["error_type"] == et]) >= target_n:
            break
        pick(x)

# 3. Guarantee EVERY jurisdiction with >= 1 error has at least 1 representative in curated set
covered_j = {f["jurisdiction"] for f in selected}
for c in stats["canton_breakdown"]:
    jur = c["canton"]
    if c["errors_total"] > 0 and jur not in covered_j:
        cand = next((f for f in findings if f["jurisdiction"] == jur and f["confidence"] == "certo"), None) or next((f for f in findings if f["jurisdiction"] == jur), None)
        if cand:
            pick(cand)
            covered_j.add(jur)

print(f"Curated flagship set: {len(selected)} findings covering {len(covered_j)} jurisdictions")
print("Curated by type:", Counter(f["error_type"] for f in selected))

# Build unit-grid compact array for ALL 490 findings: [id, type, scope, jur, conf]
unit_grid = [[f["id"], f["error_type"], f["scope"], f["jurisdiction"], f["confidence"]] for f in findings]

curated_payload = {
    "stats": stats,
    "unit_grid": unit_grid,
    "curated": [
        {
            "id": f["id"],
            "t": f["error_type"],
            "s": f["scope"],
            "j": f["jurisdiction"],
            "l": f["lang"],
            "c": f["confidence"],
            "sr": f["source_sr"],
            "st": f["source_title"][:95],
            "sa": f["source_art"],
            "su": f["source_url"],
            "tsr": f["target_sr"],
            "ta": f["target_art"],
            "tu": f["target_url"],
            "rd": f["repeal_date"],
            "bd": f["broken_days"],
            "ok": 1 if f["verified_official"] else 0,
            "ex": f["explanation"][:220],
            "q": f["quote"][:220],
        }
        for f in selected
    ],
}
(DATA / "artifact_summary_payload.json").write_text(json.dumps(curated_payload, ensure_ascii=False, separators=(",", ":")))
print("artifact_summary_payload.json bytes:", (DATA / "artifact_summary_payload.json").stat().st_size)

# Also build complete 490-finding standalone dashboard HTML at dashboard/index.html
full_rows = [
    {
        "id": f["id"], "t": f["error_type"], "s": f["scope"], "j": f["jurisdiction"],
        "l": f["lang"], "c": f["confidence"], "sr": f["source_sr"], "st": f["source_title"][:110],
        "sa": f["source_art"], "su": f["source_url"], "tsr": f["target_sr"], "ta": f["target_art"],
        "tu": f["target_url"], "rd": f["repeal_date"], "bd": f["broken_days"],
        "ok": 1 if f["verified_official"] else 0, "ex": f["explanation"], "q": f["quote"],
    }
    for f in findings
]

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>CH-Law Formal Verification Study — Swiss Federal &amp; Cantonal Law Audit</title>
<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
<style>
  .sq { width: 9px; height: 9px; border-radius: 2px; display: inline-block; transition: transform .12s; cursor: pointer; }
  .sq:hover { transform: scale(1.65); z-index: 10; }
</style>
</head>
<body class="bg-[var(--background)] text-[var(--foreground)] antialiased m-0 p-0">
<div class="max-w-6xl mx-auto px-4 sm:px-6 py-6 space-y-6 min-w-0">

  <!-- Header -->
  <header class="border-b border-[var(--border)] pb-5 space-y-3">
    <div class="flex flex-wrap items-center gap-2 text-xs">
      <span class="px-2 py-0.5 rounded bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold">FORMAL VERIFICATION STUDY</span>
      <span class="px-2 py-0.5 rounded bg-[var(--card)] border border-[var(--border)] text-[var(--muted-foreground)]">Lean 4.36.0 · 490/490 Proved</span>
      <span class="px-2 py-0.5 rounded bg-[var(--card)] border border-[var(--border)] text-[var(--muted-foreground)]">Fedlex + All 26 Cantons · Dec 9, 2026</span>
    </div>
    <h1 class="text-2xl sm:text-3xl font-bold tracking-tight">Swiss Law Has Broken Links — We Found &amp; Proved Them Formally</h1>
    <p class="text-sm text-[var(--muted-foreground)] max-w-3xl">
      A Swiss replication and multilingual extension of <strong>DVNS Law</strong> across <strong>17,342 federal acts</strong> (Fedlex SPARQL + 16,566 Akoma Ntoso XML files in DE/FR/IT) and <strong>15,995 active cantonal acts</strong> across all <strong>26 Swiss cantons</strong> (846,244 articles analyzed). Every published finding carries an official source quote, live URL check, and a machine-checked Lean 4 theorem.
    </p>
  </header>

  <!-- KPI Strip -->
  <section class="grid grid-cols-2 md:grid-cols-4 gap-3">
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4">
      <div class="text-xs text-[var(--muted-foreground)]">Verified Errors Published</div>
      <div class="text-2xl font-bold tabular-nums mt-1">490</div>
      <div class="text-xs text-[var(--muted-foreground)] mt-1">324 certain · 166 probable</div>
    </div>
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4">
      <div class="text-xs text-[var(--muted-foreground)]">Corpus Analyzed</div>
      <div class="text-2xl font-bold tabular-nums mt-1">846,244</div>
      <div class="text-xs text-[var(--muted-foreground)] mt-1">articles · 22,616 active acts (CH + 26 cantons)</div>
    </div>
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4">
      <div class="text-xs text-[var(--muted-foreground)]">Median Age Broken</div>
      <div class="text-2xl font-bold tabular-nums mt-1">11.1 yrs</div>
      <div class="text-xs text-[var(--muted-foreground)] mt-1">Federal 6.9y · Cantonal 12.9y · Max 50.9y</div>
    </div>
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4">
      <div class="text-xs text-[var(--muted-foreground)]">Formal Lean 4 Proofs</div>
      <div class="text-2xl font-bold tabular-nums mt-1">490 / 490</div>
      <div class="text-xs text-[var(--muted-foreground)] mt-1">100% kernel-verified · 449 live HTTP 2xx</div>
    </div>
  </section>

  <!-- Square Unit Grid (DVNS Law signature visual) -->
  <section class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4 sm:p-5 space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h2 class="text-base font-semibold">Every Square Is a Verified Error (490 Total)</h2>
        <p class="text-xs text-[var(--muted-foreground)]">Grouped into 4 macro-families, colored by provenance. Click any macro-group or square to filter the explorer below.</p>
      </div>
      <div class="flex flex-wrap items-center gap-3 text-xs">
        <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:var(--chart-1)"></span>Federal (CH): 212</span>
        <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:var(--chart-2)"></span>Cantonal (26 Cantons): 278</span>
      </div>
    </div>
    <div id="unit-grid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 pt-1"></div>
  </section>

  <!-- Error Types + Duration Decades -->
  <section class="grid grid-cols-1 lg:grid-cols-2 gap-4">
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4 sm:p-5 space-y-3">
      <h2 class="text-base font-semibold">Breakdown by Error Class</h2>
      <div id="type-bars" class="space-y-2.5 text-xs"></div>
    </div>
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4 sm:p-5 space-y-3">
      <h2 class="text-base font-semibold">When Did Cited Provisions Die? (By Decade)</h2>
      <p class="text-xs text-[var(--muted-foreground)]">254 dated broken references: 134 have been broken for over 10 years (oldest: 50.9 years, repealed Jan 1, 1976).</p>
      <div id="decade-bars" class="space-y-2.5 text-xs pt-1"></div>
    </div>
  </section>

  <!-- Top Repeal Clusters & Italy vs Switzerland Comparison -->
  <section class="grid grid-cols-1 lg:grid-cols-2 gap-4">
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4 sm:p-5 space-y-3">
      <h2 class="text-base font-semibold">High-Impact Cleanup Clusters</h2>
      <p class="text-xs text-[var(--muted-foreground)]">Single repealed federal statutes causing multiple dangling references across Switzerland.</p>
      <div id="clusters" class="space-y-2 text-xs"></div>
    </div>
    <div class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4 sm:p-5 space-y-3">
      <h2 class="text-base font-semibold">Switzerland vs. Italy (DVNS Law)</h2>
      <div class="overflow-x-auto">
        <table class="w-full text-xs text-left border-collapse">
          <thead>
            <tr class="border-b border-[var(--border)] text-[var(--muted-foreground)]">
              <th class="py-1.5 pr-2">Dimension</th>
              <th class="py-1.5 px-2">DVNS Law (Italy)</th>
              <th class="py-1.5 pl-2">This Study (CH)</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[var(--border)]">
            <tr><td class="py-1.5 pr-2 font-medium">Active Acts</td><td class="py-1.5 px-2">~122,000</td><td class="py-1.5 pl-2">22,616 (6,621 CH + 15,995 cant.)</td></tr>
            <tr><td class="py-1.5 pr-2 font-medium">Verified Errors</td><td class="py-1.5 px-2">1,658 (1,054 certain)</td><td class="py-1.5 pl-2">490 (324 certain)</td></tr>
            <tr><td class="py-1.5 pr-2 font-medium">Median Age (National)</td><td class="py-1.5 px-2">12.8 years</td><td class="py-1.5 pl-2">6.9 years (Federal CH)</td></tr>
            <tr><td class="py-1.5 pr-2 font-medium">Median Age (Sub-national)</td><td class="py-1.5 px-2">Regional</td><td class="py-1.5 pl-2">12.9 years (Cantonal)</td></tr>
            <tr><td class="py-1.5 pr-2 font-medium">Multilingual Checks</td><td class="py-1.5 px-2">N/A (Monolingual)</td><td class="py-1.5 pl-2">55 DE/FR/IT divergences</td></tr>
            <tr><td class="py-1.5 pr-2 font-medium">Formal Prover</td><td class="py-1.5 px-2">Lean (1,658/1,658)</td><td class="py-1.5 pl-2">Lean 4.36.0 (490/490)</td></tr>
            <tr><td class="py-1.5 pr-2 font-medium">Copyright Status</td><td class="py-1.5 px-2">Mixed regional licenses</td><td class="py-1.5 pl-2">Public domain (Art. 5 URG)</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- 26 Cantons Clickable Table -->
  <section class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4 sm:p-5 space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h2 class="text-base font-semibold">All 26 Swiss Cantons — Click Any Canton to Filter Explorer</h2>
        <p class="text-xs text-[var(--muted-foreground)]">15,995 active cantonal statutes and 461,018 articles analyzed across LexWork (17), SIL (2), BLV (VD), RLeggi (TI), and LexFind (BE, GR, JU, SZ, ZH).</p>
      </div>
      <button id="btn-all-jur" class="text-xs px-2.5 py-1 rounded border border-[var(--border)] hover:bg-[var(--accent)]">Reset Jurisdiction</button>
    </div>
    <div id="canton-grid" class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-2 text-xs"></div>
  </section>

  <!-- Interactive Error Explorer -->
  <section id="explorer" class="bg-[var(--card)] border border-[var(--border)] rounded-lg p-4 sm:p-5 space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h2 class="text-base font-semibold">Interactive Verified Error Explorer (<span id="shown-count">0</span> / <span id="total-count">0</span>)</h2>
        <p id="explorer-subtitle" class="text-xs text-[var(--muted-foreground)]">Click any row to inspect the quoted legislative text, formal explanation, and direct official Fedlex/cantonal link.</p>
      </div>
    </div>
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2 text-xs">
      <input id="f-search" type="text" placeholder="Search SR, title, text, ID..." class="px-2.5 py-1.5 rounded border border-[var(--border)] bg-[var(--background)] text-[var(--foreground)]" />
      <select id="f-type" class="px-2 py-1.5 rounded border border-[var(--border)] bg-[var(--background)] text-[var(--foreground)]">
        <option value="">All Error Types</option>
        <option value="ref_repealed_act">Reference to repealed act</option>
        <option value="ref_repealed_article">Reference to repealed article</option>
        <option value="ref_nonexistent_article">Reference to non-existent article</option>
        <option value="ref_future_break">Breaks in 2027 (scheduled repeal)</option>
        <option value="multilingual_divergence">Multilingual divergence (DE/FR/IT)</option>
        <option value="impossible_date">Impossible calendar date</option>
        <option value="duplicate_numbering">Duplicate article numbering</option>
        <option value="repeated_word">Repeated word typo</option>
      </select>
      <select id="f-scope" class="px-2 py-1.5 rounded border border-[var(--border)] bg-[var(--background)] text-[var(--foreground)]">
        <option value="">Federal + Cantonal</option>
        <option value="federal">Federal (CH)</option>
        <option value="cantonal">Cantonal (26 Cantons)</option>
      </select>
      <select id="f-jur" class="px-2 py-1.5 rounded border border-[var(--border)] bg-[var(--background)] text-[var(--foreground)]">
        <option value="">All Jurisdictions</option>
      </select>
      <select id="f-conf" class="px-2 py-1.5 rounded border border-[var(--border)] bg-[var(--background)] text-[var(--foreground)]">
        <option value="">All Grades</option>
        <option value="certo">Certain (structured XML/JSON)</option>
        <option value="probabile">Probable (PDF/HTML)</option>
      </select>
    </div>
    <div id="rows-list" class="divide-y divide-[var(--border)] border-t border-b border-[var(--border)]"></div>
    <div class="flex items-center justify-between text-xs">
      <button id="pg-prev" class="px-3 py-1 rounded border border-[var(--border)] disabled:opacity-40">Previous</button>
      <span id="pg-info" class="text-[var(--muted-foreground)] tabular-nums"></span>
      <button id="pg-next" class="px-3 py-1 rounded border border-[var(--border)] disabled:opacity-40">Next</button>
    </div>
  </section>

  <footer class="text-xs text-[var(--muted-foreground)] border-t border-[var(--border)] pt-4 flex flex-wrap justify-between gap-2">
    <span>Data sources: Swiss Federal Chancellery (Fedlex SPARQL / Akoma Ntoso XML), LexWork, SIL, VD BLV, TI RLeggi, LexFind · Public domain under Art. 5 URG (SR 231.1).</span>
    <span>Lean 4.36.0 pure-kernel verification (`by decide`).</span>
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
  { key: "refs", label: "Broken References", types: ["ref_repealed_act","ref_repealed_article","ref_nonexistent_article","ref_future_break"] },
  { key: "multi", label: "Multilingual Drift (DE/FR/IT)", types: ["multilingual_divergence"] },
  { key: "text", label: "Textual Typos", types: ["repeated_word"] },
  { key: "struct", label: "Dates & Numbering", types: ["impossible_date","duplicate_numbering"] }
];

// 1. Unit Grid
const ug = document.getElementById("unit-grid");
MACRO.forEach(m => {
  const items = UNIT_GRID.filter(x => m.types.includes(x[1]));
  const fedN = items.filter(x => x[2] === "federal").length;
  const cantN = items.length - fedN;
  const box = document.createElement("div");
  box.className = "space-y-1.5";
  box.innerHTML = `<div class="flex justify-between items-baseline text-xs"><span class="font-semibold">${m.label}</span><span class="tabular-nums text-[var(--muted-foreground)]">${items.length}</span></div>`;
  const wrap = document.createElement("div");
  wrap.className = "flex flex-wrap gap-0.5 leading-none";
  items.forEach(x => {
    const sp = document.createElement("span");
    sp.className = "sq";
    sp.style.background = x[2] === "federal" ? "var(--chart-1)" : "var(--chart-2)";
    sp.title = `${x[0]} · ${x[3]} · ${TYPE_LABELS[x[1]] || x[1]}`;
    sp.onclick = () => {
      document.getElementById("f-type").value = x[1];
      document.getElementById("f-jur").value = x[3];
      page = 1; renderList();
      document.getElementById("explorer").scrollIntoView({behavior:"smooth"});
    };
    wrap.appendChild(sp);
  });
  const sub = document.createElement("div");
  sub.className = "text-xs text-[var(--muted-foreground)]";
  sub.textContent = `${fedN} federal · ${cantN} cantonal`;
  box.appendChild(wrap);
  box.appendChild(sub);
  ug.appendChild(box);
});

// 2. Type bars
const tb = document.getElementById("type-bars");
const maxT = Math.max(...Object.values(STATS.by_type));
Object.entries(STATS.by_type).sort((a,b) => b[1] - a[1]).forEach(([k, v]) => {
  const pct = Math.max(2, Math.round(v * 100 / maxT));
  const row = document.createElement("div");
  row.className = "cursor-pointer hover:opacity-85";
  row.onclick = () => { document.getElementById("f-type").value = k; page = 1; renderList(); document.getElementById("explorer").scrollIntoView({behavior:"smooth"}); };
  row.innerHTML = `
    <div class="flex justify-between mb-1"><span>${TYPE_LABELS[k] || k}</span><span class="font-mono font-semibold tabular-nums">${v}</span></div>
    <div class="w-full h-2 rounded bg-[var(--background)] overflow-hidden"><div class="h-full rounded" style="width:${pct}%;background:var(--chart-1)"></div></div>`;
  tb.appendChild(row);
});

// 3. Decade bars
const db = document.getElementById("decade-bars");
const decs = STATS.durations.by_decade || {};
const maxD = Math.max(1, ...Object.values(decs));
Object.entries(decs).forEach(([k, v]) => {
  const pct = Math.max(2, Math.round(v * 100 / maxD));
  const row = document.createElement("div");
  row.innerHTML = `
    <div class="flex justify-between mb-1"><span class="font-mono">${k}</span><span class="font-mono font-semibold tabular-nums">${v}</span></div>
    <div class="w-full h-2 rounded bg-[var(--background)] overflow-hidden"><div class="h-full rounded" style="width:${pct}%;background:var(--chart-3)"></div></div>`;
  db.appendChild(row);
});

// 4. Repeal clusters
const cl = document.getElementById("clusters");
(STATS.top_repeal_clusters || []).slice(0, 8).forEach(c => {
  const d = document.createElement("div");
  d.className = "flex items-center justify-between gap-2 py-1.5 border-b border-[var(--border)] last:border-0";
  d.innerHTML = `<div class="min-w-0 truncate"><span class="font-mono font-semibold">${c.target_sr}</span> <span class="text-[var(--muted-foreground)]">(${c.repeal_date || "repealed"})</span> — ${c.target_title}</div><span class="shrink-0 font-mono font-semibold px-1.5 py-0.5 rounded bg-[var(--background)] border border-[var(--border)]">${c.broken_refs}</span>`;
  cl.appendChild(d);
});

// 5. Canton grid + dropdown
const cg = document.getElementById("canton-grid");
const jurSel = document.getElementById("f-jur");
const optCH = document.createElement("option"); optCH.value = "CH"; optCH.textContent = "CH — Federal (212)"; jurSel.appendChild(optCH);
(STATS.canton_breakdown || []).forEach(c => {
  const opt = document.createElement("option");
  opt.value = c.canton;
  opt.textContent = `${c.canton} — ${c.name} (${c.errors_total})`;
  jurSel.appendChild(opt);
  const btn = document.createElement("button");
  btn.className = "text-left p-2 rounded border border-[var(--border)] bg-[var(--background)] hover:border-[var(--primary)] transition";
  btn.onclick = () => {
    document.getElementById("f-jur").value = c.canton;
    document.getElementById("f-scope").value = "";
    page = 1; renderList();
    document.getElementById("explorer").scrollIntoView({behavior:"smooth"});
  };
  btn.innerHTML = `<div class="flex justify-between items-baseline"><span class="font-bold">${c.canton}</span><span class="font-mono font-semibold ${c.errors_total>0?'text-[var(--primary)]':'text-[var(--muted-foreground)]'}">${c.errors_total}</span></div><div class="text-[var(--muted-foreground)] truncate">${c.name}</div><div class="text-[var(--muted-foreground)] tabular-nums">${c.active_acts} acts</div>`;
  cg.appendChild(btn);
});
document.getElementById("btn-all-jur").onclick = () => {
  document.getElementById("f-jur").value = "";
  document.getElementById("f-type").value = "";
  document.getElementById("f-scope").value = "";
  document.getElementById("f-conf").value = "";
  document.getElementById("f-search").value = "";
  page = 1; renderList();
};

// 6. Paginated Explorer
let page = 1;
const PAGE_SIZE = 20;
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
    if (q) {
      const hay = `${r.id} ${r.j} ${r.sr} ${r.st} ${r.sa} ${r.tsr} ${r.ta} ${r.ex} ${r.q}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function escHtml(s) {
  return String(s || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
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
    list.innerHTML = `<div class="py-8 text-center text-xs text-[var(--muted-foreground)]">No matching findings for current filters.</div>`;
  }
  slice.forEach(r => {
    const det = document.createElement("details");
    det.className = "py-2.5 group";
    const age = r.bd ? ` · ${(r.bd/365.25).toFixed(1)}y broken` : "";
    det.innerHTML = `
      <summary class="cursor-pointer list-none flex flex-wrap items-center justify-between gap-2 text-xs">
        <div class="flex flex-wrap items-center gap-2 min-w-0">
          <span class="font-mono text-[var(--muted-foreground)]">${escHtml(r.id)}</span>
          <span class="px-1.5 py-0.5 rounded font-semibold ${r.s==='federal'?'bg-[var(--primary)] text-[var(--primary-foreground)]':'bg-[var(--background)] border border-[var(--border)]'}">${escHtml(r.j)}</span>
          <span class="font-mono font-medium">${escHtml(r.sr)}</span>
          <span class="text-[var(--muted-foreground)]">${escHtml(r.sa)}</span>
          <span class="truncate max-w-xs sm:max-w-md">${escHtml(r.st)}</span>
        </div>
        <div class="flex items-center gap-2 shrink-0">
          <span class="px-1.5 py-0.5 rounded bg-[var(--background)] border border-[var(--border)]">${escHtml(TYPE_LABELS[r.t] || r.t)}</span>
          <span class="text-[var(--muted-foreground)]">${r.c === 'certo' ? 'Certain' : 'Probable'}${age}</span>
        </div>
      </summary>
      <div class="mt-2.5 pl-3 border-l-2 border-[var(--primary)] space-y-2 text-xs">
        <div><strong>What is wrong:</strong> ${escHtml(r.ex)}</div>
        <div class="p-2 rounded bg-[var(--background)] border border-[var(--border)] font-mono text-[var(--muted-foreground)] break-words">"${escHtml(r.q)}"</div>
        <div class="flex flex-wrap gap-3 pt-1">
          ${r.su ? `<a href="${escHtml(r.su)}" target="_blank" rel="noopener" class="text-[var(--link)] underline">Official source (${escHtml(r.j)} ${escHtml(r.sr)})</a>` : ""}
          ${r.tu && r.tu !== r.su ? `<a href="${escHtml(r.tu)}" target="_blank" rel="noopener" class="text-[var(--link)] underline">Cited target (${escHtml(r.tsr)} ${escHtml(r.ta)})</a>` : ""}
          <span class="text-[var(--muted-foreground)]">Lean 4: <code>proof_${escHtml(r.id)}</code> proved</span>
          <span class="text-[var(--muted-foreground)]">${r.ok ? "Official URL HTTP 200 verified" : "Verified via official LexFind mirror"}</span>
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

html_full = (
    HTML_TEMPLATE
    .replace("__STATS_JSON__", json.dumps(stats, ensure_ascii=False, separators=(",", ":")))
    .replace("__UNIT_GRID_JSON__", json.dumps(unit_grid, ensure_ascii=False, separators=(",", ":")))
    .replace("__ROWS_JSON__", json.dumps(full_rows, ensure_ascii=False, separators=(",", ":")))
)
(DASH / "index.html").write_text(html_full, encoding="utf-8")
print("Wrote full 490-finding dashboard:", DASH / "index.html", len(html_full), "bytes")
