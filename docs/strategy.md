# Strategy — Phase 0 design (19 Dec 2026)

## What "top" means, measurably
Beat/match named baselines on named sets, or don't claim it:
- DarijaMMLU: Qwen2.5-14B base 57.5% · ALLaM-7B 59.49% · Atlas/GemMaroc-27B 61.6%
- DialectalArabicMMLU Moroccan: Jais-2-8B 53.0% · Jais-2-70B 65.0% (mean of 19 open models 45.0%)
- TerjamaBench human top-score: Atlas-Chat-9B 50.21% · GPT-4o 67.22% · Claude-3.5-Sonnet 79.67% · Gemini-exp-1206 84.23%
- Plus our own: register fidelity, Arabizi, code-switch, regional slices (docs/eval-plan.md) — where frontier models are weakest and no open model is measured properly. **That is where "top" is winnable first.**

## Base model shortlist (Apache 2.0, fits Kaggle 16GB QLoRA)
Qwen3.5-4B/9B · Qwen3-4B/8B/14B · Gemma 4 E4B/12B · Ministral 3 8B/14B (French strength = code-switch hypothesis).
Pick by Darija probe (perplexity + generation authenticity on human-written Darija, fertility table), not English benchmarks. Avoid: Llama 4 (size + EU licence clause), Gemma 1–3 derivatives (terms), NC models (NileChat, Terjman) as bases. Read exact checkpoint LICENSE.

## Compute reality (checked 19 Dec 2026)
- Kaggle: 2× T4 16GB (P100 retired 15 Sep 2026), ~30 GPU-h/week, 12h sessions, 20GB saved disk, fp16 only (no BF16/FlashAttention-2 on Turing).
- One T4: QLoRA ≤14B, 16-bit LoRA ≤3B, full FT ≤~0.8B.
- Throughput planning bounds (published, inconsistent): 263–1,200 tok/s QLoRA 7–8B → ~28–130M tokens/week of full Kaggle quota. Measure our own tok/s session one.
- Escape hatches: Modal $30/mo credit, Lightning starter credits / rented A100 block for final runs. Colab free = unpublished quota, unreliable.
- Stack: Unsloth (+TRL/PEFT) on Kaggle, pinned versions, fp16, seq 2048, packing; TRL-standard data formats so recipe ports to Axolotl/LLaMA-Factory later.

## Method ladder (escalate only on ablation evidence)
1. **LoRA SFT baseline** (multiple ranks incl. high-rank ~256 like Atlas-Chat). Proven Darija route, cheap, less forgetting (Biderman et al. 2024: LoRA learns less, forgets less).
2. **High-rank / full SFT** if LoRA underfits register fidelity.
3. **Continued pretraining pilot** on modest high-quality native Darija/Arabizi/code-switch mixture + replay (FR/MSA/EN/math/code/safety) before any large synthetic corpus. NileChat proves CPT route at 98.57B words — not our budget; Tier B 100M-token mixture (docs/data-program.md §8.1), native-anchored, synthetic capped ≤ native share.
4. **Tokenizer surgery pilot** separately: R-BPE-style reuse vs vocab extension (ALLaM averaged-embedding init) vs no-change control, identical compute, downstream metrics — fertility alone never promotes.

## Data recipe — rawest material a top lab would start from
1. **Native text first**: filtered FineWeb-2 Darija (ODC-By), Moroccan Wikipedia (formal register — label it), DODa (CC BY-NC; approved for training 19 Dec 2026, so releases are non-commercial), PADIC (GPL — decide), social corpora only where licence resolves.
2. **Native-grounded synthetic** (Atlas-Chat/AryWiki pattern): generate QA/continuation/rephrasing *from* native Darija text, not translated English instructions as core. Translation for coverage only.
3. **Arabizi + code-switch construction**: transliteration pairs (TerjamaBench-style, human-reviewed), synthetic code-switch at plausible switch points with native review — never random word substitution.
4. **Filters**: MSA-leakage lexicon/classifier filter, dialect-authenticity spot-checks by native speakers, dedup, provenance tags.
5. **Risks**: dialect flattening toward MSA/Egyptian (highest), translationese, model collapse if iterating on own outputs, teacher-model terms (check before generating at scale; open Apache teacher = licence-safe but maybe weaker Darija), eval contamination (disjoint sources).

## Collaboration loop
ChatGPT as research critic on each design question (deeper-version prompt: what would a top professional do / rawest material / methods+tools / external proof), Muse executes and verifies. Decisions dated in experiments log.

## Data program (19 Dec 2026)
Full program: `docs/data-program.md`. Headline: clean native Darija ≈30–100M tokens (audit v0: FineWeb-2 ary is 1.94% Darija-dominant docs → ~37–67M tokens); billions exist only as a capped synthetic/translated/replay mixture. Teacher terms (OpenAI 20 Nov 2026, Anthropic 12 Nov 2026, Google 23 Mar 2026 — re-verify) bar training on frontier outputs incl. labels/selection: open Apache teachers only; ChatGPT/Claude critique loop must stay out of training data and data selection (provenance-separated).
