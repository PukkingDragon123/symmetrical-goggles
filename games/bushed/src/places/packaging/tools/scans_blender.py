# Blender (headless) prep of the photoscanned store goods: import, join, decimate to a game budget, scale to real
# size, stand on y = 0 centred, shrink textures, export a GLB with JPEG textures.
#   blender -b --python src/places/packaging/tools/scans_blender.py -- <src_dir> <out_dir> <jobs.json>
# jobs.json: {id: {"src": "potato/model.glb", "size": 0.09, "faces": 1500, "tex": 512, "rot": [x, y, z] degrees}}
#   "keep": true keeps the source's real-world scale (the realistic store props, <id>_real.glb)
import bpy, sys, json, os, math, mathutils

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT, JOBS = argv[0], argv[1], json.load(open(argv[2]))
os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


for key, job in JOBS.items():
    reset()
    path = os.path.join(SRC, job['src'])
    if path.endswith('.gltf') or path.endswith('.glb'):
        bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in bpy.context.scene.objects:
        o.select_set(False)
    # apply parent transforms, then join everything into one object
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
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
    faces = len(ob.data.polygons)
    if faces > job['faces']:
        m = ob.modifiers.new('dec', 'DECIMATE')
        m.ratio = job['faces'] / faces
        bpy.ops.object.modifier_apply(modifier='dec')
    # scale the longest side to the real size, origin at the bottom centre (Blender Z up -> glTF Y up)
    bb = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
    mn = mathutils.Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = mathutils.Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    s = 1.0 if job.get('keep') else job['size'] / max(mx - mn)
    ob.location = (-(mn.x + mx.x) / 2 * s, -(mn.y + mx.y) / 2 * s, -mn.z * s)
    ob.scale = (s, s, s)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    # textures down to the budget
    for img in bpy.data.images:
        if img.size[0] > job['tex']:
            r = job['tex'] / img.size[0]
            img.scale(int(img.size[0] * r), int(img.size[1] * r))
    ob.name = key
    out = os.path.join(OUT, key + '.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='JPEG', export_image_quality=86, export_yup=True,
                              export_apply=True, export_materials='EXPORT', export_texcoords=True, export_normals=True, export_animations=False)
    print('SCAN', key, faces, '->', len(ob.data.polygons), 'size', [round(v * s, 3) for v in (mx - mn)], os.path.getsize(out) // 1024, 'KB')
