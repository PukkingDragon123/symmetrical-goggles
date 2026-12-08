"""BUSHED r10-tourist round 2: the museum TV's "sighting footage" (blender -b -P tools/blender/tourist/footage.py; then
python3 tools/blender/tourist/footage_post.py).

The game's own Sasquatch (public/assets/models/creatures/cryptids/baked/bigfoot.glb) walks a stride cycle side-on,
rendered on a transparent background (_build/fig_00..07.png). footage_post.py lays the strides over a Poly Haven
photograph (misty_pines, CC0), shakes the camera, passes him behind a tree and runs the whole thing through a VHS
deck: footage.jpg, 24 frames, 6 x 4, played by src/places/tourist/museum.ts on m2_tv_screen.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tk  # noqa: E402
import tkit  # noqa: E402

tkit.reset()
bpy.ops.import_scene.gltf(filepath=os.path.join(tkit.REPO, 'public', 'assets', 'models', 'creatures', 'cryptids', 'baked', 'bigfoot.glb'))
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for o in bpy.data.objects:
    if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers):
        bpy.data.objects.remove(o, do_unlink=True)
print('bones', [b.name for b in arm.pose.bones])
pb = arm.pose.bones


def setp(name, ang):
    for nm in (name,):
        if nm in pb:
            pb[nm].rotation_mode = 'XYZ'
            pb[nm].rotation_euler = (ang, 0, 0)


sc = bpy.context.scene
cam = bpy.data.cameras.new('c')
cam.lens = 50
co = bpy.data.objects.new('c', cam)
tk.link(co)
co.location = (6.0, 0, 1.35)  # side-on: he walks toward -Y, screen left
co.rotation_euler = (math.radians(90), 0, math.radians(90))
sc.camera = co
sc.render.resolution_x, sc.render.resolution_y = 300, 400
sc.render.film_transparent = True
sc.render.engine = 'CYCLES'
sc.cycles.samples = 24
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sun = bpy.data.lights.new('s', 'SUN')
sun.energy = 1.6
so = bpy.data.objects.new('s', sun)
tk.link(so)
so.rotation_euler = (math.radians(55), 0, math.radians(30))
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.52, 0.55, 1)
for f in range(8):
    ph = 2 * math.pi * f / 8
    for side, sg in (('L', 1), ('R', -1)):
        a = math.sin(ph) * sg
        setp('thigh' + side, 0.45 * a)
        setp('shin' + side, 0.6 * max(0.0, -math.cos(ph) * sg) + 0.08)
        setp('arm' + side, -0.4 * a)
        setp('forearm' + side, -0.25)
    arm.location = (0, 0, 0.04 * abs(math.cos(ph)))
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(tkit.BUILD, f'fig_{f:02d}.png')
    bpy.ops.render.render(write_still=True)
print('done')
