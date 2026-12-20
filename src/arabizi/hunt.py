"""Latin-subset hunt + mixed-bucket extraction (Arabizi/code-switch v0).

Lawful sources only (docs/data-program.md §4, docs/data-audit-v0.md):
  local  data/raw/audit-v0/fineweb2_ary.jsonl        FineWeb-2 ary_Arab sample, ODC-By 1.0
  local  data/raw/audit-v0/projenix_fineweb_darija.jsonl  ODC-By derivative (OVERLAPS
         fineweb2_ary -- same underlying Common Crawl text; deduped by sentence
         hash across sources, never double-counted in unique yields)
  local  data/raw/audit-v0/wikipedia_ary_20231101.jsonl   CC BY-SA -- QUARANTINE
         (decision D2 pending): counted, excerpts tagged, NOT in training pool
  local  data/raw/audit-v0/fineweb2_arb_msa_control.jsonl MSA control (false-positive check)
  fetch  FineWeb-2 arb_Latn train (ODC-By 1.0) -- whole file, it is 1,965 docs
  fetch  FineWeb-2 arb_Latn_removed train sample (ODC-By 1.0) -- the filter
         REJECTS: duplicates/low-quality by construction. Measurement pool
         only; extracted sentences carry pool="quarantine_measurement" until
         dedup+quality+human gates pass. This is where Latin-Arabic volume
         actually sits (train kept only 1,965 docs).
  check  ary_Latn / ary_Latn_removed / arq_Latn configs at the pinned
         revision: metadata existence check only (404 = does not exist).

No scraping, no social platforms, no gated/NC sources, no frontier-model
outputs anywhere in selection (data-program.md §6.1). Selection is the
deterministic lexicon/pattern heuristic in common.py.

Outputs:
  data/raw/arabizi-v0/extracted.jsonl   full extracted sentences (gitignored,
                                        raw copyrighted web text, no redistribution)
  data/arabizi-pilot/hunt_stats.json    yields + script mixture (committable)
  data/arabizi-pilot/excerpts.jsonl     <=60 excerpts, <=280 chars (committable)

Usage: .venv/bin/python src/arabizi/hunt.py [--fetch] [--removed-target 30000]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_audit"))
from common import classify_sentence, has_pii, norm_hash, split_sentences, tokens  # noqa: E402
import lexicon as lex  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT_RAW = RAW / "arabizi-v0"
OUT_PILOT = ROOT / "data" / "arabizi-pilot"
SEED = 20261219
FINEWEB2_SHA = "af9c13333eb981300149d5ca60a8e9d659b276b9"  # pinned in audit v0

SOURCES = [
    # name, path, licence, pool, doc_label_mode
    ("fineweb2_ary_Arab_sample", RAW / "audit-v0/fineweb2_ary.jsonl",
     "ODC-By 1.0 (compilation; page copyright remains)", "candidate", "classify"),
    ("projenix_fineweb_darija_sample", RAW / "audit-v0/projenix_fineweb_darija.jsonl",
     "ODC-By 1.0 (derivative; overlaps fineweb2_ary)", "candidate", "classify"),
    ("wikipedia_ary_20231101", RAW / "audit-v0/wikipedia_ary_20231101.jsonl",
     "CC BY-SA (share-alike, decision D2 pending)", "quarantine_share_alike", "classify"),
    ("fineweb2_arb_Arab_msa_control", RAW / "audit-v0/fineweb2_arb_msa_control.jsonl",
     "ODC-By 1.0", "control_only", "classify"),
    ("fineweb2_arb_Latn_train", OUT_RAW / "fineweb2_arb_Latn_train.jsonl",
     "ODC-By 1.0 (compilation; page copyright remains)", "candidate", "none"),
    ("fineweb2_arb_Latn_removed_sample", OUT_RAW / "fineweb2_arb_Latn_removed_sample.jsonl",
     "ODC-By 1.0 (filter rejects: dup/low-quality)", "quarantine_measurement", "none"),
]
KEEP_BUCKETS = {"arabizi_native", "arabizi_code_switch",
                "arabic_matrix_code_switch", "mixed_script_darija",
                "darija_arabic", "fr_en_context"}


def hf_url(path: str) -> str:
    return (f"https://huggingface.co/datasets/HuggingFaceFW/fineweb-2"
            f"/resolve/{FINEWEB2_SHA}/{path}")


def fetch(removed_target: int) -> dict:
    """Download arb_Latn train whole (small) + stratified row-group sample of
    arb_Latn_removed; metadata-check ary_Latn* existence. Lawful ODC-By only."""
    import requests
    sys.path.insert(0, str(ROOT / "src" / "data_audit"))
    from remote_parquet import open_parquet
    OUT_RAW.mkdir(parents=True, exist_ok=True)
    info = {"checked": date.today().isoformat(), "revision": FINEWEB2_SHA,
            "configs": {}}
    hdr = {"User-Agent": "darija-llm-arabizi/0.1"}
    for cfg in ("ary_Latn", "ary_Latn_removed", "arq_Latn", "arb_Latn",
                "arb_Latn_removed"):
        r = requests.get(
            "https://huggingface.co/api/datasets/HuggingFaceFW/fineweb-2"
            f"/tree/{FINEWEB2_SHA}/data/{cfg}?recursive=true",
            headers=hdr, timeout=60)
        entry = {"http_status": r.status_code, "exists": r.ok}
        if r.ok:
            files = [x for x in r.json() if x["type"] == "file"]
            entry.update(files=len(files),
                         total_bytes=sum(x["size"] for x in files),
                         paths=[x["path"] for x in files])
        info["configs"][cfg] = entry
        print(cfg, entry)

    # arb_Latn train: whole file (1,965 docs / 4.6 MB at pinned revision)
    dest = OUT_RAW / "fineweb2_arb_Latn_train.parquet"
    if not dest.exists():
        with requests.get(hf_url("data/arb_Latn/train/000_00000.parquet"),
                          stream=True, timeout=300, headers=hdr) as r:
            r.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
    import pyarrow.parquet as pq
    rows = pq.ParquetFile(dest).read().to_pylist()
    with open(OUT_RAW / "fineweb2_arb_Latn_train.jsonl", "w") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    info["arb_Latn_train_docs"] = len(rows)

    # arb_Latn_removed: stratified row-group sample. Range reads first;
    # whole-file fallback (155 MB) if the CDN/proxy drops range requests.
    url = hf_url("data/arb_Latn_removed/train/000_00000.parquet")
    local_removed = OUT_RAW / "fineweb2_arb_Latn_removed_train.parquet"
    if local_removed.exists() and local_removed.stat().st_size == 154850940:
        pf = pq.ParquetFile(local_removed)
        reader = type("R", (), {"size": local_removed.stat().st_size,
                                "bytes_fetched": 0})()
    else:
        try:
            pf, reader = open_parquet(url)
            _ = pf.metadata.num_rows
        except Exception as e:  # noqa: BLE001
            print(f"range-read open failed ({e}); whole-file fallback")
            pf = None
        if pf is not None:
            try:
                pf.read_row_group(0, columns=["id"])
            except Exception as e:  # noqa: BLE001
                print(f"range-read failed ({e}); whole-file fallback")
                pf = None
        if pf is None:
            for attempt in range(4):
                try:
                    with requests.get(url, stream=True, timeout=600,
                                      headers=hdr) as r:
                        r.raise_for_status()
                        with open(local_removed, "wb") as f:
                            for chunk in r.iter_content(1 << 20):
                                f.write(chunk)
                    break
                except Exception as e:  # noqa: BLE001
                    print(f"download attempt {attempt} failed: {e}")
                    if attempt == 3:
                        raise
            pf = pq.ParquetFile(local_removed)
            reader = type("R", (), {"size": local_removed.stat().st_size,
                                    "bytes_fetched": local_removed.stat().st_size})()
    meta = pf.metadata
    rng = random.Random(SEED)
    n_groups = min(30, meta.num_row_groups)
    step = meta.num_row_groups / n_groups
    offset = rng.random() * step
    groups = sorted({min(meta.num_row_groups - 1, int(offset + i * step))
                     for i in range(n_groups)})
    per_group = max(1, removed_target // len(groups))
    cols = ["text", "id", "dump", "url", "language_score",
            "minhash_cluster_size", "wordlist_ratio"]
    sampled = []
    for g in groups:
        table = pf.read_row_group(g, columns=cols)
        all_rows = table.to_pylist()
        k = max(1, len(all_rows) // per_group)
        start = rng.randrange(k)
        for row in all_rows[start::k][:per_group]:
            row["_row_group"] = g
            sampled.append(row)
    with open(OUT_RAW / "fineweb2_arb_Latn_removed_sample.jsonl", "w") as f:
        for row in sampled:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    info["arb_Latn_removed"] = {
        "file_rows": meta.num_rows, "file_row_groups": meta.num_row_groups,
        "file_bytes": reader.size, "sampled_docs": len(sampled),
        "sampled_row_groups": groups, "bytes_fetched_range": reader.bytes_fetched,
        "sampling": "30 row groups evenly spaced (seeded offset), systematic "
                    "every-k-th doc per group; cluster-correlated, CIs not naive",
    }
    print(json.dumps(info["arb_Latn_removed"], indent=1))
    return info


def scan() -> dict:
    OUT_RAW.mkdir(parents=True, exist_ok=True)
    OUT_PILOT.mkdir(parents=True, exist_ok=True)
    per_source, extracted = {}, []
    seen_hashes: dict[str, str] = {}          # hash -> first source (dedup)
    unique_bucket = Counter()
    excerpt_pool = defaultdict(list)

    for name, path, licence, pool, label_mode in SOURCES:
        if not path.exists():
            per_source[name] = {"present": False, "path": str(path.relative_to(ROOT))}
            print(f"SKIP {name}: {path} missing (run --fetch)")
            continue
        st = {"present": True, "licence": licence, "pool": pool, "docs": 0,
              "doc_labels": Counter(), "sentences": 0, "sentences_pii_dropped": 0,
              "tokens_total": 0, "tokens_arabic": 0, "tokens_latin": 0,
              "latin_classes": Counter(), "buckets_raw": Counter(),
              "buckets_unique_new": Counter(), "bucket_words_unique_new": Counter(),
              "domains_top": Counter()}
        print(f"scan {name} ...", flush=True)
        with open(path, encoding="utf-8") as f:
            for line in f:
                if st["docs"] and st["docs"] % 10000 == 0:
                    print(f"  {name}: {st['docs']} docs", flush=True)
                doc = json.loads(line)
                text = doc.get("text") or ""
                st["docs"] += 1
                doc_label = ""
                if label_mode == "classify":
                    doc_label = lex.classify(lex.score_text(text))
                    st["doc_labels"][doc_label] += 1
                domain = urlparse(doc.get("url") or "").netloc
                for sent in split_sentences(text):
                    if len(sent) > 2000:  # blob/boilerplate guard
                        continue
                    toks = tokens(sent)
                    if not (3 <= len(toks) <= 60):
                        continue
                    st["sentences"] += 1
                    prof = classify_sentence(sent, doc_label)
                    st["tokens_total"] += prof["n_tokens"]
                    st["tokens_arabic"] += prof["n_arabic"]
                    st["tokens_latin"] += prof["n_latin"]
                    st["latin_classes"]["arabizi_ma"] += prof["arabizi_ma_hits"]
                    st["latin_classes"]["arabizi_non_ma"] += prof["arabizi_non_ma_hits"]
                    st["latin_classes"]["digit_letter"] += prof["digit_letter_tokens"]
                    st["latin_classes"]["fr"] += prof["fr_hits"]
                    st["latin_classes"]["en"] += prof["en_hits"]
                    bucket = prof["bucket"]
                    if bucket not in KEEP_BUCKETS:
                        continue
                    if has_pii(sent):
                        st["sentences_pii_dropped"] += 1
                        continue
                    st["buckets_raw"][bucket] += 1
                    h = norm_hash(sent)
                    if h in seen_hashes:
                        continue
                    seen_hashes[h] = name
                    st["buckets_unique_new"][bucket] += 1
                    st["bucket_words_unique_new"][bucket] += prof["n_tokens"]
                    unique_bucket[bucket] += 1
                    if domain:
                        st["domains_top"][domain] += 1
                    rec = {
                        "sentence_id": h, "text": sent, "bucket": bucket,
                        "source": name, "licence": licence, "pool": pool,
                        "origin_type": "native", "doc_id": doc.get("id"),
                        "doc_label": doc_label or None, "domain": domain or None,
                        "profile": prof,
                    }
                    extracted.append(rec)
                    if len(excerpt_pool[bucket]) < 40 and len(sent) <= 280:
                        excerpt_pool[bucket].append(rec)
        st["doc_labels"] = dict(st["doc_labels"])
        st["latin_classes"] = dict(st["latin_classes"])
        st["buckets_raw"] = dict(st["buckets_raw"])
        st["buckets_unique_new"] = dict(st["buckets_unique_new"])
        st["bucket_words_unique_new"] = dict(st["bucket_words_unique_new"])
        st["domains_top"] = dict(st["domains_top"].most_common(8))
        alpha = st["tokens_arabic"] + st["tokens_latin"]
        st["script_mixture_alpha_tokens"] = {
            "arabic_share": round(st["tokens_arabic"] / alpha, 4) if alpha else None,
            "latin_share": round(st["tokens_latin"] / alpha, 4) if alpha else None}
        per_source[name] = st
        print(name, "docs", st["docs"], "sents", st["sentences"],
              "unique_new", st["buckets_unique_new"])

    with open(OUT_RAW / "extracted.jsonl", "w", encoding="utf-8") as f:
        for rec in extracted:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # <=60 excerpts total, stratified by bucket, <=280 chars (audit-v0 rule)
    rng = random.Random(SEED)
    excerpts = []
    for bucket, pool_recs in sorted(excerpt_pool.items()):
        rng.shuffle(pool_recs)
        excerpts.extend(pool_recs[:10])
    excerpts = excerpts[:60]
    with open(OUT_PILOT / "excerpts.jsonl", "w", encoding="utf-8") as f:
        for rec in excerpts:
            f.write(json.dumps(
                {k: rec[k] for k in ("sentence_id", "text", "bucket", "source",
                                     "licence", "pool", "domain")},
                ensure_ascii=False) + "\n")

    stats = {
        "run_date": date.today().isoformat(), "seed": SEED,
        "method": "sentence-level lexicon/pattern heuristic v0 (common.py); "
                  "precision/recall vs native judgement UNMEASURED",
        "per_source": per_source,
        "unique_sentences_total": len(extracted),
        "unique_by_bucket": dict(unique_bucket),
        "notes": [
            "projenix overlaps fineweb2_ary (same CC text): unique yields are "
            "first-source-wins deduped by normalised sentence hash",
            "wikipedia_ary is CC BY-SA quarantine (D2): counted, not pooled",
            "arb_Latn_removed is filter rejects: quarantine_measurement pool",
            "MSA control buckets = false-positive indicator for the heuristic",
        ],
    }
    (OUT_PILOT / "hunt_stats.json").write_text(
        json.dumps(stats, indent=1, ensure_ascii=False))
    print("unique total", len(extracted), dict(unique_bucket))
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true",
                    help="fetch arb_Latn train + arb_Latn_removed sample (ODC-By)")
    ap.add_argument("--removed-target", type=int, default=30000)
    args = ap.parse_args()
    fetch_info = fetch(args.removed_target) if args.fetch else None
    stats = scan()
    if fetch_info:
        stats["fetch"] = fetch_info
        (OUT_PILOT / "hunt_stats.json").write_text(
            json.dumps(stats, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
