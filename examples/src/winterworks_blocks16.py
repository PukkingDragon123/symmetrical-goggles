#!/usr/bin/env python3
"""Every Winterworks block texture, remade 16 x 16 per face in vanilla's own style (round 5).

    python examples/src/winterworks_blocks16.py                    # write every block texture into the mod
    python examples/src/winterworks_blocks16.py --only amber_block,end_sand
    python examples/src/winterworks_blocks16.py --sheet out.png     # also a contact sheet, each texture tiled 3 x 3
    python examples/src/winterworks_blocks16.py --sample docs/screenshots/blocks16_sample.png

This script is the source of truth for textures/block: it runs after (and overrides) the older per-area art scripts
(winterworks_*_art.py, *_pixels.py, ocean_farm_blocks.py), whose block textures it replaces. The toolkit (clusters,
masonry, stamps, sheets) and the method are described in winterworks_blocks16_kit.py.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import json

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from winterworks_blocks16_kit import *  # noqa: E402,F403
from winterworks_blocks16_kit import TEXTURES, build, sheet, write  # noqa: E402

# ====================================================================== the textures

import zlib  # noqa: E402


def R(name, k=0):
    """A random source seeded by the texture's name, so every texture is the same on every run."""
    return np.random.default_rng(zlib.crc32(f"{name}:{k}".encode()))


# ---------------------------------------------------------------------- palettes (dark -> light)
AMBER = ramp("#4e1f05", "#7a3509", "#a14d0e", "#c26915", "#dc8a22", "#eeae3c", "#fbd673")
OBSIDIAN = ramp("#07050c", "#110c1d", "#1b142c", "#261c3d", "#352853", "#4b3a70", "#6d58a0")
CHAR = ramp("#120d0f", "#1d1618", "#2a2023", "#382b2c", "#4a3936", "#5e4a42")           # meteorite crust
FIRE = ramp("#5a1206", "#8f2408", "#c4420b", "#ec6f16", "#ffa232", "#ffd36a", "#fff3b8")  # meteorite glow
END_SAND = ramp("#8d8467", "#a59c7b", "#bab28e", "#cbc49f", "#d9d3ae", "#e6e1bf")
ASH = ramp("#24201f", "#302a28", "#3d3633", "#4b4340", "#5b524d", "#6e645d", "#857a70")
NACRE = ramp("#7c7489", "#a39bb0", "#c7c0d0", "#e2dce8", "#f2eef4", "#fdfbfd",
             "#f3d9e4", "#d3ecef", "#e0d8f3")   # 6 pinkish, 7 aqua, 8 lilac sheens
AMBERWOOD = ramp("#4a2410", "#6a3617", "#8a4b1e", "#a86126", "#c27a30", "#d6953f", "#e6b35e")


# ---------------------------------------------------------------------- the Amber Age
@tex("amber_block", refs=("honey_block_side", "honey_block_top", "amethyst_block", "raw_gold_block"))
def amber_block():
    """Clear amber: slow resin flow bands (two warped diagonal waves), a few crystalline glints and trapped bubbles."""
    cv = Canvas(AMBER, fill=4)
    flow(cv, R("amber_block"), [3, 3, 4, 4, 5], n=26, sx=1.0, sy=1.8, waves=((1, 1, 0.8), (1, -2, 0.3)), clump=0.7)
    glint = [".6", "6."]
    for (x, y) in ((3, 2), (12, 10)):
        cv.stamp(x, y, glint, {"6": 6})
    for (x, y) in ((11, 4), (5, 12)):
        cv.stamp(x, y, ["2", "+"], {"2": 2, "+": "+1"})
    return cv


def flow(cv, rng, levels, n=22, sx=1.0, sy=1.0, waves=((1, 1, 0.8),), clump=0.55, mask=None):
    """Honey-like flow: a few tiling waves (fx, fy, amplitude) broken into clumps (cells with their own offset), cut into
    `levels`; the upper edge of each lighter band is raised a step."""
    yy, xx = np.mgrid[0:16, 0:16] + 0.5
    f = np.zeros((16, 16))
    for (fx, fy, amp) in waves:
        f += amp * np.sin(2 * math.pi * (fx * xx + fy * yy) / 16 + rng.uniform(0, 6.28))
    lab = cells(rng, n, sx=sx, sy=sy)
    off = rng.uniform(-1, 1, lab.max() + 1)
    f = f / max(1e-6, np.abs(f).max()) + clump * off[lab]
    qs = np.quantile(f, np.linspace(0, 1, len(levels) + 1)[1:-1])
    lv = np.array(levels)[np.digitize(f, qs)]
    for y in range(16):
        for x in range(16):
            if mask is not None and not mask[y, x]:
                continue
            v = lv[y, x]
            if lv[(y - 1) % 16, x] < v and lv[(y + 1) % 16, x] >= v - 1 and v < levels[-1]:
                v += 1
            cv.a[y, x] = v
    return cv.clamp()


def stone(cv, rng, n, shades, weights=None, sx=1.0, sy=1.0, bevel=1, mask=None, edge_lr=True):
    """Vanilla stone-like clusters: n cells, one shade each, lit edges raised and far edges lowered."""
    return cluster_fill(cv, rng, cells(rng, n, cv.w, cv.h, sx, sy), shades, weights, bevel, mask, edge_lr)


def bricks(cv, rng, rects, shades, mortar, n=34, weights=None, hi=1, lo=-1, sx=1.0, sy=1.0, bevel=1):
    """Masonry: the material's clusters at low contrast, then each brick bevelled inside a 1 px mortar."""
    stone(cv, rng, n, shades, weights, sx, sy, bevel)
    return masonry(cv, rects, mortar, hi, lo)


def sheen(cv, rng, rects, idx, length=(2, 3), per=1, margin=1):
    """Glassy fracture glints: per brick a short diagonal streak (rising to the right) of `idx`."""
    for (x0, y0, w, h) in rects:
        for _ in range(per):
            L = int(rng.integers(length[0], length[1] + 1))
            if w - 2 * margin - L <= 0 or h - 2 * margin - L <= 0:
                continue
            x = x0 + margin + int(rng.integers(0, w - 2 * margin - L))
            y = y0 + margin + L - 1 + int(rng.integers(0, max(1, h - 2 * margin - L)))
            for k in range(L):
                cv.set(x + k, y - k, idx)
    return cv


# ---------------------------------------------------------------------- the Amber Age: planks
@tex("amberwood_planks", refs=("oak_planks", "cherry_planks", "acacia_planks", "jungle_planks"))
def amberwood_planks():
    """Four 4 px boards (3 rows of face, a dark seam), staggered butt joints, a grain streak or two per board and a
    resin knot; amberwood's warm honey-orange."""
    r = R("amberwood_planks")
    cv = Canvas(AMBERWOOD, fill=4)
    joints = [3, 11, 7, 14]           # where each board's butt joint falls
    for b in range(4):
        y0 = b * 4
        for x in range(16):
            cv.set(x, y0, 4)
            cv.set(x, y0 + 1, 4)
            cv.set(x, y0 + 2, 4)
            cv.set(x, y0 + 3, 2)       # the seam under the board
        # grain: two streaks of the darker shade on the middle rows, off the joint
        for _ in range(2):
            L = int(r.integers(3, 7))
            x = int(r.integers(0, 16))
            row = y0 + 1 + int(r.integers(0, 2))
            for k in range(L):
                cv.set(x + k, row, 3)
        # lighter fibres on the top row
        for _ in range(2):
            x = int(r.integers(0, 16))
            for k in range(int(r.integers(2, 5))):
                cv.set(x + k, y0, 5)
        j = joints[b]
        cv.set(j, y0, 3); cv.set(j, y0 + 1, 3); cv.set(j, y0 + 2, 3)
    cv.stamp(9, 5, ["3", "2"], {"2": 2, "3": 3})      # a resin knot
    return cv


# ---------------------------------------------------------------------- the End: sand and meteorites
@tex("end_sand", refs=("sand", "end_stone", "suspicious_sand_0", "white_concrete_powder"))
def end_sand():
    """Pale void-bleached sand: fine grain clusters (small cells, low contrast), a few darker grains and bright motes
    spread evenly."""
    r = R("end_sand")
    cv = Canvas(END_SAND, fill=3)
    stone(cv, r, 90, [2, 3, 3, 3, 4], bevel=0)
    scatter(cv, r, 9, 1, mind=4.0)
    scatter(cv, r, 8, 5, mind=4.0)
    return cv


def seams(rng, n, keep=0.75, sx=1.0, sy=1.0):
    """Magma-like seams: the borders between n large cells (each pair's border kept with probability `keep`), as a
    set of pixels: a pixel is on a seam when its right or lower neighbour lies in another cell."""
    lab = cells(rng, n, sx=sx, sy=sy)
    pairs = {}
    out = set()
    for y in range(16):
        for x in range(16):
            for (nx, ny) in ((x + 1) % 16, y), (x, (y + 1) % 16):
                a, b = lab[y, x], lab[ny, nx]
                if a != b:
                    key = (min(a, b), max(a, b))
                    if key not in pairs:
                        pairs[key] = rng.random() < keep
                    if pairs[key]:
                        out.add((x, y))
    return out


def meander(rng, start, length, axis="y", drift=(-1, 0, 0, 1), close=True):
    """A crack that wanders across the tile: one pixel per step along `axis`, sometimes a sideways step (which also
    fills the corner pixel, so the crack never breaks diagonally). With `close`, the sideways steps sum to zero, so a
    full-length crack meets itself across the tile edge and tiles without a seam."""
    side = [int(rng.choice(drift)) for _ in range(length)]
    if close:
        while sum(side) != 0:
            k = int(rng.integers(0, length))
            side[k] = max(-1, min(1, side[k] - int(np.sign(sum(side)))))
    x, y = start
    out = []
    for k in range(length):
        out.append((x % 16, y % 16))
        if side[k]:
            if axis == "y":
                x += side[k]
            else:
                y += side[k]
            out.append((x % 16, y % 16))
        if axis == "y":
            y += 1
        else:
            x += 1
    return out


def glow_cracks(base, cracks, f, lo=6, lift=5):
    """Paint cracks hot in the middle and cool at their tips (frame f of 4 adds heat), the crust above the hottest
    spots lit at the peak frames."""
    cv = base.copy()
    on = {p for c in cracks for p in c}
    for ci, c in enumerate(cracks):
        n = len(c)
        for k, (x, y) in enumerate(c):
            heat = 0.5 + 0.5 * math.sin(2 * math.pi * (k / max(1, n)) * (2 if ci == 0 else 1) + ci)
            tip = min(k, n - 1 - k) if ci else 99
            v = lo + int(round(heat * 2)) + f // 2 + (0 if tip > 1 else -2)
            cv.set(x, y, max(lo, v))
    if f >= 2:
        for (x, y) in cracks[0]:
            if cv.get(x, y) >= lo + 3 and (x, (y - 1) % 16) not in on:
                cv.set(x, y - 1, lift)
    return cv


def no_mask(points):
    return np.array([[(x, y) not in points for x in range(16)] for y in range(16)])


@tex("meteorite", refs=("magma", "blackstone", "ancient_debris_side", "gilded_blackstone"))
def meteorite():
    """Mostly dark, charred meteoric crust (blackstone-like clusters), crossed by irregular glowing cracks that run
    over the tile edges (one long crack top to bottom, a branch across, a short stub), so a wall of it shows no
    repeat; the heat in the cracks breathes, hottest at a few spots (4 frames, the old timing)."""
    r = R("meteorite", 2)
    base = Canvas(CHAR + FIRE, fill=3)          # 0-5 crust, 6-12 glow
    stone(base, r, 24, [1, 1, 2, 2, 3, 3], bevel=1)
    # three cracks of different lengths and headings, each crossing a tile edge but none spanning the tile, so a wall
    # shows short broken fissures and no continuous stripes
    main = walk((9, 10), "rdRrrdrRdl")                        # over the right and bottom edges
    branch = walk((4, 3), "lluuLluu")                         # over the left and top edges
    stub = walk((14, 4), "dLdl")
    cracks = [main, branch, stub]
    on = {p for c in cracks for p in c}
    scatter(base, r, 4, 5, mind=5, mask=no_mask(on))
    frames = [glow_cracks(base, cracks, f) for f in range(4)]
    return frames, {"animation": {"frametime": 6, "interpolate": True, "frames": [0, 1, 2, 3, 2, 1]}}


# ---------------------------------------------------------------------- Hexes & Havoc: ashstone
@tex("ashstone", refs=("basalt_side", "tuff", "deepslate", "smooth_basalt"))
def ashstone():
    """Compacted volcanic ash: long flat strata (cells stretched sideways) in warm greys, a few pale ash flecks."""
    r = R("ashstone")
    cv = Canvas(ASH, fill=3)
    stone(cv, r, 34, [2, 2, 3, 3, 4], sx=0.6, sy=1.5, bevel=1, edge_lr=False)
    scatter(cv, r, 5, 5, mind=5)
    return cv


# ---------------------------------------------------------------------- Hexes & Havoc: obsidian masonry
OBS_BRICKS = brick_rects([(0, 8, [10]), (8, 8, [2, 10])])


@tex("obsidian_bricks", refs=("deepslate_bricks", "polished_blackstone_bricks", "obsidian", "crying_obsidian"))
def obsidian_bricks():
    """Two courses of dressed obsidian (deepslate-brick layout), each face with a violet fracture glint."""
    r = R("obsidian_bricks")
    cv = Canvas(OBSIDIAN, fill=2)
    bricks(cv, r, OBS_BRICKS, [2, 2, 3, 3], mortar=0, n=26, hi=1, lo=-1)
    sheen(cv, r, [(x, y, w - 1, h - 1) for (x, y, w, h) in OBS_BRICKS], 5, length=(2, 3), per=2, margin=2)
    return cv


# ---------------------------------------------------------------------- the ocean: nacre
NACRE_BRICKS = brick_rects([(0, 4, [0, 8]), (4, 4, [4, 12]), (8, 4, [0, 8]), (12, 4, [4, 12])])


@tex("nacre_bricks", refs=("calcite", "quartz_bricks", "prismarine_bricks", "end_stone_bricks"))
def nacre_bricks():
    """Small pearly bricks (4 courses, half bond); each face shimmers one pastel (pink, aqua or lilac) along its lit
    edge, the way mother-of-pearl turns with the light."""
    r = R("nacre_bricks")
    cv = Canvas(NACRE, fill=4)
    stone(cv, r, 26, [3, 4, 4, 4], bevel=0)
    for k, (x0, y0, w, h) in enumerate(NACRE_BRICKS):
        tint = (6, 7, 8)[k % 3]
        s0 = int(r.integers(1, 4))       # a pastel blush slants across the face
        cv.stamp(x0 + s0, y0 + 1, ["..TT", "TTT."], {"T": tint})
    masonry(cv, NACRE_BRICKS, 2, hi=1, lo=-1)
    return cv


# ---------------------------------------------------------------------- the ocean: frosted sea glass
SEA_GLASS_TINT = {
    "aqua": ramp("#2f6f78", "#4c97a0", "#72b9be", "#9ad3d3", "#c5ebe6", "#ecfbf6"),
    "green": ramp("#2f6a3e", "#4b8f55", "#6fb06f", "#98cc8f", "#c4e4b6", "#eef8e2"),
    "amber": ramp("#7a4214", "#a5621d", "#c9852c", "#e0a849", "#efcb7c", "#fbebc0"),
    "white": ramp("#7f8c93", "#a1adb3", "#c0cacd", "#d9e0e1", "#ecf0f0", "#ffffff"),
}


def frosted_glass(colour):
    """Frosted sea glass (glass and tinted glass's build): a 1 px frame lit top-left, a frosted body that lets light
    through, rounded tumbled corners, frost blooms and two glints."""
    pal = SEA_GLASS_TINT[colour]
    cv = Canvas(pal, fill=2, alpha={0: 255, 1: 230, 2: 120, 3: 150, 4: 200, 5: 235})
    r = R(colour + "_frosted_sea_glass")
    stone(cv, r, 12, [2, 2, 3], bevel=0)
    for i in range(16):
        cv.set(i, 0, 4); cv.set(0, i, 4)
        cv.set(i, 15, 1); cv.set(15, i, 1)
    cv.set(0, 0, 3); cv.set(15, 15, 0); cv.set(15, 0, 3); cv.set(0, 15, 3)
    cv.set(1, 1, 4); cv.set(14, 14, 1)
    cv.stamp(3, 2, ["..5", ".5.", "5.."], {"5": 5})
    cv.stamp(11, 10, ["..4", ".4.", "4.."], {"4": 4})
    return cv


for _c in SEA_GLASS_TINT:
    tex(f"{_c}_frosted_sea_glass", refs=("glass", "tinted_glass", "light_blue_stained_glass", "ice"))(
        (lambda c: lambda: frosted_glass(c))(_c))


# ====================================================================== helpers for sprites and stages
def sprite(pal, w=16, h=16, alpha=None):
    """An empty (transparent) canvas for plants, decals and other cut-out textures."""
    return Canvas(pal, w, h, fill=-1, alpha=alpha)


def line(cv, pts, idx):
    for (x, y) in pts:
        cv.set(x, y, idx)
    return cv


def disturbed(cv, stage, lo, mid, cx=8, cy=8):
    """Vanilla's brushing stages, our own shape: a dug hollow in the middle and furrows raked out from it, longer and
    more of them at each stage (0: a faint scuff, 3: a wide hollow)."""
    if stage == 0:
        for (x, y) in ((cx, cy), (cx - 1, cy), (cx, cy + 1)):
            cv.set(x, y, mid)
        return cv
    rays = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)][:2 + 2 * stage]
    for k, (dx, dy) in enumerate(rays):
        L = 1 + stage + (k % 2)
        for i in range(1, L + 1):
            cv.set(cx + dx * i + (i // 3) * (1 if dy else 0), cy + dy * i, mid if i > 1 else lo)
    r = stage - 1
    for y in range(-r, r + 1):
        for x in range(-r - 1, r + 1):
            if abs(x + 0.5) + abs(y) <= r + 0.5:
                cv.set(cx + x, cy + y, lo)
    return cv


def gravel(cv, rng, n=24, shades=(1, 2, 3, 4, 5), gap=0):
    """Pebbles: cells of one shade, lit top-left, the gaps between them (each cell's bottom and right border) dark."""
    lab = cells(rng, n)
    val = {k: int(rng.choice(shades)) for k in range(lab.max() + 1)}
    for y in range(16):
        for x in range(16):
            k = lab[y, x]
            v = val[k]
            if lab[(y + 1) % 16, x] != k or lab[y, (x + 1) % 16] != k:
                v = max(gap, v - 2) if lab[(y + 1) % 16, x] != k and lab[y, (x + 1) % 16] != k else max(gap, v - 1)
            elif lab[(y - 1) % 16, x] != k or lab[y, (x - 1) % 16] != k:
                v += 1
            cv.a[y, x] = min(v, max(shades))
    return cv.clamp()


# ---------------------------------------------------------------------- the Amber Age: amber with inclusions
MOSQUITO = ["...6.6....",
            "..656.....",
            ".1.65.6...",
            "..011066..",
            ".1.1006...",
            "..1.10....",
            "...1.1....",
            "..1...1..."]
SEED = [".66....",
        "6556...",
        "65556..",
        ".65552.",
        "..6521.",
        "...211.",
        "....11."]


@tex("amber_block_mosquito", refs=("honey_block_side", "amethyst_block", "raw_gold_block"))
def amber_block_mosquito():
    """Amber with a mosquito caught in it: a dark body, folded legs and two pale wings, the resin flowing round it."""
    cv = amber_block()
    cv.stamp(3, 4, MOSQUITO, {"0": 0, "1": 1, "5": 5, "6": 6})
    return cv


@tex("amber_block_seed", refs=("honey_block_side", "amethyst_block", "raw_gold_block"))
def amber_block_seed():
    """Amber with a winged seed caught in it (a pale wing, a dark seed at its root)."""
    cv = amber_block()
    cv.stamp(4, 4, SEED, {"1": 1, "2": 2, "5": 5, "6": 6})
    return cv


# ---------------------------------------------------------------------- the Amber Age: brushable sand, gravel, fossil
SAND_W = ramp("#a88c58", "#c2a46a", "#d4b97c", "#e2c98d", "#ecd8a2", "#f5e6bb") + AMBER[2:]   # 6.. amber
GRAVEL_W = ramp("#3e3734", "#5a514c", "#746a64", "#8e847d", "#a89e96", "#c3b9b0") + AMBER[2:] \
    + ramp("#bcb39a", "#ddd5bd", "#f3eedd")      # 11.. fossil bone
BONE = {"b": 4, "B": 5}


def amber_sand(stage):
    r = R("amber_sand")
    cv = Canvas(SAND_W, fill=3)
    stone(cv, r, 90, [2, 3, 3, 3, 4], bevel=0)
    scatter(cv, r, 8, 1, mind=4.0)
    scatter(cv, r, 6, 5, mind=4.0)
    for (x, y) in ((2, 3), (12, 13), (13, 4)):          # amber grains in the sand
        cv.stamp(x, y, ["89", "8."], {"8": 8, "9": 9})
    disturbed(cv, stage, 1, 2)
    if stage >= 2:
        cv.stamp(7, 7, ["9a", "89"][:stage - 1], {"8": 8, "9": 9, "a": 10})
    return cv


def amber_gravel(stage, fossil=False):
    r = R("amber_fossil" if fossil else "amber_gravel")
    cv = Canvas(GRAVEL_W, fill=3)
    gravel(cv, r, 22)
    for (x, y) in ((11, 2), (3, 12)):                    # nuggets of amber among the stones
        cv.stamp(x, y, ["9a", "89"], {"8": 8, "9": 9, "a": 10})
    if fossil:                                           # a curved rib of fossil bone across the gravel
        cv.stamp(1, 5, ["....bbB....",
                        "..bbB..Bb..",
                        ".bB......bb",
                        "b.........."], {"b": 12, "B": 13})
        cv.stamp(2, 6, ["...aa.....", ".aa......."], {"a": 11})
    disturbed(cv, stage, 0, 1)
    return cv


for _k in range(4):
    tex(f"amber_sand_{_k}", refs=("suspicious_sand_0", "suspicious_sand_3", "sand"))((lambda k: lambda: amber_sand(k))(_k))
    tex(f"amber_gravel_{_k}", refs=("suspicious_gravel_0", "suspicious_gravel_3", "gravel"))(
        (lambda k: lambda: amber_gravel(k))(_k))
    tex(f"amber_fossil_{_k}", refs=("suspicious_gravel_0", "gravel", "bone_block_side"))(
        (lambda k: lambda: amber_gravel(k, True))(_k))


# ---------------------------------------------------------------------- the Amber Age: amberwood
BARK = ramp("#2c180e", "#432516", "#5a331e", "#714427", "#8a5631", "#a26a3d")


def bark(cv, rng, lo=0, ridges=(2, 3, 2, 3, 3, 3)):
    """Vanilla-style bark: vertical ridges (lit left column, a mid face, a shaded right column), a deep furrow between,
    each ridge broken by a few short dark checks."""
    x = 0
    for k, w in enumerate(ridges):
        for i in range(w):
            for y in range(16):
                cv.set(x + i, y, lo + (4 if i == 0 else 3 if i < w - 1 else 2))
        for _ in range(2):
            y = int(rng.integers(0, 16))
            cv.set(x + int(rng.integers(0, w)), y, lo + 1)
            cv.set(x + int(rng.integers(0, w)), y + 1, lo + 2)
        x += w
        # the furrow
        start = int(rng.integers(0, 16))
        for y in range(16):
            if (y + start) % 7 < 5:
                cv.set(x - 1, y, lo + 1)
    return cv


def rings(cv, wood=(2, 3, 4, 5), bark_idx=None, pith=1, light=None):
    """A log end: square-rounded growth rings (alternating light and dark wood), a pith and a 1 px bark rim."""
    for y in range(16):
        for x in range(16):
            dx, dy = abs(x - 7.5), abs(y - 7.5)
            d = max(dx, dy) * 0.75 + min(dx, dy) * 0.25 + 0.6 * max(dx, dy) * 0.0
            ring = int(d)
            v = wood[1] if ring % 2 else wood[2]
            if ring in (2, 5):
                v = wood[0]
            cv.set(x, y, v)
    for (x, y) in ((7, 7), (8, 8)):
        cv.set(x, y, pith)
    cv.set(8, 7, wood[0]); cv.set(7, 8, wood[0])
    if bark_idx is not None:
        for i in range(16):
            for (x, y) in ((i, 0), (0, i), (i, 15), (15, i)):
                cv.set(x, y, bark_idx + (1 if (i * 5) % 7 < 3 else 0))
    if light is not None:
        for i in range(1, 15):
            cv.add(i, 1, light)
    return cv


@tex("amberwood_log", refs=("oak_log", "acacia_log", "cherry_log", "jungle_log"))
def amberwood_log():
    """Red-brown amberwood bark in vertical ridges with dark furrows and checks."""
    cv = Canvas(BARK, fill=3)
    return bark(cv, R("amberwood_log"))


@tex("amberwood_log_resin", refs=("oak_log", "honey_block_side", "acacia_log"))
def amberwood_log_resin():
    """Amberwood bark weeping resin: a run of amber down a furrow, beading at a check, and a drip below."""
    cv = Canvas(BARK + AMBER[2:], fill=3)          # 6.. amber
    bark(cv, R("amberwood_log"))
    line(cv, [(9, y) for y in range(2, 11)], 8)
    line(cv, [(10, y) for y in range(3, 9)], 9)
    cv.stamp(8, 10, [".99.", "9a98", ".98.", "..8."], {"8": 8, "9": 9, "a": 10})
    cv.set(9, 2, 10); cv.set(9, 3, 10)
    cv.stamp(3, 12, ["9", "8"], {"8": 7, "9": 9})
    return cv


@tex("amberwood_log_top", refs=("oak_log_top", "acacia_log_top", "cherry_log_top"))
def amberwood_log_top():
    """The cut end: warm growth rings round a dark pith inside a rim of bark."""
    cv = Canvas(AMBERWOOD + BARK, fill=4)
    return rings(cv, wood=(3, 4, 5, 6), bark_idx=7 + 1, pith=2)


@tex("stripped_amberwood_log", refs=("stripped_oak_log", "stripped_acacia_log", "stripped_cherry_log"))
def stripped_amberwood_log():
    """Stripped amberwood: smooth honey-orange wood with long vertical grain lines."""
    r = R("stripped_amberwood_log")
    cv = Canvas(AMBERWOOD, fill=4)
    for x in range(16):
        for y in range(16):
            cv.set(x, y, 4 if x % 4 else 5)
    for _ in range(9):
        x, y, L = int(r.integers(0, 16)), int(r.integers(0, 16)), int(r.integers(3, 8))
        line(cv, [(x, y + k) for k in range(L)], 3)
    for _ in range(4):
        x, y = int(r.integers(0, 16)), int(r.integers(0, 16))
        line(cv, [(x, y), (x, y + 1)], 6)
    return cv


@tex("stripped_amberwood_log_top", refs=("stripped_oak_log_top", "stripped_acacia_log_top"))
def stripped_amberwood_log_top():
    cv = Canvas(AMBERWOOD, fill=4)
    rings(cv, wood=(3, 4, 5, 6), pith=2)
    frame_bevel(cv, 0, 0, 16, 16, hi=1, lo=-1)
    return cv


PETRI = ramp("#3b342e", "#524840", "#6a5e53", "#837567", "#9c8d7c", "#b6a793", "#d2c6b2") + AMBER[3:6]


@tex("petrified_log", refs=("oak_log", "tuff", "dripstone_block", "calcite"))
def petrified_log():
    """Wood turned to stone: the bark's ridges kept in grey-tan stone, mineral flecks and an amber vein."""
    r = R("petrified_log")
    cv = Canvas(PETRI, fill=3)
    bark(cv, r, lo=0, ridges=(3, 2, 3, 3, 2, 3))
    scatter(cv, r, 4, 6, mind=5)
    line(cv, [(5, 4), (5, 5), (5, 6)], 8)
    cv.set(5, 7, 7)
    return cv


@tex("petrified_log_top", refs=("oak_log_top", "tuff", "calcite"))
def petrified_log_top():
    """Agate rings: the growth rings turned to banded stone, an amber core."""
    cv = Canvas(PETRI, fill=3)
    rings(cv, wood=(2, 3, 4, 5), bark_idx=1, pith=9)
    cv.set(8, 7, 8); cv.set(7, 8, 8)
    return cv


# ---------------------------------------------------------------------- the Amber Age: the amberwood bloom
BLOOM = ramp("#2c4520", "#41632c", "#5b833a", "#7aa24a", "#b9874d", "#dcb07a", "#f1d8a8", "#fcf0d4",
             "#a14d0e", "#dc8a22", "#fbd673")
FLOWER_SIDE = [".7.7.", "67a76", "56996", ".545."]
FLOWER_TOP = [".676.", "65a56", "7a9a7", "65a56", ".676."]


@tex("amberwood_bloom", refs=("torchflower", "oxeye_daisy", "sunflower_front", "pink_petals"))
def amberwood_bloom():
    """Three cupped cream flowers with amber hearts on green stems, two leaves low down."""
    cv = sprite(BLOOM)
    line(cv, walk((3, 6), "ddRddRddRd"), 2)
    line(cv, walk((10, 4), "ddLdddLdddd"), 1)
    line(cv, walk((12, 10), "dLdLd"), 2)
    cv.stamp(1, 7, ["33..", ".233", "..12"], {"1": 1, "2": 2, "3": 3})
    cv.stamp(9, 12, ["..33", "3322", "21.."], {"1": 1, "2": 2, "3": 3})
    for (x, y) in ((1, 2), (8, 0), (10, 6)):
        cv.stamp(x, y, FLOWER_SIDE, {"4": 4, "5": 5, "6": 6, "7": 7, "9": 9, "a": 10})
    return cv


@tex("amberwood_bloom_top", refs=("pink_petals", "torchflower", "lily_pad"))
def amberwood_bloom_top():
    """The three flower heads seen from above (the model's flat crown)."""
    cv = sprite(BLOOM)
    for (x, y) in ((2, 2), (9, 4), (4, 9)):
        cv.stamp(x, y, FLOWER_TOP, {"4": 4, "5": 5, "6": 6, "7": 7, "9": 9, "a": 10})
    return cv


# ---------------------------------------------------------------------- the Cold Zone
ICE = ramp("#1c3a66", "#25508a", "#3168a8", "#4682c0", "#62a0d6", "#8ac0e6", "#b8dcf2", "#e8f6fd")


@tex("ancient_ice", refs=("packed_ice", "blue_ice", "ice", "frosted_ice_0"))
def ancient_ice():
    """Deep, old ice: dense blue clusters, long fracture planes (ice's diagonal streaks), trapped air bubbles; a cold
    glint sweeps slowly over it (12 frames, the old timing)."""
    r = R("ancient_ice")
    base = Canvas(ICE, fill=3, alpha={0: 235, 1: 225, 2: 215, 3: 205, 4: 200, 5: 205, 6: 215, 7: 230})
    stone(base, r, 12, [3, 4, 4], bevel=1, edge_lr=False)
    for (x0, y0, L) in ((1, 12, 6), (9, 6, 4)):     # fracture planes, rising to the right
        line(base, [(x0 + k, y0 - k) for k in range(L)], 5)
        line(base, [(x0 + k + 1, y0 - k) for k in range(L - 1)], 6)
    for (x, y) in ((5, 9), (13, 3), (9, 13), (2, 1)):                         # bubbles
        base.stamp(x, y, ["7", "5"], {"7": 7, "5": 5})
    frames = []
    for f in range(12):
        cv = base.copy()
        c = f * 32 / 12 - 8                                                     # a glint band crossing the diagonal
        for y in range(16):
            for x in range(16):
                d = ((x + y) - c) % 32
                if d < 2:
                    cv.add(x, y, 1)
        frames.append(cv)
    return frames, {"animation": {"frametime": 10, "interpolate": True}}


ICICLE_BASE = ["....4566554.....",
               ".....45654......",
               ".....45665......",
               "......4565......",
               "......4565......",
               "......45763.....",
               "......4576......",
               ".....34576......",
               "......4566......",
               "......4566......",
               "......3576......",
               "......4566......",
               "......3466......",
               "......3456......",
               "......4566......",
               "......3456......"]
ICICLE_TIP = ["......3456......",
              "......4566......",
              "......3476......",
              "......3456......",
              ".......456......",
              ".......466......",
              ".......356......",
              ".......46.......",
              ".......46.......",
              ".......36.......",
              ".......5........",
              ".......5........",
              ".......6........",
              "................",
              "................",
              "................"]


@tex("icicle_base", refs=("pointed_dripstone_down_base", "pointed_dripstone_down_middle", "ice"))
def icicle_base():
    """The thick upper part of a hanging icicle: a frozen drip-bulge at the top, a lit left face, a white core."""
    cv = sprite(ICE, alpha={i: 225 for i in range(8)})
    return cv.stamp(0, 0, ICICLE_BASE, {str(i): i for i in range(8)})


@tex("icicle_tip", refs=("pointed_dripstone_down_tip", "pointed_dripstone_down_frustum", "ice"))
def icicle_tip():
    """The tapering tip, ending in a bright point."""
    cv = sprite(ICE, alpha={i: 225 for i in range(8)})
    return cv.stamp(0, 0, ICICLE_TIP, {str(i): i for i in range(8)})


# ---------------------------------------------------------------------- shared: carving, tiles, polish
def diamond_motif(cv, groove, lit, cx=7.5, cy=7.5, r=5, gem=None):
    """A carved diamond: a groove on the diamond's line, the edge just inside it lit on its top-left half; an
    optional gem (an ASCII stamp and key) in the middle."""
    for y in range(16):
        for x in range(16):
            d = abs(x - cx) + abs(y - cy)
            if r - 0.5 <= d < r + 0.5:
                cv.add(x, y, groove)
            elif r - 1.5 <= d < r - 0.5 and (x < cx or y < cy):
                cv.add(x, y, lit)
    if gem:
        cv.stamp(*gem)
    return cv


def panel(cv, inset=1, hi=1, lo=-1, groove=-2):
    """A carved panel: a groove `inset` px in from the edge, the block's own edge lit and shaded like a bevel."""
    frame_bevel(cv, 0, 0, 16, 16, hi, lo)
    for i in range(inset, 16 - inset):
        for (x, y) in ((i, inset), (inset, i), (i, 15 - inset), (15 - inset, i)):
            cv.add(x, y, groove)
    for i in range(inset + 1, 15 - inset):
        cv.add(i, inset + 1, hi)
        cv.add(inset + 1, i, hi)
    return cv.clamp()


def polished(cv, rng, shades, n=12, hi=1, lo=-1):
    """Vanilla's polished stone: a smooth face (big, low-contrast cells, no bevels) inside a 1 px bevel."""
    cv.a[:] = shades[1]
    scatter(cv, rng, 7, shades[0], mind=4.5)
    for (x, y) in scatter(cv, rng, 4, shades[0], mind=6):       # short smoothing streaks
        cv.set(x + 1, y, shades[0])
    scatter(cv, rng, 4, shades[-1] + 1, mind=6)
    return frame_bevel(cv, 0, 0, 16, 16, hi, lo)


TILES_8 = [(0, 0, 8, 8), (8, 0, 8, 8), (0, 8, 8, 8), (8, 8, 8, 8)]


# ---------------------------------------------------------------------- Hexes & Havoc: ashstone masonry
ASH_BRICKS = brick_rects([(0, 4, [2, 10]), (4, 4, [6, 14]), (8, 4, [2, 10]), (12, 4, [6, 14])])
ASH_CRACKS = [walk((4, 1), "dRdLd"), walk((11, 9), "rRdrd"), walk((8, 5), "ld")]


@tex("ashstone_bricks", refs=("deepslate_bricks", "tuff_bricks", "polished_blackstone_bricks", "mud_bricks"))
def ashstone_bricks():
    """Four courses of small ash-grey bricks in half bond, lit top edges, dark mortar."""
    r = R("ashstone_bricks")
    cv = Canvas(ASH, fill=3)
    return bricks(cv, r, ASH_BRICKS, [3, 3, 4], mortar=0, n=34, hi=1, lo=-1)


@tex("cracked_ashstone_bricks", refs=("cracked_deepslate_bricks", "cracked_stone_bricks", "cracked_nether_bricks"))
def cracked_ashstone_bricks():
    """The bricks split by a few cracks (dark, a lit pixel on their lower side) and a chipped corner."""
    cv = ashstone_bricks()
    for c in ASH_CRACKS:
        crack(cv, c, 0, light=1)
    cv.set(9, 4, 0); cv.set(10, 4, 1)
    return cv


@tex("polished_ashstone", refs=("polished_deepslate", "polished_basalt_side", "polished_tuff", "polished_andesite"))
def polished_ashstone():
    cv = Canvas(ASH, fill=4)
    return polished(cv, R("polished_ashstone"), [3, 4, 4], n=10)


@tex("chiseled_ashstone", refs=("chiseled_deepslate", "chiseled_tuff", "chiseled_stone_bricks", "chiseled_polished_blackstone"))
def chiseled_ashstone():
    """A carved panel with a hex diamond and an ember-dark eye in it."""
    cv = Canvas(ASH, fill=4)
    stone(cv, R("chiseled_ashstone"), 12, [3, 4, 4], bevel=0)
    panel(cv)
    return diamond_motif(cv, -2, 1, r=4, gem=(7, 7, ["01", "12"], {"0": 0, "1": 1, "2": 2}))


@tex("chiseled_ashstone_top", refs=("chiseled_tuff_top", "chiseled_quartz_block_top", "polished_basalt_top"))
def chiseled_ashstone_top():
    cv = Canvas(ASH, fill=4)
    stone(cv, R("chiseled_ashstone_top"), 12, [3, 4, 4], bevel=0)
    panel(cv)
    panel_inner = [(i, j) for i in range(5, 11) for j in (5, 10)] + [(j, i) for i in range(5, 11) for j in (5, 10)]
    for (x, y) in panel_inner:
        cv.add(x, y, -2)
    return cv


ASH_SAND = ramp("#3a3533", "#4d4744", "#5e5855", "#706966", "#837c78", "#99918c", "#b8b0aa")


@tex("ash_sand", refs=("soul_sand", "gravel", "sand", "suspicious_sand_0"))
def ash_sand():
    """Fine grey volcanic ash sand: small grains, dark cinders and pale pumice flecks spread evenly."""
    r = R("ash_sand")
    cv = Canvas(ASH_SAND, fill=3)
    stone(cv, r, 90, [2, 3, 3, 4], bevel=0)
    scatter(cv, r, 9, 0, mind=4.0)
    scatter(cv, r, 7, 6, mind=4.5)
    return cv


BLOOD = ramp("#3d0a0d", "#5c1013", "#7d1a19", "#9c2620", "#b93a2a")
BLOOD_STAIN = ["................",
               "........1.......",
               "...1...........2",
               "......12221.....",
               ".....1233321....",
               "....12344332....",
               "...1233443321...",
               "..123343332221..",
               "...12333221.....",
               "....122221....1.",
               ".....1221.......",
               "..2...11...12...",
               "..........1.....",
               "......1.........",
               "................",
               "................"]


@tex("blood_stain", refs=("redstone_dust_dot", "nether_wart_block", "crimson_nylium"))
def blood_stain():
    """A dark red splash on the floor: a pool with a lit rim on its top-left and a few drops round it."""
    cv = sprite(BLOOD)
    return cv.stamp(0, 0, BLOOD_STAIN, {"1": 1, "2": 2, "3": 3, "4": 4})


# ---------------------------------------------------------------------- Hexes & Havoc: obsidian masonry (rest)
OBS_CRACKS = [walk((3, 2), "dRdddL"), walk((12, 9), "LdLdd"), walk((7, 12), "rU")]


@tex("cracked_obsidian_bricks", refs=("cracked_deepslate_bricks", "cracked_polished_blackstone_bricks", "obsidian"))
def cracked_obsidian_bricks():
    cv = obsidian_bricks()
    for c in OBS_CRACKS:
        crack(cv, c, 0, light=2)
    return cv


@tex("obsidian_tiles", refs=("deepslate_tiles", "polished_blackstone", "obsidian", "crying_obsidian"))
def obsidian_tiles():
    """Four square obsidian tiles, each bevelled, each with a violet fracture glint."""
    r = R("obsidian_tiles")
    cv = Canvas(OBSIDIAN, fill=2)
    stone(cv, r, 24, [2, 2, 3], bevel=1)
    masonry(cv, TILES_8, 0, hi=1, lo=-1)
    sheen(cv, r, [(x, y, w - 1, h - 1) for (x, y, w, h) in TILES_8], 5, length=(2, 3), per=1, margin=2)
    return cv


@tex("cracked_obsidian_tiles", refs=("cracked_deepslate_tiles", "obsidian", "crying_obsidian"))
def cracked_obsidian_tiles():
    cv = obsidian_tiles()
    for c in (walk((2, 2), "RdRd"), walk((13, 10), "dLdL"), walk((10, 4), "Ld")):
        crack(cv, c, 0, light=2)
    return cv


@tex("polished_obsidian", refs=("polished_blackstone", "polished_deepslate", "obsidian", "crying_obsidian"))
def polished_obsidian():
    """Ground and polished obsidian: a dark smooth face, a bevelled edge and two long violet reflections."""
    r = R("polished_obsidian")
    cv = Canvas(OBSIDIAN, fill=2)
    polished(cv, r, [2, 2, 3], n=10)
    line(cv, [(3 + k, 12 - k) for k in range(5)], 4)
    line(cv, [(9 + k, 7 - k) for k in range(3)], 5)
    return cv


def chiseled_obsidian_face(name, top=False):
    r = R(name)
    cv = Canvas(OBSIDIAN + ramp("#8a2fd0", "#b35cf0", "#e2a8ff"), fill=3)   # 7.. a crying-obsidian violet
    stone(cv, r, 10, [2, 3, 3], bevel=0)
    panel(cv)
    if top:
        for i in range(4, 12):
            for (x, y) in ((i, 4), (4, i), (i, 11), (11, i)):
                cv.add(x, y, -2)
        cv.stamp(6, 6, [".78.", "7998", "8997", ".87."], {"7": 7, "8": 8, "9": 9})
    else:
        diamond_motif(cv, -2, 1, r=5, gem=(6, 6, [".8.", "898", ".7."], {"7": 7, "8": 8, "9": 9}))
    return cv


@tex("chiseled_obsidian", refs=("chiseled_deepslate", "chiseled_polished_blackstone", "crying_obsidian"))
def chiseled_obsidian():
    """A carved obsidian panel, a diamond groove round a weeping violet gem."""
    return chiseled_obsidian_face("chiseled_obsidian")


@tex("chiseled_obsidian_top", refs=("chiseled_quartz_block_top", "polished_blackstone", "crying_obsidian"))
def chiseled_obsidian_top():
    return chiseled_obsidian_face("chiseled_obsidian_top", top=True)


# ---------------------------------------------------------------------- block-entity break particles
JAR = ramp("#1f3b2c", "#2f5a40", "#447f55", "#5fa56a", "#8acb86", "#c2e8b6", "#eefae6")
HEX_WOOD = ramp("#1a1220", "#2a1d30", "#3c2a42", "#503857", "#7b3fa8", "#a865d8", "#d6a6f2")
SOUL = ramp("#1d2a2f", "#2f4249", "#4a6168", "#6b8389", "#2f8f9c", "#4fd0dc", "#a8f4f6")


@tex("elixir_jar_particle", refs=("glass", "brewing_stand", "decorated_pot_base"))
def elixir_jar_particle():
    """Bits of a green elixir jar: frosted glass over the potion, a bubble or two."""
    cv = Canvas(JAR, fill=3)
    stone(cv, R("elixir_jar_particle"), 14, [2, 3, 3, 4], bevel=1)
    scatter(cv, R("elixir_jar_particle", 1), 5, 6, mind=5)
    return cv


@tex("hexing_table_particle", refs=("enchanting_table_side", "crying_obsidian", "dark_oak_planks"))
def hexing_table_particle():
    """Splinters of the hexing table: dark wood with glowing violet rune strokes."""
    r = R("hexing_table_particle")
    cv = Canvas(HEX_WOOD, fill=2)
    for b in range(4):
        for x in range(16):
            cv.set(x, b * 4 + 3, 1)
            cv.set(x, b * 4, 3)
    for path in (walk((2, 1), "rrdrr"), walk((9, 6), "dRrr"), walk((4, 10), "rUrr")):
        line(cv, path, 5)
        cv.set(*path[len(path) // 2], 6)
    return cv


@tex("soul_tank_particle", refs=("glass", "copper_block", "soul_lantern"))
def soul_tank_particle():
    """Bits of the soul tank: iron-grey frame shards and cyan soul-lit glass."""
    cv = Canvas(SOUL, fill=4)
    stone(cv, R("soul_tank_particle"), 12, [4, 5, 5], bevel=1)
    for i in range(16):
        cv.set(i, 0, 3); cv.set(i, 15, 1); cv.set(0, i, 3); cv.set(15, i, 1)
        cv.set(i, 7, 2); cv.set(7, i, 2)
    cv.stamp(3, 2, ["6.", ".6"], {"6": 6})
    return cv


# ---------------------------------------------------------------------- the End: meteorite masonry and core
MET_BRICKS = brick_rects([(0, 8, [5]), (8, 8, [1, 9])])


@tex("meteorite_bricks", refs=("polished_blackstone_bricks", "nether_bricks", "magma", "deepslate_bricks"))
def meteorite_bricks():
    """Dressed meteorite: two courses of charred bricks, iron flecks, and embers glowing in a few mortar joints."""
    r = R("meteorite_bricks")
    cv = Canvas(CHAR + FIRE, fill=3)
    bricks(cv, r, MET_BRICKS, [2, 3, 3], mortar=0, n=26, hi=1, lo=-1)
    scatter(cv, r, 3, 5, mind=6, mask=cv.a > 1)
    for (x, y, v) in ((3, 7, 7), (4, 7, 8), (12, 15, 7), (8, 10, 7), (8, 11, 6)):
        cv.set(x, y, v)
    return cv


@tex("polished_meteorite", refs=("polished_blackstone", "gilded_blackstone", "polished_basalt_side"))
def polished_meteorite():
    """Cut and polished meteorite: a smooth dark face showing its iron grain (a few silver flecks) in a bevel."""
    r = R("polished_meteorite")
    cv = Canvas(CHAR + ramp("#7c8a93", "#aab8c0"), fill=3)
    polished(cv, r, [2, 3, 3], n=12)
    line(cv, [(4, 5), (5, 5), (6, 6)], 6)
    line(cv, [(10, 11), (11, 11)], 6)
    cv.set(12, 4, 7); cv.set(3, 12, 7)
    return cv


@tex("meteorite_core", refs=("magma", "shroomlight", "ochre_froglight", "respawn_anchor_top"))
def meteorite_core():
    """The molten heart of a meteorite: a white-hot core in a ring of glowing rock, the crust at the corners; the heat
    pulses outward (4 frames, the old timing)."""
    r = R("meteorite_core")
    frames = []
    base = Canvas(CHAR + FIRE, fill=3)
    stone(base, r, 14, [2, 3, 3, 4], bevel=1)
    for f in range(4):
        cv = base.copy()
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - 7.5, y - 7.5) + 0.6 * math.sin(x * 1.3 + y * 0.7)
                heat = 12 - d * 1.15 + f * 0.6
                if heat >= 5.0:
                    cv.set(x, y, 6 + min(6, int(heat - 5.0)))
        frames.append(cv)
    return frames, {"animation": {"frametime": 5, "interpolate": True, "frames": [0, 1, 2, 3, 2, 1]}}


# ---------------------------------------------------------------------- the End: sand, grass, moss
for _k in range(4):
    tex(f"suspicious_end_sand_{_k}", refs=("suspicious_sand_0", "suspicious_sand_3", "end_stone"))(
        (lambda k: lambda: disturbed(end_sand(), k, 1, 2))(_k))

END_GRASS = ramp("#2a1a40", "#3d2759", "#523473", "#68448b", "#7f57a2", "#9870ba", "#b58dd0")
END_STONE = ramp("#8e8a5e", "#a8a471", "#c0bc85", "#d3cf98", "#e3e0ad", "#f0eec6")
END_MOSS = ramp("#2f1a3c", "#43254f", "#583264", "#6d4179", "#84538e", "#9c69a4", "#b886bc")


@tex("end_grass_block_top", refs=("grass_block_top", "warped_nylium", "crimson_nylium", "moss_block"))
def end_grass_block_top():
    """A violet turf of short blades: small clusters lit on their upper edges, pale tips spread evenly."""
    r = R("end_grass_block_top")
    cv = Canvas(END_GRASS, fill=3)
    stone(cv, r, 60, [2, 3, 3, 4], bevel=1, edge_lr=False)
    scatter(cv, r, 8, 5, mind=4.0)
    scatter(cv, r, 5, 1, mind=5.0)
    return cv


@tex("end_grass_block_side", refs=("grass_block_side", "warped_nylium_side", "end_stone", "crimson_nylium_side"))
def end_grass_block_side():
    """End stone under a violet turf whose edge hangs over in uneven tufts."""
    r = R("end_grass_block_side")
    cv = Canvas(END_STONE + END_GRASS, fill=3)        # 6.. grass
    stone(cv, r, 30, [2, 3, 3, 4], bevel=1)
    drops = [3, 4, 2, 3, 5, 3, 2, 4, 3, 3, 6, 4, 2, 3, 4, 3]
    for x in range(16):
        for y in range(drops[x]):
            cv.set(x, y, 6 + (4 if y == 0 and x % 3 else 3 if y < drops[x] - 1 else 2))
        cv.set(x, drops[x], 6 + 1)
    for x in (2, 7, 12):
        cv.set(x, 0, 6 + 5)
    return cv


@tex("end_moss_block", refs=("moss_block", "warped_wart_block", "crimson_nylium"))
def end_moss_block():
    """Soft violet moss: rounded tufts lit on top, shaded below, a few pale spore heads."""
    r = R("end_moss_block")
    cv = Canvas(END_MOSS, fill=3)
    stone(cv, r, 30, [2, 3, 3, 4], bevel=1)
    scatter(cv, r, 6, 5, mind=5)
    return cv


def blades(cv, rng, n, base_y=15, hmin=4, hmax=11, lo=1, hi=6, xs=None):
    """Grass blades, each a column rising from the ground that leans one pixel aside as it climbs, dark at its foot
    and pale at its tip."""
    xs = xs or sorted(int(v) for v in rng.choice(np.arange(1, 15), n, replace=False))
    for x0 in xs:
        h = int(rng.integers(hmin, hmax + 1))
        lean = int(rng.choice([-1, 1]))
        bend = int(rng.integers(h // 2, h))
        for k in range(h):
            x = x0 + (lean if k >= bend else 0)
            t = k / max(1, h - 1)
            cv.set(x, base_y - k, lo + int(round(t * (hi - lo))))
    return cv


@tex("end_grass", refs=("short_grass", "fern", "warped_roots", "nether_sprouts"))
def end_grass():
    cv = sprite(END_GRASS)
    return blades(cv, R("end_grass"), 7, hmin=4, hmax=10)


@tex("tall_end_grass_bottom", refs=("tall_grass_bottom", "large_fern_bottom", "warped_roots"))
def tall_end_grass_bottom():
    cv = sprite(END_GRASS)
    return blades(cv, R("tall_end_grass"), 6, hmin=13, hmax=16, lo=1, hi=4)


@tex("tall_end_grass_top", refs=("tall_grass_top", "large_fern_top", "warped_roots"))
def tall_end_grass_top():
    cv = sprite(END_GRASS)
    return blades(cv, R("tall_end_grass_t"), 6, hmin=5, hmax=12, lo=4, hi=6)


DRY_BUSH = ramp("#3b2f3d", "#54465a", "#6f6075", "#8c7d90", "#a99bac")


@tex("dry_end_bush", refs=("dead_bush", "nether_sprouts", "weeping_vines"))
def dry_end_bush():
    """A dead End shrub: a forked stem, thin twigs branching up and out, lit on their left."""
    cv = sprite(DRY_BUSH)
    line(cv, walk((7, 15), "uuuuu"), 1)
    line(cv, walk((8, 15), "uuuu"), 2)
    for (st, mv, c) in (((7, 10), "uLuuLu", 2), ((8, 10), "uUuuUuU", 3), ((7, 8), "lluUu", 2), ((8, 7), "rrUuu", 3),
                        ((5, 6), "uuU", 3), ((11, 5), "uuL", 3), ((7, 11), "luu", 1)):
        x, y = st
        pts = []
        for ch in mv:
            if ch == "u": y -= 1
            elif ch == "l": x -= 1
            elif ch == "r": x += 1
            elif ch == "L": x -= 1; y -= 1
            elif ch == "U": x += 1; y -= 1
            pts.append((x, y))
        line(cv, pts, c)
        cv.set(*pts[-1], 4)
    return cv


# ---------------------------------------------------------------------- the End: the End Bloom (a cross plant)
BLOOMV = ramp("#21162e", "#33204a", "#4b2e6b", "#653f8e", "#8255ad", "#a374cb", "#c79ce4",      # 0-6 petals
              "#3a3540", "#56505c", "#77707c",                                                     # 7-9 stalk
              "#7a3d10", "#c97a18", "#f4b83a", "#fff0a0")                                          # 10-13 glow
STALK = [(7, 15), (8, 15), (7, 14), (8, 13), (8, 12), (7, 11), (7, 10)]
LEAVES = ["9......9", ".89..98.", "..8..8.."]
BUD = ["..45..", ".4565.", "345654", "345554", "234443", ".2333.", "..22.."]
CUP = ["4......4", "54....45", "456..654", "3456654.", ".344432.", "..2332.."]
CUP_OPEN = ["5........5", "45......54", "345....543", ".34555543.", "..234432..", "...2222..."]
CORE = [".cd.", "bdcb", ".bb."]


def bloom_stalk(cv):
    for (x, y) in STALK:
        cv.set(x, y, 8)
    cv.set(8, 14, 9)
    return cv.stamp(4, 12, LEAVES, {"8": 8, "9": 9})


@tex("end_bloom_closed", refs=("chorus_flower", "torchflower", "pitcher_crop_top_stage_4"))
def end_bloom_closed():
    """The bloom shut: a violet bud on a grey stalk, lit on its upper left."""
    cv = bloom_stalk(sprite(BLOOMV))
    return cv.stamp(5, 3, BUD, {str(i): i for i in range(7)})


@tex("end_bloom_open_bare", refs=("chorus_flower", "spore_blossom", "torchflower"))
def end_bloom_open_bare():
    """The bloom open and empty: a wide violet cup, its throat dark."""
    cv = bloom_stalk(sprite(BLOOMV))
    cv.stamp(3, 4, CUP_OPEN, {str(i): i for i in range(7)})
    cv.stamp(6, 5, ["1111", ".11."], {"1": 1})
    return cv


@tex("end_bloom_open", refs=("chorus_flower", "spore_blossom", "shroomlight"))
def end_bloom_open():
    """The bloom open round its glowing core (the core also glows on its own: end_bloom_glow)."""
    cv = end_bloom_open_bare()
    return cv.stamp(6, 4, CORE, {"b": 10, "c": 11, "d": 12})


@tex("end_bloom_glow", refs=("shroomlight", "glowstone", "ochre_froglight"))
def end_bloom_glow():
    """The core's glow layer (drawn full-bright over the open bloom): the core alone, breathing (4 frames)."""
    frames = []
    for f in range(4):
        cv = sprite(BLOOMV)
        cv.stamp(6, 4, CORE, {"b": 10 + min(1, f // 2), "c": 11 + min(1, (f + 1) // 2), "d": 12 + min(1, f // 2)})
        frames.append(cv)
    return frames, {"animation": {"frametime": 4, "interpolate": True, "frames": [0, 1, 2, 3, 3, 2, 1, 0]}}


@tex("chorus_cocoon", refs=("chorus_flower", "chorus_plant", "purpur_block"))
def chorus_cocoon():
    """The cocoon's UV sheet (models chorus_cocoon_age*): its 8 x 8 sides at the top left with silk wound round
    them in slanting bands, its 8 x 8 cap below, the collar strip and the stalk at the right."""
    r = R("chorus_cocoon")
    cv = sprite(END_GRASS + ramp("#e3d3ee"))
    side = Canvas(END_GRASS, 8, 8, fill=4)
    stone(side, r, 8, [3, 4, 4, 5], bevel=1) if False else None
    for y in range(8):
        for x in range(8):
            band = (x + 2 * y) % 6
            side.a[y, x] = 5 if band == 0 else 4 if band < 3 else 3
    for y in range(8):
        side.a[y, 7] -= 1
        side.a[0, :] = np.maximum(side.a[0, :], 5)
    cv.a[0:8, 0:8] = side.a
    for y in range(8, 16):
        for x in range(0, 8):
            d = max(abs(x - 3.5), abs(y - 11.5))
            cv.set(x, y, 5 if d < 1.5 else 4 if d < 2.5 else 3 if d < 3.5 else 2)
    cv.set(3, 11, 6); cv.set(4, 12, 3)
    for x in range(8, 14):
        cv.set(x, 14, 3); cv.set(x, 15, 2)
    for (x, y) in ((14, 8), (15, 8), (14, 9), (15, 9)):
        cv.set(x, y, 1 if x == 15 else 2)
    return cv.clamp(0, 7)


# ---------------------------------------------------------------------- the End: chorus wood and fruit
CHORUS = ramp("#2b1530", "#40203f", "#582e55", "#713f6c", "#8b5584", "#a76f9e", "#c493ba", "#dfbad6")


@tex("chorus_fruit_block", refs=("chorus_flower", "chorus_plant", "nether_wart_block", "purpur_block"))
def chorus_fruit_block():
    """Packed chorus fruit: rounded lobes, each lit on its upper left with a pale shine, shaded into the creases."""
    r = R("chorus_fruit_block")
    cv = Canvas(CHORUS, fill=4)
    gravel(cv, r, 9, shades=(3, 4, 4, 5), gap=1)
    lab_pts = scatter(cv, r, 6, 7, mind=5.5)
    for (x, y) in lab_pts:
        cv.set(x + 1, y, 6)
    return cv


@tex("chorus_fruit_block_top", refs=("chorus_flower", "chorus_plant", "nether_wart_block"))
def chorus_fruit_block_top():
    cv = chorus_fruit_block()
    cv.stamp(6, 6, [".22.", "2112", "2112", ".22."], {"1": 1, "2": 2})
    return cv


@tex("chorus_stem", refs=("chorus_plant", "mushroom_stem", "crimson_stem", "warped_stem"))
def chorus_stem():
    """A thick chorus stalk: pale violet fibres running up it, lit on the left of each strand."""
    r = R("chorus_stem")
    cv = Canvas(CHORUS, fill=4)
    return bark(cv, r, lo=2, ridges=(3, 2, 3, 2, 3, 3))


@tex("chorus_stem_top", refs=("chorus_plant", "mushroom_stem", "crimson_stem_top"))
def chorus_stem_top():
    cv = Canvas(CHORUS, fill=4)
    return rings(cv, wood=(3, 4, 5, 6), bark_idx=2, pith=7)


@tex("chorus_roots", refs=("mangrove_roots_side", "crimson_stem", "chorus_plant"))
def chorus_roots():
    """A woven mass of dark chorus roots: twisting strands crossing over each other, deep gaps between."""
    cv = Canvas(CHORUS, fill=0)
    for k, x0 in enumerate((1, 6, 11)):
        for y in range(16):
            x = x0 + int(round(1.5 * math.sin(2 * math.pi * (y / 16) + k * 2.1)))
            cv.set(x, y, 3); cv.set(x + 1, y, 2); cv.set(x - 1, y, 4)
    for k, y0 in enumerate((4, 12)):
        for x in range(16):
            y = y0 + int(round(1.2 * math.sin(2 * math.pi * (x / 16) + k * 1.7)))
            if (x + k * 3) % 8 < 6:
                cv.set(x, y, 4); cv.set(x, y + 1, 2)
    return cv


@tex("chorus_roots_top", refs=("mangrove_roots_top", "crimson_stem_top", "chorus_plant"))
def chorus_roots_top():
    cv = Canvas(CHORUS, fill=1)
    for (x, y) in ((2, 2), (9, 3), (5, 9), (12, 11), (1, 13)):
        cv.stamp(x, y, [".43.", "4532", "3321", ".21."], {"1": 1, "2": 2, "3": 3, "4": 4, "5": 5})
    return cv


# ---------------------------------------------------------------------- the ocean: nacre, glass, whale, barnacles
@tex("polished_nacre", refs=("calcite", "quartz_block_side", "smooth_quartz", "polished_diorite"))
def polished_nacre():
    """Polished mother-of-pearl: a smooth pale face in a soft bevel, crossed by wide slanting pastel sheens (pink,
    aqua, lilac) like the inside of a shell turning in the light."""
    r = R("polished_nacre")
    cv = Canvas(NACRE, fill=4)
    stone(cv, r, 40, [3, 4, 4, 4, 5], bevel=0)
    for y in range(16):
        for x in range(16):
            b = (x + y * 2) % 16
            if b in (2, 3):
                cv.set(x, y, 6)
            elif b in (8, 9):
                cv.set(x, y, 7)
            elif b == 13:
                cv.set(x, y, 8)
    frame_bevel(cv, 0, 0, 16, 16, hi=1, lo=-2)
    for i in range(16):
        if cv.get(i, 0) > 5:
            cv.set(i, 0, 5)
        if cv.get(0, i) > 5:
            cv.set(0, i, 5)
        cv.set(i, 15, 2); cv.set(15, i, 2)
    return cv


def pane_top(pal, a=255, alpha=None):
    """Vanilla's pane edge: two columns down the middle (the lit one and the shaded one), the rest clear."""
    cv = sprite(pal, alpha=alpha)
    for y in range(16):
        cv.set(7, y, 4)
        cv.set(8, y, 2)
    return cv


for _c in SEA_GLASS_TINT:
    tex(f"{_c}_frosted_sea_glass_pane_top", refs=("glass_pane_top", "light_blue_stained_glass_pane_top"))(
        (lambda c: lambda: pane_top(SEA_GLASS_TINT[c]))(_c))

GREENHOUSE = ramp("#3d6a4a", "#5a8c62", "#7fb184", "#a9d3a8", "#d4efd0", "#f4fff2")


@tex("greenhouse_glass", refs=("glass", "lime_stained_glass", "tinted_glass"))
def greenhouse_glass():
    """Clear greenhouse glass: a pale green frame and a thin cross of glazing bars making four panes, two glints."""
    cv = Canvas(GREENHOUSE, fill=-1, alpha={0: 255, 1: 255, 2: 255, 3: 255, 4: 255, 5: 255})
    for i in range(16):
        cv.set(i, 0, 4); cv.set(0, i, 4); cv.set(i, 15, 1); cv.set(15, i, 1)
        cv.set(i, 7, 3); cv.set(7, i, 3); cv.set(i, 8, 1); cv.set(8, i, 1)
    cv.set(7, 7, 4); cv.set(8, 8, 1)
    cv.stamp(2, 2, ["..5", ".5.", "5.."], {"5": 5})
    cv.stamp(10, 10, ["..4", ".4.", "4.."], {"4": 4})
    return cv


@tex("greenhouse_glass_pane_top", refs=("glass_pane_top",))
def greenhouse_glass_pane_top():
    return pane_top(GREENHOUSE)


WHALE = ramp("#181d25", "#222832", "#2c343f", "#38414e", "#454f5e", "#566171", "#8a939b", "#c3c6c0")


@tex("whale_hide", refs=("mud", "black_concrete_powder", "dried_kelp_side", "deepslate"))
def whale_hide():
    """Thick whale hide: smooth slate-grey skin in long soft folds, pale healed scratches, a ring scar of an old
    barnacle."""
    r = R("whale_hide")
    cv = Canvas(WHALE, fill=3)
    stone(cv, r, 16, [2, 3, 3, 4], sx=0.5, sy=1.8, bevel=1, edge_lr=False)
    line(cv, [(2 + k, 4 + k // 3) for k in range(7)], 6)
    line(cv, [(9 + k, 12 - k // 3) for k in range(5)], 5)
    cv.stamp(11, 2, [".66.", "6336", ".66."], {"6": 5, "3": 2})
    return cv


FLESH = ramp("#4f1418", "#6e1f22", "#8f2e2c", "#ad4339", "#c75e4c", "#de8670", "#eebfa3", "#f8e2cc")


@tex("whale_flesh", refs=("nether_wart_block", "red_mushroom_block", "mushroom_block_inside", "beef"))
def whale_flesh():
    """Whale meat: dark red muscle in slanting grain with creamy streaks of blubber."""
    r = R("whale_flesh")
    cv = Canvas(FLESH, fill=3)
    flow(cv, r, [2, 3, 3, 4, 4, 6], n=26, sx=1.0, sy=1.8, waves=((1, 1, 0.8), (2, -1, 0.3)), clump=0.6)
    return cv


ROCK_SEA = ramp("#1f2a2c", "#2d3a3b", "#3d4b4a", "#4f5d5a", "#8a8780", "#b2aea3", "#d7d3c6", "#f0ede2")
BARNACLE = [".56.", "5116", "4005", ".44."]


@tex("barnacles", refs=("tube_coral_block", "dripstone_block", "bone_block_side", "cobblestone"))
def barnacles():
    """Wet dark rock crusted with barnacles: pale ridged cones, each with a dark opening, lit on the upper left."""
    r = R("barnacles")
    cv = Canvas(ROCK_SEA, fill=2)
    stone(cv, r, 20, [1, 2, 2, 3], bevel=1)
    for (x, y) in ((1, 1), (8, 2), (12, 8), (4, 7), (9, 12), (1, 12), (14, 14)):
        cv.stamp(x, y, BARNACLE, {"0": 0, "1": 1, "4": 4, "5": 5, "6": 6})
    for (x, y) in ((6, 0), (14, 4), (6, 12)):
        cv.stamp(x, y, ["56", "45"], {"4": 4, "5": 5, "6": 6})
    return cv


ANGLER = ramp("#0d3c4a", "#11586a", "#16788c", "#1f9cae", "#38c4cc", "#7ee6e0", "#c8fbf2", "#f6fffc")


@tex("angler_light", refs=("sea_lantern", "verdant_froglight_side", "shroomlight", "pearlescent_froglight_side"))
def angler_light():
    """A bioluminescent lure-light: a froglight's soft frame round glowing cells; a bright ripple drifts across it
    (8 frames, the old timing)."""
    r = R("angler_light")
    base = Canvas(ANGLER, fill=4)
    stone(base, r, 12, [3, 4, 4, 5], bevel=1)
    frames = []
    for f in range(8):
        cv = base.copy()
        for y in range(16):
            for x in range(16):
                d = math.hypot(x - 7.5, y - 7.5)
                if abs(d - f * 1.4) < 1.0:
                    cv.add(x, y, 2)
        frame_bevel(cv, 0, 0, 16, 16, hi=-2, lo=-3)
        frames.append(cv.clamp())
    return frames, {"animation": {"frametime": 5, "interpolate": True}}


GRIT = ramp("#cfc6b8", "#ece6da")


@tex("enriched_farmland_overlay", refs=("farmland", "farmland_moist", "bone_block_top"))
def enriched_farmland_overlay():
    """Pale shell grit sprinkled over farmland (drawn on top of vanilla's farmland): little flecks spread evenly,
    some in pairs."""
    cv = sprite(GRIT)
    r = R("enriched_farmland_overlay")
    scatter(cv, r, 12, 0, mind=3.5)
    for (x, y) in scatter(cv, r, 6, 1, mind=4.5):
        cv.set(x + 1, y, 0)
    return cv


# ---------------------------------------------------------------------- rails: the 3D track's part textures
# Layouts are fixed by the track models (examples/src/winterworks_coaster_track.py, winterworks_track_rails.py,
# winterworks_rails_extra.py document which rows and corners each part samples); only the drawing is new: vanilla
# rail.png's few clean steel shades per row instead of per-pixel stripes, a polished line, a little wear.
STEEL8 = ramp("#25242b", "#383740", "#504f58", "#696872", "#84838b", "#a1a0a5", "#c2c0bf", "#e4e0d8")
GREY8 = ramp("#4a4a4a", "#626262", "#7a7a7a", "#929292", "#aaaaaa", "#c2c2c2", "#d8d8d8", "#ececec")
TIMBER8 = ramp("#1d1814", "#29221c", "#362c24", "#43372c", "#504134", "#5e4c3d", "#6c5947", "#7c6853")
GOLD8 = ramp("#3e2410", "#5c3a15", "#7c531c", "#9c6e24", "#b8892e", "#cfa23c", "#dfb84f", "#efd078")
GILT8 = ramp("#3a200e", "#57301a", "#7a4721", "#9c6128", "#b97c31", "#d29a3f", "#e6b65a", "#f6d88a")


def banded(pal, bands, name, wear=3):
    """Rows of flat shades (`bands`: one index per row), a few worn pixels per 8-row band, one step lighter or
    darker, spread evenly."""
    cv = Canvas(pal, fill=0)
    for y, v in enumerate(bands):
        for x in range(16):
            cv.set(x, y, v)
    r = R(name)
    for b in range(len(bands) // 8):
        for (x, y) in scatter(Canvas(pal, 16, 8), r, wear, 0, mind=4):
            cv.add(x, b * 8 + y, int(r.choice([-1, 1])))
    return cv


RAIL_BANDS = [7, 6, 5, 4, 4, 3, 3, 2, 6, 5, 4, 4, 3, 3, 2, 1]


def rail_steel(pal, name):
    cv = banded(pal, RAIL_BANDS, name)
    for x in range(0, 16, 5):                       # the polished running line catches the light in places
        cv.set(x, 0, 7); cv.set(x + 1, 0, 7)
    return cv


@tex("coaster_track_rail", refs=("rail", "powered_rail", "iron_block", "chain"))
def coaster_track_rail():
    """Rail steel: light rows on top (the running surface) shading down to the undersides."""
    return rail_steel(STEEL8, "coaster_track_rail")


@tex("track_rail_gilt", refs=("powered_rail", "gold_block", "rail"))
def track_rail_gilt():
    return rail_steel(GILT8, "coaster_track_rail")


@tex("coaster_track_bracket", refs=("rail", "iron_bars", "anvil"))
def coaster_track_bracket():
    return banded(STEEL8, [5, 4, 3, 3, 3, 2, 2, 1] * 2, "coaster_track_bracket")


@tex("coaster_track_spine", refs=("rail", "iron_block", "heavy_core"))
def coaster_track_spine():
    """The box girder: darker painted steel, a seam, a row of rivets near each edge."""
    cv = banded(STEEL8, [4, 3, 3, 3, 2, 2, 2, 1, 2, 2, 2, 2, 2, 1, 1, 0], "coaster_track_spine", wear=2)
    for x in range(1, 16, 4):
        cv.set(x, 2, 5); cv.set(x, 3, 1)
        cv.set(x + 2, 12, 5); cv.set(x + 2, 13, 0)
    return cv


TIE_BANDS = [6, 5, 5, 4, 4, 3, 5, 4, 3, 2, 6, 5, 4, 3, 2, 1]


def ties(pal, name):
    """Sleepers: wood rows with a grain streak or two along each band (rows 0-5 the top and sides, 6-9 and 10-15 the
    ends and underside)."""
    cv = Canvas(pal, fill=4)
    for y, v in enumerate(TIE_BANDS):
        for x in range(16):
            cv.set(x, y, v)
    r = R("ties")
    for (y0, y1) in ((1, 5), (7, 9), (11, 15)):
        for _ in range(3):
            y = int(r.integers(y0, y1))
            x, L = int(r.integers(0, 16)), int(r.integers(3, 7))
            for k in range(L):
                cv.add(x + k, y, -1)
    return cv


@tex("coaster_track_ties", refs=("oak_planks", "rail", "stripped_oak_log"))
def coaster_track_ties():
    """Greyscale sleepers (tinted in game by the rail's paint)."""
    return ties(GREY8, "coaster_track_ties")


@tex("track_ties_timber", refs=("dark_oak_planks", "rail", "stripped_dark_oak_log"))
def track_ties_timber():
    return ties(TIMBER8, "track_ties_timber")


@tex("track_ties_gold", refs=("gold_block", "powered_rail"))
def track_ties_gold():
    return ties(GOLD8, "track_ties_gold")


@tex("track_ties_red", refs=("activator_rail", "dark_oak_planks"))
def track_ties_red():
    """Timber sleepers with red-painted tips: u 0..3 and 11..14 of rows 0, 14 and 15 (outside the rails)."""
    cv = Canvas(TIMBER8 + ramp("#8e1d16", "#b82c1f", "#d6452c"), fill=4)
    cv.a[:] = ties(TIMBER8, "track_ties_red").a
    for y in (0, 14, 15):
        for x in list(range(0, 3)) + list(range(11, 14)):
            cv.set(x, y, 10 if y == 0 else 9 if y == 14 else 8)
    return cv


@tex("track_gold", refs=("gold_block", "powered_rail"))
def track_gold():
    """The Powered Rail's gold channel: brushed gold rows, lit along the top."""
    return banded(GOLD8, [6, 5, 6, 5, 4, 4, 3, 2, 6, 5, 4, 4, 3, 3, 2, 1], "track_gold")


REDSTONE_D = ramp("#2c0807", "#3e0c0b", "#541110", "#6e1914")
REDSTONE_L = ramp("#a3140c", "#d42a18", "#f2522a", "#ff9a5c")


def dust(pal, name):
    """Redstone dust packed in a strip: vanilla redstone's clustered grains, lit grains spread evenly."""
    r = R("track_redstone")
    cv = Canvas(pal, fill=1)
    stone(cv, r, 40, [1, 1, 2], bevel=0)
    scatter(cv, r, 12, 3, mind=3.5)
    scatter(cv, r, 8, 0, mind=4.0)
    return cv


@tex("track_redstone", refs=("redstone_block", "redstone_dust_line0", "powered_rail"))
def track_redstone():
    return dust(REDSTONE_D, "track_redstone")


@tex("track_redstone_lit", refs=("redstone_block", "redstone_dust_line0", "powered_rail_on"))
def track_redstone_lit():
    return dust(REDSTONE_L, "track_redstone")


def redstone_inlay(pal):
    """The Booster Rail's inlay: a bevelled 5 x 7 block face at (0, 0), side bands on rows 8-9, plain below."""
    cv = Canvas(pal, fill=3)
    face = Canvas(pal, 5, 7, fill=2)
    stone(face, R("track_redstone_block"), 5, [1, 2, 2], bevel=0)
    cv.a[0:7, 0:5] = face.a
    for x in range(5):
        cv.set(x, 0, 5)
    for y in range(7):
        cv.set(0, y, 4)
    cv.set(4, 6, 0); cv.set(0, 6, 3); cv.set(4, 0, 3)
    for x in range(16):
        cv.set(x, 8, 2); cv.set(x, 9, 0)
    return cv


@tex("track_redstone_block", refs=("redstone_block", "powered_rail"))
def track_redstone_block():
    return redstone_inlay(ramp("#3e0d0b", "#4a110d", "#5c1712", "#6a1c15", "#74201a", "#8a2a1f"))


@tex("track_redstone_block_lit", refs=("redstone_block", "powered_rail_on"))
def track_redstone_block_lit():
    return redstone_inlay(ramp("#a3140c", "#e0301c", "#ff6a3a", "#ff8f55", "#ff9f6a", "#ffc9a0"))


def lamp(pal):
    """Lamp glass: a box top at (0, 0) with a highlight in its corner (rounded glow toward the centre), sides on rows
    4-6."""
    cv = Canvas(pal, fill=3)
    cv.stamp(0, 0, ["4321", "3211", "2110", "1100"], {str(i): i for i in range(5)})
    for x in range(16):
        cv.set(x, 5, 2); cv.set(x, 6, 1)
    return cv


@tex("track_lamp", refs=("redstone_lamp", "detector_rail"))
def track_lamp():
    return lamp(ramp("#3a1410", "#4f1a14", "#6a2419", "#5a1f16", "#a8563e"))


@tex("track_lamp_lit", refs=("redstone_lamp_on", "detector_rail_on"))
def track_lamp_lit():
    return lamp(ramp("#d4361c", "#f2602c", "#ff9150", "#ff7a3c", "#fff4d6"))


SENSOR6 = ["dmmmmd", "mhhhhm", "mksskm", "mhhhhm", "mksskm", "mhhhhm", "mksskm", "mhhhhm", "mksskm", "dmmmmd"]


def sensor(slot, glow):
    """The Detector Rail's sensor plate: a 6 x 10 grille at (0, 0) (an iron frame round slotted bars), frame rows
    12-13."""
    pal = STEEL8 + ramp(slot, glow)
    cv = Canvas(pal, fill=3)
    cv.stamp(0, 0, SENSOR6, {"d": 1, "m": 4, "h": 6, "k": 8, "s": 9})
    for x in range(16):
        cv.set(x, 12, 4); cv.set(x, 13, 1)
    return cv


@tex("track_sensor", refs=("detector_rail", "iron_bars"))
def track_sensor():
    return sensor("#1c1a20", "#4a1a15")


@tex("track_sensor_lit", refs=("detector_rail_on", "iron_bars"))
def track_sensor_lit():
    return sensor("#a3140c", "#ff7a3c")


HAZARD = ramp("#231e1a", "#3a322b", "#c4972c", "#dcb041", "#f0cd68")


@tex("track_hazard", refs=("yellow_concrete", "black_concrete", "rail"))
def track_hazard():
    """Hazard stripes: even 3 px diagonal bands of yellow and black paint, the yellow lit along its upper edge."""
    cv = Canvas(HAZARD, fill=0)
    for y in range(16):
        for x in range(16):
            b = (x + y) % 8
            cv.set(x, y, (4 if b == 0 else 3 if b < 4 else 2) if b < 4 else (1 if b == 4 else 0))
    return cv


HATCH = ["3333333333333333",
         "3333333333333333",
         "hyybbyybbyybbyyh",
         "hbyybbyybbyybbyh",
         "hmmmmmmddmmmmmmh",
         "hmmmmmmddmmmmmmh",
         "hmmmmRrddrRmmmmh",
         "hmmmRrrddrrRmmmh",
         "hmmmrrsddsrrmmmh",
         "hmmmmrsddsrmmmmh",
         "hmmmmmmddmmmmmmh",
         "hmmmmmmddmmmmmmh",
         "hbyybbyybbyybbyh",
         "hyybbyybbyybbyyh",
         "dddddddddddddddd",
         "dddddddddddddddd"]


@tex("track_hatch", refs=("iron_trapdoor", "rail", "redstone_lamp"))
def track_hatch():
    """The Drop Rail's hatch leaves (world-projected, x 1.25..14.75, z 2..14): a steel plate, hazard edges at both
    ends, the seam down the middle, and a round red warning lamp split by the seam."""
    pal = STEEL8 + HAZARD + ramp("#7a1a14", "#b02e26", "#e0503a")
    cv = Canvas(pal, fill=3)
    return cv.stamp(0, 0, HATCH, {"3": 3, "h": 1, "y": 10, "b": 8, "m": 4, "d": 2, "r": 14, "R": 15, "s": 13})


def chain_frames():
    base = ["khk", "klk", "lhl", "hkd", "hkd", "ldl", "khk", "kdk"] * 2
    out = []
    for k in range(4):
        cv = Canvas(STEEL8, fill=1)
        for y in range(16):
            row = base[(y + 2 * k) % 16]
            for x, ch in enumerate(row):
                cv.set(x, y, {"h": 6, "l": 4, "d": 2, "k": 0}[ch])
        out.append(cv)
    return out


@tex("track_chain", refs=("chain", "rail"))
def track_chain():
    """The Chain Lift's chain seen from above in columns 0-2 (an edge-on link, then a flat link round a dark hole,
    every 8 px), moving 2 px a frame (4 frames)."""
    return chain_frames(), {"animation": {"frametime": 2}}


@tex("track_chain_fast", refs=("chain", "rail"))
def track_chain_fast():
    return chain_frames(), {"animation": {"frametime": 1}}


@tex("switch_rail_lever", refs=("lever", "iron_block", "redstone_torch"))
def switch_rail_lever():
    """The ground throw: an iron stand (top 0-3 x 0-3, sides below) and the lever rod with a red knob (u 5-6)."""
    cv = sprite(STEEL8 + ramp("#96201a", "#e8452c"))
    cv.stamp(0, 0, ["oiio.kR", "iIIi.kR", "iIIi.ir", "oiio.ir", "oiio.ir", "iIIi.ir", "oiio.ir", ".....ir"],
             {"o": 1, "i": 3, "I": 5, "r": 2, "k": 8, "R": 9})
    return cv


# ---------------------------------------------------------------------- decor: the Harvester egg
EGG = ramp("#2b1d4a", "#3f2c66", "#55408a", "#6c5aa6", "#8676bd", "#a194d1", "#bdb3e2",     # 0-6 shell
           "#3a1a5c", "#55247e", "#6e33a0",                                                    # 7-9 blotches
           "#e4dcf6")                                                                         # 10 inner membrane
EGG_FACES = {"north": (14, 16), "south": (14, 16), "east": (12, 16), "west": (12, 16), "top": (14, 12),
             "bottom": (14, 12)}
EGG_CRACKS = {
    "slightly_cracked": {"north": [walk((4, 2), "dRdrRd")], "south": [walk((9, 3), "dLdlL")],
                         "east": [walk((3, 1), "dRdR")], "west": [walk((7, 2), "LdLd")],
                         "top": [walk((5, 4), "rRrUr")], "bottom": []},
    "very_cracked": {"north": [walk((4, 2), "dRdrRdLdd"), walk((7, 5), "rUrrU"), walk((10, 9), "dLd")],
                     "south": [walk((9, 3), "dLdlLdRd"), walk((6, 6), "lLl"), walk((3, 10), "RdR")],
                     "east": [walk((3, 1), "dRdRdLd"), walk((5, 5), "rrU"), walk((8, 10), "dd")],
                     "west": [walk((7, 2), "LdLdRdd"), walk((5, 5), "llL")],
                     "top": [walk((5, 4), "rRrUrr"), walk((7, 5), "dLdL"), walk((3, 2), "Rr")],
                     "bottom": [walk((6, 5), "rRr")]},
}


def egg_face(stage, face):
    """One face of the egg (the model samples its top-left w x h; the rest is clear): a lavender shell shaded darker
    toward the edges and the ground, big violet blotches like a bird's egg, and at the later stages cracks with the
    pale membrane showing through."""
    w, h = EGG_FACES[face]
    r = R("harvester_egg_" + face)
    full = Canvas(EGG, fill=4)
    lab = cells(r, 16)
    blot = {k: r.random() < 0.3 for k in range(lab.max() + 1)}
    for y in range(16):
        for x in range(16):
            v = 4
            if blot[lab[y, x]]:
                v = 8 if lab[(y - 1) % 16, x] == lab[y, x] else 9
            full.a[y, x] = v
    cv = sprite(EGG)
    for y in range(h):
        for x in range(w):
            v = full.a[y, x]
            edge = min(x, w - 1 - x, y, h - 1 - y)
            if v < 7:
                if face == "bottom":
                    v = 2
                elif edge == 0:
                    v = 3 if (x == 0 or y == 0) else 2
                elif edge == 1 and (x == w - 2 or y == h - 2):
                    v = 3
                elif face != "top" and y >= h - 3:
                    v = 3
                elif y <= 2 and x <= w // 2:
                    v = 5
            cv.set(x, y, v)
    if face in ("north", "south", "east", "west"):
        cv.set(2, 2, 6); cv.set(3, 2, 6); cv.set(2, 3, 6)
    for path in EGG_CRACKS.get(stage, {}).get(face, []):
        for k, (x, y) in enumerate(path):
            if 0 <= x < w and 0 <= y < h:
                cv.set(x, y, 0 if k % 3 else 1)
        for k, (x, y) in enumerate(path):
            if k % 3 == 1 and 0 <= x + 1 < w and 0 <= y < h and (x + 1, y) not in path:
                cv.set(x + 1, y, 10)
    return cv


for _st in ("not_cracked", "slightly_cracked", "very_cracked"):
    for _f in EGG_FACES:
        tex(f"harvester_egg_{_st}_{_f}", refs=("sniffer_egg_not_cracked_north", "sniffer_egg_very_cracked_north",
                                              "turtle_egg", "dragon_egg"))((lambda s, f: lambda: egg_face(s, f))(_st, _f))


# ====================================================================== 3D block models (vanilla's lantern way)
# Small decorative blocks are built like vanilla's lantern, bell and sea pickle: a few boxes (some turned 22.5 or 45
# degrees about one axis), every face sampling a region of one 16 x 16 texture at 1 texel per pixel. A box's faces
# take their UVs from named regions: `mat` maps "side" / "top" / "bottom" (and optionally a face name) to a texture
# corner (u, v); the face's own size picks how much of it is used (north/south: dx x dy, east/west: dz x dy,
# up/down: dx x dz).
MODELS = {}      # model name -> json


def model_def(name):
    def wrap(fn):
        MODELS[name] = fn
        return fn
    return wrap


def cuboid(frm, to, mat, tex="#t", rot=None, shade=True, skip=(), tint=None):
    dx, dy, dz = (to[i] - frm[i] for i in range(3))
    sizes = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}
    faces = {}
    for f, (w, h) in sizes.items():
        if f in skip:
            continue
        key = f if f in mat else ("top" if f == "up" else "bottom" if f == "down" else "side")
        if key not in mat:
            key = "side"
        spec = mat[key]
        t = tex
        if isinstance(spec, str) or (len(spec) == 2 and spec[1] == "P"):
            # projected: vanilla's default UVs (the face's own position on the block), so one painting runs on
            # across neighbouring boxes
            if not isinstance(spec, str):
                t = spec[0]
            uv = default_uv(f, frm, to)
            faces[f] = {"uv": uv, "texture": t}
            if tint is not None:
                faces[f]["tintindex"] = tint
            continue
        if len(spec) == 3:
            t, u, v = spec
        else:
            u, v = spec
        w, h = min(w, 16 - u), min(h, 16 - v)
        faces[f] = {"uv": [round(u, 3), round(v, 3), round(u + w, 3), round(v + h, 3)], "texture": t}
        if tint is not None:
            faces[f]["tintindex"] = tint
    el = {"from": [round(c, 3) for c in frm], "to": [round(c, 3) for c in to], "faces": faces}
    if not shade:
        el["shade"] = False
    if rot:
        axis, angle, origin = rot
        el["rotation"] = {"origin": list(origin), "axis": axis, "angle": angle}
    return el


def default_uv(face, frm, to):
    """Vanilla's default UVs for a face of an element (FaceBakery: the face's own position on the block)."""
    x0, y0, z0 = frm
    x1, y1, z1 = to
    c = lambda a: [round(max(0, min(16, v)), 3) for v in a]  # noqa: E731
    if face in ("up", "down"):
        return c([x0, z0, x1, z1]) if face == "up" else c([x0, 16 - z1, x1, 16 - z0])
    if face in ("north", "south"):
        # north: u runs right to left (x1 .. x0) so both sides show the painting where the geometry is (u = x)
        return c([x1, 16 - y1, x0, 16 - y0]) if face == "north" else c([x0, 16 - y1, x1, 16 - y0])
    return c([z0, 16 - y1, z1, 16 - y0]) if face == "west" else c([16 - z1, 16 - y1, 16 - z0, 16 - y0])


def block_model(textures, elements, particle=None, ao=True):
    m = {"parent": "minecraft:block/block", "textures": dict(textures), "elements": elements}
    m["textures"]["particle"] = particle or next(iter(textures.values()))
    if not ao:
        m["ambientocclusion"] = False
    return m


def write_models(names=None):
    out = ASSETS / "models/block"
    n = 0
    for name, fn in MODELS.items():
        if names and name not in names:
            continue
        res = fn()
        items = res if isinstance(res, dict) and all(isinstance(v, dict) and "elements" in v for v in res.values()) \
            else {name: res}
        for mname, m in items.items():
            (out / f"{mname}.json").write_text(json.dumps(m, indent=1) + "\n")
            n += 1
    return n


# ---------------------------------------------------------------------- sea glass pebbles
def pebble_tex(colour):
    """Sea glass pebble faces: frosted tops (a lit rim on the upper left, a glint) at (0, 0), sides at (0, 8)."""
    pal = SEA_GLASS_TINT[colour]
    cv = sprite(pal, alpha={i: 255 for i in range(6)})
    for y in range(8):
        for x in range(8):
            cv.set(x, y, 3)
    for i in range(8):
        cv.set(i, 0, 4); cv.set(0, i, 4); cv.set(i, 7, 2); cv.set(7, i, 2)
    cv.set(0, 0, 3)
    cv.stamp(2, 1, [".5", "5."], {"5": 5})
    cv.set(4, 4, 4); cv.set(5, 5, 2)
    for y in range(8, 11):
        for x in range(16):
            cv.set(x, y, 3 if y == 8 else 2 if y == 9 else 1)
    for x in range(16):
        cv.set(x, 11, 0)
    return cv


for _c in SEA_GLASS_TINT:
    tex(f"{_c}_sea_glass_pebbles", refs=("glass", "amethyst_cluster", "sea_pickle"))((lambda c: lambda: pebble_tex(c))(_c))

PEBBLES = [((8.0, 8.0), (5, 4), 22.5), ((4.5, 4.5), (4, 3), -22.5), ((11.0, 4.5), (3, 3), 45)]


def pebble_models(colour):
    out = {}
    mat = {"top": (0, 0), "bottom": (0, 0), "side": (0, 8)}
    for n in (1, 2, 3):
        els = []
        for k, ((cx, cz), (w, d), ang) in enumerate(PEBBLES[:n]):
            if n == 3 and k == 0:
                cx, cz = 7.5, 10.5
            h = 1.5 if k == 0 else 1.0
            els.append(cuboid((cx - w / 2, 0, cz - d / 2), (cx + w / 2, h, cz + d / 2), mat,
                              rot=("y", ang, (cx, 0, cz))))
            els.append(cuboid((cx - w / 2 + 1, h, cz - d / 2 + 0.5), (cx + w / 2 - 1, h + 0.5, cz + d / 2 - 0.5),
                              {"top": (1, 1), "side": (0, 8)}, rot=("y", ang, (cx, 0, cz)), skip=("down",)))
        out[f"{colour}_sea_glass_{n}"] = block_model({"t": f"winterworks:block/{colour}_sea_glass_pebbles"}, els)
    return out


for _c in SEA_GLASS_TINT:
    model_def(f"{_c}_sea_glass")((lambda c: lambda: pebble_models(c))(_c))


# ---------------------------------------------------------------------- pearl oysters
OYSTER = ramp("#3b3340", "#544a58", "#6e6371", "#8a7f89", "#a69ba3", "#c2b9bd",       # 0-5 rough outer valve
              "#d9c8dc", "#ece1f0", "#fbf6fd", "#c9dff0", "#f4d8e6",                      # 6-10 nacre
              "#c8c2c6", "#efeaec", "#ffffff")                                            # 11-13 pearl


@tex("oyster_cluster", refs=("sea_pickle", "turtle_egg", "brain_coral_block", "calcite"))
def oyster_cluster():
    """The oyster's sheet: the top valve's rough outer face (growth lamellae in rings round the hinge) at (0, 0), the
    nacre inside at (0, 5), the lower valve's underside at (0, 10), valve edges at (6, 0) and (6, 3), small pearl at
    (12, 0), big pearl at (12, 2)."""
    cv = sprite(OYSTER)
    for y in range(5):
        for x in range(6):
            d = math.hypot(x - 2.5, (y - 4.5) * 1.2)                 # rings round the hinge (back edge)
            cv.set(x, y, 2 + (int(d) % 2) + (1 if d < 1.5 else 0) + (1 if (x + y) % 4 == 0 else 0))
    for x in range(6):
        cv.set(x, 0, 2)                                              # the frilly front edge, shaded
    for y in range(5, 10):
        for x in range(6):
            cv.set(x, y, 7 if (x + y) % 3 else 6)
    cv.stamp(1, 6, ["89", "a8"], {"8": 8, "9": 9, "a": 10})
    for x in range(6):
        cv.set(x, 5, 5); cv.set(x, 9, 6)
    for y in range(10, 15):
        for x in range(6):
            cv.set(x, y, 1 + ((x * 3 + y) % 3 == 0))
    for x in range(6, 12):                                           # valve edges: layered shell, lit top row
        cv.set(x, 0, 5); cv.set(x, 1, 3); cv.set(x, 2, 2)
        cv.set(x, 3, 4); cv.set(x, 4, 2); cv.set(x, 5, 1)
    cv.set(12, 0, 13)
    cv.stamp(12, 2, ["dc", "cb"], {"b": 11, "c": 12, "d": 13})
    return cv


OY_POS = {1: [(8, 8, "z")], 2: [(5, 9, "z"), (11, 6, "x")], 3: [(5, 10, "z"), (11, 10, "x"), (8, 4.5, "z")],
          4: [(4.5, 10.5, "z"), (11.5, 11, "x"), (11, 4.5, "z"), (4.5, 5, "x")]}


def oyster(cx, cz, hinge, stage):
    """One oyster at (cx, cz): the lower valve, the upper valve hinged at its back (turned open about the hinge: shut,
    22.5 (ajar), 22.5, 45 (gaping)), a pearl inside at stages 2 and 3."""
    w, d = (5, 4) if hinge == "z" else (4, 5)
    x0, z0 = cx - w / 2, cz - d / 2
    angle = [0, 22.5, 22.5, 45][stage]
    edge = {"side": (6, 3), "top": (0, 5), "bottom": (0, 10)}
    lid = {"side": (6, 0), "top": (0, 0), "bottom": (0, 5)}
    els = [cuboid((x0, 0, z0), (x0 + w, 1.5, z0 + d), edge)]
    if hinge == "z":    # hinge along the back (north) edge, opens toward the south: turns about x
        rot = ("x", angle, (cx, 1.5, z0)) if angle else None
        els.append(cuboid((x0, 1.5, z0), (x0 + w, 2.5, z0 + d), lid, rot=rot))
    else:               # hinge along the west edge, opens toward the east: turns about z
        rot = ("z", -angle, (x0, 1.5, cz)) if angle else None
        els.append(cuboid((x0, 1.5, z0), (x0 + w, 2.5, z0 + d), lid, rot=rot))
    if stage == 2:
        els.append(cuboid((cx - 0.5, 1.5, cz - 0.5), (cx + 0.5, 2.5, cz + 0.5), {"side": (12, 0)}))
    elif stage == 3:
        els.append(cuboid((cx - 1, 1.5, cz - 1), (cx + 1, 3.5, cz + 1), {"side": (12, 2)}))
    return els


@model_def("oyster_cluster")
def oyster_models():
    out = {}
    for n in (1, 2, 3, 4):
        for st in range(4):
            els = []
            for (cx, cz, hinge) in OY_POS[n]:
                els += oyster(cx, cz, hinge, st)
            out[f"oyster_cluster_{n}_{st}"] = block_model({"t": "winterworks:block/oyster_cluster"}, els)
    return out


# ---------------------------------------------------------------------- the hermit crab's shells (decorations)
# Each shell has its own sheet: body sides at (0, 0), body tops at (8, 0), the aperture at (0, 8), small parts
# (spire, knobs, lip) at (8, 8). They lie on their sides with the mouth to the south (ShellBlock's facing turns them).
MOON = ramp("#5a3a2a", "#7c5640", "#a07a5c", "#c6a684", "#e3cdb0", "#f6ead8", "#2a1a14", "#efd2c4")
CONCH = ramp("#6a3c24", "#8f5a36", "#b98252", "#d8a978", "#ecc89c", "#f8e4c4", "#c8566a", "#f0909a", "#ffd0cc")
TURBAN = ramp("#1f3a2a", "#2f5a3c", "#4a7c4e", "#78a064", "#b6c48e", "#e6e2c0", "#d6dfe4", "#f6fbfd")


def shell_sheet(pal, band_idx, base_idx, dark, light, aperture, parts, name):
    """A shell's 16 x 16 sheet: spiral growth bands on the body (sides and top), its aperture and its small parts."""
    cv = Canvas(pal, fill=base_idx)
    r = R(name)
    for y in range(8):
        for x in range(16):
            band = (x // 2 + y) % 5 == 0 if x < 8 else (x + y // 2) % 5 == 0
            v = band_idx if band else base_idx
            if y == 0:
                v = min(v + 1, light)
            cv.set(x, y, v)
    for (x, y) in scatter(Canvas(pal), r, 6, 0, mind=3.5):          # flecks of colour across the whorls
        if y < 8:
            cv.set(x, y, dark)
    cv.stamp(0, 8, aperture[0], aperture[1])
    cv.stamp(8, 8, parts[0], parts[1])
    return cv


@tex("moon_shell", refs=("turtle_egg", "bone_block_side", "nautilus_shell", "calcite"))
def moon_shell_tex():
    return shell_sheet(MOON, 2, 4, 1, 5,
                       (["33333333", "34444443", "34666643", "34666643", "34666643", "33666633", "23466432", "22333322"],
                        {"2": 2, "3": 3, "4": 5, "6": 6}),
                       (["55443322", "54433221", "44332211", "33222110", "44445555", "33334444", "22223333",
                         "11112222"], {str(i): i for i in range(6)}), "moon_shell")


@tex("conch_shell", refs=("nautilus_shell", "brain_coral_block", "bone_block_side"))
def conch_shell_tex():
    return shell_sheet(CONCH, 1, 3, 0, 5,
                       (["55555555", "57777775", "57888775", "56888765", "56887765", "45777654", "44666544", "33444433"],
                        {str(i): i for i in range(9)}),
                       (["54321111", "43211111", "32111111", "21111111", "55443322", "77665544", "66555544",
                         "44443333"], {str(i): i for i in range(9)}), "conch_shell")


@tex("turban_shell", refs=("turtle_egg", "prismarine", "nautilus_shell"))
def turban_shell_tex():
    return shell_sheet(TURBAN, 2, 4, 1, 5,
                       (["44444444", "45555554", "45777754", "45767654", "45777654", "34666643", "33555533", "22333322"],
                        {str(i): i for i in range(8)}),
                       (["44332222", "43322211", "33221111", "22111111", "55553333", "44442222", "55553333",
                         "33332222"], {str(i): i for i in range(8)}), "turban_shell")


SHELL_MAT = {"side": (0, 0), "top": (8, 0), "bottom": (0, 4)}
PART_MAT = {"side": (8, 12), "top": (8, 8), "bottom": (8, 12)}


def aperture(x0, y0, x1, y1, z0, z1):
    """The mouth: a thin box whose south face is the aperture painting (0, 8)."""
    return cuboid((x0, y0, z0), (x1, y1, z1), {"side": (0, 4), "top": (8, 0), "south": (0, 8)})


@model_def("moon_shell")
def moon_shell_model():
    """A round moon snail lying on its side: a globular body whorl (three nested boxes, a stepped dome), a low spire
    to the west, the wide mouth to the south."""
    els = [cuboid((4, 0, 4), (12, 7, 11), SHELL_MAT),
           cuboid((5, 7, 5), (11, 8, 10), SHELL_MAT),
           cuboid((3, 1, 4.5), (13, 6, 10.5), SHELL_MAT),
           cuboid((5, 0, 3.5), (11, 8, 10), SHELL_MAT),
           cuboid((2, 2, 5.5), (3, 5, 8.5), PART_MAT),                      # the spire, coiling west
           cuboid((1.5, 3, 6.5), (2, 4, 7.5), PART_MAT),
           aperture(5, 0.5, 11, 6.5, 11, 12)]
    return block_model({"t": "winterworks:block/moon_shell"}, els)


@model_def("conch_shell")
def conch_shell_model():
    """A whelk-like conch lying on its side: a long body whorl, a stepped spire to the north, knobs on its shoulder, a
    flared pink lip on the east and the mouth to the south."""
    els = [cuboid((5, 0, 6), (11, 6, 12), SHELL_MAT),
           cuboid((5.5, 0.5, 4), (10.5, 5, 6), SHELL_MAT),
           cuboid((6.5, 1, 2.5), (9.5, 4, 4), PART_MAT),
           cuboid((7.25, 1.75, 1.5), (8.75, 3.25, 2.5), PART_MAT),
           cuboid((10.5, 0, 6.5), (12.5, 6.5, 12.5), {"side": (8, 12), "top": (8, 8), "west": (0, 8)}),
           aperture(5.5, 0.5, 10.5, 5, 12, 12.5)]
    for (x, z) in ((6, 7), (8, 6.5), (6.5, 9.5), (9, 9)):
        els.append(cuboid((x, 6, z), (x + 1, 7, z + 1), {"side": (8, 8)}))
    return block_model({"t": "winterworks:block/conch_shell"}, els)


@model_def("turban_shell")
def turban_shell_model():
    """A green turban lying on its side: round whorls stepping down to the spire in the north, the pearly round
    mouth to the south."""
    els = [cuboid((4, 0, 9), (12, 8, 12.5), SHELL_MAT),
           cuboid((4.5, 0.5, 8.5), (11.5, 7.5, 9), SHELL_MAT),
           cuboid((5, 0.5, 6), (11, 6.5, 8.5), SHELL_MAT),
           cuboid((6, 1, 4), (10, 5, 6), SHELL_MAT),
           cuboid((7, 2, 3), (9, 4, 4), PART_MAT),
           aperture(5, 1, 11, 7, 12.5, 13)]
    return block_model({"t": "winterworks:block/turban_shell"}, els)


# ---------------------------------------------------------------------- tube worms
WORM = ramp("#5a5450", "#8a837c", "#bdb6aa", "#e2dccf", "#f6f2e8",           # 0-4 chalky tubes
            "#4a0c12", "#7c1420", "#b02232", "#e0443e", "#ff8a6a")           # 5-9 plumes


@tex("tube_worms", refs=("tube_coral", "fire_coral", "bamboo_stalk", "sea_pickle"))
def tube_worms_tex():
    """Tube worm sheet: chalky white tubes ringed every few pixels (columns 0-7, two px a tube, darker toward the
    foot), the tube mouth at (8, 0), red feathery plumes at (8, 4) (sides) and (12, 4) (top)."""
    cv = sprite(WORM)
    for x in range(8):
        for y in range(16):
            v = 3 if x % 2 == 0 else 2
            if (y + x // 2 * 2) % 4 == 0:
                v = 4 if x % 2 == 0 else 3                              # a growth ring, lit on the left
            if y >= 12:
                v -= 1
            cv.set(x, y, v)
    cv.stamp(8, 0, ["3443", "4002", "4002", "3221"], {str(i): i for i in range(5)})
    cv.stamp(8, 4, ["9898", "8787", "7676", "6565"], {str(i): i for i in range(10)})
    cv.stamp(12, 4, ["8989", "9878", "8787", "7876"], {str(i): i for i in range(10)})
    return cv


TUBES = [(4, 4, 11), (8.5, 3.5, 9), (11.5, 6, 10), (5, 9, 8), (9, 9.5, 12), (12, 11, 7), (6.5, 12.5, 9)]


def tube_els(extended):
    els = []
    for k, (x, z, h) in enumerate(TUBES):
        h = h if extended else min(h, 9) - (k % 2)
        u = (k % 4) * 2
        els.append(cuboid((x - 1, 0, z - 1), (x + 1, h, z + 1), {"side": (u, 16 - h), "top": (9, 1)}))
        if extended:
            els.append(cuboid((x - 1.5, h, z - 1.5), (x + 1.5, h + 1.5, z + 1.5), {"side": (8, 4), "top": (12, 4)},
                              shade=False))
            els.append(cuboid((x - 1, h + 1.5, z - 1), (x + 1, h + 2.5, z + 1), {"side": (8, 4), "top": (12, 5)},
                              rot=("y", 45, (x, h, z)), shade=False))
    return els


@model_def("tube_worms")
def tube_worm_models():
    return {"tube_worms": block_model({"t": "winterworks:block/tube_worms"}, tube_els(True), ao=False),
            "tube_worms_retracted": block_model({"t": "winterworks:block/tube_worms"}, tube_els(False), ao=False)}


# ---------------------------------------------------------------------- the hydrothermal vent
VENT = ramp("#151314", "#221e1f", "#2f2a29", "#3e3734", "#514742", "#6a5c52",       # 0-5 basalt and sulphide
            "#8a7a3c", "#b6a24a", "#dccb72",                                        # 6-8 sulphur crust
            "#d9d4c8", "#f2efe6",                                                   # 9-10 bacterial mats
            "#6e1a0a", "#c4420b", "#ff8a24", "#ffd36a")                              # 11-14 heat


@tex("hydrothermal_vent", refs=("basalt_side", "magma", "blackstone", "dripstone_block"))
def hydrothermal_vent_tex():
    """The vent's sides, painted by height (vanilla's default UVs: v = 16 - y): the black sulphide chimney with
    yellow crust bands near its mouth (rows 0-8), the mound with white bacterial mats (rows 8-13), the base rock
    (rows 13-16)."""
    r = R("hydrothermal_vent")
    cv = Canvas(VENT, fill=3)
    stone(cv, r, 26, [1, 2, 2, 3], sx=1.0, sy=0.6, bevel=1)
    for x in range(16):
        cv.set(x, 0, 6 if x % 3 == 0 else 4)
        if x % 5 in (1, 2):
            cv.set(x, 1, 6)
        cv.set(x, 8, 5)
        if x % 6 in (0, 1, 2):
            cv.set(x, 9, 9)
        if x % 7 in (3,):
            cv.set(x, 10, 10)
        cv.set(x, 13, 4)
    return cv


@tex("hydrothermal_vent_top", refs=("basalt_top", "magma", "dripstone_block"))
def hydrothermal_vent_top_tex():
    """The vent from above (default UVs: x, z): rough rock with sulphur crust and mats, the chimney's mouth a hot
    dark hole in the middle."""
    r = R("hydrothermal_vent_top")
    cv = Canvas(VENT, fill=3)
    stone(cv, r, 24, [2, 3, 3, 4], bevel=1)
    scatter(cv, r, 5, 9, mind=5)
    for y in range(16):
        for x in range(16):
            d = max(abs(x - 7.5), abs(y - 7.5))
            if d < 1.5:
                cv.set(x, y, 11)
            elif d < 2.5:
                cv.set(x, y, 1)
            elif d < 3.5:
                cv.set(x, y, 6 if (x * 3 + y) % 5 == 0 else 4 if (x + y) % 2 else 3)
    return cv


@tex("hydrothermal_vent_glow", refs=("magma", "lava_still"))
def hydrothermal_vent_glow_tex():
    """The glow drawn full-bright over the mouth (the glow model's face at x, z 6..10): the hot core only."""
    cv = sprite(VENT)
    return cv.stamp(6, 6, [".cd.", "cded", "dedc", ".dc."], {"c": 12, "d": 13, "e": 14})


@model_def("hydrothermal_vent")
def vent_models():
    side, top = "#side", "#top"
    m = {"side": side, "top": top, "bottom": top}
    els = [cuboid((1, 0, 1), (15, 3, 15), m, tex=side),
           cuboid((3, 3, 3), (13, 6, 13), m, tex=side),
           cuboid((3.5, 6, 3.5), (12.5, 8, 12.5), m, tex=side),
           cuboid((5, 8, 5), (11, 12, 11), m, tex=side),
           cuboid((5.5, 12, 5.5), (10.5, 15, 10.5), m, tex=side),
           cuboid((5, 15, 5), (11, 16, 11), m, tex=side),
           cuboid((11.5, 3, 4), (13.5, 9, 6), m, tex=side),          # a small side chimney
           cuboid((12, 9, 4.5), (13, 10, 5.5), m, tex=side),
           cuboid((2, 3, 10), (4, 4, 13), m, tex=side),              # sulphide nodules on the mound
           cuboid((9, 3, 1.5), (12, 4, 3), m, tex=side)]
    for e in els:
        for f, face in e["faces"].items():
            face["texture"] = top if f in ("up", "down") else side
    vent = block_model({"side": "winterworks:block/hydrothermal_vent", "top": "winterworks:block/hydrothermal_vent_top"},
                       els, particle="winterworks:block/hydrothermal_vent")
    glow = block_model({"tex": "winterworks:block/hydrothermal_vent_glow"},
                       [cuboid((6, 16.01, 6), (10, 16.01, 10), {"top": "P"}, tex="#tex", skip=("down", "north", "south",
                                                                                                "east", "west"))],
                       particle="winterworks:block/hydrothermal_vent", ao=False)
    for f in glow["elements"][0]["faces"].values():
        f["texture"] = "#tex"
    return {"hydrothermal_vent": vent, "hydrothermal_vent_glow": glow}


# ---------------------------------------------------------------------- the Nautilus Horn
NAUT = ramp("#4a1e10", "#6e2f16", "#94461f", "#b9652e", "#d6a777", "#ecd2ad", "#faeedc",     # 0-6 shell, flames
            "#2a1a1a", "#c9b8d0", "#e6dcef", "#fbf7ff",                                      # 7-10 umbilicus, nacre
            "#5a3a10", "#a0701e", "#d6a640", "#f4d878",                                      # 11-14 brass
            "#231710", "#3a2618", "#523722", "#6b4a2e")                                      # 15-18 dark oak stand
N_CX, N_CY = 7.5, 6.5     # the coil's centre in texture coordinates (block x 7.5, y 9.5)


@tex("nautilus_horn", refs=("nautilus_shell", "goat_horn", "bell_side", "lantern"))
def nautilus_horn_tex():
    """The shell's flat side as the model shows it (default UVs, so the painting lies where the boxes are): cream
    shell, rust tiger flames sweeping out from the coil and fading toward the mouth, the spiral seam winding in to a
    dark umbilicus, lit from the upper left."""
    cv = Canvas(NAUT, fill=5)
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - N_CX - 0.5, y + 0.5 - N_CY - 0.5
            rr = math.hypot(dx, dy)
            th = math.atan2(dy, dx)
            v = 5
            flame = math.sin(th * 6 - rr * 0.55)
            if rr > 2.2 and flame > 0.35 and x < 12:
                v = 3 if flame > 0.8 else 4
                if x >= 10:
                    v = 4
            if rr > 5.2:
                v = 4 if v == 5 else v
            spiral = 1.4 + 0.62 * ((th + math.pi) % (2 * math.pi))
            if abs(rr - spiral) < 0.45 and rr < 5.0:
                v = 2
            if rr < 1.3:
                v = 7
            elif rr < 2.0:
                v = 3
            if (x + y) < 9 and v in (4, 5):
                v += 1
            cv.set(x, y, v)
    return cv


@tex("nautilus_horn_parts", refs=("nautilus_shell", "gold_block", "dark_oak_planks", "pearlescent_froglight_top"))
def nautilus_horn_parts_tex():
    """The horn's other faces: the shell's rim (flames running round it) at (0, 0), the pearly mouth at (12, 0),
    brass at (0, 10), the dark oak stand at (4, 10)."""
    cv = Canvas(NAUT, fill=5)
    for y in range(10):
        for x in range(12):
            v = 5 if (x + y // 2) % 4 else 3
            if y == 0:
                v = 6 if v == 5 else 4
            cv.set(x, y, v)
    for y in range(10):
        for x in range(12, 16):
            d = abs(x - 13.5) + abs(y - 4.5) * 0.5
            cv.set(x, y, 7 if d < 1.0 else 8 if d < 2.0 else 9 if d < 3.0 else 10)
    for y in range(10, 16):
        for x in range(4):
            cv.set(x, y, 14 if y == 10 else 13 if y < 13 else 12 if y < 15 else 11)
    for y in range(10, 16):
        for x in range(4, 16):
            cv.set(x, y, 18 if y == 10 else 17 if (x + 2 * y) % 7 else 16)
        cv.set(15, y, 15)
    return cv


@model_def("nautilus_horn")
def nautilus_horn_model():
    """A great nautilus shell stood on edge in a dark oak cradle: a stepped, domed disc (three nested boxes and a
    45-degree box rounding its corners), the flared pearly mouth on the east, a brass mouthpiece and ring on the
    west; inside the block's shape (x 1-15, z 5-11)."""
    S, P = "#shell", "#parts"
    sp = (S, "P")
    rim = {"side": (P, 0, 0), "top": (P, 0, 0), "bottom": (P, 0, 0), "north": sp, "south": sp}
    brass = {"side": (P, 0, 10), "top": (P, 0, 10)}
    wood = {"side": (P, 4, 10), "top": (P, 4, 11)}
    mouth = {"side": (P, 0, 0), "top": (P, 0, 0), "east": (P, 12, 0), "north": sp, "south": sp}

    def mk(frm, to, mat, rot=None):
        return cuboid(frm, to, mat, tex=P, rot=rot)

    els = [mk((4, 0, 5.5), (12, 1, 10.5), wood),                       # the stand: foot, post, cradle
           mk((7, 1, 7), (9, 3, 9), wood),
           mk((5, 3, 6.5), (11, 4, 9.5), wood),
           mk((4, 4.5, 5.5), (12, 14.5, 10.5), rim),                   # the shell: a stepped dome
           mk((3, 5.5, 5.75), (13, 13.5, 10.25), rim),
           mk((2, 7, 6), (14, 12, 10), rim),
           mk((4.5, 6, 6.1), (10.5, 12, 9.9), rim, rot=("z", 45, (7.5, 9.5, 8))),
           mk((12.5, 4.5, 6), (15, 14.5, 10), mouth),                  # the flared mouth
           mk((1, 10, 7), (3, 12, 9), brass),                          # the mouthpiece and its ring
           mk((2.5, 9.5, 6.5), (3.5, 12.5, 9.5), brass)]
    return block_model({"shell": "winterworks:block/nautilus_horn", "parts": "winterworks:block/nautilus_horn_parts"},
                       els, particle="winterworks:block/nautilus_horn")


# ====================================================================== the Icebreaker Horn icon (an item, 32 x 32)
HORN = ramp("#2c4560", "#3f5f80", "#5a7fa0", "#7fa2bf", "#a6c2d8", "#cadded", "#e8f2f8", "#ffffff",
            "#4a3424", "#6e4c32", "#946a46", "#b98d5e")       # 8-11 a leather wrap


def icebreaker_horn_icon():
    """The Icebreaker's great curved horn, 32 x 32: a tapering curve of icy horn lit from the upper left (rim pixels
    are a darker shade of the horn, never an outline colour), growth rings round it, a leather wrap near the base and
    the sheared base showing its pale ringed core."""
    cv = sprite(HORN, 32, 32)
    P0, P1, P2 = np.array([7.0, 26.0]), np.array([10.0, 9.0]), np.array([27.5, 4.5])
    ts = np.linspace(0, 1, 400)
    curve = np.array([(1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t ** 2 * P2 for t in ts])
    rad = lambda t: 4.6 * (1 - t) ** 0.9 + 0.5  # noqa: E731
    for y in range(32):
        for x in range(32):
            p = np.array([x + 0.5, y + 0.5])
            d = np.hypot(*(curve - p).T)
            k = int(d.argmin())
            t = ts[k]
            r = rad(t)
            if d[k] > r:
                continue
            tan = curve[min(k + 1, 399)] - curve[max(k - 1, 0)]
            nrm = np.array([tan[1], -tan[0]]) / (np.hypot(*tan) + 1e-9)      # points to the upper left side
            side = float(np.dot(p - curve[k], nrm)) / r                       # -1 lower right .. 1 upper left
            v = 3 + int(round(side * 2.0))
            if d[k] > r - 1.0:
                v = 1 if side < 0.2 else 5
            if any(abs(t - ti) < 0.012 for ti in (0.30, 0.44, 0.57, 0.69, 0.80)):
                v = max(0, v - 2)
            if 0.12 < t < 0.22:
                v = 9 + int(round(side * 1.4))
                if abs(t - 0.17) < 0.01:
                    v = 8
            cv.set(x, y, max(0, min(11, v)))
    # the sheared base: an ellipse showing the core's rings
    for y in range(32):
        for x in range(32):
            dx, dy = x + 0.5 - 7.0, y + 0.5 - 26.5
            e = (dx * 0.8 + dy * 0.6) ** 2 / 13 + (-dx * 0.6 + dy * 0.8) ** 2 / 4.5
            if e <= 1.0:
                cv.set(x, y, 6 if e < 0.2 else 4 if e < 0.55 else 5 if e < 0.8 else 2)
    cv.set(26, 5, 7); cv.set(25, 5, 6); cv.set(14, 11, 7); cv.set(11, 15, 6)
    return cv


def write_item_icons():
    p = ASSETS / "textures/item/icebreaker_horn.png"
    icebreaker_horn_icon().image().save(p)
    print("wrote", p.name)


# Textures no model uses any more (the flat rails before the 3D track, the shells' old shared atlas); removed on a
# full run so the older art scripts' leftovers don't linger.
DEAD = ["booster_rail", "booster_rail_on", "booster_rail_ties", "coaster_rail", "coaster_rail_corner",
        "coaster_rail_corner_ties", "coaster_rail_ties", "drop_rail", "drop_rail_frame", "drop_rail_ties", "lift_rail",
        "lift_rail_on", "lift_rail_ties", "switch_rail", "switch_rail_on", "switch_rail_ties", "trap_rail",
        "trap_rail_on", "trap_rail_ties", "hermit_crab_shells"]

PREVIEW = [("moon_shell", 0), ("conch_shell", 0), ("turban_shell", 0), ("nautilus_horn", 0),
           ("oyster_cluster_1_0", 0), ("oyster_cluster_2_1", 0), ("oyster_cluster_3_2", 0), ("oyster_cluster_4_3", 0),
           ("tube_worms", 0), ("tube_worms_retracted", 0), ("hydrothermal_vent", 0), ("green_sea_glass_3", 0),
           ("aqua_sea_glass_2", 0), ("amber_sea_glass_1", 0), ("white_sea_glass_3", 0), ("chorus_cocoon_age3", 0)]


def preview_models(dst):
    """Each 3D block model from the south-east and from the north-west (mc_blockmodel bakes them like the game)."""
    from mc_blockmodel import Resources, Scene
    res = Resources([str(ASSETS.parents[1])])
    tiles = []
    for name, y in PREVIEW:
        row = []
        for view in ("iso", "iso_nw"):
            s = Scene(res)
            s.model(f"winterworks:block/{name}", y=y)
            if name == "hydrothermal_vent":
                s.model("winterworks:block/hydrothermal_vent_glow", y=y)
            row.append(s.render(view=view, size=(220, 200), scale=11, title=name if view == "iso" else None))
        tiles.append(row)
    W = 2 * 224 * 4
    H = ((len(tiles) + 3) // 4) * 204
    out = Image.new("RGB", (W, H), (34, 36, 44))
    for k, row in enumerate(tiles):
        for j, im in enumerate(row):
            out.paste(im, ((k % 4) * 448 + j * 224, (k // 4) * 204))
    out.save(dst)
    print("models", out.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--sheet", default="")
    ap.add_argument("--sample", default="")
    ap.add_argument("--refs", default="", help="a folder of vanilla textures for a private comparison sheet")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--models", default="", help="render the 3D block models to this PNG")
    a = ap.parse_args()
    names = [n for n in a.only.split(",") if n] or sorted(TEXTURES)
    if not a.no_write:
        for n in names:
            im, meta = build(n)
            write(n, im, meta)
        print(f"wrote {len(names)} block textures")
        if not a.only:
            print(f"wrote {write_models()} block models")
            for n in DEAD:
                for p in (BLOCK / f"{n}.png", BLOCK / f"{n}.png.mcmeta"):
                    if p.exists():
                        p.unlink()
                        print("removed", p.name)
    if a.models:
        preview_models(a.models)
    if a.sheet:
        print("sheet", sheet(names, a.sheet, refs_dir=a.refs or None))
    if a.sample:
        print("sample", sheet(names, a.sample, cols=4))


if __name__ == "__main__":
    main()
