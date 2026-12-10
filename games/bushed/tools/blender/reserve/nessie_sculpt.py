# r12-nessie: the SHAPE of the Nessie of Lac des Brumes, as a signed distance field, meshed with sparse surface nets.
# Pure numpy (runs inside Blender's Python or any numpy), imported by nessie.py.
#
# Anatomy (an original long-necked lake reptile; metres, Blender axes: -Y forward, +Z up, z = 0 is the waterline):
#   * one continuous spine sweep, tail tip -> body -> neck -> head joint, with superelliptic cross-sections that taper
#     and change aspect along it (a broad, flat-bellied barrel of a body, a long muscular neck that thins to the
#     head, a laterally pinched tail);
#   * four hydrofoil flippers (thick rounded leading edge, thin trailing edge, swept tips) blended into the shoulders
#     and hips with wide muscular fillets;
#   * a small reptilian head: cranium, jaw muscles, a tapering snout and lower jaw, brow ridges, hooded almond eyes
#     with lids (the eyeballs are separate meshes), raised nostrils, a mouth line that turns down at the corners;
#   * low rows of bony knobs (scutes) along the dorsal midline and the back.
# Smooth unions (polynomial smin) give every junction a real fillet; nothing floats, nothing is a bare primitive.
import math
import numpy as np

BIG = 1e3


def nrm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def smin(a, b, k):
    if a is None:
        return b
    if b is None:
        return a
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def catmull(P, n_per=24):
    """uniform Catmull-Rom through the rows of P (any width), n_per samples per span"""
    P = np.asarray(P, float)
    Pp = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, n_per, endpoint=False)[:, None]
    t2, t3 = t * t, t * t * t
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = Pp[i:i + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1:])
    return np.vstack(out)


def resample(D, step, pos_cols=3):
    """resample a dense polyline (rows: xyz + extra columns) at even arc-length steps"""
    seg = np.linalg.norm(np.diff(D[:, :pos_cols], axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(math.ceil(s[-1] / step)) + 1)
    ss = np.linspace(0, s[-1], n)
    return np.stack([np.interp(ss, s, D[:, c]) for c in range(D.shape[1])], axis=1), ss


def resample_adaptive(D, step, ang=0.016, smin_step=0.006):
    """like resample, but shorter steps where the curve bends (each joint turns by at most ~ang radians)"""
    seg = np.linalg.norm(np.diff(D[:, :3], axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    T = nrm(np.gradient(D[:, :3], s, axis=0))
    k = np.linalg.norm(np.gradient(T, s, axis=0), axis=1)
    k = np.convolve(k, np.ones(9) / 9, mode='same')
    out = [0.0]
    while out[-1] < s[-1]:
        kk = np.interp(out[-1], s, k)
        out.append(out[-1] + float(np.clip(ang / max(kk, 1e-6), smin_step, step)))
    ss = np.array(out[:-1] + [s[-1]])
    return np.stack([np.interp(ss, s, D[:, c]) for c in range(D.shape[1])], axis=1), ss


# ------------------------------------------------------------------------------------------------ primitives
class Sweep:
    """a tube along a polyline; per sample: side & up unit vectors, radii (+side, -side, +up, -up), exponent p"""

    def __init__(self, pts, side, up, rpos, rneg, ru, rd, p=2.0, name='', ridge=None):
        self.name = name
        self.pts, self.side, self.up = (np.asarray(x, float) for x in (pts, side, up))
        self.r = np.stack([rpos, rneg, ru, rd], axis=1).astype(float)
        self.p = p
        # a low dorsal crest: extra height along the top midline (metres per sample)
        self.ridge = None if ridge is None else np.asarray(ridge, float)
        rmax = self.r.max(axis=1) + (0 if ridge is None else self.ridge)
        a, b = self.pts[:-1], self.pts[1:]
        rr = np.maximum(rmax[:-1], rmax[1:])[:, None] * 1.05
        self.slo = np.minimum(a, b) - rr
        self.shi = np.maximum(a, b) + rr
        self.lo, self.hi = self.slo.min(0), self.shi.max(0)
        # cumulative arc length (for weights and texture params)
        self.arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.pts, axis=0), axis=1))])
        # mitre planes at the joints (bisectors of neighbouring segments): a point between a segment's two planes
        # takes that segment's cross-section even past its ends, so bends have no notch on their outer side
        Ts = nrm(np.diff(self.pts, axis=0))
        mn = np.vstack([Ts[:1], nrm(Ts[:-1] + Ts[1:]), Ts[-1:]])
        self.mn = mn

    def _local(self, c, J):
        """segment-local coordinates (u, v, overshoot w) and the interpolated radii of point c against segments J"""
        a = self.pts[J]
        ab = self.pts[J + 1] - a
        L2 = np.maximum((ab * ab).sum(-1), 1e-12)
        ap = c[None] - a
        tr = (ap * ab).sum(-1) / L2
        t = np.clip(tr, 0, 1)
        o = ap - t[:, None] * ab
        w = (tr - t) * np.sqrt(L2)
        tt = t[:, None]
        side = self.side[J] * (1 - tt) + self.side[J + 1] * tt
        up = self.up[J] * (1 - tt) + self.up[J + 1] * tt
        return (o * side).sum(-1), (o * up).sum(-1), w

    def segs(self, lo=None, hi=None, m=0.0):
        """the segments that can be closest anywhere in the box [lo, hi] (all of them without a box)"""
        J = np.arange(len(self.pts) - 1)
        if lo is None:
            return J
        ok = np.all(self.slo <= hi + m, axis=1) & np.all(self.shi >= lo - m, axis=1)
        J = J[ok]
        if len(J) < 3:
            return J
        c = 0.5 * (lo + hi)
        hd = 0.5 * float(np.linalg.norm(hi - lo))
        u, v, w = self._local(c, J)
        Rm = np.maximum(self.r[J], self.r[J + 1])
        if self.ridge is not None:
            Rm = Rm.copy()
            Rm[:, 2] += np.maximum(self.ridge[J], self.ridge[J + 1])
        bx = np.maximum(np.abs(u) - np.where(u > 0, Rm[:, 0], Rm[:, 1]), 0)
        by = np.maximum(np.abs(v) - np.where(v > 0, Rm[:, 2], Rm[:, 3]), 0)
        lb = np.sqrt(bx * bx + by * by + w * w) - hd * 1.05
        ub = float(self.eval(c[None], J=J)[0]) + hd * 2.0 + m
        return J[lb <= ub]

    def eval(self, P, lo=None, hi=None, m=0.0, want_arc=False, J=None):
        N = len(P)
        best = np.full(N, BIG)
        barc = np.zeros(N)
        S = self.segs(lo, hi, m) if J is None else J
        if len(S) == 0:
            return (best, barc) if want_arc else best
        chunk = max(1, int(1.2e6 // max(N, 1)))
        Px, Py, Pz = P[:, 0][None], P[:, 1][None], P[:, 2][None]
        for c0 in range(0, len(S), chunk):
            J = S[c0:c0 + chunk]
            a = self.pts[J]
            ab = self.pts[J + 1] - a
            L2 = np.maximum((ab * ab).sum(-1), 1e-12)[:, None]
            ax, ay, az = (Px - a[:, 0:1]), (Py - a[:, 1:2]), (Pz - a[:, 2:3])
            tr = (ax * ab[:, 0:1] + ay * ab[:, 1:2] + az * ab[:, 2:3]) / L2
            na, nb = self.mn[J], self.mn[J + 1]
            sa = ax * na[:, 0:1] + ay * na[:, 1:2] + az * na[:, 2:3]
            sb = (ax - ab[:, 0:1]) * nb[:, 0:1] + (ay - ab[:, 1:2]) * nb[:, 1:2] + (az - ab[:, 2:3]) * nb[:, 2:3]
            slab = (sa >= 0) & (sb <= 0)
            t = np.clip(tr, 0, 1)
            tu = np.where(slab, tr, t)
            ox, oy, oz = ax - tu * ab[:, 0:1], ay - tu * ab[:, 1:2], az - tu * ab[:, 2:3]
            w = np.where(slab, 0.0, np.abs(tr - t) * np.sqrt(L2))
            s0, s1 = self.side[J], self.side[J + 1] - self.side[J]
            u0, u1 = self.up[J], self.up[J + 1] - self.up[J]
            sx, sy, sz = s0[:, 0:1] + t * s1[:, 0:1], s0[:, 1:2] + t * s1[:, 1:2], s0[:, 2:3] + t * s1[:, 2:3]
            vx, vy, vz = u0[:, 0:1] + t * u1[:, 0:1], u0[:, 1:2] + t * u1[:, 1:2], u0[:, 2:3] + t * u1[:, 2:3]
            u = ox * sx + oy * sy + oz * sz
            v = ox * vx + oy * vy + oz * vz
            r0, r1 = self.r[J], self.r[J + 1] - self.r[J]
            rx = np.where(u > 0, r0[:, 0:1] + t * r1[:, 0:1], r0[:, 1:2] + t * r1[:, 1:2])
            ry = np.where(v > 0, r0[:, 2:3] + t * r1[:, 2:3], r0[:, 3:4] + t * r1[:, 3:4])
            if self.p == 2.0:
                q = np.sqrt((u / rx) ** 2 + (v / ry) ** 2)
            else:
                q = (np.abs(u / rx) ** self.p + np.abs(v / ry) ** self.p) ** (1.0 / self.p)
            rho = np.sqrt(u * u + v * v)
            dxs = np.where(q > 1e-6, rho * (1 - 1 / np.maximum(q, 1e-6)), -np.minimum(rx, ry))
            if self.ridge is not None:
                rg = self.ridge[J][:, None] * (1 - t) + self.ridge[J + 1][:, None] * t
                rw = 0.32 * rx
                dxs = dxs - rg * np.exp(-(u / rw) ** 2) * np.clip(v / np.maximum(ry, 1e-6) * 2.0, 0, 1)
            d = np.where(dxs < 0, dxs + w, np.sqrt(dxs * dxs + w * w))
            k = np.argmin(d, axis=0)
            ar = np.arange(N)
            dd = d[k, ar]
            upd = dd < best
            best = np.where(upd, dd, best)
            if want_arc:
                jj = J[k]
                arc = self.arc[jj] + t[k, ar] * (self.arc[jj + 1] - self.arc[jj])
                barc = np.where(upd, arc, barc)
        return (best, barc) if want_arc else best


class Ellipsoid:
    def __init__(self, c, r, axes=None, name=''):
        self.c = np.asarray(c, float)
        self.r = np.asarray(r, float)
        self.R = np.eye(3) if axes is None else np.asarray(axes, float)   # rows: unit axes
        e = np.abs(self.R.T) @ self.r * 1.02
        self.lo, self.hi = self.c - e, self.c + e
        self.name = name

    def eval(self, P):
        l = (P - self.c) @ self.R.T
        q = np.sqrt(((l / self.r) ** 2).sum(-1))
        rho = np.sqrt((l * l).sum(-1))
        return np.where(q > 1e-6, rho * (1 - 1 / np.maximum(q, 1e-6)), -self.r.min())


class Ring:
    """a torus around an elliptical ring (eyelids): centre, axes (e1, e2 in-plane, n), ring radii, tube radius"""

    def __init__(self, c, e1, e2, n, R1, R2, r):
        self.c, self.e1, self.e2, self.n = (np.asarray(x, float) for x in (c, e1, e2, n))
        self.R1, self.R2, self.r = R1, R2, r
        m = max(R1, R2) + r
        self.lo, self.hi = self.c - m, self.c + m

    def eval(self, P):
        l = P - self.c
        x, y, z = l @ self.e1, l @ self.e2, l @ self.n
        q = np.sqrt((x / self.R1) ** 2 + (y / self.R2) ** 2)
        rho = np.sqrt(x * x + y * y)
        dr = np.where(q > 1e-6, rho * (1 - 1 / np.maximum(q, 1e-6)), -min(self.R1, self.R2))
        return np.sqrt(dr * dr + z * z) - self.r


class Tube:
    """a capsule chain of constant radius (grooves)"""

    def __init__(self, pts, r):
        self.pts = np.asarray(pts, float)
        self.r = r
        a, b = self.pts[:-1], self.pts[1:]
        self.slo, self.shi = np.minimum(a, b) - r, np.maximum(a, b) + r
        self.lo, self.hi = self.pts.min(0) - r, self.pts.max(0) + r

    def eval(self, P, lo=None, hi=None, m=0.03):
        J = np.arange(len(self.pts) - 1)
        if lo is not None:
            J = J[np.all(self.slo <= hi + m, axis=1) & np.all(self.shi >= lo - m, axis=1)]
        best = np.full(len(P), BIG)
        if len(J) == 0:
            return best
        a = self.pts[J][:, None, :]
        ab = (self.pts[J + 1] - self.pts[J])[:, None, :]
        ap = P[None] - a
        t = np.clip((ap * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1)
        d = np.sqrt(((ap - t[..., None] * ab) ** 2).sum(-1)).min(0)
        return d - self.r


def _hits(prim, lo, hi, m):
    if lo is None:
        return True
    return bool(np.all(prim.lo <= hi + m) and np.all(prim.hi >= lo - m))


# ------------------------------------------------------------------------------------------------ the design
X = np.array([1.0, 0, 0])
Z = np.array([0, 0, 1.0])

# spine control points, tail tip -> head joint: (y, z, half-width, half-height up, half-height down)
SPINE = [
    (4.75, -0.45, 0.030, 0.034, 0.030),
    (4.30, -0.42, 0.100, 0.120, 0.100),
    (3.75, -0.38, 0.220, 0.250, 0.210),
    (3.15, -0.34, 0.400, 0.380, 0.370),
    (2.55, -0.31, 0.620, 0.500, 0.550),
    (1.75, -0.29, 0.840, 0.600, 0.680),
    (0.90, -0.29, 0.920, 0.620, 0.700),
    (0.05, -0.28, 0.860, 0.590, 0.660),
    (-0.75, -0.24, 0.680, 0.520, 0.560),
    (-1.35, -0.15, 0.500, 0.440, 0.460),
    (-1.90, 0.10, 0.380, 0.360, 0.370),
    (-2.36, 0.55, 0.315, 0.312, 0.318),
    (-2.68, 1.18, 0.270, 0.270, 0.275),
    (-2.87, 1.92, 0.232, 0.232, 0.240),
    (-2.96, 2.62, 0.198, 0.196, 0.203),
    (-3.05, 3.12, 0.172, 0.169, 0.174),
    (-3.23, 3.45, 0.152, 0.150, 0.152),
    (-3.47, 3.55, 0.128, 0.124, 0.130),
]
HEAD_F = nrm([0, -1.0, -0.10])
HEAD_U = nrm([0, -0.10, 1.0])

# flippers, root -> tip: (x, y, z, leading half-chord, trailing half-chord, half-thickness)
FLIP_F = [  # r12-nessie: broad paddles with rounded tips (not blades)
    (0.40, -0.78, -0.58, 0.200, 0.230, 0.140),
    (0.85, -0.76, -0.66, 0.220, 0.330, 0.100),
    (1.35, -0.62, -0.72, 0.210, 0.380, 0.072),
    (1.85, -0.38, -0.76, 0.180, 0.340, 0.050),
    (2.25, -0.10, -0.78, 0.130, 0.220, 0.034),
    (2.50, 0.13, -0.79, 0.080, 0.110, 0.021),
    (2.62, 0.26, -0.79, 0.030, 0.035, 0.010),
    (2.65, 0.30, -0.79, 0.006, 0.006, 0.005),
]
FLIP_B = [
    (0.36, 2.30, -0.60, 0.170, 0.200, 0.125),
    (0.76, 2.42, -0.67, 0.190, 0.290, 0.090),
    (1.18, 2.66, -0.72, 0.180, 0.300, 0.062),
    (1.55, 2.95, -0.75, 0.140, 0.230, 0.040),
    (1.80, 3.22, -0.77, 0.080, 0.110, 0.022),
    (1.92, 3.36, -0.77, 0.025, 0.030, 0.010),
    (1.95, 3.40, -0.77, 0.006, 0.006, 0.005),
]


class Design:
    def __init__(self):
        # ---- spine
        C = np.array([[0, y, z, a, b, c] for (y, z, a, b, c) in SPINE])
        D, _ = resample_adaptive(catmull(C, 60), 0.05)
        pts = D[:, :3]
        T = nrm(np.gradient(pts, axis=0))
        up = nrm(np.cross(T, X))
        side = np.tile(X, (len(pts), 1))
        # superellipse: a little boxier through the body (flat belly, broad back), round on neck and tail
        ys, zs = pts[:, 1], pts[:, 2]
        ridge = 0.022 * np.clip((4.9 - ys) / 1.2, 0, 1) * np.clip(1.0 - (zs - 0.3) / 2.2, 0.25, 1.0)
        ridge *= np.where(zs > 2.6, np.clip((3.3 - zs) / 0.7, 0, 1), 1.0)
        self.spine = Sweep(pts, side, up, D[:, 3], D[:, 3], D[:, 4], D[:, 5], p=2.25, name='spine', ridge=ridge)
        self.spine_T = T
        self.joint = pts[-1].copy()
        # ---- flippers (both sides)
        self.flips = {}
        for key, F in (('F', FLIP_F), ('B', FLIP_B)):
            for sgn, sd in ((1, 'L'), (-1, 'R')):
                A = np.array([[x * sgn, y, z, l, t, h] for (x, y, z, l, t, h) in F])
                Dd, _ = resample_adaptive(catmull(A, 40), 0.04)
                p = Dd[:, :3]
                Tt = nrm(np.gradient(p, axis=0))
                n = nrm(Z - (Tt @ Z)[:, None] * Tt)
                c = nrm(np.cross(n, Tt))
                c = np.where((c[:, 1] > 0)[:, None], -c, c)     # chord axis points forward: the leading edge
                self.flips[key + sd] = Sweep(p, c, n, Dd[:, 3], Dd[:, 4], Dd[:, 5], Dd[:, 5] * 0.82, p=2.0, name='flip' + key + sd)
        # ---- shoulder and hip muscle
        self.muscles = []
        for sgn in (1, -1):
            self.muscles.append(Ellipsoid([0.42 * sgn, -0.80, -0.50], [0.32, 0.38, 0.25]))
            self.muscles.append(Ellipsoid([0.38 * sgn, 2.32, -0.52], [0.27, 0.32, 0.22]))
        # neck musculature: a gentle dorsal swell where the neck leaves the shoulders
        self.muscles.append(Ellipsoid([0, -1.62, 0.16], [0.33, 0.55, 0.30], axes=self._axes_along(-1.62)))
        # ---- the head
        self._head()
        # ---- scutes: none as geometry (round knobs read as rivets); the dorsal crest and baked plates do it
        self.knobs = []
        self.klo = np.array([k.lo for k in self.knobs]).reshape(-1, 3)
        self.khi = np.array([k.hi for k in self.knobs]).reshape(-1, 3)
        # ---- features that need the finished skin (rays to the surface)
        self._features()

    def _axes_along(self, y):
        i = int(np.argmin(np.abs(self.spine.pts[:, 1] - y) + (self.spine.pts[:, 2] > 1.0) * 9))
        T = self.spine_T[i]
        up = np.cross(T, X)
        return np.stack([X, -T, up / np.linalg.norm(up)])

    # head local -> world
    def H(self, s, f, u):
        return self.joint + s * X + f * HEAD_F + u * HEAD_U

    def _hsweep(self, rows, name):
        A = np.array([list(self.H(0, f, u)) + [rx, ru, rd] for (f, u, rx, ru, rd) in rows])
        Dd, _ = resample_adaptive(catmull(A, 30), 0.012, smin_step=0.004)
        p = Dd[:, :3]
        Tt = nrm(np.gradient(p, axis=0))
        up = nrm(np.cross(Tt, X))
        return Sweep(p, np.tile(X, (len(p), 1)), up, Dd[:, 3], Dd[:, 3], Dd[:, 4], Dd[:, 5], p=2.0, name=name)

    def _head(self):
        H = self.H
        Rl = np.stack([X, HEAD_F, HEAD_U])
        self.cranium = Ellipsoid(H(0, 0.12, 0.02), [0.122, 0.15, 0.10], Rl)
        self.jawm = [Ellipsoid(H(s * 0.07, 0.10, -0.04), [0.07, 0.10, 0.068], Rl) for s in (1, -1)]
        self.snout = self._hsweep([(0.15, 0.020, 0.105, 0.085, 0.052), (0.28, 0.008, 0.092, 0.068, 0.045),
                                   (0.41, -0.004, 0.078, 0.054, 0.037), (0.51, -0.010, 0.064, 0.044, 0.032),
                                   (0.565, -0.014, 0.036, 0.028, 0.022)], 'snout')
        self.jaw = self._hsweep([(0.00, -0.070, 0.085, 0.040, 0.052), (0.18, -0.064, 0.082, 0.035, 0.046),
                                 (0.36, -0.056, 0.070, 0.030, 0.036), (0.48, -0.050, 0.056, 0.024, 0.028),
                                 (0.54, -0.048, 0.030, 0.015, 0.015)], 'jaw')
        self.tip = Ellipsoid(H(0, 0.535, -0.010), [0.058, 0.045, 0.040], Rl)
        self.chin = Ellipsoid(H(0, 0.50, -0.06), [0.046, 0.045, 0.026], Rl)
        self.brows = [Ellipsoid(H(s * 0.08, 0.19, 0.068), [0.042, 0.06, 0.026], Rl) for s in (1, -1)]
        # crown: two low temporal ridges framing the top of the skull
        self.crown = [Ellipsoid(H(s * 0.045, 0.07, 0.085), [0.03, 0.12, 0.022], Rl) for s in (1, -1)]
        hl = np.array([[-0.2, -0.3, -0.24], [0.2, 0.78, 0.2]])
        cs = np.array([self.H(a, b, c) for a in hl[:, 0] for b in hl[:, 1] for c in hl[:, 2]])
        self.head_lo, self.head_hi = cs.min(0), cs.max(0)

    def _scutes(self):
        sp = self.spine
        self.knobs = []
        rng = np.random.default_rng(7)
        arcs = sp.arc
        n = len(sp.pts)
        tot = arcs[-1]
        # dorsal midline: from mid-neck back to near the tail tip
        # find arc of the point where the neck reaches z = 1.7 (from the tail end the arc grows toward the head)
        neck_hi = arcs[np.nonzero(sp.pts[:, 2] > 1.7)[0][0]]
        a = 0.55
        while a < neck_hi:
            i = int(np.searchsorted(arcs, a))
            i = min(i, n - 1)
            ru, rx = sp.r[i, 2], sp.r[i, 0]
            s = float(np.clip(ru / 0.5, 0.32, 1.0)) * (0.85 + 0.3 * rng.random())
            T = self.spine_T[i]
            up = sp.up[i]
            h = 0.026 * s
            c = sp.pts[i] + up * (ru - h * 0.5)
            self.knobs.append(Ellipsoid(c, [0.045 * s, 0.09 * s, h], np.stack([X, T, up])))
            a += 0.2 + 0.07 * s + 0.04 * rng.random()

    # -------------------------------------------------------------------------------------------- the field
    def body(self, P, lo=None, hi=None):
        m = 0.2
        d = self.spine.eval(P, lo, hi, m)
        for mu in self.muscles:
            if _hits(mu, lo, hi, m):
                d = smin(d, mu.eval(P), 0.16)
        for f in self.flips.values():
            if len(f.segs(lo, hi, m)):
                d = smin(d, f.eval(P, lo, hi, m), 0.13)
        if lo is None:
            K = range(len(self.knobs))
        else:
            K = np.nonzero(np.all(self.klo <= hi + 0.05, axis=1) & np.all(self.khi >= lo - 0.05, axis=1))[0]
        for i in K:
            d = smin(d, self.knobs[i].eval(P), 0.035)
        return d

    def head(self, P, lo=None, hi=None):
        if lo is not None and not (np.all(self.head_lo <= hi + 0.1) and np.all(self.head_hi >= lo - 0.1)):
            return None
        d = self.cranium.eval(P)
        for e in self.jawm:
            d = smin(d, e.eval(P), 0.045)
        d = smin(d, self.snout.eval(P, lo, hi, 0.06), 0.05)
        d = smin(d, self.jaw.eval(P, lo, hi, 0.06), 0.03)
        d = smin(d, self.tip.eval(P), 0.02)
        d = smin(d, self.chin.eval(P), 0.02)
        for e in self.brows:
            d = smin(d, e.eval(P), 0.025)
        return d

    def raw(self, P, lo=None, hi=None):
        """the skin before the carved details (used to find the surface for them)"""
        d = self.body(P, lo, hi)
        h = self.head(P, lo, hi)
        if h is not None:
            d = smin(d, h, 0.14)
            for b in getattr(self, 'nbumps', []):
                d = smin(d, b.eval(P), 0.008)
        return d

    def sdf(self, P, lo=None, hi=None):
        d = self.raw(P, lo, hi)
        if lo is not None and not (np.all(self.head_lo <= hi + 0.1) and np.all(self.head_hi >= lo - 0.1)):
            return d
        for s in self.sockets:
            d = smax(d, -s.eval(P), 0.006)
        for r in self.lids:
            d = smin(d, r.eval(P), 0.012)
        d = smax(d, -self.groove.eval(P, lo, hi), 0.004)
        for n in self.nholes:
            d = smax(d, -n.eval(P), 0.003)
        return d

    # -------------------------------------------------------------------------------------------- features
    def ray(self, o, dirn, fn=None, tmax=0.5):
        """march from an inside point o along dirn to the surface of fn (default raw)"""
        fn = fn or self.raw
        o = np.asarray(o, float)
        dirn = nrm(dirn)
        ts = np.linspace(0, tmax, 401)
        P = o + ts[:, None] * dirn
        blo, bhi = P.min(0), P.max(0)
        d = fn(P, blo, bhi)
        i = int(np.nonzero(d > 0)[0][0])
        a, b = ts[i - 1], ts[i]
        for _ in range(30):
            m = 0.5 * (a + b)
            if fn((o + m * dirn)[None], blo, bhi)[0] > 0:
                b = m
            else:
                a = m
        return o + 0.5 * (a + b) * dirn

    def _features(self):
        H = self.H
        Rl = np.stack([X, HEAD_F, HEAD_U])
        # eyes: on the sides, a little up, looking out and forward
        self.eyes = []
        self.sockets, self.lids = [], []
        for s in (1, -1):
            dirn = nrm(s * X * 1.0 + HEAD_F * 0.22 + HEAD_U * 0.32)
            S = self.ray(H(0, 0.20, 0.03), dirn)
            E = S - dirn * 0.02
            self.eyes.append((E, dirn, 0.0272))
            self.sockets.append(Ellipsoid(E, [0.0298] * 3))
            e1 = nrm(HEAD_F - (HEAD_F @ dirn) * dirn)
            e2 = np.cross(dirn, e1)
            if e2 @ HEAD_U < 0:
                e2 = -e2
            self.lids.append(Ring(E + dirn * 0.0055 + e2 * 0.0015, e1, e2, dirn, 0.0315, 0.0205, 0.0085))
        # nostrils: raised rims near the snout tip with a slit in each
        self.nbumps, self.nholes, self.nostrils = [], [], []
        for s in (1, -1):
            dirn = nrm(s * X * 0.4 + HEAD_F * 0.25 + HEAD_U * 1.0)
            S = self.ray(H(s * 0.026, 0.50, -0.01), dirn)
            self.nostrils.append((S, dirn))
            self.nbumps.append(Ellipsoid(S - dirn * 0.003, [0.012, 0.018, 0.008], Rl))
        for (S, dirn) in self.nostrils:
            ax = np.stack([nrm(np.cross(HEAD_F, dirn)), HEAD_F, dirn])
            self.nholes.append(Ellipsoid(S + dirn * 0.002, [0.0045, 0.010, 0.010], ax))
        # the mouth line, corner to snout tip to corner, laid on the surface
        def ulip(f):
            return -0.037 - max(0.0, 0.2 - f) * 0.13
        side = []
        for f in np.arange(0.08, 0.47, 0.012):
            side.append(f)
        lipL = [self.ray(H(0, f, ulip(f)), X) for f in side]
        arc = []
        for ph in np.linspace(math.radians(78), 0, 9):
            arc.append(self.ray(H(0, 0.45, ulip(0.5)), X * math.sin(ph) + HEAD_F * math.cos(ph)))
        left = lipL + arc
        right = [p * np.array([-1, 1, 1]) for p in left[::-1]]
        self.lip = np.array(left + right[1:])
        self.groove = Tube(self.lip, 0.0048)
        # teeth: along the front two thirds of the mouth line, upper and lower interlocking
        self.teeth = []
        lp = self.lip
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(lp, axis=0), axis=1))])
        mid = L[-1] / 2
        span = 0.36
        k = 0
        for a in np.arange(mid - span + 0.01, mid + span, 0.026):
            P0 = np.array([np.interp(a, L, lp[:, c]) for c in range(3)])
            # outward = horizontal direction from the head midline
            rel = P0 - self.joint
            fpos = rel @ HEAD_F
            out = nrm(X * np.sign(rel @ X + 1e-9) * abs(rel @ X) + HEAD_F * max(0.0, fpos - 0.45) * 1.2)
            front = 1 - min(1.0, abs(a - mid) / span)
            upper = (k % 2 == 0)
            ln = (0.026 + 0.022 * front) * (1.0 if upper else 0.85)
            if upper:
                base = P0 + HEAD_U * 0.006 - out * 0.007
                tipd = nrm(-HEAD_U * 1.0 + out * 0.32 + HEAD_F * 0.12)
            else:
                base = P0 - HEAD_U * 0.006 - out * 0.007
                tipd = nrm(HEAD_U * 1.0 + out * 0.32 + HEAD_F * 0.12)
            self.teeth.append((base, tipd, ln, 0.0042 + 0.0016 * front))
            k += 1

    # -------------------------------------------------------------------------------------------- labels
    def labels(self, P, cell=0.22, chunk=5000):
        """per point: spine distance + arc, body distance without flippers, each flipper's distance + arc, head
        distance. Points are processed in spatially sorted chunks so every query is culled to its box."""
        P = np.asarray(P, float)
        n = len(P)
        ix = np.floor((P - P.min(0)) / cell).astype(np.int64)
        order = np.lexsort((ix[:, 2], ix[:, 1], ix[:, 0]))
        out = {k: np.zeros(n) for k in ('ds', 'arc', 'dbody', 'dh')}
        for k in self.flips:
            out['d' + k] = np.zeros(n)
            out['a' + k] = np.zeros(n)
        for c0 in range(0, n, chunk):
            I = order[c0:c0 + chunk]
            Q = P[I]
            lo, hi = Q.min(0), Q.max(0)
            ds, arc = self.spine.eval(Q, lo, hi, 0.25, want_arc=True)
            db = ds
            for mu in self.muscles:
                db = smin(db, mu.eval(Q), 0.16)
            out['ds'][I], out['arc'][I], out['dbody'][I] = ds, arc, db
            for k, f in self.flips.items():
                d, a = f.eval(Q, lo, hi, 0.25, want_arc=True)
                out['d' + k][I], out['a' + k][I] = d, a
            out['dh'][I] = self.head(Q)
        return out

    def frame_at(self, arc):
        """spine point, tangent (head-ward), dorsal axis at the given arc lengths"""
        sp = self.spine
        p = np.stack([np.interp(arc, sp.arc, sp.pts[:, c]) for c in range(3)], -1)
        t = np.stack([np.interp(arc, sp.arc, self.spine_T[:, c]) for c in range(3)], -1)
        u = np.stack([np.interp(arc, sp.arc, sp.up[:, c]) for c in range(3)], -1)
        return p, nrm(t), nrm(u)


# ------------------------------------------------------------------------------------------------ surface nets
_EDGES = [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 1), (1, 0, 1)), ((0, 1, 1), (1, 1, 1)),
          ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((0, 0, 1), (0, 1, 1)), ((1, 0, 1), (1, 1, 1)),
          ((0, 0, 0), (0, 0, 1)), ((1, 0, 0), (1, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1))]


def surface_nets(fn, lo, hi, h, B=16, log=print, keep=None):
    """mesh the zero set of fn(P, blo, bhi) inside [lo, hi] at spacing h; only blocks near the surface are sampled.
    keep(P) -> bool mask optionally drops quads whose centre is outside a region. Returns verts (V,3), quads (Q,4)."""
    lo = np.asarray(lo, float)
    hi = np.asarray(hi, float)
    O = lo - h
    O[0] = -math.ceil(-O[0] / h) * h                                 # x = 0 is a sample plane: a mirror-symmetric mesh
    NS = np.ceil((hi - O) / h).astype(int) + 2                        # samples per axis
    NB = np.ceil(NS / B).astype(int)
    # block culling, two levels: super-blocks of 4^3 blocks, then the blocks inside the surviving ones
    SB = 4
    NSB = np.ceil(NB / SB).astype(int)
    si = np.stack(np.meshgrid(*[np.arange(n) for n in NSB], indexing='ij'), -1).reshape(-1, 3)
    sc = O + (si * SB * B + SB * B / 2) * h
    shalf = SB * B * h * 0.5 * math.sqrt(3)
    ds = np.concatenate([fn(sc[c0:c0 + 2000]) for c0 in range(0, len(si), 2000)])
    si = si[np.abs(ds) < shalf * 1.6 + 0.03]
    off = np.stack(np.meshgrid(*[np.arange(SB)] * 3, indexing='ij'), -1).reshape(-1, 3)
    bi = (si[:, None, :] * SB + off[None]).reshape(-1, 3)
    bi = bi[np.all(bi < NB, axis=1)]
    centres = O + (bi * B + B / 2) * h
    half = B * h * 0.5 * math.sqrt(3)
    dc = np.empty(len(bi))
    for c0 in range(0, len(bi), 512):
        cc = centres[c0:c0 + 512]
        dc[c0:c0 + 512] = fn(cc, cc.min(0) - half * 2, cc.max(0) + half * 2)
    cand = bi[np.abs(dc) < half * 1.8 + 0.02]
    log(f'  nets: {len(cand)} of {int(np.prod(NB))} blocks, h={h * 1000:.1f} mm')
    g = np.arange(-1, B + 1)

    def block(bx, by, bz):
        b0 = np.array([bx, by, bz]) * B
        idx = [b0[a] + g for a in range(3)]
        P = O + np.stack(np.meshgrid(idx[0] * h, idx[1] * h, idx[2] * h, indexing='ij'), -1).reshape(-1, 3) * 1.0
        blo, bhi = P.min(0), P.max(0)
        D = fn(P, blo, bhi).reshape(B + 2, B + 2, B + 2)
        ins = D < 0
        if ins.all() or not ins.any():
            return None
        n = B + 1                                                        # cells per axis in this block (with apron)
        sl = lambda o: (slice(o[0], o[0] + n), slice(o[1], o[1] + n), slice(o[2], o[2] + n))
        cnt = np.zeros((n, n, n), np.int8)
        for ox in (0, 1):
            for oy in (0, 1):
                for oz in (0, 1):
                    cnt += ins[sl((ox, oy, oz))]
        mixed = (cnt > 0) & (cnt < 8)
        if not mixed.any():
            return None
        acc = np.zeros((n, n, n, 3))
        num = np.zeros((n, n, n))
        for (o1, o2) in _EDGES:
            Da, Db = D[sl(o1)], D[sl(o2)]
            cr = (Da < 0) != (Db < 0)
            t = np.where(cr, Da / np.where(cr, Da - Db, 1), 0)
            for a in range(3):
                acc[..., a] += np.where(cr, o1[a] + t * (o2[a] - o1[a]), 0)
            num += cr
        ci = np.argwhere(mixed)
        loc = acc[mixed] / num[mixed][:, None]
        gc = ci + (b0 - 1)
        keys = (gc[:, 0].astype(np.int64) * NS[1] + gc[:, 1]) * NS[2] + gc[:, 2]
        pos = O + (gc + loc) * h
        # project onto the zero set (Newton steps along the numerical gradient): no terracing on smooth surfaces
        e = h * 0.35
        for _ in range(2):
            f0 = fn(pos, blo - h, bhi + h)
            gr = np.stack([(fn(pos + e * ax_, blo - h, bhi + h) - f0) / e for ax_ in np.eye(3)], 1)
            g2 = np.maximum((gr * gr).sum(1), 1e-8)
            step = (f0 / g2)[:, None] * gr
            sl_ = np.linalg.norm(step, axis=1)
            step *= np.minimum(1.0, h * 0.9 / np.maximum(sl_, 1e-12))[:, None]
            pos = pos - step
        res_k, res_p, res_q = keys, pos, []
        # quads on sign-changing edges owned by this block
        for a in range(3):
            b_, c_ = (a + 1) % 3, (a + 2) % 3
            s0 = [slice(1, B + 1)] * 3
            s1 = list(s0)
            s1[a] = slice(2, B + 2)
            A0, A1 = ins[tuple(s0)], ins[tuple(s1)]
            ch = A0 != A1
            if not ch.any():
                continue
            e = np.argwhere(ch) + 1                                       # local sample index of the edge start
            flip = ~A0[ch]                                               # outside at the low end -> reversed
            cells = []
            for (db, dc_) in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                c = e.copy()
                c[:, b_] += db
                c[:, c_] += dc_
                g_ = c + (b0 - 1)
                cells.append((g_[:, 0].astype(np.int64) * NS[1] + g_[:, 1]) * NS[2] + g_[:, 2])
            q = np.stack(cells, 1)
            q[flip] = q[flip][:, ::-1]
            res_q.append(q)
        return res_k, res_p, res_q

    keys_all, pos_all, quads_all = [], [], []
    done = set()
    todo = [tuple(int(x) for x in c) for c in cand]
    for rnd in range(6):
        for bb in todo:
            if bb in done or min(bb) < 0 or any(bb[i] >= NB[i] for i in range(3)):
                continue
            done.add(bb)
            r = block(*bb)
            if r is None:
                continue
            keys_all.append(r[0])
            pos_all.append(r[1])
            quads_all.extend(r[2])
        # holes: open edges of the key-space mesh -> evaluate the blocks around them that were skipped
        Qk = np.concatenate(quads_all)
        e = np.concatenate([Qk[:, [0, 1]], Qk[:, [1, 2]], Qk[:, [2, 3]], Qk[:, [3, 0]]])
        e.sort(1)
        ue, cnt = np.unique(e, axis=0, return_counts=True)
        open_k = np.unique(ue[cnt == 1].ravel())
        if len(open_k) == 0:
            break
        gz = open_k % NS[2]
        gy = (open_k // NS[2]) % NS[1]
        gx = open_k // (NS[1] * NS[2])
        bl = np.unique(np.stack([gx // B, gy // B, gz // B], 1), axis=0)
        todo = [tuple(int(x) for x in (b0 + np.array(o))) for b0 in bl for o in np.ndindex(3, 3, 3)]
        todo = [(x - 1, y - 1, z - 1) for (x, y, z) in todo]
        todo = [t for t in set(todo) if t not in done and min(t) >= 0 and all(t[i] < NB[i] for i in range(3))]
        log(f'  nets: {len(open_k)} open-edge cells, round {rnd + 1}: +{len(todo)} blocks')
        if not todo:
            break
    keys = np.concatenate(keys_all)
    pos = np.concatenate(pos_all)
    uk, first = np.unique(keys, return_index=True)
    V = pos[first]
    Q = np.concatenate(quads_all)
    Qi = np.searchsorted(uk, Q)
    ok = (Qi < len(uk)).all(1)
    ok[ok] = (uk[Qi[ok]] == Q[ok]).all(1)
    if (~ok).sum():
        log(f'  nets: {int((~ok).sum())} quads lost a corner (culling)')
    Qi = Qi[ok]
    if keep is not None:
        Qi = Qi[keep(V[Qi].mean(1))]
    used = np.unique(Qi)
    remap = np.full(len(V), -1)
    remap[used] = np.arange(len(used))
    return V[used].astype(np.float32), remap[Qi].astype(np.int32)


def taubin(V, Q, iters=6, lam=0.5, mu=-0.53, w=None):
    """volume-preserving smoothing of a quad mesh (kills surface-nets terracing); w: per-vertex strength 0..1"""
    e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
    e = np.unique(np.sort(e, 1), axis=0)
    deg = np.bincount(e.ravel(), minlength=len(V)).astype(float)[:, None]
    V = V.astype(float).copy()
    for _ in range(iters):
        for f in (lam, mu):
            S = np.zeros_like(V)
            np.add.at(S, e[:, 0], V[e[:, 1]])
            np.add.at(S, e[:, 1], V[e[:, 0]])
            L = S / np.maximum(deg, 1) - V
            V += f * L * (1 if w is None else w[:, None])
    return V.astype(np.float32)


def check_manifold(Q):
    e = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
    e.sort(1)
    _, c = np.unique(e, axis=0, return_counts=True)
    return int((c == 1).sum()), int((c > 2).sum())


def build(out_dir, h_body=0.009, h_head=0.003, log=print, head=True):
    """mesh the whole animal (h_body) and the head at a finer step (h_head, a bake source only) -> two .npz files"""
    import os, time
    t0 = time.time()
    dz = Design()
    log(f'design: {len(dz.spine.pts)} spine samples, {len(dz.knobs)} scutes, {len(dz.teeth)} teeth ({time.time() - t0:.1f}s)')
    lo = np.array([-2.85, -4.2, -1.1])
    hi = np.array([2.85, 4.95, 3.85])
    V, Q = surface_nets(dz.sdf, lo, hi, h_body, log=log)
    V = taubin(V, Q, 2)
    log(f'body: {len(V)} verts, {len(Q)} quads, open/non-manifold edges {check_manifold(Q)} ({time.time() - t0:.0f}s)')
    np.savez_compressed(os.path.join(out_dir, 'nessie_hi.npz'), V=V, Q=Q)
    if not head and os.path.exists(os.path.join(out_dir, 'nessie_head.npz')):
        return dz
    V, Q = surface_nets(dz.sdf, dz.head_lo, dz.head_hi, h_head, log=log)
    V = taubin(V, Q, 2)
    log(f'head: {len(V)} verts, {len(Q)} quads ({time.time() - t0:.0f}s)')
    np.savez_compressed(os.path.join(out_dir, 'nessie_head.npz'), V=V, Q=Q)
    return dz


if __name__ == '__main__':
    import os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, '_build')
    os.makedirs(out, exist_ok=True)
    build(out, *(float(x) for x in sys.argv[1:3]), head='nohead' not in sys.argv)
