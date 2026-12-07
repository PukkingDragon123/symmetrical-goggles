#!/usr/bin/env python3
"""Feathers & Flight, the parrots (mods/winterworks/docs/feathers/PARROTS.md): the rare parrot breeds' textures, the
feather icons and the parrot particles. Original pixels throughout (vanilla's parrot textures were studied for style
and UV layout only; no pixel is copied).

    python examples/src/winterworks_parrot_art.py                 # write the textures into the mod
    python examples/src/winterworks_parrot_art.py --preview DIR   # also 3D turnarounds and an 8x icon sheet in DIR

* ``textures/entity/parrot/parrot_<breed>.png`` (32 x 32, vanilla's parrot UV layout, drawn on vanilla's model):
  albino, lutino, hyacinth, scarlet and golden. Every box face is painted from a small tone grid per region (head,
  crown, beak, body, wings, tail, crest, legs) with a per-breed palette of hue-shifted ramps (warm lights, cool
  shadows), light from above, a lighter leading edge on the wings and banded tails.
* ``textures/item/parrot_feather*.png``: the parrot feather, 16 x 16, in five layers so the dyed colour can be shaded
  with a hue-shifted ramp at any colour: ``parrot_feather`` (mid tone), ``_shade``, ``_light`` and ``_rim`` are white
  masks tinted by parrot.ParrotFeatherColors (the same ramp as ``ramp()`` below), ``_quill`` keeps its own ivory.
  ``golden_feather.png`` is drawn in full colour (gold ramp, a sparkle).
* ``textures/particle/parrot_alarm.png`` (the "!" over a screaming parrot) and ``parrot_glint_0..3.png`` (the golden
  parrot's twinkle).
"""
from __future__ import annotations

import argparse
import colorsys
import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"


def rgb(h: str) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255


# ------------------------------------------------------------------------------------------------ parrot textures
# Vanilla's parrot model (client.model.ParrotModel): part -> (u, v, w, h, d). A box's faces unwrap as
#   top (u+d, v, w, d)  bottom (u+d+w, v, w, d)  west (u, v+d, d, h)  north (u+d, v+d, w, h)  east (u+d+w, v+d, d, h)
#   south (u+2d+w, v+d, w, h). The model faces -z (north): the west face's last column and the east face's first one
#   touch the front; the top and bottom faces run from the back (first row) to the front (last row).
BOXES = {
    "head": (2, 2, 2, 3, 2), "crown": (10, 0, 2, 1, 4), "beak_lower": (11, 7, 1, 2, 1), "beak_upper": (16, 7, 1, 2, 1),
    "body": (2, 8, 3, 6, 3), "wing": (19, 8, 1, 5, 3), "tail": (22, 1, 3, 4, 1), "crest": (2, 18, 0, 5, 4),
    "leg": (14, 18, 1, 2, 1),
}


def faces(u, v, w, h, d):
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "west": (u, v + d, d, h),
            "north": (u + d, v + d, w, h), "east": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h)}


def mirror(rows):
    return [r[::-1] for r in rows]


# Tone grids per region and face, written as seen on the texture. Tones (palette keys):
#   H/h/j head light/base/shade  C crown light  F face  K cheek  E eye  e eye ring  B/b upper beak  L/l lower beak
#   T throat  P/p/q breast light/base/shade  D/d/x back light/base/shade  W/w wing coverts  v wing band
#   R/r flight feathers  z wing tips  U/u/y/Y tail base/band/tip/underside  G/g legs  S/s/c crest  * sparkle
SIDE_HEAD = ["hE", "hK", "jT"]                       # west: back column, then the front one with the eye
SIDE_BODY = ["DdP", "ddP", "ddp", "xdp", "xdq", "xqq"]
SIDE_WING = ["wWW", "wwW", "vvv", "rRR", "zzR"]
GRIDS = {
    "head": {"top": ["jh", "hh"], "bottom": ["TT", "TT"], "west": SIDE_HEAD, "east": mirror(SIDE_HEAD),
             "north": ["FF", "FF", "TT"], "south": ["hh", "hj", "jj"]},
    "crown": {"top": ["hj", "Hh", "Hh", "CH"], "bottom": ["jj", "jj", "jj", "jj"], "west": ["jhhH"], "north": ["HH"],
              "east": ["Hhhj"], "south": ["jj"]},
    "beak_lower": {"top": ["L"], "bottom": ["l"], "west": ["L", "l"], "north": ["L", "l"], "east": ["L", "l"],
                   "south": ["L", "l"]},
    "beak_upper": {"top": ["B"], "bottom": ["b"], "west": ["B", "b"], "north": ["B", "b"], "east": ["B", "b"],
                   "south": ["B", "b"]},
    "body": {"top": ["ddd", "dDd", "PPP"], "bottom": ["qqq", "qpq", "qqq"], "west": SIDE_BODY, "east": mirror(SIDE_BODY),
             "north": ["PPP", "PpP", "ppp", "pPp", "ppq", "qqq"], "south": ["DDd", "dDd", "ddd", "xdd", "dxd", "xxx"]},
    "wing": {"top": ["W", "W", "w"], "bottom": ["z", "z", "z"], "west": SIDE_WING, "east": mirror(SIDE_WING),
             "north": ["W", "w", "v", "R", "z"], "south": ["w", "w", "v", "r", "z"]},
    "tail": {"top": ["UUU"], "bottom": ["yyy"], "west": ["U", "u", "u", "y"], "east": ["U", "u", "u", "y"],
             "north": ["YYY", "YuY", "uuu", "yyy"], "south": ["UUU", "uUu", "uuu", "yuy"]},
    "leg": {"top": ["G"], "bottom": ["g"], "west": ["G", "g"], "north": ["G", "g"], "east": ["G", "g"], "south": ["G", "g"]},
}

# The crest is a single plane (its west face, 4 wide x 5 tall: the back column first, the top row first; the
# bottom row sits inside the head). Its east face stays clear, as the plane is drawn from both sides.
CRESTS = {
    "albino": ["....", "..S.", ".Ss.", ".ss.", "cccc"],
    "lutino": ["S...", "sS..", ".sS.", "..sc", "..cc"],
    "hyacinth": ["....", "....", "....", "....", "...."],
    "scarlet": ["....", "....", "..S.", ".ss.", ".cc."],
    "golden": ["S.S.", "sS*.", ".ssS", "..sc", "..cc"],
}

# Per-breed changes to the shared grids: (part, face) -> rows (the scarlet's wine-dark wing band is its palette's v)
OVERRIDES = {
    "hyacinth": {   # a bare yellow ring round the eye and a yellow lappet under the beak
        ("head", "west"): ["eE", "hK", "jj"], ("head", "east"): ["Ee", "Kh", "jj"],
        ("head", "north"): ["hh", "FF", "TT"],
    },
    "lutino": {     # the orange cheek patch fills the side of the face
        ("head", "west"): ["hE", "KK", "jT"], ("head", "east"): ["Eh", "KK", "Tj"],
    },
    "scarlet": {    # violet-blue cheeks under the eye; a dark-scalloped back
        ("head", "west"): ["hE", "KK", "jT"], ("head", "east"): ["Eh", "KK", "Tj"],
        ("body", "south"): ["DDD", "dxd", "ddd", "ddd", "xdx", "xxx"],
    },
    "golden": {     # glints of polished gold
        ("crown", "top"): ["hj", "H*", "Hh", "CH"],
        ("body", "south"): ["D*d", "dDd", "ddd", "xdd", "dxd", "xxx"],
        ("wing", "west"): ["wW*", "wwW", "vvv", "rRR", "zzR"], ("wing", "east"): ["*Ww", "Www", "vvv", "RRr", "Rzz"],
        ("tail", "south"): ["U*U", "uUu", "uuu", "yuy"],
    },
}

PALETTES = {
    "albino": {
        "H": "#ffffff", "h": "#f3f1ea", "j": "#d6d6e2", "C": "#ffffff", "F": "#f8efe4", "K": "#f6e2de", "E": "#d8324e",
        "e": "#f3f1ea", "B": "#f2c4bc", "b": "#d79a94", "L": "#ecb8b0", "l": "#c98680", "T": "#ebe8e0",
        "P": "#fbfaf5", "p": "#efede6", "q": "#d3d3df", "D": "#ffffff", "d": "#f0eee7", "x": "#d8d8e4",
        "W": "#ffffff", "w": "#f1efe8", "v": "#e4e2e9", "R": "#ecebef", "r": "#cfd0dc", "z": "#c3c3d3",
        "U": "#f1efe8", "u": "#e2e1ea", "y": "#cbcbd8", "Y": "#dcdbe3", "G": "#e8b4ae", "g": "#c98c88",
        "S": "#ffffff", "s": "#f1efe8", "c": "#dcdce6"},
    "lutino": {
        "H": "#fff27a", "h": "#f8d93c", "j": "#dca52a", "C": "#fffac0", "F": "#fff0a0", "K": "#f2732a", "E": "#7a1c26",
        "e": "#f8d93c", "B": "#f2dcc0", "b": "#d4b08c", "L": "#e8ceb0", "l": "#c4a07c", "T": "#fbe58a",
        "P": "#fff27a", "p": "#f6d43a", "q": "#d9a02a", "D": "#fbe45a", "d": "#f2c832", "x": "#d49a24",
        "W": "#fff6a8", "w": "#f6da48", "v": "#fffbe0", "R": "#fffbe0", "r": "#e8dcb0", "z": "#efe2b8",
        "U": "#f6d43a", "u": "#fff6c8", "y": "#fffbe8", "Y": "#e8d090", "G": "#e6c2a8", "g": "#c69c84",
        "S": "#fff6a8", "s": "#f8d93c", "c": "#e3b030"},
    "hyacinth": {
        "H": "#4a63d6", "h": "#2f43ad", "j": "#22277e", "C": "#5873e0", "F": "#f5d03a", "K": "#f5d03a", "E": "#22202e",
        "e": "#f5d03a", "B": "#44465a", "b": "#2c2d3a", "L": "#3a3c4a", "l": "#2a2b36", "T": "#2b3ea4",
        "P": "#3f57c8", "p": "#2e40a8", "q": "#232a82", "D": "#4560cf", "d": "#2f43ad", "x": "#232d86",
        "W": "#5470dc", "w": "#3349b4", "v": "#2a3c9e", "R": "#23338c", "r": "#1f2874", "z": "#1e2466",
        "U": "#3349b4", "u": "#283a98", "y": "#1f2874", "Y": "#26307e", "G": "#4a4b58", "g": "#34353f",
        "S": "#4a63d6", "s": "#2f43ad", "c": "#22277e"},
    "scarlet": {
        "H": "#f0483a", "h": "#d8202c", "j": "#a8122e", "C": "#ff6a4a", "F": "#d8202c", "K": "#6a6ae0", "E": "#2a1418",
        "e": "#d8202c", "B": "#f0e4d0", "b": "#c8b496", "L": "#e0d0b8", "l": "#b09c80", "T": "#c81a2c",
        "P": "#f0483a", "p": "#d01c2a", "q": "#a0122c", "D": "#e0303a", "d": "#b8142a", "x": "#7c1430",
        "W": "#7a9af6", "w": "#4a68e0", "v": "#5e1228", "R": "#3450c8", "r": "#24389a", "z": "#1e2c7a",
        "U": "#4a68e0", "u": "#3450c8", "y": "#2a3ea8", "Y": "#5a74d8", "G": "#8c7a80", "g": "#6a5a62",
        "S": "#ff6a4a", "s": "#d8202c", "c": "#a8122e"},
    "golden": {
        "H": "#fff3a6", "h": "#f5c835", "j": "#c9861c", "C": "#fffbe0", "F": "#ffe27a", "K": "#ffd24a", "E": "#5a2a0e",
        "e": "#f5c835", "B": "#fff0c0", "b": "#d8a850", "L": "#f2d690", "l": "#c08a3c", "T": "#f2c030",
        "P": "#ffe680", "p": "#f0b82c", "q": "#c07a18", "D": "#fff0a0", "d": "#eab52a", "x": "#b87418",
        "W": "#fff6c0", "w": "#f2c232", "v": "#ffe680", "R": "#e8a826", "r": "#b8761a", "z": "#9a5c16",
        "U": "#f2c232", "u": "#ffe680", "y": "#b8761a", "Y": "#d8962a", "G": "#d8a850", "g": "#a87430",
        "S": "#fffbe0", "s": "#ffe680", "c": "#e8a826", "*": "#fffef4"},
}
BREEDS = list(PALETTES)


def parrot_texture(breed: str) -> Image.Image:
    pal = PALETTES[breed]
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    over = OVERRIDES.get(breed, {})
    for part, box in BOXES.items():
        if part == "crest":
            u, v, w, h, d = box
            rows = CRESTS[breed]
            for r, row in enumerate(rows):
                for c, t in enumerate(row):
                    if t != ".":
                        im.putpixel((u + c, v + d + r), rgb(pal.get(t, pal["S"])))
            continue
        for face, (x0, y0, fw, fh) in faces(*box).items():
            rows = over.get((part, face), GRIDS[part][face])
            assert len(rows) == fh and all(len(r) == fw for r in rows), (breed, part, face, rows)
            for r, row in enumerate(rows):
                for c, t in enumerate(row):
                    key = t if t in pal else ("H" if t == "*" else t)
                    im.putpixel((x0 + c, y0 + r), rgb(pal[key]))
    return im


# ------------------------------------------------------------------------------------------------ feathers
# The parrot feather: a straight flight feather from the quill (bottom left) to a pointed tip (top right), a narrow
# lit leading vane above the shaft and a broad trailing vane below it that darkens to its edge, with a barb cluster
# and a small split near its middle. The outline is selective: s (shade) on the lit top-left edge, o (rim, a dark
# shade of the feather's own colour) on the bottom-right. m mid, h light, q quill (ivory), Q quill shade.
FEATHER = [
    "................",
    "..............s.",
    "............sho.",
    "...........shqmo",
    "..........shqmso",
    ".........shqmmso",
    "........shqmmsso",
    ".......shqmsmso.",
    "......shqmmsso..",
    ".....shqmmso....",
    "....shqmsso.....",
    "....sqmsso......",
    "...sqsoo........",
    "..sqo...........",
    ".Qq.............",
    "Q...............",
]
FEATHER_LAYERS = {"": "m", "_shade": "s", "_light": "h", "_rim": "o"}   # texture suffix -> tone (tint indexes 0..3)
QUILL = {"q": "#f4e6c8", "Q": "#c9b08a"}
# the golden feather: the same feather in polished gold, its shaft gilded, and a twinkle beside it
GOLDEN_FEATHER_PAL = {"o": "#7a4310", "s": "#c27a16", "m": "#f0b428", "h": "#ffe680", "q": "#fff4c4", "Q": "#d4a048",
                      "w": "#fffdf0"}
GOLDEN_SPARKLE = {(5, 3): "h", (4, 4): "h", (5, 4): "w", (6, 4): "h", (5, 5): "h", (10, 5): "w", (7, 8): "w"}

# The feathers' colours per breed (parrot.ParrotBreed keeps the same numbers for the dyed_color component)
FEATHER_COLORS = {"red_blue": 0xE8221C, "blue": 0x1F3FD6, "green": 0x86C514, "yellow_blue": 0x1FB8F2, "gray": 0xA3A3A3,
                  "albino": 0xF2F0EA, "lutino": 0xF7D93A, "hyacinth": 0x2E3BA6, "scarlet": 0xC8142E}


def _shift_hue(h, target, amount):
    d = (target - h + 0.5) % 1.0 - 0.5
    return (h + max(-amount, min(amount, d))) % 1.0


RIM_LUMA = 50   # the darkest a feather's edge may be (docs/ICON_STYLE.md: no near-black outline, luma >= 44)


def ramp(color: int) -> dict[str, tuple[int, int, int, int]]:
    """The tinted feather's tones from its dyed colour: warm lights, cool shadows, a rim that never goes black.
    parrot.ParrotFeatherColors does exactly this in game."""
    r, g, b = ((color >> 16) & 255) / 255, ((color >> 8) & 255) / 255, (color & 255) / 255
    h, s, v = colorsys.rgb_to_hsv(r, g, b)

    def mk(hh, ss, vv, floor=0.0):
        ss, vv = max(0.0, min(1.0, ss)), max(0.0, min(1.0, vv))
        while True:   # never a near-black edge: lift the value until the tone's luma reaches the floor
            rr, gg, bb = colorsys.hsv_to_rgb(hh % 1.0, ss, vv)
            c = int(rr * 255 + 0.5), int(gg * 255 + 0.5), int(bb * 255 + 0.5), 255
            if 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2] >= floor or (vv >= 1.0 and ss <= 0.0):
                return c
            if vv < 1.0:
                vv = min(1.0, vv + 0.02)
            else:   # pure blues are dark even at full value: wash them out a little instead
                ss = max(0.0, ss - 0.04)
    warm, cool = 1 / 6, 0.70
    if s < 0.15:   # white and grey feathers: lavender shadows
        light = mk(warm, s * 0.6 + 0.04, v + (1 - v) * 0.7 + 0.04)
        shade = mk(cool, 0.10, v * 0.80)
        rim = mk(cool, 0.20, max(0.30, v * 0.52), RIM_LUMA)
    else:
        light = mk(_shift_hue(h, warm, 0.045), s * 0.72, v + (1 - v) * 0.55 + 0.06)
        shade = mk(_shift_hue(h, cool, 0.035), s * 1.08 + 0.05, v * 0.76, RIM_LUMA + 22)
        rim = mk(_shift_hue(h, cool, 0.07), s * 1.1 + 0.08, max(0.28, v * 0.50), RIM_LUMA)
    return {"h": light, "m": mk(h, s, v), "s": shade, "o": rim, "q": rgb(QUILL["q"]), "Q": rgb(QUILL["Q"])}


def feather_layer(tone: str | None) -> Image.Image:
    """A white mask of one tone (tinted in game), or (None) the quill in its own colours."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(FEATHER):
        for x, t in enumerate(row):
            if tone is None and t in QUILL:
                im.putpixel((x, y), rgb(QUILL[t]))
            elif t == tone:
                im.putpixel((x, y), (255, 255, 255, 255))
    return im


def feather_icon(color: int) -> Image.Image:
    """What the game shows for a feather of this colour (the layers tinted and stacked): previews and tests."""
    pal = ramp(color)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(FEATHER):
        for x, t in enumerate(row):
            if t != ".":
                im.putpixel((x, y), pal[t])
    return im


def golden_feather() -> Image.Image:
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(FEATHER):
        for x, t in enumerate(row):
            if t != ".":
                im.putpixel((x, y), rgb(GOLDEN_FEATHER_PAL[t]))
    for (x, y), t in GOLDEN_SPARKLE.items():
        im.putpixel((x, y), rgb(GOLDEN_FEATHER_PAL[t]))
    return im


# ------------------------------------------------------------------------------------------------ particles
# The alarm "!": warm orange, lit from the top left, its shaded side a deep red (no black rim). 8 x 8 like vanilla's.
ALARM = [   # an upright wedge, centred, and its dot: reads as "!" even when tiny
    "..hHHm..",
    "..hHms..",
    "...Hm...",
    "...hm...",
    "...ms...",
    "........",
    "...hm...",
    "...ms...",
]
ALARM_PAL = {"H": "#fff0a0", "h": "#ffb040", "m": "#f06424", "s": "#b42a1c"}
# The golden glint: a twinkle that opens and closes (frames 0..3)
GLINTS = [
    ["........", "........", "........", "...w....", "........", "........", "........", "........"],
    ["........", "........", "...a....", "..awa...", "...a....", "........", "........", "........"],
    ["...t....", "...a....", "..aaa...", "taawaat.", "..aaa...", "...a....", "...t....", "........"],
    ["........", "...t....", "...a....", ".tawat..", "...a....", "...t....", "........", "........"],
]
GLINT_PAL = {"w": "#fffdf0", "a": "#ffd84a", "t": "#e8a020"}


def sprite(rows, pal):
    im = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, t in enumerate(row):
            if t != ".":
                im.putpixel((x, y), rgb(pal[t]))
    return im


# ------------------------------------------------------------------------------------------------ outputs
def outputs() -> dict[str, Image.Image]:
    out = {f"textures/entity/parrot/parrot_{b}.png": parrot_texture(b) for b in BREEDS}
    for suffix, tone in FEATHER_LAYERS.items():
        out[f"textures/item/parrot_feather{suffix}.png"] = feather_layer(tone)
    out["textures/item/parrot_feather_quill.png"] = feather_layer(None)
    out["textures/item/golden_feather.png"] = golden_feather()
    out["textures/particle/parrot_alarm.png"] = sprite(ALARM, ALARM_PAL)
    for i, g in enumerate(GLINTS):
        out[f"textures/particle/parrot_glint_{i}.png"] = sprite(g, GLINT_PAL)
    return out


# ------------------------------------------------------------------------------------------------ preview
# A small software render of vanilla's parrot model (standing pose) to check a texture without starting the game.
PARTS = [   # name, parent, pivot, rotation (x, y, z), box origin, size, uv
    ("body", None, (0, 16.5, -3), (0.4937, 0, 0), (-1.5, 0, -1.5), (3, 6, 3), (2, 8)),
    ("tail", None, (0, 21.07, 1.16), (1.015, 0, 0), (-1.5, -1, -1), (3, 4, 1), (22, 1)),
    ("left_wing", None, (1.5, 16.94, -2.76), (-0.6981, -math.pi, -0.0873), (-0.5, 0, -1.5), (1, 5, 3), (19, 8)),
    ("right_wing", None, (-1.5, 16.94, -2.76), (-0.6981, -math.pi, 0.0873), (-0.5, 0, -1.5), (1, 5, 3), (19, 8)),
    ("head", None, (0, 15.69, -2.76), (0, 0, 0), (-1, -1.5, -1), (2, 3, 2), (2, 2)),
    ("head2", "head", (0, -2, -1), (0, 0, 0), (-1, -0.5, -2), (2, 1, 4), (10, 0)),
    ("beak1", "head", (0, -0.5, -1.5), (0, 0, 0), (-0.5, -1, -0.5), (1, 2, 1), (11, 7)),
    ("beak2", "head", (0, -1.75, -2.45), (0, 0, 0), (-0.5, 0, -0.5), (1, 2, 1), (16, 7)),
    ("feather", "head", (0, -2.15, 0.15), (-0.2214, 0, 0), (0, -4, -2), (0, 5, 4), (2, 18)),
    ("left_leg", None, (1, 22, -1.05), (-0.0299, 0, 0), (-0.5, 0, -0.5), (1, 2, 1), (14, 18)),
    ("right_leg", None, (-1, 22, -1.05), (-0.0299, 0, 0), (-0.5, 0, -0.5), (1, 2, 1), (14, 18)),
]


def _rot(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    mx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    my = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    mz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    mul = lambda a, b: [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]  # noqa: E731
    return mul(mz, mul(my, mx))


def _apply(m, t, p):
    return tuple(sum(m[i][k] * p[k] for k in range(3)) + t[i] for i in range(3))


def _quads():
    """(corners in model pixels, uv corners) for every face of every box, as ModelPart.Cube lays them out."""
    xf = {}
    for name, parent, piv, rot, *_ in PARTS:
        m, t = _rot(*rot), piv
        if parent:
            pm, pt = xf[parent]
            t = _apply(pm, pt, piv)
            m = [[sum(pm[i][k] * m[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        xf[name] = (m, t)
    quads = []
    for name, parent, piv, rot, o, s, (u, v) in PARTS:
        m, t = xf[name]
        f, g, h = o
        sx, ty, uz = f + s[0], g + s[1], h + s[2]
        V = [(f, g, h), (sx, g, h), (sx, ty, h), (f, ty, h), (f, g, uz), (sx, g, uz), (sx, ty, uz), (f, ty, uz)]
        w, hh, d = s
        x, y, z, aa, ab = u + d, u + d + w, u + d + 2 * w, u + 2 * d + w, u + 2 * d + 2 * w
        ac, ad, ae = v, v + d, v + d + hh
        for vs, (u1, v1, u2, v2) in (
                ((5, 4, 0, 1), (x, ac, y, ad)), ((2, 3, 7, 6), (y, ad, z, ac)), ((0, 4, 7, 3), (u, ad, x, ae)),
                ((1, 0, 3, 2), (x, ad, y, ae)), ((5, 1, 2, 6), (y, ad, aa, ae)), ((4, 5, 6, 7), (aa, ad, ab, ae))):
            pts = [_apply(m, t, V[i]) for i in vs]
            uvs = [(u2, v1), (u1, v1), (u1, v2), (u2, v2)]
            quads.append((pts, uvs))
    return quads


def render_parrot(tex: Image.Image, yaw=35.0, pitch=18.0, scale=15) -> Image.Image:
    tex = tex.convert("RGBA")
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    lights = [(0.2, 1.0, -0.7), (-0.2, 1.0, 0.7)]
    lights = [tuple(c / math.sqrt(sum(k * k for k in l)) for c in l) for l in lights]

    def world(p):   # model pixels (y down, beak towards -z) -> view space (x right, y up, z towards the viewer)
        x, y, z = -p[0], -p[1] + 24, -p[2]
        x, z = x * cy + z * sy, -x * sy + z * cy
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z
    texels = []
    for pts, uvs in _quads():
        (u0, v0), (u2, v2) = uvs[1], uvs[3]
        nu, nv = int(round(abs(u2 - u0))), int(round(abs(v2 - v0)))
        if nu == 0 or nv == 0:
            continue
        W = [world(p) for p in pts]
        e1 = [W[1][i] - W[0][i] for i in range(3)]
        e2 = [W[2][i] - W[1][i] for i in range(3)]
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        ln = math.sqrt(sum(c * c for c in n)) or 1
        n = tuple(c / ln for c in n)
        lit = min(1.0, 0.4 + sum(0.6 * max(0.0, abs(sum(n[i] * l[i] for i in range(3)))) for l in lights) * 0.75)

        def at(a, b):   # bilinear point on the face; a along u (from vertex 1 to 0), b along v (from vertex 1 to 2)
            p1, p0, p2, p3 = W[1], W[0], W[2], W[3]
            top = [p1[i] + (p0[i] - p1[i]) * a for i in range(3)]
            bot = [p2[i] + (p3[i] - p2[i]) * a for i in range(3)]
            return [top[i] + (bot[i] - top[i]) * b for i in range(3)]
        for iu in range(nu):
            for iv in range(nv):
                tu = int(min(u0, u2)) + iu if u2 > u0 else int(min(u0, u2)) + (nu - 1 - iu)
                tv = int(min(v0, v2)) + iv if v2 > v0 else int(min(v0, v2)) + (nv - 1 - iv)
                c = tex.getpixel((tu, tv))
                if c[3] < 128:
                    continue
                corners = [at(iu / nu, iv / nv), at((iu + 1) / nu, iv / nv), at((iu + 1) / nu, (iv + 1) / nv), at(iu / nu, (iv + 1) / nv)]
                depth = sum(p[2] for p in corners) / 4
                texels.append((depth, corners, tuple(int(c[i] * lit) for i in range(3)) + (255,)))
    texels.sort(key=lambda t: t[0])
    size = 17 * scale
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for _, corners, col in texels:
        dr.polygon([(size / 2 + p[0] * scale, size * 0.9 - p[1] * scale) for p in corners], fill=col)
    return im


def preview(out_dir: Path, textures: dict[str, Image.Image]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for b in BREEDS:
        tex = textures[f"textures/entity/parrot/parrot_{b}.png"]
        rows.append([render_parrot(tex, yaw) for yaw in (35, 90, 200, -60)] + [tex.resize((256, 256), Image.NEAREST)])
    cell = 264
    sheet = Image.new("RGBA", (cell * 5, cell * len(rows)), (120, 150, 120, 255))
    for r, imgs in enumerate(rows):
        for c, im in enumerate(imgs):
            sheet.paste(im, (c * cell + (cell - im.width) // 2, r * cell + (cell - im.height) // 2), im)
    sheet.save(out_dir / "parrots_turnaround.png")
    icons = [feather_icon(c) for c in FEATHER_COLORS.values()] + [textures["textures/item/golden_feather.png"],
                                                                 textures["textures/particle/parrot_alarm.png"]]
    icons += [textures[f"textures/particle/parrot_glint_{i}.png"] for i in range(4)]
    sheet = Image.new("RGBA", (len(icons) * 136, 136), (139, 139, 139, 255))
    for i, im in enumerate(icons):
        big = im.resize((im.width * 8, im.height * 8), Image.NEAREST)
        sheet.paste(big, (i * 136 + (136 - big.width) // 2, (136 - big.height) // 2), big)
    sheet.save(out_dir / "parrot_icons_8x.png")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preview", type=Path, help="also write 3D turnarounds and an 8x icon sheet here")
    args = ap.parse_args()
    out = outputs()
    for rel, im in out.items():
        path = ASSETS / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        im.save(path)
    print(f"wrote {len(out)} textures")
    if args.preview:
        preview(args.preview, out)


if __name__ == "__main__":
    main()
