"""Builds examples/monolith.json: the Monolith, the Winterworks "Living End" boss (mods/winterworks/docs/END_UPDATE.md
section 11).

    python examples/src/monolith.py examples/monolith.json

Exported into the mod with a fixed hash seed (PYTHONHASHSEED=0):

    python -m lowpix mc export examples/monolith.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith

A living god-pillar of obsidian, about 5 x 5 blocks and 16 tall, standing on the floor of its arena. It is a stack of
great masses, each set off the one below so their edges make ledges you can stand on: a wide footing with diamond
corner stones and a fallen chunk against it (a step up), a lower mass and a middle mass shifted opposite ways and
twisted a few degrees, bound by rotated collars, the wide eye stone that overhangs them with glassy crystals hanging
from its underside and horns leaning out of its corners, and a twisted cap crowned with a ring of jagged obsidian
spires. It is painted at density 2 like the first Monolith (glassy facets, fractures with lit lips, worn chipped
edges, glints; monolith_kit.py), carved with glowing rune bands and columns, split by great crying-obsidian fissures,
veined and weeping.

The eye stone has an eye on every side: four big eyes of violet fire painted flat on the stone (an almond card under
a dipping lid, its glowing iris a second flush card with a slit pupil that slides to follow its prey), each deep in a
carved socket under a heavy upper lid (two slabs that droop to narrow it), a lower lid ledge and a glaring brow, with
cracks running from the socket and crying-obsidian tears down the stone.

Its aura is part of the model: a ring of floating obsidian shards round its foot, a halo of small shards round the
crown, two rings of glowing runes that circle it (the game turns them slowly, faster as it weakens), and glowing
scars (scar_0..5) that the game shows as it is wounded (phase 2: the first three, phase 3: all). Rubble lies round its
foot.

Units are Minecraft pixels (16 per block), density 2. The pole is centred on x = z = 0 with its foot on y = 0. lowpix
axes: Y up, faces +Z, "left" is +X. In the game it never turns, so eye_0 looks south (+Z), eye_1 east (+X), eye_2
north (-Z), eye_3 west (-X), and the masses are the boxes of its collision (Monolith.MASSES): base [-40, 40] x [0, 32]
x [-40, 40], step [40, 58] x [0, 16] x [12, 32], lower [-36, 28] x [32, 104] x [-28, 36], middle [-28, 36] x [104, 152]
x [-36, 28], head [-40, 40] x [152, 216] x [-40, 40], cap [-28, 28] x [216, 248] x [-28, 28] (the lower, middle and cap
twisted a few degrees about their centres, the step tilted: never more than a pixel or two off its box).

Contract (END_UPDATE.md section 11). Bones: body (root), the masses base, step, lower, middle, head, cap (the clips
only move them in `death`), spire_0..12 (the crown, each with _mid and _tip), horn_0..3 (+ _tip), face_0..3 (a pivot
on each side of the eye stone) holding eye_k (a card, glowing; scaled in y to narrow and shut) with iris_k (a card:
rings and slit pupil, slid sideways to look), the upper lid halves lid_k_l, lid_k_r (moved down to droop), the lower
lid lidlow_k and the brow slabs brow_k_l, brow_k_r; shards (a separate root: the ring of shard_0..9 round its foot),
halo (a separate root: halo_0..5 round the crown), runes_0 and runes_1 (separate roots: rings of glowing glyph cards
rune_0_k, rune_1_k), scar_0..5 (glowing crack cards on the masses). Clips: idle (6 s loop), sleep (4 s loop: the eyes
are glowing slits under drooping lids), wake (2.0 s), stare_0..stare_3 (1.0 s loops, overlays on idle: that eye
widens, its lid lifts and its pupil tightens), shudder (0.8 s overlay), summon (2.0 s overlay), death (4.0 s, alone:
the stack breaks up and falls). Glow: the eyes, irises, rune cards, scars and every crying-obsidian texel. Draw it
with a cutout render type (entityCutoutNoCull): the eyes, runes and scars are alpha-cut cards.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, jitter, osc, shake, spin, timeline  # noqa: E402
from hex_kit import keys as _keys  # noqa: E402
from monolith_kit import (CRACK_KEY, EYE_KEY, FLAT_RIM, GLYPH_KEY, IRIS_KEY, PALETTE, RUNE_KEY, SHADE_LOW,  # noqa: E402
                          SOCKET_KEY, eye_art, fissure, glyph_card, groove_row, iris_art, obsidian, rune_column,
                          rune_row, scale_art, socket_art, tear, veins)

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
TURN = {"base": (0, 0, 0), "step": (-3, 8, 4), "lower": (0, -3, 0), "middle": (0, 4, 0), "head": (0, 0, 0),
        "cap": (0, 7, 0)}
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
    out = []
    for k, f in enumerate(SIDES):
        W, H = dims(size, f)
        out.append(st(f, (0, 6), groove_row(W, 3), {"k": "obsidian:0", "L": "obsidian:6"}))
        if f in ("front", "right"):            # a great glowing fissure splitting the mass
            out.append(st(f, (W // 2 - 26 + 9 * k, 12), fissure(44, H - 14, seed=40 + k, x0=22, branches=4, width=3,
                                                                hot=6), CRACK_KEY))
        else:                                   # a carved column of runes, crying drips beside it
            col = rune_column(6, seed=20 + k, scale=1)
            col = scale_art(col, 2)
            out.append(st(f, ((W - len(col[0])) // 2, 16), col, RUNE_KEY))
            for j, x in enumerate((14, W - 22)):
                out.append(st(f, (x, 18 + 9 * j), tear(54 + 14 * j, seed=60 + k * 3 + j), CRACK_KEY))
    return out


def chevrons(W, H=14):
    """A carved frieze: a dark channel with a row of glowing chevrons and a lit lower lip."""
    rows = []
    for y in range(H):
        row = []
        for x in range(W):
            if y == 0 or y == H - 2:
                row.append("k")
            elif y == H - 1:
                row.append("L")
            else:
                yy = y - 1
                p = x % 12
                v = abs(p - 6)
                if abs(yy - (10 - v)) < 1.0 or abs(yy - (10 - v) - 1) < 0.5:
                    row.append("5" if v < 2 else "4" if v < 4 else "3")
                else:
                    row.append("k" if yy > 9 - v else "K")
        rows.append("".join(row))
    return rows


def middle_stamps(size):
    out = []
    for k, f in enumerate(SIDES):
        W, H = dims(size, f)
        key = dict(CRACK_KEY, L="obsidian:6")
        out.append(st(f, (0, 4), chevrons(W), key))
        out.append(st(f, (4 + 9 * k, 22), veins(W - 40, H - 24, seed=50 + k, n=2, hot=4), CRACK_KEY))
    return out


def head_stamps(size):
    out = []
    W, H = dims(size, "front")
    ey = int(round((216 - EYE_Y) * D))                     # the eyes' centre row
    sw, sh = EW * D + 24, EH * D + 26
    for k, f in enumerate(SIDES):
        r = random.Random(30 + k)
        out.append(st(f, ((W - sw) // 2, ey - sh // 2 - 2), socket_art(sw, sh), SOCKET_KEY))
        for sgn in (-1, 1):                                # cracks from the socket's corners out over the stone
            fx = W // 2 + sgn * (sw // 2 - 4)
            art = fissure(18, 40, seed=200 + k * 4 + sgn, x0=9, branches=2, width=2, hot=4)
            out.append(st(f, (fx - 9 + sgn * 6, ey - 34), art[::-1], CRACK_KEY))
            tx = W // 2 + sgn * (EW * D // 2 - 12)         # tears from the lower corners down to the stone's foot
            out.append(st(f, (tx - 2, ey + sh // 2 - 6), tear(H - ey - sh // 2 + 4, seed=300 + k * 2 + sgn, width=2),
                          CRACK_KEY))
        g = scale_art(rune_row(1, seed=k * 5 + 1, scale=1, gap=0), 2)   # a glowing rune over the brow
        out.append(st(f, ((W - len(g[0])) // 2, 2), g, RUNE_KEY))
        if r.random() < 0.5:
            out.append(st(f, (r.randrange(6, 30), 6), veins(24, 30, seed=k + 9, n=1, hot=3), CRACK_KEY))
    return out


def cap_stamps(size):
    out = []
    for k, f in enumerate(SIDES):
        W, H = dims(size, f)
        teeth = []                                         # a crown band: a row of glowing teeth in a carved channel
        for y in range(22):
            row = []
            for x in range(W):
                p = x % 14
                tooth = abs(p - 7) < (y - 2) * 0.55 and y > 2
                row.append("k" if y in (0, 21) else ("6" if abs(p - 7) < 1 and y > 15 else "4") if tooth
                           else "K")
            teeth.append("".join(row))
        out.append(st(f, (0, 18), teeth, CRACK_KEY))
        out.append(st(f, (0, 41), ["L" * W], {"L": "obsidian:6"}))
    return out


STAMPS = {"base": base_stamps, "lower": lower_stamps, "middle": middle_stamps, "head": head_stamps,
          "cap": cap_stamps}
TONE = {"base": 2.8, "step": 3.0, "lower": 3.0, "middle": 2.9, "head": 3.2, "cap": 3.1}
styles = {"pivot": {"ramp": "obsidian"}}
bone("body", None, at=(0, 0, 0))
for nm, (x0, x1, y0, y1, z0, z1) in MASSES.items():
    size = [x1 - x0, y1 - y0, z1 - z0]
    stamps = STAMPS[nm](size) if nm in STAMPS else None
    styles[nm] = obsidian(TONE[nm], extra=[SHADE_LOW], stamps=stamps)
    kw = {"hide": ["bottom"]} if nm in ("base", "lower", "cap") else {}
    part(nm, "body", size, nm, centre=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), rot=TURN[nm], **kw)

# ======================================================================= stone details: corners, collars, crystals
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
# the footing's corner stones: diamonds half sunk at each corner, a groove of runes round them
for k, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
    part(f"corner_{k}", "base", [15, 26, 15], "stone", centre=(sx * 39, 13, sz * 39), rot=(0, 45, 0))
    part(f"corner_{k}_cap", f"corner_{k}", [11, 6, 11], "glassy", rel=(0, 15, 0), rot=(0, 0, 0))
# the collars binding the masses: rotated bands
part("collar_0", "lower", [70, 6, 70], "stone_dark", centre=(-4, 101, 4), wrot=(0, 9, 0))
part("collar_1", "middle", [70, 6, 70], "stone_dark", centre=(4, 149, -4), wrot=(0, -11, 0))
# the eye stone's corners, carved off: upright diamonds
for k, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
    part(f"pillar_{k}", "head", [10, 52, 10], "stone", centre=(sx * 39.5, 185, sz * 39.5), rot=(0, 45, 0))
# glassy crystals hanging under the eye stone's overhang
HANG = [((-35, -12), [8, 16, 8], (6, 20, -8)), ((-34, 14), [7, 12, 7], (-5, -15, 6)), ((-8, 35), [8, 18, 8], (-8, 30, 4)),
        ((18, 34), [7, 13, 7], (7, -40, -5)), ((-36, 35), [9, 22, 9], (-10, 45, 10)), ((-36, -32), [6, 10, 6], (8, 10, 6))]
for k, ((x, z), size, rot) in enumerate(HANG):
    c = part(f"drip_{k}", "head", size, "glassy", at=(x, 153, z), offset=(0, -size[1] / 2, 0), rot=rot)
    part(f"drip_{k}_tip", c["id"], [size[0] - 3, size[1] * 0.5, size[2] - 3], "glassy_tip",
         rel=(0, -size[1] + 0.5, 0), offset=(0, -size[1] * 0.25, 0), rot=(0, 25, 0))
# great obsidian blades bursting out of the masses' corners, leaning out: they break the pillar's outline
BLADES = [("base", (38, -37), 26, [12, 30, 7], 42, 0), ("base", (-40, 37), 24, [10, 24, 6], 46, 10),
          ("lower", (-35, -27), 70, [11, 34, 7], 38, -8), ("lower", (27, 35), 88, [9, 26, 6], 44, 12),
          ("middle", (35, -35), 132, [10, 28, 6], 48, -6), ("middle", (-27, 27), 140, [8, 20, 5], 50, 8),
          ("lower", (-36, 34), 44, [8, 20, 5], 52, 0)]
for k, (parent, (x, z), y, size, tilt, roll) in enumerate(BLADES):
    yaw = math.degrees(math.atan2(x, z))
    c = part(f"crystal_{k}", parent, size, "glassy", at=(x, y, z), offset=(0, size[1] / 2 - 3, 0),
             wrot=(tilt, yaw, roll))
    th = round(size[1] * 1.1) / 2
    part(f"crystal_{k}_tip", c["id"], [max(3, size[0] - 4), th, max(2.5, size[2] - 2)], "glassy_tip",
         rel=(0, size[1] - 3.5, 0), offset=(0, th / 2, 0), rot=(10, 0, 8))

# ======================================================================= the crown of spires and the horns


def spire(sid, parent, at, w, h, lean, yaw, style="glassy", two=False):
    """A jagged three-piece spire (`two`: base and tip only) leaning `lean` degrees out along `yaw`."""
    if two:
        h0, h2 = (round(h * f * 2) / 2 for f in (0.6, 0.5))
        b = part(sid, parent, [w, h0, w], style, at=at, offset=(0, h0 / 2, 0), wrot=(lean, yaw, 0))
        w2 = max(2.5, round(w * 0.5 * 2) / 2)
        part(sid + "_tip", b["id"], [w2, h2, w2], "glassy_tip", rel=(0, h0 - 1, 0), offset=(0, h2 / 2, 0),
             rot=(lean * 0.3, 20, 0))
        return
    h0, h1, h2 = (round(h * f * 2) / 2 for f in (0.46, 0.34, 0.3))
    w1, w2 = (max(2.5, round(w * f * 2) / 2) for f in (0.66, 0.36))
    b = part(sid, parent, [w, h0, w], style, at=at, offset=(0, h0 / 2, 0), wrot=(lean, yaw, 0))
    m = part(sid + "_mid", b["id"], [w1, h1, w1], style, rel=(0, h0 - 1, 0), offset=(0, h1 / 2, 0),
             rot=(lean * 0.25, 18, 0))
    part(sid + "_tip", m["id"], [w2, h2, w2], "glassy_tip", rel=(0, h1 - 1, 0), offset=(0, h2 / 2, 0),
         rot=(lean * 0.3, -14, 0))


rng = random.Random(8)
CROWN = [((0, 0), 20, 72, 0, 0, False)]
for k in range(4):
    a = 45 + 90 * k + rng.uniform(-10, 10)
    CROWN.append(((11 * math.sin(math.radians(a)), 11 * math.cos(math.radians(a))), 14, rng.uniform(44, 56),
                  rng.uniform(10, 18), a, False))
for k in range(8):
    a = 22.5 + 45 * k + rng.uniform(-8, 8)
    rr = 18 if k % 2 else 20
    CROWN.append(((rr * math.sin(math.radians(a)), rr * math.cos(math.radians(a))), rng.choice((10, 11, 12)),
                  rng.uniform(26, 38), rng.uniform(24, 34), a, False))
for k in range(8):
    a = 45 * k + rng.uniform(-6, 6)
    CROWN.append(((25 * math.sin(math.radians(a)), 25 * math.cos(math.radians(a))), 7, rng.uniform(13, 19),
                  rng.uniform(40, 52), a, True))
for k, ((x, z), w, h, lean, a, two) in enumerate(CROWN):
    spire(f"spire_{k}", "cap", (x, 246, z), w, round(h * 2) / 2, lean, a, two=two)
HORNS = [((33, 33), 12, 40, 30), ((-33, 33), 11, 32, 26), ((33, -33), 11, 34, 28), ((-33, -33), 12, 42, 32)]
for k, ((x, z), w, h, lean) in enumerate(HORNS):
    spire(f"horn_{k}", "head", (x, 213, z), w, h, lean, math.degrees(math.atan2(x, z)))

# ======================================================================= the eyes, lids and brows
styles["eye"] = {"ramp": "eye", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True}, "art_key": EYE_KEY}
styles["iris"] = {"ramp": "eye", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True}, "art_key": IRIS_KEY}
LID = [22, 6, 3.5]
styles["lid"] = obsidian(4.2, seams=False, stamps=[
    st("front", "bottom-left", ["m" * 44, "M" * 44, "u" * 44], {"u": "obsidian:0", "M": "obsidian:7", "m": "obsidian:6"}),
    st("bottom", "top-left", ["u" * 44] * 7, {"u": "obsidian:0"})])
styles["lidlow"] = obsidian(3.8, seams=False, stamps=[st("top", "top-left", ["M" * 68] * 2 + ["m" * 68] * 3,
                                                         {"M": "obsidian:7", "m": "obsidian:5"})])
styles["brow"] = obsidian(3.8, seams=False, stamps=[
    st("bottom", "top-left", ["1" * 52, "k" * 52] + ["K" * 52] * 14, dict(CRACK_KEY))])
for k, ((nx, nz), ry) in enumerate(EYE_DIRS):
    f = bone(f"face_{k}", "head", at=(nx * HEAD_HALF, EYE_Y, nz * HEAD_HALF), rot=(0, ry, 0))
    card(f"eye_{k}", f"face_{k}", eye_art(EW * D, EH * D), "eye", rel=(0, 0, 0.3))
    card(f"iris_{k}", f"eye_{k}", iris_art(IRIS * D), "iris", rel=(0, -1.0, 0.3))
    for sgn, side in ((1, "l"), (-1, "r")):
        # the heavy upper lid: two slabs dipping to the middle over the eye's top
        part(f"lid_{k}_{side}", f"face_{k}", LID, "lid", rel=(sgn * 11.0, EH / 2 + 0.8, LID[2] / 2), rot=(0, 0, sgn * 9))
        # the glaring brow above it
        part(f"brow_{k}_{side}", f"face_{k}", [26, 8, 8], "brow", rel=(sgn * 12.5, EH / 2 + 10.5, 4.0),
             rot=(-6, 0, sgn * 14))
    part(f"lidlow_{k}", f"face_{k}", [34, 3, 2.5], "lidlow", rel=(0, -EH / 2 - 1.5, 1.25))

# ======================================================================= the glowing scars (shown as it weakens)
styles["scar"] = {"ramp": "crying", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True},
                  "art_key": dict(CRACK_KEY)}
# (mass, offset from the mass's centre in its own frame, the card's yaw, texels wide, tall): just proud of a face
SCARS = [("lower", (6, -4, 32.2), 0, 52, 96), ("middle", (32.2, 0, 8), 90, 40, 72), ("head", (14, 14, -40.2), 180, 34, 52),
         ("lower", (32.2, -14, -6), 90, 40, 64), ("middle", (-10, 2, 32.2), 0, 30, 56), ("cap", (-28.2, 0, 6), -90, 28, 40)]
for k, (mass, rel, ry, w, h) in enumerate(SCARS):
    art = fissure(w, h, seed=700 + k, x0=w // 2, branches=3, width=3, hot=7, cool=3)
    card(f"scar_{k}", mass, art, "scar", rel=rel, rot=(0, ry, 0))

# ======================================================================= rubble round its foot (on the floor)
styles["rubble_end"] = {"ramp": "endstone", "tone": 3.6, "rim": {"light": 1, "dark": 1, "light_shift": 1.6,
                                                                  "dark_shift": -1.1}, "brush": {"off": True},
                        "layers": [{"id": "pits", "op": "spots", "count": 5, "radius": [0.3, 0.6], "shift": -1.4},
                                   {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.6}]}
styles["rubble_purpur"] = {"ramp": "purpur", "tone": 4.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.6,
                                                                   "dark_shift": -1.1}, "brush": {"off": True},
                           "layers": [{"id": "bricks", "op": "scales", "shape": "square", "along": "x",
                                       "size": [3.0, 1.5], "gap": 0.5, "highlight": 0.8, "shadow": -1.2,
                                       "jitter": 0.3}]}
bone("debris", "body", at=(0, 0, 0))
rng = random.Random(17)
for k in range(14):
    a = 360.0 * k / 14 + rng.uniform(-9, 9)
    rad = rng.uniform(47, 62)
    kind = ("veined", "stone", "rubble_end", "stone", "veined", "rubble_purpur", "stone")[k % 7]
    size = [rng.choice((4, 5, 6, 7)), rng.choice((3, 3.5, 4)), rng.choice((4, 5, 6))]
    x, z = rad * math.sin(math.radians(a)), rad * math.cos(math.radians(a))
    if 40 < x < 60 and 10 < z < 34:
        continue                                           # not on the step
    part(f"rubble_{k}", "debris", size, kind, centre=(x, size[1] * 0.3, z),
         rot=(rng.uniform(-18, 18), rng.uniform(0, 90), rng.uniform(-18, 18)))

# ======================================================================= the floating shards, the halo, the rune rings
bone("shards", None, at=(0, 46, 0))
SHARDS = []
rng = random.Random(11)
for k in range(10):
    a = 360.0 * k / 10 + rng.uniform(-10, 10)
    rad = rng.uniform(60, 70)
    y = rng.uniform(-8, 12)
    size = [rng.choice((5, 6, 7)), rng.choice((7, 8, 10, 12)), rng.choice((4, 5, 6))]
    sid = f"shard_{k}"
    part(sid, "shards", size, "veined" if k % 3 == 0 else "glassy",
         rel=(rad * math.sin(math.radians(a)), y, rad * math.cos(math.radians(a))),
         rot=(rng.uniform(-35, 35), rng.uniform(0, 90), rng.uniform(-40, 40)))
    part(sid + "_tip", sid, [max(2.5, size[0] - 3), size[1] * 0.5, max(2.5, size[2] - 2)], "glassy_tip",
         rel=(0, size[1] / 2 + size[1] * 0.25 - 0.5, 0), rot=(0, 30, 0))
    SHARDS.append((sid, a, rad, y))
bone("halo", None, at=(0, 258, 0))
HALO = []
for k in range(6):
    a = 360.0 * k / 6 + rng.uniform(-12, 12)
    rad = rng.uniform(36, 42)
    size = [rng.choice((3, 4)), rng.choice((6, 7, 8)), rng.choice((3, 4))]
    hid = f"halo_{k}"
    part(hid, "halo", size, "glassy", rel=(rad * math.sin(math.radians(a)), rng.uniform(-6, 6),
                                           rad * math.cos(math.radians(a))),
         rot=(rng.uniform(-25, 25), rng.uniform(0, 90), rng.uniform(-25, 25)))
    HALO.append(hid)
styles["glyph"] = {"ramp": "crying", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True},
                   "art_key": GLYPH_KEY}
RINGS = [("runes_0", 80, 60, 12, 0), ("runes_1", 240, 50, 10, 5)]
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
LID_DROP = 5.0          # how far the upper lids droop over a sleeping eye


def lids(k, dy):
    return [f"lid_{k}_l", f"lid_{k}_r"], dy


def blink(k, t, length, dur=0.24):
    ks = [[0, [0, 0, 0]], [round(t, 3), [0, 0, 0]], [round(t + dur * 0.4, 3), [0, -0.92, 0]],
          [round(t + dur * 0.6, 3), [0, -0.92, 0]], [round(t + dur, 3), [0, 0, 0]], [length, [0, 0, 0]]]
    out = [{"part": f"eye_{k}", "channel": "scale", "ease": "ease", "keys": ks}]
    for side in "lr":
        out.append({"part": f"lid_{k}_{side}", "channel": "position", "ease": "ease", "keys": [
            [0, [0, 0, 0]], [round(t, 3), [0, 0, 0]], [round(t + dur * 0.4, 3), [0, -LID_DROP * 1.4, 0]],
            [round(t + dur * 0.6, 3), [0, -LID_DROP * 1.4, 0]], [round(t + dur, 3), [0, 0, 0]], [length, [0, 0, 0]]]})
    return out


def hold(part_, ch, v, length, ease="linear"):
    return {"part": part_, "channel": ch, "ease": ease, "keys": [[0, v], [length, v]]}


ANIM = {}
# ---- idle: the irises roam, the eyes blink out of step, the shards and runes drift round and bob
# (the game turns the rings and shards itself, slowly, faster as it weakens: MonolithRenderer)
tr = [spin("shards", LEN_IDLE, 1.0), spin("halo", LEN_IDLE, -1.0), spin("runes_0", LEN_IDLE, 1.0),
      spin("runes_1", LEN_IDLE, -1.0)]
for k, t in zip(EYES, (1.3, 4.1, 2.6, 5.0)):
    tr += blink(k, t, LEN_IDLE)
    tr.append(osc(f"iris_{k}", None, [2.6, 0.6, 0], 1, 0.23 * k, ch="position"))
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
ANIM["idle"] = {"length": LEN_IDLE, "loop": True, "tracks": tr}

# ---- sleep: the eyes narrowed to glowing slits under drooping lids, the shards settled low, the runes dim and still
L = 4.0
tr = [hold(f"eye_{k}", "scale", [0, -0.86, 0], L) for k in EYES]
tr += [hold(f"iris_{k}", "scale", [-0.4, 0, 0], L) for k in EYES]
tr += [hold(f"lid_{k}_{s}", "position", [0, -LID_DROP, 0], L) for k in EYES for s in "lr"]
tr.append(hold("shards", "position", [0, -14, 0], L))
tr.append(osc("shards", "y", 4, 1))
tr.append(hold("runes_0", "scale", [-0.99, -0.99, -0.99], L))
tr.append(hold("runes_1", "scale", [-0.99, -0.99, -0.99], L))
for sid, a, rad, y in SHARDS:
    tr.append(osc(sid, None, [0, 0.8, 0], 1, (sum(map(ord, sid)) % 9) / 9.0, ch="position"))
ANIM["sleep"] = {"length": L, "loop": True, "tracks": tr}

# ---- wake: the lids lift and the eyes snap open one by one (overshoot, settle), the shards lift, the stone shudders
L = 2.0
tr = []
for k, t0 in zip(EYES, (0.2, 0.45, 0.7, 0.95)):
    tr.append({"part": f"eye_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [0, -0.86, 0]], [t0, [0, -0.86, 0]], [t0 + 0.12, [0.06, 0.28, 0], "out"], [t0 + 0.3, [0, -0.08, 0]],
        [t0 + 0.45, [0, 0, 0]], [L, [0, 0, 0]]]})
    tr.append({"part": f"iris_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [-0.4, 0, 0]], [t0, [-0.4, 0, 0]], [t0 + 0.2, [-0.3, -0.3, 0]], [t0 + 0.6, [0, 0, 0]], [L, [0, 0, 0]]]})
    for s in "lr":
        tr.append({"part": f"lid_{k}_{s}", "channel": "position", "ease": "ease", "keys": [
            [0, [0, -LID_DROP, 0]], [t0, [0, -LID_DROP, 0]], [t0 + 0.12, [0, 1.5, 0], "out"], [t0 + 0.35, [0, 0, 0]],
            [L, [0, 0, 0]]]})
tr.append({"part": "shards", "channel": "position", "ease": "ease",
           "keys": [[0, [0, -14, 0]], [0.3, [0, -15, 0]], [1.3, [0, 3, 0], "out"], [L, [0, 0, 0]]]})
tr.append(keys("shards", "y", [[0, 0], [0.4, 0], [2.0, 120]]))
for ring in ("runes_0", "runes_1"):
    tr.append({"part": ring, "channel": "scale", "ease": "ease",
               "keys": [[0, [-0.99, -0.99, -0.99]], [0.6, [-0.99, -0.99, -0.99]], [1.4, [0.1, 0.1, 0.1], "out"],
                        [L, [0, 0, 0]]]})
tr.append(shake("body", 0.1, 1.2, [0.5, 0, 0.6], freq=14))
ANIM["wake"] = {"length": L, "loop": False, "tracks": tr}

# ---- stare_k: that eye flares wide, its lids lift, its pupil tightens to a needle, it trembles
for k in EYES:
    L = 1.0
    ANIM[f"stare_{k}"] = {"length": L, "loop": True, "tracks": [
        hold(f"eye_{k}", "scale", [0.1, 0.3, 0], L),
        osc(f"eye_{k}", None, [0.03, 0.06, 0], 4, 0.0, ch="scale"),
        hold(f"iris_{k}", "scale", [-0.22, -0.08, 0], L),
        osc(f"iris_{k}", None, [0.3, 0.2, 0], 6, 0.0, ch="position"),
        hold(f"lid_{k}_l", "position", [0, 2.5, 0], L), hold(f"lid_{k}_r", "position", [0, 2.5, 0], L),
        hold(f"brow_{k}_l", "rotation", [0, 0, -5], L), hold(f"brow_{k}_r", "rotation", [0, 0, 5], L)]}

# ---- shudder: the whole stack trembles (hurt, the shrug that throws you off its ledges), the shards jitter
L = 0.8
ANIM["shudder"] = {"length": L, "loop": False, "tracks": [
    shake("body", 0.0, 0.7, [0.8, 0, 0.9], freq=16),
    jitter("shards", 0.0, 0.7, 2.0, step=0.05, axis=1, ch="position", seed=4),
    jitter("runes_0", 0.0, 0.7, 1.5, step=0.05, axis=1, ch="position", seed=5),
    jitter("runes_1", 0.0, 0.7, 1.5, step=0.05, axis=1, ch="position", seed=6)]}

# ---- summon: every eye blazes wide, the shards whirl out and up, the rune rings flare out, the stone grinds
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
    tr.append({"part": f"eye_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [0.25, [0, -0.6, 0]], [0.6, [0.14, 0.4, 0], "out"], [1.5, [0.14, 0.4, 0]], [2.0, [0, 0, 0]]]})
    tr.append({"part": f"iris_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [0.6, [-0.3, -0.15, 0]], [1.5, [-0.3, -0.15, 0]], [2.0, [0, 0, 0]]]})
    for s in "lr":
        tr.append({"part": f"lid_{k}_{s}", "channel": "position", "ease": "ease", "keys": [
            [0, [0, 0, 0]], [0.25, [0, -3, 0]], [0.6, [0, 3, 0], "out"], [1.5, [0, 3, 0]], [2.0, [0, 0, 0]]]})
for sid, a, rad, y in SHARDS:
    tr.append({"part": sid, "channel": "position", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [1.0, [12 * math.sin(math.radians(a)), 6, 12 * math.cos(math.radians(a))], "out"],
        [1.5, [14 * math.sin(math.radians(a)), 8, 14 * math.cos(math.radians(a))]], [2.0, [0, 0, 0]]]})
ANIM["summon"] = {"length": L, "loop": False, "tracks": tr}

# ---- death (4 s): the eyes flicker and gutter out under falling lids, the runes scatter and go out, the shards rain
# down, then the stack breaks: the cap topples off backwards, the eye stone slides forward off the middle mass and
# crashes down in front, the middle and lower masses lurch and settle askew. Ends in a heap.
L = 4.0
extra = [shake("body", 0.0, 1.2, [0.8, 0, 1.0], freq=12)]
for k, t_out in zip(EYES, (0.8, 1.05, 1.3, 1.5)):
    extra.append({"part": f"eye_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [0.12, [0.1, 0.3, 0]], [0.3, [0, -0.5, 0]], [0.42, [0, 0.1, 0]], [t_out - 0.2, [0, -0.3, 0]],
        [t_out - 0.1, [0, 0.0, 0]], [t_out, [0, -0.97, 0]], [L, [0, -0.97, 0]]]})
    for s in "lr":
        extra.append({"part": f"lid_{k}_{s}", "channel": "position", "ease": "ease", "keys": [
            [0, [0, 0, 0]], [t_out - 0.1, [0, 0, 0]], [t_out, [0, -LID_DROP * 1.4, 0]], [L, [0, -LID_DROP * 1.4, 0]]]})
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
for sp, tz in (("spire_5", 80), ("spire_9", -95), ("spire_0", 30)):
    extra.append({"part": sp, "channel": "rotation", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [1.5, [0, 0, 0]], [2.0, [40, 0, tz], "in"], [L, [40, 0, tz]]]})
ANIM["death"] = timeline(L, [(0.0, {}, None), (L, {}, None)], lock=False, extra=extra)

GLOW = ([f"eye_{k}" for k in EYES] + [f"iris_{k}" for k in EYES] + [c for c, _, _ in RUNE_CARDS]
        + [f"scar_{k}" for k in range(len(SCARS))])
spec = {
    "name": "Monolith",
    "description": "The Winterworks Monolith: a living god-pillar of glassy obsidian 16 blocks tall, stacked masses "
                   "offset into ledges and twisted, bound by rotated collars, carved with glowing runes, split by "
                   "crying-obsidian fissures, with four big flat-painted eyes of violet fire (glowing iris, slit "
                   "pupil) deep under heavy carved lids and glaring brows, a crown of jagged spires, horns, hanging "
                   "crystals, a ring of floating shards and rubble round its foot, a halo of shards and two circling "
                   "rings of glowing runes. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 2600, "colors": 72},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.7, "gradient": 0.2, "ao": 0.0},
    "brush": {"flow": "horizontal", "length": 2.0, "width": 0.5, "rough": 0.45, "overshoot": 0.3,
              "textures": {"obsidian": "crystal", "endstone": "stone", "purpur": "stone"}},
    "minecraft": {"fps": 20, "glow_parts": GLOW, "glow_ramps": ["crying", "eye"]},
    "render": {"background": "#2a2735", "hero": [-34, 12], "shadow": 0.4},
    "palette": {"ramps": PALETTE},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "monolith.json")
    dump(spec, out)
