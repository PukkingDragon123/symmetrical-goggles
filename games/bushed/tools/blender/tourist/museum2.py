"""BUSHED r10-tourist round 2: the cryptid museum filled wall to wall (blender -b -P tools/blender/tourist/museum2.py [-- --fast]).

Every object is built at its own origin (standing on z = 0 = the annex floor, its front toward -Y, wall pieces with
their back on y = 0) and placed by src/places/tourist/museum.ts. Output: public/assets/models/tourist/museum2.glb.
  m2_pedestal_c/_v/_k   moulded square pedestals (plinth block, torus and cavetto, a painted shaft, an ogee cap) that
                        replace the plain box plinths: the Grosnez Cast's, vitrine D's, the carving's
  m2_skeleton           a 2.35 m Sasquatch skeleton, plaster cast after the 1931 dig, on a dark plinth with an iron stay
  m2_diorama            a hodag diorama: a pine cabinet, a glass box, mossy ground, rocks, a fallen log, plastic ferns,
  m2_diorama_back       a curved backdrop (Poly Haven misty_pines, CC0) and
  m2_hodag              the game's own hodag (public/assets/models/creatures/cryptids/hodag.glb) posed as a juvenile mount
  m2_diorama_glass      its glass
  m2_tv, m2_tv_screen   a wood-cabinet CRT on a steel AV cart, rabbit ears, a VCR blinking 12:00, three taped VHS
                        cassettes; the screen (UVs 0..1) plays museum.ts's looping "sighting footage"
  m2_map, m2_map_print  the 1939 Parc national des Laurentides map (public domain) on a board, push-pins, red yarn to
                        eight handwritten sighting cards
  m2_trapper            the trapper's wall: a peg rail, a beaver pelt laced in a willow hoop, a fur hat, a powder
                        horn on its thong, leather mitts, a bucksaw on two nails
  m2_skull, m2_vials, m2_camera, m2_reels, m2_jars     small things for the cases
  m2_labels             printed cards from m2_notes.jpg (sighting cards, VHS labels, the map's header, brass plates)
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tk  # noqa: E402
import tkit  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts'))
import pxgeo  # noqa: E402  (r11-toys)

FAST = '--fast' in sys.argv
SMP = 4 if FAST else 12
B = tkit.BUILD
K = 1 / 0.574
tkit.reset()
out = []


def MB(elems, res, name):
    """metaballs: ('E', centre, half-axes[, neg]) and ('C', a, b, r[, neg])"""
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
            el.use_negative = len(e) > 4 and e[4]
    ob = bpy.data.objects.new(name, mb)
    tk.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    return tk.link(bpy.data.objects.new(name, me))


def orient(o, at, d, up_ref=None):
    """turn a mesh built along +Z to run along d, then move it to at"""
    q = Vector((0, 0, 1)).rotation_difference(Vector(d).normalized())
    tk.transform(o, Matrix.Translation(Vector(at)) @ q.to_matrix().to_4x4())
    return o


def quad(name, c, r, u, w, h, mat, uv=(0, 0, 1, 1)):
    """a printed card: centre c, right r, up u (normal = r x u), size w x h, UV rect (u0, v0, u1, v1)"""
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
    """UV rect of an m2_notes.jpg cell (8 x 8 grid, row 0 at the top)"""
    return (i / 8, 1 - (j + h) / 8, (i + w) / 8, 1 - j / 8)


def done(o, size=1024, tris=None):
    if tris:
        tk.decimate(o, tris)
    tkit.bake(o, size if not FAST else min(size, 512), SMP)
    out.append(o)
    return o


# ------------------------------------------------------------------ materials
bone = tkit.paint_mat('m2_bone', (0.6, 0.52, 0.38), rough=0.78, ao=1.0, ao_dist=0.05, var=0.14, var_scale=9, under='clay_plaster', bump=0.45, bump_scale=70,
                      chip=((0.82, 0.8, 0.74), 0.05))
wood_dark = tkit.photo_mat('m2_wood_dark', 'wood_cabinet_worn_long', 0.8, tint=(0.5, 0.37, 0.28), ao=0.7, ao_dist=0.05)
oak = tkit.photo_mat('m2_oak', 'stained_pine', 0.6, tint=(0.85, 0.68, 0.5), ao=0.6, ao_dist=0.04)
cream = tkit.paint_mat('m2_cream', (0.7, 0.64, 0.5), rough=0.62, ao=0.8, ao_dist=0.06, var=0.05, under='painted_plaster_wall', bump=0.25)
iron = tkit.paint_mat('m2_iron', (0.025, 0.025, 0.025), rough=0.5, metal=0.6, ao=0.6, ao_dist=0.04, var=0.12, under='rusty_metal_02', bump=0.2)
brass = tkit.photo_mat('m2_brass', 'metal_plate', 0.5, tint=(0.95, 0.7, 0.35), sat=0.2, metal=1.0, ao=0.5, ao_dist=0.02, rough_k=0.6)
fur = tkit.photo_mat('m2_fur', 'faux_fur_geometric', 0.25, tint=(0.5, 0.32, 0.18), sat=0.6, ao=0.85, ao_dist=0.03)
leather = tkit.photo_mat('m2_leather', 'fabric_leather_01', 0.4, tint=(0.62, 0.42, 0.26), ao=0.7, ao_dist=0.02)
bark = tkit.photo_mat('m2_bark', 'bark_willow', 0.4, ao=0.8, ao_dist=0.03)
ground = tkit.photo_mat('m2_ground', 'forrest_ground_01', 0.5, ao=0.9, ao_dist=0.05)
rock = tkit.photo_mat('m2_rock', 'rock_face', 0.6, tint=(0.85, 0.85, 0.82), ao=0.85, ao_dist=0.05)
fern = tkit.paint_mat('m2_fern', (0.035, 0.09, 0.02), rough=0.55, ao=0.8, ao_dist=0.03, var=0.25, var_scale=20, bump=0.2)
moss = tkit.paint_mat('m2_moss', (0.06, 0.12, 0.025), rough=0.9, ao=0.9, ao_dist=0.03, var=0.3, var_scale=30, bump=1.2, bump_scale=400)
black = tkit.paint_mat('m2_black', (0.012, 0.012, 0.012), rough=0.38, ao=0.6, ao_dist=0.03, var=0.05, bump=0.1)
silver = tkit.paint_mat('m2_silver', (0.6, 0.6, 0.6), rough=0.3, metal=1.0, ao=0.4, var=0.05, bump=0.0)
red = tkit.paint_mat('m2_red', (0.55, 0.02, 0.015), rough=0.5, ao=0.4, var=0.05, bump=0.0)
yarn = tkit.paint_mat('m2_yarn', (0.45, 0.02, 0.02), rough=0.9, ao=0.3, var=0.1, bump=0.5, bump_scale=900)
horn = tkit.paint_mat('m2_horn', (0.5, 0.4, 0.24), rough=0.35, ao=0.6, var=0.3, var_scale=14, bump=0.2)
tvwood = tkit.photo_mat('m2_tvwood', 'wood_cabinet_worn_long', 0.45, tint=(0.62, 0.42, 0.26), ao=0.6, ao_dist=0.03)
tvscreen = bpy.data.materials.new('tv_screen')
tvscreen['nobake'] = 1
tvscreen.use_nodes = True
tvscreen.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.02, 0.025, 0.03, 1)
GLASS = tkit.glass_mat('glass_m2')
NOTES = tkit.image_mat('m2_notes', os.path.join(B, 'm2_notes.jpg'), 0.85)
MAPM = tkit.image_mat('m2_map', os.path.join(B, 'map_laurentides.jpg'), 0.88)
BACK = tkit.image_mat('m2_back', os.path.join(B, 'diorama_back.jpg'), 0.95)
labels = []
LAB = {'skeleton': [], 'diorama': [], 'tv': [], 'map': []}


# ------------------------------------------------------------------ moulded pedestals
def pedestal(name, w, h, dark=False):
    hw = (w + 0.03) / 2 + 0.014  # wraps the old box plinth and its cap
    R = math.sqrt(2)
    prof = [(0, 0), (hw + 0.075, 0), (hw + 0.075, 0.07), (hw + 0.06, 0.08), (hw + 0.064, 0.095), (hw + 0.058, 0.108), (hw + 0.04, 0.112),
            (hw + 0.022, 0.13), (hw + 0.012, 0.15), (hw, 0.16),
            (hw, h - 0.15), (hw + 0.012, h - 0.14), (hw + 0.016, h - 0.125), (hw + 0.012, h - 0.11), (hw + 0.03, h - 0.085),
            (hw + 0.05, h - 0.055), (hw + 0.058, h - 0.04), (hw + 0.066, h - 0.03), (hw + 0.066, h + 0.004), (0, h + 0.004)]
    o = tk.lathe(name, [(r * R, z) for r, z in prof], n=4)
    tk.rotate(o, 45, 'Z')
    tkit.bevel(o, 0.004, 2, angle=50)
    tk.smooth(o, sharp_angle=40)
    tkit.assign(o, wood_dark)
    if not dark:
        ci = tkit.add_mat(o, cream)
        pol = o.data.polygons
        cs = np.zeros(len(pol) * 3)
        pol.foreach_get('center', cs)
        z = cs.reshape(-1, 3)[:, 2]
        pol.foreach_set('material_index', np.where((z > 0.165) & (z < h - 0.155), ci, 0).astype(np.int32))
    return done(o, 1024)


pedestal('m2_pedestal_c', 0.75, 0.95)
pedestal('m2_pedestal_v', 0.5, 1.05)
pedestal('m2_pedestal_k', 0.6, 0.55, dark=True)


# ------------------------------------------------------------------ the Sasquatch skeleton (feet at z = 0.12 on its plinth)
def catmull(P, n):
    P = [Vector(p) for p in P]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out_ = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            out_.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out_.append(P[-2])
    return out_


def skull(name, S, k=1.0, jaw=True):
    s = lambda v: tuple(Vector(S) + Vector(v) * k)  # noqa: E731
    el = [('E', s((0, 0.02, 0.0)), (0.105 * k, 0.13 * k, 0.1 * k)), ('E', s((0, -0.085, 0.025)), (0.112 * k, 0.03 * k, 0.026 * k)),
          ('E', s((0, 0.03, 0.085)), (0.012 * k, 0.1 * k, 0.035 * k)), ('E', s((0, -0.12, -0.06)), (0.075 * k, 0.065 * k, 0.05 * k)),
          ('E', s((0, 0.13, -0.03)), (0.08 * k, 0.03 * k, 0.05 * k))]
    for sx in (1, -1):
        el += [('C', s((sx * 0.09, -0.06, -0.025)), s((sx * 0.1, 0.03, -0.025)), 0.017 * k),
               ('E', s((sx * 0.046, -0.112, -0.004)), (0.033 * k, 0.045 * k, 0.03 * k), True)]
    el += [('E', s((0, -0.175, -0.04)), (0.018 * k, 0.03 * k, 0.026 * k), True)]
    o = MB(el, 0.008 * k, name)
    parts_ = [o]
    for i, a in enumerate(np.linspace(-1.2, 1.2, 12)):  # the upper teeth
        tooth = tk.tube('t', [s((math.sin(a) * 0.06, -0.15 + (1 - math.cos(a)) * 0.09, -0.098)), s((math.sin(a) * 0.06, -0.152 + (1 - math.cos(a)) * 0.09, -0.125 - (0.015 if abs(i - 5.5) > 4 else 0)))],
                        [0.009 * k, 0.006 * k], n=6)
        parts_.append(tooth)
    if jaw:
        pts = [(0.085, 0.01, -0.06), (0.082, -0.02, -0.12), (0.07, -0.08, -0.14), (0.04, -0.14, -0.15), (0.0, -0.16, -0.155)]
        pts = [s(p) for p in pts] + [s((-p[0], p[1], p[2])) for p in reversed(pts[:-1])]
        j = tk.tube('jaw', pts, [0.016 * k, 0.02 * k, 0.022 * k, 0.022 * k, 0.024 * k, 0.022 * k, 0.022 * k, 0.02 * k, 0.016 * k], n=8, squash=1.3)
        parts_.append(j)
        for i, a in enumerate(np.linspace(-1.1, 1.1, 10)):
            tooth = tk.tube('t', [s((math.sin(a) * 0.058, -0.148 + (1 - math.cos(a)) * 0.09, -0.142)), s((math.sin(a) * 0.058, -0.15 + (1 - math.cos(a)) * 0.09, -0.124))], [0.008 * k, 0.006 * k], n=6)
            parts_.append(tooth)
    return parts_


P0 = 0.12  # the plinth top
sk = []
sk += skull('skull', (0, -0.05, P0 + 2.18))
spine = catmull([(0, 0.05, P0 + 1.1), (0, 0.02, P0 + 1.4), (0, 0.08, P0 + 1.72), (0, 0.03, P0 + 1.98), (0, 0.05, P0 + 2.1)], 6)
for i in range(len(spine) - 1):
    p, q = spine[i], spine[i + 1]
    d = (q - p).normalized()
    f = 1.25 - 0.6 * (i / (len(spine) - 1))
    v = tk.lathe('v', [(0, -0.017), (0.026 * f, -0.017), (0.031 * f, -0.008), (0.027 * f, 0), (0.031 * f, 0.008), (0.026 * f, 0.017), (0, 0.017)], n=12)
    orient(v, p + (q - p) * 0.5, d)
    sk.append(v)
    sp_ = tk.tube('sp', [tuple(p + Vector((0, 0.02, 0))), tuple(p + Vector((0, 0.075 * f, -0.03)))], [0.009 * f, 0.006 * f], n=6)
    sk.append(sp_)
    if i % 2 == 0:
        for sx in (1, -1):
            sk.append(tk.tube('tp', [tuple(p + Vector((0, 0.02, 0))), tuple(p + Vector((sx * 0.05 * f, 0.03, 0.0)))], [0.008, 0.005], n=5))
# ribs: eleven pairs sloping down and round to a sternum, the last two floating
for i in range(11):
    z0 = P0 + 1.94 - i * 0.04
    m = math.sin(math.pi * (i + 1.5) / 13)
    rx, ry = 0.11 + 0.11 * m, 0.11 + 0.05 * m
    a1 = 2.75 if i < 9 else 1.7
    for sx in (1, -1):
        pts = [(sx * rx * math.sin(a), 0.08 - ry + ry * math.cos(a), z0 - 0.12 * a / math.pi) for a in np.linspace(0.12, a1, 12)]
        sk.append(tk.tube('rib', pts, 0.0135, n=8, squash=0.62))
sk.append(tk.tube('sternum', [(0, 0.08 - 2 * 0.155 + 0.02, P0 + 1.86), (0, 0.08 - 2 * 0.16 + 0.02, P0 + 1.66)], [0.018, 0.016], n=8, squash=0.45))
# shoulder girdle
for sx in (1, -1):
    sk.append(tk.tube('clav', [(sx * 0.03, -0.2, P0 + 1.97), (sx * 0.18, -0.13, P0 + 2.0), (sx * 0.3, 0.0, P0 + 2.0)], 0.014, n=6))
sk.append(MB([('E', (sx * 0.16, 0.105, P0 + 1.84), (0.075, 0.014, 0.1)) for sx in (1, -1)], 0.008, 'scap'))
# pelvis
pel = []
for sx in (1, -1):  # the ilium a fan (wide crest, narrow waist), the ischium below, the pubic rami meeting in front
    pel += [('E', (sx * 0.15, 0.035, P0 + 1.2), (0.085, 0.016, 0.03)), ('E', (sx * 0.13, 0.025, P0 + 1.15), (0.065, 0.016, 0.045)),
            ('E', (sx * 0.105, 0.012, P0 + 1.09), (0.036, 0.02, 0.04)), ('E', (sx * 0.09, 0.02, P0 + 1.0), (0.026, 0.022, 0.04)),
            ('C', (sx * 0.1, -0.005, P0 + 1.04), (sx * 0.02, -0.045, P0 + 1.01), 0.011),
            ('C', (sx * 0.085, 0.02, P0 + 0.97), (sx * 0.02, -0.04, P0 + 0.985), 0.01),
            ('E', (sx * 0.065, -0.01, P0 + 1.005), (0.02, 0.04, 0.022), True)]
pel += [('E', (0, 0.075, P0 + 1.1), (0.045, 0.022, 0.075)), ('E', (0, 0.06, P0 + 1.02), (0.02, 0.015, 0.035)), ('E', (0, -0.045, P0 + 1.0), (0.012, 0.012, 0.022))]
sk.append(MB(pel, 0.007, 'pelvis'))
# legs, knees a little bent; big flat feet
for sx in (1, -1):
    hip, knee, ank = Vector((sx * 0.15, 0.0, P0 + 1.02)), Vector((sx * 0.16, -0.05, P0 + 0.56)), Vector((sx * 0.16, 0.0, P0 + 0.09))
    sk.append(MB([('E', tuple(hip), (0.042, 0.042, 0.042))], 0.01, 'fh'))
    sk.append(tk.tube('femur', [tuple(hip), tuple(hip.lerp(knee, 0.2)), tuple(hip.lerp(knee, 0.5)), tuple(hip.lerp(knee, 0.85)), tuple(knee)], [0.034, 0.026, 0.024, 0.03, 0.046], n=10))
    sk.append(MB([('E', tuple(knee + Vector((0, -0.05, 0.0))), (0.03, 0.014, 0.036))], 0.006, 'pat'))
    sk.append(tk.tube('tibia', [tuple(knee + Vector((0, 0, -0.03))), tuple(knee.lerp(ank, 0.4)), tuple(knee.lerp(ank, 0.85)), tuple(ank)], [0.044, 0.026, 0.024, 0.034], n=10))
    sk.append(tk.tube('fibula', [tuple(knee + Vector((sx * 0.04, 0.01, -0.05))), tuple(ank + Vector((sx * 0.035, 0.01, 0.01)))], [0.012, 0.01], n=6))
    sk.append(MB([('E', tuple(ank + Vector((0, 0.0, -0.04))), (0.045, 0.05, 0.03)), ('E', tuple(ank + Vector((0, 0.08, -0.05))), (0.035, 0.05, 0.03))], 0.01, 'tarsal'))
    for t in range(5):
        tx = sx * (0.16 + (t - 2) * 0.03 * sx * -1)
        a = Vector((tx, -0.05, P0 + 0.035))
        b = Vector((tx + (t - 2) * 0.012, -0.24 + abs(t - 1) * 0.015, P0 + 0.02))
        c_ = b + Vector(((t - 2) * 0.006, -0.09 + abs(t - 1) * 0.01, -0.005))
        sk.append(tk.tube('mt', [tuple(a), tuple(b)], [0.012, 0.01], n=6))
        sk.append(tk.tube('ph', [tuple(b), tuple(c_)], [0.009, 0.007], n=6))
# arms: long, hanging a little forward, hands below the knee
for sx in (1, -1):
    sh, el, wr = Vector((sx * 0.32, 0.02, P0 + 1.98)), Vector((sx * 0.38, 0.0, P0 + 1.42)), Vector((sx * 0.4, -0.1, P0 + 0.92))
    sk.append(MB([('E', tuple(sh), (0.04, 0.04, 0.04))], 0.01, 'hh'))
    sk.append(tk.tube('humerus', [tuple(sh), tuple(sh.lerp(el, 0.3)), tuple(sh.lerp(el, 0.7)), tuple(el)], [0.036, 0.024, 0.023, 0.038], n=10))
    sk.append(tk.tube('radius', [tuple(el + Vector((sx * 0.012, -0.01, -0.02))), tuple(wr + Vector((sx * 0.014, -0.005, 0)))], [0.016, 0.02], n=8))
    sk.append(tk.tube('ulna', [tuple(el + Vector((-sx * 0.012, 0.012, 0.0))), tuple(wr + Vector((-sx * 0.012, 0.005, 0)))], [0.02, 0.013], n=8))
    sk.append(MB([('E', tuple(wr + Vector((0, 0, -0.04))), (0.04, 0.03, 0.035))], 0.01, 'carp'))
    for f_ in range(5):
        th = f_ == 0
        base = wr + Vector((sx * (0.035 - f_ * 0.018) if not th else sx * 0.045, -0.02 - (0.025 if th else 0), -0.06))
        d1 = Vector((0, -0.02 if not th else -0.05, -0.15 + (0.06 if th else 0) + abs(f_ - 2) * 0.012))
        a, b = base, base + d1
        c_ = b + Vector((0, -0.025, -0.07 + abs(f_ - 2) * 0.008))
        e_ = c_ + Vector((0, -0.03, -0.045))
        sk.append(tk.tube('mc', [tuple(a), tuple(b)], [0.011, 0.009], n=6))
        sk.append(tk.tube('px', [tuple(b), tuple(c_), tuple(e_)], [0.009, 0.008, 0.006], n=6))
# the iron stay up the back to the skull, a clamp, and the plinth with its brass label
stay = tk.tube('stay', [(0, 0.24, 0.12), (0, 0.24, P0 + 1.5), (0, 0.16, P0 + 1.9), (0, 0.11, P0 + 2.1)], 0.012, n=8)
tkit.assign(stay, iron)
for z in (P0 + 1.3, P0 + 1.75):
    br_ = tk.tube('arm', [(0, 0.24, z), (0, 0.08, z)], 0.008, n=6)
    tkit.assign(br_, iron)
    sk.append(br_)
skel = tkit.obj_join(sk, 'm2_skeleton_b')
tk.smooth(skel)
tkit.assign(skel, bone)
plin = tk.rbox('plin', (0.9, 0.75, 0.12), (0, 0.04, 0.06), bevel=0.012, segs=2)
tkit.assign(plin, wood_dark)
plate = tk.rbox('plate', (0.5, 0.008, 0.07), (0, -0.335, 0.06), bevel=0.002, segs=1)
tkit.assign(plate, brass)
skel = tkit.obj_join([skel, stay, plin, plate], 'm2_skeleton')
done(skel, 2048, 60000)
LAB['skeleton'].append(quad('lab_skel', (0, -0.3405, 0.06), (1, 0, 0), (0, 0, 1), 0.48, 0.06, NOTES, cellr(0, 3, 8, 1)))

# ------------------------------------------------------------------ the hodag diorama (cabinet 1.4 x 0.7, front -Y)
DW, DD, DH, GH = 1.4, 0.7, 0.76, 0.66
dio = [tk.rbox('kick', (DW - 0.06, DD - 0.06, 0.08), (0, 0, 0.04), bevel=0.01, segs=2), tk.rbox('body', (DW, DD, DH - 0.1), (0, 0, 0.08 + (DH - 0.1) / 2), bevel=0.012, segs=2),
       tk.rbox('top', (DW + 0.05, DD + 0.05, 0.04), (0, 0, DH - 0.02), bevel=0.012, segs=2)]
for o in dio:
    tkit.assign(o, wood_dark)
for sx in (-1, 1):
    for sy in (-1, 1):
        p_ = tk.rbox('post', (0.02, 0.02, GH), (sx * (DW / 2 - 0.012), sy * (DD / 2 - 0.012), DH + GH / 2), bevel=0.003, segs=1)
        tkit.assign(p_, brass)
        dio.append(p_)
for sy in (-1, 1):
    r_ = tk.rbox('rail', (DW, 0.02, 0.02), (0, sy * (DD / 2 - 0.012), DH + GH), bevel=0.003, segs=1)
    tkit.assign(r_, brass)
    dio.append(r_)
for sx in (-1, 1):
    r_ = tk.rbox('rail', (0.02, DD, 0.02), (sx * (DW / 2 - 0.012), 0, DH + GH), bevel=0.003, segs=1)
    tkit.assign(r_, brass)
    dio.append(r_)
pl_ = tk.rbox('plate', (0.5, 0.006, 0.065), (0, -DD / 2 - 0.003, DH * 0.62), bevel=0.002, segs=1)
tkit.assign(pl_, brass)
dio.append(pl_)
# ground: a mossy rise toward the back, a hollow, a game trail
bpy.ops.mesh.primitive_grid_add(x_subdivisions=56, y_subdivisions=28, size=1.0)
gr = bpy.context.active_object
gr.name = 'ground'
V = tk.verts(gr)
V[:, 0] *= DW - 0.04
V[:, 1] *= DD - 0.04
x, y = V[:, 0], V[:, 1]
from mathutils import noise  # noqa: E402
nz = np.array([noise.noise(Vector((a * 4, b * 4, 0.3))) for a, b in zip(x, y)])
V[:, 2] = DH + 0.02 + 0.07 * np.clip((y + 0.1) / 0.45, 0, 1) ** 1.5 + 0.025 * nz + 0.012 * np.sin(x * 9)
edge = np.minimum(DW / 2 - 0.02 - np.abs(x), DD / 2 - 0.02 - np.abs(y))
V[:, 2] = np.where(edge < 0.015, DH + 0.005, V[:, 2])
tk.set_verts(gr, V)
tkit.assign(gr, ground)
mi = tkit.add_mat(gr, moss)
pol = gr.data.polygons
cs = np.zeros(len(pol) * 3)
pol.foreach_get('center', cs)
cs = cs.reshape(-1, 3)
mm = np.array([1 if noise.noise(Vector((c[0] * 7, c[1] * 7, 1.7))) > 0.12 else 0 for c in cs])
pol.foreach_set('material_index', (mm * mi).astype(np.int32))
tk.smooth(gr)
dio.append(gr)
# rocks, a fallen log with a broken end, ferns
for (rx_, ry_, rs) in ((-0.42, 0.18, 0.13), (-0.3, 0.24, 0.08), (0.5, 0.12, 0.1)):
    rk = MB([('E', (rx_, ry_, DH + 0.05), (rs, rs * 0.8, rs * 0.6)), ('E', (rx_ + rs * 0.5, ry_ - rs * 0.3, DH + 0.04), (rs * 0.6, rs * 0.5, rs * 0.45))], 0.012, 'rock')
    V = tk.verts(rk)
    V += tk.vnormals(rk) * np.array([[noise.noise(Vector(p) * 18) * 0.02] for p in V])
    tk.set_verts(rk, V)
    tkit.assign(rk, rock)
    tk.smooth(rk)
    dio.append(rk)
log = tk.tube('log', [(-0.62, -0.02, DH + 0.06), (-0.2, 0.1, DH + 0.08), (0.25, 0.22, DH + 0.1)], [0.06, 0.055, 0.05], n=14, cap0='flat', cap1='flat')
tkit.assign(log, bark)
dio.append(log)
for k, (fx, fy) in enumerate(((-0.46, 0.17), (0.47, 0.18), (0.26, 0.2), (-0.1, 0.2), (0.5, -0.13), (-0.5, -0.15))):
    for f_ in range(5):
        a = f_ / 5 * 2 * math.pi + k
        L = 0.2 + 0.06 * math.sin(k * 3 + f_)
        base = Vector((fx, fy, DH + 0.06))
        tip = base + Vector((math.cos(a) * L * 0.8, math.sin(a) * L * 0.8, L * 0.55))
        lim = min(1.0, (0.6 - abs(fx)) / max(1e-3, abs(tip.x - fx)) if abs(tip.x) > 0.6 else 1.0,
                  (0.26 - abs(fy)) / max(1e-3, abs(tip.y - fy)) if abs(tip.y) > 0.26 else 1.0)
        tip = base + (tip - base) * max(0.35, lim)
        mid = base.lerp(tip, 0.5) + Vector((0, 0, 0.06))
        st_ = tk.tube('stem', [tuple(base), tuple(mid), tuple(tip)], [0.004, 0.003, 0.0015], n=4)
        tkit.assign(st_, fern)
        dio.append(st_)
        side = Vector((-math.sin(a), math.cos(a), 0))
        for t in np.linspace(0.15, 0.95, 9):
            p_ = base.lerp(mid, t * 2) if t < 0.5 else mid.lerp(tip, (t - 0.5) * 2)
            ll = 0.05 * (1 - abs(t - 0.45) * 1.4)
            for sgn in (1, -1):
                q_ = p_ + side * sgn * ll + Vector((0, 0, -0.01))
                lf = tk.tube('lf', [tuple(p_), tuple(p_.lerp(q_, 0.5) + Vector((0, 0, 0.006))), tuple(q_)], [0.003, 0.006, 0.0015], n=4, squash=0.25)
                tkit.assign(lf, fern)
                dio.append(lf)
diorama = tkit.obj_join(dio, 'm2_diorama')
done(diorama, 2048)
LAB['diorama'].append(quad('m2_label_hodag', (0, -DD / 2 - 0.0065, DH * 0.62), (1, 0, 0), (0, 0, 1), 0.48, 0.06, NOTES, cellr(0, 4, 8, 1)))
# the backdrop: a curved panel round the back and ends
segs_ = 24
Vb, Fb, UVb = [], [], []
for i in range(segs_ + 1):
    t = i / segs_
    a = (t - 0.5) * math.pi * 0.62
    xx = math.sin(a) * 0.72
    yy = DD / 2 - 0.03 - (1 - math.cos(a)) * 0.55
    for zz, vv in ((DH + 0.005, 0.0), (DH + GH - 0.01, 1.0)):
        Vb.append((xx, yy, zz))
        UVb.append((t, vv))
for i in range(segs_):
    Fb.append([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
bk = tk.from_pydata('m2_diorama_back', Vb, Fb)
uvl = bk.data.uv_layers.new(name='UVMap')
for poly in bk.data.polygons:
    for li in poly.loop_indices:
        uvl.data[li].uv = UVb[bk.data.loops[li].vertex_index]
if bk.data.polygons[0].normal.y > 0:
    bk.data.flip_normals()
tkit.assign(bk, BACK)
out.append(bk)
dg_ = [tk.rbox('g', (DW - 0.03, 0.005, GH - 0.02), (0, sy * (DD / 2 - 0.012), DH + GH / 2), bevel=0, segs=0) for sy in (-1, 1)]
dg_ += [tk.rbox('g', (0.005, DD - 0.03, GH - 0.02), (sx * (DW / 2 - 0.012), 0, DH + GH / 2), bevel=0, segs=0) for sx in (-1, 1)]
dg_ += [tk.rbox('g', (DW - 0.03, DD - 0.03, 0.005), (0, 0, DH + GH - 0.002), bevel=0, segs=0)]
dglass = tkit.obj_join(dg_, 'm2_diorama_glass')
tkit.assign(dglass, GLASS)
out.append(dglass)
# the game's hodag, posed as a mount: head up and turned, jaw open, at about four tenths of life size
try:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(tkit.REPO, 'public', 'assets', 'models', 'creatures', 'cryptids', 'hodag.glb'))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == 'ARMATURE')
    me = next(o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers))
    pb = arm.pose.bones
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(me.evaluated_get(dg))
    mesh.transform(me.matrix_world)
    hod = tk.link(bpy.data.objects.new('m2_hodag', mesh))
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    V = tk.verts(hod)
    mn, mx = V.min(0), V.max(0)
    tk.move(hod, (-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2]))
    tk.scale(hod, 0.38)
    tk.rotate(hod, 72, 'Z')
    tk.move(hod, (0.0, 0.04, DH + 0.045))
    out.append(hod)
    print('hodag', tk.tri_count(hod), [m.name for m in hod.data.materials])
except Exception as e:  # noqa: BLE001
    print('HODAG FAILED', e)

# ------------------------------------------------------------------ the TV cart (front -Y)
tv = []
for z in (0.17, 0.72):
    s_ = tk.rbox('shelf', (0.64, 0.46, 0.025), (0, 0, z), bevel=0.006, segs=2)
    tkit.assign(s_, iron)
    tv.append(s_)
for sx in (-1, 1):
    for sy in (-1, 1):
        lg = tk.tube('leg', [(sx * 0.3, sy * 0.21, 0.07), (sx * 0.3, sy * 0.21, 0.735)], 0.013, n=8, cap0='flat', cap1='flat')
        wh = tk.lathe('wh', [(0, -0.012), (0.024, -0.012), (0.03, -0.006), (0.03, 0.006), (0.024, 0.012), (0, 0.012)], n=14, axis='X')
        tk.move(wh, (sx * 0.3, sy * 0.21, 0.032))
        fk = tk.rbox('fork', (0.03, 0.02, 0.04), (sx * 0.3, sy * 0.21, 0.06), bevel=0.004, segs=1)
        for o in (lg, fk):
            tkit.assign(o, iron)
        tkit.assign(wh, black)
        tv += [lg, wh, fk]
TZ = 0.7325
cab = tk.rbox('cab', (0.6, 0.44, 0.46), (0, 0.0, TZ + 0.23), bevel=0.025, segs=3)
tkit.assign(cab, tvwood)
bez = tk.rbox('bez', (0.42, 0.03, 0.36), (-0.07, -0.215, TZ + 0.24), bevel=0.02, segs=3)
tkit.assign(bez, black)
pan = tk.rbox('panel', (0.11, 0.02, 0.36), (0.22, -0.215, TZ + 0.24), bevel=0.006, segs=2)
tkit.assign(pan, black)
tv += [cab, bez, pan]
for k_, zz in enumerate((TZ + 0.36, TZ + 0.28)):
    kn = tk.lathe('knob', [(0, 0), (0.022, 0), (0.024, 0.006), (0.02, 0.02), (0.016, 0.026), (0, 0.027)], n=16, axis='Y')
    tk.rotate(kn, 180, 'Z')
    tk.move(kn, (0.22, -0.224, zz))
    tkit.assign(kn, silver if k_ else black)
    tv.append(kn)
for k_ in range(7):
    sl = tk.rbox('slot', (0.07, 0.006, 0.005), (0.22, -0.226, TZ + 0.12 + k_ * 0.016), bevel=0.001, segs=1)
    tkit.assign(sl, silver)
    tv.append(sl)
dome = tk.lathe('dome', [(0, 0), (0.05, 0), (0.048, 0.015), (0.03, 0.03), (0, 0.034)], n=16)
tk.move(dome, (0.12, 0.08, TZ + 0.46))
tkit.assign(dome, black)
tv.append(dome)
for sx in (-1, 1):
    ant = tk.tube('ant', [(0.12, 0.08, TZ + 0.48), (0.12 + sx * 0.2, 0.12, TZ + 0.86)], [0.005, 0.0025], n=6)
    tip = MB([('E', (0.12 + sx * 0.2, 0.12, TZ + 0.86), (0.006, 0.006, 0.006))], 0.002, 'tip')
    tkit.assign(ant, silver)
    tkit.assign(tip, silver)
    tv += [ant, tip]
# the VCR and its tapes
VZ = 0.17 + 0.0125
vcr = tk.rbox('vcr', (0.43, 0.3, 0.085), (-0.06, -0.02, VZ + 0.0425), bevel=0.006, segs=2)
tkit.assign(vcr, black)
door = tk.rbox('door', (0.2, 0.004, 0.026), (-0.1, -0.171, VZ + 0.05), bevel=0.002, segs=1)
tkit.assign(door, tkit.paint_mat('m2_dark', (0.004, 0.004, 0.004), rough=0.25, ao=0.3, bump=0))
tv += [vcr, door]
for k_ in range(5):
    bt = tk.rbox('bt', (0.018, 0.006, 0.01), (0.04 + k_ * 0.024, -0.171, VZ + 0.025), bevel=0.0015, segs=1)
    tkit.assign(bt, silver)
    tv.append(bt)
clock = pxgeo.words('12:00', 'j10', height=0.012, at=(0.09, -0.172, VZ + 0.052), depth=0.001)  # r12-fonts: real type (Oswald)
tkit.assign(clock, tkit.paint_mat('m2_led', (0.9, 0.05, 0.02), rough=0.3, ao=0.0, var=0, bump=0, emit=((0.9, 0.05, 0.02), 2.0)))
tv.append(clock)
tapes = []
for k_ in range(3):
    tp = tk.rbox('tape', (0.188, 0.104, 0.025), (0, 0, 0.0125), bevel=0.003, segs=1)
    tkit.assign(tp, black)
    tk.rotate(tp, (k_ - 1) * 7, 'Z')
    tk.move(tp, (-0.06 + k_ * 0.01, -0.03, VZ + 0.085 + k_ * 0.025))
    tv.append(tp)
    lb = quad(f'vhs{k_}', (0, 0, 0.0255), (1, 0, 0), (0, 1, 0), 0.15, 0.075, NOTES, cellr(k_ * 2, 1, 2, 1))
    tk.rotate(lb, (k_ - 1) * 7, 'Z')
    tk.move(lb, (-0.06 + k_ * 0.01, -0.03, VZ + 0.085 + k_ * 0.025))
    LAB['tv'].append(lb)
tvo = tkit.obj_join(tv, 'm2_tv')
done(tvo, 1024)
# the screen: a bulged CRT face, UVs 0..1 (4:3)
sw, sh_ = 0.33, 0.25
Vs, Fs, UVs = [], [], []
nx, ny = 12, 9
for j in range(ny + 1):
    for i in range(nx + 1):
        u, v = i / nx, j / ny
        x_, z_ = (u - 0.5) * sw, (v - 0.5) * sh_
        bul = 0.016 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)
        Vs.append((-0.07 + x_, -0.232 - bul, TZ + 0.24 + z_))
        UVs.append((u, v))
for j in range(ny):
    for i in range(nx):
        a = j * (nx + 1) + i
        Fs.append([a, a + 1, a + nx + 2, a + nx + 1])
scr = tk.from_pydata('m2_tv_screen', Vs, Fs)
uvl = scr.data.uv_layers.new(name='UVMap')
for poly in scr.data.polygons:
    for li in poly.loop_indices:
        uvl.data[li].uv = UVs[scr.data.loops[li].vertex_index]
if scr.data.polygons[0].normal.y > 0:
    scr.data.flip_normals()
tk.smooth(scr)
tkit.assign(scr, tvscreen)
out.append(scr)

# ------------------------------------------------------------------ the sightings map (back on y = 0, centre at z = 0)
MW, MH = 1.36, 1.36 * 1460 / 2048
mp = [tk.rbox('board', (MW + 0.1, 0.02, MH + 0.1), (0, -0.01, 0), bevel=0.004, segs=1)]
tkit.assign(mp[0], wood_dark)
for (x_, z_, w_, h_) in ((0, MH / 2 + 0.065, MW + 0.2, 0.05), (0, -MH / 2 - 0.065, MW + 0.2, 0.05), (-MW / 2 - 0.075, 0, 0.05, MH + 0.18), (MW / 2 + 0.075, 0, 0.05, MH + 0.18)):
    r_ = tk.rbox('rail', (w_, 0.04, h_), (x_, -0.02, z_), bevel=0.008, segs=2)
    tkit.assign(r_, oak)
    mp.append(r_)
pr = quad('m2_map_print', (0, -0.0205, 0), (1, 0, 0), (0, 0, 1), MW, MH, MAPM)
out.append(pr)
LAB['map'].append(quad('m2_map_head', (0, -0.041, MH / 2 + 0.065), (1, 0, 0), (0, 0, 1), MW * 0.9, MW * 0.9 / 8, NOTES, cellr(0, 2, 8, 1)))
rng = np.random.default_rng(4)
SIGHT = [(-0.42, 0.18), (-0.1, -0.05), (0.18, 0.08), (0.3, -0.22), (-0.3, -0.25), (0.45, 0.2), (0.05, 0.26), (-0.5, -0.02), (0.36, -0.02), (-0.18, 0.1), (0.1, -0.3)]
CARDS = [(-0.6, 0.34), (-0.2, 0.36), (0.2, 0.35), (0.58, 0.33), (-0.62, -0.35), (-0.2, -0.36), (0.22, -0.35), (0.6, -0.34)]
pin_cols = [red, tkit.paint_mat('m2_pin_y', (0.8, 0.55, 0.02), rough=0.3, ao=0.3, var=0, bump=0), tkit.paint_mat('m2_pin_w', (0.8, 0.8, 0.78), rough=0.3, ao=0.3, var=0, bump=0)]


def pin(x_, z_, col):
    h = tk.lathe('pin', [(0, 0.0), (0.003, 0.0), (0.003, 0.004), (0.006, 0.006), (0.007, 0.012), (0.0055, 0.018), (0.008, 0.02), (0.0075, 0.025), (0, 0.026)], n=10, axis='Y')
    tk.rotate(h, 180, 'Z')
    tk.move(h, (x_, -0.021, z_))
    tkit.assign(h, col)
    return h


for k_, (sx_, sz_) in enumerate(SIGHT):
    mp.append(pin(sx_ * MW / 1.36, sz_ * MH / 0.97, pin_cols[k_ % 3]))
for k_, (cx_, cz_) in enumerate(CARDS):
    rot = float(rng.uniform(-6, 6))
    c_ = quad(f'card{k_}', (cx_, -0.0215 - 0.001 * k_ % 2, cz_), (math.cos(math.radians(rot)), 0, math.sin(math.radians(rot))),
              (-math.sin(math.radians(rot)), 0, math.cos(math.radians(rot))), 0.15, 0.15, NOTES, cellr(k_, 0))
    LAB['map'].append(c_)
    mp.append(pin(cx_, cz_ + 0.06, pin_cols[0]))
    tx_, tz_ = SIGHT[k_]
    a = Vector((cx_, -0.03, cz_ + 0.06))
    b = Vector((tx_, -0.03, tz_))
    pts = [tuple(a.lerp(b, t) + Vector((0, 0, -0.02 * math.sin(math.pi * t)))) for t in np.linspace(0, 1, 8)]
    s_ = tk.tube('yarn', pts, 0.0018, n=5)
    tkit.assign(s_, yarn)
    mp.append(s_)
mapo = tkit.obj_join(mp, 'm2_map')
done(mapo, 1024)

# ------------------------------------------------------------------ the trapper's wall (back on y = 0, z = height off the floor)
tw = []
rail = tk.rbox('rail', (1.34, 0.025, 0.09), (0, -0.0125, 2.25), bevel=0.008, segs=2)
tkit.assign(rail, wood_dark)
tw.append(rail)
PEGS = [-0.52, -0.26, 0.0, 0.26, 0.52]
for px in PEGS:
    pg = tk.lathe('peg', [(0, 0), (0.016, 0), (0.012, 0.03), (0.011, 0.07), (0.018, 0.085), (0.014, 0.1), (0, 0.102)], n=12, axis='Y')
    tk.rotate(pg, 180, 'Z')
    tk.rotate(pg, -12, 'X', pivot=(0, 0, 0))
    tk.move(pg, (px, -0.025, 2.24))
    tkit.assign(pg, wood_dark)
    tw.append(pg)
# the beaver pelt laced in a willow hoop
HC = Vector((-0.28, -0.03, 1.55))
hoop = tk.tube('hoop', [tuple(HC + Vector((math.cos(a) * 0.32, 0, math.sin(a) * 0.32 + 0.0))) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)], 0.011, n=8, closed=True)
tkit.assign(hoop, bark)
pelt = MB([('E', tuple(HC + Vector((0, -0.005, 0))), (0.25, 0.02, 0.24)), ('E', tuple(HC + Vector((0, -0.012, 0.03))), (0.18, 0.02, 0.17))], 0.012, 'pelt')
tkit.assign(pelt, fur)
tw += [hoop, pelt]
for a in np.linspace(0, 2 * math.pi, 18, endpoint=False):
    p_ = HC + Vector((math.cos(a) * 0.245, -0.004, math.sin(a) * 0.235))
    q_ = HC + Vector((math.cos(a + 0.08) * 0.32, 0, math.sin(a + 0.08) * 0.32))
    c_ = tk.tube('lace', [tuple(p_), tuple(q_)], 0.0022, n=4)
    tkit.assign(c_, leather)
    tw.append(c_)
hang = tk.tube('hang', [tuple(HC + Vector((0, 0, 0.32))), (-0.26, -0.06, 2.24)], 0.003, n=4)
tkit.assign(hang, leather)
tw.append(hang)
# a fur hat on the middle peg
hat = tk.lathe('hat', [(0.095, 0), (0.098, 0.04), (0.085, 0.085), (0.05, 0.11), (0, 0.115)], n=20)
tk.rotate(hat, 70, 'X')
tk.move(hat, (0.0, -0.09, 2.13))
tkit.assign(hat, leather)
hf = MB([('E', (0.0, -0.16, 2.12), (0.1, 0.02, 0.035))] + [('C', (sx * 0.095, -0.1, 2.12), (sx * 0.1, -0.11, 2.0), 0.03) for sx in (1, -1)], 0.008, 'hatfur')
tkit.assign(hf, fur)
tw += [hat, hf]
# the powder horn on its thong
hp_ = [(0.26 + 0.12 * math.sin(t * 1.6) - 0.06, -0.06, 1.95 - t * 0.12 + 0.05 * math.sin(t * 3)) for t in np.linspace(0, 1, 10)]
ph = tk.tube('horn', hp_, list(np.linspace(0.034, 0.008, 10)), n=12, cap0='flat')
tkit.assign(ph, horn)
plug = tk.lathe('plug', [(0, 0), (0.034, 0), (0.036, 0.01), (0.03, 0.02), (0, 0.022)], n=12)
orient(plug, hp_[0], Vector(hp_[0]) - Vector(hp_[1]))
tkit.assign(plug, wood_dark)
th = tk.tube('thong', [hp_[0], (0.26, -0.06, 2.24), hp_[-2]], 0.003, n=4)
tkit.assign(th, leather)
tw += [ph, plug, th]
# leather mitts on the end peg
for sx in (-1, 1):
    mt = MB([('E', (0.52 + sx * 0.05, -0.05, 1.95), (0.045, 0.022, 0.08)), ('E', (0.52 + sx * 0.05, -0.05, 2.04), (0.04, 0.024, 0.03)),
             ('C', (0.52 + sx * 0.05 + sx * 0.04, -0.05, 1.95), (0.52 + sx * 0.05 + sx * 0.055, -0.05, 1.9), 0.015)], 0.008, 'mitt')
    tkit.assign(mt, leather)
    tw.append(mt)
cd = tk.tube('cord', [(0.47, -0.05, 2.07), (0.52, -0.08, 2.24), (0.57, -0.05, 2.07)], 0.003, n=4)
tkit.assign(cd, leather)
tw.append(cd)
# a bucksaw on two nails
SB = Vector((0.12, -0.05, 1.12))
for sx in (-1, 1):
    up = tk.rbox('up', (0.025, 0.02, 0.42), tuple(SB + Vector((sx * 0.3, 0, 0.17))), bevel=0.005, segs=1)
    tkit.assign(up, oak)
    tw.append(up)
st = tk.rbox('str', (0.6, 0.02, 0.025), tuple(SB + Vector((0, 0, 0.17))), bevel=0.005, segs=1)
tkit.assign(st, oak)
blade = tk.rbox('blade', (0.64, 0.002, 0.03), tuple(SB + Vector((0, 0, -0.02))), bevel=0.0, segs=0)
tkit.assign(blade, tkit.paint_mat('m2_steel', (0.12, 0.11, 0.1), rough=0.45, metal=1.0, ao=0.4, var=0.25, under='rusty_metal_02', bump=0.2))
cord = tk.tube('cord', [tuple(SB + Vector((x_, 0, 0.36 + 0.004 * math.sin(x_ * 80)))) for x_ in np.linspace(-0.3, 0.3, 16)], 0.004, n=5)
tkit.assign(cord, leather)
tw += [st, blade, cord]
for sx in (-1, 1):
    nl = tk.tube('nail', [(SB.x + sx * 0.2, 0, SB.z + 0.19), (SB.x + sx * 0.2, -0.04, SB.z + 0.19)], 0.003, n=5)
    tkit.assign(nl, iron)
    tw.append(nl)
trap = tkit.obj_join(tw, 'm2_trapper')
done(trap, 2048)

# ------------------------------------------------------------------ small things for the cases
# a juvenile skull on a little stand
sp = skull('ks', (0, 0, 0.12), 0.62)
stand = tk.lathe('stand', [(0, 0), (0.07, 0), (0.07, 0.012), (0.015, 0.02), (0.012, 0.06), (0.03, 0.065), (0, 0.068)], n=16)
sk2 = tkit.obj_join(sp, 'm2_skull_b')
tkit.remesh(sk2, 0.004, smooth_iter=1)
tk.smooth(sk2)
tkit.assign(sk2, bone)
tkit.assign(stand, wood_dark)
done(tkit.obj_join([sk2, stand], 'm2_skull'), 512, 12000)
# hair-sample vials in a rack
vr = [tk.rbox('rack', (0.26, 0.06, 0.02), (0, 0, 0.01), bevel=0.004, segs=1), tk.rbox('rack2', (0.26, 0.06, 0.012), (0, 0, 0.07), bevel=0.003, segs=1)]
for o in vr:
    tkit.assign(o, oak)
for sx in (-1, 1):
    e_ = tk.rbox('end', (0.012, 0.06, 0.08), (sx * 0.124, 0, 0.04), bevel=0.003, segs=1)
    tkit.assign(e_, oak)
    vr.append(e_)
for k_ in range(6):
    x_ = -0.1 + k_ * 0.04
    vi = tk.lathe('vial', [(0, 0.012), (0.011, 0.012), (0.012, 0.02), (0.012, 0.11), (0.0105, 0.112), (0.0105, 0.118), (0, 0.118)], n=12)
    tk.move(vi, (x_, 0, 0))
    tkit.assign(vi, GLASS)
    ck = tk.lathe('cork', [(0, 0.112), (0.0105, 0.112), (0.0115, 0.13), (0, 0.13)], n=10)
    tk.move(ck, (x_, 0, 0))
    tkit.assign(ck, tkit.photo_mat('m2_cork', 'fabric_leather_01', 0.1, tint=(0.75, 0.55, 0.35), ao=0.4))
    hr_ = MB([('C', (x_, 0, 0.03), (x_ + 0.002, 0.001, 0.07 + 0.02 * (k_ % 2)), 0.006)], 0.0018, 'hair')
    tkit.assign(hr_, tkit.paint_mat('m2_hair', (0.09, 0.05, 0.03), rough=0.7, ao=0.5, var=0.3, var_scale=200, bump=1.0, bump_scale=900, bump_stretch=(1, 1, 0.1)))
    tag = tk.rbox('tag', (0.016, 0.0008, 0.022), (x_ + 0.004, -0.014, 0.1), bevel=0.0, segs=0)
    tkit.assign(tag, cream)
    vr += [vi, ck, hr_, tag]
done(tkit.obj_join(vr, 'm2_vials'), 512)
# a 1930s box camera: leatherette box, lens, two finders, a winding key, a strap
cm = [tk.rbox('box', (0.09, 0.13, 0.11), (0, 0, 0.055), bevel=0.004, segs=2)]
tkit.assign(cm[0], tkit.photo_mat('m2_leatherette', 'fabric_leather_01', 0.15, tint=(0.12, 0.1, 0.09), ao=0.6, ao_dist=0.01))
ln = tk.lathe('lens', [(0, 0), (0.022, 0), (0.024, 0.004), (0.02, 0.012), (0.014, 0.014), (0, 0.012)], n=20, axis='Y')
tk.rotate(ln, 180, 'Z')
tk.move(ln, (0, -0.065, 0.05))
tkit.assign(ln, black)
gl_ = tk.lathe('glass', [(0, 0.012), (0.013, 0.012), (0, 0.016)], n=16, axis='Y')
tk.rotate(gl_, 180, 'Z')
tk.move(gl_, (0, -0.065, 0.05))
tkit.assign(gl_, tkit.paint_mat('m2_lensglass', (0.02, 0.03, 0.04), rough=0.05, ao=0, var=0, bump=0))
cm += [ln, gl_]
for fx, fz in ((-0.028, 0.095), (0.03, 0.095)):
    fd = tk.rbox('finder', (0.018, 0.006, 0.014), (fx, -0.066, fz), bevel=0.002, segs=1)
    tkit.assign(fd, silver)
    cm.append(fd)
key = tk.lathe('key', [(0, 0), (0.008, 0), (0.008, 0.006), (0.004, 0.01), (0, 0.012)], n=10, axis='X')
tk.move(key, (0.045, 0.02, 0.08))
tkit.assign(key, silver)
stp = tk.tube('strap', [(-0.04, 0.0, 0.11), (0, 0.0, 0.13), (0.04, 0.0, 0.11)], 0.004, n=4, squash=0.4)
tkit.assign(stp, leather)
cm += [key, stp]
done(tkit.obj_join(cm, 'm2_camera'), 512)
# film cans and a reel of 8 mm film
fr = []
for k_ in range(3):
    can = tk.lathe('can', [(0, 0), (0.09, 0), (0.092, 0.004), (0.092, 0.018), (0.088, 0.02), (0, 0.02)], n=28)
    tk.move(can, (0.02 * k_, 0.01 * k_, k_ * 0.02))
    tkit.assign(can, tkit.paint_mat('m2_can', (0.25, 0.25, 0.24), rough=0.4, metal=1.0, ao=0.5, var=0.2, under='rusty_metal_02', bump=0.2))
    fr.append(can)
rl = tk.lathe('reel', [(0, 0), (0.08, 0), (0.08, 0.002), (0.02, 0.002), (0.02, 0.014), (0.08, 0.014), (0.08, 0.016), (0, 0.016)], n=28)
tk.rotate(rl, 75, 'X')
tk.move(rl, (0.16, 0.0, 0.09))
tkit.assign(rl, silver)
film = tk.lathe('film', [(0.021, 0.002), (0.062, 0.002), (0.062, 0.014), (0.021, 0.014)], n=28)
tk.rotate(film, 75, 'X')
tk.move(film, (0.16, 0.0, 0.09))
tkit.assign(film, tkit.paint_mat('m2_film', (0.06, 0.035, 0.015), rough=0.2, ao=0.4, var=0.1, bump=0))
fr += [rl, film]
done(tkit.obj_join(fr, 'm2_reels'), 512)
# specimen jars: "squonk tears" (empty, as squonk tears are), a hair tuft, a pickled agropelter kit
jr = []
for k_, (x_, h_) in enumerate(((-0.11, 0.17), (0.0, 0.22), (0.12, 0.15))):
    jar = tk.lathe('jar', [(0, 0), (0.048, 0), (0.052, 0.008), (0.052, h_ - 0.03), (0.042, h_ - 0.012), (0.042, h_), (0, h_)], n=20)
    tk.move(jar, (x_, 0, 0))
    tkit.assign(jar, GLASS)
    lid = tk.lathe('lid', [(0, h_ - 0.006), (0.045, h_ - 0.006), (0.046, h_ + 0.012), (0, h_ + 0.014)], n=20)
    tk.move(lid, (x_, 0, 0))
    tkit.assign(lid, tkit.paint_mat('m2_lid', (0.3, 0.22, 0.1), rough=0.4, metal=1.0, ao=0.5, var=0.3, under='rusty_metal_02', bump=0.2))
    lab = tk.rbox('lab', (0.06, 0.002, 0.04), (x_, -0.052, h_ * 0.45), bevel=0.0, segs=0)
    tkit.assign(lab, cream)
    jr += [jar, lid, lab]
    if k_ == 1:  # the pickled thing: a hunched little agropelter with long arms
        cr = MB([('E', (x_, 0, 0.08), (0.025, 0.02, 0.035)), ('E', (x_, -0.01, 0.125), (0.018, 0.017, 0.017)),
                 ('C', (x_ + 0.02, -0.005, 0.1), (x_ + 0.03, -0.02, 0.05), 0.006), ('C', (x_ - 0.02, -0.005, 0.1), (x_ - 0.03, -0.02, 0.05), 0.006),
                 ('C', (x_ + 0.012, 0, 0.055), (x_ + 0.015, -0.015, 0.02), 0.008), ('C', (x_ - 0.012, 0, 0.055), (x_ - 0.015, -0.015, 0.02), 0.008)], 0.003, 'cr')
        tkit.assign(cr, tkit.paint_mat('m2_pickled', (0.4, 0.33, 0.2), rough=0.3, ao=0.6, var=0.2, var_scale=60, bump=0.6, bump_scale=300))
        jr.append(cr)
        fl_ = tk.lathe('fluid', [(0, 0.006), (0.046, 0.006), (0.046, h_ - 0.05), (0, h_ - 0.05)], n=20)
        tk.move(fl_, (x_, 0, 0))
        tkit.assign(fl_, tkit.glass_mat('glass_fluid', tint=(0.85, 0.75, 0.35), rough=0.1))
        jr.append(fl_)
    if k_ == 2:
        hr_ = MB([('E', (x_, 0, 0.04), (0.03, 0.025, 0.02)), ('E', (x_ + 0.01, 0.005, 0.06), (0.02, 0.02, 0.018))], 0.003, 'tuft')
        tkit.assign(hr_, tkit.paint_mat('m2_hair', (0.09, 0.05, 0.03), rough=0.7))
        jr.append(hr_)
done(tkit.obj_join(jr, 'm2_jars'), 512)

# ------------------------------------------------------------------ export
# each owner's printed cards are their own node (m2_<owner>_lab), placed with their owner
for k, v in LAB.items():
    if v:
        out.append(tkit.obj_join(v, f'm2_{k}_lab'))
print('tris', tkit.tris(out))
tkit.export(out, 'museum2.glb')
# a line-up for the eye: the big pieces in a row, the small ones in front
row = {'m2_pedestal_c': (-4.2, 0), 'm2_pedestal_v': (-3.2, 0), 'm2_pedestal_k': (-2.4, 0), 'm2_skeleton': (-1.2, 0), 'm2_diorama': (0.6, 0),
       'm2_tv': (2.2, 0), 'm2_trapper': (3.6, 0.3), 'm2_map': (5.4, 0.3), 'm2_skull': (-1.0, -1.2), 'm2_vials': (-0.6, -1.2), 'm2_camera': (-0.2, -1.2),
       'm2_reels': (0.2, -1.2), 'm2_jars': (0.6, -1.2)}
own = {'m2_diorama_back': 'm2_diorama', 'm2_diorama_glass': 'm2_diorama', 'm2_hodag': 'm2_diorama', 'm2_tv_screen': 'm2_tv', 'm2_map_print': 'm2_map',
       'm2_skeleton_lab': 'm2_skeleton', 'm2_diorama_lab': 'm2_diorama', 'm2_tv_lab': 'm2_tv', 'm2_map_lab': 'm2_map'}
for o in out:
    k = own.get(o.name, o.name)
    if k in row:
        x, y = row[k]
        o.location = (x, y, 1.2 if k == 'm2_map' else 0)
tkit.preview(os.path.join(B, 'm2_preview.png'), cam=((0.6, -8.5, 2.4), (0.6, 0, 1.0)), res=(2400, 1000), samples=16, lens=35)
