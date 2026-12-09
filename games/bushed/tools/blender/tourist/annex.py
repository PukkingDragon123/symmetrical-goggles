"""BUSHED r10-tourist: the Kettle Lake tourist centre annex beside Pruneau's (blender -b -P tools/blender/tourist/annex.py).
r11-toys: no more mini museum behind a partition (the owner: make it a real park visitor centre / roadside stop). One
room: the gift shop in front, the information counter across the back with the curios on the walls, in two wall
cases, on a bone shelf, on a ledge and on / behind the counter.

Frame: origin at the centre of the footprint on the ground, the front (door, display window, sign) toward -Y (game
+Z, the store's own front). Outside 6.4 x 8 m, floor 0.3 m above grade, walls to 3.3 m, a gable roof along Y.
Board-and-batten siding stained brown, cream trim, a stone skirt, a worn corrugated roof; inside painted plank walls,
a worn plank floor, the information counter (a cast tray and a glass cube on its top), two glass wall cases on
stained pine cabinets, a bone shelf, a hodag ledge, a keychain board, a souvenir shelf, the till counter,
the blind-box counter with its riser, a postcard spinner. Surfaces are tiled full-resolution Poly Haven scans
(not baked: the game's SSAO and shadows add the occlusion); signs and labels are typography on photos.

Output: public/assets/models/tourist/annex.glb. Objects: annex_static (everything fixed, one mesh), annex_glass,
annex_door (leaf, origin on the hinge), annex_signs, annex_labels, and empties named spot_* marking where the
game puts exhibits, souvenirs, the blind boxes and lights.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tk  # noqa: E402
import tkit  # noqa: E402

tkit.reset()
W, D, T, FL, WT = 6.4, 8.0, 0.15, 0.3, 3.3
X0, X1, Y0, Y1 = -W / 2, W / 2, -D / 2, D / 2
CEIL = 3.12
PY = 99.0  # r11-toys: (was the partition between the gift shop and the museum; gone)

M = {
    'siding': tkit.tile_mat('an_siding', 'weathered_brown_planks', 2.0, tint=(0.82, 0.7, 0.6)),
    'trim': tkit.tile_mat('an_trim', 'white_planks_clean', 1.5, tint=(0.93, 0.88, 0.76)),
    'roof': tkit.tile_mat('an_roof', 'worn_corrugated_iron', 1.6, metal=0.6),
    'stone': tkit.tile_mat('an_stone', 'stacked_stone_wall', 1.4, sat=0.55, tint=(0.92, 0.92, 0.9)),
    'floor': tkit.tile_mat('an_floor', 'wood_floor_worn', 2.0),
    'wall': tkit.tile_mat('an_wall', 'white_planks_clean', 1.5, tint=(0.88, 0.86, 0.74)),
    'museum_wall': tkit.tile_mat('an_mwall', 'white_planks_clean', 1.5, tint=(0.52, 0.6, 0.55), val=0.9),
    'wains': tkit.tile_mat('an_wains', 'wood_cabinet_worn_long', 1.2, tint=(0.8, 0.7, 0.6)),
    'wood': tkit.tile_mat('an_wood', 'stained_pine', 1.0),
    'dark': tkit.tile_mat('an_dark', 'wood_cabinet_worn_long', 1.0, tint=(0.45, 0.36, 0.3)),
    'felt': tkit.tile_mat('an_felt', 'wool_boucle', 0.4, tint=(0.16, 0.3, 0.2), sat=0.4),
    'brass': tkit.tile_mat('an_brass', 'metal_plate', 0.5, tint=(0.95, 0.7, 0.35), sat=0.2, metal=1.0),
    'white': tkit.tile_mat('an_white', 'painted_plaster_wall', 1.0, tint=(0.95, 0.94, 0.9), sat=0.3),
    'rope': tkit.tile_mat('an_rope', 'fabric_leather_01', 0.2, tint=(0.6, 0.12, 0.1)),
    'iron': tkit.tile_mat('an_iron', 'rusty_metal_02', 0.6, tint=(0.4, 0.4, 0.42), metal=0.6),
}
GLASS = tkit.glass_mat('glass_annex')
parts = {k: [] for k in M}
glass = []
spots = {}


def add(kind, o):
    parts[kind].append(o)
    return o


def box(kind, size, c, bevel=0.008, segs=2):
    return add(kind, tk.rbox(kind, size, c, bevel=bevel, segs=segs))


def spot(name, at, yaw=0.0, **extra):
    e = bpy.data.objects.new('spot_' + name, None)
    tk.link(e)
    e.location = at
    e.rotation_euler = (0, 0, math.radians(yaw))
    for k, v in extra.items():
        e[k] = v
    spots[name] = e
    return e


# ------------------------------------------------------------------ shell
HOLES = {  # wall: [(centre along wall, width, z0, z1)]
    'front': [(1.7, 1.0, FL, 2.4), (-1.3, 1.9, 1.05, 2.35)],
    'back': [],
    'left': [(1.6, 0.8, 1.7, 2.45)],
    'right': [(-1.6, 0.9, 1.2, 2.3), (2.0, 0.8, 1.7, 2.45)],
}


def wall(name, a, b, holes):
    """A wall from a to b (2D, ground plan), its outer side to the left of a->b... built as bevelled panels around
    the holes, battens outside, plank lining inside."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    L = (b - a).length
    u = (b - a).normalized()
    n = Vector((-u.y, u.x, 0))  # outward
    def P(s, z, off=0.0):
        return a + u * s + n * off + Vector((0, 0, z))
    # split into vertical strips at hole edges
    cuts = sorted({0.0, L} | {h[0] + L / 2 - h[1] / 2 for h in holes} | {h[0] + L / 2 + h[1] / 2 for h in holes})
    for s0, s1 in zip(cuts, cuts[1:]):
        mid = (s0 + s1) / 2
        hh = [h for h in holes if abs(mid - (h[0] + L / 2)) < h[1] / 2]
        spans = [(0.0, WT)] if not hh else [(0.0, hh[0][2]), (hh[0][3], WT)]
        for z0, z1 in spans:
            if z1 - z0 < 0.01:
                continue
            c = P(mid, (z0 + z1) / 2)
            o = tk.rbox('w', (s1 - s0, T, z1 - z0), (0, 0, 0), bevel=0.004, segs=1)
            tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
            tk.move(o, c)
            add('siding', o)
    # battens every 0.4 m (outside), not over holes
    s = 0.2
    while s < L - 0.1:
        inhole = [h for h in holes if abs(s - (h[0] + L / 2)) < h[1] / 2 + 0.05]
        spans = [(0.3, WT - 0.05)] if not inhole else [(0.3, inhole[0][2] - 0.08), (inhole[0][3] + 0.1, WT - 0.05)]
        for z0, z1 in spans:
            if z1 - z0 > 0.05:
                o = tk.rbox('bat', (0.06, 0.025, z1 - z0), (0, 0, 0), bevel=0.006, segs=2)
                tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
                tk.move(o, P(s, (z0 + z1) / 2, T / 2 + 0.012))
                add('siding', o)
        s += 0.4
    # stone skirt outside
    o = tk.rbox('sk', (L + 0.1, 0.1, 0.34), (0, 0, 0), bevel=0.02, segs=2)
    tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
    tk.move(o, P(L / 2, 0.17, T / 2 + 0.03))
    add('stone', o)
    # frames around holes: casing outside and in, sill
    for h in holes:
        hc, hw, z0, z1 = h[0] + L / 2, h[1], h[2], h[3]
        for side in (1, -1):
            off = side * (T / 2 + 0.012)
            for (dx, dz, sx, sz) in ((-hw / 2 - 0.05, (z0 + z1) / 2, 0.1, z1 - z0 + 0.1), (hw / 2 + 0.05, (z0 + z1) / 2, 0.1, z1 - z0 + 0.1),
                                     (0, z1 + 0.06, hw + 0.2, 0.12)):
                o = tk.rbox('cas', (sx, 0.025, sz), (0, 0, 0), bevel=0.006, segs=2)
                tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
                tk.move(o, P(hc + dx, dz, off))
                add('trim', o)
            # the jamb lining
        for dx in (-hw / 2 - 0.01, hw / 2 + 0.01):
            o = tk.rbox('jamb', (0.02, T + 0.02, z1 - z0), (0, 0, 0), bevel=0.003, segs=1)
            tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
            tk.move(o, P(hc + dx, (z0 + z1) / 2))
            add('trim', o)
        o = tk.rbox('head', (hw + 0.02, T + 0.02, 0.02), (0, 0, 0), bevel=0.003, segs=1)
        tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
        tk.move(o, P(hc, z1 + 0.01))
        add('trim', o)
        if z0 > FL + 0.1:  # a window: sill, sash, muntins, glass
            o = tk.rbox('sill', (hw + 0.24, T + 0.1, 0.045), (0, 0, 0), bevel=0.01, segs=2)
            tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
            tk.move(o, P(hc, z0 - 0.02, 0.04))
            add('trim', o)
            cols = 3 if hw > 1.2 else 2
            for k in range(cols + 1):
                o = tk.rbox('mun', (0.035, 0.04, z1 - z0), (0, 0, 0), bevel=0.004, segs=1)
                tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
                tk.move(o, P(hc - hw / 2 + k * hw / cols, (z0 + z1) / 2))
                add('trim', o)
            for k in range(3):
                o = tk.rbox('rail', (hw, 0.04, 0.035), (0, 0, 0), bevel=0.004, segs=1)
                tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
                tk.move(o, P(hc, z0 + k * (z1 - z0) / 2))
                add('trim', o)
            g = tk.rbox('gl', (hw, 0.006, z1 - z0), (0, 0, 0), bevel=0.0, segs=0)
            tk.rotate(g, math.degrees(math.atan2(u.y, u.x)), 'Z')
            tk.move(g, P(hc, (z0 + z1) / 2))
            glass.append(g)
    # inside lining (planks) and a wainscot: thin panels on the inner face
    inner = -T / 2 - 0.006
    for s0, s1 in zip(cuts, cuts[1:]):
        mid = (s0 + s1) / 2
        hh = [h for h in holes if abs(mid - (h[0] + L / 2)) < h[1] / 2]
        spans = [(FL, CEIL)] if not hh else [(FL, max(FL, hh[0][2])), (hh[0][3], CEIL)]
        for z0, z1 in spans:
            pm = P(mid, 0)
            for za, zb, k in ((z0, min(z1, FL + 1.0), 'wains'), (max(z0, FL + 1.0), z1, 'wall')):
                if zb - za > 0.01:
                    o = tk.rbox('lin', (s1 - s0, 0.012, zb - za), (0, 0, 0), bevel=0.0, segs=0)
                    tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
                    tk.move(o, P(mid, (za + zb) / 2, inner))
                    add(k, o)
    # chair rail and baseboard inside
    for z, hgt in ((FL + 1.0, 0.06), (FL + 0.08, 0.14)):
        o = tk.rbox('rail', (L - 2 * T, 0.03, hgt), (0, 0, 0), bevel=0.006, segs=2)
        tk.rotate(o, math.degrees(math.atan2(u.y, u.x)), 'Z')
        tk.move(o, P(L / 2, z, inner - 0.015))
        add('dark', o)


# walls (outer face to the left of a->b when looking down: counter-clockwise from the front-left corner)
wall('front', (X1 - T / 2, Y0 + T / 2), (X0 + T / 2, Y0 + T / 2), [(-h[0], h[1], h[2], h[3]) for h in HOLES['front']])
wall('mleft', (X0 + T / 2, Y0 + T / 2), (X0 + T / 2, Y1 - T / 2), HOLES['left'])
wall('back', (X0 + T / 2, Y1 - T / 2), (X1 - T / 2, Y1 - T / 2), [])
wall('mright', (X1 - T / 2, Y1 - T / 2), (X1 - T / 2, Y0 + T / 2), [(-h[0], h[1], h[2], h[3]) for h in HOLES['right']])
# corner boards
for x in (X0 - 0.01, X1 + 0.01):
    for y in (Y0 - 0.01, Y1 + 0.01):
        box('trim', (0.16, 0.16, WT - 0.3), (x, y, (WT + 0.3) / 2), 0.01)
# floor: joists hidden, plank floor top, a footing
box('stone', (W + 0.06, D + 0.06, FL - 0.02), (0, 0, (FL - 0.02) / 2), 0.02)
box('floor', (W - 2 * T, D - 2 * T, 0.03), (0, 0, FL - 0.015), 0.0, 0)
# ceiling
box('wall', (W - 2 * T, D - 2 * T, 0.03), (0, 0, CEIL + 0.015), 0.0, 0)
for y in np.arange(Y0 + 0.9, Y1 - 0.5, 1.4):
    box('dark', (W - 2 * T, 0.12, 0.16), (0, y, CEIL - 0.08), 0.01)
# gable roof (ridge along Y), corrugated sheets with real corrugation, fascia, gable ends with siding
pitch = math.radians(26)
run = W / 2 + 0.45
rise = math.tan(pitch) * (W / 2)
for s in (1, -1):
    # a corrugated sheet: a sine across the slope
    nx = 90
    Lr = run / math.cos(pitch) + 0.05
    Vs, Fs = [], []
    for j in range(2):
        for i in range(nx + 1):
            t = i / nx
            Vs.append((t * Lr, (j - 0.5) * (D + 0.8), 0.018 * math.sin(t * Lr / 0.076 * 2 * math.pi)))
    for i in range(nx):
        Fs.append([i, i + 1, nx + 1 + i + 1, nx + 1 + i])
    sh = tk.from_pydata('roof', Vs, Fs)
    sol = sh.modifiers.new('sol', 'SOLIDIFY')
    sol.thickness = 0.006
    tk.apply(sh)
    tk.rotate(sh, math.degrees(pitch), 'Y')
    if s < 0:
        tk.transform(sh, __import__('mathutils').Matrix.Diagonal((-1, 1, 1, 1)))
        tk.fix_normals(sh)
    tk.move(sh, (0, 0, WT + rise + 0.06))
    V = tk.verts(sh)
    V[:, 0] *= 1
    add('roof', sh)
    # fascia board along the eave
    box('trim', (0.04, D + 0.8, 0.18), (s * (run - 0.02), 0, WT + rise - math.tan(pitch) * run + 0.02), 0.008)
# ridge cap
box('iron', (0.28, D + 0.84, 0.05), (0, 0, WT + rise + 0.1), 0.02)
# gable triangles (front and back) in siding, with barge boards
for y, s in ((Y0 + T / 2, -1), (Y1 - T / 2, 1)):
    tri = tk.from_pydata('gable', [(-W / 2, y - 0.07, WT), (W / 2, y - 0.07, WT), (0, y - 0.07, WT + rise), (-W / 2, y + 0.07, WT), (W / 2, y + 0.07, WT), (0, y + 0.07, WT + rise)],
                         [[0, 1, 2], [5, 4, 3], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]])
    add('siding', tri)
    for sx in (1, -1):
        L = math.hypot(run, math.tan(pitch) * run)
        o = tk.rbox('barge', (L, 0.035, 0.2), (0, 0, 0), bevel=0.008, segs=2)
        tk.rotate(o, sx * math.degrees(pitch), 'Y')
        tk.move(o, (sx * (run / 2 - 0.25), y + s * 0.42, WT + rise / 2 + 0.06 + (rise - math.tan(pitch) * run) / 2 + 0.05))
        add('trim', o)
# the sign board over the door and the display window (front), with brackets
SY = Y0 - 0.08
box('dark', (5.0, 0.05, 0.95), (0, SY + 0.02, 2.88), 0.01)
signs = [tkit.card('sign_main', 4.8, 0.9, tkit.image_mat('an_sign_main', os.path.join(tkit.BUILD, 'museum_sign.jpg'), 0.85), at=(0, SY - 0.006, 2.88))]
for x in (-2.0, 0.0, 2.0):
    tk.move(add('iron', tk.lathe('lamp', [(0.0, 0.0), (0.12, 0.0), (0.08, 0.08), (0.03, 0.1), (0, 0.11)], n=14)), (x, SY - 0.45, 3.42))
    add('iron', tk.tube('arm', [(x, SY, 3.42), (x, SY - 0.25, 3.5), (x, SY - 0.45, 3.53)], 0.012, n=6))
    spot(f'sign_lamp_{x:+.0f}', (x, SY - 0.45, 3.38))
# porch: two plank steps and a landing in front of the door
for i, (h, dep) in enumerate(((0.2, 1.4), (0.1, 1.8))):
    box('wood', (1.6, dep - 0.9, h), (-1.7 * -1, Y0 - (dep - 0.9) / 2 - 0.05, h / 2 - 0.0), 0.012)
# door leaf (separate, origin on the hinge at its left jamb seen from outside)
dx0 = 1.7 - 0.5  # hinge side
leaf = []
dw, dh, dt = 0.96, 2.08, 0.045
for (cx, cz, sx, sz) in ((0.06, dh / 2, 0.12, dh), (dw - 0.06, dh / 2, 0.12, dh), (dw / 2, 0.1, dw - 0.24, 0.2), (dw / 2, 1.0, dw - 0.24, 0.14), (dw / 2, dh - 0.07, dw - 0.24, 0.14)):
    leaf.append(tk.rbox('dl', (sx, dt, sz), (cx, 0, cz), bevel=0.008, segs=2))
leaf.append(tk.rbox('dp', (dw - 0.24, dt * 0.6, 0.72), (dw / 2, 0, 0.56), bevel=0.02, segs=2))
door = tkit.obj_join(leaf, 'annex_door')
tkit.assign(door, M['trim'])
knob = tk.lathe('knob', [(0, 0), (0.02, 0), (0.025, 0.02), (0.012, 0.04), (0.03, 0.06), (0.03, 0.075), (0, 0.08)], n=12, axis='Y')
tk.move(knob, (dw - 0.09, -0.02, 1.02))
k2 = tk.mirror(knob, 'knob2', 1)
tk.move(k2, (0, 0, 0))
for kk in (knob, k2):
    tkit.assign(kk, M['brass'])
door = tkit.obj_join([door, knob, k2], 'annex_door')
dg = tk.rbox('dg', (dw - 0.24, 0.006, dh - 1.2), (dw / 2, 0, 1.07 + (dh - 1.2) / 2 + 0.01), bevel=0, segs=0)
tkit.assign(dg, GLASS)
door = tkit.obj_join([door, dg], 'annex_door')
tkit.cube_uv(door)
# the leaf's frame: hinge at x = dx0 (in the frame mirrored: the front wall runs +X..-X, hole centre -1.7 -> world x 1.7)
door.location = (dx0, Y0 + 0.03, FL)

# ------------------------------------------------------------------ the curios: wall cases, the info counter, shelves
def cabinet(cx, cy, L, dep, h, yaw, glass_h=0.55, name='case'):
    """A stained-pine cabinet with a kick, two drawer fronts with brass pulls, a felt-lined top and a glass box."""
    obs = []
    obs.append(('dark', tk.rbox('kick', (L - 0.06, dep - 0.06, 0.1), (0, 0, 0.05), bevel=0.01, segs=2)))
    obs.append(('wood', tk.rbox('body', (L, dep, h - 0.14), (0, 0, 0.1 + (h - 0.14) / 2), bevel=0.012, segs=2)))
    obs.append(('wood', tk.rbox('top', (L + 0.04, dep + 0.04, 0.04), (0, 0, h - 0.02), bevel=0.01, segs=2)))
    obs.append(('felt', tk.rbox('felt', (L - 0.04, dep - 0.04, 0.01), (0, 0, h + 0.005), bevel=0.0, segs=0)))
    for i in range(2):
        x = -L / 4 + i * L / 2
        obs.append(('wood', tk.rbox('dr', (L / 2 - 0.08, 0.02, h * 0.32), (x, -dep / 2 - 0.008, 0.1 + h * 0.55), bevel=0.008, segs=2)))
        obs.append(('brass', tk.tube('pull', [(x - 0.06, -dep / 2 - 0.02, 0.1 + h * 0.55), (x - 0.05, -dep / 2 - 0.045, 0.1 + h * 0.55),
                                                (x + 0.05, -dep / 2 - 0.045, 0.1 + h * 0.55), (x + 0.06, -dep / 2 - 0.02, 0.1 + h * 0.55)], 0.007, n=6)))
    # glass box: thin brass corner posts and top frame, panes
    for sx in ((-1, 1) if glass_h > 0 else ()):
        for sy in (-1, 1):
            obs.append(('brass', tk.rbox('post', (0.018, 0.018, glass_h), (sx * (L / 2 - 0.01), sy * (dep / 2 - 0.01), h + glass_h / 2), bevel=0.003, segs=1)))
    for sy in ((-1, 1) if glass_h > 0 else ()):
        obs.append(('brass', tk.rbox('rail', (L, 0.018, 0.018), (0, sy * (dep / 2 - 0.01), h + glass_h), bevel=0.003, segs=1)))
    for sx in ((-1, 1) if glass_h > 0 else ()):
        obs.append(('brass', tk.rbox('rail', (0.018, dep, 0.018), (sx * (L / 2 - 0.01), 0, h + glass_h), bevel=0.003, segs=1)))
    if glass_h <= 0:
        for k, o in obs:
            tk.rotate(o, yaw, 'Z')
            tk.move(o, (cx, cy, FL))
            add(k, o)
        return Vector((cx, cy, FL + h + 0.01))
    gl = [tk.rbox('g', (L - 0.02, 0.005, glass_h), (0, sy * (dep / 2 - 0.01), h + glass_h / 2), bevel=0, segs=0) for sy in (-1, 1)]
    gl += [tk.rbox('g', (0.005, dep - 0.02, glass_h), (sx * (L / 2 - 0.01), 0, h + glass_h / 2), bevel=0, segs=0) for sx in (-1, 1)]
    gl += [tk.rbox('g', (L - 0.02, dep - 0.02, 0.005), (0, 0, h + glass_h), bevel=0, segs=0)]
    for k, o in obs:
        tk.rotate(o, yaw, 'Z')
        tk.move(o, (cx, cy, FL))
        add(k, o)
    for o in gl:
        tk.rotate(o, yaw, 'Z')
        tk.move(o, (cx, cy, FL))
        glass.append(o)
    return Vector((cx, cy, FL + h + 0.01))


def plinth(cx, cy, w, h, d=None, kind='white'):
    d = d or w
    box(kind, (w, d, h - 0.03), (cx, cy, FL + 0.015 + (h - 0.03) / 2), 0.008)
    box('dark', (w - 0.03, d - 0.03, 0.04), (cx, cy, FL + 0.02), 0.006)
    box(kind, (w + 0.03, d + 0.03, 0.03), (cx, cy, FL + h - 0.015), 0.008)
    return Vector((cx, cy, FL + h))


# r11-toys: a roadside visitor centre, not a museum. Case A (left wall): the casts and the field kit; case C (right):
# Ovila's kit; the snowshoes on the wall above it. Across the back, the information counter: the Grosnez Cast's tray
# and the hair jar under a glass cube on its top, the carving at its end; behind it the sightings map, the jackalope,
# the moose (museum.ts), the VHS cart. A bone shelf over the counter's end (left wall), the hodag on a ledge (right).
a = cabinet(X0 + T + 0.4, 1.3, 1.5, 0.62, 0.86, 90)
spot('case_a', a, 90, exhibit='cast_left,cast_right')
c = cabinet(X1 - T - 0.4, 1.4, 1.6, 0.62, 0.86, -90)
spot('case_c', c, -90, exhibit='relics')
spot('snowshoes', (X1 - T - 0.03, 1.4, FL + 2.05), -90, exhibit='snowshoes')
# the information counter: tongue-and-groove front, a dark top with a nosing, a kick, a raised ledge on the visitors'
# side; open shelving on the staff side; it runs from the left wall to a staff gap at x 0.5
CX0, CX1, CY, CD, CH = X0 + T, 0.5, 2.55, 0.62, 0.98
cl = CX1 - CX0
FY = CY + 0.01 - (CD - 0.06) / 2  # the front face
box('dark', (cl - 0.06, CD - 0.1, 0.1), ((CX0 + CX1) / 2 + 0.03, CY + 0.02, FL + 0.05), 0.008, 1)
box('wains', (cl, CD - 0.06, CH - 0.14), ((CX0 + CX1) / 2, CY + 0.01, FL + 0.1 + (CH - 0.14) / 2), 0.006, 1)
box('dark', (cl + 0.04, CD + 0.06, 0.045), ((CX0 + CX1) / 2, CY, FL + CH - 0.02), 0.01, 1)
for i, x in enumerate(np.linspace(CX0 + 0.5, CX1 - 0.35, 4)):  # pilasters on the front
    box('dark', (0.08, 0.03, CH - 0.2), (x, FY - 0.013, FL + 0.1 + (CH - 0.2) / 2), 0.006, 1)
box('wood', (cl - 0.1, 0.03, CH - 0.35), ((CX0 + CX1) / 2, CY + CD / 2 - 0.02, FL + 0.12 + (CH - 0.35) / 2), 0.004, 0)  # staff-side back
for z in (0.42, 0.72):
    box('wood', (cl - 0.12, 0.3, 0.025), ((CX0 + CX1) / 2, CY + 0.12, FL + z), 0.004, 0)
spot('counter', ((CX0 + CX1) / 2, CY, FL + CH), 0, half=[cl / 2, CD / 2, CH / 2])
# the Grosnez Cast's tray: a dark-stained board with a felt bed and a brass edge, on the counter (the cast lies in it)
TXc = -0.45
box('dark', (0.78, 0.44, 0.035), (TXc, CY - 0.02, FL + CH + 0.0175), 0.006, 1)
box('felt', (0.72, 0.38, 0.006), (TXc, CY - 0.02, FL + CH + 0.038), 0.0, 0)
spot('grosnez', (TXc, CY - 0.02, FL + CH + 0.041), 0, exhibit='grosnez')
# the hair jar under a small glass cube on a dark base (was vitrine D on a tall plinth)
HXc = -1.45
box('dark', (0.24, 0.24, 0.03), (HXc, CY - 0.04, FL + CH + 0.015), 0.006, 1)
gl = [tk.rbox('g', (0.22, 0.004, 0.24), (0, sy * 0.11, 0.12), bevel=0, segs=0) for sy in (-1, 1)] + \
     [tk.rbox('g', (0.004, 0.22, 0.24), (sx * 0.11, 0, 0.12), bevel=0, segs=0) for sx in (-1, 1)] + [tk.rbox('g', (0.22, 0.22, 0.004), (0, 0, 0.24), bevel=0, segs=0)]
for o in gl:
    tk.move(o, (HXc, CY - 0.04, FL + CH + 0.03))
    glass.append(o)
spot('vitrine_d', (HXc, CY - 0.04, FL + CH + 0.03), 0, exhibit='hair')
spot('carving', (CX1 - 0.2, CY + 0.05, FL + CH), 200, exhibit='carving')
spot('skull', (CX0 + 0.55, CY - 0.05, FL + CH), 0)
# behind the counter: the sightings map and the jackalope on the back wall, the photo over the bone shelf
spot('map', (-1.55, Y1 - T - 0.012, FL + 2.0), 180)
spot('jackalope', (-2.72, Y1 - T - 0.02, FL + 2.1), 180, exhibit='jackalope')
spot('photo', (X0 + T + 0.02, 3.05, FL + 2.05), 90, exhibit='photo')
spot('moose', (0.15, Y1 - T - 0.012, FL + 2.02), 180)
spot('tv', (0.95, 3.45, FL), 0)
# the bone shelf (left wall, over the counter's end): a plank on two iron brackets
BSY0, BSY1, BSZ = 2.3, 3.75, FL + 1.45
box('wood', (0.26, BSY1 - BSY0, 0.03), (X0 + T + 0.13, (BSY0 + BSY1) / 2, BSZ - 0.015), 0.006, 1)
for y in (BSY0 + 0.15, BSY1 - 0.15):
    box('iron', (0.2, 0.025, 0.025), (X0 + T + 0.1, y, BSZ - 0.05), 0.004, 0)
    box('iron', (0.025, 0.025, 0.2), (X0 + T + 0.02, y, BSZ - 0.13), 0.004, 0)
spot('bones', (X0 + T + 0.13, (BSY0 + BSY1) / 2, BSZ), 90)
# the hodag's ledge (right wall, back corner): a cedar board on two braces, high
HY0, HY1, HZ = 2.45, 3.55, FL + 2.0
box('wood', (0.45, HY1 - HY0, 0.035), (X1 - T - 0.225, (HY0 + HY1) / 2, HZ - 0.0175), 0.006, 1)
for y in (HY0 + 0.15, HY1 - 0.15):
    o = tk.from_pydata('brace', [(0, 0, 0), (0, 0, -0.35), (-0.35, 0, 0)], [[0, 1, 2]])
    sol = o.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.03
    tk.apply(o)
    tk.move(o, (X1 - T, y + 0.015, HZ - 0.035))
    add('wood', o)
spot('hodag', (X1 - T - 0.225, (HY0 + HY1) / 2, HZ), -90)
# labels: little card holders on brass stems (the cards are atlas tiles in labels.jpg, 4 x 4)
LAB = ['cast_left', 'cast_right', 'femur', 'jaw', 'relics', 'snowshoes', 'hair', 'photo', 'jackalope', 'carving', 'grosnez', 'bobble']
lab_mat = tkit.image_mat('an_labels', os.path.join(tkit.BUILD, 'labels.jpg'), 0.7)
labels = []


def label(eid, at, yaw, tilt=25, w=0.22):
    i = LAB.index(eid)
    u0, v1 = (i % 4) / 4, 1 - (i // 4) / 4
    u1, v0 = u0 + 0.25, v1 - 0.25
    h = w / 2
    o = tk.from_pydata('lab', [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [[0, 1, 2, 3]])
    if o.data.polygons[0].normal.y > 0:
        o.data.flip_normals()
    uvl = o.data.uv_layers.new(name='UVMap')
    loops = list(o.data.polygons[0].loop_indices)
    for li in loops:
        vi = o.data.loops[li].vertex_index
        x, _, z = o.data.vertices[vi].co
        uvl.data[li].uv = (u0 if x < 0 else u1, v0 if z < 0 else v1)
    tk.rotate(o, -tilt, 'X')
    back = tk.rbox('labback', (w + 0.02, 0.008, h + 0.02), (0, 0.006, 0), bevel=0.002, segs=1)
    tk.rotate(back, -tilt, 'X')
    for q in (o, back):
        tk.rotate(q, yaw, 'Z')
        tk.move(q, at)
    tkit.assign(o, lab_mat)
    labels.append(o)
    add('brass', back)
    spot('label_' + eid, at, yaw, exhibit=eid)


label('cast_left', (X0 + T + 0.73, 0.95, FL + 0.6), 90)
label('cast_right', (X0 + T + 0.73, 1.65, FL + 0.6), 90)
label('femur', (X0 + T + 0.265, 2.95, BSZ - 0.04), 90, 0, 0.16)
label('jaw', (X0 + T + 0.265, 2.45, BSZ - 0.04), 90, 0, 0.16)
label('relics', (X1 - T - 0.73, 1.4, FL + 0.6), -90)
label('snowshoes', (X1 - T - 0.02, 0.45, FL + 1.5), -90, 0, 0.2)
label('hair', (HXc + 0.24, CY - 0.2, FL + CH + 0.04), 0, 60, 0.16)
label('photo', (X0 + T + 0.02, 3.05 - 0.45, FL + 1.75), 90, 0, 0.16)
label('jackalope', (-2.72, Y1 - T - 0.02, FL + 1.75), 180, 0, 0.18)
label('carving', (CX1 - 0.2, CY - 0.26, FL + CH + 0.04), 0, 60, 0.16)
label('grosnez', (TXc, FY - 0.012, FL + CH - 0.14), 0, 0, 0.26)

# ------------------------------------------------------------------ gift shop furniture
# souvenir shelving along the left wall: four shelves on uprights, a cornice
SX, SY0, SL = X0 + T + 0.22, -1.9, 2.4
for y in (SY0 - SL / 2, SY0, SY0 + SL / 2):
    box('wood', (0.4, 0.04, 2.0), (SX, y, FL + 1.0), 0.008)
box('wood', (0.03, SL, 2.0), (X0 + T + 0.03, SY0, FL + 1.0), 0.004)
for i, z in enumerate((0.12, 0.6, 1.05, 1.5, 1.95)):
    box('wood', (0.42, SL + 0.04, 0.03), (SX, SY0, FL + z), 0.008)
    if i < 4:
        spot(f'shelf_{i}', (SX, SY0, FL + z + 0.016), 90, length=SL)
box('dark', (0.46, SL + 0.08, 0.1), (SX + 0.01, SY0, FL + 2.06), 0.012)
# the till counter by the display window (front left), a cash box spot
TX, TY = -2.25, -3.05
box('wood', (1.4, 0.55, 0.92), (TX, TY, FL + 0.46), 0.012)
box('dark', (1.5, 0.62, 0.04), (TX, TY, FL + 0.94), 0.01)
box('dark', (1.32, 0.02, 0.8), (TX, TY - 0.28, FL + 0.48), 0.006)
spot('till', (TX + 0.3, TY + 0.05, FL + 0.96), 0)
spot('till_card', (TX - 0.35, TY - 0.1, FL + 0.96), 0)
# the blind-box counter (right wall, gift-shop side): glass-fronted, a stepped riser for the series on top
BX, BY = X1 - T - 0.36, -1.0
cabinet(BX, BY, 1.5, 0.6, 0.92, -90, glass_h=0.0)
spot('blindbox_display', (BX + 0.05, BY - 0.35, FL + 0.93), -90)
spot('blindbox_card', (BX - 0.2, BY + 0.45, FL + 0.93), -90)
for i, (h, dx) in enumerate(((0.06, -0.12), (0.14, 0.0), (0.22, 0.12))):  # steps up toward the wall
    box('dark', (0.14, 0.8, h), (BX + dx + 0.05, BY + 0.25, FL + 0.93 + h / 2), 0.008)
    spot(f'riser_{i}', (BX + dx + 0.05, BY + 0.25, FL + 0.93 + h), -90, length=0.78)
label('bobble', (BX - 0.24, BY - 0.35, FL + 0.95), -90, 25, 0.24)  # r11-toys: facing the shop (it faced the wall)
# postcard spinner: a wire tower on a cast base
PX, PYc = 0.15, -2.2
add('iron', tk.lathe('spin', [(0, 0), (0.28, 0), (0.29, 0.02), (0.06, 0.05), (0.025, 0.08), (0.02, 1.75), (0.03, 1.78), (0, 1.8)], n=18))
tk.move(parts['iron'][-1], (PX, PYc, FL))
for z in (0.55, 0.95, 1.35, 1.7):
    for k in range(4):
        a_ = math.radians(45 + 90 * k)
        ring = tk.tube('wire', [(PX + math.cos(a_) * 0.04, PYc + math.sin(a_) * 0.04, FL + z), (PX + math.cos(a_) * 0.2, PYc + math.sin(a_) * 0.2, FL + z)], 0.005, n=5)
        add('iron', ring)
spot('postcards', (PX, PYc, FL), 0)
# keychain board on the left wall, between the souvenir shelves and case A (r11-toys: was on the partition)
KY = -0.07
box('wood', (0.03, 1.0, 0.7), (X0 + T + 0.03, KY, FL + 1.55), 0.01)
for i in range(4):
    for j in range(3):
        y = KY + 0.36 - i * 0.24
        add('brass', tk.tube('peg', [(X0 + T + 0.045, y, FL + 1.35 + j * 0.2), (X0 + T + 0.15, y, FL + 1.37 + j * 0.2)], 0.005, n=4))
        spot(f'key_{i}_{j}', (X0 + T + 0.14, y, FL + 1.36 + j * 0.2), 90)
# antler-hat rack: a coat tree by the door
HX, HY = X1 - T - 0.25, 0.2  # r11-toys: between the blind-box counter and case C (the T-shirt wall took the corner)
spot('hat_tree', (HX, HY, FL), 0)
add('dark', tk.lathe('tree', [(0, 0), (0.22, 0), (0.22, 0.04), (0.04, 0.08), (0.03, 1.7), (0.045, 1.74), (0.02, 1.8), (0, 1.81)], n=14))
tk.move(parts['dark'][-1], (HX, HY, FL))
for k in range(4):
    a_ = math.radians(90 * k + 20)
    add('brass', tk.tube('hook', [(HX, HY, FL + 1.62), (HX + math.cos(a_) * 0.16, HY + math.sin(a_) * 0.16, FL + 1.7), (HX + math.cos(a_) * 0.2, HY + math.sin(a_) * 0.2, FL + 1.78)], 0.01, n=6))
    spot(f'hat_{k}', (HX + math.cos(a_) * 0.18, HY + math.sin(a_) * 0.18, FL + 1.7), 90 * k + 20)
# lights: warm pendants (gift shop) and a spot over each case (museum)
for x, y in ((0, -2.0), (-1.2, 2.3)):  # (the second over the information counter)
    add('iron', tk.lathe('shade', [(0.0, 0.3), (0.012, 0.3), (0.012, 0.18), (0.05, 0.16), (0.2, 0.02), (0.21, 0.0)], n=18))
    tk.move(parts['iron'][-1], (x, y, CEIL - 0.62))
    spot(f'lamp_{x:+.1f}_{y:+.1f}', (x, y, CEIL - 0.6), 0)
spot('door_in', (1.7, Y0 + 0.9, FL), 0)
spot('door_out', (1.7, Y0 - 1.2, 0), 180)
spot('interior', (0, 0, FL), 0, half=[W / 2 - T, D / 2 - T, (CEIL - FL) / 2])

# ------------------------------------------------------------------ join, UV, export
static = []
for k, obs in parts.items():
    if not obs:
        continue
    j = tkit.obj_join(obs, 'an_' + k)
    tkit.assign(j, M[k])
    static.append(j)
static = tkit.obj_join(static, "annex_static")
print("STATIC", static, len(static.data.polygons))
tkit.cube_uv(static)
tk.smooth(static, 40)
gl = tkit.obj_join(glass, 'annex_glass')
tkit.assign(gl, GLASS)
sg = tkit.obj_join(signs, 'annex_signs')
lb = tkit.obj_join(labels, 'annex_labels')
print('tris', tkit.tris([static, gl, sg, lb, door]))
tkit.export([static, gl, sg, lb, door] + list(spots.values()), 'annex.glb')
tkit.preview(os.path.join(tkit.BUILD, 'annex_out.png'), cam=((-7.5, -10.5, 4.0), (0, 0, 1.8)), lens=30, samples=12)
for o in (static,):
    pass
tkit.preview(os.path.join(tkit.BUILD, 'annex_in.png'), cam=((1.6, -3.6, 1.9), (-0.5, 2.5, 1.0)), lens=20, samples=12)
tkit.preview(os.path.join(tkit.BUILD, 'annex_back.png'), cam=((1.2, -0.6, 1.7), (-1.2, 3.6, 1.3)), lens=22, samples=12)
