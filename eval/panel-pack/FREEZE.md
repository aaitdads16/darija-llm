# Freeze criteria — when reviewed items become a frozen eval version

Sources: `eval/ANNOTATION.md` §5–§6, `eval/SPEC.md` §4 and §7.
"Freeze" means: items stop being drafts, get `review_status`
`native-reviewed` / `adjudicated` / `rejected`, the file is hashed and
versioned, and results may be reported against it (within the size
limits below). **Nothing freezes by default, by deadline, or by one
person's say-so — including Aymane's.** His annotations count as one
annotator, through the same process as everyone else's
(`ANNOTATION.md` §1).

## 0. What freezing the 170 seed items does and does not buy

Freezing the reviewed seed makes it a *validated dev set*: schema,
prompts, rubrics and workflow proven, items trustworthy as examples.
It does **not** make 170 items (4–24 per task) support comparative
model claims — 95% CIs there are ±22pp or worse (`SPEC.md` §4). The
v1 frozen target remains ~1,400–1,800 items. Any number computed on
the frozen seed is still a pipeline smoke test, labelled as such.

## 1. Completeness gate (all must hold before κ is even computed)

- [ ] Every item has exactly 2 independent filled verdicts
      (`accept`/`correct`/`reject`); no blanks, no invalid values.
      Check: `python3 src/agreement.py eval/panel-pack/reviewer_*.csv`
      completeness section.
- [ ] Every `correct` verdict has a non-empty `corrected_text`; every
      `reject` has a reason in `notes`; every row has an `auth=N` score.
- [ ] Calibration session happened before reviewing started, and its
      agreed anchors are written down (date + who was there, codes only).
- [ ] Reviewers worked independently (no shared files, no mid-round
      discussion, no AI tools used on items) — confirmed by each
      reviewer, not assumed.
- [ ] Letter-to-person/region mapping recorded by Aymane **outside the
      repo**; repo files carry codes (A–D) and region/age-band metadata
      only (`ANNOTATION.md` §8).

## 2. Agreement gate (pre-adjudication labels only)

Compute on the verdicts as returned, before any adjudication.
Post-adjudication "agreement" is meaningless and must not be reported
as κ (`ANNOTATION.md` §5).

```
python3 src/agreement.py eval/panel-pack/reviewer_*.csv
python3 src/agreement.py --field region_tag eval/panel-pack/reviewer_*.csv
python3 src/agreement.py --field register_tag eval/panel-pack/reviewer_*.csv
```

| Result (overall verdict κ, Fleiss; pairwise Cohen alongside) | Decision |
|---|---|
| **κ ≥ 0.70** | Freeze threshold met — proceed to adjudication (§3) and item-level rules (§4). |
| **0.60 ≤ κ < 0.70** | Freeze only after adjudicating **all** disagreements **and** a dated guidelines fix addressing the disagreement pattern. |
| **κ < 0.60** | **Do not freeze.** The task/rubric/guidelines are unclear: fix guidelines, re-calibrate, re-annotate a fresh sample. Freezing anyway converts confusion into ground truth. |

Always report raw agreement and label prevalence next to κ: κ
collapses under skewed labels (e.g. 90% `accept`), so a low κ with
95% raw agreement and a low κ with 60% raw agreement are different
problems with different fixes.

Per-task κ on the seed rests on 10–24 items per task: **descriptive
only**. A task slice with κ < 0.60 is a flag to inspect its guidelines
and disagreements, not by itself a freeze veto — and a task slice with
κ = 1.0 at n=10 is not proof the task is solved. The same applies to
per-region slices (4 items/region in the seed). Slice-level freeze
decisions need v1 sizes (`SPEC.md` §4: no region finding below
n=100/region).

Rubric scores (authenticity etc., when collected as 1–5): target
quadratic-weighted κ or ICC ≥ 0.70 per axis, same freeze logic
(`ANNOTATION.md` §5). Note: `src/agreement.py` currently computes
categorical κ (verdict/tags/preference); rubric-axis κ must be
implemented and tested before any rubric freeze claim.

## 3. Adjudication gate

- [ ] Every disagreement (different verdict; rubric gap ≥2 where
      collected) adjudicated by a third reviewer or panel discussion.
- [ ] Aymane breaks ties only where he is not one of the disagreeing
      annotators on a regional item outside his own region; there, the
      same-region reviewer wins or the item stays draft
      (`ANNOTATION.md` §6).
- [ ] Outcome recorded per item: final verdict/label, adjudicator code,
      one-line rationale. `review_status` → `adjudicated`, or
      `native-reviewed` if unanimous without adjudication, or
      `rejected` if dropped. Rejected items leave the set; they are
      not edited into different items under the same id.
- [ ] Recurring disagreement patterns written back into the guidelines
      with a date. Already-frozen items are never retro-edited; changes
      create a new eval version (`SPEC.md` §7).

## 4. Item-level rules (apply per item, whatever κ says)

- **Unanimous `accept`** → freezes as-is (`native-reviewed`).
- **`correct` involved** → freezes only with the corrected text that
  adjudication settled on, verified by a reviewer who did not propose
  that exact correction where panel size allows. Two different
  corrections of the same item = a disagreement, adjudicate; do not
  silently pick one.
- **`reject` by adjudication** → out. A single `reject` against an
  `accept` is a disagreement, not a veto and not noise: adjudicate.
- **Regional items** freeze as regionally validated **only if** one of
  their two reviewers is from the tagged region and confirmed the term
  (meaning + natural example recorded). A region with no same-region
  reviewer on the panel stays `DRAFT-NEEDS-NATIVE-REVIEW` and is
  reported as unvalidated — never silently validated by another
  region, however high overall κ is. With 4 reviewers and 6 regions,
  expect at least 2 regions in this state unless recruitment covers
  them; Hassaniya is the likeliest gap (`ANNOTATION.md` §1).
- **`general` items** must not be re-labelled as regional evidence at
  freeze time (`SPEC.md` §3).

## 5. Freeze mechanics

- [ ] New version name (`eval-v0-reviewed` for the seed freeze;
      `eval-v1` for the first full-size freeze), immutable once named.
- [ ] SHA-256 of each frozen JSONL recorded in the successor of
      `docs/eval-v0.md`; results always cite version + hash.
- [ ] Public dev split ≤30% / private held-out split decided before
      any publication; canary rotated for the private split if the
      public part is published (`SPEC.md` §7). Seed items are all
      effectively dev (seen by their AI author) and partly replaced
      before v1.
- [ ] Annotator credit (name or pseudonym, each reviewer's choice) and
      region coverage credited only with explicit permission; no
      annotator named in item files.
- [ ] Sign-off recorded: date, panel codes + regions covered, overall
      and per-task κ + raw agreement + prevalence, adjudication count,
      items frozen / corrected / rejected / left-draft per region.

## Sign-off template (fill at freeze, keep with the version notes)

```
Eval version:            eval-v0-reviewed / eval-v1 (delete one)
Date:
Panel (codes+regions):   A=  B=  C=  D=
Calibration date:
Overall verdict kappa (Fleiss, pre-adjudication):
Raw agreement / prevalence:
Pairwise Cohen kappa range:
Per-task kappa attached: yes/no (descriptive at seed size)
Disagreements adjudicated: n=   by:
Items: frozen as-is n=  frozen corrected n=  rejected n=  left draft n=
Regions validated:       north / casa_rabat / fes / marrakech_agadir / east / hassaniya
Regions left DRAFT (no same-region reviewer):
SHA-256 of frozen file(s):
Dev / held-out split:
Guidelines changes from disagreements (dated):
```
