"""BUSHED r10-tourist: the giant roadside Sasquatch at Pruneau's (blender -b -P tools/blender/tourist/statue.py).

A 1967 fibreglass roadside attraction, 5 m of hunched, waving Sasquatch on a fieldstone plinth with a concrete cap
and a cast-bronze bilingual plaque. The figure is a metaball sculpt (barrel chest, sloping shoulders, conical crested
head, brow shelf, muzzle, long arms, flat feet), voxel-remeshed, given carved fur clumps (directional noise pushed
along the normals), decimated to a game mesh. Paint: dark brown semi-gloss over white fibreglass, sun-faded on top,
chipped, algae streaks running down, the face, palms and soles in black-brown leather paint, amber glass eyes.
Output: public/assets/models/tourist/bigfoot_statue.glb (objects: statue, plinth, plaque, eyes).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tk  # noqa: E402
import tkit  # noqa: E402
from tkit import NT  # noqa: E402

FAST = '--fast' in sys.argv
tkit.reset()
K = 1 / 0.574  # metaball radius -> visible radius
PL = 1.15      # plinth height (the figure stands on it)


def E(c, r, rot=None, neg=False, stiff=2.0):
    return ('ELLIPSOID', c, K, r, rot, neg, stiff)


def C(a, b, r, neg=False, stiff=2.0):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((1, 0, 0)).rotation_difference(d.normalized())
    return ('CAPSULE_Q', (a + b) / 2, K * r, d.length / 2, q, neg, stiff)


def sculpt(elems, res):
    mb = bpy.data.metaballs.new('bf')
    mb.resolution = mb.render_resolution = res
    mb.threshold = 0.6
    for e in elems:
        if e[0] == 'CAPSULE_Q':
            _, c, R, hl, q, neg, st = e
            el = mb.elements.new(type='CAPSULE')
            el.co, el.radius, el.size_x, el.rotation = c, R, hl, q
        else:
            _, c, R, sz, rot, neg, st = e
            el = mb.elements.new(type='ELLIPSOID')
            el.co, el.radius = c, R
            el.size_x, el.size_y, el.size_z = sz
            if rot:
                el.rotation = Euler([math.radians(v) for v in rot]).to_quaternion()
        el.use_negative = neg
        el.stiffness = st
    ob = bpy.data.objects.new('bf', mb)
    tk.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    return tk.link(bpy.data.objects.new('statue', me))


# ------------------------------------------------------------------ the figure (feet at z = 0, facing -Y)
B = []
# pelvis, belly, barrel chest, the hunched back rising into the skull, glutes
B += [E((0, 0.06, 2.3), (0.5, 0.38, 0.36)), E((0, -0.1, 2.72), (0.5, 0.42, 0.42)), E((0, -0.1, 3.3), (0.66, 0.48, 0.52)),
      E((0, 0.14, 3.62), (0.62, 0.42, 0.36), (-18, 0, 0)), E((0, 0.02, 4.02), (0.4, 0.36, 0.3), (-30, 0, 0)),
      E((0.24, 0.3, 2.2), (0.3, 0.26, 0.32)), E((-0.24, 0.3, 2.2), (0.3, 0.26, 0.32)),
      E((0.3, -0.36, 3.3), (0.26, 0.12, 0.22)), E((-0.3, -0.36, 3.3), (0.26, 0.12, 0.22)),  # pectorals
      E((0, -0.4, 2.7), (0.36, 0.14, 0.34))]  # the gut
# deltoids, traps
for s in (1, -1):
    B += [E((0.74 * s, 0.0, 3.82), (0.3, 0.3, 0.28)), E((0.36 * s, 0.12, 3.95), (0.3, 0.22, 0.2), (0, 20 * s, 0))]
# head: hunched forward, conical crest, brow shelf, muzzle, jaw; eye sockets and a mouth carved (negatives)
H = Vector((0, -0.3, 4.38))
B += [E(H + Vector((0, 0.06, 0.02)), (0.36, 0.36, 0.34)), E(H + Vector((0, 0.14, 0.28)), (0.1, 0.24, 0.16), (-25, 0, 0)),
      E(H + Vector((0, -0.27, 0.13)), (0.33, 0.12, 0.085)), E(H + Vector((0, -0.31, -0.1)), (0.23, 0.17, 0.15)),
      E(H + Vector((0, -0.2, -0.23)), (0.29, 0.24, 0.13)), E(H + Vector((0, -0.44, -0.02)), (0.13, 0.07, 0.075)),
      E(H + Vector((0.19, -0.22, -0.04)), (0.13, 0.12, 0.13)), E(H + Vector((-0.19, -0.22, -0.04)), (0.13, 0.12, 0.13)),
      E(H + Vector((0, -0.36, -0.2)), (0.17, 0.08, 0.05)),
      E(H + Vector((0.35, 0.06, 0.0)), (0.05, 0.08, 0.1)), E(H + Vector((-0.35, 0.06, 0.0)), (0.05, 0.08, 0.1))]
for s in (1, -1):
    B += [E(H + Vector((0.12 * s, -0.33, 0.03)), (0.06, 0.06, 0.045), None, True)]
B += [C(H + Vector((-0.12, -0.45, -0.2)), H + Vector((0.12, -0.45, -0.2)), 0.02, True),
      E(H + Vector((0.045, -0.5, -0.06)), (0.025, 0.03, 0.022), None, True), E(H + Vector((-0.045, -0.5, -0.06)), (0.025, 0.03, 0.022), None, True)]
# legs: short and heavy, knees never straight; big flat feet with toes
for s in (1, -1):
    hip, kn, an = Vector((0.36 * s, 0.06, 2.18)), Vector((0.42 * s, -0.12, 1.28)), Vector((0.4 * s, 0.04, 0.26))
    B += [C(hip, kn, 0.3), E((hip + kn) / 2 + Vector((0, 0.05, 0)), (0.3, 0.32, 0.42)), C(kn, an, 0.2),
          E(kn + Vector((0, 0.12, -0.3)), (0.22, 0.2, 0.3)), E(kn + Vector((0, -0.06, 0)), (0.17, 0.14, 0.15)),
          E((0.41 * s, -0.16, 0.13), (0.22, 0.46, 0.13)), E((0.4 * s, 0.14, 0.14), (0.18, 0.18, 0.14))]
    for i in range(5):
        tx = 0.41 * s + (i - 2) * 0.082 * s * -1
        B += [E((tx, -0.6 + abs(i - 1.2) * 0.03, 0.07), (0.05, 0.08, 0.06))]
# arms: the right (-X) raised in a big friendly wave, the left hanging to the knee
Rs, Re, Rw = Vector((-0.8, -0.02, 3.86)), Vector((-1.32, -0.18, 4.22)), Vector((-1.42, -0.26, 4.95))
Ls, Le, Lw = Vector((0.8, 0.0, 3.8)), Vector((1.0, -0.02, 2.95)), Vector((1.0, -0.16, 2.05))
B += [C(Rs, Re, 0.25), E((Rs + Re) / 2, (0.28, 0.25, 0.25), (0, -35, 0)), C(Re, Rw, 0.2), E(Re + (Rw - Re) * 0.3, (0.22, 0.22, 0.26), (0, -10, 0)),
      C(Ls, Le, 0.25), E((Ls + Le) / 2, (0.27, 0.27, 0.3)), C(Le, Lw, 0.2), E(Le + (Lw - Le) * 0.3, (0.22, 0.24, 0.26))]
# right hand: palm forward, fingers up and spread, thumb in
P = Rw + Vector((-0.02, -0.03, 0.26))
B += [E(P, (0.21, 0.08, 0.23))]
for i in range(4):
    x = P.x - 0.15 + i * 0.1
    a = P + Vector((x - P.x, 0, 0.2))
    B += [C(a, a + Vector(((i - 1.5) * 0.04, -0.02, 0.2 - abs(i - 1.5) * 0.025)), 0.045)]
B += [C(P + Vector((0.16, -0.02, -0.05)), P + Vector((0.28, -0.08, 0.1)), 0.05)]
# left hand: hanging, fingers curled
P = Lw + Vector((0.0, -0.04, -0.26))
B += [E(P, (0.09, 0.19, 0.24))]
for i in range(4):
    a = P + Vector((0, -0.14 + i * 0.09, -0.18))
    B += [C(a, a + Vector((-0.03, -0.06, -0.16)), 0.045), C(a + Vector((-0.03, -0.06, -0.16)), a + Vector((-0.08, -0.12, -0.12)), 0.04)]
B += [C(P + Vector((-0.06, -0.15, 0.05)), P + Vector((-0.1, -0.24, -0.12)), 0.05)]

fig = sculpt(B, 0.06 if FAST else 0.035)
print('metaball', tk.tri_count(fig))
tkit.remesh(fig, 0.05 if FAST else 0.022, smooth_iter=2)
print('remesh', tk.tri_count(fig))

# carved fur: clumps that run downward (stretched noise), deeper over the back, shoulders, forearms and thighs; the face,
# palms and soles stay smooth leather
V, N = tk.verts(fig), tk.vnormals(fig)
face_c = H + Vector((0, -0.3, -0.05))


def skin_mask(p):
    face = max(0.0, 1 - ((p[0] / 0.26) ** 2 + ((p[1] - face_c.y) / 0.22) ** 2 + ((p[2] - face_c.z) / 0.3) ** 2))
    palmR = max(0.0, 1 - ((Vector(p) - (Rw + Vector((-0.02, -0.12, 0.35)))).length / 0.36) ** 2) if p[1] < Rw.y - 0.0 else 0.0
    sole = 1.0 if p[2] < 0.06 else 0.0
    return min(1.0, face * 3 + palmR * 2 + sole)


off = np.zeros(len(V))
for i, (p, n) in enumerate(zip(V, N)):
    pv = Vector(p)
    q = Vector((p[0] * 7.0, p[1] * 7.0, p[2] * 1.6))
    clump = noise.noise(q) * 0.5 + noise.noise(q * 2.3) * 0.22
    strands = noise.noise(Vector((p[0] * 26, p[1] * 26, p[2] * 5))) * 0.25
    amp = 0.055 + 0.03 * max(0, n[1])  # the back is shaggier
    m = skin_mask(p)
    off[i] = (clump + strands) * amp * (1 - m) + (0.012 * noise.noise(pv * 14) * m)
tk.set_verts(fig, V + N * off[:, None])
s = fig.modifiers.new('sm', 'SMOOTH')
s.iterations = 1
s.factor = 0.4
tk.apply(fig)
tk.decimate(fig, 9000 if FAST else 30000)
tk.smooth(fig)
tk.move(fig, (0, 0, PL))
print('statue tris', tk.tri_count(fig))

# eyes: amber glass beads in the sockets
eyes = []
for s_ in (1, -1):
    e = tk.lathe('eye', [(0, -0.04), (0.025, -0.032), (0.037, -0.014), (0.04, 0.0), (0.037, 0.014), (0.025, 0.032), (0, 0.04)], n=16)
    tk.move(e, H + Vector((0.12 * s_, -0.335, 0.03 + PL)))
    eyes.append(e)
eyes = tkit.obj_join(eyes, 'eyes')
tk.smooth(eyes)


# ------------------------------------------------------------------ paint
def fur_paint(t, col, co):
    # clump tips lighter and warmer, grooves near black; sun-faded tops; white fibreglass where paint chipped;
    # green-grey algae running down from the shoulders and the feet splashed with dirt
    st = t.n('ShaderNodeMapping')
    st.inputs['Scale'].default_value = (7.0, 7.0, 1.6)
    t.l(co, st.inputs[0])
    nz = t.n('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 1.0
    nz.inputs['Detail'].default_value = 8
    nz.inputs['Roughness'].default_value = 0.62
    t.l(st.outputs[0], nz.inputs['Vector'])
    tips = t.ramp(nz.outputs['Fac'], [(0.35, (0.55, 0.5, 0.48)), (0.62, (1.25, 1.15, 1.0))])
    col = t.mix(col, tips, 1.0, 'MULTIPLY')
    nrm = t.n('ShaderNodeNewGeometry')
    sep = t.n('ShaderNodeSeparateXYZ')
    t.l(nrm.outputs['Normal'], sep.inputs[0])
    up = t.math('POWER', t.math('MAXIMUM', sep.outputs[2], 0.0), 2.0)
    col = t.mix(col, (0.3, 0.22, 0.17), t.math('MULTIPLY', up, 0.35))
    # algae streaks: vertical noise, more where it stays wet (low, and under the arms / chin)
    sm = t.n('ShaderNodeMapping')
    sm.inputs['Scale'].default_value = (9.0, 9.0, 0.35)
    t.l(co, sm.inputs[0])
    sn = t.n('ShaderNodeTexNoise')
    sn.inputs['Scale'].default_value = 1.0
    sn.inputs['Detail'].default_value = 4
    t.l(sm.outputs[0], sn.inputs['Vector'])
    streak = t.ramp(sn.outputs['Fac'], [(0.55, (0, 0, 0)), (0.72, (1, 1, 1))])
    col = t.mix(col, (0.2, 0.22, 0.14), t.math('MULTIPLY', t.bw(streak), 0.45))
    sz = t.n('ShaderNodeSeparateXYZ')
    t.l(co, sz.inputs[0])
    low = t.math('SUBTRACT', 1.0, t.math('DIVIDE', t.math('SUBTRACT', sz.outputs[2], PL), 0.6), True)
    col = t.mix(col, (0.28, 0.24, 0.18), t.math('MULTIPLY', low, t.math('MULTIPLY', t.noise(3.0, 5, 0.7, co), 1.2)))
    return col


# fur: dark brown semi-gloss paint with the scan of a painted plaster wall showing its brush marks; chips to white gelcoat
m_fur = tkit.paint_mat('statue_fur', (0.075, 0.042, 0.026), rough=0.42, ao=0.9, ao_dist=0.25, var=0.14, var_scale=1.2,
                       under='painted_plaster_wall', bump=0.9, bump_scale=7, bump_stretch=(1.0, 1.0, 0.22), chip=((0.78, 0.74, 0.66), 0.2), post=fur_paint)
m_skin = tkit.paint_mat('statue_skin', (0.06, 0.045, 0.04), rough=0.38, ao=0.8, ao_dist=0.08, var=0.08, var_scale=6,
                        under='peeling_painted_wall', bump=0.25, bump_scale=40, chip=((0.7, 0.66, 0.6), 0.12))
tkit.assign(fig, m_fur)
si = tkit.add_mat(fig, m_skin)
pol = fig.data.polygons
cs = np.zeros(len(pol) * 3)
pol.foreach_get('center', cs)
cs = cs.reshape(-1, 3)
mi = np.array([si if skin_mask((c[0], c[1], c[2] - PL)) > 0.35 else 0 for c in cs], dtype=np.int32)
pol.foreach_set('material_index', mi)
m_eye = tkit.paint_mat('statue_eye', (0.16, 0.07, 0.015), rough=0.12, ao=0.3, var=0.2, var_scale=40, bump=0)
tkit.assign(eyes, m_eye)

# ------------------------------------------------------------------ plinth: fieldstone veneer, concrete cap, a footing
pw, pd = 2.7, 2.3
core = tk.rbox('plinth', (pw, pd, PL - 0.14), (0, 0, (PL - 0.14) / 2), bevel=0.05, segs=2)
# stones: a jittered course pattern pushed out from the faces (real relief, not a flat print)
V = tk.verts(core)
cap = tk.rbox('cap', (pw + 0.16, pd + 0.16, 0.16), (0, 0, PL - 0.07), bevel=0.03, segs=3)
foot = tk.rbox('foot', (pw + 0.34, pd + 0.34, 0.14), (0, 0, 0.0), bevel=0.04, segs=2)
stones = []
rng = np.random.default_rng(7)
for face, (nx, ny) in enumerate(((0, -1), (0, 1), (1, 0), (-1, 0))):
    L = pw if ny else pd
    z = 0.1
    row = 0
    while z < PL - 0.2:
        h = rng.uniform(0.16, 0.24)
        x = -L / 2 + (0.0 if row % 2 else -0.12)
        while x < L / 2:
            w = rng.uniform(0.22, 0.42)
            xa, xb = max(-L / 2 + 0.01, x + 0.012), min(L / 2 - 0.01, x + w - 0.012)
            if xb - xa > 0.08:
                cx, cw = (xa + xb) / 2, xb - xa
                st = tk.rbox('st', (cw, rng.uniform(0.05, 0.09), h - rng.uniform(0.02, 0.05)), (0, 0, rng.uniform(-0.01, 0.01)), bevel=0.035, segs=2)
                Vs = tk.verts(st)
                Vs += rng.normal(0, 0.012, Vs.shape) * np.array([1, 0.5, 1])
                tk.set_verts(st, Vs)
                tk.rotate(st, rng.uniform(-6, 6), 'Y')
                Vs = tk.verts(st)
                tk.set_verts(st, Vs)
                if ny:
                    tk.move(st, (cx * -ny, ny * (pd / 2 + 0.005), z + h / 2))
                else:
                    tk.rotate(st, 90, 'Z')
                    tk.move(st, (nx * (pw / 2 + 0.005), cx * nx, z + h / 2))
                stones.append(st)
            x += w
        z += h
        row += 1
stones = tkit.obj_join(stones, 'stones')
plinth = tkit.obj_join([core, cap, foot, stones], 'plinth')
m_mortar = tkit.photo_mat('mortar', 'chipped_concrete', scale=1.2, tint=(0.92, 0.9, 0.86), ao=0.9, ao_dist=0.08, dirt=((0.22, 0.2, 0.15), 0.5, 0.5))
m_stone = tkit.photo_mat('fieldstone', 'stacked_stone_wall', scale=1.4, tint=(0.95, 0.95, 0.93), sat=0.55, ao=0.7, ao_dist=0.06, var=0.25, var_scale=3,
                         dirt=((0.2, 0.22, 0.14), 0.45, 0.45))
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
plaque = tk.rbox('plaque', (PW, 0.03, PH), (0, 0, 0), bevel=0.012, segs=3)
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
        b = tk.lathe('bolt', [(0, -0.004), (0.016, -0.004), (0.016, 0.0), (0.012, 0.008), (0, 0.01)], n=10, axis='Y')
        tk.rotate(b, 180, 'Z')
        tk.move(b, (bx, -(pd / 2 + 0.07 + 0.031), bz))
        bolts.append(b)
plaque = tkit.obj_join([plaque] + bolts, 'plaque')

# ------------------------------------------------------------------ bake and export
S = 512 if FAST else 2048
tkit.bake(fig, S, 8 if FAST else 24, others_visible=True)
tkit.bake(plinth, 512 if FAST else 2048, 8 if FAST else 16, others_visible=True)
tkit.bake(plaque, 512 if FAST else 1024, 8 if FAST else 16)
tkit.bake(eyes, 128, 4)
print('tris', tkit.tris([fig, plinth, plaque, eyes]))
tkit.export([fig, plinth, plaque, eyes], 'bigfoot_statue.glb')
tkit.preview(os.path.join(tkit.BUILD, 'statue_front.png'), cam=((3.2, -9.0, 3.4), (0, 0, 3.2)), lens=35, samples=16)
tkit.preview(os.path.join(tkit.BUILD, 'statue_face.png'), cam=((0.6, -2.4, 5.6), (0, -0.4, 5.5)), lens=50, samples=16)
tkit.preview(os.path.join(tkit.BUILD, 'statue_plaque.png'), cam=((0.3, -3.2, 0.9), (0, -1.2, 0.62)), lens=50, samples=16)
