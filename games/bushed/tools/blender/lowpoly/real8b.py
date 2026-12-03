# Round 8b: the baked cryptids (cryptids/baked/<id>.glb, src/creatures/baked.ts) re-made from REAL animals: a
# detailed, photo-textured CC-BY model (credited in public/assets/models/creatures/cryptids/ATTRIBUTION.json and
# CREDITS.md) is decimated to the creature's budget, its photo colour and surface detail baked onto the low (colour +
# tangent-space normals), and it is fitted to the creature's EXISTING rig (same bone names and parents, so the
# procedural clips, IK and pose channels keep working):
#   1. control joints read off the source (side-view landmarks; x found on the mesh), every other joint (eyes, lids,
#      ears, mouth, fingers...) carried along by a thin-plate-spline warp of the old rig onto them;
#   2. heat weights; limbs listed in `repose` are posed onto the old rig's bone directions (a T-posed source's arms
#      hang as the rig expects) and that pose applied as the rest;
#   3. the pages: colour (optionally recoloured), sd (R: the eyes, for the game's wet-eye paint; G: roughness) and a
#      normal map; plus <id>_fur.png (R density, G length, B clump, A tip) for the new UVs.
#   blender -b --python real8b.py -- prep  <downloads dir> <work dir> <kind>...   # normalise, decimate, bake, views
#   blender -b --python real8b.py -- build <downloads dir> <work dir> <out dir> <kind>...
import bpy, bmesh, sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fauna'))
import common as C
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:]
STAGE = argv[0]
DL, WORK = argv[1], argv[2]
OUT = argv[3] if STAGE == 'build' else None
KINDS = argv[4:] if STAGE == 'build' else argv[3:]
BAKED = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'assets', 'models', 'creatures', 'cryptids', 'baked')
# the rig to fit: the original baked glb (OLDRIG: a folder holding a copy, once the baked dir has the new build)
OLDRIG = os.environ.get('OLDRIG', BAKED)

SPEC = {
    # uid: the source; fwd: its forward axis (after the glTF import); norm: the axis normalised to 1 ('y' length,
    # 'z' height); tris: the budget (the old bake's); tex: the atlas size
    'squonk': dict(uid='32e5227db2264d0a9f3a685497c40196', fwd='-y', norm='y', tris=10000, tex=1024),
    'bigfoot': dict(uid='24b5305fd671484d90d0f0c7f051ea17', fwd='+x', norm='z', tris=12000, tex=1024, boost=(lambda c: c[2] > 0.79 and abs(c[0]) < 0.13, 2.2)),
    'wasset': dict(uid='1d939ebad06448e0963896638b7f53ec', fwd='-x', norm='y', tris=9000, tex=1024),
}


def src(uid):
    return os.path.join(DL, uid, f'sketchfab_{uid}', 'scene.gltf')


def mesh_points(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


# ================================================================================================ prep
def bake_img(name, T):
    img = bpy.data.images.new(name, T, T)
    return img


def prep(kind):
    S = SPEC[kind]
    C.reset()
    _, meshes, _ = C.load(src(S['uid']))
    for o in meshes:
        o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o, do_unlink=True)
    o = C.join(meshes, kind)
    o.shape_key_clear() if o.data.shape_keys else None
    bm = bmesh.new(); bm.from_mesh(o.data)
    P = np.array([v.co[:] for v in bm.verts]); ext = np.ptp(P, axis=0).max()
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=ext * 2e-5)
    bm.to_mesh(o.data); bm.free()
    rot = {'+x': Matrix.Rotation(-math.pi / 2, 4, 'Z'), '-y': Matrix.Identity(4), '+y': Matrix.Rotation(math.pi, 4, 'Z'), '-x': Matrix.Rotation(math.pi / 2, 4, 'Z'),
           '+z': Matrix.Rotation(math.pi / 2, 4, 'X'), '-z': Matrix.Rotation(-math.pi / 2, 4, 'X')}[S['fwd']]
    o.data.transform(rot)
    P = mesh_points(o); lo, hi = P.min(0), P.max(0)
    ax = 'xyz'.index(S['norm'])
    s = 1.0 / (hi[ax] - lo[ax])
    o.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
    o.data.calc_loop_triangles(); n0 = len(o.data.loop_triangles)
    hi_o = o
    o = hi_o.copy(); o.data = hi_o.data.copy(); bpy.context.scene.collection.objects.link(o)
    C.decimate(o, min(1.0, S['tris'] / n0))
    o.data.calc_loop_triangles()
    print(kind, 'tris', n0, '->', len(o.data.loop_triangles))
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    while len(o.data.uv_layers) > 1:
        o.data.uv_layers.remove(o.data.uv_layers[-1])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    if S.get('boost'):
        # the face gets more texels: its islands scaled up, then everything re-packed (relative sizes kept)
        pred, k = S['boost']
        uvl = o.data.uv_layers.active.data
        n = 0
        for p in o.data.polygons:
            if pred(tuple(p.center)):
                n += 1
                for li in p.loop_indices:
                    uvl[li].uv = (uvl[li].uv[0] * k, uvl[li].uv[1] * k)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.003)
        bpy.ops.object.mode_set(mode='OBJECT')
        print(kind, 'boosted', n, 'faces x', k)
    T = S['tex']
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
    m = bpy.data.materials.new(kind + '_bake'); m.use_nodes = True
    nt = m.node_tree
    o.data.materials.clear(); o.data.materials.append(m)
    span = float(np.ptp(mesh_points(o), axis=0).max())
    for pas, size in (('col', T * 2), ('nrm', T)):
        img = bake_img(f'{kind}_{pas}', size)
        if pas == 'nrm':
            img.colorspace_settings.name = 'Non-Color'
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
        bpy.ops.object.select_all(action='DESELECT')
        hi_o.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
        kw = dict(use_selected_to_active=True, cage_extrusion=0.015 * span, max_ray_distance=0.05 * span, margin=12)
        if pas == 'col':
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, **kw)
            # rays that missed leave black specks: fill them from their neighbours
            a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(size, size, 4)
            miss = a[..., :3].max(-1) < 0.012
            print(kind, 'black texels filled', int(miss.sum()))
            a = C.dilate(a, ~miss, it=6)
            img.pixels.foreach_set(a.ravel())
            img.scale(T, T)
            nt.links.new(tn.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
        else:
            bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', **kw)
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(tn.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
        img.filepath_raw = os.path.join(WORK, f'{kind}_{pas}.png'); img.file_format = 'PNG'; img.save()
    bpy.data.objects.remove(hi_o, do_unlink=True)
    o.name = kind
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, f'{kind}_prep.blend'))
    look(o, os.path.join(WORK, f'{kind}_look'))


def look(o, out, views=('side', 'top', 'front')):
    """ortho views with a 0.05 grid (red every 0.25, green at 0): side from +x (head left), top, front from -y"""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 6; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 1
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.3
    sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
    sc.render.resolution_x = sc.render.resolution_y = 600
    P = mesh_points(o)
    lo, hi = Vector(P.min(0)), Vector(P.max(0))
    c = (lo + hi) / 2; ext = max(hi - lo) * 1.15

    def emat(nm, col):
        m = bpy.data.materials.new(nm); m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = col
        b.inputs['Emission Color'].default_value = col; b.inputs['Emission Strength'].default_value = 1
        return m
    mats = [emat('g0', (1, 0.3, 1, 1)), emat('g1', (1, 0, 0, 1)), emat('g2', (0, 0.8, 0, 1))]

    def rod(p, d, L, k):
        bpy.ops.mesh.primitive_cube_add(size=1, location=p)
        r = bpy.context.object; r.scale = tuple(L if d == i else ext * (0.0012 if k == 0 else 0.0025) for i in range(3)); r.data.materials.append(mats[k])
    kind = lambda v: 2 if abs(v) < 1e-6 else (1 if abs(v / 0.25 - round(v / 0.25)) < 1e-6 else 0)
    for v in np.arange(-1, 1.001, 0.05):
        v = round(v, 3)
        if lo.y - 0.05 < v < hi.y + 0.05:
            rod((hi.x + ext * 0.05, v, c.z), 2, ext, kind(v)); rod((c.x, v, hi.z + ext * 0.05), 0, ext, kind(v))
        if lo.z - 0.05 < v < hi.z + 0.05:
            rod((hi.x + ext * 0.05, c.y, v), 1, ext, kind(v)); rod((c.x, lo.y - ext * 0.05, v), 0, ext, kind(v))
        if lo.x - 0.05 < v < hi.x + 0.05:
            rod((v, c.y, hi.z + ext * 0.05), 1, ext, kind(v)); rod((v, lo.y - ext * 0.05, c.z), 2, ext, kind(v))
    cams = {'side': ((hi.x + ext, c.y, c.z), (math.radians(90), 0, math.radians(90))),
            'top': ((c.x, c.y, hi.z + ext), (0, 0, 0)),
            'front': ((c.x, lo.y - ext, c.z), (math.radians(90), 0, 0))}
    for n in views:
        loc, rot = cams[n]
        cd = bpy.data.cameras.new(n); cd.type = 'ORTHO'; cd.ortho_scale = ext; cd.clip_end = ext * 10
        co = bpy.data.objects.new(n, cd); sc.collection.objects.link(co); co.location = loc; co.rotation_euler = rot
        sc.camera = co; sc.render.filepath = f'{out}_{n}.png'; bpy.ops.render.render(write_still=True)


if STAGE == 'prep':
    os.makedirs(WORK, exist_ok=True)
    for k in KINDS:
        prep(k)


# ================================================================================================ build
# LM: control joints in prep units (model facing -y, ground 0), (y, z); x is found on the mesh: the midline for a
# centre bone, the median of that side's surface for an L bone (its R twin mirrored). `eyes`: the left eye's (y, z);
# `eye_r`: the eye's radius (prep units). `ref`: the bone pair whose distance sets the scale into the old rig's frame.
# `repose`: (bone, chain child) pairs posed onto the old rig's directions. `nodeform`: bones left without weights.
LM = {
    # a chimpanzee in T-pose (height 1): Bigfoot's long-haired ape
    'bigfoot': dict(ref=('head', 'footL'), height=2.7, eyes=(0.027, -0.126, 0.904), eye_r=0.0055, nodeform=('eye', 'lid', 'brow', 'lip', 'jaw'),
                    fur=lambda lum: np.clip((0.25 - lum) / 0.07, 0, 1), fur_len=0.26, fur_dens=0.65, rough=0.8, eye_dir='-y',
                    bones={'hips': (0.06, 0.44), 'spine': (0.055, 0.56), 'chest': (0.045, 0.66), 'neck': (0.0, 0.77), 'head': (-0.03, 0.84),
                           'eyeL': (0.027, -0.126, 0.904),
                           'claL': (0.04, -0.02, 0.78), 'armL': (0.164, -0.035, 0.775), 'elbL': (0.38, -0.035, 0.76), 'handL': (0.60, -0.035, 0.74), 'fingL': (0.66, -0.035, 0.735),
                           'fing2L': (0.70, -0.035, 0.733), 'thumbL': (0.623, -0.055, 0.725),
                           'thighL': (0.08, 0.06, 0.43), 'shinL': (0.09, 0.066, 0.21), 'footL': (0.10, 0.08, 0.055), 'toesL': (0.10, -0.06, 0.012)}),
    # a stoat (length 1, tail included), recoloured to its winter ermine coat
    'wasset': dict(ref=('chest', 'hips'), eyes=(0.029, -0.427, 0.31), eye_r=0.013,
                   face=dict(nose_x=0.012, nose_r=0.011, pad_r=0.03, bare=0.011, thin=0.035, head=0.13, nose_col=(0.17, 0.10, 0.10)), nodeform=('eye', 'jaw'), recolor=None, fur=True, fur_len=0.24, fur_dens=0.7, rough=0.85, eye_dir='x',
                   bones={'root': (-0.015, 0.23), 'back': (0.08, 0.22), 'hips': (0.157, 0.17), 'tail1': (0.25, 0.095), 'tail2': (0.35, 0.125), 'tail3': (0.435, 0.15),
                          'chest': (-0.16, 0.20), 'neck': (-0.236, 0.26), 'neck2': (-0.28, 0.28), 'head': (-0.34, 0.30), 'jaw': (-0.455, 0.27),
                          'eyeL': (0.029, -0.427, 0.31), 'earL': (0.054, -0.35, 0.335),
                          'fuL': (-0.15, 0.21), 'flL': (-0.18, 0.115), 'ffL': (-0.245, 0.02), 'huL': (0.147, 0.17), 'hlL': (0.19, 0.06), 'hfL': (0.15, 0.015)}),
}
REPOSE = {
    'bigfoot': [(a + sd, b + sd) for sd in 'LR' for a, b in (('cla', 'arm'), ('arm', 'elb'), ('elb', 'hand'), ('hand', 'fing'), ('fing', 'fing2'),
                                                            ('thigh', 'shin'), ('shin', 'foot'), ('foot', 'toes'))],
}


def tps(P0, P1):
    """a thin-plate spline (phi = r) taking the points P0 onto P1; returns the warp of any (m, 3) points"""
    n = len(P0)
    K = np.linalg.norm(P0[:, None] - P0[None], axis=2)
    Pm = np.hstack([np.ones((n, 1)), P0])
    A = np.zeros((n + 4, n + 4)); A[:n, :n] = K + 1e-7 * np.eye(n); A[:n, n:] = Pm; A[n:, :n] = Pm.T
    B = np.zeros((n + 4, 3)); B[:n] = P1
    W = np.linalg.lstsq(A, B, rcond=None)[0]
    return lambda Q: np.linalg.norm(Q[:, None] - P0[None], axis=2) @ W[:n] + np.hstack([np.ones((len(Q), 1)), Q]) @ W[n:]


def side(name):
    return 1 if name.endswith('L') else (-1 if name.endswith('R') else 0)


def build(kind):
    S, L = SPEC[kind], LM[kind]
    C.reset()
    old_arm, old_meshes, _ = C.load(os.path.join(OLDRIG, kind + '.glb'))
    W = old_arm.matrix_world
    ORDER = [b.name for b in old_arm.data.bones]
    J0 = {b.name: np.array(W @ b.head_local) for b in old_arm.data.bones}
    T0 = {b.name: np.array(W @ b.tail_local) for b in old_arm.data.bones}
    PAR = {b.name: (b.parent.name if b.parent else None) for b in old_arm.data.bones}
    for x in old_meshes:
        bpy.data.objects.remove(x, do_unlink=True)
    bpy.data.objects.remove(old_arm, do_unlink=True)
    with bpy.data.libraries.load(os.path.join(WORK, f'{kind}_prep.blend')) as (src_, dst):
        dst.objects = [kind]
    o = dst.objects[0]; bpy.context.scene.collection.objects.link(o)
    o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    P = mesh_points(o)
    r = 0.025

    def near(y, z, rr=r):
        d = np.hypot(P[:, 1] - y, P[:, 2] - z)
        return P[d < rr]

    def xmid(y, z):
        q = near(y, z)
        if len(q) < 3:
            q = near(y, z, r * 2.5)
        return float((q[:, 0].min() + q[:, 0].max()) / 2) if len(q) else 0.0

    def at(name, yz):
        if len(yz) == 3:   # an explicit x (the left side's)
            return np.array(yz, float)
        y, z = yz; sg = side(name)
        xc = xmid(y, z)
        if not sg or name in L.get('centre', ()):
            return np.array([0.0, y, z])     # the prep is centred: a centre bone sits on x = 0
        q = near(y, z)
        if len(q) < 3:
            q = near(y, z, r * 2.5)
        qs = q[(q[:, 0] - xc) * sg > 0]
        return np.array([float(np.median(qs[:, 0])) if len(qs) else xc + sg * 0.03, y, z])

    ctrl = {}
    for b, yz in L['bones'].items():
        ctrl[b] = at(b, yz)
        tw = b[:-1] + ('R' if b.endswith('L') else 'L') if side(b) else None
        if tw and tw in J0 and tw not in L['bones']:
            p = ctrl[b].copy(); p[0] = -p[0]; ctrl[tw] = p
    eye = at('eyeL', L['eyes'])
    # onto the surface: the nearest vertex in front of the guess (eyes are read off a side view, a little deep)
    if L.get('eye_auto', True):
        # the scan's own eye: the darkest texel-sampled vertex within 3 cm-ish of the guess
        img = C.base_image(o.material_slots[0].material); Wd, Hd = img.size
        px = np.empty(Wd * Hd * 4, np.float32); img.pixels.foreach_get(px); lumi = px.reshape(Hd, Wd, 4)[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
        uvl = o.data.uv_layers.active.data
        near_v = np.where((np.linalg.norm(P - eye, axis=1) < L.get('eye_search', 0.03)) & (P[:, 0] > 0))[0]
        acc = {int(v): [] for v in near_v}
        for lp in o.data.loops:
            if lp.vertex_index in acc:
                u, v = uvl[lp.index].uv
                acc[lp.vertex_index].append(lumi[min(Hd - 1, max(0, int(v * Hd))), min(Wd - 1, max(0, int(u * Wd)))])
        if acc:
            best = min(acc, key=lambda v: float(np.mean(acc[v])) if acc[v] else 9)
            print(kind, 'eye by colour: vertex', best, 'lum', round(float(np.mean(acc[best])), 3), 'of', len(acc))
            eye = P[best].astype(float)
    elif L.get('eye_dir') == 'x':
        cand = P[(P[:, 0] > 0) & (np.abs(P[:, 1] - eye[1]) < 0.015) & (np.abs(P[:, 2] - eye[2]) < 0.015)]
        eye = cand[np.argmax(cand[:, 0])].astype(float) if len(cand) else eye
    else:
        cand = P[(P[:, 0] > 0) & (P[:, 1] < eye[1] + 0.01)]
        eye = cand[np.argmin(np.linalg.norm(cand - eye, axis=1))].astype(float)
    print(kind, 'eye on the surface at', eye.round(3))
    # into the old rig's frame: uniform scale by the reference pair, the midline on x = 0, the old y position kept
    if L.get('reshape'):
        Pm = mesh_points(o); Pm = L['reshape'](Pm.astype(np.float64)).astype(np.float32)
        o.data.vertices.foreach_set('co', Pm.ravel()); o.data.update()
        for n in list(ctrl):
            ctrl[n] = L['reshape'](ctrl[n][None].astype(np.float64))[0]
        eye = L['reshape'](eye[None].astype(np.float64))[0]
    a, b = L['ref']
    s = float(np.linalg.norm(J0[a] - J0[b]) / np.linalg.norm(ctrl[a] - ctrl[b]))
    if L.get('height'):   # a set standing height instead (metres)
        Pz = mesh_points(o)[:, 2]; s = float(L['height'] / (Pz.max() - Pz.min()))
    names = [n for n in ctrl if n in J0]
    C1 = np.array([ctrl[n] for n in names]) * s; C0 = np.array([J0[n] for n in names])
    t = np.array([0.0, float((C0[:, 1] - C1[:, 1]).mean()), 0.0])
    C1 += t
    o.data.transform(Matrix.Translation(Vector(t)) @ Matrix.Scale(s, 4))
    eye = eye * s + t
    print(kind, 'scale', round(s, 3), 'shift', t.round(3), 'controls', names)
    warp = tps(C0, C1)
    allb = list(J0)
    H1 = dict(zip(allb, warp(np.array([J0[n] for n in allb]))))
    TT1 = dict(zip(allb, warp(np.array([T0[n] for n in allb]))))
    for n in names:
        H1[n] = C1[names.index(n)]
    # symmetric: an R bone is its L twin mirrored, a centre bone sits on the midline
    for n in allb:
        if side(n) < 0 and n[:-1] + 'L' in H1:
            H1[n] = H1[n[:-1] + 'L'] * np.array([-1, 1, 1]); TT1[n] = TT1[n[:-1] + 'L'] * np.array([-1, 1, 1])
        elif side(n) == 0:
            H1[n] = H1[n] * np.array([0, 1, 1]); TT1[n] = TT1[n] * np.array([0, 1, 1])
    if 'eyeL' in H1:
        H1['eyeL'] = eye.copy(); e2 = eye.copy(); e2[0] = -e2[0]; H1['eyeR'] = e2
    # the armature
    ad = bpy.data.armatures.new(kind + '_rig'); ao = bpy.data.objects.new(kind + '_rig', ad)
    bpy.context.scene.collection.objects.link(ao)
    bpy.ops.object.select_all(action='DESELECT'); ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    nodef = set(L.get('nodeform', ()))
    for n in ORDER:
        eb = ad.edit_bones.new(n)
        h = Vector(H1[n]); tl = Vector(TT1[n])
        d = tl - h
        if d.length < 1e-4:
            d = Vector(T0[n] - J0[n]) * s if np.linalg.norm(T0[n] - J0[n]) > 1e-5 else Vector((0, 0, 0.02 * s))
        eb.head = h; eb.tail = h + d
    for n in ORDER:
        if PAR[n]:
            ad.edit_bones[n].parent = ad.edit_bones[PAR[n]]
    bpy.ops.object.mode_set(mode='OBJECT')
    for bn in ad.bones:
        bn.use_deform = not any(bn.name.startswith(p) for p in nodef)
    # bind (heat), the nearest deforming bone for any vertex heat missed
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    defb = [b.name for b in ad.bones if b.use_deform]
    gi = {g.index for g in o.vertex_groups if g.name in defb}
    miss = [v.index for v in o.data.vertices if not any(g.group in gi and g.weight > 1e-4 for g in v.groups)]
    print(kind, 'unweighted after heat', len(miss), 'of', len(o.data.vertices))
    if miss:
        # smooth distance weights: the nearest three deforming bone segments, 1/d^4 (all vertices when heat failed
        # on most of the mesh, else only the ones it missed)
        allv = len(miss) > 0.2 * len(o.data.vertices)
        vs = list(range(len(o.data.vertices))) if allv else miss
        if allv:
            for g in list(o.vertex_groups):
                o.vertex_groups.remove(g)
        Pv = mesh_points(o)[vs]
        Hs = np.array([ad.bones[b].head_local for b in defb]); Ts = np.array([ad.bones[b].tail_local for b in defb])
        dv = Ts - Hs; L2 = np.maximum((dv ** 2).sum(1), 1e-9)
        tt = np.clip(((Pv[:, None] - Hs[None]) * dv[None]).sum(2) / L2[None], 0, 1)
        D = np.linalg.norm(Pv[:, None] - (Hs[None] + tt[..., None] * dv[None]), axis=2) + 1e-4
        idx = np.argsort(D, axis=1)[:, :3]
        w = 1.0 / np.take_along_axis(D, idx, 1) ** 4; w /= w.sum(1, keepdims=True)
        groups = {b: (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)) for b in defb}
        for row, vi in enumerate(vs):
            for c in range(3):
                if w[row, c] > 0.02:
                    groups[defb[idx[row, c]]].add([vi], float(w[row, c]), 'REPLACE')
        print(kind, 'distance weights on', len(vs), 'vertices')
    # repose the listed limbs onto the old rig's directions, apply as the rest
    if REPOSE.get(kind):
        bpy.ops.object.select_all(action='DESELECT'); ao.select_set(True); bpy.context.view_layer.objects.active = ao
        bpy.ops.object.mode_set(mode='POSE')
        for bn, ch in REPOSE[kind]:
            bpy.context.view_layer.update()
            pb, pc = ao.pose.bones[bn], ao.pose.bones[ch]
            h, c = pb.head.copy(), pc.head.copy()
            d0 = Vector(J0[ch] - J0[bn])
            if (c - h).length < 1e-6 or d0.length < 1e-6:
                continue
            Rm = (c - h).rotation_difference(d0).to_matrix().to_4x4()
            pb.matrix = Matrix.Translation(h) @ Rm @ Matrix.Translation(-h) @ pb.matrix
        bpy.context.view_layer.update()
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        mod = next(m for m in o.modifiers if m.type == 'ARMATURE')
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.select_all(action='DESELECT'); ao.select_set(True); bpy.context.view_layer.objects.active = ao
        bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
        m = o.modifiers.new('Armature', 'ARMATURE'); m.object = ao
    # re-ground
    dz = -float(mesh_points(o)[:, 2].min())
    o.data.transform(Matrix.Translation((0, 0, dz)))
    bpy.ops.object.select_all(action='DESELECT'); ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    for eb in ad.edit_bones:
        eb.head.z += dz; eb.tail.z += dz
    bpy.ops.object.mode_set(mode='OBJECT')
    eye[2] += dz
    print(kind, 're-ground', round(dz, 4))
    return ao, o, eye, s


def pages(kind, ao, o, eye, s):
    S, L = SPEC[kind], LM[kind]
    T = S['tex']
    mn = o.material_slots[0].material.name
    # the eyes: faces round each eye
    er = L['eye_r'] * s
    E = [Vector(eye), Vector((-eye[0], eye[1], eye[2]))]
    Pw = mesh_points(o)
    near_eye = set(np.where(np.min([np.linalg.norm(Pw - np.array(e), axis=1) for e in E], axis=0) < er)[0].tolist())
    efaces = [p.index for p in o.data.polygons if any(v in near_eye for v in p.vertices)]
    print(kind, 'eye faces', len(efaces))
    rc = L.get('recolor')
    fur = {}
    # the face (`face`: radii in prep units): a wet dark nose on the snout tip, whisker pads, and the fur kept off the
    # eyes and muzzle (thin round them, short on the head) so the close-up reads as a face, not a ball of fluff
    F = L.get('face')
    rings = []
    if F:
        Pc = np.array([o.matrix_world @ p.center for p in o.data.polygons])
        mid = np.abs(Pw[:, 0]) < F['nose_x'] * s
        nose = Pw[mid][np.argmin(Pw[mid][:, 1])]
        dn = np.linalg.norm(Pc - nose, axis=1)
        de = np.min([np.linalg.norm(Pc - np.array(e), axis=1) for e in E], axis=0)
        dd = np.minimum(dn, de)
        nf = np.where(dn < F['nose_r'] * s)[0].tolist()
        wp = np.where((dn >= F['nose_r'] * s) & (dn < F['pad_r'] * s) & (np.abs(Pc[:, 0]) > F['nose_r'] * 0.6 * s))[0].tolist()
        rings = [(np.where(dd < F['bare'] * s)[0].tolist(), 0.0, 0.3), (np.where((dd >= F['bare'] * s) & (dd < F['thin'] * s))[0].tolist(), 0.6, 0.45),
                 (np.where((dd >= F['thin'] * s) & (dn < F['head'] * s))[0].tolist(), 0.8, 0.6)]
        print(kind, 'nose at', nose.round(3), 'nose faces', len(nf), 'pad faces', len(wp))

    def post(col, sd, nrm):
        lum0 = col[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
        skin = rc(o, col, T) if rc else None
        em = C.raster_faces(o, efaces, T, T)
        sd[..., 0][em] = 1.0
        col[..., :3][em] = np.minimum(col[..., :3][em] * 0.4, 0.06)
        sd[..., 1][em] = 0.2
        if F:
            nm = C.raster_faces(o, nf, T, T); pm = C.raster_faces(o, wp, T, T)
            l0 = lum0[nm][..., None]
            col[..., :3][nm] = np.array(F['nose_col'], np.float32) * np.clip(l0 / max(1e-3, float(l0.mean())), 0.7, 1.3)
            sd[..., 1][nm] = 0.25
            col[..., :3][pm] *= 0.8
            if rings:
                bm = C.raster_faces(o, rings[0][0], T, T) & ~em & ~nm; col[..., :3][bm] *= 0.82
        f = np.zeros((T, T, 4), np.float32)
        if L.get('fur'):
            dens = L['fur'](lum0) if callable(L['fur']) else np.ones_like(lum0)
            if skin is not None:
                dens = dens * (1 - skin)
            f[..., 0] = dens * L.get('fur_dens', 0.8); f[..., 1] = L.get('fur_len', 0.35); f[..., 2] = 0.75; f[..., 3] = 0.5
            for faces, kd, kl in rings:
                m_ = C.raster_faces(o, faces, T, T); f[..., 0][m_] *= kd; f[..., 1][m_] *= kl
            f[..., 0][em] = 0
        fur['a'] = f

    mat = C.atlas([o], {mn: (0, 0, T, T)}, (T, T), os.path.join(WORK, '_tex'), kind, rough={mn: L.get('rough', 0.85)}, normals=True, post=post)
    tris = C.finish_mesh(o, mat, 1.0)
    C.limit_weights(o)
    return tris, fur['a']


def recolor_winter(o, col, T):
    """the snow wasset: a stoat in its winter coat (ermine). White where the summer coat was white (throat, belly),
    a warm cream where it was brown (back, flanks, crown), cool grey in the creases; the photographed strands kept as
    detail (the luminance over its blur); the dark eyes and lip line kept dark; the black tail tip"""
    lum = col[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    ref = max(1e-3, float(np.percentile(lum[lum > 0.02], 60)))
    k = np.clip(lum / ref, 0.2, 1.6)
    r = 6; c = np.cumsum(np.cumsum(np.pad(lum, r, mode='edge'), 0), 1); c = np.pad(c, ((1, 0), (1, 0)))
    n = 2 * r + 1; bl = (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)
    det = np.clip(lum / np.maximum(bl, 1e-3), 0.55, 1.45)[..., None]
    white = np.array([0.93, 0.925, 0.90], np.float32); cream = np.array([0.80, 0.75, 0.62], np.float32)
    grey = np.array([0.50, 0.52, 0.55], np.float32)
    kb = ss(0.25, 0.6, np.clip(bl / ref, 0, 2))[..., None]          # creases and shadowed fur: grey
    kw = ss(0.9, 1.25, np.clip(bl / ref, 0, 2))[..., None]          # the white parts of the summer coat
    coat = grey * (1 - kb) + (cream * (1 - kw) + white * kw) * kb
    coat = coat * det ** 0.9
    dark = 1 - ss(0.07, 0.16, lum)                       # the scan's own dark eyes, nose and lip line
    col[..., :3] = np.clip(coat * (1 - dark[..., None]) + np.array([0.05, 0.045, 0.045], np.float32) * dark[..., None], 0, 1)
    P = np.array([o.matrix_world @ p.center for p in o.data.polygons])
    ymax = P[:, 1].max(); tail = [i for i, p in enumerate(P) if p[1] > ymax - 0.11 * (ymax - P[:, 1].min())]
    tm = C.raster_faces(o, tail, T, T)
    col[..., :3][tm] = np.array([0.06, 0.055, 0.05], np.float32) * (0.7 + 0.5 * k[tm][..., None])


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def bigfoot_shape(P):
    """the chimpanzee made a Bigfoot (prep units, height 1): upright (the torso tilted back over the hips, the head
    carried over the shoulders), the pot belly drawn in, shoulders and chest 30% broader, a crest on the crown, the
    muzzle pushed back to a flatter face under a heavier brow, the ears shrunk into the hair, legs 1.3x longer"""
    P = P.copy(); x, y, z = P[:, 0], P[:, 1], P[:, 2]
    # ears (before anything moves): shrunk toward their base
    for sx in (1, -1):
        c = np.array([0.075 * sx, -0.03, 0.895])
        d = np.linalg.norm(P - c, axis=1); w = (1 - ss(0.025, 0.06, d)) * (x * sx > 0.066)
        P[:] = P + (c - P) * (0.7 * w)[:, None]
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    # the muzzle back, the brow forward and down, a crest on the crown
    wf = ss(0.79, 0.815, z) * (1 - ss(0.875, 0.895, z)) * (1 - ss(0.06, 0.09, np.abs(x)))
    y[:] = np.where(y < -0.135, y + (-0.135 - y) * 0.7 * wf, y)
    wb = ss(0.895, 0.91, z) * (1 - ss(0.935, 0.95, z)) * (1 - ss(0.065, 0.09, np.abs(x))) * ss(-0.10, -0.13, y)
    y -= 0.022 * wb; z -= 0.008 * wb
    wc = ss(0.91, 0.99, z) * (1 - ss(0.025, 0.07, np.abs(x))) * ss(-0.12, -0.08, y) * (1 - ss(0.03, 0.08, y))
    z += 0.03 * wc
    # the pot belly drawn in
    wbel = ss(0.44, 0.50, z) * (1 - ss(0.62, 0.68, z)) * (1 - ss(0.10, 0.14, np.abs(x)))
    y[:] = np.where(y < -0.05, y + (-0.05 - y) * 0.5 * wbel, y)
    # broader shoulders and chest (the T-posed arms ride out with them)
    wt = ss(0.48, 0.62, z) * (1 - ss(0.82, 0.88, z))
    x += np.sign(x) * np.minimum(np.abs(x), 0.14) * 0.30 * wt
    # upright: the torso rotated back about the hips (more toward the shoulders); above the neck a plain shift that
    # carries the head (level, so the face still looks ahead) back over the shoulders
    yp, zp = 0.07, 0.44
    def tilt(yy, zz):
        a = 0.18 * ss(0.44, 0.66, zz); dy, dz = yy - yp, zz - zp
        return yp + dy * np.cos(a) + dz * np.sin(a), zp - dy * np.sin(a) + dz * np.cos(a)
    ty, tz = tilt(y, z)
    ny, nz = tilt(np.array([0.0]), np.array([0.77]))
    hy, hz = y + (ny[0] - 0.0) + 0.02, z + (nz[0] - 0.77)
    h = ss(0.76, 0.82, z)
    y[:], z[:] = ty * (1 - h) + hy * h, tz * (1 - h) + hz * h
    # longer legs: z' = integral of the local stretch (1.3 below the hips, 1 above)
    g = np.linspace(-0.01, 1.3, 2621); k = 1 + 0.3 * (1 - ss(0.40, 0.48, g))
    G = np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(g))]) + g[0]
    z[:] = np.interp(z, g, G)
    return P


def bigfoot_skin(o, col, T):
    """the chimp's pink face, hands and feet to a dark grey-brown hide (the photographed detail kept)"""
    lum = col[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    red = col[..., 0] - col[..., 2]
    m = ss(0.17, 0.27, lum) * ss(0.02, 0.08, red)
    hide = np.array([0.20, 0.175, 0.155], np.float32)
    det = np.clip(lum / 0.32, 0.45, 1.35)[..., None]
    col[..., :3] = col[..., :3] * (1 - m[..., None]) + hide * det * m[..., None]
    return m


LM['wasset']['recolor'] = recolor_winter
LM['bigfoot']['reshape'] = bigfoot_shape
LM['bigfoot']['recolor'] = bigfoot_skin

if STAGE == 'build':
    for k in KINDS:
        ao, o, eye, s = build(k)
        tris, fur = pages(k, ao, o, eye, s)
        ao.animation_data_create()
        lo, hi = C.bbox([o])
        print(k, 'tris', tris, 'bbox', tuple(round(x, 3) for x in lo), tuple(round(x, 3) for x in hi))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, f'{k}_built.blend'))
        C.export(ao, o, os.path.join(OUT, f'{k}.glb'), [])
        if LM[k].get('fur'):
            C.save_png(fur, os.path.join(OUT, f'{k}_fur.png'), k + '_fur')
        C.write_meta(os.path.join(WORK, f'{k}.json'), {'tris': tris, 'bones': len(ao.data.bones), 'bbox': [list(lo), list(hi)], 'scale': s})
