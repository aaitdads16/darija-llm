#!/usr/bin/env python3
"""Build licence-clean BPB/PPL probe texts + draft generation prompts.

Sources are ONLY files already in this repo (no downloads):
  - docs/fertility-results/samples.jsonl + provenance.json (Track B; every
    sentence carries its source dataset / licence there)
  - eval/items/seed_v0.jsonl (Track A DRAFT items, generation prompts only)

Method: per slice, deterministic quality filter -> seeded shuffle ->
bundle N sentences into one PPL text (sentence bundles, not coherent
passages; identical text for every model, so cross-model BPB is exact,
cross-slice gaps carry a bundle-boundary confound -- see README.md).
Outputs: ppl_text.jsonl, generation_prompts.jsonl, manifest.json.
Re-running must reproduce byte-identical outputs (seed fixed below).
"""
import hashlib
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SEED = 20261219

# output slice -> (fertility slice, sentences/text, max texts, validity)
SLICES = {
    "darija_arabic": ("darija_fw_filtered", 8, 50, "human_web"),
    "arabizi_translit_derived": ("arabizi_translit_paired", 8, 50, "derived_transliteration_NOT_native"),
    "arabizi_authored_exploratory": ("arabizi_authored", 5, 40, "ai_authored_exploratory_NOT_decision"),
    "code_switch_fr": ("codeswitch_web", 8, 47, "human_web_mined"),
    "msa_control": ("msa_fw", 8, 50, "human_web_control"),
    "fr_control": ("fr_fw", 8, 50, "human_web_control"),
    "en_control": ("en_fw", 8, 50, "human_web_control"),
}
# Generation prompts: stratified pick from the DRAFT seed (unreviewed).
GEN_PICK = {
    "register_fidelity_arabizi": 6,
    "register_fidelity_fr_darija": 6,
    "code_switch": 4,
    "arabizi_generation": 4,
    "msa_fallback_probe": 4,
}


def quality_ok(t: str) -> bool:
    if not (30 <= len(t) <= 320):
        return False
    if "http" in t or "@" in t:
        return False
    alpha = sum(c.isalpha() for c in t)
    if alpha / max(len(t), 1) < 0.55:
        return False
    if re.search(r"(.)\1{5,}", t):  # ....... / هههههه runs
        return False
    if t.count("!") + t.count("?") > 4:
        return False
    return True


def sha256_text(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def norm_words(t: str):
    t = unicodedata.normalize("NFC", t).lower()
    return re.findall(r"[^\W_]+", t, flags=re.UNICODE)


def ngrams(words, n):
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def main():
    samples = [json.loads(l) for l in (ROOT / "docs/fertility-results/samples.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    provenance = json.loads((ROOT / "docs/fertility-results/provenance.json").read_text(encoding="utf-8"))
    seed_items = [json.loads(l) for l in (ROOT / "eval/items/seed_v0.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    by_slice = defaultdict(list)
    for r in samples:
        by_slice[r["slice"]].append(r)

    rng = random.Random(SEED)
    ppl_rows, slice_stats = [], {}
    for out_slice, (src_slice, per_text, max_texts, validity) in SLICES.items():
        pool, seen = [], set()
        for r in by_slice[src_slice]:
            t = unicodedata.normalize("NFC", r["text"]).strip()
            if quality_ok(t) and t not in seen:
                seen.add(t)
                pool.append({"text": t, "source_offset": r.get("source_offset")})
        rng.shuffle(pool)
        texts = []
        for i in range(0, min(len(pool), per_text * max_texts) - per_text + 1, per_text):
            bundle = pool[i:i + per_text]
            text = " ".join(b["text"] for b in bundle)
            texts.append({
                "id": f"probe-{out_slice}-{len(texts) + 1:03d}",
                "slice": out_slice,
                "text": text,
                "validity": validity,
                "source_slice": src_slice,
                "source_offsets": [b["source_offset"] for b in bundle],
                "sentence_sha256": [sha256_text(b["text"]) for b in bundle],
                "text_sha256": sha256_text(text),
            })
        ppl_rows.extend(texts)
        prov = provenance.get(src_slice, {})
        slice_stats[out_slice] = {
            "source_slice": src_slice,
            "source_dataset": prov.get("dataset", "authored in-repo (see provenance.json)"),
            "source_config": prov.get("config"),
            "source_revision_sha": prov.get("dataset_sha"),
            "licence": prov.get("licence"),
            "provenance_note": prov.get("note"),
            "validity": validity,
            "sentences_available": len(by_slice[src_slice]),
            "sentences_after_filter": len(pool),
            "sentences_used": sum(len(t["sentence_sha256"]) for t in texts),
            "n_texts": len(texts),
            "sentences_per_text": per_text,
            "chars": sum(len(t["text"]) for t in texts),
            "bytes_utf8": sum(len(t["text"].encode("utf-8")) for t in texts),
            "words_ws": sum(len(t["text"].split()) for t in texts),
        }

    # Generation prompts from draft seed (deterministic: first N by id per task)
    gen_rows = []
    for task, n in GEN_PICK.items():
        items = sorted([r for r in seed_items if r["task"] == task], key=lambda r: r["id"])[:n]
        assert len(items) == n, (task, len(items))
        for r in items:
            gen_rows.append({
                "id": r["id"], "task": "generation", "seed_task": task,
                "slice": r.get("script"), "register": r.get("register"),
                "region": r.get("region"), "prompt": r["prompt"],
                "source": "eval/items/seed_v0.jsonl",
                "review_status": r.get("review_status"),
                "validity": "DRAFT-NEEDS-NATIVE-REVIEW_NOT_decision_grade",
            })

    # Contamination check vs eval seed: exact-sentence + word 8-gram overlap
    seed_texts = []
    for r in seed_items:
        for k in ("prompt", "reference"):
            if r.get(k):
                seed_texts.append(r[k])
    seed_exact = {unicodedata.normalize("NFC", t).strip() for t in seed_texts}
    seed_8g = set()
    for t in seed_texts:
        seed_8g |= ngrams(norm_words(t), 8)
    probe_sentences = []
    for row in ppl_rows:
        probe_sentences.extend(row["text"].split(". "))  # approx; exact check below uses hashes
    exact_hits, gram_hits = 0, 0
    for row in ppl_rows:
        if row["text"] in seed_exact:
            exact_hits += 1
        if ngrams(norm_words(row["text"]), 8) & seed_8g:
            gram_hits += 1
    # generation prompts ARE seed items by construction (that is their source)
    contamination = {
        "checked_against": "eval/items/seed_v0.jsonl prompt+reference fields (170 draft items)",
        "method": "exact full-text match + normalised word 8-gram overlap, per PPL text",
        "ppl_texts_with_exact_match": exact_hits,
        "ppl_texts_with_8gram_overlap": gram_hits,
        "generation_prompts": "drawn FROM seed_v0 by construction (ids recorded); they are draft, not frozen eval",
        "training_rule": "every sentence_sha256 in ppl_text.jsonl is eval-only: exclude from any CPT/SFT pool by hash before training (docs/probe-plan.md contamination rule)",
    }

    def write_jsonl(path, rows):
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return hashlib.sha256(path.read_bytes()).hexdigest()

    ppl_sha = write_jsonl(OUT / "ppl_text.jsonl", ppl_rows)
    gen_sha = write_jsonl(OUT / "generation_prompts.jsonl", gen_rows)
    # Slim payload embedded in notebooks/kaggle_probe.py (id/slice/text/validity
    # only; full provenance stays in ppl_text.jsonl + manifest.json here).
    slim = "".join(json.dumps({k: r[k] for k in ("id", "slice", "text", "validity")},
                              ensure_ascii=False) + "\n" for r in ppl_rows)
    slim_sha = hashlib.sha256(slim.encode("utf-8")).hexdigest()
    manifest = {
        "built": "2026-12-19",
        "seed": SEED,
        "builder": "eval/probe-texts/build_probe_texts.py",
        "inputs": {
            "docs/fertility-results/samples.jsonl": hashlib.sha256((ROOT / "docs/fertility-results/samples.jsonl").read_bytes()).hexdigest(),
            "docs/fertility-results/provenance.json": hashlib.sha256((ROOT / "docs/fertility-results/provenance.json").read_bytes()).hexdigest(),
            "eval/items/seed_v0.jsonl": hashlib.sha256((ROOT / "eval/items/seed_v0.jsonl").read_bytes()).hexdigest(),
        },
        "outputs": {
            "ppl_text.jsonl": {"sha256": ppl_sha, "rows": len(ppl_rows),
                               "bytes": (OUT / "ppl_text.jsonl").stat().st_size},
            "generation_prompts.jsonl": {"sha256": gen_sha, "rows": len(gen_rows),
                                         "bytes": (OUT / "generation_prompts.jsonl").stat().st_size},
            "notebook_embedded_slim_ppl": {"sha256": slim_sha, "rows": len(ppl_rows),
                                           "bytes": len(slim.encode("utf-8"))},
        },
        "slices": slice_stats,
        "generation_prompt_counts": dict(Counter(r["seed_task"] for r in gen_rows)),
        "contamination_vs_eval_seed": contamination,
        "decision_grade": False,
        "decision_grade_blockers": [
            "arabizi: no licence-clean native held-out Arabizi corpus exists in-repo (fertility-audit.md); translit-derived + AI-authored slices are provisional/exploratory only",
            "generation prompts are DRAFT-NEEDS-NATIVE-REVIEW seed items; eval v1 not frozen (eval-v0.md)",
            "darija_arabic/code_switch slices are web text with unvalidated filters (residual MSA / Latin-name spans), not native-validated held-out",
        ],
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ppl_rows": len(ppl_rows), "gen_rows": len(gen_rows),
                      "ppl_sha256": ppl_sha, "gen_sha256": gen_sha,
                      "contamination": contamination,
                      "slices": {k: (v["n_texts"], v["bytes_utf8"], v["words_ws"]) for k, v in slice_stats.items()}},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
