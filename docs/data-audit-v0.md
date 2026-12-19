# Data audit v0 — Track C (19 Dec 2026)

Phase 1 data audit. **No training, no spending.** Licence-clean candidates
only were sampled; NC/gated/unclear sources were inspected at metadata level
only and are tagged eval-only/quarantine. Code: `src/data_audit/`.
Machine outputs: `data/audit-v0/sources.json`, `data/audit-v0/stats.json`,
`data/audit-v0/examples.jsonl` (≤60 excerpts ≤280 chars). Raw samples live in
gitignored `data/raw/audit-v0/` — no bulk corpus is committed.

## Headline findings

<!-- NUMBERS -->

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

- 203 Darija markers / 89 MSA markers after normalisation folding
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

<!-- RESULTS -->

## 4. Licence decisions needed from Aymane

<!-- DECISIONS -->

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

<!-- BUDGET -->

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
