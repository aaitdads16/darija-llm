"""Build the PROVISIONAL input set for the Qwen3.5-4B pilot probe (EXP-20261219-04).

PROVISIONAL = pipeline validation only. Nothing produced from these inputs is
eval evidence, and no number from the pilot goes into a baseline table.

Why provisional:
- Generation prompts come from eval/items/seed_v0.jsonl: 170 AI-drafted items,
  all DRAFT-NEEDS-NATIVE-REVIEW. Not native-reviewed, not frozen.
- PPL texts are reused from the tokenizer fertility audit sample
  (docs/fertility-results/samples.jsonl). The web slices are human-written but
  come from FineWeb-2 / projenix Fineweb-Darija, which are likely Phase 2
  training sources, so they are NOT held out (eval-plan.md contamination rule).
- There is no human-written Arabizi text in the repo yet. The Arabizi and
  authored code-switch slices are AI-authored and are kept under slice names
  ending in _AI_AUTHORED so they can never be mistaken for evidence.

Deterministic (seed 42), stdlib only. Run from the repo root:
    python3 src/build_provisional_inputs.py
Writes data/provisional-v0/{items.jsonl, ppl_text.jsonl, MANIFEST.json}.
Upload that folder as a private Kaggle Dataset named darija-provisional-v0.
"""
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

SEED = 42
ROOT = Path(__file__).resolve().parent.parent
SEED_ITEMS = ROOT / "eval/items/seed_v0.jsonl"
FERTILITY_SAMPLES = ROOT / "docs/fertility-results/samples.jsonl"
OUT = ROOT / "data/provisional-v0"

# Generation prompts: open-ended seed tasks whose prompt is a Darija/FR/MSA turn
# the base model can continue. Excluded: MT, sentiment, dialect_id, comprehension
# and transliteration items (they need a reference or a classifier, not a
# continuation) and the 6 English-script items.
GEN_TASKS = {
    "register_fidelity_arabizi": 5,
    "arabizi_generation": 3,
    "register_fidelity_fr_darija": 4,
    "code_switch": 4,
    "msa_fallback_probe": 4,
    "regional": 4,
}  # 24 prompts = notebook MAX_GEN_PROMPTS

# PPL slices: fertility-sample slice -> provisional slice name.
# 60 texts each = notebook MAX_PPL_TEXTS_PER_SLICE.
PPL_SLICES = {
    "darija_fw_filtered": "darija_arabic_web_NOT_HELDOUT",
    "codeswitch_web": "code_switch_fr_web_NOT_HELDOUT",
    "msa_fw": "msa_control_web",
    "fr_fw": "fr_control_web",
    "arabizi_authored": "arabizi_AI_AUTHORED",
    "codeswitch_authored": "code_switch_fr_AI_AUTHORED",
}
PPL_PER_SLICE = 60


def read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith('{"_')]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def main():
    rng = random.Random(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    seed_rows = read_jsonl(SEED_ITEMS)
    by_task = defaultdict(list)
    for r in seed_rows:
        if r["task"] in GEN_TASKS and r["script"] != "en":
            by_task[r["task"]].append(r)
    items = []
    for task, n in GEN_TASKS.items():
        pool = sorted(by_task[task], key=lambda r: r["id"])
        assert len(pool) >= n, f"{task}: only {len(pool)} items"
        for r in rng.sample(pool, n):
            items.append({
                "id": r["id"], "task": "generation", "seed_task": task,
                "slice": f"{r['script']}__{task}", "script": r["script"], "register": r["register"],
                "prompt": r["prompt"], "source": r["source"], "review_status": r["review_status"],
                "provisional": True,
            })

    samples = [json.loads(l) for l in FERTILITY_SAMPLES.read_text(encoding="utf-8").splitlines() if l.strip()]
    by_slice = defaultdict(list)
    for i, s in enumerate(samples):
        if s["slice"] in PPL_SLICES:
            by_slice[s["slice"]].append((i, s))
    ppl = []
    for src, name in PPL_SLICES.items():
        pool = by_slice[src]
        assert len(pool) >= PPL_PER_SLICE, f"{src}: only {len(pool)} texts"
        for i, s in sorted(rng.sample(pool, PPL_PER_SLICE), key=lambda t: t[0]):
            ppl.append({"id": f"{src}-{i:04d}", "slice": name, "text": s["text"],
                        "source_slice": src, "provisional": True})

    write_jsonl(OUT / "items.jsonl", items)
    write_jsonl(OUT / "ppl_text.jsonl", ppl)
    manifest = {
        "name": "darija-provisional-v0",
        "status": "PROVISIONAL - pipeline validation only, NOT eval evidence",
        "experiment": "EXP-20261219-04",
        "seed": SEED,
        "built_from": {
            "eval/items/seed_v0.jsonl": sha256(SEED_ITEMS),
            "docs/fertility-results/samples.jsonl": sha256(FERTILITY_SAMPLES),
        },
        "files": {
            "items.jsonl": {"sha256": sha256(OUT / "items.jsonl"), "rows": len(items),
                            "by_seed_task": dict(Counter(r["seed_task"] for r in items)),
                            "by_script": dict(Counter(r["script"] for r in items))},
            "ppl_text.jsonl": {"sha256": sha256(OUT / "ppl_text.jsonl"), "rows": len(ppl),
                               "by_slice": dict(Counter(r["slice"] for r in ppl))},
        },
        "caveats": [
            "All generation prompts are AI-drafted and unreviewed (DRAFT-NEEDS-NATIVE-REVIEW).",
            "Web PPL slices are human-written but drawn from likely training sources: not held out.",
            "No human-written Arabizi text exists in the repo yet; Arabizi PPL is AI-authored.",
            "Licences: FineWeb-2 / projenix Fineweb-Darija ODC-By 1.0 (+ Common Crawl terms); "
            "authored slices CC0 intent; seed items project-internal-draft. Upload only as a PRIVATE Kaggle Dataset.",
        ],
    }
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest["files"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
