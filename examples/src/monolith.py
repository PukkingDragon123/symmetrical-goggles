"""Builds examples/monolith.json: the Monolith, the Winterworks "Living End" boss (mods/winterworks/docs/END_UPDATE.md
section 11).

    python examples/src/monolith.py examples/monolith.json

Exported into the mod with a fixed hash seed (PYTHONHASHSEED=0):

    python -m lowpix mc export examples/monolith.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith

A temple statue 16 blocks tall, majestic rather than monstrous, in glassy obsidian with gold and meteorite, painted at
density 2 like the first Monolith (glassy facets, fractures with lit lips, worn edges, glints; monolith_kit.py). Its
masses (the boxes of its collision, which the statue fills) are, from the floor: a stepped plinth (a gilded meteorite
step, a rune band, diamond corner stones bearing caged End crystals, a fallen meteorite chunk as the first step); a
serene Medusa, her robe falling in deep folds (gilded neckline, a belt of gold and crystal, a hem band), her shoulders
and sleeved arms cradling a caged End crystal before her breast, her calm face (closed eyes glowing softly, arched
brows, a carved nose, full lips) framed by carved hair and a gold fillet, serpent locks curling to her shoulders; a
gilded ring round her neck on which ten atlantes stand with their backs to her, heads bowed and arms raised, bearing
the crown on their hands; the crown (the eye stone and the cap), framed by gilded pilasters, with rune columns, a
diadem of runes, caged crystals at its corners and its four gem eyes; and four regal cobras (her hair rising through
the crown) round a great caged End crystal. No sawtooth, zigzag or rows of teeth anywhere.

The crown has an eye on every side (the front one the jewel above her brow, the others medallions): a glowing gem orb
(a cluster of rotated boxes with a clean glowing iris card, a simple dark slit and a highlight) in a ringed socket of
carved, gold-trimmed stone, with an upper and a lower lid that close on it, under a calm brow. The game turns each orb in
its socket to track its prey (yaw and pitch, clamped), darts them about when idle and closes the lids to blink, rest and
sleep; it turns the cobras towards its prey and the rings of shards and runes and the crystals' cages at its own pace.

Units are Minecraft pixels (16 per block), density 2. The pole is centred on x = z = 0 with its foot on y = 0. lowpix
axes: Y up, faces +Z, "left" is +X. In the game it never turns, so eye_0 looks south (+Z), eye_1 east (+X), eye_2
north (-Z), eye_3 west (-X), and the masses are the boxes of its collision (Monolith.MASSES): base [-40, 40] x [0, 32]
x [-40, 40], step [40, 58] x [0, 16] x [12, 32], lower [-36, 28] x [32, 104] x [-28, 36], middle [-28, 36] x [104, 152]
x [-36, 28], head [-40, 40] x [152, 216] x [-40, 40], cap [-28, 28] x [216, 248] x [-28, 28].

Contract (END_UPDATE.md section 11, which lists every bone). The game addresses: body; eye_k (turned), lid_k_u and
lid_k_d (moved to close), iris_k; snake_0..3 (turned); shards, halo, runes_0, runes_1 and endcrystal_0..9 with
endcrystal_0_outer (turned at the game's pace); scar_0..5 (shown by phase); parts named atlas_* (their own glow pulse).
Clips: idle (6 s loop: the serpents sway, the lids blink), sleep (4 s loop: lids shut, serpents sunk, runes gone), wake
(2.0 s), stare_0..stare_3 (1.0 s loops, overlays on idle: that eye's lids open wide, its brows bear down), strike (1.2 s
overlay: the serpents rear back and lunge, jaws wide; the game plays it as an eye locks on and as a hand erupts),
shudder (0.8 s overlay), summon (2.0 s overlay), death (4.0 s, alone: the serpents go limp, the stack breaks up and
falls). Glow: irises, rune cards, scars, crystal hearts and every crying-obsidian, eye, magma and crystal texel. Draw it
with a cutout render type (entityCutoutNoCull): the irises, runes, scars and crystal cages are alpha-cut.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, jitter, osc, shake, spin, timeline, wave  # noqa: E402
from hex_kit import keys as _keys  # noqa: E402
from monolith_kit import (CRACK_KEY, FLAT_RIM, FRAME_KEY, GEM_IRIS_KEY, GLOW_RAMPS, GLYPH_KEY, INLAY_KEY,  # noqa: E402
                          PALETTE, RUNE_KEY, SHADE_LOW, SOCKET_KEY, fissure, frame_art, gem_iris, glyph_card,
                          groove_row, inlay_band, meteorite, obsidian, rune_column, rune_row, scale_art, snake_eye,
                          socket_art)

D = 2
R = Rig(density=D, bone_style="pivot")
part, bone, card = R.part, R.bone, R.card


def keys(part_, axis, ks, ease="ease", ch=None):
    return _keys(part_, axis, ks, ease=ease, ch=ch)


def st(face, at, art, key):
    return {"face": face, "at": list(at) if not isinstance(at, str) else at, "art": art, "key": key}


# ======================================================================= the masses (lowpix px; collision boxes too)
MASSES = {   # name: (x0, x1, y0, y1, z0, z1)
    "base": (-40, 40, 0, 32, -40, 40),
    "step": (40, 58, 0, 16, 12, 32),
    "lower": (-36, 28, 32, 104, -28, 36),
    "middle": (-28, 36, 104, 152, -36, 28),
    "head": (-40, 40, 152, 216, -40, 40),
    "cap": (-28, 28, 216, 248, -28, 28),
}
TURN = {"base": (0, 0, 0), "step": (-3, 8, 4), "lower": (0, 0, 0), "middle": (0, 0, 0), "head": (0, 0, 0),
        "cap": (0, 0, 0)}
EYE_Y = 184.0           # the eyes' centre height
EW, EH = 42, 20         # an eye card (px)
IRIS = 18               # the iris card (px)
HEAD_HALF = 40.0
# eye k: (outward normal x, z) and the card's y rotation
EYE_DIRS = [((0, 1), 0), ((1, 0), 90), ((0, -1), 180), ((-1, 0), -90)]
SIDES = ("front", "left", "back", "right")


def dims(size, face):
    w, h, d = (int(round(v * D)) for v in size)
    return {"front": (w, h), "back": (w, h), "left": (d, h), "right": (d, h), "top": (w, d), "bottom": (w, d)}[face]


# ======================================================================= carvings (stamps, texel coordinates)
def base_stamps(size):
    out = []
    for k, f in enumerate(SIDES):
        W, H = dims(size, f)
        band = rune_row(8, seed=11 + k, scale=2, gap=4)                # 18 rows
        bw = len(band[0])
        out.append(st(f, (0, 10), groove_row(W, 2), {"k": "obsidian:0", "L": "obsidian:6"}))
        out.append(st(f, ((W - bw) // 2, 14), band, RUNE_KEY))
        out.append(st(f, (0, 34), groove_row(W, 2), {"k": "obsidian:0", "L": "obsidian:6"}))
        r = random.Random(70 + k)
        for j in range(2):                                              # crying roots creeping up from the floor
            x = r.randrange(8, W - 30)
            out.append(st(f, (x, H - 26), fissure(22, 26, seed=90 + k * 7 + j, x0=11, branches=2, width=2, hot=5,
                                                  rise=True), CRACK_KEY))
    return out


def lower_stamps(size):
    """Her robe: a gilded neckline, a belt of gold and crystal under her breast, a hem band at the foot."""
    out = []
    for k, f in enumerate(SIDES):
        W, H = dims(size, f)
        out.append(st(f, (0, 0), inlay_band(W), INLAY_KEY))
        out.append(st(f, (0, 70), inlay_band(W), INLAY_KEY))
        out.append(st(f, (0, H - 8), inlay_band(W)[:5], INLAY_KEY))
    return out


def middle_stamps(size):
    """Her head: a gold fillet round her hair."""
    out = []
    for k, f in enumerate(SIDES):
        W, H = dims(size, f)
        out.append(st(f, (0, 6), ["G" * W, "Y" * W, "k" * W], INLAY_KEY))
    return out


def head_stamps(size):
    out = []
    W, H = dims(size, "front")
    ey = int(round((216 - EYE_Y) * D))                     # the eyes' centre row
    sw, sh = EW * D + 24, EH * D + 26
    for k, f in enumerate(SIDES):
        out.append(st(f, ((W - sw) // 2, ey - sh // 2 - 2), socket_art(sw, sh), SOCKET_KEY))
        g = scale_art(rune_row(1, seed=k * 5 + 1, scale=1, gap=0), 2)   # a glowing rune over the brow
        out.append(st(f, ((W - len(g[0])) // 2, 2), g, RUNE_KEY))
        for x in (16, W - 25):                             # rune columns down the stone either side of the eye
            out.append(st(f, (x, 34), rune_column(4, seed=40 + k * 2 + x, scale=1), RUNE_KEY))
        out.append(st(f, (0, H - 12), inlay_band(W), INLAY_KEY))
    return out


def cap_stamps(size):
    out = []
    for k, f in enumerate(SIDES):
        W, H = dims(size, f)
        out.append(st(f, (0, 14), inlay_band(W, runes=9, seed=60 + k), INLAY_KEY))   # the diadem: runes between lines
    return out


STAMPS = {"base": base_stamps, "lower": lower_stamps, "middle": middle_stamps, "head": head_stamps,
          "cap": cap_stamps}
TONE = {"base": 2.8, "step": 3.4, "lower": 3.2, "middle": 3.4, "head": 3.2, "cap": 3.1}
# her robe falls in deep vertical folds; her hair flows down in carved strands
FOLDS = {"id": "folds", "op": "stripes", "axis": [1, 0, 1], "period": 7, "width": 0.38, "shift": -1.1, "wobble": 0.15,
         "faces": ["sides"], "bevel": {"shadow": 1, "highlight": 1, "shadow_shift": -0.8, "highlight_shift": 1.4}}
HAIR = {"id": "hair", "op": "stripes", "axis": [1, 0, 1], "period": 3.5, "width": 0.3, "shift": -1.0, "wobble": 0.35,
        "faces": ["sides"], "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.4}}
styles = {"pivot": {"ramp": "obsidian"}}
bone("body", None, at=(0, 0, 0))
for nm, (x0, x1, y0, y1, z0, z1) in MASSES.items():
    size = [x1 - x0, y1 - y0, z1 - z0]
    stamps = STAMPS[nm](size) if nm in STAMPS else None
    if nm == "step":                        # the fallen chunk is scorched meteorite
        styles[nm] = meteorite(TONE[nm], extra=[SHADE_LOW], stamps=stamps)
    elif nm == "lower":                     # her robe
        styles[nm] = obsidian(TONE[nm], extra=[FOLDS, SHADE_LOW], stamps=stamps, seams=False)
    elif nm == "middle":                    # her head: hair all round her face
        styles[nm] = obsidian(TONE[nm], extra=[HAIR], stamps=stamps, seams=False)
    else:
        styles[nm] = obsidian(TONE[nm], extra=[SHADE_LOW], stamps=stamps)
    kw = {"hide": ["bottom"]} if nm in ("base", "lower", "cap") else {}
    part(nm, "body", size, nm, centre=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), rot=TURN[nm], **kw)

# ======================================================================= stone details: corners, collars, meteorites
styles["stone"] = obsidian(3.2, extra=[SHADE_LOW])
styles["stone_dark"] = obsidian(2.6, extra=[SHADE_LOW], seams=False)
styles["glassy"] = obsidian(4.0, extra=[{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.0}], seams=False,
                            brush={"flow": "y"})
styles["glassy_tip"] = {"ramp": "obsidian", "tone": 5.6, "rim": {"light": 1, "dark": 1, "light_shift": 2.0,
                                                                 "dark_shift": -1.2, "outline": "dark"},
                        "brush": {"off": True},
                        "layers": [{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.4},
                                   {"id": "core", "op": "band", "axis": "y", "from": 0.55, "to": 1.01, "ramp": "crying",
                                    "tone": 4.0}]}
styles["veined"] = obsidian(3.2, extra=[{"id": "vein", "op": "cracks", "scale": 3.0, "width": 0.05,
                                         "threshold": 0.35, "ramp": "crying", "tone": 4.2, "seed": 2}])
styles["meteor"] = meteorite(3.8, small=True)
styles["meteor_tip"] = {"ramp": "molten", "tone": 2.0, "light": 0.3, "rim": {"light": 1, "dark": 0, "light_shift": 1.2},
                        "brush": {"off": True},
                        "layers": [{"id": "hot", "op": "gradient", "axis": "y", "amount": 2.4},
                                   {"id": "root", "op": "band", "axis": "y", "from": -1.01, "to": -0.4, "ramp": "meteor",
                                    "tone": 3.0}]}
# the footing's corner stones: diamonds half sunk at each corner (each carries a caged End crystal)
for k, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
    part(f"corner_{k}", "base", [15, 26, 15], "stone", centre=(sx * 39, 13, sz * 39), rot=(0, 45, 0))
# the plinth steps out at its foot: a meteorite step trimmed in gold
styles["plinth_step"] = meteorite(3.4, stamps=[st(f, (0, 0), ["G" * 176, "Y" * 176], INLAY_KEY)
                                               for f in ("front", "back", "left", "right")])
part("plinth_step", "base", [88, 6, 88], "plinth_step", centre=(0, 3, 0))
# the ring the crown-bearers stand on, round her neck: gilded, a crystal line round it
styles["stylobate"] = obsidian(3.0, seams=False, stamps=[st(f, (0, 0), ["G" * 208, "Y" * 208, "k" * 208, "6" * 208,
                                                                         "k" * 208, "Y" * 208, "G" * 208, "L" * 208][:12],
                                                          INLAY_KEY) for f in ("front", "back", "left", "right")])
part("stylobate", "lower", [104, 6, 104], "stylobate", centre=(0, 102, 0))
# the eye stone's corners: gilded pilasters framing each face
styles["pilaster"] = obsidian(3.4, seams=False, extra=[SHADE_LOW], stamps=[
    st(f, (0, 0), ["G" * 20, "Y" * 20, "k" * 20], INLAY_KEY) for f in ("front", "back", "left", "right")] + [
    st(f, "bottom-left", ["k" * 20, "Y" * 20, "G" * 20], INLAY_KEY) for f in ("front", "back", "left", "right")])
for k, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
    part(f"pillar_{k}", "head", [10, 52, 10], "pilaster", centre=(sx * 39.5, 185, sz * 39.5), rot=(0, 45, 0))

# ======================================================================= the End crystals: glowing hearts in cages
styles["crystal"] = {"ramp": "crystal", "tone": 4.2, "light": 0.8, "rim": {"light": 1, "dark": 1, "light_shift": 1.4,
                                                                        "dark_shift": -1.2},
                     "brush": {"off": True},
                     "layers": [{"id": "facet", "op": "patches", "scale": 2.0, "threshold": 0.5, "shift": 1.0,
                                 "bevel": {"shadow": 1, "highlight": 1}},
                                {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0,
                                 "density": 0.6, "shift": 2.0, "ramps": ["crystal"]}]}
for n in (12, 14, 22, 28):            # a cage n px across: its frame stamped on every face, the middle punched out
    styles[f"cage{n}"] = {"ramp": "obsidian", "tone": 3, "light": 0.4, "rim": FLAT_RIM, "brush": {"off": True},
                          "stamps": [{"faces": ["all"], "at": "top-left", "art": frame_art(n * D, 4 if n >= 20 else 3),
                                      "key": FRAME_KEY}]}
styles["plinth"] = obsidian(3.6, seams=False, stamps=[st(f, (0, 0), groove_row(40, 2), {"k": "obsidian:0", "L": "crying:4"})
                                                      for f in ("front", "back", "left", "right")])
# (where, parent, core px, cage px, outer cage px or 0)
CRYSTALS = [((0, 286, 0), "cap", 14, 22, 28)]
CRYSTALS += [((sx * 39, 36, sz * 39), "base", 6, 12, 0) for sx, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
CRYSTALS += [((0, 66, 45), "lower", 8, 14, 0)]                        # cradled in her hands
CRYSTALS += [((sx * 35, 226, sz * 35), "head", 6, 12, 0) for sx, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
part("plinth", "cap", [20, 6, 20], "plinth", centre=(0, 251, 0), rot=(0, 45, 0))
part("plinth_post", "plinth", [10, 14, 10], "stone", centre=(0, 261, 0), rot=(0, 45, 0))
for k, (at, parent, core, cage, outer) in enumerate(CRYSTALS):
    cid = f"endcrystal_{k}"
    bone(cid, parent, at=at)
    part(cid + "_core", cid, [core, core, core], "crystal", rel=(0, 0, 0), rot=(45, 0, 35))
    part(cid + "_cage", cid, [cage, cage, cage], f"cage{cage}", rel=(0, 0, 0), rot=(35, 0, 45))
    if outer:
        bone(cid + "_outer", parent, at=at)
        part(cid + "_cage2", cid + "_outer", [outer, outer, outer], f"cage{outer}", rel=(0, 0, 0), rot=(0, 45, 35))
SPIN = [f"endcrystal_{k}" for k in range(len(CRYSTALS))] + ["endcrystal_0_outer"]

# ======================================================================= the eyes: gem orbs in carved sockets
EYE_Z = 2.0           # the orb's centre, out from the face (its front at EYE_Z + 11)
GEM_LAYERS = [{"id": "round", "op": "gradient", "axis": "z", "amount": 1.6},
              {"id": "facet", "op": "patches", "scale": 3.0, "threshold": 0.55, "shift": 0.6,
               "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.2}},
              {"id": "polish", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0, "density": 0.5,
               "shift": 1.6, "ramps": ["eye"]}]
styles["gem"] = {"ramp": "eye", "tone": 1.4, "light": 0.9, "rim": {"light": 1, "dark": 1, "light_shift": 1.2,
                                                                   "dark_shift": -0.8},
                 "brush": {"off": True}, "layers": GEM_LAYERS}
styles["iris"] = {"ramp": "eye", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True}, "art_key": GEM_IRIS_KEY}
GILT = {"G": "gold:5", "g": "gold:3", "k": "obsidian:0", "M": "obsidian:7", "m": "obsidian:6", "6": "crying:6"}
styles["lid_u"] = obsidian(3.6, seams=False, stamps=[
    st("front", "bottom-left", ["m" * 60, "M" * 60, "g" * 60, "G" * 60], GILT),
    st("bottom", "top-left", ["G" * 60] + ["k" * 60] * 29, GILT)])
styles["lid_d"] = obsidian(3.4, seams=False, stamps=[
    st("front", "top-left", ["G" * 56, "g" * 56, "M" * 56], GILT),
    st("top", "top-left", ["k" * 56] * 26 + ["g" * 56, "G" * 56], GILT)])
styles["cheek"] = obsidian(3.4, seams=False, stamps=[st("front", "top-left", ["G" * 16, "g" * 16], GILT)])
styles["brow"] = obsidian(3.8, seams=False, stamps=[
    st("front", "bottom-left", ["G" * 48, "g" * 48], GILT),
    st("bottom", "top-left", ["6" * 48, "k" * 48] + ["k" * 48] * 16, GILT)])
EYEBALL = [("ball", [22, 14, 14], (0, 0, 0)), ("ball_v", [14, 22, 14], (0, 0, 0)), ("ball_f", [14, 14, 22], (0, 0, 0)),
           ("ball_y", [14, 18, 14], (0, 45, 0)), ("ball_x", [18, 14, 14], (45, 0, 0))]
for k, ((nx, nz), ry) in enumerate(EYE_DIRS):
    bone(f"face_{k}", "head", at=(nx * HEAD_HALF, EYE_Y, nz * HEAD_HALF), rot=(0, ry, 0))
    bone(f"eye_{k}", f"face_{k}", rel=(0, 0, EYE_Z))
    for nm, size, rot in EYEBALL:
        part(f"eye_{k}_{nm}", f"eye_{k}", size, "gem", rel=(0, 0, 0), rot=rot)
    card(f"iris_{k}", f"eye_{k}", gem_iris(26), "iris", rel=(0, 0, 11.2))
    # the socket: a carved upper lid and lower lid trimmed in gold, cheek stones either side, a level brow above
    part(f"lid_{k}_u", f"face_{k}", [30, 10, 15], "lid_u", rel=(0, 12, 7.5))
    part(f"lid_{k}_d", f"face_{k}", [28, 8, 14], "lid_d", rel=(0, -12, 7))
    for j, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):   # corner stones round the socket into a ring
        part(f"rim_{k}_{j}", f"face_{k}", [8, 8, 13.5], "cheek", rel=(sx * 13.0, sy * 7.5, 6.75), rot=(0, 0, 45))
    for sgn, side in ((1, "l"), (-1, "r")):
        part(f"cheek_{k}_{side}", f"face_{k}", [8, 26, 13], "cheek", rel=(sgn * 17.5, 0, 6.5))
        part(f"brow_{k}_{side}", f"face_{k}", [24, 6, 9], "brow", rel=(sgn * 12, 21, 7.0), rot=(-4, 0, sgn * 3))

# ======================================================================= the serpents: a crown of cobras, two coils
styles["scales"] = obsidian(3.6, seams=False, brush={"off": True}, extra=[
    {"id": "scales", "op": "scales", "along": "z", "size": [3.5, 2.8], "shape": "round", "gap": 0.25, "highlight": 0.8,
     "shadow": -1.0, "jitter": 0.08},
    {"id": "belly", "op": "band", "axis": "y", "from": -1.01, "to": -0.45, "shift": 1.2},
    {"id": "plates", "op": "stripes", "axis": "z", "period": 3.0, "width": 0.2, "shift": -1.0, "faces": ["bottom"]}])
# the hood's front: a crystal inlay (a glowing diamond in gold) on smooth scales
HOODS = {}
styles["hood_back"] = obsidian(3.4, seams=False, brush={"off": True}, extra=[
    {"id": "scales", "op": "scales", "along": "z", "size": [3.0, 2.4], "shape": "round", "gap": 0.25,
     "highlight": 0.8, "shadow": -1.0, "jitter": 0.08}],
    rim={"light": 1, "dark": 1, "light_shift": 1.6, "dark_shift": -1.0, "outline": "dark"})
HEADS = {}


def hood_style(w, l):
    name = f"hood_{w}_{l}"
    if name in HOODS:
        return name
    W, L = int(w * D), int(l * D)
    cx, cy = W / 2.0, L * 0.45
    art = []
    for y in range(L):
        row = ""
        for x in range(W):
            d = abs(x + 0.5 - cx) / (W * 0.16) + abs(y + 0.5 - cy) / (L * 0.28)
            row += "6" if d < 0.45 else "5" if d < 0.8 else "G" if d < 1.0 else "g" if d < 1.12 else "."
        art.append(row)
    key = {"6": "crystal:6", "5": "crystal:4", "G": "gold:5", "g": "gold:3"}
    styles[name] = obsidian(3.8, seams=False, brush={"off": True}, stamps=[st("bottom", "top-left", art, key)], extra=[
        {"id": "scales", "op": "scales", "along": "z", "size": [3.0, 2.4], "shape": "round", "gap": 0.25,
         "highlight": 0.8, "shadow": -1.0, "jitter": 0.08}])
    HOODS[name] = name
    return name


def head_style(w, h, l, eyes=True):
    """A serpent's head w x h x l px: scales, a glowing slit eye on each side near the front (`eyes`), fangs at the
    front."""
    name = f"shead_{w}_{h}_{l}" + ("" if eyes else "_s")
    if name in HEADS:
        return name
    W, Hh, L = int(w * D), int(h * D), int(l * D)
    fang = {"F": "obsidian:9", "f": "obsidian:7"}
    stamps = ([st("right", (0, 0), snake_eye(L, Hh, 3, 3), dict(CRACK_KEY, **{"6": "crystal:6", "5": "crystal:5",
                                                                                 "4": "crystal:4", "3": "crystal:3"})),
               st("left", (0, 0), snake_eye(L, Hh, L - 6, 3), dict(CRACK_KEY, **{"6": "crystal:6", "5": "crystal:5",
                                                                                 "4": "crystal:4", "3": "crystal:3"}))]
              if eyes else []) + [
              st("front", "bottom-left", ["".join("F" if x in (2, 3, W - 4, W - 3) else "." for x in range(W)),
                                          "".join("f" if x in (2, 3, W - 4, W - 3) else "k" for x in range(W))],
                 dict(fang, k="obsidian:0"))]
    styles[name] = obsidian(3.8, seams=False, brush={"off": True}, stamps=stamps, extra=[
        {"id": "scales", "op": "scales", "along": "z", "size": [2.6, 2.0], "shape": "round", "gap": 0.25,
         "highlight": 0.8, "shadow": -1.0, "jitter": 0.08},
        {"id": "brow", "op": "band", "axis": "y", "from": 0.7, "to": 1.01, "shift": 1.0}])
    HEADS[name] = name
    jw = int((w - 1.5) * D)
    styles[name + "_jaw"] = obsidian(3.4, seams=False, brush={"off": True}, extra=[
        {"id": "belly", "op": "band", "axis": "y", "from": -1.01, "to": -0.3, "shift": 1.2}], stamps=[
        st("top", "bottom-left", ["".join("F" if x in (2, 3, jw - 4, jw - 3) else "1" for x in range(jw)),
                                  "".join("f" if x in (2, 3, jw - 4, jw - 3) else "k" for x in range(jw))],
           dict(fang, k="obsidian:0", **{"1": "crying:2"}))])
    return name


def aim_rot(u):
    """World rotation (degrees) turning a part's +Z along the unit vector u (no roll)."""
    return (-math.degrees(math.asin(max(-1.0, min(1.0, u[1])))), math.degrees(math.atan2(u[0], u[2])), 0)


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def segment(sid, parent, a, b, w):
    d = np.array(b, float) - np.array(a, float)
    L = float(np.linalg.norm(d))
    Lb = round((L + w * 0.4) * 2) / 2              # a little into the next one, so the joints stay closed
    part(sid, parent, [w, round(w * 0.86 * 2) / 2, Lb], "scales", at=tuple(a), offset=(0, 0, Lb / 2 - w * 0.2),
         wrot=aim_rot(d / L))
    return sid


def head(prefix, parent, at, u, w, h, l, gape=3):
    """A serpent's head: a broad skull, a narrower snout and a hinged lower jaw with fangs."""
    hs = head_style(w, h, l)
    part(prefix + "_head", parent, [w, h, l], hs, at=tuple(at), offset=(0, 0.5, l / 2 - 1), wrot=aim_rot(u))
    sw, sh, sl = round(w * 0.7 * 2) / 2, round(h * 0.7 * 2) / 2, round(l * 0.4 * 2) / 2
    part(prefix + "_snout", prefix + "_head", [sw, sh, sl], head_style(sw, sh, sl, eyes=False), rel=(0, 0.5 - (h - sh) / 2, l - 1.5),
         offset=(0, 0, sl / 2 - 0.5))
    part(prefix + "_jaw", prefix + "_head", [w - 1.5, 3, l + sl - 3], hs + "_jaw", rel=(0, -h / 2 + 0.5, -0.5),
         offset=(0, -1.0, (l + sl - 3) / 2), rot=(gape, 0, 0))


def path(root, out, pitches, lens, sway):
    """Points from `root`: each step `lens[i]` long, pitched `pitches[i]` degrees up from level along azimuth `out`
    (degrees), swaying `sway[i]` degrees sideways."""
    pts = [np.array(root, float)]
    for p, L, s in zip(pitches, lens, sway):
        a = math.radians(out + s)
        u = np.array([math.cos(math.radians(p)) * math.sin(a), math.sin(math.radians(p)), math.cos(math.radians(p)) * math.cos(a)])
        pts.append(pts[-1] + u * L)
    return pts


def hood(prefix, seg, L, w):
    """A cobra's hood: a broad flat plate along the rearing neck segment `seg` (L long, w wide), just behind it."""
    hw, hl = round(w * 2.0 * 2) / 2, round(L * 1.4 * 2) / 2
    dw = round(hw * 0.95 * 2) / 2
    y = -(w * 0.43 + 1.25)
    part(prefix + "_hood", seg, [hw, 2.5, hl], hood_style(hw, hl), rel=(0, y, 0), offset=(0, 0, hl / 2 - 1.0))
    # a diamond plate behind it rounds the hood into a shield
    part(prefix + "_hood2", seg, [dw, 2.5, dw], "hood_back", rel=(0, y + 1.0, hl / 2 - 0.5), rot=(0, 45, 0))


SNAKES = []          # (bone, [chain ids], head, jaw, azimuth)
# four regal cobras crown it, one on each corner of the cap: they lean out over the corner in a graceful S, rise and
# rear, hoods spread, heads level, looking out over the arena
for k in range(4):
    a = 45 + 90 * k
    ar = math.radians(a)
    root = (21 * math.sin(ar), 246, 21 * math.cos(ar))
    pitches = [72, 50, 30, 50, 78, 90]
    lens = [15, 15, 14, 14, 14, 16]
    widths = [14, 13, 12, 11, 10.5, 10]
    pts = path(root, a, pitches, lens, [0] * 6)
    sb = bone(f"snake_{k}", "cap", at=root, wrot=(0, 0, 0))
    par, ids = sb["id"], []
    for i in range(len(pts) - 1):
        par = segment(f"snake_{k}_{i}", par, pts[i], pts[i + 1], widths[i])
        ids.append(par)
    hood(f"snake_{k}", par, lens[-1], widths[-1])
    hu = unit(np.array([math.sin(ar), -0.25, math.cos(ar)]))
    head(f"snake_{k}", par, pts[-1], hu, 10, 6.5, 13)
    SNAKES.append((f"snake_{k}", ids, f"snake_{k}_head", f"snake_{k}_jaw", a))

COILS = []

# ======================================================================= Medusa: a serene goddess bust in her robe
styles["skin"] = {"ramp": "obsidian", "tone": 5.4, "light": 1.0,
                  "rim": {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.0}, "brush": {"off": True},
                  "layers": [{"id": "soft", "op": "noise", "scale": 3.0, "amount": 0.25},
                             {"id": "polish", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 1,
                              "density": 0.35, "shift": 1.6, "ramps": ["obsidian"]}]}


def face_art(W, H):
    """Her face (W x H texels, row 0 at the top): a gold fillet in her hairline, arched brows, closed eyes (a lit lid
    over a dark lash line glowing softly violet), a shadow under the nose, calm full lips, the jaw and cheeks rounding
    away into shadow."""
    g = [["."] * W for _ in range(H)]

    def put(x, y, ch):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = ch
    cx = W / 2.0
    for y in range(H):                                     # the face rounds away: cheeks and jaw in shadow
        for x in range(W):
            u = abs(x + 0.5 - cx) / cx
            jaw = 1.0 if y < 60 else 1.0 - ((y - 60) / (H - 60)) ** 1.6 * 0.55
            if u > jaw:
                put(x, y, "D")
            elif u > jaw - 0.12:
                put(x, y, "d")
    for y in range(0, 10):
        for x in range(W):
            put(x, y, "G" if y in (5, 6) else "h")
    for sgn in (-1, 1):
        ex = int(cx) + sgn * 15
        for i in range(-10, 11):                           # the brows: soft arches, two texels thick
            yb = 23 - int(round(3.0 * (1 - (i / 10.0) ** 2)))
            put(ex + i, yb, "b")
            put(ex + i, yb + 1, "b" if abs(i) < 8 else ".")
        for i in range(-9, 10):                            # closed eyes: a lit lid, the lash line, a soft glow under
            ye = 31 + int(round(2.5 * (1 - (i / 9.0) ** 2)))
            put(ex + i, ye - 2, "c")
            put(ex + i, ye - 1, "c")
            put(ex + i, ye, "k")
            put(ex + i, ye + 1, "e" if abs(i) < 7 else "k")
            put(ex + i, ye + 2, "d" if abs(i) < 5 else ".")
        for dy in range(5):                                # light on the cheekbones
            for i in range(-5, 5):
                if g[42 + dy][ex + i] == ".":
                    put(ex + i, 42 + dy, "c")
    xc = int(cx)
    for i in range(-4, 4):                                 # the shadow under the nose
        put(xc + i, 60, "d")
        put(xc + i, 61, "d" if abs(i) < 3 else ".")
    for i in range(-11, 11):                               # the lips
        t = (i + 0.5) / 11.0
        top = 66 - int(round(1.5 * (1 - abs(t)))) + (1 if abs(i) < 2 else 0)
        put(xc + i, top, "u")
        put(xc + i, top + 1, "u")
        put(xc + i, 68, "k")
        if abs(i) < 9:
            put(xc + i, 69, "l")
            put(xc + i, 70, "l")
        if abs(i) < 6:
            put(xc + i, 71, "d")
    return ["".join(r) for r in g]


FACE_KEY = {"h": "obsidian:3", "G": "gold:5", "b": "obsidian:1", "c": "obsidian:8", "k": "obsidian:0",
            "e": "crying:4", "u": "obsidian:3", "l": "obsidian:7", "d": "obsidian:4", "D": "obsidian:3"}
styles["face"] = dict(styles["skin"], stamps=[st("front", "top-left", face_art(80, 92), FACE_KEY)])
styles["nose"] = dict(styles["skin"], tone=5.8)
styles["robe"] = obsidian(3.6, extra=[FOLDS, SHADE_LOW], seams=False)
styles["lips"] = dict(styles["skin"], tone=4.4)
part("face", "middle", [40, 46, 6], "face", centre=(0, 129, 30.5))
part("nose", "face", [6, 12, 4], "nose", centre=(0, 128, 35.5))
part("brow", "face", [32, 3, 2], "nose", centre=(0, 140.5, 34.5))
part("lips", "face", [12, 3, 1.5], "lips", centre=(0, 117.5, 34.25))
part("neck", "lower", [18, 10, 16], "skin", centre=(0, 104, 24))
for sgn, side in ((1, "l"), (-1, "r")):                    # her hair falls either side of her face
    part(f"hair_{side}", "middle", [10, 44, 8], "middle", centre=(sgn * 24.5, 128, 30), rot=(0, 0, sgn * 3))


def limb(id_, parent, a, b, w, h, style, extra=0.0):
    """A box from a to b (world), w x h across, its length rounded to whole texels, pivot at a."""
    d = np.array(b, float) - np.array(a, float)
    L = round((float(np.linalg.norm(d)) + extra) * 2) / 2
    return part(id_, parent, [w, h, L], style, at=tuple(a), offset=(0, 0, L / 2), wrot=aim_rot(d / np.linalg.norm(d)))


# her shoulders, her arms in their sleeves, her hands cradling the crystal before her breast
for sgn, side in ((1, "l"), (-1, "r")):
    part(f"shoulder_{side}", "lower", [20, 10, 26], "robe", centre=(sgn * 38, 97, 4), rot=(0, 0, sgn * -16))
    limb(f"arm_{side}", "lower", (sgn * 44, 96, 8), (sgn * 45, 72, 14), 11, 11, "robe", extra=3)
    limb(f"forearm_{side}", f"arm_{side}", (sgn * 45, 72, 14), (sgn * 12, 64, 40), 10, 9, "robe", extra=2)
    limb(f"hand_{side}", f"forearm_{side}", (sgn * 12, 64, 40), (sgn * 5, 66, 46), 7, 5, "skin", extra=2)

# serpent locks: four small serpents among her hair, curling down to her shoulders
LOCKS = []
for j, (sgn, side) in enumerate(((1, "l"), (-1, "r"), (1, "l2"), (-1, "r2"))):
    back = j >= 2
    root = (sgn * 27, 146, 24 if back else 33)
    out = 90 * sgn if not back else 90 * sgn + sgn * 40
    pts = path(root, out, [-40, -70, -60, -20], [10, 10, 9, 8], [0, -8 * sgn, -16 * sgn, -24 * sgn])
    lb = bone(f"lock_{side}", "middle", at=root, wrot=(0, 0, 0))
    par, ids = lb["id"], []
    for i in range(len(pts) - 1):
        par = segment(f"lock_{side}_{i}", par, pts[i], pts[i + 1], 6 - 0.5 * i)
        ids.append(par)
    head(f"lock_{side}", par, pts[-1], unit(pts[-1] - pts[-2] + np.array([0, 0.6, 0])), 6, 4, 7)
    LOCKS.append((ids, f"lock_{side}_head", f"lock_{side}_jaw"))

# ======================================================================= the ten crown-bearers (atlantes)
# kneeling under no load but the crown's: standing round her on the gilded ring, backs to her, arms raised, bearing
# the crown (the eye stone) on their hands; their heads bowed; veins of crying obsidian pulse down their limbs
BEARER_VEINS = {"id": "veins", "op": "cracks", "scale": 5.0, "width": 0.018, "threshold": 0.62, "ramp": "crying",
                "tone": 3.4, "seed": 41}
MUSCLE = {"id": "muscle", "op": "noise", "scale": 1.6, "amount": 0.45}


def bearer_style(name, stamps=None, tone=3.8):
    styles[name] = {"ramp": "obsidian", "tone": tone, "light": 1.0,
                    "rim": {"light": 1, "dark": 1, "light_shift": 1.6, "dark_shift": -1.2, "outline": "dark"},
                    "brush": {"off": True}, "layers": [MUSCLE, BEARER_VEINS,
                                                       {"id": "polish", "op": "gloss", "post": True, "dash": True,
                                                        "length": 2, "inset": 0, "density": 0.4, "shift": 1.6,
                                                        "ramps": ["obsidian"]}]}
    if stamps:
        styles[name]["stamps"] = stamps
    return name


TORSO = ["........................",
         "...cMMMMMc....cMMMMMc...",
         "..cMMMMMMMc..cMMMMMMMc..",
         "..cmmmmmmmm..mmmmmmmmc..",
         "...kkkkkkk....kkkkkkk...",
         "........................",
         "........................"]
ABS = ["....cMc..cMc....",
       "....kmk..kmk....",
       "....cMc..cMc....",
       "....kmk..kmk....",
       "................"]
MUSCLE_KEY = {"c": "obsidian:5", "M": "obsidian:7", "m": "obsidian:6", "k": "obsidian:1"}
bearer_style("atlas", stamps=[st("front", "top", TORSO, MUSCLE_KEY)])
bearer_style("atlas_waist", stamps=[st("front", "top", ABS, MUSCLE_KEY)])
bearer_style("atlas_legs")
bearer_style("atlas_limb")
bearer_style("atlas_cloth", tone=3.0, stamps=[st(f, (0, 0), ["G" * 26, "Y" * 26], INLAY_KEY)
                                              for f in ("front", "back", "left", "right")])
BEARERS = []
for k in range(10):
    th = 18 + 36 * k                                       # a gap before her face (south) and behind her
    tr = math.radians(th)
    base_at = (50 * math.sin(tr), 105, 50 * math.cos(tr))
    bid = f"atlas_{k}"
    bone(bid, "stylobate", at=base_at, wrot=(0, th, 0))
    for sgn, side in ((1, "l"), (-1, "r")):
        part(f"{bid}_leg_{side}", bid, [3.5, 17, 4.5], "atlas_legs", rel=(sgn * 2.2, 8.5, 0), rot=(0, 0, sgn * -3))
    part(bid + "_hips", bid, [9.5, 5, 6.5], "atlas_cloth", rel=(0, 18.5, 0))
    part(bid + "_waist", bid, [8.5, 5, 5.5], "atlas_waist", rel=(0, 23, 0.2))
    part(bid + "_torso", bid, [12, 8, 6.5], "atlas", rel=(0, 29.5, 0.4), rot=(4, 0, 0))
    part(bid + "_neck", bid, [3.5, 2.5, 3.5], "atlas_limb", rel=(0, 34.5, 0.6))
    part(bid + "_head", bid, [5.5, 6, 5.5], "atlas_limb", rel=(0, 37.5, 1.4), rot=(22, 0, 0))
    for sgn, side in ((1, "l"), (-1, "r")):
        # shoulder -> elbow (out and up) -> hands flat under the crown (local y 47)
        sh, el, ha = np.array([sgn * 6.5, 32.5, 0.0]), np.array([sgn * 10.5, 39.5, -3.0]), np.array([sgn * 6.0, 46.5, -7.5])
        Rb = np.array([[math.cos(tr), 0, math.sin(tr)], [0, 1, 0], [-math.sin(tr), 0, math.cos(tr)]])
        w = lambda v: tuple(np.array(base_at) + Rb @ v)    # noqa: E731
        limb(bid + "_arm_" + side, bid, w(sh), w(el), 3.5, 3.5, "atlas_limb", extra=1.5)
        limb(bid + "_forearm_" + side, bid + "_arm_" + side, w(el), w(ha), 3.0, 3.0, "atlas_limb", extra=1.5)
    BEARERS.append(bid)

# ======================================================================= the glowing scars (shown as it weakens)
styles["scar"] = {"ramp": "crying", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True},
                  "art_key": dict(CRACK_KEY)}
# (mass, offset from the mass's centre in its own frame, the card's yaw, texels wide, tall): just proud of a face
SCARS = [("lower", (32.2, -12, -6), 90, 40, 64), ("lower", (-32.2, -12, 4), -90, 40, 64), ("head", (14, 14, -40.2), 180, 34, 52),
         ("lower", (6, -10, -32.2), 180, 40, 60), ("base", (-14, 2, -40.2), 180, 30, 40), ("cap", (-28.2, 0, 6), -90, 28, 40)]
for k, (mass, rel, ry, w, h) in enumerate(SCARS):
    art = fissure(w, h, seed=700 + k, x0=w // 2, branches=3, width=3, hot=7, cool=3)
    card(f"scar_{k}", mass, art, "scar", rel=rel, rot=(0, ry, 0))

# ======================================================================= the floating shards, the halo, the rune rings
bone("shards", None, at=(0, 46, 0))
SHARDS = []
rng = random.Random(11)
for k in range(10):
    a = 360.0 * k / 10 + rng.uniform(-10, 10)
    rad = rng.uniform(62, 72)
    y = rng.uniform(-8, 12)
    size = [rng.choice((5, 6, 7)), rng.choice((7, 8, 10, 12)), rng.choice((4, 5, 6))]
    sid = f"shard_{k}"
    part(sid, "shards", size, "veined" if k % 3 == 0 else "meteor" if k % 3 == 1 else "glassy",
         rel=(rad * math.sin(math.radians(a)), y, rad * math.cos(math.radians(a))),
         rot=(rng.uniform(-35, 35), rng.uniform(0, 90), rng.uniform(-40, 40)))
    part(sid + "_tip", sid, [max(2.5, size[0] - 3), size[1] * 0.5, max(2.5, size[2] - 2)],
         "meteor_tip" if k % 3 == 1 else "glassy_tip", rel=(0, size[1] / 2 + size[1] * 0.25 - 0.5, 0), rot=(0, 30, 0))
    SHARDS.append((sid, a, rad, y))
bone("halo", None, at=(0, 286, 0))
HALO = []
for k in range(6):
    a = 360.0 * k / 6 + rng.uniform(-12, 12)
    rad = rng.uniform(32, 36)
    size = [rng.choice((3, 4)), rng.choice((6, 7, 8)), rng.choice((3, 4))]
    hid = f"halo_{k}"
    part(hid, "halo", size, "glassy", rel=(rad * math.sin(math.radians(a)), rng.uniform(-6, 6),
                                           rad * math.cos(math.radians(a))),
         rot=(rng.uniform(-25, 25), rng.uniform(0, 90), rng.uniform(-25, 25)))
    HALO.append(hid)
styles["glyph"] = {"ramp": "crying", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True},
                   "art_key": GLYPH_KEY}
RINGS = [("runes_0", 80, 64, 12, 0), ("runes_1", 238, 58, 10, 5)]
RUNE_CARDS = []
for ring, y, rad, n, g0 in RINGS:
    bone(ring, None, at=(0, y, 0))
    for k in range(n):
        a = 360.0 * k / n
        cid = f"rune_{ring[-1]}_{k}"
        card(cid, ring, glyph_card(g0 + k * 5, scale=3), "glyph",
             rel=(rad * math.sin(math.radians(a)), 0, rad * math.cos(math.radians(a))), rot=(0, a, 0))
        RUNE_CARDS.append((cid, ring, a))
        am = a + 180.0 / n                                  # the ring of light between this glyph and the next
        chord = 2 * rad * math.sin(math.pi / n)
        w = int(round((chord - 10) * D))
        aid = f"arc_{ring[-1]}_{k}"
        card(aid, ring, ["h" * w, "R" * w, "r" * w, "h" * w], "glyph",
             rel=(rad * math.cos(math.pi / n) * math.sin(math.radians(am)), -3.0,
                  rad * math.cos(math.pi / n) * math.cos(math.radians(am))), rot=(0, am, 0))
        RUNE_CARDS.append((aid, ring, am))

# ======================================================================= clips
EYES = range(4)
LEN_IDLE = 6.0
LID_U, LID_D = 10.0, 7.0      # how far the lids travel to close


def hold(part_, ch, v, length, ease="linear"):
    return {"part": part_, "channel": ch, "ease": ease, "keys": [[0, v], [length, v]]}


def lids_at(k, f):
    """The lids of eye k `f` of the way shut (negative: wider open)."""
    return {f"lid_{k}_u": {"p": [0, -LID_U * f, 0]}, f"lid_{k}_d": {"p": [0, LID_D * f, 0]}}


def blink(k, t, length, dur=0.26):
    out = []
    for nm, dy in ((f"lid_{k}_u", -LID_U), (f"lid_{k}_d", LID_D)):
        out.append({"part": nm, "channel": "position", "ease": "ease", "keys": [
            [0, [0, 0, 0]], [round(t, 3), [0, 0, 0]], [round(t + dur * 0.4, 3), [0, dy, 0]],
            [round(t + dur * 0.6, 3), [0, dy, 0]], [round(t + dur, 3), [0, 0, 0]], [length, [0, 0, 0]]]})
    return out


def pose_tracks(pose, length, ease="linear"):
    tr = []
    for nm, p in pose.items():
        for key, ch in (("p", "position"), ("r", "rotation")):
            if key in p:
                tr.append(hold(nm, ch, p[key], length, ease))
    return tr


def writhe(ids, head_, jaw, length, phase, amp=1.0):
    """A slow, dignified sway down the chain (no jaw flicking)."""
    chain = ids + [head_]
    return [wave(chain, "y", 3.0 * amp, 1, lag=0.1, growth=1.08, phase=phase),
            wave(chain, "x", 1.8 * amp, 1, lag=0.08, growth=1.05, phase=phase + 0.3)]


def snake_pose(ids, head_, jaw, seg, hd, jw, yaw=0.0):
    p = {s: {"r": [seg * (0.5 + i / len(ids)), yaw, 0]} for i, s in enumerate(ids)}
    p[head_] = {"r": [hd, 0, 0]}
    p[jaw] = {"r": [jw, 0, 0]}
    return p


def all_snakes():
    for nm, ids, hd, jw, a in SNAKES:
        yield ids, hd, jw
    for ids, hd, jw in LOCKS:
        yield ids, hd, jw


ANIM = {}
# ---- idle: the serpents writhe out of step, the lids blink, the shards, runes and crystals drift round and bob
# (the game turns the eyes, the serpents towards its prey, and the rings and crystals at its own pace)
tr = [spin("shards", LEN_IDLE, 1.0), spin("halo", LEN_IDLE, -1.0), spin("runes_0", LEN_IDLE, 1.0),
      spin("runes_1", LEN_IDLE, -1.0)]
tr += [spin(c, LEN_IDLE, 1.0 if not c.endswith("outer") else -1.0) for c in SPIN]
for k, t in zip(EYES, (1.3, 4.1, 2.6, 5.0)):
    tr += blink(k, t, LEN_IDLE)
for j, (ids, hd, jw) in enumerate(all_snakes()):
    tr += writhe(ids, hd, jw, LEN_IDLE, (j * 0.37) % 1.0)
for sid, a, rad, y in SHARDS:
    h = sum(map(ord, sid))
    tr += [osc(sid, None, [0, 2.5, 0], 1, (h % 10) / 10.0, ch="position"), osc(sid, "x", 20, 1, (h % 7) / 7.0),
           osc(sid, "z", 16, 1, (h % 5) / 5.0)]
for hid in HALO:
    h = sum(map(ord, hid))
    tr += [osc(hid, None, [0, 1.6, 0], 2, (h % 10) / 10.0, ch="position"), osc(hid, "y", 30, 1, (h % 7) / 7.0)]
for cid, ring, a in RUNE_CARDS:
    h = sum(map(ord, cid))
    tr.append(osc(cid, None, [0, 1.4, 0], 1, (h % 11) / 11.0, ch="position"))
tr.append(osc("endcrystal_0", None, [0, 2.0, 0], 1, 0.0, ch="position"))
tr.append(osc("endcrystal_0_outer", None, [0, 2.0, 0], 1, 0.0, ch="position"))
ANIM["idle"] = {"length": LEN_IDLE, "loop": True, "tracks": tr}

# ---- sleep: the lids shut, the serpents sunk down onto the stone and still but for a slow breath, the runes gone
L = 4.0
SLEEP = {}
for k in EYES:
    SLEEP.update(lids_at(k, 1.0))
for ids, hd, jw in all_snakes():
    SLEEP.update(snake_pose(ids, hd, jw, 10, 16, -3))
tr = pose_tracks(SLEEP, L)
tr.append(hold("shards", "position", [0, -14, 0], L))
tr.append(osc("shards", "y", 4, 1))
tr.append(hold("runes_0", "scale", [-0.99, -0.99, -0.99], L))
tr.append(hold("runes_1", "scale", [-0.99, -0.99, -0.99], L))
for j, (ids, hd, jw) in enumerate(all_snakes()):
    tr.append(wave(ids + [hd], "x", 1.0, 1, lag=0.12, growth=1.0, phase=j * 0.13))
for sid, a, rad, y in SHARDS:
    tr.append(osc(sid, None, [0, 0.8, 0], 1, (sum(map(ord, sid)) % 9) / 9.0, ch="position"))
ANIM["sleep"] = {"length": L, "loop": True, "tracks": tr}


def from_pose(pose, t0, t1, L, ease="out_back"):
    """Tracks easing every part of `pose` back to rest between t0 and t1."""
    tr = []
    for nm, p in pose.items():
        for key, ch in (("p", "position"), ("r", "rotation")):
            if key in p:
                tr.append({"part": nm, "channel": ch, "ease": "ease",
                           "keys": [[0, p[key]], [t0, p[key]], [t1, [0, 0, 0], ease], [L, [0, 0, 0]]]})
    return tr


# ---- wake: the serpents rise, the lids lift one eye after another, the shards lift and the runes flare out
L = 2.0
tr = []
for k, t0 in zip(EYES, (0.2, 0.45, 0.7, 0.95)):
    tr += from_pose(lids_at(k, 1.0), t0, t0 + 0.35, L)
for j, (ids, hd, jw) in enumerate(all_snakes()):
    tr += from_pose(snake_pose(ids, hd, jw, 10, 16, -3), 0.1 + 0.08 * j, 0.9 + 0.08 * j, L)
tr.append({"part": "shards", "channel": "position", "ease": "ease",
           "keys": [[0, [0, -14, 0]], [0.3, [0, -15, 0]], [1.3, [0, 3, 0], "out"], [L, [0, 0, 0]]]})
tr.append(keys("shards", "y", [[0, 0], [0.4, 0], [2.0, 120]]))
for ring in ("runes_0", "runes_1"):
    tr.append({"part": ring, "channel": "scale", "ease": "ease",
               "keys": [[0, [-0.99, -0.99, -0.99]], [0.6, [-0.99, -0.99, -0.99]], [1.4, [0.1, 0.1, 0.1], "out"],
                        [L, [0, 0, 0]]]})
tr.append(shake("body", 0.1, 1.2, [0.5, 0, 0.6], freq=14))
ANIM["wake"] = {"length": L, "loop": False, "tracks": tr}

# ---- stare_k: that eye's lids open wide, its brows bear down on it
for k in EYES:
    L = 1.0
    ANIM[f"stare_{k}"] = {"length": L, "loop": True, "tracks": pose_tracks(lids_at(k, -0.25), L) + [
        hold(f"brow_{k}_l", "rotation", [6, 0, -6], L), hold(f"brow_{k}_r", "rotation", [6, 0, 6], L),
        hold(f"brow_{k}_l", "position", [0, -2.0, 0], L), hold(f"brow_{k}_r", "position", [0, -2.0, 0], L)]}

# ---- strike: every serpent rears back, then lunges with its jaws wide, and recoils (an eye locks on, a hand erupts)
L = 1.2
REAR = {}
LUNGE = {}
for ids, hd, jw in all_snakes():
    REAR.update(snake_pose(ids, hd, jw, -12, -22, 12))
    LUNGE.update(snake_pose(ids, hd, jw, 9, 16, 40))
ANIM["strike"] = timeline(L, [(0.0, {}, None), (0.35, REAR, "out"), (0.55, LUNGE, "in"), (0.85, LUNGE, "ease"),
                              (L, {}, "ease")], lock=False)

# ---- shudder: the whole stack trembles (hurt, the shrug that throws you off its ledges), the shards jitter
L = 0.8
ANIM["shudder"] = {"length": L, "loop": False, "tracks": [
    shake("body", 0.0, 0.7, [0.8, 0, 0.9], freq=16),
    jitter("shards", 0.0, 0.7, 2.0, step=0.05, axis=1, ch="position", seed=4),
    jitter("runes_0", 0.0, 0.7, 1.5, step=0.05, axis=1, ch="position", seed=5),
    jitter("runes_1", 0.0, 0.7, 1.5, step=0.05, axis=1, ch="position", seed=6)]}

# ---- summon: every eye opens wide, the serpents rear and writhe wildly, the shards whirl out, the runes flare
L = 2.0
tr = [shake("body", 0.3, 1.6, [0.6, 0, 0.7], freq=12),
      keys("shards", "y", [[0, 0], [0.3, 0], [1.6, 180, "inout_back"], [2.0, 180]]),
      {"part": "shards", "channel": "position", "ease": "ease",
       "keys": [[0, [0, 0, 0]], [0.5, [0, 8, 0]], [1.4, [0, 22, 0]], [2.0, [0, 0, 0]]]}]
for ring in ("runes_0", "runes_1"):
    tr.append({"part": ring, "channel": "scale", "ease": "ease",
               "keys": [[0, [0, 0, 0]], [0.5, [-0.1, 0, -0.1]], [1.0, [0.22, 0.2, 0.22], "out"], [1.6, [0.22, 0.2, 0.22]],
                        [2.0, [0, 0, 0]]]})
for k in EYES:
    for nm, p in lids_at(k, -0.3).items():
        tr.append({"part": nm, "channel": "position", "ease": "ease",
                   "keys": [[0, [0, 0, 0]], [0.6, p["p"], "out"], [1.5, p["p"]], [2.0, [0, 0, 0]]]})
for j, (ids, hd, jw) in enumerate(all_snakes()):
    for nm, p in snake_pose(ids, hd, jw, -8, -14, 24).items():
        tr.append({"part": nm, "channel": "rotation", "ease": "ease",
                   "keys": [[0, [0, 0, 0]], [0.5, p["r"], "out"], [1.6, p["r"]], [2.0, [0, 0, 0]]]})
for sid, a, rad, y in SHARDS:
    tr.append({"part": sid, "channel": "position", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [1.0, [12 * math.sin(math.radians(a)), 6, 12 * math.cos(math.radians(a))], "out"],
        [1.5, [14 * math.sin(math.radians(a)), 8, 14 * math.cos(math.radians(a))]], [2.0, [0, 0, 0]]]})
ANIM["summon"] = {"length": L, "loop": False, "tracks": tr}

# ---- death (4 s): the lids fall shut one by one, the serpents go limp, the runes scatter and go out, the shards rain
# down, then the stack breaks: the cap topples off backwards, the eye stone slides forward off the middle mass and
# crashes down in front, the middle and lower masses lurch and settle askew. Ends in a heap.
L = 4.0
extra = [shake("body", 0.0, 1.2, [0.8, 0, 1.0], freq=12)]
for k, t_out in zip(EYES, (0.8, 1.05, 1.3, 1.5)):
    for nm, p in lids_at(k, 1.0).items():
        extra.append({"part": nm, "channel": "position", "ease": "ease", "keys": [
            [0, [0, 0, 0]], [0.15, [x * -0.3 for x in p["p"]]], [t_out - 0.1, [0, 0, 0]], [t_out, p["p"], "in"],
            [L, p["p"]]]})
for j, (ids, hd, jw) in enumerate(all_snakes()):
    for nm, p in snake_pose(ids, hd, jw, 22, 30, 28).items():
        t0 = 0.2 + 0.07 * j
        extra.append({"part": nm, "channel": "rotation", "ease": "ease", "keys": [
            [0, [0, 0, 0]], [t0, [x * -0.4 for x in p["r"]], "out"], [t0 + 0.9, p["r"], "in"], [L, p["r"]]]})
rng_d = random.Random(4)
for j, (sid, a, rad, y) in enumerate(SHARDS):
    t0 = 0.3 + 0.08 * j + rng_d.uniform(0, 0.1)
    drop = 46 + y - 3
    tumble = rng_d.choice((-1, 1)) * rng_d.uniform(70, 160)
    extra.append({"part": sid, "channel": "position", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [round(t0, 3), [0, 1, 0]], [round(t0 + 0.45, 3), [0, -drop, 0], "in"],
        [round(t0 + 0.55, 3), [0, -drop + 3, 0], "out"], [round(t0 + 0.65, 3), [0, -drop, 0], "in"], [L, [0, -drop, 0]]]})
    extra.append({"part": sid, "channel": "rotation", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [round(t0, 3), [0, 0, 0]], [round(t0 + 0.45, 3), [tumble * 0.4, 0, tumble], "in"],
        [L, [tumble * 0.4, 0, tumble]]]})
for ring, t0 in (("runes_0", 0.5), ("runes_1", 0.7)):
    extra.append({"part": ring, "channel": "scale", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [t0, [0.3, 0.2, 0.3], "out"], [t0 + 0.5, [-0.99, -0.99, -0.99], "in"], [L, [-0.99, -0.99, -0.99]]]})
extra.append({"part": "halo", "channel": "position", "ease": "ease", "keys": [
    [0, [0, 0, 0]], [1.2, [0, 4, 0]], [2.2, [0, -250, 0], "in"], [L, [0, -250, 0]]]})


def fall(part_, t0, t1, pos_end, rot_end, bounce=3.0, lift=2.0, wobble=None):
    """A mass lurches (a small lift at t0), falls to its end pose by t1 (accelerating), bounces once and settles."""
    pe, re = list(pos_end), list(rot_end)
    pb = [pe[0], pe[1] + bounce, pe[2]]
    rb = [r_ * 0.94 for r_ in re]
    ks_p = [[0, [0, 0, 0]], [t0, [0, 0, 0]], [t0 + 0.12, [0, lift, 0], "out"], [t1, pe, "in"],
            [t1 + 0.1, pb, "out"], [t1 + 0.2, pe, "in"], [L, pe]]
    ks_r = [[0, [0, 0, 0]], [t0, [0, 0, 0]], [t0 + 0.12, wobble or [0, 0, 0]], [t1, re, "in"], [t1 + 0.1, rb, "out"],
            [t1 + 0.2, re, "in"], [L, re]]
    return [{"part": part_, "channel": "position", "ease": "ease", "keys": ks_p},
            {"part": part_, "channel": "rotation", "ease": "ease", "keys": ks_r}]


# lowpix positions are offsets in the parent's frame; every mass hangs off body, so these are world-ish offsets
extra += fall("cap", 1.7, 2.35, (-6, -220, -66), (-95, 25, 10), bounce=4)      # off backwards to the floor
extra += fall("head", 2.0, 2.75, (10, -136, 60), (68, -8, -12), bounce=5, wobble=[4, 0, -3])   # forward, face down
extra += fall("middle", 2.3, 2.85, (6, -40, 10), (14, 12, 18), bounce=2)
extra += fall("lower", 2.55, 3.0, (-3, -10, 2), (-6, -6, 8), bounce=1.5, lift=1.0)
ANIM["death"] = timeline(L, [(0.0, {}, None), (L, {}, None)], lock=False, extra=extra)

GLOW = ([f"iris_{k}" for k in EYES] + [c for c, _, _ in RUNE_CARDS] + [f"scar_{k}" for k in range(len(SCARS))]
        + [f"endcrystal_{k}_core" for k in range(len(CRYSTALS))])
spec = {
    "name": "Monolith",
    "description": "The Winterworks Monolith: a temple statue 16 blocks tall in glassy obsidian, gold and meteorite: a "
                   "serene Medusa in a draped robe, eyes closed, serpent locks in her hair, cradling a caged End "
                   "crystal; ten atlantes standing round her on a gilded ring, arms raised, bearing the crown on their "
                   "hands; the crown set with four glowing gem eyes that turn in their sockets, caged crystals at its "
                   "corners, four cobras rising from it round a great End crystal; a stepped plinth of runes, a ring of "
                   "floating shards, a halo and two circling rings of glowing runes. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 4000, "colors": 96},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.7, "gradient": 0.2, "ao": 0.0},
    "brush": {"flow": "horizontal", "length": 2.0, "width": 0.5, "rough": 0.45, "overshoot": 0.3,
              "textures": {"obsidian": "crystal", "meteor": "stone"}},
    "minecraft": {"fps": 20, "glow_parts": GLOW, "glow_ramps": GLOW_RAMPS},
    "render": {"background": "#2a2735", "hero": [-34, 12], "shadow": 0.4},
    "palette": {"ramps": PALETTE},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "monolith.json")
    dump(spec, out)
