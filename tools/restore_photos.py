#!/usr/bin/env python3
"""Restore the portrait photos scanned from the 1978 Kulavruttanta.

For every photo in source/gharane/<n>/photos/<name>.jpg this writes
source/gharane/<n>/photos/enhanced/<name>.jpg and never touches the original.

Steps, in order:
  1. find the printed photo on the scan, straighten it (deskew) and trim the paper margin
  2. remove the printing screen / scan noise
  3. upscale 4x with Real-ESRGAN, then fit to a common size (long side LONG_SIDE px)
  4. face restoration (CodeFormer at fidelity 0.7, blended 85% so faces stay theirs)
  5. colorize with DeOldify (stable), keeping the original brightness (only colour is added)
  6. add the scan's own fine detail back (sharpness, real grain), light sharpening, consistent tone

Models (ONNX) are read from $MODELS (default ~/models): real_esrgan_x4.onnx,
deoldify_stable.onnx, and for faces codeformer.onnx + yoloface_8n.onnx. They come from
https://github.com/facefusion/facefusion-assets/releases (models-3.0.0).

Usage:
  python3 tools/restore_photos.py                 # every photo that has no enhanced copy yet
  python3 tools/restore_photos.py FILE [FILE...]  # just these
  options: --force (redo), --no-faces (skip CodeFormer: use for deities and paintings),
           --colour-only (real photographs, not halftone prints), --out DIR (write elsewhere, for samples)

The intro images of the articles are done by hand with the right options:
  python3 tools/restore_photos.py source/articles/intro/image{8,9,15,16,18,21}.png
  python3 tools/restore_photos.py --no-faces source/articles/intro/image{3,5,6,7,12,13,14,19,20,25}.png
  python3 tools/restore_photos.py --colour-only source/articles/img/velneshwar-*.jpg
"""
import argparse, os, sys, time, zlib
from pathlib import Path
import numpy as np
import cv2
import onnxruntime as ort

ROOT = Path(__file__).resolve().parent.parent
MODELS = Path(os.environ.get("MODELS", Path.home() / "models"))
LONG_SIDE = 1200
_sessions = {}
# pages of text, not photographs: shown only as the original scan
SKIP = {"microwriting.jpg", "supp-gurucharitra-page.jpg"}


def sess(name):
    if name not in _sessions:
        o = ort.SessionOptions()
        o.intra_op_num_threads = os.cpu_count()
        _sessions[name] = ort.InferenceSession(str(MODELS / f"{name}.onnx"), o, providers=["CPUExecutionProvider"])
    return _sessions[name]


# ---------- 1. find, straighten and trim the photo ----------
def straighten(gray):
    h, w = gray.shape
    pad = 20
    g = cv2.copyMakeBorder(gray, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=255)
    mask = (cv2.GaussianBlur(g, (9, 9), 0) < 242).astype(np.uint8) * 255
    k = max(5, min(h, w) // 25)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return gray, 0.0
    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.4 * h * w:
        return gray, 0.0
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(c)
    while ang > 45:  # OpenCV versions disagree on the angle range: bring it to [-45, 45]
        ang -= 90
        rw, rh = rh, rw
    while ang < -45:
        ang += 90
        rw, rh = rh, rw
    if abs(ang) > 10:  # not a tilt, something odd: leave it alone
        ang = 0.0
    # only trust the rectangle when the photo's outline really is a rectangle;
    # pale corners (white shirts, faded sky) otherwise make it cut people off
    if cv2.contourArea(c) < 0.97 * rw * rh:
        x, y, bw, bh = cv2.boundingRect(c)
        return g[y + 2:y + bh - 2, x + 2:x + bw - 2], 0.0
    M = cv2.getRotationMatrix2D((cx, cy), ang, 1.0)
    rot = cv2.warpAffine(g, M, g.shape[::-1], flags=cv2.INTER_CUBIC, borderValue=255)
    x0, y0 = int(round(cx - rw / 2)), int(round(cy - rh / 2))
    x1, y1 = int(round(cx + rw / 2)), int(round(cy + rh / 2))
    inset = 3 if abs(ang) < 0.3 else 3 + int(np.ceil(abs(np.sin(np.radians(ang))) * 4))
    crop = rot[max(0, y0 + inset):y1 - inset, max(0, x0 + inset):x1 - inset]
    if crop.size < 0.4 * h * w:
        return gray, 0.0
    return crop, ang


# ---------- 2. descreen ----------
def descreen(gray):
    # the book was printed with a halftone screen and scanned at 160 ppi, so the
    # "pixels" are mostly pure black or white dots: blur them back into tones first
    g = cv2.GaussianBlur(gray, (0, 0), 2.0)
    return cv2.fastNlMeansDenoising(g, None, h=4, templateWindowSize=7, searchWindowSize=21)


# ---------- 3. upscale ----------
def esrgan(gray, tile=256, overlap=16):
    s = sess("real_esrgan_x4")
    img = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB).astype(np.float32) / 255
    h, w, _ = img.shape
    out = np.zeros((h * 4, w * 4, 3), np.float32)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            ya, xa = max(0, y - overlap), max(0, x - overlap)
            yb, xb = min(h, y + tile + overlap), min(w, x + tile + overlap)
            t = img[ya:yb, xa:xb].transpose(2, 0, 1)[None]
            r = s.run(None, {s.get_inputs()[0].name: t})[0][0].transpose(1, 2, 0)
            oy, ox = (y - ya) * 4, (x - xa) * 4
            th, tw = (min(y + tile, h) - y) * 4, (min(x + tile, w) - x) * 4
            out[y * 4:y * 4 + th, x * 4:x * 4 + tw] = r[oy:oy + th, ox:ox + tw]
    out = np.clip(out, 0, 1)
    g = cv2.cvtColor((out * 255).round().astype(np.uint8), cv2.COLOR_RGB2GRAY)
    sc = LONG_SIDE / max(g.shape)
    return cv2.resize(g, (round(g.shape[1] * sc), round(g.shape[0] * sc)), interpolation=cv2.INTER_AREA)


# ---------- 4. faces ----------
FFHQ_5 = np.array([[192.98138, 239.94708], [318.90277, 240.1936], [256.63416, 314.01935],
                   [201.26117, 371.41043], [313.08905, 371.15118]], np.float32)


def detect_faces(bgr):
    s = sess("yoloface_8n")
    h, w = bgr.shape[:2]
    sc = 640 / max(h, w)
    rs = cv2.resize(bgr, (round(w * sc), round(h * sc)))
    canvas = np.zeros((640, 640, 3), np.uint8)
    canvas[:rs.shape[0], :rs.shape[1]] = rs
    t = ((canvas[:, :, ::-1].astype(np.float32) - 127.5) / 128).transpose(2, 0, 1)[None]
    pred = s.run(None, {s.get_inputs()[0].name: t})[0][0].T  # N x 20
    keep = pred[:, 4] > 0.5
    pred = pred[keep]
    if not len(pred):
        return []
    boxes = np.stack([pred[:, 0] - pred[:, 2] / 2, pred[:, 1] - pred[:, 3] / 2, pred[:, 2], pred[:, 3]], 1)
    idx = cv2.dnn.NMSBoxes(boxes.tolist(), pred[:, 4].tolist(), 0.5, 0.4)
    faces = []
    for i in np.array(idx).flatten():
        kps = pred[i, 5:].reshape(5, 3)[:, :2] / sc
        faces.append((boxes[i] / sc, kps))
    return faces


def restore_faces(gray, weight=0.7, blend=0.85):
    bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    out = bgr.astype(np.float32)
    fmask = np.zeros(gray.shape, np.float32)
    s = sess("codeformer")
    for box, kps in detect_faces(bgr):
        if box[2] < 24:
            continue
        M, _ = cv2.estimateAffinePartial2D(kps, FFHQ_5, method=cv2.LMEDS)
        crop = cv2.warpAffine(bgr, M, (512, 512), borderMode=cv2.BORDER_REFLECT)
        t = ((crop[:, :, ::-1].astype(np.float32) / 255 - 0.5) / 0.5).transpose(2, 0, 1)[None]
        r = s.run(None, {"input": t, "weight": np.array(weight, np.float64)})[0][0]
        r = ((np.clip(r, -1, 1) + 1) / 2 * 255).transpose(1, 2, 0)[:, :, ::-1]
        r = cv2.cvtColor(cv2.cvtColor(r.astype(np.uint8), cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        mask = np.zeros((512, 512), np.float32)
        cv2.rectangle(mask, (40, 40), (472, 472), 1, -1)
        mask = cv2.GaussianBlur(mask, (0, 0), 25)
        Mi = cv2.invertAffineTransform(M)
        h, w = gray.shape
        back = cv2.warpAffine(r, Mi, (w, h), flags=cv2.INTER_CUBIC).astype(np.float32)
        m = cv2.warpAffine(mask, Mi, (w, h))[:, :, None] * blend
        out = out * (1 - m) + back * m
        skin = np.zeros((512, 512), np.float32)  # just the face itself, not hair or background
        cv2.ellipse(skin, (256, 300), (130, 170), 0, 0, 360, 1, -1)
        skin = cv2.GaussianBlur(skin, (0, 0), 12)
        fmask = np.maximum(fmask, cv2.warpAffine(skin, Mi, (w, h)))
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY), fmask


# ---------- 5. colorize ----------
SKIN_AB = np.array([12.0, 17.0], np.float32)  # a warm, medium skin tone in Lab a/b


def colorize(gray, fmask=None, size=384, sat=0.75, max_chroma=24, warm=(1.5, 4.0)):
    """DeOldify 'stable' (the portrait model) predicts colour; we keep only its colour
    channels and put back our own brightness, so no detail is invented here."""
    s = sess("deoldify_stable")
    rgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
    x = cv2.resize(rgb, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32)
    y = s.run(None, {"input": x.transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)
    ab = cv2.cvtColor(np.clip(y, 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2LAB)[..., 1:]
    ab = cv2.resize(ab, (gray.shape[1], gray.shape[0]), interpolation=cv2.INTER_CUBIC)
    a, b = ab[..., 0], ab[..., 1]
    mag = (a > 0) & (b < 0)  # pink/purple casts are almost always the model guessing on print noise
    ab = np.stack([np.where(mag, a * 0.35, a), np.where(mag, b * 0.35, b)], -1) * sat
    c = np.linalg.norm(ab, axis=-1, keepdims=True)
    ab = cv2.GaussianBlur(ab * np.minimum(1, max_chroma / np.maximum(c, 1e-6)), (0, 0), 4)
    # take out most of any overall colour cast (whole photo gone yellow or olive)
    ab = ab - 0.7 * np.median(ab.reshape(-1, 2), axis=0)
    # greens are rare in these studio portraits; olive/grey-green walls are the model guessing
    ab[..., 0] = np.where(ab[..., 0] < 0, ab[..., 0] * 0.4, ab[..., 0])
    if fmask is not None and fmask.any():  # faces: pull halfway toward a natural skin tone
        L0 = cv2.cvtColor(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 0]
        lit = np.clip((L0 - 25) / 20, 0, 1)  # skin, not dark hair, eyes or moustache
        m = (fmask * lit * 0.5)[..., None]
        ab = ab * (1 - m) + SKIN_AB * m
    ab = ab + np.array(warm, np.float32)  # a slight warm cast, like an old print
    bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR).astype(np.float32) / 255
    L = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)[:, :, :1]
    out = cv2.cvtColor(np.concatenate([L, ab], 2), cv2.COLOR_LAB2BGR)
    return (np.clip(out, 0, 1) * 255).round().astype(np.uint8)


# ---------- 6. detail, sharpness, consistent tone ----------
def add_detail(base, orig, amount, sigma=3.0):
    o = cv2.resize(orig, base.shape[::-1], interpolation=cv2.INTER_CUBIC).astype(np.float32)
    hp = cv2.GaussianBlur(o - cv2.GaussianBlur(o, (0, 0), sigma), (0, 0), 0.8)
    return np.clip(base.astype(np.float32) + np.asarray(amount, np.float32) * hp, 0, 255).astype(np.uint8)


def sharpen(gray, amount, sigma):
    return cv2.addWeighted(gray, 1 + amount, cv2.GaussianBlur(gray, (0, 0), sigma), -amount, 0)



def grain(gray, strength=3.5, seed=0):
    """Fine photographic grain so cleaned areas read as a photo, not a painting."""
    n = np.random.default_rng(seed).normal(0, strength, gray.shape).astype(np.float32)
    return np.clip(gray.astype(np.float32) + cv2.GaussianBlur(n, (0, 0), 0.7), 0, 255).astype(np.uint8)



def tone(gray):
    lo, hi = np.percentile(gray, [0.5, 99.5])
    g = np.clip((gray.astype(np.float32) - lo) / max(1, hi - lo), 0, 1)
    g = (g * 235 + 10).astype(np.uint8)  # keep a little room so whites are not blown
    return cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8)).apply(g)


def process(src, dst, faces=False, colour_only=False):
    gray = cv2.imread(str(src), cv2.IMREAD_GRAYSCALE)
    if colour_only:  # a real photograph, not a halftone print: only add colour
        col = colorize(tone(gray))
        dst.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(dst), col, [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
        return 0.0
    crop, ang = straighten(gray)
    g = descreen(crop)
    sc = LONG_SIDE / max(g.shape)
    soft = cv2.resize(g, (round(g.shape[1] * sc), round(g.shape[0] * sc)), interpolation=cv2.INTER_CUBIC)
    g = esrgan(g)
    # half Real-ESRGAN, half plain enlargement: keeps the detail without the "painted" look
    g = cv2.addWeighted(g, 0.5, cv2.resize(soft, g.shape[::-1]), 0.5, 0)
    fmask = None
    if faces:
        g, fmask = restore_faces(g)
    # put the scan's own fine detail back on top: it keeps the photo as sharp as the
    # original and reads as photographic grain instead of a smooth "painted" surface.
    # Less of it on restored faces, where it would only bring back the printing dots.
    amount = 0.35 if fmask is None else 0.35 * (1 - 0.6 * fmask)
    g = tone(sharpen(add_detail(g, crop, amount), 0.6, 1.2))
    col = colorize(g, fmask)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(dst), col, [cv2.IMWRITE_JPEG_QUALITY, 88, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
    return ang


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-faces", dest="faces", action="store_false")
    ap.add_argument("--colour-only", action="store_true", help="photographs that are not halftone prints")
    ap.add_argument("--out")
    a = ap.parse_args()
    files = [Path(f) for f in a.files] or sorted(ROOT.glob("source/gharane/*/photos/*.jpg"))
    for f in files:
        if f.name in SKIP:
            continue
        dst = Path(a.out) / f"{f.parent.parent.name}-{f.stem}.jpg" if a.out else f.parent / "enhanced" / f"{f.stem}.jpg"
        if dst.exists() and not a.force:
            continue
        t = time.time()
        ang = process(f, dst, a.faces, a.colour_only)
        print(f"{f.relative_to(ROOT) if f.is_absolute() else f}  tilt {ang:+.1f}°  {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
