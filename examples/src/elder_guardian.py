"""Builds examples/elder_guardian.json: the Elder Guardian boss (Winterworks, Tides & Treasures, round 2).

    python examples/src/elder_guardian.py examples/elder_guardian.json

An ancient sea beast in the Monster Hunter mould, built from boxes at **density 2** (two texels per Minecraft pixel):
a massive, armoured body under overlapping shingle plates of aged prismarine stone (each tilted on its neighbour,
chipped, cracked, crusted with moss that runs down the flanks); **one giant fantasy eye** filling the face (a
glowing iris of concentric rings and fibres, teal outside, molten gold round a black slit pupil) set deep between
two armoured cheek plates under a massive forehead plate (`brow`: it slides down over the eye to shut it) and over a
toothed jaw; a crown of twelve curved horn-spikes (`spike_0..11`) that slide out of their sockets; a torn fin crest
down the spine; broad spined pectoral fins; a tail of four armour-ringed segments ending in a ragged fan. Old wounds:
three long claw scars across the left flank, a slash over the brow, a bite wound on the right flank healed into a
crater of barnacles, chipped plates, and barnacle clusters spreading over the back.

Units are Minecraft pixels (16 per block). Every box is a whole number of texels, so the model exports 1:1 to a
vanilla entity model:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/elder_guardian.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/elder_guardian

Drawn at scale 1.0. Faces +Z, the lowest point at y = 0, "left" is +X; the root (body) pivots in the middle of the
body.

Contract (mods/winterworks/docs/OCEAN_UPDATE.md sections 6 and 12): bones body, eye, pupil, spikes (spike_0..11 with
spike_k_mid / spike_k_tip; their outward directions are unchanged), tail_0..3, fin_l, fin_r. Extra joints: brow (the
forehead plate: it slides down EYE_H = 10 px to shut the eye), lids (the lower lid), jaw (the toothed lower jaw),
tail_fin, fin_l_web / fin_r_web, crest, and the locators `mouth` (bubbles spawn here, in front of the jaw) and `laser`
(the stare's beam starts here, on the pupil). The eye is 16 x 10 px, the pupil a slit 2 x 9 px (scale it < 1 to
contract). Clips: idle 4.0, swim 1.6 (loops), bubble 1.0 (shots at 0.45, 0.6, 0.75 s), stare 2.5 (the telegraph runs
0-2.0 s, the beam fires at 2.0 s), tail_whip 1.0 (wind-up to 0.4 s, the spin 0.4-0.75 s), death 2.0. Glow: ramps
`prism` and `sungold` (the iris). Part names from the earlier designs that are no longer drawn stay as empty bones.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_kit import Canvas  # noqa: E402
from sea_life_kit import (LIGHT, LR, M, ROOT, Rig, add, card_style, combine, dump, flat, frame_from,  # noqa
                          keep_names, keys, limb1, local_marks, marks, mottle, osc, pos, r, ramps, rest_on_ground,
                          ring, sc, shake, smooth_field, swirls, timeline, wave)

DENSITY = 2
R = Rig(density=DENSITY, bone_style="flesh")
part, bone, card = R.part, R.bone, R.card
T = 1.0 / DENSITY


def q(v):
    return max(T, round(float(v) * DENSITY) / DENSITY)


# ======================================================================= body: a massive armoured block
C = np.array((0.0, 20.0, 0.0))
BW, BH, BD = 30, 26, 30                 # the core: x -15..15, y 7..33, z -15..15
part("body", None, [BW, BH, BD], "flesh", at=C, centre=C)
FRONT = C[2] + BD / 2                    # z 15

# the face: a giant eye between armoured cheeks, under a massive forehead plate, over a toothed jaw
EYE_W, EYE_H = 16, 10
EY = 19.0                                # the eye's centre height
EZ = FRONT + 1.0                         # the eye's surface (recessed 2 px behind the cheeks and brow)
part("eye", "body", [EYE_W, EYE_H, 1], "eye", at=(0, EY, EZ), centre=(0, EY, EZ - 0.5))


def slit(w, h):
    """A slit pupil: a vertical lens, widest in the middle, a 1-texel point at each end."""
    rows = []
    for j in range(h):
        t = abs((j + 0.5) / h * 2 - 1)
        half = max(0.5, (w / 2) * math.sqrt(max(0.0, 1 - t ** 2.2)))
        rows.append("".join("p" if abs(i + 0.5 - w / 2) < half else "." for i in range(w)))
    return rows


card("pupil", "eye", slit(4, 18), "pupil", at=(0, EY, EZ + 0.05))
bone("laser", "pupil", at=(0, EY, EZ + 0.1))
# the lower lid: a heavy rim under the eye
part("lids", "body", [EYE_W + 2, 2, 3], "plate_dark", at=(0, EY - EYE_H / 2 - 1, FRONT), centre=(0, EY - EYE_H / 2 - 1,
                                                                                                  FRONT + 1.5))
# the forehead plate (`brow`): it slides EYE_H down over the eye to shut it; a horned ridge on its front edge
BROW_Y0 = EY + EYE_H / 2
part("brow", "body", [EYE_W + 4, EYE_H, 4], "brow", at=(0, BROW_Y0, FRONT),
     centre=(0, BROW_Y0 + EYE_H / 2, FRONT + 1.5))
part("brow_ridge", "brow", [EYE_W + 2, 2.5, 3], "plate", at=(0, BROW_Y0 + EYE_H - 1, FRONT + 3),
     centre=(0, BROW_Y0 + EYE_H - 0.5, FRONT + 3.5), rot=(-14, 0, 0))
for s in (1, -1):
    n = LR(s)
    part(f"cheek_{n}", "body", [5, 15, 5], "plate", at=M((EYE_W / 2 + 2.5, EY - 0.5, FRONT), s),
         centre=M((EYE_W / 2 + 2.5, EY - 0.5, FRONT + 1.5), s), rot=(0, s * 14, s * -4))
    # a jagged horn swept back from each cheek
    limb1(R, f"cheek_horn_{n}", f"cheek_{n}", M((EYE_W / 2 + 4.0, EY + 5.0, FRONT + 2.0), s),
          M((EYE_W / 2 + 10.0, EY + 8.5, FRONT - 6.0), s), 2.5, "horn")
# the jaw: a heavy toothed lower jaw under the eye (the bubbles come out of the mouth)
bone("jaw", "body", at=(0, EY - EYE_H / 2 - 2, FRONT - 4))
part("jaw_plate", "jaw", [EYE_W + 4, 5, 9], "plate", centre=(0, EY - EYE_H / 2 - 4.5, FRONT + 0.5))
part("chin", "jaw", [EYE_W - 2, 2, 4], "plate_dark", centre=(0, EY - EYE_H / 2 - 7.5, FRONT + 2.0), rot=(10, 0, 0))
MOUTH_Y = EY - EYE_H / 2 - 2
part("mouth_slit", "body", [EYE_W, 1, 2], "mouth", centre=(0, MOUTH_Y + 0.5, FRONT + 1))
bone("mouth", "body", at=(0, MOUTH_Y - 0.5, FRONT + 6))


def fangs(w, h, seed, up=True):
    """A row of crooked fangs: 2-texel roots, some long, some broken."""
    rng = random.Random(seed)
    rows = [["."] * w for _ in range(h)]
    x = 1
    while x < w - 1:
        L = rng.choice((h, h, h - 1, h - 2, max(2, h - 4)))
        for k in range(L):
            yy = (h - 1 - k) if up else k
            rows[yy][x] = "Y" if k < 2 else "y"
            if k < L * 0.45:
                rows[yy][x + 1] = "Y" if k < 2 else "y"
        x += rng.choice((3, 3, 4))
    return ["".join(r) for r in rows]


bone("teeth", "jaw", at=(0, MOUTH_Y, FRONT + 5))
card("teeth_front", "teeth", fangs(36, 7, 3), "teeth", at=(0, MOUTH_Y, FRONT + 5.05), offset=(0, 1.75, 0), plane="xy")
for s in (1, -1):
    card(f"teeth_{LR(s)}", "teeth", fangs(16, 5, 7 + s), "teeth", at=M((EYE_W / 2 + 1.55, MOUTH_Y, FRONT + 1), s),
         offset=(0, 1.25, 0), plane="yz")

# ======================================================================= the armour: shingled plates, flanks, belly
TOP = C[1] + BH / 2                       # 33
SHINGLES = []
for i, z in enumerate((9.0, 1.0, -7.0, -14.0)):
    pid = f"plate_top_{i}"
    part(pid, "body", [q(BW - 2 - i * 1.5), 3, 10], "plate", centre=(0, TOP + 1.0 + i * 0.4, z), rot=(9, 0, 0))
    SHINGLES.append(pid)
for s in (1, -1):
    n = LR(s)
    for i, (z, ry, h) in enumerate(((8.0, 5, 17), (-1.0, -4, 18), (-10.0, 6, 16))):
        pid = f"plate_{n}{i}"
        part(pid, "body", [3, h, 10], "plate", centre=M((BW / 2 + 0.6, C[1] + 0.5 - i * 0.5, z), s),
             rot=(0, s * ry, s * (6 + 2 * i)))
        SHINGLES.append(pid)
for i, z in enumerate((7.0, -2.0, -11.0)):
    pid = f"plate_low_{i}"
    part(pid, "body", [BW - 6, 3, 10], "plate_dark", centre=(0, C[1] - BH / 2 - 0.5, z), rot=(-6, 0, 0))
    SHINGLES.append(pid)
part("hind", "body", [BW - 4, BH - 4, 6], "plate", centre=(0, C[1], -BD / 2 - 2.5), rot=(-4, 0, 0))
SHINGLES.append("hind")

# the crest: a torn fin down the spine, its bony rays and ragged edge
def crest_art(w, h, seed):
    c = Canvas(w, h)
    pts = [(1, h - 1), (2, h * 0.45), (w * 0.16, h * 0.08), (w * 0.3, h * 0.18), (w * 0.42, h * 0.05),
           (w * 0.58, h * 0.22), (w * 0.72, h * 0.12), (w * 0.86, h * 0.38), (w - 1, h * 0.7), (w - 1, h - 1)]
    c.shape(pts, "m", seed=seed)
    rng = random.Random(seed)
    for k in range(7):
        x0 = 3 + k * (w - 6) / 6
        top = next((y for y in range(h) if c.get(int(x0), y) == "m"), h - 1)
        c.line((x0, h - 1), (x0 + rng.uniform(1, 4), top), "r", where=("m",))
    for _ in range(5):                          # tears
        x = rng.randrange(4, w - 4)
        top = next((y for y in range(h) if c.get(x, y) != "."), h - 1)
        for y in range(top, top + rng.randint(2, 6)):
            c.put(x, y, ".")
    c.edge(("m",), "e")
    return c.rows()


CREST_H = 14
card("crest", "body", crest_art(56, 28, 4), "crest", at=(0, TOP + 2.5, 2), offset=(0, CREST_H / 2, -11), plane="yz")

# ======================================================================= the crown of horn-spikes
SPIKES = [  # base (world), direction (unchanged from the earlier model: the mod's code slides them along these), length
    ((-11.0, 35.0, 9.0), (-0.45, 1.0, 0.1), 15.0), ((-5.5, 36.0, 10.0), (-0.2, 1.0, 0.0), 17.0),
    ((0.0, 37.0, 9.5), (0.0, 1.0, 0.05), 18.0), ((5.5, 36.0, 10.0), (0.2, 1.0, 0.0), 17.0),
    ((11.0, 35.0, 9.0), (0.45, 1.0, 0.1), 15.0),
    ((17.5, 27.0, 3.0), (1.0, 0.35, -0.2), 14.0), ((17.5, 12.0, -3.0), (1.0, -0.3, -0.3), 12.0),
    ((-17.5, 27.0, 3.0), (-1.0, 0.35, -0.2), 14.0), ((-17.5, 12.0, -3.0), (-1.0, -0.3, -0.3), 12.0),
    ((-8.0, 6.0, -4.0), (-0.4, -1.0, -0.3), 10.0), ((8.0, 6.0, -4.0), (0.4, -1.0, -0.3), 10.0),
    ((0.0, 30.0, -20.0), (0.0, 0.7, -1.0), 14.0),
]
bone("spikes", "body", at=C)
SPIKE_DIRS = []
BACK = np.array((0.0, -0.35, -1.0))
for k, (base, d, L) in enumerate(SPIKES):
    base, d = np.array(base, float), np.array(d, float)
    d /= np.linalg.norm(d)
    SPIKE_DIRS.append(d)
    # each horn curves back a little toward its tip
    bend = BACK - d * float(BACK @ d)
    bend = bend / np.linalg.norm(bend) if np.linalg.norm(bend) > 1e-6 else np.zeros(3)
    d1 = d + bend * 0.25
    d2 = d + bend * 0.6
    a = limb1(R, f"spike_{k}", "spikes", base - d * 2.5, base + d * (L * 0.42), 4, "spike_base")
    b = limb1(R, f"spike_{k}_mid", f"spike_{k}", a, a + d1 / np.linalg.norm(d1) * (L * 0.36), 2.5, "spike_mid")
    limb1(R, f"spike_{k}_tip", f"spike_{k}_mid", b, b + d2 / np.linalg.norm(d2) * (L * 0.3), 1.5, "spike_tip")

# ======================================================================= pectoral fins: a bony arm and a spined web
for s in (1, -1):
    n = LR(s)
    root = M((BW / 2 + 1.5, 13.0, 5.0), s)
    part(f"fin_{n}", "body", [12, 3, 5], "plate", at=root, offset=(s * 6, 0, 0), rot=(0, s * -30, s * -22))
    web = Canvas(26, 20)
    web.shape([(0, 1), (8, 0), (18, 2), (25, 6), (22, 12), (14, 17), (6, 19), (0, 12)], "m", seed=3)
    for k in range(5):
        web.line((0, 3 + k * 3), (24 - k * 3, 3 + k * 3.6), "r", where=("m",))
    web.edge(("m",), "e")
    card(f"fin_{n}_web", f"fin_{n}", web.rows() if s > 0 else [row[::-1] for row in web.rows()], "crest",
         rel=(0, 0, 0), offset=(s * 6.5, 0, -5.0), plane="xz")
    limb1(R, f"fin_{n}_spine", f"fin_{n}", R.wpos(f"fin_{n}", (s * 11, 0, 2)), R.wpos(f"fin_{n}", (s * 19, 2, 0)),
          1.5, "spike_tip")

# ======================================================================= the tail: armoured rings and a ragged fan
TAIL = [("tail_0", [18, 16, 10]), ("tail_1", [14, 12, 10]), ("tail_2", [10, 9, 10]), ("tail_3", [7, 6, 9])]
parent, at = "body", np.array((0, 21.0, -BD / 2 - 4.0))
for k, (tid, size) in enumerate(TAIL):
    part(tid, parent, size, "flesh", at=at, offset=(0, 0, -size[2] / 2 + 1), rot=(-6 if k == 0 else 4, 0, 0))
    part(f"{tid}_band", tid, [size[0] + 2, q(size[1] * 0.55) + 1, size[2] - 3], "plate",
         rel=(0, size[1] * 0.5 - q(size[1] * 0.55) / 2 + 0.5, -size[2] / 2 + 1.5), rot=(8, 0, 0))
    card(f"{tid}_fin", tid, crest_art(int(size[2] * 2), 8 + 2 * (3 - k), 11 + k), "crest",
         rel=(0, size[1] / 2 + 0.5, -size[2] / 2 + 1), offset=(0, 2 + (3 - k) * 0.5, 0), plane="yz")
    parent = tid
    at = R.wpos(tid, (0, 0, -size[2] + 1.0))
fan = Canvas(30, 34)
fan.shape([(0, 14), (8, 5), (20, 0), (29, 2), (26, 12), (22, 17), (26, 22), (29, 32), (20, 34), (8, 29), (0, 20)],
          "m", seed=6)
for k in range(7):
    fan.line((0, 17), (29, 2 + k * 5), "r", where=("m",))
for x, y0 in ((27, 10), (24, 23), (28, 27)):
    for y in range(y0, y0 + 3):
        fan.put(x, y, ".")
fan.edge(("m",), "e")
card("tail_fin", "tail_3", fan.rows(), "crest", rel=(0, 0, -8), offset=(0, 0, -7.5), plane="yz")

# ======================================================================= barnacles: clusters on the back and the wound
BARN = []
rng = random.Random(17)
CLUSTERS = [((7.0, TOP + 3.6, -5.0), (0.1, 1, 0.1), 5), ((-9.0, TOP + 3.4, 3.0), (-0.2, 1, 0), 4),
            ((-BW / 2 - 3.0, 18.5, -4.0), (-1, 0, 0), 7),           # crusting the bite wound on the right (-X)
            ((-BW / 2 - 3.0, 25.0, -11.0), (-1, 0.2, -0.1), 3), ((2.0, TOP + 3.8, -13.0), (0, 1, -0.2), 3)]
for ci, (cen, nrm, count) in enumerate(CLUSTERS):
    nrm = np.array(nrm, float)
    nrm /= np.linalg.norm(nrm)
    t1 = np.cross(nrm, (0, 0, 1) if abs(nrm[2]) < 0.9 else (1, 0, 0))
    t1 /= np.linalg.norm(t1)
    t2 = np.cross(nrm, t1)
    for k in range(count):
        a_, rr = rng.uniform(0, 2 * math.pi), rng.uniform(2.6, 5.0) if ci == 2 else rng.uniform(0, 3.2)
        p = np.array(cen) + (t1 * math.cos(a_) + t2 * math.sin(a_)) * rr
        sz = rng.choice((1.5, 2.0, 2.0, 2.5))
        pid = f"barnacle_{ci}_{k}"
        ctr = p + nrm * (sz * 0.25)
        part(pid, "body", [sz, q(sz * 0.8), sz], "barnacle", at=ctr, centre=ctr,
             wrot=frame_from(nrm + np.array((rng.uniform(-0.3, 0.3), 0, rng.uniform(-0.3, 0.3)))))
        BARN.append(pid)

# names of the earlier designs that are not drawn any more (kept as empty bones for the mod's code)
keep_names(R, {"body_y": "body", "body_z": "body", "body_m": "body", "hind_y": "hind", "hind_z": "hind",
               "plate_top": "body", "keel": "body", "plate_low": "body", "plate_l": "body", "plate_r": "body",
               "plate_top_z": "body", "plate_l_z": "body", "plate_r_z": "body",
               **{f"socket_{k}": "body" for k in range(12)}, **{f"barnacle_{k}": "body" for k in range(7)},
               "barnacle_l0": "body", "barnacle_l1": "body", "barnacle_l2": "body", "barnacle_r0": "body",
               "barnacle_r1": "body", "barnacle_r2": "body"})

# ======================================================================= palette and paint
RAMPS = ramps("elder", "moss", "mauve", "tooth", "ink", "prism",
              # the weathered flesh between the plates: dark teal-grey
              flesh=["#2b3634", "#34413e", "#3e4c48", "#495853", "#55655f"],
              # healed scars: pale salmon tissue, a dark edge
              scar=["#5a3a3c", "#7e5655", "#a37a74", "#c49d93", "#ddc0b4"],
              # the glowing iris's golden heart (a glow ramp)
              sungold=["#7a4a10", "#b77418", "#e5a52a", "#fbd35a", "#fff2b0"])
styles = {
    "flesh": flat("flesh", 2.4, {"id": "pits", "op": "noise", "scale": 0.5, "amount": 0.8}),
    "plate": flat("elder", 3.8, {"id": "cracks", "op": "cracks", "scale": 5.0, "width": 0.5, "threshold": 0.84,
                                 "shift": -2.0}),
    "plate_dark": flat("elder", 2.4, {"id": "cracks", "op": "cracks", "scale": 5.0, "width": 0.5, "threshold": 0.86,
                                      "shift": -1.6}),
    "brow": flat("elder", 4.0, {"id": "cracks", "op": "cracks", "scale": 6.0, "width": 0.5, "threshold": 0.84,
                                "shift": -2.0}),
    "horn": flat("mauve", 2.0, grain=0.5),
    "mouth": flat("ink", 1.0, grain=0.0, rim=0, dark=0),
    "barnacle": flat("tooth", 1.6, grain=0.4),
    "spike_base": flat("mauve", 1.6, grain=0.5),
    "spike_mid": flat("mauve", 2.8, grain=0.4),
    "spike_tip": flat("tooth", 2.4, grain=0.3),
    # the giant eye: painted rings (art below), lit by nothing: it glows
    "eye": {"ramp": "prism", "tone": 0.0, "light": 0, "brush": {"off": True}, "dither": 0, "rim": {"light": 0, "dark": 0}},
    "pupil": card_style("ink", 0, {"p": "ink:0"}, light=0),
    "teeth": card_style("tooth", 2, {"y": "tooth:3", "Y": "tooth:1"}, light=0.1),
    "crest": card_style("mauve", 2, {"m": "mauve:1", "r": "mauve:3", "e": "elder:2"}, light=0.2),
}


def iris_art(w, h):
    """The giant eye's face: concentric glowing rings (teal outside, gold toward the pupil) crossed by fine radial
    fibres, a dark limbal ring at the edge and a dark ring round the slit."""
    rows = []
    for j in range(h):
        row = ""
        for i in range(w):
            dx, dy = (i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2)
            rad = math.hypot(dx, dy * 1.05)
            ang = math.atan2(dy, dx)
            fib = (math.sin(ang * 23) + 0.6 * math.sin(ang * 9 + 1.3)) > 1.0
            if rad > 0.98 or abs(dx) > 0.96 or abs(dy) > 0.9:
                ch = "0"
            elif rad > 0.86:
                ch = "1"
            elif rad > 0.68:
                ch = "3" if fib else "2"
            elif rad > 0.52:
                ch = "4" if not fib else "3"
            elif rad > 0.36:
                ch = "6" if fib else "5"
            elif rad > 0.2:
                ch = "7" if not fib else "6"
            else:
                ch = "8"
            row += ch
        rows.append(row)
    return rows


EYE_KEY = {"0": "prism:0", "1": "prism:1", "2": "prism:2", "3": "prism:3", "4": "prism:4", "5": "sungold:1",
           "6": "sungold:2", "7": "sungold:3", "8": "sungold:4"}
styles["eye"]["stamps"] = [{"face": "front", "at": "top-left", "art": iris_art(EYE_W * DENSITY, EYE_H * DENSITY),
                            "key": EYE_KEY}]

# ---------------------------------------------------------------- markings
_moss = mottle(5, 9, 0.15, "g")
_moss_dk = mottle(9, 5, 0.55, "G")


def moss(x, y, z, f):
    """Moss over the top, running down the upper sides in uneven strands."""
    if f == "bottom":
        return "."
    drip = TOP - 6 + 3 * math.sin(x * 1.1 + z * 0.7) + 2.5 * math.sin(z * 1.9 + x * 0.3) + 2 * math.sin(x * 3.1)
    if f == "top" or y > drip:
        c = _moss_dk(x, y, z, f)
        return c if c != "." else _moss(x, y, z, f)
    return "."


def claw_scars(x, y, z, f):
    """Three long parallel claw scars raking down and back across the left flank (+X), a slash over the brow."""
    if f in ("right", "left", "front", "back", "top") and x > BW / 2 - 1:
        for k in range(3):
            u = z + 0.55 * (y - 20) + k * 3.2 - 1
            if 9 < y < 32 and -14 < z < 14:
                if -0.25 < u < 0.25:
                    return "x"
                if 0.25 <= u < 0.75:
                    return "X"
    return "."


def brow_slash(x, y, z, f):
    if f in ("front", "top"):
        u = y - (BROW_Y0 + 2 + 0.55 * (x + 6))
        if -0.25 < u < 0.25 and -9 < x < 8:
            return "x"
        if -0.75 < u <= -0.25 and -9 < x < 8:
            return "X"
    return "."


def wound(x, y, z, f):
    """The old bite wound on the right flank (-X): a crater of scar tissue ringed with tooth punctures."""
    if f not in ("left", "right") or x > -BW / 2 + 1:
        return "."
    d = math.hypot((z + 4) / 1.2, y - 18)
    if d < 1.6:
        return "k"
    if d < 2.6:
        return "X"
    if d < 3.1:
        return "x"
    if 4.6 < d < 5.2 and int((math.atan2(y - 18, z + 4) * 4) % 2) == 0:
        return "X"
    return "."


def chips(u, v, f, W, H):
    """Plate edges: a lit lip along the top edge, a dark under-edge, chipped notches at random corners."""
    if f == "top":
        if v == 0 or u == 0:
            return "L"
        if v == H - 1 or u == W - 1:
            return "D"
        return "."
    if v == 0:
        return "L"
    if v == H - 1:
        return "D"
    return "."


KEY = {"g": "moss:2", "G": "moss:1", "x": "scar:2", "X": "scar:0", "k": "flesh:0", "L": "elder:7", "D": "elder:1",
       "c": "elder:0"}
for pid in SHINGLES + ["brow", "brow_ridge", "cheek_l", "cheek_r", "jaw_plate"]:
    local_marks(R, pid, chips, KEY)
    marks(R, pid, combine(claw_scars, wound, brow_slash if pid.startswith("brow") else (lambda *a: "."), moss), KEY)
marks(R, "body", combine(claw_scars, wound, moss), KEY)
for tid, _ in TAIL:
    marks(R, f"{tid}_band", moss, KEY)
    local_marks(R, f"{tid}_band", chips, KEY)



def barnacle_top(u, v, f, W, H):
    """A barnacle's cone: a pale lip round a small dark slit in the top, ribbed sides."""
    if f == "top":
        if abs(u + 0.5 - W / 2) < 0.6 and abs(v + 0.5 - H / 2) < 1.1:
            return "k"
        return "B" if (u + v) % 2 else "."
    if f == "bottom":
        return "."
    return "b" if u % 2 == 0 else "."


KEY.update({"B": "tooth:3", "b": "tooth:0"})
for pid in BARN:
    local_marks(R, pid, barnacle_top, KEY)

# ======================================================================= animation
REST = {}
TAILS = ["tail_0", "tail_1", "tail_2", "tail_3", "tail_fin"]
BROW_SHUT = pos("brow", 0, -EYE_H, 0.6)


def extend(amount, which=None):
    """Slide spikes out of (or, negative, into) their sockets along their own direction."""
    out = {}
    for k in (which if which is not None else range(12)):
        d = SPIKE_DIRS[k] * amount
        out = add(out, pos(f"spike_{k}", *d))
    return out


ANIM = {}
# idle: a slow, heavy hover: the body bobs and rolls, the tail sways with follow-through, the fins scull, the crest
# ripples, the spikes breathe in and out of their sockets, the slit pupil roves and the brow blinks
L = 4.0
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=[
    osc("body", None, [0, 1.0, 0], 1, 0.0, ch="position"), osc("body", "z", 2, 1, 0.3), osc("body", "x", -1.5, 1, 0.1),
    wave(TAILS, "y", 9, 1, lag=0.12, growth=1.25), wave(TAILS, "x", 3, 2, lag=0.1, growth=1.2, phase=0.2),
    osc("fin_l", "z", 10, 2, 0.0), osc("fin_r", "z", -10, 2, 0.0), osc("fin_l", "y", 6, 2, 0.25),
    osc("fin_r", "y", -6, 2, 0.25), osc("crest", "z", 2.5, 2, 0.1),
    *[osc(f"spike_{k}", None, list(SPIKE_DIRS[k] * 0.8), 1, 0.05 * k, ch="position") for k in range(12)],
    keys("pupil", None, [[0, [0, 0, 0]], [0.6, [0, 0, 0]], [0.8, [3.0, 0.5, 0]], [1.6, [3.0, 0.5, 0]],
                         [1.8, [-2.5, -0.5, 0]], [2.6, [-2.5, -0.5, 0]], [2.8, [0, 0, 0]]], ch="position"),
    keys("brow", None, [[0, [0, 0, 0]], [3.2, [0, 0, 0]], [3.35, [0, -EYE_H, 0.6]], [3.45, [0, -EYE_H, 0.6]],
                        [3.65, [0, 0, 0]], [4.0, [0, 0, 0]]], ch="position"),
    osc("jaw", "x", 3, 1, 0.6, bias=1),
])

# swim: the tail drives it in strong sweeps, the body counter-yaws and rolls, fins pumping, spikes drawn in
L = 1.6
ANIM["swim"] = timeline(L, [(0.0, extend(-1.5), None), (L, extend(-1.5), None)], loop=True, extra=[
    wave(TAILS, "y", 22, 1, lag=0.13, growth=1.3),
    osc("body", "y", -6, 1, 0.05), osc("body", "z", 3, 1, 0.3), osc("body", "x", 2, 2, 0.1),
    osc("fin_l", "z", 22, 1, 0.0), osc("fin_r", "z", -22, 1, 0.0), osc("fin_l", "y", 14, 1, 0.25),
    osc("fin_r", "y", -14, 1, 0.25), osc("crest", "y", 4, 1, 0.2),
    osc("body", None, [0, 0.6, 0], 2, 0.2, ch="position"),
    osc("pupil", None, [1.0, 0.4, 0], 1, 0.3, ch="position"),
])

# bubble: it draws in (swells, spikes sink, brow lifts), then spits three bubbles in quick pulses (shots at 0.45,
# 0.6 and 0.75 s from the `mouth` locator): the body jolts and contracts, the jaw drops, the spikes flare
INHALE = add(sc("body", 0.06, 0.08, 0.05), extend(-2.0), pos("brow", 0, 1.0, 0), r("jaw", -4), pos("body", 0, 0, -1.0),
             r("tail_0", 12), r("tail_1", 10))
SHOT = add(sc("body", -0.05, -0.04, -0.03), r("jaw", 30), extend(2.5), pos("body", 0, 0, -2.0), r("body", -6))
REC = add(sc("body", 0.02, 0.02, 0.02), r("jaw", 8), extend(0.5))
ANIM["bubble"] = timeline(1.0, [(0.0, REST, None), (0.35, INHALE, "ease"), (0.45, SHOT, "out"), (0.53, REC, "ease"),
                                (0.6, SHOT, "out"), (0.68, REC, "ease"), (0.75, SHOT, "out"), (1.0, REST, "ease")],
                          extra=[shake("tail_3", 0.4, 0.9, 10, freq=8, axis=1),
                                 shake("fin_l", 0.0, 0.35, 8, freq=10, axis=2),
                                 shake("fin_r", 0.0, 0.35, -8, freq=10, axis=2)])

# stare: the telegraph (0-2.0 s): the brow lifts, the eye widens, the slit narrows and locks dead ahead, the spikes
# slowly slide fully out and tremble harder and harder, the crest stands up, the tail curls tight; at 2.0 s the beam
# fires: a recoil, then a rigid, quivering hold while the beam runs
WIDE = add(pos("brow", 0, 2.0, -0.3), sc("eye", 0.08, 0.1, 0), sc("pupil", -0.45, -0.1, 0), extend(3.5),
           r("tail_0", 18), r("tail_1", 18), r("tail_2", 16), r("tail_3", 14), r("body", -4), sc("crest", 0, 0.2, 0),
           r("fin_l", 0, 20, 20), r("fin_r", 0, -20, -20), r("jaw", -2))
FIRE = add(WIDE, r("body", 8), pos("body", 0, 0, -2.5), sc("pupil", -0.1, 0, 0), sc("eye", 0.03, 0.03, 0))
ANIM["stare"] = timeline(2.5, [(0.0, REST, None), (0.4, add(sc("pupil", 0.15, 0, 0), pos("brow", 0, 1.0, 0)), "ease"),
                               (1.5, WIDE, "ease"), (1.95, add(WIDE, r("body", -3)), "ease"), (2.05, FIRE, "out"),
                               (2.2, add(FIRE, r("body", -5), pos("body", 0, 0, 1.5)), "ease"),
                               (2.5, add(FIRE, r("body", -5), pos("body", 0, 0, 1.5)), "ease")],
                         extra=[shake("spikes", 0.6, 2.0, 2.5, freq=14, axis=2),
                                shake("body", 1.2, 2.0, 1.5, freq=16, axis=1),
                                shake("body", 2.05, 2.5, 0.8, freq=18, axis=2),
                                keys("pupil", None, [[0, [0, 0, 0]], [0.3, [2.0, 0.5, 0]], [0.6, [0, 0, 0]],
                                                     [2.5, [0, 0, 0]]], ch="position")])

# tail_whip: a wind-up (yawed one way, the tail coiled the other, spikes out), then a full spin with the tail lashing
# straight out, and a settle
COIL = add(r("body", 0, 38, 6), r("tail_0", 0, -30), r("tail_1", 0, -32), r("tail_2", 0, -30), r("tail_3", 0, -24),
           extend(2.5), r("fin_l", 0, 0, 24), r("fin_r", 0, 0, -24))
LASH = add(r("body", 0, -300, -10), extend(3.5), r("tail_0", 0, 26), r("tail_1", 0, 20), r("tail_2", 0, 14),
           r("tail_3", 0, 10))
ANIM["tail_whip"] = timeline(1.0, [(0.0, REST, None), (0.4, COIL, "in_back"), (0.62, add(LASH, r("body", 0, 120)), "in"),
                                   (0.75, LASH, "out"), (1.0, r("body", 0, -360), "ease")],
                             extra=[ring("tail_fin", 0.75, 30, freq=6, decay=5, axis=1, end=1.0),
                                    ring("tail_3", 0.75, 20, freq=6, decay=5, axis=1, end=1.0)])

# death: a violent shudder with the eye flaring, the spikes sink, it rolls belly-up and sinks, the tail curls, the
# slit spreads round and the brow slides shut
DYING = add(sc("eye", 0.1, 0.1, 0), sc("pupil", 0.6, -0.2, 0), extend(1.5), r("body", -12), pos("brow", 0, 1.5, 0))
DEAD = add(r("body", 10, 20, 175), pos("body", 0, -6.0, 0), extend(-3.0), sc("pupil", 1.4, -0.1, 0), BROW_SHUT,
           r("tail_0", 20), r("tail_1", 24), r("tail_2", 26), r("tail_3", 22), r("fin_l", 0, 0, 40),
           r("fin_r", 0, 0, -40), r("jaw", 22))
ANIM["death"] = timeline(2.0, [(0.0, REST, None), (0.3, DYING, "out"), (1.1, add(DEAD, r("body", 0, 0, 20)), "ease"),
                               (1.5, DEAD, "ease"), (2.0, DEAD, "ease")],
                         extra=[shake("body", 0.0, 0.5, 6, freq=14, axis=2),
                                shake("spikes", 0.0, 0.6, 4, freq=12, axis=0),
                                ring("tail_3", 1.1, 14, freq=4, decay=4, axis=0, end=2.0)])

for clip in ANIM.values():
    clip["grounded"] = False

spec = {
    "name": "Elder Guardian",
    "description": "The Winterworks Elder Guardian boss: an ancient, armoured sea beast in the Monster Hunter mould: "
                   "shingled plates of aged prismarine stone, chipped and mossy, old claw scars and a barnacled bite "
                   "wound; one giant glowing fantasy eye (teal and gold rings round a slit pupil) under a massive "
                   "forehead plate over a toothed jaw; twelve curved horn-spikes, a torn fin crest, spined fins and an "
                   "armour-ringed tail ending in a ragged fan. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "grounded": False,
    "budget": {"tris": 2000, "colors": 64},
    "light": LIGHT,
    "minecraft": {"fps": 20, "glow_ramps": ["prism", "sungold"]},
    "render": {"background": "#173a40", "hero": [34, 16], "shadow": 0.4},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "elder_guardian.json")
    rest_on_ground(spec["parts"], DENSITY)
    dump(spec, out)
