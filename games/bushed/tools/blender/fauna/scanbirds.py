# Scanned / realistic bird bodies for the flock birds' perched, swimming and wading poses (round 7, photoreal):
#   mallard  "Mallard Duck (Male)" by ucdavisterc (Sketchfab, CC-BY 4.0): its rest pose, decimated to 2.4k tris
#   heron    "Great blue heron" by Fayer Wildlife 3D (Sketchfab, CC-BY 4.0): decimated to 2.8k tris (art direction v3:
#            birds 500-3k triangles, mildly pixelated 512 atlases)
# Each becomes one static mesh in game space (+Z forward once exported, +Y up, feet at y = 0, real size) with its
# own photographed colour (1024) and normal map: public/assets/models/creatures/birds/scan_<id>.glb. The game adds
# the head-turn weights itself (birds/flockmesh.ts) and draws them instanced.
#   blender -b --python scanbirds.py -- <downloads dir> <out dir> [mallard] [heron]
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:]
DL, OUT = argv[0], argv[1]
WHICH = argv[2:] or ['mallard', 'heron', 'merganser']
SRC = {
    # uid, real length bill tip to tail (m), triangle budget
    'mallard': ('16c14682b3414f34b26bf4d558d40a0f', 0.58, 2400),
    'heron': ('52cffc22bf2441468739ac3ba6d599aa', 1.05, 2800),
    #   merganser "Hooded Merganser Duck Female" by the Grand Rapids Public Museum (Sketchfab, CC-BY 4.0): the scanned
    #   body and eyes only (its loose alpha-card feather tufts are left out), decimated
    'merganser': ('a9c6a0916b2e4ba3a9c9fe49508acd46', 0.44, 2400),
}
# materials whose meshes are left out (alpha cards)
SKIP = {'merganser': ('Material.003',)}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


for kind in WHICH:
    uid, length, budget = SRC[kind]
    reset()
    bpy.ops.import_scene.gltf(filepath=os.path.join(DL, uid, f'sketchfab_{uid}', 'scene.gltf'))
    bpy.context.scene.frame_set(0)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons) > 200
              and not any(sl.material and sl.material.name.startswith(SKIP.get(kind, ('~',))) for sl in o.material_slots)]
    # bake each mesh's displayed shape (armature pose included) into plain world-space geometry
    dg = bpy.context.evaluated_depsgraph_get()
    objs = []
    for o in meshes:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        n = bpy.data.objects.new(kind + '_part', me); bpy.context.scene.collection.objects.link(n)
        for sl, src in zip(n.material_slots, o.material_slots):
            sl.material = src.material
        objs.append(n)
    for o in list(bpy.data.objects):
        if o not in objs: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = kind
    P = np.array([v.co[:] for v in body.data.vertices])
    lo, hi = P.min(0), P.max(0)
    # up: Blender's +Z; forward: the bill tip is the farthest point from the centre among the top quarter's points
    top = P[P[:, 2] > lo[2] + (hi[2] - lo[2]) * (0.55 if kind == 'heron' else 0.5)]
    c = (lo + hi) / 2
    d = top[:, :2] - c[:2]
    tip = top[np.argmax((d ** 2).sum(1))]
    ang = math.atan2(tip[0] - c[0], tip[1] - c[1])       # angle of the bill from +Y
    # turn the bill to -Y (glTF +Z, the game's forward), put the feet on 0 and the middle on the axis
    R = Matrix.Rotation(ang + math.pi, 4, 'Z')
    body.data.transform(Matrix.Translation((-c[0], -c[1], -lo[2])))
    body.data.transform(R)
    P = np.array([v.co[:] for v in body.data.vertices])
    lo, hi = P.min(0), P.max(0)
    s = length / (hi[1] - lo[1])
    body.data.transform(Matrix.Scale(s, 4))
    body.data.transform(Matrix.Translation((0, -(lo[1] + hi[1]) / 2 * s, 0)))
    print(kind, 'bill angle', round(math.degrees(ang), 1), 'scale', s)
    # decimate to the budget
    bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body
    body.data.calc_loop_triangles(); tris = len(body.data.loop_triangles)
    if tris > budget:
        m = body.modifiers.new('dec', 'DECIMATE'); m.ratio = budget / tris; m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier='dec')
    body.data.calc_loop_triangles(); print(kind, 'tris', len(body.data.loop_triangles))
    # textures to 1024
    # mildly pixelated (v3): ~256 px across the bird's atlas is ~250 px per metre on a duck
    for img in bpy.data.images:
        if img.size[0] > 512: img.scale(512, 512)
    for mat in bpy.data.materials:
        mat.blend_method = 'OPAQUE'
    for p in body.data.polygons: p.use_smooth = True
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f'scan_{kind}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_animations=False, export_skins=False, export_image_format='WEBP', export_image_quality=88,
                              export_normals=True, export_texcoords=True, export_materials='EXPORT')
    print('EXPORTED', path, os.path.getsize(path) // 1024, 'KB')
