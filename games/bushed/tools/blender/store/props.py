"""r10-shop: Blender (headless) prep of the CC0 Poly Haven models that dress the tourist centre / general store.
   blender -b --python tools/blender/store/props.py -- [ids...]
Sources from fetch.py (out/bushed/store_dl/models). Each model: import, parent transforms applied, joined (material
slots kept: one draw per material), decimated with Blender's edge collapse to the game budget (UV seams kept),
weighted normals so the bevels shade like the source, origin at the bottom centre, real-world scale (Poly Haven
models are metric), the source's full 1k PBR maps (albedo, OpenGL normal, AO/roughness/metal) exported as JPEG.
Writes games/bushed/public/assets/models/store/<id>.glb and store/props.json (tris, size, materials)."""
import bpy, sys, json, os, math, mathutils, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
SRC = os.path.join(ROOT, 'out', 'bushed', 'store_dl', 'models')
OUT = os.path.join(ROOT, 'games', 'bushed', 'public', 'assets', 'models', 'store')
# models the store places ship in OUT; the rest of JOBS (candidates looked at, unused) go to out/ (gitignored)
EXTRA = os.path.join(ROOT, 'out', 'bushed', 'store_extra')
SHIP = set([  # r12-shop: + the kitchen, front room and yard pieces
    'painted_wooden_table', 'painted_wooden_chair_02', 'electric_stove', 'painted_wooden_cabinet', 'painted_wooden_sofa',
    'ArmChair_01', 'vintage_electric_kettle', 'pot_enamel_01', 'wooden_cutting_board', 'planter_box_01', 'planter_box_02',
    'potted_plant_01', 'potted_plant_02', 'small_lpg_tank', 'security_light', 'side_table_01', 'watering_can_metal_01', 'mantel_clock_01',
    'CashRegister_01', 'propane_tank', 'wine_barrel_01', 'painted_wooden_bench', 'metal_jug', 'wooden_bucket_02', 'standing_chalkboard_01', 'barrel_03', 'old_tyre', 'wooden_military_crate', 'metal_trash_can', 'wooden_ladder', 'wooden_lantern_01', 'wooden_bucket_01', 'wicker_basket_01', 'wicker_basket_02', 'rubber_boots', 'life_jacket', 'wooden_broom', 'dustpan', 'painted_wooden_chair_01', 'folding_wooden_stool'])

# id -> faces budget (triangles), optional rot (degrees, Blender XYZ) and tex cap
JOBS = {
    'CashRegister_01': {'faces': 7000, 'tex': 1024},
    'vintage_radio_transceiver': {'faces': 4000},
    'hanging_industrial_lamp': {'faces': 2400},
    'standing_chalkboard_01': {'faces': 2400},
    'wooden_barrels_01': {'faces': 6000},
    'barrel_03': {'faces': 1500},
    'Barrel_02': {'faces': 2400},
    'wicker_basket_01': {'faces': 3500},
    'wicker_basket_02': {'faces': 3500},
    'wooden_bucket_01': {'faces': 2400},
    'wooden_bucket_02': {'faces': 2400},
    'old_military_crate': {'faces': 2400},
    'wooden_military_crate': {'faces': 3000},
    'cardboard_box_01': {'faces': 1200},
    'hand_truck': {'faces': 3000},
    'wooden_broom': {'faces': 2000},
    'dustpan': {'faces': 1200},
    'WoodenChair_01': {'faces': 3000},
    'painted_wooden_chair_01': {'faces': 724},
    'rubber_boots': {'faces': 3000},
    'fishermans_hat': {'faces': 2000},
    'life_jacket': {'faces': 2500},
    'binoculars': {'faces': 2500},
    'vintage_binocular': {'faces': 2500},
    'seadogs_compass': {'faces': 2000},
    'metal_trash_can': {'faces': 3000},
    'propane_tank': {'faces': 2400},
    'wooden_ladder': {'faces': 2400},
    'painted_wooden_bench': {'faces': 630},
    'can_rusted': {'faces': 900},
    'oil_tin': {'faces': 1200},
    'watering_can_metal_01': {'faces': 2400},
    'metal_jug': {'faces': 1800},
    'jug_01': {'faces': 1800},
    'vintage_oil_lamp': {'faces': 2400},
    'small_oil_can_01': {'faces': 2000},
    'russian_food_cans_01': {'faces': 1348},
    'wooden_lantern_01': {'faces': 2400},
    'folding_wooden_stool': {'faces': 2000},
    'wine_barrel_01': {'faces': 3000},
    'mantel_clock_01': {'faces': 3000},
    'vintage_telephone_wall_clock': {'faces': 3000},
    'barrel_stove': {'faces': 4000},
    'pull_chain_light_socket': {'faces': 1500},
    'wooden_bowl_01': {'faces': 1500},
    'magnifying_glass_01': {'faces': 1500},
    'measuring_tape_01': {'faces': 1200},
    'pocket_watch': {'faces': 2000},
    'vintage_lighter': {'faces': 1000},
    'old_tyre': {'faces': 1600},
    'caged_hanging_light': {'faces': 3000},
    # r12-shop
    'painted_wooden_table': {'faces': 2400},
    'painted_wooden_chair_02': {'faces': 1500},
    'electric_stove': {'faces': 5000},
    'painted_wooden_cabinet': {'faces': 4000},
    'painted_wooden_sofa': {'faces': 4000},
    'ArmChair_01': {'faces': 4000},
    'vintage_electric_kettle': {'faces': 2000},
    'pot_enamel_01': {'faces': 1500},
    'wooden_cutting_board': {'faces': 600},
    'planter_box_01': {'faces': 5000},
    'planter_box_02': {'faces': 5000},
    'potted_plant_01': {'faces': 4000},
    'potted_plant_02': {'faces': 4000},
    'small_lpg_tank': {'faces': 2400},
    'security_light': {'faces': 1500},
    'side_table_01': {'faces': 1500},
}


def one(key, job):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = sorted(glob.glob(os.path.join(SRC, key, '*.gltf')))[0]
    bpy.ops.import_scene.gltf(filepath=src)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in bpy.context.scene.objects:
        o.select_set(o in meshes)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.make_single_user(object=True, obdata=True)  # instanced parts (a pair of latches) share meshes
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    for o in list(bpy.context.scene.objects):
        if o != ob:
            bpy.data.objects.remove(o, do_unlink=True)
    rx, ry, rz = job.get('rot', [0, 0, 0])
    ob.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    me = ob.data
    tris0 = sum(len(p.vertices) - 2 for p in me.polygons)
    if tris0 > job['faces']:
        m = ob.modifiers.new('dec', 'DECIMATE')
        m.decimate_type = 'COLLAPSE'
        m.ratio = job['faces'] / tris0
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='dec')
    # weighted normals: big flat faces stay flat, bevels round off (as the source's custom normals did)
    try:
        bpy.ops.object.shade_smooth()
        wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
        wn.keep_sharp = True
        wn.weight = 50
        bpy.ops.object.modifier_apply(modifier='wn')
    except Exception as e:  # noqa
        print('normals', key, e)
    bb = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
    mn = mathutils.Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = mathutils.Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    ob.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    # texel budget: about 1000 px per metre of the prop's longest side (512 minimum, 1024 maximum: full resolution
    # for the source's 1k maps on anything over half a metre), the normal and AO/roughness/metal maps one step lower
    longest = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
    cap = job.get('tex', 1024 if longest > 0.55 else 512)
    for img in bpy.data.images:
        c = cap if not any(k in img.name.lower() for k in ('nor', 'arm', 'rough', 'metal')) else max(256, cap // 2)
        if img.size[0] > c:
            r = c / img.size[0]
            img.scale(int(img.size[0] * r), int(img.size[1] * r))
    ob.name = key
    dst = OUT if key in SHIP else EXTRA
    os.makedirs(dst, exist_ok=True)
    out = os.path.join(dst, key + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG', export_image_quality=86, export_yup=True,
                              export_apply=True, export_materials='EXPORT', export_texcoords=True, export_normals=True,
                              export_animations=False, export_tangents=False)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    size = [round(v, 3) for v in (mx.x - mn.x, mx.z - mn.z, mx.y - mn.y)]  # glTF x, y(up), z
    info = {'tris': tris, 'src_tris': tris0, 'size': size, 'mats': len(ob.data.materials), 'kb': os.path.getsize(out) // 1024}
    print('STOREPROP', key, json.dumps(info), flush=True)
    return info


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    meta_p = os.path.join(OUT, 'props.json')
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    for k, j in JOBS.items():
        if argv and k not in argv:
            continue
        try:
            info = one(k, j)
            if k in SHIP:
                meta[k] = info
        except Exception as e:  # noqa
            print('FAIL', k, e, flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump(meta, open(meta_p, 'w'), indent=1, sort_keys=True)
