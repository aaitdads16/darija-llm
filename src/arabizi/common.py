"""Shared sentence-level Arabizi / code-switch heuristics (v0).

Transparent lexicon/pattern heuristics, NOT a trained lang-ID model and NOT
ground truth. Built on src/data_audit/lexicon.py (Darija-vs-MSA Arabic-script
markers + FR/EN stopwords + Arabizi seed markers, sources cited there).

Arabizi marker variants below are spelling variants of the same seed forms
already in lexicon.ARABIZI_MARKERS (wach/chnu/kifach/daba/bzaf/ghadi/kayn/
dyal/machi/bghit/khassni/sahbi/khoya/zwin/khayb/safi/wakha/yallah/chwiya/
lbarah/ghda/simana/flous/khedma/zen9a/houma/tomobil/kuzina/atay/sou9/9ahwa/
drari/kidayr/labas/bikhir ...), expanded with the orthographic alternations
Moroccan Arabizi actually uses (ch/sh, ou/u/o, doubled letters, 7/9/3/5
digit-letters vs h/q/g/kh). No example sentences are invented anywhere in
this package: every extracted/pilot sentence is copied from a lawful native
source document, or is a deterministic transliteration of one.

Non-Moroccan Arabizi negative markers (Egyptian/Levantine/Gulf function
words) flag Latin-Arabic text that is Arabizi but probably not Darija --
the arb_Latn pool is pan-Arab, so this distinction is the whole game.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_audit"))
import lexicon as lex  # noqa: E402

# Moroccan Arabizi function-word / everyday markers (spelling variants).
ARABIZI_MA = set("""
wach wesh wash chnu chnou chno achnu achnou chkun chkoun chkoune fin fine
fou9ach fo9ach wa9tach 3lach alach 3lesh kifach kifesh kifash chhal ch7al
bchhal bch7al mnin mnine daba bzaf bezzaf bezaf bzzaf mzyan mezian meziane
mzyana ghadi gadi radi ghadiya ghadyin kayn kayna kaynin kayena dyal dial
dyali diali dyalek dyalk dyalo dyalha dyalna dyalkom dyalhom machi mashi
bghit brit bgha bghat bghina bghaw bghiti khassni khasni khassna khass
khassk khassek hna 7na ntoma ntouma ntuma homa houma hada hadi hado hadou
hadchi dak dik douk dakchi sahbi sa7bi sahbti khoya khouya khouia okhti
khti zwin zwina khayb khayeb khayba 3yan 3ayana safi wakha wakha yallah
yalah dghya deghya chwiya chouia chouiya lbarah lbareh lbar7 ghda ghedda
ghedda simana flous floss khedma khdma khadma zen9a zan9a zenka houma
7ouma tomobil toumobil kuzina kouzina atay attay khobz sou9 souk 9ahwa
qahwa qahwa dar weld bent drari ana nta nti ntiya huwa hiya hia kidayr
kidayer kidayer labas bikhir hamdullah lhamdoulilah hamdoulilah inchallah
inchaallah inchalah mabrouk bslama beslama marhaba ahla sahla bsa7a
bsaha 3ndi andi 3andek andek 3ando ando 3andha 3andna mazal mazala ba9i
baqi ba9a kount kont kounti kanet kant ghadi nkoun bghina 3awtani
awtani tani zid zidi sir siri aji ajiw chouf choufi sma3 sma3i gol goul
golt goult 3raf 3raft araft khdit khda 3tit atit mchit mcha mchat jit
ja jat dert dart chft cheft klit na3st fe9t 9rit 9ra hder hdert
kayhder kanhder hadra hedra sala salat b9a b9at bqa walo walou koulchi
koulchi kolchi 7aja haja 7wayj hwayj blasa blassa cherjem cherjam skhoun
skhon bared jow3an atchan ferhan zerban mechghoul mrid s7i7 sahi7 ghalat
sah bsa7 bessah z3ma zaama m9alla9 m9ala9 bchwiya bchouia dima dayman
haka hakka hakak b7al bhal b7alo b7alha rani rak rah raha rahom ana
ghir gher hatta hta hta daba daba lyoum lyom gheda ams
""".split())

# Pan-Arab / Egyptian / Levantine / Gulf Arabizi markers: Arabizi, but
# evidence AGAINST Moroccan Darija specifically.
ARABIZI_NON_MA = set("""
ezayak ezayek izayak 3ayez 3ayza 3awez keda kedah awi awy bta3 bta3i
bta3ak shu shou halla2 halla ktir kteer mni7 mnih baddi baddak badda
biddak rah yalla2 leish laish 3ashan 3alashan mish mesh mish 2awi
enta enti e7na ihna howa heya di dol dah deh kaman bardu bardo ya3ni
yaani bas bass tayeb tayyeb khalas khallas tamam tamam 7ader 7adir
ahlan wasahlan mar7aba marhaba2 sabah el kheir masa2
""".split())

_DIGIT_LETTER_RE = re.compile(r"(?<![0-9])[a-z][37952]|[37952][a-z](?![0-9])")
# Word chars incl. digits so Arabizi digit-letter words (sa7bi, zen9a) stay
# one token. Deliberately no nested quantifiers: the arb_Latn_removed pool
# contains base64-like blobs that backtrack catastrophically otherwise.
_TOKEN_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)?", re.UNICODE)
_ARABIC_RE = re.compile(r"^[؀-ۿݐ-ݿ]+$")
_LATIN_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'’0-9]*$")

# PII / junk guards: drop the sentence, never redact-and-keep (v0).
_PII_RES = [
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),                    # email
    re.compile(r"https?://|www\.", re.I),                        # URL
    re.compile(r"(?<!\d)(?:\+?212|0)[5-7](?:[\s.-]?\d{2}){4}(?!\d)"),  # MA phone
    re.compile(r"(?<!\d)\d{8,}(?!\d)"),                         # long digit run
    re.compile(r"@[A-Za-z0-9_]{2,}"),                            # handle
]


def has_pii(text: str) -> bool:
    return any(r.search(text or "") for r in _PII_RES)


def split_sentences(text: str) -> list[str]:
    """Line- then punctuation-split. Web Darija/Arabizi is line-structured
    (comments, forum posts, lyrics); sentence punctuation is unreliable."""
    out = []
    for line in (text or "").splitlines():
        line = line.strip(" \t-–—•·|")
        if not line:
            continue
        for part in re.split(r"(?<=[.!?؟…])\s+|(?<=[.!?؟…])$", line):
            part = part.strip()
            if part:
                out.append(part)
    return out


def tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text or "")


def classify_sentence(sent: str, doc_label: str = "") -> dict:
    """Heuristic sentence profile + bucket. Buckets (see hunt.py docstring):
    arabizi_native / arabizi_code_switch / arabic_matrix_code_switch /
    mixed_script_darija / darija_arabic / fr_en_context / other."""
    toks = tokens(sent)
    arabic = [lex.normalise_token(t) for t in toks if _ARABIC_RE.match(t)]
    latin_raw = [t for t in toks if _LATIN_RE.match(t)]
    latin = [t.lower().strip("'’") for t in latin_raw]

    ma_hits = [t for t in latin if t in ARABIZI_MA]
    non_ma = [t for t in latin if t in ARABIZI_NON_MA]
    digit_letter = [t for t in latin if _DIGIT_LETTER_RE.search(t)]
    fr = [t for t in latin if t in lex.FR_STOP]
    en = [t for t in latin if t in lex.EN_STOP]
    # A token counted as Arabizi is not also FR/EN evidence.
    fr = [t for t in fr if t not in ARABIZI_MA]
    en = [t for t in en if t not in ARABIZI_MA]

    d_strong = {t for t in arabic if t in lex.DARIJA_SET
                and t not in lex.WEAK_SET}
    d_all = {t for t in arabic if t in lex.DARIJA_SET}
    m_strong = {t for t in arabic if t in lex.MSA_SET
                and t not in lex.WEAK_MSA_SET}

    n_ar, n_lat = len(arabic), len(latin)
    alpha = n_ar + n_lat
    arabizi_strong = (len(set(ma_hits)) >= 2
                      or (len(set(ma_hits)) >= 1 and len(digit_letter) >= 2))
    arabizi_weak = len(set(ma_hits)) >= 1 or len(digit_letter) >= 2
    fr_en = len(fr) + len(en)

    bucket = "other"
    if alpha >= 4 and n_lat >= 4 and n_lat / alpha >= 0.6 and arabizi_strong \
            and len(non_ma) <= len(set(ma_hits)):
        bucket = ("arabizi_code_switch" if fr_en >= 2 else "arabizi_native")
    elif n_ar >= 4 and n_lat >= 2 and (len(d_strong) >= 1
                                       or doc_label == "darija") \
            and (fr_en >= 2 or (fr_en >= 1 and n_lat >= 3)):
        bucket = "arabic_matrix_code_switch"
    elif n_ar >= 3 and n_lat >= 3 and (len(d_strong) >= 1 or arabizi_weak):
        bucket = "mixed_script_darija"
    elif n_ar >= 5 and len(d_strong) >= 2 and len(m_strong) == 0:
        bucket = "darija_arabic"
    elif doc_label == "darija" and n_lat >= 4 and fr_en >= 3 \
            and not arabizi_strong:
        bucket = "fr_en_context"

    return {
        "bucket": bucket, "n_tokens": len(toks), "n_arabic": n_ar,
        "n_latin": n_lat, "latin_share": round(n_lat / alpha, 3) if alpha else 0.0,
        "arabizi_ma_distinct": len(set(ma_hits)), "arabizi_ma_hits": len(ma_hits),
        "arabizi_non_ma_hits": len(non_ma),
        "digit_letter_tokens": len(digit_letter),
        "fr_hits": len(fr), "en_hits": len(en),
        "darija_arabic_distinct_strong": len(d_strong),
        "darija_arabic_distinct": len(d_all),
        "msa_arabic_distinct_strong": len(m_strong),
        "arabizi_strong": arabizi_strong, "arabizi_weak": arabizi_weak,
    }


def norm_hash(text: str) -> str:
    norm = re.sub(r"\s+", " ", (text or "").strip().lower())
    norm = re.sub(r"[^\w؀-ۿ ]", "", norm)
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]
