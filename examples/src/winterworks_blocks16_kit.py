"""The toolkit of winterworks_blocks16.py (every Winterworks block texture, 16 x 16 per face, vanilla style).

    python examples/src/winterworks_blocks16.py                    # write every block texture into the mod
    python examples/src/winterworks_blocks16.py --only amber_block,end_sand
    python examples/src/winterworks_blocks16.py --sheet out.png     # also a contact sheet, each texture tiled 3 x 3
    python examples/src/winterworks_blocks16.py --sample docs/screenshots/blocks16_sample.png

This script is the source of truth for textures/block: it runs after (and overrides) the older per-area art scripts
(winterworks_*_art.py, *_pixels.py, ocean_farm_blocks.py), whose block textures it replaces.

How the textures are made (rule-based pixel art, no per-pixel noise):

* Every texture is drawn in palette indices on a ramp of 4-8 colours (dark -> light), as vanilla's are, and only
  converted to RGB at the end, so no texture has stray in-between colours.
* Stone, sand, ice and the like are **clusters**: the 16 x 16 torus is cut into irregular cells (a Voronoi partition of
  evenly spread points, stretched for strata or grain), each cell gets one shade, and each cell edge facing the light
  (top, left) is raised one step and each edge facing away lowered one step: the blobby, bevelled look of vanilla's
  tuff, deepslate and end stone. Because the cells live on a torus every texture tiles seamlessly.
* Bricks, tiles and polished blocks are **layouts**: rectangles with a 1 px mortar or bevel, a highlight row and column
  on the lit sides, a shadow row and column on the far sides, the material's clusters inside at low contrast.
* Planks, logs, glass, rails and plants follow vanilla's construction (four 4 px boards; bark strips and growth
  rings; a 1 px frame with two glints; hand-placed ASCII sprites) with our palettes and motifs.
* Feature pixels (fossils, glints, inclusions, crystals) are hand-placed ASCII stamps.

Light comes from the top-left; nothing has a black outline; no zigzag or sawtooth trims.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"
BLOCK = ASSETS / "textures/block"

TEXTURES = {}   # name -> (function, vanilla references studied for style)


def tex(name, refs=()):
    def wrap(fn):
        TEXTURES[name] = (fn, tuple(refs))
        return fn
    return wrap


# ====================================================================== colours
def hexrgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def ramp(*cols):
    return [hexrgb(c) for c in cols]


# ====================================================================== canvas
class Canvas:
    """A W x H grid of ramp indices (-1 = transparent) plus an optional alpha per index."""

    def __init__(self, pal, w=16, h=16, fill=0, alpha=None):
        self.pal = pal
        self.w, self.h = w, h
        self.a = np.full((h, w), fill, dtype=int)
        self.alpha = alpha or {}

    def copy(self):
        c = Canvas(self.pal, self.w, self.h, alpha=dict(self.alpha))
        c.a = self.a.copy()
        return c

    def get(self, x, y):
        return self.a[y % self.h, x % self.w]

    def set(self, x, y, i):
        if i is None:
            return
        self.a[y % self.h, x % self.w] = max(-1, min(len(self.pal) - 1, i))

    def add(self, x, y, d):
        v = self.get(x, y)
        if v >= 0:
            self.set(x, y, max(0, v + d))

    def clamp(self, lo=0, hi=None):
        hi = len(self.pal) - 1 if hi is None else hi
        m = self.a >= 0
        self.a[m] = np.clip(self.a[m], lo, hi)
        return self

    def stamp(self, x0, y0, grid, key, wrap=True):
        """Hand-placed pixels: an ASCII grid, `key` maps characters to ramp indices, '+n'/'-n' strings to relative
        steps, '.' or missing characters leave the pixel alone."""
        for j, row in enumerate(grid):
            for i, ch in enumerate(row):
                if ch not in key:
                    continue
                v = key[ch]
                x, y = x0 + i, y0 + j
                if not wrap and not (0 <= x < self.w and 0 <= y < self.h):
                    continue
                if isinstance(v, str):
                    self.add(x, y, int(v))
                else:
                    self.set(x, y, v)
        return self

    def image(self):
        im = Image.new("RGBA", (self.w, self.h))
        px = im.load()
        for y in range(self.h):
            for x in range(self.w):
                i = self.a[y, x]
                if i < 0:
                    px[x, y] = (0, 0, 0, 0)
                else:
                    px[x, y] = self.pal[i] + (self.alpha.get(int(i), 255),)
        return im


# ====================================================================== clusters
def spread_points(rng, n, w=16, h=16, sx=1.0, sy=1.0, tries=60):
    """n points spread evenly on the w x h torus (best-candidate sampling, the distance stretched by sx, sy)."""
    pts = [(rng.uniform(0, w), rng.uniform(0, h))]
    while len(pts) < n:
        best, bd = None, -1.0
        for _ in range(tries):
            p = (rng.uniform(0, w), rng.uniform(0, h))
            d = min(_tdist(p, q, w, h, sx, sy) for q in pts)
            if d > bd:
                best, bd = p, d
        pts.append(best)
    return pts


def _tdist(p, q, w, h, sx, sy):
    dx = abs(p[0] - q[0]); dx = min(dx, w - dx)
    dy = abs(p[1] - q[1]); dy = min(dy, h - dy)
    return (dx * sx) ** 2 + (dy * sy) ** 2


def cells(rng, n, w=16, h=16, sx=1.0, sy=1.0, pts=None):
    """Labels of a Voronoi partition of the torus into n cells (sx > sy: cells long in y; sy > sx: long in x)."""
    pts = pts or spread_points(rng, n, w, h, sx, sy)
    lab = np.zeros((h, w), dtype=int)
    for y in range(h):
        for x in range(w):
            c = (x + 0.5, y + 0.5)
            lab[y, x] = min(range(len(pts)), key=lambda k: _tdist(c, pts[k], w, h, sx, sy))
    return lab


def cluster_fill(cv, rng, lab, shades, weights=None, bevel=1, mask=None, edge_lr=True):
    """Each cell one shade (drawn from `shades` with `weights`), edges facing the light raised by `bevel`, edges
    facing away lowered. `mask` (bool array) limits the pixels written."""
    n = lab.max() + 1
    w = np.array(weights or [1] * len(shades), dtype=float)
    val = {k: int(rng.choice(shades, p=w / w.sum())) for k in range(n)}
    H, W = lab.shape
    for y in range(H):
        for x in range(W):
            if mask is not None and not mask[y, x]:
                continue
            k = lab[y, x]
            v = val[k]
            up, dn = lab[(y - 1) % H, x], lab[(y + 1) % H, x]
            lf, rt = lab[y, (x - 1) % W], lab[y, (x + 1) % W]
            if bevel:
                if up != k and val[up] <= v:
                    v += bevel
                elif dn != k and val[dn] >= v:
                    v -= bevel
                elif edge_lr and lf != k and val[lf] < v:
                    v += bevel
                elif edge_lr and rt != k and val[rt] > v:
                    v -= bevel
            cv.a[y, x] = v
    return cv.clamp()


def scatter(cv, rng, n, idx, mind=3.0, mask=None, rel=False, shape=None, key=None):
    """n single pixels (or `shape` stamps) evenly spread (at least `mind` apart on the torus). idx: an index or, with
    rel, a step added to what is there."""
    pts = []
    tries = 0
    while len(pts) < n and tries < 4000:
        tries += 1
        p = (int(rng.integers(0, cv.w)), int(rng.integers(0, cv.h)))
        if mask is not None and not mask[p[1], p[0]]:
            continue
        if all(_tdist(p, q, cv.w, cv.h, 1, 1) >= mind * mind for q in pts):
            pts.append(p)
    for x, y in pts:
        if shape:
            cv.stamp(x, y, shape, key)
        elif rel:
            cv.add(x, y, idx)
        else:
            cv.set(x, y, idx)
    return pts


def periodic_field(rng, w=16, h=16, terms=3, fmax=2, amp=1.0):
    """A smooth field that tiles: a sum of a few sines with integer frequencies on the torus."""
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    f = np.zeros((h, w))
    for _ in range(terms):
        fx, fy = int(rng.integers(0, fmax + 1)), int(rng.integers(0, fmax + 1))
        if fx == 0 and fy == 0:
            fx = 1
        ph = rng.uniform(0, 2 * math.pi)
        f += math.sin(0) + np.sin(2 * math.pi * (fx * xx / w + fy * yy / h) + ph) * rng.uniform(0.5, 1.0)
    f /= max(1e-6, np.abs(f).max())
    return f * amp


# ====================================================================== layouts
def brick_rects(rows, offsets=None, w=16):
    """Courses of bricks: rows = [(y0, height, [x starts])]; each brick runs to the next start (wrapping)."""
    rects = []
    for y0, hgt, xs in rows:
        xs = sorted(xs)
        for i, x in enumerate(xs):
            nx = xs[(i + 1) % len(xs)] + (w if i + 1 == len(xs) else 0)
            rects.append((x, y0, nx - x, hgt))
    return rects


def masonry(cv, rects, mortar, hi=1, lo=-1, top=True, left=True, bottom=True, right=True, mortar_rows=True,
            mortar_cols=True, inner=None):
    """Bricks: each rect's last row and column are mortar (index `mortar`); the face's top row and left column are
    raised by hi, its bottom row and right column (inside the mortar) lowered by lo. `inner(cv, x, y, w, h)` paints
    each face first (defaults to what is already there)."""
    base = cv.a.copy()
    for (x0, y0, bw, bh) in rects:
        fw, fh = bw - (1 if mortar_cols else 0), bh - (1 if mortar_rows else 0)
        if inner:
            inner(cv, x0, y0, fw, fh)
        for j in range(bh):
            for i in range(bw):
                x, y = x0 + i, y0 + j
                if (mortar_cols and i == bw - 1) or (mortar_rows and j == bh - 1):
                    cv.set(x, y, mortar)
                    continue
                if top and j == 0:
                    cv.add(x, y, hi)
                elif bottom and j == fh - 1:
                    cv.add(x, y, lo)
                elif left and i == 0:
                    cv.add(x, y, hi)
                elif right and i == fw - 1:
                    cv.add(x, y, lo)
    return cv.clamp()


def frame_bevel(cv, x0, y0, w, h, hi=1, lo=-1, corner=None):
    """A 1 px bevel round a rectangle: top and left raised, bottom and right lowered."""
    for i in range(w):
        cv.add(x0 + i, y0, hi)
        cv.add(x0 + i, y0 + h - 1, lo)
    for j in range(1, h - 1):
        cv.add(x0, y0 + j, hi)
        cv.add(x0 + w - 1, y0 + j, lo)
    return cv.clamp()


def crack(cv, path, dark, light=None):
    """A crack: a hand-given polyline of pixels in `dark`, each with a lit pixel below-right if `light` is set."""
    for (x, y) in path:
        cv.set(x, y, dark)
    if light is not None:
        ps = set((x % cv.w, y % cv.h) for x, y in path)
        for (x, y) in path:
            q = ((x + 1) % cv.w, (y + 1) % cv.h)
            if q not in ps and cv.get(*q) >= 0:
                cv.add(q[0], q[1], light)
    return cv


def walk(start, steps):
    """A pixel path from a start and a string of moves (r l u d, and 1-9 repeats the next move)."""
    x, y = start
    out = [(x, y)]
    n = 1
    for ch in steps:
        if ch.isdigit():
            n = int(ch)
            continue
        for _ in range(n):
            if ch == "r": x += 1
            elif ch == "l": x -= 1
            elif ch == "u": y -= 1
            elif ch == "d": y += 1
            elif ch == "R": x += 1; y += 1      # diagonal down-right
            elif ch == "L": x -= 1; y += 1      # diagonal down-left
            elif ch == "U": x += 1; y -= 1      # diagonal up-right
            out.append((x, y))
        n = 1
    return out


# ====================================================================== output
def frames_image(frames):
    w, h = frames[0].size
    im = Image.new("RGBA", (w, h * len(frames)))
    for k, f in enumerate(frames):
        im.paste(f, (0, k * h))
    return im


def build(name):
    fn, _ = TEXTURES[name]
    out = fn()
    meta = None
    if isinstance(out, tuple):
        out, meta = out
    if isinstance(out, list):
        out = frames_image([c.image() if isinstance(c, Canvas) else c for c in out])
    elif isinstance(out, Canvas):
        out = out.image()
    return out, meta


def write(name, im, meta):
    BLOCK.mkdir(parents=True, exist_ok=True)
    im.save(BLOCK / f"{name}.png")
    mp = BLOCK / f"{name}.png.mcmeta"
    if meta:
        mp.write_text(json.dumps(meta, indent=2) + "\n")
    elif mp.exists():
        mp.unlink()


def tiled(im, n=3, scale=4):
    w = im.width
    f = im.crop((0, 0, w, w))
    t = Image.new("RGBA", (w * n, w * n))
    for i in range(n):
        for j in range(n):
            t.paste(f, (i * w, j * w))
    return t.resize((t.width * scale, t.height * scale), Image.NEAREST)


def sheet(names, dst, cols=4, scale=4, refs_dir=None, refs_per=5):
    """Each texture tiled 3 x 3 (64 px a block); with refs_dir, the vanilla textures it was studied against beside it
    (for a private comparison only: the committed sheets never contain vanilla pixels)."""
    cells_ = []
    for n in names:
        im, _ = build(n)
        row = [(n, tiled(im, 3, scale))]
        if refs_dir:
            for r in TEXTURES[n][1][:refs_per]:
                p = Path(refs_dir) / f"{r}.png"
                if p.exists():
                    row.append((r, tiled(Image.open(p).convert("RGBA"), 3, scale)))
        cells_.append(row)
    cw = 48 * scale + 8
    per_row = max(len(r) for r in cells_) if refs_dir else cols
    if refs_dir:
        W, H = per_row * cw + 16, len(cells_) * (cw + 18) + 8
    else:
        W, H = cols * cw + 16, ((len(cells_) + cols - 1) // cols) * (cw + 18) + 8
    out = Image.new("RGB", (W, H), (34, 36, 44))
    d = ImageDraw.Draw(out)
    for k, row in enumerate(cells_):
        for j, (label, im) in enumerate(row):
            if refs_dir:
                x, y = 8 + j * cw, 8 + k * (cw + 18)
            else:
                x, y = 8 + (k % cols) * cw, 8 + (k // cols) * (cw + 18)
            bg = Image.new("RGBA", im.size, (140, 176, 206, 255))
            bg.alpha_composite(im)
            out.paste(bg.convert("RGB"), (x, y))
            d.text((x, y + im.height + 3), label if j == 0 or not refs_dir else "vanilla: " + label,
                   fill=(235, 235, 235) if j == 0 else (170, 170, 170))
    out.save(dst)
    return out.size


