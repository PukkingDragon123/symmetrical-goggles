# BUSHED's player vehicle (round 7): public/assets/vehicles/pickup.glb + pickup.json.
#
# Base model: "Lightbody Lifted '85 - Low poly model" by DanielZhabotinsky on Sketchfab, CC BY 4.0
#   https://sketchfab.com/3d-models/67beae18c3d24be68f9c8f0ec382d8e3   (credited in CREDITS.md and ATTRIBUTION.json)
# fetched with the Sketchfab download API (`GET /v3/models/<uid>/download`, the glb archive) and reworked here:
#   * re-framed for three.js (faces +Z, driver on +X, ground at y = 0), transforms applied, the Sketchfab empties gone
#   * the driver's door cut out of the body shell (with its glass and door card) and hinged; hood, tailgate, winch
#     bumper, wheels and steering wheel get real pivots; the lamps are split per lamp so each one can glow or break
#   * the badges and the numberplate atlas are dropped (no real or look-alike brands); a blank plate takes the plate's
#     place (the game paints it)
#   * logging kit: four bed stakes in the stake pockets, two steel log bunks across the bed, a winch on the bed's front wall
#   * a far LOD (the exterior merged and decimated, about 4.5k triangles)
#   * metadata for the game: wheel geometry, the bed, anchors (eye, mirrors, lamps, door), pivots
#
#   blender -b --factory-startup -P tools/blender/vehicle/build_vehicle.py -- --src <lifted85.glb> [--out public/assets/vehicles]
#
# Frames: the source faces Blender +X with the driver on +Y. Everything is rotated so the truck faces Blender -Y with the
# driver on +X; the glTF exporter's Y-up conversion then gives three.js (x, y, z) = (bx, bz, -by): +Z forward, +X left.
import bpy
import bmesh
import sys
import os
import json
import math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
BUSHED = os.path.abspath(os.path.join(HERE, '..', '..', '..'))


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    o = {'src': None, 'out': os.path.join(BUSHED, 'public', 'assets', 'vehicles'), 'blend': None}
    i = 0
    while i < len(a):
        if a[i] in ('--src', '--out', '--blend'):
            o[a[i][2:]] = a[i + 1]; i += 1
        i += 1
    if not o['src']:
        raise SystemExit('--src <glb> is required (the Sketchfab glb, see the header)')
    return o


A = args()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=A['src'])
sc = bpy.context.scene

# ------------------------------------------------------------------------------------------------ flatten + reframe
ROT = Matrix.Rotation(-math.pi / 2, 4, 'Z')   # source +X forward -> -Y forward; source +Y (driver) -> +X
meshes = [o for o in sc.objects if o.type == 'MESH']
for o in meshes:
    o.data = o.data.copy()
    o.data.transform(ROT @ o.matrix_world)
for o in meshes:
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
for o in [o for o in sc.objects if o.type != 'MESH']:
    bpy.data.objects.remove(o, do_unlink=True)


def find(key):
    for o in sc.objects:
        if o.type == 'MESH' and key in o.name:
            return o
    raise KeyError(key)


def T(v):
    """Blender (rotated) point -> three.js [x, y, z]"""
    return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]


def TD(v):
    return [round(v[0], 5), round(v[2], 5), round(-v[1], 5)]


def bbox(o):
    vs = [v.co for v in o.data.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return mn, mx


def set_origin(o, p):
    p = Vector(p)
    o.data.transform(Matrix.Translation(-p))
    o.location = p


def join(objs, name):
    objs = [o for o in objs if o]
    a = objs[0]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=a, selected_editable_objects=objs, selected_objects=objs):
            bpy.ops.object.join()
    a.name = name
    a.data.name = name
    return a


def split(o, pred, name):
    """move the faces whose centre satisfies pred(centre, normal) into a new object"""
    n = o.copy(); n.data = o.data.copy(); n.name = name; n.data.name = name
    sc.collection.objects.link(n)
    for ob, keep in ((o, False), (n, True)):
        bm = bmesh.new(); bm.from_mesh(ob.data)
        kill = [f for f in bm.faces if bool(pred(f.calc_center_median(), f.normal)) != keep]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(ob.data); bm.free()
    return n


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def rename_mats():
    names = {'krmlgtbdy85_Bodymat': 'paint', 'UCB_BOTTOM': 'trim', 'UCB_Interiors_1': 'interior',
             'UCB_Lights_and_Glass_Transperent': 'glass', 'UCB_Lights_and_Glass': 'lens', 'RO1a_Tire': 'tyre'}
    for m in bpy.data.materials:
        if m.name in names:
            m.name = names[m.name]


rename_mats()

# drop the badges and the numberplate atlas (real-brand look-alikes and US plates)
for k in ('Trunk_door_Badges', 'Body_Badges', 'Numberplates_Rear'):
    bpy.data.objects.remove(find(k), do_unlink=True)

# ------------------------------------------------------------------------------------------------ the parts
chassis = join([find('Lifted_Suspension'), find('Bumper_Rear')], 'chassis')
interior = find('Interior_UCB'); interior.name = 'interior'
rack = find('Extra_A'); rack.name = 'rack'
hood = join([find('_Hood_krml'), find('Hood_inner')], 'hood')
tailgate = join([find('Trunkdoor_krml'), find('Trunk_door_inner')], 'tailgate')
bumper = join([find('Bumper_Front_krml'), find('Bumper_front_inner'), find('Bullbar')], 'bumper_front')
sw = find('Steering_Wheel'); sw.name = 'steering_wheel'
ws = find('Windshield'); ws.name = 'glass_windshield'
gdl = find('Glass_Driver'); gdl.name = 'glass_door_l'
gdr = find('Glass_Passanger'); gdr.name = 'glass_door_r'
grear = join([find('Glass_Rear'), find('Body_Glass')], 'glass_rear')
hlg = find('Headlights_Glass'); tlg = find('Taillights_Glass')

# lamps, one object per lamp (x > 0 is the truck's left)
head = find('Headlights_UCB')
split(head, lambda c, n: c.x > 0, 'light_head_l'); head.name = 'light_head_r'
blink = find('Blinkers_UCB')
split(blink, lambda c, n: c.x > 0 and c.y < 0, 'light_ind_fl')
split(blink, lambda c, n: c.x <= 0 and c.y < 0, 'light_ind_fr')
split(blink, lambda c, n: c.x > 0, 'light_ind_rl'); blink.name = 'light_ind_rr'
brake = find('Brakelights_UCB')
split(brake, lambda c, n: c.x > 0, 'light_tail_l'); brake.name = 'light_tail_r'
find('Reverse_UCB').name = 'light_reverse'
# the clear lens covers ride with their lamps (they are drawn as glass)
split(hlg, lambda c, n: c.x > 0, 'lens_head_l'); hlg.name = 'lens_head_r'
split(tlg, lambda c, n: c.x > 0, 'lens_tail_l'); tlg.name = 'lens_tail_r'

# wheels: origin at the hub
WHEEL = {}
for k, n in (('FL', 'wheel_fl'), ('FR', 'wheel_fr'), ('RL', 'wheel_rl'), ('RR', 'wheel_rr')):
    o = find('WheelStock_' + k); o.name = n; o.data.name = n
    mn, mx = bbox(o)
    c = (mn + mx) / 2
    set_origin(o, c)
    WHEEL[n] = {'c': c, 'r': (mx.z - mn.z) / 2, 'w': mx.x - mn.x}

# steering wheel: origin at the hub, axis = the column (normal of the rim plane, pointing at the driver)
import numpy as np
P = np.array([list(v.co) for v in sw.data.vertices])
c = P.mean(0)
_, _, vt = np.linalg.svd(P - c)
ax = Vector(vt[2])
if ax.y < 0:   # point back toward the driver (blender +Y = three -Z)
    ax = -ax
set_origin(sw, Vector(c))
SW = {'c': Vector(c), 'axis': ax.normalized()}

# hood: hinge along its rear edge, near the top
mn, mx = bbox(hood)
set_origin(hood, (0, mx.y, mx.z - 0.02))
HOOD = hood.location.copy()
# tailgate: hinge along the bottom
mn, mx = bbox(tailgate)
set_origin(tailgate, (0, (mn.y + mx.y) / 2, mn.z + 0.02))
TAIL = tailgate.location.copy()
mn, mx = bbox(bumper)
BUMP_MIN = mn.copy()
set_origin(bumper, ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2))
BUMP = bumper.location.copy()

# ---- the driver's door, cut out of the shell along its seams (source x 0.03 .. 1.01 -> blender y -1.01 .. -0.03)
DOOR_Y0, DOOR_Y1 = -1.012, -0.03   # front seam, rear seam (blender y; forward is -y)


def in_door(c, n):
    if c.x < 0.56 or not (DOOR_Y0 < c.y < DOOR_Y1):
        return False
    if c.z < 0.445:
        return False
    if c.z > 1.205:
        # the window frame: behind the A pillar, below the roof rail
        return c.z < 1.615 and c.y > -0.835 and c.x > 0.6
    return True


shell = find('_Body_krml')
door = split(shell, in_door, 'door_l')
body = join([shell, find('Bottom_UCB'), find('Lifted_Trim')], 'body')
card = split(interior, lambda c, n: c.x > 0.58 and DOOR_Y0 + 0.02 < c.y < DOOR_Y1 - 0.02 and 0.47 < c.z < 1.215, 'door_card')
door = join([door, card, gdl], 'door_l')
mn, mx = bbox(door)
set_origin(door, (mx.x - 0.03, mn.y + 0.015, 0.9))
DOOR = door.location.copy()
for o in (gdl,):
    pass

# ------------------------------------------------------------------------------------------------ logging kit
def mat_named(name, col, rough=0.6, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


STEEL = mat_named('steel', (0.12, 0.12, 0.11), 0.55, 0.6)
PLATE = mat_named('plate', (0.85, 0.83, 0.76), 0.8)


def beam(name, p0, size, m=STEEL, bevel=0.008):
    """a bevelled steel section (not a bare box): size = full extents"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(p0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    return o


def lathe(name, prof, seg, m, axis='X', at=(0, 0, 0)):
    """revolve (r, h) profile pairs about an axis"""
    bm = bmesh.new()
    rings = []
    for (r, h) in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            if axis == 'X':
                co = Vector((h, math.cos(a) * r, math.sin(a) * r))
            else:
                co = Vector((math.cos(a) * r, math.sin(a) * r, h))
            ring.append(bm.verts.new(co + Vector(at)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(seg):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % seg], rings[j + 1][(i + 1) % seg], rings[j + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    return o


# the bed: probe its floor and walls from the shell (source: floor z ~0.72, inner walls |y| ~0.69, x -2.35 .. -0.6)
BED = {'x': 0.69, 'y0': 0.605, 'y1': 2.33, 'floor': 0.72, 'top': 1.262}
fl, wt = [], []
for p in body.data.polygons:
    c = p.center
    if p.normal.z > 0.85 and abs(c.x) < 0.55 and 0.8 < c.y < 2.2 and 0.6 < c.z < 1.0:
        fl.append(c.z)
BED['floor'] = round(max(fl) if fl else 0.72, 3)
BUNK_H = 0.09
bunks = []
for by in (1.25, 2.05):
    bunks.append(beam('bunk', (0, by, BED['floor'] + BUNK_H / 2), (2 * BED['x'] - 0.02, 0.1, BUNK_H), STEEL, 0.01))
stakes = []
STAKE_TOP = 1.78
for sx in (1, -1):
    for sy in (0.82, 2.18):
        h = STAKE_TOP - (BED['top'] - 0.18)
        stakes.append(beam('stake', (sx * (BED['x'] + 0.045), sy, BED['top'] - 0.18 + h / 2), (0.05, 0.05, h), STEEL, 0.006))
        # the pocket on the bed rail
        stakes.append(beam('pocket', (sx * (BED['x'] + 0.045), sy, BED['top'] - 0.02), (0.085, 0.085, 0.06), STEEL, 0.008))
kit = join(bunks + stakes, 'logkit')

# a bed winch bolted to the bed's front wall: it pulls logs up over the dropped tailgate (the drum spins)
wy = BED['y0'] + 0.17
wz = BED['floor'] + 0.2
drum = lathe('winch_drum', [(0.0, -0.13), (0.045, -0.13), (0.045, 0.13), (0.0, 0.13)], 16, STEEL, 'X', (0, 0, 0))
flanges = [lathe('flange', [(0.0, -0.008), (0.075, -0.008), (0.075, 0.008), (0.0, 0.008)], 18, STEEL, 'X', (s * 0.14, 0, 0)) for s in (1, -1)]
motor = lathe('motor', [(0.0, 0.15), (0.06, 0.15), (0.062, 0.17), (0.062, 0.36), (0.05, 0.38), (0.0, 0.38)], 16, STEEL, 'X', (0, 0, 0))
gearbox = beam('gearbox', (-0.2, 0, 0), (0.08, 0.13, 0.13), STEEL, 0.012)
base = beam('winch_base', (0.05, 0, -0.17), (0.72, 0.22, 0.03), STEEL, 0.006)
cable = lathe('cable', [(0.0, -0.12), (0.052, -0.12), (0.052, 0.12), (0.0, 0.12)], 16, mat_named('cable', (0.08, 0.075, 0.07), 0.7, 0.3), 'X')
hook = beam('hook', (0, 0.09, -0.01), (0.02, 0.05, 0.06), mat_named('hook_red', (0.45, 0.06, 0.04), 0.5), 0.006)
winch = join([*flanges, motor, gearbox, base, hook], 'winch')
for o in (winch, drum, cable):
    o.location = Vector((0, wy, wz))
drum = join([drum, cable], 'winch_drum')
WINCH = Vector((0, wy, wz))

# a blank plate where the plate was (the game paints it): bottom-centre of the tailgate area
pl_me = bpy.data.meshes.new('plate_rear')
mn, mx = bbox(chassis)
py = 2.355
pl_me.from_pydata([(-0.15, py, 0.82), (0.15, py, 0.82), (0.15, py, 0.97), (-0.15, py, 0.97)], [], [(0, 3, 2, 1)])
pl_me.uv_layers.new(name='UVMap')
for li, lp in enumerate(pl_me.loops):
    co = pl_me.vertices[lp.vertex_index].co
    pl_me.uv_layers[0].data[li].uv = (0 if co.x > 0 else 1, 0 if co.z < 0.9 else 1)
pl_me.materials.append(PLATE)
plate = bpy.data.objects.new('plate_rear', pl_me); sc.collection.objects.link(plate)
# move the plate onto the bumper/tailgate face: probe the shell around it
best = None
for o in (tailgate, chassis, body):
    for p in o.data.polygons:
        c = o.matrix_world @ p.center
        if abs(c.x + 0.29) < 0.2 and 0.8 < c.z < 1.0 and p.normal.y > 0.7 and c.y > 2.0:
            best = c.y if best is None else max(best, c.y)
if best:
    for v in pl_me.vertices:
        v.co.y = best + 0.006
for v in pl_me.vertices:
    v.co.x -= 0.29

# ------------------------------------------------------------------------------------------------ textures
# the paint texture is near-white (the colour is a factor): 512 is plenty; everything else stays as authored
for m in bpy.data.materials:
    if m.name != 'paint' or not m.use_nodes:
        continue
    for nd in m.node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image and nd.image.size[0] > 512:
            nd.image.scale(512, 512)

# ------------------------------------------------------------------------------------------------ low-poly pass
# round 7 art direction v3: realistic proportions at a low triangle count (the whole truck, cab included, ~15k).
# Planar dissolve first (flat panels lose their spare loops; UV islands, seams and materials stay apart), then an
# edge-collapse decimate to each part's budget. Facets may show a little; the silhouette stays.
LOW = {'body': 5200, 'chassis': 900, 'interior': 2600, 'bumper_front': 900, 'door_l': 700, 'hood': 250, 'tailgate': 220,
       'rack': 600, 'logkit': 400, 'winch': 300, 'winch_drum': 120, 'steering_wheel': 300,
       'wheel_fl': 450, 'wheel_fr': 450, 'wheel_rl': 450, 'wheel_rr': 450, 'lens_head_l': 90, 'lens_head_r': 90}


def apply_mod(o, m):
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=m.name)


def decimate(o, target):
    t0 = tris(o)
    if t0 <= target:
        return t0
    m = o.modifiers.new('planar', 'DECIMATE')
    m.decimate_type = 'DISSOLVE'; m.angle_limit = math.radians(2.5); m.delimit = {'UV', 'MATERIAL', 'SEAM', 'SHARP'}
    apply_mod(o, m)
    t1 = tris(o)
    if t1 > target:
        m = o.modifiers.new('collapse', 'DECIMATE')
        m.decimate_type = 'COLLAPSE'; m.ratio = max(0.02, target / t1); m.use_collapse_triangulate = True
        apply_mod(o, m)
    return tris(o)


def tri_count(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


tris = tri_count
for name, target in LOW.items():
    o = sc.objects.get(name)
    if o:
        t0 = tris(o)
        print('low-poly', name, t0, '->', decimate(o, target))
# textures: ~128-256 px per metre in the world (the game shows them with nearest magnification)
for img in bpy.data.images:
    if img.size[0] > 1024:
        img.scale(1024, 1024)

# ------------------------------------------------------------------------------------------------ far LOD
EXT = [body, chassis, rack, hood, tailgate, bumper, door, kit, winch]
cp = []
for o in EXT:
    c2 = o.copy(); c2.data = o.data.copy(); sc.collection.objects.link(c2)
    c2.data.transform(o.matrix_world); c2.matrix_world = Matrix.Identity(4)
    cp.append(c2)
for n in WHEEL:
    o = sc.objects[n]
    c2 = o.copy(); c2.data = o.data.copy(); sc.collection.objects.link(c2)
    c2.data.transform(o.matrix_world); c2.matrix_world = Matrix.Identity(4)
    cp.append(c2)
far = join(cp, 'lod_far')
t0 = tris(far)
mod = far.modifiers.new('dec', 'DECIMATE')
mod.ratio = min(1.0, 1800 / max(1, t0))
with bpy.context.temp_override(object=far, active_object=far):
    bpy.ops.object.modifier_apply(modifier='dec')
print('far LOD', t0, '->', tris(far))

# ------------------------------------------------------------------------------------------------ hierarchy
root = bpy.data.objects.new('pickup', None); sc.collection.objects.link(root)
bodyg = bpy.data.objects.new('bodygroup', None); sc.collection.objects.link(bodyg)
bodyg.parent = root
BODY_PARTS = [body, interior, rack, hood, tailgate, bumper, door, kit, winch, drum, sw, ws, gdr, grear, plate,
              sc.objects['lens_head_l'], sc.objects['lens_head_r'], sc.objects['lens_tail_l'], sc.objects['lens_tail_r'],
              chassis]
for n in ('light_head_l', 'light_head_r', 'light_ind_fl', 'light_ind_fr', 'light_ind_rl', 'light_ind_rr',
          'light_tail_l', 'light_tail_r', 'light_reverse'):
    BODY_PARTS.append(sc.objects[n])
for o in BODY_PARTS:
    o.parent = bodyg
for n in WHEEL:
    sc.objects[n].parent = root
far.parent = root

# ------------------------------------------------------------------------------------------------ metadata
def center_of(o):
    mn, mx = bbox(o)
    return o.matrix_world @ ((mn + mx) / 2)


wf = WHEEL['wheel_fl']; wr = WHEEL['wheel_rl']
eye = Vector((0.377, -0.04, 1.52))     # blender: x = driver side, y = back, z up
mirror = {}
for side, sx in (('L', 1), ('R', -1)):
    vs = [v.co for v in body.data.vertices if v.co.x * sx > 0.95 and 1.1 < v.co.z < 1.4]
    if vs:
        mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        mirror[side] = {'c': T(((mn + mx) / 2)), 'back': round(-mx.y, 4), 'size': [round(mx.x - mn.x, 3), round(mx.z - mn.z, 3)]}
# light bar lamps on the rack (z > 1.8 blender)
lb = [v.co for v in rack.data.vertices if v.co.z > 1.8]
lbar = None
if lb:
    lbar = T(Vector((0, sum(v.y for v in lb) / len(lb), sum(v.z for v in lb) / len(lb))))

meta = {
    'name': 'Kettle Lake bush pickup',
    'file': 'assets/vehicles/pickup.glb',
    'generator': 'tools/blender/vehicle/build_vehicle.py',
    'source': {'title': "Lightbody Lifted '85 - Low poly model", 'author': 'DanielZhabotinsky',
               'url': 'https://sketchfab.com/3d-models/67beae18c3d24be68f9c8f0ec382d8e3', 'licence': 'CC BY 4.0'},
    'frontAxis': '+z', 'leftAxis': '+x', 'up': '+y',
    'wheelRadius': round(wf['r'], 4), 'wheelWidth': round(wf['w'], 4),
    'axleFront': round(-wf['c'].y, 4), 'axleRear': round(-wr['c'].y, 4),
    'wheelbase': round(wr['c'].y - wf['c'].y, 4), 'track': round(2 * wf['c'].x, 4),
    'size': [1.96, 1.93, 4.93],
    'bed': {'x': BED['x'], 'z0': -BED['y1'], 'z1': -(BED['y0'] + 0.36), 'deckY': BED['floor'], 'bunkY': round(BED['floor'] + BUNK_H, 3),
            'bunks': [-1.25, -2.05], 'stakeX': round(BED['x'] + 0.02, 3), 'stakeTop': STAKE_TOP, 'wallTop': BED['top']},
    'anchors': {
        'driverEye': T(eye),
        'steeringWheel': T(SW['c']),
        'headlightL': T(center_of(sc.objects['light_head_l'])), 'headlightR': T(center_of(sc.objects['light_head_r'])),
        'taillightL': T(center_of(sc.objects['light_tail_l'])), 'taillightR': T(center_of(sc.objects['light_tail_r'])),
        'hood': T(center_of(hood)), 'exhaust': [-0.62, 0.36, -2.2], 'winch': T(WINCH), 'sheave': T(WINCH + Vector((0, 0, 0.05))),
        'doorL': T(Vector((DOOR.x + 0.45, DOOR.y + 0.55, 0.95))),
        'mirrorIn': [0.015, 1.575, 0.6],
        'lightBar': lbar,
        'mirrorL': mirror.get('L'), 'mirrorR': mirror.get('R'),
    },
    'pivots': {
        **{n: {'pos': T(sc.objects[n].location), 'axis': [1, 0, 0]} for n in WHEEL},
        'steering_wheel': {'pos': T(SW['c']), 'axis': TD(SW['axis']), 'radius': 0.172},
        'hood': {'pos': T(HOOD), 'axis': [1, 0, 0]},
        'tailgate': {'pos': T(TAIL), 'axis': [1, 0, 0]},
        'door_l': {'pos': T(DOOR), 'axis': [0, 1, 0]},
        'bumper_front': {'pos': T(BUMP), 'axis': [1, 0, 0]},
        'winch_drum': {'pos': T(WINCH), 'axis': [1, 0, 0]},
    },
    'tris': {},
}
total = 0
for o in sc.objects:
    if o.type == 'MESH':
        meta['tris'][o.name] = tris(o)
        if o.name != 'lod_far':
            total += tris(o)
meta['tris']['total_near'] = total
print('TRIS near', total, 'far', tris(far))

os.makedirs(A['out'], exist_ok=True)
glb = os.path.join(A['out'], 'pickup.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_yup=True, export_apply=True,
                          export_image_format='JPEG', export_jpeg_quality=86, export_extras=False)
with open(os.path.join(A['out'], 'pickup.json'), 'w') as f:
    json.dump(meta, f, indent=1)
if A['blend']:
    bpy.ops.wm.save_as_mainfile(filepath=A['blend'])
print('wrote', glb, os.path.getsize(glb))
