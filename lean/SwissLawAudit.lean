/-
  SwissLawAudit.lean
  Formal specification of legislative integrity rules for Swiss Federal & Cantonal Law
  (Lean 4 formalization modeled on DVNS Law, extended for Swiss multilingual law).
-/

namespace SwissLawAudit

structure Date where
  year  : Nat
  month : Nat
  day   : Nat
  deriving DecidableEq, Repr

def isLeapYear (y : Nat) : Bool :=
  (y % 4 == 0 && y % 100 != 0) || (y % 400 == 0)

def daysInMonth (y m : Nat) : Nat :=
  match m with
  | 1 | 3 | 5 | 7 | 8 | 10 | 12 => 31
  | 4 | 6 | 9 | 11 => 30
  | 2 => if isLeapYear y then 29 else 28
  | _ => 0

def isValidDate (d : Date) : Bool :=
  d.month >= 1 && d.month <= 12 && d.day >= 1 && d.day <= daysInMonth d.year d.month

def dateLt (a b : Date) : Bool :=
  if a.year != b.year then a.year < b.year
  else if a.month != b.month then a.month < b.month
  else a.day < b.day

def dateLe (a b : Date) : Bool :=
  dateLt a b || a == b

inductive NormStatus where
  | active
  | repealed (repealDate : Date)
  | repealedUndated
  | scheduledRepeal (repealDate : Date)
  | nonexistent
  deriving DecidableEq, Repr

structure CrossRefCheck where
  errorId            : String
  sourceAct          : String
  sourceArt          : String
  targetAct          : String
  targetArt          : Option String
  targetStatus       : NormStatus
  auditDate          : Date
  sourceScheduledFix : Bool
  deriving DecidableEq, Repr

def isBrokenReference (c : CrossRefCheck) : Bool :=
  match c.targetStatus with
  | .active => false
  | .repealed d => isValidDate d && dateLe d c.auditDate
  | .repealedUndated => true
  | .scheduledRepeal d => isValidDate d && dateLt c.auditDate d && !c.sourceScheduledFix
  | .nonexistent => true

structure ImpossibleDateCheck where
  errorId : String
  date    : Date
  deriving DecidableEq, Repr

def isImpossibleDate (c : ImpossibleDateCheck) : Bool :=
  !isValidDate c.date

structure ExpiredDeadlineCheck where
  errorId     : String
  deadline    : Date
  publishedOn : Date
  deriving DecidableEq, Repr

def isExpiredAtPublication (c : ExpiredDeadlineCheck) : Bool :=
  isValidDate c.deadline && isValidDate c.publishedOn && dateLt c.deadline c.publishedOn

structure MultilingualCheck where
  errorId : String
  refsA   : List String
  refsB   : List String
  deriving DecidableEq, Repr

def isMultilingualDivergence (c : MultilingualCheck) : Bool :=
  c.refsA != c.refsB

structure DuplicateNumberCheck where
  errorId     : String
  occurrences : Nat
  deriving DecidableEq, Repr

def isDuplicateNumbering (c : DuplicateNumberCheck) : Bool :=
  c.occurrences >= 2

structure RepeatedWordCheck where
  errorId : String
  word1   : String
  word2   : String
  deriving DecidableEq, Repr

def isRepeatedWord (c : RepeatedWordCheck) : Bool :=
  c.word1 != "" && c.word1 == c.word2

structure NumericDivergenceCheck where
  errorId : String
  unit    : String
  valA    : Nat
  valB    : Nat
  deriving DecidableEq, Repr

def isNumericDivergence (c : NumericDivergenceCheck) : Bool :=
  c.valA != c.valB

structure ModalContradictionCheck where
  errorId   : String
  modalityA : String
  modalityB : String
  deriving DecidableEq, Repr

def isModalContradiction (c : ModalContradictionCheck) : Bool :=
  c.modalityA != "" && c.modalityB != "" && c.modalityA != c.modalityB

inductive FindingProof where
  | brokenRef (c : CrossRefCheck)
  | impossibleDate (c : ImpossibleDateCheck)
  | expiredDeadline (c : ExpiredDeadlineCheck)
  | multilingualDivergence (c : MultilingualCheck)
  | duplicateNumbering (c : DuplicateNumberCheck)
  | repeatedWord (c : RepeatedWordCheck)
  | numericDivergence (c : NumericDivergenceCheck)
  | modalContradiction (c : ModalContradictionCheck)
  deriving DecidableEq, Repr

def verifyFinding : FindingProof → Bool
  | .brokenRef c              => isBrokenReference c
  | .impossibleDate c         => isImpossibleDate c
  | .expiredDeadline c        => isExpiredAtPublication c
  | .multilingualDivergence c => isMultilingualDivergence c
  | .duplicateNumbering c     => isDuplicateNumbering c
  | .repeatedWord c           => isRepeatedWord c
  | .numericDivergence c      => isNumericDivergence c
  | .modalContradiction c     => isModalContradiction c

-- Sanity theorems verified at compile time
theorem feb31_impossible : isImpossibleDate ⟨"TEST1", ⟨2024, 2, 31⟩⟩ = true := by decide
theorem feb29_2023_impossible : isImpossibleDate ⟨"TEST2", ⟨2023, 2, 29⟩⟩ = true := by decide
theorem feb29_2024_valid : isValidDate ⟨2024, 2, 29⟩ = true := by decide

-- =========================================================================
-- Soundness & Completeness of the Consistency Checker (Prop-Level Spec)
-- =========================================================================

/-- Propositional specification of a valid Gregorian calendar date. -/
def ValidDateProp (d : Date) : Prop :=
  1 ≤ d.month ∧ d.month ≤ 12 ∧ 1 ≤ d.day ∧ d.day ≤ daysInMonth d.year d.month

/-- Propositional specification of strict chronological ordering `a < b`. -/
def DateLtProp (a b : Date) : Prop :=
  a.year < b.year ∨
  (a.year = b.year ∧ a.month < b.month) ∨
  (a.year = b.year ∧ a.month = b.month ∧ a.day < b.day)

/-- Propositional specification of non-strict chronological ordering `a ≤ b`. -/
def DateLeProp (a b : Date) : Prop :=
  DateLtProp a b ∨ a = b

/-- Propositional specification of a genuine legislative defect across all 8 check classes. -/
def IsValidDefect : FindingProof → Prop
  | .brokenRef c =>
    match c.targetStatus with
    | .active            => False
    | .repealed d        => ValidDateProp d ∧ DateLeProp d c.auditDate
    | .repealedUndated   => True
    | .scheduledRepeal d => ValidDateProp d ∧ DateLtProp c.auditDate d ∧ c.sourceScheduledFix = false
    | .nonexistent       => True
  | .impossibleDate c => ¬ ValidDateProp c.date
  | .expiredDeadline c => ValidDateProp c.deadline ∧ ValidDateProp c.publishedOn ∧ DateLtProp c.deadline c.publishedOn
  | .multilingualDivergence c => c.refsA ≠ c.refsB
  | .duplicateNumbering c => 2 ≤ c.occurrences
  | .repeatedWord c => c.word1 ≠ "" ∧ c.word1 = c.word2
  | .numericDivergence c => c.valA ≠ c.valB
  | .modalContradiction c => c.modalityA ≠ "" ∧ c.modalityB ≠ "" ∧ c.modalityA ≠ c.modalityB

theorem isValidDate_iff (d : Date) : isValidDate d = true ↔ ValidDateProp d := by
  simp [isValidDate, ValidDateProp, Bool.and_eq_true, decide_eq_true_eq, and_assoc]

theorem dateLt_iff (a b : Date) : dateLt a b = true ↔ DateLtProp a b := by
  simp only [dateLt, DateLtProp]
  by_cases hy : a.year = b.year
  · simp only [hy, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte]
    by_cases hm : a.month = b.month
    · simp only [hm, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte, decide_eq_true_eq]
      constructor
      · intro h; right; right; exact ⟨hy, hm, h⟩
      · rintro (h | ⟨_, h⟩ | ⟨_, _, h⟩) <;> omega
    · have hm' : (a.month != b.month) = true := by simp [hm]
      simp only [hm', ↓reduceIte, decide_eq_true_eq]
      constructor
      · intro h; right; left; exact ⟨hy, h⟩
      · rintro (h | ⟨_, h⟩ | ⟨_, h, _⟩) <;> first | exact h | omega | exact absurd h hm
  · have hy' : (a.year != b.year) = true := by simp [hy]
    simp only [hy', ↓reduceIte, decide_eq_true_eq]
    constructor
    · intro h; left; exact h
    · rintro (h | ⟨h, _⟩ | ⟨h, _, _⟩) <;> first | exact h | exact absurd h hy

theorem dateLe_iff (a b : Date) : dateLe a b = true ↔ DateLeProp a b := by
  simp [dateLe, DateLeProp, dateLt_iff, Bool.or_eq_true, beq_iff_eq]

/-- Soundness & Completeness Bridge Theorem:
    The executable Boolean checker `verifyFinding` returns `true` if and only if
    the finding satisfies the mathematical defect specification `IsValidDefect`. -/
theorem verifyFinding_iff (f : FindingProof) :
    verifyFinding f = true ↔ IsValidDefect f := by
  cases f with
  | brokenRef c =>
    cases h : c.targetStatus with
    | active => simp [verifyFinding, isBrokenReference, IsValidDefect, h]
    | repealed d =>
      simp [verifyFinding, isBrokenReference, IsValidDefect, h, Bool.and_eq_true, isValidDate_iff, dateLe_iff]
    | repealedUndated => simp [verifyFinding, isBrokenReference, IsValidDefect, h]
    | scheduledRepeal d =>
      simp [verifyFinding, isBrokenReference, IsValidDefect, h, Bool.and_eq_true, isValidDate_iff, dateLt_iff, and_assoc]
    | nonexistent => simp [verifyFinding, isBrokenReference, IsValidDefect, h]
  | impossibleDate c =>
    simp only [verifyFinding, isImpossibleDate, IsValidDefect, Bool.not_eq_true', Bool.eq_false_iff, isValidDate_iff]
  | expiredDeadline c =>
    simp [verifyFinding, isExpiredAtPublication, IsValidDefect, Bool.and_eq_true, isValidDate_iff, dateLt_iff, and_assoc]
  | multilingualDivergence c =>
    simp [verifyFinding, isMultilingualDivergence, IsValidDefect, bne_iff_ne]
  | duplicateNumbering c =>
    simp [verifyFinding, isDuplicateNumbering, IsValidDefect, decide_eq_true_eq]
  | repeatedWord c =>
    simp [verifyFinding, isRepeatedWord, IsValidDefect, Bool.and_eq_true, bne_iff_ne, beq_iff_eq]
  | numericDivergence c =>
    simp [verifyFinding, isNumericDivergence, IsValidDefect, bne_iff_ne]
  | modalContradiction c =>
    simp [verifyFinding, isModalContradiction, IsValidDefect, Bool.and_eq_true, bne_iff_ne, and_assoc]

/-- Soundness: every finding accepted by `verifyFinding` satisfies `IsValidDefect`. -/
theorem verifyFinding_sound (f : FindingProof) (h : verifyFinding f = true) :
    IsValidDefect f :=
  (verifyFinding_iff f).mp h

/-- Completeness: every finding satisfying `IsValidDefect` is accepted by `verifyFinding`. -/
theorem verifyFinding_complete (f : FindingProof) (h : IsValidDefect f) :
    verifyFinding f = true :=
  (verifyFinding_iff f).mpr h

/-- No false-positive acceptance on active norms: a cross-reference to an active norm
    is never accepted as broken. -/
theorem active_target_never_broken (c : CrossRefCheck) (h : c.targetStatus = .active) :
    verifyFinding (.brokenRef c) = false := by
  simp [verifyFinding, isBrokenReference, h]

end SwissLawAudit
