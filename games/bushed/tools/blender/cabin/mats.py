"""Cabin materials (Blender side). Every material: base colour texture x vertex colour (COLOR_0 tints each log,
board and shake), an OpenGL normal map, roughness/metal (ORM), and the shared baked sky-light map on UV1 as the glTF
occlusion (three.js aoMap: it darkens only the ambient/hemisphere light, so rooms are dim where the sky can't reach).
"""
import os
import bpy
from lib import TILE

TEX = None  # set by build.py: folder with the processed textures
LIGHTMAP = None  # bpy image of the baked sky light (created by bake.py)

# name -> (texture set, tile metres (u, v), roughness default, metallic default)
SETS = {
    'wood': ('wood', (1.0, 1.0)),
    'endgrain': ('endgrain', (1.0, 1.0)),
    'floor': ('floor', (2.0, 2.0)),
    'chink': ('chink', (0.8, 0.8)),
    'stone': ('stone', (1.4, 1.4)),
    'metal': ('metal', (0.6, 0.6)),
    'bark': ('bark', (1.2, 1.2)),
    'chips': ('chips', (2.0, 2.0)),
    'mossrock': ('mossrock', (1.5, 1.5)),
    'cloth': ('cloth', (1.0, 1.0)),
    'shakes': ('shakes', (1.0, 1.0)),
    'props': ('props', (1.0, 1.0)),
}
ORDER = ['wood', 'shakes', 'endgrain', 'floor', 'chink', 'stone', 'metal', 'bark', 'chips', 'mossrock', 'cloth', 'props', 'glass_out', 'glass_in', 'glow', 'hidden']


def _img(name, noncolor=False):
    p = os.path.join(TEX, name)
    if not os.path.exists(p):
        return None
    im = bpy.data.images.get(name) or bpy.data.images.load(p)
    if noncolor:
        im.colorspace_settings.name = 'Non-Color'
    return im


def occlusion_group():
    g = bpy.data.node_groups.get('glTF Material Output')
    if g:
        return g
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return g


def make(name, setname=None, tile=(1.0, 1.0), rough=0.85, metal=0.0, vcol=True, lightmap=True, alpha=None, emission=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    TILE[name] = tile
    if setname:
        d = _img(f'{setname}_d.jpg')
        if d:
            td = nt.nodes.new('ShaderNodeTexImage'); td.image = d
            if vcol:
                ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
                mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
                mix.inputs['Factor'].default_value = 1.0
                nt.links.new(td.outputs['Color'], mix.inputs[6]); nt.links.new(ca.outputs['Color'], mix.inputs[7])
                nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
            else:
                nt.links.new(td.outputs['Color'], bsdf.inputs['Base Color'])
        n = _img(f'{setname}_n.jpg', True)
        if n:
            tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = n
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
        o = _img(f'{setname}_orm.jpg', True)
        if o:
            to = nt.nodes.new('ShaderNodeTexImage'); to.image = o
            sep = nt.nodes.new('ShaderNodeSeparateColor')
            nt.links.new(to.outputs['Color'], sep.inputs['Color'])
            nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
            nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    elif vcol:
        ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
        nt.links.new(ca.outputs['Color'], bsdf.inputs['Base Color'])
    if alpha is not None:
        bsdf.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND'
    if emission is not None:
        bsdf.inputs['Emission Color'].default_value = (*emission, 1)
        bsdf.inputs['Emission Strength'].default_value = 1.0
    if lightmap and LIGHTMAP is not None:
        attach_lightmap(m)
    return m


def attach_lightmap(m):
    nt = m.node_tree
    if any(n.type == 'GROUP' and n.node_tree and n.node_tree.name == 'glTF Material Output' for n in nt.nodes):
        return
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'lightmap'
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = LIGHTMAP; ti.name = 'LIGHTMAP'
    nt.links.new(uv.outputs['UV'], ti.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(ti.outputs['Color'], sep.inputs['Color'])
    g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = occlusion_group()
    nt.links.new(sep.outputs['Red'], g.inputs['Occlusion'])


def create_all(tex_dir):
    global TEX
    TEX = tex_dir
    for name, (setname, tile) in SETS.items():
        make(name, setname, tile, rough=0.85, metal=0.0, vcol=True)
    make('glass_out', None, rough=0.08, vcol=False, alpha=0.32, lightmap=False)
    make('glass_in', None, rough=0.08, vcol=False, alpha=0.22, lightmap=False)
    make('glow', None, rough=1.0, vcol=True, lightmap=False, emission=(1.0, 0.7, 0.35))
    make('hidden', None, vcol=False, lightmap=False)
