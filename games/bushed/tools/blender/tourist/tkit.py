"""BUSHED r10-tourist: the shared Blender kit for the tourist centre assets (statue, museum, gift shop, bobbleheads).

    blender -b -P tools/blender/tourist/<asset>.py            (run from games/bushed)

Units: metres, Blender Z up, models face -Y (glTF +Z after export). Every object keeps an identity rotation/scale;
its origin is where the game places it (feet / base centre).

Pipeline per object: model (tk.py lofts, lathes, bevelled slabs, metaball sculpts, displacement), photo materials
(Poly Haven CC0 scans, box-projected in metres, tinted, ambient occlusion and dirt in the shader), then one Cycles bake
per object into its own atlas (smart UV unwrap): base colour (EMIT pass of the albedo, AO included), ORM (R = 1,
G = roughness, B = metalness) and a tangent-space normal map (the shader's bump and normal detail). The baked
material is what goes into the GLB.
"""
import math
import os
import subprocess
import sys

import bpy
import bmesh  # noqa: F401
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tk  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CACHE = os.path.join(HERE, '_cache')
BUILD = os.path.join(HERE, '_build')
LOCAL = os.path.join(REPO, 'public', 'assets', 'textures', 'store_pbr')
OUT = os.path.join(REPO, 'public', 'assets', 'models', 'tourist')
FONT_SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FONT_COND = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
os.makedirs(BUILD, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)


# ------------------------------------------------------------------ scene
def reset():
    s = tk.reset()
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.use_denoising = False
    s.render.bake.margin = 12
    s.world = bpy.data.worlds.new('w')
    s.world.use_nodes = True
    s.world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    return s


# ------------------------------------------------------------------ textures (Poly Haven CC0, cached)
def fetch(tid, res='1k'):
    for m in ('diff', 'nor_gl', 'arm'):
        f = os.path.join(CACHE, f'{tid}_{m}_{res}.jpg')
        if not os.path.exists(f):
            url = f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/{res}/{tid}/{tid}_{m}_{res}.jpg'
            subprocess.run(['curl', '-sf', '-o', f, url], check=False)


def tex_files(tid):
    for r in ('2k', '1k'):
        d = os.path.join(CACHE, f'{tid}_diff_{r}.jpg')
        if os.path.exists(d):
            return d, os.path.join(CACHE, f'{tid}_nor_gl_{r}.jpg'), os.path.join(CACHE, f'{tid}_arm_{r}.jpg')
    d = os.path.join(LOCAL, f'{tid}_diff.jpg')
    if os.path.exists(d):
        return d, os.path.join(LOCAL, f'{tid}_nor.jpg'), os.path.join(LOCAL, f'{tid}_arm.jpg')
    fetch(tid)
    return tex_files(tid) if os.path.exists(os.path.join(CACHE, f'{tid}_diff_1k.jpg')) else (None, None, None)


def image(path, color=True):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    return im


# ------------------------------------------------------------------ materials (shader graphs that get baked)
class NT:
    """A small node-graph helper: n('ShaderNodeMath', operation='MULTIPLY') etc., l(a, b) links."""

    def __init__(s, m):
        s.m, s.t = m, m.node_tree
        s.N, s.L = s.t.nodes, s.t.links

    def n(s, kind, **kw):
        nd = s.N.new(kind)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def l(s, a, b):
        s.L.new(a, b)

    def val(s, v):
        nd = s.n('ShaderNodeValue')
        nd.outputs[0].default_value = v
        return nd.outputs[0]

    def rgb(s, c):
        nd = s.n('ShaderNodeRGB')
        nd.outputs[0].default_value = (*c, 1)
        return nd.outputs[0]

    def mix(s, a, b, f, blend='MIX'):
        nd = s.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for sock, v in ((nd.inputs[0], f), (nd.inputs[6], a), (nd.inputs[7], b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            elif isinstance(v, tuple):
                sock.default_value = (*v, 1) if len(v) == 3 else v
            else:
                s.l(v, sock)
        return nd.outputs[2]

    def math(s, op, a, b=0.0, clamp=False):
        nd = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for sock, v in ((nd.inputs[0], a), (nd.inputs[1], b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                s.l(v, sock)
        return nd.outputs[0]

    def coords(s, kind='object'):
        tc = s.n('ShaderNodeTexCoord')
        return tc.outputs['Object' if kind == 'object' else 'UV' if kind == 'uv' else 'Generated']

    def photo(s, path, scale=1.0, color=True, box=True, coords=None, rot=0.0, off=(0, 0, 0)):
        im = image(path, color)
        tx = s.n('ShaderNodeTexImage', image=im, projection='BOX' if box else 'FLAT', projection_blend=0.3 if box else 0.0)
        mp = s.n('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1 / scale)
        mp.inputs['Rotation'].default_value = (0, 0, rot)
        mp.inputs['Location'].default_value = off
        s.l(coords or s.coords('object' if box else 'uv'), mp.inputs[0])
        s.l(mp.outputs[0], tx.inputs[0])
        return tx

    def noise(s, scale, detail=6.0, rough=0.6, coords=None, dist=0.0, w=None, stretch=(1, 1, 1)):
        nz = s.n('ShaderNodeTexNoise', noise_dimensions='3D')
        nz.inputs['Scale'].default_value = scale
        nz.inputs['Detail'].default_value = detail
        nz.inputs['Roughness'].default_value = rough
        nz.inputs['Distortion'].default_value = dist
        mp = s.n('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = stretch
        s.l(coords or s.coords(), mp.inputs[0])
        s.l(mp.outputs[0], nz.inputs['Vector'])
        return nz.outputs['Fac']

    def ramp(s, fac, stops):
        cr = s.n('ShaderNodeValToRGB')
        el = cr.color_ramp.elements
        while len(el) > 2:
            el.remove(el[-1])
        for i, (p, c) in enumerate(stops):
            e = el[i] if i < 2 else el.new(p)
            e.position = p
            e.color = (*c, 1) if len(c) == 3 else c
        s.l(fac, cr.inputs[0])
        return cr.outputs[0]

    def ao(s, dist=0.3, local=False, samples=16):
        a = s.n('ShaderNodeAmbientOcclusion', samples=samples, only_local=local)
        a.inputs['Distance'].default_value = dist
        return a.outputs['AO']

    def bw(s, col):
        nd = s.n('ShaderNodeRGBToBW')
        s.l(col, nd.inputs[0])
        return nd.outputs[0]

    def hsv(s, col, h=0.5, sat=1.0, v=1.0):
        nd = s.n('ShaderNodeHueSaturation')
        nd.inputs['Hue'].default_value = h
        nd.inputs['Saturation'].default_value = sat
        nd.inputs['Value'].default_value = v
        s.l(col, nd.inputs['Color'])
        return nd.outputs[0]


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = NT(m)
    t.N.clear()
    return m, t


def finish_mat(t, base, rough, metal=0.0, normal=None, emit=None):
    """Wire the graph to a Principled BSDF through reroutes named BASE / ROUGH / METAL (the baker reads them)."""
    p = t.n('ShaderNodeBsdfPrincipled')
    out = t.n('ShaderNodeOutputMaterial')
    t.l(p.outputs[0], out.inputs[0])
    for key, v, sock in (('BASE', base, p.inputs['Base Color']), ('ROUGH', rough, p.inputs['Roughness']), ('METAL', metal, p.inputs['Metallic'])):
        r = t.n('NodeReroute', name=key, label=key)
        if isinstance(v, (int, float)):
            v = t.val(float(v))
        elif isinstance(v, tuple):
            v = t.rgb(v)
        t.l(v, r.inputs[0])
        t.l(r.outputs[0], sock)
    if normal is not None:
        t.l(normal, p.inputs['Normal'])
    if emit is not None:
        r = t.n('NodeReroute', name='EMIT', label='EMIT')
        t.l(t.rgb(emit[0]) if isinstance(emit[0], tuple) else emit[0], r.inputs[0])
        t.l(r.outputs[0], p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value = emit[1]
    t.m['principled'] = p.name
    return t.m


def bump_from(t, height, strength=0.4, dist=0.01, normal=None):
    b = t.n('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    t.l(height, b.inputs['Height'])
    if normal is not None:
        t.l(normal, b.inputs['Normal'])
    return b.outputs[0]


def photo_mat(name, tid, scale=1.0, tint=(1, 1, 1), sat=1.0, val=1.0, rough=None, rough_k=1.0, metal=0.0, ao=0.6, ao_dist=0.25,
              bump=0.35, var=0.12, var_scale=1.5, dirt=None, coords='object', post=None):
    """A real-world surface from a Poly Haven scan, box-projected at `scale` metres per tile, tinted (multiply), its
    saturation / value adjusted, a slow colour variation, ambient occlusion baked in, the scan's relief as bump.
    dirt = (rgb, amount, height_m): grime gathering low on the object (below height_m) and in the AO."""
    m, t = new_mat(name)
    if t is None:
        return m
    d, n, a = tex_files(tid)
    box = coords == 'object'
    co = t.coords('object' if box else 'uv')
    dif = t.photo(d, scale, True, box, co)
    col = t.hsv(dif.outputs[0], sat=sat, v=val)
    col = t.mix(col, tint, 1.0, 'MULTIPLY')
    if var > 0:
        nz = t.noise(var_scale, 3, 0.5, co)
        col = t.mix(col, t.ramp(nz, [(0.3, (1 - var,) * 3), (0.7, (1 + var,) * 3)]), 1.0, 'MULTIPLY')
    occ = t.ao(ao_dist) if ao > 0 else None
    if dirt is not None:
        rgb, amt, hgt = dirt
        sep = t.n('ShaderNodeSeparateXYZ')
        t.l(co, sep.inputs[0])
        low = t.math('SUBTRACT', 1.0, t.math('DIVIDE', sep.outputs[2], hgt), True)
        nz2 = t.noise(4.0, 4, 0.6, co)
        f = t.math('MULTIPLY', t.math('MULTIPLY', low, nz2), amt * 2, True)
        if occ is not None:
            f = t.math('MAXIMUM', f, t.math('MULTIPLY', t.math('SUBTRACT', 1.0, t.bw(occ)), amt))
        col = t.mix(col, rgb, f)
    if occ is not None:
        col = t.mix(col, t.mix((1, 1, 1), occ, ao), 1.0, 'MULTIPLY')
    if post:
        col = post(t, col, co)
    ar = t.photo(a, scale, False, box, co)
    sp = t.n('ShaderNodeSeparateColor')
    t.l(ar.outputs[0], sp.inputs[0])
    r = rough if rough is not None else t.math('MULTIPLY', sp.outputs[1], rough_k, True)
    nrm = bump_from(t, t.bw(dif.outputs[0]), bump, 0.004 * scale) if bump > 0 else None
    return finish_mat(t, col, r, metal, nrm)


def paint_mat(name, rgb, rough=0.55, metal=0.0, ao=0.5, ao_dist=0.12, var=0.06, var_scale=12.0, under=None, bump=0.15,
              bump_scale=60.0, chip=None, post=None, emit=None, bump_stretch=(1, 1, 1)):
    """A painted / cast / plastic surface: a colour with slow variation and fine orange-peel bump, AO baked in.
    under = a Poly Haven id whose scan shows through faintly (overlay); chip = (rgb, amount): paint chipped off."""
    m, t = new_mat(name)
    if t is None:
        return m
    co = t.coords('object')
    col = t.rgb(rgb)
    if var > 0:
        nz = t.noise(var_scale, 4, 0.55, co)
        col = t.mix(col, t.ramp(nz, [(0.25, (1 - var,) * 3), (0.75, (1 + var,) * 3)]), 1.0, 'MULTIPLY')
    if under:
        d, _, _ = tex_files(under)
        tx = t.photo(d, 0.5, True, True, co)
        col = t.mix(col, t.bw(tx.outputs[0]), 0.25, 'OVERLAY')
    if chip is not None:
        crgb, amt = chip
        nz = t.noise(9.0, 8, 0.75, co, dist=0.4)
        f = t.ramp(nz, [(0.0, (0, 0, 0)), (max(0.01, 0.72 - amt * 0.3), (0, 0, 0)), (min(0.99, 0.74 - amt * 0.3), (1, 1, 1)), (1.0, (1, 1, 1))])
        col = t.mix(col, crgb, t.bw(f))
    if ao > 0:
        col = t.mix(col, t.mix((1, 1, 1), t.ao(ao_dist), ao), 1.0, 'MULTIPLY')
    if post:
        col = post(t, col, co)
    nrm = bump_from(t, t.noise(bump_scale, 6, 0.6, co, stretch=bump_stretch), bump, 0.0015 * max(1.0, 30 / bump_scale)) if bump > 0 else None
    return finish_mat(t, col, rough, metal, nrm, emit=emit)


def glass_mat(name, tint=(0.92, 0.96, 0.95), rough=0.05):
    """Glass is not baked: exported as a plain material the game turns into its own glass (name starts 'glass')."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*tint, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Alpha'].default_value = 0.18
    m.blend_method = 'BLEND'
    m['nobake'] = 1
    return m


def assign(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


def add_mat(ob, m):
    if m.name not in [s.name for s in ob.data.materials if s]:
        ob.data.materials.append(m)
    return [s.name for s in ob.data.materials].index(m.name)


# ------------------------------------------------------------------ modelling helpers
def obj_join(obs, name):
    obs = [o for o in obs if o]
    for o in obs:
        if o.modifiers:
            tk.apply(o)
    return tk.join(obs, name)


def bevel(ob, w, segs=2, angle=35, harden=False):
    m = ob.modifiers.new('bev', 'BEVEL')
    m.width = w
    m.segments = segs
    m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(angle)
    m.harden_normals = harden
    m.miter_outer = 'MITER_ARC'
    tk.apply(ob)
    return ob


def bbox(o):
    V = tk.verts(o)
    return V.min(0), V.max(0)


def text_mesh(name, s, size, font=FONT_SANS, depth=0.002, align='CENTER', bevel_d=0.0, spacing=1.0, width=None, res=12):
    """Raised letters: a text object converted to a mesh in the XY plane (reads along +X, up +Y), extruded along +Z."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = s
    cu.size = size
    cu.extrude = depth / 2
    cu.bevel_depth = bevel_d
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.space_line = 1.05
    cu.space_character = spacing
    cu.resolution_u = res
    if width:
        cu.text_boxes[0].width = width
    try:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    except Exception:  # noqa: BLE001
        pass
    ob = bpy.data.objects.new(name, cu)
    tk.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    o = tk.link(bpy.data.objects.new(name, me))
    tk.move(o, (0, 0, depth / 2))
    return o


def to_plane(o, plane='XZ', at=(0, 0, 0), yaw=0.0):
    """Turn an XY text mesh to stand in the XZ plane facing -Y (the model's front), then place it."""
    if plane == 'XZ':
        tk.rotate(o, 90, 'X')  # +Y up -> +Z up, extrusion +Z -> -Y (toward the viewer in front)
    if yaw:
        tk.rotate(o, yaw, 'Z')
    tk.move(o, at)
    return o


def wrap_cyl(o, r, cx=0.0, cy=0.0, front=-1):
    """Wrap a flat XZ mesh (facing -Y, at y <= 0) round a vertical cylinder of radius r: x becomes arc length."""
    V = tk.verts(o)
    a = V[:, 0] / r
    d = r - V[:, 1] * front * -1  # depth: y < 0 sticks out
    d = r + np.maximum(0, -V[:, 1])
    V2 = np.stack([cx + d * np.sin(a), cy - d * np.cos(a), V[:, 2]], 1)
    tk.set_verts(o, V2)
    return o


def metaball_mesh(name, elems, res=0.05, thresh=0.6):
    """An organic form from metaball elements: (kind, centre, radius, size xyz, rotation quat/euler deg, negative)."""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = thresh
    for e in elems:
        kind, c, r = e[0], e[1], e[2]
        el = mb.elements.new(type=kind)
        el.co = c
        el.radius = r
        if len(e) > 3 and e[3] is not None:
            el.size_x, el.size_y, el.size_z = e[3]
        if len(e) > 4 and e[4] is not None:
            from mathutils import Euler
            el.rotation = Euler([math.radians(x) for x in e[4]]).to_quaternion()
        if len(e) > 5 and e[5]:
            el.use_negative = True
        el.stiffness = e[6] if len(e) > 6 else 2.0
    ob = bpy.data.objects.new(name, mb)
    tk.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    return tk.link(bpy.data.objects.new(name, me))


def remesh(ob, voxel, smooth_iter=0):
    m = ob.modifiers.new('rm', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    m.use_smooth_shade = True
    tk.apply(ob)
    if smooth_iter:
        s = ob.modifiers.new('sm', 'SMOOTH')
        s.iterations = smooth_iter
        s.factor = 0.5
        tk.apply(ob)
    return ob


# ------------------------------------------------------------------ baking
def _select_only(o):
    for x in bpy.context.scene.objects:
        if x is not None:
            x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def unwrap(o, angle=60, margin=0.004):
    _select_only(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def bake(o, size=1024, samples=16, name=None, others_visible=False, normal=True, keep_uv=False, emit=False):
    """Bake o's materials into one atlas material (colour, ORM, normal). Materials flagged nobake (glass) stay as they
    are on their own faces. Returns the baked material."""
    name = name or o.name
    sc = bpy.context.scene
    mats = [s.material for s in o.material_slots]
    bakeable = [m for m in mats if m and not m.get('nobake')]
    if not bakeable:
        return None
    if not keep_uv:
        unwrap(o)
    hidden = []
    if not others_visible:
        for x in sc.objects:
            if x is not o and x.type == 'MESH' and not x.hide_render:
                hidden.append(x)
                x.hide_render = True
    imgs = {}
    for key, w, colr in (('col', size, True), ('orm', size // 2, False), ('nrm', size, False), ('emi', size // 2, True)):
        if key == 'nrm' and not normal:
            continue
        if key == 'emi' and not emit:
            continue
        im = bpy.data.images.new(f'{name}_{key}', w, w, alpha=False, float_buffer=False)
        im.colorspace_settings.name = 'sRGB' if colr else 'Non-Color'
        imgs[key] = im
    # each bakeable material gets an image node (active) per pass and an emission tap
    taps = {}
    for m in bakeable:
        t = NT(m)
        out = next(n for n in t.N if n.type == 'OUTPUT_MATERIAL')
        p = t.N[m['principled']]
        em = t.n('ShaderNodeEmission')
        comb = t.n('ShaderNodeCombineColor')
        comb.inputs[0].default_value = 1.0
        t.l(t.N['ROUGH'].outputs[0], comb.inputs[1])
        t.l(t.N['METAL'].outputs[0], comb.inputs[2])
        imn = t.n('ShaderNodeTexImage')
        taps[m.name] = (t, out, p, em, comb, imn)
    _select_only(o)

    def run(kind, key, src):
        for m in bakeable:
            t, out, p, em, comb, imn = taps[m.name]
            imn.image = imgs[key]
            t.N.active = imn
            imn.select = True
            for lk in list(out.inputs[0].links):
                t.L.remove(lk)
            if src == 'principled':
                t.l(p.outputs[0], out.inputs[0])
            else:
                s_ = {'BASE': t.N['BASE'].outputs[0], 'ORM': comb.outputs[0], 'EMIT': t.N['EMIT'].outputs[0] if 'EMIT' in t.N else t.rgb((0, 0, 0))}[src]
                t.l(s_, em.inputs[0])
                t.l(em.outputs[0], out.inputs[0])
        if kind == 'NORMAL':
            sc.cycles.samples = 4
            bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=12, use_clear=True)
        else:
            bpy.ops.object.bake(type='EMIT', margin=12, use_clear=True)

    sc.cycles.samples = samples
    run('EMIT', 'col', 'BASE')
    sc.cycles.samples = 1
    run('EMIT', 'orm', 'ORM')
    if emit:
        run('EMIT', 'emi', 'EMIT')
    if normal:
        run('NORMAL', 'nrm', 'principled')
    for x in hidden:
        x.hide_render = False
    # save
    files = {}
    for key, im in imgs.items():
        ext = 'png' if key == 'nrm' else 'jpg'
        f = os.path.join(BUILD, f'{name}_{key}.{ext}')
        im.filepath_raw = f
        im.file_format = 'PNG' if ext == 'png' else 'JPEG'
        sc.render.image_settings.quality = 92
        im.save()
        files[key] = f
    # the baked material
    bm_, t = new_mat(f'B_{name}')
    if t is None:
        t = NT(bm_)
        t.N.clear()
    p = t.n('ShaderNodeBsdfPrincipled')
    out = t.n('ShaderNodeOutputMaterial')
    t.l(p.outputs[0], out.inputs[0])
    ci = t.n('ShaderNodeTexImage', image=imgs['col'])
    t.l(ci.outputs[0], p.inputs['Base Color'])
    oi = t.n('ShaderNodeTexImage', image=imgs['orm'])
    sp = t.n('ShaderNodeSeparateColor')
    t.l(oi.outputs[0], sp.inputs[0])
    t.l(sp.outputs[1], p.inputs['Roughness'])
    t.l(sp.outputs[2], p.inputs['Metallic'])
    if normal:
        ni = t.n('ShaderNodeTexImage', image=imgs['nrm'])
        nm = t.n('ShaderNodeNormalMap')
        t.l(ni.outputs[0], nm.inputs['Color'])
        t.l(nm.outputs[0], p.inputs['Normal'])
    if emit:
        ei = t.n('ShaderNodeTexImage', image=imgs['emi'])
        t.l(ei.outputs[0], p.inputs['Emission Color'])
        p.inputs['Emission Strength'].default_value = 1.0
    # swap: every bakeable slot -> the baked material (nobake slots keep theirs)
    for i, s in enumerate(o.material_slots):
        if s.material and not s.material.get('nobake'):
            s.material = bm_
    # merge duplicate slots
    _merge_slots(o)
    return bm_


def _merge_slots(o):
    names = []
    for s in o.material_slots:
        if s.material and s.material.name not in names:
            names.append(s.material.name)
    idx = [names.index(s.material.name) if s.material else 0 for s in o.material_slots]
    me = o.data
    cur = np.zeros(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get('material_index', cur)
    new = np.array(idx, dtype=np.int32)[np.clip(cur, 0, len(idx) - 1)] if idx else cur
    me.materials.clear()
    for n in names:
        me.materials.append(bpy.data.materials[n])
    me.polygons.foreach_set('material_index', new)
    me.update()


# ------------------------------------------------------------------ export and preview
def export(objs, fname, extras=True):
    for x in bpy.context.scene.objects:
        if x is not None:
            x.select_set(False)
    for o in objs:
        o.select_set(True)
    path = os.path.join(OUT, fname)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_texcoords=True, export_normals=True, export_materials='EXPORT', export_image_format='AUTO',
                              export_extras=extras, export_animations=False, export_cameras=False, export_lights=False)
    print('wrote', path, os.path.getsize(path) // 1024, 'KB')
    return path


def preview(path, objs=None, cam=((4, -6, 3), (0, 0, 1)), res=(960, 720), samples=24, lens=50, sun=(50, -20, -35), bg=(0.42, 0.40, 0.38)):
    sc = bpy.context.scene
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (*bg, 1)
    tk.preview(path, objs=objs, res=res, cam=cam, samples=samples, lens=lens)


def tris(objs):
    return sum(tk.tri_count(o) for o in objs)


# ------------------------------------------------------------------ tiled (unbaked) surfaces for architecture
def tile_mat(name, tid, tile=1.0, tint=(1, 1, 1), sat=1.0, val=1.0, rough_k=1.0, metal=0.0, nscale=1.0):
    """Full-resolution photo surface that repeats every `tile` metres over metre UVs (cube_uv): exported as is
    (KHR_texture_transform carries the repeat), never baked; the game's SSAO and shadows do the occlusion."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = NT(m)
    t.N.clear()
    d, n, a = (os.path.join(CACHE, 'tile', f'{tid}_{k}.jpg') for k in ('diff', 'nor', 'arm'))
    if not os.path.exists(d):
        d, n, a = tex_files(tid)
    uv = t.n('ShaderNodeUVMap')
    mp = t.n('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
    t.l(uv.outputs[0], mp.inputs[0])
    p = t.n('ShaderNodeBsdfPrincipled')
    out = t.n('ShaderNodeOutputMaterial')
    t.l(p.outputs[0], out.inputs[0])
    di = t.n('ShaderNodeTexImage', image=image(d, True))
    t.l(mp.outputs[0], di.inputs[0])
    col = di.outputs[0]
    if sat != 1.0 or val != 1.0:
        col = t.hsv(col, sat=sat, v=val)
    if tint != (1, 1, 1):
        col = t.mix(col, tint, 1.0, 'MULTIPLY')
    t.l(col, p.inputs['Base Color'])
    ai = t.n('ShaderNodeTexImage', image=image(a, False))
    t.l(mp.outputs[0], ai.inputs[0])
    sp = t.n('ShaderNodeSeparateColor')
    t.l(ai.outputs[0], sp.inputs[0])
    t.l(sp.outputs[1], p.inputs['Roughness'])
    t.l(sp.outputs[2], p.inputs['Metallic'])  # (the scan's ORM goes out as is: arm's B is its metalness)
    ni = t.n('ShaderNodeTexImage', image=image(n, False))
    t.l(mp.outputs[0], ni.inputs[0])
    nm = t.n('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = nscale
    t.l(ni.outputs[0], nm.inputs['Color'])
    t.l(nm.outputs[0], p.inputs['Normal'])
    m['nobake'] = 1
    return m


def image_mat(name, path, rough=0.8, metal=0.0, alpha=False):
    """A printed / painted image on UVs 0..1 (signs, labels, photos): exported as is."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    im = m.node_tree.nodes.new('ShaderNodeTexImage')
    im.image = image(path, True)
    m.node_tree.links.new(im.outputs[0], p.inputs['Base Color'])
    if alpha:
        m.node_tree.links.new(im.outputs[1], p.inputs['Alpha'])
        m.blend_method = 'CLIP'
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    m['nobake'] = 1
    return m


def cube_uv(o, size=1.0):
    _select_only(o)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=size, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def card(name, w, h, mat, at=(0, 0, 0), plane='XZ', thick=0.0):
    """A flat rectangle with UVs 0..1 (front faces -Y in XZ, +Z in XY)."""
    hw, hh = w / 2, h / 2
    if plane == 'XZ':
        V = [(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)]
    else:
        V = [(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)]
    o = tk.from_pydata(name, V, [[0, 1, 2, 3]])
    uvl = o.data.uv_layers.new(name='UVMap')
    corner = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for li in o.data.polygons[0].loop_indices:  # by vertex: from_pydata's normal fix may have turned the loop round
        uvl.data[li].uv = corner[o.data.loops[li].vertex_index]
    if plane == 'XZ':
        # make the normal face -Y
        if o.data.polygons[0].normal.y > 0:
            o.data.flip_normals()
    tk.move(o, at)
    assign(o, mat)
    return o
