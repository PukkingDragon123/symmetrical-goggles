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

SIZE = 2048
PATCH = 24          # px: the constant patch for the moving parts (top right)
PATCH_VALUE = 0.62


def _select(objs):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def unwrap(static, moving, margin=0.0025):
    """lightmap UVs: smart-project every static object, pack them all together into one 0..1 square (leaving the
    constant patch free), point the moving parts at the patch"""
    t0 = time.time()
    for o in static + moving:
        me = o.data
        lm = me.uv_layers.get('lightmap') or me.uv_layers.new(name='lightmap')
        me.uv_layers.active = lm
        # keep UVMap as the render UV (TEXCOORD_0)
        me.uv_layers['UVMap'].active_render = True
    _select(static)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=margin, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, margin_method='FRACTION', margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')
    # squeeze everything into the area left of the patch column so the patch stays free
    k = 1.0 - (PATCH + 4) / SIZE
    for o in static:
        lm = o.data.uv_layers['lightmap']
        uv = np.empty(len(o.data.loops) * 2, np.float32); lm.data.foreach_get('uv', uv)
        uv *= k
        lm.data.foreach_set('uv', uv)
    pu, pv = 1.0 - (PATCH / 2) / SIZE, 1.0 - (PATCH / 2) / SIZE
    for o in moving:
        lm = o.data.uv_layers['lightmap']
        uv = np.tile(np.array([pu, pv], np.float32), len(o.data.loops))
        lm.data.foreach_set('uv', uv)
    print('[bake] unwrap', round(time.time() - t0, 1), 's')


def bake(static, img_path, samples=64):
    t0 = time.time()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 0; sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.render.bake.margin = 6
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
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=6, use_clear=True)
    for b, v in restore:
        b.inputs['Emission Strength'].default_value = v
    for m in mats:
        n = m.node_tree.nodes.get('__bake')
        if n:
            m.node_tree.nodes.remove(n)
    a = np.array(img.pixels[:], np.float32).reshape(SIZE, SIZE, 4)[::-1, :, 0]  # Blender rows run bottom-up
    print('[bake] cycles', round(time.time() - t0, 1), 's', 'mean', float(a.mean()))
    return a


def finish(a, path, floor=0.16, gamma=0.75):
    """denoise lightly, lift the floor (bounce light the bake misses, readability), write the 8-bit map"""
    from PIL import Image, ImageFilter
    v = np.clip(a, 0, 1.5)
    im = Image.fromarray(np.clip(v / 1.5 * 255, 0, 255).astype(np.uint8), 'L')
    im = im.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    v = np.asarray(im).astype(np.float32) / 255 * 1.5
    v = np.clip(v, 0, 1) ** gamma
    v = floor + (1 - floor) * v
    # the constant patch (moving parts), top right in image space = top rows (v up -> image rows from the top)
    v[:PATCH, SIZE - PATCH:] = PATCH_VALUE
    out = np.clip(v * 255 + 0.5, 0, 255).astype(np.uint8)
    rgb = np.dstack([out, out, out])
    Image.fromarray(rgb, 'RGB').save(path, quality=90)
    return path
