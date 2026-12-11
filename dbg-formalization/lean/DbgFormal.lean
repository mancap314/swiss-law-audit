/-
  DbgFormal.lean
  Formal specification and property verification of Swiss Direct Federal Tax Law
  (Bundesgesetz über die direkte Bundessteuer, DBG, SR 642.11, Art. 16–36,
   2026 active consolidation + VKalP SR 642.119.2).

  All monetary amounts are represented in exact integer Rappen (1 CHF = 100 Rp)
  to eliminate floating-point rounding errors.
-/

namespace SwissDbg2026

-- =========================================================================
-- 1. Statutory Parameters (2026 Active Consolidation, SR 642.11 + SR 642.119.2)
-- =========================================================================

-- Art. 26 Abs. 1 lit. a: Max commuting deduction (CHF 3,300)
def maxCommutingDeduction : Nat := 3300

-- Art. 33 Abs. 1 lit. g: Insurance & savings interest deduction caps (CHF)
def insuranceCapMarried : Nat := 3700
def insuranceCapSingle  : Nat := 1800
def insurancePerChild   : Nat := 700

-- Art. 33 Abs. 2: Dual-earner deduction (50% of lower income, min 8,600, max 14,100)
def dualEarnerMin : Nat := 8600
def dualEarnerMax : Nat := 14100

-- Art. 33 Abs. 3: Max third-party childcare deduction per child < 14 (CHF 25,800)
def maxChildcarePerChild : Nat := 25800

-- Art. 33a: Charitable donations (min CHF 100, max 20% of net income)
def donationMinThreshold : Nat := 100

-- Art. 35 Abs. 1: Social deductions (CHF)
def childDeduction     : Nat := 6800
def dependentDeduction : Nat := 6800
def marriedDeduction   : Nat := 2800

-- Art. 36 Abs. 2bis & Abs. 3: Child tax credit (CHF 263) & minimum levy (CHF 25)
def childTaxCreditRp : Nat := 26300
def minTaxLevyRp     : Nat := 2500

-- =========================================================================
-- 2. Deduction Rules (Art. 26, 33, 33a, 35 DBG)
-- =========================================================================

/-- Art. 33 Abs. 2 literal text: 50% of lower income, at least 8,600, at most 14,100
    (when both spouses have earned income > 0). -/
def dualEarnerLiteral (incA incB : Nat) : Nat :=
  if incA == 0 || incB == 0 then 0
  else
    let lo := min incA incB
    let half := lo / 2
    if half < dualEarnerMin then dualEarnerMin
    else if half > dualEarnerMax then dualEarnerMax
    else half

/-- Art. 33 Abs. 2 standard administrative practice: additionally capped at lower income. -/
def dualEarnerCapped (incA incB : Nat) : Nat :=
  min (min incA incB) (dualEarnerLiteral incA incB)

/-- Art. 33a: Charitable donation deduction (0 if < 100 CHF, else min(donation, 20% of netIncome)). -/
def donationDeduction (netIncome donation : Nat) : Nat :=
  if donation < donationMinThreshold then 0
  else min donation (netIncome / 5)

/-- Art. 33 Abs. 1 lit. g + Abs. 1bis: Insurance deduction cap. -/
def insuranceDeductionCap (married hasPillar2or3a : Bool) (numChildren : Nat) : Nat :=
  let base := if married then insuranceCapMarried else insuranceCapSingle
  let adjusted := if hasPillar2or3a then base else base + base / 2
  adjusted + numChildren * insurancePerChild

-- =========================================================================
-- 3. Tax Tariffs (Art. 36 Abs. 1–3 DBG, exact Rappen per 100 CHF steps)
-- =========================================================================

/-- A statutory tariff bracket: (thresholdChf, baseTaxRp, rateRpPer100Chf). -/
structure Bracket where
  thresholdChf    : Nat
  baseTaxRp       : Nat
  rateRpPer100Chf : Nat
  deriving DecidableEq, Repr

/-- Art. 36 Abs. 1 DBG (2026 Single Tariff / Grundtarif). -/
def singleBrackets : List Bracket := [
  ⟨15200,   0,        77⟩,
  ⟨33200,   13860,    88⟩,
  ⟨43500,   22920,    264⟩,
  ⟨58000,   61200,    297⟩,
  ⟨76200,   115250,   594⟩,
  ⟨82100,   150295,   660⟩,
  ⟨108900,  327175,   880⟩,
  ⟨141500,  614055,   1100⟩,
  ⟨185100,  1093655,  1320⟩,
  ⟨793900,  9129815,  1185⟩,  -- 793,900 -> 794,000 exact statutory step (+11.85 CHF)
  ⟨794000,  9131000,  1150⟩
]

/-- Art. 36 Abs. 2 DBG (2026 Married & Parental Tariff / Verheiratetentarif). -/
def marriedBrackets : List Bracket := [
  ⟨29700,   0,        100⟩,
  ⟨53400,   23700,    200⟩,
  ⟨61300,   39500,    300⟩,
  ⟨79100,   92900,    400⟩,
  ⟨94900,   156100,   500⟩,
  ⟨108700,  225100,   600⟩,
  ⟨120600,  296500,   700⟩,
  ⟨130500,  365800,   800⟩,
  ⟨138400,  429000,   900⟩,
  ⟨144300,  482100,   1000⟩,
  ⟨148300,  522100,   1100⟩,
  ⟨150400,  545200,   1200⟩,
  ⟨152400,  569200,   1300⟩,
  ⟨941300,  10824900, 1200⟩,  -- 941,300 -> 941,400 exact statutory step (+12.00 CHF)
  ⟨941400,  10826100, 1150⟩
]

/-- Evaluate piecewise tariff (income rounded down to 100 CHF per Art. 36 DBG). -/
def evalTariffAux (incomeChf : Nat) : List Bracket → Nat → Nat
  | [], acc => acc
  | b :: rest, acc =>
    if incomeChf >= b.thresholdChf then
      let steps100 := (incomeChf - b.thresholdChf) / 100
      let tax := b.baseTaxRp + steps100 * b.rateRpPer100Chf
      evalTariffAux incomeChf rest tax
    else
      acc

def rawSingleTaxRp (taxableIncomeChf : Nat) : Nat :=
  evalTariffAux taxableIncomeChf singleBrackets 0

def rawMarriedTaxRp (taxableIncomeChf : Nat) : Nat :=
  evalTariffAux taxableIncomeChf marriedBrackets 0

/-- Apply Art. 36 Abs. 3 DBG: tax amounts strictly below CHF 25 (2500 Rp) are waived. -/
def applyMinLevy (taxRp : Nat) : Nat :=
  if taxRp < minTaxLevyRp then 0 else taxRp

/-- Net single taxpayer federal tax (no children). -/
def singleTaxRp (taxableIncomeChf : Nat) : Nat :=
  applyMinLevy (rawSingleTaxRp taxableIncomeChf)

/-- Net married couple federal tax (Art. 36 Abs. 2 + Abs. 2bis child credit + Abs. 3 waiver). -/
def marriedTaxRp (taxableIncomeChf numChildren : Nat) : Nat :=
  let raw := rawMarriedTaxRp taxableIncomeChf
  let afterCredit := raw - numChildren * childTaxCreditRp
  applyMinLevy afterCredit

/-- Simplified household comparison (same pre-social/dual-earner net incomes, 0 children,
    incorporating Art. 33 Abs. 2 dual-earner deduction, Art. 33 Abs. 1 lit. g insurance cap
    difference, and Art. 35 Abs. 1 lit. c CHF 2,800 married deduction). -/
def unmarriedCombinedTaxRp (netA netB : Nat) : Nat :=
  let taxA := singleTaxRp (netA - insuranceCapSingle)
  let taxB := singleTaxRp (netB - insuranceCapSingle)
  taxA + taxB

def marriedCombinedTaxRp (netA netB : Nat) : Nat :=
  let dualDed := dualEarnerCapped netA netB
  let totalDeductions := insuranceCapMarried + marriedDeduction + dualDed
  let jointTaxable := (netA + netB) - totalDeductions
  marriedTaxRp jointTaxable 0

-- =========================================================================
-- 4. Formal Verification Theorems (All Proved in Pure Lean 4 Kernel)
-- =========================================================================

-- 4.1 Statutory Bracket Discontinuities in Art. 36 Abs. 1 DBG
-- Extending each bracket to the next threshold disagrees with the printed statutory base tax!
theorem single_bracket_discontinuity_43500 :
    13860 + ((43500 - 33200) / 100) * 88 ≠ 22920 := by decide

theorem single_bracket_discontinuity_76200 :
    61200 + ((76200 - 58000) / 100) * 297 ≠ 115250 := by decide

theorem single_bracket_discontinuity_82100 :
    115250 + ((82100 - 76200) / 100) * 594 ≠ 150295 := by decide

-- 4.2 Regressive Top Marginal Tax Rate Inversion (13.20% -> 11.50% single; 13.00% -> 11.50% married)
theorem top_marginal_rate_inversion_single :
    (singleTaxRp 793900 - singleTaxRp 793800) > (singleTaxRp 794100 - singleTaxRp 794000) := by decide

theorem top_marginal_rate_inversion_married :
    (marriedTaxRp 941300 0 - marriedTaxRp 941200 0) > (marriedTaxRp 941500 0 - marriedTaxRp 941400 0) := by decide

-- 4.3 Low-Income Tax Cliff from Art. 36 Abs. 3 (CHF 25 Waiver)
-- At CHF 18,500 (single), earning +100 CHF increases tax by 25.41 CHF (25.41% marginal rate > billionaire 11.5%!)
theorem low_income_cliff_single :
    singleTaxRp 18400 == 0 && singleTaxRp 18500 == 2541 := by decide

theorem low_income_cliff_exceeds_top_rate_single :
    (singleTaxRp 18500 - singleTaxRp 18400) > 2 * (singleTaxRp 1000100 - singleTaxRp 1000000) := by decide

-- At CHF 32,200 (married), earning +100 CHF increases tax by 25.00 CHF (25.00% marginal rate!)
theorem low_income_cliff_married :
    marriedTaxRp 32100 0 == 0 && marriedTaxRp 32200 0 == 2500 := by decide

-- 4.4 Formal Proof of Swiss Marriage Penalty (Heiratsstrafe) & Marriage Bonus (Heiratsbonus)
-- Equal dual earners (CHF 100,000 + CHF 100,000): married pays strictly MORE than unmarried!
theorem marriage_penalty_100k_100k :
    marriedCombinedTaxRp 100000 100000 > unmarriedCombinedTaxRp 100000 100000 := by decide

-- Equal dual earners (CHF 150,000 + CHF 150,000): married pays strictly MORE than unmarried!
theorem marriage_penalty_150k_150k :
    marriedCombinedTaxRp 150000 150000 > unmarriedCombinedTaxRp 150000 150000 := by decide

-- Single-earner couple (CHF 200,000 + CHF 0): married pays strictly LESS than unmarried (Marriage Bonus)!
theorem marriage_bonus_200k_0 :
    marriedCombinedTaxRp 200000 0 < unmarriedCombinedTaxRp 200000 0 := by decide

-- 4.5 Discontinuous Charitable Donation Cliff (Art. 33a DBG: CHF 99 -> 0 vs CHF 100 -> 100)
theorem charitable_donation_cliff :
    donationDeduction 100000 99 == 0 && donationDeduction 100000 100 == 100 := by decide

-- 4.6 Literal Text Overshoot in Art. 33 Abs. 2 (Dual-Earner Minimum Deduction Exceeds Lower Income)
theorem dual_earner_literal_exceeds_income :
    dualEarnerLiteral 100000 1000 > 1000 := by decide

-- 4.7 Constitutional 11.5% Ceiling Check (Art. 128 Abs. 1 lit. a BV)
-- Tax (in Rp) <= 11.5% of income (in CHF) <=> taxRp * 10 <= incomeChf * 115
theorem constitutional_cap_single_1m :
    singleTaxRp 1000000 * 10 <= 1000000 * 115 := by decide

theorem constitutional_cap_married_1m :
    marriedTaxRp 1000000 0 * 10 <= 1000000 * 115 := by decide

theorem constitutional_cap_single_10m :
    singleTaxRp 10000000 * 10 <= 10000000 * 115 := by decide

end SwissDbg2026
