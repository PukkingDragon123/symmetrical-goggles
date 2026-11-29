"""Builds examples/sea_turtle.json and examples/sea_turtle_baby.json: the sea turtles (Winterworks, Tides & Treasures,
round 2: fully remade, fatter and very detailed).

    python examples/src/sea_turtle.py

* **Adult** (`sea_turtle`, density 2): a fat, high-domed carapace built from **rotated plates**: five vertebral
  scutes down the ridge, four costal scutes a side and a ring of 26 marginal scutes, each plate laid flat on the dome
  (tilted to its curve) over a dark core, so the seams between them read as real gaps. Every scute is painted: a dark
  seam round its edge, a lit lip, growth rings stepping in to a pale areola, amber tortoiseshell flames radiating
  from it. A pale straw plastron in plates under it. A big, blunt, beaked head of dark scales with cream seams (the
  sea turtle's head shields), a hooked horn beak over a pale lower jaw, vanilla-like eyes (a black pupil, a white
  behind it, a heavy brow scale over it); a thick wrinkled neck; long front flippers (three joints) and broad hind
  paddles covered in seamed scales, pale below, a claw on each front flipper's leading edge.
* **Baby** (`sea_turtle_baby`, density 1, built at twice its in-game size: draw it at 0.5, so its texels match the
  adult's): the same build in hatchling form: a dark slate shell of keeled plates (a raised pale keel down each
  scute), a pale rim, a big round head with big vanilla-like eyes, oversized flippers with pale edges.

Units are Minecraft pixels (16 per block). Export:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/sea_turtle.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/sea_turtle
    PYTHONHASHSEED=0 python -m lowpix mc export examples/sea_turtle_baby.json (same options)

Faces +Z, ground at y = 0, "left" is +X; the root (body, the plastron) pivots in its middle.

Contract (mods/winterworks/docs/OCEAN_UPDATE.md sections 4 and 12, ROUND_2.md section 7.4): bones shell, body, head,
flipper_fl, flipper_fr, flipper_bl, flipper_br, tail. Extra joints: neck, jaw, flipper_fl_tip / flipper_fr_tip (the
outer front paddles) and flipper_fl_end / flipper_fr_end, flipper_bl_end / flipper_br_end, eye_l/r (empty bones at
the painted eyes), lid_l/r (the brow scales: scale y up to shut the eye). Clips: idle 4.0, walk 1.6, swim 2.0 (baby
1.2), bask 5.0 (loops), dig 2.0, **hide** 0.5 (head and flippers drawn into the shell: hold the last frame),
**hidden** 3.0 (loop: the hidden pose, breathing; a nervous shiver), **peek** 1.8 (from hidden: the head creeps out,
looks left and right, then the flippers come out to the rest pose). No glow. Part names from the earlier designs that
are no longer drawn stay as empty bones (name compatibility).
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_life_kit import (LIGHT, LR, M, ROOT, Rig, add, combine, dump, flat, frame_from, ground_lock,  # noqa
                          keep_names, keys, local_marks, marks, osc, pos, r, ramps, rest_on_ground, ring, sc, shake,
                          swirls, timeline, vanilla_eye)

RAMPS_ADULT = ramps("shell", "straw", "horn", "ink", "glint", "eyewhite",
                    # tortoiseshell flames on the scutes
                    amber=["#6e4a1f", "#8a5f28", "#a77834", "#c39343", "#d8ad5a"],
                    # the head and flipper scales: dark brown shields (their seams are straw)
                    # leathery grey-olive skin (the neck and tail)
                    olive=["#33322a", "#403e33", "#4e4b3d", "#5d5947", "#6c6852", "#7c775e", "#8d876b"],
                    hscale=["#2c2216", "#3a2d1c", "#4a3a24", "#5b482d", "#6d5737", "#806742"])
RAMPS_BABY = ramps("slate", "horn", "ink", "glint", "eyewhite",
                   ash=["#6f7774", "#838b88", "#98a09c", "#adb4b0", "#c2c8c3"],
                   # the hatchling's shell: very dark slate-brown
                   dusk=["#1d1f1f", "#252828", "#2e3231", "#383d3b", "#434946", "#4f5652"])


def build(baby):
    """Parts, styles and the feet for ground locking."""
    D = 1 if baby else 2
    R = Rig(density=D, bone_style="neck")
    part, bone, card = R.part, R.bone, R.card

    def q(v):            # snap a length to whole texels
        return max(1.0 / D, round(float(v) * D) / D)

    if not baby:
        P = dict(plast=[22, 3, 26], y0=4.0, a=13.5, c=16.0, h=10.5, vert=(8, 2, 7), cost=(8, 2, 7.5), marg=(5, 1.5, 4),
                 n_marg=26, neck=[7, 6, 7], head=[10, 8, 9], neck_z=13, eye=(1.5, 1.5, 1.0),
                 ff=[(10, 2, 6.5), (9, 1.5, 6), (6, 1, 4)], fb=[(7, 1.5, 6.5), (5, 1, 5)], tail=[3, 2, 4])
    else:
        P = dict(plast=[12, 2, 14], y0=2.5, a=7.5, c=8.5, h=6.0, vert=(5, 1, 4), cost=(4, 1, 4), marg=(3, 1, 2),
                 n_marg=20, neck=[5, 4, 3], head=[8, 7, 7], neck_z=7, eye=(3, 2, 1),
                 ff=[(6, 1, 4), (6, 1, 4), (4, 1, 3)], fb=[(4, 1, 3), (3, 1, 3)], tail=[2, 1, 2])
    a, c, h, y0 = P["a"], P["c"], P["h"], P["y0"]

    # ------------------------------------------------------------ plastron (the root) and the dome's dark core
    px, py, pz = P["plast"]
    part("body", None, [px, py, pz], "plastron", at=(0, py / 2, 0), centre=(0, py / 2, 0))
    bone("shell", "body", at=(0, y0, 0))
    # the core fills the dome under the plates, in three stepped layers of three crossing boxes (an ellipse in steps)
    layers = [(y0 - 0.5, 0.0), (y0 + h * 0.35, 0.35), (y0 + h * 0.62, 0.62)]
    for li, (ylo, t) in enumerate(layers):
        yhi = layers[li + 1][0] if li + 1 < len(layers) else y0 + h * 0.86
        k = math.sqrt(max(0.0, 1 - ((yhi - y0) / h) ** 2))      # the dome's cross-section at the layer's top
        ar, cr = a * k - 0.7, c * k - 0.7
        for bi, (fx, fz) in enumerate(((0.96, 0.3), (0.3, 0.96), (0.74, 0.66))):
            part(f"core_{li}_{bi}", "shell", [q(2 * ar * fx), q(yhi - ylo), q(2 * cr * fz)], "core",
                 centre=(0, (ylo + yhi) / 2, -0.5 if baby else -0.5))

    def dome(x, z):
        """The dome's surface point and normal over (x, z)."""
        s = max(0.0, 1 - (x / a) ** 2 - (z / c) ** 2)
        y = y0 + h * math.sqrt(s)
        n = np.array((x / a ** 2, max(y - y0, 0.4) / h ** 2, z / c ** 2))
        return np.array((x, y, z)), n / np.linalg.norm(n)

    PLATES = []

    def plate(id, x, z, size, sink=0.6, style="scute"):
        p, n = dome(x, z)
        ctr = p - n * (size[1] / 2 - sink)
        part(id, "shell", [q(s) for s in size], style, at=ctr, centre=ctr, wrot=frame_from(n))
        PLATES.append(id)

    # vertebral scutes down the ridge (front to back), costal scutes either side
    for i, z in enumerate((0.64, 0.33, 0.0, -0.33, -0.64)):
        plate(f"vertebral_{i}", 0.0, z * c, P["vert"])
    for s in (1, -1):
        for i, z in enumerate((0.48, 0.16, -0.17, -0.5)):
            plate(f"costal_{LR(s)}{i}", s * a * 0.56, z * c * (1.0 if i else 0.98), P["cost"])
    # the marginal ring round the rim: each plate tilted out over the edge, a nuchal notch over the neck
    mw, mt, md = P["marg"]
    n_m = P["n_marg"]
    for i in range(n_m):
        th = 2 * math.pi * (i + 0.5) / n_m
        ox, oz = math.sin(th), math.cos(th)
        x, z = ox * a * 0.98, oz * c * 0.98
        out = np.array((x / a ** 2, 0.0, z / c ** 2))
        out /= np.linalg.norm(out)
        n = out * 0.82 + np.array((0, 0.57, 0))
        n /= np.linalg.norm(n)
        ctr = np.array((x, y0 + 0.4, z)) + out * 0.3 - n * (mt / 2 - 0.4)
        tangent = np.cross(n, out)
        part(f"marginal_{i}", "shell", [q(mw), q(mt), q(md)], "marginal", at=ctr, centre=ctr,
             wrot=frame_from(n, out if abs(out[1]) < 1 else (0, 0, 1)))
        PLATES.append(f"marginal_{i}")

    # ------------------------------------------------------------ neck, head, beak, jaw
    nx, ny, nz = P["neck"]
    NZ = P["neck_z"]
    part("neck", "body", [nx, ny, nz], "neck", at=(0, y0 + 0.5, NZ - 2), centre=(0, y0 + ny / 2 - 0.5, NZ - 2 + nz / 2))
    hx, hy, hz = P["head"]
    HZ = NZ - 2 + nz - 1.0              # the head's back
    HY = y0 + (1.0 if not baby else 0.5)
    part("head", "neck", [hx, hy, hz], "head", at=(0, HY + hy / 2, HZ), centre=(0, HY + hy / 2, HZ + hz / 2))
    FRONT = HZ + hz
    # a rounded crown over the skull, a blunt snout in front
    part("crown", "head", [q(hx * 0.8), 1.0, q(hz * 0.75)], "head", centre=(0, HY + hy + 0.5, HZ + hz * 0.5))
    if not baby:
        part("snout", "head", [8, 4.5, 2], "head", centre=(0, HY + 3.75, FRONT + 1.0))
        # the beak: a hooked horn upper bill under the snout, a pale lower jaw
        part("beak", "head", [7, 2.5, 3], "beak", centre=(0, HY + 1.75, FRONT + 1.5))
        part("beak_hook", "beak", [3, 2, 1.5], "beak", at=(0, HY + 2.0, FRONT + 3.0), centre=(0, HY + 1.0, FRONT + 2.75),
             rot=(24, 0, 0))
        bone("jaw", "head", at=(0, HY + 1.0, HZ + 2.0))
        part("jaw_plate", "jaw", [7, 1.5, 8.5], "beak_low", centre=(0, HY - 0.25, HZ + 2.0 + 4.25 + 0.5))
        part("chin", "jaw", [8, 1, 5], "chin", centre=(0, HY - 0.5, HZ + 2.5 + 0.5))
    else:
        part("snout", "head", [7, 4, 1], "head", centre=(0, HY + 3.0, FRONT + 0.5))
        part("beak", "head", [5, 2, 2], "beak", centre=(0, HY + 1.0, FRONT + 1.0))
        bone("jaw", "head", at=(0, HY + 1.0, HZ + 2.0))
        part("jaw_plate", "jaw", [5, 1, 6], "beak_low", centre=(0, HY - 0.5, HZ + 2.0 + 3.0 + 0.5))
    # the eyes: painted on the head's sides; the brow scale over each (`lid`) closes it by scaling down over the eye
    ew, eh, _ = P["eye"]
    EYE_TOP = round((HY + hy * (0.72 if not baby else 0.7)) * D) / D
    EYE_FRONT = FRONT - (2.0 if not baby else 1.5)
    for s in (1, -1):
        n = LR(s)
        bone(f"eye_{n}", "head", at=M((hx / 2, EYE_TOP - eh / 2, EYE_FRONT - ew / 2), s))
        lt = 1.0 / D
        part(f"lid_{n}", f"eye_{n}", [lt, lt, q(ew + 1.0 / D)], "lid",
             at=M((hx / 2 + lt / 2, EYE_TOP + lt, EYE_FRONT - ew / 2), s),
             centre=M((hx / 2 + lt / 2, EYE_TOP + lt / 2, EYE_FRONT - ew / 2), s))

    # ------------------------------------------------------------ flippers: long front wings, broad hind paddles
    (f0, f1, f2), (b0, b1) = P["ff"], P["fb"]
    for s in (1, -1):
        n = LR(s)
        root = M((a * 0.62, y0 + (0.2 if not baby else 0.0), c * 0.42), s)
        part(f"flipper_f{n}", "body", list(f0), "flipper", at=root, offset=(s * f0[0] / 2, 0, -f0[2] * 0.2),
             rot=(0, s * -22, s * -8))
        tip = R.wpos(f"flipper_f{n}", (s * (f0[0] - 0.5), 0, -f0[2] * 0.2))
        part(f"flipper_f{n}_tip", f"flipper_f{n}", list(f1), "flipper", at=tip, offset=(s * f1[0] / 2, 0, -0.5),
             rot=(0, s * 30, 0))
        part(f"flipper_f{n}_end", f"flipper_f{n}_tip", list(f2), "flipper",
             rel=(s * (f1[0] - 0.5), 0, -0.5), offset=(s * f2[0] / 2, 0, -0.5 * (1 if not baby else 0)),
             rot=(0, s * 24, 0))
        hroot = M((a * 0.5, y0 - (0.3 if not baby else 0.5), -c * 0.62), s)
        part(f"flipper_b{n}", "body", list(b0), "flipper", at=hroot, offset=(s * b0[0] / 2, 0, -b0[2] * 0.25),
             rot=(0, s * 42, s * -6))
        part(f"flipper_b{n}_end", f"flipper_b{n}", list(b1), "flipper", rel=(s * (b0[0] - 0.5), 0, -b0[2] * 0.25),
             offset=(s * b1[0] / 2 * 0.8, 0, -0.5 if not baby else 0), rot=(0, s * 14, 0))
    tx, ty, tz = P["tail"]
    part("tail", "body", [tx, ty, tz], "neck", at=(0, y0 - 0.5, -c * 0.86), centre=(0, y0 - 0.5, -c * 0.86 - tz / 2))

    keep_names(R, {"shell_0": "shell", "shell_1": "shell", "shell_2": "shell", "shell_3": "shell", "shell_4": "shell",
                   "shell_serration": "shell", "skin_band": "body", "head_y": "head", "head_z": "head",
                   "head_m": "head", "beak_hook": "beak", "chin": "jaw",
                   "claw_fl": "flipper_fl_tip", "claw_fr": "flipper_fr_tip"})

    # ---------------------------------------------------------------- paint
    if not baby:
        sh, skin, pale, scl, flame = "shell", "olive", "straw", "hscale", "amber"
    else:
        sh, skin, pale, scl, flame = "dusk", "slate", "ash", "slate", "ash"
    styles = {
        "core": flat(sh, 0.4, grain=0, rim=0, dark=0, falloff=0),
        "scute": flat(sh, 3.2 if not baby else 3.6, grain=0.6, rim=0, dark=0),
        "marginal": flat(sh, 2.8 if not baby else 2.6, grain=0.5, rim=0, dark=0),
        "plastron": flat(pale, 2.2, grain=0.6),
        "neck": flat(skin, 2.8 if not baby else 3.4, grain=0.5),
        "head": flat(scl, 2.6 if not baby else 4.4, grain=0.4),
        "beak": flat("horn", 2.2, grain=0.4) if not baby else flat("slate", 2.0, grain=0.3),
        "beak_low": flat(pale, 2.0,
                         {"id": "mouth", "op": "fill", "ramp": "horn", "tone": 0.3, "faces": ["top"]}, grain=0.3),
        "chin": flat(pale, 1.6, grain=0.3),
        "lid": flat(scl, 1.6 if not baby else 2.2, grain=0, rim=0),
        "flipper": flat(scl, 2.6 if not baby else 3.0, grain=0.4),
    }
    KEY = {"S": f"{sh}:0", "s": f"{sh}:1", "L": f"{sh}:{5 if not baby else 4}", "l": f"{sh}:4",
           "g": f"{sh}:2", "A": f"{sh}:{4 if not baby else 2}", "R": f"{pale}:{1 if not baby else 2}",
           "f": f"{flame}:{2 if not baby else 1}", "F": f"{flame}:{3 if not baby else 2}",
           "K": f"{'dusk' if baby else flame}:{5 if baby else 4}",
           "p": f"{pale}:{3 if not baby else 2}", "z": f"{pale}:2" if not baby else "slate:6", "P": f"{pale}:{1 if not baby else 1}",
           "q": f"{pale}:{2 if not baby else 3}",
           "d": f"{scl}:{1 if not baby else 3}", "e": f"{scl}:{4 if not baby else 5}", "n": f"{skin}:{1 if not baby else 2}",
           "w": f"{skin}:{4 if not baby else 5}", "c": "horn:4" if not baby else "ash:4",
           "k": "ink:0", "W": "eyewhite:2", "x": "eyewhite:1", "u": f"{scl}:0", "b": f"{scl}:0"}

    rng = random.Random(11 if not baby else 23)

    def scute(pid, big):
        """A scute's top face: a seam round the edge, a lit lip on its front and left edges, growth rings stepping in
        to a pale areola, flame streaks radiating from it (a keel down the middle for the hatchling)."""
        ang = [rng.uniform(0, 2 * math.pi) for _ in range(rng.randint(3, 5))]
        cxo, cyo = rng.uniform(-0.15, 0.15), rng.uniform(0.05, 0.25)

        def fn(u, v, f, W, H):
            if f != "top":
                if f == "bottom":
                    return "."
                return "l" if v == 0 else ("S" if v == H - 1 else "s")
            if not big and v == H - 1:
                return "R" if baby else "l"     # the rim's outer edge
            if u in (0, W - 1) or v in (0, H - 1):
                return "S"
            if baby and big and abs(u + 0.5 - W / 2) < 0.6:
                return "K"
            if u == 1 or v == H - 2:
                return "L"
            cx, cy = W / 2 * (1 + cxo), H / 2 * (1 + cyo)
            du, dv = (u + 0.5 - cx) / (W / 2), (v + 0.5 - cy) / (H / 2)
            ringd = max(abs(du), abs(dv))
            if ringd < 0.28:
                return "A"
            if not baby:
                th = math.atan2(dv, du)
                for a0 in ang:
                    if abs((th - a0 + math.pi) % (2 * math.pi) - math.pi) < 0.16 + 0.1 * (1 - ringd):
                        return "F" if ringd < 0.55 else "f"
            k = int(ringd * (W / 2) / (1.0 if baby else 1.5))
            if big and k % 2 == 1 and ringd < 0.9:
                return "g"
            return "."
        local_marks(R, pid, fn, KEY)

    for pid in PLATES:
        scute(pid, not pid.startswith("marginal"))

    # the plastron: pale plates divided by seams (down the middle, across, the bridge seams along the sides)
    def plastron(x, y, z, f):
        if f == "top":
            return "."
        if f == "bottom":
            if abs(x) < 0.5 / D * 1.01 or any(abs(z - zz) < 0.5 / D * 1.01 for zz in (c * 0.55, c * 0.2, -c * 0.2,
                                                                                         -c * 0.55)):
                return "P"
            if abs(abs(x) - px * 0.36) < 0.5 / D * 1.01:
                return "P"
            return "."
        if y > py - 0.5 / D * 1.01:
            return "p"
        return "P" if (z * D) % (6 if not baby else 4) < 1 else "."
    marks(R, "body", plastron, KEY)

    # head shields: dark scales with pale seams (a voronoi of seeds spread over the head), a pale throat
    def shields(seed, spacing, pts_box, throat=None, ringed=True):
        """Scales: a jittered-grid voronoi in each face's plane (mirror-symmetric across x), every scale dark with a
        1-texel pale seam round it and a lighter middle."""
        rr = random.Random(seed)
        cache = {}

        def seeds(axes):
            if axes not in cache:
                (lo0, hi0), (lo1, hi1) = (pts_box[axes[0]], pts_box[axes[1]])
                pts = []
                i0 = lo0
                row = 0
                while i0 < hi0 + spacing:
                    j0 = lo1 + (spacing / 2 if row % 2 else 0)
                    while j0 < hi1 + spacing:
                        pts.append((i0 + rr.uniform(-0.3, 0.3) * spacing, j0 + rr.uniform(-0.3, 0.3) * spacing))
                        j0 += spacing
                    i0 += spacing * 0.87
                    row += 1
                cache[axes] = np.array(pts)
            return cache[axes]

        def fn(x, y, z, f):
            if throat is not None and (f == "bottom" or y < throat):
                return "q" if f != "bottom" else "p"
            axes = (2, 1) if f in ("left", "right") else ((0, 1) if f in ("front", "back") else (0, 2))
            v = (abs(x), y, z)
            S = seeds(axes)
            d = np.sqrt((S[:, 0] - v[axes[0]]) ** 2 + (S[:, 1] - v[axes[1]]) ** 2)
            i1, i2 = np.argsort(d)[:2]
            if d[i2] - d[i1] < 0.8 / D:
                return "z"
            if d[i1] < spacing * 0.2:
                return "e"
            if ringed and d[i2] - d[i1] < 2.2 / D:
                return "d"
            return "."
        return fn

    head_fn = shields(5 if not baby else 9, 3.6 if not baby else 3.4,
                      ((-hx / 2 - 1, hx / 2 + 1), (HY - 1, HY + hy + 1), (HZ - 1, FRONT + 1)),
                      throat=HY + (2.5 if not baby else 2.0))
    eye = vanilla_eye(EYE_TOP, EYE_FRONT, w=ew, h=eh, pupil=ew * 2 / 3, lid=True,
                      under=not baby)
    # the white of the eye: 'W' bright on top, 'x' below; the lid line dark
    EKEY = dict(KEY, w="eyewhite:1", l=f"{scl}:0")
    marks(R, "head", combine(eye, head_fn), EKEY)
    marks(R, "crown", head_fn, KEY)
    marks(R, "snout", head_fn, KEY)
    if not baby:
        marks(R, "beak", lambda x, y, z, f: "c" if f in ("front", "left", "right") and y < HY + 1.0 else ".", KEY)

    # the neck and tail: wrinkled skin (folds in wavy rings round it), a paler throat
    _wr = swirls(31 if not baby else 37, 3.0 if not baby else 4.0, levels=(-0.3, 0.35), width=0.12, ch="n")

    def neck(x, y, z, f):
        if f == "bottom" or y < y0 + (0.8 if not baby else 0.5):
            return "q"
        if (int(math.floor(z * D)) + (2 if f == "top" else 0) + int(1.5 * math.sin(x * 1.3 + y))) % \
                (5 if not baby else 3) == 0:
            return "n"
        return _wr(x, y, z, f)
    marks(R, "neck", neck, KEY)
    marks(R, "tail", neck, KEY)

    # flippers: seamed scales on top (bigger near the root), a pale underside, a pale trailing edge, a claw
    for p in R.P:
        pid = p["id"]
        if not pid.startswith("flipper") or p.get("shape") != "box":
            continue
        sfn = shields(sum(map(ord, pid)), 2.8 if not baby else 3.6,
                      tuple((abs(float(v)) - 14, abs(float(v)) + 14) for v in R.F[pid][1]), ringed=False)

        def fl(x, y, z, f, sfn=sfn):
            if f == "bottom":
                return "q"
            return sfn(x, y, z, f)
        marks(R, pid, fl, KEY, faces=("top", "front", "back", "left", "right"))

        def edge(u, v, f, W, H, pid=pid):
            if f == "top" and v == H - 1:
                return "q"                 # the pale trailing edge
            if f == "top" and pid.endswith("_tip") and pid.startswith("flipper_f") and v == 0 and \
                    abs(u - W * 0.35) < 1.0 / D * 1.01 * (2 if not baby else 1):
                return "c"                 # the claw on the leading edge
            return "."
        local_marks(R, pid, edge, KEY, faces=("top",))
    feet = [p["id"] for p in R.P if p.get("shape") == "box"]
    return R, styles, feet, P


# ======================================================================= animation
def animate(R, baby, P):
    REST = {}
    LIDS = ["lid_l", "lid_r"]
    A = {}
    k = 1.15 if baby else 1.0
    u = 0.55 if baby else 1.0            # translations scale with the build
    SHUT = 3.0 if baby else 3.4

    def blink(t, dur=0.35):
        out = []
        for lid in LIDS:
            out.append(keys(lid, None, [[0, [0, 0, 0]], [t, [0, 0, 0]], [t + dur * 0.4, [0, SHUT, 0]],
                                        [t + dur * 0.6, [0, SHUT, 0]], [t + dur, [0, 0, 0]]], ch="scale"))
        return out

    # idle: on the sand or the seabed: slow breaths, the head looks round and blinks, a flipper twitches
    L = 4.0
    A["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=blink(2.6) + [
        osc("body", None, [0.012, 0.025, 0.008], 2, 0.0, ch="scale"), osc("shell", "x", -0.8, 2, 0.1),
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
    ], lift=[[0, 0], [0.4, 0.6 * u], [0.8, 0], [1.2, 0.6 * u], [1.6, 0]])

    # swim: underwater flight: both front flippers sweep down and back together in long strokes and feather on the
    # return, the hind flippers steer, the body rises and dips a little with each stroke, the head held steady
    L = 2.0 if not baby else 1.2
    up = add(r("flipper_fl", 0, -10, 34), r("flipper_fr", 0, 10, -34), r("flipper_fl_tip", 0, 0, 18),
             r("flipper_fr_tip", 0, 0, -18), r("flipper_fl_end", 0, 0, 10), r("flipper_fr_end", 0, 0, -10))
    down = add(r("flipper_fl", -10, 24, -38), r("flipper_fr", -10, -24, 38), r("flipper_fl_tip", 20, 0, -16),
               r("flipper_fr_tip", 20, 0, 16), r("flipper_fl_end", 10, 0, -12), r("flipper_fr_end", 10, 0, 12))
    A["swim"] = timeline(L, [(0.0, up, None), (0.45 * L, down, "ease"), (L, up, "ease")], loop=True, lock=False,
                         extra=[osc("body", None, [0, 0.8 * u, 0], 1, 0.6, ch="position"),
                                osc("body", "x", 3, 1, 0.55),
                                osc("flipper_bl", "y", 14, 1, 0.3), osc("flipper_br", "y", -14, 1, 0.3),
                                osc("flipper_bl", "z", -8, 1, 0.5), osc("flipper_br", "z", 8, 1, 0.5),
                                osc("flipper_bl_end", "z", -10, 1, 0.6), osc("flipper_br_end", "z", 10, 1, 0.6),
                                osc("neck", "x", -3, 1, 0.1), osc("head", "x", 3, 1, 0.15),
                                osc("tail", "y", 8, 1, 0.4)])
    A["swim"]["grounded"] = False

    # bask: lying flat in the sun, flippers splayed on the sand, neck stretched out, eyes shut, slow deep breaths
    FLAT = add(r("flipper_fl", 0, 18, -4), r("flipper_fr", 0, -18, 4), r("flipper_fl_tip", 0, 10, 0),
               r("flipper_fr_tip", 0, -10, 0), r("flipper_bl", 0, -16, 0), r("flipper_br", 0, 16, 0),
               r("neck", 10), r("head", 8), sc("lid_l", 0, SHUT, 0), sc("lid_r", 0, SHUT, 0))
    L = 5.0
    A["bask"] = timeline(L, [(0.0, FLAT, None), (L, FLAT, None)], loop=True, extra=[
        osc("body", None, [0.015, 0.03, 0.012], 1, 0.0, ch="scale"), osc("shell", "x", -1.0, 1, 0.1),
        osc("neck", "x", 2, 1, 0.2),
        keys("lid_l", None, [[0, [0, 0, 0]], [3.2, [0, 0, 0]], [3.5, [0, -SHUT * 0.7, 0]], [3.9, [0, -SHUT * 0.7, 0]],
                             [4.2, [0, 0, 0]], [5.0, [0, 0, 0]]], ch="scale"),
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

    # hide: head and flippers drawn into the shell (0.5 s, then hold the last frame): the neck pulls straight back
    # under the nuchal scutes, the head ducks, the eyes shut; the front flippers fold back along the sides and tuck
    # under the marginal ring, the hind ones fold in, the tail curls under; the shell drops onto the plastron
    c = P["c"]
    a = P["a"]
    HID = add(pos("neck", 0, -0.6 * u, -P["neck"][2] - P["head"][2] * 0.75), r("neck", 14), r("head", 16),
              sc("lid_l", 0, SHUT, 0), sc("lid_r", 0, SHUT, 0), r("jaw", -2),
              r("flipper_fl", 0, 78, -14), r("flipper_fr", 0, -78, 14),
              pos("flipper_fl", -a * 0.42, 0.2 * u, -c * 0.12), pos("flipper_fr", a * 0.42, 0.2 * u, -c * 0.12),
              r("flipper_fl_tip", 0, -12, 0), r("flipper_fr_tip", 0, 12, 0),
              sc("flipper_fl", -0.45, 0, -0.2), sc("flipper_fr", -0.45, 0, -0.2),
              r("flipper_bl", 0, -40, -10), r("flipper_br", 0, 40, 10),
              pos("flipper_bl", -a * 0.3, 0.2 * u, c * 0.08), pos("flipper_br", a * 0.3, 0.2 * u, c * 0.08),
              sc("flipper_bl", -0.45, 0, -0.3), sc("flipper_br", -0.45, 0, -0.3),
              pos("tail", 0, 0.2 * u, P["tail"][2] * 0.9), sc("tail", -0.2, -0.2, -0.5),
              pos("shell", 0, -0.5 * u, 0))
    A["hide"] = timeline(0.5, [(0.0, REST, None), (0.08, add(r("neck", -6), r("head", -10), sc("lid_l", 0, -0.3, 0),
                                                              sc("lid_r", 0, -0.3, 0)), "out"),
                               (0.32, add(HID, pos("shell", 0, -0.3 * u, 0)), "in"), (0.5, HID, "ease")],
                         extra=[ring("shell", 0.32, 2.5, freq=9, decay=10, axis=2, end=0.5)])
    # hidden: the hidden pose held, breathing slowly; now and then a nervous shiver of the shell
    L = 3.0
    A["hidden"] = timeline(L, [(0.0, HID, None), (L, HID, None)], loop=True, extra=[
        osc("shell", None, [0.01, 0.02, 0.01], 1, 0.0, ch="scale"),
        shake("shell", 1.9, 2.4, 1.5, freq=10, axis=2),
    ])
    # peek: from hidden, the head creeps out a little and looks left, then right, then everything comes out
    HALF = add(HID, pos("neck", 0, 0.3 * u, (P["neck"][2] + P["head"][2] * 0.75) * 0.45), r("neck", -10), r("head", -16),
               sc("lid_l", 0, -SHUT, 0), sc("lid_r", 0, -SHUT, 0))
    A["peek"] = timeline(1.8, [(0.0, HID, None), (0.25, HID, "ease"), (0.55, HALF, "out"),
                               (0.8, add(HALF, r("neck", 0, 14), r("head", 0, 12)), "ease"),
                               (1.05, add(HALF, r("neck", 0, -14), r("head", 0, -12)), "ease"),
                               (1.25, HALF, "ease"), (1.8, REST, "out_back")],
                         extra=blink(1.15, 0.2))
    return A


def make(baby):
    R, styles, feet, P = build(baby)
    D = 1 if baby else 2
    name = "Sea Turtle Baby" if baby else "Sea Turtle"
    spec = {
        "name": name,
        "description": ("The Winterworks sea turtle hatchling: a dark slate shell of keeled plates with a pale rim, a "
                        "big round head with big vanilla-like eyes, oversized pale-edged flippers. Made at twice its "
                        "in-game size (draw at 0.5)."
                        if baby else
                        "The Winterworks sea turtle: a fat, high dome of rotated scute plates (growth rings, amber "
                        "tortoiseshell flames, dark seams), a straw plastron, a blunt beaked head of dark shields with "
                        "cream seams, vanilla-like eyes under a heavy brow scale, a wrinkled neck, seamed-scale "
                        "flippers with pale edges and a claw.")
                       + f" Minecraft pixel units, density {D}.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": D,
        "budget": {"tris": 1300 if not baby else 1100, "colors": 64},
        "light": LIGHT,
        "minecraft": {"fps": 20},
        "anim_ground_tolerance": 0.6,
        "render": {"background": "#c9b98a" if not baby else "#d8cba0", "hero": [38, 22], "shadow": 0.5},
        "palette": {"ramps": RAMPS_BABY if baby else RAMPS_ADULT},
        "styles": styles,
        "parts": R.P,
        "animations": animate(R, baby, P),
    }
    rest_on_ground(spec["parts"], D)
    ground_lock(spec, "body", None)
    return spec


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples")
    dump(make(False), os.path.join(out_dir, "sea_turtle.json"))
    dump(make(True), os.path.join(out_dir, "sea_turtle_baby.json"))
