#!/usr/bin/env python3
"""Validate eval item JSONL files against eval/SPEC.md §8.

Checks: JSON parse, required fields, enums, duplicate ids/prompts,
licence allowlist, review-status rules, canary presence/consistency.
Prints counts by task/script/register/region. Exit 1 on any error.

Usage: python3 eval/validate_items.py [path ...]   (default: eval/items/*.jsonl)
"""
import json
import pathlib
import re
import sys
from collections import Counter

CANARY = "DARIJA-EVAL-CANARY-7f3a9c2e-4b1d-4e8a-9c5f-2d6a1b8e0f47"
REQUIRED = ["id", "task", "script", "register", "region", "prompt",
            "reference", "source", "licence", "review_status", "canary", "notes"]
TASKS = {"register_fidelity_arabizi", "register_fidelity_fr_darija",
         "msa_fallback_probe", "arabizi_comprehension", "arabizi_generation",
         "code_switch", "regional", "mt_en_darija", "mt_darija_en",
         "sentiment", "dialect_id", "transliteration"}
SCRIPTS = {"arabizi", "arabic", "mixed", "fr", "en"}
REGISTERS = {"casual_chat", "formal", "customer_support", "education", "neutral"}
REGIONS = {"north", "casa_rabat", "fes", "marrakech_agadir", "east",
           "hassaniya", "general", "non_moroccan"}
REVIEW_STATUSES = {"DRAFT-NEEDS-NATIVE-REVIEW", "native-reviewed",
                   "adjudicated", "rejected", "upstream-unreviewed"}
# Licences allowed in-repo. Gated/NC sets must never be vendored here
# (see eval/SPEC.md §6); loader-mapped items keep upstream licence strings
# from this list only.
LICENCES = {"project-internal-draft", "MIT", "CC BY-SA 4.0", "ODC-By 1.0"}
# Tasks whose reference may be null (rubric-scored open generation).
NULL_REFERENCE_OK = {"register_fidelity_arabizi", "register_fidelity_fr_darija",
                     "msa_fallback_probe", "arabizi_generation", "code_switch",
                     "mt_en_darija"}
ID_RE = re.compile(r"^v\d+-[a-z0-9_]+-\d{3,}$")


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def main(argv):
    here = pathlib.Path(__file__).resolve().parent
    paths = [pathlib.Path(p) for p in argv[1:]] or sorted((here / "items").glob("*.jsonl"))
    if not paths:
        print("ERROR: no .jsonl files found", file=sys.stderr)
        return 1
    errors, warnings, items = [], [], []
    seen_ids, seen_prompts = {}, {}
    for path in paths:
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            where = f"{path.name}:{lineno}"
            if not line.strip():
                errors.append(f"{where}: blank line")
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f"{where}: invalid JSON: {e}")
                continue
            items.append(item)
            for field in REQUIRED:
                if field not in item:
                    errors.append(f"{where}: missing field {field!r}")
            if errors and where in errors[-1]:
                continue
            if not ID_RE.match(str(item.get("id", ""))):
                errors.append(f"{where}: id {item.get('id')!r} does not match v<N>-<task>-<nnn>")
            if item.get("task") not in TASKS:
                errors.append(f"{where}: unknown task {item.get('task')!r}")
            if item.get("script") not in SCRIPTS:
                errors.append(f"{where}: unknown script {item.get('script')!r}")
            if item.get("register") not in REGISTERS:
                errors.append(f"{where}: unknown register {item.get('register')!r}")
            if item.get("region") not in REGIONS:
                errors.append(f"{where}: unknown region {item.get('region')!r}")
            if item.get("review_status") not in REVIEW_STATUSES:
                errors.append(f"{where}: unknown review_status {item.get('review_status')!r}")
            if item.get("licence") not in LICENCES:
                errors.append(f"{where}: licence {item.get('licence')!r} not in allowlist "
                              f"{sorted(LICENCES)} (gated/NC data must not enter the repo)")
            if not str(item.get("prompt", "")).strip():
                errors.append(f"{where}: empty prompt")
            if item.get("reference") is None and item.get("task") not in NULL_REFERENCE_OK:
                errors.append(f"{where}: null reference not allowed for task {item.get('task')!r}")
            if item.get("reference") is not None and not str(item["reference"]).strip():
                errors.append(f"{where}: empty reference")
            # Canary: every authored item must carry the exact canary.
            if item.get("source") == "authored-draft-ai" and item.get("canary") != CANARY:
                errors.append(f"{where}: authored item missing/incorrect canary")
            # Draft items must not masquerade as gold via notes/reference wording.
            if item.get("review_status") == "DRAFT-NEEDS-NATIVE-REVIEW" and \
                    item.get("source") != "authored-draft-ai":
                warnings.append(f"{where}: draft status but source={item.get('source')!r}")
            # Regional items must carry the uncertainty flag until reviewed.
            if item.get("task") == "regional" and \
                    item.get("review_status") == "DRAFT-NEEDS-NATIVE-REVIEW" and \
                    "UNCERTAIN" not in str(item.get("notes", "")):
                errors.append(f"{where}: draft regional item lacks UNCERTAIN flag in notes")
            if item.get("id") in seen_ids:
                errors.append(f"{where}: duplicate id {item['id']!r} (first at {seen_ids[item['id']]})")
            seen_ids[item.get("id")] = where
            key = normalise(str(item.get("prompt", "")))
            if key in seen_prompts:
                errors.append(f"{where}: duplicate prompt (first at {seen_prompts[key]})")
            seen_prompts[key] = where

    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(f"\n{len(items)} items in {len(paths)} file(s); "
          f"{len(errors)} error(s), {len(warnings)} warning(s)")
    for axis in ("task", "script", "register", "region", "review_status"):
        counts = Counter(i.get(axis) for i in items)
        print(f"\nby {axis}:")
        for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], str(kv[0]))):
            print(f"  {k}: {v}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
