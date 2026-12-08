"""Look at an exported tourist GLB up close: blender -b -P lineup.py -- <glb> <out.png> [prefix] [cols] [spacing] [cam_dist] [res_x res_y]
Imports the GLB, lays out every top-level object whose name starts with prefix (bobble heads sit on their bodies),
and renders a front three-quarter line-up."""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tkit  # noqa: E402

a = sys.argv[sys.argv.index('--') + 1:]
glb, out = a[0], a[1]
prefix = a[2] if len(a) > 2 else ''
cols = int(a[3]) if len(a) > 3 else 9
sp = float(a[4]) if len(a) > 4 else 0.11
dist = float(a[5]) if len(a) > 5 else 0.75
res = (int(a[6]), int(a[7])) if len(a) > 7 else (1800, 700)
tkit.reset()
bpy.ops.import_scene.gltf(filepath=glb)
tops = [o for o in bpy.context.scene.objects if o.parent is None and o.type == 'MESH' and o.name.startswith(prefix)]
groups = {}
for o in tops:
    k = o.name.rsplit('_', 1)[0] if o.name.endswith(('_body', '_head')) else o.name
    groups.setdefault(k, []).append(o)
keys = sorted(groups)
for i, k in enumerate(keys):
    off = Vector((((i % cols) - (cols - 1) / 2) * sp, -(i // cols) * sp * 1.6, 0))
    for o in groups[k]:
        # glTF import: y up -> Blender z up is handled by the importer; objects keep their own location
        o.location = o.location + Vector((off.x, off.y, 0))
objs = [o for g in groups.values() for o in g]
mn = Vector((min(o.location.x for o in objs), min(o.location.y for o in objs), 0))
mx = Vector((max(o.location.x for o in objs), max(o.location.y for o in objs), 0))
c = (mn + mx) / 2
h = max(o.dimensions.z for o in objs)
tkit.preview(out, cam=((c.x + dist * 0.25, c.y - dist, h * 0.75 + dist * 0.18), (c.x, c.y, h * 0.55)), res=res, samples=24, lens=50)
