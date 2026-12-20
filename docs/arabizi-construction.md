# Arabizi / code-switch construction v0 — Phase 2, Track 3 (19 Dec 2026)

Parent design: `data-program.md` §4 (lawful collection), §5.6–5.7 (Arabizi
normalisation, code-switch synthesis), §6 (synthetic + verification, teacher
terms); `data-audit-v0.md` §3.3 (Arabizi absent from `ary_Arab`);
`novel-angles.md` H3 (script-bridging) / H4 (code-switch curriculum).
Code: `src/arabizi/` (`common.py`, `hunt.py`, `patterns.py`,
`transliterate.py`, `pilot.py`). Machine outputs: `data/arabizi-pilot/`
(`hunt_stats.json`, `patterns.json`, `pilot_stats.json`, `excerpts.jsonl`
≤60 excerpts ≤280 chars, `pilot.jsonl` local-only). Bulk extraction:
`data/raw/arabizi-v0/extracted.jsonl` (gitignored, no redistribution).

**Rules honoured:** lawful corpora only; no scraping of social platforms;
no gated/NC sources downloaded; no contacting anyone; no spending;
**no ChatGPT/Claude/Google output in training data or data selection**
(Nov 2026 teacher terms, data-program §6.1) — selection is a deterministic
lexicon/pattern heuristic, the pilot is deterministic rules, and the
synthesis design below uses open Apache-2.0 teachers only. No example
sentence in this track is invented: every sentence is native-source text
or a rule transliteration of one.

## 0. Headline

1. **There is no `ary_Latn`.** At the pinned FineWeb-2 revision
   (`af9c1333…`, audit v0), configs `ary_Latn`, `ary_Latn_removed` and
   `arq_Latn` return 404 (checked 19 Dec 2026). Latin-script Arabic lives
   under the pan-Arab `arb_Latn`: train is only **1,965 docs / 4.6 MB**;
   the filter rejects `arb_Latn_removed` are **194,172 docs / 155 MB**.
   Anyone budgeting "the ary_Latn subset" is budgeting a fiction; the
   lawful Arabizi hunt is `arb_Latn` (+ rejects, quarantined) mined with a
   Moroccan-specific detector.
2. **Native Arabizi found: 6,806 candidate sentences / ~173k words** from
   the whole `arb_Latn` train + embedded Latin in the Arabic-script
   samples (5,006 `arabizi_native` + 1,800 `arabizi_code_switch`, deduped,
   PII-dropped). A 30k-doc sample of the rejects adds 3,884 more sentences
   / 62k words in quarantine; scaling to the full rejects file suggests
   ~25k sentences / ~400k words gross **[estimate, cluster sample, before
   precision/dedup losses — rejects are duplicate-heavy by construction]**.
   Total lawful native Arabizi realistically available here: **order
   0.2–0.6M words**. That is a seed, not a corpus. Construction
   (transliteration pairs + grounded synthesis) is unavoidable, exactly as
   audit v0 §3.3 concluded.
3. **Mixed-bucket code-switch is thin in Arabic-matrix text:** 445 candidate
   `arabic_matrix_code_switch` + 344 `mixed_script_darija` sentences from
   the Darija-dominant/mixed docs sampled, vs 1,800 Latin-matrix
   code-switch sentences. Moroccans code-switch in Latin script on the web
   that Common Crawl can see; Arabic-script pages switch mostly by
   inserting short Latin runs (median run 3 tokens, 79% medial).
4. **Rule transliteration pilot works as a bridge, not as native text:**
   500 native sentences → canonical Arabizi; consonant-skeleton round-trip
   88.8%, exact round-trip 56.9%, 1.59 ambiguous-letter decisions/word,
   digit-letter density 30.2% of words vs 16.0% in native Arabizi
   (canonical spelling over-digitizes ~1.9×). Labelled
   `pilot_unvalidated`; native ≥85% spot-check gate before any training use.

## 1. Latin-subset hunt (deliverable 1)

### 1.1 Sources scanned (all lawful; licence per source in stats)

| Source | Docs | Sentences scanned | Latin share of alpha tokens | Pool |
|---|---:|---:|---:|---|
| FineWeb-2 `ary_Arab` sample (audit v0) | 30,000 | 407,022 | 0.54% | candidate |
| projenix Fineweb-Darija sample (overlaps above) | 5,000 | 231,051 | 1.01% | candidate |
| Moroccan Wikipedia 20231101.ary | 8,087 | 79,271 | 1.41% | quarantine (CC BY-SA, D2) |
| FineWeb-2 `arb_Arab` MSA control | 5,000 | 102,673 | 1.76% | control only |
| FineWeb-2 `arb_Latn` train (**whole file**) | 1,965 | 58,196 | 93.7% | candidate |
| FineWeb-2 `arb_Latn_removed` sample (30k/194k docs) | 30,000 | 3,482,517 | 98.3% | quarantine_measurement |

ODC-By 1.0 covers the FineWeb-2 compilation, not underlying page copyright:
internal research/training use with provenance, no raw redistribution
(data-program §4.1). `arb_Latn_removed` is the dedup/filter reject stream —
lawful to mine, but duplicates and low-quality pages are over-represented,
so its extractions stay quarantined until dedup + quality + human gates.
Not scanned, deliberately: `fra_Latn` (540 GB, Arabizi density unknown and
certainly tiny; a domain-filtered `.ma` mining pass is the sane version —
future work, §7), gated/NC Arabizi sets (Arabizi-Morocco CC-BY-NC,
DODa gated — data/README.md), all social platforms (ToS, data-program §4.2).

### 1.2 Detector (v0 heuristic, precision unmeasured)

Sentence-level (line + punctuation split, 3–60 tokens, ≤2,000 chars).
Moroccan Arabizi markers = spelling variants of the audit-v0 seed forms
(`wach/chnu/kifach/daba/bzaf/ghadi/kayn/dyal/machi/bghit/khassni/…`,
`src/arabizi/common.py`), plus digit-letter pattern (3/7/9/5/2 inside a
word). `arabizi_strong` = ≥2 distinct Moroccan markers, or ≥1 marker +
≥2 digit-letter tokens. Egyptian/Levantine/Gulf markers (`ezayak/3ayez/
keda/shu/baddi/…`) count as evidence *against* Moroccan — essential in a
pan-Arab pool. FR/EN evidence = audit-v0 stopword lexicons. Arabic-script
Darija/MSA evidence = audit-v0 lexicon. PII sentences (email/URL/MA phone/
long digit run/handle) are dropped, never redacted-and-kept: 2,610 dropped
in `arb_Latn` train alone (forum signatures/phones are endemic there).

False-positive indicator: the MSA control yields 5 `darija_arabic` +
5 `arabic_matrix_code_switch` + 42 `mixed_script_darija` sentences per
102,673 scanned (0.05%) — the Arabic-side buckets are not leaking MSA
wholesale. There is no equivalent control for the Latin side yet; eyeballing
`excerpts.jsonl` shows mostly genuine Moroccan forum/joke/advice text, with
visible failures: non-Moroccan Latin text passing on generic markers
(`ana/dar/hada`), explicit joke content (profanity tagging still missing),
and song-lyric lines. **Precision/recall vs native judgement is unmeasured**
— the ≥300-sentence hand-labelled sample from audit v0 §6 gates any
training use of these buckets.

### 1.3 Yields (unique sentences after cross-source hash dedup)

| Bucket | Candidate | Quarantine (rejects sample) | Quarantine (Wiki SA) | Candidate words |
|---|---:|---:|---:|---:|
| `arabizi_native` | 5,006 | 3,429 | 0 | 113,785 |
| `arabizi_code_switch` | 1,800 | 455 | 0 | 58,865 |
| `arabic_matrix_code_switch` | 445 | 4 | 467 | 10,881 |
| `mixed_script_darija` | 344 | 295 | 385 | 9,339 |
| `fr_en_context` | 497 | 0 | 184 | 6,894 |
| `darija_arabic` (pilot feedstock) | 56,495 | 20 | 11,292 | 1,113,171 |

Domain concentration is severe and must be capped per-domain in any pool:
`wladbladi.net` supplies 3,349/10,690 Arabizi sentences (31%, forum advice
register); `9esa.com` supplies 34,097/50,592 projenix `darija_arabic`
sentences (67%, story register). Register skew, not just volume, is the
constraint: native Arabizi here is forums/jokes/lyrics, not admin/health/
education dialogue. That gap is what synthesis + panel writing must fill
(data-program §6–7), not more mining of the same domains.

## 2. Mixed-bucket extraction (deliverable 2)

From Darija-dominant and mixed docs (doc label by audit-v0 lexicon),
sentence-level extraction recovers what document-level filtering throws
away — but the honest count is small: 445 candidate Arabic-matrix
code-switch + 344 mixed-script + 497 FR/EN-context sentences from
35k Arabic-script docs sampled. Extrapolating the `ary_Arab` sample rate
to the full 2.37M-doc train split is **not** done here: code-switch
sentences concentrate in Darija-dominant docs (1.94% of docs), so the
scaling denominator is the ~46k Darija docs, and the projenix sample
(85% Darija docs) is the better rate estimator: 371+247 code-switch/mixed
sentences per 5k Darija-ish docs → order **5–6k sentences** across the full
Darija slice **[estimate]**. Still small. Conclusion stands: web mining
gives the *pattern* of switching; volume must be constructed.

Seed patterns measured from the extracted native data (`patterns.py` →
`patterns.json`; these ground §4 prompts, not model intuition):

- **Arabic-matrix:** Latin runs median 3 tokens (mean 3.4; hist
  1:332 2:268 3:441 4:192 5:100 6+:175), 79% medial / 15% final / 6%
  initial. FR share of FR+EN evidence 44% (EN titles/names inflate EN).
  Pattern: short inserted NP/term, Darija grammar around it.
- **Latin-matrix (Arabizi code-switch):** sentence median 30 tokens,
  FR share 63%. Pattern: whole FR clauses/discourse markers inside
  Arabizi, not single-word sprinkling. (Bucket definition requires
  ≥2 FR/EN stopwords, so FR share is partly definitional — noted, not hidden.)
- **Native Arabizi orthography:** digit-letter tokens = 16.0% of Latin
  tokens (`arabizi_native`), 13.0% in code-switch. Top attested markers:
  `ana` (4,409), `hada`, `rah`, `dyal`, `ghir`, `ghadi`, `wach`, `machi`,
  `dial` (627 — the `dyal/dial` variant split is real), `hadi`, `daba`,
  `hta`, `khti`, `wakha`, `bghit`, `radi` (265, vs `ghadi` 745),
  `brit` (213, vs `bghit` 375). Variant entropy is the data; any
  construction that emits one canonical spelling is measurably off-distribution.
- **Sentence length:** Arabizi native median 15 tokens; Arabic Darija
  median 17; code-switch longer (24–30) — forum posts, not chat turns.
  Chat-length Arabizi (<10 tokens) is under-represented in lawful web data;
  panel/donated data is the only honest source for it (data-program §4.3).

## 3. What construction must therefore do

Tier-B target (data-program §3) is 10–15M Arabizi/code-switch tokens.
Lawful native supply measured here: ~0.17M candidate words + ~0.4M gross
rejects words **[estimate]** + ~6k mixed-bucket sentences **[estimate]**.
Amplification needed: ~20–50×. That ratio is only defensible if
construction is *anchored* in native sentences (transliteration pairs,
register-shift of native text, switch-insertion into native frames) rather
than free-running generation, and capped in the mixture (data-program
§8.1) with native Arabizi upsampled. Three construction lanes, in
priority order:

1. **Transliteration pairs** (Arabic Darija ↔ Arabizi) from the 56k
   candidate `darija_arabic` sentences (1.11M words) and, at scale, the
   full filtered Darija slice. Deterministic rules (§5 pilot) for the
   canonical form + *variant sampling* calibrated to native digit-letter
   density and marker-variant frequencies (§2), so the pair distribution
   matches attested orthography instead of one spelling. Directly serves
   H3 (script-bridging auxiliary task).
2. **Code-switch construction on native frames:** take native Darija
   (either script) sentences and insert/replace spans at attested switch
   sites with FR/EN spans drawn from native `fr_en_context` /
   code-switch extractions, at attested run lengths/positions (§2).
   Template-and-slot over real text first; teacher rewriting second.
   Never random word substitution (data-program §5.7).
3. **Grounded teacher synthesis** (§4) for registers/domains the web
   lacks (admin, health, education, service dialogue), seeded by native
   sentences and pattern statistics, rejection-sampled and gated.

## 4. Grounded synthesis design (deliverable 3)

### 4.1 Teacher choice (Apache-2.0 only, Kaggle-feasible)

- **Primary: Qwen3-4B-Instruct-2507** (Apache-2.0 per checkpoint card/
  licence file — re-verify exact revision at download, data-program §6.1).
  Fits one Kaggle T4 16 GB in fp16 (~8 GB weights) with room for batched
  inference; published T4 decode ~28–32 tok/s single-stream, batched
  throughput several× that **[estimate — measure in session one, per
  strategy.md]**. At a conservative 300 tok/s batched effective, 10M
  generated tokens ≈ 9–10 GPU-hours ≈ one Kaggle week of quota shared
  with training — feasible, quota-fragile, so generate once, cache, version.
- **Quality arm: Qwen3-8B** (Apache-2.0, same verification) in 4-bit on
  T4 for a smaller, higher-quality stratum; compare authenticity per
  GPU-hour against the 4B arm before scaling either.
- **Self-teacher arm:** the eventual base model itself, rejection-sampled
  from native prompts (licence-clean by construction; data-program §6.1).
- **Excluded:** ChatGPT/Claude/Gemini outputs, labels, scores, filtering
  judgements (terms bar training-material preparation/selection, not just
  distillation); Ministral/Gemma checkpoints until the exact checkpoint
  licence is verified Apache-2.0 (strategy.md shortlist ≠ licence proof);
  any NC Darija model (NileChat/Terjman lineage) as teacher.
- Every generated record carries teacher id + revision + licence +
  prompt-template version + seed-sentence ids in provenance
  (`data/PROVENANCE.md` schema). Teacher outputs never enter eval sets.

### 4.2 Prompts grounded in native seed patterns

Prompt *templates* are instructions written for this program; all
*few-shot examples and seed content are drawn at runtime from extracted
native sentences* (ids logged), never written by a frontier model.
Pattern parameters come from `patterns.json`:

- **Register-shift task:** seed = native Arabic-script Darija sentence;
  ask for the same content in Arabizi (or reverse), with 3–5 native
  Arabizi few-shot sentences sampled from `arabizi_native` (domain-capped)
  to anchor spelling variance. Target digit-letter density ~13–16%,
  stated in the instruction as a range, verified post-hoc (§4.3).
- **Switch-insertion task:** seed = native Darija frame + a native FR span
  (from `fr_en_context`); ask to integrate the span at a natural switch
  point, run length sampled from the attested distribution (median 3,
  medial 79%). Latin-matrix variant: Arabizi seed + FR clause, FR share
  target ~60% of switch evidence.
- **Continuation/QA task:** seed = native Arabizi/code-switch sentence(s);
  ask for a reply/continuation in the same script/register mix, or a
  question the seed answers. Domain quotas (admin/health/education/tech/
  family) set by sampling seed domains + scenario slots, because native
  web register is forum/joke-skewed (§1.3).
- **Constitutional revision (open teacher only):** draft → critique
  against the Darija register constitution (mirror user script/register;
  no MSA collapse; switch at attested sites; preserve regional forms;
  no Egyptian/Levantine intrusions) → revision. Pairs feed SFT/preference
  (data-program §6.2). The constitution text is ours; the critic is Apache.
- Sampling: k=4–8 candidates/seed, temperature/diversity settings logged;
  keep best by §4.3 composite subject to n-gram diversity caps vs seed
  and vs already-kept items (data-program §6.3).

### 4.3 Generation + verification protocol

1. **Lang-ID / authenticity filter (deterministic first):** the v0
   heuristic in `common.py` as a gate (bucket must match the requested
   register; non-Moroccan markers = flag), upgraded to the trained
   sentence classifier when data-program §5.1 lands. MSA-leakage score
   and Egyptian/Levantine marker check on every item.
2. **Back-transliteration check:** Arabizi output → rule back-transliteration
   (`transliterate.py`) → consonant-skeleton comparison against the seed
   (register-shift lane) or Darija-lexicon density check (free lanes).
   Round-trip returning MSA-shaped text = reject. Filter, not proof:
   cap its weight (it favours literal text, data-program §6.3).
3. **Distribution checks per stratum:** digit-letter density, marker-variant
   frequencies (`dyal/dial`, `ghadi/radi`, `bghit/brit` ratios), Latin run
   length/position histograms, sentence-length distribution — each
   compared to the native `patterns.json` reference; strata drifting
   outside tolerance are regenerated with tightened constraints, not shipped.
4. **Native spot-check gate (hard):** stratified random sample per stratum
   (lane × script × domain), blind-rated "would a Moroccan actually write
   this: yes / borderline / no" + error tags. n≈100/stratum early
   (±~10 pts), n≈400 for release strata (±~5 pts). **Ship only if
   "yes" ≥85% and MSA-collapse errors ≤5%** (data-program §6.3 gate).
   Failing strata: tighten or drop; failure patterns feed prompt/filter
   constraints. 1–2% continuous audit per release thereafter.
5. **Dedup + decontamination:** exact/MinHash dedup vs native pool, vs
   other synthetic strata, and n-gram decontamination vs all eval sets
   (TerjamaBench/FLORES/Belebele/human eval) before pooling.
6. **Mixture caps:** synthetic Arabizi/code-switch ≤ native share of
   gradient tokens in its slice until H3/H4 ablations say otherwise;
   native Arabizi upsampled; curriculum order (Darija → FR-switch →
   Arabizi-switch) tested, not assumed (H4).

### 4.4 Failure modes (expected, with detectors)

- **MSA collapse:** teacher defaults to formal Arabic in Latin letters.
  Detector: MSA-marker density + native gate error tags. Mitigation:
  seed anchoring, few-shot native Arabizi, rejection sampling.
- **Egyptian/Levantine contamination:** `3ayez/shu/keda`-type forms.
  Detector: non-Moroccan marker list. Mitigation: hard flag + prompt ban list
  derived from attested non-MA markers in the hunt.
- **Canonical-spelling flattening:** one spelling per word, digit density
  30% (pilot-measured) vs 16% native. Detector: §4.3.3 distribution checks.
  Mitigation: variant sampling from attested frequencies; few-shot variance.
- **Switch-point implausibility:** FR inserted where Moroccans don't switch
  (random substitution). Detector: run-length/position histograms + native
  gate. Mitigation: native-frame slots only (§3 lane 2).
- **Register/domain skew replication:** synthesis amplifies forum/joke
  register because seeds do. Detector: domain/register quotas vs target
  matrix. Mitigation: scenario-slot quotas; panel data for missing registers.
- **Profanity/toxicity carry-over:** native Arabizi web text includes
  explicit jokes/insults. Detector: profanity lexicon tag (to build —
  currently missing, §7). Policy: tag, don't silently sanitise into fake
  politeness (data-program §5.5); SFT safety data teaches behaviour.
- **Teacher-terms contamination:** any frontier-model text/label entering
  the pool, including via few-shot examples written elsewhere.
  Mitigation: provenance on every record; examples only from native ids.
- **Model collapse / tail loss:** iterating synthesis on synthetic seeds.
  Mitigation: seeds always native; native anchor floor in mixture;
  diversity metrics per release (data-program §3 Tier C warnings).

## 5. Transliteration pilot (deliverable 4)

Rule-based, no GPU teacher (`transliterate.py` + `pilot.py`): 500 native
Arabic-script Darija sentences (5–20 tokens, ≥2 strong Darija markers,
0 strong MSA markers, per-domain cap 25, 186 domains, candidate pool only)
→ canonical Arabizi. Mapping: digit-letters 3=ع 7=ح 9=ق 5=خ 2=ء, ch=ش,
gh=غ, ou/w and i/y by position, ة→a, ال→l-, shadda doubling, epenthetic
`e` in vowel-less clusters, plus lexicon overrides for high-frequency
function words pairing audit-v0 Arabic markers with their Arabizi seed
forms. Latin/FR/EN tokens pass through untouched (code-switch preserved).

Quality stats (`pilot_stats.json`, 6,428 Arabic words):

| Metric | Value | Reading |
|---|---:|---|
| Lexicon-override share | 31.6% of words | function words are lookup, content words are rules |
| Ambiguous-letter decisions | 1.59 / word | و/ي/ة/ق/خ/ش… each forced one spelling of several attested |
| Epenthetic vowel insertions | 0.092 / word | guessed vowels Arabic script doesn't write |
| Unknown chars | 0 | mapping covers the pilot alphabet |
| Char length ratio Arabizi/Arabic | 1.07 | — |
| Digit-letter word share | 30.2% (native: 16.0% of Latin tokens) | **canonical spelling over-digitizes ~1.9×** |
| Round-trip exact (rule-only words) | 56.9% | expected low: short vowels written in Arabizi, not Arabic |
| Round-trip consonant skeleton | 88.8% | the meaningful fidelity metric; losses = fused prefixes, doubling, ة/ه |

Eyeball: output is readable Darija Arabizi with visible rule artefacts
(`ken3trf` for كنعترف, `l3amlat`, `mtoutrch`) — a bridge representation
for H3 auxiliary pairs and back-transliteration verification, **not**
native-quality text. Every record is labelled
`origin_type=synthetic_transliteration, pool=pilot_unvalidated`.
Next iteration before any scale-up: variant sampling calibrated to §2
(digit density, `dyal/dial`-type splits), a learned transliterator
trained *only* on native pairs + Apache-teacher output if the gate
demands it, and the native ≥85% spot-check on this exact pilot.

## 6. Honest limits

- Detector precision/recall unmeasured; yields are heuristic counts, not
  validated native counts. Generic markers (`ana/hada/dar`) admit
  non-Moroccan Latin text; Arabizi without markers/digit-letters is missed
  (recall lower bound). Hand-labelled sample gates everything.
- `arb_Latn` is pan-Arab and old (CC 2013–2024 dumps); Moroccan share is
  inferred by markers, region is `unknown`, Hassaniya/Souss/Shamali
  presence unmeasured. Forum/joke/lyric register dominates.
- Rejects-pool extrapolation (~25k sentences) is a cluster-sample estimate
  before dedup/precision losses; the true unique yield could be far lower.
- Pilot quality is *measured mechanically* (round-trip, ambiguity) but
  *unvalidated by native speakers*. 88.8% skeleton fidelity ≠ 88.8%
  authenticity.
- Teacher Darija quality (Qwen3-4B/8B) is unmeasured in this track; §4 is a
  design with gates, not a result. Kaggle throughput is an estimate.
- Licence: ODC-By compilation ≠ page rights; Wikipedia slice quarantined
  pending D2; projenix overlap deduped but provenance still derivative —
  reproduce selection from FineWeb-2 directly for the training pool
  (audit v0 D5).

## 7. Next steps / decisions needed

1. Hand-label ≥300 extracted sentences (stratified by bucket/source) →
   precision/recall of v0 detector; tune thresholds. *(Gates all pooling.)*
2. Native spot-check the 500-sentence pilot (≥85% gate) → decide
   rule-pairs at scale vs learned transliterator.
   *Pack built 20 Dec 2026, not sent: `data/spot-check/arabizi-pilot-v0/`
   (500 items × 2 blind ratings, positive + negative controls; scorer
   `src/spot_check/score.py`).*
3. Mine full `arb_Latn_removed` (194k docs) with dedup-first pipeline;
   measure true unique yield vs the §1 estimate. Domain-filtered
   `fra_Latn` `.ma` mining pass as a separate measurement.
4. Profanity/toxicity tagging for Arabizi buckets (currently absent).
5. Apache-teacher smoke test on Kaggle: Qwen3-4B-Instruct-2507 licence
   re-verification + throughput + 200-item grounded generation →
   §4.3 filters → native gate. No scale-up before the gate passes.
6. Decisions for Aymane: D2 (Wikipedia SA) and D5 (projenix vs reproduce)
   from audit v0 apply unchanged; plus whether rejects-pool text may enter
   training after gates, or stays measurement-only.
