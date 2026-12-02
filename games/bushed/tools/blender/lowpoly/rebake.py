# Route B rebake of the procedural creatures (round 7, art direction v3: creatures 5-15k triangles): the runtime
# anatomy build is dumped by src/creatures/dev/bake.html (geometry, skin, bones, pages), rebuilt here as a skinned
# mesh on an armature with the rig's own joints, decimated to the budget (weights and UVs carried by the collapse),
# the high-poly detail baked into a SUBTLE tangent-space normal map (optionally with skin folds or fur clumps added
# to the high first), and exported as public/assets/models/creatures/cryptids/baked/<id>.glb with the photo-sourced
# colour and sd pages (and <id>_fur.png when the creature grows fur). The game loads it in place of the runtime
# build (src/creatures/baked.ts, cache.ts loader()); the clips drive the joints by name, as before.
#   node <scratch>/dump.cjs <dump dir> squonk,teakettler,...      (writes <id>.json, <id>_col/_sd/_fur.png)
#   blender -b --python rebake.py -- <dump dir> <out dir> [ids...]
import bpy, bmesh, json, sys, os, math, shutil
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
DUMP, OUT = argv[0], argv[1]
# id: (triangle budget, detail added to the high before the normal bake, normal strength 0..1)
SPEC = {
    'bigfoot': (12000, 'clumps', 0.5), 'granny': (14000, 'folds', 0.45), 'gumberoo': (10000, 'scales', 0.5),
    'dingbat': (5000, 'clumps', 0.45), 'squonk': (10000, 'folds', 0.8), 'hidebehind': (12000, 'clumps', 0.5),
    'agropelter': (9000, 'clumps', 0.5), 'snag': (3000, 'bark', 0.6), 'teakettler': (9000, 'clumps', 0.75),
    'wasset': (9000, 'clumps', 0.5),
}
# reshapes toward a real animal (game axes x, y up, z forward), applied to the high before the decimation:
# [bones, scale, pivot bone] (vertices move by their total weight on those bones)
RESHAPE = {
    # the Teakettler: a smaller face on a leaner, longer body (it read as an orange puffball with a big face)
    'teakettler': [(['head', 'jaw', 'nose', 'eyeL', 'lidL', 'earL', 'eyeR', 'lidR', 'earR'], (0.84, 0.84, 0.86), 'head'),
                   (['root', 'chest', 'hips'], (0.86, 0.88, 1.08), 'root')],
    # the Squonk: a little less of a blob (narrower, the belly up off the ground)
    'squonk': [(['body', 'belly', 'chest', 'root'], (0.9, 0.93, 1.0), 'body')],
}
# output names (the model version's name in the game)
OUTNAME = {'snag': 'agrosnag'}
IDS = argv[2:] or list(SPEC)


def g2b(p):
    return (p[0], -p[2], p[1])


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def build_high(d, name):
    V = np.array(d['verts'], np.float64).reshape(-1, 3)
    n = len(V)
    F = np.array(d['index'] if d['index'] else range(n), np.int64).reshape(-1, 3)
    verts = [g2b(v) for v in V]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], F.tolist())
    me.update()
    uv = np.array(d['uvs'], np.float64).reshape(-1, 2)
    ul = me.uv_layers.new(name='UVMap')
    li = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', li)
    ul.data.foreach_set('uv', uv[li].astype(np.float32).ravel())
    if d.get('normals'):
        N = np.array(d['normals'], np.float64).reshape(-1, 3)
        me.normals_split_custom_set_from_vertices([g2b(v) for v in N])
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def build_armature(d, name):
    ad = bpy.data.armatures.new(name); ao = bpy.data.objects.new(name, ad)
    bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    eb = []
    for b in d['bones']:
        e = ad.edit_bones.new(b['name'])
        h = Vector(g2b(b['pos'])); e.head = h; e.tail = h + Vector((0, 0, 0.02))
        eb.append(e)
    for i, b in enumerate(d['bones']):
        if b['parent'] >= 0: eb[i].parent = eb[b['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')
    return ao


def skin(ob, ao, d):
    names = [b['name'] for b in d['bones']]
    groups = [ob.vertex_groups.new(name=n) for n in names]
    SI = np.array(d['skinIndex'], np.int64).reshape(-1, 4); SW = np.array(d['skinWeight'], np.float64).reshape(-1, 4)
    for v in range(len(SI)):
        for c in range(4):
            w = SW[v, c]
            if w > 1e-4: groups[SI[v, c]].add([v], float(w), 'ADD')
    m = ob.modifiers.new('arm', 'ARMATURE'); m.object = ao
    ob.parent = ao


def add_detail(ob, kind, size):
    """the high's extra detail for the normal bake: skin folds, fur clumps, scale bumps or bark grain"""
    if not kind: return
    t = bpy.data.textures.new('det', 'VORONOI' if kind in ('clumps', 'scales') else 'STUCCI' if kind == 'folds' else 'CLOUDS')
    if kind == 'clumps': t.noise_scale = 0.012 * max(1, size); t.distance_metric = 'DISTANCE'
    elif kind == 'scales': t.noise_scale = 0.02 * max(1, size)
    elif kind == 'folds': t.noise_scale = 0.05 * max(0.5, size); t.turbulence = 3.0; t.stucci_type = 'WALL_IN'
    else: t.noise_scale = 0.08
    sub = ob.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    m = ob.modifiers.new('disp', 'DISPLACE'); m.texture = t; m.texture_coords = 'OBJECT'
    m.strength = {'clumps': 0.004, 'scales': 0.003, 'folds': 0.006, 'bark': 0.01}[kind] * max(0.4, size); m.mid_level = 0.5


for id in IDS:
    budget, kind, strength = SPEC[id]
    reset()
    d = json.load(open(os.path.join(DUMP, id + '.json')))
    hi = build_high(d, id + '_hi')
    ao = build_armature(d, id + '_rig')   # (object names must not collide with bone names: glTF loaders rename duplicates)
    skin(hi, ao, d)
    for bones, sc3, piv in RESHAPE.get(id, []):
        pb = next(b for b in d['bones'] if b['name'] == piv); P0 = Vector(g2b(pb['pos'])); S = (sc3[0], sc3[2], sc3[1])
        gi = {hi.vertex_groups[n].index for n in bones if n in hi.vertex_groups}
        for v in hi.data.vertices:
            w = sum(g.weight for g in v.groups if g.group in gi)
            if w < 0.01: continue
            t = Vector((P0.x + (v.co.x - P0.x) * S[0], P0.y + (v.co.y - P0.y) * S[1], P0.z + (v.co.z - P0.z) * S[2]))
            v.co = v.co + (t - v.co) * min(1.0, w)
    # the low: a decimated copy (collapse keeps the groups and the UVs)
    lo = hi.copy(); lo.data = hi.data.copy(); lo.name = id + '_mesh'
    bpy.context.scene.collection.objects.link(lo)
    for m in list(lo.modifiers): lo.modifiers.remove(m)
    lo.data.calc_loop_triangles(); n0 = len(lo.data.loop_triangles)
    bpy.ops.object.select_all(action='DESELECT'); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    if n0 > budget:
        dm = lo.modifiers.new('dec', 'DECIMATE'); dm.ratio = budget / n0; dm.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='dec')
    bm = bmesh.new(); bm.from_mesh(lo.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(lo.data); bm.free()
    lo.data.calc_loop_triangles(); n1 = len(lo.data.loop_triangles)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    am = lo.modifiers.new('arm', 'ARMATURE'); am.object = ao
    P = np.array([v.co[:] for v in hi.data.vertices]); size = float(np.linalg.norm(P.max(0) - P.min(0)))
    # ---- pages
    col = bpy.data.images.load(os.path.join(DUMP, id + '_col.png')); col.colorspace_settings.name = 'sRGB'
    sd = bpy.data.images.load(os.path.join(DUMP, id + '_sd.png')); sd.colorspace_settings.name = 'Non-Color'
    W, H = col.size
    nrm = bpy.data.images.new(id + '_nrm', W, H, alpha=False); nrm.colorspace_settings.name = 'Non-Color'
    mat = bpy.data.materials.new(id); mat.use_nodes = True; nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = col; nt.links.new(tc.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tc.outputs['Alpha'], bsdf.inputs['Alpha'])
    ts = nt.nodes.new('ShaderNodeTexImage'); ts.image = sd; sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(ts.outputs['Color'], sep.inputs['Color']); nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = nrm
    lo.data.materials.clear(); lo.data.materials.append(mat)
    hi.data.materials.clear(); hi.data.materials.append(bpy.data.materials.new(id + '_hi'))
    # ---- the normal bake: the high (with its added detail) onto the low, tangent space
    add_detail(hi, kind, size)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
    nt.nodes.active = tn
    bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    am.show_viewport = False; am.show_render = False
    bpy.ops.object.bake(type='NORMAL', use_selected_to_active=True, cage_extrusion=0.015 * size, max_ray_distance=0.05 * size, normal_space='TANGENT', margin=8)
    am.show_viewport = True; am.show_render = True
    # subtle: halfway back to flat
    a = np.array(nrm.pixels[:], np.float32).reshape(H, W, 4)
    flat = np.array([0.5, 0.5, 1.0], np.float32)
    # rays that missed (or hit the far side) leave normals turned right over: flatten them
    bad = a[..., 2] < 0.62
    a[bad, :3] = flat
    a[..., :3] = flat + (a[..., :3] - flat) * strength
    nrm.pixels[:] = a.ravel()
    nrm.filepath_raw = os.path.join(OUT, '_' + id + '_nrm.png'); nrm.file_format = 'PNG'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    # ---- export: the armature and the low only, no clips
    bpy.data.objects.remove(hi, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT'); ao.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = ao
    os.makedirs(OUT, exist_ok=True)
    oname = OUTNAME.get(id, id)
    path = os.path.join(OUT, oname + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
                              export_animations=False, export_skins=True, export_all_influences=False, export_def_bones=False,
                              export_image_format='AUTO', export_texcoords=True, export_normals=True, export_tangents=False,
                              export_materials='EXPORT', export_extras=False)
    fur = os.path.join(DUMP, id + '_fur.png')
    if os.path.exists(fur): shutil.copy(fur, os.path.join(OUT, oname + '_fur.png'))
    print('BAKED', id, 'tris', n0, '->', n1, 'size', round(size, 2), os.path.getsize(path) // 1024, 'KB')
