#!/usr/bin/env python3
"""Winterworks' 32 x 32 item icons (mods/winterworks/docs/ROUND_2.md section 1.4).

    python examples/src/winterworks_icons32.py                   # write the icons into the mod
    python examples/src/winterworks_icons32.py --preview DIR     # also 1x / 4x sheets and a slot mock-up
    python examples/src/winterworks_icons32.py --only a,b ...    # just these

The user's standard: every Winterworks item icon is an original design at 32 x 32, detailed and richly shaded, with a
Minecraft pixel-art feel (crisp pixels, light from the top left, an outline in a darker shade of the local colour and
never black, no blur, no noise soup, no sawtooth). Only the Amberwood wood set stays vanilla's icons recoloured
(winterworks_vanilla_icons.py), and blocks and cores show their 3D models. The game draws a 32 px item texture in the
same slot as a 16 px one, at twice the pixel density.

Each icon is a lowpix sprite spec (docs/SPRITES.md): shapes with forms and materials (hue-shifted ramps, form-following
brush strokes, `selout` outline: the lit side's rim lighter, the shaded side's darker, both in the local colour), plus
hand-placed `pixels` for the details a brush shouldn't decide (eyes, toggles, glints).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lowpix.sprite import render_sprite  # noqa: E402

ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"


def spec(shapes, materials, **kw):
    s = {"size": [32, 32], "paint": "strokes", "outline": "selout", "materials": materials, "shapes": shapes}
    s.update(kw)
    return s


ICONS: dict[str, dict] = {}

# ---------------------------------------------------------------- fur coat: thick white polar fur, a hood collar,
# leather straps, bone toggles down the front
ICONS["fur_coat"] = spec([
    {"type": "polygon", "points": [[9, 6], [13, 5], [19, 5], [23, 6], [27, 10], [29, 17], [25, 18], [24, 15], [24, 26],
                                   [8, 26], [8, 15], [7, 18], [3, 17], [5, 10]],
     "material": "fur", "form": "pillow", "bevel": 3, "part": "coat"},
    {"type": "ellipse", "center": [4.5, 18.5], "radii": [3, 2.2], "material": "fur", "form": "dome", "part": "cuff1",
     "z": 2, "bias": 0.1},
    {"type": "ellipse", "center": [27.5, 18.5], "radii": [3, 2.2], "material": "fur", "form": "dome", "part": "cuff2",
     "z": 2, "bias": 0.02},
    {"type": "ellipse", "center": [11, 26.5], "radii": [4.2, 2.4], "material": "fur", "form": "dome", "part": "hem1",
     "z": 2, "bias": 0.08},
    {"type": "ellipse", "center": [16.5, 27], "radii": [3.4, 2.2], "material": "fur", "form": "dome", "part": "hem2",
     "z": 2.1, "bias": 0.0},
    {"type": "ellipse", "center": [21.5, 26.5], "radii": [3.6, 2.3], "material": "fur", "form": "dome", "part": "hem3",
     "z": 2, "bias": -0.06},
    {"type": "polygon", "points": [[8, 6], [12, 3], [16, 6], [20, 3], [24, 6], [22, 10], [16, 12], [10, 10]],
     "material": "fur", "form": "dome", "part": "collar", "z": 3, "bias": 0.16},
    {"type": "polygon", "points": [[15, 12], [17, 12], [17, 25], [15, 25]], "material": "furshade", "form": "flat",
     "part": "seam", "z": 3},
    {"type": "stroke", "points": [[9, 9], [12, 15], [14, 21]], "width": 1.8, "material": "leather", "form": "cylinder",
     "part": "strap", "z": 4},
    {"type": "polygon", "points": [[8, 20], [24, 20], [24, 22.5], [8, 22.5]], "material": "leather", "form": "pillow",
     "bevel": 1, "part": "belt", "z": 4},
    {"type": "pixels", "at": [14, 13], "art": ["lbbBl", ".....", "lbbBl", ".....", "lbbBl"],
     "key": {"b": "#f4ecd8", "B": "#bfae8c", "l": "#6a4428"}},
    {"type": "pixels", "at": [14, 20], "art": ["yYYy", "yyyy"], "key": {"Y": "#e6c46a", "y": "#a07a30"}},
], {
    "fur": {"base": "#eeebe6", "steps": 7, "hue_shift": 24, "contrast": 1.3, "texture": "fur"},
    "furshade": {"base": "#b8b4bc", "steps": 4, "hue_shift": 24},
    "leather": {"base": "#7a4c2c", "steps": 6, "hue_shift": 14, "texture": "leather"},
}, seed=3)

# ---------------------------------------------------------------- amber shard: a pear of honey amber, a mosquito
# caught inside, a glint on its facets
ICONS["amber_shard"] = spec([
    {"type": "gem", "outer": [[16, 3], [20, 8], [24, 14], [26, 20], [24, 26], [18, 29], [13, 29], [8, 26], [6, 20],
                              [8, 14], [12, 8]],
     "material": "amber", "table_scale": 0.5, "table_offset": [-1, 1], "tilt": 0.6, "part": "amber",
     "edge": {"light": 1.0, "width": 0.9}},
    {"type": "pixels", "at": [14, 18], "art": ["k.k.", ".kk.", "kkkk", ".kk.", "k..k"], "key": {"k": "#6e3008"}},
], {"amber": {"base": "#e2861e", "steps": 8, "hue_shift": 26, "spec": 1.0, "spec_threshold": 0.93, "contrast": 1.5,
              "rim": 1.0, "texture": "crystal"}},
    effects={"sparkle": "auto"}, seed=5)

# ---------------------------------------------------------------- frost crystal: a cluster of ice prisms from a frozen
# stone, cold light inside
ICONS["frost_crystal"] = spec([
    {"type": "ellipse", "center": [16, 26], "radii": [12, 3.5], "material": "rime", "form": "dome", "part": "base"},
    {"type": "polygon", "points": [[13, 26], [13, 8], [16, 3], [19, 8], [19, 26]], "material": "ice", "form": "ridge",
     "part": "c1", "z": 2},
    {"type": "polygon", "points": [[6, 26], [5, 15], [7, 11], [10, 14], [11, 26]], "material": "ice", "form": "ridge",
     "part": "c2", "z": 1, "bias": -0.08},
    {"type": "polygon", "points": [[20, 26], [22, 13], [25, 10], [27, 13], [26, 26]], "material": "ice", "form": "ridge",
     "part": "c3", "z": 1, "bias": -0.12},
    {"type": "polygon", "points": [[10, 27], [9, 19], [11, 17], [13, 20], [13, 27]], "material": "ice", "form": "ridge",
     "part": "c4", "z": 3, "bias": 0.05},
], {"ice": {"base": "#7cc4f0", "steps": 8, "hue_shift": 28, "spec": 1.0, "spec_threshold": 0.92, "contrast": 1.6,
            "rim": 1.2, "texture": "crystal"},
    "rime": {"base": "#c8dcea", "steps": 5, "hue_shift": 20, "texture": "stone"}},
    effects={"sparkle": "auto"}, seed=7)



# ---------------------------------------------------------------- Monolith Eye: a chip of the Monolith's obsidian with one
# of its gem-like violet eyes still glowing in it
ICONS["monolith_eye"] = spec([
    {"type": "polygon", "points": [[6, 6], [24, 4], [29, 12], [27, 26], [12, 29], [4, 22], [3, 12]],
     "material": "obsidian", "form": "bevel", "bevel": 3, "part": "stone"},
    {"type": "ellipse", "center": [16, 16], "radii": [8.5, 6], "material": "rim", "form": "dome", "part": "socket", "z": 2},
    {"type": "ellipse", "center": [16, 16], "radii": [6.5, 4.5], "material": "iris", "form": "dome", "part": "iris", "z": 3},
    {"type": "ellipse", "center": [16, 16], "radii": [1.2, 4.0], "material": "pupil", "form": "flat", "part": "pupil",
     "z": 4},
    {"type": "pixels", "at": [12, 13], "art": ["WW", "W."], "key": {"W": "#f6eaff"}},
], {"obsidian": {"base": "#3e3052", "steps": 7, "hue_shift": 20, "contrast": 1.3, "texture": "stone", "spec": 0.6},
    "rim": {"base": "#2e2440", "steps": 4},
    "iris": {"base": "#9a4ae8", "steps": 6, "emissive": 1.0, "hue_shift": 18, "spec": 1.0},
    "pupil": {"base": "#24103a", "steps": 2}},
    effects={"glow": {"color": "#b070ff", "radius": 2.0, "alpha": 0.35}}, seed=17)

# ---------------------------------------------------------------- Heavy Shears: broad steel blades closed on a brass
# pivot, the grips bound in leather
ICONS["heavy_shears"] = spec([
    {"type": "polygon", "points": [[13, 15], [23, 5], [27, 2], [29, 2], [28, 5], [17, 17]],
     "material": "steel", "form": "ridge", "part": "blade1", "z": 2},
    {"type": "polygon", "points": [[16, 17], [26, 10], [30, 9], [30, 11], [27, 14], [18, 20]],
     "material": "steel", "form": "ridge", "part": "blade2", "z": 1, "bias": -0.2},
    {"type": "stroke", "points": [[13, 18], [9, 22], [5, 27]], "width": 3.4, "material": "leather", "form": "cylinder",
     "part": "grip1", "z": 3},
    {"type": "stroke", "points": [[16, 20], [14, 25], [12, 30]], "width": 3.4, "material": "leather", "form": "cylinder",
     "part": "grip2", "z": 2, "bias": -0.12},
    {"type": "ellipse", "center": [15, 17.5], "radii": [2.8, 2.8], "material": "brass", "form": "dome", "part": "pivot",
     "z": 4},
], {"steel": {"base": "#9aa4b2", "steps": 8, "hue_shift": 16, "spec": 1.0, "contrast": 1.6, "texture": "metal"},
    "leather": {"base": "#7a4c2c", "steps": 6, "hue_shift": 14, "texture": "leather"},
    "brass": {"base": "#d8aa48", "steps": 6, "hue_shift": 20, "spec": 1.0}}, seed=19)

# ---------------------------------------------------------------- Icebreaker horn: the Icebreaker's great curved horn,
# icy blue-white with growth rings, sheared flat at the base
ICONS["icebreaker_horn"] = spec([
    {"type": "stroke", "points": [[6, 26], [10, 20], [15, 15], [21, 10], [26, 7], [29, 4]],
     "width": [6.0, 5.4, 4.6, 3.4, 2.2, 0.8], "material": "horn", "form": "cylinder", "part": "horn"},
    {"type": "stroke", "points": [[7.5, 18.5], [12, 22]], "width": 0.9, "material": "ring", "form": "flat",
     "part": "ring1", "z": 2, "clip": ["horn"]},
    {"type": "stroke", "points": [[12.5, 13], [17, 17]], "width": 0.9, "material": "ring", "form": "flat",
     "part": "ring2", "z": 2, "clip": ["horn"]},
    {"type": "stroke", "points": [[18.5, 8.5], [22, 12]], "width": 0.8, "material": "ring", "form": "flat",
     "part": "ring3", "z": 2, "clip": ["horn"]},
    {"type": "ellipse", "center": [6, 26], "radii": [3.2, 2.4], "angle": -35, "material": "cut", "form": "flat",
     "part": "cut", "z": 3},
], {"horn": {"base": "#d4d8e2", "steps": 8, "hue_shift": 22, "contrast": 1.4, "spec": 0.7, "texture": "stone"},
    "ring": {"base": "#8a98b0", "steps": 3},
    "cut": {"base": "#cfe2ee", "steps": 4}}, seed=23)

# ---------------------------------------------------------------- shared materials of the cold set
FUR = {"base": "#eeebe6", "steps": 7, "hue_shift": 24, "contrast": 1.3, "texture": "fur"}
FURSHADE = {"base": "#b8b4bc", "steps": 4, "hue_shift": 24}
LEATHER = {"base": "#7a4c2c", "steps": 6, "hue_shift": 14, "texture": "leather"}
BONE = {"base": "#e8e0cc", "steps": 6, "hue_shift": 10}
TOGGLE = {"b": "#f4ecd8", "B": "#bfae8c", "l": "#6a4428"}

# ---------------------------------------------------------------- icicle: a long spike of clear ice hanging from a
# frosted lump, a white glint down its lit edge
ICONS["icicle"] = spec([
    {"type": "polygon", "points": [[9, 5], [21, 4], [19, 12], [17, 20], [15, 30], [13, 21], [11, 12]],
     "material": "ice", "form": "ridge", "part": "spike"},
    {"type": "polygon", "points": [[20, 6], [24, 8], [22, 13], [21, 17], [19, 11]], "material": "ice", "form": "ridge",
     "part": "spike2", "z": 0.5, "bias": -0.15},
    {"type": "ellipse", "center": [15.5, 4.5], "radii": [8, 3], "material": "rime", "form": "dome", "part": "cap", "z": 2},
    {"type": "stroke", "points": [[12, 7], [13, 15], [14.5, 25]], "width": 0.8, "material": "glint", "form": "flat",
     "part": "glint", "z": 3},
], {"ice": {"base": "#86c6ee", "steps": 8, "hue_shift": 28, "spec": 1.0, "spec_threshold": 0.9, "contrast": 1.5,
            "rim": 1.2, "texture": "crystal"},
    "rime": {"base": "#e2eef6", "steps": 5, "hue_shift": 20, "texture": "stone"},
    "glint": {"base": "#f4fcff", "steps": 2}}, seed=29)

# ---------------------------------------------------------------- Cobblestone Ball: cobbles packed hard into a ball,
# grey stones bedded in darker mortar, lit from the top left
COBBLES = [([11, 9], [4.2, 3.4], 0.12), ([20, 8], [4, 3.2], 0.05), ([7, 16], [3.4, 4], 0.08), ([15, 16], [4.4, 3.8], 0.0),
           ([24, 15], [3.6, 4.2], -0.12), ([10, 23], [4.2, 3.4], -0.06), ([19, 23], [4.4, 3.6], -0.16), ([26, 22], [2.6, 3], -0.2)]
ICONS["cobble_ball"] = spec([
    {"type": "ellipse", "center": [16, 16], "radii": [13, 13], "material": "mortar", "form": "dome", "part": "ball"}] + [
    {"type": "ellipse", "center": c, "radii": r, "material": "stone", "form": "bevel", "bevel": 1.2, "part": f"cob{i}",
     "z": 2, "bias": b, "clip": ["ball"]} for i, (c, r, b) in enumerate(COBBLES)], {
    "mortar": {"base": "#5a5960", "steps": 5, "hue_shift": 20, "texture": "stone"},
    "stone": {"base": "#9a979a", "steps": 7, "hue_shift": 18, "contrast": 1.3, "texture": "stone"}}, seed=31)

# ---------------------------------------------------------------- polar bear fur: a polar bear's pelt laid flat: head and
# round ears at the top, four paws spread with dark claws, thick white fur
ICONS["polar_bear_fur"] = spec([
    {"type": "ellipse", "center": [16, 18], "radii": [8, 10.5], "material": "fur", "form": "bevel", "bevel": 1.5,
     "part": "body"},
    {"type": "polygon", "points": [[10, 11], [3, 7], [1, 10], [7, 15]], "material": "fur", "form": "bevel", "bevel": 1,
     "part": "leg1", "z": 0.5, "bias": 0.06},
    {"type": "polygon", "points": [[22, 11], [29, 7], [31, 10], [25, 15]], "material": "fur", "form": "bevel",
     "bevel": 1, "part": "leg2", "z": 0.5},
    {"type": "polygon", "points": [[10, 24], [3, 29], [1, 26], [7, 21]], "material": "fur", "form": "bevel", "bevel": 1,
     "part": "leg3", "z": 0.5, "bias": -0.04},
    {"type": "polygon", "points": [[22, 24], [29, 29], [31, 26], [25, 21]], "material": "fur", "form": "bevel",
     "bevel": 1, "part": "leg4", "z": 0.5, "bias": -0.1},
    {"type": "ellipse", "center": [16, 6.5], "radii": [3.8, 3.4], "material": "fur", "form": "bevel", "bevel": 1,
     "part": "head", "z": 2, "bias": 0.06},
    {"type": "ellipse", "center": [12.6, 3.8], "radii": [1.4, 1.3], "material": "fur", "form": "flat", "part": "ear1",
     "z": 1.5},
    {"type": "ellipse", "center": [19.4, 3.8], "radii": [1.4, 1.3], "material": "fur", "form": "flat", "part": "ear2",
     "z": 1.5},
    {"type": "pixels", "at": [14, 6], "art": ["k..k", ".nn."], "key": {"k": "#3e3846", "n": "#4a4452"}},
    {"type": "pixels", "at": [1, 9], "art": ["c.", ".c"], "key": {"c": "#5a5262"}},
    {"type": "pixels", "at": [29, 9], "art": [".c", "c."], "key": {"c": "#5a5262"}},
    {"type": "pixels", "at": [1, 26], "art": [".c", "c."], "key": {"c": "#5a5262"}},
    {"type": "pixels", "at": [29, 26], "art": ["c.", ".c"], "key": {"c": "#5a5262"}},
], {"fur": FUR}, seed=37)

# ---------------------------------------------------------------- Frost Mauler fang: a great curved ivory fang, its root
# rimed with blue frost, a glint along its lit side
ICONS["mauler_fang"] = spec([
    {"type": "stroke", "points": [[7, 27], [10, 21], [15, 15], [20, 10], [24, 6], [26, 3]],
     "width": [6.2, 5.6, 4.6, 3.4, 2.0, 0.7], "material": "ivory", "form": "cylinder", "part": "fang"},
    {"type": "stroke", "points": [[4.5, 25], [9.5, 29]], "width": 2.4, "material": "frost", "form": "cylinder",
     "part": "root", "z": 2, "clip": ["fang"]},
    {"type": "stroke", "points": [[9, 21], [14, 15], [19, 10]], "width": 0.7, "material": "glint", "form": "flat",
     "part": "glint", "z": 3},
], {"ivory": {"ramp": ["#8a8274", "#aca492", "#cac4b2", "#e2dccc", "#f2eee4", "#fdfbf6"], "spec": 0.6},
    "frost": {"base": "#8fb0c8", "steps": 5, "hue_shift": 20, "texture": "crystal"},
    "glint": {"base": "#fbf8ec", "steps": 2}}, seed=41)

# ---------------------------------------------------------------- Wither bone: a charred thigh bone, coal-black and ash
# grey, embers still glowing in its cracks
ICONS["wither_bone"] = spec([
    {"type": "stroke", "points": [[8, 24], [16, 16], [24, 8]], "width": 3.4, "material": "char", "form": "cylinder",
     "part": "shaft"},
    {"type": "ellipse", "center": [5.5, 24.5], "radii": [2.6, 2.6], "material": "char", "form": "dome", "part": "k1", "z": 1},
    {"type": "ellipse", "center": [7.5, 27], "radii": [2.6, 2.6], "material": "char", "form": "dome", "part": "k2", "z": 0.9,
     "bias": -0.1},
    {"type": "ellipse", "center": [24.5, 5], "radii": [2.6, 2.6], "material": "char", "form": "dome", "part": "k3", "z": 1,
     "bias": 0.1},
    {"type": "ellipse", "center": [27, 7.5], "radii": [2.6, 2.6], "material": "char", "form": "dome", "part": "k4", "z": 0.9},
    {"type": "pixels", "at": [12, 18], "art": ["..e", ".E.", "e.."], "key": {"e": "#c0501e", "E": "#f09040"}},
    {"type": "pixels", "at": [19, 11], "art": [".e", "E."], "key": {"e": "#c0501e", "E": "#f09040"}},
], {"char": {"base": "#5e5a62", "steps": 7, "hue_shift": 18, "contrast": 1.4, "texture": "stone"}}, seed=43)

# ---------------------------------------------------------------- fur hood: a deep hood of white fur, a fluffy rim round
# the face, tied under the chin with a leather strap and a bone toggle
ICONS["fur_hood"] = spec([
    {"type": "polygon", "points": [[5, 26], [4, 15], [8, 6], [16, 3], [24, 6], [28, 15], [27, 26], [21, 24], [11, 24]],
     "material": "fur", "form": "pillow", "bevel": 4, "part": "hood"},
    {"type": "ellipse", "center": [16, 17], "radii": [7, 7.5], "material": "face", "form": "flat", "part": "opening",
     "z": 1},
    {"type": "ellipse", "center": [16, 16.5], "radii": [8.6, 9], "material": "fur", "form": "dome", "part": "rim", "z": 0.8,
     "bias": 0.12},
    {"type": "polygon", "points": [[9, 24], [23, 24], [22, 27], [10, 27]], "material": "leather", "form": "pillow",
     "bevel": 1, "part": "strap", "z": 2},
    {"type": "pixels", "at": [14, 24], "art": ["lbbBl", "lbbBl"], "key": TOGGLE},
], {"fur": FUR, "face": {"base": "#4a4452", "steps": 4, "hue_shift": 20}, "leather": LEATHER}, seed=47)

# ---------------------------------------------------------------- fur leggings: white fur breeches, a leather belt with a
# bone toggle, fluffy cuffs
ICONS["fur_leggings"] = spec([
    {"type": "polygon", "points": [[7, 6], [25, 6], [26, 27], [19, 27], [17, 13], [15, 13], [13, 27], [6, 27]],
     "material": "fur", "form": "pillow", "bevel": 3, "part": "legs"},
    {"type": "polygon", "points": [[6.5, 4], [25.5, 4], [25.5, 8], [6.5, 8]], "material": "leather", "form": "pillow",
     "bevel": 1, "part": "belt", "z": 2},
    {"type": "ellipse", "center": [9.5, 27], "radii": [4.4, 2.4], "material": "fur", "form": "dome", "part": "cuff1", "z": 2,
     "bias": 0.12},
    {"type": "ellipse", "center": [22.5, 27], "radii": [4.4, 2.4], "material": "fur", "form": "dome", "part": "cuff2",
     "z": 2, "bias": 0.0},
    {"type": "pixels", "at": [14, 5], "art": ["lbbBl", "lbbBl"], "key": TOGGLE},
], {"fur": FUR, "leather": LEATHER}, seed=53)

# ---------------------------------------------------------------- fur boots: a pair of white fur boots on leather soles,
# laced with leather, fluffy at the top
ICONS["fur_boots"] = spec([
    {"type": "polygon", "points": [[3, 9], [12, 9], [12, 21], [14, 23], [14, 27], [3, 27]], "material": "fur",
     "form": "pillow", "bevel": 2.5, "part": "boot1"},
    {"type": "polygon", "points": [[18, 9], [27, 9], [27, 21], [29, 23], [29, 27], [18, 27]], "material": "fur",
     "form": "pillow", "bevel": 2.5, "part": "boot2", "bias": -0.08},
    {"type": "ellipse", "center": [7.5, 9], "radii": [5.4, 2.6], "material": "fur", "form": "dome", "part": "cuff1", "z": 2,
     "bias": 0.14},
    {"type": "ellipse", "center": [22.5, 9], "radii": [5.4, 2.6], "material": "fur", "form": "dome", "part": "cuff2",
     "z": 2, "bias": 0.04},
    {"type": "polygon", "points": [[2.5, 26], [14.5, 26], [14.5, 29], [2.5, 29]], "material": "leather", "form": "pillow",
     "bevel": 1, "part": "sole1", "z": 2},
    {"type": "polygon", "points": [[17.5, 26], [29.5, 26], [29.5, 29], [17.5, 29]], "material": "leather",
     "form": "pillow", "bevel": 1, "part": "sole2", "z": 2},
    {"type": "stroke", "points": [[4, 17], [11, 15]], "width": 1.3, "material": "leather", "form": "cylinder",
     "part": "lace1", "z": 3},
    {"type": "stroke", "points": [[19, 17], [26, 15]], "width": 1.3, "material": "leather", "form": "cylinder",
     "part": "lace2", "z": 3},
], {"fur": FUR, "leather": LEATHER}, seed=59)

# ---------------------------------------------------------------- the anglerfish, from our female anglerfish model
# (examples/src/anglerfish.py, textures/entity/anglerfish.png): a boxy dark maroon head, a wide gape with the lower jaw
# jutting past the upper, red gums and a few long pale needle teeth, one small pale eye, a stalk arching forward from
# its brow to a glowing cyan bulb, two dorsal spines and a fan tail. Raw, and cooked (browned, the lure gone dull).
def anglerfish(c):
    return spec([
        {"type": "polygon", "points": [[25, 12], [31, 7], [31, 23], [25, 19]], "material": "skin", "form": "bevel",
         "bevel": 1.5, "part": "tail", "z": 0, "bias": -0.15},
        {"type": "stroke", "points": [[19, 8], [20, 3]], "width": 1.4, "material": "skin", "form": "cylinder",
         "part": "spine1", "z": 0.2},
        {"type": "stroke", "points": [[22, 9], [25, 5]], "width": 1.3, "material": "skin", "form": "cylinder",
         "part": "spine2", "z": 0.2, "bias": -0.08},
        {"type": "polygon", "points": [[6, 7], [16, 5], [24, 7], [27, 12], [27, 19], [23, 23], [12, 24], [6, 20]],
         "material": "skin", "form": "pillow", "bevel": 3, "part": "body", "z": 1},
        {"type": "polygon", "points": [[1, 17], [13, 18], [14, 21], [12, 25], [4, 26], [1, 22]], "material": "skin",
         "form": "pillow", "bevel": 1.6, "part": "jaw", "z": 2, "bias": -0.06},
        {"type": "polygon", "points": [[2, 9], [13, 11.5], [13, 18], [1, 17]], "material": "maw", "form": "flat",
         "part": "maw", "z": 2.5},
        {"type": "stroke", "points": [[2, 9], [13, 11.5]], "width": 1.4, "material": "gum", "form": "cylinder",
         "part": "gum1", "z": 3},
        {"type": "stroke", "points": [[1, 17], [13, 18]], "width": 1.4, "material": "gum", "form": "cylinder",
         "part": "gum2", "z": 3},
        {"type": "polygon", "points": [[19, 16], [24, 19], [22, 23], [17, 20]], "material": "skin", "form": "bevel",
         "bevel": 1, "part": "fin", "z": 3, "bias": 0.14},
        {"type": "stroke", "points": [[14, 6], [13, 2.5], [9, 1.5], [6, 3]], "width": 1.7, "material": "stalk",
         "form": "cylinder", "part": "stalk", "z": 2},
        {"type": "pixels", "at": [3, 10], "art": ["t..t..t...", "t..t..t...", "...t......", "..........", "..........",
                                               ".T..T..T..", ".T..T.TT.."],
         "key": {"t": c["tooth"], "T": c["tooth2"]}},
        {"type": "pixels", "at": [15, 9], "art": ["eE"], "key": {"e": c["eye"], "E": c["eye2"]}},
        {"type": "pixels", "at": [2, 2], "art": [".bbb.", "bWwbb", "bwbbB", "bbbbB", ".BBB."],
         "key": {"b": c["bulb"], "W": c["bulbW"], "w": c["bulbw"], "B": c["bulbB"]}},
    ], {"skin": {"base": c["skin"], "steps": 7, "hue_shift": c.get("shift", 12), "contrast": 1.35, "texture": "organic"},
        "maw": {"base": c["maw"], "steps": 3},
        "gum": {"base": c["gum"], "steps": 4, "hue_shift": 10},
        "stalk": {"base": c["stalk"], "steps": 4, "hue_shift": 10}}, seed=11)


ICONS["raw_anglerfish"] = anglerfish({
    "skin": "#5a343c", "maw": "#3a0e1a", "gum": "#8a3044", "stalk": "#72484b", "tooth": "#eef4f2", "tooth2": "#c8d2d0",
    "eye": "#d2dcdb", "eye2": "#7b878d", "bulb": "#5ad8de", "bulbW": "#ffffff", "bulbw": "#c8fbff", "bulbB": "#19a3ac"})
ICONS["cooked_anglerfish"] = anglerfish({
    "skin": "#8a5a36", "maw": "#4a2818", "gum": "#a0583a", "stalk": "#8a5a3a", "tooth": "#f2e8d0", "tooth2": "#d8c8a8",
    "eye": "#f0e6cc", "eye2": "#b09a78", "bulb": "#b08858", "bulbW": "#f0dcb0", "bulbw": "#d8bc88", "bulbB": "#86643c",
    "shift": 16})


# ---------------------------------------------------------------- Gucker meat, from our Gucker (examples/src/gucker.py,
# textures/entity/gucker.png): a thick cut of its tail lying on its side, the mottled grey-violet salamander skin round
# it with the violet bars of its back and the cream of its belly, the cut face showing pale pink-violet flesh in rings
# round the tail's vertebra. Raw, and cooked.
def gucker_cut(c):
    return spec([
        {"type": "polygon", "points": [[5, 14], [9, 8], [17, 5], [26, 5], [30, 10], [29, 18], [23, 23], [14, 26],
                                       [7, 24]],
         "material": "skin", "form": "pillow", "bevel": 3, "part": "skin", "z": 1},
        {"type": "stroke", "points": [[17, 5.5], [22, 12]], "width": 1.8, "material": "bar", "form": "flat",
         "part": "bar1", "z": 1.5, "clip": ["skin"]},
        {"type": "stroke", "points": [[24, 5.5], [28, 12]], "width": 1.8, "material": "bar", "form": "flat",
         "part": "bar2", "z": 1.5, "clip": ["skin"]},
        {"type": "stroke", "points": [[16, 26], [24, 22], [29, 17]], "width": 2.2, "material": "belly",
         "form": "cylinder", "part": "belly", "z": 1.6, "clip": ["skin"]},
        {"type": "ellipse", "center": [12, 17.5], "radii": [7.2, 7.8], "angle": -15, "material": "flesh",
         "form": "dome", "part": "cut", "z": 2},
        {"type": "ellipse", "center": [12, 17.5], "radii": [4.6, 5.0], "angle": -15, "material": "ring",
         "form": "flat", "part": "ring", "z": 2.5},
        {"type": "ellipse", "center": [12, 17.5], "radii": [3.6, 4.0], "angle": -15, "material": "flesh",
         "form": "dome", "part": "inner", "z": 2.6},
        {"type": "ellipse", "center": [12, 17.5], "radii": [1.5, 1.5], "material": "vert", "form": "dome",
         "part": "vert", "z": 3},
    ], {"skin": {"base": c["skin"], "steps": 7, "hue_shift": 18, "contrast": 1.3, "texture": "organic", "noise": 0.35},
        "flesh": {"base": c["flesh"], "steps": 6, "hue_shift": -12, "contrast": 1.15, "texture": "organic"},
        "ring": {"base": c["ring"], "steps": 3},
        "belly": {"base": c["belly"], "steps": 5, "hue_shift": 10},
        "bar": {"base": c["bar"], "steps": 3},
        "vert": {"base": c["vert"], "steps": 4}}, seed=13)


ICONS["gucker_meat"] = gucker_cut({"skin": "#9c94a4", "flesh": "#cf96b6", "ring": "#e2b4cc", "belly": "#c8c4b1",
                                   "bar": "#6a3a5e", "vert": "#ece6d8"})
ICONS["cooked_gucker_meat"] = gucker_cut({"skin": "#86644e", "flesh": "#b67a56", "ring": "#cc966a", "belly": "#a88a60",
                                          "bar": "#4e2e2a", "vert": "#e6d6b8"})


# ---------------------------------------------------------------- the End
# Obsidian shard: a knapped blade of obsidian, glassy violet-black, a sharp lit edge and a violet sheen
ICONS["obsidian_shard"] = spec([
    {"type": "polygon", "points": [[5, 28], [9, 19], [15, 11], [22, 5], [27, 3], [26, 8], [21, 16], [14, 23], [8, 28]],
     "material": "obsidian", "form": "ridge", "part": "blade"},
    {"type": "polygon", "points": [[9, 22], [14, 15], [20, 9], [17, 15], [12, 21]], "material": "obsidian",
     "form": "flat", "part": "facet", "z": 2, "bias": 0.25},
], {"obsidian": {"base": "#4a3a68", "steps": 8, "hue_shift": 24, "spec": 1.0, "spec_threshold": 0.9, "contrast": 1.6,
                 "rim": 1.0, "texture": "crystal"}}, seed=61)

# Void Rod: a rod of void crystal in four joints, violet light leaking from the seams between them
ICONS["void_rod"] = spec([
    {"type": "stroke", "points": [[5, 27], [27, 5]], "width": 3.6, "material": "void", "form": "cylinder", "part": "rod",
     "stripes": {"from": [5, 27], "to": [27, 5], "period": 7.5, "duty": 0.16, "amount": 0.55}},
    {"type": "ellipse", "center": [27, 5], "radii": [2.4, 2.4], "material": "void", "form": "dome", "part": "tip", "z": 2,
     "bias": 0.15},
    {"type": "ellipse", "center": [5, 27], "radii": [2.2, 2.2], "material": "void", "form": "dome", "part": "butt", "z": 2,
     "bias": -0.15},
    {"type": "pixels", "at": [10, 20], "art": [".S", "S."], "key": {"S": "#e8ccff"}},
    {"type": "pixels", "at": [15, 15], "art": [".S", "S."], "key": {"S": "#e8ccff"}},
    {"type": "pixels", "at": [20, 10], "art": [".S", "S."], "key": {"S": "#e8ccff"}},
], {"void": {"base": "#5a3c8e", "steps": 8, "hue_shift": 26, "spec": 1.0, "contrast": 1.6, "texture": "crystal"}},
    seed=67)

# Enderfly wing: a long insect wing from our Enderfly, lavender membrane between darker veins, its pink spot near the tip
ICONS["enderfly_wing"] = spec([
    {"type": "polygon", "points": [[4, 27], [7, 20], [13, 12], [20, 6], [26, 3], [29, 5], [27, 11], [21, 18], [13, 24],
                                   [7, 28]],
     "material": "membrane", "form": "pillow", "bevel": 2, "part": "wing"},
    {"type": "stroke", "points": [[5, 26], [14, 17], [27, 5]], "width": 1.0, "material": "vein", "form": "flat",
     "part": "v1", "z": 2, "clip": ["wing"]},
    {"type": "stroke", "points": [[9, 23], [17, 19], [24, 12]], "width": 0.8, "material": "vein", "form": "flat",
     "part": "v2", "z": 2, "clip": ["wing"]},
    {"type": "stroke", "points": [[8, 21], [13, 13], [19, 8]], "width": 0.8, "material": "vein", "form": "flat",
     "part": "v3", "z": 2, "clip": ["wing"]},
    {"type": "ellipse", "center": [23.5, 8.5], "radii": [2.6, 2.0], "angle": -40, "material": "spot", "form": "dome",
     "part": "spot", "z": 3},
], {"membrane": {"base": "#b8a6d6", "steps": 7, "hue_shift": 18, "contrast": 1.3, "spec": 0.5},
    "vein": {"base": "#6a5288", "steps": 3},
    "spot": {"base": "#e06ab8", "steps": 4, "hue_shift": 12}}, seed=71)

# Gucker gland: a glossy sac from the Gucker's throat, the pink-violet of its mouth, a short curled duct, a wet glint
ICONS["gucker_gland"] = spec([
    {"type": "stroke", "points": [[19, 11], [22, 6], [25, 4], [27, 6]], "width": 2.4, "material": "duct",
     "form": "cylinder", "part": "duct", "z": 0},
    {"type": "ellipse", "center": [14, 19], "radii": [10, 8.5], "angle": -20, "material": "sac", "form": "dome",
     "part": "sac", "z": 1},
    {"type": "pixels", "at": [8, 13], "art": [".WW", "Ww.", "w.."], "key": {"W": "#fbeef6", "w": "#ecc6dc"}},
], {"sac": {"base": "#c07aa4", "steps": 7, "hue_shift": -14, "contrast": 1.35, "spec": 0.8, "texture": "organic"},
    "duct": {"base": "#9a5f86", "steps": 5, "hue_shift": -10},
    "vein": {"base": "#8a4a74", "steps": 2}}, seed=73)

# End Pollen: a little heap of glowing golden pollen off an End Bloom, a few grains drifting up, glinting violet
ICONS["end_pollen"] = spec([
    {"type": "ellipse", "center": [16, 24], "radii": [12, 6], "material": "pollen", "form": "dome", "part": "heap"},
    {"type": "ellipse", "center": [15, 20], "radii": [7, 5], "material": "pollen", "form": "dome", "part": "top", "z": 1,
     "bias": 0.12},
    {"type": "pixels", "at": [6, 5], "art": ["....v.........", "...vVv.....g..", "....v..g......", "..........v...",
                                          ".g.....v..vVv.", "...........v..", ".....g........", "..............",
                                          "........g....."],
     "key": {"v": "#c8a0ff", "V": "#f2e8ff", "g": "#ffe68a"}},
], {"pollen": {"base": "#eec24a", "steps": 7, "hue_shift": 22, "contrast": 1.3, "texture": "stone", "emissive": 0.4}},
    seed=79)

# End Bulb: the End Bloom's fat violet bulb in a tangle of pale roots, a curled tendril on top, dusted with pollen
ICONS["end_bulb"] = spec([
    {"type": "ellipse", "center": [16, 13], "radii": [9.5, 8.5], "material": "bulb", "form": "dome", "part": "bulb",
     "z": 1},
    {"type": "stroke", "points": [[8, 15], [9, 20], [13, 23], [18, 22]], "width": 1.6, "material": "root",
     "form": "cylinder", "part": "r1", "z": 2},
    {"type": "stroke", "points": [[24, 14], [23, 19], [19, 23], [15, 25], [11, 25]], "width": 1.5, "material": "root",
     "form": "cylinder", "part": "r2", "z": 2.1, "bias": -0.08},
    {"type": "stroke", "points": [[14, 23], [12, 27], [9, 28]], "width": 1.4, "material": "root", "form": "cylinder",
     "part": "r3", "z": 2},
    {"type": "stroke", "points": [[19, 23], [21, 27], [24, 28]], "width": 1.3, "material": "root", "form": "cylinder",
     "part": "r4", "z": 2},
    {"type": "stroke", "points": [[16, 5], [17, 2.5], [21, 1.5], [23, 3]], "width": 1.4, "material": "root",
     "form": "cylinder", "part": "tendril", "z": 2},
    {"type": "pixels", "at": [10, 8], "art": ["P.......", "......p.", "........", "...P....", ".......P", "p......."],
     "key": {"P": "#ffe68a", "p": "#f6c84c"}},
], {"bulb": {"base": "#8e3ec6", "steps": 7, "hue_shift": 22, "contrast": 1.35, "spec": 0.6, "texture": "organic"},
    "root": {"base": "#cfc2bc", "steps": 5, "hue_shift": 10}}, seed=83)

# Stew of Eclipse: a wooden bowl of dark violet stew, a golden eclipse ring floating on it
ICONS["stew_of_eclipse"] = spec([
    {"type": "polygon", "points": [[3, 15], [29, 15], [26, 24], [20, 28], [12, 28], [6, 24]], "material": "wood",
     "form": "pillow", "bevel": 3, "part": "bowl"},
    {"type": "ellipse", "center": [16, 15], "radii": [13, 4.6], "material": "wood", "form": "flat", "part": "rim", "z": 1,
     "bias": 0.15},
    {"type": "ellipse", "center": [16, 15], "radii": [11.5, 3.4], "material": "stew", "form": "dome", "part": "stew",
     "z": 2},
    {"type": "ellipse", "center": [16, 14.5], "radii": [4.4, 2.2], "material": "gold", "form": "flat", "part": "ring",
     "z": 3},
    {"type": "ellipse", "center": [16, 14.5], "radii": [3.0, 1.4], "material": "dark", "form": "flat", "part": "disc",
     "z": 4},
], {"wood": {"base": "#8a6232", "steps": 7, "hue_shift": 14, "contrast": 1.3, "texture": "wood"},
    "stew": {"base": "#4a1a6a", "steps": 5, "hue_shift": 20, "texture": "liquid"},
    "gold": {"base": "#f0c050", "steps": 4, "emissive": 1.0},
    "dark": {"base": "#1c0c2a", "steps": 2}}, seed=89)

# ---------------------------------------------------------------- the sea
# Angler Lure: the anglerfish's lure, cut free: its curled maroon stalk ending in a glowing cyan bulb
ICONS["angler_lure"] = spec([
    {"type": "stroke", "points": [[6, 29], [7, 23], [12, 19], [16, 17], [17, 13]], "width": 2.0, "material": "stalk",
     "form": "cylinder", "part": "stalk"},
    {"type": "ellipse", "center": [19, 9], "radii": [6, 6], "material": "bulb", "form": "dome", "part": "bulb", "z": 2},
    {"type": "pixels", "at": [15, 5], "art": ["WW.", "Ww.", "w.."], "key": {"W": "#ffffff", "w": "#c8fbff"}},
    {"type": "pixels", "at": [23, 2], "art": ["..f", ".f.", "..."], "key": {"f": "#9af6f2"}},
], {"stalk": {"base": "#72484b", "steps": 6, "hue_shift": 12, "texture": "organic"},
    "bulb": {"base": "#5ad8de", "steps": 7, "hue_shift": 18, "emissive": 1.0, "spec": 1.0}}, seed=97)

# Bucket of Anglerfish: an iron bucket of sea water, our anglerfish's toothy head and glowing lure poking out
ICONS["anglerfish_bucket"] = spec([
    {"type": "polygon", "points": [[5, 13], [27, 13], [25, 29], [7, 29]], "material": "iron", "form": "pillow",
     "bevel": 3, "part": "bucket"},
    {"type": "ellipse", "center": [16, 13], "radii": [11.5, 3.6], "material": "iron", "form": "flat", "part": "rim",
     "z": 1, "bias": 0.18},
    {"type": "ellipse", "center": [16, 13], "radii": [10, 2.6], "material": "water", "form": "dome", "part": "water",
     "z": 2},
    {"type": "polygon", "points": [[9, 13], [12, 6], [20, 5], [24, 9], [23, 13]], "material": "skin", "form": "pillow",
     "bevel": 2, "part": "head", "z": 3},
    {"type": "polygon", "points": [[10, 11], [16, 9], [16, 13], [10, 13]], "material": "maw", "form": "flat",
     "part": "maw", "z": 4},
    {"type": "pixels", "at": [11, 10], "art": ["t.t..", ".....", "T..T."], "key": {"t": "#eef4f2", "T": "#c8d2d0"}},
    {"type": "pixels", "at": [18, 7], "art": ["e"], "key": {"e": "#d2dcdb"}},
    {"type": "stroke", "points": [[17, 5], [16, 2], [12, 1.5]], "width": 1.3, "material": "skin", "form": "cylinder",
     "part": "stalk", "z": 3},
    {"type": "pixels", "at": [8, 0], "art": [".bb.", "bWbB", ".BB."], "key": {"b": "#5ad8de", "W": "#ffffff", "B": "#19a3ac"}},
], {"iron": {"base": "#a8adb6", "steps": 7, "hue_shift": 16, "spec": 0.9, "contrast": 1.4, "texture": "metal"},
    "water": {"base": "#3a6ad0", "steps": 5, "hue_shift": 16, "texture": "liquid"},
    "skin": {"base": "#5a343c", "steps": 6, "hue_shift": 12, "texture": "organic"},
    "maw": {"base": "#3a0e1a", "steps": 2}}, seed=101)


# the lionfish, from our lionfish model (examples/src/lionfish.py, textures/entity/lionfish.png): a red body barred with
# cream, a big gold eye, long banded spines fanned up from its back and down from its chest. Raw, and cooked.
def lionfish(c):
    spines = [([10, 12], [5, 3]), ([13, 11], [11, 1]), ([16, 11], [17, 1]), ([19, 12], [23, 3]), ([21, 14], [28, 7]),
              ([11, 21], [6, 30]), ([15, 22], [14, 31]), ([18, 22], [22, 30])]
    bars = [([8, 11], [7, 23]), ([12, 10], [11, 24]), ([16, 10], [16, 24]), ([20, 12], [20, 22])]
    return spec([
        {"type": "polygon", "points": [[22, 14], [30, 9], [30, 25], [22, 20]], "material": "fin", "form": "bevel",
         "bevel": 1.2, "part": "tail", "z": 0, "bias": -0.1},
        *[{"type": "stroke", "points": [a, b], "width": 1.6, "material": "spine", "form": "cylinder", "part": f"sp{i}",
           "z": 0.5, "stripes": {"from": a, "to": b, "period": 2.6, "duty": 0.5, "amount": -0.9}}
          for i, (a, b) in enumerate(spines)],
        {"type": "ellipse", "center": [14, 17], "radii": [9.5, 6.8], "material": "body", "form": "dome", "part": "body",
         "z": 1},
        *[{"type": "stroke", "points": [a, b], "width": 1.5, "material": "bar", "form": "flat", "part": f"bar{i}",
           "z": 2, "clip": ["body"]} for i, (a, b) in enumerate(bars)],
        {"type": "pixels", "at": [7, 13], "art": [".gg.", "gGkg", "gkkg", ".gg."],
         "key": {"g": c["eye"], "G": c["eyeW"], "k": c["pupil"]}},
    ], {"body": {"base": c["body"], "steps": 7, "hue_shift": 14, "contrast": 1.35, "texture": "scales"},
        "bar": {"base": c["bar"], "steps": 4, "hue_shift": 10},
        "spine": {"base": c["spine"], "steps": 5, "hue_shift": 12},
        "fin": {"base": c["fin"], "steps": 5, "hue_shift": 12}}, seed=103)

ICONS["lionfish"] = lionfish({"body": "#c0442a", "bar": "#f2ecdd", "spine": "#e8d8c4", "fin": "#d8b8a0", "eye": "#e6c15e",
                              "eyeW": "#fff2b0", "pupil": "#3a0b10"})
ICONS["cooked_lionfish"] = lionfish({"body": "#a8683c", "bar": "#e0c49a", "spine": "#d8c4a0", "fin": "#c0a078",
                                     "eye": "#f0e6cc",
                                     "eyeW": "#fff8e8", "pupil": "#6a4a32"})

# Elder Guardian eye: the elder guardian's great eye, gem-like: an amber iris with a dark slit pupil in a teal-green rim
ICONS["elder_guardian_eye"] = spec([
    {"type": "ellipse", "center": [16, 16], "radii": [12, 12], "material": "rim", "form": "dome", "part": "orb"},
    {"type": "ellipse", "center": [16, 16], "radii": [9, 9], "material": "iris", "form": "dome", "part": "iris", "z": 2},
    {"type": "ellipse", "center": [16, 16], "radii": [1.6, 6.5], "material": "pupil", "form": "flat", "part": "pupil",
     "z": 3},
    {"type": "pixels", "at": [10, 9], "art": ["WW.", "Ww.", "w.."], "key": {"W": "#fff6d8", "w": "#ffe0a0"}},
], {"rim": {"base": "#3c8a74", "steps": 7, "hue_shift": 20, "contrast": 1.35, "spec": 0.8, "texture": "crystal"},
    "iris": {"base": "#e0a032", "steps": 7, "hue_shift": 22, "spec": 1.0, "contrast": 1.5},
    "pupil": {"base": "#2a1408", "steps": 2}}, seed=107)

# Guardian scale: a plate off the elder guardian's mossy teal hide, layered, a short teal spike at its crown
ICONS["guardian_scale"] = spec([
    {"type": "stroke", "points": [[16, 9], [17, 2]], "width": [3.0, 0.8], "material": "spike", "form": "cylinder",
     "part": "spike", "z": 0},
    {"type": "polygon", "points": [[16, 7], [25, 11], [27, 19], [22, 27], [16, 29], [10, 27], [5, 19], [7, 11]],
     "material": "plate", "form": "pillow", "bevel": 3, "part": "plate", "z": 1},
    {"type": "polygon", "points": [[16, 13], [22, 16], [21, 23], [16, 26], [11, 23], [10, 16]], "material": "plate",
     "form": "pillow", "bevel": 2, "part": "inner", "z": 2, "bias": 0.12},
], {"plate": {"base": "#5a8a72", "steps": 7, "hue_shift": 20, "contrast": 1.35, "texture": "scales"},
    "spike": {"base": "#6ac8b4", "steps": 5, "hue_shift": 18, "spec": 1.0}}, seed=109)


# ---------------------------------------------------------------- turtle shell: green scute plating
def scutes(points, part, z=2):
    return {"type": "polygon", "points": points, "material": "scute", "form": "pillow", "bevel": 1.2, "part": part,
            "z": z, "clip": ["shell"]}


SHELL = {"shell": {"base": "#3e7a32", "steps": 7, "hue_shift": 18, "contrast": 1.35, "texture": "scales"},
         "scute": {"base": "#6aa848", "steps": 6, "hue_shift": 16, "contrast": 1.25},
         "strap": {"base": "#c8b070", "steps": 5, "hue_shift": 12, "texture": "leather"}}

# Turtle shell shard: a curved piece of green turtle shell, two scute plates on it, its broken edge cream
ICONS["turtle_shell_shard"] = spec([
    {"type": "polygon", "points": [[4, 18], [8, 9], [16, 6], [25, 8], [29, 15], [26, 22], [16, 25], [7, 24]],
     "material": "shell", "form": "dome", "part": "shell"},
    scutes([[9, 12], [15, 9], [17, 16], [11, 19]], "s1"),
    scutes([[18, 10], [24, 11], [25, 18], [19, 18]], "s2"),
    {"type": "stroke", "points": [[6, 23], [16, 25], [26, 22]], "width": 1.6, "material": "strap", "form": "cylinder",
     "part": "edge", "z": 3},
], SHELL, seed=113)

# turtle shell armour: green shell plating with scutes on our own armour shapes, cream leather straps
ICONS["turtle_shell_chestplate"] = spec([
    {"type": "polygon", "points": [[9, 5], [13, 4], [19, 4], [23, 5], [28, 9], [29, 16], [25, 17], [24, 14], [24, 28],
                                   [8, 28], [8, 14], [7, 17], [3, 16], [4, 9]],
     "material": "shell", "form": "pillow", "bevel": 3, "part": "shell"},
    scutes([[10, 9], [15, 8], [15, 14], [10, 15]], "s1"),
    scutes([[17, 8], [22, 9], [22, 15], [17, 14]], "s2"),
    scutes([[10, 17], [15, 16], [15, 22], [10, 23]], "s3"),
    scutes([[17, 16], [22, 17], [22, 23], [17, 22]], "s4"),
    {"type": "polygon", "points": [[8, 24], [24, 24], [24, 26.5], [8, 26.5]], "material": "strap", "form": "pillow",
     "bevel": 1, "part": "belt", "z": 3},
], SHELL, seed=127)
ICONS["turtle_shell_leggings"] = spec([
    {"type": "polygon", "points": [[7, 5], [25, 5], [26, 28], [19, 28], [17, 13], [15, 13], [13, 28], [6, 28]],
     "material": "shell", "form": "pillow", "bevel": 3, "part": "shell"},
    scutes([[8, 9], [14, 9], [13, 17], [8, 17]], "s1"),
    scutes([[18, 9], [24, 9], [24, 17], [19, 17]], "s2"),
    scutes([[7, 19], [12, 19], [12, 26], [7, 26]], "s3"),
    scutes([[20, 19], [25, 19], [25, 26], [20, 26]], "s4"),
    {"type": "polygon", "points": [[6.5, 4], [25.5, 4], [25.5, 7.5], [6.5, 7.5]], "material": "strap",
     "form": "pillow", "bevel": 1, "part": "belt", "z": 3},
], SHELL, seed=131)
ICONS["turtle_shell_boots"] = spec([
    {"type": "polygon", "points": [[3, 9], [12, 9], [12, 21], [14, 23], [14, 28], [3, 28]], "material": "shell",
     "form": "pillow", "bevel": 2.5, "part": "shell"},
    {"type": "polygon", "points": [[18, 9], [27, 9], [27, 21], [29, 23], [29, 28], [18, 28]], "material": "shell",
     "form": "pillow", "bevel": 2.5, "part": "shell2", "bias": -0.08},
    scutes([[4, 12], [11, 12], [11, 19], [4, 19]], "s1"),
    {"type": "polygon", "points": [[19, 12], [26, 12], [26, 19], [19, 19]], "material": "scute", "form": "pillow",
     "bevel": 1.2, "part": "s2", "z": 2, "clip": ["shell2"]},
    {"type": "polygon", "points": [[2.5, 26], [14.5, 26], [14.5, 29], [2.5, 29]], "material": "strap", "form": "pillow",
     "bevel": 1, "part": "sole1", "z": 3},
    {"type": "polygon", "points": [[17.5, 26], [29.5, 26], [29.5, 29], [17.5, 29]], "material": "strap",
     "form": "pillow", "bevel": 1, "part": "sole2", "z": 3},
], SHELL, seed=137)

# ---------------------------------------------------------------- Amberwood Bloom: the Amberwood's sapling, a little
# saguaro sprout of sage-green stem with three waxy cream blooms, amber at their hearts
ICONS["amberwood_bloom"] = spec([
    {"type": "stroke", "points": [[16, 30], [16, 20], [16, 12]], "width": 3.6, "material": "stem", "form": "cylinder",
     "part": "stem"},
    {"type": "stroke", "points": [[16, 23], [10, 21], [8, 17]], "width": 2.6, "material": "stem", "form": "cylinder",
     "part": "arm1", "z": 0.5, "bias": -0.05},
    {"type": "stroke", "points": [[16, 20], [22, 18], [24, 14]], "width": 2.6, "material": "stem", "form": "cylinder",
     "part": "arm2", "z": 0.5, "bias": -0.1},
    {"type": "ellipse", "center": [16, 8], "radii": [3.8, 3.2], "material": "petal", "form": "dome", "part": "b1", "z": 2},
    {"type": "ellipse", "center": [7.5, 14], "radii": [3.2, 2.6], "material": "petal", "form": "dome", "part": "b2",
     "z": 2, "bias": 0.04},
    {"type": "ellipse", "center": [24.5, 11], "radii": [3.2, 2.6], "material": "petal", "form": "dome", "part": "b3",
     "z": 2, "bias": -0.06},
    {"type": "pixels", "at": [15, 7], "art": ["aA", "Aa"], "key": {"a": "#e8a030", "A": "#c47818"}},
    {"type": "pixels", "at": [7, 13], "art": ["aA"], "key": {"a": "#e8a030", "A": "#c47818"}},
    {"type": "pixels", "at": [24, 10], "art": ["aA"], "key": {"a": "#e8a030", "A": "#c47818"}},
], {"stem": {"base": "#7a8c5c", "steps": 6, "hue_shift": 16, "contrast": 1.3, "texture": "organic"},
    "petal": {"ramp": ["#b89a80", "#d8c0a6", "#efe0cc", "#fff4e6", "#ffffff"]}}, seed=139)

SAMPLE = ["fur_coat", "amber_shard", "frost_crystal", "raw_anglerfish", "gucker_meat", "monolith_eye", "heavy_shears",
          "icebreaker_horn"]


# ====================================================================== output
RIM_FLOOR = 56          # the darkest an outline pixel may be (max channel, about 22 % value): never black


def lift_rim(im):
    """No black outlines: a silhouette pixel darker than RIM_FLOOR becomes a darker shade of the colour inside it (the
    nearest opaque inner neighbour), scaled so its brightest channel is RIM_FLOOR."""
    im = im.copy()
    px = im.load()
    w, h = im.size

    def opaque(x, y):
        return 0 <= x < w and 0 <= y < h and px[x, y][3] > 0

    def edge(x, y):
        return any(not opaque(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))

    fixes = {}
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3] == 0 or max(p[:3]) >= RIM_FLOOR or not edge(x, y):
                continue
            inner = [px[x + dx, y + dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                     if (dx or dy) and opaque(x + dx, y + dy) and not edge(x + dx, y + dy)]
            src = max(inner, key=lambda c: max(c[:3])) if inner else p
            m = max(src[:3]) or 1
            fixes[x, y] = tuple(min(255, round(c * RIM_FLOOR / m)) if max(src[:3]) else RIM_FLOOR // 2
                                for c in src[:3]) + (255,)
    for xy, c in fixes.items():
        px[xy] = c
    return im


def render(name):
    return lift_rim(render_sprite(ICONS[name], seed=ICONS[name].get("seed", 0)).convert("RGBA"))


def write_all(names):
    for n in names:
        dst = ASSETS / "textures/item" / f"{n}.png"
        render(n).save(dst)


def preview(names, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    ims = [render(n) for n in names]
    # 1x and 4x on slot grey, and a slot mock-up at GUI scale 2 (a 32 px icon fills a 16 px slot at double density)
    pad = 8
    big = Image.new("RGBA", (len(ims) * (128 + pad) + pad, 128 + 2 * pad + 40), (139, 139, 139, 255))
    d = ImageDraw.Draw(big)
    for i, im in enumerate(ims):
        x = pad + i * (128 + pad)
        big.alpha_composite(im.resize((128, 128), Image.NEAREST), (x, pad))
        big.alpha_composite(im, (x, 128 + 2 * pad))
        d.text((x + 36, 128 + 2 * pad + 8), names[i][:16], fill=(0, 0, 0))
    big.save(dst / "icons32_4x.png")
    slot = 36
    inv = Image.new("RGBA", (len(ims) * slot + 4, slot + 4), (198, 198, 198, 255))
    di = ImageDraw.Draw(inv)
    for i, im in enumerate(ims):
        x = 2 + i * slot
        di.rectangle((x, 2, x + 33, 35), fill=(55, 55, 55, 255))
        di.rectangle((x + 1, 3, x + 33, 35), fill=(255, 255, 255, 255))
        di.rectangle((x + 1, 3, x + 32, 34), fill=(139, 139, 139, 255))
        inv.alpha_composite(im, (x + 1, 3))
    inv.resize((inv.width * 2, inv.height * 2), Image.NEAREST).save(dst / "icons32_slots.png")
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--only", help="comma-separated icon names")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    names = a.only.split(",") if a.only else list(ICONS)
    if not a.no_write:
        write_all(names)
    if a.preview:
        print("preview:", preview(names, a.preview))


if __name__ == "__main__":
    main()
