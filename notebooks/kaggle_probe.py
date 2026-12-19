# %% [markdown]
# # Darija base-model probe (Track D, EXP-20261219-01)
# One model per run. Edit CONFIG (MODEL_ID + input paths), Run All.
# Kaggle: Accelerator = GPU T4 x2 (probe uses ONE T4; 2nd card is headroom),
# Internet ON. Results -> /kaggle/working/probe_results/<model-slug>/
# Re-running skips finished stages (resume-safe). See docs/probe-plan.md.
#
# CURRENT SETTING: PROVISIONAL PILOT (EXP-20261219-02) - Qwen/Qwen3.5-4B-Base only,
# inputs = darija-provisional-v0 (AI-drafted unreviewed prompts + non-held-out PPL
# texts). Purpose: validate the pipeline and measure real VRAM / throughput on a T4.
# Outputs are tagged PROVISIONAL and are NOT eval evidence. For the real probe,
# set PROVISIONAL=False and point the input paths at the frozen eval set.

# %%
# --- 0. Pinned stack (verified coherent set, Dec 2026; T4 = fp16, NO bf16/FA2) ---
# unsloth/trl/peft are pinned for the later QLoRA phase and version-logged here;
# the probe itself loads via transformers+bitsandbytes directly, because several
# candidates are multimodal/hybrid architectures FastLanguageModel may not wrap.
PINNED = {
    "unsloth": "2026.12.3", "trl": "0.23.1", "transformers": "5.5.4",
    "peft": "0.18.1", "bitsandbytes": "0.50.2", "accelerate": ">=0.34.1",
    "datasets": ">=3.4.1,<5", "huggingface_hub": ">=0.34.0",
}
import os, subprocess, sys
if os.environ.get("PROBE_INSTALL", "1") == "1":
    pkgs = [f"{k}=={v}" if v[0].isdigit() else f"{k}{v}" for k, v in PINNED.items()]
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *pkgs], check=True)

# %%
# --- 1. CONFIG: edit MODEL_ID per run (one model per session is safest for disk) ---
CONFIG = {
    # Shortlist (base checkpoints, all Apache-2.0, ungated at check time 2026-12-19):
    #   Qwen/Qwen3.5-4B-Base            Qwen/Qwen3.5-9B-Base
    #   Qwen/Qwen3-4B-Base              Qwen/Qwen3-8B-Base   Qwen/Qwen3-14B-Base
    #   google/gemma-4-E4B              google/gemma-4-12B
    #   mistralai/Ministral-3-8B-Base-2512   mistralai/Ministral-3-14B-Base-2512
    "MODEL_ID": "Qwen/Qwen3.5-4B-Base",
    "REVISION": None,                 # pin a commit hash here once chosen; logged either way
    "SEED": 42,
    # PROVISIONAL pilot: True stamps every stage + summary and suffixes the output dir,
    # so pilot numbers cannot be mixed into the real baseline table.
    "PROVISIONAL": True,
    "INPUT_SET": "darija-provisional-v0",   # MANIFEST.json sha256s go in the experiment log
    # Inputs (attach as a Kaggle Dataset; paths under /kaggle/input/<dataset>/...).
    # Either may be None/missing -> that stage is skipped with a logged warning,
    # EXCEPT generation, which falls back to built-in SMOKE prompts (not eval data).
    # Real probe: /kaggle/input/darija-eval-v0/{items,ppl_text}.jsonl (Track A/C, frozen).
    # Pilot: built by src/build_provisional_inputs.py -> data/provisional-v0/.
    "EVAL_ITEMS_JSONL": "/kaggle/input/darija-provisional-v0/items.jsonl",
    "PPL_TEXT_JSONL": "/kaggle/input/darija-provisional-v0/ppl_text.jsonl",  # {"id","slice","text"}
    "OUTPUT_ROOT": "/kaggle/working/probe_results",
    "MAX_SEQ": 2048,                  # ppl chunk / prompt truncation
    "PPL_STRIDE": 1024,               # sliding-window stride for long ppl texts
    "MAX_PPL_TEXTS_PER_SLICE": 60,
    "MAX_GEN_PROMPTS": 24,
    "GEN_MAX_NEW_TOKENS": 96,
    "USE_CHAT_TEMPLATE": False,       # base probe = raw completion; keep False for comparability
    "RUN_PUBLIC_MCQ": True,           # DialectalArabicMMLU (CC-BY-4.0), Moroccan + controls
    "MCQ_PER_DIALECT": {"MAG": 500, "MSA": 200, "ENG": 200},
    "MCQ_BATCH": 8,
    "LOAD_IN_4BIT": True,             # NF4, fp16 compute (Turing-safe)
}
# HF cache: BF16 downloads are 8-30 GB and /kaggle/working saved disk is ~20 GB.
# Keep the cache on scratch (wiped at session end); only results persist.
os.environ.setdefault("HF_HOME", "/kaggle/temp/hf" if os.path.isdir("/kaggle") else os.path.expanduser("~/.cache/hf"))
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

# %%
import csv, hashlib, json, math, random, re, time, unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

random.seed(CONFIG["SEED"]); np.random.seed(CONFIG["SEED"]); torch.manual_seed(CONFIG["SEED"])
SLUG = re.sub(r"[^A-Za-z0-9_.-]+", "__", CONFIG["MODEL_ID"]) + ("__PROVISIONAL" if CONFIG["PROVISIONAL"] else "")
if CONFIG["PROVISIONAL"]:
    print("=" * 72 + "\nPROVISIONAL PILOT: pipeline validation only. Results are NOT eval evidence.\n" + "=" * 72)
OUT = Path(CONFIG["OUTPUT_ROOT"]) / SLUG
OUT.mkdir(parents=True, exist_ok=True)
CFG_HASH = hashlib.sha256(json.dumps({k: v for k, v in CONFIG.items()}, sort_keys=True, default=str).encode()).hexdigest()[:12]
print(f"model={CONFIG['MODEL_ID']} slug={SLUG} cfg_hash={CFG_HASH} out={OUT}")
assert torch.cuda.is_available(), "No GPU: set Kaggle Accelerator to GPU T4 x2"
for i in range(torch.cuda.device_count()):
    p = torch.cuda.get_device_properties(i)
    print(f"GPU{i}: {p.name} {p.total_memory/2**30:.1f} GiB cc={p.major}.{p.minor}")
assert torch.cuda.get_device_capability(0)[0] >= 7, "unexpected GPU"
# T4 is Turing (cc 7.5): fp16 yes, bf16 tensor cores NO, FlashAttention-2 NO.
COMPUTE_DTYPE = torch.float16

def stage_done(name):
    f = OUT / f"{name}.json"
    if f.exists():
        try:
            d = json.loads(f.read_text())
            if d.get("cfg_hash") == CFG_HASH:
                print(f"[resume] skip {name}"); return d
        except Exception:
            pass
    return None

def save_stage(name, payload):
    payload = {"cfg_hash": CFG_HASH, "model_id": CONFIG["MODEL_ID"], "provisional": CONFIG["PROVISIONAL"],
               "input_set": CONFIG["INPUT_SET"], **payload}
    (OUT / f"{name}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    return payload

def read_jsonl(path):
    if not path or not Path(path).exists():
        print(f"[warn] missing input: {path}"); return []
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    print(f"[data] {path}: {len(rows)} rows"); return rows

def pick(row, *keys, default=None):
    for k in keys:
        if row.get(k) not in (None, ""):
            return row[k]
    return default

# %%
# --- 2. Load tokenizer + model (4-bit NF4, fp16 compute, eager attention) ---
from transformers import AutoTokenizer, BitsAndBytesConfig
import transformers, bitsandbytes
print("versions:", {"transformers": transformers.__version__, "bitsandbytes": bitsandbytes.__version__,
                    "torch": torch.__version__, "pinned": PINNED})
tok = AutoTokenizer.from_pretrained(CONFIG["MODEL_ID"], revision=CONFIG["REVISION"], trust_remote_code=False)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
print(f"tokenizer: class={type(tok).__name__} vocab={len(tok)} eos={tok.eos_token!r} pad={tok.pad_token!r} "
      f"chat_template={'yes' if getattr(tok, 'chat_template', None) else 'no'}")

bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=COMPUTE_DTYPE)
load_kw = dict(revision=CONFIG["REVISION"], trust_remote_code=False,
               quantization_config=bnb if CONFIG["LOAD_IN_4BIT"] else None,
               dtype=COMPUTE_DTYPE, attn_implementation="eager",
               device_map={"": 0})  # single T4; splitting 4-bit across cards only slows the probe
model, load_err = None, []
for cls_name in ("AutoModelForCausalLM", "AutoModelForImageTextToText", "AutoModelForVision2Seq"):
    cls = getattr(transformers, cls_name, None)
    if cls is None:
        continue
    try:
        t0 = time.time(); model = cls.from_pretrained(CONFIG["MODEL_ID"], **load_kw); model.eval()
        print(f"loaded via {cls_name} in {time.time()-t0:.0f}s; "
              f"VRAM alloc={torch.cuda.memory_allocated()/2**30:.2f} GiB peak={torch.cuda.max_memory_allocated()/2**30:.2f} GiB")
        break
    except Exception as e:  # architecture not covered by this auto-class; try next
        load_err.append(f"{cls_name}: {type(e).__name__}: {e}"); print("[load-try]", load_err[-1])
if model is None:
    raise RuntimeError("All auto-classes failed:\n" + "\n".join(load_err))
MODEL_REVISION = getattr(model.config, "_commit_hash", None)
print("config:", model.config.model_type, "| revision:", MODEL_REVISION)

@torch.no_grad()
def logits_for(input_ids, attention_mask=None):
    out = model(input_ids=input_ids, attention_mask=attention_mask)
    logits = getattr(out, "logits", None)
    if logits is None and isinstance(out, (tuple, list)):
        logits = out[0]
    if logits is None:
        raise RuntimeError(f"model output has no .logits (type={type(out).__name__}); "
                           "multimodal wrapper may need its language-model submodule")
    return logits

def encode(text):
    return tok(text, add_special_tokens=False)["input_ids"]

# %%
# --- 3. Perplexity / bits-per-byte per slice (BPB is the cross-tokenizer metric) ---
def nll_of_ids(ids):
    """Total NLL (nats) and scored-token count for one token-id sequence."""
    ids = ids[: CONFIG["MAX_SEQ"]]
    if len(ids) < 2:
        return 0.0, 0
    x = torch.tensor([ids], device="cuda")
    logits = logits_for(x)[0, :-1].float()
    targets = x[0, 1:]
    nll = torch.nn.functional.cross_entropy(logits, targets, reduction="sum").item()
    return nll, int(targets.numel())

def run_ppl():
    done = stage_done("ppl")
    if done: return done
    rows = read_jsonl(CONFIG["PPL_TEXT_JSONL"])
    items = read_jsonl(CONFIG["EVAL_ITEMS_JSONL"])
    # PPL texts may also arrive inside items.jsonl as {"task":"ppl","slice":...,"text":...}
    rows += [r for r in items if str(pick(r, "task", "type", default="")).lower() in ("ppl", "perplexity")]
    if not rows:
        return save_stage("ppl", {"status": "skipped_no_input", "slices": {}})
    by_slice = defaultdict(list)
    for r in rows:
        text = pick(r, "text", "content", "passage")
        if text:
            by_slice[str(pick(r, "slice", "script", "register", "lang", default="unknown"))].append((str(pick(r, "id", default=len(by_slice))), text))
    slices, per_text, t0, tot_tok = {}, [], time.time(), 0
    for sl, texts in sorted(by_slice.items()):
        texts = texts[: CONFIG["MAX_PPL_TEXTS_PER_SLICE"]]
        nll_sum = tok_sum = byte_sum = 0
        for tid, text in texts:
            ids = encode(text)
            # sliding window so long texts are fully scored, each token once
            prev_end, nll_t, tok_t = 0, 0.0, 0
            for begin in range(0, max(1, len(ids) - 1), CONFIG["PPL_STRIDE"]):
                end = min(begin + CONFIG["MAX_SEQ"], len(ids))
                chunk = ids[begin:end]
                n, c = nll_of_ids(chunk)
                keep = max(0, (end - 1) - max(prev_end, begin))  # newly scored targets
                if c and keep < c:  # rescale: approximate by mean NLL of chunk (stride>=seq/2 keeps this small)
                    n = n / c * keep; c = keep
                nll_t += n; tok_t += c; prev_end = end - 1
                if end >= len(ids): break
            b = len(text.encode("utf-8"))
            per_text.append({"id": tid, "slice": sl, "tokens": tok_t, "bytes": b,
                             "bpb": (nll_t / math.log(2) / b) if b else None,
                             "ppl": math.exp(nll_t / tok_t) if tok_t else None})
            nll_sum += nll_t; tok_sum += tok_t; byte_sum += b
        tot_tok += tok_sum
        slices[sl] = {"n_texts": len(texts), "tokens": tok_sum, "bytes": byte_sum,
                      "tokens_per_byte": tok_sum / byte_sum if byte_sum else None,
                      "bpb": nll_sum / math.log(2) / byte_sum if byte_sum else None,
                      "ppl": math.exp(nll_sum / tok_sum) if tok_sum else None}
        print(f"[ppl] {sl}: n={len(texts)} tok={tok_sum} BPB={slices[sl]['bpb']:.4f} ppl={slices[sl]['ppl']:.2f}")
    dt = time.time() - t0
    with open(OUT / "ppl_per_text.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "slice", "tokens", "bytes", "bpb", "ppl"]); w.writeheader(); w.writerows(per_text)
    return save_stage("ppl", {"status": "ok", "slices": slices, "seconds": dt,
                              "scored_tokens": tot_tok, "tok_per_s": tot_tok / dt if dt else None})

ppl_result = run_ppl()

# %%
# --- 4. Generation probe: register fidelity (greedy + sampled, fixed seeds) ---
# Built-in prompts are SMOKE tests only (author-written, tiny). Real scoring uses
# Track A items: {"task":"generation"|"register","id","slice"/"script","prompt",...}
SMOKE_PROMPTS = [
    {"id": "smoke-arabizi-1", "slice": "arabizi", "prompt": "Salam khoya, labas? Gouliya, achno ghadi ndir lyoum? Ana bghit nmchi l souk bach"},
    {"id": "smoke-arabizi-2", "slice": "arabizi", "prompt": "A sahbi, lbarah mchit l l9ahwa w l9it"},
    {"id": "smoke-arabic-1", "slice": "darija_arabic", "prompt": "السلام عليكم، لاباس؟ بغيت نسولك على واحد الحاجة، واش ممكن"},
    {"id": "smoke-codeswitch-1", "slice": "code_switch_fr", "prompt": "Franchement a khoya, had le projet rah compliqué bezzaf, mais ghadi nkammlouh hit"},
    {"id": "smoke-msa-1", "slice": "msa_control", "prompt": "يعتبر التعليم من أهم العوامل التي تساهم في"},
    {"id": "smoke-fr-1", "slice": "fr_control", "prompt": "Bonjour, je voudrais savoir si le train pour Casablanca part à"},
]

def script_of(text):
    ar = sum(1 for ch in text if "\u0600" <= ch <= "\u06FF")
    la = sum(1 for ch in text if ch.isalpha() and ord(ch) < 0x250)
    if ar + la == 0: return "none"
    return "arabic" if ar / (ar + la) > 0.7 else ("latin" if la / (ar + la) > 0.7 else "mixed")

def run_generation():
    done = stage_done("generation")
    if done: return done
    items = read_jsonl(CONFIG["EVAL_ITEMS_JSONL"])
    prompts = [{"id": str(pick(r, "id", default=i)), "slice": str(pick(r, "slice", "script", "register", default="unknown")),
                "prompt": pick(r, "prompt", "input", "text")}
               for i, r in enumerate(items)
               if str(pick(r, "task", "type", default="")).lower() in ("generation", "register", "register_fidelity", "completion")]
    prompts = [p for p in prompts if p["prompt"]][: CONFIG["MAX_GEN_PROMPTS"]]
    source = "eval_items"
    if not prompts:
        prompts, source = SMOKE_PROMPTS, "builtin_smoke_NOT_EVAL"
        print("[warn] no generation items; using built-in smoke prompts (do not report as eval)")
    rows, t0, gen_tok = [], time.time(), 0
    for p in prompts:
        text_in = p["prompt"]
        if CONFIG["USE_CHAT_TEMPLATE"] and getattr(tok, "chat_template", None):
            text_in = tok.apply_chat_template([{"role": "user", "content": text_in}], tokenize=False, add_generation_prompt=True)
        ids = torch.tensor([encode(text_in)[-CONFIG["MAX_SEQ"]:]], device="cuda")
        for mode, kw in (("greedy", dict(do_sample=False)),
                         ("sampled_s42", dict(do_sample=True, temperature=0.8, top_p=0.95))):
            torch.manual_seed(CONFIG["SEED"]); random.seed(CONFIG["SEED"])
            out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids),
                                 max_new_tokens=CONFIG["GEN_MAX_NEW_TOKENS"],
                                 pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id, **kw)
            new = out[0, ids.shape[1]:]
            gen_tok += int(new.numel())
            comp = tok.decode(new, skip_special_tokens=True)
            rows.append({**p, "mode": mode, "completion": comp,
                         "prompt_script": script_of(p["prompt"]), "completion_script": script_of(comp),
                         "script_match": script_of(p["prompt"]) == script_of(comp),
                         "n_new_tokens": int(new.numel())})
            print(f"[gen] {p['id']} {mode}: {comp[:120]!r}")
    dt = time.time() - t0
    with open(OUT / "generations.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    agg = {}
    for mode in ("greedy", "sampled_s42"):
        sub = [r for r in rows if r["mode"] == mode]
        agg[mode] = {"script_match_rate": float(np.mean([r["script_match"] for r in sub])) if sub else None, "n": len(sub)}
    return save_stage("generation", {"status": "ok", "source": source, "aggregate": agg, "rows": rows,
                                     "seconds": dt, "gen_tokens": gen_tok, "tok_per_s": gen_tok / dt if dt else None})

gen_result = run_generation()

# %%
# --- 5. Public MCQ subset: DialectalArabicMMLU Moroccan (+MSA/ENG controls) ---
# MBZUAI/Dialectal-Arabic-MMLU, CC-BY-4.0 (card), fields: dialect/qid/question/choices/answer/domain.
# DarijaMMLU is deliberately NOT run here: ~2/3 of its rows derive from ArabicMMLU
# (CC-BY-NC) despite an MIT card tag -> NC flag, see docs/probe-plan.md.
LETTERS = ["A", "B", "C", "D", "E"]
def mcq_prompt(q, choices):
    opts = "\n".join(f"{LETTERS[i]}. {c}" for i, c in enumerate(choices))
    return f"السؤال: {q}\n{opts}\nالجواب:"

def run_mcq():
    done = stage_done("mcq")
    if done: return done
    if not CONFIG["RUN_PUBLIC_MCQ"]:
        return save_stage("mcq", {"status": "skipped_disabled"})
    try:
        from datasets import load_dataset
        ds = load_dataset("MBZUAI/Dialectal-Arabic-MMLU", split="test")
    except Exception as e:
        return save_stage("mcq", {"status": "skipped_load_failed", "error": f"{type(e).__name__}: {e}"})
    print("[mcq] dialect values:", sorted(set(ds["dialect"])))
    def dialect_key(v):
        v = str(v).strip().upper()
        return {"MAG": "MAG", "MOROCCAN": "MAG", "MSA": "MSA", "ENG": "ENG", "ENGLISH": "ENG"}.get(v, v)
    rng = random.Random(CONFIG["SEED"])
    letter_ids = []
    for L in LETTERS:  # first-token id of " A" style continuation
        cand = encode(" " + L) or encode(L)
        letter_ids.append(cand[0])
    results, rows = {}, []
    for want, cap in CONFIG["MCQ_PER_DIALECT"].items():
        idx = [i for i, d in enumerate(ds["dialect"]) if dialect_key(d) == want]
        rng.shuffle(idx); idx = idx[:cap]
        if not idx:
            results[want] = {"status": "no_rows_for_dialect"}; continue
        correct, t0 = 0, time.time()
        for s in range(0, len(idx), CONFIG["MCQ_BATCH"]):
            batch = [ds[i] for i in idx[s:s + CONFIG["MCQ_BATCH"]]]
            prompts = [mcq_prompt(b["question"], b["choices"]) for b in batch]
            enc = [encode(p)[-CONFIG["MAX_SEQ"]:] for p in prompts]
            maxlen = max(len(e) for e in enc)
            pad = tok.pad_token_id
            x = torch.tensor([[pad] * (maxlen - len(e)) + e for e in enc], device="cuda")  # left-pad
            attn = torch.tensor([[0] * (maxlen - len(e)) + [1] * len(e) for e in enc], device="cuda")
            last = logits_for(x, attn)[:, -1].float()
            for j, b in enumerate(batch):
                k = len(b["choices"])
                pred = int(torch.argmax(last[j, letter_ids[:k]]).item())
                ok = pred == int(b["answer"]); correct += ok
                rows.append({"dialect": want, "qid": b.get("qid"), "domain": b.get("domain"),
                             "pred": LETTERS[pred], "answer": LETTERS[int(b["answer"])], "correct": ok})
        results[want] = {"n": len(idx), "accuracy": correct / len(idx), "seconds": time.time() - t0}
        print(f"[mcq] {want}: acc={results[want]['accuracy']:.3f} n={len(idx)}")
    with open(OUT / "mcq_rows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["dialect", "qid", "domain", "pred", "answer", "correct"]); w.writeheader(); w.writerows(rows)
    return save_stage("mcq", {"status": "ok", "dataset": "MBZUAI/Dialectal-Arabic-MMLU", "licence_card": "cc-by-4.0",
                              "scoring": "letter logprob, raw completion, no chat template", "by_dialect": results})

mcq_result = run_mcq()

# %%
# --- 6. Summary (one JSON to bring back to the repo) ---
summary = {
    "provisional": CONFIG["PROVISIONAL"], "input_set": CONFIG["INPUT_SET"],
    "status_note": ("PROVISIONAL pilot - pipeline validation only, NOT eval evidence" if CONFIG["PROVISIONAL"]
                    else "probe run on frozen inputs"),
    "input_sha256": {k: (hashlib.sha256(Path(CONFIG[k]).read_bytes()).hexdigest() if CONFIG[k] and Path(CONFIG[k]).exists() else None)
                     for k in ("EVAL_ITEMS_JSONL", "PPL_TEXT_JSONL")},
    "model_id": CONFIG["MODEL_ID"], "revision": MODEL_REVISION, "cfg_hash": CFG_HASH,
    "seed": CONFIG["SEED"], "load_in_4bit": CONFIG["LOAD_IN_4BIT"], "compute_dtype": "float16",
    "gpu": torch.cuda.get_device_name(0), "peak_vram_gib": torch.cuda.max_memory_allocated() / 2**30,
    "tokenizer": {"class": type(tok).__name__, "vocab": len(tok)},
    "versions": {"transformers": transformers.__version__, "bitsandbytes": bitsandbytes.__version__,
                 "torch": torch.__version__, "pinned": PINNED},
    "ppl": ppl_result, "generation_aggregate": gen_result.get("aggregate"),
    "generation_source": gen_result.get("source"), "mcq": mcq_result,
}
(OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
print(json.dumps({k: summary[k] for k in ("provisional", "model_id", "gpu", "peak_vram_gib", "input_sha256")}, indent=2))
print("DONE ->", OUT / "summary.json")
