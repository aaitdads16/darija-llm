"""Transliteration pilot batch (Arabizi construction v0, deliverable 4).

Selects native Arabic-script Darija sentences extracted by hunt.py
(bucket=darija_arabic, candidate pool only -- no Wikipedia share-alike,
no arb_Latn_removed quarantine, no MSA control), transliterates each with
the deterministic rules in transliterate.py, and emits a SMALL labelled
pilot + quality stats. No GPU teacher, no frontier-model output.

Selection: 5-20 Arabic tokens, >=2 distinct strong Darija markers, 0 strong
MSA markers (enforced in hunt bucket), per-domain cap, seeded shuffle.
Label on every record: origin_type=synthetic_transliteration,
pool=pilot_unvalidated. NOT training data until native spot-check >=85%
(docs/arabizi-construction.md §5).

Outputs:
  data/arabizi-pilot/pilot.jsonl       the pilot batch (small, committable:
                                        native sentence + transliteration +
                                        provenance; ODC-By sources only)
  data/arabizi-pilot/pilot_stats.json  ambiguity / round-trip / coverage stats

Usage: .venv/bin/python src/arabizi/pilot.py [--n 500]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from transliterate import roundtrip_stats, transliterate  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EXTRACTED = ROOT / "data" / "raw" / "arabizi-v0" / "extracted.jsonl"
OUT = ROOT / "data" / "arabizi-pilot"
SEED = 20261219
PER_DOMAIN_CAP = 25


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=500)
    args = ap.parse_args()

    cands = []
    with open(EXTRACTED, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            p = r["profile"]
            if (r["bucket"] == "darija_arabic" and r["pool"] == "candidate"
                    and 5 <= p["n_arabic"] <= 20 and p["n_latin"] <= 2):
                cands.append(r)
    rng = random.Random(SEED)
    rng.shuffle(cands)
    picked, domain_n = [], Counter()
    for r in cands:
        d = r.get("domain") or "unknown"
        if domain_n[d] >= PER_DOMAIN_CAP:
            continue
        domain_n[d] += 1
        picked.append(r)
        if len(picked) >= args.n:
            break
    print(f"candidates {len(cands)} picked {len(picked)} "
          f"domains {len(domain_n)}")

    records, agg_tot = [], Counter()
    rt_tot = Counter()
    len_ratios, digit_density = [], []
    for r in picked:
        arabizi, agg = transliterate(r["text"])
        rt = roundtrip_stats(r["text"], arabizi)
        agg_tot.update(agg)
        rt_tot.update(rt)
        len_ratios.append(len(arabizi) / max(1, len(r["text"])))
        lat_words = re.findall(r"[A-Za-z0-9'’]+", arabizi)
        digit_density.append(
            sum(1 for w in lat_words if re.search(r"[37952]", w))
            / max(1, len(lat_words)))
        records.append({
            "pilot_id": r["sentence_id"],
            "arabic_script_native": r["text"],
            "arabizi_pilot": arabizi,
            "origin_type": "synthetic_transliteration",
            "pool": "pilot_unvalidated",
            "method": "rule_based_v0 (src/arabizi/transliterate.py)",
            "source": r["source"], "licence": r["licence"],
            "doc_id": r["doc_id"], "domain": r.get("domain"),
            "profile": r["profile"], "translit_stats": agg,
        })

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "pilot.jsonl", "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    words = agg_tot["words_arabic"]
    stats = {
        "run_date": date.today().isoformat(), "seed": SEED,
        "label": "PILOT ONLY -- pilot_unvalidated, not training data",
        "candidates_darija_arabic_candidate_pool": len(cands),
        "pilot_sentences": len(records),
        "pilot_domains": len(domain_n),
        "per_domain_cap": PER_DOMAIN_CAP,
        "arabic_words": words,
        "latin_passthrough_words": agg_tot["words_latin_passthrough"],
        "lexicon_override_words": agg_tot["overrides"],
        "lexicon_override_share": round(agg_tot["overrides"] / words, 4) if words else None,
        "ambiguous_letter_decisions": agg_tot["ambiguous_decisions"],
        "ambiguous_decisions_per_word": round(
            agg_tot["ambiguous_decisions"] / words, 3) if words else None,
        "epenthetic_vowel_insertions": agg_tot["epenthetic_vowels"],
        "epenthetic_per_word": round(
            agg_tot["epenthetic_vowels"] / words, 3) if words else None,
        "unknown_chars": agg_tot["unknown_chars"],
        "shadda_doublings": agg_tot["shadda"],
        "char_length_ratio_arabizi_over_arabic": {
            "mean": round(statistics.mean(len_ratios), 3),
            "median": round(statistics.median(len_ratios), 3)},
        "digit_letter_word_share": {
            "mean": round(statistics.mean(digit_density), 3),
            "median": round(statistics.median(digit_density), 3)},
        "roundtrip_rule_only_words": rt_tot["roundtrip_words_rule_only"],
        "roundtrip_exact_rate": round(
            rt_tot["roundtrip_exact"] / rt_tot["roundtrip_words_rule_only"], 4)
            if rt_tot["roundtrip_words_rule_only"] else None,
        "roundtrip_consonant_skeleton_rate": round(
            rt_tot["roundtrip_skeleton"] / rt_tot["roundtrip_words_rule_only"], 4)
            if rt_tot["roundtrip_words_rule_only"] else None,
        "interpretation": [
            "exact round-trip is expected LOW: short vowels/epenthesis are "
            "written in Arabizi, unwritten in Arabic script",
            "consonant-skeleton round-trip is the meaningful fidelity metric",
            "ambiguity rate = share of decisions where attested Arabizi "
            "spelling varies; canonical pilot spelling destroys that variance",
            "NO native-speaker validation yet: quality = unmeasured until "
            "the >=85% spot-check gate (docs/arabizi-construction.md)",
        ],
    }
    (OUT / "pilot_stats.json").write_text(
        json.dumps(stats, indent=1, ensure_ascii=False))
    print(json.dumps(stats, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
