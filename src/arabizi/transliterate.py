"""Rule-based Arabic-script Darija -> Arabizi transliteration (PILOT v0).

Deterministic orthographic mapping, no model, no frontier-teacher output.
Digit-letter conventions (3=ع 7=ح 9=ق 5=خ 2=ء, ch=ش, gh=غ) are the standard
Arabizi conventions already used by the seed markers in
src/data_audit/lexicon.py (zen9a, 9ahwa, sahbi...) and docs/strategy.md.
Lexicon overrides below pair Arabic-script Darija function words (the
lexicon.py marker list) with their Arabizi seed forms (lexicon.py
ARABIZI_MARKERS) -- both pre-existing repo artefacts derived from grammar
references, not generated example sentences. Every pilot sentence is a
native source sentence transformed by these rules.

Honest limits (measured in pilot.py, not asserted):
- Arabic script omits short vowels; Arabizi writes some. Any rule system
  must guess epenthetic vowels -> canonical pilot spelling is ONE plausible
  orthography, not "how Moroccans write it". Variant entropy (ou/u/o,
  ch/sh, doubled letters, 9/q/g) is destroyed by construction.
- و/ي are consonant-or-vowel ambiguous (w/ou/u, y/i); ة/ه final is a/e/h;
  ق is 9/q/g by region/register; ث/ذ/ض/ط/ص/ظ merge in Darija speech but
  not always in writing. Ambiguity stats count every such decision.
- French/English loanwords already in Latin script pass through untouched;
  French loans written in Arabic script (طوموبيل) transliterate phonetically
  (tomobil), which is attested Arabizi practice but loses the FR spelling.
Label: pilot_unvalidated. Not training data until the native >=85%
spot-check gate in docs/arabizi-construction.md passes.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_audit"))
import lexicon as lex  # noqa: E402

# Function-word overrides: Arabic (folded) -> canonical Arabizi.
# Only where the pure consonant rule yields an unreadable/unattested form
# (missing short vowels in high-frequency function words).
OVERRIDES = {
    "واش": "wach", "شنو": "chnu", "اشنو": "achnu", "اش": "ach",
    "شكون": "chkun", "اشكون": "achkun", "فين": "fin", "فوقاش": "fou9ach",
    "علاش": "3lach", "لياش": "lyach", "كيفاش": "kifach", "شحال": "chhal",
    "بشحال": "bchhal", "منين": "mnin", "فاش": "fach", "اشمن": "achmen",
    "هاد": "had", "هادا": "hada", "هادي": "hadi", "هادو": "hado",
    "هادشي": "hadchi", "داك": "dak", "ديك": "dik", "دوك": "douk",
    "داكشي": "dakchi", "نتوما": "ntoma", "نتما": "ntoma", "حنا": "7na",
    "هوما": "homa", "نتا": "nta", "نتي": "nti", "راني": "rani",
    "راك": "rak", "راه": "rah", "راها": "raha", "راهم": "rahom",
    "هاكا": "hakka", "هكاك": "hakkak", "بحال": "b7al", "بحالو": "b7alo",
    "بحالها": "b7alha", "ديال": "dyal", "ديالي": "dyali", "ديالك": "dyalek",
    "ديالو": "dyalo", "ديالها": "dyalha", "ديالنا": "dyalna",
    "ديالكم": "dyalkom", "ديالهم": "dyalhom", "كاين": "kayn",
    "كاينة": "kayna", "كاينين": "kaynin", "مكاينش": "makaynch",
    "ماكاينش": "makaynch", "ليا": "liya", "ليك": "lik", "ليه": "lih",
    "ليها": "liha", "لينا": "lina", "ليكم": "likom", "ليهم": "lihom",
    "معايا": "m3aya", "معاك": "m3ak", "معاه": "m3ah", "معاها": "m3aha",
    "معانا": "m3ana", "عندك": "3andek", "عندو": "3ando", "عندها": "3andha",
    "عندنا": "3andna", "عندكم": "3andkom", "عندهم": "3andhom",
    "خصني": "khassni", "خاصني": "khassni", "خاصك": "khassek",
    "خاصو": "khasso", "خاصها": "khassha", "بغيت": "bghit", "بغا": "bgha",
    "بغات": "bghat", "بغينا": "bghina", "بغاو": "bghaw", "كيبغي": "kaybghi",
    "كنبغي": "kanbghi", "تبغي": "tbghi", "ماشي": "machi", "غادي": "ghadi",
    "غادية": "ghadya", "غاديين": "ghadyin", "باش": "bach", "حيت": "7it",
    "ملي": "melli", "واخا": "wakha", "صافي": "safi", "يالاه": "yallah",
    "يالله": "yallah", "دابا": "daba", "غدا": "ghda", "البارح": "lbarah",
    "ديما": "dima", "دغيا": "dghya", "بشوية": "bchwiya", "شوية": "chwiya",
    "بزاف": "bzaf", "مزيان": "mzyan", "زوين": "zwin", "خايب": "khayb",
    "عيان": "3yan", "زعما": "z3ma", "بصح": "bsa7", "بالصح": "bessa7",
    "كلشي": "koulchi", "والو": "walou", "مشيت": "mchit", "جيت": "jit",
    "درت": "dert", "شفت": "cheft", "كليت": "klit", "نعست": "n3est",
    "فقت": "fe9t", "قريت": "9rit", "خديت": "khdit", "عطيت": "3tit",
    "كنمشي": "kanmchi", "كندير": "kandir", "كنقول": "kangoul",
    "كنشوف": "kanchouf", "كنعرف": "kan3raf", "كنخدم": "kankhdem",
    "كنقرا": "kan9ra", "كيمشي": "kaymchi", "كيدير": "kaydir",
    "كيقول": "kaygoul", "كيشوف": "kaychouf", "كيعرف": "kay3raf",
    "كيخدم": "kaykhdem", "هضر": "hder", "هضرت": "hdert",
    "كيهضر": "kayhder", "كنهضر": "kanhder", "هضرة": "hadra",
    "سالا": "sala", "سالات": "salat", "بقا": "b9a", "بقات": "b9at",
    "دراري": "drari", "زنقة": "zen9a", "حومة": "7ouma", "فلوس": "flous",
    "سخون": "skhoun", "بارد": "bared", "جوعان": "jou3an",
    "عطشان": "3atchan", "فرحان": "ferhan", "زربان": "zerban",
    "حاجة": "7aja", "حوايج": "7wayj", "بلاصة": "blasa",
    "طوموبيل": "tomobil", "كوزينة": "kuzina", "شرجم": "cherjem",
    "اتاي": "atay", "سيمانة": "simana", "انا": "ana", "أنا": "ana",
    "هو": "huwa", "هي": "hiya", "كان": "kan", "كانت": "kanet",
    "مازال": "mazal", "باقي": "ba9i", "غير": "ghir", "حتى": "7ta",
    "في": "fi", "من": "men", "على": "3la", "مع": "m3a", "عند": "3and",
    "بعد": "ba3d", "قبل": "9bel", "اللي": "lli", "لي": "lli",
    "و": "w", "لا": "la", "ما": "ma", "شي": "chi", "واحد": "wahed",
    "وحدة": "wahda", "جوج": "jouj", "تلاتة": "tlata", "ربعة": "reb3a",
    "خمسة": "khemsa", "ستة": "setta", "سبعة": "seb3a", "تمنية": "temnya",
    "تسعود": "tes3oud", "عشرة": "3achra", "اليوم": "lyoum",
    "الله": "allah", "انشاء": "incha", "الحمد": "lhamd", "لله": "lillah",
    "سلام": "salam", "لاباس": "labas", "بخير": "bikhir",
    "مرحبا": "marhaba", "والله": "wallah", "الى": "ila",
    "عليها": "3liha", "عليه": "3lih", "فيه": "fih", "فيها": "fiha", "شكرا": "choukran", "سمح": "sma7", "سمحلي": "sma7li",
}
OVERRIDES = {lex.normalise_token(k): v for k, v in OVERRIDES.items()}

# Consonant map (canonical pilot orthography). Ambiguous letters are listed
# in AMBIGUOUS with their attested alternatives for the ambiguity stats.
CONS = {
    "ب": "b", "ت": "t", "ث": "t", "ج": "j", "ح": "7", "خ": "5",
    "د": "d", "ذ": "d", "ر": "r", "ز": "z", "س": "s", "ش": "ch",
    "ص": "s", "ض": "d", "ط": "t", "ظ": "d", "ع": "3", "غ": "gh",
    "ف": "f", "ق": "9", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "ء": "2", "ؤ": "2", "ئ": "2", "پ": "p", "ڤ": "v",
    "گ": "g", "ݣ": "g", "چ": "ch", "ڨ": "g", "ڭ": "g",
}
AMBIGUOUS = {  # letter -> attested Arabizi alternatives (canonical first)
    "و": ["w", "ou", "u", "o"], "ي": ["i", "y", "e"], "ة": ["a", "e", "h"],
    "ه": ["h", "a"], "ا": ["a", ""], "ق": ["9", "q", "g"],
    "خ": ["5", "kh"], "ش": ["ch", "sh"], "ج": ["j", "g"],
    "ث": ["t", "s"], "ذ": ["d", "z"], "ض": ["d", "dh"], "ط": ["t", "T"],
    "ص": ["s", "S"], "ظ": ["d", "z"], "غ": ["gh", "r"], "ع": ["3", "a"],
    "ح": ["7", "h"],
}
_DIACRITICS = re.compile(r"[ً-ٰٟـ]")
_SHADDA = "ّ"
# Arabic letters only (not Arabic punctuation ؟،؛); Latin alphanumerics so
# digit-letter Arabizi words (7dhaa) stay one token for round-trip alignment.
_WORD_RE = re.compile(r"[ء-يٮ-ۓݐ-ݿ]+|[A-Za-zÀ-ÖØ-öø-ÿ0-9]+(?:['’][A-Za-zÀ-ÖØ-öø-ÿ0-9]+)?|[^\s]")


def _translit_word(word: str) -> tuple[str, dict]:
    """One Arabic-script word -> (arabizi, decision stats)."""
    stats = {"override": False, "ambiguous_decisions": 0,
             "epenthetic_vowels": 0, "unknown_chars": 0, "shadda": 0}
    folded = lex.normalise_token(word)
    if folded in OVERRIDES:
        stats["override"] = True
        return OVERRIDES[folded], stats
    w = _DIACRITICS.sub("", word.replace(_SHADDA, "\x01"))
    # definite article: ال + sun/moon letter -> l- (Darija writes ل/ال fused)
    prefix = ""
    if len(w) > 3 and w.startswith("ال"):
        prefix, w = "l", w[2:]
    elif len(w) > 2 and w.startswith("ل") and w[1] in "شمسنرل":
        prefix = ""  # keep as-is; ambiguous, counted below via ل
    out: list[str] = []
    n = len(w)
    for i, ch in enumerate(w):
        if ch == "\x01":  # shadda: double previous consonant grapheme
            stats["shadda"] += 1
            if out:
                out.append(out[-1])
            continue
        if ch in AMBIGUOUS:
            stats["ambiguous_decisions"] += 1
        if ch in CONS:
            out.append(CONS[ch])
        elif ch in "اآأإٱ":
            # initial/medial a; final a; silent after و/ي handled by length
            out.append("a")
        elif ch == "و":
            # w word-initially / after vowel; ou as vowel otherwise
            prev = w[i - 1] if i else ""
            out.append("w" if i == 0 or prev in "اوي" else "ou")
        elif ch == "ي" or ch == "ى":
            prev = w[i - 1] if i else ""
            out.append("y" if i == 0 or prev in "اوي" else "i")
        elif ch == "ة":
            out.append("a")
        else:
            stats["unknown_chars"] += 1
            out.append(ch)
    s = prefix + "".join(out)
    # Epenthetic vowel: no vowel grapheme at all and >=3 consonant graphemes
    # -> insert 'e' after first grapheme (kteb, khdem pattern). A guess,
    # counted as such. Digit-letters count as consonants here.
    if not re.search(r"[aeiou]", s) and len(re.sub(r"ch|gh", "C", s)) >= 3:
        m = re.match(r"(ch|gh|.)", s)
        s = s[:m.end()] + "e" + s[m.end():]
        stats["epenthetic_vowels"] += 1
    # Collapse triple letters from shadda+vowel artefacts (not doubles:
    # doubled letters are real Arabizi variation).
    s = re.sub(r"(.)\1\1+", r"\1\1", s)
    return s, stats


def transliterate(text: str) -> tuple[str, dict]:
    """Sentence -> (arabizi, aggregate stats). Latin/FR/EN tokens and
    punctuation pass through untouched (code-switch preservation)."""
    agg = {"words_arabic": 0, "words_latin_passthrough": 0, "overrides": 0,
           "ambiguous_decisions": 0, "epenthetic_vowels": 0,
           "unknown_chars": 0, "shadda": 0}
    parts: list[str] = []
    for tok in _WORD_RE.findall(text or ""):
        if re.match(r"^[ء-يٮ-ۓݐ-ݿ]+$", tok):
            agg["words_arabic"] += 1
            s, st = _translit_word(tok)
            agg["overrides"] += int(st["override"])
            for k in ("ambiguous_decisions", "epenthetic_vowels",
                      "unknown_chars", "shadda"):
                agg[k] += st[k]
            parts.append(s)
        else:
            if re.match(r"^[A-Za-zÀ-ÖØ-öø-ÿ]", tok):
                agg["words_latin_passthrough"] += 1
            parts.append(tok)
    # Join: space before words/numbers, none before closing punctuation.
    out = ""
    for p in parts:
        if not out or p in ".,!?؟…;:%)]}»":
            out += p
        elif out.endswith(("(", "[", "{", "«")):
            out += p
        else:
            out += " " + p
    return out, agg


# ------------------------------------------------------- back-transliteration
_BACK_DIGRAPHS = [("ch", "ش"), ("kh", "خ"), ("gh", "غ"), ("ou", "و"),
                  ("sh", "ش")]
_BACK_SINGLE = {
    "b": "ب", "t": "ت", "j": "ج", "7": "ح", "5": "خ", "d": "د", "r": "ر",
    "z": "ز", "s": "س", "3": "ع", "f": "ف", "9": "ق", "q": "ق", "g": "ق",
    "k": "ك", "l": "ل", "m": "م", "n": "ن", "h": "ه", "2": "ء", "p": "پ",
    "v": "ڤ", "w": "و", "y": "ي", "a": "ا", "i": "ي", "u": "و", "o": "و",
    "e": "",  # epenthetic/short vowel: unwritten in Arabic script
}


def back_transliterate_word(word: str) -> str:
    s, out, i = word.lower(), [], 0
    while i < len(s):
        matched = False
        for dg, ar in _BACK_DIGRAPHS:
            if s.startswith(dg, i):
                out.append(ar); i += len(dg); matched = True; break
        if matched:
            continue
        out.append(_BACK_SINGLE.get(s[i], s[i]))
        i += 1
    return "".join(out)


def consonant_skeleton(arabic_word: str) -> str:
    """Folded Arabic word minus vowel letters/final ة-ه: the level at which
    a round trip can honestly be compared (short vowels are unwritten)."""
    w = lex.normalise_token(arabic_word)
    w = re.sub(r"[اوي]", "", w)
    w = re.sub(r"[هة]$", "", w)
    w = w.replace("ث", "ت").replace("ذ", "د").replace("ض", "د") \
         .replace("ط", "ت").replace("ص", "س").replace("ظ", "د")
    return w


def roundtrip_stats(arabic_text: str, arabizi_text: str) -> dict:
    """Token-aligned round trip (override words excluded: they are lexicon
    lookups, their round trip proves nothing about the rules)."""
    ar_words = [t for t in _WORD_RE.findall(arabic_text)
                if re.match(r"^[ء-يٮ-ۓݐ-ݿ]+$", t)]
    lat_words = [t for t in _WORD_RE.findall(arabizi_text)
                 if re.match(r"^[A-Za-z0-9'’]+$", t)]
    n = exact = skeleton = 0
    for ar, lat in zip(ar_words, lat_words):
        if lex.normalise_token(ar) in OVERRIDES:
            continue
        back = back_transliterate_word(lat)
        n += 1
        exact += int(lex.normalise_token(back) == lex.normalise_token(ar))
        skeleton += int(consonant_skeleton(back) == consonant_skeleton(ar))
    return {"roundtrip_words_rule_only": n,
            "roundtrip_exact": exact, "roundtrip_skeleton": skeleton}


if __name__ == "__main__":
    # Self-test on lexicon marker forms only (no invented sentences).
    for w in ["واش", "كيفاش", "غادي", "طوموبيل", "زنقة", "كنخدم", "كتاب"]:
        out, agg = transliterate(w)
        print(w, "->", out, agg, roundtrip_stats(w, out))
