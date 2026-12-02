# Grosnez's street furniture from Poly Haven (CC0): downloads the 1k glTF and re-exports it as one .glb, realistic
# LOW-POLY: decimated to a per-asset triangle budget (silhouette kept, facets may show), textures brought down to
# 256 px (the game shows them with nearest magnification), origin at the base centre, +Z forward.
#   blender -b --python tools/blender/town/fetch_models.py -- <cache dir>
import bpy, json, os, sys, urllib.request
from mathutils import Vector
CACHE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/ph_models'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../public/assets/models/town')
IDS = ['covered_car', 'utility_box_01', 'street_lamp_01', 'painted_wooden_bench', 'metal_trash_can', 'propane_tank', 'wooden_crate_01', 'Barrel_01', 'old_tyre', 'wooden_picnic_table']
MAX_TRIS = 8000
# triangle budget per asset (small props 200-2k, a parked car more) and texture size
BUDGET = {'covered_car': 2400, 'utility_box_01': 500, 'street_lamp_01': 1400, 'painted_wooden_bench': 630, 'metal_trash_can': 1800,
          'propane_tank': 700, 'wooden_crate_01': 500, 'Barrel_01': 900, 'old_tyre': 700, 'wooden_picnic_table': 1200}
TEX = {'covered_car': 512}
UA = {'User-Agent': 'bushed-model-fetch'}
def get(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(path, 'wb') as f: f.write(r.read())
    return path
for pid in IDS:
    files = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{pid}', headers=UA), timeout=60))
    g = files['gltf']['1k']['gltf']
    d = os.path.join(CACHE, pid)
    main = get(g['url'], os.path.join(d, os.path.basename(g['url'])))
    for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=main)
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    # small street furniture only needs 512 px maps (memory: the town is seen all at once)
    lim = TEX.get(pid, 256)
    for img in bpy.data.images:
        if img.size[0] > lim or img.size[1] > lim:
            k = lim / max(img.size[0], img.size[1]); img.scale(max(1, int(img.size[0] * k)), max(1, int(img.size[1] * k)))
    tot = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)
    budget = BUDGET.get(pid, MAX_TRIS)
    if tot > budget:
        for o in obs:
            m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = max(0.02, budget / tot); m.use_collapse_triangulate = True
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
    print(f'[fetch] {pid} size', [round(mx[i] - mn[i], 3) for i in range(3)], 'tris', tot, '->', min(tot, budget))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, pid + '.glb'), export_format='GLB', export_apply=True, export_image_format='AUTO')
