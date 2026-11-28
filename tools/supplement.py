"""Apply the book's पुरवणी (supplement, pages 1104 onward) to the families it updates.

Input: source/supplement/supplement.json, a list of entries:
  {"fam": "2", "page": "1105", "id": "g2-anil10",          # person to update (or "new": {...} to add one)
   "set": {...},                 # fields replaced (education, occupation, address, born, died, age, living ...)
   "notes": [...],               # notes appended, tagged with the supplement page
   "spouses": [...], "daughters": [...], "photos": [{"src": "photos/..", "caption": ".."}]}
The family's source data.json is not changed; build_site.py applies these entries to its output.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_F = ROOT / "source" / "supplement" / "supplement.json"
ENTRIES = json.loads(_F.read_text(encoding="utf-8")) if _F.exists() else []


def apply(num, people):
    by = {p["id"]: p for p in people}
    for e in ENTRIES:
        if e["fam"] != num:
            continue
        tag = f"पुरवणी, p. {e['page']}"
        if "new" in e:
            p = dict(e["new"])
            if p["id"] in by:
                raise SystemExit(f"supplement: {p['id']} already exists")
            par = by[p["parent"]]
            p.setdefault("gen", par["gen"] + 1)
            p.setdefault("vanshaval", par.get("vanshaval"))
            p.setdefault("gender", "M")
            p["page"] = tag
            people.append(p); by[p["id"]] = p
            pid = p["id"]
        else:
            pid = e["id"]
            if pid not in by:
                raise SystemExit(f"supplement: unknown id {pid} in घराणे {num}")
            p = by[pid]
            p["page"] = f"{p['page']}; {tag}" if p.get("page") else tag
        p.update(e.get("set", {}))
        if e.get("notes"):
            p["notes"] = (p.get("notes") or []) + [f"{n} ({tag})" for n in e["notes"]]
        if e.get("uncertain"):
            p["uncertain"] = (p.get("uncertain") or []) + e["uncertain"]
        if e.get("spouses"):
            p["spouses"] = (p.get("spouses") or []) + e["spouses"]
        if e.get("photos"):
            p["photos"] = (p.get("photos") or []) + e["photos"]
        n = sum(1 for q in people if q["id"].startswith(pid + "-s"))
        for d in e.get("daughters", []):
            n += 1
            q = dict(d, id=f"{pid}-s{n}", parent=pid, gen=p["gen"] + 1, vanshaval=p.get("vanshaval"), gender="F", source="text", page=tag)
            people.append(q); by[q["id"]] = q
    return people
