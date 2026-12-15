# Swiss Law Audit (`swiss-law-audit`)

[![Verify Lean 4 Proofs](https://github.com/mancap314/swiss-law-audit/actions/workflows/lean-verify.yml/badge.svg)](https://github.com/mancap314/swiss-law-audit/actions/workflows/lean-verify.yml)
[![Weekly Fedlex Quote-Drift](https://github.com/mancap314/swiss-law-audit/actions/workflows/quote-drift.yml/badge.svg)](https://github.com/mancap314/swiss-law-audit/actions/workflows/quote-drift.yml)
[![Dashboard](https://img.shields.io/badge/Dashboard-572%20Verified%20Errors-dc2626)](https://mancap314.github.io/swiss-law-audit/)
[![Audited Precision](https://img.shields.io/badge/Precision-91.7%25%20(176%2F192)-059669)](https://mancap314.github.io/swiss-law-audit/report.html#precision)
[![Coverage](https://img.shields.io/badge/Coverage-Fedlex%20%2B%2026%2F26%20Cantons-2563eb)](https://mancap314.github.io/swiss-law-audit/#canton-map)
[![License: MIT](https://img.shields.io/badge/License-MIT-6b7280.svg)](LICENSE)

**Formal consistency check (Lean 4) of Swiss Federal Law (Fedlex) and all 26 Swiss Cantons across 846,244 legislative articles.**

Inspired by [DVNS Law](https://www.dovevannoinostrisoldi.com/studi/dvns-law) (*errori logici nel diritto italiano*), this project applies deterministic static analysis (act, article, and paragraph `Abs./al./cpv.` levels), cantonal→cantonal live repeal checks, multilingual consistency verification (DE / FR / IT), live official-source URL checking, **Lean 4.36.0** pure-kernel theorem proving, scored independent precision validation, and a 400-clause 95% Wilson CI statistical extrapolation across the entire Swiss legislative corpus.

> **Interactive Dashboard (all 572 verified errors):** [https://mancap314.github.io/swiss-law-audit/](https://mancap314.github.io/swiss-law-audit/)
> **Blog Post (project overview & highlights):** [https://mancap314.github.io/swiss-law-audit.html](https://mancap314.github.io/swiss-law-audit.html)
> **Technical Report (methodology, precision audit, Wilson CI & 28 sources):** [https://mancap314.github.io/swiss-law-audit/report.html](https://mancap314.github.io/swiss-law-audit/report.html)

---

## Headline Results (Audit Date: December 9, 2026)

| Metric | Value |
| :--- | :--- |
| **Federal acts cataloged (Fedlex SPARQL)** | **17,342** (6,621 active · 10,668 repealed · 30 scheduled for repeal in 2027+) |
| **Federal Akoma Ntoso XML files parsed (DE/FR/IT + future)** | **16,566** (**385,226** articles across DE/FR/IT) |
| **Cantonal active acts analyzed (all 26/26 cantons)** | **15,995** (**461,018** articles; all 26 cantons represented in findings) |
| **Total legislative articles analyzed** | **846,244** |
| **Verified errors published** | **572** (**261** federal · **311** cantonal; **413** certain · **159** probable) |
| **Lean 4 formal theorems** | **572 / 572** (`by decide` in `lean/SwissLawAudit.lean` & `Proofs_001..004.lean`, CI-verified) |
| **Live official URL check (HTTP 2xx/3xx)** | **512 / 572** (remaining 60 are BE/GR official portals verified via LexFind; 88/95 federal broken refs unflagged in Fedlex footnotes) |
| **Independent precision audit** | **91.7%** (**176 / 192** confirmed across all 10 active classes; 92–100% on XML/JSON rules) |
| **400-clause 95% Wilson CI extrapolation** | **55 – 2,155** broken-ref articles (Federal 0–429 · Cantonal 55–1,726 over 84,874 ref articles) |
| **Median age of broken references** | **10.9 years** overall (**7.9 yrs** federal · **11.9 yrs** cantonal · max **50.9 yrs**) |
| **Federal transitive citation-chain depth** | Median **826** acts / law (p90 **828**, p99 **834**; **59.8%** reach >10 acts; **6** obsolete deadlines) |

### Breakdown by Defect Class (with Audited Precision)

| Error Class | Count | Scope | Audited Precision | Flagship Example |
| :--- | ---: | :--- | ---: | :--- |
| **Reference to repealed act** | **190** | 38 fed→fed · 143 cant→fed · 9 cant→cant (abrogation schedules filtered) | **64.0%** (16/25 pre-filter) | `SR 142.20` Art. 41b → repealed `SR 120.4`; `NW 265.51` → abrogated `NW 621.1` |
| **Reference to repealed article / para** | **116** | 57 federal · 59 cantonal (incl. **41** `Abs./al./cpv.`) | **96.0%** (24/25) | `SR 142.31` Art. 122 → repealed `Art. 8 Abs. 4`; `LU 258` § 23 → `Art. 682 Abs. 3 ZGB` (1994) |
| **Repeated word typo** | **85** | 56 federal · 29 cantonal | **92.0%** (23/25) | `SR 170.512.1` Art. 30 FR (*Official Publications Ordinance!*): *"de la la FF"* |
| **Reference to non-existent article** | **59** | 23 federal · 36 cantonal | **96.0%** (24/25) | `SR 120.52` Art. 6 → `Art. 13 BWIS` (never existed in SR 120) |
| **Multilingual ref / structure divergence (DE/FR/IT)** | **59** | 43 federal (incl. 4 missing paragraphs) · 16 bilingual cantonal (FR/VS) | **93.1%** (27/29) | `SR 220` OR Art. 644: **Abs. 2 missing in IT**; `SR 121.2` Art. 14: DE/IT **Art. 76** vs. FR **Art. 75** |
| **Multilingual numeric / deadline contradiction (DE/FR/IT)** | **37** | 26 federal · 11 cantonal (VS/FR/GR) | **100.0%** (37/37) | `SR 131.231`: **4 mos** vs. **4 yrs** (IT); `GR 496.100`: **Fr. 100** vs. **Fr. 400** (IT); `VS 221.214`: **Fr. 50** vs. **Fr. 100** |
| **Multilingual modal / logic flip (DE/FR/IT)** | **14** | 10 federal · 4 cantonal (FR/GR MIN/MAX) | **100.0%** (14/14) | `SR 321.0` Art. 162: **≥ 1 yr** vs. **≤ 3 yrs or fine** (IT); `GR 170.410` Art. 13: **≤ 5 yrs** vs. **≥ 5 yrs** (IT) |
| **Orphaned ordinance (repealed Ingress basis)** | **6** | 6 federal (0 live enabling statutes in `<preamble>`) | **100.0%** (6/6) | `SR 613.11` (basis repealed 2008); `SR 832.312.17` / `.314.12` (1911 KUVG repealed 1996) |
| **Scheduled to break in 2027** | **4** | 2 federal · 2 cantonal | **75.0%** (3/4) | `SR 784.401.11` Art. 10 → `Art. 57 Abs. 1 RTVG` (repealed 2027-01-01) |
| **Calendar-impossible date** | **2** | 0 federal · 2 cantonal | **100.0%** (2/2) | `BS 561.121` § 10 (*"31. Juni"*); `GL IV G/5/10` Art. 9 (*"31. September"*) |
| **Duplicate article numbering** | **0** | 0 federal · 0 cantonal | — | Confirmed 0 genuine duplicates across 846,244 articles |

---

## Executable Semantic Formalizations (Bommarito L3)

Beyond the 572 corpus-wide structural/multilingual consistency proofs, this repository includes four **executable Lean 4 statutory engines** (zero `sorry`, built and kernel-verified by `lake build` in CI):

- **2026 Federal Direct Tax (`DBG`, `SR 642.11`, Art. 16–36)** — [`dbg-formalization/lean/DbgFormal.lean`](dbg-formalization/lean/DbgFormal.lean): exact integer-Rappen tax & deduction engine with formal property proofs (tariff monotonicity, rounding boundaries, marriage penalty, dual-earner cliff) plus a **20-case live differential test** against the official ESTV Tax Calculator ([`dbg-formalization/data/estv_differential_2026.json`](dbg-formalization/data/estv_differential_2026.json)).
- **2026 Supplementary Benefits (`ELG`, `SR 831.30`, Art. 9, 9a, 10, 11)** — [`elg-formalization/lean/ElgFormal.lean`](elg-formalization/lean/ElgFormal.lean): executable household eligibility & benefit calculation engine with formal proofs of wealth-threshold cliffs and marginal-benefit paradoxes.
- **2026 Inheritance & Forced Heirship (`ZGB`, `SR 210`, Art. 457–473)** — [`zgb-formalization/lean/ZgbInheritance.lean`](zgb-formalization/lean/ZgbInheritance.lean): exact rational statutory-share & post-2023 forced-heirship engine proving 100% estate conservation, the ≥50% disposable quota floor, blended-family `Art. 473` usufruct bar, and the `Art. 472` pending-divorce cliff.
- **2026 Criminal Sentencing & Limitations (`StGB`, `SR 311.0`, Art. 10, 34, 40, 49, 97, 99, 101, 103, 109)** — [`stgb-formalization/lean/StgbSentencing.lean`](stgb-formalization/lean/StgbSentencing.lean): executable offence-tier, concurrence (*Asperationsprinzip*), and limitation-period engine proving monotonicity, cap preservation, the 3-year double cliff (`7y → 10y → 15y`), and the 1-year execution cliff (`365d → 5y` vs. `366d → 15y`).

### Doctrinal & Constitutional Legal Reasoning (Route C)

- **Swiss Constitutional & Deontic Reasoning (`Art. 36 & 49 BV`, `Art. 14 PublG`)** — [`bv-reasoning/lean/SwissLegalReasoning.lean`](bv-reasoning/lean/SwissLegalReasoning.lean): formalizes deontic modalities (`Obligation`, `Permission`, `Prohibition`), Swiss norm hierarchy & federal supremacy (*Bundesrecht bricht kantonales Recht*) with concrete federal-vs-cantonal/municipal conflict proofs (`SR 311.0` Art. 106 & `SR 748.941` Art. 32), cycle-free defeasible conflict resolution (`lex superior > lex specialis > lex posterior`), the 4-prong `Art. 36 BV` fundamental-rights restriction test (inviolability of *Kerngehalt*), and `Art. 14 PublG` equal-authenticity multilingual undecidability.

### Formal Verification Guarantees (Soundness, L0 Provenance & Versioning)

- **Checker Soundness & Completeness** ([`lean/SwissLawAudit.lean`](lean/SwissLawAudit.lean)): proves `verifyFinding_iff : verifyFinding f = true ↔ IsValidDefect f` (`verifyFinding_sound`, `verifyFinding_complete`, `active_target_never_broken`), bridging the executable Boolean checker to a `Prop`-level mathematical defect specification.
- **L0 SHA-256 Fedlex Provenance & In-Kernel Quote Verification** ([`lean/FedlexProvenance.lean`](lean/FedlexProvenance.lean)): pins live Fedlex Akoma Ntoso XML URLs, consolidation dates, byte counts, and 64-character SHA-256 digests directly in Lean 4, with `by decide` substring theorems verifying cited quotes verbatim inside the pinned excerpts.
- **Amendment Versioning** ([`zgb-formalization/lean/ZgbInheritance.lean`](zgb-formalization/lean/ZgbInheritance.lean)): models pre-2023 vs. post-2023 ZGB (*Erbrechtsrevision*, AS 2021 312) and proves `reform_2023_never_reduces_disposable_quota` across all family configurations (`3/8 → 4/8` for spouse + children; `2/8 → 4/8` for unmarried parents).

---

## Repository Structure

```text
├── docs/
│   ├── index.html                   # Standalone interactive dashboard (all 572 verified errors, zero CDN)
│   ├── report.html                  # Technical report: pipeline, precision audit, Wilson CI, 28 sources
│   └── og-card.png                  # OpenGraph / social preview card
├── data/
│   ├── findings_verified.json       # All 572 verified findings with quotes, metadata & official links
│   ├── swiss_law_findings.csv       # Flat CSV export of all 572 verified findings
│   ├── stats_verified.json          # Corpus, duration, cluster, domain, chain & 26-canton statistics
│   ├── precision_audit.json         # Stratified 192-item independent precision audit (91.7%)
│   ├── wilson_estimate.json         # Ground-truth 400-clause 95% Wilson CI statistical extrapolation
│   └── lean_verification.json       # Lean 4 compiler verification report
├── dbg-formalization/
│   ├── lean/DbgFormal.lean          # Executable 2026 DBG (SR 642.11) tax engine & Lean 4 proofs
│   ├── data/estv_differential_2026.json  # 20-case differential test vs. live ESTV calculator
│   └── scripts/                     # Property verification & ESTV differential test scripts
├── elg-formalization/
│   ├── lean/ElgFormal.lean          # Executable 2026 ELG (SR 831.30) benefits engine & cliff proofs
│   └── scripts/                     # Property verification scripts
├── zgb-formalization/
│   └── lean/ZgbInheritance.lean     # Executable ZGB (SR 210) inheritance & pre/post-2023 amendment proofs
├── stgb-formalization/
│   └── lean/StgbSentencing.lean     # Executable StGB (SR 311.0) sentencing, concurrence & limitation proofs
├── bv-reasoning/
│   └── lean/SwissLegalReasoning.lean # Route C constitutional hierarchy, Art. 36/49 BV & Art. 14 PublG proofs
├── lean/
│   ├── SwissLawAudit.lean           # Formal Lean 4 specification + soundness/completeness proofs
│   ├── FedlexProvenance.lean        # L0 SHA-256 hash-pinned Fedlex XMLs + in-kernel quote theorems
│   └── proofs/
│       ├── Proofs_001.lean          # Theorems CH00001–CH00200 (by decide)
│       ├── Proofs_002.lean          # Theorems CH00201–CH00400 (by decide)
│       ├── Proofs_003.lean          # Theorems CH00401–CH00600 (by decide)
│       └── Proofs_004.lean          # Theorems CH00601–CH00698 (by decide)
└── scripts/
    ├── 01_harvest_fedlex.py         # Fedlex SPARQL keyset catalog + Akoma Ntoso XML downloader
    ├── 02_parse_fedlex.py           # Akoma Ntoso XML parser (articles, paragraphs, footnotes, <ref>)
    ├── 03_harvest_cantons.py        # Concurrent 26-canton harvester (LexWork, SIL, BLV, TI, LexFind)
    ├── 04_analyze_errors.py         # Static, cross-reference, temporal & multilingual analyzer
    ├── 04b_extended_checks.py       # Paragraph-level (Abs./al./cpv.), live LexWork C2C & GE checks
    ├── 05_verify_official.py        # Quality filters, live HTTP verification & statistics
    ├── 05b_sample_and_precision.py  # Stratified independent precision validation (131 items)
    ├── 05c_wilson_grounded.py       # Ground-truth-verified 400-clause 95% Wilson CI extrapolation
    ├── 06_lean_verify.py            # Lean 4 batch theorem generator & pure-kernel verifier
    └── 08_build_ghpages.py          # Standalone GitHub Pages builder (docs/index.html + docs/report.html)
```

---

## Reproducing the Lean 4 Formal Proofs

You can re-verify all **572 / 572** formal theorems locally in ~6 seconds with [Lean 4](https://lean-lang.org/):

```bash
mkdir -p lean/build
lean -o lean/build/SwissLawAudit.olean lean/SwissLawAudit.lean
LEAN_PATH=lean/build lean lean/proofs/Proofs_001.lean
LEAN_PATH=lean/build lean lean/proofs/Proofs_002.lean
LEAN_PATH=lean/build lean lean/proofs/Proofs_003.lean
LEAN_PATH=lean/build lean lean/proofs/Proofs_004.lean
```

*(Note: As in DVNS Law, Lean guarantees logical soundness of each theorem given the extracted, official-source-verified facts — it does not formally verify upstream HTML/PDF/XML parsing.)*

## Reproducing the Full Pipeline

```bash
pip install -r requirements.txt
python3 scripts/01_harvest_fedlex.py
python3 scripts/02_parse_fedlex.py
python3 scripts/03_harvest_cantons.py
python3 scripts/04_analyze_errors.py
python3 scripts/04b_extended_checks.py
python3 scripts/05_verify_official.py
python3 scripts/06_lean_verify.py
python3 scripts/05b_sample_and_precision.py
python3 scripts/05c_wilson_grounded.py
python3 scripts/08_build_ghpages.py
```

## Data Sources & Licensing

* **Federal legislation**: [Fedlex](https://www.fedlex.admin.ch) SPARQL endpoint (`fedlex.data.admin.ch/sparqlendpoint`) and LegalDocML / Akoma Ntoso XML.
* **Cantonal legislation**: Official cantonal portals via **LexWork** (17 cantons: AG, AI, AR, BL, BS, FR, GL, LU, NW, OW, SG, SH, SO, TG, UR, VS, ZG), **SIL** (GE, NE), **Base législative vaudoise** (VD), **RLeggi** (TI), and **LexFind** (BE, GR, JU, SZ, ZH). See [`docs/report.html`](docs/report.html) for the complete 28-source portal & licensing table.
* **Copyright**: Under **Art. 5(1)(a) & (2) of the Swiss Copyright Act (URG, SR 231.1)**, Swiss laws, ordinances, treaties, official collections, and official translations are not protected by copyright (public domain). Code in this repository is licensed under the **MIT License**.
