"""Builds examples/monolith.json: the Monolith, the Winterworks "Living End" boss (mods/winterworks/docs/END_UPDATE.md
section 11).

    python examples/src/monolith.py examples/monolith.json

Exported into the mod with a fixed hash seed (PYTHONHASHSEED=0):

    python -m lowpix mc export examples/monolith.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith

A huge living pillar of obsidian, about 5 x 5 blocks and 16 tall, standing on the floor of its arena. It is a stack of
great block masses, each set a little off the one below so their edges make ledges you can stand on: a wide footing
(with a fallen chunk against it, a step up), a lower mass and a middle mass shifted opposite ways, the wide eye stone
that overhangs them, and a narrower cap crowned with glassy obsidian spires. Every face is painted at block
resolution like the vanilla obsidian and crying obsidian blocks, each mass with a lit lip along its top edge and a dark
seam under it, a glowing rune band round the footing, crying-obsidian fissures and drips, and tear trails.

The eye stone has an eye on every side: four big flat glowing violet eyes, painted flat on the stone (a card flush
with the face: an almond of light ringed by a dark crease, its iris a second flush card with violet rings and a black
slit pupil that slides to follow its prey), each under a heavy carved brow, with a dark socket and cracks round it and
crying-obsidian tears running down. A loose ring of obsidian chunks drifts round the eye stone.

Units are Minecraft pixels (16 per block), density 1 (one texel per pixel, like the vanilla blocks). The pole is
centred on x = z = 0 with its foot on y = 0. lowpix axes: Y up, faces +Z, "left" is +X. In the game it never turns,
so eye_0 looks south (+Z), eye_1 east (+X), eye_2 north (-Z), eye_3 west (-X), and the masses are exactly the boxes of
its collision (Monolith.MASSES): base [-40, 40] x [0, 32] x [-40, 40], step [40, 58] x [0, 16] x [12, 32], lower
[-36, 28] x [32, 104] x [-28, 36], middle [-28, 36] x [104, 152] x [-36, 28], head [-40, 40] x [152, 216] x [-40, 40],
cap [-28, 28] x [216, 248] x [-28, 28].

Contract (END_UPDATE.md section 11). Bones: body (root), the masses base, step, lower, middle, head, cap (the clips
only move them in `death`), spire_0..4 (on the cap), horn_0..3 (on the eye stone), crystal_0..3, face_0..3 (a pivot on each side of the eye stone) holding eye_k (a card, glowing; scaled in y to narrow and
shut) with iris_k (a card: rings and slit pupil, slid sideways to look) and the brow slabs brow_k_l, brow_k_r, shards (a separate root ring of chunks
shard_0..7). Clips: idle (6 s loop), sleep (4 s loop: the eyes are glowing slits), wake (2.0 s), stare_0..stare_3
(1.0 s loops, overlays on idle: that eye widens and its pupil tightens), shudder (0.8 s overlay), summon (2.0 s
overlay), death (4.0 s, alone: the stack breaks up and falls). Glow: the eyes, irises and every crying-obsidian texel.
Draw it with a cutout render type (entityCutoutNoCull): the eyes are alpha-cut cards.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, add, dump, jitter, osc, shake, spin, timeline  # noqa: E402
from hex_kit import keys as _keys  # noqa: E402
from monolith_kit import CRYING, EYEGLOW, OBSIDIAN, Face, box_stamps, mass, rune_band  # noqa: E402

D = 1
R = Rig(density=D, bone_style="pivot")
part, bone, card = R.part, R.bone, R.card


def keys(part_, axis, ks, ease="ease", ch=None):
    return _keys(part_, axis, ks, ease=ease, ch=ch)


# ======================================================================= the masses (lowpix px; collision boxes too)
MASSES = {   # name: (x0, x1, y0, y1, z0, z1)
    "base": (-40, 40, 0, 32, -40, 40),
    "step": (40, 58, 0, 16, 12, 32),
    "lower": (-36, 28, 32, 104, -28, 36),
    "middle": (-28, 36, 104, 152, -36, 28),
    "head": (-40, 40, 152, 216, -40, 40),
    "cap": (-28, 28, 216, 248, -28, 28),
}
EYE_Y = 184.0           # the eyes' centre height
EW, EH = 40, 18         # an eye card
IRIS = 16               # the iris card (a disc)
HEAD_HALF = 40.0
# eye k: (outward normal x, z) and the card's y rotation
EYE_DIRS = [((0, 1), 0), ((1, 0), 90), ((0, -1), 180), ((-1, 0), -90)]

# ======================================================================= painting
rng_paint = random.Random(5)


def carve_base(name, f):
    if name in ("top", "bottom"):
        if name == "top":                   # rubble and dust on the footing's ledges
            r = random.Random(3)
            for _ in range(40):
                x, y = r.randrange(f.w), r.randrange(f.h)
                f.put(x, y, r.choice((3, 4, 4, 5)))
        return
    rune_band(f, 9, seed=sum(map(ord, name)), step=9)
    # roots of crying obsidian creeping up from the ground
    r = random.Random(sum(map(ord, name)) + 9)
    for _ in range(2):
        x = r.randrange(6, f.w - 6)
        f.fissure([(x, f.h - 1), (x + r.choice((-2, 2)), f.h - 6), (x + r.choice((-3, 1, 3)), f.h - 9)], seed=x)


def carve_step(name, f):
    if name == "top":
        for x in range(f.w):
            f.add(x, f.h // 2 + (x % 3) - 1, -2)     # a crack across the broken chunk


def carve_lower(name, f):
    if name in ("top", "bottom"):
        return
    s = sum(map(ord, name))
    r = random.Random(s)
    if name in ("left", "back"):           # a great glowing fissure splitting the mass
        x0 = r.randrange(16, f.w - 16)
        pts = [(x0, 2)]
        y = 2
        while y < f.h - 4:
            y += r.randint(6, 11)
            pts.append((max(3, min(f.w - 4, pts[-1][0] + r.randint(-6, 6))), min(y, f.h - 3)))
        f.fissure(pts, width=1, hot=5, seed=s)
        bx, by = pts[len(pts) // 2]       # a branch
        f.fissure([(bx, by), (bx + r.choice((-7, 7)), by + 6), (bx + r.choice((-10, 10)), by + 11)], hot=3, seed=s + 1)
    else:
        for k in range(3):                 # old crying drips
            f.tear(r.randrange(4, f.w - 4), r.randrange(4, 30), r.randint(8, 18), seed=s + k)


def carve_middle(name, f):
    if name in ("top", "bottom"):
        return
    s = sum(map(ord, name)) * 3
    r = random.Random(s)
    # a carved frieze of chevrons along the top
    f.groove(0, 4, f.w - 1, 9)
    for x in range(1, f.w - 1, 6):
        for k in range(3):
            f.glow(x + k, 7 - k, 2 + k // 2)
            f.glow(x + 5 - k, 7 - k, 2 + k // 2)
    f.tear(r.randrange(6, f.w - 6), 12, r.randint(14, 24), seed=s)
    if name in ("front", "right"):
        x0 = r.randrange(10, f.w - 10)
        f.fissure([(x0, 14), (x0 + 3, 22), (x0 - 2, 31), (x0 + 1, f.h - 3)], hot=4, seed=s + 2)


def eye_rect():
    """The eye card on a head side face, in that face's texel coordinates (row 0 at the top, y = 216)."""
    x0 = int(HEAD_HALF - EW / 2)
    y0 = int(216 - EYE_Y - EH / 2)
    return x0, y0, x0 + EW - 1, y0 + EH - 1


def carve_head(name, f):
    if name == "bottom":
        return
    if name == "top":
        r = random.Random(4)
        for _ in range(30):
            f.put(r.randrange(f.w), r.randrange(f.h), r.choice((4, 5)))
        return
    s = sum(map(ord, name)) * 5
    r = random.Random(s)
    x0, y0, x1, y1 = eye_rect()
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # calm, carved stone round the eye, a dark socket stepping in to it and a lit lower rim
    for y in range(y0 - 7, y1 + 9):
        for x in range(x0 - 7, x1 + 8):
            if not f.ok(x, y):
                continue
            du = (x + 0.5 - cx) / (EW / 2 + 5)
            dv = (y + 0.5 - cy) / (EH / 2 + 5)
            d = du * du + dv * dv
            if d < 1.0:
                f.c[y][x] = None
                f.t[y][x] = 2 if f.t[y][x] < 2 else min(f.t[y][x], 3)
            du2 = (x + 0.5 - cx) / (EW / 2 + 2)
            dv2 = (y + 0.5 - cy) / (EH / 2 + 2)
            d2 = du2 * du2 + dv2 * dv2
            if d2 < 1.0:
                f.t[y][x] = 0 if y < cy + 2 else 1
            elif d2 < 1.25 and y > cy + 2:
                f.t[y][x] = 4 if d2 < 1.12 else 3      # the lit lower rim of the socket
    # cracks spreading from the socket's corners, and up under the brow
    for sgn in (-1, 1):
        ex = cx + sgn * (EW / 2 + 3)
        f.fissure([(int(ex), int(cy)), (int(ex + sgn * 5), int(cy - 3)), (int(ex + sgn * 9), int(cy - 2)),
                   (int(ex + sgn * 13), int(cy - 6))], hot=3, seed=s + sgn)
        f.fissure([(int(ex - sgn * 4), int(cy + 7)), (int(ex + sgn * 1), int(cy + 13)), (int(ex - sgn * 1), int(cy + 19))],
                  hot=2, seed=s + 5 + sgn)
    # tears: crying obsidian running down from both corners of the eye to the bottom of the stone
    for sgn, k in ((-1, 0), (1, 1)):
        tx = int(cx + sgn * (EW / 2 - 4))
        f.tear(tx, y1 + 3, f.h - y1 - 5, seed=s + 11 + k)
    # a glowing rune over the brow
    f.stamp(["..#..", ".###.", "#.#.#", ".###.", "..#.."], int(cx) - 2, 2, {"#": ("c", 4)})
    f.stamp([".....", "#####", "....."], int(cx) - 2, 0, {"#": ("t", 0)})


def carve_cap(name, f):
    if name in ("top", "bottom"):
        return
    # a crown band: a row of glowing teeth
    f.groove(0, 10, f.w - 1, 20)
    for x in range(2, f.w - 4, 7):
        for k in range(4):
            for j in range(k, 6 - k):
                f.glow(x + j - 1, 18 - k * 2, 1 + k // 2)
                f.glow(x + j - 1, 17 - k * 2, 1 + k // 2)


CRY = {   # crying obsidian blocks: (face, block col, block row) -> drips
    "base": {"front": {(1, 1): 1}, "left": {(3, 1): 2}, "back": {(0, 1): 1, (4, 0): 1}, "right": {(2, 1): 1}},
    "lower": {"front": {(2, 3): 2}, "right": {(0, 1): 1, (3, 4): 1}, "back": {(1, 0): 1}},
    "middle": {"left": {(2, 1): 2}, "back": {(3, 2): 1}},
    "head": {"top": {(1, 1): 1, (3, 3): 1}},
    "cap": {"front": {(0, 1): 1}, "back": {(2, 0): 1}, "top": {(1, 2): 1}},
}
CARVE = {"base": carve_base, "step": carve_step, "lower": carve_lower, "middle": carve_middle, "head": carve_head,
         "cap": carve_cap}
FLAT = {"light": 0, "dark": 0}
styles = {"pivot": {"ramp": "obsidian"}}
bone("body", None, at=(0, 0, 0))
for k, (nm, (x0, x1, y0, y1, z0, z1)) in enumerate(MASSES.items()):
    size = [x1 - x0, y1 - y0, z1 - z0]
    styles[nm] = {"ramp": "obsidian", "tone": 1, "light": 0, "rim": FLAT,
                  "stamps": mass(size, seed=41 + k * 7, crying=CRY.get(nm), carve=CARVE[nm], calm=nm == "head")}
    part(nm, "body", size, nm, centre=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def glassy(size, seed, rise=True):
    """A glassy obsidian crystal: tiles a shade lighter, a bright top edge, pale glints."""
    def carve(name, f):
        for y in range(f.h):
            for x in range(f.w):
                f.add(x, y, 1 if name != "bottom" else 0)
        if name not in ("top", "bottom"):
            for y in range(f.h):
                f.add(f.w // 2, y, 2)          # a lit facet down the middle
    return mass(size, seed, carve=carve, lip=2, seam=1)


# ======================================================================= the crown of spires
SPIRES = [  # (x, z, size, rot)
    ((0, 0), [16, 26, 16], (0, 45, 0)),
    ((17, 17), [10, 16, 10], (-14, 45, 16)),
    ((-17, 17), [10, 13, 10], (-16, -45, -14)),
    ((17, -17), [10, 12, 10], (16, -45, 14)),
    ((-17, -17), [10, 18, 10], (15, 45, -16)),
]
for k, ((x, z), size, rot) in enumerate(SPIRES):
    st = f"spire_{k}"
    styles[st] = {"ramp": "obsidian", "tone": 2, "light": 0, "rim": FLAT, "stamps": glassy(size, 300 + k)}
    part(st, "cap", size, st, at=(x, 247, z), offset=(0, size[1] / 2, 0), rot=rot)
    tip = [max(4, size[0] // 2), max(5, size[1] // 2), max(4, size[2] // 2)]
    styles[st + "_tip"] = {"ramp": "obsidian", "tone": 3, "light": 0, "rim": FLAT, "stamps": glassy(tip, 400 + k)}
    part(st + "_tip", st, tip, st + "_tip", rel=(0, size[1] - 1, 0), offset=(0, tip[1] / 2, 0), rot=(0, 20, 0))

# ======================================================================= horns and crystals
# great glassy obsidian horns rising out of the eye stone's top corners, leaning out; crystals jutting from the masses
HORNS = [((34, 34), [9, 22, 9], 34), ((-34, 34), [9, 18, 9], 30), ((34, -34), [9, 19, 9], 31), ((-34, -34), [9, 24, 9], 36)]
for k, ((x, z), size, tilt) in enumerate(HORNS):
    yaw = math.degrees(math.atan2(x, z))
    hid = f"horn_{k}"
    styles[hid] = {"ramp": "obsidian", "tone": 2, "light": 0, "rim": FLAT, "stamps": glassy(size, 320 + k)}
    part(hid, "head", size, hid, at=(x, 210, z), offset=(0, size[1] / 2, 0), rot=(tilt, yaw, 0))
    tip = [6, int(size[1] * 0.7), 6]
    styles[hid + "_tip"] = {"ramp": "obsidian", "tone": 3, "light": 0, "rim": FLAT, "stamps": glassy(tip, 330 + k)}
    part(hid + "_tip", hid, tip, hid + "_tip", rel=(0, size[1] - 1, 0), offset=(0, tip[1] / 2, 0), rot=(14, 0, 0))
CRYSTALS = [((38, -38), 28, [7, 13, 7], 40), ((-38, 38), 26, [6, 11, 6], 44), ((-34, -26), 100, [6, 12, 6], 38),
            ((26, 34), 98, [6, 10, 6], 42)]
for k, ((x, z), y, size, tilt) in enumerate(CRYSTALS):
    yaw = math.degrees(math.atan2(x, z))
    cid = f"crystal_{k}"
    styles[cid] = {"ramp": "obsidian", "tone": 3, "light": 0, "rim": FLAT, "stamps": glassy(size, 340 + k)}
    part(cid, "body", size, cid, at=(x, y, z), offset=(0, size[1] / 2 - 2, 0), rot=(tilt, yaw, 0))

# ======================================================================= the eyes and brows


def eye_art():
    """28 x 14: an almond of violet light in a dark crease, shaded under its lid, hottest in the middle."""
    rows = []
    for y in range(EH):
        row = ""
        for x in range(EW):
            u = (x + 0.5 - EW / 2) / (EW / 2)
            v = (y + 0.5 - EH / 2) / (EH / 2)
            lim = (1.0 - abs(u) ** 1.7) ** 0.75
            inner = (1.0 - abs(u * 1.08) ** 1.7) ** 0.75 if abs(u * 1.08) < 1 else 0
            if abs(v) > lim:
                row += "."
            elif abs(v) > inner * 0.80 or abs(u) > 0.93:
                row += "k"                                   # the crease
            elif v < -0.38 * inner:
                row += "l" if v < -0.6 * inner else "m"      # shaded under the upper lid
            elif abs(u) > 0.7:
                row += "m"
            elif v > 0.45 * inner:
                row += "s"
            else:
                row += "S" if abs(u) > 0.4 else "T"
        rows.append(row)
    return rows


def iris_art():
    """12 x 12: violet rings round a black slit pupil with a hot rim."""
    rows = []
    c = IRIS / 2
    for y in range(IRIS):
        row = ""
        for x in range(IRIS):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c)
            px = abs(x + 0.5 - c)
            py = abs(y + 0.5 - c)
            if d > c:
                row += "."
            elif px < 1.0 and py < 4.6 - (0.0 if px < 0.5 else 1.0):
                row += "p"                                 # the slit
            elif px < 2.0 and py < 4.0:
                row += "h"                                 # its hot rim
            elif d > c - 1.0:
                row += "o"                                 # the dark outer ring
            elif d > c - 2.2:
                row += "i"
            else:
                row += "j"
        rows.append(row)
    return rows


EYE_KEY = {"k": "obsidian:0", "l": "eyeglow:1", "m": "eyeglow:2", "s": "eyeglow:3", "S": "eyeglow:4", "T": "eyeglow:5"}
IRIS_KEY = {"o": "crying:0", "i": "crying:2", "j": "crying:4", "h": "eyeglow:6", "p": "obsidian:0"}
styles["eye"] = {"ramp": "eyeglow", "tone": 3, "light": 0, "rim": FLAT, "art_key": EYE_KEY}
styles["iris"] = {"ramp": "crying", "tone": 3, "light": 0, "rim": FLAT, "art_key": IRIS_KEY}
styles["brow"] = {"ramp": "obsidian", "tone": 2, "light": 0, "rim": FLAT,
                  "stamps": mass([24, 7, 8], 77, carve=lambda n, f: [f.add(x, f.h - 1, -2) for x in range(f.w)]
                                 if n in ("front", "back") else None, lip=2, seam=1)}
for k, ((nx, nz), ry) in enumerate(EYE_DIRS):
    bone(f"face_{k}", "head", at=(nx * HEAD_HALF, EYE_Y, nz * HEAD_HALF), rot=(0, ry, 0))
    card(f"eye_{k}", f"face_{k}", eye_art(), "eye", rel=(0, 0, 0.25))
    card(f"iris_{k}", f"eye_{k}", iris_art(), "iris", rel=(0, -0.5, 0.25))
    # a heavy brow over it, two slabs slanting down to the middle: a glare
    for sgn, side in ((1, "l"), (-1, "r")):
        part(f"brow_{k}_{side}", f"face_{k}", [24, 7, 8], "brow", rel=(sgn * 11.5, EH / 2 + 5.5, 3.0),
             rot=(0, 0, sgn * 13))

# ======================================================================= drifting chunks round the eye stone
bone("shards", "body", at=(0, 200, 0))
rng = random.Random(11)
SHARDS = []
for k in range(8):
    a = 360.0 * k / 8 + rng.uniform(-12, 12)
    rad = rng.uniform(54, 60)
    y = rng.uniform(-14, 22)
    size = [rng.choice([5, 6, 7]), rng.choice([5, 6, 8]), rng.choice([4, 5, 6])]
    sid = f"shard_{k}"
    styles[sid] = {"ramp": "obsidian", "tone": 2, "light": 0, "rim": FLAT,
                   "stamps": mass(size, 500 + k, crying={"front": {(0, 0): 1}} if k % 3 == 0 else None, lip=1, seam=1)}
    part(sid, "shards", size, sid, rel=(rad * math.sin(math.radians(a)), y, rad * math.cos(math.radians(a))),
         rot=(rng.uniform(-30, 30), rng.uniform(0, 90), rng.uniform(-35, 35)))
    SHARDS.append((sid, a, rad, y))

# ======================================================================= clips
EYES = range(4)
LEN_IDLE = 6.0


def eye_scale(k, sy, sx=0.0):
    return {f"eye_{k}": {"s": [sx, sy, 0]}}


def blink(k, t, length, dur=0.22):
    return {"part": f"eye_{k}", "channel": "scale", "ease": "ease",
            "keys": [[0, [0, 0, 0]], [round(t, 3), [0, 0, 0]], [round(t + dur * 0.4, 3), [0, -0.92, 0]],
                     [round(t + dur * 0.6, 3), [0, -0.92, 0]], [round(t + dur, 3), [0, 0, 0]], [length, [0, 0, 0]]]}


ANIM = {}
# ---- idle: the irises roam, the eyes blink out of step, the chunks drift round and bob
tr = [spin("shards", LEN_IDLE, 1.0)]
for k, t in zip(EYES, (1.3, 4.1, 2.6, 5.0)):
    tr.append(blink(k, t, LEN_IDLE))
    tr.append(osc(f"iris_{k}", None, [2.4, 0.6, 0], 1, 0.23 * k, ch="position"))
for sid, a, rad, y in SHARDS:
    h = sum(map(ord, sid))
    tr += [osc(sid, None, [0, 2.0, 0], 2, (h % 10) / 10.0, ch="position"), osc(sid, "x", 18, 1, (h % 7) / 7.0),
           osc(sid, "z", 14, 1, (h % 5) / 5.0)]
ANIM["idle"] = {"length": LEN_IDLE, "loop": True, "tracks": tr}

# ---- sleep: the eyes narrowed to glowing slits, the chunks settled low and still
L = 4.0
tr = [{"part": f"eye_{k}", "channel": "scale", "ease": "linear", "keys": [[0, [0, -0.86, 0]], [L, [0, -0.86, 0]]]}
      for k in EYES]
tr += [{"part": f"iris_{k}", "channel": "scale", "ease": "linear", "keys": [[0, [-0.4, 0, 0]], [L, [-0.4, 0, 0]]]}
       for k in EYES]
tr.append({"part": "shards", "channel": "position", "ease": "linear", "keys": [[0, [0, -10, 0]], [L, [0, -10, 0]]]})
tr.append(osc("shards", "y", 4, 1))
for sid, a, rad, y in SHARDS:
    tr.append(osc(sid, None, [0, 0.8, 0], 1, (sum(map(ord, sid)) % 9) / 9.0, ch="position"))
ANIM["sleep"] = {"length": L, "loop": True, "tracks": tr}

# ---- wake: the eyes snap open one by one (overshoot, then settle), the chunks lift, the stone shudders
L = 2.0
tr = []
for k, t0 in zip(EYES, (0.2, 0.45, 0.7, 0.95)):
    tr.append({"part": f"eye_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [0, -0.86, 0]], [t0, [0, -0.86, 0]], [t0 + 0.12, [0.06, 0.28, 0], "out"], [t0 + 0.3, [0, -0.08, 0]],
        [t0 + 0.45, [0, 0, 0]], [L, [0, 0, 0]]]})
    tr.append({"part": f"iris_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [-0.4, 0, 0]], [t0, [-0.4, 0, 0]], [t0 + 0.2, [-0.3, -0.3, 0]], [t0 + 0.6, [0, 0, 0]], [L, [0, 0, 0]]]})
tr.append({"part": "shards", "channel": "position", "ease": "ease",
           "keys": [[0, [0, -10, 0]], [0.3, [0, -11, 0]], [1.3, [0, 3, 0], "out"], [L, [0, 0, 0]]]})
tr.append(keys("shards", "y", [[0, 0], [0.4, 0], [2.0, 160]]))
tr.append(shake("body", 0.1, 1.2, [0.5, 0, 0.6], freq=14))
ANIM["wake"] = {"length": L, "loop": False, "tracks": tr}

# ---- stare_k: that eye flares wide, its pupil tightens to a needle, it trembles
for k in EYES:
    L = 1.0
    ANIM[f"stare_{k}"] = {"length": L, "loop": True, "tracks": [
        {"part": f"eye_{k}", "channel": "scale", "ease": "linear", "keys": [[0, [0.1, 0.32, 0]], [L, [0.1, 0.32, 0]]]},
        osc(f"eye_{k}", None, [0.03, 0.06, 0], 4, 0.0, ch="scale"),
        {"part": f"iris_{k}", "channel": "scale", "ease": "linear", "keys": [[0, [-0.22, -0.1, 0]], [L, [-0.22, -0.1, 0]]]},
        osc(f"iris_{k}", None, [0.3, 0.2, 0], 6, 0.0, ch="position")]}

# ---- shudder: the whole stack trembles (hurt, the shrug that throws you off its ledges), the chunks jitter
L = 0.8
ANIM["shudder"] = {"length": L, "loop": False, "tracks": [
    shake("body", 0.0, 0.7, [0.8, 0, 0.9], freq=16),
    jitter("shards", 0.0, 0.7, 2.0, step=0.05, axis=1, ch="position", seed=4)]}

# ---- summon: every eye blazes wide, the chunks whirl out and up, the stone grinds
L = 2.0
tr = [shake("body", 0.3, 1.6, [0.6, 0, 0.7], freq=12),
      keys("shards", "y", [[0, 0], [0.3, 0], [1.6, 540, "inout_back"], [2.0, 540]]),
      {"part": "shards", "channel": "position", "ease": "ease",
       "keys": [[0, [0, 0, 0]], [0.5, [0, 6, 0]], [1.4, [0, 14, 0]], [2.0, [0, 0, 0]]]}]
for k in EYES:
    tr.append({"part": f"eye_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [0.25, [0, -0.6, 0]], [0.6, [0.14, 0.4, 0], "out"], [1.5, [0.14, 0.4, 0]], [2.0, [0, 0, 0]]]})
    tr.append({"part": f"iris_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [0.6, [-0.3, -0.15, 0]], [1.5, [-0.3, -0.15, 0]], [2.0, [0, 0, 0]]]})
for sid, a, rad, y in SHARDS:
    tr.append({"part": sid, "channel": "position", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [1.0, [10 * math.sin(math.radians(a)), 4, 10 * math.cos(math.radians(a))], "out"],
        [1.5, [12 * math.sin(math.radians(a)), 6, 12 * math.cos(math.radians(a))]], [2.0, [0, 0, 0]]]})
ANIM["summon"] = {"length": L, "loop": False, "tracks": tr}

# ---- death (4 s): the eyes flicker and gutter out to slits, the chunks rain down, then the stack breaks: the cap
# topples off backwards, the eye stone slides forward off the middle mass and crashes down in front, the middle and
# lower masses lurch and settle askew. Ends in a heap.
L = 4.0
extra = [shake("body", 0.0, 1.2, [0.8, 0, 1.0], freq=12)]
for k, t_out in zip(EYES, (0.8, 1.05, 1.3, 1.5)):
    extra.append({"part": f"eye_{k}", "channel": "scale", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [0.12, [0.1, 0.3, 0]], [0.3, [0, -0.5, 0]], [0.42, [0, 0.1, 0]], [t_out - 0.2, [0, -0.3, 0]],
        [t_out - 0.1, [0, 0.0, 0]], [t_out, [0, -0.97, 0]], [L, [0, -0.97, 0]]]})
rng_d = random.Random(4)
for j, (sid, a, rad, y) in enumerate(SHARDS):
    t0 = 0.3 + 0.1 * j + rng_d.uniform(0, 0.1)
    drop = 200 + y - 3
    tumble = rng_d.choice((-1, 1)) * rng_d.uniform(70, 160)
    extra.append({"part": sid, "channel": "position", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [round(t0, 3), [0, 1, 0]], [round(t0 + 0.55, 3), [0, -drop, 0], "in"],
        [round(t0 + 0.65, 3), [0, -drop + 3, 0], "out"], [round(t0 + 0.75, 3), [0, -drop, 0], "in"], [L, [0, -drop, 0]]]})
    extra.append({"part": sid, "channel": "rotation", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [round(t0, 3), [0, 0, 0]], [round(t0 + 0.55, 3), [tumble * 0.4, 0, tumble], "in"],
        [L, [tumble * 0.4, 0, tumble]]]})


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
for st, dx, tz in (("spire_1", 30, 80), ("spire_4", -24, -95)):
    extra.append({"part": st, "channel": "rotation", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [1.5, [0, 0, 0]], [2.0, [40, 0, tz], "in"], [L, [40, 0, tz]]]})
ANIM["death"] = timeline(L, [(0.0, {}, None), (L, {}, None)], lock=False, extra=extra)

GLOW = [f"eye_{k}" for k in EYES] + [f"iris_{k}" for k in EYES]
spec = {
    "name": "Monolith",
    "description": "The Winterworks Monolith: a 16-block pillar of stacked obsidian masses, offset into ledges, painted "
                   "at block resolution like obsidian and crying obsidian, with four big flat glowing violet eyes "
                   "(one on each side of the eye stone, iris and slit pupil painted flat) under heavy carved brows, "
                   "rune bands, glowing fissures, tears, a crown of glassy spires and a ring of drifting chunks. "
                   "Minecraft pixel units, density 1.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 1200, "colors": 48},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.35, "gradient": 0.0, "ao": 0.0},
    "minecraft": {"fps": 20, "glow_parts": GLOW, "glow_ramps": ["crying", "eyeglow"]},
    "render": {"background": "#2a2735", "hero": [-34, 12], "shadow": 0.4},
    "palette": {"ramps": {"obsidian": OBSIDIAN, "crying": CRYING, "eyeglow": EYEGLOW}},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "monolith.json")
    dump(spec, out)
