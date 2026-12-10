"""r12-props: Blender (headless) prep of the imported realistic props (fetch.py downloads them).
   blender -b --python games/bushed/tools/blender/imports/prep.py -- [--probe] [ids...]
Each model: import, every transform applied, junk nodes dropped (backdrops, ground discs, cameras), joined (material
slots kept: one draw per material), re-oriented and scaled to its real-world size (Poly Haven is metric already;
Sketchfab models get the size in catalog.py), decimated with Blender's edge collapse to the game budget (UV seams
kept), weighted normals, origin at the bottom centre. Heavy models also carry a second, coarser mesh named
`<id>_lod1` (same materials) for distance. Textures: the source's PBR maps (albedo, normal, ORM) capped by the prop's
size (1k only over 2.2 m, 512 down to 25 cm, 256 below; a step lower with 3+ materials; normal / ORM a step lower), JPEG unless the
material needs alpha. Writes games/bushed/public/assets/models/imports/<id>.glb and imports.json (tris, size, credits).
--probe only prints each source's raw size, triangle count, objects and materials (to fill catalog.py)."""
import bpy, sys, json, os, math, mathutils, glob, re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from catalog import CAT  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
SRC = os.path.join(ROOT, 'out', 'bushed', 'imports_dl')
OUT = os.path.join(ROOT, 'games', 'bushed', 'public', 'assets', 'models', 'imports')
LOD_AT = 1800  # models over this many triangles also get a lod1 mesh


def source_file(key):
    d = os.path.join(SRC, key)
    for pat in ('*.gltf', '*.glb', '**/*.gltf', '**/*.glb'):
        f = sorted(glob.glob(os.path.join(d, pat), recursive=True))
        if f:
            return f[0]
    raise FileNotFoundError(key)


def load(key, job):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=source_file(key))
    drop = re.compile(job['drop'], re.I) if job.get('drop') else None
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH' or (drop and drop.search(o.name)) or (drop and o.data and drop.search(o.data.name)):
            if o.type == 'MESH':
                bpy.data.objects.remove(o, do_unlink=True)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in bpy.context.scene.objects:
        o.select_set(o in meshes)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.make_single_user(object=True, obdata=True)
    for o in meshes:
        if o.data.shape_keys:  # baked to the basis: modifiers cannot be applied over shape keys
            o.shape_key_clear()
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    return ob


def bounds(ob):
    bb = [ob.matrix_world @ v.co for v in ob.data.vertices]
    mn = mathutils.Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = mathutils.Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    return mn, mx


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def probe(key, job):
    ob = load(key, job)
    mn, mx = bounds(ob)
    s = mx - mn
    mats = [m.name for m in ob.data.materials if m]
    imgs = sorted({f'{i.size[0]}' for i in bpy.data.images})
    print('PROBE', key, json.dumps({'size_xyz_zup': [round(s.x, 3), round(s.y, 3), round(s.z, 3)], 'tris': tris(ob), 'mats': mats[:8], 'nmats': len(mats), 'imgs': imgs}), flush=True)


def uses_alpha(key, ob):
    """alpha only where the source glTF says so (alphaMode BLEND / MASK on a material the joined mesh still uses)"""
    f = source_file(key)
    try:
        if f.endswith('.glb'):
            with open(f, 'rb') as fh:
                fh.read(12)
                n = int.from_bytes(fh.read(4), 'little')
                fh.read(4)
                doc = json.loads(fh.read(n))
        else:
            doc = json.load(open(f))
    except Exception as e:  # noqa
        print('alpha?', key, e)
        return False
    used = {m.name for m in ob.data.materials if m}
    return any(m.get('alphaMode', 'OPAQUE') != 'OPAQUE' and m.get('name', '') in used for m in doc.get('materials', []))


def flatten(ob):
    """lay a long thin thing down: rotate its principal axis (PCA of the vertices) into the horizontal plane"""
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    c = sum(vs, mathutils.Vector()) / len(vs)
    cov = mathutils.Matrix(((0, 0, 0), (0, 0, 0), (0, 0, 0)))
    for v in vs:
        d = v - c
        for i in range(3):
            for j in range(3):
                cov[i][j] += d[i] * d[j]
    a = mathutils.Vector((1, 1, 1)).normalized()
    for _ in range(60):  # power iteration: the main axis
        a = (cov @ a).normalized()
    flat = mathutils.Vector((a.x, a.y, 0))
    if flat.length < 1e-6:
        flat = mathutils.Vector((0, 1, 0))
    q = a.rotation_difference(flat.normalized())
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = q
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)


def decimate(ob, budget):
    t0 = tris(ob)
    if t0 > budget:
        m = ob.modifiers.new('dec', 'DECIMATE')
        m.decimate_type = 'COLLAPSE'
        m.ratio = budget / t0
        m.use_collapse_triangulate = True
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier='dec')
    return t0


def normals(ob):
    bpy.context.view_layer.objects.active = ob
    try:
        bpy.ops.object.shade_smooth()
        wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
        wn.keep_sharp = True
        wn.weight = 50
        bpy.ops.object.modifier_apply(modifier='wn')
    except Exception as e:  # noqa
        print('normals', e)


def one(key, job, src_meta):
    ob = load(key, job)
    rx, ry, rz = job.get('rot', [0, 0, 0])
    if rx or ry or rz:
        ob.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    if job.get('flat'):
        flatten(ob)
    # real-world size: Blender is Z-up here (glTF Y-up -> Blender Z-up on import)
    mn, mx = bounds(ob)
    s = mx - mn
    k = 1.0
    if job.get('h'):
        k = job['h'] / s.z
    elif job.get('L'):
        k = job['L'] / max(s.x, s.y, s.z)
    elif job.get('s'):
        k = job['s']
    if abs(k - 1) > 1e-4:
        ob.scale = (k, k, k)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    t0 = tris(ob)
    budget = job.get('faces', 1500)
    lod = None
    if min(t0, budget) > LOD_AT:
        # the distance mesh: a copy decimated to a third of the game budget (min 300 triangles)
        lod = ob.copy()
        lod.data = ob.data.copy()
        bpy.context.scene.collection.objects.link(lod)
        decimate(lod, max(300, budget // 3))
    decimate(ob, budget)
    if tris(ob) > budget * 1.3:
        print('WARN', key, 'decimate stuck at', tris(ob), flush=True)
    normals(ob)
    if lod:
        normals(lod)
    mn, mx = bounds(ob)
    off = mathutils.Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in [ob] + ([lod] if lod else []):
        o.location = off
        bpy.context.view_layer.objects.active = o
        for oo in bpy.context.scene.objects:
            oo.select_set(oo == o)
        bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    mn, mx = bounds(ob)
    size = mx - mn
    longest = max(size.x, size.y, size.z)
    cap = job.get('tex', 1024 if longest > 2.2 else 512 if longest > 0.25 else 256)
    if len(ob.data.materials) >= 3 and 'tex' not in job:
        cap = max(256, cap // 2)  # several material sets: each one smaller
    for img in bpy.data.images:
        if not img.size[0]:
            continue
        aux = any(t in img.name.lower() for t in ('nor', 'arm', 'rough', 'metal', 'orm', 'occlusion', 'ao', 'spec'))
        c = cap if not aux else max(256, cap // 2)
        if img.size[0] > c or img.size[1] > c:
            r = c / max(img.size[0], img.size[1])
            img.scale(max(4, int(img.size[0] * r)), max(4, int(img.size[1] * r)))
    alpha = uses_alpha(key, ob) or job.get('alpha', False)
    ob.name = key
    ob.data.name = key
    if lod:
        lod.name = key + '_lod1'
        lod.data.name = key + '_lod1'
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, key + '.glb')
    for o in bpy.context.scene.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO' if alpha else 'JPEG', export_image_quality=85,
                              export_yup=True, export_apply=True, export_materials='EXPORT', export_texcoords=True, export_normals=True,
                              export_animations=False, export_tangents=False, export_extras=False)
    info = {'tris': tris(ob), 'lod1': tris(lod) if lod else 0, 'src_tris': t0, 'size': [round(size.x, 3), round(size.z, 3), round(size.y, 3)],
            'mats': len(ob.data.materials), 'alpha': alpha, 'kb': os.path.getsize(out) // 1024, 'tex': cap}
    info.update({k2: src_meta.get(k2) for k2 in ('source', 'name', 'author', 'licence', 'url')})
    print('IMPORT', key, json.dumps(info), flush=True)
    return info


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    do_probe = '--probe' in argv
    want = [a for a in argv if not a.startswith('--')]
    meta_p = os.path.join(OUT, 'imports.json')
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    keys = want or [k for k in sorted(os.listdir(SRC)) if os.path.exists(os.path.join(SRC, k, 'source.json'))]
    for k in keys:
        job = CAT.get(k, {})
        if job.get('skip') and not want:
            continue
        try:
            if do_probe:
                probe(k, job)
            else:
                src_meta = json.load(open(os.path.join(SRC, k, 'source.json')))
                meta[k] = one(k, job, src_meta)
        except Exception as e:  # noqa
            print('FAIL', k, repr(e)[:300], flush=True)
    if not do_probe:
        os.makedirs(OUT, exist_ok=True)
        json.dump(meta, open(meta_p, 'w'), indent=1, sort_keys=True)
