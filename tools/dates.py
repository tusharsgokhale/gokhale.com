#!/usr/bin/env python3
"""Reduce full dates to month and year (privacy: no day of birth or death on the site).

  12-5-1966, 12/5/1966, 12.5.1966  -> May 1966
  12 May 1966, May 12, 1966        -> May 1966
  Paush shuddha 5, Shake 1785      -> Paush, Shake 1785   (a tithi's day number dropped when a year follows)
  ज्येष्ठ शु. 15 शके 1822          -> ज्येष्ठ शके 1822

month_year(text) does one string; scrub(obj) walks JSON, skipping ids and paths.
Run directly to rewrite source/ in place: python3 tools/dates.py"""
import json, re, sys
from pathlib import Path

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
MON = r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
DEV = str.maketrans("०१२३४५६७८९", "0123456789")
MR_MONTHS = "जानेवारी|फेब्रुवारी|मार्च|एप्रिल|मे|जून|जुलै|ऑगस्ट|सप्टेंबर|ऑक्टोबर|नोव्हेंबर|डिसेंबर"

def _full(mon):
    m = mon.rstrip(".")[:3].lower()
    for M in MONTHS:
        if M[:3].lower() == m:
            return M
    return mon

YEAR = r"(1[5-9]\d\d|20\d\d|[१][५-९][०-९][०-९]|२०[०-९][०-९])"
D = r"(?:[0-9०-९]{1,2}|[0-9०-९]?\?)"
NUM = re.compile(rf"(?<![\w/.-]){D}\s*[-/.|।]\s*([0-9०-९]{{1,2}})\s*[-/.|।]\s*{YEAR}(?![\w])")
D_MON_Y = re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{MON},?\s+(\d{{4}})\b", re.I)
MON_D_Y = re.compile(rf"\b{MON}\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I)
MR_D_MON = re.compile(rf"(?<![\w])[0-9०-९]{{1,2}}\s+({MR_MONTHS})(\s*,?\s*{YEAR})")
# a tithi: paksha word then the day number, when a year (Shake/शके/सन/1800s) follows within a short span
PAKSHA = r"(?:shuddha|shudha|sudi|vadya|vad|bahul|शुद्ध|वद्य|शु\.?॥?|व\.?॥?|वद\.?|सुद\.?|बहुल)"
TITHI = re.compile(rf"(\b|(?<=[ऀ-ॿ\s]))({PAKSHA})\s*[0-9०-९]{{1,2}}(?![0-9०-९])(?=[^.;\n]{{0,25}}?(?:shake|śake|शके|sh\.|सन|samvat|संवत|\b1[5-9]\d\d\b))", re.I)

def _num(m):
    mon = int(m.group(1).translate(DEV))
    y = m.group(2)
    return f"{MONTHS[mon - 1]} {y}" if 1 <= mon <= 12 else y

def month_year(s):
    if not isinstance(s, str) or not s:
        return s
    s = NUM.sub(_num, s)
    s = D_MON_Y.sub(lambda m: f"{_full(m.group(1))} {m.group(2)}", s)
    s = MON_D_Y.sub(lambda m: f"{_full(m.group(1))} {m.group(2)}", s)
    s = MR_D_MON.sub(lambda m: m.group(1) + m.group(2), s)
    s = TITHI.sub(lambda m: m.group(1) + m.group(2).rstrip(".॥ ") + "", s)
    s = re.sub(r"(shuddha|vadya|शुद्ध|वद्य)\s+,", r"\1,", s)
    s = re.sub(r"\b([Oo])n (" + "|".join(MONTHS) + r") (\d{4})\b", lambda m: ("In" if m.group(1) == "O" else "in") + f" {m.group(2)} {m.group(3)}", s)
    return s

SKIP = {"id", "parent", "src", "ref", "bio_parent", "img", "photo", "file", "href", "url"}

def scrub(o, key=None):
    if isinstance(o, dict):
        return {k: (v if k in SKIP else scrub(v, k)) for k, v in o.items()}
    if isinstance(o, list):
        return [scrub(v, key) for v in o]
    if isinstance(o, str):
        return month_year(o)
    return o

def main():
    root = Path(__file__).resolve().parent.parent
    n = 0
    files = list((root / "source/gharane").glob("*/data.json")) + [root / "source/supplement/supplement.json"]
    for f in files:
        if not f.exists():
            continue
        t = f.read_text()
        new = json.dumps(scrub(json.loads(t)), ensure_ascii=False, indent=1) + ("\n" if t.endswith("\n") else "")
        if new != t:
            f.write_text(new); n += 1
    for f in (root / "source/articles").rglob("*.md"):
        t = f.read_text()
        new = "\n".join(month_year(l) for l in t.split("\n"))
        if new != t:
            f.write_text(new); n += 1
    print(f"dates: {n} source files reduced to month and year")

if __name__ == "__main__":
    tests = [("12-5-1966", "May 1966"), ("born 2?-6-1954", "born June 1954"), ("1 December 1869", "December 1869"),
             ("June 11, 1964", "June 1964"), ("Paush shuddha 5, Shake 1785 (1863)", "Paush shuddha, Shake 1785 (1863)"),
             ("13-6-1900, चिपळूण (ज्येष्ठ शु. 15 शके 1822)", "June 1900, चिपळूण (ज्येष्ठ शु शके 1822)"),
             ("flat 3-4-526", "flat 3-4-526"), ("16/26-30", "16/26-30"), ("१२-५-१९६६", "May १९६६"), ("5 ऑक्टोबर 1972", "ऑक्टोबर 1972")]
    bad = [(a, month_year(a), b) for a, b in tests if month_year(a) != b]
    if "--test" in sys.argv or bad:
        for a, got, b in bad:
            print("FAIL", a, "->", got, "expected", b)
        if bad:
            sys.exit(1)
        print("ok")
    if "--test" not in sys.argv:
        main()
