# r12-nessie: NESSIE OF LAC DES BRUMES, remade. An original long-necked lake reptile for BUSHED, modelled properly:
#
#   1. SHAPE  (nessie_sculpt.py): a signed-distance sculpt (spine sweep with tapering superelliptic sections, four
#      hydrofoil flippers, a small reptilian head with brow ridges, lidded eyes, raised nostrils, a mouth line, a low
#      row of dorsal scutes; every junction a smooth fillet), meshed by sparse surface nets: ~1.2 M tris for the
#      animal at 7 mm and the head again at 3 mm (bake sources only).
#   2. GAME MESH: the sculpt decimated (quadric collapse, X-symmetric, the head kept denser) to ~11 k tris, smooth
#      shaded, unwrapped (head islands at twice the texel density), plus separate eyeballs and 28 needle teeth.
#   3. TEXTURES (2048 px, baked in Cycles from the sculpt): a wet, mottled olive-grey hide with a pale countershaded
#      belly, darker blotches, algae along the waterline and in the creases, barnacle patches, old propeller scars
#      and a bite scar; normal map = sculpt detail + pebbled scales + neck folds + barnacles + scars; roughness low
#      (she glistens), rougher where algae and barnacles sit; AO folded into the colour.
#   4. RIG: root, body, chest, eight neck bones, head, hips, four tail bones, two bones per flipper; weights from
#      the sculpt's own parts (spine arc, flipper arcs, head), four influences.
#   5. CLIPS (30 fps): swim (4 s loop, slow S-wave, four-flipper underwater flight), surface (3.5 s, neck rises out of
#      the water, head shakes the water off), look (3 s loop, neck up, head raised, alert), dive (3.2 s, neck arcs
#      down, back humps, tail lifts).
#
#   /usr/local/bin/blender -b -P tools/blender/reserve/nessie.py [-- --resculpt] [--quick]
# writes public/assets/models/reserve/nessie.glb (skinned + clips) and _build/nessie_static.glb (posed, no rig).
# Blender: forward -Y, up +Z (glTF: +Z forward, +Y up). The waterline is z = 0.
import bpy, bmesh, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nessie_sculpt as ns  # noqa: E402

GAME = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(GAME, 'public', 'assets', 'models', 'reserve', 'nessie.glb')
BUILD = os.path.join(HERE, '_build')
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = '--quick' in ARGV
TEX = 1024 if QUICK else 2048
TARGET_TRIS = 11000
FPS = 30
os.makedirs(BUILD, exist_ok=True)


def log(*a):
    print(f'[nessie {time.time() - T0:6.1f}s]', *a, flush=True)


if '--resculpt' in ARGV or not os.path.exists(os.path.join(BUILD, 'nessie_hi.npz')):
    ns.build(BUILD, log=log)
DZ = ns.Design()
SP = DZ.spine
TOT = float(SP.arc[-1])


def arc_of_y(y):
    """arc length (from the tail tip) where the spine crosses y on the body/tail"""
    m = SP.pts[:, 2] < 0.5
    return float(np.interp(-y, -SP.pts[m, 1], SP.arc[m]))


A_HIPS, A_MID, A_CHEST, A_SHOULDER = arc_of_y(2.55), arc_of_y(0.9), arc_of_y(-0.25), arc_of_y(-1.35)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS


def activate(o, sel=()):
    bpy.ops.object.select_all(action='DESELECT')
    for s in sel:
        s.select_set(True)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def mesh_obj(name, V, F):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V, float).tolist(), [], F.tolist() if isinstance(F, np.ndarray) else F)
    me.update()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


def get_co(o):
    a = np.zeros(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


def get_nrm(o):
    a = np.zeros(len(o.data.vertices) * 3)
    o.data.vertex_normals.foreach_get('vector', a)
    return a.reshape(-1, 3)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ numpy noise
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (iz.astype(np.int64) * 83492791) ^ (seed * 2654435761)
    h = h & 0xffffffff
    h = (h ^ (h >> 15)) * 0x2c1b3c6d & 0xffffffff
    h = (h ^ (h >> 12)) * 0x297a2d39 & 0xffffffff
    h = h ^ (h >> 15)
    return (h & 0xffffff) / float(0xffffff)


def vnoise(P, scale, seed=0):
    p = P * scale
    i = np.floor(p)
    f = p - i
    u = f * f * (3 - 2 * f)
    i = i.astype(np.int64)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2])
                out = out + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def fbm(P, scale, octaves=4, seed=0, gain=0.5):
    s, a, tot = 0, 1.0, 0
    for o in range(octaves):
        s = s + a * vnoise(P, scale * (2.03 ** o), seed + o * 17)
        tot += a
        a *= gain
    return s / tot


def srgb(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# ------------------------------------------------------------------------------------------------ 1. the sculpt
hi_d = np.load(os.path.join(BUILD, 'nessie_hi.npz'))
hd_d = np.load(os.path.join(BUILD, 'nessie_head.npz'))
HI = mesh_obj('hi', hi_d['V'], hi_d['Q'])
log('hi mesh', len(HI.data.vertices), 'verts', len(HI.data.polygons), 'quads')

# ------------------------------------------------------------------------------------------------ 2. the game mesh
LO = mesh_obj('nessie', hi_d['V'], hi_d['Q'])
co = get_co(LO)
lab = DZ.labels(co)
head_w = smoothstep(0.04, -0.01, lab['dh'] - lab['ds'])
# keep detail where it is read: decimation weight 1 on the body, 0.2 on the head (a vertex group's weight is how much
# the collapse may take there)
vg = LO.vertex_groups.new(name='keep')
wdec = np.round(1.0 - head_w * 0.8, 2)
for val in np.unique(wdec):
    vg.add(np.nonzero(wdec == val)[0].tolist(), float(val), 'REPLACE')
activate(LO)
dec = LO.modifiers.new('dec', 'DECIMATE')
dec.decimate_type = 'COLLAPSE'
dec.use_symmetry = True
dec.symmetry_axis = 'X'
dec.use_collapse_triangulate = True
dec.vertex_group = 'keep'
dec.vertex_group_factor = 1.0
ntri = len(LO.data.polygons) * 2
dec.ratio = TARGET_TRIS / ntri
bpy.ops.object.modifier_apply(modifier='dec')
LO.vertex_groups.clear()
# r12-nessie: no slivers or zero-area faces (they bake garbage tangents)
bm = bmesh.new()
bm.from_mesh(LO.data)
bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
bm.to_mesh(LO.data)
bm.free()
log('validate lo (fixed something):', LO.data.validate(verbose=False))
log('decimated to', len(LO.data.polygons), 'tris')
LO.data.shade_smooth()

# head share
co = get_co(LO)
lab_lo = DZ.labels(co)
hw_lo = smoothstep(0.04, -0.01, lab_lo['dh'] - lab_lo['ds'])
log('head verts', int((hw_lo > 0.5).sum()), 'of', len(co))

# r12-nessie: UVs from procedural seams, as a hand unwrap would place them (no smart-project confetti): the trunk opened
# along the belly midline and cut into body+tail and neck at the shoulders, the head opened under the jaw and cut from
# the neck behind the skull, each flipper split into an upper and a lower skin along its rim. Angle-based unwrap, the
# head at twice the texel density, then packed.
import heapq  # noqa: E402
me = LO.data
# symmetric decimation leaves a few faces on the midline wound backwards (they bake black): orient every face by the
# sculpt's own gradient
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.faces.ensure_lookup_table()
fcc = np.array([f.calc_center_median() for f in bm.faces])
fnn = np.array([f.normal for f in bm.faces])
gd = np.stack([(DZ.sdf(fcc + np.eye(3)[k] * 1e-3) - DZ.sdf(fcc - np.eye(3)[k] * 1e-3)) / 2e-3 for k in range(3)], 1)
wrong = np.nonzero((gd * fnn).sum(1) < 0)[0]
bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in wrong])
bm.to_mesh(me)
bm.free()
log('faces turned to face out', len(wrong))
me.uv_layers.new(name='UV')
nf = len(me.polygons)
fc = np.zeros(nf * 3)
me.polygons.foreach_get('center', fc)
fc = fc.reshape(-1, 3)
fnr = np.zeros(nf * 3)
me.polygons.foreach_get('normal', fnr)
fnr = fnr.reshape(-1, 3)
fv = [tuple(p.vertices) for p in me.polygons]
head_face = np.array([np.mean(hw_lo[list(v)]) > 0.5 for v in fv])
Lf = DZ.labels(fc)
fkeys = list(DZ.flips)
dfl = np.stack([Lf['d' + k] for k in fkeys], 1)
kf = np.argmin(dfl, 1)
afl = np.stack([Lf['a' + k] for k in fkeys], 1)[np.arange(nf), kf]
flip_face = (dfl.min(1) < Lf['dbody'] - 0.005) & (afl > 0.22) & ~head_face
# upper / lower skin of each flipper (by the flipper's own up axis)
fl_up = np.zeros(nf, bool)
for j, k in enumerate(fkeys):
    f = DZ.flips[k]
    m = flip_face & (kf == j)
    i = np.clip(np.searchsorted(f.arc, afl[m]), 0, len(f.arc) - 1)
    fl_up[m] = (fnr[m] * f.up[i]).sum(1) > 0
A_NCUT = A_SHOULDER + 0.35
region = np.where(head_face, 100, np.where(flip_face, 10 + kf * 2 + fl_up, np.where(Lf['arc'] > A_NCUT, 2, 1)))
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()
# clean the regions: a few rounds of majority vote over edge neighbours (no lone faces, smoother cut lines)
nbr = [[e.link_faces[0].index if e.link_faces[1] == f else e.link_faces[1].index for e in f.edges if len(e.link_faces) == 2]
       for f in bm.faces]
for _ in range(4):
    new_r = region.copy()
    for i, nb in enumerate(nbr):
        vals = [region[j] for j in nb]
        for v in set(vals):
            if v != region[i] and vals.count(v) >= 2:
                new_r[i] = v
    region = new_r
for e in bm.edges:
    lf = e.link_faces
    e.seam = len(lf) != 2 or region[lf[0].index] != region[lf[1].index]
# belly slits: shortest edge paths that prefer the underside, from ring to ring (neck), from the neck ring to the tail
# tip (body) and from the neck ring to the chin (head), so every trunk and head island is a disc
vco = np.array([v.co for v in bm.verts])
vno = np.array([v.normal for v in bm.verts])
varc = DZ.labels(vco)['arc']
_, _, vup = DZ.frame_at(varc)
vfaces = [[f.index for f in v.link_faces] for v in bm.verts]


def slit(R, starts, goal):
    """mark the cheapest belly path inside region R from any of `starts` to `goal` (vertex index) as seam"""
    dors = (vno * (ns.HEAD_U if R == 100 else vup)).sum(1)
    inside = lambda e: len(e.link_faces) == 2 and region[e.link_faces[0].index] == R and region[e.link_faces[1].index] == R
    dist = {s_: 0.0 for s_ in starts}
    prev = {}
    pq = [(0.0, s_) for s_ in starts]
    while pq:
        d0, v = heapq.heappop(pq)
        if v == goal:
            break
        if d0 > dist.get(v, 1e18):
            continue
        for e in bm.verts[v].link_edges:
            if not inside(e):
                continue
            w = e.other_vert(bm.verts[v]).index
            dd = (dors[v] + dors[w]) * 0.5
            nd = d0 + e.calc_length() * (0.05 + (1.0 + dd) ** 3)
            if nd < dist.get(w, 1e18):
                dist[w] = nd
                prev[w] = (v, e)
                heapq.heappush(pq, (nd, w))
    if goal not in dist:
        log('slit: no path in region', R)
        return 0
    n, v = 0, goal
    while v in prev:
        v, e = prev[v]
        e.seam = True
        n += 1
    return n


def ring(Ra, Rb):
    """the vertices on the cut between two regions"""
    return [v.index for v in bm.verts if {region[i] for i in vfaces[v.index]} >= {Ra, Rb}]


def ventral(vs, R):
    dors = (vno[vs] * (ns.HEAD_U if R == 100 else vup[vs])).sum(1)
    return vs[int(np.argmin(dors))]


r12, r2h = ring(1, 2), ring(2, 100)
neck_low, neck_high = ventral(r12, 2), ventral(r2h, 2)
body_v = [v for v in range(len(vco)) if all(region[i] == 1 for i in vfaces[v])]
tip = body_v[int(np.argmin(varc[body_v]))]
head_v = [v for v in range(len(vco)) if all(region[i] == 100 for i in vfaces[v])]
chin = head_v[int(np.argmax(((vco[head_v] - DZ.joint) @ ns.HEAD_F) - 0.6 * ((vco[head_v] - DZ.joint) @ ns.HEAD_U)))]
log('slits', slit(2, [neck_low], neck_high), slit(1, [neck_low], tip), slit(100, [neck_high], chin))
bm.to_mesh(me)
bm.free()
nseam = sum(e.use_seam for e in me.edges)
log('seams', nseam, 'regions', {int(r): int((region == r).sum()) for r in np.unique(region)})
activate(LO)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_mode(type='FACE')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, correct_aspect=True, margin=0.0)
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode='OBJECT')
uv = np.zeros(len(me.loops) * 2)
me.uv_layers['UV'].data.foreach_get('uv', uv)
uv = uv.reshape(-1, 2)
lf = np.zeros(len(me.loops), int)
for p in me.polygons:
    lf[p.loop_start:p.loop_start + p.loop_total] = p.index
hl = head_face[lf]
c = uv[hl].mean(0)
uv[hl] = c + (uv[hl] - c) * 2.0
me.uv_layers['UV'].data.foreach_set('uv', uv.ravel())
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=0.004, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
# a check: islands that fold over themselves show as flipped (negative-area) UV triangles
uv = np.zeros(len(me.loops) * 2)
me.uv_layers['UV'].data.foreach_get('uv', uv)
uv = uv.reshape(-1, 2)
flip_n = 0
for p in me.polygons:
    q = uv[p.loop_start:p.loop_start + 3]
    if (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[1, 1] - q[0, 1]) * (q[2, 0] - q[0, 0]) < 0:
        flip_n += 1
log('uv flipped faces', flip_n, 'of', nf)
# texel density per region (uv area / 3d area, relative to the median): every island should sit near 1 (head ~4)
fa = np.zeros(nf)
me.polygons.foreach_get('area', fa)
ua = np.zeros(nf)
for p in me.polygons:
    q = uv[p.loop_start:p.loop_start + 3]
    ua[p.index] = abs((q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[1, 1] - q[0, 1]) * (q[2, 0] - q[0, 0])) / 2
rr = ua / np.maximum(fa, 1e-12)
rr /= np.median(rr[~head_face])
for R in np.unique(region):
    m = region == R
    log('density', int(R), 'p5 %.2f p50 %.2f p95 %.2f' % tuple(np.percentile(rr[m], [5, 50, 95])))
log('uv used %.2f of the square' % ua.sum())
if '--uvonly' in ARGV:
    sys.exit(0)
log('uv done')

# ------------------------------------------------------------------------------------------------ 3. paint the sculpt
HD = mesh_obj('hihead', hd_d['V'], hd_d['Q'])
# the body sculpt gives the head region to the 3 mm head sculpt (a 2 cm overlap band, where both agree)
co_hi = get_co(HI)
lo_b, hi_b = DZ.head_lo + 0.02, DZ.head_hi - 0.02
inside = np.all((co_hi > lo_b) & (co_hi < hi_b), axis=1)
bm = bmesh.new()
bm.from_mesh(HI.data)
bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(inside)[0]], context='VERTS')
bm.to_mesh(HI.data)
bm.free()
for o in (HI, HD):
    o.data.shade_smooth()
log('bake sources', len(HI.data.polygons) + len(HD.data.polygons), 'quads')

SCARS = [  # (a, b, half-width): three propeller slashes on her right flank, an old bite on the left of the neck
    ((-0.72, 0.45, 0.18), (-0.80, 1.05, 0.02), 0.016),
    ((-0.66, 0.62, 0.26), (-0.76, 1.24, 0.07), 0.014),
    ((-0.58, 0.80, 0.34), (-0.70, 1.40, 0.14), 0.012),
    ((0.24, -2.36, 0.72), (0.22, -2.30, 0.95), 0.010),
    ((0.21, -2.47, 0.70), (0.19, -2.42, 0.90), 0.008),
]
BARN = [  # barnacle patches (centre, radius)
    ((0.0, 2.85, 0.12), 0.20), ((0.55, 1.95, 0.20), 0.16), ((-0.35, -0.55, 0.34), 0.13),
    ((0.92, 0.6, -0.42), 0.15), ((-0.14, -2.0, 0.42), 0.09), ((1.25, -0.55, -0.64), 0.10),
]


def seg_dist(P, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def paint(o):
    """per-vertex colour, roughness and masks for a sculpt mesh (as attributes the bake material reads)"""
    P = get_co(o)
    N = get_nrm(o)
    L = DZ.labels(P)
    dflip = np.minimum.reduce([L['d' + k] for k in DZ.flips])
    wflip = smoothstep(0.05, -0.03, dflip - L['dbody'])
    whead = smoothstep(0.04, -0.01, L['dh'] - L['ds'])
    p, t, u = DZ.frame_at(L['arc'])
    off = P - p
    off -= (off * t).sum(1)[:, None] * t
    dors = (off * u).sum(1) / np.maximum(np.linalg.norm(off, axis=1), 1e-6)
    rel = P - DZ.joint
    hu = rel @ ns.HEAD_U
    hf = rel @ ns.HEAD_F
    dors_h = np.clip((hu + 0.03) / 0.07, -1, 1)
    dors = dors * (1 - whead) + dors_h * whead
    dors = dors * (1 - wflip) + N[:, 2] * wflip
    # big shapes: warped countershading, blotches, flank speckle
    n1 = fbm(P, 1.1, 4, 1)
    n2 = fbm(P, 3.2, 3, 2)
    n3 = fbm(P, 9.0, 3, 3)
    belly = smoothstep(-0.1, -0.6, dors + (n1 - 0.5) * 0.55 + (n3 - 0.5) * 0.15)
    flank = smoothstep(0.75, 0.05, dors + (n2 - 0.5) * 0.3)
    col = srgb([50, 55, 43]) * (1 - flank[:, None]) + srgb([76, 78, 62]) * flank[:, None]
    blot = smoothstep(0.54, 0.68, fbm(P + 3.1, 1.9, 4, 5)) * (1 - belly)
    col = col * (1 - 0.5 * blot[:, None])
    # r12-nessie: a warmer, browner cast in places, and ragged dark mottles (spots ~6-12 cm) on the back and flanks
    warm = smoothstep(0.45, 0.7, fbm(P + 7.7, 0.8, 3, 31)) * (1 - belly)
    col = col * (1 - 0.35 * warm[:, None]) + srgb([74, 64, 46]) * (0.35 * warm[:, None])
    wp = P + (np.stack([fbm(P, 3.0, 2, 41), fbm(P, 3.0, 2, 42), fbm(P, 3.0, 2, 43)], 1) - 0.5) * 0.12
    mott = smoothstep(0.66, 0.76, vnoise(wp, 9.0, 44)) * smoothstep(-0.35, 0.2, dors) * (1 - belly)
    col = col * (1 - 0.45 * mott[:, None])
    spk = smoothstep(0.74, 0.82, vnoise(P, 14.0, 9)) * flank * (1 - belly)
    col = col * (1 - spk[:, None] * 0.4) + srgb([108, 106, 86]) * spk[:, None] * 0.4
    col = col * (1 - belly[:, None]) + (srgb([132, 126, 104]) * (0.9 + 0.2 * n3[:, None])) * belly[:, None]
    # the head: darker crown, pale throat and lips, a dark seam along the mouth, shadowed around the eyes
    lipd = ns.Tube(DZ.lip, 0).eval(P)
    lip = smoothstep(0.012, 0.0, lipd) * whead
    col = col * (1 - 0.55 * lip[:, None])
    eyed = np.min([np.linalg.norm(P - e[0], axis=1) for e in DZ.eyes], axis=0)
    eye_ring = smoothstep(0.07, 0.035, eyed) * whead
    col = col * (1 - 0.35 * eye_ring[:, None])
    nosd = np.min([np.linalg.norm(P - s, axis=1) for (s, _) in DZ.nostrils], axis=0)
    col = col * (1 - 0.6 * smoothstep(0.012, 0.004, nosd)[:, None])
    # flippers: a paler, frayed trailing edge and a dark leading edge on top
    for k, f in DZ.flips.items():
        dk = L['d' + k]
        on = smoothstep(0.03, -0.01, dk - L['dbody']) * smoothstep(0.02, 0.2, L['a' + k])
        i = np.clip(np.searchsorted(f.arc, L['a' + k]), 1, len(f.arc) - 1)
        side = f.side[i]
        cc = (P - f.pts[i]) @ np.eye(3)
        chord = (cc * side).sum(1)
        trail = smoothstep(-0.05, -0.2, chord + (n3 - 0.5) * 0.08) * on
        col = col * (1 - trail[:, None] * 0.4) + srgb([118, 112, 94]) * trail[:, None] * 0.4
    # algae: a ragged band along the waterline on the back and flanks, and in the creases
    z = P[:, 2]
    band = smoothstep(-0.32, -0.12, z) * smoothstep(0.24, 0.02, z) * (1 - whead) * (1 - belly)
    streak = fbm(P * np.array([1.0, 0.25, 1.0]), 6.0, 3, 14)
    alg = np.clip(band * smoothstep(0.5, 0.68, fbm(P, 2.6, 4, 11)) * smoothstep(0.35, 0.6, streak) * 1.3, 0, 1)
    crease = smoothstep(0.02, 0.16, wflip) * smoothstep(0.98, 0.6, wflip) * smoothstep(0.45, 0.6, fbm(P, 6, 3, 12))
    neckfold = smoothstep(-1.75, -1.35, P[:, 1]) * smoothstep(-0.95, -1.3, P[:, 1]) * smoothstep(0.2, -0.3, dors)
    alg = np.clip(alg + crease * 0.8 + neckfold * smoothstep(0.5, 0.65, fbm(P, 5, 3, 13)) * 0.7, 0, 1)
    algc = srgb([46, 60, 28]) * (1 - n3[:, None]) + srgb([70, 84, 36]) * n3[:, None]
    col = col * (1 - alg[:, None] * 0.75) + algc * alg[:, None] * 0.75
    # barnacle patches and scars (masks; the cells and the grooves come from the shader)
    barn = np.zeros(len(P))
    for c_, r in BARN:
        barn = np.maximum(barn, smoothstep(r, r * 0.35, np.linalg.norm(P - np.array(c_), axis=1)))
    barn *= smoothstep(0.3, 0.55, fbm(P, 7, 3, 21) + barn * 0.25)
    col = col * (1 - barn[:, None] * 0.6) + srgb([112, 108, 94]) * barn[:, None] * 0.6
    scar = np.zeros(len(P))
    for a, b, w in SCARS:
        d = seg_dist(P, a, b)
        scar = np.maximum(scar, smoothstep(w * 1.6, w * 0.2, d + (n3 - 0.5) * 0.008))
    col = col * (1 - scar[:, None] * 0.6) + srgb([126, 108, 94]) * scar[:, None] * 0.6
    wet = fbm(P * np.array([1.0, 1.0, 0.4]), 2.2, 3, 51)  # drying streaks: water runs down her sides
    rough = 0.34 + 0.10 * belly + 0.3 * alg + 0.4 * barn + 0.12 * scar - 0.08 * eye_ring + (wet - 0.5) * 0.3 + 0.08 * mott
    me = o.data
    for name, arr in (('dors', dors), ('rough', np.clip(rough, 0.12, 0.9)), ('barn', barn), ('scar', scar),
                      ('alg', alg), ('whead', whead), ('wflip', wflip), ('arc', L['arc']),
                      ('neck', smoothstep(A_SHOULDER + 0.1, A_SHOULDER + 0.5, L['arc']) * (1 - whead) * (1 - wflip))):
        at = me.attributes.new(name, 'FLOAT', 'POINT')
        at.data.foreach_set('value', np.asarray(arr, np.float32))
    ca = me.attributes.new('col', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', np.concatenate([np.clip(col, 0, 1), np.ones((len(P), 1))], 1).astype(np.float32).ravel())
    log('painted', o.name, len(P))


paint(HI)
paint(HD)


# ------------------------------------------------------------------------------------------------ the sculpt material
class NT:
    """a tiny node-tree builder"""

    def __init__(self, mat):
        self.t = mat.node_tree
        self.t.nodes.clear()

    def n(self, kind, **kw):
        nd = self.t.nodes.new(kind)
        for k, v in kw.items():
            if k.startswith('_'):
                setattr(nd, k[1:], v)
                continue
            self.link(v, nd.inputs[k]) if hasattr(v, 'is_output') or isinstance(v, tuple) else nd.inputs[k].__setattr__('default_value', v)
        return nd

    def link(self, src, dst):
        if isinstance(src, tuple):
            src = src[0].outputs[src[1]]
        self.t.links.new(src, dst)

    def attr(self, name, out='Fac'):
        return self.n('ShaderNodeAttribute', _attribute_name=name).outputs[out]

    def math(self, op, a, b=0.0, clamp=False):
        nd = self.t.nodes.new('ShaderNodeMath')
        nd.operation = op
        nd.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if hasattr(v, 'is_output'):
                self.t.links.new(v, nd.inputs[i])
            else:
                nd.inputs[i].default_value = v
        return nd.outputs[0]

    def mix(self, a, b, f, blend='MIX'):
        nd = self.t.nodes.new('ShaderNodeMix')
        nd.data_type = 'RGBA'
        nd.blend_type = blend
        for k, v in (('Factor', f), ('A', a), ('B', b)):
            sock = nd.inputs[k] if k == 'Factor' else [s for s in nd.inputs if s.name == k and s.type == 'RGBA'][0]
            if hasattr(v, 'is_output'):
                self.t.links.new(v, sock)
            else:
                sock.default_value = v
        return [s for s in nd.outputs if s.type == 'RGBA'][0]


def sculpt_material():
    m = bpy.data.materials.new('nessie_sculpt')
    m.use_nodes = True
    T = NT(m)
    out = T.n('ShaderNodeOutputMaterial')
    bsdf = T.n('ShaderNodeBsdfPrincipled')
    T.link(bsdf.outputs['BSDF'], out.inputs['Surface'])
    tc = T.n('ShaderNodeTexCoord').outputs['Object']
    col = T.attr('col', 'Color')
    rough = T.attr('rough')
    barn = T.attr('barn')
    scar = T.attr('scar')
    alg = T.attr('alg')
    whead = T.attr('whead')
    wflip = T.attr('wflip')
    arc = T.attr('arc')
    dors = T.attr('dors')
    # pebbled scales (r12-nessie: big enough to read at 2k): cells ~2 cm on the body, ~1 cm on the head and the
    # flippers, ~3 cm on the back
    sc_scale = T.math('ADD', T.math('MULTIPLY', whead, 55.0), 48.0)
    sc_scale = T.math('ADD', sc_scale, T.math('MULTIPLY', wflip, 30.0))
    sc_scale = T.math('SUBTRACT', sc_scale, T.math('MULTIPLY', T.math('MAXIMUM', dors, 0.0), 16.0))
    vor = T.n('ShaderNodeTexVoronoi', Vector=tc, Scale=sc_scale, _feature='DISTANCE_TO_EDGE', Randomness=0.85)
    scales = T.math('POWER', T.math('MINIMUM', T.math('MULTIPLY', vor.outputs['Distance'], 6.0), 1.0), 0.45)
    # bigger plate-like scutes on the back (a coarse cell layer, only dorsal)
    vor2 = T.n('ShaderNodeTexVoronoi', Vector=tc, Scale=11.0, _feature='DISTANCE_TO_EDGE', Randomness=0.7)
    plates = T.math('MINIMUM', T.math('MULTIPLY', vor2.outputs['Distance'], 5.0), 1.0)
    dorsal = T.math('MULTIPLY', T.math('MAXIMUM', T.math('SUBTRACT', dors, 0.35), 0.0), 1.6)
    plates = T.math('MULTIPLY', plates, T.math('MULTIPLY', dorsal, T.math('SUBTRACT', 1.0, whead)))
    # neck folds: soft rings across the throat and the sides of the neck, broken by noise
    wv = T.math('SINE', T.math('MULTIPLY', arc, 2 * math.pi * 11.0))
    nz = T.n('ShaderNodeTexNoise', Vector=tc, Scale=6.0, Detail=3.0).outputs['Fac']
    folds = T.math('MULTIPLY', T.math('POWER', T.math('ABSOLUTE', wv), 3.0), T.math('SUBTRACT', 1.0, T.math('MAXIMUM', dors, 0.0)))
    neckm = T.attr('neck')
    folds = T.math('MULTIPLY', T.math('MULTIPLY', folds, neckm), T.math('ADD', nz, 0.2))
    # barnacles: cone cells inside the patches
    vb = T.n('ShaderNodeTexVoronoi', Vector=tc, Scale=38.0, _feature='F1', Randomness=1.0)
    cone = T.math('MAXIMUM', T.math('SUBTRACT', 1.0, T.math('MULTIPLY', vb.outputs['Distance'], 2.2)), 0.0)
    pit = T.math('LESS_THAN', vb.outputs['Distance'], 0.12)
    barnh = T.math('MULTIPLY', T.math('SUBTRACT', cone, T.math('MULTIPLY', pit, 0.6)), barn)
    # height
    h = T.math('MULTIPLY', scales, 0.35)
    h = T.math('ADD', h, T.math('MULTIPLY', plates, 0.5))
    h = T.math('SUBTRACT', h, T.math('MULTIPLY', folds, 0.55))
    h = T.math('ADD', h, T.math('MULTIPLY', barnh, 2.2))
    h = T.math('SUBTRACT', h, T.math('MULTIPLY', scar, 1.2))
    h = T.math('ADD', h, T.math('MULTIPLY', T.n('ShaderNodeTexNoise', Vector=tc, Scale=18.0, Detail=3.0).outputs['Fac'], 0.3))
    bump = T.n('ShaderNodeBump', Strength=0.7, Distance=0.004, Height=h)
    T.link(bump.outputs['Normal'], bsdf.inputs['Normal'])
    # colour: the painted attribute, darkened in the scale seams and between the plates, barnacles pale with dark pits
    seam = T.math('ADD', T.math('MULTIPLY', scales, 0.22), 0.78)
    c = T.mix(col, (0, 0, 0, 1), T.math('MULTIPLY', T.math('SUBTRACT', 1.0, seam), 1.0), 'MIX')
    c = T.mix(c, (0.0, 0.0, 0.0, 1), T.math('MULTIPLY', T.math('SUBTRACT', 1.0, T.math('MINIMUM', T.math('MULTIPLY', vor2.outputs['Distance'], 5.0), 1.0)), T.math('MULTIPLY', dorsal, 0.3)))
    bcol = T.mix((0.34, 0.33, 0.29, 1), (0.05, 0.05, 0.04, 1), pit)
    c = T.mix(c, bcol, T.math('MULTIPLY', T.math('MULTIPLY', barn, T.math('GREATER_THAN', cone, 0.05)), 0.85))
    fine = T.n('ShaderNodeTexNoise', Vector=tc, Scale=30.0, Detail=2.0).outputs['Fac']
    c = T.mix(c, (0, 0, 0, 1), T.math('MULTIPLY', T.math('SUBTRACT', fine, 0.5), 0.25))
    T.link(c, bsdf.inputs['Base Color'])
    r = T.math('ADD', rough, T.math('MULTIPLY', T.math('SUBTRACT', 1.0, scales), 0.12))
    r = T.math('ADD', r, T.math('MULTIPLY', T.math('SUBTRACT', fine, 0.5), 0.1), clamp=True)
    T.link(r, bsdf.inputs['Roughness'])
    return m


SM = sculpt_material()
for o in (HI, HD):
    o.data.materials.append(SM)

# ------------------------------------------------------------------------------------------------ 4. bake
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.render.bake.use_selected_to_active = True
sc.render.bake.cage_extrusion = 0.03
sc.render.bake.max_ray_distance = 0.08
sc.render.bake.margin = 16
sc.render.bake.margin_type = 'EXTEND'

skin = bpy.data.materials.new('nessie_skin')
skin.use_nodes = True
LO.data.materials.append(skin)
st = skin.node_tree


def bake_to(name, kind, colorspace='sRGB', samples=1, **kw):
    img = bpy.data.images.new(name, TEX, TEX, alpha=False, float_buffer=(kind == 'NORMAL'))
    img.colorspace_settings.name = colorspace
    nd = st.nodes.new('ShaderNodeTexImage')
    nd.image = img
    st.nodes.active = nd
    sc.cycles.samples = samples
    activate(LO, (HI, HD))
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=0.03, max_ray_distance=0.08, margin=16,
                        margin_type='EXTEND', **kw)
    st.nodes.remove(nd)
    a = np.array(img.pixels[:], np.float32).reshape(TEX, TEX, 4)
    log('baked', name)
    return img, a


_, col_a = bake_to('n_col', 'DIFFUSE', pass_filter={'COLOR'})
_, rgh_a = bake_to('n_rough', 'ROUGHNESS', 'Non-Color')
nimg, nrm_a = bake_to('n_nrm', 'NORMAL', 'Non-Color', normal_space='TANGENT')
_, ao_a = bake_to('n_ao', 'AO', 'Non-Color', samples=16 if not QUICK else 8)

# fold AO into the colour (soft), save the final maps
ao = ao_a[..., 0:1]
cl = col_a[..., :3] * (0.5 + 0.5 * ao)


def save_img(name, arr, colorspace, fname):
    img = bpy.data.images.new(name, TEX, TEX, alpha=False)
    img.colorspace_settings.name = colorspace
    rgba = np.concatenate([arr, np.ones(arr.shape[:2] + (1,), np.float32)], -1) if arr.shape[-1] == 3 else arr
    img.pixels.foreach_set(rgba.ravel().astype(np.float32))
    img.filepath_raw = os.path.join(BUILD, fname)
    img.file_format = 'PNG'
    img.save()
    img.reload()
    return img


I_COL = save_img('nessie_col', cl.astype(np.float32), 'sRGB', 'nessie_col.png')
I_NRM = save_img('nessie_nrm', np.clip(nrm_a[..., :3], 0, 1), 'Non-Color', 'nessie_nrm.png')
rg = np.clip(rgh_a[..., 0:1], 0.05, 1)
I_ORM = save_img('nessie_orm', np.concatenate([np.ones_like(rg), rg, np.zeros_like(rg)], -1), 'Non-Color', 'nessie_orm.png')

# the game material (glTF metallic-roughness)
st.nodes.clear()
T = NT(skin)
outn = T.n('ShaderNodeOutputMaterial')
bsdf = T.n('ShaderNodeBsdfPrincipled')
T.link(bsdf.outputs['BSDF'], outn.inputs['Surface'])
uvn = T.n('ShaderNodeUVMap', _uv_map='UV')
tcol = T.n('ShaderNodeTexImage', _image=I_COL)
T.link(tcol.outputs['Color'], bsdf.inputs['Base Color'])
torm = T.n('ShaderNodeTexImage', _image=I_ORM)
sep = T.n('ShaderNodeSeparateColor', Color=(torm, 'Color'))
T.link(sep.outputs['Green'], bsdf.inputs['Roughness'])
T.link(sep.outputs['Blue'], bsdf.inputs['Metallic'])
tn = T.n('ShaderNodeTexImage', _image=I_NRM)
nm = T.n('ShaderNodeNormalMap', Color=(tn, 'Color'))
T.link(nm.outputs['Normal'], bsdf.inputs['Normal'])
for nd in (tcol, torm, tn):
    T.link(uvn.outputs['UV'], nd.inputs['Vector'])
bsdf.inputs['Specular IOR Level'].default_value = 0.5
skin.use_backface_culling = True  # r12-nessie: single-sided in the game
bpy.data.objects.remove(HI)
bpy.data.objects.remove(HD)
log('textures done')

# ------------------------------------------------------------------------------------------------ eyes and teeth
def eye_texture(n=512):
    y, x = np.mgrid[0:n, 0:n] / n
    img = np.zeros((n, n, 3))
    cx, cy = 0.4, 0.5
    dx, dy = (x - cx), (y - cy)
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    iris_r = 0.30
    fib = 0.5 + 0.5 * np.sin(ang * 70 + np.sin(ang * 13) * 2) * np.sin(ang * 31 + 1.3)
    t = np.clip(r / iris_r, 0, 1)
    inner = srgb([170, 140, 60])
    outer = srgb([80, 76, 34])
    iris = inner[None, None] * (1 - t[..., None]) + outer[None, None] * t[..., None]
    iris = iris * (0.75 + 0.35 * fib[..., None])
    ring = smoothstep(0.75, 1.0, t)
    iris = iris * (1 - 0.8 * ring[..., None])
    sclera = srgb([46, 40, 26])
    img = np.where((r < iris_r)[..., None], iris, sclera[None, None])
    # a vertical slit pupil, softly edged
    pq = np.sqrt((dx / 0.032) ** 2 + (dy / 0.23) ** 2)
    pup = smoothstep(1.08, 0.92, pq)
    img = img * (1 - pup[..., None]) + srgb([6, 6, 5])[None, None] * pup[..., None]
    # teeth strip: ivory, yellower at the root
    tz = x > 0.84
    tcol = srgb([206, 188, 150])[None, None] * (1 - y[..., None]) + srgb([236, 228, 206])[None, None] * y[..., None]
    img = np.where(tz[..., None], tcol, img)
    im = bpy.data.images.new('nessie_eye', n, n, alpha=False)
    im.pixels.foreach_set(np.concatenate([img, np.ones((n, n, 1))], -1).ravel().astype(np.float32))
    im.filepath_raw = os.path.join(BUILD, 'nessie_eye.png')
    im.file_format = 'PNG'
    im.save()
    im.reload()
    return im


EYEIMG = eye_texture()
eyemat = bpy.data.materials.new('nessie_eye')
eyemat.use_nodes = True
T = NT(eyemat)
outn = T.n('ShaderNodeOutputMaterial')
bsdf = T.n('ShaderNodeBsdfPrincipled')
T.link(bsdf.outputs['BSDF'], outn.inputs['Surface'])
te = T.n('ShaderNodeTexImage', _image=EYEIMG)
T.link(te.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = 0.12


def eye_and_teeth():
    V, F, UV = [], [], []

    def add(verts, faces, uvs):
        b = len(V)
        V.extend(verts)
        UV.append(uvs)
        F.extend([[b + i for i in f] for f in faces])

    # eyeballs: spheres with the pole looking out, planar UVs on the iris disc
    for (E, d, r) in DZ.eyes:
        d = ns.nrm(d)
        e1 = ns.nrm(ns.HEAD_F - (ns.HEAD_F @ d) * d)
        e2 = np.cross(d, e1)
        if e2 @ ns.HEAD_U < 0:
            e2 = -e2
        nl, nm_ = 10, 16
        verts, uvs, faces = [], [], []
        for i in range(nl + 1):
            th = math.pi * i / nl
            for j in range(nm_):
                ph = 2 * math.pi * j / nm_
                p = d * math.cos(th) + (e1 * math.cos(ph) + e2 * math.sin(ph)) * math.sin(th)
                verts.append(E + p * r)
                uvs.append((0.4 + 0.4 * (p @ e1), 0.5 + 0.4 * (p @ e2)))
        for i in range(nl):
            for j in range(nm_):
                a, b2 = i * nm_ + j, i * nm_ + (j + 1) % nm_
                faces.append([a, a + nm_, b2 + nm_, b2])
        add(verts, faces, uvs)
    # teeth: slightly curved needles, rooted in the gum
    for (base, tipd, ln, rad) in DZ.teeth:
        tipd = ns.nrm(tipd)
        a1 = ns.nrm(np.cross(tipd, ns.HEAD_F)) if abs(tipd @ ns.HEAD_F) < 0.95 else ns.X
        a2 = np.cross(tipd, a1)
        rings = [(0.0, rad), (0.45, rad * 0.62), (0.8, rad * 0.3)]
        verts, uvs, faces = [], [], []
        k = 6
        for (s, rr) in rings:
            c = base + tipd * ln * s - ns.HEAD_F * ln * 0.12 * s * s
            for j in range(k):
                ph = 2 * math.pi * j / k
                verts.append(c + (a1 * math.cos(ph) + a2 * math.sin(ph)) * rr)
                uvs.append((0.88 + 0.08 * j / k, 0.05 + 0.85 * s))
        verts.append(base + tipd * ln - ns.HEAD_F * ln * 0.12)
        uvs.append((0.92, 0.97))
        for i in range(len(rings) - 1):
            for j in range(k):
                a, b2 = i * k + j, i * k + (j + 1) % k
                faces.append([a, b2, b2 + k, a + k])
        tip = len(verts) - 1
        for j in range(k):
            faces.append([(len(rings) - 1) * k + j, (len(rings) - 1) * k + (j + 1) % k, tip])
        add(verts, faces, uvs)
    o = mesh_obj('eyeteeth', np.array(V), F)
    me = o.data
    me.uv_layers.new(name='UV')
    allu = np.concatenate(UV)
    vi = np.zeros(len(me.loops), int)
    me.loops.foreach_get('vertex_index', vi)
    me.uv_layers['UV'].data.foreach_set('uv', allu[vi].ravel())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(eyemat)
    return o


ET = eye_and_teeth()
activate(LO, (ET,))
bpy.ops.object.join()
LO = bpy.context.view_layer.objects.active
LO.name = 'nessie'
LO.data.name = 'nessie'
log('validate (fixed something):', LO.data.validate(verbose=False))  # r12-nessie
log('mesh', len(LO.data.polygons), 'faces;', sum(len(p.vertices) - 2 for p in LO.data.polygons), 'tris')

# ------------------------------------------------------------------------------------------------ 5. the rig
A_TIP = 0.0
TAILS = list(np.linspace(A_TIP, A_HIPS, 5))          # tail3 tip .. tail0 start
NECKS = list(np.linspace(A_SHOULDER, TOT, 9))
HEAD_END = TOT + 0.58
# (name, arc start, arc end, parent); arcs grow toward the head
CHAIN = [('hips', A_MID, A_HIPS, 'root'), ('tail0', TAILS[4], TAILS[3], 'hips'), ('tail1', TAILS[3], TAILS[2], 'tail0'),
         ('tail2', TAILS[2], TAILS[1], 'tail1'), ('tail3', TAILS[1], TAILS[0], 'tail2'),
         ('body', A_MID, A_CHEST, 'root'), ('chest', A_CHEST, A_SHOULDER, 'body')]
for i in range(8):
    CHAIN.append((f'neck{i}', NECKS[i], NECKS[i + 1], 'chest' if i == 0 else f'neck{i - 1}'))
CHAIN.append(('head', TOT, HEAD_END, 'neck7'))


def spine_point(a):
    if a <= TOT:
        p, _, _ = DZ.frame_at(np.array([a]))
        return Vector(p[0])
    return Vector(DZ.joint + ns.HEAD_F * (a - TOT))


arm_d = bpy.data.armatures.new('nessie_rig')
ARM = bpy.data.objects.new('nessie_rig', arm_d)
sc.collection.objects.link(ARM)
activate(ARM)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm_d.edit_bones
root = eb.new('root')
mid = spine_point(A_MID)
root.head = mid
root.tail = mid + Vector((0, 0, 0.6))
root.align_roll(Vector((0, -1, 0)))
for (nm_, a0, a1, par) in CHAIN:
    b = eb.new(nm_)
    b.head = spine_point(a0)
    b.tail = spine_point(a1)
    d = (b.tail - b.head).normalized()
    b.align_roll(Vector((1, 0, 0)).cross(d))
    b.parent = eb[par]
    b.use_connect = False
FLIPB = {}
for k, f in DZ.flips.items():
    par = 'chest' if k[0] == 'F' else 'hips'
    n = len(f.pts)
    i_mid = int(np.searchsorted(f.arc, f.arc[-1] * 0.52))
    pts = [f.pts[int(np.searchsorted(f.arc, f.arc[-1] * 0.12))], f.pts[i_mid], f.pts[-1]]
    names = [f'flip{k}0', f'flip{k}1']
    for j in range(2):
        b = eb.new(names[j])
        b.head = Vector(pts[j])
        b.tail = Vector(pts[j + 1])
        d = (b.tail - b.head).normalized()
        up = Vector((0, 0, 1)) - d * d.z
        b.align_roll(up.normalized())
        b.parent = eb[par] if j == 0 else eb[names[0]]
    FLIPB[k] = (names, f.arc[-1] * 0.12, f.arc[i_mid], f.arc[-1])
bpy.ops.object.mode_set(mode='OBJECT')
log('rig', len(arm_d.bones), 'bones')

# weights
co = get_co(LO)
L = DZ.labels(co)
nv = len(co)
rel = co - DZ.joint
fpos = rel @ ns.HEAD_F
whead = smoothstep(0.05, -0.01, L['dh'] - L['ds'])
arc = np.where(whead > 0.5, np.maximum(L['arc'], TOT + np.maximum(fpos, -0.2)), L['arc'])
# eyes and teeth (the joined second material) ride the head
mi = np.zeros(len(LO.data.polygons), int)
LO.data.polygons.foreach_get('material_index', mi)
et_verts = np.unique([v for p in LO.data.polygons if p.material_index == 1 for v in p.vertices])
arc[et_verts] = TOT + 0.3
W = {}


def chain_weights(a):
    """partition of unity over the spine chain bones along the arc, soft at the joints"""
    names = ['tail3', 'tail2', 'tail1', 'tail0', 'hips', 'body', 'chest'] + [f'neck{i}' for i in range(8)] + ['head']
    bounds = [TAILS[0], TAILS[1], TAILS[2], TAILS[3], TAILS[4], A_MID, A_CHEST, A_SHOULDER] + NECKS[1:] + [HEAD_END + 9]
    # bone i spans [bounds[i], bounds[i+1]]
    out = {}
    lens = np.diff(bounds)
    for i, nmb in enumerate(names):
        a0, a1 = bounds[i], bounds[i + 1]
        bw0 = 0.35 * min(lens[i], lens[i - 1]) if i > 0 else 1e-3
        bw1 = 0.35 * min(lens[i], lens[i + 1]) if i + 1 < len(names) else 1e-3
        up_ = smoothstep(a0 - bw0, a0 + bw0, a) if i > 0 else np.ones_like(a)
        dn = 1 - smoothstep(a1 - bw1, a1 + bw1, a) if i + 1 < len(names) else np.ones_like(a)
        out[nmb] = up_ * dn
    return out


CW = chain_weights(arc)
dflip_all = {k: L['d' + k] for k in DZ.flips}
wf_tot = np.zeros(nv)
for k in DZ.flips:
    wk = smoothstep(0.06, -0.03, dflip_all[k] - L['dbody'])
    wk[et_verts] = 0
    names, a_root, a_mid, a_end = FLIPB[k]
    s = smoothstep(a_mid - 0.15, a_mid + 0.15, L['a' + k])
    W[names[0]] = wk * (1 - s)
    W[names[1]] = wk * s
    wf_tot += wk
wf_tot = np.clip(wf_tot, 0, 1)
for nmb, w in CW.items():
    W[nmb] = w * (1 - wf_tot)
# top four, normalised
names = list(W.keys())
M = np.stack([W[n] for n in names], 1)
idx = np.argsort(-M, axis=1)[:, :4]
keep = np.zeros_like(M)
np.put_along_axis(keep, idx, np.take_along_axis(M, idx, 1), 1)
keep /= np.maximum(keep.sum(1, keepdims=True), 1e-9)
for j, n in enumerate(names):
    g = LO.vertex_groups.new(name=n)
    nz = np.nonzero(keep[:, j] > 1e-4)[0]
    for i in nz:
        g.add([int(i)], float(keep[i, j]), 'REPLACE')
LO.parent = ARM
mod = LO.modifiers.new('rig', 'ARMATURE')
mod.object = ARM
log('weights done')

# ------------------------------------------------------------------------------------------------ 6. the clips
REST = {b.name: b.matrix_local.copy() for b in arm_d.bones}
PAR = {b.name: (b.parent.name if b.parent else None) for b in arm_d.bones}
NECK = [f'neck{i}' for i in range(8)]
TAIL = ['tail0', 'tail1', 'tail2', 'tail3']


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def q_local(pitch=0.0, twist=0.0, lat=0.0):
    """a bone-local rotation: pitch about local X (side), twist about Y (along), lateral about Z (dorsal)"""
    return Quaternion((1, 0, 0), pitch) @ Quaternion((0, 1, 0), twist) @ Quaternion((0, 0, 1), lat)


def write_action(name, frames, loop):
    """frames: list of {bone: (Quaternion, Vector loc)}"""
    act = bpy.data.actions.new(name)
    nk = len(frames)
    for b in frames[0]:
        qs, ls = [], []
        prev = None
        for fr in frames:
            q, l = fr[b]
            q = q.copy()
            if prev is not None and prev.dot(q) < 0:
                q.negate()
            prev = q
            qs.append(q)
            ls.append(l)
        for i in range(4):
            fc = act.fcurves.new(f'pose.bones["{b}"].rotation_quaternion', index=i, action_group=b)
            fc.keyframe_points.add(nk)
            fc.keyframe_points.foreach_set('co', [x for k in range(nk) for x in (k, qs[k][i])])
            fc.keyframe_points.foreach_set('interpolation', [1] * nk)
            fc.update()
        if b == 'root':
            for i in range(3):
                fc = act.fcurves.new(f'pose.bones["{b}"].location', index=i, action_group=b)
                fc.keyframe_points.add(nk)
                fc.keyframe_points.foreach_set('co', [x for k in range(nk) for x in (k, ls[k][i])])
                fc.keyframe_points.foreach_set('interpolation', [1] * nk)
                fc.update()
    act.use_fake_user = True
    act['loop'] = bool(loop)
    log('clip', name, nk, 'frames')
    return act


ALLB = [b.name for b in arm_d.bones]


def swim_pose(t, amp=1.0, flap=1.0, per=4.0):
    w = 2 * math.pi * t / per
    P = {b: [0.0, 0.0, 0.0] for b in ALLB}        # pitch, twist, lateral
    loc = Vector((0, 0, 0))
    # root: a slow bob and pitch, a touch of roll (root bone points up: its local Y is world Z)
    loc = Vector((0, 0, 0.035 * math.sin(w + 0.6)))     # bone-local: root's Y axis is up -> use z below
    P['root'] = [0.0, 0.012 * math.sin(w * 0.5), 0.0]
    # the S-wave: small in the body, growing down the tail (phase runs head -> tail)
    P['body'][2] = 0.012 * amp * math.sin(w)
    P['chest'][2] = 0.015 * amp * math.sin(w + 0.4)
    P['hips'][2] = -0.018 * amp * math.sin(w - 0.5)
    for i, b in enumerate(TAIL):
        P[b][2] = (0.05 + 0.035 * i) * amp * math.sin(w - 1.0 - 0.7 * i)
        P[b][0] = 0.02 * math.sin(w * 2 - i * 0.5)
    # the neck answers the body with a slow sway and a gentle nod; the head holds steady, looking about
    for i, b in enumerate(NECK):
        P[b][2] = 0.022 * amp * math.sin(w * 0.5 + 0.9 - 0.45 * i)
        P[b][0] = 0.012 * amp * math.sin(w - 0.5 * i)
    P['head'][2] = -0.07 * amp * math.sin(w * 0.5 + 0.9 - 3.6) + 0.08 * math.sin(w * 0.25)
    P['head'][0] = -0.04 * math.sin(w) + 0.03 * math.sin(w * 0.5 + 2)
    # four-flipper flight: fore and hind out of phase, the stroke feathered, the tips trailing
    for k in DZ.flips:
        s = 1 if k[1] == 'L' else -1
        ph = w * 2 + (0 if k[0] == 'F' else math.pi * 0.65)
        a = (0.30 if k[0] == 'F' else 0.24) * flap
        n0, n1 = f'flip{k}0', f'flip{k}1'
        P[n0][0] = a * math.sin(ph)
        P[n0][1] = s * 0.32 * flap * math.cos(ph)
        P[n0][2] = s * 0.10 * flap * math.cos(ph)
        P[n1][0] = a * 0.45 * math.sin(ph - 0.9)
        P[n1][1] = s * 0.12 * flap * math.cos(ph - 0.9)
    return P, loc


def to_frame(P, loc):
    fr = {}
    for b in ALLB:
        p, tw, la = P[b]
        fr[b] = (q_local(p, tw, la), Vector((0, 0, 0)))
    fr['root'] = (fr['root'][0], Vector((0, loc.z, 0)))    # root's local Y is world up
    return fr


def clip(name, dur, fn, loop):
    n = int(round(dur * FPS))
    frames = [to_frame(*fn(k / FPS)) for k in range(n + (0 if loop else 1))]
    if loop:
        frames.append(frames[0])
    return write_action(name, frames, loop)


def surface_pose(t):
    u = t / 3.5
    P, loc = swim_pose(t, amp=0.6, flap=1.3, per=3.5)
    # from a low, forward-reaching neck (still under) up into the swan pose, base first then the crown
    for i, b in enumerate(NECK):
        k = ease((u - 0.08 * i) / 0.55)
        P[b][0] += (0.16 - 0.012 * i) * (1 - k)
    P['head'][0] += 0.45 * (1 - ease((u - 0.35) / 0.4))
    P['root'][0] = 0.0
    loc = Vector((0, 0, loc.z - 0.12 * (1 - ease(u / 0.6))))
    # the shake: a quick decaying head-and-neck shudder to throw the water off
    if 0.62 < u < 0.95:
        v = (u - 0.62) / 0.33
        sh = math.sin(v * math.pi * 7) * (1 - v) * 0.22
        P['head'][1] += sh
        P['neck7'][1] += sh * 0.5
        P['neck6'][1] += sh * 0.25
    return P, loc


def look_pose(t):
    P, loc = swim_pose(t, amp=0.35, flap=0.5, per=3.0)
    w = 2 * math.pi * t / 3.0
    for i, b in enumerate(NECK):
        P[b][0] -= 0.018 + 0.006 * math.sin(w + i * 0.3)
    P['head'][0] -= 0.12 + 0.03 * math.sin(w * 2)
    P['head'][2] += 0.04 * math.sin(w)
    P['head'][1] += 0.06 * math.sin(w)            # a curious little tilt
    return P, loc


def dive_pose(t):
    u = t / 3.2
    P, loc = swim_pose(t, amp=0.8, flap=1.6, per=2.4)
    a = ease((u - 0.05) / 0.25) * 0.4               # a lift before the plunge
    k = ease((u - 0.25) / 0.6)
    for i, b in enumerate(NECK):
        P[b][0] += -0.02 * a + (0.11 + 0.012 * i) * k
    P['head'][0] += -0.15 * a + 0.5 * k
    P['root'][0] = 0.22 * k
    # the back humps and tips nose down; the tail comes up last
    P['chest'][0] += 0.08 * k
    P['body'][0] += 0.05 * k
    for i, b in enumerate(TAIL):
        P[b][0] += 0.12 * ease((u - 0.55) / 0.4)
    return P, loc


ad = ARM.animation_data_create()
ACTS = [clip('swim', 4.0, swim_pose, True), clip('surface', 3.5, surface_pose, False),
        clip('look', 3.0, look_pose, True), clip('dive', 3.2, dive_pose, False)]
# the root of the dive also pitches the whole animal nose down (as a rotation of the root bone)
for b in arm_d.bones:
    ARM.pose.bones[b.name].rotation_mode = 'QUATERNION'

# ------------------------------------------------------------------------------------------------ 7. export
def export_glb(path, objs, anim=True):
    activate(objs[0], objs[1:])
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
        export_animations=anim, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_optimize_animation_size=True, export_def_bones=False, export_skins=anim, export_all_influences=False,
        export_image_format='WEBP', export_image_quality=90, export_texcoords=True, export_normals=True,
        export_tangents=False, export_materials='EXPORT', export_extras=False, export_cameras=False,
        export_lights=False, export_morph=False)
    log('EXPORTED', path, os.path.getsize(path) // 1024, 'KB')


ad.action = None
for a in ACTS:
    tr = ad.nla_tracks.new()
    tr.name = a.name
    tr.strips.new(a.name, 0, a)
    tr.mute = True
export_glb(OUT, [ARM, LO])

# a static copy for the review page: posed (swim, frame 0), the rig applied
for tr in ad.nla_tracks:
    tr.mute = True
ad.action = ACTS[0]
sc.frame_set(0)
dg = bpy.context.evaluated_depsgraph_get()
st_me = bpy.data.meshes.new_from_object(LO.evaluated_get(dg))
ST = bpy.data.objects.new('nessie_static', st_me)
sc.collection.objects.link(ST)
ST.matrix_world = LO.matrix_world.copy()
ad.action = None
export_glb(os.path.join(BUILD, 'nessie_static.glb'), [ST], anim=False)
log('done')
