# Panel review pack — 170 seed items, 4 reviewers, double review

Built 19 Dec 2026 from `eval/items/seed_v0.jsonl` (170 items, all
`DRAFT-NEEDS-NATIVE-REVIEW`), per `eval/SPEC.md`, `eval/ANNOTATION.md`
and `docs/eval-v0.md`. **Nobody has been contacted.** Aymane sends the
pack; this directory is everything he needs to send and to process the
returns. Pay, deadlines and recruitment are Aymane's agreements with
each reviewer — nothing here invents terms.

Panel: 3 hired Moroccan reviewers from different regions + Aymane =
4 reviewers, anonymised **A / B / C / D**. The letter-to-person mapping
stays with Aymane, outside the repo (`ANNOTATION.md` §8).

## ⚠️ Before sending: map letters to regions (2 minutes, decides regional validity)

Regional items (24: 4 each × north, casa_rabat, fes, marrakech_agadir,
east, hassaniya) must get a same-region reviewer + one other
(`ANNOTATION.md` §5). Reviewer regions were not known when this pack
was built, so the shipped CSVs use a grouping that makes that possible
by letter assignment alone:

- **Pair A+B reviews all north / east / fes regional items** (12 each).
- **Pair C+D reviews all casa_rabat / marrakech_agadir / hassaniya
  regional items** (12 each).

So: give letters **A/B** to the reviewers from {north, east, fes} and
letters **C/D** to the reviewers from {casa_rabat, marrakech_agadir,
hassaniya} (Aymane takes whichever letter is left). Every region that
has a reviewer in the right pair then gets same-region review on all
4 of its items.

If the four people's regions don't split 2-and-2 across those groups
(e.g. three of them are from north/east/fes), re-run the generator
with the real regions instead — it routes each region to its
same-region reviewer plus a rotating other, and names any region with
no same-region reviewer as UNCOVERED (its items stay draft, see
`FREEZE.md` §4):

```
python3 eval/panel-pack/make_assignments.py --regions A=north B=fes C=casa_rabat D=east
```

(Use each person's real region; `general` if not from a listed region.
With 4 people and 6 regions, at least 2 regions will be uncovered
unless someone covers two — that is expected, report it, don't fake it.)

## What to send each reviewer

- `GUIDE.md` (same for everyone; English / Français / Darija Arabizi /
  الدارجة بالحروف العربية), and
- **only their own** `reviewer_<LETTER>.csv`.

Do not send: other reviewers' CSVs, `assignment_manifest.csv`,
`BLIND_AB.md` key files, or this README. Run the 45–60 min calibration
session before anyone starts (`GUIDE.md` step 1).

## Assignment design and counts

Every item → exactly 2 reviewers; **170 items → 340 assignments,
85 per reviewer**. Balance achieved by `make_assignments.py`
(deterministic, seed 20261219; greedy on load / per-task / per-script /
pair co-occurrence):

| | A | B | C | D |
|---|---|---|---|---|
| Items | 85 | 85 | 85 | 85 |
| Regional (12) | north+east+fes | north+east+fes | casa+marrakech+hassaniya | casa+marrakech+hassaniya |
| Arabizi / mixed / Arabic / EN script | 52/21/9/3 | 52/21/9/3 | 52/21/9/3 | 52/21/9/3 |

Per-reviewer task counts are identical for all four: regional 12,
register_fidelity_arabizi 10, arabizi_comprehension 10,
register_fidelity_fr_darija 8, code_switch 8, sentiment 8,
msa_fallback_probe 6, arabizi_generation 6, dialect_id 6,
transliteration 5, mt_en_darija 3, mt_darija_en 3 (= 85).
Reviewer-pair overlap (common items, for Cohen's κ): AB 29, CD 29,
AC/AD/BC/BD 28 each.

CSV columns: `item_id, task, prompt, expected_reference, verdict,
corrected_text, region_tag, register_tag, notes`.
`expected_reference` = draft reference (or "(open - no reference)")
plus the seed item's expected-behaviour note. `region_tag` /
`register_tag` pre-filled with seed tags for the reviewer to confirm
or change. UTF-8 with BOM so Excel shows Arabic script correctly.
Row order: task blocks, shuffled within block, block order rotated per
reviewer.

## Time estimate per reviewer

Per `ANNOTATION.md` §7 (general items 1–2 min; regional/code-switch
2–4 min): each reviewer has 65 general + 20 regional/code-switch
items → **105–210 minutes (midpoint ≈ 2.6 h) of reviewing, plus the
45–60 min calibration session**. Guide tells reviewers 2–3.5 h +
calibration, in 2–3 sittings, and to time the first 10 items
(pilot rate replaces the estimate, `ANNOTATION.md` §7).
Panel total ≈ 10.5 reviewer-hours + calibration, consistent with the
11–12 annotator-hours worked example in `ANNOTATION.md`.

## Files

| File | What | Send? |
|---|---|---|
| `GUIDE.md` | Reviewer instructions, 4 language versions | ✅ everyone |
| `reviewer_A.csv` … `reviewer_D.csv` | 85 items each, blank verdict columns | ✅ own file only |
| `assignment_manifest.csv` | item → its 2 reviewers, region coverage flag | ❌ Aymane only |
| `make_assignments.py` | Regenerate assignments (e.g. with `--regions`) | ❌ |
| `BLIND_AB.md` | Blind A/B protocol for later model-output judging | ❌ (judges get rules from it via Aymane) |
| `blind_ab_template.csv` | A/B sheet format, 2 invented EXAMPLE rows | format demo only |
| `make_blind_ab.py` | Build randomised blind A/B sheets + private key | ❌ key never sent |
| `FREEZE.md` | Freeze criteria (κ gates, adjudication, sign-off) | ❌ Aymane/panel lead |
| `examples/synthetic_filled/` | Invented filled CSVs exercising `src/agreement.py` | ❌ test fixture |
| `../../src/agreement.py` | Cohen/Fleiss κ + per-task agreement from filled CSVs | ❌ |
| `../../src/test_agreement.py` | Its tests (hand-computed κ values) | ❌ |

## When the filled CSVs come back

1. Check completeness + agreement (pre-adjudication):
   ```
   python3 src/agreement.py eval/panel-pack/reviewer_*.csv
   ```
   (Point it at the returned files; keep the blank originals.)
2. Apply `FREEZE.md`: κ gates, adjudicate every disagreement,
   regional items freeze only with same-region confirmation.
3. Record outcomes per item, update `review_status`, hash, version —
   mechanics in `FREEZE.md` §5. Do not edit returned CSVs in place;
   adjudication is a separate recorded step.
