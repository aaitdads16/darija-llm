# EXP-20261219-02 — PROVISIONAL pilot probe: Qwen3.5-4B-Base only (plan; not run)
- Date / author: 2026-12-19 / Claude, for Aymane. **PROVISIONAL**: pipeline validation, not eval evidence. Kaggle run needs Aymane's go-ahead for this batch (ROADMAP standing rule); not run yet.
- Hypothesis: none about Darija quality. Purpose is operational: (1) the probe notebook runs end-to-end on Kaggle T4 for the first shortlist model; (2) replace the probe-plan §6 estimates with measured load time, peak VRAM, PPL tok/s and generation tok/s; (3) surface any infra failure (auto-class load, multimodal wrapper logits, MCQ dataset load) before the 9-model run in EXP-20261219-01.
- Base model + exact checkpoint + licence: `Qwen/Qwen3.5-4B-Base` (smallest shortlist model, Apache-2.0, ungated per fertility audit 19 Dec 2026). Revision hash logged by the notebook at run time.
- Data version + provenance summary: `darija-provisional-v0`, built by `src/build_provisional_inputs.py` (seed 42) into `data/provisional-v0/`. Hashes in `data/provisional-v0/MANIFEST.json` (items.jsonl `916730e0…`, ppl_text.jsonl `ad88fef8…`).
  - 24 generation prompts sampled from `eval/items/seed_v0.jsonl` (all AI-drafted, DRAFT-NEEDS-NATIVE-REVIEW): 12 Arabizi, 8 mixed, 4 Arabic script.
  - 360 PPL texts (60/slice) reused from the fertility audit sample: Darija Arabic web and FR–Darija code-switch web (human-written but from FineWeb-2 / projenix, likely training sources, so **not held out**), MSA and FR web controls, plus Arabizi and code-switch slices that are **AI-authored** (no human Arabizi text exists in the repo yet). Slice names carry `_NOT_HELDOUT` / `_AI_AUTHORED`.
  - Public MCQ: DialectalArabicMMLU (CC-BY-4.0) MAG 500 / MSA 200 / ENG 200, unchanged from EXP-01.
- Method/config: identical to EXP-20261219-01 (4-bit NF4, fp16 compute, eager attention, seq 2048, stride 1024, seed 42, greedy + sampled T=0.8 top-p 0.95, 96 new tokens, letter-logprob MCQ) with `PROVISIONAL=True`, which stamps every stage JSON and `summary.json` and writes to `probe_results/Qwen__Qwen3.5-4B-Base__PROVISIONAL/`.
- Compute: Kaggle 2×T4 (one card used). Estimate 0.4–0.7 h (probe-plan §6), to be replaced by the measurement.
- Eval: none claimed. MCQ accuracy is computed on a real public set, but this run is a pipeline check and its numbers do not enter the baseline table; the probe re-runs this model on the frozen inputs.
- Result (incl. negative): NOT RUN.
- Failure examples: n/a.
- Decision rule: pipeline passes if all four stages finish with status ok and `summary.json` is written. If so, update probe-plan §6 with measured throughput/VRAM and wait for frozen Track A/C inputs before EXP-01. Any infra failure is logged here as the result and fixed before EXP-01.

## How to run (after go-ahead)
1. `python3 src/build_provisional_inputs.py` and check the hashes match MANIFEST.json.
2. Upload `data/provisional-v0/` as a **private** Kaggle Dataset named `darija-provisional-v0`.
3. New Kaggle notebook from `notebooks/kaggle_probe.ipynb`, attach the dataset, Accelerator GPU T4 x2, Internet ON, Run All.
4. Download `probe_results/Qwen__Qwen3.5-4B-Base__PROVISIONAL/` and fill in Result above.
