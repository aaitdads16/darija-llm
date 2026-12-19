# Tokenizer fertility audit — Phase 1, Track B (19 Dec 2026)

CPU-local, tokenizer-files-only, no training, no spend. Script:
`src/fertility_audit.py` (pinned deps in its header). Raw outputs:
`docs/fertility-results/` (`results.json`, `results.csv`, `samples.jsonl`,
`provenance.json`, `run.log`). Seed 20261219; 2,000-rep sentence-level
bootstrap CIs. Every number below is from that run; nothing is quoted from
memory.

## 1. Verified checkpoints (HF Hub, 19 Dec 2026)

All nine shortlisted checkpoints **exist, are ungated, and are tagged
Apache-2.0**. No substitutions were needed for the shortlist. Exact IDs
(base variants measured; revision SHAs + tokenizer SHA-256 in
`results.json`):

| Checkpoint | Gated | Licence tag | Vocab | Tokenizer identity |
|---|---|---|---|---|
| `Qwen/Qwen3.5-4B-Base`, `Qwen/Qwen3.5-9B-Base` | no | apache-2.0 | 248,066 | identical file both sizes; **new 248k tokenizer** vs Qwen3's 151,669. Non-base `Qwen/Qwen3.5-4B` differs only in special tokens (248,070), fertility identical to 3 decimals |
| `Qwen/Qwen3-4B/8B/14B` | no | apache-2.0 | 151,669 | identical file all sizes; fertility **exactly equal to Qwen2.5-7B on every slice** |
| `google/gemma-4-E4B`, `google/gemma-4-12B` | no | apache-2.0 | 262,144 | files differ (hash) but fertility identical to 3 decimals on every slice — difference is not in merge behaviour on this text |
| `mistralai/Ministral-3-8B-Base-2512`, `-14B-Base-2512` | no | apache-2.0 | 131,072 | identical file both sizes |
| `Qwen/Qwen2.5-7B` (control) | no | apache-2.0 | 151,665 | — |
| `humain-ai/ALLaM-7B-Instruct-preview` (control) | no | apache-2.0 | 64,000 | SentencePiece `tokenizer.model` only (no tokenizer.json) |
| `QCRI/Fanar-1-9B` (control, substitute for gated Jais) | no | apache-2.0 | 128,256 | — |
| `meta-llama/Llama-3.1-8B` (control) | **manual** | llama3.1 | — | **BLOCKED**: tokenizer download HTTP 401; not circumvented via mirrors |
| `inception42/Jais-2-8B-Chat` (control) | **auto** | apache-2.0 | — | **BLOCKED**: HTTP 401 until account holder accepts conditions |
| `OiQ/daa-tokenizers` shared 32k WordPiece/BPE (claim source) | no | mit | 32,000 | Darija-specific tokenizers behind the 1.274 claim, measured directly |
| `SI2M-Lab/DarijaBERT` (encoder reference) | no | **none stated** | 80,000 | measurement only; licence unresolved, do not redistribute |

Licence caveat: tags + card front-matter were verified via the Hub API;
full LICENSE-file reading per checkpoint is still owed before any training
run (strategy.md rule). Gemma 4 being plain Apache-2.0 (not Gemma terms)
is the notable change vs Gemma 1–3.

## 2. Samples: provenance, licences, sizes

Sentence is the sampling/bootstrap unit. Web slices: seeded offsets spread
over the whole corpus via the HF datasets-server, ≤4 sentences/document,
≥6 batches, sentences 5–40 whitespace words, ≥80% target-script letters,
URLs/emails stripped, NFC-normalised, deduped. 400 sentences/slice unless
noted. Exact sentences + source offsets in `samples.jsonl`; dataset
revision SHAs in `provenance.json`.

| Slice | Source | Licence | n | Words | Register / caveat |
|---|---|---|---|---|---|
| darija_fw_filtered | `projenix/Fineweb-Darija` (FineWeb-2 ary_Arab, Darija lexicon-filtered) | ODC-By 1.0 + Common Crawl terms | 400 | 7,095 | web Darija; filter is the dataset author's, unvalidated here; spot-check still shows MSA headlines mixed in |
| darija_fw_rawlabel | `HuggingFaceFW/fineweb-2` config `ary_Arab` | ODC-By 1.0 + CC terms | 400 | 8,675 | raw GlotLID label; heavy MSA contamination (see §4) |
| darija_wiki | `wikimedia/wikipedia` `20231101.ary` (8,087 articles) | CC BY-SA 3.0 / GFDL | 400 | 7,150 | formal/encyclopedic, diacritic-heavy orthography; not vernacular |
| msa_fw | FineWeb-2 `arb_Arab` | ODC-By 1.0 | 400 | 8,374 | MSA control |
| fr_fw | FineWeb-2 `fra_Latn` | ODC-By 1.0 | 400 | 6,917 | French control |
| en_fw | `HuggingFaceFW/fineweb` `sample-10BT` | ODC-By 1.0 | 400 | 6,936 | English control |
| codeswitch_web | mined from darija_fw_filtered docs: ≥4 Arabic-script + ≥2 Latin words | ODC-By 1.0 | 376 | 7,307 | real web mixing; Latin spans include names/loanwords, not only FR switch points |
| arabizi_authored | AI-authored frames, slot-filled (in script) | authored, CC0 intent | 200 | 2,283 | **exploratory**: not native-validated; no licence-clean native Arabizi corpus was accessible (TerjamaBench MIT but gated-auto; Arabizi-Morocco CC-BY-NC + synthetic; DODa licence conflict) |
| codeswitch_authored | AI-authored, half Arabic-script+FR, half Arabizi+FR | authored, CC0 intent | 200 | 2,580 | **exploratory**, same caveat |
| arabizi_translit_paired | deterministic rule transliteration of the exact darija_fw_filtered sentences | ODC-By (derived) | 400 | 7,095 | paired script-effect lower bound; consonantal spelling understates real Arabizi length |

**Parallel-content gap (blocker):** FLORES+ (`openlanguagedata/flores_plus`,
CC BY-SA 4.0) and TerjamaBench (`atlasia/TerjamaBench`, MIT) are both
gated-auto on HF. Without Aymane accepting their conditions on his account,
there is no licence-clean n-way-parallel Darija/MSA/FR/EN slice; mirrors
were not used to circumvent the gate. Slices above are therefore
domain-matched (web) but not content-parallel, except the transliteration
pair. Fertility measurement on FLORES+ would be analysis, not training,
but access still requires accepting the gate.

## 3. Method in one paragraph

Headline fertility = total tokens / total whitespace words (punctuation-only
tokens are not words; Arabic clitics stay attached; Arabizi digit-letters
3/7/9 stay inside words). Alternative regex-word fertility
(`[^\W_]+`, splits French elisions), tokens/char (codepoints incl. spaces),
bytes/token (UTF-8 incl. spaces), % single-byte tokens (offset-span method),
% unk are in `results.csv`. No special tokens added. CIs: percentile
bootstrap resampling sentences (2,000 reps); paired token-ratio CIs vs
Qwen2.5-7B on identical sentences.

## 4. Results — tokens per whitespace word (lower = cheaper)

| Tokenizer | Darija web (filtered) | Darija web (raw label) | Darija Wiki | MSA web | FR web | EN web | Arabizi (authored) | Code-switch (authored) | Code-switch (web-mined) |
|---|---|---|---|---|---|---|---|---|---|
| Ministral-3-8B/14B-Base-2512 | 2.044 | 1.890 | 2.445 | 1.867 | 1.511 | 1.339 | 2.483 | 1.962 | 2.088 |
| Qwen3.5-4B/9B-Base | 2.055 | 1.881 | 2.492 | 1.838 | 1.530 | 1.310 | 2.408 | 1.933 | 2.092 |
| gemma-4-E4B/12B | 2.133 | 2.097 | 2.504 | 2.085 | 1.515 | 1.301 | 2.332 | 1.899 | 2.070 |
| Fanar-1-9B (control) | 2.208 | 2.141 | 2.570 | 2.131 | 1.751 | 1.327 | 2.403 | 2.031 | 2.159 |
| Qwen3-4B/8B/14B = Qwen2.5-7B (control) | 2.409 | 2.334 | 2.743 | 2.311 | 1.712 | 1.314 | 2.521 | 2.109 | 2.379 |
| ALLaM-7B-Instruct-preview (control) | 1.631 | 1.450 | 2.218 | 1.438 | 2.097 | 1.418 | 2.689 | 2.034 | 1.831 |
| OiQ-32k-WordPiece (Darija-specific) | 1.728 | 1.814 | 2.012 | 1.936 | 2.215 | 2.399 | 1.562 | 1.323 | 1.969 |
| DarijaBERT-80k (encoder ref.) | 1.442 | 1.474 | 1.564 | 1.492 | 2.375 | 2.281 | 2.466 | 1.886 | 1.658 |

Headline 95% CIs, Darija-filtered / Arabizi-authored: Ministral 2.044
[2.011, 2.079] / 2.483 [2.439, 2.526]; Qwen3.5 2.055 [2.021, 2.089] / 2.408
[2.366, 2.450]; Gemma 4 2.133 [2.099, 2.166] / 2.332 [2.290, 2.375];
Qwen3/Qwen2.5 2.409 [2.374, 2.443] / 2.521 [2.479, 2.565]; ALLaM 1.631
[1.600, 1.664] / 2.689 [2.646, 2.732]; OiQ-32k-WP 1.728 [1.697, 1.761] /
1.562 [1.533, 1.591]. Paired vs Qwen2.5-7B on Darija-filtered: Ministral
0.848 [0.842, 0.855], Qwen3.5 0.853 [0.846, 0.860], Gemma 4 0.885
[0.879, 0.892] — i.e. 11–15% fewer Darija tokens than Qwen2.5/3, CIs far
from 1. Unk rate is 0.000% for every byte-level LLM tokenizer on every
slice; OiQ-32k-WP has 1.49% unk on Darija-filtered (1.79% for its BPE
sibling, fertility 1.838), which flatters its fertility. Single-byte token
share on Darija-filtered: 3.7% (Qwen2.5/3) to 4.3% (Ministral/Qwen3.5).

## 5. Audit of the prior 2.307 / 1.274 claim

- **2.307 (Qwen2.5): plausible, sample-dependent.** We measure Qwen2.5-7B
  at 2.334 on raw-label ary_Arab web text, 2.409 on Darija-filtered web
  text, 2.743 on Moroccan Wikipedia. 2.307 sits inside that range; the
  claim's exact test set/word definition are not stated on the card we
  could access, so it is neither reproduced exactly nor refuted. Direction
  and magnitude hold.
- **1.274 (32k Darija-specific): not reproduced out-of-domain.** The actual
  OiQ shared-WordPiece-32k tokenizer measures 1.728 (Darija-filtered web),
  1.814 (raw label), 2.012 (Wiki), 1.562 (authored Arabizi) here — with
  1.49% unk collapsing unknown words into single tokens. 1.274 was
  presumably measured on in-domain held-out text from its training
  distribution. The honest statement is: a 32k Darija tokenizer buys
  ~28% fewer tokens than Qwen2.5 on web Darija (paired ratio 0.717
  [0.706, 0.728]) and ~38% on authored Arabizi (0.619 [0.609, 0.629]),
  not the ~45% the 2.307→1.274 pairing implies. DarijaBERT's 80k
  Arabic-script vocab reaches 1.442 on web Darija but 2.466 on Arabizi —
  script-specific vocabularies do not transfer across scripts; the shared
  (Arabic+Arabizi) OiQ design is the right shape.
- **Qwen3 did not improve Darija tokenization at all** (identical fertility
  to Qwen2.5 everywhere). Qwen3.5's new 248k tokenizer is the first Qwen
  step-change: −14.7% Darija tokens vs Qwen2.5/3.

## 6. Interpretation for H2 (tokenizer surgery) and base choice

1. **Shortlist ranking on Darija cost:** Ministral 3 ≈ Qwen3.5 (2.04–2.06)
   < Gemma 4 (2.13) ≪ Qwen3 (2.41). On Arabizi: Gemma 4 (2.33) < Qwen3.5
   (2.41) < Ministral (2.48) < Qwen3 (2.52). On French: Ministral ≈ Gemma
   (1.51) < Qwen3.5 (1.53) ≪ Qwen3 (1.71) — the Ministral code-switch
   hypothesis survives on fertility, but Gemma 4 matches it on FR and beats
   it on Arabizi/code-switch. Fertility alone does not pick the base
   (strategy.md), but Qwen3-4B/8B/14B now carries a ~15% Darija token tax
   vs Qwen3.5/Ministral at equal text — that is ~15% more CPT/SFT compute
   and context for the same Darija content.
2. **Arabizi is the worst-served register for every LLM tokenizer**
   (2.33–2.69 vs 2.04–2.41 Arabic-script Darija, authored slice; paired
   transliteration 2.79–2.93). H2's "Arabizi worst" premise is confirmed
   in direction; magnitude vs Arabic script is +9% (Gemma) to +65%
   (ALLaM) depending on tokenizer.
3. **Headroom for surgery is real but bounded:** best shortlist (2.044)
   vs Darija-specific 32k (1.728, unk-flattered) vs 80k encoder (1.442,
   Arabic-only). A +8–16k extension or R-BPE reuse targeting Darija+Arabizi
   could plausibly recover 15–25% of tokens; whether that converts to
   downstream quality per compute is exactly H2's experiment — fertility
   alone never promotes (strategy.md).
4. **Label noise is measurable:** raw ary_Arab fertility (1.88–2.33)
   tracks MSA (1.84–2.31) far more than filtered Darija (2.04–2.41),
   independent confirmation that the raw FineWeb-2 ary_Arab slice is
   mostly MSA. Any CPT mixture built on the raw label would mostly train
   MSA.
5. ALLaM shows the Arabic-centric extreme: best Arabic-script numbers of
   any LLM tokenizer (1.631 Darija / 1.438 MSA) paid for with the worst
   Arabizi (2.689) and French (2.097). A Darija model needs the opposite
   trade: Arabic + Arabizi + FR jointly, which no current tokenizer does
   well — that joint slice is the publishable gap.

## 7. Caveats

- Authored Arabizi/code-switch slices are AI-generated, slot-filled from
  30/30 frames, not native-validated; CIs there understate true corpus
  variance (repeated frames). Treat as orthography probes.
- Web slices are domain-matched, not content-parallel; cross-language
  ratios (e.g. Darija/EN ≈ 1.56–1.83) mix content and tokenizer effects.
- Filtered-Darija slice depends on an unvalidated third-party filter;
  residual MSA likely biases Darija fertility *down* (toward MSA values),
  so true vernacular fertility is probably ≥ reported.
- Sentence bootstrap ignores document/topic clustering beyond the
  per-doc cap; CIs are slightly optimistic.
- Fertility ≠ quality: tokenization cost is one axis; embedding quality,
  pretraining mixture and register behaviour decide the base.

## 8. What would make this publishable

1. Accept FLORES+/TerjamaBench gates (Aymane's account) and add the
   n-way-parallel slices (Darija/MSA/FR/EN same content; TerjamaBench
   Arabic+Aribizi pairs) — removes the content confound.
2. Native-validated Arabizi + code-switch sample (≥500 sentences each,
   region-tagged), replacing authored slices; report inter-annotator
   spelling-variant sensitivity.
3. Add gated Jais-2 / Llama-3.1 tokenizers after accepting their terms;
   add R-BPE-style and +8/16k-extension prototype tokenizers trained on
   licence-clean Darija so the table includes the intervention, not only
   incumbents.
4. Morphological segmentation-aware word definition as a third denominator;
   per-region slices; document-cluster bootstrap.
5. Release: pinned revisions (done), samples with licences (done, except
   CC BY-SA share-alike on the Wiki slice), script (done), and a
   downstream-correlation arm (H2 pilot) so the claim is quality-per-token,
   not compression alone.
