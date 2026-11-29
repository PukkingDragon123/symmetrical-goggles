"""Builds examples/monolith_hand.json: one of the Monolith's four giant hands (mods/winterworks/docs/END_UPDATE.md
section 11).

    python examples/src/monolith_hand.py examples/monolith_hand.json

Exported into the mod with a fixed hash seed (PYTHONHASHSEED=0):

    python -m lowpix mc export examples/monolith_hand.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith_hand

A giant hand of obsidian that bursts up out of the floor: a thick forearm of cracked obsidian skin, banded like
stacked stone and veined with glowing crying obsidian, rising from a crater of upturned floor tiles and glowing
cracks; glassy spikes along the arm, a cuff carved with a row of glowing runes at the wrist, a broad palm with faintly
glowing lines, the back of the hand cracked and veined round a glowing rune, a ridge of knuckles, four long two-jointed
fingers with knuckle plates and glowing joints, and a thumb, all ending in pale glassy claws whose tips burn violet.
Painted at density 2 like the Monolith itself (monolith_kit.py).

Units are Minecraft pixels, density 2. The hand's base (where the arm leaves the floor) is the origin, the floor is
y = 0 and the palm faces +Z (towards its prey). Standing, it is about 8 blocks tall (claws at y = 130).

Contract (END_UPDATE.md section 11). Bones: crater (a separate root: the crack card `crack` flat on the floor, the
upturned floor slabs slab_0..7 and rubble_0..5), arm (the root of the hand: forearm, cuff, spikes), wrist, palm,
hand_back, knuckles (+ knuckle_0..3), finger_0..3 (index to little finger) each with finger_k_plate, finger_k_tip
(+ _plate) and finger_k_claw (+ _tip), thumb, thumb_tip, thumb_claw (+ _tip).
Clips (the server times them, MonolithHand): telegraph (1.0 s: only the cracks, spreading), rise (0.6 s: it bursts
up, the slabs flung up), idle (2.0 s loop), slam (1.2 s: winds back, then topples forward and claps flat on the floor
at 0.8 s, palm down, the palm's middle 4.6 blocks out, the claws 8.2; ends lying flat), sweep (1.0 s loop: lying
flat, back up, no taller than 13 px, the fingers raking; play it over slam's last frame), grab (0.5 s: the fingers
splay and snap shut into a fist at 0.3 s; ends a fist), hold (1.0 s loop: the fist squeezing, raised 10 px), throw
(0.6 s: from the fist, wind back and fling, the fingers open at 0.38 s), sink (0.8 s: the fingers claw and it drags
down into the floor; play it over whatever pose it is in). Glow: the crying-obsidian texels, the claws' tips and the
cracks.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, add, dump, jitter, osc, shake, timeline  # noqa: E402
from hex_kit import keys as _keys  # noqa: E402
from monolith_kit import (CRACK_KEY, FLAT_RIM, GLINT, PALETTE, RUNE_KEY, SHADE_LOW, fissure, groove_row,  # noqa: E402
                          obsidian, rune_row, scale_art, veins)
from obsidian_kit import GLYPHS  # noqa: E402

D = 2
R = Rig(density=D, bone_style="pivot")
part, bone, card = R.part, R.bone, R.card
styles = {"pivot": {"ramp": "obsidian"}}


def keys(part_, axis, ks, ease="ease", ch=None):
    return _keys(part_, axis, ks, ease=ease, ch=ch)


def st(face, at, art, key):
    return {"face": face, "at": list(at) if not isinstance(at, str) else at, "art": art, "key": key}


def dims(size, face):
    w, h, d = (int(round(v * D)) for v in size)
    return {"front": (w, h), "back": (w, h), "left": (d, h), "right": (d, h), "top": (w, d), "bottom": (w, d)}[face]


# ======================================================================= paint
# cracked obsidian skin: plates split by dark cracks with lit lips, over the glassy obsidian
SKIN = {"id": "skin", "op": "cracks", "scale": 3.2, "width": 0.035, "shift": -1.7,
        "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.4}}
BANDS = {"id": "bands", "op": "stripes", "axis": "y", "period": 16, "width": 0.07, "shift": -1.6,
         "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.8}}
VEINS = {"id": "veins", "op": "cracks", "scale": 6.0, "width": 0.022, "threshold": 0.5, "ramp": "crying", "tone": 3.4,
         "seed": 21, "bevel": {"shadow": 1, "highlight": 0, "shadow_shift": -1.5}}
SIDES = ("front", "left", "back", "right")


def forearm_stamps(size):
    out = []
    for k, f in enumerate(SIDES):
        W, H = dims(size, f)
        out.append(st(f, (W // 2 - 14 + 4 * k, 6), fissure(26, H - 6, seed=620 + k, x0=13, branches=3, width=2, hot=5,
                                                          rise=True), CRACK_KEY))
    return out


def cuff_stamps(size):
    out = []
    for f in SIDES:
        W, H = dims(size, f)
        band = rune_row(5 if W > 40 else 4, seed=W + H, scale=1, gap=2)
        out.append(st(f, (0, 2), groove_row(W, 2), {"k": "obsidian:0", "L": "obsidian:6"}))
        out.append(st(f, ((W - len(band[0])) // 2, 4), band, RUNE_KEY))
    return out


def palm_stamps():
    lines = []
    for pts, seed in (([(6, 12), (20, 20), (40, 18), (62, 10)], 3), ([(10, 38), (28, 34), (46, 40), (60, 50)], 4),
                      ([(34, 62), (32, 42), (36, 22)], 5)):
        g = [["."] * 72 for _ in range(68)]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = max(abs(xb - xa), abs(yb - ya), 1)
            for i in range(n + 1):
                x, y = round(xa + (xb - xa) * i / n), round(ya + (yb - ya) * i / n)
                g[y][x] = "3" if 0.2 < i / n < 0.8 else "2"
                for dy in (1, 2):
                    if g[y + dy][x] == ".":
                        g[y + dy][x] = "k"
        lines.append(st("front", (0, 0), ["".join(r) for r in g], CRACK_KEY))
    return lines


def back_stamps(size):
    W, H = dims(size, "back")
    g = GLYPHS[1]
    art = scale_art(["".join("R" if ch == "#" else "." for ch in row) for row in g], 3)
    out = [st("back", (W // 2 - 8, H // 2 - 11), art, {"R": "crying:5"}),
           st("back", (2, 4), veins(W - 4, H - 8, seed=655, n=3, hot=4), CRACK_KEY)]
    return out


def finger_stamps(size):
    W, H = dims(size, "front")
    out = []
    for f in SIDES:
        w, _ = dims(size, f)
        out.append(st(f, (0, H - 3), ["k" * w, "3" * w, "5" * w if f == "front" else "4" * w], CRACK_KEY))  # the joint
    out.append(st("back", (2, 3), veins(W - 4, H - 8, seed=W * 7 + H, n=1, hot=3), CRACK_KEY))
    return out


STONE = obsidian(3.2, extra=[SKIN, SHADE_LOW])
styles["forearm"] = obsidian(3.0, extra=[SKIN, BANDS, VEINS, SHADE_LOW], stamps=forearm_stamps([22, 64, 20]))
styles["cuff"] = obsidian(3.4, extra=[SHADE_LOW], stamps=cuff_stamps([28, 9, 26]))
styles["palm"] = obsidian(3.2, extra=[SKIN], stamps=palm_stamps())
styles["hand_back"] = obsidian(3.4, extra=[SKIN], stamps=back_stamps([28, 26, 3]))
styles["knuckles"] = obsidian(3.6, extra=[SKIN])
styles["knob"] = obsidian(4.4, seams=False, brush={"off": True},
                          extra=[{"id": "dome", "op": "gradient", "axis": "y", "amount": 1.2}])
styles["plate"] = obsidian(4.0, seams=False, extra=[{"id": "ridge", "op": "gradient", "axis": "z", "amount": -1.0}])
styles["spike"] = obsidian(4.2, seams=False, brush={"off": True},
                           extra=[{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.4}])
styles["claw"] = {"ramp": "obsidian", "tone": 6.0, "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.4,
                                                          "outline": "dark"}, "brush": {"off": True},
                  "layers": [{"id": "edge", "op": "gradient", "axis": "y", "amount": 1.4}, GLINT]}
styles["claw_tip"] = {"ramp": "crying", "tone": 4.0, "light": 0.3, "rim": {"light": 1, "dark": 0, "light_shift": 1.5},
                      "brush": {"off": True},
                      "layers": [{"id": "hot", "op": "gradient", "axis": "y", "amount": 2.2},
                                 {"id": "root", "op": "band", "axis": "y", "from": -1.01, "to": -0.5, "ramp": "obsidian",
                                  "tone": 7.0}]}
FINGER_SIZES = {"finger": [8, 18, 10], "finger_l": [8, 20, 10], "finger_s": [8, 16, 10], "tip": [7, 15, 9],
                "tip_l": [7, 16, 9], "tip_s": [7, 13, 9], "thumb": [9, 15, 10], "thumb_tip": [8, 12, 9]}
for nm, size in FINGER_SIZES.items():
    styles[nm] = obsidian(3.4, extra=[SKIN], stamps=finger_stamps(size))
styles["slab"] = obsidian(3.0, seams=False, extra=[{"id": "grid", "op": "stripes", "axis": "x", "period": 8,
                                                    "width": 0.1, "shift": -1.4, "faces": ["top"]}])
styles["rubble"] = obsidian(3.2, extra=[{"id": "vein", "op": "cracks", "scale": 2.0, "width": 0.06, "threshold": 0.3,
                                          "ramp": "crying", "tone": 4.2, "seed": 2}])

# ======================================================================= the crater
bone("crater", None, at=(0, 0, 0))


def crack_art(n=128, seed=7):
    """Radial cracks splitting the floor from the middle: black lips, glowing crying-obsidian cores (hot near the
    middle), side branches, a torn ring where the arm comes up and glowing chips round it."""
    rng = random.Random(seed)
    g = [["."] * n for _ in range(n)]
    c = n / 2

    def plot(x, y, ch):
        if 0 <= x < n and 0 <= y < n:
            if ch in "kK" and g[y][x] not in ".K":
                return
            g[y][x] = ch

    def branch(x, y, a, length, depth, wd):
        for i in range(length):
            x += math.cos(a)
            y += math.sin(a)
            a += rng.uniform(-0.3, 0.3)
            xi, yi = int(round(x)), int(round(y))
            d = math.hypot(x - c, y - c) / c
            core = "6" if d < 0.3 else "5" if d < 0.5 else "4" if d < 0.72 else "2"
            for w in range(wd):
                plot(xi + (w if abs(math.sin(a)) > 0.7 else 0), yi + (w if abs(math.sin(a)) <= 0.7 else 0), core)
            for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1), (2, 0), (0, 2)):
                plot(xi + dx, yi + dy, "k" if abs(dx) + abs(dy) == 1 else "K")
            if depth < 2 and rng.random() < 0.07:
                branch(x, y, a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.1), int(length * 0.45), depth + 1, 1)
            if d > 0.97:
                break

    for k in range(11):
        a = 2 * math.pi * k / 11 + rng.uniform(-0.2, 0.2)
        branch(c + math.cos(a) * 18, c + math.sin(a) * 18, a, rng.randint(28, 48), 0, 2)
    for y in range(n):
        for x in range(n):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c)
            if 18.0 <= d < 21.5:
                g[y][x] = "k" if rng.random() < 0.75 else "3"
            elif 21.5 <= d < 24.5 and rng.random() < 0.3 and g[y][x] == ".":
                g[y][x] = "K"
    return ["".join(r) for r in g]


styles["crack"] = {"ramp": "obsidian", "tone": 0, "light": 0, "rim": FLAT_RIM, "brush": {"off": True},
                   "art_key": dict(CRACK_KEY)}
card("crack", "crater", crack_art(), "crack", plane="xz", rel=(0, 0.3, 0))
SLABS = []
rng = random.Random(21)
for k in range(8):
    a = 360.0 * k / 8 + rng.uniform(-14, 14)
    rad = rng.uniform(17, 21)
    big = k % 3 == 0
    size = [14, 5, 12] if big else [12, 4, 10]
    tilt = rng.uniform(28, 52)
    sid = f"slab_{k}"
    # the slab's inner edge is pushed up: tilt it about the tangent, its outer edge resting on the floor
    part(sid, "crater", size, "slab", at=(rad * math.sin(math.radians(a)), 1.0, rad * math.cos(math.radians(a))),
         rot=(tilt, a, rng.uniform(-8, 8)))
    SLABS.append((sid, a, rad, tilt))
RUBBLE = []
for k in range(6):
    a = 360.0 * (k + 0.5) / 6 + rng.uniform(-20, 20)
    rad = rng.uniform(23, 29)
    small = k % 2 == 1
    sid = f"rubble_{k}"
    part(sid, "crater", [3, 3, 3] if small else [4, 4, 4], "rubble",
         centre=(rad * math.sin(math.radians(a)), 1.5 if small else 2.0, rad * math.cos(math.radians(a))),
         rot=(rng.uniform(-30, 30), rng.uniform(0, 90), rng.uniform(-30, 30)))
    RUBBLE.append((sid, a, rad))

# ======================================================================= the hand
bone("arm", None, at=(0, 0, 0))
part("forearm", "arm", [22, 64, 20], "forearm", centre=(0, 24, 0))
for k, (y, z, rx, x) in enumerate(((14, -10, -40, 2), (30, -10, -35, -3), (44, -10, -30, 1), (24, 10, 40, -2),
                                   (40, 10, 36, 3))):
    sp = part(f"spike_{k}", "arm", [6, 10, 6], "spike", at=(x, y, z), offset=(0, 4.5, 0), rot=(rx, 45, 0))
    part(f"spike_{k}_tip", sp["id"], [3, 6, 3], "claw", rel=(0, 9, 0), offset=(0, 2.5, 0), rot=(rx * 0.2, 0, 0))
part("cuff", "arm", [28, 9, 26], "cuff", centre=(0, 54.5, 0))
bone("wrist", "arm", at=(0, 58, 0))
part("palm", "wrist", [36, 34, 14], "palm", centre=(0, 75, 0))
part("hand_back", "wrist", [28, 26, 3], "hand_back", centre=(0, 75, -8.5))
part("knuckles", "wrist", [38, 6, 16], "knuckles", centre=(0, 92, 0))
FINGERS = [(-13.5, 18, 15), (-4.5, 20, 16), (4.5, 19, 15), (13.5, 16, 13)]   # x, proximal, distal lengths
for k, (x, l1, l2) in enumerate(FINGERS):
    part(f"knuckle_{k}", "knuckles", [7, 5, 5], "knob", centre=(x, 93, -8.5))
    sz = {18: "finger", 20: "finger_l", 19: "finger", 16: "finger_s"}[l1]
    l1 = {"finger": 18, "finger_l": 20, "finger_s": 16}[sz]
    tz = {15: "tip", 16: "tip_l", 13: "tip_s"}[l2]
    f = part(f"finger_{k}", "wrist", [8, l1, 10], sz, at=(x, 94, 1), offset=(0, l1 / 2, 0),
             rot=(6, 0, (k - 1.5) * -3.0))
    part(f"finger_{k}_plate", f["id"], [7, l1 - 6, 2], "plate", rel=(0, l1 / 2 + 1, -5.5))
    t = part(f"finger_{k}_tip", f["id"], [7, l2, 9], tz, rel=(0, l1 - 1, 0), offset=(0, l2 / 2, 0), rot=(10, 0, 0))
    part(f"finger_{k}_tip_plate", t["id"], [6, l2 - 5, 2], "plate", rel=(0, l2 / 2, -5))
    c = part(f"finger_{k}_claw", t["id"], [5, 8, 6], "claw", rel=(0, l2 - 1, 0.5), offset=(0, 3.5, 0.5), rot=(22, 0, 0))
    part(f"finger_{k}_claw_tip", c["id"], [3, 6, 4], "claw_tip", rel=(0, 7, 0.5), offset=(0, 2.5, 0), rot=(24, 0, 0))
th = part("thumb", "wrist", [9, 15, 10], "thumb", at=(17, 66, 2), offset=(0, 7.5, 0), rot=(10, -10, -42))
part("thumb_plate", "thumb", [8, 9, 2], "plate", rel=(0, 8.5, -5.5))
tt = part("thumb_tip", "thumb", [8, 12, 9], "thumb_tip", rel=(0, 14, 0), offset=(0, 6, 0), rot=(14, 0, 8))
c = part("thumb_claw", "thumb_tip", [5, 8, 6], "claw", rel=(0, 11, 0.5), offset=(0, 3.5, 0.5), rot=(22, 0, 0))
part("thumb_claw_tip", c["id"], [3, 6, 4], "claw_tip", rel=(0, 7, 0.5), offset=(0, 2.5, 0), rot=(24, 0, 0))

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
                   "upturned floor slabs and glowing cracks: a thick banded forearm of cracked obsidian skin veined "
                   "with glowing crying obsidian, glassy spikes, a cuff carved with glowing runes, a broad palm with "
                   "glowing lines, a veined back round a glowing rune, a ridge of knuckles, four two-jointed fingers "
                   "with knuckle plates and glowing joints and a thumb, all ending in pale glassy claws with burning "
                   "violet tips. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 1400, "colors": 56},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.7, "gradient": 0.2, "ao": 0.0},
    "brush": {"flow": "y", "length": 2.0, "width": 0.5, "rough": 0.45, "overshoot": 0.3,
              "textures": {"obsidian": "crystal"}},
    "minecraft": {"fps": 20, "glow_ramps": ["crying"]},
    "render": {"background": "#2a2735", "hero": [-30, 14], "shadow": 0.4},
    "palette": {"ramps": PALETTE},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "monolith_hand.json")
    dump(spec, out)
