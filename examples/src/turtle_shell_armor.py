"""Builds examples/turtle_shell_armor.json: the Turtle Shell diving set, worn (Winterworks, Tides & Treasures,
round 3: "more like diving gear and prismarine").

    python examples/src/turtle_shell_armor.py [armor.json]
    PYTHONHASHSEED=0 python -m lowpix mc export examples/turtle_shell_armor.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/turtle_shell_armor

One model holds every 3D piece of the set, each a root bone at the vanilla player part it rides on, so the sheet shows
the whole set worn and the game draws each bone after copying that part's pose (client.oceangear.TurtleShellRenderers):

* **Helmet** (`helmet`, on the head; pivot lowpix (0, 24, 0) = Minecraft (0, 0, 0)): a turtle-shell diving helmet.
  Octagonal walls of polished tortoiseshell round the head, a domed cap of green scutes on top (a central scute, a ring
  of six, a ring of twelve marginal scutes flaring over the rim), a round **porthole** in front (an octagonal ring of
  prismarine with eight prismarine bolts, its glass two translucent cards: `glass_pane` and `glass_glint`, under the
  bone `glass`, drawn in a translucent pass), small barred side ports, a prismarine collar with brass bolts round the
  bottom, and a little air hose from a brass port at the back.
* **Chestplate** (`carapace`, `plastron`, `harness` on the body, pivot (0, 24, 0); `pauldron_l`, `pauldron_r` on the
  arms, pivots (5, 22, 0) and (-5, 22, 0)): on the back a dive tank harness: a domed carapace of green scutes trimmed
  with a ring of prismarine marginal plates, a prismarine air tank down the spine between the costal scutes (brass bands,
  a brass valve and handwheel on top, a brass foot ring); on the chest a cream plastron in segments; leather straps over
  the shoulders with brass buckles, and a belt; on each shoulder two overlapping shell plates edged in prismarine.
* **Leggings** (`knee_l`, `knee_r` on the legs, pivots (1.9, 12, 0) and (-1.9, 12, 0)): prismarine knee guards with a
  shell boss and a brass rivet, and a shell plate over the outside of each hip; the rest is the armour layer
  (textures/models/armor/turtle_shell_layer_2.png).
* **Boots** (`boot_l`, `boot_r` on the legs): weighted diving boots: leather uppers plated with shell, a prismarine cuff,
  a brass ankle band and buckle, a shell toe cap, a thick prismarine sole with brass weights.

Every texel is painted here (`paint_part`): light from the top left and front, lit and shaded edges per face, scutes
with seams, lips, growth rings and tortoiseshell flames, mottled prismarine with crystal glints, polished brass, stitched
leather. Units are Minecraft pixels, density 2. Nothing sits where the arms swing except the shoulder plates (on the
arms) and the carapace (within x +-5.5, behind z = -2).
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
# ramps, dark -> light, hue-shifted (shadows cool, lights warm)
RAMPS = {
    # green scutes
    "shell": ["#0f2414", "#17331a", "#21431e", "#2c5422", "#386526", "#46772b", "#558a31", "#679c38", "#7caf42",
              "#97c352", "#b7d86d"],
    # tortoiseshell brown (the helmet's walls, flames in the scutes)
    "tort": ["#24150a", "#331d0c", "#44270f", "#573213", "#6b3e17", "#804c1c", "#965c23", "#ad6f2c", "#c48638",
             "#d9a04b"],
    # prismarine: teal-green stone and its crystals
    "prism": ["#0a2422", "#10302d", "#163e3a", "#1c4c46", "#235c54", "#2a6c62", "#337d70", "#3e8f7f", "#4ba190",
              "#5cb3a0", "#78c8b4", "#a3e1cd", "#cdf4e4"],
    "brass": ["#2f1c07", "#46290a", "#5f390d", "#7a4c12", "#956118", "#b07a21", "#c9952e", "#deb143", "#ecca68",
              "#f8e39c"],
    "leather": ["#1c100a", "#28170e", "#352013", "#432918", "#52331e", "#623d24", "#73492b", "#855633"],
    # the plastron: cream horn
    "cream": ["#3a2a14", "#4e3a1d", "#655027", "#7c6633", "#937c42", "#a99252", "#bea865", "#d0bc7b", "#e0cf94",
              "#eee0b0", "#f8efcf"],
    "glass": ["#0b2230", "#123547", "#1a4b5e", "#266576", "#3a8494", "#5aa8b5", "#86cfd8", "#c3eef0", "#f2fffb"],
    "rubber": ["#0e1716", "#152120", "#1c2c2a", "#243835", "#2d4541"],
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


def shade(t, base, gain=2.2, rim=1.0):
    """The ramp index of a plain texel: base + light + the edge rim."""
    i = base + gain * t.lit
    if t.edge > 0.25:
        i += 1.2 * rim
    elif t.edge < -0.25:
        i -= 1.0 * rim
    return i


# ----------------------------------------------------------------------- materials
def m_prism(seed=0, base=6.0, crystals=0.05, bolts=None):
    """Prismarine: teal stone in soft blotches, a few crystal glints, lit and shaded edges. bolts(t) -> brass bolt."""
    def fn(t):
        if bolts:
            b = bolts(t)
            if b is not None:
                return b
        i = shade(t, base, 2.4, 1.3)
        cell = (int(t.p[0] * 1.0 + 50), int(t.p[1] * 1.0 + 50), int(t.p[2] * 1.0 + 50))
        h = hash01("prism", seed, *cell)
        i += -1.0 if h < 0.25 else (0.8 if h > 0.8 else 0.0)
        if not t.border and hash01("glint", seed, t.pid, t.face, t.u, t.v) < crystals and t.lit > -0.2:
            i = 10.5 + t.lit
        return ("prism", i)
    return fn


def m_brass(base=5.5, spec=True):
    def fn(t):
        i = shade(t, base, 2.0, 1.6)
        if spec and t.u == 1 and t.v == 1 and t.W > 3 and t.H > 3 and t.lit > 0:
            i = 9
        return ("brass", i)
    return fn


def m_leather(base=4.0, stitch="long"):
    """Leather straps: darker edges, a stitched line one texel in along the long sides."""
    def fn(t):
        i = shade(t, base, 1.6, 0.9)
        long_u = t.W >= t.H
        if stitch and t.W > 2 and t.H > 2:
            on = (t.v in (1, t.H - 2)) if long_u else (t.u in (1, t.W - 2))
            k = t.u if long_u else t.v
            if on and k % 2 == 0 and not t.border:
                i = base + 2.5 + t.lit
        return ("leather", i)
    return fn


def m_tort(seed=0, base=5.0):
    """Polished tortoiseshell: warm brown with dark blotches and amber flares, lit edges."""
    def fn(t):
        i = shade(t, base, 2.0, 1.4)
        x, y, z = t.p
        s = math.sin(x * 0.9 + seed) * math.cos(z * 0.8 - seed * 0.7) + math.sin(y * 1.3 + x * 0.4 + seed * 1.3)
        if s > 1.1:
            i += 2.0
        elif s < -1.0:
            i -= 2.0
        return ("tort", i)
    return fn


def m_cream(base=7.0, seams=()):
    def fn(t):
        i = shade(t, base, 1.6, 1.2)
        for s in seams:
            c = s(t)
            if c is not None:
                return c
        return ("cream", i)
    return fn


def m_rubber(base=2.5):
    def fn(t):
        i = shade(t, base, 1.4, 0.8)
        if t.v % 2 == 1 and t.H >= t.W:   # ribs round a hose
            i -= 0.7
        return ("rubber", i)
    return fn


def scute(seed, outer, base=6.0, ring=True, areola=True, flames=3, trim=None, ramp="shell"):
    """A horny scute plate. On its `outer` face: a dark seam round the edge, a lip lit on the edges facing the light
    and shaded on the others, growth rings, an areola in the middle and a few tortoiseshell flames; on the other faces
    the plate's edge (lit on top). `trim`: a prismarine rim instead of the seam. `ramp`: green scutes ("shell", gold-brown
    areola and flames) or polished hawksbill ("tort", gold areola and amber flames)."""
    rng = rng_for("scute", seed)
    tone = base + rng.uniform(-0.6, 0.6)
    angs = [rng.uniform(0, 2 * math.pi) for _ in range(flames)]
    hawk = ramp == "tort"

    def fn(t):
        if t.face != outer:
            if trim:
                return ("prism", shade(t, 6.0, 2.0, 1.2))
            return (ramp, shade(t, tone - 2.0, 1.6, 1.0))
        W, H = t.W, t.H
        if t.border:
            if trim:
                return ("prism", shade(t, 6.5, 2.0, 1.5))
            return (ramp, 1.0 + (0.7 if t.edge > 0.25 else 0.0))
        if t.u in (1, W - 2) or t.v in (1, H - 2):
            e = 0.0
            if t.v == 1:
                e += t.up_l
            if t.v == H - 2:
                e -= t.up_l
            if t.u == 1:
                e -= t.right_l
            if t.u == W - 2:
                e += t.right_l
            return (ramp, tone + t.lit * 2 + (1.8 if e > 0.15 else (-1.2 if e < -0.15 else 0.3)))
        du = (t.u + 0.5 - W / 2) / max(1.0, W / 2 - 1)
        dv = (t.v + 0.5 - H / 2) / max(1.0, H / 2 - 1)
        rd = max(abs(du), abs(dv))
        if areola and rd < 0.3 and min(W, H) >= 6:
            if hawk:
                return ("tort", 8.6 + t.lit * 0.8 - (1 if (t.u + t.v) % 3 == 0 else 0))
            return ("tort", 7.5 + t.lit * 1.5 - (1 if (t.u + t.v) % 3 == 0 else 0))
        th = math.atan2(dv, du)
        for a0 in angs:
            if abs((th - a0 + math.pi) % (2 * math.pi) - math.pi) < 0.22 and rd > 0.3:
                if hawk:
                    return ("tort", 7.4 + t.lit * 1.2 - rd)
                return ("tort", 5.5 + t.lit * 1.5 - rd)
        i = tone + t.lit * 2.0
        if ring and min(W, H) >= 8 and int(rd * (min(W, H) / 2 - 1)) % 2 == 1:
            i -= 1.0
        return (ramp, i)
    return fn


def m_helm_shell(outer="front", y0=23.5, y1=32.0, rows=2, cells=8):
    """The helmet's walls: one continuous skin of staggered hawksbill scutes laid out round the helmet in world space
    (angle round the head, height), so the octagon's panels don't read as barrel staves: dark seams, a lip lit along
    each scute's top and shaded along its foot, a growth ring, a gold areola and amber flames."""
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
        if t.face != outer:
            return ("tort", shade(t, 3.2, 1.6, 1.0))
        r, k, fu, fv = cell(x, y, z)
        rng = rng_for("helm", r, k)
        tone = 4.4 + rng.uniform(-0.5, 0.5)
        w_px = 2 * math.pi * 5.6 / cells                     # a scute's width in px
        du, dv = min(fu, 1 - fu) * w_px, min(fv, 1 - fv) * rh  # px to the nearest side / top-or-foot
        if du < 0.5 or dv < 0.5:
            return ("tort", 1.0 + (0.6 if fv > 0.5 and dv < 0.5 else 0.0))
        if dv < 1.0:
            return ("tort", tone + t.lit * 1.6 + (2.0 if fv > 0.5 else -1.3))
        if du < 1.0:
            return ("tort", tone + t.lit * 1.6 + (0.9 if fu < 0.5 else -0.6))
        cu, cv = (fu - 0.5) * w_px, (fv - 0.5) * rh
        rd = max(abs(cu) / (w_px / 2), abs(cv) / (rh / 2))
        if rd < 0.28:
            return ("tort", 8.6 + t.lit * 0.6 - (1 if (t.u + t.v) % 3 == 0 else 0))
        ang = math.atan2(cv, cu)
        for a0 in (rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3)):
            if abs((ang - a0 + math.pi) % (2 * math.pi) - math.pi) < 0.25:
                return ("tort", 7.2 + t.lit * 1.0 - rd)
        i = tone + t.lit * 1.6
        if 0.55 < rd < 0.72:
            i -= 1.0
        return ("tort", i)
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
    # the porthole: an octagonal prismarine ring, eight prismarine bolts at its joints
    PY, PZ = 27.75, 5.75
    for k in range(8):
        a = math.radians(k * 45)
        box(f"port_{k}", "helmet", [3, 1, 1], m_prism(seed=20 + k, base=7.0, crystals=0.12),
            centre=(3.25 * math.sin(a), PY + 3.25 * math.cos(a), PZ), rot=(0, 0, -k * 45))
    for k in range(8):
        a = math.radians(22.5 + k * 45)
        box(f"port_bolt_{k}", "helmet", [0.5, 0.5, 0.5], lambda t: ("prism", 11 if t.lit > 0.3 else 8.5),
            centre=(3.25 * math.sin(a), PY + 3.25 * math.cos(a), PZ + 0.75))
    # the glass: two translucent cards under one bone (TurtleShellRenderers draws the bone in a translucent pass)
    bone("glass", "helmet", at=(0, PY, 5.3))
    card("glass_pane", "glass", glass_art(), "glass", at=(0, PY, 5.3))
    card("glass_glint", "glass", glint_art(), "glass", at=(0, PY, 5.35))
    # the cap: a dome of green scutes over the top
    box("cap_core", "helmet", [10, 1, 10], lambda t: ("shell", 1.5 + t.lit), centre=(0, 32.25, 0))
    box("cap_core_hi", "helmet", [7, 1, 7], lambda t: ("shell", 1.5 + t.lit), centre=(0, 33.5, 0))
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
        box(f"cap_rim_{k}", "helmet", [3.5, 1, 2], scute(f"cap_rim_{k}", "top", base=5.2, ring=False, flames=1),
            at=c, centre=c, wrot=frame_from(n, out))
    # the collar: a prismarine band round the bottom, brass bolts in it
    def collar_bolts(t):
        if t.face == "front" and t.v == 1 and t.u % 4 == 2:
            return ("brass", 8 if t.lit > 0 else 6.5)
        if t.face == "front" and t.v == 2 and t.u % 4 == 3:
            return ("prism", 2)
        return None
    for k in range(8):
        a = math.radians(k * 45)
        nx, nz = math.sin(a), math.cos(a)
        w, dist = (6.5, 5.5) if k % 2 == 0 else (4.0, 6.0)
        box(f"collar_{k}", "helmet", [w, 1.5, 1], m_prism(seed=40 + k, base=6.0, bolts=collar_bolts),
            centre=(nx * dist, 23.0, nz * dist), rot=yaw_to(nx, nz))
    # barred side ports
    for s, nm in ((1, "l"), (-1, "r")):
        def side_port(t):
            if t.face == ("right" if s > 0 else "left"):
                u, v = t.u, t.v
                if t.border:
                    return ("prism", shade(t, 7.0, 1.0, 1.4))
                if u in (2,) or v in (2,):
                    return ("brass", 6.5 + t.lit)          # the bars
                return ("glass", 2 if (u + v) % 3 else 4)
            return ("prism", shade(t, 6.0, 2.0, 1.2))
        box(f"side_port_{nm}", "helmet", [0.5, 2.5, 2.5], side_port, centre=(s * 5.75, 28.0, 0.0))
    # the air hose: a brass port at the back, a ribbed hose curling down and back, a brass coupling at its end
    box("hose_port", "helmet", [2, 2, 1], m_brass(5.5), centre=(0, 29.0, -6.0))
    pts = [np.array(p_) for p_ in ((0, 29.0, -6.4), (0, 28.0, -7.7), (0, 26.4, -8.4), (0, 24.6, -8.3))]
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        d = b - a
        ln = round(float(np.linalg.norm(d)) * 2 + 0.5) / 2
        pitch = math.degrees(math.atan2(-d[1], d[2]))
        box(f"hose_{k}", "helmet", [1, 1, ln], m_rubber(3.0), centre=(a + b) / 2, rot=(pitch, 0, 0))
    box("hose_coupling", "helmet", [1.5, 1.5, 1.5], m_brass(5.0), centre=(0, 23.9, -8.1))

    # ------------------------------------------------------------------- the chestplate (body and arms)
    bone("carapace", None, at=(0, 24, 0))
    A, B, YC, HD = 5.5, 6.6, 18.0, 4.4

    def back_at(x, y):
        s = max(0.0, 1 - (x / A) ** 2 - ((y - YC) / B) ** 2)
        z = -2.0 - HD * math.sqrt(s)
        n = np.array((x / A ** 2, (y - YC) / B ** 2, -max(-(z + 2.0), 0.3) / HD ** 2))
        return np.array((x, y, z)), n / np.linalg.norm(n)

    # the dark shell under the plates (shows only in the seams)
    box("shell_core", "carapace", [10, 12, 1.5], lambda t: ("shell", 1.2 + t.lit * 0.8), centre=(0, 18.0, -2.75))
    box("shell_core_hi", "carapace", [7, 9, 1.5], lambda t: ("shell", 1.2 + t.lit * 0.8), centre=(0, 18.0, -4.0))

    def back_plate(id, x, y, size, sink=0.4, fn=None):
        pt, n = back_at(x, y)
        c = pt - n * (size[1] / 2 - sink)
        box(id, "carapace", size, fn or scute(id, "top"), at=c, centre=c, wrot=frame_from(n, (0, 1, 0)))

    for sd, nm in ((1, "l"), (-1, "r")):
        for k, y in enumerate((21.6, 17.6, 13.8)):
            back_plate(f"costal_{nm}{k}", sd * 3.25, y, [3, 1, 4] if k != 1 else [3, 1, 4.5])
    # the prismarine trim: a ring of marginal plates round the rim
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
        box(f"marginal_{k}", "carapace", [3, 1, 2], scute(f"m{k}", "top", trim=True, base=6.0, ring=False,
                                                            areola=False, flames=0),
            at=c, centre=c, wrot=frame_from(n, out))
    # the air tank down the spine: an octagonal prismarine cylinder (two crossed boxes and four diagonal fillers)
    TZ, TY0, TY1 = -6.4, 12.5, 20.0
    ty, th_ = (TY0 + TY1) / 2, TY1 - TY0
    box("tank", "carapace", [3.5, th_, 2], m_prism(seed=60, base=6.5, crystals=0.08), centre=(0, ty, TZ))
    box("tank_x", "carapace", [2, th_, 3.5], m_prism(seed=61, base=6.5, crystals=0.08), centre=(0, ty, TZ))
    for k, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        r_ = (1.75 + 1.0) / math.sqrt(2) - 0.25
        box(f"tank_d{k}", "carapace", [1, th_, 0.5], m_prism(seed=62 + k, base=6.5),
            centre=(sx * r_ / math.sqrt(2), ty, TZ + sz * r_ / math.sqrt(2)), rot=yaw_to(sx, sz))
    for k, y in enumerate((14.25, 18.5)):
        box(f"tank_band_{k}", "carapace", [4, 1, 4], m_brass(5.0), centre=(0, y, TZ))
    box("tank_foot", "carapace", [3, 1, 3], m_brass(4.5), centre=(0, TY0 - 0.5, TZ))
    box("tank_neck", "carapace", [2.5, 0.5, 2.5], m_brass(4.5), centre=(0, TY1 + 0.25, TZ))
    box("tank_valve", "carapace", [2, 1.5, 2], m_brass(5.5), centre=(0, TY1 + 1.25, TZ))
    box("tank_outlet", "carapace", [1, 1, 1.5], m_brass(5.0), centre=(0, TY1 + 1.25, TZ - 1.75))
    box("tank_wheel", "carapace", [0.5, 2.5, 0.5], m_brass(6.0, spec=False), centre=(1.25, TY1 + 1.25, TZ))
    box("tank_wheel_h", "carapace", [0.5, 0.5, 2.5], m_brass(6.0, spec=False), centre=(1.25, TY1 + 1.25, TZ))
    back_plate("nuchal", 0.0, 23.3, [3, 1, 2.5])

    # the plastron: cream plates in segments, a prismarine edge
    bone("plastron", None, at=(0, 24, 0))

    def plast_seams(t):
        if t.face != "front":
            return None
        if t.border:
            return ("prism", 7.5 if t.edge > 0 else 5.0)
        x, y = t.p[0], t.p[1]
        if abs(x) < 0.3:
            return ("cream", 2.5)
        for ys in (20.5, 17.75, 15.25):
            if abs(y - ys) < 0.26:
                return ("cream", 3.0)
            if 0.25 < y - ys < 0.75:
                return ("cream", 9.5)
        return None
    box("plastron_plate", "plastron", [6, 9.5, 1], m_cream(7.0, (plast_seams,)), centre=(0, 18.25, 2.5))
    for s, nm in ((1, "l"), (-1, "r")):
        box(f"plastron_{nm}", "plastron", [1.5, 8.5, 1], m_cream(6.0, (plast_seams,)), centre=(s * 3.35, 18.0, 1.85),
            rot=(0, s * 38, 0))
    box("gular", "plastron", [5, 1.5, 1], m_cream(7.0, (plast_seams,)), centre=(0, 23.4, 2.35), rot=(-15, 0, 0))

    # the harness: straps over the shoulders, brass buckles, a belt
    bone("harness", None, at=(0, 24, 0))
    for s, nm in ((1, "l"), (-1, "r")):
        box(f"strap_front_{nm}", "harness", [1.5, 10, 0.5], m_leather(4.0), centre=(s * 2.25, 18.5, 3.25))
        box(f"strap_top_{nm}", "harness", [1.5, 0.5, 6.5], m_leather(4.5), centre=(s * 2.25, 24.25, 0.25))
        box(f"buckle_{nm}", "harness", [2, 1.5, 0.5], m_brass(5.5), centre=(s * 2.25, 19.75, 3.75))
    box("belt", "harness", [9.5, 1.5, 6], m_leather(3.5), centre=(0, 12.75, 0.25))
    box("belt_buckle", "harness", [2.5, 2, 0.5], m_brass(5.5), centre=(0, 12.75, 3.5))

    # the shoulder plates (on the arms)
    for s, nm in ((1, "l"), (-1, "r")):
        bone(f"pauldron_{nm}", None, at=(s * 5, 22, 0))
        px = s * 5
        box(f"pauldron_{nm}_top", f"pauldron_{nm}", [4, 1, 5.5], scute(f"pa{nm}", "top", base=6.5, flames=2),
            centre=(px + s * 2.45, 25.2, 0), rot=(0, 0, -s * 24))
        box(f"pauldron_{nm}_lame", f"pauldron_{nm}", [4, 1, 5.5], scute(f"pb{nm}", "top", base=5.5, flames=1,
                                                                           trim=True),
            centre=(px + s * 4.35, 22.9, 0), rot=(0, 0, -s * 70))
        box(f"pauldron_{nm}_rivet", f"pauldron_{nm}", [1, 0.5, 1], m_brass(6.0), centre=(px + s * 2.3, 25.85, 0),
            rot=(0, 0, -s * 24))

    # ------------------------------------------------------------------- the leggings (knee guards, hip plates)
    for s, nm in ((1, "l"), (-1, "r")):
        lx = s * 1.9
        bone(f"knee_{nm}", None, at=(lx, 12, 0))

        def knee_face(t, s=s):
            if t.face == "front" and not t.border and abs(t.q[0]) < 0.6 and abs(t.q[1]) < 0.6:
                return ("brass", 7.5 if t.lit > 0 else 6)
            return None
        box(f"knee_{nm}_plate", f"knee_{nm}", [4, 3.5, 1], m_prism(seed=70 + s, base=7.0, crystals=0.1),
            centre=(lx, 7.75, 3.0))
        box(f"knee_{nm}_boss", f"knee_{nm}", [2.5, 2, 0.5], scute(f"kb{nm}", "front", base=6.5, ring=False,
                                                                  areola=False, flames=1),
            centre=(lx, 7.75, 3.75))
        box(f"knee_{nm}_rivet", f"knee_{nm}", [1, 1, 0.5], m_brass(6.5), centre=(lx, 7.75, 4.25))
        for w in (1, -1):
            box(f"knee_{nm}_wing_{'o' if w == s else 'i'}", f"knee_{nm}", [1.5, 3, 1],
                m_prism(seed=74 + s * w, base=6.0), centre=(lx + w * 2.35, 7.75, 2.45), rot=(0, w * 40, 0))
        box(f"hip_{nm}", f"knee_{nm}", [1, 4.5, 4.5], scute(f"hp{nm}", "right" if s > 0 else "left", base=6.0,
                                                            flames=2),
            centre=(lx + s * 2.85, 9.0, 0.0), rot=(0, 0, s * 8))

    # ------------------------------------------------------------------- the boots
    for s, nm in ((1, "l"), (-1, "r")):
        lx = s * 1.9
        bone(f"boot_{nm}", None, at=(lx, 12, 0))
        b = f"boot_{nm}"
        box(f"{b}_upper", b, [5, 3.5, 5], m_leather(4.0, stitch=None), centre=(lx, 2.75, 0))
        box(f"{b}_shin", b, [3.5, 2.5, 0.5], scute(f"{b}sh", "front", base=6.0, ring=False, flames=1),
            centre=(lx, 3.4, 2.75))
        box(f"{b}_cuff", b, [5.5, 1, 5.5], m_leather(5.0, stitch=None), centre=(lx, 4.75, 0))
        box(f"{b}_band", b, [5.5, 1, 5.5], m_brass(5.0, spec=False), centre=(lx, 1.75, 0))
        box(f"{b}_buckle", b, [0.5, 1.5, 1.5], m_brass(6.0), centre=(lx + s * 3.0, 1.75, 0.5))
        box(f"{b}_foot", b, [5, 1.5, 2.5], m_leather(3.5, stitch=None), centre=(lx, 1.75, 3.25))
        box(f"{b}_toecap", b, [5, 1, 3], scute(f"{b}tc", "top", base=6.5, flames=2), centre=(lx, 2.6, 3.4),
            rot=(18, 0, 0))
        box(f"{b}_toe", b, [4.5, 1, 1.5], scute(f"{b}tf", "top", base=5.5, ring=False, areola=False, flames=1),
            centre=(lx, 1.75, 4.75), rot=(64, 0, 0))
        box(f"{b}_sole", b, [6, 1.5, 8], m_prism(seed=84 + s, base=6.0, crystals=0.06), centre=(lx, 0.25, 1.0))

        def weight(t):
            if t.face in ("right", "left") and not t.border and t.u % 3 == 1:
                return ("brass", 3.5)
            return ("brass", shade(t, 5.5, 2.0, 1.6))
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
        "description": "The Winterworks Turtle Shell diving set, worn: a turtle-shell diving helmet with a prismarine "
                       "porthole, a carapace dive-tank harness with a plastron and shoulder plates, prismarine knee "
                       "guards and weighted diving boots. Minecraft pixel units, density 2.",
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
    """The porthole glass (round, 6 px across): deep teal-blue, lighter toward the top left, darker at the bottom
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
            i = 2.2 + 1.6 * g
            if r > n / 2 - 1.4 and dx + dy > 2:
                i = 4.2
            row += str(int(max(0, min(5, round(i)))))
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
