"""BUSHED r12-shop: Pruneau's general store as what such stores really were in rural Quebec and northern Ontario: the
front rooms of the family's house. A two-storey timber-frame house in weathered white clapboard on a fieldstone
foundation, a steep front gable roofed in green standing-seam tin, a brick chimney, half-round gutters, the shop's
glazed door and two display windows under a full-width gallery (turned posts, scroll brackets, railings, lattice
skirt), double-hung 2-over-2 windows with casings, drip caps and sills, curtains and blinds upstairs, a one-storey
kitchen ell behind with its own side door (storm door), stoop and chimney. Inside, the shop's old parlour finishes
(worn fir floor, sage beadboard wainscot, a real 1905-1915 wallpaper, beadboard ceiling, crown moulding) and the
family kitchen through the back door (linoleum, cream beadboard, kitchen wallpaper, painted cabinets, enamel sink).

    blender -b --python tools/blender/store/house.py [-- preview]        (run from games/bushed)

Inputs: out/bushed/house_build/tex/ (tools/blender/store/house_tex.py: Poly Haven CC0 scans and Cooper Hewitt CC0
wallpapers, recoloured). Output: public/assets/models/store/house.glb with the nodes
  house_shell   exterior (siding, trim, roofs, porch, chimneys, gutters, foundation, windows' outsides)
  house_int     the shop's and the kitchen's finishes (floors, wainscot, wallpaper, ceilings, cabinets)
  house_up      the upstairs rooms seen through the windows (they glow at night)
  house_glass   every pane (the game swaps in its own glass)
  house_door    the shop door leaf (origin at its hinge, leaf along +x)
  house_storm   the kitchen's storm door (origin at its hinge, leaf along +z)
  house_mailbox the rural mailbox on its post (origin at the post's foot)
Geometry is written in the game's store frame (x right, y up, z toward the road, metres, origin at the footprint
centre on the ground) and turned into Blender's Z-up frame on the way in, so the GLB comes back out in game units.
"""
import math
import os
import random
import sys

import bpy
import bmesh  # noqa: F401
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ROOT = os.path.abspath(os.path.join(GAME, '..', '..'))
TEX = os.path.join(ROOT, 'out', 'bushed', 'house_build', 'tex')
OUT = os.path.join(GAME, 'public', 'assets', 'models', 'store', 'house.glb')
PREV = os.path.join(ROOT, 'out', 'bushed', 'house_build')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

# ------------------------------------------------------------------------------------------------ plan (store.ts STORE)
W, D, T = 8.0, 11.0, 0.16
F = 0.42                 # shop floor
CEIL = F + 3.1           # shop ceiling
F2 = 3.82                # upstairs floor
UCEIL = 6.45             # upstairs ceiling
EAVE = 6.55              # top of the side walls
PITCH = math.radians(35)
TP = math.tan(PITCH)
HEEL = 0.24              # roof surface above the wall plate at the wall line
OH, RK = 0.3, 0.3        # eave and rake overhangs
FASCIA = 0.2
IX, IZ = W / 2 - T, D / 2 - T


def roof_top(x):
    return EAVE + HEEL + (W / 2 - abs(x)) * TP


RIDGE = roof_top(0)
# the gallery (porch)
PZ0, PZ1 = D / 2, D / 2 + 2.5
DECK = F - 0.02
POSTS = [-4.08, -1.3, 1.3, 4.08]
POST_Z = PZ1 - 0.12
BEAM0, BEAM1 = F + 2.62, F + 2.78
PR_EDGE = PZ1 + 0.38
PR_K = 0.25              # 3:12


def porch_top(z):
    return BEAM1 + 0.15 + (POST_Z - z) * PR_K


# the kitchen ell
EX0, EX1, EZ0, EZ1 = -0.9, 3.7, -D / 2, -10.3
ECX = (EX0 + EX1) / 2
EHW = (EX1 - EX0) / 2
E_EAVE = 3.3
E_CEIL = F + 2.45
E_OH, E_RK = 0.3, 0.25


def ell_top(x):
    return E_EAVE + 0.2 + (EHW - abs(x - ECX)) * TP


E_RIDGE = ell_top(ECX)
SIDE_DOOR_Z = -7.0       # the ell's side door (right wall), centre
SD_W, SD_H = 0.9, 2.05

rnd = random.Random(1912)


# ------------------------------------------------------------------------------------------------ mesh builder
class Part:
    def __init__(self):
        self.V, self.F, self.UV, self.M, self.S = [], [], [], [], []


PARTS = {}
CUR = ['house_shell']
STACK = [np.eye(4)]


def node(name):
    CUR[0] = name
    PARTS.setdefault(name, Part())


def push(m):
    STACK.append(STACK[-1] @ m)


def pop():
    STACK.pop()


def Tm(x, y, z):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def Ry(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    return m


def Rx(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c
    return m


def Rz(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    return m


def newell(P):
    n = np.zeros(3)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n += ((a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1]))
    L = np.linalg.norm(n)
    return n / L if L > 1e-12 else n


def boxuv(P, n, tile, uo, vo):
    ax = int(np.argmax(np.abs(n)))
    out = []
    for p in P:
        x, y, z = p
        if ax == 0:
            u, v = (-z if n[0] > 0 else z), y
        elif ax == 2:
            u, v = (x if n[2] > 0 else -x), y
        else:
            u, v = x, (-z if n[1] > 0 else z)
        out.append((u / tile + uo, v / tile + vo))
    return out


def face(mat, P, hint=None, uv=None, tile=1.0, uo=0.0, vo=0.0, smooth=False):
    """a polygon in the current frame; flipped to face `hint` (local) if given; box-projected UVs unless given"""
    P = [np.asarray(p, float) for p in P]
    n = newell(P)
    if hint is not None and np.dot(n, hint) < 0:
        P = P[::-1]
        n = -n
        if uv is not None:
            uv = uv[::-1]
    if uv is None:
        uv = boxuv(P, n, tile, uo, vo)
    M = STACK[-1]
    pt = PARTS[CUR[0]]
    base = len(pt.V)
    for p in P:
        q = M @ np.array([p[0], p[1], p[2], 1.0])
        pt.V.append((q[0], q[1], q[2]))
    pt.F.append(list(range(base, base + len(P))))
    pt.UV.append([tuple(t) for t in uv])
    pt.M.append(mat)
    pt.S.append(smooth)


def quad(mat, a, b, c, d, **k):
    face(mat, [a, b, c, d], **k)


def box(mat, x0, x1, y0, y1, z0, z1, skip='', tile=1.0, uo=None, vo=None, grain=None):
    """axis-aligned box in the current frame; skip: any of 'xXyYzZ' (lower case = the -side). grain 'y' or 'z' turns
    the projection so the texture's u runs along that axis (boards)."""
    if x0 > x1: x0, x1 = x1, x0
    if y0 > y1: y0, y1 = y1, y0
    if z0 > z1: z0, z1 = z1, z0
    uo = rnd.random() * 3 if uo is None else uo
    vo = rnd.random() * 3 if vo is None else vo
    fs = {
        'X': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
        'x': ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
        'Y': ([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], (0, 1, 0)),
        'y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
        'Z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
        'z': ([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], (0, 0, -1)),
    }
    for k, (P, h) in fs.items():
        if k in skip:
            continue
        uv = None
        if grain:
            uv = grain_uv(P, h, grain, tile, uo, vo)
        face(mat, P, hint=h, uv=uv, tile=tile, uo=uo, vo=vo)


def grain_uv(P, n, axis, tile, uo, vo):
    """u along `axis` ('x', 'y' or 'z'), v along the face's other in-plane axis"""
    ai = 'xyz'.index(axis)
    nz = int(np.argmax(np.abs(n)))
    other = [i for i in range(3) if i not in (ai, nz)]
    oi = other[0] if other else (ai + 1) % 3
    return [(p[ai] / tile + uo, p[oi] / tile + vo) for p in P]


def orient(poly):
    a = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return 1 if a > 0 else -1


def lathe(mat, prof, n=16, smooth=True, tile=0.5, a0=0.0, a1=2 * math.pi, caps=True):
    """profile [(r, y)] from the axis at the bottom, out, up and back in; revolved about local y"""
    s = orient(prof + [(0, prof[-1][1]), (0, prof[0][1])])
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    for i in range(len(prof) - 1):
        (r0, y0), (r1, y1) = prof[i], prof[i + 1]
        if r0 < 1e-6 and r1 < 1e-6:
            continue
        dr, dy = r1 - r0, y1 - y0
        nr, ny = (dy, -dr) if s > 0 else (-dy, dr)
        for j in range(n):
            a, b = a0 + (a1 - a0) * j / n, a0 + (a1 - a0) * (j + 1) / n
            am = (a + b) / 2
            hint = (nr * math.cos(am), ny, nr * math.sin(am))
            P = [(r0 * math.cos(a), y0, r0 * math.sin(a)), (r0 * math.cos(b), y0, r0 * math.sin(b)),
                 (r1 * math.cos(b), y1, r1 * math.sin(b)), (r1 * math.cos(a), y1, r1 * math.sin(a))]
            rm = (r0 + r1) / 2 + 0.02
            uv = [(a * rm / tile, y0 / tile), (b * rm / tile, y0 / tile), (b * rm / tile, y1 / tile), (a * rm / tile, y1 / tile)]
            if r0 < 1e-6:
                P, uv = [P[0], P[2], P[3]], [uv[0], uv[2], uv[3]]
            elif r1 < 1e-6:
                P, uv = [P[0], P[1], P[2]], [uv[0], uv[1], uv[2]]
            face(mat, P, hint=hint, uv=uv, smooth=smooth)


def sweep(mat, prof, x0, x1, caps=True, tile=1.0, smooth=False, uo=None):
    """a closed profile [(y, z)] swept along local x from x0 to x1 (mouldings, gutters, rails)"""
    uo = rnd.random() * 3 if uo is None else uo
    s = orient(prof)
    m = len(prof)
    acc = 0.0
    for i in range(m):
        (y0, z0), (y1, z1) = prof[i], prof[(i + 1) % m]
        dy, dz = y1 - y0, z1 - z0
        L = math.hypot(dy, dz)
        ny, nz = (dz, -dy) if s > 0 else (-dz, dy)
        P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
        uv = [(x0 / tile + uo, acc / tile), (x1 / tile + uo, acc / tile), (x1 / tile + uo, (acc + L) / tile), (x0 / tile + uo, (acc + L) / tile)]
        acc += L
        if L < 1e-7:
            continue
        face(mat, P, hint=(0, ny, nz), uv=uv, smooth=smooth)
    if caps:
        for x, h in ((x0, -1), (x1, 1)):
            for tri in earclip(prof):
                face(mat, [(x, prof[k][0], prof[k][1]) for k in tri], hint=(h, 0, 0))


def slab(mat, poly, z0, z1, tile=1.0, uo=None, vo=None, sides=True):
    """a flat outline [(x, y)] extruded along local z from z0 to z1 (brackets, gables, cut boards)"""
    uo = rnd.random() * 3 if uo is None else uo
    vo = rnd.random() * 3 if vo is None else vo
    for tri in earclip(poly):
        face(mat, [(poly[k][0], poly[k][1], z1) for k in tri], hint=(0, 0, 1), tile=tile, uo=uo, vo=vo)
        face(mat, [(poly[k][0], poly[k][1], z0) for k in tri], hint=(0, 0, -1), tile=tile, uo=uo, vo=vo)
    if not sides:
        return
    s = orient(poly)
    m = len(poly)
    for i in range(m):
        (xa, ya), (xb, yb) = poly[i], poly[(i + 1) % m]
        dx, dy = xb - xa, yb - ya
        nx, ny = (dy, -dx) if s > 0 else (-dy, dx)
        face(mat, [(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)], hint=(nx, ny, 0), tile=tile, uo=uo, vo=vo)


def earclip(poly):
    idx = list(range(len(poly)))
    s = orient(poly)
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(p, a, b, c):
        d1, d2, d3 = cross(a, b, p), cross(b, c, p), cross(c, a, p)
        return (d1 * s > 1e-12) and (d2 * s > 1e-12) and (d3 * s > 1e-12)
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        n = len(idx)
        for i in range(n):
            a, b, c = idx[(i - 1) % n], idx[i], idx[(i + 1) % n]
            if cross(poly[a], poly[b], poly[c]) * s <= 1e-12:
                continue
            if any(inside(poly[k], poly[a], poly[b], poly[c]) for k in idx if k not in (a, b, c)):
                continue
            tris.append((a, b, c))
            idx.pop(i)
            break
        else:
            break
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def tube(mat, pts, r, n=8, smooth=True):
    """a round tube through points (local), square-cut ends"""
    pts = [np.asarray(p, float) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        d /= np.linalg.norm(d)
        up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
        a = np.cross(d, up)
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        rings.append([p + r * (math.cos(2 * math.pi * k / n) * a + math.sin(2 * math.pi * k / n) * b) for k in range(n)])
    for i in range(len(pts) - 1):
        for k in range(n):
            P = [rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]]
            c = (pts[i] + pts[i + 1]) / 2
            hint = sum(P) / 4 - c
            face(mat, P, hint=hint, smooth=smooth, tile=0.3)
    for i, s in ((0, -1), (len(pts) - 1, 1)):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        face(mat, rings[i], hint=d * s)


def rects_minus(x0, x1, y0, y1, holes):
    """the rectangle minus holes [(xa, xb, ya, yb)] as rectangles (column strips)"""
    xs = {x0, x1}
    hs = []
    for (a, b, c, d) in holes:
        a, b, c, d = max(a, x0), min(b, x1), max(c, y0), min(d, y1)
        if a < b and c < d:
            hs.append((a, b, c, d))
            xs |= {a, b}
    xs = sorted(xs)
    out = []
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        if xb - xa < 1e-6:
            continue
        xm = (xa + xb) / 2
        cut = sorted((c, d) for (a, b, c, d) in hs if a <= xm <= b)
        y = y0
        for (c, d) in cut:
            if c > y + 1e-6:
                out.append((xa, xb, y, c))
            y = max(y, d)
        if y1 > y + 1e-6:
            out.append((xa, xb, y, y1))
    return out


def intervals_minus(a, b, cuts):
    out = [(a, b)]
    for (c, d) in cuts:
        nxt = []
        for (p, q) in out:
            if d <= p or c >= q:
                nxt.append((p, q))
                continue
            if c > p:
                nxt.append((p, c))
            if d < q:
                nxt.append((d, q))
        out = nxt
    return [(p, q) for (p, q) in out if q - p > 0.01]


# ------------------------------------------------------------------------------------------------ walls
class Hole:
    def __init__(self, c, w, y0, y1, kind, room='shop', **k):
        self.c, self.w, self.y0, self.y1, self.kind, self.room = c, w, y0, y1, kind, room
        self.k = k

    @property
    def xa(self):
        return self.c - self.w / 2

    @property
    def xb(self):
        return self.c + self.w / 2


def frame(wall):
    """wall frame: x along the wall (left to right seen from outside), y up, +z out of the wall, origin on the outer
    face at the wall's centre on the ground"""
    if wall == 'front':
        return Tm(0, 0, D / 2)
    if wall == 'back':
        return Tm(0, 0, -D / 2) @ Ry(math.pi)
    if wall == 'left':
        return Tm(-W / 2, 0, 0) @ Ry(-math.pi / 2)
    if wall == 'right':
        return Tm(W / 2, 0, 0) @ Ry(math.pi / 2)
    if wall == 'eleft':
        return Tm(EX0, 0, (EZ0 + EZ1) / 2) @ Ry(-math.pi / 2)
    if wall == 'eright':
        return Tm(EX1, 0, (EZ0 + EZ1) / 2) @ Ry(math.pi / 2)
    if wall == 'eback':
        return Tm(ECX, 0, EZ1) @ Ry(math.pi)
    raise ValueError(wall)


CASE = 0.1        # casing width
CASE_T = 0.026    # casing thickness (proud of the wall plane)
SID_B, SID_T = 0.021, 0.006   # clapboard butt / top projection
EXPO = 0.152      # clapboard exposure
# board strips inside the blue_painted_planks scan (image rows between its gaps)
STRIPS = [(118, 278), (292, 451), (465, 620), (634, 786), (800, 955)]


def excl(h):
    """the area of a wall the siding leaves to an opening's trim"""
    if h.kind in ('door', 'pass', 'sdoor'):
        return (h.xa - CASE - 0.005, h.xb + CASE + 0.005, -1, h.y1 + 0.17)
    if h.kind == 'transom':
        return (h.xa - CASE - 0.005, h.xb + CASE + 0.005, h.y0 - 0.1, h.y1 + 0.17)
    return (h.xa - CASE - 0.005, h.xb + CASE + 0.005, h.y0 - 0.1, h.y1 + 0.17)


def siding(xmin_at, xmax_at, y0, y1, holes, extra=()):
    """lapped clapboards on the wall plane (z = 0) between y0 and y1; xmin_at / xmax_at(y) bound each course (gables).
    A course is cut around an opening's trim and, where the trim ends inside the course, carried on above or below it
    (the way clapboards are notched over a drip cap or under a sill)."""
    ex = [excl(h) for h in holes] + list(extra)
    y = y0

    def course(aa, ab, ba, bb, ya, yb, ca, cb, vb, vt, butt=True):
        # ca, cb: the heights within the full course [ya0, yb0] this piece spans (for the slant and the strip)
        uo = rnd.random() * 4
        za, zb = SID_B + (SID_T - SID_B) * ca, SID_B + (SID_T - SID_B) * cb
        va, vb2 = vb + (vt - vb) * ca, vb + (vt - vb) * cb
        face('siding', [(aa, ya, za), (ba, ya, za), (bb, yb, zb), (ab, yb, zb)], hint=(0, 0.1, 1),
             uv=[(aa + uo, va), (ba + uo, va), (bb + uo, vb2), (ab + uo, vb2)])
        if butt:
            face('siding', [(aa, ya, 0), (ba, ya, 0), (ba, ya, za), (aa, ya, za)], hint=(0, -1, 0),
                 uv=[(aa + uo, va), (ba + uo, va), (ba + uo, va + 0.012), (aa + uo, va + 0.012)])

    while y < y1 - 0.02:
        ya, yb = y, min(y1, y + EXPO)
        xa0, xb0 = xmin_at(ya), xmax_at(ya)
        xa1, xb1 = xmin_at(yb), xmax_at(yb)
        over = [e for e in ex if e[2] < yb - 1e-4 and e[3] > ya + 1e-4]
        full = [(e[0], e[1]) for e in over if e[2] <= ya + 1e-4 and e[3] >= yb - 1e-4]
        lo, hi = max(xa0, xa1), min(xb0, xb1)
        segs = intervals_minus(lo, hi, [(e[0], e[1]) for e in over])
        p0, p1 = STRIPS[rnd.randrange(len(STRIPS))]
        vb, vt = 1 - p1 / 1024, 1 - p0 / 1024
        frac = min(1.0, (yb - ya) / EXPO)
        vt = vb + (vt - vb) * frac
        for (a, b) in segs:
            # the slanted ends follow the rake where a course reaches it
            aa = xa0 if abs(a - lo) < 1e-6 else a
            ab = xa1 if abs(a - lo) < 1e-6 else a
            ba = xb0 if abs(b - hi) < 1e-6 else b
            bb = xb1 if abs(b - hi) < 1e-6 else b
            course(aa, ab, ba, bb, ya, yb, 0.0, 1.0, vb, vt)
        for e in over:
            if (e[0], e[1]) in full:
                continue
            for (a, b) in intervals_minus(max(lo, e[0]), min(hi, e[1]), full):
                if ya < e[3] < yb:
                    c = (e[3] - ya) / (yb - ya)
                    course(a, a, b, b, e[3], yb, c, 1.0, vb, vt, butt=False)
                if ya < e[2] < yb:
                    c = (e[2] - ya) / (yb - ya)
                    course(a, a, b, b, ya, e[2], 0.0, c, vb, vt)
        y += EXPO


def trim(x0, x1, y0, y1, z0=0.0, z1=CASE_T, mat='trim', skip='z', grain=None):
    if grain is None:
        grain = 'x' if (x1 - x0) >= (y1 - y0) else 'y'
    box(mat, x0, x1, y0, y1, z0, z1, skip=skip, tile=1.0, grain=grain)


def drip_cap(x0, x1, y):
    """a drip cap over a head casing: a sloped flashing-and-moulding profile"""
    push(Ry(math.pi / 2) @ Ry(-math.pi / 2))
    sweep('trim', [(y, 0.0), (y, 0.055), (y + 0.012, 0.06), (y + 0.035, 0.03), (y + 0.04, 0.0)], x0, x1)
    pop()


def casing(h, depth, inner=True, z_in=None, inner_mat='trim'):
    """exterior casings (and drip cap, sill) around an opening on the wall plane; the jambs through the wall; the
    interior casing, stool and apron on the inner plane"""
    xa, xb, y0, y1 = h.xa, h.xb, h.y0, h.y1
    door = h.kind in ('door', 'pass', 'sdoor')
    yb = (y0 if door else y0 - 0.045)
    trim(xa - CASE, xa, yb, y1, skip='z')
    trim(xb, xb + CASE, yb, y1, skip='z')
    trim(xa - CASE - 0.01, xb + CASE + 0.01, y1, y1 + 0.13, skip='z')
    drip_cap(xa - CASE - 0.03, xb + CASE + 0.03, y1 + 0.13)
    if not door and h.kind != 'transom':
        # the sill: sloped, proud of the casings, with horns
        sweep('trim', [(y0 - 0.045, -depth * 0.3), (y0 - 0.045, 0.055), (y0 - 0.02, 0.06), (y0 + 0.005, 0.0), (y0 + 0.005, -depth * 0.3)], xa - CASE - 0.03, xb + CASE + 0.03)
        trim(xa - CASE + 0.01, xb + CASE - 0.01, y0 - 0.1, y0 - 0.045, z0=0, z1=0.02, skip='z')
    # jambs (reveals) through the wall
    zi = -depth
    face('trim', [(xa, y0, 0), (xa, y1, 0), (xa, y1, zi), (xa, y0, zi)], hint=(1, 0, 0))
    face('trim', [(xb, y0, 0), (xb, y0, zi), (xb, y1, zi), (xb, y1, 0)], hint=(-1, 0, 0))
    face('trim', [(xa, y1, 0), (xb, y1, 0), (xb, y1, zi), (xa, y1, zi)], hint=(0, -1, 0))
    if not door:
        face('trim', [(xa, y0, -depth * 0.3), (xb, y0, -depth * 0.3), (xb, y0, zi), (xa, y0, zi)], hint=(0, 1, 0))
    if inner and h.kind != 'transom':
        zc = zi
        im = inner_mat
        box(im, xa - 0.085, xa, (y0 if door else y0 - 0.0), y1 + 0.0, zc - 0.022, zc, skip='Z', grain='y')
        box(im, xb, xb + 0.085, (y0 if door else y0 - 0.0), y1 + 0.0, zc - 0.022, zc, skip='Z', grain='y')
        box(im, xa - 0.1, xb + 0.1, y1, y1 + 0.1, zc - 0.022, zc, skip='Z', grain='x')
        box(im, xa - 0.12, xb + 0.12, y1 + 0.1, y1 + 0.125, zc - 0.035, zc, skip='Z', grain='x')
        if not door:
            box(im, xa - 0.11, xb + 0.11, y0 - 0.025, y0, zc - 0.05, zc + 0.02, grain='x')   # stool
            box(im, xa - 0.085, xb + 0.085, y0 - 0.11, y0 - 0.025, zc - 0.02, zc, skip='Z', grain='x')  # apron
        else:
            pass


def sash_frame(xa, xb, ya, yb, z0, z1, muntins=1, rails=(0.05, 0.05), stile=0.05, mat='paint_green', glass_z=None):
    """one sash (or fixed frame): stiles, rails, vertical muntins, the pane(s)"""
    t0, t1 = rails  # bottom, top
    trim(xa, xa + stile, ya, yb, z0, z1, mat=mat, skip='', grain='y')
    trim(xb - stile, xb, ya, yb, z0, z1, mat=mat, skip='', grain='y')
    trim(xa + stile, xb - stile, ya, ya + t0, z0, z1, mat=mat, skip='', grain='x')
    trim(xa + stile, xb - stile, yb - t1, yb, z0, z1, mat=mat, skip='', grain='x')
    inner = (xa + stile, xb - stile)
    if muntins:
        w = (inner[1] - inner[0])
        for i in range(1, muntins + 1):
            x = inner[0] + w * i / (muntins + 1)
            trim(x - 0.011, x + 0.011, ya + t0, yb - t1, z0 + 0.004, z1 - 0.004, mat=mat, skip='', grain='y')
    gz = (z0 + z1) / 2 if glass_z is None else glass_z
    node_glass(inner[0], inner[1], ya + t0, yb - t1, gz)


def node_glass(xa, xb, ya, yb, z):
    """a pane: into house_glass, except a door's panes, which swing with their leaf"""
    keep = CUR[0]
    if keep not in ('house_door', 'house_storm'):
        node('house_glass')
    face('glass', [(xa, ya, z), (xb, ya, z), (xb, yb, z), (xa, yb, z)], hint=(0, 0, 1), uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    node(keep)


def double_hung(h, depth):
    """a double-hung 2-over-2 window in its opening: jamb liners, the upper sash outside, the lower inside"""
    xa, xb, y0, y1 = h.xa, h.xb, h.y0, h.y1
    mid = y0 + (y1 - y0) * 0.5
    open_up = h.k.get('raised', 0.0)
    # blind stops / jamb liners
    trim(xa, xa + 0.022, y0, y1, -0.05, -0.03, mat='trim', skip='', grain='y')
    trim(xb - 0.022, xb, y0, y1, -0.05, -0.03, mat='trim', skip='', grain='y')
    trim(xa, xb, y1 - 0.022, y1, -0.05, -0.03, mat='trim', skip='')
    sxa, sxb = xa + 0.012, xb - 0.012
    sash_frame(sxa, sxb, mid - 0.018, y1 - 0.01, -0.085, -0.05, muntins=1, rails=(0.035, 0.05))
    lo = open_up
    sash_frame(sxa, sxb, y0 + 0.005 + lo, mid + 0.018 + lo, -0.125, -0.09, muntins=1, rails=(0.075, 0.035))
    # the lower sash's parting bead and the inner stops
    trim(xa, xa + 0.018, y0, y1, -0.145, -0.128, mat='trim', skip='', grain='y')
    trim(xb - 0.018, xb, y0, y1, -0.145, -0.128, mat='trim', skip='', grain='y')
    # sash lock and lifts
    keep = CUR[0]
    push(Tm((xa + xb) / 2, mid + 0.02 + lo, -0.09))
    box('brass', -0.03, 0.03, 0.0, 0.012, -0.012, 0.0)
    pop()
    node(keep)


def display_window(h, depth):
    """the shop's display windows: a fixed sash in two big lights with a three-light transom over it"""
    xa, xb, y0, y1 = h.xa, h.xb, h.y0, h.y1
    tr = y1 - 0.34
    z0, z1 = -0.1, -0.055
    trim(xa, xb, tr - 0.02, tr + 0.03, z0 - 0.01, z1 + 0.01, mat='paint_green', skip='')
    sash_frame(xa, xb, y0, tr - 0.02, z0, z1, muntins=1, rails=(0.1, 0.03), stile=0.07)
    sash_frame(xa, xb, tr + 0.03, y1, z0, z1, muntins=2, rails=(0.03, 0.06), stile=0.07)


# ------------------------------------------------------------------------------------------------ the openings
FRONT = [
    Hole(0, 1.0, F, F + 2.15, 'door'),
    Hole(0, 1.0, F + 2.23, F + 2.5, 'transom'),
    Hole(-2.45, 1.9, F + 0.75, F + 2.35, 'display'),
    Hole(2.45, 1.9, F + 0.75, F + 2.35, 'display'),
    Hole(-2.45, 0.86, 4.9, 5.98, 'window', 'up', raised=0.12),
    Hole(2.45, 0.86, 4.9, 5.98, 'window', 'up'),
    Hole(0, 0.62, 7.2, 7.92, 'window', 'attic'),
]
BACK = [
    Hole(-2.2, 0.95, F, F + 2.1, 'pass', 'kitchen'),
    Hole(2.4, 0.86, 4.9, 5.98, 'window', 'up'),
    Hole(0, 0.62, 7.2, 7.92, 'window', 'attic'),
]
LEFT = [
    Hole(2.15, 0.9, F + 1.1, F + 2.15, 'window'),
    Hole(-4.5, 0.9, F + 1.1, F + 2.15, 'window'),
    Hole(2.6, 0.86, 4.9, 5.98, 'window', 'up'),
    Hole(-1.0, 0.86, 4.9, 5.98, 'window', 'up', raised=0.2),
    Hole(-4.0, 0.86, 4.9, 5.98, 'window', 'up'),
]
RIGHT = [
    Hole(-1.6, 0.9, F + 1.3, F + 2.15, 'window'),
    Hole(3.0, 0.9, F + 1.3, F + 2.15, 'window'),
    Hole(-2.6, 0.86, 4.9, 5.98, 'window', 'up'),
    Hole(1.0, 0.86, 4.9, 5.98, 'window', 'up'),
    Hole(4.0, 0.86, 4.9, 5.98, 'window', 'up'),
]
ELEFT = [Hole(-0.1, 0.9, F + 0.85, F + 2.0, 'window', 'kitchen')]
ERIGHT = [Hole(-0.9, SD_W, F, F + SD_H, 'sdoor', 'kitchen'), Hole(1.3, 0.8, F + 0.9, F + 2.0, 'window', 'kitchen')]
EBACK = [Hole(0.0, 0.9, F + 1.05, F + 2.0, 'window', 'kitchen')]


def openings(holes, depth):
    for h in holes:
        if h.kind in ('door', 'pass', 'sdoor'):
            casing(h, depth, inner=(h.kind != 'sdoor'))
            # threshold
            trim(h.xa, h.xb, F - 0.02, F + 0.005, -depth, 0.03, mat='deck' if h.kind != 'pass' else 'floor', skip='')
        elif h.kind == 'transom':
            casing(h, depth, inner=False)
            sash_frame(h.xa, h.xb, h.y0, h.y1, -0.08, -0.04, muntins=0, rails=(0.035, 0.035), stile=0.035)
            # the transom bar between door and transom
            trim(h.xa, h.xb, h.y0 - 0.08, h.y0, -depth, 0.0, mat='trim', skip='')
        elif h.kind == 'display':
            casing(h, depth)
            display_window(h, depth)
        else:
            casing(h, depth, inner=(h.room in ('shop', 'kitchen')))
            double_hung(h, depth)


# ------------------------------------------------------------------------------------------------ build: exterior
def wall_exterior(wall, length, holes, soffit, gable=None, extra=(), base=0.32, wt_cuts=()):
    """siding, corner boards, water table, frieze and openings on one wall. soffit: the underside of the boxed eave
    (plain walls); gable: (roof surface height at the wall line, half width) when the wall runs up into a gable"""
    push(frame(wall))
    hl = length / 2
    CB = 0.12
    if gable:
        rt, half = gable    # the roof's top at the wall line (|x| = half); it rises with TP toward the ridge

        def ys(x):          # the rake soffit's line on the wall
            return rt + (half - abs(x)) * TP - 0.3

        def xmax(y):
            return min(hl - CB, max(0.0, half - (y + 0.2 - (rt - 0.3)) / TP))

        def xmin(y):
            return -xmax(y)
        ytop = rt - 0.3 - 0.2 + half * TP
        ctop = rt - 0.3 - 0.2
    else:
        def xmin(y):
            return -hl + CB

        def xmax(y):
            return hl - CB
        ytop = soffit - 0.2
        ctop = soffit - 0.2
    siding(xmin, xmax, base + 0.2, ytop, holes, extra)
    # water table with its drip cap, corner boards, the frieze under the eave or along the rake
    for (a, b) in intervals_minus(-hl, hl, list(wt_cuts) + [(h.xa - CASE, h.xb + CASE) for h in holes if h.kind in ('door', 'pass', 'sdoor')]):
        trim(a, b, base, base + 0.2, skip='z')
        drip_cap(a - (0.01 if a <= -hl + 1e-6 else 0), b + (0.01 if b >= hl - 1e-6 else 0), base + 0.2)
    for s in (-1, 1):
        x0, x1 = (-hl - CASE_T, -hl + CB) if s < 0 else (hl - CB, hl + CASE_T)
        trim(x0, x1, base + 0.2, ctop, skip='z', grain='y')
    if not gable:
        trim(-hl - CASE_T, hl + CASE_T, soffit - 0.2, soffit, skip='z')
    else:
        for sg in (-1, 1):
            poly = [(0, ys(0)), (sg * (half + CASE_T), ys(half + CASE_T)), (sg * (half + CASE_T), ys(half + CASE_T) - 0.2), (0, ys(0) - 0.2)]
            slab('trim', poly if orient(poly) > 0 else poly[::-1], 0.0, CASE_T)
    openings(holes, T)
    pop()


def foundation(x0, x1, z0, z1, top=0.32, bottom=-0.35, skip=''):
    box('stone', x0 - 0.03, x1 + 0.03, bottom, top, z0 - 0.03, z1 + 0.03, skip='y' + skip, tile=2.0)


def roof_main():
    """the main roof: two slopes of standing-seam tin, ridge cap, boxed eaves, rakes, gutters"""
    L = (W / 2 + OH) / math.cos(PITCH)
    z0, z1 = -D / 2 - RK, D / 2 + RK
    for s in (1, -1):
        push(Tm(0, RIDGE, 0) @ Ry(0 if s > 0 else math.pi) @ Rz(-PITCH))
        za, zb = (z0, z1)
        # tin over the deck, panels down the slope
        face('roof', [(0, 0, za), (L, 0, za), (L, 0, zb), (0, 0, zb)], hint=(0, 1, 0),
             uv=[(za, 0), (za, -L), (zb, -L), (zb, 0)])
        face('trim', [(0, -0.05, za), (L, -0.05, za), (L, -0.05, zb), (0, -0.05, zb)], hint=(0, -1, 0), tile=1.8)
        # the edge of the tin and sheathing at the rakes and the eave
        face('galv', [(0, -0.05, za), (L, -0.05, za), (L, 0.0, za), (0, 0.0, za)], hint=(0, 0, -1))
        face('galv', [(0, -0.05, zb), (0, 0.0, zb), (L, 0.0, zb), (L, -0.05, zb)], hint=(0, 0, 1))
        face('galv', [(L, -0.05, za), (L, -0.05, zb), (L, 0.0, zb), (L, 0.0, za)], hint=(1, 0, 0))
        # standing seams
        z = za + 0.2
        while z < zb - 0.1:
            box('roof', 0.02, L, 0.0, 0.032, z - 0.009, z + 0.009, skip='y', uo=0, vo=z)
            z += 0.46
        pop()
    # ridge cap
    push(Ry(-math.pi / 2))   # local x along world +z
    hw = 0.16
    sweep('galv', [(RIDGE + 0.04, 0.0), (RIDGE + 0.04 - hw * TP, hw), (RIDGE + 0.02 - hw * TP, hw), (RIDGE + 0.02, 0.0),
                   (RIDGE + 0.02 - hw * TP, -hw), (RIDGE + 0.04 - hw * TP, -hw)], -D / 2 - RK - 0.02, D / 2 + RK + 0.02)
    pop()
    for s in (1, -1):
        xw = s * W / 2
        xe = s * (W / 2 + OH)
        ye = roof_top(W / 2 + OH)
        # fascia and the boxed soffit
        box('trim', min(xe, xe + s * 0.03), max(xe, xe + s * 0.03), ye - FASCIA, ye - 0.01, -D / 2 - RK, D / 2 + RK, grain='z')
        box('trim', min(xw, xe), max(xw, xe), ye - FASCIA - 0.02, ye - FASCIA, -D / 2 - RK + 0.02, D / 2 + RK - 0.02, skip='Y', grain='z')
        # gutter: half round on hangers, end caps; outlets at both ends
        gutter_z(xe + s * 0.075, ye - 0.12, -D / 2 - RK + 0.05, D / 2 + RK - 0.05, s)
    # rake boards (front and back gables) and their soffits
    for zs in (1, -1):
        zf = zs * (D / 2 + RK)
        for s in (1, -1):
            a = (0, RIDGE)
            b = (s * (W / 2 + OH), roof_top(W / 2 + OH))
            push(Tm(0, 0, zf) @ (Ry(0) if zs > 0 else Ry(math.pi)))
            sx = s if zs > 0 else -s
            ax, ay = 0.0, RIDGE
            bx, by = sx * (W / 2 + OH), roof_top(W / 2 + OH)
            dn = 0.22 / math.cos(PITCH)
            poly = [(ax, ay - 0.05), (bx, by - 0.05), (bx, by - 0.05 - dn), (ax, ay - 0.05 - dn)]
            slab('trim', poly if orient(poly) > 0 else poly[::-1], -0.03, 0.0)
            pop()
            # rake soffit: the underside of the overhang between the gable wall and the rake board
            zw = zs * D / 2
            P = [(0, RIDGE - 0.05 - 0.22 / math.cos(PITCH), zw), (s * (W / 2 + OH), roof_top(W / 2 + OH) - 0.27, zw),
                 (s * (W / 2 + OH), roof_top(W / 2 + OH) - 0.27, zf - zs * 0.03), (0, RIDGE - 0.05 - 0.22 / math.cos(PITCH), zf - zs * 0.03)]
            face('trim', P, hint=(0, -1, 0), tile=1.8)


def gutter_z(x, y, z0, z1, s, r=0.065):
    """a half-round gutter along z at (x, y) (top rim), open side up, with hangers"""
    push(Ry(-math.pi / 2))
    # local frame: x_l = world z, z_l = -world x  ->  profile (y, z_l)
    zl = -x
    n = 8
    prof = []
    for k in range(n + 1):
        a = math.pi * k / n
        prof.append((y - r * math.sin(a), zl + r * math.cos(a)))
    inner = [(py + 0.004 * math.sin(math.pi * k / n), zl + (pz - zl) * 0.94) for k, (py, pz) in enumerate(prof)]
    sweep('galv', prof + inner[::-1], z0, z1, caps=True, smooth=True)
    pop()
    # hangers every 0.75 m
    zz = z0 + 0.3
    while zz < z1 - 0.2:
        box('galv', min(x - s * r, x + s * r), max(x - s * r, x + s * r), y - 0.004, y + 0.002, zz - 0.012, zz + 0.012, skip='')
        zz += 0.75


def downspout(pts, w=0.075, d=0.055):
    """a rectangular downspout through points (straight runs with elbows)"""
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        dvec = b - a
        L = np.linalg.norm(dvec)
        if L < 1e-6:
            continue
        dirn = dvec / L
        yaw = math.atan2(dirn[0], dirn[2])
        pitch = math.asin(max(-1, min(1, dirn[1])))
        push(Tm(*a) @ Ry(yaw) @ Rx(-pitch))
        box('galv', -w / 2, w / 2, -d / 2, d / 2, -0.01, L + 0.01, skip='', grain='z')
        pop()


def splash(x, z, ry):
    push(Tm(x, 0.0, z) @ Ry(ry))
    box('concrete', -0.14, 0.14, -0.05, 0.05, 0.0, 0.55, tile=1.0)
    pop()


def roof_ell():
    L = (EHW + E_OH) / math.cos(PITCH)
    za, zb = EZ1 - E_RK, EZ0 - 0.0
    for s in (1, -1):
        push(Tm(ECX, E_RIDGE, 0) @ Ry(0 if s > 0 else math.pi) @ Rz(-PITCH))
        zza, zzb = (za, zb) if s > 0 else (-zb, -za)
        face('roof', [(0, 0, zza), (L, 0, zza), (L, 0, zzb), (0, 0, zzb)], hint=(0, 1, 0), uv=[(zza, 0), (zza, -L), (zzb, -L), (zzb, 0)])
        face('trim', [(0, -0.05, zza), (L, -0.05, zza), (L, -0.05, zzb), (0, -0.05, zzb)], hint=(0, -1, 0), tile=1.8)
        face('galv', [(L, -0.05, zza), (L, -0.05, zzb), (L, 0.0, zzb), (L, 0.0, zza)], hint=(1, 0, 0))
        zr = zza if s > 0 else zzb
        face('galv', [(0, -0.05, zr), (L, -0.05, zr), (L, 0.0, zr), (0, 0.0, zr)], hint=(0, 0, -1 if s > 0 else 1))
        z = zza + 0.18
        while z < zzb - 0.1:
            box('roof', 0.02, L, 0.0, 0.032, z - 0.009, z + 0.009, skip='y', uo=0, vo=z)
            z += 0.46
        pop()
    push(Ry(-math.pi / 2))
    hw = 0.15
    sweep('galv', [(E_RIDGE + 0.04, -ECX), (E_RIDGE + 0.04 - hw * TP, -ECX + hw), (E_RIDGE + 0.02 - hw * TP, -ECX + hw), (E_RIDGE + 0.02, -ECX),
                   (E_RIDGE + 0.02 - hw * TP, -ECX - hw), (E_RIDGE + 0.04 - hw * TP, -ECX - hw)], za - 0.02, zb)
    pop()
    # flashing where the ell roof meets the main back wall
    for s in (1, -1):
        a = (ECX, E_RIDGE + 0.03)
        b = (ECX + s * (EHW + E_OH), ell_top(EX1 + E_OH) + 0.03)
        push(Tm(0, 0, EZ0 + 0.005))
        poly = [(a[0], a[1]), (b[0], b[1]), (b[0], b[1] + 0.12), (a[0], a[1] + 0.12)]
        slab('galv', poly if orient(poly) > 0 else poly[::-1], 0.0, 0.03)
        pop()
    for s in (1, -1):
        xw = ECX + s * EHW
        xe = ECX + s * (EHW + E_OH)
        ye = ell_top(EX1 + E_OH)
        box('trim', min(xe, xe + s * 0.03), max(xe, xe + s * 0.03), ye - FASCIA, ye - 0.01, za, zb, grain='z')
        box('trim', min(xw, xe), max(xw, xe), ye - FASCIA - 0.02, ye - FASCIA, za + 0.02, zb, skip='Y', grain='z')
        gutter_z(xe + s * 0.075, ye - 0.11, za + 0.05, zb - 0.02, s)
    # back rake boards and soffits
    zf = za
    for s in (1, -1):
        push(Tm(0, 0, zf) @ Ry(math.pi))
        sx = -s
        ax, ay = -ECX, E_RIDGE
        bx, by = -ECX + sx * (EHW + E_OH), ell_top(EX1 + E_OH)
        dn = 0.2 / math.cos(PITCH)
        poly = [(ax, ay - 0.05), (bx, by - 0.05), (bx, by - 0.05 - dn), (ax, ay - 0.05 - dn)]
        slab('trim', poly if orient(poly) > 0 else poly[::-1], -0.03, 0.0)
        pop()
        P = [(ECX, E_RIDGE - 0.05 - 0.2 / math.cos(PITCH), EZ1), (ECX + s * (EHW + E_OH), ell_top(EX1 + E_OH) - 0.25, EZ1),
             (ECX + s * (EHW + E_OH), ell_top(EX1 + E_OH) - 0.25, zf + 0.03), (ECX, E_RIDGE - 0.05 - 0.2 / math.cos(PITCH), zf + 0.03)]
        face('trim', P, hint=(0, -1, 0), tile=1.8)


def chimney(x0, x1, z0, z1, y0, y1, flash=None):
    """a brick stack with a corbelled cap, a concrete crown and a clay flue"""
    box('brick', x0, x1, y0, y1 - 0.16, z0, z1, skip='y', tile=2.0)
    box('brick', x0 - 0.05, x1 + 0.05, y1 - 0.16, y1 - 0.05, z0 - 0.05, z1 + 0.05, tile=2.0)
    box('concrete', x0 - 0.07, x1 + 0.07, y1 - 0.05, y1, z0 - 0.07, z1 + 0.07)
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    box('brick', cx - 0.11, cx + 0.11, y1, y1 + 0.14, cz - 0.11, cz + 0.11, skip='Y', tile=0.5)
    box('iron', cx - 0.085, cx + 0.085, y1 + 0.135, y1 + 0.14, cz - 0.085, cz + 0.085, skip='y')
    if flash:
        fy0, fy1 = flash
        box('galv', x0 - 0.04, x1 + 0.04, fy0, fy1, z0 - 0.04, z1 + 0.04, skip='yY')


def build_exterior():
    node('house_shell')
    # ---- the main house
    foundation(-W / 2, W / 2, -D / 2, D / 2)
    wall_exterior('front', W, FRONT, None, gable=(EAVE + HEEL, W / 2))
    # the back wall: siding stops where the ell's roof sits against it (wall-local x on the back wall is -world x)
    extra = []
    y = 0.52
    e_edge = ell_top(EX1 + E_OH)
    while y < E_RIDGE + 0.3:
        reach = EHW + 0.01 if y + EXPO < E_EAVE - 0.3 else EHW + E_OH - max(0.0, y - e_edge) / TP
        if reach > 0:
            extra.append((-(ECX + reach), -(ECX - reach), y - 0.01, y + EXPO + 0.01))
        y += EXPO
    wall_exterior('back', W, BACK, None, gable=(EAVE + HEEL, W / 2), extra=extra, wt_cuts=[(-EX1, -EX0)])
    SOFF = roof_top(W / 2 + OH) - FASCIA - 0.02
    wall_exterior('left', D, LEFT, SOFF)
    wall_exterior('right', D, RIGHT, SOFF)
    roof_main()
    # the name board over the gallery roof: a framed panel the sign is painted on (store.ts lays sg_store in it)
    push(frame('front'))
    nb_w, nb_h, nb_y = 3.5, 3.5 * 1.15 / 5.6, 4.52
    box('paint_green', -nb_w / 2 - 0.02, nb_w / 2 + 0.02, nb_y - nb_h / 2 - 0.02, nb_y + nb_h / 2 + 0.02, 0.0, 0.045, skip='z')
    for (a, b, c, d) in ((-nb_w / 2 - 0.07, nb_w / 2 + 0.07, nb_y + nb_h / 2, nb_y + nb_h / 2 + 0.065),
                         (-nb_w / 2 - 0.07, nb_w / 2 + 0.07, nb_y - nb_h / 2 - 0.065, nb_y - nb_h / 2),
                         (-nb_w / 2 - 0.07, -nb_w / 2, nb_y - nb_h / 2, nb_y + nb_h / 2),
                         (nb_w / 2, nb_w / 2 + 0.07, nb_y - nb_h / 2, nb_y + nb_h / 2)):
        box('trim', a, b, c, d, 0.0, 0.075, skip='z')
    drip_cap(-nb_w / 2 - 0.09, nb_w / 2 + 0.09, nb_y + nb_h / 2 + 0.065)
    pop()
    # the main chimney: up through the left slope over the shop's stove
    cx0, cx1, cz0, cz1 = -1.18, -0.62, -3.68, -3.12
    yr = roof_top(cx0)
    chimney(cx0, cx1, cz0, cz1, roof_top(cx1) - 0.4, RIDGE + 0.75, flash=(roof_top(cx0) - 0.05, roof_top(cx0) + 0.1))
    # downspouts at the four corners of the main roof
    ye = roof_top(W / 2 + OH) - 0.12
    for s in (1, -1):
        xg = s * (W / 2 + OH + 0.075)
        xw = s * (W / 2 + 0.06)
        zb = -D / 2 + 0.12
        for zb in (-D / 2 + 0.12, D / 2 - 0.12):
            downspout([(xg, ye - 0.05, zb), (xg, ye - 0.3, zb), (xw, ye - 0.55, zb), (xw, 0.42, zb), (xw + s * 0.3, 0.1, zb)])
            splash(xw + s * 0.22, zb, s * math.pi / 2)
    # ---- the kitchen ell
    foundation(EX0, EX1, EZ1, EZ0, skip='Z')
    ESOFF = ell_top(EX1 + E_OH) - FASCIA - 0.02
    wall_exterior('eleft', EZ0 - EZ1, ELEFT, ESOFF)
    wall_exterior('eright', EZ0 - EZ1, ERIGHT, ESOFF)
    wall_exterior('eback', EX1 - EX0, EBACK, None, gable=(E_EAVE + 0.2, EHW))
    roof_ell()
    # the ell's chimney: an outside stack on its back gable
    chimney(2.62, 3.22, EZ1 - 0.44, EZ1 - 0.01, -0.3, E_RIDGE + 0.62)
    ye2 = ell_top(EX1 + E_OH) - 0.11
    for s in (1, -1):
        xg = ECX + s * (EHW + E_OH + 0.075)
        xw = ECX + s * (EHW + 0.06)
        zb = EZ1 + 0.12
        downspout([(xg, ye2 - 0.05, zb), (xg, ye2 - 0.25, zb), (xw, ye2 - 0.45, zb), (xw, 0.42, zb), (xw + s * 0.3, 0.1, zb)])
        splash(xw + s * 0.22, zb, s * math.pi / 2)
    # the side door's stoop: concrete landing, two steps, a pipe railing
    sx0, sx1, sz0, sz1 = EX1, EX1 + 1.15, SIDE_DOOR_Z - 0.75, SIDE_DOOR_Z + 0.75
    box('concrete', sx0, sx1, -0.3, DECK, sz0, sz1, skip='y', tile=1.5)
    for i, (ytop, xo) in enumerate(((DECK - 0.135, 0.0), (DECK - 0.27, 0.28))):
        box('concrete', sx1 + xo, sx1 + xo + 0.28, -0.3, ytop, sz0 + 0.15, sz1 - 0.15, skip='y', tile=1.5)
    for zz in (sz0 + 0.05,):
        tube('iron', [(sx0 + 0.1, DECK, zz), (sx0 + 0.1, DECK + 0.9, zz), (sx1 - 0.05, DECK + 0.9, zz), (sx1 + 0.5, DECK + 0.62, zz), (sx1 + 0.5, 0.0, zz)], 0.02, n=8)
        tube('iron', [(sx1 - 0.05, DECK + 0.9, zz), (sx1 - 0.05, DECK, zz)], 0.016, n=8)
    # the gallery
    gallery()


def gallery():
    """the front gallery: deck on joists, lattice skirt, turned posts, beam, scroll brackets, railings, a low tin roof,
    a beadboard ceiling and the steps"""
    x0, x1 = -W / 2 - 0.2, W / 2 + 0.2
    # deck boards across the depth (porch boards run out from the house)
    bw = 0.094
    x = x0
    while x < x1 - 0.01:
        w = min(bw - 0.006, x1 - x)
        dy = rnd.uniform(-0.002, 0.002)
        box('deck', x, x + w, DECK - 0.03 + dy, DECK + dy, PZ0 + 0.01, PZ1 + 0.03, skip='y', tile=1.5, grain='z')
        x += bw
    # rim joists, the lattice skirt between corner piers
    box('trim', x0 - 0.04, x1 + 0.04, DECK - 0.24, DECK - 0.03, PZ1 + 0.03, PZ1 + 0.06, grain='x')
    for xs in (x0 - 0.04, x1):
        box('trim', xs, xs + 0.04, DECK - 0.24, DECK - 0.03, PZ0, PZ1 + 0.06, grain='z')
    lattice_x(x0, x1, -0.2, DECK - 0.24, PZ1 + 0.01)
    for xs, sg in ((x0, -1), (x1, 1)):
        lattice_z(PZ0 + 0.02, PZ1, -0.2, DECK - 0.24, xs - sg * 0.01, sg)
    for xp in POSTS:
        box('stone', xp - 0.14, xp + 0.14, -0.2, DECK - 0.24, PZ1 - 0.24, PZ1 + 0.04, tile=2.0)
    # posts
    for xp in POSTS:
        push(Tm(xp, 0, POST_Z))
        box('trim', -0.07, 0.07, DECK, DECK + 0.95, -0.07, 0.07, skip='y', grain='y')
        box('trim', -0.08, 0.08, DECK, DECK + 0.12, -0.08, 0.08, skip='y', grain='y')
        push(Tm(0, DECK + 0.95, 0))
        h = BEAM0 - 0.35 - (DECK + 0.95)
        lathe('trim', [(0, 0), (0.06, 0.0), (0.062, 0.02), (0.048, 0.06), (0.05, 0.1), (0.042, 0.2), (0.046, h * 0.5), (0.04, h - 0.22),
                       (0.05, h - 0.12), (0.044, h - 0.06), (0.06, h - 0.02), (0.06, h), (0, h)], n=12, tile=1.0)
        pop()
        box('trim', -0.07, 0.07, BEAM0 - 0.35, BEAM0, -0.07, 0.07, skip='', grain='y')
        pop()
        # scroll brackets either side (not against the house)
        for s in (-1, 1):
            if (xp == POSTS[0] and s < 0) or (xp == POSTS[-1] and s > 0):
                continue
            push(Tm(xp + s * 0.07, BEAM0, POST_Z) @ (Ry(0) if s > 0 else Ry(math.pi)))
            pts = [(0, 0), (0.36, 0)]
            for k in range(1, 12):
                a = math.pi / 2 * k / 12
                pts.append((0.36 - 0.36 * math.sin(a), -0.36 + 0.36 * math.cos(a) - 0.0))
            pts.append((0, -0.36))
            slab('trim', clean_poly(pts), -0.022, 0.022)
            pop()
    # the beam
    box('trim', x0 - 0.06, x1 + 0.06, BEAM0, BEAM1, POST_Z - 0.08, POST_Z + 0.08, grain='x')
    box('trim', x0 - 0.06, x1 + 0.06, BEAM0 - 0.04, BEAM0, POST_Z + 0.06, POST_Z + 0.09, grain='x')
    # railings between posts, leaving the steps open
    rail_y0, rail_y1 = DECK + 0.1, DECK + 0.86
    spans = [(POSTS[0] + 0.07, POSTS[1] - 0.07, 'x', POST_Z), (POSTS[2] + 0.07, POSTS[3] - 0.07, 'x', POST_Z)]
    for (a, b, ax, c) in spans:
        railing(a, b, c, rail_y0, rail_y1, 'x')
    for xs in (POSTS[0], POSTS[-1]):
        railing(PZ0 + 0.1, POST_Z - 0.07, xs, rail_y0, rail_y1, 'z')
        # a half post against the house
        box('trim', xs - 0.06, xs + 0.06, DECK, BEAM0, PZ0, PZ0 + 0.06, grain='y')
    # the gallery roof: rafters on the beam and a ledger on the wall, beadboard ceiling, tin, fascia, gutter
    za, zb = PZ0, PR_EDGE
    ang = math.atan(PR_K)
    Lr = (zb - za) / math.cos(ang)
    xr0, xr1 = x0 - 0.15, x1 + 0.15
    push(Tm(0, porch_top(za), za) @ Rx(ang))
    # local: z down the slope (toward the road), y up from the tin
    face('roof', [(xr0, 0, 0), (xr0, 0, Lr), (xr1, 0, Lr), (xr1, 0, 0)], hint=(0, 1, 0), uv=[(xr0, 0), (xr0, -Lr), (xr1, -Lr), (xr1, 0)])
    xx = xr0 + 0.2
    while xx < xr1 - 0.1:
        box('roof', xx - 0.009, xx + 0.009, 0.0, 0.03, 0.0, Lr, skip='y', uo=xx, vo=0)
        xx += 0.46
    face('galv', [(xr0, -0.05, Lr), (xr0, 0, Lr), (xr1, 0, Lr), (xr1, -0.05, Lr)], hint=(0, 0, 1))
    for xs, h in ((xr0, -1), (xr1, 1)):
        face('galv', [(xs, -0.05, 0), (xs, 0, 0), (xs, 0, Lr), (xs, -0.05, Lr)], hint=(h, 0, 0))
    # rafters and the beadboard ceiling on their undersides
    xx = x0
    while xx <= x1 + 0.01:
        box('trim', xx - 0.025, xx + 0.025, -0.2, -0.05, 0.0, Lr - 0.05, grain='z')
        xx += 0.6
    face('ceiling', [(xr0, -0.2, 0), (xr1, -0.2, 0), (xr1, -0.2, Lr - 0.12), (xr0, -0.2, Lr - 0.12)], hint=(0, -1, 0), tile=1.8)
    pop()
    yb = porch_top(zb)
    # fascia board on the front edge, gutter, flashing against the wall
    box('trim', xr0, xr1, yb - 0.24, yb - 0.03, zb - 0.02, zb + 0.01, grain='x')
    box('galv', xr0, xr1, porch_top(za) - 0.02, porch_top(za) + 0.16, za, za + 0.015, skip='z')
    gutter_x(xr0 + 0.02, xr1 - 0.02, zb + 0.08, yb - 0.11)
    for xs in (xr0 + 0.1, xr1 - 0.1):
        downspout([(xs, yb - 0.16, zb + 0.08), (xs, yb - 0.4, zb + 0.08), (xs, 0.1, zb + 0.08), (xs, 0.06, zb + 0.4)])
        splash(xs, zb + 0.55, 0)
    # steps
    for i in range(2):
        y = DECK - 0.14 * (i + 1)
        z = PZ1 + 0.15 + i * 0.28
        for dz in (-0.074, 0.074):
            box('deck', -1.1, 1.1, y - 0.02, y + 0.02, z + dz + 0.01 - 0.071, z + dz + 0.01 + 0.071, skip='', tile=1.5, grain='x')
        box('trim', -1.1, 1.1, y - 0.15, y - 0.02, z + 0.12, z + 0.145, grain='x')
        for sx in (-1.02, 0, 1.02):
            box('trim', sx - 0.022, sx + 0.022, y - 0.14, y - 0.02, z - 0.13, z + 0.12, grain='z')
    box('concrete', -1.25, 1.25, -0.3, 0.02, PZ1 + 0.02, PZ1 + 0.95, skip='y', tile=1.5)


def clean_poly(pts):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-4:
            out.append(p)
    if math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-4:
        out.pop()
    return out


def gutter_x(x0, x1, z, y, r=0.06):
    n = 8
    prof = []
    for k in range(n + 1):
        a = math.pi * k / n
        prof.append((y - r * math.sin(a), z + r * math.cos(a)))
    inner = [(py + 0.004 * math.sin(math.pi * k / n), z + (pz - z) * 0.94) for k, (py, pz) in enumerate(prof)]
    sweep('galv', prof + inner[::-1], x0, x1, caps=True, smooth=True)


def railing(a, b, c, y0, y1, ax):
    """top rail, bottom rail and square balusters from a to b along `ax` at the cross position c"""
    if ax == 'x':
        box('trim', a, b, y1 - 0.045, y1, c - 0.045, c + 0.045, grain='x')
        box('trim', a, b, y1 - 0.065, y1 - 0.045, c - 0.03, c + 0.03, grain='x')
        box('trim', a, b, y0, y0 + 0.05, c - 0.03, c + 0.03, grain='x')
        n = int((b - a) / 0.11)
        for i in range(n):
            x = a + (b - a) * (i + 0.5) / n
            box('trim', x - 0.017, x + 0.017, y0 + 0.05, y1 - 0.065, c - 0.017, c + 0.017, skip='yY', grain='y')
    else:
        box('trim', c - 0.045, c + 0.045, y1 - 0.045, y1, a, b, grain='z')
        box('trim', c - 0.03, c + 0.03, y1 - 0.065, y1 - 0.045, a, b, grain='z')
        box('trim', c - 0.03, c + 0.03, y0, y0 + 0.05, a, b, grain='z')
        n = int((b - a) / 0.11)
        for i in range(n):
            z = a + (b - a) * (i + 0.5) / n
            box('trim', c - 0.017, c + 0.017, y0 + 0.05, y1 - 0.065, z - 0.017, z + 0.017, skip='yY', grain='y')


def lattice_x(x0, x1, y0, y1, z):
    """diagonal lattice under the deck front (two layers of slats crossing at 90 degrees)"""
    sp = 0.16
    for layer, (sgn, dz) in enumerate(((1, 0.0), (-1, 0.012))):
        k = -int((y1 - y0) / sp) - 2
        while True:
            # line x - sgn * y = c
            c = x0 + k * sp
            pts = []
            for yy in (y0, y1):
                xx = c + sgn * (yy - y0)
                if x0 <= xx <= x1:
                    pts.append((xx, yy))
            for xx in (x0, x1):
                yy = y0 + (xx - c) * sgn
                if y0 < yy < y1:
                    pts.append((xx, yy))
            if c > x1 + (y1 - y0):
                break
            k += 1
            if len(pts) < 2:
                continue
            (ax_, ay), (bx, by) = pts[0], pts[1]
            L = math.hypot(bx - ax_, by - ay)
            if L < 0.03:
                continue
            push(Tm((ax_ + bx) / 2, (ay + by) / 2, z + dz) @ Rz(math.atan2(by - ay, bx - ax_)))
            box('trim', -L / 2, L / 2, -0.018, 0.018, -0.006, 0.006, skip='', grain='x', tile=1.0)
            pop()


def lattice_z(z0, z1, y0, y1, x, sg):
    push(Tm(x, 0, 0) @ Ry(-math.pi / 2 * sg))
    # local x along world z (for sg=1: Ry(-pi/2): local x -> world +z? local x -> (cos, 0, -sin(-pi/2)) = (0,0,1))
    a, b = (z0, z1) if sg > 0 else (-z1, -z0)
    lattice_x(a, b, y0, y1, 0.0)
    pop()


# ------------------------------------------------------------------------------------------------ build: interiors
def wall_interior(wall, x0, x1, y0, y1, holes, depth, zones, z_plane=None):
    """the room side of a wall: zones [(ya, yb, material, tile)] between y0 and y1, cut around the openings"""
    push(frame(wall))
    zp = -depth if z_plane is None else z_plane
    hs = [(h.xa, h.xb, h.y0, h.y1) for h in holes]
    for (ya, yb, mat, tile) in zones:
        ya, yb = max(ya, y0), min(yb, y1)
        if yb <= ya:
            continue
        uo = rnd.random() * 2
        for (a, b, c, d) in rects_minus(x0, x1, ya, yb, hs):
            face(mat, [(a, c, zp), (a, d, zp), (b, d, zp), (b, c, zp)], hint=(0, 0, -1 if z_plane is None or z_plane <= 0 else 1),
                 uv=[(-a / tile + uo, c / tile), (-a / tile + uo, d / tile), (-b / tile + uo, d / tile), (-b / tile + uo, c / tile)])
    pop()


def wall_interior_out(wall, x0, x1, y0, y1, holes, zones):
    """the far side of a wall seen from the next room (the main back wall from the kitchen): on the outer plane"""
    push(frame(wall))
    hs = [(h.xa, h.xb, h.y0, h.y1) for h in holes]
    for (ya, yb, mat, tile) in zones:
        ya, yb = max(ya, y0), min(yb, y1)
        if yb <= ya:
            continue
        uo = rnd.random() * 2
        for (a, b, c, d) in rects_minus(x0, x1, ya, yb, hs):
            face(mat, [(a, c, 0.0), (b, c, 0.0), (b, d, 0.0), (a, d, 0.0)], hint=(0, 0, 1),
                 uv=[(a / tile + uo, c / tile), (b / tile + uo, c / tile), (b / tile + uo, d / tile), (a / tile + uo, d / tile)])
    pop()


def trims_room(wall, x0, x1, holes, depth, wain, ceil, mats, outer=False):
    """baseboard, chair rail and crown on one wall of a room"""
    push(frame(wall))
    zp = 0.0 if outer else -depth
    sg = 1 if outer else -1
    hs = [(h.xa - 0.09, h.xb + 0.09) for h in holes]
    doors = [(h.xa - 0.09, h.xb + 0.09) for h in holes if h.kind in ('door', 'pass', 'sdoor')]
    base_m, rail_m, crown_m = mats
    for (a, b) in intervals_minus(x0, x1, doors):
        box(base_m, a, b, F, F + 0.16, min(zp, zp + sg * 0.018), max(zp, zp + sg * 0.018), skip=('Z' if not outer else 'z'), grain='x')
        box(base_m, a, b, F + 0.16, F + 0.185, min(zp, zp + sg * 0.026), max(zp, zp + sg * 0.026), skip=('Z' if not outer else 'z'), grain='x')
    if wain:
        cuts = [(h.xa - 0.11, h.xb + 0.11) for h in holes if h.kind in ('door', 'pass', 'sdoor') or h.y0 - 0.12 < wain]
        for (a, b) in intervals_minus(x0, x1, cuts):
            box(rail_m, a, b, wain - 0.02, wain + 0.035, min(zp, zp + sg * 0.03), max(zp, zp + sg * 0.03), skip=('Z' if not outer else 'z'), grain='x')
    # crown: a cove moulding at the ceiling
    push(Ry(math.pi / 2) @ Ry(-math.pi / 2))
    if outer:
        prof = [(ceil, zp), (ceil, zp + 0.075), (ceil - 0.012, zp + 0.075), (ceil - 0.05, zp + 0.035), (ceil - 0.075, zp + 0.012), (ceil - 0.075, zp)]
    else:
        prof = [(ceil, zp), (ceil - 0.075, zp), (ceil - 0.075, zp - 0.012), (ceil - 0.05, zp - 0.035), (ceil - 0.012, zp - 0.075), (ceil, zp - 0.075)]
    sweep(crown_m, prof, x0, x1, caps=False)
    pop()
    pop()


SHOP_ZONES = [(F, F + 1.0, 'wainscot', 1.8), (F + 1.0, CEIL, 'wallpaper', 0.9354)]
KIT_ZONES = [(F, F + 0.92, 'wainscot_k', 1.8), (F + 0.92, E_CEIL, 'wallpaper_k', 0.932)]
UP_ZONES = [(F2, UCEIL, 'room', 0.932)]


def build_interiors():
    node('house_int')
    # ---- the shop (the old front parlours)
    face('floor', [(-IX, F, -IZ), (-IX, F, IZ), (IX, F, IZ), (IX, F, -IZ)], hint=(0, 1, 0), tile=2.0)
    face('ceiling', [(-IX, CEIL, -IZ), (IX, CEIL, -IZ), (IX, CEIL, IZ), (-IX, CEIL, IZ)], hint=(0, -1, 0), tile=1.8)
    # the cased beam where the parlours' partition came out, and the stovepipe's ceiling plate
    box('ceiling', -IX, IX, CEIL - 0.2, CEIL, -1.1, -0.9, skip='Y', tile=1.8, grain='x')
    box('galv', -1.12, -0.68, CEIL - 0.006, CEIL, -3.62, -3.18, skip='Y')
    for wall, holes, hl in (('front', FRONT, W / 2 - T), ('back', BACK, W / 2 - T), ('left', LEFT, D / 2 - T), ('right', RIGHT, D / 2 - T)):
        hs = [h for h in holes if h.room in ('shop', 'kitchen') and h.y0 < CEIL]
        wall_interior(wall, -hl, hl, F, CEIL, hs, T, SHOP_ZONES)
        trims_room(wall, -hl, hl, [h for h in hs if h.kind != 'transom'], T, F + 1.0, CEIL, ('trim', 'trim', 'trim'))
    # ---- the kitchen (the ell)
    kx0, kx1, kz0, kz1 = EX0 + T, EX1 - T, EZ1 + T, EZ0
    face('lino', [(kx0, F, kz0), (kx0, F, kz1), (kx1, F, kz1), (kx1, F, kz0)], hint=(0, 1, 0), tile=2.0)
    face('plaster', [(kx0, E_CEIL, kz0), (kx1, E_CEIL, kz0), (kx1, E_CEIL, kz1), (kx0, E_CEIL, kz1)], hint=(0, -1, 0), tile=2.0)
    # the main back wall seen from the kitchen (back frame: local x = -world x)
    wall_interior_out('back', -kx1, -kx0, F, E_CEIL, [BACK[0]], KIT_ZONES)
    trims_room('back', -kx1, -kx0, [BACK[0]], T, F + 0.92, E_CEIL, ('cabinet', 'cabinet', 'cabinet'), outer=True)
    for wall, holes, (a, b) in (('eleft', ELEFT, (kz0 - (EZ0 + EZ1) / 2, kz1 - (EZ0 + EZ1) / 2)),
                                ('eright', ERIGHT, (-(kz1 - (EZ0 + EZ1) / 2), -(kz0 - (EZ0 + EZ1) / 2))),
                                ('eback', EBACK, (-(kx1 - ECX), -(kx0 - ECX)))):
        wall_interior(wall, a, b, F, E_CEIL, holes, T, KIT_ZONES)
        trims_room(wall, a, b, holes, T, F + 0.92, E_CEIL, ('cabinet', 'cabinet', 'cabinet'))
    # the kitchen's own pass-door jambs on the kitchen side are the back wall's (casing() made them)
    kitchen_cabinets(kx0, kx1, kz0)
    side_door_inside()
    coats()


def kitchen_cabinets(kx0, kx1, kz0):
    """painted base cabinets with a red arborite top and an enamel sink under the back window, wall cabinets beside it"""
    c0, c1 = 0.22, 2.92
    dep = 0.6
    zb, zf = kz0, kz0 + dep
    top = F + 0.9
    box('cabinet', c0, c1, F + 0.1, top - 0.04, zb, zf - 0.02, skip='z', tile=1.2, grain='y')
    box('rubber', c0 + 0.02, c1 - 0.02, F, F + 0.1, zb, zf - 0.08, skip='zy')
    # doors and drawers: proud panels with gaps and knobs
    n = 4
    for i in range(n):
        a = c0 + (c1 - c0) * i / n + 0.01
        b = c0 + (c1 - c0) * (i + 1) / n - 0.01
        box('cabinet', a, b, F + 0.12, top - 0.22, zf - 0.02, zf, skip='z', tile=1.2, grain='y')
        box('cabinet', a, b, top - 0.2, top - 0.06, zf - 0.02, zf, skip='z', tile=1.2, grain='x')
        for (yy, xx) in ((top - 0.13, (a + b) / 2), (top - 0.3, b - 0.05 if i % 2 == 0 else a + 0.05)):
            push(Tm(xx, yy, zf) @ Rx(math.pi / 2))
            lathe('chrome', [(0, 0), (0.012, 0), (0.008, 0.012), (0.014, 0.022), (0.012, 0.028), (0, 0.028)], n=10)
            pop()
    # the top with its chrome edge, the sink cut-out around a deep enamel bowl
    sx0, sx1, sz0, sz1 = 1.4 - 0.33, 1.4 + 0.33, zb + 0.1, zb + 0.5
    for (a, b, c, d) in rects_minus(c0 - 0.02, c1 + 0.02, zb, zf + 0.03, [(sx0, sx1, sz0, sz1)]):
        box('counter', a, b, top - 0.035, top, c, d, skip='y', tile=1.0)
    box('chrome', c0 - 0.025, c1 + 0.025, top - 0.04, top + 0.002, zf + 0.03, zf + 0.036, skip='z')
    # the bowl (an open box of enamel), the drainboard ribs, the faucet
    by = top - 0.2
    face('enamel', [(sx0, by, sz0), (sx1, by, sz0), (sx1, by, sz1), (sx0, by, sz1)], hint=(0, 1, 0))
    face('enamel', [(sx0, by, sz0), (sx0, top, sz0), (sx1, top, sz0), (sx1, by, sz0)], hint=(0, 0, 1))
    face('enamel', [(sx0, by, sz1), (sx1, by, sz1), (sx1, top, sz1), (sx0, top, sz1)], hint=(0, 0, -1))
    face('enamel', [(sx0, by, sz0), (sx0, by, sz1), (sx0, top, sz1), (sx0, top, sz0)], hint=(1, 0, 0))
    face('enamel', [(sx1, by, sz0), (sx1, top, sz0), (sx1, top, sz1), (sx1, by, sz1)], hint=(-1, 0, 0))
    box('chrome', 1.38, 1.42, by - 0.001, by + 0.002, (sz0 + sz1) / 2 - 0.02, (sz0 + sz1) / 2 + 0.02, skip='y')
    push(Tm(1.4, top, zb + 0.05))
    lathe('chrome', [(0, 0), (0.03, 0), (0.03, 0.02), (0.015, 0.03), (0.014, 0.2), (0, 0.2)], n=10)
    pop()
    tube('chrome', [(1.4, top + 0.19, zb + 0.05), (1.4, top + 0.25, zb + 0.1), (1.4, top + 0.24, zb + 0.22), (1.4, top + 0.18, zb + 0.26)], 0.011, n=8)
    for s in (-1, 1):
        push(Tm(1.4 + s * 0.11, top, zb + 0.05))
        lathe('chrome', [(0, 0), (0.022, 0), (0.02, 0.03), (0.012, 0.05), (0.03, 0.06), (0.028, 0.075), (0, 0.08)], n=8)
        pop()
    # the backsplash: a tiled strip (the counter's arborite run up the wall)
    for (a, b) in ((c0 - 0.02, 0.92), (1.88, c1 + 0.02)):
        box('counter', a, b, top, top + 0.1, zb, zb + 0.012, skip='z', tile=1.0)
    # wall cabinets either side of the window
    wy0, wy1, wd = F + 1.42, F + 2.18, 0.32
    for (a, b) in ((c0, 0.85), (1.95, c1)):
        box('cabinet', a, b, wy0, wy1, zb, zb + wd - 0.02, skip='z', tile=1.2, grain='y')
        mid = (a + b) / 2
        for (p, q) in ((a + 0.01, mid - 0.005), (mid + 0.005, b - 0.01)):
            box('cabinet', p, q, wy0 + 0.02, wy1 - 0.02, zb + wd - 0.02, zb + wd, skip='z', tile=1.2, grain='y')
        for xx in (mid - 0.04, mid + 0.04):
            push(Tm(xx, wy0 + 0.1, zb + wd) @ Rx(math.pi / 2))
            lathe('chrome', [(0, 0), (0.011, 0), (0.007, 0.01), (0.012, 0.02), (0, 0.024)], n=8)
            pop()
    # the café curtains on a rod across the lower half of the back window, gingham
    wx0, wx1 = 1.4 - 0.45, 1.4 + 0.45
    wyc = F + 1.05 + (2.0 - 1.05) * 0.5
    tube('brass', [(wx0 - 0.06, wyc, kz0 - 0.05), (wx1 + 0.06, wyc, kz0 - 0.05)], 0.007, n=6)
    for (a, b) in ((wx0 - 0.04, 1.4 - 0.02), (1.4 + 0.02, wx1 + 0.04)):
        curtain_panel(a, b, F + 1.04, wyc - 0.01, kz0 - 0.05, 'gingham', folds=7, depth=0.018, axis_z=False)
    # a valance over the top
    curtain_panel(wx0 - 0.06, wx1 + 0.06, F + 1.82, F + 2.02, kz0 - 0.05, 'gingham', folds=10, depth=0.02, axis_z=False)
    # gingham curtains on the side windows too
    for (zc, xw, wdt, y0, y1) in ((-8.0, kx0, 0.9, F + 0.85, F + 2.0),):
        pass


def coats():
    """a Shaker peg rail on the kitchen's right wall between the side door and the window, two coats on it (a red
    plaid mackinaw and an olive work coat), a toque on the third peg"""
    zc = -8.15
    push(Tm(EX1 - T, F + 1.62, zc) @ Ry(-math.pi / 2))
    # local: x along the wall (world -z ... +z flipped), +z into the kitchen (world -x)
    box('butcher', -0.42, 0.42, -0.045, 0.045, 0.0, 0.022, skip='z', grain='x')
    pegs = [-0.3, -0.1, 0.1, 0.3]
    for px in pegs:
        push(Tm(px, 0.0, 0.022) @ Rx(math.pi / 2 - 0.12))
        lathe('butcher', [(0, 0), (0.012, 0), (0.011, 0.04), (0.016, 0.07), (0.018, 0.085), (0.012, 0.095), (0, 0.097)], n=10)
        pop()
    for (px, mat, L, wid) in ((-0.3, 'plaid', 0.78, 0.46), (0.1, 'parka', 0.92, 0.5)):
        push(Tm(px, -0.02, 0.055))
        coat(mat, L, wid)
        pop()
    # a toque on the last peg
    push(Tm(0.3, -0.05, 0.08) @ Rx(-0.3))
    lathe('plaid', [(0, -0.1), (0.075, -0.1), (0.085, -0.05), (0.08, 0.0), (0.06, 0.05), (0.03, 0.075), (0, 0.08)], n=14)
    pop()
    pop()


def coat(mat, L, wid):
    """a coat hanging by its loop from a peg, its back against the wall: a loft of fabric sections and two sleeves"""
    rows = 9
    n = 10
    rings = []
    for i in range(rows + 1):
        t = i / rows
        y = -0.02 - L * t
        w = (0.1 + (wid - 0.1) * min(1.0, t / 0.16)) * (1.0 + 0.06 * t)
        d = 0.05 + 0.09 * math.sin(min(1.0, t / 0.35) * math.pi / 2) - 0.03 * t
        ring = []
        for k in range(n + 1):
            u = k / n
            a = math.pi * u
            x = -math.cos(a) * w / 2
            z = math.sin(a) * d + 0.012 * math.sin(u * 9 + i * 0.7) * t + 0.01
            ring.append((x + 0.01 * math.sin(t * 5.0) * t, y + (0.03 * (1 - math.sin(a)) * t if t > 0.8 else 0), z))
        rings.append(ring)
    for i in range(rows):
        for k in range(n):
            P = [rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]]
            uv = [(k / n * wid * 1.6, -i / rows * L * 1.6), ((k + 1) / n * wid * 1.6, -i / rows * L * 1.6),
                  ((k + 1) / n * wid * 1.6, -(i + 1) / rows * L * 1.6), (k / n * wid * 1.6, -(i + 1) / rows * L * 1.6)]
            face(mat, P, hint=(0, 0, 1), uv=uv, smooth=True)
    # the hem: closed back to the wall
    last = rings[-1]
    face(mat, [(p[0], p[1], p[2]) for p in last] + [(last[-1][0], last[-1][1], 0.0), (last[0][0], last[0][1], 0.0)], hint=(0, -1, 0))
    # the front opening: a placket line down the middle
    tube(mat, [(0.0, -0.12, rings[1][n // 2][2] + 0.004), (0.0, -L * 0.98, 0.075)], 0.008, n=5)
    # sleeves hanging at the sides, slightly forward
    for s in (-1, 1):
        tube(mat, [(s * wid * 0.44, -0.14, 0.07), (s * wid * 0.5, -0.4, 0.09), (s * wid * 0.48, -0.66, 0.1)], 0.055, n=8)
    # collar
    tube(mat, [(-0.09, -0.06, 0.04), (0.0, -0.04, 0.075), (0.09, -0.06, 0.04)], 0.025, n=6)


def curtain_panel(a, b, y0, y1, z, mat, folds=8, depth=0.03, axis_z=False, sgn=1):
    """a gathered fabric panel hanging from (a..b) at y1 down to y0 on the plane z (or x when axis_z)"""
    n = folds * 4
    pts = []
    for i in range(n + 1):
        t = i / n
        off = depth * math.sin(t * folds * 2 * math.pi)
        pts.append((a + (b - a) * t, off))
    for i in range(n):
        (pa, oa), (pb, ob) = pts[i], pts[i + 1]
        if axis_z:
            P = [(z + sgn * oa, y0, pa), (z + sgn * ob, y0, pb), (z + sgn * ob, y1, pb), (z + sgn * oa, y1, pa)]
            uv = [(pa / 0.6, y0 / 0.6), (pb / 0.6, y0 / 0.6), (pb / 0.6, y1 / 0.6), (pa / 0.6, y1 / 0.6)]
            face(mat, P, uv=uv, smooth=True)
            face(mat, P[::-1], uv=uv[::-1], smooth=True)
        else:
            P = [(pa, y0, z + oa), (pb, y0, z + ob), (pb, y1, z + ob), (pa, y1, z + oa)]
            uv = [(pa / 0.6, y0 / 0.6), (pb / 0.6, y0 / 0.6), (pb / 0.6, y1 / 0.6), (pa / 0.6, y1 / 0.6)]
            face(mat, P, uv=uv, smooth=True)
            face(mat, P[::-1], uv=uv[::-1], smooth=True)


def side_door_inside():
    """the kitchen's own door (stood open into the room) and its inside casing"""
    h = ERIGHT[0]
    zc = (EZ0 + EZ1) / 2
    # wall-local x -> world z = zc - x (eright frame)
    za, zb = zc - h.xb, zc - h.xa
    xi = EX1 - T
    # inside casing
    for (p, q) in ((za - 0.085, za), (zb, zb + 0.085)):
        box('cabinet', xi - 0.022, xi, F, F + SD_H, p, q, skip='X', grain='y')
    box('cabinet', xi - 0.022, xi, F + SD_H, F + SD_H + 0.1, za - 0.1, zb + 0.1, skip='X', grain='z')
    # the door leaf, hinged on the front jamb, swung right round against the wall toward the corner
    push(Tm(xi - 0.06, F + 0.01, zb + 0.02) @ Ry(-math.pi / 2 + 0.1))
    door_leaf(SD_W - 0.06, SD_H - 0.03, 'door_red', glass_upper=True, lites=(2, 2))
    pop()


def door_leaf(w, h, mat, glass_upper=True, lites=(1, 1), knob_side=1):
    """a frame-and-panel door in the current frame: leaf along +x from 0 to w, y from 0 to h, centred on z = 0"""
    t = 0.045
    st, tr, lr, br = 0.12, 0.12, 0.2, 0.22
    trim(0, st, 0, h, -t / 2, t / 2, mat=mat, skip='', grain='y')
    trim(w - st, w, 0, h, -t / 2, t / 2, mat=mat, skip='', grain='y')
    trim(st, w - st, h - tr, h, -t / 2, t / 2, mat=mat, skip='', grain='x')
    ly = 0.95
    trim(st, w - st, ly - lr / 2, ly + lr / 2, -t / 2, t / 2, mat=mat, skip='', grain='x')
    trim(st, w - st, 0, br, -t / 2, t / 2, mat=mat, skip='', grain='x')
    # two raised panels below the lock rail
    pm = (w - 2 * st)
    for i in range(2):
        a = st + pm * i / 2 + (0.0 if i == 0 else 0.04)
        b = st + pm * (i + 1) / 2 - (0.04 if i == 0 else 0.0)
        if i == 0:
            trim(b, b + 0.04, br, ly - lr / 2, -t / 2, t / 2, mat=mat, skip='', grain='y')
        trim(a, b, br, ly - lr / 2, -t / 2 + 0.012, t / 2 - 0.012, mat=mat, skip='', grain='y')
        trim(a + 0.05, b - 0.05, br + 0.05, ly - lr / 2 - 0.05, -t / 2 + 0.006, t / 2 - 0.006, mat=mat, skip='', grain='y')
    # the glass upper with its muntins
    ga, gb, gy0, gy1 = st, w - st, ly + lr / 2, h - tr
    if glass_upper:
        nx, ny = lites
        for i in range(1, nx):
            x = ga + (gb - ga) * i / nx
            trim(x - 0.012, x + 0.012, gy0, gy1, -0.012, 0.012, mat=mat, skip='', grain='y')
        for j in range(1, ny):
            y = gy0 + (gy1 - gy0) * j / ny
            trim(ga, gb, y - 0.012, y + 0.012, -0.012, 0.012, mat=mat, skip='', grain='x')
        node_glass(ga, gb, gy0, gy1, 0.0)
    else:
        trim(ga, gb, gy0, gy1, -t / 2 + 0.012, t / 2 - 0.012, mat=mat, skip='', grain='y')
    # knobs both sides and the lock's rose
    kx = w - 0.065 if knob_side > 0 else 0.065
    for s in (1, -1):
        push(Tm(kx, ly, s * t / 2) @ Rx(s * math.pi / 2))
        lathe('brass', [(0, 0), (0.028, 0), (0.028, 0.006), (0.009, 0.01), (0.009, 0.045), (0.026, 0.055), (0.03, 0.07), (0.02, 0.085), (0, 0.088)], n=12)
        pop()


# ------------------------------------------------------------------------------------------------ build: upstairs
def build_upstairs():
    node('house_up')
    x0, x1, z0, z1 = -IX, IX, -IZ, IZ
    face('floor', [(x0, F2, z0), (x0, F2, z1), (x1, F2, z1), (x1, F2, z0)], hint=(0, 1, 0), tile=2.0)
    face('plaster', [(x0, UCEIL, z0), (x1, UCEIL, z0), (x1, UCEIL, z1), (x0, UCEIL, z1)], hint=(0, -1, 0), tile=2.0)
    for wall, holes, hl in (('front', FRONT, W / 2 - T), ('back', BACK, W / 2 - T), ('left', LEFT, D / 2 - T), ('right', RIGHT, D / 2 - T)):
        hs = [h for h in holes if h.room == 'up']
        wall_interior(wall, -hl, hl, F2, UCEIL, hs, T, UP_ZONES)
        push(frame(wall))
        for h in hs:
            # interior casings
            zc = -T
            box('trim', h.xa - 0.08, h.xa, h.y0 - 0.05, h.y1 + 0.08, zc - 0.02, zc, skip='Z', grain='y')
            box('trim', h.xb, h.xb + 0.08, h.y0 - 0.05, h.y1 + 0.08, zc - 0.02, zc, skip='Z', grain='y')
            box('trim', h.xa - 0.08, h.xb + 0.08, h.y1, h.y1 + 0.1, zc - 0.02, zc, skip='Z', grain='x')
            box('trim', h.xa - 0.1, h.xb + 0.1, h.y0 - 0.03, h.y0, zc - 0.05, zc + 0.02, grain='x')
            # a roller blind part way down and sheer curtains drawn to the sides
            drop = h.y1 - (h.y1 - h.y0) * (0.25 + 0.4 * rnd.random())
            box('blind', h.xa - 0.02, h.xb + 0.02, drop, h.y1 + 0.02, zc - 0.07, zc - 0.062, skip='', grain='x')
            box('trim', h.xa - 0.02, h.xb + 0.02, drop - 0.02, drop, zc - 0.075, zc - 0.058, skip='', grain='x')
            tube('brass', [(h.xa - 0.2, h.y1 + 0.16, zc - 0.1), (h.xb + 0.2, h.y1 + 0.16, zc - 0.1)], 0.008, n=6)
            node('house_up')
            for (a, b) in ((h.xa - 0.18, h.xa + 0.12), (h.xb - 0.12, h.xb + 0.18)):
                curtain_panel(a, b, h.y0 - 0.25, h.y1 + 0.15, zc - 0.1, 'curtain', folds=4, depth=0.025)
        pop()
    # a partition across the upstairs (two rooms at the front, the hall and rooms behind) with a door opening
    pz = 0.6
    for s in (1, -1):
        zz = pz + s * 0.06
        hs = [(-0.45, 0.35, F2, F2 + 2.05)]
        for (a, b, c, d) in rects_minus(x0, x1, F2, UCEIL, hs):
            face('room', [(a, c, zz), (b, c, zz), (b, d, zz), (a, d, zz)], hint=(0, 0, s), tile=0.932)
    box('trim', -0.45, 0.35, F2 + 2.05, F2 + 2.12, pz - 0.07, pz + 0.07, grain='x')
    # a dark attic behind the gable windows
    node('house_shell')
    for zs in (1, -1):
        zz = zs * (IZ - 0.3)
        face('attic', [(-1.2, 6.9, zz), (1.2, 6.9, zz), (1.2, 8.3, zz), (-1.2, 8.3, zz)], hint=(0, 0, zs), tile=1.0)


# ------------------------------------------------------------------------------------------------ build: doors, mailbox
def build_doors():
    # the shop door: origin at the hinge (store.ts's pivot), leaf along +x, glazed upper half, two panels below
    node('house_door')
    STACK.append(np.eye(4))
    door_leaf(0.92, 2.1, 'paint_green', glass_upper=True, lites=(1, 1))
    # push plate inside, the bell's strike plate
    box('brass', 0.92 - 0.12, 0.92 - 0.05, 1.0, 1.28, -0.0245, -0.0225, skip='Z')
    STACK.pop()
    # the storm door: aluminium full-view door, hinge at the back jamb, leaf along +z
    node('house_storm')
    STACK.append(np.eye(4))
    w, h, t = SD_W - 0.02, SD_H - 0.02, 0.03
    push(Ry(-math.pi / 2))   # local +x -> world +z
    trim(0, 0.055, 0, h, -t / 2, t / 2, mat='alu', skip='', grain='y')
    trim(w - 0.055, w, 0, h, -t / 2, t / 2, mat='alu', skip='', grain='y')
    trim(0.055, w - 0.055, h - 0.06, h, -t / 2, t / 2, mat='alu', skip='', grain='x')
    trim(0.055, w - 0.055, 0, 0.14, -t / 2, t / 2, mat='alu', skip='', grain='x')
    trim(0.055, w - 0.055, 0.92, 1.0, -t / 2, t / 2, mat='alu', skip='', grain='x')
    node_glass(0.055, w - 0.055, 1.0, h - 0.06, 0.0)
    node_glass(0.055, w - 0.055, 0.14, 0.92, 0.0)
    node('house_storm')
    # the handle (outside), the pneumatic closer (inside)
    push(Tm(w - 0.07, 0.98, -t / 2))
    box('chrome', -0.012, 0.012, -0.09, 0.09, -0.05, 0.0, skip='')
    pop()
    tube('chrome', [(0.25, h - 0.1, t / 2 + 0.03), (0.6, h - 0.1, t / 2 + 0.03)], 0.016, n=8)
    pop()
    STACK.pop()
    # the rural mailbox on its post: origin at the post's foot, the door toward +z (the road)
    node('house_mailbox')
    STACK.append(np.eye(4))
    box('deck', -0.045, 0.045, -0.5, 1.02, -0.045, 0.045, tile=1.5, grain='y')
    box('deck', -0.12, 0.12, 1.02, 1.06, -0.3, 0.3, tile=1.5, grain='z')
    push(Tm(0, 1.06, 0) @ Ry(math.pi / 2))
    # the box: a flat-bottomed tunnel, galvanised steel painted black, sweep along local x (world z)
    prof = [(0.0, -0.085), (0.0, 0.085), (0.12, 0.085)]
    for k in range(1, 8):
        a = math.pi * k / 8
        prof.append((0.12 + 0.085 * math.sin(a), 0.085 * math.cos(a)))
    prof += [(0.12, -0.085)]
    sweep('iron', prof, -0.25, 0.25, caps=True, smooth=False)
    pop()
    # the flag on the side
    push(Tm(0.09, 1.12, -0.05))
    box('door_red', 0.0, 0.008, 0.0, 0.2, -0.015, 0.015, skip='')
    box('door_red', 0.0, 0.008, 0.13, 0.22, 0.015, 0.13, skip='')
    pop()
    STACK.pop()


# ------------------------------------------------------------------------------------------------ Blender
def mat_for(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    m.use_backface_culling = False
    if name == 'glass':
        p.inputs['Base Color'].default_value = (0.55, 0.62, 0.6, 1)
        p.inputs['Roughness'].default_value = 0.05
        p.inputs['Alpha'].default_value = 0.3
        m.blend_method = 'BLEND'
        return m
    if name == 'attic':
        p.inputs['Base Color'].default_value = (0.02, 0.018, 0.016, 1)
        p.inputs['Roughness'].default_value = 1.0
        return m
    d, n, a = (os.path.join(TEX, f'{name}_{k}.jpg') for k in ('diff', 'nor', 'arm'))
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(d)
    nt.links.new(tx.outputs[0], p.inputs['Base Color'])
    if os.path.exists(a):
        ta = nt.nodes.new('ShaderNodeTexImage')
        ta.image = bpy.data.images.load(a)
        ta.image.colorspace_settings.name = 'Non-Color'
        sp = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(ta.outputs[0], sp.inputs[0])
        nt.links.new(sp.outputs[1], p.inputs['Roughness'])
        nt.links.new(sp.outputs[2], p.inputs['Metallic'])
    if os.path.exists(n):
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = bpy.data.images.load(n)
        tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = 0.8
        nt.links.new(tn.outputs[0], nm.inputs['Color'])
        nt.links.new(nm.outputs[0], p.inputs['Normal'])
    return m


def to_blender(name):
    pt = PARTS[name]
    V = [(x, -z, y) for (x, y, z) in pt.V]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], pt.F)
    me.update(calc_edges=True)
    names = sorted(set(pt.M))
    for nm in names:
        me.materials.append(mat_for(nm))
    idx = {nm: i for i, nm in enumerate(names)}
    uvl = me.uv_layers.new(name='UVMap')
    for pi, poly in enumerate(me.polygons):
        poly.material_index = idx[pt.M[pi]]
        poly.use_smooth = pt.S[pi]
        for k, li in enumerate(poly.loop_indices):
            uvl.data[li].uv = pt.UV[pi][k]
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    # weld coincident vertices within a part (keeps smooth groups smooth), leave the hard edges hard
    import bmesh as bm_
    b = bm_.new()
    b.from_mesh(me)
    bm_.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    b.to_mesh(me)
    b.free()
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_exterior()
    build_interiors()
    build_upstairs()
    build_doors()
    obs = []
    for name in PARTS:
        if PARTS[name].F:
            obs.append(to_blender(name))
            print(name, len(PARTS[name].F), 'faces')
    tot = sum(len(o.data.polygons) for o in obs)
    print('total faces', tot)
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_texcoords=True, export_normals=True, export_materials='EXPORT', export_image_format='AUTO',
                              export_extras=False, export_animations=False, export_cameras=False, export_lights=False)
    print('wrote', OUT, os.path.getsize(OUT) // 1024, 'KB')
    if 'preview' in ARGS:
        preview(obs)


def preview(obs):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('HSAMPLES', '12'))
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = 960, 640
    sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.7, 1)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    ld = bpy.data.lights.new('sun', 'SUN')
    ld.energy = 3.5
    lo = bpy.data.objects.new('sun', ld)
    sc.collection.objects.link(lo)
    lo.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    gm = bpy.data.meshes.new('ground')
    gm.from_pydata([(-40, -40, -0.02), (40, -40, -0.02), (40, 40, -0.02), (-40, 40, -0.02)], [], [[0, 1, 2, 3]])
    g = bpy.data.objects.new('ground', gm)
    sc.collection.objects.link(g)
    gmat = bpy.data.materials.new('gmat')
    gmat.use_nodes = True
    gmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.25, 0.27, 0.18, 1)
    gm.materials.append(gmat)
    cams = {
        'front': ((9.5, 3.6, 24.0), (-0.5, 3.6, 0.0)),
        'back': ((-14.0, 4.0, -22.0), (1.0, 3.0, -4.0)),
        'porch': ((3.4, 1.8, 10.6), (-1.5, 1.6, 5.6)),
        'kitchen': ((2.2, 1.7, -1.0), (2.2, 1.3, -9.0)),
        'shop': ((-3.0, 2.1, 4.9), (1.5, 1.2, -3.5)),
        'side': ((18.0, 5.0, -9.0), (0.0, 3.5, -2.0)),
        'win': ((-1.2, 5.6, 8.6), (-2.45, 5.3, 5.5)),
        'corner': ((7.0, 7.0, 9.0), (3.8, 6.3, 5.0)),
        'sdoor': ((7.5, 1.6, -5.2), (3.7, 1.3, -7.2)),
        'coats': ((1.6, 1.6, -7.0), (3.54, 1.4, -8.15)),
    }
    which = [a for a in ARGS if a in cams] or ['front']
    from mathutils import Vector
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    for k in which:
        (px, py, pz), (tx, ty, tz) = cams[k]
        cd.lens = 24 if k in ('kitchen', 'shop', 'porch') else 35
        cam.location = Vector((px, -pz, py))
        d = Vector((tx, -tz, ty)) - cam.location
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(PREV, f'house_{k}.png')
        if k in ('kitchen', 'shop'):
            lp = bpy.data.lights.new('lamp', 'POINT')
            lp.energy = 300
            lpo = bpy.data.objects.new('lamp', lp)
            sc.collection.objects.link(lpo)
            lpo.location = Vector((tx, -(tz + 3), 2.6)) if k == 'shop' else Vector((1.4, 7.8, 2.5))
        if k == 'coats':
            lp = bpy.data.lights.new('lamp', 'POINT'); lp.energy = 200; lpo = bpy.data.objects.new('lamp', lp); sc.collection.objects.link(lpo); lpo.location = Vector((1.8, 7.8, 2.4))
        bpy.ops.render.render(write_still=True)
        print('preview', sc.render.filepath)


main()
