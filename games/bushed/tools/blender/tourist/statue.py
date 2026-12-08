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
from mathutils.bvhtree import BVHTree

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
      E(H + Vector((0.14, -0.28, 0.13)), (0.17, 0.11, 0.075), (0, 0, -14)), E(H + Vector((-0.14, -0.28, 0.13)), (0.17, 0.11, 0.075), (0, 0, 14)),
      E(H + Vector((0, -0.31, 0.1)), (0.07, 0.1, 0.06)),
      E(H + Vector((0.2, -0.24, -0.05)), (0.13, 0.12, 0.12)), E(H + Vector((-0.2, -0.24, -0.05)), (0.13, 0.12, 0.12)),
      E(H + Vector((0, -0.39, 0.02)), (0.06, 0.07, 0.08)), E(H + Vector((0, -0.45, -0.06)), (0.12, 0.07, 0.06)),
      E(H + Vector((0.075, -0.44, -0.075)), (0.055, 0.05, 0.045)), E(H + Vector((-0.075, -0.44, -0.075)), (0.055, 0.05, 0.045)),
      E(H + Vector((0, -0.31, -0.15)), (0.24, 0.17, 0.13)),
      E(H + Vector((0, -0.43, -0.165)), (0.17, 0.06, 0.042)), E(H + Vector((0, -0.41, -0.245)), (0.15, 0.06, 0.04)),
      E(H + Vector((0, -0.22, -0.27)), (0.27, 0.22, 0.12)), E(H + Vector((0, -0.35, -0.3)), (0.12, 0.08, 0.06)),
      E(H + Vector((0.35, 0.06, 0.0)), (0.05, 0.08, 0.1)), E(H + Vector((-0.35, 0.06, 0.0)), (0.05, 0.08, 0.1))]
for s in (1, -1):
    B += [E(H + Vector((0.12 * s, -0.34, 0.03)), (0.062, 0.062, 0.046), None, True),
          C(H + Vector((0.1 * s, -0.465, -0.2)), H + Vector((0.165 * s, -0.43, -0.17)), 0.016, True),
          E(H + Vector((0.05 * s, -0.5, -0.085)), (0.026, 0.03, 0.022), None, True)]
B += [C(H + Vector((-0.11, -0.475, -0.203)), H + Vector((0.11, -0.475, -0.203)), 0.02, True),
      C(H + Vector((0, -0.5, -0.1)), H + Vector((0, -0.49, -0.15)), 0.011, True)]
# legs: short and heavy, knees never straight; big flat feet with toes
for s in (1, -1):
    hip, kn, an = Vector((0.36 * s, 0.06, 2.18)), Vector((0.42 * s, -0.12, 1.28)), Vector((0.4 * s, 0.04, 0.26))
    B += [C(hip, kn, 0.3), E((hip + kn) / 2 + Vector((0, 0.05, 0)), (0.3, 0.32, 0.42)), C(kn, an, 0.2),
          E(kn + Vector((0, 0.12, -0.3)), (0.22, 0.2, 0.3)), E(kn + Vector((0, -0.06, 0)), (0.17, 0.14, 0.15)),
          E((0.42 * s, -0.22, 0.15), (0.27, 0.56, 0.15)), E((0.41 * s, 0.16, 0.16), (0.21, 0.2, 0.16))]
    for i in range(5):  # big toes, the inner one biggest
        tx = 0.42 * s + (i - 2) * 0.1 * s * -1
        B += [E((tx, -0.76 + abs(i - 0.8) * 0.035, 0.08), (0.06 + 0.012 * (i == 0), 0.1, 0.075))]
# arms: the right (-X) raised in a big friendly wave, the left hanging to the knee
Rs, Re, Rw = Vector((-0.8, -0.02, 3.86)), Vector((-1.32, -0.18, 4.22)), Vector((-1.42, -0.26, 4.95))
Ls, Le, Lw = Vector((0.8, 0.0, 3.8)), Vector((1.0, -0.02, 2.95)), Vector((1.0, -0.16, 2.05))
B += [C(Rs, Re, 0.25), E((Rs + Re) / 2, (0.28, 0.25, 0.25), (0, -35, 0)), C(Re, Rw, 0.2), E(Re + (Rw - Re) * 0.3, (0.22, 0.22, 0.26), (0, -10, 0)),
      C(Ls, Le, 0.25), E((Ls + Le) / 2, (0.27, 0.27, 0.3)), C(Le, Lw, 0.2), E(Le + (Lw - Le) * 0.3, (0.22, 0.24, 0.26))]
# right hand: palm forward, fingers up and spread, thumb in
P = Rw + Vector((-0.02, -0.03, 0.32))
B += [E(P, (0.28, 0.1, 0.3))]
for i in range(4):
    x = P.x - 0.2 + i * 0.133
    a = P + Vector((x - P.x, 0, 0.26))
    B += [C(a, a + Vector(((i - 1.5) * 0.055, -0.03, 0.27 - abs(i - 1.5) * 0.035)), 0.06)]
B += [C(P + Vector((0.21, -0.02, -0.07)), P + Vector((0.37, -0.1, 0.13)), 0.066)]
# left hand: hanging, fingers curled
P = Lw + Vector((0.0, -0.05, -0.32))
B += [E(P, (0.12, 0.25, 0.31))]
for i in range(4):
    a = P + Vector((0, -0.19 + i * 0.12, -0.24))
    B += [C(a, a + Vector((-0.04, -0.08, -0.21)), 0.06), C(a + Vector((-0.04, -0.08, -0.21)), a + Vector((-0.1, -0.16, -0.16)), 0.054)]
B += [C(P + Vector((-0.08, -0.2, 0.06)), P + Vector((-0.13, -0.32, -0.16)), 0.066)]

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


def fur_locks(ob, seed=3):
    """pointed, flattened locks of fur combed downhill, their roots sunk in the body, their tips lifted, so the remesh
    fuses them into carved clumps with real grooves between (the way a fibreglass sculptor cuts the foam)"""
    rng = np.random.default_rng(seed)
    me = ob.data
    n = len(me.polygons)
    Cc = np.zeros(n * 3)
    me.polygons.foreach_get('center', Cc)
    Cc = Cc.reshape(-1, 3)
    Nn = np.zeros(n * 3)
    me.polygons.foreach_get('normal', Nn)
    Nn = Nn.reshape(-1, 3)
    Ar = np.zeros(n)
    me.polygons.foreach_get('area', Ar)
    m = np.array([skin_mask(c) for c in Cc])
    fd = np.linalg.norm(Cc - np.array(face_c), axis=1)
    w = Ar * (m < 0.02) * (Cc[:, 2] > 0.3) * (fd > 0.56)  # the brow and the face stay clear of hanging locks
    count = int(min(1600 if FAST else 5200, w.sum() / 0.0105))
    idx = rng.choice(n, count, p=w / w.sum())
    P, N = Cc[idx], Nn[idx]
    g = np.array([0.0, 0.0, -1.0])
    T = g - N * (N @ g)[:, None]
    tl = np.linalg.norm(T, axis=1)
    rad = np.stack([P[:, 0], P[:, 1], np.zeros(count)], 1)
    rad = rad - N * np.sum(rad * N, 1)[:, None]
    rl = np.linalg.norm(rad, axis=1) + 1e-6
    T = np.where((tl < 0.3)[:, None], rad / rl[:, None], T / np.maximum(tl, 1e-6)[:, None])
    ang = rng.normal(0, 0.3, count)
    Bn = np.cross(N, T)
    T = T * np.cos(ang)[:, None] + Bn * np.sin(ang)[:, None]
    Bn = np.cross(N, T)
    L = rng.uniform(0.24, 0.4, count) * np.where(P[:, 2] > 3.9, 0.75, 1.0)
    W = L * rng.uniform(0.13, 0.17, count)
    st = [(-0.25, -0.8, 0.85), (0.0, 0.0, 1.0), (0.35, 0.32, 0.92), (0.7, 0.46, 0.72), (1.0, 0.5, 0.46)]
    ring = 6
    ca, sa = np.cos(np.linspace(0, 2 * np.pi, ring, endpoint=False)), np.sin(np.linspace(0, 2 * np.pi, ring, endpoint=False))
    Vs = []
    for (sv, lift, rf) in st:
        c = P + T * (sv * L)[:, None] + N * (lift * W)[:, None]
        for a in range(ring):
            Vs.append(c + Bn * (ca[a] * W * rf)[:, None] + N * (sa[a] * W * rf * 0.58)[:, None])
    Vl = np.stack(Vs, 1)
    per = len(st) * ring
    F0 = []
    for k in range(len(st) - 1):
        for a in range(ring):
            F0.append([k * ring + a, k * ring + (a + 1) % ring, (k + 1) * ring + (a + 1) % ring, (k + 1) * ring + a])
    F0.append(list(range(ring))[::-1])
    F0.append([(len(st) - 1) * ring + a for a in range(ring)])
    F = []
    for i in range(count):
        F += [[v + i * per for v in f] for f in F0]
    lk = tk.from_pydata('locks', Vl.reshape(-1, 3), F)
    print('fur locks', count)
    return lk


locks = fur_locks(fig)
fig = tkit.obj_join([fig, locks], 'statue')
tkit.remesh(fig, 0.04 if FAST else 0.016, smooth_iter=1)
print('fur remesh', tk.tri_count(fig))
V, N = tk.verts(fig), tk.vnormals(fig)
off = np.zeros(len(V))
for i, (p, n) in enumerate(zip(V, N)):
    pv = Vector(p)
    q = Vector((p[0] * 7.0, p[1] * 7.0, p[2] * 1.6))
    clump = noise.noise(q) * 0.5 + noise.noise(q * 2.3) * 0.22
    strands = noise.noise(Vector((p[0] * 26, p[1] * 26, p[2] * 5))) * 0.25
    amp = 0.012 + 0.006 * max(0, n[1])  # the locks carry the form now: this is the knife texture
    m = skin_mask(p)
    off[i] = (clump + strands) * amp * (1 - m) + (0.012 * noise.noise(pv * 14) * m)
tk.set_verts(fig, V + N * off[:, None])
s = fig.modifiers.new('sm', 'SMOOTH')
s.iterations = 1
s.factor = 0.4
tk.apply(fig)
# the face, cut crisp after the remesh so it reads from the road: a heavy brow, a broad flat nose with flared
# nostrils, full lips in a grin (the teeth go with the eyes: white enamel)
tree = BVHTree.FromPolygons([v.co.copy() for v in fig.data.vertices], [p_.vertices[:] for p_ in fig.data.polygons])


def surf(x, z):
    h_ = tree.ray_cast(Vector((x, -6.0, z)), Vector((0, 1, 0)))
    return h_[0].y if h_[0] is not None else H.y - 0.45


face = []
zb = H.z + 0.1
brow = [(x, surf(x, zb + 0.03 * (1 - (x / 0.24) ** 2)) + 0.012, zb + 0.03 * (1 - (x / 0.24) ** 2)) for x in np.linspace(-0.24, 0.24, 13)]
face.append(tk.tube('brow', brow, [0.03, 0.04, 0.046, 0.044, 0.036, 0.026, 0.024, 0.026, 0.036, 0.044, 0.046, 0.04, 0.03], n=10, squash=0.75))
zn = H.z - 0.07
yn = surf(0, zn)
face.append(sculpt([E((0, yn + 0.01, zn + 0.08), (0.045, 0.045, 0.07)), E((0, yn - 0.035, zn - 0.005), (0.1, 0.065, 0.055)),
                    E((0.075, yn - 0.015, zn - 0.02), (0.048, 0.048, 0.042)), E((-0.075, yn - 0.015, zn - 0.02), (0.048, 0.048, 0.042)),
                    E((0.045, yn - 0.085, zn - 0.04), (0.026, 0.03, 0.02), None, True), E((-0.045, yn - 0.085, zn - 0.04), (0.026, 0.03, 0.02), None, True)], 0.012))
zm = H.z - 0.2


def lip(dz, r, x0):
    pts = []
    for x in np.linspace(-x0, x0, 11):
        z = zm + 0.04 * (x / 0.15) ** 2 + dz
        pts.append((x, surf(x, z) - 0.006, z))
    return tk.tube('lip', pts, [r * (0.45 + 0.55 * math.sin(math.pi * k_ / 10)) for k_ in range(11)], n=10, squash=0.6)


face += [lip(0.034, 0.03, 0.16), lip(-0.036, 0.032, 0.14)]
teeth = []
for k_ in range(8):
    x = -0.09 + k_ * 0.0257
    z = zm + 0.04 * (x / 0.15) ** 2
    t_ = tk.rbox('tooth', (0.022, 0.03, 0.04), (x, surf(x, z) - 0.004, z), bevel=0.006, segs=2)
    teeth.append(t_)
fig = tkit.obj_join([fig] + face, 'statue')
tk.decimate(fig, 12000 if FAST else 76000)
# toes: the remesh fused the metaball toes into a slab, so five sculpted toes per foot go on after it, the big toe
# inside, each one splayed a little, the clefts between them left open
toes = []
for s in (1, -1):
    for k_, (xo, ty, r) in enumerate([(0.25, -0.95, 0.078), (0.355, -0.94, 0.064), (0.455, -0.92, 0.06), (0.55, -0.89, 0.056), (0.635, -0.85, 0.052)]):
        sp_ = (k_ - 1.5) * 0.018 * s
        toes.append(tk.tube('toe', [(s * xo - sp_ * 6, ty + 0.34, 0.2), (s * xo - sp_ * 2, ty + 0.13, r * 1.35), (s * xo, ty, r * 1.1)],
                            [r * 1.2, r, r * 0.88], n=10))
fig = tkit.obj_join([fig] + toes, 'statue')
tk.smooth(fig)
tk.move(fig, (0, 0, PL))
print('statue tris', tk.tri_count(fig))

# eyes: amber glass beads in the sockets
eyes = []
for s_ in (1, -1):
    e = tk.lathe('eye', [(0, -0.04), (0.025, -0.032), (0.037, -0.014), (0.04, 0.0), (0.037, 0.014), (0.025, 0.032), (0, 0.04)], n=16)
    tk.move(e, H + Vector((0.12 * s_, -0.345, 0.03 + PL)))
    eyes.append(e)
eyes = tkit.obj_join(eyes + [tk.move(t_, (0, 0, PL)) or t_ for t_ in teeth], 'eyes')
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
    col = t.mix(col, (0.3, 0.2, 0.16), t.math('MULTIPLY', up, 0.5))
    col = t.mix(col, (0.2, 0.13, 0.1), 0.1)  # forty summers of sun
    geo = t.n('ShaderNodeNewGeometry')
    ridge = t.bw(t.ramp(geo.outputs['Pointiness'], [(0.5, (0, 0, 0)), (0.565, (1, 1, 1))]))
    groove = t.bw(t.ramp(geo.outputs['Pointiness'], [(0.43, (1, 1, 1)), (0.49, (0, 0, 0))]))
    col = t.mix(col, (0.24, 0.15, 0.1), t.math('MULTIPLY', ridge, 0.55))
    col = t.mix(col, (0.025, 0.016, 0.012), t.math('MULTIPLY', groove, 0.5))
    chips = t.bw(t.ramp(t.noise(9.0, 6, 0.7, co), [(0.64, (0, 0, 0)), (0.66, (1, 1, 1))]))
    col = t.mix(col, (0.8, 0.77, 0.7), t.math('MULTIPLY', ridge, chips))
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
    col = t.mix(col, (0.17, 0.13, 0.09), t.math('MULTIPLY', low, t.math('MULTIPLY', t.noise(3.0, 5, 0.7, co), 0.6)))  # road dust, not paint
    return col


# fur: dark brown semi-gloss paint with the scan of a painted plaster wall showing its brush marks; chips to white gelcoat
m_fur = tkit.paint_mat('statue_fur', (0.075, 0.042, 0.026), rough=0.42, ao=0.9, ao_dist=0.25, var=0.14, var_scale=1.2,
                       under='painted_plaster_wall', bump=0.5, bump_scale=7, bump_stretch=(1.0, 1.0, 0.22), chip=((0.78, 0.74, 0.66), 0.22), post=fur_paint)
m_skin = tkit.paint_mat('statue_skin', (0.085, 0.06, 0.05), rough=0.45, ao=0.9, ao_dist=0.06, var=0.1, var_scale=6,
                        under='peeling_painted_wall', bump=0.25, bump_scale=40, chip=((0.7, 0.66, 0.6), 0.2))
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
m_teeth = tkit.paint_mat('statue_teeth', (0.72, 0.68, 0.58), rough=0.35, ao=0.8, ao_dist=0.02, var=0.1, bump=0.1, chip=((0.3, 0.25, 0.2), 0.15))
ti_ = tkit.add_mat(eyes, m_teeth)
for p_ in eyes.data.polygons:
    if abs(p_.center.z - (zm + PL)) < 0.05 and abs(p_.center.x) < 0.12:
        p_.material_index = ti_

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

# ------------------------------------------------------------------ roadside furniture (each at its own origin, front -Y)
def lin(h):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


FONT = os.path.expanduser('~/.cache/bushed-print/fonts/BarlowCondensed-Bold.ttf')
STEN = os.path.expanduser('~/.cache/bushed-print/fonts/AlfaSlabOne-Regular.ttf')


def words(s_, size, at, mat, font=FONT, depth=0.003, yaw=0.0):
    o = tkit.text_mesh('w', s_, size, font=font, depth=depth, res=3)
    tkit.to_plane(o, 'XZ', (0, 0, 0), yaw)
    tk.move(o, at)
    tkit.assign(o, mat)
    return o


m_yel = tkit.paint_mat('viewer_paint', lin('#c99a1e'), rough=0.42, metal=0.15, ao=0.7, ao_dist=0.05, var=0.1, under='rusty_metal_02', bump=0.3,
                       chip=((0.22, 0.2, 0.18), 0.4))
m_blk = tkit.paint_mat('viewer_black', (0.015, 0.015, 0.015), rough=0.55, ao=0.6, ao_dist=0.03, var=0.08, bump=0.3, bump_scale=300)
m_cream = tkit.paint_mat('viewer_cream', lin('#efe6cf'), rough=0.5, ao=0.4, var=0.05, bump=0.1)
m_lens = tkit.glass_mat('glass_viewer', tint=(0.5, 0.6, 0.65), rough=0.02)
vp = [tk.lathe('vb', [(0, 0), (0.2, 0), (0.2, 0.022), (0.17, 0.036), (0.075, 0.07), (0.064, 0.095), (0, 0.095)], n=28)]
for a in range(4):
    b = tk.lathe('bolt', [(0, 0.03), (0.017, 0.03), (0.017, 0.04), (0.011, 0.048), (0, 0.05)], n=8)
    tk.move(b, (0.15 * math.cos(a * math.pi / 2 + 0.78), 0.15 * math.sin(a * math.pi / 2 + 0.78), -0.012))
    vp.append(b)
vp.append(tk.cyl('post', 0.055, 0.09, 1.04, n=22, bevel=0.004, segs=1))
vp.append(tk.lathe('collar', [(0, 1.0), (0.08, 1.0), (0.085, 1.03), (0.08, 1.06), (0, 1.06)], n=24))
vp.append(tk.rbox('coin', (0.22, 0.17, 0.25), (0, 0, 1.18), bevel=0.025, segs=3))
vp.append(tk.rbox('head', (0.5, 0.32, 0.25), (0, 0, 1.43), bevel=0.09, segs=5))
vp.append(tk.rbox('yoke', (0.1, 0.12, 0.1), (0, 0, 1.3), bevel=0.02, segs=2))
for o in vp:
    tkit.assign(o, m_yel)
for sx in (-1, 1):
    bar = tk.cyl('barrel', 0.075, -0.25, -0.12, n=24, at=(sx * 0.11, 1.43), axis='Y', bevel=0.008, segs=2)
    tkit.assign(bar, m_yel)
    hood = tk.cyl('hood', 0.082, -0.27, -0.24, n=24, at=(sx * 0.11, 1.43), axis='Y', bevel=0.005, segs=1)
    tkit.assign(hood, m_blk)
    lens = tk.cyl('lens', 0.064, -0.262, -0.255, n=24, at=(sx * 0.11, 1.43), axis='Y', bevel=0.0, segs=0)
    tkit.assign(lens, m_lens)
    eye = tk.cyl('eyep', 0.03, 0.14, 0.2, n=16, at=(sx * 0.045, 1.46), axis='Y', bevel=0.006, segs=2)
    tkit.assign(eye, m_blk)
    grip = tk.tube('grip', [(sx * 0.24, 0.0, 1.42), (sx * 0.33, 0.0, 1.42), (sx * 0.33, 0.12, 1.42)], 0.018, n=10)
    tkit.assign(grip, m_blk)
    vp += [bar, hood, lens, eye, grip]
vis = tk.rbox('visor', (0.26, 0.09, 0.014), (0, 0.19, 1.505), bevel=0.006, segs=2)
tkit.assign(vis, m_blk)
slot = tk.rbox('slot', (0.008, 0.01, 0.05), (0, 0.086, 1.22), bevel=0.002, segs=1)
tkit.assign(slot, m_blk)
ret = tk.rbox('ret', (0.06, 0.02, 0.035), (0, 0.088, 1.11), bevel=0.006, segs=2)
tkit.assign(ret, m_blk)
vp += [vis, slot, ret, words('25¢  ·  2 MIN', 0.03, (0.0, 0.087, 1.275), m_cream, yaw=180)]
viewer = tkit.obj_join(vp, 'viewer')
tk.smooth(viewer, 40)

# the donation box on a cedar post: red paint, a padlock, a slot, a hopeful sign
m_red = tkit.paint_mat('dons_red', lin('#8e2a20'), rough=0.6, ao=0.7, ao_dist=0.04, var=0.1, under='weathered_brown_planks', bump=0.4, chip=((0.45, 0.36, 0.28), 0.3))
m_cedar = tkit.photo_mat('dons_cedar', 'weathered_brown_planks', 0.5, tint=(0.85, 0.75, 0.62), ao=0.7, ao_dist=0.05)
m_steel = tkit.paint_mat('dons_steel', (0.4, 0.4, 0.4), rough=0.35, metal=1.0, ao=0.4, var=0.15, under='rusty_metal_02', bump=0.2)
dp = [tk.rbox('post', (0.09, 0.09, 1.02), (0, 0, 0.51), bevel=0.008, segs=2)]
tkit.assign(dp[0], m_cedar)
bx = tk.rbox('box', (0.34, 0.24, 0.3), (0, 0, 1.17), bevel=0.012, segs=2)
lid = tk.slab('lid', [(-0.14, 0.0), (0.14, 0.0), (0.14, 0.04), (-0.14, 0.09)], 0.4, plane='YZ', at=0.0, bevel=0.01, segs=2)
tk.move(lid, (0, 0, 1.32))
for o in (bx, lid):
    tkit.assign(o, m_red)
dp += [bx, lid]
sl = tk.rbox('slot', (0.12, 0.012, 0.012), (0, 0.0, 1.39), bevel=0.003, segs=1)
tkit.assign(sl, m_blk)
hasp = tk.rbox('hasp', (0.04, 0.008, 0.07), (0, -0.124, 1.3), bevel=0.003, segs=1)
lock_ = tk.rbox('lock', (0.045, 0.02, 0.04), (0, -0.135, 1.25), bevel=0.006, segs=2)
shk = tk.tube('shackle', [(-0.013, -0.135, 1.268), (-0.013, -0.135, 1.29), (0.0, -0.135, 1.3), (0.013, -0.135, 1.29), (0.013, -0.135, 1.268)], 0.004, n=6)
for o in (hasp, lock_, shk):
    tkit.assign(o, m_steel)
dp += [sl, hasp, lock_, shk]
dp.append(words('DONS · DONATIONS', 0.05, (0, -0.122, 1.2), m_cream, font=STEN))
dp.append(words('pour repeindre le Sasquatch', 0.024, (0, -0.122, 1.15), m_cream))
dp.append(words('to repaint the Sasquatch · merci!', 0.024, (0, -0.122, 1.12), m_cream))
donation = tkit.obj_join(dp, 'donation')
tk.smooth(donation, 40)

# a photo spot: a concrete pad with a pair of yellow Sasquatch footprints and a stencil
m_pad = tkit.photo_mat('pad_concrete', 'chipped_concrete', scale=1.0, tint=(0.95, 0.94, 0.9), ao=0.6, ao_dist=0.05, dirt=((0.25, 0.25, 0.2), 0.3, 0.1))
m_ylw = tkit.paint_mat('spot_yellow', lin('#e3b51c'), rough=0.6, ao=0.4, var=0.15, var_scale=30, under='chipped_concrete', bump=0.3,
                       chip=((0.6, 0.6, 0.57), 0.45))
sp = [tk.rbox('pad', (0.95, 0.75, 0.07), (0, 0, 0.0), bevel=0.02, segs=2)]
tkit.assign(sp[0], m_pad)
for sx in (-1, 1):
    sole = [(sx * 0.13 + (0.075 if math.sin(a) > 0 else 0.058) * math.cos(a), -0.06 + 0.17 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    sole = [(x, y) for x, y in sole]
    so = tk.slab('sole', sole, 0.004, plane='XY', at=0.036, bevel=0.0015, segs=1)
    tkit.assign(so, m_ylw)
    sp.append(so)
    for i in range(5):
        tx = sx * 0.13 + sx * (i - 2) * -0.03
        toe = tk.slab('toe', tk.circle_pts(0.016 + 0.006 * (i == 0), 12, (tx, 0.14 - abs(i - 0.6) * 0.012)), 0.004, plane='XY', at=0.036, bevel=0.0015, segs=1)
        tkit.assign(toe, m_ylw)
        sp.append(toe)
st_ = tkit.text_mesh('w', 'PHOTO ICI · HERE', 0.06, font=STEN, depth=0.004, res=3)
tk.move(st_, (0, -0.29, 0.034))
tkit.assign(st_, m_ylw)
sp.append(st_)
spot = tkit.obj_join(sp, 'photo_spot')

# ------------------------------------------------------------------ bake and export
S = 512 if FAST else 2048
tkit.bake(fig, S, 8 if FAST else 24, others_visible=True)
tkit.bake(plinth, 512 if FAST else 2048, 8 if FAST else 16, others_visible=True)
tkit.bake(plaque, 512 if FAST else 1024, 8 if FAST else 16)
tkit.bake(eyes, 256, 6)
for o_ in (viewer, donation, spot):
    tkit.bake(o_, 512 if FAST else 1024, 8 if FAST else 16)
print('tris', tkit.tris([fig, plinth, plaque, eyes, viewer, donation, spot]))
tkit.export([fig, plinth, plaque, eyes, viewer, donation, spot], 'bigfoot_statue.glb')
viewer.location = (2.0, -1.7, 0)
viewer.rotation_euler = (0, 0, math.radians(200))
donation.location = (-1.85, -1.45, 0)
spot.location = (0.0, -3.2, 0)
tkit.preview(os.path.join(tkit.BUILD, 'statue_front.png'), cam=((3.2, -9.0, 3.4), (0, 0, 3.2)), lens=35, samples=16)
tkit.preview(os.path.join(tkit.BUILD, 'statue_face.png'), cam=((0.6, -2.4, 5.6), (0, -0.4, 5.5)), lens=50, samples=16)
tkit.preview(os.path.join(tkit.BUILD, 'statue_plaque.png'), cam=((1.9, -4.4, 1.4), (0.2, -1.3, 0.8)), lens=35, samples=16)
tkit.preview(os.path.join(tkit.BUILD, 'statue_fur.png'), cam=((2.2, -3.4, 4.4), (0.2, -0.3, 3.6)), lens=50, samples=16)
