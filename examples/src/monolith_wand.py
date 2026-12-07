"""Builds examples/monolith_wand.json: the Monolith Wand, v3 (Winterworks "Living End" gear; a 3D weapon in the hands,
on the ground and in item frames, its 32 x 32 icon in slots: mods/winterworks/docs/ROUND_2.md section 2 and
END_UPDATE.md section 17).

    python examples/src/monolith_wand.py [examples/monolith_wand.json] [--preview DIR]

writes the spec and an 8x preview of the older 32 x 32 icon in DIR (the 32 x 32 one is winterworks_icons32.py's).

Exported into the mod with a fixed hash seed (PYTHONHASHSEED=0):

    python -m lowpix mc export examples/monolith_wand.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith_wand

A staff carved from the Monolith, in the same language as the Monolith itself (a majestic petrified Medusa: an ancient
divine statue of obsidian and meteorite rock with glowing violet and magma seams, caged End crystals and carved
serpents). A shaft of polished obsidian with an inlaid crystal line up each face, banded with smooth meteorite rings
and wound round by two carved obsidian serpents (clean stylised scales, a crystal line down each back) whose heads rest
under the crown. A grip of banded obsidian and a pommel of raw meteorite with a molten seam and a glowing core. At the
head a crown: a carved cup and meteorite rim, four slender cage bars curving up round a slowly turning End crystal
(two nested glassy frames, the vanilla crystal's way), and inside it the Monolith's eye, a glowing crystal orb with a
simple slit that turns to look where you aim. Round the crown rise six sculpted serpents, three tall and three short,
each a chain of segments with a hinged jaw: the Medusa crown.

No sawtooth anywhere: smooth bands, carved runes and inlaid crystal lines only.

The hand holds the shaft at the root joint, which sits at lowpix (0, 24, 0) = Minecraft model (0, 0, 0); the wand
stands straight up from there (lowpix +Y, Minecraft -Y), the eye looks forward (lowpix +Z, Minecraft -Z). Units are
Minecraft pixels, density 4 (four texels per pixel), every box size a multiple of 0.25.

Contract (client.endgear.MonolithWandRenderer). Bones: rod (root: shaft, grip, bands, pommel, the coiled serpents
coil_<s>_<k>, coil_<s>_head), head (the crown: collar, cup, rim, cage bars cage_<k>_<j>, cap, finial), crystal (spins:
crystal_outer, and crystal_inner which spins the other way), eye (the orb: eye_orb, eye_orb_w, eye_orb_h; posed by the
renderer to look where you aim), snake_<k>_0..3 (a chain, k = 0..5, even k tall), snake_<k>_head, snake_<k>_jaw.
Clips: idle (6 s loop: the serpents sway, the crystal turns, the eye glances about), charge (1 s, posed by charge
fraction: the serpents rear back, jaws wide), strike (0.6 s: the serpents lunge and snap), release (0.9 s: the serpents
thrust up to the sky and settle). Glow: the crystal, the eye, every crystal line, seam and rune, the serpents' eyes.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, euler, osc, spin, wave  # noqa: E402
from hex_kit import keys as _keys  # noqa: E402
from obsidian_kit import RAMPS as OK_RAMPS  # noqa: E402
import weapon_icons  # noqa: E402

D = 4
R = Rig(density=D, bone_style="obsidian")
part, bone = R.part, R.bone


def q(v):
    """Snap a size to whole texels (0.25 px)."""
    return max(0.25, round(v * D) / D)


def frame(d, up):
    """A world rotation whose local +Z runs along `d` and whose local +Y (a serpent's back) leans toward `up`."""
    z = np.array(d, float)
    z /= np.linalg.norm(z)
    up = np.array(up, float)
    x = np.cross(up, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross([0.0, 0.0, 1.0] if abs(z[2]) < 0.9 else [1.0, 0.0, 0.0], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    return np.stack([x, y, z], axis=1)


def seg(id, parent, a, b, w, h, style, up, extra=0.25, **kw):
    """A box from `a` toward `b` (world), `w` wide and `h` tall across, its back toward `up`; the joint at `a`,
    a little longer than the gap (`extra`) so chained segments overlap. Returns the part."""
    a, b = np.array(a, float), np.array(b, float)
    L = q(np.linalg.norm(b - a) + extra)
    return part(id, parent, [q(w), q(h), L], style, at=a, wrot=euler(frame(b - a, up)), offset=(0, 0, L / 2 - extra / 2),
                **kw)


def corner_up():
    """The rotation that stands a cube on its corner (its (1, 1, 1) diagonal straight up)."""
    a = np.array([1.0, 1.0, 1.0]) / math.sqrt(3)
    b = np.array([0.0, 1.0, 0.0])
    v, c = np.cross(a, b), float(np.dot(a, b))
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return vx, c


def tilt(extra_y=0.0):
    vx, c = corner_up()
    Rm = np.eye(3) + vx + vx @ vx * (1.0 / (1.0 + c))
    ry = math.radians(extra_y)
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    return euler(Ry @ Rm)


def radial(a_deg, r, y):
    a = math.radians(a_deg)
    return np.array([r * math.sin(a), y, r * math.cos(a)])


G = 24.0                      # the grip (Minecraft y = 0)
HY = G + 20.0                 # the crown's base
CY = HY + 6.0                 # the crystal's (and the eye's) centre

# ======================================================================= the rod: shaft, grip, bands, pommel
bone("rod", None, at=(0, G, 0))
part("shaft", "rod", [1.5, 23.0, 1.5], "shaft", centre=(0, G + 7.5, 0))
part("grip", "rod", [2.0, 5.5, 2.0], "grip", centre=(0, G - 0.25, 0))
for k, y in enumerate((G + 2.75, G - 3.25)):
    part(f"grip_ring_{k}", "rod", [2.5, 0.5, 2.5], "meteor_ring", centre=(0, y, 0))
for k, y in enumerate((G + 8.5, G + 14.5)):
    part(f"band_{k}", "rod", [2.25, 1.25, 2.25], "meteor_band", centre=(0, y, 0), rot=(0, 45, 0))
# the pommel: a raw meteorite chunk with a molten seam and a glowing core at its point
PY = G - 5.25
part("pommel", "rod", [3.25, 2.75, 3.25], "meteor_chunk", centre=(0, PY, 0), rot=(10, 30, 8))
part("pommel_lump_0", "pommel", [2.0, 1.75, 2.0], "meteor_chunk", centre=(1.0, PY - 0.8, 0.5), rot=(25, 10, 30))
part("pommel_lump_1", "pommel", [1.75, 1.75, 1.75], "meteor_chunk", centre=(-0.8, PY - 1.0, -0.7), rot=(-20, 50, -15))
part("pommel_core", "pommel", [1.5, 1.5, 1.5], "magma_gem", centre=(0, PY - 1.9, 0), rot=tilt(15))

# ======================================================================= two carved serpents coiling up the shaft
COIL_Y0, COIL_Y1, COIL_R, TURNS, N_COIL = G + 3.5, G + 18.0, 1.05, 2.0, 16
for s, a0 in enumerate((0.0, 180.0)):
    pts = []
    for i in range(N_COIL + 1):
        t = i / N_COIL
        pts.append(radial(a0 + 360.0 * TURNS * t, COIL_R, COIL_Y0 + (COIL_Y1 - COIL_Y0) * t))
    for i in range(N_COIL):
        a, b = pts[i], pts[i + 1]
        out = (a + b) / 2 * np.array([1, 0, 1])
        w = 0.5 if i < 2 else 0.75
        seg(f"coil_{s}_{i}", "rod", a, b, w, w, "serpent", up=out)
    # the neck lifts away from the shaft and the head rests, looking out, under the crown
    end = pts[-1]
    ang = a0 + 360.0 * TURNS
    neck = radial(ang + 30, 2.2, COIL_Y1 + 1.0)
    seg(f"coil_{s}_neck", "rod", end, neck, 0.75, 0.75, "serpent", up=neck * np.array([1, 0, 1]))
    look = radial(ang + 45, 1.0, 0.0) + np.array([0, 0.25, 0])
    seg(f"coil_{s}_head", "rod", neck, neck + look, 1.0, 0.75, "serpent_head", up=(0, 1, 0), extra=0.5)

# ======================================================================= the crown
bone("head", "rod", at=(0, HY, 0))
part("collar", "head", [2.75, 1.0, 2.75], "meteor_band", centre=(0, HY - 0.5, 0))
part("cup", "head", [3.5, 1.0, 3.5], "carved", centre=(0, HY + 0.5, 0), rot=(0, 45, 0))
part("cup_rim", "head", [4.5, 0.75, 4.5], "meteor_ring", centre=(0, HY + 1.375, 0))
# four slender cage bars curving up round the crystal and meeting over it
for k, a in enumerate((45, 135, 225, 315)):
    p0, p1 = radial(a, 2.0, HY + 1.75), radial(a, 3.9, CY - 1.25)
    p2, p3 = radial(a, 3.9, CY + 1.25), radial(a, 0.75, CY + 4.25)
    out = radial(a, 1.0, 0)
    b0 = seg(f"cage_{k}_0", "head", p0, p1, 0.75, 0.75, "cage", up=out)
    b1 = seg(f"cage_{k}_1", b0["id"], p1, p2, 0.75, 0.75, "cage", up=out)
    seg(f"cage_{k}_2", b1["id"], p2, p3, 0.75, 0.75, "cage", up=out)
part("cap", "head", [2.0, 1.0, 2.0], "carved", centre=(0, CY + 4.5, 0), rot=(0, 45, 0))
part("finial", "cap", [1.0, 1.0, 1.0], "crystal_gem", centre=(0, CY + 5.6, 0), rot=tilt(0))

# the End crystal: two nested glassy frames standing on their corners, turning
bone("crystal", "head", at=(0, CY, 0))
part("crystal_outer", "crystal", [4.0, 4.0, 4.0], "crystal_frame", centre=(0, CY, 0), rot=tilt(0))
bone("crystal_spin", "crystal", at=(0, CY, 0))
part("crystal_inner", "crystal_spin", [3.25, 3.25, 3.25], "crystal_frame_inner", centre=(0, CY, 0), rot=tilt(30))

# the Monolith's eye: a glowing crystal orb (three crossing boxes, rounded) with a simple slit on its front
bone("eye", "head", at=(0, CY, 0))
part("eye_orb", "eye", [2.0, 2.0, 2.5], "eye_front", centre=(0, CY, 0))
part("eye_orb_w", "eye", [2.5, 1.5, 2.0], "eye_gem", centre=(0, CY, 0))
part("eye_orb_h", "eye", [1.5, 2.5, 2.0], "eye_gem", centre=(0, CY, 0))

# ======================================================================= the Medusa crown: six sculpted serpents
# Each serpent rises from the rim in a gentle S (radius, height above HY, and a sideways sweep in degrees round the
# crown), a uraeus: its neck spread into a regal hood with an inlaid crystal drop, the head looking out over the world.
TALL = [(2.0, 1.5, 0), (3.4, 2.6, 7), (4.5, 4.6, 13), (4.9, 7.0, 8), (4.6, 9.2, -2)]
SHORT = [(2.0, 1.5, 0), (3.2, 2.3, -7), (4.1, 3.9, -12), (4.4, 5.8, -7), (4.2, 7.5, 2)]
SNAKES = []
for k in range(6):
    a = 60.0 * k + 30.0
    tall = k % 2 == 0
    ctrl = TALL if tall else SHORT
    pts = [radial(a + da, r, HY + h) for r, h, da in ctrl]
    out = radial(a, 1.0, 0.0)
    prev = "head"
    widths = (1.25, 1.0, 1.0, 0.75)
    for j in range(4):
        # the back faces out from the crown low down and turns to face up the neck
        up = out * (0.9 - 0.25 * j) + np.array([0, 0.3 + 0.15 * j, 0])
        p = seg(f"snake_{k}_{j}", prev, pts[j], pts[j + 1], widths[j], widths[j], "serpent", up=up)
        prev = p["id"]
    # the hood: two broad carved plates spread behind the head, a glowing crystal drop inlaid in the middle
    hp = pts[-1]
    look = radial(a + (6 if tall else -6), 1.0, 0.0) + np.array([0, -0.12 if tall else 0.0, 0])
    look /= np.linalg.norm(look)
    Rh = frame(look, (0, 1, 0))
    hood_at = hp - Rh @ np.array([0, 0, 0.25])
    part(f"snake_{k}_hood", prev, [2.75 if tall else 2.25, 2.5 if tall else 2.0, 0.25], "serpent_hood", at=hood_at,
         wrot=euler(Rh), offset=(0, -0.5 if tall else -0.4, 0))
    head = seg(f"snake_{k}_head", prev, hp, hp + look * 1.25, 1.25, 0.75, "serpent_head", up=(0, 1, 0), extra=0.5)
    Rw, at = R.F[head["id"]]
    part(f"snake_{k}_snout", head["id"], [0.75, 0.5, 0.5], "serpent_snout", at=at + Rw @ np.array([0, 0.0, 1.5]),
         wrot=euler(Rw), offset=(0, 0.0, 0.25))
    # the jaw hangs from the back of the head, closed (the clips open it)
    jaw_at = at + Rw @ np.array([0, -0.375, -0.125])
    part(f"snake_{k}_jaw", head["id"], [1.0, 0.25, 1.75], "serpent_jaw", at=jaw_at,
         wrot=euler(Rw), offset=(0, -0.125, 0.875))
    SNAKES.append((k, tall))

# ======================================================================= palette and paint
RAMPS = {
    "obsidian": OK_RAMPS["obsidian"],
    "crying": OK_RAMPS["crying"],
    "eye": OK_RAMPS["eye"],
    "meteor": OK_RAMPS["meteor"],
    "molten": OK_RAMPS["molten"],
    # pale carved obsidian for the serpents' bellies: a cool lilac-grey, like polished stone in starlight
    "lilac": ["#1d1828", "#2b243a", "#3b324e", "#4d4363", "#615679", "#776b90", "#8f84a8", "#aaa0c0"],
}


def paint(ramp, tone, light=1.0, lip=1.2, shade=-1.0, layers=(), **kw):
    """Clean, sculpted texels: the painted light, a lit lip and a dark lip on the edges (a darker shade of the part's
    own ramp, never black), no dithering; markings in `layers`."""
    st = {"ramp": ramp, "tone": tone, "light": light, "dither": 0.0,
          "rim": {"light": 1, "dark": 1, "light_shift": lip, "dark_shift": shade}, "layers": list(layers)}
    st.update(kw)
    return st


def line(axis, w, tone=4.6, faces=("sides",), ramp="crying", id="inlay"):
    """An inlaid crystal line: a smooth, straight glowing band down the middle of a face."""
    return {"id": id, "op": "band", "axis": axis, "from": -w, "to": w, "ramp": ramp, "tone": tone, "faces": list(faces)}


def rune_stamps(glyphs, faces, at, ramp_key="crying:5", groove="obsidian:1"):
    """Carved runes: each glyph's strokes glow, ringed by a 1-texel groove of darker stone."""
    out = []
    for k, (g, face) in enumerate(zip(glyphs, faces)):
        h, w = len(g), len(g[0])
        rows = [["."] * (w + 2) for _ in range(h + 2)]
        for y in range(h):
            for x in range(w):
                if g[y][x] == "#":
                    rows[y + 1][x + 1] = "r"
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        if rows[y + 1 + dy][x + 1 + dx] == ".":
                            rows[y + 1 + dy][x + 1 + dx] = "g"
        for y in range(h):
            for x in range(w):
                if g[y][x] == "#":
                    rows[y + 1][x + 1] = "r"
        out.append({"face": face, "at": at, "art": ["".join(r) for r in rows], "key": {"r": ramp_key, "g": groove}})
    return out


# small carved runes (3 x 5, original) for the narrow shaft, one on each face just under the crown
MINI_RUNES = [["#.#", "###", ".#.", ".#.", "###"],
              [".#.", "#.#", ".#.", ".#.", "#.#"],
              ["##.", ".#.", ".##", ".#.", "##."],
              ["###", "#.#", "###", ".#.", ".#."]]
POLISH = [{"id": "sheen", "op": "noise", "scale": 2.2, "amount": 0.5, "octaves": 2},
          {"id": "streaks", "op": "patches", "scale": 1.6, "threshold": 0.66, "shift": 1.2}]
CRUST = [{"id": "clumps", "op": "noise", "scale": 1.1, "amount": 0.8, "octaves": 2},
         {"id": "rock", "op": "photo", "src": "assets/photos/rock_face_03", "scale": 6.0, "amount": 0.9,
          "ramps": ["meteor"]}]
SCALES = {"id": "scales", "op": "scales", "along": "z", "size": [0.75, 0.5], "gradient": 1.0, "rim": -0.9,
          "highlight": 0.8, "shadow": -1.2, "jitter": 0.15, "faces": ["left", "right", "top"]}
BELLY = {"id": "belly", "op": "scales", "shape": "square", "along": "z", "size": [0.5, 1.0], "ramp": "lilac",
         "tone": 3.6, "gap": 0.6, "highlight": 0.6, "shadow": -1.0, "gradient": 0.3, "jitter": 0.1, "faces": ["bottom"]}
BACKLINE = line("x", 0.22, tone=4.4, faces=["top"], id="backline")

# a serpent's face: on each side a glowing violet eye under a carved brow, and a crystal line at the lip
SNAKE_EYE = ["kk.", "aWk"]
SNAKE_EYE_KEY = {"k": "obsidian:1", "a": "eye:4", "W": "eye:6"}

styles = {
    # polished obsidian, an inlaid crystal line up each face, and carved runes at the top
    "shaft": paint("obsidian", 3.6, lip=1.6, layers=POLISH + [line("x", 0.18, tone=3.0, faces=["sides"])],
                   stamps=rune_stamps(MINI_RUNES, ["front", "right", "back", "left"], [0, 2], ramp_key="crying:5")),
    "obsidian": paint("obsidian", 3.6, lip=1.6, layers=POLISH),
    "carved": paint("obsidian", 4.0, lip=1.8, layers=POLISH + [
        {"id": "groove", "op": "band", "axis": "y", "from": -0.12, "to": 0.12, "ramp": "crying", "tone": 4.2,
         "faces": ["sides"]}]),
    # the grip: banded obsidian, smooth lit ridges and dark grooves (horizontal rings, no diagonals)
    "grip": paint("obsidian", 3.2, lip=1.4, layers=POLISH + [
        {"id": "rings", "op": "stripes", "axis": "y", "period": 0.75, "width": 0.35, "shift": -1.2, "faces": ["sides"]},
        {"id": "ridge", "op": "stripes", "axis": "y", "period": 0.75, "width": 0.12, "phase": 0.55, "shift": 1.3,
         "faces": ["sides"]}]),
    # meteorite: scorched crust (warm black-brown with iron lights), a smooth molten seam round the middle
    "meteor_ring": paint("meteor", 4.6, lip=1.6, layers=CRUST),
    "meteor_band": paint("meteor", 4.2, lip=1.4, layers=CRUST + [
        {"id": "seam", "op": "band", "axis": "y", "from": -0.16, "to": 0.16, "ramp": "molten", "tone": 4.6,
         "faces": ["sides"]}]),
    "meteor_chunk": paint("meteor", 4.0, lip=1.4, layers=CRUST + [
        {"id": "seam", "op": "band", "axis": [0.4, 1.0, 0.2], "from": -0.1, "to": 0.1, "ramp": "molten", "tone": 4.4,
         "faces": ["all"]}]),
    "magma_gem": paint("molten", 6.0, light=0.35, lip=1.0, shade=-1.6),
    # the cage: slender obsidian bars, a crystal line down the outside
    "cage": paint("obsidian", 3.8, lip=1.8, layers=POLISH + [line("x", 0.2, tone=4.4, faces=["top"])]),
    "crystal_gem": paint("crying", 5.6, light=0.35, lip=1.4, shade=-1.4),
    # the End crystal's frames: a glassy glowing rim, the middle of every face cut away
    "crystal_frame": paint("crying", 4.2, light=0.3, lip=1.4, shade=-0.8, rim={"light": 0, "dark": 0}, layers=[
        {"id": "facet", "op": "gradient", "axis": [0.3, 1.0, 0.2], "amount": 1.2}],
        stamps=[{"faces": ["all"], "at": "center", "art": ["_" * 12] * 12}]),
    "crystal_frame_inner": paint("crying", 3.6, light=0.3, lip=1.4, shade=-0.8, rim={"light": 0, "dark": 0}, layers=[
        {"id": "facet", "op": "gradient", "axis": [0.3, 1.0, 0.2], "amount": 1.2}],
        stamps=[{"faces": ["all"], "at": "center", "art": ["_" * 9] * 9}]),
    # the eye: a glowing crystal orb, its front a ringed iris round a simple dark slit
    "eye_gem": paint("eye", 3.4, light=0.45, lip=1.4, shade=-1.0, layers=[
        {"id": "facet", "op": "gradient", "axis": [-0.4, 1.0, 0.3], "amount": 1.4}]),
    "eye_front": paint("eye", 3.4, light=0.45, lip=1.4, shade=-1.0, layers=[
        {"id": "facet", "op": "gradient", "axis": [-0.4, 1.0, 0.3], "amount": 1.4}],
        stamps=[{"face": "front", "at": "center", "art": [
            ".bbbbbb.",
            "bccTTccb",
            "bcdTTdcb",
            "bdeTTedb",
            "bdeTTedb",
            "bcdTTdcb",
            "bccTTccb",
            ".bbbbbb."], "key": {"b": "eye:4", "c": "eye:5", "d": "eye:6", "e": "eye:7", "T": "obsidian:0"}}]),
    # the serpents: carved obsidian, clean stylised scales, a crystal line down the back, pale banded bellies
    "serpent": paint("obsidian", 3.9, lip=1.6, layers=[SCALES, BELLY, BACKLINE]),
    "serpent_head": paint("obsidian", 4.1, lip=1.7, layers=[
        {"id": "scales", "op": "scales", "along": "z", "size": [0.75, 0.5], "gradient": 0.8, "rim": -0.8,
         "highlight": 0.8, "shadow": -1.1, "jitter": 0.1, "faces": ["top"]},
        {"id": "belly", "op": "fill", "ramp": "lilac", "tone": 3.8, "faces": ["bottom"]},
        line("x", 0.14, tone=4.6, faces=["top"], id="backline"),
        {"id": "lip", "op": "band", "axis": "y", "from": -1.0, "to": -0.6, "ramp": "crying", "tone": 3.8,
         "faces": ["left", "right", "front"]}],
        stamps=[{"face": "left", "at": [3, 0], "art": SNAKE_EYE, "key": SNAKE_EYE_KEY},
                {"face": "right", "at": [0, 0], "art": [r[::-1] for r in SNAKE_EYE], "key": SNAKE_EYE_KEY}]),
    # the hood: carved scales fanning out, a glowing crystal drop inlaid at its heart, a smooth lit rim
    "serpent_hood": paint("obsidian", 3.9, lip=1.8, layers=[
        {"id": "scales", "op": "scales", "along": "y", "size": [0.6, 0.45], "gradient": 0.8, "rim": -0.8,
         "highlight": 0.7, "shadow": -1.1, "jitter": 0.1, "faces": ["front", "back"]},
        {"id": "rim", "op": "band", "axis": "y", "from": 0.75, "to": 1.0, "shift": 1.0, "faces": ["front", "back"]}],
        stamps=[{"faces": ["front", "back"], "at": "center", "offset": [0, 1], "art": [
            "..aa..", ".abba.", "abccba", "abcWba", ".abba.", "..aa.."],
            "key": {"a": "crying:2", "b": "crying:4", "c": "crying:6", "W": "crying:7"}}]),
    "serpent_snout": paint("obsidian", 4.2, lip=1.6, layers=[
        {"id": "belly", "op": "fill", "ramp": "lilac", "tone": 3.8, "faces": ["bottom"]}]),
    # the jaw: pale belly scales below, a glowing violet mouth inside (no teeth)
    "serpent_jaw": paint("lilac", 3.6, lip=1.2, layers=[
        {"id": "mouth", "op": "fill", "ramp": "crying", "tone": 3.4, "faces": ["top"]}]),
}

# ======================================================================= clips
CHAIN = lambda k: [f"snake_{k}_{j}" for j in range(4)]  # noqa: E731


def keys(part_, axis, ks, ease="ease", ch=None):
    return _keys(part_, axis, ks, ease=ease, ch=ch)


L = 6.0
idle = [spin("crystal", L, 1.0), spin("crystal_spin", L, -2.0),
        osc("crystal", None, [0, 0.2, 0], 2, 0.0, ch="position"),
        keys("eye", "y", [[0.0, 0], [1.2, 0], [1.6, 22], [2.8, 22], [3.2, -18], [4.6, -18], [5.0, 0], [6.0, 0]]),
        keys("eye", "x", [[0.0, 0], [1.2, 0], [1.6, -8], [2.8, -8], [3.2, 6], [4.6, 6], [5.0, 0], [6.0, 0]])]
for k, tall in SNAKES:
    ph = k / 6.0
    idle.append(wave(CHAIN(k), "y", 5.0 if tall else 6.0, 1, lag=0.1, growth=1.15, phase=ph))
    idle.append(wave(CHAIN(k), "x", 2.5, 2, lag=0.12, growth=1.1, phase=ph + 0.25))
    idle.append(osc(f"snake_{k}_jaw", "x", 3, 1, ph + 0.5, bias=3))

# The serpents' poses as elevations (degrees above the horizontal, out from the crown, in each serpent's own radial
# plane) of its four segments and its head. A chain's segments turn about (nearly) parallel axes, so each segment's
# local turn is the change in its elevation minus its parent's.
def _out(k):
    a = math.radians(60.0 * k + 30.0)
    return np.array([math.sin(a), 0.0, math.cos(a)])


def _angle(d, out):
    """The direction's angle in the serpent's radial plane: 0 straight out from the crown, 90 straight up, past 90
    leaning back over the crown."""
    return math.degrees(math.atan2(d[1], float(np.dot(d, out))))


def elevation(id, k=None):
    Rw, _ = R.F[id]
    k = int(id.split("_")[1]) if k is None else k
    return _angle(Rw @ np.array([0.0, 0.0, 1.0]), _out(k))


def pose_tracks(k, frames, jaw=None):
    """Keys for serpent k: `frames` is [(time, [angle_0, angle_1, angle_2, angle_3, angle_head] or None for rest)]
    (angles as `_angle`); `jaw` is [(time, degrees open)]. The segments turn about (nearly) parallel axes across the
    radial plane, so each one's local turn is the change in its angle minus its parent's, over how fast a local x turn
    swings it in the plane (measured)."""
    out = _out(k)
    ids = [f"snake_{k}_{j}" for j in range(4)] + [f"snake_{k}_head"]
    rest = [elevation(i, k) for i in ids]
    rate = []
    eps = math.radians(0.5)
    for i in ids:
        Rw, _ = R.F[i]
        d0 = Rw @ np.array([0.0, 0.0, 1.0])
        d1 = Rw @ np.array([0.0, -math.sin(eps), math.cos(eps)])
        rate.append((_angle(d1, out) - _angle(d0, out)) / 0.5)
    tracks = []
    for n, id in enumerate(ids):
        ks = []
        for t, el in frames:
            el = el or rest
            dn = el[n] - rest[n]
            dp = (el[n - 1] - rest[n - 1]) if n > 0 else 0.0
            ks.append([t, round((dn - dp) / rate[n], 3)])
        tracks.append(keys(id, "x", ks))
    if jaw:
        tracks.append(keys(f"snake_{k}_jaw", "x", [[t, v] for t, v in jaw]))
    return tracks


def rest_el(k):
    return [elevation(f"snake_{k}_{j}") for j in range(4)] + [elevation(f"snake_{k}_head")]


def reared(k):
    """Charged: the bases lean out, the necks rise straight and lean back a little, the heads lift: the crown opens."""
    r = rest_el(k)
    return [r[0] - 14, r[1] - 6, min(88, r[2] + 12), 100, 38]


def lunged(k):
    """Striking: the necks and heads thrust out and down at the world."""
    r = rest_el(k)
    return [r[0], r[1] - 8, 35, 5, -25]


def skyward(k):
    """Summoning: every serpent stretches up toward the sky."""
    return [62, 78, 88, 92, 70]


charge, strike, release = [], [], []
for k, tall in SNAKES:
    charge += pose_tracks(k, [(0.0, None), (0.35, None), (1.0, reared(k))], jaw=[(0.0, 0), (0.4, 14), (1.0, 40)])
    strike += pose_tracks(k, [(0.0, None), (0.08, reared(k)), (0.2, lunged(k)), (0.36, lunged(k)), (0.6, None)],
                          jaw=[(0.0, 0), (0.1, 30), (0.2, 45), (0.3, 0), (0.6, 0)])
    release += pose_tracks(k, [(0.0, reared(k)), (0.14, skyward(k)), (0.4, skyward(k)), (0.9, None)],
                           jaw=[(0.0, 40), (0.14, 50), (0.45, 20), (0.9, 0)])

ANIM = {"idle": {"length": L, "loop": True, "tracks": idle},
        "charge": {"length": 1.0, "loop": False, "tracks": charge},
        "strike": {"length": 0.6, "loop": False, "tracks": strike},
        "release": {"length": 0.9, "loop": False, "tracks": release}}

GLOW = ["pommel_core", "finial", "crystal_outer", "crystal_inner", "eye_orb", "eye_orb_w", "eye_orb_h"]
spec = {
    "name": "Monolith Wand",
    "description": "The Winterworks Monolith Wand: a staff carved from the Monolith. A polished obsidian shaft with "
                   "inlaid crystal lines and runes, banded with meteorite and wound by two carved serpents; a "
                   "meteorite-chunk pommel with a molten core; a crown of six sculpted obsidian serpents round a "
                   "caged, turning End crystal holding the Monolith's eye, a glowing crystal orb with a slit. "
                   "Minecraft pixel units, density 4.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 2200, "colors": 96},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 1.0, "gradient": 0.3, "ao": 0.0},
    "brush": {"length": 1.2, "width": 0.35, "rough": 0.45, "overshoot": 0.25, "flow": "long",
              "textures": {"obsidian": "crystal", "meteor": "stone", "lilac": "stone"}},
    "minecraft": {"fps": 20, "glow_parts": GLOW, "glow_ramps": ["crying", "eye", "molten"]},
    "render": {"background": "#1c1826", "hero": [-30, 14], "shadow": 0.3},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

# ======================================================================= the 32 x 32 icon
# Pixel art on the tool diagonal (the pommel bottom left, the crown top right), lit from the top left, crisp texels and
# no anti-aliasing. No black outline: an edge pixel is a darker shade of its own material. No sawtooth: smooth bands,
# the glowing crystal and its eye, the serpents' curves. Our own design, not a vanilla icon.
#   * the crown: the End crystal as a faceted gem standing on its point along the staff with the eye in it (a glowing
#     orb with a simple dark slit), two slender cage bars hugging it to a gem finial, and four serpents rearing out of
#     the cup, two to each side, heads turned out with glowing eyes;
#   * the staff: obsidian with an inlaid crystal line, two meteorite bands with molten seams, a serpent coiled round it;
#     the banded grip; the meteorite pommel with its glowing core.
# Shapes are laid out in the staff's frame (u along it toward the crown, v across it, in pixels, the crystal's centre at
# u = v = 0) and rasterised; each pixel is shaded by where it sits across its shape and lit or shaded on its edges.
import math as _m


def C(ref):
    ramp, i = ref.split(":")
    return RAMPS[ramp][int(i)]


ICON_N = 32
ICON_CENTRE = (23.5, 8.5)      # the crystal's centre in the image


def _uv(x, y):
    cx, cy = ICON_CENTRE
    dx, dy = x + 0.5 - cx, y + 0.5 - cy
    return (dx - dy) / _m.sqrt(2), (dx + dy) / _m.sqrt(2)   # u toward the top right, v toward the bottom right


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / max(1e-9, vx * vx + vy * vy)))
    qx, qy = ax + vx * t, ay + vy * t
    return _m.hypot(px - qx, py - qy), t


def _curve(pts, n=24):
    """A smooth curve through control points (Catmull-Rom), as a polyline."""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def _near(p, poly):
    best, along = 1e9, 0.0
    total = sum(_m.dist(poly[i], poly[i + 1]) for i in range(len(poly) - 1))
    run = 0.0
    for i in range(len(poly) - 1):
        d, t = _seg_dist(p, poly[i], poly[i + 1])
        L = _m.dist(poly[i], poly[i + 1])
        if d < best:
            best, along = d, (run + t * L) / max(1e-9, total)
        run += L
    return best, along


# the four crown serpents (u, v control points from the cup out and up) and the coiled one on the staff
CROWN_SNAKES = [
    [(-6.0, -2.0), (-6.6, -5.2), (-4.0, -8.2), (0.2, -8.6)],
    [(-6.0, 2.0), (-6.6, 5.2), (-4.0, 8.2), (0.2, 8.6)],
]
SNAKE_POLYS = [_curve(s) for s in CROWN_SNAKES]
COIL = [(u, 1.55 * _m.sin((u + 16.0) * 0.95)) for u in [-16.5 + 0.25 * k for k in range(31)]]


def _material(u, v):
    """What is at (u, v), front to back: (ramp, base tone, shading coordinate across the shape -1..1, glow?) or None."""
    # the serpents' heads and the crown serpents (in front of everything in the crown)
    for poly in SNAKE_POLYS:
        hx, hy = poly[-1]
        tx, ty = poly[-1][0] - poly[-4][0], poly[-1][1] - poly[-4][1]
        tl = _m.hypot(tx, ty)
        tx, ty = tx / tl, ty / tl
        a = (u - hx) * tx + (v - hy) * ty            # along the head
        b = -(u - hx) * ty + (v - hy) * tx           # across it
        if ((a - 0.4) / 2.3) ** 2 + (b / 1.5) ** 2 <= 1.0:
            if abs(a - 0.9) < 0.6 and abs(b) < 0.6:
                return ("eye", 6, 0.0, True)                  # its glowing eye
            if a > 1.9:
                return ("crying", 3.6, 0.0, True)             # the crystal inlay at its brow
            return ("obsidian", 6.0, b / 1.5 * (1 if hy < 0 else -1), False)
        d, t = _near((u, v), poly)
        w = 1.15 - 0.25 * t
        if d <= w:
            if d <= 0.3 and 0.25 < t < 0.9:
                return ("crying", 3.4, 0.0, True)             # the crystal line down its back
            return ("obsidian", 5.4, 0.0, False)
    # the finial gem and the cage bars
    if abs(u - 8.4) / 1.5 + abs(v) / 1.2 <= 1.0:
        return ("crying", 5.5, v / 1.2, True)
    for s in (-1, 1):
        f = 4.6 * _m.sqrt(max(0.0, 1 - ((u - 0.6) / 7.4) ** 2))
        if -5.6 <= u <= 7.6 and abs(v - s * f) <= 0.55:
            return ("obsidian", 4.8, 0.0, False)
    # the crystal: a faceted gem on its point, the eye in it
    if abs(u) / 6.4 + abs(v) / 4.2 <= 1.0:
        r = _m.hypot(u * 0.85, v)
        if abs(u + v) / _m.sqrt(2) <= 0.5 and abs(v - u) / _m.sqrt(2) <= 1.8:
            return ("obsidian", 0.4, 0.0, False)          # the slit, upright
        if r <= 2.4:
            return ("eye", 6.4 - r * 1.1, 0.0, True)      # the orb
        facet = (1 if u > 0 else 0) + (2 if v > 0 else 0)
        tone = {0: 5.8, 1: 4.6, 2: 3.9, 3: 3.0}[facet]
        if abs(u) / 6.4 + abs(v) / 4.2 > 0.8:
            tone -= 0.8
        return ("crying", tone, 0.0, True)
    # the cup: carved obsidian, then the meteorite rim with its molten seam
    if -7.6 <= u <= -5.6 and abs(v) <= 2.9 - (u + 7.6) * -0.2:
        if abs(u + 6.6) <= 0.35:
            return ("molten", 4.6, 0.0, True)
        return ("meteor", 5.6, v / 2.9, False)
    if -9.2 <= u <= -7.6 and abs(v) <= 1.6:
        return ("obsidian", 4.6, v / 1.6, False)
    # the coiled serpent, crossing in front of the staff where it rises
    d, t = _near((u, v), COIL)
    if d <= 0.62:
        k = int((u + 16.5) / 3.3)
        return ("obsidian", 5.4 if k % 2 == 0 else 2.8, 0.0, False)
    # the meteorite bands, the grip, the pommel
    for bu in (-11.8, -15.8):
        if abs(u - bu) <= 0.75 and abs(v) <= 1.55:
            if abs(u - bu) <= 0.25:
                return ("molten", 4.4, 0.0, True)
            return ("meteor", 5.4, v / 1.55, False)
    if -24.0 <= u <= -17.2 and abs(v) <= 1.25:
        if abs(u + 17.6) <= 0.4 or abs(u + 23.6) <= 0.4:
            return ("meteor", 5.6, v / 1.25, False)
        return ("obsidian", 5.0 if int(u * 1.6) % 2 == 0 else 3.6, v / 1.25, False)
    if _m.hypot(u + 26.4, v * 1.15) <= 2.8 or _m.hypot(u + 25.2, v - 1.0) <= 1.9:
        if _m.hypot(u + 28.4, v) <= 0.9:
            return ("molten", 5.8, 0.0, True)
        if abs((u + 26.4) * 0.6 - v * 0.8) <= 0.35:
            return ("molten", 4.2, 0.0, True)
        return ("meteor", 5.0, v / 2.8, False)
    # the staff: obsidian with an inlaid crystal line
    if -17.2 <= u <= -9.2 and abs(v) <= 1.05:
        if abs(v - 0.1) <= 0.3 and int(u) % 3 != 0:
            return ("crying", 4.0, 0.0, True)
        return ("obsidian", 4.6, v / 1.05, False)
    return None


def icon_image():
    from PIL import Image
    N = ICON_N
    mat = [[_material(*_uv(x, y)) for x in range(N)] for y in range(N)]
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    for y in range(N):
        for x in range(N):
            m = mat[y][x]
            if m is None:
                continue
            ramp, tone, across, glow = m
            if not glow:
                tone -= 1.4 * across                      # lit on the side toward the top left
                up = mat[y - 1][x] if y > 0 else None
                left = mat[y][x - 1] if x > 0 else None
                down = mat[y + 1][x] if y < N - 1 else None
                right = mat[y][x + 1] if x < N - 1 else None
                if up is None or left is None or (up and up[0] != ramp) or (left and left[0] != ramp):
                    tone += 1.2                           # a lit lip on the top-left edges
                if down is None or right is None:
                    tone -= 1.6                           # and its own darker shade on the far edges
            ramp_l = RAMPS[ramp]
            c = ramp_l[max(0, min(len(ramp_l) - 1, int(round(tone))))]
            im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return im


def save_icon(preview=None):
    im = icon_image()
    path = os.path.join(weapon_icons.ITEM_DIR, "monolith_wand_icon.png")
    if not weapon_icons.owned_by_icons32("monolith_wand_icon"):   # the 32 x 32 icon is winterworks_icons32.py's
        os.makedirs(weapon_icons.ITEM_DIR, exist_ok=True)
        im.save(path)
        print(path)
    if preview:
        from PIL import Image
        os.makedirs(preview, exist_ok=True)
        sheet = Image.new("RGBA", (288 + 288, 288), (40, 40, 48, 255))
        sheet.alpha_composite(im.resize((256, 256), Image.NEAREST), (16, 16))
        slot = Image.new("RGBA", (272, 288), (139, 139, 139, 255))   # the vanilla slot grey
        slot.alpha_composite(im.resize((256, 256), Image.NEAREST), (8, 16))
        sheet.alpha_composite(slot, (288, 0))
        sheet.save(os.path.join(preview, "monolith_wand_icon_x8.png"))
    return path


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "monolith_wand.json"))
    ap.add_argument("--preview", default=None)
    a = ap.parse_args()
    dump(spec, a.out)
    save_icon(preview=a.preview)
