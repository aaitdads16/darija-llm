# Provenance tagging — schema v0 (19 Dec 2026)

Machine-readable schema: [`provenance.schema.json`](provenance.schema.json)
(JSON Schema draft 2020-12). One record per example, stored alongside the
example (JSONL sidecar or embedded `provenance` object). **No example enters
any pool without a valid record.** Validate with
`src/data_audit/validate_provenance.py`.

## Hard rules encoded in the schema

1. `pool: "train"` requires `licence_status` ∈ {`verified_permissive`,
   `share_alike`, `copyleft`, `non_commercial`} **and** `eval_contamination.checked = true`
   with `overlap = false`.
2. Share-alike / copyleft / non-commercial licences in the train pool require
   a dated `licence_decision` with `decision: "approved_train"`. No silent
   inclusion. Approved so far (Aymane, 2026-12-19): Moroccan Wikipedia,
   DODa text. Any `non_commercial` row in training makes the release
   non-commercial.
3. Gated / unclear / conflicting / eval-only-terms sources can only be
   `eval_only`, `quarantine`, or `excluded` — never `train`.
4. Synthetic / native-grounded-synthetic examples require `teacher_model`
   (name + terms checked date). Translationese and teacher terms are
   first-class risks (docs/strategy.md), so they are first-class fields.
5. `source.revision` is pinned (git sha / dump date). `main` is not a
   revision; licences and contents change.

## Fields

| Field | Meaning |
|---|---|
| `example_id` | `<source_id>:<upstream_id or sha256(text)[:16]>` |
| `text_sha256` | exact-text hash for dedup / contamination checks |
| `source` | dataset id, config, split, pinned revision, upstream id/url, retrieved date, `derived_from` |
| `licence` / `licence_status` | stated licence + our verified status (`verified_permissive`, `share_alike`, `copyleft`, `non_commercial`, `gated`, `conflicting`, `unclear`, `eval_only_terms`) |
| `licence_decision` | dated owner decision where required |
| `attribution` | string owed under ODC-By / CC BY, carried to release data card |
| `origin_type` | `native` / `translated` / `synthetic` / `native_grounded_synthetic` / `transliterated` / `unknown` |
| `teacher_model` | generator + licence/terms + checked date (synthetic only) |
| `script` | `arab` / `latn_arabizi` / `latn_fr` / `latn_en` / `mixed_arab_latn` / `tifinagh` / … |
| `language` | `ary`, `arb`, `ary+fra` (code-switch), … |
| `register` | `darija` / `msa` / `mixed_darija_msa` / `formal_darija_wiki` / `other_dialect` / `unknown` |
| `region` | Sadiqi varieties (`shamali`, `fassi`, `rabat_casablanca`, `marrakshi_agadiri`, `hassaniya`) or `unknown` — the honest default for web data |
| `filter_scores` | `{filter_name_version: score}` for every selecting filter |
| `quality` | human/native review + authenticity verdict |
| `dedup` | cluster id/size, representative flag, method |
| `pool` | `train` / `dev` / `eval_only` / `excluded` / `quarantine` |
| `eval_contamination` | checked?, method, overlap?, eval sets checked |
| `transforms` | ordered transform names+versions |

## Worked examples

Licence-clean native web doc (FineWeb-2, after lexicon filter + dedup +
contamination check):

```json
{
  "example_id": "HuggingFaceFW/fineweb-2:ary_Arab:<upstream-uuid>",
  "source": {"dataset_id": "HuggingFaceFW/fineweb-2", "config": "ary_Arab",
             "split": "train",
             "revision": "af9c13333eb981300149d5ca60a8e9d659b276b9",
             "retrieved": "2026-12-19"},
  "licence": "ODC-By-1.0", "licence_status": "verified_permissive",
  "attribution": "FineWeb-2 (Hugging Face), ODC-By 1.0; Common Crawl terms apply",
  "origin_type": "native", "script": "arab", "language": "ary",
  "register": "darija", "region": "unknown",
  "filter_scores": {"lexicon_filter_v0_darija_per100": 6.4,
                    "lexicon_filter_v0_msa_per100": 0.8,
                    "glotlid_ary_score": 0.91},
  "dedup": {"cluster_size": 1, "is_cluster_representative": true,
            "method": "fineweb2_minhash"},
  "pool": "train",
  "eval_contamination": {"checked": true, "overlap": false,
                         "method": "ngram13_vs_eval_sets_v0",
                         "eval_sets_checked": ["terjamabench", "flores_ary",
                                               "belebele_ary", "human_eval_v1"]},
  "transforms": ["lexicon_filter_v0"]
}
```

Share-alike doc (Moroccan Wikipedia — approved for training 2026-12-19):

```json
{
  "example_id": "wikimedia/wikipedia:20231101.ary:<page-id>",
  "source": {"dataset_id": "wikimedia/wikipedia", "config": "20231101.ary",
             "split": "train",
             "revision": "b04c8d1ceb2f5cd4588862100d08de323dccfbaa",
             "retrieved": "2026-12-19"},
  "licence": "CC-BY-SA-3.0+GFDL (card) / CC-BY-SA-4.0 (site text)",
  "licence_status": "share_alike",
  "licence_decision": {"decision": "approved_train", "decided_by": "Aymane",
                       "date": "2026-12-19",
                       "note": "see docs/data-audit-v0.md decision D2"},
  "origin_type": "native", "script": "arab", "language": "ary",
  "register": "formal_darija_wiki", "region": "unknown",
  "pool": "quarantine",
  "eval_contamination": {"checked": false, "overlap": false}
}
```

Eval-only gated set (never train, even though licence states MIT):

```json
{
  "example_id": "atlasia/TerjamaBench:<id>",
  "source": {"dataset_id": "atlasia/TerjamaBench", "revision": "<pinned-sha>",
             "retrieved": "2026-12-19"},
  "licence": "MIT", "licence_status": "gated",
  "origin_type": "native", "script": "mixed_arab_latn", "language": "ary",
  "pool": "eval_only",
  "eval_contamination": {"checked": true, "overlap": true,
                         "method": "is_eval_set"}
}
```

## Versioning

Schema changes bump the `$id`/title version and are logged here with date +
reason. Records carry the schema version implicitly via the pool build's
data card; do not silently reinterpret old records under a new schema.

- v0 — 19 Dec 2026 — initial schema (data audit v0, Track C).
