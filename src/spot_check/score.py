#!/usr/bin/env python3
"""Score returned native spot-check sheets against the >= 85% gate.

Reads the filled reviewer_<X>.csv files plus key.csv written by
make_pack.py and reports:

  * completeness and invalid values per rater (nothing is guessed: blank or
    invalid ratings are counted and excluded, never imputed);
  * control checks per rater: "yes" share on positive controls (real text,
    the ceiling) and on negative controls (shuffled text, attention check);
    a rater with > 2 "yes" on negative controls is FLAGGED and the gate is
    reported both with and without them;
  * pilot results: share of ratings "yes" / "borderline" / "no", with a
    95% item-cluster bootstrap interval (each item has 2 ratings, so ratings
    are not independent); strict item-level share where BOTH raters said
    "yes", with a Wilson interval; MSA-collapse share (ratings tagged "msa");
    error-tag counts;
  * the same yes share per stratum: source, digit-letter density tercile,
    sentence length tercile;
  * Cohen's kappa per rater pair on the 3-way rating, with raw agreement
    and prevalence (kappa is unstable under skewed labels);
  * gate verdict: PASS if yes >= 85% and msa <= 5% on point estimates,
    marked "not conclusive" when the interval crosses a threshold; else FAIL.
  * panel spellings (how_would_you_write_it) collected into a separate file:
    native-written pairs for a learned transliterator. Their reuse terms are
    whatever each rater's agreement with Aymane says.

Usage:
  python3 src/spot_check/score.py data/spot-check/arabizi-pilot-v0/returned/reviewer_*.csv \
      [--key data/spot-check/arabizi-pilot-v0/key.csv] [--out DIR]
  python3 src/spot_check/score.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import collections
import itertools
import json
import math
import pathlib
import random
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from agreement import cohen_kappa  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
PACK = ROOT / "data/spot-check/arabizi-pilot-v0"
RATINGS = ("yes", "borderline", "no")
ERROR_TAGS = ("spelling", "msa", "other_dialect", "word_choice", "grammar_order",
              "meaning_unclear", "other")
YES_MIN, MSA_MAX = 0.85, 0.05
NEG_YES_FLAG = 2
BOOT = 2000
SEED = 20261219


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, mid - half), min(1.0, mid + half))


def cluster_bootstrap(per_item: list[list[float]], rng: random.Random) -> tuple[float, float] | None:
    """95% percentile CI for the pooled mean of ratings, resampling items."""
    per_item = [x for x in per_item if x]
    if not per_item:
        return None
    stats = []
    for _ in range(BOOT):
        draw = [per_item[rng.randrange(len(per_item))] for _ in per_item]
        stats.append(sum(map(sum, draw)) / sum(map(len, draw)))
    stats.sort()
    return (stats[int(0.025 * BOOT)], stats[int(0.975 * BOOT) - 1])


def read_key(path: pathlib.Path) -> dict[str, dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return {row["key"]: row for row in csv.DictReader(fh)}


def read_sheet(path: pathlib.Path, key: dict[str, dict]) -> tuple[str, list[dict], dict]:
    rater = path.stem.removeprefix("reviewer_")
    stats = collections.Counter()
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            k = (row.get("key") or "").strip()
            if k not in key:
                stats["unknown_key"] += 1
                continue
            rating = (row.get("rating") or "").strip().lower()
            tags_raw = [t.strip().lower() for t in (row.get("error_tags") or "").replace(",", ";").split(";")
                        if t.strip()]
            bad_tags = [t for t in tags_raw if t not in ERROR_TAGS]
            if not rating:
                stats["blank"] += 1
                continue
            if rating not in RATINGS:
                stats["invalid_rating"] += 1
                continue
            if bad_tags:
                stats["invalid_tag"] += 1
            stats["valid"] += 1
            rows.append({"rater": rater, "key": k, "rating": rating,
                         "tags": [t for t in tags_raw if t in ERROR_TAGS],
                         "rewrite": (row.get("how_would_you_write_it") or "").strip(),
                         "text": row.get("text", ""), **{f"k_{c}": v for c, v in key[k].items()}})
    return rater, rows, dict(stats)


def terciles(values: list[float]) -> tuple[float, float]:
    s = sorted(values)
    return s[len(s) // 3], s[(2 * len(s)) // 3]


def summarise(rows: list[dict], rng: random.Random) -> dict:
    by_item: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        by_item[r["key"]].append(r)
    n = len(rows)
    yes = sum(r["rating"] == "yes" for r in rows)
    msa = sum("msa" in r["tags"] for r in rows)
    full = [rs for rs in by_item.values() if len(rs) == 2]
    both_yes = sum(all(r["rating"] == "yes" for r in rs) for rs in full)
    out = {
        "n_ratings": n, "n_items": len(by_item),
        "share": {lab: (sum(r["rating"] == lab for r in rows) / n if n else None) for lab in RATINGS},
        "yes_ci95_cluster_bootstrap": cluster_bootstrap(
            [[float(r["rating"] == "yes") for r in rs] for rs in by_item.values()], rng),
        "msa_share": msa / n if n else None,
        "msa_ci95_cluster_bootstrap": cluster_bootstrap(
            [[float("msa" in r["tags"]) for r in rs] for rs in by_item.values()], rng),
        "items_with_2_ratings": len(full),
        "both_yes_share": both_yes / len(full) if full else None,
        "both_yes_ci95_wilson": wilson(both_yes, len(full)),
        "error_tags": dict(collections.Counter(t for r in rows for t in r["tags"]).most_common()),
    }
    out["yes"] = yes
    return out


def gate(summary: dict) -> dict:
    y, m = summary["share"]["yes"], summary["msa_share"]
    if y is None:
        return {"verdict": "NO DATA"}
    passed = y >= YES_MIN and m <= MSA_MAX
    ci_y, ci_m = summary["yes_ci95_cluster_bootstrap"], summary["msa_ci95_cluster_bootstrap"]
    conclusive = (ci_y[0] >= YES_MIN and ci_m[1] <= MSA_MAX) if passed else \
                 (ci_y[1] < YES_MIN or ci_m[0] > MSA_MAX)
    return {"verdict": ("PASS" if passed else "FAIL") + ("" if conclusive else " (not conclusive: 95% interval crosses a threshold)"),
            "yes_share": y, "yes_min": YES_MIN, "msa_share": m, "msa_max": MSA_MAX}


def analyse(files: list[pathlib.Path], key_path: pathlib.Path, seed: int = SEED) -> dict:
    rng = random.Random(seed)
    key = read_key(key_path)
    all_rows, completeness = [], {}
    for path in files:
        rater, rows, stats = read_sheet(path, key)
        expected = sum(1 for k in key.values() if rater in k["raters"].split("+"))
        stats["expected"] = expected
        completeness[rater] = stats
        all_rows.extend(rows)

    controls, flagged = {}, []
    for rater in sorted(completeness):
        mine = [r for r in all_rows if r["rater"] == rater]
        pos = [r for r in mine if r["k_kind"] == "positive_control"]
        neg = [r for r in mine if r["k_kind"] == "negative_control"]
        neg_yes = sum(r["rating"] == "yes" for r in neg)
        controls[rater] = {
            "positive_n": len(pos),
            "positive_yes_share": (sum(r["rating"] == "yes" for r in pos) / len(pos)) if pos else None,
            "negative_n": len(neg), "negative_yes": neg_yes,
            "flagged": neg_yes > NEG_YES_FLAG,
        }
        if neg_yes > NEG_YES_FLAG:
            flagged.append(rater)

    pilot = [r for r in all_rows if r["k_kind"] == "pilot"]
    pos_all = [r for r in all_rows if r["k_kind"] == "positive_control"]
    result = {"completeness": completeness, "controls": controls, "flagged_raters": flagged}
    result["pilot"] = summarise(pilot, rng)
    result["positive_controls_pooled"] = summarise(pos_all, rng)
    result["gate"] = gate(result["pilot"])
    if flagged:
        kept = [r for r in pilot if r["rater"] not in flagged]
        result["pilot_without_flagged"] = summarise(kept, rng)
        result["gate_without_flagged"] = gate(result["pilot_without_flagged"])

    # strata
    def yes_by(fn) -> dict:
        groups = collections.defaultdict(list)
        for r in pilot:
            groups[fn(r)].append(r)
        return {g: {"n_ratings": len(rs), "yes_share": sum(r["rating"] == "yes" for r in rs) / len(rs),
                    "msa_share": sum("msa" in r["tags"] for r in rs) / len(rs)}
                for g, rs in sorted(groups.items())}

    strata = {"source": yes_by(lambda r: r["k_source"])}
    if pilot:
        d_lo, d_hi = terciles([float(r["k_digit_letter_share"]) for r in pilot])
        w_lo, w_hi = terciles([int(r["k_n_words"]) for r in pilot])
        strata["digit_letter_share"] = yes_by(lambda r: _band(float(r["k_digit_letter_share"]), d_lo, d_hi))
        strata["n_words"] = yes_by(lambda r: _band(int(r["k_n_words"]), w_lo, w_hi))
        strata["cuts"] = {"digit_letter_share": [d_lo, d_hi], "n_words": [w_lo, w_hi]}
    result["strata"] = strata

    # agreement on pilot items
    by_item = collections.defaultdict(dict)
    for r in pilot:
        by_item[r["key"]][r["rater"]] = r["rating"]
    agreement = {}
    for a, b in itertools.combinations(sorted(completeness), 2):
        pairs = [(v[a], v[b]) for v in by_item.values() if a in v and b in v]
        if pairs:
            agreement[f"{a}+{b}"] = cohen_kappa(pairs)
    result["agreement"] = agreement
    result["_rewrites"] = [{"key": r["key"], "rater": r["rater"], "kind": r["k_kind"],
                            "item_id": r["k_item_id"], "shown": r["text"], "rater_spelling": r["rewrite"]}
                           for r in all_rows if r["rewrite"]]
    return result


def _band(x: float, lo: float, hi: float) -> str:
    return "low" if x < lo else ("high" if x >= hi else "mid")


def pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def ci(c) -> str:
    return "n/a" if c is None else f"{100 * c[0]:.1f}–{100 * c[1]:.1f}%"


def report(res: dict, title: str) -> str:
    p, g = res["pilot"], res["gate"]
    L = [f"# {title}", "",
         f"**Gate verdict: {g['verdict']}** — yes {pct(g.get('yes_share'))} (needs ≥ {pct(YES_MIN)}), "
         f"MSA-collapse {pct(g.get('msa_share'))} (needs ≤ {pct(MSA_MAX)}).", ""]
    if res["flagged_raters"]:
        g2 = res["gate_without_flagged"]
        L += [f"Raters flagged by negative controls: {', '.join(res['flagged_raters'])}. "
              f"Without them: **{g2['verdict']}**, yes {pct(g2['yes_share'])}, MSA {pct(g2['msa_share'])}.", ""]
    L += ["## Pilot (machine-transliterated Arabizi)", "",
          f"- Ratings: {p['n_ratings']} on {p['n_items']} items ({p['items_with_2_ratings']} with both ratings).",
          f"- yes / borderline / no: {pct(p['share']['yes'])} / {pct(p['share']['borderline'])} / {pct(p['share']['no'])}; "
          f"yes 95% CI {ci(p['yes_ci95_cluster_bootstrap'])} (item-cluster bootstrap).",
          f"- Both raters yes: {pct(p['both_yes_share'])} (Wilson {ci(p['both_yes_ci95_wilson'])}).",
          f"- MSA-collapse: {pct(p['msa_share'])} (CI {ci(p['msa_ci95_cluster_bootstrap'])}).",
          f"- Error tags: {p['error_tags'] or 'none'}.", "",
          "## Controls", "",
          f"Positive controls (real web Arabizi, ceiling): yes {pct(res['positive_controls_pooled']['share']['yes'])} "
          f"over {res['positive_controls_pooled']['n_ratings']} ratings.", "",
          "| Rater | expected | valid | blank | invalid | pos. yes | neg. yes | flagged |",
          "|---|---:|---:|---:|---:|---:|---:|---|"]
    for r, c in res["controls"].items():
        s = res["completeness"][r]
        L.append(f"| {r} | {s['expected']} | {s.get('valid', 0)} | {s.get('blank', 0)} | "
                 f"{s.get('invalid_rating', 0)} | {pct(c['positive_yes_share'])} | "
                 f"{c['negative_yes']}/{c['negative_n']} | {'YES' if c['flagged'] else ''} |")
    L += ["", "## Strata (pilot, yes share)", ""]
    for name, groups in res["strata"].items():
        if name == "cuts":
            continue
        L.append(f"- **{name}**: " + "; ".join(f"{g} {pct(v['yes_share'])} (n={v['n_ratings']})"
                                               for g, v in groups.items()))
    if "cuts" in res["strata"]:
        L.append(f"- tercile cuts: {res['strata']['cuts']}")
    L += ["", "## Agreement (pilot items, 3-way rating)", "",
          "| Pair | n | raw agreement | Cohen's κ |", "|---|---:|---:|---:|"]
    for pair, k in res["agreement"].items():
        kap = "n/a" if k["kappa"] is None else f"{k['kappa']:.2f}"
        L.append(f"| {pair} | {k['n']} | {pct(k['raw_agreement'])} | {kap} |")
    L += ["", f"Panel spellings collected: {res['panel_spellings_collected']} (see rater_spellings.jsonl).", ""]
    return "\n".join(L)


def write_outputs(res: dict, out: pathlib.Path, title: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    rewrites = res.pop("_rewrites")
    res["panel_spellings_collected"] = len(rewrites)
    (out / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "REPORT.md").write_text(report(res, title), encoding="utf-8")
    with (out / "rater_spellings.jsonl").open("w", encoding="utf-8") as fh:
        for r in rewrites:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def self_test() -> None:
    """Fill sheets with SIMULATED ratings and check the pipeline end to end."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("make_pack", pathlib.Path(__file__).with_name("make_pack.py"))
    mp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mp)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        mp.build(None, tmp)
        key = read_key(tmp / "key.csv")
        rng = random.Random(1)
        files = []
        for rater in "ABCD":
            src = tmp / f"reviewer_{rater}.csv"
            with src.open(encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            for i, row in enumerate(rows):
                kind = key[row["key"]]["kind"]
                if rater == "D" and i == 0:
                    continue  # leave one blank
                if kind == "negative_control":
                    row["rating"] = "yes" if rater == "C" else "no"  # C fails attention checks
                elif kind == "positive_control":
                    row["rating"] = "yes" if rng.random() < 0.95 else "borderline"
                else:
                    row["rating"] = rng.choices(RATINGS, [0.7, 0.2, 0.1])[0]
                    if row["rating"] != "yes":
                        row["error_tags"] = rng.choice(["spelling", "msa;spelling", "word_choice"])
                        row["how_would_you_write_it"] = row["text"].lower()
            with src.open("w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
            files.append(src)
        res = analyse(files, tmp / "key.csv")
        assert res["completeness"]["D"]["blank"] == 1, res["completeness"]
        assert res["flagged_raters"] == ["C"], res["flagged_raters"]
        assert res["pilot"]["items_with_2_ratings"] >= 499
        assert res["gate"]["verdict"].startswith("FAIL"), res["gate"]
        assert 0.6 < res["pilot"]["share"]["yes"] < 0.8
        assert set(res["agreement"]) == {"A+B", "A+C", "A+D", "B+C", "B+D", "C+D"}
        write_outputs(res, tmp / "scored", "SELF-TEST (simulated ratings)")
        assert (tmp / "scored" / "REPORT.md").read_text(encoding="utf-8").startswith("# SELF-TEST")
    print("self-test OK (simulated ratings only; no real results)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sheets", nargs="*", type=pathlib.Path)
    ap.add_argument("--key", type=pathlib.Path, default=PACK / "key.csv")
    ap.add_argument("--out", type=pathlib.Path, default=PACK / "scored")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.sheets:
        ap.error("give the returned reviewer_<X>.csv files")
    res = analyse(args.sheets, args.key)
    write_outputs(res, args.out, "Arabizi pilot v0 — native spot-check results")
    print((args.out / "REPORT.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
