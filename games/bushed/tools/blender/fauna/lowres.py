# Low-poly versions of the game's rigged animals for the small animals made from them (art direction v3: birds and
# small animals 500-3k triangles): the rig, the skin weights and every clip kept, the mesh decimated (collapse, so
# weights and UVs carry over), the atlas kept (the game repaints and shrinks it at load).
#   blender -b --python lowres.py -- <game public/assets/models/creatures dir>
#   dog/dog.glb -> fox/fox_base.glb (2.4k)   bear/bear.glb -> bear/bear_small.glb (2.6k)   squirrel -> squirrel_low (1.6k)
import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import common as C

argv = sys.argv[sys.argv.index('--') + 1:]
ROOT = argv[0]
JOBS = [('dog/dog.glb', 'fox/fox_base.glb', 2400), ('bear/bear.glb', 'bear/bear_small.glb', 2600), ('squirrel/squirrel.glb', 'squirrel/squirrel_low.glb', 1600)]
for src, dst, budget in JOBS:
    C.reset()
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, src))
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    mesh = next(o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature())
    mesh.data.calc_loop_triangles(); n0 = len(mesh.data.loop_triangles)
    bpy.ops.object.select_all(action='DESELECT'); mesh.select_set(True); bpy.context.view_layer.objects.active = mesh
    if n0 > budget:
        d = mesh.modifiers.new('dec', 'DECIMATE'); d.ratio = budget / n0; d.use_collapse_triangulate = True
        bpy.ops.object.modifier_move_to_index(modifier='dec', index=0)
        bpy.ops.object.modifier_apply(modifier='dec')
    mesh.data.calc_loop_triangles(); n1 = len(mesh.data.loop_triangles)
    C.limit_weights(mesh)
    # the imported clips (names as in the source glb; the importer may suffix them with the armature's name)
    acts = []
    for a in bpy.data.actions:
        base = a.name.split('_' + arm.name)[0] if ('_' + arm.name) in a.name else a.name
        a.name = base
        acts.append(a)
    if arm.animation_data is None: arm.animation_data_create()
    for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
    print(src, 'tris', n0, '->', n1, 'clips', len(acts))
    C.export(arm, mesh, os.path.join(ROOT, dst), acts)
