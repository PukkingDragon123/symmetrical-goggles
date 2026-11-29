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

import numpy as np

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


@tex("meteorite", refs=("magma", "blackstone", "ancient_debris_side", "gilded_blackstone"))
def meteorite():
    """Charred meteoric crust in plates, split by glowing seams (magma's cell borders, a few left shut) whose heat
    breathes from the seam's core outward (4 frames, the old timing)."""
    r = R("meteorite")
    base = Canvas(CHAR + FIRE, fill=3)          # 0-5 crust, 6-12 glow
    stone(base, r, 22, [1, 2, 2, 3, 4], bevel=1)
    seam = seams(r, 9, keep=0.7)
    scatter(base, r, 4, 5, mind=5, mask=np.array([[(x, y) not in seam for x in range(16)] for y in range(16)]))
    frames = []
    for f in range(4):
        cv = base.copy()
        for (x, y) in seam:
            # the core of a seam (many seam neighbours) burns hotter
            nb = sum(((x + dx) % 16, (y + dy) % 16) in seam for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            cv.set(x, y, 6 + min(nb, 2) + f // 2 + (2 if (x * 7 + y * 3 + f) % 7 == 0 else 0))
        if f >= 2:                   # at its hottest the crust beside a seam's core is lit
            for (x, y) in seam:
                if (x, (y - 1) % 16) not in seam and cv.get(x, y - 1) < 4:
                    cv.set(x, y - 1, 4)
        frames.append(cv)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--sheet", default="")
    ap.add_argument("--sample", default="")
    ap.add_argument("--refs", default="", help="a folder of vanilla textures for a private comparison sheet")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    names = [n for n in a.only.split(",") if n] or sorted(TEXTURES)
    if not a.no_write:
        for n in names:
            im, meta = build(n)
            write(n, im, meta)
        print(f"wrote {len(names)} block textures")
    if a.sheet:
        print("sheet", sheet(names, a.sheet, refs_dir=a.refs or None))
    if a.sample:
        print("sample", sheet(names, a.sample, cols=4))


if __name__ == "__main__":
    main()
