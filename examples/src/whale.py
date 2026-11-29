"""Builds examples/whale.json and examples/whale_calf.json (the Whale and its calf; Winterworks, Tides & Treasures,
round 3: a natural sperm whale), plus their colour variants examples/variants/whale_{slate,blue,dusk,white}.json and
whale_calf_{slate,blue,dusk,white}.json.

    python examples/src/whale.py [examples]

A sperm whale with natural proportions, detailed and high-res: a massive, blunt, box-like head (a third of its
length) whose rounded snout overhangs a long, narrow lower jaw lined with conical teeth; the S-shaped blowhole at the
front left of the head; a small eye just above the corner of the mouth; a few short throat grooves; a deep body that
tapers smoothly to a laterally flattened tail stock with a low dorsal hump and a row of knuckles behind it; small
paddle flippers; a wide, swept-back horizontal fluke with a notch in the middle of its trailing edge. Prune-wrinkled
skin on the body (the head smoother), pale squid-sucker ring scars and long scratches on the head, barnacle crusts on
the snout, the jaw tip and the flukes, a paler belly and lower jaw.

**Smooth silhouettes from rotated cubes.** The hull is a chain of cross-section *stations* (an octagon each: a flat
top, upper and lower diagonals, sides, a belly) joined by tilted slabs, one slab per octagon edge, each a cube
rotated so its outer face runs from one station to the next. The body therefore tapers continuously, without steps
or stacked slabs; the snout's rounding and the tail's taper are just more stations. Every slab is a plain cuboid, so
the model exports 1:1 to a vanilla entity model.

**Colour variants** (one model, four textures; the parts never change, only the paint): `slate` (slate grey, the
default and `whale.png`), `blue` (deep blue-grey), `dusk` (dusk brown) and `white` (the rare white whale). Export the
variants with `--texture-only --name whale_<variant>` (and `whale_calf_<variant>`). No glow: a natural whale.

**The calf** (`whale_calf`, about 13.5 blocks long with its flukes): the same build at about a third of the size
with a calf's proportions: a shorter, rounder head, a short toothless jaw, bigger flippers, smoother, paler skin and
no scars or barnacles; the same bones, clips and locators (no deck).

Units are Minecraft pixels (16 per block) at **density 1** (one texel per pixel, like the blocks built on its deck).
Every box is whole pixels:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/whale.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/whale
    PYTHONHASHSEED=0 python -m lowpix mc export examples/variants/whale_blue.json --texture-only --name whale_blue ...

**The deck** (adult only). The back is flat at y = 96 (6 blocks above the belly) and 9 blocks wide (x -72..72) from
z = -148 to z = 188: 9 x 21 blocks, one flat plate (`deck_plate`) over the head and the body. The locator `deck` (a
bone on the body) sits on it at (0, 96, 20), the centre of the deck. Nothing stands on the deck: the blowhole is on
the snout's rounding in front of it, the dorsal hump behind it. Keep the deck on the `deck` bone's transform; swim and
idle move the body only a little.

Size: adult about 13.3 x 6.4 x 37.6 blocks with the flippers and flukes (the body 10 blocks wide at its widest);
calf about 4.8 x 2.2 x 13.5 blocks.

Contract (mods/winterworks/docs/OCEAN_UPDATE.md sections 8 and 12, ROUND_2.md section 7.7): bones body, head, jaw,
blowhole, fin_l, fin_r, fluke, tail_0, tail_1, tail_2, eye_l, eye_r; extra joints throat, fin_l_tip / fin_r_tip,
fluke_l / fluke_r, dorsal, rostrum; locators `deck` (adult), `spout` (the top of the blowhole) and `mouth` (inside the
mouth, between the jaw and the palate). Clips: swim 4.0 (calf 2.4), idle 6.0, sing 8.0 (loops), breathe 2.0 (spout
0.55-1.0 s), mouth_open 1.0 (ends open: hold the last frame), mouth_close 0.5, lunge 1.5 (gape 0.3-0.85 s, shut
about 1.05 s), shake 2.0 (rolls about 22 degrees). Part names from the earlier designs that are no longer drawn stay
as empty bones (name compatibility).
"""
import json
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (LIGHT, LR, M, ROOT, Rig, add, barnacle_cluster, dump, euler, keep_names, keys,  # noqa
                            marks, osc, pos, r, ramps, ring, sc, shake, timeline, wave)

DENSITY = 1

# ======================================================================= colour variants (same ramp names and sizes)
VARIANTS = {
    "slate": {"whale": ["#202329", "#282c33", "#31353d", "#3a3f47", "#444952", "#4f545d", "#5a5f68", "#666b73",
                        "#73787f", "#81858c"],
              "belly": ["#6d7178", "#7c8087", "#8b8f95", "#9a9ea3", "#a9adb1", "#b8bbbf", "#c7cacd"],
              "scar": ["#8f949a", "#a9adb2", "#c3c6ca", "#dcdee0"]},
    "blue": {"whale": ["#141c29", "#1a2333", "#202b3e", "#27344a", "#2e3d56", "#364763", "#3f5270", "#495d7c",
                       "#546989", "#617696"],
             "belly": ["#5b6b80", "#6a7a8f", "#7a8a9e", "#8a9aad", "#9babbc", "#acbbca", "#bdcbd8"],
             "scar": ["#8597ad", "#a0b0c3", "#bbc8d7", "#d6dfe9"]},
    "dusk": {"whale": ["#221a18", "#2b211e", "#352925", "#3f312c", "#4a3a34", "#55443d", "#614e46", "#6d5950",
                       "#79645a", "#866f65"],
             "belly": ["#7a6b62", "#887970", "#96877d", "#a4968b", "#b2a599", "#c0b4a8", "#cdc2b7"],
             "scar": ["#a39184", "#b9a99d", "#cfc1b6", "#e3d8cf"]},
    "white": {"whale": ["#6c6f73", "#7a7d81", "#888b8e", "#96999b", "#a4a7a8", "#b2b4b5", "#bfc1c1", "#cbcdcc",
                        "#d7d8d6", "#e2e3e0"],
              "belly": ["#c3c5c3", "#cdcfcc", "#d6d7d4", "#dfe0dc", "#e7e8e4", "#eff0ec", "#f6f6f3"],
              "scar": ["#8c8587", "#a19a9b", "#b6afb0", "#cbc5c5"]},
}
BASE_RAMPS = ramps("pupil",
                   # the inside of the mouth: pale pink-grey gums
                   gum=["#4a2c31", "#61383e", "#7a474d", "#93585d", "#ab6b6f", "#c08386"],
                   # teeth: ivory cones
                   tooth=["#7d7666", "#a59d89", "#cbc3ad", "#e8e1cc", "#f8f3e3"],
                   # barnacle crusts: chalky off-white over a dark base
                   barn=["#2e2d2a", "#4e4c46", "#73705f", "#9c9886", "#c4bfad", "#e2ded0"],
                   # the small dark eye's catch-light
                   glint=["#9fa4a8", "#dfe2e4"])


def ramp_set(variant):
    out = dict(BASE_RAMPS)
    out.update(VARIANTS[variant])
    return out


# ======================================================================= the hull: stations joined by tilted slabs
def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def octagon(st):
    """The 8 vertices (x, y), counter-clockwise seen from the front (+Z), of a station (yt, wt, yu, wu, yl, wl, yb,
    wb): a flat top at yt (half-width wt), the widest points wu at yu and wl at yl, a flat belly at yb (half-width
    wb)."""
    yt, wt, yu, wu, yl, wl, yb, wb = st
    return [(wt, yt), (-wt, yt), (-wu, yu), (-wl, yl), (-wb, yb), (wb, yb), (wl, yl), (wu, yu)]


EDGE_NAMES = ["top", "uq_r", "side_r", "lq_r", "low", "lq_l", "side_l", "uq_l"]


def slab(R, id, parent, a0, b0, a1, b1, T, style, over=(2.0, 2.0)):
    """A cuboid whose outer face runs from the edge a0-b0 (one station) to a1-b1 (the next): its local x along the
    edge, z along the hull, y outward; `T` thick (inward), lengthened by `over` (px) at each end so neighbouring
    slabs overlap and a bent joint never opens a gap. Returns None for a degenerate edge."""
    a0, b0, a1, b1 = (np.asarray(v, float) for v in (a0, b0, a1, b1))
    w0, w1 = np.linalg.norm(b0 - a0), np.linalg.norm(b1 - a1)
    if max(w0, w1) < 0.75:
        return None
    e = unit((b0 - a0) + (b1 - a1)) if w0 + w1 > 1e-6 else np.array((1.0, 0, 0))
    m0, m1 = (a0 + b0) / 2, (a1 + b1) / 2
    ln = m1 - m0
    L = float(np.linalg.norm(ln))
    lz = unit(ln - e * float(ln @ e))
    n = np.cross(lz, e)
    if n @ np.array((e[1], -e[0], 0)) < 0:          # the outward normal of a counter-clockwise edge is (dy, -dx)
        e = -e
        n = np.cross(lz, e)
    W = max(1, int(round((w0 + w1) / 2)))
    Lt = max(1, int(round(L + over[0] + over[1])))
    c = (m0 + m1) / 2 + lz * (over[1] - over[0]) / 2 - n * T / 2
    rot = euler(np.stack([e, n, lz], axis=1))
    return R.part(id, parent, [W, T, Lt], style, centre=c, wrot=rot)


def hull(R, prefix, parent, z0, st0, z1, st1, T, styles, skip=(), over=(2.0, 2.0), x0=0.0):
    """The slabs of one hull segment from station st0 at z0 to st1 at z1 (all parented to `parent`). `styles` maps
    an edge name to a style (default: styles['*']); `skip`: edge names left out (the deck plate covers the top)."""
    V0, V1 = octagon(st0), octagon(st1)
    made = []
    for k in range(8):
        name = EDGE_NAMES[k]
        if name in skip:
            continue
        a0 = (V0[k][0] + x0, V0[k][1], z0)
        b0 = (V0[(k + 1) % 8][0] + x0, V0[(k + 1) % 8][1], z0)
        a1 = (V1[k][0] + x0, V1[k][1], z1)
        b1 = (V1[(k + 1) % 8][0] + x0, V1[(k + 1) % 8][1], z1)
        p = slab(R, f"{prefix}_{name}", parent, a0, b0, a1, b1, T, styles.get(name, styles["*"]), over=over)
        if p is not None:
            made.append(p["id"])
    return made


def station_at(stations, z):
    """The station (interpolated) at z along a list of (z, station), z descending."""
    for (za, sa), (zb, sb) in zip(stations, stations[1:]):
        if zb <= z <= za:
            t = (za - z) / (za - zb)
            return tuple(a + (b - a) * t for a, b in zip(sa, sb))
    return stations[0][1] if z > stations[0][0] else stations[-1][1]


# ======================================================================= geometry
# adult stations: (z, (yt, wt, yu, wu, yl, wl, yb, wb), bone). The deck: yt 96, wt 72 from z 188 back to -148.
ADULT = [
    (218, (80, 46, 76, 54, 44, 52, 30, 26), "rostrum"),
    (208, (90, 62, 84, 70, 38, 67, 24, 34), "rostrum"),
    (188, (96, 72, 86, 76, 36, 74, 22, 40), "head"),
    (140, (96, 72, 86, 79, 33, 79, 21, 44), "head"),
    (80, (96, 72, 86, 81, 28, 81, 12, 48), "body"),
    (30, (96, 72, 85, 82, 26, 82, 2, 48), "body"),
    (-30, (96, 72, 84, 81, 26, 79, 0, 44), "body"),
    (-90, (96, 72, 84, 78, 30, 72, 8, 38), "body"),
    (-148, (96, 72, 82, 72, 38, 62, 22, 30), "tail_0"),
    (-196, (97, 48, 90, 52, 46, 46, 32, 22), "tail_1"),
    (-240, (91, 28, 85, 32, 50, 28, 40, 12), "tail_2"),
    (-278, (85, 13, 81, 16, 54, 15, 48, 7), "fluke"),
    (-300, (81, 6, 78, 9, 57, 9, 54, 4), None),
]
# the calf: a third the size, a rounder, shorter head, a deeper chest for its length; no deck
CALF = [
    (78, (27, 10, 24, 14, 16, 14, 13, 8), "rostrum"),
    (72, (33, 17, 30, 21, 13, 21, 9, 11), "rostrum"),
    (62, (37, 21, 33, 25, 10, 25, 6, 13), "head"),
    (44, (38, 22, 33, 27, 9, 27, 3, 14), "head"),
    (24, (38, 21, 33, 27, 8, 27, 0, 14), "body"),
    (4, (38, 20, 33, 26, 8, 26, 0, 13), "body"),
    (-18, (37, 18, 32, 24, 10, 22, 3, 11), "body"),
    (-40, (36, 14, 31, 18, 13, 16, 7, 8), "tail_0"),
    (-60, (34, 9, 30, 12, 16, 10, 11, 5), "tail_1"),
    (-76, (32, 5, 29, 7, 19, 6, 15, 3), "tail_2"),
    (-88, (30, 3, 28, 4, 21, 4, 18, 2), "fluke"),
    (-95, (29, 2, 28, 3, 22, 3, 20, 1), None),
]


def build(calf):
    R = Rig(density=DENSITY, bone_style="hide")
    part, bone, card = R.part, R.bone, R.card
    S = CALF if calf else ADULT
    k = 0.34 if calf else 1.0             # the calf's scale against the adult, for parts that are not stations
    T = 4 if calf else 10                 # slab thickness
    Tt = 3 if calf else 8                 # ... on the tail

    def q(v):
        return max(1, int(round(v)))

    # ------------------------------------------------ bones (pivots on the hull's centre line)
    def mid_y(z):
        st = station_at([(z_, s_) for z_, s_, _ in S], z)
        return round((st[0] + st[6]) / 2.0, 2)

    z_head, z_t0, z_t1, z_t2, z_fl = S[4][0], S[8][0], S[9][0], S[10][0], S[11][0]
    bone("body", None, at=(0, mid_y(20 * k), 20 * k))
    bone("head", "body", at=(0, mid_y(z_head), z_head))
    bone("rostrum", "head", at=(0, mid_y(S[2][0]), S[2][0]))
    bone("tail_0", "body", at=(0, mid_y(z_t0), z_t0))
    bone("tail_1", "tail_0", at=(0, mid_y(z_t1), z_t1))
    bone("tail_2", "tail_1", at=(0, mid_y(z_t2), z_t2))
    bone("fluke", "tail_2", at=(0, mid_y(z_fl), z_fl))

    # ------------------------------------------------ the hull
    st = {"*": "hide", "top": "back", "uq_r": "hide", "uq_l": "hide", "side_r": "flank", "side_l": "flank",
          "lq_r": "flank_low", "lq_l": "flank_low", "low": "belly"}
    head_st = {"*": "head", "top": "head_top", "side_r": "head", "side_l": "head", "lq_r": "head_low",
               "lq_l": "head_low", "low": "palate"}
    for i in range(len(S) - 1):
        (za, sa, ba), (zb, sb, _) = S[i], S[i + 1]
        styles = head_st if ba in ("head", "rostrum") else st
        deck = not calf and 188 >= za and zb >= -148
        tail = ba in ("tail_0", "tail_1", "tail_2", "fluke")
        hull(R, f"hull_{i}", ba, za, sa, zb, sb, Tt if tail else T, styles, skip=("top",) if deck else (),
             over=(2.0 * k + 0.5, 2.0 * k + 0.5) if not tail else (4.0 * k + 0.5, 1.0))
    # the front of the snout: a plate closing the last station
    zf, sf, _ = S[0]
    part("snout", "rostrum", [q(2 * sf[5] - 2), q(sf[0] - sf[6] - 4), q(8 * k)], "head",
         centre=(0, (sf[0] + sf[6]) / 2, zf - 4 * k))
    # the deck: one flat plate over the head and the body (adult); a flat back plate for the calf
    if not calf:
        part("deck_plate", "body", [144, 10, 336], "back", centre=(0, 91, 20))       # top y 96, z -148..188
        bone("deck", "body", at=(0, 96, 20))
    else:
        part("deck_plate", "body", [q(2 * S[4][1][1]), 3, q(S[2][0] - S[7][0])], "back",
             centre=(0, S[4][1][0] - 1.5, (S[2][0] + S[7][0]) / 2))
    # ------------------------------------------------ the blowhole: an S-shaped slit at the front left of the head
    BH = (16 * k, None, 199 * k if not calf else 71)
    bz = BH[2]
    by = station_at([(z_, s_) for z_, s_, _ in S], bz)[0]
    slope = -math.degrees(math.atan2(S[1][1][0] - S[2][1][0], S[1][0] - S[2][0]))   # the snout's rounding
    part("blowhole", "rostrum", [q(14 * k), 1, q(10 * k)], "blowhole", at=(BH[0], by, bz),
         centre=(BH[0], by - 0.25, bz), rot=(slope, 0, 0))
    bone("spout", "blowhole", at=(BH[0], by + 0.5, bz))
    # ------------------------------------------------ the lower jaw: long and narrow, lined with teeth
    if not calf:
        JAW = [(207, (20, 8, 19, 10, 13, 9, 10, 6)), (150, (20, 12, 19, 15, 11, 14, 7, 9)),
               (88, (20, 13, 19, 16, 10, 16, 6, 11))]
        hinge = (0, 18, 86)
    else:
        JAW = [(72, (9, 3, 8, 4, 6, 4, 5, 2)), (56, (9, 4, 8, 5, 5, 5, 4, 3)), (36, (9, 5, 8, 6, 4, 6, 3, 4))]
        hinge = (0, 8, 35)
    bone("jaw", "head", at=hinge)
    bone("jaw_bone", "jaw", at=hinge)
    for i in range(len(JAW) - 1):
        hull(R, f"jaw_{i}", "jaw", JAW[i][0], JAW[i][1], JAW[i + 1][0], JAW[i + 1][1], 3 if not calf else 2,
             {"*": "jaw", "top": "gums", "uq_r": "gums", "uq_l": "gums"}, over=(1.0, 1.0))
    jt = JAW[0][1]
    part("jaw_tip", "jaw", [q(2 * jt[3]), q(jt[0] - jt[6]), q(4 * k + 1)], "jaw",
         centre=(0, (jt[0] + jt[6]) / 2, JAW[0][0] - 2 * k))
    bone("mouth", "jaw", at=(0, 21, 168) if not calf else (0, 9, 58))
    if not calf:
        TEETH = tooth_row(84, 5, 6, 4)
        for s in (1, -1):
            card(f"teeth_{LR(s)}", "jaw", TEETH, "teeth", at=M((8.5, 19.5, 160), s), offset=(0, 2.5, 0), plane="yz",
                 rot=(0, 0, s * 8))
        card("teeth_front", "jaw", tooth_row(14, 5, 5, 4), "teeth", at=(0, 19.0, 207.5), offset=(0, 2.5, 0),
             plane="xy")
    # the throat: a few short grooves under the chest (painted), its own bone so it can swell
    bone("throat", "body", at=(0, 6 * (1 if not calf else 0.4), (90 if not calf else 30)))
    # ------------------------------------------------ eyes: small, painted flat just above the corner of the mouth
    EYE = (81, 40, 82) if not calf else (27, 15, 38)
    for s in (1, -1):
        bone(f"eye_{LR(s)}", "head", at=M(EYE, s))
    # ------------------------------------------------ flippers: small paddles behind the eyes
    for s in (1, -1):
        n = LR(s)
        if not calf:
            part(f"fin_{n}", "body", [34, 5, 24], "fin", at=M((76, 24, 62), s), offset=(s * 16, 0, -4),
                 rot=(-4, s * -52, s * -6))
            part(f"fin_{n}_tip", f"fin_{n}", [22, 4, 16], "fin", rel=(s * 32, 0, -4), offset=(s * 10, 0, -2),
                 rot=(0, s * -22, s * 4))
        else:
            part(f"fin_{n}", "body", [16, 3, 11], "fin", at=M((25, 10, 24), s), offset=(s * 7.5, 0, -1.5),
                 rot=(-4, s * -50, s * -8))
            part(f"fin_{n}_tip", f"fin_{n}", [10, 2, 8], "fin", rel=(s * 15, 0, -1.5), offset=(s * 4.5, 0, -1),
                 rot=(0, s * -20, s * 4))
    # ------------------------------------------------ the dorsal hump and the knuckles down the tail
    if not calf:
        part("dorsal", "tail_0", [26, 8, 34], "back", centre=(0, 95, -176))
        for s in (1, -1):
            part(f"dorsal_bevel_{LR(s)}", "dorsal", [8, 8, 34], "back", centre=M((11, 96, -176), s), rot=(0, 0, 45))
        part("dorsal_front", "dorsal", [22, 8, 8], "back", centre=(0, 96, -159), rot=(45, 0, 0))
        part("dorsal_back", "dorsal", [22, 8, 8], "back", centre=(0, 96, -193), rot=(45, 0, 0))
        KN = [("tail_1", -206, 92.5, 12), ("tail_1", -222, 89.5, 11), ("tail_2", -246, 85.5, 9), ("tail_2", -262, 82.5, 8)]
    else:
        part("dorsal", "tail_0", [10, 3, 12], "back", centre=(0, 35.0, -48))
        KN = [("tail_1", -64, 33.2, 5), ("tail_2", -72, 32.0, 4)]
    for i, (b, z, y, w) in enumerate(KN):
        part(f"knuckle_{i}", b, [w, max(2, q(4 * k)), q(8 * k + 1)], "back", centre=(0, y, z), rot=(45, 0, 0))
    # ------------------------------------------------ the flukes: wide, swept back, notched in the middle
    zf_, sf_, _ = S[-1]
    fy = (sf_[0] + sf_[6]) / 2
    if not calf:
        part("fluke_root", "fluke", [28, 6, 36], "fluke", centre=(0, fy, zf_ - 14))
        for s in (1, -1):
            n = LR(s)
            part(f"fluke_{n}", "fluke", [64, 6, 44], "fluke", at=M((10, fy, zf_ - 2), s), offset=(s * 32, 0, -17),
                 rot=(0, s * 14, 0))
            part(f"fluke_{n}_tip", f"fluke_{n}", [42, 5, 28], "fluke", rel=(s * 62, 0, -8), offset=(s * 19, 0, -9),
                 rot=(0, s * 19, 0))
    else:
        part("fluke_root", "fluke", [10, 3, 13], "fluke", centre=(0, fy, zf_ - 5))
        for s in (1, -1):
            n = LR(s)
            part(f"fluke_{n}", "fluke", [22, 3, 15], "fluke", at=M((4, fy, zf_), s), offset=(s * 11, 0, -6),
                 rot=(0, s * 14, 0))
            part(f"fluke_{n}_tip", f"fluke_{n}", [14, 2, 10], "fluke", rel=(s * 21, 0, -3), offset=(s * 6.5, 0, -3),
                 rot=(0, s * 19, 0))

    # names of the earlier designs that are not drawn any more (kept as empty bones for the mod's code)
    keep_names(R, {"torso": "body", "torso_b": "body", "torso_c": "body", "torso_m": "body", "skull": "head",
                   "skull_b": "head", "rostrum_b": "rostrum", "lip_up": "head", "splash_guard": "head",
                   "eye_patch_l": "head", "baleen_l": "head", "eye_patch_r": "head", "baleen_r": "head",
                   "jaw_front": "jaw", "jaw_b": "jaw", "chin": "jaw", "chin_barnacles_0": "jaw",
                   "chin_barnacles_1": "jaw", "chin_barnacles_2": "jaw", "fin_l_knob0": "fin_l",
                   "fin_l_knob1": "fin_l", "fin_l_knob2": "fin_l_tip", "fin_l_knob3": "fin_l_tip",
                   "fin_r_knob0": "fin_r", "fin_r_knob1": "fin_r", "fin_r_knob2": "fin_r_tip",
                   "fin_r_knob3": "fin_r_tip", "stock": "tail_0", "stock_b": "tail_0", "stock_c": "tail_0",
                   "peduncle": "tail_1", "peduncle_b": "tail_1", "keel_up": "tail_1", "keel_low": "tail_1",
                   "fluke_l_edge": "fluke_l", "fluke_r_edge": "fluke_r", "flank_l": "body", "flank_r": "body",
                   "flank_low_l": "body", "flank_low_r": "body", "flank_keel_l": "body", "flank_keel_r": "body",
                   "rump": "body", "rump_low": "body", "rump_keel": "body", "tail_bevel": "body",
                   "brow_bevel": "rostrum", "chin_bevel": "rostrum", "tail_stem": "tail_2", "teeth_l": "jaw",
                   "teeth_r": "jaw", "teeth_front": "jaw", "knuckle_0": "tail_1", "knuckle_1": "tail_1",
                   "knuckle_2": "tail_2", **({"deck": "body"} if not calf else {})})
    G = {"eye": EYE, "blow": (BH[0], by, bz), "k": k, "calf": calf, "stations": [(z_, s_) for z_, s_, _ in S],
         "jaw_z": JAW[-1][0], "front": S[0][0]}
    return R, G


def tooth_row(w, h, every, tooth_w):
    """Conical ivory teeth standing on the bottom row: each `tooth_w` wide at the root, a point at the top; the
    shaded side 'T', the lit side 't'."""
    rows = [["."] * w for _ in range(h)]
    for x0 in range(1, w - tooth_w + 1, every):
        for kk in range(h):
            half = (tooth_w - 1) * kk / (2.0 * (h - 1))
            c = x0 + (tooth_w - 1) / 2.0
            for x in range(x0, x0 + tooth_w):
                if abs(x - c) <= half + 0.01:
                    rows[kk][x] = "t" if x <= c else "T"
    return ["".join(r_) for r_ in rows]


# ======================================================================= paint
def paint(R, G, calf):
    k = G["k"] if not calf else 0.55        # pattern scale (the calf's texels are as big as the adult's)
    W = "world"
    # countershading: darker on the back, paler low on the flanks and under the belly (in world space, so it runs on
    # across every slab), soft mottling, prune wrinkles on the body
    CLOUD = {"id": "cloud", "op": "noise", "scale": 40.0 * k, "amount": 0.9, "space": W}
    MOTTLE = {"id": "mottle", "op": "patches", "scale": 9.0 * k, "threshold": 0.62, "shift": -0.8, "space": W}
    PALE = {"id": "pale", "op": "patches", "scale": 6.0 * k, "threshold": 0.7, "shift": 0.7, "space": W}
    WRINKLE = {"id": "wrinkle", "op": "stripes", "axis": "y", "period": 5.0 * k + 1, "width": 0.2, "shift": -0.9,
               "wobble": 4.0 * k + 0.5, "wobble_scale": 14.0 * k + 1, "space": W}
    WRINKLE_V = {"id": "wrinkle_v", "op": "stripes", "axis": [0, 0.35, 1], "period": 23.0 * k + 2, "width": 0.07,
                 "shift": -0.6, "wobble": 6.0 * k + 0.5, "wobble_scale": 11.0 * k + 1, "space": W}
    LOW = {"id": "low", "op": "band", "axis": "y", "from": -100, "to": 30 * k, "ramp": "belly", "tone": 2.6,
           "wobble": 6.0 * k, "wobble_scale": 30.0 * k, "space": W,
           "bevel": {"shadow": 1, "highlight": 0, "shadow_ramp": "whale", "shadow_shift": -0.8}}
    styles = {
        "hide": {"ramp": "whale", "tone": 5.4, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "dither": 0,
                 "layers": [CLOUD, MOTTLE, PALE, WRINKLE, WRINKLE_V]},
        "back": {"ramp": "whale", "tone": 5.2, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "dither": 0,
                 "layers": [CLOUD, MOTTLE, PALE]},
        "flank": {"ramp": "whale", "tone": 5.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "dither": 0,
                  "layers": [CLOUD, MOTTLE, PALE, WRINKLE, WRINKLE_V, LOW]},
        "flank_low": {"ramp": "whale", "tone": 5.8, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
                      "dither": 0, "layers": [CLOUD, MOTTLE, WRINKLE, LOW]},
        "belly": {"ramp": "belly", "tone": 2.8, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "dither": 0,
                  "layers": [CLOUD, dict(MOTTLE, shift=-0.6)]},
        # the head: smoother than the body, fewer wrinkles
        "head": {"ramp": "whale", "tone": 5.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "dither": 0,
                 "layers": [CLOUD, MOTTLE, PALE, dict(WRINKLE, period=11.0 * k + 1, width=0.1, shift=-0.7),
                            dict(LOW, to=24 * k)]},
        "head_top": {"ramp": "whale", "tone": 5.0, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
                     "dither": 0, "layers": [CLOUD, MOTTLE, PALE]},
        "head_low": {"ramp": "whale", "tone": 5.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
                     "dither": 0, "layers": [CLOUD, MOTTLE, dict(LOW, to=28 * k)]},
        # the head's underside over the jaw: pale skin, the palate pink-grey with tooth sockets
        "palate": {"ramp": "belly", "tone": 2.4, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "dither": 0,
                   "layers": [CLOUD]},
        "jaw": {"ramp": "belly", "tone": 2.4, "rim": {"light": 1, "dark": 1, "light_shift": 0.8, "dark_shift": -0.8},
                "brush": {"off": True}, "dither": 0, "layers": [CLOUD, dict(MOTTLE, shift=-0.5)]},
        "gums": {"ramp": "gum", "tone": 1.0, "rim": {"light": 0, "dark": 1, "dark_shift": -1.0}, "brush": {"off": True},
                 "dither": 0, "layers": [{"id": "ridges", "op": "stripes", "axis": "z", "period": 4.0 * k + 1,
                                          "width": 0.3, "shift": -0.8, "space": W}]},
        "fin": {"ramp": "whale", "tone": 5.0, "rim": {"light": 1, "dark": 1, "light_shift": 0.8, "dark_shift": -1.0},
                "brush": {"off": True}, "dither": 0,
                "layers": [CLOUD, MOTTLE, {"id": "pale_under", "op": "fill", "ramp": "belly", "tone": 2.0,
                                           "faces": ["bottom"]}]},
        "fluke": {"ramp": "whale", "tone": 4.8, "rim": {"light": 1, "dark": 1, "light_shift": 0.8, "dark_shift": -1.0},
                  "brush": {"off": True}, "dither": 0,
                  "layers": [CLOUD, MOTTLE, PALE,
                             {"id": "pale_under", "op": "fill", "ramp": "belly", "tone": 2.2, "faces": ["bottom"]},
                             {"id": "under_mottle", "op": "patches", "scale": 5.0 * k + 1, "threshold": 0.6,
                              "shift": -1.4, "faces": ["bottom"]}]},
        "blowhole": {"ramp": "whale", "tone": 4.6, "light": 0.8, "rim": {"light": 0, "dark": 0},
                     "brush": {"off": True}, "dither": 0},
        "teeth": {"ramp": "tooth", "tone": 3, "light": 0.1, "brush": {"off": True}, "dither": 0,
                  "rim": {"light": 0, "dark": 0}, "art_key": {"t": "tooth:4", "T": "tooth:2"}},
    }

    ex, ey, ez = G["eye"]
    bx, by, bz = G["blow"]
    rng = random.Random(7 if not calf else 9)

    def is_side(x, f, lim):
        return f == "top" and abs(x) > lim

    def eye(x, y, z, f):
        """A small dark eye with a pale lid ring and a catch-light, wrinkles fanning back from it."""
        if abs(x) < ex - 8 * k - 1 or f not in ("top",):
            return "."
        du, dv = (z - ez) / (k if calf else 1.0), (y - ey) / (k if calf else 1.0)
        dd = math.hypot(du * 0.8, dv)
        if dd < 2.2:
            return "h" if (du > 0.4 and dv > 0.4 and dd < 1.6) else "k"
        if dd < 3.6:
            return "e"
        if not calf and dd < 4.6 and dv > 0:
            return "E"
        if not calf and -16 < du < -4 and abs(dv - (du + 4) * 0.05 * (1 if int(-du) % 2 else -1)) < 0.5 and \
                abs(dv) < 4 and int(-du) % 3 == 0:
            return "w"
        return "."

    def blow(x, y, z, f):
        """The blowhole: an S-shaped dark slit, its lips a little paler."""
        u, v = (x - bx) / k, (z - bz) / k
        if abs(u) > 7 or abs(v) > 5:
            return "."
        s_ = 1.6 * math.sin(u * 0.55)
        if abs(v - s_) < 0.8:
            return "k"
        if abs(v - s_) < 1.8:
            return "e"
        return "."

    RINGS = [(rng.uniform(120, 205), rng.uniform(44, 84), rng.uniform(1.6, 3.0)) for _ in range(7)]
    SCR = [(rng.uniform(100, 200), rng.uniform(40, 90), rng.uniform(-0.4, 0.4), rng.uniform(14, 30))
           for _ in range(7)]
    BODY_SCR = [(-40, 62, 0.3, 46), (20, 72, -0.2, 40), (-100, 58, 0.25, 34), (70, 50, 0.35, 30)]

    def scars(x, y, z, f):
        """Pale squid-sucker ring scars and long scratches on the head's flanks and front (adult only)."""
        if calf or f != "top":
            return "."
        if abs(x) > 60:                       # the flanks: rings and scratches
            for zz, yy, rad in RINGS:
                dd = math.hypot(z - zz, y - yy)
                if rad - 0.55 < dd < rad + 0.4:
                    return "c"
            for zz, yy, sl, ln in SCR:
                du = zz - z
                if 0 <= du <= ln and abs(y - (yy + sl * du)) < 0.5:
                    return "c" if du < ln * 0.7 else "C"
            for zz, yy, sl, ln in BODY_SCR:
                du = zz - z
                if 0 <= du <= ln and abs(y - (yy + sl * du)) < 0.5:
                    return "C"
        elif z > 206:                          # the snout's front: a few rings
            for i_, (zz, yy, rad) in enumerate(RINGS[:4]):
                dd = math.hypot(x - (i_ * 22 - 33), y - yy)
                if rad - 0.6 < dd < rad + 0.45:
                    return "c"
        return "."

    def throat(x, y, z, f):
        """A few short throat grooves under the chest, a dark line beside each pale ridge."""
        zz0, zz1 = (30, 86) if not calf else (12, 30)
        if f != "top" or y > (16 if not calf else 6) or not (zz0 < z < zz1):
            return "."
        m = (abs(x) + 2) % (9 if not calf else 4)
        if m < 1:
            return "q"
        if m < 2:
            return "Q"
        return "."

    def palate(x, y, z, f):
        """The roof of the mouth: gum-pink with a row of tooth sockets each side, where the jaw closes."""
        if f != "top" or y > 32 * (1 if not calf else 0.4) + 1 or z < G["jaw_z"] - 2:
            return "."
        if abs(x) < (15 if not calf else 6):
            if not calf and 10 < abs(x) < 13 and int(z) % 6 < 2:
                return "o"
            return "g"
        return "."

    def mouth_line(x, y, z, f):
        """The mouth line: a dark groove along the head's lower edge, over the jaw, back to the corner of the mouth."""
        zz0 = (88 if not calf else 36)
        if f != "top" or z < zz0 or abs(x) < (15 if not calf else 6):
            return "."
        top = (23.5 if not calf else 9.5) + (0.0 if z > zz0 + 8 * k else (zz0 + 8 * k - z) * 0.6)
        return "m" if y < top else "."

    KEY = {"m": "whale:0", "k": "pupil:0", "h": "glint:1", "e": "whale:8", "E": "whale:3", "w": "whale:3", "c": "scar:1",
           "C": "scar:0", "q": "belly:6", "Q": "belly:1", "g": "gum:3", "o": "gum:0", "B": "barn:4", "O": "barn:5",
           "b": "barn:1", "r": "barn:3"}
    ids = [p_["id"] for p_ in R.P if p_.get("shape") == "box"]
    for pid in ids:
        if pid.startswith("hull_") and pid.endswith(("side_l", "side_r", "lq_l", "lq_r", "uq_l", "uq_r", "low")):
            marks(R, pid, lambda x, y, z, f: (eye(x, y, z, f) if eye(x, y, z, f) != "." else
                                              mouth_line(x, y, z, f) if mouth_line(x, y, z, f) != "." else
                                              throat(x, y, z, f) if throat(x, y, z, f) != "." else
                                              palate(x, y, z, f) if palate(x, y, z, f) != "." else
                                              scars(x, y, z, f)), KEY, faces=("top",))
        if pid.startswith("hull_") and pid.endswith("_top") or pid in ("snout", "blowhole"):
            marks(R, pid, lambda x, y, z, f: blow(x, y, z, f) if blow(x, y, z, f) != "." else scars(x, y, z, f),
                  KEY, faces=("top", "front"))
    # barnacle crusts (adult): the snout's front, the jaw's tip, the flukes and a flipper
    if not calf:
        CRUST = [("snout", "front", "top-left"), ("snout", "front", "bottom-right"), ("jaw_tip", "front", "center"),
                 ("fluke_l_tip", "top", "center"), ("fluke_r", "bottom", "center"), ("fin_l", "top", "top-right"),
                 ("fluke_root", "top", "center")]
        for i, (pid, face, at) in enumerate(CRUST):
            p_ = next(q_ for q_ in R.P if q_["id"] == pid)
            w = 12 if pid != "jaw_tip" else 10
            p_.setdefault("paint", {}).setdefault("stamps", []).append(
                {"face": face, "at": at, "art": barnacle_cluster(w, 6 if pid != "jaw_tip" else 5, seed=11 + i),
                 "key": {"b": "barn:3", "B": "barn:5", "o": "barn:0", "r": "barn:1"}})
    return styles


# ======================================================================= animation
def animate(calf):
    REST = {}
    TAIL = ["tail_0", "tail_1", "tail_2", "fluke"]
    u = 1.0 if not calf else 0.34

    def stroke(L, amp=1.0, cycles=1, phase=0.0):
        """The fluke beats up and down; the stroke travels back down the tail (overlap and follow-through), the body
        counter-pitches a touch."""
        return [wave(TAIL, "x", 6 * amp, cycles, lag=0.14, growth=1.45, phase=phase),
                osc("body", "x", -1.0 * amp, cycles, phase + 0.1), osc("head", "x", 0.6 * amp, cycles, phase + 0.2),
                osc("body", None, [0, 1.2 * amp * u, 0], cycles, phase + 0.35, ch="position")]

    A = {}
    # swim: slow, majestic fluke strokes (the calf's quicker), the flippers steering, a gentle roll
    L = 4.0 if not calf else 2.4
    A["swim"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True,
                         extra=stroke(L, 1.0 if not calf else 1.5, 1) + [
        osc("fin_l", "z", -6, 1, 0.2), osc("fin_r", "z", 6, 1, 0.2), osc("fin_l", "y", 4, 1, 0.45),
        osc("fin_r", "y", -4, 1, 0.45), osc("body", "z", 1.0, 1, 0.5), osc("fluke_l", "x", 5, 1, 0.3),
        osc("fluke_r", "x", 5, 1, 0.3)])
    # idle: hanging in the water: a lazy fluke drift, the flippers sculling slowly, the jaw shifting
    L = 6.0
    A["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=stroke(L, 0.35, 1) + [
        osc("fin_l", "x", 6, 1, 0.0), osc("fin_r", "x", 6, 1, 0.5), osc("fin_l_tip", "z", -5, 1, 0.15),
        osc("fin_r_tip", "z", 5, 1, 0.65), osc("jaw", "x", 1.5, 2, 0.3, bias=0.8), osc("body", "z", 0.8, 1, 0.1)])
    # breathe: it rises, the blowhole flares open (the spout: 0.55-1.0 s), the back arches, it settles again
    OPEN_HOLE = add(sc("blowhole", 0.5, 0, 0.6), pos("body", 0, 4.0 * u, 0), r("body", -2), r("tail_0", 3),
                    r("fluke", 6))
    A["breathe"] = timeline(2.0, [(0.0, REST, None),
                                  (0.45, add(pos("body", 0, 3.5 * u, 0), r("body", -1.5)), "ease"),
                                  (0.55, OPEN_HOLE, "out"), (1.0, OPEN_HOLE, "ease"),
                                  (1.25, add(sc("blowhole", -0.15, 0, -0.15), pos("body", 0, 2.0 * u, 0)), "ease"),
                                  (2.0, REST, "ease")],
                            extra=[shake("blowhole", 0.5, 1.0, [0.08, 0, 0.08], freq=12, ch="scale")])
    # mouth_open: the narrow jaw drops wide (ends open: the game holds the last frame)
    OPEN = add(r("jaw", 38), r("head", -2), r("fin_l", 0, 0, 6), r("fin_r", 0, 0, -6))
    A["mouth_open"] = timeline(1.0, [(0.0, REST, None), (0.15, add(r("jaw", -2), r("head", 1)), "ease"),
                                     (0.75, add(OPEN, r("jaw", 3)), "out"), (1.0, OPEN, "ease")])
    # mouth_close: from open, the jaw swings up and shuts with a small bounce
    A["mouth_close"] = timeline(0.5, [(0.0, OPEN, None), (0.3, add(r("jaw", -3), r("head", 1.0)), "in"),
                                      (0.4, r("jaw", 1.5), "ease"), (0.5, REST, "ease")])
    # lunge: a big fluke drive, the jaw gapes enormously, the throat swells with the gulp, the jaw slams shut
    DRIVE = add(r("tail_0", -6), r("tail_1", -8), r("fluke", -16), pos("body", 0, 0, -6.0 * u), r("body", 2))
    GAPE = add(r("jaw", 62), r("head", -5), sc("throat", 0.0, 0.5, 0.0), pos("body", 0, 1.0 * u, 18.0 * u),
               r("body", -3), r("tail_0", 5), r("tail_1", 8), r("fluke", 14), r("fin_l", 0, 10, 20),
               r("fin_r", 0, -10, -20))
    GULP = add(r("jaw", 0), sc("throat", 0.0, 0.7, 0.0), pos("body", 0, 0.5 * u, 22.0 * u), r("body", 2))
    A["lunge"] = timeline(1.5, [(0.0, REST, None), (0.3, DRIVE, "ease"), (0.7, GAPE, "out"), (0.85, GAPE, "ease"),
                                (1.05, GULP, "in"), (1.5, REST, "ease")],
                          extra=[ring("fluke", 0.7, 10, freq=3, decay=3, axis=0, end=1.5)])
    # shake: violent rolls side to side, the head wrenching, the tail thrashing and the fins flailing
    A["shake"] = timeline(2.0, [(0.0, REST, None), (2.0, REST, None)], extra=[
        shake("body", 0.05, 1.9, 22, freq=2.6, axis=2), shake("body", 0.1, 1.8, 6, freq=3.4, axis=1),
        shake("head", 0.15, 1.8, 5, freq=3.4, axis=1, phase=-1.0),
        shake("tail_0", 0.1, 1.9, 10, freq=3.0, axis=1), shake("tail_1", 0.15, 1.95, 14, freq=3.0, axis=1),
        shake("fluke", 0.2, 1.95, 16, freq=3.0, axis=0),
        shake("fin_l", 0.1, 1.9, 24, freq=3.0, axis=2), shake("fin_r", 0.1, 1.9, -24, freq=3.0, axis=2),
        shake("jaw", 0.3, 1.6, 8, freq=4.0, axis=0),
        shake("body", 0.05, 1.9, [0, 3.0 * u, 0], freq=5.2, ch="position")])
    # sing: gentle and expressive: the head lifts and lowers through each phrase, the flippers sweep like arms, the
    # jaw parts with every note, the fluke curls slowly, the whole body rolls a little
    L = 8.0
    A["sing"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=stroke(L, 0.3, 1, 0.2) + [
        osc("body", "x", -3.0, 1, 0.0), osc("head", "x", -1.5, 2, 0.1), osc("body", "z", 2.5, 1, 0.25),
        osc("fin_l", "z", -16, 2, 0.0), osc("fin_r", "z", 16, 2, 0.0), osc("fin_l", "y", 10, 1, 0.2),
        osc("fin_r", "y", -10, 1, 0.2), osc("fin_l_tip", "z", -10, 2, 0.1), osc("fin_r_tip", "z", 10, 2, 0.1),
        keys("jaw", "x", [[0, 0], [0.8, 0], [1.4, 9], [2.2, 9], [2.8, 1], [4.0, 0], [4.6, 12], [5.6, 12], [6.4, 2],
                          [7.2, 0], [8.0, 0]]),
        keys("throat", None, [[0, [0, 0, 0]], [0.8, [0, 0, 0]], [1.4, [0, 0.2, 0]], [2.2, [0, 0.22, 0]],
                              [2.8, [0, 0.03, 0]], [4.0, [0, 0, 0]], [4.6, [0, 0.28, 0]],
                              [5.6, [0, 0.3, 0]], [6.4, [0, 0.05, 0]], [7.2, [0, 0, 0]], [8.0, [0, 0, 0]]],
             ch="scale"),
        osc("fluke_l", "x", 6, 2, 0.3), osc("fluke_r", "x", 6, 2, 0.3)])
    for clip in A.values():
        clip["grounded"] = False
    return A


def make(calf, variant="slate"):
    R, G = build(calf)
    styles = paint(R, G, calf)
    name = "Whale Calf" if calf else "Whale"
    vname = "" if variant == "slate" else f" ({variant})"
    spec = {
        "name": name + vname,
        "description": ("The Winterworks whale calf: a baby sperm whale with natural proportions: a shorter, rounder "
                        "head, a short toothless jaw, big soft flippers, a smooth, pale, unscarred hide and little "
                        "flukes. The adult's bones and clips."
                        if calf else
                        "The Winterworks whale: a natural sperm whale built from rotated cubes: a massive blunt head "
                        "(a flat 9 x 21 block deck runs over the head and back), a long narrow toothed lower jaw, an "
                        "S-shaped blowhole, throat grooves, prune-wrinkled skin with squid-sucker scars and barnacle "
                        "crusts, a smooth taper to a dorsal hump and knuckles, small flippers and wide, swept, notched "
                        "flukes.")
                       + f" Colour variant: {variant}. Minecraft pixel units at density 1.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": DENSITY,
        "grounded": False,
        "budget": {"tris": 2200 if not calf else 2000, "colors": 64},
        "light": dict(LIGHT, ao_height=30.0 if not calf else 10.0),
        "minecraft": {"fps": 12},
        "render": {"background": "#1a4a63", "hero": [36, 22], "shadow": 0.4},
        "palette": {"ramps": ramp_set(variant)},
        "styles": styles,
        "parts": R.P,
        "animations": animate(calf),
    }
    return spec


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples")
    dump(make(False), os.path.join(out_dir, "whale.json"))
    dump(make(True), os.path.join(out_dir, "whale_calf.json"))
    vdir = os.path.join(out_dir, "variants")
    os.makedirs(vdir, exist_ok=True)
    for v in VARIANTS:
        for calf in (False, True):
            path = os.path.join(vdir, f"whale{'_calf' if calf else ''}_{v}.json")
            with open(path, "w") as fh:
                json.dump(make(calf, v), fh, indent=1)
    print("variants:", ", ".join(VARIANTS))
