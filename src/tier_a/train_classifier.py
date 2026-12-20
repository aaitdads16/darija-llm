"""Dialect/quality classifier v0 for Tier A (Phase 2, Track 2).

TF-IDF (word 1-2 grams, lexicon-folded text) + logistic regression,
trained on SILVER labels from the audit v0 lexicon filter:

  positives: lexicon `darija` docs from FineWeb-2 ary audit sample
             + lexicon-confirmed `darija` docs from projenix/Fineweb-Darija
               sample (ODC-By; same underlying Common Crawl text, deduped
               by upstream id against the ary sample)
  negatives: lexicon `msa` + `low_signal` from ary sample
             + `msa`/`low_signal` from arb_Arab MSA control sample
  excluded from training: `mixed` (ambiguous), `short`.
  Moroccan Wikipedia (CC BY-SA, decision D2 pending) is used ONLY as an
  external recall check, never as training data.

CIRCULARITY WARNING (also in docs/tier-a-seed.md): labels come from the
lexicon heuristic, so held-out metrics measure agreement with the lexicon,
not accuracy against native-speaker judgement. Native precision is
unmeasured until the hand-labelled spot-check (audit v0 §6 gate). The
classifier's job in the pipeline is to generalise/smooth the lexicon
signal (word-shape + context), not to certify Darija-ness.

No ChatGPT/Claude outputs are used anywhere in training data or selection
(data-program §6.1). Labels are deterministic lexicon outputs.

Outputs:
  data/raw/tier-a/classifier_v0.pkl        (gitignored model)
  data/tier-a/classifier_metrics.json      (metrics + threshold + config)

Usage: .venv/bin/python src/tier_a/train_classifier.py
"""
from __future__ import annotations

import hashlib
import json
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_audit"))
from common import AUDIT_RAW, OUT, RAW, SEED, clf_preprocess, fast_score  # noqa: E402
import lexicon as L  # noqa: E402

from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import (average_precision_score, confusion_matrix,  # noqa: E402
                             precision_recall_fscore_support, roc_auc_score)
from sklearn.pipeline import Pipeline  # noqa: E402

HELDOUT_FRAC = 0.20
TARGET_PRECISION = 0.90  # on ary_audit silver held-out (representative prevalence)


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def is_heldout(doc_id: str) -> bool:
    h = hashlib.sha256(f"{SEED}:{doc_id}".encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF < HELDOUT_FRAC


def build_labelled():
    rows = []  # dict(text, label, source, id, lex_class)
    seen_ids = set()
    ary = load_jsonl(AUDIT_RAW / "fineweb2_ary.jsonl")
    for r in ary:
        cls = L.classify(fast_score(r["text"]))
        seen_ids.add(r["id"])
        if cls == "darija":
            rows.append((r, 1, "ary_audit", cls))
        elif cls in ("msa", "low_signal"):
            rows.append((r, 0, "ary_audit", cls))
        else:
            rows.append((r, -1, "ary_audit", cls))  # mixed/short: eval slice
    arb = load_jsonl(AUDIT_RAW / "fineweb2_arb_msa_control.jsonl")
    for r in arb:
        cls = L.classify(fast_score(r["text"]))
        if cls in ("msa", "low_signal"):
            rows.append((r, 0, "arb_control", cls))
    proj = load_jsonl(AUDIT_RAW / "projenix_fineweb_darija.jsonl")
    n_proj_dup = 0
    for r in proj:
        if r["id"] in seen_ids:
            n_proj_dup += 1
            continue
        seen_ids.add(r["id"])
        cls = L.classify(fast_score(r["text"]))
        if cls == "darija":
            rows.append((r, 1, "projenix_sample", cls))
        # non-darija inside projenix selection: ambiguous, excluded
    return rows, n_proj_dup


def metrics_at(y, p, thr):
    pred = (p >= thr).astype(int)
    prec, rec, f1, _ = precision_recall_fscore_support(
        y, pred, average="binary", zero_division=0)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"threshold": round(float(thr), 4), "precision": round(float(prec), 4),
            "recall": round(float(rec), 4), "f1": round(float(f1), 4),
            "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn)}


def main():
    t0 = time.time()
    rows, n_proj_dup = build_labelled()
    train = [(r, y, s) for r, y, s, c in rows if y >= 0 and not is_heldout(r["id"])]
    held = [(r, y, s) for r, y, s, c in rows if y >= 0 and is_heldout(r["id"])]
    mixed = [r for r, y, s, c in rows if c == "mixed"]
    print("labelled:", Counter((s, y) for _, y, s, _ in rows if y >= 0),
          "projenix id-dups dropped:", n_proj_dup)
    print("train:", len(train), Counter(y for _, y, _ in train),
          "| held-out:", len(held), Counter(y for _, y, _ in held),
          "| mixed slice:", len(mixed))

    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=clf_preprocess,
                                  token_pattern=r"[^\W\d_]{2,}",
                                  ngram_range=(1, 2), min_df=3,
                                  max_features=100_000, sublinear_tf=True)),
        ("lr", LogisticRegression(C=4.0, class_weight="balanced",
                                  max_iter=1000, solver="lbfgs")),
    ])
    pipe.fit([r["text"] for r, _, _ in train], [y for _, y, _ in train])
    vocab = len(pipe.named_steps["tfidf"].vocabulary_)
    print(f"fitted in {time.time()-t0:.0f}s, vocab={vocab}")

    import numpy as np
    y_held = np.array([y for _, y, _ in held])
    p_held = pipe.predict_proba([r["text"] for r, _, _ in held])[:, 1]

    # Threshold rule: lowest threshold with precision >= TARGET_PRECISION
    # on the ary_audit held-out subset ONLY. Pooled precision is inflated
    # by projenix positives (prevalence ~100% there vs ~2% in ary), so
    # pooling would pick a far too permissive threshold.
    ary_idx = [i for i, (_, _, s) in enumerate(held) if s == "ary_audit"]
    sweep, sweep_ary = [], []
    chosen = 0.5
    for thr in [i / 100 for i in range(5, 100, 5)]:
        sweep.append(metrics_at(y_held, p_held, thr))
        sweep_ary.append(metrics_at(y_held[ary_idx], p_held[ary_idx], thr))
    ok = [m for m in sweep_ary if m["precision"] >= TARGET_PRECISION]
    if ok:
        chosen = min(m["threshold"] for m in ok)
    print("threshold sweep:", [(m["threshold"], m["precision"], m["recall"])
                               for m in sweep])
    print("chosen threshold:", chosen)

    per_source = {}
    for src in sorted({s for _, _, s in held}):
        idx = [i for i, (_, _, s) in enumerate(held) if s == src]
        ys, ps = y_held[idx], p_held[idx]
        entry = {"n": len(idx), "n_pos": int(ys.sum()),
                 "at_chosen": metrics_at(ys, ps, chosen)}
        if len(set(ys.tolist())) == 2:
            entry["roc_auc"] = round(float(roc_auc_score(ys, ps)), 4)
        per_source[src] = entry

    # External checks (never trained on): Wikipedia recall, mixed slice.
    wiki = load_jsonl(AUDIT_RAW / "wikipedia_ary_20231101.jsonl")
    wiki_texts = [r.get("text", "") for r in wiki]
    p_wiki = pipe.predict_proba(wiki_texts)[:, 1]
    wiki_words = [len(t.split()) for t in wiki_texts]
    long_idx = [i for i, w in enumerate(wiki_words) if w >= 200]
    p_mixed = pipe.predict_proba([r["text"] for r in mixed])[:, 1] if mixed else []

    # Top weighted features (sanity: should be Darija function words).
    feats = pipe.named_steps["tfidf"].get_feature_names_out()
    coef = pipe.named_steps["lr"].coef_[0]
    top_pos = [feats[i] for i in coef.argsort()[-30:][::-1]]
    top_neg = [feats[i] for i in coef.argsort()[:30]]

    metrics = {
        "model": "tfidf_word12_logreg_v0",
        "label_source": "silver: audit v0 lexicon filter (src/data_audit/lexicon.py)",
        "circularity_warning": ("Held-out metrics measure agreement with the "
                                "lexicon heuristic, NOT native-speaker "
                                "judgement. Native precision unmeasured."),
        "seed": SEED, "heldout_frac": HELDOUT_FRAC,
        "train_counts": {f"{s}:{'pos' if y else 'neg'}": n for (s, y), n in
                         Counter((s, y) for _, y, s in train).items()},
        "heldout_counts": {f"{s}:{'pos' if y else 'neg'}": n for (s, y), n in
                           Counter((s, y) for _, y, s in held).items()},
        "projenix_id_duplicates_dropped": n_proj_dup,
        "vocab_size": vocab,
        "config": {"ngram_range": [1, 2], "min_df": 3, "max_features": 100000,
                   "sublinear_tf": True, "C": 4.0, "class_weight": "balanced",
                   "preprocessor": "lexicon folding (diacritics strip, letter fold)"},
        "heldout_overall": {
            "roc_auc": round(float(roc_auc_score(y_held, p_held)), 4),
            "pr_auc": round(float(average_precision_score(y_held, p_held)), 4),
            "at_0.5": metrics_at(y_held, p_held, 0.5),
            "at_chosen": metrics_at(y_held, p_held, chosen),
        },
        "threshold_rule": (f"lowest threshold with precision >= "
                           f"{TARGET_PRECISION} on ary_audit silver held-out "
                           f"(representative ~2% prevalence; pooled precision "
                           f"is inflated by projenix positives)"),
        "chosen_threshold": chosen,
        "threshold_sweep_pooled": sweep,
        "threshold_sweep_ary_audit": sweep_ary,
        "heldout_per_source": per_source,
        "external_wikipedia_recall": {
            "note": "CC BY-SA, decision D2 pending; recall check only, not trained on",
            "n_articles": len(wiki),
            "frac_ge_chosen_threshold": round(float((p_wiki >= chosen).mean()), 4),
            "frac_ge_chosen_threshold_articles_ge200w":
                round(float((p_wiki[long_idx] >= chosen).mean()), 4) if long_idx else None,
            "n_articles_ge200w": len(long_idx),
        },
        "mixed_slice": {
            "n": len(mixed),
            "frac_ge_chosen_threshold":
                round(float((p_mixed >= chosen).mean()), 4) if len(mixed) else None,
            "mean_p": round(float(p_mixed.mean()), 4) if len(mixed) else None,
        },
        "top_positive_features": top_pos,
        "top_negative_features": top_neg,
        "fit_seconds": round(time.time() - t0, 1),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    with open(OUT / "classifier_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=1)
    with open(RAW / "classifier_v0.pkl", "wb") as f:
        pickle.dump({"pipeline": pipe, "threshold": chosen,
                     "metrics_file": "data/tier-a/classifier_metrics.json"}, f)
    print(json.dumps({k: metrics[k] for k in
                      ("heldout_overall", "chosen_threshold",
                       "external_wikipedia_recall", "mixed_slice")},
                     ensure_ascii=False, indent=1))
    print("top+:", top_pos[:15])
    print("saved", OUT / "classifier_metrics.json", RAW / "classifier_v0.pkl")


if __name__ == "__main__":
    main()
