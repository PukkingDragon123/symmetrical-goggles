# Round 8: real-anatomy small mammals for the Beasts (fox, raccoon, beaver, chipmunk). Each is a detailed, textured,
# static CC-BY Sketchfab model (credited in public/assets/models/creatures/<kind>/ATTRIBUTION.json), decimated to the v3
# budget and fitted to the EXISTING game rig of the variant it replaces (fox: the dog rig of fox/fox_base.glb; raccoon and
# beaver: the bear rig of bear/bear_small.glb; chipmunk: the squirrel rig of squirrel/squirrel_low.glb), so every clip
# and every Beasts behaviour keeps working:
#   1. a fitting armature with the base rig's bone names, its joints on the model's own landmarks (legs found by
#      slicing the mesh, the spine/head/tail from a few hand-read side-view points), bound with heat weights;
#   2. each bone posed to the base rig's rest orientation (straightens the model into the base rig's stance), the pose
#      applied to the mesh and made the rest pose: the base rig's clips (bone-local rotations) then play unchanged on
#      the new proportions;
#   3. the clips' natural ground speeds re-measured from the new legs (foot plant speed), printed as NAT for beasts.ts.
#   blender -b --python real8.py -- prep  <downloads dir> <work dir> [kinds]        # normalise, decimate, side views
#   blender -b --python real8.py -- build <downloads dir> <work dir> <out dir> [kinds]
import bpy, bmesh, sys, os, math, json
sys.path.insert(0, os.path.dirname(__file__))
import common as C
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:]
STAGE = argv[0]
DL, WORK = argv[1], argv[2]
OUT = argv[3] if STAGE == 'build' else None
KINDS = argv[4:] if STAGE == 'build' else argv[3:]
BASEDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'assets', 'models', 'creatures')

SPEC = {
    # fwd: the source's forward axis; tris: the v3 budget; size: the model's bbox length (nose to tail, as posed) in the
    # base rig's frame = metres / the variant's in-game scale k (beasts.ts SIZE)
    'fox': dict(uid='3278bddb17024f3287aa374cc1e9f6f6', fwd='+x', tris=3000, base='fox/fox_base.glb'),
    'raccoon': dict(uid='9adf6992732941c3bd1b2c591211749c', fwd='-y', tris=3000, base='bear/bear_small.glb'),
    'beaver': dict(uid='f8c13f8d81cf42789a9172b1f09c68ad', fwd='+x', tris=2800, base='bear/bear_small.glb'),
    'chipmunk': dict(uid='209cfae5e4c647df8fca2691647229ff', fwd='+x', tris=1800, base='squirrel/squirrel_low.glb'),
}


def src(uid):
    return os.path.join(DL, uid, f'sketchfab_{uid}', 'scene.gltf')


def mesh_points(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


# ================================================================================================ prep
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
    rot = {'+x': Matrix.Rotation(-math.pi / 2, 4, 'Z'), '-y': Matrix.Identity(4), '+y': Matrix.Rotation(math.pi, 4, 'Z'), '-x': Matrix.Rotation(math.pi / 2, 4, 'Z')}[S['fwd']]
    o.data.transform(rot)
    P = mesh_points(o); lo, hi = P.min(0), P.max(0)
    s = 1.0 / (hi[1] - lo[1])
    o.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
    o.data.calc_loop_triangles(); n0 = len(o.data.loop_triangles)
    hi = o
    o = hi.copy(); o.data = hi.data.copy(); bpy.context.scene.collection.objects.link(o)
    C.decimate(o, min(1.0, S['tris'] / n0))
    o.data.calc_loop_triangles()
    print(kind, 'tris', n0, '->', len(o.data.loop_triangles))
    # a clean texture: the decimated mesh's UVs smear across the source's seams, so unwrap it afresh and bake the
    # source's colour onto it (selected to active)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    while len(o.data.uv_layers) > 1:
        o.data.uv_layers.remove(o.data.uv_layers[-1])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    T = 1024 if S['tris'] > 2000 else 512
    img = bpy.data.images.new(kind + '_bake', T * 2, T * 2)
    m = bpy.data.materials.new(kind + '_bake'); m.use_nodes = True
    tn = m.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = img
    m.node_tree.links.new(tn.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    m.node_tree.nodes.active = tn
    o.data.materials.clear(); o.data.materials.append(m)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
    sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = 0.008; sc.render.bake.max_ray_distance = 0.03
    sc.render.bake.margin = 12
    hi.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_selected_to_active=True, cage_extrusion=0.008, max_ray_distance=0.03, margin=12)
    img.scale(T, T)
    img.filepath_raw = os.path.join(WORK, f'{kind}_bake.png'); img.file_format = 'PNG'; img.save()
    bpy.data.objects.remove(hi, do_unlink=True)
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
    P = mesh_points(o) if o.type == 'MESH' else None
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
# hand-read landmarks, in prep units (model facing -y, bbox length 1, ground 0); (y, z) pairs, x is found on the mesh.
# legs: [top joint, elbow/knee, wrist/hock, toe tip]; one chain = both sides; two chains = each its own side (found)
LM = {
    'fox': dict(tail_lift=0.75, scale=0.92 / 0.6, nose=(-0.489, 0.483), skull=(-0.316, 0.502), pelvis=(0.07, 0.42), chest=(-0.21, 0.43),
                back=[(-0.07, 0.43)], neck=[(-0.27, 0.46)],
                tail=[(0.096, 0.454), (0.19, 0.36), (0.29, 0.22), (0.40, 0.13), (0.49, 0.09)],
                front=[[(-0.259, 0.358), (-0.268, 0.243), (-0.288, 0.09), (-0.349, 0.004)]],
                hind=[[(0.048, 0.368), (0.029, 0.224), (0.096, 0.15), (-0.029, 0.004)]]),
    'raccoon': dict(tail_keep=True, scale=0.72 / 0.33, nose=(-0.495, 0.39), skull=(-0.345, 0.40), pelvis=(0.2, 0.40), chest=(-0.12, 0.38),
                    back=[(0.04, 0.42)], neck=[(-0.25, 0.38)],
                    tail=[(0.24, 0.38), (0.364, 0.245), (0.49, 0.14)],
                    front=[[(-0.24, 0.32), (-0.288, 0.197), (-0.355, 0.054), (-0.422, 0.01)],
                           [(-0.24, 0.32), (-0.22, 0.188), (-0.182, 0.054), (-0.23, 0.01)]],
                    hind=[[(0.163, 0.36), (0.12, 0.22), (0.15, 0.04), (0.07, 0.01)],
                          [(0.163, 0.36), (0.2, 0.22), (0.24, 0.05), (0.17, 0.01)]]),
    'beaver': dict(tail_keep=True, stretch=(1.22, 0.85),
                   tail_lift=0.07, paddle=dict(cut=0.285, y0=0.21, y1=0.52, x0=0.0, w=0.072, t0=0.028, t=0.012, z0=0.10, z1=0.026), coat=(0.56, 0.47, 0.42), rough=0.6, scale=0.9 / 0.36, nose=(-0.495, 0.276), skull=(-0.303, 0.32), pelvis=(0.07, 0.25), chest=(-0.12, 0.25),
                   back=[(-0.02, 0.28)], neck=[(-0.24, 0.29)],
                   tail=[(0.196, 0.108), (0.36, 0.03), (0.515, 0.026)],
                   front=[[(-0.217, 0.167), (-0.255, 0.09), (-0.303, 0.042), (-0.38, 0.027)]],
                   hind=[[(0.033, 0.196), (-0.035, 0.119), (0.013, 0.023), (-0.092, 0.008)]]),
    'chipmunk': dict(scale=0.2 / 0.72, nose=(-0.495, 0.613), skull=(-0.24, 0.565), pelvis=(0.03, 0.22), chest=(-0.11, 0.44),
                     back=[(-0.04, 0.34)], neck=[(-0.18, 0.52)],
                     tail=[(0.105, 0.067), (0.29, 0.052), (0.49, 0.052)],
                     front=[[(-0.17, 0.45), (-0.18, 0.335), (-0.26, 0.383), (-0.288, 0.364)]],
                     hind=[[(0.0, 0.2), (-0.096, 0.164), (-0.02, 0.02), (-0.17, 0.0)]]),
}
RIGS = {
    'bear/bear_small.glb': dict(spine=['pelvis', 'spine1', 'spine2', 'chest', 'neck1', 'neck2', 'head'], chest='chest', tail=['tail1', 'tail2'],
                                front=(['fl1', 'fl2', 'ff', 'ft'], [0, 1, 2, 4]), hind=(['hl1', 'hl2', 'hf', 'ht'], [0, 1, 2, 4]), scap='sc',
                                gaits=['amble', 'walk', 'sneak', 'trot', 'run', 'sprint'], feet=['ft', 'ht']),
    'fox/fox_base.glb': dict(spine=['hips', 'spine1', 'spine2', 'chest', 'neck1', 'neck2', 'neck3', 'head'], chest='chest', tail=['tail1', 'tail2', 'tail3', 'tail4'],
                             front=(['uarm', 'uarm2', 'farm', 'farm2', 'paw', 'paw2', 'ftoe'], [0, 2, 4, 7]),
                             hind=(['thigh', 'thigh2', 'shin', 'shin2', 'foot', 'foot2', 'toe'], [0, 2, 4, 7]), scap='scap',
                             gaits=['walk', 'trot', 'run', 'stalk'], feet=['ftoe', 'toe']),
    'squirrel/squirrel_low.glb': dict(spine=['hips', 'spine', 'chest', 'neck', 'head'], chest='chest', tail=['tail1', 'tail2', 'tail3', 'tail4', 'tail5'],
                                      front=(['fu', 'fl', 'fp'], [0, 1, 2, 3]), hind=(['hu', 'hl', 'hf'], [0, 1, 2, 3]), scap=None,
                                      gaits=['run'], feet=['fp', 'hf']),
}


def polyline_at(pts, f):
    """the point at arc-length fraction f along pts"""
    pts = [Vector(p) for p in pts]
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    tot = sum(seg) or 1e-9; d = f * tot
    for i, s in enumerate(seg):
        if d <= s or i == len(seg) - 1:
            return pts[i].lerp(pts[i + 1], min(1.0, d / s) if s > 1e-12 else 0.0)
        d -= s
    return pts[-1]


def fractions(pts):
    pts = [Vector(p) for p in pts]
    acc = [0.0]
    for i in range(len(pts) - 1):
        acc.append(acc[-1] + (pts[i + 1] - pts[i]).length)
    return [a / (acc[-1] or 1e-9) for a in acc]


def map_chain(base_pts, anchors, new_anchor_pts):
    """base_pts: the base chain's points; anchors: indices of base_pts that land on new_anchor_pts; every point between
    two anchors is placed at its arc-length fraction on the new segment between them"""
    out = [None] * len(base_pts)
    for a in range(len(anchors) - 1):
        i0, i1 = anchors[a], anchors[a + 1]
        fr = fractions(base_pts[i0:i1 + 1])
        for j, f in enumerate(fr):
            out[i0 + j] = Vector(new_anchor_pts[a]).lerp(Vector(new_anchor_pts[a + 1]), f)
    return out


def paddle(o, P):
    """the beaver's tail: the source's thin, curled tail cut off past its furry root and replaced with a broad, flat,
    scaly paddle lying on the ground behind (prep units: forward -y, length 1, feet at 0). It gets its own material
    and scale texture ('paddle'), packed into a strip of the atlas."""
    print('paddle: object matrix identity', o.matrix_world == Matrix.Identity(4))
    bm = bmesh.new(); bm.from_mesh(o.data)
    cut = [v for v in bm.verts if v.co.y > P['cut']]
    print('paddle: cut', len(cut), 'verts')
    bmesh.ops.delete(bm, geom=cut, context='VERTS')
    bm.to_mesh(o.data); bm.free()
    y0, y1, x0 = P['y0'], P['y1'], P['x0']
    us = [0, 0.07, 0.14, 0.22, 0.30, 0.38, 0.46, 0.55, 0.64, 0.72, 0.80, 0.87, 0.93, 0.97]
    NS = 8
    sstep = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1.0, max(0.0, (x - a) / (b - a))))
    def hw(u):
        e = 0.42 + 0.58 * math.sin(math.pi / 2 * u / 0.55) if u <= 0.55 else math.sqrt(max(0.0, 1 - ((u - 0.55) / 0.45) ** 2))
        return P['w'] * e
    ht = lambda u: P['t0'] + (P['t'] - P['t0']) * sstep(0, 0.3, u)
    zc = lambda u: P['z0'] + (P['z1'] - P['z0']) * sstep(0, 0.35, u)
    verts, faces, fuv = [], [], []
    for u in us:
        for k in range(NS):
            th = math.tau * k / NS
            verts.append((x0 + hw(u) * math.cos(th), y0 + (y1 - y0) * u, zc(u) + ht(u) * math.sin(th)))
    tip = len(verts); verts.append((x0, y1, zc(1.0)))
    def uvof(u, k, half):   # top half (k 0..4) on the strip's left, bottom half (k 4..8) on its right
        return (0.5 * u + 0.5 * half, (k - 4 * half) / 4)
    for i in range(len(us) - 1):
        for k in range(NS):
            half = 0 if k < 4 else 1
            a, b = i * NS + k, i * NS + (k + 1) % NS
            c, d = (i + 1) * NS + (k + 1) % NS, (i + 1) * NS + k
            faces.append((a, d, c, b))   # outward (counter-clockwise seen from outside)
            fuv.append({a: uvof(us[i], k, half), d: uvof(us[i + 1], k, half), c: uvof(us[i + 1], k + 1, half), b: uvof(us[i], k + 1, half)})
    last = (len(us) - 1) * NS
    for k in range(NS):
        half = 0 if k < 4 else 1
        faces.append((last + k, tip, last + (k + 1) % NS))
        fuv.append({last + k: uvof(us[-1], k, half), tip: uvof(1.0, k + 0.5, half), last + (k + 1) % NS: uvof(us[-1], k + 1, half)})
    me = bpy.data.meshes.new('paddle'); me.from_pydata(verts, [], faces); me.update()
    pb = bmesh.new(); pb.from_mesh(me); bmesh.ops.recalc_face_normals(pb, faces=pb.faces[:]); pb.to_mesh(me); pb.free()
    uvl = me.uv_layers.new(name=o.data.uv_layers.active.name)
    for poly, uv in zip(me.polygons, fuv):   # by vertex: the normal fix may have reversed a face's loops
        for li in poly.loop_indices:
            uvl.data[li].uv = uv[me.loops[li].vertex_index]
    # the scale texture: a lattice of rounded, overlapping scales, dark grey-brown, the furry root fading in
    TW, TH = 1024, 128
    X, Y = np.meshgrid((np.arange(TW) + 0.5) / TW, (np.arange(TH) + 0.5) / TH)
    U = np.where(X < 0.5, X * 2, X * 2 - 1)
    a = U * 22 + Y * 3; b = U * 22 - Y * 3
    ga, gb = a - np.floor(a), b - np.floor(b)
    e = np.minimum(np.minimum(ga, 1 - ga), np.minimum(gb, 1 - gb))   # 0 on a groove, 0.5 mid-scale
    sh = np.clip(e / 0.18, 0, 1)
    rng = np.random.default_rng(7)
    n = rng.normal(0, 0.018, (TH, TW))
    base = np.array([0.21, 0.185, 0.165]); groove = np.array([0.085, 0.072, 0.064]); hi = np.array([0.31, 0.28, 0.25])
    col = groove + (base - groove) * sh[..., None] + (hi - base) * (np.clip((e - 0.2) / 0.3, 0, 1) * (ga > 0.5))[..., None]
    col = col + n[..., None]
    fur = np.array([0.24, 0.14, 0.085]); fk = 1 - np.clip((U - 0.05) / 0.08, 0, 1)
    col = col * (1 - fk[..., None]) + fur * fk[..., None]
    px = np.concatenate([np.clip(col, 0, 1), np.ones((TH, TW, 1))], axis=2).astype(np.float32)
    img = bpy.data.images.new('paddle_col', TW, TH, alpha=True); img.pixels.foreach_set(px.ravel())
    m = bpy.data.materials.new('paddle'); m.use_nodes = True
    tn = m.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = img
    m.node_tree.links.new(tn.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    me.materials.append(m)
    po = bpy.data.objects.new('paddle', me); bpy.context.scene.collection.objects.link(po)
    bpy.ops.object.select_all(action='DESELECT')
    po.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()
    print('paddle: faces', len(faces), 'materials', [s_.material.name for s_ in o.material_slots])


def build(kind):
    S, L = SPEC[kind], LM[kind]
    R = RIGS[S['base']]
    C.reset()
    barm, bms, _ = C.load(os.path.join(BASEDIR, S['base']))
    bm_o = max(bms, key=lambda o: len(o.data.vertices))
    dg = bpy.context.evaluated_depsgraph_get()
    BP = np.array([tuple(bm_o.matrix_world @ v.co) for v in bm_o.data.vertices])
    base_nose = Vector(BP[np.argmin(BP[:, 1])])
    W = barm.matrix_world
    BM = {b.name: W @ b.matrix_local for b in barm.data.bones}
    BH = {b.name: W @ b.head_local for b in barm.data.bones}
    BT = {b.name: W @ b.tail_local for b in barm.data.bones}
    PAR = {b.name: (b.parent.name if b.parent else None) for b in barm.data.bones}
    DEF = {b.name: b.use_deform for b in barm.data.bones}
    ORDER = [b.name for b in barm.data.bones]  # parents first
    acts = [a for a in bpy.data.actions]
    for a in acts:
        a.use_fake_user = True
        if a.name.endswith('_' + barm.name):
            a.name = a.name[:-len(barm.name) - 1]
    print(kind, 'base NAT', json.dumps(measure(barm, acts, R)))
    print(kind, 'base clips', [a.name for a in acts])
    # the new mesh, from the prep file, scaled into the base rig's frame
    with bpy.data.libraries.load(os.path.join(WORK, f'{kind}_prep.blend')) as (src_, dst):
        dst.objects = [kind]
    o = dst.objects[0]; bpy.context.scene.collection.objects.link(o)
    for x in bms:
        bpy.data.objects.remove(x, do_unlink=True)
    if L.get('paddle'):
        paddle(o, L['paddle'])
    s = L['scale']
    sy, sz = L.get('stretch', (1.0, 1.0))   # the beaver: a longer, lower body than the hunched source
    o.data.transform(Matrix.Diagonal((s, s * sy, s * sz, 1.0)))
    P = mesh_points(o)
    sc = lambda yz: (yz[0] * s * sy, yz[1] * s * sz)
    r = 0.03 * s

    def near(y, z, rr=r):
        d = np.hypot(P[:, 1] - y, P[:, 2] - z)
        return P[d < rr]

    def xmid(y, z):
        q = near(y, z)
        if len(q) < 3:
            q = near(y, z, r * 2.5)
        return float((q[:, 0].min() + q[:, 0].max()) / 2) if len(q) else 0.0

    def mid(yz):
        y, z = sc(yz); return Vector((xmid(y, z), y, z))

    def side_pt(yz, side, inner=False):
        y, z = sc(yz); q = near(y, z)
        if len(q) < 3:
            q = near(y, z, r * 2.5)
        xc = xmid(y, z)
        if inner:
            hw = (q[:, 0].max() - q[:, 0].min()) / 2 if len(q) else 0.05 * s
            return Vector((xc + side * 0.5 * hw, y, z))
        qs = q[(q[:, 0] - xc) * side > 0]
        return Vector((float(np.median(qs[:, 0])) if len(qs) else xc + side * 0.04 * s, y, z))

    NH, NT = {}, {}   # new heads / tails (armature space)
    # spine + neck: piecewise between the pelvis, chest and skull anchors
    sp = R['spine']; ci = sp.index(R['chest'])
    newsp = [mid(L['pelvis'])] + [mid(p) for p in L['back']] + [mid(L['chest'])]
    newnk = [mid(L['chest'])] + [mid(p) for p in L['neck']] + [mid(L['skull'])]
    fb = fractions([BH[b] for b in sp[:ci + 1]]); fn = fractions([BH[b] for b in sp[ci:]])
    CH = {}   # chain bones: (base point, new point) of the next joint; the bone's tail turns with that segment
    for b, f in zip(sp[:ci + 1], fb):
        NH[b] = polyline_at(newsp, f)
    for b, f in zip(sp[ci:], fn):
        NH[b] = polyline_at(newnk, f)
    for i, b in enumerate(sp[:-1]):
        CH[b] = (BH[sp[i + 1]], NH[sp[i + 1]])
    # head group: a similarity taking the base's head joint -> nose onto the new skull -> nose
    skull, nose = NH['head'], mid(L['nose'])
    db, dn = base_nose - BH['head'], nose - skull
    sh = dn.length / db.length; Rh = db.rotation_difference(dn).to_matrix()
    H = lambda p: skull + sh * (Rh @ (p - BH['head']))
    heads = [b.name for b in barm.data.bones['head'].children_recursive]
    for b in heads:
        NH[b] = H(BH[b]); NT[b] = H(BT[b])
    NT['head'] = H(BT['head'])
    # tail
    tl = R['tail']
    base_tail = [BH[b] for b in tl] + [BT[tl[-1]]]
    new_tail = [mid(p) for p in L['tail']]
    for i, f in enumerate(fractions(base_tail)):
        p = polyline_at(new_tail, f)
        if i < len(tl):
            NH[tl[i]] = p
        if i > 0:
            CH[tl[i - 1]] = (base_tail[i], p)
    # legs
    body_s = (NH[sp[ci]] - NH[sp[0]]).length / (BH[sp[ci]] - BH[sp[0]]).length
    for part in ('front', 'hind'):
        names, anchors = R[part]
        chains = L[part]
        sides = {}
        if len(chains) == 1:
            sides = {'L': chains[0], 'R': chains[0]}
        else:
            # which chain is the left leg: its foot's vertices lie on +x
            y, z = sc(chains[0][2]); q = near(y, z); xc = xmid(*sc(L['chest' if part == 'front' else 'pelvis']))
            a_left = (np.median(q[:, 0]) - xc) > 0 if len(q) else True
            sides = {'L': chains[0 if a_left else 1], 'R': chains[1 if a_left else 0]}
            print(kind, part, 'chain A is', 'L' if a_left else 'R')
        for sd, sg in (('L', 1), ('R', -1)):
            ch = sides[sd]
            pts = [side_pt(ch[0], sg, inner=True)] + [side_pt(p, sg) for p in ch[1:]]
            bn = [n + sd for n in names]
            base_pts = [BH[b] for b in bn] + [BT[bn[-1]]]
            m = map_chain(base_pts, anchors, pts)
            for i, b in enumerate(bn):
                NH[b] = m[i]; CH[b] = (base_pts[i + 1], m[i + 1])
            if R['scap']:
                scn = R['scap'] + sd
                NH[scn] = NH[bn[0]] + body_s * (BH[scn] - BH[bn[0]])
                NT[scn] = NH[bn[0]] + body_s * (BT[scn] - BH[bn[0]])
    for b, (bp, np_) in CH.items():
        ub, un = bp - BH[b], np_ - NH[b]
        if ub.length < 1e-9 or un.length < 1e-9:
            NT[b] = NH[b] + (BT[b] - BH[b]) * body_s; continue
        NT[b] = NH[b] + (un.length / ub.length) * (ub.rotation_difference(un).to_matrix() @ (BT[b] - BH[b]))
    # root: under the middle of the body
    for b in ORDER:
        if b not in NH:
            if PAR[b] is None:
                c = (NH[sp[0]] + NH[sp[ci]]) / 2
                NH[b] = Vector((0, c.y, BH[b].z * body_s)); NT[b] = NH[b] + (BT[b] - BH[b]) * body_s
            else:
                print('UNMAPPED', b); NH[b] = NH[PAR[b]] + (BH[b] - BH[PAR[b]]) * body_s; NT[b] = NH[b] + (BT[b] - BH[b]) * body_s
        if (NT[b] - NH[b]).length < 1e-4 * s:
            NT[b] = NH[b] + (BT[b] - BH[b]).normalized() * (BT[b] - BH[b]).length * body_s
    # 1. the fitting armature, bones on the model; rolls follow the base rig's
    ad = bpy.data.armatures.new(kind); ao = bpy.data.objects.new(kind, ad)
    bpy.context.scene.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    for b in ORDER:
        eb = ad.edit_bones.new(b); eb.head = NH[b]; eb.tail = NT[b]
        bd = (BT[b] - BH[b]).normalized(); nd = (NT[b] - NH[b]).normalized()
        z = bd.rotation_difference(nd).to_matrix() @ BM[b].to_3x3().col[2]
        eb.align_roll(z)
        eb.use_deform = DEF[b] and not any(k in b for k in ('lid', 'eye', 'tongue')) and PAR[b] is not None
    for b in ORDER:
        if PAR[b]:
            ad.edit_bones[b].parent = ad.edit_bones[PAR[b]]
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.data.objects.remove(barm, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    # vertices heat weighting missed: the nearest deforming bone
    defb = [b for b in ORDER if ad.bones[b].use_deform]
    vg = {g.index: g.name for g in o.vertex_groups}
    miss = [v.index for v in o.data.vertices if sum(g.weight for g in v.groups) < 1e-3]
    if miss:
        segs = [(b, ad.bones[b].head_local, ad.bones[b].tail_local) for b in defb]
        for vi in miss:
            p = o.data.vertices[vi].co
            best = min(segs, key=lambda t: (p - (t[1] + (t[2] - t[1]) * max(0, min(1, (p - t[1]).dot(t[2] - t[1]) / max(1e-9, (t[2] - t[1]).length_squared))))).length)
            g = o.vertex_groups.get(best[0]) or o.vertex_groups.new(name=best[0])
            g.add([vi], 1.0, 'REPLACE')
    print(kind, 'unweighted after heat', len(miss), 'of', len(o.data.vertices))
    # 2. pose every bone to the base rig's rest orientation (parents first), apply to the mesh, make it the rest pose
    Mrest = {b: ad.bones[b].matrix_local.copy() for b in ORDER}
    Ppose = {}
    for b in ORDER:
        p = PAR[b]
        cur = (Ppose[p] @ Mrest[p].inverted() @ Mrest[b]) if p else Mrest[b]
        # the raccoon's and beaver's tails keep the model's own carriage (the bear's stub would point them into the
        # ground): the clips' tail rotations play on top of it
        D = cur if (b in R['tail'] and L.get('tail_keep')) else Matrix.Translation(cur.translation) @ BM[b].to_3x3().normalized().to_4x4()
        if b == R['tail'][0] and L.get('tail_lift'):
            # a fox's brush is longer than the dog's tail: carried lifted off the ground (the clips droop it from here)
            D = Matrix.Translation(cur.translation) @ Matrix.Rotation(L['tail_lift'], 4, 'X') @ D.to_3x3().to_4x4()
        ao.pose.bones[b].matrix_basis = cur.inverted() @ D
        Ppose[b] = D
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    mod = next(m for m in o.modifiers if m.type == 'ARMATURE')
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action='DESELECT')
    ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
    m = o.modifiers.new('Armature', 'ARMATURE'); m.object = ao
    for pb in ao.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    # re-ground: the lowest foot on 0 (straightening a crouched model's legs into the base stance pushes the feet
    # below the ground; a straight-legged one can end up standing above it). The tail is left out.
    print(kind, 'matrices identity', ao.matrix_world == Matrix.Identity(4), o.matrix_world == Matrix.Identity(4), 'parent', o.parent and o.parent.name)
    tg = {o.vertex_groups[b].index for b in R['tail'] if b in o.vertex_groups}
    zs = [v.co.z for v in o.data.vertices if v.groups and max(v.groups, key=lambda g: g.weight).group not in tg]
    dz = -min(zs)
    o.data.transform(Matrix.Translation((0, 0, dz)))
    bpy.ops.object.select_all(action='DESELECT')
    ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    for eb in ao.data.edit_bones:
        eb.head.z += dz; eb.tail.z += dz
    bpy.ops.object.mode_set(mode='OBJECT')
    print(kind, 're-ground dz', round(dz, 4))
    return ao, o, acts


def measure(ao, acts, R):
    """each gait's natural ground speed (base-frame units/s): how fast a planted foot slides back under the body"""
    ao.animation_data_create()
    out = {}
    feet = [f + sd for f in R['feet'] for sd in ('L', 'R')]
    for a in acts:
        if a.name.split('_')[0] not in R['gaits']:
            continue
        ao.animation_data.action = a
        f0, f1 = a.frame_range
        fps = bpy.context.scene.render.fps
        n = int((f1 - f0) * 2) + 1
        tr = {f: [] for f in feet}
        for i in range(n):
            fr = f0 + (f1 - f0) * i / (n - 1)
            C.set_frame(fr)
            for f in feet:
                tr[f].append(tuple(ao.pose.bones[f].tail))
        vs = []
        dt = (f1 - f0) / (n - 1) / fps
        for f in feet:
            # stance: the foot low and sliding back (+y) under the body; its median speed is the ground speed
            q = np.array(tr[f]); zmed = np.median(q[:, 2])
            v = [(q[i + 1, 1] - q[i, 1]) / dt for i in range(n - 1) if q[i, 2] <= zmed and q[i + 1, 1] > q[i, 1]]
            if v:
                vs.append(float(np.median(v)))
        out[a.name] = round(float(np.mean(vs)), 3) if vs else None
    return out


def sit_clips(ao, kind):
    """two clips the bear's set lacks, on the bear rig: the raccoon sitting up washing food in its hands ('wash') and
    the beaver sitting up gnawing ('gnaw'): the body tipped up about the pelvis onto the haunches, hind legs and tail
    left on the ground, the forearms raised to the mouth, the head tipped down to them"""
    R0 = {b.name: b.matrix_local.copy() for b in ao.data.bones}
    const = lambda t: R0
    X = Vector((1, 0, 0)); TAU = math.tau
    def situp(k):
        return [('rot', 'pelvis', X, -0.78 * k), ('rot', 'hl1L', X, 0.78 * k), ('rot', 'hl1R', X, 0.78 * k), ('rot', 'tail1', X, 0.78 * k),
                ('rot', 'chest', X, 0.1 * k), ('rot', 'neck1', X, 0.3 * k), ('rot', 'head', X, 0.22 * k),
                ('rot', 'fl1L', X, -0.15 * k), ('rot', 'fl1R', X, -0.15 * k), ('rot', 'fl2L', X, -0.75 * k), ('rot', 'fl2R', X, -0.75 * k)]
    if kind == 'raccoon':
        return [C.author(ao, 'wash', 2.0, const, lambda t: situp(1.0) + [
            ('rot', 'fl2L', X, 0.22 * math.sin(TAU * 3 * t / 2 * 2)), ('rot', 'fl2R', X, -0.22 * math.sin(TAU * 3 * t / 2 * 2)),
            ('rot', 'head', X, 0.08 * math.sin(TAU * t / 2))])]
    if kind == 'beaver':
        return [C.author(ao, 'gnaw', 1.0, const, lambda t: situp(0.85) + [
            ('rot', 'head', X, 0.07 * math.sin(TAU * 7 * t)), ('rot', 'jaw', X, 0.06 * max(0.0, math.sin(TAU * 7 * t)))])]
    return []


if STAGE == 'build':
    for k in KINDS:
        S = SPEC[k]
        ao, o, acts = build(k)
        R = RIGS[S['base']]
        if LM[k].get('paddle'):   # the bear's clips swing its tail down; a beaver's paddle lies on the ground (beasts.ts sways it)
            for a in acts:
                for fc in [fc for fc in a.fcurves if any(f'"{b}"' in fc.data_path for b in R['tail'])]:
                    a.fcurves.remove(fc)
        nat = measure(ao, acts, R)
        print(k, 'NAT', json.dumps(nat))
        ao.animation_data.action = None
        for pb in ao.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        acts += sit_clips(ao, k)
        ao.animation_data.action = None
        for pb in ao.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        mn = o.material_slots[0].material.name
        tex = 1024 if k != 'chipmunk' else 512
        coat = LM[k].get('coat')
        # the beaver's coat: the source's ginger darkened to a wet, dark chestnut, a little glossy
        recolor = {mn: (lambda a, c=coat: np.concatenate([np.clip(a[..., :3] * np.array(c, np.float32), 0, 1), a[..., 3:]], axis=2))} if coat else None
        layout, rough = {mn: (0, 0, tex, tex)}, {mn: LM[k].get('rough', 0.92)}
        if LM[k].get('paddle'):   # the beaver's scaly paddle in a strip along the top of the atlas
            layout = {mn: (0, 0, tex, tex - 128), 'paddle': (0, tex - 128, tex, 128)}; rough['paddle'] = 0.5
        mat = C.atlas([o], layout, (tex, tex), os.path.join(WORK, '_tex'), k, rough=rough, normals=True, recolor=recolor)
        tris = C.finish_mesh(o, mat, 1.0)
        C.limit_weights(o)
        lo, hi = C.bbox([o])
        dims = {'length': hi.y - lo.y, 'height': hi.z - lo.z, 'width': hi.x - lo.x}
        print(k, 'tris', tris, 'dims', dims)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, f'{k}_built.blend'))
        C.export(ao, o, os.path.join(OUT, k, f'{k}.glb'), acts)
        C.write_meta(os.path.join(OUT, k, f'{k}.json'), {'tris': tris, 'bones': len(ao.data.bones), 'dims': dims, 'clips': [a.name for a in acts], 'nat': nat, 'base': S['base']})
