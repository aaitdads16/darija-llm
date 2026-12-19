# Eval v0 — what exists, what is not usable, blockers

19 Dec 2026. Phase 1, Track A. Design source: `docs/eval-plan.md`;
licences: `data/README.md`; landscape: `docs/landscape.md`.

## What exists

| File | Contents |
|---|---|
| `eval/SPEC.md` | Suite design: 11 tasks (register fidelity Arabizi / FR-Darija mirror / MSA-fallback probe, Arabizi comprehension + generation, code-switch, regional slices, MT, sentiment, dialect ID, transliteration), stratification matrix (script × register × region × code-switch type), v1 target sizes (~1,400–1,800) with CI/power rationale, 1–5 rubrics, automatic-vs-human metric rules, public-benchmark handling, contamination controls (§7: disjoint sources, canary, private held-out split, n-gram overlap check spec, frozen versioning/hash), item schema |
| `eval/items/seed_v0.jsonl` | **170 AI-authored draft items**, all `DRAFT-NEEDS-NATIVE-REVIEW`. SHA-256 `c229c9e8dfc9a5f0470412b2a0b338025348a418b6fe7df97d96067238a5500c` |
| `eval/items/README.md` | Seed status warning |
| `eval/validate_items.py` | Schema/enum/duplicate/licence-allowlist/review-status/canary validator; run and passing (170 items, 0 errors); negative-tested on duplicate id/prompt |
| `eval/ANNOTATION.md` | Native-review protocol: panel criteria (Aymane + 2–5 Moroccans, regional coverage), review verdicts + guidelines with examples, authenticity rubric anchors, blind A/B procedure, Cohen/Fleiss κ targets (≥0.70 freeze, <0.60 do not freeze), adjudication, time estimates (~11–12 annotator-hours to double-review the seed; ~100 h for v1), consent/credit |
| `eval/loaders/README.md` + `public_sets.py` | Loader specs for TerjamaBench (MIT, gated — human opt-in required, refuses otherwise), FLORES+ `ary_Arab` and Belebele `ary` (CC BY-SA, eval-only). Nothing downloaded; field mappings explicitly unverified until first run. DialectalArabicMMLU spec-only (licence unverified); DarijaMMLU/HellaSwag and MAC/MTCD/DarijaBanking excluded (NC / no licence found) |

Seed counts by task: regional 24 (4 × North / Casa-Rabat / Fes /
Marrakech-Agadir / East / Hassaniya), register-fidelity Arabizi 20,
Arabizi comprehension 20, FR-Darija mirror 16, code-switch 16,
sentiment 16, MSA-fallback probe 12, Arabizi generation 12,
dialect ID 12, transliteration 10, MT 12 (6 EN→Darija + 6 Darija→EN).
By script: Arabizi 104, mixed 42, Arabic 18, English 6.
By register: casual chat 134, neutral 12, customer support 10,
education 8, formal 6 — casual-heavy; v1 must rebalance.

## What is NOT usable until native review

- **Every seed item.** Prompts, glosses, labels and transliteration
  references are AI drafts. Darija correctness is uncertain; spelling
  conventions are unvalidated; **regional items are especially
  uncertain** (lexical probes that may be wrong-region, wrong-register,
  or non-existent usage — flagged `UNCERTAIN` in `notes`, with
  references that say what a same-region native must confirm).
- **Any score computed on v0.** At 4–20 items per task, 95% CIs are
  ±22pp or worse; v0 numbers are pipeline smoke tests, never findings,
  never comparable across models.
- **MT seed pairs** as a benchmark: headline MT is TerjamaBench/FLORES+
  via loaders, once a human accepts terms and mappings are verified.
- **Loader mappings**: written unverified; first run must inspect raw
  schema before any number is trusted. Belebele additionally needs a
  new task value in SPEC/validator before items can be emitted.
- **MSA-fallback / fidelity automation**: script-purity check is exact,
  but Darija-vs-French (Latin script) and Darija-vs-MSA classification
  do not exist yet and must be validated against human labels before
  use as metrics.

## Blockers / next steps, in order

1. **Native panel** (Aymane's recruitment; criteria in
   `eval/ANNOTATION.md` §1). Without 2–5 reviewers across regions,
   nothing freezes. Hassaniya coverage is the likeliest gap.
2. **Pilot annotation** on the 170 seed items: calibration session,
   measured time/item, first κ. Fix guidelines where κ < 0.60.
3. **TerjamaBench gate**: human accepts HF terms; verify loader mapping;
   same for FLORES+/Belebele configs. Verify DialectalArabicMMLU
   licence and record it in `data/README.md` before any loader.
4. **v1 authoring to SPEC §4 sizes** (~1,400–1,800 items), rebalanced
   registers, then double-review + adjudication + freeze with hash;
   split public-dev (≤30%) vs private held-out, rotate canary if the
   public part is published.
5. **Contamination tooling before first training run**: implement the
   n-gram overlap check (`SPEC.md` §7.4) against every training corpus
   version; attach dated report to the experiment log.
6. **Out-of-scope-here eval pieces** from `docs/eval-plan.md` still
   missing: held-out perplexity slices, tokenizer fertility table,
   retention (FR/MSA/EN, math/code, safety) checks.
