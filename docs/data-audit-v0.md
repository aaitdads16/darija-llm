# Data audit v0 — Track C (19 Dec 2026)

Phase 1 data audit. **No training, no spending.** Licence-clean candidates
only were sampled; NC/gated/unclear sources were inspected at metadata level
only and are tagged eval-only/quarantine. Code: `src/data_audit/`.
Machine outputs: `data/audit-v0/sources.json`, `data/audit-v0/stats.json`,
`data/audit-v0/examples.jsonl` (≤60 excerpts ≤280 chars). Raw samples live in
gitignored `data/raw/audit-v0/` — no bulk corpus is committed.

## Headline findings

1. **FineWeb-2 `ary_Arab` is ~84% MSA by document.** In a 30,000-doc
   row-group-stratified sample: Darija-dominant **1.94%** of docs
   (95% cluster-bootstrap CI 1.72–2.23) and **3.44%** of words
   (CI 2.72–4.28); MSA-dominant 83.86% docs / 75.61% words; mixed 0.55%;
   low-signal 13.65% (mostly simple MSA news — see §3). The GlotLID `ary`
   label is not usable as a Darija label without a dialect filter.
2. **Clean native Darija budget ≈ 25–29M words** extrapolated to the full
   2.37M-doc train split (~46k Darija-dominant docs), i.e. **~52–70M
   tokens** at the fertilities measured in `fertility-audit.md` (2.04–2.06
   tok/word for Qwen3.5/Ministral 3, 2.41 for Qwen3). This confirms
   the Phase 0 claim of 30–75M tokens, now with a measured denominator —
   and the word count, not the token count, is the solid number.
3. **Independent convergence:** `projenix/Fineweb-Darija` (ODC-By, published
   18 Dec 2026) selected 46,534 docs / 29.5M words with a different lexicon
   filter; our filter labels 85.2% of a 5k subsample of their selection
   Darija-dominant. Two heuristics agree on scale; neither is validated
   against native-speaker labels yet.
4. **Filter validation:** 0/5,000 Darija false positives on the `arb_Arab`
   MSA control; Moroccan Wikipedia recall 52% of articles / 74% of words
   overall, **97.6% for 200–500-word articles** (stubs fail on density).
5. **Arabizi and FR code-switching are absent from this corpus:**
   Arabic script = 99.41% of tokens; Arabizi-present docs 0.02%;
   FR code-switch docs 0.47% (2.06% among Darija-dominant). Phase 2 must
   *construct* Arabizi/code-switch data; it cannot mine it from FineWeb-2.
6. **Dedup is already done upstream:** 0 exact duplicates and 0 verified
   near-duplicates (Jaccard ≥0.8) in sample; FineWeb-2 removed on average
   2.17 duplicate docs per kept doc (`minhash_cluster_size` mean 3.17).
7. **Licence blockers are decisions, not discoveries:** PADIC (GPLv3),
   Wikipedia (CC BY-SA), DODa (CC BY-NC per its LICENSE file),
   fw-darija (gated, no licence). See §4. Decided 19 Dec 2026: Wikipedia
   and DODa in (release therefore non-commercial), PADIC out.
   Nothing NC/gated/unclear was downloaded into any pool.


## 1. Sources inspected (exact ids, revisions, licences — checked 19 Dec 2026)

| Source | Revision (pinned) | Gated? | Stated licence | Size (card/API) | Audit action |
|---|---|---|---|---|---|
| `HuggingFaceFW/fineweb-2`, config `ary_Arab` | `af9c13333eb981300149d5ca60a8e9d659b276b9` | no | ODC-By 1.0 | train 2,365,405 docs / 843,523,994 words (card table); parquet 2.87 GB; test 17.7 MB | **sampled 30k docs** (30 row groups) |
| `HuggingFaceFW/fineweb-2`, config `arb_Arab` | same | no | ODC-By 1.0 | multi-GB shards | sampled 5k (MSA control) |
| `projenix/Fineweb-Darija` | `d5f81032772a3bb8509284a11ea13a186323e1ed` | no | ODC-By 1.0 | 46,534 docs / 29,504,962 words (card); parquet 134 MB; created 18 Dec 2026 | sampled 5k (agreement check) |
| `sawalni-ai/fw-darija` | `2d757c2d8348630c7d2e96a008a2d11c33ec4f90` | **auto** | **none stated** | 37,352 docs, 708 MB (card metadata) | **metadata only — not downloaded** |
| `wikimedia/wikipedia`, config `20231101.ary` | `b04c8d1ceb2f5cd4588862100d08de323dccfbaa` | no | CC BY-SA 3.0 + GFDL (card); site text CC BY-SA 4.0 | parquet 4.67 MB | sampled (audit only, quarantine) |
| `atlasia/Moroccan-Darija-Wiki-Dataset` | `29eb0cf42efc13df7b134956dc321e0de327a528` | **auto** | CC BY 4.0 (card) — inconsistent with Wikipedia CC BY-SA | 10,044 articles, 14.8 MB | metadata only |
| `atlasia/DODa-audio-dataset` | `588aec51a3f007fa23082766ce801c483b5cc0bb` | **auto** | MIT (card) | 12,743 clips, download 1.29 GB | metadata only |
| PADIC (SourceForge) | n/a | no | GPLv3 | 6,400 parallel sentences/variety (paper); Moroccan added in later extension (Casablanca/Rabat) | metadata only — excluded from training (D1) |

Corrections to Phase 0 (`data/README.md`, `docs/landscape.md`):

- FineWeb-2 `ary_Arab` is **2.37M docs / 844M words**, not 6.1M docs /
  1.74B words. The larger figure presumably folded in `ary_Arab_removed`
  (3 files, 12.45 GB — the dedup/filter *rejects*, not a training pool).
  The MSA-leakage conclusion is unchanged; the denominator was wrong.
- `fw-darija` is gated with **no licence stated** — it cannot be treated as
  ODC-By by inheritance. Its 75.3M-token figure from Phase 0 is unverified
  and the corpus is not usable until licence + access resolve.
- `projenix/Fineweb-Darija` appeared 18 Dec 2026 (day before this audit),
  ODC-By, with published filter code + report. Useful cross-check; not a
  substitute for our own filter (unknown provenance of the uploader,
  single-author heuristic, no native-speaker validation reported).

## 2. Method: Darija-vs-MSA lexicon filter v0

`src/data_audit/lexicon.py` — transparent seed lexicon, not a trained
classifier and not ground truth.

- 187 Darija markers / 89 MSA markers after normalisation folding
  (interrogatives واش/شنو/كيفاش, dyal-possession, كاين existential,
  غادي future, ماشي negation, pronouns/demonstratives, common verb forms;
  MSA: الذي/هذا/هل/سوف/ليس/لقد + formal connectors). Sources: Caubet 1993,
  Harrell 1962, Heath 2002, Meftouh et al. 2015 (PADIC), Outchakoucht &
  Es-Samaali 2021 (DODa forms cited, data not used); grammar summaries
  cross-checked 19 Dec 2026. Full citations in the module docstring.
- Pattern markers: `ma-...-sh` negation, `ka-/ki-` aspect prefix (capped,
  reported separately for ablation).
- Shared words (في/من/على, باب/دار/سوق…) excluded from both lists — they
  raise both scores and destroy the ratio. Weak markers down-weighted 0.25.
  Each marker counts at most 3×/doc; Darija label needs ≥3 *distinct strong*
  markers, density ≥2/100 Arabic tokens, and ≥1.5× the MSA density.
- Classes: `darija` / `msa` / `mixed` (both signals, neither dominates) /
  `low_signal` (neither reaches threshold — simple MSA, lists, boilerplate,
  other dialects; **not** evidence of Darija) / `short` (<25 Arabic tokens).
- Sampling: 30 row groups evenly spaced across the 2,366-group train file
  (seeded offset, seed 20261219), all 1,000 docs/group, via HTTP range
  reads at the pinned revision. CIs are cluster-bootstrap by row group
  (1,000 reps) — documents inside a group are not independent.
- Validation: `arb_Arab` MSA control (false-positive rate), Moroccan
  Wikipedia (formal-Darija recall), projenix selection (agreement with an
  independent lexicon filter), threshold sensitivity grid.
- Script/code-switch: token script shares; Latin tokens classified
  FR/EN/Arabizi/other by stopword lexicons + Arabizi digit-letter pattern
  (3/7/9/2). Heuristic — proper nouns and shared FR/EN forms land in
  "other", so FR/EN rates are lower bounds.
- Dedup: exact normalised-text hash + MinHash(64) LSH over word 5-gram
  shingles, candidate pairs verified at Jaccard ≥0.8; plus FineWeb-2's own
  `minhash_cluster_size`.
- Tokens are **estimates**: words × measured fertility on Darija-filtered
  web text from `docs/fertility-audit.md` §4 (Ministral 3 2.044, Qwen3.5
  2.055, Gemma 4 2.133, Qwen3 2.409; Darija Wiki 2.445–2.743). The older
  1.274–2.307 range in `stats.json` is superseded: the fertility audit did
  not reproduce 1.274 (the 32k Darija tokenizer measures 1.728).

## 3. Results

### 3.1 MSA leakage in FineWeb-2 `ary_Arab` (n=30,000 docs, 9.30M words)

| Class | Docs | Doc % | Words | Word % | Mean words/doc |
|---|---:|---:|---:|---:|---:|
| Darija-dominant | 583 | 1.94 | 319,861 | 3.44 | 549 |
| MSA-dominant | 25,157 | 83.86 | 7,034,287 | 75.61 | 280 |
| Mixed | 166 | 0.55 | 38,519 | 0.41 | 232 |
| Low-signal | 4,094 | 13.65 | 1,910,763 | 20.54 | 467 |
| Short (<25 Arabic tokens) | 0 | 0.00 | — | — | — |

95% cluster-bootstrap CIs (30 row groups, 1,000 reps): Darija doc share
1.72–2.23%, word share 2.72–4.28%; MSA doc share 83.15–84.52%, word share
70.48–80.62%. Word-share CIs are wide because a few very long documents
dominate word counts (Darija docs: median 167 words, mean 549, p99 10,884,
max 13,653; all docs: median 176, mean 310, p99 3,144, max 17,423).

Threshold sensitivity (Darija density threshold × dominance ratio):
Darija doc share ranges **1.56–2.31%** across the full grid
(`stats.json:sensitivity_grid`); at ratio 1.5, thresholds 1.0/1.5/2.0/3.0/
4.0 per 100 give 2.00/1.98/1.94/1.81/1.67% of docs but 369k/364k/320k/
186k/147k sample words — stricter thresholds mostly drop *long*
borderline documents, which is where precision is bought.

Eyeball check (excerpts in `examples.jsonl`): Darija-labelled docs are
often Moroccan news/forum pages with Darija headlines, quotes or comments
around MSA body text — "Darija-dominant by function-word density", not
pure spoken Darija. Low-signal docs are mostly plain MSA news with few
formal markers. **Precision against native judgement is unmeasured**;
Phase 2 needs a hand-labelled stratified sample before this filter
selects training data.

Useful side-signal: GlotLID `language_score` (the `ary` classifier
confidence) averages 0.95 on Darija-labelled docs vs 0.72 on MSA-labelled
(median overall 0.73). It is a candidate pre-filter feature, not a
separator on its own.

Domains: 5,757 unique in sample; top-10 domains = 12.52% of docs;
`.ma` = 18.77%. Darija docs concentrate: goud.ma (147/583) and
kifache.com (41/583) supply ~32% of Darija-labelled docs — a register/
domain skew to cap per-domain in Phase 2. Dump years span 2017–2024
(largest: 2021, 2023, 2019).

### 3.2 Controls

| Sample | n | Darija | MSA | Mixed | Low-signal | Short |
|---|---:|---:|---:|---:|---:|---:|
| FineWeb-2 `arb_Arab` (MSA control) | 5,000 | **0.00%** | 91.52% | 0.00% | 8.48% | 0% |
| projenix selection (their Darija docs) | 5,000 | 85.20% | 2.66% | 5.08% | 7.06% | 0% |
| Moroccan Wikipedia 20231101.ary | 8,087 | 52.06% | 0.06% | 0.00% | 45.57% | 2.31% |

Wikipedia recall by article length: 14.3% (<50 words), 36.2% (50–100),
67.1% (100–200), **97.6% (200–500)**, 96.4% (>500). Wiki orthography
(fused ف/د prefixes, تي- verb prefix, لمغريب) is partly invisible to a
web-Darija lexicon; stubs are the failure mode, not long articles.

### 3.3 Script mixture and code-switching (ary sample)

- Mean Arabic token share 99.41%, Latin 0.59%; Latin-dominant docs 0.00%;
  docs with ≥5 Latin tokens 7.31% (mostly names/URLs/boilerplate:
  Latin token classes FR 4,753 / EN 4,495 / Arabizi 85 / other 41,658).
- FR code-switch docs (≥3 FR stopwords and ≥2% of tokens, ≥25 Arabic
  tokens): **0.47%** overall, 2.06% among Darija-dominant, 0.40% among
  MSA. EN code-switch: 0.63%. Arabizi-present (≥3 Arabizi markers): 0.02%.
- These are lower bounds (stopword heuristics), but the conclusion is not
  marginal: **this corpus cannot supply Arabizi or code-switch training
  data.** Construction (transliteration pairs, native-reviewed synthetic
  switching) is the only route, per strategy.md.

### 3.4 Dedup

Exact normalised-text duplicates in sample: **0**. MinHash(32) LSH over
word 5-gram shingles (8,000-doc systematic subsample): 21 candidate pairs,
**0 verified** at Jaccard ≥0.8. Upstream, FineWeb-2 already deduplicated
globally per language: `minhash_cluster_size` mean 3.17, 53.92% of kept
docs had ≥1 duplicate removed, 5.52% had ≥10, max 377. Residual dedup
work in Phase 2 is cross-source (FineWeb vs Wiki vs synthetic), not
within FineWeb-2. Wikipedia exact-duplicate rate: 0.45%.

### 3.5 Extrapolation to full `ary_Arab` train (2,365,405 docs)

- Darija-dominant docs: 1.94% → **~46,000 docs** (projenix actually
  selected 46,534 — agreement within 1.2%).
- Darija words: **29.0M** via word share × card words (843.5M), or
  **25.2M** via doc share × sample mean Darija doc length. The gap is
  word-counter + long-tail uncertainty; quote **25–29M words**.
- Tokens (estimate only): **~52–60M** on Qwen3.5/Ministral 3 (≈2.05
  tok/word), ~54–62M on Gemma 4, ~61–70M on Qwen3. Using the word-share
  95% CI (22.9–36.1M words) instead widens Qwen3.5 to ~47–74M.
  (`stats.json` still lists 37/49/67M at 1.274/1.7/2.307, the pre-fertility-audit
  factors.) Phase 0's 30–75M-token claim stands.
- High-precision core (density ≥3/100): ~58% of the Darija words
  → roughly **15–17M words**, before domain caps and human spot-checks.
- Mixed + low-signal docs (14.2% of docs, 21% of words) contain
  additional Darija fragments; sentence-level mining could recover some,
  at unknown precision. Not counted in the budget.


## 4. Licence decisions (D1–D3 decided 19 Dec 2026; D4–D5 open)

Each decision is recorded in provenance records via `licence_decision`
(see `data/PROVENANCE.md`). Default until decided: quarantine/eval-only.

**D1–D3 decided by Aymane on 19 Dec 2026** (recorded below; carry into
provenance as `licence_decision: {decision, decided_by: "Aymane",
date: "2026-12-19"}`). D4–D5 remain open.

- **D1 — PADIC (GPLv3). DECIDED: excluded from training.** 6,400 parallel
  sentences/variety; Moroccan (Casablanca/Rabat) added after the 2015
  paper (~37k words/variety — negligible volume). GPLv3 copyleft clearly
  covers redistributing the corpus; whether it reaches model weights is
  legally unsettled. Allowed for internal, undistributed tooling only
  (dialect-ID / MSA-leakage filter development, lexicon checks) and as
  dev data; never `train`, never redistributed.
- **D2 — Moroccan Wikipedia (CC BY-SA). DECIDED: approved for training.**
  Card says CC BY-SA 3.0 + GFDL; site text is CC BY-SA 4.0. 20231101 dump:
  8,087 articles, 1.14M words; live site (19 Dec 2026): 21,280 articles,
  5.35M article words. Include as a labelled `formal_darija_wiki` slice
  (`licence_status: share_alike`, `approved_train`), attribution on the
  data card, and any processed/filtered Wikipedia text published only
  under CC BY-SA. Cap its share of the mix (formal register). Take the
  Wikimedia dump directly, not the atlasia repack (gated; card claims
  CC BY 4.0, inconsistent with SA terms). Residual risk: whether weights
  are an SA "adaptation" is unsettled.
- **D3 — DODa (text). DECIDED: approved for training, release becomes
  non-commercial.** The MIT-vs-NC conflict is resolved: the repo's current
  `LICENSE` file (github.com/darija-open-dataset/dataset, checked 19 Dec
  2026) is *Creative Commons Attribution-NonCommercial 4.0*, and its
  README says commercial use needs the authors' permission. Aymane chose
  to train on it anyway (`licence_status: non_commercial`,
  `approved_train`). Consequences: (1) any model trained on DODa is
  released for non-commercial use only; (2) attribution to Outchakoucht &
  Es-Samaali (arXiv 2103.09687, 2405.13016); (3) keep DODa rows separable
  by `source.dataset_id` so a commercial-clean variant can be retrained
  without them; (4) DODa-500K is ~90% synthetic (452K of 500K rows): tag
  those `synthetic` and prefer the ~48K human rows.
  DODa-audio (separate, atlasia, gated, card says MIT) is not covered by
  this decision: request access and re-verify terms on grant.
- **D4 — sawalni-ai/fw-darija.** Gated, **no licence stated** (37,352
  docs). Cannot inherit ODC-By by assumption. Options: (a) exclude
  [recommended — our own/projenix filtering supersedes it], (b) contact
  authors for licence + access.
- **D5 — projenix/Fineweb-Darija as a source.** ODC-By, filter code and
  report published, created 18 Dec 2026 by an unknown uploader.
  Options: (a) reproduce the selection ourselves from FineWeb-2 at a
  pinned revision [recommended — clean provenance, same scale, our
  filter + human spot-check], (b) use projenix as-is with attribution.
  Either way it is the same underlying Common Crawl text; do not count
  both in any budget.


## 5. Realistic clean-token budget for Phase 2/3

Licence-clean, native, Arabic-script Darija available today:

| Slice | Words | Tokens (est., Qwen3.5/Ministral → Qwen3 fertility) | Status |
|---|---:|---:|---|
| FineWeb-2 ary, Darija-dominant (default filter) | 25–29M | 52–70M | ODC-By, ready to build |
| — high-precision core (density ≥3/100) | ~15–17M | ~31–41M | subset of above |
| Moroccan Wikipedia 20231101 | 1.14M | 2.8–3.1M | CC BY-SA, approved (D2) |
| Moroccan Wikipedia fresh dump (live size) | ~5.35M | ~13–15M | CC BY-SA, approved (D2) |
| PADIC Moroccan | ~0.04M | ~0.1M | GPLv3, excluded from training (D1) |
| DODa text (human rows) | not yet measured (~48K entries) | not yet measured | CC BY-NC, approved (D3); makes release non-commercial |
| DODa-audio transcripts | unknown (12,743 short clips) | unknown | gated MIT, access not yet requested |
| Arabizi / FR code-switch from mined sources | ~0 | ~0 | must construct |

Planning read for Phase 2/3:

- **SFT (Phase 3)** is not token-bound by this corpus; instruction data
  quality/diversity binds first. The web corpus's role is
  native-grounded synthetic generation + register anchoring.
- **CPT pilot (Phase 4):** one epoch over the full clean Darija slice is
  52–70M tokens — inside one week of Kaggle quota at strategy.md's
  28–130M tok/week planning bounds, before replay mixture. That is
  enough for a pilot with replay, not enough for CPT at NileChat scale;
  multi-epoch + synthetic expansion decisions need the Phase 3 ablation
  evidence first.
- Do not budget fw-darija, Atlaset, or any gated/unclear source; DODa is the one approved NC source (D3). Do not
  double-count projenix + our own FineWeb-2 selection (same text).
- Biggest data risks, in order: (1) register purity of the
  Darija-dominant slice (news-with-Darija vs spoken Darija),
  (2) domain concentration (goud.ma/kifache ≈32% of Darija docs),
  (3) Arabizi/code-switch absence, (4) regional coverage unknown
  (web data carries no region labels; Hassaniya/Souss/Shamali presence
  is unmeasured).


## 6. Limitations

- Lexicon heuristic: misses Darija written with MSA-leaning spelling,
  over-weights function-word-dense genres (dialogue, forums) vs formal
  Darija; other Maghrebi dialects (Algerian/Tunisian) share markers and can
  false-positive as "Darija" — region is `unknown` for web data.
- No native-speaker labels yet: precision/recall are proxied by controls,
  not measured against human judgement. Phase 2 gate needs a hand-labelled
  stratified sample (≥300 docs) before the filter selects training data.
- Row-group cluster sampling: CIs account for clustering, but ordering
  inside the parquet (by dump/domain) can still bias domain mix.
- Arabizi/code-switch rates are lower bounds (stopword heuristics; Latin
  script Darija without digit-letters or seed markers is missed).
- Word counts are whitespace counts; the FineWeb-2 card's 844M words may
  use a different counter (projenix's class word counts sum to 741M).
