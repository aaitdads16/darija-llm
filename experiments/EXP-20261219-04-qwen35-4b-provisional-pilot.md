# EXP-20261219-04 — PROVISIONAL pilot probe: Qwen3.5-4B-Base only (smoke run 20 Dec 2026)
- Date / author: 2026-12-19 / Claude, for Aymane. **PROVISIONAL**: pipeline validation, not eval evidence. Smoke-mode run on Kaggle by Aymane, 20 Dec 2026 (results below).
- Hypothesis: none about Darija quality. Purpose is operational: (1) the probe notebook runs end-to-end on Kaggle T4 for the first shortlist model; (2) replace the probe-plan §6 estimates with measured load time, peak VRAM, PPL tok/s and generation tok/s; (3) surface any infra failure (auto-class load, multimodal wrapper logits, MCQ dataset load) before the 9-model run in EXP-20261219-01.
- Base model + exact checkpoint + licence: `Qwen/Qwen3.5-4B-Base` (smallest shortlist model, Apache-2.0, ungated per fertility audit 19 Dec 2026). Revision hash logged by the notebook at run time.
- Data version + provenance summary: `darija-provisional-v0`, built by `src/build_provisional_inputs.py` (seed 42) into `data/provisional-v0/`. Hashes in `data/provisional-v0/MANIFEST.json` (items.jsonl `916730e0…`, ppl_text.jsonl `ad88fef8…`).
  - 24 generation prompts sampled from `eval/items/seed_v0.jsonl` (all AI-drafted, DRAFT-NEEDS-NATIVE-REVIEW): 12 Arabizi, 8 mixed, 4 Arabic script.
  - 360 PPL texts (60/slice) reused from the fertility audit sample: Darija Arabic web and FR–Darija code-switch web (human-written but from FineWeb-2 / projenix, likely training sources, so **not held out**), MSA and FR web controls, plus Arabizi and code-switch slices that are **AI-authored** (no human Arabizi text exists in the repo yet). Slice names carry `_NOT_HELDOUT` / `_AI_AUTHORED`.
  - Public MCQ: DialectalArabicMMLU (CC-BY-4.0) MAG 500 / MSA 200 / ENG 200, unchanged from EXP-01.
- Method/config: identical to EXP-20261219-01 (4-bit NF4, fp16 compute, eager attention, seq 2048, stride 1024, seed 42, greedy + sampled T=0.8 top-p 0.95, 96 new tokens, letter-logprob MCQ) with `PROVISIONAL=True`, which stamps every stage JSON and `summary.json` and writes to `probe_results/Qwen__Qwen3.5-4B-Base__PROVISIONAL/`.
- Compute: Kaggle 2×T4 (one card used). Estimate 0.4–0.7 h (probe-plan §6), to be replaced by the measurement.
- Eval: none claimed. MCQ accuracy is computed on a real public set, but this run is a pipeline check and its numbers do not enter the baseline table; the probe re-runs this model on the frozen inputs.
- Result (incl. negative): **Smoke-mode run only, 20 Dec 2026 (Aymane, Kaggle).** It used main's rewritten notebook (`MODE="smoke"`, `ONLY_MODELS=["Qwen/Qwen3.5-4B-Base"]`), which auto-discovered the attached `darija-provisional-v0` dataset. Input hashes match MANIFEST (`ad88fef8…` PPL, `916730e0…` prompts). Smoke caps: 4 PPL texts/slice, 6 prompts × 32 new tokens, 20 MCQ items/dialect. The full pilot caps (60 / 24 × 96 / 500-200-200) were **not** run. Raw output: `experiments/results/EXP-20261219-04/summary_smoke.json` (`decision_grade: false`).
  - **Pipeline: PASS.** Every stage returned `status: ok` (load, PPL, generation, MCQ) in 138 s wall on one Tesla T4. Loaded via `AutoModelForCausalLM` as `qwen3_5_text` (the multimodal checkpoint loads as text-only; no wrapper/logits issue). Load took 57 s. Hub revision is `1001bb4d826a52d1f399e183466143f4da7b741b`, ungated, card licence apache-2.0, LICENSE sha256 `50cbab8a…`. Tokenizer vocab 248,077. Stack: transformers 5.5.4, bitsandbytes 0.50.2, torch 2.11.0+cu130.
  - **Measured: peak VRAM 4.74 GiB** (4-bit NF4, seq ≤2048). That is inside the probe-plan estimate of 3.5–5 GB and leaves about 10 GiB of one T4. Throughput (tok/s) is not in this summary, so the §6 runtime estimates still stand unmeasured.
  - Numbers below are a **pipeline check, not results**. With n=4 texts and n=20 items, none of them supports a claim:
    - BPB per slice: MSA control 0.763, FR control 1.123, Darija Arabic web 1.256, code-switch web 1.301, code-switch AI-authored 2.078, Arabizi AI-authored 3.536.
    - Tokens/byte: 0.151 to 0.394.
    - Script match: greedy 6/6, sampled 5/6.
    - DialectalArabicMMLU accuracy (Wilson 95% CI): MAG 10/20 = 0.50 [0.30–0.70], MSA 13/20 = 0.65 [0.43–0.82], ENG 15/20 = 0.75 [0.53–0.89].
  - Minor: `load.revision_sha` is null (the hub block has the revision), and the LICENSE `first_line` is empty because the file starts with a blank line. Neither blocks anything.
- Failure examples: none at infra level. Generations were not returned in the summary, so they are not tagged; they are in the Kaggle output zip if kept.
- Decision: **iterate: the pipeline is validated for Qwen3.5-4B, so do not repeat this pilot at full caps.** Main's notebook now embeds its own probe-text set (`eval/probe-texts/`, 323 texts incl. Arabizi transliteration slices), which supersedes `darija-provisional-v0`. Next step per `docs/kaggle-runbook.md`: run `MODE="full"` (all 9 bases, ~6–9 GPU-h, with Aymane's go-ahead) for a provisional ranking. That ranking stays non-decision-grade until the native panel freezes the eval set (ROADMAP Phase 1 gate). When re-attaching inputs on Kaggle, detach `darija-provisional-v0` so the full run uses the embedded set rather than auto-discovering this one.

## How to run (after go-ahead)
1. `python3 src/build_provisional_inputs.py` and check the hashes match MANIFEST.json.
2. Upload `data/provisional-v0/` as a **private** Kaggle Dataset named `darija-provisional-v0`.
3. New Kaggle notebook from `notebooks/kaggle_probe.ipynb`, attach the dataset, Accelerator GPU T4 x2, Internet ON, Run All.
4. Download `probe_results/Qwen__Qwen3.5-4B-Base__PROVISIONAL/` and fill in Result above.
