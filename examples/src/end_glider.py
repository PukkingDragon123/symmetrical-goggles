"""Builds examples/end_glider.json: the End Glider, the asteroid glider (Winterworks "Living End" gear; 3D everywhere).

    python examples/src/end_glider.py examples/end_glider.json
    python examples/src/end_glider.py --heat mods/winterworks/src/main/resources/assets/winterworks/textures/entity

Exported into the mod with a fixed hash seed (PYTHONHASHSEED=0), then its red-hot overlay drawn from the export:

    python -m lowpix mc export examples/end_glider.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/end_glider
    python examples/src/end_glider.py --heat mods/winterworks/src/main/resources/assets/winterworks/textures/entity

The asteroid glider (mods/winterworks/docs/ROUND_2.md section 3.3): wings of floating asteroid and meteorite fragments
held together by glowing violet energy membranes, under a rocky handle bar. The bar is a rough length of meteorite
crust with knuckled ends, its grips bound in dark hide strapped with violet energy; two crusted struts rise from it in
an A to the keel, a long asteroid with a glowing violet core crystal set in its nose. Each wing is a chain of
meteorite fragments along the leading edge (big at the root, small at the tip, each tilted its own way, cracked with
glowing violet seams) and a few smaller ones scattered behind, with a sheet of violet energy stretched between them:
translucent, threaded with glowing filaments that run from the root to every fragment, bright where it clings to the
rock and scalloped between the fragments of the trailing edge like a bat's wing. A smaller hindwing lobe of energy
with three fragments trails each wing. At each wing root a little vent (a glowing crystal in a ring of energy) turns;
its plume (a halo and a trail streaming back) breathes in flight and blazes when boosting.

The hands hold the bar at the root joint, which sits at lowpix (0, 24, 0) = Minecraft model (0, 0, 0), the grips at
x = +-4 on it; the glider rises above it (lowpix +Y, Minecraft -Y) and flies toward lowpix +Z (Minecraft -Z). Units
are Minecraft pixels, density 2 (two texels per pixel: the rock needs the grain), every box a whole number of texels.
The membranes, vent rings and plumes are cards; the membranes are alpha parts (0.6 opacity: draw them translucent).

Contract (mods/winterworks/docs/END_UPDATE.md section 12, ROUND_2.md section 3.3). Bones: frame (root: keel, core,
chips), handle (bar, grips, struts), wing_l, wing_r (hinged at the keel; each holds its membrane fore_l/r, its
fragments frag_l_0..7 / frag_r_0..7, and the hind_* joint with the hindwing membrane hind_l_m / hind_r_m and the
fragments hfrag_l_0..2 / hfrag_r_0..2, which lags a little behind each beat), jet_l, jet_r (the vents at the wing
roots, which turn), jet_flame_l, jet_flame_r (their plumes; small and breathing in flap, big and long in boost). The
mod's renderer drifts every frag_* and hfrag_* part away from its wing root as the charge runs down (their pivots are
their centres), fades the membranes and dims the glow, and lays the red-hot overlay (`end_glider_heat.png`, drawn by
--heat from the exported texture: molten rims and seams on the rock, a red glow through the membranes) over it as
the glider heats up. Glow: membrane filaments and rims, the rock's seams, the core crystal, vents and plumes (ramps
vein, crying). Clips: flap (0.8 s loop: one gentle beat, the hindwings following through, the fragments bobbing on
the energy each at its own phase, the vents turning, the plumes breathing), boost (0.4 s loop: quicker, shallower
beats with the wings swept back, the fragments pulled tight, the vents turning twice as fast, the plumes blazing).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_vanilla_kit import (LIGHT, ROOT, Rig, Canvas, card_style, dump, keys, mirror_art, osc, ramps, skin,  # noqa: E402
                             spin)

D = 2                         # density: two texels per pixel
R = Rig(density=D, bone_style="crust")
part, bone, card = R.part, R.bone, R.card

G = 24.0                      # the grip line (Minecraft y = 0)
HY = G + 10.0                 # the keel
bone("frame", None, at=(0, G, 0))


def mirror_rot(rot, s):
    """A rotation for side s (+1 left, -1 right): mirrored across X."""
    rx, ry, rz = rot
    return (rx, ry * s, rz * s)


# ======================================================================= the rocky handle bar and its struts
bone("handle", "frame", at=(0, G, 0))
part("bar", "handle", [12, 2, 2], "crust", centre=(0, G, 0))
part("bar_lump", "bar", [3, 2.5, 2.5], "crust", centre=(0.5, G + 0.25, 0.0), rot=(8, 14, -6))
STRUT_X = 2.5
for s, n in ((1, "l"), (-1, "r")):
    part(f"grip_{n}", "handle", [3, 2.5, 2.5], "grip", centre=(s * 4.0, G, 0))
    part(f"knuckle_{n}", "bar", [2.5, 3, 3], "crust", centre=(s * 6.5, G + 0.2, 0.1), rot=mirror_rot((18, 30, 12), s))
    # the struts: crusted rock rods in an A from the bar up to the keel, a band of energy round the middle
    top = np.array((s * 1.0, HY - 1.5, 0.0))
    bot = np.array((s * STRUT_X, G + 1.0, 0.0))
    d = top - bot
    L = round(float(np.linalg.norm(d)) * D) / D
    part(f"strut_{n}", "handle", [1.5, L, 1.5], "strut", at=tuple(bot), offset=(0, L / 2, 0),
         rot=(0, 0, s * math.degrees(math.atan2(abs(d[0]), d[1]))))
    part(f"strut_band_{n}", f"strut_{n}", [2, 1, 2], "band", rel=(0, L * 0.5, 0))

# ======================================================================= the keel: a long asteroid with a glowing core
part("keel", "frame", [3.5, 2.5, 8], "crust", centre=(0, HY, -0.5), rot=(4, 0, 3))
part("keel_cap", "keel", [2.5, 2, 3], "crust", centre=(0.3, HY + 1.4, -1.5), rot=(-6, 18, -10))
part("keel_tail", "keel", [2, 2, 3], "crust", centre=(-0.2, HY - 0.2, -5.0), rot=(12, -20, 8))
part("core", "keel", [2, 2, 2], "core", centre=(0, HY + 0.5, 3.6), rot=(35.264, 45, 0))
part("core_chip", "keel", [1.5, 1.5, 1.5], "crust", centre=(1.4, HY - 1.2, 3.0), rot=(30, 20, 40))
part("keel_chip", "keel", [1.5, 1, 1.5], "crust", centre=(-1.5, HY + 1.0, 1.0), rot=(-25, 40, 15))

# ======================================================================= the wings: fragments and energy
# Wing coordinates (px, left wing): x out from the wing joint, z forward (+Z); the membrane lies in the plane y = 0.
# Fragments: (x, z, y, size, rotation). The leading edge first (root to tip), then the trailing scatter.
FRAGS = [(3.0, 3.4, 0.4, (4.5, 2.5, 3), (14, 8, -10)),
         (7.6, 3.9, 0.3, (4, 2, 2.5), (-12, -14, 8)),
         (11.8, 3.4, 0.1, (3.5, 2, 2), (18, -22, 14)),
         (15.6, 2.3, 0.0, (3, 1.5, 2), (-16, -32, -12)),
         (19.0, 0.4, -0.1, (2.5, 1.5, 1.5), (28, -48, 22)),
         (9.0, -1.8, 0.1, (2.5, 1.5, 2), (36, 24, 12)),
         (14.0, -2.6, 0.0, (2, 1, 1.5), (22, 52, 34)),
         (4.6, -3.6, 0.1, (2.5, 1.5, 1.5), (-24, 64, 16))]
# a chip broken off each fragment, still clinging to it: (dx, dy, dz) from its centre (fragment frame), size, rotation
CHIPS = {0: ((1.6, 1.0, -0.8), (2, 1.5, 1.5), (30, 40, 20)), 1: ((-1.4, -0.8, 0.9), (1.5, 1.5, 1.5), (40, 15, 35)),
         2: ((1.2, 0.8, 0.6), (1.5, 1, 1.5), (-30, 30, 25)), 3: ((-0.9, -0.6, -0.7), (1, 1, 1), (25, 45, 40)),
         5: ((0.9, 0.6, 0.5), (1, 1, 1), (45, 30, 10)), 7: ((-1.0, 0.5, -0.4), (1, 1, 1), (20, 50, 35))}
LEAD = 5                      # the first five run along the leading edge
# the forewing's outline (wing coordinates), clockwise from the root's front: out along the leading edge just in
# front of the fragments, round the tip, and back along a trailing edge scalloped between the fragments
FORE_OUT = [(0.2, 4.6), (4.0, 5.4), (8.0, 5.6), (12.0, 5.0), (16.0, 3.8), (19.5, 1.8), (21.0, 0.2), (20.0, -0.8),
            (17.2, -1.0), (14.6, -3.8), (13.4, -3.6), (11.4, -1.4), (9.6, -3.0), (8.4, -3.0), (7.0, -1.2),
            (5.4, -4.8), (3.8, -4.8), (1.2, -3.2), (0.2, -1.6)]
# the hindwing (its own joint: rel (0.5, -0.3, -3.0) from the wing's): fragments and a rounded lobe ending in a tail
HFRAGS = [(3.0, -1.6, 0.2, (2.5, 2, 2), (15, 30, -12)),
          (7.5, -4.4, 0.1, (2, 1.5, 2), (-25, 15, 20)),
          (10.6, -7.6, 0.0, (1.5, 1.5, 1.5), (35, 40, 10))]
HIND_OUT = [(0.0, 1.0), (4.5, 1.2), (8.5, -0.6), (11.2, -3.6), (12.4, -7.0), (11.4, -9.2), (9.2, -7.6),
            (6.6, -6.4), (3.6, -4.6), (1.0, -2.6)]


def membrane_art(outline, frags, seed, lead=None):
    """The energy membrane between the fragments, as card art (plane xz, left wing): column 0 at the joint, row 0 the
    back edge. 'm' membrane, 'r' its glowing rim, 'R' the bright rim where it clings to the rock, 'e' filaments from
    the root to each fragment (and between the leading fragments), 'E' their bright roots, 's' sparkles. Returns the
    art and the card's offset (its centre, in wing coordinates)."""
    xs, zs = [p[0] for p in outline], [p[1] for p in outline]
    x0, x1 = 0.0, math.ceil(max(xs) + 0.5)
    z0, z1 = math.floor(min(zs) - 0.5), math.ceil(max(zs) + 0.5)
    W, H = int((x1 - x0) * D), int((z1 - z0) * D)
    c = Canvas(W, H)
    tx = lambda p: ((p[0] - x0) * D, (p[1] - z0) * D)   # noqa: E731  wing (x, z) -> texel (col, row)
    c.shape([tx(p) for p in outline], "m")
    rng = np.random.default_rng(seed)
    root = tx((0.6, 0.4))
    ends = [tx((f[0], f[1])) for f in frags]
    for e in ends:   # filaments fan from the root to each fragment, bowing a little
        mid = ((root[0] + e[0]) / 2 + rng.uniform(-1, 1), (root[1] + e[1]) / 2 + rng.uniform(-1.5, 1.5))
        c.curve([root, mid, e], "e", where="m")
    if lead:
        c.curve(ends[:lead], "e", where="me")
    for k in range(3):   # a few loose threads off the filaments toward the trailing edge
        a = ends[min(len(ends) - 1, 1 + 2 * k)]
        b = (a[0] + rng.uniform(-4, 4), a[1] - rng.uniform(5, 9))
        c.curve([a, b], "e", where="m")
    c.edge("me", "r")
    for e, f in zip(ends, frags):   # bright where the energy clings to the rock
        rad = (max(f[3][0], f[3][2]) * 0.5 + 0.6) * D
        c.disc(e[0], e[1], rad, "R", where="r")
        c.disc(e[0], e[1], 1.6, "E", where="me")
    c.disc(root[0], root[1], 2.2 * D * 0.5, "E", where="mer")
    for _ in range(int(W * H * 0.012)):
        x, y = int(rng.integers(0, W)), int(rng.integers(0, H))
        c.put(x, y, "s", where="m")
    art = c.rows()
    return art, ((x0 + x1) / 2, (z0 + z1) / 2)


FORE_ART, FORE_C = membrane_art(FORE_OUT, FRAGS, 11, lead=LEAD)
HIND_ART, HIND_C = membrane_art(HIND_OUT, HFRAGS, 23, lead=3)
WY = HY + 0.6
for s, n in ((1, "l"), (-1, "r")):
    w = bone(f"wing_{n}", "keel", at=(s * 1.5, WY, 1.0), rot=(0, 0, s * 10))
    card(f"fore_{n}", w["id"], FORE_ART if s > 0 else mirror_art(FORE_ART), f"membrane_{n}", plane="xz",
         offset=(s * FORE_C[0], 0, FORE_C[1]))
    for k, (x, z, y, size, rot) in enumerate(FRAGS):
        part(f"frag_{n}_{k}", w["id"], list(size), "rock" if k % 3 else "rock_seam", rel=(s * x, y, z),
             rot=mirror_rot(rot, s))
        if k in CHIPS:
            (dx, dy, dz), csize, crot = CHIPS[k]
            part(f"frag_{n}_{k}_chip", f"frag_{n}_{k}", list(csize), "rock", rel=(s * dx, dy, dz),
                 rot=mirror_rot(crot, s))
    hb = bone(f"hind_{n}", w["id"], rel=(s * 0.5, -0.3, -3.0), rot=(0, s * 8, s * -4))
    card(f"hind_{n}_m", hb["id"], HIND_ART if s > 0 else mirror_art(HIND_ART), f"membrane_{n}", plane="xz",
         offset=(s * HIND_C[0], 0, HIND_C[1]))
    for k, (x, z, y, size, rot) in enumerate(HFRAGS):
        part(f"hfrag_{n}_{k}", hb["id"], list(size), "rock_seam" if k == 0 else "rock", rel=(s * x, y, z),
             rot=mirror_rot(rot, s))


# ======================================================================= the vents and their plumes
def upscale(art, k=D):
    return ["".join(ch * k for ch in row) for row in art for _ in range(k)]


RING = ["..aaaa..",          # a ring of energy round the vent crystal; four-fold symmetric, so a quarter turn loops
        ".abbbba.",
        "ab....ba",
        "ab....ba",
        "ab....ba",
        "ab....ba",
        ".abbbba.",
        "..aaaa.."]
HALO = upscale(["...b...",
                ".a...a.",
                ".......",
                "b.....b",
                ".......",
                ".a...a.",
                "...b..."])
TRAIL = upscale([".a.",              # a comet trail, row 0 the far (back) end, the last row next to the vent
                 ".a.",
                 ".a.",
                 "aba",
                 "bcb",
                 "cdc"])
TRAIL_LEN = len(TRAIL) / D
TRAIL_V = ["".join(TRAIL[len(TRAIL) - 1 - j][x] for j in range(len(TRAIL))) for x in range(len(TRAIL[0]))]
VENT = (2.6, 1.2)                    # px out from the wing joint, px forward
for s, n in ((1, "l"), (-1, "r")):
    rel = (s * VENT[0], 0.9, VENT[1])
    bone(f"jet_{n}", f"wing_{n}", rel=rel)
    part(f"vent_{n}", f"jet_{n}", [1.5, 1.5, 1.5], "core", rel=(0, 0, 0), rot=(35.264, 45, 0))
    card(f"ring_{n}", f"jet_{n}", RING, "ring", plane="xz")
    f = bone(f"jet_flame_{n}", f"wing_{n}", rel=rel)
    for side, dy in (("", 0.2), ("_under", -0.2)):
        card(f"flare_{n}{side}", f["id"], HALO, "flare", plane="xz", rel=(0, dy, 0))
        card(f"flare_{n}_trail{side}", f["id"], TRAIL, "flare", plane="xz", rel=(0, dy * 1.3, 0),
             offset=(0, 0, -1.5 - TRAIL_LEN / 2))
    card(f"flare_{n}_trail_v", f["id"], TRAIL_V, "flare", plane="yz", offset=(0, 0, -1.5 - TRAIL_LEN / 2))

# ======================================================================= palette and paint
RAMPS = ramps("crying", "meteor")
# violet energy, deep to bright (the membrane's body: translucent, not a glow)
RAMPS["energy"] = ["#13072a", "#1f0c42", "#2d125c", "#3d1977", "#4f2392", "#6230ab", "#7843c2", "#9160d6", "#ad83e6",
                   "#cfb0f3"]
# the glows: filaments and rims (violet-white light)
RAMPS["vein"] = ["#5d2bbf", "#7d45e0", "#a06df5", "#c39bff", "#e3cdff", "#faf3ff"]
# dark hide on the grips
RAMPS["hide"] = ["#120b10", "#1c1218", "#281a22", "#35232d", "#433039", "#533e47"]


def membrane_style(s):
    g = 1.0 if s > 0 else -1.0            # card x runs root -> tip on the left wing, tip -> root on the right
    return card_style("energy", 3.0, {"r": "vein:3", "R": "vein:5", "e": "vein:3", "E": "vein:5", "s": "vein:4"},
                      light=0.2, grain=0.6, dither=0.3,
                      layers=[{"id": "root_glow", "op": "gradient", "axis": "x", "amount": -0.8 * g},
                              {"id": "swirl", "op": "patches", "scale": 1.2, "threshold": 0.6, "shift": 1.4},
                              {"id": "swirl_deep", "op": "patches", "scale": 0.9, "threshold": 0.66, "shift": -1.2}])


CRUST = dict(grain=0.7, grain_scale=1.0, lip=1.8, shade=-1.3, dark_low=0.6)
PITS = {"id": "pits", "op": "speckle", "density": 0.06, "shift": -1.6}
GLINT = {"id": "glints", "op": "speckle", "density": 0.03, "shift": 2.2}
SCORCH = {"id": "scorch", "op": "patches", "scale": 1.6, "threshold": 0.62, "shift": -0.9}


def crack(axis, phase, tone=3.6, zig=(0.9, 1.5)):
    """One jagged crack of violet light across each face (a single zigzag stripe: the period outruns the face)."""
    return {"id": f"crack_{phase}", "op": "stripes", "axis": axis, "period": 9.0, "width": 0.07, "phase": phase,
            "zigzag": list(zig), "zig_axis": "around", "ramp": "crying", "tone": tone}


styles = {
    # meteorite crust: scorched warm black-brown, pitted, cool glints, one faint violet crack
    "crust": skin("meteor", 3.9, layers=[SCORCH, PITS, GLINT, crack([1, 0.3, 0.2], 2.0, 3.0)], **CRUST),
    # the wing fragments: crust split by cracks with the energy glowing through
    "rock": skin("meteor", 4.2, layers=[SCORCH, PITS, GLINT, crack([1, 0.5, 0.3], 3.0)], **CRUST),
    "rock_seam": skin("meteor", 4.0, layers=[SCORCH, PITS, GLINT, crack([0.3, 1, 0.2], 4.5, 3.8),
                                             crack([1, -0.4, 0.5], 1.0, 3.2, (0.7, 1.2))], **CRUST),
    "strut": skin("meteor", 3.4, layers=[PITS, {"id": "seam", "op": "band", "axis": "x", "from": -0.15, "to": 0.15,
                                                "ramp": "crying", "tone": 3.0, "faces": ["front", "back"]}], **CRUST),
    # a band of energy cinched round each strut
    "band": skin("crying", 4.0, grain=0.4, light=0.3, lip=1.2, shade=-1.0, clusters=False, dark_low=0),
    # the grips: dark hide, strapped with violet energy
    "grip": skin("hide", 3.0, grain=0.6, lip=1.2, shade=-1.0, clusters=False, dark_low=0, layers=[
        {"id": "wrap", "op": "stripes", "axis": [1, 0.6, 0], "period": 1.5, "width": 0.35, "ramp": "crying",
         "tone": 3.6}]),
    # the core and vent crystals: violet light, white at the heart
    "core": skin("crying", 4.8, grain=0.5, light=0.3, lip=1.4, shade=-1.6, clusters=False, dark_low=0),
    "membrane_l": membrane_style(1),
    "membrane_r": membrane_style(-1),
    "ring": card_style("crying", 4, {"a": "crying:3", "b": "crying:6"}, light=0, grain=0),
    "flare": card_style("crying", 4, {"a": "crying:2", "b": "crying:4", "c": "crying:6", "d": "crying:7"},
                        light=0, grain=0),
}

# ======================================================================= clips
L_FLAP, L_BOOST = 0.8, 0.4
ALL_FRAGS = [(f"frag_{n}_{k}", k) for n in "lr" for k in range(len(FRAGS))] + \
            [(f"hfrag_{n}_{k}", k + 8) for n in "lr" for k in range(len(HFRAGS))]


def beat(length, amp, sweep, bias, hind_amp, feather):
    """One wing beat per loop: a quicker down-stroke, a slower recovery; the hindwing follows through a beat-
    fraction late; the wings feather (twist) through the stroke."""
    tr = []
    for s, n in ((1, "l"), (-1, "r")):
        tr += [{"part": f"wing_{n}", "channel": "rotation", "ease": "smooth", "keys": [
                   [0, [0, s * sweep, s * (bias + amp)]], [round(length * 0.4, 4), [0, s * sweep, s * (bias - amp)]],
                   [length, [0, s * sweep, s * (bias + amp)]]]},
               osc(f"wing_{n}", "x", feather, 1, 0.1),
               osc(f"hind_{n}", "z", s * hind_amp, 1, 0.12),
               osc(f"hind_{n}", "x", feather * 0.6, 2, 0.3)]
    return tr


def bob(amp, cycles):
    """Every fragment floats on the energy: a small bob and tumble, each at its own phase."""
    tr = []
    for pid, k in ALL_FRAGS:
        ph = (k * 0.37) % 1.0
        tr += [osc(pid, None, [0, amp, 0], cycles, ph, ch="position"),
               osc(pid, None, [amp * 6, amp * 9, amp * 5], cycles, (ph + 0.25) % 1.0)]
    return tr


def flare(length, size, stretch, pulse, cycles, sweep=0.0):
    """The vents' plumes: scaled (`size` across, `size + stretch` along the trail), breathing by `pulse`, and turned
    against the wings' sweep so the trails always stream straight back."""
    tr = []
    for k, (s, n) in enumerate(((1, "l"), (-1, "r"))):
        tr += [{"part": f"jet_flame_{n}", "channel": "scale", "ease": "linear",
                "keys": [[0, [size, 0, size + stretch]], [length, [size, 0, size + stretch]]]},
               osc(f"jet_flame_{n}", None, [pulse, 0, pulse * 2.0], cycles, 0.25 * k, ch="scale")]
        if sweep:
            tr.append(keys(f"jet_flame_{n}", "y", [[0, -s * sweep], [length, -s * sweep]], ease="linear"))
        round_ = round((1.0 + size) / (1.0 + size + stretch) - 1.0, 4)
        for side in ("", "_under"):
            tr.append(keys(f"flare_{n}{side}", None, [[0, [0, 0, round_]], [length, [0, 0, round_]]], ease="linear",
                           ch="scale"))
    return tr


ANIM = {
    "flap": {"length": L_FLAP, "loop": True, "tracks":
             beat(L_FLAP, amp=12, sweep=0, bias=1, hind_amp=5, feather=4)
             + flare(L_FLAP, 0.0, 0.1, 0.1, 2)
             + bob(0.3, 1)
             + [spin("jet_l", L_FLAP, 0.25), spin("jet_r", L_FLAP, -0.25),
                osc("frame", None, [0, 0.3, 0], 1, 0.55, ch="position"),
                osc("core", None, [0.08, 0.08, 0.08], 2, 0.0, ch="scale")]},
    "boost": {"length": L_BOOST, "loop": True, "tracks":
              beat(L_BOOST, amp=8, sweep=22, bias=4, hind_amp=4, feather=3)
              + flare(L_BOOST, 0.7, 2.6, 0.18, 2, sweep=22)
              + bob(0.1, 1)
              + [spin("jet_l", L_BOOST, 0.25), spin("jet_r", L_BOOST, -0.25),
                 osc("frame", None, [0, 0.15, 0], 1, 0.55, ch="position"),
                 osc("core", None, [0.15, 0.15, 0.15], 2, 0.0, ch="scale")]},
}

MEMBRANES = [f"fore_{n}" for n in "lr"] + [f"hind_{n}_m" for n in "lr"]
GLOW = [f"vent_{n}" for n in "lr"] + ["core"]
spec = {
    "name": "End Glider",
    "description": "The Winterworks End Glider, the asteroid glider: wings of floating meteorite fragments held "
                   "together by glowing violet energy membranes, under a rocky handle bar with hide-bound grips and "
                   "a keel of asteroid with a glowing core crystal; at each wing root a turning energy vent whose "
                   "plume blazes when boosting. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 700, "colors": 72},
    "light": dict(LIGHT, gradient=0.3, ao=0.0),
    "minecraft": {"fps": 24, "glow_parts": GLOW, "glow_ramps": ["vein", "crying"],
                  "alpha_parts": {m: 0.6 for m in MEMBRANES}},
    "render": {"background": "#2a2735", "hero": [-30, 26], "shadow": 0.3},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}


# ======================================================================= the red-hot overlay
HEAT = ["#3a0806", "#6e1206", "#a8240a", "#d8461a", "#f5762c", "#ffa646", "#ffd27a", "#fff3c8"]


def heat_texture(tex_dir):
    """end_glider_heat.png from the exported end_glider.png (same box-UV layout): drawn additively by the mod, scaled
    by the glider's heat. Rock glows molten along its lit edges and seams and smoulders red in its pits; the energy
    membranes and vents burn orange-red. Quantised to HEAT, no blur."""
    from PIL import Image
    src = Image.open(os.path.join(tex_dir, "end_glider.png")).convert("RGBA")
    A = np.asarray(src).astype(float)
    rgb, a = A[..., :3] / 255.0, A[..., 3]
    lum = rgb @ np.array([0.3, 0.55, 0.15])
    violet = (rgb[..., 2] > rgb[..., 1] + 0.15) & (rgb[..., 0] > rgb[..., 1])
    # rock: brighter texels (lit lips, glints) glow hotter; violet seams and energy glow hottest
    t = np.clip((lum - 0.06) / 0.32, 0, 1) * 4.2 + 1.0
    t = np.where(violet, 3.0 + np.clip(lum * 6, 0, 3.5), t)
    yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]]
    t += ((xx * 7 + yy * 13) % 5 == 0) * 0.8                         # a sparse ember grain (fixed, not noise soup)
    idx = np.clip(np.round(t), 0, len(HEAT) - 1).astype(int)
    cols = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in HEAT], np.uint8)
    out = np.zeros(A.shape, np.uint8)
    out[..., :3] = cols[idx]
    out[..., 3] = np.where(a > 0, 255, 0)
    out[a == 0] = 0                                                  # additive: clear texels must add nothing
    Image.fromarray(out, "RGBA").save(os.path.join(tex_dir, "end_glider_heat.png"))
    print("heat overlay:", os.path.join(tex_dir, "end_glider_heat.png"))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--heat":
        heat_texture(sys.argv[2])
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "end_glider.json")
        dump(spec, out)
