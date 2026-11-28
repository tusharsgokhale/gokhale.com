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
         '<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">',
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
.btn{display:inline-block;background:var(--green);color:#fff;text-decoration:none;font-weight:700;padding:11px 18px;border-radius:10px;margin:8px 8px 8px 0}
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
figcaption{font-size:15px;color:var(--mute)}blockquote{margin:16px 0;padding:10px 18px;border-left:4px solid var(--gold);background:var(--soft);border-radius:0 8px 8px 0}
.tw{overflow-x:auto}table{border-collapse:collapse;font-size:16px;width:100%}th,td{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}
.note{color:var(--mute);font-size:15px}
footer{color:var(--mute);font-size:14px;max-width:1100px;margin:0 auto;padding:0 max(5vw,16px) 40px}"""


def page(path, title, desc, body, *, lang="en", og_type="website", jsonld=None, image=OG_IMAGE, extra=""):
    up = "../" * path.count("/")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{head(title, desc, path, og_type=og_type, jsonld=jsonld, image=image)}{chr(10) + extra if extra else ""}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Tiro+Devanagari+Marathi&family=Mukta:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/pages.css">
</head>
<body>
<header><div class="in"><a class="brand" href="{up}index.html">Gokhale Kulavruttanta · <span lang="mr">गोखले कुलवृत्तान्त</span></a>
<nav aria-label="Site"><a href="{up}families/">घराणी · Families</a><a href="{up}map.html">नकाशा · Map</a><a href="{up}articles.html">लेख · Articles</a><a href="{up}gallery.html">छायाचित्रे · Photos</a></nav></div></header>
<main>
{body}
</main>
<footer>Source: <i>Gokhale Kulavruttanta</i> (1978), digitized. Corrections and additions are welcome: <a href="{up}index.html#join">join the effort</a>.</footer>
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


def family(g, d, up):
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
    title = f"गोखले घराणे {MRN(num)}, {title_mr} · Gokhale family {num}" + (f", {village_en}" if village_en else "") + " · family tree"
    first = [p.get("name_en") for p in sorted(members, key=lambda p: p.get("gen", 99)) if p.get("name_en")][:4]
    desc = clip(f"Family tree (वंशावळ) of the Gokhale family of {village_en or meta.get('village_mr', '')}"
                + (f" ({meta['region']})" if meta.get("region") else "")
                + f", घराणे {num} of the 1978 Gokhale Kulavruttanta: {len(members)} people over {g['generations']} generations"
                + (f", from {', '.join(first)}" if first else "") + ".")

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
               "about": {"@type": "Place", "name": f"{meta.get('village_mr', '')} ({village_en})" if village_en else meta.get("village_mr", "")}}]
    return title, desc, "\n".join(body), jsonld


def families_index(index):
    total = sum(g["people"] for g in index)
    items = "".join(
        f'<li><a href="{E(g["number"])}/"><span>घराणे {MRN(g["number"])} · {E(g["number"])}</span><b>{E(g.get("title_mr") or g["village_mr"])}</b>'
        f'<span>{E(g.get("village_en") or "")}{" · " + mr(g["region"]) if g.get("region") else ""}</span><span>{g["people"]} people · {g["generations"]} generations</span></a></li>'
        for g in index)
    title = "गोखले घराणी · All Gokhale families (घराणी) and their family trees"
    desc = clip(f"All {len(index)} Gokhale families (घराणी) of the 1978 Gokhale Kulavruttanta, by village, with family trees of {total:,} people from the Konkan to Pune, Mumbai and beyond.")
    body = (f'<nav class="bc" aria-label="Breadcrumb"><a href="../index.html">Home</a> › घराणी</nav>'
            f'<h1><span lang="mr">गोखले घराणी</span><small>All {len(index)} Gokhale families and their family trees</small></h1>'
            f'<p>The <i>Gokhale Kulavruttanta</i> (1978) records the Gokhale kul family by family, each घराणे named after the village it came from. '
            f'Together they hold {total:,} people. Each page below has the family\'s history, कुलदेव and कुलदेवी, photographs and every name, '
            f'and opens the interactive tree. You can also <a href="../index.html">search any name</a> from the home page.</p>'
            f'<ul class="grid">{items}</ul>')
    jsonld = [crumbs(("Home", ""), ("Families", "families/")),
              {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": SITE + "families/", "isBasedOn": BOOK,
               "hasPart": [{"@type": "CollectionPage", "url": f"{SITE}families/{g['number']}/", "name": f"घराणे {g['number']}, {g.get('village_en') or g['village_mr']}"} for g in index]}]
    return title, desc, body, jsonld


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


def article(a, frag, slugs, lang_v=None):
    up = "../../../" if lang_v else "../../"
    def fix(m):
        attr, u = m.group(1), m.group(2)
        if u.startswith(("http", "mailto:", "/")):
            return m.group(0)
        if u.startswith("#"):
            s = u[1:].split("/")[0]
            return f'{attr}="{up}articles/{s}/"' if s in slugs else m.group(0)
        mm = re.match(r"articles\.html#([^/\"]+)(?:/(.*))?", u)
        if mm and mm.group(1) in slugs:
            return f'{attr}="{up}articles/{mm.group(1)}/' + (f'#{mm.group(2)}' if mm.group(2) else "") + '"'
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
    body = re.sub(r"</h1>", "</h1>" + meta, body, count=1)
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
        title = "वंशावळ · Gokhale family tree viewer · Gokhale Kulavruttanta"
        desc = "Interactive family trees of the Gokhale families from the 1978 Gokhale Kulavruttanta: follow any घराणे generation by generation, with ancestor charts, spouses and photographs."
        if not d:
            s = s.replace("</title>", f'</title>\n<meta name="description" content="{E(desc)}">', 1)
    jsonld = []
    if fn == "index.html":
        jsonld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "Gokhale Kulavruttanta", "alternateName": ["गोखले कुलवृत्तान्त", "Gokhale Kulvruttant", "Gokhale Kulavruttant", "Gokhale Kulvrutant", "Gokhale family tree", "गोखले वंशावळ"],
                   "url": SITE, "inLanguage": ["en", "mr"], "description": desc, "publisher": PUBLISHER, "isBasedOn": BOOK},
                  {"@context": "https://schema.org", "@type": "Dataset", "name": "Gokhale family trees (Gokhale Kulavruttanta, 1978)",
                   "description": f"Family trees of {len(index)} Gokhale families (घराणी) and {sum(g['people'] for g in index):,} people, transcribed from the 1978 Gokhale Kulavruttanta.",
                   "url": SITE, "isBasedOn": BOOK, "inLanguage": ["mr", "en"], "creator": PUBLISHER,
                   "spatialCoverage": "Konkan, Maharashtra, Karnataka and Goa, India", "temporalCoverage": "1600/1978"}]
    block = "<!-- seo: generated by tools/build_seo.py, edit there -->\n" + head(title, desc, path, jsonld=jsonld) + "\n<!-- /seo -->"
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
    title, desc, body, jsonld = families_index(index)
    (fam / "index.html").write_text(page("families/", title, desc, body, jsonld=jsonld), encoding="utf-8")
    urls.append(("families/", git_date("source/gharane")))
    for g in index:
        d = json.loads((DATA / "gharane" / g["number"] / "data.json").read_text(encoding="utf-8"))
        title, desc, body, jsonld = family(g, d, "../../")
        out = fam / g["number"]
        out.mkdir(exist_ok=True)
        (out / "index.html").write_text(page(f"families/{g['number']}/", title, desc, body, jsonld=jsonld), encoding="utf-8")
        urls.append((f"families/{g['number']}/", git_date(f"source/gharane/{g['number']}")))
    for p in fam.iterdir():
        if p.is_dir() and not (p / "index.html").exists():
            p.rmdir()

    arts = ROOT / "articles"
    aidx = json.loads((DATA / "articles" / "index.json").read_text(encoding="utf-8")) if (DATA / "articles" / "index.json").exists() else []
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

    prio = lambda p: "1.0" if p == "" else "0.8" if p in ("families/", "articles.html", "map.html", "gallery.html") else "0.6"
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
    print(f"seo: {len(index)} family pages, {sum(1 for p, _ in urls if p.startswith("articles/"))} article pages, {len(urls)} URLs in sitemap.xml (names: {NAMES})")


if __name__ == "__main__":
    main()
