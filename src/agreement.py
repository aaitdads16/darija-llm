#!/usr/bin/env python3
"""Inter-annotator agreement from filled panel-review CSVs.

Reads reviewer CSVs as produced by eval/panel-pack/make_assignments.py
(UTF-8, BOM tolerated) after reviewers fill them in, and reports, for a
categorical field (default: verdict = accept/correct/reject):

  * completeness per reviewer (filled / blank / invalid values),
  * overall raw pairwise agreement and label prevalence,
  * Cohen's kappa for every reviewer pair (on their common items),
  * Fleiss' kappa over all items with >= 2 ratings (generalised form that
    allows a different number of raters per item, which is our design:
    each item has exactly 2 of the 4 reviewers),
  * the same raw agreement + Fleiss' kappa per task.

Kappa is reported as n/a when it is undefined (all ratings in one label,
so expected agreement Pe = 1); raw agreement and prevalence are always
printed alongside, per eval/ANNOTATION.md section 5 (kappa collapses
under skewed labels). Agreement is computed on pre-adjudication labels
only; never run this on adjudicated/final labels and call it kappa.

Freeze thresholds (ANNOTATION.md section 5): kappa >= 0.70 freeze;
0.60-0.70 freeze only after adjudicating all disagreements + guidelines
fix; < 0.60 do not freeze. See eval/panel-pack/FREEZE.md. Per-task
kappa on the 170-item seed rests on 10-24 items per task: descriptive
only, not a freeze decision by itself.

Usage:
    python3 src/agreement.py eval/panel-pack/reviewer_*.csv
    python3 src/agreement.py --field region_tag eval/panel-pack/reviewer_*.csv
    python3 src/agreement.py --json agreement.json eval/panel-pack/reviewer_*.csv

Reviewer identity is taken from the file name (reviewer_A.csv -> A);
any distinct file names work. Stdlib only.
"""
from __future__ import annotations

import argparse
import collections
import csv
import itertools
import json
import pathlib
import sys

VERDICTS = ("accept", "correct", "reject")


def read_reviewer_csv(path: pathlib.Path, field: str) -> dict[str, dict]:
    """Return {item_id: row} for one reviewer file; blanks kept as ''."""
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None or "item_id" not in reader.fieldnames or field not in reader.fieldnames:
            raise SystemExit(f"{path}: expected columns item_id and {field}, got {reader.fieldnames}")
        rows: dict[str, dict] = {}
        for row in reader:
            item_id = (row.get("item_id") or "").strip()
            if not item_id:
                continue
            if item_id in rows:
                raise SystemExit(f"{path}: duplicate item_id {item_id}")
            row[field] = (row.get(field) or "").strip().lower()
            rows[item_id] = row
    return rows


def cohen_kappa(pairs: list[tuple[str, str]]) -> dict:
    """Cohen's kappa for paired labels [(rater1, rater2), ...]."""
    n = len(pairs)
    if n == 0:
        return {"n": 0, "raw_agreement": None, "kappa": None}
    agree = sum(1 for a, b in pairs if a == b)
    po = agree / n
    labels = sorted({x for pair in pairs for x in pair})
    pe = 0.0
    for label in labels:
        p1 = sum(1 for a, _ in pairs if a == label) / n
        p2 = sum(1 for _, b in pairs if b == label) / n
        pe += p1 * p2
    kappa = None if pe >= 1.0 else (po - pe) / (1.0 - pe)
    return {"n": n, "raw_agreement": po, "expected_agreement": pe, "kappa": kappa}


def fleiss_kappa(ratings_by_item: dict[str, list[str]]) -> dict:
    """Generalised Fleiss' kappa; items may have different rater counts.

    P_i = sum_j n_ij (n_ij - 1) / (n_i (n_i - 1));  P_bar = mean(P_i);
    p_j = share of all ratings with label j;  Pe = sum_j p_j^2;
    kappa = (P_bar - Pe) / (1 - Pe). Items with < 2 ratings are skipped.
    """
    items = {i: rs for i, rs in ratings_by_item.items() if len(rs) >= 2}
    if not items:
        return {"n_items": 0, "n_ratings": 0, "raw_agreement": None, "kappa": None,
                "prevalence": {}}
    p_items = []
    label_counts: collections.Counter = collections.Counter()
    for ratings in items.values():
        counts = collections.Counter(ratings)
        label_counts.update(counts)
        n_i = len(ratings)
        p_items.append(sum(c * (c - 1) for c in counts.values()) / (n_i * (n_i - 1)))
    p_bar = sum(p_items) / len(p_items)
    total = sum(label_counts.values())
    prevalence = {label: c / total for label, c in sorted(label_counts.items())}
    pe = sum(p * p for p in prevalence.values())
    kappa = None if pe >= 1.0 else (p_bar - pe) / (1.0 - pe)
    return {"n_items": len(items), "n_ratings": total, "raw_agreement": p_bar,
            "expected_agreement": pe, "kappa": kappa, "prevalence": prevalence}


def analyse(files: list[pathlib.Path], field: str) -> dict:
    reviewers: dict[str, dict[str, dict]] = {}
    for path in files:
        name = path.stem.removeprefix("reviewer_")
        if name in reviewers:
            raise SystemExit(f"duplicate reviewer name {name!r} (from {path})")
        reviewers[name] = read_reviewer_csv(path, field)

    completeness = {}
    for name, rows in reviewers.items():
        filled = [r for r in rows.values() if r[field]]
        invalid = sorted({r[field] for r in filled
                          if field == "verdict" and r[field] not in VERDICTS})
        completeness[name] = {"rows": len(rows), "filled": len(filled),
                              "blank": len(rows) - len(filled), "invalid_values": invalid}
        if invalid:
            print(f"WARNING {name}: invalid {field} values {invalid} "
                  f"(allowed: {', '.join(VERDICTS)}); counted as labels below - fix the CSV",
                  file=sys.stderr)

    # item -> {reviewer: label}, and item -> task
    by_item: dict[str, dict[str, str]] = collections.defaultdict(dict)
    task_of: dict[str, str] = {}
    for name, rows in reviewers.items():
        for item_id, row in rows.items():
            if row.get("task"):
                task_of[item_id] = row["task"].strip()
            if row[field]:
                by_item[item_id][name] = row[field]

    ratings = {item: list(labels.values()) for item, labels in by_item.items()}
    overall = fleiss_kappa(ratings)
    overall["items_with_1_rating"] = sum(1 for rs in ratings.values() if len(rs) == 1)
    overall["items_with_0_ratings"] = len(
        {i for rows in reviewers.values() for i in rows} - set(by_item))

    pairwise = {}
    for a, b in itertools.combinations(sorted(reviewers), 2):
        pairs = [(labels[a], labels[b]) for labels in by_item.values()
                 if a in labels and b in labels]
        pairwise[f"{a}-{b}"] = cohen_kappa(pairs)
    kappas = [v["kappa"] for v in pairwise.values() if v["kappa"] is not None]
    mean_pairwise = sum(kappas) / len(kappas) if kappas else None

    per_task = {}
    tasks = sorted({task_of.get(item, "(unknown)") for item in ratings})
    for task in tasks:
        subset = {item: rs for item, rs in ratings.items()
                  if task_of.get(item, "(unknown)") == task}
        per_task[task] = fleiss_kappa(subset)

    disagreements = sorted(item for item, labels in by_item.items()
                           if len(set(labels.values())) > 1)
    return {"field": field, "reviewers": sorted(reviewers),
            "completeness": completeness, "overall_fleiss": overall,
            "pairwise_cohen": pairwise, "mean_pairwise_cohen_kappa": mean_pairwise,
            "per_task_fleiss": per_task, "disagreement_item_ids": disagreements}


def fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def verdict_word(kappa: float | None) -> str:
    if kappa is None:
        return "kappa undefined (single label) - judge on raw agreement + prevalence"
    if kappa >= 0.70:
        return ">= 0.70: freeze threshold met (see FREEZE.md for the other conditions)"
    if kappa >= 0.60:
        return "0.60-0.70: freeze only after adjudicating all disagreements + guidelines fix"
    return "< 0.60: DO NOT FREEZE - fix guidelines, re-annotate a fresh sample"


def report(result: dict) -> str:
    lines = [f"Agreement on field: {result['field']}", ""]
    lines.append("Completeness:")
    for name, c in result["completeness"].items():
        lines.append(f"  reviewer {name}: {c['filled']}/{c['rows']} filled, {c['blank']} blank"
                     + (f", INVALID {c['invalid_values']}" if c["invalid_values"] else ""))
    o = result["overall_fleiss"]
    lines += ["", "Overall (all tasks pooled; per-task below is the real picture):",
              f"  items with >=2 ratings: {o['n_items']}  (1 rating: {o['items_with_1_rating']}, "
              f"0 ratings: {o['items_with_0_ratings']})",
              f"  raw agreement: {fmt(o['raw_agreement'])}",
              f"  Fleiss' kappa: {fmt(o['kappa'])}  -> "
              + ("no item has 2 ratings yet - nothing to compute"
                 if o["n_items"] == 0 else verdict_word(o["kappa"])),
              f"  mean pairwise Cohen's kappa: {fmt(result['mean_pairwise_cohen_kappa'])}",
              "  label prevalence: " + ", ".join(
                  f"{k}={v:.1%}" for k, v in o["prevalence"].items())]
    lines += ["", "Pairwise Cohen's kappa (common items only):"]
    for pair, v in result["pairwise_cohen"].items():
        lines.append(f"  {pair}: n={v['n']} raw={fmt(v['raw_agreement'])} kappa={fmt(v['kappa'])}")
    lines += ["", "Per task (Fleiss; small n on the seed = descriptive only):",
              f"  {'task':32s} {'items':>5s} {'raw':>6s} {'kappa':>6s}  prevalence"]
    for task, v in result["per_task_fleiss"].items():
        prev = ", ".join(f"{k}={p:.0%}" for k, p in v["prevalence"].items())
        lines.append(f"  {task:32s} {v['n_items']:5d} {fmt(v['raw_agreement']):>6s} "
                     f"{fmt(v['kappa']):>6s}  {prev}")
    lines += ["", f"Disagreements to adjudicate: {len(result['disagreement_item_ids'])} items"]
    if result["disagreement_item_ids"]:
        lines.append("  " + ", ".join(result["disagreement_item_ids"]))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Cohen/Fleiss kappa from filled reviewer CSVs")
    ap.add_argument("files", nargs="+", type=pathlib.Path, help="filled reviewer_*.csv files")
    ap.add_argument("--field", default="verdict",
                    help="categorical column to score (default: verdict; "
                         "region_tag / register_tag also work)")
    ap.add_argument("--json", type=pathlib.Path, default=None,
                    help="also write the full result as JSON to this path")
    args = ap.parse_args(argv)
    result = analyse(args.files, args.field)
    print(report(result))
    if args.json:
        args.json.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                             encoding="utf-8")
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
