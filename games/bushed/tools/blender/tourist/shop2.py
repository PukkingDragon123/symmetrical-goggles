"""BUSHED r10-tourist round 2: the gift shop filled to the rafters (blender -b -P tools/blender/tourist/shop2.py [-- --fast]).

Every piece is built at its own origin (floor z = 0, front toward -Y, wall pieces with their back on y = 0) and placed
by src/places/tourist/shop.ts. Output: public/assets/models/tourist/shop2.glb.
  s2_rack, s2_rack_prints   a black gridwall with six face-out arms of T-shirts and hoodies on wooden hangers, each
                            arm a stack of three garments (cotton jersey, ribbed hems, hoods, kangaroo pockets,
                            drawstrings), the front one printed (s2_tees.png: public-domain engravings and WPA art)
  s2_patches, s2_patch_faces   a pine-framed pegboard of embroidered patches on kraft backer cards, hung on chrome
                            peg hooks, and two sticker sheets in cello bags
  s2_plush                  a plush Sasquatch (faux fur, felt muzzle, palms and soles, safety eyes, stitched smile)
  s2_bin, s2_bin_card       an oak half-barrel bin with iron hoops and a price card on a wire stake
  s2_candy, s2_candy_label  a glass candy jar of maple-leaf sugar candies with a tin lid and a paper label
  s2_moose, s2_moose_mount  the game's bull moose (WildMesh 3D, CC BY 4.0) cut at the neck as a shoulder mount on an
                            oak shield with a brass plate
  s2_photoop, s2_photoop_face, s2_photoop_cap   a stand-in-and-smile cutout board: the roadside statue photographed
                            front-on, printed on plywood, cut round its outline with a face hole, white sign-painter's
                            edge, braced at the back, and a plank caption
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tk  # noqa: E402
import tkit  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts'))
import pxgeo  # noqa: E402  (r11-toys)

FAST = '--fast' in sys.argv
SMP = 4 if FAST else 12
B = tkit.BUILD
K = 1 / 0.574
FONTS = os.path.expanduser('~/.cache/bushed-print/fonts')
OSWALD = os.path.join(FONTS, 'BarlowCondensed-Bold.ttf')  # a static face: the variable Oswald drops glyphs in Blender
SLAB = os.path.join(FONTS, 'AlfaSlabOne-Regular.ttf')
tkit.reset()
random.seed(7)
out = []


def lin(h):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def MB(elems, res, name):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = mb.render_resolution = res
    mb.threshold = 0.6
    for e in elems:
        if e[0] == 'E':
            el = mb.elements.new(type='ELLIPSOID')
            el.co, el.radius = e[1], K
            el.size_x, el.size_y, el.size_z = e[2]
            el.use_negative = len(e) > 3 and e[3]
        else:
            a, b = Vector(e[1]), Vector(e[2])
            d = b - a
            el = mb.elements.new(type='CAPSULE')
            el.co, el.radius, el.size_x = (a + b) / 2, K * e[3], max(1e-4, d.length / 2)
            el.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized()) if d.length > 1e-6 else el.rotation
    ob = bpy.data.objects.new(name, mb)
    tk.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    return tk.link(bpy.data.objects.new(name, me))


def quad(name, c, r, u, w, h, mat, uv=(0, 0, 1, 1)):
    c, r, u = Vector(c), Vector(r).normalized(), Vector(u).normalized()
    V = [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2, c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2]
    o = tk.from_pydata(name, [tuple(v) for v in V], [[0, 1, 2, 3]])
    if o.data.polygons[0].normal.dot(r.cross(u)) < 0:  # from_pydata's normal fix can turn a lone quad round
        o.data.flip_normals()
    uvl = o.data.uv_layers.new(name='UVMap')
    u0, v0, u1, v1 = uv
    corner = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for li in o.data.polygons[0].loop_indices:  # by vertex, whatever the loop order
        uvl.data[li].uv = corner[o.data.loops[li].vertex_index]
    tkit.assign(o, mat)
    return o


def cellr(i, j, w=1, h=1):
    """UV rect of an s2_prints.jpg cell (8 x 8 grid, row 0 at the top)"""
    return (i / 8, 1 - (j + h) / 8, (i + w) / 8, 1 - j / 8)


def bvh(o):
    return BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])


def conform(name, target, cx, cz, w, h, mat, uv, nx=12, nz=12, off=0.0012, tree=None):
    """a decal grid in the XZ plane, each vertex shot along +Y onto the target's front and set just proud of it"""
    tree = tree or bvh(target)
    V, F, T = [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = cx - w / 2 + w * i / nx, cz - h / 2 + h * j / nz
            hit = tree.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)))
            y = (hit[0].y if hit[0] is not None else 0.0) - off
            V.append((x, y, z))
            T.append((uv[0] + (uv[2] - uv[0]) * i / nx, uv[1] + (uv[3] - uv[1]) * j / nz))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            F.append([a, a + 1, a + nx + 2, a + nx + 1])
    o = tk.from_pydata(name, V, F)
    uvl = o.data.uv_layers.new(name='UVMap')
    for p in o.data.polygons:
        for li, vi in zip(p.loop_indices, p.vertices):
            uvl.data[li].uv = T[vi]
    tkit.assign(o, mat)
    return o


def done(o, size=1024, tris=None):
    if tris:
        tk.decimate(o, tris)
    tkit.bake(o, size if not FAST else min(size, 512), SMP)
    out.append(o)
    return o


def mirror_outline(half):
    """half = [(x, z), ...] from the bottom centre round the right side to the top centre (x >= 0): CCW full outline"""
    left = [(-x, z) for x, z in reversed(half[1:-1])]
    return half + left


def text(s, size, font, at, mat, depth=0.003, spacing=1.0, maxw=None, face='silkb'):
    """r11-toys: raised pixel type (tools/fonts/pxgeo.py; no vector font anywhere). size is the old em size: the caps come
    out 0.7 of it, centred where the old caps sat (baseline at[2]), squeezed to maxw; font is ignored"""
    W_ = pxgeo.mask(s, face).shape[1]
    cap = {'silkb': 5, 'silk': 5, 'micro': 5, 'ps2p': 7, 'j10': 10, 'j15': 15, 'ggd': 16}[face]
    px = 0.7 * size / cap
    if maxw:
        px = min(px, maxw / W_)
    o = pxgeo.words(s, face, px=px, at=(0, 0, 0), depth=depth)
    V = tk.verts(o)
    tk.set_verts(o, V + np.array([at[0], at[1] + 0.001, at[2] + 0.35 * size - (V[:, 2].min() + V[:, 2].max()) / 2]))
    tkit.assign(o, mat)
    return o


# ------------------------------------------------------------------ materials
def cotton(name, hexc):
    return tkit.paint_mat(name, lin(hexc), rough=0.93, ao=0.9, ao_dist=0.04, var=0.07, var_scale=14, under='denim_fabric', bump=0.35, bump_scale=900)


chrome = tkit.paint_mat('s2_chrome', (0.62, 0.62, 0.62), rough=0.22, metal=1.0, ao=0.4, ao_dist=0.03, var=0.04, bump=0.0)
powder = tkit.paint_mat('s2_powder', (0.018, 0.018, 0.018), rough=0.55, ao=0.6, ao_dist=0.03, var=0.05, bump=0.15, bump_scale=200)
pine = tkit.photo_mat('s2_pine', 'stained_pine', 0.6, tint=(0.95, 0.78, 0.58), ao=0.6, ao_dist=0.04)
oak = tkit.photo_mat('s2_oak', 'wood_cabinet_worn_long', 0.6, tint=(0.72, 0.5, 0.32), ao=0.6, ao_dist=0.04)
hanger_wood = tkit.photo_mat('s2_hanger', 'stained_pine', 0.3, tint=(0.75, 0.52, 0.3), rough_k=0.7, ao=0.4, ao_dist=0.02)
green_paint = tkit.paint_mat('s2_green', lin('#2d4a36'), rough=0.6, ao=0.7, ao_dist=0.03, var=0.06, under='wood_planks', bump=0.2)
cream_paint = tkit.paint_mat('s2_cream', lin('#efe3c4'), rough=0.55, ao=0.5, ao_dist=0.02, var=0.04, bump=0.1)
kraft = tkit.photo_mat('s2_kraft', 'denim_fabric', 0.2, tint=(0.62, 0.45, 0.28), sat=0.0, val=1.4, ao=0.4, ao_dist=0.01)
iron = tkit.paint_mat('s2_iron', (0.03, 0.03, 0.03), rough=0.5, metal=0.6, ao=0.6, ao_dist=0.04, var=0.15, under='rusty_metal_02', bump=0.25)
brass = tkit.photo_mat('s2_brass', 'metal_plate', 0.5, tint=(0.95, 0.7, 0.35), sat=0.2, metal=1.0, ao=0.5, ao_dist=0.02, rough_k=0.6)
TEES = tkit.image_mat('s2_tees', os.path.join(B, 's2_tees.png'), 0.92, alpha=True)
PRINTS = tkit.image_mat('s2_prints', os.path.join(B, 's2_prints.jpg'), 0.85)
GLASS = tkit.glass_mat('glass_s2')
CELLO = tkit.glass_mat('glass_s2_cello', tint=(0.97, 0.97, 0.97), rough=0.12)


# ================================================================== garments
def tee_outline():
    return mirror_outline([(0, -0.70), (0.226, -0.70), (0.231, -0.46), (0.236, -0.225), (0.284, -0.292), (0.347, -0.212),
                           (0.262, -0.07), (0.222, -0.035), (0.19, -0.022), (0.078, -0.004), (0.06, -0.03), (0.034, -0.05), (0, -0.056)])


def hoodie_outline():
    return mirror_outline([(0, -0.71), (0.238, -0.71), (0.242, -0.45), (0.246, -0.245), (0.276, -0.29), (0.284, -0.6), (0.29, -0.655),
                           (0.345, -0.655), (0.343, -0.6), (0.322, -0.2), (0.25, -0.05), (0.2, -0.03), (0.085, -0.008), (0.062, -0.045),
                           (0.034, -0.068), (0, -0.074)])


def drape(o, amp, seed, chest=(-0.1, -0.44)):
    """vertical folds that grow toward the hem, a soft forward belly, sleeves that hang a touch behind"""
    rs = np.random.RandomState(seed)
    V = tk.verts(o)
    x, z = V[:, 0], V[:, 2]
    grow = np.clip((chest[0] - z) / 0.6, 0, 1) ** 1.6
    flat = 1 - 0.75 * ((z < chest[0]) & (z > chest[1]) & (np.abs(x) < 0.16))
    ph = rs.uniform(0, 6.28, 3)
    f = np.sin(x * 52 + ph[0]) * 0.6 + np.sin(x * 23 + ph[1]) * 0.4 + np.sin(x * 9 + z * 6 + ph[2]) * 0.3
    V[:, 1] += amp * grow * flat * f
    V[:, 1] -= 0.012 * np.clip(1 - (x / 0.26) ** 2, 0, 1) * np.clip((0.0 - z) / 0.3, 0, 1)
    V[:, 1] += 0.012 * np.clip((np.abs(x) - 0.24) / 0.1, 0, 1)
    tk.set_verts(o, V)


def tee_master():
    o = tk.slab('tee', tee_outline(), 0.03, plane='XZ', bevel=0.012, segs=3)
    tkit.remesh(o, 0.0055, smooth_iter=2)
    drape(o, 0.006, 1)
    # the neck rib and the sleeve hems: soft rolls
    rib = tk.tube('rib', [(x, 0.0, -0.004 - 0.052 * (1 - (x / 0.078) ** 2)) for x in np.linspace(-0.078, 0.078, 13)], 0.006, n=8, squash=1.6)
    tk.decimate(o, 950)
    return tkit.obj_join([o, rib], 'tee')


def hoodie_master():
    o = tk.slab('hoodie', hoodie_outline(), 0.036, plane='XZ', bevel=0.015, segs=3)
    tkit.remesh(o, 0.0055, smooth_iter=2)
    drape(o, 0.004, 2, chest=(-0.1, -0.62))
    parts = [o]
    parts.append(MB([('E', (0, 0.04, -0.02), (0.125, 0.045, 0.1)), ('E', (0, 0.03, 0.03), (0.08, 0.04, 0.06))], 0.006, 'hood'))
    parts.append(tk.tube('band', [(x, 0.0, -0.69) for x in np.linspace(-0.24, 0.24, 9)], 0.021, n=10, squash=1.0, cap0='flat', cap1='flat'))
    for sx in (1, -1):
        parts.append(tk.tube('cuff', [(sx * 0.316, 0.0, -0.66), (sx * 0.317, 0.0, -0.625)], 0.032, n=10, squash=0.75))
    tree = bvh(o)
    for sx in (1, -1):
        pts = []
        for k, z in enumerate(np.linspace(-0.05, -0.27, 8)):
            x = sx * (0.035 + 0.006 * k / 7)
            h = tree.ray_cast(Vector((x, -3, z)), Vector((0, 1, 0)))
            pts.append((x, (h[0].y if h[0] else -0.02) - 0.004, z))
        parts.append(tk.tube('cord', pts, 0.0028, n=6))
        parts.append(tk.tube('aglet', [pts[-1], (pts[-1][0], pts[-1][1], pts[-1][2] - 0.022)], 0.0034, n=6))
    h = tree.ray_cast(Vector((0, -3, -0.55)), Vector((0, 1, 0)))
    py = (h[0].y if h[0] else -0.02)
    pk = tk.slab('pocket', [(-0.15, -0.635), (0.15, -0.635), (0.12, -0.47), (-0.12, -0.47)], 0.008, plane='XZ', at=py - 0.002, bevel=0.003, segs=2)
    parts.append(pk)
    tk.decimate(o, 1000)
    tk.decimate(parts[1], 500)
    return tkit.obj_join(parts, 'hoodie'), [p for p in parts[1:]]


def hanger():
    shoulder = [(x, 0.0, 0.004 - 0.035 * abs(x / 0.205) ** 1.3) for x in np.linspace(-0.205, 0.205, 11)]
    a = tk.tube('hgr', shoulder, 0.0085, n=8, squash=0.55)
    hook = tk.tube('hook', [(0, 0, 0.004), (0, 0, 0.04), (0.012, 0, 0.068), (0.002, 0, 0.088), (-0.013, 0, 0.078)], 0.0022, n=6)
    tkit.assign(a, hanger_wood)
    tkit.assign(hook, chrome)
    return [a, hook]


def build_rack():
    parts, decals = [], []
    # the gridwall: a welded frame, wires every 7.5 cm, two standoffs per side
    X0, X1, Z0, Z1 = -0.86, 0.86, 0.42, 2.2
    fr = tk.tube('frame', [(X0, -0.025, Z0), (X1, -0.025, Z0), (X1, -0.025, Z1), (X0, -0.025, Z1)], 0.007, n=8, closed=True)
    tkit.assign(fr, powder)
    parts.append(fr)
    for x in np.arange(X0 + 0.075, X1 - 0.03, 0.075):
        w = tk.tube('w', [(x, -0.025, Z0), (x, -0.025, Z1)], 0.0032, n=6, cap0='flat', cap1='flat')
        tkit.assign(w, powder)
        parts.append(w)
    for z in np.arange(Z0 + 0.075, Z1 - 0.03, 0.075):
        w = tk.tube('w', [(X0, -0.022, z), (X1, -0.022, z)], 0.0032, n=6, cap0='flat', cap1='flat')
        tkit.assign(w, powder)
        parts.append(w)
    for x in (X0 + 0.04, X1 - 0.04):
        for z in (Z0 + 0.1, Z1 - 0.1):
            s = tk.cyl('so', 0.012, -0.025, 0.0, n=10, at=(x, z), axis='Y', bevel=0.002, segs=1)
            tkit.assign(s, powder)
            parts.append(s)
    # header board with raised letters
    hb = tk.rbox('hdr', (1.5, 0.03, 0.16), (0, -0.03, Z1 + 0.1), bevel=0.008, segs=2)
    tkit.assign(hb, green_paint)
    parts.append(hb)
    parts.append(text('T-SHIRTS · KANGOUROUS · HOODIES', 0.068, OSWALD, (0, -0.046, Z1 + 0.074), cream_paint, depth=0.004, maxw=1.36))
    # garments
    tee = tee_master()
    hood, _ = hoodie_master()
    TEE_UV = {'A': (0.0, 0.0, 0.25, 1.0), 'B': (0.25, 0.0, 0.5, 1.0), 'C': (0.5, 0.0, 0.75, 1.0), 'H': (0.75, 0.0, 1.0, 1.0)}
    arms = [  # x, z of the arm, kind, print, colours front to back
        (-0.56, 2.0, 'tee', 'A', ['#b8b7b2', '#3e5a3a', '#9a2f25']),
        (0.0, 2.0, 'tee', 'B', ['#efe9de', '#2b3a55', '#b8b7b2']),
        (0.56, 2.0, 'tee', 'C', ['#d9c7a2', '#6f2d24', '#3e5a3a']),
        (-0.56, 1.2, 'hood', 'H', ['#c6c9cb', '#2b3a55', '#6b6b6b']),
        (0.0, 1.2, 'tee', 'A', ['#a8c1d4', '#efe9de', '#c9a43a']),
        (0.56, 1.2, 'hood', 'H', ['#d8cbb1', '#3e5a3a', '#9a2f25']),
    ]
    mats = {}
    for ax, az, kind, pr, cols in arms:
        arm = tk.tube('arm', [(ax, -0.02, az + 0.03), (ax, -0.4, az + 0.075)], 0.0075, n=10, cap0='flat', cap1='round')
        tkit.assign(arm, chrome)
        ball = tk.lathe('ball', [(0, -0.012), (0.011, -0.008), (0.013, 0), (0.011, 0.008), (0, 0.012)], n=12)
        tk.move(ball, (ax, -0.405, az + 0.076))
        tkit.assign(ball, chrome)
        br = tk.rbox('brk', (0.03, 0.025, 0.07), (ax, -0.03, az + 0.02), bevel=0.004, segs=1)
        tkit.assign(br, chrome)
        parts += [arm, ball, br]
        for k, (y, c) in enumerate(zip((-0.34, -0.25, -0.16), cols)):
            hz = az + 0.03 + 0.045 * (-y - 0.02) / 0.38 - 0.088
            src = tee if kind == 'tee' else hood
            g = tk.link(bpy.data.objects.new('g', src.data.copy()))
            m = mats.get(c) or cotton('s2_cotton_' + c[1:], c)
            mats[c] = m
            tkit.assign(g, m)
            dz = -0.006 * k
            tk.move(g, (ax, y, hz + dz))
            parts.append(g)
            for hp in hanger():
                tk.move(hp, (ax, y, hz + dz))
                parts.append(hp)
            if k == 0:
                if kind == 'tee':
                    d = conform('s2_print', g, ax, hz - 0.27, 0.3, 0.3, TEES, TEE_UV[pr], 14, 14)
                else:
                    d = conform('s2_print', g, ax, hz - 0.27, 0.3, 0.3, TEES, TEE_UV[pr], 14, 14)
                decals.append(d)
    for o in (tee, hood):
        bpy.data.objects.remove(o, do_unlink=True)
    rack = tkit.obj_join(parts, 's2_rack')
    tk.smooth(rack, 50)
    done(rack, 2048)
    pr = tkit.obj_join(decals, 's2_rack_prints')
    out.append(pr)
    print('rack', tk.tri_count(rack), 'prints', tk.tri_count(pr))
    return rack, pr


# ================================================================== the patch board (wall piece, back on y = 0)
def peg_post(t, col, co):
    sep = t.n('ShaderNodeSeparateXYZ')
    t.l(co, sep.inputs[0])
    P = 0.0254
    dx = t.math('SUBTRACT', t.math('FLOORED_MODULO', sep.outputs[0], P), P / 2)
    dz = t.math('SUBTRACT', t.math('FLOORED_MODULO', sep.outputs[2], P), P / 2)
    d = t.math('SQRT', t.math('ADD', t.math('MULTIPLY', dx, dx), t.math('MULTIPLY', dz, dz)))
    hole = t.math('LESS_THAN', d, 0.0034)
    return t.mix(col, (0.02, 0.015, 0.01), hole)


def build_patches():
    W, H = 0.92, 1.0
    parts, faces = [], []
    board_mat = tkit.paint_mat('s2_pegboard', lin('#8a6a48'), rough=0.8, ao=0.6, ao_dist=0.03, var=0.06, under='wood_cabinet_worn_long', bump=0.25,
                               post=peg_post)
    pb = tk.rbox('peg', (W, 0.006, H), (0, -0.02, H / 2), bevel=0.001, segs=1)
    tkit.assign(pb, board_mat)
    parts.append(pb)
    for (x, z, w, h) in ((0, H + 0.02, W + 0.08, 0.04), (0, -0.02, W + 0.08, 0.04), (-W / 2 - 0.02, H / 2, 0.04, H), (W / 2 + 0.02, H / 2, 0.04, H)):
        f = tk.rbox('fr', (w, 0.04, h), (x, -0.02, z), bevel=0.007, segs=2)
        tkit.assign(f, pine)
        parts.append(f)
    hb = tk.rbox('hdr', (W + 0.08, 0.03, 0.15), (0, -0.03, H + 0.115), bevel=0.008, segs=2)
    tkit.assign(hb, green_paint)
    parts.append(hb)
    parts.append(text('ÉCUSSONS · PATCHES', 0.058, OSWALD, (0, -0.046, H + 0.12), cream_paint, depth=0.004, maxw=W - 0.04))
    parts.append(text('6 $ BRODÉS · EMBROIDERED     AUTOCOLLANTS 3 $', 0.026, OSWALD, (0, -0.046, H + 0.064), cream_paint, depth=0.003, maxw=W - 0.04))
    cells = [(i, 2) for i in range(8)] + [(i, 3) for i in range(4)]
    random.shuffle(cells)
    k = 0
    for row in range(3):
        for col in range(4):
            x = -0.315 + col * 0.21
            z = H - 0.12 - row * 0.235
            # chrome peg hook from the board, tip turned up
            hk = tk.tube('hk', [(x, -0.022, z + 0.02), (x, -0.09, z + 0.02), (x, -0.12, z + 0.03)], 0.0025, n=6)
            tkit.assign(hk, chrome)
            parts.append(hk)
            # kraft backer card with a euro slot header, the patch stitched on
            cw, ch = 0.13, 0.19
            cd = tk.rbox('card', (cw, 0.0015, ch), (x, -0.045, z - ch / 2 + 0.03), bevel=0.0007, segs=1)
            tkit.assign(cd, kraft)
            parts.append(cd)
            slot = tk.rbox('slot', (0.03, 0.002, 0.006), (x, -0.0458, z + 0.02), bevel=0.003, segs=2)
            tkit.assign(slot, powder)
            parts.append(slot)
            pz = z - 0.075
            ps = 0.1
            patch = tk.rbox('patch', (ps, 0.004, ps), (x, -0.048, pz), bevel=0.01, segs=3)
            tkit.assign(patch, cream_paint)
            parts.append(patch)
            r = 0.01
            loop = []
            for (cx, cz, a0) in ((ps / 2 - r, ps / 2 - r, 0), (-ps / 2 + r, ps / 2 - r, 90), (-ps / 2 + r, -ps / 2 + r, 180), (ps / 2 - r, -ps / 2 + r, 270)):
                for a in np.linspace(a0, a0 + 90, 4):
                    loop.append((x + cx + r * math.cos(math.radians(a)), -0.0505, pz + cz + r * math.sin(math.radians(a))))
            mer = tk.tube('merrow', loop, 0.0028, n=6, closed=True)
            tkit.assign(mer, tkit.paint_mat('s2_thread', lin('#3a2c22'), rough=0.85, var=0.2, var_scale=200, bump=0.6, bump_scale=1500))
            parts.append(mer)
            i, j = cells[k]
            k += 1
            faces.append(quad('pf', (x, -0.0502, pz), (1, 0, 0), (0, 0, 1), ps - 0.006, ps - 0.006, PRINTS, cellr(i, j)))
    # sticker sheets in cello bags along the bottom
    for n, x in enumerate((-0.21, 0.21)):
        z = 0.2
        hk = tk.tube('hk', [(x, -0.022, z + 0.13), (x, -0.08, z + 0.13), (x, -0.105, z + 0.14)], 0.0025, n=6)
        tkit.assign(hk, chrome)
        parts.append(hk)
        bag = tk.rbox('bag', (0.25, 0.003, 0.27), (x, -0.045, z), bevel=0.0012, segs=1)
        tkit.assign(bag, CELLO)
        parts.append(bag)
        hdr = tk.rbox('bh', (0.25, 0.004, 0.035), (x, -0.045, z + 0.125), bevel=0.001, segs=1)
        tkit.assign(hdr, cream_paint)
        parts.append(hdr)
        faces.append(quad('sf', (x, -0.0475, z - 0.012), (1, 0, 0), (0, 0, 1), 0.23, 0.23, PRINTS, cellr(2 * n, 5, 2, 2)))
    board = tkit.obj_join(parts, 's2_patches')
    done(board, 2048)
    pf = tkit.obj_join(faces, 's2_patch_faces')
    out.append(pf)
    print('patches', tk.tri_count(board))


# ================================================================== the plush Sasquatch (0.31 m, standing, front -Y)
def build_plush():
    fur = tkit.photo_mat('s2_plushfur', 'faux_fur_geometric', 0.12, tint=(0.42, 0.26, 0.15), sat=0.7, ao=0.8, ao_dist=0.02, bump=0.6)
    felt = tkit.paint_mat('s2_felt', lin('#c9a27a'), rough=0.95, ao=0.6, ao_dist=0.02, var=0.08, var_scale=40, under='wool_boucle', bump=0.4, bump_scale=500)
    feltd = tkit.paint_mat('s2_feltd', lin('#3b2418'), rough=0.95, ao=0.5, ao_dist=0.02, var=0.08, var_scale=40, under='wool_boucle', bump=0.4, bump_scale=500)
    eye = tkit.paint_mat('s2_eye', (0.004, 0.004, 0.004), rough=0.12, ao=0.2, var=0.0, bump=0.0)
    thread = tkit.paint_mat('s2_smile', lin('#1e120c'), rough=0.8, var=0.1, bump=0.3, bump_scale=1500)
    tag = tkit.paint_mat('s2_tag', lin('#f2efe8'), rough=0.6, var=0.03, bump=0.1)
    body = MB([('E', (0, 0, 0.125), (0.078, 0.062, 0.088)), ('E', (0, -0.018, 0.1), (0.066, 0.05, 0.07)),
               ('E', (0, -0.004, 0.228), (0.066, 0.06, 0.06)), ('E', (0, 0.004, 0.268), (0.042, 0.042, 0.034)),
               ('E', (0, -0.046, 0.247), (0.05, 0.02, 0.012)),
               ('C', (0.068, -0.004, 0.18), (0.098, -0.022, 0.07), 0.026), ('C', (-0.068, -0.004, 0.18), (-0.098, -0.022, 0.07), 0.026),
               ('C', (0.036, 0, 0.075), (0.042, -0.008, 0.028), 0.032), ('C', (-0.036, 0, 0.075), (-0.042, -0.008, 0.028), 0.032),
               ('E', (0.062, -0.004, 0.24), (0.012, 0.01, 0.015)), ('E', (-0.062, -0.004, 0.24), (0.012, 0.01, 0.015))], 0.0045, 'plush')
    tkit.assign(body, fur)
    muz = MB([('E', (0, -0.056, 0.212), (0.042, 0.022, 0.03))], 0.003, 'muz')
    tkit.assign(muz, felt)
    feet = MB([('E', (sx * 0.044, -0.024, 0.015), (0.031, 0.05, 0.016)) for sx in (1, -1)], 0.0035, 'feet')
    tkit.assign(feet, felt)
    palms = MB([('E', (sx * 0.1, -0.033, 0.066), (0.016, 0.012, 0.02)) for sx in (1, -1)], 0.003, 'palms')
    tkit.assign(palms, felt)
    nose = MB([('E', (0, -0.077, 0.223), (0.016, 0.01, 0.01))], 0.0025, 'nose')
    tkit.assign(nose, feltd)
    parts = [body, muz, feet, palms, nose]
    tb, tm = bvh(body), bvh(muz)
    for sx in (1, -1):
        h = tb.ray_cast(Vector((sx * 0.024, -1, 0.236)), Vector((0, 1, 0)))
        y = h[0].y if h[0] else -0.06
        e = tk.lathe('eye', [(0, -0.0085), (0.006, -0.006), (0.0085, 0), (0.006, 0.006), (0, 0.0085)], n=12)
        tk.move(e, (sx * 0.024, y + 0.002, 0.236))
        tkit.assign(e, eye)
        parts.append(e)
    pts = []
    for x in np.linspace(-0.019, 0.019, 9):
        z = 0.197 + 0.008 * (x / 0.019) ** 2
        h = tm.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
        pts.append((x, (h[0].y if h[0] else -0.075) - 0.0004, z))
    sm = tk.tube('smile', pts, 0.0017, n=6)
    tkit.assign(sm, thread)
    parts.append(sm)
    tg = tk.rbox('tag', (0.002, 0.022, 0.03), (0.083, 0.0, 0.05), bevel=0.0005, segs=1)
    tk.rotate(tg, 12, 'Y', (0.083, 0, 0.05))
    tkit.assign(tg, tag)
    parts.append(tg)
    p = tkit.obj_join(parts, 's2_plush')
    tk.smooth(p)
    done(p, 1024, 6000)
    print('plush', tk.tri_count(p))
    return p


# ================================================================== the half-barrel bin (origin at the floor centre)
def build_bin():
    parts = []
    n = 20
    R0, R1, Hh = 0.27, 0.31, 0.52
    for k in range(n):
        a = 360 * k / n
        st = tk.rbox('stave', (2 * math.pi * R1 / n - 0.004, 0.024, Hh), (0, 0, Hh / 2), bevel=0.004, segs=2)
        V = tk.verts(st)
        r = R0 + (R1 - R0) * V[:, 2] / Hh
        V[:, 1] -= r
        tk.set_verts(st, V)
        tk.rotate(st, a + random.uniform(-0.6, 0.6), 'Z')
        tkit.assign(st, oak)
        parts.append(st)
    for z in (0.08, 0.44):
        r = R0 + (R1 - R0) * z / Hh + 0.014
        hp = tk.tube('hoop', [(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.006, n=6,
                     squash=3.0, closed=True)
        tkit.assign(hp, iron)
        parts.append(hp)
    fb = tk.cyl('false', R1 - 0.02, 0.3, 0.32, n=32, bevel=0.003, segs=1)
    tkit.assign(fb, oak)
    parts.append(fb)
    st = tk.tube('stake', [(0.2, -0.2, 0.31), (0.2, -0.2, 0.72)], 0.0025, n=6)
    tkit.assign(st, iron)
    parts.append(st)
    b = tkit.obj_join(parts, 's2_bin')
    done(b, 1024)
    c = quad('s2_bin_card', (0.2, -0.206, 0.78), (1, 0, 0), (0, 0, 1), 0.22, 0.11, PRINTS, cellr(6, 4, 2, 1))
    back = quad('cb', (0.2, -0.204, 0.78), (-1, 0, 0), (0, 0, 1), 0.22, 0.11, PRINTS, cellr(6, 4, 2, 1))
    c = tkit.obj_join([c, back], 's2_bin_card')
    out.append(c)


# ================================================================== the maple candy jar (on a counter, origin at its foot)
def leaf_outline(s):
    half = [(0.0, -0.5), (0.02, -0.5), (0.024, -0.25), (0.27, -0.3), (0.23, -0.2), (0.47, 0.02), (0.39, 0.06), (0.44, 0.2), (0.3, 0.15),
            (0.32, 0.3), (0.2, 0.22), (0.24, 0.44), (0.12, 0.33), (0.1, 0.41), (0.0, 0.52)]
    return [(x * s, z * s) for x, z in mirror_outline(half)]


def build_candy():
    candy = tkit.paint_mat('s2_candy', lin('#c98e4f'), rough=0.62, ao=0.5, ao_dist=0.01, var=0.18, var_scale=60, bump=0.9, bump_scale=900)
    tin = tkit.paint_mat('s2_tin', lin('#8e1f1a'), rough=0.4, metal=0.3, ao=0.5, ao_dist=0.01, var=0.06, bump=0.1,
                         chip=((0.6, 0.6, 0.58), 0.08))
    prof_out = [(0.0, 0.0), (0.066, 0.0), (0.072, 0.006), (0.074, 0.02), (0.074, 0.19), (0.066, 0.205), (0.054, 0.215), (0.052, 0.23)]
    prof_in = [(0.047, 0.23), (0.048, 0.214), (0.06, 0.203), (0.068, 0.188), (0.068, 0.02), (0.062, 0.008), (0.0, 0.008)]
    jar = tk.lathe('jar', prof_out + prof_in, n=40)
    tkit.assign(jar, GLASS)
    lid = tk.lathe('lid', [(0, 0.226), (0.058, 0.226), (0.06, 0.232), (0.06, 0.25), (0.056, 0.255), (0.02, 0.256), (0.016, 0.262), (0.018, 0.274),
                           (0.012, 0.28), (0, 0.281)], n=40)
    tkit.assign(lid, tin)
    parts = [jar, lid]
    leaf = leaf_outline(0.04)
    for k in range(48):
        lf = tk.slab('leaf', leaf, 0.008, plane='XZ', bevel=0.0025, segs=2)
        tk.rotate(lf, random.uniform(0, 360), 'Y')
        tk.rotate(lf, random.uniform(-70, 70), 'X')
        tk.rotate(lf, random.uniform(0, 360), 'Z')
        r = 0.05 * math.sqrt(random.random())
        a = random.uniform(0, 2 * math.pi)
        tk.move(lf, (r * math.cos(a), r * math.sin(a), 0.026 + (k / 48) * 0.13 + random.uniform(-0.01, 0.01)))
        tkit.assign(lf, candy)
        parts.append(lf)
    # three loose ones on a saucer beside the jar
    sau = tk.lathe('saucer', [(0, 0), (0.05, 0), (0.07, 0.01), (0.072, 0.014), (0.066, 0.012), (0.05, 0.005), (0, 0.005)], n=32)
    tk.move(sau, (0.13, -0.04, 0))
    tkit.assign(sau, tkit.paint_mat('s2_china', lin('#efeae0'), rough=0.2, ao=0.5, ao_dist=0.01, var=0.02, bump=0.0))
    parts.append(sau)
    for k in range(3):
        lf = tk.slab('leaf', leaf, 0.008, plane='XY', bevel=0.0025, segs=2)
        tk.rotate(lf, random.uniform(0, 360), 'Z')
        tk.move(lf, (0.13 + random.uniform(-0.025, 0.025), -0.04 + random.uniform(-0.025, 0.025), 0.01 + 0.006 * k))
        tkit.assign(lf, candy)
        parts.append(lf)
    j = tkit.obj_join(parts, 's2_candy')
    done(j, 1024)
    lab = tkit.card('s2_candy_label', 0.15, 0.075, PRINTS, at=(0, 0, 0.1))
    uvl = lab.data.uv_layers[0]
    u0, v0, u1, v1 = cellr(0, 4, 2, 1)
    corner = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for li in lab.data.polygons[0].loop_indices:
        uvl.data[li].uv = corner[lab.data.loops[li].vertex_index]
    bm_sub = lab.modifiers.new('sub', 'SUBSURF')
    bm_sub.subdivision_type = 'SIMPLE'
    bm_sub.levels = 3
    tk.apply(lab)
    tkit.wrap_cyl(lab, 0.0752)
    out.append(lab)


# ================================================================== the moose shoulder mount (wall piece, origin at the shield centre)
def build_moose():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(tkit.REPO, 'public', 'assets', 'models', 'creatures', 'moose', 'bull.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    me = next(o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(me.evaluated_get(dg))
    mesh.transform(me.matrix_world)
    mo = tk.link(bpy.data.objects.new('s2_moose', mesh))
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    co = Vector((0, -0.95, 1.22))
    nrm = Vector((0, -1, 0.42)).normalized()
    tk.bisect(mo, co, nrm, keep='+')
    q = nrm.rotation_difference(Vector((0, -1, 0)))
    tk.transform(mo, Matrix.Translation((0, -0.035, 0)) @ q.to_matrix().to_4x4() @ Matrix.Translation(-co))
    S = 0.78
    tk.scale(mo, S)
    V = tk.verts(mo)
    tk.move(mo, (0, 0, -0.12))
    out.append(mo)
    print('moose', tk.tri_count(mo), V.min(0), V.max(0), [m.name for m in mo.data.materials])
    # the oak shield, routed edge, brass plate
    sh = []
    for a in np.linspace(0, 180, 13):
        sh.append((0.3 * math.cos(math.radians(a)), 0.18 + 0.12 * math.sin(math.radians(a))))
    sh = [(0.3, 0.18)] + sh[1:-1] + [(-0.3, 0.18), (-0.3, -0.12)]
    for a in np.linspace(180, 360, 13)[1:-1]:
        sh.append((0.3 * math.cos(math.radians(a)), -0.12 + 0.34 * math.sin(math.radians(a))))
    sh.append((0.3, -0.12))
    sh = list(reversed(sh)) if sum((sh[i][0] * sh[(i + 1) % len(sh)][1] - sh[(i + 1) % len(sh)][0] * sh[i][1]) for i in range(len(sh))) < 0 else sh
    shield = tk.slab('shield', sh, 0.045, plane='XZ', at=-0.0225, bevel=0.012, segs=3)
    tk.move(shield, (0, 0, -0.06))
    tkit.assign(shield, oak)
    plate = tk.rbox('plate', (0.2, 0.004, 0.05), (0, -0.047, -0.38), bevel=0.003, segs=2)
    tkit.assign(plate, brass)
    txt = text('ALCES ALCES · LAC KETTLE 1958', 0.0125, OSWALD, (0, -0.049, -0.383), tkit.paint_mat('s2_engr', (0.03, 0.02, 0.01), rough=0.6, bump=0.0), depth=0.001, maxw=0.18)
    m = tkit.obj_join([shield, plate, txt], 's2_moose_mount')
    done(m, 1024)


# ================================================================== the photo-op board (origin at the floor centre, front -Y)
def build_photoop():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(tkit.OUT, 'bigfoot_statue.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    fig = [o for o in new if o.name in ('statue', 'eyes')]
    hide = [o for o in new if o not in fig]
    for o in hide:
        bpy.data.objects.remove(o, do_unlink=True)
    S, Z0 = 0.377, 1.15  # r11-toys: the faceted statue (its soles 1.15 m up on the plinth, the face 4.12 m over them)
    BASE = 0.06
    xs = []
    for o in fig:
        V = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])
        xs.append(V)
    V = np.concatenate(xs)
    x0, x1, z1 = V[:, 0].min() - 0.06, V[:, 0].max() + 0.06, V[:, 2].max() + 0.06
    za = Z0 - 0.06
    W, H = x1 - x0, z1 - za
    px = 400  # pixels per statue metre
    rw, rh = int(W * px), int(H * px)
    sc = bpy.context.scene
    hidden = [x for x in sc.objects if x not in fig and not x.hide_render]
    for x in hidden:
        x.hide_render = True
    cam = bpy.data.cameras.new('oc')
    cam.type = 'ORTHO'
    cam.ortho_scale = max(W, H)
    co = bpy.data.objects.new('oc', cam)
    tk.link(co)
    co.location = ((x0 + x1) / 2, -12, (za + z1) / 2)
    co.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = rw, rh
    sc.render.film_transparent = True
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24 if not FAST else 6
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sun = bpy.data.lights.new('s', 'SUN')
    sun.energy = 3.2
    so = bpy.data.objects.new('s', sun)
    tk.link(so)
    so.rotation_euler = (math.radians(60), math.radians(-12), math.radians(-18))
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.55, 0.55, 1)
    raw = os.path.join(B, 's2_photoop_raw.png')
    sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    for o in fig + [co, so]:
        bpy.data.objects.remove(o, do_unlink=True)
    for x in hidden:
        x.hide_render = False
    sc.render.film_transparent = False
    # the white sign-painter's edge: dilate the alpha, fill the ring off-white, fill the arm gaps
    im = bpy.data.images.load(raw)
    A = np.array(im.pixels[:], dtype=np.float32).reshape(rh, rw, 4)
    m = A[:, :, 3] > 0.5
    d = m.copy()
    for _ in range(int(0.045 * px)):
        e = d.copy()
        e[1:] |= d[:-1]
        e[:-1] |= d[1:]
        e[:, 1:] |= d[:, :-1]
        e[:, :-1] |= d[:, 1:]
        d = e
    cell = 6  # 1.5 cm cells (statue metres / 400 * 6)
    gh, gw = rh // cell, rw // cell
    G = d[:gh * cell, :gw * cell].reshape(gh, cell, gw, cell).mean((1, 3)) > 0.5
    # fill enclosed background (gaps between arm and body) by flood from the border
    outside = np.zeros_like(G)
    stack = [(i, j) for i in range(gh) for j in (0, gw - 1)] + [(i, j) for j in range(gw) for i in (0, gh - 1)]
    while stack:
        i, j = stack.pop()
        if 0 <= i < gh and 0 <= j < gw and not outside[i, j] and not G[i, j]:
            outside[i, j] = True
            stack += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
    G = ~outside
    Gp = np.kron(G, np.ones((cell, cell), bool))
    full = np.zeros((rh, rw), bool)
    full[:gh * cell, :gw * cell] = Gp
    paint = A.copy()
    ring = full & (A[:, :, 3] < 0.5)
    paint[ring] = (0.86, 0.84, 0.78, 1.0)
    paint[:, :, 3] = 1.0
    # lift the render toward a printed-sign look: a touch more contrast and warmth
    paint[:, :, :3] = np.clip((paint[:, :, :3] - 0.5) * 1.08 + 0.5, 0, 1)
    outim = bpy.data.images.new('s2_photoop_art', rw, rh, alpha=False)
    outim.pixels[:] = paint.ravel()
    outim.filepath_raw = os.path.join(B, 's2_photoop_art.png')
    outim.file_format = 'PNG'
    outim.save()
    # the outline: walk the cell boundary (row 0 = top of the picture) into a loop, smooth it
    edges = {}
    for i in range(gh):
        for j in range(gw):
            if not G[i, j]:
                continue
            for (di, dj, a, b) in ((-1, 0, (i, j), (i, j + 1)), (1, 0, (i + 1, j + 1), (i + 1, j)), (0, -1, (i + 1, j), (i, j)), (0, 1, (i, j + 1), (i + 1, j + 1))):
                ni, nj = i + di, j + dj
                if not (0 <= ni < gh and 0 <= nj < gw and G[ni, nj]):
                    edges[a] = b
    loops = []
    while edges:
        s0, nxt = next(iter(edges.items()))
        loop = [s0]
        del edges[s0]
        cur = nxt
        while cur != s0 and cur in edges:
            loop.append(cur)
            cur = edges.pop(cur)
        loops.append(loop)
    loop = max(loops, key=len)
    P = np.array([(j * cell / px, i * cell / px) for i, j in loop], float)  # statue metres from the picture's bottom left (Blender rows run bottom-up)
    for _ in range(6):
        P = 0.5 * P + 0.25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
    keep = [0]
    for k in range(1, len(P)):
        if np.linalg.norm(P[k] - P[keep[-1]]) > 0.035:
            keep.append(k)
    P = P[keep]
    # to board metres: x centred, the feet at BASE
    bx = (P[:, 0] + x0 - 0.0) * S
    bz = (P[:, 1] + za - Z0) * S + BASE
    outline = list(zip(bx, bz))
    area = sum(outline[i][0] * outline[(i + 1) % len(outline)][1] - outline[(i + 1) % len(outline)][0] * outline[i][1] for i in range(len(outline)))
    if area < 0:
        outline = outline[::-1]
    board = tk.slab('board', outline, 0.018, plane='XZ', at=0.0, bevel=0.003, segs=1)
    # the face hole
    ec = np.concatenate([V[V[:, 2] > 5.5]]).mean(0) if False else None
    fcx, fcz = 0.0, (Z0 + 4.12 - Z0) * S + BASE - 0.015  # r11-toys
    hole = tk.cyl('hole', 0.105, -0.05, 0.05, n=40, at=(fcx, fcz), axis='Y', bevel=0.0, segs=0)
    bm = board.modifiers.new('cut', 'BOOLEAN')
    bm.operation = 'DIFFERENCE'
    bm.object = hole
    bm.solver = 'EXACT'
    tk.apply(board)
    bpy.data.objects.remove(hole, do_unlink=True)
    # front face decal: the board's front faces, a hair proud, UVs projected onto the art
    face = tk.link(bpy.data.objects.new('s2_photoop_face', board.data.copy()))
    import bmesh
    bmf = bmesh.new()
    bmf.from_mesh(face.data)
    bmesh.ops.delete(bmf, geom=[f for f in bmf.faces if f.normal.y > -0.95], context='FACES')
    for v in bmf.verts:
        v.co.y -= 0.0006
    bmf.to_mesh(face.data)
    bmf.free()
    face.data.materials.clear()
    uvl = face.data.uv_layers.new(name='UVMap')
    for p in face.data.polygons:
        for li, vi in zip(p.loop_indices, p.vertices):
            v = face.data.vertices[vi].co
            u = (v.x / S - x0) / W
            vv = ((v.z - BASE) / S + Z0 - za) / H
            uvl.data[li].uv = (u, vv)
    tkit.assign(face, tkit.image_mat('s2_photoop_art', os.path.join(B, 's2_photoop_art.png'), 0.7))
    out.append(face)
    edge = tkit.paint_mat('s2_ply_edge', lin('#e8e2d4'), rough=0.7, ao=0.5, ao_dist=0.01, var=0.05, under='stained_pine', bump=0.2)
    ply = tkit.photo_mat('s2_ply', 'stained_pine', 0.5, tint=(1.0, 0.86, 0.68), ao=0.6, ao_dist=0.04)
    tkit.assign(board, edge)
    tkit.add_mat(board, ply)
    for p in board.data.polygons:
        if p.normal.y > 0.95:
            p.material_index = 1
    parts = [board]
    # the back: two braces and a floor runner
    for sx in (-0.11, 0.11):  # hidden behind the body
        br = tk.slab('brace', [(0.01, 0.0), (0.4, 0.0), (0.01, 1.05)], 0.022, plane='YZ', at=sx, bevel=0.004, segs=1)
        tkit.assign(br, ply)
        parts.append(br)
    run = tk.rbox('run', (0.4, 0.4, 0.03), (0, 0.21, 0.015), bevel=0.005, segs=1)
    tkit.assign(run, ply)
    parts.append(run)
    # the caption plank over the feet
    cap = tk.rbox('cap', (1.02, 0.024, 0.27), (0, -0.022, BASE + 0.16), bevel=0.006, segs=2)
    tkit.assign(cap, edge)
    parts.append(cap)
    po = tkit.obj_join(parts, 's2_photoop')
    done(po, 1024)
    capd = quad('s2_photoop_cap', (0, -0.0347, BASE + 0.16), (1, 0, 0), (0, 0, 1), 1.0, 0.25, PRINTS, cellr(2, 4, 4, 1))
    out.append(capd)
    print('photoop', tk.tri_count(po), tk.tri_count(face), 'hole at', fcz)


# ------------------------------------------------------------------ build
ONLY = next((a.split('=')[1] for a in sys.argv if a.startswith('--only=')), None)
for nm, fn in (('rack', build_rack), ('patches', build_patches), ('plush', build_plush), ('bin', build_bin), ('candy', build_candy),
               ('moose', build_moose), ('photoop', build_photoop)):
    if ONLY and nm not in ONLY.split(','):
        continue
    fn()
for o in out:
    o.location = (0, 0, 0)
print('tris', tkit.tris(out))
if not ONLY:
    tkit.export(out, 'shop2.glb')
else:  # r11-toys: rebuild just these parts into the shipped shop2.glb, the rest (facet pass included) kept as it is
    names = {o.name for o in out}
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(tkit.OUT, 'shop2.glb'))
    for o in set(bpy.data.objects) - before:
        if o.name.split('.')[0] in names:
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            o.location = (0, 0, 0)
            out.append(o)
    tkit.export(out, 'shop2.glb')
# preview: lay the pieces out in a row
lay = {'s2_rack': (0, 0, 0), 's2_rack_prints': (0, 0, 0), 's2_patches': (1.5, 0, 0.6), 's2_patch_faces': (1.5, 0, 0.6), 's2_plush': (1.25, -0.6, 0.5),
       's2_bin': (2.3, -0.3, 0), 's2_bin_card': (2.3, -0.3, 0), 's2_candy': (1.8, -0.6, 0.5), 's2_candy_label': (1.8, -0.6, 0.5),
       's2_moose': (-1.6, 0, 1.6), 's2_moose_mount': (-1.6, 0, 1.6), 's2_photoop': (3.4, 0, 0), 's2_photoop_face': (3.4, 0, 0),
       's2_photoop_cap': (3.4, 0, 0)}
ped = tk.rbox('ped', (0.7, 0.5, 0.5), (1.5, -0.55, 0.25), bevel=0.01, segs=1)
tkit.assign(ped, tkit.paint_mat('s2_prev', (0.3, 0.3, 0.3), rough=0.8, bump=0))
for o in out:
    o.location = lay.get(o.name, (0, 0, 0))
tkit.preview(os.path.join(B, 'shop2_preview.png'), cam=((0.9, -6.2, 1.7), (0.9, 0, 1.05)), res=(2400, 1200), samples=24 if not FAST else 8, lens=35)
