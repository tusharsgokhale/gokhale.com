#!/usr/bin/env python3
"""Build data/map.json for map.html: an estimated lifetime and a place for every family member.

    python3 tools/build_map.py          # run after build_site.py (build_site.py calls it at the end)

Inputs
  data/gharane/<n>/data.json   the built family files (so tree_place and full names are already filled in)
  source/map/places.tsv        the gazetteer: every place we can put on the map, its coordinates and spellings
  source/map/families.tsv      each घराणे's home village, used for founders the book gives no place for

Outputs
  data/map.json                places, families and one compact row per person (see PEOPLE_COLUMNS)
  source/map/unresolved.tsv    place names found in the book that the gazetteer does not know yet (for review)

How a lifetime is estimated
  * A birth year comes from the book when it can: "born", or "age" (counted back from AGE_YEAR), or died minus died_age.
  * Everyone else gets a birth year interpolated through the tree: about GEN_YEARS after their father and before their
    children. People starred as living, and the generation number, act as weak anchors where a line has no dates at all.
  * A death year is the book's when given. People starred as living are alive at the end (1978). Others are given
    about LIFESPAN years, never past 1977.

How a place is chosen
  * The person's own place: the place printed under the 1978 chart, else the address, else "lived in" (residence),
    else the place in a note such as "came to पुणे", and for a married daughter her husband's town.
  * Without one, a person takes their father's place (the generation before), and a founder takes the घराणे's home.
  * A person with their own place is shown at their father's place until about age MOVE_AGE, and at their own after.
"""
import json, re, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN_YEARS = 30   # median father-to-child gap where the book gives both birth years is 33; 30 allows for eldest sons
AGE_YEAR = 1974      # the book's data were collected in the early 1970s; "age" is counted back from here
END_YEAR = 1978      # the book was printed in 1978: people starred as living are shown up to here
LIFESPAN = 62
MOVE_AGE = 20
PEOPLE_COLUMNS = ["family", "id", "name_en", "name_mr", "born", "born_from_book", "died", "child_place", "adult_place", "how", "living"]
HOW = {"book": 0, "note": 1, "inherited": 2, "home": 3}
DEVA_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
PREFIX = re.compile(r"^(मु\.\s*पो\.|मु\.|पो\.|post|ता\.|जि\.|district|now|then|both now in|at)\s+", re.I)


def load_places():
    places, alias, fam_alias = [], {}, {}
    for line in (ROOT / "source/map/places.tsv").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        f = line.split("\t")
        pid, en, mr, region, lat, lon, conf = f[:7]
        places.append({"id": pid, "en": en, "mr": mr, "region": region, "lat": float(lat), "lon": float(lon), "conf": conf})
        for a in [mr, en] + (f[7].split("|") if len(f) > 7 and f[7] else []):
            a = a.strip()
            if "@" in a:
                k, fam = a.rsplit("@", 1)
                fam_alias[(k, fam)] = pid
            elif a:
                if a in alias and alias[a] != pid:
                    sys.exit(f"places.tsv: '{a}' is listed for both {alias[a]} and {pid}")
                alias[a] = pid
    return places, alias, fam_alias


class Resolver:
    def __init__(self):
        self.places, self.alias, self.fam_alias = load_places()
        self.missed = Counter()
        self.missed_fams = defaultdict(set)

    def one(self, s, fam):
        """Look up a single place name; try a few clean-ups before giving up."""
        s = re.sub(r"\s+", " ", s.translate(DEVA_DIGITS)).strip(" .,;:-–")
        tries = [s]
        t = re.sub(r"[\d/]+$", "", s).strip(" .,-")
        tries.append(t)
        while PREFIX.match(t):
            t = PREFIX.sub("", t).strip()
            tries.append(t)
        base = re.sub(r"\s*\(.*?\)\s*", " ", t).strip(" ),")
        tries.append(base)
        if re.search(r"[ऀ-ॿ]", base):
            tries.append(re.sub(r"[A-Za-z][A-Za-z. ]*", "", base).strip(" .,"))
        tries += [x.strip() for x in re.findall(r"\((.*?)\)", t)]
        for x in tries:
            if (x, fam) in self.fam_alias:
                return self.fam_alias[(x, fam)]
            if x in self.alias:
                return self.alias[x]
        return None

    def text(self, s, fam, kind):
        """A free-text place, address or "A / B": return the first place we can resolve, scanning from the end
        for addresses (the town comes last) and from the start for chart places."""
        if not s:
            return None
        parts = [p for p in re.split(r"\s*/\s*|\s*;\s*", s) if p.strip()]
        for part in parts:
            bits = [b for b in part.split(",") if b.strip()]
            if kind == "address":
                bits = bits[::-1]
            for b in bits:
                pid = self.one(b, fam)
                if pid:
                    return pid
        key = re.sub(r"[\d०-९]+", "", (parts[0].split(",")[-1] if kind == "address" else parts[0].split(",")[0]) if parts else s).strip(" .,-")
        if key:
            self.missed[key] += 1
            self.missed_fams[key].add(fam)
        return None


NOTE_MOVE = re.compile(r"(?:came|moved|went|shifted|settled|migrated)[^.;]*?\b(?:to|at|in)\s+((?:the\s+\w+\s+(?:town|village)\s+of\s+)?[ऀ-ॿ][ऀ-ॿ\s]*)", re.I)


def note_place(p, R, fam):
    found = None
    for n in p.get("notes") or []:
        for m in NOTE_MOVE.finditer(n):
            name = m.group(1).split()
            for k in (2, 1):  # two-word names like देवाचे गोठणे first
                pid = R.one(" ".join(name[:k]), fam) if len(name) >= k else None
                if pid:
                    found = pid
                    break
    return found


def year(s):
    if s in (None, ""):
        return None
    s = str(s).translate(DEVA_DIGITS)
    m = re.search(r"\((1[5-9]\d\d)\)", s)
    if m:
        return int(m.group(1))
    m = re.search(r"(?:shake|शके)\s*(1[5-8]\d\d)", s, re.I)
    if m:
        return int(m.group(1)) + 78
    m = re.search(r"(1[5-9]\d\d|20[0-2]\d)", s)
    return int(m.group(1)) if m else None


def num(s):
    m = re.search(r"\d+", str(s or "").translate(DEVA_DIGITS))
    return int(m.group(0)) if m else None


def main():
    R = Resolver()
    pidx = {p["id"]: i for i, p in enumerate(R.places)}
    homes = {}
    for line in (ROOT / "source/map/families.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            fam, home = line.split("\t")[:2]
            if home == "-":
                continue
            pid = R.one(home, fam)
            if not pid:
                sys.exit(f"families.tsv: home '{home}' of घराणे {fam} is not in places.tsv")
            homes[fam] = pid

    fams, rows = {}, []
    for src in sorted((ROOT / "data/gharane").iterdir(), key=lambda p: int(p.name) if p.name.isdigit() else 0):
        d = json.loads((src / "data.json").read_text(encoding="utf-8"))
        meta, fam = d["meta"], d["meta"]["number"]
        fams[fam] = [meta.get("village_en", ""), meta.get("title_mr") or meta.get("village_mr", "")]
        if fam not in homes and fam != "34":
            print(f"warning: घराणे {fam} has no home in source/map/families.tsv; its founders will have no place", file=sys.stderr)
        all_by = {p["id"]: p for p in d["people"]}
        people = [p for p in d["people"] if p.get("gender") in ("M", "F") and "kind" not in p]
        by = {p["id"]: p for p in people}
        has_living_marks = any(p.get("living") for p in people)

        # ---- birth years ----
        hard = {}
        for p in people:
            y = year(p.get("born"))
            if y is None and p.get("age") and p.get("living") and num(p["age"]) is not None and num(p["age"]) < 110:
                y = AGE_YEAR - num(p["age"])
            if y is None and year(p.get("died")) and num(p.get("died_age")):
                y = year(p["died"]) - num(p["died_age"])
            if y is None and year(p.get("died")) and re.search(r"aged\s*(\d+)", str(p.get("died"))):
                y = year(p["died"]) - int(re.search(r"aged\s*(\d+)", str(p["died"])).group(1))
            if y and 1500 < y <= 2100:  # people added after the book (born after END_YEAR) keep their real year
                hard[p["id"]] = y
        kids = defaultdict(list)
        for p in people:
            if p.get("parent") in by:
                kids[p["parent"]].append(p["id"])
        living_known = [hard[i] for i in hard if by[i].get("living")]
        living_prior = statistics.median(living_known) if len(living_known) >= 5 else 1942
        maxgen = max((p.get("gen") or 0) for p in people) if people else 0
        prior = {}
        for p in people:
            if p.get("living"):
                prior[p["id"]] = living_prior
            elif p.get("gen") is not None:
                prior[p["id"]] = living_prior - (maxgen - p["gen"]) * GEN_YEARS
        est = dict(hard)
        for p in people:
            if p["id"] not in est and p["id"] in prior:
                est[p["id"]] = prior[p["id"]]
        for _ in range(60):
            for p in people:
                i = p["id"]
                if i in hard:
                    continue
                vals, w = [], 0.0
                if p.get("parent") in est:
                    vals.append(est[p["parent"]] + GEN_YEARS); w += 1
                for c in kids[i]:
                    if c in est:
                        vals.append(est[c] - GEN_YEARS); w += 1
                pw = 0.3 if p.get("living") else 0.05
                if i in prior:
                    vals.append(prior[i] * pw); w += pw
                if w:
                    est[i] = sum(vals) / w
        # ---- places ----
        own = {}
        for p in people:
            how, pid = "book", None
            for k, kind in (("tree_place", "chart"), ("address", "address"), ("residence", "chart")):
                if not pid and p.get(k):
                    pid = R.text(p[k], fam, kind)
            hb = re.sub(r"\(.*?\)", "", p.get("husband") or "")
            if not pid and p["gender"] == "F" and "," in hb:
                pid = R.text(hb.split(",", 1)[1], fam, "address")
            if not pid:
                pid = note_place(p, R, fam)
                how = "note"
            if pid:
                own[p["id"]] = (pid, how)
        adult = {}

        def adult_of(i):
            if i in adult:
                return adult[i]
            p = by[i]
            if i in own:
                adult[i] = own[i]
            elif p.get("parent") in by:
                pa = adult_of(p["parent"])
                adult[i] = (pa[0], "inherited" if pa[0] else "home")
            else:
                adult[i] = (homes.get(fam), "home")
            return adult[i]

        for p in people:
            i = p["id"]
            b = est.get(i)
            if b is None:
                continue
            b = round(b)
            dy = year(p.get("died"))
            living = bool(p.get("living")) or (not has_living_marks and b > 1915 and not dy) or (b > END_YEAR and not dy) or (p.get("after_book") and not dy)
            if dy and dy >= b:
                death = dy
            elif living:
                death = None
            else:
                death = min(b + LIFESPAN, END_YEAR - 1)
                if death < b:
                    death = b
            ap, how = adult_of(i)
            if p.get("parent") in by:
                cp = adult_of(p["parent"])[0]
            else:
                cp = ap
            name_en = p.get("full_name_en") or p.get("name_en") or ""
            name_mr = p.get("full_name_mr") or p.get("name_mr") or ""
            rows.append([fam, i, name_en, name_mr, b, 1 if i in hard else 0, death,
                         pidx[cp] if cp else -1, pidx[ap] if ap else -1, HOW[how], 1 if living else 0])

    # Write each person's estimated lifetime back into the built family file so tree.html can show it.
    est = defaultdict(dict)
    for r in rows:
        est[r[0]][r[1]] = (r[4], r[5], r[6], r[10])
    for src in (ROOT / "data/gharane").iterdir():
        f = src / "data.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        e = est.get(d["meta"]["number"], {})
        for p in d["people"]:
            if p["id"] in e:
                b, book, death, living = e[p["id"]]
                p["life"] = [b, death if not living else None, book]
        f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    used = sorted(({r[7] for r in rows} | {r[8] for r in rows}) - {-1})
    remap = {old: new for new, old in enumerate(used)}
    places_out = [[R.places[i][k] for k in ("id", "en", "mr", "region", "lat", "lon", "conf")] for i in used]
    for r in rows:
        r[7] = remap.get(r[7], -1)
        r[8] = remap.get(r[8], -1)
    out = {"note": "Generated by tools/build_map.py. Lifetimes are estimates; see map.html for how they are worked out.",
           "params": {"gen_years": GEN_YEARS, "end_year": END_YEAR, "move_age": MOVE_AGE, "lifespan": LIFESPAN},
           "place_columns": ["id", "en", "mr", "region", "lat", "lon", "conf"], "places": places_out,
           "families": fams, "people_columns": PEOPLE_COLUMNS, "people": rows}
    (ROOT / "data/map.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    with (ROOT / "source/map/unresolved.tsv").open("w", encoding="utf-8") as f:
        f.write("# Place names in the book that are not in places.tsv yet. People with these places take their father's place instead.\n# times\tname\tघराणी\n")
        for k, n in R.missed.most_common():
            f.write(f"{n}\t{k}\t{','.join(sorted(R.missed_fams[k], key=int))}\n")
    hows = Counter(r[9] for r in rows)
    print(f"map: {len(rows)} people, {len(places_out)} places; own place from the book {hows[0]}, from a note {hows[1]}, "
          f"inherited {hows[2]}, home village {hows[3]}; {sum(R.missed.values())} unresolved place mentions -> data/map.json")


if __name__ == "__main__":
    main()
