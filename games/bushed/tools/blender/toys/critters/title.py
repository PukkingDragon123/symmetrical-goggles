"""r12-toys2: the FEARSOME CRITTERS title as chunky 3D letters for the packaging (packaging2.py), the Gacha Garage way
(../logo3d/scene.py, whose hand-painted letter finish, toy import, resting and render set-up this reuses), but every
letter is set in a real typeface: Ultra (Astigmatic, Apache 2.0), a fat wood-type slab, extruded and bevelled.
FEARSOME rides on CRITTERS' tops; three of the series sit on, push and peek round the letters (their own build glbs),
all in one Cycles scene with shadow catchers so the contact shadows are real. No pixel type anywhere (art direction v7).
    blender -b -P tools/blender/toys/critters/title.py -- [--samples 40]   -> _build/critters/title.png (transparent)
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TOYS = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(TOYS, 'logo3d'))
import scene as S3  # noqa: E402  (the GG title scene: paint(), toy(), drop(), world_verts(), bbox())

BUILD = os.path.join(TOYS, '_build', 'critters')
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SAMPLES = int(A[A.index('--samples') + 1]) if '--samples' in A else 40
FONT = os.path.join(HERE, 'fonts', 'Ultra-Regular.ttf')


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# the two lines' finishes (S3.paint: a brush-banded ramp dark / base / light, pattern layers, chipped wear)
BONE = {'t': [rgb('#c9b48a'), rgb('#efe2c0'), rgb('#fff6de')], 'stroke': (0.3, 2.2, 8.0), 'rough': 0.55,
        'L': [{'k': 'blot', 'sc': 3.0, 'thr': 0.66, 'w': 0.1, 'c': rgb('#b8c890'), 'c2': rgb('#98aa70'), 'zlt': 0.16}],
        'chip': (rgb('#2a2418'), 0.74)}
BONE_SIDE = {'t': [rgb('#10241a'), rgb('#1e3a2c'), rgb('#2e5040')], 'stroke': (0.0, 1.0, 6.0), 'rough': 0.6, 'chip': (rgb('#c8a24a'), 0.8)}
GOLD = {'t': [rgb('#9a7428'), rgb('#c8a24a'), rgb('#f0d282')], 'stroke': (0.0, 1.0, 3.0), 'rough': 0.35}
EMBER = {'t': [rgb('#b23c1e'), rgb('#dc5626'), rgb('#f08a44')], 'stroke': (0.5, 2.4, 7.0), 'rough': 0.5,
         'L': [{'k': 'stripes', 'ax': (0.62, 0, 0.78), 'sc': 7.0, 'thr': 0.07, 'w': 0.25, 'c': rgb('#5a1a10'), 'zgt': 0.35},
               {'k': 'below', 'thr': 0.1, 'w': 0.15, 'c': rgb('#3a5a2a'), 'c2': rgb('#4e7236')}],
         'chip': (rgb('#2a1408'), 0.75)}
EMBER_SIDE = {'t': [rgb('#24140c'), rgb('#3a2416'), rgb('#5a3a22')], 'stroke': (0.0, 1.0, 6.0), 'rough': 0.6}
CREAM = {'t': [rgb('#cdbf9a'), rgb('#efe4c4'), rgb('#fff8e6')], 'stroke': (0.0, 1.0, 3.0), 'rough': 0.45}


def letter(ch, size, mats, name):
    """one glyph of the real font, extruded and bevelled, standing up and facing -Y, its foot on Z 0, centred in X"""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.font = FONTOBJ
    cu.body = ch
    cu.size = size
    cu.extrude = 0.16 * size
    cu.bevel_depth = 0.035 * size
    cu.bevel_resolution = 1
    cu.align_x = 'CENTER'
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.scene.objects:
        o.select_set(o is ob)
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active
    me = ob.data
    # stand it up: the glyph plane XY -> XZ, the front toward -Y
    for v in me.vertices:
        x, y, z = v.co
        v.co = Vector((x, -z, y))
    me.update()
    zs = [v.co.z for v in me.vertices]
    xs = [v.co.x for v in me.vertices]
    cx, z0 = (min(xs) + max(xs)) / 2, min(zs)
    for v in me.vertices:
        v.co.x -= cx
        v.co.z -= z0
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:  # the face, its bevel rim, the extruded sides
        ny = p.normal.y
        p.material_index = 0 if ny < -0.92 else (1 if ny < -0.25 else 2)
    me.update()
    return ob, max(xs) - min(xs)


def main():
    global FONTOBJ
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    FONTOBJ = bpy.data.fonts.load(FONT)
    me = bpy.data.meshes.new('ground')
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60)
    bm.to_mesh(me)
    bm.free()
    g = bpy.data.objects.new('ground', me)
    sc.collection.objects.link(g)
    g.is_shadow_catcher = True
    rnd = random.Random(12)
    mats = {
        0: [S3.paint('bone', BONE), S3.paint('gold', GOLD), S3.paint('bone_side', BONE_SIDE)],
        1: [S3.paint('ember', EMBER), S3.paint('cream', CREAM), S3.paint('ember_side', EMBER_SIDE)],
    }
    lines = [('FEARSOME', 0.78, 0.05), ('CRITTERS', 1.0, 0.07)]
    obs = {}
    for li, (word, size, track) in enumerate(lines):
        row = []
        for i, ch in enumerate(word):
            ob, w = letter(ch, size, mats[li], f'L{li}_{i}')
            row.append((ob, w))
        tot = sum(w for _, w in row) + track * (len(row) - 1)
        x = -tot / 2
        for i, (ob, w) in enumerate(row):
            ob.location = (x + w / 2, rnd.uniform(-0.03, 0.03) + (0.18 if li == 0 else 0.0), 1000.0)
            ob.rotation_euler = (math.radians(rnd.uniform(-3, 3)), math.radians(rnd.uniform(-6, 6)), math.radians(rnd.uniform(-7, 7)))
            x += w + track
            obs[(li, i)] = ob
    bpy.context.view_layer.update()
    # the bottom line stands on the ground, the top line drops onto its tops
    for i in range(len(lines[1][0])):
        o = obs[(1, i)]
        o.location.z = 0.0
        bpy.context.view_layer.update()
        o.location.z = -min(q.z for q in S3.world_verts(o, 3000))
    bpy.context.view_layer.update()
    for i in range(len(lines[0][0])):
        S3.drop(obs[(0, i)])
    bpy.context.view_layer.update()
    # the toys: the Hodag sits on the top line's O, the Squonk sits on the A, the Teakettler pushes the last S
    toys = [('hodag', 'sit', (0, 4), 0.62, {'yaw': 14}), ('squonk', 'sit', (0, 2), 0.5, {'yaw': -12}),
            ('teakettler', 'push', (1, 7), 0.6, {'side': 'r', 'yaw': -30}), ('agropelter', 'push', (1, 0), 0.64, {'side': 'l', 'yaw': 30})]
    for k, (fid, role, at, h, ex) in enumerate(toys):
        p = os.path.join(BUILD, f'{fid}_full.glb')
        if not os.path.exists(p):
            print('no toy', fid)
            continue
        T = dict(glb=p, role=role, h=h, **ex)
        R = S3.toy(T, k)
        lo, hi = S3.bbox(R)
        hw, hd = (hi.x - lo.x) / 2, (hi.y - lo.y) / 2
        A_ = obs[at]
        alo, ahi = S3.bbox(A_)
        if role == 'sit':
            R.location = ((alo.x + ahi.x) / 2, (alo.y + ahi.y) / 2 + 0.03, 0)
            bpy.context.view_layer.update()
            S3.drop(R)
        else:
            mid = [q for q in S3.world_verts(A_, 3000) if abs(q.z - (alo.z + ahi.z) / 2) < (ahi.z - alo.z) * 0.3]
            ex_ = max(q.x for q in mid) if T['side'] == 'r' else min(q.x for q in mid)
            R.location = (ex_ + (hw * 0.85 if T['side'] == 'r' else -hw * 0.85), (alo.y + ahi.y) / 2 - 0.04, 0)
            bpy.context.view_layer.update()
            R.location.z = -min(q.z for q in S3.world_verts(R, 3000))
        bpy.context.view_layer.update()
    # the backdrop catcher, the lights (the toy key, a cool fill), the camera framed tight
    ys = [q.y for o in sc.objects if o.type == 'MESH' and o is not g for q in S3.world_verts(o, 300)]
    me = bpy.data.meshes.new('back')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60)
    bm.to_mesh(me)
    bm.free()
    bd = bpy.data.objects.new('back', me)
    sc.collection.objects.link(bd)
    bd.is_shadow_catcher = True
    g.visible_shadow = False
    bd.visible_shadow = False
    bd.rotation_euler = (math.radians(90), 0, 0)
    bd.location = (0, max(ys) + 0.1, 0)
    k = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN'))
    sc.collection.objects.link(k)
    k.data.energy = 4.4
    k.data.angle = math.radians(3)
    k.rotation_euler = S3.KEY.to_track_quat('Z', 'Y').to_euler()
    f = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    sc.collection.objects.link(f)
    f.data.energy = 0.8
    f.data.angle = math.radians(40)
    f.data.color = (0.8, 0.86, 1.0)
    f.rotation_euler = Vector((0.7, -0.5, 0.35)).normalized().to_track_quat('Z', 'Y').to_euler()
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.74, 0.78, 0.88, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.5
    allp = []
    for o in sc.objects:
        if o.type == 'MESH' and o not in (g, bd):
            allp += S3.world_verts(o, 600)
    lo = Vector([min(q[i] for q in allp) for i in range(3)])
    hi = Vector([max(q[i] for q in allp) for i in range(3)])
    ctr = (lo + hi) / 2
    e, a = math.radians(10), math.radians(-6)
    dist = 3.4 * max(hi.x - lo.x, hi.z - lo.z)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = ctr + Vector((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    Mi = cam.matrix_world.inverted()
    uv = [(c.x / -c.z, c.y / -c.z) for c in (Mi @ q for q in allp)]
    u0, u1 = min(t[0] for t in uv), max(t[0] for t in uv)
    v0, v1 = min(t[1] for t in uv), max(t[1] for t in uv)
    m = 0.03 * (u1 - u0)
    u0 -= m
    u1 += m
    v0 -= m
    v1 += m
    rw = 1600
    rh = max(8, round(rw * (v1 - v0) / (u1 - u0)))
    cd = cam.data
    cd.sensor_fit = 'HORIZONTAL'
    cd.sensor_width = 36.0
    cd.lens = 36.0 / (u1 - u0)
    big = max(u1 - u0, (u1 - u0) * rh / rw)
    cd.shift_x = ((u0 + u1) / 2) / big
    cd.shift_y = ((v0 + v1) / 2) / big
    r = sc.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = rw, rh
    r.resolution_percentage = 100
    r.film_transparent = True
    r.filter_size = 0.8
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.filepath = os.path.join(BUILD, 'title.png')
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.device = 'CPU'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    bpy.ops.render.render(write_still=True)
    print('title', r.filepath, rw, rh)


main()
