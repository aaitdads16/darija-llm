#!/usr/bin/env python3
"""Build the native spot-check pack for the Arabizi transliteration pilot.

Gate being measured (docs/arabizi-construction.md §4.3 step 4 and §7 item 2,
docs/data-program.md §6.3): a synthetic stratum ships only if native raters
say "yes, a Moroccan would actually write this" for >= 85% of it and
MSA-collapse errors are <= 5%.

Input : data/arabizi-pilot/pilot.jsonl     (500 rule-based Arabizi sentences)
        data/arabizi-pilot/excerpts.jsonl  (60 real web sentences; the 20 in
                                            Latin-script buckets are used as
                                            positive controls)
Output: data/spot-check/arabizi-pilot-v0/
          reviewer_A.csv .. reviewer_D.csv  -> send ONE to each rater
          key.csv                           -> NEVER send (maps row keys to items)
          manifest.json                     -> counts, hashes, design

Design (deterministic, seed 20261219):
  * every pilot item is rated blind by exactly 2 of the 4 raters, spread
    evenly over the 6 rater pairs (so Cohen's kappa exists for every pair);
  * raters see ONLY the Arabizi text: no Arabic source, no hint that it is
    machine-made. The question is naturalness, not transliteration fidelity;
  * 20 positive controls (real Latin-script sentences from the web, not
    machine-made) go to all 4 raters: they give the ceiling, i.e. how often
    raters say "yes" to text that IS real. The 85% gate is read against it;
  * 10 negative controls per rater (pilot sentences of >= 10 words with
    their words deterministically shuffled), each drawn from items that rater
    does not otherwise see: attention checks; a rater who says "yes" to them
    is flagged in scoring, not silently dropped;
  * rows are shuffled per rater so controls are not clustered.

Usage:  python3 src/spot_check/make_pack.py [--items N] [--out DIR]
No network, no third-party packages.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parents[2]
PILOT = ROOT / "data/arabizi-pilot/pilot.jsonl"
EXCERPTS = ROOT / "data/arabizi-pilot/excerpts.jsonl"
OUT = ROOT / "data/spot-check/arabizi-pilot-v0"

SEED = 20261219
RATERS = ("A", "B", "C", "D")
POSITIVE_BUCKETS = ("arabizi_native", "arabizi_code_switch")
NEG_PER_RATER = 10
NEG_MIN_WORDS = 10

RATINGS = ("yes", "borderline", "no")
ERROR_TAGS = ("spelling", "msa", "other_dialect", "word_choice", "grammar_order",
              "meaning_unclear", "other")
REVIEWER_COLUMNS = ("row", "key", "text", "rating", "error_tags",
                    "how_would_you_write_it", "notes")


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: pathlib.Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def opaque_key(*parts: str) -> str:
    return "k" + hashlib.sha256("|".join((str(SEED),) + parts).encode()).hexdigest()[:10]


def shuffle_words(text: str, rng: random.Random) -> str:
    words = text.split()
    original = list(words)
    for _ in range(20):
        rng.shuffle(words)
        # require most positions to move so the corruption is unmistakable
        if sum(a != b for a, b in zip(words, original)) >= 0.7 * len(words):
            break
    return " ".join(words)


def build(n_items: int | None, out: pathlib.Path) -> dict:
    rng = random.Random(SEED)
    pilot = read_jsonl(PILOT)
    pilot.sort(key=lambda r: r["pilot_id"])
    if n_items is not None:
        pilot = rng.sample(pilot, n_items)
        pilot.sort(key=lambda r: r["pilot_id"])
    excerpts = read_jsonl(EXCERPTS)
    positives = sorted((e for e in excerpts if e["bucket"] in POSITIVE_BUCKETS),
                       key=lambda e: e["sentence_id"])

    # --- pilot items -> rater pairs, balanced over the 6 pairs -------------
    pairs = list(itertools.combinations(RATERS, 2))
    order = list(range(len(pilot)))
    rng.shuffle(order)
    rows: dict[str, list[dict]] = {r: [] for r in RATERS}
    key_rows: list[dict] = []
    pair_of: dict[str, tuple[str, str]] = {}
    for slot, idx in enumerate(order):
        item = pilot[idx]
        pair = pairs[slot % len(pairs)]
        pair_of[item["pilot_id"]] = pair
        key = opaque_key("pilot", item["pilot_id"])
        for rater in pair:
            rows[rater].append({"key": key, "text": item["arabizi_pilot"]})
        key_rows.append({
            "key": key, "kind": "pilot", "item_id": item["pilot_id"],
            "raters": "+".join(pair), "source": item["source"],
            "domain": item["domain"],
            "n_words": len(item["arabizi_pilot"].split()),
            "digit_letter_share": round(_digit_share(item["arabizi_pilot"]), 4),
            "override_share": round(item["translit_stats"]["overrides"]
                                    / max(1, item["translit_stats"]["words_arabic"]), 4),
        })

    # --- positive controls: real Latin-script web text, all raters --------
    for exc in positives:
        key = opaque_key("pos", exc["sentence_id"])
        for rater in RATERS:
            rows[rater].append({"key": key, "text": exc["text"]})
        key_rows.append({"key": key, "kind": "positive_control",
                         "item_id": exc["sentence_id"], "raters": "+".join(RATERS),
                         "source": exc["source"], "domain": exc.get("domain", ""),
                         "n_words": len(exc["text"].split()),
                         "digit_letter_share": round(_digit_share(exc["text"]), 4),
                         "override_share": "", "bucket": exc["bucket"]})

    # --- negative controls: shuffled pilot items the rater does not see ---
    long_items = [p for p in pilot if len(p["arabizi_pilot"].split()) >= NEG_MIN_WORDS]
    for rater in RATERS:
        unseen = [p for p in long_items if rater not in pair_of[p["pilot_id"]]]
        for item in rng.sample(unseen, min(NEG_PER_RATER, len(unseen))):
            key = opaque_key("neg", rater, item["pilot_id"])
            rows[rater].append({"key": key, "text": shuffle_words(item["arabizi_pilot"], rng)})
            key_rows.append({"key": key, "kind": "negative_control",
                             "item_id": item["pilot_id"], "raters": rater,
                             "source": item["source"], "domain": item["domain"],
                             "n_words": len(item["arabizi_pilot"].split()),
                             "digit_letter_share": "", "override_share": ""})

    # --- write ---------------------------------------------------------------
    out.mkdir(parents=True, exist_ok=True)
    sheet_hashes = {}
    for rater in RATERS:
        sheet = rows[rater]
        rng.shuffle(sheet)
        path = out / f"reviewer_{rater}.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=REVIEWER_COLUMNS)
            writer.writeheader()
            for n, row in enumerate(sheet, 1):
                writer.writerow({"row": n, "key": row["key"], "text": row["text"],
                                 "rating": "", "error_tags": "",
                                 "how_would_you_write_it": "", "notes": ""})
        sheet_hashes[path.name] = sha256(path)

    key_cols = ("key", "kind", "item_id", "raters", "source", "domain", "n_words",
                "digit_letter_share", "override_share", "bucket")
    key_path = out / "key.csv"
    with key_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=key_cols, extrasaction="ignore")
        writer.writeheader()
        for row in sorted(key_rows, key=lambda r: (r["kind"], r["key"])):
            writer.writerow({c: row.get(c, "") for c in key_cols})

    counts = {r: {"rows": len(rows[r]),
                  "pilot": sum(1 for k in key_rows if k["kind"] == "pilot" and r in k["raters"]),
                  "positive_control": len(positives),
                  "negative_control": sum(1 for k in key_rows
                                          if k["kind"] == "negative_control" and k["raters"] == r)}
              for r in RATERS}
    manifest = {
        "pack": "arabizi-pilot-v0 native spot-check",
        "built_by": "src/spot_check/make_pack.py",
        "seed": SEED,
        "status": "NOT SENT. No ratings exist yet; nothing here is a result.",
        "inputs": {"pilot.jsonl": sha256(PILOT), "excerpts.jsonl": sha256(EXCERPTS)},
        "pilot_items": len(pilot),
        "ratings_per_pilot_item": 2,
        "pair_counts": {"+".join(p): sum(1 for v in pair_of.values() if v == p) for p in pairs},
        "positive_controls": len(positives),
        "negative_controls_per_rater": NEG_PER_RATER,
        "per_rater": counts,
        "allowed_ratings": RATINGS,
        "allowed_error_tags": ERROR_TAGS,
        "gate": {"yes_share_min": 0.85, "msa_share_max": 0.05,
                 "source": "docs/data-program.md §6.3; docs/arabizi-construction.md §4.3"},
        "outputs": {**sheet_hashes, "key.csv": sha256(key_path)},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    return manifest


def _digit_share(text: str) -> float:
    words = [w for w in text.split() if any(c.isalpha() for c in w)]
    if not words:
        return 0.0
    return sum(1 for w in words if any(c in "23456789" for c in w)) / len(words)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--items", type=int, default=None,
                    help="rate a random subset of N pilot items (default: all 500)")
    ap.add_argument("--out", type=pathlib.Path, default=OUT)
    args = ap.parse_args()
    manifest = build(args.items, args.out)
    print(json.dumps({k: manifest[k] for k in
                      ("pilot_items", "pair_counts", "positive_controls", "per_rater")}, indent=1))


if __name__ == "__main__":
    main()
