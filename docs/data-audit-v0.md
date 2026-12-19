# Data audit v0 — Track C (19 Dec 2026)

Phase 1 data audit. **No training, no spending.** Licence-clean candidates
only were sampled; NC/gated/unclear sources were inspected at metadata level
only and are tagged eval-only/quarantine. Code: `src/data_audit/`.
Machine outputs: `data/audit-v0/sources.json`, `data/audit-v0/stats.json`,
`data/audit-v0/examples.jsonl` (≤60 excerpts ≤280 chars). Raw samples live in
gitignored `data/raw/audit-v0/` — no bulk corpus is committed.

## Headline findings

All figures from `data/audit-v0/stats.json` (seed 20261219) unless marked
**[estimate]**. Token figures use the *measured* fertilities in
`docs/fertility-audit.md` §4, not the older 1.274–2.307 range.

- **FineWeb-2 `ary_Arab` is ~2% Darija by document.** Of 30,000 sampled
  docs the lexicon filter labels 1.94% Darija (95% CI 1.72–2.23%), 83.86%
  MSA (83.15–84.52%), 0.55% mixed, 13.65% low-signal. By words Darija is
  3.44% (2.72–4.28%), because a few very long Darija docs dominate.
- **The full subset holds roughly 23–36M words of doc-level Darija
  [estimate]** (~46k docs), i.e. **~47–74M tokens on Qwen3.5/Ministral 3**
  before any quality, PII or toxicity filtering. Central estimate 52–60M.
- **Filter checks out on the controls we have:** 0 of 5,000 MSA control
  docs labelled Darija; 85.2% of an independent Darija selection (projenix)
  agrees. Recall on formal Darija (Wikipedia) is only 52% of articles.
- **The web pool has essentially no Arabizi** (0.02% of docs) and little
  French code-switch (0.47% of docs; 2.06% within Darija docs). Arabizi
  and code-switch must come from elsewhere in Phase 2.
- **No duplication left to remove at sample level** (0 exact, 0 verified
  near-dup pairs); FineWeb-2 already collapsed clusters (mean cluster size
  3.17).
- Licence status blocks four of the eight sources inspected (§4).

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
| PADIC (SourceForge) | n/a | no | GPLv3 | 6,400 parallel sentences/variety (paper); Moroccan added in later extension (Casablanca/Rabat) | metadata only — copyleft decision pending |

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
- Tokens are **estimates**: words × [1.274 … 2.307] tokens/word
  (Darija-specific vs Qwen2.5 tokenizer, `docs/landscape.md`). The
  fertility track owns the real measurement.

## 3. Results

### 3.1 FineWeb-2 `ary_Arab` — label shares (30,000 docs, 9.30M words)

| Label | Docs | Doc % (95% CI) | Words | Word % (95% CI) | Mean words/doc |
|---|---|---|---|---|---|
| darija | 583 | 1.94 (1.72–2.23) | 319,861 | 3.44 (2.72–4.28) | 548.6 |
| msa | 25,157 | 83.86 (83.15–84.52) | 7,034,287 | 75.61 (70.48–80.62) | 279.6 |
| mixed | 166 | 0.55 | 38,519 | 0.41 | 232.0 |
| low_signal | 4,094 | 13.65 | 1,910,763 | 20.54 | 466.7 |

CIs are the row-group cluster bootstrap (30 clusters, 1,000 reps); computed
for darija and msa only. No doc fell under the `short` threshold.

- **Length.** All docs: median 176 words, p90 542, p99 3,144. Darija docs:
  median 167 but mean 548.6 and p99 10,884 — a heavy tail. The word share
  (3.44%) is therefore driven by a handful of long documents; the doc share
  (1.94%) is the more stable figure.
- **Sensitivity.** Across the 15-cell threshold grid (density 1–4 per 100
  tokens × MSA ratio 1.0–2.0) the Darija doc share runs 1.56–2.31% and MSA
  stays 83.6–84.4%. The headline conclusion (≈2% Darija, ≈84% MSA) does not
  depend on the chosen threshold. Darija words in the sample range
  141k–390k across the grid (×2.8), so the *word* volume is much more
  threshold-sensitive than the share.
- **Marker profile.** Top Darija markers: غدا, حاجه, ديال, شي, هاد, صحيح,
  ليه, باش. Several (غدا, صحيح, شي) also occur in MSA; they are expected to
  inflate scores slightly and are a target for the hand-labelled check.
  Mean Darija marker density over all docs is 0.40/100 tokens (median 0)
  vs 3.40 for MSA markers.
- **FineWeb-2's own LID.** Mean `language_score` is 0.95 for docs we label
  Darija and 0.72 for those we label MSA: GlotLID is far less sure about
  the MSA-heavy bulk of the `ary` subset, consistent with MSA leakage.
- **Domains.** 5,757 unique domains; top 10 hold 12.5% of docs; `.ma` TLD
  18.8%. The largest domains are Moroccan news sites written in MSA
  (kech24.com 546 docs / 1 Darija; assabah.ma 535 / 0). Darija concentrates
  in a few outlets: goud.ma 140 of 387 docs (36%), kifache.com 40 of 404.
- **Script and code-switch.** Mean Arabic-script token share 99.4%; no doc
  is Latin-dominant. 7.31% of docs have ≥5 Latin tokens, mostly names/URLs
  (`latin_other`). French code-switch in 0.47% of docs overall, 2.06% of
  Darija docs vs 0.40% of MSA docs. Arabizi in 0.02% of docs (85 tokens in
  9.3M words). English code-switch 0.63%.
- **Dedup.** 0 exact duplicates in 30k docs; MinHash LSH on an 8,000-doc
  subsample gave 21 candidate pairs, 0 verified at Jaccard ≥0.8. FineWeb-2
  metadata: mean `minhash_cluster_size` 3.17, 53.9% of kept docs had ≥1
  removed duplicate, 5.5% had ≥10 (max 377). Rehydration by cluster size
  is an option for Phase 2, not counted in the budget.
- **Time.** Sampled docs span CC dumps 2017–2024; 2021 is the largest year
  (5,286 docs), 2024 the smallest (1,529).

### 3.2 Filter validation

| Check | Set | Result | What it tells us |
|---|---|---|---|
| False positives | FineWeb-2 `arb_Arab`, 5,000 docs (MSA control) | 0 darija, 0 mixed; 91.52% msa, 8.48% low_signal | No MSA doc mislabelled Darija (rule-of-three upper bound ≈0.06%) |
| Recall, formal Darija | Moroccan Wikipedia `20231101.ary`, all 8,087 articles | 52.06% darija (73.96% of words), 0.06% msa, 45.57% low_signal, 2.31% short | Long articles pass; stubs (low_signal mean 78 words) lack markers. Recall on formal register is weak |
| Agreement | projenix/Fineweb-Darija, 5,000 of its docs | 85.2% darija (96.49% of words), 5.08% mixed, 2.66% msa, 7.06% low_signal | An independent lexicon filter selects nearly the same material; disagreements are short docs |

Not yet measured: precision/recall against native-speaker labels (needs
the ≥300-doc hand-labelled sample, §6), and false positives from other
Maghrebi dialects (no Algerian/Tunisian control was run).

### 3.3 Other samples

- **Moroccan Wikipedia** (complete dump, 8,087 articles, 1.14M words):
  median 99 words/article; exact-dup rate 0.45%; French code-switch in
  0.37% of articles. Formal, encyclopedic register.
- **projenix/Fineweb-Darija** (5k sample): longer docs (mean 665.6 words),
  more Latin script (23.3% of docs with ≥5 Latin tokens), French
  code-switch 1.70%, Arabizi 0.80% of docs — richer in code-switch than the
  raw pool, as expected of a Darija-selected subset. It is a subset of the
  same FineWeb-2 data, so it is **not additive** to §3.1.
- **FineWeb-2 `arb_Arab`** (MSA control): French code-switch 0.14%,
  English 2.38% of docs.

### 3.4 Extrapolation to the full `ary_Arab` train split **[estimate]**

Card totals: 2,365,405 docs / 843,523,994 words. Sample mean is 310.1
words/doc vs card 356.6, so whitespace counting and the card's counter
differ; both routes are shown.

| Quantity | Value |
|---|---|
| Darija docs (doc share × card docs) | ~45,967 |
| Darija words via word share (3.44% × card words) | ~29.0M |
| Darija words via sample mean words/doc | ~25.2M |
| Darija words, word-share 95% CI | ~22.9M–36.1M |
| Darija words, across the sensitivity grid | ~12.8M–35.4M |

The ~46k-doc estimate matches projenix's independent 46,534 docs /
29.5M words.

## 4. Licence decisions needed from Aymane

Every item below is **pending owner decision**. Nothing in this list has
been downloaded beyond what §1 records, and nothing goes into a training
mix until Aymane decides. The "proposal" column is a suggestion to react
to, not a decision.

| # | Source | Issue | Options | Proposal (not decided) | Status |
|---|---|---|---|---|---|
| L1 | FineWeb-2 `ary_Arab` | ODC-By 1.0 covers the compilation only; page copyright and Common Crawl terms still apply | (a) use for training with attribution + no raw-text redistribution; (b) exclude | (a) — standard practice for FineWeb-derived training data; keep the provenance tags | **Pending owner decision** |
| L2 | Moroccan Wikipedia (`wikimedia/wikipedia` 20231101.ary) | CC BY-SA 3.0 + GFDL (card); site text CC BY-SA 4.0. Share-alike may attach to redistributed derived *datasets*; how it applies to model weights is unsettled | (a) train, never redistribute derived text, attribute in model card; (b) eval/seed-positive only; (c) exclude | (b) until the release licence is chosen, then revisit | **Pending owner decision** |
| L3 | atlasia/Moroccan-Darija-Wiki-Dataset | Gated; card says CC BY 4.0, which conflicts with Wikipedia's CC BY-SA | (a) ignore and use the upstream dump (L2) instead; (b) accept gate and use under CC BY-SA terms | (a) — upstream dump has the same content with a clear licence | **Pending owner decision** |
| L4 | PADIC (SourceForge) | GPLv3 copyleft on 6,400 parallel sentences per variety | (a) eval only; (b) train and accept copyleft risk on outputs; (c) exclude | (a) | **Pending owner decision** |
| L5 | atlasia/DODa-audio-dataset | Gated (auto); MIT on card; transcripts in Latin and Arabic script — a rare Arabizi source | (a) Aymane accepts the gate on his HF account, then audit transcripts; (b) skip | (a) — the only audited candidate with authored Arabizi | **Pending owner decision** (needs Aymane's HF account) |
| L6 | sawalni-ai/fw-darija | Gated, **no licence stated**; cannot inherit ODC-By | (a) ask the authors for a licence; (b) exclude | (b) for now; overlaps L1 anyway | **Pending owner decision** |
| L7 | projenix/Fineweb-Darija | ODC-By; uploader provenance unknown; created the day before this audit | (a) cross-check only; (b) use as a filtered shortcut | (a) — our own filter on L1 reaches the same docs | **Pending owner decision** |

Gated evaluation sets outside this audit (FLORES+ ary, TerjamaBench, Jais
evals) also need Aymane to accept their terms on his own account; see
`docs/fertility-audit.md` §2 and `data/README.md`.

Checked 19 Dec 2026. Status of each: **proposed, awaiting Aymane**. Until
Aymane decides, every source below stays out of the train pool
(`quarantine` / `excluded`), per `data/PROVENANCE.md` rule 2.

**D1. DODa (Darija Open Dataset, text, ~150K entries / DODa-500K).**
The Phase 0 "MIT vs CC BY-NC" conflict is resolved: the repo's current
`LICENSE` file (github.com/darija-open-dataset/dataset) is *Creative Commons
Attribution-NonCommercial 4.0*, and its README says commercial use needs
permission from the authors. The project site also says CC BY-NC 4.0 (its
link still points at MIT). Status: `non_commercial`.
Proposed: exclude from training. Optionally ask the authors for written
permission; if granted, record it as the licence decision. DODa-500K is also
~90% synthetic (452K of 500K rows), so its training value is lower than the
headline count. Using it would make any release research-only.

**D2. Moroccan Wikipedia (`wikimedia/wikipedia` `ary`, and
`atlasia/Moroccan-Darija-Wiki-Dataset`).** Text is CC BY-SA 4.0 (older
revisions CC BY-SA 3.0 + GFDL). The atlasia copy's "CC BY 4.0" card cannot
relax that; treat it as CC BY-SA.
Proposed: allow in the train pool as `share_alike`, with attribution in the
data card, and publish any processed/filtered Wikipedia text only under
CC BY-SA. This is common practice for open LLMs; whether model weights are a
share-alike "adaptation" is legally unsettled, which is the residual risk.
Register is formal (`formal_darija_wiki`), so cap its share of the mix.

**D3. PADIC (SourceForge, GPLv3).** Moroccan portion is a few thousand
parallel sentences. GPL on a dataset is unusual; if a trained model counts as
a derivative work, copyleft terms could attach to the weights.
Proposed: keep out of the train pool. Allowed for internal, undistributed
tooling (dialect-ID / MSA-leakage filter development, lexicon checks). Small
size makes the loss negligible.

**Gated sets (no licence call needed, Aymane must click "accept" on HF):**
TerjamaBench (MIT, gated, eval-only), FLORES+ on HF (CC BY-SA 4.0, gated;
card says "should not be used as training data"), Jais-2-8B-Chat
(Apache-2.0, gated; card lists inappropriate uses). Accepting is a personal
agreement by the account holder and cannot be automated.

## 5. Realistic clean-token budget for Phase 2/3

Scope: native, Arabic-script Darija at document level, **before** quality,
PII and toxicity filtering. The loss from those filters has not been
measured, so no post-filter number is given; treat every row as a ceiling.
Tokens = words × measured fertility on the matching slice
(`docs/fertility-audit.md` §4: Darija-web-filtered for FineWeb-2,
Darija-Wiki for Wikipedia).

| Source | Words | Qwen3.5 (2.055) | Ministral 3 (2.044) | Gemma 4 (2.133) | Qwen3 (2.409) | Usable now? |
|---|---|---|---|---|---|---|
| FineWeb-2 `ary_Arab`, central (25.2M–29.0M words) | ~25–29M | ~52–60M | ~52–59M | ~54–62M | ~61–70M | Pending L1 |
| FineWeb-2 `ary_Arab`, 95% CI (22.9M–36.1M words) | ~23–36M | ~47–74M | ~47–74M | ~49–77M | ~55–87M | Pending L1 |
| Moroccan Wikipedia, Darija-labelled articles (Wiki fertility) | 0.84M | ~2.1M | ~2.1M | ~2.1M | ~2.3M | Pending L2 |
| projenix / fw-darija | — | not additive (subsets of FineWeb-2) | | | | — |

Wiki fertilities: Qwen3.5 2.492, Ministral 2.445, Gemma 4 2.504, Qwen3 2.743.

**Planning figure: ~50–60M tokens of native Arabic-script Darija on a
Qwen3.5- or Ministral-class tokenizer, ~75M at the top of the CI, before
quality filtering.** That sits inside the 30–75M range in
`docs/data-program.md` and narrows it from above; after quality/PII
filtering the real number will be lower by an amount still to be measured.
Qwen3 needs ~17% more tokens for the same text.

Not counted, possible upside:

- Mixed-label docs: ~3.5M words at doc level **[estimate]** (0.41% of
  words × card words); sentence-level extraction could recover part.
- Low-signal docs: ~173M words **[estimate]**; some contain Darija
  sentences, but yield is unknown until sentence-level filtering is run.
- FineWeb-2 rehydration (upsampling by `minhash_cluster_size`) — changes
  effective epochs, not unique tokens.

Gaps this budget cannot fill:

- **Arabizi**: effectively zero in the web pool (0.02% of docs). Needs DODa
  transcripts (L5), authored data, or a separate Latin-script mining pass.
- **French code-switch**: present in ~2% of Darija docs only.
- Earlier `stats.json` token ranges (36.9M–66.9M) used the 1.274 factor,
  which the fertility audit did not reproduce; the table above supersedes
  them.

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
