"""Builds examples/harvester.json: the Harvester (Winterworks Amber Age; mods/winterworks/docs/ROUND_2.md section 6).

    python examples/src/harvester.py examples/harvester.json

A big, two-legged plant-eating dinosaur in the spirit of a therizinosaur, with a Monster Hunter monster's presence: a
deep, pot-bellied body carried tipped up like a chicken's on two strong, feathered legs, a long S-curved neck, a small
head whose face is a harvester (a broad flat scoop of a beak with comb-like ridges and a comb of horn tines along its
front edge), and long arms ending in huge curved sickle claws, three per hand, flat as blades and fanned like the bats
of a harvester's reel. Blue and purple plumage, painted feather by feather: rows of overlapping contour feathers with
lit tips, dark shafts and shadowed roots that flow down and back over the body; a violet mantle and back, a pale
lavender breast and belly, indigo flight feathers banded in violet hanging from the arms, shaggy down on the thighs and
a ruff down the neck, a tall violet crest and a fan of long banded tail feathers. Scaly slate-blue shins and toes,
ivory horn claws and beak, amber eyes painted flat on the head.

Silhouettes: three proportion studies were drawn first (A: torso tipped up, tall neck, claws hanging forward;
B: a level, long, low grazer; C: a hunched giant with dragging arms). A read most clearly as a therizinosaur and is the
one built here.

Units are Minecraft pixels (16 per block), density 2 (two texels per pixel): every box is a whole number of texels,
so the model exports 1:1 to a vanilla entity model. Faces +Z, ground at y = 0, "left" is +X. Feathers, ruffs and the
comb are cards (zero-thickness cubes in Minecraft: draw with entityCutoutNoCull). Exported into the mod with a fixed
hash seed:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/harvester.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/harvester

Joints (the round 3 gap pass): every limb, neck, tail and blade segment is built in one lateral frame (aim_lat: its x
axis is the body's side-to-side axis, so x keys fold a bone and never swing it sideways), reaches back into the segment
before it by about half its depth and ends on the next joint's plane, so the thinner child's root fills the joint
however far it bends; the forearm, tarsus and top neck segment run on into the hand, foot and head. Feather and fur
cards are rooted along the face they grow from (their root edge a quarter to half a pixel inside it, along its whole
length), the crest plumes narrow to quills set into the crown, the blanket is one cloth over the back and down the
flanks, the chests sit against the hips. A checker that samples every clip, the clip stacks the game plays and the
renderer's head look (parent/child separation, a filled core round every joint, card roots on the body) finds no gap
over half a texel.

Contract (the mod's HarvesterRenderer / HarvesterEntity): bones body (root), torso, neck_0..2, head, bill, jaw,
crest, eye_l/r (flat eye cards: the clips squash them to blink), arm_l/r, forearm_l/r, hand_l/r, claw_{l,r}{0,1,2}_
{0,1,2} (the blades), thigh_l/r, shin_l/r, tarsus_l/r, foot_l/r, tail_0..2, saddle (show only when saddled),
chest_l/r (the saddlebag chests: show only with a chest), rider (a locator: the top of the seat). Clips: idle (4 s
loop), walk (1.4 s), run (0.8 s), graze (1.5 s), rake (1.0 s: the arms reel the crops in, harvesting), shove (0.8 s:
both arms sweep to its left, herding), threat (2.0 s: rears up, arms spread wide, crest raised, beak open), preen
(3.0 s), sit (resting on its belly, looped).
"""
import math
import os
import random
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_kit import (DENSITY, ROOT, Canvas, Rig, add, chain_pose, euler, finish, keys, osc, pos, r, snap,  # noqa: E402
                     rot_matrix, sc, timeline, wave)

R = Rig(DENSITY, bone_style="plume")
SIDES = ((1, "l"), (-1, "r"))
BOXINFO = {}      # box id -> (size, offset, world rotation, world pivot)

RAMPS = {
    "blue": ["#0c0f2c", "#141a45", "#1c2760", "#24357c", "#2e4597", "#3a58b0", "#4c70c6", "#6890d9", "#8db1e8",
             "#b8d0f2"],
    "violet": ["#170b2c", "#241245", "#341b62", "#46247f", "#5a2f9a", "#7140b2", "#8a56c6", "#a674d8", "#c49ce6",
               "#e0c6f2"],
    "pale": ["#2f3160", "#45497f", "#5d649c", "#7881b6", "#959fcc", "#b4bde0", "#d2d8ee", "#ecf0fa"],
    "skin": ["#0d1020", "#171c33", "#222a48", "#2f3a5e", "#3e4c74", "#52628c", "#6b7ca4"],
    "blade": ["#121220", "#1e1f31", "#2d2f45", "#40435c", "#575b75", "#727790", "#9297ad", "#b6bacb", "#dcdfea",
              "#f6f7fb"],
    "horn": ["#211d26", "#3a3440", "#575060", "#7a7280", "#a29aa2", "#c8c0c0", "#e6e0da", "#faf6ee"],
    "ink": ["#07060f", "#1c1630"],
    "eye": ["#3d2205", "#8a5508", "#d79a18", "#f6cf4c", "#fff6c4"],
    "mouth": ["#2a0d22", "#4a1736", "#6d2448", "#8f365c"],
    "leather": ["#2a160c", "#432513", "#5e351c", "#7a4626", "#955a32", "#b07040"],
    "blanket": ["#2a0a12", "#45111e", "#62192a", "#802437", "#9d3346", "#b84a58"],
    "trim": ["#8f5f17", "#c18e2c", "#e8c25a"],
    "wood": ["#33200f", "#4b3018", "#664222", "#83582e", "#a0703c"],
    "iron": ["#2e3036", "#53575d", "#80858a", "#b4b8b8"],
}


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def box(id, parent, size, style, **kw):
    d = R.part(id, parent, size, style, **kw)
    BOXINFO[id] = (list(size), np.array(d.get("offset", (0, 0, 0)), float), *R.F[id])
    return d


def aim_lat(d):
    """World rotation whose local -Y runs along d and whose local X is the body's lateral axis (world X made
    perpendicular to d). end_kit.aim switches its reference axis when d points near +-Z, which twisted the forearms,
    the third neck segment, the tail and two claw tips a quarter turn about their own length: their x keys swung them
    sideways instead of folding them, and the joints opened. This frame never twists, so x always folds a bone."""
    y = -unit(d)
    x = unit(np.array([1.0, 0.0, 0.0]) - y[0] * y)
    return euler(np.stack([x, y, np.cross(x, y)], axis=1))


def blimb(id, parent, start, end, thick, style, depth=None, back=None, fwd=0.0, **kw):
    """A limb box from `start` towards `end` (world), pivot at `start`, its bone length rounded to whole texels.
    The box reaches `back` px behind its pivot, into its parent (default: half its depth, so the joint stays filled
    however far it bends), and `fwd` px past its end (0: it ends on the next joint's plane, where the thinner child's
    root takes over). Returns the real end point (the next joint)."""
    start, end = np.array(start, float), np.array(end, float)
    d = end - start
    L = snap(np.linalg.norm(d))
    dep = depth if depth is not None else thick
    back = snap(dep / 2) if back is None else back
    size = L + back + fwd
    R.part(id, parent, [thick, size, dep], style, at=start, wrot=aim_lat(d), offset=(0, back - size / 2, 0), **kw)
    p = R.P[-1]
    BOXINFO[id] = (list(p["size"]), np.array(p.get("offset", (0, 0, 0)), float), *R.F[id])
    return start + unit(d) * L


# ======================================================================= card art
def card_art(grid):
    """grid: rows of (ramp, tone) or None -> (art rows, art_key)."""
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    keymap, art = {}, []
    for row in grid:
        s = ""
        for c in row:
            if c is None:
                s += "."
                continue
            ref = f"{c[0]}:{c[1]}"
            if ref not in keymap:
                keymap[ref] = alphabet[len(keymap)]
            s += keymap[ref]
        art.append(s)
    return art, {v: k for k, v in keymap.items()}


def feather_card(w, h, seed, ramp="blue", tone=4, sweep=0.35, widths=(3, 4, 5), min_len=0.55, band=None,
                 band_ramp="violet", tip=None, layers=2, flip=False):
    """Hanging feathers (image top = the root edge): pointed vanes, each lit on its left edge and shaded on its right,
    a dark shaft down the middle, the tip paler (or `tip` = (ramp, tone)), swept back by `sweep` texels per row.
    `band`: every `band` rows a darker band in `band_ramp` (barred flight and tail feathers). Long feathers are drawn
    first and shorter ones over them (`layers` rows of overlap), so they read as layered plumage."""
    rng = random.Random(seed)
    g = [[None] * w for _ in range(h)]
    for layer in range(layers):
        x = -rng.randint(0, 2) + layer * 2
        while x < w:
            fw = rng.choice(widths)
            L = int(round(h * rng.uniform(min_len, 1.0) * (1.0 - 0.28 * layer)))
            t0 = tone + rng.choice((-1, 0, 0, 1)) + layer
            for j in range(L):
                u = (j + 0.5) / L
                half = fw / 2 * (math.sin(math.pi * min(1.0, 0.25 + u * 0.85)) ** 0.6 if u > 0.6 else 1.0)
                cx = x + fw / 2 + sweep * j
                for i in range(int(math.floor(cx - half)), int(math.ceil(cx + half))):
                    if not 0 <= i < w:
                        continue
                    dx = (i + 0.5) - cx
                    if abs(dx) > half:
                        continue
                    t = t0
                    if dx < -half + 1.0:
                        t += 1                                   # lit leading edge
                    elif dx > half - 1.0:
                        t -= 1                                   # shaded trailing edge
                    if abs(dx) < 0.5 and j < L - 2:
                        t -= 1                                   # the shaft
                    rr = ramp
                    if band and (j // band) % 2 == 1 and j < L - 1:
                        rr, t = band_ramp, t - 1
                    if j >= L - 1 or (u > 0.85 and abs(dx) > half - 1.0):
                        if tip:
                            rr, t = tip
                        else:
                            t += 1
                    if j == 0:
                        t -= 1                                   # tucked under the edge it hangs from
                    g[j][i] = (rr, t)
            x += max(2, fw - 1)
    out = []
    for row in g:
        out.append([None if c is None else (c[0], max(0, min(len(RAMPS[c[0]]) - 1, c[1]))) for c in row])
    if flip:
        out = [row[::-1] for row in out]
    return card_art(out)


def tuft_card(w, h, seed, ramp="pale", tone=3, up=False, sweep=0.0):
    """Shaggy down (thighs, neck ruff): narrow 1-2 texel strands of random length, lit tips, darker roots. `sweep`:
    texels each strand drifts sideways per row (drooping fur); every strand still starts on the root row."""
    rng = random.Random(seed)
    g = [[None] * w for _ in range(h)]
    for i in range(w):
        if rng.random() < 0.12:
            continue
        L = max(2, int(round(h * rng.uniform(0.45, 1.0))))
        t0 = tone + rng.choice((-1, 0, 0, 1))
        for j in range(L):
            t = t0 - (1 if j < L * 0.35 else 0) + (1 if j >= L - 2 else 0)
            x = int(round(i + sweep * j))
            if not 0 <= x < w:
                break
            g[(h - 1 - j) if up else j][x] = (ramp, t)
    out = [[None if c is None else (c[0], max(0, min(len(RAMPS[c[0]]) - 1, c[1]))) for c in row] for row in g]
    return card_art(out)


def fcard(id, parent, plane, art_key, style="feather", hang=True, **kw):
    art, key = art_key
    if hang and "offset" not in kw:
        kw["offset"] = {"xy": (0, -len(art) / (2 * DENSITY), 0), "yz": (0, -len(art) / (2 * DENSITY), 0),
                        "xz": (0, 0, len(art) / (2 * DENSITY))}[plane]
    d = R.card(id, parent, art, style, plane=plane, **kw)
    d["paint"] = {"art_key": key}
    return d


# ======================================================================= the body
P0 = np.array([0.0, 26.0, -3.0])         # the pelvis (lifted onto the ground at the end)
PITCH = 16.0                              # the torso is carried tipped up, like a chicken's
Rt = rot_matrix((-PITCH, 0, 0))


def tw(v):
    """Torso-frame point -> world."""
    return P0 + Rt @ np.array(v, float)


def hang(id, parent, art_key, at, down=(0, -1.0, 0), splay=0.0, s=1, style="feather", up=False):
    """A yz card (faces +-X) hanging from its top edge at world point `at`, its feathers running along the world
    direction `down`, the bottom splayed out from the body by `splay` degrees on side s. With `up`, it stands up
    from its bottom edge instead (the art's last row is the root)."""
    d = unit(down)
    th = math.degrees(math.atan2(-d[2], -d[1]))
    art = art_key[0]
    off = (0, (len(art) if up else -len(art)) / (2 * DENSITY), 0)
    return fcard(id, parent, "yz", art_key, style=style, hang=False, at=at, wrot=(th, 0, s * splay), offset=off)


R.bone("body", None, at=P0)
box("hips", "body", [18, 12, 13], "plume_back", centre=P0 + np.array([0, 0.5, -1.5]))
box("torso", "body", [17, 18, 24], "plume_body", at=P0, wrot=(-PITCH, 0, 0), offset=(0, 1.5, 7.0))
box("belly", "torso", [14, 6, 16], "plume_belly", centre=tw((0, -9.0, 5.0)), wrot=(-PITCH + 6, 0, 0))
box("breast", "torso", [14, 11, 6], "plume_breast", centre=tw((0, -3.0, 17.0)), wrot=(-PITCH - 10, 0, 0))
box("rump", "hips", [14, 4, 8], "plume_back", centre=P0 + np.array([0, 7.5, -5.5]), wrot=(10, 0, 0))

# layered plumage: two capes of long feathers hanging down each flank from the back, a short one off the mantle.
# Every card's root edge lies on (or just inside) the face it grows from, along its whole length.
for s, n in SIDES:
    # (the cape hangs square to the tipped-up torso, so its root edge runs level along the flank, and its feathers
    # are swept back in the art instead)
    hang(f"cape_{n}", "torso", feather_card(44, 18, 11 + (s < 0), "blue", 4, sweep=0.85, widths=(4, 5, 6),
                                           min_len=0.6, tip=("blue", 7)),
         tw((s * 8.25, 8.0, 7.0)), Rt @ np.array([0, -1.0, 0.0]), 7, s)
    hang(f"mantle_fringe_{n}", "torso", feather_card(22, 12, 31 + (s < 0), "violet", 4, sweep=0.3, widths=(3, 4),
                                                     tip=("violet", 7)),
         tw((s * 8.35, 9.0, 13.0)), (0, -1.0, -0.15), 10, s)
    hang(f"hip_fringe_{n}", "hips", feather_card(26, 13, 41 + (s < 0), "violet", 3, sweep=0.5, widths=(4, 5),
                                                tip=("violet", 6)),
         P0 + np.array([s * 8.8, 6.0, -1.5]), (0, -1.0, -0.2), 7, s)
# a ridge of violet feathers standing along the spine, swept back, rooted 0.5 px into the back (the two over the
# saddle seat are hidden by the renderer while it is saddled, so they never poke through it)
for k, z in enumerate((-3.0, 3.0, 9.0, 15.0)):
    art = feather_card(10, 8 - k % 2, 51 + k, "violet", 5, sweep=-0.5, widths=(3, 4), layers=1, tip=("violet", 8))
    hang(f"spine_{k}", "torso", ([row for row in reversed(art[0])], art[1]), tw((0, 9.75, z)),
         Rt @ unit((0, -1.0, 0.25)), 0, 1, up=True)

# ======================================================================= the neck: an S-curve, a mane and a ruff
# Each segment reaches back into the one before by about half its depth (NECK_BACK), so the S-curve stays one solid
# neck however it nods, turns or looks round; the last one runs 1.5 px into the head.
NECK_BASE = tw((0, 6.5, 15.0))
NECK = (((0, 0.85, 0.55), 8.0, 9.0), ((0, 1.0, 0.1), 7.5, 7.5), ((0, 0.45, 1.0), 6.0, 6.5))
NECK_BACK = (3.0, 4.0, 3.5)
q, par = NECK_BASE, "torso"
for k, (d, L, th) in enumerate(NECK):
    q0 = q
    dep = th + 0.5
    q = blimb(f"neck_{k}", par, q, q + unit(d) * L, th, "plume_neck", depth=dep, back=NECK_BACK[k],
              fwd=1.5 if k == 2 else 0.0)
    par = f"neck_{k}"
    dn = unit(d)
    back = unit(np.cross(dn, (1, 0, 0)))          # the back of the neck (dorsal side)
    if back[1] < 0:
        back = -back
    mid = (q0 + q) / 2
    # the mane stands out of the dorsal face (its root edge 0.5 px inside it, along the bone), the feathers swept
    # back towards the body in the art; the ruff hangs out of the throat the same way, its strands drooping
    art = feather_card(int(2 * L), 9 - k * 2, 141 + k, "violet", 5, sweep=0.8, widths=(3, 4), layers=1,
                       tip=("violet", 8))
    hang(f"mane_{k}", par, ([row for row in reversed(art[0])], art[1]), mid + back * (dep / 2 - 0.5), -back, 0, 1,
         up=True)
    if k > 0:
        hang(f"ruff_{k}", par, tuft_card(int(2 * L), 8 - k * 2, 61 + k, "pale", 3 - k, sweep=0.6),
             mid - back * (dep / 2 - 0.5), -back, 0, 1)
HEAD_AT = q

# ======================================================================= the head: a harvester for a face
box("head", "neck_2", [7, 6.5, 8], "plume_head", at=HEAD_AT, wrot=(12, 0, 0), offset=(0, 1.0, 2.5))
box("brow", "head", [7.5, 1.5, 4], "plume_brow", rel=(0, 4.0, 3.0))
box("cheek", "head", [8, 3, 4], "plume_neck", rel=(0, -1.0, 1.0))
# the bill: a broad flat scoop, wider at the front, its edges turned up, a comb of horn tines along the front
box("bill", "head", [8, 2, 5], "beak", rel=(0, -0.5, 6.0), offset=(0, 0, 2.0), rot=(8, 0, 0))
box("bill_front", "bill", [12, 1.5, 4], "beak_top", rel=(0, -0.25, 4.0), offset=(0, 0, 1.5))
for s, n in SIDES:
    box(f"bill_lip_{n}", "bill_front", [1, 2, 6], "beak", rel=(s * 6.0, 0.5, -0.5), rot=(0, s * 6, s * -18))
comb = Canvas(24, 5)
for x in range(24):
    L = 5 if x % 3 == 1 else (3 if x % 3 == 0 else 0)
    for y in range(L):
        comb.put(x, y, "c" if y < L - 1 else "t")
    if L:
        comb.put(x, 0, "g")
fcard("comb", "bill_front", "xy", (comb.rows(), {"g": "horn:2", "c": "horn:4", "t": "horn:6"}), style="feather",
      rel=(0, -0.5, 3.55), rot=(-25, 0, 0))
box("jaw", "head", [7, 1.5, 6], "beak", rel=(0, -2.75, 4.0), offset=(0, 0, 2.5), rot=(6, 0, 0))
box("mouth", "head", [6, 1.5, 4], "mouth", rel=(0, -1.75, 4.5), offset=(0, 0, 1.5))
# the eyes, painted flat on cards just proud of the head's sides (squashed to blink)
EYE = Canvas(6, 6)
EYE.disc(3, 3, 2.9, "k")
EYE.disc(3, 3, 2.1, "a")
EYE.put(2, 2, "A")
EYE.put(3, 1, "A")
for y in range(1, 5):
    EYE.put(3, y, "p")
EYE.put(2, 1, "w")
for s, n in SIDES:
    fcard(f"eye_{n}", "head", "yz", (EYE.rows(), {"k": "ink:0", "a": "eye:2", "A": "eye:3", "p": "ink:0",
                                                  "w": "eye:4"}), style="feather", hang=False,
          rel=(s * 3.55, 2.0, 4.0))
# the crest: tall violet plumes fanning up and back off the crown. Each plume narrows to a quill where it grows out
# of the crown (the crest's pivot sits 1 px inside the head), so no feather root stands off the head as the crest
# lifts and fans.
def quill(art_key, rows=3):
    """Taper a plume card's root rows (the last rows) to its middle three texels: the quill."""
    art, key = art_key
    w, h = len(art[0]), len(art)
    c = w // 2
    out = []
    for j, row in enumerate(art):
        r = h - 1 - j                                  # rows from the root
        if r < rows:
            keep = 1 + r
            row = "".join(ch if abs(i - c) <= keep else "." for i, ch in enumerate(row))
            if row[c] == ".":                          # the quill itself is always there
                fill = next((ch for ch in row if ch != "."), next(ch for ch in "".join(art) if ch != "."))
                row = row[:c] + fill + row[c + 1:]
        out.append(row)
    return out, key


R.bone("crest", "head", rel=(0, 3.25, 1.5))
for k, (h, rx) in enumerate(((24, -28), (19, -52), (14, -76))):
    art = feather_card(9, h, 71 + k, "violet", 5, sweep=0.0, widths=(5, 6), layers=1, min_len=0.95,
                       tip=("violet", 8), band=4, band_ramp="blue")
    fcard(f"crest_plume_{k}", "crest", "yz", quill(([row for row in reversed(art[0])], art[1])), hang=False,
          rel=(0, 0, -k * 0.8), rot=(rx, 0, 0), offset=(0, h / 4.0, 0))

# ======================================================================= the arms: long, feathered, sickle-clawed
SHOULDER = {s: tw((s * 7.0, 4.5, 13.5)) for s, _ in SIDES}
CLAWS = ((6.0, -48), (5.5, -84), (5.0, -120), (4.5, -156))
for s, n in SIDES:
    S = SHOULDER[s]
    E = S + np.array([s * 2.0, -10.5, 4.0])
    Wr = E + np.array([s * 0.5, -4.0, 10.0])
    box(f"shoulder_{n}", "torso", [6, 7.5, 7.5], "plume_back", centre=S + np.array([s * 0.5, 0.5, -0.5]))
    # the upper arm's root fills the shoulder; the forearm's reaches back through the elbow and its end runs 1 px
    # into the hand, so the arm stays one piece however it reels, folds or spreads
    blimb(f"arm_{n}", "torso", S, E, 5.5, "plume_arm", depth=6, back=3.0)
    blimb(f"forearm_{n}", f"arm_{n}", E, Wr, 4.5, "plume_arm", depth=5, back=2.5, fwd=1.0)
    # long banded flight feathers hanging from the back of the forearm and the upper arm, like a folded wing
    hang(f"remiges_{n}", f"forearm_{n}", feather_card(22, 22, 81 + (s < 0), "blue", 3, sweep=0.3, widths=(4, 5),
                                                     min_len=0.7, band=3, band_ramp="violet", tip=("violet", 7)),
         (E + Wr) / 2 + np.array([s * 0.5, -1.0, -1.5]), (0, -1.0, -0.45), 8, s)
    hang(f"coverts_{n}", f"arm_{n}", feather_card(12, 14, 91 + (s < 0), "violet", 4, sweep=0.3, widths=(3, 4),
                                                 tip=("violet", 7)),
         R.wpos(f"arm_{n}", (s * 2.65, -float(np.linalg.norm(E - S)) / 2 + 1.0, 0.0)), (0, -1.0, -0.3), 10, s)
    box(f"hand_{n}", f"forearm_{n}", [5, 3.5, 4], "skin", at=Wr, centre=Wr + np.array([0, -0.5, 0.5]))
    # three flat sickle blades, fanned like the bats of a reel: each a little further round the wrist than the last.
    # Each blade segment reaches 1.5 px back into the one before it (1 px for the root, into the hand), in the same
    # lateral frame as the rest of the arm, so every segment curls about the same axis and no hinge opens.
    for c, (dx, dp) in enumerate(((-1.75, 16), (0.0, 0), (1.75, -16))):
        q = Wr + np.array([s * dx, -1.0, 1.5])
        par = f"hand_{n}"
        for k, (Lk, a0) in enumerate(CLAWS):
            a = math.radians(a0 + dp * (1 + 0.25 * k))
            d = np.array([0, math.sin(a), math.cos(a)])
            cid = f"claw_{n}{c}_{k}"
            bk = 1.0 if k == 0 else 1.5
            box(cid, par, [1.0, Lk + bk, (3.5, 3.0, 2.5, 1.5)[k]], f"claw{k}", at=q, wrot=aim_lat(d),
                offset=(0, -(Lk + bk) / 2 + bk, 0))
            q = q + d * Lk
            par = cid

# ======================================================================= the legs: thick feathered thighs, scaly shins
for s, n in SIDES:
    Hp = P0 + np.array([s * 7.5, -1.0, 0.0])
    K = Hp + np.array([s * 1.0, -10.0, 5.0])
    A = K + np.array([0.0, -9.0, -6.5])
    T = A + np.array([0.0, -5.0, 2.5])
    # thigh into the hips, the shin's root through the knee, the tarsus's through the ankle and its end 1.5 px into the
    # foot: overlapping segments, so the knee and ankle stay closed through the whole stride and the sit
    Kr = blimb(f"thigh_{n}", "body", Hp, K, 8.5, "plume_thigh", depth=10, back=3.0)
    Lt = float(np.linalg.norm(Kr - Hp))
    # feathered trousers: shaggy down growing out of the thigh's outer side just above the knee and hanging down the
    # thigh's own line past it, and a fringe out of the back of the knee
    hang(f"trousers_{n}", f"thigh_{n}", tuft_card(18, 9, 101 + (s < 0), "blue", 4),
         R.wpos(f"thigh_{n}", (s * 4.1, -(Lt - 2.0), 0.0)), unit(K - Hp), 8, s)
    fcard(f"trousers_b{n}", f"thigh_{n}", "xy", tuft_card(18, 8, 111 + (s < 0), "blue", 4), hang=False,
          rel=(0, -(Lt - 1.0), -4.0), offset=(0, -2.0, 0))
    blimb(f"shin_{n}", f"thigh_{n}", K, A, 6.0, "scales", depth=6.5, back=3.5)
    blimb(f"tarsus_{n}", f"shin_{n}", A, T, 4.5, "scales", depth=4.5, back=2.5, fwd=1.5)
    box(f"foot_{n}", f"tarsus_{n}", [6, 2, 5], "scales", at=T, centre=T + np.array([0, -0.75, 0.5]))
    for k, yaw in enumerate((-22, 0, 22)):
        root = T + np.array([s * (k - 1) * 1.75, -1.0, 2.5])
        box(f"toe_{n}{k}", f"foot_{n}", [2, 2, 4.5], "scales", at=root, wrot=(0, yaw * s, 0), offset=(0, 0, 1.75))
        box(f"toe_claw_{n}{k}", f"toe_{n}{k}", [1, 1.5, 2], "claw1", rel=(0, -0.25, 4.0), rot=(25, 0, 0),
            offset=(0, 0, 0.25))
    box(f"hallux_{n}", f"foot_{n}", [1.5, 1.5, 2.5], "scales", at=T + np.array([s * 0.5, -1.0, -1.5]),
        wrot=(-20, 0, 0), offset=(0, 0, -1.0))

# ======================================================================= the tail: short and heavy, a banded fan
# (each segment reaches back into the one before by about half its depth; the fringes run the length of their own
# segment on its sides, rooted a quarter pixel into it)
q, par = P0 + np.array([0, 3.0, -7.0]), "body"
for k, (d, th, bk) in enumerate((((0, 1.0, -9.0), 9.0, 2.5), ((0, -0.5, -8.0), 6.5, 3.5),
                                 ((0, -1.5, -7.0), 4.0, 2.5))):
    wide = th + (1.0 if k == 0 else 0.5)
    q0 = q
    q = blimb(f"tail_{k}", par, q, q + np.array(d, float), wide, "plume_tail", depth=th, back=bk)
    par = f"tail_{k}"
    Lk = float(np.linalg.norm(q - q0))
    for s, n in SIDES:
        hang(f"tail_fringe_{k}{n}", par, feather_card(int(2 * Lk), 9 - k * 2, 121 + k * 2 + (s < 0),
                                                       "blue", 4, sweep=0.5, widths=(3, 4), tip=("violet", 6)),
             R.wpos(par, (s * (wide / 2 - 0.25), -Lk / 2, -th * 0.25)), (0, -1.0, -0.4), 8, s)
# the fan: long feathers, barred blue and violet, spread behind the tail tip and tilted up so it shows from the side
for k, yaw in enumerate((-40, -20, 0, 20, 40)):
    art = feather_card(7, 30 - abs(k - 2) * 4, 131 + k, "blue", 4, sweep=0.0, widths=(6,), layers=1, min_len=0.98,
                       band=3, band_ramp="violet", tip=("pale", 6))
    fcard(f"tail_fan_{k}", "tail_2", "xz", ([row for row in reversed(art[0])], art[1]), hang=False,
          at=q + np.array([0, 0.4 + 0.15 * abs(k - 2), 1.5]), wrot=(16 - abs(k - 2) * 3, yaw, 0),
          offset=(0, 0, -len(art[0]) / 4.0))

# ======================================================================= saddle (show only when saddled)
SEAT = tw((0, 10.5, 1.0))
R.bone("saddle", "torso", at=SEAT)
# the blanket: a pad lying on the back (a quarter pixel into the plumage) whose edges run into the two skirts that
# hang down the flanks, so pad and skirts read as one cloth draped over the back
box("saddle_pad", "saddle", [18, 1, 14], "blanket_top", centre=tw((0, 10.75, 1.0)), wrot=(-PITCH, 0, 0))
for s, n in SIDES:
    box(f"saddle_skirt_{n}", "saddle", [1, 9, 12], "blanket", centre=tw((s * 8.75, 6.5, 1.0)), wrot=(-PITCH, 0, 0))
    box(f"girth_{n}", "saddle", [1, 12, 2], "strap", centre=tw((s * 8.75, 0.0, 6.0)), wrot=(-PITCH, 0, 0))
    box(f"stirrup_strap_{n}", "saddle", [1, 6, 1], "strap", centre=SEAT + np.array([s * 9.5, -4.0, 0.5]))
    box(f"stirrup_{n}", "saddle", [1, 2, 3], "iron", centre=SEAT + np.array([s * 9.5, -7.5, 0.5]))
box("seat_wedge", "saddle", [11, 4, 11], "leather", centre=SEAT + np.array([0, 0.0, 0.0]))
box("seat", "saddle", [11, 1.5, 11], "leather_top", centre=SEAT + np.array([0, 2.75, 0.0]))
# the pommel and the cantle stand on the seat (their lower edges half a pixel into it)
box("pommel", "saddle", [5, 3, 2], "leather", centre=SEAT + np.array([0, 4.25, 5.0]), wrot=(-15, 0, 0))
box("cantle", "saddle", [11, 3, 2], "leather", centre=SEAT + np.array([0, 2.75, -4.75]), wrot=(15, 0, 0))
RIDER = SEAT + np.array([0, 3.5, 0.0])
R.bone("rider", "saddle", at=RIDER)

# ======================================================================= saddlebag chests (show only with a chest)
# hung against the hips (a quarter pixel into the plumage), a buckled strap down the outside of each
for s, n in SIDES:
    C = P0 + np.array([s * 10.75, 2.0, -5.0])
    box(f"chest_{n}", "hips", [4, 8, 9], "chest_box", at=C)
    box(f"chest_lid_{n}", f"chest_{n}", [5, 2, 10], "chest_lid", rel=(0, 4.0, 0))
    box(f"chest_latch_{n}", f"chest_{n}", [1, 2, 2], "iron", rel=(s * 2.5, 2.0, 0))
    box(f"chest_strap_{n}", f"chest_{n}", [1, 9.5, 2], "strap", centre=C + np.array([s * 2.25, 0.5, 3.0]))


# ======================================================================= palette
LIGHT = {"dir": [-0.45, 1.0, 0.6], "strength": 0.5, "gradient": 0.3, "ao": 0.5, "ao_height": 6.0}
LDIR = unit(LIGHT["dir"])
FLAT = {"light": 0, "dark": 0}

# ----------------------------------------------------------------------- plumage, texel by texel
# Every face of a plumage box is generated as pixel art: rows of overlapping contour feathers, laid in the direction the
# plumage flows (down and back over the body, down the legs and arms, back along the tail). Each feather has a lit
# fringe at its rounded tip, a darker shaft, a random tone of its own, and the root of the next row shows in shadow
# under its tip. Colour zones (violet back, blue flanks, pale breast) are decided per feather, so their borders follow
# the feathers' scalloped edges. Light is painted in per face (tops lit, undersides dark, the far side a shade down).
BOX_FACES = {   # lowpix's box corners (sx, sy, sz) for TL, TR, BR, BL of each face, as seen from outside
    "front": [(-1, 1, 1), (1, 1, 1), (1, -1, 1), (-1, -1, 1)],
    "back": [(1, 1, -1), (-1, 1, -1), (-1, -1, -1), (1, -1, -1)],
    "right": [(1, 1, 1), (1, 1, -1), (1, -1, -1), (1, -1, 1)],
    "left": [(-1, 1, -1), (-1, 1, 1), (-1, -1, 1), (-1, -1, -1)],
    "top": [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)],
    "bottom": [(-1, -1, 1), (1, -1, 1), (1, -1, -1), (-1, -1, -1)],
}
NORMALS = {"front": (0, 0, 1), "back": (0, 0, -1), "right": (1, 0, 0), "left": (-1, 0, 0), "top": (0, 1, 0),
           "bottom": (0, -1, 0)}
DOWN_BACK = (0, -1.0, -0.55)
MAT = {
    # zones: list of (ramp, tone, test(world point, part-local point, half size)) checked in order; else the base
    "plume_body": dict(kind="feathers", ramp="blue", tone=4, cell=(5, 4), flow=DOWN_BACK,
                       zones=[("violet", 4, lambda w, l, h: l[1] > h[1] - 4.5 + 1.5 * math.sin(l[2] * 0.6)),
                              ("pale", 3, lambda w, l, h: l[1] < -h[1] + 5.0 - 1.0 * math.sin(l[2] * 0.5)),
                              ("pale", 4, lambda w, l, h: l[2] > h[2] - 4.0 + 1.0 * math.cos(l[0] * 0.5)
                               and abs(l[0]) < 6.0 and l[1] < h[1] - 6.0)]),
    "plume_back": dict(kind="feathers", ramp="violet", tone=4, cell=(4, 3), flow=DOWN_BACK,
                       zones=[("blue", 4, lambda w, l, h: l[1] < -h[1] + 3.0)]),
    "plume_neck": dict(kind="feathers", ramp="blue", tone=4, cell=(3, 2), flow=(0, -1.0, -0.2),
                       zones=[("violet", 5, lambda w, l, h: l[2] < -h[2] + 2.0),
                              ("pale", 5, lambda w, l, h: l[2] > h[2] - 2.0)]),
    "plume_head": dict(kind="feathers", ramp="blue", tone=5, cell=(2, 2), flow=(0, -0.3, -1.0),
                       zones=[("violet", 5, lambda w, l, h: l[1] > h[1] - 0.3),
                              ("blue", 2, lambda w, l, h: abs(l[1] - 1.0 + 0.2 * (l[2] - 1.5)) < 0.8 and abs(l[0]) > 2.0),
                              ("pale", 5, lambda w, l, h: l[1] < -h[1] + 2.0)]),
    "plume_brow": dict(kind="feathers", ramp="violet", tone=4, cell=(2, 2), flow=(0, 0, -1.0)),
    "plume_crest": dict(kind="feathers", ramp="violet", tone=5, cell=(2, 2), flow=(0, 0, -1.0)),
    "plume_belly": dict(kind="feathers", ramp="pale", tone=3, cell=(3, 2), flow=(0, -1.0, -0.3)),
    "plume_breast": dict(kind="feathers", ramp="pale", tone=3, cell=(3, 3), flow=(0, -1.0, -0.2),
                         zones=[("blue", 5, lambda w, l, h: l[1] > h[1] - 2.0)]),
    "plume_arm": dict(kind="feathers", ramp="blue", tone=4, cell=(3, 3), flow="limb",
                      zones=[("violet", 4, lambda w, l, h: l[2] < 0.0),
                             ("violet", 5, lambda w, l, h: (l[1] * 0.3) % 2.0 < 0.5)]),
    "plume_thigh": dict(kind="feathers", ramp="blue", tone=4, cell=(3, 3), flow="limb",
                        zones=[("violet", 4, lambda w, l, h: l[1] > h[1] - 3.0 + l[1] * 0),
                               ("pale", 3, lambda w, l, h: l[2] < -h[2] + 2.5)]),
    "plume_tail": dict(kind="feathers", ramp="blue", tone=4, cell=(3, 3), flow="limb", bands=(3.0, 0.42)),
    "scales": dict(kind="scales", ramp="skin", tone=3, cell=(3, 2)),
    "skin": dict(kind="scales", ramp="skin", tone=3, cell=(2, 2)),
}


def _seed(*k):
    return zlib.crc32("/".join(map(str, k)).encode())


def _lattice(x, y, z, seed):
    return (zlib.crc32(f"{x},{y},{z},{seed}".encode()) & 0xFFFF) / 0xFFFF


def soft_noise(p, cell=3.0, seed=0):
    q = np.array(p, float) / cell
    b = np.floor(q).astype(int)
    f = q - b
    f = f * f * (3 - 2 * f)
    v = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[0] if dx else 1 - f[0]) * (f[1] if dy else 1 - f[1]) * (f[2] if dz else 1 - f[2])
                v += w * _lattice(b[0] + dx, b[1] + dy, b[2] + dz, seed)
    return v * 2 - 1


def plumage_face(pid, style, face):
    m = MAT[style]
    size, off, Rw, at = BOXINFO[pid]
    half = np.array(size, float) / 2
    C = [off + np.array(c) * half for c in BOX_FACES[face]]
    Wf = int(round(np.linalg.norm(C[1] - C[0]) * DENSITY))
    Hf = int(round(np.linalg.norm(C[3] - C[0]) * DENSITY))
    nl = np.array(NORMALS[face], float)
    nw = Rw @ nl
    rng = random.Random(_seed(pid, face))
    ldot = float(nw @ LDIR)
    lit = 1 if nw[1] > 0.6 else -2 if nw[1] < -0.6 else (0 if ldot > -0.05 else -1)
    # the flow, in the part's frame, laid onto this face
    if m.get("flow") == "limb":
        fl_ = np.array([0, -1.0, 0])                        # limbs: down the bone (local -Y)
        if abs(nl[1]) > 0.5:
            fl_ = np.array([0, 0, -1.0])
    else:
        fl_ = Rw.T @ unit(m.get("flow", (0, -1.0, 0)))
    fa = fl_ - (fl_ @ nl) * nl
    if np.linalg.norm(fa) < 0.25:
        fa = Rw.T @ np.array([0, 0, -1.0])
        fa = fa - (fa @ nl) * nl
        if np.linalg.norm(fa) < 0.25:
            fa = np.array([0, 1.0, 0]) - nl[1] * nl
    fa = unit(fa)
    fb = np.cross(nl, fa)
    cw, ch = m["cell"]                                       # feather width (across) and length (along), texels
    g = [[None] * Wf for _ in range(Hf)]
    tones = {}
    for j in range(Hf):
        for i in range(Wf):
            pl = C[0] + (C[1] - C[0]) * (i + 0.5) / Wf + (C[3] - C[0]) * (j + 0.5) / Hf
            pw = at + Rw @ pl
            a, b = float(pl @ fa) * DENSITY, float(pl @ fb) * DENSITY
            ramp, tone = m["ramp"], m["tone"]
            if m["kind"] == "feathers":
                row = math.floor(a / ch)
                shift = (row % 2) * cw / 2
                col = math.floor((b + shift) / cw)
                ca = a / ch - row                            # 0 at the root .. 1 at the tip
                cb = (b + shift) / cw - col - 0.5            # -0.5 .. 0.5 across
                tipline = 1.0 - 0.75 * (2 * cb) ** 2
                under = ca > tipline                         # past this feather's rounded tip: the next row's root
                if under:
                    row += 1
                    shift = (row % 2) * cw / 2
                    col = math.floor((b + shift) / cw)
                key = (row, col)
                if key not in tones:
                    tones[key] = rng.choice((-1, 1)) if rng.random() < 0.2 else 0
                    if rng.random() < 0.04:
                        tones[key] = 2
                # the feather's centre, to pick its colour zone
                cc = pl - fa * ((ca - (0 if not under else 1) - 0.5) * ch / DENSITY) - fb * (cb * cw / DENSITY)
                for zr, zt, test in m.get("zones", ()):
                    if test(at + Rw @ cc, cc - off, half):
                        ramp, tone = zr, zt
                        break
                if m.get("bands"):
                    period, width = m["bands"]
                    u = (cc[1] * -1.0) / period
                    if u - math.floor(u) < width:
                        ramp = "violet"
                tone += tones[key] if abs(tones[key]) == 1 else 0
                past = (ca - tipline) * ch if under else 0.0
                if under and past < 1.0:
                    tone -= 1                                # a dark line in the shadow under each tip
                elif not under and (tipline - ca) * ch < 1.0:
                    tone += 1                                # the lit fringe of the tip
                elif not under and ch >= 3 and abs(cb) * cw < 0.5 and 0.3 < ca < tipline - 0.3:
                    tone -= 1                                # the shaft
                if tones[key] == 2 and not under:
                    tone += 1                                # the odd glossy feather
            else:                                            # scales: rows of square scutes, lit tops, dark seams
                row = math.floor(-pl[1] * DENSITY / ch)
                shift = (row % 2) * cw / 2
                col = math.floor((b + shift) / cw)
                key = (row, col)
                if key not in tones:
                    tones[key] = rng.choice((-1, 0, 0, 1))
                cj = (-pl[1] * DENSITY / ch) - row
                ci = (b + shift) / cw - col
                tone += tones[key]
                if cj > 1 - 1.0 / ch * 1.01:
                    tone -= 1
                elif cj < 1.0 / ch and ci < 0.5:
                    tone += 1
            nz = soft_noise(pw, 4.0, _seed(style))
            tone += 1 if nz > 0.72 else -1 if nz < -0.72 else 0
            if pw[1] < 4.0 and face not in ("top",):
                tone -= 1                                    # contact shadow near the ground
            tone += lit
            g[j][i] = (ramp, max(0, min(len(RAMPS[ramp]) - 1, tone)))
    return g


def art_stamp(face, grid):
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    keys_, art = {}, []
    for row in grid:
        s = ""
        for ramp, tone in row:
            ref = f"{ramp}:{tone}"
            if ref not in keys_:
                keys_[ref] = alphabet[len(keys_)]
            s += keys_[ref]
        art.append(s)
    return {"face": face, "at": "top-left", "art": art, "key": {v: k for k, v in keys_.items()}}


def paint_plumage():
    for p in R.P:
        st = p.get("style")
        if p["shape"] == "box" and st in MAT:
            p["paint"] = {"stamps": [art_stamp(f, plumage_face(p["id"], st, f)) for f in BOX_FACES]}


paint_plumage()

# the bill's comb-like ridges: grooves running front to back over its top, a pale cutting edge along the front
BILL_RIDGES = [{"face": "top", "at": "top-left", "art": [
    "".join("d" if x % 3 == 0 else ("l" if x % 3 == 1 else ".") for x in range(24)) for _ in range(8)],
    "key": {"d": "horn:2", "l": "horn:6"}},
    {"face": "front", "at": "top-left", "art": ["l" * 24, "".join("d" if x % 3 == 0 else "m" for x in range(24)),
                                                "m" * 24], "key": {"d": "horn:1", "l": "horn:7", "m": "horn:4"}}]
NOISE = {"id": "noise", "op": "noise", "scale": 1.2, "amount": 0.6}
STYLES = {name: {"ramp": MAT[name]["ramp"], "tone": MAT[name]["tone"], "light": 0, "rim": FLAT} for name in MAT}
STYLES.update({
    "plume": {"ramp": "blue", "tone": 4, "light": 0, "rim": FLAT},
    "feather": {"ramp": "blue", "tone": 4, "light": 0, "rim": FLAT},
    "beak": {"ramp": "horn", "tone": 4.0, "light": 0.6, "rim": {"light": 1, "dark": 1, "light_shift": 1, "dark_shift": -1},
             "layers": [dict(NOISE, amount=0.5),
                        {"id": "base", "op": "gradient", "axis": "z", "from": -1.0, "to": 1.0, "shift": 1.5}]},
    "beak_top": {"ramp": "horn", "tone": 4.5, "light": 0.6, "rim": {"light": 1, "dark": 1, "light_shift": 1,
                                                                    "dark_shift": -1},
                 "stamps": BILL_RIDGES},
    "mouth": {"ramp": "mouth", "tone": 1.5, "light": 0.3, "rim": FLAT},
    "claw0": {"ramp": "blade", "tone": 2.6, "light": 0.6, "rim": {"light": 1, "dark": 1, "light_shift": 1,
                                                                 "dark_shift": -1},
              "layers": [dict(NOISE, amount=0.4),
                         {"id": "edge", "op": "band", "axis": "z", "from": 0.55, "to": 1.01, "shift": 2.0,
                          "faces": ["flanks"]}]},
    "claw1": {"ramp": "blade", "tone": 4.0, "light": 0.6, "rim": {"light": 1, "dark": 1, "light_shift": 1,
                                                                 "dark_shift": -1},
              "layers": [dict(NOISE, amount=0.3),
                         {"id": "edge", "op": "band", "axis": "z", "from": 0.4, "to": 1.01, "shift": 1.5,
                          "faces": ["flanks"]}]},
    "claw2": {"ramp": "blade", "tone": 5.6, "light": 0.5, "rim": {"light": 1, "dark": 0, "light_shift": 1},
              "layers": [{"id": "edge", "op": "band", "axis": "z", "from": 0.2, "to": 1.01, "shift": 1.5,
                          "faces": ["flanks"]}]},
    "claw3": {"ramp": "blade", "tone": 6.6, "light": 0.5, "rim": {"light": 1, "dark": 0, "light_shift": 1},
              "layers": [{"id": "edge", "op": "band", "axis": "z", "from": 0.0, "to": 1.01, "shift": 1.5,
                          "faces": ["flanks"]}]},
    "blanket": {"ramp": "blanket", "tone": 2.4, "rim": FLAT,
                "layers": [dict(NOISE, amount=0.5),
                           {"id": "weave", "op": "stripes", "axis": "y", "period": 2.0, "width": 0.5, "shift": -0.6},
                           {"id": "trim", "op": "band", "axis": "y", "from": -1.1, "to": -0.65, "ramp": "trim",
                            "tone": 1.0, "faces": ["sides", "front", "back"]}]},
    "blanket_top": {"ramp": "blanket", "tone": 2.8, "rim": FLAT,
                    "layers": [dict(NOISE, amount=0.5),
                               {"id": "weave", "op": "stripes", "axis": "x", "period": 2.0, "width": 0.5,
                                "shift": -0.6},
                               {"id": "trim", "op": "band", "axis": "x", "from": 0.82, "to": 1.1, "ramp": "trim",
                                "tone": 1.0},
                               {"id": "trim_b", "op": "band", "axis": "x", "from": -1.1, "to": -0.82, "ramp": "trim",
                                "tone": 1.0}]},
    "strap": {"ramp": "leather", "tone": 1.6, "light": 0.4, "rim": FLAT,
              "layers": [{"id": "edge", "op": "band", "axis": "x", "from": -1.1, "to": -0.6, "shift": 1.0}]},
    "leather": {"ramp": "leather", "tone": 2.4, "rim": {"light": 1, "dark": 1, "light_shift": 1, "dark_shift": -1},
                "layers": [dict(NOISE, amount=0.6)]},
    "leather_top": {"ramp": "leather", "tone": 3.0, "rim": {"light": 1, "dark": 1, "light_shift": 1, "dark_shift": -1},
                    "layers": [dict(NOISE, amount=0.6),
                               {"id": "stitch", "op": "panel", "inset": 1, "shift": 1.0, "faces": ["top"]}]},
    "iron": {"ramp": "iron", "tone": 1.6, "rim": {"light": 1, "dark": 0, "light_shift": 1.4}},
    "chest_box": {"ramp": "wood", "tone": 2.2, "rim": FLAT,
                  "layers": [dict(NOISE, amount=0.6),
                             {"id": "planks", "op": "stripes", "axis": "y", "period": 3.0, "width": 0.34,
                              "shift": -1.2},
                             {"id": "bands", "op": "band", "axis": "z", "from": 0.7, "to": 1.01, "ramp": "iron",
                              "tone": 1.4, "faces": ["sides", "top", "bottom"]},
                             {"id": "bands_b", "op": "band", "axis": "z", "from": -1.01, "to": -0.7, "ramp": "iron",
                              "tone": 1.4, "faces": ["sides", "top", "bottom"]}]},
    "chest_lid": {"ramp": "wood", "tone": 2.8, "rim": {"light": 1, "dark": 0, "light_shift": 1},
                  "layers": [dict(NOISE, amount=0.6),
                             {"id": "bands", "op": "band", "axis": "z", "from": 0.7, "to": 1.01, "ramp": "iron",
                              "tone": 1.8},
                             {"id": "bands_b", "op": "band", "axis": "z", "from": -1.01, "to": -0.7, "ramp": "iron",
                              "tone": 1.8}]},
})

ANIM = {}


# ======================================================================= animation
def both(base, x=0, y=0, z=0):
    """Rotate base_l and base_r (`*` in base is the side): y and z mirrored, so one set of numbers is symmetric."""
    out = {}
    for s, n in SIDES:
        out[base.replace("*", n)] = {"r": [x, y * s, z * s]}
    return out


def side(base, s, x=0, y=0, z=0):
    return {base.replace("*", "l" if s > 0 else "r"): {"r": [x, y * s, z * s]}}


def ease(u):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, u)))


def sampled(length, fn, fps=24, loop=True, ease_="linear"):
    """Tracks sampled from fn(t) -> pose dict {part: {"r"|"p": [x, y, z]}} (one track per part and channel)."""
    n = max(2, int(round(length * fps)))
    frames = [(length * k / n, fn(length * k / n)) for k in range(n + 1)]
    if loop:
        frames[-1] = (length, frames[0][1])
    names = sorted({(p, ch) for _, f in frames for p, chans in f.items() for ch in chans})
    out = []
    for p, ch in names:
        prev = None
        ks = []
        for t, f in frames:
            v = np.array(f.get(p, {}).get(ch, [0, 0, 0]), float)
            if ch == "r" and prev is not None:
                v = prev + ((v - prev + 180) % 360 - 180)     # keep the angles continuous
            prev = v
            ks.append([round(t, 4), [round(float(a), 3) for a in v]])
        out.append({"part": p, "channel": {"r": "rotation", "p": "position", "s": "scale"}[ch], "keys": ks,
                    "ease": ease_})
    return out


# ----------------------------------------------------------------------- the legs: planted feet by IK
LEG = {}
for s, n in SIDES:
    H, K, A, T = (R.F[f"{p}_{n}"][1].copy() for p in ("thigh", "shin", "tarsus", "foot"))
    LEG[n] = dict(H=H, K=K, A=A, T=T, a=float(np.linalg.norm(K - H)), b=float(np.linalg.norm(A - K)),
                  c=float(np.linalg.norm(T - A)), tdir=unit(T - A))


def leg_pose(n, lift_hip=0.0, toe=(0.0, 0.0, 0.0), tarsus_pitch=0.0, foot_turn=0.0, tarsus_dir=None):
    """Pose for leg n: the hip raised by `lift_hip` (the body's own offset), the foot moved by `toe` (world, from its
    rest place), the tarsus tilted by `tarsus_pitch` degrees (+: its bottom swings back, the heel lifts) or laid along
    `tarsus_dir`, the foot turned by `foot_turn` (+: toes curl down). Thigh and shin are solved by IK, the knee
    forward."""
    g = LEG[n]
    H = g["H"] + np.array([0, lift_hip, 0])
    T = g["T"] + np.array(toe, float)
    if tarsus_dir is None:
        tarsus_dir = rot_matrix((-tarsus_pitch, 0, 0)) @ g["tdir"]
    tdir = unit(tarsus_dir)
    A = T - tdir * g["c"]
    A[0] = g["A"][0]
    a, b = g["a"], g["b"]
    v = A - H
    v2 = np.array([v[2], v[1]])                       # (z, y) in the leg's plane
    D = float(np.clip(np.linalg.norm(v2), abs(a - b) + 1e-3, a + b - 1e-3))
    base = math.atan2(v2[1], v2[0])
    alpha = math.acos(max(-1.0, min(1.0, (a * a + D * D - b * b) / (2 * a * D))))
    cands = [base + alpha, base - alpha]
    ang = max(cands, key=lambda q: math.cos(q))      # the knee forward (+z)
    Kz, Ky = H[2] + a * math.cos(ang), H[1] + a * math.sin(ang)
    K = np.array([g["K"][0], Ky, Kz])
    dirs = [K - H, A - K, T - A]
    return chain_pose(R, [f"thigh_{n}", f"shin_{n}", f"tarsus_{n}"], dirs, keep=(f"foot_{n}",),
                      turn=(foot_turn, 0, 0))


def gait(length, stride, lift, duty, bob, lean=0.0, phases=(0.0, 0.5), flight=0.0, fps=24):
    """A bird's walk or run: each foot planted and sliding back through its stance, then lifted high and swung
    forward with the toes curled; the hips bob (lowest as a foot lands), the torso rolls over the planted foot."""
    def fn(t):
        u0 = t / length
        out = {}
        # the hips: down on landing, up through mid-stance (vaulting over the leg), up in the flight of a run
        hip = 0.0
        for ph in phases:
            u = (u0 + ph) % 1.0
            hip += -bob * math.cos(2 * math.pi * u / duty) * 0.5 if u < duty else flight * math.sin(
                math.pi * (u - duty) / (1 - duty))
        hip /= len(phases)
        out["body"] = {"p": [0, hip, 0]}
        for (s, n), ph in zip(SIDES, phases):
            u = (u0 + ph) % 1.0
            if u < duty:                                         # stance
                w = u / duty
                z = stride / 2 - stride * w
                y = 0.0
                tp = -12 + 40 * w                                # the tarsus tips back, the heel lifts at the end
                ft = 0.0 if w < 0.8 else -(w - 0.8) / 0.2 * 18   # rolling onto the toes
            else:                                                # swing
                w = (u - duty) / (1 - duty)
                z = -stride / 2 + stride * ease(w)
                y = lift * math.sin(math.pi * w) ** 0.8
                tp = 28 - 40 * ease(w)
                ft = 35 * math.sin(math.pi * min(1.0, w * 1.15))  # toes curled while the foot is up
            out.update(leg_pose(n, hip, (0, y, z), tp, ft))
        return out
    return sampled(length, fn, fps=fps)


# ----------------------------------------------------------------------- shared bits
TAIL = ["tail_0", "tail_1", "tail_2"]
NECKS = ["neck_0", "neck_1", "neck_2"]
CLAW_ROOTS = [f"claw_{n}{c}_0" for _, n in SIDES for c in range(3)]
BLINK = [[0, [0, 0, 0]], [0.06, [0, -0.85, 0], "out"], [0.16, [0, 0, 0], "in"]]


def blink(t0):
    return [[round(t0 + k[0], 4)] + k[1:] for k in BLINK]


def blinks(length, at):
    return {"parts": ["eye_l", "eye_r"], "channel": "scale",
            "keys": [[0, [0, 0, 0]]] + [k for t in at for k in blink(t)] + [[length, [0, 0, 0]]]}


def claw_curl(amount):
    """Hook the sickle claws closed, back towards the wrist (+), or open them forward and down (-)."""
    out = {}
    for _, n in SIDES:
        for c in range(3):
            for k in range(1, 4):
                out[f"claw_{n}{c}_{k}"] = {"r": [amount * (0.6 + 0.2 * k), 0, 0]}
    return out


def claw_fan(amount):
    """Fan the three blades of each hand apart (+) like a reel's bats."""
    out = {}
    for s, n in SIDES:
        out[f"claw_{n}0_0"] = {"r": [amount, 0, -s * amount * 0.5]}
        out[f"claw_{n}2_0"] = {"r": [-amount, 0, s * amount * 0.5]}
    return out


# idle (4 s): slow breaths, a look round with the long neck, blinks, the crest flicking, the blades clicking
L = 4.0
ANIM["idle"] = {"length": L, "loop": True, "tracks": [
    osc("torso", None, [0.012, 0.02, 0.008], 2, ch="scale"),
    osc("belly", None, [0.03, 0.05, 0.01], 2, 0.1, ch="scale"),
    keys("neck_0", "y", [[0, 0], [0.9, 12], [1.8, 12], [2.6, -10], [3.4, -10], [4.0, 0]]),
    keys("neck_2", "x", [[0, 0], [0.9, -6], [1.8, -2], [2.6, 5], [3.4, 2], [4.0, 0]]),
    keys("head", "z", [[0, 0], [1.0, -8], [1.7, -8], [2.7, 6], [3.3, 6], [4.0, 0]]),
    osc("neck_1", "x", 2.0, 2, 0.2),
    blinks(L, (1.3, 3.5)),
    keys("crest", "x", [[0, 0], [2.0, 0], [2.12, -14], [2.3, 0], [2.42, -8], [2.6, 0], [4.0, 0]]),
    keys("jaw", "x", [[0, 0], [3.0, 0], [3.1, 6], [3.25, 0], [4.0, 0]]),
    {"parts": TAIL, "wave": {"axis": "z", "amp": 5, "cycles": 1, "lag": 0.12, "growth": 1.3}},
    {"parts": TAIL, "wave": {"axis": "x", "amp": 2, "cycles": 2, "lag": 0.1}},
    osc("arm_l", "x", 2.5, 1, 0.0), osc("arm_r", "x", 2.5, 1, 0.5),
    keys("claw_l1_1", "x", [[0, 0], [1.4, 0], [1.5, -14], [1.62, 0], [1.72, -10], [1.85, 0], [4.0, 0]]),
    keys("claw_r1_1", "x", [[0, 0], [2.9, 0], [3.0, -12], [3.15, 0], [4.0, 0]]),
]}

# walk (1.4 s): a bird's gait: feet planted and rolled off the toes, the hips bob, the head bobs (holds, then
# thrusts), the long arms swing a little and the claws trail, the tail sways over the planted foot
L = 1.4
WALK_STRIDE, WALK_DUTY = 18.0, 0.6
ANIM["walk"] = {"length": L, "loop": True, "tracks": gait(L, WALK_STRIDE, 6.0, WALK_DUTY, 1.2) + [
    osc("torso", "z", 2.5, 1, 0.0),
    osc("torso", "y", 3.0, 1, 0.25),
    osc("torso", "x", -1.5, 2, 0.1),
    {"part": "neck_0", "axis": "x", "osc": {"amp": 5.0, "cycles": 2, "phase": 0.0, "shape": "saw"}},
    {"part": "head", "axis": "x", "osc": {"amp": -5.0, "cycles": 2, "phase": 0.0, "shape": "saw"}},
    osc("neck_1", "y", 3.0, 1, 0.3),
    osc("arm_l", "x", 7.0, 1, 0.5), osc("arm_r", "x", 7.0, 1, 0.0),
    osc("forearm_l", "x", -4.0, 1, 0.6), osc("forearm_r", "x", -4.0, 1, 0.1),
    {"parts": [f"claw_{n}{c}_1" for _, n in SIDES for c in range(3)], "wave": {"axis": "x", "amp": 4, "cycles": 2,
                                                                                "lag": 0.05}},
    {"parts": TAIL, "wave": {"axis": "z", "amp": 6, "cycles": 1, "lag": 0.12, "growth": 1.25}},
    {"parts": TAIL, "wave": {"axis": "x", "amp": 2.0, "cycles": 2, "lag": 0.1}},
    osc("crest", "x", 4.0, 2, 0.15),
]}

# run (0.8 s): long bounding strides with a moment in the air, the body levelled out and leaning into it, the neck
# stretched forward, the arms folded up with the blades tucked, the tail streaming out
L = 0.8
RUN_STRIDE, RUN_DUTY = 30.0, 0.42
RUN_LEAN = add(r("torso", 14), r("neck_0", 12), r("neck_1", -6), r("neck_2", -14), r("head", -6),
               both("arm_*", -28, 0, 6), both("forearm_*", -40), claw_curl(14), r("tail_0", -12), r("tail_1", -4),
               r("crest", 18))
ANIM["run"] = {"length": L, "loop": True, "tracks": gait(L, RUN_STRIDE, 10.0, RUN_DUTY, 2.0, flight=2.5) + [
    {"part": p, "channel": "rotation", "keys": [[0, v["r"]], [L, v["r"]]], "ease": "linear"}
    for p, v in RUN_LEAN.items()] + [
    osc("torso", "x", 3.0, 2, 0.1),
    osc("torso", "z", 2.0, 1, 0.0),
    osc("neck_0", "x", -5.0, 2, 0.2),
    osc("head", "x", 5.0, 2, 0.25),
    osc("arm_l", "x", 6.0, 1, 0.5), osc("arm_r", "x", 6.0, 1, 0.0),
    {"parts": TAIL, "wave": {"axis": "x", "amp": 4, "cycles": 2, "lag": 0.1, "growth": 1.2}},
    {"parts": TAIL, "wave": {"axis": "z", "amp": 4, "cycles": 1, "lag": 0.1}},
    osc("crest", "x", 8.0, 2, 0.2),
]}

REST = {}

# graze (1.5 s): leans in, the long neck reaching down, the scoop of a bill cropping twice, back up
DOWN = add(r("torso", 18), r("neck_0", 26), r("neck_1", 22), r("neck_2", 10), r("head", 8), both("arm_*", -34),
           both("hand_*", -20), claw_curl(14))
OPEN = add(DOWN, r("jaw", 22), r("head", -6))
SHUT = add(DOWN, r("jaw", 0), r("head", 6), r("neck_2", -4))
ANIM["graze"] = timeline(1.5, [(0.0, REST, None), (0.38, DOWN, "ease"), (0.52, OPEN, "out"), (0.64, SHUT, "in"),
                               (0.8, OPEN, "out"), (0.92, SHUT, "in"), (1.08, DOWN, "ease"), (1.5, REST, "ease")],
                         extra=[{"parts": TAIL, "wave": {"axis": "z", "amp": 4, "cycles": 1, "lag": 0.12}}],
                         lock=False)

# rake (1.0 s, harvesting): leans over the crop and reels it in: each arm swings up and forward, then the blades
# come down through the crop and sweep back towards the body, the two arms half a beat apart like a reel's bats
L = 1.0


def rake_pose(t):
    out = add(r("torso", 9 + 2 * math.sin(4 * math.pi * t / L)), r("neck_0", 10), r("neck_1", 8), r("neck_2", 6),
              r("head", 10 + 3 * math.sin(4 * math.pi * t / L + 1)), r("jaw", 4), claw_curl(14), both("hand_*", -8))
    w = min(1.0, t / 0.12) * min(1.0, (L - t) / 0.12)       # ease in and out of the reel
    for s, n in SIDES:
        a = 2 * math.pi * (t / L * 2 + (0.0 if s > 0 else 0.5))
        # the reel: up and forward (-x), down through the crop, back (+x) along the ground
        sh = -30 * math.cos(a) - 24
        fa = -25 * math.sin(a) - 14
        hd = 20 * math.sin(a + 0.6)
        out = add(out, side("arm_*", s, sh * w, 0, 8 * w), side("forearm_*", s, fa * w), side("hand_*", s, hd * w),
                  {f"claw_{n}{c}_1": {"r": [(-10 * math.sin(a + 1.2) - 6) * w, 0, 0]} for c in range(3)})
    return out


ANIM["rake"] = {"length": L, "loop": False, "tracks": sampled(L, rake_pose, fps=24, loop=False, ease_="linear") + [
    {"parts": TAIL, "wave": {"axis": "z", "amp": 5, "cycles": 2, "lag": 0.1}},
]}

# shove (0.8 s, herding): winds up to its right, then both arms sweep across to its left low and wide like a plough,
# the blades lowered, and recovers
WIND = add(r("torso", 6, -12, 4), r("neck_0", 0, -10), both("arm_*", -20), side("arm_*", 1, -30, 0, -10),
           side("arm_*", -1, -10, 0, 25), claw_curl(-10))
SWEEP = add(r("torso", 10, 22, -5), r("neck_0", 4, 14), r("head", 0, 8, -6), both("arm_*", -38),
            side("arm_*", 1, 0, 0, 30), side("arm_*", -1, 0, 0, -20), both("forearm_*", -10), claw_curl(-14))
ANIM["shove"] = timeline(0.8, [(0.0, REST, None), (0.22, WIND, "out"), (0.42, SWEEP, "in"),
                               (0.55, add(SWEEP, r("torso", 0, 4)), "out"), (0.8, REST, "ease")],
                         extra=[{"parts": TAIL, "wave": {"axis": "z", "amp": -7, "cycles": 1, "lag": 0.1}}],
                         lock=False)

# threat (2.0 s): crouches, then rears up with the arms flung wide and high, the blades fanned, the crest and the tail
# fan raised, the beak wide open; holds it, shuddering; then settles
CROUCH = add(r("torso", 10), both("arm_*", -14, 0, -4), r("neck_0", 10), r("neck_1", -6), claw_curl(16),
             r("crest", 10))
REAR = add(r("torso", -20), r("neck_0", -18), r("neck_1", 10), r("neck_2", -6), r("head", -14), r("jaw", 30),
           both("arm_*", -22, 0, 112), both("forearm_*", -25), both("hand_*", -10), claw_fan(16), claw_curl(-18),
           r("crest", -28), r("tail_0", -14), r("tail_1", -8), r("tail_2", -10))
REAR2 = add(REAR, r("torso", -3), both("arm_*", -5, 0, 6), r("jaw", -6), r("head", -4))
ANIM["threat"] = timeline(2.0, [(0.0, REST, None), (0.28, CROUCH, "ease"), (0.56, REAR, "out"),
                                (0.9, REAR2, "ease"), (1.2, REAR, "ease"), (1.5, REAR2, "ease"), (2.0, REST, "ease")],
                          extra=[{"parts": ["crest"], "channel": "scale",
                                  "keys": [[0, [0, 0, 0]], [0.56, [0, 0.25, 0]], [1.5, [0, 0.25, 0]],
                                           [2.0, [0, 0, 0]]]},
                                 {"parts": [f"tail_fan_{k}" for k in range(5)], "channel": "rotation",
                                  "keys": [[0, [0, 0, 0]], [0.56, [-18, 0, 0]], [1.5, [-18, 0, 0]], [2.0, [0, 0, 0]]]},
                                 osc("head", "z", 3.0, 8, 0.0)],
                          lock=False)

# preen (3.0 s): turns its long neck round to its left arm, lifted a little, and combs the flight feathers with its
# bill in quick nibbles, then shakes out its plumage
L = 3.0
TURN = add(r("neck_0", 4, 30, 0), r("neck_1", 18, 30, 0), r("neck_2", 22, 18, 0), r("head", 20, 10, 10),
           side("arm_*", 1, -18, 0, 24), side("forearm_*", 1, -10))
NIB_O = add(TURN, r("jaw", 14), r("head", -4, 2, 0))
NIB_S = add(TURN, r("jaw", 0), r("head", 5, -2, 0))
SHAKE = add(r("crest", -18))
ANIM["preen"] = timeline(L, [(0.0, REST, None), (0.5, TURN, "ease"), (0.7, NIB_O, "out"), (0.82, NIB_S, "in"),
                             (0.94, NIB_O, "out"), (1.06, NIB_S, "in"), (1.18, NIB_O, "out"), (1.3, NIB_S, "in"),
                             (1.42, NIB_O, "out"), (1.54, NIB_S, "in"), (1.9, REST, "ease"), (2.2, SHAKE, "out"),
                             (3.0, REST, "ease")],
                         extra=[
                                {"part": "torso", "axis": "z", "keys": [[0, 0], [2.0, 0], [2.1, 5], [2.2, -5],
                                                                        [2.3, 4], [2.4, -4], [2.5, 2], [2.6, 0],
                                                                        [3.0, 0]], "ease": "linear"},
                                {"part": "neck_1", "axis": "y", "keys": [[0, 0], [2.0, 0], [2.1, -8], [2.2, 8],
                                                                         [2.3, -6], [2.4, 6], [2.5, 0], [3.0, 0]],
                                 "ease": "linear"},
                                {"parts": TAIL, "wave": {"axis": "z", "amp": 4, "cycles": 3, "lag": 0.08}},
                                blinks(L, (2.7,))],
                         lock=False)

# sit (loop): rests on its belly like a brooding bird, the legs folded under it (the shins along the ground), the
# arms folded against the chest with the blades tucked, the neck in a low curve, eyes half shut, breathing slowly
SIT_DROP = -15.0


def sit_pose(t):
    out = {"body": {"p": [0, SIT_DROP, 0]}}
    for s, n in SIDES:
        out.update(leg_pose(n, SIT_DROP, (0, 0.5, 5.0), tarsus_dir=(0, -0.12, 1.0), foot_turn=8))
    out = add(out, r("torso", -4), both("arm_*", -45, 0, -6), both("forearm_*", 30), both("hand_*", 10),
              claw_curl(20), r("neck_0", 34), r("neck_1", -24), r("neck_2", 18), r("head", 6), r("tail_0", 12),
              r("tail_1", 6), r("crest", 10), sc("eye_l", 0, -0.5, 0), sc("eye_r", 0, -0.5, 0))
    return out


ANIM["sit"] = {"length": 3.0, "loop": True, "tracks": sampled(3.0, sit_pose, fps=2, loop=True) + [
    osc("torso", None, [0.012, 0.025, 0.006], 1, ch="scale"),
    osc("belly", None, [0.04, 0.07, 0.01], 1, 0.1, ch="scale"),
    osc("head", "z", 2.0, 1, 0.2),
]}
spec = {
    "name": "Harvester",
    "description": "The Winterworks Harvester: a two-legged therizinosaur-like plant eater with a harvester for a "
                   "face (a broad scoop of a beak with comb ridges and horn tines) and long arms ending in huge "
                   "sickle claws fanned like a harvester's reel. Blue and purple plumage painted feather by "
                   "feather, a violet crest, banded flight and tail feathers, shaggy down on the thighs and neck. "
                   "Saddle and saddlebag chests are bones the game shows or hides. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "budget": {"tris": 2600, "colors": 96},
    "light": LIGHT,
    "brush": {"off": True},
    "defaults": {"paint": {"dither": 0.0}},
    "minecraft": {"fps": 12},
    "anim_ground_tolerance": 1.0,
    "render": {"background": "#2a2f3a", "hero": [-38, 16], "shadow": 0.5},
    "palette": {"ramps": RAMPS},
    "styles": STYLES,
    "parts": R.P,
    "animations": ANIM,
}

FEET = [p["id"] for p in R.P if p["id"].startswith(("foot_", "toe_", "hallux_"))]

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "harvester.json")
    finish(spec, out, feet=FEET, lock=False)
