# eval/loaders — public benchmark specs (eval-only)

Licences below restate `../../data/README.md` (checked 19 Dec 2026);
re-verify before use. **Nothing gated or non-commercial is downloaded
into this repo, ever.** Loaders write only to a cache outside the repo
(`~/.cache/darija-llm-eval/` by default) and only when run deliberately
by a human who has accepted the upstream terms.

| Set | Loader | Licence / access | Rules |
|---|---|---|---|
| TerjamaBench — 850 EN⇄Darija, Arabic + Arabizi (HF `atlasia/TerjamaBench`) | `public_sets.py: load_terjamabench()` | MIT, **gated** | Human must accept the HF gate first and set `DARIJA_EVAL_ACCEPT_TERJAMABENCH=1`. Eval-only, no redistribution, never train. Headline MT: chrF + BLEU + human sample (`../SPEC.md` §5). |
| FLORES+ `ary_Arab` — 3,001 sentences (github.com/openlanguagedata/flores) | `public_sets.py: load_flores_ary()` | CC BY-SA 4.0 | Eval-only by project rule. Attribution; share-alike applies to any published derivative. Never train. |
| Belebele `ary` — 900 RC questions (HF `facebook/belebele`) | `public_sets.py: load_belebele_ary()` | CC BY-SA 4.0 | As FLORES+. |
| DialectalArabicMMLU — Moroccan subset + MSA/EN controls | *spec only, no loader* | **Not in `data/README.md` licence table — unverified** | Do not load until licence is verified and recorded in `data/README.md`. Human-translated, parallel (landscape.md) — best knowledge control once cleared. |
| DarijaMMLU / DarijaHellaSwag | *no loader* | NC provenance unresolved | Not vendored. External eval-only use, if ever, must print the caveat with every number. |
| MAC / MTCD / DarijaBanking | *no loader* | No explicit licence found | Do not use until licence resolved. |

Loader output is mapped into the `../SPEC.md` §8 schema with upstream
`source`/`licence` preserved and `review_status` left as upstream
(never upgraded to our native-reviewed status), `canary` empty
(canary applies to our authored items only).

Field mappings in `public_sets.py` are written from the dataset cards'
documented structure as known at design time and are **unverified**
— the gated set has not been downloaded, and no set has been run
through these loaders yet. First run must print raw record keys and
fix the mapping before any number is trusted.
