"""r11-toys: the facet pass for the tourist centre's sculpted props (blender -b -P this [-- names...]).

The owner's notes: the smooth sculpts read as "a bunch of circles blended together", everything should be low poly
like Gacha Garage's faceted toys (GG budgets: a figure 1000-1700 tris). The r10 builds (museum2.py, shop2.py,
props.py) bake their maps onto smooth, dense meshes; this pass runs after them (and before shrink.py), on the GLBs in
public/assets/models/tourist, in place:
  * each listed node is collapse-decimated to its triangle budget (UV seams kept, so its baked map still fits),
    shaded flat (hard facets: the GG look) and loses its normal map (baked against the smooth surface, it fights
    the facets);
  * the nodes of the museum room that was taken out (the skeleton, the diorama, the pedestals) are dropped.

    blender -b -P tools/blender/tourist/facet_pass.py            # all four GLBs
    blender -b -P tools/blender/tourist/facet_pass.py -- shop2   # one
"""
import os
import sys

import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'assets', 'models', 'tourist')

# glb -> {node: tri budget}; nodes under DROP are deleted
BUDGET = {
    'museum2': {'m2_hodag': 1400, 'm2_tv': 900, 'm2_map': 400, 'm2_trapper': 2600, 'm2_skull': 2600, 'm2_vials': 900,
                'm2_reels': 500, 'm2_jars': 1400},
    'shop2': {'s2_rack': 6000, 's2_patches': 3000, 's2_plush': 1300, 's2_bin': 900, 's2_candy': 3200, 's2_moose_mount': 1400,
              's2_photoop': 1400},
    'exhibits': {'ex_cast_left': 800, 'ex_cast_right': 800, 'ex_grosnez_cast': 800, 'ex_femur': 600, 'ex_jaw': 700,
                 'ex_jackalope': 1300, 'ex_hair_jar': 1000},
    'souvenirs': {'sv_billy_head': 1100, 'sv_antlerhat': 900, 'sv_snowglobe': 700},
}
DROP = {'museum2': ('m2_pedestal_c', 'm2_pedestal_v', 'm2_pedestal_k', 'm2_skeleton', 'm2_skeleton_lab', 'm2_diorama',
                    'm2_diorama_lab', 'm2_diorama_back', 'm2_diorama_glass')}


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def facet(o, budget):
    n0 = tris(o)
    if n0 > budget:
        bpy.context.view_layer.objects.active = o
        m = o.modifiers.new('facet', 'DECIMATE')
        m.decimate_type = 'COLLAPSE'
        m.ratio = budget / n0
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=m.name)
    for p in o.data.polygons:
        p.use_smooth = False
    if hasattr(o.data, 'shade_flat'):
        o.data.shade_flat()
    for ms in o.material_slots:  # the normal map was baked against the smooth surface: off
        mt = ms.material
        if not mt or not mt.use_nodes:
            continue
        nt = mt.node_tree
        for nd in nt.nodes:
            if nd.type == 'BSDF_PRINCIPLED':
                inp = nd.inputs['Normal']
                for lk in list(inp.links):
                    nt.links.remove(lk)
    return n0, tris(o)


def run(name):
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = {o.name: o for o in bpy.data.objects}
    for nm in DROP.get(name, ()):
        if nm in objs:
            bpy.data.objects.remove(objs.pop(nm), do_unlink=True)
            print(name, 'dropped', nm)
    for nm, b in BUDGET[name].items():
        o = objs.get(nm)
        if o is None or o.type != 'MESH':
            print(name, 'MISSING', nm)
            continue
        print(name, nm, '%d -> %d tris' % facet(o, b))
    for o in bpy.data.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_texcoords=True, export_normals=True, export_materials='EXPORT', export_image_format='AUTO',
                              export_extras=True, export_animations=False, export_cameras=False, export_lights=False)
    print('wrote', path, os.path.getsize(path) // 1024, 'KB')


names = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(BUDGET)
for nm in names:
    run(nm)
