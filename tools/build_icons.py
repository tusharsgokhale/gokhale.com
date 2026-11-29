"""Make every site icon from the one master drawing, assets/favicon.svg.

    pip install cairosvg pillow
    python3 tools/build_icons.py

The master is a 64x64 SVG: a rounded tile (<rect ... rx="14">) with the
emblem drawn on top. Edit the SVG, then run this script to rewrite:

  favicon.ico                    16, 32 and 48 px, for old browsers and /favicon.ico requests
  assets/apple-touch-icon.png    180 px, square corners (iOS rounds them itself)
  apple-touch-icon.png           copy at the root, where iOS looks first
  assets/icon-192.png, icon-512.png            for the web manifest
  assets/icon-maskable-512.png   emblem shrunk into Android's safe zone, full-bleed tile
"""
import io, re, shutil
from pathlib import Path
import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "assets"
master = (A / "favicon.svg").read_text()


def full_bleed(svg, shrink=1.0):
    """Square corners, and optionally shrink the emblem toward the centre."""
    svg = re.sub(r'(<rect width="64" height="64") rx="[\d.]+"', r"\1", svg, count=1)
    if shrink != 1.0:
        off = 32 * (1 - shrink)
        svg = re.sub(r'(<rect width="64" height="64"[^>]*/>)(.*)</svg>',
                     lambda m: f'{m.group(1)}<g transform="translate({off:g} {off:g}) scale({shrink:g})">{m.group(2)}</g></svg>',
                     svg, count=1, flags=re.S)
    return svg


def png(svg, size):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=size, output_height=size))).convert("RGBA")


png(master, 192).save(A / "icon-192.png", optimize=True)
png(master, 512).save(A / "icon-512.png", optimize=True)
png(full_bleed(master), 180).convert("RGB").save(A / "apple-touch-icon.png", optimize=True)
shutil.copyfile(A / "apple-touch-icon.png", ROOT / "apple-touch-icon.png")
png(full_bleed(master, 0.8), 512).save(A / "icon-maskable-512.png", optimize=True)
sizes = [16, 32, 48]
frames = [png(master, s) for s in sizes]
frames[-1].save(ROOT / "favicon.ico", format="ICO", sizes=[(s, s) for s in sizes], append_images=frames[:-1])
print("icons written")
