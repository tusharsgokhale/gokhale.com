#!/usr/bin/env python3
"""Draw modern versions of the maps printed in the 1978 book (pp. 133-136 of the opening section) as SVG files
for the articles.

    python3 tools/build_article_maps.py     # run after build_map.py (build_site.py calls it)

Inputs:  data/india.geojson (India outline after the Survey of India, with states),
         source/map/konkan-districts.geojson (district boundaries, Census 2011, DataMeet),
         source/map/places.tsv, source/map/families.tsv, data/map.json
Outputs: source/articles/img/map-india.svg        India: undivided Ratnagiri district, Velneshwar and where Gokhales lived in 1978
         source/articles/img/map-ratnagiri.svg    Ratnagiri district as in 1978 (today Ratnagiri + Sindhudurg) with the
                                                  home villages of the घराणी
         source/articles/img/map-dhaulvalli.svg   Dhaulvalli and the places its families moved to
         source/articles/ratnagiri-villages.md    the list of home villages (the book's p. 135), included by the article
The SVGs carry no fonts of their own; build_articles.py inlines them so they use the site's Marathi fonts.
"""
import html, json, math, re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "source/articles/img"

INK, MUTE, LAND, SEA, LINE = "#1d2b3a", "#5f6f82", "#f7f3e8", "#d6e7f3", "#9aa6b5"
GOLD, RED, BLUE = "#e7b85b", "#c2413b", "#1769aa"


def places():
    P = {}
    for line in (ROOT / "source/map/places.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            f = line.split("\t")
            P[f[0]] = {"id": f[0], "en": f[1], "mr": f[2], "region": f[3], "lat": float(f[4]), "lon": float(f[5]), "conf": f[6],
                       "alias": [a for a in (f[7].split("|") if len(f) > 7 else []) if "@" not in a]}
    return P


def lookup(P):
    by = {}
    for p in P.values():
        for k in [p["mr"], p["en"]] + p["alias"]:
            by.setdefault(k.strip(), p)
    return by


def homes(P):
    by = lookup(P)
    out = defaultdict(list)
    for line in (ROOT / "source/map/families.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            fam, home = line.split("\t")[:2]
            if home in by:
                out[by[home]["id"]].append(fam)
    return out


class Proj:
    def __init__(self, lon0, lon1, lat0, lat1, width, pad=0):
        self.lon0, self.lat1 = lon0, lat1
        self.k = width / ((lon1 - lon0) * math.cos(math.radians((lat0 + lat1) / 2)))
        self.c = math.cos(math.radians((lat0 + lat1) / 2))
        self.w, self.h = width, (lat1 - lat0) * self.k

    def xy(self, lon, lat):
        return (lon - self.lon0) * self.c * self.k, (self.lat1 - lat) * self.k


def path(geom, pr):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    d = []
    for poly in polys:
        for ring in poly:
            pts = [pr.xy(x, y) for x, y in ring]
            d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
    return "".join(d)


def esc(s):
    return html.escape(str(s), quote=True)


class Labels:
    """Greedy placement: try right, left, above, below; skip a label that would overlap one already placed."""
    def __init__(self, w, h):
        self.boxes, self.w, self.h = [], w, h

    def place(self, x, y, text, size, r=4, bold=False):
        tw = len(text) * size * (0.52 if re.search(r"[ऀ-ॿ]", text) else 0.55) * (1.08 if bold else 1)
        th = size * 1.15
        cands = ((r + 3, size * .35, "start"), (-r - 3, size * .35, "end"), (0, -r - 4, "middle"), (0, r + size + 1, "middle"),
                 (r + 2, -r, "start"), (-r - 2, -r, "end"), (r + 2, r + size, "start"), (-r - 2, r + size, "end"),
                 (-r - 26, size * .35, "end"), (r + 26, size * .35, "start"))
        for dx, dy, anchor in cands:
            x0 = x + dx - (tw if anchor == "end" else tw / 2 if anchor == "middle" else 0)
            y0 = y + dy - size
            b = (x0, y0, x0 + tw, y0 + th)
            if b[0] < 2 or b[2] > self.w - 2 or b[1] < 2 or b[3] > self.h - 2:
                continue
            if any(not (b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3]) for o in self.boxes):
                continue
            self.boxes.append(b)
            return f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" font-size="{size}"{" font-weight=\"700\"" if bold else ""}>{esc(text)}</text>'
        if not bold:
            return ""
        # crowded spot: put an important label further out with a leader line
        for dx, dy, anchor in ((-r - 45, -10, "end"), (-r - 45, 22, "end"), (-r - 70, 6, "end"), (r + 45, -14, "start"), (r + 45, 26, "start"), (0, -r - 34, "middle"), (0, r + 40, "middle")):
            x0 = x + dx - (tw if anchor == "end" else tw / 2 if anchor == "middle" else 0)
            b = (x0, y + dy - size, x0 + tw, y + dy - size + th)
            if b[0] < 2 or b[2] > self.w - 2 or b[1] < 2 or b[3] > self.h - 2:
                continue
            if any(not (b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3]) for o in self.boxes):
                continue
            self.boxes.append(b)
            lx, ly = x + dx, y + dy - size * .35
            return (f'<path d="M{x:.1f},{y:.1f}L{lx:.1f},{ly:.1f}" stroke="{INK}" stroke-width=".8" fill="none"/>'
                    f'<text x="{x + dx + (-2 if anchor == "end" else 2 if anchor == "start" else 0):.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" font-size="{size}" font-weight="700">{esc(text)}</text>')
        return ""

    def block(self, x, y, r):
        self.boxes.append((x - r, y - r, x + r, y + r))


def svg(w, h, body, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" role="img" aria-labelledby="t d" class="bookmap">'
            f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc>'
            f'<style>text{{font-family:Mukta,"Tiro Devanagari Marathi","Noto Sans Devanagari",sans-serif;fill:{INK};paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round}}'
            f'.sea{{fill:{SEA}}}.land{{fill:{LAND};stroke:#55657a;stroke-width:1.2}}.st{{fill:none;stroke:{LINE};stroke-width:.7}}'
            f'.note{{fill:{MUTE};font-size:12px}}</style>{body}</svg>\n')


def legend_box(x, y, rows, w=250):
    h = 14 + 22 * len(rows)
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" fill-opacity=".9" stroke="{LINE}"/>']
    for i, (sym, text) in enumerate(rows):
        cy = y + 18 + 22 * i
        out.append(sym(x + 16, cy) + f'<text x="{x + 32}" y="{cy + 5}" font-size="14">{esc(text)}</text>')
    return "".join(out)


def map_india(P, M):
    india = json.loads((ROOT / "data/india.geojson").read_text())
    dist = json.loads((ROOT / "source/map/konkan-districts.geojson").read_text())
    pr = Proj(67.5, 97.8, 6.5, 37.3, 760)
    W, H = pr.w, pr.h
    b = [f'<rect class="sea" width="{W:.0f}" height="{H:.0f}"/>']
    for f in india["features"]:
        if f["properties"]["kind"] == "country":
            b.append(f'<path class="land" d="{path(f["geometry"], pr)}"/>')
    for f in india["features"]:
        if f["properties"]["kind"] == "state":
            b.append(f'<path class="st" d="{path(f["geometry"], pr)}"/>')
    for f in dist["features"]:
        if f["properties"]["name"] in ("Ratnagiri", "Sindhudurg"):
            b.append(f'<path d="{path(f["geometry"], pr)}" fill="{GOLD}" stroke="#9a6a10" stroke-width=".8"/>')
    # where family members lived in 1978
    cnt = defaultdict(int)
    for r in M["people"]:
        if r[10] and r[8] >= 0:
            cnt[r[8]] += 1
    L = Labels(W, H)
    mx = max(cnt.values())
    dots = []
    for i, n in sorted(cnt.items(), key=lambda kv: -kv[1]):
        pl = M["places"][i]
        if not (67 < pl[5] < 98 and 6 < pl[4] < 37):
            continue
        x, y = pr.xy(pl[5], pl[4])
        r = 1.6 + 9 * math.sqrt(n / mx)
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{BLUE}" fill-opacity=".55" stroke="#fff" stroke-width=".6"/>')
    b += dots
    vx, vy = pr.xy(P["velneshwar"]["lon"], P["velneshwar"]["lat"])
    b.append(f'<path d="M{vx:.1f},{vy - 9:.1f}l2.6,6.2 6.6.5-5 4.3 1.6 6.5-5.8-3.5-5.8 3.5 1.6-6.5-5-4.3 6.6-.5z" fill="{RED}" stroke="#fff" stroke-width="1"/>')
    L.block(vx, vy, 9)
    lab = [L.place(vx, vy, "वेळणेश्वर", 15, 9, True)]
    rx, ry = pr.xy(73.6, 16.4)
    lab.append(L.place(rx + 4, ry, "रत्नागिरी जिल्हा (१९७८)", 13, 6))
    for pid in ("pune", "mumbai", "baroda", "gwalior", "delhi", "indore", "ujjain", "varanasi", "nagpur", "belgaum", "jabalpur", "jhansi", "kolkata", "hyderabad", "bangalore", "chennai"):
        p = P[pid]
        x, y = pr.xy(p["lon"], p["lat"])
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.4" fill="{INK}"/>')
        L.block(x, y, 2.5)
        lab.append(L.place(x, y, {"varanasi": "काशी"}.get(pid, p["mr"]), 13, 3))
    b += lab
    b.append(legend_box(14, H - 104, [
        (lambda x, y: f'<path d="M{x},{y - 8}l2.4,5.6 6,.5-4.6 3.9 1.5 5.9-5.3-3.2-5.3 3.2 1.5-5.9-4.6-3.9 6-.5z" fill="{RED}"/>', "वेळणेश्वर, गोखले कुलाचे मूळ स्थान"),
        (lambda x, y: f'<rect x="{x - 7}" y="{y - 6}" width="14" height="12" fill="{GOLD}" stroke="#9a6a10"/>', "रत्नागिरी जिल्हा (१९७८ च्या सीमा)"),
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="6" fill="{BLUE}" fill-opacity=".55"/>', "१९७८ मध्ये हयात गोखले (वर्तुळ = संख्या)"),
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="2.4" fill="{INK}"/>', "लेखात उल्लेखलेली शहरे"),
    ], 300))
    b.append(f'<text class="note" x="{W - 10:.0f}" y="{H - 10:.0f}" text-anchor="end">भारताची सीमा: Survey of India प्रमाणे (DataMeet, CC BY 4.0)</text>')
    return svg(W, H, "".join(b), "भारताचा नकाशा: रत्नागिरी जिल्हा, वेळणेश्वर आणि १९७८ मधील गोखले वस्ती",
               "Map of India with the undivided Ratnagiri district highlighted, Velneshwar marked, and circles showing where family members lived in 1978.")


def ratnagiri_area(dist):
    from_names = [f for f in dist["features"] if f["properties"]["name"] in ("Ratnagiri", "Sindhudurg")]

    def inside(lon, lat):
        for k in range(8):  # coastal villages can fall just outside the simplified coastline: nudge inland
            r = _inside(lon + 0.02 * k, lat)
            if r:
                return r
        return None

    def _inside(lon, lat):
        for f in from_names:
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                ring = poly[0]
                c = False
                j = len(ring) - 1
                for i in range(len(ring)):
                    xi, yi = ring[i]
                    xj, yj = ring[j]
                    if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
                        c = not c
                    j = i
                if c:
                    return f["properties"]["name"]
        return None
    return inside


TALUKAS = [("मंडणगड", 73.25, 17.99), ("दापोली", 73.186, 17.758), ("खेड", 73.397, 17.718), ("गुहागर", 73.193, 17.484), ("चिपळूण", 73.516, 17.533),
           ("संगमेश्वर", 73.552, 17.187), ("रत्नागिरी", 73.312, 16.99), ("लांजा", 73.55, 16.86), ("राजापूर", 73.519, 16.654), ("देवगड", 73.38, 16.383),
           ("कणकवली", 73.71, 16.27), ("वैभववाडी", 73.83, 16.5), ("मालवण", 73.468, 16.059), ("कुडाळ", 73.69, 16.01), ("सावंतवाडी", 73.821, 15.905),
           ("वेंगुर्ले", 73.632, 15.861), ("दोडामार्ग", 74.0, 15.75)]


def map_ratnagiri(P, H_):
    dist = json.loads((ROOT / "source/map/konkan-districts.geojson").read_text())
    inside = ratnagiri_area(dist)
    pr = Proj(72.85, 74.45, 15.55, 18.15, 700)
    W, H = pr.w, pr.h
    b = [f'<rect class="sea" width="{W:.0f}" height="{H:.0f}"/>']
    for f in dist["features"]:
        n = f["properties"]["name"]
        hi = n in ("Ratnagiri", "Sindhudurg")
        b.append(f'<path d="{path(f["geometry"], pr)}" fill="{"#fbf3df" if hi else LAND}" stroke="{"#55657a" if hi else LINE}" stroke-width="{1.4 if hi else .8}"/>')
    L = Labels(W, H)
    lab = []
    for name, x0, y0, sz in (("सातारा", 73.95, 17.75, 13), ("कोल्हापूर", 74.15, 16.75, 13), ("रायगड (कुलाबा)", 73.15, 18.05, 13), ("गोवा", 74.1, 15.6, 13),
                             ("बेळगाव", 74.35, 15.95, 13), ("अरबी समुद्र", 72.95, 16.6, 15)):
        x, y = pr.xy(x0, y0)
        lab.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="{sz}" fill="{MUTE}" font-style="italic">{esc(name)}</text>')
        L.boxes.append((x - 2, y - sz, x + len(name) * sz * .55, y + 3))
    for name, lon, lat in TALUKAS:
        x, y = pr.xy(lon, lat)
        b.append(f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" fill="#fff" stroke="{INK}" stroke-width="1.2"/>')
        L.block(x, y, 3)
    vil = sorted(((P[pid], fams) for pid, fams in H_.items() if inside(P[pid]["lon"], P[pid]["lat"])), key=lambda v: -len(v[1]))
    for p, fams in vil:
        x, y = pr.xy(p["lon"], p["lat"])
        r = 4 + 3.2 * math.sqrt(len(fams))
        col = RED if p["id"] == "velneshwar" else BLUE
        dash = ' stroke-dasharray="3 2" stroke="#222"' if p["conf"] == "l" else ' stroke="#fff"'
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" fill-opacity=".8"{dash} stroke-width="1.2"/>')
        L.block(x, y, r)
    for p, fams in vil:
        x, y = pr.xy(p["lon"], p["lat"])
        r = 4 + 3.2 * math.sqrt(len(fams))
        t = p["mr"] + (f" ({len(fams)})" if len(fams) > 1 else "")
        lab.append(L.place(x, y, t, 14 if len(fams) > 2 else 12.5, r, len(fams) > 2))
    for name, lon, lat in TALUKAS:
        x, y = pr.xy(lon, lat)
        lab.append(L.place(x, y, name, 12, 3))
    b += lab
    b.append(legend_box(W - 292, 14, [
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="{BLUE}" fill-opacity=".8"/>', "घराण्याचे मूळ गाव (कंसात घराणी)"),
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="{RED}" fill-opacity=".8"/>', "वेळणेश्वर"),
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="6" fill="none" stroke="#222" stroke-dasharray="3 2"/>', "जागा अंदाजे, निश्चित करायची"),
        (lambda x, y: f'<rect x="{x - 3}" y="{y - 3}" width="6" height="6" fill="#fff" stroke="{INK}"/>', "तालुक्याचे गाव (आजचे)"),
    ], 278))
    b.append(f'<text class="note" x="10" y="{H - 10:.0f}">जिल्हा सीमा: जनगणना २०११ (DataMeet, CC BY 4.0). १९७८ चा रत्नागिरी जिल्हा = आजचे रत्नागिरी व सिंधुदुर्ग जिल्हे.</text>')
    return svg(W, H, "".join(b), "रत्नागिरी जिल्हा (१९७८): गोखले घराण्यांची मूळ गावे",
               "Map of the old Ratnagiri district (today Ratnagiri and Sindhudurg) with the home village of each Gokhale family, sized by the number of families."), vil


def map_dhaulvalli(P, H_):
    dist = json.loads((ROOT / "source/map/konkan-districts.geojson").read_text())
    india = json.loads((ROOT / "data/india.geojson").read_text())
    by = lookup(P)
    fams = [f for f in H_.get("dhaulvalli", [])]
    # where each Dhaulvalli family went: the book's own "then …" notes and the places named in each family's record
    moves = defaultdict(set)
    for line in (ROOT / "source/map/families.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            parts = line.split("\t")
            if parts[0] in fams and len(parts) > 2:
                for w in re.split(r"[,;]|\bthen\b", parts[2]):
                    w = w.strip()
                    if w in by and by[w]["id"] != "dhaulvalli":
                        moves[by[w]["id"]].add(parts[0])
    for fam in fams:
        f = ROOT / f"source/gharane/{fam}/data.json"
        if f.exists():
            for pl in json.loads(f.read_text())["meta"].get("places", [])[:4]:
                if pl in by and by[pl]["id"] != "dhaulvalli":
                    moves[by[pl]["id"]].add(fam)
    pr = Proj(72.0, 77.6, 15.6, 22.5, 760)
    W, H = pr.w, pr.h
    b = [f'<rect class="sea" width="{W:.0f}" height="{H:.0f}"/>']
    for f in india["features"]:
        if f["properties"]["kind"] == "country":
            b.append(f'<path class="land" d="{path(f["geometry"], pr)}"/>')
    for f in india["features"]:
        if f["properties"]["kind"] == "state":
            b.append(f'<path class="st" d="{path(f["geometry"], pr)}"/>')
    for f in dist["features"]:
        if f["properties"]["name"] in ("Ratnagiri", "Sindhudurg"):
            b.append(f'<path d="{path(f["geometry"], pr)}" fill="{GOLD}" fill-opacity=".45" stroke="none"/>')
    d = P["dhaulvalli"]
    dx, dy = pr.xy(d["lon"], d["lat"])
    L = Labels(W, H)
    lines, dots, lab = [], [], []
    for pid, fs in sorted(moves.items(), key=lambda kv: -len(kv[1])):
        p = P[pid]
        if not (72.0 < p["lon"] < 77.6 and 15.6 < p["lat"] < 22.5):
            continue
        x, y = pr.xy(p["lon"], p["lat"])
        mx, my = (dx + x) / 2 + (y - dy) * .15, (dy + y) / 2 - (x - dx) * .15
        lines.append(f'<path d="M{dx:.1f},{dy:.1f}Q{mx:.1f},{my:.1f} {x:.1f},{y:.1f}" fill="none" stroke="{BLUE}" stroke-opacity=".7" stroke-width="{1.2 + .8 * len(fs):.1f}"/>')
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{BLUE}" stroke="#fff" stroke-width="1"/>')
        L.block(x, y, 4.5)
        lab.append((x, y, p["mr"] + " · " + ", ".join(sorted(fs, key=int))))
    b += lines + dots
    b.append(f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="8" fill="{RED}" stroke="#fff" stroke-width="1.5"/>')
    L.block(dx, dy, 8)
    b.append(L.place(dx, dy, "धाऊलवल्ली (ता. राजापूर)", 15, 8, True))
    for x, y, t in lab:
        b.append(L.place(x, y, t, 12.5, 4.5))
    b.append(legend_box(W - 330, 14, [
        (lambda x, y: f'<circle cx="{x}" cy="{y}" r="7" fill="{RED}"/>', "धाऊलवल्ली"),
        (lambda x, y: f'<path d="M{x - 9},{y}h18" stroke="{BLUE}" stroke-width="3"/>', "घराणे पुढे जेथे गेले (अंक = घराणे क्र.)"),
    ], 316))
    b.append(f'<text class="note" x="10" y="{H - 10:.0f}">उत्तर भारतात गेलेली घराणी (उदा. अटधार, ग्वाल्हेर) नकाशाबाहेर आहेत.</text>')
    return svg(W, H, "".join(b), "धाऊलवल्ली आणि तेथून निघालेली गोखले घराणी",
               "Map showing Dhaulvalli in Rajapur taluka and lines to the places where the families that came from Dhaulvalli settled.")


def main():
    P = places()
    M = json.loads((ROOT / "data/map.json").read_text())
    H_ = homes(P)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "map-india.svg").write_text(map_india(P, M), encoding="utf-8")
    s, vil = map_ratnagiri(P, H_)
    which = ratnagiri_area(json.loads((ROOT / "source/map/konkan-districts.geojson").read_text()))
    (OUT / "map-ratnagiri.svg").write_text(s, encoding="utf-8")
    (OUT / "map-dhaulvalli.svg").write_text(map_dhaulvalli(P, H_), encoding="utf-8")
    fam_names = {}
    for f in (ROOT / "source/gharane").iterdir():
        if (f / "data.json").exists():
            m = json.loads((f / "data.json").read_text())["meta"]
            fam_names[m["number"]] = m.get("title_mr") or m.get("village_mr", "")
    rows = ["| गाव | आजचा जिल्हा | घराणी |", "|---|---|---|"]
    for p, fams in sorted(vil, key=lambda v: v[0]["mr"]):
        dist = {"Sindhudurg": "सिंधुदुर्ग", "Ratnagiri": "रत्नागिरी"}[which(p["lon"], p["lat"])]
        links = ", ".join(f"[{n}](tree.html#{n})" for n in sorted(fams, key=int))
        rows.append(f"| {p['mr']}{' *' if p['conf'] == 'l' else ''} | {dist} | {links} |")
    (ROOT / "source/articles/ratnagiri-villages.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    rows = ["| Village | District today | घराणी (family no.) |", "|---|---|---|"]
    for p, fams in sorted(vil, key=lambda v: v[0]["en"]):
        dist = which(p["lon"], p["lat"])
        links = ", ".join(f"[{n}](tree.html#{n})" for n in sorted(fams, key=int))
        rows.append(f"| {p['en']} ({p['mr']}){' *' if p['conf'] == 'l' else ''} | {dist} | {links} |")
    (ROOT / "source/articles/ratnagiri-villages.en.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"article maps: 3 SVGs, {len(vil)} home villages in the old Ratnagiri district")


if __name__ == "__main__":
    main()
