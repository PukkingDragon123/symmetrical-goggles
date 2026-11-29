"""Builds examples/turtle_shell_armor.json: the Turtle Shell diving set, worn (Winterworks, Tides & Treasures;
round 3: "more like diving gear and prismarine"; round 6, the user: "make the armour look like the vanilla turtle",
then "a lot more like a turtle, a lot more textured").

    python examples/src/turtle_shell_armor.py [armor.json]
    PYTHONHASHSEED=0 python -m lowpix mc export examples/turtle_shell_armor.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/turtle_shell_armor

One model holds every 3D piece of the set, each a root bone at the vanilla player part it rides on, so the sheet shows
the whole set worn and the game draws each bone after copying that part's pose (client.oceangear.TurtleShellRenderers).
The diving-gear construction of round 3 is kept, made of turtle: every shell part (the helmet's dome and walls, the
carapace, its spine, the shoulder plates, knee guards, hip plates, shin plates and toe caps) is real turtle shell:
distinct scutes with a dark seam, a raised bevel (lit along the edges facing the light, shaded along the others),
lighter growth-ring bands round a pale areola and a few worn chips, in the vanilla turtle's greens; the plastron is
cream scutes with seam lines; the straps, belt, collar, hose and boots are turtle skin, small scales in patches of
the vanilla turtle's olive and green; prismarine is only a few small teal accents (the porthole rim and studs, bolts,
buckles, the valve). Every texel carries texture (pixel clusters, top light, darker undersides); no flat areas.
Colours were studied from vanilla's turtle and Turtle Shell textures; every texel is our own.

* **Helmet** (`helmet`, on the head; pivot lowpix (0, 24, 0) = Minecraft (0, 0, 0)): a turtle-shell diving helmet.
  Octagonal walls of staggered side scutes round the head, a domed cap of lighter scutes on top (a central scute, a
  ring of six, a ring of twelve marginals over the rim), a round **porthole** in front (an octagonal prismarine rim
  with eight pale studs, its glass two translucent cards: `glass_pane` and `glass_glint`, under the bone `glass`,
  drawn in a translucent pass), small barred side ports, a collar of turtle skin with pale studs, and a little
  scaled hose from a prismarine port at the back.
* **Chestplate** (`carapace`, `plastron`, `harness` on the body, pivot (0, 24, 0); `pauldron_l`, `pauldron_r` on the
  arms, pivots (5, 22, 0) and (-5, 22, 0)): on the back a turtle's carapace (costal and nuchal scutes, a ring of
  darker marginals) with a ridge of vertebral scutes down the spine where the air tank was (raised shell bands, a
  small prismarine valve and handwheel on top); on the chest a plastron of cream scutes; skin straps over the
  shoulders with pale prismarine buckles, a skin belt; on each shoulder two overlapping shell plates.
* **Leggings** (`knee_l`, `knee_r` on the legs, pivots (1.9, 12, 0) and (-1.9, 12, 0)): shell knee guards (a scute
  plate, a raised scute boss, a small prismarine bolt, shell wings) and a shell plate over the outside of each hip; the
  rest is the armour layer (textures/models/armor/turtle_shell_layer_2.png).
* **Boots** (`boot_l`, `boot_r` on the legs): diving boots of scaled turtle skin with a darker rolled cuff and an ankle
  wrap, a scute shin plate and toe cap, a pale prismarine buckle, thick soles of dark horn with prismarine bolts.

Every texel is painted here (`paint_part`): light from the top left and front, lit and shaded edges per face. Units are
Minecraft pixels, density 2. Nothing sits where the arms swing except the shoulder plates (on the arms) and the
carapace (within x +-5.5, behind z = -2).
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump  # noqa: E402
from sea_life_kit import face_grid, frame_from  # noqa: E402

D = 2   # density
# ramps, dark -> light, hue-shifted a little (shadows bluer, lights yellower), after the vanilla turtle's colours
RAMPS = {
    # the vanilla turtle's green: scutes, walls, plates, green scale patches
    "shell": ["#123a22", "#174729", "#1c5430", "#216136", "#276f3b", "#2e7e3f", "#358e42", "#3d9e45", "#46af49",
              "#53bf51", "#6bcd63", "#8edb80"],
    # the turtle's olive skin: the scale patches on straps, collar, hose, boots
    "skin": ["#26301a", "#2f3c1e", "#394822", "#445526", "#50622b", "#5d7030", "#6a7e36", "#788c3e", "#879a48",
             "#97a854", "#a9b763"],
    # the plastron: cream scutes
    "cream": ["#4d4a2f", "#625d3b", "#777148", "#8c8556", "#a09865", "#b3ab75", "#c4bc86", "#d2cb97", "#dfd9aa",
              "#ebe7c0", "#f5f2d8"],
    # vanilla prismarine's teal: small accents only (the porthole rim and studs, bolts, buckles, the valve)
    "prism": ["#1d4744", "#23524e", "#2b615b", "#356f68", "#3f7f76", "#4a8f85", "#56a094", "#63aea3", "#74bcb2",
              "#8acac1", "#a5d9d1", "#c4e9e3"],
    "glass": ["#163f4c", "#1f4c5a", "#2d6574", "#418090", "#5f9fab", "#8cc4cb", "#b4dcdd", "#d8f0ee", "#f4fdfb"],
}
LIGHT = np.array((-0.5, 1.0, 0.7)) / np.linalg.norm((-0.5, 1.0, 0.7))
FACES = ("front", "back", "right", "left", "top", "bottom")
NORMAL = {"front": (0, 0, 1), "back": (0, 0, -1), "right": (1, 0, 0), "left": (-1, 0, 0), "top": (0, 1, 0),
          "bottom": (0, -1, 0)}
# each face image's right and up directions (part axes), lowpix.geometry.BOX_FACES
IMG_AXES = {"front": ((1, 0, 0), (0, 1, 0)), "back": ((-1, 0, 0), (0, 1, 0)), "right": ((0, 0, -1), (0, 1, 0)),
            "left": ((0, 0, 1), (0, 1, 0)), "top": ((1, 0, 0), (0, 0, -1)), "bottom": ((1, 0, 0), (0, 0, 1))}
KEYS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&()*+,-/:;<=>?@[]^{|}~"


def rng_for(*key):
    return random.Random("/".join(str(k) for k in key))


def hash01(*key):
    return rng_for(*key).random()


# ======================================================================= the painter
class Texel:
    """One texel of a face: (u, v) on the face image of W x H, the face's world normal `n`, the light on it `lit`
    (-1..1), `edge` (the light on the edges it lies on: + lit edge, - shaded edge, 0 inside), the world point `p` and
    the part-space point `q` (relative to the box centre)."""
    __slots__ = ("u", "v", "W", "H", "face", "n", "lit", "edge", "p", "q", "size", "pid", "border", "up_l", "right_l")


def paint_part(R, pid, fn, faces=FACES):
    """Paint every texel of a box part: fn(t: Texel) -> (ramp, index) or None (keep lowpix's paint)."""
    p = next(q for q in R.P if q["id"] == pid)
    Rw, at = R.F[pid]
    off = np.array(p.get("offset", (0, 0, 0)), float)
    stamps = []
    for f in faces:
        G = face_grid(p["size"], f, R.density)
        Wp = at + (G + off) @ Rw.T
        H, W = G.shape[:2]
        n = Rw @ np.array(NORMAL[f], float)
        right, up = (Rw @ np.array(a, float) for a in IMG_AXES[f])
        lit = float(n @ LIGHT)
        up_l, right_l = float(up @ LIGHT), float(right @ LIGHT)
        rows, key, back = [], {}, {}
        for v in range(H):
            row = ""
            for u in range(W):
                t = Texel()
                t.u, t.v, t.W, t.H, t.face, t.n, t.lit = u, v, W, H, f, n, lit
                t.p, t.q, t.size, t.pid = Wp[v, u], G[v, u], p["size"], pid
                t.up_l, t.right_l = up_l, right_l
                e = 0.0
                if v == 0:
                    e += float(up @ LIGHT)
                if v == H - 1:
                    e -= float(up @ LIGHT)
                if u == 0:
                    e -= float(right @ LIGHT)
                if u == W - 1:
                    e += float(right @ LIGHT)
                t.edge = e
                t.border = u in (0, W - 1) or v in (0, H - 1)
                c = fn(t)
                if c is None:
                    row += "."
                    continue
                ramp, i = c
                i = int(max(0, min(len(RAMPS[ramp]) - 1, round(i))))
                k = f"{ramp}:{i}"
                if k not in back:
                    back[k] = KEYS[len(back)]
                    key[back[k]] = k
                row += back[k]
            rows.append(row)
        if any(ch != "." for r in rows for ch in r):
            stamps.append({"face": f, "at": "top-left", "art": rows, "key": key})
    p.setdefault("paint", {}).setdefault("stamps", []).extend(stamps)


def shade(t, base, gain=1.4, rim=1.0):
    """The ramp index of a plain texel: base + the light on its face + the edge rim."""
    i = base + gain * t.lit
    if t.edge > 0.25:
        i += rim
    elif t.edge < -0.25:
        i -= rim
    return i


def lip(t, k=1):
    """+1 on the ring of texels `k` in from the edges facing the light, -1 on the ring along the others, else 0."""
    e = 0.0
    if t.v == k:
        e += t.up_l
    if t.v == t.H - 1 - k:
        e -= t.up_l
    if t.u == k:
        e -= t.right_l
    if t.u == t.W - 1 - k:
        e += t.right_l
    return 1 if e > 0.15 else (-1 if e < -0.15 else 0)


def grain(t, key, amp=0.6):
    """Pixel-cluster texture, the vanilla turtle's way: one of -amp, 0, +amp for each 2 x 2 texel cluster (one
    Minecraft pixel) and now and then a single texel, so no area is one flat colour."""
    h = hash01("grain", key, t.pid, t.face, t.u // 2, t.v // 2)
    g = -amp if h < 0.3 else (amp if h > 0.7 else 0.0)
    h1 = hash01("speck", key, t.pid, t.face, t.u, t.v)
    if h1 < 0.07:
        g -= amp
    elif h1 > 0.95:
        g += amp
    return g


# ----------------------------------------------------------------------- materials
def scute(seed, outer, base=7.0, ramp="shell", chips=0.07):
    """A real turtle scute. On its `outer` face: a dark seam round the edge, a raised bevel one texel in (lit along the
    edges facing the light, shaded along the others; a second, softer one on big plates), lighter growth-ring bands
    round a pale areola, a few worn chips (paler keratin) near the edge, pixel-cluster grain. On the other faces the
    plate's thickness, darker, lit on top."""
    rng = rng_for("scute", seed)
    tone = base + rng.choice((-0.5, 0.0, 0.0, 0.5))

    def fn(t):
        g = grain(t, seed, 0.5)
        if t.face != outer:
            return (ramp, shade(t, tone - 2.6, 1.2, 0.8) + g)
        W, H = t.W, t.H
        if t.border:
            return (ramp, 1.2 + (0.7 if t.edge > 0.25 else 0.0))
        d = min(t.u, t.v, W - 1 - t.u, H - 1 - t.v)
        worn = d <= 2 and hash01("chip", seed, t.u, t.v) < chips
        if worn:
            return (ramp, tone + 2.8 + 0.5 * t.lit)
        if d == 1:
            L = lip(t, 1)
            return (ramp, tone + 0.8 * t.lit + (2.1 if L > 0 else (-1.8 if L < 0 else 0.5)) + 0.3 * g)
        if d == 2 and min(W, H) >= 9:
            L = lip(t, 2)
            return (ramp, tone + 0.8 * t.lit + (1.0 if L > 0 else (-0.8 if L < 0 else 0.2)) + 0.4 * g)
        cu = (t.u + 0.5 - W / 2) / max(1.0, W / 2 - 1.5)
        cv = (t.v + 0.5 - H / 2) / max(1.0, H / 2 - 1.5)
        rd = (abs(cu) ** 3 + abs(cv) ** 3) ** (1 / 3)
        if rd < 0.3:
            i = tone + 1.7                                  # the areola
        else:
            band = int(rd * max(2, min(W, H) // 3))
            i = tone + (0.9 if band % 2 else -0.3)          # growth rings
        return (ramp, i + 0.9 * t.lit + g)
    return fn


# one 4 x 3 texel skin scale: darker top corners (it is rounded), a lit crown, a shaded right side and foot
SCALE_SHAPE = ((-0.6, 1.0, 1.0, -0.6), (0.0, 0.4, 0.0, -0.7), (-1.7, -1.2, -1.2, -1.7))


def m_scales(seed=0, base=5.5, olive=0.55, studs=None):
    """Turtle skin: small staggered scales (4 x 3 texels) in patches of the vanilla turtle's olive and green, each
    lit along its top, a darker line at its foot and right side, some a touch lighter or darker; box edges lit or
    shaded. studs(t) -> a small prismarine stud, or None."""
    def fn(t):
        if studs:
            c = studs(t)
            if c is not None:
                return c
        row = t.v // 3
        ru = t.u + (row % 2) * 2
        col = ru // 4
        su, sv = ru % 4, t.v % 3
        olive_patch = hash01("patch", seed, t.pid, t.face, col // 2, row // 2) < olive
        ramp = "skin" if olive_patch else "shell"
        b = base + (0.3 if olive_patch else -0.6)
        j = hash01("scale", seed, t.pid, t.face, col, row)
        i = b + (0.6 if j > 0.68 else (-0.5 if j < 0.25 else 0.0)) + 1.2 * t.lit
        i += SCALE_SHAPE[sv][su]                            # a rounded scale: lit crown, shaded foot
        if t.edge > 0.25:
            i += 0.9
        elif t.edge < -0.25:
            i -= 0.9
        return (ramp, i)
    return fn


def m_plastron(base=6.5):
    """Cream plastron scutes: a darker edge, seam lines (down the middle and across) with a lit lip below each seam and
    a shaded foot above it, faint growth lines parallel to the seams, pixel-cluster grain."""
    seams_y = (20.5, 17.75, 15.25)

    def fn(t):
        g = grain(t, "plastron", 0.5)
        if t.face != "front":
            return ("cream", shade(t, base - 2.4, 1.2, 0.8) + g)
        if t.border:
            return ("cream", 2.4 if t.edge <= 0.25 else 3.6)
        x, y = float(t.p[0]), float(t.p[1])
        if abs(x) < 0.3:
            return ("cream", 2.2)
        if -0.8 < x <= -0.3:
            return ("cream", base - 1.2 + g * 0.5)          # the left plate's shaded inner edge
        if 0.3 <= x < 0.8:
            return ("cream", base + 1.6 + g * 0.5)          # the right plate's lit inner edge
        above = [ys for ys in seams_y if ys >= y - 0.26]
        for ys in seams_y:
            if abs(y - ys) < 0.26:
                return ("cream", 2.2)
            if -0.75 < y - ys <= -0.25:
                return ("cream", base + 1.8 + g * 0.4)      # the lit top of the plate below the seam
            if 0.25 <= y - ys < 0.75:
                return ("cream", base - 1.3 + g * 0.4)      # the shaded foot of the plate above
        top = min(above) if above else 24.0
        band = int((top - y) / 1.0)
        return ("cream", base + 0.8 * t.lit + (-0.6 if band % 2 else 0.2) + g)
    return fn


def m_horn(seed=0, base=2.6, bolts=None):
    """Dark horn (the soles, the spine's foot and neck): very dark green with grain, a lit top edge."""
    def fn(t):
        if bolts:
            c = bolts(t)
            if c is not None:
                return c
        return ("shell", shade(t, base, 1.2, 1.0) + grain(t, seed, 0.6))
    return fn


def m_dark(seed=0, base=1.6):
    """The dark shell under the plates (shows in the seams)."""
    return lambda t: ("shell", base + 0.6 * t.lit + 0.5 * grain(t, seed, 0.6))


def m_prism(seed=0, base=6.0, studs=None):
    """Vanilla-style prismarine (small accents only): teal in blocky blotches, lit and shaded edges, grain."""
    def fn(t):
        if studs:
            c = studs(t)
            if c is not None:
                return c
        i = shade(t, base, 1.0, 0.9)
        cell = (int(t.p[0] + 50), int(t.p[1] + 50), int(t.p[2] + 50))
        h = hash01("prism", seed, *cell)
        i += -0.9 if h < 0.25 else (0.9 if h > 0.78 else 0.0)
        return ("prism", i + 0.5 * grain(t, seed, 0.6))
    return fn


def m_pale(base=9.5):
    """A pale prismarine stud, bolt or buckle."""
    return lambda t: ("prism", shade(t, base, 1.0, 0.8) + 0.4 * grain(t, "pale", 0.6))


def m_vert(seed=0, y0=12.5, step=2.5, base=7.0):
    """The spine: a column of vertebral scutes laid along y in world space (a seam every `step` px, a lit bevel along
    each scute's top, a shaded foot, growth bands round a pale middle, chips, grain)."""
    def fn(t):
        g = grain(t, seed, 0.5)
        y = float(t.p[1])
        k = int((y - y0) // step)
        f = (y - y0 - k * step) / step                       # 0 at the scute's foot .. 1 at its top
        tone = base + rng_for("vert", seed, k).choice((-0.5, 0.0, 0.5))
        dv = min(f, 1 - f) * step
        if t.face in ("top", "bottom"):
            return ("shell", shade(t, tone - 2.0, 1.2, 0.8) + g)
        if dv < 0.3:
            return ("shell", 1.4)
        if hash01("vchip", seed, t.pid, t.face, t.u, t.v) < 0.04 and dv < 0.9:
            return ("shell", tone + 2.8)
        if dv < 0.8:
            return ("shell", tone + 0.8 * t.lit + (2.0 if f > 0.5 else -1.6) + 0.3 * g)
        band = int(abs(f - 0.5) * 4)
        return ("shell", tone + 0.9 * t.lit + (1.4 if band == 0 else (0.6 if band % 2 else -0.3)) + g)
    return fn


def m_hose(base=3.6):
    """The hose: ribbed turtle skin, a darker rib every third texel."""
    sc = m_scales(seed=7, base=base, olive=0.7)

    def fn(t):
        ramp, i = sc(t)
        if t.v % 3 == 2 and t.H >= t.W:
            i -= 0.6
        return (ramp, i)
    return fn


def m_helm_shell(outer="front", y0=23.5, y1=32.0, rows=2, cells=8):
    """The helmet's walls: one continuous skin of staggered side scutes laid out round the helmet in world space (angle
    round the head, height), so the octagon's panels don't read as barrel staves: dark seams, a raised bevel (lit
    along each scute's top and left, shaded along its foot and right), growth bands round a pale areola, worn chips,
    grain."""
    rh = (y1 - y0) / rows

    def cell(x, y, z):
        r = min(rows - 1, max(0, int((y - y0) // rh)))
        th = (math.degrees(math.atan2(x, z)) + 360.0 + (22.5 if r % 2 else 0.0)) % 360.0
        k = int(th // (360.0 / cells))
        fu = (th % (360.0 / cells)) / (360.0 / cells)       # 0..1 across the scute (round the helmet)
        fv = (y - y0 - r * rh) / rh                          # 0..1 up the scute
        return r, k, fu, fv

    def fn(t):
        x, y, z = (float(a) for a in t.p)
        g = grain(t, "helm", 0.5)
        if t.face != outer:
            return ("shell", shade(t, 3.0, 1.0, 0.8) + g)
        r, k, fu, fv = cell(x, y, z)
        tone = 5.3 + rng_for("helm", r, k).choice((-0.5, 0.0, 0.5)) + (0.5 if r == 1 else 0.0)
        w_px = 2 * math.pi * 5.6 / cells                     # a scute's width in px
        du, dv = min(fu, 1 - fu) * w_px, min(fv, 1 - fv) * rh  # px to the nearest side / top-or-foot
        if du < 0.5 or dv < 0.5:
            return ("shell", 1.3)
        if min(du, dv) < 1.5 and hash01("hchip", r, k, round(x * 2), round(y * 2), round(z * 2)) < 0.06:
            return ("shell", tone + 2.8)
        if dv < 1.0:
            return ("shell", tone + 0.8 * t.lit + (2.0 if fv > 0.5 else -1.6) + 0.3 * g)
        if du < 1.0:
            return ("shell", tone + 0.8 * t.lit + (1.0 if fu < 0.5 else -0.9) + 0.3 * g)
        cu, cv = (fu - 0.5) * w_px / (w_px / 2 - 1), (fv - 0.5) * rh / (rh / 2 - 1)
        rd = (abs(cu) ** 3 + abs(cv) ** 3) ** (1 / 3)
        if rd < 0.32:
            i = tone + 1.7
        else:
            i = tone + (0.9 if int(rd * 3) % 2 else -0.3)
        return ("shell", i + 0.8 * t.lit + g)
    return fn


# ======================================================================= the model
def armor_spec():
    R = Rig(density=D, bone_style="bone")
    part, bone, card = R.part, R.bone, R.card
    painters = []   # (pid, fn) painted once every part is placed

    def box(id, parent, size, fn, **kw):
        part(id, parent, size, "base", **kw)
        painters.append((id, fn))

    def yaw_to(nx, nz):
        return (0, math.degrees(math.atan2(nx, nz)), 0)

    # ------------------------------------------------------------------- the helmet (on the head)
    bone("helmet", None, at=(0, 24, 0))
    HY0, HY1 = 23.5, 32.0
    hy, hh = (HY0 + HY1) / 2, HY1 - HY0
    walls = [("helm_l", (1, 0), 6, 5.0), ("helm_r", (-1, 0), 6, 5.0), ("helm_back", (0, -1), 6, 5.0)]
    for nm, (sx, sz) in (("helm_bl", (1, -1)), ("helm_br", (-1, -1)), ("helm_fl", (1, 1)), ("helm_fr", (-1, 1))):
        walls.append((nm, (sx / math.sqrt(2), sz / math.sqrt(2)), 3.5, 5.5))
    for k, (nm, (nx, nz), w, dist) in enumerate(walls):
        box(nm, "helmet", [w, hh, 1], m_helm_shell(), centre=(nx * dist, hy, nz * dist), rot=yaw_to(nx, nz))
    # the face plate round the porthole (the face shows through the glass)
    box("face_top", "helmet", [6, 1.5, 1], m_helm_shell(), centre=(0, 31.25, 5.0))
    box("face_bottom", "helmet", [6, 1.5, 1], m_helm_shell(), centre=(0, 24.25, 5.0))
    # the porthole: an octagonal prismarine ring, eight pale prismarine studs at its joints
    PY, PZ = 27.75, 5.75
    for k in range(8):
        a = math.radians(k * 45)
        box(f"port_{k}", "helmet", [3, 1, 1], m_prism(seed=20 + k, base=7.0),
            centre=(3.25 * math.sin(a), PY + 3.25 * math.cos(a), PZ), rot=(0, 0, -k * 45))
    for k in range(8):
        a = math.radians(22.5 + k * 45)
        box(f"port_bolt_{k}", "helmet", [0.5, 0.5, 0.5], m_pale(9.5),
            centre=(3.25 * math.sin(a), PY + 3.25 * math.cos(a), PZ + 0.75))
    # the glass: two translucent cards under one bone (TurtleShellRenderers draws the bone in a translucent pass)
    bone("glass", "helmet", at=(0, PY, 5.3))
    card("glass_pane", "glass", glass_art(), "glass", at=(0, PY, 5.3))
    card("glass_glint", "glass", glint_art(), "glass", at=(0, PY, 5.35))
    # the cap: a dome of green scutes over the top
    box("cap_core", "helmet", [10, 1, 10], m_dark(1), centre=(0, 32.25, 0))
    box("cap_core_hi", "helmet", [7, 1, 7], m_dark(2), centre=(0, 33.5, 0))
    CA, CH, CY = 5.6, 2.8, 32.0

    def cap_at(x, z):
        s = max(0.0, 1 - (x / CA) ** 2 - (z / CA) ** 2)
        y = CY + CH * math.sqrt(s)
        n = np.array((x / CA ** 2, max(y - CY, 0.25) / CH ** 2, z / CA ** 2))
        return np.array((x, y, z)), n / np.linalg.norm(n)

    def cap_plate(id, x, z, size, sink=0.35, fwd=(0, 0, 1)):
        pt, n = cap_at(x, z)
        c = pt - n * (size[1] / 2 - sink)
        box(id, "helmet", size, scute(id, "top"), at=c, centre=c, wrot=frame_from(n, fwd))

    cap_plate("cap_top", 0.0, 0.0, [4, 1, 4], sink=0.5)
    for k in range(6):
        a = math.radians(30 + k * 60)
        cap_plate(f"cap_ring_{k}", 3.0 * math.sin(a), 3.0 * math.cos(a), [3, 1, 3], fwd=(math.sin(a), 0, math.cos(a)))
    for k in range(12):
        a = math.radians(k * 30)
        ox, oz = math.sin(a), math.cos(a)
        out = np.array((ox, 0.0, oz))
        n = out * 0.72 + np.array((0, 0.69, 0))
        n /= np.linalg.norm(n)
        c = np.array((ox * 5.35, 31.9, oz * 5.35))
        box(f"cap_rim_{k}", "helmet", [3.5, 1, 2], scute(f"cap_rim_{k}", "top", base=5.5),
            at=c, centre=c, wrot=frame_from(n, out))
    # the collar: a band of turtle skin round the bottom, small pale prismarine studs in it
    def collar_studs(t):
        if t.face == "front" and t.v == 1 and t.u % 4 == 2:
            return ("prism", 10 if t.lit > 0 else 8.5)
        return None
    for k in range(8):
        a = math.radians(k * 45)
        nx, nz = math.sin(a), math.cos(a)
        w, dist = (6.5, 5.5) if k % 2 == 0 else (4.0, 6.0)
        box(f"collar_{k}", "helmet", [w, 1.5, 1], m_scales(seed=40 + k, base=5.0, studs=collar_studs),
            centre=(nx * dist, 23.0, nz * dist), rot=yaw_to(nx, nz))
    # barred side ports
    for s, nm in ((1, "l"), (-1, "r")):
        def side_port(t):
            if t.face == ("right" if s > 0 else "left"):
                u, v = t.u, t.v
                if t.border:
                    return ("prism", shade(t, 7.0, 1.0, 1.4))
                if u in (2,) or v in (2,):
                    return ("shell", 3.5 + t.lit)          # the bars
                return ("glass", 3 if (u + v) % 3 else 5)
            return ("prism", shade(t, 6.0, 1.5, 1.0))
        box(f"side_port_{nm}", "helmet", [0.5, 2.5, 2.5], side_port, centre=(s * 5.75, 28.0, 0.0))
    # the air hose: a prismarine port at the back, a ribbed hose of turtle skin curling down, a prismarine coupling
    box("hose_port", "helmet", [2, 2, 1], m_prism(seed=30, base=7.0), centre=(0, 29.0, -6.0))
    pts = [np.array(p_) for p_ in ((0, 29.0, -6.4), (0, 28.0, -7.7), (0, 26.4, -8.4), (0, 24.6, -8.3))]
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        d = b - a
        ln = round(float(np.linalg.norm(d)) * 2 + 0.5) / 2
        pitch = math.degrees(math.atan2(-d[1], d[2]))
        box(f"hose_{k}", "helmet", [1, 1, ln], m_hose(3.6), centre=(a + b) / 2, rot=(pitch, 0, 0))
    box("hose_coupling", "helmet", [1.5, 1.5, 1.5], m_prism(seed=31, base=6.5), centre=(0, 23.9, -8.1))

    # ------------------------------------------------------------------- the chestplate (body and arms)
    bone("carapace", None, at=(0, 24, 0))
    A, B, YC, HD = 5.5, 6.6, 18.0, 4.4

    def back_at(x, y):
        s = max(0.0, 1 - (x / A) ** 2 - ((y - YC) / B) ** 2)
        z = -2.0 - HD * math.sqrt(s)
        n = np.array((x / A ** 2, (y - YC) / B ** 2, -max(-(z + 2.0), 0.3) / HD ** 2))
        return np.array((x, y, z)), n / np.linalg.norm(n)

    # the dark shell under the plates (shows only in the seams)
    box("shell_core", "carapace", [10, 12, 1.5], m_dark(3), centre=(0, 18.0, -2.75))
    box("shell_core_hi", "carapace", [7, 9, 1.5], m_dark(4), centre=(0, 18.0, -4.0))

    def back_plate(id, x, y, size, sink=0.4, fn=None):
        pt, n = back_at(x, y)
        c = pt - n * (size[1] / 2 - sink)
        box(id, "carapace", size, fn or scute(id, "top"), at=c, centre=c, wrot=frame_from(n, (0, 1, 0)))

    for sd, nm in ((1, "l"), (-1, "r")):
        for k, y in enumerate((21.6, 17.6, 13.8)):
            back_plate(f"costal_{nm}{k}", sd * 3.25, y, [3, 1, 4] if k != 1 else [3, 1, 4.5])
    # a ring of darker marginal scutes round the rim, like the turtle's
    n_m = 16
    for k in range(n_m):
        th = 2 * math.pi * (k + 0.5) / n_m
        ox, oy = math.sin(th), math.cos(th)
        x, y = ox * A * 0.97, YC + oy * B * 0.97
        out = np.array((ox / A, oy / B, 0.0))
        out /= np.linalg.norm(out)
        n = out * 0.55 + np.array((0, 0, -0.84))
        n /= np.linalg.norm(n)
        c = np.array((x, y, -2.25)) + out * 0.2 - n * 0.25
        box(f"marginal_{k}", "carapace", [3, 1, 2], scute(f"m{k}", "top", base=5.0),
            at=c, centre=c, wrot=frame_from(n, out))
    # the air tank down the spine: an octagonal prismarine cylinder (two crossed boxes and four diagonal fillers)
    TZ, TY0, TY1 = -6.4, 12.5, 20.0
    ty, th_ = (TY0 + TY1) / 2, TY1 - TY0
    box("tank", "carapace", [3.5, th_, 2], m_vert(seed=60, y0=TY0, base=7.0), centre=(0, ty, TZ))
    box("tank_x", "carapace", [2, th_, 3.5], m_vert(seed=60, y0=TY0, base=7.0), centre=(0, ty, TZ))
    for k, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        r_ = (1.75 + 1.0) / math.sqrt(2) - 0.25
        box(f"tank_d{k}", "carapace", [1, th_, 0.5], m_vert(seed=60, y0=TY0, base=6.5),
            centre=(sx * r_ / math.sqrt(2), ty, TZ + sz * r_ / math.sqrt(2)), rot=yaw_to(sx, sz))
    for k, y in enumerate((14.25, 18.5)):
        box(f"tank_band_{k}", "carapace", [4, 1, 4], m_horn(seed=70 + k, base=4.2), centre=(0, y, TZ))
    box("tank_foot", "carapace", [3, 1, 3], m_horn(seed=64, base=3.0), centre=(0, TY0 - 0.5, TZ))
    box("tank_neck", "carapace", [2.5, 0.5, 2.5], m_horn(seed=65, base=3.0), centre=(0, TY1 + 0.25, TZ))
    box("tank_valve", "carapace", [2, 1.5, 2], m_prism(seed=66, base=7.5), centre=(0, TY1 + 1.25, TZ))
    box("tank_outlet", "carapace", [1, 1, 1.5], m_prism(seed=67, base=6.5), centre=(0, TY1 + 1.25, TZ - 1.75))
    box("tank_wheel", "carapace", [0.5, 2.5, 0.5], m_pale(9.0), centre=(1.25, TY1 + 1.25, TZ))
    box("tank_wheel_h", "carapace", [0.5, 0.5, 2.5], m_pale(9.0), centre=(1.25, TY1 + 1.25, TZ))
    back_plate("nuchal", 0.0, 23.3, [3, 1, 2.5])

    # the plastron: cream scutes with seam lines
    bone("plastron", None, at=(0, 24, 0))

    box("plastron_plate", "plastron", [6, 9.5, 1], m_plastron(6.6), centre=(0, 18.25, 2.5))
    for s, nm in ((1, "l"), (-1, "r")):
        box(f"plastron_{nm}", "plastron", [1.5, 8.5, 1], m_plastron(5.8), centre=(s * 3.35, 18.0, 1.85),
            rot=(0, s * 38, 0))
    box("gular", "plastron", [5, 1.5, 1], m_plastron(6.6), centre=(0, 23.4, 2.35), rot=(-15, 0, 0))

    # the harness: straps of turtle skin over the shoulders, pale prismarine buckles, a skin belt
    bone("harness", None, at=(0, 24, 0))
    for s, nm in ((1, "l"), (-1, "r")):
        box(f"strap_front_{nm}", "harness", [1.5, 10, 0.5], m_scales(seed=50 + s, base=5.0, olive=0.75), centre=(s * 2.25, 18.5, 3.25))
        box(f"strap_top_{nm}", "harness", [1.5, 0.5, 6.5], m_scales(seed=52 + s, base=5.5, olive=0.75), centre=(s * 2.25, 24.25, 0.25))
        box(f"buckle_{nm}", "harness", [2, 1.5, 0.5], m_pale(9.0), centre=(s * 2.25, 19.75, 3.75))
    box("belt", "harness", [9.5, 1.5, 6], m_scales(seed=54, base=4.5, olive=0.75), centre=(0, 12.75, 0.25))
    box("belt_buckle", "harness", [2.5, 2, 0.5], m_pale(9.0), centre=(0, 12.75, 3.5))

    # the shoulder plates (on the arms)
    for s, nm in ((1, "l"), (-1, "r")):
        bone(f"pauldron_{nm}", None, at=(s * 5, 22, 0))
        px = s * 5
        box(f"pauldron_{nm}_top", f"pauldron_{nm}", [4, 1, 5.5], scute(f"pa{nm}", "top", base=7.5),
            centre=(px + s * 2.45, 25.2, 0), rot=(0, 0, -s * 24))
        box(f"pauldron_{nm}_lame", f"pauldron_{nm}", [4, 1, 5.5], scute(f"pb{nm}", "top", base=5.5),
            centre=(px + s * 4.35, 22.9, 0), rot=(0, 0, -s * 70))
        box(f"pauldron_{nm}_rivet", f"pauldron_{nm}", [1, 0.5, 1], m_pale(9.0), centre=(px + s * 2.3, 25.85, 0),
            rot=(0, 0, -s * 24))

    # ------------------------------------------------------------------- the leggings (knee guards, hip plates)
    for s, nm in ((1, "l"), (-1, "r")):
        lx = s * 1.9
        bone(f"knee_{nm}", None, at=(lx, 12, 0))

        box(f"knee_{nm}_plate", f"knee_{nm}", [4, 3.5, 1], scute(f"kp{nm}", "front", base=6.0),
            centre=(lx, 7.75, 3.0))
        box(f"knee_{nm}_boss", f"knee_{nm}", [2.5, 2, 0.5], scute(f"kb{nm}", "front", base=7.0),
            centre=(lx, 7.75, 3.75))
        box(f"knee_{nm}_rivet", f"knee_{nm}", [1, 1, 0.5], m_pale(9.5), centre=(lx, 7.75, 4.25))
        for w in (1, -1):
            box(f"knee_{nm}_wing_{'o' if w == s else 'i'}", f"knee_{nm}", [1.5, 3, 1],
                scute(f"kw{nm}{w}", "front", base=5.0), centre=(lx + w * 2.35, 7.75, 2.45), rot=(0, w * 40, 0))
        box(f"hip_{nm}", f"knee_{nm}", [1, 4.5, 4.5], scute(f"hp{nm}", "right" if s > 0 else "left", base=6.5),
            centre=(lx + s * 2.85, 9.0, 0.0), rot=(0, 0, s * 8))

    # ------------------------------------------------------------------- the boots
    for s, nm in ((1, "l"), (-1, "r")):
        lx = s * 1.9
        bone(f"boot_{nm}", None, at=(lx, 12, 0))
        b = f"boot_{nm}"
        box(f"{b}_upper", b, [5, 3.5, 5], m_scales(seed=90 + s, base=5.8), centre=(lx, 2.75, 0))
        box(f"{b}_shin", b, [3.5, 2.5, 0.5], scute(f"{b}sh", "front", base=7.0),
            centre=(lx, 3.4, 2.75))
        box(f"{b}_cuff", b, [5.5, 1, 5.5], m_scales(seed=94 + s, base=4.2, olive=0.3), centre=(lx, 4.75, 0))
        box(f"{b}_band", b, [5.5, 1, 5.5], m_scales(seed=96 + s, base=3.8, olive=0.9), centre=(lx, 1.75, 0))
        box(f"{b}_buckle", b, [0.5, 1.5, 1.5], m_pale(9.0), centre=(lx + s * 3.0, 1.75, 0.5))
        box(f"{b}_foot", b, [5, 1.5, 2.5], m_scales(seed=92 + s, base=5.2), centre=(lx, 1.75, 3.25))
        box(f"{b}_toecap", b, [5, 1, 3], scute(f"{b}tc", "top", base=7.5), centre=(lx, 2.6, 3.4),
            rot=(18, 0, 0))
        box(f"{b}_toe", b, [4.5, 1, 1.5], scute(f"{b}tf", "top", base=6.0),
            centre=(lx, 1.75, 4.75), rot=(64, 0, 0))
        box(f"{b}_sole", b, [6, 1.5, 8], m_horn(seed=84 + s, base=2.8), centre=(lx, 0.25, 1.0))

        def bolt(t):
            if t.face in ("right", "left") and not t.border and t.u % 3 == 1:
                return ("prism", 8.5 if t.lit > -0.3 else 6.5)
            return None
        weight = m_horn(seed=86 + s, base=3.4, bolts=bolt)
        box(f"{b}_weight", b, [0.5, 1, 4], weight, centre=(lx + s * 3.25, 0.5, 0.75))
        box(f"{b}_weight_in", b, [0.5, 1, 4], weight, centre=(lx - s * 3.25, 0.5, 0.75))

    for pid, fn in painters:
        paint_part(R, pid, fn)

    styles = {
        "base": {"ramp": "shell", "tone": 5.0, "light": 0.0, "brush": {"off": True}, "dither": 0,
                 "rim": {"light": 0, "dark": 0}},
        "bone": {"ramp": "shell", "tone": 5.0},
        "glass": {"ramp": "glass", "tone": 3.0, "light": 0, "brush": {"off": True}, "dither": 0,
                  "rim": {"light": 0, "dark": 0},
                  "art_key": {str(i): f"glass:{i}" for i in range(len(RAMPS["glass"]))}},
    }
    return {
        "name": "Turtle Shell Armor",
        "description": "The Winterworks Turtle Shell diving set, worn, in the vanilla turtle's greens: a turtle-shell "
                       "diving helmet with a prismarine porthole, a carapace dive-tank harness with a plastron and "
                       "shoulder plates, prismarine knee guards and weighted diving boots. Minecraft pixel units, "
                       "density 2.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": D,
        "grounded": False,
        "budget": {"tris": 2400, "colors": 96},
        "light": {"dir": [-0.5, 1.0, 0.7], "strength": 0.0, "gradient": 0.0, "ao": 0.0},
        "minecraft": {"fps": 12, "alpha_parts": {"glass_pane": 0.32, "glass_glint": 0.78}},
        "render": {"background": "#14262c", "hero": [-150, 14], "shadow": 0.0},
        "palette": {"ramps": RAMPS},
        "styles": styles,
        "parts": R.P,
        "animations": {"idle": {"length": 1.0, "loop": True, "tracks": []}},
    }


def glass_art(n=12):
    """The porthole glass (round, 6 px across): sea-glass teal, lighter toward the top left, darker at the bottom
    right, a lighter rim of reflected light along the lower right."""
    rows = []
    c = (n - 1) / 2
    for y in range(n):
        row = ""
        for x in range(n):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy)
            if r > n / 2 - 0.3:
                row += "."
                continue
            g = -(dx * 0.55 + dy * 0.8) / (n / 2)
            i = 3.0 + 1.6 * g
            if r > n / 2 - 1.4 and dx + dy > 2:
                i = 5.2
            row += str(int(max(0, min(6, round(i)))))
        rows.append(row)
    return rows


def glint_art(n=12):
    """Two diagonal streaks of reflected light across the upper left of the glass."""
    rows = []
    c = (n - 1) / 2
    for y in range(n):
        row = ""
        for x in range(n):
            dx, dy = x - c, y - c
            if math.hypot(dx, dy) > n / 2 - 1.2:
                row += "."
                continue
            d = dx + dy
            if -5.5 <= d <= -4.0 and dx < 1:
                row += "8" if d > -4.9 else "7"
            elif -2.6 <= d <= -2.0 and -3 < dx < 0:
                row += "6"
            else:
                row += "."
        rows.append(row)
    return rows


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "turtle_shell_armor.json")
    dump(armor_spec(), a)
