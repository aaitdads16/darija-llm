# src/arabizi — Arabizi / code-switch construction v0 (Phase 2, Track 3)

Design + results: `docs/arabizi-construction.md`. Parent design:
`docs/data-program.md` §4–§6, `docs/data-audit-v0.md` §3.3, `docs/novel-angles.md` H3/H4.

## Rules (do not break)

- Lawful corpora only. No social scraping, no gated/NC sources, no contacting
  anyone, no spending.
- **No ChatGPT / Claude / Google outputs in training data or data selection**
  (Nov 2026 teacher terms, data-program.md §6.1). Selection here is a
  deterministic lexicon/pattern heuristic; synthesis teachers, when used,
  are open Apache-2.0 checkpoints only, licence verified at download.
- No invented example sentences. Every sentence is native-source text or a
  deterministic transliteration of one, provenance-tagged.
- Bulk extracted text stays in gitignored `data/raw/arabizi-v0/`
  (ODC-By compilation licence ≠ rights in underlying pages; no redistribution).
  Committable outputs are stats + ≤60 excerpts ≤280 chars + the small pilot.

## Run order

```bash
.venv/bin/python src/arabizi/hunt.py --fetch   # arb_Latn + arb_Latn_removed sample (ODC-By),
                                               # ary_Latn* existence check, sentence extraction
.venv/bin/python src/arabizi/patterns.py       # seed patterns from extracted native data
.venv/bin/python src/arabizi/pilot.py --n 500  # rule-based transliteration pilot + quality stats
python3 src/arabizi/transliterate.py           # marker-form self-test
```

## Files

| File | What |
|---|---|
| `common.py` | Sentence split, Arabizi/FR/EN/Darija/MSA heuristic classifier, buckets, PII drop |
| `hunt.py` | Latin-subset hunt + mixed-bucket extraction → `data/raw/arabizi-v0/extracted.jsonl`, `data/arabizi-pilot/hunt_stats.json`, `excerpts.jsonl` |
| `patterns.py` | Switch-structure / marker / digit-letter patterns → `data/arabizi-pilot/patterns.json` |
| `transliterate.py` | Deterministic Arabic→Arabizi rules + back-transliteration + ambiguity accounting |
| `pilot.py` | Small pilot batch → `data/arabizi-pilot/pilot.jsonl` + `pilot_stats.json` (label: `pilot_unvalidated`) |
