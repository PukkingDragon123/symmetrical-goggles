# Grosnez's power poles: the three assembled presets of Poly Haven's Modular Electricity Poles (CC0, photo-scanned),
# in one glb (shared textures): roots pole_1, pole_2, pole_3, each with the pole's foot at its origin (decimated).
#   blender -b --python tools/blender/town/fetch_poles.py -- <cache dir>
import bpy, json, os, sys, urllib.request
from mathutils import Vector
CACHE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/ph_models'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../public/assets/models/town')
UA = {'User-Agent': 'bushed-model-fetch'}
BUDGET = 2200   # realistic low-poly: a whole pole with its hardware
def get(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(path, 'wb') as f: f.write(r.read())
    return path
pid = 'modular_electricity_poles'
files = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{pid}', headers=UA), timeout=60))
g = files['gltf']['1k']['gltf']
d = os.path.join(CACHE, pid)
main = get(g['url'], os.path.join(d, os.path.basename(g['url'])))
for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=main)
roots = []
for n in (1, 2, 3):
    pre = f'preset_0{n}_'
    keep = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.startswith(pre)]
    pole = next(o for o in keep if o.name == pre + 'pole')
    bb = [pole.matrix_world @ Vector(c) for c in pole.bound_box]
    base = Vector(((min(b.x for b in bb) + max(b.x for b in bb)) / 2, (min(b.y for b in bb) + max(b.y for b in bb)) / 2, min(b.z for b in bb)))
    tot = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in keep)
    root = bpy.data.objects.new(f'pole_{n}', None); bpy.context.scene.collection.objects.link(root)
    root.location = (n * 3.0, 0, 0)   # side by side in the file; the game takes each root's children at its origin
    for o in keep:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        o.location -= base
        o.parent = root
        o.matrix_parent_inverse = root.matrix_world.inverted()
        if tot > BUDGET and len(o.data.polygons) > 60:
            m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = max(0.04, BUDGET / tot); m.use_collapse_triangulate = True
    roots.append(root)
    print('[poles] preset', n, 'tris', tot)
for o in list(bpy.context.scene.objects):
    if o.type == 'MESH' and (o.parent is None or o.parent not in roots): bpy.data.objects.remove(o)
for r in roots: r.location = (0, 0, 0)
for img in bpy.data.images:
    if max(img.size) > 256:
        k = 256 / max(img.size); img.scale(int(img.size[0] * k), int(img.size[1] * k))
out = os.path.join(OUT, 'power_poles.glb')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True, export_image_format='JPEG', export_jpeg_quality=90)
print('[poles] wrote', out)
