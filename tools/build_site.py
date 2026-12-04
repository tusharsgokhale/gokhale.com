#!/usr/bin/env python3
"""Build the gokhale.com family-tree data from the full source files.

    python3 tools/build_site.py                 # full mode (default): everything in the source files
    python3 tools/build_site.py --mode public   # hides addresses and exact birth dates of people who may be alive

Input:  source/gharane/<number>/data.json  (+ optional photos/ folder)
Output: data/gharane/<number>/data.json, data/gharane/<number>/photos/, data/index.json, data/search.json, data/map.json

Besides copying, the build:
  * fills in English transliterations, full names and children lists;
  * turns every wife, every daughter's husband, and their fathers into separate linked people
    (kind = spouse / husband / inlaw), so the site can show anyone's ancestors bottom-up;
  * links each child to a mother when the book makes it clear which wife that was.
Upload index.html, tree.html, map.html, articles.html, gallery.html, families/, articles/, sitemap.xml, robots.txt, assets/ and data/ to the web server. Do NOT upload source/ or tools/.
"""
import argparse, json, re, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from translit import tr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CUTOFF_YEAR = 1926
PRIVATE_FIELDS = ("address",)
DERIVED_NOTE = "Name worked out from the Marathi naming custom (a man's middle name is his father's first name). Not stated in the book."


def year(s):
    m = re.search(r"(1[6-9]\d\d|20\d\d)", str(s or ""))
    return int(m.group(1)) if m else None


def maybe_alive(rec):
    if not rec.get("living"):
        return False
    y = year(rec.get("born"))
    return y is None or y >= CUTOFF_YEAR


def redact(p):
    if maybe_alive(p):
        for f in PRIVATE_FIELDS:
            p.pop(f, None)
        if p.get("born"):
            y = year(p["born"])
            if y:
                p["born"] = str(y)
            else:
                p.pop("born")
    return p


def first(name):
    return name.split()[0] if name else None


def split_name_place(s):
    s = s.strip()
    if "," in s:
        a, b = s.split(",", 1)
        return a.strip(), b.strip()
    return s, None


def person_name_ok(n):
    return bool(n) and not n.startswith("(") and len(n.split()) >= 2 and not re.search(r"[A-Za-z]", n)


def expand(people, meta):
    sur_mr = meta.get("surname_mr", "गोखले")
    by = {p["id"]: p for p in people}
    kids = {}
    for p in people:
        if p.get("parent"):
            kids.setdefault(p["parent"], []).append(p["id"])
    extra = []

    def add(rec):
        rec = {k: v for k, v in rec.items() if v not in (None, "", [], False)}
        rec.setdefault("name_en", tr(rec["name_mr"]))
        extra.append(rec)
        by[rec["id"]] = rec
        return rec

    def derived_father(child_id, fullname):
        toks = fullname.split()
        if len(toks) < 3 or toks[0] in ("कै.", "न्या.", "डॉ.", "Dr."):
            return None
        fid = child_id + "~f"
        add({"id": fid, "kind": "inlaw", "gender": "M", "name_mr": f"{toks[1]} {toks[-1]}", "child_of": child_id,
             "derived": True, "notes": [DERIVED_NOTE]})
        return fid

    for p in people:
        p["children"] = sorted(kids.get(p["id"], []), key=lambda c: by[c]["gender"] == "F")
        if p["gender"] == "X":
            p.setdefault("name_en", meta.get("title_en") or f"Gokhale family no. {meta['number']}")
            continue
        p.setdefault("name_en", tr(p["name_mr"].replace(" (दत्तक गेले)", "")) + (" (adopted out)" if p["gender"] == "REF" else ""))
        if p.get("alias_mr"):
            p.setdefault("alias_en", tr(p["alias_mr"]))
        par = by.get(p.get("parent"))
        if p["gender"] in ("M", "F"):
            via_mother = bool(par) and par["gender"] == "F"  # a daughter's child: father and surname come from her husband
            fn = p.get("father_name_mr") or (first(par["name_mr"]) if par and par["gender"] != "X" and not via_mother else None)
            own = p["name_mr"].replace(" नाईक", "")
            p["father_mr"] = fn
            p["full_name_mr"] = " ".join(x for x in [own, fn, p.get("surname_mr", sur_mr)] if x)
            p["full_name_en"] = tr(p["full_name_mr"])
            if par and par["gender"] != "X" and not via_mother:
                p["father_id"] = par["id"]
        if p.get("photo"):  # legacy single-photo fields (घराणे 48)
            p.setdefault("photos", []).append({"src": p.pop("photo"), "caption": p.get("full_name_mr", "")})
        if p.get("spouse_photo"):
            p.setdefault("photos", []).append({"src": p.pop("spouse_photo"), "caption": p.pop("spouse_photo_caption", "")})

    for p in list(people):
        if p["gender"] not in ("M", "F"):
            continue
        sids = []
        for i, s in enumerate(p.pop("spouses", []) or [], 1):
            sid = f"{p['id']}~s{i}"
            rec = {"id": sid, "kind": "spouse", "gender": "F" if p["gender"] == "M" else "M", "spouse_of": p["id"],
                   "name_mr": s["name_mr"], "alias_mr": s.get("alias_mr"), "living": s.get("living"), "age": s.get("age"),
                   "education": s.get("education"), "died": s.get("died"), "notes": [s["note"]] if s.get("note") else None,
                   "gen": p.get("gen"), "vanshaval": p.get("vanshaval")}
            if not s["name_mr"].startswith("("):
                rec["full_name_mr"] = f"{s['name_mr']} {first(p['name_mr'])} {sur_mr}"
                rec["full_name_en"] = tr(rec["full_name_mr"])
            if s.get("alias_mr"):
                rec["alias_en"] = tr(s["alias_mr"])
            pm = s.get("parent_or_maiden") or ""
            if pm.startswith("father "):
                nm, place = split_name_place(pm[7:])
                rec["maiden_family_mr"] = pm[7:]
                if person_name_ok(nm):
                    fid = sid + "~f"
                    f = add({"id": fid, "kind": "inlaw", "gender": "M", "name_mr": nm, "residence": place, "child_of": sid})
                    gf = derived_father(fid, nm)
                    if gf:
                        f["father_id"] = gf
                    rec["father_id"] = fid
            elif pm.startswith("maiden name "):
                rec["maiden_family_mr"] = pm[12:]
            elif pm:
                rec["family_note"] = pm
            add(rec)
            sids.append(sid)
        if sids:
            p["spouse_ids"] = sids
        if p.get("husband"):
            nm, place = split_name_place(re.sub(r"\s*\(.*?\)", "", p["husband"]))
            if not nm:
                continue
            hid = p["id"] + "~h"
            rec = {"id": hid, "kind": "husband", "gender": "M", "spouse_of": p["id"], "name_mr": nm, "residence": place,
                   "gen": p.get("gen"), "vanshaval": p.get("vanshaval")}
            if person_name_ok(nm):
                rec["father_id"] = derived_father(hid, nm)
            add(rec)
            p["spouse_ids"] = [hid]

    for p in people:  # mothers
        par = by.get(p.get("parent"))
        if par and par["gender"] == "F" and p["gender"] in ("M", "F"):  # a daughter's child
            p["mother_id"] = par["id"]
            if par.get("spouse_ids"):
                p["father_id"] = par["spouse_ids"][0]
            continue
        if p["gender"] not in ("M", "F") or not par or par["gender"] != "M":
            continue
        wives = [by[s] for s in par.get("spouse_ids", [])]
        if len(wives) == 1:
            p["mother_id"] = wives[0]["id"]
        elif wives:
            me = first(p["name_mr"])
            hit = [w for w in wives if any(me in n for n in w.get("notes", []))]
            if len(hit) == 1:
                p["mother_id"] = hit[0]["id"]
    return people + extra


def validate(num, people):
    ids = [p["id"] for p in people]
    S = set(ids)
    errs = []
    if "root" not in S:
        errs.append("no 'root' record")
    if len(S) != len(ids):
        errs.append("duplicate ids")
    for p in people:
        for k in ("parent", "ref", "bio_parent", "father_id", "mother_id", "spouse_of", "child_of"):
            if p.get(k) and p[k] not in S:
                errs.append(f"{p['id']}: {k} {p[k]} missing")
        for c in p.get("children", []) + p.get("spouse_ids", []):
            if c not in S:
                errs.append(f"{p['id']}: link {c} missing")
        for k in ("id", "name_mr", "gender"):
            if k not in p:
                errs.append(f"{p.get('id')}: missing {k}")
    if errs:
        sys.exit(f"घराणे {num}: " + "; ".join(errs[:20]))


def main():
    import supplement, dates, details_i18n
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["public", "full"], default="full")
    a = ap.parse_args()
    out = ROOT / "data"
    keep = {n: (out / n).read_bytes() for n in ("india.geojson", "world.geojson") if (out / n).exists()}  # hand-made files, not built here
    if out.exists():
        shutil.rmtree(out)
    (out / "gharane").mkdir(parents=True)
    for n, b in keep.items():
        (out / n).write_bytes(b)
    index, search, gallery = [], [], []
    tr_count, tr_stats = 0, {}
    for src in sorted((ROOT / "source" / "gharane").iterdir(), key=lambda p: (len(p.name), p.name)):
        f = src / "data.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        meta = d["meta"]
        num = meta["number"]
        supplement.apply(num, d["people"])
        d["people"] = dates.scrub(d["people"])  # month and year only, never the day
        tr_count += details_i18n.apply(num, d["people"], tr_stats)  # English and Marathi beside the book's words
        tp = src / "tree_places.json"
        if tp.exists():
            places = json.loads(tp.read_text(encoding="utf-8"))
            byid = {p["id"]: p for p in d["people"]}
            bad = [i for i in places if i not in byid]
            if bad:
                sys.exit(f"{num}: tree_places.json names unknown ids {bad}")
            for i, pl in places.items():
                byid[i]["tree_place"] = pl
                byid[i]["tree_place_en"] = tr(pl)
        people = expand([dict(p) for p in d["people"]], meta)
        tr_count += details_i18n.apply(num, [p for p in people if p.get("kind")], tr_stats)  # spouses and in-laws made by expand()
        validate(num, people)
        if a.mode == "public":
            people = [redact(p) for p in people]
            meta = dict(meta, privacy="For privacy, exact birth dates and addresses of people who may still be alive are not shown.")
        for p in people:  # restored copies made by tools/restore_photos.py
            for f in p.get("photos", []):
                enh = Path(f["src"]).parent / "enhanced" / Path(f["src"]).name
                if (src / enh).is_file():
                    f["enhanced"] = enh.as_posix()
        if meta.get("intro"):  # reading-language versions of the family history beside the tree
            from build_articles import auto_en
            meta = dict(meta, intro_en=[auto_en(t) for t in meta["intro"]])
            if meta.get("intro_mr") and len(meta["intro_mr"]) != len(meta["intro"]):
                sys.exit(f"{num}: intro_mr has {len(meta['intro_mr'])} paragraphs, intro has {len(meta['intro'])}")
        dst = out / "gharane" / num
        dst.mkdir()
        (dst / "data.json").write_text(json.dumps({"meta": meta, "people": people}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        if (src / "photos").is_dir():
            shutil.copytree(src / "photos", dst / "photos")
        seen = set()
        for p in people:
            for f in p.get("photos", []):
                if f["src"] in seen:
                    continue
                seen.add(f["src"])
                gallery.append({"g": num, "id": p["id"], "n": p.get("full_name_mr") or p["name_mr"], "e": p.get("full_name_en") or p.get("name_en", ""),
                                "c": f.get("caption", ""), "s": f"data/gharane/{num}/{f['src']}"} | ({"r": f"data/gharane/{num}/{f['enhanced']}"} if f.get("enhanced") else {}))
        members = [p for p in people if p["gender"] in ("M", "F") and "kind" not in p]
        index.append({k: meta.get(k) for k in ("number", "number_mr", "village_mr", "village_en", "title_mr", "region", "source", "branches", "kuldev", "kuldevi", "places", "articles")}
                     | details_i18n.meta_en(meta) | {"people": len(members), "spouses": sum(1 for p in people if p.get("kind") in ("spouse", "husband")),
                        "generations": max(p.get("gen", 0) for p in members)})
        for p in people:
            if p["gender"] in ("REF", "X") or p.get("derived"):
                continue
            search.append([num, p["id"], p.get("full_name_mr") or p["name_mr"], p.get("full_name_en") or p.get("name_en", ""),
                           p.get("alias_mr", ""), p.get("gen", ""), 1 if p.get("living") else 0, p["gender"], p.get("kind", "")])
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    pp = ROOT / "source/articles/place-photos.json"   # photos of places (Velneshwar), shown first in the gallery
    if pp.exists():
        places = [{"g": "", "id": ""} | p for p in json.loads(pp.read_text(encoding="utf-8"))]
        for p in places:  # restored copy (tools/restore_photos.py --colour-only), served by build_articles
            rel = Path(p["s"]).relative_to("data/articles")
            enh = rel.parent / "enhanced" / (rel.stem + ".jpg")
            if (ROOT / "source/articles" / enh).is_file():
                p["r"] = f"data/articles/{enh.as_posix()}"
        gallery[:0] = places
    (out / "photos.json").write_text(json.dumps(gallery, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "search.json").write_text(json.dumps(search, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    import build_map
    build_map.main()
    import build_article_maps
    build_article_maps.main()
    import build_articles
    build_articles.main()
    import build_seo
    build_seo.main()
    print("person details translated: " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(tr_stats.items()) if v[0]))
    print(f"{a.mode} build: {len(index)} घराणी, {sum(g['people'] for g in index)} family members, {len(search)} searchable names -> {out}")


if __name__ == "__main__":
    main()
