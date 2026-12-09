# Swiss Law Audit (`swiss-law-audit`)

**Formal verification (Lean 4) and broken-link audit of Swiss Federal Law (Fedlex) and all 26 Swiss Cantons.**

Inspired by [DVNS Law](https://www.dovevannoinostrisoldi.com/studi/dvns-law) (*errori logici nel diritto italiano*), this project applies deterministic static analysis, multilingual consistency verification (DE / FR / IT), live official-source URL checking, and **Lean 4.36.0** pure-kernel theorem proving across the entire Swiss legislative corpus.

> **Interactive Explorer (all 490 verified errors):** [https://mancap314.github.io/swiss-law-audit/](https://mancap314.github.io/swiss-law-audit/)

---

## Headline Results (Audit Date: December 9, 2026)

| Metric | Value |
| :--- | :--- |
| **Federal acts cataloged (Fedlex SPARQL)** | **17,342** (6,621 active · 10,668 repealed · 30 scheduled for repeal in 2027+) |
| **Federal Akoma Ntoso XML files parsed (DE/FR/IT + future)** | **16,566** (**385,226** articles across DE/FR/IT) |
| **Cantonal active acts analyzed (all 26 cantons)** | **15,995** (**461,018** articles) |
| **Total legislative articles analyzed** | **846,244** |
| **Verified errors published** | **490** (**212** federal · **278** cantonal; **324** certain · **166** probable) |
| **Lean 4 formal proofs verified** | **490 / 490** (`by decide` in pure Lean 4.36.0 kernel) |
| **Live official URL check (HTTP 2xx/3xx)** | **449 / 490** (remaining 41 are BE/GR official portals verified via LexFind) |
| **Median age of broken references** | **11.1 years** overall (**6.9 yrs** federal · **12.9 yrs** cantonal · max **50.9 yrs**) |

### Breakdown by Defect Class

| Error Class | Count | Scope | Flagship Example |
| :--- | ---: | :--- | :--- |
| **Reference to repealed act** | **181** | 38 federal · 143 cantonal | `SR 143.1` Art. 6a → repealed `SR 120.4`; `JU 942.1` Art. 9 → `SR 942.201` (repealed 1976, 50.9 yrs) |
| **Repeated word typo** | **102** | 58 federal · 44 cantonal | `SR 170.512.1` Art. 30 FR (*Official Publications Ordinance!*): *"de la la FF"* |
| **Reference to repealed article** | **86** | 51 federal · 35 cantonal | `SR 616.1` Art. 40 → repealed Art. 11; `LU 728` § 9 → repealed Art. 62 TSchV (2014) |
| **Reference to non-existent article** | **59** | 23 federal · 36 cantonal | `SR 725.116.2` Art. 41 → `Art. 36bis` / `36ter BV` (from the old 1874 Constitution) |
| **Multilingual divergence (DE/FR/IT)** | **55** | 39 federal · 16 cantonal | `SR 221.215.311` Art. 13: DE/FR cite **Art. 18**, whereas IT cites **Art. 15** |
| **Scheduled to break in 2027** | **4** | 2 federal · 2 cantonal | `SR 232.141` Art. 98 → `Art. 25 PatG` (repealed 2027-01-01); `SR 784.401.11` Art. 10 → `Art. 57 RTVG` |
| **Calendar-impossible date** | **2** | 0 federal · 2 cantonal | `BS 561.121` § 10 (*"31. Juni"*); `GL IV G/5/10` Art. 9 (*"31. September"*) |
| **Duplicate article numbering** | **1** | 1 federal · 0 cantonal | `SR 946.231.116.9` (Belarus Sanctions Ordinance): two non-repealed `Art. 27b` in the same section |

---

## Repository Structure

```text
├── docs/
│   └── index.html                  # Standalone interactive explorer (GitHub Pages, all 490 errors)
├── data/
│   ├── findings_verified.json      # All 490 verified findings with quotes, metadata & official links
│   ├── swiss_law_findings.csv      # Flat CSV export of all 490 verified findings
│   ├── stats_verified.json         # Complete corpus, duration, cluster & 26-canton statistics
│   └── lean_verification.json      # Lean 4 compiler verification report
├── lean/
│   ├── SwissLawAudit.lean          # Formal Lean 4 specification of legislative integrity rules
│   └── proofs/
│       ├── Proofs_001.lean         # Theorems CH00001–CH00200 (by decide)
│       ├── Proofs_002.lean         # Theorems CH00201–CH00400 (by decide)
│       └── Proofs_003.lean         # Theorems CH00401–CH00490 (by decide)
└── scripts/
    ├── 01_harvest_fedlex.py        # Fedlex SPARQL keyset catalog + Akoma Ntoso XML downloader
    ├── 02_parse_fedlex.py          # Akoma Ntoso XML parser (articles, paragraphs, footnotes, <ref>)
    ├── 03_harvest_cantons.py       # Concurrent 26-canton harvester (LexWork, SIL, BLV, TI, LexFind)
    ├── 04_analyze_errors.py        # Static, cross-reference, temporal & multilingual analyzer
    ├── 05_verify_official.py       # Quality filters, live HTTP verification & statistics
    ├── 06_lean_verify.py           # Lean 4 batch theorem generator & kernel verifier
    ├── 07_build_dashboard.py       # Explorer generator
    └── 08_build_ghpages.py         # Standalone GitHub Pages builder
```

---

## Reproducing the Lean 4 Formal Proofs

You can re-verify all **490 / 490** formal theorems locally in ~5 seconds with [Lean 4](https://lean-lang.org/):

```bash
mkdir -p lean/build
lean -o lean/build/SwissLawAudit.olean lean/SwissLawAudit.lean
LEAN_PATH=lean/build lean lean/proofs/Proofs_001.lean
LEAN_PATH=lean/build lean lean/proofs/Proofs_002.lean
LEAN_PATH=lean/build lean lean/proofs/Proofs_003.lean
```

*(Note: As in DVNS Law, Lean guarantees logical soundness of each theorem given the extracted, official-source-verified facts — it does not formally verify upstream HTML/PDF/XML parsing.)*

## Reproducing the Full Pipeline

```bash
pip install -r requirements.txt
python3 scripts/01_harvest_fedlex.py
python3 scripts/02_parse_fedlex.py
python3 scripts/03_harvest_cantons.py
python3 scripts/04_analyze_errors.py
python3 scripts/05_verify_official.py
python3 scripts/06_lean_verify.py
python3 scripts/08_build_ghpages.py
```

## Data Sources & Licensing

* **Federal legislation**: [Fedlex](https://www.fedlex.admin.ch) SPARQL endpoint (`fedlex.data.admin.ch/sparqlendpoint`) and LegalDocML / Akoma Ntoso XML.
* **Cantonal legislation**: Official cantonal portals via **LexWork** (17 cantons: AG, AI, AR, BL, BS, FR, GL, LU, NW, OW, SG, SH, SO, TG, UR, VS, ZG), **SIL** (GE, NE), **Base législative vaudoise** (VD), **RLeggi** (TI), and **LexFind** (BE, GR, JU, SZ, ZH).
* **Copyright**: Under **Art. 5(1)(a) & (2) of the Swiss Copyright Act (URG, SR 231.1)**, Swiss laws, ordinances, treaties, official collections, and official translations are not protected by copyright (public domain). Code in this repository is licensed under the **MIT License**.
