# r7-faces pass 2: BUSHED's realistic low-poly bodies from the MakeHuman CC0 base mesh (the head is build_heads.py).
#
#   blender -b --factory-startup --python tools/blender/heads/build_body.py -- <downloads> <out dir>
#
# Writes public/assets/humans/body.json + body.bin:
#   * the base mesh's body below the neck, decimated (Blender collapse, symmetric, hands kept) to ~4.5k triangles,
#     each vertex bound to the full-res surface so MakeHuman's shape targets carry over as sparse deltas
#     (sex x age, weight, muscle, belly, bust, shoulders)
#   * MakeHuman's CC0 skinning weights (rigs/default_weights.mhw) folded onto a small set of retarget bones (torso,
#     shoulder, upper / lower arm, hand, finger segments, thigh, shin, foot): the game straightens the A-posed body
#     into the Gacha Garage skeleton's rest pose and binds it to GG's bones
#   * the joints (as landmark rows) and the skin UVs (per triangle corner) for the bare skin (hands, neck, chest)
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
DL, OUT = argv[0], argv[1]
MHD = os.path.join(DL, 'mh/makehuman/data')
YTOP = float(os.environ.get('BODY_YTOP', '5.80'))
RATIO = float(os.environ.get('BODY_RATIO', '0.25'))
M = 0.1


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
    return np.array(V, np.float64), np.array(T, np.float64), F, G


BV, BT, BF, BG = read_obj(os.path.join(MHD, '3dobjs/base.obj'))
N0 = len(BV)
_tc = {}


def target(name):
    if name in _tc: return _tc[name]
    d = np.zeros((N0, 3))
    for l in open(os.path.join(MHD, 'targets', name + '.target')):
        if l.startswith('#') or not l.strip(): continue
        p = l.split(); d[int(p[0])] = [float(p[1]), float(p[2]), float(p[3])]
    _tc[name] = d
    return d


def combo(parts):
    d = np.zeros((N0, 3))
    for n, w in parts: d += target(n) * w
    return d


gverts = {}
for (vs, _), g in zip(BF, BG): gverts.setdefault(g, set()).update(vs)
J = lambda n: sorted(gverts[n])

# ------------------------------------------------------------------------------------------------ the body
faces = [(vs, ts) for (vs, ts), g in zip(BF, BG) if g == 'body' and max(BV[i][1] for i in vs) < YTOP]
bv = sorted({i for vs, _ in faces for i in vs})
bmap = {v: k for k, v in enumerate(bv)}
print('full-res body', len(bv), 'verts', len(faces), 'faces')
ftri, ftuv = [], []
for vs, ts in faces:
    for k in range(1, len(vs) - 1):
        ftri.append((vs[0], vs[k], vs[k + 1])); ftuv.append((ts[0], ts[k], ts[k + 1]))
ftri = np.array(ftri); ftuv = np.array(ftuv)

# MakeHuman weights -> retarget bones
W = json.load(open(os.path.join(MHD, 'rigs/default_weights.mhw')))['weights']
RB = ['chest', 'spine', 'armL', 'foreL1', 'foreL2', 'handL', 'thighL', 'shinL', 'footL', 'armR', 'foreR1', 'foreR2', 'handR', 'thighR', 'shinR', 'footR', 'hips', 'neck']
FING = []
for s in 'LR':
    for f in range(1, 6):
        for k in range(1, 4): FING.append('f%d%d%s' % (f, k, s))
RB += FING
RBI = {n: i for i, n in enumerate(RB)}


def rb_of(mh):
    s = mh[-1] if mh[-2:] in ('.L', '.R') else ''
    if mh.startswith('upperarm') or mh.startswith('shoulder01'): return 'arm' + s
    if mh == 'lowerarm01.' + s: return 'fore' + s + '1'
    if mh == 'lowerarm02.' + s: return 'fore' + s + '2'
    if mh.startswith('wrist') or mh.startswith('metacarpal'): return 'hand' + s
    if mh.startswith('finger'):
        f, k = mh[6], mh[8]
        return 'f%s%s%s' % (f, k, s)
    if mh.startswith('upperleg'): return 'thigh' + s
    if mh.startswith('lowerleg'): return 'shin' + s
    if mh.startswith('foot') or mh.startswith('toe'): return 'foot' + s
    if mh in ('root', 'pelvis.L', 'pelvis.R', 'spine05'): return 'hips'
    if mh in ('spine04', 'spine03'): return 'spine'
    if mh.startswith('neck') or mh == 'head': return 'neck'
    return 'chest'


VW = np.zeros((N0, len(RB)), np.float32)
for mh, lst in W.items():
    r = RBI[rb_of(mh)]
    for vi, w in lst: VW[vi, r] += w
s_ = VW.sum(1, keepdims=True); VW = np.where(s_ > 0, VW / np.maximum(s_, 1e-9), VW)


def feature_weight(i):
    x, y, z = BV[i]
    # hands (beyond the wrist) keep their fingers; the feet go to boots
    w = 1.0
    hw = VW[i, [RBI['handL'], RBI['handR']] + [RBI[f] for f in FING]].sum()
    if hw > 0.3: w = 0.25
    if y < -7.2: w = 1.0
    return w


bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new('body')
me.from_pydata([tuple(BV[i]) for i in bv], [], [tuple(bmap[i] for i in vs) for vs, _ in faces])
uvl = me.uv_layers.new(name='UV')
li = 0
for vs, ts in faces:
    for t in ts: uvl.data[li].uv = tuple(BT[t]); li += 1
ob = bpy.data.objects.new('body', me)
bpy.context.scene.collection.objects.link(ob)
vg = ob.vertex_groups.new(name='w')
for k, i in enumerate(bv): vg.add([k], feature_weight(i), 'REPLACE')
mod = ob.modifiers.new('dec', 'DECIMATE')
mod.decimate_type = 'COLLAPSE'; mod.ratio = RATIO; mod.use_symmetry = True; mod.symmetry_axis = 'X'
mod.use_collapse_triangulate = True; mod.vertex_group = 'w'; mod.vertex_group_factor = 3.0
dg = bpy.context.evaluated_depsgraph_get()
oe = ob.evaluated_get(dg)
dm = oe.to_mesh()
dm.calc_loop_triangles()
DV = np.array([tuple(v.co) for v in dm.vertices])
duv = dm.uv_layers.active.data
tris, tuv = [], []
for lt in dm.loop_triangles:
    tris.append([dm.loops[l].vertex_index for l in lt.loops]); tuv.append([tuple(duv[l].uv) for l in lt.loops])
tris = np.array(tris, np.int32); tuv = np.array(tuv, np.float32)
oe.to_mesh_clear()
ND = len(DV)
print('decimated body', ND, 'verts', len(tris), 'tris')

bvh = BVHTree.FromPolygons([Vector(tuple(p)) for p in BV], [tuple(int(i) for i in t) for t in ftri])
bind = np.zeros((ND, 4))
for i, p in enumerate(DV):
    loc, nrm, idx, dist = bvh.find_nearest(Vector(tuple(p)))
    a, b, c = ftri[idx]
    A, B, C = BV[a], BV[b], BV[c]
    e1, e2 = B - A, C - A
    n = np.cross(e1, e2); n /= np.linalg.norm(n) + 1e-12
    q = p - A; h = float(q @ n); q2 = q - h * n
    m = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
    u, v = np.linalg.solve(m, np.array([q2 @ e1, q2 @ e2]))
    bind[i] = (idx, u, v, h)


def bary_eval(X):
    T = ftri[bind[:, 0].astype(int)]
    A, B, C = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]
    n = np.cross(B - A, C - A); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    return A + bind[:, 1:2] * (B - A) + bind[:, 2:3] * (C - A) + bind[:, 3:4] * n


print('bind err', np.abs(bary_eval(BV) - DV).max())
# weights per decimated vertex: barycentric mix of the triangle's full-res weights
T = ftri[bind[:, 0].astype(int)]
u, v = bind[:, 1:2], bind[:, 2:3]
DW = VW[T[:, 0]] * (1 - u - v) + VW[T[:, 1]] * u + VW[T[:, 2]] * v
DW = np.clip(DW, 0, None)
order = np.argsort(-DW, 1)[:, :4]
wi = order.astype(np.uint16)
ww = np.take_along_axis(DW, order, 1)
ww /= np.maximum(ww.sum(1, keepdims=True), 1e-9)

# landmarks: the joints (joint-* groups)
LM = {}
for n in ['ground', 'pelvis', 'spine-4', 'spine-3', 'spine-2', 'spine-1', 'neck', 'head']: LM[n] = J('joint-' + n)
for s, S in (('l', 'L'), ('r', 'R')):
    for n in ['clavicle', 'shoulder', 'elbow', 'hand', 'upper-leg', 'knee', 'ankle', 'foot-1', 'foot-2']: LM[n + S] = J('joint-%s-%s' % (s, n))
    for f in range(1, 6):
        for k in range(1, 5): LM['finger%d-%d%s' % (f, k, S)] = J('joint-%s-finger-%d-%d' % (s, f, k))
    LM['toe' + S] = J('joint-%s-toe-3-3' % s)
LM['crown'] = [int(np.argmax(np.where(np.isin(np.arange(N0), J('body')), BV[:, 1], -99)))]
LMN = list(LM.keys())


def eval_all(X):
    return np.concatenate([bary_eval(X), np.array([X[LM[n]].mean(0) for n in LMN])])


NEUTRAL = eval_all(BV)
buf = bytearray()
man = {'version': 1, 'units': 'm', 'arrays': {}, 'rb': RB, 'landmarks': LMN}


def put(name, arr, dt):
    global buf
    a = np.ascontiguousarray(arr, dtype=dt)
    while len(buf) % 4: buf.append(0)
    man['arrays'][name] = {'offset': len(buf), 'type': {np.float32: 'f32', np.uint16: 'u16', np.int16: 'i16'}[dt], 'length': int(a.size)}
    buf += a.tobytes()


MAC = 'macrodetails/'
UNI = lambda g, a, m='averagemuscle', w='averageweight': MAC + 'universal-%s-%s-%s-%s' % (g, a, m, w)
SH = {}
for g in ('male', 'female'):
    for a in ('child', 'young', 'old'):
        SH['%s_%s' % (g[0], a)] = [(MAC + 'caucasian-%s-%s' % (g, a), 1), (UNI(g, a), 1)]
SH.update({
    'fat': [(UNI('male', 'young', w='maxweight'), 1), (UNI('male', 'young'), -1)],
    'thin': [(UNI('male', 'young', w='minweight'), 1), (UNI('male', 'young'), -1)],
    'muscle': [(UNI('male', 'young', m='maxmuscle'), 1), (UNI('male', 'young'), -1)],
    'fatF': [(UNI('female', 'young', w='maxweight'), 1), (UNI('female', 'young'), -1)],
    'belly': [('stomach/stomach-pregnant-incr', 1)],
    'chest+': [('torso/torso-scale-depth-incr', 0.6), ('torso/torso-muscle-pectoral-incr', 0.6)],
    'wide+': [('torso/torso-scale-horiz-incr', 1)], 'vshape': [('torso/torso-vshape-incr', 1)],
})
for k, parts in SH.items():
    d = (eval_all(BV + combo(parts)) - NEUTRAL) * M
    keep = np.where(np.abs(d).max(1) > 2e-5)[0]
    put('d:%s:i' % k, keep, np.uint16)
    put('d:%s:v' % k, np.round(d[keep] / 1e-5).clip(-32767, 32767), np.int16)
man['shapes'] = list(SH.keys()); man['deltaScale'] = 1e-5
put('neutral', NEUTRAL * M, np.float32)
put('tris', tris, np.uint16)
put('uv', tuv, np.float32)                 # MakeHuman skin UV per triangle corner (v up)
put('wi', wi, np.uint16)
put('ww', ww, np.float32)
man['counts'] = {'verts': ND, 'tris': len(tris), 'landmarks': len(LMN)}
while len(buf) % 4: buf.append(0)
open(os.path.join(OUT, 'body.bin'), 'wb').write(bytes(buf))
json.dump(man, open(os.path.join(OUT, 'body.json'), 'w'), indent=1)
print('wrote body', len(buf), 'bytes')
