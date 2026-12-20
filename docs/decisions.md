# Decisions log

Owner decisions, dated. Each entry: decision, rationale, consequence,
revisit trigger. Licence decisions D1–D5 below are the recommended
defaults from `docs/data-audit-v0.md` §4, accepted by the owner
(Aymane) on 19 Dec 2026. They are recorded in provenance records via
`licence_decision` (see `data/PROVENANCE.md`). This log is not legal
advice; licence positions flagged as unsettled/grey in the audit remain
so until a legal view or written clarification exists.

## 19 Dec 2026 (later, 22:12 UTC) — D3 revised: DODa text approved for training

Supersedes the D3 entry below. Aymane chose this option himself on the
licence decision card ("Also use DODa").

- **New evidence:** the conflict is resolved. The repo's current `LICENSE`
  file (github.com/darija-open-dataset/dataset, checked 19 Dec 2026) is
  *Creative Commons Attribution-NonCommercial 4.0*; the README says
  commercial use needs the authors' permission. DODa text is NC, not MIT.
- **Decision:** DODa text **is approved for training**
  (`licence_status: non_commercial`, `licence_decision: approved_train`,
  decided_by Aymane, 2026-12-19).
- **Consequence:** any model trained on DODa is released for
  **non-commercial use only**. Attribution to Outchakoucht & Es-Samaali
  (arXiv 2103.09687, 2405.13016). Keep DODa rows separable by
  `source.dataset_id` so a commercial-clean variant can be retrained
  without them. DODa-500K is ~90% synthetic (452K of 500K rows): tag those
  `synthetic`, prefer the ~48K human rows.
- **Unchanged:** DODa-audio stays gated/quarantined until access is
  granted and terms re-verified. The clarification email below is now
  optional (only useful to ask for commercial permission); still not sent.
- **Revisit trigger:** a decision to release commercially, which requires
  dropping DODa or written commercial permission from the authors.

## 19 Dec 2026 — Licence decisions D1–D5 (data audit v0 §4)

### D1 — PADIC (GPLv3): eval/dev only

- **Decision:** Option (a) from the audit — PADIC is **eval/dev only**
  until a legal view exists. Not in any training pool; not redistributed
  as part of a training corpus.
- **Rationale:** GPLv3 copyleft clearly covers redistributing the corpus;
  whether it reaches model weights trained on it is legally unsettled.
  Size is negligible for training (~6,400 parallel sentences/variety,
  Moroccan Casablanca/Rabat added after the 2015 paper, ~0.04M words /
  ~0.05–0.09M tokens) — its value is parallel quality for evaluation,
  so the cost of eval-only is near zero.
- **Consequence:** Provenance records for PADIC carry
  `licence_status: copyleft`, `pool: eval_only` (or `dev`), and a
  `licence_decision` citing D1, 19 Dec 2026. No PADIC text in SFT/CPT
  mixtures or in any released dataset. Budget tables exclude it from
  training tokens.
- **Revisit trigger:** A written legal view on GPLv3 reach to model
  weights, or a planned GPL-aware release (audit option b), or the
  maintainers offering the corpus under different terms. Revisit before
  any release decision (Phase 5 gate) regardless.

### D2 — Moroccan Wikipedia (CC BY-SA): include as labelled slice

- **Decision:** Option (a) from the audit — **include** Moroccan
  Wikipedia as a labelled `formal_darija_wiki` slice, with attribution
  and share-alike tracked per-slice on the release data card. Source is
  the **Wikimedia dump directly** (`wikimedia/wikipedia`,
  config `20231101.ary`, rev `b04c8d1ceb2f5cd4588862100d08de323dccfbaa`
  as audited; a fresh dump may be pinned when the pool is built).
  Do **not** use the `atlasia/Moroccan-Darija-Wiki-Dataset` repack
  (gated; card claims CC BY 4.0, inconsistent with Wikipedia's
  share-alike terms).
- **Rationale:** 20231101 dump: 8,087 articles, 1.14M words
  (~1.5–2.6M tokens); live site at audit date 21,280 articles /
  5.35M article words, so a fresh dump roughly quintuples it. It is
  formal-register native text — useful labelled, not conversational
  Darija. Card states CC BY-SA 3.0 + GFDL; site text is CC BY-SA 4.0.
  Share-alike binds redistribution of the text/derivative databases;
  reach to weights is grey, which per-slice tracking keeps visible
  and reversible (the slice can be dropped without rebuilding the rest).
- **Consequence:** Provenance records carry `licence_status: share_alike`,
  `register: formal_darija_wiki`, attribution string, and a
  `licence_decision` citing D2, 19 Dec 2026 — satisfying the schema rule
  that share-alike in the train pool requires a dated decision.
  The release data card must carry per-slice licences; if it cannot,
  this slice does not ship (audit condition). Cross-source dedup
  against FineWeb-2 still applies. Register skew (formal/wiki
  orthography) must be capped in mixture proportions, not treated as
  spoken Darija.
- **Revisit trigger:** Release/data-card design cannot carry per-slice
  licences; a legal view that share-alike reaches weights in a way the
  project will not accept; or a fresh dump's terms differ from those
  audited. Re-check terms at dump pin time.

### D3 — DODa licence conflict: treat as non-commercial, request clarification (SUPERSEDED for DODa text, see revised D3 above)

- **Decision:** Treat DODa text as **CC BY-NC 4.0 (non-commercial) until
  clarified in writing** — do not train on it. DODa-audio
  (`atlasia/DODa-audio-dataset`, 12,743 clips, Arabic + Latin
  transcripts + English) states MIT on the card but is gated:
  metadata only until access is granted and terms are re-verified on
  grant. Request access and ask the maintainers to resolve the text
  licence conflict (draft below; **not sent** — sending requires a
  separate owner go-ahead).
- **Rationale:** DODa text licence conflicts across sources: paper says
  MIT (Outchakoucht & Es-Samaali 2021), project site says CC BY-NC 4.0.
  Under the project's licence-clean-by-default rule, the restrictive
  reading governs until the rights holder resolves it. DODa-audio's
  Arabic+Latin transcript pairing is exactly the Arabizi pairing the
  audit found absent from FineWeb-2, which makes clarification worth
  pursuing rather than silent exclusion — but gated access means the
  card's MIT claim is unverified against actual grant terms.
- **Consequence:** DODa text: `licence_status: conflicting` /
  treated as `non_commercial`, `pool: quarantine` (eval-only at most,
  never `train`). DODa-audio: `licence_status: gated`,
  `pool: quarantine`, metadata only; no download into any pool.
  Neither is counted in any token budget. No contact has been made
  as of this entry.
- **Revisit trigger:** Written clarification from the maintainers
  resolving MIT vs CC BY-NC for the text, and/or gated access granted
  with terms re-verified. If clarification confirms NC, DODa stays
  out of commercial training permanently (eval/research use only
  within NC terms). If it confirms MIT/permissive in writing, a new
  dated decision entry supersedes this one before any training use.

#### Draft clarification email (D3) — NOT SENT

> Subject: DODa licence clarification — MIT (paper) vs CC BY-NC 4.0 (project site)?
>
> Dear DODa maintainers,
>
> I am building an open Moroccan Darija language-model research project
> with a licence-clean data policy (permissive sources only for
> training; non-commercial sources are excluded from training pools).
> Before deciding whether DODa can be used, I need to resolve a
> discrepancy I found between sources, checked 19 December 2026:
>
> - The DODa paper (Outchakoucht & Es-Samaali, 2021) states the dataset
>   is released under the MIT licence.
> - The project site states CC BY-NC 4.0.
> - The DODa-audio dataset card on Hugging Face
>   (`atlasia/DODa-audio-dataset`) states MIT, and access is gated.
>
> Could you please confirm:
>
> 1. Which licence governs the DODa text dataset today — MIT or
>    CC BY-NC 4.0? If it changed over time, which versions/releases
>    does each licence apply to?
> 2. Does that licence permit training a language model whose weights
>    may later be released and used commercially, with attribution?
> 3. For DODa-audio: is MIT the licence that applies on access grant,
>    and does it cover the Arabic/Latin transcripts as well as the
>    audio?
>
> Until I hear back, I am treating DODa text as non-commercial and not
> training on it. A short written reply I can cite in our data
> provenance records would be enough.
>
> Thank you for building and maintaining this resource.
>
> [Name / project / contact — to be completed by owner before sending]

### D4 — `sawalni-ai/fw-darija`: exclude

- **Decision:** Option (a) from the audit — **exclude**
  `sawalni-ai/fw-darija` (37,352 docs, gated, **no licence stated**).
  Do not download, do not train on it, do not budget its tokens.
- **Rationale:** A gated corpus with no stated licence cannot inherit
  ODC-By by assumption from FineWeb-2. Our own filtering (D5) and the
  projenix cross-check supersede it at the same scale, so exclusion
  costs nothing. Its Phase 0 figure (~75.3M tokens) is unverified.
- **Consequence:** Provenance status `excluded` / `licence_status: gated`
  + `unclear` if ever recorded; metadata-level mention in audit docs
  only. Token budgets exclude it (audit §5).
- **Revisit trigger:** Authors publish a clear licence and grant access
  on terms compatible with the licence-clean policy — and even then
  only if it adds unique text beyond our own FineWeb-2 selection after
  cross-dedup (same underlying Common Crawl pool). Audit option (b),
  contacting the authors, is not pursued unless that added value is shown.

### D5 — `projenix/Fineweb-Darija`: reproduce the selection ourselves

- **Decision:** Option (a) from the audit — **reproduce the selection
  ourselves** from FineWeb-2 `ary_Arab` at a pinned revision, with our
  own filter and native-speaker spot-check, rather than using
  `projenix/Fineweb-Darija` as-is as a training source.
- **Rationale:** projenix (ODC-By, published 18 Dec 2026, 46,534 docs /
  29.5M words, filter code + report public) is a useful independent
  cross-check — our lexicon filter labels 85.2% of a 5k subsample of
  their selection Darija-dominant, and both selections agree on scale
  (~46k docs) — but the uploader's provenance is unknown, it is a
  single-author heuristic, and no native-speaker validation is
  reported. Reproducing from the pinned FineWeb-2 revision
  (`af9c13333eb981300149d5ca60a8e9d659b276b9` as audited) gives clean
  provenance under ODC-By 1.0 with our own filter scores in every
  provenance record.
- **Consequence:** Training pool is built from FineWeb-2 directly;
  projenix remains an agreement-check reference only. The two selections
  are the same underlying Common Crawl text and are **never both
  counted** in any budget. Attribution for FineWeb-2 (ODC-By) is
  carried in provenance and the data card. Filter precision against
  native judgement is still unmeasured — the Phase 2 hand-labelled
  stratified sample (≥300 docs, audit §6) gates use of the filter to
  select training data.
- **Revisit trigger:** Our reproduction materially diverges from the
  audited scale/precision, or native spot-checks show our filter is
  worse than projenix's on labelled data — then compare filters on
  evidence (still building from FineWeb-2), rather than adopting the
  third-party selection silently.
