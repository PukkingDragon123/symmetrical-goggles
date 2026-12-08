"""Builds examples/eagle.json and examples/eagle_chick.json: the Winterworks eagle (Feathers & Flight;
mods/winterworks/docs/feathers/EAGLES.md).

    python examples/src/eagle.py            # writes both specs

An original bald-eagle-like raptor in blocky Minecraft style, made big and fierce: broad, powerful shoulders over a
deep chest, a big, squarish white head with a heavy brow ridge that overhangs deep-set pale yellow eyes (so it always
frowns), a massive, deep yellow bill (about a third of the head's length) with a sharp hook, a strong yellow cere and
gape line, and a lower mandible that drops to scream. Long, broad wings built as layered planes: the arm as a covert
plate, a row of secondaries hanging from its trailing edge, and six separate primaries fanned from the hand into
"fingers". A white wedge tail. Thick feathered trousers over big yellow feet with long, curved black talons.

Texture: hand-painted Minecraft style at two texels per pixel (32x-pack density). Hue-shifted ramps of up to 8 tones;
every feathered face painted as rows of overlapping feathers (a shaded base under the row above, a lit tip edge, the
shaded far vane), shafted flight feathers, layered white on the head and tail, baked occlusion under the brow, wings,
trousers and tail, gloss on the bill and talons, an iris ring and catchlight, scaled feet. Light from the top. No noise,
no dithering, no outlines.

The rest pose is the bird in flight (body level, wings spread, legs down): every clip keys from it. Perched clips add
PERCH (body stood up, wings folded along the flanks with the hand crossing over the tail, legs under it, the head
carried forward).

The chick is a separate model in the same style: a downy eaglet, soft layered grey-white down, a big head with a pale
flat face and both dark eyes on it looking forward (like an owlet's) under grey brows, a dark hooked beak with a yellow
gape, wing buds and big yellow feet.

Units are Minecraft pixels (16 per block), density 2. Faces +Z, ground at y = 0, "left" is +X.
Exported into the mod with a fixed hash seed:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/eagle.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/eagle
    PYTHONHASHSEED=0 python -m lowpix mc export examples/eagle_chick.json (same options) -o out/eagle_chick

Contract (eagle.EagleEntity / client.eagle.EagleModel): bones body (root), torso, breast, neck, head, beak, jaw,
eye_l/r (squashed to blink), wing_l/r, arm_l/r, sec_l/r, hand_l/r, prim_{l,r}0..5, tail, tail_c, tail_l/r,
thigh_l/r, shank_l/r, foot_l/r. A locator `grip` (bone) between the feet, where a carried item is drawn.
Clips (adult): idle (perched, 6 s), preen (3 s), walk (1 s), flap (0.7 s), soar (4 s), stoop (1 s), strike (0.7 s),
carry (0.8 s), sit (in the nest, 4 s), perch_arm (on the glove, 4 s), screech (1.2 s), feed (1.6 s), mantle (over a
kill, 2.4 s).
Clips (chick): idle (3 s), cry (1 s), walk (0.8 s), eat (1 s), sleep (4 s).
"""
import math
import os
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, add, r, sc  # noqa: E402
from end_kit import finish  # noqa: E402

DENSITY = 2
SIDES = ((1, "l"), (-1, "r"))

RAMPS = {
    # dark chocolate body plumage: cool, purple-brown shadows up to warm golden-brown feather edges (8 tones)
    "brown": ["#1f1417", "#2c1b1c", "#3b2420", "#4e3025", "#633d2b", "#7a4d33", "#93613e", "#ad7a4e"],
    # the white head, neck and tail: lilac-grey shadows, warm cream lights
    "white": ["#8b8794", "#a6a2ad", "#c0bcc2", "#d7d3d2", "#e8e5df", "#f4f2ec", "#fbf9f2", "#fffefa"],
    # flight feathers: near-black brown, a warm grey-brown sheen on the edges and shafts
    "quill": ["#0e0a0d", "#171114", "#211819", "#2c2120", "#3a2c28", "#4b3a33", "#5f4b40", "#7a6352"],
    # bill, cere, gape, shanks and toes: orange-brown shadows up to a pale gloss
    "yellow": ["#5c2c0d", "#87420e", "#b2620f", "#d48717", "#eaaa27", "#f5c840", "#fbe07a", "#fff3c2"],
    # talons: black with a cool slate gloss
    "talon": ["#0b0a0e", "#141319", "#1e1d25", "#2b2a34", "#3f3e4a", "#64636f"],
    # the iris: a darker gold ring round pale straw yellow
    "eye": ["#7c5a17", "#a8862a", "#cfb145", "#e6d275", "#f6ebb3"],
    "ink": ["#0c080a", "#1c1417", "#2d2226"],
    # the chick's down: grey-white, cool lilac shadows
    "down": ["#545160", "#696675", "#7f7c8a", "#9693a0", "#adabb6", "#c5c3cc", "#dcdae1", "#f1f0f4"],
    # the chick's dark beak
    "chickbill": ["#141216", "#201d24", "#2f2c35", "#433f4a", "#5f5a67"],
}
LIGHT = {"dir": [-0.45, 1.0, 0.6], "strength": 0.5, "gradient": 0.3, "ao": 0.5, "ao_height": 4.0}
FLAT = {"light": 0, "dark": 0}


def _h(*k):
    return (zlib.crc32("/".join(map(str, k)).encode()) & 0xFFFF) / 0xFFFF


def clampt(ramp, t):
    return max(0, min(len(RAMPS[ramp]) - 1, int(round(t))))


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
    return [row[::-1] for row in ak[0]], ak[1]


# ======================================================================= overlapping feathers
# Every feathered face is painted as rows of overlapping feathers laid in rest-pose world space (rows down the vertical
# faces, back along the horizontal ones, mirrored about the midline), so the rows run on round every face of a box and
# across neighbouring boxes. Each row is staggered half a feather against the one above and lies under it: a feather
# shows only its rounded tip below the row above. Inside each feather the base is shaded where the feather above
# overlaps it, the tip edge catches the light, and a few whole feathers sit a tone lighter or darker (hand-painted
# variety, never per-texel noise).
PLUME = {
    # kind: feather width w, row height h, tip depth d (texels), tip shape, base shading by texel (from the row above),
    # lit edge by texel (from the tip), vane: tone shift of the shaded (right) vane, shaft: tone shift of the shaft,
    # var: the share of feathers a tone lighter
    "body": dict(w=8, h=4, d=3.0, tip="round", base=(-2, -1), edge=(2,), vane=-1, shaft=0, var=0.1),
    "covert": dict(w=6, h=3, d=2.8, tip="round", base=(-2, -1), edge=(2,), vane=-1, shaft=0, var=0.1),
    "head": dict(w=5, h=3, d=2.0, tip="round", base=(-2, -1), edge=(1,), vane=0, shaft=0, var=0.05),
    "white": dict(w=6, h=3, d=2.5, tip="round", base=(-2, -1), edge=(1,), vane=-1, shaft=0, var=0.05),
    "trouser": dict(w=5, h=4, d=3.5, tip="point", base=(-2, -1), edge=(2, 1), vane=-1, shaft=0, var=0.1),
    "down": dict(w=7, h=4, d=3.0, tip="tuft", base=(-1,), edge=(1,), vane=0, shaft=0, var=0.05),
    "down_s": dict(w=5, h=3, d=2.0, tip="tuft", base=(-1,), edge=(1,), vane=0, shaft=0, var=0.05),
}


def plume(kind, a, b, salt):
    """The tone shift at texel (a down the rows, b across them) of a feathered face."""
    P = PLUME[kind]
    cw, ch, d, tip = P["w"], P["h"], P["d"], P["tip"]
    prev = None
    r0 = math.floor(a / ch) - 3
    for r in range(r0, r0 + 7):
        off = (r % 2) * cw / 2
        col = math.floor((b - off) / cw)
        k = int(b - off - col * cw)                     # texel column inside the feather
        u = (k + 0.5) / cw * 2 - 1
        if tip == "point":
            arc = 1 - abs(u)
        else:
            arc = math.sqrt(max(0.0, 1 - u * u))
        end = (r + 1) * ch + d * arc
        if tip == "tuft" and k % 2 == 1 and _h(salt, "w", r, col, k) < 0.5:
            end += 1.0                                  # wisps: a soft, broken tuft edge
        if a < end:
            break
        prev = end
    t = 0
    du = a - prev if prev is not None else 99
    dt = end - a
    base, edge = P["base"], P["edge"]
    if du < len(base):
        t += base[int(du)]
    elif dt < len(edge):
        t += edge[int(dt)]
    elif k == cw // 2 and P["shaft"]:
        t += P["shaft"]
    elif k > cw // 2 and P["vane"]:
        t += P["vane"]
    if _h(salt, r, col) < P["var"]:
        t += 1
    return t


# ======================================================================= box painting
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

# Materials: base ramp, tone and feather kind (`plume`), then zones in order: (ramp, tone, test(world point, part-local
# point, half size, face normal in world)[, kind]); the first that matches decides the colour (a zone keeps the feather
# kind when it keeps the ramp, unless it names one). `lit`: the tone shift on top / bottom faces. `grad`: vertical faces
# a tone lighter along their top and darker along their bottom. `ao`: baked occlusion, functions returning a tone
# shift. `fx(ctx)`: a material's own modelling (bill gloss, scutes, talon shine), returning a tone shift.
MAT = {}


class Ctx:
    __slots__ = ("pw", "l", "h", "n", "i", "j", "W", "H")


def paint_face(pid, mat, face):
    m = MAT[mat]
    size, off, Rw, at = BOXINFO[pid]
    half = np.array(size, float) / 2
    C = [off + np.array(c) * half for c in BOX_FACES[face]]
    Wf = int(round(np.linalg.norm(C[1] - C[0]) * DENSITY))
    Hf = int(round(np.linalg.norm(C[3] - C[0]) * DENSITY))
    nw = Rw @ np.array(NORMALS[face], float)
    top, bot = m.get("lit", (1, -1))
    lit = top if nw[1] > 0.6 else bot if nw[1] < -0.6 else 0
    horizontal = abs(nw[1]) > 0.6
    small = min(Wf, Hf) < 2
    c = Ctx()
    c.h, c.n, c.W, c.H = half, nw, Wf, Hf
    g = []
    for j in range(Hf):
        row = []
        for i in range(Wf):
            pl = C[0] + (C[1] - C[0]) * (i + 0.5) / Wf + (C[3] - C[0]) * (j + 0.5) / Hf
            pw = at + Rw @ pl
            l = pl - off
            ramp, tone, kind = m["ramp"], m["tone"], m.get("plume")
            for z in m.get("zones", ()):
                if z[2](pw, l, half, nw):
                    kind = z[3] if len(z) > 3 else (kind if z[0] == ramp else None)
                    ramp, tone = z[0], z[1]
                    break
            if horizontal:
                a, b = -pw[2] * DENSITY, abs(pw[0]) * DENSITY
            else:
                a, b = -pw[1] * DENSITY, (abs(pw[0]) + pw[2]) * DENSITY
            if kind and not small:
                tone += plume(kind, a, b, m.get("salt", kind))
            if not horizontal and m.get("grad", True) and half[1] >= 1:
                v = l[1] / half[1]
                tone += 1 if v > 0.7 else -1 if v < -0.6 else 0
            for fn in m.get("ao", ()):
                tone += fn(pw, l, half, nw)
            if "fx" in m:
                c.pw, c.l, c.i, c.j = pw, l, i, j
                tone += m["fx"](c)
            tone += lit
            row.append((ramp, clampt(ramp, tone)))
        g.append(row)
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


# ---------------------------------------------------------------------- bare parts: bill, scutes, talons
def yfrac(c):
    """0 at the bottom texel row of a vertical face, 1 at the top."""
    return (c.l[1] + c.h[1]) / (2 * c.h[1]) if c.h[1] > 0 else 0.5


def fx_bill(c):
    """The upper mandible: a lit ridge with a gloss streak, darkening to the cutting edge; shaded at the cere."""
    t = -1 if c.l[2] < -c.h[2] + 0.5 else 0
    if c.n[1] > 0.6:
        return t + (2 if abs(c.l[0]) < 0.5 and c.l[2] > -c.h[2] + 1 else 0)
    if c.n[1] < -0.6:
        return t - 1
    y = yfrac(c)
    if y > 0.83:
        t += 2 if abs(c.n[0]) > 0.6 and 0 < c.l[2] < c.h[2] - 0.25 else 1
    elif y > 0.5:
        t += 0
    elif y > 0.17:
        t -= 1
    else:
        t -= 2
    return t


def fx_hook(c):
    """The hook: glossy at its root, darkening down to a sharp, near-black-orange tip."""
    if c.n[1] > 0.6:
        return 1
    y = yfrac(c)
    t = 1 if y > 0.83 else 0 if y > 0.5 else -1 if y > 0.33 else -2 if y > 0.17 else -3
    if y > 0.66 and c.n[2] > 0.6 and c.i == 0:
        t += 2                                          # a gloss spot on the front of the hook
    return t


def fx_scutes(axis, period=3):
    """Bare scaly skin: plates `period` texels long along a local axis, a lit edge and a crease each, bricked on the
    sides."""
    def fx(c):
        if c.n[1] < -0.6:
            return -1
        k = math.floor((c.l[axis] + c.h[axis]) * DENSITY)
        if axis == 1 and abs(c.n[0]) > 0.6:
            k += (math.floor((c.l[2] + c.h[2]) * DENSITY) // 2) % 2
        if axis == 2 and abs(c.n[0]) > 0.6:
            k += (math.floor((c.l[1] + c.h[1]) * DENSITY)) % 2
        p = k % period
        return 1 if p == period - 1 else -1 if p == 0 else 0
    return fx


def fx_talon(c):
    """A talon: black, a slate gloss down its upper edge and one bright glint."""
    y = yfrac(c)
    t = 2 if y > 0.75 else 1 if y > 0.5 else 0 if y > 0.25 else -1
    if 0.5 < y <= 0.75 and c.i == 0 and abs(c.n[1]) < 0.6:
        t += 3
    return t


# ======================================================================= card art
def primary_art(L, W=6, emarg=0.4, root=6):
    """One primary lying flat (card plane xz, left wing), L px long, W texels wide: column 0 its root at the hand.
    Row W-1 is the lit leading edge, row W-3 the pale shaft, the rows below it the broad inner vane shading to its
    trailing edge; past the notch (`emarg` of the length from the tip) the inner vane steps in so a spread hand opens into
    fingers. The root is shaded under the hand coverts, the tip rounded and a tone darker."""
    n = L * DENSITY
    g = [[None] * n for _ in range(W)]
    cut = int(round(n * (1 - emarg))) if emarg else n
    for x in range(n):
        lo, hi = (2 if x >= cut else 0), W - 1
        if x == n - 1:
            lo, hi = lo + 1, hi - 1
        for y in range(lo, hi + 1):
            if x < root:
                g[y][x] = ("brown", 1 if x < root - 1 else 0) if y < W - 1 else ("brown", 2)
                continue
            if y == W - 1:
                t = 4
            elif y == W - 2:
                t = 3
            elif y == W - 3:
                t = 5 if x < n - 4 else 3
            elif y == lo:
                t = 1
            else:
                t = 2
            if x >= n - 3:
                t -= 1
            if x < root + 2 and y < W - 1:
                t -= 1                                   # still in the shadow of the coverts
            g[y][x] = ("quill", t)
    return grid_card(g)


def feather_row(w, h, ramp, tone, fw=5, root=("brown", 2), root_rows=4, profile=None, shaft=2):
    """A row of flight (or tail) feathers lying flat (card plane xz), w x h texels: the bottom rows their roots (in the
    shadow of the coverts), the top row their tips. Each feather `fw` texels wide: a lit leading edge, its vane, a shaft
    hinted down the middle (`shaft` tones lighter, or darker on white), the vane, a shaded trailing edge where the next
    feather lies over it. Tips rounded, a tone darker. `profile(u)` shortens the row smoothly across its width."""
    g = [[None] * w for _ in range(h)]
    for x in range(w):
        f, k = divmod(x, fw)
        cut = int(round(profile((f * fw + fw / 2) / w))) if profile else 0
        L = h - cut
        mid = fw // 2
        for j in range(L):
            y = h - 1 - j
            if j == L - 1 and k in (0, fw - 1):
                continue                                 # the rounded tip
            rr, t = ramp, tone
            if k == 0:
                t += 1
            elif k == fw - 1:
                t -= 1
            elif k == mid and root_rows + 1 <= j < L - 3:
                t += shaft
            if j >= L - 2:
                t -= 1
            if j < root_rows and root:
                rr, t = root[0], root[1] - (1 if j == root_rows - 1 else 0)
            elif j < root_rows + 2:
                t -= 1                                   # the coverts' shadow
            g[y][x] = (rr, t)
    return grid_card(g)


# the eye, 3 x 2 px: a dark gold iris ring shadowed by the brow, a pale iris, the pupil with a catchlight
EYE_ART = ["srrrrs", "ricpir", "rIppIr", "srIIrs"]
EYE_KEY = {"s": "white:2", "r": "eye:0", "i": "eye:2", "I": "eye:3", "p": "ink:0", "c": "white:7"}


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


def MR(rot, s):
    return (rot[0], rot[1] * s, rot[2] * s)


PRIM_LEN = (15, 16, 16, 15, 13, 11)               # outer (leading) to inner primaries, px
PRIM_FAN = (-4.0, 4.0, 12.0, 20.0, 28.0, 36.0)    # their spread angles (+y sweeps a +X feather back)
TAIL_FAN = 14.0
ARM = 9                                           # shoulder to wrist, px
CHORD = 5                                         # covert plate chord
SEC = (10, 7)                                     # secondaries card: span x chord, px
P0 = np.array([0.0, 10.0, 0.0])
NECK_AT = P0 + np.array([0, 2.5, 6.5])
HEAD_AT = NECK_AT + np.array([0, 1.5, 4.0])
HEAD = (6, 6, 7)
HC = HEAD_AT + np.array([0, 0.5, 1.5])            # head box centre (rest pose)
BROW_Y = HC[1] + 1.0                              # the underside of the brow ridge
FRONT_Z = HC[2] + HEAD[2] / 2                     # the face of the head
GAPE_Y = HC[1] - 2.0                              # the gape line, level with the top of the lower mandible


def side(nw):
    return abs(nw[0]) > 0.6


def adult_mats():
    def under(n1, n2):
        """Baked occlusion along the top of a part tucked under another: -2 within n1 px of its top, -1 within n2."""
        return lambda w, l, h, n: -2 if l[1] > h[1] - n1 else -1 if l[1] > h[1] - n2 else 0

    MAT.clear()
    MAT.update({
        "body": dict(ramp="brown", tone=3, plume="body", salt="body",
                     ao=[lambda w, l, h, n: -1 if side(n) and l[1] > h[1] - 1.5 and l[2] > -3 else 0]),
        "breast": dict(ramp="brown", tone=3, plume="body", salt="body"),
        "mantle": dict(ramp="brown", tone=3, plume="body", salt="body"),
        "rump": dict(ramp="brown", tone=3, plume="body", salt="body"),
        "vent": dict(ramp="white", tone=4, plume="white"),
        "neck": dict(ramp="white", tone=5, plume="white", salt="hood",
                     ao=[lambda w, l, h, n: -1 if l[1] < -h[1] + 1 and not n[1] < -0.6 else 0]),
        "head": dict(ramp="white", tone=5, plume="head", zones=[
            # the gape: a strong yellow line from the corner of the bill back under the eye, tapering
            ("yellow", 4, lambda w, l, h, n: side(n) and GAPE_Y + 0.5 <= w[1] < GAPE_Y + 1 and w[2] > FRONT_Z - 4.5),
            ("yellow", 2, lambda w, l, h, n: side(n) and GAPE_Y <= w[1] < GAPE_Y + 0.5 and w[2] > FRONT_Z - 3.5),
            # deep-set eyes: the brow's shadow, then a smooth socket round the eye
            ("white", 1, lambda w, l, h, n: side(n) and BROW_Y - 0.5 <= w[1] < BROW_Y and w[2] > FRONT_Z - 5, None),
            ("white", 3, lambda w, l, h, n: side(n) and BROW_Y - 1 <= w[1] < BROW_Y and w[2] > FRONT_Z - 5, None),
            ("white", 4, lambda w, l, h, n: side(n) and BROW_Y - 3 < w[1] < BROW_Y and w[2] > FRONT_Z - 5.5, None),
            ("white", 2, lambda w, l, h, n: n[2] > 0.6 and w[1] > BROW_Y - 1, None),
            ("white", 4, lambda w, l, h, n: n[2] > 0.6 and w[1] > BROW_Y - 2),
        ]),
        "brow": dict(ramp="white", tone=5, plume="head", lit=(1, -4)),
        "thigh": dict(ramp="brown", tone=4, plume="trouser", ao=[under(1, 2)], lit=(1, -2)),
        "coverts": dict(ramp="brown", tone=3, plume="covert", lit=(1, -1),
                        zones=[("brown", 5, lambda w, l, h, n: l[2] > h[2] - 1)]),
        "hand_cov": dict(ramp="quill", tone=3, plume="covert", lit=(1, -1),
                         zones=[("brown", 4, lambda w, l, h, n: l[2] > h[2] - 1, "covert")]),
        "tail_cov": dict(ramp="white", tone=5, plume="white",
                         ao=[lambda w, l, h, n: -1 if l[2] > h[2] - 1 else 0]),
        "cere": dict(ramp="yellow", tone=4, grad=False,
                     zones=[("yellow", 1, lambda w, l, h, n: side(n) and l[2] > 0 and -0.5 < l[1] < 0)]),
        "beak": dict(ramp="yellow", tone=4, grad=False, lit=(1, 0), fx=fx_bill),
        "beak_hook": dict(ramp="yellow", tone=4, grad=False, lit=(0, 0), fx=fx_hook),
        "jaw": dict(ramp="yellow", tone=3, lit=(1, -1)),
        "shank": dict(ramp="yellow", tone=4, grad=False, lit=(1, 0), fx=fx_scutes(1)),
        "toe": dict(ramp="yellow", tone=4, grad=False, lit=(1, 0), fx=fx_scutes(2)),
        "talon": dict(ramp="talon", tone=1, grad=False, lit=(1, 0), fx=fx_talon),
    })


def build_adult():
    global R
    R = Rig(DENSITY, bone_style="card")
    BOXINFO.clear()
    adult_mats()
    R.bone("body", None, at=P0)
    box("torso", "body", [10, 8, 12], "plume_body", at=P0)
    box("breast", "torso", [9, 8, 3], "plume_breast", centre=P0 + (0, -0.5, 7.5))
    box("mantle", "torso", [12, 2, 8], "plume_mantle", centre=P0 + (0, 4.5, 2.0))
    box("rump", "torso", [8, 6, 4], "plume_rump", centre=P0 + (0, 0.5, -8.0))
    box("vent", "torso", [6, 2, 4], "plume_vent", centre=P0 + (0, -2.5, -8.5))

    # ------------------------------------------------------------------- neck and head
    box("neck", "torso", [8, 7, 5], "plume_neck", at=NECK_AT, offset=(0, 0.5, 1.5))
    box("head", "neck", list(HEAD), "plume_head", at=HEAD_AT, offset=(0, 0.5, 1.5))
    # the heavy brow ridge, a texel wider than the head and jutting forward over the eyes: it always frowns
    box("brow", "head", [8, 2, 4], "plume_brow", at=(0, BROW_Y + 2, FRONT_Z - 4.0), offset=(0, -1.0, 2.0), rot=(12, 0, 0))
    # the bill: a yellow cere, then a massive, deep upper mandible and its sharp hook, over a lower mandible
    box("cere", "head", [4, 2, 1], "plume_cere", centre=(0, HC[1] + 0.0, FRONT_Z + 0.5))
    box("beak", "head", [2, 3, 3], "plume_beak", at=(0, HC[1] + 1.0, FRONT_Z), offset=(0, -1.5, 1.5))
    box("beak_hook", "beak", [2, 3, 1], "plume_beak_hook", rel=(0, -1.0, 3.0), offset=(0, -1.5, 0.5))
    box("jaw", "head", [2, 1, 3], "plume_jaw", at=(0, GAPE_Y, FRONT_Z - 0.5), offset=(0, -0.5, 1.5))
    for s, n in SIDES:
        ak = (EYE_ART, EYE_KEY) if s > 0 else mirror_card((EYE_ART, EYE_KEY))
        card(f"eye_{n}", "head", "yz", ak, centre=(s * (HEAD[0] / 2 + 0.02), BROW_Y - 1.0, FRONT_Z - 2.5))

    # ------------------------------------------------------------------- tail: a white wedge
    TAIL_AT = P0 + np.array([0, 1.5, -10.0])
    R.bone("tail", "torso", at=TAIL_AT)
    box("tail_cov", "tail", [6, 1, 4], "plume_tail_cov", rel=(0, 0.0, -1.0))
    card("tail_c", "tail", "xz", feather_row(12, 18, "white", 5, fw=4, root=("white", 3), shaft=-1),
         rel=(0, -0.55, 0.5), offset=(0, 0, -4.5))
    for s, n in SIDES:
        ak = feather_row(12, 16, "white", 5, fw=4, root=("white", 3), shaft=-1)
        card(f"tail_{n}", "tail", "xz", ak if s > 0 else mirror_card(ak), rel=(s * 1.0, -0.6, 0.5),
             rot=(0, s * TAIL_FAN, 0), offset=(0, 0, -4.0))

    # ------------------------------------------------------------------- wings, spread (the rest pose)
    for s, n in SIDES:
        SH = P0 + np.array([s * 5.0, 3.0, 3.0])
        R.bone(f"wing_{n}", "torso", at=SH)
        box(f"arm_{n}", f"wing_{n}", [ARM, 1, CHORD], "plume_coverts", rel=(0, 0, 0), offset=(s * ARM / 2, 0, -0.5))
        ak = feather_row(SEC[0] * DENSITY, SEC[1] * DENSITY, "quill", 3, root=("brown", 2),
                         profile=lambda u: 2 if u > 0.75 else 0)
        card(f"sec_{n}", f"arm_{n}", "xz", ak if s > 0 else mirror_card(ak), rel=(s * 0.0, -0.55, -2.5),
             offset=(s * SEC[0] / 2, 0, -SEC[1] / 2))
        R.bone(f"hand_{n}", f"arm_{n}", rel=(s * ARM, 0, 0))
        box(f"hcov_{n}", f"hand_{n}", [5, 1, 4], "plume_hand_cov", rel=(0, 0.02, 0), offset=(s * 2.5, 0, -0.5))
        for k, (L, a) in enumerate(zip(PRIM_LEN, PRIM_FAN)):
            ak = primary_art(L, emarg=0.4 if k < 4 else 0.0)
            ak = (list(reversed(ak[0])), ak[1])        # xz image-top is -Z: put the leading vane at +Z
            card(f"prim_{n}{k}", f"hand_{n}", "xz", ak if s > 0 else mirror_card(ak),
                 rel=(s * (1.0 + 0.4 * k), -0.08 * k - 0.12, 1.0 - 0.8 * k), rot=(0, s * a, 0),
                 offset=(s * (L / 2 - 1.0), 0, 0))

    # ------------------------------------------------------------------- legs: thick trousers, big yellow feet
    for s, n in SIDES:
        HIP = P0 + np.array([s * 2.5, -3.0, 0.5])
        box(f"thigh_{n}", "torso", [4, 7, 5], "plume_thigh", at=HIP, offset=(0, -2.5, 0))
        KNEE = HIP + np.array([0, -5.0, 0.5])
        box(f"shank_{n}", f"thigh_{n}", [2, 3, 2], "plume_shank", at=KNEE, offset=(0, -0.5, 0))
        ANKLE = KNEE + np.array([0, -2.0, 0])
        R.bone(f"foot_{n}", f"shank_{n}", at=ANKLE)
        for k, ya in enumerate((-22.0, 0.0, 22.0)):
            tid = f"toe_{n}{k}"
            box(tid, f"foot_{n}", [1, 1, 3], "plume_toe", rel=(s * (k - 1) * 0.6, -0.5 + 0.04 * (k == 1), 0.25), rot=MR((0, ya, 0), s),
                offset=(0, 0, 1.5))
            box(f"talon_{n}{k}", tid, [1, 2, 1], "plume_talon", rel=(0, 0.0, 3.0), offset=(0, -0.5, 0.0), rot=(40, 0, 0))
        box(f"hallux_{n}", f"foot_{n}", [1, 1, 2], "plume_toe", rel=(0, -0.5, -0.25), offset=(0, 0, -1.0))
        box(f"talon_{n}3", f"hallux_{n}", [1, 2, 1], "plume_talon", rel=(0, 0.0, -2.0), offset=(0, -0.5, 0.0),
            rot=(-40, 0, 0))
    R.bone("grip", "torso", at=P0 + np.array([0, -12.0, 1.0]))
    return R


def paint_boxes():
    for p in R.P:
        st = p.get("style", "")
        if p["shape"] == "box" and st.startswith("plume_"):
            mat = st[len("plume_"):]
            p["paint"] = {"stamps": [art_stamp(f, paint_face(p["id"], mat, f)) for f in BOX_FACES]}


def styles():
    st = {f"plume_{k}": {"ramp": v["ramp"], "tone": v["tone"], "light": 0, "rim": FLAT} for k, v in MAT.items()}
    st["card"] = {"ramp": "brown", "tone": 2, "light": 0, "rim": FLAT}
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
    return {base.replace("*", n): {"r": [x, y * s, z * s]} for s, n in SIDES}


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


PERCH_PITCH = 54.0
FOLD_X = float(os.environ.get("FOLD_X", "-35"))
FOLD_S = float(os.environ.get("FOLD_S", "-0.6"))
SIT_DROP = -8.0


def fold(tuck=1.0):
    """The wings folded along the flanks: the arm turned back and stood on its leading edge, the hand carried on
    back and in over the tail, the primaries closed, the secondaries tucked under the coverts."""
    return add(both("wing_*", FOLD_X * tuck, 84 * tuck, 0), both("arm_*", -84 * tuck, 0, 0),
               both("hand_*", 0, -2 * tuck, 10 * tuck), prims(1.0 - tuck), bothsc("sec_*", 0, 0, FOLD_S * tuck),
               *(sc(f"prim_{n}{k}", FOLD_S * tuck, 0, 0) for _, n in SIDES for k in range(6)))


def legs_down(pitch):
    """Thighs keeping the legs upright under a body pitched by `pitch` (negative: front up)."""
    return add(both("thigh_*", -pitch - 6, 0, 0), both("shank_*", 10, 0, 0), both("foot_*", -4, 0, 0))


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


def perch(pitch=PERCH_PITCH, tuck=1.0):
    """Perched: stood up proud, the neck carried forward so the head juts out level, hunting."""
    return add(r("body", -pitch), r("neck", pitch * 0.62), r("head", pitch * 0.38 + 4), r("tail", pitch * 0.5 + 10),
               legs_down(-pitch), fold(tuck), toes_curl(6))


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
        hz = hold(t, [(0.0, 0.0), (4.1, 0.0), (4.3, 12.0), (4.8, 12.0), (5.2, 0.0), (6.0, 0.0)])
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
        return add(perch(), r("neck", 14 * k, 60 * k, 8 * k), r("head", (20 + 6 * nib) * k, 68 * k, 20 * k),
                   r("jaw", 10 * max(0.0, nib) * k), {"wing_l": {"r": [0, -10 * k, -16 * k]}}, r("tail", 0, 6 * k, 0),
                   breathe(t, L))
    A["preen"] = {"length": L, "loop": True, "tracks": sampled(L, preen, fps=24)}

    # ---- walk: a rolling, deliberate raptor walk, the wings held a touch out for balance
    L = 1.0

    def walk(t):
        ph = 2 * math.pi * t / L
        out = add(perch(PERCH_PITCH - 10), both("wing_*", 0, -6, -10))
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
        d = math.sin(ph)
        up = max(0.0, math.cos(ph))
        return add(legs_tucked(), both("wing_*", -4 * math.cos(ph), 6 * math.cos(ph), 42 * d),
                   both("hand_*", 0, 14 * up, -22 * up + 10 * max(0.0, -math.cos(ph))),
                   prims(1.0 - 0.25 * up, curl=10 * (1 - up), lift=-6 * up), tail_fan(1.4), r("tail", -4 * d, 0, 0),
                   r("neck", 3 * d, 0, 0), r("head", -3 * d, 0, 0), {"body": {"p": [0, -0.6 * d, 0]}})
    A["flap"] = {"length": L, "loop": True, "tracks": sampled(L, flap, fps=24)}

    # ---- soar: wings spread in a shallow V, the fingers curled up, the tail fanned, the head scanning below
    L = 4.0

    def soar(t):
        ph = 2 * math.pi * t / L
        return add(legs_tucked(), both("wing_*", 0, 0, 7 + 2 * math.sin(ph)), both("hand_*", 0, -3, 2),
                   prims(1.12, curl=12, lift=2 * math.sin(ph + 1)), tail_fan(1.9),
                   r("tail", 2 * math.sin(ph), 4 * math.sin(ph * 2), 0), r("tail_c", 0, 0, 3 * math.sin(ph * 2)),
                   r("neck", 6), r("head", 8 + 6 * math.sin(ph), 18 * math.sin(ph + 0.6), -6 * math.sin(ph)),
                   {"wing_l": {"r": [0, 0, 3 * math.sin(ph * 2)]}, "wing_r": {"r": [0, 0, 3 * math.sin(ph * 2)]}})
    A["soar"] = {"length": L, "loop": True, "tracks": sampled(L, soar, fps=12)}

    # ---- stoop: the dive. Wings swept back tight along the body into a teardrop, legs tucked, head out, tail shut.
    L = 1.0

    def stoop(t):
        v = math.sin(2 * math.pi * t / L * 4) * 0.6
        return add(legs_tucked(1.1), both("wing_*", -8, 70, 14 + v), both("hand_*", 0, 30, -4), prims(0.0),
                   bothsc("sec_*", 0, 0, -0.45), tail_fan(0.0), r("neck", -8), r("head", -8 + v), r("tail", -6),
                   r("jaw", 6))
    A["stoop"] = {"length": L, "loop": True, "tracks": sampled(L, stoop, fps=12)}

    # ---- strike: out of the stoop the wings flare up and forward to brake and the legs throw the talons forward, wide
    # open, ahead of the head; then they slam shut on the prey.
    L = 0.7

    def strike(t):
        a = ease(t / 0.25)
        grab = ease((t - 0.45) / 0.12)
        return add(both("wing_*", -8 * (1 - a) - 24 * a, 70 * (1 - a) - 20 * a, 14 * (1 - a) + 66 * a),
                   both("hand_*", 0, 30 * (1 - a) - 10 * a, -4 * (1 - a) + 22 * a), prims(a * 1.1, curl=14 * a),
                   bothsc("sec_*", 0, 0, -0.45 * (1 - a)), tail_fan(1.8 * a), r("tail", 28 * a),
                   r("body", -44 * a), r("neck", 26 * a), r("head", 14 * a), r("jaw", 22 * a * (1 - grab)),
                   both("thigh_*", 62 * (1 - a) - 92 * a, 0, 0), both("shank_*", 40 * (1 - a) - 18 * a, 0, 0),
                   both("foot_*", 30 * (1 - a) - 36 * a, 0, 0), toes_curl(50 * (1 - a) + 60 * grab),
                   toes_spread(34 * a * (1 - grab)))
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
    # the head up and turning slowly
    L = 4.0

    def sit(t):
        hy = hold(t, [(0.0, 0.0), (0.8, 0.0), (1.3, 30.0), (2.2, 30.0), (2.8, -20.0), (3.5, -20.0), (4.0, 0.0)])
        return add(r("body", -12), r("neck", 2), r("head", 10, hy, 0), fold(), r("tail", -4),
                   bothsc("thigh_*", -0.9, -0.9, -0.9), {"body": {"p": [0, SIT_DROP, 0]}},
                   sc("torso", 0.05, 0.04, 0.02), breathe(t, L, 1.4), blink(t, (0.4, 2.6)))
    A["sit"] = {"length": L, "loop": True, "tracks": sampled(L, sit, fps=12), "_nolock": True}

    # ---- perch_arm: on the falconer's glove. Upright, gripping, the odd balancing flick of the wings
    L = 4.0

    def perch_arm(t):
        hy = hold(t, [(0.0, 0.0), (0.7, 0.0), (0.85, 30.0), (1.8, 30.0), (2.0, -25.0), (3.2, -25.0), (3.4, 0.0),
                      (4.0, 0.0)])
        bal = math.sin(math.pi * max(0.0, min(1.0, (t - 2.4) / 0.5))) if 2.4 <= t <= 2.9 else 0.0
        return add(perch(PERCH_PITCH + 4), r("neck", 0, hy * 0.3, 0), r("head", 0, hy * 0.7, 0), toes_curl(26),
                   both("wing_*", 0, -14 * bal, 20 * bal), breathe(t, L), blink(t, (1.2, 3.6)))
    A["perch_arm"] = {"length": L, "loop": True, "tracks": sampled(L, perch_arm, fps=24)}

    # ---- screech: wings half open and raised, neck thrust up and forward, the bill gaping wide, shaking with the call
    L = 1.2

    def screech(t):
        a = ease(t / 0.2) * (1.0 - ease((t - 0.9) / 0.3))
        sh = math.sin(2 * math.pi * t * 9) * a * (1 if 0.25 < t < 0.9 else 0)
        return add(perch(PERCH_PITCH - 6 * a, tuck=1.0 - 0.5 * a), both("wing_*", 0, -10 * a, 22 * a),
                   prims(0.5 * a), r("neck", -16 * a, 0, 0), r("head", -22 * a + sh * 2, 0, 0),
                   r("jaw", 46 * a), r("beak", -6 * a), tail_fan(1.0 + 0.6 * a), r("tail", -6 * a))
    A["screech"] = {"length": L, "loop": False, "tracks": sampled(L, screech, fps=24, loop=False)}

    # ---- feed: head down to the chicks, tearing and offering, twice
    L = 1.6

    def feed(t):
        a = ease(t / 0.3) * (1.0 - ease((t - 1.3) / 0.3))
        tear = math.sin(2 * math.pi * t * 2.5) * a
        return add(perch(PERCH_PITCH - 18), r("neck", 34 * a + 6 * tear), r("head", 22 * a - 8 * tear),
                   r("jaw", 14 * max(0.0, tear)), both("wing_*", 0, -6 * a, -8 * a))
    A["feed"] = {"length": L, "loop": False, "tracks": sampled(L, feed, fps=24, loop=False)}

    # ---- mantle: landed on a kill. Hunched low over it, wings spread out and down round it like a cloak, tail
    # fanned, head low and turning to glare, the bill opening in threat; then it tears twice.
    L = 2.4

    def mantle(t):
        a = ease(t / 0.25) * (1.0 - ease((t - 2.05) / 0.35))
        hy = hold(t, [(0.0, 0.0), (0.4, 0.0), (0.55, 34.0), (1.0, 34.0), (1.15, -30.0), (1.5, -30.0), (1.65, 0.0),
                      (2.4, 0.0)])
        tear = max(0.0, math.sin(2 * math.pi * (t - 1.6) * 2.0)) if 1.6 < t < 2.1 else 0.0
        return add(perch(PERCH_PITCH - 30 * a, tuck=1.0 - 0.78 * a), both("wing_*", 6 * a, -8 * a, -22 * a),
                   both("hand_*", 0, 0, -18 * a), prims(1.0 * a), tail_fan(1.0 + 0.8 * a), r("tail", -8 * a),
                   r("neck", 22 * a + 10 * tear, hy * 0.4, 0), r("head", -6 * a + 6 * tear, hy * 0.6, 0),
                   r("jaw", 26 * a * (1 if 0.5 < t < 1.5 else 0.3) + 12 * tear), toes_curl(30 * a))
    A["mantle"] = {"length": L, "loop": False, "tracks": sampled(L, mantle, fps=24, loop=False)}

    for name, clip in A.items():
        if name in ("flap", "soar", "stoop", "strike", "carry", "sit"):
            clip["grounded"] = False
        elif not clip.pop("_nolock", False):
            clip["_lock"] = {"lift": None}
    return A


# ======================================================================= the chick
C0 = np.array([0.0, 4.0, 0.0])
C_HEAD_AT = C0 + np.array([0, 3.0, 2.0])
C_HC = C_HEAD_AT + np.array([0, 2.5, 0.5])
C_HEAD = (6, 5, 5)
C_FZ = C_HC[2] + C_HEAD[2] / 2                    # the face
C_EYE_Y = C_HC[1] + 0.5                           # eye centre


def chick_mats():
    MAT.clear()
    MAT.update({
        # layered grey down on the back and flanks, a pale bib on the breast and belly
        "down_body": dict(ramp="down", tone=4, plume="down", salt="cdown", zones=[
            ("down", 5, lambda w, l, h, n: n[2] > 0.6 or n[1] < -0.6),
            ("down", 5, lambda w, l, h, n: side(n) and w[2] > 1.0 and w[1] < C0[1] + 1.5),
            ("down", 3, lambda w, l, h, n: n[2] < -0.6 and w[1] > C0[1] + 1.5),
            ("down", 3, lambda w, l, h, n: n[1] > 0.6 and w[2] < 0)]),
        # a pale, flat face under a grey cap, a grey brow over each forward-facing eye, the yellow gape
        "down_head": dict(ramp="down", tone=5, plume="down_s", salt="chead", zones=[
            ("yellow", 4, lambda w, l, h, n: side(n) and C_EYE_Y - 2 <= w[1] < C_EYE_Y - 1.5 and w[2] > C_FZ - 1.5),
            ("yellow", 2, lambda w, l, h, n: side(n) and C_EYE_Y - 2.5 <= w[1] < C_EYE_Y - 2 and w[2] > C_FZ - 1),
            ("down", 2, lambda w, l, h, n: n[2] > 0.6 and C_EYE_Y + 1 <= w[1] < C_EYE_Y + 1.5 and abs(w[0]) > 0.5,
             None),
            ("down", 6, lambda w, l, h, n: n[2] > 0.6, None),
            ("down", 3, lambda w, l, h, n: n[1] > 0.6 or n[2] < -0.6 or (side(n) and w[1] > C_EYE_Y + 1.5)),
            ("down", 6, lambda w, l, h, n: side(n) and w[2] > C_FZ - 1.5)]),
        "crest": dict(ramp="down", tone=4, plume="down_s", lit=(1, 0)),
        "down_wing": dict(ramp="down", tone=3, plume="down_s", salt="cwing",
                          zones=[("down", 4, lambda w, l, h, n: l[1] > h[1] - 1)]),
        "down_leg": dict(ramp="down", tone=5, plume="down_s", ao=[lambda w, l, h, n: -1 if l[1] > h[1] - 0.5 else 0]),
        "cere": dict(ramp="yellow", tone=5, grad=False),
        "cbeak": dict(ramp="chickbill", tone=2, grad=False, lit=(1, -1),
                      fx=lambda c: 2 if c.n[1] > 0.6 and c.i == 1 else 0),
        "cbeak_tip": dict(ramp="chickbill", tone=2, grad=False, lit=(1, 0),
                          fx=lambda c: 1 if yfrac(c) > 0.7 else -1 if yfrac(c) < 0.3 else 0),
        "cjaw": dict(ramp="yellow", tone=4, grad=False),
        "skin": dict(ramp="yellow", tone=4, grad=False),
        "toe": dict(ramp="yellow", tone=5, grad=False, lit=(1, 0), fx=fx_scutes(2, 2)),
    })


def build_chick():
    global R
    R = Rig(DENSITY, bone_style="card")
    BOXINFO.clear()
    chick_mats()
    R.bone("body", None, at=C0)
    box("torso", "body", [7, 6, 7], "plume_down_body", at=C0, offset=(0, 0.5, 0))
    box("head", "torso", list(C_HEAD), "plume_down_head", at=C_HEAD_AT, offset=(0, 2.5, 0.5))
    box("crest", "head", [2, 1, 2], "plume_crest", centre=(0, C_HC[1] + C_HEAD[1] / 2 + 0.5, C_HC[2] - 0.5))
    box("cere", "head", [2, 1, 1], "plume_cere", centre=(0, C_EYE_Y - 1.0, C_FZ + 0.5))
    box("beak", "head", [2, 1, 1], "plume_cbeak", at=(0, C_EYE_Y - 1.5, C_FZ), offset=(0, -0.5, 0.5))
    box("beak_hook", "beak", [2, 2, 1], "plume_cbeak_tip", rel=(0, 0.0, 1.0), offset=(0, -1.0, 0.5))
    box("jaw", "head", [2, 1, 1], "plume_cjaw", at=(0, C_EYE_Y - 2.5, C_FZ), offset=(0, -0.5, 0.5))
    for s, n in SIDES:
        ak = grid_card([[("down", 3), ("ink", 2), ("ink", 2), ("down", 3)], [("ink", 2), ("down", 7), ("ink", 0), ("ink", 2)],
                         [("ink", 2), ("ink", 0), ("ink", 0), ("ink", 1)], [("down", 3), ("ink", 1), ("ink", 1), ("down", 3)]])
        # both eyes on the face, looking forward like an owlet's, either side of the bill
        card(f"eye_{n}", "head", "xy", ak if s > 0 else mirror_card(ak), centre=(s * 1.98, C_EYE_Y, C_FZ + 0.02))
        box(f"wing_{n}", "torso", [1, 4, 4], "plume_down_wing", at=C0 + np.array([s * 3.5, 2.5, 0.5]),
            offset=(s * 0.5, -1.5, -1.0), rot=(0, 0, s * 8))
        HIP = C0 + np.array([s * 1.5, -1.5, 0.5])
        box(f"thigh_{n}", "torso", [2, 2, 2], "plume_down_leg", at=HIP, offset=(0, -0.5, 0))
        R.bone(f"foot_{n}", f"thigh_{n}", at=HIP + (0, -2.0, 0))
        box(f"shank_{n}", f"foot_{n}", [1, 1, 1], "plume_skin", rel=(0, 0.5, 0))
        for k, ya in enumerate((-24.0, 0.0, 24.0)):
            box(f"toe_{n}{k}", f"foot_{n}", [1, 1, 2], "plume_toe", rel=(s * (k - 1) * 0.4, -0.5 + 0.04 * (k == 1), 0.25),
                rot=MR((0, ya, 0), s), offset=(0, 0, 1.0))
    return R


def chick_styles():
    st = {f"plume_{k}": {"ramp": v["ramp"], "tone": v["tone"], "light": 0, "rim": FLAT} for k, v in MAT.items()}
    st["card"] = {"ramp": "down", "tone": 3, "light": 0, "rim": FLAT}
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
        return add(r("head", -16 - 6 * o, 0, 0), r("jaw", 34 * o), r("body", -8),
                   both("wing_*", 0, -10, 26 + 24 * math.sin(ph * 6)), {"body": {"p": [0, 0.4 * abs(math.sin(ph * 3)), 0]}})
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
    paint_boxes()
    adult = spec_for("Eagle", "The Winterworks eagle: a big, fierce bald-eagle-like raptor. Dark chocolate plumage with "
                     "a white head, neck and wedge tail, a heavy overhanging brow over deep-set pale yellow eyes, a "
                     "massive hooked yellow bill, broad shoulders, long broad wings of layered covert, secondary and "
                     "fingered primary planes, thick feathered trousers over big yellow feet and black talons. "
                     "Hand-painted Minecraft-style texture at two texels a pixel (32x pack density).", R.P, styles(), adult_anims(),
                     {"tris": 2400, "colors": 64})
    feet = [p["id"] for p in R.P if p["id"].startswith(("toe_", "hallux_", "talon_"))]
    finish(adult, os.path.join(ROOT, "examples", "eagle.json"), feet=feet)
    build_chick()
    paint_boxes()
    chick = spec_for("Eagle Chick", "A downy eaglet: grey-white down in big clean shapes, a big head, a dark hooked "
                     "beak with a yellow gape, wing buds and big yellow feet. Vanilla-style texture, Minecraft pixel "
                     "units, two texels a pixel.", R.P, chick_styles(), chick_anims(), {"tris": 900, "colors": 32})
    cfeet = [p["id"] for p in R.P if p["id"].startswith("toe_")]
    finish(chick, os.path.join(ROOT, "examples", "eagle_chick.json"), feet=cfeet)


if __name__ == "__main__":
    main()
