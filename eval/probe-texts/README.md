# Probe texts — BPB/PPL slices + draft generation prompts (19 Dec 2026)

Built by `build_probe_texts.py` from files already in this repo (no downloads):
`docs/fertility-results/samples.jsonl` (+ `provenance.json`, Track B) and
`eval/items/seed_v0.jsonl` (Track A draft). Re-running the builder reproduces
byte-identical outputs; hashes in `manifest.json`. A slim copy (id/slice/text/
validity) is embedded, hash-verified, in `notebooks/kaggle_probe.ipynb`, so the
Kaggle run needs no separate dataset upload. **Decision-grade: NO** — blockers
below; this set supports smoke + provisional ranking only.

## PPL slices (`ppl_text.jsonl`, 323 texts)

Method: per slice, quality filter (30–320 chars, ≥55% alphabetic, no URL/email,
no 6+ char runs, ≤4 `!`/`?`) → seeded shuffle (20261219) → bundle sentences into
one text. Texts are **sentence bundles, not coherent passages**: identical text
for every model makes cross-model BPB exact, but cross-slice gaps carry a
bundle-boundary confound. Each row carries `source_offsets`,
`sentence_sha256[]`, `text_sha256`, and a `validity` label.

| Slice | Texts | Sentences | UTF-8 bytes | Words | Source | Licence | Validity |
|---|---:|---:|---:|---:|---|---|---|
| `darija_arabic` | 46 | 368 | 72,746 | 6,934 | `projenix/Fineweb-Darija` @ `d5f81032…` (FineWeb-2 `ary_Arab`, lexicon-filtered) | ODC-By 1.0 + Common Crawl terms | human web; filter unvalidated, residual MSA likely |
| `arabizi_translit_derived` | 47 | 376 | 44,424 | 7,003 | deterministic transliteration of the Darija-filtered sentences (in-repo) | derived, ODC-By 1.0 | **NOT native Arabizi** — consonantal spelling understates real length; paired lower bound only |
| `arabizi_authored_exploratory` | 40 | 200 | 13,253 | 2,283 | AI-authored frames, slot-filled (in-repo, fertility audit) | authored, CC0 intent | **exploratory only** — synthetic PPL text invalidates decision use (probe-plan §2) |
| `code_switch_fr` | 46 | 368 | 68,159 | 7,273 | mined from `projenix/Fineweb-Darija` docs (≥4 Arabic + ≥2 Latin words) | ODC-By 1.0 + Common Crawl terms | human web; Latin spans include names/loanwords, not only FR switch points |
| `msa_control` | 48 | 384 | 90,552 | 8,290 | `HuggingFaceFW/fineweb-2` `arb_Arab` @ `af9c1333…` | ODC-By 1.0 + Common Crawl terms | human web control |
| `fr_control` | 48 | 384 | 44,164 | 6,924 | `HuggingFaceFW/fineweb-2` `fra_Latn` @ `af9c1333…` | ODC-By 1.0 + Common Crawl terms | human web control |
| `en_control` | 48 | 384 | 41,720 | 6,877 | `HuggingFaceFW/fineweb` `sample-10BT` @ `9bb295dd…` | ODC-By 1.0 + Common Crawl terms | human web control |

Attribution owed under ODC-By: FineWeb-2 / FineWeb (Hugging Face) and
projenix/Fineweb-Darija, with Common Crawl terms applying to the underlying
web text. No NC/gated/unclear source is used. Moroccan Wikipedia (CC BY-SA)
was deliberately excluded to keep the set share-alike-free.

## The Arabizi gap (blocker, stated plainly)

There is **no licence-clean native held-out Arabizi text in this repo**:
TerjamaBench (MIT) is gated-auto, Arabizi-Morocco is CC-BY-NC + synthetic,
DODa has a licence conflict (fertility-audit.md §2). The two Arabizi slices
above are provisional substitutes with different failure modes (derived
orthography vs synthetic content). The pre-registered 40% Darija-BPB component
cannot be scored decision-grade until a native Arabizi held-out slice
(≥500 sentences, native-validated, licence-clean) replaces them — or Aymane
accepts the TerjamaBench gate on his account and its Aribizi side is used
eval-only. Do not average the two provisional slices into a fake "Arabizi BPB".

## Generation prompts (`generation_prompts.jsonl`, 24)

Stratified first-by-id pick from the **draft** seed: register-fidelity Arabizi
6, FR–Darija mirror 6, code-switch 4, Arabizi generation 4, MSA-fallback probe
4. Every row is `DRAFT-NEEDS-NATIVE-REVIEW`; completions collected now are for
pipeline validation and later human reading, not a register-fidelity score.
If native review edits/rejects prompts, generation must be re-run on the
frozen set before the 25% decision component is scored.

## Contamination vs eval seed

Checked against all 170 seed items' prompt+reference fields: **0 PPL texts**
with an exact match, **0** with a normalised word 8-gram overlap
(`manifest.json: contamination_vs_eval_seed`). Generation prompts are drawn
from the seed by construction (ids recorded). Training rule: every
`sentence_sha256` in `ppl_text.jsonl` is eval-only — exclude those sentences
(and near-duplicates) from any CPT/SFT pool by hash before training; the
source web corpora are training candidates, these held-out sentences are not.

## Hashes (freeze these before run 1; changing inputs mid-shortlist voids comparison)

- `ppl_text.jsonl` SHA-256 `91049bb53db34b6a1b4be3e8cb63b74feae8432ff60917a0a21fabacd834f6df`
- notebook-embedded slim PPL SHA-256 `f80aa1d5b5a6bd00e11316b4ea76b887be15b398d0b96350e65c90d1ed68312d`
- `generation_prompts.jsonl` SHA-256 `96c6432ea1320b9141b692ed36e3a6a8005c7a087a27103763a83612ae4e2a5c`
