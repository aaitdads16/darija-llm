# Base-model Darija probe plan — Phase 1, Track D (19 Dec 2026)

Purpose: pick the Phase 3 base by measured Darija behaviour, not English
benchmarks (strategy.md). No training in this track; inference only, 4-bit.
Execution is on Kaggle by the parent agent after Aymane's go-ahead per run
batch (ROADMAP standing rule; Kaggle use approved 19 Dec 2026 for
probes/training). Code: `notebooks/kaggle_probe.ipynb` (+ `.py` mirror),
one model per run, results JSON/CSV to `/kaggle/working/probe_results/<slug>/`.

## 1. Shortlist verification (checked 19 Dec 2026, web)

**Plain answer: every named model exists.** No substitutions needed. All nine
have a true *base* (pre-trained only) checkpoint, all are Apache-2.0, and none
is gated — including Gemma 4, which dropped the Gemma 1–3 terms/gate
(cards carry `license: apache-2.0`, gated=false). Still re-read the exact
checkpoint LICENSE at download time and log the revision hash (notebook does).

| Base checkpoint (exact HF id) | Params (total) | Ctx | Tokenizer / vocab | Licence / gated | BF16 download ≈ | 4-bit probe VRAM ≈* | QLoRA train VRAM ≈* |
|---|---|---|---|---|---|---|---|
| `Qwen/Qwen3.5-4B-Base` | ~4.7B (multimodal) | 262K | Qwen2 BPE, 248,320 | Apache-2.0 / no | ~9.3 GB | 3.5–5 GB | 7–10 GB |
| `Qwen/Qwen3.5-9B-Base` | ~9.7B (multimodal, hybrid GatedDeltaNet) | 262K | Qwen2 BPE, 248,320 | Apache-2.0 / no | ~19.3 GB | 6–8.5 GB | 11–15 GB |
| `Qwen/Qwen3-4B-Base` | ~4.0B | 32K native (YaRN→128K) | Qwen BPE, 151,669 | Apache-2.0 / no | ~8.0 GB | 3–4.5 GB | 6–9 GB |
| `Qwen/Qwen3-8B-Base` | ~8.2B | 32K native (YaRN→128K) | Qwen BPE, 151,669 | Apache-2.0 / no | ~16.4 GB | 5.5–7.5 GB | 10–14 GB |
| `Qwen/Qwen3-14B-Base` | ~14.8B | 32K native (YaRN→128K) | Qwen BPE, 151,669 | Apache-2.0 / no | ~29.6 GB | 9–12 GB | 13–16 GB (tight) |
| `google/gemma-4-E4B` | 4.5B effective / 8B w/ embeddings (PLE) | 128K | SentencePiece, 262K | Apache-2.0 / no | ~16.0 GB | 5.5–8 GB | 9–13 GB |
| `google/gemma-4-12B` | 11.95B (encoder-free multimodal) | 256K | SentencePiece, 262K | Apache-2.0 / no | ~24.0 GB | 8–11 GB | 12–16 GB (tight) |
| `mistralai/Ministral-3-8B-Base-2512` | 8.4B LM + 0.4B vision | 256K | Mistral/Tekken, 131K | Apache-2.0 / no | ~17.6 GB | 5.5–7.5 GB | 10–14 GB |
| `mistralai/Ministral-3-14B-Base-2512` | 13.5B LM + 0.4B vision | 256K | Mistral/Tekken, 131K | Apache-2.0 / no | ~27.8 GB | 8.5–11.5 GB | 13–16 GB (tight) |

\* VRAM figures are **estimates** (NF4 weights ≈0.55 B/param + unquantised
embeddings/lm_head, which are large at 248–262K vocab + KV/activations;
QLoRA adds adapters, optimiser, seq-2048 activations). The notebook logs
measured peak VRAM; replace estimates with measurements after run 1.
Uncertainty flags: exact param counts vary by source (vision towers counted
or not); Qwen3 context is quoted as 32K native / 128K YaRN / 40,960 in
different places — irrelevant at probe seq 2048, verify from `config.json`
in the run log before any long-context claim.

### Kaggle fit (2×T4 16 GB, fp16 only, ~30 GPU-h/week, 12 h sessions, ~20 GB saved disk)
- **Inference probe: every candidate fits one T4 in 4-bit.** The second card
  is headroom only; splitting a 4-bit model across cards slows it down.
- **Download/disk is the real constraint, not VRAM.** BF16 downloads of the
  12–14B models (24–30 GB) exceed the ~20 GB *saved* disk. Notebook sets
  `HF_HOME=/kaggle/temp/hf` (scratch, wiped at session end); only the small
  results persist in `/kaggle/working`. One model per session, smallest
  first. If scratch disk proves too small for a 14B download, fallback is a
  pre-quantised 4-bit repo of the same checkpoint — that changes provenance,
  so log it as a different artefact, don't silently swap.
- T4 = Turing: **fp16 yes, bf16 tensor cores no, FlashAttention-2 no.**
  Notebook pins `dtype=float16`, `attn_implementation="eager"`, NF4 with
  fp16 compute. Any library defaulting to bf16 must be overridden.

## 2. Probe design

### Dependencies (blocking, in order)
1. **Track A eval v0** — `eval/items.jsonl` (generation/register + MCQ-style
   items) and a PPL text file. Notebook consumes both as JSONL with flexible
   field names (see §3); it does not define the schema.
2. **Track C samples** — human-written held-out Darija texts for PPL slices,
   disjoint from any future training/generation sources (eval-plan.md
   contamination rule). Synthetic text in the PPL set invalidates the probe.
3. Without 1–2 the notebook still runs (public MCQ + built-in *smoke*
   generation prompts), but smoke output is **not eval evidence** and must
   not be reported as such. PPL stage skips cleanly with a logged warning.

### 2.1 Perplexity / bits-per-byte per slice
Slices: Darija Arabic-script, Arabizi, FR–Darija code-switch, MSA control,
FR control (+ region/register sub-slices if Track A/C provide them).
- Primary cross-model metric is **bits-per-byte (BPB)** on identical raw
  text: perplexity is not comparable across tokenizers (131K vs 262K vocab
  alone moves it). PPL is reported per model for within-model slice deltas.
- Also report tokens/byte per slice (fertility signal, complements Track
  fertility table — not a substitute for it).
- Sliding window (seq 2048, stride 1024), each token scored once; cap
  60 texts/slice; per-text CSV kept for failure inspection.
- Caveat: 4-bit quantisation perturbs NLL slightly and not identically
  across architectures. Acceptable for ranking; if top-2 are within noise,
  re-run those two in fp16 (4–9B fits; 14B does not fit one T4 fp16).

### 2.2 Generation / register fidelity
- Prompts from Track A items (`task` ∈ generation/register/completion),
  stratified Arabizi / Arabic-script Darija / code-switch / MSA / FR;
  cap 24 prompts, raw completion (base models — no chat template, so the
  comparison is of the base distribution we will actually fine-tune).
- Two arms per prompt: greedy, and sampled (T=0.8, top-p=0.95), seed 42
  fixed and re-seeded per prompt; max 96 new tokens.
- Automatic scoring: script-match rate (prompt script vs completion script)
  as a cheap MSA/script-fallback proxy. Real scoring is native-speaker
  authenticity/fluency rubric on the saved completions (eval-plan.md),
  blind to model id where feasible. Automatic script-match never substitutes
  for the human read.
- Known base-model artefact: continuations may drift into dialogue turns,
  lists, or repeat the prompt. That is data, not a bug — log it in the
  failure taxonomy (§5), don't prompt-engineer it away per model.

### 2.3 Public benchmark subset
- **DialectalArabicMMLU Moroccan** (`MBZUAI/Dialectal-Arabic-MMLU`,
  card licence **CC-BY-4.0**, human-translated, fields
  dialect/qid/question/choices/answer/domain): 500 MAG items + 200 MSA +
  200 ENG controls, seeded shuffle, letter-logprob scoring, raw completion.
  Licence-clean for eval use with attribution. Note: one downstream user
  publicly asked the owners to clarify redistribution terms (unresolved in
  sources checked) — we only *evaluate* and report aggregate accuracy, we
  do not redistribute rows; keep it that way until clarified.
- **DarijaMMLU: NC flag — do not use as a clean benchmark.** Card says MIT,
  but ~14,575/22,027 rows are translations of ArabicMMLU (CC-BY-NC-4.0);
  only the MMLU-derived subset (`source=mmlu`, 7,452 rows) is MIT-clean.
  If used at all in Phase 1, filter to that subset, label it
  "DarijaMMLU-MIT-subset", and never train on it. Not in the notebook.
- Reference points (strategy.md): DialectalArabicMMLU Moroccan Jais-2-8B
  53.0%, 19-model mean 45.0%. Our base scores are a floor to beat after SFT,
  not a claim.

### 2.4 Scoring summary per model
BPB per slice (+ Darija-vs-control gaps) · script-match rate (greedy/sampled)
· human authenticity rank · MCQ MAG/MSA/ENG accuracy · tokens/byte ·
peak VRAM, tok/s (ppl + generation), download+load time. All in
`summary.json` per model; aggregate table built in repo after runs.

## 3. Input contract (what Track A/C must hand over)
Attach as a Kaggle Dataset; set paths in the notebook CONFIG cell.
- `items.jsonl`: one JSON object/line. Used fields (aliases accepted):
  `id`, `task`/`type`, `slice`/`script`/`register`, `prompt`/`input`/`text`.
  Generation items: `task` ∈ {generation, register, register_fidelity,
  completion}. PPL items may also live here with `task` ∈ {ppl, perplexity}
  and a `text` field.
- `ppl_text.jsonl`: `{"id", "slice", "text"}` per line, human-written,
  held-out, slice ∈ {darija_arabic, arabizi, code_switch_fr, msa, fr, …}
  (free strings; keep them identical across models — same file every run).
- Freeze both files (hash in experiment log) before run 1; changing them
  mid-shortlist invalidates comparisons.

## 4. Decision rule for base pick
Hard gates first: licence clean at exact checkpoint · loads + QLoRA-trains
on one T4 (probe VRAM + headroom) · no architecture blocker in the pinned
stack. Then weighted score (normalise each component across candidates):
- 40% Darija BPB (Arabic + Arabizi + code-switch slices; controls excluded)
- 25% register fidelity (human authenticity rank primary, script-match secondary)
- 20% DialectalArabicMMLU MAG accuracy (MSA/ENG as retention sanity, not score)
- 10% retention controls (MSA/FR BPB not catastrophically worse than best)
- 5% fertility/trainability (tokens/byte, measured tok/s, VRAM headroom)
Tie-break: smaller model (cheaper Phase 3–4 iterations on the same quota).
If the winner is a 12–14B with tight QLoRA headroom, the decision must state
the seq/rank budget it implies — a base we cannot afford to iterate on loses
to a slightly worse 8–9B. Decision + numbers logged as a new experiment entry;
this plan does not pre-pick (Ministral French-strength and Qwen3.5 recency
are hypotheses the probe exists to test).

## 5. Failure taxonomy (tag every bad output)
1. **MSA fallback** — answers Darija prompt in formal MSA.
2. **Script switch** — Arabizi prompt → Arabic script (or reverse).
3. **Dialect flattening** — Egyptian/Levantine/MSA lexicon in Darija clothing.
4. **FR/EN takeover** — code-switch prompt collapses to pure French/English.
5. **Register break** — formal/news register for casual chat prompt.
6. **Degeneration** — repetition loop, prompt echo, list/dialogue drift.
7. **Refusal/assistant voice** — base model performing a chatbot persona.
8. **Gibberish/transliteration noise** — broken Arabizi orthography, byte soup.
9. **Cultural miss** — fluent but wrong Moroccan referent/norm (human-tagged).
10. **Infra failure** — OOM, architecture/load error, quantisation artefact;
    recorded as a result, not silently dropped from the table.

## 6. Runtime / quota estimate (assumptions labelled)
Assumptions (estimates, to be replaced by run-1 measurements): install
~3–6 min/session; download 8–30 GB at Kaggle bandwidth ~5–15 min (small) to
15–40 min (14B); PPL ≈100K scored tokens/model; generation 24 prompts ×
2 arms × 96 tokens ≈4.6K decode tokens, batch 1; MCQ 900 items, batched
prefill. T4 4-bit prefill/decode throughput is architecture-dependent
(hybrid/multimodal wrappers slower); ranges below carry ~1.5× contingency.

| Model class | Per-model session time (est.) |
|---|---|
| 4B (Qwen3.5-4B, Qwen3-4B, Gemma E4B) | 0.4–0.7 h |
| 8–9B (Qwen3.5-9B, Qwen3-8B, Ministral-8B) | 0.6–1.0 h |
| 12–14B (Qwen3-14B, Gemma-12B, Ministral-14B) | 0.9–1.5 h |
| **All 9 models** | **≈6–9 h expected, ≤13 h with contingency** |

That is **well inside one week's ~30 GPU-h**, leaving quota for a fp16
re-run of the top-2 and Phase 3's first LoRA baseline. Recommended order:
smallest first (validates pipeline + measures real tok/s cheaply), then
8–9B, then 12–14B; stop early only if a hard gate fails. Note Kaggle quota
counts session wall-time with GPU attached — don't leave sessions idle;
the notebook is Run-All and resume-safe if a session dies.

## 7. Stack pins (notebook install cell)
`unsloth==2026.12.3, trl==0.23.1, transformers==5.5.4, peft==0.18.1,
bitsandbytes==0.50.2` (+ accelerate/datasets/huggingface_hub floors) — a
coherent set observed together in Dec 2026; unsloth/TRL/PEFT are pinned for
Phase 3 continuity and version-logged, the probe itself uses
transformers+bitsandbytes (multimodal/hybrid candidates). Ministral 3 needs
transformers v5 — satisfied. Flag: unsloth releases near-daily; if a pin
fails to install on Kaggle's image, bump only with a logged reason and
re-run model 1 to keep comparability. Torch is Kaggle-image-provided
(not pinned; logged in summary).

## Sources (checked 19 Dec 2026)
HF model cards/collections for Qwen3.5, Qwen3, Gemma 4, Ministral 3
(ids, licences, context, vocab); Gemma 4 licence/gating analyses
(Apache-2.0, ungated, old Gemma terms do not reach Gemma 4);
MBZUAI/Dialectal-Arabic-MMLU card + paper (CC-BY-4.0, schema);
DarijaMMLU provenance analysis (MIT card vs ArabicMMLU CC-BY-NC rows);
Kaggle limits reporting Nov–Dec 2026 (T4×2, ~30 h/week, 12 h, 20 GB);
Unsloth Dec 2026 release/version reporting. Secondary sources used where
cards were silent — every load-bearing fact (id, licence, gated) is
re-verified by the notebook run itself (revision hash + LICENSE read).
