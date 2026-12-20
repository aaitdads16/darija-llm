# Data — licence table (checked 19 Dec 2026)

⚠️ = non-commercial / research-only / gated / unclear. Verify again before any use; licences change.

Licence decisions D1–D5 (PADIC, Wikipedia, DODa, fw-darija, projenix) were
accepted by the owner on 19 Dec 2026 (D3 later revised: DODa text approved for training) — see `../docs/decisions.md`. Statuses
below reflect those decisions; audit evidence in `../docs/data-audit-v0.md` §4.

## Usable with care (permissive / decided)
| Dataset | Size | Script | Licence | Status (19 Dec 2026) | URL |
|---|---|---|---|---|---|
| FineWeb-2 ary_Arab | train 2,365,405 docs / 843.5M words raw (audit-corrected; not 6.1M/1.74B); ~46k Darija-dominant docs / 25–29M words after our filter | Arabic | ODC-By 1.0 | **Train pool source** — reproduce selection ourselves at pinned revision, own filter + native spot-check (D5) | huggingface.co/datasets/HuggingFaceFW/fineweb-2 |
| Moroccan Wikipedia (Wikimedia dump direct) | 20231101: 8,087 articles / 1.14M words; live 21,280 articles / 5.35M words at audit | Arabic | CC BY-SA 3.0 + GFDL (card); CC BY-SA 4.0 (site text) | **Include as labelled `formal_darija_wiki` slice**, attribution + share-alike tracked per-slice on data card (D2). Do NOT use atlasia repack (gated, claims CC BY 4.0 — inconsistent) | huggingface.co/datasets/wikimedia/wikipedia |
| TerjamaBench (EVAL ONLY) | 850 | Arabic+Aribizi | MIT, gated | Eval only, never train | huggingface.co/datasets/atlasia/TerjamaBench |
| FLORES+ ary (EVAL ONLY) | 3,001 sent | Arabic | CC BY-SA 4.0; HF copy gated, card says "should not be used as training data" | Eval only, never train | github.com/openlanguagedata/flores |
| Belebele ary (EVAL ONLY) | 900 Q | Arabic | CC BY-SA 4.0 | Eval only, never train | huggingface.co/datasets/facebook/belebele |
| PADIC | 6,400 sent/dialect | Arabic | GPLv3 (copyleft) | **Eval/dev only** until a legal view exists; never train, never redistribute as training corpus (D1) | sourceforge.net/projects/padic |

## ⚠️ Restricted / unclear — do not use commercially without resolving
| Dataset | Why flagged |
|---|---|
| Atlaset (155M tok) | gated, no licence; ShareGPT/Alpaca/WizardLM components typically NC |
| Darija-SFT-Mixture 458K | card warns subsets non-commercial; "research artifact" |
| Lyte Moroccan-Darija-Instruct-573K | gated, provenance/licence unverified |
| MADAR | internal research/eval only, no redistribution/modification; commercial via CMU |
| DODa text / v2 / DODa-500K | CC BY-NC 4.0 per the repo's LICENSE file (checked 19 Dec 2026). **Revised D3: approved for training by Aymane; any model trained on it is released non-commercial only.** Keep rows separable; ~90% of DODa-500K is synthetic |
| DODa-audio (12,743 clips, 9h46, Arabic+Latin) | MIT stated on card but gated — **quarantine, metadata only** until access granted and terms re-verified on grant (D3) |
| sawalni-ai/fw-darija (37,352 docs) | gated, **no licence stated** — **excluded** (D4); cannot inherit ODC-By; do not download/budget |
| projenix/Fineweb-Darija (46,534 docs / 29.5M words) | ODC-By, but **not used as-is** — cross-check reference only; reproduce selection ourselves from FineWeb-2 (D5). Never double-count with our selection |
| atlasia/Moroccan-Darija-Wiki-Dataset | gated; card claims CC BY 4.0, inconsistent with Wikipedia CC BY-SA — **do not use**; take Wikimedia dump directly (D2) |
| Casablanca speech (~48h, 8 dialects) | CC BY-NC-ND (conflicting catalogue entries) |
| Mozilla Darija speech 100.34h | paid commercial licence (reported >$26k), no redistribution |
| MTCD 64,222 / MAC 18,000 / DarijaBanking 7,200 | no explicit licence found |
| DART / NADI / MGB-5 / ADI17 | shared-task / unknown licence |
| DarijaBERT corpus | raw corpus release/licence unverified |
| Arabizi-Morocco 1.45M rows | CC-BY-NC, model-transliterated (synthetic) |
| DarijaMachaair >117K, DARIJA-C, ArDia | release/licence unverified |

## Rules
- Provenance tag every training example (source, licence, native/translated/synthetic, script, region if known) — schema in `PROVENANCE.md`; share-alike/copyleft/conflicting licences in the train pool require a dated `licence_decision` (D1–D5 in `../docs/decisions.md`).
- Dedup at source level — Atlaset/LID/SFT mixtures repackage the same ~20 sources; headline sizes double-count. FineWeb-2 selection and projenix are the same underlying text — count once.
- Eval sets (TerjamaBench, FLORES, Belebele, our human set) are never trained on. PADIC is eval/dev only (D1).
- Gated / unclear sources (incl. fw-darija per D4) never enter the train pool. DODa text is the one approved NC source (revised D3); it makes releases non-commercial.
