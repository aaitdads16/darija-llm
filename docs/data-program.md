# Data Program — building a rich Darija dataset the frontier-lab way, honestly scaled

Status: design, 19 Dec 2026. Owner instruction: "create a really rich dataset the
same way OpenAI and Anthropic trained their models with billions of data — setup
also the same dataset for Moroccan Darija."
Constraints honoured throughout: no scraping that violates ToS/licences, no
contacting anyone, no spending, sourced claims only, uncertainty and legal lines
flagged. This document is not legal advice.

## 0. Headline answer

**The frontier-lab method is copyable. The frontier-lab volume is not, in native
Darija, because the raw material does not exist.**

- Frontier labs do not start from "billions of clean tokens." They start from a
  raw pool 10–100× larger than the final corpus and *throw most of it away*:
  GPT-3 cut 45 TB of compressed Common Crawl text to 570 GB after filtering
  (Brown et al., 2020); DCLM-Baseline keeps ~1.4% of Common Crawl documents
  (Li et al., 2024); RefinedWeb extracted 5T tokens and released 600B
  (Penedo et al., 2023). The method is: huge raw pool → language ID → heuristic
  filters → fuzzy dedup → model-based quality classifier → decontamination →
  deliberate mixture with upsampling of scarce high-quality sources → small,
  expensive human SFT/preference data on top.
- For Darija the raw pool itself is the binding constraint. FineWeb-2's
  `ary_Arab` train split is 2,365,405 documents / 843,523,994 words (audited
  in `data-audit-v0.md`; an earlier 6.1M-doc figure presumably folded in the
  `ary_Arab_removed` filter rejects), but dialect filtering collapses it: our
  audit labels 1.94% of documents Darija and 83.9% MSA, i.e. ~46k documents /
  ~25–29M words; an independent filtered derivative keeps 46,534 documents /
  29.5M words; another keeps 37,352 documents / ~75.3M tokens (gated, no
  licence stated) (see `data-audit-v0.md`, `landscape.md`,
  `../data/README.md`, checked 19 Dec 2026).
  **Realistic clean native Darija today: order 30–100M tokens, not billions.**
  Section 2 shows the arithmetic source by source.
- Therefore the program is: (a) squeeze the native pool properly (sentence-level
  extraction from the "mixed" bucket is the biggest untapped native win);
  (b) amplify with *native-grounded* synthetic and translation under strict
  ratio caps and verification; (c) buy quality where volume is impossible —
  a regional native-speaker panel writing SFT/preference/eval data, which is
  exactly where frontier labs also spend human money (InstructGPT: ~13k SFT
  demonstrations; LIMA: 1,000 curated examples moved a 65B model).
- **Recommended tier: 100M-token program** (Section 3), built as ~40–60M native
  + capped synthetic/translated/replay, feeding LoRA SFT first and a CPT pilot
  second, per `strategy.md`'s method ladder. A 1B-token corpus is buildable
  only as a synthetic-heavy artefact (≥85–90% non-native); it should be a
  later, evidence-gated decision, not the starting point, because dialect
  flattening and tail loss (model collapse) attack exactly what makes Darija
  data valuable.

---

## 1. How frontier labs actually build data (sourced)

### 1.1 Pretraining corpora: filter a web-scale pool, don't collect a clean one

| System | Date | Raw pool → kept | Key data moves |
|---|---|---|---|
| GPT-3 (Brown et al., NeurIPS 2020, arXiv:2005.14165) | 2020 | 45 TB compressed Common Crawl → 570 GB / 410B tokens filtered; trained 175B params on 300B tokens | Logistic-regression quality classifier (WebText/Wikipedia/books as positives vs raw crawl); MinHashLSH fuzzy dedup (−~10% size); benchmark decontamination attempt (a dedup bug left overlaps — post-hoc clean-subset evals needed); mixture upsampling: filtered CC 60% of training at 0.44 epochs, WebText2 22% (~3 epochs), books 16%, Wikipedia 3% at 3.4 epochs |
| RefinedWeb / Falcon (Penedo et al., arXiv:2306.01116) | Jun 2023 | 5T tokens extracted from Common Crawl → 600B released | Thesis: properly filtered+deduplicated web data alone beats curated corpora (The Pile). Trafilatura extraction from WARC, Gopher-style heuristic rules, deliberately *no* ML quality classifier (bias concern), MinHash fuzzy dedup over 5-grams |
| FineWeb (Penedo et al., arXiv:2406.17557) | 2024 | 96 Common Crawl snapshots → 15T English tokens | URL blocklist, fastText language ID (keep p(en) > 0.65), Gopher+C4+custom heuristic filters, MinHash dedup *per snapshot* (global dedup across snapshots removed up to 90% of older snapshots and did not help), PII anonymisation (emails/IPs). FineWeb-Edu: 460k pages scored for educational value by a large model → classifier → 1.3T-token subset; small models trained on it improved markedly (e.g. MMLU 33%→37% at 1.71B in reported ablations) |
| FineWeb-2 (Penedo et al., arXiv:2506.20920) | Jun 2025 | ~100 CC snapshots → 20 TB / 5B documents, 1,000+ languages | GlotLID language ID (1,880 languages, script-aware), per-language dedup (global per language, cluster size kept in metadata), per-language tuned heuristic filters, PII fixes, "rehydration": upsampling by duplication count + quality. Pipeline steps each ablated (LID, dedup, filtering, rehydration all improve downstream) |
| DataComp-LM / DCLM (Li et al., NeurIPS 2024, arXiv:2406.11794) | 2024 | 240T-token CC pool (2013–2022) → 3.8T-token DCLM-Baseline | Controlled benchmark: fixed training/eval, vary only data; 416 experiments. Central finding: **model-based quality filtering is the dominant intervention**, more than source mixing. Winner was a simple fastText bigram classifier (positives: 100k OpenHermes 2.5 + 100k ELI5; negatives: 200k RefinedWeb-reproduction docs), keeping top ~10% after heuristics+dedup; 7B model on 2.6T tokens → 64% MMLU 5-shot. Filtering-model details alone swung 7B MMLU 35%→44% |
| Llama 3 (Dubey et al., arXiv:2407.21783) | Jul 2024 (v3 Nov 2024) | ~15T multilingual tokens; flagship 15.6T | PII/safety domain removal; custom HTML parser preserving math/code; dedup at URL + document (global MinHash) + line level (lines seen >6× in a 30M-doc bucket dropped); heuristic filters (repeated n-grams, dirty words, token-distribution KL); model-based quality classifiers (fastText "would Wikipedia reference this", DistilRoBERTa trained on Llama-2 quality judgements); fastText LID over 176 languages with per-language dedup/filters; mixture ≈50% general knowledge / 25% math-reasoning / 17% code / 8% multilingual, chosen via knowledge classifier + small scaling runs; **annealing**: final phase upsamples high-quality code/math; data-mix candidates tested by annealing a half-trained 8B over 40B tokens with 30% candidate data. Synthetic code/reasoning data generated with execution/reward-model verification (~2.7M synthetic code examples); paper notes training on own unverified generations did not help |

Transferable lessons for Darija:

1. **The classifier is the product.** GPT-3, DCLM and Llama 3 all hinge on a
   learned quality/dialect classifier trained on a small curated positive set.
   Our equivalent positive set is a native-speaker-validated Darija seed
   (Section 5) — that seed is the single highest-leverage artefact in the
   whole program.
2. **Dedup is aggressive and multi-level** (URL, document MinHash, line,
   substring). Repeated text wastes compute and drives memorisation.
3. **Mixture > volume.** Scarce high-quality sources are upsampled several
   epochs; abundant noisy sources are subsampled below one epoch. This is the
   formal justification for repeating our small native set (Muennighoff et al.
   2023, arXiv:2305.16264: repeating up to ~4 epochs is almost as good as fresh
   data; returns decay toward ~16 epochs and approach zero by ~40).
4. **Decontamination is designed in, and still fails sometimes** (GPT-3's bug).
   Eval sources must be excluded by construction and checked by n-gram overlap
   (Section 8), not by intention.
5. **Curriculum/annealing**: end training on the highest-quality slice. For us:
   anneal CPT/SFT on human-written native data last.

### 1.2 Post-training data: small, human, expensive — then synthetic at scale

- **InstructGPT** (Ouyang et al., 2022, arXiv:2203.02155): ~13k human-written
  SFT demonstrations, ~33k prompts with human rankings for the reward model,
  ~31k PPO prompts, ~40 contractors. A 1.3B InstructGPT was preferred over the
  175B base GPT-3 — alignment data quality beat 100× parameters.
- **LIMA** (Zhou et al., 2023, arXiv:2305.11206): 1,000 carefully curated
  prompt–response pairs fine-tuned a 65B model to strong alignment; knowledge
  comes from pretraining, format/register from a small SFT set. Directly
  relevant: register fidelity is an SFT-data problem, and 1–10k excellent
  native examples may matter more than 458k translated ones.
- **Llama 2** (Touvron et al., 2023): 27,540 human SFT examples; >1M human
  preference comparisons over iterative RLHF rounds. **Llama 3** post-training:
  SFT → rejection sampling → DPO, iterated in rounds, with synthetic data
  filtered by reward models and execution feedback.
- **Constitutional AI / RLAIF** (Bai et al., Anthropic, Dec 2022,
  arXiv:2212.08073): the model critiques and revises its own outputs against a
  written list of principles (supervised phase), then AI preference labels
  train a preference model for RL (RLAIF), replacing human harmfulness labels.
  Lesson for us: a written "constitution" for Darija register (answer in the
  user's script/register, don't collapse to MSA, preserve regional forms,
  code-switch like a Moroccan, not like a textbook) can generate critique/
  revision and preference signals — *but only with a teacher whose terms allow
  training on its outputs* (Section 6; frontier APIs currently do not).
- **Self-Instruct-style synthetic instruction data** (Wang et al., 2023) and
  its descendants (Alpaca/ShareGPT/WizardLM lineages) are why so much open
  instruction data is NC-contaminated — already flagged in `../data/README.md`
  for Atlaset and Darija-SFT-Mixture. Synthetic scale without licence hygiene
  creates data you cannot ship.

### 1.3 What "billions" actually bought the labs

GPT-3: 300B training tokens (2020). Llama 3: 15.6T (2024) — a ~50× increase in
four years, overwhelmingly English/multilingual web text, code and math, with
multilingual at ~8% of the mix and Darija an unreported sliver of that. The
labs' advantage is not a secret recipe; it is (a) a web that is ~41% English
vs ~0.67% Arabic of all kinds in Common Crawl (CLD2 primary-language share,
Common Crawl statistics, checked Dec 2026), and (b) compute to filter and train
at that scale. Neither transfers to Darija by wishing. What transfers is the
pipeline discipline and the post-training economics.

---

## 2. Honest Darija raw-material quantification

Conventions: "words" = whitespace tokens as reported by sources; "tokens" =
subword tokens. Darija fertility measured in `landscape.md`: 1.274 tokens/word
(32k Darija-specific tokenizer) to 2.307 (Qwen2.5) — so 1 word ≈ 1.3–2.3
tokens depending on tokenizer. Usable-fraction estimates are labelled
**[estimate]** with reasoning; everything else is sourced as cited. Licence
detail lives in `../data/README.md` (checked 19 Dec 2026) and is summarised,
not re-litigated, here.

| Source | Raw size (sourced) | Script | Licence / ToS | Usable native-Darija fraction **[estimate]** + reasoning |
|---|---|---|---|---|
| FineWeb-2 `ary_Arab` (96 CC snapshots, 2013–Apr 2024) | 2,365,405 docs / 843,523,994 words / 2.87 GB parquet (train split, audited in `data-audit-v0.md`; the earlier 6.1M-doc / 1.74B-word figure presumably included the `ary_Arab_removed` filter rejects) | Arabic | ODC-By 1.0 + Common Crawl terms; dataset licence grants no rights in the underlying pages | Our audit (30k-doc cluster sample): 1.94% of docs Darija (95% CI 1.72–2.23%), 3.44% of words, 83.9% MSA, 0.55% mixed, 13.7% low-signal → ~46k docs / ~23–36M native words before quality filtering **[estimate]**; projenix's independent filter keeps 46,534 docs / 29.5M words. At measured Qwen3.5/Ministral fertility (~2.05 tokens/word) that is **~47–74M tokens, central ~52–60M**, before quality/PII filtering. Sentence-level extraction from the mixed and low-signal buckets is the main upside, yield unmeasured. **~30–75M tokens** remains the planning range |
| Common Crawl direct (`ary` mining beyond FineWeb-2) | Arabic (`ara`, all varieties) ≈0.67–0.69% of crawl pages (CLD2, 2026 snapshots); CLD2 has no reliable Darija class | Arabic + Latin | CC terms of use; respect robots/opt-outs; page copyright unchanged | FineWeb-2 already mined ~96 snapshots with GlotLID. Newer snapshots + Arabizi mining (Latin-script Darija currently mislabelled as French/English/`ary_Latn` — **unverified, needs a measurement pass**) might add low tens of percent, not multiples **[estimate]**. Anyone promising 10× from "just crawl more" must show the dialect-filter survival rate |
| OSCAR (to 23.01) / CulturaX (mC4+OSCAR) / MADLAD-400 / HPLT 2.0 | CulturaX Arabic: 74.0M docs / 69.4B tokens; MADLAD-400: 419 languages, 2.8T clean tokens total; HPLT 2.0 Arabic (`ara_Arab`): 82.7M docs / 48.1B words | Arabic (no Darija split in CulturaX/HPLT; MADLAD has document-level LangID over 419 languages) | OSCAR CC0 covers packaging/metadata only, not text; CulturaX follows mC4/OSCAR terms, gated; MADLAD ODC-By (card also says CC-BY-4.0 — resolve before use); HPLT CC0 packaging | These are the *same Common Crawl/Internet Archive pool* re-filtered. AraMix (2025) merged seven Arabic corpora: 442B input tokens → 178B after MinHash dedup, i.e. ~60% cross-corpus redundancy. Incremental *unique* Darija beyond FineWeb-2: plausibly +20–50% after cross-dedup **[estimate]**, at real engineering cost. Worth one mining pass with our dialect classifier over `ara` subsets; not a volume solution |
| Moroccan Wikipedia (`ary`) | ~21k articles (Wikimedia list, late 2026; 10.5k in Apr 2025); a 2024 extraction of 6,754 articles = 1.15M tokens | Arabic | CC BY-SA (attribution + share-alike on the text) | ~3–5M tokens at current size **[estimate by scaling]**, formal/encyclopedic register, substantial bot/template content documented in the literature. Usable as labelled formal-register native text + seed positives; **not** conversational Darija. Share-alike obligations must be tracked in the licence ledger |
| Speech corpora + ASR transcripts | Mozilla Darija conversational: 100.34 h, 8,551 clips, 114 speakers, human-corrected transcripts (Dec 2026 listing); DODa-audio: 12,743 clips, 9h46, Arabic+Latin transcripts; Casablanca: ~48 h across 8 dialects; MoulSot: ~80 h selected from 51 Moroccan YouTube channels (rights status unclear) | Arabic (+Latin for DODa) | Mozilla: paid commercial licence (reported >$26k), no redistribution; DODa-audio: MIT stated, gated — verify; Casablanca: CC BY-NC-ND (conflicting entries); YouTube-derived: platform ToS + creator copyright — **not usable without rights** | Speech is ~130–160 words/min **[estimate]** → 100 h ≈ 0.8–1.0M words ≈ 1–2M tokens. Even 1,000 h of licensed, consented speech ≈ 10M tokens. 1B words of speech ≈ 100,000+ hours. Speech transcripts are gold for register/code-switch (46% of Mozilla clips contain FR/EN switching, per `landscape.md`) and negligible for volume. ASR on unlicensed audio does not launder rights |
| Subtitles (OpenSubtitles/OPUS) | Large for MSA/EN/FR; Darija subtitle volume unverified and believed small | Mostly Arabic (MSA) | OpenSubtitles terms: non-commercial/scientific use, commercial use prohibited; OPUS ODC-By covers compilation, not subtitle text; underlying dialogue is copyrighted | Mostly MSA translations of foreign dialogue — wrong register, wrong provenance, NC. **Excluded from the commercial-clean corpus**; at most a research-only register reference. Do not build on it |
| Forums / social (Facebook, Instagram, X, TikTok, YouTube comments, WhatsApp) | Latent volume is genuinely large — this is where written Darija/Arabizi actually lives | Arabizi + Arabic + FR code-switch | **Scraping prohibited by ToS**: X (crawling/scraping without prior written consent expressly prohibited), Meta (no automated collection without prior permission), YouTube (no automated access except search-engine robots.txt carve-out / prior written permission), TikTok/Reddit similar. Plus user copyright, privacy law, minors' data | **Usable fraction via scraping: zero — not allowed.** Lawful routes only: official APIs under their terms (which generally forbid training use / require deletion), licensed datasets, or consented donation (Section 7 panel writing/recording their own text). This is the single biggest "billions exist but are not ours" trap |
| Books / news / press | Moroccan press is overwhelmingly MSA/FR; Darija books exist but are a small catalogue | Arabic / Latin | Copyright (life+ terms); no Darija public-domain book corpus of scale found | Without licences: zero. Licensed news would still be mostly MSA — useful as replay, not native Darija. Public-domain/classical texts are not Darija |
| Existing Darija datasets (Atlaset 155M tokens, Darija-SFT-Mixture 458K, Arabizi-Morocco 1.45M rows, MTCD/MAC/etc.) | Headline sizes double-count the same ~20 sources (per `../data/README.md`) | Arabic mostly | Gated/no licence/NC/conflicting — see licence table | Not a clean foundation. Usable only where a specific subset's licence resolves, with provenance tags; never as the core. Their *existence* proves the amplification ratio others needed: Atlaset's 155M tokens are already mostly translated/synthetic |

### 2.1 The arithmetic, stated plainly

- Clean native Darija text obtainable today under permissive terms:
  **~30–100M tokens** (web-filtered core 30–75M + Wikipedia ~3–5M + licensed
  speech transcripts ~1–2M + sentence-level mixed-bucket extraction upside).
  High-quality *conversational/instruction* native text inside that: far less,
  plausibly <1M tokens **[estimate]** — web Darija skews comments, lyrics,
  forums-that-survived, and SEO spam.
- 1B native tokens would require **10–30× the entire cleaned native web
  presence**, or ~100,000 hours of transcribed speech, or scraping social
  platforms against their terms. None is available lawfully at any budget we
  have; the first two are not available at any budget, full stop, because the
  text was never written down in crawlable form. Darija is primarily spoken;
  when written, it is written inside closed platforms.
- Conclusion: **"billions of Darija tokens" can only ever mean billions of
  tokens in a Darija-centred mixture** — native core + native-grounded
  synthetic + translation + Arabizi/code-switch construction + MSA/FR/EN
  replay. The honest engineering question is the amplification ratio and its
  failure modes (Section 3), not how to find native billions.

---

## 3. Token-budget tiers: 10M / 100M / 1B+

Chinchilla reference (Hoffmann et al., 2022): compute-optimal pretraining
≈20 tokens/parameter; training FLOPs ≈ 6·N·D. Modern practice over-trains
small models far beyond Chinchilla for inference economics (Llama 3 8B saw
15T tokens). For *adaptation* (LoRA/CPT on a 4–14B Apache base, per
`strategy.md`), tokens/parameter of the full model is not the constraint —
register shift per token and forgetting are. All compute figures below are
**[estimates]** from the 6ND formula and `strategy.md`'s Kaggle bounds
(~30 GPU-h/week; 263–1,200 tok/s QLoRA 7–8B → ~28–130M tokens/week of full
quota; measure our own tok/s in session one).

### Tier A — 10M tokens: the native seed tier (do first, regardless)

- Composition: ~100% native/human. Filtered FineWeb-2 Darija high-precision
  slice + Wikipedia (labelled formal) + DODa transcripts (if licence verifies)
  + panel-written SFT/eval (Section 7) + Arabizi pairs.
- What it supports: dialect/quality classifier training (the DCLM lesson),
  tokenizer fertility work, LoRA SFT baseline, eval harness calibration.
  From-scratch Chinchilla equivalent: a ~500M-param model — not the plan;
  as adaptation data for a 4–9B base it is the highest-value 10M in the program.
- Compute: days on Kaggle quota. Failure mode: none structural; risk is
  overfitting SFT format if SFT slice is templated — mitigate with task/register
  diversity quotas.

### Tier B — 100M tokens: the recommended program tier

- Composition **[target]**: 40–60M native (full filtered web core + mixed-bucket
  sentence extraction + transcripts + human), 20–30M native-grounded synthetic,
  10–15M Arabizi/code-switch construction, 5–10M translated coverage,
  10–15M MSA/FR/EN/math/code/safety replay. Amplification ratio ≈1–1.5
  synthetic+translated tokens per native token.
- What it supports: meaningful CPT pilot on a 4–8B base (12–25 tokens/param of
  adaptation) + SFT + preference tuning; from-scratch nominal Chinchilla size
  ~5B params, but a from-scratch model on this mixture would still lack the
  world knowledge/code/math a pretrained base carries — adaptation remains the
  right route. Native data seen ~2–4 epochs via upsampling (within
  Muennighoff's near-free repetition zone).
- Compute **[estimate]**: Kaggle QLoRA throughput bounds imply ~1–4 weeks of
  full quota per 100M-token pass — feasible but quota-fragile; a rented A100
  block does a 4B full-FT 100M pass in roughly 15–30 GPU-hours (6·4e9·1e8 =
  2.4e18 FLOPs; at ~125 TFLOPS effective, ~5.3 h ideal, 2–3× real-world
  overhead, plus checkpointing/eval). Get quotes before committing; no
  spending is authorised by this document.
- Failure modes: synthetic slice starts to set the register if its share or
  epoch count creeps; MSA leakage via translated data; regional flattening
  toward Casablanca/Rabat norms. Mitigations: ratio caps (Section 8),
  authenticity gating (Section 6), regional quotas in seed and eval.

### Tier C — 1B+ tokens: synthetic-heavy, evidence-gated, not now

- Composition forced by arithmetic: ≤100M native (≤10%), ≥900M
  synthetic/translated/replay. Amplification ≥9:1. To keep native influence,
  native slice must repeat ~10+ epochs — deep into Muennighoff diminishing
  returns and memorisation risk — or accept a corpus that is 90% model-written.
- What it supports: long CPT of a 4–14B base (70–250 tokens/param), or a
  from-scratch ~50B Chinchilla-nominal model whose "knowledge" would largely
  be teacher-model knowledge at one remove. Neither is justified until Tier B
  ablations show data volume, not data quality/register, is the bottleneck.
- Compute **[estimate]**: Kaggle: ~8–36 weeks of full quota per pass — not a
  plan. Rented: 4B full-FT 1B tokens ≈ 2.4e19 FLOPs ≈ 50+ ideal A100-hours,
  realistically several hundred GPU-hours with overhead/eval/restarts;
  multi-GPU days-to-weeks and a real budget decision for the owner.
- Failure modes (the core risk of this tier):
  - **Dialect flattening**: teacher models default to MSA-leaning, Egyptian-
    contaminated, Casablanca-flavoured "generic Darija"; regional lexicon,
    Arabizi spelling diversity and code-switch patterns — the tails — are
    exactly what synthetic generation under-samples.
  - **Model collapse**: Shumailov et al. (*Nature*, 2024) show indiscriminate
    training on recursively generated data irreversibly loses distribution
    tails; follow-up work shows keeping real data in the mix largely prevents
    it — which is precisely what a 9:1 ratio undermines. Early collapse is
    invisible in headline metrics while rare forms disappear.
  - **Translationese**: translated instructions carry English/FR discourse
    structure; models learn to answer Darija prompts like translated manuals.
  - **Teacher-terms contamination**: at 1B scale the temptation to use
    frontier APIs is strongest and their terms most clearly prohibit it
    (Section 6).
- Mitigations if ever pursued: hard native-anchor floor (native ≥25–30% of
  *gradient tokens* via upsampling, accepting repetition cost), synthetic
  generated only from native seeds (continuation/QA/rephrasing of real text,
  never free-running), diversity metrics tracked per release (distinct-n,
  regional-lexicon recall, Arabizi variant entropy), native holdout perplexity
  + human authenticity as release gates, and a kill criterion if Tier B
  ablations show synthetic share hurting register fidelity.

**Recommendation: fund Tier A immediately (it is mostly engineering + panel
design), build Tier B as the program, and treat Tier C as a Phase-5 decision
requiring ablation evidence that volume is the binding constraint.**

---

## 4. Lawful web/social collection — capturing how Moroccans actually write, without scraping what we may not

Owner addition (19 Dec 2026): scrape Moroccan web/social — YouTube, Instagram,
Facebook, Moroccan websites, everything — so the model talks like a real
Moroccan, language mixing included. The linguistic instinct is correct:
Arabizi and Darija↔French code-switching live in social/messaging text, not in
encyclopedias (Samih & Maier's 223k-token code-switched corpus, LREC 2016, was
built from blogs/forums; 46% of Mozilla's Darija speech clips contain FR/EN
switching). The collection method must be the lawful version below. This
section is the design; it authorises no collection by itself, and no
contacting/spending is implied.

### 4.1 What we CAN collect

1. **Already-crawled open corpora**: FineWeb-2 `ary_Arab` (and a measurement
   pass on `ary_Latn`/Arabizi mislabelled as FR/EN), OSCAR, CulturaX, MADLAD-400,
   HPLT `ara` subsets mined with our dialect classifier, Common Crawl snapshots
   under CC terms. These already contain Moroccan websites, blogs, forums and
   comment sections that were publicly crawlable — the lawful residue of "the
   Moroccan web." Dataset licences (ODC-By etc.) cover the compilation, **not**
   the underlying page copyright: internal research/training use with
   provenance + takedown process; **no redistribution of raw copyrighted text**
   as a dataset product.
2. **Moroccan public websites, crawled politely ourselves** where needed to
   fill gaps (e.g. Darija blogs, lyrics sites with clear terms, public
   forums): respect `robots.txt` and site terms, identify the crawler, rate
   limit, no login/paywall circumvention, honour opt-outs/takedowns, store
   provenance (URL, date, robots status). Copyright still applies to the text:
   research use, no raw redistribution, and a licence ledger entry per domain
   class. News sites: mostly MSA/FR — replay value, not native Darija.
3. **YouTube via official routes only**: YouTube Data API for metadata/
   discovery; captions only where the API terms and the rights holder allow
   the intended use. Note the hard limit: YouTube API Services terms are
   widely implemented as **prohibiting use of API data (including captions) to
   train ML models**, and the YouTube ToS bans automated access (robots/
   scrapers) except search-engine robots.txt carve-out or prior written
   permission. So: API for *discovery and measurement* (how much Darija content
   exists, which channels), captions for training **only** with creator
   permission/licence or a Creative Commons licence on the video, verified
   per channel. Auto-captions are also MSA-biased ASR output — register-poison
   even where legal.
4. **Public datasets with resolved licences** (Section 2 table; `../data/README.md`).
5. **Permissioned community contributions**: donated chats/voice notes with
   informed consent from *all* participants, panel-written text (Section 7),
   creator-licensed transcripts. This is the lawful substitute for scraping
   WhatsApp/Instagram DMs and comment sections — same signal, with consent.
6. **Speech corpora** under their licences (DODa if MIT verifies; Mozilla
   100 h only if purchased — a budget decision, not assumed).

### 4.2 What we will NOT do

- **No bypassing login walls, paywalls or technical measures**; no fake
  accounts; no scraping Instagram/Facebook/X/TikTok/YouTube in violation of
  their terms (Meta: no automated collection without prior permission; X:
  scraping without prior written consent expressly prohibited; YouTube: no
  automated access beyond the robots.txt search-engine carve-out; TikTok/
  Reddit similar — terms as summarised in Nov 2026 legal guides, re-verify
  before any collection). "Publicly visible" ≠ licensed for training, and
  logged-in scraping is exactly what Meta's terms were read to prohibit in
  *Meta v. Bright Data* (Jan 2024).
- **No personal-data harvesting**: no collecting profiles, friend graphs,
  locations, phone numbers, photos, or private/personal content; no doxxing;
  no minors' data. Social text is saturated with PII even when public.
- **Morocco Law 09-08** (Dahir 1-09-15, 18 Feb 2009): personal data = any
  information relating to an identified/identifiable person, including sound
  and image; processing must be fair/lawful, for specified explicit legitimate
  purposes, minimal, time-limited; consent is the default ground; processing
  must be declared to the CNDP in advance (authorisation for sensitive data,
  CIN numbers, purpose change, file interconnection); fines MAD 10k–300k,
  doubled for legal entities, with imprisonment for some offences (law as
  summarised Oct 2026). Scraping Moroccans' social posts to train a model is
  processing without consent or declaration — squarely inside this law.
  GDPR-style risk adds on top for Moroccan diaspora in the EU and any EU-based
  processing/hosting. **Design consequence**: personal data is excluded by
  pipeline (Section 5 PII filters), donated data carries consent + CNDP
  declaration review before collection starts, and a lawyer reviews the
  program before any human-data collection — flagged, not assumed away.
- **No copyright laundering**: ASR-transcribing unlicensed video, translating
  copyrighted text, or synthetic paraphrase of scraped text does not create
  rights. OpenSubtitles/OPUS stays excluded (non-commercial terms).

### 4.3 Per-source plan

Yield figures are **[estimates]** to be replaced by measurement passes;
"signal" = Darija/Arabizi/code-switch density, the priority.

| Source | Access method | Licence/ToS status | Est. Darija/Arabizi/code-switch yield | PII risk | Filter pipeline |
|---|---|---|---|---|---|
| FineWeb-2 `ary_Arab` + mixed bucket | Download (ODC-By) | Compilation licensed; page copyright remains; no raw redistribution | 30–75M tokens native; code-switch present but diluted; Arabizi absent (Arabic script only) | Medium (comments, names, phones) | Sentence-level dialect extraction → lang-ID → MSA-leakage filter → dedup → PII/toxicity → quality classifier (Section 5) |
| FineWeb-2 `ary_Latn` / FR/EN subsets (Arabizi hunt) | Download + classifier mining | As above | **Unknown — measurement pass required**; potentially the largest lawful Arabizi pool **[estimate: low millions of tokens if present]** | Medium | Arabizi detector (digit-letters 3/7/9, Darija lexicon) → FR separation → same pipeline; preserve spelling variants |
| OSCAR / CulturaX / MADLAD-400 / HPLT `ara` | Download; MADLAD licence conflict to resolve | Packaging/compilation terms vary; text rights not granted | +20–50% unique native beyond FineWeb-2 after cross-dedup **[estimate]** | Medium | Cross-corpus MinHash dedup first, then same pipeline |
| Common Crawl newer snapshots | CC index/WARC under CC terms | CC terms; robots-respecting crawl already done by CC | Incremental; Arabizi in `.ma`/blog domains **[estimate: low tens of %]** | Medium | Domain/language pre-filter → extraction → same pipeline |
| Moroccan public websites (own crawl) | Polite crawler, robots.txt + terms respected, identified UA, rate-limited | Site terms + copyright; research use; no raw redistribution; takedown honoured | Targeted: Darija blogs/forums/lyrics; small volume, high signal **[estimate: 1–10M tokens]** | Medium–high (forum usernames) | Per-domain allowlist with licence-ledger entry → extraction → same pipeline + username stripping |
| YouTube (Moroccan creators) | Data API for discovery/metadata; captions/audio only with creator permission or CC licence | API terms: no ML training on API data; ToS: no scraping; creator copyright | Latent: large (podcasts, vlogs, comedy = prime code-switch); lawful yield = only permissioned channels **[estimate: 0 until permissions exist; then ~1M tokens per 100 h]** | High (faces, voices, names) | Permission ledger per channel → transcript (human-corrected) → diarisation → PII scrub → register tagging |
| Facebook / Instagram / X / TikTok | **No scraping.** Official APIs only where terms permit the use (generally they do not permit training corpora) | ToS prohibit automated collection; user copyright; Law 09-08/GDPR | Latent: largest Arabizi/code-switch pool; **lawful yield via scraping: zero** | Very high | n/a — replaced by donated/consented data below |
| Donated chats / voice notes (consented) | Community donation with informed consent of all parties; CNDP declaration review first | Consent-based licence from donors; Law 09-08 compliance designed in | Small volume, **highest signal** (real Arabizi + switching + regional forms) **[target: 1–5M tokens over program life]** | High by nature → minimisation, anonymisation, withdrawal right | Consent verification → anonymisation (names/numbers/places) → script/register tagging → human spot-check |
| Panel-written text (Section 7) | Commissioned writing under contract | Work-for-hire/licence in contract | Controlled volume; SFT/preference/eval, not bulk CPT | Low (by design) | Guidelines → gold-item QC → agreement checks |
| Speech corpora (DODa; Mozilla if bought) | Download / purchase | DODa MIT stated (verify); Mozilla paid, no redistribution | 1–2M tokens transcripts; code-switch-rich | Medium (voices = biometric-adjacent) | Transcript cleaning → PII scrub → register tags |

**Priority order for code-switch/Arabizi signal**: (1) Arabizi hunt in
FineWeb-2/CC Latin subsets — lawful, immediate, measurable; (2) mixed-bucket
sentence extraction; (3) donated chats + panel writing — small but gold;
(4) permissioned YouTube creators — slow, relationship-based, later phase;
(5) synthetic code-switch grounded in (1)–(4) seed (Section 5.7). Instagram/
Facebook scraping is not on the list at any priority.

---

## 5. Quality pipeline specification

Design principle (from DCLM/FineWeb-2): every stage is ablated on downstream
register-fidelity + native-holdout metrics, not tuned by vibes. Thresholds
below are **starting points to tune**, not validated values.

### 5.1 Language/dialect ID (Darija vs MSA vs other Maghrebi)

- Two layers: GlotLID (1,880 languages, script-aware; FineWeb-2's choice) as
  a coarse gate, then a custom sentence-level classifier with classes
  {Darija-Arabic, Darija-Arabizi, MSA, Algerian, Tunisian, Egyptian, French,
  English, mixed/code-switched, other}. Sentence-level, not document-level:
  the mixed bucket is where native sentences hide inside MSA documents.
- Training data: native seed positives (panel-validated web sentences,
  Wikipedia-ary, DODa transcripts) vs MSA negatives (FineWeb-2 `arb_Arab`
  sample) vs Algerian/Tunisian/Egyptian samples from FineWeb-2 dialect
  subsets where available. fastText baseline first (DCLM showed a bigram
  classifier can win); small encoder only if it beats fastText on a held-out
  native-labelled set.
- Gate: publish the confusion matrix on 5–10k human-labelled sentences
  (panel, Section 7) before trusting any corpus statistic. Darija↔Algerian
  and Darija↔MSA confusion rates are reported, not hidden. Calibrate
  thresholds for precision on the native core (≥0.9 target) and recall on the
  mixed bucket, as separate operating points.

### 5.2 MSA-leakage filter

- Classifier score (5.1) + lexicon density: Darija function words/morphology
  (e.g. negation circumfix, future/present markers, Darija pronouns and
  interrogatives) vs MSA-only markers (case endings in text, MSA connectives,
  formal verb forms). Lexicon is a *feature*, never a sole gate — shared
  vocabulary makes single-word rules brittle.
- Documents are tagged with a continuous `darija_score`, not just kept/dropped,
  so mixture experiments can sweep the threshold. MSA-leaning text is not
  deleted from the universe: it becomes labelled MSA replay (Section 8).

### 5.3 Deduplication

- Exact-hash dedup; MinHash LSH fuzzy dedup (5-gram shingles on a
  dedup-normalised view: diacritics/tatweel stripped, letter variants folded —
  normalisation for *matching only*, original text preserved); line-level
  dedup for boilerplate; substring dedup for repeated comment/lyric blocks.
  Starting point: Jaccard ≥0.8 = duplicate cluster, keep best-quality member,
  record cluster size as metadata (FineWeb-2 rehydration lesson: duplication
  count is a quality/popularity signal for upsampling decisions).
- Cross-source dedup is mandatory: the same CC pages recur in FineWeb-2,
  OSCAR, CulturaX, MADLAD, HPLT (AraMix: ~60% redundancy across Arabic
  corpora). Dedup before counting anything.

### 5.4 Quality classifier trained on the native seed

- Positives: human-validated native Darija (conversational + written registers
  both represented — an "educational quality" classifier in the FineWeb-Edu
  style would systematically kill chat register, which is the target).
  Negatives: SEO spam, boilerplate, MSA news, machine-translated junk,
  keyword lists.
- Two scores kept separate: `authenticity` (is this real Darija?) and
  `quality` (is this coherent/useful text?). Conflating them is how dialect
  corpora get filtered into MSA. DCLM warning applies: classifier design
  swings downstream results more than most other choices — ablate it.

### 5.5 Toxicity / PII filters

- PII: regex + NER for Moroccan/international phone formats, emails, URLs
  with identifiers, CIN-like patterns, addresses, usernames/handles;
  replace with typed placeholders or drop the sentence (drop for donated/
  social-derived text). Names of private individuals removed; public-figure
  handling defined in guidelines. This is also a Law 09-08 control (Section 4.2).
- Toxicity: classifier + lexicon for hate/harassment/sexual content involving
  minors (hard drop), with a *separate* tag for profanity-in-register —
  real Darija speech includes swearing; the corpus should know where it is
  so mixture/SFT can decide, rather than pretending it doesn't exist.
  Safety SFT data teaches refusal behaviour; CPT data is tagged, not sanitised
  into fake politeness.

### 5.6 Arabizi normalisation (preserve, don't destroy)

- Original spelling is the data. Arabizi has no standard orthography; variant
  spellings (3/7/9/5/2 digit-letters, French-influenced vs phonetic spellings,
  doubled vowels) carry region/age/register signal and are what users type.
- Store three aligned views per item: `raw` (untouched), `norm` (light
  normalisation: whitespace, punctuation spacing, digit-letter canonical
  mapping as *features*), and optionally `arabic_script` transliteration
  (model-generated, tagged synthetic, human-reviewed sample). Training mixes
  raw primarily; norm/transliteration are auxiliary tasks/pairs, never a
  replacement. Evaluation is on raw.

### 5.7 Code-switch synthesis at plausible switch points

- Grounding: switch patterns extracted from native seed (donated chats,
  transcripts, Samih & Maier-style annotation): Darija as matrix language,
  French insertions predominantly as noun phrases, prepositional phrases,
  discourse markers, technical/administrative vocabulary, and whole clauses
  for quoted/official speech; English insertions concentrated in tech/gaming/
  youth domains. Integrated loans (French stems with Darija morphology) are a
  distinct, common pattern — generate them as such, not as errors.
- Generation: template-and-slot construction over native sentence frames +
  open-teacher rewriting (Section 6) constrained to attested switch sites;
  **never random word substitution**, which produces switching no Moroccan
  produces. Switch density sampled from seed distribution per domain
  (admin/tech high, family/home low), not a single global rate.
- Verification: native raters judge "would a Moroccan actually write this?"
  (Section 6.3); items failing authenticity are dropped, and failure patterns
  feed back into the generator constraints.

---

## 6. Synthetic generation + verification

### 6.1 Teacher-model terms (checked 19 Dec 2026 — re-verify before any generation)

This is now the binding constraint on synthetic data, and it changed recently:

- **OpenAI**: Terms already barred using Output to develop competing models.
  Usage Policies updated 21 Oct 2026, **effective 20 Nov 2026**, add an
  explicit section: must not use OpenAI models/outputs to "generate, prepare,
  select, or supply training material or signals" for substitute models —
  explicitly including creating training data, providing labels/scores/
  rankings/preferences/rewards, and selecting/filtering/validating training
  data; applies even if you don't train the model yourself, and to outputs
  from product use/evaluation later fed into training. Carve-outs: research,
  software development, evaluation/benchmarking, product development *within
  those boundaries*; Services Agreement Permitted Exception covers internal
  non-distributed classifiers/embeddings and fine-tuning OpenAI's own models.
  **Consequence for us**: ChatGPT may critique research/design (current
  collaboration loop), but its outputs, labels, scores or filtering judgements
  must **not** enter training data or data selection for our model. Keep the
  two uses physically separate in provenance.
- **Anthropic**: Commercial Terms (effective 17 Jun 2025), §D.4: may not access
  the Services "to build a competing product or service, including to train
  competing AI models… except as expressly approved by Anthropic"; customer
  owns outputs but the use restriction stands. Usage Policy **effective
  12 Nov 2026**: may not "use outputs to train an AI model (e.g. 'model
  scraping' or 'model distillation') without prior authorization" — no
  competition qualifier. **Consequence**: no Claude-generated training data,
  preference labels or grader signals without prior written authorisation.
- **Google**: Gemini API Additional Terms (effective 23 Mar 2026): may not use
  the services to develop models that compete with them (e.g. Gemini API /
  AI Studio), nor reverse-engineer/replicate components; consumer terms bar
  using generated content to develop ML models. **Consequence**: same as above
  for Gemini, despite its strong Darija scores in `landscape.md`.
- **Open Apache-2.0 teachers** (licence-safe route): Qwen3 family checkpoints
  and Gemma 4 are Apache 2.0 per current listings — **verify the exact
  checkpoint LICENSE at download time** (strategy.md already requires this;
  Gemma 1–3 terms differ and are avoided). Ministral/other candidates: verify
  individually. Apache permits training on outputs subject to notice duties.
  Trade-off: open teachers' Darija is weaker and more MSA-leaning — which is
  why generation must be native-seed-grounded and verified (6.2–6.3), and why
  the base model itself (self-teacher rejection sampling from native prompts)
  is an attractive licence-clean generator.
- Frontier models remain usable for **evaluation/benchmarking** within terms
  (e.g. TerjamaBench-style comparisons), provided eval outputs are never fed
  back as training signal. Any doubt → written authorisation or don't.

### 6.2 Generation recipes (native-grounded, in priority order)

1. **Continuation/QA/rephrasing from native text**: given a real Darija
   document/sentence, generate questions, answers, summaries, register shifts
   (Arabic script ↔ Arabizi), regional re-voicings. The native text anchors
   lexicon and facts; the teacher adds task structure.
2. **Constitutional critique/revision with an open teacher**: written Darija
   register constitution (mirror user's script/register; don't collapse to
   MSA; code-switch at attested sites; preserve regional forms; no
   Egyptian/Levantine intrusions) → self-critique → revision pairs become
   SFT + preference data (Bai et al. 2022 pattern, licence-clean teacher).
3. **Translation for coverage only**: FR/EN/MSA instruction sets translated by
   open MT/teacher, tagged `translated`, capped in mixture (Section 8).
   Translationese is a known contaminant; it fills task coverage, never
   defines register.
4. **Code-switch/Arabizi construction** per Section 5.7.

### 6.3 Verification stack

- **Authenticity scoring**: dialect classifier (5.1) + MSA-leakage score +
  perplexity under a small LM trained only on native seed + regional-lexicon
  checks (Egyptian/Levantine marker words = automatic flag). Composite score
  stored per item; thresholds set from human-labelled calibration set.
- **Back-translation / round-trip checks**: Darija→FR/EN→Darija and
  Arabic-script→Arabizi→Arabic-script; semantic drift or register collapse
  (round-trip returns MSA) = reject. Useful as a filter, not as proof of
  quality — it favours literal, translationese-friendly text, so cap its
  weight in the composite.
- **Rejection sampling**: generate k=4–8 candidates per seed prompt with the
  open teacher/base model; keep best by composite score subject to a
  diversity constraint (n-gram overlap cap vs seed and vs already-kept items)
  so we don't select 8 copies of the safest phrasing. Llama 3's lesson:
  unverified self-generation didn't help; verified/filtered did.
- **Native spot-check sampling**: stratified random samples per synthetic
  stratum (recipe × script × region-target), rated blind by panel members
  ("real Moroccan would write this: yes / borderline / no" + error tags).
  Sizing: n≈400 per stratum estimates the defect rate to ±~5 points at 95%
  confidence (worst case); n≈100 gives ±~10 points for early iterations.
  Release gate **[proposed]**: stratum ships only if "yes" ≥85% and
  MSA-collapse errors ≤5%; failing strata are regenerated with tightened
  constraints or dropped. Ongoing: 1–2% continuous audit sample per release.

---

## 7. Human data program

The frontier pattern (InstructGPT/LIMA/Llama 2) says human data is where
quality is bought. For Darija it is also the only source of guaranteed-native
instruction/preference/eval data. No contacting or spending is authorised by
this document; this is the design and cost model for owner approval.

### 7.1 Panel design

- **Regional strata** (Sadiqi's five varieties per `landscape.md`): Shamali
  (Tangier/Tetouan), Fassi, Rabat/Casablanca, Marrakshi/Agadiri (incl. Souss),
  Hassaniya — plus a diaspora stratum (FR/BE/NL/ES) for Arabizi/code-switch
  norms. Minimum viable panel **[proposed]**: 25–40 annotators, ≥4 per
  stratum, balanced gender/age bands, all native speakers who *write* Darija
  in daily life (screened by a writing task, not self-report).
- Roles: writers (SFT), raters (preference/authenticity), eval authors,
  and 2–3 lead reviewers (guideline owners, adjudication, gold-item creation).
- Legal/ethics by design: written contracts (IP assignment/licence for
  contributions, pay, withdrawal), informed consent, Law 09-08 review +
  CNDP declaration assessment before collection (Section 4.2), no minors,
  annotator wellbeing rules for toxic-content rating (opt-out, rotation).

### 7.2 Tasks and guidelines (summary)

1. **SFT writing**: prompts from a task×register×region matrix (admin,
   health, education, commerce, tech support, family, humour…); answer in
   the prompt's script/register; code-switch naturally where the persona
   would; no MSA collapse; regional forms welcome and tagged, not corrected
   toward Casablanca. Guidelines include positive/negative examples per rule.
2. **Preference pairs**: rank model outputs on register fidelity first,
   helpfulness second (a correct MSA answer to an Arabizi prompt loses);
   ties allowed; rationale tag required (register / dialect error / content /
   safety).
3. **Eval authoring**: items with regional/register slices, disjoint from all
   training sources; contamination-controlled (Section 8).
4. **Authenticity rating** of synthetic/web samples (Section 6.3) and
   **lang-ID labelling** (Section 5.1) — the calibration backbone.

### 7.3 Throughput and cost model **[assumptions labelled — pilot must measure]**

Wage context (sourced): Morocco SMIG = MAD 17.92/hour gross from 1 Jan 2026
(decree 2.25.983; MAD 3,422.72/month at 191 h). Skilled bilingual annotator
pay must sit well above the floor to recruit and retain quality:
**assumption A1: MAD 40–80/hour** annotators (≈2.2–4.5× SMIG),
**A2: MAD 80–120/hour** lead reviewers. These are planning assumptions, not
market quotes; validate in a paid pilot before scaling.

| Task | Assumed throughput **[estimate]** | Unit cost at MAD 60/h | Example batch | Batch cost |
|---|---|---|---|---|
| SFT writing (prompt+answer, ~150–300 words) | 4–6 /h | MAD 10–15 /item | 10,000 items | ~1,700–2,500 h → **MAD 100k–150k** |
| Preference pair rating (2 outputs + tags) | 20–30 /h | MAD 2–3 /pair | 20,000 pairs, double-rated | ~1,300–2,000 h → **MAD 80k–120k** |
| Authenticity rating | 60–100 /h | MAD 0.6–1 /item | 20,000 items | ~200–330 h → **MAD 12k–20k** |
| Eval item authoring + review | 3–5 /h | MAD 12–20 /item | 2,000 items | ~400–670 h → **MAD 24k–40k** |
| Lang-ID sentence labelling | 150–250 /h | ~MAD 0.3 /item | 10,000 sentences | ~40–67 h → **MAD 2.4k–4k** |

Reading: a LIMA-scale 1–2k gold SFT set is a MAD ~15k–30k decision; a serious
10k SFT + 20k preference program is MAD ~200k–300k all-in with leads/QC
**[estimate]**. That is the honest price of the layer frontier labs also pay
for — and it is cheaper than one Tier-C training run that learns the wrong
register. Phase it: pilot (2k SFT, 5k preference, calibration sets) → measure
throughput/agreement → scale decision.

### 7.4 Quality control

- **Gold items**: 5–10% seeded items with known answers interleaved blind;
  annotators below threshold retrained or rotated out.
- **Agreement**: double-rating on preference/authenticity (target Cohen's
  κ ≥0.6 on register-fidelity judgements **[proposed gate]**; report actuals);
  disagreements adjudicated by leads and mined for guideline gaps — regional
  disagreement is data, not noise: items where strata systematically disagree
  get region-tagged labels instead of a forced consensus.
- **Anti-gaming**: no pay-per-item without quality gate (throughput incentives
  destroy register data); time-on-task floors; duplicate/templated answer
  detection.

---

## 8. Mixture recipe v1, ablation plan, versioning/provenance

### 8.1 CPT mixture v1 **[target proportions of gradient tokens]**

| Slice | Share | Rationale |
|---|---|---|
| Native web Darija, Arabic script (filtered, deduped) | 30% | Largest native pool; upsampled ~2–3 epochs within Tier B |
| Native human/transcript/dialogue (panel, donated, speech transcripts) | 10% | Highest register fidelity; scarce → highest upsampling, anneal on this last |
| Arabizi native + transliteration pairs | 10% | The missing script; pairs teach script invariance |
| Code-switch (native-extracted + verified synthetic) | 10% | The differentiator (`landscape.md` gap #4) |
| Native-grounded synthetic (Section 6.2 recipes 1–2) | 15% | Amplification with anchor; cap: synthetic ≤ native total |
| Translated coverage (FR/EN/MSA→Darija instructions) | 5% | Task coverage only; translationese cap |
| MSA replay | 5% | Prevents catastrophic MSA loss; labelled, not leakage |
| French replay | 7% | Code-switch partner language; Moroccan admin/education reality |
| English replay | 5% | Knowledge/code transfer retention |
| Math/code/safety replay | 3% | Capability retention during CPT |

SFT mixture v1 **[target]**: 50% human-written native, 25% native-grounded
synthetic (verified), 10% Arabizi/code-switch SFT, 10% translated (capped),
5% FR/EN/MSA instruction replay. Preference data: human-ranked first;
open-teacher RLAIF-style labels only as a supplement, tagged, never mixed
silently with human labels.

### 8.2 Ablation plan (small runs, fixed compute, one variable at a time)

Following DCLM discipline: fixed base, fixed token budget, vary data only;
judge on register fidelity + Arabizi + code-switch + regional slices +
native-holdout perplexity + named public baselines (never trained on).

1. Synthetic share: 0% / 15% / 30% / 50% of CPT tokens (native held constant).
2. Translated share: 0% / 5% / 15%.
3. Arabizi+code-switch slices: present vs absent (the differentiator test).
4. MSA-leakage threshold sweep (darija_score operating points).
5. Quality-classifier on/off; dedup on/off (expect both to matter — measure).
6. Annealing on human native slice vs not.
7. Human SFT size: 1k / 2k / 10k (LIMA curve for Darija).
Kill criteria pre-registered per ablation in `experiments/` before running.

### 8.3 Versioning and provenance

- Every item carries: `source_id`, licence, provenance class
  (native / human / donated / translated / synthetic+teacher+recipe),
  script, register, region (if known), darija_score, authenticity score,
  dedup cluster id, PII/toxicity tags, consent/permission reference where
  applicable.
- Dataset releases are immutable and semvered (`darija-corpus-v0.1.0`…),
  with SHA-256 hashes per shard, a data card (composition by slice/licence/
  region/script, known biases, intended/not-intended uses), and a **licence
  ledger**: one row per source with licence text/version, date checked,
  obligations (attribution, share-alike, NC, no-redistribution), and
  takedown/removal procedure. Tombstone process: a source withdrawn for
  legal reasons can be excised and the release re-cut with a changelog —
  design for this before it is needed.
- Decontamination: eval sets (ours, TerjamaBench, FLORES+, Belebele,
  DarijaMMLU/HellaSwag, DialectalArabicMMLU) excluded by source and checked
  by 8–13-gram overlap against every release (GPT-3's bug is the cautionary
  tale); overlap report published with the data card.

---

## 9. Legal red lines (summary — not legal advice; lawyer review before collection/release)

1. **No ToS-violating scraping** of Instagram/Facebook/X/TikTok/YouTube;
   no login/paywall/technical-measure circumvention; no fake accounts.
2. **No personal-data harvesting**; Morocco Law 09-08 (consent, purpose,
   minimisation, CNDP declaration/authorisation) and GDPR-style risk for
   diaspora/EU processing govern all human-derived data. Donated data only
   with informed consent of all parties + withdrawal right.
3. **No training on frontier-API outputs** (OpenAI effective 20 Nov 2026;
   Anthropic usage policy effective 12 Nov 2026 + Commercial Terms §D.4;
   Google Gemini API terms effective 23 Mar 2026) — including labels, scores,
   rankings and data-selection judgements — without prior written
   authorisation. Open Apache teachers only, exact checkpoint licence verified.
4. **Dataset licence ≠ content rights**: ODC-By/CC0-packaging corpora do not
   grant rights in underlying pages/subtitles; no redistribution of raw
   copyrighted text; NC/ND/share-alike obligations tracked in the ledger;
   OpenSubtitles and NC Darija datasets excluded from the clean corpus.
5. **No eval contamination**: eval sets never trained on, by construction
   and by n-gram check.
6. **No minors' data, no biometric identification** (voice data used as
   transcripts/training audio only under its licence/consent, never to
   identify speakers).
7. **Release gate**: model/dataset release only after licence-ledger review
   against the actual mixture shipped; "research use" corpora do not silently
   become commercial products.

Top legal risks, ranked: (1) teacher-terms contamination via the existing
ChatGPT/Claude critique loop leaking into training/selection — mitigate by
provenance separation now; (2) social-scraping temptation vs ToS + Law 09-08 —
mitigate with the lawful substitutes in Section 4; (3) compilation-licence
misreading (FineWeb-2/OSCAR/CulturaX) leading to raw-text redistribution —
mitigate with ledger + no-redistribution rule; (4) NC contamination from
existing Darija datasets (Atlaset/SFT mixtures) — mitigate by exclusion from
core; (5) consent/CNDP gaps in donated/panel data — mitigate by design +
lawyer review before collection.

---

## 10. Integration note — recommended edits (coordinator applies; not edited here)

**ROADMAP.md**
- Phase 2 gate: add "data card per docs/data-program.md §8.3 (licence ledger,
  hashes, decontamination report); native spot-check authenticity ≥85% per
  synthetic stratum (§6.3); tier = 100M-token program (§3 Tier B) unless
  owner directs otherwise."
- Add Phase 2 sub-step: "Lawful collection only per data-program.md §4 —
  no social scraping; Arabizi hunt + mixed-bucket sentence extraction are
  the priority native-yield tasks."
- Phase 5: add "Tier C (1B+) requires ablation evidence that volume, not
  quality/register, is the bottleneck (data-program.md §3, §8.2)."

**docs/strategy.md**
- Data recipe: append "Full program: docs/data-program.md. Headline: clean
  native Darija ≈30–100M tokens; billions exist only as a capped
  synthetic/translated/replay mixture. Teacher terms (OpenAI 20 Nov 2026,
  Anthropic 12 Nov 2026, Google 23 Mar 2026) bar training on frontier outputs
  incl. labels/selection — open Apache teachers only; ChatGPT/Claude critique
  loop must stay out of training data and data selection (provenance-separated)."
- Method ladder step 3: change "tens of millions of quality tokens first" to
  "Tier B 100M-token mixture (data-program.md §8.1), native-anchored,
  synthetic capped ≤ native share."

**data/README.md** (optional, coordinator's call)
- Add rows: OpenSubtitles/OPUS (NC, excluded), YouTube API data (no ML
  training under API terms), social platforms (scraping prohibited; Law 09-08),
  with a pointer to data-program.md §4.

---

## References (checked 19 Dec 2026)

Frontier data methods: Brown et al. 2020 (GPT-3, arXiv:2005.14165);
Ouyang et al. 2022 (InstructGPT, arXiv:2203.02155); Bai et al. 2022
(Constitutional AI, arXiv:2212.08073); Hoffmann et al. 2022 (Chinchilla,
arXiv:2203.15556); Penedo et al. 2023 (RefinedWeb, arXiv:2306.01116);
Zhou et al. 2023 (LIMA, arXiv:2305.11206); Muennighoff et al. 2023
(data-constrained scaling, arXiv:2305.16264); Penedo et al. 2024 (FineWeb,
arXiv:2406.17557); Li et al. 2024 (DataComp-LM, arXiv:2406.11794,
https://arxiv.org/pdf/2406.11794); Dubey et al. 2024 (Llama 3,
arXiv:2407.21783); Shumailov et al. 2024 (model collapse, *Nature* 631:755–759,
doi:10.1038/s41586-024-07566-y); Penedo et al. 2025 (FineWeb-2,
arXiv:2506.20920).
Darija raw material: FineWeb-2 card (`ary_Arab` train 2,365,405 docs /
843,523,994 words at revision af9c13333eb981300149d5ca60a8e9d659b276b9,
audited in `data-audit-v0.md`; https://huggingface.co/datasets/HuggingFaceFW/fineweb-2);
projenix/Fineweb-Darija card (46,534 docs / 29.5M words Darija of 2.37M-doc
file; https://huggingface.co/datasets/projenix/Fineweb-Darija); AraMix 2025
(442B→178B tokens after dedup; https://arxiv.org/html/2512.18834v1);
CulturaX Arabic 74.0M docs / 69.4B tokens and FineWeb-2 dialect-label warning
(https://www.bayanatlabs.com/insights/arabic-text-corpus-for-llm);
MADLAD-400 (NeurIPS 2023, 419 languages, 2.8T clean tokens);
HPLT 2.0 cleaned (https://huggingface.co/datasets/jobs-git/HPLT2.0_cleaned);
Moroccan Wikipedia ~21k articles (https://meta.wikimedia.org/wiki/Wikipedia_languages);
Mozilla Darija 100.34 h (https://prod.mozilladata.ai/datasets/cmxdcorwk004507o3c4850if4);
DODa-audio 12,743 clips / 9h46 (https://huggingface.co/datasets/atlasia/DODa-audio-dataset/blob/main/README.md);
Samih & Maier 2016 (223k-token code-switched corpus, https://aclanthology.org/L16-1658.pdf);
Common Crawl language statistics (Arabic ≈0.67–0.69%,
https://commoncrawl.github.io/cc-crawl-statistics/plots/languages.html);
OpenSubtitles non-commercial terms (https://opensubtitles.tawk.help/article/terms-of-service).
Terms/law: OpenAI Usage Policies update effective 20 Nov 2026
(summaries: https://www.ainews.gg/news/openais-usage-policies-on-training-rival-models-what-counts-as-off-limits-1796904711549,
https://mandatelaw.ai/guides/training-on-other-models-outputs — re-verify on
OpenAI's own pages before relying); Anthropic Commercial Terms effective
17 Jun 2025 §D.4 (https://scancode-licensedb.aboutcode.org/anthropic-commercial-tos-2025.html)
and Usage Policy effective 12 Nov 2026 (summarised https://www.soloop.io/blog/anthropic-distillation-warning);
Google Gemini API Additional Terms effective 23 Mar 2026 (summarised
https://infro.io/blog/distillation-terms-of-service-model-outputs);
platform anti-scraping terms summary (https://gglapi.com/blog/is-social-media-scraping-legal);
Morocco Law 09-08 (https://korte-law.com/data-protection-privacy-law-morocco);
Morocco SMIG MAD 17.92/h from 1 Jan 2026, decree 2.25.983
(https://bt-conseil.com/en/blog/smig-smag-maroc-2026-montants-calcul/).
Internal: `landscape.md`, `strategy.md`, `../data/README.md`, `../ROADMAP.md`
(all checked 19 Dec 2026).
