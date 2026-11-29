"""Builds examples/whale.json and examples/whale_calf.json (the Whale and its calf; Winterworks, Tides & Treasures,
round 2), plus their colour variants examples/variants/whale_{slate,blue,dusk,white}.json and
whale_calf_{slate,blue,dusk,white}.json.

    python examples/src/whale.py [examples]

A massive sperm whale, a little fantasy, still built from **big blocks** but with real whale features: a huge, blunt
head (its top is the deck) whose snout juts over a long, narrow lower jaw lined with conical teeth, the mouth line
running back along the head's underside to a small eye near the jaw's corner; the S-shaped blowhole at the front left
of the snout; pale throat grooves behind the jaw; a body that keeps its flat back but rounds and tapers below (rotated
bevel blocks along the flanks, the belly stepping up toward the tail); small paddle flippers; a tail stepping down to
a ridge of knuckles and broad, notched flukes. Wrinkled skin in swirls and dark patches, pale squid-sucker ring scars
and long scratches, crusts of barnacles on the head, flippers and flukes, and (the fantasy) two lines of faintly
glowing freckles along each flank.

**Colour variants** (one model, four textures; the parts never change, only the paint):
`slate` (slate grey, the default and `whale.png`), `blue` (deep blue), `dusk` (dusk brown) and `white` (the rare white
whale). Export the variants with `--texture-only --name whale_<variant>` (and `whale_calf_<variant>`).

**The calf** (`whale_calf`, about 3 x 2.5 x 10 blocks): the same whale as a baby: a big round head, a short body, a
stubby jaw without teeth, big soft flippers, lighter skin, a fresh unscarred hide.

Units are Minecraft pixels (16 per block) at **density 1**. Every box is whole pixels:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/whale.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/whale
    PYTHONHASHSEED=0 python -m lowpix mc export examples/variants/whale_blue.json --texture-only --name whale_blue ...

**The deck** (adult only). The back is flat at y = 96 (6 blocks above the belly) and 9 blocks wide (x -72..72) from
z = -148 to the forehead at z = 188: 9 x 21 blocks (the body to z = 108, the head from there). The locator `deck` (a
bone on the body) sits on that surface at (0, 96, 20), the centre of the deck; its cells line up 1:1 with the
whale's head and body blocks. Nothing stands on the deck: the snout's bevel, the blowhole and the tail ridge are all
outside it. Keep the deck on the `deck` bone's transform; swim and idle move the body only a little.

Size: about 15 x 6 x 33 blocks with the flippers and flukes; the body 9 x 6.

Contract (mods/winterworks/docs/OCEAN_UPDATE.md sections 8 and 12, ROUND_2.md section 7.7): bones body, head, jaw,
blowhole, fin_l, fin_r, fluke, tail_0, tail_1, eye_l, eye_r; extra joints throat, fin_l_tip / fin_r_tip,
fluke_l / fluke_r, dorsal, tail_2; locators `deck` (adult), `spout` (the top of the blowhole: adult (16, 81, 196))
and `mouth` (inside the mouth, between the jaw and the head: adult (0, 28, 168)). Clips: swim 4.0, idle 6.0, sing 8.0
(loops), breathe 2.0 (spout 0.55-1.0 s), mouth_open 1.0 (ends open: hold the last frame), mouth_close 0.5,
lunge 1.5 (gape 0.3-0.85 s, shut about 1.05 s), shake 2.0 (rolls about 22 degrees); the calf has the same clips (a
quicker swim, 2.4 s). Glow: ramp `whaleglow` (the flank freckles), in `<name>_glow.png`. Part names from the earlier
design that are no longer drawn stay as empty bones (name compatibility).
"""
import json
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_life_kit import (LIGHT, LR, M, ROOT, Rig, add, card_style, combine, dump, flat, keep_names, keys,  # noqa
                          local_marks, marks, osc, pos, r, ramps, ring, sc, shake, side_eye, smooth_field,
                          timeline, wave)

DENSITY = 1
B = 16            # one block

# ======================================================================= colour variants (same ramp names and sizes)
VARIANTS = {
    "slate": {"whale": ["#34373e", "#3d4148", "#464a52", "#50545c", "#5a5f67", "#656a72", "#71767e"],
              "belly": ["#7a7e86", "#888c93", "#969aa0", "#a5a8ad", "#b4b7bb"],
              "scarp": ["#8a8f96", "#a6aab0", "#c2c5c9"]},
    "blue": {"whale": ["#1d2a3f", "#23324a", "#2a3b56", "#314563", "#394f70", "#425a7d", "#4c668a"],
             "belly": ["#66798f", "#7689a0", "#879ab0", "#99abc0", "#acbdd0"],
             "scarp": ["#7f93ab", "#9db0c6", "#bccde0"]},
    "dusk": {"whale": ["#352825", "#40302c", "#4b3834", "#57423d", "#634c46", "#6f5750", "#7c635b"],
             "belly": ["#86766c", "#958579", "#a49587", "#b3a596", "#c2b6a7"],
             "scarp": ["#a08d82", "#baa89c", "#d1c3b8"]},
    "white": {"whale": ["#8b8f93", "#9a9ea1", "#a9adaf", "#b8bbbc", "#c6c9c9", "#d3d5d4", "#e0e1df"],
              "belly": ["#d2d4d1", "#dcdeda", "#e5e6e2", "#eeeeea", "#f6f6f2"],
              "scarp": ["#8e8789", "#a39a9b", "#b8aeae"]},
}
BASE_RAMPS = ramps("gum", "tooth", "ink", "glint",
                   # barnacle crusts: chalky off-white over a dark base
                   barn=["#3a3a36", "#6e6c64", "#9d9a8e", "#c4c0b2", "#e2dfd2"],
                   # the fantasy: faintly glowing freckles along the flanks (a glow ramp)
                   whaleglow=["#1b5b6e", "#2b8aa0", "#59c0cf", "#a8ecf0"])


def ramp_set(variant):
    out = dict(BASE_RAMPS)
    out.update(VARIANTS[variant])
    return out


# ======================================================================= geometry
def build(calf):
    R = Rig(density=DENSITY, bone_style="hide")
    part, bone, card = R.part, R.bone, R.card
    G = {}                                 # key coordinates for the paint
    if not calf:
        TOP = 6 * B
        # ------------------------------------------------ the body: a flat back, rounding and tapering below
        bone("body", None, at=(0, 56, 20))
        part("torso", "body", [144, 32, 256], "hide", centre=(0, 80, -20))           # y 64..96, z -148..108
        part("torso_b", "torso", [128, 32, 240], "hide", centre=(0, 48, -12))        # y 32..64, z -132..108
        part("torso_m", "torso", [96, 16, 200], "hide_low", centre=(0, 24, 16))      # y 16..32, z -84..116
        part("torso_c", "torso", [56, 16, 140], "hide_low", centre=(0, 8, 26))       # y 0..16, z -44..96
        for s in (1, -1):
            n = LR(s)
            # bevel blocks along the flanks round the steps into a whale's body
            part(f"flank_{n}", "torso", [24, 24, 240], "hide", centre=M((58, 61, -14), s), rot=(0, 0, 45))
            part(f"flank_low_{n}", "torso", [20, 20, 196], "hide_low", centre=M((46, 31, 14), s), rot=(0, 0, 45))
            part(f"flank_keel_{n}", "torso", [14, 14, 136], "hide_low", centre=M((26, 14, 26), s), rot=(0, 0, 45))
        # the belly rising toward the tail: bevels along the rear underside
        part("rump", "torso", [128, 24, 24], "hide", centre=(0, 46, -128), rot=(45, 0, 0))
        part("rump_low", "torso", [96, 20, 20], "hide_low", centre=(0, 26, -82), rot=(45, 0, 0))
        part("rump_keel", "torso", [56, 16, 16], "hide_low", centre=(0, 12, -42), rot=(45, 0, 0))
        part("tail_bevel", "torso", [112, 16, 16], "hide", centre=(0, 84, -150), rot=(45, 0, 0))
        bone("deck", "body", at=(0, TOP, 20))
        part("throat", "body", [96, 16, 40], "throat", at=(0, 32, 116), centre=(0, 24, 116))   # y 16..32, z 96..136
        # ------------------------------------------------ the head: one huge blunt block, the snout over the jaw
        bone("head", "body", at=(0, 56, 108))
        part("skull", "head", [144, 64, 80], "head", centre=(0, 64, 148))            # y 32..96, z 108..188
        bone("rostrum", "head", rel=(0, 0, 0))
        part("snout", "rostrum", [144, 32, 16], "head", centre=(0, 64, 196))         # y 48..80, z 188..204
        part("brow_bevel", "rostrum", [144, 12, 12], "head", centre=(0, 85, 191), rot=(45, 0, 0))
        part("chin_bevel", "rostrum", [144, 12, 12], "head", centre=(0, 43, 191), rot=(45, 0, 0))
        part("blowhole", "head", [16, 1, 8], "blowhole", at=(16, 80, 196), centre=(16, 80.5, 196))
        bone("spout", "blowhole", at=(16, 81, 196))
        EYE = (72, 46, 126)
        for s in (1, -1):
            bone(f"eye_{LR(s)}", "head", at=M(EYE, s))
        # the long narrow jaw, hinged under the head's back, lined with conical teeth
        bone("jaw", "head", at=(0, 24, 136))
        part("jaw_bone", "jaw", [32, 12, 68], "jaw", centre=(0, 22, 170))           # y 16..28, z 136..204
        part("jaw_tip", "jaw_bone", [24, 8, 8], "jaw", centre=(0, 22, 208))         # y 18..26, z 204..212
        bone("mouth", "jaw", at=(0, 28, 168))
        TEETH = tooth_row(64, 7, 6, 5)
        for s in (1, -1):
            card(f"teeth_{LR(s)}", "jaw", TEETH, "teeth", at=M((14.5, 28, 172), s), offset=(0, 3.5, 0), plane="yz")
        card("teeth_front", "jaw", tooth_row(24, 6, 6, 5), "teeth", at=(0, 26, 212.5), offset=(0, 3, 0),
             plane="xy")
        # ------------------------------------------------ flippers: small paddles behind the head
        for s in (1, -1):
            n = LR(s)
            part(f"fin_{n}", "body", [40, 8, 24], "fin", at=M((66, 34, 88), s), offset=(s * 20, 0, -4),
                 rot=(0, s * -32, s * -26))
            part(f"fin_{n}_tip", f"fin_{n}", [24, 8, 16], "fin", rel=(s * 40, 0, -4), offset=(s * 10, 0, -3),
                 rot=(0, s * -24, 0))
        # ------------------------------------------------ tail: stepping down to a knuckled ridge and broad flukes
        bone("tail_0", "body", at=(0, 64, -148))
        part("stock", "tail_0", [112, 48, 32], "hide", centre=(0, 64, -164))        # y 40..88, z -180..-148
        part("stock_b", "stock", [64, 8, 32], "belly", centre=(0, 36, -164))
        bone("tail_1", "tail_0", at=(0, 64, -180))
        part("peduncle", "tail_1", [80, 32, 40], "hide", centre=(0, 64, -200))      # y 48..80, z -220..-180
        part("dorsal", "tail_1", [24, 10, 32], "hide", centre=(0, 84, -190))
        for k in range(3):
            part(f"knuckle_{k}", "tail_1", [12, 6, 8], "hide", centre=(0, 82, -206 - k * 10 + 12))
        bone("tail_2", "tail_1", at=(0, 64, -220))
        part("tail_stem", "tail_2", [48, 24, 24], "hide", centre=(0, 64, -232))     # y 52..76, z -244..-220
        bone("fluke", "tail_2", at=(0, 64, -244))
        part("fluke_root", "fluke", [48, 8, 24], "fluke", centre=(0, 64, -256))
        for s in (1, -1):
            n = LR(s)
            part(f"fluke_{n}", "fluke", [80, 8, 40], "fluke", at=M((24, 64, -248), s), offset=(s * 40, 0, -14),
                 rot=(0, s * 14, 0))
            part(f"fluke_{n}_tip", f"fluke_{n}", [28, 8, 20], "fluke", rel=(s * 78, 0, -20), offset=(s * 12, 0, -6),
                 rot=(0, s * 22, 0))
        G.update(top=TOP, eye=EYE, head_z=(108, 204), jaw_z=136, throat=(96, 136), flank_y=56, belly_y=24,
                 eye_r=1, scale=1.0, barn=True)
        BARN = [("snout", (40, 64, 204), (0, 0, 1), 5, 22), ("snout", (-30, 56, 204), (0, 0, 1), 4, 16),
                ("skull", (73, 62, 168), (1, 0, 0), 4, 14), ("skull", (-73, 70, 150), (-1, 0, 0), 5, 16),
                ("fin_l", None, None, 3, 8), ("fin_r", None, None, 2, 6), ("fluke_l", None, None, 3, 10),
                ("torso_b", (-65, 44, -70), (-1, 0, 0), 4, 16), ("jaw_bone", (0, 16, 190), (0, -1, 0), 3, 10)]
    else:
        # ------------------------------------------------ the calf: a big round head, a short body
        bone("body", None, at=(0, 20, 0))
        part("torso", "body", [48, 16, 72], "hide", centre=(0, 30, -6))               # y 22..38, z -42..30
        part("torso_b", "torso", [40, 12, 64], "hide", centre=(0, 16, -4))           # y 10..22, z -36..28
        part("torso_m", "torso", [28, 6, 46], "belly", centre=(0, 7, 2))             # y 4..10, z -21..25
        for s in (1, -1):
            n = LR(s)
            part(f"flank_{n}", "torso", [10, 10, 64], "hide", centre=M((19, 22, -6), s), rot=(0, 0, 45))
        part("throat", "body", [32, 6, 14], "throat", at=(0, 10, 32), centre=(0, 7, 32))         # y 4..10, z 25..39
        bone("head", "body", at=(0, 22, 30))
        part("skull", "head", [50, 30, 36], "head", centre=(0, 23, 48))              # y 8..38, z 30..66
        bone("rostrum", "head", rel=(0, 0, 0))
        part("snout", "rostrum", [46, 16, 6], "head", centre=(0, 25, 69))            # y 17..33, z 66..72
        part("brow_bevel", "rostrum", [46, 6, 6], "head", centre=(0, 35, 67), rot=(45, 0, 0))
        part("chin_bevel", "rostrum", [46, 6, 6], "head", centre=(0, 15, 67), rot=(45, 0, 0))
        part("blowhole", "head", [6, 1, 3], "blowhole", at=(6, 33, 69), centre=(6, 33.5, 69))
        bone("spout", "blowhole", at=(6, 34, 69))
        EYE = (25, 19, 40)
        for s in (1, -1):
            bone(f"eye_{LR(s)}", "head", at=M(EYE, s))
        bone("jaw", "head", at=(0, 8, 42))
        part("jaw_bone", "jaw", [12, 4, 30], "jaw", centre=(0, 6, 57))               # y 4..8, z 42..72
        bone("mouth", "jaw", at=(0, 9, 58))
        for s in (1, -1):
            n = LR(s)
            part(f"fin_{n}", "body", [18, 3, 11], "fin", at=M((22, 11, 22), s), offset=(s * 9, 0, -2),
                 rot=(0, s * -30, s * -28))
            part(f"fin_{n}_tip", f"fin_{n}", [9, 3, 7], "fin", rel=(s * 18, 0, -2), offset=(s * 4, 0, -1),
                 rot=(0, s * -24, 0))
        bone("tail_0", "body", at=(0, 26, -42))
        part("stock", "tail_0", [34, 18, 18], "hide", centre=(0, 26, -51))          # z -60..-42
        bone("tail_1", "tail_0", at=(0, 26, -60))
        part("peduncle", "tail_1", [22, 12, 18], "hide", centre=(0, 27, -69))       # z -78..-60
        part("dorsal", "tail_1", [8, 4, 12], "hide", centre=(0, 35, -66))
        bone("tail_2", "tail_1", at=(0, 27, -78))
        part("tail_stem", "tail_2", [14, 8, 10], "hide", centre=(0, 27, -83))       # z -88..-78
        bone("fluke", "tail_2", at=(0, 27, -88))
        part("fluke_root", "fluke", [16, 3, 8], "fluke", centre=(0, 27, -92))
        for s in (1, -1):
            n = LR(s)
            part(f"fluke_{n}", "fluke", [26, 3, 14], "fluke", at=M((8, 27, -89), s), offset=(s * 13, 0, -5),
                 rot=(0, s * 14, 0))
            part(f"fluke_{n}_tip", f"fluke_{n}", [10, 3, 7], "fluke", rel=(s * 25, 0, -7), offset=(s * 4, 0, -2),
                 rot=(0, s * 22, 0))
        G.update(top=38, eye=EYE, head_z=(30, 72), jaw_z=42, throat=(25, 39), flank_y=22, belly_y=8, eye_r=1,
                 scale=1.0 / 3.0, barn=False)
        BARN = []

    # names of the earlier design that are not drawn any more (kept as empty bones for the mod's code)
    keep_names(R, {"skull_b": "skull", "rostrum_b": "rostrum", "lip_up": "head", "splash_guard": "head",
                   "eye_patch_l": "head", "baleen_l": "head", "eye_patch_r": "head", "baleen_r": "head",
                   "jaw_front": "jaw", "jaw_b": "jaw", "chin": "jaw", "chin_barnacles_0": "jaw",
                   "chin_barnacles_1": "jaw", "chin_barnacles_2": "jaw", "fin_l_knob0": "fin_l",
                   "fin_l_knob1": "fin_l", "fin_l_knob2": "fin_l_tip", "fin_l_knob3": "fin_l_tip",
                   "fin_r_knob0": "fin_r", "fin_r_knob1": "fin_r", "fin_r_knob2": "fin_r_tip",
                   "fin_r_knob3": "fin_r_tip", "stock_c": "stock", "peduncle_b": "peduncle", "keel_up": "peduncle",
                   "keel_low": "peduncle", "fluke_l_edge": "fluke_l", "fluke_r_edge": "fluke_r",
                   "torso_c": "torso", "stock_b": "stock", "teeth_l": "jaw", "teeth_r": "jaw", "teeth_front": "jaw",
                   "deck": "body"} if not calf else {})
    return R, G, BARN


def tooth_row(w, h, every, tooth_w):
    """Conical white teeth standing on the bottom row: each `tooth_w` wide at the root, a point at the top."""
    rows = [["."] * w for _ in range(h)]
    for x0 in range(1, w - tooth_w + 1, every):
        for k in range(h):
            half = (tooth_w - 1) * k / (2.0 * (h - 1))
            c = x0 + (tooth_w - 1) / 2.0
            for x in range(x0, x0 + tooth_w):
                if abs(x - c) <= half + 0.01:
                    rows[k][x] = "t" if k < h - 2 else "T"
    return ["".join(r) for r in rows]


# ======================================================================= paint
def paint(R, G, BARN, calf):
    styles = {
        "hide": flat("whale", 3.4 if not calf else 4.0),
        "head": flat("whale", 3.6 if not calf else 4.2),
        "belly": flat("belly", 1.4 if not calf else 2.0),
        "hide_low": flat("whale", 3.2 if not calf else 3.8, {"id": "pale_under", "op": "fill", "ramp": "belly",
                                                              "tone": 1.6, "faces": ["bottom"]},
                         {"id": "pale_low", "op": "band", "axis": "y", "from": -1.01, "to": -0.2, "ramp": "belly",
                          "tone": 1.8, "faces": ["sides"]}),
        "throat": flat("belly", 1.6 if not calf else 2.2),
        "jaw": flat("belly", 2.6, {"id": "gums", "op": "fill", "ramp": "gum", "tone": 1.2, "faces": ["top"]}),
        "fin": flat("whale", 3.0 if not calf else 3.6, {"id": "pale_under", "op": "fill", "ramp": "belly",
                                                         "tone": 1.6, "faces": ["bottom"]}),
        "fluke": flat("whale", 3.0 if not calf else 3.6, {"id": "pale_under", "op": "fill", "ramp": "belly",
                                                           "tone": 1.4, "faces": ["bottom"]}),
        "blowhole": flat("whale", 2.0, grain=0.5),
        "teeth": card_style("tooth", 2, {"t": "tooth:3", "T": "tooth:1"}, light=0.1),
    }
    BELLY = {"id": "pale_low", "op": "band", "axis": "y", "from": -1.01, "to": -0.6, "ramp": "belly", "tone": 2.0,
             "faces": ["sides"]}
    styles["head"]["layers"].append(BELLY)
    k = G["scale"] if not calf else 0.6
    _patch = smooth_field(21, 60 * k)
    _patch_b = smooth_field(5, 34 * k)
    rng = random.Random(7 if not calf else 9)

    def wrinkles(x, y, z, f):
        """Swirls of darker skin and long wavy wrinkle lines where the skin creases."""
        if f == "bottom" or y < G["belly_y"] - 4 * k:
            return "."
        v = _patch(x, y, z) + 0.5 * _patch_b(x, y, z)
        if f == "top":
            a = x + 4 * k * math.sin(z / (13 * k)) + 3 * k * math.sin(z / (31 * k) + 1)
        elif f in ("front", "back"):
            a = y + 3 * k * math.sin(x / (11 * k)) + 2 * k * math.sin(x / (27 * k))
        else:
            a = y + 4 * k * math.sin(z / (14 * k)) + 3 * k * math.sin(z / (33 * k) + 2) + 1.5 * k * math.sin(z / (5 * k))
        if v > 0.15 and (a + 0.5) % (9 * k) < 1.0:
            return "w"
        if v > 1.05:
            return "p"
        if v < -1.0:
            return "P"
        return "."

    # squid-sucker ring scars and long scratches (the adult only: the calf's hide is fresh)
    RINGS = [(rng.uniform(-64, 64), rng.uniform(40, 92), rng.uniform(2.0, 3.6)) for _ in range(5)]
    SCRATCH = [(rng.uniform(-60, 60), rng.uniform(40, 92), rng.uniform(-0.6, 0.6), rng.uniform(10, 30))
               for _ in range(8)]

    def scars(x, y, z, f):
        if calf:
            return "."
        if f == "front":
            u, v = x, y
        elif f in ("left", "right"):
            u, v = (z - 160) * 1.2, y
        else:
            return "."
        for su, sv, rad in RINGS:
            d = math.hypot(u - su, v - sv)
            if rad - 0.6 < d < rad + 0.4:
                return "c"
        for su, sv, slope, ln in SCRATCH:
            du = u - su
            if 0 <= du <= ln and abs(v - (sv + slope * du)) < 0.5:
                return "c" if du < ln * 0.8 else "C"
        return "."

    def body_scars(x, y, z, f):
        """A few long pale scratches down the flanks."""
        if calf or f not in ("left", "right"):
            return "."
        for k0, (zz, yy, sl) in enumerate(((-40, 60, 0.35), (10, 74, -0.25), (-100, 70, 0.2), (60, 50, 0.3))):
            if 0 <= z - zz <= 40 and abs(y - (yy + sl * (z - zz))) < 0.5:
                return "c"
        return "."

    def mouth_line(x, y, z, f):
        """The head's underside over the jaw: a gum-dark groove where the teeth sit, the mouth line running back."""
        if f == "bottom" and abs(x) < 18 * (1 if not calf else 0.5) and z > G["jaw_z"] - 6 * k:
            return "g"
        if f in ("left", "right") and y < (34 if not calf else 10) and z > G["jaw_z"] - 10 * k:
            return "d"
        return "."

    def throat_grooves(x, y, z, f):
        """Pale throat grooves running fore and aft under the head and throat, a dark line beside each."""
        if f == "bottom" or (f in ("left", "right", "front") and y < G["belly_y"] + 8 * k):
            m = (abs(x) + 1) % (6 if not calf else 4)
            if m < 1:
                return "q"
            if m < 2:
                return "Q"
        return "."

    def blow(x, y, z, f):
        """The blowhole: an S-shaped dark slit on top."""
        if f != "top":
            return "."
        cx, cz, half = (16, 196, 5) if not calf else (6, 69, 2.5)
        u, v = x - cx, z - cz
        return "k" if abs(v - (1.5 if not calf else 0.6) * math.sin(u * (0.6 if not calf else 1.2))) < 0.8 \
            and abs(u) < half else "."

    ex, ey, ez = G["eye"]
    EYE = side_eye(ey + (1 if not calf else 1.5), ez + (1 if not calf else 1.5), w=2 if not calf else 3,
                   h=2 if not calf else 3, glint=True, brow="heavy" if not calf else None, gap=1)

    def eye_socket(x, y, z, f):
        """A pale ring of skin round the small eye, so it reads from far off; wrinkles fanning back from it."""
        if f not in ("left", "right"):
            return "."
        d = max(abs(z - ez), abs(y - ey))
        if d < (3 if not calf else 2.6):
            return "e"
        if not calf and 3 <= d < 6 and (z - ez) < 0 and int(y - ey + 0.5) % 2 == 0 and abs(y - ey) < 4:
            return "w"
        return "."

    def freckles(x, y, z, f):
        """The fantasy: two lines of faintly glowing freckles along each flank."""
        if f not in ("left", "right"):
            return "."
        rows = ((66, 5, 0.0), (52, 4, 1.7)) if not calf else ((27, 1.5, 0.0), (21, 1.2, 1.7))
        sp, per = (12, 40) if not calf else (6, 14)
        for row, (y0, amp, ph) in enumerate(rows):
            yy = y0 + amp * math.sin(z / per + ph)
            zz = (z + row * sp / 2) % sp
            if abs(y - yy) < 1.5 and zz < 3:
                return "G" if abs(y - yy) < 1.0 and 0.5 < zz < 2.5 else "H"
        return "."

    KEY = {"w": "whale:1", "p": "whale:2", "P": "whale:5", "c": "scarp:2", "C": "scarp:0", "e": "belly:1",
           "g": "gum:0", "d": "whale:1", "k": "ink:0", "h": "glint:1", "b": "ink:2", "l": "whale:1",
           "q": "belly:4", "Q": "belly:0", "G": "whaleglow:3", "H": "whaleglow:1",
           "B": "barn:3", "o": "barn:1", "O": "barn:4"}
    for pid in ("torso", "torso_b", "stock", "peduncle", "dorsal", "tail_stem", "flank_l", "flank_r"):
        if any(p["id"] == pid for p in R.P):
            marks(R, pid, combine(freckles, body_scars, wrinkles) if pid in ("torso", "torso_b", "flank_l",
                                                                              "flank_r") else wrinkles, KEY)
    marks(R, "skull", combine(EYE, eye_socket, mouth_line, scars, wrinkles), KEY)
    marks(R, "snout", combine(scars, wrinkles), KEY)
    for pid in ("brow_bevel", "chin_bevel"):
        marks(R, pid, wrinkles, KEY)
    marks(R, "blowhole", blow, KEY)
    for pid in ("throat", "torso_m"):
        marks(R, pid, throat_grooves, KEY)
    for pid in [p["id"] for p in R.P if p["id"].startswith("knuckle")]:
        marks(R, pid, wrinkles, KEY)

    # barnacle crusts: clusters of chalky rings, each a dark pit in a pale ring, on a dark crust
    for pid, cen, nrm, count, rad in BARN:
        rr = random.Random(sum(map(ord, pid)) + int(rad))
        if cen is None:                       # anywhere on the part's top
            Rw, at = R.F[pid]
            cen = at
        cen = np.array(cen, float)
        pits = [(cen + np.array((rr.uniform(-rad, rad), rr.uniform(-rad, rad), rr.uniform(-rad, rad))),
                 rr.uniform(1.2, 2.6)) for _ in range(count * 4)]

        def crust(x, y, z, f, pits=pits, cen=cen, rad=rad):
            ax = (2, 1) if f in ("left", "right") else ((0, 1) if f in ("front", "back") else (0, 2))
            p = (x, y, z)
            if math.hypot(p[ax[0]] - cen[ax[0]], p[ax[1]] - cen[ax[1]]) > rad:
                return "."
            for c0, r0 in pits:
                d = math.hypot(p[ax[0]] - c0[ax[0]], p[ax[1]] - c0[ax[1]])
                if d < r0 * 0.4:
                    return "o"
                if d < r0:
                    return "O" if d < r0 * 0.7 else "B"
            return "."
        marks(R, pid, crust, KEY)
    return styles


# ======================================================================= animation
def animate(calf):
    REST = {}
    TAIL = ["tail_0", "tail_1", "tail_2", "fluke"]
    u = 1.0 if not calf else 0.35

    def stroke(L, amp=1.0, cycles=1, phase=0.0):
        """The fluke beats up and down; the stroke travels back down the tail (overlap and follow-through), the body
        counter-pitches a touch."""
        return [wave(TAIL, "x", 7 * amp, cycles, lag=0.14, growth=1.4, phase=phase),
                osc("body", "x", -1.2 * amp, cycles, phase + 0.1), osc("head", "x", 0.8 * amp, cycles, phase + 0.2),
                osc("body", None, [0, 1.2 * amp * u, 0], cycles, phase + 0.35, ch="position")]

    A = {}
    # swim: slow, majestic fluke strokes (the calf's quicker), the flippers steering, a gentle roll
    L = 4.0 if not calf else 2.4
    A["swim"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True,
                         extra=stroke(L, 1.0 if not calf else 1.6, 1) + [
        osc("fin_l", "z", -6, 1, 0.2), osc("fin_r", "z", 6, 1, 0.2), osc("fin_l", "y", 4, 1, 0.45),
        osc("fin_r", "y", -4, 1, 0.45), osc("body", "z", 1.0, 1, 0.5), osc("fluke_l", "x", 4, 1, 0.3),
        osc("fluke_r", "x", 4, 1, 0.3)])
    # idle: hanging in the water: a lazy fluke drift, the flippers sculling slowly, the jaw shifting
    L = 6.0
    A["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=stroke(L, 0.35, 1) + [
        osc("fin_l", "x", 6, 1, 0.0), osc("fin_r", "x", 6, 1, 0.5), osc("fin_l_tip", "z", -5, 1, 0.15),
        osc("fin_r_tip", "z", 5, 1, 0.65), osc("jaw", "x", 1.5, 2, 0.3, bias=0.8), osc("body", "z", 0.8, 1, 0.1)])
    # breathe: it rises, the blowhole flares open (the spout: 0.55-1.0 s), the back arches, it settles again
    OPEN_HOLE = add(sc("blowhole", 0.5, 0, 0.6), pos("body", 0, 4.0 * u, 0), r("body", -2), r("tail_0", 3),
                    r("fluke", 6))
    A["breathe"] = timeline(2.0, [(0.0, REST, None),
                                  (0.45, add(pos("body", 0, 3.5 * u, 0), r("body", -1.5)), "ease"),
                                  (0.55, OPEN_HOLE, "out"), (1.0, OPEN_HOLE, "ease"),
                                  (1.25, add(sc("blowhole", -0.15, 0, -0.15), pos("body", 0, 2.0 * u, 0)), "ease"),
                                  (2.0, REST, "ease")],
                            extra=[shake("blowhole", 0.5, 1.0, [0.08, 0, 0.08], freq=12, ch="scale")])
    # mouth_open: the narrow jaw drops wide, the throat sags a little (ends open: the game holds the last frame)
    OPEN = add(r("jaw", 38), sc("throat", 0.0, 0.25, 0.0), r("head", -3), r("fin_l", 0, 0, 6), r("fin_r", 0, 0, -6))
    A["mouth_open"] = timeline(1.0, [(0.0, REST, None), (0.15, add(r("jaw", -2), r("head", 1)), "ease"),
                                     (0.75, add(OPEN, r("jaw", 3)), "out"), (1.0, OPEN, "ease")])
    # mouth_close: from open, the jaw swings up and shuts with a small bounce
    A["mouth_close"] = timeline(0.5, [(0.0, OPEN, None), (0.3, add(r("jaw", -3), r("head", 1.5)), "in"),
                                      (0.4, r("jaw", 1.5), "ease"), (0.5, REST, "ease")])
    # lunge: a big fluke drive, the jaw gapes enormously, the throat swells with the gulp, the jaw slams shut
    DRIVE = add(r("tail_0", -6), r("tail_1", -8), r("fluke", -16), pos("body", 0, 0, -6.0 * u), r("body", 2))
    GAPE = add(r("jaw", 60), r("head", -6), sc("throat", 0.0, 0.5, 0.0), pos("body", 0, 1.0 * u, 18.0 * u),
               r("body", -3), r("tail_0", 5), r("tail_1", 8), r("fluke", 14), r("fin_l", 0, 10, 20),
               r("fin_r", 0, -10, -20))
    GULP = add(r("jaw", 0), sc("throat", 0.0, 0.7, 0.0), pos("body", 0, 0.5 * u, 22.0 * u), r("body", 2))
    A["lunge"] = timeline(1.5, [(0.0, REST, None), (0.3, DRIVE, "ease"), (0.7, GAPE, "out"), (0.85, GAPE, "ease"),
                                (1.05, GULP, "in"), (1.5, REST, "ease")],
                          extra=[ring("fluke", 0.7, 10, freq=3, decay=3, axis=0, end=1.5)])
    # shake: violent rolls side to side, the head wrenching, the tail thrashing and the fins flailing
    A["shake"] = timeline(2.0, [(0.0, REST, None), (2.0, REST, None)], extra=[
        shake("body", 0.05, 1.9, 22, freq=2.6, axis=2), shake("body", 0.1, 1.8, 6, freq=3.4, axis=1),
        shake("head", 0.15, 1.8, 8, freq=3.4, axis=1, phase=-1.0),
        shake("tail_0", 0.1, 1.9, 10, freq=3.0, axis=1), shake("tail_1", 0.15, 1.95, 14, freq=3.0, axis=1),
        shake("fluke", 0.2, 1.95, 16, freq=3.0, axis=0),
        shake("fin_l", 0.1, 1.9, 24, freq=3.0, axis=2), shake("fin_r", 0.1, 1.9, -24, freq=3.0, axis=2),
        shake("jaw", 0.3, 1.6, 8, freq=4.0, axis=0),
        shake("body", 0.05, 1.9, [0, 3.0 * u, 0], freq=5.2, ch="position")])
    # sing: gentle and expressive: the head lifts and lowers through each phrase, the flippers sweep like arms, the
    # jaw parts and the throat swells with every note, the fluke curls slowly, the whole body rolls a little
    L = 8.0
    A["sing"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=stroke(L, 0.3, 1, 0.2) + [
        osc("body", "x", -3.0, 1, 0.0), osc("head", "x", -2.5, 2, 0.1), osc("body", "z", 2.5, 1, 0.25),
        osc("fin_l", "z", -16, 2, 0.0), osc("fin_r", "z", 16, 2, 0.0), osc("fin_l", "y", 10, 1, 0.2),
        osc("fin_r", "y", -10, 1, 0.2), osc("fin_l_tip", "z", -10, 2, 0.1), osc("fin_r_tip", "z", 10, 2, 0.1),
        keys("jaw", "x", [[0, 0], [0.8, 0], [1.4, 9], [2.2, 9], [2.8, 1], [4.0, 0], [4.6, 12], [5.6, 12], [6.4, 2],
                          [7.2, 0], [8.0, 0]]),
        keys("throat", None, [[0, [0, 0, 0]], [0.8, [0, 0, 0]], [1.4, [0, 0.2, 0]], [2.2, [0, 0.22, 0]],
                              [2.8, [0, 0.03, 0]], [4.0, [0, 0, 0]], [4.6, [0, 0.28, 0]],
                              [5.6, [0, 0.3, 0]], [6.4, [0, 0.05, 0]], [7.2, [0, 0, 0]], [8.0, [0, 0, 0]]],
             ch="scale"),
        osc("fluke_l", "x", 6, 2, 0.3), osc("fluke_r", "x", 6, 2, 0.3)])
    for clip in A.values():
        clip["grounded"] = False
    return A


def make(calf, variant="slate"):
    R, G, BARN = build(calf)
    styles = paint(R, G, BARN, calf)
    name = "Whale Calf" if calf else "Whale"
    vname = "" if variant == "slate" else f" ({variant})"
    spec = {
        "name": name + vname,
        "description": ("The Winterworks whale calf: a baby sperm whale of big blocks: a big round head, a short body, "
                        "a stubby toothless jaw, soft flippers and flukes, a fresh unscarred hide with faintly glowing "
                        "freckles."
                        if calf else
                        "The Winterworks whale: a massive sperm whale of big blocks, a little fantasy: a huge blunt head "
                        "(a flat 9 x 21 block deck runs over the head and back), a long narrow toothed jaw, an S-shaped "
                        "blowhole, throat grooves, wrinkled skin with squid-sucker scars and barnacle crusts, paddle "
                        "flippers, a knuckled tail ridge and broad notched flukes, and faintly glowing freckles along "
                        "the flanks.")
                       + f" Colour variant: {variant}. Minecraft pixel units at density 1.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": DENSITY,
        "grounded": False,
        "budget": {"tris": 700 if not calf else 500, "colors": 48},
        "light": dict(LIGHT, ao_height=30.0 if not calf else 10.0),
        "minecraft": {"fps": 12, "glow_ramps": ["whaleglow"]},
        "render": {"background": "#1a4a63", "hero": [36, 9], "shadow": 0.4},
        "palette": {"ramps": ramp_set(variant)},
        "styles": styles,
        "parts": R.P,
        "animations": animate(calf),
    }
    return spec


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples")
    dump(make(False), os.path.join(out_dir, "whale.json"))
    dump(make(True), os.path.join(out_dir, "whale_calf.json"))
    vdir = os.path.join(out_dir, "variants")
    os.makedirs(vdir, exist_ok=True)
    for v in VARIANTS:
        for calf in (False, True):
            path = os.path.join(vdir, f"whale{'_calf' if calf else ''}_{v}.json")
            with open(path, "w") as fh:
                json.dump(make(calf, v), fh, indent=1)
    print("variants:", ", ".join(VARIANTS))
