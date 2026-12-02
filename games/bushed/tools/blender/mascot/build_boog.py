# Boog, the roadside giant of Grosnez (and the Boogle Maps mascot): a painted-fibreglass statue, 6.3 m tall, realistic
# low-poly (~14k triangles), built from metaballs (every part is a smooth union of balls, ellipsoids and capsules, carved by negative elements), then
# meshed, decimated, given baked ambient occlusion in its vertex colours and exported as a glb with one material per
# paint colour (skin, nose, cloth, shirt, boot, eye, teeth, mouth, booger, hair, brass).
#
#   blender -b --python tools/blender/mascot/build_boog.py -- public/assets/models/town/boog_statue.glb
#
# Original design: a big round head, tiny black dot eyes close over a big bulbous nose with a green booger on the
# way out, a gap-toothed grin, small round ears, a three-hair tuft, teal work overalls over a cream shirt, boots.
# The left arm points east down the highway (toward Kettle Lake); the right fist rests on his hip.
# Blender is Z up and the figure faces -Y (glTF: +Z forward, Y up). The origin is between the boots, at the soles.
import bpy, bmesh, sys, math, random
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/boog_statue.glb'
RES = 0.045          # metaball meshing resolution (m)
K = 1 / 0.575        # field radius for a visible radius of 1 (threshold 0.6, stiffness 2)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
for m in list(bpy.data.metaballs): bpy.data.metaballs.remove(m)
scn = bpy.context.scene

def V(x, y, z): return Vector((x, y, z))

class MB:
    """one paint colour = one metaball object (separate objects never blend with each other)"""
    def __init__(self, name):
        self.mb = bpy.data.metaballs.new(name)
        self.mb.resolution = RES; self.mb.render_resolution = RES; self.mb.threshold = 0.6
        self.ob = bpy.data.objects.new('mb' + name.capitalize(), self.mb)
        scn.collection.objects.link(self.ob)
        self.name = name
    def ball(self, c, r, neg=False, stiff=2.0):
        e = self.mb.elements.new(type='BALL'); e.co = c; e.radius = r * K; e.stiffness = stiff; e.use_negative = neg; return e
    def ell(self, c, rx, ry, rz, rot=None, neg=False, stiff=2.0):
        e = self.mb.elements.new(type='ELLIPSOID'); e.co = c; e.radius = K; e.size_x, e.size_y, e.size_z = rx, ry, rz
        e.stiffness = stiff; e.use_negative = neg
        if rot is not None: e.rotation = rot
        return e
    def cap(self, a, b, r, neg=False, stiff=2.0):
        a, b = Vector(a), Vector(b)
        d = b - a
        e = self.mb.elements.new(type='CAPSULE'); e.co = (a + b) / 2; e.radius = r * K; e.size_x = d.length / 2
        e.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized()); e.stiffness = stiff; e.use_negative = neg
        return e

def euler_q(x=0, y=0, z=0):
    from mathutils import Euler
    return Euler((x, y, z), 'XYZ').to_quaternion()

# ------------------------------------------------------------------------------------------------ the figure
skin, nose, cloth, shirt, boot, mouth, booger = (MB(n) for n in ('skin', 'nose', 'cloth', 'shirt', 'boot', 'mouth', 'booger'))

# boots: big rounded toes pointing forward (-Y), a heel, a sole lip
for sx in (-1, 1):
    x = 0.58 * sx
    boot.ell(V(x, -0.22, 0.26), 0.42, 0.62, 0.26)
    boot.ell(V(x, 0.18, 0.3), 0.36, 0.36, 0.3)
    boot.ell(V(x + 0.05 * sx, -0.55, 0.24), 0.36, 0.34, 0.22)
    boot.cap(V(x, 0.0, 0.4), V(x, 0.0, 0.72), 0.34)

# legs and hips in the overalls (short and stout), the pear of the body
for sx in (-1, 1):
    cloth.cap(V(0.56 * sx, 0.0, 0.72), V(0.52 * sx, 0.02, 1.55), 0.42)
    cloth.ball(V(0.56 * sx, 0.02, 0.78), 0.45)    # turned-up cuffs
cloth.ell(V(0, 0.02, 1.75), 1.1, 0.88, 0.62)        # hips
cloth.ell(V(0, -0.05, 2.45), 1.42, 1.12, 1.0)       # the pear
cloth.ell(V(0, -0.34, 2.3), 1.12, 0.9, 0.86)        # belly
cloth.ell(V(0, -0.72, 2.95), 0.66, 0.34, 0.6)       # the bib, standing proud of the shirt
cloth.ell(V(0, 0.55, 2.95), 0.78, 0.32, 0.48)       # the back panel
# straps over the shoulders (front bib corners -> over the top -> down the back)
for sx in (-1, 1):
    cloth.cap(V(0.48 * sx, -0.86, 3.32), V(0.7 * sx, -0.5, 3.86), 0.12)
    cloth.cap(V(0.7 * sx, -0.5, 3.86), V(0.78 * sx, 0.15, 3.96), 0.12)
    cloth.cap(V(0.78 * sx, 0.15, 3.96), V(0.55 * sx, 0.62, 3.3), 0.12)
# hip pocket flap lines carved in
cloth.cap(V(-0.3, -1.08, 2.6), V(0.3, -1.08, 2.6), 0.045, neg=True)

# shirt: chest and shoulders above the bib, short rolled sleeves
shirt.ell(V(0, -0.02, 3.28), 1.24, 0.98, 0.78)
for sx in (-1, 1):
    shirt.ball(V(1.06 * sx, 0.02, 3.42), 0.5)
shirt.cap(V(1.22, -0.06, 3.5), V(1.5, -0.16, 3.62), 0.46)     # left sleeve (the pointing arm)
shirt.cap(V(-1.2, 0.0, 3.36), V(-1.42, 0.08, 3.08), 0.46)     # right sleeve

# the head: very round, a touch heavier at the jowls; small round ears set low
HC = V(0, -0.06, 4.95)
skin.ball(HC, 1.3)
skin.ell(HC + V(0, -0.1, -0.38), 1.18, 1.04, 0.86)
skin.cap(V(0, 0.05, 3.7), V(0, 0.0, 4.2), 0.62)      # neck (mostly hidden)
for sx in (-1, 1):
    skin.ell(V(1.27 * sx, 0.06, 4.88), 0.17, 0.3, 0.36, rot=euler_q(0, 0, -0.25 * sx))
    skin.ell(V(1.36 * sx, 0.02, 4.86), 0.1, 0.18, 0.22, neg=True)   # the ear's bowl
# cheeks pushed up by the grin
for sx in (-1, 1):
    skin.ell(V(0.62 * sx, -1.0, 4.52), 0.34, 0.22, 0.26)
# the grin: carved across the lower face (a smile arc of negative capsules), lips rolled at the corners
arc = [(-0.6, 4.46), (-0.32, 4.3), (0.0, 4.25), (0.32, 4.3), (0.6, 4.46)]
def face_y(x, z, inset=0.0):
    # where the head surface is in front at (x, z) (the ball, near enough for placing features)
    d2 = 1.3 ** 2 - x * x - (z - HC.z) ** 2
    return HC.y - math.sqrt(max(0.05, d2)) + inset
for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
    skin.cap(V(x0, face_y(x0, z0, -0.05), z0), V(x1, face_y(x1, z1, -0.05), z1), 0.16, neg=True)
for sx in (-1, 1):
    skin.ball(V(0.66 * sx, face_y(0.66, 4.5, 0.06), 4.5), 0.09)    # dimples' rolls
# the mouth's inside (dark), behind the carve
for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
    mouth.cap(V(x0 * 0.94, face_y(x0, z0, 0.12), z0 - 0.02), V(x1 * 0.94, face_y(x1, z1, 0.12), z1 - 0.02), 0.15)

# the nose: big, bulbous, a little upturned, with nostril wings and two dark nostrils
NC = V(0, face_y(0, 4.74, -0.2), 4.74)
nose.ball(NC, 0.37)
nose.ball(NC + V(0, 0.12, 0.24), 0.21)     # the bridge, into the face
for sx in (-1, 1):
    nose.ball(NC + V(0.24 * sx, 0.1, -0.11), 0.19)
    nose.ell(NC + V(0.13 * sx, -0.12, -0.29), 0.08, 0.07, 0.09, neg=True)   # nostrils
# the booger: out of the left nostril, a glossy drip over the lip; a crust in the right one
B0 = NC + V(0.13, -0.11, -0.3)
booger.ball(B0, 0.075)
booger.cap(B0, B0 + V(0.01, -0.05, -0.22), 0.065)
booger.ball(B0 + V(0.02, -0.07, -0.3), 0.105)
booger.ball(NC + V(-0.14, -0.15, -0.28), 0.055)

# arms: the left one points east (+X), finger out; the right fist on the hip
SHL, ELL, HL = V(1.42, -0.12, 3.6), V(2.25, -0.36, 3.95), V(2.98, -0.6, 4.22)
skin.cap(SHL, ELL, 0.37); skin.cap(ELL, HL, 0.32); skin.ball(ELL, 0.34)
skin.ell(HL + V(0.1, -0.02, 0.02), 0.32, 0.24, 0.27, rot=euler_q(0, -0.35, -0.3))           # palm
fdir = (V(0.92, -0.22, 0.32)).normalized()
skin.cap(HL + V(0.28, -0.08, 0.12), HL + V(0.28, -0.08, 0.12) + fdir * 0.42, 0.095)          # index finger
for k, dz in enumerate((-0.02, -0.13, -0.23)):
    skin.ball(HL + V(0.28, -0.2 + 0.02 * k, dz), 0.1)                                           # curled fingers
skin.cap(HL + V(0.05, -0.2, 0.18), HL + V(0.22, -0.3, 0.24), 0.085)                         # thumb
SHR, ELR, HR = V(-1.38, 0.0, 3.4), V(-2.05, 0.22, 2.68), V(-1.5, -0.12, 2.1)
skin.cap(SHR, ELR, 0.37); skin.cap(ELR, HR, 0.32); skin.ball(ELR, 0.34)
skin.ell(HR + V(-0.05, -0.05, 0), 0.3, 0.27, 0.27)                                            # fist
for k in range(3):
    skin.ball(HR + V(0.12 - 0.02 * k, -0.24, 0.12 - 0.11 * k), 0.09)                            # knuckles

# ------------------------------------------------------------------------------------------------ meshing
dg = bpy.context.evaluated_depsgraph_get()
parts = []
for P in (skin, nose, cloth, shirt, boot, mouth, booger):
    me = bpy.data.meshes.new_from_object(P.ob.evaluated_get(dg))
    me.name = P.name
    ob = bpy.data.objects.new(P.name, me)
    scn.collection.objects.link(ob)
    bpy.data.objects.remove(P.ob)
    parts.append(ob)

def select_only(o):
    for x in scn.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o

def finish(o, ratio):
    select_only(o)
    if ratio < 1:
        m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = ratio
        bpy.ops.object.modifier_apply(modifier='dec')
    m = o.modifiers.new('sm', 'SMOOTH'); m.factor = 0.25; m.iterations = 1
    bpy.ops.object.modifier_apply(modifier='sm')
    for p in o.data.polygons: p.use_smooth = True

# realistic low-poly (the game's style): ~14k triangles for the whole statue, facets allowed to show a little
for o in parts:
    finish(o, {'skin': 0.075, 'cloth': 0.07, 'shirt': 0.09, 'boot': 0.12, 'nose': 0.16, 'mouth': 0.14, 'booger': 0.45}[o.name])

# ------------------------------------------------------------------------------------------------ the real face
# features sit on the meshed surface (the blended metaballs bulge past the ideal sphere): cast rays at the face
skin_ob = next(o for o in parts if o.name == 'skin')
_bm = bmesh.new(); _bm.from_mesh(skin_ob.data); _face_bvh = BVHTree.FromBMesh(_bm)
def surf(x, z, inset=0.0):
    hit, n, _, _ = _face_bvh.ray_cast(Vector((x, -6.0, z)), Vector((0, 1, 0)), 12.0)
    if hit is None: return V(x, face_y(x, z, inset), z), Vector((0, -1, 0))
    return hit + n * (-inset), n
def top_of_head(x, y):
    hit, n, _, _ = _face_bvh.ray_cast(Vector((x, y, 9.0)), Vector((0, 0, -1)), 6.0)
    return hit if hit is not None else HC + V(x, y, 1.28)

# ------------------------------------------------------------------------------------------------ hard parts
def rounded_block(name, c, w, d, h, bevel, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    o = bpy.context.active_object; o.name = name
    o.scale = (w, d, h)
    if rot: o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    m = o.modifiers.new('bv', 'BEVEL'); m.width = bevel; m.segments = 3; m.limit_method = 'NONE'
    bpy.ops.object.modifier_apply(modifier='bv')
    for p in o.data.polygons: p.use_smooth = True
    return o

# teeth: two big front teeth with a gap you could post a letter through, smaller ones beside them
teeth = []
for sx, w, h, x in ((-1, 0.17, 0.2, 0.13), (1, 0.17, 0.2, 0.13), (-1, 0.13, 0.13, 0.37), (1, 0.13, 0.13, 0.37)):
    X = x * sx
    z = 4.36 if x < 0.2 else 4.39
    t = rounded_block('teeth', V(X, face_y(X, z, 0.04), z - h * 0.35), w, 0.07, h, 0.025, rot=(0.15, 0, -0.08 * sx * (1 if x > 0.2 else 0.4)))
    teeth.append(t)
# the dot eyes: small, black, glossy beads set close over the nose
eyes = []
for sx in (-1, 1):
    x, z = 0.37 * sx, 5.33
    p, n = surf(x, z, 0.045)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, segments=12, ring_count=8, location=p)
    e = bpy.context.active_object; e.name = 'eye'; e.scale = (1, 0.75, 1.12)
    bpy.ops.object.transform_apply(scale=True)
    for q in e.data.polygons: q.use_smooth = True
    eyes.append(e)
    # the painted glint: a little cream bead high on the inside of each eye
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.028, segments=10, ring_count=6, location=p + V(-0.035 * sx, -0.07, 0.045))
    gl = bpy.context.active_object; gl.name = 'teeth'
    eyes.append(gl)
# brows and the three-hair tuft: curves with a round bevel
def tube(name, pts, r):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 1; cu.resolution_u = 6
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    # taper toward the tip
    sp.bezier_points[-1].radius = 0.35
    ob = bpy.data.objects.new(name, cu); scn.collection.objects.link(ob)
    select_only(ob); bpy.ops.object.convert(target='MESH')
    ob = bpy.context.active_object; ob.name = name
    for p in ob.data.polygons: p.use_smooth = True
    return ob
hair = []
for sx in (-1, 1):
    x0, x1 = 0.17 * sx, 0.5 * sx
    pts = [surf(x0, 5.5 + (0.04 if sx < 0 else 0), -0.02)[0], surf((x0 + x1) / 2, 5.58, -0.025)[0], surf(x1, 5.5, -0.02)[0]]
    hair.append(tube('hair', pts, 0.05))
for dx, h, c in ((-0.12, 0.55, -0.3), (0.0, 0.72, 0.1), (0.14, 0.5, 0.34)):
    top = top_of_head(dx, -0.02) - V(0, 0, 0.05)
    hair.append(tube('hair', [top, top + V(c * 0.25, 0.02, h * 0.55), top + V(c, 0.08, h)], 0.06))
# brass buttons on the bib straps
brass = []
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=0.06, vertices=20, location=V(0.47 * sx, -0.95, 3.3), rotation=(math.pi / 2 - 0.35, 0, 0))
    b = bpy.context.active_object; b.name = 'brass'
    m = b.modifiers.new('bv', 'BEVEL'); m.width = 0.02; m.segments = 2; m.limit_method = 'NONE'
    bpy.ops.object.modifier_apply(modifier='bv')
    for p in b.data.polygons: p.use_smooth = True
    brass.append(b)

# ------------------------------------------------------------------------------------------------ join per material
groups = {}
for o in parts + teeth + eyes + hair + brass:
    groups.setdefault(o.name.split('.')[0], []).append(o)
final = []
for name, obs in groups.items():
    select_only(obs[0])
    for o in obs[1:]: o.select_set(True)
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.active_object; o.name = name; o.data.name = name
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    o.data.materials.clear(); o.data.materials.append(mat)
    final.append(o)

# ------------------------------------------------------------------------------------------------ baked AO -> vertex colours
# every vertex looks out over its hemisphere: what fraction of rays escape the whole statue
bm_all = bmesh.new()
for o in final:
    t = o.data.copy(); t.transform(o.matrix_world); bm_all.from_mesh(t); bpy.data.meshes.remove(t)
bvh = BVHTree.FromBMesh(bm_all)
rnd = random.Random(7)
dirs = []
while len(dirs) < 48:
    v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
    if 0.05 < v.length <= 1: dirs.append(v.normalized())
for o in final:
    me = o.data
    me.calc_normals_split() if hasattr(me, 'calc_normals_split') else None
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    mw = o.matrix_world
    for v in me.vertices:
        p = mw @ v.co; n = (mw.to_3x3() @ v.normal).normalized()
        hit = tot = 0.0
        for d in dirs:
            c = d.dot(n)
            if c <= 0.02: continue
            loc, _, _, dist = bvh.ray_cast(p + n * 0.012, d, 1.6)
            tot += c
            if loc is not None: hit += c * (1 - (dist / 1.6) ** 2)
        ao = 1 - (hit / tot if tot else 0)
        # a little cavity darkening toward the ground, lighter toward the sky (painted statues weather this way)
        sky = 0.92 + 0.08 * max(0.0, n.z)
        k = max(0.18, min(1.0, (0.25 + 0.75 * ao) * sky))
        ca.data[v.index].color = (k, k, k, 1.0)
bm_all.free(); _bm.free()

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in final)
print('[boog] parts', [o.name for o in final], 'tris', tris)
bounds = [o.matrix_world @ Vector(c) for o in final for c in o.bound_box]
print('[boog] bounds', [round(min(b[i] for b in bounds), 2) for i in range(3)], [round(max(b[i] for b in bounds), 2) for i in range(3)])

for x in scn.objects: x.select_set(x in final)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                          export_attributes=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
print('[boog] wrote', OUT)
