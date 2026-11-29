"""Builds examples/sea_turtle.json and examples/sea_turtle_baby.json: the sea turtles (Winterworks, Tides & Treasures;
round 5: the turtle the Turtle Shell diving gear comes from).

    python examples/src/sea_turtle.py

The user (round 5): "the turtle matches the armour". The shell is built and painted exactly the way the Turtle Shell
diving gear's carapace is (turtle_shell_armor.py), by the same painter in the same palette, so the gear reads as made
from this turtle's shell:

* **The carapace**: a dome of scute plates, each a rotated box laid flat on an ellipsoid (sea_life_kit.frame_from):
  five vertebrals down the ridge and four costals a side (the hatchling: four and three), green scutes with a dark seam,
  a lip lit on the edges facing the light, growth rings, a gold-brown areola and tortoiseshell flames (the gear's
  `scute` painter); a ring of marginal plates round the rim trimmed in prismarine (the gear's trim), a nuchal plate
  over the neck; under the plates a dark shell core that shows only in the seams.
* **The plastron**: the gear's cream horn in paired plates, a seam down the midline, lips lit on the light's side.
* **The head**: a chunky, beaked skull of nested boxes: olive plates outlined in pale cream (a sea turtle's
  reticulated head scales), a heavy brow plate over each eye, a pale chin and throat, a hooked beak of polished cream
  horn with a pale cutting edge; the first models' round amber eyes painted flat on its sides (`eye_l/r` are empty
  bones there) and `lid_l/r` lids hidden one texel inside the head (a blink scales them out along x by LID_SHUT).
* **The flippers**: long two-jointed front flippers (a claw on the leading edge) and short hind ones, in the same
  plated skin with a pale leading edge and pale undersides.

Every texel is painted here (the gear's way: light from the top left and front, lit and shaded edges per face).
**Adult**: a 21 x 25 px shell, about 40 px from beak to tail, flippers spread about 42 px. **Baby** (`sea_turtle_baby`,
made at twice its in-game size, drawn at 0.5): the same build with a hatchling's big head and oversized flippers.

Units are Minecraft pixels (16 per block), density 2 (the gear's): every box is a whole number of texels, so both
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
left and right, then everything comes back out to the rest pose). No glow. Part names from the other designs that
this one does not draw stay as empty bones.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (LR, M, ROOT, Rig, add, dump, flat_eye, ground_lock, keep_names, keys,  # noqa
                            lit_shade, osc, pos, r, ramps, rest_on_ground, ring, round_eye, rounded, sc, shake,
                            texel_paint, timeline)
from sea_life_kit import frame_from  # noqa: E402
from turtle_shell_armor import RAMPS as GEAR, scute  # noqa: E402  (the gear's palette and painters)

DENSITY = 2
RAMPS = dict(ramps("horn", "amber", "pupil"),
             # the gear's green scutes, tortoiseshell, prismarine and cream horn
             shell=GEAR["shell"], tort=GEAR["tort"], prism=GEAR["prism"], cream=GEAR["cream"],
             # the skin: olive leather, a little warmer than the scutes' green
             skin=["#121709", "#1a210d", "#232c12", "#2d3817", "#38441c", "#445122", "#515f29", "#5f6e31",
                   "#6e7d3a", "#7f8d45", "#93a052", "#a9b363"])
SIZES = {k_: len(v) for k_, v in RAMPS.items()}
# the eyes: the first models' round amber eyes, painted flat on the head
EYE_ART = {False: round_eye(6, pupil=2), True: round_eye(7, pupil=3)}
EYE_KEY = {"k": "skin:1", "i": "amber:1", "I": "amber:2", "J": "amber:4", "p": "pupil:0", "W": "cream:10"}
# the pale chin and throat start below this height (build coordinates): adult, baby
CHIN_Y = {False: 3.25, True: 2.5}
# how far the hidden lids (lid_l/r) scale out along x to cover the eyes: adult, baby (set in build)
LID_SHUT = {False: 0.0, True: 0.0}

# the other designs' part names: empty bones here, so the mod's code still finds them
OLD_NAMES = {**{f"core_{i}_{j}": "shell" for i in range(3) for j in range(3)},
             **{f"vertebral_{k}": "shell" for k in range(5)},
             **{f"costal_{n}{k}": "shell" for n in "lr" for k in range(4)},
             **{f"marginal_{k}": "shell" for k in range(26)},
             **{f"shell_{k}": "shell" for k in range(5)}, "shell_serration": "shell",
             "crown": "head", "snout": "head", "face": "head", "chin": "jaw", "flipper_bl_end": "flipper_bl",
             "flipper_br_end": "flipper_br", "beak_hook": "beak", "claw_fl": "flipper_fl_tip",
             "claw_fr": "flipper_fr_tip", "flipper_fl_end": "flipper_fl_tip", "flipper_fr_end": "flipper_fr_tip",
             "flipper_fl_point": "flipper_fl_end", "flipper_fr_point": "flipper_fr_end"}

# the carapace (the shell's plan and dome) and its scutes: half width A, half length B, dome height HD over the rim
# at y RIM, centred at z ZC; the plates: (x, z) in units of A and B, size [w, thickness, length]
SHELL = {
    False: {"A": 10.5, "B": 12.5, "HD": 6.0, "RIM": 4.25, "ZC": -0.5, "n_m": 22, "m_size": [3.5, 1, 3],
            "vert": [((0, z), [5, 1, 5]) for z in (0.62, 0.31, 0.0, -0.31, -0.62)],
            "cost": [((0.6, z), [6, 1, 6]) for z in (0.45, 0.15, -0.15, -0.45)],
            "nuchal": ((0, 0.9), [4, 1, 2.5])},
    True: {"A": 6.0, "B": 7.0, "HD": 4.0, "RIM": 3.25, "ZC": -0.5, "n_m": 16, "m_size": [2.5, 1, 2],
           "vert": [((0, z), [3, 1, 3]) for z in (0.55, 0.18, -0.18, -0.55)],
           "cost": [((0.6, z), [3.5, 1, 4]) for z in (0.36, 0.0, -0.36)],
           "nuchal": ((0, 0.88), [2.5, 1, 1.5])},
}


def scaly(cw, ch, base, chin=None, edge=False, folds=False, seam=("skin", 2.2)):
    """The skin's painter, the gear's way: crisp rows of rounded scales laid out on each face (offset rows of cw x ch
    texels): a one-texel seam round each scale (dark olive, or `seam`: the head's pale yellow-olive reticulation;
    olive on the pale undersides), a lit lip along each scale's top, a shaded one along its foot, a tone a little
    different per scale, the whole face lit by its direction with lit and shaded edges. `chin`: below this height
    (build coordinates) the skin turns pale cream; `edge`: a flipper's leading edge is a pale stripe; `folds`: the
    neck's skin folds (every other row darker)."""
    def fn(t):
        pale = t.face == "bottom" or (chin is not None and float(t.p[1]) < chin)
        if edge and t.face != "bottom" and float(t.q[2]) > float(t.size[2]) / 2 - 0.55:
            return ("cream", lit_shade(t, 7.2, 1.4, 1.0))       # a flipper's pale leading edge
        row = t.v // ch
        off = (row % 2) * (cw // 2)
        col = (t.u + off) // cw
        lu, lv = (t.u + off) % cw, t.v % ch
        var = (((col * 7 + row * 13 + len(t.face)) % 5) - 2) * 0.25
        corner = lu == 1 and lv == 1
        if lu == 0 or lv == 0 or corner:
            if pale:
                return ("skin", lit_shade(t, 5.6, 1.2, 0.6))
            return (seam[0], lit_shade(t, seam[1], 1.2 if seam[1] < 4 else 1.4, 0.6))
        ramp, b0 = ("cream", 6.8) if pale else ("skin", base)
        if folds and not pale and row % 2:
            b0 -= 1.0
        i = lit_shade(t, b0 + var, 2.4, 1.2)
        if lv == 1:
            i += 1.3                                            # the scale's lit top
        elif lv == ch - 1 and ch > 2:
            i -= 0.9                                            # its shaded foot
        return (ramp, i)
    return fn


def horn(base=5.0, lo_edge=False, mouth=False):
    """The beak: polished tortoiseshell horn (the gear's helmet walls): lit edges, a pale cream cutting edge along
    its lower rim, the mouth dark inside."""
    def fn(t):
        if mouth and t.face == "top":
            return ("horn", 0.8)
        if lo_edge and t.face in ("front", "left", "right") and t.v == t.H - 1:
            return ("cream", lit_shade(t, 7.0, 1.4, 1.0))
        return ("tort", lit_shade(t, base, 2.2, 1.6))
    return fn


def build(baby):
    R = Rig(density=DENSITY, bone_style="skin")
    part, bone, card = R.part, R.bone, R.card
    S = 0.55 if baby else 1.0          # overall proportions of the baby's body against the adult's
    C = SHELL[baby]
    A, B, HD, RIM, ZC = C["A"], C["B"], C["HD"], C["RIM"], C["ZC"]
    painters = []

    def q(v):
        return max(0.5, round(v * 2) / 2)

    def box(id, parent, size, style, fn, **kw):
        p_ = part(id, parent, size, style, **kw)
        painters.append((id, fn))
        return p_

    # ---------------------------------------------------------------- body: the plastron and the skin round it
    W, D = (q(11), q(13)) if baby else (20.0, 24.0)
    bz0, bd = -0.5 - q(D * 0.78) / 2, q(D * 0.78)
    cuts = [bz0 + bd * f for f in (0.12, 0.29, 0.5, 0.71, 0.88)]

    def plastron(t):
        x, z = float(t.p[0]), float(t.p[2])
        if t.face == "bottom":
            if abs(x) < 0.3 or any(abs(z - c_) < 0.26 for c_ in cuts):
                return ("cream", 2.5)
            if abs(x) < 0.8 or any(0.25 < z - c_ < 0.75 for c_ in cuts):
                return ("cream", 9.0)
            return ("cream", 6.4)
        if t.border and t.edge > 0:
            return ("prism", 7.5)
        return ("cream", lit_shade(t, 6.0, 1.8, 1.2))
    box("body", None, [q(W * 0.7), q(2.5 * S + 0.5), q(D * 0.78)], "plastron", plastron, at=(0, 3.0, 0),
        centre=(0, 2.0, -0.5))
    k_ = 0.8 if baby else 1.0
    box("skin_band", "body", [q(W * 0.8), q(1.5 * S + 0.5), q(D * 0.86)], "skin", scaly(4, 3, 4.4),
        centre=(0, 3.5, -0.5), hide=["bottom"])

    # ---------------------------------------------------------------- the carapace (the gear's construction)
    bone("shell", "body", at=(0, 4.0 if not baby else 3.0, -0.5))

    def dome(x, z):
        s = max(0.0, 1 - (x / A) ** 2 - ((z - ZC) / B) ** 2)
        y = RIM + HD * math.sqrt(s)
        n = np.array((x / A ** 2, max(y - RIM, 0.25 * HD) / HD ** 2, (z - ZC) / B ** 2))
        return np.array((x, y, z)), n / np.linalg.norm(n)

    def plate(id, x, z, size, fn, sink=0.4, fwd=(0, 0, 1)):
        pt, n = dome(x, z)
        c = pt - n * (size[1] / 2 - sink)
        box(id, "shell", size, "carapace", fn, at=c, centre=c, wrot=frame_from(n, fwd))

    # the dark shell under the plates (it shows only in the seams)
    core = lambda t: ("shell", 1.2 + t.lit * 0.8)   # noqa: E731
    # (boxes whose top corners stay under the dome, below the plates)
    for k, (a, b) in enumerate(((0.8, 0.45), (0.45, 0.8), (0.64, 0.64), (0.42, 0.42))):
        top = RIM + HD * math.sqrt(max(0.0, 1 - a * a - b * b)) - 0.75
        bot = RIM - 0.5
        box(f"shell_core_{k}", "shell", [q(2 * A * a), q(top - bot), q(2 * B * b)], "carapace", core,
            centre=(0, bot + q(top - bot) / 2, ZC))
    for k, ((u, v), size) in enumerate(C["vert"]):
        plate(f"vertebral_{k}", 0.0, ZC + v * B, size, scute(f"tv{baby}{k}", "top", base=6.2))
    for sd, nm in ((1, "l"), (-1, "r")):
        for k, ((u, v), size) in enumerate(C["cost"]):
            plate(f"costal_{nm}{k}", sd * u * A, ZC + v * B, size, scute(f"tc{baby}{nm}{k}", "top", base=6.0))
    (u, v), size = C["nuchal"]
    plate("nuchal", 0.0, ZC + v * B, size, scute(f"tn{baby}", "top", base=6.0, ring=False, flames=1))
    # the marginal ring, trimmed in prismarine (the gear's trim), tilted out over the rim
    n_m = C["n_m"]
    for k in range(n_m):
        th = 2 * math.pi * (k + 0.5) / n_m
        ox, oz = math.sin(th), math.cos(th)
        x, z = ox * A * 0.97, ZC + oz * B * 0.97
        out = np.array((ox / A, 0.0, oz / B))
        out /= np.linalg.norm(out)
        n = out * 0.6 + np.array((0, 0.8, 0))
        n /= np.linalg.norm(n)
        c = np.array((x, RIM + 0.4, z)) + out * 0.25 - n * 0.25
        box(f"marginal_{k}", "shell", C["m_size"], "carapace",
            scute(f"tm{baby}{k}", "top", trim=True, base=6.0, ring=False, areola=False, flames=0),
            at=c, centre=c, wrot=frame_from(n, out))

    # ---------------------------------------------------------------- neck and head
    hz = D / 2 - 0.5
    box("neck", "body", [q(5.5 * S + (1.0 if baby else 0)), q(4 * S + 0.5), q(5 * S)], "skin",
        scaly(4, 2, 4.6, folds=True), at=(0, 4.0 if not baby else 3.0, hz - 1.0),
        centre=(0, 4.0 if not baby else 3.0, hz + 1.0 * S))
    if not baby:
        HC = (0, 5.0, hz + 6.0)
        W_HEAD = 6.5
        rounded(R, "head", "neck", [W_HEAD, 5.5, 7.0], "head", centre=HC, at=(0, 4.5, hz + 2.5), cut=(0.72, 0.8),
                steps=4)
        box("beak", "head", [4.0, 2.0, 2.5], "beak", horn(4.6, lo_edge=True), centre=(0, 4.25, hz + 10.25))
        box("beak_hook", "beak", [2.0, 2.0, 1.0], "beak", horn(5.0, lo_edge=True), centre=(0, 3.25, hz + 11.25))
        bone("jaw", "head", at=(0, 3.25, hz + 4.0))
        box("jaw_plate", "jaw", [4.5, 1.5, 5.5], "beak", horn(3.6, mouth=True), centre=(0, 2.75, hz + 8.0))
        EYE = (W_HEAD / 2, 5.25, hz + 7.0)
        tip = hz + 11.75
    else:
        HC = (0, 4.5, hz + 3.5)
        W_HEAD = 7.0
        rounded(R, "head", "neck", [W_HEAD, 6.0, 6.0], "head", centre=HC, at=(0, 3.5, hz + 0.5), cut=(0.62, 0.75),
                steps=4)
        box("beak", "head", [3.0, 1.5, 1.0], "beak", horn(4.8, lo_edge=True), centre=(0, 3.25, hz + 6.5))
        bone("jaw", "head", at=(0, 2.5, hz + 2.0))
        box("jaw_plate", "jaw", [3.5, 0.5, 3.5], "beak", horn(3.6, mouth=True), centre=(0, 2.25, hz + 4.75))
        EYE = (W_HEAD / 2, 4.5, hz + 4.0)
        tip = hz + 7.0
    for pid in [p["id"] for p in R.P if p["id"].startswith("head") and p.get("shape") == "box"]:
        painters.append((pid, scaly(7, 5, 5.4, chin=CHIN_Y[baby], seam=("skin", 9.0))))
    # the eyes, painted flat on the head's sides (eye_l/r are empty bones there); a heavy brow plate over each; a
    # hidden lid just inside the head that a blink scales out over the eye
    art = EYE_ART[baby]
    lid_w = 2.0
    inner = W_HEAD / 2 - 1.0 / DENSITY             # the lid's outer face, one texel inside the head's side
    LID_SHUT[baby] = round((W_HEAD / 2 + 0.15) / inner - 1.0, 3)
    eh, ew = len(art), len(art[0])
    e_top = math.floor((EYE[1] + eh / (2.0 * DENSITY)) * DENSITY + 0.5) / DENSITY
    e_front = math.floor((EYE[2] + ew / (2.0 * DENSITY)) * DENSITY + 0.5) / DENSITY
    for s in (1, -1):
        n = LR(s)
        bone(f"eye_{n}", "head", at=M(EYE, s))
        box(f"brow_{n}", "head", [1.0, 1.0, ew / DENSITY + 1.0], "head",
            scute(f"brow{baby}{n}", "top", base=5.6, ring=False, areola=False, flames=0, ramp="shell"),
            centre=M((W_HEAD / 2 - 0.25, e_top + 0.5, e_front - ew / (2.0 * DENSITY) + 0.25), s))
        box(f"lid_{n}", f"eye_{n}", [lid_w, eh / DENSITY, ew / DENSITY], "lid", scaly(7, 5, 5.4, seam=("skin", 9.0)),
            at=(0, EYE[1], EYE[2]),
            centre=M((inner - lid_w / 2, e_top - eh / (2.0 * DENSITY), e_front - ew / (2.0 * DENSITY)), s))

    # ---------------------------------------------------------------- flippers
    FL = scaly(4, 3, 5.2, edge=True)
    for s in (1, -1):
        n = LR(s)
        sh = M((W * 0.36, 3.5 if not baby else 2.75, D * 0.3), s)
        if not baby:
            box(f"flipper_f{n}", "body", [6, 1.5, 3.5], "flipper", FL, at=sh, offset=(s * 3.0, 0, 0),
                rot=(0, s * -28, s * -8))
            tip_at = R.wpos(f"flipper_f{n}", (s * 6.0, 0, 0))
            box(f"flipper_f{n}_tip", f"flipper_f{n}", [8, 1, 4.5], "flipper", FL, at=tip_at,
                offset=(s * 4.0, 0, -0.5), rot=(0, s * -22, 0))
            box(f"flipper_f{n}_end", f"flipper_f{n}_tip", [6, 0.5, 2.5], "flipper", FL, rel=(s * 8.0, 0, 0.5),
                offset=(s * 2.75, 0, 0), rot=(0, s * -14, 0))
            card(f"claw_f{n}", f"flipper_f{n}_tip", ["c", "C"], "claw", rel=(s * 3.0, 0, 1.6), offset=(0, 0, 0.25),
                 plane="xz")
            bh = M((W * 0.3, 3.0, -D * 0.33), s)
            box(f"flipper_b{n}", "body", [5, 1, 5], "flipper", FL, at=bh, offset=(s * 2.5, 0, -1.5),
                rot=(0, s * 38, s * -6))
            box(f"flipper_b{n}_end", f"flipper_b{n}", [3, 0.5, 3.5], "flipper", FL, rel=(s * 5.0, 0, -1.5),
                offset=(s * 1.25, 0, 0))
        else:
            box(f"flipper_f{n}", "body", [3.5, 1, 2.5], "flipper", FL, at=sh, offset=(s * 1.75, 0, 0),
                rot=(0, s * -28, s * -8))
            tip_at = R.wpos(f"flipper_f{n}", (s * 3.5, 0, 0))
            box(f"flipper_f{n}_tip", f"flipper_f{n}", [4.5, 0.5, 3.5], "flipper", FL, at=tip_at,
                offset=(s * 2.25, 0, -0.5), rot=(0, s * -24, 0))
            box(f"flipper_f{n}_end", f"flipper_f{n}_tip", [3.5, 0.5, 2.0], "flipper", FL, rel=(s * 4.5, 0, 0.25),
                offset=(s * 1.5, 0, 0), rot=(0, s * -14, 0))
            bh = M((W * 0.3, 2.5, -D * 0.33), s)
            box(f"flipper_b{n}", "body", [3.5, 0.5, 3.5], "flipper", FL, at=bh, offset=(s * 1.75, 0, -1.0),
                rot=(0, s * 38, s * -6))
    box("tail", "body", [q(2 * S + 0.5), 1.0, q(3.5 * S)], "skin", scaly(4, 3, 4.8), at=(0, 2.5, -D * 0.38),
        centre=(0, 2.5, -D * 0.38 - 1.5 * S))
    keep_names(R, OLD_NAMES)

    # ---------------------------------------------------------------- paint: every texel, the gear's way
    for pid, fn in painters:
        texel_paint(R, pid, fn, SIZES)
    base = {"light": 0, "brush": {"off": True}, "dither": 0, "rim": {"light": 0, "dark": 0}}
    styles = {k: dict(base, ramp=r_, tone=4) for k, r_ in (("carapace", "shell"), ("plastron", "cream"),
                                                            ("skin", "skin"), ("head", "skin"), ("beak", "cream"),
                                                            ("lid", "skin"), ("flipper", "skin"))}
    styles["claw"] = dict(base, ramp="cream", tone=4, art_key={"c": "cream:8", "C": "cream:4"})
    # the eyes: the first models' round amber eyes, flat on the head's sides (over the painted skin)
    flat_eye(R, "head", EYE, art, EYE_KEY)
    # a blink: the lid shows the head's skin with a closed-eye line across it
    closed = ["." * ew] * (eh * 5 // 8) + ["." + "k" * (ew - 2) + "."] + ["." * ew] * (eh - eh * 5 // 8 - 1)
    for s in (1, -1):
        p = next(q_ for q_ in R.P if q_["id"] == f"lid_{LR(s)}")
        p["paint"]["stamps"].append({"face": "right" if s > 0 else "left", "at": "top-left", "art": closed,
                                     "key": {"k": "skin:1"}})
    # hiding: how far the neck pulls back (the beak's tip to just under the shell's front rim)
    front_rim = ZC + B
    G = {"neck_back": round(tip - front_rim - (0.75 if not baby else 0.5), 2),
         "head_tuck": (0, 0, 0) if not baby else (-0.2, -0.25, -0.2)}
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
        "description": ("The Winterworks sea turtle hatchling: the adult's build with a big head, round amber "
                        "eyes and oversized flippers. Made at twice its in-game size (draw at 0.5)."
                        if baby else
                        "The Winterworks sea turtle, the turtle the Turtle Shell diving gear comes from: a dome of "
                        "green scute plates (dark seams, lit lips, growth rings, gold-brown areolas, tortoiseshell "
                        "flames) ringed by prismarine-trimmed marginals, a cream horn plastron, a chunky olive head "
                        "of pale-outlined plates with heavy brows, a hooked horn beak and round amber eyes, long "
                        "plated flippers.")
                       + " Every texel painted the gear's way. Minecraft pixel units, density 2.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": DENSITY,
        "defaults": {"paint": {"dither": 0, "brush": {"off": True}, "light": 0}},
        "budget": {"tris": 1400, "colors": 96},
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
