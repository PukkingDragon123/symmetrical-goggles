"""Sky-light map: one 2048 atlas over every static surface (UV1 'lightmap'), baked with Cycles as the light a white
sky delivers to each texel, inter-reflections included (DIFFUSE, direct + indirect, no colour). In the game it is the
glTF occlusion map: it scales only the ambient/hemisphere light, so the cabin is dim inside where the sky can't reach
through the windows, darker in corners and under the bunk and the eaves, and open ground surfaces stay at 1.

Moving parts (door leaves, drawers, the stove door, the thermometer column) are not baked: their lightmap UVs point
at a small constant patch in the corner of the atlas.
"""
import os, time
import numpy as np
import bpy

SIZE = 1024
PATCH = 12          # px: the constant patch for the moving parts (top right)
PATCH_VALUE = 0.62


def _select(objs):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def _components(me):
    """connected parts of a mesh whose faces only share vertex positions (the builder writes separate vertices per
    face): label propagation over the polygon edges of position-welded vertices. Returns (labels per polygon, n)."""
    nv = len(me.vertices)
    co = np.empty(nv * 3, np.float64); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    q = np.round(co / 0.002).astype(np.int64)
    _, vid = np.unique(q, axis=0, return_inverse=True)
    vid = vid.reshape(-1)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    ls = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', lt)
    cv = vid[lv]
    # edges: each loop to the next loop of its polygon
    nxt = np.arange(len(lv)) + 1
    last = ls + lt - 1
    nxt[last] = ls
    a, b = cv, cv[nxt]
    lab = np.arange(cv.max() + 1)
    for _ in range(400):
        m = np.minimum(lab[a], lab[b])
        old = lab.copy()
        np.minimum.at(lab, a, m); np.minimum.at(lab, b, m)
        lab = lab[lab]
        if np.array_equal(lab, old):
            break
    poly_lab = lab[cv[ls]]
    uniq, inv = np.unique(poly_lab, return_inverse=True)
    return inv, len(uniq)


def _poly_areas(me):
    a = np.empty(len(me.polygons), np.float64); me.polygons.foreach_get('area', a)
    return a


def unwrap(static, moving, margin=float(os.environ.get('CABIN_MARGIN', '0.001')), big=float(os.environ.get('CABIN_BIG', '0.12'))):
    """lightmap UVs. Parts with more than `big` m2 of surface (logs, boards, the floor, roof, walls...) get real
    islands (smart project, then all objects packed together into one square); small parts (jars, nails, shakes,
    props) take a single point of the map: the lightmap UV of the nearest big surface (they sit on it)."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    t0 = time.time()
    for o in static + moving:
        me = o.data
        lm = me.uv_layers.get('lightmap') or me.uv_layers.new(name='lightmap')
        me.uv_layers.active = lm
        me.uv_layers['UVMap'].active_render = True
    info = {}
    for o in static:
        me = o.data
        lab, n = _components(me)
        ar = _poly_areas(me)
        comp_area = np.bincount(lab, weights=ar, minlength=n)
        large = comp_area[lab] > big
        info[o.name] = (lab, large)
        me.polygons.foreach_set('select', large)
    print('[bake] components', {k: (int(v[0].max()) + 1, int(v[1].sum())) for k, v in info.items()}, round(time.time() - t0, 1), 's')
    _select(static)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    # concave-shape packing (islands nest into each other's gaps) fills the square far better than bounding boxes
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', margin_method='FRACTION',
                            margin=margin, shape_method=os.environ.get('CABIN_PACK', 'CONCAVE'))
    bpy.ops.object.mode_set(mode='OBJECT')
    k = 1.0 - (PATCH + 4) / SIZE
    # BVH of every big face (world space) with its lightmap UVs, for the small parts
    tris, tuv = [], []
    for o in static:
        me = o.data
        lab, large = info[o.name]
        lm = me.uv_layers['lightmap']
        uv = np.empty(len(me.loops) * 2, np.float32); lm.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * k
        lm.data.foreach_set('uv', uv.reshape(-1))
        mw = o.matrix_world
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(mw); cw = co @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles()
        lt = me.loop_triangles
        tv = np.empty(len(lt) * 3, np.int64); lt.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
        tl = np.empty(len(lt) * 3, np.int64); lt.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
        tp = np.empty(len(lt), np.int64); lt.foreach_get('polygon_index', tp)
        sel = large[tp]
        tris.append(cw[tv[sel]]); tuv.append(uv[tl[sel]])
    T_ = np.concatenate(tris); U_ = np.concatenate(tuv)
    verts = T_.reshape(-1, 3).tolist()
    polys = [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T_))]
    bvh = BVHTree.FromPolygons(verts, polys, all_triangles=True)
    for o in static:
        me = o.data
        lab, large = info[o.name]
        lm = me.uv_layers['lightmap']
        uv = np.empty(len(me.loops) * 2, np.float32); lm.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        ls = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_start', ls)
        lt = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('loop_total', lt)
        ce = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', ce); ce = ce.reshape(-1, 3)
        M = np.array(o.matrix_world); cw = ce @ M[:3, :3].T + M[:3, 3]
        small = np.where(~large)[0]
        if len(small):
            # one sample per small part, at its area-weighted centre
            ar = _poly_areas(me)
            labs = lab[small]
            ul = np.unique(labs)
            for L in ul:
                fs = small[labs == L]
                w = ar[fs] + 1e-9
                c = (cw[fs] * w[:, None]).sum(0) / w.sum()
                hit = bvh.find_nearest(Vector(c))
                if hit[0] is None:
                    continue
                ti = hit[2]
                p = np.array(hit[0]); A, B, C = T_[ti]
                v0, v1, v2 = B - A, C - A, p - A
                d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
                den = d00 * d11 - d01 * d01 + 1e-12
                bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den; bu = 1 - bv - bw
                t = U_[ti]
                pt = t[0] * bu + t[1] * bv + t[2] * bw
                for f in fs:
                    uv[ls[f]:ls[f] + lt[f]] = pt
        lm.data.foreach_set('uv', uv.reshape(-1))
    pu, pv = 1.0 - (PATCH / 2) / SIZE, 1.0 - (PATCH / 2) / SIZE
    for o in moving:
        lm = o.data.uv_layers['lightmap']
        lm.data.foreach_set('uv', np.tile(np.array([pu, pv], np.float32), len(o.data.loops)))
    # coverage: the share of the map the big faces' islands actually use
    cov = 0.0
    for o in static:
        me = o.data; lab, large = info[o.name]
        lm = me.uv_layers['lightmap']
        uv = np.empty(len(me.loops) * 2, np.float32); lm.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        me.calc_loop_triangles()
        tl = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
        tp = np.empty(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('polygon_index', tp)
        A, B, C = uv[tl[:, 0]], uv[tl[:, 1]], uv[tl[:, 2]]
        ar = np.abs((B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])) / 2
        cov += float(ar[large[tp]].sum())
        sel = large[tp]
        if sel.any():
            P = np.concatenate([A[sel], B[sel], C[sel]])
            print('[bake] bbox', o.name, P.min(0).round(3), P.max(0).round(3), 'area', round(float(ar[sel].sum()), 4), 'tris', int(sel.sum()))
    print('[bake] coverage', round(cov, 3))
    print('[bake] unwrap', round(time.time() - t0, 1), 's')


def bake(static, img_path, samples=64):
    t0 = time.time()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 6; sc.cycles.glossy_bounces = 0; sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.render.bake.margin = 2
    sc.render.bake.use_selected_to_active = False   # the jacket's retopo bake leaves it on
    w = bpy.data.worlds.get('bakeworld') or bpy.data.worlds.new('bakeworld')
    sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = 1.0
    img = bpy.data.images.get('lightmap_bake') or bpy.data.images.new('lightmap_bake', SIZE, SIZE, alpha=False, float_buffer=True)
    # every material of the baked objects gets the target image as its active node; lamp glow is switched off
    mats = set()
    for o in static:
        for s in o.material_slots:
            if s.material:
                mats.add(s.material)
    restore = []
    for m in mats:
        nt = m.node_tree
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; n.name = '__bake'
        nt.nodes.active = n
        for b in nt.nodes:
            if b.type == 'BSDF_PRINCIPLED' and b.inputs['Emission Strength'].default_value > 0:
                restore.append((b, b.inputs['Emission Strength'].default_value))
                b.inputs['Emission Strength'].default_value = 0.0
    _select(static)
    # Cycles bakes into the render-active UV map: switch to the lightmap for the bake, back to UVMap afterwards
    for o in static:
        o.data.uv_layers['lightmap'].active_render = True
    img.pixels.foreach_set(np.zeros(SIZE * SIZE * 4, np.float32))
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=2, use_clear=False, use_selected_to_active=False)
    for o in static:
        o.data.uv_layers['UVMap'].active_render = True
    for b, v in restore:
        b.inputs['Emission Strength'].default_value = v
    for m in mats:
        n = m.node_tree.nodes.get('__bake')
        if n:
            m.node_tree.nodes.remove(n)
    a = np.array(img.pixels[:], np.float32).reshape(SIZE, SIZE, 4)[::-1, :, 0]  # Blender rows run bottom-up
    print('[bake] cycles', round(time.time() - t0, 1), 's', 'mean', float(a.mean()))
    return a


def finish(a, path, floor=0.27, gamma=0.58):
    """denoise lightly, lift the floor (bounce light the bake misses, readability), write the 8-bit map"""
    v = np.clip(a, 0, 1.5).astype(np.float32)
    # 3x3 blur (the bake margin keeps islands padded, so this barely bleeds)
    p = np.pad(v, 1, mode='edge')
    v = (p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + 2 * p[1:-1, 1:-1] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]) / 10.0
    v = np.clip(v, 0, 1) ** gamma
    v = floor + (1 - floor) * v
    # the constant patch (moving parts), top right in image space = top rows (v up -> image rows from the top)
    v[:PATCH, SIZE - PATCH:] = PATCH_VALUE
    img = bpy.data.images.new('lightmap_out', SIZE, SIZE, alpha=False)
    px = np.ones((SIZE, SIZE, 4), np.float32)
    px[..., 0] = px[..., 1] = px[..., 2] = v[::-1]
    img.pixels.foreach_set(px.reshape(-1))
    img.filepath_raw = path; img.file_format = 'JPEG'
    sc = bpy.context.scene
    sc.render.image_settings.quality = 90
    img.save()
    np.save(path.replace('.jpg', '.npy'), v)
    return path
