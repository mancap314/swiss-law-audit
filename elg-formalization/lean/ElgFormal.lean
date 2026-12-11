/-
  ElgFormal.lean
  Formal specification and paradox/cliff verification of Swiss Supplementary Benefits Law
  (Bundesgesetz über Ergänzungsleistungen zur Alters-, Hinterlassenen- und Invalidenversicherung,
   ELG, SR 831.30, Art. 9, 9a, 10, 11 — 2026 active consolidation).

  All monetary amounts are exact integer CHF (Nat).
-/

namespace SwissElg2026

-- =========================================================================
-- 1. Statutory Parameters (2026 Active Consolidation, SR 831.30)
-- =========================================================================

-- Art. 9a Abs. 1: Strict wealth eligibility thresholds ("unterhalb")
def wealthThresholdSingle  : Nat := 100000
def wealthThresholdMarried : Nat := 200000

-- Art. 10 Abs. 1 lit. a: Annual general living expenses (zu Hause lebende Personen)
def livingSingle  : Nat := 20670
def livingMarried : Nat := 31005

-- Art. 10 Abs. 1 lit. b: Annual rent ceilings by region (1 = urban, 2 = town, 3 = rural)
def rentSingle (region : Nat) : Nat :=
  match region with
  | 1 => 18900
  | 2 => 18300
  | _ => 16680

def rentSecondPersonSupplement (region : Nat) : Nat :=
  match region with
  | 1 => 3420
  | 2 => 3420
  | _ => 3480

-- Art. 11 Abs. 1 lit. a: Earned income exemption & 2/3 inclusion rate
def earnedExemptionSingle  : Nat := 1300
def earnedExemptionMarried : Nat := 1950

-- Art. 11 Abs. 1 lit. c: Asset exemption & home exemption
def assetExemptionSingle  : Nat := 30000
def assetExemptionMarried : Nat := 50000
def homeExemption         : Nat := 112500

-- =========================================================================
-- 2. Core ELG Calculation Rules (Art. 9, 9a, 10, 11 ELG)
-- =========================================================================

structure Household where
  married          : Bool
  isAhvRetiree     : Bool   -- true => 1/10 asset consumption; false (IV) => 1/15
  region           : Nat    -- 1, 2, or 3
  actualRent       : Nat
  kvgLumpSum       : Nat    -- Art. 10 Abs. 3 lit. d cantonal health insurance lump sum
  pensionIncome    : Nat    -- AHV/IV + Pillar 2 (excluding 13th AHV per Art. 11 Abs. 3 lit. i)
  earnedIncome     : Nat
  liquidWealth     : Nat    -- Net wealth excluding owner-occupied home
  ownerHomeValue   : Nat    -- Net equity in owner-occupied home (0 if renter)
  deriving DecidableEq, Repr

/-- Art. 9a Abs. 1 & 2: Eligibility requires liquidWealth < threshold.
    Crucially, Art. 9a Abs. 2 excludes owner-occupied real estate from this threshold! -/
def meetsWealthThreshold (h : Household) : Bool :=
  let thr := if h.married then wealthThresholdMarried else wealthThresholdSingle
  h.liquidWealth < thr

/-- Art. 10: Recognized annual expenses (living + capped rent + KVG lump sum). -/
def recognizedExpenses (h : Household) : Nat :=
  let living := if h.married then livingMarried else livingSingle
  let rentCap := if h.married then rentSingle h.region + rentSecondPersonSupplement h.region
                 else rentSingle h.region
  living + min h.actualRent rentCap + h.kvgLumpSum

/-- Art. 11 Abs. 1: Countable annual income (pension + 2/3 earned above exemption + asset consumption). -/
def countableIncome (h : Household) : Nat :=
  let earnEx := if h.married then earnedExemptionMarried else earnedExemptionSingle
  let countableEarned := ((h.earnedIncome - earnEx) * 2) / 3
  let countableHome := h.ownerHomeValue - homeExemption
  let totalForAsset := h.liquidWealth + countableHome
  let assetEx := if h.married then assetExemptionMarried else assetExemptionSingle
  let excessWealth := totalForAsset - assetEx
  let assetConsumption := if h.isAhvRetiree then excessWealth / 10 else excessWealth / 15
  h.pensionIncome + countableEarned + assetConsumption

/-- Art. 9 Abs. 1: Annual EL = max(expenses - income, 60% of KVG lump sum) when eligible and expenses > income. -/
def annualElBenefit (h : Household) : Nat :=
  if !meetsWealthThreshold h then 0
  else
    let exp := recognizedExpenses h
    let inc := countableIncome h
    if exp <= inc then 0
    else
      let gap := exp - inc
      let minEl := (h.kvgLumpSum * 60) / 100
      max gap minEl

-- =========================================================================
-- 3. Formal Verification Theorems (All Proved in Pure Lean 4 Kernel)
-- =========================================================================

-- Baseline single AHV retiree in Region 1 (Zurich/Geneva), rent 18,900, KVG 6,000, AHV pension 21,000
def singleRetiree (liquid home : Nat) : Household :=
  ⟨false, true, 1, 18900, 6000, 21000, 0, liquid, home⟩

-- 3.1 BRUTAL WEALTH CLIFF (Art. 9a Abs. 1): CHF 1 more savings destroys > CHF 17,500/year in benefits!
theorem wealth_cliff_single_100k :
    annualElBenefit (singleRetiree 99999 0) == 17571 &&
    annualElBenefit (singleRetiree 100000 0) == 0 := by decide

theorem wealth_cliff_single_exceeds_17000x :
    annualElBenefit (singleRetiree 99999 0) - annualElBenefit (singleRetiree 100000 0) > 17000 := by decide

-- Married couple wealth cliff at CHF 200,000 (Region 1, rent 22,320, KVG 12,000, pensions 32,000)
def marriedRetirees (liquid : Nat) : Household :=
  ⟨true, true, 1, 22320, 12000, 32000, 0, liquid, 0⟩

theorem wealth_cliff_married_200k :
    annualElBenefit (marriedRetirees 199999) == 18326 &&
    annualElBenefit (marriedRetirees 200000) == 0 := by decide

-- 3.2 HOMEOWNER VS. RENTER PARADOX (Art. 9a Abs. 2):
-- A retiree owning a CHF 250,000 home + CHF 50,000 cash (total wealth CHF 300,000) receives CHF 8,820/yr in EL,
-- while a renter with only CHF 100,000 cash (3x poorer!) is COMPLETELY DISQUALIFIED (CHF 0)!
theorem homeowner_vs_renter_paradox :
    annualElBenefit (singleRetiree 50000 250000) == 8820 &&
    annualElBenefit (singleRetiree 100000 0) == 0 := by decide

-- 3.3 MINIMUM EL INCOME CLIFF (Art. 9 Abs. 1 — Poverty Trap):
-- Expenses = 20,670 + 18,900 + 6,000 = 45,570.
-- At pension = 45,569 (gap = CHF 1), EL jumps to 60% of KVG = CHF 3,600!
-- At pension = 45,570 (+CHF 1 income), EL drops to CHF 0!
def nearBreakevenRetiree (pension : Nat) : Household :=
  ⟨false, true, 1, 18900, 6000, pension, 0, 0, 0⟩

theorem minimum_el_poverty_trap_cliff :
    annualElBenefit (nearBreakevenRetiree 45569) == 3600 &&
    annualElBenefit (nearBreakevenRetiree 45570) == 0 := by decide

-- 3.4 MARRIAGE PENALTY IN LIVING ALLOWANCE (Art. 10 Abs. 1 lit. a):
-- Two unmarried single retirees get 2 * 20,670 = 41,340; married couple gets only 31,005 (-10,335 CHF/yr).
theorem elg_marriage_living_penalty :
    2 * livingSingle - livingMarried == 10335 := by decide

-- 3.5 REGION 3 RENT SUPPLEMENT ANOMALY (Art. 10 Abs. 1 lit. b):
-- Rural Region 3 receives a strictly higher 2nd-person rent supplement (CHF 3,480)
-- than expensive urban Region 1 (Zurich/Geneva, CHF 3,420).
theorem region3_second_person_rent_anomaly :
    rentSecondPersonSupplement 3 > rentSecondPersonSupplement 1 := by decide

end SwissElg2026
