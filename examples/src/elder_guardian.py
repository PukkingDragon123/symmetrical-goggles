"""Builds examples/elder_guardian.json: the Elder Guardian boss (Winterworks, Tides & Treasures; round 3: the first
detailed model, kept exactly, made far more striking).

    python examples/src/elder_guardian.py examples/elder_guardian.json

An ancient armoured guardian: a heavy rounded body sheathed in overlapping plates of weathered prismarine stone with
one huge eye in front, a crown of twelve spikes (`spike_0..11`, each a tapering horn of three boxes) standing round
it (five over the brow, two each side, three underneath), each able to slide out of its socket; armoured pectoral fins
with torn membranes, a mouth plate under the eye (bubbles come out of it), and a tail of four armoured segments ending
in a ragged fan. The geometry is the first Tides & Treasures model's, unchanged (plus an `iris` card and empty bones
for later part names).

What makes it cooler (round 3):
* **The eye**: a stylised fantasy eye, not a realistic eyeball: a dark, faintly glowing eyeball laced with light veins,
  a big glowing iris card (`iris`) of concentric rings (a black limbal ring, teal rings with fibres, a ring of rune
  ticks, a molten gold inner ring round a white-hot collar) and a black **slit pupil** card (`pupil`) that narrows as
  it stares; all of it in the emissive layer.
* **The stone**: ancient prismarine plates, darker in their seams, teal prismarine showing through the pale weathered
  stone, worn mauve rims, **glowing rune glyphs** carved into the flank shields and the dorsal shield, **glowing
  cracks** running over the front and flanks, moss creeping down from the back, barnacle crusts, and old **scars**:
  three claw rakes across the left flank, a slash over the brow, a bite on the right flank.
* **Glowing spike tips**: every spike ends in a glowing prismarine crystal; teal light rings round each spike's middle.
* **Animation**: a heavy idle sway with a menacing eye roll (iris and pupil circle round, the brow lowering into a
  glare), the spikes flexing in waves; a dramatic death (the eye flares and the pupil blows wide, convulsions, the
  spikes splay out then sink, it rolls belly-up and sinks with the brow slammed shut).

Units are Minecraft pixels (16 per block), density 2: every box is a whole number of texels, so the model exports 1:1
to a vanilla entity model:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/elder_guardian.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/elder_guardian

The body is about 26 x 24 x 28 px (1.6 blocks); with the spikes, fins and tail it spans about 65 x 48 x 74 px (4 x 3
x 4.6 blocks). Drawn at scale 1.0 (vanilla's 2.35 elder scale is not needed). Faces +Z, the lowest point at y = 0,
"left" is +X; the root (body) pivots in the middle of the body.

Contract (mods/winterworks/docs/OCEAN_UPDATE.md sections 6 and 12): bones body, eye, pupil, spikes (spike_0..11 with
spike_k_mid / spike_k_tip; their outward directions are unchanged), tail_0..3, fin_l, fin_r. Extra joints: brow (the
heavy upper lid: it slides down EYE_SHUT = 7 px to shut the eye), lids (the lid frame card), iris (the iris card: it
moves with the pupil), jaw (the mouth plate), tail_fin, and the locators `mouth` (bubbles spawn here) and `laser` (the
stare's beam starts here, on the pupil). The eye is 15 x 15 px, the iris 12 px across, the pupil a slit 2 x 9 px
(scale it in x < 1 to narrow it). Clips: idle 4.0, swim 1.6 (loops), bubble 1.0 (shots at 0.45, 0.6, 0.75 s), stare
2.5 (the telegraph runs 0-2.0 s, the beam fires at 2.0 s), tail_whip 1.0 (wind-up to 0.4 s, the spin 0.4-0.75 s),
death 2.0 (hold the last frame). Glow: ramps `prism` (runes, cracks, spike tips, the iris's teal rings) and `sungold`
(the iris's gold), in elder_guardian_glow.png. Part names from the round-2 design that are no longer drawn stay as
empty bones.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (LIGHT, LR, M, ROOT, Canvas, Rig, add, aim, barnacle_cluster, dump, fan_fin,  # noqa
                            in_disc, keep_names, keys, lid_frame, limb, marks, osc, pos, r, ramps, rest_on_ground,
                            ring, rounded, sc, shake, spikes, timeline, wave)

DENSITY = 2
R = Rig(density=DENSITY, bone_style="armor")
part, bone, card = R.part, R.bone, R.card

# ======================================================================= body: a heavy rounded armoured mass
C = np.array((0.0, 16.0, 0.0))
rounded(R, "body", None, [26, 24, 28], "armor", centre=C + (0, 0, -1.0), at=C, cut=(0.5, 0.74), steps=4)
rounded(R, "hind", "body", [19, 17, 8], "armor", centre=(0, 15.5, -15.0), skip=("m",), cut=(0.7, 0.8))
# overlapping plates: a dorsal shield with a keel, flank shields, a chin plate
rounded(R, "plate_top", "body", [22, 3, 22], "plate_top", centre=(0, 28.5, -1.0), skip=("y", "m"), cut=(0.8, 0.82))
part("keel", "plate_top", [3, 2, 16], "plate", centre=(0, 30.5, -2.0))
for s in (1, -1):
    n = LR(s)
    rounded(R, f"plate_{n}", "body", [3, 18, 20], "plate", centre=M((13.5, 17.0, -1.0), s), skip=("y", "m"),
            cut=(0.82, 0.84))
    part(f"cheek_{n}", "body", [3, 12, 6], "plate", centre=M((10.0, 13.0, 11.5), s), rot=(0, s * -20, 0))
part("plate_low", "body", [20, 3, 20], "plate", centre=(0, 3.5, -1.0))

# ======================================================================= the eye: eyeball, iris, slit pupil, lids, brow
EY, EZ = 17.0, 13.0
part("eye", "body", [15, 15, 1], "eye", at=(0, EY, EZ), centre=(0, EY, EZ + 0.5))
IRIS_D = 24                              # texels: 12 px across


def iris_art(d):
    """The fantasy iris, d texels across, transparent outside: a black limbal ring, an outer teal ring of fibres, a
    dark ring of rune ticks, a molten gold ring of fibres darkening inward, a white-hot collar where the slit pupil
    sits (the slit is its own card). Characters: 0-4 teal (dark..bright), 5-8 gold (dark..bright), k black, t tick."""
    rows = [["."] * d for _ in range(d)]
    c = d / 2.0
    for y in range(d):
        for x in range(d):
            if not in_disc(x, y, c, c, d):
                continue
            dx, dy = x + 0.5 - c, y + 0.5 - c
            t = math.hypot(dx, dy) / c                     # 0 centre .. 1 rim
            a = math.atan2(dy, dx)
            fib = math.sin(a * 22.0) + 0.6 * math.sin(a * 9.0 + 1.3)   # radial fibres
            if t > 0.9:
                ch = "k"
            elif t > 0.66:                                 # outer teal ring: fibres, brighter toward the gold
                ch = "4" if fib > 1.0 else ("3" if fib > -0.2 else "2")
                if t > 0.83:
                    ch = "1" if fib < 0.4 else "2"
            elif t > 0.58:                                 # the ring of rune ticks
                ch = "t" if (int((a + math.pi) / (2 * math.pi) * 16 + 0.5) % 2 == 0 and abs(fib) < 1.2) else "0"
            elif t > 0.3:                                  # molten gold, hottest inward
                base = 6 if t > 0.45 else 7
                ch = str(base + (1 if fib > 0.9 else 0) - (1 if fib < -0.9 else 0))
            else:                                          # the white-hot collar round the slit
                ch = "8"
            rows[y][x] = ch
    return ["".join(r_) for r_ in rows]


def slit(w, h):
    """A slit pupil: a vertical lens, widest in the middle, a 1-texel point at each end; an ember rim ('q')."""
    rows = []
    for j in range(h):
        tt = abs((j + 0.5) / h * 2 - 1)
        half = max(0.5, (w / 2) * math.sqrt(max(0.0, 1 - tt ** 2.2)))
        rows.append("".join("p" if abs(i + 0.5 - w / 2) < half - 0.6 else ("q" if abs(i + 0.5 - w / 2) < half else
                                                                          ".") for i in range(w)))
    return rows


card("iris", "eye", iris_art(IRIS_D), "iris", at=(0, EY, EZ + 1.05))
card("pupil", "eye", slit(5, 18), "pupil", at=(0, EY, EZ + 1.1))
bone("laser", "pupil", at=(0, EY, EZ + 1.2))
card("lids", "body", lid_frame(36, 36, 28, 28, dy=1), "lids", at=(0, EY, EZ + 1.3))
# the brow: a heavy plate over the eye, it slides down to shut it
part("brow", "body", [20, 4, 4], "brow", at=(0, EY + 8.0, EZ), centre=(0, EY + 7.5, EZ + 1.25), rot=(-14, 0, 0))
part("brow_ridge", "brow", [16, 2, 3], "brow", centre=(0, EY + 9.75, EZ + 0.5))
# the mouth plate under the eye
bone("jaw", "body", at=(0, 7.5, 10.0))
part("jaw_plate", "jaw", [14, 3, 4], "plate", centre=(0, 6.5, 12.5))
part("mouth_slit", "body", [12, 1.5, 1], "mouth", centre=(0, 8.25, 13.3))
bone("mouth", "body", at=(0, 7.0, 15.0))

# ======================================================================= the crown of spikes
SPIKES = [  # base (world), direction, length
    ((-9.0, 29.0, 6.0), (-0.45, 1.0, 0.1), 10.0), ((-4.5, 30.0, 7.0), (-0.2, 1.0, 0.0), 11.0),
    ((0.0, 31.5, 7.0), (0.0, 1.0, 0.05), 12.0), ((4.5, 30.0, 7.0), (0.2, 1.0, 0.0), 11.0),
    ((9.0, 29.0, 6.0), (0.45, 1.0, 0.1), 10.0),
    ((15.0, 23.0, 0.0), (1.0, 0.35, -0.2), 10.0), ((15.0, 10.0, -2.0), (1.0, -0.3, -0.3), 9.0),
    ((-15.0, 23.0, 0.0), (-1.0, 0.35, -0.2), 10.0), ((-15.0, 10.0, -2.0), (-1.0, -0.3, -0.3), 9.0),
    ((-7.0, 3.0, -3.0), (-0.4, -1.0, -0.3), 8.0), ((7.0, 3.0, -3.0), (0.4, -1.0, -0.3), 8.0),
    ((0.0, 26.0, -12.0), (0.0, 0.7, -1.0), 10.0),
]
bone("spikes", "body", at=C)
SPIKE_DIRS = []
for k, (base, d, L) in enumerate(SPIKES):
    base, d = np.array(base, float), np.array(d, float)
    d /= np.linalg.norm(d)
    SPIKE_DIRS.append(d)
    a = limb(R, f"spike_{k}", "spikes", base - d * 1.5, base + d * (L * 0.38), 2.5, "spike_base")
    b = limb(R, f"spike_{k}_mid", f"spike_{k}", a, a + d * (L * 0.34), 1.5, "spike_mid")
    limb(R, f"spike_{k}_tip", f"spike_{k}_mid", b, b + d * (L * 0.34), 1.0, "spike_tip")
    part(f"socket_{k}", "body", [4, 1, 4], "socket", at=base - d * 0.4, wrot=aim(-d), centre=base - d * 0.4)

# ======================================================================= fins and barnacles
for s in (1, -1):
    n = LR(s)
    root = M((14.5, 8.0, 4.0), s)
    part(f"fin_{n}", "body", [8, 2, 5], "plate", at=root, offset=(s * 4.0, 0, -1.0), rot=(0, s * -35, s * -20))
    web = fan_fin(22, 20, (0.5, 3.0), [(8, 0.5), (14, 1.5), (19, 4.5), (21.5, 9.0), (20, 14.0), (14, 18.5),
                                       (8, 19.5)], seed=31 + s, torn=0.6, scallop=0.3)
    card(f"fin_{n}_web", f"fin_{n}", web if s > 0 else [row[::-1] for row in web], "fin", rel=(s * 6.0, 0, -1.0),
         offset=(s * 5.5, 0, -3.5), plane="xz")
# barnacles: little chalky cones in clusters on the old plates
BARN = [(6.0, 30.0, -6.0), (7.5, 30.0, -4.5), (5.0, 30.0, -3.5), (-7.0, 30.0, 2.0), (-8.0, 30.0, 0.5),
        (-2.0, 30.0, -9.0), (-0.5, 30.0, -10.0)]
for k, (x, y, z) in enumerate(BARN):
    sz = 1.5 if k % 3 else 2.0
    part(f"barnacle_{k}", "plate_top", [sz, 1.0 if k % 2 else 1.5, sz], "barnacle", centre=(x, y + 0.5, z))
for s in (1, -1):
    for k, (y, z) in enumerate(((21.0, -9.0), (19.5, -10.5), (12.0, 5.0))):
        part(f"barnacle_{LR(s)}{k}", f"plate_{LR(s)}", [1.0, 1.5, 1.5], "barnacle", centre=M((15.25, y, z), s))

# ======================================================================= the tail: four armoured segments and a fan
TAIL = [("tail_0", [13, 12, 8]), ("tail_1", [10, 9, 8]), ("tail_2", [7, 6.5, 8]), ("tail_3", [5, 4.5, 7.5])]
parent, at = "body", np.array((0, 15.5, -17.5))
for k, (tid, size) in enumerate(TAIL):
    part(tid, parent, size, "tail", at=at, offset=(0, 0, -size[2] / 2 + 0.5), rot=(-4 if k == 0 else 3, 0, 0))
    part(f"{tid}_band", tid, [size[0] + 1, size[1] + 1, 1.5], "band", rel=(0, 0, -0.75))
    card(f"{tid}_fin", tid, spikes(int(size[2] * 2), 6, seed=60 + k), "fin", rel=(0, size[1] / 2, -size[2] / 2 + 0.5),
         offset=(0, 1.5, 0), plane="yz")
    parent, at = tid, None
    at = R.wpos(tid, (0, 0, -size[2] + 1.0))
card("tail_fin", "tail_3", fan_fin(22, 30, (0.5, 15.0), [(9, 1.0), (16, 2.5), (20.5, 8.0), (21.5, 15.0), (20.5, 22.0),
                                                         (16, 27.5), (9, 29.0)], seed=71, torn=0.7, scallop=0.3),
     "fin", rel=(0, 0, -7.0), offset=(0, 0, -5.5), plane="yz")

# part names of the round-2 design (empty bones here, so the mod's code still finds them)
keep_names(R, {"cheek_horn_l": "cheek_l", "cheek_horn_r": "cheek_r", "chin": "jaw", "teeth": "jaw",
               "teeth_front": "teeth", "teeth_l": "teeth", "teeth_r": "teeth",
               **{f"plate_top_{k}": "body" for k in range(4)},
               **{f"plate_{n}{k}": "body" for n in "lr" for k in range(3)},
               **{f"plate_low_{k}": "body" for k in range(3)}, "crest": "body", "fin_l_spine": "fin_l",
               "fin_r_spine": "fin_r",
               **{f"barnacle_{i}_{j}": "body" for i, nn in enumerate((5, 4, 7, 3, 3)) for j in range(nn)}})

# ======================================================================= palette and paint
RAMPS = ramps("elder", "mauve", "algae", "barnacle", "pupil",
              # dark prismarine: the teal-green stone under the weathered surface, deep in the seams
              prismarine=["#071012", "#0b191b", "#102326", "#162e31", "#1d3b3d", "#25494a", "#2f5858", "#3a6867",
                          "#477978"],
              # the eyeball: abyssal teal-black
              abyss=["#030607", "#060c0e", "#0a1316", "#0f1b1f", "#152429"],
              # scars: pale healed stone
              scar=["#5c6560", "#8a948c", "#b9c2b7", "#e1e7dc"],
              # glow (kept apart from every body ramp): prismarine light and molten gold
              prism=["#0b3b33", "#0f5a4b", "#167c65", "#21a184", "#3cc4a2", "#6fe2c2", "#b0f6e2", "#eafff9"],
              sungold=["#5c2c06", "#8a470b", "#b86a12", "#e0951f", "#f7c03c", "#ffdf73", "#fff2b4", "#fffbe8"])
brush = {"flow": "horizontal", "length": 2.0, "width": 0.8, "rough": 0.55, "overshoot": 0.25,
         "textures": {"elder": "stone", "mauve": "stone", "barnacle": "stone", "algae": "moss",
                      "prismarine": "stone"}}
RIM = {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.8}
CRACKS = {"id": "cracks", "op": "cracks", "scale": 5.0, "width": 0.035, "threshold": 0.55, "shift": -2.6,
          "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.2}}
# glowing cracks: light bleeding out of the stone
SEAMS = {"id": "seams", "op": "cracks", "scale": 10.0, "width": 0.013, "threshold": 0.76, "ramp": "prism",
         "tone": 3.6, "seed": 5, "post": True, "faces": ["front", "sides"]}
PLATES = {"id": "plates", "op": "scales", "shape": "square", "along": "z", "size": [4.0, 3.0], "gap": 0.5,
          "highlight": 1.4, "gradient": 1.4, "shadow": -2.4, "jitter": 0.8, "faces": ["top", "sides"]}
TEAL = {"id": "teal", "op": "patches", "scale": 2.6, "threshold": 0.66, "ramp": "prismarine", "tone": 6.4,
        "bevel": {"shadow": 1, "highlight": 1, "shadow_ramp": "prismarine", "shadow_shift": -2.0,
                  "highlight_shift": 0.8}}
GROWTH = {"id": "growth", "op": "patches", "scale": 2.2, "threshold": 0.62, "ramp": "algae", "tone": 3.8,
          "faces": ["top"], "bevel": {"shadow": 1, "highlight": 0, "shadow_ramp": "elder", "shadow_shift": -2.4}}
MOSS = {"id": "moss", "op": "drip", "ramp": "algae", "tone": 3.4, "depth": 0.12, "length": 0.3, "width": 0.6,
        "scale": 3.0, "bevel": {"shadow": 1, "highlight": 0, "shadow_ramp": "elder", "shadow_shift": -2.4}}
CHIPS = {"id": "chips", "op": "wear", "width": 1, "density": 0.22, "shift": -2.6}
MAUVE = {"id": "mauve", "op": "patches", "scale": 3.5, "threshold": 0.74, "ramp": "mauve", "tone": 4.0,
         "bevel": {"shadow": 1, "highlight": 1, "shadow_shift": -1.0, "highlight_shift": 0.8}}
RIMWEAR = {"id": "rimwear", "op": "wear", "width": 1, "density": 0.3, "ramp": "mauve", "tone": 5.0}
SPECKS = {"id": "specks", "op": "spots", "count": 6, "radius": [0.3, 0.6], "ramp": "barnacle", "tone": 6.5,
          "min_gap": 1.5, "faces": ["top", "sides"],
          "bevel": {"shadow": 1, "highlight": 0, "shadow_ramp": "elder", "shadow_shift": -2.0}}
DARK_LOW = {"id": "dark_low", "op": "gradient", "axis": "y", "amount": 1.4}
styles = {
    "armor": {"ramp": "elder", "tone": 6.4, "rim": RIM,
              "layers": [DARK_LOW, PLATES, TEAL, MAUVE, RIMWEAR, CRACKS, SPECKS, CHIPS, MOSS,
                         dict(GROWTH, threshold=0.78), SEAMS]},
    "plate": {"ramp": "elder", "tone": 7.6, "rim": dict(RIM, light_shift=2.6),
              "layers": [{"id": "groove", "op": "panel", "inset": 1, "shift": -2.2, "highlight": 1.2, "min_size": 5},
                         dict(TEAL, seed=3, threshold=0.66), dict(MAUVE, seed=3), RIMWEAR, dict(CRACKS, seed=4),
                         SPECKS, CHIPS, dict(MOSS, seed=6), dict(GROWTH, threshold=0.74), dict(SEAMS, seed=9)]},
    "plate_top": {"ramp": "elder", "tone": 7.2, "rim": dict(RIM, light_shift=2.6),
                  "layers": [{"id": "groove", "op": "panel", "inset": 1, "shift": -2.2, "highlight": 1.2,
                              "min_size": 5},
                             dict(TEAL, seed=7), RIMWEAR, dict(CRACKS, seed=8), SPECKS, CHIPS,
                             dict(GROWTH, threshold=0.68), dict(MOSS, seed=2, length=0.45)]},
    "brow": {"ramp": "elder", "tone": 6.0, "rim": dict(RIM, light_shift=2.8),
             "layers": [dict(PLATES, size=[3.0, 2.0]), dict(TEAL, seed=11), RIMWEAR, dict(CRACKS, seed=14),
                        {"id": "shade", "op": "fill", "ramp": "prismarine", "tone": 1.0, "faces": ["bottom"]}]},
    "socket": {"ramp": "prismarine", "tone": 2.0, "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.0},
               "brush": {"off": True},
               "layers": [{"id": "glow_ring", "op": "band", "axis": "y", "from": -1.01, "to": -0.2, "ramp": "prism",
                           "tone": 1.0, "faces": ["sides"]}]},
    # spikes: old horn, dark and ringed at the root, banded with teal light in the middle, a glowing crystal tip
    "spike_base": {"ramp": "mauve", "tone": 2.4, "rim": RIM, "brush": {"flow": "y"},
                   "layers": [{"id": "rings", "op": "stripes", "axis": "y", "period": 1.0, "width": 0.3,
                               "shift": -1.2}, dict(CHIPS, density=0.3)]},
    "spike_mid": {"ramp": "elder", "tone": 6.4, "rim": RIM, "brush": {"off": True},
                  "layers": [{"id": "rings", "op": "stripes", "axis": "y", "period": 1.5, "width": 0.25,
                              "ramp": "prism", "tone": 2.4}]},
    "spike_tip": {"ramp": "prism", "tone": 5.0, "light": 0.6, "brush": {"off": True},
                  "rim": {"light": 1, "dark": 1, "light_shift": 1.6, "dark_shift": -1.4},
                  "layers": [{"id": "hot", "op": "gradient", "axis": "y", "amount": -1.6}]},
    "mouth": {"ramp": "abyss", "tone": 1.0, "light": 0.2, "brush": {"off": True},
              "layers": [{"id": "glow", "op": "band", "axis": "y", "from": -0.3, "to": 0.3, "ramp": "prism",
                          "tone": 3.0, "faces": ["front"]}]},
    "tail": {"ramp": "elder", "tone": 6.4, "rim": RIM, "brush": {"flow": "z"},
             "layers": [DARK_LOW, dict(PLATES, size=[3.0, 2.0]), dict(TEAL, seed=21), MAUVE, RIMWEAR,
                        dict(CRACKS, seed=8), SPECKS, CHIPS, dict(SEAMS, seed=12, threshold=0.74)]},
    "band": {"ramp": "mauve", "tone": 3.6, "rim": RIM, "brush": {"off": True},
             "layers": [{"id": "studs", "op": "rivets", "inset": 1, "spacing": 3, "highlight": 1.4, "shadow": -1.4,
                         "min_size": 3, "ramp": "prism", "tone": 4.0}]},
    "fin": {"ramp": "mauve", "tone": 4.2, "light": 0.3, "brush": {"off": True},
            "layers": [{"id": "veil", "op": "noise", "scale": 1.5, "amount": 0.6}],
            "art_key": {"r": "elder:9", "t": "prism:5", "e": "mauve:6", "m": "mauve:5", "f": "mauve:3"}},
    "barnacle": {"ramp": "barnacle", "tone": 5.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.8,
                                                           "dark_shift": -1.6}, "brush": {"off": True},
                 "layers": [{"id": "hole", "op": "spots", "count": 1, "radius": [0.35, 0.45], "ramp": "barnacle",
                             "tone": 0.6, "faces": ["top"]},
                            {"id": "ridges", "op": "stripes", "axis": "x", "period": 1.0, "width": 0.5, "shift": -1.0,
                             "faces": ["sides"]}]},
    # the eyeball: abyssal and faintly glowing, laced with veins of light (painted by `eye_face` below)
    "eye": {"ramp": "abyss", "tone": 2.0, "light": 0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0}},
    "iris": {"ramp": "prism", "tone": 3.0, "light": 0, "brush": {"off": True},
             "art_key": {"k": "pupil:0", "0": "prism:0", "1": "prism:2", "2": "prism:3", "3": "prism:4",
                         "4": "prism:6", "t": "prism:7", "5": "sungold:2", "6": "sungold:3", "7": "sungold:4",
                         "8": "sungold:6"}},
    "pupil": {"ramp": "pupil", "tone": 0, "light": 0, "brush": {"off": True},
              "art_key": {"p": "pupil:0", "q": "sungold:0"}},
    "lids": {"ramp": "elder", "tone": 6.4, "light": 0.3, "brush": {"off": True},
             "layers": [dict(PLATES, faces=["all"]), dict(CRACKS, seed=12)],
             "art_key": {"k": "abyss:0", "l": "prism:2", "F": "elder:2", "M": "elder:10"}},
}


def eye_face(x, y, z, f):
    """The eyeball: darkest at its rim, a little lighter toward the iris, laced with thin branching veins of light."""
    if f != "front":
        return "."
    dx, dy = x, y - EY
    rr = math.hypot(dx, dy)
    a = math.atan2(dy, dx)
    vein = math.sin(a * 7.0 + rr * 0.9) + 0.5 * math.sin(a * 13.0 - rr * 1.7)
    if rr > 5.0 and vein > 1.25:
        return "V" if rr < 6.5 else "v"
    return "e" if rr < 6.6 else ("E" if rr < 7.2 else ".")


# ----------------------------------------------------------------------- runes, scars, barnacle crusts
# the guardian's runes: original angular sigils on a 5 x 7 grid ('#' a stroke)
RUNES = [
    ["..#..", ".###.", "#.#.#", "..#..", "..#..", ".#.#.", "#...#"],
    ["#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", ".###."],
    ["####.", "#..#.", "#..#.", "####.", "#.#..", "#..#.", "#...#"],
    ["..#..", ".#.#.", "#...#", ".#.#.", "..#..", "..#..", "..#.."],
    ["#.#.#", "#.#.#", ".###.", "..#..", ".###.", "#.#.#", "#.#.#"],
    ["#....", "##...", "#.#..", "#..#.", "#.#..", "##...", "#...."],
    [".###.", "#...#", "..#..", ".###.", "..#..", "..#..", "..#.."],
    ["#...#", "##.##", "#.#.#", "#...#", "#.#.#", "##.##", "#...#"],
]


def glyph(seed):
    """One of the guardian's runes as a 7 x 5 grid of 0/1."""
    g = RUNES[seed % len(RUNES)]
    return [[1 if ch == "#" else 0 for ch in row] for row in g]


def rune_band(R, pid, faces, axis_u, origin, n, seed, step=None, scale=0.5):
    """A band of `n` glowing runes carved across a part's faces: glyph cells (5 x 7 texels, columns along `axis_u`,
    rows down) from `origin` (world, the top-left of the first glyph), each next one `step` (world, default 3.5 px
    along `axis_u`) on; a glowing core ('G'), its lit edge ('g') and a dark carved outline ('c') round every stroke."""
    cells = []
    o = np.array(origin, float)
    u = np.array(axis_u, float)
    st = np.array(step, float) if step is not None else u * 3.5
    for k in range(n):
        cells.append((o + st * k, glyph(seed + k)))

    def stroke_at(x, y, z):
        p = np.array((x, y, z))
        for org, g in cells:
            d = p - org
            col = int(math.floor(float(d @ u) / scale))
            row = int(math.floor(-d[1] / scale))
            if 0 <= row < 7 and 0 <= col < 5:
                return g[row][col], g, row, col
            if -1 <= row <= 7 and -1 <= col <= 5:
                return 0, g, row, col
        return None, None, 0, 0

    def fn(x, y, z, f):
        if f not in faces:
            return "."
        v, g, row, col = stroke_at(x, y, z)
        if v is None:
            return "."
        if v:
            return "G" if (row + col) % 3 else "g"
        near = any(0 <= row + dy < 7 and 0 <= col + dx < 5 and g[row + dy][col + dx]
                   for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        return "c" if near else "."
    marks(R, pid, fn, KEY, faces=faces)


def claw_scars(x, y, z, f):
    """Three claw rakes slanting down toward the tail on the left flank shield (a pale healed groove over a dark
    gouge, ragged at the ends), and a bite crater on the right."""
    if f == "right" and x > 0:
        for k in range(3):
            z0, z1 = -9.5 + k * 0.5, 0.5 - k * 1.0
            y0 = 17.5 - k * 2.0 + (z - z1) * 0.42 + 0.25 * math.sin(z * 1.3 + k)
            if z0 < z < z1:
                if 0 <= y - y0 < 0.5:
                    return "S"
                if 0 <= y0 - y < 0.5:
                    return "d"
    if f == "left" and x < 0:
        rr = math.hypot(z + 5.0, y - 13.5)
        if 2.2 < rr < 3.0 and int(math.degrees(math.atan2(y - 13.5, z + 5.0)) / 30) % 2 == 0:
            return "s"
        if rr <= 2.2:
            return "d" if rr > 1.4 else "D"
    return "."


def brow_scar(x, y, z, f):
    """A slash over the brow, from the upper left down across the forehead."""
    if f not in ("front", "top"):
        return "."
    y0 = 26.5 - (x + 8.0) * 0.45
    if -8.0 < x < 3.0 and abs(y - y0) < 0.45:
        return "S"
    return "."


KEY = {"G": "prism:5", "g": "prism:3", "c": "prismarine:0", "S": "scar:2", "s": "scar:1", "d": "prismarine:1",
       "D": "prismarine:0", "V": "prism:2", "v": "prism:1", "e": "abyss:3", "E": "abyss:1"}
marks(R, "eye", eye_face, KEY, faces=("front",))
# runes: a band round each flank shield and across the dorsal shield, one over the brow
for s in (1, -1):
    n = LR(s)
    face = ("right",) if s > 0 else ("left",)
    # columns along the face run toward image-right: -z on the +X face, +z on the -X face
    u = (0, 0, -1.0) if s > 0 else (0, 0, 1.0)
    rune_band(R, f"plate_{n}", face, u, (s * 15.0, 20.0, 6.5 if s > 0 else -3.0), 3, seed=0 if s > 0 else 3,
              step=(0, 0, -3.5))
rune_band(R, "plate_top", ("top",), (1, 0, 0), (-5.0, 29.75, 3.5), 3, seed=6, step=(3.5, 0, 0))
marks(R, "plate_l", claw_scars, KEY, faces=("right",))
marks(R, "plate_r", claw_scars, KEY, faces=("left",))
for pid in ("brow", "brow_ridge"):
    marks(R, pid, brow_scar, KEY, faces=("front", "top"))
# barnacle crusts on the flanks and the hind
for pid, face in (("plate_l", "right"), ("plate_r", "left"), ("hind", "top")):
    p_ = next(q for q in R.P if q["id"] == pid)
    p_.setdefault("paint", {}).setdefault("stamps", []).append(
        {"face": face, "at": "bottom-left" if pid != "hind" else "top-right", "art": barnacle_cluster(12, 8, seed=7),
         "key": {"b": "barnacle:5", "B": "barnacle:7", "o": "barnacle:1", "r": "barnacle:3"}})

# ======================================================================= animation
REST = {}
SP = [f"spike_{k}" for k in range(12)]
TAILS = ["tail_0", "tail_1", "tail_2", "tail_3", "tail_fin"]
EYE_SHUT = 7.0
BROW_SHUT = pos("brow", 0, -EYE_SHUT, 0.6)


def extend(amount, which=None):
    """Slide spikes out of (or, negative, into) their sockets along their own direction."""
    out = {}
    for k in (which if which is not None else range(12)):
        d = SPIKE_DIRS[k] * amount
        out = add(out, pos(f"spike_{k}", *d))
    return out


def look(x, y):
    """The iris and the slit pupil together, moved (px) across the eye."""
    return add(pos("iris", x, y, 0), pos("pupil", x, y, 0))


def roll_keys(t0, t1, rad=2.6, n=10, start=0.25):
    """A slow menacing roll of the iris and pupil round the eye between t0 and t1 (a circle of radius `rad`)."""
    out = []
    for part_ in ("iris", "pupil"):
        ks = [[0, [0, 0, 0]], [round(t0, 3), [0, 0, 0]]]
        for k in range(1, n):
            a = 2 * math.pi * (start + k / n)
            ks.append([round(t0 + (t1 - t0) * k / n, 3), [round(rad * math.cos(a), 2), round(rad * 0.8 * math.sin(a), 2), 0]])
        ks.append([round(t1, 3), [0, 0, 0]])
        out.append(keys(part_, None, ks, ch="position"))
    return out


def flex(L, amp=1.0, cycles=1, phase=0.0):
    """The spikes flexing: each bends in turn (a wave round the crown) and its tip lags behind."""
    tr = []
    for k in range(12):
        ph = phase + k / 12.0
        tr.append(osc(f"spike_{k}", "x", 7 * amp, cycles, ph))
        tr.append(osc(f"spike_{k}", "z", 5 * amp, cycles, ph + 0.25))
        tr.append(osc(f"spike_{k}_tip", "x", 9 * amp, cycles, ph + 0.12))
    return tr


ANIM = {}
# idle: a slow, heavy hover with a sway (it rolls and yaws a little, the tail sways with follow-through), the fins
# scull, the spikes breathe in and out of their sockets and flex in a wave round the crown; once a cycle the iris and
# pupil roll slowly round the eye as the brow lowers into a glare, then a heavy blink
L = 4.0
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=[
    osc("body", None, [0, 1.0, 0], 1, 0.0, ch="position"), osc("body", "z", 4, 1, 0.3), osc("body", "x", -2, 1, 0.1),
    osc("body", "y", 3, 1, 0.55),
    wave(TAILS, "y", 11, 1, lag=0.12, growth=1.25), wave(TAILS, "x", 3, 2, lag=0.1, growth=1.2, phase=0.2),
    osc("fin_l", "z", 10, 2, 0.0), osc("fin_r", "z", -10, 2, 0.0), osc("fin_l", "y", 6, 2, 0.25),
    osc("fin_r", "y", -6, 2, 0.25),
    *[osc(f"spike_{k}", None, list(SPIKE_DIRS[k] * 0.8), 1, 0.05 * k, ch="position") for k in range(12)],
    *flex(L, 0.6, 1),
    *roll_keys(0.4, 2.6),
    keys("brow", None, [[0, [0, 0, 0]], [0.4, [0, 0, 0]], [0.9, [0, -2.2, 0.3]], [2.2, [0, -2.2, 0.3]],
                        [2.7, [0, 0, 0]], [3.2, [0, 0, 0]], [3.35, [0, -EYE_SHUT, 0.6]],
                        [3.45, [0, -EYE_SHUT, 0.6]], [3.65, [0, 0, 0]], [4.0, [0, 0, 0]]], ch="position"),
    keys("iris", None, [[0, [0, 0, 0]], [1.2, [0, 0, 0]], [1.5, [-0.06, -0.06, 0]], [2.2, [-0.06, -0.06, 0]],
                        [2.6, [0, 0, 0]], [4.0, [0, 0, 0]]], ch="scale"),
    keys("pupil", None, [[0, [0, 0, 0]], [1.2, [0, 0, 0]], [1.5, [-0.35, 0.05, 0]], [2.2, [-0.35, 0.05, 0]],
                         [2.6, [0, 0, 0]], [4.0, [0, 0, 0]]], ch="scale"),
    osc("jaw", "x", 3, 1, 0.6, bias=1),
])

# swim: the tail drives it in strong sweeps, the body counter-yaws and rolls, fins pumping, spikes drawn in and
# swept back, the eye fixed ahead
L = 1.6
ANIM["swim"] = timeline(L, [(0.0, extend(-1.5), None), (L, extend(-1.5), None)], loop=True, extra=[
    wave(TAILS, "y", 22, 1, lag=0.13, growth=1.3),
    osc("body", "y", -6, 1, 0.05), osc("body", "z", 3, 1, 0.3), osc("body", "x", 2, 2, 0.1),
    osc("fin_l", "z", 22, 1, 0.0), osc("fin_r", "z", -22, 1, 0.0), osc("fin_l", "y", 14, 1, 0.25),
    osc("fin_r", "y", -14, 1, 0.25),
    osc("body", None, [0, 0.6, 0], 2, 0.2, ch="position"),
    *flex(L, 0.5, 1, 0.3),
    osc("pupil", None, [0.8, 0.4, 0], 1, 0.3, ch="position"), osc("iris", None, [0.8, 0.4, 0], 1, 0.3, ch="position"),
])

# bubble: it draws in (swells, spikes sink, brow lifts), then spits three bubbles in quick pulses (shots at 0.45,
# 0.6 and 0.75 s from the `mouth` locator): the body jolts and contracts, the mouth plate drops, the spikes flare
INHALE = add(sc("body", 0.08, 0.1, 0.06), extend(-2.0), pos("brow", 0, 1.0, 0), r("jaw", -4), pos("body", 0, 0, -1.0),
             r("tail_0", 12), r("tail_1", 10), sc("pupil", -0.3, 0, 0))
SHOT = add(sc("body", -0.06, -0.05, -0.04), r("jaw", 28), extend(2.5), pos("body", 0, 0, -2.0), r("body", -6),
           sc("iris", 0.08, 0.08, 0))
REC = add(sc("body", 0.03, 0.03, 0.02), r("jaw", 6), extend(0.5))
ANIM["bubble"] = timeline(1.0, [(0.0, REST, None), (0.35, INHALE, "ease"), (0.45, SHOT, "out"), (0.53, REC, "ease"),
                                (0.6, SHOT, "out"), (0.68, REC, "ease"), (0.75, SHOT, "out"), (1.0, REST, "ease")],
                          extra=[shake("tail_3", 0.4, 0.9, 10, freq=8, axis=1),
                                 shake("fin_l", 0.0, 0.35, 8, freq=10, axis=2),
                                 shake("fin_r", 0.0, 0.35, -8, freq=10, axis=2)])

# stare: the telegraph (0-2.0 s): the brow lifts, the eye bulges, the slit narrows and locks dead ahead, the spikes
# slowly slide fully out and tremble harder and harder, the tail curls tight; at 2.0 s the beam fires: a recoil, then
# a rigid, quivering hold while the beam runs
WIDE = add(pos("brow", 0, 2.0, -0.3), sc("eye", 0.12, 0.12, 0), sc("pupil", -0.5, 0.05, 0), sc("iris", 0.06, 0.06, 0),
           extend(3.5), r("tail_0", 18), r("tail_1", 18), r("tail_2", 16), r("tail_3", 14), r("body", -4),
           r("fin_l", 0, 20, 20), r("fin_r", 0, -20, -20), r("jaw", -2))
FIRE = add(WIDE, r("body", 8), pos("body", 0, 0, -2.5), sc("pupil", -0.1, 0, 0), sc("eye", 0.04, 0.04, 0))
ANIM["stare"] = timeline(2.5, [(0.0, REST, None), (0.4, add(sc("pupil", 0.2, 0, 0), pos("brow", 0, 1.0, 0)), "ease"),
                               (1.5, WIDE, "ease"), (1.95, add(WIDE, r("body", -3)), "ease"), (2.05, FIRE, "out"),
                               (2.2, add(FIRE, r("body", -5), pos("body", 0, 0, 1.5)), "ease"),
                               (2.5, add(FIRE, r("body", -5), pos("body", 0, 0, 1.5)), "ease")],
                         extra=[shake("spikes", 0.6, 2.0, 2.5, freq=14, axis=2),
                                shake("body", 1.2, 2.0, 1.5, freq=16, axis=1),
                                shake("body", 2.05, 2.5, 0.8, freq=18, axis=2),
                                *[keys(p_, None, [[0, [0, 0, 0]], [0.3, [1.5, 0.5, 0]], [0.6, [0, 0, 0]],
                                                  [2.5, [0, 0, 0]]], ch="position") for p_ in ("pupil", "iris")]])

# tail_whip: a wind-up (yawed one way, the tail coiled the other, spikes out), then a full spin with the tail lashing
# straight out, and a settle
COIL = add(r("body", 0, 38, 6), r("tail_0", 0, -30), r("tail_1", 0, -32), r("tail_2", 0, -30), r("tail_3", 0, -24),
           extend(2.5), r("fin_l", 0, 0, 24), r("fin_r", 0, 0, -24), look(-2.5, 0))
LASH = add(r("body", 0, -300, -10), extend(3.5), r("tail_0", 0, 26), r("tail_1", 0, 20), r("tail_2", 0, 14),
           r("tail_3", 0, 10))
ANIM["tail_whip"] = timeline(1.0, [(0.0, REST, None), (0.4, COIL, "in_back"), (0.62, add(LASH, r("body", 0, 120)), "in"),
                                   (0.75, LASH, "out"), (1.0, r("body", 0, -360), "ease")],
                             extra=[ring("tail_fin", 0.75, 30, freq=6, decay=5, axis=1, end=1.0),
                                    ring("tail_3", 0.75, 20, freq=6, decay=5, axis=1, end=1.0)])

# death (2.0 s, the game holds the last frame): a violent shudder, the eye flaring huge as the slit blows wide and
# the iris swells, the spikes splay out of their sockets; then it convulses, rolls belly-up and sinks, the spikes
# sinking back and drooping, the tail curling, the fins going limp, the jaw falling open and the brow slamming shut
DYING = add(sc("eye", 0.2, 0.2, 0), sc("iris", 0.18, 0.18, 0), sc("pupil", 1.6, 0.1, 0), extend(4.0), r("body", -14),
            pos("brow", 0, 2.5, -0.3), r("jaw", 24), r("tail_0", -16), r("tail_1", -14), r("fin_l", 0, 0, 30),
            r("fin_r", 0, 0, -30), look(0, 1.0))
DEAD = add(r("body", 12, 24, 172), pos("body", 0, -7.0, 0), extend(-3.0), sc("pupil", 1.2, 0, 0), BROW_SHUT,
           r("tail_0", 22), r("tail_1", 26), r("tail_2", 28), r("tail_3", 24), r("fin_l", 0, 0, 44),
           r("fin_r", 0, 0, -44), r("jaw", 22), *[r(f"spike_{k}_tip", 18) for k in range(12)])
ANIM["death"] = timeline(2.0, [(0.0, REST, None), (0.25, DYING, "out"), (0.55, add(DYING, r("body", 8, -10, 18)), "ease"),
                               (1.15, add(DEAD, r("body", 0, 0, 24), pos("body", 0, 2.0, 0)), "ease"),
                               (1.55, add(DEAD, r("body", 0, 0, -6)), "ease"), (2.0, DEAD, "ease")],
                         extra=[shake("body", 0.0, 0.6, 7, freq=14, axis=2),
                                shake("body", 0.25, 1.0, 4, freq=9, axis=0),
                                shake("spikes", 0.0, 0.8, 5, freq=12, axis=0),
                                shake("eye", 0.0, 0.5, [0.06, 0.06, 0], freq=16, ch="scale"),
                                ring("tail_3", 1.15, 16, freq=4, decay=4, axis=0, end=2.0),
                                ring("fin_l", 1.15, 12, freq=3, decay=4, axis=2, end=2.0),
                                ring("fin_r", 1.15, -12, freq=3, decay=4, axis=2, end=2.0)])

for clip in ANIM.values():
    clip["grounded"] = False

spec = {
    "name": "Elder Guardian",
    "description": "The Winterworks Elder Guardian boss: an ancient armoured guardian of weathered prismarine plates "
                   "carved with glowing runes and split by glowing cracks, moss-hung, barnacled and scarred, one huge "
                   "stylised eye (a glowing iris of teal and molten gold rings round a black slit pupil) under a heavy "
                   "brow, a crown of twelve extendable spikes with glowing crystal tips, armoured fins and a tail of "
                   "four segments ending in a torn fan. Minecraft pixel units, density 2: exports 1:1 to a vanilla "
                   "entity model.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "grounded": False,
    "budget": {"tris": 1600, "colors": 112},
    "light": LIGHT,
    "brush": brush,
    "minecraft": {"fps": 20, "glow_ramps": ["prism", "sungold"]},
    "render": {"background": "#0f2a30", "hero": [34, 16], "shadow": 0.4},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "elder_guardian.json")
    rest_on_ground(spec["parts"], DENSITY)
    dump(spec, out)
