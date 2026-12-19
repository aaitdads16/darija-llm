# Annotation protocol — native-speaker review and judging

Purpose: turn `eval/items/` drafts into a validated frozen set (v1), and
judge model outputs blind. **No item is gold until it passes this
protocol.** Drafts were AI-authored; Darija correctness is uncertain,
regional lexis especially so.

## 1. Who annotates (recruitment criteria — no contacting from this doc)

Target panel: Aymane + 2–5 Moroccan native speakers. This document
defines criteria only; recruiting/contacting people is Aymane's call,
outside this protocol.

Criteria, in priority order:

1. **Native Darija speaker**, raised in Morocco, Darija as a home/daily
   language — not only school MSA/French.
2. **Regional coverage**: ideally one annotator each from North
   (Tangier/Tetouan), Casa/Rabat, Fes, Marrakech/Agadir-Souss, East
   (Oujda), and a Hassaniya speaker for the southern slice. With 2–5
   people this will not fully cover six regions: uncovered regions stay
   `DRAFT` and are reported as unvalidated, never silently validated by
   someone from another region. Hassaniya is the most likely gap —
   flag it, don't fake it.
3. **Writes Arabizi daily** (messaging) and reads Arabic-script Darija;
   French–Darija code-switching natural for them. Someone who only
   writes formal French/MSA cannot judge register fidelity.
4. **Age/register spread** if possible (casual chat norms differ by age);
   note each annotator's region + age band in the annotation log —
   as metadata for interpreting disagreement, not as identity data.
5. **No conflict**: annotators judge outputs blind (§4); anyone who
   wrote training data for a compared model is excluded from judging
   that comparison.

Aymane's own annotations count as one annotator, not as ground truth:
he is also the project owner, so his labels go through the same
agreement/adjudication process. If Aymane is the sole reviewer for a
slice, that slice is labelled single-annotator and no agreement
statistic is claimed for it.

## 2. Task A — item review (draft → validated / corrected / rejected)

For each draft item the reviewer records one verdict:

- **Accept** — prompt is natural Darija (correct script/register/region
  as tagged), reference/label is right.
- **Correct** — fix prompt and/or reference in place, note what changed
  and why (spelling convention vs actual error vs wrong region).
- **Reject** — unnatural, wrong region/register, ambiguous, or
  unfixable. Rejected items leave the set; they are not quietly edited
  into different items under the same id.

Plus, per item: authenticity rating of the *prompt itself* (§3 rubric),
and flags: `spelling-variant-ok`, `region-mismatch`, `register-mismatch`,
`msa-not-darija`, `ambiguous`, `offensive/stereotyped`.

Rules reviewers must internalise (with examples — all examples are
draft-level illustrations, themselves subject to correction):

- **Judge the tagged slice, not your own dialect.** A Fassi reviewer
  must not "correct" a North item into Fassi usage; if unsure whether
  the form is genuinely northern, mark `region-mismatch?` and route to
  a northern reviewer or leave draft. Example: a regional probe asking
  about a term the reviewer has never heard is *evidence to check*,
  not automatic rejection — and not automatic acceptance either.
- **Spelling variation is not error.** Arabizi has no standard:
  `chhal`/`shhal`, `bghit`/`bgheet`, digit-letters (3/7/9/5) present or
  absent can all be natural. Accept variants; record accepted variants
  for transliteration references instead of forcing one spelling.
  Example: `Kidayr a khouya, labas?` vs `Kif dayr a khouya, labas 3lik?`
  — both plausible casual Arabizi; neither is "the" correct form.
- **MSA in Darija clothing is a defect.** If a prompt tagged Darija is
  really MSA with one Darija word (e.g. سوف أذهب إلى السوق غدا، واش
  بغيتي تجي؟), flag `msa-not-darija` — this is exactly the failure the
  suite measures in models, so items must not contain it.
- **Code-switch must be natural, not random.** French insertions should
  sit where a Moroccan speaker would actually switch (nouns, set
  phrases, clause boundaries), e.g. `J'ai réservé une table, ghadi
  nt3echaw m3a les amis` (draft example). Word-by-word alternation that
  nobody would write → correct or reject.
- **Reference glosses are checked for meaning, not elegance.** A
  comprehension reference must be the *only* defensible answer; if the
  prompt admits two readings, flag `ambiguous` even if one reading
  matches the gloss.
- **Sentiment/dialect-ID labels**: label what the text says, not what
  the author probably meant; sarcasm/irony items are rejected unless
  the irony is unambiguous to a second reviewer.

## 3. Authenticity rubric (1–5)

Used for item prompts (Task A) and model outputs (Task B). Score each
axis separately: authenticity, fluency/correctness, register & script
fidelity, cultural appropriateness. Full table: `SPEC.md` §5.
Anchors for authenticity:

- **5** — "I could have written this / received this message."
- **4** — Native-like; a small tell (odd word choice, spelling habit).
- **3** — Understandable Darija, but translated-feeling or
  textbook-flavoured; a Moroccan would rephrase it.
- **2** — Mostly MSA/French with Darija words sprinkled in.
- **1** — Not Darija, or incomprehensible.

Calibration: before scoring real items, the panel jointly scores 10
seed examples spanning 1–5, discusses disagreements, and writes down
the agreed anchors. Re-calibrate if agreement (§5) drops.

## 4. Task B — blind A/B judging of model outputs

1. Outputs from two systems (e.g. candidate vs base, candidate vs
   frontier) on the same prompt are shown as **A / B in randomised
   order**, with no model names, no formatting tells normalised away
   only where formatting is not part of the task (script/register
   *are* part of the task and must remain visible).
2. Judge picks: A better / B better / tie, **per axis** (authenticity,
   fidelity) plus one overall preference, and gives the 1–5 rubric
   scores for each output. Ties are allowed and reported; forced
   choice inflates win rates.
3. Judges never see the same prompt's pair twice in one session, never
   judge outputs they generated prompts for in the same round, and do
   not discuss items mid-round.
4. Order randomisation seed and pair list are logged; unblinding only
   after all judgements for the round are in.
5. Report win/tie/loss with CI (paired bootstrap over prompts), per
   slice, with ≥5 verbatim failure examples.

## 5. Inter-annotator agreement

- **Categorical verdicts/labels** (accept/correct/reject, sentiment,
  dialect ID, A/B preference): Cohen's κ for pairs, Fleiss' κ for
  ≥3 annotators on the same items. Targets: **κ ≥ 0.70** to freeze a
  slice; 0.60–0.70 = freeze only after adjudication of all disagreements
  and a guidelines fix; **< 0.60 = do not freeze** — the task/rubric is
  unclear, fix guidelines and re-annotate a fresh sample.
  (κ thresholds are conventions, not laws: report raw agreement and
  class prevalence alongside, since κ collapses under skewed labels —
  e.g. sentiment with 90% positive.)
- **Rubric scores (1–5)**: quadratic-weighted κ or ICC; target ≥ 0.70,
  same freeze logic. Report per-axis, not pooled.
- **Overlap design**: every item gets ≥2 independent reviewers where
  panel size allows; regional items get a same-region reviewer + one
  other. A/B pairs: ≥2 judges per pair on at least a 30% overlap
  subsample to estimate agreement; single-judged pairs are flagged.
- Agreement is computed on pre-adjudication labels. Post-adjudication
  "agreement" is meaningless and must not be reported as κ.

## 6. Adjudication

1. Disagreements (different verdict, label mismatch, rubric gap ≥2 on
   any axis) go to a third reviewer or panel discussion; Aymane breaks
   ties only where he is not one of the disagreeing annotators on a
   regional item outside his own region — there, same-region reviewer
   wins or item stays draft.
2. Outcome recorded per item: final verdict/label, who adjudicated,
   one-line rationale. `review_status` becomes `adjudicated`
   (or `native-reviewed` if unanimous without adjudication,
   `rejected` if dropped).
3. Recurring disagreement patterns feed back into §2 guidelines with a
   dated note; already-frozen items are not retro-edited — changes
   create a new eval version (`SPEC.md` §7).

## 7. Time estimates (planning assumptions — measure in pilot)

| Activity | Estimate/item | Notes |
|---|---|---|
| Item review, general tasks | 1–2 min | Accept/correct/reject + flags |
| Item review, regional / code-switch | 2–4 min | Includes writing a natural example where asked |
| Rubric scoring, one output | 1–2 min | 4 axes |
| Blind A/B pair (both outputs + preference) | 2–4 min | |
| Calibration session | 45–60 min once | 10 seed examples, whole panel |

Worked example: reviewing the 170 v0 seed items × 2 reviewers at
~2 min ≈ **11–12 annotator-hours** total. A v1 set of ~1,500 items
× 2 reviewers ≈ **100 annotator-hours** before any model judging —
this, not item authoring, is the bottleneck; budget panel time
accordingly and cut tasks before cutting reviewers (SPEC.md §4).
Pilot: time the first 30 items and replace these estimates with
measured rates before committing to v1 sizes.

## 8. Consent, credit, and data handling

- Annotators are told, before starting: what the project is, that items
  and their judgements may be published as part of an open eval set
  (with the private held-out split of SPEC.md §7 remaining private),
  and that they may withdraw their annotations before freeze.
- Credit: named acknowledgement (or pseudonym, their choice) in the
  eval release notes, with region coverage credited as e.g. "North
  slice reviewed by …" only with explicit permission. No annotator is
  named in item files.
- Compensation, if any, is agreed up front by Aymane; this protocol
  assumes nothing and authorises no spending.
- Annotation logs store annotator codes (R1, R2, …), region, age band —
  not names/contact details — in the repo; the code-to-person mapping
  stays with Aymane outside the repo.
- Annotators must not paste private held-out items into third-party
  tools (including AI chatbots) — that would contaminate the set
  (SPEC.md §7). Dev-split items are exempt.
