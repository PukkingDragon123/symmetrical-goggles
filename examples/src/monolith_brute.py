"""Builds examples/monolith_brute.json: the Monolith Brute, the giant golem mini-boss of the Winterworks "Living End"
(mods/winterworks/docs/END_UPDATE.md section 17).

    python examples/src/monolith_brute.py examples/monolith_brute.json

Exported into the mod with:

    python -m lowpix mc export examples/monolith_brute.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith_brute

A humanoid golem about 2.5 blocks wide and 5 tall, built from the first Monolith (git 7593339): its slab becomes a
broad chest of glassy obsidian with a fused lump of meteorite at its heart, rune channels and glowing seams; on its
shoulders sits a slab-like head with the three gem eyes (faceted violet gems with a clean glowing iris, in carved
sockets) under heavy gold-edged lids, and a crown band with a few crystal-hearted spires. Massive sloping pauldrons
trimmed in gold, a cluster of crystal spikes on each. Two giant arms (upper arm, banded forearm) end in the really
cool gauntlets: meteorite-stone palms armoured in obsidian, a glowing violet seam round each hand, a back plate carved
with a glowing rune ring, a knuckle bar with four knuckle plates each set with a meteorite stud, armoured fingers with
crystal claws, a thumb, a gold-banded bracer. Thick, stubby, powerful legs with knee plates, gold-banded shins and
broad feet. On its left arm it carries a huge tower shield in the Monolith Bulwark's look (a banded meteorite rim, gold
corner caps, a field of glassy obsidian with two gauntlets in relief, little fingers meeting over a glowing seam, a gem
eye on the crest). No fleshy eyes, no sawtooth trims.

Units are Minecraft pixels (16 per block), density 2, every box size a multiple of 0.5. Faces +Z, "left" is +X; its
feet on y = 0.

Contract (END_UPDATE.md section 17). Bones: body (root, the hips), leg_l/r > shin_l/r > foot_l/r, waist > chest (the
torso) > head (eye_0 top, eye_1 lower left, eye_2 lower right, each with eye_k_gem, _gem2, _gem3 and the iris card
iris_k; brow_0..2; crown with spire_*), shoulder_l/r (pauldrons, crystal_<n>_0..2) > arm_l/r > forearm_l/r > hand_l/r
(palm_<n>, back_<n>, seam_<n>, knuckles_<n>, knuckle_<n>_0..3 with stud_<n>_0..3, finger_<n>_0..3 with _plate, _tip,
_claw, _claw_tip; thumb_<n> with _plate, _tip, _claw; cuff_<n>, band_<n>); shield (on forearm_l: shield_plate, the rim,
the relief gauntlets, shield_gem). Clips: idle (4 s loop), walk (1.6 s loop, a lumbering stride), guard (2 s loop: the
shield raised before it), block (0.4 s, over guard), stagger (1.4 s), punch (1.0 s, the right fist lands at 0.55 s),
bash (1.0 s, the shield smashes forward at 0.55 s), slam (1.4 s, the right fist hits the floor at 0.9 s), grab (0.7 s,
the right hand; ends holding), hold (1 s loop), throw (0.9 s, lets go at 0.5 s), death (3.0 s, alone: it collapses).
Every clip but death plays over idle (walk instead of idle while it moves). Glow: the irises, gems, seams, runes, claw
tips, crystals and magma.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, add, dump, euler, jitter, osc, rot_matrix, shake, timeline  # noqa: E402
from monolith_kit import (CRACK_KEY, FLAT_RIM, GEM_IRIS_KEY, GLOW_RAMPS, PALETTE, RUNE_KEY, SHADE_LOW,  # noqa: E402
                          SOCKET_KEY, fissure, gem_iris, meteorite, obsidian, rune_column, rune_row, socket_art)

D = 2
R = Rig(density=D, bone_style="pivot")
part, bone, card = R.part, R.bone, R.card


def half(v, lo=1.0):
    """Round to the 0.5 px grid (whole texels at density 2)."""
    return max(lo, round(v * 2) / 2)


def st(face, at, art, key):
    return {"face": face, "at": list(at) if not isinstance(at, str) else at, "art": art, "key": key}


def hn(s):
    return "l" if s > 0 else "r"


# ======================================================================= hips and legs
bone("body", None, at=(0, 29, 0))
part("hips", "body", [18, 8, 11], "hips", centre=(0, 29, 0))                                  # y 25..33
for s in (1, -1):
    n = hn(s)
    part(f"leg_{n}", "body", [9, 12, 10], "thigh", at=(s * 6.0, 28, 0), centre=(s * 6.5, 21, 0))       # y 15..27
    part(f"shin_{n}", f"leg_{n}", [10, 11, 11], "shin", at=(s * 6.5, 15.5, 0.5), centre=(s * 6.5, 10, 0.5))
    part(f"knee_{n}", f"shin_{n}", [8, 5.5, 2], "plate", centre=(s * 6.5, 15, 6.0), rot=(-8, 0, 0))
    part(f"foot_{n}", f"shin_{n}", [11, 4.5, 14], "foot", at=(s * 6.5, 4.5, 0.5), centre=(s * 6.75, 2.25, 2.0))
    part(f"toe_{n}", f"foot_{n}", [9, 3, 3], "plate", centre=(s * 6.75, 1.5, 10.0))

# ======================================================================= the torso: the first Monolith's slab
part("waist", "body", [17, 6, 10], "waist", at=(0, 32, 0), centre=(0, 35, 0))                  # y 32..38
part("chest", "waist", [26, 18, 13], "chest", at=(0, 38, 0), centre=(0, 47, 0))                # y 38..56, front 6.5
part("back_plate", "chest", [20, 14, 2], "back", centre=(0, 47, -7.25))
part("belt", "waist", [18, 2, 11], "gold", centre=(0, 33, 0))
part("core", "chest", [6, 6, 1.5], "core", centre=(0, 45, 7.0), rot=(0, 0, 45))
part("core_rim", "core", [7.5, 7.5, 1], "gold", centre=(0, 45, 6.5), rot=(0, 0, 45))
for s in (1, -1):   # the chest's bevelled flanks
    part(f"flank_{hn(s)}", "chest", [2, 15, 11], "flank", centre=(s * 13.5, 46.5, 0))

# ======================================================================= the head: a slab with three gem eyes
part("head", "chest", [15, 13, 12], "face", at=(0, 55, 1), centre=(0, 61, 1.5))               # y 54.5..67.5, front 7.5
part("crown", "head", [16, 3, 13], "crown_band", centre=(0, 68.5, 1.5))
part("crown_trim", "crown", [17, 1, 14], "gold", centre=(0, 67.5, 1.5))
SPIRES = [(0, 3.0, 7, 3.5, 0, 6, True), (-4, 3.0, 5, 3, 16, 8, False), (4.5, 2.5, 5.5, 3, 14, 7, True),
          (-2.5, -1.5, 4.5, 3, 8, -10, True), (3, -2, 4, 2.5, 12, -10, False)]
for k, (x, z, h, w, lz, lx, heart) in enumerate(SPIRES):
    lz = -abs(lz) if x > 0 else abs(lz) if x < 0 else 0
    h0, h1, h2 = half(h * 0.45), half(h * 0.35), half(h * 0.32)
    b = part(f"spire_{k}", "crown", [w, h0, w], "spire", at=(x, 69.5, z + 1.5), offset=(0, h0 / 2, 0),
             rot=(lx, 45 + 11 * k, lz))
    m = part(f"spire_{k}_mid", b["id"], [half(w * 0.66), h1, half(w * 0.66)], "spire_heart" if heart else "spire",
             rel=(0, h0 - 0.5, 0), offset=(0, h1 / 2, 0), rot=(lx * 0.25, 14, lz * 0.35))
    part(f"spire_{k}_tip", m["id"], [half(w * 0.36), h2, half(w * 0.36)], "spire_tip", rel=(0, h1 - 0.5, 0),
         offset=(0, h2 / 2, 0), rot=(lx * 0.2, -12, lz * 0.45))
FACE_Z = 7.5
EYES = [(0, 63.0, 4.5, 3.5, 8), (3.75, 59.0, 3.5, 3, 6), (-3.75, 59.0, 3.5, 3, 6)]   # x, y, gem w, h, iris texels
for k, (x, y, w, h, iris) in enumerate(EYES):
    bone(f"eye_{k}", "head", at=(x, y, FACE_Z))
    part(f"eye_{k}_gem", f"eye_{k}", [w, h - 1, 1.5], "gem", rel=(0, 0, 0))
    part(f"eye_{k}_gem2", f"eye_{k}", [w - 1.5, h, 1.5], "gem", rel=(0, 0, -0.05))
    part(f"eye_{k}_gem3", f"eye_{k}", [half(h * 0.7), half(h * 0.7), 1], "gem", rel=(0, 0, 0.3), rot=(0, 0, 45))
    card(f"iris_{k}", f"eye_{k}", gem_iris(iris), "iris", rel=(0, 0, 0.85))
for k, s in ((1, 1), (2, -1)):     # heavy gold-edged lids slanting down to the middle over the lower pair
    part(f"brow_{k}", "head", [5.5, 1.5, 2], "brow", centre=(s * 4.0, 61.0, 8.0), rot=(0, 0, s * 14))
part("brow_0", "head", [6.5, 1.5, 1.5], "brow", centre=(0, 65.5, 7.75))

# ======================================================================= shoulders, crystal spikes, arms
for s in (1, -1):
    n = hn(s)
    sh = part(f"shoulder_{n}", "chest", [13, 10, 14], "pauldron", at=(s * 15, 52, 0), centre=(s * 18.5, 56, 0),
              rot=(0, 0, s * -14))
    part(f"pauldron_band_{n}", sh["id"], [13.5, 2, 14.5], "gold", rel=(s * 3.5, -4.0, 0))
    for j, (rel, size, rot) in enumerate([((s * 2.0, 5.0, -1.0), [3, 8, 3], (-12, 20, s * -24)),
                                          ((s * 5.5, 4.5, 2.5), [2.5, 6, 2.5], (18, 40, s * -40)),
                                          ((s * -1.0, 4.5, 3.5), [2, 4.5, 2], (24, 10, s * -8))]):
        c = part(f"crystal_{n}_{j}", sh["id"], size, "crystal", rel=rel, offset=(0, size[1] / 2, 0), rot=rot)
        part(f"crystal_{n}_{j}_tip", c["id"], [half(size[0] * 0.5), half(size[1] * 0.4), half(size[2] * 0.5)],
             "crystal_tip", rel=(0, size[1] - 0.25, 0), offset=(0, half(size[1] * 0.4) / 2, 0), rot=(0, 45, 0))
    part(f"arm_{n}", f"shoulder_{n}", [9, 13, 9], "upper_arm", at=(s * 20, 51, 0), offset=(0, -5.5, 0),
         rot=(0, 0, s * 6))
    part(f"arm_band_{n}", f"arm_{n}", [9.5, 2.5, 9.5], "band_meteor", rel=(0, -9, 0))
    part(f"elbow_{n}", f"arm_{n}", [8, 5, 3], "plate", rel=(0, -12.5, -4.5))
    fa = part(f"forearm_{n}", f"arm_{n}", [10.5, 13, 10.5], "forearm", rel=(0, -13, 0), offset=(0, -6, 0),
              rot=(0, 0, s * -4))
    part(f"bracer_{n}", fa["id"], [11, 2, 11], "gold", rel=(0, -3, 0))
    part(f"bracer2_{n}", fa["id"], [11, 3, 11], "band_meteor", rel=(0, -10, 0))

# ---- the gauntlets (the first brute's, 1.2 times as big, on the wrists: fingers down, palms in, thumbs forward)
K = 1.4
FINGERS = [(-3.9, 4.5, 3.5, 2.5), (-1.3, 5.0, 4.0, 2.5), (1.3, 4.5, 3.5, 2.5), (3.9, 4.0, 3.0, 2.5)]


def hand(s):
    n = hn(s)
    root = bone(f"hand_{n}", f"forearm_{n}", rel=(0, -13, 0), rot=(90, s * 90, 0))
    hid = root["id"]
    q = lambda v: half(v * K, 0.5)   # noqa: E731
    part(f"palm_{n}", hid, [q(11), q(4.5), q(10)], "palm", rel=(0, -0.5, 1.0))
    part(f"seam_{n}", hid, [q(11.5), 0.5, q(10.5)], "seam", rel=(0, q(2.0), 1.0))
    part(f"back_{n}", hid, [q(10.5), q(1.5), q(9)], "hand_plate", rel=(0, q(3.0), 0.8), rot=(-3, 0, 0))
    part(f"knuckles_{n}", hid, [q(11.5), q(2.5), q(2.5)], "knuckle_bar", rel=(0, q(1.75), 1 + q(4.5)))
    for k, (fx, l1, l2, w) in enumerate(FINGERS):
        kp = part(f"knuckle_{n}_{k}", hid, [q(2.5), 1, q(2.5)], "knuckle_plate", rel=(s * fx * K, q(3.25), 1 + q(4.5)))
        part(f"stud_{n}_{k}", kp["id"], [1, 1, 1], "stud", rel=(0, 0.75, 0), rot=(45, 0, 45))
    part(f"cuff_{n}", hid, [q(9), q(6), q(4.5)], "cuff", rel=(0, 0.25, -5.5))
    part(f"band_{n}", hid, [q(9.5), q(6.5), 1.5], "band", rel=(0, 0.25, -4.0))
    for k, (fx, l1, l2, w) in enumerate(FINGERS):
        f = part(f"finger_{n}_{k}", hid, [q(w), q(3), q(l1)], "finger", rel=(s * fx * K, 0.0, 1 + q(5.0)),
                 offset=(0, 0, q(l1) / 2), rot=(18 + 2 * k, s * (-3 + 2.5 * k), 0))
        part(f"finger_{n}_{k}_plate", f["id"], [q(w) + 0.5, 1, q(l1) - 1], "finger_plate", rel=(0, q(1.75), q(l1) / 2 - 0.25))
        t = part(f"finger_{n}_{k}_tip", f["id"], [q(w) - 0.5, q(2.5), q(l2)], "finger", rel=(0, -0.25, q(l1) - 0.25),
                 offset=(0, 0, q(l2) / 2), rot=(22, 0, 0))
        c = part(f"finger_{n}_{k}_claw", t["id"], [q(w) - 1, 1.5, q(2)], "claw", rel=(0, 0.25, q(l2) - 0.25),
                 offset=(0, 0, q(2) / 2), rot=(26, 0, 0))
        part(f"finger_{n}_{k}_claw_tip", c["id"], [1, 1, 1.5], "claw_tip", rel=(0, -0.1, q(2)), offset=(0, 0, 0.6),
             rot=(18, 0, 0))
    th = part(f"thumb_{n}", hid, [q(3), q(3), q(4.5)], "finger", rel=(s * -6.0 * K, -0.75, 0.0), offset=(0, 0, q(4.5) / 2),
              rot=(22, s * -38, s * 10))
    part(f"thumb_{n}_plate", th["id"], [q(3.5), 1, q(3)], "finger_plate", rel=(0, q(1.75), q(4.5) / 2))
    tt = part(f"thumb_{n}_tip", th["id"], [q(2.5), q(2.5), q(3.5)], "finger", rel=(0, -0.25, q(4.5) - 0.25),
              offset=(0, 0, q(3.5) / 2), rot=(18, 0, 0))
    part(f"thumb_{n}_claw", tt["id"], [q(1.5), 1.5, q(2)], "claw", rel=(0, 0.25, q(3.5) - 0.25), offset=(0, 0, q(2) / 2),
         rot=(26, 0, 0))


hand(1)
hand(-1)

# ======================================================================= the tower shield on its left arm
# Built facing its own +z (its face), 26 wide and 42 tall, then turned to face out from the forearm's outer side.
SH = bone("shield", "forearm_l", rel=(6.5, -4, 0), rot=(0, 90, 0))
part("shield_plate", "shield", [24, 40, 1.5], "shield_plate", rel=(0, 0, 0.75))
for s, n in ((1, "l"), (-1, "r")):
    part(f"shield_rim_{n}", "shield", [2, 42, 2.5], "rim", rel=(s * 12, 0, 1.25))
for n, y in (("top", 20.0), ("bot", -20.0)):
    part(f"shield_rim_{n}", "shield", [22, 2, 2.5], "rim", rel=(0, y, 1.25))
for k, (x, y) in enumerate([(12, 20.5), (-12, 20.5), (-12, -20.5), (12, -20.5)]):
    part(f"shield_cap_{k}", "shield", [3.5, 3.5, 3], "gold", rel=(x, y, 1.5))
part("shield_foot", "shield", [12, 3, 2], "rim", rel=(0, -22.5, 1.0))
part("shield_crest", "shield", [10, 3, 2], "rim", rel=(0, 22.5, 1.0))
part("shield_ring", "shield_crest", [6, 6, 1.5], "gold", rel=(0, 1.0, 1.25), rot=(0, 0, 45))
part("shield_gem", "shield_crest", [3.5, 3.5, 1], "gem", rel=(0, 1.0, 2.0), rot=(0, 0, 45))
card("shield_gem_iris", "shield_crest", gem_iris(6), "iris", rel=(0, 1.0, 2.55))
part("shield_seam", "shield", [1.5, 28, 0.5], "seam", rel=(0, 0, 1.75))
for s, n in ((1, "l"), (-1, "r")):   # the two gauntlets in relief, backs out, little fingers meeting in the middle
    gx = s * 5.5
    part(f"shield_glow_{n}", "shield", [10, 18, 0.5], "seam", rel=(gx, 0, 1.75))
    part(f"shield_back_{n}", "shield", [9, 17, 1.5], "relief_back", rel=(gx, 0.5, 2.5))
    part(f"shield_cuff_{n}", "shield", [9.5, 4, 1.5], "gold", rel=(gx, -10, 2.25))
    part(f"shield_knuckles_{n}", "shield", [10, 3, 2], "knuckle_bar", rel=(gx, 10.5, 2.75))
    for j, x in enumerate((-2.5, 2.5)):
        part(f"shield_stud_{n}_{j}", f"shield_knuckles_{n}", [1.5, 1.5, 1], "stud", rel=(gx + x, 10.5, 4.0), rot=(0, 0, 45))
    for k in range(4):
        x = gx + s * (-3.6 + 2.4 * k)
        f = part(f"shield_finger_{n}_{k}", "shield", [2, 3.5, 2], "finger", rel=(x, 12.0, 2.75), offset=(0, 1.75, 0),
                 rot=(-14 - 4 * (k % 2), 0, 0))
        part(f"shield_claw_{n}_{k}", f["id"], [1.5, 1.5, 1.5], "claw", rel=(0, 3.5, 0), offset=(0, 0.6, 0.3), rot=(-25, 0, 0))

# ======================================================================= paint
GLINT = {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0, "density": 0.5,
         "shift": 2.6, "ramps": ["obsidian"]}
RIM = {"light": 1, "dark": 1, "light_shift": 1.8, "dark_shift": -1.0, "outline": "dark"}
GOLD_RIM = {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.6, "outline": "dark"}
HAND_RUNE = ["...rrr...", "..r...r..", ".r..R..r.", "r..RRR..r", ".r..R..r.", "..r...r..", "...rrr..."]
SMALL_RUNE = [".rr.", "rRRr", "rRRr", ".rr."]
GOLD_ROWS = {"G": "gold:5", "Y": "gold:3"}
FW = 30   # the head's front in texels (15 px); row 0 is y = 67.5


def face_xy(x, y):
    return int(round((x + 7.5) * D)), int(round((67.5 - y) * D))


FACE_STAMPS = []
for k, (x, y, w, h, iris) in enumerate(EYES):     # the carved sockets the gems sit in
    sw, sh = int(w * D) + 6, int(h * D) + 6
    cx, cy = face_xy(x, y)
    FACE_STAMPS.append(st("front", (cx - sw // 2, cy - sh // 2), socket_art(sw, sh), SOCKET_KEY))
FACE_STAMPS.append(st("front", (FW // 2 - 5, 18), fissure(10, 8, seed=5, x0=5, branches=1, width=1, hot=4, cool=2),
                      CRACK_KEY))
CHEST_STAMPS = [st("front", (4, 6), rune_column(3, seed=7, scale=1), RUNE_KEY),
                st("front", (52 - 4 - 9, 6), rune_column(3, seed=8, scale=1), RUNE_KEY),
                st("front", (20, 0), fissure(12, 12, seed=11, x0=6, branches=1, width=1, hot=5), CRACK_KEY)]
styles = {
    "pivot": {"ramp": "obsidian"},
    "face": obsidian(3.4, stamps=FACE_STAMPS),
    "chest": obsidian(3.2, extra=[SHADE_LOW], stamps=CHEST_STAMPS),
    "flank": obsidian(3.6, seams=False, brush={"flow": "y"},
                      stamps=[{"faces": ["left", "right"], "at": [3, 3], "art": rune_column(2, seed=21, scale=1),
                               "key": RUNE_KEY}]),
    "back": obsidian(3.0, stamps=[st("back", (6, 2), fissure(28, 24, seed=3, x0=14, branches=3, width=2, hot=6),
                                     CRACK_KEY)]),
    "waist": obsidian(2.8, extra=[SHADE_LOW]),
    "hips": obsidian(3.0, extra=[SHADE_LOW], stamps=[st(f, (0, 10), ["G" * 36, "Y" * 36], GOLD_ROWS)
                                                     for f in ("front", "back")]),
    "thigh": obsidian(3.2, extra=[SHADE_LOW]),
    "shin": obsidian(3.2, extra=[SHADE_LOW], stamps=[st(f, (0, 4), ["G" * 22, "Y" * 22], GOLD_ROWS)
                                                      for f in ("front", "back", "left", "right")]),
    "foot": meteorite(3.0, small=True, extra=[{"id": "shade_low", "op": "gradient", "axis": "y", "amount": 1.0}]),
    "plate": obsidian(4.0, seams=False, brush={"off": True}),
    "core": meteorite(4.0, small=True, extra=[{"id": "heart", "op": "spots", "count": 2, "radius": [0.15, 0.25],
                                               "ramp": "molten", "tone": 5.0, "faces": ["front"]}]),
    "gold": {"ramp": "gold", "tone": 4.2, "rim": GOLD_RIM, "brush": {"off": True},
             "layers": [{"id": "lit", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.8},
                        {"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0,
                         "density": 0.5, "shift": 2.0}]},
    "crown_band": obsidian(3.0, stamps=[st("front", (3, 1), rune_row(3, seed=4, scale=1, gap=2), RUNE_KEY)]),
    "spire": obsidian(3.6, seams=False, brush={"flow": "y"},
                      extra=[{"id": "rise", "op": "gradient", "axis": "y", "amount": 0.8}]),
    "spire_heart": obsidian(3.4, seams=False, brush={"flow": "y"},
                            extra=[{"id": "heart", "op": "band", "axis": "y", "from": -0.3, "to": 0.5, "ramp": "crystal",
                                    "tone": 3.6}]),
    "spire_tip": {"ramp": "obsidian", "tone": 5.4, "rim": RIM, "brush": {"off": True},
                  "layers": [{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.4},
                             {"id": "core", "op": "band", "axis": "y", "from": 0.55, "to": 1.01, "ramp": "crying",
                              "tone": 4.0}]},
    "gem": {"ramp": "eye", "tone": 1.6, "light": 0.9, "rim": {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -0.8},
            "brush": {"off": True},
            "layers": [{"id": "round", "op": "gradient", "axis": "z", "amount": 1.4},
                       {"id": "facet", "op": "patches", "scale": 1.5, "threshold": 0.55, "shift": 0.6,
                        "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.2}}]},
    "iris": {"ramp": "eye", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True}, "art_key": GEM_IRIS_KEY},
    "brow": obsidian(4.0, seams=False, brush={"off": True},
                     stamps=[st("front", "bottom-left", ["G" * 13, "Y" * 13], GOLD_ROWS),
                             st("bottom", "top-left", ["6" * 13] + ["k" * 13] * 3, {"6": "crying:5", "k": "obsidian:0"})]),
    "pauldron": obsidian(3.6, extra=[{"id": "sheen", "op": "gradient", "axis": [0, 1, 0], "amount": 0.9}],
                         stamps=[st("top", "center", SMALL_RUNE, RUNE_KEY)]),
    "crystal": {"ramp": "crystal", "tone": 3.4, "light": 0.8, "rim": {"light": 1, "dark": 1, "light_shift": 1.4,
                                                                   "dark_shift": -1.2},
                "brush": {"off": True}, "layers": [{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.4}]},
    "crystal_tip": {"ramp": "crystal", "tone": 5.4, "light": 0.3, "rim": FLAT_RIM, "brush": {"off": True}},
    "upper_arm": obsidian(3.4, extra=[SHADE_LOW]),
    "forearm": obsidian(3.4, extra=[{"id": "veins", "op": "cracks", "scale": 3.0, "width": 0.04, "threshold": 0.5,
                                     "ramp": "crying", "tone": 3.6, "seed": 17}]),
    "band_meteor": meteorite(3.8, small=True, brush={"off": True}),
    # the gauntlets: meteorite-stone palms and fingers armoured in glassy obsidian
    "palm": meteorite(3.2, small=True, extra=[{"id": "lines", "op": "cracks", "scale": 2.5, "width": 0.05,
                                               "threshold": 0.5, "ramp": "crying", "tone": 3.0, "seed": 6,
                                               "faces": ["bottom"]},
                                              {"id": "under", "op": "gradient", "axis": "y", "amount": 0.7}]),
    "seam": {"ramp": "crying", "tone": 4.6, "light": 0.2, "rim": FLAT_RIM, "brush": {"off": True},
             "layers": [{"id": "hot", "op": "stripes", "axis": "x", "period": 3.0, "width": 0.3, "ramp": "crying",
                         "tone": 6.0}]},
    "hand_plate": obsidian(3.6, seams=False, stamps=[st("top", "center", HAND_RUNE, RUNE_KEY)],
                           extra=[{"id": "sheen", "op": "gradient", "axis": [1, 0, 1], "amount": -0.6}]),
    "knuckle_bar": obsidian(3.4, seams=False, stamps=[st("front", (0, 1), ["6" * 40, "k" * 40],
                                                         {"6": "crying:5", "k": "obsidian:0"})]),
    "knuckle_plate": obsidian(4.0, seams=False, brush={"off": True}),
    "stud": {"ramp": "meteor", "tone": 5.0, "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.6},
             "brush": {"off": True},
             "layers": [{"id": "hot", "op": "rect", "rect": [0.3, 0.3, 0.7, 0.7], "ramp": "molten", "tone": 5.0,
                         "faces": ["top", "front"]}]},
    "finger": meteorite(3.4, small=True, brush={"flow": "z"},
                        extra=[{"id": "creases", "op": "stripes", "axis": "z", "period": 2.5, "width": 0.14,
                                "ramp": "crying", "tone": 2.4, "faces": ["bottom", "left", "right"]}]),
    "finger_plate": obsidian(4.0, seams=False, brush={"off": True}),
    "claw": {"ramp": "crystal", "tone": 3.0, "light": 0.7, "rim": {"light": 1, "dark": 1, "light_shift": 1.4,
                                                                   "dark_shift": -1.2},
             "brush": {"off": True}, "layers": [{"id": "edge", "op": "gradient", "axis": "z", "amount": 1.4}]},
    "claw_tip": {"ramp": "crystal", "tone": 5.4, "light": 0.3, "rim": FLAT_RIM, "brush": {"off": True}},
    "cuff": obsidian(3.0, stamps=[st(f, (0, 4), rune_row(2, seed=12 + i, scale=1, gap=2), RUNE_KEY)
                                  for i, f in enumerate(("left", "right"))]),
    "band": meteorite(3.6, small=True, stamps=[st(f, (0, 0), ["G" * 24, "Y" * 24], GOLD_ROWS)
                                               for f in ("front", "back", "left", "right")]),
    # the shield
    "shield_plate": obsidian(3.2, extra=[{"id": "sheen", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.6},
                                         {"id": "straps", "op": "stripes", "axis": "y", "period": 10.0, "width": 0.2,
                                          "phase": 2.0, "ramp": "meteor", "tone": 4.0, "faces": ["back"],
                                          "bevel": {"shadow": 1, "highlight": 1}}]),
    "rim": meteorite(3.8, small=True, brush={"off": True}),
    "relief_back": obsidian(3.8, seams=False, brush={"off": True}, stamps=[st("front", "center", HAND_RUNE, RUNE_KEY)],
                            extra=[{"id": "sheen", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.8}]),
}

# ======================================================================= clips
# Poses are dicts of offsets from the rest pose ({part: {"r"|"p"|"s": [x, y, z]}}) keyed on timelines (hex_kit).


def p_(part_, r=None, p=None, s=None):
    d = {}
    if r is not None:
        d["r"] = list(r)
    if p is not None:
        d["p"] = list(p)
    if s is not None:
        d["s"] = list(s)
    return {part_: d}


def digits(s, curl=0.0, tip=None, spread=0.0, thumb=0.0, thumb_in=0.0):
    """One hand's fingers: `curl` degrees at the knuckles (+ toward the palm), `tip` at the middle joints, `spread`
    fans them apart, `thumb` curls the thumb, `thumb_in` swings it across the palm."""
    n = hn(s)
    tip = curl if tip is None else tip
    p = {}
    for k in range(4):
        fan = spread * (-1.0, -0.35, 0.35, 1.0)[k]
        p[f"finger_{n}_{k}"] = {"r": [curl + (k - 1.5) * 0.04 * abs(curl), s * fan, 0]}
        p[f"finger_{n}_{k}_tip"] = {"r": [tip, 0, 0]}
    p[f"thumb_{n}"] = {"r": [thumb, s * -thumb_in, 0]}
    p[f"thumb_{n}_tip"] = {"r": [thumb * 0.8, 0, 0]}
    return p


def fist(s, tight=0.0):
    return digits(s, 70 + tight, 82 + tight, thumb=26 + tight * 0.5, thumb_in=34)


def open_hand(s, amt=1.0):
    return digits(s, -24 * amt, -14 * amt, spread=16 * amt, thumb=-12 * amt, thumb_in=-22 * amt)


def arm(s, sh=(0, 0, 0), fa=(0, 0, 0), hd=(0, 0, 0)):
    """The arm on side s: shoulder (arm_<n>), elbow (forearm_<n>) and wrist (hand_<n>) rotation offsets; y and z are
    written for the left arm and mirrored for the right."""
    n = hn(s)
    return add(p_(f"arm_{n}", r=(sh[0], s * sh[1], s * sh[2])), p_(f"forearm_{n}", r=(fa[0], s * fa[1], s * fa[2])),
               p_(f"hand_{n}", r=(hd[0], s * hd[1], s * hd[2])))


def torso(x=0, y=0, z=0, head=(0, 0, 0)):
    return add(p_("chest", r=(x, y, z)), p_("head", r=head))


def hips(dy=0, dz=0, x=0, y=0, z=0):
    return p_("body", r=(x, y, z), p=(0, dy, dz))


def legs(l=0, r=0, kl=0, kr=0, fl=0, fr=0):
    """Hip swing (x, + forward), knee bend (+ back), foot pitch, per leg."""
    return add(p_("leg_l", r=(-l, 0, 0)), p_("leg_r", r=(-r, 0, 0)), p_("shin_l", r=(kl, 0, 0)), p_("shin_r", r=(kr, 0, 0)),
               p_("foot_l", r=(fl, 0, 0)), p_("foot_r", r=(fr, 0, 0)))


def hold_track(nm, ch, v, L):
    return {"part": nm, "channel": ch, "keys": [[0, list(v)], [L, list(v)]], "ease": "linear"}


def pose_tracks(pose, L):
    out = []
    for nm, d in pose.items():
        for key, ch in (("r", "rotation"), ("p", "position"), ("s", "scale")):
            if key in d:
                out.append(hold_track(nm, ch, d[key], L))
    return out


ANIM = {}
# ---- idle (4 s loop): it breathes (the chest heaves, the pauldrons rise), sways its weight, the head turns a
# little, the fingers flex in a slow wave, the shield arm stays steady
L = 4.0
tr = [osc("chest", "x", 1.6, 1, 0.0), osc("chest", "z", 1.2, 1, 0.3), osc("body", None, [0, 0.4, 0], 1, 0.1, ch="position"),
      osc("head", "y", 5, 1, 0.6), osc("arm_r", "x", 3, 1, 0.15), osc("arm_r", "z", 2, 1, 0.4), osc("arm_l", "x", 1.5, 1, 0.2),
      osc("chest", None, [0.015, 0.02, 0.015], 1, 0.0, ch="scale")]
for s, ph in ((1, 0.0), (-1, 0.42)):
    n = hn(s)
    tr.append(osc(f"thumb_{n}", "x", 6, 1, ph + 0.3))
    for k in range(4):
        tr += [osc(f"finger_{n}_{k}", "x", 7, 1, ph + 0.07 * k), osc(f"finger_{n}_{k}_tip", "x", 9, 1, ph + 0.07 * k + 0.06)]
ANIM["idle"] = {"length": L, "loop": True, "tracks": tr}

# ---- walk (1.6 s loop): a lumbering stride: the whole body drops onto each heavy footfall and rolls over the
# planted leg, the free arm swings against the stride, the shield arm sways, the head steadies
L = 1.6
STEP_L = add(legs(l=22, r=-16, kl=4, kr=28, fl=-10, fr=6), hips(dy=-1.2, z=-3), torso(z=4, y=-6, head=(0, 5, -3)),
             arm(-1, sh=(-24, 0, 0), fa=(-10, 0, 0)), arm(1, sh=(8, 0, 0)))
PASS_L = add(legs(l=0, r=0, kl=10, kr=34, fl=0, fr=-6), hips(dy=0.6, z=-1), torso(z=1, y=-2), arm(-1, sh=(-4, 0, 0)))
STEP_R = add(legs(l=-16, r=22, kl=28, kr=4, fl=6, fr=-10), hips(dy=-1.2, z=3), torso(z=-4, y=6, head=(0, -5, 3)),
             arm(-1, sh=(24, 0, 0), fa=(-24, 0, 0)), arm(1, sh=(-8, 0, 0)))
PASS_R = add(legs(l=0, r=0, kl=34, kr=10, fl=-6, fr=0), hips(dy=0.6, z=1), torso(z=-1, y=2), arm(-1, sh=(4, 0, 0)))
ANIM["walk"] = timeline(L, [(0.0, STEP_L, None), (0.4, PASS_L, "ease"), (0.8, STEP_R, "ease"), (1.2, PASS_R, "ease"),
                            (L, STEP_L, "ease")], loop=True, lock=False,
                        extra=[osc("chest", "x", 3, 2, 0.15)])


# ---- the shield pose: forward kinematics on the rig's rest frames, to put the shield where we want it in the world
def rest_local(pid):
    Rw, at = R.F[pid]
    par = next(p_["parent"] for p_ in R.P if p_["id"] == pid) if any(p_["id"] == pid and "parent" in p_ for p_ in R.P) else None
    Rp, tp = R.F[par] if par else (np.eye(3), np.zeros(3))
    return par, Rp.T @ Rw, Rp.T @ (at - tp)


def fk(pid, pose):
    """World (rotation, pivot) of `pid` with the rotation offsets of `pose` (degrees) on it and its ancestors."""
    par, Rl, tl = rest_local(pid)
    Rp, tp = fk(par, pose) if par else (np.eye(3), np.zeros(3))
    e = pose.get(pid, {}).get("r", (0, 0, 0))
    return Rp @ Rl @ rot_matrix(e), tp + Rp @ tl


def shield_to(pose, at, wrot):
    """The shield's rotation and position offsets that put it at world `at`, turned to `wrot`, given the arm's pose."""
    par, Rl, tl = rest_local("shield")
    Rp, tp = fk(par, pose)
    e = euler(Rl.T @ Rp.T @ rot_matrix(wrot))
    pos = Rp.T @ (np.array(at, float) - tp) - tl
    return {"shield": {"r": e, "p": [round(float(v), 3) for v in pos]}}


# the guard: the shield arm swung across in front, the shield raised square before it (its rim under the eyes), the
# golem crouched behind it, the right fist drawn back by its side ready to punish
GUARD_ARM = add(arm(1, sh=(-62, -20, -18), fa=(-70, 0, 20)), fist(1))
GUARD = add(GUARD_ARM, shield_to(GUARD_ARM, (1.5, 36, 17.5), (0, 0, 0)), hips(dy=-2.5, x=6), legs(l=10, r=-6, kl=24, kr=16),
            torso(x=10, head=(-10, 0, 0)), arm(-1, sh=(16, 0, 12), fa=(-40, 0, 0)), fist(-1))
L = 2.0
ANIM["guard"] = {"length": L, "loop": True, "tracks": pose_tracks(GUARD, L) + [
    osc("shield", None, [0.15, 0.3, 0.1], 2, 0.25, ch="position"), osc("chest", "x", 1.2, 1, 0.0)]}
# (the clips below that start from the guard add their offsets on top of it)
ANIM["block"] = timeline(0.4, [
    (0.0, {}, None),
    (0.06, add(p_("shield", r=(-6, 0, 0), p=(0, 0.4, -2.0)), torso(x=-5), hips(dz=-1.0)), "out"),
    (0.4, {}, "ease"),
], lock=False, extra=[shake("shield", 0.06, 0.32, [0, 0, 3], freq=16)])

# ---- stagger (1.4 s): the guard is broken: the shield arm is flung wide, the golem reels back on one leg, sways,
# catches itself with a heavy step and gathers itself
ANIM["stagger"] = timeline(1.4, [
    (0.0, {}, None),
    (0.12, add(arm(1, sh=(-30, 0, 60), fa=(-30, 0, 10)), open_hand(1, 1.2), arm(-1, sh=(-40, 0, -30)), open_hand(-1, 1.3),
               torso(x=-18, z=8, head=(-14, 10, 0)), hips(dy=1.0, x=-8, dz=-2.0), legs(l=-10, r=24, kr=30)), "out"),
    (0.5, add(arm(1, sh=(-20, 0, 50), fa=(-25, 0, 10)), arm(-1, sh=(-30, 0, -24)), torso(x=-14, z=-7, head=(-8, -8, 0)),
              hips(dy=0.5, x=-6, dz=-3.0), legs(l=-6, r=20, kr=24)), "ease"),
    (0.8, add(arm(1, sh=(-10, 0, 20)), digits(1, 10, 12), torso(x=-4, z=3), hips(dy=-2.0, dz=-3.0), legs(l=14, r=-8, kl=30, kr=10)),
     "in"),
    (1.4, {}, "ease"),
], lock=False, extra=[shake("chest", 0.1, 0.9, [1.5, 0, 2.5], freq=10)])

# ---- punch (1.0 s): a heavy wind-up (it twists away, the right fist cocked back by its ear), then it unwinds and
# drives the fist straight out at chest height, the blow lands at 0.55 s, and recoils
COCK = add(arm(-1, sh=(30, -30, -40), fa=(-95, 0, 0)), fist(-1), torso(y=-34, x=-6, head=(0, 22, 0)), hips(y=-12, dy=-1.0),
           legs(l=8, r=-12, kl=14, kr=10))
HIT = add(arm(-1, sh=(-88, 12, -6), fa=(-6, 0, 0)), fist(-1, 8), torso(y=30, x=12, head=(-6, -20, 0)), hips(y=14, dy=-2.0, dz=2.5),
          legs(l=-10, r=20, kl=22, kr=6))
ANIM["punch"] = timeline(1.0, [
    (0.0, {}, None),
    (0.38, COCK, "out"),
    (0.46, add(COCK, torso(y=-4)), "ease"),
    (0.55, HIT, "in"),
    (0.64, add(HIT, p_("hand_r", s=(0.06, -0.06, 0.06))), "out"),
    (1.0, {}, "ease"),
], lock=False, extra=[jitter("forearm_r", 0.3, 0.46, 2.0, step=0.04, axis=0, seed=3), shake("chest", 0.55, 0.75, [0.8, 0, 1.2], freq=14)])

# ---- bash (1.0 s): from the guard it draws the shield back, leans in and smashes it forward (0.55 s)
ANIM["bash"] = timeline(1.0, [
    (0.0, {}, None),
    (0.4, add(p_("shield", p=(0, 0.5, -4.0), r=(-8, 0, 0)), torso(x=-10, y=8), hips(dy=-1.0, dz=-2.0), legs(l=-8, r=12, kr=20)), "out"),
    (0.55, add(p_("shield", p=(0, -0.5, 9.0), r=(10, 0, 0)), torso(x=18, y=-6), hips(dy=-2.5, dz=4.0, x=8), legs(l=24, r=-14, kl=20, kr=8)),
     "in"),
    (0.66, add(p_("shield", p=(0, -0.5, 8.0), r=(8, 0, 0)), torso(x=16, y=-6), hips(dy=-2.5, dz=4.0, x=8), legs(l=22, r=-12, kl=20, kr=8)),
     "out"),
    (1.0, {}, "ease"),
], lock=False, extra=[shake("shield", 0.55, 0.75, [0, 0, 3.0], freq=14)])

# ---- slam (1.4 s): it rears up, the right fist raised high over its head, holds, then brings it down with its whole
# weight onto the floor in front of it (0.9 s; the shockwave) and heaves itself back up
RAISE = add(arm(-1, sh=(-170, 10, -10), fa=(-30, 0, 0)), fist(-1), torso(x=-16, y=10, head=(-12, 0, 0)), hips(dy=1.5, x=-8),
            legs(l=-6, r=6, kl=4, kr=4))
SMASH = add(arm(-1, sh=(-60, 10, 0), fa=(0, 0, 0)), fist(-1, 6), torso(x=34, y=-8, head=(-20, 0, 0)), hips(dy=-6.0, x=14, dz=2.0),
            legs(l=38, r=-10, kl=60, kr=36, fl=-22, fr=-10))
ANIM["slam"] = timeline(1.4, [
    (0.0, {}, None),
    (0.18, add(torso(x=8), hips(dy=-2.0), legs(kl=16, kr=16), arm(-1, sh=(10, 0, 0))), "ease"),
    (0.6, RAISE, "out"),
    (0.75, add(RAISE, arm(-1, sh=(-6, 0, 0))), "ease"),
    (0.9, SMASH, "in"),
    (1.0, add(SMASH, p_("hand_r", s=(0.08, -0.1, 0.08))), "out"),
    (1.4, {}, "ease"),
], lock=False, extra=[jitter("arm_r", 0.6, 0.75, 2.5, step=0.04, axis=2, seed=4), shake("chest", 0.9, 1.15, [1.4, 0, 1.8], freq=12)])

# ---- grab (0.7 s, the right hand; ends holding), hold (1 s loop), throw (0.9 s, lets go at 0.5 s)
REACH = add(arm(-1, sh=(-80, 0, 10), fa=(-10, 0, 0)), torso(x=18, y=14), hips(dy=-2.0, dz=2.0, x=6), legs(l=16, r=-8, kl=24))
HELD = add(arm(-1, sh=(-70, 16, -30), fa=(-80, 0, 0)), fist(-1, 6), torso(x=-4, y=10, head=(-8, 10, 0)))
ANIM["grab"] = timeline(0.7, [
    (0.0, {}, None),
    (0.18, add(arm(-1, sh=(20, 0, -20), fa=(-40, 0, 0)), open_hand(-1, 1.3), torso(x=-6, y=-14)), "ease"),
    (0.36, add(REACH, open_hand(-1, 1.0)), "out"),
    (0.44, add(REACH, fist(-1)), "in"),
    (0.7, HELD, "ease"),
], lock=False)
ANIM["hold"] = timeline(1.0, [(0.0, HELD, None), (0.5, add(HELD, fist(-1, 6), p_("hand_r", s=(0.05, -0.05, 0.05))), "ease"),
                              (1.0, HELD, "ease")], loop=True, lock=False, extra=[shake("hand_r", 0.0, 1.0, [0, 0, 2.5], freq=10)])
BACK = add(arm(-1, sh=(-150, -20, -30), fa=(-60, 0, 0)), fist(-1, 10), torso(x=-14, y=-24, head=(-10, 14, 0)), hips(y=-10, dy=0.5))
FLING = add(arm(-1, sh=(-100, 0, 0), fa=(-10, 0, 0)), open_hand(-1, 1.2), torso(x=16, y=22), hips(y=10, dy=-2.0, dz=2.0),
            legs(l=18, r=-10, kl=20))
ANIM["throw"] = timeline(0.9, [
    (0.0, HELD, None),
    (0.32, BACK, "out"),
    (0.5, FLING, "in"),
    (0.62, add(FLING, arm(-1, sh=(-8, 0, 0))), "out"),
    (0.9, {}, "ease"),
], lock=False)

# ---- death (3.0 s, alone): it shudders, the shield slips from its arm and topples, its knees buckle and it sinks onto
# them, sways, then crashes forward onto its face and lies still
KNEEL = add(legs(l=-4, r=0, kl=90, kr=92, fl=10, fr=10), hips(dy=-10.5, dz=-1.0, x=4), torso(x=18, head=(20, 0, 0)),
            arm(1, sh=(10, 0, 20)), arm(-1, sh=(-10, 0, 10)), open_hand(1, 0.6), open_hand(-1, 0.6))
DOWN = add(legs(l=-70, r=-66, kl=80, kr=84, fl=10, fr=10), hips(dy=-21.0, dz=12.0, x=80), torso(x=6, head=(-20, 0, 0)),
           arm(1, sh=(-150, 0, 30), fa=(0, 0, 0)), arm(-1, sh=(-160, 0, 20)), open_hand(1, 1.0), open_hand(-1, 1.0))
DROP = p_("shield", r=(70, 0, 20), p=(-2.0, -14.0, 6.0))
ANIM["death"] = timeline(3.0, [
    (0.0, {}, None),
    (0.3, add(torso(x=-10, z=6, head=(-16, 0, 0)), arm(1, sh=(-20, 0, 30)), arm(-1, sh=(-30, 0, -20)), open_hand(1, 1.3),
              open_hand(-1, 1.3)), "out"),
    (0.8, add(KNEEL, DROP), "in"),
    (0.92, add(KNEEL, DROP, hips(dy=1.0)), "out"),
    (1.05, add(KNEEL, DROP), "in"),
    (1.7, add(KNEEL, DROP, torso(x=-6, z=-5)), "ease"),
    (2.3, add(DOWN, DROP), "in"),
    (2.42, add(DOWN, DROP, hips(dy=1.2, x=-4)), "out"),
    (2.55, add(DOWN, DROP), "in"),
    (3.0, add(DOWN, DROP), "ease"),
], lock=False, extra=[shake("chest", 0.0, 0.6, [1.5, 0, 2.5], freq=11), shake("chest", 1.1, 1.6, [0.6, 0, 1.2], freq=6)])

GLOW = [f"iris_{k}" for k in range(3)] + ["shield_gem_iris"]
spec = {
    "name": "Monolith Brute",
    "description": "The Winterworks Monolith Brute: a giant golem built from the first Monolith, 2.5 x 5 blocks: a slab "
                   "chest with a meteorite heart, a slab head with three glowing gem eyes under heavy lids, gold-trimmed "
                   "pauldrons bristling with crystals, giant arms ending in stone gauntlets (knuckle plates, glowing "
                   "violet seams, meteorite studs, crystal claws), stubby powerful legs, and a huge obsidian tower "
                   "shield on its left arm in the Monolith Bulwark's look. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 2800, "colors": 96},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.8, "gradient": 0.25, "ao": 0.0},
    "brush": {"flow": "horizontal", "length": 1.6, "width": 0.5, "rough": 0.45, "overshoot": 0.3,
              "textures": {"obsidian": "crystal", "meteor": "stone", "gold": "metal"}},
    "minecraft": {"fps": 20, "glow_parts": GLOW, "glow_ramps": GLOW_RAMPS},
    "render": {"background": "#2a2735", "hero": [-32, 12], "shadow": 0.4},
    "palette": {"ramps": PALETTE},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "monolith_brute.json")
    dump(spec, out)
