# Landscape — Darija NLP as of 19 Dec 2026

All entries checked 19 Dec 2026. Full licence table: `../data/README.md`.

## Headline findings
1. **No Darija foundation model from scratch at LLM scale.** Credible Darija LLMs are adaptations: Atlas-Chat/GemMaroc/SILMA/Fanar on Gemma, NileChat/GemMaroc-Darija on Qwen. DarijaBERT is encoder-only; Terjman is MT-only; "DarijaGPT" is an unmeasured product claim (no weights/card/benchmark found).
2. **No large, clean, native, permissively-licensed Darija corpus.** FineWeb-2 `ary_Arab` (2.37M docs, 844M words in the train split, audited in `data-audit-v0.md`; an earlier 6.1M-doc figure presumably included the filter rejects) collapses to ~1.9% Darija docs, ~30–75M tokens after MSA filtering (fw-darija 37,352 docs/75.3M tokens; projenix/Fineweb-Darija 46,534 docs). Atlaset (155M tokens) is much translated/synthetic, gated, no licence stated.
3. **Instruction data is translated/synthetic, Arabic-script, NC-contaminated.** Darija-SFT-Mixture (458K) warns subsets are non-commercial. No native human-authored Darija instruction set with clean licence found. Arabizi instruction/chat data essentially absent.
4. **Code-switching has no large text corpus**, though 46% of clips in Mozilla's 100h Darija speech set contain FR/EN switching. This is the differentiator opportunity.
5. **Tokenizer fertility is a real bottleneck.** Darija benchmark (2026, HF, not peer-reviewed): Qwen2.5 tokenizer 2.307 tokens/word vs 32k Darija-specific 1.274. R-BPE (EMNLP 2025) cut Arabic fertility 21–28% on Llama/Qwen/Command R. No peer-reviewed like-for-like Darija fertility table across current tokenizers — we will produce one.
6. **Regional variation barely annotated.** Sadiqi five varieties (Shamali, Fassi, Rabat/Casablanca, Marrakshi/Agadiri, Hassaniya); corpora cover Rabat/Fes (MADAR), Casablanca/Rabat (PADIC). North, Souss, Hassaniya largely absent.

## Models (measured vs marketing)
| Model | Base/size | Licence | Darija evidence |
|---|---|---|---|
| Atlas-Chat 2B/9B/27B | Gemma 2, LoRA r256, 458K instr | Gemma terms, gated | 61.6% DarijaMMLU (self-benchmark; size ambiguous in later report), 48.4% DarijaHellaSwag |
| GemMaroc 4B/27B; Qwen2.5-Darija 7/14/32B | Gemma 3 / Qwen2.5 LoRA | Apache tag — conflicts with Gemma terms for Gemma derivatives | GemMaroc-27B 61.6% DarijaMMLU, 60.5% HellaSwag; Gemma3-4B 32.8%→47.5% after TULU recipe |
| NileChat-3B | Qwen2.5-3B full CPT (~98.57B-word mixture) | qwen-research / CC BY-NC — NC | Palm judge 5.86 Moroccan vs 2.31 base; spBLEU 21.32 |
| ALLaM-7B-Instruct | from scratch | Apache metadata + separate licence file | 59.49% DarijaMMLU, 50.09% HellaSwag (GemMaroc table) |
| Jais-2-8B / 70B Chat | Arabic-first | Apache 2.0 | Moroccan DialectalArabicMMLU 53.0% / 65.0% |
| Qwen2.5-14B-Instruct (base) | — | Apache 2.0 | 57.5% DarijaMMLU before Darija tuning |
| Fanar-1-9B / Fanar-2-27B | Gemma CPT | Apache tag (read Gemma terms) | Gulf/Levantine/Egyptian listed; no Darija evidence |
| SILMA 9B / Kashif 2B | Gemma | Gemma terms | Arabic OALL; no official Darija score |
| DarijaBERT/-arabizi/-mix | BERT, ~100M tokens | unverified | encoder tasks, MTCD |
| Terjman MT family | 77M–1.3B seq2seq | CC BY-NC | TerjamaBench BLEU ≤25.00 |

Sources: aclanthology.org/2025.loreslm-1.2.pdf · arxiv.org/html/2505.17082v1 · arxiv.org/abs/2505.18383 · aclanthology.org/2026.lrec-1.251.pdf · model cards as linked in research notes.

## Benchmarks
- **DialectalArabicMMLU** (LREC 2026): 3,135 MCQs × 5 dialects + MSA + EN, human-translated. Moroccan lowest: 45.0% mean vs MSA 51.9%, EN 62.8%. Best parallel control.
- **DarijaMMLU** 22,027 MCQs, machine-translated (partly Claude 3.5); NC provenance unresolved. **DarijaHellaSwag** ~10k.
- **TerjamaBench**: 850 EN⇄Darija, Arabic + Arabizi, MIT, gated. Frontier human top-scores: Gemini-exp-1206 84.23%, Claude-3.5-Sonnet 79.67%, GPT-4o 67.22%, Atlas-Chat-9B 50.21%.
- **FLORES+ ary_Arab**: MT benchmark, CC BY-SA, never train on it. **Belebele ary**: 900 RC questions.
- ArabicMMLU/AraDiCE/ORCA: MSA/other dialects — controls, not Darija evidence.
- **No official Darija score from OpenAI/Anthropic/Google found.** AL-QASIDA (ACL 2025): models understand dialect better than produce it; main failure = answering in MSA.

## Gaps = our openings
Arabizi instruction data · code-switch corpus · native (not translated) SFT · regional slices · register-fidelity eval · clean-licence corpus · Darija fertility table · open TTS (none found; speech open total ~10–25h, Mozilla 100h is paid).
