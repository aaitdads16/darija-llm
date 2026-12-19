"""Tier A native seed build (Phase 2, Track 2): scale the audit v0
MSA-leakage lexicon filter + classifier v0 over FineWeb-2 ary_Arab.

Pipeline (data-program §5 order):
  lexicon filter v0 (unchanged thresholds) -> classifier v0 filter stage
  (core = lexicon `darija` AND clf p >= chosen threshold)
  -> exact + MinHash-LSH dedup -> PII scrub v0
  -> eval decontamination (8-gram vs eval/items/seed_v0.jsonl ONLY;
     external eval sets unchecked -- see docs/tier-a-seed.md gate)

Classifier is also scored on `mixed`/`low_signal` docs (rescue pool,
stored separately, NOT in core) and on every 50th `msa` doc
(false-positive rate estimate at scale).

Sources: FineWeb-2 ary_Arab only (ODC-By 1.0, pinned revision).
No NC/gated data, no social scraping, no ChatGPT/Claude outputs anywhere
in data or selection (data-program §4, §6.1).

Outputs:
  data/raw/tier-a/tier_a_core.jsonl.gz       (gitignored corpus text)
  data/raw/tier-a/tier_a_extension.jsonl.gz  (lexicon-only + rescue, gitignored)
  data/tier-a/manifest.json                  (build record + file hashes)
  data/tier-a/stats.json                     (all reported statistics)
  data/tier-a/provenance.jsonl               (per-doc records, schema v0, no text)

Pool label is `quarantine`, not `train`: native-speaker precision of the
filter stack is unmeasured (audit v0 §6 gate) and external eval
decontamination is pending. Promotion criteria in docs/tier-a-seed.md.

Usage:
  .venv/bin/python src/tier_a/build_tier_a.py [--stride 1] [--workers 4]
  --stride 2 processes every 2nd row group (stratified half) if the full
  file is not yet downloaded / time-boxed; stats then carry the sampling
  fraction and extrapolations are labelled as such.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import pickle
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_audit"))
from common import (ARY_URL, CITY_MENTIONS, FINEWEB2_SHA, OUT, RAW, ROOT,  # noqa: E402
                    SEED, TOK_PER_WORD, clf_preprocess, domain_of, fast_score,
                    pii_scrub)
import lexicon as L  # noqa: E402

PARQUET = RAW / "fineweb2_ary_Arab_train.parquet"
COLUMNS = ["text", "id", "dump", "url", "language_score",
           "minhash_cluster_size", "wordlist_ratio"]
RETRIEVED = "2026-12-19"

_clf = None
_thr = None
_pf = None
_remote = False


def _init_worker(remote=False):
    global _clf, _thr, _pf, _remote
    _remote = remote
    with open(RAW / "classifier_v0.pkl", "rb") as f:
        blob = pickle.load(f)
    _clf, _thr = blob["pipeline"], blob["threshold"]
    if remote:
        from remote_parquet import open_parquet
        _pf, _reader = open_parquet(ARY_URL)


def process_group(g: int) -> dict:
    if _remote:
        pf = _pf
    else:
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(PARQUET)
    rows = pf.read_row_group(g, columns=COLUMNS).to_pylist()
    agg = {"group": g, "docs": len(rows), "words": 0,
           "class_docs": Counter(), "class_words": Counter(),
           "msa_sample_n": 0, "msa_sample_clf_pos": 0,
           "candidates": []}
    scored = []
    for i, r in enumerate(rows):
        s = fast_score(r["text"])
        cls = L.classify(s)
        agg["words"] += s["n_words_ws"]
        agg["class_docs"][cls] += 1
        agg["class_words"][cls] += s["n_words_ws"]
        scored.append((r, s, cls, i))
    # Classifier stage: all non-msa + every 50th msa (FP-rate estimate).
    to_score = [(r, s, cls) for r, s, cls, i in scored
                if cls != "msa" or i % 50 == 0]
    if to_score:
        probs = _clf.predict_proba([r["text"] for r, _, _ in to_score])[:, 1]
    else:
        probs = []
    for (r, s, cls), p in zip(to_score, probs):
        p = float(p)
        if cls == "msa":
            agg["msa_sample_n"] += 1
            agg["msa_sample_clf_pos"] += int(p >= _thr)
            continue
        if cls == "darija" and p >= _thr:
            bucket = "core"
        elif cls == "darija":
            bucket = "lexicon_only"
        elif cls in ("mixed", "low_signal") and p >= _thr:
            bucket = "rescue"
        else:
            continue
        latin = L.latin_profile(s["latin_tokens"])
        agg["candidates"].append({
            "bucket": bucket, "id": r["id"], "text": r["text"],
            "url": r.get("url"), "dump": r.get("dump"),
            "language_score": r.get("language_score"),
            "minhash_cluster_size": r.get("minhash_cluster_size"),
            "lex_class": cls, "clf_p": round(p, 4),
            "darija_per100": s["darija_per100"],
            "msa_per100": s["msa_per100"],
            "darija_distinct_strong": s["darija_distinct_strong"],
            "n_words_ws": s["n_words_ws"],
            "n_arabic_tokens": s["n_arabic_tokens"],
            "n_latin_tokens": s["n_latin_tokens"],
            **latin, "_row_group": g,
        })
    agg["class_docs"] = dict(agg["class_docs"])
    agg["class_words"] = dict(agg["class_words"])
    return agg


# ---------------------------------------------------------------- dedup ----
def shingle_hashes(text: str) -> set[int]:
    toks = [L.normalise_token(t) for t in L.tokenise(text)
            if L._ARABIC_RE.match(t) or L._LATIN_RE.match(t)]
    if len(toks) < 5:
        grams = [" ".join(toks)] if toks else []
    else:
        grams = [" ".join(toks[i:i + 5]) for i in range(len(toks) - 4)]
    return {int.from_bytes(hashlib.blake2b(g.encode(), digest_size=8).digest(),
                           "little") for g in grams}


def dedup(docs: list[dict]) -> tuple[list[dict], dict]:
    """Exact normalised-hash + MinHash LSH (64 perms, 16 bands x 4),
    candidate pairs verified at Jaccard >= 0.8 on 5-gram shingle sets."""
    import numpy as np
    n0 = len(docs)
    # exact
    seen, exact_dropped, kept = {}, 0, []
    for d in docs:
        h = hashlib.sha256(clf_preprocess(d["text"]).encode()).hexdigest()
        d["_norm_sha256"] = h
        if h in seen:
            exact_dropped += 1
            seen[h]["_exact_cluster_size"] = seen[h].get("_exact_cluster_size", 1) + 1
        else:
            seen[h] = d
            kept.append(d)
    docs = kept
    # minhash signatures
    rng = np.random.RandomState(SEED)
    a = rng.randint(1, 2**63, size=64, dtype=np.uint64) | np.uint64(1)
    b = rng.randint(0, 2**63, size=64, dtype=np.uint64)
    shingles, sigs = [], []
    for d in docs:
        sh = shingle_hashes(d["text"])
        shingles.append(sh)
        if sh:
            x = np.fromiter(sh, dtype=np.uint64, count=len(sh))
            sigs.append((a[:, None] * x[None, :] + b[:, None]).min(axis=1))
        else:
            sigs.append(np.full(64, 2**64 - 1, dtype=np.uint64))
    bands: dict[tuple, list[int]] = defaultdict(list)
    for i, sig in enumerate(sigs):
        for band in range(16):
            bands[(band, sig[band * 4:(band + 1) * 4].tobytes())].append(i)
    parent = list(range(len(docs)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    cand_pairs, verified = set(), 0
    for members in bands.values():
        if len(members) < 2 or len(members) > 200:
            continue
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                cand_pairs.add((members[i], members[j]))
    for i, j in cand_pairs:
        si, sj = shingles[i], shingles[j]
        if not si or not sj:
            continue
        jac = len(si & sj) / len(si | sj)
        if jac >= 0.8:
            verified += 1
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[ri] = rj
    clusters: dict[int, list[int]] = defaultdict(list)
    for i in range(len(docs)):
        clusters[find(i)].append(i)
    out, near_dropped, multi = [], 0, 0
    for members in clusters.values():
        # representative: highest clf_p, then longest
        rep = max(members, key=lambda i: (docs[i]["clf_p"], docs[i]["n_words_ws"]))
        d = docs[rep]
        d["_dedup_cluster_size"] = len(members) + d.get("_exact_cluster_size", 1) - 1
        if len(members) > 1:
            multi += 1
            near_dropped += len(members) - 1
        out.append(d)
    info = {"input_docs": n0, "exact_duplicates_dropped": exact_dropped,
            "minhash_candidate_pairs": len(cand_pairs),
            "near_dup_pairs_verified_jaccard_ge_0.8": verified,
            "near_duplicates_dropped": near_dropped,
            "multi_doc_clusters": multi, "output_docs": len(out),
            "dedup_rate": round(1 - len(out) / n0, 5) if n0 else 0}
    return out, info


# --------------------------------------------------------- contamination ----
def _decontam_tokens(text: str) -> list[str]:
    # punctuation-insensitive: token regex on folded, lowercased text
    return L._TOKEN_RE.findall(clf_preprocess(text).lower())


def eval_ngrams(n=8) -> set[str]:
    grams = set()
    path = ROOT / "eval" / "items" / "seed_v0.jsonl"
    for line in open(path, encoding="utf-8"):
        item = json.loads(line)
        for field in ("prompt", "reference"):
            toks = _decontam_tokens(item.get(field) or "")
            for i in range(len(toks) - n + 1):
                grams.add(" ".join(toks[i:i + n]))
    return grams


def overlaps_eval(text: str, grams: set[str], n=8) -> bool:
    if "DARIJA-EVAL-CANARY" in text:
        return True
    toks = _decontam_tokens(text)
    return any(" ".join(toks[i:i + n]) in grams for i in range(len(toks) - n + 1))


# ----------------------------------------------------------------- stats ----
def pct(sorted_vals, q):
    if not sorted_vals:
        return None
    return sorted_vals[min(len(sorted_vals) - 1, int(q * len(sorted_vals)))]


def core_stats(core: list[dict]) -> dict:
    words = sorted(d["n_words_ws"] for d in core)
    total_words = sum(words)
    domains = Counter(domain_of(d["url"]) for d in core)
    top_domains = domains.most_common(15)
    dumps = Counter((d["dump"] or "")[:13] for d in core)
    years = Counter()
    for d in core:
        m = re.search(r"(20\d\d)", d["dump"] or "")
        years[m.group(1) if m else "unknown"] += 1
    latin_share = [d["n_latin_tokens"] / max(1, d["n_arabic_tokens"] + d["n_latin_tokens"])
                   for d in core]
    fr_cs = sum(1 for d in core if d["latin_fr"] >= 3
                and d["latin_fr"] / max(1, d["n_arabic_tokens"]) >= 0.02)
    en_cs = sum(1 for d in core if d["latin_en"] >= 3
                and d["latin_en"] / max(1, d["n_arabic_tokens"]) >= 0.02)
    arabizi = sum(1 for d in core if d["latin_arabizi"] >= 3)
    density_bands = Counter()
    for d in core:
        v = d["darija_per100"]
        band = ("2-3" if v < 3 else "3-5" if v < 5 else "5-8" if v < 8
                else "8-12" if v < 12 else "12+")
        density_bands[band] += 1
    city_docs, city_words = Counter(), Counter()
    city_any = 0
    city_token_names = {zone: [[L.normalise_token(t) for t in L.tokenise(n)]
                               for n in names]
                        for zone, names in CITY_MENTIONS.items()}
    for d in core:
        toks = [L.normalise_token(t) for t in L.tokenise(d["text"])]
        tokset = set(toks)
        for zone, name_toks in city_token_names.items():
            hit = False
            for nt in name_toks:
                if len(nt) == 1 and nt[0] in tokset:
                    hit = True
                    break
                if len(nt) > 1 and any(toks[i:i + len(nt)] == nt
                                       for i in range(len(toks) - len(nt) + 1)):
                    hit = True
                    break
            if hit:
                city_docs[zone] += 1
                city_words[zone] += d["n_words_ws"]
                d["_city_hit"] = True
        city_any += bool(d.pop("_city_hit", False))
    domain_words = Counter()
    for d in core:
        domain_words[domain_of(d["url"])] += d["n_words_ws"]
    ls = sorted(d["language_score"] for d in core
                if isinstance(d["language_score"], (int, float)))
    return {
        "docs": len(core), "words_ws": total_words,
        "tokens_est_range": [int(total_words * TOK_PER_WORD[0]),
                             int(total_words * TOK_PER_WORD[1])],
        "tokens_method": ("words (whitespace) x [1.274, 2.307] tok/word "
                          "(docs/landscape.md fertility range; estimate only)"),
        "doc_words": {"mean": round(total_words / max(1, len(core)), 1),
                      "median": pct(words, 0.5), "p90": pct(words, 0.9),
                      "p99": pct(words, 0.99), "max": words[-1] if words else None},
        "domains": {"unique": len(domains),
                    "top15": [{"domain": d, "docs": n,
                               "doc_share": round(n / len(core), 4)}
                              for d, n in top_domains],
                    "top2_share": round(sum(n for _, n in top_domains[:2]) / len(core), 4),
                    "top10_share": round(sum(n for _, n in top_domains[:10]) / len(core), 4),
                    "ma_tld_doc_share": round(
                        sum(n for d, n in domains.items() if d.endswith(".ma")) / len(core), 4),
                    "top_by_words": [{"domain": d, "words": w,
                                      "word_share": round(w / total_words, 4)}
                                     for d, w in domain_words.most_common(10)],
                    "wikipedia_docs": sum(n for d, n in domains.items()
                                          if "wikipedia.org" in d),
                    "wikipedia_words": sum(w for d, w in domain_words.items()
                                           if "wikipedia.org" in d)},
        "dump_years_docs": dict(sorted(years.items())),
        "script": {"mean_arabic_token_share": round(1 - sum(latin_share) / len(core), 4),
                   "docs_latin_share_ge_5pct": sum(1 for x in latin_share if x >= 0.05),
                   "fr_codeswitch_docs": fr_cs,
                   "fr_codeswitch_share": round(fr_cs / len(core), 4),
                   "en_codeswitch_docs": en_cs,
                   "arabizi_present_docs": arabizi},
        "register_density_bands_darija_per100": dict(sorted(density_bands.items())),
        "glotlid_language_score": {"median": round(pct(ls, 0.5), 3) if ls else None,
                                   "p10": round(pct(ls, 0.1), 3) if ls else None},
        "region_proxy_city_mentions": {
            "note": "name mentions in text; NOT author region (unknown for web data)",
            "docs_mentioning": dict(city_docs),
            "words_in_mentioning_docs": dict(city_words),
            "docs_mentioning_any": city_any},
    }


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--remote", action="store_true",
                    help="range-read row groups from HF instead of local parquet")
    args = ap.parse_args()
    t0 = time.time()
    if args.remote:
        from remote_parquet import open_parquet
        pf, _reader = open_parquet(ARY_URL)
    else:
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(PARQUET)
    total_groups, total_rows = pf.metadata.num_row_groups, pf.metadata.num_rows
    groups = list(range(args.offset, total_groups, args.stride))
    print(f"parquet: {total_rows} rows, {total_groups} groups; "
          f"processing {len(groups)} groups (stride={args.stride})", flush=True)
    with open(RAW / "classifier_v0.pkl", "rb") as f:
        thr = pickle.load(f)["threshold"]
    print("classifier threshold:", thr, flush=True)

    agg_docs = agg_words = 0
    class_docs, class_words = Counter(), Counter()
    msa_n = msa_pos = 0
    buckets: dict[str, list[dict]] = defaultdict(list)
    with ProcessPoolExecutor(max_workers=args.workers,
                             initializer=_init_worker, initargs=(args.remote,)) as ex:
        for k, agg in enumerate(ex.map(process_group, groups, chunksize=4)):
            agg_docs += agg["docs"]
            agg_words += agg["words"]
            class_docs.update(agg["class_docs"])
            class_words.update(agg["class_words"])
            msa_n += agg["msa_sample_n"]
            msa_pos += agg["msa_sample_clf_pos"]
            for c in agg["candidates"]:
                buckets[c.pop("bucket")].append(c)
            if (k + 1) % 100 == 0:
                print(f"{k+1}/{len(groups)} groups, {agg_docs} docs, "
                      f"core cand={len(buckets['core'])}, {time.time()-t0:.0f}s",
                      flush=True)
    print(f"scan done: {agg_docs} docs in {time.time()-t0:.0f}s; "
          f"classes={dict(class_docs)}; buckets="
          f"{ {k: len(v) for k, v in buckets.items()} }", flush=True)

    core, dedup_info = dedup(buckets["core"])
    print("dedup:", dedup_info, flush=True)

    grams = eval_ngrams()
    kept, contam_dropped, pii_docs, pii_email, pii_phone = [], 0, 0, 0, 0
    for d in core:
        if overlaps_eval(d["text"], grams):
            contam_dropped += 1
            continue
        text, ne, np_ = pii_scrub(d["text"])
        if ne or np_:
            pii_docs += 1
            pii_email += ne
            pii_phone += np_
        d["text"] = text
        d["n_words_ws"] = len(text.split())
        kept.append(d)
    core = kept
    print(f"contamination dropped={contam_dropped}, pii docs={pii_docs} "
          f"(emails={pii_email}, phones={pii_phone})", flush=True)

    stats_core = core_stats(core)
    ext_stats = {}
    for name in ("lexicon_only", "rescue"):
        docs = buckets.get(name, [])
        w = sum(d["n_words_ws"] for d in docs)
        ext_stats[name] = {"docs": len(docs), "words_ws": w,
                           "tokens_est_range": [int(w * TOK_PER_WORD[0]),
                                                int(w * TOK_PER_WORD[1])],
                           "in_core": False}
    sampling_frac = len(groups) / total_groups
    stats = {
        "build": {"date": RETRIEVED, "seed": SEED, "stride": args.stride,
                  "offset": args.offset, "row_groups_processed": len(groups),
                  "row_groups_total": total_groups,
                  "sampling_fraction": round(sampling_frac, 4),
                  "docs_processed": agg_docs, "words_processed": agg_words,
                  "classifier_threshold": thr,
                  "scan_seconds": round(time.time() - t0)},
        "lexicon_classes": {
            cls: {"docs": class_docs.get(cls, 0),
                  "doc_share": round(class_docs.get(cls, 0) / agg_docs, 5),
                  "words": class_words.get(cls, 0),
                  "word_share": round(class_words.get(cls, 0) / agg_words, 5)}
            for cls in ("darija", "msa", "mixed", "low_signal", "short")},
        "classifier_stage": {
            "core_lexicon_darija_and_clf_pos": dedup_info["input_docs"],
            "lexicon_only_clf_neg": ext_stats["lexicon_only"]["docs"],
            "rescue_mixed_lowsignal_clf_pos": ext_stats["rescue"]["docs"],
            "msa_sample_scored": msa_n,
            "msa_sample_clf_pos": msa_pos,
            "msa_sample_clf_pos_rate": round(msa_pos / msa_n, 5) if msa_n else None,
            "note": ("msa sample = every 50th lexicon-msa doc; clf_pos there "
                     "is a silver false-positive proxy, not native judgement")},
        "dedup": dedup_info,
        "decontamination": {"method": "word 8-gram overlap + canary vs "
                                      "eval/items/seed_v0.jsonl only",
                            "eval_ngrams": len(grams),
                            "docs_dropped": contam_dropped,
                            "external_eval_sets_checked": False},
        "pii_scrub_v0": {"docs_modified": pii_docs, "emails_redacted": pii_email,
                         "phones_redacted": pii_phone},
        "core": stats_core,
        "extension_not_in_core": ext_stats,
        "extrapolation_full_file": (
            None if sampling_frac >= 0.999 else {
                "note": "linear extrapolation by sampling fraction; estimate only",
                "core_docs_est": int(len(core) / sampling_frac),
                "core_words_est": int(stats_core["words_ws"] / sampling_frac)}),
    }

    # ---- write corpus (gitignored) + provenance + manifest/stats ----
    OUT.mkdir(parents=True, exist_ok=True)
    core_path = RAW / "tier_a_core.jsonl.gz"
    with gzip.open(core_path, "wt", encoding="utf-8") as f:
        for d in core:
            f.write(json.dumps({k: v for k, v in d.items()
                                if not k.startswith("_norm")},
                               ensure_ascii=False) + "\n")
    ext_path = RAW / "tier_a_extension.jsonl.gz"
    with gzip.open(ext_path, "wt", encoding="utf-8") as f:
        for name in ("lexicon_only", "rescue"):
            for d in buckets.get(name, []):
                f.write(json.dumps({"bucket": name, **d},
                                   ensure_ascii=False) + "\n")

    prov_path = OUT / "provenance.jsonl"
    with open(prov_path, "w", encoding="utf-8") as f:
        for d in core:
            latin_share = d["n_latin_tokens"] / max(
                1, d["n_arabic_tokens"] + d["n_latin_tokens"])
            fr_cs = d["latin_fr"] >= 3 and \
                d["latin_fr"] / max(1, d["n_arabic_tokens"]) >= 0.02
            rec = {
                "example_id": f"HuggingFaceFW/fineweb-2:ary_Arab:{d['id']}",
                "text_sha256": hashlib.sha256(d["text"].encode()).hexdigest(),
                "source": {"dataset_id": "HuggingFaceFW/fineweb-2",
                           "config": "ary_Arab", "split": "train",
                           "revision": FINEWEB2_SHA,
                           "upstream_id": d["id"],
                           "upstream_url": d["url"] if (d["url"] or "").startswith("http") else None,
                           "retrieved": RETRIEVED},
                # Wikipedia text inside FineWeb-2 keeps CC BY-SA terms
                # (decision D2 pending) -- tag it, do not launder via ODC-By.
                **({"licence": "CC-BY-SA-4.0 (Wikipedia text via FineWeb-2)",
                    "licence_status": "share_alike",
                    "licence_decision": {"decision": "pending",
                                         "decided_by": "Aymane",
                                         "date": RETRIEVED,
                                         "note": "docs/data-audit-v0.md decision D2"}}
                   if "wikipedia.org" in domain_of(d["url"]) else
                   {"licence": "ODC-By-1.0",
                    "licence_status": "verified_permissive"}),
                "attribution": ("FineWeb-2 (Hugging Face), ODC-By 1.0; "
                                "Common Crawl terms apply; underlying page "
                                "copyright unchanged, no raw redistribution"),
                "origin_type": "native",
                "script": "mixed_arab_latn" if latin_share >= 0.05 else "arab",
                "language": "ary+fra" if fr_cs else "ary",
                "register": "darija",
                "region": "unknown",
                "filter_scores": {
                    "lexicon_filter_v0_darija_per100": d["darija_per100"],
                    "lexicon_filter_v0_msa_per100": d["msa_per100"],
                    "lexicon_filter_v0_distinct_strong": d["darija_distinct_strong"],
                    "clf_tfidf_logreg_v0_p_darija": d["clf_p"],
                    "glotlid_ary_score": d["language_score"]},
                "quality": {"human_reviewed": False, "reviewer_native": None,
                            "authenticity": None},
                "dedup": {"cluster_size": d.get("_dedup_cluster_size", 1),
                          "is_cluster_representative": True,
                          "method": "exact_sha256+minhash_lsh_v0"},
                "pool": "quarantine",
                "eval_contamination": {
                    "checked": True, "overlap": False,
                    "method": "ngram8_vs_eval_seed_v0_only_external_unchecked",
                    "eval_sets_checked": ["eval/items/seed_v0.jsonl"]},
                "transforms": ["lexicon_filter_v0", "clf_tfidf_logreg_v0",
                               "dedup_exact_minhash_v0", "pii_scrub_v0",
                               "decontam_ngram8_seed_v0"],
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    manifest = {
        "tier": "A native seed v0",
        "built": RETRIEVED,
        "source": {"dataset_id": "HuggingFaceFW/fineweb-2", "config": "ary_Arab",
                   "split": "train", "revision": FINEWEB2_SHA, "url": ARY_URL,
                   "licence": "ODC-By-1.0",
                   "input_parquet": str(PARQUET.relative_to(ROOT)),
                   "input_parquet_bytes": PARQUET.stat().st_size if PARQUET.exists() else None,
                   "input_parquet_sha256": sha256_file(PARQUET) if PARQUET.exists() and not args.remote else None,
                   "file_rows": total_rows, "file_row_groups": total_groups},
        "sampling": {"mode": "remote_range_read" if args.remote else "local_parquet", "stride": args.stride, "offset": args.offset,
                     "row_groups_processed": len(groups),
                     "docs_processed": agg_docs},
        "pipeline": ["lexicon_filter_v0 (audit thresholds unchanged)",
                     f"clf_tfidf_logreg_v0 p>={thr}",
                     "dedup exact+minhash_lsh_v0 (Jaccard>=0.8)",
                     "pii_scrub_v0", "decontam ngram8 vs eval seed_v0 only"],
        "pool": "quarantine (native precision unmeasured; see docs/tier-a-seed.md)",
        "core": {"docs": len(core), "words_ws": stats_core["words_ws"],
                 "tokens_est_range": stats_core["tokens_est_range"]},
        "outputs": [
            {"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size,
             "sha256": sha256_file(p)}
            for p in (core_path, ext_path, prov_path)],
        "stats_file": "data/tier-a/stats.json",
        "classifier_metrics_file": "data/tier-a/classifier_metrics.json",
        "provenance_schema": "data/provenance.schema.json (v0)",
        "no_chatgpt_claude_outputs": True,
        "no_nc_gated_social_scraping": True,
    }
    with open(OUT / "stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    with open(OUT / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print(json.dumps({"core_docs": len(core),
                      "core_words": stats_core["words_ws"],
                      "tokens_est": stats_core["tokens_est_range"],
                      "classes": stats["lexicon_classes"],
                      "clf_stage": stats["classifier_stage"],
                      "dedup": dedup_info}, ensure_ascii=False, indent=1))
    print(f"done in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
