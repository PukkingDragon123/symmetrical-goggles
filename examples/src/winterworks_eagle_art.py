#!/usr/bin/env python3
"""Winterworks pixel art for the eagle's blocks, item icons and the Falconer's Glove (docs/feathers/EAGLES.md).

    python examples/src/winterworks_eagle_art.py                 # write the textures and block models
    python examples/src/winterworks_eagle_art.py --preview DIR   # also write a contact sheet of the models to DIR

The eagle egg: a real bird's egg in block pixels, 4 px across and 6 px tall, built from four stacked boxes (a narrow
foot, the broad belly, the shoulder and the blunt top), so it is round from every side rather than a brick. Its shell is
off-white to buff, lighter at the top, nest-stained with rust-brown blotches gathered round the broad end and a few
darker specks. Two crack stages for the eggs in a nest (dark cracks with a lit lip, then more cracks and a chipped
hole near the top). Placed on the ground like turtle eggs (1-4 to a block, each egg turned its own way).

The eagle nest: a woven bowl of sticks wider than its block, as real eyries are. A floor mat lined with dry grass and down,
a ring of stick bundles round the edge (four straight runs and four corner bundles), a second ring turned half a step so
the bundles cross, a loose top layer of single sticks, a few sticks poking out at angles, and tufts of white down caught
on the rim (crossed planes). Eggs in the nest are separate overlay models, one per egg count and crack stage, laid on
its floor.

Only the angles vanilla allows (multiples of 22.5 degrees on one axis), every uv inside 0..16, every texture seeded, so
every run draws the same art.

Writes (namespace winterworks), textures/block:
    eagle_egg.png, eagle_egg_cracked.png, eagle_egg_very_cracked.png (one shell map, uvs laid out below)
    eagle_nest_sticks.png (stick bundles from the side), eagle_nest_top.png (woven from above),
    eagle_nest_lining.png (the floor: grass and down), eagle_nest_down.png (a down tuft, cut out)
models/block:
    eagle_egg_1..4.json (the eggs on the ground), eagle_nest.json,
    eagle_nest_eggs_<count>_<stage>.json (count 1-4, stage 0-2: the eggs in a nest)
textures/item: eagle_feather, eagle_egg, eagle_nest, falconers_glove (16 x 16 icons, docs/ICON_STYLE.md),
    falconers_glove_gauntlet (the worn gauntlet's texture)
models/item: falconers_glove_gauntlet.json and falconers_glove_gauntlet_left.json (the gauntlet as worn on either arm)
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"
TEX = RES / "textures/block"
MOD = RES / "models/block"


def hexrgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


# ---------------------------------------------------------------------------------------------------------- palettes
SHELL = ["#8f7d62", "#ad9a7a", "#c8b693", "#dccdab", "#ebe0c4", "#f6efdb"]       # buff to off-white
BLOT = ["#4f2a17", "#6b3a1f", "#87502c", "#a2683c", "#b98455"]                   # rust brown
CRACK = "#3d2a1c"
HOLE = "#24170f"
WOOD = ["#33251a", "#4a3626", "#634a33", "#7c6044", "#957857", "#ae9270", "#c6ad8b"]   # bark to cut wood
PALE = ["#5b5246", "#766c5d", "#928876", "#ada38f", "#c6bda9"]                   # weathered, bleached sticks
GRASS = ["#6f6332", "#8d7f42", "#a99a55", "#c3b46d"]                             # dry grass
DOWN = ["#b8ad9b", "#d6cdbd", "#ebe5d8", "#f7f3ea", "#fffdf8"]                   # down feathers


def new(w=16, h=16, fill=None):
    return Image.new("RGBA", (w, h), hexrgb(fill) if fill else (0, 0, 0, 0))


def put(im, x, y, c):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((x, y), hexrgb(c) if isinstance(c, str) else c)


# ---------------------------------------------------------------------------------------------------------- the egg
# Egg geometry (px, the egg's own frame: centre x/z = 0, foot at y = 0): (half width x, half width z, y0, y1) per
# box. Two crossed slabs (4 x 3 and 3 x 4) round off the vertical edges, a taller 3 x 3 core rounds the foot and the
# shoulder, and a 2 x 2 cap the top: an egg 4 px across and 5.5 tall, round from every side.
EGG = [(2.0, 1.5, 0.5, 4.0), (1.5, 2.0, 0.5, 4.0), (1.5, 1.5, 0.0, 4.75), (1.0, 1.0, 4.75, 5.5)]
EGG_H = 6
# The shell map: rows 0-5 the sides wrapped round (row 0 = the top of the egg), 4 px a side (north, east, south, west);
# rows 8-11 cols 0-3 the top cap, rows 8-11 cols 4-7 the underside.
SIDES = ("north", "east", "south", "west")


def egg_shell(stage):
    rnd = random.Random(7310)
    im = new()
    for y in range(16):
        for x in range(16):
            put(im, x, y, SHELL[2])
    # sides: lighter at the top, darker toward the foot, a soft lighter column on each side's upper left
    tone_by_row = [5, 4, 4, 3, 3, 2]
    for y in range(EGG_H):
        for x in range(16):
            t = tone_by_row[y]
            col = x % 4
            if col == 0 and y < 4:
                t = min(5, t + 1)
            if col == 3:
                t = max(1, t - 1)
            put(im, x, y, SHELL[t])
    # cap (from above): a lit disc, its lower right a tone down
    for y in range(8, 12):
        for x in range(0, 4):
            t = 5 if (x - 0) + (y - 8) < 3 else 4
            put(im, x, y, SHELL[t])
    for y in range(8, 12):        # underside
        for x in range(4, 8):
            put(im, x, y, SHELL[1] if (x + y) % 3 else SHELL[0])
    # blotches: rust-brown clusters round the broad (lower) half, a few dark specks
    blots = [(1, 3, "h"), (6, 4, "v"), (9, 2, "d"), (13, 3, "h"), (3, 5, "d"), (11, 4, "d"), (15, 1, "d"),
             (4, 1, "d"), (2, 9, "d"), (5, 10, "d")]
    for bx, by, shape in blots:
        cells = {"L": [(0, 0), (1, 0), (0, 1)], "h": [(0, 0), (1, 0)], "v": [(0, 0), (0, 1)], "d": [(0, 0)]}[shape]
        for i, (dx, dy) in enumerate(cells):
            tone = 2 if i == 0 else 3
            if shape == "d":
                tone = 1 if rnd.random() < 0.5 else 2
            put(im, bx + dx, by + dy, BLOT[tone])
    for bx, by in ((6, 0), (12, 2), (2, 2), (10, 5)):      # pale wash marks (old blotches under the shell's bloom)
        put(im, bx, by, BLOT[4])
    if stage >= 1:   # cracks running down from near the top, a lit lip above each
        for x0, path in ((2, [(0, 1), (0, 2), (1, 3)]), (9, [(0, 1), (1, 2), (1, 3)])):
            for dx, dy in path:
                put(im, x0 + dx, dy, CRACK)
                put(im, x0 + dx - 1, dy, SHELL[5])
    if stage >= 2:
        for x0, path in ((5, [(0, 0), (0, 1), (-1, 2), (-1, 3), (0, 4)]), (13, [(0, 1), (0, 2), (1, 3), (1, 4)])):
            for dx, dy in path:
                put(im, x0 + dx, dy, CRACK)
                if x0 + dx - 1 >= 0:
                    put(im, x0 + dx - 1, dy, SHELL[5])
        for x, y in ((9, 0), (10, 0)):    # a chip out of the shell by the top, a crack across the cap
            put(im, x, y, HOLE)
        put(im, 1, 9, CRACK)
        put(im, 2, 10, CRACK)
    return im


def egg_elements(cx, cz, rot, base_y=0.0, tex="#egg"):
    """The boxes of one egg centred at (cx, cz) on base_y, all turned `rot` degrees about y (one origin). Each face
    reads the shell map at its own height (the side wrap) and its own width, centred in that side's column."""
    els = []
    for hx, hz, y0, y1 in EGG:
        faces = {}
        for k, side in enumerate(SIDES):
            hw = hx if side in ("north", "south") else hz
            u0 = k * 4 + 2 - hw
            faces[side] = {"uv": [u0, EGG_H - y1, u0 + 2 * hw, EGG_H - y0], "texture": tex}
        faces["up"] = {"uv": [2 - hx, 10 - hz, 2 + hx, 10 + hz], "texture": tex}
        faces["down"] = {"uv": [6 - hx, 10 - hz, 6 + hx, 10 + hz], "texture": tex}
        e = {"from": [cx - hx, base_y + y0, cz - hz], "to": [cx + hx, base_y + y1, cz + hz], "faces": faces}
        if rot:
            e["rotation"] = {"angle": rot, "axis": "y", "origin": [cx, base_y, cz]}
        els.append(e)
    return els


GROUND = {1: [(8, 8, 22.5)],
          2: [(5.5, 6.5, 0), (10.5, 10, -22.5)],
          3: [(5, 5.5, 22.5), (11, 6.5, -22.5), (8, 11, 45)],
          4: [(5, 5, 0), (11, 5, 22.5), (5, 11, -22.5), (11, 11, 45)]}
NESTED = {1: [(8, 8, 22.5)],
          2: [(6.5, 7, 0), (10, 9.5, -22.5)],
          3: [(6, 6.5, 22.5), (10.5, 7, -22.5), (8, 10.5, 45)],
          4: [(6, 6, 0), (10.5, 6, 22.5), (6, 10.5, -22.5), (10.5, 10.5, 45)]}
NEST_FLOOR = 2.0
STAGES = ("eagle_egg", "eagle_egg_cracked", "eagle_egg_very_cracked")


def egg_model(n):
    els = [e for cx, cz, r in GROUND[n] for e in egg_elements(cx, cz, r)]
    return {"parent": "minecraft:block/block", "textures": {"particle": "winterworks:block/eagle_egg",
                                                             "egg": "winterworks:block/eagle_egg"}, "elements": els}


def nest_eggs_model(n, stage):
    tex = f"winterworks:block/{STAGES[stage]}"
    els = [e for cx, cz, r in NESTED[n] for e in egg_elements(cx, cz, r, NEST_FLOOR)]
    return {"ambientocclusion": False, "textures": {"particle": tex, "egg": tex}, "elements": els}


# ---------------------------------------------------------------------------------------------------------- the nest
def stick_row(im, y, h, x0, x1, ramp, rnd, cut=True):
    """One stick lying along x: top row lit, bottom row shaded, bark marks in pairs, a pale cut end."""
    for x in range(x0, x1):
        for dy in range(h):
            t = 4 if dy == 0 else (3 if dy < h - 1 else 2)
            if dy == 0 and (x - x0) % 5 in (3, 4) and h > 1:
                t = 3
            put(im, x % 16, y + dy, ramp[min(t, len(ramp) - 1)])
    if h > 1:
        k = x0 + 2 + rnd.randrange(3)
        while k < x1 - 2:
            put(im, k % 16, y + h - 1 if h > 2 else y, ramp[1])
            put(im, (k + 1) % 16, y + h - 1 if h > 2 else y, ramp[1])
            k += 4 + rnd.randrange(3)
    if cut:
        for dy in range(h):
            put(im, (x1 - 1) % 16, y + dy, ramp[min(len(ramp) - 1, 5 if dy == 0 else 4)])


def nest_sticks():
    rnd = random.Random(4411)
    im = new(fill=WOOD[0])
    for y in range(16):
        for x in range(16):
            if (x * 3 + y * 5) % 7 == 0:
                put(im, x, y, WOOD[1])
    rows = [(0, 2, 0, 11, WOOD), (1, 2, 12, 26, PALE), (3, 3, 4, 18, WOOD), (6, 2, 0, 7, PALE), (6, 2, 9, 22, WOOD),
            (8, 3, 2, 14, WOOD), (11, 2, 7, 21, PALE), (11, 2, 0, 5, WOOD), (13, 3, 3, 16, WOOD)]
    for y, h, x0, x1, ramp in rows:
        stick_row(im, y, h, x0, x1, ramp, rnd)
    for x, y in ((6, 5), (7, 5), (14, 10), (15, 10), (1, 10)):    # dry grass caught between
        put(im, x, y, GRASS[2])
    return im


def nest_top():
    rnd = random.Random(902)
    im = new(fill=WOOD[1])
    for y in range(16):
        for x in range(16):
            if (x + 2 * y) % 5 == 0:
                put(im, x, y, WOOD[0])
    # sticks along x, then along y over them (alternate ones under), a woven mat from above
    for y, x0, x1, ramp in ((1, 0, 10, WOOD), (5, 5, 16, PALE), (9, 0, 13, WOOD), (13, 3, 16, WOOD)):
        stick_row(im, y, 2, x0, x1, ramp, rnd)
    for x, y0, y1, ramp, over in ((2, 3, 15, PALE, True), (7, 0, 12, WOOD, False), (12, 2, 11, WOOD, True)):
        for y in range(y0, y1):
            under = not over and im.getpixel((x, y))[:3] != hexrgb(WOOD[1])[:3] and im.getpixel((x, y))[:3] != hexrgb(WOOD[0])[:3]
            if under:
                continue
            put(im, x, y, ramp[4])
            put(im, x + 1, y, ramp[2] if (y - y0) % 4 else ramp[1])
        put(im, x, y1 - 1, ramp[5] if len(ramp) > 5 else ramp[4])
    for x, y in ((10, 3), (11, 3), (4, 8), (5, 8), (14, 7), (0, 12), (1, 12)):
        put(im, x, y, GRASS[3])
    return im


def nest_lining():
    im = new(fill=WOOD[1])
    for y in range(16):
        for x in range(16):
            if (2 * x + y) % 6 == 0:
                put(im, x, y, WOOD[2])
            if (x + 3 * y) % 11 == 0:
                put(im, x, y, WOOD[0])
    for y, x0, x1 in ((2, 1, 6), (6, 9, 15), (11, 2, 8), (14, 10, 15), (8, 0, 3)):    # dry grass strands
        for x in range(x0, x1):
            put(im, x, y, GRASS[2] if (x - x0) % 3 else GRASS[3])
            put(im, x, y + 1, GRASS[0]) if (x - x0) % 2 == 0 else None
    for x, y0, y1 in ((12, 0, 4), (5, 8, 12)):
        for y in range(y0, y1):
            put(im, x, y, GRASS[1] if y % 2 else GRASS[2])
    clumps = [(3, 4, 3, 2), (10, 10, 3, 3), (12, 2, 2, 2), (1, 12, 2, 2), (7, 1, 2, 1), (13, 13, 2, 2)]
    for cx, cy, w, h in clumps:      # tufts of down, lit on their upper left
        for y in range(cy, cy + h):
            for x in range(cx, cx + w):
                t = 4 if (x == cx or y == cy) else 3
                if x == cx + w - 1 and y == cy + h - 1:
                    t = 2
                put(im, x, y, DOWN[t])
    return im


def nest_down():
    """A down tuft for the crossed planes: a soft plume rising from a stalk, wisps at the edge, cut out."""
    rows = ["................",
            "................",
            "................",
            "................",
            "................",
            "......55.5......",
            "....4555555.....",
            "...445554555....",
            "...444455555....",
            "..34444444554...",
            "...334444444....",
            "....33333443....",
            ".....223332.....",
            "......2222......",
            ".......22.......",
            "................"]
    im = new()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                put(im, x, y, DOWN[int(ch) - 1])
    return im


def mc_rot(direction):
    """A box's long axis pointing `direction` degrees (from +x toward +z): (long along 'x' or 'z', y angle)."""
    d = ((direction + 90) % 180) - 90          # -90..90
    if -45 <= d <= 45:
        return "x", -d
    return "z", 90 - d if d > 0 else -90 - d


def stick_box(cx, cy, cz, length, thick, height, direction, tex_side, tex_top, uvseed, tilt=0.0):
    axis, ang = mc_rot(direction)
    hl, ht = length / 2, thick / 2
    if axis == "x":
        lo, hi = [cx - hl, cy, cz - ht], [cx + hl, cy + height, cz + ht]
    else:
        lo, hi = [cx - ht, cy, cz - hl], [cx + ht, cy + height, cz + hl]

    def uv(w, h, k):
        w, h = min(16, w), min(16, h)
        u0 = (uvseed * 5 + k * 3) % max(1, int(16 - w) + 1)
        v0 = (uvseed * 7 + k * 5) % max(1, int(16 - h) + 1)
        return [u0, v0, u0 + w, v0 + h]

    long_faces = ("north", "south") if axis == "x" else ("east", "west")
    end_faces = ("east", "west") if axis == "x" else ("north", "south")
    faces = {}
    for k, f in enumerate(long_faces):
        faces[f] = {"uv": uv(length, height, k), "texture": tex_side}
    for k, f in enumerate(end_faces):
        faces[f] = {"uv": uv(thick, height, k + 2), "texture": tex_side}
    top = uv(length, thick, 4) if axis == "x" else uv(thick, length, 4)
    faces["up"] = {"uv": top, "texture": tex_top}
    faces["down"] = {"uv": top, "texture": tex_side}
    e = {"from": [round(v, 3) for v in lo], "to": [round(v, 3) for v in hi], "faces": faces}
    if ang:
        e["rotation"] = {"angle": ang, "axis": "y", "origin": [cx, cy, cz]}
    elif tilt:
        e["rotation"] = {"angle": tilt, "axis": "z" if axis == "x" else "x", "origin": [cx, cy, cz]}
    return e


def nest_model():
    els = []
    # the floor mat (lined on top)
    els.append({"from": [0.5, 0, 0.5], "to": [15.5, 2, 15.5], "faces": {
        "north": {"uv": [0, 2, 15, 4], "texture": "#sticks"}, "south": {"uv": [1, 6, 16, 8], "texture": "#sticks"},
        "east": {"uv": [0, 11, 15, 13], "texture": "#sticks"}, "west": {"uv": [1, 13, 16, 15], "texture": "#sticks"},
        "up": {"uv": [0.5, 0.5, 15.5, 15.5], "texture": "#lining"},
        "down": {"uv": [0.5, 0.5, 15.5, 15.5], "texture": "#top"}}})
    seed = 1
    # ring 1: four straight bundles and four corner bundles, round a circle of radius ~7.5
    for k in range(8):
        a = math.radians(k * 45)
        r = 7.0 if k % 2 == 0 else 6.6
        cx, cz = 8 + r * math.cos(a), 8 + r * math.sin(a)
        els.append(stick_box(cx, 0.5, cz, 7.5 if k % 2 == 0 else 6.5, 3.5, 4.0, k * 45 + 90, "#sticks", "#top", seed))
        seed += 1
    # ring 2: half a step round, a little higher and further out, so the bundles cross
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        cx, cz = 8 + 7.6 * math.cos(a), 8 + 7.6 * math.sin(a)
        els.append(stick_box(cx, 3.0, cz, 7.0, 3.0, 3.0, k * 45 + 22.5 + 90, "#sticks", "#top", seed))
        seed += 1
    # top layer: single sticks laid round the lip, longer than the bundles
    for k, (ang, r, ln) in enumerate(((0, 7.8, 10), (67.5, 7.4, 9), (135, 7.9, 10), (202.5, 7.5, 9), (270, 7.7, 10),
                                      (315, 7.2, 8))):
        a = math.radians(ang)
        cx, cz = 8 + r * math.cos(a), 8 + r * math.sin(a)
        els.append(stick_box(cx, 5.5, cz, ln, 1.0, 1.0, ang + 90, "#sticks", "#top", seed))
        seed += 1
    # sticks poking out: tilted up out of the rim, and one long one across the outside
    for k, (ang, ln, tilt) in enumerate(((30, 7, 22.5), (160, 6, 22.5), (250, 7, -22.5), (340, 5, 22.5))):
        a = math.radians(ang)
        cx, cz = 8 + 9.5 * math.cos(a), 8 + 9.5 * math.sin(a)
        # a stick pointing outward (radially): along x or z with a tilt so its end lifts
        if abs(math.cos(a)) > abs(math.sin(a)):
            e = stick_box(cx, 2.5, round(cz), ln, 1.0, 1.0, 0, "#sticks", "#top", seed)
            e["rotation"] = {"angle": tilt if math.cos(a) > 0 else -tilt, "axis": "z", "origin": [cx, 3, cz]}
        else:
            e = stick_box(round(cx), 2.5, cz, ln, 1.0, 1.0, 90, "#sticks", "#top", seed)
            e["rotation"] = {"angle": -tilt if math.sin(a) > 0 else tilt, "axis": "x", "origin": [cx, 3, cz]}
        els.append(e)
        seed += 1
    # down tufts caught on the rim (crossed planes) and a pad of down on the floor
    for k, (ang, r, s) in enumerate(((50, 6.2, 4), (125, 6.4, 3.5), (215, 6.0, 4), (300, 6.3, 3.5), (5, 6.5, 3))):
        a = math.radians(ang)
        cx, cz = 8 + r * math.cos(a), 8 + r * math.sin(a)
        y0 = 4.5
        for rot in (45, -45):
            els.append({"from": [cx - s / 2, y0, cz], "to": [cx + s / 2, y0 + s, cz],
                        "rotation": {"angle": rot, "axis": "y", "origin": [cx, y0, cz]}, "shade": False,
                        "faces": {"north": {"uv": [2, 4, 14, 16], "texture": "#down"},
                                  "south": {"uv": [2, 4, 14, 16], "texture": "#down"}}})
    for k in range(len(els)):
        for v in els[k]["from"] + els[k]["to"]:
            assert -16 <= v <= 32, els[k]
    return {"parent": "minecraft:block/block", "ambientocclusion": False,
            "textures": {"particle": "winterworks:block/eagle_nest_sticks", "sticks": "winterworks:block/eagle_nest_sticks",
                         "top": "winterworks:block/eagle_nest_top", "lining": "winterworks:block/eagle_nest_lining",
                         "down": "winterworks:block/eagle_nest_down"},
            "display": {"gui": {"rotation": [30, 225, 0], "translation": [0, 1.5, 0], "scale": [0.5, 0.5, 0.5]}},
            "elements": els}


# ---------------------------------------------------------------------------------------------------------- icons
# 16 x 16 item icons, drawn to docs/ICON_STYLE.md: a ramp a material, selective outlines in the item's own colour
# (never near-black), light from the top left, texture in neighbouring tones. Each is sixteen strings of tone letters.
def draw(rows, palette):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), rows
    im = new()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                put(im, x, y, palette[ch])
    return im


# A bald eagle's feather, quill bottom left, tip top right (vanilla's feather angle): a dark chocolate vane edged a tone
# darker, a pale shaft, and a white tip.
FEATHER = ["................",
           ".............wv.",
           "...........wWwv.",
           ".........bedwWv.",
           ".......beddqcv..",
           "......beddsca...",
           ".....bcddsca....",
           "....bdccsca.....",
           "...bdddsba......",
           "...bddsba.......",
           "..bddsba........",
           "..bdsa..........",
           "..bsa...........",
           "..s.............",
           ".q..............",
           "q..............."]
FEATHER_PAL = {"a": "#3f2a20", "b": "#5a3c2a", "c": "#6e4b36", "d": "#80583f", "e": "#996c4e", "s": "#b39a7a",
               "q": "#b6a07c", "v": "#b3a999", "w": "#d9d2c5", "W": "#f2eee5"}

# The Falconer's Glove: an upright leather falconry gauntlet as a vanilla leather piece (the gauntlet's palette, GPAL).
def glove_rows():
    """An upright falconer's gauntlet: four thick fingers and a thumb, a quilted back, a riveted strap with a brass
    buckle, a long flared cuff with a stitched seam and a dark rolled band, a feather tassel hanging from the buckle."""
    g = [["."] * 16 for _ in range(16)]
    fill = {}
    for x0, top in ((4, 3), (6, 2), (8, 2), (10, 4)):          # fingers, 2 px each
        for y in range(top, 7):
            fill[(x0, y)] = "8" if y == top else "7"
            fill[(x0 + 1, y)] = "6" if y == top else "5"
    for y in (6, 7, 8):                                         # the thumb, angled out
        for x in ((2, 3) if y > 6 else (3,)):
            fill[(x, y)] = "7" if x == 2 or y == 6 else "6"
    for y in range(7, 10):                                      # the back of the hand: quilted
        for x in range(4, 12):
            fill[(x, y)] = "6"
    for x, y in ((7, 7), (8, 7), (6, 8), (9, 8), (7, 9), (8, 9)):     # a diamond of quilting stitches
        fill[(x, y)] = "T"
    for x, y in ((7, 8), (8, 8)):
        fill[(x, y)] = "7"
    for x, y in ((4, 6), (6, 6), (8, 6)):                       # scuffed knuckles
        fill[(x, y)] = "8"
    for x in range(3, 13):                                      # the strap
        fill[(x, 10)] = "3"
    fill[(5, 10)] = "b"
    fill[(9, 10)], fill[(10, 10)], fill[(11, 10)] = "a", "b", "c"
    buckle_low = {(9, 11): "c", (10, 11): "2", (11, 11): "d"}
    for y, (x0, x1) in ((11, (3, 12)), (12, (2, 13)), (13, (2, 13)), (14, (1, 14))):   # the flared cuff
        for x in range(x0, x1 + 1):
            if y == 14:
                c = "3"                                             # the rolled band
            elif y == 13:
                c = "5" if x < 8 else "4"                           # its lit roll
            elif y == 12:
                c = "T" if x % 2 == 0 else "5"                      # the stitched seam
            else:
                c = "6" if x < 6 else "5" if x < 10 else "4"
            fill[(x, y)] = c
    fill[(1, 14)] = "4"
    fill.update(buckle_low)
    for (x, y), c in fill.items():
        g[y][x] = c
    for (x, y) in list(fill):                                   # outline in the leather's own dark
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < 16 and 0 <= ny < 16 and (nx, ny) not in fill and g[ny][nx] == ".":
                g[ny][nx] = "2" if (dx < 0 or dy < 0) else "1"
    for (x, y), c in {(12, 11): "C", (13, 11): "D", (13, 12): "x", (14, 12): "h", (12, 13): "w", (13, 13): "x",
                      (14, 13): "g", (12, 14): "W", (13, 14): "y", (14, 14): "h", (12, 15): "x"}.items():
        g[y][x] = c                                             # the tassel: cord, white and brown feathers
    return ["".join(r) for r in g]


EGG_PAL = {"A": "#8c7758", "B": "#ad9874", "C": "#cbb892", "D": "#e2d4b0", "E": "#f2e9d0", "F": "#fffaec",
           "R": "#6e3b22", "S": "#8f5530", "T": "#b07a4c"}


def egg_icon_rows():
    """The egg: an oval 10 x 14 shaded as a ball lit from the top left, rust blotches round its broad end."""
    span = {1: (6, 9), 2: (5, 10), 3: (4, 11), 4: (4, 11), 5: (3, 12), 6: (3, 12), 7: (3, 12), 8: (3, 12), 9: (3, 12),
            10: (3, 12), 11: (4, 11), 12: (4, 11), 13: (5, 10), 14: (6, 9)}
    rows = [["."] * 16 for _ in range(16)]
    inside = {(x, y) for y, (a, b) in span.items() for x in range(a, b + 1)}
    for x, y in inside:
        edge = any((x + dx, y + dy) not in inside for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        nx, ny = (x - 7.5) / 5.0, (y - 7.8) / 7.0
        lit = -0.62 * nx - 0.78 * ny          # light from the top left
        if edge:
            ch = "B" if lit > 0.05 else "A"
        else:
            ch = "F" if lit > 0.62 else "E" if lit > 0.25 else "D" if lit > -0.25 else "C"
        rows[y][x] = ch
    for x, y in ((5, 3), (6, 3), (5, 4)):     # the highlight, high on the left
        rows[y][x] = "F"
    blot = {(8, 9): "S", (9, 9): "R", (9, 10): "S", (5, 10): "S", (6, 10): "T", (10, 6): "T", (11, 7): "S",
            (7, 12): "S", (8, 12): "R", (4, 8): "T", (5, 8): "S", (8, 5): "T", (6, 6): "T", (10, 11): "T"}
    for (x, y), ch in blot.items():
        rows[y][x] = ch
    return ["".join(r) for r in rows]


NEST_PAL = {"1": "#4a3524", "2": "#634a33", "3": "#7d6044", "4": "#987a57", "5": "#b49670", "6": "#cdb38c",
            "0": "#3b2a1c", "E": "#f1e8d0", "e": "#cdbb98", "r": "#8a5232", "W": "#f8f4ea", "w": "#d8d0c0",
            "g": "#b8a85e"}
# A woven nest from a little above: the far rim lit, the bowl's shadow inside with two eggs and a tuft of down, sticks
# across the near side in rows, a couple poking out.
NEST = ["................",
        "................",
        "................",
        "................",
        "..5.....6.......",
        "...4566545665...",
        ".45320000000245.",
        "45420EE000EeW254",
        "3542EEEe0EEeWw43",
        "45342eEee0eew524",
        "3456543324455431",
        ".244333455432221",
        "..3554443333442.",
        "..1233455543221.",
        "....12222221111.",
        "................"]


def icons():
    return {"eagle_feather": draw(FEATHER, FEATHER_PAL), "eagle_egg": draw(egg_icon_rows(), EGG_PAL),
            "eagle_nest": draw(NEST, NEST_PAL), "falconers_glove": draw(glove_rows(), GPAL)}


# ---------------------------------------------------------------------------------------------------------- the gauntlet
# The Falconer's Glove as worn: a snug blocky leather sleeve over the forearm and hand of the player's arm cube, in item
# space where vanilla's third-person item layer puts the lower arm (x 6..10, y 4..8, z 8..14 px for either arm, the
# hand end at z = 8, the arm's front facing +y; arm px P is item px (7 - P.x, 6 - P.z, 18 - P.y) on the right arm). The
# sleeve is half a pixel bigger than the arm all round and closed over the fist, with stitched seams along it and worn,
# scuffed knuckles; a thick quilted perch pad on its front (diamond stitching, talon scratches), where the eagle stands
# (its top centre at (8, 9.5, 10.25): EagleEntity.PAD_*); a dark riveted wrist strap with a brass buckle on the outer
# side; a rolled, stitched cuff band 1 px bigger than the arm, open at the elbow end; and a tassel of three eagle
# feathers tied to the buckle with a cord, hanging. The left-arm model is its mirror image, so the buckle and tassel are
# on the outer side of either arm. A 32 x 32 texture at one texel a pixel (uvs are in sixteenths of it, so a texel is
# half a uv unit), every face its own region.
LEATHER = ["#2f1d12", "#3f2819", "#4a2e1d", "#5e3b25", "#70462c", "#815133", "#93603d", "#a6714a", "#bf8a5c"]
GPAL = {str(i): c for i, c in enumerate(LEATHER)}
GPAL.update({"T": "#dcbb86", "t": "#a98a5e",                                      # waxed thread, lit and shaded
             "a": "#f0dc98", "b": "#d4b25e", "c": "#9c7a36", "d": "#6e5422",       # brass, light to dark
             "k": "#c9a173",                                                      # a talon scratch, scuffed pale
             "W": "#fffdf6", "w": "#f4f0e6", "x": "#cfc8bb", "y": "#9e978b",       # white feather
             "f": "#2e1f19", "g": "#4a3226", "h": "#6e4b36",                       # brown feather
             "C": "#c8a46e", "D": "#8c6a42"})                                      # cord
# Every face's art: rows top to bottom, u left to right as the face's uv runs. Sleeve sides: u runs along the arm
# (east: the elbow end at u = 0; west: the hand end at u = 0), v down from the arm's front.
GART = {
    # the sleeve over the hand: broad leather, a dashed seam along the middle of each side, the knuckle end worn pale
    "hand_east": ["66667", "55567", "TT5TT", "44555", "33344"],
    "hand_west": ["76666", "76555", "TT5TT", "55544", "44333"],
    "hand_up": ["66666", "66666", "66666", "66666", "66666"],
    # the palm side: a seam along the arm
    "hand_down": ["44T44", "44T44", "44444", "44T44", "33T43"],
    # the fist: a broad worn patch over the knuckles, a crease under them
    "hand_end": ["66766", "67776", "55555", "44444", "33333"],
    # the quilted perch pad: a darker welt round the edge, a broad top with one quilting crease, a scuff and two talon
    # scratches; its stitching runs along the lit top edge of each side
    "pad_top": ["555555", "566665", "565565", "56kk75", "555555"],
    "pad_north": ["7TT7TT", "455554"], "pad_south": ["TT7TT7", "455554"],
    "pad_east": ["7TT7T", "44544"], "pad_west": ["T7TT7", "44544"],
    # the rolled cuff band, darker, a lit roll at its edge, a dashed stitch line round it
    "cuff_up": ["666666", "TT5TT5", "333333"],
    "cuff_down": ["555555", "TT4TT4", "222222"],
    "cuff_east": ["535", "5T3", "5T3", "535", "5T3", "5T3"],
    "cuff_west": ["535", "3T5", "3T5", "535", "3T5", "3T5"],
    "cuff_ring": ["444444", "433334", "432234", "432234", "433334", "333333"],
    "welt_ring": ["444444", "4....3", "4....3", "4....3", "4....3", "333333"],
    # the strap, riveted
    "strap_east": ["32", "22", "bc", "22", "21"], "strap_west": ["23", "22", "cb", "22", "12"],
    "strap_down": ["2b22b", "22222"],
    # the brass buckle: a lit frame, the prong over the strap
    "buckle": ["aab", "bcd", "bdd"],
    "cord": ["CC", "DC"],
    # the tassel, u from the tie to the tip: a white tail feather, a dark flight feather with a pale tip, a short one
    "feather_a": ["CxwwwwW", "Dyxxwwx"],
    "feather_b": ["Chhghxw", "Dgfgfyx"],
    "feather_c": ["Chghg", "Dgfgf"],
}
# texel regions (x, y) of each face's art in the texture (sizes from the art)
GT = {"hand_east": (0, 0), "hand_west": (5, 0), "hand_up": (10, 0), "hand_down": (15, 0), "hand_end": (20, 0),
      "buckle": (26, 0), "cord": (29, 0), "strap_east": (26, 4), "strap_west": (28, 4), "strap_down": (25, 10),
      "pad_top": (0, 6), "pad_north": (6, 6), "pad_south": (6, 8), "pad_east": (12, 6), "pad_west": (12, 8),
      "cuff_up": (0, 12), "cuff_down": (6, 12), "cuff_east": (12, 12), "cuff_west": (16, 12),
      "cuff_ring": (0, 18), "welt_ring": (6, 18), "feather_a": (12, 18), "feather_b": (12, 20), "feather_c": (12, 22)}


def _size(name):
    art = GART[name]
    return len(art[0]), len(art)


def gauntlet_texture():
    im = new(32, 32)
    for name, (x0, y0) in GT.items():
        for y, row in enumerate(GART[name]):
            for x, ch in enumerate(row):
                if ch != ".":
                    put(im, x0 + x, y0 + y, GPAL[ch])
    return im


def _uv(name, flip=False):
    x, y = GT[name]
    w, h = _size(name)
    u0, v0, u1, v1 = x / 2, y / 2, (x + w) / 2, (y + h) / 2
    return [u1, v0, u0, v1] if flip else [u0, v0, u1, v1]


def gauntlet_model(left=False):
    """The gauntlet's item model (right arm, or its mirror image for the left)."""
    T = "#gauntlet"

    def faces(**kw):
        return {f: {"uv": _uv(*(r if isinstance(r, tuple) else (r,))), "texture": T} for f, r in kw.items()}

    def feather(name, x, y, length, angle):
        return {"name": name, "from": [x, y - 1, 11 - length], "to": [x, y + 1, 11],
                "rotation": {"origin": [x, y, 11], "axis": "x", "angle": angle},
                "faces": faces(east=(name, True), west=name)}

    els = [
        {"name": "hand", "from": [5.5, 3.5, 7.5], "to": [10.5, 8.5, 12.5],
         "faces": faces(north="hand_end", east="hand_east", west="hand_west", up="hand_up", down="hand_down")},
        {"name": "pad", "from": [5, 7.5, 7.75], "to": [11, 9.5, 12.75],
         "faces": faces(up="pad_top", north="pad_north", south="pad_south", east="pad_east", west="pad_west")},
        {"name": "strap", "from": [5.3, 3.3, 10], "to": [10.7, 8.7, 12],
         "faces": faces(east="strap_east", west="strap_west", down="strap_down")},
        {"name": "buckle", "from": [10.7, 4.5, 9.5], "to": [11.2, 7.5, 12.5],
         "faces": faces(east="buckle", north="buckle", south="buckle", up="buckle", down="buckle")},
        {"name": "cuff", "from": [5, 3, 12], "to": [11, 9, 15],
         "faces": faces(north="cuff_ring", south="welt_ring", east="cuff_east", west="cuff_west", up="cuff_up",
                        down="cuff_down")},
        {"name": "cord", "from": [11.2, 5, 10.5], "to": [11.7, 6, 11.5],
         "faces": faces(east="cord", north="cord", south="cord", up="cord", down="cord")},
        # tied at the buckle, hanging between the hand end and the arm's back: down whether the arm hangs or is raised
        feather("feather_a", 11.45, 5.5, 7, -45),
        feather("feather_b", 11.6, 5.5, 7, -22.5),
        feather("feather_c", 11.75, 5.0, 5, -45),
    ]
    if left:                                       # mirror x: every face's u flips with it
        for e in els:
            e["from"], e["to"] = [16 - e["to"][0]] + e["from"][1:], [16 - e["from"][0]] + e["to"][1:]
            fs = {}
            for f, d in e["faces"].items():
                u0, v0, u1, v1 = d["uv"]
                fs[{"east": "west", "west": "east"}.get(f, f)] = dict(d, uv=[u1, v0, u0, v1])
            e["faces"] = fs
            if "rotation" in e:
                r = e["rotation"]
                e["rotation"] = {"origin": [16 - r["origin"][0]] + r["origin"][1:], "axis": r["axis"],
                                 "angle": -r["angle"] if r["axis"] != "x" else r["angle"]}
    return {"textures": {"gauntlet": "winterworks:item/falconers_glove_gauntlet",
                         "particle": "winterworks:item/falconers_glove_gauntlet"},
            "elements": els}


# ---------------------------------------------------------------------------------------------------------- output
def textures():
    out = {STAGES[s]: egg_shell(s) for s in range(3)}
    out.update({"eagle_nest_sticks": nest_sticks(), "eagle_nest_top": nest_top(), "eagle_nest_lining": nest_lining(),
                "eagle_nest_down": nest_down()})
    return out


def models():
    out = {f"eagle_egg_{n}": egg_model(n) for n in range(1, 5)}
    out["eagle_nest"] = nest_model()
    for n in range(1, 5):
        for s in range(3):
            out[f"eagle_nest_eggs_{n}_{s}"] = nest_eggs_model(n, s)
    return out


def write_all():
    TEX.mkdir(parents=True, exist_ok=True)
    MOD.mkdir(parents=True, exist_ok=True)
    for name, im in textures().items():
        im.save(TEX / f"{name}.png")
    for name, m in models().items():
        (MOD / f"{name}.json").write_text(json.dumps(m, indent=1) + "\n")
    (RES / "textures/item").mkdir(parents=True, exist_ok=True)
    for name, im in icons().items():
        im.save(RES / "textures/item" / f"{name}.png")
    gauntlet_texture().save(RES / "textures/item/falconers_glove_gauntlet.png")
    (RES / "models/item").mkdir(parents=True, exist_ok=True)
    for name, left in (("falconers_glove_gauntlet", False), ("falconers_glove_gauntlet_left", True)):
        (RES / "models/item" / f"{name}.json").write_text(json.dumps(gauntlet_model(left), indent=1) + "\n")


def preview(dst):
    sys.path.insert(0, str(Path(__file__).parent))
    from mc_blockmodel import Resources, Scene, sheet
    res = Resources([str(ROOT / "mods/winterworks/src/main/resources")])
    ims = []
    for title, refs in (("nest", ["winterworks:block/eagle_nest"]),
                        ("nest + 3 eggs", ["winterworks:block/eagle_nest", "winterworks:block/eagle_nest_eggs_3_0"]),
                        ("nest + 4, cracked", ["winterworks:block/eagle_nest", "winterworks:block/eagle_nest_eggs_4_2"]),
                        ("eggs 1", ["winterworks:block/eagle_egg_1"]), ("eggs 4", ["winterworks:block/eagle_egg_4"])):
        for view in ("iso", (-20, 55), (30, 12)):
            s = Scene(res)
            for ref in refs:
                s.model(ref)
            ims.append(s.render(view=view, size=(300, 240), background=(44, 52, 64), title=None))
    sheet(ims, 3).save(Path(dst) / "eagle_blocks.png")
    tx = textures()
    strip = Image.new("RGBA", (len(tx) * 132, 132), (44, 52, 64, 255))
    for i, im in enumerate(tx.values()):
        strip.alpha_composite(im.resize((128, 128), Image.NEAREST), (i * 132 + 2, 2))
    strip.save(Path(dst) / "eagle_block_textures.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    if not a.no_write:
        write_all()
    if a.preview:
        preview(a.preview)


if __name__ == "__main__":
    main()
