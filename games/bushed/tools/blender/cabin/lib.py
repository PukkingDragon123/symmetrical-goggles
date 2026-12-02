"""Blender helpers for the cabin build: a geometry writer in GAME coordinates (metres, Y up, +Z = the cabin front),
primitives (beveled boards, logs with cut ends, lathes, tubes, lumpy stones), materials, colliders/anchors records,
and the glb export. Everything is generated in numpy and turned into one Blender object per node at the end, so the
glb has one mesh per node and one primitive (draw call) per material.

Blender is Z up; game (x, y, z) -> Blender (x, -z, y), and the glTF exporter's +Y up turns it back.
"""
import math, os, json
import numpy as np
import bpy

TAU = math.tau


# ---------------------------------------------------------------------------------------------- matrices (game space)
def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def Ry(a):  # three.js convention: x' = x cos + z sin, z' = -x sin + z cos
    c, s = math.cos(a), math.sin(a); m = np.eye(4)
    m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m


def Rx(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4)
    m[1, 1] = c; m[1, 2] = -s; m[2, 1] = s; m[2, 2] = c; return m


def Rz(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4)
    m[0, 0] = c; m[0, 1] = -s; m[1, 0] = s; m[1, 1] = c; return m


def S(x, y=None, z=None):
    m = np.eye(4); m[0, 0] = x; m[1, 1] = x if y is None else y; m[2, 2] = x if z is None else z; return m


def along(a, b):
    """matrix that maps local +X onto the segment a->b (origin at a), keeping local +Y as close to world up as it can"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    d = b - a; L = np.linalg.norm(d); x = d / max(L, 1e-9)
    up = np.array([0.0, 1.0, 0.0]) if abs(x[1]) < 0.95 else np.array([1.0, 0.0, 0.0])
    z = np.cross(x, up); z /= np.linalg.norm(z)
    y = np.cross(z, x)
    m = np.eye(4); m[:3, 0] = x; m[:3, 1] = y; m[:3, 2] = z; m[:3, 3] = a
    return m, L


class Rng:
    def __init__(self, seed):
        self.r = np.random.default_rng(seed)

    def u(self, a=0.0, b=1.0):
        return float(self.r.uniform(a, b))

    def i(self, a, b):
        return int(self.r.integers(a, b + 1))

    def pick(self, seq):
        return seq[int(self.r.integers(0, len(seq)))]

    def n(self, s=1.0):
        return float(self.r.normal(0, s))


def vnoise1(x, seed):
    """smooth 1D value noise in -1..1"""
    i = math.floor(x); f = x - i
    def h(k):
        v = math.sin(k * 127.1 + seed * 311.7) * 43758.5453
        return (v - math.floor(v)) * 2 - 1
    t = f * f * (3 - 2 * f)
    return h(i) * (1 - t) + h(i + 1) * t


def vnoise2(x, y, seed):
    i, j = math.floor(x), math.floor(y); fx, fy = x - i, y - j
    def h(a, b):
        v = math.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
        return (v - math.floor(v)) * 2 - 1
    tx = fx * fx * (3 - 2 * fx); ty = fy * fy * (3 - 2 * fy)
    a = h(i, j) * (1 - tx) + h(i + 1, j) * tx
    b = h(i, j + 1) * (1 - tx) + h(i + 1, j + 1) * tx
    return a * (1 - ty) + b * ty


def lin(c):
    """sRGB 0..255 or 0..1 tuple -> linear floats"""
    c = [x / 255.0 if max(c) > 1.0 else x for x in c]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


# ---------------------------------------------------------------------------------------------- low-poly (art direction v3)
# realistic proportions, few polygons: no bevels on boards, logs with 8 sides and rings every ~0.7 m, coarse lathes
LOW = True
LOW_SEG = {'log': 8, 'lathe': 10, 'tube': 5}
LOW_RING = 0.7


# ---------------------------------------------------------------------------------------------- materials registry
# name -> {tile: metres per texture repeat (u, v)}; filled by mats.py
TILE = {}


# ---------------------------------------------------------------------------------------------- geometry writer
class Geo:
    """Accumulates geometry per (node, material). Vertices are game-space; UVs are already divided by the tile."""

    def __init__(self):
        self.parts = {}
        self.stack = [np.eye(4)]
        self.node = 'cabin_shell'
        self.tint = (1.0, 1.0, 1.0)
        self.uvr = None   # (u0, v0, u1, v1): UVs of each add() are normalised to 0..1 and mapped into this atlas rect

    # transform stack
    def push(self, m):
        self.stack.append(self.stack[-1] @ m)

    def pop(self):
        self.stack.pop()

    class _At:
        def __init__(self, g, m): self.g, self.m = g, m
        def __enter__(self): self.g.push(self.m); return self.g
        def __exit__(self, *a): self.g.pop()

    def at(self, m):
        return Geo._At(self, m)

    class _Node:
        def __init__(self, g, n): self.g, self.n = g, n
        def __enter__(self): self.prev = self.g.node; self.g.node = self.n; return self.g
        def __exit__(self, *a): self.g.node = self.prev

    def into(self, node):
        return Geo._Node(self, node)

    class _Tint:
        def __init__(self, g, c): self.g, self.c = g, c
        def __enter__(self): self.prev = self.g.tint; self.g.tint = self.c; return self.g
        def __exit__(self, *a): self.g.tint = self.prev

    def tinted(self, c):
        return Geo._Tint(self, c)

    class _Rect:
        def __init__(self, g, r, inset): self.g, self.r, self.inset = g, r, inset
        def __enter__(self):
            self.prev = self.g.uvr
            r = self.r; e = self.inset
            du, dv = (r[2] - r[0]) * e, (r[3] - r[1]) * e
            self.g.uvr = (r[0] + du, r[1] + dv, r[2] - du, r[3] - dv); return self.g
        def __exit__(self, *a): self.g.uvr = self.prev

    def rect(self, r, inset=0.02):
        return Geo._Rect(self, r, inset)

    def part(self, mat, node=None):
        k = (node or self.node, mat)
        p = self.parts.get(k)
        if p is None:
            p = self.parts[k] = {'V': [], 'UV': [], 'C': [], 'F': [], 'S': [], 'n': 0}
        return p

    def add(self, mat, V, F, UV, C=None, smooth=True, M=None):
        V = np.asarray(V, float).reshape(-1, 3)
        M = self.stack[-1] if M is None else M
        V = V @ M[:3, :3].T + M[:3, 3]
        p = self.part(mat)
        o = p['n']
        p['V'].append(V)
        UV = np.asarray(UV, float).reshape(-1, 2)
        if self.uvr is not None and len(UV):
            mn, mx = UV.min(0), UV.max(0)
            q = (UV - mn) / np.maximum(mx - mn, 1e-9)
            r = self.uvr
            UV = np.stack([r[0] + q[:, 0] * (r[2] - r[0]), r[1] + q[:, 1] * (r[3] - r[1])], 1)
        p['UV'].append(UV)
        if C is None:
            C = np.tile(np.asarray(self.tint, float), (len(V), 1))
        p['C'].append(np.asarray(C, float).reshape(-1, 3))
        for f in F:
            p['F'].append(tuple(int(i) + o for i in f))
            p['S'].append(smooth)
        p['n'] += len(V)

    # ------------------------------------------------------------------ primitives
    def quad(self, mat, a, b, c, d, uva, uvb, uvc, uvd, smooth=False):
        self.add(mat, [a, b, c, d], [(0, 1, 2, 3)], [uva, uvb, uvc, uvd], smooth=smooth)

    def poly(self, mat, pts, uvs, smooth=False):
        self.add(mat, pts, [tuple(range(len(pts)))], uvs, smooth=smooth)

    def box(self, mat, sx, sy, sz, grain='x', uvo=(0.0, 0.0), bevel=0.0, faces=None, tile=None, endmat=None):
        """centred box. Board grain along `grain` (texture v runs along the grain). bevel > 0 chamfers the long
        edges (the 4 edges parallel to the grain). faces: set of face keys to keep ('px','nx','py','ny','pz','nz')."""
        tu, tv = tile or TILE.get(mat, (1.0, 1.0))
        if LOW:
            bevel = 0.0
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        ax = {'x': 0, 'y': 1, 'z': 2}[grain]
        # build in a frame where the grain is local X: dims (L, A, B)
        dims = [sx, sy, sz]
        L = dims[ax]; A = dims[(ax + 1) % 3]; B = dims[(ax + 2) % 3]
        # profile in (a, b) around the grain axis, CCW looking down +X
        e = min(bevel, A * 0.45, B * 0.45)
        ha, hb = A / 2, B / 2
        if e > 0:
            prof = [(ha, -hb + e), (ha, hb - e), (ha - e, hb), (-ha + e, hb), (-ha, hb - e), (-ha, -hb + e), (-ha + e, -hb), (ha - e, -hb)]
        else:
            prof = [(ha, -hb), (ha, hb), (-ha, hb), (-ha, -hb)]
        # face keys for each profile edge (in grain-frame axes a = ax+1, b = ax+2)
        names = ['x', 'y', 'z']
        an, bn = names[(ax + 1) % 3], names[(ax + 2) % 3]
        def key_of(n2):
            na, nb = n2
            if abs(na) > abs(nb):
                return ('p' if na > 0 else 'n') + an
            return ('p' if nb > 0 else 'n') + bn
        V, F, UV = [], [], []
        u0, v0 = uvo
        K = len(prof)
        perim = 0.0
        for i in range(K):
            a0, b0 = prof[i]; a1, b1 = prof[(i + 1) % K]
            n2 = (b1 - b0, -(a1 - a0))  # outward normal for CCW
            seg = math.hypot(a1 - a0, b1 - b0)
            k = key_of(n2)
            if faces is None or k in faces or (e > 0 and abs(n2[0]) > 1e-9 and abs(n2[1]) > 1e-9):
                base = len(V)
                for (a, b), uu in (((a0, b0), perim), ((a1, b1), perim + seg)):
                    V.append(self._g(ax, -L / 2, a, b)); UV.append(((uu + u0) / tu, (-L / 2 + v0) / tv))
                    V.append(self._g(ax, L / 2, a, b)); UV.append(((uu + u0) / tu, (L / 2 + v0) / tv))
                F.append((base, base + 2, base + 3, base + 1))
            perim += seg
        V = np.array(V); UV = np.array(UV)
        self.add(mat, V, F, UV, smooth=False)
        # end caps (grain ends): planar polygons
        cm = endmat or mat
        for s, k in ((-1, 'n' + names[ax]), (1, 'p' + names[ax])):
            if faces is not None and k not in faces:
                continue
            pts = [self._g(ax, s * L / 2, a, b) for (a, b) in prof]
            uvs = [((a + u0) / tu, (b + v0) / tv) for (a, b) in prof]
            if s < 0:
                pts = pts[::-1]; uvs = uvs[::-1]
            self.add(cm, pts, [tuple(range(K))], uvs, smooth=False)

    @staticmethod
    def _g(ax, l, a, b):
        p = [0.0, 0.0, 0.0]
        p[ax] = l; p[(ax + 1) % 3] = a; p[(ax + 2) % 3] = b
        return p

    def boxat(self, mat, x, y, z, sx, sy, sz, ry=0.0, **kw):
        with self.at(T(x, y, z) @ Ry(ry)):
            self.box(mat, sx, sy, sz, **kw)

    def board(self, mat, a, b, w, t, up=(0, 1, 0), uvo=(0.0, 0.0), bevel=0.004, endmat=None):
        """a plank from a to b (centreline), width w across `up`-ish, thickness t"""
        a = np.asarray(a, float); b = np.asarray(b, float)
        d = b - a; L = np.linalg.norm(d); x = d / L
        upv = np.asarray(up, float)
        zz = np.cross(x, upv)
        if np.linalg.norm(zz) < 1e-6:
            zz = np.cross(x, [1.0, 0, 0])
        zz /= np.linalg.norm(zz); yy = np.cross(zz, x)
        m = np.eye(4); m[:3, 0] = x; m[:3, 1] = yy; m[:3, 2] = zz; m[:3, 3] = (a + b) / 2
        # width runs along local Z (perpendicular to up), thickness along local Y
        with self.at(m):
            self.box(mat, L, t, w, grain='x', uvo=uvo, bevel=bevel, endmat=endmat)

    def log(self, mat, length, r, seed=0, seg=12, ring=0.22, taper=0.06, lump=0.03, bow=0.01, capA=True, capB=True,
            capmat='endgrain', cutA=None, cutB=None, colfn=None, uvo=(0.0, 0.0), r_end=None, flat=None, capuv=(0.0, 0.0, 0.5, 1.0)):
        """a log along local +X from 0 to length. r: radius at the middle; taper: fraction thicker at A than B.
        cutA/cutB: (nx, ny) of the end-cut plane in the local XY plane (None = square cut).
        colfn(x, n_local) -> rgb per vertex (n is the outward normal in local space). flat: (y) cut the log flat
        below/above (a hewn face): ('top'|'bottom', distance from axis)."""
        tu, tv = TILE.get(mat, (1.0, 1.0))
        if LOW:
            seg = min(seg, LOW_SEG['log']) if r > 0.03 else min(seg, 5)
            ring = max(ring, LOW_RING if r > 0.03 else 10.0)
        nr = max(2, int(math.ceil(length / ring)) + 1)
        xs = np.linspace(0, length, nr)
        th = np.linspace(0, TAU, seg + 1)
        V, UV, C, N = [], [], [], []
        circ = TAU * r
        cen = []
        for i, x in enumerate(xs):
            t = x / max(length, 1e-6)
            rr = r * (1 + taper * (0.5 - t))
            if r_end is not None:
                rr = r + (r_end - r) * t
            yb = bow * math.sin(math.pi * t) + 0.004 * vnoise1(t * 3 + seed, seed)
            zb = 0.6 * bow * math.sin(math.pi * t * 1.3 + seed)
            cen.append((x, yb, zb))
            for j, a in enumerate(th):
                ca, sa = math.cos(a), math.sin(a)
                k = 1 + lump * vnoise2(x * 2.2, (a % TAU) * 1.3, seed) + 0.5 * lump * vnoise2(x * 7.0, (a % TAU) * 3.1, seed + 9)
                py, pz = ca * rr * k, sa * rr * k
                if flat is not None:
                    side, dist = flat
                    if side == 'top' and py > dist: py = dist
                    if side == 'bottom' and py < -dist: py = -dist
                px = x
                # end cuts: move the end rings onto the cut planes
                if i == 0 and cutA is not None:
                    nx, ny = cutA
                    px = -(ny * (py + yb)) / nx if abs(nx) > 1e-6 else 0.0
                if i == nr - 1 and cutB is not None:
                    nx, ny = cutB
                    px = length - (ny * (py + yb)) / nx if abs(nx) > 1e-6 else length
                V.append((px, py + yb, pz + zb))
                UV.append(((a / TAU * circ + uvo[0]) / tu, (x + uvo[1]) / tv))
                N.append((0.0, ca, sa))
        V = np.array(V); UV = np.array(UV); N = np.array(N)
        F = []
        W = seg + 1
        for i in range(nr - 1):
            for j in range(seg):
                a = i * W + j
                F.append((a, a + 1, a + 1 + W, a + W))
        if colfn is not None:
            C = np.array([colfn(V[k, 0], N[k]) for k in range(len(V))])
        else:
            C = None
        self.add(mat, V, F, UV, C=C, smooth=True)
        # caps
        etu, etv = TILE.get(capmat, (1.0, 1.0))
        for end, cap in ((0, capA), (nr - 1, capB)):
            if not cap:
                continue
            ring_pts = V[end * W: end * W + seg]
            cy, cz = cen[end][1], cen[end][2]
            pts = list(ring_pts)
            uvs = [(0.5 + (p[2] - cz) / (2.15 * r), 0.5 + (p[1] - cy) / (2.15 * r)) for p in pts]
            if end == 0:
                pts = pts[::-1]; uvs = uvs[::-1]
            # random rotation/offset of the end grain so neighbours differ
            ro = (seed * 0.618 + end * 0.37) % 1.0
            ang = ro * TAU
            uvs = [(0.5 + (u - 0.5) * math.cos(ang) - (v - 0.5) * math.sin(ang), 0.5 + (u - 0.5) * math.sin(ang) + (v - 0.5) * math.cos(ang)) for u, v in uvs]
            if capmat == 'endgrain':
                # the end grain texture holds two photographed log ends side by side: pick one half
                uvs = [(capuv[0] + u * (capuv[2] - capuv[0]), capuv[1] + v * (capuv[3] - capuv[1])) for u, v in uvs]
            cc = None
            if colfn is not None:
                cc = np.tile(np.asarray(colfn(-1, np.array([1.0, 0, 0])), float), (len(pts), 1))
            self.add(capmat, pts, [tuple(range(len(pts)))], uvs, C=cc, smooth=False)

    def logAB(self, mat, a, b, r, **kw):
        m, L = along(a, b)
        with self.at(m):
            self.log(mat, L, r, **kw)

    def lathe(self, mat, prof, seg=16, smooth=True, uscale=1.0, phase=0.0):
        """profile [(r, y)] revolved about Y"""
        tu, tv = TILE.get(mat, (1.0, 1.0))
        if LOW:
            seg = min(seg, LOW_SEG['lathe'])
        V, UV = [], []
        th = np.linspace(0, TAU, seg + 1) + phase
        acc = [0.0]
        for i in range(1, len(prof)):
            acc.append(acc[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        rmax = max(p[0] for p in prof) or 0.01
        for i, (r, y) in enumerate(prof):
            for j, a in enumerate(th):
                V.append((math.cos(a) * r, y, -math.sin(a) * r))
                UV.append(((j / seg) * TAU * rmax * uscale / tu, acc[i] / tv))
        F = []
        W = seg + 1
        for i in range(len(prof) - 1):
            for j in range(seg):
                a = i * W + j
                F.append((a, a + 1, a + 1 + W, a + W))
        self.add(mat, V, F, UV, smooth=smooth)

    def tube(self, mat, pts, r, seg=6, smooth=True, r_end=None, closed=False):
        pts = [np.asarray(p, float) for p in pts]
        tu, tv = TILE.get(mat, (1.0, 1.0))
        if LOW:
            seg = min(seg, LOW_SEG['tube'])
        n = len(pts)
        V, UV = [], []
        acc = 0.0
        prev_side = None
        for i, p in enumerate(pts):
            if i == 0:
                d = pts[1] - pts[0]
            elif i == n - 1:
                d = pts[-1] - pts[-2]
            else:
                d = pts[i + 1] - pts[i - 1]
            d = d / (np.linalg.norm(d) + 1e-12)
            if prev_side is None:
                up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
                side = np.cross(d, up)
            else:
                side = prev_side - d * np.dot(prev_side, d)
            side /= np.linalg.norm(side) + 1e-12
            prev_side = side
            up2 = np.cross(side, d)
            if i > 0:
                acc += np.linalg.norm(pts[i] - pts[i - 1])
            rr = r if r_end is None else r + (r_end - r) * (i / (n - 1))
            for j in range(seg + 1):
                a = j / seg * TAU
                V.append(p + (side * math.cos(a) + up2 * math.sin(a)) * rr)
                UV.append((j / seg * TAU * r / tu, acc / tv))
        F = []
        W = seg + 1
        for i in range(n - 1):
            for j in range(seg):
                a = i * W + j
                F.append((a, a + W, a + 1 + W, a + 1))
        self.add(mat, V, F, UV, smooth=smooth)

    def stone(self, mat, rng, sx, sy, sz, sub=2, rough=0.18, flat_bottom=True, seed=None):
        """a lumpy fieldstone (subdivided octahedron-ish sphere), centred at the origin, bottom flattened"""
        verts, faces = icosphere(min(sub, 1) if LOW else sub)
        sd = rng.i(0, 99999) if seed is None else seed
        P = []
        for v in verts:
            x, y, z = v
            k = 1 + rough * vnoise2(x * 1.7 + y * 0.9, z * 1.7 + sd * 0.01, sd) + 0.35 * rough * vnoise2(x * 4.1, y * 4.3 + z, sd + 3)
            yy = y * k
            if flat_bottom and yy < -0.35:
                yy = -0.35 - (yy + 0.35) * 0.25
            P.append((x * k * sx / 2, yy * sy / 2, z * k * sz / 2))
        P = np.array(P)
        tu, tv = TILE.get(mat, (1.0, 1.0))
        o = rng.u(0, 3)
        UV = np.stack([(P[:, 0] + P[:, 2] * 0.7 + o) / tu, (P[:, 1] + P[:, 2] * 0.3 + o * 0.7) / tv], 1)
        self.add(mat, P, faces, UV, smooth=True)


def icosphere(sub):
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        cache = {}
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = V[a] + V[b]; V.append(m / np.linalg.norm(m)); cache[k] = len(V) - 1
            return cache[k]
        F2 = []
        for a, b, c in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            F2 += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = F2
    out = []
    for a, b, c in F:  # orient every face outward (right-handed, CCW seen from outside)
        n = np.cross(V[b] - V[a], V[c] - V[a])
        out.append((a, b, c) if np.dot(n, V[a] + V[b] + V[c]) > 0 else (a, c, b))
    return [tuple(v) for v in V], out


# ---------------------------------------------------------------------------------------------- records
class Records:
    """colliders (boxes/hulls), anchors, lights, interactables, written to the sidecar JSON for the game"""

    def __init__(self):
        self.cols = []      # {node, kind:'box', c:[x,y,z], h:[hx,hy,hz], ry} / {node, kind:'hull', pts:[...]}
        self.anchors = {}   # name -> {node, p:[x,y,z], ry, parent?}
        self.lights = []
        self.hits = []      # interactable proxies: {name, node, c, h, ry, kind}
        self.rays = []      # extra ray-only proxies
        self.stack = [np.eye(4)]
        self.node = 'cabin_shell'

    def push(self, m): self.stack.append(self.stack[-1] @ m)
    def pop(self): self.stack.pop()

    def _xf(self, x, y, z, ry):
        M = self.stack[-1]
        p = M[:3, :3] @ np.array([x, y, z]) + M[:3, 3]
        yaw = math.atan2(M[0, 2], M[0, 0])
        return [round(float(v), 4) for v in p], round(float(ry + yaw), 5)

    def box(self, x, y, z, hx, hy, hz, ry=0.0, node=None, tag=None):
        p, r = self._xf(x, y, z, ry)
        self.cols.append({'node': node or self.node, 'kind': 'box', 'c': p, 'h': [round(hx, 4), round(hy, 4), round(hz, 4)], 'ry': r, **({'tag': tag} if tag else {})})

    def fence(self, x, y, z, hx, hz, ry=0.0, h=0.45, t=0.01, node=None):
        """a player-only ring of thin walls round a low footprint (boots, a stool): taller than the player's autostep
        so they don't walk up onto it, while dropped wood and the hands' put-down ray still find the flush collider
        inside (tag 'player': cabin.ts gives these their own collision filter)"""
        c, s = math.cos(ry), math.sin(ry)
        for lx, lz, ex, ez in ((0, hz + t, hx + 2 * t, t), (0, -hz - t, hx + 2 * t, t), (hx + t, 0, t, hz), (-hx - t, 0, t, hz)):
            self.box(x + c * lx + s * lz, y + h / 2, z - s * lx + c * lz, ex, h / 2, ez, ry, node=node, tag='player')

    def hull(self, pts, node=None):
        M = self.stack[-1]
        P = np.asarray(pts, float).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        self.cols.append({'node': node or self.node, 'kind': 'hull', 'pts': [round(float(v), 4) for v in P.reshape(-1)]})

    def anchor(self, name, x, y, z, ry=0.0, node=None, parent=None):
        p, r = self._xf(x, y, z, ry)
        self.anchors[name] = {'node': node or self.node, 'p': p, 'ry': r, **({'parent': parent} if parent else {})}

    def hit(self, name, x, y, z, hx, hy, hz, ry=0.0, node=None, **extra):
        p, r = self._xf(x, y, z, ry)
        self.hits.append({'name': name, 'node': node or self.node, 'c': p, 'h': [hx, hy, hz], 'ry': r, **extra})

    def light(self, name, kind, x, y, z, color, intensity, dist, decay=2.0, shadow=False, node=None, **extra):
        p, _ = self._xf(x, y, z, 0)
        self.lights.append({'name': name, 'kind': kind, 'p': p, 'color': color, 'intensity': intensity, 'dist': dist, 'decay': decay, 'shadow': shadow, 'node': node or self.node, **extra})


# ---------------------------------------------------------------------------------------------- Blender objects
def g2b(V):
    V = np.asarray(V, float)
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)


def build_object(geo, node, mats, origin=(0.0, 0.0, 0.0), name=None):
    """turn every part of `node` into one Blender mesh object (material slots in `mats` order); origin in game space"""
    keys = [k for k in geo.parts if k[0] == node]
    if not keys:
        return None
    order = sorted(keys, key=lambda k: list(mats).index(k[1]) if k[1] in mats else 999)
    Vs, UVs, Cs, Fs, Ss, MI = [], [], [], [], [], []
    off = 0
    slot_names = []
    for (nd, mat) in order:
        p = geo.parts[(nd, mat)]
        if not p['V']:
            continue
        V = np.concatenate(p['V']); UV = np.concatenate(p['UV']); C = np.concatenate(p['C'])
        si = len(slot_names); slot_names.append(mat)
        Vs.append(V); UVs.append(UV); Cs.append(C)
        for f, s in zip(p['F'], p['S']):
            Fs.append(tuple(i + off for i in f)); Ss.append(s); MI.append(si)
        off += len(V)
    V = np.concatenate(Vs) - np.asarray(origin, float)
    UV = np.concatenate(UVs); C = np.concatenate(Cs)
    me = bpy.data.meshes.new(name or node)
    me.from_pydata(g2b(V).tolist(), [], Fs)
    me.update(calc_edges=True)
    # per-loop UVs / colours from per-vertex arrays
    nl = len(me.loops)
    vi = np.empty(nl, dtype=np.int64); me.loops.foreach_get('vertex_index', vi)
    uvl = me.uv_layers.new(name='UVMap')
    uvl.data.foreach_set('uv', UV[vi].astype(np.float32).reshape(-1))
    ca = me.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='CORNER')
    rgba = np.concatenate([C[vi], np.ones((nl, 1))], 1).astype(np.float32)
    ca.data.foreach_set('color', rgba.reshape(-1))
    me.color_attributes.active_color = ca
    me.polygons.foreach_set('material_index', np.array(MI, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.array(Ss, dtype=bool))
    for mn in slot_names:
        me.materials.append(bpy.data.materials[mn])
    ob = bpy.data.objects.new(name or node, me)
    bo = g2b(np.array([origin]))[0]
    ob.location = tuple(bo)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tri_count(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)
