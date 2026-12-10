"""r12-buildings: the travel trailer at campsite 4 (trailer() in src/world/reserve/sites.ts): a 1960s "canned ham".

Same frame and numbers as its gable() call: centre on the ground, the hitch end facing +Z, 2.2 m wide, 4.0 m long,
the floor 0.45 m up (the game sets the model on the ground under its centre), the door on the right-hand side
(u = 0.6, 0.7 x 1.7 m), the big window on the front, the long one on the left.
  - the body: a rounded profile (vertical lower front, a raked window panel, the curved roof, the big rear radius)
    extruded across the width; cream above the chrome belt line, red below
  - sides cut for the door, the windows and the wheel wells; chrome fender trim
  - two wheels on a single axle, the A-frame tongue with its coupler, jack, two propane bottles; corner jacks;
    a roof vent; a hood over the front window; tail lights
"""
import math
import numpy as np
import arch, lib
from arch import lin, quad_uv, poly_uv
from lib import T, Ry, Rx, Rz

W, D, F = 2.2, 4.0, 0.45
YB, YT, BELT = 0.38, F + 1.9, 1.2
CREAM = (0.93, 0.9, 0.82)
RED = (0.6, 0.17, 0.13)
CHROME = (0.82, 0.83, 0.84)
WIN_F = (1.38, 1.88)          # the front window, on the raked panel


def bez(a, c, b, n=6):
    a, c, b = (np.array(p, float) for p in (a, c, b))
    return [tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * c + t * t * b) for t in np.linspace(0, 1, n + 1)]


def profile():
    """the body's outline in (z, y), counter-clockwise seen from +x (z to the right, y up)"""
    P = []
    P += [(-1.9, YB), (1.9, YB)]
    P += bez((1.9, YB), (2.0, YB), (2.0, YB + 0.1), 3)[1:]
    P += [(2.0, BELT), (2.0, 1.25)]
    # the raked window panel from (2.0, 1.25) to (1.72, 1.95), with breaks at the window's sill and head
    for y in (WIN_F[0], WIN_F[1], 1.95):
        t = (y - 1.25) / 0.7
        P.append((2.0 - 0.28 * t, y))
    P += bez((1.72, 1.95), (1.56, YT), (1.05, YT), 6)[1:]
    P += [(-1.2, YT)]
    P += bez((-1.2, YT), (-2.0, YT), (-2.0, 1.55), 8)[1:]
    P += [(-2.0, BELT), (-2.0, YB + 0.1)]
    P += bez((-2.0, YB + 0.1), (-2.0, YB), (-1.9, YB), 3)[1:-1]
    # drop repeats
    out = []
    for p in P:
        if not out or abs(out[-1][0] - p[0]) + abs(out[-1][1] - p[1]) > 1e-6:
            out.append((float(p[0]), float(p[1])))
    return out


def span_at(P, y):
    """z extent of the body at height y"""
    zs = []
    n = len(P)
    for i in range(n):
        (z0, y0), (z1, y1) = P[i], P[(i + 1) % n]
        if (y0 - y) * (y1 - y) <= 0 and abs(y1 - y0) > 1e-9:
            zs.append(z0 + (z1 - z0) * (y - y0) / (y1 - y0))
    return min(zs), max(zs)


def side(g, P, sx, holes):
    """one side panel (x = sx * W / 2) in horizontal bands, cut by the holes [(z0, z1, y0, y1)]"""
    x = sx * W / 2
    ys = sorted(set([p[1] for p in P] + [BELT] + [h[2] for h in holes] + [h[3] for h in holes]))
    ys = [y for y in ys if YB - 1e-6 <= y <= YT + 1e-6]
    for a, b in zip(ys[:-1], ys[1:]):
        if b - a < 1e-4:
            continue
        e = 1e-4
        za0, za1 = span_at(P, a + e)
        zb0, zb1 = span_at(P, b - e)
        cuts = sorted([(h[0], h[1]) for h in holes if h[2] < b - 1e-6 and h[3] > a + 1e-6])
        pieces = []
        left = (za0, zb0)
        for c0, c1 in cuts:
            pieces.append((left, (c0, c0)))
            left = (c1, c1)
        pieces.append((left, (za1, zb1)))
        col = lin(CREAM if (a + b) / 2 > BELT else RED)
        with g.tinted(col):
            for (l0, l1), (r0, r1) in pieces:
                if r0 - l0 < 1e-4 and r1 - l1 < 1e-4:
                    continue
                pts = [(x, a, l0), (x, a, r0), (x, b, r1), (x, b, l1)]
                poly_uv(g, 'bld_paint', [np.array(p) for p in pts], want=(sx, 0, 0))


def build():
    g = arch.BGeo()
    P = profile()
    n = len(P)
    A = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n)) / 2
    # ---- the shell round the profile
    for i in range(n):
        (z0, y0), (z1, y1) = P[i], P[(i + 1) % n]
        dz, dy = z1 - z0, y1 - y0
        nrm = (0.0, -dz, dy) if A > 0 else (0.0, dz, -dy)
        col = lin(CREAM if (y0 + y1) / 2 > BELT + 1e-3 else RED)
        xs = [(-W / 2, W / 2)]
        if abs(y0 - WIN_F[0]) < 1e-6 and abs(y1 - WIN_F[1]) < 1e-6:
            xs = [(-W / 2, -0.7), (0.7, W / 2)]
        with g.tinted(col):
            for xa, xb in xs:
                quad_uv(g, 'bld_paint', (xa, y0, z0), (xb, y0, z0), (xb, y1, z1), (xa, y1, z1), want=nrm)
    # ---- the sides
    holes_l = [(-0.8, 0.8, F + 0.8, F + 1.4), (-0.42, 0.42, YB, 0.68)]
    holes_r = [(-0.95, -0.25, F, F + 1.7), (0.55, 1.25, F + 0.85, F + 1.35), (-0.42, 0.42, YB, 0.68)]
    side(g, P, -1, holes_l)
    side(g, P, 1, holes_r)
    # ---- windows (aluminium frames, glass with the painted room, UV 0..1)
    def window(sx, z0, z1, y0, y1):
        x = sx * W / 2
        with g.tinted(lin(CHROME)):
            for (zz0, zz1, yy0, yy1) in ((z0 - 0.05, z1 + 0.05, y0 - 0.05, y0), (z0 - 0.05, z1 + 0.05, y1, y1 + 0.05),
                                         (z0 - 0.05, z0, y0, y1), (z1, z1 + 0.05, y0, y1)):
                g.boxat('bld_metal', x + sx * 0.012, (yy0 + yy1) / 2, (zz0 + zz1) / 2, 0.025, yy1 - yy0, zz1 - zz0)
            g.boxat('bld_metal', x + sx * 0.01, (y0 + y1) / 2, (z0 + z1) / 2, 0.02, y1 - y0, 0.025)
        with g.tinted((0.3, 0.3, 0.3)):
            for (a, b) in (((y0, z0), (y1, z0)), ((y0, z1), (y1, z1))):
                pass
        pts = [(x - sx * 0.03, y0, z0), (x - sx * 0.03, y0, z1), (x - sx * 0.03, y1, z1), (x - sx * 0.03, y1, z0)]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if sx < 0:
            pts = pts[::-1]; uv = uv[::-1]
        g.add('bld_glass', pts, [(0, 1, 2, 3)], uv, smooth=False)
        # reveals
        with g.tinted(lin(CREAM)):
            for a, b, c, d, w in (((x, y0, z0), (x - sx * 0.03, y0, z0), (x - sx * 0.03, y0, z1), (x, y0, z1), (0, 1, 0)),
                                  ((x, y1, z0), (x - sx * 0.03, y1, z0), (x - sx * 0.03, y1, z1), (x, y1, z1), (0, -1, 0)),
                                  ((x, y0, z0), (x - sx * 0.03, y0, z0), (x - sx * 0.03, y1, z0), (x, y1, z0), (0, 0, 1)),
                                  ((x, y0, z1), (x - sx * 0.03, y0, z1), (x - sx * 0.03, y1, z1), (x, y1, z1), (0, 0, -1))):
                quad_uv(g, 'bld_paint', a, b, c, d, want=w)
    window(-1, -0.8, 0.8, F + 0.8, F + 1.4)
    window(1, 0.55, 1.25, F + 0.85, F + 1.35)
    # the front window on the raked panel: glass set in, a chrome frame, a hood over it
    t0, t1 = (WIN_F[0] - 1.25) / 0.7, (WIN_F[1] - 1.25) / 0.7
    za, zb = 2.0 - 0.28 * t0, 2.0 - 0.28 * t1
    nrm = np.array([0, 0.28, 0.7]); nrm /= np.linalg.norm(nrm)
    inset = -nrm * 0.03
    pa, pb = np.array([0, WIN_F[0], za]), np.array([0, WIN_F[1], zb])
    g.add('bld_glass', [tuple(np.array([-0.7, 0, 0]) + pa + inset), tuple(np.array([0.7, 0, 0]) + pa + inset),
                        tuple(np.array([0.7, 0, 0]) + pb + inset), tuple(np.array([-0.7, 0, 0]) + pb + inset)], [(0, 1, 2, 3)],
          [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    with g.tinted(lin(CHROME)):
        for p in (pa, pb):
            m, L = lib.along(np.array([-0.75, p[1], p[2]]) + nrm * 0.01, np.array([0.75, p[1], p[2]]) + nrm * 0.01)
            with g.at(m @ T(L / 2, 0, 0)):
                g.box('bld_metal', L, 0.04, 0.04, grain='x')
        for xx in (-0.72, 0.0, 0.72):
            m, L = lib.along(np.array([xx, pa[1], pa[2]]) + nrm * 0.01, np.array([xx, pb[1], pb[2]]) + nrm * 0.01)
            with g.at(m @ T(L / 2, 0, 0)):
                g.box('bld_metal', L, 0.035, 0.035, grain='x')
        # the hood: an aluminium visor over the front window
        hz, hy = pb[2] + 0.02, pb[1] + 0.06
        quad_uv(g, 'bld_metal', (-0.85, hy, hz), (0.85, hy, hz), (0.85, hy - 0.12, hz + 0.32), (-0.85, hy - 0.12, hz + 0.32), want=(0, 1, 0.3))
        quad_uv(g, 'bld_metal', (-0.85, hy - 0.12, hz + 0.32), (0.85, hy - 0.12, hz + 0.32), (0.85, hy, hz), (-0.85, hy, hz), want=(0, -1, -0.3))
    # reveals of the front window opening (sides of the cut)
    with g.tinted(lin(CREAM)):
        for xx, w in ((-0.7, (1, 0, 0)), (0.7, (-1, 0, 0))):
            quad_uv(g, 'bld_paint', (xx, pa[1], pa[2]), (xx, pb[1], pb[2]), tuple(np.array([xx, pb[1], pb[2]]) + inset), tuple(np.array([xx, pa[1], pa[2]]) + inset), want=w)
    # ---- the belt line: a chrome strip all round
    with g.tinted(lin(CHROME)):
        z0, z1 = span_at(P, BELT)
        for sx in (-1, 1):
            g.boxat('bld_metal', sx * (W / 2 + 0.008), BELT, (z0 + z1) / 2, 0.016, 0.035, z1 - z0)
        for zz in (z0, z1):
            g.boxat('bld_metal', 0, BELT, zz + (0.008 if zz > 0 else -0.008), W + 0.03, 0.035, 0.016)
        # the drip rail along the roof edges
        za_, zb_ = span_at(P, YT - 0.06)
        for sx in (-1, 1):
            g.boxat('bld_metal', sx * (W / 2 + 0.01), YT - 0.06, (za_ + zb_) / 2, 0.02, 0.025, zb_ - za_)
    # ---- the door: jambs (the leaf is its own node), a folding step
    d = {'i': 0, 'x': W / 2 - 0.1, 'y': F, 'z': -0.25, 'ry': math.pi / 2, 'w': 0.7, 'h': 1.7, 'side': 'r', 'style': 'solid', 'moon': False}
    with g.tinted(lin(CREAM)):
        for zz, w in ((-0.25, (0, 0, -1)), (-0.95, (0, 0, 1))):
            quad_uv(g, 'bld_paint', (W / 2, F, zz), (W / 2 - 0.12, F, zz), (W / 2 - 0.12, F + 1.7, zz), (W / 2, F + 1.7, zz), want=w)
        quad_uv(g, 'bld_paint', (W / 2, F + 1.7, -0.95), (W / 2 - 0.12, F + 1.7, -0.95), (W / 2 - 0.12, F + 1.7, -0.25), (W / 2, F + 1.7, -0.25), want=(0, -1, 0))
    with g.tinted(lin(CHROME)):
        for zz in (-0.25, -0.95):
            g.boxat('bld_metal', W / 2 + 0.01, F + 0.85, zz + (0.02 if zz < -0.5 else -0.02), 0.02, 1.75, 0.04)
        g.boxat('bld_metal', W / 2 + 0.01, F + 1.72, -0.6, 0.02, 0.04, 0.78)
        g.boxat('bld_metal', W / 2 + 0.01, F + 0.005, -0.6, 0.03, 0.02, 0.74)
        g.boxat('bld_metal', W / 2 + 0.22, 0.22, -0.6, 0.36, 0.03, 0.6)
        for zz in (-0.86, -0.34):
            g.tube('bld_metal', [(W / 2 + 0.38, 0.22, zz), (W / 2 + 0.02, 0.4, zz)], 0.012, seg=5)
    with g.tinted((0.2, 0.18, 0.16)):
        quad_uv(g, 'bld_dark', (W / 2 - 0.12, F, -0.95), (W / 2 - 0.12, F, -0.25), (W / 2 - 0.12, F + 1.7, -0.25), (W / 2 - 0.12, F + 1.7, -0.95), want=(1, 0, 0))
    # ---- wheel wells, fender trim, the wheels
    for sx in (-1, 1):
        x = sx * W / 2
        with g.tinted((0.12, 0.11, 0.1)):
            quad_uv(g, 'bld_dark', (x - sx * 0.3, YB, -0.42), (x - sx * 0.3, YB, 0.42), (x - sx * 0.3, 0.68, 0.42), (x - sx * 0.3, 0.68, -0.42), want=(sx, 0, 0))
            quad_uv(g, 'bld_dark', (x, 0.68, -0.42), (x - sx * 0.3, 0.68, -0.42), (x - sx * 0.3, 0.68, 0.42), (x, 0.68, 0.42), want=(0, -1, 0))
        with g.tinted(lin(CHROME)):
            arc = [(x + sx * 0.01, YB + 0.29 * math.sin(a) * 1.0 + 0.0, -0.44 * math.cos(a)) for a in np.linspace(0, math.pi, 9)]
            arc = [(px, max(py, YB), pz) for px, py, pz in arc]
            g.tube('bld_metal', [(x + sx * 0.01, YB, -0.44), (x + sx * 0.01, 0.7, -0.44), (x + sx * 0.01, 0.7, 0.44), (x + sx * 0.01, YB, 0.44)], 0.018, seg=5)
        with g.at(T(sx * (W / 2 - 0.15), 0.3, 0.0) @ Rz(math.pi / 2)):
            with g.tinted((0.06, 0.06, 0.06)):
                g.lathe('bld_dark', [(0.0, -0.085), (0.19, -0.085), (0.27, -0.085), (0.3, -0.05), (0.3, 0.05), (0.27, 0.085), (0.19, 0.085), (0.0, 0.085)], seg=14)
            with g.tinted(lin(CHROME)):
                sgn = -1 if sx > 0 else 1
                g.lathe('bld_metal', [(0.0, sgn * 0.11), (0.08, sgn * 0.1), (0.15, sgn * 0.087)][::(1 if sgn < 0 else -1)], seg=12)
    # the axle and the frame rails under the floor
    with g.tinted((0.15, 0.15, 0.15)):
        g.boxat('bld_metal', 0, 0.3, 0, W - 0.3, 0.06, 0.06)
        for sx in (-1, 1):
            g.boxat('bld_metal', sx * 0.6, YB - 0.05, 0, 0.08, 0.1, D - 0.3)
    # ---- the tongue: an A-frame, the coupler, a jack, two propane bottles, a battery box
    with g.tinted((0.15, 0.15, 0.15)):
        for sx in (-1, 1):
            m, L = lib.along(np.array([sx * 0.6, YB - 0.05, 1.8]), np.array([0, 0.42, 3.05]))
            with g.at(m @ T(L / 2, 0, 0)):
                g.box('bld_metal', L, 0.1, 0.06, grain='x')
        g.boxat('bld_metal', 0, 0.44, 3.1, 0.12, 0.1, 0.3)
        with g.at(T(0, 0.02, 2.75)):
            g.lathe('bld_metal', [(0.0, 0.0), (0.1, 0.0), (0.1, 0.03), (0.035, 0.03), (0.035, 0.5), (0.05, 0.5), (0.05, 0.75), (0.0, 0.75)], seg=8)
        g.boxat('bld_metal', 0.12, 0.7, 2.75, 0.2, 0.03, 0.03)
    with g.tinted((0.9, 0.9, 0.88)):
        for sx in (-1, 1):
            with g.at(T(sx * 0.2, 0.42, 2.2)):
                g.lathe('bld_metal', [(0.0, 0.0), (0.13, 0.0), (0.15, 0.05), (0.15, 0.42), (0.12, 0.5), (0.04, 0.52), (0.04, 0.6), (0.0, 0.6)], seg=12)
    with g.tinted((0.1, 0.1, 0.1)):
        g.boxat('bld_metal', 0, 0.48, 2.55, 0.3, 0.2, 0.18)
    # corner jacks
    with g.tinted((0.2, 0.2, 0.2)):
        for sx in (-1, 1):
            for zz in (-1.6, 1.6):
                g.tube('bld_metal', [(sx * 0.6, YB - 0.05, zz), (sx * 0.6, 0.02, zz)], 0.025, seg=5)
                g.boxat('bld_metal', sx * 0.6, 0.01, zz, 0.16, 0.02, 0.16)
    # roof vent, tail lights, a licence plate bracket (blank)
    with g.tinted((0.85, 0.85, 0.82)):
        g.boxat('bld_metal', 0, YT + 0.04, -0.5, 0.4, 0.08, 0.4)
        g.boxat('bld_metal', 0, YT + 0.1, -0.5, 0.34, 0.05, 0.34)
    with g.tinted((0.7, 0.08, 0.06)):
        for sx in (-1, 1):
            g.boxat('bld_paint', sx * 0.85, 0.62, -2.01, 0.14, 0.08, 0.03)
    return g, d
