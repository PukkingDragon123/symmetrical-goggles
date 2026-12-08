"""BUSHED r10-tourist: museum exhibits, gift-shop souvenirs and the BUSHED BOBBLERS blind-box series
(blender -b -P tools/blender/tourist/props.py [-- --only exhibits|souvenirs|bobble] [--fast]).

Every object is built at the origin (standing on z = 0, front toward -Y), baked into its own atlas and exported as a
separate top-level node: exhibits.glb, souvenirs.glb, bobble.glb. Bobbleheads are two nodes each, bb_<id>_body and
bb_<id>_head (the head's origin is the spring's pivot on top of the neck). The blind box is bb_box, bb_lid (hinged
on its back edge), bb_foil_a / bb_foil_b (the two halves of the foil bag that tear apart).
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

FAST = '--fast' in sys.argv
ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
SMP = 4 if FAST else 10
B = tkit.BUILD
K = 1 / 0.574


def MB(elems, res, name):
    """metaballs: ('E', centre, half-axes, neg) ellipsoids and ('C', a, b, r, neg) capsules"""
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
            el.co, el.radius, el.size_x = (a + b) / 2, K * e[3], d.length / 2
            el.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized())
            el.use_negative = len(e) > 4 and e[4]
    ob = bpy.data.objects.new(name, mb)
    tk.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    return tk.link(bpy.data.objects.new(name, me))


def finish(o, tris=None, size=512, smooth=True, voxel=None):
    if voxel:
        tkit.remesh(o, voxel, 1)
    if tris:
        tk.decimate(o, tris)
    if smooth:
        tk.smooth(o)
    return o


def region(o, mat_of):
    """material per face by its centre: mat_of(c (3,), n (3,)) -> material"""
    mats = []
    pol = o.data.polygons
    C = np.zeros(len(pol) * 3)
    pol.foreach_get('center', C)
    C = C.reshape(-1, 3)
    N = np.zeros(len(pol) * 3)
    pol.foreach_get('normal', N)
    N = N.reshape(-1, 3)
    idx = []
    for c, n in zip(C, N):
        m = mat_of(c, n)
        if m.name not in [x.name for x in mats]:
            mats.append(m)
        idx.append([x.name for x in mats].index(m.name))
    o.data.materials.clear()
    for m in mats:
        o.data.materials.append(m)
    pol.foreach_set('material_index', np.array(idx, dtype=np.int32))
    return o


def plaid(name, c1, c2, c3=None, period=0.012, rough=0.85):
    m, t = tkit.new_mat(name)
    if t is None:
        return m
    co = t.coords('object')
    sp = t.n('ShaderNodeSeparateXYZ')
    t.l(co, sp.inputs[0])
    def band(ax, ph=0.0):
        s = t.math('SINE', t.math('MULTIPLY', t.math('ADD', ax, ph), 2 * math.pi / period))
        return t.math('GREATER_THAN', s, 0.0)
    bx = band(sp.outputs[0])
    bz = band(sp.outputs[2], period * 0.25)
    by = band(sp.outputs[1])
    f = t.math('MULTIPLY', t.math('ADD', t.math('MAXIMUM', bx, by), bz), 0.5)
    col = t.mix(c1, c2, f)
    if c3:
        thin = t.math('GREATER_THAN', t.math('SINE', t.math('MULTIPLY', sp.outputs[2], 2 * math.pi / (period * 3))), 0.93)
        col = t.mix(col, c3, thin)
    col = t.mix(col, t.mix((1, 1, 1), t.ao(0.01), 0.7), 1.0, 'MULTIPLY')
    nrm = tkit.bump_from(t, t.noise(900, 2, 0.5, co), 0.15, 0.0005)
    return tkit.finish_mat(t, col, rough, 0.0, nrm)


def P(name, rgb, rough=0.5, **kw):
    kw.setdefault('ao_dist', 0.02)
    kw.setdefault('bump_scale', 300)
    kw.setdefault('var_scale', 60)
    return tkit.paint_mat(name, rgb, rough=rough, **kw)


out = {'exhibits': [], 'souvenirs': [], 'bobble': []}
tkit.reset()

# ================================================================== exhibits
if ONLY in (None, 'exhibits'):
    plaster = tkit.photo_mat('ex_plaster', 'grey_plaster', 0.4, tint=(1.0, 0.95, 0.84), sat=0.3, ao=0.9, ao_dist=0.04, var=0.1, var_scale=8,
                             dirt=((0.45, 0.38, 0.3), 0.4, 0.02))
    bone = tkit.photo_mat('ex_bone', 'clay_plaster', 0.3, tint=(0.92, 0.82, 0.64), sat=0.4, ao=0.9, ao_dist=0.03, var=0.2, var_scale=10,
                          dirt=((0.42, 0.3, 0.18), 0.5, 0.06))
    rust = tkit.photo_mat('ex_rust', 'rusty_metal_02', 0.25, ao=0.7, ao_dist=0.02, metal=0.3)
    ash = tkit.photo_mat('ex_ash', 'stained_pine', 0.5, tint=(1.1, 1.0, 0.85), ao=0.6, ao_dist=0.03)
    hide = tkit.photo_mat('ex_hide', 'fabric_leather_01', 0.15, tint=(0.85, 0.7, 0.5), sat=0.5, ao=0.6, ao_dist=0.02)
    cedar = tkit.photo_mat('ex_cedar', 'bark_brown_02', 0.35, tint=(1.15, 0.85, 0.65), sat=0.6, ao=0.95, ao_dist=0.03, var=0.15, var_scale=6)
    pine = tkit.photo_mat('ex_pine', 'stained_pine', 0.6, ao=0.6, ao_dist=0.03)
    fur = P('ex_fur', (0.42, 0.33, 0.24), 0.9, ao=0.8, bump=0.7, bump_scale=60, bump_stretch=(1, 1, 0.3), var=0.25, var_scale=40)
    furw = P('ex_furw', (0.85, 0.82, 0.76), 0.9, ao=0.7, bump=0.7, bump_scale=60, var=0.15)
    horn = P('ex_horn', (0.62, 0.52, 0.38), 0.6, ao=0.8, var=0.25, var_scale=30)
    black = P('ex_glasseye', (0.02, 0.015, 0.01), 0.08, ao=0.2)
    hair = P('ex_hair', (0.2, 0.13, 0.08), 0.75, ao=0.9, bump=0.9, bump_scale=200, bump_stretch=(1, 1, 0.15), var=0.3, var_scale=80)
    tin = tkit.photo_mat('ex_tin', 'metal_plate', 0.2, tint=(0.75, 0.72, 0.66), metal=0.9, ao=0.5, ao_dist=0.01)

    def footprint_slab(name, L, Wd, foot, depth=0.028, seed=1, mirror=False):
        """an irregular plaster slab with a big flat foot pressed into it: a grid, cut to a blob, solidified"""
        n = 72
        rng = np.random.default_rng(seed)
        ang = np.linspace(0, 2 * math.pi, 24, endpoint=False)
        rad = 1 + rng.normal(0, 0.06, 24)
        def inside(x, y):
            a = math.atan2(y / (Wd / 2), x / (L / 2)) % (2 * math.pi)
            r = np.interp(a, np.append(ang, 2 * math.pi), np.append(rad, rad[0]))
            return (x / (L / 2)) ** 2 + (y / (Wd / 2)) ** 2 < r * r
        V, F, idx = [], [], {}
        xs, ys = np.linspace(-L / 2 * 1.15, L / 2 * 1.15, n), np.linspace(-Wd / 2 * 1.15, Wd / 2 * 1.15, int(n * Wd / L))
        sgn = -1 if mirror else 1
        def depth_at(x, y):
            # foot frame: heel at -foot/2 on x, toes at +; arch on the inner side
            u, v = x / (foot / 2), y * sgn / (foot * 0.2)
            heel = math.exp(-(((u + 0.62) / 0.3) ** 2 + (v / 0.95) ** 2))
            ball = math.exp(-(((u - 0.35) / 0.32) ** 2 + ((v + 0.1) / 1.15) ** 2))
            mid = math.exp(-((u / 0.55) ** 2 + ((v - 0.25) / 0.85) ** 2)) * 0.8
            toes = sum(math.exp(-(((u - 0.78 - 0.04 * abs(k - 1)) / 0.09) ** 2 + ((v + 0.9 - k * 0.45) / 0.2) ** 2)) * (1.1 - 0.08 * k) for k in range(5))
            return -depth * min(1.0, heel + ball + mid + toes) + 0.004 * (rng.random() - 0.5)
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                if inside(x, y):
                    idx[(i, j)] = len(V)
                    V.append((x, y, depth_at(x, y)))
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if all(k in idx for k in q):
                    F.append([idx[k] for k in q])
        o = tk.from_pydata(name, V, F)
        s = o.modifiers.new('sol', 'SOLIDIFY')
        s.thickness = 0.05
        s.offset = -1
        s.use_rim = True
        tk.apply(o)
        sm = o.modifiers.new('sm', 'SMOOTH')
        sm.iterations = 2
        tk.apply(o)
        tk.move(o, (0, 0, 0.05))
        tk.decimate(o, 3000)
        tk.smooth(o)
        tkit.assign(o, plaster)
        return o

    ex = out['exhibits']
    ex.append(footprint_slab('ex_cast_left', 0.52, 0.3, 0.4, seed=3))
    ex.append(footprint_slab('ex_cast_right', 0.5, 0.29, 0.38, seed=5, mirror=True))
    ex.append(footprint_slab('ex_grosnez_cast', 0.62, 0.34, 0.43, 0.034, seed=9))
    # femur: a long shaft, the ball of the head on its neck, the trochanter, two condyles
    sh = tk.tube('f', [(-0.27, 0, 0.04), (-0.15, 0, 0.042), (0.0, 0, 0.04), (0.15, 0, 0.042), (0.25, 0, 0.045)], [0.03, 0.022, 0.02, 0.023, 0.035], n=12)
    hd = tk.tube('fh', [(-0.27, 0, 0.045), (-0.31, 0.03, 0.05)], [0.022, 0.02], n=12)
    ball = tk.lathe('fb', [(0, -0.034), (0.024, -0.024), (0.034, 0), (0.024, 0.024), (0, 0.034)], n=14)
    tk.move(ball, (-0.33, 0.045, 0.05))
    tr = tk.tube('ft', [(-0.25, -0.02, 0.04), (-0.24, -0.035, 0.05)], [0.022, 0.016], n=10)
    cd = [tk.tube('fc', [(0.26, s * 0.022, 0.04), (0.29, s * 0.024, 0.035)], [0.028, 0.026], n=10) for s in (-1, 1)]
    fem = tkit.obj_join([sh, hd, ball, tr] + cd, 'ex_femur')
    tk.subsurf(fem, 1)
    tk.decimate(fem, 2500)
    tk.smooth(fem)
    tkit.assign(fem, bone)
    ex.append(fem)
    # jawbone: a heavy U with the rami rising at the back, big flat molars
    pts = [(math.sin(a) * 0.1, -math.cos(a) * 0.1 + 0.06, 0.03) for a in np.linspace(-1.35, 1.35, 11)]
    jaw = tk.tube('jaw', pts, [0.024, 0.026, 0.028, 0.03, 0.03, 0.03, 0.03, 0.03, 0.028, 0.026, 0.024], n=10, squash=1.4)
    rami = [tk.tube('ram', [(s * 0.098, 0.08, 0.03), (s * 0.1, 0.11, 0.08), (s * 0.095, 0.12, 0.11)], [0.022, 0.02, 0.018], n=8, squash=0.6) for s in (-1, 1)]
    teeth = []
    for a in np.linspace(-1.2, 1.2, 12):
        t_ = tk.lathe('tooth', [(0, 0), (0.011, 0), (0.012, 0.012), (0.009, 0.02), (0, 0.022)], n=8)
        tk.move(t_, (math.sin(a) * 0.1, -math.cos(a) * 0.1 + 0.06, 0.05))
        teeth.append(t_)
    jw = tkit.obj_join([jaw] + rami + teeth, 'ex_jaw')
    tk.subsurf(jw, 1)
    tk.decimate(jw, 2500)
    tk.smooth(jw)
    tkit.assign(jw, bone)
    ex.append(jw)
    # leg-hold trap: base plate, two jaws, two long springs, the pan, a chain
    parts = [tk.rbox('tb', (0.06, 0.24, 0.008), (0, 0, 0.004), bevel=0.002, segs=1), tk.lathe('pan', [(0, 0.01), (0.03, 0.01), (0.032, 0.014), (0, 0.015)], n=14)]
    for s in (-1, 1):
        parts.append(tk.tube('jw', [(s * 0.002, -0.06, 0.012)] + [(s * (0.002 + math.sin(a) * 0.06), -0.06 * math.cos(a), 0.012) for a in np.linspace(0.3, math.pi - 0.3, 8)] + [(s * 0.002, 0.06, 0.012)], 0.005, n=6, cap0='flat', cap1='flat'))
        parts.append(tk.rbox('spr', (0.03, 0.16, 0.006), (0, s * 0.19, 0.012), bevel=0.002, segs=1))
    for k in range(5):
        ring = tk.tube('lnk', [(0.012 * math.cos(a), 0.3 + k * 0.03 + 0.018 * math.sin(a), 0.006) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], 0.003, n=5, closed=True)
        if k % 2:
            tk.rotate(ring, 90, 'Y', (0, 0.3 + k * 0.03, 0.006))
        parts.append(ring)
    trap = tkit.obj_join(parts, 'ex_trap')
    tkit.assign(trap, rust)
    tk.smooth(trap, 40)
    ex.append(trap)
    # tobacco tin with a hinged lid
    tn = tkit.obj_join([tk.rbox('tin', (0.11, 0.075, 0.02), (0, 0, 0.01), bevel=0.006, segs=3), tk.rbox('lid', (0.112, 0.077, 0.006), (0, 0, 0.022), bevel=0.003, segs=2)], 'ex_tin')
    tkit.assign(tn, tin)
    ex.append(tn)
    # snowshoe (bear-paw): a bent ash loop, two cross bars, a rawhide lattice
    loop = [(0.17 * math.sin(a) * (1 - 0.25 * max(0, math.cos(a))), 0.3 * math.cos(a) - 0.05 * (math.cos(a) < 0) * math.cos(a), 0) for a in np.linspace(0, 2 * math.pi, 30)[:-1]]
    fr = tk.tube('ss', loop, 0.011, n=8, closed=True, squash=1.4)
    bars = [tk.tube('bar', [(-0.16, y, 0), (0.16, y, 0)], 0.008, n=6) for y in (-0.08, 0.12)]
    lace = []
    for x in np.linspace(-0.14, 0.14, 8):
        lace.append(tk.tube('l', [(x, -0.26 + abs(x) * 0.6, 0), (x, 0.28 - abs(x) * 0.6, 0)], 0.0025, n=4, cap0='flat', cap1='flat'))
    for y in np.linspace(-0.22, 0.25, 9):
        w_ = 0.165 * math.sqrt(max(0.05, 1 - (y / 0.3) ** 2))
        lace.append(tk.tube('l', [(-w_, y, 0.001), (w_, y, 0.001)], 0.0025, n=4, cap0='flat', cap1='flat'))
    ssh = tkit.obj_join([fr] + bars, 'ex_snowshoe')
    tkit.assign(ssh, ash)
    lc = tkit.obj_join(lace, 'lace')
    tkit.assign(lc, hide)
    ssh = tkit.obj_join([ssh, lc], 'ex_snowshoe')
    tk.rotate(ssh, 90, 'X')  # hung flat on the wall, toe up
    ex.append(ssh)
    # the hair jar: glass, a zinc lid, a matted clump inside, the paper label
    jar_g = tk.lathe('jar', [(0, 0.0), (0.045, 0.0), (0.05, 0.01), (0.05, 0.13), (0.04, 0.145), (0.036, 0.15), (0.036, 0.16), (0, 0.16)], n=24)
    tkit.assign(jar_g, tkit.glass_mat('glass_jar'))
    lid = tk.lathe('lid', [(0, 0.15), (0.04, 0.15), (0.041, 0.175), (0, 0.178)], n=24)
    tkit.assign(lid, tin)
    clump = MB([('C', (-0.02, 0.0, 0.03), (0.015, 0.01, 0.1), 0.017), ('C', (0.02, -0.01, 0.025), (-0.01, 0.015, 0.11), 0.015), ('E', (0, 0, 0.03), (0.035, 0.03, 0.02))], 0.006, 'hair')
    finish(clump, 1500)
    tkit.assign(clump, hair)
    lbl = tkit.card('jar_label', 0.07, 0.035, tkit.image_mat('ex_jarlabel', os.path.join(B, 'jar_label.jpg'), 0.8), at=(0, 0, 0.075))
    tkit.wrap_cyl(lbl, 0.0505)
    tkit.bake(clump, 256, SMP)
    tkit.bake(lid, 256, SMP)
    jar = tkit.obj_join([jar_g, lid, clump, lbl], 'ex_hair_jar')
    ex.append(jar)
    # the photograph in a moulded frame with a cream mat
    fw, fh = 0.62, 0.46
    pw = 0.48
    ph = pw * 1130 / 1580
    frm = []
    for (cx, cz, sx, sz) in ((0, fh / 2 - 0.025, fw, 0.05), (0, -fh / 2 + 0.025, fw, 0.05), (fw / 2 - 0.025, 0, 0.05, fh), (-fw / 2 + 0.025, 0, 0.05, fh)):
        frm.append(tk.rbox('fr', (sx, 0.03, sz), (cx, -0.015, cz), bevel=0.008, segs=2))
    frm = tkit.obj_join(frm, 'frame')
    tkit.assign(frm, tkit.photo_mat('ex_frame', 'stained_pine', 0.3, tint=(0.55, 0.4, 0.3), ao=0.7, ao_dist=0.02))
    mat_ = tk.rbox('mat', (fw - 0.08, 0.004, fh - 0.08), (0, -0.004, 0), bevel=0, segs=0)
    tkit.assign(mat_, P('ex_mat', (0.88, 0.84, 0.74), 0.9, ao=0.6))
    tkit.bake(frm, 512, SMP)
    tkit.bake(mat_, 128, 2)
    pic = tkit.card('pic', pw, ph, tkit.image_mat('ex_photo', os.path.join(B, 'photo.jpg'), 0.6), at=(0, -0.0065, 0))
    photo = tkit.obj_join([frm, mat_, pic], 'ex_photo')
    ex.append(photo)
    # the jackalope on a shield plaque: a hare's head, glass eyes, long ears laid back, a pair of little antlers
    hd = MB([('E', (0, -0.02, 0.0), (0.06, 0.08, 0.06)), ('E', (0, -0.09, -0.015), (0.04, 0.05, 0.04)), ('E', (0, -0.13, -0.025), (0.025, 0.03, 0.025)),
             ('E', (0.035, -0.06, 0.0), (0.03, 0.04, 0.035)), ('E', (-0.035, -0.06, 0.0), (0.03, 0.04, 0.035)),
             ('C', (0, 0.06, -0.06), (0, 0.0, 0.0), 0.06),
             ('C', (0.025, 0.0, 0.05), (0.05, 0.12, 0.13), 0.022), ('C', (-0.025, 0.0, 0.05), (-0.05, 0.12, 0.13), 0.022)], 0.006, 'jk')
    finish(hd, 4000)
    region(hd, lambda c, n: furw if (c[1] < -0.1 and c[2] < -0.02) else fur)
    eyes = []
    for s in (1, -1):
        e = tk.lathe('e', [(0, -0.01), (0.008, -0.007), (0.011, 0), (0.008, 0.007), (0, 0.01)], n=10)
        tk.move(e, (s * 0.052, -0.06, 0.012))
        eyes.append(e)
    ant = []
    for s in (1, -1):
        b0 = (s * 0.02, -0.03, 0.05)
        ant.append(tk.tube('a', [b0, (s * 0.04, -0.02, 0.11), (s * 0.06, 0.0, 0.17), (s * 0.08, 0.02, 0.2)], [0.008, 0.007, 0.005, 0.003], n=6))
        ant.append(tk.tube('a', [(s * 0.04, -0.02, 0.11), (s * 0.07, -0.05, 0.14)], [0.005, 0.003], n=6))
        ant.append(tk.tube('a', [(s * 0.058, -0.002, 0.165), (s * 0.05, -0.04, 0.2)], [0.004, 0.0025], n=6))
    an = tkit.obj_join(ant, 'antl')
    tkit.assign(an, horn)
    ey = tkit.obj_join(eyes, 'eyes')
    tkit.assign(ey, black)
    shield = tk.slab('shield', [(-0.13, -0.17), (0.13, -0.17), (0.14, 0.08), (0.08, 0.17), (0, 0.19), (-0.08, 0.17), (-0.14, 0.08)], 0.025, plane='XZ', at=0.06, bevel=0.008, segs=2)
    tkit.assign(shield, pine)
    jk = tkit.obj_join([hd, an, ey, shield], 'ex_jackalope')
    tk.rotate(jk, 0, 'X')
    tkit.bake(jk, 1024, SMP)
    ex.append(jk)
    # the whittled cedar figure: knife facets left on a hunched, hairy man-thing on a round of log
    cv = MB([('E', (0, 0, 0.27), (0.07, 0.06, 0.09)), ('E', (0, -0.02, 0.37), (0.05, 0.05, 0.05)), ('E', (0, 0.01, 0.17), (0.06, 0.05, 0.06)),
             ('C', (0.05, 0, 0.18), (0.035, 0, 0.08), 0.022), ('C', (-0.05, 0, 0.18), (-0.035, 0, 0.08), 0.022),
             ('C', (0.075, 0, 0.32), (0.09, -0.02, 0.17), 0.02), ('C', (-0.075, 0, 0.32), (-0.09, -0.02, 0.17), 0.02),
             ('E', (0, -0.05, 0.37), (0.03, 0.025, 0.02)), ('E', (0, -0.04, 0.4), (0.04, 0.02, 0.012)),
             ('E', (0.035, -0.03, 0.06), (0.03, 0.05, 0.02)), ('E', (-0.035, -0.03, 0.06), (0.03, 0.05, 0.02))], 0.008, 'carve')
    tk.decimate(cv, 900)
    cv.data.shade_flat()
    tk.move(cv, (0, 0, 0.06))
    base = tk.lathe('log', [(0, 0), (0.1, 0), (0.105, 0.03), (0.1, 0.065), (0, 0.066)], n=14)
    carving = tkit.obj_join([cv, base], 'ex_carving')
    tkit.assign(carving, cedar)
    tkit.bake(carving, 1024, SMP)
    ex.append(carving)
    for o in ex:
        if o.name not in ('ex_hair_jar', 'ex_photo', 'ex_jackalope', 'ex_carving'):
            tkit.bake(o, 512, SMP)
    for i, o in enumerate(ex):
        o.location = (0, 0, 0)

# ================================================================== souvenirs
if ONLY in (None, 'souvenirs'):
    sv = out['souvenirs']
    pine = tkit.photo_mat('sv_pine', 'stained_pine', 0.4, ao=0.6, ao_dist=0.02)
    brass = tkit.photo_mat('sv_brass', 'metal_plate', 0.2, tint=(0.95, 0.72, 0.38), sat=0.2, metal=1.0, ao=0.5, ao_dist=0.01, rough_k=0.6)
    glass = tkit.glass_mat('glass_globe', (0.95, 0.98, 1.0), 0.02)
    snow = P('sv_snow', (0.92, 0.94, 0.97), 0.8, ao=0.6, bump=0.4)
    canoe = P('sv_canoe', (0.62, 0.1, 0.06), 0.4, ao=0.6)
    bfur = P('sv_bfur', (0.12, 0.07, 0.04), 0.7, ao=0.8, bump=0.6, bump_scale=200, bump_stretch=(1, 1, 0.3))
    # snow globe: a pine base, a glass dome, inside a tiny Sasquatch paddling a red canoe on the snow
    base = tk.lathe('gb', [(0, 0), (0.05, 0), (0.052, 0.006), (0.047, 0.03), (0.042, 0.034), (0.04, 0.036), (0, 0.036)], n=24)
    tkit.assign(base, pine)
    plate = tk.rbox('pl', (0.04, 0.004, 0.012), (0, -0.046, 0.018), bevel=0.001, segs=1)
    tk.rotate(plate, -8, 'X', (0, -0.046, 0.018))
    tkit.assign(plate, brass)
    ground = tk.lathe('gnd', [(0, 0.036), (0.038, 0.036), (0.03, 0.044), (0, 0.047)], n=20)
    tkit.assign(ground, snow)
    cn = tk.loft('canoe', [{'c': (0, y, 0.05), 'w': w, 'h': 0.006, 'e': 2.2} for y, w in ((-0.032, 0.002), (-0.024, 0.012), (0, 0.018), (0.024, 0.012), (0.032, 0.002))], n=10, up=(0, 0, 1))
    tkit.assign(cn, canoe)
    fig = MB([('E', (0, 0.0, 0.062), (0.008, 0.007, 0.01)), ('E', (0, -0.002, 0.075), (0.006, 0.006, 0.006)), ('C', (0.007, 0, 0.067), (0.01, -0.012, 0.06), 0.003),
              ('C', (-0.007, 0, 0.067), (-0.004, -0.012, 0.062), 0.003)], 0.0015, 'bf')
    tkit.assign(fig, bfur)
    pad = tk.tube('pad', [(0.016, -0.02, 0.05), (-0.006, 0.005, 0.075)], 0.001, n=5)
    tkit.assign(pad, pine)
    inner = tkit.obj_join([base, plate, ground, cn, fig, pad], 'sv_snowglobe')
    tkit.bake(inner, 512, SMP)
    dome = tk.lathe('dome', [(0.0, 0.036), (0.034, 0.036), (0.043, 0.05), (0.046, 0.07), (0.043, 0.09), (0.03, 0.107), (0, 0.112)], n=28)
    tkit.assign(dome, glass)
    sv.append(tkit.obj_join([inner, dome], 'sv_snowglobe'))
    # moose-antler plush hat: a brown plush dome with ear flaps, two felt palmate antlers
    plush = tkit.photo_mat('sv_plush', 'wool_boucle', 0.12, tint=(0.55, 0.36, 0.22), sat=0.6, ao=0.8, ao_dist=0.02)
    felt = tkit.photo_mat('sv_felt', 'knitted_fleece', 0.1, tint=(0.95, 0.8, 0.55), sat=0.5, ao=0.7, ao_dist=0.02)
    cap = tk.lathe('cap', [(0.0, 0.13), (0.05, 0.125), (0.085, 0.1), (0.1, 0.06), (0.103, 0.02), (0.1, 0.0), (0.09, 0.0), (0.092, 0.02), (0.09, 0.06), (0.075, 0.095), (0.04, 0.115), (0, 0.12)], n=24)
    tk.scale(cap, (1.0, 1.12, 1.0))
    flaps = [tk.slab('flap', [(-0.035, 0.03), (0.035, 0.03), (0.03, -0.05), (0, -0.07), (-0.03, -0.05)], 0.012, plane='YZ', at=s * 0.098, bevel=0.005, segs=2) for s in (-1, 1)]
    hat = tkit.obj_join([cap] + flaps, 'hat')
    tkit.assign(hat, plush)
    ants = []
    for s in (-1, 1):
        palm = tk.slab('ant', [(0.0, 0.0), (0.03, 0.01), (0.09, 0.03), (0.13, 0.08), (0.12, 0.1), (0.105, 0.085), (0.1, 0.11), (0.085, 0.1), (0.08, 0.125), (0.065, 0.11), (0.055, 0.13), (0.045, 0.1), (0.02, 0.06), (0.0, 0.03)],
                       0.016, plane='XZ', at=0.0, bevel=0.006, segs=2)
        tk.rotate(palm, 15, 'X')
        if s < 0:
            tk.transform(palm, __import__('mathutils').Matrix.Diagonal((-1, 1, 1, 1)))
            tk.fix_normals(palm)
        tk.move(palm, (s * 0.07, 0.0, 0.095))
        ants.append(palm)
    an = tkit.obj_join(ants, 'antlers')
    tkit.assign(an, felt)
    sv.append(tkit.obj_join([hat, an], 'sv_antlerhat'))
    tkit.bake(sv[-1], 512, SMP)
    # the mug: white glaze, the print wrapped round it
    mug = tk.lathe('mug', [(0, 0.0), (0.038, 0.0), (0.041, 0.004), (0.042, 0.095), (0.04, 0.1), (0.036, 0.1), (0.037, 0.01), (0, 0.008)], n=28)
    hdl = tk.tube('h', [(0.04, 0, 0.08), (0.065, 0, 0.08), (0.072, 0, 0.05), (0.062, 0, 0.022), (0.04, 0, 0.022)], 0.007, n=8, squash=0.7)
    mug = tkit.obj_join([mug, hdl], 'sv_mug')
    mm, t = tkit.new_mat('sv_mugglaze')
    co = t.coords('object')
    sp = t.n('ShaderNodeSeparateXYZ')
    t.l(co, sp.inputs[0])
    ang = t.math('ARCTAN2', sp.outputs[0], t.math('MULTIPLY', sp.outputs[1], -1.0))
    u = t.math('ADD', t.math('DIVIDE', ang, 2.4), 0.5)
    v = t.math('DIVIDE', t.math('SUBTRACT', sp.outputs[2], 0.02), 0.07)
    cmb = t.n('ShaderNodeCombineXYZ')
    t.l(u, cmb.inputs[0])
    t.l(v, cmb.inputs[1])
    im = t.n('ShaderNodeTexImage', image=tkit.image(os.path.join(B, 'mug.png'), False), extension='CLIP')
    t.l(cmb.outputs[0], im.inputs[0])
    outer = t.math('GREATER_THAN', t.math('ADD', t.math('MULTIPLY', sp.outputs[0], sp.outputs[0]), t.math('MULTIPLY', sp.outputs[1], sp.outputs[1])), 0.0399 ** 2)
    ink = t.math('MULTIPLY', im.outputs[0], outer)
    col = t.mix((0.93, 0.91, 0.86), (0.08, 0.22, 0.16), ink)
    col = t.mix(col, t.mix((1, 1, 1), t.ao(0.02), 0.6), 1.0, 'MULTIPLY')
    tkit.finish_mat(t, col, 0.18, 0.0, tkit.bump_from(t, t.noise(400, 2, 0.5, co), 0.05, 0.0003))
    tkit.assign(mug, mm)
    tkit.bake(mug, 512, SMP)
    sv.append(mug)
    # maple-leaf syrup bottle: a flat leaf-shaped glass full of amber, a neck, a red cap, a paper tag
    leaf = [(0, -0.07), (0.012, -0.05), (0.03, -0.055), (0.026, -0.035), (0.06, -0.02), (0.05, -0.008), (0.07, 0.015), (0.04, 0.012), (0.045, 0.04), (0.025, 0.03), (0.012, 0.06), (0, 0.075),
            (-0.012, 0.06), (-0.025, 0.03), (-0.045, 0.04), (-0.04, 0.012), (-0.07, 0.015), (-0.05, -0.008), (-0.06, -0.02), (-0.026, -0.035), (-0.03, -0.055), (-0.012, -0.05)]
    bot = tk.slab('bot', [(x, y + 0.075) for x, y in leaf], 0.03, plane='XZ', at=0.0, bevel=0.009, segs=3)
    neck = tk.lathe('neck', [(0, 0.14), (0.011, 0.14), (0.01, 0.17), (0.012, 0.172), (0, 0.172)], n=14)
    capm = tk.lathe('capm', [(0, 0.168), (0.014, 0.168), (0.014, 0.19), (0, 0.192)], n=14)
    syr = P('sv_syrup', (0.36, 0.14, 0.02), 0.05, ao=0.3, var=0.1)
    tkit.assign(bot, syr)
    tkit.assign(neck, syr)
    tkit.assign(capm, P('sv_cap', (0.6, 0.06, 0.04), 0.35))
    sv.append(tkit.obj_join([bot, neck, capm], 'sv_syrup'))
    tkit.bake(sv[-1], 512, SMP)
    # Big Foot Billy: a varnished oval plaque, a Sasquatch bust that turns and sings (the head is its own node)
    pl = tk.slab('plq', tk.circle_pts(1.0, 28), 0.022, plane='XZ', at=0.011, bevel=0.007, segs=2)
    tk.scale(pl, (0.16, 1, 0.12))
    tkit.assign(pl, pine)
    btn = tk.lathe('btn', [(0, 0), (0.012, 0), (0.012, 0.006), (0, 0.008)], n=12, axis='Y')
    tk.rotate(btn, 180, 'Z')
    tk.move(btn, (0.11, -0.0, -0.07))
    tkit.assign(btn, P('sv_btn', (0.75, 0.08, 0.05), 0.3))
    bp = tk.rbox('bp', (0.09, 0.003, 0.018), (0, -0.0015, -0.09), bevel=0.001, segs=1)
    tkit.assign(bp, brass)
    billy = tkit.obj_join([pl, btn, bp], 'sv_billy')
    tkit.bake(billy, 512, SMP)
    bh = MB([('E', (0, -0.03, 0.0), (0.05, 0.045, 0.055)), ('E', (0, -0.075, -0.01), (0.035, 0.03, 0.03)), ('E', (0, -0.07, 0.025), (0.045, 0.02, 0.012)),
             ('E', (0, -0.01, 0.045), (0.02, 0.04, 0.03)), ('E', (0, -0.02, -0.06), (0.075, 0.04, 0.035)), ('E', (0.03, -0.095, 0.012), (0.012, 0.01, 0.01), True),
             ('E', (-0.03, -0.095, 0.012), (0.012, 0.01, 0.01), True), ('C', (-0.025, -0.105, -0.03), (0.025, -0.105, -0.03), 0.008, True)], 0.004, 'billyhead')
    finish(bh, 3000)
    bface = P('sv_bface', (0.08, 0.06, 0.05), 0.4, ao=0.7)
    region(bh, lambda c, n: bface if (c[1] < -0.075 and abs(c[0]) < 0.04 and c[2] < 0.02) else bfur)
    tk.move(bh, (0, 0, 0.0))
    bh.name = 'sv_billy_head'
    tkit.bake(bh, 512, SMP)
    bh.location = (0, -0.03, 0.01)
    sv += [billy, bh]
    # keychain: a pewter footprint charm, split ring and a short chain
    ch = tk.slab('charm', [(-0.01, -0.02), (0.008, -0.02), (0.013, 0.0), (0.012, 0.015), (0.004, 0.022), (-0.008, 0.02), (-0.013, 0.004)], 0.004, plane='XZ', at=0.0, bevel=0.0015, segs=2)
    tk.move(ch, (0, 0, 0.0))
    ring = tk.tube('ring', [(0.011 * math.cos(a), 0, 0.045 + 0.011 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)[:-1]], 0.0013, n=5, closed=True)
    lk = [tk.tube('lk', [(0.003 * math.cos(a), 0, 0.028 + k * 0.006 + 0.004 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], 0.0008, n=4, closed=True) for k in range(2)]
    kc = tkit.obj_join([ch, ring] + lk, 'sv_keychain')
    tk.move(kc, (0, 0, 0.02))
    tkit.assign(kc, tkit.photo_mat('sv_pewter', 'metal_plate', 0.1, tint=(0.7, 0.7, 0.68), sat=0.1, metal=1.0, ao=0.6, ao_dist=0.005, rough_k=0.8))
    tkit.bake(kc, 256, SMP)
    sv.append(kc)
    # postcards (four, one per quarter of the atlas)
    pcm = tkit.image_mat('sv_postcards', os.path.join(B, 'postcards.jpg'), 0.7)
    for i in range(4):
        u0, v1 = (i % 2) * 0.5, 1 - (i // 2) * 0.5
        o = tk.from_pydata(f'sv_postcard_{i}', [(-0.075, 0, 0), (0.075, 0, 0), (0.075, 0, 0.0742), (-0.075, 0, 0.0742)], [[0, 1, 2, 3]])
        if o.data.polygons[0].normal.y > 0:
            o.data.flip_normals()
        uvl = o.data.uv_layers.new(name='UVMap')
        for li in o.data.polygons[0].loop_indices:
            x, _, z = o.data.vertices[o.data.loops[li].vertex_index].co
            uvl.data[li].uv = (u0 + (0.4941 if x > 0 else 0.0029), v1 - (0.0059 if z > 0 else 0.494))
        sol = o.modifiers.new('s', 'SOLIDIFY')
        sol.thickness = 0.0006
        tk.apply(o)
        tkit.assign(o, pcm)
        sv.append(o)

# ================================================================== the BUSHED BOBBLERS
if ONLY in (None, 'bobble'):
    bo = out['bobble']
    SKIN = {0.12: (0.86, 0.68, 0.58), 0.2: (0.82, 0.62, 0.5), 0.24: (0.8, 0.6, 0.48), 0.3: (0.76, 0.56, 0.42), 0.35: (0.74, 0.54, 0.4), 0.62: (0.5, 0.33, 0.22)}
    hx = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))  # noqa: E731
    SER = [
        # id, skin, hair (style, colour), facial, shirt (plaid colours or plain), outer (colour or None), legs, boots, hat (kind, colour, colour2), kid
        ('gerard', 0.12, ('receding', '#e8e4dc'), 'walrus', ('#21412f', '#14203a', '#8a1d1c'), '#8a6a44', '#4a4036', '#3a2416', None, False),
        ('odile', 0.2, ('ponytail', '#d4cfc6'), None, '#d8cdb8', '#6a3a48', '#3a3a40', '#2a1e14', None, False),
        ('doug', 0.24, ('short', '#5a3e26'), 'stubble', ('#2a5a8a', '#1c2c48', '#d9d4c4'), '#2f4a3a', '#7a6a4c', '#5a4028', ('cap', '#2a3a4a', '#2a3a4a'), False),
        ('jojo', 0.35, ('ponytail', '#8a5a32'), None, ('#a3161b', '#141012', None), None, '#3a4e70', '#6a4a2a', ('pom', '#2a5a8a', '#e8e0cc'), True),
        ('lucien', 0.2, ('short', '#3a2a1c'), 'moustache', '#d8ccb4', None, '#6a5a40', '#3a2a1c', ('toque', '#e6e0d2', '#e6e0d2'), False),
        ('hollis', 0.18, ('thin', '#ece8e0'), 'fullBeard', ('#7a3a1e', '#3a2618', '#b88a52'), '#5a4a3a', '#3a3a36', '#2a1e14', None, False),
        ('esko', 0.3, ('shaggy', '#5a3a22'), 'beard', ('#a3161b', '#141012', None), None, '#4a4236', '#3a2618', ('cap', '#5a4430', '#8a6a48'), False),
        ('megan', 0.62, ('ponytail', '#1e1612'), None, '#8a7a50', '#3a4a2a', '#4e5038', '#4a3020', ('toque', '#2f4a2a', '#c8a020'), False),
    ]
    vinyl_black = P('bb_base', (0.04, 0.035, 0.03), 0.25, ao=0.5)
    gold = tkit.photo_mat('bb_gold', 'metal_plate', 0.2, tint=(1.0, 0.78, 0.3), sat=0.2, metal=1.0, ao=0.5, ao_dist=0.01, rough_k=0.5)
    eye_m = P('bb_eye', (0.02, 0.018, 0.016), 0.08, ao=0.1, var=0)
    white_m = P('bb_white', (0.95, 0.94, 0.9), 0.2, ao=0.2, var=0)

    def bobble(fid, skin_t, hairs, facial, shirt, outer, legs, boots, hat, kid, secret=False):
        sk = SKIN.get(skin_t, (0.8, 0.6, 0.48))
        m_skin = P(f'bb_skin_{fid}', sk, 0.45, ao=0.6, var=0.05)
        m_hair = P(f'bb_hair_{fid}', hx(hairs[1]), 0.6, ao=0.8, bump=0.6, bump_scale=600, bump_stretch=(1, 1, 0.3))
        m_shirt = plaid(f'bb_shirt_{fid}', hx(shirt[0]), hx(shirt[1]), hx(shirt[2]) if shirt[2] else None) if isinstance(shirt, tuple) else P(f'bb_shirt_{fid}', hx(shirt), 0.7, ao=0.7)
        m_out = P(f'bb_out_{fid}', hx(outer), 0.75, ao=0.7) if outer else m_shirt
        m_legs = P(f'bb_legs_{fid}', hx(legs), 0.8, ao=0.7)
        m_boot = P(f'bb_boot_{fid}', hx(boots), 0.45, ao=0.7)
        s = 0.86 if kid else 1.0
        # ---- base: a black vinyl puck with a gold name plate (gold base for the secret)
        base = tk.lathe('base', [(0, 0), (0.045, 0), (0.047, 0.004), (0.046, 0.014), (0.043, 0.016), (0, 0.016)], n=28)
        tkit.assign(base, gold if secret else vinyl_black)
        plate = tk.rbox('plate', (0.04, 0.004, 0.008), (0, -0.045, 0.009), bevel=0.001, segs=1)
        tkit.assign(plate, gold if not secret else vinyl_black)
        if secret:
            body = MB([('E', (0, 0.0, 0.065), (0.03, 0.025, 0.035)), ('E', (0, -0.003, 0.09), (0.028, 0.022, 0.022)),
                       ('C', (0.012, 0, 0.05), (0.014, -0.004, 0.025), 0.011), ('C', (-0.012, 0, 0.05), (-0.014, -0.004, 0.025), 0.011),
                       ('E', (0.014, -0.01, 0.02), (0.012, 0.02, 0.007)), ('E', (-0.014, -0.01, 0.02), (0.012, 0.02, 0.007)),
                       ('C', (0.03, 0, 0.095), (0.04, -0.01, 0.045), 0.009), ('C', (-0.03, 0, 0.095), (-0.04, -0.01, 0.045), 0.009)], 0.0025, 'b')
            finish(body, 2500)
            tkit.assign(body, m_hair)
            neck_z = 0.108
        else:
            el = [('E', (0, 0.0, 0.075 * s), (0.024 * s, 0.018 * s, 0.024 * s)), ('E', (0, 0.0, 0.095 * s), (0.027 * s, 0.019 * s, 0.017 * s)),
                  ('E', (0, 0.0, 0.055 * s), (0.022 * s, 0.017 * s, 0.014 * s))]
            for sx in (1, -1):
                el += [('C', (sx * 0.009 * s, 0, 0.05 * s), (sx * 0.01 * s, -0.002, 0.024), 0.0085 * s), ('E', (sx * 0.01 * s, -0.006, 0.019), (0.009, 0.015, 0.006)),
                       ('C', (sx * 0.026 * s, 0, 0.1 * s), (sx * 0.032 * s, -0.008, 0.07 * s), 0.0065 * s), ('C', (sx * 0.032 * s, -0.008, 0.07 * s), (sx * 0.03 * s, -0.016, 0.052 * s), 0.0058 * s),
                       ('E', (sx * 0.03 * s, -0.018, 0.047 * s), (0.006, 0.006, 0.007))]
            body = MB(el, 0.0022, 'b')
            finish(body, 3000)
            hip, chest = 0.058 * s, 0.11 * s
            def mb(c, n):
                x, y, z = c
                if z < 0.026:
                    return m_boot
                if abs(x) > 0.024 * s and z < 0.075 * s and y < -0.008:
                    return m_skin  # hands
                if z < hip:
                    return m_legs
                if outer and (abs(x) > 0.012 * s or y > 0.0):
                    return m_out
                return m_shirt
            region(body, mb)
            neck_z = 0.104 * s
        tk.move(body, (0, 0, 0.016))
        body = tkit.obj_join([base, plate, body], f'bb_{fid}_body')
        tkit.bake(body, 512, SMP)
        # ---- the head: big and round, the neck spring's pivot at its origin
        hr = 0.034 if not kid else 0.032
        if secret:
            hel = [('E', (0, 0, 0.035), (0.034, 0.033, 0.036)), ('E', (0, 0.006, 0.065), (0.012, 0.024, 0.016)), ('E', (0, -0.028, 0.042), (0.03, 0.012, 0.008)),
                   ('E', (0, -0.033, 0.022), (0.02, 0.014, 0.012)), ('E', (0.012, -0.036, 0.036), (0.008, 0.007, 0.007), True), ('E', (-0.012, -0.036, 0.036), (0.008, 0.007, 0.007), True)]
            hd = MB(hel, 0.0018, 'h')
            finish(hd, 3500)
            face = P('bb_bfface', (0.09, 0.07, 0.06), 0.4, ao=0.6)
            region(hd, lambda c, n: face if (c[1] < -0.026 and abs(c[0]) < 0.022 and c[2] < 0.045) else m_hair)
        else:
            hel = [('E', (0, 0, 0.034), (hr, hr * 0.95, hr * 1.02)), ('E', (0, -0.012, 0.016), (hr * 0.8, hr * 0.7, hr * 0.55)),
                   ('E', (0, -0.034, 0.03), (0.006, 0.006, 0.007)), ('E', (hr * 0.95, 0.0, 0.03), (0.004, 0.007, 0.009)), ('E', (-hr * 0.95, 0.0, 0.03), (0.004, 0.007, 0.009)),
                   ('C', (-0.009, -0.03, 0.016), (0.009, -0.03, 0.016), 0.0022, True)]
            hd = MB(hel, 0.0016, 'h')
            finish(hd, 2500)
            tkit.assign(hd, m_skin)
            parts_h = [hd]
            style = hairs[0]
            hl = []
            if style in ('short', 'crew', 'shaggy', 'ponytail', 'thin', 'receding'):
                top = 0.4 if style in ('receding', 'thin') else 0.0
                hl.append(('E', (0, 0.004, 0.046 + top * 0.004), (hr * 1.04, hr * 1.0, hr * 0.8 - top * 0.008)))
                hl.append(('E', (0, -0.024 + top * 0.02, 0.034), (hr * 1.2, hr * 0.6, hr * 0.75), True))  # the face shows
                hl.append(('E', (0, -0.02, 0.0), (hr, hr, 0.02), True))
                if style == 'shaggy':
                    hl.append(('E', (0, 0.012, 0.02), (hr * 1.06, hr * 0.9, hr * 0.6)))
                if style == 'ponytail':
                    hl.append(('C', (0, 0.03, 0.045), (0, 0.045, 0.012), 0.008))
            if facial in ('beard', 'fullBeard'):
                hl.append(('E', (0, -0.018, 0.012), (hr * 0.85, hr * 0.6, hr * 0.55 if facial == 'fullBeard' else hr * 0.42)))
                hl.append(('E', (0, -0.04, 0.028), (0.012, 0.012, 0.008), True))
            if facial in ('walrus', 'moustache', 'beard', 'fullBeard'):
                w_ = 0.016 if facial == 'walrus' else 0.011
                hl.append(('E', (0, -0.033, 0.022), (w_, 0.006, 0.004 if facial != 'walrus' else 0.006)))
            if hl:
                hh = MB(hl, 0.0016, 'hair')
                if len(hh.data.vertices):
                    finish(hh, 2500)
                    tkit.assign(hh, m_hair)
                    parts_h.append(hh)
                else:
                    tk.delete(hh)
            if hat:
                kind, c1, c2 = hat
                m_hat = P(f'bb_hat_{fid}', hx(c1), 0.85, ao=0.7, bump=0.5, bump_scale=900)
                if kind in ('toque', 'pom'):
                    tq = tk.lathe('tq', [(hr * 1.06, 0.034), (hr * 1.08, 0.044), (hr * 1.0, 0.058), (hr * 0.75, 0.07), (hr * 0.35, 0.076), (0, 0.077)], n=24)
                    cuff = tk.lathe('cuff', [(hr * 1.09, 0.03), (hr * 1.12, 0.034), (hr * 1.12, 0.046), (hr * 1.07, 0.048)], n=24)
                    tkit.assign(tq, m_hat)
                    tkit.assign(cuff, P(f'bb_hat2_{fid}', hx(c2), 0.85, ao=0.6, bump=0.5, bump_scale=900) if kind == 'pom' or c2 != c1 else m_hat)
                    parts_h += [tq, cuff]
                    if kind == 'pom':
                        pom = MB([('E', (0, 0, 0.082), (0.011, 0.011, 0.01))], 0.0015, 'pom')
                        finish(pom, 600)
                        tkit.assign(pom, P(f'bb_pom_{fid}', hx(c2), 0.95, ao=0.5, bump=0.9, bump_scale=1500))
                        parts_h.append(pom)
                else:
                    crown = tk.lathe('crown', [(hr * 1.05, 0.036), (hr * 1.06, 0.05), (hr * 0.85, 0.066), (hr * 0.4, 0.073), (0, 0.074)], n=24)
                    brim = tk.slab('brim', [(-0.022, 0), (0.022, 0), (0.02, -0.018), (0.0, -0.024), (-0.02, -0.018)], 0.003, plane='XY', at=0.04, bevel=0.0012, segs=1)
                    tk.move(brim, (0, -hr * 0.98, 0.0))
                    tkit.assign(crown, m_hat)
                    tkit.assign(brim, m_hat)
                    parts_h += [crown, brim]
            # eyes: glossy black, a white catchlight; brows
            for sx in (1, -1):
                e = tk.lathe('e', [(0, -0.005), (0.0035, -0.0035), (0.0048, 0), (0.0035, 0.0035), (0, 0.005)], n=10)
                tk.scale(e, (1, 0.5, 1.15))
                tk.move(e, (sx * 0.0115, -hr * 0.93, 0.037))
                tkit.assign(e, eye_m)
                hl_ = tk.lathe('hl', [(0, -0.0012), (0.0012, 0), (0, 0.0012)], n=6)
                tk.move(hl_, (sx * 0.0115 + 0.0015, -hr * 0.93 - 0.0026, 0.0395))
                tkit.assign(hl_, white_m)
                br = tk.tube('br', [(sx * 0.006, -hr * 0.92, 0.046), (sx * 0.0115, -hr * 0.95, 0.048), (sx * 0.017, -hr * 0.9, 0.046)], 0.0013, n=5)
                tkit.assign(br, m_hair)
                parts_h += [e, hl_, br]
            hd = tkit.obj_join(parts_h, 'head')
        hd.name = f'bb_{fid}_head'
        tk.move(hd, (0, 0, 0))
        tkit.bake(hd, 512, SMP)
        hd.location = (0, 0, neck_z + 0.016)
        hd['spring'] = 1
        body['bobble'] = fid
        return [body, hd]

    for spec in SER:
        bo += bobble(*spec)
    bo += bobble('bigfoot', 0.3, ('shaggy', '#3a2416'), None, '#3a2416', None, '#3a2416', '#3a2416', None, False, secret=True)
    # ---- the blind box: five faces with the printed atlas (cells 256 x 384 of 1024 x 768), the lid, the foil bag
    BW, BD, BH = 0.075, 0.075, 0.11
    def face(name, V, cell, rot=0):
        o = tk.from_pydata(name, V, [[0, 1, 2, 3]])
        uvl = o.data.uv_layers.new(name='UVMap')
        c, r = cell
        u0, u1 = c * 0.25 + 0.004, c * 0.25 + 0.246
        v1, v0 = 1 - r * 0.5 - 0.004, 1 - r * 0.5 - 0.496
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        uvs = uvs[rot:] + uvs[:rot]
        for li, uv in zip(o.data.polygons[0].loop_indices, uvs):
            uvl.data[li].uv = uv
        return o
    x, y = BW / 2, BD / 2
    faces = [face('f', [(-x, -y, 0), (x, -y, 0), (x, -y, BH), (-x, -y, BH)], (0, 0)), face('b', [(x, y, 0), (-x, y, 0), (-x, y, BH), (x, y, BH)], (1, 0)),
             face('l', [(-x, y, 0), (-x, -y, 0), (-x, -y, BH), (-x, y, BH)], (2, 0)), face('r', [(x, -y, 0), (x, y, 0), (x, y, BH), (x, -y, BH)], (3, 0)),
             face('bt', [(-x, y, 0), (x, y, 0), (x, -y, 0), (-x, -y, 0)], (1, 1))]
    bx = tkit.obj_join(faces, 'bb_box')
    sol = bx.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.0012
    sol.offset = -1
    tk.apply(bx)
    pmat = tkit.image_mat('bb_print', os.path.join(B, 'box.jpg'), 0.55)
    tkit.assign(bx, pmat)
    lid = face('bb_lid', [(-x, 0, 0), (x, 0, 0), (x, -BD, 0), (-x, -BD, 0)], (0, 1))
    sol = lid.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.0012
    tk.apply(lid)
    tkit.assign(lid, pmat)
    lid.location = (0, y, BH)
    # foil bag: a pillow, crimped at the ends, in two halves (it tears across the middle)
    foil_m = P('bb_foil', (0.78, 0.8, 0.84), 0.22, metal=1.0, ao=0.4, bump=0.8, bump_scale=120, var=0.08)
    halves = []
    for k, (z0, z1) in enumerate(((0.0, 0.05), (0.05, 0.1))):
        rings = []
        for z in np.linspace(z0, z1, 6):
            tcrimp = min(z, 0.1 - z) / 0.012
            w_ = 0.06 * min(1, 0.35 + tcrimp)
            h_ = 0.014 * min(1, tcrimp)
            rings.append({'c': (0, 0, z), 'w': w_, 'h': max(0.001, h_), 'e': 2.2})
        o = tk.loft(f'bb_foil_{"ab"[k]}', rings, n=16, up=(0, 1, 0), cap0='flat' if k == 0 else None, cap1=None if k == 0 else 'flat')
        tk.subsurf(o, 1)
        V = tk.verts(o)
        V[:, 1] += 0.0015 * np.sin(V[:, 0] * 900 + V[:, 2] * 400)
        tk.set_verts(o, V)
        tkit.assign(o, foil_m)
        tk.smooth(o)
        tkit.bake(o, 256, 2)
        halves.append(o)
    halves[1].location = (0, 0, 0.0)
    bo += [bx, lid] + halves

# ================================================================== export
for key, obs in out.items():
    if obs:
        print(key, len(obs), 'objects', tkit.tris(obs), 'tris')
        tkit.export(obs, f'{key}.glb')
# a line-up for the eye
allp = [o for v in out.values() for o in v]
keys = []
for o in allp:
    k = o.name.rsplit('_', 1)[0] if o.name.startswith('bb_') and o.name.split('_')[-1] in ('body', 'head') else o.name
    k = 'sv_billy' if o.name.startswith('sv_billy') else k
    if k not in keys:
        keys.append(k)
    i = keys.index(k)
    o.location = Vector(o.location) + Vector(((i % 8) * 0.3 - 1.05, (i // 8) * 0.45, 0))
tkit.preview(os.path.join(B, f'props_{ONLY or "all"}.png'), cam=((0.0, -2.2, 1.1), (0.0, 0.5, 0.05)), lens=40, res=(1600, 900), samples=16)
