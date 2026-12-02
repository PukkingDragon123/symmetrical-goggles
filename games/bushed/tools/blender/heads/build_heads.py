# r7-faces: BUSHED's realistic low-poly heads, built from the MakeHuman CC0 base mesh and its CC0 system assets.
#
#   blender -b --factory-startup --python tools/blender/heads/build_heads.py -- <downloads> <out dir>
#
# <downloads> holds mh/ (a checkout of github.com/makehumancommunity/makehuman: makehuman/data/3dobjs/base.obj and
# makehuman/data/targets) and mhsys/ (makehuman_system_assets_cc0.zip from files.makehumancommunity.org, unzipped:
# hair/, eyebrows/, eyelashes/, eyes/, skins/). Everything used is CC0 (see CREDITS.md, "MakeHuman").
#
# What it makes (public/assets/humans/heads.json + heads.bin; textures come from make_head_textures.py):
#   * the head and neck of the base mesh, decimated (Blender's collapse, symmetric, features protected) to ~3k tris,
#     split per UV for the GPU, plus the base mesh's own teeth and tongue helpers and a few landmarks
#   * sparse shape deltas on that mesh (male/female x child/young/old, weight, muscle and ~30 facial features from
#     MakeHuman's targets) the game blends at runtime into one face per person, and expression deltas (jaw open,
#     blinks, smile, frown, brows, pucker, squint...) that become morph targets
#   * attachments bound to the decimated head (eyebrows, eyelashes, hair styles): per vertex a triangle of the head,
#     two barycentrics and a normal offset, so they follow any face shape and the expression morphs
#   * work/uvmask.npz for the texture script: the full-resolution head's UV triangles and per-vertex region masks
import bpy, sys, os, json, math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DL, OUT = argv[0], argv[1]
WORK = argv[2] if len(argv) > 2 else OUT
MHD = os.path.join(DL, 'mh/makehuman/data')
SYS = os.path.join(DL, 'mhsys')
os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True)
YCUT = 5.70          # neck cut (MakeHuman decimetres); the neck base is ~5.9
RATIO = float(os.environ.get('HEAD_RATIO', '0.42'))
M = 0.1              # decimetres -> metres


def read_obj(path):
    V, T, F, G, g = [], [], [], [], None
    for l in open(path, encoding='utf-8', errors='replace'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): T.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '): s = l.split(); g = s[1] if len(s) > 1 else None
        elif l.startswith('f '):
            vs, ts = [], []
            for t in l.split()[1:]:
                p = t.split('/'); vs.append(int(p[0]) - 1); ts.append(int(p[1]) - 1 if len(p) > 1 and p[1] else -1)
            F.append((vs, ts)); G.append(g)
    return np.array(V, np.float64), (np.array(T, np.float64) if T else np.zeros((0, 2))), F, G


BV, BT, BF, BG = read_obj(os.path.join(MHD, '3dobjs/base.obj'))
N0 = len(BV)
_tcache = {}


def target(name):
    if name in _tcache: return _tcache[name]
    d = np.zeros((N0, 3))
    for l in open(os.path.join(MHD, 'targets', name + '.target')):
        if l.startswith('#') or not l.strip(): continue
        p = l.split(); d[int(p[0])] = [float(p[1]), float(p[2]), float(p[3])]
    _tcache[name] = d
    return d


def combo(parts):
    d = np.zeros((N0, 3))
    for n, w in parts: d += target(n) * w
    return d


def group_verts(name):
    return sorted({i for (vs, _), g in zip(BF, BG) if g == name for i in vs})


# ------------------------------------------------------------------------------------------------ the full-res head
eyeL, eyeR = group_verts('helper-l-eye'), group_verts('helper-r-eye')
cL = BV[eyeL].mean(0); cR = BV[eyeR].mean(0)
eye_r = float(np.linalg.norm(BV[eyeL] - cL, axis=1).mean())
print('eye centre', cL, 'radius', eye_r)


def hidden_socket(vs):
    """a face of the eye socket's lining that sits behind the eyeball (never seen)"""
    for c in (cL, cR):
        if all(np.linalg.norm(BV[i] - c) < eye_r * 1.06 for i in vs): return True
    return False


head_faces = [(vs, ts) for (vs, ts), g in zip(BF, BG) if g == 'body' and min(BV[i][1] for i in vs) > YCUT and not hidden_socket(vs)]
hv = sorted({i for vs, _ in head_faces for i in vs})
hmap = {v: k for k, v in enumerate(hv)}
HV = BV[hv]
print('full-res head', len(hv), 'verts', len(head_faces), 'faces')
# triangles of the full-res head (for binding) in full-res base indices, with their UVs
ftri, ftuv = [], []
for vs, ts in head_faces:
    for k in range(1, len(vs) - 1):
        ftri.append((vs[0], vs[k], vs[k + 1])); ftuv.append((ts[0], ts[k], ts[k + 1]))
ftri = np.array(ftri); ftuv = np.array(ftuv)

def feature_weight(p):
    """1 = decimate freely, 0 = keep (eyes, lids, lips, nose, brows)"""
    x, y, z = p
    w = 1.0
    for c in (cL, cR):
        d = math.hypot((x - c[0]) / 0.42, (y - c[1]) / 0.34)
        if d < 1 and z > 0.9: w = min(w, 0.0 + 0.6 * d * d)
    d = math.hypot(x / 0.42, (y - 6.76) / 0.3)
    if d < 1 and z > 0.5: w = min(w, 0.1 + 0.5 * d * d)
    if z < 1.3 and abs(x) < 0.4 and 6.5 < y < 7.05 and z > 0.4: w = 0.0 if z > 1.15 else 0.6   # the mouth bag: its lips' rim kept
    if abs(x) < 0.32 and 6.78 < y < 7.45 and z > 1.25: w = min(w, 0.25)
    if 7.38 < y < 7.65 and z > 1.0 and abs(x) < 0.75: w = min(w, 0.5)
    if abs(x) > 0.62 and 6.75 < y < 7.6 and -0.25 < z < 0.5: w = min(w, 0.75)  # ears: a little more than the scalp
    return w


# ------------------------------------------------------------------------------------------------ decimate in Blender
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new('head')
me.from_pydata([tuple(p) for p in HV], [], [tuple(hmap[i] for i in vs) for vs, _ in head_faces])
uvl = me.uv_layers.new(name='UV')
li = 0
for (vs, ts) in head_faces:
    for t in ts:
        uvl.data[li].uv = tuple(BT[t]); li += 1
ob = bpy.data.objects.new('head', me)
bpy.context.scene.collection.objects.link(ob)
vg = ob.vertex_groups.new(name='w')
for i, p in enumerate(HV): vg.add([i], feature_weight(p), 'REPLACE')
mod = ob.modifiers.new('dec', 'DECIMATE')
mod.decimate_type = 'COLLAPSE'; mod.ratio = RATIO; mod.use_symmetry = True; mod.symmetry_axis = 'X'
mod.use_collapse_triangulate = True; mod.vertex_group = 'w'; mod.vertex_group_factor = 4.0
dg = bpy.context.evaluated_depsgraph_get()
oe = ob.evaluated_get(dg)
dm = oe.to_mesh()
dm.calc_loop_triangles()
DV = np.array([tuple(v.co) for v in dm.vertices])
duv = dm.uv_layers.active.data
tris_b, tris_g, gpu_key = [], [], {}
gpu_v, gpu_uv = [], []
for lt in dm.loop_triangles:
    tb, tg = [], []
    for k in range(3):
        l = lt.loops[k]; v = dm.loops[l].vertex_index; u = tuple(duv[l].uv)
        key = (v, round(u[0], 5), round(u[1], 5))
        if key not in gpu_key: gpu_key[key] = len(gpu_v); gpu_v.append(v); gpu_uv.append(u)
        tb.append(v); tg.append(gpu_key[key])
    tris_b.append(tb); tris_g.append(tg)
tris_b = np.array(tris_b, np.int32); tris_g = np.array(tris_g, np.int32)
print('decimated', len(DV), 'verts', len(tris_b), 'tris', len(gpu_v), 'gpu verts')
oe.to_mesh_clear()

# bind the decimated vertices to the full-res triangles (closest point, barycentrics in the plane, normal offset)
fullpts = [Vector(tuple(p)) for p in BV]
bvh_full = BVHTree.FromPolygons(fullpts, [tuple(int(i) for i in t) for t in ftri])


def bary_bind(pts, tri_list, bvh, P):
    """for each point: (tri index, u, v, h) so p = P[a] + u (P[b]-P[a]) + v (P[c]-P[a]) + h n"""
    out = np.zeros((len(pts), 4))
    for i, p in enumerate(pts):
        loc, nrm, idx, dist = bvh.find_nearest(Vector(tuple(p)))
        a, b, c = tri_list[idx]
        A, B, C = P[a], P[b], P[c]
        e1, e2 = B - A, C - A
        n = np.cross(e1, e2); n /= np.linalg.norm(n) + 1e-12
        q = np.array(p) - A
        h = float(q @ n); q2 = q - h * n
        # solve q2 = u e1 + v e2
        m = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
        rhs = np.array([q2 @ e1, q2 @ e2])
        u, v = np.linalg.solve(m, rhs)
        out[i] = (idx, u, v, h)
    return out


def bary_eval(bind, tri_list, P):
    idx = bind[:, 0].astype(int)
    T = tri_list[idx]
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    n = np.cross(B - A, C - A); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    return A + bind[:, 1:2] * (B - A) + bind[:, 2:3] * (C - A) + bind[:, 3:4] * n


dbind = bary_bind(DV, ftri, bvh_full, BV)
err = np.abs(bary_eval(dbind, ftri, BV) - DV).max()
print('decimated bind error', err)

# teeth and tongue: the base mesh's own helpers (direct vertices)
helper = {}
for gname, kind in (('helper-upper-teeth', 'teeth'), ('helper-lower-teeth', 'teeth'), ('helper-tongue', 'tongue')):
    fs = [vs for (vs, _), g in zip(BF, BG) if g == gname]
    helper.setdefault(kind, []).extend(fs)
hel_v = sorted({i for k in helper for vs in helper[k] for i in vs})
hel_map = {v: k for k, v in enumerate(hel_v)}
hel_tris, hel_kind = [], []
for kind, fs in helper.items():
    for vs in fs:
        for k in range(1, len(vs) - 1):
            hel_tris.append((hel_map[vs[0]], hel_map[vs[k]], hel_map[vs[k + 1]])); hel_kind.append(0 if kind == 'teeth' else 1)

# landmarks (averages of base vertices)
body_v = group_verts('body')
BB = BV[body_v]


def nearest_body(p, mask=None):
    d = np.linalg.norm(BB - np.array(p), axis=1)
    if mask is not None: d = np.where(mask, d, 1e9)
    return [body_v[int(np.argmin(d))]]


LM = {
    'eyeL': eyeL, 'eyeR': eyeR,
    'crown': [body_v[int(np.argmax(BB[:, 1]))]],
    'chin': nearest_body((0, 6.16, 1.36)),
    'noseTip': [body_v[int(np.argmax(np.where((np.abs(BB[:, 0]) < 0.05) & (BB[:, 1] > 6.8) & (BB[:, 1] < 7.1), BB[:, 2], -9)))]],
    'mouth': nearest_body((0, 6.74, 1.6)),
    'browMid': nearest_body((0, 7.45, 1.52)),
    'occiput': [body_v[int(np.argmin(np.where((np.abs(BB[:, 0]) < 0.05) & (BB[:, 1] > 7.0) & (BB[:, 1] < 7.6), BB[:, 2], 9)))]],
    'earL': [body_v[int(np.argmax(np.where((BB[:, 1] > 6.85) & (BB[:, 1] < 7.5), BB[:, 0], -9)))]],
    'earR': [body_v[int(np.argmin(np.where((BB[:, 1] > 6.85) & (BB[:, 1] < 7.5), BB[:, 0], 9)))]],
    'jawL': nearest_body((0.62, 6.45, 0.55)), 'jawR': nearest_body((-0.62, 6.45, 0.55)),
    'lowerTeeth': group_verts('helper-lower-teeth'), 'upperTeeth': group_verts('helper-upper-teeth'),
    'lidL': group_verts('joint-l-upperlid'), 'lidR': group_verts('joint-r-upperlid'),
}
LM_NAMES = list(LM.keys())


def eval_all(X):
    """the decimated head + helpers + landmarks for a full base-mesh position array X (decimetres)"""
    d = bary_eval(dbind, ftri, X)
    h = X[hel_v]
    l = np.array([X[LM[n]].mean(0) for n in LM_NAMES])
    return np.concatenate([d, h, l])


NEUTRAL = eval_all(BV)
ND, NH, NL = len(DV), len(hel_v), len(LM_NAMES)

# ------------------------------------------------------------------------------------------------ deltas
MAC = 'macrodetails/'
UNI = lambda g, a, m='averagemuscle', w='averageweight': (MAC + 'universal-%s-%s-%s-%s' % (g, a, m, w))
SHAPES = {}
for g in ('male', 'female'):
    for a in ('child', 'young', 'old'):
        SHAPES['%s_%s' % (g[0], a)] = [(MAC + 'caucasian-%s-%s' % (g, a), 1), (UNI(g, a), 1)]
SHAPES.update({
    'fat': [(UNI('male', 'young', w='maxweight'), 1), (UNI('male', 'young'), -1)],
    'thin': [(UNI('male', 'young', w='minweight'), 1), (UNI('male', 'young'), -1)],
    'muscle': [(UNI('male', 'young', m='maxmuscle'), 1), (UNI('male', 'young'), -1)],
    'afro': [(MAC + 'african-male-young', 1), (MAC + 'caucasian-male-young', -1)],
    'asian': [(MAC + 'asian-male-young', 1), (MAC + 'caucasian-male-young', -1)],
    'jaw+': [('chin/chin-width-incr', 1), ('head/head-square', 0.5)], 'jaw-': [('chin/chin-width-decr', 1), ('head/head-oval', 0.5)],
    'chin+': [('chin/chin-prominent-incr', 1)], 'chin-': [('chin/chin-prominent-decr', 1)],
    'chinH+': [('chin/chin-height-incr', 1)], 'cleft': [('chin/chin-cleft-incr', 1)],
    'cheek+': [('cheek/l-cheek-bones-incr', 1), ('cheek/r-cheek-bones-incr', 1)], 'cheek-': [('cheek/l-cheek-bones-decr', 1), ('cheek/r-cheek-bones-decr', 1)],
    'hollow': [('cheek/l-cheek-volume-decr', 1), ('cheek/r-cheek-volume-decr', 1)], 'cheekFull': [('cheek/l-cheek-volume-incr', 1), ('cheek/r-cheek-volume-incr', 1)],
    'wide+': [('head/head-scale-horiz-incr', 1)], 'wide-': [('head/head-scale-horiz-decr', 1)],
    'long+': [('head/head-scale-vert-incr', 1)], 'long-': [('head/head-scale-vert-decr', 1)],
    'headAge': [('head/head-age-incr', 1)], 'round': [('head/head-round', 1)],
    'noseW+': [('nose/nose-scale-horiz-incr', 1)], 'noseW-': [('nose/nose-scale-horiz-decr', 1)],
    'noseL+': [('nose/nose-scale-vert-incr', 1)], 'noseL-': [('nose/nose-scale-vert-decr', 1)],
    'noseOut': [('nose/nose-scale-depth-incr', 1)], 'hump': [('nose/nose-hump-incr', 1)],
    'bulb': [('nose/nose-point-width-incr', 1), ('nose/nose-volume-incr', 0.5)], 'noseDown': [('nose/nose-point-down', 1)],
    'crook': [('nose/nose-trans-in', 1)], 'flare': [('nose/nose-flaring-incr', 1)],
    'lips+': [('mouth/mouth-lowerlip-volume-incr', 1), ('mouth/mouth-upperlip-volume-incr', 1)],
    'lips-': [('mouth/mouth-lowerlip-volume-decr', 1), ('mouth/mouth-upperlip-volume-decr', 1)],
    'mouthW+': [('mouth/mouth-scale-horiz-incr', 1)], 'mouthW-': [('mouth/mouth-scale-horiz-decr', 1)],
    'mouthDown': [('mouth/mouth-angles-down', 1)],
    'ears+': [('ears/l-ear-scale-incr', 1), ('ears/r-ear-scale-incr', 1)], 'earsOut': [('ears/l-ear-wing-incr', 1), ('ears/r-ear-wing-incr', 1)],
    'lobes': [('ears/l-ear-lobe-incr', 1), ('ears/r-ear-lobe-incr', 1)],
    'brow+': [('eyebrows/eyebrows-trans-forward', 1)], 'browLow': [('eyebrows/eyebrows-trans-down', 1)],
    'browAngle': [('eyebrows/eyebrows-angle-down', 1)],
    'eyeBags': [('eyes/l-eye-bag-incr', 1), ('eyes/r-eye-bag-incr', 1)],
    'eyesSmall': [('eyes/l-eye-scale-decr', 1), ('eyes/r-eye-scale-decr', 1)],
    'lidFold': [('eyes/l-eye-eyefold-down', 1), ('eyes/r-eye-eyefold-down', 1)],
    'neckThick': [('neck/neck-scale-horiz-incr', 1), ('neck/neck-scale-depth-incr', 0.6)], 'neckDouble': [('neck/neck-double-incr', 1)],
    'temple-': [('forehead/forehead-temple-decr', 1)], 'forehead+': [('forehead/forehead-scale-vert-incr', 1)],
})
EU = 'expression/units/caucasian/'
EXPR = {
    'jaw': [(EU + 'mouth-open', 1)],
    'blinkL': [(EU + 'eye-left-closure', 1)], 'blinkR': [(EU + 'eye-right-closure', 1)],
    'smile': [(EU + 'mouth-corner-puller', 1)], 'frown': [(EU + 'mouth-depression', 1)],
    'browUp': [(EU + 'eyebrows-left-up', 1), (EU + 'eyebrows-right-up', 1)],
    'browDown': [(EU + 'eyebrows-left-down', 1), (EU + 'eyebrows-right-down', 1)],
    'browInner': [(EU + 'eyebrows-left-inner-up', 1), (EU + 'eyebrows-right-inner-up', 1)],
    'pucker': [(EU + 'mouth-pursing', 1)], 'squint': [(EU + 'eye-left-slit', 1), (EU + 'eye-right-slit', 1)],
    'wideEyes': [(EU + 'eye-left-opened-up', 1), (EU + 'eye-right-opened-up', 1)],
    'sneer': [(EU + 'mouth-upward-retraction', 1)], 'wide': [(EU + 'mouth-retraction', 1)], 'part': [(EU + 'mouth-parling', 1)],
}

buf = bytearray()
manifest = {'version': 1, 'units': 'm', 'source': 'MakeHuman CC0 base mesh hm08, targets and system assets', 'arrays': {}}


def put(name, arr, dtype):
    global buf
    a = np.ascontiguousarray(arr, dtype=dtype)
    while len(buf) % 4: buf.append(0)
    manifest['arrays'][name] = {'offset': len(buf), 'type': {np.float32: 'f32', np.uint16: 'u16', np.int16: 'i16', np.uint32: 'u32'}[dtype], 'length': int(a.size)}
    buf += a.tobytes()


def sparse_delta(name, parts, centre=False):
    d = eval_all(BV + combo(parts)) - NEUTRAL
    if centre: d -= d[:ND].mean(0)      # the macro shapes also move the whole head (height): keep only the shape
    d *= M
    keep = np.where(np.abs(d).max(1) > 2e-5)[0]
    q = np.round(d[keep] / 1e-5).clip(-32767, 32767)
    put('d:' + name + ':i', keep, np.uint16)
    put('d:' + name + ':v', q, np.int16)
    return len(keep)


nz = {}
for k, parts in SHAPES.items(): nz[k] = sparse_delta(k, parts, centre=k[1] == '_')
for k, parts in EXPR.items(): nz[k] = sparse_delta(k, parts)
print('deltas', nz)
manifest['shapes'] = list(SHAPES.keys()); manifest['expr'] = list(EXPR.keys()); manifest['deltaScale'] = 1e-5

put('neutral', NEUTRAL * M, np.float32)
put('head:tris', tris_b, np.uint16)          # decimated triangles in head vertex ids (binding, normals)
NG = len(gpu_v)
put('head:index', np.concatenate([tris_g.reshape(-1), (np.array(hel_tris) + NG).reshape(-1)]), np.uint16)   # GPU triangles (skin, then teeth + tongue)
put('head:vmap', np.array(list(gpu_v) + [ND + i for i in range(NH)]), np.uint16)  # GPU vertex -> position row
manifest['counts'] = {'head': ND, 'helper': NH, 'landmarks': NL, 'gpu': NG + NH, 'skinTris': len(tris_g)}
manifest['landmarks'] = LM_NAMES
manifest['eyeRadius'] = eye_r * M
put('helper:tris', np.array(hel_tris), np.uint16)
put('helper:kind', np.array(hel_kind), np.uint16)

# UVs: the head's islands in the 2048 MakeHuman skin are repacked into one 1024x1024 texture:
#   main (face, scalp, front of the neck) -> left half; the eye-socket lining -> top right; the back of the neck
#   (in the body's island) -> below it; teeth and tongue get flat patches bottom right
def island_of(u):
    return 'sock' if u < 0.2 else 'neck' if u < 0.6 else 'main'


ISL = {}
for name in ('main', 'sock', 'neck'):
    tt = np.unique(np.concatenate([ftuv[k] for k in range(len(ftuv)) if island_of(BT[ftuv[k]].mean(0)[0]) == name]))
    uv = BT[tt]
    ISL[name] = [math.floor(uv[:, 0].min() * 2048) - 6, math.floor((1 - uv[:, 1].max()) * 2048) - 6,
                 math.ceil(uv[:, 0].max() * 2048) + 6, math.ceil((1 - uv[:, 1].min()) * 2048) + 6]
DST = {'main': [0.0, 0.0, 0.5, 1.0], 'sock': [0.5, 0.0, 1.0, 0.22], 'neck': [0.5, 0.24, 1.0, 0.5],
       'teeth': [0.53, 0.56, 0.72, 0.7], 'tongue': [0.78, 0.56, 0.97, 0.7]}
manifest['islands'] = {'src': ISL, 'dst': DST, 'size': [1024, 1024]}
print('islands', ISL)


def to_tex(u, v, name):
    x0_, y0_, x1_, y1_ = ISL[name]; d = DST[name]
    px, py = u * 2048, (1 - v) * 2048
    return (d[0] + (px - x0_) / (x1_ - x0_) * (d[2] - d[0]), d[1] + (py - y0_) / (y1_ - y0_) * (d[3] - d[1]))


gu = np.array(gpu_uv)
cu = np.array([to_tex(u, v, island_of(u)) for u, v in gu])
# a decimated triangle must stay inside one island
bad = sum(1 for t in tris_g if len({island_of(gu[i][0]) for i in t}) > 1)
print('triangles straddling islands', bad)
# the helpers' UVs: a flat patch each (teeth, tongue), spread a little so the texels vary
hel_uv = np.zeros((NH, 2))
hk = np.zeros(NH, int)
for t, kd in zip(hel_tris, hel_kind):
    for i in t: hk[i] = kd
for i in range(NH):
    d = DST['teeth' if hk[i] == 0 else 'tongue']
    p = NEUTRAL[ND + i]
    hel_uv[i] = (d[0] + (d[2] - d[0]) * (0.5 + 0.8 * p[0]), d[1] + (d[3] - d[1]) * float(np.clip((7.0 - p[1]) / 0.6, 0, 1)))
put('head:uv', np.concatenate([cu, hel_uv]), np.float32)

# ------------------------------------------------------------------------------------------------ attachments
DVn = NEUTRAL[:ND]          # neutral decimated head (decimetres)
bvh_d = BVHTree.FromPolygons([Vector(tuple(p)) for p in DVn], [tuple(int(i) for i in t) for t in tris_b])


def read_mhclo(path):
    refs, ws, offs, sc, obj = [], [], [], {}, None
    mode = None
    for l in open(path, encoding='utf-8', errors='replace'):
        s = l.split()
        if not s or s[0].startswith('#'): continue
        if s[0] in ('x_scale', 'y_scale', 'z_scale'): sc[s[0][0]] = (int(s[1]), int(s[2]), float(s[3])); continue
        if s[0] == 'obj_file': obj = s[1]; continue
        if s[0] == 'verts': mode = 'v'; continue
        if mode == 'v':
            try:
                nums = [float(x) for x in s]
            except ValueError:
                continue
            if len(nums) == 1: refs.append((int(nums[0]),) * 3); ws.append((1, 0, 0)); offs.append((0, 0, 0))
            elif len(nums) >= 9: refs.append(tuple(int(x) for x in nums[:3])); ws.append(tuple(nums[3:6])); offs.append(tuple(nums[6:9]))
    return np.array(refs), np.array(ws), np.array(offs), sc, obj


def fit_proxy(dirpath, name):
    refs, ws, offs, sc, objf = read_mhclo(os.path.join(dirpath, name + '.mhclo'))
    V, T, F, _ = read_obj(os.path.join(dirpath, objf))
    refs, ws, offs = refs[:len(V)], ws[:len(V)], offs[:len(V)]
    s = np.array([abs(BV[sc[a][0]][i] - BV[sc[a][1]][i]) / sc[a][2] for i, a in enumerate('xyz')])
    P = (BV[refs[:, 0]] * ws[:, 0:1] + BV[refs[:, 1]] * ws[:, 1:2] + BV[refs[:, 2]] * ws[:, 2:3]) + offs * s
    assert len(P) == len(V), (name, len(P), len(V))
    return P, T, F


def attach(aname, P, T, F, keep_face=None, flip_v=True):
    """bind a proxy (fitted on the neutral base) to the decimated head and store it split per UV"""
    tri_v, tri_t = [], []
    for fi, (vs, ts) in enumerate(F):
        if keep_face and not keep_face(fi, P[vs].mean(0)): continue
        for k in range(1, len(vs) - 1):
            tri_v.append((vs[0], vs[k], vs[k + 1])); tri_t.append((ts[0], ts[k], ts[k + 1]))
    key, gv, gt, idx = {}, [], [], []
    for tv, tt in zip(tri_v, tri_t):
        for v, t in zip(tv, tt):
            kk = (v, t)
            if kk not in key: key[kk] = len(gv); gv.append(v); gt.append(t)
            idx.append(key[kk])
    pos = P[gv]
    bind = bary_bind(pos, tris_b, bvh_d, DVn)
    uv = T[gt].copy()
    if flip_v: uv[:, 1] = 1 - uv[:, 1]
    put('a:' + aname + ':bind', np.concatenate([bind[:, :1], bind[:, 1:3], bind[:, 3:4] * M], 1), np.float32)
    put('a:' + aname + ':uv', uv, np.float32)
    put('a:' + aname + ':index', np.array(idx), np.uint16)
    e = np.abs(bary_eval(bind, tris_b, DVn) - pos).max()
    print('attachment', aname, len(gv), 'verts', len(idx) // 3, 'tris', 'bind err', round(float(e), 6))
    manifest.setdefault('attachments', []).append(aname)
    return pos


for aname, d, n in (('brow_bushy', 'eyebrows/eyebrow009', 'eyebrow009'), ('brow_male', 'eyebrows/eyebrow012', 'eyebrow012'),
                    ('brow_female', 'eyebrows/eyebrow001', 'eyebrow001'), ('brow_thin', 'eyebrows/eyebrow010', 'eyebrow010'),
                    ('lash_male', 'eyelashes/eyelashes01', 'eyelashes01'), ('lash_female', 'eyelashes/eyelashes02', 'eyelashes02')):
    P, T, F = fit_proxy(os.path.join(SYS, d), n)
    attach(aname, P, T, F)

rnd = random.Random(7)
for aname, n, keep in (
    ('hair_short', 'short02', None),
    ('hair_crew', 'short04', None),
    ('hair_shaggy', 'short03', None),
    ('hair_ponytail', 'ponytail01', None),
    ('hair_bob', 'bob02', None),
    # a horseshoe: the crown and the front gone, the sides and the back kept
    ('hair_receding', 'short04', lambda fi, c: not (c[1] > 7.72 + 0.1 * max(0.0, -c[2]) or (c[1] > 7.5 and c[2] > 0.55))),
    # thinning: the top sparse, a third of the cards gone
    ('hair_thin', 'short04', lambda fi, c: (rnd.random() > (0.55 if c[1] > 7.9 else 0.3))),
):
    P, T, F = fit_proxy(os.path.join(SYS, 'hair', n), n)
    attach(aname, P, T, F, keep)

# the eyeball (MakeHuman's low-poly eye, normalised to a unit sphere at the origin, looking down +z)
EV, ET, EF, _ = read_obj(os.path.join(MHD, 'eyes/low-poly/low-poly.obj'))
manifest['eyeObj'] = 'built at runtime'

# ------------------------------------------------------------------------------------------------ texture work
# per full-res head vertex: region masks for the texture script (head-local, decimetres)
def masks_for(p):
    x, y, z = p
    th = math.degrees(math.atan2(x, z - 0.15))            # azimuth: 0 = the face, +-180 = the back
    a = abs(th)
    # hairline height by azimuth: forehead, temples, above the ear, behind the ear, nape
    tab = [(0, 7.98), (30, 7.92), (55, 7.68), (75, 7.42), (88, 7.30), (100, 7.45), (125, 6.95), (150, 6.62), (180, 6.55)]
    for (a0, y0_), (a1, y1_) in zip(tab, tab[1:]):
        if a0 <= a <= a1: hl = y0_ + (y1_ - y0_) * (a - a0) / (a1 - a0); break
    scalp = float(np.clip((y - hl) / 0.12 + 0.5, 0, 1))
    if abs(x) > 0.66 and 6.8 < y < 7.55 and -0.3 < z < 0.55: scalp *= 0.0   # the ears themselves
    # sideburns in front of the ear
    if 78 < a < 98 and 7.0 < y < 7.45: scalp = max(scalp, float(np.clip((y - 7.0) / 0.12, 0, 1)) * 0.9)
    # receding: the crown and the temples bare, a horseshoe left
    top = float(np.clip((y - (7.62 + 0.18 * max(0.0, math.cos(math.radians(a))))) / 0.18, 0, 1))
    reced = scalp * (1 - top * (0.95 if a < 120 else 0.55))
    # beard: below the cheekbones, round the jaw and chin, under the jaw to the neck; not the lips or the nose
    cheek = 7.08 - 0.1 * max(0.0, (a - 40) / 50)
    beard = 0.0
    if a < 100 and 6.0 < y < cheek + 0.1 and not (a > 85 and y > 6.95):
        beard = float(np.clip((cheek - y) / 0.1, 0, 1)) * float(np.clip((y - 6.0) / 0.12, 0, 1))
        beard *= float(np.clip((100 - a) / 12, 0, 1))
    lip = math.hypot(x / 0.27, (y - 6.735) / 0.105)
    if lip < 1.25 and z > 1.25: beard *= float(np.clip((lip - 0.95) / 0.3, 0, 1))
    if abs(x) < 0.3 and y > 6.84 and z > 1.45 and y > 6.88: beard *= 0.0  # the nose
    must = 0.0
    ax = abs(x)
    yl = 6.778 - 0.12 * max(0.0, ax - 0.12); yu = 6.9 - 0.25 * max(0.0, ax - 0.12)
    if ax < 0.38 and yl < y < yu and z > 1.15:   # the whole upper lip, a little lower at the corners (never a toothbrush)
        must = float(np.clip((yu - y) / 0.04, 0, 1)) * float(np.clip((0.38 - ax) / 0.08, 0, 1)) * float(np.clip((y - yl) / 0.02 + 0.3, 0, 1))
    if lip < 0.98: must = 0.0
    # ruddy: cheeks, nose, ears
    rud = 0.0
    for c in ((0.46, 7.0, 1.2), (-0.46, 7.0, 1.2)):
        rud = max(rud, float(np.exp(-((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) / 0.06)))
    rud = max(rud, float(np.exp(-((x) ** 2 + (y - 6.95) ** 2 + (z - 1.6) ** 2) / 0.025)) * 0.9)
    if abs(x) > 0.66 and 6.8 < y < 7.55 and -0.3 < z < 0.55: rud = max(rud, 0.5)
    return scalp, reced, beard, must, rud


MK = np.array([masks_for(p) for p in HV], np.float32)
# the same regions per decimated vertex (beard and moustache shells, hat lines)
put('head:mask', (np.clip(np.array([masks_for(p) for p in DVn]), 0, 1) * 255).round(), np.uint16)
manifest['masks'] = ['scalp', 'reced', 'beard', 'must', 'ruddy']
FULLUV = np.zeros((len(ftri), 3, 2), np.float32)
for k, tt in enumerate(ftuv):
    for j in range(3):
        u, v = BT[tt[j]]
        FULLUV[k, j] = to_tex(u, v, island_of(BT[tt].mean(0)[0]))
FTRI_LOCAL = np.vectorize(lambda i: hmap[i])(ftri)
np.savez(os.path.join(WORK, 'uvmask.npz'), uv=FULLUV, tri=FTRI_LOCAL, masks=MK)

while len(buf) % 4: buf.append(0)
open(os.path.join(OUT, 'heads.bin'), 'wb').write(bytes(buf))
manifest['bytes'] = len(buf)
_old = os.path.join(OUT, 'heads.json')
if os.path.exists(_old):   # keep what make_head_textures.py added
    _o = json.load(open(_old))
    for k in ('skins', 'eyes'):
        if k in _o: manifest[k] = _o[k]
json.dump(manifest, open(os.path.join(OUT, 'heads.json'), 'w'), indent=1)
print('wrote', len(buf), 'bytes')
