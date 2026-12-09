# r11-world: a quick look at a .glb from tools/blender/reserve: four Cycles views (3/4 front, side, front, 3/4 back)
# on a grey ground with a sun and sky, side by side in one PNG.
#   /usr/local/bin/blender -b -P tools/blender/reserve/preview.py -- in.glb out.png [waterline]
import bpy, math, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
src, out = argv[0], argv[1]
water = len(argv) > 2 and argv[2] == 'water'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in sc.objects if o.type == 'MESH']
lo = Vector((1e9,) * 3); hi = -lo
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
ctr = (lo + hi) / 2; size = max(hi - lo)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24
sc.render.resolution_x = 640; sc.render.resolution_y = 480
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.72, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
bpy.ops.mesh.primitive_plane_add(size=size * 6, location=(ctr.x, ctr.y, 0 if water else lo.z))
pl = sc.objects[-1] if sc.objects[-1].type == 'MESH' else bpy.context.active_object
gm = bpy.data.materials.new('g'); gm.use_nodes = True
b = gm.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.05, 0.09, 0.1, 1) if water else (0.35, 0.35, 0.33, 1)
b.inputs['Roughness'].default_value = 0.15 if water else 0.9
if water:
    b.inputs['Alpha'].default_value = 0.75
bpy.context.active_object.data.materials.append(gm)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 40
views = [(-35, 18), (-90, 8), (0, 10), (-150, 22)]
imgs = []
for i, (az, el) in enumerate(views):
    a, e = math.radians(az - 90), math.radians(el)
    d = size * 1.25
    cam.location = ctr + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * d
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = out.replace('.png', f'_{i}.png')
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    imgs.append(p)
# stitch
ims = [bpy.data.images.load(p) for p in imgs]
W, H = ims[0].size
sheet = np.zeros((H, W * len(ims), 4), np.float32)
for i, im in enumerate(ims):
    sheet[:, i * W:(i + 1) * W] = np.array(im.pixels[:], np.float32).reshape(H, W, 4)
o = bpy.data.images.new('sheet', W * len(ims), H)
o.pixels[:] = sheet.ravel(); o.filepath_raw = out; o.file_format = 'PNG'; o.save()
for p in imgs:
    os.remove(p)
print('PREVIEW', out)
