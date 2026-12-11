import SwissLawAudit
open SwissLawAudit

theorem proof_CH00601 : verifyFinding (.multilingualDivergence ⟨"CH00601", ["74"], ["73"]⟩) = true := by decide
theorem proof_CH00602 : verifyFinding (.multilingualDivergence ⟨"CH00602", ["59c"], ["59b"]⟩) = true := by decide
theorem proof_CH00603 : verifyFinding (.multilingualDivergence ⟨"CH00603", ["58"], ["60"]⟩) = true := by decide
theorem proof_CH00604 : verifyFinding (.multilingualDivergence ⟨"CH00604", ["26"], ["28"]⟩) = true := by decide
theorem proof_CH00605 : verifyFinding (.multilingualDivergence ⟨"CH00605", ["13"], ["14"]⟩) = true := by decide
theorem proof_CH00606 : verifyFinding (.impossibleDate ⟨"CH00606", ⟨2024, 6, 31⟩⟩) = true := by decide
theorem proof_CH00607 : verifyFinding (.impossibleDate ⟨"CH00607", ⟨2024, 9, 31⟩⟩) = true := by decide
theorem proof_CH00608 : verifyFinding (.repeatedWord ⟨"CH00608", "hat", "hat"⟩) = true := by decide
theorem proof_CH00609 : verifyFinding (.repeatedWord ⟨"CH00609", "und", "und"⟩) = true := by decide
theorem proof_CH00610 : verifyFinding (.repeatedWord ⟨"CH00610", "von", "von"⟩) = true := by decide
theorem proof_CH00611 : verifyFinding (.repeatedWord ⟨"CH00611", "für", "für"⟩) = true := by decide
theorem proof_CH00612 : verifyFinding (.repeatedWord ⟨"CH00612", "dass", "dass"⟩) = true := by decide
theorem proof_CH00613 : verifyFinding (.repeatedWord ⟨"CH00613", "les", "les"⟩) = true := by decide
theorem proof_CH00614 : verifyFinding (.repeatedWord ⟨"CH00614", "mit", "mit"⟩) = true := by decide
theorem proof_CH00615 : verifyFinding (.repeatedWord ⟨"CH00615", "leadership", "leadership"⟩) = true := by decide
theorem proof_CH00616 : verifyFinding (.repeatedWord ⟨"CH00616", "de", "de"⟩) = true := by decide
theorem proof_CH00617 : verifyFinding (.repeatedWord ⟨"CH00617", "la", "la"⟩) = true := by decide
theorem proof_CH00618 : verifyFinding (.repeatedWord ⟨"CH00618", "de", "de"⟩) = true := by decide
theorem proof_CH00619 : verifyFinding (.repeatedWord ⟨"CH00619", "services", "services"⟩) = true := by decide
theorem proof_CH00620 : verifyFinding (.repeatedWord ⟨"CH00620", "durch", "durch"⟩) = true := by decide
theorem proof_CH00621 : verifyFinding (.repeatedWord ⟨"CH00621", "von", "von"⟩) = true := by decide
theorem proof_CH00622 : verifyFinding (.repeatedWord ⟨"CH00622", "von", "von"⟩) = true := by decide
theorem proof_CH00623 : verifyFinding (.repeatedWord ⟨"CH00623", "in", "in"⟩) = true := by decide
theorem proof_CH00624 : verifyFinding (.repeatedWord ⟨"CH00624", "an", "an"⟩) = true := by decide
theorem proof_CH00625 : verifyFinding (.repeatedWord ⟨"CH00625", "via", "via"⟩) = true := by decide
theorem proof_CH00626 : verifyFinding (.repeatedWord ⟨"CH00626", "dalla", "dalla"⟩) = true := by decide
theorem proof_CH00627 : verifyFinding (.repeatedWord ⟨"CH00627", "franken", "franken"⟩) = true := by decide
theorem proof_CH00628 : verifyFinding (.repeatedWord ⟨"CH00628", "franken", "franken"⟩) = true := by decide
theorem proof_CH00629 : verifyFinding (.repeatedWord ⟨"CH00629", "étudiants", "étudiants"⟩) = true := by decide
theorem proof_CH00630 : verifyFinding (.repeatedWord ⟨"CH00630", "millièmes", "millièmes"⟩) = true := by decide
theorem proof_CH00631 : verifyFinding (.repeatedWord ⟨"CH00631", "règlement", "règlement"⟩) = true := by decide
theorem proof_CH00632 : verifyFinding (.repeatedWord ⟨"CH00632", "de", "de"⟩) = true := by decide
theorem proof_CH00633 : verifyFinding (.repeatedWord ⟨"CH00633", "von", "von"⟩) = true := by decide
theorem proof_CH00634 : verifyFinding (.repeatedWord ⟨"CH00634", "wesentlichsten", "wesentlichsten"⟩) = true := by decide
theorem proof_CH00635 : verifyFinding (.repeatedWord ⟨"CH00635", "über", "über"⟩) = true := by decide
theorem proof_CH00636 : verifyFinding (.repeatedWord ⟨"CH00636", "und", "und"⟩) = true := by decide
theorem proof_CH00637 : verifyFinding (.repeatedWord ⟨"CH00637", "vom", "vom"⟩) = true := by decide
theorem proof_CH00638 : verifyFinding (.numericDivergence ⟨"CH00638", "years", 2, 10⟩) = true := by decide
theorem proof_CH00639 : verifyFinding (.numericDivergence ⟨"CH00639", "days", 30, 10⟩) = true := by decide
theorem proof_CH00640 : verifyFinding (.numericDivergence ⟨"CH00640", "weeks", 6, 8⟩) = true := by decide
theorem proof_CH00641 : verifyFinding (.numericDivergence ⟨"CH00641", "months", 7, 6⟩) = true := by decide
theorem proof_CH00642 : verifyFinding (.numericDivergence ⟨"CH00642", "years", 3, 2⟩) = true := by decide
theorem proof_CH00643 : verifyFinding (.numericDivergence ⟨"CH00643", "years", 2, 3⟩) = true := by decide
theorem proof_CH00644 : verifyFinding (.numericDivergence ⟨"CH00644", "days", 14, 15⟩) = true := by decide
theorem proof_CH00645 : verifyFinding (.numericDivergence ⟨"CH00645", "days", 14, 15⟩) = true := by decide
theorem proof_CH00646 : verifyFinding (.numericDivergence ⟨"CH00646", "days", 14, 15⟩) = true := by decide
theorem proof_CH00647 : verifyFinding (.numericDivergence ⟨"CH00647", "days", 14, 15⟩) = true := by decide
theorem proof_CH00648 : verifyFinding (.numericDivergence ⟨"CH00648", "days", 15, 14⟩) = true := by decide
theorem proof_CH00649 : verifyFinding (.numericDivergence ⟨"CH00649", "days", 15, 14⟩) = true := by decide
theorem proof_CH00650 : verifyFinding (.numericDivergence ⟨"CH00650", "days", 15, 14⟩) = true := by decide
theorem proof_CH00651 : verifyFinding (.numericDivergence ⟨"CH00651", "chf", 50, 100⟩) = true := by decide
theorem proof_CH00652 : verifyFinding (.numericDivergence ⟨"CH00652", "chf", 15000, 15300⟩) = true := by decide
theorem proof_CH00653 : verifyFinding (.numericDivergence ⟨"CH00653", "chf", 8880, 8800⟩) = true := by decide
theorem proof_CH00654 : verifyFinding (.numericDivergence ⟨"CH00654", "days", 14, 15⟩) = true := by decide
theorem proof_CH00655 : verifyFinding (.numericDivergence ⟨"CH00655", "days", 15, 14⟩) = true := by decide
theorem proof_CH00656 : verifyFinding (.numericDivergence ⟨"CH00656", "days", 15, 14⟩) = true := by decide
theorem proof_CH00657 : verifyFinding (.numericDivergence ⟨"CH00657", "days", 15, 14⟩) = true := by decide
theorem proof_CH00658 : verifyFinding (.modalContradiction ⟨"CH00658", "PERMISSION", "OBLIGATION"⟩) = true := by decide
theorem proof_CH00659 : verifyFinding (.modalContradiction ⟨"CH00659", "OBLIGATION", "PERMISSION"⟩) = true := by decide
theorem proof_CH00660 : verifyFinding (.modalContradiction ⟨"CH00660", "PERMISSION", "OBLIGATION"⟩) = true := by decide
theorem proof_CH00661 : verifyFinding (.modalContradiction ⟨"CH00661", "PERMISSION", "OBLIGATION"⟩) = true := by decide
theorem proof_CH00662 : verifyFinding (.modalContradiction ⟨"CH00662", "PERMISSION", "OBLIGATION"⟩) = true := by decide
theorem proof_CH00663 : verifyFinding (.brokenRef ⟨"CH00663", "CH:613.11", "Ingress", "613.1", none, (.repealed ⟨2008, 1, 1⟩), ⟨2026, 12, 12⟩, false⟩) = true := by decide
theorem proof_CH00664 : verifyFinding (.brokenRef ⟨"CH00664", "CH:641.912.11", "Ingress", "641.91", none, (.repealed ⟨2026, 7, 1⟩), ⟨2026, 12, 12⟩, false⟩) = true := by decide
theorem proof_CH00665 : verifyFinding (.brokenRef ⟨"CH00665", "CH:641.912.21", "Ingress", "641.91", none, (.repealed ⟨2026, 7, 1⟩), ⟨2026, 12, 12⟩, false⟩) = true := by decide
theorem proof_CH00666 : verifyFinding (.brokenRef ⟨"CH00666", "CH:672.45", "Ingress", "672.4", none, (.repealed ⟨2026, 7, 1⟩), ⟨2026, 12, 12⟩, false⟩) = true := by decide
