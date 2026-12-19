# Evaluation plan

Frozen before training. Human-written held-out set never touched by synthetic generation.

## Public benchmarks (controls + comparability)
- DialectalArabicMMLU Moroccan subset (+MSA/EN controls) — human-translated, parallel.
- DarijaMMLU + DarijaHellaSwag — large, machine-translated; note NC provenance.
- TerjamaBench EN→Darija (Arabic + Arabizi) — BLEU/chrF + judge + human.
- FLORES+ ary_Arab MT both directions. Belebele ary RC.
- Sentiment/topic/dialect-ID: MAC, MTCD, DarijaBanking (licence permitting eval use).

## Our suite (the differentiator)
Stratified by: script (Arabic / Arabizi / mixed), register (casual chat, formal, customer support, education), region (North, Casa/Rabat, Fes, Marrakech/Agadir, East, Hassaniya slice), code-switch type (FR insertion, full switch, Amazigh loanwords).
- **Register fidelity**: prompt in Arabizi → answer must stay Arabizi Darija; FR-Darija prompt → mirror mix; MSA-fallback rate (AL-QASIDA fidelity idea). This is frontier models' documented failure.
- **Perplexity** on held-out human Darija per script/region slice.
- **Generation judged by native speakers**: authenticity, fluency, cultural appropriateness rubric; blind A/B vs base model and vs frontier outputs; inter-annotator agreement reported.
- **Transliteration** Arabizi⇄Arabic accuracy (word acc + CER; published SOTA ~93% word acc Arabizi→Arabic, verify).
- **Tokenizer fertility table**: candidate tokenizers × identical Darija/Arabizi/FR/MSA/code-switch samples.
- **Retention**: FR/MSA/EN, math/code spot checks, safety behaviour — CPT must not destroy base abilities.
- **Contamination control**: eval sources disjoint from training/generation sources; canary strings in our set.

## Reporting
Every result: model version, data version, compute, seed, metric + CI where feasible, failure examples. Negative results logged, not buried.
