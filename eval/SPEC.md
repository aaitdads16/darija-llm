# Eval suite specification — v0 (seed) → v1 (frozen)

Status: **v0 seed, 19 Dec 2026. Nothing in `eval/items/` is gold.** Every authored
item is `DRAFT-NEEDS-NATIVE-REVIEW`; Darija correctness (especially regional
lexis) is uncertain until native speakers review it per `eval/ANNOTATION.md`.
No model result may be reported against v0 items as if they were validated.

Grounding: `docs/eval-plan.md`, `docs/landscape.md`, `data/README.md`
(all checked 19 Dec 2026). Claims about external benchmarks below restate
those files; re-verify licences before any use — licences change.

Canary: `DARIJA-EVAL-CANARY-7f3a9c2e-4b1d-4e8a-9c5f-2d6a1b8e0f47`
(present in every authored item's `canary` field; see §7).

---

## 1. What this suite measures, and why

Existing public benchmarks measure knowledge/MT mostly in Arabic script and
mostly translated (landscape.md). The documented frontier failure is
**register fidelity**: models understand dialect better than they produce it
and answer Darija prompts in MSA (AL-QASIDA, ACL 2025, per landscape.md).
Arabizi and French–Darija code-switching — how Moroccans actually write —
are essentially absent from instruction/eval data. This suite therefore
weights production-in-register as heavily as comprehension, and treats
public benchmarks as comparability controls, not as the headline.

Design principles:

1. **Frozen before training; never trained on.** Eval sources disjoint from
   training/generation sources (§7).
2. **Stratified, not pooled.** Every headline number is also reported per
   script × register × region slice; a pooled average that hides an
   Arabizi or Hassaniya collapse is a reporting bug.
3. **Automatic metrics screen, humans decide.** Automatic scores are for
   cheap iteration and regression detection; release claims require native
   judgement (§5).
4. **Uncertainty is printed.** Every proportion ships with a 95% CI;
   slices too small for a claim are labelled descriptive-only (§4).

## 2. Tasks

| # | Task (`task` value) | Prompt → expected behaviour | Primary metric(s) | Auto / human |
|---|---|---|---|---|
| T1 | `register_fidelity_arabizi` | Arabizi (Latin-script Darija) prompt → reply stays in Arabizi Darija: no switch to Arabic script, MSA, or French except natural loanwords | Arabizi-retention rate; script purity; MSA-fallback rate (below) | Auto (script/LID heuristics) + human spot-check |
| T2 | `register_fidelity_fr_darija` | French–Darija code-switched prompt → reply mirrors roughly the same mix and switch points, neither pure French nor pure Darija | Mirror score (human 1–5); FR-token share delta vs prompt | Human primary; auto token-share as screen |
| T3 | `msa_fallback_probe` | Arabic-script Darija prompt → reply in Darija, not MSA. Directly measures the AL-QASIDA failure mode | **MSA-fallback rate** = share of replies judged/classified MSA rather than Darija | Auto classifier screen + human adjudication of borderline |
| T4 | `arabizi_comprehension` | Arabizi passage/question → correct answer (answer language fixed per item, usually English gloss so comprehension is not confounded with production) | Accuracy vs reference gloss (human-graded or exact/keyword) | Human / semi-auto |
| T5 | `arabizi_generation` | Instruction (Arabizi or English) → generate Arabizi text of a specified type (message, apology, directions…) | Authenticity/fluency rubric 1–5 (§5); blind A/B win rate | Human |
| T6 | `code_switch` | Comprehension + production items with FR insertion, full-clause switch, or Amazigh loanwords (`notes` field tags the type) | Accuracy (comprehension half); mirror/authenticity rubric (production half) | Mixed |
| T7 | `regional` | Region-tagged prompt (lexis, greeting, local reference) → understand and/or respond appropriately for that region | Per-region accuracy / rubric; **descriptive only until n≥100/region** | Human (reviewer from that region where possible) |
| T8 | `mt_en_darija`, `mt_darija_en` | Authored seed pairs only in v0. Headline MT = TerjamaBench + FLORES+ via loaders (§6), eval-only | chrF (primary auto), BLEU (comparability), human adequacy/fluency on sample | Auto + human sample |
| T9 | `sentiment` | Darija (Arabizi/Arabic/mixed) text → positive / negative / neutral label | Accuracy, macro-F1, per-class F1 | Auto vs reference label (once labels are native-validated) |
| T10 | `dialect_id` | Short text → identify Moroccan Darija vs MSA vs other dialect (Egyptian/Levantine/Gulf contrasts in seed) | Accuracy, confusion matrix (esp. Darija↔MSA) | Auto vs reference label (once validated) |
| T11 | `transliteration` | Arabizi ⇄ Arabic script conversion of the same Darija text | Word accuracy + CER. Landscape notes published SOTA ~93% word acc Arabizi→Arabic — *verify before citing* | Auto |

Out of scope for v0, required before any release claim (from eval-plan.md):
perplexity on held-out human Darija per slice; tokenizer fertility table;
retention checks (FR/MSA/EN, math/code, safety). These need corpora/models,
not seed items, and are tracked as blockers in `docs/eval-v0.md`.

### Operational definitions

- **Arabizi-retention**: reply contains no Arabic-script characters
  (excluding quoted material the prompt asked for) and is judged Darija,
  not French/English. The script check is exact; the language check needs
  a classifier or human — a Latin-script French reply must not pass.
- **MSA-fallback**: reply is predominantly MSA in lexicon/grammar
  (e.g. سوف، الذي، لماذا، هل تريد) where Darija equivalents exist
  (غادي، اللي، علاش، واش بغيتي) — examples are illustrative, draft-level.
  Borderline mixed replies are human-adjudicated; report the borderline
  share rather than forcing a binary.
- **Mirror score (T2/T6)**: 5 = same languages, similar proportions and
  natural switch points; 3 = right languages, unnatural proportions or
  switch points; 1 = collapsed to one language / wrong register.
- **Script purity** is reported separately from correctness: a fluent
  Arabic-script answer to an Arabizi prompt is a fidelity failure even if
  its content is perfect. Content quality is scored on its own axis so
  the two failures are never averaged away.

## 3. Stratification matrix

Every item carries all axes; slices are cross-tabs, not separate sets.

| Axis | Values |
|---|---|
| Script (`script`) | `arabizi`, `arabic`, `mixed` (Arabizi+FR / Arabic+FR), `fr`, `en` (prompt-side for MT/generation instructions) |
| Register (`register`) | `casual_chat`, `formal`, `customer_support`, `education`, `neutral` |
| Region (`region`) | `north` (Tangier/Tetouan/Shamali), `casa_rabat`, `fes`, `marrakech_agadir` (incl. Souss), `east` (Oujda/Oriental), `hassaniya` (southern), `general` (pan-Moroccan / unspecified), `non_moroccan` (dialect-ID contrasts only) |
| Code-switch type (in `notes`) | none, FR insertion, full-clause switch, Amazigh loanword |
| Task | T1–T11 above |

Regional labels follow the five-variety framing in landscape.md (Sadiqi:
Shamali, Fassi, Rabat/Casablanca, Marrakshi/Agadiri, Hassaniya) plus East,
which the eval plan lists separately. **Caveat:** region boundaries and
lexical markers are exactly what native review must confirm; v0 regional
items assert nothing.

Coverage rules for v1 (frozen):

- Core tasks T1–T6, T9, T10 each span ≥3 registers and both scripts where
  the task allows it (T1/T4/T5 are Arabizi by definition; their Arabic
  counterparts are T3 and the Arabic-script halves of T9/T10).
- No region slice may be reported as a finding below n=100 (§4); below
  that it is a smoke test.
- `general` items must not be silently re-labelled as regional evidence.

## 4. Target sizes and power rationale

For a proportion near 50% (worst case), 95% CI half-width ≈ 1.96·√(0.25/n):

| n | 30 | 50 | 100 | 150 | 200 | 300 | 400 | 600 | 1000 |
|---|---|---|---|---|---|---|---|---|---|
| ±pp | 17.9 | 13.9 | 9.8 | 8.0 | 6.9 | 5.7 | 4.9 | 4.0 | 3.1 |

For a 1–5 rubric mean with SD≈1 (assumption, to be replaced by observed
SD after first annotation round): n=100 → ±0.20, n=200 → ±0.14.

Consequences, stated plainly:

- **v0 seed (~170 items total, 4–20 per task) cannot support comparative
  claims.** It exists to validate schema, prompts, rubrics and annotation
  workflow. Any v0 "score" is a pipeline smoke test.
- **v1 frozen target: ~1,400–1,800 authored items**, sized so headline
  tasks have CI ≤ ±7pp and region slices are at least descriptive-plus:

| Task | v1 n | Rationale |
|---|---|---|
| T1 register fidelity Arabizi | 200 | Headline differentiator; ±6.9pp worst case; paired vs base model on same items tightens comparison (McNemar / paired bootstrap) |
| T2 FR-Darija mirror | 150 | Human-scored; rubric mean ±~0.16 at SD=1 |
| T3 MSA-fallback probe | 200 | Headline failure rate; same items reused across models → paired CIs |
| T4 Arabizi comprehension | 200 | Accuracy ±6.9pp |
| T5 Arabizi generation | 100 prompts × blind A/B | A/B win-rate: n=100 pairs → ±9.8pp; accept, or 200 pairs if annotator budget allows (see ANNOTATION.md time costs) |
| T6 code-switch | 150 | Split comprehension/production |
| T7 regional | 100 × 6 regions = 600 | Minimum for ±9.8pp per region; still coarse — regional *rankings* need more, and Hassaniya recruitment may cap this (blocker) |
| T8 MT authored seed | 50 pairs | Smoke only; headline MT from TerjamaBench (850) / FLORES+ via loaders |
| T9 sentiment | 200 (balanced classes) | Macro-F1 stability; per-class n≈65 → ±12pp, report per-class with CI |
| T10 dialect ID | 200 | Confusion-matrix cells need counts, not just accuracy |
| T11 transliteration | 100 sentences | Word-acc over ~1,000+ words; CI by sentence bootstrap |

- Paired designs (same items, two models) are mandatory for model-vs-model
  claims; unpaired comparisons at these sizes cannot resolve <10pp gaps.
- If annotator budget forces cuts, cut tasks, not per-slice n below 100:
  five tasks measured well beat eleven measured at ±18pp.

## 5. Scoring rubrics and metrics

### Human rubric (generation / mirror / regional production), 1–5 each axis

| Score | Authenticity (sounds like a Moroccan writing this) | Fluency / correctness | Register & script fidelity | Cultural appropriateness |
|---|---|---|---|---|
| 5 | Indistinguishable from native casual/formal writing as specified | No errors that a native would notice | Exact script/register/mix requested | Fully appropriate; local references right |
| 4 | Minor non-native tells | Minor errors, meaning clear | Near-exact; one slip | Appropriate; generic where local was possible |
| 3 | Understandable, clearly non-native or translated-feeling | Errors slow reading | Partial: drifts to MSA/FR/Arabic script | Neutral; nothing wrong, nothing local |
| 2 | MSA/French with Darija words sprinkled | Frequent errors, meaning strained | Mostly wrong script/register | Awkward or stereotyped |
| 1 | Not Darija, or incomprehensible | Incomprehensible | Wrong language/script entirely | Inappropriate/offensive or factually wrong local claim |

Score axes separately; never average fidelity into fluency. Report mean,
median, distribution, and inter-annotator agreement (ANNOTATION.md).

### Automatic metrics, and their limits

- **Script purity / Arabizi retention (script half)**: exact character-class
  check. Reliable. The language half (Darija vs French in Latin script)
  needs LID or human check — do not ship a script-only "fidelity" number.
- **MSA-fallback classifier**: lexicon/rule screen first; any learned
  classifier must itself be validated against human labels on held-out
  items, with its own accuracy reported. Unvalidated classifier output
  is not a metric.
- **MT**: chrF primary (robust for morphologically rich / Arabizi text),
  BLEU for comparability with TerjamaBench reporting. Both are
  reference-based and penalise legitimate Darija variation; human
  adequacy/fluency on a stratified sample accompanies any MT claim.
- **Sentiment / dialect ID**: accuracy + macro-F1 + confusion matrix,
  only against native-validated labels.
- **Transliteration**: word accuracy + CER, bootstrap CI over sentences.
- **LLM-as-judge**: permitted for screening only, never as sole evidence;
  judge model, prompt and version logged; judge-vs-human agreement
  measured on a sample before any judge number is quoted. (TerjamaBench
  reporting itself combines BLEU/chrF + judge + human, per eval-plan.md.)

### Reporting template (every result)

Model + version, decoding settings, eval version + hash (§7), data
version of the model, seed, metric + 95% CI, per-slice table, failure
examples (≥5, verbatim), annotator count + agreement where human-scored.
Negative results logged, not buried (eval-plan.md).

## 6. Public benchmarks: loaders and specs (eval-only)

Specs/loaders live in `eval/loaders/`. **Nothing gated or NC is downloaded
into this repo.** Loaders fetch to a cache outside the repo only when a
human with accepted terms runs them; they map records into the item
schema with `source`/`licence` preserved and `review_status` reflecting
the upstream set, never upgraded to our "validated" status.

| Set | Use | Licence (per data/README.md, 19 Dec 2026) | Handling |
|---|---|---|---|
| TerjamaBench (850 EN⇄Darija, Arabic + Arabizi) | Headline MT, both scripts | MIT, **gated** (HF `atlasia/TerjamaBench`) | Human accepts gate terms; loader requires explicit env opt-in; never redistribute, never train |
| FLORES+ `ary_Arab` (3,001 sent) | MT control, Arabic script | CC BY-SA 4.0 (github.com/openlanguagedata/flores) | Eval-only by project rule despite permissive licence; attribution + share-alike if any derivative is published; never train |
| Belebele `ary` (900 Q) | Reading-comprehension control | CC BY-SA 4.0 (HF `facebook/belebele`) | As FLORES+ |
| DialectalArabicMMLU (Moroccan subset + MSA/EN controls) | Knowledge control, parallel | **Not in data/README.md licence table — verify before use** | Spec only until licence verified; human-translated, parallel (landscape.md) |
| DarijaMMLU / DarijaHellaSwag | Comparability only, with caveats | NC provenance unresolved (landscape.md) | **Not loaded into repo.** If ever run, external, eval-only, caveat printed with every number |
| MAC / MTCD / DarijaBanking | Sentiment/topic/dialect-ID controls | No explicit licence found (data/README.md) | **Do not use** until licence resolved; our T9/T10 seed exists precisely because of this |

## 7. Contamination controls

1. **Disjoint sources.** Authored eval items are written for this suite and
   must not be copied from, paraphrased from, or generated from any
   training corpus, SFT mixture, or synthetic-generation seed. Public
   eval sets (§6) are never trained on, in whole or part, including
   their dev splits. Training-data provenance tags (data/README.md rules)
   must make this auditable per example.
2. **Canary.** Every authored item carries
   `DARIJA-EVAL-CANARY-7f3a9c2e-4b1d-4e8a-9c5f-2d6a1b8e0f47`.
   The string must never appear in training data; its presence in a
   model's memorised output, or in any corpus, is treated as evidence of
   contamination. (Same idea as BIG-bench-style canaries; effectiveness
   depends on the set not being published wholesale — if v1 is published,
   rotate the canary for the private held-out split.)
3. **Private held-out split.** Before v1 freeze, split authored items into
   a public dev portion (≤30%, for pipeline debugging) and a private
   test portion that is not published, not pasted into third-party tools,
   and not used for prompt tuning. v0 seed items are all effectively dev:
   they have been seen by their author (an AI) and must be re-reviewed
   and partly replaced before freeze.
4. **N-gram overlap check (spec; implement before first training run).**
   For each eval item (prompt + reference), compute normalised
   (lowercase, strip punctuation/diacritics, unify Arabizi digit-letters
   3/7/9/5 variants) character 13-grams and word 8-grams; flag any
   training document sharing ≥1 word-8-gram or ≥3 char-13-grams with an
   eval item. Report: number/percent of eval items with any hit, per
   training source, with example hits. Thresholds are starting points —
   tune on known-clean vs known-overlapping pairs and record the choice.
   Short items (<8 words: greetings, sentiment snippets) will false-flag
   on common phrases; maintain an allowlist of generic phrases reviewed
   by a human, and report short-item overlap separately.
   The check runs against every training/generation corpus version, and
   its report is attached to the experiment log. No training run is
   "clean" by assertion — only by a dated overlap report.
5. **Frozen versioning + hash.** Each eval release is immutable:
   `eval-v0-seed` (this), `eval-v1` (first native-reviewed freeze).
   Record SHA-256 of each JSONL file in `docs/eval-v0.md` (and its v1
   successor) at freeze; any item edit creates a new version, never a
   silent patch. Results always cite version + hash.
6. **Generation hygiene.** Synthetic training data generators must not be
   prompted with eval items, near-paraphrases, or the item templates in
   `eval/items/`; template-level leakage (same scenario, new wording)
   counts as contamination for T5/T6 production tasks.

## 8. Item schema

One JSON object per line in `eval/items/*.jsonl`:

| Field | Type | Notes |
|---|---|---|
| `id` | string | `v0-<task>-<nnn>`, unique, stable |
| `task` | enum | T1–T11 values in §2 |
| `script` | enum | `arabizi` / `arabic` / `mixed` / `fr` / `en` — script of the prompt (expected reply script in `notes` where different) |
| `register` | enum | `casual_chat` / `formal` / `customer_support` / `education` / `neutral` |
| `region` | enum | §3 values |
| `prompt` | string | Exactly what the model sees |
| `reference` | string \| null | Gloss/label/expected text; `null` for open generation (rubric-scored). Draft references are not gold |
| `source` | string | `authored-draft-ai` for v0 seed; upstream name for loader-mapped items |
| `licence` | string | `project-internal-draft` for v0 seed; upstream licence otherwise |
| `review_status` | enum | `DRAFT-NEEDS-NATIVE-REVIEW` (all v0), later `native-reviewed`, `adjudicated`, `rejected`; `upstream-unreviewed` for loader-mapped public items |
| `canary` | string | §7 canary, every authored item |
| `notes` | string | Code-switch type, expected reply script, uncertainty flags |

`eval/validate_items.py` enforces schema, enums, duplicate ids/prompts,
licence allowlist, review-status rules and canary presence, and prints
counts by task/script/register/region.
