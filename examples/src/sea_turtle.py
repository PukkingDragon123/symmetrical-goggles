"""Builds examples/sea_turtle.json and examples/sea_turtle_baby.json: the sea turtles (Winterworks, Tides & Treasures;
round 5, designed from scratch: the user's "Turtle: start from 0").

    python examples/src/sea_turtle.py

A green sea turtle in a Minecraft style, proportioned after real green turtles and vanilla's turtle (three silhouette
candidates were tried: a faceted box shell, a rounded box shell and this ringed dome; the ringed dome won: a rounded,
teardrop plan and a gentle dome without stacked slabs):

* **Shell**: a low, wide, gently domed carapace of facets laid on a superellipse dome, a top facet, a ring of eight
  and a rim ring of fourteen (the hatchling twelve), each turned to run along the outline, so the plan is a rounded
  teardrop, a little narrower behind; a dark core under them shows only in the joins. The scutes are painted over the
  facets in plan: five vertebrals, four costals a side and a ring of twenty marginals (the hatchling four, three,
  sixteen), warm brown tortoiseshell with olive and amber streaks radiating from each scute's growth centre, dark
  olive seams with a lit lip, the marginals more olive; every facet edge has a light highlight on its lit side.
* **Plastron**: cream, paired plates either side of a midline seam; its edge shows at the sides under the rim.
* **Head**: tapered: a rounded skull (a stepped top), a narrower face and a hooked beak of dark horn with a pale
  cutting edge; olive-brown head plates outlined in pale cream (a green turtle's head scales), a pale chin; small
  side eyes (an amber iris, a dark round pupil, a catch-light) painted flat; lids `lid_l/r` hidden one texel inside
  the head, scaled out along x by LID_SHUT to close the eyes.
* **Flippers**: broad paddle front flippers in three tapering segments (a claw on the leading edge), short rounded
  rear flippers, all in rows of pale-edged scales with a pale leading edge and pale undersides; a short tail.
* **Baby** (`sea_turtle_baby`): the cute hatchling: the same build with a relatively bigger head, eyes and flippers,
  made at twice its in-game size (drawn at 0.5).

Every texel is painted here (light from the top left and front, lit and shaded edges per face; no outlines, no
sawtooth). Units are Minecraft pixels (16 per block), density 2: every box is a whole number of texels, so both
models export 1:1 to vanilla entity models:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/sea_turtle.json --mod mods/winterworks --modid winterworks \
        --package dev.lowpix.winterworks.client.lowpix -o out/sea_turtle      (and sea_turtle_baby.json)

Faces +Z, ground at y = 0, "left" is +X; the root (body) pivots in the middle of the plastron. The adult is drawn at
1.0, the baby at 0.5 (SeaTurtleRenderer.BABY_SCALE).

Contract (mods/winterworks/docs/OCEAN_UPDATE.md sections 4 and 12): bones shell, body, head, flipper_fl, flipper_fr,
flipper_bl, flipper_br, tail. Extra joints: neck, jaw, beak, beak_hook, flipper_fl_tip / flipper_fr_tip,
flipper_fl_end / flipper_fr_end, claw_fl / claw_fr, flipper_bl_end / flipper_br_end, eye_l/r, lid_l/r. Clips: idle
4.0, walk 1.6, swim 2.0 (baby 1.2), bask 5.0 (loops), dig 2.0 (laying eggs; for the baby, digging out of the nest),
**hide** 0.5 (head and flippers drawn in under the shell: hold its last frame while hidden), **hidden** 3.0 (loop:
the hidden pose, breathing, a nervous shiver now and then), **peek** 1.8 (from hidden: the head creeps out, looks
left and right, then everything comes back out to the rest pose). No glow. Part names of the earlier designs stay
as empty bones.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (LR, M, ROOT, Rig, add, dump, flat_eye, ground_lock, keep_names, keys, lit_shade,  # noqa
                            osc, pos, r, ramps, rest_on_ground, ring, sc, shake, texel_paint, timeline)
from sea_life_kit import frame_from  # noqa: E402

DENSITY = 2
RAMPS = dict(ramps("amber", "pupil"),
             # warm brown tortoiseshell
             shell=["#170d07", "#24140a", "#33200f", "#452c14", "#583a1a", "#6c4920", "#805a28", "#956c31",
                    "#aa7f3c", "#bf9449", "#d3aa5b", "#e5c272"],
             # olive: the skin, the scutes' olive streaks and seams
             olive=["#12160b", "#1b2110", "#252d16", "#30391c", "#3c4622", "#495429", "#576231", "#66723a",
                    "#768244", "#88934f", "#9ba45d", "#b0b66e"],
             # cream: the plastron, the skin's pale edges and undersides
             cream=["#3d3420", "#54482b", "#6c5e38", "#857546", "#9e8d56", "#b6a568", "#cbbc7d", "#ddd095",
                    "#ece2b0", "#f7f0d0"],
             # the beak: dark horn
             horn=["#14110b", "#211c12", "#30291a", "#413724", "#53472f", "#67593b", "#7c6c49", "#938058"])
SIZES = {k_: len(v) for k_, v in RAMPS.items()}
EYE_KEY = {"k": "olive:1", "i": "amber:3", "I": "amber:5", "J": "amber:7", "p": "pupil:0", "W": "cream:9"}
# how far the hidden lids (lid_l/r) scale out along x to cover the eyes: adult, baby (set in build)
LID_SHUT = {False: 0.0, True: 0.0}
OLD_NAMES = {**{f"core_{i}_{j}": "shell" for i in range(3) for j in range(3)},
             **{f"vertebral_{k}": "shell" for k in range(5)},
             **{f"costal_{n}{k}": "shell" for n in "lr" for k in range(4)},
             **{f"marginal_{k}": "shell" for k in range(26)},
             **{f"shell_{k}": "shell" for k in range(5)}, "shell_serration": "shell", "nuchal": "shell",
             "crown": "head", "snout": "head", "chin": "jaw", "flipper_bl_end": "flipper_bl",
             "flipper_br_end": "flipper_br", "beak_hook": "beak", "claw_fl": "flipper_fl_tip",
             "claw_fr": "flipper_fr_tip", "flipper_fl_end": "flipper_fl_tip", "flipper_fr_end": "flipper_fr_tip",
             "flipper_fl_point": "flipper_fl_end", "flipper_fr_point": "flipper_fr_end", "brow_l": "head",
             "brow_r": "head"}

# the builds: the shell's dome (half width A, half length B, height H over the rim at RIM, centred at z ZC, the
# back BACK as long as the front, superellipse exponent P) and its facets: (count, radius, [width, length])
ADULT = {"A": 11.0, "B": 12.5, "H": 5.0, "RIM": 3.5, "ZC": -0.5, "BACK": 0.9, "P": 2.2,
         "top": [9, 12], "rings": [(8, 0.56, [7, 7.5]), (14, 0.88, [4.5, 6.5])],
         "scutes": (5, 4, 20)}
BABY = {"A": 6.25, "B": 7.0, "H": 3.25, "RIM": 2.75, "ZC": -0.5, "BACK": 0.9, "P": 2.2,
        "top": [5, 6.5], "rings": [(8, 0.56, [4, 4.5]), (12, 0.88, [2.5, 4])],
        "scutes": (4, 3, 16)}


def turtle_eye(w, h):
    """A small turtle eye w x h texels (column 0 at the front): a dark lid ring, an amber iris (darker under the lid,
    lit low), a dark round pupil and a catch-light at its upper front."""
    rows = [["."] * w for _ in range(h)]
    cx, cy = w / 2.0, h / 2.0
    for y in range(h):
        for x in range(w):
            dx, dy = (x + 0.5 - cx) / (w / 2.0), (y + 0.5 - cy) / (h / 2.0)
            d = dx * dx + dy * dy
            if d > 1.05:
                continue
            if d > 0.5:
                rows[y][x] = "k"
            elif abs(x + 0.5 - cx) < max(1.0, w * 0.2) and abs(y + 0.5 - cy) < max(1.0, h * 0.28):
                rows[y][x] = "p"
            else:
                rows[y][x] = "i" if dy < -0.2 else ("J" if dy > 0.2 else "I")
    holes = [(y, x) for y in range(h) for x in range(w) if rows[y][x] == "p"]
    gy, gx = min(holes)
    rows[gy][gx] = "W"
    return ["".join(r_) for r_ in rows]


def scute_centres(C):
    """The scutes' growth centres in plan (x, z, kind)."""
    A, B, ZC, BACK = C["A"], C["B"], C["ZC"], C["BACK"]
    nv, nc, nm = C["scutes"]

    def zb(v):
        return ZC + v * (B if v >= 0 else B * BACK)
    pts = [(0.0, zb(0.56 - 1.12 * k / (nv - 1)), "v") for k in range(nv)]
    for s in (1, -1):
        pts += [(s * A * 0.5, zb(0.44 - 0.88 * k / (nc - 1)), "c") for k in range(nc)]
    for k in range(nm):
        a = 2 * math.pi * (k + 0.5) / nm
        pts.append((math.sin(a) * A * 0.9, zb(math.cos(a) * 0.9), "m"))
    return pts


def shell_paint(C):
    """The carapace's painter: the scutes in plan over the facets: warm brown tortoiseshell with olive and amber
    streaks radiating from each scute's growth centre (set toward its back), the marginals more olive; a dark olive
    seam, a lip one texel wide lit on the side facing the light; on the facets' edges a dark side with a light
    highlight along the edge that faces the light; undersides dark."""
    pts = scute_centres(C)
    P_ = np.array([(x, z) for x, z, _ in pts])
    kinds = [k_ for _, _, k_ in pts]
    LXZ = np.array((-0.5, 0.7)) / math.hypot(0.5, 0.7)
    phase = [(i * 2.399) % (2 * math.pi) for i in range(len(pts))]
    tone = [6.0 + ((i * 7) % 5 - 2) * 0.25 for i in range(len(pts))]

    def fn(t):
        if t.face == "bottom":
            return ("shell", 1.5)
        if t.face != "top":
            # a facet's edge: dark, a light highlight along the edge facing the light
            return ("shell", 7.5) if t.edge > 0.25 else ("shell", lit_shade(t, 3.0, 1.2, 0.6))
        x, z = float(t.p[0]), float(t.p[2])
        d = np.hypot(P_[:, 0] - x, P_[:, 1] - z)
        i1, i2 = (int(i) for i in np.argsort(d)[:2])
        c1, c2 = P_[i1], P_[i2]
        border = (d[i2] ** 2 - d[i1] ** 2) / (2 * max(float(np.linalg.norm(c2 - c1)), 1e-6))
        kind = kinds[i1]
        if border < 0.45:
            return ("shell", lit_shade(t, 1.6, 1.0, 0.6))                          # the seam
        tn = tone[i1] - (0.8 if kind == "m" else 0.0)
        if border < 0.95:
            lit_side = float((c2 - c1) @ LXZ) > 0
            return ("shell", lit_shade(t, tn + (1.8 if lit_side else -1.0), 1.6, 0.8))
        # the streaks radiate from a growth centre set toward the scute's back
        gx, gz = c1[0], c1[1] - (0.9 if kind != "m" else 0.0)
        ang = math.atan2(z - gz, x - gx)
        w = math.sin(ang * 4 + phase[i1]) + 0.3 * math.sin(ang * 9 + phase[i1] * 2)
        rr = math.hypot(x - gx, z - gz)
        if kind != "m" and rr < 0.75:
            return ("shell", lit_shade(t, 8.4, 1.4, 0.6))                          # the pale growth centre
        if w > 1.0 and rr > 0.6:
            return ("shell", lit_shade(t, tn + 2.2, 1.6, 0.8))                     # an amber streak
        if w < -1.05 and rr > 0.9:
            return ("olive", lit_shade(t, 5.2, 1.6, 0.8))                          # an olive streak
        return ("shell", lit_shade(t, tn, 1.8, 0.9))
    return fn


def skin_paint(cw, ch, base, seam=("olive", 2.6), chin=None, edge=False, folds=False):
    """The skin's painter: rows of plates cw x ch texels (offset every other row), olive-brown with a pale cream
    outline (a green turtle's head and flipper scales), a lit lip along each plate's top, a shaded one along its foot,
    the face lit by its direction (`seam`: dark olive on the flippers and neck, pale cream on the head); pale cream
    undersides outlined in olive; `chin`: pale below this height; `edge`: a
    pale leading edge (a flipper's +z edge); `folds`: every other row darker (the neck's folds)."""
    def fn(t):
        pale = t.face == "bottom" or (chin is not None and float(t.p[1]) < chin)
        if edge and t.face != "bottom" and float(t.q[2]) > float(t.size[2]) / 2 - 0.55:
            return ("cream", lit_shade(t, 7.0, 1.4, 1.0))
        row = t.v // ch
        off = (row % 2) * (cw // 2)
        lu, lv = (t.u + off) % cw, t.v % ch
        col = (t.u + off) // cw
        var = (((col * 7 + row * 13) % 5) - 2) * 0.22
        if lu == 0 or lv == 0:
            if pale:
                return ("olive", lit_shade(t, 6.0, 1.2, 0.6))
            return (seam[0], lit_shade(t, seam[1], 1.4, 0.8))
        if pale:
            return ("cream", lit_shade(t, 6.6 + var * 0.5 + (0.8 if lv == 1 else 0.0), 1.4, 0.8))
        b0 = base - (1.0 if folds and row % 2 else 0.0)
        i = lit_shade(t, b0 + var, 2.2, 1.2)
        if lv == 1:
            i += 1.2
        elif lv == ch - 1 and ch > 2:
            i -= 0.8
        return ("olive", i)
    return fn


def horn_paint(base=4.6, mouth=False):
    """The beak: dark horn with lit edges and a pale cream cutting edge along its lower rim; the mouth dark."""
    def fn(t):
        if mouth and t.face == "top":
            return ("horn", 0.6)
        if t.face in ("front", "left", "right") and t.v == t.H - 1:
            return ("cream", lit_shade(t, 6.6, 1.2, 0.8))
        return ("horn", lit_shade(t, base, 2.0, 1.4))
    return fn


def plastron_paint(bz0, bd):
    """The plastron: cream plates in pairs either side of a midline seam (five cross seams), a lit lip after each
    seam; its sides (the edge seen under the rim) cream with a lit top edge."""
    cuts = [bz0 + bd * f for f in (0.13, 0.3, 0.5, 0.7, 0.87)]

    def fn(t):
        x, z = float(t.p[0]), float(t.p[2])
        if t.face == "bottom":
            if abs(x) < 0.3 or any(abs(z - c_) < 0.26 for c_ in cuts):
                return ("cream", 2.8)
            if abs(x) < 0.8 or any(0.25 < z - c_ < 0.75 for c_ in cuts):
                return ("cream", 7.6)
            return ("cream", 5.6)
        return ("cream", lit_shade(t, 6.2, 1.8, 1.2))
    return fn


def build(baby):
    C = BABY if baby else ADULT
    R = Rig(density=DENSITY, bone_style="skin")
    part, bone, card = R.part, R.bone, R.card
    A, B, H, RIM, ZC, BACK, P = (C[k_] for k_ in ("A", "B", "H", "RIM", "ZC", "BACK", "P"))
    painters = []

    def box(id, parent, size, fn, **kw):
        p_ = part(id, parent, size, "base", **kw)
        painters.append((id, fn))
        return p_

    # ---------------------------------------------------------------- the plastron and the skin over it
    if not baby:
        PL, hz = [16, 2.5, 20], 9.5
        box("body", None, PL, plastron_paint(-10.5, 20), at=(0, 2.5, 0), centre=(0, 2.0, -0.5))
        box("skin_band", "body", [14, 1, 18], skin_paint(4, 3, 4.4), centre=(0, 3.5, -0.5), hide=["bottom"])
    else:
        PL, hz = [9, 1.5, 11], 5.0
        box("body", None, PL, plastron_paint(-6.0, 11), at=(0, 2.0, 0), centre=(0, 1.75, -0.5))
        box("skin_band", "body", [8, 1, 10], skin_paint(4, 3, 4.4), centre=(0, 2.75, -0.5), hide=["bottom"])

    # ---------------------------------------------------------------- the shell: a ringed dome of facets
    bone("shell", "body", at=(0, RIM, ZC))

    def half(z):
        return A, (B if z >= ZC else B * BACK)

    def dome_y(x, z):
        a, b = half(z)
        s_ = max(0.0, 1 - abs(x / a) ** P - abs((z - ZC) / b) ** P)
        return RIM + H * s_ ** 0.5

    def dome(x, z):
        e = 1e-3
        gx = (dome_y(x + e, z) - dome_y(x - e, z)) / (2 * e)
        gz = (dome_y(x, z + e) - dome_y(x, z - e)) / (2 * e)
        n = np.array((-gx, 1.0, -gz))
        return np.array((x, dome_y(x, z), z)), n / np.linalg.norm(n)

    SP = shell_paint(C)
    core = lambda t: ("shell", 1.2 + 0.8 * t.lit)   # noqa: E731
    box("shell_core", "shell", [A * 2 - (8 if not baby else 4.5), 2.5 if not baby else 1.5,
                                B * 2 - (10 if not baby else 5)], core, centre=(0, RIM + (1.5 if not baby else 1.0), ZC))
    box("shell_core_hi", "shell", [round((A - 1) * 2) / 2, 2 if not baby else 1.5, round((B - 1) * 2) / 2], core,
        centre=(0, RIM + (3.25 if not baby else 2.0), ZC))
    pt, n = dome(0.0, ZC)
    w, l = C["top"]
    box("shell_top", "shell", [w, 1, l], SP, at=pt - n * 0.25, centre=pt - n * 0.25, wrot=frame_from(n, (0, 0, 1)))
    for ri, (nn, rr, (w, l)) in enumerate(C["rings"]):
        for j in range(nn):
            th = 2 * math.pi * j / nn
            a, b = half(ZC + math.cos(th))
            x, z = math.sin(th) * a * rr, ZC + math.cos(th) * b * rr
            pt, n = dome(x, z)
            tang = np.array((math.cos(th) * a, 0.0, -math.sin(th) * b))
            box(f"shell_{ri}_{j}", "shell", [w, 1, l], SP, at=pt - n * 0.25, centre=pt - n * 0.25,
                wrot=frame_from(n, tang))

    # ---------------------------------------------------------------- neck and head: tapered, a hooked beak
    if not baby:
        box("neck", "body", [4.5, 3, 4.5], skin_paint(4, 2, 4.6, folds=True), at=(0, 3.5, hz - 1.5),
            centre=(0, 3.5, hz + 0.5))
        bone("head", "neck", at=(0, 4.0, hz + 2.5))
        HEAD = [("head_skull", [5, 3.5, 4.5], (0, 4.5, hz + 4.75)), ("head_top", [4, 1, 3.5], (0, 6.5, hz + 4.75)),
                ("head_face", [4, 3, 2.5], (0, 4.5, hz + 8.0))]
        for pid, size, c in HEAD:
            box(pid, "head", size, skin_paint(6, 4, 4.2, seam=("olive", 8.6), chin=3.2), centre=c)
        box("beak", "head", [3, 2, 2], horn_paint(4.6), centre=(0, 3.75, hz + 9.75))
        box("beak_hook", "beak", [2, 1.5, 1], horn_paint(4.8), centre=(0, 3.0, hz + 11.0))
        bone("jaw", "head", at=(0, 3.0, hz + 4.0))
        box("jaw_plate", "jaw", [3.5, 1, 5], horn_paint(3.8, mouth=True), centre=(0, 2.5, hz + 7.5))
        W_HEAD, EYE, art = 5.0, (2.5, 4.9, hz + 5.5), turtle_eye(6, 4)
        tip = hz + 11.5
    else:
        box("neck", "body", [3, 2, 2.5], skin_paint(3, 2, 4.6, folds=True), at=(0, 2.75, hz - 1.0),
            centre=(0, 2.75, hz + 0.25))
        bone("head", "neck", at=(0, 3.0, hz + 1.25))
        HEAD = [("head_skull", [4.5, 3.5, 4], (0, 3.75, hz + 3.0)), ("head_top", [3.5, 1, 3], (0, 5.75, hz + 3.0)),
                ("head_face", [3.5, 2.5, 2], (0, 3.5, hz + 5.75))]
        for pid, size, c in HEAD:
            box(pid, "head", size, skin_paint(5, 3, 4.2, seam=("olive", 8.6), chin=2.6), centre=c)
        box("beak", "head", [2.5, 1.5, 1.5], horn_paint(4.6), centre=(0, 3.0, hz + 7.25))
        bone("jaw", "head", at=(0, 2.25, hz + 2.5))
        box("jaw_plate", "jaw", [3, 0.5, 4], horn_paint(3.8, mouth=True), centre=(0, 2.0, hz + 5.25))
        W_HEAD, EYE, art = 4.5, (2.25, 3.75, hz + 3.0), turtle_eye(6, 5)
        tip = hz + 8.0
    # the eyes, painted flat on the skull's sides (eye_l/r are empty bones there); a lid hidden just inside the skull
    lid_w = 2.0
    inner = W_HEAD / 2 - 1.0 / DENSITY
    LID_SHUT[baby] = round((W_HEAD / 2 + 0.15) / inner - 1.0, 3)
    eh, ew = len(art), len(art[0])
    e_top = math.floor((EYE[1] + eh / (2.0 * DENSITY)) * DENSITY + 0.5) / DENSITY
    e_front = math.floor((EYE[2] + ew / (2.0 * DENSITY)) * DENSITY + 0.5) / DENSITY
    for s in (1, -1):
        n_ = LR(s)
        bone(f"eye_{n_}", "head", at=M(EYE, s))
        box(f"lid_{n_}", f"eye_{n_}", [lid_w, eh / DENSITY, ew / DENSITY],
            skin_paint(6, 4, 4.2, seam=("olive", 8.6)), at=(0, EYE[1], EYE[2]),
            centre=M((inner - lid_w / 2, e_top - eh / (2.0 * DENSITY), e_front - ew / (2.0 * DENSITY)), s))

    # ---------------------------------------------------------------- flippers: broad paddles, small rear ones
    FL = skin_paint(4, 3, 5.0, edge=True)
    for s in (1, -1):
        n_ = LR(s)
        if not baby:
            box(f"flipper_f{n_}", "body", [5, 1.5, 4], FL, at=(s * 7, 3.0, 6.0), offset=(s * 2.5, 0, 0),
                rot=(0, s * -30, s * -8))
            t_at = R.wpos(f"flipper_f{n_}", (s * 4.5, 0, 0))
            box(f"flipper_f{n_}_tip", f"flipper_f{n_}", [8, 1, 6], FL, at=t_at, offset=(s * 4.0, 0, -0.5),
                rot=(0, s * -16, 0))
            box(f"flipper_f{n_}_end", f"flipper_f{n_}_tip", [6, 0.5, 3.5], FL, rel=(s * 7.5, 0, -0.75),
                offset=(s * 3.0, 0, -0.5), rot=(0, s * -16, 0))
            card(f"claw_f{n_}", f"flipper_f{n_}_tip", ["c", "C"], "claw", rel=(s * 2.5, 0, 2.5),
                 offset=(0, 0, 0.5), plane="xz")
            box(f"flipper_b{n_}", "body", [4, 1, 4.5], FL, at=(s * 5.5, 2.5, -9.0), offset=(s * 2.0, 0, -1.0),
                rot=(0, s * 35, 0))
            box(f"flipper_b{n_}_end", f"flipper_b{n_}", [2.5, 0.5, 3], FL, rel=(s * 4.0, 0, -1.0),
                offset=(s * 0.75, 0, -0.5))
        else:
            box(f"flipper_f{n_}", "body", [3, 1, 2.5], FL, at=(s * 4.0, 2.5, 3.25), offset=(s * 1.5, 0, 0),
                rot=(0, s * -30, s * -8))
            t_at = R.wpos(f"flipper_f{n_}", (s * 2.75, 0, 0))
            box(f"flipper_f{n_}_tip", f"flipper_f{n_}", [5, 0.5, 4], FL, at=t_at, offset=(s * 2.5, 0, -0.25),
                rot=(0, s * -16, 0))
            box(f"flipper_f{n_}_end", f"flipper_f{n_}_tip", [4, 0.5, 2.5], FL, rel=(s * 4.75, 0, -0.5),
                offset=(s * 2.0, 0, -0.25), rot=(0, s * -16, 0))
            box(f"flipper_b{n_}", "body", [2.5, 0.5, 3], FL, at=(s * 3.25, 2.0, -5.0), offset=(s * 1.25, 0, -0.75),
                rot=(0, s * 35, 0))
    if not baby:
        box("tail", "body", [2, 1, 3], skin_paint(4, 3, 4.8), at=(0, 2.25, -10.0), centre=(0, 2.25, -11.5))
    else:
        box("tail", "body", [1, 0.5, 2], skin_paint(3, 2, 4.8), at=(0, 2.0, -5.5), centre=(0, 2.0, -6.5))
    keep_names(R, OLD_NAMES)

    # ---------------------------------------------------------------- paint: every texel
    for pid, fn in painters:
        texel_paint(R, pid, fn, SIZES)
    base = {"light": 0, "brush": {"off": True}, "dither": 0, "rim": {"light": 0, "dark": 0}}
    styles = {"base": dict(base, ramp="olive", tone=5), "skin": dict(base, ramp="olive", tone=5),
              "claw": dict(base, ramp="horn", tone=4, art_key={"c": "horn:7", "C": "horn:4"})}
    flat_eye(R, "head_skull", EYE, art, EYE_KEY)
    closed = ["." * ew] * (eh * 5 // 8) + ["." + "k" * (ew - 2) + "."] + ["." * ew] * (eh - eh * 5 // 8 - 1)
    for s in (1, -1):
        p_ = next(q_ for q_ in R.P if q_["id"] == f"lid_{LR(s)}")
        p_["paint"]["stamps"].append({"face": "right" if s > 0 else "left", "at": "top-left", "art": closed,
                                      "key": {"k": "olive:1"}})
    # hiding: how far the neck pulls back (the beak's tip to just under the shell's front rim)
    front_rim = ZC + B * 0.95
    G = {"neck_back": round(tip - front_rim - (0.5 if not baby else 0.25), 2),
         "head_tuck": (0, 0, 0) if not baby else (-0.15, -0.2, -0.15)}
    return R, styles, G


# ======================================================================= animation
def animate(R, baby, G):
    REST = {}
    LIDS = ["lid_l", "lid_r"]
    A = {}
    k = 1.15 if baby else 1.0
    u = 0.55 if baby else 1.0            # translations scale with the build
    SHUT = LID_SHUT[baby]

    def shut(f=1.0):
        """Both hidden lids pushed out over the eyes (f = 1: shut)."""
        return add(sc("lid_l", SHUT * f, 0, 0), sc("lid_r", SHUT * f, 0, 0))

    def blink(t, dur=0.3):
        out = []
        for lid in LIDS:
            out.append(keys(lid, None, [[0, [0, 0, 0]], [t, [0, 0, 0]], [t + dur * 0.3, [SHUT, 0, 0]],
                                        [t + dur * 0.7, [SHUT, 0, 0]], [t + dur, [0, 0, 0]]], ch="scale"))
        return out

    # idle: on the sand or the seabed: slow breaths, the head looks round and blinks, a flipper twitches
    L = 4.0
    A["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=blink(2.6) + [
        osc("body", None, [0.015, 0.03, 0.01], 2, 0.0, ch="scale"), osc("shell", "x", -0.8, 2, 0.1),
        keys("neck", "y", [[0, 0], [0.6, 0], [1.2, 16], [2.0, 16], [2.6, -12], [3.4, -12], [4.0, 0]]),
        keys("head", "x", [[0, 0], [1.2, -6], [2.2, 4], [3.2, -4], [4.0, 0]]),
        keys("jaw", "x", [[0, 0], [3.3, 0], [3.45, 10], [3.6, 0], [4.0, 0]]),
        keys("flipper_fl_tip", "z", [[0, 0], [1.5, 0], [1.7, -10], [1.9, 0], [4.0, 0]]),
        osc("tail", "y", 6, 1, 0.3),
    ])

    # walk: a crawl over the sand: the front flippers dig in and drag the body forward (alternating), the hind ones
    # push, the shell rocks and lifts with every heave, the head bobs
    L = 1.6
    A["walk"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=[
        osc("flipper_fl", "y", 28 * k, 1, 0.0), osc("flipper_fr", "y", 28 * k, 1, 0.5),
        osc("flipper_fl", "z", -10, 1, 0.25, bias=-4), osc("flipper_fr", "z", -10, 1, 0.75, bias=-4),
        osc("flipper_fl_tip", "y", 12, 1, 0.1), osc("flipper_fr_tip", "y", 12, 1, 0.6),
        osc("flipper_bl", "y", -20, 1, 0.5), osc("flipper_br", "y", -20, 1, 0.0),
        osc("body", "z", 3, 1, 0.0), osc("body", "y", 3, 1, 0.25), osc("body", "x", -1.5, 2, 0.1),
        osc("neck", "x", 5, 2, 0.3), osc("head", "x", -4, 2, 0.4), osc("tail", "y", 10, 1, 0.2),
    ], lift=[[0, 0], [0.4, 0.6], [0.8, 0], [1.2, 0.6], [1.6, 0]])

    # swim: underwater flight: both front flippers sweep down and back together in long strokes and feather on the
    # return, the outer joints following through, the hind flippers steer, the body rises and dips a little
    L = 2.0 if not baby else 1.2
    up = add(r("flipper_fl", 0, -10, 34), r("flipper_fr", 0, 10, -34), r("flipper_fl_tip", 0, 0, 18),
             r("flipper_fr_tip", 0, 0, -18), r("flipper_fl_end", 0, 0, 10), r("flipper_fr_end", 0, 0, -10))
    down = add(r("flipper_fl", -10, 24, -38), r("flipper_fr", -10, -24, 38), r("flipper_fl_tip", 20, 0, -16),
               r("flipper_fr_tip", 20, 0, 16), r("flipper_fl_end", 6, 0, -12), r("flipper_fr_end", 6, 0, 12))
    A["swim"] = timeline(L, [(0.0, up, None), (0.45 * L, down, "ease"), (L, up, "ease")], loop=True, lock=False,
                         extra=[osc("body", None, [0, 0.8, 0], 1, 0.6, ch="position"),
                                osc("body", "x", 3, 1, 0.55),
                                osc("flipper_bl", "y", 14, 1, 0.3), osc("flipper_br", "y", -14, 1, 0.3),
                                osc("flipper_bl", "z", -8, 1, 0.5), osc("flipper_br", "z", 8, 1, 0.5),
                                osc("neck", "x", -3, 1, 0.1), osc("head", "x", 3, 1, 0.15),
                                osc("tail", "y", 8, 1, 0.4)])
    A["swim"]["grounded"] = False

    # bask: lying flat in the sun, flippers splayed on the sand, neck stretched out, eyes shut, slow deep breaths
    FLAT = add(r("flipper_fl", 0, 18, -4), r("flipper_fr", 0, -18, 4), r("flipper_fl_tip", 0, 10, 0),
               r("flipper_fr_tip", 0, -10, 0), r("flipper_bl", 0, -16, 0), r("flipper_br", 0, 16, 0),
               r("neck", 10), r("head", 8), shut())
    L = 5.0
    A["bask"] = timeline(L, [(0.0, FLAT, None), (L, FLAT, None)], loop=True, extra=[
        osc("body", None, [0.02, 0.04, 0.015], 1, 0.0, ch="scale"), osc("shell", "x", -1.0, 1, 0.1),
        osc("neck", "x", 2, 1, 0.2),
        keys("lid_l", None, [[0, [0, 0, 0]], [3.2, [0, 0, 0]], [3.5, [-SHUT, 0, 0]],
                             [3.9, [-SHUT, 0, 0]], [4.2, [0, 0, 0]], [5.0, [0, 0, 0]]], ch="scale"),
        keys("flipper_bl", "z", [[0, 0], [1.5, 0], [1.8, -12], [2.1, 0], [5.0, 0]]),
    ])

    # dig: nose up and braced on the front flippers, the hind flippers scoop sand in turn (left, right, left, right),
    # then the body settles back (2.0 s)
    BRACE = add(r("body", -6), r("flipper_fl", 0, 10, -14), r("flipper_fr", 0, -10, 14), r("neck", 6), r("head", 6))
    sc_l = add(r("flipper_bl", 0, -46, -36), r("flipper_br", 0, 10, 0))
    sc_r = add(r("flipper_br", 0, 46, 36), r("flipper_bl", 0, -10, 0))
    A["dig"] = timeline(2.0, [(0.0, REST, None), (0.25, BRACE, "ease"), (0.5, add(BRACE, sc_l), "out"),
                              (0.75, add(BRACE, sc_r), "out"), (1.0, add(BRACE, sc_l), "out"),
                              (1.25, add(BRACE, sc_r), "out"), (1.55, add(BRACE, r("body", 2)), "ease"),
                              (2.0, REST, "ease")],
                        extra=[shake("shell", 0.4, 1.4, 1.2, freq=8, axis=2),
                               ring("tail", 0.5, 16, freq=6, decay=4, axis=1, end=1.6)])
    if baby:
        # hatchling dig: frantic flipper flailing as it digs its way up out of the nest
        A["dig"]["tracks"] += [osc("flipper_fl", "z", 26, 6, 0.0), osc("flipper_fr", "z", -26, 6, 0.5)]

    # hide: head and flippers drawn in under the shell (0.5 s, then hold the last frame): the neck pulls straight back
    # until only the beak shows under the front rim, the head ducks and the eyes shut; the long front flippers fold
    # back along the flanks and tuck under the rim, the hind ones fold in, the tail curls under; the shell settles
    # down onto the plastron
    back = G["neck_back"]
    HID = add(pos("neck", 0, -1.0 * u, -back), r("neck", 6), r("head", 16), sc("head", *G["head_tuck"]),
              shut(), r("jaw", -2),
              r("flipper_fl", 0, 100, 0), r("flipper_fr", 0, -100, 0),
              pos("flipper_fl", -2.6 * u, 0.4 * u, -1.0 * u), pos("flipper_fr", 2.6 * u, 0.4 * u, -1.0 * u),
              sc("flipper_fl", -0.5, 0, -0.15), sc("flipper_fr", -0.5, 0, -0.15),
              r("flipper_fl_tip", 0, 30, 0), r("flipper_fr_tip", 0, -30, 0),
              r("flipper_fl_end", 0, 20, 0), r("flipper_fr_end", 0, -20, 0),
              r("flipper_bl", 0, -40, 0), r("flipper_br", 0, 40, 0),
              pos("flipper_bl", -1.5 * u, 0.4 * u, 1.0 * u), pos("flipper_br", 1.5 * u, 0.4 * u, 1.0 * u),
              sc("flipper_bl", -0.5, 0, -0.3), sc("flipper_br", -0.5, 0, -0.3),
              pos("tail", 0, 0.3 * u, 2.0 * u), r("tail", 30), sc("tail", -0.3, -0.2, -0.5),
              pos("shell", 0, -0.5 * u, 0))
    A["hide"] = timeline(0.5, [(0.0, REST, None),
                               (0.08, add(r("neck", -6), r("head", -10), shut(0.6)), "out"),
                               (0.32, add(HID, pos("shell", 0, -0.3 * u, 0)), "in"), (0.5, HID, "ease")],
                         extra=[ring("shell", 0.32, 2.5, freq=9, decay=10, axis=2, end=0.5)])
    # hidden: the hidden pose held, breathing slowly; now and then a nervous shiver of the shell
    L = 3.0
    A["hidden"] = timeline(L, [(0.0, HID, None), (L, HID, None)], loop=True, extra=[
        osc("shell", None, [0.01, 0.02, 0.01], 1, 0.0, ch="scale"),
        shake("shell", 1.9, 2.4, 1.5, freq=10, axis=2),
    ])
    # peek: from hidden, the head creeps out a little and looks left, then right, then everything comes out
    HALF = add(HID, pos("neck", 0, 0.3 * u, back * 0.45), r("neck", -10), r("head", -16),
               sc("head", *[-v for v in G["head_tuck"]]), shut(-1.0))
    A["peek"] = timeline(1.8, [(0.0, HID, None), (0.25, HID, "ease"), (0.55, HALF, "out"),
                               (0.8, add(HALF, r("neck", 0, 14), r("head", 0, 12)), "ease"),
                               (1.05, add(HALF, r("neck", 0, -14), r("head", 0, -12)), "ease"),
                               (1.25, HALF, "ease"), (1.8, REST, "out_back")],
                         extra=blink(1.15, 0.2))
    return A


def make(baby):
    R, styles, G = build(baby)
    name = "Sea Turtle Baby" if baby else "Sea Turtle"
    spec = {
        "name": name,
        "description": ("The Winterworks sea turtle hatchling: the adult's build with a relatively bigger head, eyes "
                        "and flippers. Made at twice its in-game size (draw at 0.5)."
                        if baby else
                        "The Winterworks sea turtle, a green sea turtle in a Minecraft style: a low, wide, gently "
                        "domed shell of facets painted with warm brown tortoiseshell scutes (olive and amber streaks "
                        "radiating from each growth centre, dark olive seams with lit lips), a cream plastron, a "
                        "tapered head with a hooked horn beak and small amber side eyes, broad paddle front "
                        "flippers and small rounded rear ones in pale-edged scales.")
                       + " Every texel painted. Minecraft pixel units, density 2.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": DENSITY,
        "defaults": {"paint": {"dither": 0, "brush": {"off": True}, "light": 0}},
        "budget": {"tris": 1200, "colors": 80},
        "light": {"dir": [-0.5, 1.0, 0.7], "strength": 0.0, "gradient": 0.0, "ao": 0.0},
        "minecraft": {"fps": 20},
        "anim_ground_tolerance": 0.4,
        "render": {"background": "#c9b98a" if not baby else "#d8cba0", "hero": [38, 22], "shadow": 0.5},
        "palette": {"ramps": RAMPS},
        "styles": styles,
        "parts": R.P,
        "animations": animate(R, baby, G),
    }
    rest_on_ground(spec["parts"], DENSITY)
    ground_lock(spec, "body", None)
    return spec


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples")
    dump(make(False), os.path.join(out_dir, "sea_turtle.json"))
    dump(make(True), os.path.join(out_dir, "sea_turtle_baby.json"))
