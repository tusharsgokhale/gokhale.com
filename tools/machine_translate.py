#!/usr/bin/env python3
"""Machine translation for the person details nothing else covers yet.

Reads the built site (data/gharane/*/data.json, so run tools/build_site.py first), finds every value
of education, occupation, residence and every line of notes that has no translation in the other
language, and asks a language model for one. Results go to source/translations/machine/<field>_<lang>.json
as {"original text": "translation"}. tools/details_i18n.py uses them last, after the hand-checked
files, the glossary and the rules, so anything checked by hand always wins. To correct a machine
translation, put the right one in source/translations/glossary.json or people/<n>.json; do not edit
the machine files by hand, since a re-run only adds new values and keeps the old ones.

    python3 tools/machine_translate.py            # translate what is missing
    python3 tools/machine_translate.py --dry-run  # only count it

Needs an OpenAI API key in OPENAI_API_KEY (or a proxy that supplies one).
"""
import argparse, concurrent.futures as cf, json, os, re, sys, threading, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "source" / "translations" / "machine"
DEVA = re.compile(r"[ऀ-ॿ]")
MODEL = os.environ.get("MT_MODEL", "gpt-5.4")
BATCH = 40

GUIDE = {
    "mr": """You translate entries from the Gokhale Kulavruttanta, a 1978 Marathi genealogy of the Gokhale (Chitpavan Brahmin) families, into natural, formal Marathi in Devanagari, the way the book itself would phrase them.
- Keep people's names, place names and titles as they are usually written in Marathi (Pune -> पुणे, Mumbai -> मुंबई, B.A. -> बी.ए., Matric -> मॅट्रिक, S.S.C. -> एस.एस.सी.).
- Keep every number and year exactly; write digits as Devanagari numerals (१९४८). "Shake 1745" is the Shaka year: शके १७४५.
- Do not add or drop information, explanation or honorifics. Translate words already in Devanagari in brackets as they stand, without repeating them.
- Short field values (education, occupation) stay short: "Farming" -> "शेती", "Clerk, Railways" -> "कारकून, रेल्वे".""",
    "en": """You translate entries from the Gokhale Kulavruttanta, a 1978 Marathi genealogy of the Gokhale (Chitpavan Brahmin) families, into plain, natural English.
- Write people's names and place names in their usual English spelling (पुणे -> Pune, मुंबई -> Mumbai, वेळणेश्वर -> Velneshwar, गिरगाव -> Girgaon); do not translate the meaning of a name.
- Keep every number and year exactly, in Western digits. शके is the Shaka year: "शके १७४५" -> "Shake 1745 (1823)" only if the original gives the Common Era year too; otherwise "Shake 1745".
- Keep Marathi kinship and religious terms that have no good English word, in italics-free plain form with a short gloss only where the book's meaning would otherwise be lost (e.g. "inam (land grant)").
- Do not add or drop information. Short field values (education, occupation, residence) stay short: "शेती" -> "Farming", "दादर, मुंबई" -> "Dadar, Mumbai".""",
}


def collect():
    """{(field, lang): set(values)} for everything without a translation in the built data."""
    need = {}
    for f in sorted((ROOT / "data" / "gharane").glob("*/data.json")):
        for p in json.loads(f.read_text(encoding="utf-8"))["people"]:
            for k in ("education", "occupation", "residence", "address"):
                v = p.get(k)
                if not isinstance(v, str) or not v.strip():
                    continue
                deva = len(DEVA.findall(v)) / len(v)
                # mostly English values with a Marathi place name in them need both
                for lang in (["en"] if deva else []) + (["mr"] if deva < .5 else []):
                    if not p.get(f"{k}_{lang}"):
                        need.setdefault((k, lang), set()).add(v)
            for lang in ("en", "mr"):
                if p.get("notes") and not p.get(f"notes_{lang}"):
                    for x in p["notes"]:
                        # a line wholly in the target language needs nothing; mixed lines go to English when mostly Marathi
                        deva = len(DEVA.findall(x)) / max(len(x), 1)
                        if (lang == "mr" and deva < .5) or (lang == "en" and deva >= .05):
                            need.setdefault(("notes", lang), set()).add(x)
    return need


def ask(lang, field, items):
    body = {"model": MODEL, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": GUIDE[lang]},
                         {"role": "user", "content": f"Field: {field}. Translate each value. Reply with JSON "
                          '{"t": [...]} holding exactly one translation per input, in the same order.\n\n'
                          + json.dumps(items, ensure_ascii=False)}]}
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json",
                                  "Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "sk-proxy")})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                t = json.loads(json.loads(r.read())["choices"][0]["message"]["content"])["t"]
            if len(t) == len(items) and all(isinstance(x, str) and x.strip() for x in t):
                return t
            raise ValueError(f"got {len(t)} for {len(items)}")
        except Exception as e:  # noqa: BLE001
            print(f"  retry {attempt + 1} ({field} {lang}): {e}", file=sys.stderr)
            time.sleep(4 * (attempt + 1))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    need = collect()
    lock = threading.Lock()
    for (field, lang), vals in sorted(need.items()):
        f = OUT / f"{field}_{lang}.json"
        done = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        todo = sorted(v for v in vals if v not in done)
        print(f"{field}_{lang}: {len(todo)} to translate ({len(done)} already)")
        if a.dry_run or not todo:
            continue
        size = BATCH if field != "notes" else 20
        batches = [todo[i:i + size] for i in range(0, len(todo), size)]

        def run(b):
            t = ask(lang, field, b)
            if t:
                with lock:
                    done.update(zip(b, (x.strip() for x in t)))
                    f.write_text(json.dumps(dict(sorted(done.items())), ensure_ascii=False, indent=0), encoding="utf-8")
            return bool(t)
        with cf.ThreadPoolExecutor(a.workers) as ex:
            ok = sum(ex.map(run, batches))
        print(f"  {ok}/{len(batches)} batches done")


if __name__ == "__main__":
    main()
