# Data — licence table (checked 19 Dec 2026)

⚠️ = non-commercial / research-only / gated / unclear. Verify again before any use; licences change.

## Usable with care (permissive)
| Dataset | Size | Script | Licence | URL |
|---|---|---|---|---|
| FineWeb-2 ary_Arab (+filtered fw-darija / projenix) | 2.37M docs / 844M words raw (train split, see docs/data-audit-v0.md); ~37–47K docs filtered | Arabic | ODC-By 1.0 | huggingface.co/datasets/HuggingFaceFW/fineweb-2 |
| TerjamaBench (EVAL ONLY) | 850 | Arabic+Aribizi | MIT, gated | huggingface.co/datasets/atlasia/TerjamaBench |
| FLORES+ ary (EVAL ONLY) | 3,001 sent | Arabic | CC BY-SA 4.0; HF copy gated; card: "should not be used as training data" | github.com/openlanguagedata/flores |
| Belebele ary (EVAL ONLY) | 900 Q | Arabic | CC BY-SA 4.0 | huggingface.co/datasets/facebook/belebele |
| PADIC (excluded from training, D1) | 6,400 sent/dialect | Arabic | GPLv3 (copyleft) | sourceforge.net/projects/padic |
| DODa-audio | 12,743 clips, 9h46 | Arabic+Latin | MIT stated, gated (verify) | huggingface.co/datasets/atlasia/DODa-audio-dataset |

## ⚠️ Restricted / unclear — do not use commercially without resolving
| Dataset | Why flagged |
|---|---|
| Atlaset (155M tok) | gated, no licence; ShareGPT/Alpaca/WizardLM components typically NC |
| Darija-SFT-Mixture 458K | card warns subsets non-commercial; "research artifact" |
| Lyte Moroccan-Darija-Instruct-573K | gated, provenance/licence unverified |
| MADAR | internal research/eval only, no redistribution/modification; commercial via CMU |
| DODa v2 / DODa-500K | CC BY-NC 4.0 per repo LICENSE file (checked 19 Dec 2026). **Approved for training by Aymane 19 Dec 2026** (data-audit-v0 D3), so the release is non-commercial |
| Casablanca speech (~48h, 8 dialects) | CC BY-NC-ND (conflicting catalogue entries) |
| Mozilla Darija speech 100.34h | paid commercial licence (reported >$26k), no redistribution |
| MTCD 64,222 / MAC 18,000 / DarijaBanking 7,200 | no explicit licence found |
| DART / NADI / MGB-5 / ADI17 | shared-task / unknown licence |
| DarijaBERT corpus | raw corpus release/licence unverified |
| Arabizi-Morocco 1.45M rows | CC-BY-NC, model-transliterated (synthetic) |
| DarijaMachaair >117K, DARIJA-C, ArDia | release/licence unverified |

## Owner licence decisions (Aymane, 19 Dec 2026)
- Moroccan Wikipedia (CC BY-SA): train, with attribution; processed text re-shared only under CC BY-SA.
- DODa text (CC BY-NC 4.0): train. Any model trained on it is released non-commercial only.
- PADIC (GPLv3): not trained on; internal tooling / dev only.

## Rules
- Provenance tag every training example (source, licence, native/translated/synthetic, script, region if known).
- Dedup at source level — Atlaset/LID/SFT mixtures repackage the same ~20 sources; headline sizes double-count.
- Eval sets (TerjamaBench, FLORES, Belebele, our human set) are never trained on.
