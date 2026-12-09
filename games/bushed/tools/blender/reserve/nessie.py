# r11-world: NESSIE OF LAC DES BRUMES, an original lake cryptid for BUSHED: a long-necked lake sturgeon. Faceted
# low-poly (GG facet budget, ~1.6k tris), flat-shaded, built straight at its final resolution from lofted rings (no
# decimation), rigged on a 13-bone chain (snout to tail tip, four flippers) with weights computed here, and wearing
# one 1024 px baked texture: wet olive-brown hide with fine pebbled skin, darker dorsal blotches, a pale belly and
# throat, rows of bony ivory scutes down the neck and back and along the flanks, weed-green algae in the hollows,
# small amber eyes and four barbels under the shovel snout (a sturgeon's), AO baked in.
#
#   /usr/local/bin/blender -b -P tools/blender/reserve/nessie.py
# writes public/assets/models/reserve/nessie.glb (+ _build/nessie_col.png). Blender: forward -Y, up +Z (glTF: +Z
# forward, +Y up). The waterline is z = 0: the body floats with the two humps of its back just out of the water.
import bpy, bmesh, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(GAME, 'public', 'assets', 'models', 'reserve', 'nessie.glb')
BUILD = os.path.join(HERE, '_build')
TEX = 1024
os.makedirs(BUILD, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ------------------------------------------------------------------------------------------------ the spine
# chain points (y, z), snout tip to tail tip; bones run between consecutive points
CHAIN = [(-3.55, 3.78), (-2.45, 4.02), (-1.95, 3.72), (-1.62, 3.0), (-1.42, 2.0), (-0.92, 0.92), (-0.2, 0.0),
         (2.8, -0.3), (5.6, -0.38), (8.0, -0.44), (10.7, -0.42)]
BONES = ['head', 'neck4', 'neck3', 'neck2', 'neck1', 'neck0', 'chest', 'hips', 'tail0', 'tail1']


def V(x, y, z):
    return Vector((x, y, z))


def ring_frame(t):
    """side (x) and up axes for a ring whose path tangent is t (in the yz plane, x is always 'side')"""
    side = V(1, 0, 0)
    up = t.cross(side).normalized()
    if up.z < 0:
        up = -up
    return side, up


def loft(bm, path, radii, seg, cap0=True, cap1=True, top=None, shift=None):
    """rings of `seg` verts along `path` (list of Vector) with radii (rx, rup, rdown); top(i, a) bulges the upper half;
    returns rings (lists of BMVerts)"""
    rings = []
    n = len(path)
    for i, p in enumerate(path):
        t = (path[min(n - 1, i + 1)] - path[max(0, i - 1)]).normalized()
        side, up = ring_frame(t)
        rx, ru, rd = radii[i]
        ring = []
        for k in range(seg):
            a = (k + 0.5) / seg * math.tau
            c, s = math.cos(a), math.sin(a)
            r_up = ru if s > 0 else rd
            o = side * (c * rx) + up * (s * r_up)
            if top and s > 0:
                o += up * top(i, s)
            ring.append(bm.verts.new(p + o))
        rings.append(ring)
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if cap0:
        c = bm.verts.new(path[0] + (path[0] - path[1]).normalized() * 0.02)
        for k in range(seg):
            bm.faces.new((rings[0][(k + 1) % seg], rings[0][k], c))
    if cap1:
        c = bm.verts.new(path[-1] + (path[-1] - path[-2]).normalized() * 0.02)
        for k in range(seg):
            bm.faces.new((rings[-1][k], rings[-1][(k + 1) % seg], c))
    return rings


def new_obj(name, bm, mat_index=0):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.material_index = mat_index
        p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


def catmull(pts, n):
    """n points along a Catmull-Rom curve through pts (Vectors)"""
    out = []
    m = len(pts)
    for j in range(n):
        u = j / (n - 1) * (m - 1)
        i = min(m - 2, int(u)); t = u - i
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(m - 1, i + 2)]
        t2, t3 = t * t, t * t * t
        out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return out


def lerp(a, b, t):
    return a + (b - a) * t


parts = []
# ---- the body + tail: one loft from the chest (where the neck leaves) to the tail tip, two humps on the back
body_pts = catmull([V(0, -0.55, -0.05), V(0, 0.6, -0.18), V(0, 2.0, -0.28), V(0, 3.6, -0.32), V(0, 5.2, -0.36),
                    V(0, 6.8, -0.4), V(0, 8.4, -0.43), V(0, 10.7, -0.42)], 15)
prof = []
for i, p in enumerate(body_pts):
    y = p.y
    # half width, half height up, half height down: a deep, barrel body that tapers into a long tail
    w = 1.12 * math.exp(-((y - 2.4) / 3.6) ** 2) + 0.06
    up = 0.62 * math.exp(-((y - 2.4) / 3.9) ** 2) + 0.06
    dn = 0.9 * math.exp(-((y - 2.2) / 3.4) ** 2) + 0.06
    if y < 0:
        w, up, dn = lerp(0.62, w, 1 + y / 0.55), lerp(0.55, up, 1 + y / 0.55), lerp(0.6, dn, 1 + y / 0.55)
    prof.append((w, up, dn))


def humps(i, s):
    y = body_pts[i].y
    h = 0.42 * math.exp(-((y - 1.2) / 0.85) ** 2) + 0.36 * math.exp(-((y - 4.1) / 0.95) ** 2)
    return h * s ** 2.5


bm = bmesh.new()
loft(bm, body_pts, prof, 12, top=humps)
parts.append(new_obj('body', bm))

# ---- the neck: from inside the chest, up in an S and forward to the head
neck_pts = catmull([V(0, 0.4, -0.2), V(0, -0.35, 0.15), V(0, -0.92, 0.92), V(0, -1.42, 2.0), V(0, -1.62, 3.0),
                    V(0, -1.95, 3.72), V(0, -2.45, 4.02)], 12)
nprof = []
for i, p in enumerate(neck_pts):
    t = i / (len(neck_pts) - 1)
    r = lerp(0.7, 0.27, t ** 0.7)
    nprof.append((r * 1.02, r * 0.98, r * 1.04))
bm = bmesh.new()
loft(bm, neck_pts, nprof, 10, cap0=False, cap1=False)
parts.append(new_obj('neck', bm))

# ---- the head: a sturgeon's: broad, flat, bony on top, a long shovel snout; the mouth underneath
head_pts = [V(0, -2.3, 4.0), V(0, -2.58, 4.05), V(0, -2.9, 4.02), V(0, -3.22, 3.94), V(0, -3.5, 3.84), V(0, -3.78, 3.74)]
hprof = [(0.3, 0.29, 0.29), (0.4, 0.31, 0.3), (0.41, 0.26, 0.28), (0.34, 0.18, 0.2), (0.21, 0.11, 0.12), (0.06, 0.04, 0.04)]
bm = bmesh.new()
loft(bm, head_pts, hprof, 10, cap0=True, cap1=True)
# a bony brow ridge over each eye
for sx in (1, -1):
    ridge = [V(sx * 0.24, -2.42, 4.27), V(sx * 0.27, -2.75, 4.25), V(sx * 0.19, -3.1, 4.1)]
    loft(bm, ridge, [(0.05, 0.035, 0.02)] * 3, 4)
parts.append(new_obj('head', bm))

# ---- the lips (a dark slit under the snout) and four barbels hanging in front of it
bm = bmesh.new()
loft(bm, [V(0, -2.9, 3.74), V(0, -3.04, 3.72), V(0, -3.16, 3.71)], [(0.12, 0.025, 0.02), (0.14, 0.028, 0.02), (0.09, 0.024, 0.02)], 6)
for sx in (0.13, 0.05, -0.05, -0.13):
    b = [V(sx, -3.34, 3.72), V(sx * 1.1, -3.37, 3.58), V(sx * 1.2, -3.35, 3.44)]
    loft(bm, b, [(0.018, 0.018, 0.018), (0.013, 0.013, 0.013), (0.007, 0.007, 0.007)], 4)
parts.append(new_obj('mouth', bm, 2))

# ---- eyes: small amber beads set under the brow
bm = bmesh.new()
for sx in (1, -1):
    bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=0.055,
                              matrix=Matrix.Translation(V(sx * 0.33, -2.74, 4.13)))
parts.append(new_obj('eyes', bm, 3))

# ---- flippers: flat paddles, front pair broad, hind pair smaller
bm = bmesh.new()
for sx in (1, -1):
    for (root, tip, L, W) in (((0.95, 0.5, -0.62), (2.55, 1.45, -0.95), 1.0, 0.55), ((0.8, 4.6, -0.6), (2.0, 5.6, -0.85), 1.0, 0.42)):
        r = V(sx * root[0], root[1], root[2]); t = V(sx * tip[0], tip[1], tip[2])
        pts = [r.lerp(t, u) for u in (0.0, 0.35, 0.7, 1.0)]
        wid = [W * 0.7, W, W * 0.8, W * 0.25]
        # a flattened ring: wide in the horizontal, thin vertically
        for i in range(len(pts)):
            pass
        rings = []
        d = (t - r).normalized()
        side = d.cross(V(0, 0, 1)).normalized()
        for i, p in enumerate(pts):
            ring = []
            for k in range(6):
                a = (k + 0.5) / 6 * math.tau
                o = side * (math.cos(a) * wid[i] * 0.5) + V(0, 0, 1) * (math.sin(a) * (0.09 if i < 3 else 0.04))
                ring.append(bm.verts.new(p + o))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for k in range(6):
                bm.faces.new((rings[i][k], rings[i][(k + 1) % 6], rings[i + 1][(k + 1) % 6], rings[i + 1][k]))
        tipv = bm.verts.new(t + d * 0.12)
        for k in range(6):
            bm.faces.new((rings[-1][k], rings[-1][(k + 1) % 6], tipv))
parts.append(new_obj('flippers', bm))

# ---- the tail fin: a sturgeon's heterocercal fin (the upper lobe long and swept up), and a low dorsal fin
bm = bmesh.new()
fin = [V(0, 9.6, -0.32), V(0, 11.9, 0.55), V(0, 11.2, -0.42), V(0, 11.6, -1.0), V(0, 9.9, -0.55)]
thick = 0.05
vs_l = [bm.verts.new(p + V(thick, 0, 0)) for p in fin]
vs_r = [bm.verts.new(p + V(-thick, 0, 0)) for p in fin]
bm.faces.new(vs_l); bm.faces.new(list(reversed(vs_r)))
for k in range(len(fin)):
    k2 = (k + 1) % len(fin)
    bm.faces.new((vs_l[k], vs_r[k], vs_r[k2], vs_l[k2]))
dfin = [V(0, 6.0, 0.15), V(0, 7.0, 0.55), V(0, 7.6, 0.05)]
vl = [bm.verts.new(p + V(0.04, 0, 0)) for p in dfin]; vr = [bm.verts.new(p + V(-0.04, 0, 0)) for p in dfin]
bm.faces.new(vl); bm.faces.new(list(reversed(vr)))
for k in range(3):
    k2 = (k + 1) % 3
    bm.faces.new((vl[k], vr[k], vr[k2], vl[k2]))
parts.append(new_obj('fins', bm))

# ---- scutes: rows of bony plates (four-sided pyramids) down the neck and back, and along each flank
bm = bmesh.new()


def surface_point(objs, origin, direction):
    best = None
    for o in objs:
        ok, loc, nrm, idx = o.ray_cast(origin, direction)
        if ok and (best is None or (loc - origin).length < (best[0] - origin).length):
            best = (loc, nrm)
    return best


bpy.context.view_layer.update()
hits = [parts[0], parts[1]]
scute_pts = []
for p in catmull([V(0, -2.2, 4.1), V(0, -1.75, 3.6), V(0, -1.5, 2.6), V(0, -1.2, 1.5), V(0, -0.6, 0.6), V(0, 0.5, 0.3),
                  V(0, 1.2, 0.5), V(0, 2.6, 0.3), V(0, 4.1, 0.4), V(0, 5.6, 0.1), V(0, 7.2, -0.1), V(0, 9.0, -0.25)], 26):
    scute_pts.append((p + V(0, 0, 3.0), V(0, 0, -1), 0.11))
for sx in (1, -1):
    for y in np.linspace(0.2, 8.6, 13):
        scute_pts.append((V(sx * 3.0, float(y), -0.05), V(-sx, 0, -0.05).normalized(), 0.085))
for (o, d, s) in scute_pts:
    h = surface_point(hits, o, d)
    if not h:
        continue
    loc, nrm = h
    nrm = nrm.normalized()
    t = nrm.cross(V(1, 0, 0) if abs(nrm.x) < 0.9 else V(0, 1, 0)).normalized()
    b = nrm.cross(t)
    base = [bm.verts.new(loc + (t * math.cos(a) + b * math.sin(a)) * s - nrm * 0.02) for a in (0.3, 0.3 + math.pi / 2, 0.3 + math.pi, 0.3 + 1.5 * math.pi)]
    apex = bm.verts.new(loc + nrm * s * 0.9)
    for k in range(4):
        bm.faces.new((base[k], base[(k + 1) % 4], apex))
parts.append(new_obj('scutes', bm, 1))

# ------------------------------------------------------------------------------------------------ join, UVs
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.name = 'nessie'
bm = bmesh.new(); bm.from_mesh(ob.data)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(ob.data); bm.free()
ob.data.calc_loop_triangles()
NT = len(ob.data.loop_triangles)
print('TRIS', NT)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(32), island_margin=0.003, area_weight=0.0)
bpy.ops.uv.pack_islands(rotate=True, margin=0.003, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------------------------------------------------------ the skin (baked)
img = bpy.data.images.new('nessie_col', TEX, TEX, alpha=False, float_buffer=True)
aoimg = bpy.data.images.new('nessie_ao', TEX, TEX, alpha=False, float_buffer=True)


def skin_material(name, kind):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission')
    L.new(em.outputs[0], out.inputs['Surface'])
    tc = N.new('ShaderNodeTexCoord'); geo = N.new('ShaderNodeNewGeometry')
    tex = N.new('ShaderNodeTexImage'); tex.image = img; nt.nodes.active = tex

    def col(rgb):
        c = N.new('ShaderNodeRGB'); c.outputs[0].default_value = (*rgb, 1); return c.outputs[0]

    def mixc(a, b, f):
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        L.new(f, mx.inputs['Factor']); L.new(a, mx.inputs[6]); L.new(b, mx.inputs[7]); return mx.outputs[2]

    def noise(scale, detail=4, rough=0.55, src=None):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        L.new(src or tc.outputs['Object'], n.inputs['Vector']); return n.outputs['Fac']

    def ramp(fac, a, b):
        r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = a; r.inputs['From Max'].default_value = b
        L.new(fac, r.inputs['Value']); return r.outputs['Result']

    if kind == 'eye':
        L.new(col((0.32, 0.17, 0.03)), em.inputs['Color']); return m
    if kind == 'mouth':
        L.new(col((0.07, 0.04, 0.035)), em.inputs['Color']); return m
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sep.inputs[0])
    belly = ramp(sep.outputs['Z'], -0.35, -0.8)          # faces looking down: pale belly and throat
    blot = ramp(noise(1.4, 3, 0.5), 0.42, 0.62)           # big dorsal blotches
    fine = noise(9.0, 5, 0.7)                              # mottling
    vor = N.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 34.0
    L.new(tc.outputs['Object'], vor.inputs['Vector'])
    peb = ramp(vor.outputs['Distance'], 0.0, 0.09)         # pebbled skin: dark seams between tiny scales
    algae = ramp(noise(2.6, 4, 0.6), 0.55, 0.72)
    if kind == 'scute':
        base = mixc(col((0.16, 0.14, 0.095)), col((0.3, 0.27, 0.19)), ramp(fine, 0.3, 0.7))
        tipdark = ramp(sep.outputs['Z'], 0.6, 1.0)
        c = mixc(base, col((0.07, 0.06, 0.04)), tipdark)
        L.new(c, em.inputs['Color']); return m
    dorsal = mixc(col((0.032, 0.034, 0.022)), col((0.07, 0.065, 0.04)), ramp(fine, 0.25, 0.75))
    dorsal = mixc(dorsal, col((0.016, 0.015, 0.011)), blot)
    flank = mixc(dorsal, col((0.12, 0.1, 0.065)), ramp(sep.outputs['Z'], 0.2, -0.25))
    c = mixc(flank, mixc(col((0.2, 0.18, 0.13)), col((0.3, 0.27, 0.2)), ramp(fine, 0.3, 0.7)), belly)
    c = mixc(c, col((0.035, 0.06, 0.018)), N.new('ShaderNodeMath').outputs[0])  # placeholder replaced below
    mul = c.node
    # algae: weed-green film on the upper body where the noise pools, never on the belly
    am = N.new('ShaderNodeMath'); am.operation = 'MULTIPLY'
    L.new(algae, am.inputs[0])
    up = ramp(sep.outputs['Z'], 0.0, 0.6); L.new(up, am.inputs[1])
    am2 = N.new('ShaderNodeMath'); am2.operation = 'MULTIPLY'; am2.inputs[1].default_value = 0.55
    L.new(am.outputs[0], am2.inputs[0])
    L.new(am2.outputs[0], mul.inputs['Factor'])
    # the pebble seams darken everything a little
    seam = N.new('ShaderNodeMix'); seam.data_type = 'RGBA'; seam.blend_type = 'MULTIPLY'
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(peb, inv.inputs[1])
    f2 = N.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; f2.inputs[1].default_value = 0.45; L.new(inv.outputs[0], f2.inputs[0])
    L.new(f2.outputs[0], seam.inputs['Factor']); L.new(c, seam.inputs[6]); seam.inputs[7].default_value = (0.35, 0.32, 0.27, 1)
    L.new(seam.outputs[2], em.inputs['Color'])
    return m


mats = [skin_material('Skin', 'skin'), skin_material('Scute', 'scute'), skin_material('Mouth', 'mouth'), skin_material('Eye', 'eye')]
ob.data.materials.clear()
for m in mats:
    ob.data.materials.append(m)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
sc.render.bake.margin = 6
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.object.bake(type='EMIT', margin=6, target='IMAGE_TEXTURES')
colpx = np.array(img.pixels[:], np.float32).reshape(TEX, TEX, 4)[..., :3]
# ambient occlusion on the creature itself
for m in mats:
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.image = aoimg
sc.cycles.samples = 48
world = bpy.data.worlds.new('w'); sc.world = world
bpy.ops.object.bake(type='AO', margin=6, target='IMAGE_TEXTURES')
ao = np.array(aoimg.pixels[:], np.float32).reshape(TEX, TEX, 4)[..., 0]
rgb = colpx * (0.45 + 0.55 * np.clip(ao, 0, 1))[..., None]


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


final = bpy.data.images.new('nessie_tex', TEX, TEX, alpha=False)
px = np.ones((TEX, TEX, 4), np.float32); px[..., :3] = to_srgb(rgb)
final.pixels[:] = px.ravel()
final.filepath_raw = os.path.join(BUILD, 'nessie_col.png'); final.file_format = 'PNG'; final.save()

# one plain material for the export: the baked colour, wet (low roughness) and not metal
gm = bpy.data.materials.new('nessie'); gm.use_nodes = True
bsdf = gm.node_tree.nodes['Principled BSDF']
ti = gm.node_tree.nodes.new('ShaderNodeTexImage'); ti.image = final
gm.node_tree.links.new(ti.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.38
ob.data.materials.clear(); ob.data.materials.append(gm)
for p in ob.data.polygons:
    p.material_index = 0

# ------------------------------------------------------------------------------------------------ the rig
arm_data = bpy.data.armatures.new('nessie_rig')
arm = bpy.data.objects.new('nessie_rig', arm_data)
sc.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm_data.edit_bones
P = [V(0, y, z) for (y, z) in CHAIN]
root = eb.new('root'); root.head = V(0, 2.8, -0.3); root.tail = V(0, 2.8, 0.4)
# forward chain from the body centre: chest (centre -> neck base), neck0..4, head; backward: hips, tail0, tail1
fw = [('chest', 7, 6), ('neck0', 6, 5), ('neck1', 5, 4), ('neck2', 4, 3), ('neck3', 3, 2), ('neck4', 2, 1), ('head', 1, 0)]
prev = root
for nm, a, b in fw:
    e = eb.new(nm); e.head = P[a]; e.tail = P[b]; e.parent = prev; prev = e
bw = [('hips', 7, 8), ('tail0', 8, 9), ('tail1', 9, 10)]
prev = root
for nm, a, b in bw:
    e = eb.new(nm); e.head = P[a]; e.tail = P[b]; e.parent = prev; prev = e
FINS = {'finFL': ((0.95, 0.5, -0.62), (2.55, 1.45, -0.95)), 'finFR': ((-0.95, 0.5, -0.62), (-2.55, 1.45, -0.95)),
        'finBL': ((0.8, 4.6, -0.6), (2.0, 5.6, -0.85)), 'finBR': ((-0.8, 4.6, -0.6), (-2.0, 5.6, -0.85))}
for nm, (h, t) in FINS.items():
    e = eb.new(nm); e.head = V(*h); e.tail = V(*t); e.parent = eb['root']
bpy.ops.object.mode_set(mode='OBJECT')

# weights: nearest point on the chain (segments snout -> tail), blended over joints; fins rigid on their bones
SEG_BONE = ['head', 'neck4', 'neck3', 'neck2', 'neck1', 'neck0', 'chest', 'hips', 'tail0', 'tail1']
groups = {n: ob.vertex_groups.new(name=n) for n in SEG_BONE + list(FINS)}
seg = [(P[i], P[i + 1]) for i in range(len(P) - 1)]
ob.modifiers.new('arm', 'ARMATURE').object = arm
ob.parent = arm


def nearest_seg(c):
    best = None
    for i, (a, b) in enumerate(seg):
        ab = b - a; t = max(0.0, min(1.0, (c - a).dot(ab) / ab.length_squared))
        d = (a + ab * t - c).length
        if best is None or d < best[0]:
            best = (d, i, t)
    return best


fin_side = lambda c: None  # noqa: E731
for v in ob.data.vertices:
    c = v.co
    # flippers: far out to the side below the waterline
    if abs(c.x) > 0.98 and c.z < -0.45 and (0.3 < c.y < 2.2 or 4.4 < c.y < 6.0):
        nm = ('finF' if c.y < 3 else 'finB') + ('L' if c.x > 0 else 'R')
        groups[nm].add([v.index], 1.0, 'REPLACE'); continue
    d, i, t = nearest_seg(c)
    L_ = (seg[i][1] - seg[i][0]).length
    blend = min(0.5, 0.35 / L_)
    w = {SEG_BONE[i]: 1.0}
    if t < blend and i > 0:
        k = 0.5 * (1 - t / blend); w = {SEG_BONE[i]: 1 - k, SEG_BONE[i - 1]: k}
    elif t > 1 - blend and i < len(seg) - 1:
        k = 0.5 * (1 - (1 - t) / blend); w = {SEG_BONE[i]: 1 - k, SEG_BONE[i + 1]: k}
    for n, ww in w.items():
        groups[n].add([v.index], ww, 'REPLACE')

# ------------------------------------------------------------------------------------------------ export
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
                          export_animations=False, export_skins=True, export_image_format='WEBP', export_image_quality=90,
                          export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT',
                          export_cameras=False, export_lights=False, export_morph=False)
print('NESSIE', NT, 'tris', os.path.getsize(OUT) // 1024, 'KB', round(time.time() - T0, 1), 's')
