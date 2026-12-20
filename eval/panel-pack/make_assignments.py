#!/usr/bin/env python3
"""Split eval/items/seed_v0.jsonl for double review by 4 anonymised reviewers.

Design (see eval/ANNOTATION.md sections 5 and 7, eval/panel-pack/README.md):
  * Every item is assigned to exactly 2 of the 4 reviewers (A/B/C/D):
    170 items -> 340 assignments, 85 per reviewer.
  * Regional items: the two reviewers of a regional item both review ALL
    items of that region, so whichever of them comes from that region is
    the same-region reviewer for every item of the region
    (ANNOTATION.md: "regional items get a same-region reviewer + one other").
    Default grouping (reviewer regions unknown at pack-build time):
        pair A+B reviews regions north / east / fes          (12 items each)
        pair C+D reviews regions casa_rabat / marrakech_agadir / hassaniya
    Aymane must therefore map letters to people so that reviewers from
    {north, east, fes} get letters A/B and reviewers from
    {casa_rabat, marrakech_agadir, hassaniya} get letters C/D, OR re-run
    this script with the real regions, e.g.
        python3 make_assignments.py --regions A=north B=fes C=casa_rabat D=east
    With --regions, a region that has a same-region reviewer is assigned
    to that reviewer plus one rotating other; a region with NO reviewer
    from it is still assigned (to the currently lightest pair) but is
    reported as UNCOVERED: those items stay DRAFT and must not be frozen
    as regionally validated (ANNOTATION.md section 1).
  * Non-regional items: greedy balance by reviewer load, per-task count,
    per-script count and reviewer-pair co-occurrence (so Cohen's kappa
    pairs all have similar overlap), deterministic under --seed.

Output CSVs are UTF-8 with BOM (utf-8-sig) so Excel opens Arabic-script
prompts correctly. Columns:
    item_id, task, prompt, expected_reference, verdict, corrected_text,
    region_tag, register_tag, notes
`expected_reference` carries the draft reference (or "(open - no reference)")
plus the item's expected-behaviour note from the seed file, so reviewers
see what the item is testing. `region_tag`/`register_tag` are pre-filled
with the seed tags: reviewers leave them if right, change them if wrong.
`verdict` (accept/correct/reject), `corrected_text` and `notes` start blank.
"""
from __future__ import annotations

import argparse
import collections
import csv
import itertools
import json
import pathlib
import random
import sys

REVIEWERS = ["A", "B", "C", "D"]
REGIONS = ["north", "casa_rabat", "fes", "marrakech_agadir", "east", "hassaniya"]
DEFAULT_REGION_PAIRS = {
    "north": ("A", "B"),
    "east": ("A", "B"),
    "fes": ("A", "B"),
    "casa_rabat": ("C", "D"),
    "marrakech_agadir": ("C", "D"),
    "hassaniya": ("C", "D"),
}
COLUMNS = [
    "item_id", "task", "prompt", "expected_reference", "verdict",
    "corrected_text", "region_tag", "register_tag", "notes",
]
HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_ITEMS = HERE.parent / "items" / "seed_v0.jsonl"


def load_items(path: pathlib.Path) -> list[dict]:
    items = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [i["id"] for i in items]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate item ids in seed file")
    return items


def assign(items: list[dict], seed: int, reviewer_regions: dict[str, str] | None):
    """Return (assignments: item_id -> (r1, r2), uncovered_regions: list[str])."""
    rng = random.Random(seed)
    assignments: dict[str, tuple[str, str]] = {}
    load = collections.Counter()
    pair_count = collections.Counter()
    task_count = {r: collections.Counter() for r in REVIEWERS}
    script_count = {r: collections.Counter() for r in REVIEWERS}

    def record(item: dict, pair: tuple[str, str]) -> None:
        assignments[item["id"]] = pair
        pair_count[pair] += 1
        for r in pair:
            load[r] += 1
            task_count[r][item["task"]] += 1
            script_count[r][item["script"]] += 1

    regional = [i for i in items if i["task"] == "regional"]
    general = [i for i in items if i["task"] != "regional"]
    uncovered: list[str] = []

    # --- regional items, region by region ---------------------------------
    by_region: dict[str, list[dict]] = collections.defaultdict(list)
    for item in regional:
        by_region[item["region"]].append(item)

    if reviewer_regions:
        region_owner = {region: r for r, region in reviewer_regions.items() if region in REGIONS}
        others_cycle = itertools.cycle(REVIEWERS)
        for region in REGIONS:
            region_items = sorted(by_region.get(region, []), key=lambda i: i["id"])
            if not region_items:
                continue
            owner = region_owner.get(region)
            if owner is None:
                uncovered.append(region)
                # Lightest pair, so load stays balanced; items stay DRAFT.
                pair = min(itertools.combinations(REVIEWERS, 2),
                           key=lambda p: (load[p[0]] + load[p[1]], pair_count[p], p))
            else:
                # One rotating "other" for the whole region, preferring the
                # currently lightest reviewer who is not the owner.
                other = min((r for r in REVIEWERS if r != owner),
                            key=lambda r: (load[r], r))
                pair = tuple(sorted((owner, other)))
            for item in region_items:
                record(item, pair)
    else:
        for region in REGIONS:
            pair = DEFAULT_REGION_PAIRS[region]
            for item in sorted(by_region.get(region, []), key=lambda i: i["id"]):
                record(item, pair)

    # --- general items: greedy balance ------------------------------------
    # Shuffle within task (seeded), then process tasks largest-first so the
    # big tasks spread evenly; small tasks fill the remaining gaps.
    by_task: dict[str, list[dict]] = collections.defaultdict(list)
    for item in general:
        by_task[item["task"]].append(item)
    ordered: list[dict] = []
    for task in sorted(by_task, key=lambda t: (-len(by_task[t]), t)):
        task_items = sorted(by_task[task], key=lambda i: i["id"])
        rng.shuffle(task_items)
        ordered.extend(task_items)

    pairs = list(itertools.combinations(REVIEWERS, 2))
    for item in ordered:
        def cost(pair: tuple[str, str]) -> tuple:
            a, b = pair
            return (
                max(load[a], load[b]),                 # keep totals even
                load[a] + load[b],
                task_count[a][item["task"]] + task_count[b][item["task"]],
                script_count[a][item["script"]] + script_count[b][item["script"]],
                pair_count[pair],                      # even kappa overlap
                pair,
            )
        record(item, min(pairs, key=cost))

    return assignments, uncovered


def expected_reference(item: dict) -> str:
    ref = item["reference"] if item["reference"] else "(open - no reference; judge the prompt)"
    note = (item.get("notes") or "").strip()
    return f"{ref} | Expected: {note}" if note else ref


def reviewer_rows(items: list[dict], assignments: dict, reviewer: str, seed: int) -> list[dict]:
    mine = [i for i in items if reviewer in assignments[i["id"]]]
    # Task blocks (easier to work through), shuffled within block, block
    # order rotated per reviewer so row order differs between reviewers.
    rng = random.Random(f"{seed}-{reviewer}")
    by_task: dict[str, list[dict]] = collections.defaultdict(list)
    for item in mine:
        by_task[item["task"]].append(item)
    tasks = sorted(by_task)
    k = REVIEWERS.index(reviewer)
    tasks = tasks[k:] + tasks[:k]
    rows = []
    for task in tasks:
        block = sorted(by_task[task], key=lambda i: i["id"])
        rng.shuffle(block)
        for item in block:
            rows.append({
                "item_id": item["id"],
                "task": item["task"],
                "prompt": item["prompt"],
                "expected_reference": expected_reference(item),
                "verdict": "",
                "corrected_text": "",
                "region_tag": item["region"],
                "register_tag": item["register"],
                "notes": "",
            })
    return rows


def write_csv(path: pathlib.Path, rows: list[dict], columns: list[str] = COLUMNS) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:  # BOM for Excel
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--items", type=pathlib.Path, default=DEFAULT_ITEMS)
    ap.add_argument("--out-dir", type=pathlib.Path, default=HERE)
    ap.add_argument("--seed", type=int, default=20261219)
    ap.add_argument("--regions", nargs="*", default=None, metavar="LETTER=REGION",
                    help="real reviewer regions, e.g. A=north B=fes C=casa_rabat D=east; "
                         "omit to use the default A/B vs C/D regional grouping")
    args = ap.parse_args(argv)

    reviewer_regions = None
    if args.regions:
        reviewer_regions = {}
        for spec in args.regions:
            letter, _, region = spec.partition("=")
            if letter not in REVIEWERS or region not in REGIONS + ["general"]:
                ap.error(f"bad --regions entry {spec!r}; letter in A-D, region in {REGIONS + ['general']}")
            reviewer_regions[letter] = region

    items = load_items(args.items)
    assignments, uncovered = assign(items, args.seed, reviewer_regions)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    total = 0
    for reviewer in REVIEWERS:
        rows = reviewer_rows(items, assignments, reviewer, args.seed)
        write_csv(args.out_dir / f"reviewer_{reviewer}.csv", rows)
        total += len(rows)
        by_task = collections.Counter(r["task"] for r in rows)
        print(f"reviewer_{reviewer}.csv: {len(rows)} items  tasks={dict(sorted(by_task.items()))}")

    manifest = [{
        "item_id": item["id"], "task": item["task"], "script": item["script"],
        "region": item["region"], "register": item["register"],
        "reviewer_1": assignments[item["id"]][0],
        "reviewer_2": assignments[item["id"]][1],
        "region_covered": "" if item["task"] != "regional" else (
            "unknown-map-letters-first" if reviewer_regions is None
            else ("no-UNCOVERED-stays-draft" if item["region"] in uncovered else "yes")),
    } for item in sorted(items, key=lambda i: i["id"])]
    write_csv(args.out_dir / "assignment_manifest.csv", manifest,
              columns=["item_id", "task", "script", "region", "register",
                       "reviewer_1", "reviewer_2", "region_covered"])

    pair_count = collections.Counter(assignments.values())
    print(f"items={len(items)} assignments={total} (expected {2 * len(items)})")
    print(f"reviewer pairs: {dict(sorted(pair_count.items()))}")
    if reviewer_regions is None:
        print("regional grouping: A+B -> north/east/fes, C+D -> casa_rabat/marrakech_agadir/hassaniya")
        print("ACTION: map letters to people by region (see README.md) or re-run with --regions")
    elif uncovered:
        print(f"UNCOVERED regions (no same-region reviewer, items stay DRAFT): {uncovered}")
    else:
        print("all regional items have a same-region reviewer")
    assert total == 2 * len(items), "assignment count mismatch"
    assert all(len(set(p)) == 2 for p in assignments.values())
    return 0


if __name__ == "__main__":
    sys.exit(main())
