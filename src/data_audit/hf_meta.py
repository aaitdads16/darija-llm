"""Metadata-only inspection of candidate sources (HF API + SourceForge).

Records exact ids, revisions (sha), gated status, stated licence, sizes and
file lists as of the run date. Gated / NC / unclear sources are inspected
here ONLY -- this script never downloads their data.

Output: data/audit-v0/sources.json
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "audit-v0" / "sources.json"

HF_DATASETS = [
    # (id, role in audit)
    ("HuggingFaceFW/fineweb-2", "primary candidate (ary_Arab) + arb_Arab MSA control"),
    ("projenix/Fineweb-Darija", "filtered derivative of fineweb-2 ary_Arab"),
    ("sawalni-ai/fw-darija", "filtered derivative -- METADATA ONLY (gated, no licence stated)"),
    ("sawalni-ai/fw-darija-websites", "domain stats companion to fw-darija"),
    ("wikimedia/wikipedia", "Moroccan Wikipedia ary dump (20231101.ary)"),
    ("atlasia/Moroccan-Darija-Wiki-Dataset", "wiki repack -- METADATA ONLY (gated)"),
    ("atlasia/DODa-audio-dataset", "speech+transcripts -- METADATA ONLY (gated)"),
]


def get_json(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "darija-llm-data-audit/0.1"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def tree_sizes(dataset, path):
    try:
        items = get_json(
            f"https://huggingface.co/api/datasets/{dataset}/tree/main/"
            f"{path}?recursive=true")
        files = [x for x in items if x["type"] == "file"]
        return {"files": len(files),
                "total_bytes": sum(x["size"] for x in files),
                "paths": [{"path": x["path"], "size": x["size"]}
                          for x in files[:12]]}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}


def main():
    out = {"checked": date.today().isoformat(), "sources": {}}
    for ds, role in HF_DATASETS:
        d = get_json(f"https://huggingface.co/api/datasets/{ds}")
        card = d.get("cardData") or {}
        entry = {
            "role": role,
            "url": f"https://huggingface.co/datasets/{ds}",
            "sha": d.get("sha"),
            "gated": d.get("gated"),
            "private": d.get("private"),
            "created_at": d.get("createdAt"),
            "last_modified": d.get("lastModified"),
            "downloads_all_time_at_check": d.get("downloads"),
            "stated_licence_card": card.get("license"),
            "licence_tags": [t for t in d.get("tags", [])
                             if t.startswith("license:")],
            "languages_card": card.get("language"),
            "dataset_info": card.get("dataset_info"),
            "configs_card": [c.get("config_name")
                             for c in card.get("configs", [])]
            if isinstance(card.get("configs"), list) else None,
            "siblings": [s["rfilename"] for s in d.get("siblings", [])][:20],
            "n_siblings": len(d.get("siblings", [])),
        }
        out["sources"][ds] = entry
        print(ds, entry["sha"][:12], "gated=", entry["gated"],
              "licence=", entry["stated_licence_card"])

    # Targeted file trees (sizes that matter for the audit)
    out["fineweb2_trees"] = {
        cfg: tree_sizes("HuggingFaceFW/fineweb-2", f"data/{cfg}")
        for cfg in ("ary_Arab", "ary_Arab_removed")
    }
    out["projenix_tree"] = tree_sizes("projenix/Fineweb-Darija", "data")
    out["wikipedia_ary_tree"] = tree_sizes("wikimedia/wikipedia",
                                           "20231101.ary")

    # PADIC: SourceForge project page (licence + description), metadata only.
    try:
        req = urllib.request.Request(
            "https://sourceforge.net/projects/padic/",
            headers={"User-Agent": "darija-llm-data-audit/0.1"})
        html = urllib.request.urlopen(req, timeout=90).read().decode(
            "utf-8", "replace")
        out["padic_sourceforge"] = {
            "url": "https://sourceforge.net/projects/padic/",
            "gplv3_mentioned": "GNU General Public License version 3.0" in html,
            "moroccan_mentioned": "Moroccan" in html,
            "note": "metadata inspection only; corpus not downloaded "
                    "(GPLv3 copyleft decision pending)",
        }
    except Exception as e:  # noqa: BLE001
        out["padic_sourceforge"] = {"error": str(e)}

    # Moroccan Wikipedia current size (Wikimedia API, statistics only)
    try:
        stats = get_json(
            "https://ary.wikipedia.org/w/api.php?action=query&meta=siteinfo"
            "&siprop=statistics&format=json")
        out["ary_wikipedia_live_stats"] = stats["query"]["statistics"]
    except Exception as e:  # noqa: BLE001
        out["ary_wikipedia_live_stats"] = {"error": str(e)}

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
