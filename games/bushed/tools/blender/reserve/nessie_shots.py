# r12-nessie: studio renders of a Nessie .glb (Cycles, grey cyclorama, soft key/fill/rim): a turntable sheet
# (3/4 front, side, front, 3/4 back, close head) and the 1024 x 1024 review still. With 'clips', also a filmstrip of
# each animation clip (needs the skinned glb).
#   /usr/local/bin/blender -b -P tools/blender/reserve/nessie_shots.py -- in.glb out_dir [still.jpg] [clips] [water]
import bpy, math, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
src, out = argv[0], argv[1]
still = next((a for a in argv[2:] if a.endswith('.jpg')), None)
CLIPS = 'clips' in argv
WATER = 'water' in argv
SAMPLES = int(os.environ.get("NS_SAMPLES", 48))
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in sc.objects if o.type == 'MESH']
arm = next((o for o in sc.objects if o.type == 'ARMATURE'), None)


def bounds():
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9,) * 3)
    hi = -lo
    for o in meshes:
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        a = np.zeros(len(m.vertices) * 3)
        m.vertices.foreach_get('co', a)
        a = a.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        lo = Vector(np.minimum(lo, a.min(0)))
        hi = Vector(np.maximum(hi, a.max(0)))
        e.to_mesh_clear()
    return lo, hi


sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Base Contrast'
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.36, 0.37, 0.38, 1)
bg.inputs[1].default_value = 0.55


def light(name, kind, loc, energy, size, color=(1, 1, 1)):
    L = bpy.data.lights.new(name, kind)
    L.energy = energy
    L.color = color
    if kind == 'AREA':
        L.size = size
    o = bpy.data.objects.new(name, L)
    sc.collection.objects.link(o)
    o.location = loc
    return o


lo, hi = bounds()
ctr = (lo + hi) / 2
size = max(hi - lo)
key = light('key', 'AREA', ctr + Vector((-size * 0.6, -size * 0.7, size * 0.9)), 3200 * (size / 10) ** 2, size * 0.6, (1.0, 0.96, 0.9))
fill = light('fill', 'AREA', ctr + Vector((size * 0.9, -size * 0.3, size * 0.35)), 1000 * (size / 10) ** 2, size * 0.8, (0.85, 0.92, 1.0))
rim = light('rim', 'AREA', ctr + Vector((size * 0.2, size * 0.9, size * 0.7)), 2400 * (size / 10) ** 2, size * 0.5)
for o in (key, fill, rim):
    o.rotation_euler = (ctr - o.location).to_track_quat('-Z', 'Y').to_euler()
# floor (or a dark lake surface)
fz = 0.0 if WATER else lo.z
bpy.ops.mesh.primitive_plane_add(size=size * 12, location=(ctr.x, ctr.y, fz))
floor = bpy.context.active_object
fm = bpy.data.materials.new('floor')
fm.use_nodes = True
b = fm.node_tree.nodes['Principled BSDF']
if WATER:
    b.inputs['Base Color'].default_value = (0.02, 0.035, 0.035, 1)
    b.inputs['Roughness'].default_value = 0.06
    b.inputs['Alpha'].default_value = 0.88
else:
    b.inputs['Base Color'].default_value = (0.30, 0.30, 0.30, 1)
    b.inputs['Roughness'].default_value = 0.85
floor.data.materials.append(fm)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(path, az, el, dist, target, lens=50, res=(900, 640)):
    sc.render.resolution_x, sc.render.resolution_y = res
    cam.data.lens = lens
    a, e = math.radians(az), math.radians(el)
    # az 0 = in front of her (she faces -Y), positive az swings round to her left (+X)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = target + d * dist
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('SHOT', path)


head = Vector((0, -3.72, 3.5))
body_c = Vector((ctr.x, ctr.y, (lo.z + hi.z) * 0.5))
D = size * 1.55
views = [('t0_34front', 40, 14, D, body_c), ('t1_side', 90, 6, D, body_c), ('t2_front', 0, 8, D, body_c),
         ('t3_34back', 145, 22, D, body_c), ('t4_head', 35, 8, 1.6, head)]
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 90
for nm, az, el, dist, tgt in (views if os.environ.get('NS_VIEWS', '1') == '1' else []):
    shoot(os.path.join(out, nm + '.jpg'), az, el, dist, tgt, lens=50 if nm != 't4_head' else 60)
if still:
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    shoot(still, 38, 12, size * 1.25, body_c + Vector((0, 0, -0.2)), lens=45, res=(1024, 1024))
if CLIPS and arm:
    sc.render.image_settings.file_format = 'JPEG'
    sc.cycles.samples = 16
    ad = arm.animation_data
    acts = [a for a in bpy.data.actions]
    for act in acts:
        for tr in (ad.nla_tracks if ad else []):
            tr.mute = True
        ad.action = act
        f0, f1 = act.frame_range
        for i, fr in enumerate(np.linspace(f0, f1, 5)):
            sc.frame_set(int(round(fr)))
            shoot(os.path.join(out, f'clip_{act.name}_{i}.jpg'), 65, 10, D * 0.95, body_c + Vector((0, 0, 0.3)), res=(480, 360))
