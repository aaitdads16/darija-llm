# Synthetic filled example — NOT real judgements

Four invented reviewer CSVs (20 invented items `SYN-01`…`SYN-20`, each
assigned to 2 of 4 reviewers, verdicts made up to include agreements,
4 disagreements and 1 blank). They exist only to exercise
`src/agreement.py` end-to-end. No reviewer has judged anything; do not
quote these numbers as agreement results.

Run from repo root:

```
python3 src/agreement.py eval/panel-pack/examples/synthetic_filled/reviewer_*.csv
python3 src/test_agreement.py
```

Expected headline output (asserted in `src/test_agreement.py`):
19 items with ≥2 ratings (1 blank verdict), raw agreement 0.789,
Fleiss' κ = 0.654 (the 0.60–0.70 "adjudicate everything + fix
guidelines" band), disagreements `SYN-04, SYN-07, SYN-10, SYN-14`.
