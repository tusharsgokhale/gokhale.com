#!/usr/bin/env python3
"""Each person's recorded details (education, occupation, where they lived, notes) in English and Marathi.

The book's own words, as transcribed into source/gharane/<n>/data.json, never change. This module adds
translations beside them for the site-wide language switch: `education_mr`, `occupation_en`,
`notes_mr` and so on. The tree shows a translation in English or Marathi mode, marks it "translated",
and falls back to the transcribed text wherever there is none yet.

Where translations come from, strongest first:
  1. source/translations/people/<n>.json   checked by hand, one file per घराणे:
         {"<person id>": {"occupation_mr": "...", "notes_mr": ["...", ...]}, ...}
  2. source/translations/glossary.json      checked by hand, one entry per exact value:
         {"occupation": {"Farming": {"mr": "शेती"}}, "education": {...}}
  3. the rules below, for the short values that repeat thousands of times (standards, degrees,
     "Farming at <village>"). A rule that does not understand every part of a value gives up, so a
     value is translated completely or not at all.

Run on its own to see how much is covered:  python3 tools/details_i18n.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TR = ROOT / "source" / "translations"
DEVA = re.compile(r"[ऀ-ॿ]")
MRN = lambda s: str(s).translate(str.maketrans("0123456789", "०१२३४५६७८९"))
FIELDS = ("education", "occupation", "residence", "address")

# ---------- Marathi: education ----------

ORD_MR = lambda n: MRN(n) + {1: " ली", 2: " री", 3: " री", 4: " थी"}.get(int(n), " वी")
NUMWORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
           "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12}
WORDS_MR = {
    "matric": "मॅट्रिक", "non-matric": "नॉन-मॅट्रिक", "student": "विद्यार्थी", "studying": "शिकत आहे", "final": "फायनल",
    "vernacular final": "व्हर्नाक्युलर फायनल", "v.f.": "व्हर्नाक्युलर फायनल", "inter": "इंटर", "inter arts": "इंटर आर्ट्स",
    "inter science": "इंटर सायन्स", "inter commerce": "इंटर कॉमर्स", "literate": "साक्षर", "college student": "महाविद्यालयीन विद्यार्थी",
    "college": "महाविद्यालय", "commerce": "वाणिज्य", "science": "विज्ञान", "arts": "कला", "primary": "प्राथमिक",
    "at school": "शाळेत", "high school": "हायस्कूल", "higher secondary": "उच्च माध्यमिक", "middle": "माध्यमिक",
    "marathi": "मराठी", "english": "इंग्रजी", "marathi and english": "मराठी व इंग्रजी", "engineer": "अभियंता",
    "mechanical engineer": "यांत्रिकी अभियंता", "engineering": "अभियांत्रिकी", "trained": "प्रशिक्षित", "nurse": "परिचारिका",
    "midwife": "सुईण", "vedic": "वैदिक", "montessori": "माँटेसरी", "pre-degree": "प्री-डिग्री", "pre-university": "प्री-युनिव्हर्सिटी",
    "can read and write": "लिहिता-वाचता येते", "reads and writes marathi": "मराठी लिहिता-वाचता येते",
    "i.t.i. course": "आय.टी.आय. अभ्यासक्रम", "textile diploma": "वस्त्रोद्योग पदविका", "diploma in engineering": "अभियांत्रिकी पदविका",
    "secondary school certificate": "माध्यमिक शालान्त प्रमाणपत्र", "senior cambridge": "सीनियर केंब्रिज", "previous": "प्रीव्हियस",
    "science student": "विज्ञान शाखेचा विद्यार्थी", "college student, science": "महाविद्यालयीन विद्यार्थी, विज्ञान",
    "first year arts": "प्रथम वर्ष कला", "solicitor": "सॉलिसिटर", "high court pleader": "उच्च न्यायालयातील वकील",
    "not passed": "उत्तीर्ण नाही", "first class": "प्रथम श्रेणी", "hons.": "ऑनर्स", "hons": "ऑनर्स", "civil": "स्थापत्य",
    "mechanical": "यांत्रिकी", "mech.": "यांत्रिकी", "electrical": "विद्युत", "elec.": "विद्युत", "metallurgy": "धातुशास्त्र",
    "home science": "गृहविज्ञान", "engineering)": "अभियांत्रिकी", "tech.": "तंत्रज्ञान", "english)": "इंग्रजी",
    "matric class": "मॅट्रिकचा वर्ग", "s.s.c. class": "एस.एस.सी.चा वर्ग", "studying further": "पुढे शिकत आहे",
    "electrical diploma": "विद्युत पदविका", "i.t.i. motor mechanic course": "आय.टी.आय. मोटार मेकॅनिक अभ्यासक्रम",
    "second year trained": "द्वितीय वर्ष प्रशिक्षित", "second year (trained)": "द्वितीय वर्ष (प्रशिक्षित)", "religious (धार्मिक)": "धार्मिक",
    "in college": "महाविद्यालयात", "trained": "प्रशिक्षित", "junior b.a.": "ज्युनियर बी.ए.", "jr. b.a.": "ज्युनियर बी.ए.",
}
DIPLOMA = re.compile(r"^diploma in (civil|mechanical|electrical|mechanical and electrical) engineering$")
LETTER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "ए बी सी डी ई एफ जी एच आय जे के एल एम एन ओ पी क्यू आर एस टी यू व्ही डब्ल्यू एक्स वाय झेड".split()))
PIECE = {"Sc": "एस्सी", "Com": "कॉम", "Ed": "एड", "Ph": "पीएच", "Ag": "ॲग", "Tech": "टेक", "Std": "", "Arch": "आर्क", "Pharm": "फार्म"}


def abbr_mr(t):
    """B.A. -> बी.ए., B.Sc. -> बी.एस्सी., LL.B. -> एलएल.बी.; None if t is not a dotted abbreviation."""
    t = t.strip()
    if not re.fullmatch(r"(?:[A-Z][A-Za-z]{0,4}\.\s?)+[A-Z]?[A-Za-z]{0,4}\.?|[A-Z]{2,5}", t):
        return None
    parts = [x for x in re.split(r"\.\s?", t) if x]
    out = []
    for x in parts:
        if x in PIECE:
            out.append(PIECE[x])
        elif x.isupper():
            out.append("".join(LETTER[c] for c in x))
        else:
            return None
    return ".".join(out) + ("." if t.endswith(".") else "")


def std_mr(t):
    """'4th standard', 'Marathi 7th', 'English 3rd standard', 'Fourth standard', 'up to 9th', '7th pass'."""
    m = re.fullmatch(r"(?i)(up to )?(marathi |english |vernacular )?(\d{1,2})(?:st|nd|rd|th)( standard| std\.?| pass)?", t.strip())
    if m:
        lang = {"marathi ": "मराठी ", "english ": "इंग्रजी ", "vernacular ": "व्हर्नाक्युलर "}.get((m.group(2) or "").lower(), "")
        core = (lang or "इयत्ता ") + ORD_MR(m.group(3)) + (" उत्तीर्ण" if (m.group(4) or "").strip() == "pass" else "")
        return core + (" पर्यंत" if m.group(1) else "")
    m = re.fullmatch(r"(?i)(\w+) standard", t.strip())
    if m and m.group(1).lower() in NUMWORD:
        return "इयत्ता " + ORD_MR(NUMWORD[m.group(1).lower()])
    return None


def token_mr(t):
    t = t.strip()
    if not t:
        return None
    low = t.lower()
    if low in WORDS_MR:
        return WORDS_MR[low]
    if DEVA.search(t) and not re.search(r"[A-Za-z]", t):
        return t
    m = DIPLOMA.fullmatch(low)
    if m:
        kind = {"civil": "स्थापत्य", "mechanical": "यांत्रिकी", "electrical": "विद्युत", "mechanical and electrical": "यांत्रिकी व विद्युत"}[m.group(1)]
        return f"{kind} अभियांत्रिकी पदविका"
    s = std_mr(t)
    if s:
        return s
    m = re.fullmatch(r"(?i)up to (.+)", t)
    if m:
        x = token_mr(m.group(1))
        return x and f"{x} पर्यंत"
    m = re.fullmatch(r"(.+?) \(([^()]+)\)", t)  # B.E. (Civil), B.Sc. (first class), B.A. (studying)
    if m:
        a, b = token_mr(m.group(1)), token_mr(m.group(2))
        return a and b and f"{a} ({b})"
    m = re.fullmatch(r"(?i)(.+?) (student|class)", t)  # B.A. student
    if m:
        a = token_mr(m.group(1))
        return a and (f"{a}चा विद्यार्थी" if m.group(2).lower() == "student" else f"{a}चा वर्ग")
    m = re.fullmatch(r"(?i)(F\.?Y\.?|S\.?Y\.?|T\.?Y\.?) ?(.*)", t)  # F.Y. Arts, F.Y.B.A., S.Y.B.Com.
    if m and m.group(2):
        yr = {"F": "प्रथम वर्ष", "S": "द्वितीय वर्ष", "T": "तृतीय वर्ष"}[m.group(1)[0].upper()]
        rest = token_mr(m.group(2))
        return rest and f"{yr} {rest}"
    if m and not m.group(2):
        return {"F": "प्रथम वर्ष", "S": "द्वितीय वर्ष", "T": "तृतीय वर्ष"}[m.group(1)[0].upper()]
    m = re.fullmatch(r"(?i)P\.D\.( (arts|science|commerce))?", t)
    if m:
        return "पी.डी." + (" " + WORDS_MR[m.group(2).lower()] if m.group(2) else "")
    m = re.fullmatch(r"(?i)(.+?) part (\d)", t)
    if m:
        a = token_mr(m.group(1))
        return a and f"{a} भाग {MRN(m.group(2))}"
    if re.fullmatch(r"\d{1,2}", t):
        return None
    return abbr_mr(t)


def split_tokens(v):
    """Split a value at ', ', '; ' and ' and ' (outside brackets), keeping the separators."""
    out, depth, cur, i = [], 0, "", 0
    while i < len(v):
        c = v[i]
        depth += c == "("
        depth -= c == ")"
        for sep in (", ", "; ", " and "):
            if depth == 0 and v.startswith(sep, i):
                out.append(cur)
                out.append(sep)
                cur = ""
                i += len(sep)
                break
        else:
            cur += c
            i += 1
    out.append(cur)
    return out


SEP_MR = {", ": ", ", "; ": "; ", " and ": " व "}


def education_mr(v):
    whole = token_mr(v)
    if whole:
        return whole
    parts = split_tokens(v)
    out = []
    for i, x in enumerate(parts):
        if i % 2:
            out.append(SEP_MR[x])
            continue
        t = token_mr(x)
        if not t:
            return None
        out.append(t)
    return "".join(out)


# ---------- Marathi: occupation ----------

OCC_MR = {
    "farming": "शेती", "farmer": "शेतकरी", "agriculture": "शेती", "service": "नोकरी", "in service": "नोकरी", "teacher": "शिक्षक",
    "student": "विद्यार्थी", "railway service": "रेल्वेत नोकरी", "doctor": "डॉक्टर", "government service": "सरकारी नोकरी",
    "trade": "व्यापार", "lawyer": "वकील", "pleader": "वकील", "private service": "खाजगी नोकरी", "retired": "निवृत्त",
    "primary teacher": "प्राथमिक शिक्षक", "engineer": "अभियंता", "grocery shop": "किराणा दुकान", "compounder": "कंपाउंडर",
    "postmaster": "पोस्टमास्तर", "contractor": "कंत्राटदार", "business": "व्यवसाय", "own business": "स्वतःचा व्यवसाय",
    "central railway": "मध्य रेल्वे", "western railway": "पश्चिम रेल्वे", "clerk": "कारकून", "bank service": "बँकेत नोकरी",
    "tailoring": "शिवणकाम", "vaidik": "वैदिक", "vedic": "वैदिक", "moneylending": "सावकारी", "money-lending": "सावकारी",
    "civil engineer": "स्थापत्य अभियंता", "mamledar": "मामलेदार", "school master": "शाळा मास्तर", "salt trade": "मिठाचा व्यापार",
    "station master": "स्टेशन मास्तर", "motor mechanic": "मोटार मेकॅनिक", "grocery trade": "किराणा व्यापार",
    "central government service": "केंद्र सरकारची नोकरी", "court service": "न्यायालयात नोकरी", "retired teacher": "निवृत्त शिक्षक",
    "retired government servant": "निवृत्त सरकारी कर्मचारी", "retired railway employee": "निवृत्त रेल्वे कर्मचारी",
    "housewife": "गृहिणी", "household work": "गृहकार्य", "accountant": "लेखापाल", "professor": "प्राध्यापक", "headmaster": "मुख्याध्यापक",
    "priest": "पुरोहित", "priesthood": "पौरोहित्य", "vedic priesthood": "वैदिक पौरोहित्य", "surveyor": "मोजणीदार", "manager": "व्यवस्थापक",
    "pension": "निवृत्तिवेतन", "pensioner": "निवृत्तिवेतनधारक", "inamdar": "इनामदार", "khot": "खोत", "employed with a contractor": "कंत्राटदाराकडे नोकरी",
    "printing press": "छापखाना", "shop": "दुकान", "music": "संगीत", "kirtan": "कीर्तन", "kirtankar": "कीर्तनकार", "astrology": "ज्योतिष",
    "teaching": "अध्यापन", "medical practice": "वैद्यकीय व्यवसाय", "ayurvedic practice": "आयुर्वेदिक वैद्यकी", "vaidya": "वैद्य",
    "insurance agent": "विमा एजंट", "police": "पोलीस", "army": "सैन्य", "military service": "सैन्यात नोकरी", "dairy": "दुग्धव्यवसाय",
    "unemployed": "बेकार", "none": "काही नाही", "nil": "काही नाही", "bank of maharashtra": "बँक ऑफ महाराष्ट्र",
    "state bank of india": "स्टेट बँक ऑफ इंडिया", "dena bank": "देना बँक", "irrigation department": "पाटबंधारे खाते",
    "education department": "शिक्षण खाते", "post office": "टपाल खाते", "postal service": "टपाल खात्यात नोकरी",
    "railway": "रेल्वे", "mill": "गिरणी", "textile mill": "कापड गिरणी", "factory": "कारखाना", "clinic": "दवाखाना",
}


def occ_token(t):
    t = t.strip()
    low = t.lower().rstrip(".")
    if not t:
        return None
    if low in OCC_MR:
        return OCC_MR[low]
    if DEVA.search(t) and not re.search(r"[A-Za-z]", t):
        return t  # already Marathi (a place name, a Marathi word)
    m = re.fullmatch(r"(.+?) \(([^()]*[ऀ-ॿ][^()]*)\)", t)  # Priest (भिक्षुकी): the book's Marathi word
    if m and not re.search(r"[A-Za-z]", m.group(2)):
        return m.group(2)
    m = re.fullmatch(r"([^()A-Za-z]*[ऀ-ॿ][^()A-Za-z]*) \(([^()]+)\)", t)  # भिक्षुकी (priestly work)
    if m:
        return m.group(1).strip()
    m = re.fullmatch(r"(?i)(.+?) (?:at|in) ([^A-Za-z]+)", t)  # Farming at ताम्हनमळा, Service in मुंबई
    if m and DEVA.search(m.group(2)):
        a = occ_token(m.group(1))
        return a and f"{m.group(2).strip()} येथे {a}"
    m = re.fullmatch(r"(?i)retired (.+)", t)
    if m:
        a = occ_token(m.group(1))
        return a and f"निवृत्त {a}"
    return None


def occupation_mr(v):
    whole = occ_token(v)
    if whole:
        return whole
    parts = split_tokens(v)
    out = []
    for i, x in enumerate(parts):
        if i % 2:
            out.append(SEP_MR[x])
            continue
        t = occ_token(x)
        if not t:
            return None
        out.append(t)
    return "".join(out)


# ---------- English: places written in Marathi ----------

_PLACES = None


def places():
    """Marathi place name -> English, from the map's gazetteer (source/map/places.tsv)."""
    global _PLACES
    if _PLACES is None:
        _PLACES = {}
        f = ROOT / "source" / "map" / "places.tsv"
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("#") or not line.strip():
                continue
            c = line.split("\t")
            if len(c) < 3:
                continue
            _PLACES.setdefault(c[2].strip(), c[1].strip())
            for a in (c[7].split("|") if len(c) > 7 and c[7] else []):
                a = a.split("@")[0].strip()
                if a and DEVA.search(a):
                    _PLACES.setdefault(a, c[1].strip())
    return _PLACES


def residence_en(v):
    """'दादर, मुंबई' -> 'Dadar, Mumbai'; None unless every part is a known place."""
    if not DEVA.search(v):
        return None
    out = []
    for x in v.split(", "):
        e = places().get(x.strip())
        if not e:
            return None
        out.append(e)
    return ", ".join(out)


# ---------- English: a घराणे's region, family deities and places (home page cards, family pages) ----------

PHRASE_EN = {"मूळ गाव": "home village", "ता.": "taluka", "जि.": "district", "जिल्हा": "district", "ग्रामदेव": "village deity",
             "मुख्य शाखा": "main branch", "शाखा": "branch", "वंशावळ": "Vanshaval", "दक्षिण कॅनरा": "South Canara",
             "कुलाबा": "Kulaba", "कोकण": "Konkan", "गणपती": "Ganpati", "श्रीराम": "Shri Ram", "तुळजापूर": "Tuljapur",
             "खानदेश": "Khandesh", "काशी": "Kashi", "व": "and", "आता": "now", "जवळ": "near",
             # Places the gazetteer reads differently in addresses (गोरेगाव there is the Mumbai suburb).
             "गोरेगाव": "Goregaon", "आयनी": "Ayani", "श्रीधूतपापेश्वर": "Shri Dhutpapeshwar", "घराणे": "family", "near": "near", "line": "line"}
GEN = re.compile(r"^(\S+?)(चा|ची|चे|च्या) (.+)$")  # जेजुरीचा श्री खंडेराय -> Shri Khanderay of Jejuri


def _place_en(w):
    """Gazetteer English for a place, also from the oblique form the genitive takes (पुळ्याचा -> पुळे)."""
    for c in (w, w[:-2] + "े" if w.endswith("्या") else None, w[:-1] + "े" if w.endswith("ा") else None):
        e = c and places().get(c)
        if e:
            return re.sub(r" \(.*\)$", "", e)  # "Aundh (Satara)" -> "Aundh"; the region usually follows anyway
    return None


def _word_en(w):
    from translit import tr
    e = PHRASE_EN.get(w) or _place_en(w)
    if e:
        return e
    e = tr(w)
    e = re.sub(r"shvar", "shwar", e)
    e = re.sub(r"nb", "mb", e)
    return e[:1].upper() + e[1:]


def text_en(v):
    """Marathi words in a short label -> English; Latin text, digits and punctuation are kept.
    Known places use the gazetteer's spelling, set phrases are translated, the rest is transliterated."""
    if not v or not DEVA.search(v):
        return v
    v = v.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    for k in sorted(PHRASE_EN, key=len, reverse=True):
        if " " in k or "." in k:
            v = v.replace(k, PHRASE_EN[k])

    def part(m):
        t = m.group(0)
        g = GEN.match(t)
        if g and not _place_en(t):
            return f"{text_en(g.group(3))} of {_word_en(g.group(1))}"
        return " ".join(_word_en(w) if DEVA.search(w) else w for w in t.split(" "))
    # A run of Devanagari words (with the spaces between them) is translated as one piece.
    return re.sub(r"[ऀ-ॿ][ऀ-ॿ.]*(?: [ऀ-ॿ][ऀ-ॿ.]*)*", part, v)


# English words the transcription kept inside Marathi labels, for Marathi mode.
WORDS_MR_META = {"some houses": "काही घरे", "and": "व", "now": "आता", "near": "जवळ", "line": "शाखा", "district border": "जिल्ह्याच्या सीमेवर",
                 "Gujarat": "गुजरात", "Konkan": "कोकण", "America": "अमेरिका", "U.S.A.": "अमेरिका", "British Columbia": "ब्रिटिश कोलंबिया",
                 "Australia": "ऑस्ट्रेलिया", "Kenya": "केनिया", "Singapore": "सिंगापूर", "London": "लंडन", "New Jersey": "न्यू जर्सी",
                 "Kilosa": "किलोसा", "East Africa": "पूर्व आफ्रिका", "Glasgow": "ग्लासगो", "Schenectady": "स्केनेक्टडी",
                 "New York": "न्यू यॉर्क", "Washington D.C.": "वॉशिंग्टन डी.सी.", "California": "कॅलिफोर्निया", "Kulswamini": "कुलस्वामिनी"}


def text_mr(v):
    """A Marathi label with the English words it carries put into Marathi (digits too); None if some English is left."""
    if not v:
        return v
    for k in sorted(WORDS_MR_META, key=len, reverse=True):
        v = re.sub(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", WORDS_MR_META[k], v)
    v = MRN(v)
    return None if re.search(r"[A-Za-z]", v) else v


def meta_en(meta):
    """English versions of the descriptive fields of a घराणे, and Marathi ones free of English words, beside the originals."""
    out = {}
    if meta.get("region"):
        out["region_en"] = text_en(meta["region"])
        if text_mr(meta["region"]) and text_mr(meta["region"]) != meta["region"]:
            out["region_mr"] = text_mr(meta["region"])
    if meta.get("title_mr"):
        out["title_en"] = text_en(meta["title_mr"])
    for k in ("kuldev", "kuldevi", "places", "branches"):
        if meta.get(k) and all(isinstance(x, str) for x in meta[k]):
            out[k + "_en"] = [text_en(x) for x in meta[k]]
            m = [text_mr(x) or x for x in meta[k]]
            if m != meta[k]:
                out[k + "_mr"] = m
    return out


RULES = {("education", "mr"): education_mr, ("occupation", "mr"): occupation_mr, ("residence", "en"): residence_en}


# ---------- applying ----------

def load_json(f):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


_MACHINE = {}


def machine(field, lang):
    """source/translations/machine/<field>_<lang>.json, made by tools/machine_translate.py; used last."""
    if (field, lang) not in _MACHINE:
        _MACHINE[(field, lang)] = load_json(TR / "machine" / f"{field}_{lang}.json")
    return _MACHINE[(field, lang)]


def line_tr(x, lang, glossary):
    """One line of notes in lang: the glossary's, else the machine's, else the line itself when it is already in lang."""
    t = glossary.get("notes", {}).get(x, {}).get(lang) or machine("notes", lang).get(x)
    if t:
        return t
    deva = len(DEVA.findall(x)) / max(len(x), 1)
    return x if (lang == "en" and deva < .05) or (lang == "mr" and deva >= .5) else None


def apply(num, people, stats=None):
    """Add <field>_en / <field>_mr to each person of घराणे num, in place. Returns the number of values translated."""
    glossary = load_json(TR / "glossary.json")
    by_person = load_json(TR / "people" / f"{num}.json")
    n = 0
    for p in people:
        own = by_person.get(p.get("id"), {})
        if p.get("maiden_family_mr"):
            p["maiden_family_en"] = text_en(p["maiden_family_mr"])
        for f in FIELDS:
            v = p.get(f)
            if not v or not isinstance(v, str):
                continue
            for lang in ("en", "mr"):
                key = f"{f}_{lang}"
                t = own.get(key) or glossary.get(f, {}).get(v, {}).get(lang)
                if not t and (f, lang) in RULES:
                    t = RULES[(f, lang)](v)
                if not t:
                    t = machine(f, lang).get(v)
                if t and t != v:
                    p[key] = t
                    n += 1
                deva = len(DEVA.findall(v)) / len(v)
                if stats is not None and ((lang == "en" and deva) or (lang == "mr" and deva < .5)):  # count only values that need it
                    stats.setdefault(key, [0, 0])
                    stats[key][1] += 1
                    stats[key][0] += bool(t)
        for lang in ("en", "mr"):
            key = f"notes_{lang}"
            notes = p.get("notes")
            if notes and own.get(key) and len(own[key]) == len(notes):
                p[key] = own[key]
                n += 1
            elif notes and all(line_tr(x, lang, glossary) for x in notes):
                # every line has a translation (glossary, then machine) or is already in that language
                t = [line_tr(x, lang, glossary) for x in notes]
                if t != notes:
                    p[key] = t
                    n += 1
            if stats is not None and p.get("notes") and not all(line_tr(x, lang, {}) == x and not machine("notes", lang).get(x) for x in p["notes"]):
                stats.setdefault(key, [0, 0])
                stats[key][1] += 1
                stats[key][0] += bool(p.get(key))
    return n


if __name__ == "__main__":
    stats = {}
    for d in sorted((ROOT / "source" / "gharane").iterdir(), key=lambda x: int(x.name) if x.name.isdigit() else 0):
        f = d / "data.json"
        if f.exists():
            apply(d.name, json.loads(f.read_text(encoding="utf-8"))["people"], stats)
    for k, (done, tot) in sorted(stats.items()):
        print(f"{k:16} {done:6} of {tot:6}  ({100 * done // max(tot, 1)}%)")
