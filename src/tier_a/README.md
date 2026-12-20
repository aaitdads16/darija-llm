# src/tier_a — Tier A native seed build (Phase 2, Track 2, 19 Dec 2026)

Report: `docs/tier-a-seed.md`. Corpus text: `data/raw/tier-a/` (**gitignored,
never commit bulk text**). Manifest/stats/provenance: `data/tier-a/`.

## Setup (once)

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install pyarrow 'numpy>=2' requests scikit-learn
```

## Run order

```bash
.venv/bin/python src/tier_a/train_classifier.py
# full file (2.87 GB) into data/raw/tier-a/, or use --remote range reads:
curl -L -o data/raw/tier-a/fineweb2_ary_Arab_train.parquet \
  https://huggingface.co/datasets/HuggingFaceFW/fineweb-2/resolve/af9c13333eb981300149d5ca60a8e9d659b276b9/data/ary_Arab/train/000_00000.parquet
.venv/bin/python src/tier_a/build_tier_a.py --workers 4
.venv/bin/python src/tier_a/postprocess_v0.py  # wiki licence retag, capped variants, gzip provenance
# time-boxed alternative: stratified half via range reads
.venv/bin/python src/tier_a/build_tier_a.py --remote --stride 2 --workers 4
python3 src/data_audit/validate_provenance.py --self-test
```

## Files

| File | What |
|---|---|
| `common.py` | Fast lexicon scorer (verified equivalent to audit `score_text` on 40k docs), PII scrub v0, region-proxy city mentions, pinned source constants. |
| `train_classifier.py` | TF-IDF word-1/2-gram + logistic regression dialect classifier v0 on audit silver labels; held-out + external (Wikipedia recall, arb FP) metrics → `data/tier-a/classifier_metrics.json`. |
| `postprocess_v0.py` | Deterministic fixes on build outputs: Wikipedia CC BY-SA retag (D2), token-based region proxy, domain word shares + capped variants, provenance gzip + manifest refresh. |
| `build_tier_a.py` | Streams FineWeb-2 `ary_Arab` row groups: lexicon filter v0 → classifier filter stage → exact/MinHash dedup → PII scrub → eval-seed decontamination → corpus (gitignored) + manifest/stats/provenance. |

## Rules (do not break)

- Lawful sources only: FineWeb-2 `ary_Arab` (ODC-By 1.0, pinned revision).
  No NC/gated data into any pool, no social scraping
  (`docs/data-program.md` §4).
- No ChatGPT/Claude outputs in training data **or selection**
  (`docs/data-program.md` §6.1). Labels are deterministic lexicon outputs;
  the classifier is trained on those silver labels only.
- Moroccan Wikipedia (CC BY-SA, decision D2 pending) is a recall check
  only — never classifier training data, never in the corpus.
- Pool is `quarantine` until native-speaker precision is measured and
  external eval decontamination is done (`docs/tier-a-seed.md`).
- No bulk corpus in git: manifest + hashes + stats + provenance only.
