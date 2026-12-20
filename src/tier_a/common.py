"""Shared helpers for Tier A seed build (Phase 2, Track 2).

Fast lexicon scorer: whole-text normalisation instead of per-token, verified
equivalent to src/data_audit/lexicon.score_text on the audit sample
(see train_classifier.py --self-test / build log). Marker sets and
classification thresholds are imported from the audit lexicon unchanged --
Tier A scales the audit filter, it does not silently change it.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "data_audit"))
import lexicon as L  # noqa: E402

SEED = 20261219
FINEWEB2_SHA = "af9c13333eb981300149d5ca60a8e9d659b276b9"
ARY_URL = ("https://huggingface.co/datasets/HuggingFaceFW/fineweb-2/resolve/"
           f"{FINEWEB2_SHA}/data/ary_Arab/train/000_00000.parquet")
RAW = ROOT / "data" / "raw" / "tier-a"
OUT = ROOT / "data" / "tier-a"
AUDIT_RAW = ROOT / "data" / "raw" / "audit-v0"

# Token-count convention (docs/landscape.md fertility): words are counted,
# tokens are an estimated range only. The fertility track owns measurement.
TOK_PER_WORD = (1.274, 2.307)


_TOKEN_TRANSLATE = dict(L._FOLD)
for _cp in range(0x064B, 0x0660):  # harakat range covered by lexicon regex
    _TOKEN_TRANSLATE[_cp] = None
_TOKEN_TRANSLATE[0x0670] = None   # superscript alef
_TOKEN_TRANSLATE[0x0640] = None   # tatweel


def fast_score(text: str) -> dict:
    """Equivalent of lexicon.score_text, faster. Returns same key fields
    (latin_tokens included for code-switch stats).

    Tokenise the ORIGINAL text first (stripping diacritics before
    tokenising changes token boundaries -- verified empirically), then
    fold each Arabic token with one translate call instead of per-token
    NFC + regex sub."""
    text = text or ""
    toks = L._TOKEN_RE.findall(text)
    arabic = [t.translate(_TOKEN_TRANSLATE) for t in toks
              if L._ARABIC_RE.match(t)]
    latin = [t.lower() for t in toks if L._LATIN_RE.match(t)]
    n_ar = len(arabic)
    counts = Counter(arabic)

    def capped(marker_set, weak_set):
        hits, distinct, distinct_strong = 0.0, 0, 0
        for w, c in counts.items():
            if w in marker_set:
                hits += min(c, L.CAP) * (0.25 if w in weak_set else 1.0)
                distinct += 1
                if w not in weak_set:
                    distinct_strong += 1
        return hits, distinct, distinct_strong

    d_hits, d_dist, d_strong = capped(L.DARIJA_SET, L.WEAK_SET)
    m_hits, m_dist, m_strong = capped(L.MSA_SET, L.WEAK_MSA_SET)
    neg = sum(1 for w in arabic if L._NEG_RE.match(w) and w not in L._NEG_EXCLUDE)
    ka = sum(1 for w in arabic
             if L._KA_RE.match(w) and w not in L._KA_EXCLUDE
             and w not in L.DARIJA_SET)
    pattern_hits = min(neg, L.PATTERN_CAP) + min(ka, L.PATTERN_CAP)
    d_total = d_hits + pattern_hits
    return {
        "n_tokens": len(toks),
        "n_arabic_tokens": n_ar,
        "n_latin_tokens": len(latin),
        "n_words_ws": len(text.split()),
        "darija_hits": round(d_total, 2),
        "pattern_hits": pattern_hits,
        "msa_hits": round(m_hits, 2),
        "darija_distinct": d_dist,
        "darija_distinct_strong": d_strong,
        "msa_distinct": m_dist,
        "msa_distinct_strong": m_strong,
        "darija_per100": round(100 * d_total / n_ar, 3) if n_ar else 0.0,
        "msa_per100": round(100 * m_hits / n_ar, 3) if n_ar else 0.0,
        "latin_tokens": latin,
    }


def clf_preprocess(text: str) -> str:
    """Same folding as the lexicon, for classifier features."""
    norm = unicodedata.normalize("NFC", text or "")
    return L._DIACRITICS.sub("", norm).translate(L._FOLD)


def domain_of(url: str) -> str:
    try:
        host = urlparse(url or "").netloc.lower()
    except Exception:
        return ""
    return host[4:] if host.startswith("www.") else host


# PII scrub v0: emails + phone-like numbers (Moroccan/international formats).
# Deliberately strict to avoid eating recipe quantities / years.
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE_RE = re.compile(
    r"(?:\+212|00212|\+33|0033)[\s.\-]?[5-7](?:[\s.\-]?\d{2}){4}"
    r"|\b0[5-7](?:[\s.\-]?\d{2}){4}\b"
    r"|\b0[5-7]\d{8}\b")


def pii_scrub(text: str) -> tuple[str, int, int]:
    text, n_email = _EMAIL_RE.subn("[EMAIL]", text)
    text, n_phone = _PHONE_RE.subn("[PHONE]", text)
    return text, n_email, n_phone


# Region proxy: city/region NAME MENTIONS in text. This measures what docs
# talk about, NOT where authors are from. Reported as mention-proxy only.
CITY_MENTIONS = {
    "casablanca": ["الدار البيضاء", "كازا", "الدارالبيضاء"],
    "rabat_sale": ["الرباط", "سلا"],
    "marrakech": ["مراكش"],
    "agadir_souss": ["أكادير", "اكادير", "سوس", "تزنيت", "تارودانت"],
    "tangier_tetouan_shamali": ["طنجة", "تطوان", "العرائش", "شفشاون"],
    "fes_meknes": ["فاس", "مكناس"],
    "oujda_oriental": ["وجدة", "بركان", "الناظور"],
    "sahara_hassaniya_zone": ["العيون", "الداخلة", "كلميم", "السمارة"],
    "other_named": ["المحمدية", "الجديدة", "آسفي", "اسفي", "بني ملال",
                    "خريبكة", "القنيطرة", "الحسيمة", "ورزازات", "الرشيدية"],
}
