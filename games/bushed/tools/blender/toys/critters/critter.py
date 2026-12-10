"""r12-toys2: FEARSOME CRITTERS, BUSHED BOBBLERS series 2: the cryptids of Kettle Lake as Gacha Garage faceted toys.

Ten figures (nine and a secret), one per major cryptid in the game, each recognisably that critter (the game's own
models and the Book of Cryptids: src/creatures/**, src/world/reserve/nessie.ts, src/ui/bookofcryptids/bestiary.ts)
made cute and collectible, each with one small toy gimmick on its own node (the game plays it: src/game/blindbox/
critters.ts):

    hodag       NOD     the big grinning head on a spring            mud wallow
    squonk      ROCK    the whole sad squonk rocks in its tear puddle  fir-wood moss
    agropelter  THROW   the long arm and its dead branch swing        broken snag
    teakettler  SWIVEL  the head turns to look back over its shoulder  campsite ground, a steam puff
    wasset      POP     it pops up out of its snow hole              snow drift
    hoopsnake   SPIN    the hoop rolls round its axle peg            the steep bank
    hound       WAG     the tail wags (it has stolen the axe handle)  the chopping block
    gouger      ORBIT   it walks round its own little hill            the knoll
    nessie      NOD     the long neck bobs                           Lac des Brumes
    hidebehind  PEEK    slides out from behind the spruce; GLOW-in-the-dark vinyl (the secret)

Built like the series-1 bobbleheads (../bobblers/bobble.py) with the copied GG toy lib (../lib: fig.py, facet.py,
paint.py, face.py): lofts through superellipse sections, chamfered boxes and slabs; a faceted game mesh per part
(~1000-1700 tris a figure, 1900 for the secret), flat shaded, one hand-painted 2048 atlas (brush strokes that follow
the form, natural fur / scale / skin under them, facet rims, rubbed wear, the sculpt's AO and cavity baked in) and a
hand-brushed ink face (lib/face.py). The name on the plinth is printed in a real typeface (Barlow Condensed, OFL),
never a pixel font (art direction v7).

    blender -b -P tools/blender/toys/critters/critter.py -- <id> [--preview] [--fast] [--repaint]

Toy millimetres, the figure faces -Y, Z up, the plinth's foot at Z 0. Exported in metres for the game as two nodes,
toy2_<id>_body (plinth, terrain, everything still) and toy2_<id>_mov (the gimmick's part, its origin on the pivot):
_build/critters/<id>_game.glb (1024 atlas) and <id>_full.glb (the 2048 atlas, for review).
"""
import math
import os
import sys

os.environ.setdefault('GG_FACET', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import numpy as np  # noqa: E402

import tk  # noqa: E402  (bpy first)
import facet  # noqa: E402
from fig import Fig  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
import bpy  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FID = [a for a in ARGS if not a.startswith('--')][0]
SCALE = float(os.environ.get('BOBBLE_SCALE', 0.00165))  # metres per toy mm (series 1's scale: a 70 mm toy is ~11 cm)
FONTS = os.path.join(HERE, 'fonts')
SECRET = FID == 'hidebehind'

tk.reset()
facet.OVERFLOW = True
F = Fig('critters', FID, budget=1900 if SECRET else 1700)

NAMES = {'hodag': 'HODAG', 'squonk': 'SQUONK', 'agropelter': 'AGROPELTER', 'teakettler': 'TEAKETTLER', 'wasset': 'SNOW WASSET',
         'hoopsnake': 'HOOP SNAKE', 'hound': 'AXEHANDLE HOUND', 'gouger': 'SIDEHILL GOUGER', 'nessie': 'NESSIE', 'hidebehind': 'HIDEBEHIND'}
NUM = {k: i + 1 for i, k in enumerate(NAMES)}

# ------------------------------------------------------------------ helpers (toy mm)
STATIC, MOV = [], []      # (low, [highs]) per group: STATIC = plinth, terrain and the still parts; MOV = the gimmick's part
PIV = [0.0, 0.0, 0.0]     # the gimmick's pivot
BH = 5.6                  # the plinth's height
DIM = [30.0, 26.0]        # the plinth's footprint (set per figure)


def R(c, w, ht, hb=None, e=2.6, **kw):
    d = {'c': tuple(float(v) for v in c), 'w': w, 'ht': ht, 'hb': ht if hb is None else hb, 'e': e}
    d.update(kw)
    return d


def add(group, lo, hi):
    group.append((lo, hi if isinstance(hi, list) else [hi]))


def loftp(name, rings, up=(0, 0, 1), n=14, tris=120, region='body', hi=2, cap0='round', cap1='round', sculpt=None):
    cage = tk.loft(name, rings, n=n, up=up, cap0=cap0, cap1=cap1)
    lo, h = tk.lowhigh(cage, name, lo=1, hi=hi, sculpt=sculpt, region=region)
    tk.decimate(lo, tris)
    return lo, h


def tubep(name, pts, radii, n=8, tris=40, region='body', cap0='round', cap1='round', squash=1.0, up=(0, 0, 1), e=2.2, closed=False):
    cage = tk.tube(name, [tuple(p) for p in pts], radii, n=n, cap0=cap0, cap1=cap1, squash=squash, up=up, e=e, closed=closed)
    lo, h = tk.lowhigh(cage, name, lo=1, hi=2, region=region)
    tk.decimate(lo, tris)
    return lo, h


def box(name, size, c, bevel=0.8, region='body', tris=None, segs=1):
    hi = tk.rbox(name + '_hi', size, c, bevel=bevel, segs=3)
    if isinstance(region, str):
        tk.set_region(hi, region)
    else:
        tk.regions(hi, region[0], region[1])
    lo = tk.rbox(name, size, c, bevel=bevel, segs=segs)
    if tris:
        tk.decimate(lo, tris)
    return lo, hi


def slabp(name, outline, depth, plane='XZ', at=0.0, bevel=0.4, region='body', ops=()):
    """an extruded outline (lo: one bevel segment, hi: two), then ops: ('move', d) / ('rot', deg, axis, pivot)"""
    lo = tk.slab(name, outline, depth, plane=plane, at=at, bevel=bevel, segs=1)
    hi = tk.slab(name + '_hi', outline, depth, plane=plane, at=at, bevel=bevel, segs=2)
    for o in (lo, hi):
        for op in ops:
            if op[0] == 'move':
                tk.move(o, op[1])
            elif op[0] == 'rot':
                tk.rotate(o, op[1], op[2], pivot=op[3])
    tk.set_region(hi, region) if isinstance(region, str) else tk.regions(hi, region[0], region[1])
    return lo, hi


def lumps(name, centres, r, region, tris_each=22, squash=(1.0, 0.8, 0.8)):
    """carved tufts / warts / pebbles: chunky faceted lumps (a low icosphere each)"""
    import bmesh
    los, his = [], []
    for i, (c, s) in enumerate(centres):
        for nm, sub in ((f'{name}{i}', 1), (f'{name}{i}_hi', 2)):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r * s)
            o = tk.from_bm(nm, bm)
            tk.scale(o, squash)
            tk.move(o, c)
            (his if nm.endswith('_hi') else los).append(o)
    for h in his:
        tk.set_region(h, region)
    lo = tk.join(los, name)
    if tris_each < 80:
        tk.decimate(lo, tris_each * len(centres))
    lo['facet'] = 1
    return lo, his


def noise3(V, k=0.6, f=0.55, seed=1):
    """a cheap smooth 3D noise (sum of sines), about -1..1"""
    rng = np.random.default_rng(seed)
    out = np.zeros(len(V))
    for i in range(4):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        out += np.sin(V @ d * f * (1.7 ** i) + rng.uniform(0, 6.3)) / (1.6 ** i)
    return out * k


def rough(k=0.6, f=0.55, seed=1, zmin=None):
    """a sculpt: displace the high mesh along its normals by noise (terrain, bark, rock)"""
    def fn(h):
        V = tk.verts(h)
        N = tk.vnormals(h)
        d = noise3(V, k, f, seed)
        if zmin is not None:
            d = d * np.clip((V[:, 2] - zmin) / 1.5, 0, 1)
        tk.set_verts(h, V + N * d[:, None])
    return fn


def plinth(w, d):
    """the chamfered vinyl plinth: deep spruce-green lacquer, the name printed on its front"""
    DIM[0], DIM[1] = w, d
    b0, b0h = box('plinth', (w, d, BH), (0, 0, BH / 2), bevel=1.2, region=('base', [('plate', lambda C, N: N[:, 1] < -0.7)]))
    add(STATIC, b0, b0h)


def mound(name, w, d, h, region, z=None, cx=0.0, cy=0.0, e=2.8, tris=90, k=(0.95, 0.74), sculpt=None, n=16):
    """the terrain topper on the plinth: a low lofted mound (flat foot, domed top)"""
    z = BH - 0.2 if z is None else z
    rings = [R((cx, cy, z), w, d / 2, e=e), R((cx, cy, z + h * 0.55), w * k[0], d / 2 * k[0], e=e),
             R((cx, cy, z + h), w * k[1], d / 2 * k[1], e=e)]
    return loftp(name, rings, up=(0, -1, 0), n=n, tris=tris, region=region, cap0='flat', cap1='round', sculpt=sculpt)


def surf_z(objs, x, y, z0=80.0):
    """the top surface's z at (x, y): a ray straight down"""
    for o in objs:
        bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
        hit = bvh.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)))
        if hit[0] is not None:
            return hit[0].z
    return None


def surf_y(o, x, z, y0=-60.0):
    bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    hit = bvh.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))
    return hit[0].y if hit[0] is not None else None


def teeth_row(name, x0, x1, n, zroot, h, region='tooth', sink=1.0, depth=1.2):
    """a row of chunky triangular teeth across x (x0 -> x1) in the XZ plane, h > 0 up, h < 0 down (GG's wani teeth)"""
    L = (x1 - x0) / n
    s_ = 1 if h > 0 else -1

    def outline():
        pts = []
        for i in range(n):
            a, b = x0 + i * L, x0 + (i + 1) * L
            hh = h * (1.0, 0.8, 1.1, 0.85, 1.05, 0.9)[i % 6]
            pts += [(a, zroot), ((a + b) / 2, zroot + hh)]
        pts.append((x1, zroot))
        pts += [(x1, zroot - s_ * sink), (x0, zroot - s_ * sink)]
        return pts[::-1] if s_ < 0 else pts
    lo = tk.slab(name, outline(), depth, plane='XZ', at=0, bevel=0, segs=0)
    hi = tk.slab(name + '_hi', outline(), depth + 0.2, plane='XZ', at=0, bevel=0.3, segs=2)
    tk.set_region(hi, region)
    return lo, hi


def wrap_front(objs, target, lift=0.3):
    """bend pieces built in the XZ plane at y = 0 onto the target's front surface (each vertex to the surface's y)"""
    bvh = BVHTree.FromObject(target, bpy.context.evaluated_depsgraph_get())
    for o in objs:
        V = tk.verts(o)
        ys = []
        for x, _, z in V:
            hit = bvh.ray_cast(Vector((x, -80.0, z)), Vector((0, 1, 0)))
            ys.append(hit[0].y if hit[0] is not None else 0.0)
        V[:, 1] = V[:, 1] + np.array(ys) - lift
        tk.set_verts(o, V)


def brick_body(G, group, s=1.0, torso='hide', legs='hide2', arm='hide', hand='hide2', pose=None, sit=False, legs_on=True,
               x0=0.0, y0=0.0, shx=None):
    """r12-toys2 (the owner: "no belly, more lego body"): a toy-brick figure's body standing on z = G (the same
    generic minifigure build as series 1, tools/blender/toys/bobblers/bobble.py): two blocky legs with the feet moulded
    on, a straight hip block, a flat-fronted trapezoid torso, round-ish arms bent at the elbow, C-grip hands. No studs,
    no logos. torso / legs / arm / hand: regions (a name, or (name, rules)); pose: {side: (elbow, wrist)} relative to the
    shoulder, a side left out gets no arm (a gimmick arm built by the caller); sit: the legs out in front (sitting on a
    ledge at G + the leg's length); legs_on False: no legs (in a hole). Returns dict(neck, T0, T1, TW0, TW1, TD, hands,
    shoulders)."""
    LEG_H, HIP_H = 11.0 * s, 2.6 * s
    TW0, TW1, TD = 15.6 * s, 11.6 * s, 8.0 * s
    T0 = G + LEG_H + HIP_H
    T1 = G + 25.4 * s
    neck = G + 27.0 * s

    def blk(name, rings, region, tris, n=12):
        return loftp(name, rings, up=(0, -1, 0), n=n, tris=tris, region=region, cap0='flat', cap1='flat')
    tr = [R((x0, y0, T0), TW0, TD / 2, e=8.0), R((x0, y0, T0 + 0.5 * s), TW0 - 0.1, TD / 2, e=8.0),
          R((x0, y0, T1 - 0.6 * s), TW1 + 0.15, TD / 2, e=8.0), R((x0, y0, T1), TW1, TD / 2 - 0.1, e=7.0)]
    add(group, *blk('torso', tr, torso, 104, n=16))
    add(group, *blk('neckstub', [R((x0, y0, T1 - 0.2), 5.0 * s, 2.5 * s, e=2.2), R((x0, y0, neck), 4.6 * s, 2.3 * s, e=2.2)], arm, 24, n=10))
    add(group, *blk('hips', [R((x0, y0, G + LEG_H - 0.4), TW0 - 0.4, TD / 2 - 0.4, e=8.0), R((x0, y0, T0 + 0.2), TW0 - 0.4, TD / 2 - 0.4, e=8.0)], legs, 36))
    if legs_on:
        lw, ld = TW0 / 2 - 0.5, TD - 1.4
        for sx in (1, -1):
            x = x0 + sx * (TW0 / 4 + 0.05)
            if not sit:
                lg = blk(f'leg{sx}', [R((x, y0, G + 1.6 * s), lw, ld / 2, e=8.0), R((x, y0, G + LEG_H - 0.8 * s), lw, ld / 2, e=8.0),
                                      R((x, y0, G + LEG_H), lw - 0.3, ld / 2 - 0.3, e=6.0)], legs, 40)
                ft = box(f'lfoot{sx}', (lw, 8.6 * s, 2.4 * s), (x, y0 + ld / 2 - 4.3 * s, G + 1.2 * s), bevel=0.6, region=hand)
            else:  # sitting: the thighs straight out in front at hip height, the shins hanging down to G
                hz = G + LEG_H - 3.2 * s
                lg = loftp(f'leg{sx}', [R((x, y0 + ld / 2 - 0.4, hz), lw, 3.0 * s, e=8.0), R((x, y0 - ld / 2 - 2.6 * s, hz), lw, 3.0 * s, e=8.0)],
                           up=(0, 0, 1), n=12, tris=30, region=legs, cap0='flat', cap1='flat')
                ys = y0 - ld / 2 + 0.2 * s   # the knee: the shin's front flush with the thigh's
                sh_ = blk(f'shin{sx}', [R((x, ys, G + 2.0 * s), lw, 3.0 * s, e=8.0), R((x, ys, hz + 1.0 * s), lw, 3.0 * s, e=8.0)], legs, 30)
                add(group, *sh_)
                ft = box(f'lfoot{sx}', (lw, 7.8 * s, 2.4 * s), (x, ys - 1.6 * s, G + 1.2 * s), bevel=0.6, region=hand)
            add(group, *lg)
            add(group, *ft)
    SHX = TW1 / 2 + 1.9 * s if shx is None else shx
    hands, shoulders = {}, {}
    for sx in (1, -1):
        S = np.array((x0 + sx * SHX, y0 + 0.2 * s, T1 - 2.2 * s))
        shoulders[sx] = S
        if not pose or sx not in pose:
            continue
        e, w = (np.array(v) for v in pose[sx])
        E, W = S + e * s, S + w * s
        hands[sx] = brick_arm(group, f'arm{sx}', S, E, W, s, arm, hand)
    return dict(neck=neck, T0=T0, T1=T1, TW0=TW0, TW1=TW1, TD=TD, hands=hands, shoulders=shoulders)


def brick_arm(group, name, S, E, W, s, arm, hand, hr=2.1):
    """one toy-figure arm (shoulder S, elbow E, wrist W) with its C-grip hand (the bore across the forearm); returns the
    hand's centre"""
    S, E, W = (np.asarray(v, float) for v in (S, E, W))
    a = tubep(name, [tuple(S + np.array((0, 0, 1.2 * s))), tuple(S), tuple(E), tuple(W)], [2.2 * s, 2.2 * s, 2.1 * s, 1.9 * s],
              n=8, tris=44, region=arm, cap0='round', cap1='flat', squash=0.9)
    d = (W - E) / np.linalg.norm(W - E)
    g_ = np.cross(d, (1.0, 0.0, 0.0))
    g_ = g_ / max(np.linalg.norm(g_), 1e-6)
    Hc = W + d * 1.7 * s
    hd = tubep(name + '_h', [tuple(Hc - g_ * 1.1 * s), tuple(Hc + g_ * 1.1 * s)], hr * s, n=8, tris=24, region=hand, cap0='flat', cap1='flat')
    wr = tubep(name + '_w', [tuple(W - d * 0.6), tuple(W + d * 1.0 * s)], 1.1 * s, n=6, tris=12, region=hand, cap0='flat', cap1='flat')
    add(group, tk.join([a[0], hd[0], wr[0]], name), [a[1], hd[1], wr[1]])
    return Hc


def shift_since(group, i0, d):
    """move every part added to `group` since index i0 by d"""
    for lo, his in group[i0:]:
        tk.move(lo, d)
        for h in his:
            tk.move(h, d)


BRICK_POSE = {  # (elbow, wrist) relative to the shoulder, as series 1
    'down': {1: ((1.2, -0.4, -6.4), (1.0, -4.6, -9.6)), -1: ((-1.2, -0.4, -6.4), (-1.0, -4.6, -9.6))},
    'front': {1: ((1.0, -0.6, -6.0), (-0.6, -6.4, -7.6)), -1: ((-1.0, -0.6, -6.0), (0.6, -6.4, -7.6))},
    'up': {1: ((2.6, -0.6, 4.0), (2.2, -1.6, 9.6)), -1: ((-2.6, -0.6, 4.0), (-2.2, -1.6, 9.6))},
}


def interp_ring(rings, y, key):
    ys = [r['c'][1] for r in rings]
    order = np.argsort(ys)
    return float(np.interp(y, np.array(ys)[order], np.array([r[key] if key != 'z' else r['c'][2] for r in rings])[order]))


# ================================================================== the figures
def build_hodag():
    """THE HODAG: a squat, frog-wide bull of a lizard with a grin full of teeth, two bull's horns, keeled bone plates
    down the back, a three-bladed spear on its tail and a yellow throat sac. Its big head nods on a spring."""
    plinth(32, 30)
    G = BH + 1.5
    mud, mudh = mound('mud', 31.0, 29.0, 1.9, ('mud', [('puddle', lambda C, N: ((C[:, 0] + 8.5) ** 2 / 26 + (C[:, 1] + 9.5) ** 2 / 10 < 1) & (N[:, 2] > 0.7))]),
                      sculpt=rough(0.35, 0.7, 3, zmin=BH + 0.3))
    add(STATIC, mud, mudh)
    body = [R((0, -2.0, G + 8.0), 17, 6.2, 5.8), R((0, 3.0, G + 8.6), 22.5, 7.4, 6.8), R((0, 8.5, G + 8.2), 20.5, 6.8, 6.2),
            R((0, 12.6, G + 7.0), 12.5, 4.6, 4.2)]
    b, bh = loftp('body', body, up=(0, 0, 1), n=16, tris=300, region=('hide', [('belly', lambda C, N: N[:, 2] < -0.5)]))
    add(STATIC, b, bh)
    for sx in (1, -1):
        for y, k in ((-0.6, 1.0), (9.6, 1.06)):
            pts = [(sx * 7.6, y, G + 7.2), (sx * 11.4, y - 0.4, G + 4.6), (sx * 12.5, y - 0.9, G + 2.1)]
            lg, lgh = tubep(f'leg{sx}{int(y)}', pts, [3.7 * k, 3.1 * k, 2.6 * k], n=8, tris=44, region='hide')
            ft, fth = box(f'foot{sx}{int(y)}', (5.6, 6.0, 2.4), (sx * 12.7, y - 1.7, G + 1.2), bevel=0.9, region='hide')
            cl = [box(f'claw{sx}{int(y)}{j}', (1.1, 1.8, 1.1), (sx * 12.7 + (j - 1) * 1.9, y - 5.1, G + 0.6), bevel=0.35, region='claw') for j in range(3)]
            add(STATIC, tk.join([lg, ft] + [c[0] for c in cl], f'leg{sx}{int(y)}'), [lgh, fth] + [c[1] for c in cl])
    # the tail: back off the rump and curled up over it like a scorpion's, the bone spear on the end pointing forward
    tp = [(0, 11.6, G + 7.4), (0, 15.4, G + 7.6), (0, 17.6, G + 10.8), (0, 16.6, G + 15.2), (0, 13.6, G + 17.4)]
    t, th = tubep('tail', tp, [4.2, 3.4, 2.7, 2.1, 1.5], n=8, tris=80, up=(1, 0, 0), region=('hide', [('belly', lambda C, N: (N[:, 1] < -0.5) & (C[:, 2] < G + 14))]))
    add(STATIC, t, th)
    d = np.array(tp[-1]) - np.array(tp[-2])
    d /= np.linalg.norm(d)
    e0 = np.array(tp[-1])
    s1, s1h = tubep('spear', [tuple(e0 - d * 0.6), tuple(e0 + d * 2.4), tuple(e0 + d * 6.2)], [1.0, 2.6, 0.12], n=4, tris=16, region='bone', cap0='round', cap1='point', e=1.6)
    add(STATIC, s1, s1h)
    # keeled bone plates down the back and the tail's root
    los, his = [], []
    for i, y in enumerate((0.6, 4.0, 7.4, 10.6)):
        zt = interp_ring(body, y, 'z') + interp_ring(body, y, 'ht') - 0.9
        hgt = (3.6, 4.4, 4.2, 3.2)[i]
        o = [(y - 2.2, zt - 0.6), (y + 2.2, zt - 0.6), (y + 1.0, zt + hgt * 0.7), (y - 0.4, zt + hgt)]
        lo, hi = slabp(f'plate{i}', o, 1.5, plane='YZ', at=0.0, bevel=0.35, region='bone')
        los.append(lo)
        his.append(hi)
    add(STATIC, tk.join(los, 'plates'), his)
    # ---- the head (the nodding part): skull, jaw line, teeth, horns, the eye bumps
    PIV[:] = [0.0, -3.0, G + 10.8]
    hr = [R((0, -2.0, G + 11.6), 15, 5.2, 5.0), R((0, -6.6, G + 12.6), 24, 7.6, 7.2), R((0, -11.4, G + 12.8), 25, 7.4, 6.8),
          R((0, -15.8, G + 12.2), 21.5, 6.0, 5.6), R((0, -18.6, G + 11.6), 15.5, 4.6, 4.2)]
    MZ = G + 10.9   # the mouth line

    hd, hdh = loftp('head', hr, up=(0, 0, 1), n=16, tris=330,
                    region=('hide', [('throat', lambda C, N: (N[:, 2] < -0.3) & (C[:, 1] < -4.0)),
                                     ('mouth', lambda C, N: (np.abs(C[:, 2] - MZ) < 1.25) & (C[:, 1] < -7.5) & (N[:, 1] < -0.05))]))
    add(MOV, hd, hdh)
    up_t = teeth_row('teeth_up', -9.0, 9.0, 9, MZ + 1.0, -1.9)
    lo_t = teeth_row('teeth_lo', -8.0, 8.0, 8, MZ - 1.0, 1.6)
    wrap_front([up_t[0], up_t[1], lo_t[0], lo_t[1]], hdh, lift=0.25)
    add(MOV, tk.join([up_t[0], lo_t[0]], 'teeth'), [up_t[1], lo_t[1]])
    for sx in (1, -1):
        hp = [(sx * 9.0, -8.4, G + 17.4), (sx * 14.2, -8.8, G + 18.4), (sx * 17.6, -11.0, G + 20.6), (sx * 18.0, -14.2, G + 24.0)]
        hn, hnh = tubep(f'horn{sx}', hp, [2.8, 2.2, 1.5, 0.4], n=8, tris=44, region='horn', cap1='point')
        add(MOV, hn, hnh)
        eb, ebh = lumps(f'eyebump{sx}', [((sx * 6.4, -13.6, G + 18.4), 1.0)], 2.6, 'hide', tris_each=24, squash=(1.0, 0.9, 0.7))
        add(MOV, eb, ebh)
        nos, nosh = lumps(f'nostril{sx}', [((sx * 3.2, -19.6, G + 14.6), 1.0)], 1.2, 'hide', tris_each=12, squash=(1.0, 0.9, 0.7))
        add(MOV, nos, nosh)
    return G


def paint_hodag(P, sh, pt, face):
    HIDE = pt.ramp('#4e5a34', 7, shift=0.07)
    P.fill('hide', HIDE, tone=sh, base=0.0, brush='skin', tex='skin')
    who, d = P.dabs(P.region('hide'), size=1.6, spacing=2.6, seed=11)  # darker warty blotches
    P.fill(P.region('hide') & (who >= 0) & (who % 3 == 0) & (d < 0.8), pt.ramp('#3a4228', 7, shift=0.07), tone=sh, base=-0.1, brush=False)
    P.fill('belly', pt.ramp('#b4a25a', 7, shift=0.06), tone=sh, base=0.15, brush='skin', tex='skin')
    P.fill('throat', pt.ramp('#e8c23a', 7, shift=0.06), tone=sh, base=0.2, brush='skin', tex='skin')
    P.fill('mouth', pt.ramp('#5a1e1c', 6), tone=sh, base=-0.4, brush=False)
    P.fill('tooth', pt.ramp('#f0e6c8', 6, light=0.5), tone=sh, base=0.35, brush=False)
    for r_ in ('horn', 'bone', 'claw'):
        P.fill(r_, pt.ramp('#e6d8b0', 7, shift=0.05), tone=sh, base=0.2, brush={'preset': 'shell', 'flow': 'along', 'axis': (0, 0, 1)})
    hm = P.region('horn')  # the horns darken to tips
    P.fill(hm & (P.Z > BH + 1.5 + 23.0), pt.ramp('#4a3a2a', 6), tone=sh, base=0.0, brush=False)
    P.fill('mud', pt.ramp('#5a4632', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'skin', 'L': 3.0})
    P.fill('puddle', pt.ramp('#3a4a48', 6, light=0.6), tone=sh, base=0.25, brush='gloss')
    G = BH + 1.5
    fc = face.Face(P, c=(0, -17.0, G + 15.6), axis=(0, -0.55, 0.83), where=P.region('hide'), seed=7)
    fc.species('croc')
    for sx in (1, -1):  # the beady eyes on their bumps (slit, amber)
        fe = face.Face(P, c=(sx * 6.4, -15.4, G + 19.0), axis=(sx * 0.25, -0.75, 0.6), where=P.region('hide'), seed=8 + sx)
        fe.species('croc')
        fe.dot(0, 0, 1.15, 1.0)
    fc.brows('angry', spread=12.8, dy=3.6, w=3.4, weight=0.55)
    for sx in (1, -1):  # nostrils
        fn = face.Face(P, c=(sx * 3.2, -20.3, G + 15.0), axis=(0, -0.6, 0.8), where=P.region('hide'), seed=3)
        fn.dot(0, 0, 0.45, 0.38)
    P.lines(['hide', 'throat', 'belly'], ['mouth', 'tooth', 'horn', 'bone'], step=1)


def build_nessie():
    """NESSIE OF LAC DES BRUMES: a long-necked lake sturgeon. Two humps of her back out of the lake, the tail tip curling
    up behind, her neck rising out of the front hump to a shovel snout with four barbels; ivory scutes down the neck
    and the back. The neck bobs on a spring at the waterline."""
    plinth(30, 30)
    W = BH + 2.2   # the waterline
    wat, wath = mound('lake', 29.4, 29.4, 2.4, ('water', [('foam', lambda C, N: noise3(C, 1.0, 0.9, 5) > 0.95)]),
                      sculpt=rough(0.22, 1.1, 5, zmin=BH + 0.6))
    add(STATIC, wat, wath)
    # the humps: one body loft dipping in and out of the water (the parts under it are cut away)
    hp = [(0.0, 14.4, W - 3.0), (0.0, 11.4, W + 3.0), (0.0, 7.4, W + 4.6), (0.0, 3.8, W + 1.2), (0.0, 1.4, W - 0.8),
          (0.0, -1.8, W + 3.6), (0.0, -5.2, W + 5.4), (0.0, -9.0, W + 3.2), (0.0, -11.0, W - 2.0)]
    rr = [3.4, 5.0, 5.8, 5.0, 4.0, 6.0, 6.8, 6.0, 4.6]
    rings = [R(p, rr[i] * 2.1, rr[i] * 0.95, rr[i] * 0.9, e=2.4) for i, p in enumerate(hp)]
    cage = tk.loft('humps', rings, n=14, up=(0, 0, 1), cap0='round', cap1='round')
    tk.bisect(cage, (0, 0, W - 0.5), (0, 0, 1), keep='+', fill=False)
    lo, hi = tk.lowhigh(cage, 'humps', lo=1, hi=2, region=('hide', [('belly', lambda C, N: N[:, 2] < -0.2)]))
    tk.decimate(lo, 260)
    add(STATIC, lo, hi)
    # the tail tip out of the water behind, a rounded fluke
    tl, tlh = tubep('tail', [(4.6, 9.6, W - 1.0), (7.8, 11.6, W + 1.4), (10.4, 11.8, W + 3.2), (12.2, 10.6, W + 4.0)],
                    [2.6, 2.0, 1.5, 0.9], n=8, tris=40, region='hide')
    fk, fkh = slabp('fluke', [(11.4, 10.4), (13.4, 12.4), (15.0, 11.6), (14.0, 10.4), (15.0, 9.0), (13.4, 8.4)], 1.0, plane='XY', at=W + 4.0, bevel=0.35, region='fin')
    add(STATIC, tk.join([tl, fk], 'tail'), [tlh, fkh])
    fl = [(4.6, -3.6), (9.8, -5.8), (11.8, -4.0), (9.4, -2.0), (5.4, -1.4)]
    for sx in (1, -1):  # front flippers at the waterline, paddling
        f_, fh_ = slabp(f'flipper{sx}', [(sx * x, y) for x, y in (fl if sx > 0 else fl[::-1])], 1.2, plane='XY', at=W + 0.4, bevel=0.4, region='fin')
        add(STATIC, f_, fh_)
    # scutes along the back of the humps
    sc = []
    for y in (12.4, 10.0, 7.4, 4.8, -0.6, -3.4, -6.2, -8.8):
        z = surf_z([hi], 0.0, y)
        if z:
            sc.append(((0.0, y, z + 0.2), 1.0))
    s_lo, s_hi = lumps('scutes', sc, 1.2, 'scute', tris_each=14, squash=(0.8, 1.2, 0.8))
    add(STATIC, s_lo, s_hi)
    # ---- the neck and head (the bobbing part): a thick S of a neck out of the front hump, a big friendly sturgeon head
    PIV[:] = [0.0, -6.0, W + 3.4]
    npts = [(0.0, -5.6, W + 1.6), (0.0, -6.8, W + 7.0), (0.0, -5.0, W + 12.8), (0.0, -2.8, W + 18.0), (0.0, -3.0, W + 22.6), (0.0, -5.4, W + 25.8)]
    nr = [5.4, 4.3, 3.6, 3.2, 3.0, 3.1]
    rings = [R(p, nr[i] * 2.0, nr[i], nr[i], e=2.3) for i, p in enumerate(npts)]
    nk, nkh = loftp('neck', rings, up=(0, -1, 0), n=12, tris=180, cap0='round', cap1='round',
                    region=('hide', [('belly', lambda C, N: (N[:, 1] < -0.45) & (C[:, 2] < W + 24.0))]))
    add(MOV, nk, nkh)
    hr = [R((0, -3.6, W + 27.0), 7.6, 3.6, 3.8), R((0, -6.8, W + 27.6), 9.6, 4.2, 4.0), R((0, -10.4, W + 27.2), 8.8, 3.4, 3.4),
          R((0, -13.4, W + 26.4), 7.0, 2.4, 2.6, e=2.8), R((0, -14.8, W + 26.0), 4.8, 1.6, 1.8, e=2.6)]
    hd, hdh = loftp('head', hr, up=(0, 0, 1), n=14, tris=190, region=('hide', [('belly', lambda C, N: N[:, 2] < -0.5)]))
    add(MOV, hd, hdh)
    sc = []
    for k in range(5):  # scutes down the back of the neck
        z = W + 6.0 + k * 3.8
        y = float(np.interp(z, [p[2] for p in npts], [p[1] for p in npts])) + float(np.interp(z, [p[2] for p in npts], nr)) - 0.2
        sc.append(((0.0, y, z), 1.0 - 0.05 * k))
    s_lo, s_hi = lumps('nscutes', sc, 1.15, 'scute', tris_each=14, squash=(0.8, 1.2, 0.8))
    add(MOV, s_lo, s_hi)
    for sx in (1, -1):
        eb, ebh = lumps(f'brow{sx}', [((sx * 3.4, -8.4, W + 30.2), 1.0)], 1.6, 'hide', tris_each=16, squash=(0.9, 1.1, 0.75))
        add(MOV, eb, ebh)
    return W


def paint_nessie(P, sh, pt, face):
    W = BH + 2.2
    HIDE = pt.ramp('#5a5a3a', 7, shift=0.07)
    P.fill('hide', HIDE, tone=sh, base=0.0, brush='frog', tex='skin')
    who, d = P.dabs(P.region('hide') & (P.on[:, :, 2] > -0.2), size=2.0, spacing=3.4, seed=21)
    P.fill(P.region('hide') & (who >= 0) & (who % 3 == 0) & (d < 0.7), pt.ramp('#4c4c32', 7, shift=0.07), tone=sh, base=-0.02, brush=False)
    P.fill('belly', pt.ramp('#d8cca0', 7, shift=0.05), tone=sh, base=0.15, brush='frog', tex='skin')
    P.fill('scute', pt.ramp('#e8dcb8', 6), tone=sh, base=0.25, brush='shell')
    P.fill('fin', pt.ramp('#4a4a32', 6, shift=0.06), tone=sh, base=0.0, brush={'preset': 'skin', 'flow': 'along', 'axis': (1, 0, 0)})
    P.fill('barbel', pt.ramp('#c8b890', 5), tone=sh, base=0.1, brush=False)
    WATER = pt.ramp('#2e5a5a', 7, dark=0.6, light=0.5, shift=0.04)
    P.fill('water', WATER, tone=sh * 0.6, base=0.1, brush={'preset': 'gloss', 'L': 4.0})
    # ripple rings round the humps and the neck, foam caps
    wm = P.region('water') | P.region('foam')
    for (cx, cy), r0 in (((0, -6.0), 7.0), ((0, 7.0), 6.0), ((0, -6.0), 10.5)):
        rr = np.sqrt((P.X - cx) ** 2 + ((P.Y - cy) * 1.1) ** 2)
        P.fill(wm & (np.abs(rr - r0) < 0.45), pt.ramp('#7aaaa8', 6), tone=sh * 0.5, base=0.2, brush=False)
    P.fill('foam', pt.ramp('#e8f0ec', 5), tone=sh * 0.5, base=0.3, brush=False)
    edge = wm & (P.Z > W - 0.4) & (np.sqrt(P.X ** 2 + ((P.Y + 6.0) * 1.0) ** 2) < 7.0)
    P.fill(edge, pt.ramp('#c8e0dc', 5), tone=sh * 0.5, base=0.25, brush=False)
    fc = face.Face(P, c=(0, -13.2, W + 26.6), axis=(0, -1, 0.2), where=P.region('hide') | P.region('belly'), seed=5)
    fc.species('fish')
    for sx in (1, -1):
        fe = face.Face(P, c=(sx * 3.7, -9.2, W + 29.6), axis=(sx * 0.55, -0.75, 0.35), where=P.region('hide'), seed=9 + sx)
        fe.species('turtle')
        fe.dot(0, 0, 1.0, 0.95)
    fc.mouth('upturn', w=4.2, dy=-1.4, weight=0.42)
    fc.blush(7.4, -0.2, rx=1.1, ry=0.6, col='#c88a70')
    P.lines(['hide'], ['belly', 'scute'], step=1)


def build_squonk():
    """THE SQUONK: knee-high and hunched in a hide two sizes too big: rolls of skin, a heavy apron, ear flaps hanging
    past the jowls, a bulb of a nose and a down-turned mouth, warts everywhere, weeping into its own puddle. The whole
    squonk rocks (it sobs)."""
    plinth(30, 28)
    G = BH + 1.4
    gr, grh = mound('ground', 29.4, 27.4, 1.8, ('moss', [('tears', lambda C, N: ((C[:, 0] - 1.0) ** 2 / 90 + (C[:, 1] + 6.4) ** 2 / 34 < 1) & (N[:, 2] > 0.6))]),
                    sculpt=rough(0.3, 0.8, 7, zmin=BH + 0.3))
    add(STATIC, gr, grh)
    # a fern frond and a fir cone on the moss
    cone, coneh = lumps('cone', [((10.6, 7.6, G + 1.0), 1.0)], 1.6, 'cone', tris_each=20, squash=(1.0, 1.6, 0.9))
    add(STATIC, cone, coneh)
    PIV[:] = [0.0, 0.0, G]
    TR = [R((0, 0.6, G + 0.2), 19.0, 8.0, 8.4, e=2.4), R((0, 0.4, G + 3.0), 21.5, 9.0, 8.6, e=2.4), R((0, 0.5, G + 7.2), 21.0, 9.2, 8.6, e=2.4),
          R((0, 0.8, G + 10.2), 19.2, 8.4, 8.2, e=2.4), R((0, 0.8, G + 12.8), 20.4, 8.8, 8.4, e=2.4), R((0, 1.2, G + 16.0), 17.6, 7.8, 7.6, e=2.4),
          R((0, 1.4, G + 18.6), 15.2, 7.0, 7.0, e=2.4), R((0, 1.4, G + 20.4), 16.0, 7.2, 7.2, e=2.4)]
    t, th = loftp('torso', TR, up=(0, -1, 0), n=16, tris=300, cap0='flat', cap1='round',
                  region=('hide', [('belly', lambda C, N: (N[:, 1] < -0.55) & (np.abs(C[:, 0]) < 6.5) & (C[:, 2] < G + 15))]))
    tk.flat_bottom(t, G + 0.6)
    add(MOV, t, th)
    for sx in (1, -1):  # little feet peeking out under the apron (webbed toes on the left)
        ft, fth = box(f'foot{sx}', (5.0, 5.6, 2.2), (sx * 5.4, -7.0, G + 1.1), bevel=0.9, region='hide2')
        toes = [box(f'toe{sx}{k}', (1.4, 1.8, 1.3), (sx * 5.4 + (k - 1) * 1.6, -9.8, G + 0.65), bevel=0.4, region='hide2') for k in range(3)]
        add(MOV, tk.join([ft] + [x[0] for x in toes], f'foot{sx}'), [fth] + [x[1] for x in toes])
        # stubby arms folded on the belly, the skin bunched at the wrists
        ap = [(sx * 9.0, 0.0, G + 17.0), (sx * 10.8, -2.4, G + 12.2), (sx * 6.4, -7.0, G + 10.4)]
        ar, arh = tubep(f'arm{sx}', ap, [3.6, 3.2, 2.8], n=8, tris=50, region='hide')
        hd, hdh = box(f'hand{sx}', (4.0, 3.2, 3.2), (sx * 4.4, -8.0, G + 10.2), bevel=1.0, region='hide2')
        add(MOV, tk.join([ar, hd], f'arm{sx}'), [arh, hdh])
    HC = G + 27.0
    HR = [R((0, 1.2, HC - 7.0), 14.0, 6.8, 6.8), R((0, 0.6, HC - 4.4), 22.0, 9.8, 8.4), R((0, 0.0, HC - 0.6), 24.0, 10.6, 9.0),
          R((0, 0.4, HC + 3.4), 22.4, 9.8, 9.2), R((0, 0.8, HC + 6.4), 18.0, 7.4, 8.0), R((0, 1.0, HC + 8.0), 11.0, 4.4, 5.0)]
    h, hh = loftp('head', HR, up=(0, -1, 0), n=16, tris=260, cap0='round', cap1='round',
                  region=('hide', [('face', lambda C, N: (N[:, 1] < -0.35) & (C[:, 2] < HC + 4.6) & (C[:, 2] > HC - 6.0))]))
    add(MOV, h, hh)
    for sx in (1, -1):  # long leathery ear flaps hanging past the jowls
        ear = [(0.0, 0.0), (3.0, 0.6), (4.2, -4.0), (3.4, -10.0), (1.0, -12.4), (-1.6, -9.6), (-1.8, -3.6)]
        e, eh = slabp(f'ear{sx}', [(y, z) for y, z in ear], 1.8, plane='YZ', at=sx * 11.4, bevel=0.7, region=('hide', [('earin', lambda C, N, sx=sx: N[:, 0] * sx < -0.4)]),
                      ops=(('move', (0, -0.6, HC + 2.0)), ('rot', -sx * 14, 'Y', (sx * 11.4, 0, HC + 2.0)), ('rot', sx * 10, 'Z', (sx * 11.4, 0, HC))))
        add(MOV, e, eh)
        jw, jwh = lumps(f'jowl{sx}', [((sx * 7.4, -6.6, HC - 6.0), 1.0)], 3.0, 'face', tris_each=26, squash=(0.85, 0.7, 1.3))
        add(MOV, jw, jwh)
    ns, nsh = lumps('nose', [((0, -10.6, HC - 2.0), 1.0)], 3.2, 'nose', tris_each=40, squash=(0.95, 0.9, 1.1))
    add(MOV, ns, nsh)
    for sx in (1, -1):  # heavy brows pinched up at their inner ends
        bw, bwh = lumps(f'brow{sx}', [((sx * 5.4, -9.6, HC + 3.2), 1.0), ((sx * 2.6, -10.0, HC + 4.4), 0.8)], 1.6, 'face', tris_each=14, squash=(1.5, 0.7, 0.6))
        add(MOV, bw, bwh)
    warts = [((-8.6, -4.0, G + 6.0), 0.9), ((7.8, -6.0, G + 9.6), 1.0), ((-4.0, -8.4, G + 13.4), 0.8), ((9.6, 2.0, G + 15.0), 1.0),
             ((-9.4, 4.0, G + 11.0), 0.9), ((3.0, 7.6, G + 8.0), 1.1), ((-6.0, 6.0, HC + 5.0), 0.9), ((7.0, 4.6, HC + 6.0), 0.8),
             ((0.0, 7.4, HC + 1.0), 1.0), ((-9.0, -5.2, HC - 1.0), 0.8)]
    wl, wh = lumps('warts', warts, 0.95, 'wart', tris_each=10)
    add(MOV, wl, wh)
    return G


def paint_squonk(P, sh, pt, face):
    G = BH + 1.4
    HC = G + 27.0
    HIDE = pt.ramp('#8a6a78', 7, shift=0.06)
    P.fill('hide', HIDE, tone=sh, base=0.0, brush='skin', tex='skin')
    P.fill(P.region('hide') & (P.on[:, :, 2] > 0.35) & (noise3(P.pos[..., :3].reshape(-1, 3), 1.0, 0.5, 4).reshape(P.X.shape) > 0.2),
           pt.ramp('#7a7480', 7, shift=0.05), tone=sh, base=0.05, brush='skin', tex='skin')  # grey mottle on the back
    P.fill('hide2', pt.ramp('#9a7a86', 7, shift=0.06), tone=sh, base=0.05, brush='skin')
    P.fill('belly', pt.ramp('#c49aa0', 7, shift=0.06), tone=sh, base=0.12, brush='skin', tex='skin')
    P.fill('face', pt.ramp('#c8a0a4', 7, shift=0.06), tone=sh, base=0.12, brush='skin', tex='skin')
    P.fill('earin', pt.ramp('#b07884', 6), tone=sh, base=0.0, brush='skin')
    P.fill('nose', pt.ramp('#d27a84', 6, shift=0.05), tone=sh, base=0.15, brush='frog')
    P.fill('wart', pt.ramp('#6e5262', 6), tone=sh, base=-0.05, brush=False)
    who, d = P.dabs(P.region('hide') | P.region('face') | P.region('belly'), size=0.45, spacing=3.0, seed=17)  # moles
    P.flat((P.region('hide') | P.region('belly')) & (who >= 0) & (who % 4 == 0) & (d < 0.6), '#5a3a46')
    P.fill('moss', pt.ramp('#4a6a2e', 7, shift=0.07), tone=sh, base=0.0, brush='fur', tex=False)
    P.fill('tears', pt.ramp('#7ab4c8', 6, light=0.6), tone=sh * 0.5, base=0.3, brush='gloss')
    P.fill('cone', pt.ramp('#7a5434', 6), tone=sh, base=0.0, brush='shell')
    fc = face.Face(P, c=(0, -10.0, HC + 0.4), axis=(0, -1, 0), where=P.region('face') | P.region('hide'), seed=31)
    fc.eyes('lid', spread=8.6, size=1.15, dy=1.0, uneven=0.2)
    for sx in (-1, 1):  # dark rings round the eyes, the worried brows, the tears welling over
        fc.stroke([(sx * 2.4, -0.4), (sx * 4.3, -1.2), (sx * 6.2, -0.6)], 0.32, col='#6a4050', taper=(0.6, 0.6))
        fc.stroke([(sx * 6.6, 4.6), (sx * 4.3, 5.2), (sx * 2.0, 6.2)], 0.55, taper=(0.9, 0.35))
        fc.drop(sx * 4.2, -2.4, r=0.75)
        fc.drop(sx * 5.0, -5.4, r=0.6)
    fc.mouth('frown', w=4.6, dy=-7.4, weight=0.5)
    fc.blush(13.0, -3.4, rx=2.2, ry=1.2, col='#d87a86')
    # tear tracks down the cheeks
    for sx in (-1, 1):
        tr = (P.region('face') | P.region('hide')) & (np.abs(P.X - sx * (4.4 + 0.08 * (HC - P.Z))) < 0.55) & (P.Z < HC - 1.0) & (P.Z > HC - 9.0) & (P.Y < -4)
        P.fill(tr, pt.ramp('#a8c8d4', 5), tone=sh * 0.4, base=0.25, brush=False)
    P.lines(['hide', 'belly', 'face'], ['hide2', 'nose', 'earin'], step=1)


def build_agropelter():
    """THE AGROPELTER: a wiry black ape the size of a boy with arms like bullwhips and an ash-grey, skull-mean face,
    crouched on the broken top of its snag (the knot-hole it lives in below it), a dead branch cocked to throw. The
    throwing arm swings."""
    plinth(30, 28)
    G = BH + 1.0
    gr, grh = mound('ground', 29.4, 27.4, 1.2, 'needles', sculpt=rough(0.25, 0.9, 9, zmin=BH + 0.2))
    add(STATIC, gr, grh)
    # the snag: a broken stump of a spruce, bark ridges, a knot-hole on the front, the top split and jagged
    ST = 15.0
    rings = [R((0, 1.0, G - 0.5), 26.0, 12.0, 12.0, e=2.2), R((0, 1.0, G + 2.0), 21.0, 10.0, 10.0, e=2.2), R((0, 1.0, G + 8.0), 19.4, 9.4, 9.4, e=2.2),
             R((0, 1.0, G + ST), 19.0, 9.2, 9.2, e=2.2)]
    cage = tk.loft('snag', rings, n=14, up=(0, -1, 0), cap0='flat', cap1='flat')
    sn, snh = tk.lowhigh(cage, 'snag', lo=1, hi=2, region=('bark', [('wood', lambda C, N: N[:, 2] > 0.7),
                                                                     ('hole', lambda C, N: ((C[:, 0] + 1.0) ** 2 / 9 + (C[:, 2] - (G + 7.6)) ** 2 / 14 < 1) & (N[:, 1] < -0.5))]),
                        sculpt=lambda h: tk.deform(h, lambda V: V + np.stack([np.zeros(len(V)), np.zeros(len(V)),
                                                                                   np.where(V[:, 2] > G + ST - 0.5, 2.6 * np.sin(np.arctan2(V[:, 1] - 1, V[:, 0]) * 3) + 1.2, 0)], 1)))
    tk.decimate(sn, 200)
    add(STATIC, sn, snh)
    spl, splh = slabp('splinter', [(-2.0, 0), (2.0, 0), (0.8, 6.0), (-0.6, 4.2)], 1.4, plane='XZ', at=7.6, bevel=0.3, region='wood',
                      ops=(('move', (5.0, 0, G + ST - 0.4)), ('rot', 12, 'Y', (5.0, 7.6, G + ST))))
    add(STATIC, spl, splh)
    twigs = [tubep(f'twig{i}', p, [0.6, 0.45], n=6, tris=12, region='twig') for i, p in enumerate((
        [(-12.0, -9.0, G + 0.5), (-5.0, -11.4, G + 0.7)], [(8.0, -10.6, G + 0.5), (12.6, -6.0, G + 0.6)], [(-11.0, 8.0, G + 0.5), (-7.0, 11.0, G + 0.8)]))]
    add(STATIC, tk.join([t[0] for t in twigs], 'twigs'), [t[1] for t in twigs])
    T = G + ST + 0.6   # the snag's top, where it crouches
    # the agropelter: a hump of throwing muscle, a low skull thrust forward, short bowed legs gripping the rim
    TR = [R((0, 1.4, T + 3.0), 11.0, 4.6, 4.6), R((0, 1.0, T + 7.0), 12.6, 5.4, 5.6), R((0, 1.6, T + 11.0), 15.2, 5.6, 6.4),
          R((0, 1.6, T + 13.6), 12.0, 4.4, 5.6), R((0, 0.6, T + 15.2), 6.0, 2.8, 2.8)]
    t, th = loftp('torso', TR, up=(0, -1, 0), n=14, tris=200, cap0='round', cap1='round',
                  region=('fur', [('chest', lambda C, N: (N[:, 1] < -0.55) & (np.abs(C[:, 0]) < 4.6) & (C[:, 2] < T + 11))]))
    add(STATIC, t, th)
    for sx in (1, -1):  # crouched bowed legs, the long grasping feet over the rim
        lp = [(sx * 3.8, 1.2, T + 3.2), (sx * 7.6, -2.6, T + 4.6), (sx * 6.6, -5.0, T + 1.0)]
        lg, lgh = tubep(f'leg{sx}', lp, [3.6, 3.0, 2.4], n=8, tris=46, region='fur')
        ft, fth = box(f'foot{sx}', (3.6, 6.4, 1.8), (sx * 6.4, -7.6, T + 0.4), bevel=0.7, region='skin')
        tw = [box(f'toe{sx}{k}', (1.0, 2.6, 1.1), (sx * 6.4 + (k - 1) * 1.2, -10.6, T - 0.6), bevel=0.35, region='skin') for k in range(3)]
        for x in [ft, fth] + [q for p in tw for q in p]:
            tk.rotate(x, 28, 'X', pivot=(0, -8.0, T + 0.6))
        add(STATIC, tk.join([lg, ft] + [x[0] for x in tw], f'leg{sx}'), [lgh, fth] + [x[1] for x in tw])
    # the left arm (still): long and ropy, down over the rim, the knuckles on the bark
    lp = [(6.8, 1.0, T + 12.4), (9.6, -3.0, T + 7.0), (9.4, -5.6, T + 1.0), (8.6, -6.6, T - 3.4)]
    la, lah = tubep('arm_l', lp, [2.8, 2.2, 1.8, 1.4], n=8, tris=60, region='fur')
    lhd, lhdh = box('hand_l', (3.0, 2.4, 4.6), (8.4, -7.0, T - 5.6), bevel=0.8, region='skin')
    add(STATIC, tk.join([la, lhd], 'arm_l'), [lah, lhdh])
    # the head (still: the throw is all arm)
    HC = T + 18.4
    HR = [R((0, -1.8, HC - 5.0), 8.0, 3.4, 3.0), R((0, -1.4, HC - 2.8), 11.4, 5.6, 4.8), R((0, -0.4, HC + 0.2), 12.4, 5.2, 5.4),
          R((0, -1.2, HC + 2.2), 13.6, 6.4, 5.2), R((0, 0.6, HC + 4.0), 10.6, 4.6, 5.2), R((0, 2.0, HC + 5.4), 5.8, 2.4, 3.0)]
    hd, hdh = loftp('head', HR, up=(0, -1, 0), n=14, tris=210, cap0='round', cap1='round',
                    region=('fur', [('face', lambda C, N: (N[:, 1] < -0.25) & (C[:, 2] < HC + 3.0))]))
    add(STATIC, hd, hdh)
    tusks = [tubep(f'tusk{sx}', [(sx * 2.6, -7.0, HC - 4.2), (sx * 3.0, -7.6, HC - 1.6)], [0.8, 0.3], n=6, tris=12, region='tusk', cap1='point') for sx in (1, -1)]
    ears = [lumps(f'ear{sx}', [((sx * 6.6, 0.4, HC + 0.4), 1.0)], 2.0, 'skin', tris_each=18, squash=(0.5, 1.0, 1.2)) for sx in (1, -1)]
    nose = lumps('nose', [((0, -7.4, HC - 0.4), 1.0)], 1.5, 'face', tris_each=14, squash=(1.3, 0.8, 0.8))
    tufts = lumps('crown', [((0, 2.2, HC + 6.0), 1.0), ((-3.2, 2.4, HC + 5.0), 0.8), ((3.2, 2.4, HC + 5.0), 0.8), ((0, 5.4, HC + 3.4), 0.9)],
                  2.4, 'fur2', tris_each=18)
    add(STATIC, tk.join([t[0] for t in tusks] + [e[0] for e in ears] + [nose[0], tufts[0]], 'face'),
        [t[1] for t in tusks] + [h for e in ears for h in e[1]] + nose[1] + tufts[1])
    hump = lumps('hump', [((0, 4.0, T + 12.6), 1.0), ((-4.6, 3.6, T + 11.4), 0.8), ((4.6, 3.6, T + 11.4), 0.8)], 3.2, 'fur2', tris_each=20)
    add(STATIC, hump[0], hump[1])
    # ---- the throwing arm (the gimmick): up and back, the crooked dead branch in the fist
    SH = (-6.6, 1.4, T + 12.6)
    PIV[:] = list(SH)
    ap = [SH, (-9.4, 3.0, T + 18.0), (-8.6, 4.0, T + 24.6), (-7.6, 3.4, T + 30.0)]
    ra, rah = tubep('arm_r', ap, [2.9, 2.3, 1.9, 1.5], n=8, tris=64, region='fur')
    rhd, rhdh = box('hand_r', (3.2, 3.0, 3.6), (-7.4, 3.2, T + 31.6), bevel=0.9, region='skin')
    bp = [(-7.4, 3.2, T + 31.6), (-4.0, 7.0, T + 34.0), (0.6, 9.0, T + 33.0), (4.6, 12.4, T + 35.0)]
    bb, bbh = tubep('branch', [(-10.6, -0.2, T + 29.6)] + bp, [1.2, 1.4, 1.2, 1.0, 0.6], n=6, tris=44, region='twig', cap1='point')
    bk, bkh = tubep('branch_k', [(0.6, 9.0, T + 33.0), (1.6, 8.4, T + 37.0)], [0.7, 0.3], n=6, tris=12, region='twig', cap1='point')
    add(MOV, tk.join([ra, rhd, bb, bk], 'arm_r'), [rah, rhdh, bbh, bkh])
    return G


def paint_agropelter(P, sh, pt, face):
    G = BH + 1.0
    T = G + 15.6
    HC = T + 18.4
    FUR = pt.ramp('#2e2622', 7, shift=0.06, light=0.5)
    P.fill('fur', FUR, tone=sh, base=0.08, brush='fur')
    P.fill('fur2', pt.ramp('#6a625a', 7, shift=0.05), tone=sh, base=0.05, brush='fur')   # grizzled over the hump and crown
    P.fill('chest', pt.ramp('#6e6a66', 7, shift=0.05), tone=sh, base=0.0, brush='skin', tex=False)
    P.fill('face', pt.ramp('#a8a49c', 7, shift=0.05), tone=sh, base=0.05, brush='skin', tex='skin')
    P.fill('skin', pt.ramp('#5a5450', 6, shift=0.05), tone=sh, base=0.05, brush='skin', tex=False)
    P.fill('tusk', pt.ramp('#e0c878', 5), tone=sh, base=0.25, brush=False)
    P.fill('bark', pt.ramp('#5e4e40', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'wood', 'flow': 'along', 'axis': (0, 0, 1), 'W': 0.6})
    bm = P.region('bark')  # deep vertical bark furrows
    P.fill(bm & (np.mod(np.arctan2(P.Y - 1.0, P.X) * 7.0 + 0.4 * np.sin(P.Z * 0.6), 1.0) < 0.18), pt.ramp('#2e2620', 6), tone=sh, base=-0.2, brush=False)
    P.fill('wood', pt.ramp('#b49a74', 7, shift=0.05), tone=sh, base=0.15, brush={'preset': 'wood', 'flow': 'along', 'axis': (0, 0, 1)})
    # r12-toys2: the knot-hole is painted on (as whole facets it read as a black cross): bark facets, a worn lip, a dark pit
    P.fill('hole', pt.ramp('#5e4e40', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'wood', 'flow': 'along', 'axis': (0, 0, 1), 'W': 0.6})
    kc, snag = (-1.0, -8.4, G + 7.6), P.region('bark') | P.region('hole')
    P.fill(P.ellipse(kc, (0, -1, 0), 3.0, 4.0) & snag, pt.ramp('#8a6e50', 6), tone=sh, base=0.1, brush=False)
    P.fill(P.ellipse(kc, (0, -1, 0), 2.2, 3.1, rot=8) & snag, pt.ramp('#140e0c', 4), tone=sh, base=-0.5, brush=False)
    P.fill('twig', pt.ramp('#8a7458', 6), tone=sh, base=0.05, brush={'preset': 'wood', 'flow': 'along'})
    P.fill('needles', pt.ramp('#7a5a3a', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'fur', 'L': 1.2, 'W': 0.3, 'tilt': 80})
    fc = face.Face(P, c=(0, -7.0, HC + 0.4), axis=(0, -1, 0), where=P.region('face'), seed=41)
    fc.species('wolf')
    fc.eyes('bean', spread=5.2, size=0.85, dy=0.6, tilt=14)
    fc.brows('angry', spread=5.6, dy=2.2, w=3.0, weight=0.5)
    fc.mouth('gritted', w=5.6, dy=-3.6, weight=0.45, teeth=4)
    P.lines(['fur', 'fur2', 'chest'], ['face', 'skin'], step=1)
    P.lines(['bark'], ['wood'], step=1)


def build_teakettler():
    """THE TEAKETTLER: a stocky little ginger dog of the brush that walks backwards. Side on, its rump toward where it
    is going, a fluffy tail curled over its back like a kettle's handle, steam puffing out of its big leather nose.
    The head swivels to look back over its shoulder."""
    plinth(32, 26)
    G = BH + 1.2
    gr, grh = mound('ground', 31.4, 25.4, 1.4, ('dirt', [('grass', lambda C, N: noise3(C, 1.0, 0.5, 13) > 0.25)]), sculpt=rough(0.25, 0.8, 13, zmin=BH + 0.2))
    add(STATIC, gr, grh)
    peb = lumps('pebbles', [((11.0, -8.0, G + 0.4), 1.0), ((12.6, -6.2, G + 0.3), 0.7), ((-12.0, 8.0, G + 0.4), 0.9)], 1.5, 'stone', tris_each=14,
                squash=(1.2, 1.0, 0.6))
    add(STATIC, peb[0], peb[1])
    # body along X: the chest at -X (the front), the rump at +X
    B = [R((-7.6, 0, G + 11.0), 11.4, 6.2, 6.6), R((-3.4, 0, G + 11.0), 13.6, 6.8, 7.0), R((1.8, 0, G + 11.4), 12.6, 6.2, 6.0),
         R((6.6, 0, G + 11.8), 13.0, 6.4, 6.0), R((9.6, 0, G + 11.6), 9.0, 4.6, 4.4)]
    cage = tk.loft('body', B, n=16, up=(0, 0, 1), cap0='round', cap1='round')
    b, bh = tk.lowhigh(cage, 'body', lo=1, hi=2, region=('coat', [('cream', lambda C, N: (N[:, 2] < -0.35) | ((C[:, 0] < -6) & (N[:, 0] < -0.4) & (C[:, 2] < G + 13))),
                                                                ('saddle', lambda C, N: (N[:, 2] > 0.55) & (C[:, 0] > -5))]))
    tk.decimate(b, 260)
    add(STATIC, b, bh)
    for sx, x, k in ((1, -6.4, 1.0), (-1, -6.4, 1.0), (1, 6.8, 1.08), (-1, 6.8, 1.08)):  # sturdy legs, soot-black socks
        lp = [(x, sx * 3.6, G + 9.6), (x + (1.2 if x > 0 else 0.2), sx * 4.0, G + 5.0), (x - 0.2, sx * 4.0, G + 1.6)]
        lg, lgh = tubep(f'leg{sx}{x}', lp, [3.2 * k, 2.6 * k, 2.3 * k], n=8, tris=40,
                        region=('coat', [('sock', lambda C, N: C[:, 2] < G + 4.6)]))
        pw, pwh = box(f'paw{sx}{x}', (4.4, 3.4, 2.2), (x - 1.0, sx * 4.0, G + 1.1), bevel=0.9, region='sock')
        add(STATIC, tk.join([lg, pw], f'leg{sx}{x}'), [lgh, pwh])
    # the tail curled over the back like a kettle's handle
    tp = [(10.0, 0, G + 13.6), (12.6, 0, G + 17.6), (10.6, 0, G + 21.4), (5.6, 0, G + 21.6), (3.0, 0, G + 18.4)]
    tl, tlh = tubep('tail', tp, [2.6, 2.8, 2.9, 2.6, 1.8], n=8, tris=60, region=('coat', [('cream', lambda C, N: C[:, 0] < 5.0)]))
    add(STATIC, tl, tlh)
    # ---- the head (the gimmick: it swivels at the neck): broad domed crown, cheek ruffs, a short blunt muzzle, the big
    # leather nose; built facing the viewer (-Y) at the front of the body
    NK = (-9.4, 0.0, G + 15.0)
    PIV[:] = list(NK)
    nk, nkh = tubep('neck', [(-8.6, 0, G + 12.0), (-10.0, -0.6, G + 16.6)], [4.0, 3.6], n=8, tris=36, region='coat', cap0='round')
    add(STATIC, nk, nkh)
    HC = (-10.4, -2.4, G + 20.0)
    hx, hy, hz = HC
    HR = [R((hx, hy + 1.0, hz - 5.0), 9.0, 4.0, 4.0), R((hx, hy + 0.2, hz - 3.0), 14.0, 6.0, 6.2), R((hx, hy, hz + 0.4), 15.4, 6.8, 6.6),
          R((hx, hy + 0.4, hz + 3.6), 13.6, 6.0, 6.0), R((hx, hy + 1.0, hz + 5.8), 9.0, 3.8, 4.0)]
    h, hh = loftp('head', HR, up=(0, -1, 0), n=14, tris=200, cap0='round', cap1='round',
                  region='coat')  # r12-toys2: the blaze is painted on (as facets it was a white block between the eyes)
    add(MOV, h, hh)
    mz = tk.loft('muzzle', [R((hx, hy - 4.4, hz - 2.4), 9.0, 3.2, 3.2), R((hx, hy - 6.8, hz - 2.6), 7.6, 2.8, 2.8), R((hx, hy - 8.0, hz - 2.8), 6.0, 2.2, 2.2)],
                 n=12, up=(0, 0, 1), cap0='round', cap1='round')
    m, mh = tk.lowhigh(mz, 'muzzle', lo=1, hi=2, region=('cream', [('mask', lambda C, N: C[:, 1] < hy - 7.0)]))
    tk.decimate(m, 70)
    ns, nsh = lumps('nose', [((hx, hy - 8.8, hz - 1.4), 1.0)], 1.9, 'nose', tris_each=24, squash=(1.25, 0.75, 0.85))
    add(MOV, tk.join([m, ns], 'muzzle'), [mh] + nsh)
    for sx in (1, -1):  # cupped ears folded over at the tips; cheek ruffs
        ear = [(-2.2, 0.0), (2.2, 0.0), (1.6, 3.6), (0.0, 5.0), (-1.8, 3.8)]
        e, eh = slabp(f'ear{sx}', ear, 1.4, plane='XZ', at=0.0, bevel=0.5, region=('coat', [('earin', lambda C, N: N[:, 1] < -0.5)]),
                      ops=(('move', (hx + sx * 5.6, hy + 1.0, hz + 4.0)), ('rot', -sx * 24, 'Y', (hx + sx * 5.6, hy, hz + 4.0)),
                           ('rot', -40, 'X', (0, hy + 1.0, hz + 7.0))))
        add(MOV, e, eh)
        rf, rfh = lumps(f'ruff{sx}', [((hx + sx * 7.0, hy - 1.0, hz - 2.4), 1.0)], 2.6, 'cream', tris_each=20, squash=(0.8, 1.0, 1.1))
        add(MOV, rf, rfh)
        bw, bwh = lumps(f'brow{sx}', [((hx + sx * 2.8, hy - 6.0, hz + 1.8), 1.0)], 1.4, 'coat', tris_each=12, squash=(1.3, 0.7, 0.7))
        add(MOV, bw, bwh)
    # the steam puffing out of the nose (on the head, so it turns with it)
    # r12-toys2: the puff curls off to the side past the cheek, not up in front of the eyes
    st = lumps('steam', [((hx - 2.4, hy - 10.6, hz - 2.4), 0.75), ((hx - 5.0, hy - 10.9, hz - 1.6), 1.0), ((hx - 7.6, hy - 10.2, hz + 0.2), 1.2),
                         ((hx - 9.4, hy - 9.0, hz + 2.8), 1.35)], 1.6, 'steam', tris_each=26)
    add(MOV, st[0], st[1])
    return G


def paint_teakettler(P, sh, pt, face):
    G = BH + 1.2
    hx, hy, hz = -10.4, -2.4, G + 20.0
    COAT = pt.ramp('#c46a2a', 7, shift=0.07)
    fur = {'preset': 'fur', 'L': 2.0}
    P.fill('coat', COAT, tone=sh, base=0.05, brush=fur)
    P.fill('saddle', pt.ramp('#8e4a22', 7, shift=0.07), tone=sh, base=0.0, brush=fur)
    P.fill('cream', pt.ramp('#efdcb8', 7, shift=0.05), tone=sh, base=0.12, brush=fur)
    P.fill('sock', pt.ramp('#2a2220', 6), tone=sh, base=0.1, brush=fur)
    P.fill('mask', pt.ramp('#e6cca4', 6), tone=sh, base=0.1, brush='skin', tex=False)  # a pale muzzle (a dark one hid the face)
    P.fill('earin', pt.ramp('#d89a7a', 6), tone=sh, base=0.0, brush='skin', tex=False)
    P.fill('nose', pt.ramp('#1e1816', 5, light=0.6), tone=sh, base=0.2, brush='frog', tex=False)
    P.fill('steam', pt.ramp('#eef2f6', 5, dark=0.3), tone=sh * 0.6, base=0.25, brush={'preset': 'pvc', 'L': 2.0})
    hd = P.region('coat')  # a cream blaze up the face between the eyes, painted on
    P.fill(P.ellipse((hx, hy - 6.6, hz + 2.6), (0, -1, 0.15), 1.5, 3.8) & hd & (P.Z > hz - 1.2), pt.ramp('#efdcb8', 7, shift=0.05), tone=sh, base=0.12, brush=fur)
    P.fill('dirt', pt.ramp('#6a5038', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'skin', 'L': 2.0})
    P.fill('grass', pt.ramp('#5a7034', 7, shift=0.07), tone=sh, base=0.05, brush={'preset': 'fur', 'L': 1.5, 'W': 0.3})
    P.fill('stone', pt.ramp('#8a8680', 6), tone=sh, base=0.1, brush='shell')
    fc = face.Face(P, c=(hx, hy - 6.4, hz + 0.6), axis=(0, -1, 0), where=P.region('coat') | P.region('cream'), seed=51)
    fc.species('hedgehog')  # (round dark eyes, no patch: 'dog' put a dark patch round each eye)
    fc.eyes('oval', spread=7.0, size=0.55, dy=0.6, uneven=0.15)
    fm = face.Face(P, c=(hx, hy - 8.0, hz - 3.4), axis=(0, -1, 0), where=P.region('cream') | P.region('mask'), seed=52)
    fm.mouth('upturn', w=3.2, dy=-0.6, weight=0.4)
    fm.fangs(0, -1.0, gap=1.4, n=2, size=0.45)
    P.lines(['coat', 'saddle'], ['cream', 'sock'], step=1)


def build_wasset():
    """THE SNOW WASSET: a long white weasel of the north shore that swims through the drifts. It stands up tall out of
    its hole in a snow drift to stare at you, little paws held up, the black tip of its tail poking out of the snow
    behind. It pops down into the hole and up again."""
    plinth(30, 28)
    G = BH + 4.6   # the drift's top
    dr, drh = mound('drift', 29.6, 27.6, 5.2, ('snow', [('hole', lambda C, N: (C[:, 0] ** 2 + (C[:, 1] + 2.0) ** 2 < 30) & (N[:, 2] > 0.6))]),
                    sculpt=rough(0.45, 0.45, 15, zmin=BH + 0.4), e=2.4, k=(0.9, 0.62))
    add(STATIC, dr, drh)
    rim = tk.tube('rim', [(5.6 * math.cos(a), -2.0 + 5.2 * math.sin(a), G - 0.2 + 0.4 * math.sin(3 * a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], 1.4,
                  n=6, closed=True)
    rl, rlh = tk.lowhigh(rim, 'rim', lo=1, hi=2, region='snow')
    tk.decimate(rl, 80)
    add(STATIC, rl, rlh)
    tt, tth = tubep('tailtip', [(8.4, 9.0, G - 2.6), (9.4, 10.0, G + 1.6), (8.4, 9.6, G + 5.0), (6.6, 8.4, G + 6.6)], [1.8, 1.7, 1.4, 0.6], n=8, tris=40,
                    region=('white', [('black', lambda C, N: C[:, 2] > G + 3.0)]), cap1='point')
    add(STATIC, tt, tth)
    PIV[:] = [0.0, -2.0, G]
    # the long body standing up out of the hole: a stretched otter
    TR = [R((0, -1.6, G - 8.0), 9.0, 4.6, 4.6), R((0, -1.6, G - 2.0), 9.4, 4.8, 4.8), R((0, -1.4, G + 4.0), 10.0, 5.0, 5.4),
          R((0, -1.0, G + 9.0), 9.2, 4.6, 5.0), R((0, -1.2, G + 13.6), 7.8, 4.0, 4.2), R((0, -1.6, G + 17.4), 7.4, 3.8, 3.8)]
    t, th = loftp('torso', TR, up=(0, -1, 0), n=14, tris=220, cap0='round', cap1='round',
                  region=('white', [('cream', lambda C, N: (N[:, 1] < -0.5) & (C[:, 2] > G + 6.0)), ('ginger', lambda C, N: (N[:, 1] > 0.75) & (C[:, 2] > G + 2))]))
    add(MOV, t, th)
    HC = G + 22.0
    HR = [R((0, -1.4, HC - 3.8), 7.2, 3.6, 3.8), R((0, -1.8, HC - 1.6), 10.4, 4.8, 4.8), R((0, -1.6, HC + 1.2), 11.0, 5.0, 4.8),
          R((0, -1.2, HC + 3.4), 9.0, 4.0, 4.0), R((0, -1.0, HC + 4.6), 5.6, 2.4, 2.6)]
    h, hh = loftp('head', HR, up=(0, -1, 0), n=14, tris=160, cap0='round', cap1='round',
                  region=('white', [('crown', lambda C, N: N[:, 2] > 0.6)]))
    add(MOV, h, hh)
    mz = tk.loft('muzzle', [R((0, -5.6, HC - 1.0), 6.2, 2.4, 2.6), R((0, -8.0, HC - 1.4), 4.6, 1.8, 2.0)], n=10, up=(0, 0, 1), cap0='round', cap1='round')
    m, mh = tk.lowhigh(mz, 'muzzle', lo=1, hi=2, region='cream')
    tk.decimate(m, 50)
    ns, nsh = lumps('nose', [((0, -9.6, HC - 0.6), 1.0)], 1.1, 'nose', tris_each=14, squash=(1.2, 0.8, 0.8))
    add(MOV, tk.join([m, ns], 'muzzle'), [mh] + nsh)
    for sx in (1, -1):
        er, erh = lumps(f'ear{sx}', [((sx * 4.4, -0.2, HC + 4.0), 1.0)], 1.9, 'white', tris_each=20, squash=(1.0, 0.55, 1.0))
        add(MOV, er, erh)
        ap = [(sx * 3.6, -3.4, G + 13.0), (sx * 3.4, -6.6, G + 10.0), (sx * 2.4, -7.6, G + 11.4)]
        ar, arh = tubep(f'arm{sx}', ap, [1.7, 1.4, 1.2], n=8, tris=34, region='white')
        pw, pwh = box(f'paw{sx}', (2.4, 2.0, 2.0), (sx * 2.0, -7.8, G + 12.2), bevel=0.7, region='white')
        add(MOV, tk.join([ar, pw], f'arm{sx}'), [arh, pwh])
    return G


def paint_wasset(P, sh, pt, face):
    G = BH + 4.6
    HC = G + 22.0
    fur = {'preset': 'fur', 'L': 2.2}
    P.fill('white', pt.ramp('#f2f2f0', 7, dark=0.42, shift=0.12, sat=0.4), tone=sh, base=0.15, brush=fur)
    P.fill('cream', pt.ramp('#f2e4c4', 7, dark=0.4), tone=sh, base=0.15, brush=fur)
    P.fill('crown', pt.ramp('#f0e2b4', 7, dark=0.4), tone=sh, base=0.15, brush=fur)
    P.fill('ginger', pt.ramp('#e8d2b0', 7, dark=0.4), tone=sh, base=0.15, brush=fur)
    gm = P.region('ginger')
    who, d = P.dabs(gm, size=0.6, spacing=2.2, seed=3)
    P.flat(gm & (who >= 0) & (who % 2 == 0) & (d < 0.6), '#c8864a')
    P.fill('black', pt.ramp('#1e1a1c', 6, light=0.5), tone=sh, base=0.1, brush=fur)
    P.fill('nose', pt.ramp('#e08a94', 5), tone=sh, base=0.2, brush='frog', tex=False)
    SNOW = pt.ramp('#eef2f6', 7, dark=0.5, shift=0.15, sat=0.5)
    P.fill('snow', SNOW, tone=sh, base=0.12, brush={'preset': 'pvc', 'L': 3.0})
    sm = P.region('snow')  # sparkle
    who, d = P.dabs(sm, size=0.22, spacing=2.0, seed=8)
    P.flat(sm & (who >= 0) & (who % 3 == 0) & (d < 0.5) & (P.on[:, :, 2] > 0.4), '#ffffff')
    P.fill('hole', pt.ramp('#7a90b0', 6, dark=0.6), tone=sh, base=-0.35, brush=False)
    fc = face.Face(P, c=(0, -6.4, HC + 0.6), axis=(0, -1, 0), where=P.region('white') | P.region('cream') | P.region('crown'), seed=61)
    fc.species('hedgehog')  # (small round bead eyes: 'weasel' drew them half the face)
    fc.eyes('oval', spread=6.0, size=0.6, dy=0.8)
    fm = face.Face(P, c=(0, -8.6, HC - 1.6), axis=(0, -1, 0), where=P.region('cream'), seed=62)
    fm.whiskers(0, 0.4, spread=2.2, n=3, length=3.6, weight=0.18)
    fm.mouth('w', w=2.4, dy=-0.8, weight=0.32)
    for sx in (1, -1):
        fe = face.Face(P, c=(sx * 4.4, -1.4, HC + 4.0), axis=(0, -1, 0), where=P.region('white'), seed=63)
        fe.patch(0, -0.2, 0.9, 1.0, '#f0b8b8')
    P.lines(['white', 'cream', 'crown'], ['black', 'nose'], step=1)


def build_hoopsnake():
    """THE HOOP SNAKE: biting its own tail, rolled up on edge into a hoop, its tail's stinger sticking out past its jaws,
    on a pin through a peg at the top of its steep bank. The hoop spins on the pin (it rolls)."""
    plinth(32, 24)
    G = BH + 1.4
    gr, grh = mound('bank', 31.4, 23.4, 1.8, ('dirt', [('grass', lambda C, N: (noise3(C, 1.0, 0.45, 23) > -0.1) & (N[:, 2] > 0.5))]),
                    sculpt=rough(0.3, 0.7, 23, zmin=BH + 0.3))
    add(STATIC, gr, grh)
    RH = 14.0              # the hoop's radius
    CZ = G + RH + 3.2      # its centre
    PIV[:] = [0.0, 0.0, CZ]
    # the peg behind it with the pin
    pg, pgh = box('peg', (4.0, 4.0, CZ - G + 3.0), (0, 5.6, (CZ + G + 3.0) / 2 - 0.4), bevel=0.8, region='wood')
    pin, pinh = tubep('pin', [(0, 6.0, CZ), (0, -1.6, CZ)], [1.0, 1.0], n=8, tris=24, region='brass', cap0='flat', cap1='round')
    add(STATIC, tk.join([pg, pin], 'peg'), [pgh, pinh])
    # the hoop: a body tube round the circle, thick behind the head, tapering into the jaws
    a0, a1 = math.radians(64), math.radians(64 + 335)
    A = np.linspace(a0, a1, 26)
    pts = [(RH * math.cos(a), 0.0, CZ + RH * math.sin(a)) for a in A]
    t = (A - a0) / (a1 - a0)
    radii = list(3.1 - 1.6 * t ** 1.6)
    cage = tk.tube('hoop', pts, radii, n=10, up=(0, -1, 0), cap0='round', cap1='point')
    hp, hph = tk.lowhigh(cage, 'hoop', lo=1, hi=2, region=('scales', [('belly', lambda C, N: (C[:, 0] * N[:, 0] + (C[:, 2] - CZ) * N[:, 2]) < -0.55 * np.hypot(C[:, 0], C[:, 2] - CZ))]))
    tk.decimate(hp, 300)
    add(MOV, hp, hph)
    # the stinger out past the head
    ta = a1 + math.radians(6)
    tip = (RH * math.cos(ta), 0.0, CZ + RH * math.sin(ta))
    d = np.array((-math.sin(ta), 0.0, math.cos(ta)))
    st, sth = tubep('stinger', [tip, tuple(np.array(tip) + d * 3.4)], [1.1, 0.3], n=6, tris=14, region='sting', cap1='point')
    add(MOV, st, sth)
    # the head at a0, looking back along the hoop, jaws round the tail
    ha = a0 - math.radians(4)
    hc = np.array((RH * math.cos(ha), 0.0, CZ + RH * math.sin(ha)))
    fwd = np.array((math.sin(ha), 0.0, -math.cos(ha)))  # back along the circle (toward the tail)
    out = np.array((math.cos(ha), 0.0, math.sin(ha)))
    HR = [R(hc - fwd * 3.0, 6.4, 3.0, 3.0), R(hc + fwd * 0.6 + out * 0.4, 8.4, 3.8, 3.4), R(hc + fwd * 4.4 + out * 0.6, 7.6, 3.2, 3.0),
          R(hc + fwd * 7.0 + out * 0.4, 5.6, 2.2, 2.2)]
    cage = tk.loft('head', HR, n=12, up=tuple(out), cap0='round', cap1='round')
    hd, hdh = tk.lowhigh(cage, 'head', lo=1, hi=2, region=('scales', [('belly', lambda C, N: (N @ out) < -0.6)]))
    tk.decimate(hd, 140)
    add(MOV, hd, hdh)
    for sx in (1, -1):  # big eye bumps on the head's top
        e, eh = lumps(f'eye{sx}', [(tuple(hc + fwd * 2.6 + out * 3.0 + np.array((0, sx * 2.6, 0))), 1.0)], 1.5, 'scales', tris_each=14)
        add(MOV, e, eh)
    return G


def paint_hoopsnake(P, sh, pt, face):
    G = BH + 1.4
    RH, CZ = 14.0, G + 14.0 + 3.2
    sc = P.region('scales')
    P.fill('scales', pt.ramp('#4e7a3a', 7, shift=0.07), tone=sh, base=0.05, brush='scale', tex='scale')
    # a black diamond chain down the back (in hoop angle)
    ang = np.arctan2(P.Z - CZ, P.X)
    k = np.mod(ang * 24 / (2 * math.pi), 1.0)
    dia = sc & (np.abs(k - 0.5) * 2.2 + np.abs(P.Y) / 2.2 < 0.9) & (np.hypot(P.X, P.Z - CZ) > RH - 0.6)
    P.fill(dia, pt.ramp('#1e2418', 6), tone=sh, base=0.0, brush='scale', tex='scale')
    P.fill(dia & (np.abs(k - 0.5) * 2.2 + np.abs(P.Y) / 2.2 < 0.45), pt.ramp('#c8b040', 6), tone=sh, base=0.1, brush=False)
    P.fill('belly', pt.ramp('#e8d890', 7, shift=0.05), tone=sh, base=0.15, brush='scale', tex='scale')
    bm = P.region('belly')
    P.fill(bm & (np.mod(ang * 60 / (2 * math.pi), 1.0) < 0.14), pt.ramp('#b8a060', 6), tone=sh, base=0.0, brush=False)  # belly scutes
    P.fill('sting', pt.ramp('#c83a2a', 6), tone=sh, base=0.15, brush='gloss')
    P.fill(P.region('sting') & (np.hypot(P.X, P.Z - CZ) > 0) & (P.Z > CZ + RH - 0.5), pt.ramp('#1a1210', 5), tone=sh, base=0.1, brush=False)
    P.fill('wood', pt.ramp('#8a6a46', 7, shift=0.06), tone=sh, base=0.05, brush={'preset': 'wood', 'flow': 'along', 'axis': (0, 0, 1)})
    P.fill('brass', pt.ramp('#c8a048', 6, dark=0.6, light=0.6), tone=sh * 1.3, base=0.1, brush='metal')
    P.fill('dirt', pt.ramp('#7a5a3a', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'skin', 'L': 2.0})
    P.fill('grass', pt.ramp('#5e7a32', 7, shift=0.07), tone=sh, base=0.05, brush={'preset': 'fur', 'L': 1.6, 'W': 0.3})
    a0 = math.radians(60)
    hc = np.array((RH * math.cos(a0), 0.0, CZ + RH * math.sin(a0)))
    fwd = np.array((math.sin(a0), 0.0, -math.cos(a0)))
    out = np.array((math.cos(a0), 0.0, math.sin(a0)))
    for sx in (1, -1):
        c = hc + fwd * 2.6 + out * 3.4 + np.array((0, sx * 2.6, 0))
        fe = face.Face(P, c=tuple(c), axis=(0, sx, 0.0), up=tuple(out), where=sc, seed=70 + sx)
        fe.species('snake')
        fe.dot(0, 0, 1.2, 1.1)
    P.lines(['scales'], ['belly', 'sting'], step=1)


def build_hound():
    """THE AXEHANDLE HOUND: the camp's scruffy black-and-tan mutt, long in the body, ears up, proud of itself, an axe
    handle in its jaws. Behind it on the chopping block, the axe head it took the handle from. The tail wags."""
    plinth(34, 26)
    G = BH + 1.2
    gr, grh = mound('yard', 33.4, 25.4, 1.4, ('dirt', [('chips', lambda C, N: noise3(C, 1.0, 0.8, 31) > 0.55)]), sculpt=rough(0.2, 0.8, 31, zmin=BH + 0.2))
    add(STATIC, gr, grh)
    bk = tk.lathe('block', [(0, G - 0.3), (5.8, G - 0.3), (6.0, G + 2.6), (5.8, G + 6.4), (0, G + 6.6)], n=14, centre=(11.0, -7.0, 0))
    bkh = tk.copy(bk, 'block_hi')
    tk.subsurf(bkh, 1, keep_corners=True)
    tk.regions(bkh, 'bark', [('endgrain', lambda C, N: N[:, 2] > 0.7)])
    ax, axh = box('axehead', (6.4, 1.6, 4.2), (11.4, -7.6, G + 7.8), bevel=0.4, region=('steel', [('edge', lambda C, N: C[:, 2] < G + 6.6)]))
    for o in (ax, axh):
        tk.rotate(o, -14, 'Y', pivot=(11.4, -7.6, G + 6.6))
    add(STATIC, tk.join([bk, ax], 'block'), [bkh, axh])
    # the dog: body along X (chest at -X), sitting up a little at the front
    i0 = len(STATIC)
    B = [R((-8.4, 0, G + 11.6), 9.6, 5.2, 5.6), R((-4.4, 0, G + 11.4), 11.0, 5.6, 5.8), R((1.0, 0, G + 10.8), 10.0, 5.0, 4.6),
         R((5.8, 0, G + 10.6), 10.6, 5.2, 4.8), R((8.6, 0, G + 10.4), 8.0, 4.0, 3.8)]
    cage = tk.loft('body', B, n=16, up=(0, 0, 1), cap0='round', cap1='round')
    b, bh = tk.lowhigh(cage, 'body', lo=1, hi=2, region=('tan', [('black', lambda C, N: (N[:, 2] > 0.2) & (C[:, 0] > -8.0))]))
    tk.decimate(b, 260)
    add(STATIC, b, bh)
    for sx, x, k in ((1, -7.0, 1.0), (-1, -7.0, 1.0), (1, 6.4, 1.1), (-1, 6.4, 1.1)):
        lp = [(x, sx * 3.2, G + 9.6), (x + (1.6 if x > 0 else 0), sx * 3.4, G + 5.0), (x - (0.4 if x > 0 else 0), sx * 3.4, G + 1.6)]
        lg, lgh = tubep(f'leg{sx}{x}', lp, [3.0 * k, 2.2 * k, 1.9 * k], n=8, tris=40, region='tan')
        pw, pwh = box(f'paw{sx}{x}', (3.8, 3.0, 1.9), (x - 1.0, sx * 3.4, G + 0.95), bevel=0.8, region='tan')
        add(STATIC, tk.join([lg, pw], f'leg{sx}{x}'), [lgh, pwh])
    nk, nkh = tubep('neck', [(-8.6, 0, G + 13.0), (-10.6, -1.0, G + 18.0)], [3.6, 3.2], n=8, tris=36, region=('tan', [('black', lambda C, N: N[:, 0] > 0.5)]))
    add(STATIC, nk, nkh)
    # the head, turned three-quarters to you, ears up, the handle crosswise in its jaws
    hx, hy, hz = -11.4, -2.6, G + 21.0
    HR = [R((hx, hy + 1.2, hz - 4.0), 7.6, 3.4, 3.4), R((hx, hy + 0.2, hz - 1.8), 11.0, 4.8, 5.0), R((hx, hy, hz + 1.2), 11.6, 5.2, 5.0),
          R((hx, hy + 0.6, hz + 3.8), 8.6, 3.8, 4.0)]
    h, hh = loftp('head', HR, up=(0, -1, 0), n=14, tris=170, cap0='round', cap1='round',
                  region=('tan', [('black', lambda C, N: (N[:, 1] > -0.2) & (C[:, 2] > hz + 1.0))]))
    mz = tk.loft('muzzle', [R((hx, hy - 3.4, hz - 1.4), 6.6, 2.6, 2.6), R((hx, hy - 6.2, hz - 1.8), 5.2, 2.1, 2.1), R((hx, hy - 7.4, hz - 2.0), 4.0, 1.7, 1.7)],
                 n=10, up=(0, 0, 1), cap0='round', cap1='round')
    m, mh = tk.lowhigh(mz, 'muzzle', lo=1, hi=2, region=('tan', [('black', lambda C, N: (N[:, 2] > 0.6) & (C[:, 1] > hy - 6.0))]))
    tk.decimate(m, 60)
    ns, nsh = lumps('nose', [((hx, hy - 8.0, hz - 1.2), 1.0)], 1.3, 'nose', tris_each=14, squash=(1.2, 0.8, 0.8))
    ears = []
    for sx in (1, -1):
        e, eh = slabp(f'ear{sx}', [(-2.4, 0), (2.4, 0), (0.6, 6.4)], 1.2, plane='XZ', at=0.0, bevel=0.45, region=('black', [('earin', lambda C, N: N[:, 1] < -0.5)]),
                      ops=(('move', (hx + sx * 3.4, hy + 1.4, hz + 3.6)), ('rot', -sx * 16, 'Y', (hx + sx * 3.4, hy, hz + 3.6))))
        ears.append((e, eh))
    hd = tk.join([h, m, ns] + [e[0] for e in ears], 'head')
    add(STATIC, hd, [hh, mh] + nsh + [e[1] for e in ears])
    hl, hlh = tubep('handle', [(hx - 5.8, hy - 4.8, hz - 3.2), (hx, hy - 5.6, hz - 2.6), (hx + 5.8, hy - 4.6, hz - 2.0)], [0.95, 0.95, 1.1], n=8, tris=30,
                    region='hickory', cap0='round', cap1='round')
    add(STATIC, hl, hlh)
    for lo_, his_ in STATIC[i0:]:  # the dog stands back from the block
        for o in [lo_] + his_:
            tk.move(o, (0, 3.0, 0))
    # ---- the tail (the gimmick): up and plumed, wagging at its root
    PIV[:] = [9.4, 3.0, G + 12.0]
    tp = [(9.0, 3.0, G + 11.6), (12.4, 3.0, G + 14.6), (14.2, 3.0, G + 18.6), (14.0, 3.0, G + 22.4)]
    tl, tlh = tubep('tail', tp, [2.0, 2.6, 2.4, 1.0], n=8, tris=50, region=('black', [('tan', lambda C, N: C[:, 2] > G + 20.6)]), cap1='point')
    add(MOV, tl, tlh)
    return G


def paint_hound(P, sh, pt, face):
    G = BH + 1.2
    hx, hy, hz = -11.4, 0.4, G + 21.0
    fur = {'preset': 'fur', 'L': 2.0}
    P.fill('tan', pt.ramp('#b8783a', 7, shift=0.07), tone=sh, base=0.05, brush=fur)
    P.fill('black', pt.ramp('#262022', 7, light=0.45), tone=sh, base=0.1, brush=fur)
    P.fill('earin', pt.ramp('#c89078', 6), tone=sh, base=0.0, brush='skin', tex=False)
    P.fill('nose', pt.ramp('#1a1616', 5, light=0.6), tone=sh, base=0.2, brush='frog', tex=False)
    P.fill('hickory', pt.ramp('#d8b47a', 7, shift=0.05), tone=sh, base=0.1, brush={'preset': 'wood', 'flow': 'along', 'axis': (1, 0, 0)})
    hm = P.region('hickory')  # chew marks
    P.flat(hm & (np.mod(P.X * 1.3, 1.0) < 0.12) & (np.abs(P.X - hx) > 3.0) & (P.on[:, :, 2] > 0.2), '#8a6a40')
    P.fill('bark', pt.ramp('#6a5442', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'wood', 'flow': 'along', 'axis': (0, 0, 1), 'W': 0.6})
    P.fill('endgrain', pt.ramp('#c8a678', 7, shift=0.05), tone=sh, base=0.15, brush=False)
    em = P.region('endgrain')
    rr = np.hypot(P.X - 11.0, P.Y + 7.0)
    P.fill(em & (np.mod(rr * 1.1, 1.0) < 0.16), pt.ramp('#9a7a52', 6), tone=sh, base=0.0, brush=False)   # growth rings
    P.fill(em & (np.abs(P.Y + 7.6) < 0.6) & (np.abs(P.X - 11.4) < 3.0), pt.ramp('#5a4430', 6), tone=sh, base=-0.2, brush=False)  # the cut
    P.fill('steel', pt.ramp('#8a9098', 7, dark=0.7, light=0.6, shift=0.05), tone=sh * 1.4, base=0.05, brush='metal')
    P.fill('edge', pt.ramp('#d0d4d8', 6), tone=sh, base=0.3, brush='metal')
    P.fill('dirt', pt.ramp('#6e5640', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'skin', 'L': 2.0})
    P.fill('chips', pt.ramp('#d8b884', 6), tone=sh, base=0.2, brush={'preset': 'wood', 'L': 2.0})
    fc = face.Face(P, c=(hx, hy - 4.6, hz + 0.6), axis=(0, -1, 0), where=P.region('tan') | P.region('black'), seed=81)
    fc.species('hedgehog')
    fc.eyes('oval', spread=6.0, size=0.5, dy=0.6, uneven=0.12)
    fc.brows('raised', spread=6.0, dy=2.4, w=2.0, weight=0.35)
    for sx in (1, -1):  # the tan brow spots of a black-and-tan
        fe = face.Face(P, c=(hx + sx * 3.0, hy - 4.4, hz + 2.6), axis=(0, -1, 0), where=P.region('black') | P.region('tan'), seed=82)
        fe.patch(0, 0, 0.9, 0.7, '#c08040')
    P.lines(['tan'], ['black', 'nose'], step=1)


def build_gouger():
    """THE SIDEHILL GOUGER: a tawny doe with goat's horns and its right legs shorter than its left, on the side of its
    own little knoll, uphill on its right. It walks round its hill."""
    plinth(30, 30)
    G = BH - 0.2
    kn = tk.lathe('knoll', [(0, G), (14.4, G), (14.0, G + 1.6), (11.0, G + 5.4), (7.0, G + 10.8), (3.2, G + 14.6), (0, G + 15.4)], n=18)
    kh = tk.copy(kn, 'knoll_hi')
    tk.subsurf(kh, 2)
    rough(0.35, 0.6, 41, zmin=G + 0.8)(kh)
    tk.regions(kh, 'grass', [('rock', lambda C, N: noise3(C, 1.0, 0.5, 42) > 0.7), ('path', lambda C, N: np.abs(np.hypot(C[:, 0], C[:, 1]) - 7.0) < 1.8)])
    add(STATIC, kn, kh)
    stones = lumps('stones', [((-9.0, 7.0, G + 4.6), 1.0), ((10.6, 4.0, G + 3.6), 0.8), ((2.0, 10.0, G + 6.0), 0.7)], 1.6, 'rock', tris_each=12, squash=(1.1, 1.0, 0.7))
    add(STATIC, stones[0], stones[1])
    PIV[:] = [0.0, 0.0, G]
    # the gouger on the front of the knoll, walking toward -X, uphill (+Y, toward the top) on its right
    def ground(x, y):
        r = math.hypot(x, y)
        return G + 15.6 - r * 1.04 if r < 13.4 else G + 1.4
    yb = -7.0
    zb = ground(0, yb) + 6.4
    B = [R((-6.4, yb, zb + 0.6), 7.4, 4.0, 4.0), R((-3.0, yb, zb + 0.2), 8.4, 4.4, 4.6), R((1.4, yb, zb), 7.8, 4.0, 4.0),
         R((5.2, yb, zb + 0.2), 8.0, 4.2, 4.0), R((7.4, yb, zb + 0.4), 5.6, 3.0, 2.8)]
    cage = tk.loft('body', B, n=14, up=(0, 0, 1), cap0='round', cap1='round')
    b, bh = tk.lowhigh(cage, 'body', lo=1, hi=2, region=('coat', [('white', lambda C, N: N[:, 2] < -0.5)]))
    tk.decimate(b, 220)
    add(MOV, b, bh)
    for x, sy in ((-5.0, 1), (-5.0, -1), (5.0, 1), (5.0, -1)):  # right legs (+Y, uphill) short, left legs long
        y = yb + sy * 2.4
        gz = ground(x, y + sy * 0.8)
        top = (x, y, zb - 1.0)
        lp = [top, (x + 0.3, y + sy * 0.3, (zb - 1.0 + gz) / 2), (x - 0.3, y + sy * 0.6, gz + 1.2)]
        lg, lgh = tubep(f'leg{x}{sy}', lp, [2.0, 1.2, 1.0], n=8, tris=30, region=('coat', [('white', lambda C, N: N[:, 0] * 0 + 1 > 2)]))
        hf, hfh = box(f'hoof{x}{sy}', (1.6, 1.6, 1.4), (x - 0.3, y + sy * 0.6, gz + 0.6), bevel=0.4, region='hoof')
        add(MOV, tk.join([lg, hf], f'leg{x}{sy}'), [lgh, hfh])
    tl, tlh = slabp('tail', [(-1.0, 0), (1.0, 0), (0.4, 2.6), (-0.4, 2.6)], 1.2, plane='XZ', at=yb, bevel=0.4, region=('coat', [('white', lambda C, N: N[:, 0] > 0.5)]),
                    ops=(('rot', -120, 'Y', (0, 0, 0)), ('move', (8.0, 0, zb + 2.0))))
    add(MOV, tl, tlh)
    # neck and head, turned to look at you
    nk, nkh = tubep('neck', [(-6.4, yb, zb + 1.6), (-8.4, yb - 1.4, zb + 5.6), (-9.0, yb - 2.2, zb + 8.0)], [2.6, 2.1, 2.0], n=8, tris=34,
                    region=('coat', [('white', lambda C, N: N[:, 1] < -0.6)]))
    hx, hy, hz = -9.2, yb - 3.4, zb + 10.2
    HR = [R((hx, hy + 1.4, hz - 2.6), 5.0, 2.6, 2.6), R((hx, hy + 0.4, hz - 0.6), 7.4, 3.4, 3.4), R((hx, hy, hz + 1.6), 7.2, 3.4, 3.2),
          R((hx, hy + 0.6, hz + 3.0), 4.6, 2.2, 2.4)]
    h, hh = loftp('head', HR, up=(0, -1, 0), n=12, tris=120, cap0='round', cap1='round',
                  region=('coat', [('white', lambda C, N: (N[:, 1] < -0.6) & (C[:, 2] < hz - 1.0))]))  # (it had no paint region: it came out black)
    mz = tk.loft('muzzle', [R((hx, hy - 2.4, hz - 0.6), 4.6, 1.9, 2.0), R((hx, hy - 5.4, hz - 1.4), 3.4, 1.5, 1.6)], n=10, up=(0, 0, 1), cap0='round', cap1='round')
    m, mh = tk.lowhigh(mz, 'muzzle', lo=1, hi=2, region=('coat', [('white', lambda C, N: N[:, 2] < -0.3), ('nose', lambda C, N: C[:, 1] < hy - 5.6)]))
    tk.decimate(m, 40)
    parts = [h, m, nk]
    his = [hh, mh, nkh]
    for sx in (1, -1):
        e, eh = slabp(f'ear{sx}', [(-1.2, 0), (1.2, 0), (0.2, 3.6)], 0.9, plane='XZ', at=0, bevel=0.35, region=('coat', [('earin', lambda C, N: N[:, 1] < -0.5)]),
                      ops=(('rot', sx * 70, 'Y', (0, 0, 0)), ('move', (hx + sx * 3.6, hy + 1.0, hz + 1.6))))
        hp = [(hx + sx * 1.6, hy + 0.8, hz + 3.2), (hx + sx * 2.8, hy + 2.6, hz + 5.6), (hx + sx * 3.0, hy + 5.0, hz + 6.4), (hx + sx * 2.6, hy + 6.6, hz + 5.0)]
        hn, hnh = tubep(f'horn{sx}', hp, [0.9, 0.8, 0.6, 0.25], n=6, tris=24, region='horn', cap1='point')
        parts += [e, hn]
        his += [eh, hnh]
    add(MOV, tk.join(parts, 'head'), his)
    return G


def paint_gouger(P, sh, pt, face):
    G = BH - 0.2
    yb = -7.0
    zb = G + 15.6 - 7.0 * 1.04 + 6.4
    hx, hy, hz = -9.2, yb - 3.4, zb + 10.2
    fur = {'preset': 'fur', 'L': 1.6}
    P.fill('coat', pt.ramp('#a8743e', 7, shift=0.07), tone=sh, base=0.05, brush=fur)
    P.fill('white', pt.ramp('#f0e6d4', 7, shift=0.05), tone=sh, base=0.15, brush=fur)
    P.fill('earin', pt.ramp('#d8a890', 6), tone=sh, base=0.0, brush=False)
    P.fill('nose', pt.ramp('#2a2220', 5), tone=sh, base=0.1, brush=False)
    P.fill('hoof', pt.ramp('#2e2622', 5), tone=sh, base=0.1, brush='gloss')
    P.fill('horn', pt.ramp('#3a3028', 6, light=0.5), tone=sh, base=0.1, brush={'preset': 'shell', 'flow': 'along', 'axis': (0, 1, 0)})
    P.fill(P.region('horn') & (np.mod(P.Y * 1.6, 1.0) < 0.2), pt.ramp('#6a5a48', 5), tone=sh, base=0.0, brush=False)   # ridges
    P.fill('grass', pt.ramp('#6a8436', 7, shift=0.07), tone=sh, base=0.05, brush={'preset': 'fur', 'L': 1.6, 'W': 0.3})
    P.fill('path', pt.ramp('#8a6a48', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'skin', 'L': 2.0})
    P.fill('rock', pt.ramp('#8e8a84', 6), tone=sh, base=0.05, brush='shell')
    fc = face.Face(P, c=(hx, hy - 3.6, hz + 0.6), axis=(0, -1, 0), where=P.region('coat') | P.region('white'), seed=91)
    fc.species('deer')
    fc.eyes('oval', spread=4.8, size=0.5, dy=0.6, lashes=2)
    fc.blush(7.6, -1.6, rx=1.2, ry=0.7, col='#e09a86')
    P.lines(['coat'], ['white', 'hoof', 'horn'], step=1)


def build_hidebehind():
    """THE HIDEBEHIND (the secret chase figure): a gaunt black-haired thing with a bare skull of a face and two points
    of green light for eyes, peeking round a spruce trunk, its long hooked fingers over the bark. Glow-in-the-dark vinyl.
    It slides back behind the tree and peeks out again."""
    plinth(30, 28)
    G = BH + 1.2
    gr, grh = mound('floor', 29.4, 27.4, 1.4, ('needles', [('moss', lambda C, N: noise3(C, 1.0, 0.6, 51) > 0.3)]), sculpt=rough(0.25, 0.8, 51, zmin=BH + 0.2))
    add(STATIC, gr, grh)
    TX, TY = 2.6, 1.4
    rings = [R((TX, TY, G - 0.4), 15.0, 7.6, 7.6, e=2.2), R((TX, TY, G + 3.0), 11.0, 5.4, 5.4, e=2.2), R((TX, TY, G + 26.0), 9.8, 4.9, 4.9, e=2.2),
             R((TX, TY, G + 45.0), 8.8, 4.4, 4.4, e=2.2)]
    cage = tk.loft('trunk', rings, n=12, up=(0, -1, 0), cap0='flat', cap1='flat')
    tr, trh = tk.lowhigh(cage, 'trunk', lo=1, hi=2, region=('bark', [('wood', lambda C, N: N[:, 2] > 0.7)]),
                         sculpt=lambda h: tk.deform(h, lambda V: V + np.stack([np.zeros(len(V)), np.zeros(len(V)),
                                                                                    np.where(V[:, 2] > G + 44, 2.4 * np.sin(np.arctan2(V[:, 1] - TY, V[:, 0] - TX) * 3), 0)], 1)))
    tk.decimate(tr, 160)
    stubs = [tubep(f'stub{i}', p, [1.0, 0.5], n=6, tris=14, region='bark', cap1='point') for i, p in enumerate((
        [(TX + 4.0, TY - 1.0, G + 34.0), (TX + 9.0, TY - 2.0, G + 37.0)], [(TX - 3.6, TY + 2.0, G + 40.0), (TX - 7.4, TY + 3.6, G + 43.0)],
        [(TX + 3.0, TY + 2.6, G + 24.0), (TX + 7.0, TY + 5.0, G + 25.0)]))]
    add(STATIC, tk.join([tr] + [s[0] for s in stubs], 'trunk'), [trh] + [s[1] for s in stubs])
    fern = [slabp(f'fern{i}', [(0, 0), (1.4, 2.2), (0.6, 7.0), (-0.6, 7.6), (-1.0, 3.0)], 0.6, plane='XZ', at=0, bevel=0.2, region='fern',
                  ops=(('rot', ang, 'Y', (0, 0, 0)), ('rot', yaw, 'Z', (0, 0, 0)), ('move', (-9.0, -8.0, G)))) for i, (ang, yaw) in enumerate(((-30, 10), (25, -20), (-5, 40)))]
    add(STATIC, tk.join([f[0] for f in fern], 'fern'), [f[1] for f in fern])
    # ---- the hidebehind (the gimmick: it slides back behind the trunk and peeks out again)
    PIV[:] = [0.0, 4.0, G]
    BX, BY = -5.6, 4.4   # its body, mostly behind the trunk
    TR = [R((BX + 1.0, BY, G + 14.0), 7.0, 3.2, 3.2), R((BX, BY, G + 20.0), 8.6, 3.8, 4.0), R((BX - 0.4, BY - 0.6, G + 26.0), 10.4, 4.2, 4.6),
          R((BX - 0.6, BY - 1.0, G + 30.4), 9.0, 3.4, 4.2), R((BX - 1.4, BY - 2.4, G + 32.6), 4.0, 2.0, 2.0)]
    t, th = loftp('torso', TR, up=(0, -1, 0), n=12, tris=150, cap0='round', cap1='round',
                  region=('skin', [('hair', lambda C, N: (N[:, 1] > -0.3) | (C[:, 0] < BX - 3.2))]))
    for sx, lx in ((1, BX + 2.0), (-1, BX - 2.4)):  # long legs down behind the tree
        lp = [(lx, BY + 0.4, G + 14.4), (lx - 0.8, BY - 1.6, G + 8.0), (lx, BY + 0.4, G + 1.0)]
        lg, lgh = tubep(f'leg{sx}', lp, [2.4, 1.6, 1.2], n=8, tris=34, region='skin')
        ft, fth = box(f'foot{sx}', (2.4, 4.6, 1.2), (lx, BY - 1.6, G + 0.6), bevel=0.5, region='claw')
        t = tk.join([t, lg, ft], 'torso')
        th = [th] if not isinstance(th, list) else th
        th += [lgh, fth]
    HC = (BX - 3.6, BY - 4.6, G + 37.0)
    hx, hy, hz = HC
    HR = [R((hx + 0.6, hy + 2.6, hz - 5.6), 5.6, 2.8, 3.0), R((hx, hy + 0.8, hz - 3.4), 8.8, 4.4, 4.2), R((hx, hy, hz + 0.8), 10.6, 5.4, 5.2),
          R((hx, hy + 0.8, hz + 4.6), 10.0, 5.2, 5.4), R((hx, hy + 1.8, hz + 7.0), 6.0, 3.0, 3.4)]
    h, hh = loftp('head', HR, up=(0, -1, 0), n=12, tris=150, cap0='round', cap1='round',
                  region=('bone', [('hair', lambda C, N: (N[:, 1] > 0.3) & (C[:, 2] > hz - 1.0))]))
    jw = tk.loft('jaw', [R((hx, hy - 1.4, hz - 4.6), 7.0, 2.0, 2.0), R((hx, hy - 5.8, hz - 5.0), 5.0, 1.6, 1.6), R((hx, hy - 8.0, hz - 4.8), 3.2, 1.2, 1.2)],
                 n=10, up=(0, 0, 1), cap0='round', cap1='round')
    j, jh = tk.lowhigh(jw, 'jaw', lo=1, hi=2, region='bone')
    tk.decimate(j, 40)
    hair = lumps('hanks', [((hx - 4.8, hy + 2.4, hz + 1.0), 1.0), ((hx + 4.2, hy + 3.0, hz + 0.6), 0.9), ((hx, hy + 4.2, hz + 5.0), 1.0),
                           ((BX - 4.4, BY - 1.0, G + 28.0), 1.1), ((BX - 4.8, BY + 0.6, G + 22.0), 0.9)], 2.2, 'hair', tris_each=16, squash=(0.8, 0.8, 1.4))
    # the long arm round the trunk's left edge, four long hooked fingers on the bark at the front
    SH = (BX - 3.8, BY - 1.4, G + 30.0)
    ap = [SH, (BX - 6.6, BY - 5.6, G + 26.0), (TX - 6.6, TY - 4.6, G + 28.0)]
    ar, arh = tubep('arm', ap, [1.8, 1.3, 1.0], n=8, tris=40, region='skin')
    hand, handh = box('hand', (2.6, 2.0, 3.2), (TX - 6.0, TY - 5.4, G + 28.6), bevel=0.6, region='skin')
    fingers = []
    for k in range(4):
        z = G + 26.8 + k * 1.2
        a0 = math.atan2(-5.4, -6.0)
        pts = [(TX + 7.4 * math.cos(a0 + d), TY + 6.6 * math.sin(a0 + d), z) for d in (0.0, 0.35, 0.6)]
        fingers.append(tubep(f'finger{k}', pts, [0.55, 0.45, 0.25], n=6, tris=16, region='claw' if k == 99 else 'skin', cap1='point'))
    mov = tk.join([t, h, j, hair[0], ar, hand] + [f[0] for f in fingers], 'hidebehind')
    add(MOV, mov, th + [hh, jh] + hair[1] + [arh, handh] + [f[1] for f in fingers])
    return G


def paint_hidebehind(P, sh, pt, face):
    G = BH + 1.2
    BX, BY = -5.6, 4.4
    hx, hy, hz = BX - 3.6, BY - 4.6, G + 37.0
    GLOW = pt.ramp('#cfe8c0', 7, dark=0.5, shift=0.1)   # glow-in-the-dark vinyl: pale green-white
    P.fill('skin', GLOW, tone=sh, base=0.05, brush='skin', tex=False)
    P.fill('bone', pt.ramp('#e2f0d4', 7, dark=0.5, shift=0.08), tone=sh, base=0.15, brush='skin', tex=False)
    sm = P.region('skin')  # ribs and spine knobs painted in a cooler green
    P.fill(sm & (np.mod((P.Z - G) * 0.55, 1.0) < 0.22) & (P.Z > G + 18) & (P.Z < G + 29) & (P.Y < BY - 2.6), pt.ramp('#8aa888', 6), tone=sh, base=-0.05, brush=False)
    P.fill('hair', pt.ramp('#2c3430', 7, light=0.4), tone=sh, base=0.05, brush={'preset': 'fur', 'L': 3.2, 'W': 0.5})
    P.fill('claw', pt.ramp('#1c201e', 5), tone=sh, base=0.1, brush='gloss')
    P.fill('bark', pt.ramp('#4a3a2e', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'wood', 'flow': 'along', 'axis': (0, 0, 1), 'W': 0.7})
    bm = P.region('bark')
    P.fill(bm & (np.mod(np.arctan2(P.Y - 1.4, P.X - 2.6) * 6.0 + 0.5 * np.sin(P.Z * 0.4), 1.0) < 0.2), pt.ramp('#241c16', 6), tone=sh, base=-0.15, brush=False)
    P.fill('wood', pt.ramp('#b09674', 6), tone=sh, base=0.1, brush=False)
    P.fill('needles', pt.ramp('#6a4e34', 7, shift=0.06), tone=sh, base=0.0, brush={'preset': 'fur', 'L': 1.2, 'W': 0.3, 'tilt': 80})
    P.fill('moss', pt.ramp('#466a30', 7, shift=0.07), tone=sh, base=0.05, brush='fur', tex=False)
    P.fill('fern', pt.ramp('#4e7a34', 6, shift=0.07), tone=sh, base=0.1, brush={'preset': 'feather', 'L': 1.6})
    fc = face.Face(P, c=(hx, hy - 5.4, hz + 0.6), axis=(-0.3, -1, 0), where=P.region('bone'), seed=101)
    for sx in (-1, 1):  # deep black sockets, two points of green light
        fc.patch(sx * 2.6, 0.8, 1.9, 1.5, '#141a16')
        fc.patch(sx * 2.6, 0.8, 0.7, 0.65, '#9cff7a')
    fc.patch(0, -1.8, 0.7, 0.6, '#141a16')
    fc.mouth('gritted', w=5.6, dy=-4.6, weight=0.45, teeth=7)
    P.lines(['skin', 'bone'], ['hair', 'claw'], step=1)


BUILD = {'hodag': (build_hodag, paint_hodag), 'nessie': (build_nessie, paint_nessie), 'squonk': (build_squonk, paint_squonk),
         'agropelter': (build_agropelter, paint_agropelter), 'teakettler': (build_teakettler, paint_teakettler),
         'wasset': (build_wasset, paint_wasset), 'hoopsnake': (build_hoopsnake, paint_hoopsnake), 'hound': (build_hound, paint_hound),
         'gouger': (build_gouger, paint_gouger), 'hidebehind': (build_hidebehind, paint_hidebehind)}
build_fn, paint_fn = BUILD[FID]
build_fn()


# ------------------------------------------------------------------ parts
def part(name, group, kind='matte'):
    if not group:
        return
    lo = tk.join([g[0] for g in group], name)
    his = [h for g in group for h in g[1]]
    F.part(name, lo, his, bone=name, kind=kind)


part('body', STATIC)
part('mov', MOV)
F.log('tris', F.tris(), {p.name: tk.tri_count(p.low) for p in F.parts}, 'pivot', PIV)
OUT = os.path.join(F.out, F.id)

if '--preview' in ARGS:
    lows = [p.low for p in F.parts]
    highs = [h for p in F.parts for h in p.highs]
    V = np.concatenate([tk.verts(o) for o in lows])
    c = (V.min(0) + V.max(0)) / 2
    D = float(np.ptp(V, axis=0).max())
    tk.preview(OUT + '_p1.png', highs, cam=((c[0] + 0.75 * D, c[1] - 1.7 * D, c[2] + 0.6 * D), tuple(c)), lens=60, res=(520, 520))
    tk.preview(OUT + '_p3.png', lows, cam=((c[0] + 0.75 * D, c[1] - 1.7 * D, c[2] + 0.6 * D), tuple(c)), lens=60, res=(520, 520))
    tk.preview(OUT + '_p4.png', lows, cam=((c[0] - 0.75 * D, c[1] + 1.7 * D, c[2] + 0.6 * D), tuple(c)), lens=60, res=(520, 520))
    sys.exit(0)

# ------------------------------------------------------------------ bake and paint
import paint as pt  # noqa: E402
import face  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

F.unwrap()
F.bake(ao_samples=24 if '--fast' in ARGS else 64, ao_dist=6.0, reuse='--repaint' in ARGS)


def type_mask(s, font, px):
    """the text set in a real typeface as a mask: rows x cols, True where ink (> 50 %).
    Blender's Python has no PIL, so typeset.py runs under the system python3."""
    out = os.path.join(tempfile.mkdtemp(prefix='typeset_'), 'm.npy')
    env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
    subprocess.run(['python3', os.path.join(HERE, 'typeset.py'), s, os.path.join(FONTS, font), str(px), out], check=True, env=env)
    return np.load(out)


def print_on(P, s, font, c, axis, width, height, col, where=None, up=(0, 0, 1), shadow=None, px=96):
    """pad-printed lettering on the surface: the string set in a real font, fitted into width x height (mm) round c"""
    m = type_mask(s, font, px)
    U, V, W, a = P.frame(c, axis, up)
    rows, cols = m.shape
    k = min(width / cols, height / rows)   # mm per font pixel
    face_ = (np.einsum('ijk,k->ij', P.on, a) > 0.3) & (np.abs(W) < 2.0) & P.mask
    if where is not None:
        face_ &= where
    ci = np.floor(U / k + cols / 2).astype(int)
    ri = np.floor(rows / 2 - V / k).astype(int)

    def hit(dc, dr):
        ok = face_ & (ci - dc >= 0) & (ci - dc < cols) & (ri - dr >= 0) & (ri - dr < rows)
        out = np.zeros_like(ok)
        out[ok] = m[(ri - dr)[ok], (ci - dc)[ok]]
        return out
    if shadow:
        d = max(1, int(round(0.18 / k)))
        P.flat(hit(d, d) & ~hit(0, 0), shadow)
    P.flat(hit(0, 0), col)


def paint(P):
    sh = P.shade(light=0.0, ao=0.85, cav=1.1)
    # the plinth: deep spruce-green lacquer (the secret: black, its lettering glow-green), the name in cream
    lac = pt.ramp('#1e3a2c' if not SECRET else '#141614', 6, shift=0.05, light=0.55)
    P.fill('base', lac, tone=sh * 1.3, base=0.05, brush='lacquer')
    P.fill('plate', lac, tone=sh * 1.3, base=0.0, brush='lacquer')
    ink = '#efe4c4' if not SECRET else '#b8f0a0'
    W_, D_ = DIM
    P.flat(P.region('plate') & (np.abs(P.Z - BH * 0.86) < 0.16) & (np.abs(P.X) < W_ / 2 - 2.4), '#c8a24a' if not SECRET else '#6ac060')
    P.flat(P.region('plate') & (np.abs(P.Z - BH * 0.16) < 0.16) & (np.abs(P.X) < W_ / 2 - 2.4), '#c8a24a' if not SECRET else '#6ac060')
    name = NAMES[FID]
    print_on(P, name, 'BarlowCondensed-ExtraBold.ttf', (-1.8, -D_ / 2, BH * 0.5), (0, -1, 0), W_ - 13.0, BH * 0.5, ink, where=P.region('plate'),
             shadow='#0c0e0c')
    print_on(P, f'No. {NUM[FID]:02d}', 'BarlowCondensed-SemiBold.ttf', (W_ / 2 - 3.4, -D_ / 2, BH * 0.5), (0, -1, 0), 3.6, 1.4,
             '#c8a24a' if not SECRET else '#6ac060', where=P.region('plate'))
    print_on(P, 'FEARSOME CRITTERS  ·  BUSHED BOBBLERS SERIES 2', 'BarlowCondensed-SemiBold.ttf', (0, D_ / 2, BH * 0.5), (0, 1, 0), W_ - 4.0, 1.5,
             '#c8a24a' if not SECRET else '#6ac060', where=P.region('base'))
    paint_fn(P, sh, pt, face)
    P.clusters()
    return P.done()


P = pt.Painter(F.maps, F.region_index, F.size)
F.finish(paint(P), roughness=0.6)
F.drop_highs()


# ------------------------------------------------------------------ export (metres, two nodes): the review GLB (2048) and the game's (1024)
def export(path, tex):
    for o in list(bpy.context.scene.objects):
        o.select_set(False)
    mat = F.material
    mat.name = f'B_toy2_{FID}'
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.interpolation = 'Linear'
    nodes = {}
    for grp in ('body', 'mov'):
        objs = [tk.copy(p.low, p.name + '_x') for p in F.parts if p.name == grp]
        if not objs:
            continue
        o = tk.join(objs, f'toy2_{FID}_{grp}')
        V = tk.verts(o)
        piv = np.array(PIV) if grp == 'mov' else np.zeros(3)
        tk.set_verts(o, (V - piv) * SCALE)
        o.location = Vector(piv * SCALE)
        o.data.shade_flat()
        nodes[grp] = o
    for p in F.parts:
        p.low.hide_set(True)
        p.low.hide_render = True
    for o in nodes.values():
        o.select_set(True)
    bpy.context.view_layer.objects.active = nodes['body']
    img = F.albedo
    if img.size[0] > tex:
        img.scale(tex, tex)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_image_format='JPEG', export_jpeg_quality=92, export_animations=False, export_skins=False,
                              export_tangents=False, export_normals=True)
    F.log('glb', path, {k: tk.tri_count(v) for k, v in nodes.items()})
    for o in nodes.values():
        bpy.data.objects.remove(o, do_unlink=True)


export(os.path.join(F.out, f'{FID}_full.glb'), 2048)
export(os.path.join(F.out, f'{FID}_game.glb'), 1024)
