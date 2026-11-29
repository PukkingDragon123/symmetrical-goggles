"""Builds examples/sea_turtle.json and examples/sea_turtle_baby.json: the overhauled sea turtles (Winterworks, Tides &
Treasures; round 4: Minecraft-style, a stepped layered dome, a nicer beaked head, long tapered front flippers, the
first models' round eyes, density 4).

    python examples/src/sea_turtle.py

* **Adult** (a 21 x 26 px shell, about 39 px from beak to tail, 10 px tall, flippers spread about 57 px): the
  carapace is a stepped, layered dome: five layers (`shell_0..4`), each three nested boxes (a rounded plan), each a
  step smaller and higher so the steps follow the dome. The scutes are painted over the steps in plan: five
  vertebrals, four costals a side and a ring of marginals, warm brown with light rays radiating from each scute's
  growth centre and darker seams (a hawksbill / green sea turtle look); the seams run down the risers. A pale straw
  plastron; a rounded skull with a hooked horn beak; skin of soft pale-edged scale patches (big plates on the head);
  long, swept, tapering front flippers (three joints and a claw) and small rounded hind flippers.
* **Baby** (`sea_turtle_baby`, a 12.5 x 14 px shell, about 23 px long, made at twice its in-game size, drawn at 0.5):
  a cute hatchling in the adult's colours: a big round head, a high stepped shell of four layers, big flippers.
* **Eyes** (round 4, the user: "use the old high-res one"): the first models' round amber eyes (a dark ring, an
  amber iris lit low, a round black pupil, a catch-light) at density 4, painted flat on the head's sides. `lid_l/r`
  are lids hidden one texel inside the head: a blink (or a shut eye) scales them out along x by LID_SHUT, so they
  cover the eye with a closed-eye line.

Units are Minecraft pixels (16 per block), density 4: every box is a whole number of texels, so both models export
1:1 to vanilla entity models:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/sea_turtle.json --mod mods/winterworks --modid winterworks \
        --package dev.lowpix.winterworks.client.lowpix -o out/sea_turtle      (and sea_turtle_baby.json)

Faces +Z, ground at y = 0, "left" is +X; the root (body) pivots in the middle of the plastron. The adult is drawn at
1.0, the baby at 0.5 (SeaTurtleRenderer.BABY_SCALE).

Contract (mods/winterworks/docs/OCEAN_UPDATE.md sections 4 and 12): bones shell, body, head, flipper_fl, flipper_fr,
flipper_bl, flipper_br, tail. Extra joints: neck, jaw, beak, beak_hook, flipper_fl_tip / flipper_fr_tip,
flipper_fl_end / flipper_fr_end (the flipper's outer joints), claw_fl / claw_fr, flipper_bl_end / flipper_br_end,
eye_l/r (empty bones at the painted eyes), lid_l/r (the hidden lids). Clips: idle 4.0, walk 1.6, swim 2.0 (baby
1.2), bask 5.0 (loops), dig 2.0 (laying eggs; for the baby, digging out of the nest), **hide** 0.5 (head and flippers
drawn in under the shell: hold its last frame while hidden), **hidden** 3.0 (loop: the hidden pose, breathing, a
nervous shiver now and then), **peek** 1.8 (from hidden: the head creeps out, looks left and right, then everything
comes back out to the rest pose). No glow. Part names from the earlier designs that are no longer drawn stay as
empty bones.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (LIGHT, LR, M, ROOT, Rig, add, dump, flat_eye, ground_lock, keep_names, keys,  # noqa
                            marks, osc, pos, r, ramps, rest_on_ground, ring, round_eye, rounded, sc, shake,
                            timeline, wave)

DENSITY = 4
# the eyes (round 4, the user: "use the old high-res one"): the first models' round amber eyes (round_eye: a dark
# ring, an amber iris lit low, a round black pupil and a catch-light) at density 4, painted flat on the head
EYE_ART = {False: round_eye(12, pupil=4), True: round_eye(14, pupil=6)}
EYE_KEY = {"k": "skin:1", "i": "amber:1", "I": "amber:2", "J": "amber:4", "p": "pupil:0", "W": "cream:7"}
RAMPS = ramps("pupil", "straw", "horn", "amber", "cream",
              # carapace scutes: warm chestnut brown, dark seams to amber streak lights
              scute=["#1c0e06", "#2c170a", "#3e220e", "#523014", "#683f1a", "#7e5021", "#94622a", "#a97634",
                     "#bd8b41", "#cfa253", "#dfba6b", "#ecd18c"],
              # skin: olive-brown leather; the scales' pale edges are its light end
              skin=["#191a10", "#262718", "#343521", "#43442b", "#535435", "#64653f", "#76764b", "#898858", "#9d9b68",
                    "#b2af7c", "#c7c495", "#dad7b0"])
RIM = {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -1.0}
# how far the hidden lids (lid_l/r) scale out along x to cover the eyes: adult, baby (set in build)
LID_SHUT = {False: 0.0, True: 0.0}


# ======================================================================= the carapace: the dome its steps follow
class Dome:
    """The carapace surface: a plan outline (a superellipse, blunter in front, longer and narrower behind) and a dome
    over it, y = y_rim + H (1 - rho^2)^q, where rho is 0 at the shell's centre and 1 on its rim."""

    def __init__(self, W, Df, Db, H, y_rim, zc, n=2.3, taper=0.16, q=0.55):
        self.W, self.Df, self.Db, self.H, self.y_rim, self.zc, self.n, self.taper, self.q = \
            W, Df, Db, H, y_rim, zc, n, taper, q

    def r(self, th):
        sx, sz = math.sin(th), math.cos(th)
        a = self.W / 2 * (1 - self.taper * max(0.0, -sz))
        b = self.Df if sz > 0 else self.Db
        return 1.0 / ((abs(sx) / a) ** self.n + (abs(sz) / b) ** self.n) ** (1.0 / self.n)

    def polar(self, x, z):
        th = math.atan2(x, z - self.zc)
        return math.hypot(x, z - self.zc) / self.r(th), th

    def plan(self, rho, th):
        rr = self.r(th)
        return rho * rr * math.sin(th), self.zc + rho * rr * math.cos(th)

    def y(self, x, z):
        rho, _ = self.polar(x, z)
        return self.y_rim + self.H * max(0.0, 1.0 - rho * rho) ** self.q

    def point(self, x, z):
        return np.array((x, self.y(x, z), z))

    def halfwidth(self, z, rho=1.0):
        """Half the plan width at z (where the outline, or the contour rho, crosses it)."""
        lo, hi = 0.0, self.W
        for _ in range(40):
            mid = (lo + hi) / 2
            if self.polar(mid, z)[0] < rho:
                lo = mid
            else:
                hi = mid
        return lo

    def normal(self, x, z, e=0.05):
        gx = (self.y(x + e, z) - self.y(x - e, z)) / (2 * e)
        gz = (self.y(x, z + e) - self.y(x, z - e)) / (2 * e)
        v = np.array((-gx, 1.0, -gz))
        return v / np.linalg.norm(v)


SCUTE_KEY = {"S": "scute:3", "L": "scute:7", "a": "scute:9", "k": "scute:4", "K": "scute:9"}


# ======================================================================= the build
# the shell's plan (W wide, Df in front of and Db behind its centre), its dome (H over the rim at y_rim) and the
# stepped layers it is built from: (bottom y, top y), the rim first
ADULT = {"W": 21.0, "Df": 12.0, "Db": 14.0, "H": 6.5, "y_rim": 4.0, "zc": 0.0, "q": 0.55, "T": 1.0,
         "nv": 5, "nc": 4, "nm": 22, "vw": 7.5, "cw": 7.0, "mw": 3.5, "m_rho": 0.9,
         "layers": [(3.0, 4.5), (4.5, 6.0), (6.0, 7.5), (7.5, 9.0), (9.0, 10.5)]}
BABY = {"W": 12.5, "Df": 6.5, "Db": 7.5, "H": 4.5, "y_rim": 3.0, "zc": 0.0, "q": 0.6, "T": 1.0,
        "nv": 4, "nc": 3, "nm": 16, "vw": 5.0, "cw": 4.5, "mw": 2.5, "m_rho": 0.88,
        "layers": [(2.25, 3.5), (3.5, 4.75), (4.75, 6.0), (6.0, 7.5)]}

# the earlier designs' part names: empty bones here, so the mod's code still finds them
OLD_NAMES = {**{f"core_{i}_{j}": "shell" for i in range(3) for j in range(3)},
             **{f"vertebral_{k}": "shell" for k in range(5)},
             **{f"costal_{n}{k}": "shell" for n in "lr" for k in range(4)},
             **{f"marginal_{k}": "shell" for k in range(26)},
             **{f"shell_{k}": "shell" for k in range(5)}, "shell_serration": "shell",
             "crown": "head", "snout": "head", "chin": "jaw", "flipper_bl_end": "flipper_bl",
             "flipper_br_end": "flipper_br", "beak_hook": "beak", "claw_fl": "flipper_fl_tip",
             "claw_fr": "flipper_fr_tip", "flipper_fl_end": "flipper_fl_tip", "flipper_fr_end": "flipper_fr_tip"}


def q2(v):
    """Whole texels (density 2), at least one."""
    return max(0.5, round(v * 2) / 2)


def build(baby):
    R = Rig(density=DENSITY, bone_style="skin")
    part, bone, card = R.part, R.bone, R.card
    P = BABY if baby else ADULT
    D = Dome(P["W"], P["Df"], P["Db"], P["H"], P["y_rim"], P["zc"], q=P["q"])
    W, L = P["W"], P["Df"] + P["Db"]
    zf, zb = P["zc"] + P["Df"], P["zc"] - P["Db"]          # the shell's front and back rim (plan)
    T = P["T"]

    # ---------------------------------------------------------------- body: the plastron and the soft skin round it
    yb = 1.0 if not baby else 0.75
    part("body", None, [q2(W * 0.62), 2.0 if not baby else 1.5, q2(L * 0.72)], "plastron", at=(0, 3.0 if not baby
                                                                                                   else 2.25, 0),
         centre=(0, yb + (1.0 if not baby else 0.75), -0.5))
    part("skin_band", "body", [q2(W * 0.74), 1.5 if not baby else 1.0, q2(L * 0.8)], "skin",
         centre=(0, P["y_rim"] - (0.75 if not baby else 0.5), -0.5))

    # ---------------------------------------------------------------- the carapace: a stepped dome of layered plates
    # Minecraft-style: each layer is three nested axis-aligned boxes (a rounded, octagon-like plan), each a step
    # smaller and higher, sized so the steps follow the dome's contour; the scutes are painted over the steps in plan
    # coordinates (carapace_fn), so seams and streaks run on across the steps and down their risers
    bone("shell", "body", at=(0, P["y_rim"], 0))
    LAYERS = P["layers"]                       # (bottom y, top y) of each layer above the rim
    shell_parts = []
    for k, (y0, y1) in enumerate(LAYERS):
        ym = y0 + (y1 - y0) * (0.5 if k else 0.0)
        t = max(0.0, (ym - P["y_rim"]) / P["H"])
        rho = math.sqrt(max(0.0, 1.0 - t ** (1.0 / P["q"]))) if k else 1.0
        hw = rho * W / 2
        hf, hb = rho * P["Df"], rho * P["Db"]
        cz = P["zc"] + (hf - hb) / 2
        hl = (hf + hb) / 2
        c = (0, (y0 + y1) / 2, cz)
        h = q2(y1 - y0)
        pid = f"shell_{k}"
        part(pid, "shell", [q2(2 * hw), h, q2(2 * hl * 0.72)], "carapace", centre=c)
        part(f"{pid}_z", pid, [q2(2 * hw * 0.74), h, q2(2 * hl)], "carapace", centre=c)
        part(f"{pid}_m", pid, [q2(2 * hw * 0.9), h, q2(2 * hl * 0.9)], "carapace", centre=c)
        shell_parts += [pid, f"{pid}_z", f"{pid}_m"]
    # the scutes, in plan: five (four) vertebrals down the ridge, four (three) costals a side, a ring of marginals
    cells = []
    nv, nc, nm = P["nv"], P["nc"], P["nm"]
    for k in range(nv):
        z = zf - L * 0.24 - (L * 0.6) * k / (nv - 1)
        cells.append((0.0, z, 0.0, -L * 0.05, "v"))
    for s in (1, -1):
        for k in range(nc):
            z = zf - L * 0.3 - (L * 0.48) * k / (nc - 1)
            cells.append((s * W * 0.27, z, -s * W * 0.06, -L * 0.04, "c"))
    for k in range(nm):
        th = 2 * math.pi * (k + 0.5) / nm
        x, z = D.plan(0.93, th)
        cells.append((x, z, 0.0, 0.0, "m"))
    rng = random.Random(4 if not baby else 6)
    rays = [[rng.uniform(0, 2 * math.pi) + 2 * math.pi * j / 6 for j in range(6)] for _ in cells]
    C = np.array([(cx, cz) for cx, cz, *_ in cells])

    def carapace_fn(x, y, z, f):
        """The scute pattern at a point (plan x, z): a seam where two scutes meet (with a lit lip on the side toward
        the light), a pale growth centre in each scute with clean light rays radiating from it and a few darker
        flames; the rim's marginals ringed and barred."""
        d = np.hypot(C[:, 0] - x, C[:, 1] - z)
        i1, i2 = np.argsort(d)[:2]
        border = (d[i2] ** 2 - d[i1] ** 2) / (2 * max(float(np.linalg.norm(C[i2] - C[i1])), 1e-6))
        if border < 0.22:
            return "S"
        if f in ("left", "right", "front", "back"):
            return "."                          # the risers: only the seams run down them
        if border < 0.5 and (C[i2][0] - C[i1][0]) * -0.45 + (C[i2][1] - C[i1][1]) * 0.6 > 0:
            return "L"
        cx, cz, gx, gz, kind = cells[i1]
        px, pz = x - (cx + gx), z - (cz + gz)
        dd = math.hypot(px, pz)
        if dd < 0.55:
            return "a"
        a = math.atan2(pz, px)
        for j, b in enumerate(rays[i1]):
            da = abs(math.atan2(math.sin(a - b), math.cos(a - b))) * dd
            if dd > 0.8 and da < 0.18 + 0.06 * dd:
                return "a" if j % 3 else "k"
        return "."

    for pid in shell_parts:
        marks(R, pid, carapace_fn, SCUTE_KEY, faces=("top", "left", "right", "front", "back"))

    # ---------------------------------------------------------------- neck and head
    hz = zf - 1.0
    if not baby:
        part("neck", "body", [5.0, 3.5, 5.5], "skin", at=(0, 4.0, hz - 2.5), centre=(0, 4.0, hz + 0.5),
             rot=(-6, 0, 0))
        HC = np.array((0, 5.25, hz + 6.0))
        # a rounded skull (nested boxes give it an octagon-like profile all round)
        rounded(R, "head", "neck", [6.0, 5.5, 7.0], "head", centre=tuple(HC), at=(0, 4.5, hz + 3.0),
                cut=(0.6, 0.78), steps=4)
        # the snout: a shorter rounded block in front, its top sloping down from the forehead
        rounded(R, "snout", "head", [4.5, 3.5, 3.0], "head", centre=tuple(HC + (0, -0.5, 4.0)), skip=("m",),
                cut=(0.7, 0.7))
        part("face", "head", [4.0, 1.0, 3.5], "head", centre=tuple(HC + (0, 1.9, 3.1)), rot=(36, 0, 0))
        # the beak: a horn upper bill curving down to a hook over the lower jaw
        part("beak", "head", [3.5, 1.5, 2.0], "beak", at=tuple(HC + (0, -1.0, 4.5)),
             centre=tuple(HC + (0, -1.25, 5.25)), rot=(22, 0, 0))
        part("beak_hook", "beak", [2.0, 1.0, 1.0], "beak", centre=tuple(HC + (0, -2.0, 5.9)), rot=(40, 0, 0))
        bone("jaw", "head", at=tuple(HC + (0, -2.0, 0.5)))
        part("jaw_plate", "jaw", [4.0, 1.0, 5.0], "beak_low", centre=tuple(HC + (0, -2.5, 3.0)), rot=(-4, 0, 0))
        part("chin", "jaw", [4.5, 1.0, 3.0], "skin", centre=tuple(HC + (0, -2.75, 0.25)))
        W_HEAD = 6.0
        EYE = (W_HEAD / 2, HC[1] + 0.5, HC[2] + 1.5)
    else:
        part("neck", "body", [4.5, 3.0, 3.5], "skin", at=(0, 3.0, hz - 1.5), centre=(0, 3.0, hz + 0.5))
        # a hatchling's big round head and short snout
        HC = np.array((0, 4.75, hz + 3.75))
        rounded(R, "head", "neck", [6.5, 6.0, 6.0], "head", centre=tuple(HC), at=(0, 3.5, hz + 1.0),
                cut=(0.62, 0.74), steps=4)
        rounded(R, "snout", "head", [4.0, 3.0, 2.0], "head", centre=tuple(HC + (0, -0.75, 3.25)), skip=("m",),
                cut=(0.7, 0.75))
        part("face", "head", [3.5, 1.0, 2.5], "head", centre=tuple(HC + (0, 1.6, 2.6)), rot=(38, 0, 0))
        part("beak", "head", [3.0, 1.0, 1.5], "beak", at=tuple(HC + (0, -1.5, 3.5)),
             centre=tuple(HC + (0, -1.75, 4.0)), rot=(22, 0, 0))
        part("beak_hook", "beak", [1.5, 1.0, 0.5], "beak", centre=tuple(HC + (0, -2.25, 4.55)), rot=(40, 0, 0))
        bone("jaw", "head", at=tuple(HC + (0, -2.25, 0.5)))
        part("jaw_plate", "jaw", [3.5, 0.5, 3.5], "beak_low", centre=tuple(HC + (0, -2.75, 2.5)))
        W_HEAD = 6.5
        EYE = (W_HEAD / 2, HC[1] + 0.25, HC[2] + 1.0)
    # the eyes: single dark dots painted on the head's sides (eye_l/r are empty bones there); each has a hidden lid
    # just inside the head that a blink scales out over the eye
    lid_w = 2.0
    inner = W_HEAD / 2 - 1.0 / DENSITY             # the lid's outer face, one texel inside the head's side
    LID_SHUT[baby] = round((W_HEAD / 2 + 0.15) / inner - 1.0, 3)
    # the painted eye's texels (as flat_eye places them): the lid covers exactly those
    eh, ew = len(EYE_ART[baby]), len(EYE_ART[baby][0])
    e_top = math.floor((EYE[1] + eh / (2.0 * DENSITY)) * DENSITY + 0.5) / DENSITY
    e_front = math.floor((EYE[2] + ew / (2.0 * DENSITY)) * DENSITY + 0.5) / DENSITY
    for s in (1, -1):
        n = LR(s)
        bone(f"eye_{n}", "head", at=M(EYE, s))
        part(f"lid_{n}", f"eye_{n}", [lid_w, eh / DENSITY, ew / DENSITY], "lid", at=(0, EYE[1], EYE[2]),
             centre=M((inner - lid_w / 2, e_top - eh / (2.0 * DENSITY), e_front - ew / (2.0 * DENSITY)), s))

    # ---------------------------------------------------------------- flippers
    for s in (1, -1):
        n = LR(s)
        if not baby:
            sh = M((W * 0.3, 3.75, zf - L * 0.2), s)
            # three joints sweeping back, the paddle thinning and narrowing to a point; a claw on the leading edge
            # the leading edges line up (a nearly straight front edge), the chord broadens to a paddle and then
            # narrows to a point, so the trailing edge curves
            part(f"flipper_f{n}", "body", [6.0, 1.5, 4.0], "flipper", at=sh, offset=(s * 2.75, 0, 0),
                 rot=(0, s * 6, s * -8))
            part(f"flipper_f{n}_tip", f"flipper_f{n}", [8.5, 1.0, 5.5], "flipper", rel=(s * 5.5, 0, 0),
                 offset=(s * 4.0, 0, -0.75), rot=(0, s * 12, 0))
            part(f"flipper_f{n}_end", f"flipper_f{n}_tip", [6.5, 0.5, 4.0], "flipper", rel=(s * 8.0, 0, 0),
                 offset=(s * 3.0, 0, 0), rot=(0, s * 14, 0))
            part(f"flipper_f{n}_point", f"flipper_f{n}_end", [4.0, 0.5, 2.0], "flipper", rel=(s * 6.0, 0, 0),
                 offset=(s * 1.75, 0, 1.0), rot=(0, s * 14, 0))
            card(f"claw_f{n}", f"flipper_f{n}_tip", ["c", "C"], "claw", rel=(s * 2.5, 0, 2.0), offset=(0, 0, 0.25),
                 plane="xz")
            bh = M((W * 0.22, 3.25, zb + L * 0.16), s)
            part(f"flipper_b{n}", "body", [3.5, 1.0, 3.5], "flipper", at=bh, offset=(s * 1.75, 0, -1.0),
                 rot=(0, s * 40, s * -6))
            part(f"flipper_b{n}_end", f"flipper_b{n}", [2.5, 0.5, 2.5], "flipper", rel=(s * 3.0, 0, -1.5),
                 offset=(s * 0.75, 0, -0.75), rot=(0, s * 20, 0))
        else:
            sh = M((W * 0.3, 2.75, zf - L * 0.22), s)
            part(f"flipper_f{n}", "body", [3.5, 1.0, 3.0], "flipper", at=sh, offset=(s * 1.5, 0, 0),
                 rot=(0, s * 6, s * -8))
            part(f"flipper_f{n}_tip", f"flipper_f{n}", [5.0, 0.5, 4.0], "flipper", rel=(s * 3.0, 0, 0),
                 offset=(s * 2.25, 0, -0.5), rot=(0, s * 12, 0))
            part(f"flipper_f{n}_end", f"flipper_f{n}_tip", [3.5, 0.5, 2.0], "flipper", rel=(s * 4.5, 0, 0),
                 offset=(s * 1.5, 0, 0.5), rot=(0, s * 16, 0))
            bh = M((W * 0.22, 2.25, zb + L * 0.18), s)
            part(f"flipper_b{n}", "body", [2.5, 0.5, 3.0], "flipper", at=bh, offset=(s * 1.25, 0, -1.0),
                 rot=(0, s * 34, s * -6))
    part("tail", "body", [2.0 if not baby else 1.5, 1.0, 3.0 if not baby else 2.0], "skin",
         at=(0, 2.75 if not baby else 2.0, zb + 2.0), centre=(0, 2.75 if not baby else 2.0, zb + 0.5), rot=(10, 0, 0))
    keep_names(R, OLD_NAMES)

    # ---------------------------------------------------------------- paint
    # soft scale patches: pale-edged scales (a cell pattern in world space) on the skin; big plates on the head
    def scales_fn(cell, seed):
        rng = np.random.default_rng(seed)
        pts = rng.uniform(-30, 30, size=(900, 3))

        def fn(x, y, z, f):
            d = np.linalg.norm((pts - (x, y, z)) / (cell, cell * 0.8, cell), axis=1)
            i = np.argsort(d)[:2]
            gap = d[i[1]] - d[i[0]]
            return "e" if gap < 0.14 else "."
        return fn

    for pid in [p["id"] for p in R.P if p.get("style") in ("skin", "flipper", "head") and p.get("shape") == "box"]:
        headish = pid.startswith(("head", "snout", "face"))
        cell = 3.0 if headish else 1.8
        if baby:
            cell *= 0.85
        marks(R, pid, scales_fn(cell, 5 if pid.startswith("flipper") else 3), {"e": "skin:7" if headish else "skin:6"},
              faces=("top", "left", "right", "front", "back"))
    styles = {
        "skin": {"ramp": "skin", "tone": 5.4, "rim": RIM, "brush": {"off": True},
                 "layers": [{"id": "pale_low", "op": "band", "axis": "y", "from": -1.01, "to": -0.35, "ramp": "skin",
                             "tone": 8.0, "faces": ["sides", "bottom"]}]},
        "head": {"ramp": "skin", "tone": 4.8, "rim": {"light": 1, "dark": 1, "light_shift": 0.7, "dark_shift": -0.6},
                 "brush": {"off": True},
                 "layers": [{"id": "pale_chin", "op": "band", "axis": "y", "from": -1.01, "to": -0.4, "ramp": "skin",
                             "tone": 8.6, "faces": ["sides", "bottom", "front"], "off": baby}]},
        "flipper": {"ramp": "skin", "tone": 5.0, "rim": dict(RIM, light_shift=1.6), "brush": {"off": True},
                    "layers": [{"id": "trail", "op": "band", "axis": "z", "from": -1.01, "to": -0.55, "ramp": "skin",
                                "tone": 8.4, "faces": ["top", "sides"]},
                               {"id": "pale_under", "op": "fill", "ramp": "skin", "tone": 8.0, "faces": ["bottom"]}]},
        "plastron": {"ramp": "straw", "tone": 4.6, "rim": RIM, "brush": {"off": True},
                     "layers": [{"id": "plates", "op": "scales", "shape": "square", "along": "x", "size": [3.0, 3.0],
                                 "gap": 0.5, "highlight": 0.6, "shadow": -0.9, "jitter": 0.2}]},
        # the stepped carapace: warm brown, a lit edge along each step's top (no dark outline), the risers a little
        # darker, the rim's underside pale
        "carapace": {"ramp": "scute", "tone": 5.8, "light": 0.9, "brush": {"off": True},
                     "rim": {"light": 1, "dark": 0, "light_shift": 1.0},
                     "layers": [{"id": "risers", "op": "fill", "shift": -0.8, "faces": ["sides"]},
                                {"id": "under", "op": "fill", "ramp": "straw", "tone": 3.6, "faces": ["bottom"]}]},
        "scute": {"ramp": "scute", "tone": 5.6, "light": 0.8, "brush": {"off": True},
                  "rim": {"light": 0, "dark": 0},
                  "layers": [{"id": "glow", "op": "gradient", "axis": "z", "amount": -0.5, "faces": ["top"]},
                             {"id": "edge", "op": "fill", "ramp": "scute", "tone": 3.6,
                              "faces": ["left", "right", "front", "back", "bottom"]}]},
        "scute_rim": {"ramp": "scute", "tone": 5.0, "light": 0.8, "brush": {"off": True},
                      "rim": {"light": 0, "dark": 0},
                      "layers": [{"id": "edge", "op": "fill", "ramp": "scute", "tone": 3.8,
                                  "faces": ["left", "right", "front", "back"]},
                                 {"id": "under", "op": "fill", "ramp": "straw", "tone": 3.6, "faces": ["bottom"]}]},
        "seam": {"ramp": "scute", "tone": 2.6, "light": 0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0}},
        "beak": {"ramp": "horn", "tone": 4.0, "rim": dict(RIM, light_shift=1.6), "brush": {"off": True},
                 "layers": [{"id": "edge", "op": "band", "axis": "y", "from": -1.01, "to": -0.45, "shift": 1.4,
                             "faces": ["sides", "front"]}]},
        "beak_low": {"ramp": "horn", "tone": 3.6, "rim": RIM, "brush": {"off": True},
                     "layers": [{"id": "mouth", "op": "fill", "ramp": "horn", "tone": 0.8, "faces": ["top"]}]},
        # the hidden lid: the head's skin with a closed-eye line along its lower edge
        "lid": {"ramp": "skin", "tone": 5.6, "light": 0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0}},
        "claw": {"ramp": "horn", "tone": 4, "light": 0, "brush": {"off": True},
                 "art_key": {"c": "horn:5", "C": "horn:2"}},
    }
    # the eyes: the first models' round amber eyes, flat on the head's sides
    flat_eye(R, "head", (W_HEAD / 2, EYE[1], EYE[2]), EYE_ART[baby], EYE_KEY)
    # a blink: the lid shows the head's skin with a closed-eye line across it
    closed = ["." * ew] * (eh * 5 // 8) + ["." + "k" * (ew - 2) + "."] + ["." * ew] * (eh - eh * 5 // 8 - 1)
    for s in (1, -1):
        p = next(q for q in R.P if q["id"] == f"lid_{LR(s)}")
        p.setdefault("paint", {})["stamps"] = [{"face": "right" if s > 0 else "left", "at": "top-left",
                                                "art": closed, "key": {"k": "skin:2"}}]
    feet = None
    # hiding: how far the neck pulls back (the beak's tip to just under the shell's front rim)
    tip = HC[2] + (6.4 if not baby else 4.8)
    G = {"hz": hz, "W": W, "D": L, "neck_back": round(tip - zf - (0.75 if not baby else 0.5), 2),
         "head_tuck": (0, 0, 0) if not baby else (-0.2, -0.25, -0.2)}
    return R, styles, feet, G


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
    HID = add(pos("neck", 0, -0.5 * u, -back), r("neck", 6), r("head", 12), sc("head", *G["head_tuck"]),
              shut(), r("jaw", -2),
              r("flipper_fl", 0, 96, 0), r("flipper_fr", 0, -96, 0),
              pos("flipper_fl", -2.2 * u, 0.4 * u, -1.0 * u), pos("flipper_fr", 2.2 * u, 0.4 * u, -1.0 * u),
              sc("flipper_fl", -0.55, 0, -0.15), sc("flipper_fr", -0.55, 0, -0.15),
              r("flipper_fl_tip", 0, 36, 0), r("flipper_fr_tip", 0, -36, 0),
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
    R, styles, feet, G = build(baby)
    name = "Sea Turtle Baby" if baby else "Sea Turtle"
    spec = {
        "name": name,
        "description": ("The Winterworks sea turtle hatchling, in the adult's colours: a big round head with round "
                        "amber eyes, a high stepped shell of layered plates and big soft flippers. Made at twice its "
                        "in-game size (draw at 0.5)."
                        if baby else
                        "The Winterworks sea turtle: a Minecraft-style stepped dome of layered plates (warm "
                        "brown with amber streaks radiating from each scute's growth centre and darker seams), a "
                        "straw plastron, a rounded skull with a hooked horn beak and round amber eyes, "
                        "skin of soft pale-edged scale patches, long swept tapering front flippers and small hind "
                        "ones.")
                       + " Minecraft pixel units, density 2: exports 1:1 to a vanilla entity model.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": DENSITY,
        "defaults": {"paint": {"dither": 0}},
        "budget": {"tris": 1100, "colors": 64},
        "light": LIGHT,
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
