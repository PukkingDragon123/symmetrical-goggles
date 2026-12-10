"""BUSHED r10-tourist: the giant roadside Sasquatch at Pruneau's (blender -b -P tools/blender/tourist/statue.py).

A 1967 fibreglass roadside attraction, 5 m of hunched, waving Sasquatch on a fieldstone plinth with a concrete cap
and a cast-bronze bilingual plaque.
r11-toys: the figure is now the blocky, faceted GG-style carving from tools/blender/toys/statue/sasquatch.py (planes and
big carved tufts, painted fibreglass with sun-fade, chips, algae; its own painted atlas, imported here as is, never
re-baked): build that first (blender -b -P tools/blender/toys/statue/sasquatch.py). The plinth, plaque and roadside
furniture are low-poly (chamfered boxes, few big stones); every letter is real OFL type (r12-fonts: tools/fonts/pxgeo.py).
Output: public/assets/models/tourist/bigfoot_statue.glb (objects: statue, plinth, plaque, viewer, donation, photo_spot).
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts'))
import pxgeo  # noqa: E402
import tk  # noqa: E402
import tkit  # noqa: E402

FAST = '--fast' in sys.argv
tkit.reset()
PL = 1.15      # plinth height (the figure stands on it)

# ------------------------------------------------------------------ the figure: the faceted carving, stood on the plinth
SQ = os.path.join(tkit.HERE, '..', 'toys', '_build', 'tourist', 'sasquatch_game.glb')
bpy.ops.import_scene.gltf(filepath=SQ)
fig = bpy.data.objects['statue']
fig.parent = None
for x in list(bpy.context.scene.objects):
    x.select_set(x is fig)
bpy.context.view_layer.objects.active = fig
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
tk.move(fig, (0, 0, PL))
print('statue tris', tk.tri_count(fig))

# ------------------------------------------------------------------ plinth: fieldstone veneer, concrete cap, a footing
# r11-toys: low poly. Fewer, bigger stones as chamfered blocks (one bevel segment), their buried backs deleted; the
# photo-textured fieldstone and mortar carry the rest.
pw, pd = 2.7, 2.3
core = tk.rbox('plinth', (pw, pd, PL - 0.14), (0, 0, (PL - 0.14) / 2), bevel=0.04, segs=1)
cap = tk.rbox('cap', (pw + 0.16, pd + 0.16, 0.16), (0, 0, PL - 0.07), bevel=0.03, segs=1)
foot = tk.rbox('foot', (pw + 0.34, pd + 0.34, 0.14), (0, 0, 0.0), bevel=0.03, segs=1)
stones = []
rng = np.random.default_rng(7)
for face, (nx, ny) in enumerate(((0, -1), (0, 1), (1, 0), (-1, 0))):
    L = pw if ny else pd
    z = 0.1
    row = 0
    while z < PL - 0.22:
        h = min(rng.uniform(0.24, 0.34), PL - 0.16 - z)
        x = -L / 2 + (0.0 if row % 2 else -0.2)
        while x < L / 2:
            w = rng.uniform(0.38, 0.66)
            xa, xb = max(-L / 2 + 0.01, x + 0.015), min(L / 2 - 0.01, x + w - 0.015)
            if xb - xa > 0.12:
                cx, cw = (xa + xb) / 2, xb - xa
                st = tk.rbox('st', (cw, rng.uniform(0.06, 0.1), h - rng.uniform(0.025, 0.05)), (0, 0, 0), bevel=0.04, segs=1)
                Vs = tk.verts(st)
                Vs += rng.normal(0, 0.014, Vs.shape) * np.array([1, 0.4, 1])
                tk.set_verts(st, Vs)
                tk.rotate(st, rng.uniform(-5, 5), 'Y')
                tk.drop_faces(st, lambda C, N: N[:, 1] > 0.8)  # the back, against the core: never seen
                if ny:
                    if ny > 0:
                        tk.rotate(st, 180, 'Z')
                    tk.move(st, (cx * -ny, ny * (pd / 2 + 0.005), z + h / 2))
                else:
                    tk.rotate(st, 90 if nx > 0 else -90, 'Z')
                    tk.move(st, (nx * (pw / 2 + 0.005), cx * nx, z + h / 2))
                stones.append(st)
            x += w
        z += h
        row += 1
stones = tkit.obj_join(stones, 'stones')
plinth = tkit.obj_join([core, cap, foot, stones], 'plinth')
tk.drop_faces(plinth, lambda C, N: (N[:, 2] < -0.9) & (C[:, 2] < 0.01))  # the footing's underside, on the ground

GRAF = os.path.join(tkit.BUILD, 'graffiti.png')


def graffiti(t, col, co):
    sep = t.n('ShaderNodeSeparateXYZ')
    t.l(co, sep.inputs[0])
    geo = t.n('ShaderNodeNewGeometry')
    ns = t.n('ShaderNodeSeparateXYZ')
    t.l(geo.outputs['Normal'], ns.inputs[0])
    v = t.math('DIVIDE', t.math('SUBTRACT', sep.outputs[2], 0.12), PL - 0.36)
    masks = []
    for (uax, sgn, L0, uo, us, nax, nsg) in ((0, 1, pw, 0.0, 1.0, 1, -1), (1, 1, pd, 0.35, 0.65, 0, 1)):
        u = t.math('ADD', t.math('MULTIPLY', t.math('DIVIDE', t.math('ADD', t.math('MULTIPLY', sep.outputs[uax], sgn), L0 / 2), L0), us), uo)
        cmb = t.n('ShaderNodeCombineXYZ')
        t.l(u, cmb.inputs[0])
        t.l(v, cmb.inputs[1])
        im = t.n('ShaderNodeTexImage', image=tkit.image(GRAF, True), extension='CLIP')
        t.l(cmb.outputs[0], im.inputs[0])
        facing = t.math('GREATER_THAN', t.math('MULTIPLY', ns.outputs[nax], nsg), 0.6)
        masks.append(t.math('MULTIPLY', im.outputs[1], facing))
    m = t.math('MAXIMUM', masks[0], masks[1])
    hue = t.ramp(t.noise(1.3, 2, 0.4, co), [(0.3, (0.02, 0.02, 0.025)), (0.42, (0.5, 0.03, 0.02)), (0.55, (0.04, 0.1, 0.42)),
                                            (0.68, (0.75, 0.74, 0.7)), (0.8, (0.02, 0.02, 0.025))])
    return t.mix(col, hue, t.math('MULTIPLY', m, 0.88))


m_mortar = tkit.photo_mat('mortar', 'chipped_concrete', scale=1.2, tint=(0.92, 0.9, 0.86), ao=0.9, ao_dist=0.08, dirt=((0.22, 0.2, 0.15), 0.5, 0.5), post=graffiti)
m_stone = tkit.photo_mat('fieldstone', 'stacked_stone_wall', scale=1.4, tint=(0.95, 0.95, 0.93), sat=0.55, ao=0.7, ao_dist=0.06, var=0.25, var_scale=3,
                         dirt=((0.2, 0.22, 0.14), 0.45, 0.45), post=graffiti)
m_cap = tkit.photo_mat('cap_concrete', 'chipped_concrete', scale=1.6, tint=(0.95, 0.93, 0.9), ao=0.7, ao_dist=0.3, dirt=((0.25, 0.25, 0.2), 0.3, PL))
tkit.assign(plinth, m_mortar)
i_st = tkit.add_mat(plinth, m_stone)
i_cap = tkit.add_mat(plinth, m_cap)
pol = plinth.data.polygons
cs = np.zeros(len(pol) * 3)
pol.foreach_get('center', cs)
cs = cs.reshape(-1, 3)
nrm = np.zeros(len(pol) * 3)
pol.foreach_get('normal', nrm)
nrm = nrm.reshape(-1, 3)
ax = np.abs(cs[:, 0]) - pw / 2
ay = np.abs(cs[:, 1]) - pd / 2
mi = np.where((cs[:, 2] > PL - 0.16) | (cs[:, 2] < 0.075), i_cap, np.where(np.maximum(ax, ay) > 0.012, i_st, 0)).astype(np.int32)
pol.foreach_set('material_index', mi)

# ------------------------------------------------------------------ the bronze plaque (letters from a mask, see plaque_mask)
import subprocess  # noqa: E402

PW, PH = 1.0, 0.62
mpath = os.path.join(tkit.BUILD, 'plaque_mask.png')
subprocess.run(['python3', os.path.join(tkit.HERE, 'print2d.py'), 'plaque', mpath], check=True)
plaque = tk.rbox('plaque', (PW, 0.03, PH), (0, 0, 0), bevel=0.012, segs=1)
PZ = 0.62
tk.move(plaque, (0, -(pd / 2 + 0.07 + 0.015), PZ))
m_pl, t = tkit.new_mat('bronze')
co = t.coords('object')
sx = t.n('ShaderNodeSeparateXYZ')
t.l(co, sx.inputs[0])
u = t.math('ADD', t.math('DIVIDE', sx.outputs[0], PW), 0.5)
v = t.math('ADD', t.math('DIVIDE', t.math('SUBTRACT', sx.outputs[2], PZ), PH), 0.5)
cmb = t.n('ShaderNodeCombineXYZ')
t.l(u, cmb.inputs[0])
t.l(v, cmb.inputs[1])
mi_ = t.n('ShaderNodeTexImage', image=tkit.image(mpath, False), extension='CLIP')
t.l(cmb.outputs[0], mi_.inputs[0])
front = t.math('GREATER_THAN', t.math('MULTIPLY', sx.outputs[1], -1.0), pd / 2 + 0.07 + 0.026)
let = t.math('MULTIPLY', mi_.outputs[0], front)
d_, n_, a_ = tkit.tex_files('metal_plate')
dd = t.photo(d_, 0.6, True, True, co)
bronze = t.mix(t.hsv(dd.outputs[0], sat=0.2), (0.55, 0.36, 0.17), 1.0, 'MULTIPLY')
dg, _, _ = tkit.tex_files('green_metal_rust')
gr = t.photo(dg, 0.5, True, True, co)
pat = t.mix(t.mix(bronze, (0.16, 0.1, 0.06), 0.65), t.mix(gr.outputs[0], (0.35, 0.55, 0.45), 0.5, 'MULTIPLY'), t.math('MULTIPLY', t.noise(6, 6, 0.7, co), 0.9))
col = t.mix(pat, t.mix(bronze, (1.25, 1.1, 0.9), 1.0, 'MULTIPLY'), let)
col = t.mix(col, t.mix((1, 1, 1), t.ao(0.03), 0.7), 1.0, 'MULTIPLY')
rough = t.mix((0.75, 0.75, 0.75), (0.32, 0.32, 0.32), let)
metal = t.mix((0.25, 0.25, 0.25), (0.9, 0.9, 0.9), let)
blur = t.n('ShaderNodeTexImage', image=tkit.image(mpath, False), extension='CLIP', interpolation='Cubic')
t.l(cmb.outputs[0], blur.inputs[0])
nrm = tkit.bump_from(t, t.math('MULTIPLY', blur.outputs[0], front), 1.0, 0.004)
tkit.finish_mat(t, col, t.bw(rough), t.bw(metal), nrm)
tkit.assign(plaque, m_pl)
# four bronze bolt heads
bolts = []
for bx in (-PW / 2 + 0.05, PW / 2 - 0.05):
    for bz in (PZ - PH / 2 + 0.05, PZ + PH / 2 - 0.05):
        b = tk.lathe('bolt', [(0, -0.004), (0.016, -0.004), (0.016, 0.0), (0.012, 0.008), (0, 0.01)], n=6, axis='Y')
        tk.rotate(b, 180, 'Z')
        tk.move(b, (bx, -(pd / 2 + 0.07 + 0.031), bz))
        bolts.append(b)
plaque = tkit.obj_join([plaque] + bolts, 'plaque')

# ------------------------------------------------------------------ roadside furniture (each at its own origin, front -Y)
# r11-toys: low poly (8-12-sided lathes, one-segment chamfers); r12-fonts: real type as geometry (pxgeo: Inter, Oswald, Overpass)
def lin(h):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def words(s_, face, at, mat, width=None, px=None, yaw=0.0, plane='front'):
    o = pxgeo.words(s_, face, px=px, width=width, at=at, plane=plane, yaw=yaw)
    tkit.assign(o, mat)
    return o


m_yel = tkit.paint_mat('viewer_paint', lin('#c99a1e'), rough=0.42, metal=0.15, ao=0.7, ao_dist=0.05, var=0.1, under='rusty_metal_02', bump=0.3,
                       chip=((0.22, 0.2, 0.18), 0.4))
m_blk = tkit.paint_mat('viewer_black', (0.015, 0.015, 0.015), rough=0.55, ao=0.6, ao_dist=0.03, var=0.08, bump=0.3, bump_scale=300)
m_cream = tkit.paint_mat('viewer_cream', lin('#efe6cf'), rough=0.5, ao=0.4, var=0.05, bump=0.1)
m_lens = tkit.glass_mat('glass_viewer', tint=(0.5, 0.6, 0.65), rough=0.02)
vp = [tk.lathe('vb', [(0, 0), (0.2, 0), (0.2, 0.022), (0.17, 0.036), (0.075, 0.07), (0.064, 0.095), (0, 0.095)], n=12)]
for a in range(4):
    b = tk.lathe('bolt', [(0, 0.03), (0.017, 0.03), (0.017, 0.04), (0.011, 0.048), (0, 0.05)], n=6)
    tk.move(b, (0.15 * math.cos(a * math.pi / 2 + 0.78), 0.15 * math.sin(a * math.pi / 2 + 0.78), -0.012))
    vp.append(b)
vp.append(tk.cyl('post', 0.055, 0.09, 1.04, n=10, bevel=0.004, segs=1))
vp.append(tk.lathe('collar', [(0, 1.0), (0.08, 1.0), (0.085, 1.03), (0.08, 1.06), (0, 1.06)], n=10))
vp.append(tk.rbox('coin', (0.22, 0.17, 0.25), (0, 0, 1.18), bevel=0.025, segs=1))
vp.append(tk.rbox('head', (0.5, 0.32, 0.25), (0, 0, 1.43), bevel=0.07, segs=2))
vp.append(tk.rbox('yoke', (0.1, 0.12, 0.1), (0, 0, 1.3), bevel=0.02, segs=1))
for o in vp:
    tkit.assign(o, m_yel)
for sx in (-1, 1):
    bar = tk.cyl('barrel', 0.075, -0.25, -0.12, n=10, at=(sx * 0.11, 1.43), axis='Y', bevel=0.008, segs=1)
    tkit.assign(bar, m_yel)
    hood = tk.cyl('hood', 0.082, -0.27, -0.24, n=10, at=(sx * 0.11, 1.43), axis='Y', bevel=0.005, segs=1)
    tkit.assign(hood, m_blk)
    lens = tk.cyl('lens', 0.064, -0.262, -0.255, n=10, at=(sx * 0.11, 1.43), axis='Y', bevel=0.0, segs=0)
    tkit.assign(lens, m_lens)
    eye = tk.cyl('eyep', 0.03, 0.14, 0.2, n=8, at=(sx * 0.045, 1.46), axis='Y', bevel=0.006, segs=1)
    tkit.assign(eye, m_blk)
    grip = tk.tube('grip', [(sx * 0.24, 0.0, 1.42), (sx * 0.33, 0.0, 1.42), (sx * 0.33, 0.12, 1.42)], 0.018, n=6)
    tkit.assign(grip, m_blk)
    vp += [bar, hood, lens, eye, grip]
vis = tk.rbox('visor', (0.26, 0.09, 0.014), (0, 0.19, 1.505), bevel=0.006, segs=1)
tkit.assign(vis, m_blk)
slot = tk.rbox('slot', (0.008, 0.01, 0.05), (0, 0.086, 1.22), bevel=0.002, segs=0)
tkit.assign(slot, m_blk)
ret = tk.rbox('ret', (0.06, 0.02, 0.035), (0, 0.088, 1.11), bevel=0.006, segs=1)
tkit.assign(ret, m_blk)
lab = tk.rbox('label', (0.17, 0.004, 0.034), (0, 0.086, 1.272), bevel=0.0, segs=0)  # a black enamel plate, cream type
tkit.assign(lab, m_blk)
vp += [vis, slot, ret, lab, words('25¢ · 2 MIN', 'silkb', (0.0, 0.0885, 1.262), m_cream, width=0.15, yaw=180)]
viewer = tkit.obj_join(vp, 'viewer')
tk.smooth(viewer, 40)

# the donation box on a cedar post: red paint, a padlock, a slot, a hopeful hand-lettered sign
m_red = tkit.paint_mat('dons_red', lin('#8e2a20'), rough=0.6, ao=0.7, ao_dist=0.04, var=0.1, under='weathered_brown_planks', bump=0.4, chip=((0.45, 0.36, 0.28), 0.3))
m_cedar = tkit.photo_mat('dons_cedar', 'weathered_brown_planks', 0.5, tint=(0.85, 0.75, 0.62), ao=0.7, ao_dist=0.05)
m_steel = tkit.paint_mat('dons_steel', (0.4, 0.4, 0.4), rough=0.35, metal=1.0, ao=0.4, var=0.15, under='rusty_metal_02', bump=0.2)
dp = [tk.rbox('post', (0.09, 0.09, 1.02), (0, 0, 0.51), bevel=0.008, segs=1)]
tkit.assign(dp[0], m_cedar)
bx = tk.rbox('box', (0.34, 0.24, 0.3), (0, 0, 1.17), bevel=0.012, segs=1)
lid = tk.slab('lid', [(-0.14, 0.0), (0.14, 0.0), (0.14, 0.04), (-0.14, 0.09)], 0.4, plane='YZ', at=0.0, bevel=0.01, segs=1)
tk.move(lid, (0, 0, 1.32))
for o in (bx, lid):
    tkit.assign(o, m_red)
dp += [bx, lid]
sl = tk.rbox('slot', (0.12, 0.012, 0.012), (0, 0.0, 1.39), bevel=0.003, segs=0)
tkit.assign(sl, m_blk)
hasp = tk.rbox('hasp', (0.04, 0.008, 0.07), (0, -0.124, 1.3), bevel=0.003, segs=0)
lock_ = tk.rbox('lock', (0.045, 0.02, 0.04), (0, -0.135, 1.25), bevel=0.006, segs=1)
shk = tk.tube('shackle', [(-0.013, -0.135, 1.268), (-0.013, -0.135, 1.29), (0.0, -0.135, 1.3), (0.013, -0.135, 1.29), (0.013, -0.135, 1.268)], 0.004, n=4)
for o in (hasp, lock_, shk):
    tkit.assign(o, m_steel)
dp += [sl, hasp, lock_, shk]
dp.append(words('DONS · DONATIONS', 'silkb', (0, -0.1215, 1.186), m_cream, width=0.3))
dp.append(words('POUR REPEINDRE', 'silk', (0, -0.1215, 1.14), m_cream, width=0.2))
dp.append(words('LE SASQUATCH', 'silk', (0, -0.1215, 1.112), m_cream, width=0.17))
dp.append(words('TO REPAINT HIM · MERCI!', 'micro', (0, -0.1215, 1.075), m_cream, width=0.27))
donation = tkit.obj_join(dp, 'donation')
tk.smooth(donation, 40)

# a photo spot: a concrete pad with a pair of yellow Sasquatch footprints and a stencil
m_pad = tkit.photo_mat('pad_concrete', 'chipped_concrete', scale=1.0, tint=(0.95, 0.94, 0.9), ao=0.6, ao_dist=0.05, dirt=((0.25, 0.25, 0.2), 0.3, 0.1))
m_ylw = tkit.paint_mat('spot_yellow', lin('#e3b51c'), rough=0.6, ao=0.4, var=0.15, var_scale=30, under='chipped_concrete', bump=0.3,
                       chip=((0.6, 0.6, 0.57), 0.45))
sp = [tk.rbox('pad', (0.95, 0.75, 0.07), (0, 0, 0.0), bevel=0.02, segs=1)]
tkit.assign(sp[0], m_pad)
for sx in (-1, 1):
    sole = [(sx * 0.13 + (0.075 if math.sin(a) > 0 else 0.058) * math.cos(a), -0.06 + 0.17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    so = tk.slab('sole', sole, 0.004, plane='XY', at=0.036, bevel=0.0, segs=0)
    tkit.assign(so, m_ylw)
    sp.append(so)
    for i in range(5):
        tx = sx * 0.13 + sx * (i - 2) * -0.03
        toe = tk.slab('toe', tk.circle_pts(0.016 + 0.006 * (i == 0), 6, (tx, 0.14 - abs(i - 0.6) * 0.012)), 0.004, plane='XY', at=0.036, bevel=0.0, segs=0)
        tkit.assign(toe, m_ylw)
        sp.append(toe)
sp.append(words('PHOTO ICI · HERE', 'sign', (0, -0.31, 0.0365), m_ylw, width=0.62, plane='up'))  # r12-fonts: Overpass
spot = tkit.obj_join(sp, 'photo_spot')
for o_ in (viewer, donation, spot):
    tk.drop_faces(o_, lambda C, N: (N[:, 2] < -0.9) & (C[:, 2] < 0.005))  # undersides on the ground

# ------------------------------------------------------------------ bake and export
# r11-toys: the figure keeps its own painted atlas (no bake); the rest bakes small (old: 20.6 M texels in this GLB)
tkit.bake(plinth, 512 if FAST else 1024, 8 if FAST else 16, others_visible=True)
tkit.bake(plaque, 256 if FAST else 512, 8 if FAST else 16)
for o_ in (viewer, donation, spot):
    tkit.bake(o_, 256 if FAST else 512, 8 if FAST else 16)
ALL = [fig, plinth, plaque, viewer, donation, spot]
print('tris', {o.name: tk.tri_count(o) for o in ALL}, tkit.tris(ALL))
tkit.export(ALL, 'bigfoot_statue.glb')
viewer.location = (2.0, -1.7, 0)
viewer.rotation_euler = (0, 0, math.radians(200))
donation.location = (-1.85, -1.45, 0)
spot.location = (0.0, -3.2, 0)
tkit.preview(os.path.join(tkit.BUILD, 'statue_front.png'), cam=((3.2, -9.0, 3.4), (0, 0, 3.2)), lens=35, samples=16)
tkit.preview(os.path.join(tkit.BUILD, 'statue_face.png'), cam=((0.6, -2.4, 5.6), (0, -0.4, 5.5)), lens=50, samples=16)
tkit.preview(os.path.join(tkit.BUILD, 'statue_plaque.png'), cam=((1.9, -4.4, 1.4), (0.2, -1.3, 0.8)), lens=35, samples=16)
tkit.preview(os.path.join(tkit.BUILD, 'statue_furniture.png'), cam=((0.2, -5.6, 1.7), (0.0, -2.2, 0.9)), lens=40, samples=16)
