"""r11-toys: BUSHED BOBBLERS, series 1, rebuilt as Gacha Garage faceted toys (art direction v6, the owner: "learn how
Gacha Garage makes their bobbleheads").

Every figure is one GG toy (tools/blender/toys/lib: fig.py, facet.py, paint.py, face.py, copied from Gacha Garage):
a sculpt per part (lofts through superellipse sections, chamfered boxes), a deliberate faceted game mesh (~1300-1700
tris, flat shaded), one hand-painted 2048 atlas (brush strokes that follow the form, facet rims, rubbed wear, the AO
and cavity of the sculpt baked in) and a hand-brushed ink face (lib/face.py). Built in toy millimetres (figure faces
-Y, Z up, the base's top at Z0), exported in metres for the game: bb_<id>_body (base, body, the spring) and
bb_<id>_head (origin = the spring's pivot) into _build/bobblers/<id>_game.glb; assemble.py packs bobble.glb.

    blender -b -P tools/blender/toys/bobblers/bobble.py -- <id> [--preview] [--fast] [--repaint]

The looks come from src/humans/cast.ts (tools/blender/tourist/cast_looks.json): hair, hats, glasses, facial hair,
shirt / outer / legs / boots colours and setts, plus each one's signature prop.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'fonts'))
import numpy as np  # noqa: E402

import tk  # noqa: E402  (bpy first)
import facet  # noqa: E402
from fig import Fig  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FID = [a for a in ARGS if not a.startswith('--')][0]
LOOKS = json.load(open(os.path.join(HERE, '..', '..', 'tourist', 'cast_looks.json')))
SCALE = float(os.environ.get('BOBBLE_SCALE', 0.00165))  # metres per toy mm: a ~70 mm toy is ~0.115 m in the game

tk.reset()
facet.OVERFLOW = True
F = Fig('bobblers', FID, budget=1700)
SECRET = FID == 'bigfoot'

# ------------------------------------------------------------------ who
NAMES = {'gerard': 'GÉRARD', 'odile': 'ODILE', 'doug': 'DOUG', 'jojo': 'JOJO', 'lucien': 'LUCIEN', 'hollis': 'HOLLIS',
         'esko': 'ESKO', 'megan': 'MEGAN', 'bigfoot': 'SASQUATCH'}
if not SECRET:
    L = LOOKS[FID]
    LOOK, SPEC = L['look'], L['spec']
    KID = LOOK.get('age', 0.5) < 0.1
else:
    LOOK, SPEC, KID = {}, {}, False


def hx(c):
    if isinstance(c, str):
        return c
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in c[:3])


# ------------------------------------------------------------------ proportions (toy mm)
BW, BD, BH = 28.0, 23.0, 6.6      # the base
Z0 = BH + 1.4                     # the base's top step
HS = 1.08 if KID else (1.12 if SECRET else 1.0)    # head scale
BS = 0.86 if KID else (1.12 if SECRET else 1.0)    # body scale
BELLY = 0.0                       # r12-toys2 (the owner): no bellies at all, a toy-brick minifigure body
HEADK = 0.64 if KID else 0.76     # r12-toys2: a smaller head (~1.4x the torso's width): the head is built at the old size,
                                  # painted, then scaled about the spring's pivot NP at export (the paint rides along)
LEG_H = 11.0 * BS                 # the legs (feet included) up to the hips
HIP_H = 2.6 * BS                  # the hip block
T0 = Z0 + LEG_H + HIP_H           # the torso's bottom edge
T1 = Z0 + 25.4 * BS               # the torso's top edge (the shoulders)
TW0, TW1, TD = 15.6 * BS, 11.6 * BS, 8.0 * BS   # the torso: bottom width, top width, depth (a flat-fronted trapezoid)
if SECRET:
    TW0, TW1, TD = 17.6, 13.4, 9.0
NECK = Z0 + 27.0 * BS             # top of the torso's neck stub
NP = (0.0, 0.4, NECK + 2.6)       # the spring's pivot: the head node's origin
HC = NP[2] + 15.6 * HS            # head centre
FRONT = -12.8 * HS                # the face plane


def ring(z, w, ht, hb, e=2.6, cy=0.0, cx=0.0):
    return {'c': (cx, cy, z), 'w': w, 'ht': ht, 'hb': hb, 'e': e}


def stack(name, rings, n=16, tris=200, region='body', hi=2, cap0='flat', cap1='round', sculpt=None, capd=None):
    cage = tk.loft(name, rings, n=n, up=(0, -1, 0), cap0=cap0, cap1=cap1, capd=capd)
    lo, h = tk.lowhigh(cage, name, lo=1, hi=hi, sculpt=sculpt, region=region)
    tk.decimate(lo, tris)
    return lo, h


def spine(name, pts, w, ht, hb=None, e=2.4, n=10, up=(0, 0, 1), tris=60, region='body', hi=2, cap0='round', cap1='round'):
    m = len(pts)
    Lf = lambda v: v if hasattr(v, '__len__') else [v] * m  # noqa: E731
    w, ht, e = Lf(w), Lf(ht), Lf(e)
    hb = Lf(hb if hb is not None else ht)
    R = [{'c': p, 'w': w[i], 'ht': ht[i], 'hb': hb[i], 'e': e[i]} for i, p in enumerate(pts)]
    cage = tk.loft(name, R, n=n, up=up, cap0=cap0, cap1=cap1)
    lo, h = tk.lowhigh(cage, name, lo=1, hi=hi, region=region)
    tk.decimate(lo, tris)
    return lo, h


def box(name, size, c, bevel=0.8, region='body', tris=None, segs=1):
    hi = tk.rbox(name + '_hi', size, c, bevel=bevel, segs=3)
    tk.set_region(hi, region if isinstance(region, str) else region[0])
    if not isinstance(region, str):
        tk.regions(hi, region[0], region[1])
    lo = tk.rbox(name, size, c, bevel=bevel, segs=segs)
    if tris:
        tk.decimate(lo, tris)
    return lo, hi


HEAD, BODY, BASE, SPRING = [], [], [], []   # (low, [highs]) per bone group


def add(group, lo, hi):
    group.append((lo, hi if isinstance(hi, list) else [hi]))


def surf_y(bvh, x, z, y0=-40.0):
    """The face's surface y at (x, z): a ray from the front."""
    hit = bvh.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))
    return hit[0].y if hit[0] is not None else None


# ------------------------------------------------------------------ the base: a chamfered vinyl plinth, the name on its front
b0, b0h = box('base', (BW, BD, BH), (0, 0, BH / 2), bevel=1.3, region=('base', [('plate', lambda C, N: N[:, 1] < -0.7)]), segs=1)
b1, b1h = box('base_top', (BW - 3.0, BD - 3.0, 1.6), (0, 0.4, BH + 0.7), bevel=0.5, region='base', segs=1)
add(BASE, tk.join([b0, b1], 'base'), [b0h, b1h])

# ------------------------------------------------------------------ the body
def tube(name, pts, r, n=6, region='prop', tris=None, cap0='round', cap1='round'):
    hi = tk.tube(name + '_hi', pts, r, n=n * 2, cap0=cap0, cap1=cap1)
    tk.set_region(hi, region)
    lo = tk.tube(name, pts, r, n=n, cap0=cap0, cap1=cap1)
    if tris:
        tk.decimate(lo, tris)
    return lo, hi


LOW = 'legs'  # trousers / skirt region
sh_kind = (LOOK.get('shirt') or {}).get('kind', 'tee')
outer = (LOOK.get('outer') or {}).get('kind', 'none') if not SECRET else 'none'
OPEN = (LOOK.get('outer') or {}).get('open', True)
SLEEVE = 'outer' if outer in ('cardigan', 'mackinaw', 'parka') else 'shirt'
ROLLED = (LOOK.get('shirt') or {}).get('sleeve') == 'rolled' and SLEEVE == 'shirt'
WAIST = T0                        # r12-toys2: the torso's bottom edge (the hips and legs are their own blocks)
APRON = FID in ('lucien', 'gerard', 'odile')


def torso_regions(C, N):
    pass


def tregion():
    rules = []
    if SECRET:
        return 'fur', [('fur2', lambda C, N: (C[:, 1] < -3.0) & (C[:, 2] > Z0 + 12) & (C[:, 2] < Z0 + 22) & (np.abs(C[:, 0]) < 4.5))]
    base = 'outer' if outer != 'none' else 'shirt'
    rules.append(('legs', lambda C, N: C[:, 2] < WAIST))
    if outer != 'none' and outer != 'parka':
        def opening(C, N, w0=2.2 if outer == 'quiltVest' else 1.8):
            t = np.clip((C[:, 2] - WAIST) / (NECK - WAIST), 0, 1)
            return (C[:, 1] < -1.0) & (np.abs(C[:, 0]) < w0 + 2.4 * t) & (C[:, 2] > WAIST + 0.5)
        rules.append(('shirt', opening))
    if FID in ('gerard', 'lucien', 'hollis', 'odile', 'esko', 'megan'):
        rules.append(('belt', lambda C, N: np.abs(C[:, 2] - (WAIST + 0.6)) < 0.9))
    if APRON:
        def apron(C, N):
            top = Z0 + (21.0 if FID == 'lucien' else 19.0) * BS
            w = np.where(C[:, 2] > WAIST + 1.6, 6.0, 8.4)
            return (C[:, 1] < -2.0) & (np.abs(C[:, 0]) < w) & (C[:, 2] < top) & (C[:, 2] > WAIST - 1.0)
        rules.append(('apron', apron))
    if outer == 'parka':
        rules.append(('zip', lambda C, N: (C[:, 1] < -1.0) & (np.abs(C[:, 0]) < 0.45) & (C[:, 2] > WAIST)))
    return base, rules


belly = BELLY
# r12-toys2: a toy-brick minifigure body (the owner: "no belly, more lego body"): a flat-fronted trapezoid torso, a
# straight hip block, two blocky legs with the feet moulded on, round-ish arms bent at the elbow, C-grip hands.
# Generic toy-figure proportions; no studs, no logos.
treg = tregion()
TR = [ring(T0, TW0, TD / 2, TD / 2, 8.0), ring(T0 + 0.5, TW0 - 0.1, TD / 2, TD / 2, 8.0),
      ring(T1 - 0.6, TW1 + 0.15, TD / 2, TD / 2, 8.0), ring(T1, TW1, TD / 2 - 0.1, TD / 2 - 0.1, 7.0)]
t_lo, t_hi = stack('torso', TR, n=16, tris=104, region=treg, hi=2, cap0='flat', cap1='flat')
add(BODY, t_lo, t_hi)
nk_lo, nk_hi = stack('neck', [ring(T1 - 0.2, 5.0 * BS, 2.5 * BS, 2.5 * BS, 2.2), ring(NECK, 4.6 * BS, 2.3 * BS, 2.3 * BS, 2.2)], n=10, tris=30,
                     region='fur' if SECRET else 'skin', hi=2, cap0='flat', cap1='flat')
add(BODY, nk_lo, nk_hi)
# the hip block: straight, the full width of the torso's foot
hip_reg = 'fur' if SECRET else 'legs'
hp_lo, hp_hi = stack('hips', [ring(Z0 + LEG_H - 0.4, TW0 - 0.4, TD / 2 - 0.4, TD / 2 - 0.4, 8.0), ring(T0 + 0.2, TW0 - 0.4, TD / 2 - 0.4, TD / 2 - 0.4, 8.0)],
                     n=12, tris=36, region=hip_reg, hi=2, cap0='flat', cap1='flat')
add(BODY, hp_lo, hp_hi)
boot = (LOOK.get('feet') or {}).get('kind', 'shoe')
BOOT_H = (5.2 if boot in ('hiker', 'logger', 'work') else 2.6) * BS
for sx in (1, -1):
    x = sx * (TW0 / 4 + 0.05)
    lw, ld = TW0 / 2 - 0.5, TD - 1.4
    if SECRET:
        lreg = 'fur'
    else:
        rules = [('boot', lambda C, N: C[:, 2] < Z0 + BOOT_H)]
        if boot in ('hiker', 'logger', 'work') and (FID == 'megan' or boot == 'logger'):
            rules.append(('cuff', lambda C, N: (C[:, 2] < Z0 + BOOT_H) & (C[:, 2] > Z0 + BOOT_H - 1.0 * BS)))
        rules.append(('sole', lambda C, N: C[:, 2] < Z0 + 0.8))
        lreg = ('legs', rules)
    lg, lgh = stack(f'leg{sx}', [ring(Z0 + 1.6 * BS, lw, ld / 2, ld / 2, 8.0, cx=x), ring(Z0 + 2.2 * BS, lw, ld / 2, ld / 2, 8.0, cx=x),
                                  ring(Z0 + LEG_H - 0.8, lw, ld / 2, ld / 2, 8.0, cx=x), ring(Z0 + LEG_H, lw - 0.3, ld / 2 - 0.3, ld / 2 - 0.3, 6.0, cx=x)],
                    n=12, tris=40, region=lreg, hi=2, cap0='flat', cap1='flat')
    add(BODY, lg, lgh)
    # the foot moulded on: a block reaching forward of the shin
    flen = (10.8 if SECRET else 8.6 * BS)
    freg = 'skin2' if SECRET else ('boot', [('sole', lambda C, N: C[:, 2] < Z0 + 0.8),
                                             ('lace', lambda C, N: (N[:, 2] > 0.5) & (C[:, 1] < -2.6) if boot in ('hiker', 'logger', 'work') else C[:, 0] > 1e9)])
    ft, fth = box(f'foot{sx}', (lw + (0.6 if SECRET else 0.0), flen, 2.4 * BS), (x, ld / 2 - flen / 2, Z0 + 1.2 * BS), bevel=0.6, region=freg)
    add(BODY, ft, fth)
    if SECRET:  # Sasquatch toes on the big flat feet
        for k in range(4):
            tx = x + (k - 1.5) * 1.7 * sx
            tt, tth = box(f'toe{sx}{k}', (1.6, 1.9, 1.5), (tx, ld / 2 - flen - 0.5 + abs(k - 1.5) * 0.4, Z0 + 0.75), bevel=0.55, region='skin2')
            add(BODY, tt, tth)

# arms: shoulder -> elbow -> wrist, round-ish moulded arms; each figure's pose
SHX = TW1 / 2 + (1.9 if not SECRET else 2.3)
POSE = {  # (elbow, wrist) per side (+1 = the figure's left, on +X), relative to the shoulder
    'default': {1: ((1.2, -0.4, -6.4), (1.0, -4.6, -9.6)), -1: ((-1.2, -0.4, -6.4), (-1.0, -4.6, -9.6))},
    'hold_r': {1: ((1.2, -0.4, -6.4), (1.0, -4.6, -9.6)), -1: ((-1.4, -0.6, -6.4), (-1.0, -6.4, -8.8))},
    'clip_l': {1: ((1.6, -0.2, -6.4), (-2.2, -5.4, -8.4)), -1: ((-1.2, -0.4, -6.4), (-1.0, -4.6, -9.6))},
    'wave': {1: ((1.2, -0.4, -6.4), (1.0, -4.6, -9.6)), -1: ((-4.6, -1.2, 3.6), (-5.6, -2.6, 9.6))},
}
pose = {'doug': 'hold_r', 'lucien': 'hold_r', 'hollis': 'hold_r', 'esko': 'hold_r', 'megan': 'clip_l', 'jojo': 'wave',
        'bigfoot': 'wave'}.get(FID, 'default')
HANDS = {}
glove = (LOOK.get('hands') or {}).get('kind', 'bare') if not SECRET else 'bare'
for sx in (1, -1):
    S = np.array((sx * SHX, 0.2, T1 - 2.2 * BS))
    e, w = (np.array(v) for v in POSE[pose][sx])
    E, W = S + e * BS, S + w * BS
    R0, R1, R2 = (4.4, 4.2, 3.8) if not SECRET else (5.6, 5.2, 4.8)
    reg = 'fur' if SECRET else SLEEVE
    if ROLLED and not SECRET:  # rolled sleeves: the forearm is skin, a rolled cuff at the elbow
        reg = (SLEEVE, [('skin', lambda C, N, E=E, W=W: ((C - E) @ (W - E) / max(np.dot(W - E, W - E), 1e-6)) > 0.25)])
    a, ah = spine(f'arm{sx}', [tuple(S + np.array((0, 0, 1.2 * BS))), tuple(S), tuple(E), tuple(W)],
                  [R0 * BS, R0 * BS, R1 * BS, R2 * BS], [R0 * 0.5 * BS, R0 * 0.5 * BS, R1 * 0.5 * BS, R2 * 0.5 * BS],
                  e=2.3, n=8, up=(0, -1, 0), tris=44, region=reg, cap0='round', cap1='flat')
    add(BODY, a, ah)
    if ROLLED and not SECRET:
        t = 0.25
        P_ = E + (W - E) * t
        cf, cfh = spine(f'cuff{sx}', [tuple(P_ - (W - E) * 0.05), tuple(P_ + (W - E) * 0.07)], 4.6 * BS, 2.4 * BS, e=2.4, n=10, tris=24,
                        region='shirt', cap0='flat', cap1='flat')
        add(BODY, cf, cfh)
    # the hand: a C-grip (a short thick ring, its bore across the forearm, as toy-figure hands are)
    d = (W - E) / np.linalg.norm(W - E)
    g_ = np.cross(d, (1.0, 0.0, 0.0))
    g_ = g_ / max(np.linalg.norm(g_), 1e-6)
    Hc = W + d * 1.7 * BS
    hreg = 'glove' if glove in ('leather', 'knit') else ('skin2' if SECRET else 'skin')
    hr = (2.1 if not SECRET else 2.8) * BS
    hl = (2.2 if not SECRET else 3.0) * BS
    hd, hdh = tube(f'hand{sx}', [tuple(Hc - g_ * hl / 2), tuple(Hc + g_ * hl / 2)], hr, n=8, region=hreg, cap0='flat', cap1='flat')
    wr, wrh = tube(f'wrist{sx}', [tuple(W - d * 0.6), tuple(W + d * 1.0 * BS)], 1.1 * BS, n=6, region=hreg, cap0='flat', cap1='flat')
    add(BODY, tk.join([hd, wr], f'hand{sx}'), [hdh, wrh])
    HANDS[sx] = Hc

# a collar / hood ruff
if outer == 'parka':  # the fur ruff of the hood round the back of the neck
    rf, rfh = spine('ruff', [(-6.0, 1.0, NECK - 0.6), (-4.2, 3.6, NECK + 0.4), (0, 4.6, NECK + 0.9), (4.2, 3.6, NECK + 0.4), (6.0, 1.0, NECK - 0.6)],
                    3.8, 2.4, e=2.2, n=8, up=(0, 0, 1), tris=60, region='ruff')
    add(BODY, rf, rfh)
elif outer in ('cardigan', 'mackinaw', 'quiltVest'):  # the open collar: two lapels
    for sx in (1, -1):
        lp, lph = box(f'lapel{sx}', (3.4 * BS, 1.0, 6.2 * BS), (sx * 3.0 * BS, -TD / 2 - 0.35, T1 - 3.6 * BS), bevel=0.4,
                      region='outer')
        tk.rotate(lp, sx * 14, 'Y', pivot=(sx * 3.0 * BS, -TD / 2, T1 - 3.6 * BS))
        tk.rotate(lph, sx * 14, 'Y', pivot=(sx * 3.0 * BS, -TD / 2, T1 - 3.6 * BS))
        add(BODY, lp, lph)

# the apron's skirt over the thighs (the bib is painted on the torso)
if APRON:
    top = WAIST + 0.6
    bot = Z0 + (2.6 if FID == 'lucien' else 5.0)
    pts = [(-6.4, top), (6.4, top), (7.4, bot), (-7.4, bot)]
    ap, aph = tk.slab('apron', pts, 1.2, plane='XZ', at=-TD / 2 - 0.5, bevel=0.35, segs=1), None
    aph = tk.slab('apron_hi', pts, 1.2, plane='XZ', at=-TD / 2 - 0.5, bevel=0.35, segs=2)
    tk.set_region(aph, 'apron')
    for o in (ap, aph):
        tk.deform(o, lambda V: V + np.stack([V[:, 0] * 0, 0.02 * V[:, 0] ** 2 - 0.25 * np.clip(top - V[:, 2], 0, 99) * 0.05, V[:, 0] * 0], 1))
    add(BODY, ap, aph)

# ------------------------------------------------------------------ props
R_ = HANDS.get(-1)
L_ = HANDS.get(1)
if FID == 'doug':  # a hatchet, head up, the edge out front
    hdl, hdlh = tube('haft', [tuple(R_ + (0, 0.4, -6.0)), tuple(R_ + (0, -0.2, 9.0))], 0.95, region='wood')
    hb, hbh = box('axe', (1.6, 6.8, 3.4), tuple(R_ + (0, -2.2, 8.0)), bevel=0.45, region=('steel', [('edge', lambda C, N: C[:, 1] < R_[1] - 4.6)]))
    add(BODY, hdl, hdlh)
    add(BODY, hb, hbh)
elif FID == 'lucien':  # the cast-iron pan
    pc = R_ + np.array((-1.0, -6.4, 0.6))
    pan_hi = tk.lathe('pan_hi', [(0, 0), (5.2, 0.0), (6.0, 1.9), (5.4, 1.9), (4.8, 0.6), (0, 0.6)], n=20, centre=tuple(pc))
    pan = tk.lathe('pan', [(0, 0), (5.4, 0.0), (6.0, 1.9), (5.2, 1.9), (0, 0.6)], n=10, centre=tuple(pc))
    tk.set_region(pan_hi, 'iron')
    for o in (pan, pan_hi):
        tk.rotate(o, -14, 'X', pivot=tuple(pc))
    hd, hdh = tube('pan_handle', [tuple(R_ + (0, 0.8, 0.2)), tuple(pc + (0, 5.2, 0.6))], 0.8, region='iron')
    add(BODY, pan, pan_hi)
    add(BODY, hd, hdh)
elif FID == 'hollis':  # a crook-handled cane to the base
    top = R_ + np.array((0, 0, 1.8))
    pts = [tuple(R_ + (-1.4, -3.8, -0.3)), tuple(top + (-0.6, -2.2, 1.2)), tuple(top), tuple(R_ + (-0.4, -0.4, -2.0)),
           (R_[0] - 0.6, R_[1] - 1.2, Z0 + 0.6)]
    cn, cnh = tube('cane', pts, 0.8, region='wood')
    add(BODY, cn, cnh)
elif FID == 'megan':  # a clipboard against the chest
    cb_c = L_ + np.array((-2.2, -1.4, 2.6))
    cb, cbh = box('clipboard', (8.4, 0.9, 10.4), tuple(cb_c), bevel=0.35, region=('board', [('paper', lambda C, N: (N[:, 1] < -0.6) & (np.abs(C[:, 0] - cb_c[0]) < 3.6) & (C[:, 2] < cb_c[2] + 3.6))]))
    for o in (cb, cbh):
        tk.rotate(o, -16, 'X', pivot=tuple(cb_c))
        tk.rotate(o, 12, 'Z', pivot=tuple(cb_c))
    cl, clh = box('clip', (3.4, 1.4, 1.4), tuple(cb_c + (0, -0.8, 4.8)), bevel=0.35, region='steel')
    for o in (cl, clh):
        tk.rotate(o, -16, 'X', pivot=tuple(cb_c))
        tk.rotate(o, 12, 'Z', pivot=tuple(cb_c))
    add(BODY, cb, cbh)
    add(BODY, cl, clh)
elif FID == 'esko':  # a jump trap hanging from his fist on a short chain
    tc = np.array((R_[0] - 0.6, R_[1] - 1.0, Z0 + 3.2))
    ch, chh = tube('chain', [tuple(R_ + (0, 0, -2.0)), tuple(tc + (0.3, 0, 1.4))], 0.45, region='steel')
    plate, plh = box('trap', (2.4, 7.6, 0.8), tuple(tc), bevel=0.3, region='steel')
    jaws = [tk.tube(f'jaw{k}', [tuple(tc + (k * 2.6 * math.cos(a), 3.6 * math.sin(a) * 0.0 + (a / math.pi - 0.5) * 7.2, 0.4 + 2.2 * math.sin(a) * 0)) for a in np.linspace(0, math.pi, 7)], 0.45, n=6)
            for k in (1, -1)]
    jh = [tk.copy(j, j.name + '_hi') for j in jaws]
    for j in jh:
        tk.set_region(j, 'steel')
    add(BODY, ch, chh)
    add(BODY, plate, plh)
    add(BODY, tk.join(jaws, 'jaws'), jh)
elif FID == 'odile':  # her reading glasses hanging on their chain on her chest
    gc = (0, -TD / 2 - 0.9, T1 - 5.0 * BS)
    with facet.keeping():
        for sx in (1, -1):
            pts = [(gc[0] + sx * 2.6 + 2.0 * math.cos(a), gc[1] - 0.2, gc[2] + 1.6 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
            lens = tk.tube(f'hglass{sx}', pts, 0.36, n=4, closed=True)
            lh = tk.copy(lens, lens.name + '_hi')
            tk.set_region(lh, 'frame')
            add(BODY, lens, lh)
        chain = [(-3.2, 0.6, NECK - 0.2), (-4.4, -TD / 2 - 0.3, T1 - 1.6), (-4.6, gc[1] + 0.2, gc[2] + 0.4)]
        c1 = tk.tube('gchain1', chain, 0.3, n=4)
        c2 = tk.tube('gchain2', [(-x, y, z) for x, y, z in chain], 0.3, n=4)
        ch = [tk.copy(c, c.name + '_hi') for c in (c1, c2)]
        for c in ch:
            tk.set_region(c, 'frame')
        add(BODY, tk.join([c1, c2], 'gchain'), ch)

# ------------------------------------------------------------------ the spring neck (a fat coil, kept whole)
with facet.keeping():
    turns, r_, z0_, z1_ = 3.0, 2.5, NECK - 1.2, NP[2] + 1.8
    pts = [(r_ * math.cos(a), NP[1] + r_ * math.sin(a), z0_ + (z1_ - z0_) * a / (2 * math.pi * turns)) for a in np.linspace(0, 2 * math.pi * turns, int(turns * 6) + 1)]
    sp = tk.tube('spring', pts, 0.62, n=4, cap0='flat', cap1='flat')
    sph = tk.tube('spring_hi', pts, 0.62, n=8, cap0='flat', cap1='flat')
    tk.set_region(sph, 'steel')
    add(SPRING, sp, sph)

# ------------------------------------------------------------------ the head
H = HS
HR = [  # a chunky block of a head: a squared jaw, flat cheeks, a broad flat-topped crown (no ball heads)
    ring(HC - 14.0 * H, 13.0 * H, 6.0 * H, 6.6 * H, 3.0, cy=-0.8),
    ring(HC - 11.0 * H, 21.0 * H, 10.6 * H, 10.0 * H, 3.4, cy=-0.5),
    ring(HC - 5.0 * H, 26.0 * H, 12.4 * H, 12.0 * H, 3.8),
    ring(HC + 2.0 * H, 27.6 * H, 12.8 * H, 13.0 * H, 4.0),
    ring(HC + 8.4 * H, 26.6 * H, 12.2 * H, 12.8 * H, 3.8, cy=0.2),
    ring(HC + 13.2 * H, 22.0 * H, 10.0 * H, 11.0 * H, 3.2, cy=0.4),
    ring(HC + 15.4 * H, 14.0 * H, 6.4 * H, 7.0 * H, 2.6, cy=0.5),
]
if SECRET:  # a Sasquatch skull: a conical crest, a heavy brow, a long upper lip
    HR = [ring(HC - 14.0, 15.0, 7.0, 6.0, 2.4, cy=-1.0), ring(HC - 10.0, 22.0, 11.6, 10.0, 2.6, cy=-0.6),
          ring(HC - 4.0, 26.0, 12.6, 11.6, 2.8), ring(HC + 2.0, 26.0, 12.0, 12.4, 2.8), ring(HC + 7.0, 22.0, 9.0, 11.6, 2.6, cy=0.8),
          ring(HC + 12.0, 13.0, 5.0, 8.0, 2.3, cy=1.4), ring(HC + 15.0, 5.0, 2.0, 3.0, 2.0, cy=2.0)]
hreg = ('fur', [('skin', lambda C, N: (C[:, 1] < -5.0) & (C[:, 2] < HC + 6.0) & (C[:, 2] > HC - 12.5))]) if SECRET else 'skin'
hd_lo, hd_hi = stack('head', HR, n=16, tris=190, region=hreg, hi=3, cap0='round', cap1='flat')
add(HEAD, hd_lo, hd_hi)
BVH = BVHTree.FromObject(hd_hi, __import__('bpy').context.evaluated_depsgraph_get())

# ears
for sx in (1, -1):
    ex = sx * 13.6 * H
    pts = [(-2.4, -3.6), (1.2, -3.8), (2.8, -1.0), (2.6, 2.6), (0.6, 4.0), (-2.0, 3.0)]
    pts = [(y * H, z * H) for y, z in pts]
    eh = tk.slab(f'ear{sx}_hi', pts, 2.4, plane='YZ', at=ex, bevel=0.8, segs=2)
    el = tk.slab(f'ear{sx}', pts, 2.4, plane='YZ', at=ex, bevel=0.8, segs=1)
    for o in (eh, el):
        tk.move(o, (0, 1.4 * H, HC - 2.0 * H))
        tk.rotate(o, -sx * 12, 'Z', pivot=(ex, 1.4 * H, HC))
    tk.set_region(eh, 'fur' if SECRET else 'skin')
    add(HEAD, el, eh)

# nose: a chunky wedge (bulbous on the old men)
NW = {'gerard': 1.25, 'hollis': 1.2, 'lucien': 1.25, 'odile': 1.05, 'jojo': 0.8, 'megan': 0.9, 'doug': 1.1, 'esko': 1.1, 'bigfoot': 1.7}.get(FID, 1.0)
ny = surf_y(BVH, 0, HC - 3.4 * H) or FRONT
nz = HC - 3.2 * H
nose_r = [{'c': (0, ny + 1.2, nz + 2.0), 'w': 3.0 * NW, 'ht': 1.4, 'hb': 1.4, 'e': 3.0},
          {'c': (0, ny - 1.2 * NW, nz - 0.4), 'w': 4.2 * NW, 'ht': 2.0 * NW, 'hb': 1.5 * NW, 'e': 3.2},
          {'c': (0, ny - 2.2 * NW, nz - 1.6), 'w': 3.8 * NW, 'ht': 1.5 * NW, 'hb': 1.0, 'e': 3.0}]
nc = tk.loft('nose', nose_r, n=10, up=(0, 0, 1), cap0='flat', cap1='round')
n_lo, n_hi = tk.lowhigh(nc, 'nose', lo=1, hi=2, region='fur' if SECRET else 'skin')
tk.decimate(n_lo, 30)
add(HEAD, n_lo, n_hi)


def shell(name, z_from, k=1.06, dk=0.0, top_add=0.6, n=16, rings=None):
    """A loft over the head's own sections from z_from up, scaled out by k (hair, hat crowns)."""
    R = []
    for r in (rings or HR):
        z = r['c'][2]
        if z < z_from - 0.01:
            continue
        R.append({'c': (r['c'][0], r['c'][1], z + (top_add if z > HC + 10 else 0)), 'w': r['w'] * k + dk, 'ht': r['ht'] * k + dk / 2,
                  'hb': r['hb'] * k + dk / 2, 'e': r['e']})
    # start the shell exactly at z_from (interpolated)
    zs = [r['c'][2] for r in HR]
    if z_from > zs[0] and min(abs(z - z_from) for z in zs) > 0.3:
        def lerp(key):
            return float(np.interp(z_from, zs, [r[key] for r in HR]))
        R.insert(0, {'c': (0, lerp_c(z_from), z_from), 'w': lerp('w') * k + dk, 'ht': lerp('ht') * k + dk / 2, 'hb': lerp('hb') * k + dk / 2,
                     'e': lerp('e')})
    return tk.loft(name, R, n=n, up=(0, -1, 0), cap0='flat', cap1='round')


def lerp_c(z):
    zs = [r['c'][2] for r in HR]
    return float(np.interp(z, zs, [r['c'][1] for r in HR]))


def cut(o, co, no):
    tk.bisect(o, co, no, keep='+', fill=True)
    return o


def lumps(name, centres, r, region, tris_each=22):
    """Carved curls / tufts: chunky faceted lumps (a low icosphere each, squashed onto the surface)."""
    import bmesh
    import bpy
    los, his = [], []
    for i, (c, s) in enumerate(centres):
        for nm, sub in ((f'{name}{i}', 1), (f'{name}{i}_hi', 2)):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r * s)  # (lo: 80 faces, faceted as it is)
            o = tk.from_bm(nm, bm)
            tk.scale(o, (1.0, 0.8, 0.8))
            tk.move(o, c)
            (his if nm.endswith('_hi') else los).append(o)
    for h in his:
        tk.set_region(h, region)
    lo = tk.join(los, name)
    if tris_each < 80:
        tk.decimate(lo, tris_each * len(centres))
    lo['facet'] = 1  # (faceted already: the figure's collapse leaves the lumps alone)
    return lo, his


def hair_piece(name, cage, region, tris):
    lo, hi = tk.lowhigh(cage, name, lo=1, hi=2, region=region)
    tk.decimate(lo, tris)
    add(HEAD, lo, hi)
    return lo, hi


HAIR = (LOOK.get('hair') or {}).get('style', 'short') if not SECRET else 'fur'
HAT = (LOOK.get('hat') or {}).get('kind', 'none') if not SECRET else 'none'
hat_z = HC + 6.0 * H      # where a hat's cuff sits on the head

# hair
if HAIR in ('receding', 'thin'):  # a horseshoe band round the back and sides; the crown bare
    c = shell('hair', HC - 6.0 * H, k=1.07, dk=0.4)
    cut(c, (0, 0, HC + (5.0 if HAIR == 'receding' else 3.6) * H), (0, 0, -1))
    cut(c, (0, -3.4 * H, HC), (0, 1, 0.18))
    hair_piece('hair', c, 'hair', 110)
elif HAIR == 'perm':  # a set perm: a cap of carved curls
    c = shell('hair', HC - 2.0 * H, k=1.08, dk=0.8)
    cut(c, (0, -9.0 * H, HC + 5.2 * H), (0, 0.42, 0.9))
    hair_piece('hair', c, 'hair', 150)
    cs = []
    for k in range(10):  # big set curls round the sides and the nape (the hairline in front stays clear)
        a = math.radians(-10 - k * 32)
        zz = HC + (7.6 if k % 2 else 2.6) * H
        rr = (np.interp(zz, [r['c'][2] for r in HR], [r['w'] for r in HR]) / 2) * 1.02
        py = -math.sin(a) * rr * 0.98
        if py < -5.0 * H:
            continue
        cs.append(((math.cos(a) * rr, py, zz), 1.0))
    for k in range(4):
        a = math.radians(k * 90 + 45)
        cs.append(((math.cos(a) * 6.4, math.sin(a) * 6.4 + 1.4, HC + 14.4 * H), 1.15))
    lo, his = lumps('curls', cs, 4.2 * H, 'hair', tris_each=30)
    add(HEAD, lo, his)
elif HAIR == 'fur':  # the Sasquatch: big carved faceted tufts over the crest and the cheeks
    cs = [((0, 2.0, HC + 13.5), 1.0), ((-5.0, 3.0, HC + 10.5), 1.0), ((5.0, 3.0, HC + 10.5), 1.0), ((-10.0, 2.0, HC + 3.0), 0.9),
          ((10.0, 2.0, HC + 3.0), 0.9), ((-11.0, -3.0, HC - 6.0), 0.9), ((11.0, -3.0, HC - 6.0), 0.9), ((0, 9.0, HC + 4.0), 1.1),
          ((-7.0, 8.0, HC - 2.0), 1.0), ((7.0, 8.0, HC - 2.0), 1.0)]
    lo, his = lumps('tufts', cs, 4.4, 'fur', tris_each=20)
    add(HEAD, lo, his)
    # the heavy brow ridge
    br = tk.loft('brow', [{'c': (-9.0, -11.0, HC + 3.2), 'w': 5.0, 'ht': 1.8, 'hb': 1.8, 'e': 2.4},
                          {'c': (0, -12.6, HC + 3.8), 'w': 5.6, 'ht': 2.2, 'hb': 2.2, 'e': 2.4},
                          {'c': (9.0, -11.0, HC + 3.2), 'w': 5.0, 'ht': 1.8, 'hb': 1.8, 'e': 2.4}], n=8, up=(0, -1, 0), cap0='round', cap1='round')
    hair_piece('brow', br, 'fur', 60)
else:  # short / shaggy / long / twintails: sides and back (under a hat, the hat covers the top)
    top = hat_z + 0.5 if HAT != 'none' else HC + 16.0
    c = shell('hair', HC - (8.0 if HAIR == 'long' else 5.4) * H, k=1.07, dk=0.5)
    if HAT == 'none':
        cut(c, (0, -9.4 * H, HC + 5.6 * H), (0, 0.5, 0.86))
    else:
        cut(c, (0, -3.0 * H, HC), (0, 1, 0.3))
    hair_piece('hair', c, 'hair', 130)
    if HAIR == 'long':  # a long dark curtain down the back, locks framing the face
        bk = tk.loft('hairback', [{'c': (0, 7.6 * H, HC + 2.0 * H), 'w': 24.0 * H, 'ht': 4.0, 'hb': 4.0, 'e': 2.6},
                                  {'c': (0, 9.4 * H, HC - 10.0 * H), 'w': 22.0 * H, 'ht': 3.0, 'hb': 3.0, 'e': 2.8},
                                  {'c': (0, 8.4 * H, HC - 19.0 * H), 'w': 19.0 * H, 'ht': 2.4, 'hb': 2.4, 'e': 2.6}], n=12, up=(0, 1, 0),
                     cap0='round', cap1='round')
        hair_piece('hairback', bk, 'hair', 90)
        for sx in (1, -1):
            lk = tk.loft(f'lock{sx}', [{'c': (sx * 12.0 * H, -5.4 * H, HC + 3.0 * H), 'w': 4.4, 'ht': 2.0, 'hb': 2.0, 'e': 2.4},
                                       {'c': (sx * 12.8 * H, -4.6 * H, HC - 8.0 * H), 'w': 4.2, 'ht': 1.8, 'hb': 1.8, 'e': 2.4},
                                       {'c': (sx * 12.2 * H, -3.0 * H, HC - 14.0 * H), 'w': 3.4, 'ht': 1.4, 'hb': 1.4, 'e': 2.2}], n=8,
                         up=(0, -1, 0), cap0='round', cap1='round')
            hair_piece(f'lock{sx}', lk, 'hair', 34)
    if HAIR == 'twintails':
        for sx in (1, -1):
            tl = tk.loft(f'tail{sx}', [{'c': (sx * 11.6 * H, 4.0 * H, HC - 1.0 * H), 'w': 6.0, 'ht': 3.0, 'hb': 3.0, 'e': 2.4},
                                       {'c': (sx * 15.4 * H, 5.2 * H, HC - 7.0 * H), 'w': 6.4, 'ht': 3.2, 'hb': 3.2, 'e': 2.4},
                                       {'c': (sx * 16.4 * H, 5.0 * H, HC - 13.0 * H), 'w': 4.6, 'ht': 2.4, 'hb': 2.4, 'e': 2.4},
                                       {'c': (sx * 15.6 * H, 4.2 * H, HC - 16.6 * H), 'w': 2.4, 'ht': 1.4, 'hb': 1.4, 'e': 2.2}], n=8,
                         up=(0, -1, 0), cap0='round', cap1='round')
            hair_piece(f'tail{sx}', tl, 'hair', 50)
            tie, tieh = box(f'tie{sx}', (3.6, 3.6, 2.0), (sx * 12.6 * H, 4.2 * H, HC - 2.6 * H), bevel=0.7, region='tie')
            add(HEAD, tie, tieh)
        # bangs under the toque's cuff
        bg = tk.slab('bangs', [(-9.0, 0.0), (9.0, 0.0), (8.0, -3.4), (3.0, -2.6), (0.0, -3.8), (-3.4, -2.6), (-8.0, -3.4)], 2.0,
                     plane='XZ', at=0, bevel=0.6, segs=1)
        tk.move(bg, (0, (surf_y(BVH, 0, hat_z - 1.0) or FRONT) - 0.6, hat_z + 0.4))
        tk.deform(bg, lambda V: V + np.stack([V[:, 0] * 0, 0.045 * V[:, 0] ** 2, V[:, 0] * 0], 1))
        hair_piece('bangs', bg, 'hair', 40)
    if HAIR == 'shaggy':
        cs = [((sx * 12.6 * H, 2.0 * H + k * 3.4, HC - 5.0 * H - abs(k) * 0.8), 0.8) for sx in (1, -1) for k in (-1, 0, 1)]
        cs += [((k * 4.6, 10.6 * H, HC - 4.0 * H), 0.9) for k in (-1, 0, 1)]
        lo, his = lumps('shag', cs, 3.0 * H, 'hair', tris_each=16)
        add(HEAD, lo, his)

# hats
if HAT in ('toque', 'toquePom'):
    cuffk = 1.14
    cr = shell('toque', hat_z + 2.0 * H, k=1.10, dk=0.6, top_add=2.4)
    hair_piece('toque', cr, 'toque', 130)
    cf = tk.loft('cuff', [{'c': (0, lerp_c(z), z), 'w': float(np.interp(z, [r['c'][2] for r in HR], [r['w'] for r in HR])) * cuffk + 1.0,
                           'ht': float(np.interp(z, [r['c'][2] for r in HR], [r['ht'] for r in HR])) * cuffk + 0.5,
                           'hb': float(np.interp(z, [r['c'][2] for r in HR], [r['hb'] for r in HR])) * cuffk + 0.5, 'e': 3.0}
                          for z in (hat_z - 1.0 * H, hat_z + 4.4 * H)], n=16, up=(0, -1, 0), cap0='flat', cap1='flat')
    hair_piece('cuff', cf, 'cuff', 80)
    if HAT == 'toquePom' or FID == 'jojo':
        lo, his = lumps('pom', [((0, 0.8, HC + 19.4 * H), 1.0)], 4.8 * H, 'pom', tris_each=60)
        add(HEAD, lo, his)
elif HAT == 'cap':
    cr = shell('cap', hat_z + 0.6 * H, k=1.09, dk=0.6, top_add=0.8)
    hair_piece('cap', cr, 'cap', 120)
    by = (surf_y(BVH, 0, hat_z + 1.0) or FRONT)
    bpts = [(-9.4, 0.0), (9.4, 0.0), (8.6, -4.6), (5.0, -8.4), (0.0, -9.6), (-5.0, -8.4), (-8.6, -4.6)]
    for nm in ('brim', 'brim_hi'):
        o = tk.slab(nm, [(x * H, y * H) for x, y in bpts], 1.3, plane='XY', at=hat_z + 0.1 * H, bevel=0.45, segs=1 if nm == 'brim' else 2)
        tk.move(o, (0, by + 1.6, 0))  # tucked under the crown's front edge, a gentle curve and a little droop
        tk.deform(o, lambda V: V + np.stack([V[:, 0] * 0, V[:, 0] * 0, -0.012 * V[:, 0] ** 2 - 0.08 * np.clip(by + 1.6 - V[:, 1], 0, 99)], 1))
        if nm == 'brim':
            br_lo = o
        else:
            tk.set_region(o, 'cap')
            br_hi = o
    add(HEAD, br_lo, br_hi)
    bt, bth = box('button', (2.4, 2.4, 1.2), (0, lerp_c(HC + 15.0) + 0.2, HC + 16.4 * H), bevel=0.5, region='cap')
    add(HEAD, bt, bth)
elif HAT == 'capFlaps':  # the trapper's fur hat: a squat crown, a fur cuff, ear flaps down
    cr = shell('trap_hat', hat_z + 1.0 * H, k=1.12, dk=0.8, top_add=0.4)
    hair_piece('trap_hat', cr, 'hat', 110)
    cf = tk.loft('fur_cuff', [{'c': (0, lerp_c(z), z), 'w': float(np.interp(z, [r['c'][2] for r in HR], [r['w'] for r in HR])) * 1.2 + 1.2,
                               'ht': float(np.interp(z, [r['c'][2] for r in HR], [r['ht'] for r in HR])) * 1.2 + 0.6,
                               'hb': float(np.interp(z, [r['c'][2] for r in HR], [r['hb'] for r in HR])) * 1.2 + 0.6, 'e': 2.8}
                              for z in (hat_z - 0.6 * H, hat_z + 4.8 * H)], n=16, up=(0, -1, 0), cap0='flat', cap1='flat')
    hair_piece('fur_cuff', cf, 'hatfur', 90)
    for sx in (1, -1):
        fl = tk.slab(f'flap{sx}', [(-5.0, 0.0), (5.0, 0.0), (4.0, -9.0), (0.0, -11.4), (-4.0, -9.0)], 2.4, plane='YZ', at=sx * 15.4 * H,
                     bevel=0.9, segs=1)
        tk.move(fl, (0, 1.2 * H, hat_z + 0.4))
        tk.rotate(fl, sx * 8, 'Y', pivot=(sx * 15.4 * H, 0, hat_z))
        hair_piece(f'flap{sx}', fl, ('hat', [('hatfur', lambda C, N, sx=sx: N[:, 0] * sx < -0.3)]), 40)

# facial hair
FACIAL = LOOK.get('facial', 'none') if not SECRET else 'none'


def wrap_face(o, lift=0.4):
    """Bend a flat piece (built in the XZ plane at y = 0) onto the face: each vertex moves to the face surface's y
    at its (x, z), keeping its own thickness."""
    V = tk.verts(o)
    ys = np.array([(surf_y(BVH, x, z) or FRONT) for x, _, z in V])
    V[:, 1] = V[:, 1] + ys - lift
    tk.set_verts(o, V)


if FACIAL in ('walrus', 'moustache') or (FACIAL in ('beard', 'fullBeard')):
    big = FACIAL == 'walrus'
    mz = HC - 6.6 * H
    pts = ([(0.0, 0.9), (3.2, 1.5), (6.6, -0.6), (7.8, -4.8), (6.0, -5.6), (3.4, -2.8), (0.0, -2.2)] if big else
           [(0.0, 0.6), (2.8, 0.9), (5.6, -0.6), (5.8, -2.6), (3.0, -1.8), (0.0, -1.6)])
    pts = [(x, z) for x, z in pts] + [(-x, z) for x, z in reversed(pts[1:-1])]
    for nm in ('tache', 'tache_hi'):
        o = tk.slab(nm, [(x * H, z * H + mz) for x, z in pts], 2.6 if big else 2.0, plane='XZ', at=-1.3, bevel=0.7, segs=1 if nm == 'tache' else 2)
        wrap_face(o, lift=0.2)
        if nm == 'tache':
            t_lo = o
        else:
            tk.set_region(o, 'tache')
            t_hi = o
    add(HEAD, t_lo, t_hi)
if FACIAL in ('beard', 'fullBeard'):  # a beard: a shell round the jaw below the mouth, longer on the old man
    long_ = 9.0 if FACIAL == 'fullBeard' else 2.6
    bz0 = HC - 14.6 * H - long_
    R = []
    for z, k in ((bz0, 0.55), (HC - 13.0 * H, 1.02), (HC - 9.0 * H, 1.08), (HC - 4.0 * H, 1.08)):
        zz = max(z, HR[0]['c'][2])
        w = float(np.interp(zz, [r['c'][2] for r in HR], [r['w'] for r in HR]))
        ht = float(np.interp(zz, [r['c'][2] for r in HR], [r['ht'] for r in HR]))
        hb = float(np.interp(zz, [r['c'][2] for r in HR], [r['hb'] for r in HR]))
        R.append({'c': (0, lerp_c(zz) - (1.2 if z < HC - 13 else 0), z), 'w': w * k + 1.0, 'ht': ht * k + 1.0, 'hb': hb * k, 'e': 2.6})
    bd = tk.loft('beard', R, n=14, up=(0, -1, 0), cap0='round', cap1='flat')
    cut(bd, (0, -2.0, 0), (0, -1, 0))   # the front half (the jaw and chin)
    cut(bd, (0, 0, HC - 7.2 * H), (0, -0.25, -1))  # below the moustache line
    hair_piece('beard', bd, 'beard', 120 if FACIAL == 'fullBeard' else 90)

# glasses: chunky round rims (kept whole: thin parts crumple in the collapse)
GL = LOOK.get('glasses', 'none') if not SECRET else 'none'
if GL in ('readingChain', 'reading') and FID != 'odile':
    gz = HC - 0.6 * H
    with facet.keeping():
        rims = []
        for sx in (1, -1):
            cx = sx * 5.4 * H
            gy = (surf_y(BVH, cx, gz) or FRONT) - 1.4
            half = GL == 'reading' and FID == 'hollis'   # half-moon readers
            ang = np.linspace(math.pi if half else 0, 2 * math.pi, 9 if half else 9)[:None if half else -1]
            pts = [(cx + 3.2 * H * math.cos(a), gy, gz + (2.4 if half else 3.0) * H * math.sin(a) + (0.6 if half else 0)) for a in ang]
            r = tk.tube(f'rim{sx}', pts, 0.42, n=4, closed=not half, cap0='round', cap1='round')
            rims.append(r)
            ar_y0 = gy + 0.4
            arm = tk.tube(f'temple{sx}', [(cx + sx * 3.2 * H, gy, gz), (sx * 13.0 * H, ar_y0 + 6.0, gz + 0.4), (sx * 13.4 * H, 2.0 * H, gz - 1.2)], 0.38, n=4)
            rims.append(arm)
        by_ = (surf_y(BVH, 0, gz + 0.6) or FRONT) - 1.6
        rims.append(tk.tube('bridge', [(-2.3 * H, by_ + 0.2, gz + 0.6), (0, by_, gz + 1.2), (2.3 * H, by_ + 0.2, gz + 0.6)], 0.38, n=4))
        hs = [tk.copy(r, r.name + '_hi') for r in rims]
        for h_ in hs:
            tk.set_region(h_, 'frame')
        add(HEAD, tk.join(rims, 'glasses'), hs)
if FID == 'gerard':  # the pencil behind his ear
    pz = HC + 1.0 * H
    pc, pch = tube('pencil', [(13.4 * H, -4.0 * H, pz - 1.8), (14.4 * H, 5.0 * H, pz + 1.4)], 0.75, region='pencil', n=6)
    add(HEAD, pc, pch)

# ------------------------------------------------------------------ parts
import bpy  # noqa: E402


def part(name, group, bone, kind='matte'):
    if not group:
        return
    lo = tk.join([g[0] for g in group], name)
    his = [h for g in group for h in g[1]]
    F.part(name, lo, his, bone=bone, kind=kind)


part('base', BASE, 'root', kind='gloss')
part('body', BODY, 'root')
with facet.keeping():
    part('spring', SPRING, 'root', kind='metal')
part('head', HEAD, 'head')
F.log('tris', F.tris(), {p.name: tk.tri_count(p.low) for p in F.parts})
OUT = os.path.join(F.out, F.id)

if '--preview' in ARGS:
    for p_ in F.parts:  # r12-toys2: preview the head at its exported (smaller) size
        if p_.name == 'head':
            for o_ in [p_.low] + list(p_.highs):
                tk.deform(o_, lambda V: np.array(NP) + (V - np.array(NP)) * HEADK)
    lows = [p.low for p in F.parts]
    highs = [h for p in F.parts for h in p.highs]
    cz = (HC + 6) / 2
    tk.preview(OUT + '_p1.png', highs, cam=((70, -150, 70), (0, 0, cz)), lens=60, res=(520, 520))
    tk.preview(OUT + '_p3.png', lows, cam=((70, -150, 70), (0, 0, cz)), lens=60, res=(520, 520))
    tk.preview(OUT + '_p4.png', lows, cam=((-60, 150, 60), (0, 0, cz)), lens=60, res=(520, 520))
    sys.exit(0)

# ------------------------------------------------------------------ bake and paint
import paint as pt  # noqa: E402
import face  # noqa: E402

FAST = '--fast' in ARGS
F.unwrap()
F.bake(ao_samples=24 if FAST else 96, ao_dist=6.0, reuse='--repaint' in ARGS)


def col_of(key, default):
    return hx(default)


def sett_cols(o):
    st = ((o or {}).get('sett') or {}).get('stripes') or []
    return list(dict.fromkeys(hx(c) for c, _ in st))


def plaid(P, m, cols, sh, period=3.2, brush='cloth'):
    """A woven check painted in figure space: the ground colour, then the bands both ways, darker where they cross."""
    if not m.any():
        return
    X, Yc, Z = P.X, P.Y, P.Z
    a = cols[0]
    b = cols[1] if len(cols) > 1 else '#1a1614'
    c = cols[2] if len(cols) > 2 else None
    P.fill(m, pt.ramp(a, 6, shift=0.05), tone=sh, base=0.0, brush=brush)
    u = np.mod((X + 0.35 * Yc) / period, 1.0)
    v = np.mod(Z / period, 1.0)
    bu, bv = u < 0.42, v < 0.42
    P.fill(m & (bu ^ bv), pt.ramp(b, 6, shift=0.05), tone=sh, base=0.08, brush=False)
    P.fill(m & bu & bv, pt.ramp(b, 6, shift=0.05), tone=sh, base=-0.25, brush=False)
    if c:
        P.fill(m & ((np.abs(u - 0.7) < 0.05) | (np.abs(v - 0.7) < 0.05)), pt.ramp(c, 5), tone=sh, base=0.1, brush=False)


def realmask(s, face, cap=96):
    """r12-fonts: the line's antialiased coverage in real type (tools/fonts/realmask.py, run with the system python3)"""
    import subprocess
    import tempfile
    out = os.path.join(tempfile.gettempdir(), 'bb_text_%d.npy' % (abs(hash((s, face, cap))) % 10 ** 9))
    subprocess.run(['python3', '-I', os.path.join(HERE, '..', '..', '..', 'fonts', 'realmask.py'), face, str(cap), out, s],
                   check=True, capture_output=True)
    m = np.load(out).astype(np.float32)
    os.remove(out)
    return m


def text_on(P, s, fface, c, axis, width, height, col, where=None, up=(0, 0, 1), shadow='#120e0c'):
    """Lettering printed on the surface (r12-fonts: real type, antialiased, blended over the paint; a hard drop shadow
    of 6% of the cap height, as on toy packaging)"""
    m = realmask(s, fface)
    U, V, W, a = P.frame(c, axis, up)
    rows, cols = m.shape
    px = min(width / cols, height / rows)
    face_ = (np.einsum('ijk,k->ij', P.on, a) > 0.3) & (np.abs(W) < 2.0) & P.mask
    if where is not None:
        face_ &= where
    fu = U / px + cols / 2 - 0.5
    fv = rows / 2 - V / px - 0.5

    def cov(dc, dr):  # bilinear coverage of the mask, shifted by (dc, dr) mask px
        x, y = fu - dc, fv - dr
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        tx, ty = x - x0, y - y0
        out = np.zeros(x.shape, np.float32)
        for ox, oy, w in ((0, 0, (1 - tx) * (1 - ty)), (1, 0, tx * (1 - ty)), (0, 1, (1 - tx) * ty), (1, 1, tx * ty)):
            xi, yi = x0 + ox, y0 + oy
            ok = face_ & (xi >= 0) & (xi < cols) & (yi >= 0) & (yi < rows)
            out[ok] += (w[ok] * m[yi[ok], xi[ok]]).astype(np.float32)
        return out

    def ink(alpha, colour):
        on = face_ & (alpha > 0.004)
        rgb = np.asarray(pt.hexrgb(colour) if isinstance(colour, str) else colour, np.float32)
        P.rgb[on] = P.rgb[on] * (1 - alpha[on, None]) + rgb * alpha[on, None]
        P.idx[on & (alpha > 0.5)] = -2

    body = cov(0, 0)
    if shadow:
        d = rows * 0.07
        ink(np.clip(cov(d, d) - body, 0, 1), shadow)
    ink(body, col)


def paint(P):
    X, Yc, Z = P.X, P.Y, P.Z
    sh = P.shade(light=0.0, ao=0.85, cav=1.1)
    # base: glossy black vinyl (the secret: gold)
    if SECRET:
        GOLD = pt.ramp('#d9a640', 7, dark=0.6, light=0.6, shift=0.08)
        P.fill('base', GOLD, tone=sh * 1.4, base=0.1, brush='metal')
        P.fill('plate', GOLD, tone=sh * 1.4, base=0.0, brush='metal')
        name_col, sh_col = '#16110e', '#e8c868'
    else:
        P.fill('base', pt.ramp('#1d1a1c', 6, shift=0.05, light=0.55), tone=sh * 1.3, base=0.05, brush='lacquer')
        P.fill('plate', pt.ramp('#1d1a1c', 6, shift=0.05, light=0.55), tone=sh * 1.3, base=0.0, brush='lacquer')
        name_col, sh_col = '#f0c858', '#0c0a0a'
    text_on(P, NAMES[FID], 'ggd', (0, -BD / 2, BH * 0.52), (0, -1, 0), BW - 6.0, BH * 0.56, name_col, where=P.region('plate'), shadow=sh_col)
    text_on(P, 'BUSHED BOBBLERS - SERIES 1', 'silk', (0, BD / 2, BH * 0.5), (0, 1, 0), BW - 4.0, 2.2,
            '#16110e' if SECRET else '#c8a848', where=P.region('base'), shadow=None)
    P.fill('steel', pt.ramp('#9aa0a6', 7, dark=0.7, light=0.7, shift=0.05), tone=sh * 1.5, base=0.1, brush='metal')
    if SECRET:
        FUR = pt.ramp('#6a4a32', 7, shift=0.07)
        P.fill('fur', FUR, tone=sh, base=0.0, brush='fur')
        P.fill('fur2', pt.ramp('#7a5a3e', 7, shift=0.07), tone=sh, base=0.08, brush='fur')
        P.fill('skin', pt.ramp('#4a3a32', 7, shift=0.06), tone=sh, base=0.1, brush='skin')
        P.fill('skin2', pt.ramp('#3e302a', 7, shift=0.06), tone=sh, base=0.1, brush='pvc')
        fc = face.Face(P, c=(0, -12.0, HC - 1.0), axis=(0, -1, 0), where=P.region('skin'), seed=1967)
        fc.eyes('oval', spread=10.0, size=1.05, dy=0.4, uneven=0.15)
        fc.mouth('grin', w=7.0, dy=-7.4, weight=0.75, teeth=4)
        P.lines(['fur', 'fur2'], ['skin', 'skin2', 'base'], step=1)
        P.clusters()
        return P.done()
    skin = hx(SPEC.get('skin') or '#d8a888')
    if isinstance(SPEC.get('skin'), dict):
        skin = '#d8a888'
    SK = pt.ramp(skin, 7, shift=0.06)
    P.fill('skin', SK, tone=sh, base=0.12, brush='pvc')
    # clothes
    shirt = LOOK.get('shirt') or {}
    sc = sett_cols(shirt)
    if sc:
        plaid(P, P.region('shirt'), sc, sh, period=3.0)
    else:
        P.fill('shirt', pt.ramp(shirt.get('color', '#c8c0b0'), 6, shift=0.05), tone=sh, base=0.05, brush='cloth')
        if shirt.get('kind') == 'henley':  # the button placket
            pl = P.region('shirt') & (np.abs(X) < 0.5) & (Yc < -2) & (Z > NECK - 7.0)
            P.fill(pl, pt.ramp(shirt.get('color', '#c8c0b0'), 6, shift=0.05), tone=sh, base=-0.2, brush=False)
            for k in range(3):
                P.flat(P.region('shirt') & ((X ** 2 + (Z - (NECK - 2.0 - k * 1.8)) ** 2) < 0.18) & (Yc < -2), '#3a2c22')
        if shirt.get('kind') == 'thermal':  # waffle knit
            P.fill(P.region('shirt') & ((np.mod(X * 1.6, 1) < 0.18) | (np.mod(Z * 1.6, 1) < 0.18)), pt.ramp(shirt.get('color', '#c8c0b0'), 6), tone=sh, base=-0.15, brush=False)
    ou = LOOK.get('outer') or {}
    oc = sett_cols(SPEC.get('outer') and {'sett': SPEC['outer'].get('check')} or ou) if ou.get('kind') == 'mackinaw' else sett_cols(ou)
    if ou.get('kind') == 'mackinaw':
        st = (SPEC.get('outer') or {}).get('check', {}).get('stripes') or []
        oc = list(dict.fromkeys(hx(c) for c, _ in st)) or ['#a3161b', '#141012']
        plaid(P, P.region('outer'), oc, sh, period=4.6)
    elif ou.get('kind') not in (None, 'none'):
        ocol = ou.get('color', '#6a5a4a')
        P.fill('outer', pt.ramp(ocol, 7, shift=0.06), tone=sh, base=0.04, brush='cloth')
        if ou.get('kind') == 'cardigan':  # ribbed knit: vertical ribs, a darker band at the hem and the cuffs
            om = P.region('outer')
            P.fill(om & (np.mod(X * 1.3 + Yc * 0.5, 1.0) < 0.22), pt.ramp(ocol, 7, shift=0.06), tone=sh, base=-0.18, brush=False)
            P.fill(om & (Z < WAIST + 2.2), pt.ramp(ou.get('color2', ocol), 7, shift=0.06), tone=sh, base=0.05, brush='cloth')
            for k in range(4):  # buttons down the open front edge
                for sx in (1, -1):
                    bx = sx * (2.4 + 2.2 * (WAIST + 3 + k * 3.0 - WAIST) / max(NECK - WAIST, 1))
                    P.flat(om & ((X - bx) ** 2 + (Z - (WAIST + 3.0 + k * 3.0)) ** 2 < 0.3) & (Yc < -2) & (X * sx < 0) | False, '#2a2018')
        if ou.get('kind') == 'quiltVest':  # quilted channels
            om = P.region('outer')
            P.fill(om & (np.mod(Z / 2.4, 1.0) < 0.14), pt.ramp(ocol, 7, shift=0.06), tone=sh, base=-0.3, brush=False)
        if ou.get('kind') == 'parka':
            om = P.region('outer')
            P.fill(om & (np.abs(Z - (WAIST + 7.5)) < 0.3), pt.ramp(ocol, 7), tone=sh, base=-0.3, brush=False)  # the waist cinch
            # the reserve's shoulder flash: a gold-edged patch on the left arm
            patch = om & ((X - 10.0) ** 2 / 4 + (Z - (Z0 + 20.0)) ** 2 / 5 < 1) & (X > 7)
            P.flat(patch, '#c8a020')
            P.flat(om & ((X - 10.0) ** 2 / 2.6 + (Z - (Z0 + 20.0)) ** 2 / 3.4 < 1) & (X > 7), '#2e4a2a')
    P.fill('ruff', pt.ramp(ou.get('color2', '#6a5a44'), 6, shift=0.06), tone=sh, base=0.12, brush='fur')
    P.fill('zip', pt.ramp('#2a2a24', 5), tone=sh, base=0.0, brush=False)
    legs = (LOOK.get('legs') or {}).get('color', '#4a4036')
    P.fill('legs', pt.ramp(legs, 7, shift=0.06), tone=sh, base=0.02, brush='cloth')
    if (LOOK.get('legs') or {}).get('kind') == 'jeans':  # a seam and a little fade on the thighs
        P.fill(P.region('legs') & (np.abs(np.abs(X) - 3.4 * BS) < 0.25), pt.ramp(legs, 7), tone=sh, base=0.25, brush=False)
    P.fill('belt', pt.ramp(LOOK.get('belt') or '#3a2618', 6, shift=0.05), tone=sh, base=0.0, brush='pvc')
    P.flat(P.region('belt') & (np.abs(X) < 1.0) & (Yc < -2), '#c8a048')
    if APRON:
        acol = LOOK.get('apron') or '#e8e0cc'
        P.fill('apron', pt.ramp(acol, 6, shift=0.05), tone=sh, base=0.1, brush='cloth')
        if FID in ('gerard', 'odile'):  # the store's apron: PRUNEAU in brown pixel caps on the bib
            # r12-toys2: on the flat brick torso's bib now (its front is at -TD/2)
            text_on(P, 'PRUNEAU', 'silkb', (0, -TD / 2, Z0 + 16.8 * BS), (0, -1, 0), 8.4, 1.8, '#5a3a22', where=P.region('apron'), shadow=None)
    if LOOK.get('suspenders'):  # two straps over the shoulders
        su = LOOK['suspenders']
        m = (np.abs(np.abs(X) - 3.6 * BS) < 0.7) & (Z > WAIST) & (P.region('shirt') | P.region('apron'))
        P.fill(m, pt.ramp(su, 6, shift=0.05), tone=sh, base=0.0, brush=False)
    boot = (LOOK.get('feet') or {}).get('color', '#3a2a1e')
    P.fill('boot', pt.ramp(boot, 7, shift=0.06), tone=sh, base=0.05, brush='pvc')
    P.fill('cuff', pt.ramp('#c8b898', 6, shift=0.05), tone=sh, base=0.05, brush='cloth')
    P.fill('sole', pt.ramp('#2a2420', 5), tone=sh, base=0.0, brush=False)
    P.fill('lace', pt.ramp(boot, 7, shift=0.06), tone=sh, base=-0.1, brush='pvc')
    P.fill(P.region('lace') & (np.mod(Yc * 1.4, 1.0) < 0.3), pt.ramp('#c8a868', 5), tone=sh, base=0.0, brush=False)
    gl = (LOOK.get('hands') or {}).get('color', '#7a5434')
    P.fill('glove', pt.ramp(gl, 6, shift=0.05), tone=sh, base=0.05, brush='cloth' if (LOOK.get('hands') or {}).get('kind') == 'knit' else 'pvc')
    # hair, hats
    hcol = (LOOK.get('hair') or {}).get('color', '#5a3e26')
    hair_brush = {'preset': 'fur', 'flow': 'down', 'L': 2.8, 'W': 0.55, 'cover': 1.6}
    for r_ in ('hair', 'tache', 'beard'):
        P.fill(r_, pt.ramp(hcol, 7, shift=0.06), tone=sh, base=0.1 if r_ != 'hair' else 0.05, brush=hair_brush, tex=False)
    P.fill('tie', pt.ramp('#d83a3a', 6), tone=sh, base=0.1, brush='pvc')
    hat = LOOK.get('hat') or {}
    P.fill('toque', pt.ramp(hat.get('color', '#2a5a8a'), 7, shift=0.06), tone=sh, base=0.05, brush='cloth')
    tm = P.region('toque')
    if FID == 'megan':  # a gold band knitted round the toque
        P.fill(tm & (np.abs(Z - (hat_z + 7.6)) < 1.1), pt.ramp('#c8a020', 6), tone=sh, base=0.1, brush='cloth')
    if FID == 'jojo':  # knit rows
        P.fill(tm & (np.mod(Z / 1.6, 1.0) < 0.2), pt.ramp(hat.get('color', '#2a5a8a'), 7), tone=sh, base=-0.2, brush=False)
    P.fill('cuff', pt.ramp(hat.get('color2', hat.get('color', '#2a5a8a')) if FID != 'megan' else hat.get('color', '#2f4a2a'), 7, shift=0.06), tone=sh, base=0.08, brush='cloth')
    if FID == 'megan':
        P.fill(P.region('cuff') & (np.abs(Z - (hat_z + 1.7)) < 0.8), pt.ramp('#c8a020', 6), tone=sh, base=0.1, brush=False)
    P.fill('pom', pt.ramp(hat.get('color2', '#e8e0cc'), 6, shift=0.05), tone=sh, base=0.15, brush={'preset': 'fur', 'L': 1.8}, tex=False)
    P.fill('cap', pt.ramp(hat.get('color', '#2a3a4a'), 7, shift=0.06), tone=sh, base=0.05, brush='cloth')
    if HAT == 'cap':  # a patch on the front of the cap: a little moose, in two inks
        cm = P.region('cap') & (Yc < -8) & (Z > hat_z + 2.0)
        P.flat(cm & ((X / 3.2) ** 2 + ((Z - (hat_z + 5.2)) / 2.4) ** 2 < 1), '#c8a048')
        text_on(P, 'K.L.', 'silkb', (0, -12.0, hat_z + 5.2), (0, -1, 0.2), 4.4, 1.5, '#2a3a4a', where=cm, shadow=None)
    P.fill('hat', pt.ramp(hat.get('color', '#5a4430'), 7, shift=0.06), tone=sh, base=0.05, brush='pvc')
    P.fill('hatfur', pt.ramp(hat.get('color2', '#8a6a48'), 7, shift=0.06), tone=sh, base=0.1, brush='fur', tex=False)
    P.fill('frame', pt.ramp('#b08a48', 6, dark=0.6, light=0.6), tone=sh * 1.4, base=0.1, brush='metal')
    P.fill('pencil', pt.ramp('#e8b830', 5), tone=sh, base=0.15, brush=False)
    P.fill('wood', pt.ramp('#9a6a3c', 7, shift=0.06), tone=sh, base=0.05, brush={'preset': 'wood', 'flow': 'along', 'axis': (0, 0, 1)})
    P.fill('edge', pt.ramp('#c8ccd0', 6), tone=sh, base=0.25, brush='metal')
    P.fill('iron', pt.ramp('#2e2c2c', 6, light=0.6), tone=sh * 1.3, base=0.1, brush='metal')
    P.fill('board', pt.ramp('#9a6a3c', 6), tone=sh, base=0.05, brush={'preset': 'wood', 'flow': 'along', 'axis': (0, 0, 1)})
    P.fill('paper', pt.ramp('#efe8d6', 5), tone=sh, base=0.2, brush=False)
    pm = P.region('paper')
    for k in range(5):  # her notes: pencil lines
        P.flat(pm & (np.abs(Z - (Z0 + 13.0 + k * 1.3)) < 0.18) & (np.mod(X * 0.9 + k, 3.0) < 2.4), '#5a5a6a')
    # ---- the face (lib/face.py: hand-brushed ink)
    fcz = HC - 1.0 * H
    fc = face.Face(P, c=(0, FRONT, fcz), axis=(0, -1, 0), where=P.region('skin'), seed=abs(hash(FID)) % 997)
    old = FID in ('gerard', 'odile', 'hollis')
    eye_kind = {'gerard': 'oval', 'odile': 'oval', 'hollis': 'lid', 'doug': 'oval', 'jojo': 'oval', 'lucien': 'bean', 'esko': 'lid', 'megan': 'oval'}[FID]
    fc.eyes(eye_kind, spread=10.6 * H, size=1.15 * H if not KID else 1.3, dy=0.6, uneven=0.15, lashes=1 if FID in ('odile', 'megan', 'jojo') else 0)
    bw = {'gerard': 0.95, 'hollis': 0.95, 'esko': 0.85, 'lucien': 0.75, 'doug': 0.7, 'odile': 0.45, 'megan': 0.45, 'jojo': 0.4}[FID]
    bcol = {'gerard': '#e8e4dc', 'hollis': '#e8e4dc', 'odile': '#9a9088'}.get(FID)
    bk = {'gerard': 'worried', 'hollis': 'flat', 'esko': 'angry', 'doug': 'raised', 'lucien': 'flat'}.get(FID, 'flat')
    for sx in (-1, 1):
        u = sx * 5.6 * H
        inner, outer_ = {'angry': (-0.45, 0.25), 'worried': (0.4, -0.3), 'flat': (0, 0), 'raised': ((0.5, 0.45) if sx > 0 else (0, 0))}[bk]
        w = 4.0 * H
        pts = [(u - sx * w / 2, 4.4 + inner * w / 2), (u, 4.4 + (inner + outer_) * w / 4 + 0.3), (u + sx * w / 2, 4.4 + outer_ * w / 2)]
        fc.stroke(pts, bw, taper=(0.95, 0.3), wobble=0.02, col=bcol)
    mouth = {'gerard': None, 'hollis': None, 'esko': None, 'lucien': None, 'odile': ('smug', 4.4), 'doug': ('grin', 6.0), 'jojo': ('grin', 5.2),
             'megan': ('upturn', 4.6)}[FID]
    if mouth:
        fc.mouth(mouth[0], w=mouth[1], dy=-7.6 * H, weight=0.55, teeth=3)
    elif FACIAL == 'walrus' or FACIAL == 'moustache':  # a little smile peeking under the moustache
        fc.mouth('dash', w=3.2, dy=-9.4 * H, weight=0.45)
    if old:  # crow's feet and a forehead line, in a soft brown
        for sx in (-1, 1):
            for k in range(2):
                fc.stroke([(sx * 8.2 * H, 0.6 - k * 1.1), (sx * 9.6 * H, 0.9 - k * 1.5)], 0.22, col='#9a6a54', taper=(0.6, 0.4))
        fc.stroke([(-4.0, 7.2), (0.0, 7.6), (4.0, 7.2)], 0.24, col='#a87a64', taper=(0.5, 0.5))
    fc.blush(16.0 * H, -4.0, rx=2.6, ry=1.4, col='#e8907e' if not KID else '#ec7c76')
    if KID:
        fc.freckles(0, -2.6, spread=9.0, n=4, size=0.24)
    if FID == 'doug':  # stubble: a stippled shadow on the jaw
        sm = P.region('skin') & (Z < HC - 6.0 * H) & (Yc < -3.0)
        who, d = P.dabs(sm, size=0.36, spacing=0.8, seed=12)
        P.flat(sm & (who >= 0) & (d < 0.6), '#7a6050')
    if FID in ('hollis', 'gerard'):  # age spots on the scalp
        sm = P.region('skin') & (Z > HC + 7.0)
        who, d = P.dabs(sm, size=0.9, spacing=4.0, seed=5)
        P.fill(sm & (who >= 0) & (who % 3 == 0), SK, tone=sh, base=-0.35, brush=False)
    P.lines(['skin'], ['hair', 'tache', 'beard', 'toque', 'cuff', 'cap', 'hat', 'hatfur'], step=1)
    P.lines(['outer'], ['shirt'], step=1)
    P.lines(['legs'], ['boot', 'shirt', 'outer', 'apron'], step=1)
    P.clusters()
    return P.done()


P = pt.Painter(F.maps, F.region_index, F.size)
F.finish(paint(P), roughness=0.6)
F.drop_highs()


# ------------------------------------------------------------------ export for the game (metres, two nodes)
def export_game():
    out = os.path.join(F.out, f'{FID}_game.glb')
    for o in list(bpy.context.scene.objects):
        o.select_set(False)
    mat = F.material
    mat.name = f'B_bb_{FID}'
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.interpolation = 'Linear'
    nodes = {}
    for grp, names in (('head', ['head']), ('body', ['base', 'body', 'spring'])):
        objs = [tk.copy(p.low, p.name + '_x') for p in F.parts if p.name in names]
        o = tk.join(objs, f'bb_{FID}_{grp}')
        V = tk.verts(o)
        piv = np.array(NP) if grp == 'head' else np.zeros(3)
        tk.set_verts(o, (V - piv) * SCALE * (HEADK if grp == 'head' else 1.0))  # r12-toys2: the smaller head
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
    if img.size[0] > 1024:
        img.scale(1024, 1024)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_image_format='JPEG', export_jpeg_quality=92, export_animations=False, export_skins=False,
                              export_tangents=False, export_normals=True)
    F.log('game glb', out, {k: tk.tri_count(v) for k, v in nodes.items()})


export_game()
