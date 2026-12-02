"""Build data/world.geojson: the world's countries for the map's world view, drawn under data/india.geojson.

India's own outline always comes from data/india.geojson (Survey of India, with all of Jammu & Kashmir and Ladakh).
Here India is left out, and India's official area is cut out of every other country, so no neighbour's shape
(Pakistan, China, Nepal...) reaches into the Indian outline.

Input:  a Natural Earth admin-0 countries GeoJSON (public domain), e.g. ne_50m_admin_0_countries.geojson,
        passed as the first argument. It is not kept in the repository.
Output: data/world.geojson (simplified; one feature per country with its English name).
Run once by hand when the outline needs changing:  python3 tools/build_world.py path/to/ne_50m_admin_0_countries.geojson
"""
import json, sys
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent


def main(src):
    india = json.loads((ROOT / "data/india.geojson").read_text())
    official = unary_union([shape(f["geometry"]) for f in india["features"] if f["properties"].get("kind") == "country"]).buffer(0)
    feats = []
    for f in json.loads(Path(src).read_text())["features"]:
        p = f["properties"]
        name = p.get("NAME_EN") or p.get("NAME") or p.get("ADMIN")
        if p.get("ADM0_A3") in ("IND", "ATA") or p.get("ISO_A3") == "IND":
            continue
        # simplify first, then cut, so simplifying cannot push a border back into India
        g = shape(f["geometry"]).buffer(0).simplify(0.05, preserve_topology=True).buffer(0).difference(official)
        if g.is_empty:
            continue
        geom = mapping(g)
        # round coordinates to keep the file small
        def rnd(c):
            return [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 2), round(c[1], 2)]
        geom = {"type": geom["type"], "coordinates": rnd(geom["coordinates"])}
        feats.append({"type": "Feature", "properties": {"name": name}, "geometry": geom})
    out = {"type": "FeatureCollection",
           "note": "Natural Earth admin-0 countries (public domain), with India's official area (data/india.geojson) cut out. Built by tools/build_world.py.",
           "features": feats}
    (ROOT / "data/world.geojson").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"world: {len(feats)} countries -> data/world.geojson ({(ROOT / 'data/world.geojson').stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main(sys.argv[1])
