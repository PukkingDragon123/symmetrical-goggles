"""Builds examples/eagle.json and examples/eagle_chick.json: the Winterworks eagle (Feathers & Flight;
mods/winterworks/docs/feathers/EAGLES.md).

    python examples/src/eagle.py            # writes both specs

An original bald-eagle-like raptor in blocky Minecraft style, made to read as a real bird of prey: a deep, barrel
chest and a short, thick neck under a flat crown, a heavy brow ridge shading deep-set pale yellow eyes (the fierce
look), and a big, deep, hooked bright yellow bill (cere and all) with a lower mandible that opens to scream. Long,
broad wings built as layered planes: the arm (humerus and forearm) as a covert plate, a row of secondaries hanging from
its trailing edge, and six separate primaries fanned from the hand, each emarginated so the wing tip opens into
"fingers" when it soars. A white fan of tail feathers that spreads to steer. Feathered "trousers" over bare yellow
shanks and scaled yellow toes, four dark slate talons per foot.

Plumage colours: a white head and neck whose pointed hackles fall over the shoulders, a white tail fan and tail
coverts, a dark chocolate-brown body and wings, near-black flight feathers with faint grey bars. Light from the
top-left.

The rest pose is the bird in flight (body level, wings spread, legs down): every clip keys from it. Perched clips add
PERCH (body tipped up 35 degrees, wings folded along the flanks with the hand crossing over the tail, secondaries
tucked, legs under it).

The chick is a separate model: a fluffy downy eaglet, white down in soft tufts, a big head with a dark hooked beak and
a yellow gape, dark eyes, stubby wing buds and big yellow feet.

Units are Minecraft pixels (16 per block), density 2 (two texels per pixel). Faces +Z, ground at y = 0, "left" is +X.
Exported into the mod with a fixed hash seed:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/eagle.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/eagle
    PYTHONHASHSEED=0 python -m lowpix mc export examples/eagle_chick.json (same options) -o out/eagle_chick

Contract (eagle.EagleEntity / client.eagle.EagleModel): bones body (root), torso, neck, head, jaw, eye_l/r (squashed
to blink), wing_l/r, arm_l/r, sec_l/r, hand_l/r, prim_{l,r}0..5, tail, tail_c, tail_l/r, thigh_l/r, shank_l/r,
foot_l/r. A locator `grip` (bone) between the feet, where a carried item is drawn.
Clips (adult): idle (perched, 6 s), preen (3 s), walk (1 s), flap (0.7 s), soar (4 s), stoop (1 s), strike (0.7 s),
carry (0.8 s), sit (in the nest, 4 s), perch_arm (on the glove, 4 s), screech (1.2 s), feed (1.6 s).
Clips (chick): idle (3 s), cry (1 s), walk (0.8 s), eat (1 s), sleep (4 s).
"""
import math
import os
import random
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, add, euler, osc, r, rot_matrix, sc  # noqa: E402
from end_kit import finish, mirror_art  # noqa: E402

DENSITY = 2
SIDES = ((1, "l"), (-1, "r"))

RAMPS = {
    # dark chocolate body plumage: warm lights, cool deep shadows
    "brown": ["#140c0d", "#21130f", "#2f1b13", "#3e2418", "#4f2f1d", "#623b23", "#774a2a", "#8c5a32", "#a26d3e"],
    # the white head, neck, hackles and tail: cool lilac-grey shadows, warm cream lights
    "white": ["#45414b", "#5d5965", "#78747f", "#94909a", "#afacb4", "#c8c5cb", "#dcd9da", "#ebe8e3", "#f7f5ee"],
    # flight feathers: near-black brown, a little cool
    "quill": ["#0e0b0e", "#171316", "#211b1f", "#2d2529", "#3a3035", "#493d42", "#5a4d52", "#6e6065"],
    # the faint grey bars on flight and tail feathers
    "bar": ["#29282e", "#38373f", "#4a4952", "#5e5d67", "#74737d", "#8c8b94"],
    # the bill: bright yellow, warming to orange-yellow in its shadows and at the hook
    "bill": ["#6a3606", "#8e4f08", "#b16c0c", "#cd8a12", "#e3a81e", "#f1c234", "#f9d95c", "#fdec98"],
    # cere, gape, shanks and toes
    "yellow": ["#5a3a07", "#7d540a", "#a2700e", "#c38e15", "#dcab26", "#ecc546", "#f6dc7c", "#fcefb5"],
    # talons: slate
    "talon": ["#121217", "#1d1d24", "#2a2a33", "#393943", "#4b4b56", "#60606b", "#787883"],
    # the iris: pale straw yellow
    "eye": ["#4b3b12", "#6c5819", "#8f7a25", "#b39d3b", "#d2bf5c", "#e8d985", "#f5ecb6"],
    "ink": ["#0b0708", "#1a1112", "#f4e6c8"],
    # the chick's down: white with cool lilac-grey shadows
    "down": ["#5d5a66", "#76737f", "#8f8c98", "#a9a7b1", "#c3c1c9", "#d9d8de", "#ebeaef", "#f8f8fa"],
    # the chick's bare skin (beak base, gape) and beak
    "chickbill": ["#17161b", "#25232a", "#36343c", "#4a4851", "#615f68", "#7a7881"],
}
LIGHT = {"dir": [-0.45, 1.0, 0.6], "strength": 0.5, "gradient": 0.3, "ao": 0.5, "ao_height": 4.0}
LDIR = np.array(LIGHT["dir"], float) / np.linalg.norm(LIGHT["dir"])
FLAT = {"light": 0, "dark": 0}


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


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


def clampt(ramp, t):
    return max(0, min(len(RAMPS[ramp]) - 1, int(round(t))))


# ======================================================================= card art
ALPHA = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def grid_card(grid):
    """grid: rows of (ramp, tone) or None -> (art rows, art_key)."""
    keymap, art = {}, []
    for row in grid:
        s = ""
        for c in row:
            if c is None:
                s += "."
                continue
            ref = f"{c[0]}:{clampt(c[0], c[1])}"
            if ref not in keymap:
                keymap[ref] = ALPHA[len(keymap)]
            s += keymap[ref]
        art.append(s)
    return art, {v: k for k, v in keymap.items()}


def mirror_card(ak):
    return mirror_art(ak[0]), ak[1]


def flip_card(ak):
    return list(reversed(ak[0])), ak[1]


def primary_art(L, seed, W=4, emarg=0.45, tone=3):
    """One primary flight feather lying flat (card plane xz, left wing): column 0 is its root at the hand, the last
    column its tip; the top rows are the inner (trailing) vane, the bottom row the narrow outer (leading) vane. The
    outer `emarg` of the feather is emarginated (the inner vane steps in), so a spread hand opens into fingers. Near-black
    quill brown with faint grey bars on the inner vane near the root, a lit leading edge, a paler shaft."""
    rng = random.Random(seed)
    g = [[None] * L for _ in range(W)]
    cut = int(round(L * (1 - emarg)))
    for x in range(L):
        u = (x + 0.5) / L
        top = 0 if x < cut else 1                     # the inner vane narrows past the notch
        bottom = W - 1
        if x >= L - 2:                                 # the rounded tip
            top = max(top, 1) if x == L - 2 else 2
            bottom = W - 1 if x == L - 2 else W - 2
        for y in range(top, bottom + 1):
            t = tone + (0 if u < 0.7 else -1)
            ramp = "quill"
            if y == W - 1:
                t += 1                                 # the lit leading edge (outer vane)
            if y == W - 2 and x < L - 3:
                t += 1 if u < 0.5 else 0               # the pale shaft near the root
            if y <= 1 and u < 0.45 and (x + seed) % 6 in (0, 1, 2):
                ramp, t = "bar", 0                     # faint grey bars on the inner vane
            if y == top and x < cut:
                t -= 1                                 # shaded trailing edge
            g[y][x] = (ramp, t)
    return grid_card(g)


def row_art(w, h, seed, tone=3, fw=(4, 4, 5), bars=3, bar_from=0.25, tip_dark=True, ramp="quill",
            bar_ramp="bar", bar_tone=0, lit=1, uneven=1):
    """A row of overlapping flight (or tail) feathers lying flat (card plane xz): the bottom rows are their roots, the
    top row their rounded tips. Each feather is lit on its left edge, shaded on its right, with a darker shaft; `bars`
    faint grey bars cross the lower part; the tips are dark (`tip_dark`). Lengths vary by at most `uneven` texel
    from feather to feather (a soft, rounded trailing edge, never a saw)."""
    rng = random.Random(seed)
    g = [[None] * w for _ in range(h)]
    x = 0
    prevL = h
    while x < w:
        f = rng.choice(fw)
        L = max(2, min(h, prevL + rng.choice((-uneven, 0, 0, uneven)) if prevL < h else h - rng.randint(0, uneven)))
        prevL = L
        for i in range(f):
            cx = x + i
            if cx >= w:
                break
            edge_l, edge_r = i == 0, i == f - 1
            Li = L - (1 if (edge_l or edge_r) and f > 2 else 0)
            for j in range(Li):
                y = h - 1 - j                          # j = 0 at the root (bottom row)
                u = (j + 0.5) / L
                t = tone
                rr = ramp
                if edge_l:
                    t += lit
                elif edge_r:
                    t -= 1
                if i == f // 2 and u < 0.8:
                    t -= 1                             # the shaft
                if bars and bar_from < u < 0.85:
                    k = int((u - bar_from) / ((0.85 - bar_from) / (2 * bars)))
                    if k % 2 == 1:
                        rr, t = bar_ramp, bar_tone + (1 if edge_l else 0)
                if tip_dark and j >= Li - 2:
                    rr, t = ramp, tone - 1 + (1 if edge_l else 0)
                if j == 0:
                    t -= 1                             # tucked under the edge it grows from
                g[y][cx] = (rr, t)
        x += f - 1 if f > 3 else f
    return grid_card(g)


def tuft_art(w, h, seed, ramp="brown", tone=4, sweep=0.0, fill=0.92):
    """Shaggy feathers hanging from the top row (trousers, the chick's down): 1-2 texel strands of random length,
    darker roots, lit tips."""
    rng = random.Random(seed)
    g = [[None] * w for _ in range(h)]
    for i in range(w):
        if rng.random() > fill:
            continue
        L = max(2, int(round(h * rng.uniform(0.5, 1.0))))
        t0 = tone + rng.choice((-1, 0, 0, 1))
        for j in range(L):
            t = t0 - (1 if j < L * 0.3 else 0) + (1 if j >= L - 1 else 0)
            x = int(round(i + sweep * j))
            if 0 <= x < w:
                g[j][x] = (ramp, t)
    return grid_card(g)


def hackle_art(w, h, seed, ramp="white", tone=6):
    """Lanceolate white hackles hanging from the nape (image top = their roots): narrow pointed feathers of uneven
    length, overlapping, each with a lit left edge and a darker shaft. Their points fall over the brown shoulders."""
    rng = random.Random(seed)
    g = [[None] * w for _ in range(h)]
    x = 0
    while x < w:
        f = rng.choice((3, 3, 4))
        L = int(round(h * rng.uniform(0.6, 1.0)))
        t0 = tone + rng.choice((-1, 0, 0, 1))
        for j in range(L):
            u = j / max(L - 1, 1)
            half = f / 2 * (1.0 if u < 0.55 else max(0.35, 1.0 - (u - 0.55) / 0.45 * 0.75))
            cx = x + f / 2
            for i in range(int(math.floor(cx - half)), int(math.ceil(cx + half))):
                if not 0 <= i < w:
                    continue
                dx = i + 0.5 - cx
                t = t0 + (1 if dx < -half + 1 else (-1 if dx > half - 1 else 0)) - (1 if j < 1 else 0)
                if abs(dx) < 0.5 and j < L - 1:
                    t -= 1
                g[j][i] = (ramp, t)
        x += f - 1
    return grid_card(g)


EYE_ART = [".KK.", "kAak", "kapk", ".kk."]          # the darker top row: the shadow under the brow
EYE_KEY = {"K": "white:1", "k": "white:2", "A": "ink:2", "a": "eye:5", "p": "ink:0"}


# ======================================================================= plumage painted texel by texel
# Every face of a plumage box is generated as pixel art: rows of overlapping contour feathers laid in the direction
# the plumage flows (back over the body, down the legs, back along the wing coverts). Each feather has a lit fringe at
# its rounded tip, a darker shaft, a random tone of its own, and the shadowed root of the next row under its tip.
# Colour zones are decided per feather, so their borders follow the feathers' scalloped edges. Light is painted in
# per face (tops lit, undersides dark, the far side a shade down).
BOX_FACES = {
    "front": [(-1, 1, 1), (1, 1, 1), (1, -1, 1), (-1, -1, 1)],
    "back": [(1, 1, -1), (-1, 1, -1), (-1, -1, -1), (1, -1, -1)],
    "right": [(1, 1, 1), (1, 1, -1), (1, -1, -1), (1, -1, 1)],
    "left": [(-1, 1, -1), (-1, 1, 1), (-1, -1, 1), (-1, -1, -1)],
    "top": [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)],
    "bottom": [(-1, -1, 1), (1, -1, 1), (1, -1, -1), (-1, -1, -1)],
}
NORMALS = {"front": (0, 0, 1), "back": (0, 0, -1), "right": (1, 0, 0), "left": (-1, 0, 0), "top": (0, 1, 0),
           "bottom": (0, -1, 0)}
BACK = (0, -0.35, -1.0)


MAT = {
    # zones: (ramp, tone, test(world point, part-local point, half size)) in order; else the base
    "body": dict(ramp="brown", tone=4, cell=(5, 4), flow=BACK,
                 zones=[("brown", 3, lambda w, l, h: l[1] > h[1] - 1.5)]),
    "breast": dict(ramp="brown", tone=4, cell=(4, 3), flow=(0, -1.0, -0.4)),
    "mantle": dict(ramp="brown", tone=3, cell=(5, 3), flow=BACK,
                   zones=[("white", 5, lambda w, l, h: l[2] > h[2] - 1.0 and abs(l[0]) < 2.0)]),
    "rump": dict(ramp="brown", tone=3, cell=(5, 3), flow=BACK),
    "vent": dict(ramp="white", tone=5, cell=(4, 3), flow=BACK,
                 zones=[("brown", 3, lambda w, l, h: l[2] > h[2] - 1.0)]),
    "belly": dict(ramp="brown", tone=3, cell=(5, 3), flow=BACK),
    "neck": dict(ramp="white", tone=6, cell=(4, 3), flow=(0, -0.6, -1.0),
                 zones=[("white", 5, lambda w, l, h: l[1] < -h[1] + 1.5)]),
    "head": dict(ramp="white", tone=6, cell=(3, 2), flow=(0, -0.25, -1.0), fringe=True,
                 zones=[("white", 5, lambda w, l, h: l[1] < -h[1] + 1.25),
                        ("white", 7, lambda w, l, h: l[1] > h[1] - 0.6 and l[2] < h[2] - 1.0)]),
    "brow": dict(ramp="white", tone=6, cell=(3, 2), flow=(0, 0, -1.0),
                 zones=[("white", 4, lambda w, l, h: l[1] < -h[1] + 0.3),
                        ("white", 7, lambda w, l, h: l[1] > h[1] - 0.3 and l[2] < h[2] - 1.0)]),
    "thigh": dict(ramp="brown", tone=3, cell=(4, 3), flow=(0, -1.0, 0),
                  zones=[("brown", 4, lambda w, l, h: l[1] > h[1] - 1.0)]),
    "coverts": dict(ramp="brown", tone=4, cell=(4, 3), flow=(0, 0, -1.0), both=True, fringe=True,
                    zones=[("brown", 5, lambda w, l, h: l[2] > h[2] - 0.75),
                           ("brown", 3, lambda w, l, h: l[2] < -h[2] + 1.0)]),
    "hand_cov": dict(ramp="quill", tone=4, cell=(4, 3), flow=(0.4, 0, -1.0), both=True,
                     zones=[("brown", 4, lambda w, l, h: l[2] > h[2] - 1.0)]),
    "tail_cov": dict(ramp="white", tone=6, cell=(4, 3), flow=(0, 0, -1.0),
                     zones=[("brown", 3, lambda w, l, h: l[2] > h[2] - 0.75)]),
}


def plumage_face(pid, mat, face):
    m = MAT[mat]
    size, off, Rw, at = BOXINFO[pid]
    half = np.array(size, float) / 2
    C = [off + np.array(c) * half for c in BOX_FACES[face]]
    Wf = int(round(np.linalg.norm(C[1] - C[0]) * DENSITY))
    Hf = int(round(np.linalg.norm(C[3] - C[0]) * DENSITY))
    nl = np.array(NORMALS[face], float)
    nw = Rw @ nl
    rng = random.Random(_seed(pid, face))
    if m.get("both") and face in ("top", "bottom"):
        lit = 1                                         # wing plates: both faces are seen lit (spread / folded)
    else:
        ldot = float(nw @ LDIR)
        lit = 1 if nw[1] > 0.6 else -2 if nw[1] < -0.6 else (0 if ldot > -0.05 else -1)
    fl_ = Rw.T @ unit(m["flow"])
    fa = fl_ - (fl_ @ nl) * nl
    if np.linalg.norm(fa) < 0.25:
        fa = Rw.T @ np.array([0, -1.0, 0])
        fa = fa - (fa @ nl) * nl
        if np.linalg.norm(fa) < 0.25:
            fa = np.array([0, 0, -1.0]) - nl[2] * nl
    fa = unit(fa)
    fb = np.cross(nl, fa)
    cw, ch = m["cell"]
    g = [[None] * Wf for _ in range(Hf)]
    tones = {}
    for j in range(Hf):
        for i in range(Wf):
            pl = C[0] + (C[1] - C[0]) * (i + 0.5) / Wf + (C[3] - C[0]) * (j + 0.5) / Hf
            pw = at + Rw @ pl
            a, b = float(pl @ fa) * DENSITY, float(pl @ fb) * DENSITY
            ramp, tone = m["ramp"], m["tone"]
            row = math.floor(a / ch)
            shift = (row % 2) * cw / 2
            col = math.floor((b + shift) / cw)
            ca = a / ch - row
            cb = (b + shift) / cw - col - 0.5
            tipline = 1.0 - 0.7 * (2 * cb) ** 2
            under = ca > tipline
            if under:
                row += 1
                shift = (row % 2) * cw / 2
                col = math.floor((b + shift) / cw)
            key = (row, col)
            if key not in tones:
                tones[key] = rng.choice((-1, 1)) if rng.random() < 0.1 else 0
            cc = pl - fa * ((ca - (1 if under else 0) - 0.5) * ch / DENSITY) - fb * (cb * cw / DENSITY)
            for zr, zt, test in m.get("zones", ()):
                if test(at + Rw @ cc, cc - off, half):
                    ramp, tone = zr, zt
                    break
            tone += tones[key]
            if under and (ca - tipline) * ch < 1.0:
                tone -= 1                                # the shadow under each tip
            elif not under and m.get("fringe") and (tipline - ca) * ch < 1.0 and lit >= 0:
                tone += 1                                # the lit fringe of the tip
            elif not under and ch >= 3 and abs(cb) * cw < 0.5 and 0.3 < ca < tipline - 0.3:
                tone -= 1                                # the shaft
            nz = soft_noise(pw, 3.0, _seed(mat))
            tone += 1 if nz > 0.82 else -1 if nz < -0.82 else 0
            tone += lit
            g[j][i] = (ramp, clampt(ramp, tone))
    return g


def art_stamp(face, grid):
    keys_, art = {}, []
    for row in grid:
        s = ""
        for ramp, tone in row:
            ref = f"{ramp}:{tone}"
            if ref not in keys_:
                keys_[ref] = ALPHA[len(keys_)]
            s += keys_[ref]
        art.append(s)
    return {"face": face, "at": "top-left", "art": art, "key": {v: k for k, v in keys_.items()}}


# ======================================================================= the rig
R = None
BOXINFO = {}


def box(id, parent, size, style, **kw):
    d = R.part(id, parent, size, style, **kw)
    BOXINFO[id] = (list(size), np.array(d.get("offset", (0, 0, 0)), float), *R.F[id])
    return d


def card(id, parent, plane, ak, style="card", **kw):
    art, key = ak
    d = R.card(id, parent, art, style, plane=plane, **kw)
    d["paint"] = {"art_key": key}
    return d


def M(v, s):
    return (v[0] * s, v[1], v[2])


def MR(rot, s):
    return (rot[0], rot[1] * s, rot[2] * s)


PRIM_LEN = (11.0, 11.5, 11.5, 11.0, 10.0, 9.0)    # outer (leading) to inner primaries, px
PRIM_FAN = (-4.0, 4.0, 12.0, 20.0, 28.0, 36.0)    # their spread angles (+y sweeps a +X feather back)
PRIM_W = 5                                       # texels
TAIL_FAN = 14.0
ARM = 9.0                                        # shoulder to wrist, px
CHORD = 4.5                                      # covert plate chord
SEC = (9.5, 6.5)                                 # secondaries card: span x chord, px


def build_adult():
    global R
    R = Rig(DENSITY, bone_style="card")
    BOXINFO.clear()
    P0 = np.array([0.0, 9.0, 0.0])
    R.bone("body", None, at=P0)
    box("torso", "body", [7, 6.5, 9], "plume_body", at=P0)
    box("breast", "torso", [6, 5, 3], "plume_breast", centre=P0 + (0, -0.75, 4.75))
    box("mantle", "torso", [7.5, 1.5, 5.5], "plume_mantle", centre=P0 + (0, 3.0, 1.25))
    box("rump", "torso", [5.5, 4.5, 3.5], "plume_rump", centre=P0 + (0, 0.5, -5.5))
    box("vent", "torso", [4.5, 2, 3], "plume_vent", centre=P0 + (0, -1.25, -6.25))
    box("belly", "torso", [6, 1, 6.5], "plume_belly", centre=P0 + (0, -3.5, -0.25))

    # ------------------------------------------------------------------- neck and head
    NECK_AT = P0 + np.array([0, 1.25, 4.0])
    box("neck", "torso", [5, 4.5, 4.5], "plume_neck", at=NECK_AT, offset=(0, 0.25, 1.5))
    HEAD_AT = NECK_AT + np.array([0, 0.75, 3.25])
    box("head", "neck", [5, 4.5, 5], "plume_head", at=HEAD_AT, offset=(0, 0.75, 1.75))
    # the heavy brow ridge over the eyes: the fierce look
    box("brow", "head", [5.5, 1, 2.5], "plume_brow", rel=(0, 2.0, 3.0))
    # the bill: a yellow cere, a deep, narrow upper mandible sloping down to a hook that curls over the lower one
    box("cere", "head", [2.5, 1.5, 1], "cere", rel=(0, 1.75, 4.25), offset=(0, -0.5, 0.5))
    box("beak", "head", [2, 2.5, 1.5], "beak", rel=(0, 1.75, 4.25), offset=(0, -1.25, 0.75))
    box("beak_mid", "beak", [1.5, 2, 1.5], "beak", rel=(0, 0, 1.5), offset=(0, -1.0, 0.5), rot=(24, 0, 0))
    box("beak_hook", "beak_mid", [1, 1.5, 1], "beak_tip", rel=(0, -0.25, 1.25), offset=(0, -0.75, 0), rot=(40, 0, 0))
    box("jaw", "head", [1.5, 0.5, 2], "beak_low", rel=(0, -0.5, 4.25), offset=(0, -0.25, 1.0), rot=(4, 0, 0))
    for s, n in SIDES:
        box(f"gape_{n}", "head", [0.5, 0.5, 1], "cere", rel=(s * 0.9, -0.4, 4.5))
        card(f"eye_{n}", "head", "yz", (EYE_ART, EYE_KEY), style="card", rel=(s * 2.54, 0.75, 2.6))
    card("hackles", "head", "xy", hackle_art(10, 7, 5), rel=(0, 2.4, -0.78), offset=(0, -1.75, 0), rot=(-18, 0, 0))
    card("hackles_low", "neck", "xy", hackle_art(10, 6, 9), rel=(0, 2.4, -0.80), offset=(0, -1.5, 0), rot=(-8, 0, 0))

    # ------------------------------------------------------------------- tail: a banded fan
    TAIL_AT = P0 + np.array([0, 1.0, -7.0])
    R.bone("tail", "torso", at=TAIL_AT)
    box("tail_cov", "tail", [4.5, 1, 3], "plume_tail_cov", rel=(0, 0.15, -0.5))
    tl, th = 10, 16                                  # 5 x 8 px
    card("tail_c", "tail", "xz", row_art(tl, th, 71, tone=6, fw=(3, 4, 4), bars=0, tip_dark=False, ramp="white",
                                         uneven=0),
         rel=(0, -0.05, 0.5), offset=(0, 0, -th / 4))
    for s, n in SIDES:
        ak = row_art(tl, th, 73 + (s < 0), tone=6, fw=(3, 4), bars=0, tip_dark=False, ramp="white", uneven=0)
        card(f"tail_{n}", "tail", "xz", ak if s > 0 else mirror_card(ak), rel=(s * 0.6, -0.15, 0.6),
             rot=(0, s * TAIL_FAN, 0), offset=(0, 0, -th / 4))

    # ------------------------------------------------------------------- wings, spread (the rest pose)
    for s, n in SIDES:
        SH = P0 + np.array([s * 3.5, 2.5, 2.25])
        R.bone(f"wing_{n}", "torso", at=SH)
        box(f"arm_{n}", f"wing_{n}", [ARM, 1, CHORD], "plume_coverts", rel=(0, 0, 0), offset=(s * ARM / 2, 0, -1.0))
        # the greater coverts' edge and the secondaries hang from the plate's trailing edge
        ak = row_art(int(SEC[0] * DENSITY), int(SEC[1] * DENSITY), 21 + (s < 0), tone=3, fw=(4, 5, 5), bars=3)
        card(f"sec_{n}", f"arm_{n}", "xz", ak if s > 0 else mirror_card(ak), rel=(s * 0.25, -0.3, -2.5),
             offset=(s * SEC[0] / 2, 0, -SEC[1] / 2))
        R.bone(f"hand_{n}", f"arm_{n}", rel=(s * ARM, 0, 0))
        box(f"hcov_{n}", f"hand_{n}", [4.5, 1, 3.5], "plume_hand_cov", rel=(0, 0.05, 0), offset=(s * 2.0, 0, -0.75))
        card(f"alula_{n}", f"hand_{n}", "xz", mirror_card(row_art(6, 3, 31, tone=4, fw=(3,), bars=0)) if s < 0
             else row_art(6, 3, 31, tone=4, fw=(3,), bars=0), rel=(s * 0.25, 0.3, 0.75), rot=(0, s * -20, 0),
             offset=(s * 1.5, 0, 0))
        for k, (L, a) in enumerate(zip(PRIM_LEN, PRIM_FAN)):
            ak = primary_art(int(L * DENSITY), 40 + k, W=PRIM_W, emarg=0.4 if k < 4 else 0.0)
            ak = (list(reversed(ak[0])), ak[1])        # xz image-top is -Z: put the leading vane at +Z
            card(f"prim_{n}{k}", f"hand_{n}", "xz", ak if s > 0 else mirror_card(ak),
                 rel=(s * (0.75 + 0.3 * k), -0.07 * k - 0.1, 0.4 - 0.7 * k), rot=(0, s * a, 0),
                 offset=(s * (L / 2 - 0.75), 0, 0))

    # ------------------------------------------------------------------- legs: feathered trousers, scaled toes
    for s, n in SIDES:
        HIP = P0 + np.array([s * 1.75, -2.5, 0.25])
        box(f"thigh_{n}", "torso", [3, 4, 3.5], "plume_thigh", at=HIP, offset=(0, -1.75, 0))
        card(f"trouser_{n}", f"thigh_{n}", "yz", tuft_art(7, 4, 61 + (s < 0), tone=3), rel=(s * 1.52, -3.25, 0),
             offset=(0, -1.0, 0))
        card(f"trouser_f_{n}", f"thigh_{n}", "xy", tuft_art(6, 4, 63 + (s < 0), tone=3), rel=(0, -3.3, 1.77),
             offset=(0, -1.0, 0))
        KNEE = HIP + np.array([0, -3.5, 0.25])
        box(f"shank_{n}", f"thigh_{n}", [1.5, 3, 1.5], "shank", at=KNEE, offset=(0, -1.25, 0))
        ANKLE = KNEE + np.array([0, -3.0, 0])
        R.bone(f"foot_{n}", f"shank_{n}", at=ANKLE)
        for k, ya in enumerate((-24.0, 0.0, 24.0)):
            tid = f"toe_{n}{k}"
            box(tid, f"foot_{n}", [1, 1, 2.5], "toe", rel=(s * (k - 1) * 0.3, -0.5, 0.25), rot=MR((0, ya, 0), s),
                offset=(0, 0, 1.0))
            box(f"talon_{n}{k}", tid, [0.5, 1.5, 1], "talon", rel=(0, -0.25, 2.25), offset=(0, -0.5, 0.25), rot=(35, 0, 0))
        box(f"hallux_{n}", f"foot_{n}", [1, 1, 2], "toe", rel=(0, -0.5, -0.25), offset=(0, 0, -0.75))
        box(f"talon_{n}3", f"hallux_{n}", [0.5, 1.5, 1], "talon", rel=(0, -0.25, -1.75), offset=(0, -0.5, -0.25),
            rot=(-35, 0, 0))
    R.bone("grip", "torso", at=P0 + np.array([0, -9.5, 0.5]))
    return R


def paint_plumage():
    for p in R.P:
        st = p.get("style", "")
        if p["shape"] == "box" and st.startswith("plume_"):
            mat = st[len("plume_"):]
            p["paint"] = {"stamps": [art_stamp(f, plumage_face(p["id"], mat, f)) for f in BOX_FACES]}


NOISE = {"id": "noise", "op": "noise", "scale": 1.2, "amount": 0.5}
RIM = {"light": 1, "dark": 1, "light_shift": 1, "dark_shift": -1}


def styles():
    st = {f"plume_{k}": {"ramp": v["ramp"], "tone": v["tone"], "light": 0, "rim": FLAT} for k, v in MAT.items()}
    st.update({
        "card": {"ramp": "brown", "tone": 4, "light": 0, "rim": FLAT},
        "cere": {"ramp": "yellow", "tone": 4.6, "light": 0.6, "rim": RIM, "layers": [dict(NOISE, amount=0.3)]},
        "beak": {"ramp": "bill", "tone": 4.8, "light": 0.6, "rim": RIM,
                 "layers": [dict(NOISE, amount=0.3),
                            {"id": "tip", "op": "gradient", "axis": "z", "from": -1.0, "to": 1.0, "shift": -0.8}]},
        "beak_tip": {"ramp": "bill", "tone": 3.6, "light": 0.5, "rim": RIM},
        "beak_low": {"ramp": "bill", "tone": 3.8, "light": 0.5, "rim": RIM,
                     "layers": [{"id": "tip", "op": "gradient", "axis": "z", "from": -1.0, "to": 1.0, "shift": -0.8}]},
        "shank": {"ramp": "yellow", "tone": 4.2, "light": 0.6, "rim": RIM,
                  "layers": [{"id": "scutes", "op": "stripes", "axis": "y", "period": 1.0, "width": 0.5, "shift": -0.7}]},
        "toe": {"ramp": "yellow", "tone": 4.0, "light": 0.6, "rim": RIM,
                "layers": [{"id": "scutes", "op": "stripes", "axis": "z", "period": 1.0, "width": 0.5, "shift": -0.8}]},
        "talon": {"ramp": "talon", "tone": 2.5, "light": 0.6, "rim": {"light": 1, "dark": 0, "light_shift": 1.5}},
    })
    return st


# ======================================================================= animation
def sampled(length, fn, fps=24, loop=True):
    """Tracks sampled from fn(t) -> pose dict {part: {"r"|"p"|"s": [x, y, z]}}, one per part and channel."""
    n = max(2, int(round(length * fps)))
    frames = [(length * k / n, fn(length * k / n)) for k in range(n + 1)]
    if loop:
        frames[-1] = (length, frames[0][1])
    names = sorted({(p, ch) for _, f in frames for p, chans in f.items() for ch in chans})
    cname = {"r": "rotation", "p": "position", "s": "scale"}
    tracks = []
    for p, ch in names:
        ks = [[round(t, 4), [round(float(v), 3) for v in f.get(p, {}).get(ch, [0, 0, 0])]] for t, f in frames]
        if all(abs(v) < 1e-6 for _, vec in ks for v in vec):
            continue
        tracks.append({"part": p, "channel": cname[ch], "keys": ks, "ease": "linear"})
    return tracks


def ease(u):
    u = max(0.0, min(1.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)


def hold(t, ks):
    """Piecewise eased value through keys [(t, v)], holding between them (bird-like head snaps)."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * ease((t - t0) / max(t1 - t0, 1e-6))
    return ks[-1][1]


def both(base, x=0.0, y=0.0, z=0.0):
    out = {}
    for s, n in SIDES:
        out[base.replace("*", n)] = {"r": [x, y * s, z * s]}
    return out


def bothp(base, x=0.0, y=0.0, z=0.0):
    out = {}
    for s, n in SIDES:
        out[base.replace("*", n)] = {"p": [x * s, y, z]}
    return out


def bothsc(base, x=0.0, y=0.0, z=0.0):
    return {base.replace("*", n): {"s": [x, y, z]} for _, n in SIDES}


def prims(fan=1.0, curl=0.0, lift=0.0):
    """The primaries: `fan` 1 = spread as built, 0 = closed into one blade; `curl` bends the outer ones up (soaring
    fingers), `lift` raises them all."""
    out = {}
    for s, n in SIDES:
        for k, a in enumerate(PRIM_FAN):
            close = -(1.0 - fan) * (a - PRIM_FAN[0] * 0.3)
            up = curl * (1.0 - k / 6.0) + lift
            out[f"prim_{n}{k}"] = {"r": [0, close * s, up * s]}
    return out


def tail_fan(f):
    return add(r("tail_l", 0, TAIL_FAN * (f - 1.0), 0), r("tail_r", 0, -TAIL_FAN * (f - 1.0), 0))


PERCH_PITCH = 44.0
FOLD_LIFT = 0.0
FOLD_IN = 10.0
SIT_DROP = -7.0


def fold(tuck=1.0):
    """The wings folded along the flanks: the arm turned back and stood on its leading edge, the hand carried on
    back and in over the tail, the primaries closed, the secondaries tucked under the coverts."""
    return add(both("wing_*", 0, 86 * tuck, 0), both("arm_*", -84 * tuck, 0, FOLD_LIFT * tuck),
               both("hand_*", 0, -4 * tuck, FOLD_IN * tuck), prims(1.0 - tuck), bothsc("sec_*", 0, 0, -0.42 * tuck),
               both("alula_*", 0, 20 * tuck, 0), *(sc(f"prim_{n}{k}", -0.45 * tuck, 0, 0) for _, n in SIDES for k in range(6)))


def legs_down(pitch):
    """Thighs keeping the legs upright under a body pitched by `pitch` (negative: front up)."""
    return add(both("thigh_*", -pitch - 8, 0, 0), both("shank_*", 14, 0, 0), both("foot_*", -6, 0, 0))


def legs_tucked(k=1.0):
    return add(both("thigh_*", 62 * k, 0, 0), both("shank_*", 40 * k, 0, 0), both("foot_*", 30 * k, 0, 0),
               toes_curl(50 * k))


def toes_curl(a):
    out = {}
    for _, n in SIDES:
        for k in range(3):
            out[f"toe_{n}{k}"] = {"r": [a, 0, 0]}
        out[f"hallux_{n}"] = {"r": [-a * 0.8, 0, 0]}
    return out


def toes_spread(a):
    out = {}
    for s, n in SIDES:
        for k in range(3):
            out[f"toe_{n}{k}"] = {"r": [-a * 0.3, (k - 1) * a * 0.5 * s, 0]}
        out[f"hallux_{n}"] = {"r": [a * 0.5, 0, 0]}
    return out


def perch(pitch=PERCH_PITCH):
    return add(r("body", -pitch), r("neck", pitch * 0.55), r("head", pitch * 0.45 + 2), r("tail", pitch * 0.2 + 12),
               legs_down(-pitch), fold(), toes_curl(6))


def blink(t, at, dur=0.18):
    out = {}
    for b in at:
        if b <= t < b + dur:
            k = 1.0 - abs((t - b) / dur * 2 - 1)
            out = add(out, *(sc(f"eye_{n}", 0, -0.85 * k, 0) for _, n in SIDES))
    return out


def breathe(t, length, amp=1.0, chest=True):
    w = math.sin(2 * math.pi * t / length * max(1, round(length / 2.0)))
    out = sc("torso", 0.015 * w * amp, 0.03 * w * amp, 0.01 * w * amp)
    if chest:
        out = add(out, sc("breast", 0.03 * w * amp, 0.03 * w * amp, 0.03 * w * amp))
    return out


def adult_anims():
    A = {}

    # ---- idle: perched, breathing, sharp head turns with holds, blinks, a tail flick, a wing shrug
    L = 6.0

    def idle(t):
        hy = hold(t, [(0.0, 0.0), (0.6, 0.0), (0.75, 38.0), (1.9, 38.0), (2.05, 8.0), (2.6, 8.0), (2.75, -42.0),
                      (3.9, -42.0), (4.1, -10.0), (4.9, -10.0), (5.2, 0.0), (6.0, 0.0)])
        hx = hold(t, [(0.0, 0.0), (2.6, 0.0), (2.75, -8.0), (3.9, -8.0), (4.1, 6.0), (5.2, 0.0), (6.0, 0.0)])
        hz = hold(t, [(0.0, 0.0), (4.1, 0.0), (4.3, 14.0), (4.8, 14.0), (5.2, 0.0), (6.0, 0.0)])
        shrug = math.sin(math.pi * max(0.0, min(1.0, (t - 3.2) / 0.6))) if 3.2 <= t <= 3.8 else 0.0
        flick = math.sin(math.pi * max(0.0, min(1.0, (t - 1.2) / 0.3))) if 1.2 <= t <= 1.5 else 0.0
        return add(perch(), r("neck", 0, hy * 0.35, 0), r("head", hx, hy * 0.65, hz), breathe(t, L),
                   both("wing_*", 0, -6 * shrug, -10 * shrug), r("tail", -8 * flick, 0, 0),
                   blink(t, (1.0, 3.1, 5.5)))
    A["idle"] = {"length": L, "loop": True, "tracks": sampled(L, idle, fps=24)}

    # ---- preen: the head turns back into the shoulder and nibbles the coverts, the wing lifted a little
    L = 3.0

    def preen(t):
        k = ease(t / 0.5) * (1.0 - ease((t - 2.4) / 0.6))
        nib = math.sin(2 * math.pi * t * 4.0) * (1 if 0.6 < t < 2.3 else 0)
        return add(perch(), r("neck", 18 * k, 62 * k, 8 * k), r("head", (22 + 6 * nib) * k, 70 * k, 20 * k),
                   r("jaw", 10 * max(0.0, nib) * k), both("wing_*", 0, 0, 0),
                   {"wing_l": {"r": [0, -10 * k, -16 * k]}}, r("tail", 0, 6 * k, 0), breathe(t, L))
    A["preen"] = {"length": L, "loop": True, "tracks": sampled(L, preen, fps=24)}

    # ---- walk: a rolling, deliberate raptor walk, the wings held a touch out for balance
    L = 1.0

    def walk(t):
        ph = 2 * math.pi * t / L
        out = add(perch(PERCH_PITCH - 8), both("wing_*", 0, -6, -10))
        for s, n in SIDES:
            p = ph + (0 if s > 0 else math.pi)
            out = add(out, r(f"thigh_{n}", -22 * math.sin(p), 0, 0), r(f"shank_{n}", 10 * max(0.0, math.cos(p)), 0, 0),
                      r(f"foot_{n}", 18 * math.sin(p), 0, 0))
        out = add(out, r("body", 0, 0, 5 * math.sin(ph)), r("head", -6 * math.sin(2 * ph), -5 * math.sin(ph), 0),
                  {"body": {"p": [0, 0.5 * abs(math.sin(ph)), 0]}}, r("tail", 4 * math.sin(2 * ph), 0, 0))
        return out
    A["walk"] = {"length": L, "loop": True, "tracks": sampled(L, walk, fps=24)}

    # ---- flap: powered flight. The downstroke sweeps the spread wing down and a little forward; on the upstroke the
    # wrist flexes, the hand trails and the primaries part to let the air through.
    L = 0.7

    def flap(t):
        ph = 2 * math.pi * t / L
        d = math.sin(ph)                             # +1 top of the stroke, -1 the bottom
        up = max(0.0, math.cos(ph))                  # the upstroke (rising) half
        return add(legs_tucked(), both("wing_*", -4 * math.cos(ph), 6 * math.cos(ph), 42 * d),
                   both("hand_*", 0, 14 * up, -22 * up + 10 * max(0.0, -math.cos(ph))),
                   prims(1.0 - 0.25 * up, curl=10 * (1 - up), lift=-6 * up), tail_fan(1.4), r("tail", -4 * d, 0, 0),
                   r("neck", 3 * d, 0, 0), r("head", -3 * d, 0, 0), {"body": {"p": [0, -0.6 * d, 0]}})
    A["flap"] = {"length": L, "loop": True, "tracks": sampled(L, flap, fps=24)}

    # ---- soar: wings spread in a shallow V, the fingers curled up, the tail fanned and steering, the head scanning
    L = 4.0

    def soar(t):
        ph = 2 * math.pi * t / L
        return add(legs_tucked(), both("wing_*", 0, 0, 8 + 2 * math.sin(ph)), both("hand_*", 0, -3, 3),
                   prims(1.12, curl=12, lift=2 * math.sin(ph + 1)), tail_fan(1.9),
                   r("tail", 2 * math.sin(ph), 4 * math.sin(ph * 2), 0), r("tail_c", 0, 0, 3 * math.sin(ph * 2)),
                   r("head", 6 * math.sin(ph), 18 * math.sin(ph + 0.6), -6 * math.sin(ph)),
                   {"wing_l": {"r": [0, 0, 3 * math.sin(ph * 2)]}, "wing_r": {"r": [0, 0, 3 * math.sin(ph * 2)]}})
    A["soar"] = {"length": L, "loop": True, "tracks": sampled(L, soar, fps=12)}

    # ---- stoop: the dive. Wings folded tight and swept back into a teardrop, legs tucked, head forward, tail shut.
    L = 1.0

    def stoop(t):
        v = math.sin(2 * math.pi * t / L * 4) * 0.6
        return add(legs_tucked(1.1), both("wing_*", -10, 68, 18 + v), both("hand_*", 0, 34, -6), prims(0.0),
                   bothsc("sec_*", 0, 0, -0.45), tail_fan(0.0), r("neck", -6), r("head", -10 + v), r("tail", -6))
    A["stoop"] = {"length": L, "loop": True, "tracks": sampled(L, stoop, fps=12)}

    # ---- strike: out of the stoop the wings flare up and forward to brake and the talons swing forward, wide open;
    # then they slam shut on the prey.
    L = 0.7

    def strike(t):
        a = ease(t / 0.25)
        grab = ease((t - 0.42) / 0.12)
        out = add(both("wing_*", -10 * (1 - a) - 22 * a, 68 * (1 - a) - 18 * a, 18 * (1 - a) + 62 * a),
                  both("hand_*", 0, 34 * (1 - a) - 10 * a, -6 * (1 - a) + 22 * a), prims(a * 1.1, curl=14 * a),
                  bothsc("sec_*", 0, 0, -0.45 * (1 - a)), tail_fan(1.8 * a), r("tail", 26 * a),
                  r("body", -40 * a), r("neck", 18 * a), r("head", 22 * a),
                  both("thigh_*", 62 * (1 - a) - 70 * a, 0, 0), both("shank_*", 40 * (1 - a) - 10 * a, 0, 0),
                  both("foot_*", 30 * (1 - a) - 30 * a, 0, 0), toes_curl(50 * (1 - a) + 55 * grab),
                  toes_spread(30 * a * (1 - grab)))
        return out
    A["strike"] = {"length": L, "loop": False, "tracks": sampled(L, strike, fps=24, loop=False)}

    # ---- carry: heavy flapping with prey held in the talons, hanging forward and down
    L = 0.8

    def carry(t):
        ph = 2 * math.pi * t / L
        d = math.sin(ph)
        up = max(0.0, math.cos(ph))
        return add(both("wing_*", -6 * math.cos(ph), 8 * math.cos(ph), 46 * d),
                   both("hand_*", 0, 16 * up, -24 * up + 10 * max(0.0, -math.cos(ph))), prims(1.0 - 0.3 * up, curl=10),
                   tail_fan(1.6), r("tail", 10 - 4 * d), r("body", -12 + 3 * d),
                   both("thigh_*", -6, 0, 0), both("shank_*", 18, 0, 0), both("foot_*", -10, 0, 0), toes_curl(40),
                   r("neck", 6), r("head", 8), {"body": {"p": [0, -0.8 * d, 0]}})
    A["carry"] = {"length": L, "loop": True, "tracks": sampled(L, carry, fps=24)}

    # ---- sit: brooding in the nest. Body low and level, legs folded away under it, plumage fluffed, wings folded,
    # the head turning slowly
    L = 4.0

    def sit(t):
        hy = hold(t, [(0.0, 0.0), (0.8, 0.0), (1.3, 30.0), (2.2, 30.0), (2.8, -20.0), (3.5, -20.0), (4.0, 0.0)])
        return add(r("body", -10), r("neck", 8), r("head", 2, hy, 0), fold(), r("tail", -6),
                   bothsc("thigh_*", -0.9, -0.9, -0.9), {"body": {"p": [0, SIT_DROP, 0]}},
                   sc("torso", 0.05, 0.04, 0.02), breathe(t, L, 1.4), blink(t, (0.4, 2.6)))
    A["sit"] = {"length": L, "loop": True, "tracks": sampled(L, sit, fps=12), "_nolock": True}

    # ---- perch_arm: on the falconer's glove. Upright, gripping, the odd balancing flick of the wings
    L = 4.0

    def perch_arm(t):
        hy = hold(t, [(0.0, 0.0), (0.7, 0.0), (0.85, 30.0), (1.8, 30.0), (2.0, -25.0), (3.2, -25.0), (3.4, 0.0),
                      (4.0, 0.0)])
        bal = math.sin(math.pi * max(0.0, min(1.0, (t - 2.4) / 0.5))) if 2.4 <= t <= 2.9 else 0.0
        return add(perch(PERCH_PITCH + 8), r("neck", 0, hy * 0.3, 0), r("head", 0, hy * 0.7, 0), toes_curl(26),
                   both("wing_*", 0, -14 * bal, 20 * bal), breathe(t, L), blink(t, (1.2, 3.6)))
    A["perch_arm"] = {"length": L, "loop": True, "tracks": sampled(L, perch_arm, fps=24)}

    # ---- screech: neck stretched up and forward, bill wide, wings mantled a little
    L = 1.2

    def screech(t):
        a = ease(t / 0.2) * (1.0 - ease((t - 0.9) / 0.3))
        sh = math.sin(2 * math.pi * t * 9) * a * (1 if 0.25 < t < 0.9 else 0)
        return add(perch(), r("neck", -20 * a, 0, 0), r("head", -16 * a + sh * 2, 0, 0), r("jaw", 34 * a),
                   both("wing_*", 0, -10 * a, -14 * a), r("tail", -6 * a), r("body", 4 * a))
    A["screech"] = {"length": L, "loop": False, "tracks": sampled(L, screech, fps=24, loop=False)}

    # ---- feed: head down to the chicks, tearing and offering, twice
    L = 1.6

    def feed(t):
        a = ease(t / 0.3) * (1.0 - ease((t - 1.3) / 0.3))
        tear = math.sin(2 * math.pi * t * 2.5) * a
        return add(perch(PERCH_PITCH - 15), r("neck", 34 * a + 6 * tear), r("head", 26 * a - 8 * tear),
                   r("jaw", 14 * max(0.0, tear)), both("wing_*", 0, -6 * a, -8 * a))
    A["feed"] = {"length": L, "loop": False, "tracks": sampled(L, feed, fps=24, loop=False)}

    for name, clip in A.items():
        if name in ("flap", "soar", "stoop", "strike", "carry", "sit"):
            clip["grounded"] = False
        elif not clip.pop("_nolock", False):
            clip["_lock"] = {"lift": None}
    return A


# ======================================================================= the chick
CHICK_MAT = {
    "down_body": dict(ramp="down", tone=5, cell=(3, 2), flow=(0, -1.0, -0.3)),
    "down_head": dict(ramp="down", tone=5, cell=(2, 2), flow=(0, -0.4, -1.0)),
    "down_wing": dict(ramp="down", tone=4, cell=(2, 2), flow=(0, -1.0, -0.2)),
    "down_leg": dict(ramp="down", tone=4, cell=(2, 2), flow=(0, -1.0, 0)),
}


def build_chick():
    global R
    R = Rig(DENSITY, bone_style="card")
    BOXINFO.clear()
    MAT.update(CHICK_MAT)
    P0 = np.array([0.0, 4.0, 0.0])
    R.bone("body", None, at=P0)
    box("torso", "body", [6, 5.5, 6.5], "plume_down_body", at=P0, offset=(0, 0.5, 0))
    box("fluff", "torso", [5, 1.5, 5], "plume_down_body", centre=P0 + (0, -2.25, 0.25))
    for s, n in SIDES:
        card(f"down_side_{n}", "torso", "yz", tuft_art(12, 5, 81 + (s < 0), ramp="down", tone=5), rel=(s * 3.02, 0.5, 0),
             offset=(0, -1.25, 0))
    card("down_back", "torso", "xy", tuft_art(10, 4, 85, ramp="down", tone=5), rel=(0, 1.5, -3.27), offset=(0, -1.0, 0))
    HEAD_AT = P0 + np.array([0, 3.0, 2.0])
    box("head", "torso", [5, 4, 4.5], "plume_down_head", at=HEAD_AT, offset=(0, 1.75, 0.75))
    for s, n in SIDES:
        card(f"cheek_{n}", "head", "yz", tuft_art(8, 3, 91 + (s < 0), ramp="down", tone=5), rel=(s * 2.52, 0.75, 0.5),
             offset=(0, -0.75, 0))
    card("crest", "head", "xy", flip_card(tuft_art(8, 4, 87, ramp="down", tone=6)), rel=(0, 4.0, 0.0),
         offset=(0, 1.0, 0), rot=(-15, 0, 0))
    box("cere", "head", [2.5, 1, 1], "chick_cere", rel=(0, 2.25, 3.25))
    box("beak", "head", [1.5, 1.5, 2], "chick_beak", rel=(0, 1.75, 3.5), offset=(0, 0, 0.75), rot=(10, 0, 0))
    box("beak_hook", "beak", [1, 1, 0.5], "chick_beak_tip", rel=(0, -0.25, 1.75), offset=(0, -0.25, 0), rot=(30, 0, 0))
    box("jaw", "head", [1.5, 0.5, 1.5], "chick_cere", rel=(0, 0.75, 3.25), offset=(0, -0.25, 0.75), rot=(4, 0, 0))
    for s, n in SIDES:
        card(f"eye_{n}", "head", "yz", ([".kk.", "kApk", "kppk", ".kk."], {"k": "ink:1", "A": "ink:2", "p": "ink:0"}),
             rel=(s * 2.54, 2.5, 1.95))
        box(f"wing_{n}", "torso", [1, 3, 3.5], "plume_down_wing", at=P0 + np.array([s * 3.0, 2.0, 0.75]),
            offset=(s * 0.25, -1.25, -1.25), rot=(0, 0, s * 8))
        HIP = P0 + np.array([s * 1.5, -1.5, 0.25])
        box(f"thigh_{n}", "torso", [2, 2, 2], "plume_down_leg", at=HIP, offset=(0, -0.75, 0))
        R.bone(f"foot_{n}", f"thigh_{n}", at=HIP + (0, -2.25, 0))
        box(f"shank_{n}", f"foot_{n}", [1, 0.5, 1], "chick_skin", rel=(0, 0.25, 0))
        for k, ya in enumerate((-26.0, 0.0, 26.0)):
            box(f"toe_{n}{k}", f"foot_{n}", [1, 0.5, 2], "chick_toe", rel=(s * (k - 1) * 0.25, -0.25, 0.25),
                rot=MR((0, ya, 0), s), offset=(0, 0, 0.75))
    return R


def chick_styles():
    st = {f"plume_{k}": {"ramp": v["ramp"], "tone": v["tone"], "light": 0, "rim": FLAT} for k, v in MAT.items()}
    st.update({
        "card": {"ramp": "down", "tone": 5, "light": 0, "rim": FLAT},
        "chick_cere": {"ramp": "yellow", "tone": 5.0, "light": 0.5, "rim": RIM},
        "chick_beak": {"ramp": "chickbill", "tone": 3.0, "light": 0.7, "rim": RIM},
        "chick_beak_tip": {"ramp": "chickbill", "tone": 1.5, "light": 0.5, "rim": RIM},
        "chick_skin": {"ramp": "yellow", "tone": 4.0, "light": 0.5, "rim": RIM},
        "chick_toe": {"ramp": "yellow", "tone": 4.5, "light": 0.6, "rim": RIM},
    })
    return st


def chick_anims():
    A = {}
    L = 3.0

    def idle(t):
        ph = 2 * math.pi * t / L
        hy = hold(t, [(0.0, 0.0), (0.7, 0.0), (0.85, 25.0), (1.6, 25.0), (1.75, -20.0), (2.5, -20.0), (2.7, 0.0),
                      (3.0, 0.0)])
        wob = math.sin(ph * 2)
        return add(r("body", 0, 0, 4 * wob), r("head", 4 * math.sin(ph * 3), hy, -4 * wob), breathe(t, L, 1.5, False),
                   blink(t, (0.3, 2.1), 0.22), both("wing_*", 0, 0, 4 * max(0.0, math.sin(ph * 3))))
    A["idle"] = {"length": L, "loop": True, "tracks": sampled(L, idle, fps=24)}

    L = 1.0

    def cry(t):
        ph = 2 * math.pi * t / L
        o = 0.5 + 0.5 * math.sin(ph * 3)
        return add(r("head", -16 - 6 * o, 0, 0), r("jaw", 34 * o), r("body", -8), both("wing_*", 0, -10, 26 + 24 * math.sin(ph * 6)),
                   {"body": {"p": [0, 0.4 * abs(math.sin(ph * 3)), 0]}})
    A["cry"] = {"length": L, "loop": True, "tracks": sampled(L, cry, fps=24)}

    L = 0.8

    def walk(t):
        ph = 2 * math.pi * t / L
        out = add(r("body", 0, 0, 10 * math.sin(ph)), r("head", 0, 0, -8 * math.sin(ph)),
                  {"body": {"p": [0, 0.4 * abs(math.sin(ph)), 0]}}, both("wing_*", 0, 0, 14))
        for s, n in SIDES:
            p = ph + (0 if s > 0 else math.pi)
            out = add(out, r(f"thigh_{n}", -30 * math.sin(p), 0, 0))
        return out
    A["walk"] = {"length": L, "loop": True, "tracks": sampled(L, walk, fps=24)}

    L = 1.0

    def eat(t):
        k = ease(t / 0.2) * (1 - ease((t - 0.8) / 0.2))
        g = math.sin(2 * math.pi * t * 3)
        return add(r("head", -30 * k + 8 * g * k, 0, 0), r("jaw", 28 * k * max(0.0, g)), r("body", -6 * k),
                   both("wing_*", 0, 0, 18 * k))
    A["eat"] = {"length": L, "loop": False, "tracks": sampled(L, eat, fps=24, loop=False)}

    L = 4.0

    def sleep(t):
        return add(r("head", 32, 0, 12), {"body": {"p": [0, -1.0, 0]}}, both("thigh_*", 60, 0, 0),
                   sc("eye_l", 0, -0.85, 0), sc("eye_r", 0, -0.85, 0), breathe(t, L, 2.0, False))
    A["sleep"] = {"length": L, "loop": True, "tracks": sampled(L, sleep, fps=12)}
    for clip in A.values():
        clip["_lock"] = {"lift": None}
    return A


def spec_for(name, desc, parts, st, anims, budget):
    return {
        "name": name, "description": desc, "author": "lowpix example", "license": "CC0-1.0",
        "density": DENSITY, "budget": budget, "light": LIGHT, "brush": {"off": True},
        "defaults": {"paint": {"dither": 0.0}}, "minecraft": {"fps": 12}, "anim_ground_tolerance": 1.0,
        "render": {"background": "#2c3440", "hero": [-38, 16], "shadow": 0.5},
        "palette": {"ramps": RAMPS}, "styles": st, "parts": parts, "animations": anims,
    }


def main():
    build_adult()
    paint_plumage()
    adult = spec_for("Eagle", "The Winterworks eagle: a bald-eagle-like raptor. Dark chocolate plumage with a white "
                     "head, neck and tail, a heavy brow over pale yellow eyes, a big hooked yellow bill, broad wings of "
                     "layered covert, secondary and fingered primary planes, feathered trousers over yellow feet and "
                     "dark talons. Minecraft pixel units, density 2.", R.P, styles(), adult_anims(), {"tris": 2400, "colors": 110})
    feet = [p["id"] for p in R.P if p["id"].startswith(("toe_", "hallux_", "talon_"))]
    out = os.path.join(ROOT, "examples", "eagle.json")
    finish(adult, out, feet=feet)
    build_chick()
    paint_plumage()
    chick = spec_for("Eagle Chick", "A downy eaglet: white fluff in soft tufts, a big head, a dark hooked beak with a "
                     "yellow gape, wing buds and big yellow feet. Minecraft pixel units, density 2.", R.P,
                     chick_styles(), chick_anims(), {"tris": 900, "colors": 48})
    cfeet = [p["id"] for p in R.P if p["id"].startswith("toe_")]
    finish(chick, os.path.join(ROOT, "examples", "eagle_chick.json"), feet=cfeet)


if __name__ == "__main__":
    main()
