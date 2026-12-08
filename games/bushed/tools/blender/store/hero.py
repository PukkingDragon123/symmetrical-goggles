"""r10-shop (round 2): Pruneau's hero pieces, modelled in Blender (headless: blender -b -P hero.py), with
full-resolution CC0 scans (public/assets/textures/store_hd, made by derive_tex.py) on real-scale cube-projected UVs:

  barrel_stove_r10.glb  the barrel stove: a 45-gallon drum (lathed: rolled chimes, two rolling hoops) in stove black
                        burned through to rust, cast-iron cradle legs with feet and a brace, the cast door kit (faceplate
                        with its opening, raised lip, bolts, hinge pins), the flue collar; nodes stove_body (origin on
                        the floor under the drum's centre, door toward +Z), stove_door (origin = the hinge, as in
                        src/places/stove.ts), stove_pipe (a 0.6 m stovepipe length, crimped, seamed; origin at its
                        bottom), stove_damper (a 0.3 m length with the damper's rod and spiral handle)
  drinks_cooler.glb     a two-door glass-front drinks cooler's cabinet (no maker's name): white enamel sides and top
                        with rounded front edges, a plain red enamel header with aluminium strips, aluminium door
                        frames with black gaskets and long bar handles on standoffs, the louvred compressor grille in
                        the kick plate, levelling feet. Origin at the bottom centre; front toward +Z. (The glass, the
                        lit back, the shelves and the stock are the store's own.)
  chainsaw_r10.glb      a chainsaw (no maker's name): orange housing, black handles, starter, brake guard, muffler,
                        steel bar with its chain. Same frame as the generated product (bottom on y = 0, bar along +Z).
"""
import bpy, bmesh, math, os, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TEX = os.path.join(GAME, 'public', 'assets', 'textures', 'store_hd')
OUT = os.path.join(GAME, 'public', 'assets', 'models', 'store')


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


MATS = {}


def mat(name, tex, tint=(1, 1, 1, 1), rough=None):
    key = name
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    def img(suf, color):
        p = os.path.join(TEX, f'{tex}_{suf}.jpg')
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(p, check_existing=True)
        n.image.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
        return n
    d = img('diff', True)
    if tint != (1, 1, 1, 1):
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        nt.links.new(d.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = tint
        nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    else:
        nt.links.new(d.outputs['Color'], bsdf.inputs['Base Color'])
    nrm = img('nor', False)
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(nrm.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    arm = img('arm', False)
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(arm.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    MATS[key] = m
    return m


def plain(name, color, rough=0.5, metal=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    MATS[name] = m
    return m


def obj_from_bm(bm, name, m):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(m)
    return ob


def lathe(name, prof, m, seg=40, axis='Z', at=(0, 0, 0)):
    """profile [(r, h)] spun about the axis (h along it)"""
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0, h)) for r, h in prof]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
    bmesh.ops.spin(bm, geom=verts + edges, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=seg, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_from_bm(bm, name, m)
    if axis == 'Y':     # glTF Y up == Blender Z up; 'Y' here means Blender's -Y.. use for the drum along the game's Z
        ob.rotation_euler = (math.pi / 2, 0, 0)
    ob.location = at
    return ob


def box(name, size, at, m, bevel=0.004, segs=2, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=rot)
    ob = bpy.context.active_object; ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = segs; bv.limit_method = 'ANGLE'
    ob.data.materials.append(m)
    return ob


def cyl(name, r, h, at, m, seg=24, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=h, location=at, rotation=rot)
    ob = bpy.context.active_object; ob.name = name
    if bevel:
        bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    ob.data.materials.append(m)
    return ob


def tube(name, pts, r, m, closed=False, res=4):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY' if res == 0 else 'NURBS'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1)
    sp.use_cyclic_u = closed
    if res:
        sp.order_u = min(4, len(pts)); sp.use_endpoint_u = not closed; sp.resolution_u = res
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.active_object
    ob.data.materials.clear(); ob.data.materials.append(m)
    return ob


def g2b(x, y, z):
    """game frame (Y up, +Z toward the viewer) -> Blender (Z up): (x, -z, y)"""
    return (x, -z, y)


def finish(obs, name, uv=0.8, origin=(0, 0, 0)):
    """apply modifiers, real-scale cube UVs, join, smooth by angle + weighted normals; origin in game coords"""
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.convert(target='MESH')
    for o in obs:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.cube_project(cube_size=uv, scale_to_bounds=False, correct_aspect=True)
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.active_object; ob.name = name; ob.data.name = name
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier='wn')
    # origin: move the mesh so the given game point is at the object's origin
    o = Vector(g2b(*origin))
    ob.data.transform(Matrix.Translation(-o)); ob.location = o
    return ob


def export(path, names):
    bpy.ops.object.select_all(action='DESELECT')
    for n in names:
        bpy.data.objects[n].select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='JPEG', export_image_quality=86,
                              export_yup=True, export_apply=True, export_materials='EXPORT', export_texcoords=True, export_normals=True,
                              export_animations=False, export_tangents=False)
    tris = 0
    for n in names:
        me = bpy.data.objects[n].data; tris += sum(len(p.vertices) - 2 for p in me.polygons)
    print('HERO', os.path.basename(path), json.dumps({'tris': tris, 'kb': os.path.getsize(path) // 1024, 'nodes': names}), flush=True)


# ================================================================================================= the barrel stove
def stove():
    reset(); MATS.clear()
    drum_m, iron_m, pipe_m = mat('stove_black', 'stove_black'), mat('cast_iron', 'cast_iron'), mat('stovepipe', 'stovepipe')
    R, L, AY = 0.29, 0.86, 0.56
    hz = L / 2
    # drum: profile from the back end to the front along the game's +Z (spun about Blender Z, then laid along -Y)
    prof = [(0.0, -hz + 0.004), (R - 0.03, -hz + 0.004), (R - 0.012, -hz), (R + 0.007, -hz + 0.004), (R + 0.008, -hz + 0.012), (R, -hz + 0.022)]
    for zz in (-L / 6, L / 6):
        prof += [(R, zz - 0.024), (R + 0.004, zz - 0.016), (R + 0.012, zz - 0.006), (R + 0.012, zz + 0.006), (R + 0.004, zz + 0.016), (R, zz + 0.024)]
    prof += [(R, hz - 0.022), (R + 0.008, hz - 0.012), (R + 0.007, hz - 0.004), (R - 0.004, hz)]
    drum = lathe('drum', prof, drum_m, seg=48)
    drum.rotation_euler = (-math.pi / 2, 0, 0)        # Blender +Z -> -Y == game +Z
    drum.location = g2b(0, AY, 0)
    inner = lathe('inner', [(R - 0.01, hz - 0.002), (R - 0.01, -hz + 0.02), (0.0, -hz + 0.02)], iron_m, seg=32)
    inner.rotation_euler = (-math.pi / 2, 0, 0); inner.location = g2b(0, AY, 0)
    parts = [drum, inner]
    # cradle legs: two cast arches hugging the drum, splayed legs, feet, a brace between each pair
    for zz in (-hz + 0.16, hz - 0.16):
        arc = [g2b(math.cos(a) * (R + 0.016), AY + math.sin(a) * (R + 0.016), zz) for a in [math.pi * (1.06 + 0.88 * k / 12) for k in range(13)]]
        parts.append(tube('arch', arc, 0.017, iron_m))
        for s in (-1, 1):
            top = (s * R * 0.84, AY - R * 0.52, zz)
            foot = (s * (R + 0.07), 0.024, zz + (0.035 if zz > 0 else -0.035))
            parts.append(tube('leg', [g2b(*top), g2b(s * R * 0.98, AY * 0.42, zz), g2b(*foot)], 0.02, iron_m))
            parts.append(box('foot', (0.1, 0.075, 0.026), g2b(foot[0], 0.013, foot[2]), iron_m, bevel=0.006))
        parts.append(tube('brace', [g2b(-R * 0.93, AY * 0.36, zz), g2b(R * 0.93, AY * 0.36, zz)], 0.011, iron_m, res=0))
    # the cast faceplate: a disc with the door opening cut through, a raised lip round it, bolts, hinge pins
    dw, dh = 0.3, 0.25
    fz = hz + 0.007
    face = cyl('face', R + 0.01, 0.016, g2b(0, AY, fz + 0.008), iron_m, seg=48, rot=(math.pi / 2, 0, 0), bevel=0.003)
    hole = box('hole', (dw, 0.1, dh), g2b(0, AY, fz), iron_m, bevel=0)
    bo = face.modifiers.new('cut', 'BOOLEAN'); bo.object = hole; bo.operation = 'DIFFERENCE'
    bpy.context.view_layer.objects.active = face
    bpy.ops.object.modifier_apply(modifier='cut')
    bpy.data.objects.remove(hole)
    parts.append(face)
    for yy in (dh / 2 + 0.02, -dh / 2 - 0.02):
        parts.append(box('lip', (dw + 0.08, 0.026, 0.034), g2b(0, AY + yy, fz + 0.024), iron_m, bevel=0.006))
    for xx in (dw / 2 + 0.02, -dw / 2 - 0.02):
        parts.append(box('lip', (0.034, 0.026, dh + 0.04), g2b(xx, AY, fz + 0.024), iron_m, bevel=0.006))
    for k in range(8):
        a = k / 8 * math.tau + 0.2
        parts.append(cyl('bolt', 0.011, 0.014, g2b(math.cos(a) * (R - 0.035), AY + math.sin(a) * (R - 0.035), fz + 0.02), iron_m, seg=6, rot=(math.pi / 2, 0, 0), bevel=0.002))
    for yy in (-0.07, 0.07):
        parts.append(cyl('pin', 0.011, 0.07, g2b(-dw / 2 - 0.05, AY + yy, fz + 0.03), iron_m, seg=10, bevel=0.002))
    # the firebox behind the opening (dark: the fire glow is the store's own)
    parts.append(box('firebox', (dw - 0.01, 0.004, dh - 0.01), g2b(0, AY, fz - 0.03), plain('soot', (0.02, 0.018, 0.016, 1), 0.95), bevel=0))
    # the flue collar on the crown toward the back
    col = lathe('collar', [(0.108, 0.0), (0.108, 0.022), (0.09, 0.03), (0.081, 0.034), (0.081, 0.08)], iron_m, seg=28)
    col.location = g2b(0, AY + R - 0.024, -hz + 0.2)
    parts.append(col)
    body = finish(parts, 'stove_body', uv=0.9, origin=(0, 0, 0))
    # ---- the door (own node, origin on the hinge line, the leaf toward +X)
    hinge = (-dw / 2 - 0.05, AY, hz + 0.004 + 0.03)
    dparts = []
    x0, x1 = 0.02, dw + 0.06
    hx, hy, hzz = hinge
    dparts.append(box('leaf', (x1 - x0, 0.018, dh + 0.03), g2b(hx + (x0 + x1) / 2, hy, hzz), iron_m, bevel=0.005))
    for yy in (dh / 2 - 0.01, -dh / 2 + 0.01):
        dparts.append(box('rib', (x1 - x0 - 0.03, 0.016, 0.018), g2b(hx + (x0 + x1) / 2, hy + yy, hzz + 0.014), iron_m, bevel=0.004))
    cx = hx + (x0 + x1) / 2 + 0.01
    sd = lathe('spin', [(0.0, 0.034), (0.03, 0.03), (0.07, 0.014), (0.074, 0.006), (0.074, 0.0)], iron_m, seg=24)
    sd.rotation_euler = (-math.pi / 2, 0, 0); sd.location = g2b(cx, hy, hzz + 0.008)
    dparts.append(sd)
    for k in range(6):
        a = k / 6 * math.tau
        dparts.append(cyl('vent', 0.009, 0.008, g2b(cx + math.cos(a) * 0.045, hy + math.sin(a) * 0.045, hzz + 0.03), plain('soot', (0.02, 0.018, 0.016, 1), 0.95), seg=8, rot=(math.pi / 2, 0, 0)))
    hxx = hx + x1 - 0.03
    dparts.append(tube('handle', [g2b(hxx, hy + 0.06, hzz + 0.01), g2b(hxx + 0.012, hy + 0.045, hzz + 0.07), g2b(hxx + 0.012, hy - 0.045, hzz + 0.07), g2b(hxx, hy - 0.06, hzz + 0.01)], 0.008, iron_m))
    for yy in (0.07, -0.07):
        dparts.append(box('strap', (0.075, 0.012, 0.024), g2b(hx + 0.045, hy + yy, hzz - 0.002), iron_m, bevel=0.003))
    door = finish(dparts, 'stove_door', uv=0.6, origin=hinge)
    # ---- a stovepipe length (0.6 m, crimped at the bottom, a lock seam up one side) and the damper length
    PR = 0.077
    pp = [lathe('pipe', [(PR - 0.004, 0.0), (PR - 0.004, 0.05), (PR - 0.001, 0.056), (PR, 0.06), (PR, 0.6)], pipe_m, seg=32)]
    for k in range(10):   # the crimps
        a = k / 10 * math.tau
        pp.append(box('crimp', (0.006, 0.006, 0.04), g2b(math.cos(a) * (PR - 0.006), 0.025, math.sin(a) * (PR - 0.006)), pipe_m, bevel=0.0015, rot=(0, 0, -a)))
    pp.append(box('seam', (0.008, 0.006, 0.54), g2b(PR, 0.33, 0), pipe_m, bevel=0.002))
    for o in pp[1:]:
        pass
    pipe = finish(pp, 'stove_pipe', uv=0.5, origin=(0, 0, 0))
    dp = [lathe('dpipe', [(PR - 0.004, 0.0), (PR - 0.004, 0.05), (PR - 0.001, 0.056), (PR, 0.06), (PR, 0.3)], pipe_m, seg=32)]
    dp.append(tube('rod', [g2b(-PR - 0.03, 0.18, 0), g2b(PR + 0.01, 0.18, 0)], 0.004, iron_m, res=0))
    spiral = [g2b(-PR - 0.03 - 0.004 * k / 6, 0.18 + math.sin(k / 6 * math.tau * 1.5) * 0.022, math.cos(k / 6 * math.tau * 1.5) * 0.022) for k in range(1, 24)]
    dp.append(tube('spring', spiral, 0.0035, plain('brass', (0.55, 0.42, 0.2, 1), 0.45, 1.0)))
    damper = finish(dp, 'stove_damper', uv=0.5, origin=(0, 0, 0))
    # nodes side by side in the file: the game reads each by name
    export(os.path.join(OUT, 'barrel_stove_r10.glb'), ['stove_body', 'stove_door', 'stove_pipe', 'stove_damper'])


# ================================================================================================= the drinks cooler
def cooler():
    reset(); MATS.clear()
    white = mat('enamel_white', 'enamel_white')
    red = mat('enamel_red', 'enamel_white', tint=(0.62, 0.09, 0.07, 1))
    alu = mat('alu_trim', 'alu_trim')
    black = mat('grille_black', 'saw_black')
    gasket = plain('gasket', (0.03, 0.03, 0.03, 1), 0.8)
    W, D, H = 1.14, 0.68, 2.02
    zf = D / 2
    p = []
    for s in (-1, 1):
        p.append(box('side', (0.06, D, H), g2b(s * (W / 2 - 0.03), H / 2, 0), white, bevel=0.012, segs=3))
        p.append(box('trim', (0.022, 0.022, H - 0.02), g2b(s * (W / 2 - 0.012), H / 2, zf - 0.008), alu, bevel=0.004))
    p.append(box('top', (W - 0.02, D, 0.1), g2b(0, H - 0.05, 0), white, bevel=0.01, segs=3))
    p.append(box('back', (W - 0.04, 0.02, H - 0.02), g2b(0, H / 2, -zf + 0.01), white, bevel=0.004))
    # the header: a plain red enamel panel on top of the front, aluminium strips above and below
    p.append(box('header', (W, 0.1, 0.26), g2b(0, H + 0.13, zf - 0.07), red, bevel=0.01, segs=3))
    for yy in (H + 0.01, H + 0.255):
        p.append(box('hstrip', (W + 0.004, 0.026, 0.016), g2b(0, yy, zf - 0.02), alu, bevel=0.004))
    # kick plate with the compressor grille: a black louvred panel in an aluminium frame
    p.append(box('kick', (W - 0.12, D - 0.04, 0.16), g2b(0, 0.08, -0.01), black, bevel=0.004))
    p.append(box('kframe', (W - 0.1, 0.02, 0.15), g2b(0, 0.085, zf - 0.02), alu, bevel=0.004))
    for k in range(16):
        x = -W / 2 + 0.1 + k * (W - 0.2) / 15
        p.append(box('louvre', (0.034, 0.008, 0.11), g2b(x, 0.085, zf - 0.006), black, bevel=0.002, rot=(0, 0, math.radians(30))))
    for s in (-1, 1):
        for zz in (-zf + 0.06, zf - 0.08):
            p.append(cyl('foot', 0.022, 0.03, g2b(s * (W / 2 - 0.07), 0.015, zz), alu, seg=12, bevel=0.003))
    # two doors: aluminium frames (stiles, rails), black gaskets, bar handles on standoffs
    dwid = (W - 0.12) / 2
    for k in range(2):
        a = -W / 2 + 0.06 + k * dwid
        b = a + dwid
        cx = (a + b) / 2
        y0, y1 = 0.16, H - 0.1
        for xx in (a + 0.022, b - 0.022):
            p.append(box('stile', (0.044, 0.045, y1 - y0), g2b(xx, (y0 + y1) / 2, zf + 0.005), alu, bevel=0.006, segs=2))
        for yy, hh in ((y0 + 0.03, 0.06), (y1 - 0.022, 0.044)):
            p.append(box('rail', (b - a - 0.06, 0.045, hh), g2b(cx, yy, zf + 0.005), alu, bevel=0.006, segs=2))
        for xx in (a + 0.047, b - 0.047):
            p.append(box('gasket', (0.008, 0.01, y1 - y0 - 0.09), g2b(xx, (y0 + y1) / 2 + 0.01, zf + 0.012), gasket, bevel=0.002))
        hx = b - 0.07 if k == 0 else a + 0.07
        p.append(tube('handle', [g2b(hx, 0.78, zf + 0.03), g2b(hx, 0.8, zf + 0.07), g2b(hx, 1.48, zf + 0.07), g2b(hx, 1.5, zf + 0.03)], 0.012, alu))
        for yy in (0.79, 1.49):
            p.append(cyl('standoff', 0.012, 0.04, g2b(hx, yy, zf + 0.03), alu, seg=10, rot=(math.pi / 2, 0, 0)))
    ob = finish(p, 'drinks_cooler', uv=1.2, origin=(0, 0, 0))
    export(os.path.join(OUT, 'drinks_cooler.glb'), ['drinks_cooler'])


# ================================================================================================= the chainsaw
def chainsaw():
    reset(); MATS.clear()
    orange = mat('saw_orange', 'saw_orange')
    black = mat('saw_black', 'saw_black')
    steel = mat('bar_steel', 'alu_trim')
    chain_m = mat('chain', 'cast_iron')
    p = []
    def rbox(n, size, at, m, bev=0.018, rot=(0, 0, 0)):
        return box(n, size, g2b(*at), m, bevel=bev, segs=4, rot=rot)
    p.append(rbox('housing', (0.16, 0.3, 0.16), (0, 0.1, -0.03), orange, 0.03))
    p.append(rbox('cover', (0.15, 0.25, 0.055), (0, 0.205, -0.045), orange, 0.02))
    for i in range(5):
        p.append(box('slot', (0.07, 0.008, 0.006), g2b(0, 0.233, -0.12 + i * 0.03), black, bevel=0.002))
    p.append(cyl('starter', 0.058, 0.02, g2b(-0.088, 0.1, -0.09), black, seg=28, rot=(0, math.pi / 2, 0), bevel=0.006))
    for k in range(10):
        a = k / 10 * math.tau
        p.append(box('fin', (0.006, 0.04, 0.004), g2b(-0.1, 0.1 + math.sin(a) * 0.03, -0.09 + math.cos(a) * 0.03), black, bevel=0.001, rot=(a, 0, 0)))
    p.append(tube('cord', [g2b(-0.1, 0.13, -0.09), g2b(-0.11, 0.165, -0.09)], 0.003, black, res=0))
    p.append(cyl('grip', 0.011, 0.06, g2b(-0.114, 0.172, -0.09), black, seg=10, rot=(0, 0, 0), bevel=0.003))
    # the rear handle loop, the trigger and its lockout
    p.append(tube('rear', [g2b(0, 0.19, -0.17), g2b(0, 0.235, -0.26), g2b(0, 0.205, -0.39), g2b(0, 0.12, -0.425), g2b(0, 0.05, -0.385), g2b(0, 0.035, -0.2)], 0.018, black))
    p.append(box('trigger', (0.012, 0.04, 0.03), g2b(0, 0.18, -0.3), black, bevel=0.003, rot=(math.radians(20), 0, 0)))
    # the front handle bar arching over the top from the left side
    p.append(tube('front', [g2b(-0.1, 0.03, 0.05), g2b(-0.112, 0.22, 0.042), g2b(-0.05, 0.305, 0.036), g2b(0.05, 0.295, 0.034), g2b(0.1, 0.2, 0.03), g2b(0.1, 0.06, 0.03)], 0.013, black))
    # the chain brake's hand guard, the muffler, the sprocket cover, caps
    p.append(rbox('guard', (0.15, 0.008, 0.07), (-0.01, 0.255, 0.085), black, 0.003, rot=(math.radians(-55), 0, 0)))
    p.append(rbox('muffler', (0.075, 0.045, 0.07), (-0.04, 0.07, 0.135), steel, 0.01))
    p.append(rbox('sprocket', (0.024, 0.17, 0.11), (0.088, 0.09, 0.08), black, 0.008))
    for z, m in ((-0.14, orange), (-0.06, black)):
        p.append(cyl('cap', 0.017, 0.014, g2b(0.083, 0.045, z), m, seg=14, rot=(0, math.pi / 2, 0), bevel=0.003))
    # the bar: a steel plate with a rounded nose, and the chain round its edge
    bm = bmesh.new()
    outline = []
    blen, bw, nr = 0.42, 0.072, 0.03
    outline.append((0.0, -bw / 2)); outline.append((blen, -nr))
    for k in range(1, 12):
        a = -math.pi / 2 + k / 12 * math.pi
        outline.append((blen + math.cos(a) * nr, math.sin(a) * nr))
    outline.append((blen, nr)); outline.append((0.0, bw / 2))
    vs = [bm.verts.new((u, v, 0)) for u, v in outline]
    f = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += 0.005
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bar = obj_from_bm(bm, 'bar', steel)
    # bar frame: plate in Blender XY -> game: u along +Z, v along Y, thickness along X
    bar.matrix_world = Matrix.Translation(Vector(g2b(0.0025 + 0.083, 0.09, 0.12))) @ Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    p.append(bar)
    # chain: links along the outline, 6 mm out from the edge
    per = []
    for i in range(len(outline) - 1):
        a, b = Vector(outline[i]), Vector(outline[i + 1])
        n = max(1, int((b - a).length / 0.0095))
        for k in range(n):
            per.append((a.lerp(b, k / n), (b - a).normalized()))
    for (pt, d) in per:
        nrm = Vector((d.y, -d.x))
        q = pt + nrm * 0.004
        gx, gy, gz = 0.0025 + 0.083 + 0.0025, 0.09 + q.y, 0.12 + q.x
        ang = math.atan2(d.y, d.x)
        p.append(box('link', (0.008, 0.008, 0.005), g2b(gx, gy, gz), chain_m, bevel=0, rot=(-ang, 0, 0)))
    ob = finish(p, 'chainsaw', uv=0.3, origin=(0, 0, 0))
    export(os.path.join(OUT, 'chainsaw_r10.glb'), ['chainsaw'])


if __name__ == '__main__':
    import sys
    which = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['stove', 'cooler', 'chainsaw']
    for w in which:
        {'stove': stove, 'cooler': cooler, 'chainsaw': chainsaw}[w]()
