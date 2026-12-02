"""Poly Haven props (CC0) inside the cabin build: import the glTF, decimate heavy ones, remap every material's UVs into
the shared props atlas (textures.py packed their texture sets), swap glass/flame/artwork materials for the cabin's
own (glass, lamp glow, Pépère's photographs), then place copies in game space. Each placed copy becomes part of a
node's mesh when build.py joins the node together.
"""
import glob, os, math
import numpy as np
import bpy
import bmesh
from lib import g2b

DL = None          # set by build.py
RECTS = {}         # 'pid/material' -> [u0, v0, u1, v1]
CLOTH = {}         # cloth atlas rects
_cache = {}        # pid -> prepared template object (hidden)
PLACED = {}        # node -> [objects]

# triangle budgets for the heavy sources
BUDGET = {   # art direction v3: realistic low-poly (props 200-2k, furniture 1-5k triangles)
    'Lantern_01': 1200, 'vintage_oil_lamp': 1000, 'bolt_action_rifle_7_62': 2000, 'Rockingchair_01': 2000, 'rubber_boots': 1500,
    'vintage_suitcase': 1500, 'tree_stump_01': 1500, 'rock_moss_set_01': 1500, 'dead_tree_trunk': 1500, 'wooden_bucket_01': 800,
    'wooden_bucket_02': 1000, 'Barrel_01': 1200, 'wooden_ladder': 1200, 'stone_fire_pit': 1500, 'wicker_basket_01': 1200,
    'mantel_clock_01': 1200, 'metal_jerrycan': 800, 'wooden_crate_01': 800, 'hanging_picture_frame_01': 300,
    'hanging_picture_frame_02': 400, 'standing_picture_frame_01': 300, 'postcard_set_01': 300, 'wooden_candlestick': 400,
    'round_spectacles': 400, 'pocket_watch': 400, 'mousetrap': 300, 'wooden_spoon': 200,
    'snowshoes': 2000, 'jacket': 2500, 'long_life_food': 600, 'book_encyclopedia_set_01': 800,
}
DEFAULT_BUDGET = 600

PHOTO_SLOTS = {'hanging_picture_frame_01': 'photo_3', 'hanging_picture_frame_02': 'photo_1', 'standing_picture_frame_01': 'photo_6'}


EXTRA = {'snowshoes': 'sketchfab/871d7adf536b45c5b2c27f7e2f15e33e/scene.gltf', 'jacket': 'sketchfab/730e9269cdb647f1898b2b87190d6b4e/scene.gltf'}
SKIP_MATS = {'snowshoes': ('Material_0', 'Material_1')}


def _gltf(pid):
    if pid in EXTRA:
        return os.path.join(DL, EXTRA[pid])
    g = glob.glob(os.path.join(DL, 'models', pid, '*.gltf'))
    return g[0] if g else None


def _decimate(ob, target):
    """collapse-decimate toward `target` triangles (repeated: scans with seams stall in one pass), then, if the mesh
    still refuses, a planar dissolve pass and one more collapse"""
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    for it in range(8):
        me = ob.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if n <= target * 1.1:
            return
        mod = ob.modifiers.new('dec', 'DECIMATE')
        if it in (2, 4):
            mod.decimate_type = 'DISSOLVE'; mod.angle_limit = 0.25 if it == 2 else 0.45
        else:
            mod.ratio = max(0.002, target / n)
            mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)


def _remap(ob, pid):
    me = ob.data
    uvl = me.uv_layers[0] if me.uv_layers else None
    if uvl is None:
        return
    # keep only the first uv layer, named UVMap
    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[-1])
    uvl.name = 'UVMap'
    mats = [s.material for s in ob.material_slots]
    slot_map = {}
    uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    drop = set()
    for p in me.polygons:
        m = mats[p.material_index] if p.material_index < len(mats) else None
        mname = m.name if m else ''
        low = mname.lower()
        li = list(p.loop_indices)
        if mname in SKIP_MATS.get(pid, ()):
            drop.add(p.index); continue
        if 'artwork' in low and pid in PHOTO_SLOTS:
            r = CLOTH.get(PHOTO_SLOTS[pid])
            if r:
                q = uv[li]
                a0, b0 = q.min(0); a1, b1 = q.max(0)
                q = (q - [a0, b0]) / np.maximum([a1 - a0, b1 - b0], 1e-6)
                uv[li] = np.stack([r[0] + q[:, 0] * (r[2] - r[0]), r[1] + q[:, 1] * (r[3] - r[1])], 1)
            slot_map[p.index] = 'cloth'
            continue
        if 'glass' in low:
            if 'picture_frame' in pid:
                drop.add(p.index); continue
            slot_map[p.index] = 'glow' if pid in ('Lantern_01', 'vintage_oil_lamp', 'wooden_lantern_01') else 'glass_out'
            continue
        if 'flame' in low:
            slot_map[p.index] = 'glow'; continue
        key = f'{pid}/{mname}'
        r = RECTS.get(key)
        if r is None:
            # sibling material without its own atlas cell (e.g. the clean boots): reuse the first cell of this prop
            alt = [k for k in RECTS if k.startswith(pid + '/')]
            r = RECTS[alt[0]] if alt else None
        if r is None:
            slot_map[p.index] = 'props'; continue
        q = uv[li]
        off = np.floor(q.min(0) + 1e-4)
        q = np.clip(q - off, 0, 1)
        uv[li] = np.stack([r[0] + q[:, 0] * (r[2] - r[0]), r[1] + q[:, 1] * (r[3] - r[1])], 1)
        slot_map[p.index] = 'props'
    uvl.data.foreach_set('uv', uv.reshape(-1))
    # materials: rebuild slots as the cabin's own
    names = sorted(set(slot_map.values()))
    me.materials.clear()
    for n in names:
        me.materials.append(bpy.data.materials[n])
    idx = np.array([names.index(slot_map.get(p.index, 'props')) for p in me.polygons], np.int32)
    me.polygons.foreach_set('material_index', idx)
    if drop:
        bm = bmesh.new(); bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(drop)], context='FACES')
        bm.to_mesh(me); bm.free()
    # white vertex colour (the cabin materials multiply it)
    if 'Col' not in me.color_attributes:
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        ca.data.foreach_set('color', np.ones(len(me.loops) * 4, np.float32))
        me.color_attributes.active_color = ca


RETOPO = {'jacket': (2000, 0.028)}   # scans that are rebuilt low (target triangles, remesh voxel in metres)


def _retopo_bake(high, pid):
    """a clean low-poly copy of a scan: voxel remesh (closes the scan's loose shells and seams), collapse to the
    budget, fresh UVs; the scan's colour and its surface detail (tangent normals) are baked from the high-poly into
    the low's cell of the props atlas, so the low keeps the photo look at ~2k triangles"""
    target, voxel = RETOPO[pid]
    low = high.copy(); low.data = high.data.copy(); low.name = f'low_{pid}'
    bpy.context.scene.collection.objects.link(low)
    low.data.materials.clear()
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    rm = low.modifiers.new('rm', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel; rm.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=rm.name)
    # a smooth low surface: the wrinkles go into the normal map, and the UVs come out in a few large islands
    sm = low.modifiers.new('sm', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 6
    bpy.ops.object.modifier_apply(modifier=sm.name)
    _decimate(low, target)
    while len(low.data.uv_layers):
        low.data.uv_layers.remove(low.data.uv_layers[0])
    low.data.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.5, island_margin=0.012, area_weight=0.0, correct_aspect=True, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    # bake targets the size of the jacket's atlas cell (props_d / props_n are the half-size atlas images)
    key = [k for k in RECTS if k.startswith(pid + '/')][0]
    r = RECTS[key]
    dimg = bpy.data.images.get('props_d.jpg'); nimg = bpy.data.images.get('props_n.jpg')
    W = dimg.size[0]
    x0, y0 = int(round(r[0] * W)), int(round(r[1] * W)); x1, y1 = int(round(r[2] * W)), int(round(r[3] * W))
    cw, ch = x1 - x0, y1 - y0
    bm = bpy.data.materials.new(f'bake_{pid}'); bm.use_nodes = True
    low.data.materials.append(bm)
    tn = bm.node_tree.nodes.new('ShaderNodeTexImage')
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
    sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = 0.02; sc.render.bake.max_ray_distance = 0.05
    out = {}
    for kind, typ, pf in (('d', 'DIFFUSE', {'COLOR'}), ('n', 'NORMAL', None)):
        img = bpy.data.images.new(f'{pid}_{kind}', cw, ch, alpha=False, float_buffer=False)
        if kind == 'n':
            img.colorspace_settings.name = 'Non-Color'
        tn.image = img; bm.node_tree.nodes.active = tn
        bpy.ops.object.select_all(action='DESELECT')
        high.select_set(True); low.select_set(True)
        bpy.context.view_layer.objects.active = low
        high.hide_render = False; high.hide_set(False)
        kw = dict(type=typ, use_selected_to_active=True, cage_extrusion=0.02, max_ray_distance=0.05, margin=4)
        if pf:
            kw['pass_filter'] = pf
        bpy.ops.object.bake(**kw)
        out[kind] = np.array(img.pixels[:], np.float32).reshape(ch, cw, 4)
    # paste into the atlas images (pixel rows run bottom-up in both) and write them back to disk for the export
    for kind, atlas in (('d', dimg), ('n', nimg)):
        A = np.array(atlas.pixels[:], np.float32).reshape(atlas.size[1], atlas.size[0], 4)
        A[y0:y1, x0:x1, :3] = out[kind][..., :3]
        atlas.pixels.foreach_set(A.reshape(-1))
        atlas.filepath_raw = bpy.path.abspath(atlas.filepath); atlas.file_format = 'JPEG'
        atlas.save()
    # the low's UVs into the cell, the cabin's props material, white vertex colour
    me = low.data
    uvl = me.uv_layers['UVMap']
    uv = np.empty(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    uv = np.stack([r[0] + uv[:, 0] * (r[2] - r[0]), r[1] + uv[:, 1] * (r[3] - r[1])], 1)
    uvl.data.foreach_set('uv', uv.reshape(-1))
    me.materials.clear(); me.materials.append(bpy.data.materials['props'])
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    ca.data.foreach_set('color', np.ones(len(me.loops) * 4, np.float32))
    me.color_attributes.active_color = ca
    for p in me.polygons:
        p.use_smooth = True
    bpy.data.objects.remove(high, do_unlink=True)
    sc.render.bake.use_selected_to_active = False
    me.calc_loop_triangles()
    print('[props] retopo', pid, len(me.loop_triangles), 'tris, baked', cw, 'x', ch)
    return low


def template(pid):
    if pid in _cache:
        return _cache[pid]
    path = _gltf(pid)
    if not path:
        print('[props] missing', pid); return None
    before = set(o.name for o in bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o.name not in before]
    new_names = [o.name for o in new]
    meshes = [o for o in new if o.type == 'MESH']
    # bake transforms, join, drop empties
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    for o in bpy.context.view_layer.objects:
        o.select_set(o in meshes)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    keep = ob.name
    for n in new_names:
        o = bpy.data.objects.get(n)
        if o is not None and n != keep:
            bpy.data.objects.remove(o, do_unlink=True)
    if pid in EXTRA:
        # scans: bottom-centre origin, metres (the scans come in arbitrary units)
        co = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mn, mx = co.min(0), co.max(0)
        ext = mx - mn
        target = {'snowshoes': 1.25, 'jacket': 0.95}[pid]   # longest extent in metres
        k = target / float(ext.max())
        co = (co - np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])) * k
        ob.data.vertices.foreach_set('co', co.reshape(-1))
        ob.data.update()
    if pid in RETOPO:
        ob = _retopo_bake(ob, pid)
        ob.name = f'tpl_{pid}'
        ob.hide_render = True; ob.hide_viewport = True
        ob['bbox'] = [list(v) for v in ob.bound_box]
        _cache[pid] = ob
        return ob
    if pid in EXTRA:
        # scans arrive as many loose UV islands: weld them so the decimator can collapse across the seams
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-12], context='FACES')
        bm.to_mesh(ob.data); bm.free()
    _decimate(ob, BUDGET.get(pid, DEFAULT_BUDGET))
    _remap(ob, pid)
    ob.name = f'tpl_{pid}'
    ob.hide_render = True; ob.hide_viewport = True
    ob['bbox'] = [list(v) for v in ob.bound_box]
    _cache[pid] = ob
    return ob


def place(node, pid, x, y, z, ry=0.0, s=1.0, rx=0.0, rz=0.0, tint=None, sz=1.0):
    """a copy of prop `pid` at game position (x, y, z) (the prop's own origin: Poly Haven puts it at the bottom
    centre), yaw ry about +Y, optional tilt rx (about game X) / rz (about game Z) applied before the yaw"""
    tpl = template(pid)
    if tpl is None:
        return None
    ob = tpl.copy(); ob.data = tpl.data.copy()
    bpy.context.scene.collection.objects.link(ob)
    ob.hide_render = False; ob.hide_viewport = False
    from mathutils import Matrix
    # game-space tilt then yaw, expressed in Blender axes: game X = Blender X, game Z = Blender -Y, game Y = Blender Z
    M = Matrix.Translation(tuple(g2b(np.array([[x, y, z]]))[0])) @ Matrix.Rotation(ry, 4, 'Z') @ Matrix.Rotation(-rz, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Scale(s, 4) @ Matrix.Scale(sz, 4, (0.0, 1.0, 0.0))
    ob.matrix_world = M
    if tint is not None:
        ca = ob.data.color_attributes['Col']
        n = len(ob.data.loops)
        ca.data.foreach_set('color', np.tile(np.array([*tint, 1.0], np.float32), n))
    PLACED.setdefault(node, []).append(ob)
    return ob


def place_box(rec, node, pid, x, y, z, ry=0.0, s=1.0, shrink=0.9, **kw):
    """place a prop and give it a box collider fitted to its own bounds (yaw ry), so things dropped on it rest on it"""
    ob = place(node, pid, x, y, z, ry=ry, s=s, **kw)
    if ob is None:
        return None
    tpl = template(pid)
    co = np.empty(len(tpl.data.vertices) * 3); tpl.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3) * s
    mn, mx = co.min(0), co.max(0)     # Blender axes: x, y (= -game z), z (= game y)
    cx, cyb, cz = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]
    hx, hz, h = (mx[0] - mn[0]) / 2 * shrink, (mx[1] - mn[1]) / 2 * shrink, mx[2] - mn[2]
    import math
    c, sn = math.cos(ry), math.sin(ry)
    lx, lz = cx, -cyb                 # bounds centre offset in game axes, rotated by the yaw
    rec.box(x + c * lx + sn * lz, y + cz + h / 2, z - sn * lx + c * lz, hx, h / 2, hz, ry, node=node)
    return ob


def place_hull(rec, node, pid, x, y, z, ry=0.0, s=1.0, n=160, **kw):
    """place a prop and give it a convex hull collider from its own (subsampled) vertices"""
    ob = place(node, pid, x, y, z, ry=ry, s=s, **kw)
    if ob is None:
        return None
    me = ob.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(ob.matrix_world)
    w = co @ M[:3, :3].T + M[:3, 3]
    g = np.stack([w[:, 0], w[:, 2], -w[:, 1]], 1)   # Blender -> game
    idx = np.linspace(0, len(g) - 1, min(n, len(g))).astype(int)
    pts = g[idx]
    # always include the extremes so the hull is not undersized
    for k in range(3):
        pts = np.vstack([pts, g[g[:, k].argmin()], g[g[:, k].argmax()]])
    rec.hull(pts.reshape(-1).tolist(), node=node)
    return ob


def size(pid):
    """bounding box size (game x, y, z) of the template"""
    tpl = template(pid)
    bb = np.array(tpl['bbox'])
    mn, mx = bb.min(0), bb.max(0)
    d = mx - mn
    return (float(d[0]), float(d[2]), float(d[1]))


def bottom(pid):
    tpl = template(pid)
    bb = np.array(tpl['bbox'])
    return float(bb.min(0)[2])
