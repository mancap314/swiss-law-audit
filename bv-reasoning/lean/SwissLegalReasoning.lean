/-
  SwissLegalReasoning.lean
  Route C doctrinal & legal-reasoning framework for Swiss Public Law in Lean 4:
  1. Deontic norm modalities (Obligation, Permission, Prohibition) and conflict detection
  2. Swiss norm hierarchy & federal supremacy (Art. 49 BV, SR 101:
     Bundesrecht bricht kantonales Recht) with defeasible conflict resolution
     (lex superior > lex specialis > lex posterior)
  3. Fundamental rights restriction test (Art. 36 BV: legal basis, public interest,
     proportionality, and inviolable core essence / Kerngehalt)
  4. Equal-authenticity multilingual doctrine (Art. 14 Abs. 1 PublG, SR 170.512:
     DE = FR = IT) proving textual undecidability of trilingual modal flips
-/

namespace SwissLegalReasoning

-- =========================================================================
-- 1. Deontic Norm Logic & Conflict Detection
-- =========================================================================

/-- Core deontic modalities of a legal norm governing an action. -/
inductive Modality where
  | obligation  : Modality  -- Muss / doit / deve (mandatory)
  | permission  : Modality  -- Kann / darf / può (discretionary / permitted)
  | prohibition : Modality  -- Darf nicht / interdit / vietato (forbidden)
  deriving DecidableEq, Repr

/-- Two modalities are strictly contradictory if one requires or permits what
    the other forbids, or if one makes mandatory what the other leaves discretionary. -/
def modalitiesConflict : Modality -> Modality -> Bool
  | .obligation,  .prohibition => true
  | .prohibition, .obligation  => true
  | .permission,  .prohibition => true
  | .prohibition, .permission  => true
  | .obligation,  .permission  => true
  | .permission,  .obligation  => true
  | _,            _            => false

/-- Deontic conflict is irreflexive: a modality never conflicts with itself. -/
theorem modalitiesConflict_irrefl (m : Modality) :
    modalitiesConflict m m = false := by
  cases m <;> rfl

/-- Deontic conflict is symmetric. -/
theorem modalitiesConflict_symm (m1 m2 : Modality) :
    modalitiesConflict m1 m2 = modalitiesConflict m2 m1 := by
  cases m1 <;> cases m2 <;> rfl

-- =========================================================================
-- 2. Swiss Norm Hierarchy & Defeasible Conflict Resolution (Art. 49 BV)
-- =========================================================================

/-- Constitutional and legislative hierarchy in Switzerland (Art. 49 BV). -/
inductive NormRank where
  | municipalOrdinance : NormRank  -- Gemeinderecht (rank 1)
  | cantonalOrdinance  : NormRank  -- Kantonale Verordnung (rank 2)
  | cantonalAct        : NormRank  -- Kantonales Gesetz (rank 3)
  | cantonalConst      : NormRank  -- Kantonsverfassung (rank 4)
  | federalOrdinance   : NormRank  -- Bundesverordnung (rank 5)
  | federalAct         : NormRank  -- Bundesgesetz (rank 6)
  | federalConst       : NormRank  -- Bundesverfassung, SR 101 (rank 7)
  deriving DecidableEq, Repr

def rankValue : NormRank -> Nat
  | .municipalOrdinance => 1
  | .cantonalOrdinance  => 2
  | .cantonalAct        => 3
  | .cantonalConst      => 4
  | .federalOrdinance   => 5
  | .federalAct         => 6
  | .federalConst       => 7

def isFederal : NormRank -> Bool
  | .federalOrdinance | .federalAct | .federalConst => true
  | _ => false

def isCantonalOrMunicipal : NormRank -> Bool
  | .federalOrdinance | .federalAct | .federalConst => false
  | _ => true

/-- A concrete legal norm with hierarchy rank, specificity level (higher = more specific),
    enactment date (YYYYMMDD), and deontic modality. -/
structure Norm where
  rank        : NormRank
  specificity : Nat       -- Higher = lex specialis
  enactedYmd  : Nat       -- Higher = lex posterior (e.g. 20260101)
  modality    : Modality
  deriving DecidableEq, Repr

/-- Defeasible Swiss conflict-resolution precedence (`overrides n1 n2 = true` iff `n1`
    defeats `n2` under lex superior > lex specialis > lex posterior). -/
def overrides (n1 n2 : Norm) : Bool :=
  if rankValue n1.rank != rankValue n2.rank then
    rankValue n1.rank > rankValue n2.rank
  else if n1.specificity != n2.specificity then
    n1.specificity > n2.specificity
  else
    n1.enactedYmd > n2.enactedYmd

/-- Outcome of resolving two norms on the same legal question. -/
inductive Resolution where
  | consistent   : Modality -> Resolution  -- Both norms agree
  | defeatedBy1  : Modality -> Resolution  -- Norm 1 overrides Norm 2
  | defeatedBy2  : Modality -> Resolution  -- Norm 2 overrides Norm 1
  | unresolvable : Resolution              -- Genuine antinomy (same rank, specificity, date)
  deriving DecidableEq, Repr

def resolveNorms (n1 n2 : Norm) : Resolution :=
  if !modalitiesConflict n1.modality n2.modality then
    .consistent n1.modality
  else if overrides n1 n2 then
    .defeatedBy1 n1.modality
  else if overrides n2 n1 then
    .defeatedBy2 n2.modality
  else
    .unresolvable

/-- Theorem 1 (Art. 49 Abs. 1 BV — Federal Supremacy / Bundesrecht bricht kantonales Recht):
    Any federal norm (Constitution, Act, or Ordinance) strictly overrides any
    cantonal or municipal norm, regardless of specificity or enactment date. -/
theorem art49_federal_supremacy (nFed nSub : Norm)
    (hFed : isFederal nFed.rank = true)
    (hSub : isCantonalOrMunicipal nSub.rank = true) :
    overrides nFed nSub = true := by
  cases h1 : nFed.rank <;> cases h2 : nSub.rank <;>
    simp_all [isFederal, isCantonalOrMunicipal, overrides, rankValue]

/-- Theorem 2 (Asymmetry of Defeasible Precedence):
    Two norms can never mutually override each other (cycle-free conflict resolution). -/
theorem overrides_asymm (n1 n2 : Norm) (h : overrides n1 n2 = true) :
    overrides n2 n1 = false := by
  simp only [overrides] at h ⊢
  by_cases hr : rankValue n1.rank = rankValue n2.rank
  · simp only [hr, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte] at h ⊢
    by_cases hs : n1.specificity = n2.specificity
    · simp only [hs, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte, decide_eq_true_eq] at h ⊢
      simp only [decide_eq_false_iff_not]
      omega
    · have hs1 : (n1.specificity != n2.specificity) = true := by simp [hs]
      have hs2 : (n2.specificity != n1.specificity) = true := by
        simp [Ne.symm hs]
      simp only [hs1, ↓reduceIte, decide_eq_true_eq] at h
      simp only [hs2, ↓reduceIte, decide_eq_false_iff_not]
      omega
  · have hr1 : (rankValue n1.rank != rankValue n2.rank) = true := by simp [hr]
    have hr2 : (rankValue n2.rank != rankValue n1.rank) = true := by
      simp [Ne.symm hr]
    simp only [hr1, ↓reduceIte, decide_eq_true_eq] at h
    simp only [hr2, ↓reduceIte, decide_eq_false_iff_not]
    omega

/-- Theorem 3 (Lex Specialis at Equal Rank):
    At equal constitutional rank, a strictly more specific norm defeats a general norm
    even if the general norm was enacted later. -/
theorem lex_specialis_beats_lex_posterior (nSpec nGen : Norm)
    (hRank : nSpec.rank = nGen.rank)
    (hSpec : nSpec.specificity > nGen.specificity) :
    overrides nSpec nGen = true := by
  simp only [overrides, hRank, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte]
  have hne : (nSpec.specificity != nGen.specificity) = true := by
    simp only [bne_iff_ne, ne_eq]
    omega
  simp only [hne, ↓reduceIte, decide_eq_true_eq]
  exact hSpec

-- =========================================================================
-- 3. Fundamental Rights Restriction Test (Art. 36 BV, SR 101)
-- =========================================================================

/-- Four cumulative constitutional conditions for restricting a fundamental right
    under Art. 36 BV (SR 101). -/
structure RestrictionCase where
  hasLegalBasis     : Bool  -- Art. 36 Abs. 1: gesetzliche Grundlage
  isSevere          : Bool  -- Art. 36 Abs. 1 Satz 2: schwerwiegender Eingriff
  inFormalStatute   : Bool  -- Art. 36 Abs. 1 Satz 2: im Gesetz selbst vorgesehen
  emergencyClause   : Bool  -- Art. 36 Abs. 1 Satz 3: polizeiliche Generalklausel
  hasPublicInterest : Bool  -- Art. 36 Abs. 2: öffentliches Interesse / Schutz Dritter
  isSuitable        : Bool  -- Art. 36 Abs. 3: Eignung
  isNecessary       : Bool  -- Art. 36 Abs. 3: Erforderlichkeit
  isBalanced        : Bool  -- Art. 36 Abs. 3: Zumutbarkeit (Verhältnismässigkeit i.e.S.)
  preservesCore     : Bool  -- Art. 36 Abs. 4: Kerngehalt unantastbar
  deriving DecidableEq, Repr

/-- Art. 36 Abs. 1 BV: Legal basis requirement (severe restrictions require a formal
    statute unless covered by the emergency clause). -/
def satisfiesLegalBasis (c : RestrictionCase) : Bool :=
  c.emergencyClause || (c.hasLegalBasis && (!c.isSevere || c.inFormalStatute))

/-- Art. 36 Abs. 3 BV: Three-part proportionality test. -/
def isProportional (c : RestrictionCase) : Bool :=
  c.isSuitable && c.isNecessary && c.isBalanced

/-- Art. 36 Abs. 1–4 BV: Overall constitutional validity of a fundamental-rights restriction. -/
def isConstitutionallyValid (c : RestrictionCase) : Bool :=
  satisfiesLegalBasis c && c.hasPublicInterest && isProportional c && c.preservesCore

/-- Theorem 4 (Art. 36 Abs. 4 BV — Inviolability of Core Essence / Kerngehalt):
    No legal basis, emergency clause, public interest, or proportionality argument
    can ever validate a restriction that violates the core essence of a fundamental right. -/
theorem art36_core_essence_inviolable (c : RestrictionCase) (h : c.preservesCore = false) :
    isConstitutionallyValid c = false := by
  simp [isConstitutionallyValid, h]

/-- Theorem 5 (Art. 36 Abs. 1 Satz 2 BV — Severe Restriction Requires Formal Statute):
    Outside the emergency clause, a severe restriction based only on an ordinance
    (not a formal statute) is always unconstitutional. -/
theorem art36_severe_needs_formal_statute (c : RestrictionCase)
    (hSev : c.isSevere = true)
    (hNoStat : c.inFormalStatute = false)
    (hNoEmerg : c.emergencyClause = false) :
    isConstitutionallyValid c = false := by
  simp [isConstitutionallyValid, satisfiesLegalBasis, hSev, hNoStat, hNoEmerg]

-- =========================================================================
-- 4. Swiss Multilingual Equal-Authenticity Doctrine (Art. 14 Abs. 1 PublG)
-- =========================================================================

/-- Under Art. 14 Abs. 1 PublG (SR 170.512), German, French, and Italian versions of
    the same federal provision carry identical rank, specificity, and enactment date.
    Theorem 6 proves that any genuine modal flip (e.g. DE/IT `permission` vs. FR
    `obligation`, as in SR 742.161 Art. 47) is strictly unresolvable by formal
    hierarchy alone and requires teleological interpretation. -/
theorem art14_publg_multilingual_flip_unresolvable
    (r : NormRank) (spec ymd : Nat) (m1 m2 : Modality)
    (hConf : modalitiesConflict m1 m2 = true) :
    resolveNorms ⟨r, spec, ymd, m1⟩ ⟨r, spec, ymd, m2⟩ = .unresolvable := by
  simp [resolveNorms, hConf, overrides]

/-- Concrete instantiation: SR 742.161 Art. 47 (DE/IT "kann/può" = permission vs.
    FR "doit" = obligation) is formally proved unresolvable by hierarchy alone. -/
theorem sr_742_161_art47_requires_teleological_resolution :
    resolveNorms
      ⟨.federalOrdinance, 1, 20150101, .permission⟩
      ⟨.federalOrdinance, 1, 20150101, .obligation⟩ = .unresolvable := by
  decide

-- =========================================================================
-- 5. Concrete Federal-vs-Cantonal Conflict Instantiations (Art. 49 Abs. 1 BV)
-- =========================================================================

/-- Concrete Federal-vs-Cantonal Conflict 1 (Art. 49 BV + SR 311.0 Art. 106 StGB):
    Federal Criminal Code Art. 106 Abs. 1 (federal act, 1937) prohibits contravention
    fines exceeding CHF 10,000 unless expressly provided by federal law. Even if a
    cantonal ordinance enacted later (2026) with higher local specificity purports to
    permit a higher fine, Art. 49 Abs. 1 BV formally resolves the conflict in favor
    of the federal prohibition. -/
theorem concrete_art49_stgb_overrides_cantonal_ordinance :
    let federalStgbArt106 : Norm := ⟨.federalAct, 1, 19371221, .prohibition⟩
    let cantonalExcessFine : Norm := ⟨.cantonalOrdinance, 99, 20260101, .permission⟩
    resolveNorms federalStgbArt106 cantonalExcessFine = .defeatedBy1 .prohibition := by
  decide

/-- Concrete Federal-vs-Municipal Conflict 2 (Art. 49 BV + SR 748.941 Art. 32 VLK):
    Federal Aviation Ordinance SR 748.941 Art. 32 (federal ordinance, 2024) grants
    BAZL authorization power for special-category model aircraft. Even if a municipal
    ordinance enacted later (2026) with higher local specificity imposes a blanket
    prohibition, Art. 49 Abs. 1 BV formally resolves the conflict in favor of the
    federal norm. -/
theorem concrete_art49_vlk_overrides_municipal_ban :
    let federalVlkArt32 : Norm := ⟨.federalOrdinance, 1, 20240801, .permission⟩
    let municipalBan    : Norm := ⟨.municipalOrdinance, 50, 20260101, .prohibition⟩
    resolveNorms federalVlkArt32 municipalBan = .defeatedBy1 .permission := by
  decide

end SwissLegalReasoning
