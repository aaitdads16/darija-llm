#!/usr/bin/env python3
"""Build blind A/B judging sheets from two systems' outputs.

Implements eval/ANNOTATION.md section 4: outputs from two systems on the
same prompts are shown as A / B in randomised order, with NO model names
anywhere in the sheet a judge sees. The mapping (which side is which
system, and the randomisation seed) goes in a separate key file that
Aymane keeps and never sends to judges; unblinding happens only after
all judgements for the round are in.

Input: a JSONL file, one object per prompt:
    {"item_id": "...", "task": "...", "prompt": "...",
     "output_1": "...", "output_2": "..."}
The names of system 1 / system 2 are given with --system-1/--system-2
and are written ONLY to the key file.

Outputs (in --out-dir):
    blind_ab_judge_<LETTER>.csv   one per judge; send each judge only theirs
    blind_ab_key_DO_NOT_SEND.csv  pair_id -> system per side + seed; keep private

Assignment: every pair is judged by 2 judges by default (--judges-per-pair),
rotating across the judge letters so overlap for agreement is built in
(ANNOTATION.md section 5 asks for >= 2 judges on at least a 30% overlap
subsample; full double-judging is the default here because rounds are
small - lower it only if judge time forces it, and flag single-judged
pairs in reporting). Row order is shuffled per judge; A/B side is
randomised per pair (same side assignment for both judges of a pair, so
their preferences are directly comparable - order effects are handled by
the per-pair randomisation, and side is recorded in the key).

Example:
    python3 make_blind_ab.py --input outputs.jsonl \
        --system-1 candidate-v1 --system-2 base-model \
        --judges A B C D --seed 20261220 --out-dir blind-round-1/
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import pathlib
import random
import sys

JUDGE_COLUMNS = [
    "pair_id", "item_id", "task", "prompt", "output_A", "output_B",
    "preference_overall",           # A / B / tie
    "authenticity_A", "authenticity_B",   # 1-5, sounds like a real Moroccan
    "fidelity_A", "fidelity_B",           # 1-5, script/register/mix as asked
    "fluency_A", "fluency_B",             # 1-5, correctness
    "cultural_A", "cultural_B",           # 1-5, cultural appropriateness
    "notes",
]
KEY_COLUMNS = ["pair_id", "item_id", "side_A_system", "side_B_system",
               "judges", "seed"]


def write_csv(path: pathlib.Path, rows: list[dict], columns: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:  # BOM for Excel
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", required=True, type=pathlib.Path,
                    help="JSONL with item_id, task, prompt, output_1, output_2")
    ap.add_argument("--system-1", required=True, help="name of system 1 (key file only)")
    ap.add_argument("--system-2", required=True, help="name of system 2 (key file only)")
    ap.add_argument("--judges", nargs="+", default=["A", "B", "C", "D"])
    ap.add_argument("--judges-per-pair", type=int, default=2)
    ap.add_argument("--seed", type=int, required=True,
                    help="randomisation seed; recorded in the key file, keep it private until unblinding")
    ap.add_argument("--out-dir", required=True, type=pathlib.Path)
    args = ap.parse_args(argv)
    if not 1 <= args.judges_per_pair <= len(args.judges):
        ap.error("--judges-per-pair must be between 1 and the number of judges")

    records = [json.loads(line) for line in
               args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
    for rec in records:
        for field in ("item_id", "prompt", "output_1", "output_2"):
            if field not in rec:
                raise SystemExit(f"{args.input}: record missing {field}: {rec!r}")
    if len({r["item_id"] for r in records}) != len(records):
        raise SystemExit(f"{args.input}: duplicate item_id")

    rng = random.Random(args.seed)
    order = records[:]
    rng.shuffle(order)  # pair_id order reveals nothing about the input order

    judge_rows: dict[str, list[dict]] = {j: [] for j in args.judges}
    key_rows = []
    judge_combos = list(itertools.combinations(args.judges, args.judges_per_pair))
    # Exactly half (rounded down) of pairs flipped, so neither system is
    # systematically on side A in a small round.
    flips = [True] * (len(order) // 2) + [False] * (len(order) - len(order) // 2)
    rng.shuffle(flips)
    for idx, (rec, flip) in enumerate(zip(order, flips), start=1):
        pair_id = f"pair-{idx:04d}"
        side_a, side_b = ((rec["output_2"], rec["output_1"]) if flip
                          else (rec["output_1"], rec["output_2"]))
        judges = judge_combos[(idx - 1) % len(judge_combos)]
        for judge in judges:
            judge_rows[judge].append({
                "pair_id": pair_id, "item_id": rec["item_id"],
                "task": rec.get("task", ""), "prompt": rec["prompt"],
                "output_A": side_a, "output_B": side_b,
                "preference_overall": "", "authenticity_A": "", "authenticity_B": "",
                "fidelity_A": "", "fidelity_B": "", "fluency_A": "", "fluency_B": "",
                "cultural_A": "", "cultural_B": "", "notes": "",
            })
        key_rows.append({
            "pair_id": pair_id, "item_id": rec["item_id"],
            "side_A_system": args.system_2 if flip else args.system_1,
            "side_B_system": args.system_1 if flip else args.system_2,
            "judges": "+".join(judges), "seed": args.seed,
        })

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for judge in args.judges:
        rows = judge_rows[judge][:]
        random.Random(f"{args.seed}-{judge}").shuffle(rows)
        path = args.out_dir / f"blind_ab_judge_{judge}.csv"
        write_csv(path, rows, JUDGE_COLUMNS)
        print(f"{path}: {len(rows)} pairs")
    key_path = args.out_dir / "blind_ab_key_DO_NOT_SEND.csv"
    write_csv(key_path, key_rows, KEY_COLUMNS)
    print(f"{key_path}: {len(key_rows)} pairs - KEEP PRIVATE, never send to judges")
    a_is_1 = sum(1 for r in key_rows if r["side_A_system"] == args.system_1)
    print(f"side balance: A = system-1 in {a_is_1}/{len(key_rows)} pairs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
