# src
Phase 1+: eval harness, fertility measurement, data pipeline, training configs (Unsloth/TRL, pinned versions). No code yet — Phase 0 is design.

- `spot_check/` — native spot-check packs for synthetic strata (Phase 2 gate, data-program §6.3): `make_pack.py` builds blind rater sheets with controls, `score.py` scores returned sheets (`--self-test` for a dry run). First pack: `data/spot-check/arabizi-pilot-v0/`.
