"""r11-toys: the giant roadside Sasquatch at Pruneau's, rebuilt BLOCKY as a Gacha Garage faceted toy (the owner: "Bigfoot
needs to be blocky"; "ugly, uncanny, like a bunch of circles blended together").

One GG toy (tools/blender/toys/lib: fig.py, facet.py, paint.py): chunky lofts through superellipse sections and
chamfered blocks, a deliberate faceted game mesh (~3500 tris, flat shaded), the fur as big carved faceted tufts (no
fur clumps by the thousand), one hand-painted 2048 atlas: dark-brown semi-gloss paint over white fibreglass, the
locks brushed in, sun-faded on top, chipped to the gelcoat on the corners, green-grey algae running down, bird
droppings on the shoulders, the face, palms, fingers and toes in black-brown leather paint, amber eyes.

Built in toy millimetres (1 mm = 0.04 m: 5 m of statue is 125 mm), faces -Y, Z up, the soles at z = 0. Output:
_build/tourist/sasquatch_game.glb (one node, 'statue', metres, soles at 0); tools/blender/tourist/statue.py stands
it on the plinth and writes bigfoot_statue.glb.

    blender -b -P tools/blender/toys/statue/sasquatch.py -- [--preview] [--fast] [--repaint]
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import numpy as np  # noqa: E402

import tk  # noqa: E402  (bpy first)
import facet  # noqa: E402
from fig import Fig  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FAST = '--fast' in ARGS
SCALE = 0.04  # metres per toy mm

tk.reset()
facet.OVERFLOW = True
facet.TRIS = (2800, 4200, 4400)  # a 5 m statue seen from the road: more facets than a 70 mm toy, still blocky
F = Fig('tourist', 'sasquatch', budget=3600)
rng = np.random.default_rng(1967)

BODY, HEAD, ARMS = [], [], []


def add(group, lo, hi):
    group.append((lo, hi if isinstance(hi, list) else [hi]))


def ring(z, w, ht, hb, e=2.5, cy=0.0, cx=0.0):
    return {'c': (cx, cy, z), 'w': w, 'ht': ht, 'hb': hb, 'e': e}


def stack(name, rings, n=14, tris=300, region='fur', hi=2, cap0='round', cap1='round'):
    cage = tk.loft(name, rings, n=n, up=(0, -1, 0), cap0=cap0, cap1=cap1)
    lo, h = tk.lowhigh(cage, name, lo=1, hi=hi, region=region)
    tk.decimate(lo, tris)
    return lo, h


def limb(name, pts, w, ht, hb=None, e=2.4, n=10, tris=140, region='fur', cap0='round', cap1='round', up=(0, -1, 0)):
    m = len(pts)
    hb = hb or ht
    R = [{'c': p, 'w': w[i], 'ht': ht[i], 'hb': hb[i], 'e': e} for i, p in enumerate(pts)]
    cage = tk.loft(name, R, n=n, up=up, cap0=cap0, cap1=cap1)
    lo, h = tk.lowhigh(cage, name, lo=1, hi=2, region=region)
    tk.decimate(lo, tris)
    return lo, h


def box(name, size, c, bevel=1.0, region='fur', rot=None, tris=None):
    hi = tk.rbox(name + '_hi', size, c, bevel=bevel, segs=3)
    lo = tk.rbox(name, size, c, bevel=bevel, segs=1)
    for o in (lo, hi):
        for (deg, ax, piv) in (rot or []):
            tk.rotate(o, deg, ax, pivot=piv)
    if isinstance(region, str):
        tk.set_region(hi, region)
    else:
        tk.regions(hi, region[0], region[1])
    if tris:
        tk.decimate(lo, tris)
    return lo, hi


# ------------------------------------------------------------------ the torso: barrel chest, gut, a hunched back
TR = [
    ring(48.0, 29.0, 9.6, 10.6, 2.6, cy=1.6),
    ring(56.0, 34.0, 11.4, 12.6, 2.6, cy=1.0),
    ring(66.0, 35.0, 14.0, 12.0, 2.6, cy=-1.8),
    ring(78.0, 40.0, 15.0, 13.4, 2.8, cy=-2.4),
    ring(88.0, 46.0, 13.4, 14.6, 3.0, cy=-1.2),
    ring(95.0, 42.0, 10.4, 14.4, 2.8, cy=0.2),
    ring(100.0, 30.0, 8.4, 12.0, 2.6, cy=-1.4),
    ring(104.0, 18.0, 5.0, 8.0, 2.4, cy=-3.0),
]
t_lo, t_hi = stack('torso', TR, n=16, tris=460, region=('fur', [('skin2', lambda C, N: (C[:, 2] < 52) & (N[:, 2] < -0.6))]))
add(BODY, t_lo, t_hi)

# ------------------------------------------------------------------ legs: short and heavy, knees never straight; big flat feet
for sx in (1, -1):
    pts = [(sx * 10.0, 1.4, 56.0), (sx * 11.6, -1.0, 45.0), (sx * 12.2, -3.0, 32.0), (sx * 12.0, -0.4, 21.0), (sx * 11.6, 0.8, 8.0)]
    lg, lgh = limb(f'leg{sx}', pts, [19.0, 19.0, 14.4, 15.0, 11.0], [9.4, 9.8, 7.2, 7.2, 5.4], [9.4, 10.2, 7.6, 9.0, 5.6], tris=170,
                   cap1='flat')
    add(BODY, lg, lgh)
    ft, fth = box(f'foot{sx}', (15.6, 29.0, 7.6), (sx * 11.8, -4.6, 3.8), bevel=2.4,
                  region=('fur', [('skin2', lambda C, N: (N[:, 2] < -0.6) | (C[:, 1] < -16.5))]))
    add(BODY, ft, fth)
    for k in range(4):  # big blocky toes, the inner one biggest
        tx = sx * (11.8 - (k - 1.4) * 3.5)
        big = k == 0
        tt, tth = box(f'toe{sx}{k}', (3.6 + 0.9 * big, 5.0, 3.8 + 0.4 * big), (tx, -19.0 + abs(k - 0.6) * 0.8, 1.9 + 0.2 * big), bevel=1.1,
                      region='skin2')
        add(BODY, tt, tth)

# ------------------------------------------------------------------ the head: hunched forward, a conical crest, a brow shelf, a muzzle
HC = Vector((0.0, -9.6, 107.0))
HR = [
    ring(96.0, 17.0, 7.0, 7.0, 2.4, cy=-7.4),
    ring(100.0, 23.4, 11.0, 9.4, 2.6, cy=-9.0),
    ring(106.0, 25.0, 11.6, 10.6, 2.8, cy=-9.6),
    ring(112.0, 21.4, 9.6, 10.8, 2.6, cy=-9.2),
    ring(117.0, 14.0, 6.0, 8.8, 2.4, cy=-7.8),
    ring(121.0, 6.0, 2.2, 5.6, 2.2, cy=-6.4),
]
DZ, DY = -3.0, -1.0  # the face's features moved with the head


def head_regions():
    return ('fur', [('face', lambda C, N: (C[:, 1] < -17.0) & (C[:, 2] < 110.5) & (C[:, 2] > 96.0) & (np.abs(C[:, 0]) < 8.8) & (N[:, 1] < -0.25))])


hd, hdh = stack('head', HR, n=16, tris=300, region=head_regions(), cap0='flat', cap1='round')
add(HEAD, hd, hdh)
# the brow shelf: a heavy chamfered ledge over the eyes
br, brh = box('brow', (19.6, 6.0, 4.6), (0.0, -18.8, 110.4), bevel=1.6, region=('fur', [('face', lambda C, N: N[:, 2] < -0.5)]),
              rot=[(-16, 'X', (0, -18.8, 110.4))])
add(HEAD, br, brh)
# the muzzle and the nose: blocky, the face's leather
mz, mzh = box('muzzle', (14.0, 7.0, 8.4), (0.0, -20.4, 101.4), bevel=2.4, region='face')
add(HEAD, mz, mzh)
ns, nsh = box('nose', (7.0, 4.4, 4.6), (0.0, -23.0, 105.2), bevel=1.4, region='face', rot=[(10, 'X', (0, -23.0, 105.2))])
add(HEAD, ns, nsh)
jw, jwh = box('jaw', (17.0, 9.0, 5.0), (0.0, -16.4, 97.4), bevel=2.0, region=('fur', [('face', lambda C, N: (C[:, 1] < -18.0) & (N[:, 2] > -0.5))]))
add(HEAD, jw, jwh)

# ------------------------------------------------------------------ arms: the right (-X) raised in a big friendly wave, the left hanging
RA = [(-19.0, -0.4, 94.0), (-27.0, -2.0, 99.6), (-34.6, -4.4, 104.0), (-37.4, -5.6, 112.6), (-38.6, -6.6, 122.0)]
LA = [(20.0, 0.0, 94.0), (25.0, -0.4, 84.0), (28.4, -0.6, 73.0), (29.4, -2.0, 61.0), (29.0, -4.0, 49.4)]
for nm, pts in (('arm_r', RA), ('arm_l', LA)):
    a, ah = limb(nm, pts, [18.6, 17.4, 13.6, 14.6, 10.4], [8.6, 8.6, 6.6, 7.2, 5.0], [8.8, 8.8, 7.0, 7.4, 5.2], tris=170)
    add(ARMS, a, ah)

# right hand: palm forward, fingers up and spread, thumb in
P = Vector((-39.0, -7.4, 129.6))
pl, plh = box('palm_r', (13.4, 5.6, 13.0), tuple(P), bevel=1.8, region=('fur', [('skin2', lambda C, N: N[:, 1] < -0.5)]))
add(ARMS, pl, plh)
for i in range(4):
    x = P.x - 4.8 + i * 3.2
    a = (i - 1.5) * 7.0
    L = 10.4 - abs(i - 1.5) * 1.4
    fg, fgh = box(f'fing_r{i}', (2.9, 3.6, L), (x, P.y - 0.6, P.z + 6.0 + L / 2 - 0.6), bevel=1.0, region='skin2',
                  rot=[(-a, 'Y', (x, P.y, P.z + 6.0)), (-8, 'X', (x, P.y, P.z + 6.0))])
    add(ARMS, fg, fgh)
th, thh = box('thumb_r', (3.2, 3.8, 9.0), (P.x + 7.4, P.y - 1.2, P.z - 0.6), bevel=1.0, region='skin2', rot=[(-48, 'Y', (P.x + 6.2, P.y, P.z - 4.0))])
add(ARMS, th, thh)

# left hand: hanging by the knee, fingers curled
Q = Vector((29.2, -5.0, 41.0))
pl, plh = box('palm_l', (6.6, 12.6, 12.4), tuple(Q), bevel=1.8, region=('fur', [('skin2', lambda C, N: N[:, 0] < -0.5)]))
add(ARMS, pl, plh)
for i in range(4):
    y = Q.y - 4.8 + i * 3.2
    fg, fgh = box(f'fing_l{i}', (3.2, 2.9, 8.4), (Q.x - 1.0, y, Q.z - 9.6), bevel=1.0, region='skin2', rot=[(-24, 'Y', (Q.x, y, Q.z - 6.0))])
    add(ARMS, fg, fgh)
th, thh = box('thumb_l', (3.2, 3.2, 7.4), (Q.x - 1.8, Q.y - 6.8, Q.z - 3.0), bevel=1.0, region='skin2', rot=[(30, 'X', (Q.x, Q.y - 6.0, Q.z))])
add(ARMS, th, thh)

# ------------------------------------------------------------------ the fur: big carved faceted tufts (locks combed down by a river)
HIGHS = [h for g in (BODY, HEAD, ARMS) for _, hs in g for h in hs]


def bvh_of(objs):
    V, Fc, o0 = [], [], 0
    for o in objs:
        v = tk.verts(o)
        V.extend(map(tuple, v))
        for p in o.data.polygons:
            Fc.append([i + o0 for i in p.vertices])
        o0 += len(v)
    return BVHTree.FromPolygons(V, Fc)


BV = bvh_of(HIGHS)


def tuft(name, at, flow=(0, 0, -1), L=9.0, W=9.0, lift=0.14, sink=1.8):
    """A carved lock: a broad, flat, five-sided shingle growing out of the surface nearest `at`, lying close along
    it and combed toward `flow`, its blunt tip just proud of the fur below (rows of them overlap like shingles)."""
    loc, nrm, _, _ = BV.find_nearest(Vector(at))
    if loc is None:
        return None
    n = np.array(nrm)
    f = np.array(flow, float)
    f -= n * np.dot(f, n) * 0.8  # (mostly along the surface)
    f /= np.linalg.norm(f)
    d = n * lift + f
    d /= np.linalg.norm(d)
    b = np.array(loc) - n * sink
    pts = [tuple(b), tuple(b + d * L * 0.5 + n * 1.0), tuple(b + d * L + n * 0.6)]
    R = [{'c': pts[0], 'w': W, 'ht': 2.4, 'hb': 1.0, 'e': 1.8},
         {'c': pts[1], 'w': W * 0.86, 'ht': 1.8, 'hb': 0.8, 'e': 1.8},
         {'c': pts[2], 'w': W * 0.3, 'ht': 0.6, 'hb': 0.5, 'e': 1.5}]
    cage = tk.loft(name, R, n=6, up=tuple(n), cap0='flat', cap1='flat')
    lo, h = tk.lowhigh(cage, name, lo=0, hi=1, region='fur')
    tk.decimate(lo, 30)
    return lo, h


def hem(name, top, bot, src, n=16, pad=1.6, L=7.0, tuck=0.6, region='fur', seed=0):
    """A carved shaggy hem: a shell of fur over the form `src` (a high mesh) from `top` down its axis to `bot`, its
    lower edge cut into big faceted points that hang over what is below (a coat of locks, the way a carver blocks
    fur on a roadside statue). Built straight as a game mesh (no subdivision: the points stay sharp)."""
    bv = bvh_of([src])
    top, bot = np.array(top, float), np.array(bot, float)
    t = bot - top
    Lx = np.linalg.norm(t)
    t /= Lx
    u = np.cross(t, [0, -1, 0])
    if np.linalg.norm(u) < 1e-3:
        u = np.cross(t, [1, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(t, u)
    r_ = np.random.default_rng(seed)

    def radius(c, d):
        hit = bv.ray_cast(Vector(c), Vector(d), 80.0)
        return (hit[0] - Vector(c)).length if hit[0] is not None else None

    V, Fc = [], []
    stations = [(0.0, -tuck, 0.0), (0.45, pad, 0.0), (1.0, pad * 1.15, 0.0), (1.0, -3.0, -1.8)]  # (along, out, shift up)
    R = []
    for i in range(n):
        a = 2 * math.pi * i / n
        d = u * math.cos(a) + w * math.sin(a)
        rr = []
        for (f, out, up_) in stations:
            c = top + t * Lx * f
            r0 = radius(c, d) or radius(top + t * Lx * min(f, 0.9), d) or 8.0
            rr.append(r0)
        R.append((d, rr))
    for i, (d, rr) in enumerate(R):
        for k, (f, out, up_) in enumerate(stations):
            c = top + t * Lx * f
            r = rr[k] + out
            p = c + d * r - t * up_
            if k == 2:  # the hem: points and notches, each point its own length, pushed out a little
                if i % 2 == 0:
                    p = p + t * L * r_.uniform(0.75, 1.25) + d * pad * 0.5
                else:
                    p = p - t * L * 0.15 - d * pad * 0.2
            if k == 3:
                p = c + d * max(rr[k] - 3.0, rr[k] * 0.6) - t * 1.8
            V.append(p)
    m = len(stations)
    for i in range(n):
        j = (i + 1) % n
        for k in range(m - 1):
            Fc.append([i * m + k, j * m + k, j * m + k + 1, i * m + k + 1])
    o = tk.from_pydata(name, V, Fc)
    hi = tk.copy(o, name + '_hi')
    tk.set_region(hi, region)
    return o, hi


SRC = {}
for g in (BODY, ARMS):
    for lo, hs in g:
        SRC[lo.name] = hs[0]
torso_hi = SRC['torso']
with facet.keeping():
    add(BODY, *hem('hem_hips', (0, 0, 72), (0, 0, 56), torso_hi, n=20, pad=1.8, L=8.0, seed=1))
    add(BODY, *hem('hem_mantle', (0, 0, 101), (0, 0, 86), torso_hi, n=20, pad=1.6, L=7.0, seed=2))
    for sx in (1, -1):
        leg = SRC[f'leg{sx}']
        add(BODY, *hem(f'hem_thigh{sx}', (sx * 11.0, -0.5, 50), (sx * 12.1, -2.6, 34), leg, n=12, pad=1.4, L=6.0, seed=3 + sx))
        add(BODY, *hem(f'hem_calf{sx}', (sx * 12.0, -1.0, 26), (sx * 11.7, 0.6, 11), leg, n=12, pad=1.4, L=5.4, seed=5 + sx))
    for nm, pts in (('arm_r', RA), ('arm_l', LA)):
        arm = SRC[nm]
        a0 = np.array(pts[0]) * 0.55 + np.array(pts[2]) * 0.45
        add(ARMS, *hem(f'hem_{nm}_up', tuple(a0), pts[2], arm, n=12, pad=1.4, L=6.4, seed=8 + len(nm)))
        f0 = np.array(pts[2]) * 0.7 + np.array(pts[4]) * 0.3
        add(ARMS, *hem(f'hem_{nm}_fore', tuple(f0), pts[4], arm, n=12, pad=1.4, L=5.6, seed=11 + len(nm)))

TUFTS = []
for sx in (1, -1):
    # cheeks and the back of the head
    TUFTS.append(((sx * 13, -13, 102), (sx * 0.5, -0.1, -1), 8.0, 8.0))
    TUFTS.append(((sx * 11, 0, 109), (sx * 0.4, 0.3, -1), 8.0, 8.0))
    TUFTS.append(((sx * 6, 2, 114), (sx * 0.2, 0.6, -1), 8.0, 8.0))
# the crest: a few locks combed back
for (x, z) in ((0, 120), (-4, 117), (4, 117)):
    TUFTS.append(((x, -6, z), (0, 0.7, -0.6), 7.0, 7.0))
for i, (at, fl, L, W) in enumerate(TUFTS):
    j = rng.uniform(0.85, 1.15)
    r = tuft(f'tuft{i}', at, fl, L * j, W * rng.uniform(0.9, 1.1))
    if r:
        tgt = HEAD if at[2] > 100 and abs(at[0]) < 14 else (ARMS if abs(at[0]) > 23 or (at[2] > 97 and abs(at[0]) > 18) else BODY)
        add(tgt, *r)


def part(name, group, bone='root', kind='matte'):
    lo = tk.join([g[0] for g in group], name)
    his = [h for g in group for h in g[1]]
    F.part(name, lo, his, bone=bone, kind=kind)


part('body', BODY)
part('arms', ARMS)
part('head', HEAD)
F.log('tris', F.tris(), {p.name: tk.tri_count(p.low) for p in F.parts}, 'tufts', len(TUFTS))
OUT = os.path.join(F.out, F.id)

if '--preview' in ARGS:
    lows = [p.low for p in F.parts]
    highs = [h for p in F.parts for h in p.highs]
    tk.preview(OUT + '_p1.png', highs, cam=((160, -330, 150), (0, 0, 70)), lens=60, res=(640, 640))
    tk.preview(OUT + '_p3.png', lows, cam=((160, -330, 150), (0, 0, 70)), lens=60, res=(640, 640))
    tk.preview(OUT + '_p4.png', lows, cam=((-160, 330, 150), (0, 0, 70)), lens=60, res=(640, 640))
    tk.preview(OUT + '_p5.png', lows, cam=((-60, -260, 20), (0, 0, 80)), lens=60, res=(640, 640))
    sys.exit(0)

# ------------------------------------------------------------------ bake and paint
import paint as pt  # noqa: E402

F.unwrap()
F.bake(ao_samples=24 if FAST else 64, ao_dist=14.0, reuse='--repaint' in ARGS)


def paint(P):
    X, Yc, Z = P.X, P.Y, P.Z
    on = P.on
    sh = P.shade(light=0.12, ao=0.9, cav=1.2)
    fur = P.region('fur')
    # the paint: dark-brown semi-gloss, the locks carved in (tone field) and brushed down
    # (a narrow ramp and short strokes: one paint colour carved into locks, not a camouflage of blotches)
    FUR = pt.ramp('#553624', 8, dark=0.42, light=0.3, shift=0.04)
    locks = P.fur(fur, step=0.12, size=3.4, stretch=3.2, spacing=0.8, flow='down', tip=0.8, part=0.7, strands=0.25, seed=11)
    P.fill(fur, FUR, tone=sh, base=0.0, extra=locks, brush={'preset': 'fur', 'L': 2.6, 'W': 0.7, 'cover': 1.2}, tex=False)
    # sun-faded on top: a paler, greyer brown where the sky hits (head, shoulders, the raised arm), in patches
    up = np.clip(on[:, :, 2], 0, 1)
    # (the sun only reaches the top of him: the crown, the shoulders, the raised arm; broad zones, not per-facet spots)
    zone = ((Z > 112) | ((Z > 96) & (up > 0.45)) | ((X < -24) & (Z > 112))) & (np.sin(X * 0.08 + Yc * 0.06 + 0.7) > -0.5)
    faded = fur & zone
    FADE = pt.ramp('#76563e', 8, dark=0.42, light=0.3, shift=0.04, sat=0.5)
    P.fill(faded, FADE, tone=sh, base=-0.05, extra=locks * 0.8, brush={'preset': 'fur', 'L': 2.6, 'W': 0.7, 'cover': 1.2}, tex=False)
    # the face, palms, fingers, toes: black-brown leather paint, brushed round the form
    LEATHER = pt.ramp('#2a1c16', 7, dark=0.4, light=0.3, shift=0.03)
    P.fill('face', LEATHER, tone=sh, base=0.1, brush={'preset': 'skin', 'L': 4.0, 'W': 1.2})
    P.fill('skin2', LEATHER, tone=sh, base=0.05, brush={'preset': 'skin', 'L': 4.0, 'W': 1.2})
    face = P.region('face')
    # the eyes: amber glass set under the brow, a black pupil, a catchlight
    for sx in (1, -1):
        U, V, W, a = P.frame((sx * 4.6, -21.0, 107.2), (0, -1, 0))
        d = np.sqrt((U / 2.3) ** 2 + (V / 1.7) ** 2)
        fm = (np.einsum('ijk,k->ij', on, a) > 0.1) & (np.abs(W) < 5) & P.mask
        P.flat(fm & (d < 1.35), '#120c0a')
        P.flat(fm & (d < 1.0), '#c8841c')
        P.flat(fm & (d < 1.0) & (V > 0.5), '#e0a432')
        P.flat(fm & (np.sqrt(((U - sx * 0.2) / 1.0) ** 2 + (V / 1.2) ** 2) < 1.0), '#0c0806')
        P.flat(fm & (np.sqrt((U + 0.8) ** 2 + (V - 0.7) ** 2) < 0.42), '#fff4dc')
    # the mouth: a long dark line with a friendly upturn, the lip lit below it
    U, V, W, a = P.frame((0, -24.0, 100.2), (0, -1, 0))
    fm = (np.einsum('ijk,k->ij', on, a) > 0.2) & (np.abs(W) < 5) & face
    curve = 0.045 * U ** 2
    P.flat(fm & (np.abs(V - curve) < 0.42) & (np.abs(U) < 5.2), '#0a0605')
    # nostrils
    for sx in (1, -1):
        U, V, W, a = P.frame((sx * 1.4, -25.4, 103.6), (0, -0.6, -0.8))
        fm = (np.einsum('ijk,k->ij', on, a) > 0.2) & (np.abs(W) < 3) & face
        P.flat(fm & ((U / 0.8) ** 2 + (V / 0.55) ** 2 < 1), '#080504')
    # chips: white fibreglass gelcoat showing through on the corners and here and there (a dark lip round each)
    who, dd = P.dabs(P.mask & (P.m['hard'] < 3.2), size=1.1, spacing=2.6, seed=23)
    keep = rng.random(max(int(who.max()) + 1, 1)) < 0.1
    chip = (who >= 0) & keep[np.maximum(who, 0)]
    P.flat(chip & (dd > 0.72), '#3a281e')
    P.flat(chip & (dd <= 0.72), '#e6dfcf')
    who, dd = P.dabs(fur & (Z > 20), size=1.0, spacing=6.0, seed=29)
    keep = rng.random(max(int(who.max()) + 1, 1)) < 0.04
    chip = (who >= 0) & keep[np.maximum(who, 0)]
    P.flat(chip & (dd > 0.7), '#3a281e')
    P.flat(chip & (dd <= 0.7), '#ddd5c4')
    # algae: green-grey streaks running down from the shoulders, the brow and the chest ledges
    # (a few thin runs on his back and the backs of the legs, where the shade keeps the damp: not on his chest)
    st = (np.abs(np.sin(X * 0.9 + np.sin(Z * 0.05) * 3.0)) > 0.95) & (on[:, :, 2] < 0.3) & fur & (Yc > 2)
    runs = (Z < 98) & (Z > 30) & (np.sin(X * 0.21 + 2.0) > 0.55)
    P.fill(st & runs, pt.ramp('#4a4a34', 6, shift=0.02), tone=sh, base=-0.1, brush=False)
    feet = (Z < 7.0) & ~P.region('skin2')
    P.fill(feet, pt.ramp('#5a4c3a', 6), tone=sh, base=-0.1, brush=False)  # splashed with road dirt
    # bird droppings: white splats on the shoulders, the head and the raised hand, a drip down from each
    for (x, y, z) in ((22, -2, 99), (15, 6, 101), (-39, -7, 144), (24, -4, 97)):
        U, V, W, a = P.frame((x, y, z + 2.0), (0, 0, 1), up=(0, 1, 0))
        m = (on[:, :, 2] > 0.35) & (np.abs(W) < 6) & P.mask
        r = np.sqrt(U ** 2 + V ** 2)
        ang = np.arctan2(V, U)
        edge = 1.4 + 0.5 * np.sin(ang * 5 + x) + 0.3 * np.sin(ang * 9 + z)
        P.flat(m & (r < edge), '#e8e6de')
        P.flat(m & (r < edge * 0.45), '#c8c4b8')
        U, V, W, a = P.frame((x, y, z), (0, -1, 0) if y < 0 else (0, 1, 0))
        dm = (np.abs(W) < 6) & P.mask & (on[:, :, 2] < 0.5) & (on[:, :, 2] > -0.3)
        P.flat(dm & (np.abs(U - 0.3) < 0.45) & (Z < z) & (Z > z - 4.0 - (x % 3)), '#dedcd2')
    P.clusters()
    return P.done()


P = pt.Painter(F.maps, F.region_index, F.size)
F.finish(paint(P), roughness=0.5)
F.drop_highs()


# ------------------------------------------------------------------ export for the game (metres, one node)
def export_game():
    import bpy
    out = os.path.join(F.out, 'sasquatch_game.glb')
    for o in list(bpy.context.scene.objects):
        o.select_set(False)
    mat = F.material
    mat.name = 'B_statue'
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.interpolation = 'Linear'
    objs = [tk.copy(p.low, p.name + '_x') for p in F.parts]
    o = tk.join(objs, 'statue')
    tk.set_verts(o, tk.verts(o) * SCALE)
    o.data.shade_flat()
    for p in F.parts:
        p.low.hide_set(True)
        p.low.hide_render = True
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_image_format='JPEG', export_jpeg_quality=90, export_animations=False, export_skins=False,
                              export_tangents=False, export_normals=True)
    F.log('game glb', out, tk.tri_count(o))


export_game()
