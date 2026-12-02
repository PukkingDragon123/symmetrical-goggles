"""Build the trapper's cabin: blender -b --python build.py -- [--preview] [--nobake] [--fast]

Writes games/bushed/public/assets/models/cabin/cabin.glb (+ cabin.json: colliders, anchors, lights, hit proxies,
node origins) from the scripts in this folder. Textures come from textures.py (run it first), sources from fetch.py.
"""
import os, sys, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
import lib, mats
from lib import Geo, Records, build_object, T, Ry, g2b
import plan
import shell
import props
import interior
import yard
import bake

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))
BUILD = os.path.join(ROOT, 'out', 'bushed', 'cabin_build')
TEX = os.path.join(BUILD, 'tex')
GAME = os.path.join(ROOT, 'games', 'bushed')
OUT = os.environ.get('CABIN_OUT', os.path.join(GAME, 'public', 'assets', 'models', 'cabin'))
SCRATCH = os.environ.get('CABIN_SCRATCH', BUILD)


def log(*a):
    print('[cabin]', *a, flush=True)


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats.create_all(TEX)
    atlas = json.load(open(os.path.join(TEX, 'atlas.json')))
    props.DL = os.path.join(ROOT, 'out', 'bushed', 'cabin_dl')
    props.RECTS = atlas['props']; props.CLOTH = atlas['cloth']
    interior.CL.update(atlas['cloth']); yard.CL.update(atlas['cloth'])
    g = Geo(); rec = Records()
    # ---- shell
    spans = shell.walls(g, rec)
    shell.chinking(g, spans)
    shell.wall_colliders(rec)
    door = shell.openings(g, rec)
    shell.floor(g, rec)
    shell.footing(g, rec)
    pipe = shell.stovepipe(g, rec)
    shell.roof(g, rec, pipe)
    shell.porch(g, rec)
    log('shell geometry', round(time.time() - t0, 1), 's')
    # ---- door leaf (own node, origin on the hinge)
    M = door['M']
    hinge_local = np.array((-door['w'] / 2 + 0.015, door['y0'] + 0.008, plan.R - 0.14))
    hinge = (M[:3, :3] @ hinge_local + M[:3, 3])
    with g.into('door_leaf'):
        with g.at(M @ T(*hinge_local)):
            lw, lh, lt = shell.door_leaf(g, door)
    nodes = {'door_leaf': {'origin': [float(v) for v in hinge], 'w': lw, 'h': lh, 't': lt}}
    rec.anchor('door', float(hinge[0]) + lw - 0.25, float(hinge[1]) + 1.45, float(hinge[2]) + lt - 0.058, 0.0, node='door_leaf')
    # ---- interior, yard
    nodes.update(interior.build(g, rec))
    log('interior', round(time.time() - t0, 1), 's')
    nodes.update(yard.build(g, rec))
    shell.far_lod(g)
    log('yard', round(time.time() - t0, 1), 's')
    # ---- objects
    objs = {}
    for node in sorted({k[0] for k in g.parts} | set(props.PLACED)):
        origin = nodes.get(node, {}).get('origin', (0.0, 0.0, 0.0))
        ob = build_object(g, node, mats.ORDER, origin=origin)
        extra = props.PLACED.get(node, [])
        if extra:
            if ob is None:
                ob = extra[0]; extra = extra[1:]
                ob.name = node
            if extra:
                for o in bpy.context.view_layer.objects:
                    o.select_set(False)
                for o in extra:
                    o.select_set(True)
                ob.select_set(True)
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.join()
                ob.name = node
        if ob:
            objs[node] = ob
            log(node, 'tris', lib.tri_count(ob))
    MOVING = ('door_leaf', 'outhouse_door', 'drawer_0', 'drawer_1', 'stove_door', 'thermo_col')
    if '--nobake' not in ARGS:
        far = objs.get('cabin_far')
        if far is not None:
            far.hide_render = True          # never an occluder in the bake (it overlaps the real shell)
        static = [o for n, o in objs.items() if n not in MOVING and n != 'cabin_far']
        moving = [o for n, o in objs.items() if n in MOVING or n == 'cabin_far']
        bake.unwrap(static, moving)
        if '--unwrap-only' in ARGS:
            return
        if '--bake-test' in ARGS:
            bake.SIZE = 512
            o = objs['canoe']
            img = bpy.data.images.new('tst', 512, 512, float_buffer=True)
            for m in o.data.materials:
                n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
            for l in o.data.uv_layers: pass
            o.data.uv_layers['lightmap'].active_render = True
            bake._select([o])
            sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4
            w = bpy.data.worlds.new('ww'); sc.world = w; w.use_nodes = True
            for typ, pf in (('AO', None), ('DIFFUSE', {'DIRECT', 'INDIRECT', 'COLOR'}), ('DIFFUSE', {'DIRECT', 'INDIRECT'}), ('EMIT', None), ('NORMAL', None)):
                img.pixels.foreach_set(np.zeros(512 * 512 * 4, np.float32))
                if pf: bpy.ops.object.bake(type=typ, pass_filter=pf, margin=2, use_clear=False)
                else: bpy.ops.object.bake(type=typ, margin=2, use_clear=False)
                a = np.array(img.pixels[:]).reshape(512, 512, 4)
                log('baketest', typ, pf, float(a[..., 0].mean()), float((a[..., 0] > 0.01).mean()), [m.name for m in o.data.materials])
            return
        if '--reuse-lightmap' in ARGS and os.path.exists(os.path.join(BUILD, 'lightmap_raw.npy')):
            # same geometry, same (deterministic) unwrap: re-finish the last bake instead of baking again
            a = np.load(os.path.join(BUILD, 'lightmap_raw.npy'))
        else:
            a = bake.bake(static, None, samples=int(os.environ.get('CABIN_SAMPLES', '64')))
            np.save(os.path.join(BUILD, 'lightmap_raw.npy'), a)
        p = bake.finish(a, os.path.join(TEX, 'lightmap.jpg'))
        img = bpy.data.images.load(p); img.name = 'lightmap'; img.colorspace_settings.name = 'Non-Color'
        mats.LIGHTMAP = img
        for m in bpy.data.materials:
            if m.name in mats.ORDER and m.name not in ('glass_out', 'glass_in', 'glow', 'hidden'):
                mats.attach_lightmap(m)
        log('baked', round(time.time() - t0, 1), 's')
    if '--preview' in ARGS:
        preview(objs)
    export(objs, rec, nodes)
    log('done', round(time.time() - t0, 1), 's')


def export(objs, rec, nodes):
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs.values():
        ob.select_set(True)
    path = os.path.join(OUT, 'cabin.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='AUTO',
                              export_jpeg_quality=88, export_tangents=False, export_extras=False, export_materials='EXPORT')
    meta = {'colliders': rec.cols, 'anchors': rec.anchors, 'lights': rec.lights, 'hits': rec.hits, 'nodes': nodes,
            'plan': {k: getattr(plan, k) for k in ('W', 'D', 'R', 'S', 'OH', 'FLOOR', 'Y0', 'NC', 'K', 'PORCH', 'EAVE', 'XE', 'ZB', 'ZP', 'ZF', 'RIDGE')}}
    json.dump(meta, open(os.path.join(OUT, 'cabin.json'), 'w'), separators=(',', ':'))
    log('exported', path, os.path.getsize(path) // 1024, 'KB')


def preview(objs):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
    sc.render.resolution_x = 800; sc.render.resolution_y = 450
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.65, 0.8, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), math.radians(10), math.radians(-30)))
    bpy.context.object.data.energy = 3.5
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -0.01))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 24
    views = {'ext': ((-6.5, 1.7, 11.0), (0.0, 2.2, 1.0)), 'int': ((0.8, 1.65, 2.3), (-1.0, 1.3, -2.5)), 'back': ((7, 4, -8), (0, 2.5, 0))}
    for k, (p, l) in views.items():
        P = g2b(np.array([p]))[0]; Lk = g2b(np.array([l]))[0]
        cam.location = P
        d = Lk - P
        from mathutils import Vector
        cam.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(SCRATCH, f'prev_{k}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
