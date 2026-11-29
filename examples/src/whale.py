"""Builds examples/whale.json and examples/whale_calf.json (the Whale and its calf; Winterworks, Tides & Treasures,
round 4: a real blue whale), plus their colour variants examples/variants/whale_{slate,blue,dusk,white}.json and
whale_calf_{slate,blue,dusk,white}.json.

    python examples/src/whale.py [examples]

**A blue whale**, built from many rotated boxes so it is smooth and streamlined (no flat-topped box hull): very long
and slender; a broad, flat, U-shaped head (seen from above) with a median ridge down the rostrum and a raised
**splash guard** in front of the two **blowholes**; a bowed lower jaw a little wider than the rostrum, the mouth line
running back to a small eye; the throat's **ventral pleats** running from the chin to the navel as groove lines; long,
slim, pointed flippers with pale undersides; a small dorsal fin far back; a deep, laterally flattened tail stock and a
broad, notched fluke. Mottled blue-grey skin dappled with light speckles, a paler belly, a few pale scars (orca rake
marks, cookie-cutter bites) and a few barnacle clusters (on the chin, a flipper and the flukes' trailing edges).

**How it is built.** The body is a chain of ring stations (16-sided superellipses: a flat broad top on the head,
round on the body, taller than wide on the tail stock) joined by tilted plates, one plate per ring edge per segment,
each a cuboid rotated so its outer face runs from one station to the next (sea_detail_kit.ring_hull). The rostrum
(flat-bottomed) and the lower jaw (flat-topped) are two hulls that meet at the mouth line; the body hull starts at the
corners of the mouth. The plates of each tail segment hang on that segment's bone, so the tail bends smoothly.

**The deck** (adult only). The back is shaped naturally (no flat plate). Gameplay makes the 9 x 21 deck an invisible
flat collision surface at the `deck` locator: on the centreline at the top of the back, over the back between the
blowholes (in front of it) and the dorsal fin (behind it). BACK_PROFILE (printed when this script runs) gives the
back's height on the centreline along the deck, so the deck can sit just above it.

**Colour variants** (one model, four textures; the parts never change, only the paint): `slate` (blue-grey, the
default and `whale.png`), `blue` (a deeper, bluer blue whale), `dusk` (dark steel blue with the yellowish
"sulphur-bottom" belly of diatoms) and `white` (the rare pale, almost albino whale). Export the variants with
`--texture-only --name whale_<variant>` (and `whale_calf_<variant>`). No glow.

**The calf** (`whale_calf`, about 14 blocks long with its flukes): the same build at about a third of the size with
a calf's cuter proportions: a bigger, rounder head, a chubbier body, bigger flippers, smoother skin with no scars or
barnacles; the same bones, clips and locators (no deck).

Units are Minecraft pixels (16 per block) at **density 1** (one texel per pixel, like the blocks built on its deck).
Every box is whole pixels:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/whale.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/whale
    PYTHONHASHSEED=0 python -m lowpix mc export examples/variants/whale_blue.json --texture-only --name whale_blue ...

Contract (mods/winterworks/docs/OCEAN_UPDATE.md sections 8 and 12, ROUND_2.md section 7.7): bones body, head, jaw,
blowhole, fin_l, fin_r, fluke, tail_0, tail_1, tail_2, eye_l, eye_r; extra joints throat, fin_l_tip / fin_r_tip,
fluke_l / fluke_r (+ `_tip`), dorsal, rostrum, jaw_bone; locators `deck` (adult), `spout` (the top of the blowholes)
and `mouth` (inside the mouth, on the jaw). Clips: swim 4.0 (calf 2.4), idle 6.0, sing 8.0 (loops), breathe 2.0
(spout 0.55-1.0 s), mouth_open 1.0 (ends open: hold the last frame), mouth_close 0.5, lunge 1.5 (gape 0.3-0.85 s,
shut about 1.05 s), shake 2.0 (rolls about 22 degrees). Part names from the earlier designs that are no longer drawn
stay as empty bones (name compatibility).
"""
import json
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (FINISH_LIGHT, LIGHT, whale_eye, LR, M, ROOT, Rig, add, barnacle_cluster, dump, euler, flat_eye,  # noqa
                            keep_names, keys, marks, osc, pos, r, ramps, ring, round_eye, sc, shake, timeline, wave)

DENSITY = 1

# ======================================================================= colour variants (same ramp names and sizes)
VARIANTS = {
    # blue-grey: the classic mottled blue whale in the water
    "slate": {"whale": ["#151c24", "#1b242e", "#212c38", "#283442", "#2f3d4c", "#374656", "#405060", "#4a5a6a",
                        "#556574", "#61707e", "#6e7c89", "#7c8994"],
              "belly": ["#56616b", "#66717a", "#77818a", "#889199", "#9aa2a9", "#acb3b9", "#bec4c9"],
              "speck": ["#7d8b97", "#93a0aa", "#aab5be", "#c3ccd2"],
              "scar": ["#8f9aa3", "#aab3ba", "#c5ccd1", "#dfe3e6"]},
    # a deeper, bluer blue whale
    "blue": {"whale": ["#0f1a28", "#132131", "#18283b", "#1e3045", "#243850", "#2b415b", "#334b66", "#3c5571",
                       "#46607c", "#516b87", "#5d7792", "#6b839d"],
             "belly": ["#4c5d70", "#5b6c7f", "#6b7b8e", "#7c8b9d", "#8e9cac", "#a0adbb", "#b3becb"],
             "speck": ["#6f86a0", "#8599b0", "#9eafc2", "#b9c7d5"],
             "scar": ["#8599ae", "#a1b1c2", "#bdc9d6", "#d9e1ea"]},
    # dark steel blue with a yellowish diatom-stained "sulphur-bottom" belly
    "dusk": {"whale": ["#10151b", "#151b22", "#1a222a", "#202932", "#26303a", "#2d3843", "#35404b", "#3e4954",
                       "#48525d", "#535d67", "#5f6872", "#6c747d"],
             "belly": ["#5c5a49", "#6d6a56", "#7e7a64", "#8f8a73", "#a09b83", "#b1ac95", "#c2bea8"],
             "speck": ["#69737e", "#7e8892", "#959ea7", "#aeb5bc"],
             "scar": ["#868e95", "#a1a8ae", "#bcc2c6", "#d8dcdf"]},
    # the rare pale whale: almost white, a faint blue-grey dapple, a pinkish pale belly
    "white": {"whale": ["#6f767b", "#7c8388", "#899095", "#969da1", "#a3a9ad", "#b0b6b9", "#bcc1c4", "#c7cbce",
                        "#d1d5d7", "#dadedf", "#e3e6e6", "#ebeded"],
              "belly": ["#bfb8b8", "#cac4c3", "#d5cfce", "#dfdad9", "#e8e4e3", "#f0eded", "#f7f5f4"],
              "speck": ["#d4d9db", "#dfe3e4", "#e9ecec", "#f3f5f5"],
              "scar": ["#a89da0", "#bbb1b3", "#cdc5c6", "#dfd9d9"]},
}
BASE_RAMPS = ramps("pupil",
                   # the inside of the mouth: pink-grey
                   gum=["#3f2629", "#553237", "#6c4046", "#844f55", "#9b6167", "#b2767b"],
                   # baleen plates: black horn with a pale bristly fringe
                   baleen=["#0d0d0f", "#18181b", "#252428", "#353338", "#5c5850", "#8c8677"],
                   # barnacle crusts: chalky off-white over a dark base
                   barn=["#2e2d2a", "#4e4c46", "#73705f", "#9c9886", "#c4bfad", "#e2ded0"],
                   glint=["#9fa4a8", "#e9ecee"],
                   # the eyes: dark brown-black
                   eyeb=["#140d0a", "#241811"])


def ramp_set(variant):
    out = dict(BASE_RAMPS)
    out.update(VARIANTS[variant])
    return out


# ======================================================================= geometry
# adult stations along the body: (z, top y, bottom y, half width, upper exponent). z runs from the snout tip (+300)
# back to the flukes' insertion (-300): 600 px = 37.5 blocks, 41 blocks with the flukes.
BODY = [
    (156, 82, 5, 54, 2.6), (120, 87, 2, 55, 2.4), (72, 90, 0, 55, 2.3), (24, 92, 0, 54, 2.2), (-24, 92, 2, 52, 2.2),
    (-72, 90, 6, 47, 2.2), (-120, 87, 13, 40, 2.2), (-162, 84, 20, 32, 2.1), (-198, 79, 27, 23, 2.0),
    (-234, 73, 34, 15, 2.0), (-264, 67, 40, 10, 2.0), (-285, 64, 44, 7, 2.0), (-300, 62, 46, 5, 2.0)]
# the rostrum (above the mouth line): flat, broad and U-shaped from above, flat underneath
ROSTRUM = [(300, 47, 18, 3.2), (293, 53, 34, 3.4), (281, 57, 43, 3.6), (258, 62, 49, 3.6), (226, 67, 52, 3.4),
           (189, 74, 53, 3.0), (150, 82, 54, 2.6)]
# the mouth line's height along the head (the rostrum's flat underside sits on the jaw's flat top)
MOUTH_Y = [(306, 37), (290, 35), (250, 33), (200, 33), (165, 35), (146, 39)]
# the lower jaw: bowed, a little wider than the rostrum, its tip just ahead of the rostrum's
JAW = [(306, 31, 18), (298, 25, 36), (283, 20, 46), (258, 15, 51), (226, 10, 54), (189, 6, 56), (146, 4, 56)]
Z_HEAD, Z_T0, Z_T1, Z_T2, Z_FL = 150, -148, -200, -250, -292


def interp(table, z, col=1):
    """Linear interpolation in a table of rows (z, ...) sorted by z descending."""
    for a, b in zip(table, table[1:]):
        if b[0] <= z <= a[0]:
            t = (a[0] - z) / (a[0] - b[0])
            return a[col] + (b[col] - a[col]) * t
    return table[0][col] if z > table[0][0] else table[-1][col]


def build(calf):
    R = Rig(density=DENSITY, bone_style="hide")
    part, bone, card = R.part, R.bone, R.card
    k = 0.36 if calf else 1.0             # the calf's scale against the adult
    cw = 1.18 if calf else 1.0            # ... and a chubbier, rounder calf
    T = 2 if calf else 4                  # plate thickness

    def S(v):
        return v * k

    def q(v):
        return max(1, int(round(v)))

    # the calf is stubbier: a shorter body (and a shorter tail) at the same girth, so its head looks bigger
    def Z(z):
        z = z * k
        if not calf:
            return z
        return z * 0.8 if z > S(-120) else S(-120) * 0.8 + (z - S(-120)) * 0.68   # stubbier, a shorter tail

    mouth = [(Z(z), S(y)) for z, y in MOUTH_Y]
    jaw_hinge_z = Z(146)

    # ------------------------------------------------ bones (pivots on the hull's centre line)
    def mid_y(z):
        return (interp([(Z(a), S(b)) for a, b, *_ in BODY], z) + interp([(Z(a), S(c)) for a, _, c, *_ in BODY], z)) / 2

    bone("body", None, at=(0, S(46), Z(0)))
    bone("head", "body", at=(0, S(46), Z(Z_HEAD)))
    bone("rostrum", "head", at=(0, S(60), Z(200)))
    bone("throat", "body", at=(0, S(40), Z(90)))
    for name, par, z in (("tail_0", "body", Z_T0), ("tail_1", "tail_0", Z_T1), ("tail_2", "tail_1", Z_T2),
                         ("fluke", "tail_2", Z_FL)):
        bone(name, par, at=(0, mid_y(Z(z)), Z(z)))

    # ------------------------------------------------ the body: Minecraft-style box sections stepping down the body
    # each section is three nested axis-aligned boxes (full width but cut in height, full height but narrower, and
    # one a little inside both: an octagon-like cross-section with clean stepped corners), one section per pair of
    # stations, so the body steps down in size toward the head and the tail like a vanilla mob's box chain
    def section(sid, parent, z0, z1, top, bot, hw, style, a=0.62, b=0.78, m=0.9):
        L = q(z0 - z1)
        H = top - bot
        cy = (top + bot) / 2.0
        c = (0, cy, (z0 + z1) / 2.0)
        made = [part(sid, parent, [q(2 * hw), q(a * H), L], style, centre=c)["id"],
                part(f"{sid}_y", sid, [q(2 * hw * b), q(H), L], style, centre=c)["id"],
                part(f"{sid}_m", sid, [q(2 * hw * m), q(H * m), L], style, centre=c)["id"]]
        return made

    def parent_at(z):
        if z > Z(Z_T0):
            return "body"
        if z > Z(Z_T1):
            return "tail_0"
        if z > Z(Z_T2):
            return "tail_1"
        if z > Z(Z_FL):
            return "tail_2"
        return "fluke"

    hull_ids, SECT = [], []                    # SECT: (z0, z1, top, bot, half width, core id) of each section
    for i, ((za, ta, ba, wa, _), (zb, tb, bb, wb, _)) in enumerate(zip(BODY, BODY[1:])):
        z0, z1 = Z(za), Z(zb)
        top, bot, hw = S((ta + tb) / 2), S((ba + bb) / 2), S((wa + wb) / 2) * cw
        sid = f"sec_{i}"
        hull_ids += section(sid, parent_at((z0 + z1) / 2), z0, z1, top, bot, hw,
                            "hide" if zb > -150 else "tail_skin")
        SECT.append((z0, z1, top, bot, hw, sid))
        # the pleated throat: its own box under the chest (it balloons when the whale lunge-feeds)
        if za <= 156 and zb >= 0:
            pid = f"throat_{i}"
            part(pid, "throat", [q(2 * hw * 0.72), q(S(8)), q(z0 - z1)], "pleats",
                 centre=(0, bot + S(3.5), (z0 + z1) / 2))
            hull_ids.append(pid)
    # the rostrum: broad, flat and U-shaped from above, stepping down to the snout, flat underneath on the mouth line
    for i, ((za, ta, wa, _), (zb, tb, wb, _)) in enumerate(zip(ROSTRUM, ROSTRUM[1:])):
        z0, z1 = Z(za), Z(zb)
        my = (interp(mouth, z0) + interp(mouth, z1)) / 2
        top, hw = S((ta + tb) / 2), S((wa + wb) / 2) * cw
        sid = f"ros_{i}"
        hull_ids += section(sid, "rostrum" if z1 > Z(200) else "head", z0, z1, top, my, hw, "head", a=0.7, b=0.86,
                            m=0.94)
        SECT.append((z0, z1, top, my, hw, sid))
        # the median ridge down the rostrum, one low step per section
        part(f"ridge_{i}", sid, [q(S(6)), q(S(2)), q(z0 - z1)], "head_top", centre=(0, top + S(1) - 0.5,
                                                                                    (z0 + z1) / 2))
    # the lower jaw: bowed a little wider than the rostrum, flat on top (the closed mouth), pleated underneath
    bone("jaw", "head", at=(0, interp(mouth, jaw_hinge_z), jaw_hinge_z))
    bone("jaw_bone", "jaw", at=(0, interp(mouth, jaw_hinge_z), jaw_hinge_z))
    for i, ((za, ba, wa), (zb, bb, wb)) in enumerate(zip(JAW, JAW[1:])):
        z0, z1 = Z(za), Z(zb)
        my = (interp(mouth, z0) + interp(mouth, z1)) / 2
        bot, hw = S((ba + bb) / 2), S((wa + wb) / 2) * cw
        hull_ids += section(f"jaw_{i}", "jaw", z0, z1, my, bot, hw, "jaw", a=0.66, b=0.84, m=0.93)
    bone("mouth", "jaw", at=(0, S(28), Z(230)))
    # baleen: black plates with a pale fringe hanging from the rostrum, hidden in the closed jaw
    if not calf:
        for s in (1, -1):
            n = LR(s)
            card(f"baleen_{n}", "head", baleen_art(120, 12, seed=3 + s), "baleen",
                 at=M((40, interp(mouth, Z(220)) - 6.5, Z(220)), s), plane="yz", rot=(0, s * -8, 0))

    # ------------------------------------------------ the head's top: splash guard and blowholes, on the steps
    def sect_at(z):
        """The section (z0, z1, top, bottom, half width, core id) that spans z (the topmost where two overlap)."""
        cands = [s_ for s_ in SECT if s_[1] <= z <= s_[0]]
        return max(cands, key=lambda s_: s_[2]) if cands else SECT[0]

    zg = Z(194)
    sg = sect_at(zg)
    part("splash_guard", "head", [q(S(22)), q(S(4)), q(S(8))], "head_top", centre=(0, sg[2] + S(2) - 0.5, zg))
    part("splash_guard_lip", "splash_guard", [q(S(14)), q(S(2)), q(S(6))], "head_top",
         centre=(0, sg[2] + S(4.5) - 0.5, zg - S(1)))
    zb = Z(180)
    yb = sect_at(zb)[2]
    part("blowhole", "head", [q(S(16)), 1, q(S(10))], "blowhole", at=(0, yb, zb), centre=(0, yb + 0.5, zb))
    bone("spout", "blowhole", at=(0, yb + 1.0, zb))

    # ------------------------------------------------ eyes: small, just above and behind the corner of the mouth,
    # painted flat on the side of the section there
    # (round 5: small and low, just above and behind the corner of the mouth, on the jaw line)
    se = sect_at(Z(138))
    EYE = (q(2 * se[4]) / 2.0, interp(mouth, Z(146)) + max(S(4.5), 3.0), Z(138))     # on the core box's side
    EYE_PART = se[5]
    for s in (1, -1):
        bone(f"eye_{LR(s)}", "head", at=M(EYE, s))

    # ------------------------------------------------ flippers: long, slim and pointed, low behind the mouth
    for s in (1, -1):
        n = LR(s)
        f = 1.3 if calf else 1.0
        sh = M((S(46) * cw, S(24), Z(112)), s)
        part(f"fin_{n}", "body", [q(S(36) * f), q(S(5)), q(S(17) * f)], "fin", at=sh,
             offset=(s * S(17) * f, 0, -S(1)), rot=(-6, s * 26, s * -22))
        part(f"fin_{n}_tip", f"fin_{n}", [q(S(34) * f), q(S(4)), q(S(12) * f)], "fin",
             rel=(s * S(34) * f, 0, -S(2)), offset=(s * S(16) * f, 0, -S(1)), rot=(0, s * 10, 0))
        part(f"fin_{n}_point", f"fin_{n}_tip", [q(S(16) * f), q(S(3)), q(S(6) * f)], "fin",
             rel=(s * S(32) * f, 0, -S(1)), offset=(s * S(7) * f, 0, -S(0.5)), rot=(0, s * 10, 0))

    # ------------------------------------------------ the small dorsal fin, far back: two stepped boxes
    zd = Z(-185)
    ytop = sect_at(zd)[2]
    part("dorsal", "tail_0", [q(S(5)), q(S(6)), q(S(24))], "back", centre=(0, ytop + S(3) - 0.5, zd))
    part("dorsal_tip", "dorsal", [q(S(4)), q(S(6)), q(S(12))], "back", centre=(0, ytop + S(8) - 0.5, zd - S(5)),
         rot=(30, 0, 0))

    # ------------------------------------------------ the flukes: broad, swept back, notched in the middle
    zf = Z(-296)
    fy = mid_y(zf)
    part("fluke_root", "fluke", [q(S(26)), q(S(6)), q(S(28))], "fluke", centre=(0, fy, zf - S(10)))
    for s in (1, -1):
        n = LR(s)
        part(f"fluke_{n}", "fluke", [q(S(58)), q(S(5)), q(S(36))], "fluke", at=M((S(8), fy, zf - S(4)), s),
             offset=(s * S(29), 0, -S(14)), rot=(0, s * 22, 0))
        part(f"fluke_{n}_tip", f"fluke_{n}", [q(S(36)), q(S(4)), q(S(20))], "fluke", rel=(s * S(56), 0, -S(10)),
             offset=(s * S(16), 0, -S(5)), rot=(0, s * 24, 0))

    # names of the earlier designs that are not drawn any more (kept as empty bones for the mod's code)
    keep_names(R, {"torso": "body", "torso_b": "body", "torso_c": "body", "torso_m": "body", "skull": "head",
                   "skull_b": "head", "rostrum_b": "rostrum", "lip_up": "head", "eye_patch_l": "head",
                   "eye_patch_r": "head", "baleen_l": "head", "baleen_r": "head",
                   "jaw_front": "jaw", "jaw_b": "jaw", "jaw_tip": "jaw", "chin_barnacles_0": "jaw",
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
                   "knuckle_2": "tail_2", "knuckle_3": "tail_2", "deck_plate": "body", "dorsal_front": "dorsal",
                   "dorsal_back": "dorsal", "dorsal_bevel_l": "dorsal", "dorsal_bevel_r": "dorsal"})
    # the deck (adult): on the centreline at the top of the back, between the blowholes and the dorsal fin
    axis = sorted([(Z(z), S((t + b) / 2)) for z, t, b, *_ in BODY if z < 150]
                  + [(Z(z), (S(t) + S(interp([(a, c) for a, c, _ in JAW], z))) / 2) for z, t, *_ in ROSTRUM],
                  reverse=True)
    G = {"eye": EYE, "eye_part": EYE_PART, "blow": (0, yb, zb), "k": k, "calf": calf, "mouth": mouth,
         "hull": hull_ids, "axis": axis, "deck": None, "profile": None}
    if not calf:
        z_front, z_back = 166.0, -170.0              # 336 px = 21 blocks
        # the back's height on the centreline under the middle of each of the deck's 21 block rows (front first)
        prof = [(z_front - 8 - 16 * j, sect_at(z_front - 8 - 16 * j)[2]) for j in range(21)]
        deck_y = max(y for _, y in prof)
        bone("deck", "body", at=(0, deck_y, (z_front + z_back) / 2))
        G["deck"] = (0.0, deck_y, (z_front + z_back) / 2)
        G["profile"] = prof
    return R, G


def baleen_art(w, h, seed=0):
    """Baleen: a row of black horn plates hanging from the roof of the mouth, longest in the middle, each ending in
    a pale bristly fringe ('f'); 'b' the plate, 'B' its lit edge."""
    rng = random.Random(seed)
    rows = [["."] * w for _ in range(h)]
    for x in range(w):
        u = x / max(w - 1, 1)
        L = max(2, int(round(h * (0.45 + 0.55 * math.sin(math.pi * u)) * rng.uniform(0.85, 1.0))))
        for yy in range(L):
            rows[yy][x] = "f" if yy >= L - 2 else ("B" if x % 3 == 0 else "b")
    return ["".join(r_) for r_ in rows]


# ======================================================================= paint
def paint(R, G, calf):
    k = G["k"] if not calf else 0.55        # pattern scale (the calf's texels are as big as the adult's)
    W = "world"
    S = G["k"]
    # round 5 (polished): no airbrushed noise. Blue-grey skin lit from above (lit backs, shaded flanks, darker
    # undersides), a crisp 1-px highlight along every lit box edge and a darker edge on the others; the blue whale's
    # dapple as clean clusters in world space (so it runs on across every box): broad darker clouds, paler mottles
    # with a 1-px shadow on their far side, and small pale freckles; a pale belly with a wavy, bevelled edge
    DARK = {"id": "dark", "op": "patches", "scale": 16.0 * k + 2, "threshold": 0.6, "shift": -0.9, "space": W}
    MOTTLE = {"id": "mottle", "op": "patches", "scale": 6.0 * k + 1.5, "threshold": 0.62, "shift": 1.1, "space": W,
              "bevel": {"shadow": 1, "highlight": 0, "shadow_shift": -0.9}}
    SPECK = {"id": "speck", "op": "patches", "scale": 2.4, "threshold": 0.83, "shift": 1.6, "space": W}
    LOW = {"id": "low", "op": "band", "axis": "y", "from": -100, "to": 22 * S, "ramp": "belly", "tone": 3.0,
           "space": W, "wobble": 0.08, "wobble_scale": 30.0 * k + 4,
           "bevel": {"shadow": 1, "highlight": 0, "shadow_ramp": "whale", "shadow_shift": -0.6}}
    UNDER = {"id": "under", "op": "fill", "ramp": "belly", "tone": 2.8, "faces": ["bottom"]}
    # the dapple runs on over the pale belly too: small darker blotches after the belly band
    DAPPLE = {"id": "dapple", "op": "patches", "scale": 5.0 * k + 1.5, "threshold": 0.68, "shift": -0.9, "space": W}
    NONE = {"light": 0, "dark": 0}
    EDGE = {"light": 1, "dark": 1, "light_shift": 1.0, "dark_shift": -0.8}
    skin = (lambda tone, *layers, light=1.0: {"ramp": "whale", "tone": tone, "light": light, "rim": EDGE,
                                              "brush": {"off": True}, "dither": 0, "layers": list(layers)})
    styles = {
        "hide": skin(5.6, DARK, MOTTLE, SPECK, LOW, DAPPLE, UNDER),
        "tail_skin": skin(5.4, DARK, MOTTLE, SPECK, dict(LOW, to=40 * S), DAPPLE, UNDER),
        "back": skin(5.0, DARK, MOTTLE, SPECK),
        "flank_low": skin(6.0, MOTTLE, SPECK, LOW),
        "belly": {"ramp": "belly", "tone": 3.2, "light": 0.6, "rim": EDGE, "brush": {"off": True}, "dither": 0,
                  "layers": [dict(DARK, shift=-0.5)]},
        "head": skin(5.4, DARK, MOTTLE, SPECK, dict(LOW, to=26 * S),
                     {"id": "roof", "op": "fill", "ramp": "gum", "tone": 0.6, "faces": ["bottom"]}),
        "head_top": skin(5.0, MOTTLE, SPECK),
        # inside the mouth (seen only when it opens): the plates' edges at the closed mouth line stay dark skin
        "palate": {"ramp": "whale", "tone": 1.0, "light": 0, "rim": NONE, "brush": {"off": True}, "dither": 0,
                   "layers": [{"id": "roof", "op": "fill", "ramp": "gum", "tone": 0.6, "faces": ["top"]}]},
        "mouth_floor": {"ramp": "whale", "tone": 1.0, "light": 0, "rim": NONE, "brush": {"off": True}, "dither": 0,
                        "layers": [{"id": "floor", "op": "fill", "ramp": "gum", "tone": 1.4, "faces": ["top"]},
                                   {"id": "tongue", "op": "band", "axis": "x", "from": -0.4, "to": 0.4, "shift": 1.0,
                                    "faces": ["top"]}]},
        "jaw": skin(5.8, MOTTLE, SPECK, dict(LOW, to=26 * S), UNDER,
                    {"id": "floor", "op": "band", "axis": "x", "from": -0.86, "to": 0.86, "ramp": "gum", "tone": 1.4,
                     "faces": ["top"]}),
        "pleats": {"ramp": "belly", "tone": 3.4, "light": 0.6, "rim": EDGE, "brush": {"off": True}, "dither": 0},
        "fin": {"ramp": "whale", "tone": 5.4, "light": 0.9, "rim": EDGE,
                "brush": {"off": True}, "dither": 0,
                "layers": [MOTTLE, SPECK,
                           {"id": "pale_under", "op": "fill", "ramp": "belly", "tone": 4.6, "faces": ["bottom"]},
                           {"id": "pale_edge", "op": "band", "axis": "z", "from": 0.55, "to": 1.01, "ramp": "belly",
                            "tone": 4.0, "faces": ["top", "front"]}]},
        "fluke": {"ramp": "whale", "tone": 5.0, "light": 0.9, "rim": EDGE,
                  "brush": {"off": True}, "dither": 0,
                  "layers": [DARK, MOTTLE, SPECK,
                             {"id": "pale_under", "op": "fill", "ramp": "belly", "tone": 3.0, "faces": ["bottom"]},
                             {"id": "under_mottle", "op": "patches", "scale": 4.0 * k + 1, "threshold": 0.6,
                              "shift": -1.4, "faces": ["bottom"]}]},
        "blowhole": {"ramp": "whale", "tone": 4.6, "light": 0.8, "rim": EDGE, "brush": {"off": True}, "dither": 0},
        "baleen": {"ramp": "baleen", "tone": 1, "light": 0, "brush": {"off": True}, "dither": 0,
                   "art_key": {"b": "baleen:1", "B": "baleen:3", "f": "baleen:5"}},
    }

    hull = set(G["hull"])
    mouth = G["mouth"]
    ex, ey, ez = G["eye"]
    bx, by, bz = G["blow"]
    rng = random.Random(7 if not calf else 9)

    axis = G["axis"]

    def pleats(x, y, z, f):
        """The ventral pleats: groove lines running from the chin back to the navel, evenly spaced round the throat
        (by arc length round the body's axis), a dark groove beside each pale ridge; they fan out up the sides to
        about the flippers and end in a soft point at the navel."""
        if f in ("front", "back") or z < 0:
            return "."
        cy = interp(axis, z)
        dy = y - cy
        th = math.atan2(dy, abs(x))                  # -pi/2 under the belly, 0 on the flank
        if th > -0.42:
            return "."
        s_ = math.hypot(x, dy) * (th + math.pi / 2)  # arc length from the midline
        zz = z / max(S, 1e-6)
        if zz < 60 and s_ / max(S, 0.4) > (zz / 60.0) * 40 + 2:
            return "."
        m = (s_ / max(S, 0.5)) % (4.0 if not calf else 3.0)
        if m < 1.0:
            return "q"
        if m < 2.0:
            return "Q"
        return "."

    def mouth_line(x, y, z, f):
        """The mouth line: a dark seam along the jaw's upper edge, curving up behind to the corner of the mouth."""
        if f not in ("left", "right"):
            return "."
        my = 0.0
        for (za, ya), (zb_, yb_) in zip(mouth, mouth[1:]):
            if zb_ <= z <= za:
                my = ya + (yb_ - ya) * (za - z) / (za - zb_)
        if my and abs(y - my) < 0.9 and abs(x) > 6 * S:
            return "m"
        return "."

    def blow(x, y, z, f):
        """The two blowholes: dark slits side by side, behind the splash guard, their lips paler."""
        for s in (1, -1):
            u, v = (x - s * 3.0 * S - s * 0.5) / max(S, 0.4), (z - bz) / max(S, 0.4)
            if abs(v) < 4.5 and abs(u - 0.25 * v * s) < 0.9:
                return "k"
            if abs(v) < 5.5 and abs(u - 0.25 * v * s) < 1.9:
                return "e"
        return "."

    RAKES = [(rng.uniform(-80, 60), rng.uniform(48, 66), rng.uniform(-0.12, -0.05), rng.uniform(50, 70))
             for _ in range(2)]
    BITES = [(rng.uniform(-170, 20), rng.uniform(34, 76)) for _ in range(4)]

    def scars(x, y, z, f):
        """A few pale scars on the flanks: orca rake marks (three parallel lines) and oval cookie-cutter bites."""
        if calf or f not in ("left", "right", "top") or abs(x) < 25:
            return "."
        for zz, yy, sl, ln in RAKES:
            du = zz - z
            if 0 <= du <= ln:
                for j in range(3):
                    if abs(y - (yy + j * 2.0 + sl * du)) < 0.45:
                        return "C"
        for zz, yy in BITES:
            d = math.hypot((z - zz) / 1.6, y - yy)
            if 1.3 < d < 2.1:
                return "c"
        return "."

    KEY = {"m": "whale:0", "k": "pupil:0", "e": "whale:3", "c": "scar:2", "C": "scar:1", "q": "belly:0",
           "Q": "belly:5", "W": "glint:1", "p": "pupil:0"}
    for p_ in R.P:
        pid = p_["id"]
        if p_.get("shape") != "box":
            continue
        if pid in hull:
            marks(R, pid, lambda x, y, z, f: (mouth_line(x, y, z, f) if mouth_line(x, y, z, f) != "." else
                                              pleats(x, y, z, f) if pleats(x, y, z, f) != "."
                                              else scars(x, y, z, f)), KEY, faces=("left", "right", "top", "bottom"))
        if pid == "blowhole":
            marks(R, pid, blow, KEY, faces=("top",))
    # the eye (round 5): small, dark and calm, set low and far back just above the corner of the mouth, in a slightly
    # darker patch of skin with a subtle lid crease, one tiny highlight; painted flat
    flat_eye(R, G["eye_part"], (ex, ey, ez), whale_eye(4, 3) if not calf else whale_eye(3, 2),
             {"d": "whale:3", "c": "whale:1", "p": "eyeb:0", "W": "glint:0", "l": "whale:4"})
    # barnacle crusts (adult): the chin, a flipper and the flukes' trailing edges
    if not calf:
        CRUST = [("jaw_0", "front", "center", 12, 5), ("fin_l_tip", "top", "top-right", 10, 5),
                 ("fluke_l_tip", "top", "bottom-left", 12, 6), ("fluke_r", "top", "bottom-right", 12, 6),
                 ("fluke_root", "top", "bottom", 10, 5)]
        for i, (pid, face, at, w, h) in enumerate(CRUST):
            p_ = next(q_ for q_ in R.P if q_["id"] == pid)
            p_.setdefault("paint", {}).setdefault("stamps", []).append(
                {"face": face, "at": at, "art": barnacle_cluster(w, h, seed=11 + i),
                 "key": {"b": "barn:3", "B": "barn:5", "o": "barn:0", "r": "barn:1"}})
    return styles


# ======================================================================= animation
def animate(calf):
    REST = {}
    TAIL = ["tail_0", "tail_1", "tail_2", "fluke"]
    u = 1.0 if not calf else 0.36

    def stroke(L, amp=1.0, cycles=1, phase=0.0):
        """The fluke beats up and down; the stroke travels back down the tail (overlap and follow-through), the body
        counter-pitches a touch."""
        return [wave(TAIL, "x", 6 * amp, cycles, lag=0.14, growth=1.45, phase=phase),
                osc("body", "x", -0.8 * amp, cycles, phase + 0.1), osc("head", "x", 0.5 * amp, cycles, phase + 0.2),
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
        osc("fin_r_tip", "z", 5, 1, 0.65), osc("jaw", "x", 1.0, 2, 0.3, bias=0.5), osc("body", "z", 0.8, 1, 0.1)])
    # breathe: it rises, the blowholes flare open (the spout: 0.55-1.0 s), the back arches, it settles again
    OPEN_HOLE = add(sc("blowhole", 0.4, 0, 0.6), pos("body", 0, 4.0 * u, 0), r("body", -2), r("tail_0", 3),
                    r("fluke", 6))
    A["breathe"] = timeline(2.0, [(0.0, REST, None),
                                  (0.45, add(pos("body", 0, 3.5 * u, 0), r("body", -1.5)), "ease"),
                                  (0.55, OPEN_HOLE, "out"), (1.0, OPEN_HOLE, "ease"),
                                  (1.25, add(sc("blowhole", -0.15, 0, -0.15), pos("body", 0, 2.0 * u, 0)), "ease"),
                                  (2.0, REST, "ease")],
                            extra=[shake("blowhole", 0.5, 1.0, [0.08, 0, 0.08], freq=12, ch="scale")])
    # mouth_open: the broad lower jaw drops (ends open: the game holds the last frame), the baleen showing
    OPEN = add(r("jaw", 30), r("head", -3), sc("throat", 0, 0.08, 0), r("fin_l", 0, 0, 6), r("fin_r", 0, 0, -6))
    A["mouth_open"] = timeline(1.0, [(0.0, REST, None), (0.15, add(r("jaw", -2), r("head", 1)), "ease"),
                                     (0.75, add(OPEN, r("jaw", 3)), "out"), (1.0, OPEN, "ease")])
    # mouth_close: from open, the jaw swings up and shuts with a small bounce
    A["mouth_close"] = timeline(0.5, [(0.0, OPEN, None), (0.3, add(r("jaw", -3), r("head", 1.0)), "in"),
                                      (0.4, r("jaw", 1.5), "ease"), (0.5, REST, "ease")])
    # lunge: a big fluke drive, the jaw gapes enormously, the pleated throat balloons with the gulp, the jaw shuts
    DRIVE = add(r("tail_0", -6), r("tail_1", -8), r("fluke", -16), pos("body", 0, 0, -6.0 * u), r("body", 2))
    GAPE = add(r("jaw", 52), r("head", -5), sc("throat", 0.0, 0.18, 0.0), pos("body", 0, 1.0 * u, 18.0 * u),
               r("body", -3), r("tail_0", 5), r("tail_1", 8), r("fluke", 14), r("fin_l", 0, 10, 20),
               r("fin_r", 0, -10, -20))
    GULP = add(r("jaw", 0), sc("throat", 0.0, 0.24, 0.0), pos("body", 0, 0.5 * u, 22.0 * u), r("body", 2))
    A["lunge"] = timeline(1.5, [(0.0, REST, None), (0.3, DRIVE, "ease"), (0.7, GAPE, "out"), (0.85, GAPE, "ease"),
                                (1.05, GULP, "in"), (1.5, REST, "ease")],
                          extra=[ring("fluke", 0.7, 10, freq=3, decay=3, axis=0, end=1.5)])
    # shake: violent rolls side to side, the head wrenching, the tail thrashing and the fins flailing
    A["shake"] = timeline(2.0, [(0.0, REST, None), (2.0, REST, None)], extra=[
        shake("body", 0.05, 1.9, 22, freq=2.6, axis=2), shake("body", 0.1, 1.8, 6, freq=3.4, axis=1),
        shake("head", 0.15, 1.8, 4, freq=3.4, axis=1, phase=-1.0),
        shake("tail_0", 0.1, 1.9, 10, freq=3.0, axis=1), shake("tail_1", 0.15, 1.95, 14, freq=3.0, axis=1),
        shake("fluke", 0.2, 1.95, 16, freq=3.0, axis=0),
        shake("fin_l", 0.1, 1.9, 24, freq=3.0, axis=2), shake("fin_r", 0.1, 1.9, -24, freq=3.0, axis=2),
        shake("jaw", 0.3, 1.6, 6, freq=4.0, axis=0),
        shake("body", 0.05, 1.9, [0, 3.0 * u, 0], freq=5.2, ch="position")])
    # sing: gentle and expressive: the head lifts and lowers through each phrase, the flippers sweep like arms, the
    # jaw parts with every note and the throat swells, the fluke curls slowly, the whole body rolls a little
    L = 8.0
    A["sing"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=stroke(L, 0.3, 1, 0.2) + [
        osc("body", "x", -3.0, 1, 0.0), osc("head", "x", -1.5, 2, 0.1), osc("body", "z", 2.5, 1, 0.25),
        osc("fin_l", "z", -16, 2, 0.0), osc("fin_r", "z", 16, 2, 0.0), osc("fin_l", "y", 10, 1, 0.2),
        osc("fin_r", "y", -10, 1, 0.2), osc("fin_l_tip", "z", -10, 2, 0.1), osc("fin_r_tip", "z", 10, 2, 0.1),
        keys("jaw", "x", [[0, 0], [0.8, 0], [1.4, 7], [2.2, 7], [2.8, 1], [4.0, 0], [4.6, 9], [5.6, 9], [6.4, 2],
                          [7.2, 0], [8.0, 0]]),
        keys("throat", None, [[0, [0, 0, 0]], [0.8, [0, 0, 0]], [1.4, [0, 0.05, 0]], [2.2, [0, 0.06, 0]],
                              [2.8, [0, 0.01, 0]], [4.0, [0, 0, 0]], [4.6, [0, 0.07, 0]],
                              [5.6, [0, 0.08, 0]], [6.4, [0, 0.02, 0]], [7.2, [0, 0, 0]], [8.0, [0, 0, 0]]],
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
        "description": ("The Winterworks whale calf: a baby blue whale with a calf's cuter proportions: a bigger, "
                        "rounder head, a chubby body, big flippers, smooth unscarred mottled skin and little flukes. "
                        "The adult's bones and clips."
                        if calf else
                        "The Winterworks whale: a real blue whale built from many rotated boxes, smooth and "
                        "streamlined: a broad, flat, U-shaped head with a splash guard before the blowholes, a bowed "
                        "lower jaw, the throat's ventral pleats, a long slender body with a small dorsal fin far "
                        "back, long slim pointed flippers, a deep tail stock and broad notched flukes; mottled "
                        "blue-grey skin with light speckles, a paler belly, a few scars and barnacles.")
                       + f" Colour variant: {variant}. Minecraft pixel units at density 1.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": DENSITY,
        "grounded": False,
        "budget": {"tris": 4400 if not calf else 4200, "colors": 64},
        "light": dict(FINISH_LIGHT, strength=1.1, ao_height=30.0 if not calf else 10.0, gradient=0.2, ao=0.45),
        "minecraft": {"fps": 12},
        "render": {"background": "#1a4a63", "hero": [36, 22], "shadow": 0.4},
        "palette": {"ramps": ramp_set(variant)},
        "styles": styles,
        "parts": R.P,
        "animations": animate(calf),
    }
    return spec, G


BACK_PROFILE = None

if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples")
    adult, GA = make(False)
    dump(adult, os.path.join(out_dir, "whale.json"))
    dump(make(True)[0], os.path.join(out_dir, "whale_calf.json"))
    vdir = os.path.join(out_dir, "variants")
    os.makedirs(vdir, exist_ok=True)
    for v in VARIANTS:
        for calf in (False, True):
            path = os.path.join(vdir, f"whale{'_calf' if calf else ''}_{v}.json")
            with open(path, "w") as fh:
                json.dump(make(calf, v)[0], fh, indent=1)
    print("variants:", ", ".join(VARIANTS))
    print("deck locator (build coordinates, before grounding):", GA["deck"])
    print("back profile on the centreline (z, top y):", GA["profile"])
