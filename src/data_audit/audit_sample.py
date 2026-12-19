"""Audit v0 statistics over the sampled sources (data/raw/audit-v0/*.jsonl).

Outputs (data/audit-v0/):
- stats.json        all headline numbers, CIs, sensitivity grid, extrapolations
- examples.jsonl    <=60 tiny excerpts (<=280 chars) illustrating each class,
                    ODC-By / CC BY-SA attribution in the file header record
No bulk corpus is written here. Raw samples stay in gitignored data/raw/.

Method notes (also in docs/data-audit-v0.md):
- Classification: lexicon.py seed filter; thresholds varied in a grid.
- CIs: cluster bootstrap by parquet row group (sampling clusters), 1000 reps.
- Dedup: exact normalised-text hash + MinHash(32) LSH over word 5-gram
  shingles (band=16x4) estimating near-duplicate rate inside the sample;
  plus FineWeb-2's own minhash_cluster_size field.
- Tokens: words x factor range only (1.274 Darija-specific tokenizer to
  2.307 Qwen2.5, docs/landscape.md) -- labelled estimate, not a measurement.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
import lexicon as L  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "audit-v0"
OUT = ROOT / "data" / "audit-v0"
SEED = 20261219
TOKEN_FACTOR = {"darija_tokenizer_1.274": 1.274, "mid_1.7": 1.7,
                "qwen25_2.307": 2.307}


def load(name):
    p = RAW / f"{name}.jsonl"
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
            if x.strip()]


def pct(x, n):
    return round(100 * x / n, 2) if n else 0.0


def quantiles(vals):
    if not vals:
        return {}
    vals = sorted(vals)
    def q(p):
        return vals[min(len(vals) - 1, int(p * len(vals)))]
    return {"mean": round(statistics.mean(vals), 1), "p10": q(0.10),
            "p25": q(0.25), "median": q(0.50), "p75": q(0.75),
            "p90": q(0.90), "p99": q(0.99), "max": vals[-1],
            "total": int(sum(vals))}


def enrich(rows, text_key="text"):
    out = []
    for r in rows:
        text = r.get(text_key) or ""
        s = L.score_text(text)
        s.update(L.latin_profile(s.pop("latin_tokens")))
        s["label"] = L.classify(s)
        s["_row_group"] = r.get("_row_group", 0)
        s["_id"] = r.get("id")
        s["_url"] = r.get("url")
        s["_dump"] = r.get("dump")
        s["_date"] = r.get("date")
        s["_lang_score"] = r.get("language_score")
        s["_cluster_size"] = r.get("minhash_cluster_size")
        s["_wordlist_ratio"] = r.get("wordlist_ratio")
        s["_text"] = text
        # script / code-switch flags (documented thresholds)
        ar, lat = s["n_arabic_tokens"], s["n_latin_tokens"]
        tot = max(ar + lat, 1)
        s["arabic_share"] = ar / tot
        s["latin_share"] = lat / tot
        s["fr_codeswitch"] = bool(
            ar >= 25 and s["latin_fr"] >= 3 and s["latin_fr"] / tot >= 0.02)
        s["en_codeswitch"] = bool(
            ar >= 25 and s["latin_en"] >= 3 and s["latin_en"] / tot >= 0.02)
        s["arabizi_present"] = bool(s["latin_arabizi"] >= 3)
        s["latin_dominant"] = bool(lat > ar and lat >= 25)
        out.append(s)
    return out


def class_table(docs):
    n = len(docs)
    labels = Counter(d["label"] for d in docs)
    words = Counter()
    for d in docs:
        words[d["label"]] += d["n_words_ws"]
    tw = sum(words.values())
    return {
        "docs": n, "words_ws_total": tw,
        "by_label": {k: {"docs": labels[k], "doc_pct": pct(labels[k], n),
                         "words": words[k], "word_pct": pct(words[k], tw),
                         "mean_words": round(words[k] / labels[k], 1)
                         if labels[k] else 0}
                     for k in ("darija", "msa", "mixed", "low_signal",
                               "short") if labels[k]},
    }


def cluster_bootstrap(docs, label="darija", reps=1000):
    """CI for doc-share and word-share of `label`, resampling row groups."""
    by_group = defaultdict(list)
    for d in docs:
        by_group[d["_row_group"]].append(d)
    groups = list(by_group.values())
    if len(groups) < 5:
        return {}
    rng = random.Random(SEED)
    doc_shares, word_shares = [], []
    for _ in range(reps):
        sample = [rng.choice(groups) for _ in groups]
        flat = [d for g in sample for d in g]
        doc_shares.append(
            sum(d["label"] == label for d in flat) / len(flat))
        tw = sum(d["n_words_ws"] for d in flat)
        word_shares.append(
            sum(d["n_words_ws"] for d in flat if d["label"] == label) / tw)
    def ci(v):
        v = sorted(v)
        return [round(100 * v[int(0.025 * len(v))], 2),
                round(100 * v[int(0.975 * len(v))], 2)]
    return {"n_clusters": len(groups), "reps": reps,
            "doc_share_pct_ci95": ci(doc_shares),
            "word_share_pct_ci95": ci(word_shares)}


def sensitivity(docs):
    grid = []
    for d_thresh in (1.0, 1.5, 2.0, 3.0, 4.0):
        for ratio in (1.0, 1.5, 2.0):
            labels = Counter(
                L.classify(d, d_thresh=d_thresh, ratio=ratio) for d in docs)
            words = sum(d["n_words_ws"] for d in docs
                        if L.classify(d, d_thresh=d_thresh,
                                      ratio=ratio) == "darija")
            grid.append({"d_thresh_per100": d_thresh, "ratio": ratio,
                         "darija_doc_pct": pct(labels["darija"], len(docs)),
                         "darija_words_in_sample": words,
                         "msa_doc_pct": pct(labels["msa"], len(docs)),
                         "mixed_doc_pct": pct(labels["mixed"], len(docs))})
    return grid


def dedup_stats(docs, near=True):
    def norm_hash(text):
        toks = [L.normalise_token(t) for t in L.tokenise(text)]
        return hashlib.sha256(" ".join(toks).encode()).hexdigest()
    hashes = [norm_hash(d["_text"]) for d in docs]
    exact_dup = len(hashes) - len(set(hashes))
    # MinHash LSH near-dup estimate: word 5-gram shingles, 32 perms, 8 bands x 4.
    # Estimated on a systematic subsample of <=8k docs (documented in output).
    if not near:
        sub, near_pairs, verified, docs_in_near = [], set(), 0, set()
        cluster_sizes = [d['_cluster_size'] for d in docs
                         if isinstance(d['_cluster_size'], (int, float))]
        return {'exact_dup_docs_in_sample': exact_dup,
                'exact_dup_pct': pct(exact_dup, len(docs)),
                'near_dup': 'not computed for control'}
    step = max(1, len(docs) // 8000)
    sub = docs[::step][:8000]
    rng = random.Random(SEED)
    P = (1 << 61) - 1
    try:
        import numpy as np
        A = np.array([rng.randrange(1 << 61) for _ in range(32)],
                     dtype=np.uint64)
        B = np.array([rng.randrange(1 << 61) for _ in range(32)],
                     dtype=np.uint64)
        use_np = True
    except ImportError:
        use_np = False
        perms = [(rng.randrange(1 << 61), rng.randrange(1 << 61))
                 for _ in range(32)]
    bands = defaultdict(list)
    for i, d in enumerate(sub):
        toks = [L.normalise_token(t) for t in L.tokenise(d["_text"])]
        shingles = {" ".join(toks[j:j + 5])
                    for j in range(max(0, len(toks) - 4))}
        if not shingles:
            continue
        hs = [int(hashlib.md5(x.encode()).hexdigest()[:15], 16)
              for x in shingles]
        if use_np:
            h = np.array(hs, dtype=np.uint64)
            sig = ((A[:, None] * h[None, :] + B[:, None])
                   % np.uint64(P)).min(axis=1).tolist()
        else:
            sig = [min((a * h + b) % P for h in hs) for a, b in perms]
        for band in range(8):
            bands[(band, tuple(sig[band * 4:(band + 1) * 4]))].append(i)
    near_pairs = set()
    for members in bands.values():
        if 1 < len(members) <= 50:
            for a in range(len(members)):
                for b in range(a + 1, len(members)):
                    near_pairs.add((members[a], members[b]))
    # verify candidate pairs with true Jaccard on shingle sets (sample cap)
    def shingle_set(d):
        toks = [L.normalise_token(t) for t in L.tokenise(d["_text"])]
        return {" ".join(toks[j:j + 5])
                for j in range(max(0, len(toks) - 4))}
    verified = 0
    docs_in_near = set()
    for a, b in list(near_pairs)[:20000]:
        sa, sb = shingle_set(sub[a]), shingle_set(sub[b])
        if sa and sb and len(sa & sb) / len(sa | sb) >= 0.8:
            verified += 1
            docs_in_near.update((a, b))
    cluster_sizes = [d["_cluster_size"] for d in docs
                     if isinstance(d["_cluster_size"], (int, float))]
    return {
        "exact_dup_docs_in_sample": exact_dup,
        "exact_dup_pct": pct(exact_dup, len(docs)),
        "minhash_lsh_candidate_pairs": len(near_pairs),
        "near_dup_pairs_jaccard_ge_0.8_verified": verified,
        "docs_in_near_dup_pair_pct": pct(len(docs_in_near), len(sub)),
        "near_dup_subsample_docs": len(sub),
        "fineweb2_minhash_cluster_size": {
            "mean": round(statistics.mean(cluster_sizes), 3)
            if cluster_sizes else None,
            "pct_gt_1": pct(sum(c > 1 for c in cluster_sizes),
                            len(cluster_sizes)),
            "pct_ge_10": pct(sum(c >= 10 for c in cluster_sizes),
                             len(cluster_sizes)),
            "max": max(cluster_sizes) if cluster_sizes else None,
            "implied_removed_dup_docs_per_kept_doc":
                round(statistics.mean(cluster_sizes) - 1, 3)
                if cluster_sizes else None,
        },
    }


def script_stats(docs):
    n = len(docs)
    return {
        "mean_arabic_token_share": round(
            statistics.mean(d["arabic_share"] for d in docs), 4),
        "mean_latin_token_share": round(
            statistics.mean(d["latin_share"] for d in docs), 4),
        "docs_latin_dominant_pct": pct(
            sum(d["latin_dominant"] for d in docs), n),
        "docs_any_latin_ge5_tokens_pct": pct(
            sum(d["n_latin_tokens"] >= 5 for d in docs), n),
        "fr_codeswitch_docs_pct": pct(
            sum(d["fr_codeswitch"] for d in docs), n),
        "en_codeswitch_docs_pct": pct(
            sum(d["en_codeswitch"] for d in docs), n),
        "arabizi_present_docs_pct": pct(
            sum(d["arabizi_present"] for d in docs), n),
        "latin_token_class_totals": {
            k: sum(d[k] for d in docs)
            for k in ("latin_fr", "latin_en", "latin_arabizi",
                      "latin_other")},
        "by_label_fr_codeswitch_pct": {
            lab: pct(sum(d["fr_codeswitch"] for d in docs
                         if d["label"] == lab),
                     sum(d["label"] == lab for d in docs))
            for lab in ("darija", "msa", "mixed", "low_signal")},
    }


def domain_stats(docs):
    doms = Counter()
    dom_words = Counter()
    dom_darija = Counter()
    for d in docs:
        host = urlparse(d["_url"] or "").netloc.lower()
        host = re.sub(r"^www\.", "", host) or "(none)"
        doms[host] += 1
        dom_words[host] += d["n_words_ws"]
        if d["label"] == "darija":
            dom_darija[host] += 1
    n = len(docs)
    top = doms.most_common(25)
    return {
        "unique_domains": len(doms),
        "top10_domain_doc_share_pct": pct(
            sum(c for _, c in doms.most_common(10)), n),
        "top25": [{"domain": h, "docs": c, "doc_pct": pct(c, n),
                   "darija_docs": dom_darija[h]} for h, c in top],
        "tld_ma_doc_pct": pct(
            sum(c for h, c in doms.items() if h.endswith(".ma")), n),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {"seed": SEED, "token_factor_range": TOKEN_FACTOR,
             "lexicon": {"darija_markers": len(L.DARIJA_SET),
                         "msa_markers": len(L.MSA_SET),
                         "cap_per_marker": L.CAP}}
    examples = [{"_attribution": "Excerpts <=280 chars for audit illustration. "
                  "FineWeb-2 / projenix excerpts: ODC-By 1.0, Hugging Face "
                  "FineWeb-2 (Common Crawl terms apply). Wikipedia ary "
                  "excerpts: CC BY-SA 4.0, ary.wikipedia.org contributors."}]

    # ---- FineWeb-2 ary (primary) ----
    ary = enrich(load("fineweb2_ary"))
    if ary:
        tbl = class_table(ary)
        stats["fineweb2_ary"] = {
            "sample": tbl,
            "cluster_bootstrap_darija": cluster_bootstrap(ary, "darija"),
            "cluster_bootstrap_msa": cluster_bootstrap(ary, "msa"),
            "sensitivity_grid": sensitivity(ary),
            "doc_length_words": quantiles([d["n_words_ws"] for d in ary]),
            "doc_length_words_darija_only": quantiles(
                [d["n_words_ws"] for d in ary if d["label"] == "darija"]),
            "density_per100": {
                "darija": quantiles([d["darija_per100"] for d in ary]),
                "msa": quantiles([d["msa_per100"] for d in ary])},
            "script": script_stats(ary),
            "dedup": dedup_stats(ary),
            "domains": domain_stats(ary),
            "language_score": quantiles(
                [d["_lang_score"] for d in ary if d["_lang_score"]]),
            "language_score_by_label_mean": {
                lab: round(statistics.mean(
                    [d["_lang_score"] for d in ary
                     if d["label"] == lab and d["_lang_score"]]), 4)
                for lab in ("darija", "msa", "mixed", "low_signal")},
            "wordlist_ratio_mean": round(statistics.mean(
                [d["_wordlist_ratio"] for d in ary
                 if d["_wordlist_ratio"] is not None]), 4),
            "dump_years": Counter((d["_dump"] or "")[:13] for d in ary)
            .most_common(8),
            "top_darija_markers": Counter(
                w for d in ary for w, _ in d["darija_top"]).most_common(30),
            "top_msa_markers": Counter(
                w for d in ary for w, _ in d["msa_top"]).most_common(30),
        }
        # extrapolation to full ary_Arab train (card: 2,365,405 docs,
        # 843,523,994 words -- checked 19 Dec 2026)
        full_docs, full_words_card = 2365405, 843523994
        d_words = tbl["by_label"].get("darija", {}).get("words", 0)
        word_share = d_words / tbl["words_ws_total"]
        doc_share = tbl["by_label"]["darija"]["docs"] / tbl["docs"]
        mean_words_sample = tbl["words_ws_total"] / tbl["docs"]
        stats["fineweb2_ary"]["extrapolation"] = {
            "full_train_docs_card": full_docs,
            "full_train_words_card": full_words_card,
            "sample_mean_words_per_doc": round(mean_words_sample, 1),
            "card_mean_words_per_doc": round(full_words_card / full_docs, 1),
            "darija_doc_share": round(doc_share, 4),
            "darija_word_share": round(word_share, 4),
            "est_darija_docs_full": int(doc_share * full_docs),
            "est_darija_words_full_via_word_share":
                int(word_share * full_words_card),
            "est_darija_words_full_via_sample_mean":
                int(doc_share * full_docs *
                    tbl["by_label"]["darija"]["mean_words"]),
            "est_darija_tokens_range": {
                k: int(word_share * full_words_card * f)
                for k, f in TOKEN_FACTOR.items()},
            "caveats": "lexicon heuristic; row-group cluster sampling; "
                       "card word count method may differ from whitespace "
                       "count; mixed/low_signal docs contain additional "
                       "Darija not counted here",
        }
        for lab in ("darija", "msa", "mixed", "low_signal"):
            cands = [d for d in ary if d["label"] == lab
                     and 60 <= d["n_words_ws"] <= 600]
            cands.sort(key=lambda d: -d["darija_per100"]
                       if lab == "darija" else -d["msa_per100"])
            for d in cands[::max(1, len(cands) // 6)][:6]:
                examples.append({
                    "source": "fineweb2_ary", "label": lab,
                    "darija_per100": d["darija_per100"],
                    "msa_per100": d["msa_per100"],
                    "words": d["n_words_ws"], "url_domain":
                    urlparse(d["_url"] or "").netloc,
                    "excerpt": d["_text"][:280].replace("\n", " ")})

    # ---- controls / comparisons ----
    for name, text_key in (("fineweb2_arb_msa_control", "text"),
                           ("projenix_fineweb_darija", "text")):
        docs = enrich(load(name), text_key)
        if docs:
            stats[name] = {
                "sample": class_table(docs),
                "doc_length_words": quantiles(
                    [d["n_words_ws"] for d in docs]),
                "script": script_stats(docs),
                "dedup_exact_pct": dedup_stats(docs, near=False)["exact_dup_pct"],
            }
    # projenix agreement + their own score columns if present
    proj_raw = load("projenix_fineweb_darija")
    if proj_raw and "darija_per100" in proj_raw[0]:
        stats["projenix_fineweb_darija"]["their_score_columns_present"] = \
            [k for k in proj_raw[0] if "per100" in k or "marker" in k]

    wiki = enrich(load("wikipedia_ary_20231101"), "text")
    if wiki:
        stats["wikipedia_ary_20231101"] = {
            "articles_in_sample": len(wiki),
            "sample": class_table(wiki),
            "doc_length_words": quantiles([d["n_words_ws"] for d in wiki]),
            "script": script_stats(wiki),
            "dedup_exact_pct": dedup_stats(wiki, near=False)["exact_dup_pct"],
            "darija_recall_by_length": {
                f"{lo}-{hi}": {
                    "articles": len([d for d in wiki
                                     if lo <= d["n_words_ws"] < hi]),
                    "darija_pct": pct(
                        sum(d["label"] == "darija" for d in wiki
                            if lo <= d["n_words_ws"] < hi),
                        len([d for d in wiki
                             if lo <= d["n_words_ws"] < hi]))}
                for lo, hi in [(0, 50), (50, 100), (100, 200),
                               (200, 500), (500, 10**9)]},
            "est_tokens_range": {
                k: int(sum(d["n_words_ws"] for d in wiki) * f)
                for k, f in TOKEN_FACTOR.items()},
        }
        for d in sorted(wiki, key=lambda d: -d["n_words_ws"])[:4]:
            examples.append({
                "source": "wikipedia_ary", "label": d["label"],
                "darija_per100": d["darija_per100"],
                "msa_per100": d["msa_per100"], "words": d["n_words_ws"],
                "excerpt": d["_text"][:280].replace("\n", " ")})

    (OUT / "stats.json").write_text(
        json.dumps(stats, indent=1, ensure_ascii=False, default=str))
    with open(OUT / "examples.jsonl", "w", encoding="utf-8") as f:
        for e in examples:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(json.dumps({k: (v.get("sample", {}).get("by_label")
                          if isinstance(v, dict) else v)
                      for k, v in stats.items()
                      if k not in ("lexicon", "token_factor_range")},
                     ensure_ascii=False, indent=1)[:4000])
    print("wrote", OUT / "stats.json", OUT / "examples.jsonl")


if __name__ == "__main__":
    main()
