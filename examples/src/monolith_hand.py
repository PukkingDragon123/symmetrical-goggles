"""Builds examples/monolith_hand.json: one of the Monolith's four giant hands (mods/winterworks/docs/END_UPDATE.md
section 11).

    python examples/src/monolith_hand.py examples/monolith_hand.json

Exported into the mod with a fixed hash seed (PYTHONHASHSEED=0):

    python -m lowpix mc export examples/monolith_hand.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith_hand

A giant hand of obsidian that bursts up out of the floor: a thick forearm rising from a crater of broken floor tiles
and glowing cracks, a cuff of carved obsidian at the wrist, a broad palm with a rune on its back, four long
two-jointed fingers and a thumb ending in pale glassy claws. It is painted at block resolution like the Monolith
itself (monolith_kit.py): obsidian tiles, crying-obsidian seams in the joints and veins up the arm.

Units are Minecraft pixels, density 1. The hand's base (where the arm leaves the floor) is the origin, the floor is
y = 0 and the palm faces +Z (towards its prey). Standing, it is about 8 blocks tall (claws at y = 130).

Contract (END_UPDATE.md section 11). Bones: crater (a separate root: the crack card `crack` flat on the floor, the
upturned floor slabs slab_0..7 and rubble_0..5), arm (the root of the hand: forearm, cuff, spikes), wrist, palm,
finger_0..3 (index to little finger) each with finger_k_tip and finger_k_claw, thumb, thumb_tip, thumb_claw.
Clips (the server times them, MonolithHand): telegraph (1.0 s: only the cracks, spreading), rise (0.6 s: it bursts
up, the slabs flung up), idle (2.0 s loop), slam (1.2 s: winds back, then topples forward and claps flat on the floor
at 0.8 s, palm down, the palm's middle 4.6 blocks out, the claws 8.2; ends lying flat), sweep (1.0 s loop: lying
flat, back up, no taller than 13 px, the fingers raking; play it over slam's last frame), grab (0.5 s: the fingers
splay and snap shut into a fist at 0.3 s; ends a fist), hold (1.0 s loop: the fist squeezing, raised 10 px), throw
(0.6 s: from the fist, wind back and fling, the fingers open at 0.38 s), sink (0.8 s: the fingers claw and it drags
down into the floor; play it over whatever pose it is in). Glow: the crying-obsidian texels and the cracks.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, add, dump, jitter, osc, shake, timeline  # noqa: E402
from hex_kit import keys as _keys  # noqa: E402
from monolith_kit import CRYING, EYEGLOW, GLYPHS, OBSIDIAN, mass  # noqa: E402

D = 1
R = Rig(density=D, bone_style="pivot")
part, bone, card = R.part, R.bone, R.card
FLAT = {"light": 0, "dark": 0}
styles = {"pivot": {"ramp": "obsidian"}}


def keys(part_, axis, ks, ease="ease", ch=None):
    return _keys(part_, axis, ks, ease=ease, ch=ch)


def style(name, size, seed, carve=None, crying=None, lip=2, seam=1, tone=1):
    styles[name] = {"ramp": "obsidian", "tone": tone, "light": 0, "rim": FLAT,
                    "stamps": mass(size, seed, crying=crying, carve=carve, lip=lip, seam=seam)}
    return name


# ======================================================================= paint
def carve_forearm(name, f):
    if name in ("top", "bottom"):
        return
    s = sum(map(ord, name))
    r = random.Random(s)
    # glowing veins climbing the arm
    x = r.randrange(5, f.w - 5)
    pts = [(x, f.h - 1)]
    y = f.h - 1
    while y > 6:
        y -= r.randint(6, 10)
        pts.append((max(2, min(f.w - 3, pts[-1][0] + r.randint(-4, 4))), max(y, 4)))
    f.fissure(pts, hot=4, seed=s)
    # banded, as if built of stacked blocks: a seam every 16 px
    for yy in range(16, f.h, 16):
        for xx in range(f.w):
            if f.c[yy][xx] is None:
                f.t[yy][xx] = 0
            f.add(xx, yy - 1, 2)


def carve_cuff(name, f):
    if name in ("top", "bottom"):
        return
    f.groove(0, 2, f.w - 1, 6)
    for x in range(2, f.w - 2, 4):
        f.glow(x, 4, 4 if x % 8 == 2 else 2)
        f.glow(x + 1, 4, 3)


def carve_palm(name, f):
    if name == "front":            # the palm: deep lines glowing faintly
        f.fissure([(4, 8), (12, 12), (22, 11), (32, 6)], hot=2, seed=3)
        f.fissure([(6, 20), (15, 18), (25, 21), (31, 26)], hot=2, seed=4)
        f.fissure([(18, 31), (17, 22), (19, 13)], hot=2, seed=5)


def carve_back(name, f):
    if name == "back":             # the rune on the back of the hand (faces away from its prey)
        g = GLYPHS[1]
        x0, y0 = f.w // 2 - 7, f.h // 2 - 10
        for gy, row in enumerate(g):
            for gx, ch in enumerate(row):
                if ch == "#":
                    for dy in range(3):
                        for dx in range(3):
                            pass
                    f.glow(x0 + gx * 3, y0 + gy * 3, 5)
                    f.glow(x0 + gx * 3 + 1, y0 + gy * 3, 4)
                    f.glow(x0 + gx * 3, y0 + gy * 3 + 1, 4)
                    f.glow(x0 + gx * 3 + 1, y0 + gy * 3 + 1, 3)
        f.groove(1, 1, f.w - 2, 1, lit_below=False)


def carve_finger(name, f):
    if name in ("top", "bottom"):
        return
    for x in range(f.w):          # the joint at its base glows
        f.glow(x, f.h - 1, 3 if 0 < x < f.w - 1 else 2)
        f.put(x, f.h - 2, 0)


def carve_claw(name, f):
    for y in range(f.h):
        for x in range(f.w):
            f.add(x, y, 3, lo=4)
    if name not in ("top", "bottom"):
        for y in range(f.h):
            f.add(f.w // 2, y, 1)


def carve_slab(name, f):
    """A broken floor tile: obsidian tiles with a lit grid, cracked."""
    if name == "top":
        for x in range(f.w):
            f.add(x, f.h // 2, -2)
        for y in range(f.h):
            f.add(f.w // 2, y, -2)
    else:
        for x in range(f.w):
            f.add(x, 0, 2)


# ======================================================================= the crater
bone("crater", None, at=(0, 0, 0))


def crack_art(n=64, seed=7):
    """Radial cracks splitting the floor from the middle: black lips, glowing crying-obsidian cores."""
    rng = random.Random(seed)
    g = [["."] * n for _ in range(n)]
    c = n / 2

    def plot(x, y, ch):
        if 0 <= x < n and 0 <= y < n:
            if ch == "k" and g[y][x] != ".":
                return
            g[y][x] = ch

    def branch(x, y, a, length, depth):
        for i in range(length):
            x += math.cos(a)
            y += math.sin(a)
            a += rng.uniform(-0.35, 0.35)
            xi, yi = int(round(x)), int(round(y))
            d = math.hypot(x - c, y - c) / c
            core = "C" if d < 0.35 else "c" if d < 0.7 else "b"
            plot(xi, yi, core)
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                plot(xi + dx, yi + dy, "k")
            if depth < 2 and rng.random() < 0.08:
                branch(x, y, a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.1), int(length * 0.45), depth + 1)
            if d > 0.97:
                break

    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.25, 0.25)
        branch(c + math.cos(a) * 9, c + math.sin(a) * 9, a, rng.randint(14, 24), 0)
    # the torn ring where the arm comes up: a dark rim with glowing chips
    for y in range(n):
        for x in range(n):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c)
            if 9.0 <= d < 11.0:
                g[y][x] = "k" if rng.random() < 0.8 else "c"
            elif 11.0 <= d < 12.5 and rng.random() < 0.35:
                g[y][x] = "d"
    return ["".join(r) for r in g]


styles["crack"] = {"ramp": "obsidian", "tone": 0, "light": 0, "rim": FLAT,
                   "art_key": {"k": "obsidian:0", "d": "obsidian:2", "b": "crying:1", "c": "crying:3", "C": "crying:5"}}
card("crack", "crater", crack_art(), "crack", plane="xz", rel=(0, 0.3, 0))
SLABS = []
rng = random.Random(21)
style("slab", [12, 4, 10], 600, carve=carve_slab)
style("slab_big", [14, 5, 12], 601, carve=carve_slab)
for k in range(8):
    a = 360.0 * k / 8 + rng.uniform(-14, 14)
    rad = rng.uniform(17, 21)
    big = k % 3 == 0
    size = [14, 5, 12] if big else [12, 4, 10]
    tilt = rng.uniform(28, 52)
    sid = f"slab_{k}"
    # the slab's inner edge is pushed up: tilt it about the tangent, its outer edge resting on the floor
    part(sid, "crater", size, "slab_big" if big else "slab", at=(rad * math.sin(math.radians(a)), 1.0, rad * math.cos(math.radians(a))),
         rot=(tilt, a, rng.uniform(-8, 8)))
    SLABS.append((sid, a, rad, tilt))
style("rubble", [4, 4, 4], 610, crying={"front": {(0, 0): 1}})
style("rubble_s", [3, 3, 3], 611)
RUBBLE = []
for k in range(6):
    a = 360.0 * (k + 0.5) / 6 + rng.uniform(-20, 20)
    rad = rng.uniform(23, 29)
    small = k % 2 == 1
    sid = f"rubble_{k}"
    part(sid, "crater", [3, 3, 3] if small else [4, 4, 4], "rubble_s" if small else "rubble",
         centre=(rad * math.sin(math.radians(a)), 1.5 if small else 2.0, rad * math.cos(math.radians(a))),
         rot=(rng.uniform(-30, 30), rng.uniform(0, 90), rng.uniform(-30, 30)))
    RUBBLE.append((sid, a, rad))

# ======================================================================= the hand
bone("arm", None, at=(0, 0, 0))
part("forearm", "arm", [22, 64, 20], style("forearm", [22, 64, 20], 620, carve=carve_forearm,
                                           crying={"left": {(0, 2): 1}}), centre=(0, 24, 0))
for k, (y, z, rx) in enumerate(((18, -10, -40), (36, -10, -35), (28, 10, 40))):
    part(f"spike_{k}", "arm", [5, 9, 5], style(f"spike_{k}", [5, 9, 5], 630 + k, carve=carve_claw), at=(0, y, z),
         offset=(0, 4, 0), rot=(rx, 45, 0))
part("cuff", "arm", [28, 9, 26], style("cuff", [28, 9, 26], 640, carve=carve_cuff), centre=(0, 54.5, 0))
bone("wrist", "arm", at=(0, 58, 0))
part("palm", "wrist", [36, 34, 14], style("palm", [36, 34, 14], 650, carve=carve_palm), centre=(0, 75, 0))
part("hand_back", "wrist", [28, 26, 3], style("hand_back", [28, 26, 3], 655, carve=carve_back), centre=(0, 75, -8.5))
part("knuckles", "wrist", [38, 6, 16], style("knuckles", [38, 6, 16], 660), centre=(0, 92, 0))

FINGERS = [(-13.5, 18, 15), (-4.5, 20, 16), (4.5, 19, 15), (13.5, 16, 13)]   # x, proximal, distal lengths
style("finger", [8, 18, 10], 670, carve=carve_finger)
style("finger_l", [8, 20, 10], 671, carve=carve_finger)
style("finger_s", [8, 16, 10], 672, carve=carve_finger)
style("tip", [7, 15, 9], 675, carve=carve_finger)
style("tip_l", [7, 16, 9], 676, carve=carve_finger)
style("tip_s", [7, 13, 9], 677, carve=carve_finger)
style("claw", [5, 7, 6], 680, carve=carve_claw)
for k, (x, l1, l2) in enumerate(FINGERS):
    sz = {18: "finger", 20: "finger_l", 19: "finger", 16: "finger_s"}[l1]
    l1 = {"finger": 18, "finger_l": 20, "finger_s": 16}[sz]
    tz = {15: "tip", 16: "tip_l", 13: "tip_s"}[l2]
    f = part(f"finger_{k}", "wrist", [8, l1, 10], sz, at=(x, 94, 1), offset=(0, l1 / 2, 0),
             rot=(6, 0, (k - 1.5) * -3.0))
    t = part(f"finger_{k}_tip", f["id"], [7, l2, 9], tz, rel=(0, l1 - 1, 0), offset=(0, l2 / 2, 0), rot=(10, 0, 0))
    part(f"finger_{k}_claw", t["id"], [5, 7, 6], "claw", rel=(0, l2 - 1, 0.5), offset=(0, 3, 0.5), rot=(22, 0, 0))
style("thumb", [9, 15, 10], 690, carve=carve_finger)
style("thumb_tip", [8, 12, 9], 691, carve=carve_finger)
th = part("thumb", "wrist", [9, 15, 10], "thumb", at=(17, 66, 2), offset=(0, 7.5, 0), rot=(10, -10, -42))
tt = part("thumb_tip", "thumb", [8, 12, 9], "thumb_tip", rel=(0, 14, 0), offset=(0, 6, 0), rot=(14, 0, 8))
part("thumb_claw", "thumb_tip", [5, 7, 6], "claw", rel=(0, 11, 0.5), offset=(0, 3, 0.5), rot=(22, 0, 0))

# ======================================================================= clips
HIDE = -150.0        # the arm's offset when it is all under the floor


def digits(curl=0.0, tip=None, spread=0.0, thumb=0.0, thumb_in=0.0):
    tip = curl if tip is None else tip
    p = {}
    for k in range(4):
        fan = spread * (-1.0, -0.35, 0.35, 1.0)[k]
        p[f"finger_{k}"] = {"r": [curl, 0, -fan]}
        p[f"finger_{k}_tip"] = {"r": [tip, 0, 0]}
    p["thumb"] = {"r": [thumb, 0, thumb_in]}
    p["thumb_tip"] = {"r": [thumb * 0.8, 0, 0]}
    return p


def fist(tight=0.0):
    return digits(80 + tight, 88 + tight, thumb=40 + tight * 0.5, thumb_in=34)


def arm(rx=0.0, ry=0.0, rz=0.0, y=0.0, z=0.0, x=0.0):
    return {"arm": {"r": [rx, ry, rz], "p": [x, y, z]}}


def wrist(rx=0.0, rz=0.0):
    return {"wrist": {"r": [rx, 0, rz]}}


def slabs_hidden():
    p = {}
    for sid, a, rad, tilt in SLABS:
        p[sid] = {"p": [0, -8, 0], "r": [-tilt, 0, 0]}
    for sid, a, rad in RUBBLE:
        p[sid] = {"p": [0, -6, 0]}
    return p


def slabs_burst(k=1.0):
    p = {}
    for sid, a, rad, tilt in SLABS:
        p[sid] = {"p": [2 * k * math.sin(math.radians(a)), 7 * k, 2 * k * math.cos(math.radians(a))],
                  "r": [12 * k, 0, 0]}
    for sid, a, rad in RUBBLE:
        p[sid] = {"p": [4 * k * math.sin(math.radians(a)), 14 * k, 4 * k * math.cos(math.radians(a))]}
    return p


ANIM = {}
# ---- telegraph: the floor cracks, the cracks spreading out from the middle; the hand is all under the floor
L = 1.0
tr = [{"part": "crack", "channel": "scale", "ease": "ease",
       "keys": [[0, [-0.75, 0, -0.75]], [0.6, [-0.25, 0, -0.25], "out"], [1.0, [0, 0, 0]]]},
      {"part": "arm", "channel": "position", "ease": "linear", "keys": [[0, [0, HIDE, 0]], [L, [0, HIDE, 0]]]}]
for sid, p in slabs_hidden().items():
    tr.append({"part": sid, "channel": "position", "ease": "linear", "keys": [[0, p["p"]], [L, p["p"]]]})
    if "r" in p:
        tr.append({"part": sid, "channel": "rotation", "ease": "linear", "keys": [[0, p["r"]], [L, p["r"]]]})
ANIM["telegraph"] = {"length": L, "loop": False, "tracks": tr}

# ---- rise: it bursts up through the floor, fingers splayed, the slabs flung up and dropping back
ANIM["rise"] = timeline(0.6, [
    (0.0, add(arm(y=HIDE), digits(-12, -8, spread=10, thumb=-10, thumb_in=-12), slabs_hidden()), None),
    (0.12, add(arm(y=HIDE * 0.45, rx=-6), digits(-20, -14, spread=14, thumb=-14, thumb_in=-16), slabs_burst(1.0)), "out"),
    (0.32, add(arm(y=8, rx=-8), digits(-24, -18, spread=16, thumb=-16, thumb_in=-18), slabs_burst(0.5)), "out"),
    (0.45, add(arm(y=-2, rx=3), digits(-6, -4, spread=6), slabs_burst(-0.05)), "ease"),
    (0.6, {}, "ease"),
], lock=False, extra=[shake("arm", 0.32, 0.55, [2.0, 0, 1.5], freq=14)])

# ---- idle: it sways like a stalk, the fingers flex in a wave
L = 2.0
tr = [osc("arm", "x", 3, 1, 0.0), osc("arm", "z", 2.5, 1, 0.3), osc("wrist", "x", 5, 1, 0.15),
      osc("thumb", "x", 8, 1, 0.4)]
for k in range(4):
    tr += [osc(f"finger_{k}", "x", 9, 1, 0.08 * k + 0.2), osc(f"finger_{k}_tip", "x", 12, 1, 0.08 * k + 0.3)]
ANIM["idle"] = {"length": L, "loop": True, "tracks": tr}

# ---- slam: it winds back, then topples forward and claps flat on the floor (0.8 s), palm down; ends lying flat
FLAT_ARM = arm(rx=90, y=6.5)
ANIM["slam"] = timeline(1.2, [
    (0.0, {}, None),
    (0.35, add(arm(rx=-20, y=2), wrist(-12), digits(-16, -10, spread=12, thumb=-12, thumb_in=-14)), "out"),
    (0.55, add(arm(rx=10, y=3), wrist(-18), digits(-20, -12, spread=14, thumb=-14, thumb_in=-16)), "in"),
    (0.8, add(FLAT_ARM, wrist(-2), digits(-4, -2, spread=12, thumb=-6, thumb_in=-10)), "in"),
    (0.9, add(arm(rx=84, y=8.5), wrist(-8), digits(-10, -6, spread=12, thumb=-8, thumb_in=-12)), "out"),
    (1.0, add(FLAT_ARM, wrist(-1), digits(4, 6, spread=12, thumb=-4, thumb_in=-10)), "in"),
    (1.2, add(FLAT_ARM, wrist(0), digits(10, 14, spread=12, thumb=0, thumb_in=-10)), "ease"),
], lock=False, extra=[jitter("arm", 0.36, 0.5, 1.5, step=0.035, axis=2, seed=3)])

# ---- sweep (over slam's last frame): lying flat, sunk a little into the floor, rolling side to side, raking
L = 1.0
tr = [{"part": "arm", "channel": "position", "ease": "linear", "keys": [[0, [0, -4, 0]], [L, [0, -4, 0]]]},
      osc("arm", "z", 5, 2, 0.0), osc("arm", None, [0, 0.8, 0], 2, 0.25, ch="position")]
for k in range(4):
    tr.append(osc(f"finger_{k}", "x", 12, 2, 0.1 * k))
    tr.append(osc(f"finger_{k}_tip", "x", 14, 2, 0.1 * k + 0.1))
ANIM["sweep"] = {"length": L, "loop": True, "tracks": tr}

# ---- grab: the fingers splay, then snap shut into a fist (0.3 s), and it lifts
ANIM["grab"] = timeline(0.5, [
    (0.0, {}, None),
    (0.14, add(arm(rx=-6, y=-3), wrist(-10), digits(-24, -18, spread=18, thumb=-18, thumb_in=-22)), "out"),
    (0.3, add(arm(rx=6, y=4), wrist(8), fist(4)), "in"),
    (0.5, add(arm(rx=2, y=10), wrist(4), fist()), "ease"),
], lock=False)

# ---- hold: the fist squeezes, trembling
L = 1.0
tr = [{"part": "arm", "channel": "position", "ease": "linear", "keys": [[0, [0, 10, 0]], [L, [0, 10, 0]]]},
      {"part": "arm", "channel": "rotation", "ease": "linear", "keys": [[0, [2, 0, 0]], [L, [2, 0, 0]]]},
      {"part": "wrist", "channel": "rotation", "ease": "linear", "keys": [[0, [4, 0, 0]], [L, [4, 0, 0]]]},
      osc("arm", "z", 3, 1, 0.0), osc("arm", None, [0, 1.5, 0], 2, 0.0, ch="position")]
for name, p in fist().items():
    tr.append({"part": name, "channel": "rotation", "ease": "linear", "keys": [[0, p["r"]], [L, p["r"]]]})
tr += [jitter("wrist", 0.0, L, 2.0, step=0.05, axis=0, seed=8), osc("finger_1", "x", 4, 4)]
ANIM["hold"] = {"length": L, "loop": True, "tracks": tr}

# ---- throw: from the fist, wind back and fling (open at 0.38 s), recover
ANIM["throw"] = timeline(0.6, [
    (0.0, add(arm(rx=2, y=10), wrist(4), fist()), None),
    (0.2, add(arm(rx=-26, y=12), wrist(-14), fist(4)), "out"),
    (0.38, add(arm(rx=34, y=8), wrist(30), digits(-20, -14, spread=16, thumb=-14, thumb_in=-20)), "in"),
    (0.6, add(arm(rx=6, y=2), wrist(6), digits(-6, -4, spread=6)), "ease"),
], lock=False)

# ---- sink: the fingers claw at the floor and it drags down out of sight (over whatever pose it is in)
L = 0.8
ANIM["sink"] = {"length": L, "loop": False, "tracks": [
    {"part": "arm", "channel": "position", "ease": "ease",
     "keys": [[0, [0, 0, 0]], [0.15, [0, 4, 0], "out"], [L, [0, HIDE, 0], "in"]]},
    {"part": "crack", "channel": "scale", "ease": "ease", "keys": [[0, [0, 0, 0]], [L, [-0.3, 0, -0.3]]]},
] + [{"part": f"finger_{k}", "channel": "rotation", "ease": "ease",
      "keys": [[0, [0, 0, 0]], [0.2, [40, 0, 0], "out"], [L, [55, 0, 0]]]} for k in range(4)]
  + [{"part": sid, "channel": "position", "ease": "ease", "keys": [[0, [0, 0, 0]], [0.5, [0, 0, 0]], [L, p["p"], "in"]]}
     for sid, p in slabs_hidden().items()]}

spec = {
    "name": "Monolith Hand",
    "description": "One of the Winterworks Monolith's four giant obsidian hands, bursting up through a crater of "
                   "broken floor slabs and glowing cracks: a thick banded forearm with crying-obsidian veins and "
                   "spikes, a carved cuff, a broad palm with a glowing rune on its back, four two-jointed fingers and "
                   "a thumb with pale glassy claws. Minecraft pixel units, density 1.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 1200, "colors": 40},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.35, "gradient": 0.0, "ao": 0.0},
    "minecraft": {"fps": 20, "glow_ramps": ["crying"]},
    "render": {"background": "#2a2735", "hero": [-30, 14], "shadow": 0.4},
    "palette": {"ramps": {"obsidian": OBSIDIAN, "crying": CRYING, "eyeglow": EYEGLOW}},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "monolith_hand.json")
    dump(spec, out)
