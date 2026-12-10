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

end SwissLawAudit
