# Tier A native seed v0 — build report (19 Dec 2026)

Phase 2, Track 2. Target: 10M-token native seed (data-program §3, Tier A).
**Result: target met even under concentration caps — but the raw headline
must not be quoted alone.** Code: `src/tier_a/`. Machine outputs:
`data/tier-a/{manifest,stats,classifier_metrics}.json`,
`data/tier-a/provenance.jsonl.gz` (42,163 records, schema-validated).
Corpus text: `data/raw/tier-a/tier_a_core.jsonl.gz` (**gitignored, local
only** — ODC-By compilation, underlying page copyright unchanged, no raw
redistribution).

Lawful sources only: FineWeb-2 `ary_Arab` (ODC-By 1.0, pinned revision
`af9c1333…`). No NC/gated data in any pool, no social scraping, and **no
ChatGPT/Claude outputs anywhere in training data or selection**
(data-program §4, §6.1) — labels are deterministic lexicon outputs.

## Headline numbers

Processed the **full** `ary_Arab` train file (not a sample):
2,365,405 docs / 755.6M whitespace words (card says 843.5M words — a
different word counter, as already noted in audit v0 §6).

| Stage | Docs | Words (whitespace) |
|---|---:|---:|
| Input `ary_Arab` | 2,365,405 | 755,586,873 |
| Lexicon `darija` (filter v0, audit thresholds unchanged) | 45,401 (1.92%) | 32,571,519 (4.31%) |
| ∩ classifier v0 p ≥ 0.65 | 42,231 | — |
| − dedup (exact 0, MinHash near-dup 68) | 42,163 | 32,056,960 |
| − eval decontamination (seed_v0 8-gram) | 42,163 (0 dropped) | 32,056,960 |

**Core: 42,163 docs / 32.06M words ≈ 40.8–74.0M tokens** estimated
(words × [1.274, 2.307] tok/word, landscape.md fertility range; the word
count is the solid number, tokens are an estimate until the fertility
track measures the chosen tokenizer).

### Why the raw number overstates the seed

- **One domain is 58.7% of core words**: `9esa.com` (Darija stories/
  serial fiction), 3,025 docs averaging ~6,200 words. Top-3 story
  domains ≈ 70% of words. By docs the concentration is different:
  `goud.ma` 22.5% of docs but 5.2% of words; top-10 domains = 58.2%
  of docs (2,675 unique domains; `.ma` = 30.3% of docs).
- Docs >2,000 words are 7.3% of docs but **70.4% of words**
  (median doc 177 words, mean 760, p99 11,852).
- **Wikipedia inside FineWeb-2**: 3,609 docs / 0.93M words from
  `ary.wikipedia.org` + `ary.m.wikipedia.org`. That text is CC BY-SA
  (decision D2 pending), not ODC-By-clean — provenance records for
  these docs are retagged `share_alike` + `licence_decision: pending`,
  register `formal_darija_wiki`. Do not train on that slice until D2.

Capped views of the same core (`stats.json:core.capped_variants`):

| View | Docs | Words | Tokens (est.) |
|---|---:|---:|---:|
| Raw core | 42,163 | 32.06M | 40.8–74.0M |
| Exclude Wikipedia | 38,554 | 31.13M | 39.7–71.8M |
| Doc cap 2,000 words | 42,163 | 15.64M | 19.9–36.1M |
| Domain cap 1M words | 34,237 | 11.81M | 15.0–27.2M |
| **Balanced: domain ≤500k words + doc ≤2,000 words + no Wikipedia** | **27,870** | **8.58M** | **10.9–19.8M** |
| Domain ≤250k + doc ≤2,000 + no Wikipedia | 24,105 | 7.26M | 9.3–16.8M |

**Honest Tier A statement: the balanced view is 8.6M words ≈
10.9–19.8M tokens, meeting the 10M target at the low-fertility end;
the uncapped core is 32.1M words but is majority single-domain
fiction.** Which view feeds training is a mixture decision (caps vs
upsampling), not a counting trick — both numbers are in `stats.json`.

Full-file class shares confirm audit v0 at scale: Darija-dominant
1.92% of docs (audit sample 1.94%, CI 1.72–2.23), MSA-dominant 83.5%,
mixed 0.55%, low-signal 14.1%. Darija words (32.6M) came in above the
audit extrapolation (25–29M): the sample under-weighted the long-doc
tail (full-file mean Darija doc 717 words vs 549 in sample).

## Classifier v0 (dialect/quality filter stage)

TF-IDF word 1–2 grams (lexicon-folded text, 100k features) + logistic
regression (`src/tier_a/train_classifier.py`, sklearn). Trained on
**silver labels from the audit lexicon filter**: positives = lexicon
`darija` from the ary audit sample (467 train) + lexicon-confirmed
`darija` from the projenix sample (3,336; 68 id-duplicates dropped);
negatives = `msa`/`low_signal` from ary (23,474) + `arb_Arab` MSA
control (4,006). `mixed` excluded from training. Moroccan Wikipedia
(CC BY-SA, D2 pending) used only as an external recall check, never
trained on. Held-out = 20% by seeded id hash (7,754 docs).

**Circularity warning: held-out metrics measure agreement with the
lexicon heuristic, not native-speaker judgement. Native precision is
unmeasured** (audit v0 §6 gate still open — see Pool status below).

- Held-out ROC-AUC 0.9997, PR-AUC 0.9979 (pooled; inflated by
  projenix positives at ~100% prevalence).
- Threshold 0.65 chosen by rule: lowest threshold with precision
  ≥ 0.90 on the **ary_audit held-out subset** (representative ~2%
  prevalence). There: precision 0.901, recall 0.940, F1 0.920
  (TP 109 / FP 12 / FN 7 / TN 5,765; n=5,893, 116 positives).
  Pooled at 0.65: precision 0.988, recall 0.971.
- `arb_Arab` MSA control held-out: **0 FP / 994** at 0.65.
- External Wikipedia recall at 0.65: 89.5% of 8,087 articles,
  **98.9% of articles ≥200 words** (lexicon filter: 52% / 97.6%).
  The classifier generalises to formal wiki Darija far better than
  the lexicon — expected, it learns word-shape/context beyond the
  187 seed markers. Top positive features are Darija function words
  (ديال، باش، هاد، اللي، غادي، كيفاش، واش، بزاف، ماشي…); top negative
  are MSA markers (التي، الذي، هذه، خلال، حيث…).
- Applied at scale: of 45,401 lexicon-Darija docs, classifier keeps
  42,231 (93.0%) and rejects 3,170 (`lexicon_only`, 0.49M words,
  mean p 0.42 — eyeball: mostly MSA news with Darija quotes, i.e.
  plausible correct rejections). Of `mixed`+`low_signal`, 10,769 docs
  pass p ≥ 0.65 (`rescue` pool: 5,676 mixed + 5,093 low-signal,
  8.30M words, mean p ~0.86 — eyeball: genuinely Darija-leaning
  recipes/news). Rescue is **stored separately, not in core**:
  its precision is the least measured quantity in the build.
  Every-50th `msa` doc scored: 66/39,641 = 0.17% pass — silver
  false-positive proxy (≈3.3k docs extrapolated across the MSA class).

## Dedup, PII, decontamination

- Exact normalised-text duplicates: **0**. MinHash LSH (word 5-gram
  shingles, 64 perms, 16 bands × 4; candidates verified Jaccard
  ≥ 0.8): 34,852 candidate pairs, 72 verified, **68 docs dropped
  (dedup rate 0.16%)**, 65 multi-doc clusters. Confirms audit v0:
  FineWeb-2 already deduplicated upstream; residual near-dups are
  mostly story-site chapter overlap. Cross-source dedup (vs Wiki
  dump, synthetic) is still owed before any mixture build.
- PII scrub v0 (strict email + Moroccan/international phone regex):
  251 docs modified, 210 emails + 230 phones redacted. Names/
  usernames/addresses are **not** scrubbed by v0 — a Law 09-08
  control gap to close before any release (data-program §5.5).
- Decontamination: word 8-gram overlap + canary vs
  `eval/items/seed_v0.jsonl` only (1,952 eval 8-grams): **0 docs
  dropped**. External eval sets (TerjamaBench, FLORES ary, Belebele
  ary, human eval) are **not yet checked** — recorded as such in
  every provenance record.

## Script / register / region-proxy stats (core)

- Script: mean Arabic token share 97.7%; 5,086 docs (12.1%) have
  ≥5% Latin tokens (mostly boilerplate/URLs/names). FR code-switch
  docs (≥3 FR stopwords, ≥2% of Arabic tokens): 692 (**1.64%**);
  EN code-switch 1,110; Arabizi-present (≥3 markers) 419 (1.0%).
  **Arabizi/code-switch training data cannot come from this corpus**
  — same conclusion as audit v0, now at full scale. Construction
  tracks own that gap.
- Register (Darija marker density per 100 Arabic tokens): 2–3: 2,673
  docs; 3–5: 8,688; 5–8: 13,948; 8–12: 11,766; 12+: 5,088. Most of
  the core is strongly Darija-marked, but genre skew is real:
  serial fiction (words), Darija news (docs), recipes/women's
  magazines. Conversational/chat register is scarce — this is web
  Darija, not spoken Darija.
- GlotLID `language_score` on core: median 0.995, p10 0.848.
- Region proxy = **city/region name mentions in text (token-based),
  not author region** (unknown for web data; every provenance record
  says `region: unknown`). Docs mentioning: Casablanca 3,960;
  Rabat/Salé 3,388; Fès/Meknès 1,586; Tangier/Tétouan (Shamali)
  1,930; Marrakech 1,816; Agadir/Souss 1,141; Oujda/Oriental 1,113;
  Sahara/Hassaniya zone 891; any named zone 13,765/42,163 (32.6%).
  Hassaniya-zone presence is thin and mention-based — regional
  coverage of the *language* (Shamali/Fassi/Souss/Hassaniya forms)
  remains unmeasured. (v0 substring counts were inflated — سلا inside
  سلام — and were recomputed token-based in `postprocess_v0.py`.)
- Dump years 2013–2024, bulk 2016–2023.

## Pool status: quarantine, and the promotion gate

Every core record is `pool: "quarantine"`, `human_reviewed: false`,
`authenticity: null`. Licence is clean for the non-Wikipedia slice,
but two gates from audit v0 / data-program are still open:

1. **Native-speaker precision spot-check** (audit v0 §6): stratified
   hand-labelled sample (≥300 docs across density bands × top
   domains × rescue/lexicon-only buckets) before this filter stack
   selects training data. Eyeball checks during the build looked
   right (core = Darija fiction/news/recipes; lexicon-only rejects
   look like MSA-with-quotes; rescue looks Darija-leaning) — that is
   not a measurement.
2. **External eval decontamination** (TerjamaBench/FLORES/Belebele/
   human eval) + decision D2 for the Wikipedia slice + PII v1
   (names/usernames) before any release.

Promotion to `pool: "train"` = both gates passed + D2 resolved for
the wiki slice (or wiki slice excluded, as in the balanced view).

## Reproducibility

```bash
.venv/bin/python src/tier_a/train_classifier.py     # ~3 min
curl -L -o data/raw/tier-a/fineweb2_ary_Arab_train.parquet \
  https://huggingface.co/datasets/HuggingFaceFW/fineweb-2/resolve/af9c13333eb981300149d5ca60a8e9d659b276b9/data/ary_Arab/train/000_00000.parquet
.venv/bin/python src/tier_a/build_tier_a.py --workers 4   # full scan ~30 min on this VM
.venv/bin/python src/tier_a/postprocess_v0.py
gzip -dc data/tier-a/provenance.jsonl.gz > /tmp/prov.jsonl
python3 src/data_audit/validate_provenance.py /tmp/prov.jsonl   # all valid
```

Input parquet sha256 + output hashes in `data/tier-a/manifest.json`.
Fast scorer in `src/tier_a/common.py` verified equivalent to audit
`score_text` on 40,000 docs (0 mismatches) before scaling.

## What this does not solve (next tracks)

- Arabizi + FR code-switch: ~absent here (1.0% / 1.6% of docs).
  Construction + donated/panel data (data-program §4.3, §5.6–5.7).
- Conversational/instruction register: web fiction/news ≠ chat.
  Panel SFT + native-grounded synthetic (Tier B) own this.
- Sentence-level mining of the `mixed` (13,030 docs) + `low_signal`
  (332,580 docs / 162.9M words) buckets: rescue pool (10,769 docs)
  is the doc-level first cut; sentence-level extraction is the
  bigger, unmeasured-precision upside.
- Regional balance: domain caps are a blunt instrument; real fix is
  region-tagged human data + eval slices.
