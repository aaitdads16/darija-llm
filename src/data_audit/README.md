# src/data_audit — data audit v0 (Track C, 19 Dec 2026)

Reproducible audit of licence-clean Darija data candidates. Report:
`docs/data-audit-v0.md`. Outputs: `data/audit-v0/` (stats + tiny excerpts).
Raw samples: `data/raw/audit-v0/` (**gitignored, never commit bulk text**).

## Setup (once)

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install pyarrow 'numpy>=2' requests
# validate_provenance.py needs jsonschema (system python, or pip install it)
```

Note: `numpy>=2` in the venv shadows the system numpy; system pandas/scipy
will not import inside the venv. The audit code avoids them on purpose.

## Run order

```bash
.venv/bin/python src/data_audit/hf_meta.py         # metadata only -> data/audit-v0/sources.json
.venv/bin/python src/data_audit/sample_sources.py  # range-read samples -> data/raw/audit-v0/
.venv/bin/python src/data_audit/audit_sample.py    # stats -> data/audit-v0/stats.json + examples.jsonl
python3        src/data_audit/validate_provenance.py --self-test
```

## Files

| File | What |
|---|---|
| `lexicon.py` | Darija-vs-MSA seed lexicon filter + script/code-switch heuristics. Markers, sources and design rules documented in the module docstring. |
| `remote_parquet.py` | HTTP range-request parquet reader (sample row groups without downloading GBs). |
| `hf_meta.py` | HF API + SourceForge metadata inspection. Gated/NC/unclear sources are inspected here **only** — never downloaded. |
| `sample_sources.py` | Stratified row-group sampling of licence-clean sources at pinned revisions. |
| `audit_sample.py` | Class shares, cluster-bootstrap CIs, sensitivity grid, script/code-switch, dedup (exact + MinHash LSH), domains, extrapolation. |
| `validate_provenance.py` | Validates records against `data/provenance.schema.json`. |

## Rules (do not break)

- Licence-clean candidates only into any pool. NC/gated/unclear = metadata
  inspection only, tagged eval-only/quarantine in provenance records.
- Pin revisions; record licence + retrieval date for every source.
- No bulk corpus in git: stats JSON + ≤60 excerpts of ≤280 chars only.
