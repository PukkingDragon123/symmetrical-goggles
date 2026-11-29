"""Builds examples/monolith_brute.json: the Monolith Brute, the mini-boss of the Winterworks "Living End"
(mods/winterworks/docs/END_UPDATE.md section 18).

    python examples/src/monolith_brute.py examples/monolith_brute.json

Exported into the mod with:

    python -m lowpix mc export examples/monolith_brute.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith_brute

The first Monolith (git 7593339), restored and upgraded (the user: "the old one is better"): a hovering slab of glassy
obsidian on a jagged point, about 2 x 4 blocks; stepped bevelled flanks, a gold-trimmed brow band under a crown of
obsidian spires with crystal hearts, a fused lump of meteorite in its chest with magma seams, rune columns, a great
glowing crack, and three glowing gem eyes (faceted violet gems with a clean glowing iris, in carved sockets) under heavy
gold-edged lids; a ring of floating shards of obsidian, meteorite and crystal. No fleshy eyes, no sawtooth trims.

It runs on violet energy: a pulsing energy core in its chest shows through a cracked meteorite shell in a gold
setting, and bright veins run from it across the face and down the flanks toward the hands (the game draws arcs of
energy from the flanks to the gauntlets, an energy barrier between them in the guard, and pulses the core, veins, eyes
and crown crystals).

Beside it float its two great stone gauntlets (1.2 times the first brute's), its fists and its shield: meteorite-stone palms and fingers armoured in
obsidian plates, a glowing violet seam round each hand between the palm and the back plate, a back plate carved with a
glowing rune ring, a knuckle bar with four knuckle plates each set with a meteorite stud, armoured fingers ending in
crystal claws with burning tips, a thumb, and a banded bracer with a glowing torn stump where the arm should be;
round each wrist a little ring of debris (obsidian, meteorite and crystal) orbits. They
punch, slam, grab and throw, and lock together in front of it as a shield wall (the guard: the armoured backs out, the
little fingers meeting in the middle, the top eye peering over the knuckles); from the guard the wall rams forward.

Built in the first brute's pixel units and scaled by S (1.15) as the parts are placed, so it stands about 2 x 4 blocks;
density 2, every box size a multiple of 0.5. Faces +Z, "left" is +X; the slab is centred on x = z = 0, its point
hovering over y = 0 (the entity's feet).

Contract (END_UPDATE.md section 18). Bones: body (root: the slab, crown, chest core, eyes), eye_0 (top), eye_1 (lower
left), eye_2 (lower right; each with eye_k_gem, _gem2, _gem3 and the iris card iris_k), crown, hand_l, hand_r (separate
roots; palm_<n>, back_<n>, seam_<n>, knuckles_<n>, knuckle_<n>_0..3 with stud_<n>_0..3, finger_<n>_0..3 with _plate,
_tip, _claw, _claw_tip; thumb_<n> with _plate, _tip, _claw; cuff_<n>, band_<n>, stump_<n>; orbit_<n>, the wrist's
debris ring, orbit_<n>_0..3), shards (a separate root,
shard_0..10; the game spins it faster when it is angry). Clips: idle (4 s loop), walk (1.6 s loop, a heavy hovering
glide), guard (2 s loop: the shield wall), block (0.4 s: a blow rings off the guard), stagger (1.2 s: the guard is
broken), punch (0.8 s, the right fist lands at 0.42 s), bash (0.9 s: the wall rams forward at 0.45 s), slam (1.2 s,
both fists hit the floor at 0.75 s), grab (0.6 s, the right hand; ends holding), hold (1 s loop), throw (0.8 s, lets
go at 0.42 s), death (2.5 s, alone). Every clip but death plays over idle (walk instead of idle while it moves).
Glow: the irises, gems, core, veins, seams, runes, stumps, claw tips, crystal hearts and magma.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, add, dump, euler, jitter, keys, osc, rot_matrix, shake, spin, timeline  # noqa: E402
from monolith_kit import (CRACK_KEY, FLAT_RIM, GEM_IRIS_KEY, GLOW_RAMPS, PALETTE, RUNE_KEY, SHADE_LOW,  # noqa: E402
                          SOCKET_KEY, fissure, gem_iris, meteorite, obsidian, rune_column, rune_row, socket_art)

D = 2
S = 1.15             # the first brute (1.5 x 3.5 blocks) grown to about 2 x 4
R = Rig(density=D, bone_style="pivot")


def half(v, lo=1.0):
    """Round to the 0.5 px grid (whole texels at density 2)."""
    return max(lo, round(v * 2) / 2)


def _s(v):
    return None if v is None else tuple(float(x) * S for x in v)


def part(id, parent, size, style=None, at=None, rel=None, centre=None, offset=None, **kw):
    return R.part(id, parent, [half(x * S, 0.5) for x in size], style, at=_s(at), rel=_s(rel), centre=_s(centre),
                  offset=_s(offset), **kw)


def bone(id, parent, at=None, rel=None, **kw):
    return R.bone(id, parent, at=_s(at), rel=_s(rel), **kw)


def card(id, parent, art, style, rel=None, **kw):
    return R.card(id, parent, art, style, rel=_s(rel), **kw)


def st(face, at, art, key):
    return {"face": face, "at": list(at) if not isinstance(at, str) else at, "art": art, "key": key}


# ======================================================================= the slab
part("body", None, [18, 29, 9], "slab_face", at=(0, 32, 0), centre=(0, 35.5, 0))           # y 21..50, front z 4.5
for s, n in ((1, "l"), (-1, "r")):
    part(f"flank_{n}", "body", [2.5, 27, 7], "slab_flank", centre=(s * 10.25, 35.5, 0))      # the stepped bevel
    part(f"flank_cap_{n}", f"flank_{n}", [3, 2, 7.5], "slab_dark", centre=(s * 10.25, 22.5, 0))
part("back_plate", "body", [14, 24, 1.5], "slab_back", centre=(0, 35, -5.25))
# the lower body tapers to the jagged point it hovers on
part("hip", "body", [15, 6, 8], "hip", centre=(0, 19, 0))                                    # y 16..22
part("lower", "body", [11, 5, 7], "slab_lower", centre=(0, 14, 0))                            # y 11.5..16.5
part("base", "body", [7, 5, 7], "slab_point", centre=(0, 10, 0), rot=(0, 45, 0))
part("tip", "body", [4, 4, 4], "slab_point", centre=(0, 6.5, 0), rot=(0, 45, 0))
part("point", "body", [2, 3, 2], "slab_point", centre=(0, 4, 0), rot=(0, 45, 0))             # lowest point y 2.5
# broken chunks of meteorite and obsidian jutting from the lower edges
for k, (c, sz, rot, sty) in enumerate([((7.5, 19.5, 3), [3, 3, 2.5], (20, 30, -28), "chunk_meteor"),
                                       ((-7.5, 18.5, -2.5), [3, 2.5, 3], (-15, 10, 32), "slab_chunk"),
                                       ((5, 13, -3), [2, 2.5, 2], (30, 45, -20), "slab_chunk"),
                                       ((-5, 12.5, 3), [2, 2.5, 2], (-25, 20, 24), "chunk_meteor")]):
    part(f"chunk_{k}", "body", sz, sty, centre=c, rot=rot)
# its energy core: a cracked shell of meteorite in a gold setting, violet energy pouring through the cracks
part("core", "body", [5, 5, 1.5], "core", centre=(0, 29.5, 4.75), rot=(0, 0, 45))
part("core_rim", "core", [6, 6, 1], "core_rim", centre=(0, 29.5, 4.25), rot=(0, 0, 45))

# ======================================================================= the brow band and the crown of spires
part("crown", "body", [20, 4, 11], "crown_band", centre=(0, 52, 0))                          # y 50..54
part("crown_trim", "crown", [21, 1, 12], "gold_trim", centre=(0, 50.5, 0))
# (x, z, height, base width, outward lean, forward lean, crystal heart): an irregular cluster, tallest in the middle
SPIRES = [(0, 1.5, 11, 4.5, 0, 5, True), (-4.5, 2.5, 8, 3.5, 14, 9, False), (5, 2, 8.5, 4, 12, 7, True),
          (-8.5, 1.5, 5, 3, 34, 9, True), (8.5, 2.5, 5.5, 3, 30, 10, False), (-2.5, -2.5, 7, 3.5, 8, -12, True),
          (3, -3, 6, 3, 12, -10, False), (-7, -2.5, 4.5, 3, 26, -15, False), (7.5, -2, 4.5, 3, 28, -13, True)]
for k, (x, z, h, w, lz, lx, heart) in enumerate(SPIRES):
    lz = -abs(lz) if x > 0 else abs(lz) if x < 0 else 0     # every spire leans away from the middle
    h0, h1, h2 = half(h * 0.45), half(h * 0.35), half(h * 0.32)
    b = part(f"spire_{k}", "crown", [w, h0, w], "spire", at=(x, 53.5, z), offset=(0, h0 / 2, 0),
             rot=(lx, 45 + 11 * k, lz))
    m = part(f"spire_{k}_mid", b["id"], [half(w * 0.66), h1, half(w * 0.66)], "spire_heart" if heart else "spire",
             rel=(0, h0 - 0.5, 0), offset=(0, h1 / 2, 0), rot=(lx * 0.25, 14, lz * 0.35))
    part(f"spire_{k}_tip", m["id"], [half(w * 0.36), h2, half(w * 0.36)], "spire_tip", rel=(0, h1 - 0.5, 0),
         offset=(0, h2 / 2, 0), rot=(lx * 0.2, -12, lz * 0.45))

# ======================================================================= the three gem eyes (a triangle on the face)
FACE_Z = 4.5
EYES = [(0, 43.5, 5, 4, 10), (4.5, 37.5, 4, 3.5, 8), (-4.5, 37.5, 4, 3.5, 8)]   # x, y, gem w, h, iris texels
for k, (x, y, w, h, iris) in enumerate(EYES):
    bone(f"eye_{k}", "body", at=(x, y, FACE_Z))
    part(f"eye_{k}_gem", f"eye_{k}", [w, h - 1, 1.5], "gem", rel=(0, 0, 0))
    part(f"eye_{k}_gem2", f"eye_{k}", [w - 1.5, h, 1.5], "gem", rel=(0, 0, -0.05))
    part(f"eye_{k}_gem3", f"eye_{k}", [half(h * 0.7), half(h * 0.7), 1], "gem", rel=(0, 0, 0.3), rot=(0, 0, 45))
    card(f"iris_{k}", f"eye_{k}", gem_iris(int(round(iris * S))), "iris", rel=(0, 0, 0.85))
for k, s in ((1, 1), (2, -1)):     # heavy gold-edged lids slanting down to the middle over the lower pair
    part(f"brow_{k}", "body", [6.5, 1.5, 2], "brow", centre=(s * 5.0, 40.25, 5.0), rot=(0, 0, s * 14))
part("brow_0", "body", [7.5, 1.5, 1.5], "brow", centre=(0, 46.75, 4.75))

# ======================================================================= the ring of floating shards
SHARD_Y = 14.0
bone("shards", None, at=(0, SHARD_Y, 0))
rng = random.Random(11)
SHARDS = []
KINDS = ["shard", "shard_meteor", "shard_crystal", "shard_vein", "shard", "shard_meteor", "shard_crystal",
         "shard", "shard_vein", "shard_meteor", "shard"]
for k, kind in enumerate(KINDS):
    a = 360.0 * k / len(KINDS) + rng.uniform(-9, 9)
    rad = rng.uniform(13.0, 16.0)
    y = rng.uniform(-3.0, 3.5)
    size = [rng.choice([2, 2.5, 3]), rng.choice([2.5, 3, 3.5, 4]), rng.choice([2, 2.5])]
    if kind == "shard_crystal":
        size = [1.5, rng.choice([3, 3.5]), 1.5]
    rot = (rng.uniform(-35, 35), rng.uniform(0, 90), rng.uniform(-40, 40))
    sid = f"shard_{k}"
    part(sid, "shards", size, kind, rel=(rad * math.sin(math.radians(a)), y, rad * math.cos(math.radians(a))), rot=rot)
    SHARDS.append((sid, a, rad, y))

# ======================================================================= the gauntlets
HAND_REST = (20.5, 31.0, 4.0)                   # palm centre of hand_l; hand_r mirrors it across x
HS = 1.2                                        # the gauntlets, grown again
HAND_ROT = (12.0, -10.0, -16.0)                 # pitch the fingers down, yaw them in, roll the palm toward the body
# index (0) to little finger (3): x across the palm (inner side first), proximal / distal lengths, width
FINGERS = [(-3.9, 4.5, 3.5, 2.5), (-1.3, 5.0, 4.0, 2.5), (1.3, 4.5, 3.5, 2.5), (3.9, 4.0, 3.0, 2.5)]
PALM = [11, 4.5, 10]


def hn(s):
    return "l" if s > 0 else "r"


def hand(s):
    n = hn(s)
    hx, hy, hz = HAND_REST
    root = bone(f"hand_{n}", None, at=(s * hx, hy, hz), rot=(HAND_ROT[0], s * HAND_ROT[1], s * HAND_ROT[2]))
    hid = root["id"]

    def g(v):
        return None if v is None else tuple(x * HS for x in v)

    def part(id, parent, size, style=None, rel=None, offset=None, **kw):     # noqa: A002  (the gauntlet, HS bigger)
        return globals()["part"](id, parent, [x * HS for x in size], style, rel=g(rel), offset=g(offset), **kw)
    part(f"palm_{n}", hid, PALM, "palm", rel=(0, -0.5, 0))
    # the glowing seam between palm and back plate, standing a hair proud all round
    part(f"seam_{n}", hid, [11.5, 0.5, 10.5], "seam", rel=(0, 2.0, 0))
    part(f"back_{n}", hid, [10.5, 1.5, 9], "hand_plate", rel=(0, 3.0, -0.25), rot=(-3, 0, 0))
    # the knuckle bar, four knuckle plates, a meteorite stud in each
    part(f"knuckles_{n}", hid, [11.5, 2.5, 2.5], "knuckle_bar", rel=(0, 1.75, 4.5))
    for k, (fx, l1, l2, w) in enumerate(FINGERS):
        kp = part(f"knuckle_{n}_{k}", hid, [2.5, 1, 2.5], "knuckle_plate", rel=(s * fx, 3.25, 4.5))
        part(f"stud_{n}_{k}", kp["id"], [1, 1, 1], "stud", rel=(0, 0.75, 0), rot=(45, 0, 45))
    # the bracer: an obsidian cuff, a banded meteorite ring round it, and the torn stump glowing where the arm was
    part(f"cuff_{n}", hid, [9, 6, 4.5], "cuff", rel=(0, 0.25, -7.0))
    part(f"band_{n}", hid, [9.5, 6.5, 1.5], "band", rel=(0, 0.25, -6.0))
    part(f"stump_{n}", hid, [7, 4.5, 1], "stump", rel=(0, 0.25, -9.5))
    for j, (rel, sz, rot) in enumerate([((s * 3.5, 3.5, -7.5), [1.5, 3, 1.5], (-30, 20, s * -25)),
                                        ((s * -3.0, 3.25, -8.0), [1.5, 2.5, 1.5], (-35, 10, s * 20))]):
        part(f"cuff_spur_{n}{j}", hid, sz, "spur", rel=rel, offset=(0, sz[1] / 2, 0), rot=rot)
    # four armoured fingers on the knuckle line, a proximal and a distal joint, a crystal claw at the end
    for k, (fx, l1, l2, w) in enumerate(FINGERS):
        f = part(f"finger_{n}_{k}", hid, [w, 3, l1], "finger", rel=(s * fx, 0.0, 5.0), offset=(0, 0, l1 / 2),
                 rot=(18 + 2 * k, s * (-3 + 2.5 * k), 0))
        part(f"finger_{n}_{k}_plate", f["id"], [w + 0.5, 1, l1 - 1], "finger_plate", rel=(0, 1.75, l1 / 2 - 0.25))
        t = part(f"finger_{n}_{k}_tip", f["id"], [w - 0.5, 2.5, l2], "finger", rel=(0, -0.25, l1 - 0.25),
                 offset=(0, 0, l2 / 2), rot=(22, 0, 0))
        c = part(f"finger_{n}_{k}_claw", t["id"], [w - 1, 1.5, 2], "claw", rel=(0, 0.25, l2 - 0.25), offset=(0, 0, 1),
                 rot=(26, 0, 0))
        part(f"finger_{n}_{k}_claw_tip", c["id"], [1, 1, 1.5], "claw_tip", rel=(0, -0.1, 2.0), offset=(0, 0, 0.6),
             rot=(18, 0, 0))
    # the thumb, on the inner side near the wrist, angled forward and in
    th = part(f"thumb_{n}", hid, [3, 3, 4.5], "finger", rel=(s * -6.0, -0.75, -1.0), offset=(0, 0, 2.25),
              rot=(22, s * -38, s * 10))
    part(f"thumb_{n}_plate", th["id"], [3.5, 1, 3], "finger_plate", rel=(0, 1.75, 2.25))
    tt = part(f"thumb_{n}_tip", th["id"], [2.5, 2.5, 3.5], "finger", rel=(0, -0.25, 4.25), offset=(0, 0, 1.75),
              rot=(18, 0, 0))
    part(f"thumb_{n}_claw", tt["id"], [1.5, 1.5, 2], "claw", rel=(0, 0.25, 3.25), offset=(0, 0, 1), rot=(26, 0, 0))
    # a ring of debris orbiting the wrist (the idle turns it; the game spins it faster in a fight)
    o = bone(f"orbit_{n}", hid, rel=g((0, 0.5, -5.0)))
    for j, (a, rr, sz, sty, rot) in enumerate([(20, 9.0, [2.5, 2, 2], "shard", (20, 30, 10)),
                                                (110, 9.5, [1.5, 3, 1.5], "shard_crystal", (0, 20, 30)),
                                                (200, 9.0, [2, 2, 2.5], "shard_meteor", (35, 10, -20)),
                                                (290, 9.5, [2, 1.5, 2], "shard_vein", (-25, 40, 15))]):
        part(f"orbit_{n}_{j}", o["id"], sz, sty, rel=(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a)), 0),
             rot=rot)


hand(1)
hand(-1)

# ======================================================================= paint
GLINT = {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0, "density": 0.55,
         "shift": 2.8, "ramps": ["obsidian"]}
RIM = {"light": 1, "dark": 1, "light_shift": 1.8, "dark_shift": -1.0, "outline": "dark"}
HAND_RUNE = ["...rrr...", "..r...r..", ".r..R..r.", "r..RRR..r", ".r..R..r.", "..r...r..", "...rrr..."]
GOLD_ROWS = {"G": "gold:5", "Y": "gold:3"}
BW = half(18 * S, 0.5)                     # the slab's front, px; its top edge (px above the feet)
BTOP = 35.5 * S + half(29 * S, 0.5) / 2
FW = int(BW * D)


def face_xy(x, y):
    return int(round((x * S + BW / 2) * D)), int(round((BTOP - y * S) * D))


FACE_STAMPS = []
for k, (x, y, w, h, iris) in enumerate(EYES):     # the carved sockets the gems sit in
    sw, sh = int(half(w * S) * D) + 6, int(half(h * S) * D) + 6
    cx, cy = face_xy(x, y)
    FACE_STAMPS.append(st("front", (cx - sw // 2, cy - sh // 2), socket_art(sw, sh), SOCKET_KEY))
COL = rune_column(3, seed=3, scale=1)
FACE_STAMPS.append(st("front", (FW // 2 - len(COL[0]) // 2, 40), COL, RUNE_KEY))
for sx, seed in ((2, 7), (FW - 2 - 9, 8)):      # a short channel of runes either side, low on the face
    FACE_STAMPS.append(st("front", (sx, 38), rune_column(2, seed=seed, scale=1), RUNE_KEY))
FACE_STAMPS.append(st("front", (5, 0), fissure(10, 24, seed=5, x0=4, branches=2, width=1, hot=5, cool=2), CRACK_KEY))


def across(rows):
    """A stamp turned on its side (a crack that runs across instead of down)."""
    return ["".join(r[i] for r in rows) for i in range(len(rows[0]))]


CX, CY = face_xy(0, 29.5)                       # the core, on the face
VEIN_W = CX - 6
for k, (x0, seed) in enumerate(((1, 31), (CX + 6, 32))):   # the energy veins: core to flank, both sides
    v = across(fissure(8, VEIN_W, seed=seed, x0=4, branches=2, width=2, hot=5, cool=3, rise=k == 0))
    FACE_STAMPS.append(st("front", (x0, CY - 4), v, CRACK_KEY))
FLANK_VEIN = across(fissure(8, 16, seed=33, x0=4, branches=1, width=2, hot=5, cool=3))
RICH = [{"id": "sheen", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.5}]

styles = {
    "pivot": {"ramp": "obsidian"},
    "slab_face": obsidian(3.3, extra=[SHADE_LOW] + RICH, stamps=FACE_STAMPS),
    "slab_flank": obsidian(3.7, extra=[SHADE_LOW], brush={"flow": "y"},
                           stamps=[{"faces": ["left", "right"], "at": [2, 4], "art": rune_column(5, seed=21, scale=1),
                                    "key": RUNE_KEY},
                                   {"faces": ["left", "right", "front"], "at": [0, CY - 4], "art": FLANK_VEIN,
                                    "key": CRACK_KEY}]),
    "slab_back": obsidian(3.0, stamps=[st("back", (6, 4), fissure(18, 44, seed=3, x0=9, branches=3, width=2, hot=6),
                                          CRACK_KEY)]),
    "slab_dark": obsidian(2.2, seams=False),
    "slab_lower": obsidian(2.8, extra=[{"id": "shade_low", "op": "gradient", "axis": "y", "amount": 1.0}]),
    "slab_point": obsidian(2.8, extra=[{"id": "shade_low", "op": "gradient", "axis": "y", "amount": 1.2},
                                       {"id": "core", "op": "cracks", "scale": 3.0, "width": 0.04, "threshold": 0.58,
                                        "ramp": "crying", "tone": 3.6, "seed": 21}]),
    "slab_chunk": obsidian(3.2, seams=False),
    "chunk_meteor": meteorite(3.6, small=True),
    "hip": meteorite(3.4, extra=[SHADE_LOW], stamps=[st(f, (0, 0), ["G" * 40, "Y" * 40], GOLD_ROWS)
                                                     for f in ("front", "back")]),
    "core": obsidian(1.8, seams=False, brush={"off": True},
                     extra=[{"id": "energy", "op": "cracks", "scale": 1.6, "width": 0.07, "threshold": 0.42,
                             "ramp": "crying", "tone": 4.0, "seed": 9},
                            {"id": "heart", "op": "spots", "count": 1, "radius": [0.2, 0.24], "ramp": "eye",
                             "tone": 4.6, "faces": ["front"], "seed": 3}]),
    "core_rim": {"ramp": "gold", "tone": 4.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.6, "dark_shift": -1.4},
                 "brush": {"off": True}, "layers": [dict(GLINT, ramps=["gold"])]},
    "crown_band": obsidian(3.0, stamps=[st("front", (3, 1), rune_row(6, seed=4, scale=1, gap=1), RUNE_KEY)]),
    "gold_trim": {"ramp": "gold", "tone": 4.4, "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.6},
                  "brush": {"off": True},
                  "layers": [{"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0,
                              "density": 0.5, "shift": 2.0}]},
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
                     stamps=[st("front", "bottom-left", ["G" * 18, "Y" * 18], GOLD_ROWS),
                             st("bottom", "top-left", ["6" * 18] + ["k" * 18] * 3,
                                {"6": "crying:5", "k": "obsidian:0"})]),
    # the shards: glassy obsidian, meteorite, a violet crystal, obsidian veined with light
    "shard": obsidian(3.2, seams=False),
    "shard_vein": obsidian(2.8, seams=False, extra=[{"id": "vein", "op": "cracks", "scale": 2.0, "width": 0.06,
                                                    "threshold": 0.35, "ramp": "crying", "tone": 4.2, "seed": 2}]),
    "shard_meteor": meteorite(3.8, small=True),
    "shard_crystal": {"ramp": "crystal", "tone": 3.6, "light": 0.8, "rim": {"light": 1, "dark": 1, "light_shift": 1.4,
                                                                         "dark_shift": -1.2},
                      "brush": {"off": True}, "layers": [{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.2}]},
    # the gauntlets: meteorite-stone palms and fingers armoured in glassy obsidian
    "palm": meteorite(3.2, small=True, extra=[{"id": "lines", "op": "cracks", "scale": 2.5, "width": 0.05,
                                               "threshold": 0.5, "ramp": "crying", "tone": 3.0, "seed": 6,
                                               "faces": ["bottom"]},
                                              {"id": "under", "op": "gradient", "axis": "y", "amount": 0.7}]),
    "seam": {"ramp": "crying", "tone": 4.6, "light": 0.2, "rim": FLAT_RIM, "brush": {"off": True},
             "layers": [{"id": "hot", "op": "stripes", "axis": "x", "period": 3.0, "width": 0.3, "ramp": "crying",
                         "tone": 6.0}]},
    "hand_plate": obsidian(3.7, seams=False, stamps=[st("top", "center", HAND_RUNE, RUNE_KEY)],
                           extra=[{"id": "sheen", "op": "gradient", "axis": [1, 0, 1], "amount": -0.6}]),
    "knuckle_bar": obsidian(3.4, seams=False, stamps=[st("front", (0, 1), ["6" * 40, "k" * 40],
                                                         {"6": "crying:5", "k": "obsidian:0"})]),
    "knuckle_plate": obsidian(4.2, seams=False, brush={"off": True}),
    "stud": {"ramp": "meteor", "tone": 5.0, "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.6},
             "brush": {"off": True},
             "layers": [{"id": "hot", "op": "rect", "rect": [0.3, 0.3, 0.7, 0.7], "ramp": "molten", "tone": 5.0,
                         "faces": ["top", "front"]}]},
    "finger": meteorite(3.4, small=True, brush={"flow": "z"},
                        extra=[{"id": "creases", "op": "stripes", "axis": "z", "period": 2.5, "width": 0.14,
                                "ramp": "crying", "tone": 2.4, "faces": ["bottom", "left", "right"]}]),
    "finger_plate": obsidian(4.2, seams=False, brush={"off": True}),
    "claw": {"ramp": "crystal", "tone": 3.0, "light": 0.7, "rim": {"light": 1, "dark": 1, "light_shift": 1.4,
                                                                   "dark_shift": -1.2},
             "brush": {"off": True}, "layers": [{"id": "edge", "op": "gradient", "axis": "z", "amount": 1.4}]},
    "claw_tip": {"ramp": "crystal", "tone": 5.4, "light": 0.3, "rim": FLAT_RIM, "brush": {"off": True}},
    "cuff": obsidian(3.0, stamps=[st(f, (0, 4), rune_row(2, seed=12 + i, scale=1, gap=2), RUNE_KEY)
                                  for i, f in enumerate(("left", "right"))]),
    "band": meteorite(3.6, small=True, stamps=[st(f, (0, 0), ["G" * 24, "Y" * 24], GOLD_ROWS)
                                               for f in ("front", "back", "left", "right")]),
    "spur": {"ramp": "obsidian", "tone": 4.6, "rim": RIM, "brush": {"off": True},
             "layers": [{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.2}]},
    "stump": {"ramp": "crying", "tone": 4.0, "light": 0.2, "brush": {"off": True}, "rim": FLAT_RIM,
              "layers": [{"id": "core", "op": "spots", "count": 3, "radius": [0.25, 0.4], "ramp": "crying", "tone": 6.4,
                          "faces": ["back"]},
                         {"id": "ring", "op": "band", "axis": "x", "from": 0.7, "to": 1.01, "ramp": "crying",
                          "tone": 2.4}]},
}

# ======================================================================= clips
# Poses are dicts of offsets from the rest pose ({part: {"r"|"p"|"s": [x, y, z]}}) keyed on timelines (hex_kit), written
# in the first brute's units: every position track is scaled by S at the end. Hand positions are model-space offsets
# of the hand roots; x is written "outward", so one pose serves both hands.
HANDS = (1, -1)


def hpos(s, x=0, y=0, z=0):
    return {f"hand_{hn(s)}": {"p": [s * x, y, z]}}


def hrot(s, x=0, y=0, z=0):
    return {f"hand_{hn(s)}": {"r": [x, s * y, s * z]}}


def hscale(s, x=0, y=0, z=0):
    return {f"hand_{hn(s)}": {"s": [x, y, z]}}


def rest_rot(s):
    return rot_matrix((HAND_ROT[0], s * HAND_ROT[1], s * HAND_ROT[2]))


def hand_to(s, at, wrot):
    """hand_<s> moved to `at` (the first brute's units) and turned to the world rotation `wrot`: offsets."""
    rest = np.array(R.F[f"hand_{hn(s)}"][1]) / S
    e = euler(rest_rot(s).T @ rot_matrix(wrot))
    return {f"hand_{hn(s)}": {"p": [round(float(v), 3) for v in np.array(at) - rest], "r": e}}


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


def body(x=0, y=0, z=0, px=0, py=0, pz=0):
    return {"body": {"r": [x, y, z], "p": [px, py, pz]}}


def both(fn, *a, **kw):
    return add(*[fn(s, *a, **kw) for s in HANDS])


ANIM = {}

# ---- idle (4 s loop): the slab hovers up and down and sways; the gauntlets drift on their own beat, fingers flexing
# in a wave; the shard ring turns once and every shard bobs and tumbles.
L = 4.0
tr = [spin("shards", L, 1.0), osc("body", None, [0, 1.0, 0], 1, 0.1, ch="position"), osc("body", "x", 1.2, 1, 0.1),
      osc("body", "z", 1.4, 1, 0.35)]
for s, ph in ((1, 0.0), (-1, 0.42)):
    n = hn(s)
    tr += [osc(f"hand_{n}", None, [0.5 * s, 1.4, 0.6], 1, ph + 0.1, ch="position"),
           osc(f"hand_{n}", "z", 4 * s, 1, ph + 0.2), osc(f"hand_{n}", "x", 3, 1, ph + 0.55),
           osc(f"thumb_{n}", "x", 6, 1, ph + 0.3), spin(f"orbit_{n}", L, s * 2.0, axis="z", phase=ph)]
    for k in range(4):
        tr += [osc(f"finger_{n}_{k}", "x", 7, 1, ph + 0.07 * k), osc(f"finger_{n}_{k}_tip", "x", 9, 1, ph + 0.07 * k + 0.06)]
for sid, a, rad, y in SHARDS:
    h = sum(map(ord, sid))
    tr += [osc(sid, None, [0, 0.9, 0], 1 + h % 2, (h % 10) / 10.0, ch="position"),
           osc(sid, "x", 14, 1, (h % 7) / 7.0), osc(sid, "z", 11, 1, (h % 5) / 5.0)]
ANIM["idle"] = {"length": L, "loop": True, "tracks": tr}

# ---- walk (1.6 s loop): a heavy hovering glide: it leans into its path, dips and rises twice, the fists trail and
# swing, the shards stream back
L = 1.6
tr = [{"part": "body", "channel": "rotation", "keys": [[0, [8, 0, 0]], [L, [8, 0, 0]]], "ease": "linear"},
      osc("body", None, [0, 1.4, 0], 2, 0.0, ch="position"), osc("body", "z", 3, 1, 0.25)]
for s, ph in ((1, 0.0), (-1, 0.5)):
    n = hn(s)
    tr += [{"part": f"hand_{n}", "channel": "position", "keys": [[0, [0, 0, -2.5]], [L, [0, 0, -2.5]]], "ease": "linear"},
           osc(f"hand_{n}", None, [0, 1.0, 3.0], 1, ph, ch="position"), osc(f"hand_{n}", "x", 10, 1, ph + 0.1)]
    for k in range(4):
        tr.append({"part": f"finger_{n}_{k}", "channel": "rotation", "keys": [[0, [30, 0, 0]], [L, [30, 0, 0]]],
                   "ease": "linear"})
tr.append({"part": "shards", "channel": "rotation", "keys": [[0, [-8, 0, 0]], [L, [-8, 0, 0]]], "ease": "linear"})
ANIM["walk"] = {"length": L, "loop": True, "tracks": tr}

# ---- guard (2 s loop): the shield wall. Both gauntlets swing in front of it, fingers up and armoured backs out, the
# little fingers meeting in the middle, the knuckles curled over so its top eye peers across them; the slab hunches
# down behind them and the wall trembles a little under its own weight.
GUARD_ROT = (-90.0, 180.0, 0.0)               # fingers up, the back plate facing forward (+z)
GUARD = {s: add(hand_to(s, (s * 7.0, 26.0, 13.0), GUARD_ROT), digits(s, 28, 36, spread=-6, thumb=20, thumb_in=-10))
         for s in HANDS}
L = 2.0
tr = []
for s in HANDS:
    n = hn(s)
    for nm, p in GUARD[s].items():
        if "p" in p:
            tr.append({"part": nm, "channel": "position", "keys": [[0, p["p"]], [L, p["p"]]], "ease": "linear"})
        if "r" in p:
            tr.append({"part": nm, "channel": "rotation", "keys": [[0, p["r"]], [L, p["r"]]], "ease": "linear"})
    tr.append(osc(f"hand_{n}", None, [0.15, 0.3, 0.1], 2, 0.25 if s > 0 else 0.6, ch="position"))
tr += [{"part": "body", "channel": "rotation", "keys": [[0, [5, 0, 0]], [L, [5, 0, 0]]], "ease": "linear"},
       {"part": "body", "channel": "position", "keys": [[0, [0, -1.5, -1.0]], [L, [0, -1.5, -1.0]]], "ease": "linear"},
       {"part": "shards", "channel": "position", "keys": [[0, [0, -1.0, 0]], [L, [0, -1.0, 0]]], "ease": "linear"}]
ANIM["guard"] = {"length": L, "loop": True, "tracks": tr}

# ---- block (0.4 s, over guard): a blow rings off the wall: it jolts back, shudders and settles
ANIM["block"] = timeline(0.4, [
    (0.0, {}, None),
    (0.06, add(both(hpos, -0.5, 0.3, -2.0), both(hrot, -8, 0, 0), body(-3, pz=-1.0)), "out"),
    (0.4, {}, "ease"),
], lock=False, extra=[shake("hand_l", 0.06, 0.32, [0, 0, 3], freq=16), shake("hand_r", 0.06, 0.32, [0, 0, -3], freq=16)])

# ---- bash (0.9 s, over guard): the wall draws back, then rams forward a block (0.45 s) with the slab behind it
ANIM["bash"] = timeline(0.9, [
    (0.0, {}, None),
    (0.3, add(both(hpos, 0, 0.5, -4.0), both(hrot, -10, 0, 0), body(-7, pz=-2.0)), "out"),
    (0.45, add(both(hpos, 0, -0.5, 13.0), both(hrot, 12, 0, 0), body(12, pz=4.0)), "in"),
    (0.56, add(both(hpos, 0, -0.5, 12.0), both(hrot, 10, 0, 0), body(11, pz=3.5)), "out"),
    (0.9, {}, "ease"),
], lock=False, extra=[shake("hand_l", 0.45, 0.62, [0, 0, 3], freq=14), shake("hand_r", 0.45, 0.62, [0, 0, -3], freq=14)])

# ---- stagger (1.2 s): the guard is broken: the gauntlets are flung apart and up, fingers splayed, the slab reels
# back and wobbles, then it gathers itself (play over idle, not over guard)
ANIM["stagger"] = timeline(1.2, [
    (0.0, {}, None),
    (0.12, add(both(hpos, 8, 6, -4), both(hrot, -50, 20, 30), both(open_hand, 1.3), body(-14, 0, 6, py=1.0, pz=-2.0)), "out"),
    (0.45, add(both(hpos, 10, 4, -6), both(hrot, -40, 25, 40), both(open_hand, 1.1), body(-10, 0, -5, py=0.5, pz=-2.5)),
     "ease"),
    (0.8, add(both(hpos, 4, 1, -3), both(hrot, -15, 10, 15), both(digits, 10, 12), body(-4, 0, 2, pz=-1.0)), "ease"),
    (1.2, {}, "ease"),
], lock=False, extra=[shake("body", 0.1, 0.8, [1.5, 0, 2.5], freq=10)])

# ---- punch (0.8 s): the right gauntlet draws back clenching, the slab twisting away, then drives straight out
# knuckles first, 1.8 blocks in front of it at chest height (the blow lands at 0.42 s), and recoils
s = -1
COCK = add(hpos(s, -3, 2, -8), hrot(s, -10, 25, 20), fist(s))
HIT = add(hand_to(s, (s * 3.0, 30.0, 30.0), (0.0, s * -10.0, s * -90.0)), fist(s, 8))
ANIM["punch"] = timeline(0.8, [
    (0.0, {}, None),
    (0.22, add(COCK, body(-4, s * -12, 0)), "out"),
    (0.32, add(COCK, hpos(s, 0, 0.5, -1.0), body(-5, s * -13, 0)), "ease"),
    (0.42, add(HIT, body(9, s * 14, 0, pz=2.0)), "in"),
    (0.5, add(HIT, hpos(s, 0, 0, -1.5), hscale(s, 0.06, -0.06, 0.06), body(10, s * 15, 0, pz=2.5)), "out"),
    (0.8, {}, "ease"),
], lock=False, extra=[jitter("hand_r", 0.22, 0.32, 2.0, step=0.04, axis=2, seed=7), shake("body", 0.42, 0.62, [0.8, 0, 1.2], freq=14)])

# ---- slam (1.2 s): both gauntlets rise high and clench, the slab rears back, then they drive down together and
# smash the floor in front of it at 0.75 s (the shockwave), and lift back
RAISE = {s: add(hpos(s, -9, 26, 4), hrot(s, -70, 10, 20), fist(s)) for s in HANDS}
SMASH = {s: add(hand_to(s, (s * 6.0, 4.0, 17.0), (90.0, s * 15.0, s * -90.0)), fist(s, 6)) for s in HANDS}
ANIM["slam"] = timeline(1.2, [
    (0.0, {}, None),
    (0.12, add(both(hpos, 2, -3, -2), both(digits, 30, 40), body(4, py=-1.5)), "ease"),
    (0.5, add(*RAISE.values(), body(-12, py=2.5, pz=-1.5)), "out"),
    (0.62, add(*RAISE.values(), both(hpos, 0, 1, 0), body(-13, py=3.0, pz=-1.5)), "ease"),
    (0.75, add(*SMASH.values(), body(16, py=-3.0, pz=2.5)), "in"),
    (0.85, add(*SMASH.values(), both(hscale, 0.08, -0.1, 0.08), body(17, py=-3.5, pz=2.5)), "out"),
    (1.2, {}, "ease"),
], lock=False, extra=[jitter("hand_l", 0.5, 0.62, 2.5, step=0.04, axis=2, seed=3),
                      jitter("hand_r", 0.5, 0.62, 2.5, step=0.04, axis=2, seed=4),
                      shake("body", 0.75, 1.0, [1.2, 0, 1.6], freq=12)])

# ---- grab (0.6 s, the right hand; ends holding): it rears with the fingers splayed, lunges low 1.6 blocks ahead,
# snaps shut and hoists its catch up before its eyes. Hold `hold` while the victim is held; `throw` lets go.
s = -1
CAUGHT = add(hand_to(s, (-4.0, 18.0, 26.0), (40.0, 20.0, 60.0)))
HELD = add(hand_to(s, (-8.0, 40.0, 16.0), (-10.0, 40.0, 70.0)))
ANIM["grab"] = timeline(0.6, [
    (0.0, {}, None),
    (0.14, add(hpos(s, 3, 5, -5), hrot(s, -25, 0, 0), open_hand(s, 1.3), body(-3, 0, 0)), "ease"),
    (0.3, add(CAUGHT, open_hand(s, 1.0), body(8, 0, -4, pz=2.0)), "out"),
    (0.38, add(CAUGHT, fist(s), body(8, 0, -4, pz=2.0)), "in"),
    (0.6, add(HELD, fist(s, 6), body(-3, 0, -4)), "ease"),
], lock=False)
ANIM["hold"] = timeline(1.0, [(0.0, add(HELD, fist(s, 6), body(-3, 0, -4)), None),
                              (0.5, add(HELD, fist(s, 12), hscale(s, 0.05, -0.05, 0.05), body(-3, 0, -4)), "ease"),
                              (1.0, add(HELD, fist(s, 6), body(-3, 0, -4)), "ease")], loop=True, lock=False,
                             extra=[shake("hand_r", 0.0, 1.0, [0, 0, 2.5], freq=10)])
# ---- throw (0.8 s): from the hold, the fist swings back, then hurls forward and up, opening at 0.42 s
BACK = add(hand_to(s, (-14.0, 44.0, -4.0), (-60.0, 60.0, 90.0)), fist(s, 10))
FLING = add(hand_to(s, (-6.0, 46.0, 24.0), (-50.0, 10.0, 70.0)), open_hand(s, 1.2))
ANIM["throw"] = timeline(0.8, [
    (0.0, add(HELD, fist(s, 6), body(-3, 0, -4)), None),
    (0.25, add(BACK, body(-8, 0, 10)), "out"),
    (0.42, add(FLING, body(12, 0, -12, pz=2.0)), "in"),
    (0.55, add(FLING, hpos(s, 0, 2, 2), body(13, 0, -12, pz=2.0)), "out"),
    (0.8, {}, "ease"),
], lock=False)

# ---- death (2.5 s, alone): it convulses, the gauntlets claw and then drop like stones and bounce, the shards rain
# down, the slab sinks onto its point and keels over backwards
HAND_DROP = lambda s, b=0: add(hpos(s, 4, -26 + b, 3), hrot(s, 12, 18, 38), digits(s, 8, 12, spread=12, thumb=-6,  # noqa: E731
                                                                                  thumb_in=-10))
death_keys = [
    (0.0, {}, None),
    (0.25, add(body(-3, 0, 3, py=1.5), both(hpos, 2, 3, 0), both(hrot, -10, 0, 12), both(open_hand, 1.3)), "out"),
    (0.55, add(body(-4, 0, -3, py=2.0), both(hpos, 1, 4, 1), both(hrot, -4, 0, 6), both(fist, -20)), "ease"),
    (1.0, add(body(0, 0, 0, py=0), *[HAND_DROP(s) for s in HANDS]), "in"),
    (1.12, add(body(1, 0, -0.5, py=-0.5), *[HAND_DROP(s, 2) for s in HANDS]), "out"),
    (1.24, add(body(2, 0, -1, py=-1.5), *[HAND_DROP(s) for s in HANDS]), "in"),
    (1.85, add(body(-60, 0, 8, py=-3.0, pz=-6.0), *[HAND_DROP(s) for s in HANDS]), "in"),
    (1.97, add(body(-55, 0, 7, py=-2.0, pz=-5.5), *[HAND_DROP(s) for s in HANDS]), "out"),
    (2.1, add(body(-60, 0, 8, py=-3.0, pz=-6.0), *[HAND_DROP(s) for s in HANDS]), "in"),
    (2.5, add(body(-60, 0, 8, py=-3.0, pz=-6.0), *[HAND_DROP(s) for s in HANDS]), "ease"),
]
extra = [shake("body", 0.0, 0.6, [1.5, 0, 2.5], freq=11)]
rng_d = random.Random(4)
for j, (sid, a, rad, y) in enumerate(SHARDS):
    t0 = 0.6 + 0.06 * j + rng_d.uniform(0, 0.08)
    drop = SHARD_Y + y - 1.0
    tumble = rng_d.choice((-1, 1)) * rng_d.uniform(70, 140)
    extra.append({"part": sid, "channel": "position", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [round(t0, 3), [0, 0.5, 0]], [round(t0 + 0.28, 3), [0, -drop, 0], "in"],
        [round(t0 + 0.36, 3), [0, -drop + 1.0, 0], "out"], [round(t0 + 0.44, 3), [0, -drop, 0], "in"], [2.5, [0, -drop, 0]]]})
    extra.append({"part": sid, "channel": "rotation", "ease": "ease", "keys": [
        [0, [0, 0, 0]], [round(t0, 3), [0, 0, 0]], [round(t0 + 0.28, 3), [tumble * 0.3, 0, tumble], "in"],
        [2.5, [tumble * 0.3, 0, tumble]]]})
extra.append(keys("shards", "y", [[0, 0], [0.7, 40, "out"], [2.5, 40]], ease="ease"))
ANIM["death"] = timeline(2.5, death_keys, lock=False, extra=extra)

# every position was written in the first brute's units: grow them with it
for clip in ANIM.values():
    for track in clip["tracks"]:
        if track.get("channel") != "position":
            continue
        if "keys" in track:
            for k in track["keys"]:
                k[1] = [round(v * S, 3) for v in k[1]] if isinstance(k[1], list) else round(k[1] * S, 3)
        for o in ("osc", "wave"):
            if o in track:
                amp = track[o]["amp"]
                track[o]["amp"] = [v * S for v in amp] if isinstance(amp, list) else amp * S


# ---- contacts: put the slamming and the dropped fists exactly on the floor
def _hand_ids(s):
    root = f"hand_{hn(s)}"
    kids, ids = {root}, []
    for p_ in R.P:
        if p_["id"] == root or p_.get("parent") in kids:
            kids.add(p_["id"])
            ids.append(p_["id"])
    return ids


def _extent(clip, t, ids, axis, lo=True):
    sys.path.insert(0, ROOT)
    from lowpix.anim import Animator
    from lowpix.geometry import expand_instances
    from lowpix.mathutil import transform_points

    class _M:
        pass
    m = _M()
    m.instances = expand_instances(R.P, float(D))
    m.spec = {"animations": {clip: ANIM[clip]}}
    W = Animator(m).world_matrices(clip, t)
    vals = [transform_points(W[i.id], f.pts)[:, axis] for i in m.instances if i.id in ids for f in i.faces]
    return float(min(v.min() for v in vals)) if lo else float(max(v.max() for v in vals))


def _nudge(clip, part_, times, axis, delta):
    for track in ANIM[clip]["tracks"]:
        if track["part"] == part_ and track.get("channel") == "position":
            for k in track["keys"]:
                if any(abs(k[0] - t) < 1e-6 for t in times):
                    k[1][axis] = round(k[1][axis] + delta, 3)


def floor(clip, s, t, times, y=0.0):
    _nudge(clip, f"hand_{hn(s)}", times, 1, y - _extent(clip, t, _hand_ids(s), 1))


for s in HANDS:
    floor("slam", s, 0.75, (0.75, 0.85))
    floor("death", s, 1.0, (1.0, 1.24, 1.85, 1.97, 2.1, 2.5))
    floor("death", s, 1.12, (1.12,), 2.0)

GLOW = [f"iris_{k}" for k in range(3)]
spec = {
    "name": "Monolith Brute",
    "description": "The Winterworks Monolith Brute: the first Monolith restored, about 2 x 4 blocks: a hovering slab of "
                   "glassy obsidian with a crown of crystal-hearted spires, a meteorite lump in its chest and three "
                   "glowing gem eyes under heavy lids, a violet energy core with veins running to its flanks, a ring "
                   "of floating shards, and two great floating stone gauntlets with debris orbiting their wrists "
                   "(knuckle plates, glowing violet seams, meteorite studs, crystal claws) that punch, slam, grab, throw "
                   "and lock together as a shield wall. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 2600, "colors": 96},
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
