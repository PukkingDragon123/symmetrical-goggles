#!/usr/bin/env python3
"""Winterworks pixel art for the pearls, sea glass and hermit crabs (mods/winterworks/docs/OCEAN_UPDATE.md section 13).

    python examples/src/winterworks_ocean_farm_art.py                 # write the PNGs into the mod
    python examples/src/winterworks_ocean_farm_art.py --preview DIR   # also an 8x contact sheet in DIR

* Item icons are 32 x 32 (the newer icon standard): the pearl, the Pearl Compass (32 needle frames), the Pearl Necklace,
  Shell Fragments, Shell Grit and four sea glass pebbles. Drawn from shapes (circles, ellipses, polygons) and lit from
  the top left: every form is shaded by its own normal into a hand-picked hue-shifted ramp (cool shadows, warm lights),
  a catch-light where light would catch, never a black outline (a form's edge is a darker step of its own ramp only
  where it turns away from the light), no anti-aliasing, no noise soup, no saw-tooth edges.
* Block textures that sit beside vanilla's are 16 x 16: polished nacre (2 x 2 iridescent tiles), nacre bricks, four
  frosted sea glasses and their pane edges, greenhouse glass and its pane edge, and the speckled grit laid over
  vanilla's farmland for Enriched Farmland. Each tiles evenly.
* Particles (frame sequences): filtered_water (4 glints), sprinkler_mist (6 puffs), sprinkler_drop (2 falling + splash).
* textures/entity/pearl_necklace.png (32 x 32): the worn necklace's pearls and pendant (client.oceanfarm.NecklaceRenderer).
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ASSETS = os.path.join(ROOT, "mods", "winterworks", "src", "main", "resources", "assets", "winterworks", "textures")
OUT: dict[str, Image.Image] = {}


def hexes(*cs):
    return np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in cs], np.int32)


R = {
    "pearl": hexes("#5f587a", "#7e7899", "#a19cbb", "#c3c0d8", "#dddcea", "#efeef4", "#fbf9f8", "#ffffff"),
    "blush": hexes("#a7889c", "#c8a7b6", "#e2c6cd", "#f3dfe0"),
    "aqua": hexes("#7fa3b4", "#a2c5cf", "#c5e1e2"),
    "gold": hexes("#4b2a0c", "#71431a", "#9a6423", "#c18a31", "#dcb04c", "#efd27c", "#fbeeb2"),
    "dial": hexes("#6c6d8e", "#8f93b0", "#b4bccf", "#d2dde3", "#e8efee", "#f8f7f4"),
    "teal": hexes("#0f3a44", "#195b66", "#24808a", "#3aa6a8", "#6ccbc4"),
    "coral": hexes("#5a1c1a", "#8a2f26", "#b8493a", "#da6f5a", "#f09a85"),
    "string": hexes("#6b5a4a", "#9b8a74"),
    "shell": hexes("#6a4a40", "#8f6a5c", "#b08a78", "#cbab98", "#e1c8b6", "#f1e0d0", "#fcf3ea"),
    "rose": hexes("#8e5462", "#b77482", "#d898a2", "#ecbcc0", "#f8dcdc"),
    "lilac": hexes("#6e6290", "#9488b5", "#b9b0d4", "#d9d4ea"),
    "grit": hexes("#6a5a4c", "#8b7a68", "#ab9a86", "#c8b8a2", "#e0d3bf", "#f2e9da", "#fffaf0"),
}
GLASS = {
    "green": hexes("#1f3f2d", "#2d5a3e", "#427752", "#5d9568", "#7fb283", "#a5cba2", "#cbe4c6", "#eef8ea"),
    "aqua": hexes("#1c3f46", "#2a5d64", "#3e7d87", "#5b9fa6", "#80bdc1", "#a8d6d6", "#cfeeec", "#f0fbfa"),
    "amber": hexes("#47290e", "#6a3d13", "#8f571c", "#b3752a", "#cd9542", "#e2b768", "#f1d69a", "#fdf1d4"),
    "white": hexes("#59615f", "#78817f", "#98a09d", "#b6beba", "#d0d6d2", "#e4e9e5", "#f3f6f3", "#ffffff"),
}
LIGHT = np.array([-0.55, -0.62, 0.56])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


# ====================================================================== drawing helpers
class Canvas:
    """An RGBA canvas; `paint` writes ramp colours where a mask is set."""

    def __init__(self, w, h=None):
        self.w, self.h = w, h or w
        self.a = np.zeros((self.h, self.w, 4), np.uint8)
        self.y, self.x = np.mgrid[0:self.h, 0:self.w] + 0.5

    def paint(self, mask, ramp, idx, alpha=255):
        idx = np.clip(np.round(idx).astype(int), 0, len(ramp) - 1)
        col = ramp[idx]
        m = mask.astype(bool)
        self.a[m, :3] = col[m]
        self.a[m, 3] = alpha if np.isscalar(alpha) else alpha[m]

    def px(self, x, y, rgb, a=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x, :3] = rgb
            self.a[y, x, 3] = a

    def img(self):
        return Image.fromarray(self.a, "RGBA")


def sphere(c, cx, cy, r, ramp, lo=0.0, hi=None, sheen=None, rim_dark=True, ry=None):
    """A lit sphere (or ellipsoid with `ry`) painted into canvas `c`; returns its mask."""
    ry = ry or r
    hi = len(ramp) - 1 if hi is None else hi
    dx, dy = (c.x - cx) / r, (c.y - cy) / ry
    d2 = dx * dx + dy * dy
    m = d2 <= 1.0
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    lam = np.clip(dx * LIGHT[0] + dy * LIGHT[1] + nz * LIGHT[2], 0, 1)
    tone = lo + (hi - lo) * (0.18 + 0.82 * lam ** 0.9)
    if rim_dark:   # the edge turning away from the light: one step darker of its own ramp
        edge = m & (d2 > 0.72) & (dx + dy > 0.2)
        tone = np.where(edge, tone - 1, tone)
    c.paint(m, ramp, tone)
    if sheen is not None:   # an iridescent band across the lower half, in a second ramp
        band = m & (d2 > 0.35) & (d2 < 0.8) & (dy > 0.15) & (dx < 0.55)
        c.paint(band, sheen, np.clip(lam * len(sheen), 0, len(sheen) - 1))
    return m


def glint(c, x, y, rgb=(255, 255, 255), size=1):
    """A catch-light: a pixel, or a 2 x 2 with a softer corner."""
    c.px(x, y, rgb)
    if size > 1:
        c.px(x + 1, y, rgb)
        c.px(x, y + 1, rgb)


def poly_mask(c, pts):
    """A filled polygon (points in pixel units)."""
    pts = np.array(pts, float)
    m = np.zeros((c.h, c.w), bool)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cond = ((y0 <= c.y) & (c.y < y1)) | ((y1 <= c.y) & (c.y < y0))
        xi = x0 + (c.y - y0) * (x1 - x0) / np.where(y1 - y0 == 0, 1e-9, y1 - y0)
        m ^= cond & (c.x < xi)
    return m


def shade_mask(c, m, ramp, lo, hi, ridge=None):
    """Shade an arbitrary flat-ish mask as a soft dome: height from the distance to its edge, lit from the top left."""
    dist = np.zeros(m.shape, float)
    cur = m.copy()
    k = 0
    while cur.any() and k < 20:
        dist[cur] += 1
        cur = cur & np.roll(cur, 1, 0) & np.roll(cur, -1, 0) & np.roll(cur, 1, 1) & np.roll(cur, -1, 1)
        k += 1
    h = np.sqrt(dist)
    gy, gx = np.gradient(h)
    nrm = np.stack([-gx, -gy, np.ones_like(h) * 0.9], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    lam = np.clip(nrm @ LIGHT, 0, 1)
    tone = lo + (hi - lo) * lam
    if ridge is not None:
        tone = tone + ridge
    c.paint(m, ramp, tone)
    return dist


# ====================================================================== items (32 x 32)
def pearl_icon():
    c = Canvas(32)
    # a soft shadow of the pearl's own colour underneath first, then the pearl
    sphere(c, 16.0, 17.0, 11.0, R["pearl"], lo=1.0, sheen=R["blush"])
    # a faint aqua flash on the far side and the catch-lights
    for x, y in ((22, 21), (23, 20), (21, 22)):
        c.px(x, y, R["aqua"][1])
    glint(c, 10, 10, size=2)
    c.px(12, 9, R["pearl"][6])
    c.px(9, 12, R["pearl"][6])
    c.px(13, 12, R["pearl"][7])
    return c.img()


def needle_frame(base, frame):
    """A compass frame: `base` with the needle turned (frame 16 points up, clockwise as frames go up). The needle is a
    clean pixel line (teal toward the target, coral behind) with a darker line along its shaded side for body."""
    c = Canvas(32)
    c.a[:] = np.array(base)
    th = math.radians((frame - 16) * 360 / 32)
    ux, uy = math.sin(th), -math.cos(th)
    cx, cy = 15.5, 16.5
    # the shaded side: perpendicular, toward the bottom right
    px_, py_ = -uy, ux
    if px_ * LIGHT[0] + py_ * LIGHT[1] > 0:
        px_, py_ = -px_, -py_
    seen = {}
    for t in np.arange(-5.0, 8.01, 0.1):
        p = (int(math.floor(cx + ux * t)), int(math.floor(cy + uy * t)))
        seen.setdefault(p, t)
    shade = {}
    for t in np.arange(-3.5, 5.51, 0.1):
        p = (int(math.floor(cx + ux * t - px_ * 0.9)), int(math.floor(cy + uy * t - py_ * 0.9)))
        if p not in seen:
            shade.setdefault(p, t)
    for (x, y), t in shade.items():
        c.px(x, y, R["teal"][1] if t > 0 else R["coral"][0])
    for (x, y), t in seen.items():
        if t > 0:
            c.px(x, y, R["teal"][4] if t > 6.6 else R["teal"][3])
        else:
            c.px(x, y, R["coral"][3] if t > -4.2 else R["coral"][2])
    sphere(c, cx, cy, 1.6, R["pearl"], lo=2.5, rim_dark=False)
    c.px(int(cx) - 1, int(cy) - 1, R["pearl"][7])
    return c.img()


def compass_base():
    c = Canvas(32)
    # gold rim, a ring of nacre, the pale dial, and a pearl set at the top
    sphere(c, 15.5, 16.5, 13.0, R["gold"], lo=1.0)
    ring = ((c.x - 15.5) ** 2 + (c.y - 16.5) ** 2) <= 11.0 ** 2
    dx, dy = (c.x - 15.5) / 11.0, (c.y - 16.5) / 11.0
    lam = np.clip(-dx * 0.6 - dy * 0.7 + 0.4, 0, 1)
    c.paint(ring, R["dial"], 1 + lam * 3)
    dial = ((c.x - 15.5) ** 2 + (c.y - 16.5) ** 2) <= 9.0 ** 2
    c.paint(dial, R["dial"], 2.6 + lam * 2.6)
    # a blush of mother-of-pearl in the dial's lower right
    blush = dial & (np.hypot(c.x - 20, c.y - 21) < 5.0)
    c.paint(blush, R["blush"], 2.2 + lam)
    # the four cardinal marks in gold
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        for rr in (7.6, 8.4):
            c.px(int(15.5 + math.sin(a) * rr), int(16.5 - math.cos(a) * rr), R["gold"][3 if ang in (0, 270) else 2])
    # the crown pearl
    sphere(c, 15.5, 3.6, 3.0, R["pearl"], lo=1.5, sheen=R["blush"])
    c.px(14, 2, R["pearl"][7])
    # bezel catch-light along the top left
    for a in np.linspace(math.radians(-150), math.radians(-100), 9):
        c.px(int(15.5 + math.cos(a) * 12.4), int(16.5 + math.sin(a) * 12.4), R["gold"][6])
    return c.img()


def necklace_icon():
    c = Canvas(32)
    # the string's path: a teardrop loop, clasp at the top, pendant at the bottom
    pts = []
    for i in range(17):
        u = i / 16.0
        a = math.pi * (0.62 + 1.76 * u)   # from the upper left round the bottom to the upper right
        x = 16 + math.cos(a) * 11.5
        y = 13 + math.sin(a) * 11.5 * (0.82 if math.sin(a) > 0 else 0.72)
        pts.append((x, y))
    # thread between the pearls
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for t in np.linspace(0, 1, 8):
            c.px(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), R["string"][1])
    for x0, y0 in [(10, 4), (22, 4)]:   # the two ends running up to the clasp
        for t in np.linspace(0, 1, 6):
            c.px(int(x0 + (16 - x0) * t * 0.9), int(y0 - 1.5 * t), R["string"][0])
    sphere(c, 16, 3, 1.8, R["gold"], lo=2.0, rim_dark=False)
    for k, (x, y) in enumerate(pts):
        if k in (7, 8, 9):
            continue
        sphere(c, x, y, 2.2, R["pearl"], lo=1.0, sheen=None)
        c.px(int(x - 0.8), int(y - 0.8), R["pearl"][7])
    # the scallop pendant at the bottom: a fan with ribs (soft, rounded lobes)
    px, py = 16.0, 25.0
    fan = ((c.x - px) ** 2 / 25 + (c.y - (py - 1)) ** 2 / 20 <= 1) & (c.y > py - 5)
    ribs = (np.round(np.degrees(np.arctan2(c.x - px, py + 3 - c.y)) / 16) % 2) == 0
    shade_mask(c, fan, R["shell"], 1.5, 6.0, ridge=np.where(ribs, 0.0, -0.9))
    sphere(c, px, py - 3.2, 1.7, R["pearl"], lo=2.0, rim_dark=False)
    c.px(int(px) - 1, int(py - 4), R["pearl"][7])
    return c.img()


def fragments_icon():
    c = Canvas(32)
    shards = [
        ([(3, 14), (12, 6), (17, 9), (15, 18), (7, 21)], R["shell"], 0.0),
        ([(16, 20), (24, 13), (29, 17), (27, 26), (19, 28)], R["rose"], 0.6),
        ([(12, 24), (16, 22), (18, 28), (13, 30)], R["shell"], 1.2),
        ([(19, 4), (26, 5), (25, 11), (20, 10)], R["lilac"], 1.8),
    ]
    for pts, ramp, ph in shards:
        m = poly_mask(c, pts)
        cx = np.mean([p[0] for p in pts]) - 6
        cy = np.mean([p[1] for p in pts]) - 8
        ridges = np.where(((np.hypot(c.x - cx, c.y - cy) + ph) % 2.6) < 0.9, -0.8, 0.3)
        shade_mask(c, m, ramp, 1.0, len(ramp) - 1.2, ridge=ridges)
        # the broken edge catches light on the top left, a pale nacre inner layer shows
        edge = m & ~(np.roll(m, 1, 0) & np.roll(m, 1, 1))
        c.paint(edge, ramp, np.full(m.shape, len(ramp) - 1.0))
    return c.img()


def grit_icon():
    c = Canvas(32)
    rng = np.random.default_rng(7)
    heap = ((c.x - 16) ** 2 / 13.5 ** 2 + (c.y - 24) ** 2 / 9.0 ** 2 <= 1) & (c.y <= 29)
    heap |= ((c.x - 15) ** 2 / 9 ** 2 + (c.y - 18) ** 2 / 8 ** 2 <= 1) & (c.y >= 11)
    shade_mask(c, heap, R["grit"], 1.0, 5.2)
    # grains: little rounded chips of shell in four tints, each with a lit corner (clusters, no single specks)
    ramps = [R["shell"], R["rose"], R["lilac"], R["grit"]]
    for _ in range(26):
        x, y = rng.integers(4, 28), rng.integers(10, 29)
        if not heap[y, x]:
            continue
        rp = ramps[rng.integers(0, 4)]
        lit = 0.55 - (y - 10) / 40
        for dx, dy, t in ((0, 0, 3.2), (1, 0, 2.2), (0, 1, 1.6), (1, 1, 1.0)):
            if heap[min(31, y + dy), min(31, x + dx)]:
                c.px(x + dx, y + dy, rp[int(np.clip(t + lit * 2, 0, len(rp) - 1))])
    return c.img()


def sea_glass_icon(colour):
    c = Canvas(32)
    g = GLASS[colour]
    stones = [(12.5, 18.5, 9.5, 6.8, 0.35), (22.0, 12.5, 6.3, 4.6, -0.5), (21.5, 24.0, 5.0, 3.6, 0.2)]
    for cx, cy, rx, ry, rot in stones:
        cs, sn = math.cos(rot), math.sin(rot)
        u = ((c.x - cx) * cs + (c.y - cy) * sn) / rx
        v = (-(c.x - cx) * sn + (c.y - cy) * cs) / ry
        d2 = u * u + v * v
        m = d2 <= 1
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        nx, ny = u * cs - v * sn, u * sn + v * cs
        lam = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], 0, 1)
        # frosted glass: light scatters inside, so the far edge glows a little (no hard black rim)
        inner = np.clip((d2 - 0.55) * 2.2, 0, 1) * np.clip(nx + ny, 0, 1)
        tone = 1.4 + 4.2 * lam + 1.2 * inner
        edge = m & (d2 > 0.8) & (nx + ny > 0.3)
        tone = np.where(edge, tone - 1.0, tone)
        # a frost mottle: soft clusters (a smooth field, quantised), not pixel noise
        frost = np.sin(c.x * 0.9 + c.y * 0.4) * np.cos(c.y * 0.8 - c.x * 0.3)
        tone = tone + np.where(frost > 0.55, 0.6, 0.0)
        c.paint(m, g, tone)
        # the catch-light: a short soft streak on the top left of each stone
        hx, hy = cx - rx * 0.45 * cs + ry * 0.4 * sn, cy - rx * 0.45 * sn - ry * 0.4 * cs
        c.px(int(hx), int(hy), g[7])
        c.px(int(hx) + 1, int(hy), g[6])
        c.px(int(hx), int(hy) + 1, g[6])
    return c.img()


# ====================================================================== blocks (16 x 16)
NACRE = hexes("#8c88a6", "#a9a8c2", "#c3c8d8", "#d9e2e6", "#ecf0ef", "#faf7f4")
NACRE_TINTS = [hexes("#c9aab9", "#e4c9d1", "#f4e3e6"), hexes("#9ec0c9", "#c0dcdf", "#dff0ef"),
               hexes("#b7aed0", "#d2cbe5", "#e9e5f3"), hexes("#d6c6a4", "#ebdfc2", "#f7f0dc")]


def iridescent(c, x0, y0, w, h, tint, phase, bevel=True):
    """A nacre panel: soft diagonal waves of one pastel tint over pearly white, lit edges top-left, shaded bottom-right."""
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            u = (x - x0) / max(1, w - 1)
            v = (y - y0) / max(1, h - 1)
            wave = math.sin((u * 1.3 + v * 0.9) * 3.2 + phase) * 0.5 + 0.5
            base = NACRE[int(np.clip(2.6 + 1.6 * (1 - v) * 0.5 + wave * 1.4, 0, 5))]
            col = tint[int(np.clip(wave * 2.99, 0, 2))] if wave > 0.62 else base
            if bevel:
                if x == x0 or y == y0:
                    col = NACRE[5]
                elif x == x0 + w - 1 or y == y0 + h - 1:
                    col = NACRE[1]
            c.px(x, y, col)


def polished_nacre():
    c = Canvas(16)
    for (tx, ty), k in zip(((0, 0), (8, 0), (0, 8), (8, 8)), (0, 1, 2, 3)):
        iridescent(c, tx, ty, 8, 8, NACRE_TINTS[k], k * 1.7)
    return c.img()


def nacre_bricks():
    c = Canvas(16)
    mortar = hexes("#77748e", "#8f8ca6")
    c.a[:, :, :3] = mortar[1]
    c.a[:, :, 3] = 255
    for row in range(4):
        y0 = row * 4
        off = 0 if row % 2 == 0 else 4
        for i in range(3):
            x0 = (off + i * 8) % 16
            k = (row * 3 + i) % 4
            # bricks 7 x 3 (wrapping round the tile edge), one mortar line under and right of each
            tmp = Canvas(7, 3)
            iridescent(tmp, 0, 0, 7, 3, NACRE_TINTS[k], row + i * 2.1)
            for yy in range(3):
                for xx in range(7):
                    c.a[(y0 + yy) % 16, (x0 + xx) % 16] = tmp.a[yy, xx]
            c.a[(y0 + 3) % 16, x0 % 16:x0 % 16 + 8 if x0 % 16 + 8 <= 16 else 16, :3] = mortar[0]
    return c.img()


def frosted(colour):
    """Frosted sea glass: a milky frosted pane with a soft frame, a few smooth frost swirls; translucent."""
    g = GLASS[colour]
    c = Canvas(16)
    for y in range(16):
        for x in range(16):
            sw = math.sin(x * 0.7 + y * 0.35) * math.cos(y * 0.6 - x * 0.25)
            t = 4.0 + (0.9 if sw > 0.45 else 0.0) - (0.6 if sw < -0.5 else 0.0)
            a = 150 if sw > 0.45 else 120
            if x in (0, 15) or y in (0, 15):
                t, a = (6.0 if (x == 0 or y == 0) else 3.0), 215
            c.px(x, y, g[int(t)], a)
    return c.img()


def pane_edge(rgb, a=215):
    c = Canvas(16)
    c.a[:, :, :3] = rgb
    c.a[:, :, 3] = a
    return c.img()


def greenhouse():
    """Greenhouse glass: clear, faintly green, a pale metal frame round the edge, two soft reflection streaks."""
    frame = hexes("#5f7a66", "#87a58d", "#b9d2bc", "#e3efe2")
    c = Canvas(16)
    c.a[:, :, :3] = hexes("#cfe8d6")[0]
    c.a[:, :, 3] = 38
    for i in range(16):
        c.px(i, 0, frame[3], 230)
        c.px(0, i, frame[3], 230)
        c.px(i, 15, frame[1], 230)
        c.px(15, i, frame[1], 230)
    for k in range(4):   # reflections: short diagonal streaks, top left
        c.px(3 + k, 6 - k, hexes("#f4fbf5")[0], 110)
        c.px(4 + k, 6 - k, hexes("#f4fbf5")[0], 70)
        c.px(9 + k, 13 - k, hexes("#f4fbf5")[0], 80)
    return c.img()


def enriched_overlay():
    """Pale shell grit speckled over farmland: small rounded chips on a jittered grid (tiles evenly), each lit on top."""
    c = Canvas(16)
    rng = np.random.default_rng(21)
    chips = [R["grit"], R["shell"], R["rose"], R["grit"], R["lilac"]]
    for gy in range(4):
        for gx in range(4):
            if rng.random() < 0.2:
                continue
            x, y = gx * 4 + rng.integers(0, 3), gy * 4 + rng.integers(0, 3)
            rp = chips[rng.integers(0, len(chips))]
            shape = [(0, 0, len(rp) - 1), (1, 0, len(rp) - 3)] if rng.random() < 0.5 else [(0, 0, len(rp) - 1), (0, 1, len(rp) - 3)]
            if rng.random() < 0.35:
                shape.append((1, 1, len(rp) - 4))
            for dx, dy, t in shape:
                c.px((x + dx) % 16, (y + dy) % 16, rp[t])
    return c.img()


# ====================================================================== particles, entity
def glints():
    out = []
    for size in (0, 1, 2, 1):
        c = Canvas(8)
        core = hexes("#ffffff")[0]
        soft = hexes("#cdeff0")[0]
        c.px(3, 3, core)
        for k in range(1, size + 1):
            for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                c.px(3 + dx, 3 + dy, soft if k == size else core, 200 if k == size else 255)
        out.append(c.img())
    return out


def mists():
    out = []
    for f in range(6):
        c = Canvas(16)
        r = 3.0 + f * 0.9
        d = np.hypot(c.x - 8, c.y - 8.5)
        a = np.clip((1 - d / r) * 2.2, 0, 1) * (1 - f * 0.12)
        m = a > 0.08
        tone = np.where(d < r * 0.55, 2, 1)
        c.paint(m, hexes("#c9dde4", "#e4f0f3", "#ffffff"), tone, alpha=(np.round(a * 6) / 6 * 200).astype(np.uint8))
        out.append(c.img())
    return out


def drops():
    out = []
    water = hexes("#3f78b0", "#6aa2d6", "#b5dcf5")
    for f in range(2):
        c = Canvas(8)
        for x, y, t in ((3, 2 + f, 1), (3, 3 + f, 1), (4, 3 + f, 0), (3, 4 + f, 0), (4, 4 + f, 0), (3, 1 + f, 2)):
            c.px(x, y, water[t])
        out.append(c.img())
    c = Canvas(8)
    for x, y, t in ((1, 6, 1), (2, 5, 2), (5, 5, 2), (6, 6, 1), (3, 6, 0), (4, 6, 0), (3, 4, 2)):
        c.px(x, y, water[t])
    out.append(c.img())
    return out


def necklace_entity():
    """32 x 32: a 1 px pearl cube's faces at (0,0) (4 x 2 box UV) and the 3 x 3 x 1 pendant at (0,4) (8 x 4)."""
    c = Canvas(32)
    for x, y, t in ((1, 0, 6), (2, 0, 5), (0, 1, 4), (1, 1, 7), (2, 1, 4), (3, 1, 3)):
        c.px(x, y, R["pearl"][t])
    # pendant: top/bottom strips (row 4) and the front/back faces (rows 5-7): a ribbed scallop
    for x in range(8):
        c.px(x, 4, R["shell"][4])
        for y in range(5, 8):
            rib = (x % 2 == 0)
            c.px(x, y, R["shell"][(5 if rib else 3) - (y - 5)])
    return c.img()


# ====================================================================== write
def build():
    item = "item/"
    OUT[item + "pearl"] = pearl_icon()
    base = compass_base()
    for f in range(32):
        OUT[f"{item}pearl_compass_{f:02d}"] = needle_frame(base, f)
    OUT[item + "pearl_necklace"] = necklace_icon()
    OUT[item + "shell_fragments"] = fragments_icon()
    OUT[item + "shell_grit"] = grit_icon()
    for colour in GLASS:
        OUT[f"{item}{colour}_sea_glass"] = sea_glass_icon(colour)
        OUT[f"block/{colour}_frosted_sea_glass"] = frosted(colour)
        OUT[f"block/{colour}_frosted_sea_glass_pane_top"] = pane_edge(GLASS[colour][4])
    OUT["block/polished_nacre"] = polished_nacre()
    OUT["block/nacre_bricks"] = nacre_bricks()
    OUT["block/greenhouse_glass"] = greenhouse()
    OUT["block/greenhouse_glass_pane_top"] = pane_edge(hexes("#87a58d")[0], 230)
    OUT["block/enriched_farmland_overlay"] = enriched_overlay()
    for i, im in enumerate(glints()):
        OUT[f"particle/filtered_water_{i}"] = im
    for i, im in enumerate(mists()):
        OUT[f"particle/sprinkler_mist_{i}"] = im
    for i, im in enumerate(drops()):
        OUT[f"particle/sprinkler_drop_{i}"] = im
    OUT["entity/pearl_necklace"] = necklace_entity()


def preview(path):
    """An 8x contact sheet: the icons (and a few compass frames) on a slot-grey ground, the blocks tiled 3 x 3."""
    tiles = [k for k in OUT if k.startswith("item/") and ("compass" not in k or k.endswith(("_16", "_20", "_24", "_04")))]
    blocks = [k for k in OUT if k.startswith("block/") and "pane_top" not in k]
    cell = 32 * 6
    w = 8 * cell
    rows = (len(tiles) + 7) // 8 + (len(blocks) + 7) // 8
    sheet = Image.new("RGBA", (w, rows * cell), (139, 139, 139, 255))
    for i, k in enumerate(tiles):
        im = OUT[k].resize((cell - 12, cell - 12), Image.NEAREST)
        sheet.alpha_composite(im, ((i % 8) * cell + 6, (i // 8) * cell + 6))
    r0 = (len(tiles) + 7) // 8
    for i, k in enumerate(blocks):
        t = Image.new("RGBA", (48, 48), (70, 90, 60, 255))
        for a in range(3):
            for b in range(3):
                t.alpha_composite(OUT[k], (a * 16, b * 16))
        sheet.alpha_composite(t.resize((cell - 12, cell - 12), Image.NEAREST), ((i % 8) * cell + 6, (r0 + i // 8) * cell + 6))
    sheet.save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    build()
    from winterworks_vanilla_icons import OWNED   # the 16 x 16 icons: winterworks_icons16.py draws those
    for k, im in OUT.items():
        if f"textures/{k}.png" in OWNED:
            continue
        p = os.path.join(ASSETS, k + ".png")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        im.save(p)
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        preview(os.path.join(a.preview, "ocean_farm_art.png"))
    print(len(OUT), "images")
