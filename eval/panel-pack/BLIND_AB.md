# Blind A/B judging protocol — panel pack

Implements `eval/ANNOTATION.md` §4 (Task B) and §5 (agreement). This is
for judging **model outputs** later; it is not part of the 170-item seed
review. Aymane runs the round; nobody is contacted by this document.

## Principle

Judges compare two systems' outputs on the same prompt without knowing
which system produced which. If a judge can tell which side is "our"
model, the win rate measures loyalty, not quality. Everything below
exists to keep that from happening.

## Building a round

1. Generate outputs from both systems on the same prompts, same decoding
   settings where applicable; log model + version + settings outside the
   judge sheets (reporting template: `eval/SPEC.md` §5).
2. Put them in a JSONL file, one record per prompt:
   `{"item_id", "task", "prompt", "output_1", "output_2"}`.
3. Build the sheets:
   ```
   python3 eval/panel-pack/make_blind_ab.py \
       --input outputs.jsonl --system-1 <name> --system-2 <name> \
       --judges A B C D --seed <private integer> --out-dir blind-round-1/
   ```
   This produces one `blind_ab_judge_<LETTER>.csv` per judge and one
   `blind_ab_key_DO_NOT_SEND.csv`. Guarantees of the generator:
   - **No model names in judge sheets** — system names exist only in the
     key file (verified by grep in testing; re-check before sending:
     `grep -i <model-name> blind_ab_judge_*.csv` must find nothing).
   - A/B side randomised per pair, exactly half the pairs flipped, so
     neither system sits systematically on side A.
   - Pair order shuffled; row order shuffled differently per judge.
   - Each pair goes to 2 judges by default (rotating combinations), so
     agreement is estimable on 100% of pairs. `ANNOTATION.md` §5 floor
     is ≥2 judges on a ≥30% overlap subsample; if judge time forces
     `--judges-per-pair 1`, single-judged pairs must be flagged in
     reporting and a ≥30% double-judged subsample kept.
   - Same A/B assignment for both judges of a pair, so their
     preferences compare directly; side effects are handled by the
     per-pair randomisation and recorded in the key.
4. Formatting tells: normalise formatting only where formatting is not
   part of the task. Script and register **are** part of the task and
   stay visible (an Arabic-script answer to an Arabizi prompt must look
   like what it is). If one system always emits markdown headers and
   the other never does, strip that tell or the round is not blind —
   note what was normalised in the round log.

## Judging rules (tell the judges; also in the template notes)

- For each pair: `preference_overall` = `A`, `B`, or `tie`. **Ties are
  allowed and reported**; forced choice inflates win rates.
- Score each output 1–5 per axis: `authenticity` (sounds like a real
  Moroccan writing this), `fidelity` (script/register/mix as the prompt
  asked), `fluency` (correctness), `cultural` (appropriateness, local
  references). Anchors: `eval/SPEC.md` §5 / `GUIDE.md`. Score axes
  separately; never average fidelity into fluency.
- A fluent answer in the wrong script/register loses on fidelity even
  if its content is perfect.
- Judge alone, do not discuss pairs mid-round, do not paste outputs
  into AI tools. A judge never sees the same prompt's pair twice in one
  session and does not judge outputs for prompts they authored in the
  same round. Anyone who wrote training data for one compared system
  does not judge that comparison (`ANNOTATION.md` §1).
- Time: 2–4 minutes per pair (`ANNOTATION.md` §7). A 100-pair round
  double-judged by 4 judges = 50 pairs each ≈ 1.7–3.3 hours each.

Template: `blind_ab_template.csv` (2 invented EXAMPLE rows showing the
format; delete them — real sheets come from the generator).

## Unblinding and reporting

1. Collect all judge sheets **before** opening the key. Unblinding
   early, even "just to check progress", ends the blindness.
2. Agreement first, on blind labels: Cohen/Fleiss κ on
   `preference_overall` (A/B/tie) via
   `python3 src/agreement.py --field preference_overall blind_ab_judge_*.csv`
   (it joins judge sheets on `item_id`, one pair per item per round).
   Rubric axes: report
   per-axis agreement (quadratic-weighted κ or ICC, target ≥0.70,
   `ANNOTATION.md` §5); `agreement.py` covers the categorical field,
   rubric-axis κ is not yet implemented — do not claim it until it is.
3. Then unblind with the key and report: win/tie/loss counts and win
   rate with 95% CI (paired bootstrap over prompts), per slice
   (script × register × region — never pooled only), side-balance
   check (did side A win suspiciously often?), ≥5 verbatim failure
   examples, judge count + agreement, seed, model versions, decoding
   settings, eval version + hash.
4. Power honesty (`SPEC.md` §4): 100 pairs → win-rate CI ≈ ±9.8pp at
   worst case. A 55/45 split at n=100 is not evidence either system is
   better. Say so in the report instead of rounding it into a win.
