"""Shared palettes, card-art generators and pattern stamps for the detailed Winterworks "Tides & Treasures" creatures
(round 3: the detailed density-2 designs, restored from the first Tides & Treasures models and extended).

Used by anglerfish.py, anglerfish_male.py, lionfish.py and whale.py (all in this folder; the round-5 sea turtles,
sea_turtle.py, were removed in round 6: turtles look like vanilla's again). Builds on end_kit.py (the Rig, pose
timelines, curve canvas, round-eye generators) and sea_life_kit.py (markings in world space: `marks`, `keep_names`).

Card art is generated: outlines are closed Catmull-Rom curves (organic shapes are curves), fin rays are traced curves
from a root, torn fin edges are notches cut between the rays. `face_stamp` paints a pattern defined in a part's own
coordinates (radial shell stripes, turtle scutes) onto a box face as a stamp, so markings line up across neighbouring
boxes. Characters left out of a style's `art_key` / a stamp's `key` are painted by the style's layers and brush.

**Eyes are painted flat on the head** (ROUND_2.md section 0): never a box sticking out. `flat_eye` stamps a round eye
(a dark lid ring, an iris, a pupil, a catch-light) onto a part's side faces at a point given in world coordinates;
`eye_l` / `eye_r` stay as empty bones at the painted eyes for the mod's code.

Units are Minecraft pixels (16 per block). lowpix axes: Y up, the model faces +Z, ground at y = 0, "left" is +X.
Box face images (lowpix.geometry.BOX_FACES): `front` (+Z) image-right is +X; `right` (+X) image-right is -Z; `left`
(-X) image-right is +Z; `back` (-Z) image-right is -X; `top` image-right +X, image-down +Z; `bottom` image-right +X,
image-down -Z. Image-up is world-up on the four sides.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_kit import (LR, M, MR, ROOT, Canvas, Rig, abs_track, add, aim, chain_pose, clamp, claws,  # noqa: E402,F401
                     cycle, dump, euler, eyeball, ground_lock, in_disc, iris_card, jitter, keys, lid_frame, limb,
                     locks, mirror_art, osc, paint_iris, pos, pupil_for, r, rest_on_ground, ring, rot_matrix, sc,
                     shake, snap, spikes, spin, tatters, timeline, toward, wave)
from sea_life_kit import combine, keep_names, marks, smooth_field  # noqa: E402,F401

# ======================================================================= palettes (darkest first, hue-shifted)
OCEAN_RAMPS = {
    # anglerfish: velvety near-black deep-sea skin, warm brown-violet lights
    "abyss": ["#060408", "#0c080f", "#130d17", "#1b1320", "#241a29", "#2e2133", "#3a2a3e", "#47344a", "#563f57",
              "#664b65", "#785a74"],
    # the inside of a mouth: dark wine red
    "maw": ["#110408", "#1d080e", "#2c0c16", "#3e121f", "#521929", "#682234", "#802d40", "#9a3b4e"],
    # needle teeth, glassy pale ivory with blue-grey shadows
    "tooth": ["#2f353c", "#4f5960", "#7b878d", "#a9b5b8", "#d2dcdb", "#eef4f1", "#fbfdfb"],
    # milky deep-sea eyes
    "milk": ["#141b24", "#28333f", "#44525e", "#66767f", "#8c9ba2", "#b4c2c6", "#d9e4e5", "#f2f8f8"],
    # coral red (lionfish), deep maroon shadows to salmon lights
    "coral": ["#22050a", "#3a0b10", "#561314", "#741d18", "#93291d", "#b13a24", "#c9502e", "#dc6c3e", "#ea8d58",
              "#f4ae7c"],
    # cream: lionfish stripes, nautilus shell ground, turtle plastron edges
    "cream": ["#4a3e33", "#6b5d4e", "#8d7e6c", "#ae9f8b", "#cbbea9", "#e2d8c5", "#f2ecdd", "#fcf9f0"],
    # rust: nautilus tiger stripes
    "rust": ["#250b06", "#3e130a", "#5c1f0f", "#7d2e15", "#9c401b", "#b75522", "#cc6e30", "#dd8a45"],
    # nautilus flesh: tentacles, siphon, the soft body
    "flesh": ["#2e1c14", "#4a2e1f", "#6a442c", "#8b5c3b", "#aa774d", "#c49364", "#d9b083", "#eacda6", "#f7e7cc"],
    # nautilus hood: brown leather with pale blotches (painted with cream)
    "hood": ["#170e0a", "#271811", "#3a2519", "#4f3423", "#66452f", "#7f593d", "#98704f", "#b18a66"],
    # gold-brown irises (nautilus, turtles)
    "amber": ["#1d1004", "#352008", "#52330c", "#714a12", "#92651b", "#b38328", "#cfa13d", "#e6c15e", "#f6df8e"],
    # sea turtle skin: olive-grey leather
    "olive": ["#0e110b", "#191d13", "#252b1b", "#333b25", "#424b2f", "#535d3a", "#657047", "#798456", "#8e9868",
              "#a5ad7e", "#bcc297"],
    # sea turtle carapace: tortoiseshell amber with dark streaks
    "tortoise": ["#110a04", "#1f1308", "#311e0c", "#452a10", "#5b3815", "#72481b", "#8a5a22", "#a26d2c", "#b98239",
                 "#cd984b", "#dfb064", "#edc985"],
    # plastron: pale straw yellow
    "straw": ["#3d3520", "#5a4f2e", "#7a6d3f", "#9a8d53", "#b8ac6b", "#d1c687", "#e5dca7", "#f3edc9"],
    # beaks and claws: dark horn
    "horn": ["#0f0d08", "#1d1910", "#2d2718", "#403722", "#55492e", "#6c5d3c", "#85744c", "#9f8c5f"],
    # whale hide: deep blue-grey
    "whale": ["#070c13", "#0c131d", "#121b28", "#192434", "#212e41", "#2a384e", "#34445c", "#3f506a", "#4b5d78",
              "#586a86", "#677a94", "#7889a2", "#8c9cb2"],
    # whale belly and fluke undersides: pale grey with a blue cast
    "belly": ["#2c3440", "#414b58", "#58636f", "#717c88", "#8b96a1", "#a6afb8", "#c0c8ce", "#d8dee2", "#eef1f3"],
    # the inside of the whale's mouth
    "gum": ["#1f0b10", "#34121a", "#4c1b26", "#672633", "#813343", "#9b4553", "#b45b66", "#ca757d"],
    # baleen plates: dark horn with a pale fringe
    "baleen": ["#100e0c", "#1d1915", "#2c2620", "#3d352c", "#50463a", "#655a4b", "#7d705e", "#968874"],
    # barnacles: chalky cream-grey
    "barnacle": ["#24211c", "#3a362e", "#545045", "#706b5e", "#8f8978", "#ada793", "#c9c3ae", "#e1dccb", "#f2efe3"],
    # elder guardian: pale, weathered prismarine stone
    "elder": ["#11171a", "#1a2326", "#253033", "#313e40", "#3e4d4d", "#4d5c5b", "#5e6d6a", "#717f7a", "#86938c",
              "#9da8a0", "#b5beb4", "#cdd4c9", "#e4e8de"],
    # elder guardian accents: the old guardian's faded mauve
    "mauve": ["#1f1420", "#2f1e31", "#412a43", "#553857", "#6b4a6c", "#835e83", "#9c769b", "#b591b3", "#cdaecb"],
    # sea growth: dark kelp green
    "algae": ["#0b1610", "#122218", "#1a3021", "#233f2b", "#2e4f35", "#3a6040", "#47714b"],
    # the whites of big eyes: warm, a little bloodshot in the shadows
    "sclera": ["#25201d", "#3d3630", "#5a5148", "#7a7064", "#9b9183", "#bab1a3", "#d6cfc2", "#ece7dd", "#faf8f2"],
    # saddles: leather and brass
    "leather": ["#1d110b", "#311c12", "#472918", "#5e3720", "#77472a", "#915a36", "#a96d42", "#c08453"],
    "brass": ["#2c1d08", "#4d3410", "#74501a", "#9a6e26", "#bf8e37", "#dcae52", "#f2cf7a", "#fff0b8"],
    "cloth": ["#081a24", "#0d2b3b", "#133e53", "#1b536c", "#246a85", "#30839d", "#409db4", "#5bb6c8", "#80cdd9"],
    "pupil": ["#040406", "#0a0a0e", "#131318"],
}
# glow ramps are kept apart from every body ramp: the exporter puts exactly the texels of a glow ramp's colours into
# <name>_glow.png
GLOW_RAMPS = {
    # bioluminescence: ink teal to cyan-white (the anglerfish lure, the Angler Light)
    "lureglow": ["#04262d", "#073c47", "#0a5966", "#0f7c88", "#19a3ac", "#36c8cc", "#76e5e2", "#b9f7f1", "#ecfffc"],
    # prismarine magic: the elder guardian's iris and seams
    "prism": ["#0b2a26", "#0f4239", "#145f50", "#1c7f68", "#2aa184", "#45c3a2", "#77dfc2", "#b5f3e0", "#eafff8"],
}


def ramps(*names, **extra):
    out = {}
    for n in names:
        out[n] = OCEAN_RAMPS[n] if n in OCEAN_RAMPS else GLOW_RAMPS[n]
    out.update(extra)
    return out


LIGHT = {"dir": [-0.45, 1.0, 0.6], "strength": 0.8, "gradient": 0.5, "ao": 0.5, "ao_height": 6.0}
GLOSS = {"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 1, "density": 0.45,
         "shift": 1.6}


# ======================================================================= face stamps from a pattern in part space
def face_grid(size, face, density):
    """Texel-centre coordinates (H x W x 3, relative to the box centre, part axes) of one face of a box `size`,
    laid out like the face image (row 0 at the image top)."""
    w, h, d = (float(s) for s in size)
    hx, hy, hz = w / 2, h / 2, d / 2
    if face in ("front", "back"):
        W, H = int(round(w * density)), int(round(h * density))
    elif face in ("left", "right"):
        W, H = int(round(d * density)), int(round(h * density))
    else:
        W, H = int(round(w * density)), int(round(d * density))
    u = (np.arange(W) + 0.5) / W          # 0..1 left to right in the image
    v = (np.arange(H) + 0.5) / H          # 0..1 top to bottom
    U, V = np.meshgrid(u, v)
    P = np.zeros((H, W, 3))
    if face == "front":
        P[..., 0], P[..., 1], P[..., 2] = -hx + U * w, hy - V * h, hz
    elif face == "back":
        P[..., 0], P[..., 1], P[..., 2] = hx - U * w, hy - V * h, -hz
    elif face == "right":                 # +X
        P[..., 0], P[..., 1], P[..., 2] = hx, hy - V * h, hz - U * d
    elif face == "left":                  # -X
        P[..., 0], P[..., 1], P[..., 2] = -hx, hy - V * h, -hz + U * d
    elif face == "top":
        P[..., 0], P[..., 1], P[..., 2] = -hx + U * w, hy, -hz + V * d
    elif face == "bottom":
        P[..., 0], P[..., 1], P[..., 2] = -hx + U * w, -hy, hz - V * d
    return P


def face_stamp(size, face, density, fn, centre=(0, 0, 0)):
    """A stamp (rows of chars, '.' = leave the painted texel) for one face: fn(x, y, z) -> char, evaluated at every
    texel centre in the caller's frame (the box centre is at `centre` in that frame)."""
    P = face_grid(size, face, density) + np.array(centre, float)
    rows = []
    for row in P:
        rows.append("".join(fn(float(p[0]), float(p[1]), float(p[2])) for p in row))
    return rows


def pattern_stamps(size, density, fn, centre=(0, 0, 0), faces=("front", "back", "left", "right", "top", "bottom"),
                   key=None):
    """face_stamp for several faces, as a list of lowpix stamp dicts."""
    out = []
    for f in faces:
        st = {"face": f, "at": "top-left", "art": face_stamp(size, f, density, fn, centre)}
        if key:
            st["key"] = key
        out.append(st)
    return out


# ======================================================================= card art generators
def fan_fin(w, h, root, tips, seed=0, torn=0.0, scallop=0.35, ray="r", ray_tip="t", membrane="m", edge="e",
            band=None, band_every=3, spot=None, spots=0, ray_over=1.0):
    """A fin spread from a root: a membrane through the root and the ray tips (a closed Catmull-Rom curve, scalloped
    between the rays), rays traced as curves from the root to each tip ('r', the last texel past the membrane 't'),
    a lighter edge ring ('e'), optional banding along the rays (`band` every `band_every` texels: the lionfish's
    red-white rays), spots on the membrane (`spot`, `spots` of them) and torn notches (`torn`: the fraction of gaps
    between rays that get a ragged tear). Coordinates are texels, row 0 at the image top."""
    rng = random.Random(seed)
    c = Canvas(w, h)
    rx, ry = root
    # outline: the root, then each tip, with a scalloped dip between neighbouring tips
    pts = [(rx, ry)]
    prev = None
    for k, (tx, ty) in enumerate(tips):
        if prev is not None:
            mx, my = (prev[0] + tx) / 2, (prev[1] + ty) / 2
            # pull the gap point toward the root (scallop)
            pts.append((mx + (rx - mx) * scallop * rng.uniform(0.7, 1.2), my + (ry - my) * scallop * rng.uniform(0.7, 1.2)))
        pts.append((tx, ty))
        prev = (tx, ty)
    c.shape(pts, membrane, jitter=0.2, seed=seed)
    for x, y in c.edge(membrane, edge):
        pass
    # torn notches: cut a ragged wedge into some gaps
    if torn > 0:
        for k in range(len(tips) - 1):
            if rng.random() > torn:
                continue
            (ax, ay), (bx, by) = tips[k], tips[k + 1]
            mx, my = (ax + bx) / 2 + rng.uniform(-0.8, 0.8), (ay + by) / 2 + rng.uniform(-0.8, 0.8)
            depth = rng.uniform(0.25, 0.55)
            ex, ey = mx + (rx - mx) * depth, my + (ry - my) * depth
            c.shape([(mx - (bx - ax) * 0.16, my - (by - ay) * 0.16), (ex, ey), (mx + (bx - ax) * 0.16,
                                                                               my + (by - ay) * 0.16),
                     (mx + (mx - ex) * 0.6, my + (my - ey) * 0.6)], ".")
        for x, y in c.edge(membrane, edge):
            pass
    if spot and spots:
        for _ in range(spots):
            k = rng.uniform(0.15, 0.9)
            t = rng.choice(tips)
            sx, sy = rx + (t[0] - rx) * k + rng.uniform(-1.5, 1.5), ry + (t[1] - ry) * k + rng.uniform(-1.5, 1.5)
            c.ellipse(sx, sy, rng.uniform(0.6, 1.1), rng.uniform(0.6, 1.1), spot, where=membrane)
    # rays
    for k, (tx, ty) in enumerate(tips):
        L = math.hypot(tx - rx, ty - ry)
        bend = rng.uniform(-0.06, 0.06) * L
        nx, ny = -(ty - ry) / max(L, 1e-6), (tx - rx) / max(L, 1e-6)
        mid = ((rx + tx) / 2 + nx * bend, (ry + ty) / 2 + ny * bend)
        ex, ey = rx + (tx - rx) * ray_over, ry + (ty - ry) * ray_over
        c.curve([(rx, ry), mid, (ex, ey)], ray)
        if band:
            # alternate bands along the ray: walk the drawn ray texels by distance from the root
            for y in range(h):
                for x in range(w):
                    if c.g[y][x] == ray:
                        dd = math.hypot(x + 0.5 - rx, y + 0.5 - ry)
                        if int(dd / band_every) % 2:
                            c.g[y][x] = band
        c.put(math.floor(ex), math.floor(ey), ray_tip)
    return c.rows()


def ragged_fin(w, h, seed=0, rays=6, root_side="bottom", torn=0.5, **kw):
    """A dorsal or anal fin standing on (or hanging from) its base edge: rays fanning back from the front of the base,
    a ragged membrane between them."""
    rng = random.Random(seed)
    if root_side == "bottom":
        root = (w * 0.22, h - 0.5)
        tips = []
        for k in range(rays):
            u = k / max(rays - 1, 1)
            ang = math.radians(100 - 85 * u)            # from up-and-forward round to backward
            L = (h - 1) * (0.75 + 0.3 * math.sin(math.pi * (0.25 + 0.6 * u))) * rng.uniform(0.85, 1.05)
            tips.append((root[0] - math.cos(ang) * L * 0.2 + u * (w * 0.78), root[1] - math.sin(ang) * L))
        tips.append((w - 0.5, h - 1.0))
    else:
        root = (w * 0.22, 0.5)
        tips = []
        for k in range(rays):
            u = k / max(rays - 1, 1)
            L = (h - 1) * (0.7 + 0.3 * math.sin(math.pi * u)) * rng.uniform(0.85, 1.05)
            tips.append((root[0] + u * (w * 0.75), root[1] + L))
        tips.append((w - 0.5, 1.0))
    return fan_fin(w, h, root, tips, seed=seed, torn=torn, **kw)


def halo(d, rings=("1", "2", "3", "4", "5"), core=None, rays=0, seed=0):
    """A soft round glow d texels across, as concentric rings: `rings[0]` the faint outer ring ... `rings[-1]` the
    bright inner ring, `core` (optional) the centre. Drawn into the glow pass only, it reads as a soft halo. `rays`:
    faint streaks of the second ring out into the first (a twinkle)."""
    c = Canvas(d, d)
    cx = cy = d / 2.0
    n = len(rings)
    rng = random.Random(seed)
    for y in range(d):
        for x in range(d):
            t = math.hypot(x + 0.5 - cx, y + 0.5 - cy) / (d / 2.0)
            if t > 1.0:
                continue
            # rings are thinner toward the centre: tone grows like 1 - t^0.7
            k = min(n - 1, int((1.0 - t ** 0.8) * n))
            c.g[y][x] = rings[k]
    if core:
        c.disc(cx, cy, max(1.5, d * 0.12), core)
    for _ in range(rays):
        a = rng.uniform(0, 2 * math.pi)
        for s in np.linspace(0.4, 0.95, 8):
            x, y = cx + math.cos(a) * s * d / 2, cy + math.sin(a) * s * d / 2
            if c.get(int(x), int(y)) == rings[0]:
                c.put(x, y, rings[1])
    return c.rows()


def needles(w, h, every=2, seed=0, ch="y", tip="Y", up=True, minlen=0.35, inward=0.0):
    """A row of long needle teeth (one texel wide) of uneven length standing up from the bottom row (`up`) or
    hanging from the top row; the tips are a separate char. `inward` leans them (texels per texel of height)."""
    rng = random.Random(seed)
    rows = [["."] * w for _ in range(h)]
    for x in range(0, w, every):
        if rng.random() < 0.15:
            continue
        L = max(2, int(round(h * rng.uniform(minlen, 1.0))))
        lean = inward * rng.uniform(0.5, 1.2) * (1 if x < w / 2 else -1)
        for k in range(L):
            xx = int(round(x + lean * k))
            yy = (h - 1 - k) if up else k
            if 0 <= xx < w:
                rows[yy][xx] = tip if k >= L - 1 else ch
    return ["".join(r) for r in rows]


def tentacle_tuft(w, h, n, seed=0, root=None, spread=1.0, body="f", tip="t", shade="s", droop=0.4):
    """Many fine tentacles fanning from a root (a nautilus's cirri): curved one-texel strands, lighter at the tips."""
    rng = random.Random(seed)
    c = Canvas(w, h)
    rx, ry = root if root else (w / 2.0, 0.5)
    for k in range(n):
        u = (k + 0.5) / n
        ang = math.radians(-60 + 120 * u) * spread
        L = (h - 1) * rng.uniform(0.6, 1.0)
        ex = rx + math.sin(ang) * L * (w / max(h, 1)) * 0.9
        ey = ry + math.cos(ang) * L
        mx = (rx + ex) / 2 + rng.uniform(-1.2, 1.2)
        my = (ry + ey) / 2 - droop * rng.uniform(0, 1.5)
        c.curve([(rx + rng.uniform(-1, 1), ry), (mx, my), (ex, ey)], body if k % 3 else shade)
        c.put(ex, ey, tip)
    return c.rows()


def barnacle_cluster(w, h, seed=0, n=None, shell="b", lit="B", hole="o", rim="r"):
    """A cluster of barnacles seen from above or the side: little volcano cones (a lit rim, a dark hole)."""
    rng = random.Random(seed)
    c = Canvas(w, h)
    n = n or max(2, int(w * h / 14))
    placed = []
    for _ in range(n * 4):
        if len(placed) >= n:
            break
        d = rng.choice((3, 3, 4, 4, 5))
        x, y = rng.uniform(d / 2, w - d / 2), rng.uniform(d / 2, h - d / 2)
        if any(math.hypot(x - px, y - py) < (d + pd) * 0.42 for px, py, pd in placed):
            continue
        placed.append((x, y, d))
    for x, y, d in placed:
        cx = math.floor(x) + 0.5 if d % 2 else float(round(x))
        cy = math.floor(y) + 0.5 if d % 2 else float(round(y))
        for yy in range(c.h):
            for xx in range(c.w):
                if in_disc(xx, yy, cx, cy, d):
                    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
                    if in_disc(xx, yy, cx, cy, max(1, d - 3 + (d % 2))) and d >= 4:
                        c.g[yy][xx] = hole
                    elif dx + dy < -0.5:
                        c.g[yy][xx] = lit
                    elif dx + dy > 1.0:
                        c.g[yy][xx] = rim
                    else:
                        c.g[yy][xx] = shell
        if d == 3:
            c.g[int(cy)][int(cx)] = hole
    return c.rows()


def small_eye(d, look=(0.0, 0.0), lid="L"):
    """A small round eye d x d texels for a stamp: a dark lid ring, the eye, a round iris and pupil with a
    catch-light (obsidian_kit.eyeball keys: L lid, k crease, u lash, l lower lid, d/s/S eyeball, o/i/I/J/c iris,
    p pupil, q pupil edge, W/w catch-lights)."""
    return eyeball(d, d, d - 2, d - 2, iris=max(3, d - 4), look=look, lid_shade=1, lid=lid)


def round_eye(d, pupil=None, ring="k", iris="i", mid="I", lit="J", hole="p", glint="W", corner=".", look=(0, 0)):
    """A small round eye d texels across for a box face: a dark ring (`ring`) round a round iris (darker at the top
    `iris`, `mid`, lit low `lit`), a round pupil (`pupil` texels, default about 0.4 d; 3 gets half-dark corners) and a
    catch-light (`glint`) on the pupil's upper-left edge. Texels outside the disc are `corner` ('.' keeps the face's
    paint). `look` shifts the pupil (texels)."""
    rows = [[corner] * d for _ in range(d)]
    cx = cy = d / 2.0
    if pupil is None:
        pupil = int(round(0.45 * (d - 2)))
        if (pupil - d) % 2:
            pupil = pupil + 1 if d % 2 else pupil - 1
    p = max(1, pupil)
    px, py = cx + look[0], cy + look[1]
    for y in range(d):
        for x in range(d):
            if not in_disc(x, y, cx, cy, d):
                continue
            if not in_disc(x, y, cx, cy, d - 2):
                rows[y][x] = ring
                continue
            dx, dy = x + 0.5 - px, y + 0.5 - py
            if in_disc(x, y, px, py, p):
                rows[y][x] = hole
            elif p == 3 and abs(dx) < 1.6 and abs(dy) < 1.6:
                rows[y][x] = ring
            else:
                rows[y][x] = iris if dy < -0.6 else (lit if dy > 0.6 else mid)
    holes = sorted(((x + y, y, x) for y in range(d) for x in range(d) if rows[y][x] == hole))
    if holes:
        _, gy, gx = holes[0]
        rows[gy][gx] = glint
    return ["".join(r) for r in rows]


def check(art):
    w = len(art[0])
    assert all(len(r) == w for r in art), "art rows differ in length"
    return art


# ======================================================================= rounded masses from nested boxes
def _q(v, density):
    return max(1.0 / density, round(float(v) * density) / density)


def rounded(R, id, parent, size, style, centre, cut=(0.72, 0.84), skip=(), styles=None, steps=3, **kw):
    """A rounded mass from nested boxes (Minecraft entity models are cuboids): the named core is full width but cut
    in height and depth; `<id>_y` is full height, `<id>_z` full depth, and with steps=4 `<id>_m` (about 0.92 of every
    side) fills the corners for a rounder, octagon-like profile. Every axis gets different sizes, so no two faces are
    coplanar (no z-fighting), and every edge reads as a stepped chamfer. `skip`: suffixes to leave out ('y', 'z',
    'm'). `styles`: per-suffix style overrides. Returns the core part."""
    W, H, D = size
    a, b = cut
    d = R.density
    dims = {"": (W, a * H, b * D), "y": (b * W, H, a * D), "z": (a * W, b * H, D)}
    if steps >= 4:
        m = (1.0 + b) / 2 + 0.02
        dims["m"] = (m * W, m * H, m * D)
    out = None
    for suf, (w, h, dd) in dims.items():
        if suf and suf in skip:
            continue
        sz = [_q(w, d), _q(h, d), _q(dd, d)]
        st = (styles or {}).get(suf, style)
        if not suf:
            out = R.part(id, parent, sz, st, centre=centre, **kw)
        else:
            R.part(f"{id}_{suf}", id, sz, st, centre=centre)
    return out


def fangs(w, h, every=3, seed=0, up=True, lean=0.0, minlen=0.4, skip=0.12, base="z", body="y", tip="Y"):
    """A row of curved needle fangs: two texels wide at the root ('z' the shaded half, 'y' the lit), one texel above,
    the top texel 'Y' (the glassy tip). `lean`: how far (texels) the tips curve sideways over the full height, toward
    the middle of the row; `up`: rooted on the bottom row (else hanging from the top)."""
    rng = random.Random(seed)
    rows = [["."] * w for _ in range(h)]
    x = rng.randrange(0, max(1, every))
    while x < w - 1:
        if rng.random() >= skip:
            L = max(3, int(round(h * rng.uniform(minlen, 1.0))))
            side = -1 if x > w / 2 else 1
            for k in range(L):
                u = k / max(L - 1, 1)
                xx = int(round(x + side * lean * rng.uniform(0.7, 1.0) * u * u))
                yy = (h - 1 - k) if up else k
                if not (0 <= xx < w):
                    continue
                if k >= L - 1:
                    rows[yy][xx] = tip
                elif u < 0.34 and xx + 1 < w:
                    rows[yy][xx] = body
                    rows[yy][xx + 1] = base
                else:
                    rows[yy][xx] = body
        x += every + rng.choice((0, 0, 1))
    return ["".join(r) for r in rows]


def soft_halo(d, levels="123456", seed=0):
    """A halo d texels across that thins out toward its rim: the inner rings solid and bright, the outer rings a
    sparse dither of dim texels, so it reads as a soft bloom in the additive glow pass and as a sparkle of light
    motes where it is drawn opaque."""
    c = Canvas(d, d)
    cx = cy = d / 2.0
    n = len(levels)
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    for y in range(d):
        for x in range(d):
            t = math.hypot(x + 0.5 - cx, y + 0.5 - cy) / (d / 2.0)
            if t > 1.0:
                continue
            fill = min(1.0, (1.0 - t) * 2.2) ** 1.4          # solid in the middle, sparse at the rim
            if (bayer[y % 4][x % 4] + 0.5) / 16.0 > fill:
                continue
            k = min(n - 1, int((1.0 - t) ** 0.9 * n))
            c.g[y][x] = levels[k]
    return c.rows()


# ======================================================================= flat painted eyes
def flat_eye(R, pid, centre, art, key, inner=None, faces=("left", "right")):
    """Paint a round eye flat onto the side faces of part `pid`: `art` (rows of chars, d x d texels, row 0 at the
    top, column 0 at the eye's front edge: the same anatomy on both sides) centred at the world point `centre`
    (x is the side's |x|, y up, z forward). Only faces at |x| >= `inner` (default: |centre x|) get it, so the eye
    lands on the outermost face: keep the whole eye inside that face. Returns the stamps."""
    cx, cy, cz = (float(v) for v in centre)
    d = R.density
    h, w = len(art), len(art[0])
    # the eye's top and front edges snap to the texel grid (box edges sit on whole texels)
    top, front = math.floor((cy + h / (2.0 * d)) * d + 0.5) / d, math.floor((cz + w / (2.0 * d)) * d + 0.5) / d
    lim = abs(cx) - 0.05 if inner is None else inner

    def fn(x, y, z, face):
        if face not in faces or abs(x) < lim:
            return "."
        row, col = math.floor((top - y) * d), math.floor((front - z) * d)
        if 0 <= row < h and 0 <= col < w:
            return art[row][col]
        return "."
    return marks(R, pid, fn, key, faces=faces)


def dot_eye(shine=False, dot="p", glint="W", size=1):
    """The round-4 eye (the user's words: "just single-pixel dot eyes"): one dark dot (`dot`, `size` x `size` texels:
    one pixel at the eye's scale on a high-density model), and optionally one texel of shine (`glint`) touching it at
    the upper front corner. No ring, iris, white, lid or brow. For flat_eye: column 0 is the eye's front, so the shine
    sits up and forward of the dot."""
    rows = [dot * size for _ in range(size)]
    if not shine:
        return rows
    return [glint + "." * size] + ["." + row for row in rows]


def disc_eye(d, iris=None, pupil=None, ring="k", outer="i", mid="I", lit="J", hole="p", glint="W", soft="w",
             rim=None, slit=False, look=(0.0, 0.0)):
    """A round eye d texels across, transparent ('.') outside: a dark lid ring (`ring`), an optional lighter rim of
    skin round it (`rim`, one texel outside the ring: the eye reads from further off), an iris `iris` texels across
    (default d - 2) darker at the top (`outer`), mid (`mid`), lit low where the light pools (`lit`); a round pupil
    (`pupil` texels, default about 0.45 of the iris) or a vertical slit (`slit`); a bright catch-light (`glint`) at
    the pupil's upper front edge with a softer one under it (`soft`). Column 0 is the eye's front (see flat_eye)."""
    D = d + (2 if rim else 0)
    rows = [["."] * D for _ in range(D)]
    c = D / 2.0
    ir = iris if iris is not None else d - 2
    pp = pupil if pupil is not None else max(1, int(round(ir * 0.45)))
    if not slit and (D - pp) % 2:            # a round pupil centred on the texel grid
        pp += 1
    px, py = c + look[0], c + look[1]
    for y in range(D):
        for x in range(D):
            if rim and in_disc(x, y, c, c, D) and not in_disc(x, y, c, c, d):
                rows[y][x] = rim
                continue
            if not in_disc(x, y, c, c, d):
                continue
            if not in_disc(x, y, c, c, ir):
                rows[y][x] = ring
                continue
            dx, dy = x + 0.5 - px, y + 0.5 - py
            if slit:
                inside = abs(dx) < max(0.5, pp / 2.0 * math.sqrt(max(0.0, 1 - (dy / (ir / 2.0)) ** 2)))
            else:
                inside = in_disc(x, y, px, py, pp)
            if inside:
                rows[y][x] = hole
            else:
                rows[y][x] = outer if dy < -ir * 0.18 else (lit if dy > ir * 0.18 else mid)
    # the catch-light: the frontmost of the top pupil texels (column 0 is the front), a soft one diagonally under it
    holes = [(y, x) for y in range(D) for x in range(D) if rows[y][x] == hole]
    if holes:
        gy, gx = min(holes, key=lambda t: (t[0] + t[1], t[1]))
        rows[gy][gx] = glint
        if gy + 1 < D and gx + 1 < D and rows[gy + 1][gx + 1] == hole and pp >= 3:
            rows[gy + 1][gx + 1] = soft
    return ["".join(r) for r in rows]


# ======================================================================= smooth hulls from tilted plates (round 4)
def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def hull_plate(R, id, parent, a0, b0, a1, b1, T, style, over=(1.0, 1.0), min_w=None, fit="avg", **kw):
    """A cuboid whose outer face runs from the edge a0-b0 (one ring station) to a1-b1 (the next), so a chain of them
    makes a smooth hull with no steps or stacked slabs: local x along the edge, local y outward, local z along the
    hull; `T` thick (inward); lengthened by `over` at each end so neighbouring rings overlap and a bent joint never
    opens a gap. Its width is the two edges' mean (`fit` "avg") or the wider one ("max": neighbours always overlap,
    so no gap opens at the wide end of a tapering segment). Sizes snap to whole texels (R.density). The edges must
    run counter-clockwise round the hull seen from the front (+Z), x right and y up. Returns the part, or None for a
    degenerate edge."""
    a0, b0, a1, b1 = (np.asarray(v, float) for v in (a0, b0, a1, b1))
    d = R.density
    w0, w1 = np.linalg.norm(b0 - a0), np.linalg.norm(b1 - a1)
    if max(w0, w1) < (min_w if min_w is not None else 1.0 / d):
        return None
    e = _unit((b0 - a0) + (b1 - a1)) if w0 + w1 > 1e-6 else np.array((1.0, 0, 0))
    m0, m1 = (a0 + b0) / 2, (a1 + b1) / 2
    ln = m1 - m0
    L = float(np.linalg.norm(ln))
    lz = _unit(ln - e * float(ln @ e))
    n = np.cross(lz, e)
    if n @ np.array((e[1], -e[0], 0)) < 0:          # the outward normal of a counter-clockwise edge is (dy, -dx)
        e = -e
        n = np.cross(lz, e)
    W = max(1.0 / d, round(((w0 + w1) / 2 if fit == "avg" else max(w0, w1)) * d) / d)
    Lt = max(1.0 / d, round((L + over[0] + over[1]) * d) / d)
    c = (m0 + m1) / 2 + lz * (over[1] - over[0]) / 2 - n * T / 2
    rot = euler(np.stack([e, n, lz], axis=1))
    return R.part(id, parent, [W, T, Lt], style, centre=c, wrot=rot, **kw)


def hull_ring(st, sides, p=2.0, phase=0.0):
    """The vertices (x, y) of a ring station, counter-clockwise from the right (x right, y up): `st` = (cx, cy, rx,
    ry_up, ry_down[, p_up[, p_down]]): a superellipse of exponent p (2 an ellipse, higher boxier), optionally another
    exponent for the upper and the lower half (a broad flat-topped head, a flat-bottomed rostrum)."""
    cx, cy, rx, ru, rd = st[:5]
    pu = st[5] if len(st) > 5 else p
    pd = st[6] if len(st) > 6 else pu if len(st) > 5 else p
    out = []
    for k in range(sides):
        a = 2 * math.pi * (k + phase) / sides
        c, s = math.cos(a), math.sin(a)
        e = pu if s > 0 else pd
        x = cx + rx * math.copysign(abs(c) ** (2.0 / e), c)
        y = cy + (ru if s > 0 else rd) * math.copysign(abs(s) ** (2.0 / e), s)
        out.append((x, y))
    return out


def ring_hull(R, prefix, stations, sides, T, style_of, parent_of, p=2.0, phase=0.5, over=(1.0, 1.0), skip=None,
              hide_edges=False, fit="avg"):
    """A smooth closed-ish hull through ring stations [(z, (cx, cy, rx, ry_up, ry_down[, p_up[, p_down]])), ...]
    (any order along z): one tilted plate per ring edge per segment, named `<prefix>_<i>_<k>` (segment i, edge k
    counted counter-clockwise from the right). `style_of(i, k, mid)` and `parent_of(i, k, mid)` pick each plate's
    style and parent (mid: the plate's mid point); `skip(i, k)` leaves plates out; `over` may be a function of the
    segment index (the plates of a hull's tip segment should not overshoot the tip); `hide_edges` drops the plates'
    thin edge faces; `fit` as in hull_plate. Returns the made part ids."""
    made = []
    over_of = over if callable(over) else (lambda i: over)
    for i in range(len(stations) - 1):
        (za, sa), (zb, sb) = stations[i], stations[i + 1]
        V0, V1 = hull_ring(sa, sides, p, phase), hull_ring(sb, sides, p, phase)
        for k in range(sides):
            if skip and skip(i, k):
                continue
            a0 = (V0[k][0], V0[k][1], za)
            b0 = (V0[(k + 1) % sides][0], V0[(k + 1) % sides][1], za)
            a1 = (V1[k][0], V1[k][1], zb)
            b1 = (V1[(k + 1) % sides][0], V1[(k + 1) % sides][1], zb)
            if za < zb:                     # keep each plate's local z running front to back consistently
                a0, b0, a1, b1 = a1, b1, a0, b0
            mid = tuple((np.array(a0) + b0 + a1 + b1) / 4)
            pl = hull_plate(R, f"{prefix}_{i}_{k}", parent_of(i, k, mid), a0, b0, a1, b1, T, style_of(i, k, mid),
                            over=over_of(i), fit=fit,
                            **({"hide": ["left", "right", "front", "back"]} if hide_edges else {}))
            if pl is not None:
                made.append(pl["id"])
    return made


def dot_marks(R, pids, dots, key, faces=("top",)):
    """Paint single texels at world points (rest pose): `dots` is [(point, char), ...]; each lands on the texel
    nearest its point among the given faces of parts `pids` (one point, one texel: a dot eye, its shine).
    Returns {char: (part id, face, row, col)}."""
    best = {}
    for pid in pids:
        p = next(q for q in R.P if q["id"] == pid)
        if p.get("shape") != "box":
            continue
        Rw, at = R.F[pid]
        off = np.array(p.get("offset", (0, 0, 0)), float)
        for f in faces:
            G = face_grid(p["size"], f, R.density)
            Wp = at + (G + off) @ Rw.T
            for pt, ch in dots:
                d = np.linalg.norm(Wp - np.asarray(pt, float), axis=2)
                i = np.unravel_index(int(np.argmin(d)), d.shape)
                if ch not in best or d[i] < best[ch][0]:
                    best[ch] = (float(d[i]), pid, f, int(i[0]), int(i[1]), d.shape)
    taken = set()
    out = {}
    for ch, (_, pid, f, row, col, shape) in sorted(best.items(), key=lambda kv: kv[1][0]):
        if (pid, f, row, col) in taken:
            continue
        taken.add((pid, f, row, col))
        art = [["."] * shape[1] for _ in range(shape[0])]
        art[row][col] = ch
        p = next(q for q in R.P if q["id"] == pid)
        p.setdefault("paint", {}).setdefault("stamps", []).append(
            {"face": f, "at": "top-left", "art": ["".join(r_) for r_ in art], "key": key})
        out[ch] = (pid, f, row, col)
    return out


def dot_eye_at(R, pids, point, key, n=2, dot="p", shine="W", toward=(0.0, 1.0, 0.6), out=None):
    """A dot eye at a world point on a hull of overlapping plates (round 4): an n x n block of `dot` texels on the
    top face of the plate that is outermost at the point (a ray from outside along `out`, default from the body's
    axis through the point, so a neighbouring plate never covers or smears it), and one `shine` texel touching the
    block on the side that points most `toward` (up and forward by default). Returns the part id painted."""
    pt = np.asarray(point, float)
    o = _unit(out if out is not None else (pt[0], 0.0, 0.0))
    best = None
    for pid in pids:
        p = next(q for q in R.P if q["id"] == pid)
        if p.get("shape") != "box":
            continue
        Rw, at = R.F[pid]
        off = np.array(p.get("offset", (0, 0, 0)), float)
        w, h, d_ = (float(v) for v in p["size"])
        ct = at + Rw @ (off + (0, h / 2, 0))
        npl = Rw[:, 1]
        den = float(o @ npl)
        if den < 0.2:
            continue
        t = float((ct - pt) @ npl) / den
        hit = pt + o * t
        u, v = float((hit - ct) @ Rw[:, 0]), float((hit - ct) @ Rw[:, 2])
        margin = min(w / 2 - abs(u), d_ / 2 - abs(v) - 0.25)         # plates overlap the next ring a little
        if margin < 0:
            continue
        # prefer the outermost plate with the dot well inside it (overlapping neighbours cover a plate's edges)
        score = t + (0.0 if margin > (n + 2.0) / R.density else -10.0 + margin)
        if best is None or score > best[0]:
            Wp = at + (face_grid(p["size"], "top", R.density) + off) @ Rw.T
            best = (score, p, "top", Wp, hit)
    _, p, f, Wp, pt = best
    H, Wd = Wp.shape[:2]
    # the block whose centre is nearest the point
    cands = [(np.linalg.norm(Wp[r0:r0 + n, c0:c0 + n].reshape(-1, 3).mean(0) - pt), r0, c0)
             for r0 in range(0, H - n + 1) for c0 in range(0, Wd - n + 1)]
    _, r0, c0 = min(cands)
    art = [["."] * Wd for _ in range(H)]
    for r_ in range(r0, r0 + n):
        for c_ in range(c0, c0 + n):
            art[r_][c_] = dot
    if shine:
        ctr = Wp[r0:r0 + n, c0:c0 + n].reshape(-1, 3).mean(0)
        tw = np.asarray(toward, float)
        ring_ = [(r_, c_) for r_ in range(r0 - 1, r0 + n + 1) for c_ in range(c0 - 1, c0 + n + 1)
                 if 0 <= r_ < H and 0 <= c_ < Wd and not (r0 <= r_ < r0 + n and c0 <= c_ < c0 + n)]
        r_, c_ = max(ring_, key=lambda rc: float((Wp[rc[0], rc[1]] - ctr) @ tw))
        art[r_][c_] = shine
    p.setdefault("paint", {}).setdefault("stamps", []).append(
        {"face": f, "at": "top-left", "art": ["".join(r_) for r_ in art], "key": key})
    return p["id"]


# ======================================================================= round 5: the polished finish
# The user (round 5): "make all models polished, detailed, high quality, not lazy ugly texturing". Every face is
# painted deliberately: clean colour clusters laid as short strokes along the form (low brush roughness, no noise
# layers), one light direction everywhere (lit tops, shaded sides, darker undersides), crisp 1-texel edge highlights
# on lit edges and a darker (never black) edge on shaded ones, and purposeful markings with a painted bevel (mottling,
# warts, pores, stripes, scars, barnacles, scutes). No noise soup, no flat fills, no airbrushed gradients, no outlines.
FINISH_LIGHT = {"dir": [-0.45, 1.0, 0.6], "strength": 1.3, "gradient": 0.25, "ao": 0.55, "ao_height": 6.0}


def finish_brush(k=1.0, flow="horizontal", rough=0.3, **kw):
    """Clean stroke clusters: long, broad strokes (in model units, `k` scales them with the creature), little
    roughness, no texture marks."""
    b = {"flow": flow, "length": round(3.0 * k, 3), "width": round(1.2 * k, 3), "rough": rough, "overshoot": 0.3}
    b.update(kw)
    return b


def finish_rim(light=1.6, dark=-1.1):
    """A crisp 1-texel highlight on the edges that face the light and a darker (not black) edge on the others."""
    return {"light": 1, "dark": 1, "light_shift": light, "dark_shift": dark}


def bevelled(layer, shadow=-1.2, highlight=0.8, sh=1, hl=1, **kw):
    """A marking with the hand-inked bevel: a 1-texel shadow on the side away from the light, a highlight on the lit
    side."""
    out = dict(layer, bevel={"shadow": sh, "highlight": hl, "shadow_shift": shadow, "highlight_shift": highlight})
    out.update(kw)
    return out


def angler_look(k=1.0):
    """The anglerfish paint, shared by the female (k = 1) and the male (k: his size against hers): the female's ramps
    (warm brown-black velvet skin, plum shadows, a dusty-rose sheen; wine-red maw; glassy ivory fangs; milky eyes),
    and styles: lit backs, shaded flanks, dark bellies; live eyes (a glossy pupil in a thin dull-gold iris); pale freckle pores and raised warts with a bevel, darker
    mottling, a lit lip on every edge facing the light, ribbed fins with pale torn edges. Returns
    (ramps, brush, styles, eye_art, eye_key)."""
    R_ = ramps("maw", "tooth", "milk", "lureglow", "pupil", "amber",
               abyss=["#060407", "#0c070c", "#140b12", "#1c1018", "#25151d", "#2f1b23", "#3a2229", "#462a30",
                      "#533338", "#623d41", "#72484b", "#845557", "#986465"])
    brush = finish_brush(k)
    rim = finish_rim(1.7, -1.2)
    mottle = bevelled({"id": "mottle", "op": "patches", "scale": round(3.0 * k, 3), "threshold": 0.56, "shift": -1.3,
                       "faces": ["sides", "top"]}, shadow=-0.6, highlight=1.0, sh=0, hl=1)
    freckles = {"id": "freckles", "op": "spots", "count": 7, "radius": [0.55 * k, 0.75 * k], "ramp": "abyss",
                "tone": 9.6, "post": True, "min_gap": 2.4 * k, "faces": ["top", "sides"]}
    warts = bevelled({"id": "warts", "op": "spots", "count": 6, "radius": [0.7 * k, 1.0 * k], "shift": 1.3,
                      "min_gap": 2.5 * k, "faces": ["top", "sides"]}, shadow=-1.4, highlight=1.2)
    belly = {"id": "dark_belly", "op": "gradient", "axis": "y", "amount": 0.7}
    gloss = dict(GLOSS, density=0.35)
    skin = {"ramp": "abyss", "tone": 4.6, "rim": rim}
    styles = {
        "skin": dict(skin),
        "skin_body": dict(skin, layers=[belly, mottle, warts, freckles, gloss]),
        "skin_back": dict(skin, tone=5.0, layers=[dict(mottle, seed=3), warts, freckles, gloss]),
        "skin_belly": dict(skin, tone=3.6, layers=[
            {"id": "folds", "op": "stripes", "axis": "x", "period": 2.0 * k, "width": 0.25, "shift": -1.0,
             "faces": ["bottom", "sides"]}]),
        "skin_head": dict(skin, layers=[belly, dict(mottle, seed=5), warts, dict(freckles, count=9), gloss]),
        "skin_snout": dict(skin, tone=4.8, layers=[
            dict(warts, count=3),
            {"id": "nostrils", "op": "spots", "centers": [[3.5 * k, 1.2 * k, 1.5 * k, 0.5 * k],
                                                          [-3.5 * k, 1.2 * k, 1.5 * k, 0.5 * k]],
             "ramp": "abyss", "tone": 0.6, "faces": ["front"]}]),
        "lip": {"ramp": "abyss", "tone": 3.0, "rim": {"light": 1, "dark": 0, "light_shift": 1.6},
                "brush": {"off": True}, "dither": 0,
                "layers": [{"id": "gum", "op": "fill", "ramp": "maw", "tone": 3.0, "faces": ["bottom"]}]},
        "skin_jaw": dict(skin, tone=4.4, layers=[dict(mottle, seed=7), dict(warts, count=4), dict(freckles, count=5),
                                                 {"id": "inner", "op": "fill", "ramp": "maw", "tone": 3.6,
                                                  "faces": ["top"]},
                                                 {"id": "throat", "op": "stripes", "axis": "x", "period": 2.0 * k,
                                                  "width": 0.22, "shift": -1.0, "faces": ["bottom"]}, gloss]),
        "maw": {"ramp": "maw", "tone": 3.4, "light": 0.5, "rim": {"light": 0, "dark": 1, "dark_shift": -1.2},
                "brush": finish_brush(k, flow="z"),
                "layers": [{"id": "tongue", "op": "band", "axis": "x", "from": -0.35, "to": 0.35, "ramp": "maw",
                            "tone": 5.0, "faces": ["top"], "wobble": 0.15},
                           {"id": "ridges", "op": "stripes", "axis": "z", "period": 1.5 * k, "width": 0.3,
                            "shift": -1.0, "faces": ["top"]}]},
        "skin_tail": dict(skin, brush=finish_brush(k, flow="z"),
                          layers=[belly, dict(mottle, seed=9), dict(warts, count=3), dict(freckles, count=4), gloss]),
        "wart": {"ramp": "abyss", "tone": 6.0, "rim": {"light": 1, "dark": 1, "light_shift": 2.2, "dark_shift": -1.6},
                 "brush": {"off": True}, "dither": 0,
                 "layers": [{"id": "tip", "op": "spots", "count": 1, "radius": [0.45 * k, 0.55 * k], "ramp": "abyss",
                             "tone": 9.6, "faces": ["top", "sides"]}]},
        "teeth": {"ramp": "tooth", "tone": 4, "light": 0, "brush": {"off": True},
                  "art_key": {"y": "tooth:4", "z": "tooth:2", "Y": "tooth:6"}},
        # fins: a dark membrane, lighter ribbed rays with pale tips, a pale torn edge (flat card art: no noise)
        "fin": {"ramp": "abyss", "tone": 4.0, "light": 0.25, "brush": {"off": True}, "dither": 0,
                "art_key": {"r": "abyss:8", "t": "abyss:11", "e": "abyss:7", "f": "abyss:6", "m": "abyss:4"}},
        "stalk": {"ramp": "abyss", "tone": 5.4, "rim": {"light": 1, "dark": 1, "light_shift": 1.8,
                                                         "dark_shift": -1.4},
                  "brush": {"off": True}, "dither": 0,
                  "layers": [{"id": "rings", "op": "stripes", "axis": "y", "period": 2.0 * k, "width": 0.25,
                              "shift": 1.6}]},
        "stalk_tip": {"ramp": "abyss", "tone": 6.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.8,
                                                             "dark_shift": -1.4},
                      "brush": {"off": True}, "dither": 0,
                      "layers": [{"id": "rings", "op": "stripes", "axis": "y", "period": 1.5 * k, "width": 0.3,
                                  "ramp": "abyss", "tone": 9.8}]},
        "lure_cap": {"ramp": "abyss", "tone": 6.4, "rim": {"light": 1, "dark": 1, "light_shift": 1.6,
                                                            "dark_shift": -1.4},
                     "brush": {"off": True}, "dither": 0},
        # the bulb: a cyan-white glow, hottest in the core, its translucent skin veined
        "bulb": {"ramp": "lureglow", "tone": 5.6, "light": 0.3, "brush": {"off": True}, "dither": 0,
                 "rim": {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.4},
                 "layers": [{"id": "cup", "op": "band", "axis": "y", "from": 0.6, "to": 1.01, "ramp": "lureglow",
                             "tone": 3.0, "faces": ["sides"]},
                            {"id": "veins", "op": "stripes", "axis": "x", "period": 1.0 * k, "width": 0.25,
                             "ramp": "lureglow", "tone": 4.0, "faces": ["sides"], "range": [-0.6, 0.6]},
                            {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 1, "inset": 0,
                             "density": 0.8, "shift": 2.0}]},
        "bulb_core": {"ramp": "lureglow", "tone": 8.0, "light": 0.1, "brush": {"off": True}, "dither": 0,
                      "rim": {"light": 1, "dark": 0, "light_shift": 1.0}},
        "strand": {"ramp": "lureglow", "tone": 4, "light": 0, "brush": {"off": True},
                   "art_key": {"f": "lureglow:3", "F": "lureglow:5", "t": "lureglow:7"}},
        "halo": {"ramp": "lureglow", "tone": 1, "light": 0, "brush": {"off": True},
                 "art_key": {"1": "lureglow:1", "2": "lureglow:1", "3": "lureglow:2", "4": "lureglow:3",
                             "5": "lureglow:4", "6": "lureglow:5"}},
    }
    # the eyes (round 5, the user: "the anglerfish is blind"): alive, glossy eyes: a dark pupil filling most of the
    # eye, a thin ring of dull gold iris (darker under the lid, lit low), one bright highlight texel, in a dark lid ring
    eye_art = disc_eye(8, iris=6, pupil=4)
    eye_key = {"k": "abyss:1", "i": "amber:2", "I": "amber:3", "J": "amber:5", "p": "pupil:0", "w": "pupil:1",
               "W": "milk:7"}
    return R_, brush, styles, eye_art, eye_key


# ======================================================================= round 5: hand-painted texels (the gear's way)
# The Turtle Shell diving gear (turtle_shell_armor.py) paints every texel itself; this is the same painter,
# generalised to any ramp set (first written for the round-5 sea turtles): fn(t) returns (ramp, index) per texel.
_FACE_N = {"front": (0, 0, 1), "back": (0, 0, -1), "right": (1, 0, 0), "left": (-1, 0, 0), "top": (0, 1, 0),
           "bottom": (0, -1, 0)}
_FACE_AXES = {"front": ((1, 0, 0), (0, 1, 0)), "back": ((-1, 0, 0), (0, 1, 0)), "right": ((0, 0, -1), (0, 1, 0)),
              "left": ((0, 0, 1), (0, 1, 0)), "top": ((1, 0, 0), (0, 0, -1)), "bottom": ((1, 0, 0), (0, 0, 1))}
_KEYS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&()*+,-/:;<=>?@[]^{|}~"
GEAR_LIGHT = np.array((-0.5, 1.0, 0.7)) / np.linalg.norm((-0.5, 1.0, 0.7))


class Texel:
    """One texel of a box face: (u, v) on the face image of W x H, the face's world normal `n`, the light on it `lit`
    (-1..1), `edge` (+ on an edge that faces the light, - on one facing away, 0 inside), `border` (on any edge), the
    world point `p` (rest pose), the part-space point `q` (from the box centre) and the box `size`, `up_l` / `right_l`
    (the light along the image's up and right)."""
    __slots__ = ("u", "v", "W", "H", "face", "n", "lit", "edge", "p", "q", "size", "border", "up_l", "right_l",
                 "pid")


def texel_paint(R, pid, fn, ramp_sizes, faces=("front", "back", "right", "left", "top", "bottom"),
                light=GEAR_LIGHT):
    """Paint every texel of the given faces of a box part with fn(t: Texel) -> (ramp, index) (or None: keep the
    style's paint), as stamps. `ramp_sizes`: {ramp: number of colours} (indices are rounded and clamped)."""
    p = next(q for q in R.P if q["id"] == pid)
    Rw, at = R.F[pid]
    off = np.array(p.get("offset", (0, 0, 0)), float)
    stamps = []
    for f in faces:
        G = face_grid(p["size"], f, R.density)
        Wp = at + (G + off) @ Rw.T
        H, W = G.shape[:2]
        n = Rw @ np.array(_FACE_N[f], float)
        right, up = (Rw @ np.array(a, float) for a in _FACE_AXES[f])
        lit = float(n @ light)
        up_l, right_l = float(up @ light), float(right @ light)
        rows, key, back = [], {}, {}
        for v in range(H):
            row = ""
            for u in range(W):
                t = Texel()
                t.u, t.v, t.W, t.H, t.face, t.n, t.lit, t.p, t.pid = u, v, W, H, f, n, lit, Wp[v, u], pid
                t.q, t.size = G[v, u], p["size"]
                t.up_l, t.right_l = up_l, right_l
                e = 0.0
                if v == 0:
                    e += up_l
                if v == H - 1:
                    e -= up_l
                if u == 0:
                    e -= right_l
                if u == W - 1:
                    e += right_l
                t.edge = e
                t.border = u in (0, W - 1) or v in (0, H - 1)
                c = fn(t)
                if c is None:
                    row += "."
                    continue
                ramp, i = c
                i = int(max(0, min(ramp_sizes[ramp] - 1, round(i))))
                k = f"{ramp}:{i}"
                if k not in back:
                    back[k] = _KEYS[len(back)]
                    key[back[k]] = k
                row += back[k]
            rows.append(row)
        if any(ch != "." for r_ in rows for ch in r_):
            stamps.append({"face": f, "at": "top-left", "art": rows, "key": key})
    p.setdefault("paint", {}).setdefault("stamps", []).extend(stamps)
    return stamps


def lit_shade(t, base, gain=2.2, rim=1.0):
    """A plain texel's ramp index: base + the light on its face + a lit (or shaded) rim on its face's edges."""
    i = base + gain * t.lit
    if t.edge > 0.25:
        i += 1.2 * rim
    elif t.edge < -0.25:
        i -= 1.0 * rim
    return i


class Cells:
    """Jittered cell centres in world space (a Voronoi pattern: scales, plates), one per cell of a grid of pitch
    `size` (x, y, z): near(p) -> (d1, d2 - d1, cell id) for the nearest centre (distances in cell units; d2 - d1 is
    small on the seams between cells)."""
    OFF = np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)], float)

    def __init__(self, size, seed=0, jitter=0.35):
        self.s, self.j, self.k = np.array(size, float), jitter, float(seed) * 0.6180339 + 0.1234

    def _hash(self, c, k):
        v = np.sin(c @ np.array((127.1, 311.7, 74.7)) + k * 91.3 + self.k * 17.0) * 43758.5453
        return v - np.floor(v)

    def near(self, p):
        q = np.asarray(p, float) / self.s
        C = np.floor(q) + self.OFF
        J = np.stack([self._hash(C, k) for k in (1, 2, 3)], axis=1) * 2 - 1
        P = C + 0.5 + J * self.j
        d = np.linalg.norm(P - q, axis=1)
        i1, i2 = np.argsort(d)[:2]
        c = C[i1]
        return float(d[i1]), float(d[i2] - d[i1]), int(c[0] * 73856093) ^ int(c[1] * 19349663) ^ int(c[2] * 83492791)


def whale_eye(eye_w=4, eye_h=3):
    """A whale's eye for flat_eye (round 5, the user: "the whale eyes look weird"): small, dark and calm, set in a
    slightly darker patch of skin: 'd' the patch, 'c' a subtle lid crease over the eye, 'p' the eye (dark brown-black,
    an almond: its corners trimmed), 'W' one tiny highlight texel at its upper front, 'l' a faint lower lid. Column 0
    is the eye's front. No ring, no light iris."""
    W, H = eye_w + 4, eye_h + 4
    rows = [["."] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            u, v = (x + 0.5 - W / 2) / (W / 2), (y + 0.5 - H / 2) / (H / 2)
            if u * u + v * v <= 1.15:
                rows[y][x] = "d"
    for x in range(1, W - 1):
        rows[1][x] = "c"
    for k in range(eye_h):
        for j in range(eye_w):
            corner = (k in (0, eye_h - 1)) and (j == eye_w - 1) and eye_w >= 3
            rows[2 + k][2 + j] = "d" if corner else "p"
    rows[2][3 if eye_w >= 3 else 2] = "W"
    for j in range(eye_w):
        rows[2 + eye_h][2 + j] = "l"
    return ["".join(r_) for r_ in rows]
