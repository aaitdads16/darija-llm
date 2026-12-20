# Roadmap — phases and gates

No phase claims completion without its gate evidence. Timelines are estimates, not promises; quality over speed (owner instruction, 19 Dec 2026).

## Phase 0 — Research & design (done 19 Dec 2026)
Landscape, strategy, eval plan, licence table, scaffold. ChatGPT critique loop on design.
**Gate:** docs reviewed; base-model shortlist + eval design approved by Aymane.

## Phase 1 — Eval harness + baselines (no training) — IN PROGRESS 19 Dec 2026
Done: eval v0 spec + 170 draft seed items (ALL need native review — not evidence yet), annotation protocol, tokenizer fertility audit (docs/fertility-audit.md), data audit v0 (docs/data-audit-v0.md), data program (docs/data-program.md), Kaggle probe notebook ready (notebooks/kaggle_probe.ipynb, ~6–9h for 9 bases).
Update 19 Dec 2026: native panel hired; phase gates and licence decisions D1–D5 accepted by owner (docs/decisions.md). Panel review has not yet frozen the eval, and no baseline table is published yet — the gate below is **not** met.
Remaining: native panel review → freeze eval; run probe on Kaggle; frontier baselines.
**Gate:** baseline table published in repo; eval set frozen with contamination controls.

## Phase 2 — Data v1 — IN PROGRESS 19 Dec 2026
Started 19 Dec 2026 in parallel with Phase 1 completion: licence decisions D1–D5 accepted (PADIC eval/dev-only; Wikipedia labelled share-alike slice from Wikimedia dump; DODa treated as NC pending written clarification, clarification email drafted not sent; fw-darija excluded; projenix selection reproduced ourselves from FineWeb-2 — docs/decisions.md, data/README.md). No training corpus built or frozen yet; filter precision against native labels still unmeasured (hand-labelled sample gates training-data selection).
Licence-clean corpus assembly, native-grounded synthetic generation, MSA-leakage filtering, Arabizi/code-switch construction, provenance tags, dedup.
Lawful collection only per docs/data-program.md §4 — no social scraping; Arabizi hunt + mixed-bucket sentence extraction are the priority native-yield tasks. Tier = 100M-token program (data-program.md §3 Tier B) unless owner directs otherwise.
**Gate:** data card per data-program.md §8.3 (licence ledger, hashes, decontamination report); native spot-check authenticity ≥85% per synthetic stratum (§6.3).

## Phase 3 — LoRA SFT baselines + ablations
Rank sweep, H1/H3/H5 experiments. Kaggle QLoRA.
**Gate:** beats base model on our suite + named public baselines, or honest negative result logged.

## Phase 4 — CPT pilot + tokenizer pilot
H2/H4 experiments, replay mixture, retention checks.
**Gate:** end-to-end gain per compute vs Phase 3, else stop escalating.

## Phase 5 — Scale what worked
Larger run (rented GPU if justified), DPO/preference tuning with native judges, model card, release decision (licence review first).
Tier C (1B+) requires ablation evidence that volume, not quality/register, is the bottleneck (data-program.md §3, §8.2).
**Gate:** full eval report vs frontier baselines; release only with honest limitations.

## Standing rules
- Never train on eval sets. Never use NC data commercially. Never claim "fluent/perfect" — report metrics.
- Kaggle: Aymane approved use via Google login for probes/training (19 Dec 2026); confirm per run batch.
- Teacher terms: no training data/selection from OpenAI/Anthropic/Google outputs (Nov 2026 policies, verify); open Apache teachers only. ChatGPT/Claude critique loop stays provenance-separated from training data.
- Every experiment logged in experiments/ with config, data version, compute, result, decision.
