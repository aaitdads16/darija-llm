# Kaggle probe runbook — parent agent executes in browser (19 Dec 2026)

Scope: run `notebooks/kaggle_probe.ipynb` on Kaggle (approved by Aymane via
Google login, 19 Dec 2026). Smoke first (~15 min), check outputs, then full
9-base run (~6–9 GPU-h of the ~30 GPU-h/week quota). Design + decision rule:
`docs/probe-plan.md`; inputs + honest validity limits: `eval/probe-texts/README.md`.
**Do not put any credential/token in the notebook** — all 9 bases and the MCQ
dataset are ungated; no HF token is needed. If Kaggle asks for phone
verification (internet/GPU gate) or a 2FA step only Aymane can do, stop and
ask him; do not work around it.

## 0. Pre-flight (local, before opening Kaggle)

1. File to upload: `~/workspace/darija-llm/notebooks/kaggle_probe.ipynb`
   (~246 KB; probe texts embedded + hash-verified inside, no dataset upload).
2. Confirm first CONFIG cell says `MODE = "smoke"` and `ONLY_MODELS = []`.
   (If the .py mirror was edited, regenerate first:
   `python3 notebooks/build_notebook.py` — keeps .py/.ipynb in sync.)
3. Check remaining weekly GPU quota on Kaggle (profile → Settings / quota
   indicator). Need ≥ ~1 h free for smoke, ≥ ~10 h before starting full.
   Quota counts wall-time with GPU attached — idle sessions burn it.

## 1. Login + notebook setup (exact steps)

1. Go to `https://www.kaggle.com` → **Sign In** → **Continue with Google** →
   pick Aymane's approved Google account. Complete any Google prompt as
   Aymane directs; never type his password anywhere else.
2. **Create** (top-left) → **New Notebook**. Wait for the editor to load.
3. **File → Import Notebook** → upload `kaggle_probe.ipynb` → confirm it
   replaces the blank notebook. (UI labels may vary slightly; the import/
   upload entry is under File.) Verify the first cell is the markdown header
   "Darija base-model probe — Kaggle" and CONFIG shows `MODE = "smoke"`.
4. Right-hand **Settings** panel: **Accelerator → GPU T4 x2**;
   **Internet → On**. If internet/GPU requires phone verification, stop and
   ask Aymane (his step). Do not select P100/TPU — the probe is pinned to
   T4/fp16 assumptions.
5. Rename the notebook something findable, e.g. `darija-probe-20261219`.

## 2. Smoke run (~15 min target) + output checks

1. **Run All** (▶▶ / Run → Run All). Do not edit cells mid-run.
2. Expected sequence in output: pip installs (optional unsloth/trl/peft may
   warn-fail — non-fatal, logged; core pins must succeed) → GPU lines
   (2× Tesla T4, cc 7.5) → embedded inputs hash OK (323 PPL rows, 24 prompts)
   → tokenizer probe for all 9 bases → download + 4-bit load of
   `Qwen/Qwen3-4B-Base` (~8 GB) → sanity logits → 7 PPL slices (4 texts each)
   → 6 generation prompts × greedy/sampled → MCQ 20/dialect → aggregate+zip.
3. **Pass criteria — all must hold before full:**
   - Final line `=== SMOKE OK: 1/1 models ok ===` and `SMOKE_OK checks:`
     listing 7 PPL slices, `mcq_status: "ok"`, script-match aggregates.
   - Tokenizer probe: note any of the 9 with `"ok": false` (full run will
     record that model as infra failure; report it, don't pre-delete it).
   - MCQ dialect values printed include a Moroccan/MAG mapping and MAG
     accuracy is a number (not `no_rows_for_dialect`).
   - `probe_results_smoke.zip` exists in the Output/file panel; download it
     now as proof the download path works, keep it with the full results.
   - Peak VRAM for the 4B and wall time are printed — sanity vs plan
     (4-bit 4B ≈ 3–4.5 GB estimated; smoke wall ≲ 25 min incl. install).
4. If smoke fails: see §5. Fix the cause, re-run Run All (resume-safe:
   finished stages/models are skipped; a changed CONFIG/input hash forces
   recompute of affected stages only). **Never start full on a failed smoke.**

## 3. Full run (9 bases, ~6–9 GPU-h expected, ≤13 h with contingency)

1. Edit exactly one thing: CONFIG `MODE = "full"`. Leave `ONLY_MODELS = []`,
   pins, caps, and inputs untouched (changing inputs mid-shortlist voids
   comparison; the notebook hash-checks embedded inputs anyway).
2. Confirm Settings still: **GPU T4 x2, Internet On**. Confirm quota ≥ ~10 h.
3. **Run All.** Models run smallest-download first, one at a time; HF cache
   is deleted after each model (disk), aggregate JSON/CSV + zip are refreshed
   after **every** model. A load failure records `infra_failure` for that
   model and the loop continues — that is a result, not a reason to stop.
4. Indicative per-model wall time (probe-plan §6 estimates, replace with
   smoke-measured throughput): 4B class 0.4–0.7 h, 8–9B 0.6–1.0 h,
   12–14B 0.9–1.5 h. Total 6–9 h fits one 12 h session; if it will not,
   let it finish the current model, download the zip, and resume later (§5).
5. While running: check in periodically; do not leave the session idle
   after completion (quota). Do **not** use "Save & Run All" (commit) —
   it re-runs everything and double-burns quota. Interactive Run All +
   zip download is the path. Use **Save Version → Quick Save** only to
   preserve outputs if you must leave before downloading.
6. **Pass criteria:** final line `=== FULL OK: n/9 models ok ===` (n may be
   <9 only with recorded infra failures), `aggregate_table.csv` has one row
   per attempted model, every ok model has 7 PPL slices + generation
   aggregate + MCQ by-dialect. Download **`probe_results_full.zip`** from
   Output before ending the session. Then stop the session / release GPU.

## 4. Bring results back

1. Save the zip(s) under `~/workspace/darija-llm/experiments/` (do not commit
   model weights — there are none in the zip, only JSON/CSV).
2. Verify locally: unzip, check `aggregate_summary.json` (`decision_grade:
   false` — provisional until eval freeze), per-model `summary.json`
   (revision SHA, card licence + licence-file hash, peak VRAM, versions,
   input hashes), `generations.csv` for human register reading.
3. Report to Aymane: table of BPB/slice, script-match, MCQ MAG/MSA/ENG,
   peak VRAM, wall time per model + any infra failures, with the explicit
   caveat that generation prompts are draft and Arabizi slices provisional
   (`eval/probe-texts/README.md`) — a provisional ranking, not the base pick.
   The pick itself follows the pre-registered rule (probe-plan §4) once
   human authenticity scoring + eval freeze land; log it as a new experiment
   entry, updating EXP-20261219-01's result/decision fields.

## 5. Failure recovery

| Symptom | Action |
|---|---|
| `No GPU` assert | Settings → Accelerator → GPU T4 x2, then Run All again. |
| Internet off / download stalls | Settings → Internet On (phone verification = Aymane's step). Re-run; downloads resume from cache in-session. |
| Core pip pin fails | Stop. Copy the pip tail + Kaggle image/Python version into the report. Do not silently bump pins (probe-plan §7: bump only with logged reason, then re-run model 1). Optional-pin failure alone: continue. |
| Embedded hash mismatch | Notebook file is corrupted/stale. Re-upload a fresh `kaggle_probe.ipynb` (regenerate via `notebooks/build_notebook.py`). Never edit the hash constants to match. |
| One model OOM / load error | Let the loop continue (recorded as infra failure). Only if the *smoke* model fails: check GPU type is T4, `LOAD_IN_4BIT=True`, then report traceback before changing anything. |
| Disk full on 12–14B download | Cache deletion after each model should prevent it; if hit, restart session, set `ONLY_MODELS` to the remaining models, Run All (finished summaries in a preserved output dir are skipped; otherwise they re-run — check zip first). |
| MCQ `skipped_load_failed` / `no_rows_for_dialect` | Note the printed fields/dialect values verbatim in the report; PPL+generation results still stand. Do not substitute DarijaMMLU (NC flag). |
| Session dies / 12 h limit / quota out | Download latest `probe_results_<mode>.zip` if reachable. Resume: reopen notebook, GPU T4 x2 + Internet On, same `MODE`, Run All — checkpointed stages/models skip **if** `/kaggle/working` was preserved (Quick Save); if not preserved, finished models re-run, so budget quota accordingly and say so in the report. |
| Generation looks like MSA/dialogue drift | Expected base-model behaviour; it is data for the failure taxonomy (probe-plan §5). Do not prompt-engineer per model. |

## 6. Quota budget (so Aymane can approve the batch)

Smoke ~0.25 h + full 6–9 h ≈ **6.5–9.5 GPU-h**, inside one week's ~30 h,
leaving room for an fp16 top-2 tie-break re-run (`LOAD_IN_4BIT=False`,
`ONLY_MODELS=[top1, top2]`, 4–9B only) if BPB ranking is within noise.
Per ROADMAP standing rule, each run batch still needs Aymane's go-ahead.
