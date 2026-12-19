# Roadmap — phases and gates

No phase claims completion without its gate evidence. Timelines are estimates, not promises; quality over speed (owner instruction, 19 Dec 2026).

## Phase 0 — Research & design (current)
Landscape, strategy, eval plan, licence table, scaffold. ChatGPT critique loop on design.
**Gate:** docs reviewed; base-model shortlist + eval design approved by Aymane.

## Phase 1 — Eval harness + baselines (no training)
Build frozen stratified eval set (native-reviewed), fertility table, probe shortlist bases + frontier baselines on Darija tasks.
**Gate:** baseline table published in repo; eval set frozen with contamination controls.

## Phase 2 — Data v1
Licence-clean corpus assembly, native-grounded synthetic generation, MSA-leakage filtering, Arabizi/code-switch construction, provenance tags, dedup.
**Gate:** data card with sizes/licences/provenance; native spot-check authenticity pass.

## Phase 3 — LoRA SFT baselines + ablations
Rank sweep, H1/H3/H5 experiments. Kaggle QLoRA.
**Gate:** beats base model on our suite + named public baselines, or honest negative result logged.

## Phase 4 — CPT pilot + tokenizer pilot
H2/H4 experiments, replay mixture, retention checks.
**Gate:** end-to-end gain per compute vs Phase 3, else stop escalating.

## Phase 5 — Scale what worked
Larger run (rented GPU if justified), DPO/preference tuning with native judges, model card, release decision (licence review first).
**Gate:** full eval report vs frontier baselines; release only with honest limitations.

## Standing rules
- Never train on eval sets. Never use NC data commercially. Never claim "fluent/perfect" — report metrics.
- Kaggle account use only with Aymane's explicit go-ahead per run batch.
- Every experiment logged in experiments/ with config, data version, compute, result, decision.
