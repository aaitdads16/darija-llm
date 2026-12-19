# eval/items — seed v0

`seed_v0.jsonl`: 170 AI-authored draft items. **None of this is gold.**
Every item is `review_status: DRAFT-NEEDS-NATIVE-REVIEW`,
`source: authored-draft-ai`, `licence: project-internal-draft`.
Darija correctness is uncertain — spelling conventions, register, and
especially regional lexis (`task: regional`, flagged `UNCERTAIN` in
`notes`) must be confirmed, corrected, or rejected by native speakers
per `../ANNOTATION.md` before any item is scored against a model as
evidence. Until then these items are for pipeline/rubric/annotation
smoke tests only.

Schema, tasks, stratification and power rationale: `../SPEC.md`.
Validate with `python3 eval/validate_items.py` from the repo root.
Never train on anything in this directory. Canary in every item
(`../SPEC.md` §7).
