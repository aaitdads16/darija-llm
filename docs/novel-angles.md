# Novel angles — testable hypotheses

Each: hypothesis, why it could be a genuine discovery, cheap experiment, kill criterion.

## H1. Register fidelity is trainable cheaply and is the real Darija gap
Frontier failure is answering in MSA/French, not comprehension (AL-QASIDA; 60-item code-switch diagnostic, Dec 2026). Hypothesis: small, high-quality register-mirroring SFT (Arabizi→Arabizi, code-switch→code-switch pairs) beats large translated SFT on native-judged authenticity at equal compute.
Experiment: 2 LoRA runs, equal tokens — translated instructions vs register-pair data; blind native A/B + MSA-fallback rate. Kill: no significant authenticity gain.

## H2. Tokenizer surgery pays for Darija specifically (Arabizi worst)
Qwen2.5 fertility 2.307 vs Darija 32k tokenizer 1.274 (2026 HF benchmark, audit needed). Hypothesis: R-BPE-style token reuse or +8–16k vocab extension with averaged-embedding init improves downstream Darija/Arabizi quality per training token, not just compression.
Experiment: identical CPT pilot, 3 arms (no-change / R-BPE / extension), same tokens+compute; downstream eval + fertility + FR/MSA regression. Kill: fertility improves, downstream doesn't.

## H3. Script-bridging curriculum: Arabizi↔Arabic as auxiliary task
Hypothesis: training with explicit transliteration pairs + script-tagged examples creates shared representations that transfer across scripts, beating script-separate data at equal size.
Experiment: SFT with vs without transliteration auxiliary; test cross-script transfer (train Arabic, test Arabizi and vice versa). Kill: no transfer delta.

## H4. Code-switch curriculum ordering
Hypothesis: curriculum Darija → FR-Darija code-switch → Arabizi code-switch beats shuffled mixture for register fidelity (switch-point grammar learned progressively).
Experiment: same data, ordered vs shuffled; code-switch slice eval. Kill: equal within noise across seeds.

## H5. MSA-leakage filtering of synthetic data is the quality lever
Hypothesis: synthetic Darija filtered by Darija-lexicon/classifier authenticity score produces measurably less MSA drift than unfiltered synthetic at equal size — quantifying dialect flattening.
Experiment: generate one synthetic set, train filtered vs unfiltered arms; MSA-fallback + native authenticity + Darija lexical density. Kill: filter doesn't move authenticity.

## Also worth probing
- Phoneme-normalized auxiliary representation (North African dialect encoder evidence, 2025) for generation.
- Regional conditioning tokens (north/centre/south/Hassaniya) vs unconditioned.
- Darija fertility table as a publishable artefact itself (none exists peer-reviewed).
