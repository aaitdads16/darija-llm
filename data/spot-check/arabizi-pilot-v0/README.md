# Native spot-check pack — Arabizi transliteration pilot v0

Built 20 Dec 2026 by `src/spot_check/make_pack.py` (seed 20261219,
deterministic). **Not sent; no ratings exist; nothing here is a result.**

## Why

`data/arabizi-pilot/pilot.jsonl` holds 500 Arabizi sentences made by the
rule-based transliterator (`src/arabizi/transliterate.py`) from native
Arabic-script Darija. Before any of it, or the method that made it, goes
near training, native raters must say "yes, a Moroccan would write this"
for **≥ 85%** of it with **≤ 5%** MSA-collapse errors
(`docs/data-program.md` §6.3, `docs/arabizi-construction.md` §4.3 and §7
item 2). The answer decides between scaling the rule pairs and building a
learned transliterator.

## What to send

Each rater gets `GUIDE.md` and **only their own** `reviewer_<LETTER>.csv`.
Use the same letters as the eval panel pack, or new ones; the letter-to-
person map stays with Aymane, outside the repo. Do **not** send `key.csv`
(it says which rows are machine-made and which are controls) or this file.

## Design

| | A | B | C | D |
|---|---:|---:|---:|---:|
| Pilot items (each rated by 2 raters) | 251 | 250 | 250 | 249 |
| Positive controls (real web Arabizi, all raters) | 20 | 20 | 20 | 20 |
| Negative controls (word-shuffled, attention checks) | 10 | 10 | 10 | 10 |
| **Rows** | **281** | **280** | **280** | **279** |

- 500 pilot items × 2 ratings, spread over all 6 rater pairs (83–84 items
  per pair), so every pair has a Cohen's κ.
- Raters see only the Arabizi text, never the Arabic source, and are not
  told which rows are machine-made: the question is naturalness.
- Positive controls are the 20 Latin-script sentences in
  `data/arabizi-pilot/excerpts.jsonl` (buckets `arabizi_native`,
  `arabizi_code_switch`). They give the ceiling: if real text gets e.g. 90%
  "yes", a pilot at 85% is close to it; if real text gets 75%, the raters
  read the question more strictly than intended and the gate needs a
  calibration talk before it is applied.
- Negative controls are pilot sentences of ≥ 10 words with their words
  shuffled, taken from items that rater does not otherwise see. A rater
  with more than 2 "yes" on them is flagged; the gate is reported with and
  without flagged raters.
- With 500 items the yes share is estimated to within about ±3 points near
  the 85% threshold (±4.4 worst case, 95%; item-level binomial), tighter than the n≈400 release sizing in data-program §6.3.
  `--items N` builds a smaller pack (e.g. 100 items for ±~10 points) if
  the panel's time is short.

Workload at the cost model's assumed 60–100 ratings/hour
(data-program §7.3, an assumption): about 3–5 hours per rater.

## When the files come back

Save the returned CSVs under `returned/` (create it), then:

```
python3 src/spot_check/score.py data/spot-check/arabizi-pilot-v0/returned/reviewer_*.csv
```

Writes `scored/REPORT.md`, `scored/results.json` and
`scored/rater_spellings.jsonl` (raters' own spellings of sentences they
rejected: native pairs for a learned transliterator, usable on whatever
terms each rater's agreement with Aymane sets). Log the run in
`experiments/` with the verdict, failure examples and decision.
`python3 src/spot_check/score.py --self-test` checks the scorer on
simulated ratings.

## Files

| File | Send? | What |
|---|---|---|
| `GUIDE.md` | yes | Rater instructions, English and French |
| `reviewer_A.csv` … `reviewer_D.csv` | one each | Columns `row, key, text, rating, error_tags, how_would_you_write_it, notes` |
| `key.csv` | **never** | Row key → pilot item / control, source, domain, strata fields |
| `manifest.json` | no | Input/output sha256, counts, gate thresholds |

Note: `.gitignore` lists `data/arabizi-pilot/pilot.jsonl` as local-only, but
the file is tracked in git (added in commit 4dd57f7). These sheets contain
the same 500 sentences in Latin script, so committing them adds no new
source text beyond what is already in the repo.
