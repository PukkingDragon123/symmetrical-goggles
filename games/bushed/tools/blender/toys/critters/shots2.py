"""r12-toys2: catalogue shots of the FEARSOME CRITTERS (critter.py -> _build/critters/<id>_full.glb) for the packaging
(packaging2.py), the review stills and the close-up checks: each figure on its own, transparent, from a little above,
the toy key light (upper front-left, hard) and a cool fill (the series-1 shots.py set-up).
    blender -b -P tools/blender/toys/critters/shots2.py -- [ids...] [--res 900] [--view front|back|close] [--game]
    -> tools/blender/toys/_build/critters/shots/<id>[_back|_close].png
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, '..', '_build', 'critters')
OUT = os.path.join(BUILD, 'shots')
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def opt(k, d):
    return A[A.index(k) + 1] if k in A else d


RES = int(opt('--res', '900'))
VIEW = opt('--view', 'front')
ALL = ['hodag', 'squonk', 'agropelter', 'teakettler', 'wasset', 'hoopsnake', 'hound', 'gouger', 'nessie', 'hidebehind']
IDS = [a for i, a in enumerate(A) if not a.startswith('--') and (i == 0 or not A[i - 1].startswith('--'))] or ALL
# the three-quarter turn that shows each one best (degrees about Z; the figures face -Y)
YAW = {'hodag': 28, 'squonk': 22, 'agropelter': 30, 'teakettler': 18, 'wasset': 24, 'hoopsnake': 16, 'hound': 26, 'gouger': 22,
       'nessie': 34, 'hidebehind': 20}
# close-ups: the part to frame (fraction of the bounding box: x, y, z centre and the size)
CLOSE = {'hodag': (0.5, 0.4, 0.7, 0.55), 'squonk': (0.5, 0.4, 0.68, 0.6), 'agropelter': (0.42, 0.4, 0.7, 0.55),
         'teakettler': (0.3, 0.4, 0.66, 0.55), 'wasset': (0.5, 0.4, 0.62, 0.6), 'hoopsnake': (0.5, 0.4, 0.62, 0.6),
         'hound': (0.38, 0.4, 0.62, 0.55), 'gouger': (0.5, 0.4, 0.7, 0.55), 'nessie': (0.46, 0.4, 0.78, 0.5),
         'hidebehind': (0.42, 0.4, 0.68, 0.55)}
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
KEY = Vector((-0.45, -0.62, 0.64)).normalized()
k = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN'))
sc.collection.objects.link(k)
k.data.energy = 4.2
k.data.angle = math.radians(3)
k.rotation_euler = KEY.to_track_quat('Z', 'Y').to_euler()
f = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
sc.collection.objects.link(f)
f.data.energy = 0.9
f.data.angle = math.radians(40)
f.data.color = (0.86, 0.9, 1.0)
f.rotation_euler = Vector((0.7, -0.5, 0.35)).normalized().to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.78, 0.8, 0.86, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
r = sc.render
r.engine = 'CYCLES'
r.resolution_x = r.resolution_y = RES
r.film_transparent = True
r.filter_size = 0.8
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
sc.cycles.samples = 40
sc.cycles.use_denoising = True
sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'Standard'

for fid in IDS:
    p = os.path.join(BUILD, f'{fid}_{"game" if "--game" in A else "full"}.glb')
    if not os.path.exists(p):
        print('skip', fid)
        continue
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('R_' + fid, None)
    sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    if VIEW == 'hide':  # r12-toys2: the peek gimmick's hidden pose (critters.ts PEEK: 21 mm along three (1, 0, -0.13))
        for o in new:
            if o.name.endswith('_mov'):
                o.location += Vector((1, 0.13, 0)).normalized() * 0.021
    yaw = YAW.get(fid, 24) + (180 if VIEW == 'back' else 0)
    root.rotation_euler = (0, 0, math.radians(yaw))
    bpy.context.view_layer.update()
    P = []
    for o in new:
        if o.type == 'MESH':
            P += [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector([min(q[i] for q in P) for i in range(3)])
    hi = Vector([max(q[i] for q in P) for i in range(3)])
    ctr = (lo + hi) / 2
    size = max(hi.z - lo.z, hi.x - lo.x)
    e = math.radians(14)
    if VIEW == 'close':
        fx, fy, fz, fs = CLOSE.get(fid, (0.5, 0.4, 0.7, 0.55))
        ctr = Vector((lo.x + (hi.x - lo.x) * fx, lo.y + (hi.y - lo.y) * fy, lo.z + (hi.z - lo.z) * fz))
        size *= fs
    cam.data.lens = 70
    d = size * 3.9
    cam.location = ctr + Vector((0, -math.cos(e), math.sin(e))) * d
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    r.filepath = os.path.join(OUT, fid + ('' if VIEW == 'front' else '_' + VIEW) + '.png')
    bpy.ops.render.render(write_still=True)
    print('shot', r.filepath)
    for o in new + [root]:
        bpy.data.objects.remove(o, do_unlink=True)
