"""Darija-vs-MSA lexicon filter v0 (Arabic script) + script/code-switch heuristics.

Purpose: quantify MSA leakage in web corpora labelled Moroccan Arabic (ary),
e.g. FineWeb-2 ``ary_Arab``. This is a transparent heuristic, NOT a trained
dialect classifier and NOT ground truth. Every marker below is a seed form
chosen because it is characteristic of Moroccan Darija (or of formal MSA)
and is not a common word of the other variety in the same spelling.

Linguistic basis (seed selection, checked 19 Dec 2026):
- Caubet, D. (1993). *L'arabe marocain*. Peeters. (grammar: ka-/ki- aspect
  prefix, ma-...-sh negation, ghadi future, dyal genitive, interrogatives)
- Harrell, R. S. (1962). *A Dictionary of Moroccan Arabic*. Georgetown UP.
- Heath, J. (2002). *Jewish and Muslim Dialects of Moroccan Arabic*.
  RoutledgeCurzon.
- Meftouh et al. (2015). PADIC. PACLIC 29. (Maghrebi dialect examples)
- Outchakoucht & Es-Samaali (2021). DODa. arXiv:2103.09687. (lexicon forms;
  licence conflict noted in docs/data-audit-v0.md -- forms cited, data not used)
- Grammar summaries cross-checked 19 Dec 2026: darija.io/grammar,
  darji.ma/darija-grammar-15-rules (pronouns, wach/chnu/fin/kifach, ma...ch,
  ghadi future, dyal possession, ka- present).

Design rules:
- Function words / morphology first; topical vocabulary excluded (it biases
  toward news/register, not dialect).
- Words shared by everyday Darija and MSA in the same spelling are excluded
  from BOTH lists (e.g. على، غير، حتى، كيف، أنا، قال، اليوم، كبير).
- Each distinct marker contributes at most CAP occurrences per document, so
  repetition of one word cannot carry a document.
- Marker-frequency audit (19 Dec 2026, first run) removed folding
  collisions and shared forms that dominated Darija marker counts:
  ولا (MSA "or"; ولّا folds to the same), بدا/بدات (MSA بدأ folded),
  دار (house/did), قلت/عرفت/سمعت/كتبت (shared MSA 1st-person past),
  خدمة/عشية (MSA nouns), مني (MSA "from me"). Lesson: any marker whose
  folded form is a common MSA word is excluded, however Darija it looks
  with diacritics.
- Pattern markers (ma-...-sh negation, ka-/ki- aspect) are counted
  separately and capped harder; they are reported in the scores so their
  influence can be ablated.
- Normalisation (matching only, text is never rewritten): strip tatweel and
  harakat, fold إ/أ/آ->ا, ى->ي, ة->ه, ؤ->و, ئ->ي. Folding ة->ه reflects
  common Darija web spelling; it is applied to lexicon and text alike.

Classification (see classify()): density = capped marker hits per 100 Arabic
tokens. Thresholds are defaults; audit_sample.py reports a sensitivity grid
so no headline number depends on one magic threshold.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

CAP = 3          # max counted occurrences per distinct marker
PATTERN_CAP = 3  # max counted occurrences per pattern type

# ---------------------------------------------------------------- Darija ---
# Interrogatives / question particles
DARIJA_INTERROG = [
    "واش", "شنو", "اشنو", "اش", "شكون", "اشكون", "فين", "فوقاش", "علاش",
    "لياش", "كيفاش", "شحال", "بشحال", "منين", "فاش", "اشمن", "ايمتا",
]
# Demonstratives, pronouns, presentatives
DARIJA_PRON = [
    "هاد", "هادا", "هادي", "هادو", "هادشي", "داك", "ديك", "دوك", "داكشي",
    "نتوما", "نتما", "حنا", "هوما", "نتا", "نتي", "راني", "راك", "راه",
    "راها", "راهم", "هاكا", "هكاك", "هاكداك", "بحال", "بحالو", "بحالها",
]
# Possession (dyal), existential (kayn), fused preposition+pronoun forms
DARIJA_POSS = [
    "ديال", "ديالي", "ديالك", "ديالو", "ديالها", "ديالنا", "ديالكم",
    "ديالهم", "كاين", "كاينة", "كاينين", "مكاينش", "ماكاينش",
    "ليا", "ليك", "ليه", "ليها", "لينا", "ليكم", "ليهم",
    "معايا", "معاك", "معاه", "معاها", "معانا", "عندك", "عندو", "عندها",
    "عندنا", "عندكم", "عندهم", "خصني", "خاصني", "خاصك", "خاصو", "خاصها",
    "بغيت", "بغا", "بغات", "بغينا", "بغاو", "كيبغي", "كنبغي", "تبغي",
]
# Negation / future / aspect auxiliaries (standalone forms)
DARIJA_AUX = [
    "ماشي", "غادي", "غادية", "غاديين", "باش", "حيت", "حيثاش",
    "ملي", "واخا", "صافي", "يالاه", "يالله", "دابا", "داب", "غدا",
    "البارح", "ديما", "دغيا", "بشوية", "شوية", "بزاف", "مزيان", "زوين",
    "خايب", "عيان", "مقلق", "زعما", "بصح", "بالصح", "كلشي", "والو",
    "شي",  # indefinite شي (شي واحد / شي حاجة) -- weak alone, capped
]
# Common Darija verb forms (1st/2nd person past + ka- present stems)
DARIJA_VERBS = [
    "مشيت", "جيت", "درت", "شفت", "كليت",
    "نعست", "فقت", "قريت", "خديت", "عطيت",
    "كنمشي", "كندير", "كنقول", "كنشوف", "كنعرف", "كنخدم", "كنقرا",
    "كيمشي", "كيدير", "كيقول", "كيشوف", "كيعرف", "كيخدم",
    "تمشي", "ندير", "نقول", "نشوف", "نمشي", "نعرف",
    "جا", "جات", "مشا", "مشات", "شاف", "شافت",
    "هضر", "هضرت", "كيهضر", "كنهضر", "هضرة",
    "سالا", "سالات", "بقا", "بقات",
]
# Everyday nouns/adjectives whose spelling is Darija-specific
DARIJA_LEX = [
    "دراري", "زنقة", "حومة", "فلوس", "سخون", "بارد", "جوعان",
    "عطشان", "فرحان", "زربان", "مشغول", "مريض", "صحيح", "غلط", "صح",
    "حاجة", "حوايج", "بلاصة", "طوموبيل", "كوزينة", "شرجم",
    "اتاي", "ضو", "سيمانة",
]
# A few items also exist in MSA in the same spelling; those are in WEAK,
# down-weighted to 0.25 and never sufficient alone (distinct-strong rule).

WEAK = {"شي", "صح", "مشغول", "مريض", "صحيح", "بارد", "غدا", "اش", "جا",
        "تمشي", "ندير", "نقول", "نشوف", "نمشي", "نعرف", "تبغي",
        "حاجة", "ضو"}

DARIJA_MARKERS = sorted(set(
    DARIJA_INTERROG + DARIJA_PRON + DARIJA_POSS + DARIJA_AUX
    + DARIJA_VERBS + DARIJA_LEX))

# ------------------------------------------------------------------- MSA ---
MSA_REL_DEM = [
    "الذي", "التي", "الذين", "اللذان", "اللتان", "اللواتي", "هذا", "هذه",
    "هؤلاء", "ذلك", "تلك", "أولئك", "ذاك", "تلكم",
]
MSA_NEG_MODAL = [
    "ليس", "ليست", "ليسوا", "لن", "لم", "سوف", "لقد", "هل", "ماذا",
    "لماذا", "أين", "متى", "كيف", "أيضا", "أيضاً", "كذلك", "فضلا",
    "خاصة", "سيما", "لدى", "نحو", "عبر", "خلال", "أثناء", "وفق",
    "طبقا", "حيث", "إذ", "بينما", "فيما", "لذا", "لذلك", "بالتالي",
    "بالإضافة", "علاوة", "المذكور", "السابق", "التالي", "أعلاه", "أدناه",
    "كافة", "جميع", "ذاته", "نفسها", "نفسه", "إياه", "إياها",
    "نحن", "أنتم", "أنتن", "أنت", "هم", "هن",
    "يكون", "تكون", "يتم", "تمت", "يعتبر", "يعد", "يشكل", "يمثل",
    "يتضمن", "أكد", "أعلن", "أشار", "أوضح", "أضاف", "أجرى", "جرى",
    "ينبغي", "يجب", "يمكن", "قد", "إن", "أن", "لكن", "بل",
]
# Shared prepositions (في/من/على/إلى/عن/مع/بعد/قبل/عند/أو) are deliberately
# EXCLUDED: written Darija uses them too, so they raise both scores and
# destroy the ratio. Same for shared nouns (باب/دار/سوق/خبز/شهر/عام).
# NOTE: the last two rows are high-frequency MSA function words. Several are
# also used in written Darija (في/من/على...). They are in WEAK_MSA and
# down-weighted; the strong MSA signal is relative pronouns / هل / سوف /
# ليس / formal connectors, which Darija essentially never uses.
WEAK_MSA = {"قد", "إن", "أن", "لكن", "بل", "هم", "هن", "جميع", "يمكن",
            "يجب", "خاصة", "لذلك", "كيف", "ذاك", "تكون", "يكون"}

MSA_MARKERS = sorted(set(MSA_REL_DEM + MSA_NEG_MODAL))

# ------------------------------------------------------------ normalising --
_DIACRITICS = re.compile(r"[ً-ٰٟـ]")
_FOLD = str.maketrans({"إ": "ا", "أ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
                       "ة": "ه", "ؤ": "و", "ئ": "ي", "ۀ": "ه"})
_TOKEN_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?|\d+", re.UNICODE)
_ARABIC_RE = re.compile(r"^[؀-ۿݐ-ݿ]+$")
_LATIN_RE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ'’]+$")


def normalise_token(tok: str) -> str:
    tok = unicodedata.normalize("NFC", tok)
    tok = _DIACRITICS.sub("", tok)
    return tok.translate(_FOLD)


def tokenise(text: str) -> list[str]:
    return _TOKEN_RE.findall(text or "")


def _fold_set(words):
    return {normalise_token(w) for w in words}


DARIJA_SET = _fold_set(DARIJA_MARKERS)
MSA_SET = _fold_set(MSA_MARKERS)
WEAK_SET = _fold_set(WEAK)
WEAK_MSA_SET = _fold_set(WEAK_MSA)
# A token in both lists would be ambiguous: drop from both (documented).
_BOTH = DARIJA_SET & MSA_SET
DARIJA_SET -= _BOTH
MSA_SET -= _BOTH

# Pattern markers -----------------------------------------------------------
# ma-...-sh negation: ما/مكا/مكي/مغادي + stem + ش, e.g. ماعرفتش، مكيبغيش
_NEG_RE = re.compile(r"^م[اكيغ].{2,}ش$")
_NEG_EXCLUDE = {"ماشي", "معلش"}  # ماشي is a standalone marker already
# ka-/ki- aspect prefix: كا/كي + stem, excluding common MSA كا/كي words
_KA_RE = re.compile(r"^ك[اي].{3,}$")
_KA_EXCLUDE = _fold_set([
    "كتاب", "كاتب", "كانت", "كان", "كاملة", "كامل", "كافة", "كانون",
    "كأس", "كائن", "كائنات", "كيمياء", "كيلو", "كيلومتر", "كيفية",
    "كيفيه", "كيس", "كيسان", "كادر", "كابل", "كابتن", "كارثة", "كازينو",
    "كافيه", "كاكاو", "كالسيوم", "كاميرا", "كانون", "كاهن", "كبار",
    "كبيرة", "كبير", "كثير", "كثيرا", "كثيرة", "كذلك", "كرامة", "كرة",
    "كريم", "كشف", "كفاية", "كلية", "كلمة", "كلمات", "كليا", "كما",
    "كمية", "كنيسة", "كهرباء", "كهف", "كون", "كوني", "كيان", "كيفي",
])


def score_text(text: str) -> dict:
    """Return marker scores + script counts for one document."""
    toks = tokenise(text)
    arabic = [normalise_token(t) for t in toks if _ARABIC_RE.match(t)]
    latin = [t.lower() for t in toks if _LATIN_RE.match(t)]
    n_ar = len(arabic)
    counts = Counter(arabic)

    def capped(marker_set, weak_set):
        hits = 0.0
        distinct = 0
        distinct_strong = 0
        top = []
        for w, c in counts.items():
            if w in marker_set:
                wgt = 0.25 if w in weak_set else 1.0
                hits += min(c, CAP) * wgt
                distinct += 1
                if w not in weak_set:
                    distinct_strong += 1
                top.append((w, c))
        top.sort(key=lambda x: -x[1])
        return hits, distinct, distinct_strong, top[:8]

    d_hits, d_dist, d_strong, d_top = capped(DARIJA_SET, WEAK_SET)
    m_hits, m_dist, m_strong, m_top = capped(MSA_SET, WEAK_MSA_SET)

    neg = sum(1 for w in arabic if _NEG_RE.match(w) and w not in _NEG_EXCLUDE)
    ka = sum(1 for w in arabic
             if _KA_RE.match(w) and w not in _KA_EXCLUDE and w not in DARIJA_SET)
    pattern_hits = min(neg, PATTERN_CAP) + min(ka, PATTERN_CAP)
    d_hits_total = d_hits + pattern_hits

    return {
        "n_tokens": len(toks),
        "n_arabic_tokens": n_ar,
        "n_latin_tokens": len(latin),
        "n_words_ws": len((text or "").split()),
        "darija_hits": round(d_hits_total, 2),
        "darija_lex_hits": round(d_hits, 2),
        "pattern_hits": pattern_hits,
        "neg_pattern_n": neg,
        "ka_pattern_n": ka,
        "msa_hits": round(m_hits, 2),
        "darija_distinct": d_dist,
        "darija_distinct_strong": d_strong,
        "msa_distinct": m_dist,
        "msa_distinct_strong": m_strong,
        "darija_per100": round(100 * d_hits_total / n_ar, 3) if n_ar else 0.0,
        "msa_per100": round(100 * m_hits / n_ar, 3) if n_ar else 0.0,
        "darija_top": d_top,
        "msa_top": m_top,
        "latin_tokens": latin,
    }


def classify(s: dict, *, min_arabic=25, d_thresh=2.0, m_thresh=1.0,
             ratio=1.5, min_distinct=3) -> str:
    """darija / msa / mixed / low_signal / short.

    mixed      = both densities above threshold, neither dominates by ratio
    low_signal = neither density reaches threshold (cannot tell; often
                 simple MSA, lists, boilerplate, or other dialects)
    """
    if s["n_arabic_tokens"] < min_arabic:
        return "short"
    d, m = s["darija_per100"], s["msa_per100"]
    d_ok = d >= d_thresh and s["darija_distinct_strong"] >= min_distinct
    m_ok = m >= m_thresh and s["msa_distinct_strong"] >= 2
    if d_ok and d >= ratio * max(m, 0.01):
        return "darija"
    if m_ok and m >= ratio * max(d, 0.01):
        return "msa"
    if d_ok and m_ok:
        return "mixed"
    if d_ok:  # darija signal present, msa below its threshold
        return "darija"
    if m_ok:
        return "msa"
    return "low_signal"


# ------------------------------------------------- script / code-switch ----
FR_STOP = set("""le la les de des du un une et est sont dans que qui pour pas
sur plus par au aux ce cette ces il elle nous vous ils elles je tu on ne se
sa son ses leur leurs mais ou comme tout tous très aussi même faire peut
être avoir avec sans sous chez entre vers depuis pendant avant après alors
donc car quand où comment pourquoi oui non merci bonjour monsieur madame
ville pays jour ans temps monde vie homme femme enfants travail maison
école prix marché nouveau nouvelle grand grande petit petite premier
dernière semaine mois année matin soir nuit merci beaucoup toujours
jamais souvent déjà encore ici là maintenant aujourd hui demain hier
parce puisque lorsque afin malgré selon parmi sauf hormis grâce""".split())
EN_STOP = set("""the of and to in is you that it he was for on are as with his
they i at be this have from or one had by word but not what all were we when
your can said there use an each which she do how their if will up other
about out many then them these so some her would make like him into time
has look two more write go see number no way could people my than first
water been call who oil its now find long down day did get come made may
part over new sound take only little work know place year live me back
give most very after thing our just name good sentence man think say great
where help through much before line right too mean old any same tell boy
follow came want show also around form three small set put end does another
well large must big even such because turn here why ask went men read need
land different home us move try kind hand picture again change off play
spell air away animal house point page letter mother answer found study
still learn should world high every near add food between own below country
plant last school father keep tree never start city earth eye light thought
head under story saw left few while along might close something seem next
hard open example begin life always those both paper together got group
often run""".split())
# Arabizi (Latin-script Darija) seed markers; digit-letters 3/7/9/2 handled
# by pattern in latin_profile().
ARABIZI_MARKERS = set("""wach chnu chno achnu chkun fin fou9ach fo9ach 3lach
kifach chhal bchhal daba bzaf bezzaf mzyan mezian ghadi gadi kayn kayna
dyal dyali dyalek dyalo dyalha machi bghit bgha khassni khasni hna ntoma
homa hada hadi hado dak dik sahbi khoya okhti zwin khayb 3yan safi wakha
yallah dghya chwiya bezzaf lbarah ghda simana flous khedma zen9a houma
tomobil kuzina atay khobz sou9 9ahwa dar weld bent drari hna ana nta nti
huwa hiya 7na ntuma huma kidayr labas bikhir hamdullah inchallah
mabrouk beslama bslama marhaba ahla w sahla""".split())
_ARABIZI_DIGIT_RE = re.compile(r"[a-z][3792]|[3792][a-z]")


def latin_profile(latin_tokens: list[str]) -> dict:
    """Classify Latin tokens FR / EN / Arabizi / other by stopword lexicons.

    Heuristic only: shared FR/EN forms and proper nouns land in 'other';
    Arabizi needs a seed marker or an embedded digit-letter (3/7/9/2).
    """
    fr = en = ar = other = 0
    for t in latin_tokens:
        t = t.strip("'’")
        if t in ARABIZI_MARKERS or _ARABIZI_DIGIT_RE.search(t):
            ar += 1
        elif t in FR_STOP:
            fr += 1
        elif t in EN_STOP:
            en += 1
        else:
            other += 1
    return {"latin_fr": fr, "latin_en": en, "latin_arabizi": ar,
            "latin_other": other}
