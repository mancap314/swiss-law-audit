# Formal Verification of Swiss Supplementary Benefits (`ELG`, `SR 831.30`, Art. 9–11)

A standalone Lean 4 formalization and benefit-cliff audit of the **2026 active consolidation** of Switzerland's Federal Supplementary Benefits Act (**Ergänzungsleistungsgesetz**, `SR 831.30`, Art. 9, 9a, 10, 11 — in force Jan 1, 2026).

All 7 theorems in [`lean/ElgFormal.lean`](lean/ElgFormal.lean) are proved in the pure Lean 4 kernel (`by decide`) and continuously verified in GitHub Actions CI.

---

## Key Formal Findings (2026 `ELG`)

### 1. Brutal Wealth Cliffs (`Art. 9a Abs. 1 ELG` — *Vermögensschwelle*)
- **Single retiree (`wealth_cliff_single_100k`):** At **CHF 99,999** net liquid wealth (Region 1, AHV pension CHF 21,000), annual EL is **CHF 17,571**. Saving **CHF 1 more** (`CHF 100,000`) drops EL straight to **CHF 0** — a **1,757,100% marginal wealth tax cliff**.
- **Married couple (`wealth_cliff_married_200k`):** At **CHF 199,999**, annual EL is **CHF 18,326**; at **CHF 200,000** (`+CHF 1`), EL drops to **CHF 0**.

### 2. Homeowner vs. Renter Paradox (`Art. 9a Abs. 2 ELG`)
- Because `Art. 9a Abs. 2` excludes owner-occupied real estate from the CHF 100,000 wealth threshold, a homeowner with **CHF 300,000 total net wealth** (CHF 250,000 home equity + CHF 50,000 cash) receives **CHF 8,820/year** in EL, whereas a **renter** with only **CHF 100,000 cash** (**3× poorer**) is **completely disqualified (CHF 0)** (`homeowner_vs_renter_paradox`).

### 3. Minimum-EL Income Poverty Trap (`Art. 9 Abs. 1 ELG`)
- Whenever recognized expenses exceed countable income by even **CHF 1**, `Art. 9 Abs. 1` guarantees at least **60% of the cantonal health-insurance lump sum** (~CHF 3,600 for a CHF 6,000 lump sum).
- Earning **CHF 1 more** in pension (`CHF 45,569 → CHF 45,570`) drops EL from **CHF 3,600** straight to **CHF 0** — a **360,000% marginal poverty trap** (`minimum_el_poverty_trap_cliff`).

### 4. Marriage Penalty in Living Allowance (`Art. 10 Abs. 1 lit. a`)
- Two unmarried single retirees receive `2 × CHF 20,670 = CHF 41,340` in recognized living expenses; a married couple receives only **CHF 31,005** (**-CHF 10,335/year**, `elg_marriage_living_penalty`).

### 5. Rural vs. Urban Rent Supplement Inversion (`Art. 10 Abs. 1 lit. b`)
- Rural **Region 3** receives a strictly higher 2nd-person rent supplement (**CHF 3,480**) than expensive urban **Region 1** (Zurich/Geneva, **CHF 3,420**, `region3_second_person_rent_anomaly`).
