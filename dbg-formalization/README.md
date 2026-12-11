# Formal Verification of Swiss Direct Federal Tax (`DBG`, `SR 642.11`, Art. 16–36)

A standalone Lean 4 formalization and exhaustive property audit of the **2026 active consolidation** of Switzerland's Direct Federal Tax Act (**Bundesgesetz über die direkte Bundessteuer**, `SR 642.11`, Art. 16–36 + `VKalP` `SR 642.119.2`, in force Jan 1, 2026).

All monetary values in [`lean/DbgFormal.lean`](lean/DbgFormal.lean) are modeled in exact integer **Rappen** (`1 CHF = 100 Rp`) with zero floating-point approximation, and every theorem is verified in the pure Lean 4 kernel via `by decide` in GitHub Actions CI.

---

## Key Formal Findings (2026 Statutory Text)

### 1. Low-Income Marginal Tax Cliff (`Art. 36 Abs. 3 DBG`) — **25.41% > Billionaire 11.50%**
- `Art. 36 Abs. 3` waives tax amounts strictly below **CHF 25.00**.
- **Single (`Art. 36 Abs. 1`):** At CHF 18,400 taxable income, raw tax is CHF 24.64 → waived to **CHF 0.00**. At **CHF 18,500** (`+CHF 100`), tax jumps to **CHF 25.41** — an effective **25.41% marginal tax rate**, more than **double** the 11.50% marginal rate paid above CHF 794,000.
- **Married (`Art. 36 Abs. 2`):** At CHF 32,100, tax is **CHF 0.00**; at **CHF 32,200**, tax jumps to **CHF 25.00** (**25.00% marginal cliff**).
- *Lean 4 theorems:* `low_income_cliff_single`, `low_income_cliff_exceeds_top_rate_single`, `low_income_cliff_married`.

### 2. Regressive Top Marginal Rate Inversion (`Art. 36 Abs. 1 & 2 DBG`)
- To avoid breaching the **11.5% constitutional ceiling** (`Art. 128 Abs. 1 lit. a BV`), the marginal tax rate peaks *below* the top bracket and then **drops**:
  - **Single:** Peaks at **13.20%** (CHF 185,100–793,900), steps at **11.85%** (CHF 793,900–794,000), then **drops to 11.50%** above CHF 794,000.
  - **Married:** Peaks at **13.00%** (CHF 152,400–941,300), steps at **12.00%** (CHF 941,300–941,400), then **drops to 11.50%** above CHF 941,400.
- *Lean 4 theorems:* `top_marginal_rate_inversion_single`, `top_marginal_rate_inversion_married`.

### 3. Statutory Bracket Rounding Discontinuities (`Art. 36 Abs. 1 DBG`)
Three bracket boundaries in the printed 2026 single tariff disagree slightly with the cumulative sum of the preceding bracket:
- **CHF 43,500:** `138.60 + 103 × 0.88 = CHF 229.24`, printed as **CHF 229.20** (`-4 Rp`)
- **CHF 76,200:** `612.00 + 182 × 2.97 = CHF 1,152.54`, printed as **CHF 1,152.50** (`-4 Rp`)
- **CHF 82,100:** `1,152.50 + 59 × 5.94 = CHF 1,502.96`, printed as **CHF 1,502.95** (`-1 Rp`)
- *Lean 4 theorems:* `single_bracket_discontinuity_43500`, `single_bracket_discontinuity_76200`, `single_bracket_discontinuity_82100`.

### 4. Formal Proof of Swiss Marriage Penalty (*Heiratsstrafe*) & Marriage Bonus (*Heiratsbonus*)
Using the exact 2026 tariffs plus `Art. 33 Abs. 1 lit. g` (insurance caps CHF 3,700 vs. 2 × CHF 1,800), `Art. 33 Abs. 2` (dual-earner deduction), and `Art. 35 Abs. 1 lit. c` (CHF 2,800 married deduction), `Art. 36` violates marriage neutrality in **both** directions:

| Combined Net Income (CHF) | Equal Split (50/50) Married vs. Unmarried | Single Earner (100/0) Married vs. Unmarried |
| ---: | ---: | ---: |
| 60,000 | **-CHF 103.20** (bonus) | **-CHF 378.94** (bonus) |
| 100,000 | **+CHF 234.44** (penalty) | **-CHF 1,060.55** (bonus) |
| 150,000 | **+CHF 1,454.12** (penalty) | **-CHF 2,128.55** (bonus) |
| 200,000 | **+CHF 4,070.90** (penalty) | **-CHF 1,630.75** (bonus) |
| 300,000 | **+CHF 8,446.90** (penalty) | **-CHF 1,830.75** (bonus) |
| **374,000** *(peak penalty)* | **+CHF 9,922.50** (penalty) | **-CHF 1,978.75** (bonus) |
| 500,000 | **+CHF 9,670.50** (penalty) | **-CHF 2,230.75** (bonus) |
| **795,000** *(peak bonus)* | **+CHF 8,489.50** (penalty) | **-CHF 2,820.75** (bonus) |

- *Lean 4 theorems:* `marriage_penalty_100k_100k`, `marriage_penalty_150k_150k`, `marriage_bonus_200k_0`.

### 5. Deduction Cliffs & Literal Drafting Ambiguities (`Art. 33 Abs. 2` & `Art. 33a`)
- **Charitable donation cliff (`Art. 33a`):** Donating CHF 99 yields a **CHF 0** deduction; donating CHF 100 (`+CHF 1`) yields a **CHF 100** deduction (`charitable_donation_cliff`).
- **Dual-earner literal text overshoot (`Art. 33 Abs. 2`):** The statutory text states *"vom niedrigeren Erwerbseinkommen 50 Prozent, jedoch mindestens 8600 Franken"* without explicitly stating the administrative cap at the lower income itself — literally reading the text gives an CHF 8,600 deduction on CHF 1,000 of income (`dual_earner_literal_exceeds_income`).

### 6. Verified Positive Invariants (0 Violations)
- **Global monotonicity:** Both single and married tariffs are monotonically non-decreasing across all 20,001 100-CHF steps from CHF 0 to CHF 2,000,000.
- **Constitutional 11.5% ceiling (`Art. 128 Abs. 1 lit. a BV`):** **0 violations** across CHF 0–2,000,000 (max average rate = exact **11.50%**; Lean 4 proved at CHF 1M and CHF 10M).

---

## Reproducing Locally

```bash
# Run exhaustive 20,001-point property scanner (Node.js 18+)
node dbg-formalization/scripts/verify_dbg_properties.mjs

# Compile and verify all Lean 4 theorems
lean dbg-formalization/lean/DbgFormal.lean
```
