#!/usr/bin/env python3
"""Loaders/specs for public eval sets. EVAL-ONLY. See README.md in this dir.

Nothing here downloads gated/NC data into the repo: caches live outside
the repo, TerjamaBench requires a human to have accepted its HF gate and
to opt in via env var, and mappings are UNVERIFIED until first real run.
Requires the `datasets` package at run time (not installed by this file).
"""
import os
import pathlib

CACHE = pathlib.Path(os.environ.get(
    "DARIJA_EVAL_CACHE", pathlib.Path.home() / ".cache" / "darija-llm-eval"))


def _require_datasets():
    try:
        import datasets  # noqa: F401
    except ImportError as e:
        raise RuntimeError(
            "Install `datasets` in your environment to run loaders; "
            "this repo does not vendor it.") from e
    return datasets


def _item(id_, task, script, prompt, reference, source, licence, notes=""):
    return {"id": id_, "task": task, "script": script, "register": "neutral",
            "region": "general", "prompt": prompt, "reference": reference,
            "source": source, "licence": licence,
            "review_status": "upstream-unreviewed",  # not reviewed by us
            "canary": "", "notes": notes}


def load_terjamabench():
    """TerjamaBench: 850 EN<->Darija, Arabic + Arabizi. MIT, GATED on HF
    (atlasia/TerjamaBench). A human must accept the gate terms on HF and
    set DARIJA_EVAL_ACCEPT_TERJAMABENCH=1. Eval-only; never train;
    never redistribute. Mapping UNVERIFIED — inspect raw keys first."""
    if os.environ.get("DARIJA_EVAL_ACCEPT_TERJAMABENCH") != "1":
        raise RuntimeError(
            "TerjamaBench is gated (MIT). Accept terms at "
            "huggingface.co/datasets/atlasia/TerjamaBench, then set "
            "DARIJA_EVAL_ACCEPT_TERJAMABENCH=1. Refusing to fetch.")
    datasets = _require_datasets()
    ds = datasets.load_dataset("atlasia/TerjamaBench",
                               cache_dir=str(CACHE / "terjamabench"))
    print("UNVERIFIED mapping — raw splits/columns:", ds)
    raise NotImplementedError(
        "Inspect printed schema, then implement field mapping into "
        "SPEC.md §8 items (task mt_en_darija / mt_darija_en, script "
        "arabic/arabizi per record). Do not trust numbers before that.")


def load_flores_ary():
    """FLORES+ ary_Arab: CC BY-SA 4.0, eval-only by project rule, never
    train. Source: github.com/openlanguagedata/flores. Attribution +
    share-alike for published derivatives. Mapping UNVERIFIED."""
    datasets = _require_datasets()
    ds = datasets.load_dataset("openlanguagedata/flores_plus", "ary_Arab",
                               cache_dir=str(CACHE / "flores_plus"))
    print("UNVERIFIED mapping — raw splits/columns:", ds)
    raise NotImplementedError(
        "Verify config name and columns against the FLORES+ repo, then "
        "map sentence pairs to mt_* items. Eval-only; never train.")


def load_belebele_ary():
    """Belebele ary: 900 RC questions, CC BY-SA 4.0 (facebook/belebele),
    eval-only by project rule, never train. Mapping UNVERIFIED.
    Note: Belebele is a reading-comprehension control; it does not map
    onto an authored task in SPEC.md §2 and needs its own task value
    added to the validator enum before items are emitted."""
    datasets = _require_datasets()
    ds = datasets.load_dataset("facebook/belebele", "ary_Arab",
                               cache_dir=str(CACHE / "belebele"))
    print("UNVERIFIED mapping — raw splits/columns:", ds)
    raise NotImplementedError(
        "Verify config/columns, add a belebele_rc task to SPEC.md and "
        "validate_items.py, then map. Eval-only; never train.")


if __name__ == "__main__":
    raise SystemExit("Import a loader explicitly; see README.md. "
                     "Nothing is fetched by running this file.")
