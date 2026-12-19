"""Validate provenance records against data/provenance.schema.json.

Usage:
  python src/data_audit/validate_provenance.py records.jsonl
  python src/data_audit/validate_provenance.py --self-test
Requires: jsonschema (system python has it; or pip install jsonschema).
Exit code 1 if any record is invalid.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "data" / "provenance.schema.json"

SELF_TEST = [
    # valid: licence-clean train
    {"example_id": "HuggingFaceFW/fineweb-2:ary_Arab:x1",
     "source": {"dataset_id": "HuggingFaceFW/fineweb-2", "config": "ary_Arab",
                "revision": "af9c1333", "retrieved": "2026-12-19"},
     "licence": "ODC-By-1.0", "licence_status": "verified_permissive",
     "origin_type": "native", "script": "arab", "language": "ary",
     "pool": "train",
     "eval_contamination": {"checked": True, "overlap": False}},
    # valid: quarantined share-alike
    {"example_id": "wikimedia/wikipedia:20231101.ary:1",
     "source": {"dataset_id": "wikimedia/wikipedia",
                "revision": "b04c8d1c", "retrieved": "2026-12-19"},
     "licence": "CC-BY-SA-4.0", "licence_status": "share_alike",
     "origin_type": "native", "script": "arab", "language": "ary",
     "pool": "quarantine",
     "eval_contamination": {"checked": False, "overlap": False}},
    # INVALID: NC source in train pool without an owner decision
    {"example_id": "bad:1",
     "source": {"dataset_id": "bad", "revision": "x",
                "retrieved": "2026-12-19"},
     "licence": "CC-BY-NC-4.0", "licence_status": "non_commercial",
     "origin_type": "native", "script": "arab", "language": "ary",
     "pool": "train",
     "eval_contamination": {"checked": True, "overlap": False}},
    # INVALID: synthetic without teacher_model
    {"example_id": "bad:2",
     "source": {"dataset_id": "bad", "revision": "x",
                "retrieved": "2026-12-19"},
     "licence": "MIT", "licence_status": "verified_permissive",
     "origin_type": "synthetic", "script": "arab", "language": "ary",
     "pool": "train",
     "eval_contamination": {"checked": True, "overlap": False}},
    # INVALID: train without contamination check
    {"example_id": "bad:3",
     "source": {"dataset_id": "bad", "revision": "x",
                "retrieved": "2026-12-19"},
     "licence": "MIT", "licence_status": "verified_permissive",
     "origin_type": "native", "script": "arab", "language": "ary",
     "pool": "train",
     "eval_contamination": {"checked": False, "overlap": False}},
    # valid: NC source in train with dated owner approval (DODa, 19 Dec 2026)
    {"example_id": "darija-open-dataset/dataset:1",
     "source": {"dataset_id": "darija-open-dataset/dataset", "revision": "x",
                "retrieved": "2026-12-19"},
     "licence": "CC-BY-NC-4.0", "licence_status": "non_commercial",
     "licence_decision": {"decision": "approved_train", "decided_by": "Aymane",
                          "date": "2026-12-19"},
     "origin_type": "native", "script": "arab", "language": "ary",
     "pool": "train",
     "eval_contamination": {"checked": True, "overlap": False}},
    # INVALID: share-alike in train with decision still pending
    {"example_id": "bad:4",
     "source": {"dataset_id": "bad", "revision": "x",
                "retrieved": "2026-12-19"},
     "licence": "CC-BY-SA-4.0", "licence_status": "share_alike",
     "licence_decision": {"decision": "pending", "decided_by": "Aymane",
                          "date": "2026-12-19"},
     "origin_type": "native", "script": "arab", "language": "ary",
     "pool": "train",
     "eval_contamination": {"checked": True, "overlap": False}},
]
EXPECT_VALID = [True, True, False, False, False, True, False]


def main():
    from jsonschema import Draft202012Validator
    schema = json.loads(SCHEMA.read_text())
    Draft202012Validator.check_schema(schema)
    v = Draft202012Validator(schema)

    if "--self-test" in sys.argv:
        ok = True
        for rec, expect in zip(SELF_TEST, EXPECT_VALID):
            errs = list(v.iter_errors(rec))
            valid = not errs
            status = "OK " if valid == expect else "FAIL"
            if valid != expect:
                ok = False
            print(f"{status} {rec['example_id']}: valid={valid} "
                  f"(expected {expect})"
                  + (f" first error: {errs[0].message}" if errs else ""))
        print("self-test", "passed" if ok else "FAILED")
        sys.exit(0 if ok else 1)

    path = Path(sys.argv[1])
    bad = 0
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        rec = json.loads(line)
        # allow {"provenance": {...}, "text": ...} wrappers
        rec = rec.get("provenance", rec)
        errs = sorted(v.iter_errors(rec), key=lambda e: list(e.path))
        if errs:
            bad += 1
            print(f"line {i} {rec.get('example_id', '?')}: "
                  + "; ".join(e.message for e in errs[:3]))
    print(f"{'FAILED' if bad else 'all valid'}: {bad} invalid record(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
