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
theorem proof_CH00667 : verifyFinding (.modalContradiction ⟨"CH00667", "OR", "AND"⟩) = true := by decide
theorem proof_CH00668 : verifyFinding (.modalContradiction ⟨"CH00668", "MAX (<= 5 years)", "MIN (>= 5 years)"⟩) = true := by decide
theorem proof_CH00669 : verifyFinding (.modalContradiction ⟨"CH00669", "MIN (>= 1 year prison)", "MAX (<= 3 years prison or fine)"⟩) = true := by decide
theorem proof_CH00670 : verifyFinding (.modalContradiction ⟨"CH00670", "GROSS_NEGLIGENCE", "SIMPLE_NEGLIGENCE"⟩) = true := by decide
theorem proof_CH00671 : verifyFinding (.modalContradiction ⟨"CH00671", "10 working days", "10 calendar days"⟩) = true := by decide
theorem proof_CH00672 : verifyFinding (.modalContradiction ⟨"CH00672", "30 calendar days", "30 working days"⟩) = true := by decide
theorem proof_CH00673 : verifyFinding (.modalContradiction ⟨"CH00673", "5 working days", "5 calendar days"⟩) = true := by decide
theorem proof_CH00674 : verifyFinding (.modalContradiction ⟨"CH00674", "15 working days", "15 calendar days"⟩) = true := by decide
theorem proof_CH00675 : verifyFinding (.modalContradiction ⟨"CH00675", "20 calendar days", "20 working days"⟩) = true := by decide
theorem proof_CH00676 : verifyFinding (.modalContradiction ⟨"CH00676", "10 working days", "10 calendar days"⟩) = true := by decide
theorem proof_CH00677 : verifyFinding (.modalContradiction ⟨"CH00677", "30 working days", "30 calendar days"⟩) = true := by decide
theorem proof_CH00678 : verifyFinding (.modalContradiction ⟨"CH00678", "3 working days", "3 calendar days"⟩) = true := by decide
theorem proof_CH00679 : verifyFinding (.modalContradiction ⟨"CH00679", "5 working days", "5 calendar days"⟩) = true := by decide
theorem proof_CH00680 : verifyFinding (.modalContradiction ⟨"CH00680", "5/25 working days", "5/25 calendar days"⟩) = true := by decide
theorem proof_CH00681 : verifyFinding (.modalContradiction ⟨"CH00681", "25 working days", "25 calendar days"⟩) = true := by decide
theorem proof_CH00682 : verifyFinding (.modalContradiction ⟨"CH00682", "280 working days", "280 calendar days"⟩) = true := by decide
theorem proof_CH00683 : verifyFinding (.modalContradiction ⟨"CH00683", "4 months", "4 years"⟩) = true := by decide
theorem proof_CH00684 : verifyFinding (.modalContradiction ⟨"CH00684", "15 working days", "15 calendar days"⟩) = true := by decide
theorem proof_CH00685 : verifyFinding (.multilingualDivergence ⟨"CH00685", ["DE/FR: Art. 644 Abs. 1-2"], ["IT: Art. 644 cpv. 1 only"]⟩) = true := by decide
theorem proof_CH00686 : verifyFinding (.multilingualDivergence ⟨"CH00686", ["FR/IT: Art. 6 Abs. 1-7"], ["DE: Art. 6 Abs. 1-5 only"]⟩) = true := by decide
theorem proof_CH00687 : verifyFinding (.multilingualDivergence ⟨"CH00687", ["DE/FR: Art. 16 Abs. 1-6"], ["IT: Art. 16 cpv. 1-5 only"]⟩) = true := by decide
theorem proof_CH00688 : verifyFinding (.multilingualDivergence ⟨"CH00688", ["FR/IT: Art. 8 Abs. 1-2"], ["DE: Art. 8 Abs. 1 only"]⟩) = true := by decide
theorem proof_CH00689 : verifyFinding (.brokenRef ⟨"CH00689", "CH:832.312.17", "Ingress", "CH:832.10-1911", some "Art. 131", (.repealed ⟨1996, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00690 : verifyFinding (.brokenRef ⟨"CH00690", "CH:832.314.12", "Ingress", "CH:832.10-1911", some "Art. 131", (.repealed ⟨1996, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00691 : verifyFinding (.numericDivergence ⟨"CH00691", "chf", 100, 400⟩) = true := by decide
theorem proof_CH00692 : verifyFinding (.numericDivergence ⟨"CH00692", "pct", 7, 2⟩) = true := by decide
theorem proof_CH00693 : verifyFinding (.modalContradiction ⟨"CH00693", "90 working days", "90 calendar days"⟩) = true := by decide
theorem proof_CH00694 : verifyFinding (.modalContradiction ⟨"CH00694", "MAX (<= 5 years)", "MIN (>= 5 years)"⟩) = true := by decide
theorem proof_CH00695 : verifyFinding (.modalContradiction ⟨"CH00695", "STRICT (> 25 kg)", "NON-STRICT (>= 25 kg)"⟩) = true := by decide
theorem proof_CH00696 : verifyFinding (.modalContradiction ⟨"CH00696", "NON-STRICT (>= 50 m2)", "STRICT (> 50 m2)"⟩) = true := by decide
theorem proof_CH00697 : verifyFinding (.modalContradiction ⟨"CH00697", "NON-STRICT (>= 10%)", "STRICT (> 10%)"⟩) = true := by decide
theorem proof_CH00698 : verifyFinding (.modalContradiction ⟨"CH00698", "STRICT (> 10 years)", "NON-STRICT (>= 10 years)"⟩) = true := by decide
