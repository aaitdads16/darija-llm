"""Post-process Tier A v0 outputs (19 Dec 2026): fixes found on first
inspection of the full-file build, applied deterministically to existing
outputs so the 37-minute scan does not need a rerun. build_tier_a.py
carries the same fixes, so a rerun reproduces this state directly.

1. Wikipedia-domain docs inside FineWeb-2 (ary.wikipedia.org etc.) keep
   CC BY-SA terms: retag provenance licence_status=share_alike with
   licence_decision pending (audit decision D2). ODC-By covers the
   FineWeb-2 compilation, not Wikipedia text.
2. Region-proxy city mentions: substring matching inflated counts
   (سلا inside سلام/إسلام). Recompute token-based.
3. Add domain word shares, Wikipedia totals, and capped/balanced corpus
   variants to stats.json (one stories domain is 58.7% of core words;
   the raw token headline must not be quoted without the capped view).
4. Gzip provenance.jsonl -> provenance.jsonl.gz (66 MB -> ~10 MB) and
   refresh manifest output hashes. .gitignore carries an exception for
   this one file; corpus text stays gitignored.

Usage: .venv/bin/python src/tier_a/postprocess_v0.py
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_audit"))
from common import CITY_MENTIONS, OUT, RAW, ROOT, TOK_PER_WORD, domain_of  # noqa: E402
import lexicon as L  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    core = [json.loads(l) for l in
            gzip.open(RAW / "tier_a_core.jsonl.gz", "rt", encoding="utf-8")]
    stats = json.loads((OUT / "stats.json").read_text(encoding="utf-8"))
    total_words = sum(d["n_words_ws"] for d in core)

    # --- domain word shares / wikipedia totals / capped variants ---
    domain_words, domain_docs = Counter(), Counter()
    for d in core:
        dom = domain_of(d["url"])
        domain_words[dom] += d["n_words_ws"]
        domain_docs[dom] += 1
    stats["core"]["domains"]["top_by_words"] = [
        {"domain": d, "words": w, "word_share": round(w / total_words, 4)}
        for d, w in domain_words.most_common(10)]
    stats["core"]["domains"]["wikipedia_docs"] = sum(
        n for d, n in domain_docs.items() if "wikipedia.org" in d)
    stats["core"]["domains"]["wikipedia_words"] = sum(
        w for d, w in domain_words.items() if "wikipedia.org" in d)

    def capped(per_domain=None, doc_cap=None, exclude_wiki=False):
        by = defaultdict(list)
        for d in core:
            dom = domain_of(d["url"])
            if exclude_wiki and "wikipedia.org" in dom:
                continue
            by[dom].append(d)
        docs = words = 0
        for ds in by.values():
            dw = 0
            for d in sorted(ds, key=lambda x: -x["clf_p"]):
                w = min(d["n_words_ws"], doc_cap) if doc_cap else d["n_words_ws"]
                if per_domain and dw + w > per_domain:
                    continue
                dw += w
                words += w
                docs += 1
        return {"docs": docs, "words_ws": words,
                "tokens_est_range": [int(words * TOK_PER_WORD[0]),
                                     int(words * TOK_PER_WORD[1])]}

    stats["core"]["capped_variants"] = {
        "note": ("views of the same core under concentration caps; doc cap "
                 "truncates word count only (text unchanged on disk). "
                 "Balanced view = domain cap 500k words + doc cap 2000 "
                 "words + Wikipedia excluded (D2 pending)"),
        "raw": capped(),
        "exclude_wikipedia": capped(exclude_wiki=True),
        "doc_cap_2000w": capped(doc_cap=2000),
        "domain_cap_1m_words": capped(per_domain=1_000_000),
        "balanced_domain500k_doc2000_nowiki": capped(
            per_domain=500_000, doc_cap=2000, exclude_wiki=True),
        "domain250k_doc2000_nowiki": capped(
            per_domain=250_000, doc_cap=2000, exclude_wiki=True),
    }
    long_docs = [d for d in core if d["n_words_ws"] > 2000]
    stats["core"]["long_docs_gt2000w"] = {
        "docs": len(long_docs),
        "words": sum(d["n_words_ws"] for d in long_docs),
        "word_share": round(sum(d["n_words_ws"] for d in long_docs) / total_words, 4)}

    # --- token-based city mentions ---
    name_toks = {zone: [[L.normalise_token(t) for t in L.tokenise(n)]
                        for n in names]
                 for zone, names in CITY_MENTIONS.items()}
    city_docs, city_words, city_any = Counter(), Counter(), 0
    for d in core:
        toks = [L.normalise_token(t) for t in L.tokenise(d["text"])]
        tokset, hit_any = set(toks), False
        for zone, nts in name_toks.items():
            hit = any((len(nt) == 1 and nt[0] in tokset) or
                      (len(nt) > 1 and any(
                          toks[i:i + len(nt)] == nt
                          for i in range(len(toks) - len(nt) + 1)))
                      for nt in nts)
            if hit:
                city_docs[zone] += 1
                city_words[zone] += d["n_words_ws"]
                hit_any = True
        city_any += hit_any
    stats["core"]["region_proxy_city_mentions"] = {
        "note": ("token-based name mentions in text; NOT author region "
                 "(unknown for web data). v0 substring counts were "
                 "inflated (e.g. سلا inside سلام) and replaced"),
        "docs_mentioning": dict(city_docs),
        "words_in_mentioning_docs": dict(city_words),
        "docs_mentioning_any": city_any}
    (OUT / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")

    # --- provenance: wiki retag + gzip ---
    prov_in = OUT / "provenance.jsonl"
    prov_out = OUT / "provenance.jsonl.gz"
    n_wiki = n_total = 0
    if prov_in.exists():
        with open(prov_in, encoding="utf-8") as fin, \
                gzip.open(prov_out, "wt", encoding="utf-8") as fout:
            for line in fin:
                rec = json.loads(line)
                n_total += 1
                url = rec["source"].get("upstream_url") or ""
                if "wikipedia.org" in domain_of(url):
                    n_wiki += 1
                    rec["licence"] = "CC-BY-SA-4.0 (Wikipedia text via FineWeb-2)"
                    rec["licence_status"] = "share_alike"
                    rec["licence_decision"] = {
                        "decision": "pending", "decided_by": "Aymane",
                        "date": "2026-12-19",
                        "note": "docs/data-audit-v0.md decision D2"}
                    rec["register"] = "formal_darija_wiki"
                fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
        prov_in.unlink()
    print(f"provenance: {n_total} records, {n_wiki} wikipedia retagged "
          f"share_alike/pending")

    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    manifest["outputs"] = [
        {"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size,
         "sha256": sha256_file(p)}
        for p in (RAW / "tier_a_core.jsonl.gz",
                  RAW / "tier_a_extension.jsonl.gz", prov_out)]
    manifest["postprocess"] = ("src/tier_a/postprocess_v0.py: wikipedia "
                               "licence retag, token-based region proxy, "
                               "capped variants, provenance gzipped")
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("stats + manifest updated;",
          json.dumps(stats["core"]["capped_variants"], ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()
