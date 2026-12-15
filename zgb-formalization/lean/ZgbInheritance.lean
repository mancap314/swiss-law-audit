/-
  ZgbInheritance.lean
  Executable Lean 4 formalization and property verification of Swiss Inheritance
  and Forced Heirship Law (Schweizerisches Zivilgesetzbuch, ZGB, SR 210,
  Art. 457–473 — active 2026 consolidation, post-2023 Erbrechtsrevision).

  All estate fractions are represented in exact integer eighths (total = 8,
  i.e. 8/8 = 100%) to guarantee exact rational arithmetic with zero rounding.
-/

namespace SwissZgb2026

-- =========================================================================
-- 1. Family Configuration & Estate Share Model (Art. 457–473 ZGB)
-- =========================================================================

/-- Total estate in exact eighths (8/8 = 100%). -/
def estateTotal : Nat := 8

/-- Simplified surviving-heir configuration for statutory & forced-heirship rules. -/
structure Family where
  hasSpouse          : Bool  -- Surviving spouse or registered partner (Art. 462)
  hasDescendants     : Bool  -- First parentela: children / grandchildren (Art. 457)
  hasParents         : Bool  -- Second parentela: parents / siblings (Art. 458)
  hasGrandparents    : Bool  -- Third parentela: grandparents / aunts / uncles (Art. 459)
  divorcePending     : Bool  -- Pending divorce meeting Art. 472 Abs. 1 ZGB criteria
  hasNonCommonChild  : Bool  -- Blended family: at least one non-common descendant (Art. 473)
  deriving DecidableEq, Repr

/-- Breakdown of statutory intestate shares in eighths (Art. 457–466 ZGB). -/
structure StatutoryShares where
  spouse       : Nat
  descendants  : Nat
  parents      : Nat
  grandparents : Nat
  canton       : Nat  -- Art. 466 ZGB (Escheat to Canton / Municipality)
  deriving DecidableEq, Repr

/-- Breakdown of forced heirship (Pflichtteile) in eighths (Art. 470–472 ZGB, post-2023). -/
structure ForcedShares where
  spouse      : Nat
  descendants : Nat
  parents     : Nat  -- Always 0 since 1 Jan 2023 Erbrechtsrevision
  deriving DecidableEq, Repr

-- =========================================================================
-- 2. Statutory Intestate Distribution (Art. 457, 458, 459, 462, 466 ZGB)
-- =========================================================================

/-- Exact statutory intestate shares in eighths of the estate. -/
def statutoryShares (f : Family) : StatutoryShares :=
  if f.hasSpouse then
    if f.hasDescendants then
      -- Art. 462 Ziff. 1: 1/2 spouse, 1/2 descendants
      { spouse := 4, descendants := 4, parents := 0, grandparents := 0, canton := 0 }
    else if f.hasParents then
      -- Art. 462 Ziff. 2: 3/4 spouse, 1/4 parental parentela
      { spouse := 6, descendants := 0, parents := 2, grandparents := 0, canton := 0 }
    else
      -- Art. 462 Ziff. 3: 1/1 spouse (grandparents excluded)
      { spouse := 8, descendants := 0, parents := 0, grandparents := 0, canton := 0 }
  else
    if f.hasDescendants then
      -- Art. 457: 1/1 descendants
      { spouse := 0, descendants := 8, parents := 0, grandparents := 0, canton := 0 }
    else if f.hasParents then
      -- Art. 458: 1/1 parental parentela
      { spouse := 0, descendants := 0, parents := 8, grandparents := 0, canton := 0 }
    else if f.hasGrandparents then
      -- Art. 459: 1/1 grandparental parentela
      { spouse := 0, descendants := 0, parents := 0, grandparents := 8, canton := 0 }
    else
      -- Art. 466: 1/1 Canton or Municipality
      { spouse := 0, descendants := 0, parents := 0, grandparents := 0, canton := 8 }

def totalStatutory (s : StatutoryShares) : Nat :=
  s.spouse + s.descendants + s.parents + s.grandparents + s.canton

-- =========================================================================
-- 3. Forced Heirship & Freely Disposable Quota (Art. 470, 471, 472, 473 ZGB)
-- =========================================================================

/-- Exact forced heirship (Pflichtteile) in eighths under the 2023/2026 ZGB:
    - Art. 470 Abs. 1 & Art. 471: 1/2 of statutory share for descendants & spouse;
      parents' forced heirship abolished.
    - Art. 472 Abs. 1–2: if divorce proceedings are pending, the surviving spouse
      loses their forced share and all other forced shares are computed as if
      the decedent were unmarried. -/
def forcedShares (f : Family) : ForcedShares :=
  if f.hasSpouse && f.divorcePending then
    -- Art. 472 Abs. 2: compute Pflichtteile as if unmarried
    let unmarried := statutoryShares { f with hasSpouse := false }
    { spouse := 0, descendants := unmarried.descendants / 2, parents := 0 }
  else
    let st := statutoryShares f
    { spouse := st.spouse / 2, descendants := st.descendants / 2, parents := 0 }

def totalForced (fs : ForcedShares) : Nat :=
  fs.spouse + fs.descendants + fs.parents

/-- Freely disposable quota (verfügbare Quote) in eighths (Art. 470 Abs. 1 ZGB). -/
def disposableQuota (f : Family) : Nat :=
  estateTotal - totalForced (forcedShares f)

/-- Art. 473 Abs. 1 ZGB: Usufruct over the entire children's share is only allowed
    vis-à-vis common descendants (no non-common children in a blended family). -/
def canGrantArt473Usufruct (f : Family) : Bool :=
  f.hasSpouse && f.hasDescendants && !f.hasNonCommonChild && !f.divorcePending

-- =========================================================================
-- 4. Formal Verification Theorems (Pure Lean 4 Kernel)
-- =========================================================================

/-- Theorem 1 (Exhaustive Conservation, Art. 457–466 ZGB):
    For every possible family configuration, statutory intestate shares
    always sum to exactly 8/8 (100% of the estate) — no gap, no over-allocation. -/
theorem statutory_shares_sum_to_100 (f : Family) :
    totalStatutory (statutoryShares f) = estateTotal := by
  cases f with
  | mk sp de pa gp dv nc =>
    cases sp <;> cases de <;> cases pa <;> cases gp <;> rfl

/-- Theorem 2 (Post-2023 Reform Disposable Floor, Art. 470–472 ZGB):
    Under the 2023/2026 ZGB reform, total forced heirship never exceeds 4/8 (50%),
    so the testator ALWAYS has a freely disposable quota of at least 50%. -/
theorem forced_shares_at_most_half (f : Family) :
    totalForced (forcedShares f) ≤ 4 := by
  cases f with
  | mk sp de pa gp dv nc =>
    cases sp <;> cases de <;> cases pa <;> cases gp <;> cases dv <;> cases nc <;> decide

theorem disposable_quota_at_least_half (f : Family) :
    disposableQuota f ≥ 4 := by
  cases f with
  | mk sp de pa gp dv nc =>
    cases sp <;> cases de <;> cases pa <;> cases gp <;> cases dv <;> cases nc <;> decide

/-- Theorem 3 (Parents' Forced Heirship Abolished, Art. 470 Abs. 1 ZGB):
    Parents never hold a forced share under active 2026 Swiss law. -/
theorem parents_have_no_forced_share (f : Family) :
    (forcedShares f).parents = 0 := by
  cases f with
  | mk sp de pa gp dv nc =>
    cases sp <;> cases dv <;> rfl

/-- Theorem 4 (Grandparents Excluded by Surviving Spouse, Art. 462 Ziff. 3 ZGB):
    Whenever a spouse survives, the grandparental parentela receives 0. -/
theorem spouse_excludes_grandparents (f : Family) (h : f.hasSpouse = true) :
    (statutoryShares f).grandparents = 0 := by
  cases f with
  | mk sp de pa gp dv nc =>
    cases h
    cases de <;> cases pa <;> rfl

/-- Theorem 5 (Art. 472 Pending-Divorce Cliff with Children):
    When divorce proceedings are pending under Art. 472 ZGB and descendants exist:
    - Without a will (intestate), the spouse STILL inherits 4/8 (50%) under Art. 462.
    - With a will, the spouse's forced share drops to 0/8 (0%), while the
      descendants' forced share DOUBLES from 2/8 (25%) to 4/8 (50%). -/
theorem art472_divorce_cliff_with_children (pa gp nc : Bool) :
    let f : Family := {
      hasSpouse := true, hasDescendants := true, hasParents := pa,
      hasGrandparents := gp, divorcePending := true, hasNonCommonChild := nc
    }
    (statutoryShares f).spouse = 4 ∧
    (forcedShares f).spouse = 0 ∧
    (forcedShares f).descendants = 4 ∧
    disposableQuota f = 4 := by
  cases pa <;> cases gp <;> cases nc <;> decide

/-- Theorem 6 (Art. 472 Pending-Divorce Cliff without Children):
    When divorce proceedings are pending and there are NO descendants,
    the testator's freely disposable quota jumps to 8/8 (100%), even though
    the spouse would still inherit 75% or 100% intestate if no will is written. -/
theorem art472_divorce_cliff_no_children (pa gp nc : Bool) :
    let f : Family := {
      hasSpouse := true, hasDescendants := false, hasParents := pa,
      hasGrandparents := gp, divorcePending := true, hasNonCommonChild := nc
    }
    (statutoryShares f).spouse ≥ 6 ∧
    totalForced (forcedShares f) = 0 ∧
    disposableQuota f = 8 := by
  cases pa <;> cases gp <;> cases nc <;> decide

/-- Theorem 7 (Blended Family Bar on Art. 473 Usufruct):
    In a blended family (at least one non-common child), Art. 473 Abs. 1 usufruct
    over the entire children's share is barred. -/
theorem blended_family_bars_art473 (f : Family) (h : f.hasNonCommonChild = true) :
    canGrantArt473Usufruct f = false := by
  cases f with
  | mk sp de pa gp dv nc =>
    cases h
    cases sp <;> cases de <;> cases dv <;> rfl

/-- Theorem 8 (Per-Stirpes Representation Conservation, Art. 457 Abs. 3 ZGB):
    Splitting a predeceased child's branch share `s` equally among `k` grandchildren
    (with integer remainder `s % k`) conserves the exact branch total:
    `k * (s / k) + s % k = s`. -/
theorem per_stirpes_conservation (s k : Nat) :
    k * (s / k) + s % k = s :=
  Nat.div_add_mod s k

-- =========================================================================
-- 5. Amendment Versioning: Pre-2023 vs. Post-2023 Erbrechtsrevision (AS 2021 312)
-- =========================================================================

/-- Statutory version of ZGB Art. 470–472 (before vs. after the 1 Jan 2023 reform). -/
inductive ZgbVersion where
  | pre2023  : ZgbVersion  -- Before 2023-01-01: descendants 3/4, parents 1/2, no Art. 472
  | post2023 : ZgbVersion  -- From 2023-01-01 (active 2026): descendants 1/2, parents 0, Art. 472
  deriving DecidableEq, Repr

/-- Forced heirship (Pflichtteile) parameterized by statutory version (in exact eighths). -/
def forcedSharesAt (v : ZgbVersion) (f : Family) : ForcedShares :=
  match v with
  | .post2023 => forcedShares f
  | .pre2023 =>
    let st := statutoryShares f
    -- Pre-2023 Art. 471 ZGB:
    --   descendants = 3/4 of statutory share (4/8 -> 3/8; 8/8 -> 6/8)
    --   parents     = 1/2 of statutory share (2/8 -> 1/8; 8/8 -> 4/8)
    --   spouse      = 1/2 of statutory share (4/8 -> 2/8; 6/8 -> 3/8; 8/8 -> 4/8)
    { spouse := st.spouse / 2,
      descendants := (st.descendants * 3) / 4,
      parents := st.parents / 2 }

def disposableQuotaAt (v : ZgbVersion) (f : Family) : Nat :=
  estateTotal - totalForced (forcedSharesAt v f)

/-- Theorem 9 (Amendment Monotonicity — 2023 Erbrechtsrevision):
    For EVERY family configuration, the 1 January 2023 ZGB reform strictly preserved
    or increased the testator's freely disposable quota (never reduced it). -/
theorem reform_2023_never_reduces_disposable_quota (f : Family) :
    disposableQuotaAt .pre2023 f ≤ disposableQuotaAt .post2023 f := by
  cases f with
  | mk sp de pa gp dv nc =>
    cases sp <;> cases de <;> cases pa <;> cases gp <;> cases dv <;> cases nc <;> decide

/-- Theorem 10 (Classic Family Reform Delta — Spouse + Children):
    For a married testator with children (no divorce pending), the 2023 amendment
    increased the freely disposable quota from 3/8 (37.5%) to 4/8 (50%). -/
theorem reform_2023_increases_disposable_with_spouse_and_children (pa gp nc : Bool) :
    let f : Family := {
      hasSpouse := true, hasDescendants := true, hasParents := pa,
      hasGrandparents := gp, divorcePending := false, hasNonCommonChild := nc
    }
    disposableQuotaAt .pre2023 f = 3 ∧ disposableQuotaAt .post2023 f = 4 := by
  cases pa <;> cases gp <;> cases nc <;> decide

/-- Theorem 10b (Unmarried Parent Reform Delta — Doubles Disposable Quota):
    For an unmarried testator with children, the 2023 amendment DOUBLED the
    freely disposable quota from 2/8 (25%) to 4/8 (50%). -/
theorem reform_2023_doubles_disposable_for_unmarried_parent (pa gp nc : Bool) :
    let f : Family := {
      hasSpouse := false, hasDescendants := true, hasParents := pa,
      hasGrandparents := gp, divorcePending := false, hasNonCommonChild := nc
    }
    disposableQuotaAt .pre2023 f = 2 ∧ disposableQuotaAt .post2023 f = 4 := by
  cases pa <;> cases gp <;> cases nc <;> decide

/-- Theorem 11 (Parents' Forced Heirship Abolition Delta):
    For an unmarried testator with surviving parents and no children, the 2023 amendment
    eliminated the parents' 4/8 (50%) forced share, raising disposable quota from 50% to 100%. -/
theorem reform_2023_abolishes_parents_forced_share (gp nc : Bool) :
    let f : Family := {
      hasSpouse := false, hasDescendants := false, hasParents := true,
      hasGrandparents := gp, divorcePending := false, hasNonCommonChild := nc
    }
    (forcedSharesAt .pre2023 f).parents = 4 ∧
    (forcedSharesAt .post2023 f).parents = 0 ∧
    disposableQuotaAt .pre2023 f = 4 ∧
    disposableQuotaAt .post2023 f = 8 := by
  cases gp <;> cases nc <;> decide

end SwissZgb2026
