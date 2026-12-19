#!/usr/bin/env python3
"""Tokenizer fertility audit for Moroccan Darija (Phase 1, Track B).

Reproducible, CPU-only, tokenizer-files-only (no model weights, no training).

Pinned environment used for the recorded run (19 Dec 2026):
    python 3.12.3
    tokenizers==0.23.3  huggingface_hub==2.4.0  requests==2.31.0
    numpy==1.26.4       sentencepiece==0.2.3   (ALLaM ships tokenizer.model only)
Install:  pip install --user tokenizers==0.23.3 huggingface_hub==2.4.0 \
              requests==2.31.0 numpy==1.26.4 sentencepiece==0.2.3
On this VM the shell sets PYTHONNOUSERSITE=1, so run with:
    PYTHONNOUSERSITE=0 PYTHONPATH=/home/hatch/.local/lib/python3.12/site-packages \
        python3 src/fertility_audit.py

What it does
------------
1. Verifies every shortlisted/control checkpoint on the HF Hub (existence,
   gated status, licence tag, pinned revision sha) and downloads ONLY its
   tokenizer file (tokenizer.json, or tokenizer.model for ALLaM).
   Gated checkpoints are recorded as blockers, never circumvented via mirrors.
2. Builds licence-clean text slices (see SLICES / docs/fertility-audit.md for
   provenance + licences). FLORES+ and TerjamaBench are gated (auto) and are
   NOT used without the account holder accepting their conditions; the
   parallel-content gap is documented instead of filled with a mirror.
   Arabizi / code-switch slices are AI-authored frames with slot filling
   (marked authored/uncertain, native review pending) plus a deterministic
   Arabic->Arabizi transliteration of the Darija slice (paired script effect)
   and a web-mined Arabic+Latin code-switch slice from the Darija-filtered
   FineWeb-2 sample.
3. Computes, per tokenizer x slice: tokens/word (whitespace definition,
   headline; and a regex-word alternative), tokens/char, bytes/token,
   % single-byte tokens, % unk tokens. Ratio estimators over the whole
   slice; 95% CIs by sentence-level (cluster) bootstrap, fixed seed.
   Paired bootstrap ratios vs the Qwen2.5-7B control are also reported.

Word definition (documented because it moves the headline number):
  primary   whitespace-delimited tokens containing >=1 alphanumeric char.
            Punctuation-only tokens are not words. Arabic clitics
            (wa-, bi-, li-, al-) stay attached, as in the 2.307 claim's
            presumed definition; Arabizi digit-letters (3,7,9) stay inside
            the word because there is no whitespace around them.
  alternative  regex [^\\W_]+ (Unicode letter/digit runs): splits French
            elisions (l'ecole -> 2) and hyphenated forms, keeps Arabizi
            digit-letters inside words, keeps Arabic clitics attached.
Chars = Unicode codepoints including spaces; bytes = UTF-8 bytes of the
full sentence including spaces (the tokenizer encodes spaces too).
Single-byte token = token whose covered text span is exactly 1 UTF-8 byte
(offsets method; SentencePiece: piece byte length after removing the
U+2581 word-boundary marker). Special tokens are never added.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
import requests
from huggingface_hub import HfApi
from tokenizers import Tokenizer

SEED = 20261219
BOOTSTRAP_REPS = 2000
REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "docs" / "fertility-results"
CACHE_DIR = OUT_DIR / "cache"
DS_SERVER = "https://datasets-server.huggingface.co/rows"

# ---------------------------------------------------------------- models
# (repo_id, role, tokenizer filename). Base variants preferred for the
# shortlist (that is what would be adapted); tokenizer identity between
# base/instruct and across sizes is checked by file hash, not assumed.
MODELS = [
    ("Qwen/Qwen3.5-4B-Base", "shortlist", "tokenizer.json"),
    ("Qwen/Qwen3.5-9B-Base", "shortlist", "tokenizer.json"),
    ("Qwen/Qwen3.5-4B", "shortlist-variant-check", "tokenizer.json"),
    ("Qwen/Qwen3-4B", "shortlist", "tokenizer.json"),
    ("Qwen/Qwen3-8B", "shortlist", "tokenizer.json"),
    ("Qwen/Qwen3-14B", "shortlist", "tokenizer.json"),
    ("google/gemma-4-E4B", "shortlist", "tokenizer.json"),
    ("google/gemma-4-12B", "shortlist", "tokenizer.json"),
    ("mistralai/Ministral-3-8B-Base-2512", "shortlist", "tokenizer.json"),
    ("mistralai/Ministral-3-14B-Base-2512", "shortlist", "tokenizer.json"),
    ("Qwen/Qwen2.5-7B", "control-prior-claim", "tokenizer.json"),
    ("humain-ai/ALLaM-7B-Instruct-preview", "control-arabic", "tokenizer.model"),
    ("QCRI/Fanar-1-9B", "control-arabic-substitute-for-gated-Jais", "tokenizer.json"),
    ("meta-llama/Llama-3.1-8B", "control-gated", "tokenizer.json"),
    ("inception42/Jais-2-8B-Chat", "control-gated", "tokenizer.json"),
    ("OiQ/daa-tokenizers", "darija-specific-32k-wordpiece-claim-1.274",
     "tokenizers/shared_wordpiece_32000.json"),
    ("OiQ/daa-tokenizers", "darija-specific-32k-bpe",
     "tokenizers/shared_bpe_32000.json"),
    ("SI2M-Lab/DarijaBERT", "darija-encoder-reference-licence-unstated",
     "tokenizer.json"),
]
CONTROL_ID = "Qwen/Qwen2.5-7B"

# ---------------------------------------------------------------- slices
# Web slices: (slice_name, dataset, config, split, licence, note)
WEB_SLICES = [
    ("darija_fw_filtered", "projenix/Fineweb-Darija", "default", "train",
     "ODC-By 1.0 (+ Common Crawl terms)",
     "FineWeb-2 ary_Arab docs kept by a Darija lexicon/dialect filter; "
     "filter is the dataset author's, not independently validated here"),
    ("darija_fw_rawlabel", "HuggingFaceFW/fineweb-2", "ary_Arab", "train",
     "ODC-By 1.0 (+ Common Crawl terms)",
     "Raw GlotLID ary_Arab label; known heavy MSA contamination"),
    ("darija_wiki", "wikimedia/wikipedia", "20231101.ary", "train",
     "CC BY-SA 3.0 / GFDL",
     "Moroccan Wikipedia; formal/encyclopedic register, not vernacular"),
    ("msa_fw", "HuggingFaceFW/fineweb-2", "arb_Arab", "train",
     "ODC-By 1.0 (+ Common Crawl terms)", "MSA control, web domain"),
    ("fr_fw", "HuggingFaceFW/fineweb-2", "fra_Latn", "train",
     "ODC-By 1.0 (+ Common Crawl terms)", "French control, web domain"),
    ("en_fw", "HuggingFaceFW/fineweb", "sample-10BT", "train",
     "ODC-By 1.0 (+ Common Crawl terms)", "English control, web domain"),
]
TARGET_SENTENCES = 400
MIN_WORDS, MAX_WORDS = 5, 40

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
LATIN_RE = re.compile(r"[A-Za-zÀ-ÿ]")
WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
SENT_SPLIT_RE = re.compile(r"(?<=[.!?؟۔])\s+|\n+")


def ws_words(text: str) -> int:
    return sum(1 for t in text.split() if any(c.isalnum() for c in t))


def regex_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def script_ratios(text: str) -> tuple[float, float]:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0, 0.0
    ar = sum(1 for c in letters if ARABIC_RE.match(c)) / len(letters)
    la = sum(1 for c in letters if LATIN_RE.match(c)) / len(letters)
    return ar, la


def clean_sentence(s: str) -> str:
    s = unicodedata.normalize("NFC", s)
    s = re.sub(r"https?://\S+|www\.\S+|\S+@\S+", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" \t\r\n|•·-–—")
    return s


def acceptable(s: str, kind: str) -> bool:
    w = ws_words(s)
    if not (MIN_WORDS <= w <= MAX_WORDS):
        return False
    if sum(c.isdigit() for c in s) > 0.25 * max(len(s), 1):
        return False
    ar, la = script_ratios(s)
    if kind == "arabic":
        return ar >= 0.80
    if kind == "latin":
        return la >= 0.80
    return True


def fetch_rows(dataset: str, config: str, split: str, offset: int,
               length: int = 100) -> list[dict]:
    r = requests.get(DS_SERVER, params={"dataset": dataset, "config": config,
                                        "split": split, "offset": offset,
                                        "length": length}, timeout=120)
    r.raise_for_status()
    return [row["row"] for row in r.json()["rows"]]


def dataset_num_rows(dataset, config):
    r = requests.get("https://datasets-server.huggingface.co/size",
                     params={"dataset": dataset, "config": config},
                     timeout=90)
    r.raise_for_status()
    return r.json()["size"]["config"]["num_rows"]


def build_web_slice(name, dataset, config, split, kind, rng,
                    max_batches=16, min_batches=6, per_doc_cap=4):
    """Seeded-offset batches -> sentence pool -> seeded sample of TARGET.
    Offsets spread over the whole corpus (size from datasets-server);
    per-doc cap + minimum batches keep the pool from being a few long
    documents (sentence bootstrap would otherwise understate variance)."""
    pool, seen, batches = [], set(), 0
    n_rows = dataset_num_rows(dataset, config)
    offsets = [rng.randrange(0, max(n_rows - 100, 1))
               for _ in range(max_batches)]
    for off in offsets:
        if batches >= min_batches and len(pool) >= TARGET_SENTENCES * 3:
            break
        try:
            rows = fetch_rows(dataset, config, split, off)
        except Exception as e:  # offset past end / transient
            print(f"  [{name}] offset {off} failed: {e}", file=sys.stderr)
            continue
        if not rows:
            continue
        batches += 1
        for row in rows:
            text = row.get("text") or ""
            taken = 0
            for raw in SENT_SPLIT_RE.split(text):
                if taken >= per_doc_cap:
                    break
                s = clean_sentence(raw)
                if s and s not in seen and acceptable(s, kind):
                    seen.add(s)
                    pool.append({"text": s, "source_offset": off})
                    taken += 1
    if len(pool) < 50:
        raise RuntimeError(f"slice {name}: pool too small ({len(pool)})")
    rng.shuffle(pool)
    chosen = pool[:TARGET_SENTENCES]
    print(f"  [{name}] pool={len(pool)} batches={batches} chosen={len(chosen)}")
    return chosen, pool  # pool reused for code-switch mining


def mine_codeswitch(pool_docs_sentences, rng):
    """Real Arabic+Latin mixed sentences from the Darija-filtered pool.
    NOTE: pool here is already Arabic-filtered sentences, so mining uses a
    dedicated pass in main() over raw docs; this helper filters candidates."""
    out = []
    for item in pool_docs_sentences:
        s = item["text"]
        ar_words = [t for t in s.split() if ARABIC_RE.search(t)]
        la_words = [t for t in s.split() if LATIN_RE.search(t)
                    and not ARABIC_RE.search(t)]
        if len(ar_words) >= 4 and len(la_words) >= 2 and ws_words(s) <= MAX_WORDS:
            out.append(item)
    rng.shuffle(out)
    return out[:TARGET_SENTENCES]


# ------------------------------------------------- authored samples
# AI-authored by Muse (19 Dec 2026), slot-filled from hand-written frames.
# NOT native-speaker validated; spelling follows common Moroccan Arabizi
# conventions (3=ع, 7=ح, 9=ق, 5/ kh=خ, gh=غ, ch=ش). Exploratory slice:
# fertility here measures orthography of plausible Arabizi, not a corpus.
ARABIZI_FRAMES = [
    "salam a {name}, kif dayr labas? bghit nsawlek 3la {thing} dyal gheda",
    "wallah ma 3reftch ach ghadi ndir, lwa9t daye9 bezzaf w khassni nkammel {thing}",
    "ghadi nemchi l {place} daba, w ghadi nrje3 m3a l3chiya inchaallah",
    "ch7al taman dyal {thing} 3ndek? ila kan ghali ghadi nchouf blasa khra",
    "ma bghitch nkhrej lyoum, rani 3eyyan bezzaf w bghit ghir nerta7 f dar",
    "khouya {name} gal liya belli {thing} ghadi ykoun wajed nhar {day}",
    "3afak ila chef ti {name} goul lih ytasel biya, 3ndi m3ah chi haja mohima",
    "lmakla dyal lyoum kant zwina bezzaf, khassatan {food} li taybatha lwalida",
    "ma fhemtch had lmas2ala, momkin tcher7ha liya b tari9a sahla a {name}?",
    "ghadi nsafr l {place} simana jaya m3a l3a2ila kamla",
    "wach 3ndek lwa9t gheda bach ntl9aw f {place} w nhadro 3la {thing}",
    "rani kan9elleb 3la dar l kra f {place}, walakin taman ghali bezzaf had liyam",
    "lbar7 mchit l sou9 w chrit {food} w chi 7wayej khrin l dar",
    "ila bghiti tnje7 khassek tkhdem bezzaf w ma tstesslemch b zerba",
    "sma7 liya a {name}, ta2khert 3lik hit tri9 kant 3amra bezzaf lyoum",
    "ach ban lik f {thing}? ana kayban liya belli ghadi ykoun mzyan bezzaf",
    "khassna nwejdo kolchi 9bel nhar {day} bach ma ykoun 7ta mochkil",
    "lwalid gal belli ghadi yjiw 3ndna diyaf nhar {day}, khassna nwejdo {food}",
    "ma 3reftch 3lach {name} ma kayjawebch 3la tilifoun, ghadi nemchi nchoufou",
    "had liyam l7al skhoun bezzaf f {place}, ma kan9derch nkhrej b nhar",
    "bghit nt3ellem nteyyeb {food} b7al lwalida, momkin t3awenni?",
    "ghadi nebda lkhedma jdida nhar {day}, w rani fer7an bezzaf",
    "wach chef ti lmatch dyal lbar7? kan zwin bezzaf w salina b ta3adol",
    "3ndi bezzaf dyal lkhedma had simana, ma ghadich n9der nkhrej m3akom",
    "ila saliti {thing} bekri, aji 3ndi l dar ncherbo atay",
    "kifach ghadi nwssel l {place}? wach kayna tri9 9sira?",
    "rani kansme3 belli {name} ghadi ytzawwej 9riban, mabrouk 3lih",
    "ma bghitch ndeyye3 lwa9t, khassni nrekkez 3la 9rayti",
    "l9ahwa dyal {place} zwina, kanmchi liha dima m3a s7abi",
    "goul liya a {name}, achno akher khabar 3la {thing}? rani bghit n3ref",
]
ARABIZI_SLOTS = {
    "name": ["Youssef", "Khadija", "Omar", "Salma", "Hamza", "Fatima",
             "Mehdi", "Zineb", "Karim", "Sara"],
    "thing": ["lprojet", "limti7an", "lijtima3", "ddossier",
              "lkhedma", "lba7th", "tta9rir", "lprogramme"],
    "place": ["Casa", "Rabat", "Agadir", "Marrakech", "Tanger", "Fes",
              "lmdina l9dima", "sou9"],
    "food": ["tajine", "couscous", "harira", "rfissa", "bastilla",
             "tanjia", "msemen", "baghrir"],
    "day": ["tnin", "tlat", "larba3", "lkhmis", "jjem3a", "ssebt", "l7ed"],
}

CODESWITCH_FRAMES_AR = [  # Darija Arabic script + French spans
    "غادي نمشي غدا عند الطبيب باش ندير les analyses ونشوف النتيجة",
    "خاصك تصيفط ليا le rapport قبل ما تسالي la réunion ديال العشية",
    "ما فهمتش هاد le point في الدرس، ممكن تشرحو ليا encore une fois",
    "المدير قال بلي le projet غادي يبدا الأسبوع الجاي إن شاء الله",
    "راني كنقلب على appartement للكراء قريب من الجامعة وبثمن مناسب",
    "إلا ساليتي le travail بكري أجي عندي نشربو قهوة ونهضرو شوية",
    "هاد العام les examens غادي يكونو صعاب بزاف خاصنا نراجعو مزيان",
    "شريت téléphone جديد البارح وباقي كنعلم كيفاش نخدم بيه",
    "غادي نسافر لفرنسا الشهر الجاي باش نحضر la conférence ديال الذكاء الاصطناعي",
    "الوالدة طيبات couscous اليوم والدار عامرة بالضياف",
    "خاصنا نحجزو les billets دابا قبل ما يغلا الثمن بزاف",
    "ما قدرتش نجي البارح حيت كان عندي rendez-vous مهم في الخدمة",
    "هاد la voiture قديمة بزاف وكل مرة كتخسر في الطريق",
    "كنبغي نتعلم la programmation باش نلقى خدمة مزيانة من بعد",
    "الأستاذ شرح لينا la leçon بطريقة ساهلة وفهمت كلشي الحمد لله",
]
CODESWITCH_FRAMES_AZ = [  # Arabizi + French spans
    "ghadi nemchi gheda 3nd tbib bach ndir les analyses w nchouf natija",
    "khassek tsifet liya le rapport 9bel ma tsali la reunion dyal l3chiya",
    "ma fhemtch had le point f ders, momkin tcher7ou liya encore une fois",
    "lmodir gal belli le projet ghadi yebda simana jaya inchaallah",
    "rani kan9elleb 3la appartement l kra 9rib men ljam3a w b taman monasib",
    "ila saliti le travail bekri aji 3ndi ncherbo 9ahwa w nhadro chwiya",
    "had l3am les examens ghadi ykouno s3ab bezzaf khassna nraj3o mzyan",
    "chrit telephone jdid lbar7 w ba9i kant3ellem kifach nkhdem bih",
    "ghadi nsafr l Fransa chhar jay bach ne7der la conference dyal intelligence artificielle",
    "lwalida taybat couscous lyoum w dar 3amra b diyaf",
    "khassna n7ejzo les billets daba 9bel ma yghla taman bezzaf",
    "ma 9dertch nji lbar7 hit kan 3ndi rendez-vous mohim f lkhedma",
    "had la voiture 9dima bezzaf w kol merra katkhesser f tri9",
    "kanbghi nt3ellem la programmation bach nl9a khedma mzyana men be3d",
    "lostad chre7 lina la lecon b tari9a sahla w fhemt kolchi lhamdullah",
]
CS_SUFFIXES = ["", " a {name}", " ila bghiti", " w safi", " inchaallah",
               " gheda f sba7", " m3a l3chiya", " b zerba 3afak"]


def _strip_draft(text: str) -> str:
    return text


def authored_arabizi(rng, n=200):
    out, seen = [], set()
    while len(out) < n:
        f = rng.choice(ARABIZI_FRAMES)
        s = f
        for k, vals in ARABIZI_SLOTS.items():
            s = s.replace("{" + k + "}", rng.choice(vals))
        s = clean_sentence(_strip_draft(s))
        if s not in seen and acceptable(s, "latin"):
            seen.add(s)
            out.append(s)
    return out


def authored_codeswitch(rng, n=200):
    out, seen = [], set()
    frames = [(f, "ar") for f in CODESWITCH_FRAMES_AR] + \
             [(f, "az") for f in CODESWITCH_FRAMES_AZ]
    while len(out) < n:
        f, script = rng.choice(frames)
        suf = rng.choice(CS_SUFFIXES).replace(
            "{name}", rng.choice(ARABIZI_SLOTS["name"]))
        s = clean_sentence(f + suf)
        if s not in seen:
            seen.add(s)
            out.append({"text": s, "subslice": script})
    return out


# --------------------------------------- deterministic transliteration
# Paired script-effect slice: same Darija sentences, rule-based Arabizi.
# Consonantal (short vowels mostly unwritten in Arabic script), so it
# UNDERSTATES real Arabizi length; reported as a lower-bound sensitivity,
# never as "Arabizi" proper.
TRANSLIT = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "7", "خ": "kh", "د": "d", "ذ": "d", "ر": "r", "ز": "z",
    "س": "s", "ش": "ch", "ص": "s", "ض": "d", "ط": "t", "ظ": "d", "ع": "3",
    "غ": "gh", "ف": "f", "ق": "9", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "و": "ou", "ي": "i", "ى": "a", "ة": "a", "ؤ": "ou", "ئ": "i",
    "ء": "", "َ": "a", "ِ": "i", "ُ": "ou", "ْ": "", "ّ": "", "ٰ": "a",
    "پ": "p", "ڤ": "v", "گ": "g", "چ": "tch",
}


def transliterate(text: str) -> str:
    return "".join(TRANSLIT.get(c, c) for c in text)


# ------------------------------------------------------------- tokenizers
class Tok:
    def __init__(self, repo, role, filename, meta):
        self.repo, self.role, self.filename, self.meta = repo, role, filename, meta
        self.key = f"{repo}::{filename}"
        self.error = None
        self.sha256 = None
        self.vocab_size = None
        self.unk_id = None
        self._fast = None
        self._sp = None

    def load(self):
        sha = self.meta.get("sha")
        url = f"https://huggingface.co/{self.repo}/resolve/{sha}/{self.filename}"
        r = requests.get(url, timeout=180)
        if r.status_code != 200:
            self.error = f"HTTP {r.status_code} downloading {self.filename}"
            return False
        data = r.content
        self.sha256 = hashlib.sha256(data).hexdigest()
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache = CACHE_DIR / (re.sub(r"[^A-Za-z0-9]+", "_", self.key) + ".bin")
        cache.write_bytes(data)
        try:
            if self.filename.endswith(".model"):  # SentencePiece (ALLaM)
                import sentencepiece as spm
                self._sp = spm.SentencePieceProcessor(model_file=str(cache))
                self.vocab_size = self._sp.vocab_size()
                self.unk_id = self._sp.unk_id()
            else:
                self._fast = Tokenizer.from_file(str(cache))
                self.vocab_size = self._fast.get_vocab_size()
                model = json.loads(data).get("model", {})
                unk = model.get("unk_token")
                if unk:
                    self.unk_id = self._fast.token_to_id(unk)
        except Exception as e:
            self.error = f"load failed: {type(e).__name__}: {e}"
            return False
        return True

    def encode(self, text: str):
        """Return (n_tokens, n_single_byte, n_unk). No special tokens."""
        if self._sp is not None:
            pieces = self._sp.encode_as_pieces(text)
            single = sum(1 for p in pieces
                         if len(p.replace("\u2581", "").encode()) == 1)
            unk = sum(1 for p in pieces if p == "\u2047")
            return len(pieces), single, unk
        enc = self._fast.encode(text, add_special_tokens=False)
        single = 0
        for (a, b) in enc.offsets:
            if b > a and len(text[a:b].encode()) == 1:
                single += 1
        unk = sum(1 for i in enc.ids if i == self.unk_id) \
            if self.unk_id is not None else 0
        return len(enc.ids), single, unk


def verify_models(api: HfApi):
    metas = {}
    for repo, role, fn in MODELS:
        if repo in metas:
            continue
        try:
            info = api.model_info(repo)
            metas[repo] = {
                "exists": True, "gated": info.gated, "private": info.private,
                "sha": info.sha,
                "license_tags": [t for t in (info.tags or [])
                                 if t.startswith("license:")],
                "last_modified": str(info.last_modified),
            }
        except Exception as e:
            metas[repo] = {"exists": False, "error": f"{type(e).__name__}: {e}"}
        print(f"  {repo}: {metas[repo]}")
    return metas


# ---------------------------------------------------------------- metrics
def slice_arrays(sentences):
    return {
        "ws_words": np.array([ws_words(s) for s in sentences], dtype=float),
        "regex_words": np.array([regex_words(s) for s in sentences], dtype=float),
        "chars": np.array([len(s) for s in sentences], dtype=float),
        "bytes": np.array([len(s.encode()) for s in sentences], dtype=float),
    }


def bootstrap_ratio(num, den, rng_np, reps=BOOTSTRAP_REPS):
    n = len(num)
    idx = rng_np.integers(0, n, size=(reps, n))
    ratios = num[idx].sum(axis=1) / den[idx].sum(axis=1)
    return float(np.percentile(ratios, 2.5)), float(np.percentile(ratios, 97.5))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse-samples", action="store_true",
                    help="reuse docs/fertility-results/samples.jsonl if present")
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    rng_np = np.random.default_rng(SEED)
    api = HfApi()

    print("== verifying checkpoints ==")
    metas = verify_models(api)

    print("== loading tokenizers (files only) ==")
    toks = []
    for repo, role, fn in MODELS:
        t = Tok(repo, role, fn, metas.get(repo, {}))
        ok = t.load() if metas.get(repo, {}).get("exists") else False
        if not ok and t.error is None:
            t.error = "repo not resolvable"
        print(f"  {t.key}: vocab={t.vocab_size} sha256="
              f"{(t.sha256 or '')[:12]} error={t.error}")
        toks.append(t)
    # dedupe identical tokenizer files: compute once, report for all
    by_hash = {}
    for t in toks:
        if t.sha256 and t.sha256 not in by_hash:
            by_hash[t.sha256] = t

    samples_path = OUT_DIR / "samples.jsonl"
    slices: dict[str, list[dict]] = {}
    provenance = {}
    if args.reuse_samples and samples_path.exists():
        for line in samples_path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            slices.setdefault(row["slice"], []).append(row)
        provenance = json.loads((OUT_DIR / "provenance.json")
                                .read_text(encoding="utf-8"))
        print(f"== reused {sum(len(v) for v in slices.values())} samples ==")
    else:
        print("== building slices ==")
        for name, ds, cfg, split, licence, note in WEB_SLICES:
            kind = "latin" if name in ("fr_fw", "en_fw") else "arabic"
            chosen, _pool = build_web_slice(name, ds, cfg, split, kind, rng)
            slices[name] = [{"slice": name, "text": c["text"],
                             "source_offset": c["source_offset"]}
                            for c in chosen]
            info = api.dataset_info(ds)
            provenance[name] = {"dataset": ds, "config": cfg, "split": split,
                                "dataset_sha": info.sha, "gated": info.gated,
                                "licence": licence, "note": note,
                                "n": len(chosen)}
        # web-mined code-switch: dedicated pass over Darija-filtered docs
        cand, seen = [], set()
        for _ in range(12):
            off = rng.randrange(0, 40000)
            try:
                rows = fetch_rows("projenix/Fineweb-Darija", "default",
                                  "train", off)
            except Exception as e:
                print(f"  [codeswitch_web] offset {off} failed: {e}",
                      file=sys.stderr)
                continue
            for row in rows:
                for raw in SENT_SPLIT_RE.split(row.get("text") or ""):
                    s = clean_sentence(raw)
                    if s and s not in seen:
                        seen.add(s)
                        cand.append({"text": s, "source_offset": off})
        mined = mine_codeswitch(cand, rng)
        slices["codeswitch_web"] = [{"slice": "codeswitch_web", **m}
                                    for m in mined]
        provenance["codeswitch_web"] = {
            "dataset": "projenix/Fineweb-Darija", "config": "default",
            "licence": "ODC-By 1.0 (+ Common Crawl terms)",
            "note": "sentences with >=4 Arabic-script words and >=2 Latin "
                    "words mined from Darija-filtered web docs; Latin spans "
                    "may include names/loanwords, not only FR code-switch",
            "n_candidates_scanned": len(cand), "n": len(mined)}
        print(f"  [codeswitch_web] scanned={len(cand)} chosen={len(mined)}")
        # authored + transliterated
        az = authored_arabizi(rng)
        slices["arabizi_authored"] = [{"slice": "arabizi_authored", "text": s}
                                      for s in az]
        provenance["arabizi_authored"] = {
            "licence": "authored for this audit (CC0 intent)",
            "note": "AI-authored frames, slot-filled; NOT native-validated; "
                    "exploratory only", "n": len(az)}
        cs = authored_codeswitch(rng)
        slices["codeswitch_authored"] = [
            {"slice": "codeswitch_authored", "text": c["text"],
             "subslice": c["subslice"]} for c in cs]
        provenance["codeswitch_authored"] = {
            "licence": "authored for this audit (CC0 intent)",
            "note": "AI-authored, half Arabic-script+FR, half Arabizi+FR; "
                    "NOT native-validated; exploratory only", "n": len(cs)}
        base = [r["text"] for r in slices["darija_fw_filtered"]]
        slices["arabizi_translit_paired"] = [
            {"slice": "arabizi_translit_paired", "text": transliterate(s)}
            for s in base]
        provenance["arabizi_translit_paired"] = {
            "licence": "derived from darija_fw_filtered (ODC-By 1.0)",
            "note": "deterministic consonantal transliteration of the exact "
                    "darija_fw_filtered sentences; understates real Arabizi "
                    "length (short vowels unwritten); paired lower bound",
            "n": len(base)}
        with samples_path.open("w", encoding="utf-8") as f:
            for name, rows in slices.items():
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        (OUT_DIR / "provenance.json").write_text(
            json.dumps(provenance, ensure_ascii=False, indent=2),
            encoding="utf-8")

    print("== measuring ==")
    results = []
    per_tok_counts = {}  # (hash, slice) -> token counts array
    for name, rows in slices.items():
        texts = [r["text"] for r in rows]
        arr = slice_arrays(texts)
        for t in by_hash.values():
            counts = np.zeros(len(texts)); single = np.zeros(len(texts))
            unk = np.zeros(len(texts))
            for i, s in enumerate(texts):
                counts[i], single[i], unk[i] = t.encode(s)
            per_tok_counts[(t.sha256, name)] = counts
            fert = counts.sum() / arr["ws_words"].sum()
            lo, hi = bootstrap_ratio(counts, arr["ws_words"], rng_np)
            results.append({
                "tokenizer_sha256": t.sha256, "slice": name,
                "n_sentences": len(texts),
                "ws_words": int(arr["ws_words"].sum()),
                "regex_words": int(arr["regex_words"].sum()),
                "chars": int(arr["chars"].sum()),
                "bytes": int(arr["bytes"].sum()),
                "tokens": int(counts.sum()),
                "tokens_per_ws_word": fert,
                "tokens_per_ws_word_ci95": [lo, hi],
                "tokens_per_regex_word":
                    float(counts.sum() / arr["regex_words"].sum()),
                "tokens_per_char": float(counts.sum() / arr["chars"].sum()),
                "bytes_per_token": float(arr["bytes"].sum() / counts.sum()),
                "pct_single_byte_tokens":
                    float(100 * single.sum() / counts.sum()),
                "pct_unk_tokens": float(100 * unk.sum() / counts.sum()),
            })
        print(f"  [{name}] n={len(texts)} ws_words={int(arr['ws_words'].sum())}")

    # paired ratios vs control
    control = next(t for t in toks if t.repo == CONTROL_ID and t.sha256)
    paired = []
    for name, rows in slices.items():
        base_counts = per_tok_counts[(control.sha256, name)]
        for t in by_hash.values():
            counts = per_tok_counts[(t.sha256, name)]
            n = len(counts)
            idx = rng_np.integers(0, n, size=(BOOTSTRAP_REPS, n))
            ratios = counts[idx].sum(axis=1) / base_counts[idx].sum(axis=1)
            paired.append({
                "tokenizer_sha256": t.sha256, "slice": name,
                "token_ratio_vs_qwen25_7b":
                    float(counts.sum() / base_counts.sum()),
                "ci95": [float(np.percentile(ratios, 2.5)),
                         float(np.percentile(ratios, 97.5))]})

    model_rows = [{
        "repo": t.repo, "role": t.role, "tokenizer_file": t.filename,
        "revision_sha": t.meta.get("sha"), "gated": t.meta.get("gated"),
        "license_tags": t.meta.get("license_tags"),
        "tokenizer_sha256": t.sha256, "vocab_size": t.vocab_size,
        "error": t.error,
    } for t in toks]

    out = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "seed": SEED, "bootstrap_reps": BOOTSTRAP_REPS,
        "models": model_rows, "provenance": provenance,
        "results": results, "paired_vs_control": paired,
    }
    (OUT_DIR / "results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # flat CSV expanded to every model (identical hashes share numbers)
    res_by = {(r["tokenizer_sha256"], r["slice"]): r for r in results}
    pair_by = {(p["tokenizer_sha256"], p["slice"]): p for p in paired}
    with (OUT_DIR / "results.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["repo", "role", "vocab_size", "slice", "n_sentences",
                    "ws_words", "tokens", "tokens_per_ws_word",
                    "ci95_lo", "ci95_hi", "tokens_per_regex_word",
                    "tokens_per_char", "bytes_per_token",
                    "pct_single_byte_tokens", "pct_unk_tokens",
                    "token_ratio_vs_qwen25_7b", "ratio_ci95_lo",
                    "ratio_ci95_hi", "error"])
        for t in toks:
            for name in slices:
                r = res_by.get((t.sha256, name))
                p = pair_by.get((t.sha256, name))
                if r is None:
                    w.writerow([t.repo, t.role, t.vocab_size, name,
                                "", "", "", "", "", "", "", "", "", "", "",
                                "", "", "", t.error])
                else:
                    w.writerow([t.repo, t.role, t.vocab_size, name,
                                r["n_sentences"], r["ws_words"], r["tokens"],
                                f"{r['tokens_per_ws_word']:.4f}",
                                f"{r['tokens_per_ws_word_ci95'][0]:.4f}",
                                f"{r['tokens_per_ws_word_ci95'][1]:.4f}",
                                f"{r['tokens_per_regex_word']:.4f}",
                                f"{r['tokens_per_char']:.4f}",
                                f"{r['bytes_per_token']:.3f}",
                                f"{r['pct_single_byte_tokens']:.2f}",
                                f"{r['pct_unk_tokens']:.3f}",
                                f"{p['token_ratio_vs_qwen25_7b']:.4f}",
                                f"{p['ci95'][0]:.4f}", f"{p['ci95'][1]:.4f}",
                                ""])
    print(f"done -> {OUT_DIR}/results.json, results.csv, samples.jsonl")


if __name__ == "__main__":
    main()
