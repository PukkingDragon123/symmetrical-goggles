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
textures/item/worn: falconers_glove_gauntlet (the worn gauntlet's 64 x 64 model texture, kept out of the icon folder)
models/item: falconers_glove_gauntlet.json and falconers_glove_gauntlet_left.json (the gauntlet as worn on either arm)
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import zlib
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
# The Falconer's Glove icon: a gloved fist seen from the front, in vanilla item style (docs/ICON_STYLE.md, checked with
# examples/src/icon16_kit.py): four curled fingers lit on their left with worn knuckles, the thumb across them, a dark
# strap with a brass rivet and buckle, a flared cuff with a stitched seam over a darker rolled band, and a small brown
# feather tassel with a pale tip tied to the buckle. Light from the top left; the silhouette in the leather's own tones,
# lighter on the lit side, never black. Leather ramp 0-5 (icon16_kit.ramp("#56301d", "#e0a06a", 6, shift=8)), brass
# e-i, feather m-o and x.
GLOVE_ICON = ["................",
              "................",
              "......2222......",
              "....22535321....",
              "...2534242530...",
              "...2424242420...",
              "...1313131310...",
              ".245544432310...",
              ".234333321210...",
              "..12111112320...",
              "...1221gih110...",
              "...01h11g1e10f..",
              "..24444443332.o.",
              "..23442442441onm",
              ".221111111110nnm",
              "..............x."]
GLOVE_ICON_PAL = {"0": "#56301d", "1": "#71442d", "2": "#8c593c", "3": "#a67149", "4": "#c28958", "5": "#e0a06a",
                  "e": "#6e4c18", "f": "#947140", "g": "#b59c65", "h": "#d7c88e", "i": "#fff3b8",
                  "m": "#4c3226", "n": "#694838", "o": "#866148", "x": "#b9adb2"}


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
            "eagle_nest": draw(NEST, NEST_PAL), "falconers_glove": draw(GLOVE_ICON, GLOVE_ICON_PAL)}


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
BRASS = ["#4f3812", "#7d5c22", "#ab8636", "#d4b257", "#f1dc93", "#fff6d6"]
GPAL = {str(i): c for i, c in enumerate(LEATHER)}
GPAL.update({"T": "#c9a878", "t": "#a3855a",                                      # waxed thread, lit and shaded
             "a": BRASS[5], "b": BRASS[4], "c": BRASS[3], "d": BRASS[2], "e": BRASS[1], "z": BRASS[0],   # brass
             "W": "#fffdf6", "w": "#f1ede3", "x": "#d3ccbf", "y": "#a39c90",       # white feather
             "f": "#2b1d17", "g": "#46302a", "h": "#6b4a37", "s": "#b8a07e",       # brown feather and its shaft
             "C": "#d1ae78", "D": "#9b7748", "E": "#6a4e2e"})                      # cord
GS = 2                                    # texels per pixel on the worn gauntlet
GTEX = 64                                 # its texture size


class Face:
    """A face's art as a grid of palette keys; leather tones are the digits 0-8."""

    def __init__(self, w, h, tone=5):
        self.w, self.h = w, h
        self.g = [[str(tone)] * w for _ in range(h)]

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < self.w and 0 <= y < self.h else None

    def set(self, x, y, k):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = k

    def shift(self, x, y, d):
        k = self.get(x, y)
        if k is not None and k.isdigit():
            self.g[y][x] = str(max(0, min(len(LEATHER) - 1, int(k) + d)))

    def rows(self):
        return ["".join(r) for r in self.g]

    # --------------------------------------------------------------- leather modelling
    def grain(self, salt, every=(4, 3), p=0.4):
        """Leather grain: short, sparse dark creases on a staggered lattice, each with a lit texel over its left end."""
        p *= 0.5
        cw, ch = every
        for r in range(-1, self.h // ch + 2):
            for c in range(-1, self.w // cw + 2):
                if _hh(salt, r, c) > p:
                    continue
                x = c * cw + (r % 2) * (cw // 2) + int(_hh(salt, r, c, "x") * (cw - 1))
                y = r * ch + int(_hh(salt, r, c, "y") * ch)
                self.shift(x, y, -1)
                self.shift(x + 1, y, -1)
                self.shift(x, y - 1, 1)

    def vgrad(self, top=1, bottom=-1, n=2):
        for y in range(self.h):
            d = top if y < n else bottom if y >= self.h - n else 0
            for x in range(self.w):
                self.shift(x, y, d)

    def wear(self, top=True, left=True, bottom=False, right=False, d=1):
        """Worn, lighter edges (corners twice)."""
        for x in range(self.w):
            if top:
                self.shift(x, 0, d)
            if bottom:
                self.shift(x, self.h - 1, d)
        for y in range(self.h):
            if left:
                self.shift(0, y, d)
            if right:
                self.shift(self.w - 1, y, d)

    def seam_h(self, y, x0=0, x1=None, stitch=(2, 1)):
        """A stitched seam along a row: a dark groove with a lit lip under it and stitches over it."""
        x1 = self.w if x1 is None else x1
        on, off = stitch
        for x in range(x0, x1):
            self.shift(x, y, -2)
            self.shift(x, y + 1, 1)
            if (x - x0) % (on + off) < on:
                self.set(x, y - 1, "t")

    def seam_v(self, x, y0=0, y1=None, stitch=(2, 1)):
        y1 = self.h if y1 is None else y1
        on, off = stitch
        for y in range(y0, y1):
            self.shift(x, y, -2)
            self.shift(x + 1, y, 1)
            if (y - y0) % (on + off) < on:
                self.set(x - 1, y, "t")

    def crease_v(self, x, wobble=(0, 0, 1, 1, 0)):
        """A wrist crease across the arm: a dark fold with a lit ridge beside it, wavering a texel."""
        for y in range(self.h):
            xx = x + wobble[y % len(wobble)]
            self.shift(xx, y, -2)
            self.shift(xx - 1, y, 1)

    def crease_h(self, y, wobble=(0, 0, 1, 1, 0)):
        for x in range(self.w):
            yy = y + wobble[x % len(wobble)]
            self.shift(x, yy, -2)
            self.shift(x, yy - 1, 1)

    def rivet(self, x, y):
        for (dx, dy), k in {(0, 0): "a", (1, 0): "c", (0, 1): "d", (1, 1): "e"}.items():
            self.set(x + dx, y + dy, k)

    def scratch(self, pts):
        """A talon scratch: a dark gouge with a scuffed, lighter lip along its upper side."""
        for x, y in pts:
            self.set(x, y, "3")
            self.shift(x, y - 1, 1)


def _hh(*k):
    return (zlib.crc32("/".join(map(str, k)).encode()) & 0xFFFF) / 0xFFFF


def hand_side(east):
    """A sleeve side, 5 x 5 px: u along the arm (east: elbow end at u = 0), v down from the pad. The pad hides the top
    row; under it a band of shadow, a stitched seam along the middle, a wrist crease by the strap, a worn knuckle end."""
    f = Face(10, 10, 5)
    f.grain("hand_side", p=0.3)
    for x in range(10):
        f.shift(x, 2, -2)
        f.shift(x, 3, -1)
    f.vgrad(0, -1, 2)
    f.seam_h(6, 0, 10, stitch=(2, 2))
    f.crease_v(6, (0, 0, 0, 1, 1, 1, 0, 0, 0, 0))
    for y in range(10):
        f.shift(9, y, 1)
    if not east:
        f.g = [r[::-1] for r in f.g]
    return f


def hand_down():
    """The palm side: a stitched seam along the arm, two palm creases, grain."""
    f = Face(10, 10, 4)
    f.grain("palm")
    f.seam_v(5, 0, 10)
    f.crease_h(3, (0, 1, 1, 0, 0))
    f.crease_h(7, (0, 0, 1, 1, 0))
    return f


def hand_end():
    """The fist: four scuffed knuckles under the pad, a crease under them, the fingers' ends below."""
    f = Face(10, 10, 5)
    f.grain("fist", p=0.3)
    for k in range(4):
        x0 = 1 + k * 2
        f.shift(x0, 2, 3)
        f.shift(x0 + 1, 2, 2)
        f.shift(x0, 3, 1)
        f.shift(x0 + 1, 3, 0)
        f.shift(x0 + 1, 4, -1)
    f.crease_h(5, (0, 0, 0, 0, 0))
    for k in range(1, 4):
        for y in range(6, 10):
            f.shift(k * 2 + 1, y, -1)
    f.vgrad(0, -1, 2)
    for x in range(10):
        f.shift(x, 0, -2)
        f.shift(x, 1, -1)
    f.wear(top=False, left=True, right=True)
    return f


def pad_top():
    """The quilted perch block: three padded channels stitched down along the arm, each cushion modelled as a roll
    (lit left edge, its crown, a shaded right side), the welt worn lighter along the top edge and darker along the
    bottom, and three talon gouges where the eagle grips."""
    f = Face(12, 10, 5)
    roll = {0: 6, 1: 6, 2: 5, 3: 4}
    for y in range(10):
        for x in range(12):
            if x in (4, 8):
                f.set(x, y, "t" if y % 4 in (1, 2) else "2")
            else:
                f.set(x, y, str(roll[(x - (0 if x < 4 else 5 if x < 8 else 9)) if x < 4 else min(3, x - (5 if x < 8 else 9))]))
    for x in range(12):
        if x not in (4, 8):
            f.shift(x, 0, 1)
            f.shift(x, 9, -1)
    f.scratch([(1, 4), (2, 5)])
    f.scratch([(6, 3), (7, 4)])
    f.scratch([(10, 6), (11, 7)])
    return f


def pad_side(w):
    """The padded block's side: a worn, lit welt, its stitching, the padding bulging, shadow under it."""
    f = Face(w, 4, 5)
    for x in range(w):
        f.shift(x, 0, 2)
        f.set(x, 1, "t" if x % 4 in (0, 1) else "4")
        f.shift(x, 3, -2)
    f.grain("pad_side" + str(w), every=(4, 2), p=0.3)
    return f


def cuff_band(n, across):
    """The rolled cuff band, `across` texels from the hand side to the elbow opening: a shadowed joint, the lit roll,
    a stitched seam, darker leather to the worn rim."""
    prof = ["2", "5", "4", "s", "3", "2"]
    f = Face(n, across, 4)
    for y, k in enumerate(prof[:across]):
        for x in range(n):
            if k == "s":
                f.set(x, y, "t" if x % 4 in (0, 1) else "3")
            else:
                f.set(x, y, k)
    f.grain("cuff" + str(n), every=(4, 3), p=0.25)
    for x in range(n):
        f.shift(x, across - 1, 1)                     # the worn rim of the opening
    return f


def transpose(f, flip=False):
    g = Face(f.h, f.w)
    g.g = [[f.g[y][x] for y in (range(f.h - 1, -1, -1) if flip else range(f.h))] for x in range(f.w)]
    return g


def cuff_ring():
    f = Face(12, 12, 2)
    for y in range(12):
        for x in range(12):
            if x in (0, 11) or y in (0, 11):
                f.set(x, y, "4" if x == 0 or y == 0 else "3")
    return f


def welt_ring():
    """The open elbow end: a two-texel rolled rim, lit on its upper left, the opening transparent."""
    f = Face(12, 12, 4)
    for y in range(12):
        for x in range(12):
            if 2 <= x < 10 and 2 <= y < 10:
                f.set(x, y, ".")
            elif x in (1, 10) or y in (1, 10):
                f.set(x, y, "2")
            elif x == 0 or y == 0:
                f.set(x, y, "5")
            else:
                f.set(x, y, "3")
    return f


def strap(w, h, rivets, vertical=True):
    """The dark riveted wrist strap: lit and shaded edges, brass rivets."""
    f = Face(w, h, 2)
    for y in range(h):
        for x in range(w):
            if (vertical and x == 0) or (not vertical and y == 0):
                f.set(x, y, "3")
            elif (vertical and x == w - 1) or (not vertical and y == h - 1):
                f.set(x, y, "1")
    for x, y in rivets:
        f.rivet(x, y)
    return f


def buckle():
    """A brass buckle frame: lit top-left, dark bottom-right, a highlight, the prong over the strap in the opening."""
    f = Face(6, 6, "c")
    rows = ["bbbbbc",
            "baddcd",
            "bd1cze",
            "bd1cze",
            "bdzzze",
            "cdeeee"]
    f.g = [list(r) for r in rows]
    return f


def cord():
    f = Face(4, 4)
    f.g = [["C" if (x - y) % 4 < 2 else "D" for x in range(4)] for y in range(4)]
    return f


def feather(n, kind):
    """A tassel feather, u from the tie to the tip: cord-wrapped root, the vane edges, a shaft, a rounded tip."""
    f = Face(n, 4, "w")
    for x in range(n):
        for y in range(4):
            if kind == "white":
                k = "W" if y == 0 else "w" if y == 1 else "x" if y == 2 else "y"
                if y == 2 and 2 < x < n - 2:
                    k = "x"
                if y == 1 and 2 < x < n - 2:
                    k = "w"
            else:
                k = "h" if y == 0 else "g" if y == 1 else "s" if y == 2 and 2 < x < n - 2 else "f"
                if kind == "tipped" and x >= n - 3:
                    k = "W" if y < 2 else "x"
            f.g[y][x] = k
        if x < 2:
            for y in range(4):
                f.g[y][x] = "C" if (x + y) % 2 == 0 else "D"
    for y in (0, 3):
        f.g[y][n - 1] = "."
    return f


def gauntlet_faces():
    return {
        "hand_east": hand_side(True), "hand_west": hand_side(False), "hand_up": Face(10, 10, 4),
        "hand_down": hand_down(), "hand_end": hand_end(),
        "pad_top": pad_top(), "pad_north": pad_side(12), "pad_south": pad_side(12),
        "pad_east": pad_side(10), "pad_west": pad_side(10),
        "cuff_up": cuff_band(12, 6), "cuff_down": cuff_band(12, 6),
        "cuff_east": transpose(cuff_band(12, 6), flip=True), "cuff_west": transpose(cuff_band(12, 6), flip=False),
        "cuff_ring": cuff_ring(), "welt_ring": welt_ring(),
        "strap_east": strap(4, 10, [(1, 4)]), "strap_west": strap(4, 10, [(1, 4)]),
        "strap_down": strap(10, 4, [(2, 1), (6, 1)], vertical=False),
        "buckle": buckle(), "cord": cord(),
        "feather_a": feather(14, "white"), "feather_b": feather(14, "tipped"), "feather_c": feather(10, "brown"),
    }


GART = {k: f.rows() for k, f in gauntlet_faces().items()}


def _pack():
    """Shelf-pack every face's art into the texture."""
    pos, x, y, shelf = {}, 0, 0, 0
    for name in sorted(GART, key=lambda n: (-len(GART[n]), n)):
        w, h = len(GART[name][0]), len(GART[name])
        if x + w > GTEX:
            x, y, shelf = 0, y + shelf, 0
        pos[name] = (x, y)
        x += w
        shelf = max(shelf, h)
    assert y + shelf <= GTEX
    return pos


GT = _pack()


def _size(name):
    art = GART[name]
    return len(art[0]), len(art)


def gauntlet_texture():
    im = new(GTEX, GTEX)
    for name, (x0, y0) in GT.items():
        for y, row in enumerate(GART[name]):
            for x, ch in enumerate(row):
                if ch != ".":
                    put(im, x0 + x, y0 + y, GPAL[ch])
    return im


def _uv(name, flip=False):
    x, y = GT[name]
    w, h = _size(name)
    k = GTEX / 16
    u0, v0, u1, v1 = x / k, y / k, (x + w) / k, (y + h) / k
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
    return {"textures": {"gauntlet": "winterworks:item/worn/falconers_glove_gauntlet",
                         "particle": "winterworks:item/worn/falconers_glove_gauntlet"},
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
    (RES / "textures/item/worn").mkdir(parents=True, exist_ok=True)
    gauntlet_texture().save(RES / "textures/item/worn/falconers_glove_gauntlet.png")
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
