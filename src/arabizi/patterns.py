"""Seed-pattern mining from extracted native sentences (v0).

Derives the code-switch / Arabizi patterns that docs/arabizi-construction.md
grounds synthesis prompts in -- FROM the extracted native data, never from
a frontier model's intuitions. Output: data/arabizi-pilot/patterns.json
(aggregate statistics only, no bulk text).

Patterns measured:
- switch structure: Latin run lengths inside Arabic-matrix sentences and
  Arabic run lengths inside Latin-matrix sentences (insertion size)
- switch position: sentence-initial / medial / final Latin runs
- FR vs EN share of code-switch evidence, per bucket
- Arabizi marker frequency (top forms actually attested in extraction)
- digit-letter density in native Arabizi (vs pilot canonical spelling)
- sentence length distribution per bucket
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import ARABIZI_MA, tokens  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EXTRACTED = ROOT / "data" / "raw" / "arabizi-v0" / "extracted.jsonl"
OUT = ROOT / "data" / "arabizi-pilot" / "patterns.json"
_AR = re.compile(r"^[؀-ۿݐ-ݿ]+$")
_LAT = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ]")


def runs(sent: str) -> list[tuple[str, int]]:
    seq = []
    for t in tokens(sent):
        kind = "ar" if _AR.match(t) else "lat" if _LAT.match(t) else "other"
        if kind == "other":
            continue
        if seq and seq[-1][0] == kind:
            seq[-1] = (kind, seq[-1][1] + 1)
        else:
            seq.append((kind, 1))
    return seq


def main():
    by_bucket = {}
    marker_freq = Counter()
    with open(EXTRACTED, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            b = by_bucket.setdefault(r["bucket"], {
                "n": 0, "lengths": [], "latin_runs": [], "arabic_runs": [],
                "switch_positions": Counter(), "fr": 0, "en": 0,
                "digit_letter_tokens": 0, "latin_tokens": 0,
                "sources": Counter(), "pools": Counter()})
            p = r["profile"]
            b["n"] += 1
            b["lengths"].append(p["n_tokens"])
            b["fr"] += p["fr_hits"]; b["en"] += p["en_hits"]
            b["digit_letter_tokens"] += p["digit_letter_tokens"]
            b["latin_tokens"] += p["n_latin"]
            b["sources"][r["source"]] += 1
            b["pools"][r["pool"]] += 1
            rs = runs(r["text"])
            for i, (kind, ln) in enumerate(rs):
                (b["latin_runs"] if kind == "lat"
                 else b["arabic_runs"]).append(ln)
                if kind == "lat" and len(rs) > 1:
                    pos = ("initial" if i == 0 else
                           "final" if i == len(rs) - 1 else "medial")
                    b["switch_positions"][pos] += 1
            if r["bucket"].startswith("arabizi"):
                for t in tokens(r["text"]):
                    tl = t.lower()
                    if tl in ARABIZI_MA:
                        marker_freq[tl] += 1

    def dist(xs):
        if not xs:
            return None
        c = Counter(min(x, 6) for x in xs)
        return {"mean": round(statistics.mean(xs), 2),
                "median": statistics.median(xs),
                "hist_1_2_3_4_5_6plus": [c.get(i, 0) for i in range(1, 7)]}

    out = {"run_date": date.today().isoformat(),
           "source": "data/raw/arabizi-v0/extracted.jsonl (hunt.py v0)",
           "buckets": {}, "arabizi_marker_top40": marker_freq.most_common(40)}
    for bucket, b in sorted(by_bucket.items()):
        out["buckets"][bucket] = {
            "n": b["n"], "sentence_len_tokens": dist(b["lengths"]),
            "latin_run_len": dist(b["latin_runs"]),
            "arabic_run_len": dist(b["arabic_runs"]),
            "latin_run_positions": dict(b["switch_positions"]),
            "fr_hits": b["fr"], "en_hits": b["en"],
            "fr_share_of_fr_en": round(b["fr"] / (b["fr"] + b["en"]), 3)
            if b["fr"] + b["en"] else None,
            "digit_letter_share_of_latin_tokens": round(
                b["digit_letter_tokens"] / b["latin_tokens"], 4)
            if b["latin_tokens"] else None,
            "sources": dict(b["sources"]), "pools": dict(b["pools"]),
        }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out, indent=1, ensure_ascii=False)[:6000])


if __name__ == "__main__":
    main()
