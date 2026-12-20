# Darija LLM — Moroccan Darija language model research

Long-horizon research project to build the best open LLM for **Moroccan Darija** — Arabic script, Arabizi (Latin script), and French–Darija code-switching — measured honestly against frontier and open baselines.

**Status (19 Dec 2026): Phase 1 (eval harness + baselines) in progress and Phase 2 (data v1) started. Native panel hired; phase gates and licence decisions D1–D5 accepted by the owner (`docs/decisions.md`). No model trained yet. No performance claims. Eval seed items are drafts pending native-speaker review — the eval is not frozen and no baseline table is published yet.**

## Why
- Darija is used daily by 91.9% of Morocco's population (2024 census, as reported), yet no Darija foundation model trained from scratch at LLM scale exists; every credible Darija LLM is an adaptation of Gemma/Qwen (see `docs/landscape.md`).
- Even Arabic-first models lose ~6 points from MSA to Moroccan on DialectalArabicMMLU; Moroccan was the lowest of five dialects (45.0% mean). Frontier models answer Darija prompts in MSA instead of Darija — register fidelity is the open problem.
- Arabizi and code-switching — how Moroccans actually write — are essentially absent from existing instruction data.

## Principles
1. No invented numbers. Every claim sourced or labelled hypothesis.
2. Evaluation before training: frozen, stratified, human-written held-out eval that synthetic data never touches.
3. Licence-clean by default: permissive base model + data with verified licences; non-commercial sources flagged, never silently used. Owner decision 19 Dec 2026: DODa (CC BY-NC) is used, so model releases are non-commercial unless retrained without it.
4. Register fidelity is a first-class metric (answer in the script/register the user used).
5. Escalate only on evidence: LoRA SFT → high-rank/full SFT → CPT → tokenizer surgery, each gated by ablation.

## Layout
- `docs/landscape.md` — datasets, models, benchmarks (sourced, dated 19 Dec 2026)
- `docs/strategy.md` — path, base-model shortlist, data recipe, compute plan
- `docs/eval-plan.md` — evaluation suite design
- `docs/novel-angles.md` — testable hypotheses / potential discoveries
- `docs/data-program.md` — frontier-style data program mapped to Darija reality + lawful collection design
- `docs/data-audit-v0.md` — measured MSA leakage / clean-token budget
- `docs/decisions.md` — dated owner decisions (licence D1–D5, 19 Dec 2026)
- `docs/fertility-audit.md` — tokenizer fertility table with CIs
- `docs/eval-v0.md`, `eval/` — eval suite spec, draft seed items, annotation protocol
- `docs/probe-plan.md`, `notebooks/kaggle_probe.ipynb` — base-model probe, ready to run
- `data/README.md` — dataset licence table
- `ROADMAP.md` — phases and gates
- `experiments/` — experiment log template
- `src/`, `eval/` — code skeletons (Phase 1+)

## Licence
Code and docs: MIT (see LICENSE). Datasets and base models keep their own licences — see `data/README.md`.
