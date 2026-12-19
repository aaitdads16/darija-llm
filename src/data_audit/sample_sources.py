"""Sample licence-clean sources for audit v0. Writes ONLY to data/raw/
(gitignored). No bulk corpus is committed; audit_sample.py emits stats and
tiny excerpts to data/audit-v0/.

Sources sampled here (licence verified in docs/data-audit-v0.md):
- HuggingFaceFW/fineweb-2 config ary_Arab train (ODC-By 1.0)
- HuggingFaceFW/fineweb-2 config arb_Arab train (ODC-By; MSA control)
- projenix/Fineweb-Darija (ODC-By; filtered derivative, agreement check)
- wikimedia/wikipedia 20231101.ary (CC BY-SA 4.0; share-alike flag --
  audit sample only, NOT added to any training pool by this script)

NOT sampled (metadata only, see hf_meta.py): sawalni-ai/fw-darija (gated,
no licence stated), atlasia/DODa-audio-dataset (gated), PADIC (GPLv3).

Sampling design (FineWeb-2): row groups are the sampling clusters. We take
N_GROUPS row groups evenly spaced across the file (seeded offset), then a
systematic every-k-th document inside each group. This spreads the sample
across CommonCrawl dumps/domains far better than head(N), at the cost of
cluster correlation -- audit_sample.py therefore reports cluster-bootstrap
CIs by row group, not naive binomial CIs.

Usage: .venv/bin/python src/data_audit/sample_sources.py [--target 30000]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from remote_parquet import open_parquet  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "audit-v0"
SEED = 20261219

# Pinned revisions (checked 19 Dec 2026 via HF API; see sources.json)
FINEWEB2_SHA = "af9c13333eb981300149d5ca60a8e9d659b276b9"
PROJENIX_SHA = "d5f81032772a3bb8509284a11ea13a186323e1ed"
WIKI_SHA = "b04c8d1ceb2f5cd4588862100d08de323dccfbaa"


def hf_url(dataset: str, sha: str, path: str) -> str:
    return f"https://huggingface.co/datasets/{dataset}/resolve/{sha}/{path}"


def sample_parquet(url: str, target: int, n_groups: int, columns=None):
    pf, reader = open_parquet(url)
    meta = pf.metadata
    total_groups = meta.num_row_groups
    rng = random.Random(SEED)
    if total_groups <= n_groups:
        groups = list(range(total_groups))
    else:
        step = total_groups / n_groups
        offset = rng.random() * step
        groups = sorted({min(total_groups - 1, int(offset + i * step))
                         for i in range(n_groups)})
    per_group = max(1, target // len(groups))
    rows, group_sizes = [], {}
    for g in groups:
        table = pf.read_row_group(g, columns=columns)
        n = table.num_rows
        group_sizes[g] = n
        k = max(1, n // per_group)
        start = rng.randrange(k)
        idx = list(range(start, n, k))[:per_group]
        all_rows = table.to_pylist()
        sub = [all_rows[i] for i in idx]  # avoid table.take (pandas shim)
        for r in sub:
            r["_row_group"] = g
        rows.extend(sub)
    info = {
        "url": url, "file_rows": meta.num_rows,
        "file_row_groups": total_groups, "sampled_row_groups": groups,
        "row_group_sizes": {str(k): v for k, v in group_sizes.items()},
        "sampled_docs": len(rows),
        "bytes_fetched_range": reader.bytes_fetched,
        "file_bytes": reader.size,
    }
    return rows, info


def download_parquet_rows(url: str, dest: Path):
    """Whole-file download for small licence-clean files (<200 MB)."""
    import requests
    import pyarrow.parquet as pq
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=600,
                      headers={"User-Agent": "darija-llm-data-audit/0.1"}) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    pf = pq.ParquetFile(dest)
    rows = pf.read().to_pylist()
    for i, row in enumerate(rows):
        row["_row_group"] = i // 1000
    return rows, {"url": url, "file_rows": pf.metadata.num_rows,
                  "file_row_groups": pf.metadata.num_row_groups,
                  "sampled_docs": len(rows), "mode": "whole_file_download",
                  "file_bytes": dest.stat().st_size}


def write_jsonl(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"path": str(path.relative_to(ROOT)), "sha256": h,
            "bytes": path.stat().st_size, "docs": len(rows)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=30000)
    ap.add_argument("--groups", type=int, default=30)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    manifest = {"seed": SEED, "samples": {}}

    jobs = {
        "fineweb2_ary": (
            hf_url("HuggingFaceFW/fineweb-2", FINEWEB2_SHA,
                   "data/ary_Arab/train/000_00000.parquet"),
            args.target, args.groups,
            ["text","id","dump","url","language_score",
             "minhash_cluster_size","wordlist_ratio"]),
        "fineweb2_arb_msa_control": (
            hf_url("HuggingFaceFW/fineweb-2", FINEWEB2_SHA,
                   "data/arb_Arab/train/000_00000.parquet"),
            5000, 10,
            ["text","id","dump","url","language_score",
             "minhash_cluster_size","wordlist_ratio"]),
        "projenix_fineweb_darija": (
            hf_url("projenix/Fineweb-Darija", PROJENIX_SHA,
                   "data/train-00000-of-00001.parquet"),
            5000, 10, None),
        "wikipedia_ary_20231101": (
            hf_url("wikimedia/wikipedia", WIKI_SHA,
                   "20231101.ary/train-00000-of-00001.parquet"),
            100000, 100, None),  # whole file is 4.7 MB / ~10k articles
    }
    for name, (url, target, groups, cols) in jobs.items():
        if args.only and name not in args.only.split(","):
            continue
        print(f"== {name}: {url}", flush=True)
        if name in ("projenix_fineweb_darija", "wikipedia_ary_20231101"):
            rows, info = download_parquet_rows(
                url, RAW / f"{name}.parquet")
            if name == "projenix_fineweb_darija":
                # agreement check on a seeded 5k subsample of the 46,534
                rng = random.Random(SEED)
                rows = rng.sample(rows, 5000)
                info["subsampled_docs"] = len(rows)
        else:
            rows, info = sample_parquet(url, target, groups, cols)
        info.update(write_jsonl(RAW / f"{name}.jsonl", rows))
        manifest["samples"][name] = info
        print(json.dumps(info, ensure_ascii=False)[:600], flush=True)

    out = RAW / "sample_manifest.json"
    # merge with any previous partial run
    if out.exists():
        old = json.loads(out.read_text())
        old["samples"].update(manifest["samples"])
        manifest = old
    out.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    print("manifest:", out)


if __name__ == "__main__":
    main()
