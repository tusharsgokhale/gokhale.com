#!/usr/bin/env python3
"""Search-engine side of the site. Run after build_site.py (build_site.py calls it at the end).

The interactive pages (tree.html#48, articles.html#slug) are read by JavaScript from data/, and search
engines do not index #-addresses. This script writes plain HTML copies that they can read:

  families/index.html            every घराणे, with village, region and counts
  families/<n>/index.html        one घराणे: history, कुलदेव, photos and the names, generation by generation
  articles/<slug>/index.html     each article as a plain page
  sitemap.xml, robots.txt

and keeps the <head> of the hand-written pages (index, tree, map, articles, gallery) up to date between
<!-- seo --> and <!-- /seo --> markers: canonical URL, Open Graph / Twitter card and structured data.

Privacy: the name pages show names, spouses' names and years of birth and death only. Addresses,
exact dates, education and work stay in the interactive tree. NAMES decides who is listed:
  "all"   everyone (Tushar's choice, 28 Nov 2026)
  "past"  leave out people starred ★ (living when the book was compiled), people born 1926 or later,
          and anyone below a starred person who has no recorded death
  "none"  no names at all, only each family's summary
"""
from urllib.parse import quote
import html, json, re, shutil, subprocess
from datetime import date
from pathlib import Path

NAMES = "all"
SITE = "https://www.gokhale.com/"
SITE_NAME = "Gokhale Kulavruttanta · गोखले कुलवृत्तान्त"
OG_IMAGE = SITE + "assets/og-image.jpg"

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
MRN = lambda n: str(n).translate(str.maketrans("0123456789", "०१२३४५६७८९"))
DEVA = re.compile(r"[ऀ-ॿ]")


def year(v):
    m = re.search(r"\b(1[5-9]\d\d|20[0-2]\d)\b", str(v or ""))
    return m.group(1) if m else ""


def mr(s, tag="span"):
    """Wrap Marathi text so browsers and screen readers know its language."""
    return f'<{tag} lang="mr">{E(s)}</{tag}>' if s and DEVA.search(str(s)) else E(s)


def clip(s, n=158):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0].rstrip(",;:·") + "…"


def git_date(*paths):
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", *map(str, paths)], cwd=ROOT,
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return out or None
    except Exception:
        return None


def head(title, desc, path, *, og_type="website", image=OG_IMAGE, jsonld=None, lang_alt=True):
    url = SITE + path
    t = [f'<link rel="canonical" href="{E(url)}">',
         '<link rel="icon" href="/favicon.ico" sizes="32x32">',
         '<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">',
         '<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">',
         '<link rel="manifest" href="/site.webmanifest">',
         '<meta name="theme-color" content="#1769aa">',
         f'<meta property="og:site_name" content="{E(SITE_NAME)}">',
         f'<meta property="og:type" content="{og_type}">',
         f'<meta property="og:title" content="{E(title)}">',
         f'<meta property="og:description" content="{E(desc)}">',
         f'<meta property="og:url" content="{E(url)}">',
         f'<meta property="og:image" content="{E(image)}">',
         '<meta property="og:locale" content="en_IN"><meta property="og:locale:alternate" content="mr_IN">',
         '<meta name="twitter:card" content="summary_large_image">',
         f'<meta name="twitter:title" content="{E(title)}">',
         f'<meta name="twitter:description" content="{E(desc)}">',
         f'<meta name="twitter:image" content="{E(image)}">']
    for j in jsonld or []:
        t.append('<script type="application/ld+json">' + json.dumps(j, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    return "\n".join(t)


def crumbs(*items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}


BOOK = {"@type": "Book", "name": "गोखले कुलवृत्तान्त (Gokhale Kulavruttanta)", "datePublished": "1978", "inLanguage": "mr"}
PUBLISHER = {"@type": "Organization", "name": "Gokhale Kulavruttanta digital edition", "url": SITE}
BASE_KEYWORDS = ["Gokhale genealogy", "Gokhale family tree", "गोखले वंशावळ", "गोखले कुलवृत्तान्त", "Gokhale Kulavruttanta",
                 "Chitpavan genealogy", "Konkanastha Brahmin family history", "Marathi genealogy"]

CSS = """:root{color-scheme:light dark;--bg:light-dark(#f6faff,#0c1622);--paper:light-dark(#fff,#132131);--ink:light-dark(#14213d,#e6eef8);--mute:light-dark(#5a6b80,#9fb2c8);--green:light-dark(#1769aa,#6cb8ff);--line:light-dark(#c9d8ea,#33506e);--gold:light-dark(#d08a00,#f5c451);--band:light-dark(#1769aa,#0f3d66);--soft:light-dark(#eaf3fc,#1a2c40)}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.65 Mukta,system-ui,sans-serif;overflow-x:clip}
[lang=mr],.mr{font-family:"Tiro Devanagari Marathi",Mukta,serif}
header{background:var(--band);color:#fff;padding:16px max(5vw,16px)}
header .in{max-width:1100px;margin:0 auto;display:flex;flex-wrap:wrap;gap:6px 22px;align-items:baseline;justify-content:space-between}
header a{color:#d6e8fa;text-decoration:none;font-weight:600}header .brand{color:#fff;font:400 22px "Tiro Devanagari Marathi",serif}
header nav a{margin-left:18px}@media (max-width:640px){header nav a{margin:0 14px 0 0}}
main{max-width:1100px;margin:0 auto;padding:28px max(5vw,16px) 56px}
nav.bc{font-size:15px;color:var(--mute);margin-bottom:10px}nav.bc a{color:var(--green)}
h1{font:400 clamp(30px,4.6vw,46px)/1.15 "Tiro Devanagari Marathi",serif;color:var(--green);margin:0 0 6px;text-wrap:balance}
h1 small{display:block;font:600 clamp(17px,2vw,21px)/1.3 Mukta,sans-serif;color:var(--ink);margin-top:6px}
h2{font:400 26px/1.25 "Tiro Devanagari Marathi",serif;color:var(--green);margin:36px 0 10px}
h3{font-size:19px;margin:24px 0 8px}
a{color:var(--green)}a:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.btn{display:inline-block;background:var(--green);color:light-dark(#fff,#0c1622);text-decoration:none;font-weight:700;padding:11px 18px;border-radius:10px;margin:8px 8px 8px 0}
@media (prefers-color-scheme:dark){.btn{color:#0c1622}}
.facts{display:grid;grid-template-columns:max-content 1fr;gap:4px 18px;background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin:18px 0}
.facts dt{color:var(--mute);font-weight:600}.facts dd{margin:0}
@media (max-width:560px){.facts{grid-template-columns:1fr}.facts dd{margin-bottom:6px}}
.tree ul{list-style:none;margin:0;padding-left:20px;border-left:1px solid var(--line)}
.tree>ul{padding-left:0;border:0}.tree{overflow-wrap:anywhere}
@media (max-width:640px){.tree ul{padding-left:9px}}
.tree li{margin:2px 0}.tree .g{color:var(--mute);font-size:14px}.tree .y,.tree .sp{color:var(--mute);font-size:15px}
.tree a{text-decoration:none}.tree a:hover{text-decoration:underline}
.photos{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,170px),1fr));gap:14px}
.photos figure{margin:0}.photos img{width:100%;aspect-ratio:3/4;object-fit:cover;object-position:50% 25%;border-radius:8px;display:block;background:var(--soft)}
.photos figcaption{font-size:14px;color:var(--mute);margin-top:4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:12px;padding:0;list-style:none}
.grid a{display:block;background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:14px 16px;text-decoration:none;color:inherit;height:100%}
.grid a:hover{border-color:var(--green)}.grid b{display:block;font:400 22px "Tiro Devanagari Marathi",serif;color:var(--green)}.grid span{color:var(--mute);font-size:15px}
article{max-width:760px}article figure{margin:22px 0;max-width:360px}article img{max-width:100%;border-radius:8px;display:block}
figcaption{font-size:15px;color:var(--mute)}.restored{display:inline-block;font-size:13px;font-family:Mukta,system-ui,sans-serif}blockquote{margin:16px 0;padding:10px 18px;border-left:4px solid var(--gold);background:var(--soft);border-radius:0 8px 8px 0}
.tw{overflow-x:auto}table{border-collapse:collapse;font-size:16px;width:100%}th,td{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}
.note{color:var(--mute);font-size:15px}
.newtag{display:inline-block;vertical-align:middle;font:700 14px/1 Mukta,sans-serif;letter-spacing:.06em;text-transform:uppercase;padding:4px 9px 3px;border-radius:999px;background:#c0392b;color:#fff;margin-left:12px;position:relative;top:-.3em}
ul.cols{columns:3 300px;column-gap:28px;padding-left:18px}ul.cols li{break-inside:avoid}
footer{color:var(--mute);font-size:14px;line-height:1.6;padding:0 max(5vw,16px) 40px;margin:24px auto 0;max-width:1100px}footer .fl{display:flex;flex-wrap:wrap;gap:10px 28px;padding:18px 0 12px;border-top:1px solid var(--line);margin:0}footer .fl a{color:var(--green);font-weight:600;text-decoration:none}footer .fl a:hover{text-decoration:underline}footer p{margin:0 0 6px}footer p a{color:var(--green)}"""


def page(path, title, desc, body, *, lang="en", og_type="website", jsonld=None, image=OG_IMAGE, extra="", keywords=None):
    up = "../" * path.count("/")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="keywords" content="{E(", ".join(keywords or BASE_KEYWORDS))}">
{head(title, desc, path, og_type=og_type, jsonld=jsonld, image=image)}{chr(10) + extra if extra else ""}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Tiro+Devanagari+Marathi&family=Mukta:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/pages.css">
</head>
<body>
<header><div class="in"><a class="brand" href="{up}index.html">Gokhale Kulavruttanta · <span lang="mr">गोखले कुलवृत्तान्त</span></a>
<nav aria-label="Site"><a href="{up}families/">घराणी · Families</a><a href="{up}places/">ठिकाणे · Places</a><a href="{up}map.html">नकाशा · Map</a><a href="{up}articles.html">लेख · Articles</a><a href="{up}gallery.html">छायाचित्रे · Photos</a><a href="{up}articles.html#why-this-site">परिचय · About</a></nav></div></header>
<main>
{body}
</main>
<footer><nav class="fl" aria-label="Site information"><a href="{up}articles.html#why-this-site">परिचय · About</a><a href="{up}feedback.html">अभिप्राय · Feedback</a><a href="{up}join.html">सहभागी व्हा · Get involved</a><a href="{up}correct.html?page={quote(path)}">दुरुस्ती सुचवा · Suggest a correction</a></nav><p>Source: <i>Gokhale Kulavruttanta</i> (1978), digital edition.</p></footer>
</body>
</html>
"""


# ---------- families ----------

def hidden_ids(people):
    """Ids left off the name pages under NAMES="past"."""
    if NAMES == "all":
        return set()
    if NAMES == "none":
        return {p["id"] for p in people}
    by = {p["id"]: p for p in people}
    out = set()
    for p in people:
        if p.get("living") or (year(p.get("born")) and int(year(p.get("born"))) >= 1926):
            out.add(p["id"]); continue
        if year(p.get("died")):
            continue
        q = by.get(p.get("parent") or p.get("spouse_of"))
        while q:
            if q.get("living"):
                out.add(p["id"]); break
            q = by.get(q.get("parent"))
    return out


def years(p):
    b, d = year(p.get("born")), year(p.get("died"))
    if b and d:
        return f"{b}–{d}"
    if b:
        return f"b. {b}"
    if d:
        return f"d. {d}"
    return ""


def family(g, d, up, places=None):
    num, meta, people = g["number"], d["meta"], d["people"]
    by = {p["id"]: p for p in people}
    hide = hidden_ids(people)
    spouses = {}
    for p in people:
        if p.get("kind") in ("spouse", "husband") and p.get("spouse_of") and p["id"] not in hide:
            spouses.setdefault(p["spouse_of"], []).append(p)
    tree_url = f"{up}tree.html#{num}"

    def person(p):
        nm = p.get("full_name_mr") or p["name_mr"]
        en = p.get("full_name_en") or p.get("name_en", "")
        s = f'<a href="{tree_url}:{E(p["id"])}" lang="mr">{E(nm)}</a>'
        if en:
            s += f" · {E(en)}"
        if p.get("alias_mr"):
            s += f' (<span lang="mr">{E(p["alias_mr"])}</span>{" · " + E(p["alias_en"]) if p.get("alias_en") else ""})'
        y = years(p)
        if y:
            s += f' <span class="y">{y}</span>'
        sp = spouses.get(p["id"], [])
        if sp:
            s += ' <span class="sp">· ' + ("married " if p["gender"] == "M" else "husband ") + ", ".join(
                f'<span lang="mr">{E(x.get("full_name_mr") or x["name_mr"])}</span>' for x in sp) + "</span>"
        return s

    def walk(pid, depth=0):
        kids = [by[c] for c in by[pid].get("children", []) if c in by]
        items = []
        for k in kids:
            if k["gender"] not in ("M", "F") or k.get("kind") or k["id"] in hide:
                continue
            items.append(f'<li>{person(k)}{walk(k["id"], depth + 1)}</li>')
        return f"<ul>{''.join(items)}</ul>" if items else ""

    roots = [p for p in people if p["gender"] == "X"] or [p for p in people if not p.get("parent") and not p.get("kind")]
    tree = "".join(walk(r["id"]) for r in roots)
    members = [p for p in people if p["gender"] in ("M", "F") and not p.get("kind")]
    shown = [p for p in members if p["id"] not in hide]

    village_en = meta.get("village_en") or ""
    title_mr = meta.get("title_mr") or meta.get("village_mr", "")
    title = f"Gokhale genealogy, {village_en or title_mr} (घराणे {num}) · गोखले वंशावळ, {title_mr}"
    fp = (places or {}).get(num, [])
    top = [P["en"] for P, _ in fp[:4]]
    desc = clip(f"Gokhale genealogy (वंशावळ) of {village_en or meta.get('village_mr', '')}"
                + (f" ({meta['region']})" if meta.get("region") else "")
                + f", घराणे {num} of the 1978 Gokhale Kulavruttanta: family tree of {len(members)} people in {g['generations']} generations"
                + (f", in {', '.join(top[:-1])} and {top[-1]}" if len(top) > 1 else f", in {top[0]}" if top else "") + ".", 200)
    keywords = ["Gokhale genealogy", f"Gokhale genealogy {village_en}" if village_en else "", f"Gokhale family tree {village_en}" if village_en else "",
                f"गोखले वंशावळ {meta.get('village_mr', '')}", f"Gokhale घराणे {num}", "Gokhale Kulavruttanta"] + \
               [f"Gokhale {P['en']}" for P, _ in fp[:12]]
    keywords = [k for k in dict.fromkeys(keywords) if k]

    facts = [("घराणे", f"{MRN(num)} ({num})"), ("Village · गाव", f"{mr(meta.get('village_mr', ''))}{' · ' + E(village_en) if village_en else ''}")]
    if meta.get("region"): facts.append(("Region", mr(meta["region"])))
    for k, lab in (("kuldev", "कुलदेव"), ("kuldevi", "कुलदेवी"), ("branches", "Branches · शाखा"), ("places", "Places · ठिकाणे")):
        if meta.get(k): facts.append((lab, mr(", ".join(x if isinstance(x, str) else " ".join(v for v in (x.get("label_mr"), x.get("label_en")) if v) for x in meta[k]))))
    facts.append(("People", f"{len(members)} in {g['generations']} generations" + (f", plus {g['spouses']} spouses" if g.get("spouses") else "")))
    if meta.get("source"): facts.append(("Source", E(meta["source"])))

    body = [f'<nav class="bc" aria-label="Breadcrumb"><a href="{up}index.html">Home</a> › <a href="{up}families/">घराणी · Families</a> › घराणे {E(num)}</nav>',
            f'<h1><span lang="mr">गोखले घराणे क्र. {MRN(num)}, {E(title_mr)}</span><small>Gokhale family no. {E(num)}{", " + E(village_en) if village_en else ""}</small></h1>',
            f'<p><a class="btn" href="{tree_url}">Open the interactive family tree →</a></p>',
            '<dl class="facts">' + "".join(f"<dt>{mr(a) if DEVA.search(a) and '·' not in a else E(a)}</dt><dd>{b}</dd>" for a, b in facts) + "</dl>"]
    if fp:
        body.append("<h2>Places in this genealogy · ठिकाणे</h2>"
                    f"<p>Where the Gokhales of {E(village_en or meta.get('village_mr', ''))} lived, from the addresses and notes in the book "
                    "(the number of family members recorded at each place; ⌂ marks the home village):</p><p>"
                    + ", ".join(f'<a href="{up}places/{E(P["id"])}/">{E(P["en"])} <span lang="mr">{E(P["mr"])}</span></a>'
                                + (" ⌂" if n is None else f" ({n})") for P, n in fp) + "</p>")
    if meta.get("intro"):
        body.append("<h2>History · इतिहास</h2>" + "".join(f"<p>{E(x)}</p>" for x in meta["intro"]))
    if g.get("articles"):
        body.append("<p>Read more: " + ", ".join(f'<a href="{up}articles/{E(a["slug"])}/">{mr(a["title"])}</a>' for a in g["articles"]) + "</p>")
    photos = []
    for p in people:
        if p["id"] in hide:
            continue
        for f in p.get("photos", []):
            src = f"{up}data/gharane/{num}/{f.get('enhanced') or f['src']}"
            cap = f.get("caption") or p.get("full_name_mr") or p["name_mr"]
            alt = cap + (f" ({p.get('full_name_en')})" if p.get("full_name_en") and cap == (p.get("full_name_mr") or "") else "")
            photos.append(f'<figure><a href="{tree_url}:{E(p["id"])}"><img src="{E(src)}" alt="{E(alt)}" loading="lazy"></a><figcaption lang="mr">{E(cap)}</figcaption></figure>')
    if photos:
        body.append(f'<h2>Photographs · छायाचित्रे</h2><div class="photos">{"".join(photos)}</div>')
    if NAMES != "none":
        body.append('<h2>Names, generation by generation · वंशावळ</h2>'
                    '<p class="note">Each name opens that person in the interactive tree, which also has the ancestor chart, '
                    'in-laws, notes and everything the book records. Years are as printed.'
                    + (f" {len(members) - len(shown)} people who may still be alive are listed only in the interactive tree." if len(shown) < len(members) else "")
                    + f'</p><div class="tree">{tree}</div>')
    jsonld = [crumbs(("Home", ""), ("Families", "families/"), (f"घराणे {num}", f"families/{num}/")),
              {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc,
               "url": f"{SITE}families/{num}/", "inLanguage": ["en", "mr"], "isBasedOn": BOOK, "publisher": PUBLISHER,
               "keywords": ", ".join(keywords),
               "about": [{"@type": "Place", "name": f"{meta.get('village_mr', '')} ({village_en})" if village_en else meta.get("village_mr", "")}]
                        + [place_ld(P) for P, _ in fp[:20]]}]
    return title, desc, "\n".join(body), jsonld, keywords


def families_index(index):
    total = sum(g["people"] for g in index)
    items = "".join(
        f'<li><a href="{E(g["number"])}/"><span>घराणे {MRN(g["number"])} · {E(g["number"])}</span><b>{E(g.get("title_mr") or g["village_mr"])}</b>'
        f'<span>{E(g.get("village_en") or "")}{" · " + mr(g["region"]) if g.get("region") else ""}</span><span>{g["people"]} people · {g["generations"]} generations</span></a></li>'
        for g in index)
    title = "Gokhale genealogy: all Gokhale families (घराणी) and their family trees · गोखले वंशावळ"
    desc = clip(f"All {len(index)} Gokhale families (घराणी) of the 1978 Gokhale Kulavruttanta, by village, with family trees of {total:,} people from the Konkan to Pune, Mumbai and beyond.")
    body = (f'<nav class="bc" aria-label="Breadcrumb"><a href="../index.html">Home</a> › घराणी</nav>'
            f'<h1><span lang="mr">गोखले घराणी</span><small>All {len(index)} Gokhale families and their family trees</small></h1>'
            f'<p>The <i>Gokhale Kulavruttanta</i> (1978) records the Gokhale kul family by family, each घराणे named after the village it came from. '
            f'Together they hold {total:,} people. Each page below has the family\'s history, कुलदेव and कुलदेवी, photographs and every name, '
            f'and opens the interactive tree. You can also <a href="../index.html">search any name</a> from the home page, '
            f'or find families by <a href="../places/">village and town</a>.</p>'
            f'<ul class="grid">{items}</ul>')
    jsonld = [crumbs(("Home", ""), ("Families", "families/")),
              {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": SITE + "families/", "isBasedOn": BOOK,
               "hasPart": [{"@type": "CollectionPage", "url": f"{SITE}families/{g['number']}/", "name": f"घराणे {g['number']}, {g.get('village_en') or g['village_mr']}"} for g in index]}]
    return title, desc, body, jsonld



# ---------- places ----------

REGION = {"konkan": "Konkan", "mumbai": "Mumbai and Thane", "west": "Western Maharashtra", "mh": "Rest of Maharashtra",
          "karnataka": "Karnataka", "goa": "Goa", "mp": "Madhya Pradesh and Chhattisgarh", "gujarat": "Gujarat",
          "india": "Elsewhere in India", "abroad": "Abroad"}


def load_places(index):
    """Places from data/map.json, with each one's district (from the section headings in source/map/places.tsv),
    its home families, and the family members the book records there (from an address or a note, not estimated)."""
    m = json.loads((DATA / "map.json").read_text(encoding="utf-8"))
    district, sec = {}, None
    for line in (ROOT / "source/map/places.tsv").read_text(encoding="utf-8").splitlines():
        h = re.match(r"#\s*---\s*(.*?)\s*---", line)
        if h:
            sec = None if h.group(1).startswith("added") else ", ".join(reversed(h.group(1).split(": ")))
        elif line.strip() and not line.startswith("#"):
            district[line.split("\t")[0]] = sec
    cols = m["place_columns"]
    PL = []
    for r in m["places"]:
        P = dict(zip(cols, r))
        P["area"] = district.get(P["id"]) or REGION.get(P["region"], "")
        P["home"], P["fams"], P["people"] = [], {}, []
        PL.append(P)
    byid = {P["id"]: P for P in PL}
    sys_path = str(Path(__file__).parent)
    import sys
    if sys_path not in sys.path:
        sys.path.insert(0, sys_path)
    import build_map
    R = build_map.Resolver()
    for line in (ROOT / "source/map/families.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            fam, home = line.split("\t")[:2]
            pid = home != "-" and R.one(home, fam)
            if pid in byid:
                byid[pid]["home"].append(fam)
    pc = m["people_columns"]
    for r in m["people"]:
        q = dict(zip(pc, r))
        if q["how"] not in (0, 1):
            continue
        for k in {q["child_place"], q["adult_place"]}:
            if isinstance(k, int) and 0 <= k < len(PL):
                P = PL[k]
                P["fams"][q["family"]] = P["fams"].get(q["family"], 0) + 1
                P["people"].append(q)
    known = {g["number"] for g in index}
    fam_places = {}
    for P in PL:
        P["home"] = [f for f in P["home"] if f in known]
        P["fams"] = {f: n for f, n in P["fams"].items() if f in known}
        for f in P["home"]:
            fam_places.setdefault(f, []).append((P, None))
        for f, n in P["fams"].items():
            if f not in P["home"]:
                fam_places.setdefault(f, []).append((P, n))
    for f in fam_places:
        fam_places[f].sort(key=lambda x: (x[1] is not None, -(x[1] or 0), x[0]["en"]))
    return [P for P in PL if P["home"] or P["fams"]], fam_places


def place_ld(P):
    d = {"@type": "Place", "name": f'{P["en"]} ({P["mr"]})', "url": f'{SITE}places/{P["id"]}/'}
    if P.get("conf") in ("h", "m"):
        d["geo"] = {"@type": "GeoCoordinates", "latitude": P["lat"], "longitude": P["lon"]}
    if P["area"]:
        d["containedInPlace"] = {"@type": "Place", "name": f'{P["area"]}, India' if P["region"] != "abroad" else P["area"]}
    return d


def place_page(P, gi):
    up = "../../"
    n = len(P["people"])
    fl = lambda f: f'<a href="{up}families/{E(f)}/">घराणे {MRN(f)}, <span lang="mr">{E(gi[f].get("title_mr") or gi[f]["village_mr"])}</span>{" · " + E(gi[f]["village_en"]) if gi[f].get("village_en") else ""}</a>'
    where = P["area"] + (", India" if P["region"] not in ("abroad", "india") else "")
    title = f'Gokhale genealogy in {P["en"]} · {P["mr"]} येथील गोखले' + (f' · {P["area"]}' if P["area"] else "")
    bits = []
    if P["home"]:
        bits.append(f'the home village of {len(P["home"])} Gokhale {"family" if len(P["home"]) == 1 else "families"}'
                    + (f' (घराणे {", ".join(P["home"])})' if len(P["home"]) <= 4 else ""))
    if n:
        bits.append(f'{n} family members from {len(P["fams"])} {"family" if len(P["fams"]) == 1 else "families"} are recorded there')
    desc = clip(f'Gokhale genealogy in {P["en"]} ({P["mr"]}), {where}: ' + " and ".join(bits) + " in the 1978 Gokhale Kulavruttanta, with their family trees.", 200)
    body = [f'<nav class="bc" aria-label="Breadcrumb"><a href="{up}index.html">Home</a> › <a href="{up}places/">ठिकाणे · Places</a> › {E(P["en"])}</nav>',
            f'<h1>Gokhale genealogy in {E(P["en"])}<small><span lang="mr">{E(P["mr"])} येथील गोखले घराणी</span> · {E(where)}</small></h1>',
            f'<p>In the <i>Gokhale Kulavruttanta</i> (1978), {E(P["en"])} (<span lang="mr">{E(P["mr"])}</span>) is ' + " and ".join(bits) + "."
            + (" Its position on the map is a best guess and may be corrected." if P.get("conf") == "l" else "")
            + f' <a href="{up}map.html">See it on the map →</a></p>']
    if P["home"]:
        body.append("<h2>Home village of · मूळ गाव</h2><ul>" + "".join(f"<li>{fl(f)}</li>" for f in P["home"]) + "</ul>")
    others = sorted(P["fams"].items(), key=lambda x: (-x[1], x[0]))
    if others:
        body.append("<h2>Families with members here · येथे राहिलेली घराणी</h2><ul>"
                    + "".join(f"<li>{fl(f)}: {k} {'person' if k == 1 else 'people'}</li>" for f, k in others) + "</ul>")
    if P["people"] and NAMES == "all":
        ppl = sorted(P["people"], key=lambda q: (int(q["family"]) if q["family"].isdigit() else 999, q["born"] or 0))
        body.append("<h2>People recorded here · व्यक्ती</h2><p class=\"note\">Each name opens the person in their family tree.</p><ul class=\"cols\">"
                    + "".join(f'<li><a href="{up}tree.html#{E(q["family"])}:{E(q["id"])}" lang="mr">{E(q["name_mr"])}</a> · {E(q["name_en"])} <span class="note">घराणे {E(q["family"])}</span></li>' for q in ppl)
                    + "</ul>")
    keywords = [f'Gokhale genealogy {P["en"]}', f'Gokhale {P["en"]}', f'Gokhale family {P["en"]}', f'{P["mr"]} गोखले', f'गोखले वंशावळ {P["mr"]}',
                "Gokhale genealogy", "Gokhale family tree"] + ([f'Gokhale genealogy {P["area"]}'] if P["area"] else [])
    jsonld = [crumbs(("Home", ""), ("Places", "places/"), (P["en"], f'places/{P["id"]}/')),
              {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": f'{SITE}places/{P["id"]}/',
               "keywords": ", ".join(keywords), "about": place_ld(P), "isBasedOn": BOOK, "publisher": PUBLISHER,
               "hasPart": [{"@type": "CollectionPage", "url": f"{SITE}families/{f}/"} for f in dict.fromkeys(P["home"] + [f for f, _ in others])]}]
    return title, desc, "\n".join(body), jsonld, keywords


def places_index(PL, gi):
    groups = {}
    for P in PL:
        groups.setdefault(P["area"] or "Other", []).append(P)
    order = list(dict.fromkeys([P["area"] or "Other" for P in PL]))
    sec = []
    for a in order:
        items = "".join(
            f'<li><a href="{E(P["id"])}/"><b>{E(P["en"])}</b><span lang="mr">{E(P["mr"])}</span>'
            f'<span>{"home of घराणे " + ", ".join(P["home"]) + " · " if P["home"] else ""}{len(P["people"])} people, {len(P["fams"])} families</span></a></li>'
            for P in sorted(groups[a], key=lambda P: (-(len(P["home"]) * 1000 + len(P["people"])), P["en"])))
        sec.append(f"<h2>{E(a)}</h2><ul class=\"grid\">{items}</ul>")
    title = "Gokhale genealogy by place: every village and town of the Gokhale families · गोखले वंशावळ, ठिकाणे"
    desc = clip(f"Gokhale genealogy by place: the {len(PL)} villages and towns in the 1978 Gokhale Kulavruttanta, from Velneshwar, Guhagar and the Konkan to Pune, Mumbai, Karnataka and beyond, each linked to its Gokhale families.")
    body = ('<nav class="bc" aria-label="Breadcrumb"><a href="../index.html">Home</a> › ठिकाणे · Places</nav>'
            f'<h1>Gokhale genealogy by place<small><span lang="mr">गोखले घराणी, गावागावाने</span> · {len(PL)} villages and towns</small></h1>'
            '<p>Every place named in the <i>Gokhale Kulavruttanta</i> (1978) that we could find on a modern map: the home villages the घराणी are named after, '
            'and the towns where family members lived by the 1970s. Each place lists its families and the people the book records there. '
            'The <a href="../map.html">map</a> shows how the families spread, decade by decade.</p>' + "".join(sec))
    keywords = BASE_KEYWORDS + [f"Gokhale genealogy {a}" for a in order if a != "Other"]
    jsonld = [crumbs(("Home", ""), ("Places", "places/")),
              {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": SITE + "places/",
               "keywords": ", ".join(keywords), "isBasedOn": BOOK, "hasPart": [place_ld(P) for P in PL]}]
    return title, desc, body, jsonld, keywords


# ---------- articles ----------

def article_versions(a):
    """[(lang or None for the mixed text, path)]. A version that is just the mixed text ("orig") gets no page of its own."""
    v = [(None, f"articles/{a['slug']}/")]
    for l, how in (a.get("langs") or {}).items():
        if how != "orig" and (DATA / "articles" / l / f"{a['slug']}.html").exists():
            v.append((l, f"articles/{a['slug']}/{l}/"))
    return v


def alternates(a, versions):
    """hreflang links: each language to its own page, or to the mixed page when the mixed text is that language."""
    by = dict(versions)
    out = {}
    for l, how in (a.get("langs") or {}).items():
        out[l] = by.get(l) or by[None]
    if a.get("orig") in ("en", "mr") and a["orig"] not in out:
        out[a["orig"]] = by[None]
    if not out:
        return ""
    out["x-default"] = by[None]
    return "\n".join(f'<link rel="alternate" hreflang="{l}" href="{E(SITE + u)}">' for l, u in out.items())


_ART = {}

def article(a, frag, slugs, lang_v=None):
    up = "../../../" if lang_v else "../../"
    def page(s):
        """Another article's page, in this page's language when that article has its own version in it."""
        if lang_v and s in _ART and _ART[s].get("langs", {}).get(lang_v) not in (None, "orig"):
            return f"{up}articles/{s}/{lang_v}/"
        return f"{up}articles/{s}/"
    def fix(m):
        attr, u = m.group(1), m.group(2)
        if u.startswith(("http", "mailto:", "/")):
            return m.group(0)
        mm = re.match(r"(?:articles\.html)?#([^/\"]+)(?:/(.*))?$", u)
        if mm and mm.group(1) in slugs:
            sec = mm.group(2)
            if mm.group(1) == a["slug"] and sec:     # a section of this same article
                return f'{attr}="#{sec}"'
            return f'{attr}="{page(mm.group(1))}' + (f'#{sec}' if sec else "") + '"'
        if u.startswith("#"):
            return m.group(0)
        return f'{attr}="{up}{u}"'
    body = re.sub(r'(href|src)="([^"]*)"', fix, frag)
    text = re.sub(r"<[^>]+>", " ", body)
    deva = len(DEVA.findall(text))
    lang = lang_v or ("mr" if deva > 0.5 * len(re.findall(r"\w", text)) else "en")
    if lang_v == "en":
        title, desc = f'{a["title_en"]} · Gokhale Kulavruttanta', a.get("summary_en") or a.get("summary")
        author, source = a.get("author_en"), a.get("source")
    elif lang_v == "mr":
        title, desc = f'{a["title_mr"]} · गोखले कुलवृत्तान्त', a.get("summary_mr") or a.get("summary")
        author, source = a.get("author_mr") or a.get("author_en"), a.get("source_mr") or a.get("source")
    else:
        title, desc = f'{a["title_mr"]} · {a["title_en"]}', a.get("summary")
        author, source = a.get("author_en"), a.get("source")
    desc = clip(desc or f'{a["title_en"]}, from the 1978 Gokhale Kulavruttanta.')
    meta = f'<p class="note">{E(a["title_en"]) + " · " if not lang_v else ""}{mr(source or "")}</p>'
    if author:
        if lang_v == "mr":
            what = "१९७८ च्या ग्रंथातून" if a.get("origin") == "book" else "नवा लेख, २०२६"
        else:
            what = "From the 1978 book" + (f', {E(a["pages"])}' if a.get("pages") else "") if a.get("origin") == "book" else "New article, 2026"
        meta += f'<p class="note">{what} · {mr(author)}</p>'
    vers = article_versions(a)
    if len(vers) > 1:
        names = {None: "Mixed · मिश्र", "en": "English", "mr": "मराठी"}
        meta += '<p class="note">' + " · ".join(
            f"<b>{names[l]}</b>" if l == lang_v else f'<a href="{up}{u}">{names[l]}</a>' for l, u in vers) + "</p>"
    if a.get("family"):
        meta += f'<p><a class="btn" href="{up}families/{E(a["family"])}/">Family {E(a["family"])} names and history →</a><a class="btn" href="{up}tree.html#{E(a["family"])}">Open the family tree →</a></p>'
    tag = ""
    if a.get("origin") and a.get("origin") != "book":
        tag = ('<span class="newtag" title="१९७८ च्या मूळ ग्रंथात नाही">नवीन</span>' if lang_v == "mr" else
               '<span class="newtag" lang="en" title="Not in the 1978 book: written for this digital edition">New</span>')
    body = re.sub(r"</h1>", tag + "</h1>" + meta, body, count=1)
    if "<h1" not in body:
        body = f'<h1 lang="mr">{E(a["title_mr"])}</h1>' + meta + body
    img = re.search(r'<img src="(?:\.\./)+([^"]+)"', body)
    image = SITE + img.group(1) if img and a["slug"] != "intro-front" else OG_IMAGE
    path = f"articles/{a['slug']}/" + (f"{lang_v}/" if lang_v else "")
    out = (f'<nav class="bc" aria-label="Breadcrumb" lang="en"><a href="{up}index.html">Home</a> › <a href="{up}articles.html">Articles</a> › {mr(a["title_mr"])}</nav>'
           f'<article>{body}</article>'
           f'<p lang="en"><a href="{up}articles.html#{E(a["slug"])}">Read this in the article reader, with the contents list →</a></p>')
    src_md = ROOT / "source/articles" / (f"{lang_v}/" if lang_v else "") / f"{a['slug']}.md"
    dm = git_date(src_md) if src_md.exists() else None
    new = a.get("origin") == "new" or "2026" in (a.get("source") or "")
    jsonld = [crumbs(("Home", ""), ("Articles", "articles.html"), (a["title_en"], path)),
              {"@context": "https://schema.org", "@type": "Article", "headline": clip(title, 110), "description": desc,
               "inLanguage": lang, "url": SITE + path, "image": image, "publisher": PUBLISHER,
               "author": PUBLISHER if new else {"@type": "Organization", "name": a.get("author_en") or "गोखले कुलवृत्तान्त कार्यकारी मंडळ (1978)"},
               "isBasedOn": BOOK} | ({"dateModified": dm} if dm else {})]
    return title, desc, out, jsonld, lang, image, path, alternates(a, vers)


# ---------- hand-written pages: <head> block ----------

STATIC = {
    "index.html": ("", "website"),
    "articles.html": ("articles.html", "website"),
    "map.html": ("map.html", "website"),
    "gallery.html": ("gallery.html", "website"),
    "tree.html": ("tree.html", "website"),
}


def stamp(fn, path, index):
    f = ROOT / fn
    if not f.exists():
        return False
    s = f.read_text(encoding="utf-8")
    t = re.search(r"<title>(.*?)</title>", s, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"[^>]*>', s)
    title = html.unescape(t.group(1)) if t else SITE_NAME
    desc = html.unescape(d.group(1)) if d else ""
    if fn == "tree.html":
        # one address for every घराणे (the # part is not sent to servers): describe the tree viewer itself
        title = "वंशावळ · Gokhale genealogy and family tree viewer · Gokhale Kulavruttanta"
        desc = "Interactive family trees of the Gokhale families from the 1978 Gokhale Kulavruttanta: follow any घराणे generation by generation, with ancestor charts, spouses and photographs."
        if not d:
            s = s.replace("</title>", f'</title>\n<meta name="description" content="{E(desc)}">', 1)
    jsonld = []
    if fn == "index.html":
        jsonld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "Gokhale Kulavruttanta", "alternateName": ["गोखले कुलवृत्तान्त", "Gokhale Kulvruttant", "Gokhale Kulavruttant", "Gokhale Kulvrutant", "Gokhale genealogy", "Gokhale family tree", "गोखले वंशावळ"],
                   "url": SITE, "inLanguage": ["en", "mr"], "description": desc, "publisher": PUBLISHER, "isBasedOn": BOOK},
                  {"@context": "https://schema.org", "@type": "Dataset", "name": "Gokhale family trees (Gokhale Kulavruttanta, 1978)",
                   "description": f"Family trees of {len(index)} Gokhale families (घराणी) and {sum(g['people'] for g in index):,} people, transcribed from the 1978 Gokhale Kulavruttanta.",
                   "url": SITE, "isBasedOn": BOOK, "inLanguage": ["mr", "en"], "creator": PUBLISHER,
                   "spatialCoverage": "Konkan, Maharashtra, Karnataka and Goa, India", "temporalCoverage": "1600/1978",
                   "keywords": ", ".join(BASE_KEYWORDS + ["Gokhale genealogy " + x for x in ("Ratnagiri", "Sindhudurg", "Raigad", "Pune", "Mumbai", "Konkan", "Velneshwar")])}]
    block = "<!-- seo: generated by tools/build_seo.py, edit there -->\n" + f'<meta name="keywords" content="{E(", ".join(BASE_KEYWORDS))}">\n' + head(title, desc, path, jsonld=jsonld) + "\n<!-- /seo -->"
    if "<!-- seo:" in s:
        s = re.sub(r"<!-- seo:.*?<!-- /seo -->", lambda m: block, s, count=1, flags=re.S)
    else:
        anchor = d.group(0) if d and fn != "tree.html" else re.search(r"<title>.*?</title>(\n<meta name=\"description\"[^>]*>)?", s, re.S).group(0)
        s = s.replace(anchor, anchor + "\n" + block, 1)
    f.write_text(s, encoding="utf-8")
    return True


def main():
    index = sorted(json.loads((DATA / "index.json").read_text(encoding="utf-8")), key=lambda g: (int(re.sub(r"\D", "", g["number"]) or 0), g["number"]))
    urls = []  # (path, lastmod)

    (ROOT / "assets" / "pages.css").write_text(CSS + "\n", encoding="utf-8")
    fam = ROOT / "families"
    fam.mkdir(exist_ok=True)
    for old in fam.glob("*/index.html"):
        old.unlink()
    PL, fam_places = load_places(index)
    gi = {g["number"]: g for g in index}
    title, desc, body, jsonld = families_index(index)
    (fam / "index.html").write_text(page("families/", title, desc, body, jsonld=jsonld), encoding="utf-8")
    urls.append(("families/", git_date("source/gharane")))
    for g in index:
        d = json.loads((DATA / "gharane" / g["number"] / "data.json").read_text(encoding="utf-8"))
        title, desc, body, jsonld, kw = family(g, d, "../../", fam_places)
        out = fam / g["number"]
        out.mkdir(exist_ok=True)
        (out / "index.html").write_text(page(f"families/{g['number']}/", title, desc, body, jsonld=jsonld, keywords=kw), encoding="utf-8")
        urls.append((f"families/{g['number']}/", git_date(f"source/gharane/{g['number']}")))
    for p in fam.iterdir():
        if p.is_dir() and not (p / "index.html").exists():
            p.rmdir()

    pls = ROOT / "places"
    if pls.exists():
        shutil.rmtree(pls)  # wholly generated
    pls.mkdir()
    title, desc, body, jsonld, kw = places_index(PL, gi)
    (pls / "index.html").write_text(page("places/", title, desc, body, jsonld=jsonld, keywords=kw), encoding="utf-8")
    pl_date = git_date("source/map")
    urls.append(("places/", pl_date))
    for P in PL:
        title, desc, body, jsonld, kw = place_page(P, gi)
        (pls / P["id"]).mkdir()
        (pls / P["id"] / "index.html").write_text(page(f'places/{P["id"]}/', title, desc, body, jsonld=jsonld, keywords=kw), encoding="utf-8")
        urls.append((f'places/{P["id"]}/', pl_date))

    arts = ROOT / "articles"
    aidx = json.loads((DATA / "articles" / "index.json").read_text(encoding="utf-8")) if (DATA / "articles" / "index.json").exists() else []
    _ART.update({x["slug"]: x for x in aidx})
    slugs = {a["slug"] for a in aidx}
    if arts.exists():
        shutil.rmtree(arts)  # wholly generated
    for a in aidx:
        for l, _ in article_versions(a):
            frag = (DATA / "articles" / (l or "") / f"{a['slug']}.html").read_text(encoding="utf-8")
            title, desc, body, jsonld, lang, image, path, alt = article(a, frag, slugs, l)
            out = ROOT / path
            out.mkdir(parents=True, exist_ok=True)
            (out / "index.html").write_text(page(path, title, desc, body, lang=lang, og_type="article", jsonld=jsonld, image=image, extra=alt), encoding="utf-8")
            src_md = ROOT / "source/articles" / (l or "") / f"{a['slug']}.md"
            urls.append((path, git_date(src_md) if src_md.exists() else None))

    for fn, (path, _) in STATIC.items():
        if stamp(fn, path, index):
            urls.insert(0 if fn == "index.html" else len(urls), (path, git_date(fn)))

    prio = lambda p: "1.0" if p == "" else "0.8" if p in ("families/", "places/", "articles.html", "map.html", "gallery.html") else "0.6"
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p, lm in urls:
        if p == "tree.html":
            continue  # one URL for all trees; the families/<n>/ pages stand in for it
        sm.append(f"  <url><loc>{E(SITE + p)}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "") + f"<priority>{prio(p)}</priority></url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "# gokhale.com: everyone welcome. source/ and tools/ are the working files behind the site.\n"
        "User-agent: *\nDisallow: /source/\nDisallow: /tools/\n\n"
        f"Sitemap: {SITE}sitemap.xml\n", encoding="utf-8")
    print(f"seo: {len(index)} family pages, {len(PL)} place pages, {sum(1 for p, _ in urls if p.startswith("articles/"))} article pages, {len(urls)} URLs in sitemap.xml (names: {NAMES})")


if __name__ == "__main__":
    main()
