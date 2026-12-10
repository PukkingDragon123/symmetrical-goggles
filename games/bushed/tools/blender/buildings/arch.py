"""r12-buildings: realistic rural Canadian / Quebec building shells, generated from a spec that mirrors the game's
gable() options (src/world/reserve/kit.ts), so door hinges, colliders and anchors in the game line up with the model.

Building local frame (game space, metres): origin on the ground line at the footprint centre, +Y up, the front (gable
end) facing +Z, width W along X, depth D along Z, F = floor height, E = eave (top of wall) height, ridge R.
Each wall has its own frame (u along the wall seen from outside, y up, n outward from the wall's outer plane).

Assemblies: lap siding (real lapped courses), saddle-notched round logs with chinking, board-and-batten, concrete
block, brick; poured or fieldstone foundations; double-hung windows (casing, drip cap, sloped sill with horns, two
sashes, check rail, muntins) and panelled or plank doors in jambs with casings and thresholds; roofs with rafter
thickness, fascia, soffit, rake boards, drip edge, ridge cap, gutters and downspouts; porches (framed deck, posts,
beam, shed roof, railings with balusters, stairs); chimneys (corbelled brick or fieldstone with crown and flashing)
and stovepipes. Weathering lives in the vertex colours (splash zone, eave shadow, per-board tone).
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cabin'))
import lib  # noqa: E402
from lib import T, Ry, Rx, Rz, Rng, along  # noqa: E402

lib.LOW = False
TAU = math.tau

# material -> metres per texture repeat (u, v). The game's bmats.ts uses the same textures at repeat 1.
TILES = {
    'bld_paint': (1.2, 1.2), 'bld_shingle': (2.0, 2.0), 'bld_shake': (1.6, 1.6), 'bld_corr': (1.8, 1.8),
    'bld_corr_rust': (1.8, 1.8), 'bld_log': (0.9, 2.4), 'bld_endgrain': (1.0, 1.0), 'bld_block': (1.6, 1.6),
    'bld_concrete': (2.0, 2.0), 'bld_stone': (1.6, 1.6), 'bld_brick': (1.4, 1.4), 'bld_deck': (1.6, 1.6),
    'bld_board': (1.4, 1.4), 'bld_door': (1.0, 1.0), 'bld_metal': (0.8, 0.8), 'bld_stain': (1.6, 1.6),
    'bld_glass': (1.0, 1.0), 'bld_dark': (1.0, 1.0), 'bld_chink': (0.6, 0.6), 'bld_black': (1.0, 1.0),
}
lib.TILE.update(TILES)
ORDER = list(TILES)

WHITE = (0.92, 0.91, 0.88)


def lin(c):
    """sRGB 0..1 (or 0..255 hex int) to linear"""
    if isinstance(c, int):
        c = ((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


class BGeo(lib.Geo):
    """the cabin writer plus weathering: vertex colours are multiplied by aofn(world points) when one is set"""

    def __init__(self):
        super().__init__()
        self.node = 'shell'
        self.aofn = None

    def add(self, mat, V, F, UV, C=None, smooth=True, M=None):
        if self.aofn is not None and mat not in ('bld_glass', 'bld_dark', 'bld_black'):
            Vw = np.asarray(V, float).reshape(-1, 3)
            MM = self.stack[-1] if M is None else M
            Vw = Vw @ MM[:3, :3].T + MM[:3, 3]
            if C is None:
                C = np.tile(np.asarray(self.tint, float), (len(Vw), 1))
            C = np.asarray(C, float).reshape(-1, 3) * self.aofn(Vw, mat)[:, None]
        super().add(mat, V, F, UV, C=C, smooth=smooth, M=M)


# ---------------------------------------------------------------------------------------------- helpers
def wall_frame(sp, side):
    W, D = sp['w'], sp['d']
    if side == 'f':
        return T(0, 0, D / 2), W
    if side == 'b':
        return T(0, 0, -D / 2) @ Ry(math.pi), W
    if side == 'r':
        return T(W / 2, 0, 0) @ Ry(math.pi / 2), D
    return T(-W / 2, 0, 0) @ Ry(-math.pi / 2), D


def holes_of(sp, side):
    F = sp.get('found', 0.45)
    out = []
    for p in sp.get('open', []):
        if p['side'] != side:
            continue
        door = bool(p.get('door'))
        w = p.get('w', 0.95 if door else 1.0)
        y0 = F + p.get('y0', 0 if door else 0.95)
        h = p.get('h', 2.05 if door else 1.15)
        out.append({'u0': p['x'] - w / 2, 'u1': p['x'] + w / 2, 'y0': y0, 'y1': y0 + h, 'door': door, 'p': p})
    return out


def spans(u0, u1, y0, y1, holes, pad=0.0):
    """the parts of [u0, u1] at heights [y0, y1] not cut by any opening"""
    segs = [(u0, u1)]
    for h in holes:
        if h['y1'] <= y0 + 1e-4 or h['y0'] >= y1 - 1e-4:
            continue
        a, b = h['u0'] - pad, h['u1'] + pad
        nxt = []
        for s0, s1 in segs:
            if a > s0: nxt.append((s0, min(a, s1)))
            if b < s1: nxt.append((max(b, s0), s1))
        segs = nxt
    return [(a, b) for a, b in segs if b - a > 0.01]


def quad_uv(g, mat, a, b, c, d, scale=1.0, want=None):
    """a planar quad with UVs from its own plane (metres / tile); `want`: the outward normal it must face"""
    a, b, c, d = (np.asarray(v, float) for v in (a, b, c, d))
    if want is not None and np.dot(np.cross(b - a, d - a), np.asarray(want, float)) < 0:
        a, b, c, d = b, a, d, c
    ex = b - a; L = np.linalg.norm(ex); ex = ex / max(L, 1e-9)
    nn = np.cross(ex, d - a); ey = np.cross(nn, ex); ey = ey / max(np.linalg.norm(ey), 1e-9)
    tu, tv = lib.TILE.get(mat, (1, 1))
    uv = [((np.dot(p - a, ex)) * scale / tu, (np.dot(p - a, ey)) * scale / tv) for p in (a, b, c, d)]
    g.add(mat, [a, b, c, d], [(0, 1, 2, 3)], uv, smooth=False)


def poly_uv(g, mat, pts, origin=None, ex=None, ey=None, want=None):
    pts = [np.asarray(p, float) for p in pts]
    if want is not None:
        nn = np.zeros(3)
        for i in range(len(pts)):
            nn += np.cross(pts[i], pts[(i + 1) % len(pts)])
        if np.dot(nn, np.asarray(want, float)) < 0:
            pts = pts[::-1]
    o = pts[0] if origin is None else np.asarray(origin, float)
    if ex is None:
        ex = pts[1] - pts[0]; ex = ex / np.linalg.norm(ex)
        nn = np.cross(ex, pts[2] - pts[0]); ey = np.cross(nn, ex); ey = ey / np.linalg.norm(ey)
    tu, tv = lib.TILE.get(mat, (1, 1))
    uv = [(np.dot(p - o, ex) / tu, np.dot(p - o, ey) / tv) for p in pts]
    g.add(mat, pts, [tuple(range(len(pts)))], uv, smooth=False)


def rect_wall(g, mat, u0, u1, y0, y1, n=0.0, holes=(), top=None):
    """a flat wall face (n = offset) between u0..u1, y0..y1 with rectangular holes; top(u) optionally clips the top
    (gable rakes). Split into bands at hole edges; each band into spans."""
    ys = sorted(set([y0, y1] + [h['y0'] for h in holes if y0 < h['y0'] < y1] + [h['y1'] for h in holes if y0 < h['y1'] < y1]))
    tu, tv = lib.TILE.get(mat, (1, 1))
    for i in range(len(ys) - 1):
        a, b = ys[i], ys[i + 1]
        for s0, s1 in spans(u0, u1, a, b, holes):
            pts = [(s0, a, n), (s1, a, n), (s1, b, n), (s0, b, n)]
            g.add(mat, pts, [(0, 1, 2, 3)], [(p[0] / tu, p[1] / tv) for p in pts], smooth=False)


def gable_tri(g, mat, L, E, R, n=0.0, inset=0.0):
    pts = [(-L / 2 + inset, E, n), (L / 2 - inset, E, n), (0, R - inset * 0.8, n)]
    tu, tv = lib.TILE.get(mat, (1, 1))
    g.add(mat, pts, [(0, 1, 2)], [(p[0] / tu, p[1] / tv) for p in pts], smooth=False)


# ---------------------------------------------------------------------------------------------- building
class Building:
    def __init__(self, sp, seed=1):
        self.sp = sp
        self.rng = Rng(seed)
        self.g = BGeo()
        self.W, self.D, self.E = sp['w'], sp['d'], sp['e']
        self.F = sp.get('found', 0.45)
        self.shed = sp.get('shed', False)
        self.pitch = sp.get('pitch', 0.55)
        # hip: a hipped roof, ridge along x (a long low building such as a motel strip); no gable triangles
        self.hip = sp.get('hip', False) and not self.shed
        self.R = self.E if self.shed else self.E + ((self.D if self.hip else self.W) / 2) * self.pitch
        self.ov = sp.get('ov', 0.45)
        self.wall_c = lin(sp.get('wall_c', (0.9, 0.9, 0.88)))
        self.trim_c = lin(sp.get('trim_c', WHITE))
        self.doors = []
        self.cols = []  # extra colliders (porch decks, steps, stoops) in building-local space: centre, half sizes, ry
        self.T = 0.16  # wall thickness
        self.g.aofn = self.weather

    def col(self, M, cx, cy, cz, hx, hy, hz):
        """a box collider given in the frame M (a wall frame or identity), stored in building-local space"""
        c = M @ np.array([cx, cy, cz, 1.0])
        ry = math.atan2(M[0, 2], M[0, 0])
        self.cols.append({'c': [round(float(c[0]), 3), round(float(c[1]), 3), round(float(c[2]), 3)], 'h': [hx, hy, hz], 'ry': round(ry, 4)})

    # ----------------------------------------------------------------------------- weathering
    def weather(self, Vw, mat):
        y = Vw[:, 1]
        F, E = self.F, self.E
        k = np.ones(len(y))
        # splash zone and grime at the foot of the walls
        k *= 1 - 0.22 * np.clip(1 - (y - min(F, 0.3)) / 0.7, 0, 1)
        # eave shadow: the top of the wall under the soffit
        if mat not in ('bld_shingle', 'bld_shake', 'bld_corr', 'bld_corr_rust'):
            r = np.hypot(Vw[:, 0] / (self.W / 2 + 1e-6), Vw[:, 2] / (self.D / 2 + 1e-6))
            under = (y > E - 0.6) & (y < E + 0.05) & (r < 1.6)
            k[under] *= 1 - 0.16 * np.clip((y[under] - (E - 0.6)) / 0.6, 0, 1)
        else:
            # roofs: darker, mossier toward the eaves
            k *= 0.86 + 0.14 * np.clip((y - E) / max(self.R - E, 0.5), 0, 1)
        return k

    # ----------------------------------------------------------------------------- walls
    def walls(self):
        kind = self.sp.get('wall', 'clap')
        for side in ('f', 'b', 'l', 'r'):
            M, L = wall_frame(self.sp, side)
            holes = holes_of(self.sp, side)
            if self.sp.get('attic') and side in ('f', 'b') and not self.shed:
                aw = self.sp['attic']
                holes = holes + [{'u0': -aw / 2, 'u1': aw / 2, 'y0': self.E + 0.25, 'y1': self.E + 0.25 + aw * 1.25, 'door': False, 'p': {'attic': True}}]
            with self.g.at(M):
                if kind == 'log':
                    self.log_wall(side, L, holes)
                elif kind == 'clap':
                    self.lap_wall(side, L, holes, self.F, self.E, 'bld_paint', self.wall_c)
                    self.gable_fill(side, L, holes, 'lap')
                elif kind == 'stain':
                    self.lap_wall(side, L, holes, self.F, self.E, 'bld_stain', self.wall_c, exp=0.2)
                    self.gable_fill(side, L, holes, 'stainlap')
                elif kind == 'board':
                    self.board_wall(side, L, holes, self.F - 0.05, self.E)
                    self.gable_fill(side, L, holes, 'board')
                elif kind in ('block', 'brick'):
                    mat = 'bld_block' if kind == 'block' else 'bld_brick'
                    with self.g.tinted(lin(self.sp.get('wall_c', (0.95, 0.95, 0.93)))):
                        rect_wall(self.g, mat, -L / 2, L / 2, self.F - 0.02, self.E, 0.0, holes)
                    self.gable_fill(side, L, holes, 'board' if kind == 'block' else 'lap')
                self.inner(side, L, holes)
                for h in holes:
                    if h['door']:
                        self.door_open(side, M, h)
                    else:
                        self.window(h, kind)
                if kind in ('clap', 'stain', 'board'):
                    self.corner_boards(L)

    def inner(self, side, L, holes):
        """the inside face of the wall (dim plaster) so an open door or a window shows a room, not the sky"""
        t = self.T
        with self.g.tinted((0.5, 0.45, 0.4)):
            pts_h = [dict(h) for h in holes]
            for h in pts_h:
                h['u0'], h['u1'] = -h['u1'], -h['u0']
            with self.g.at(Ry(math.pi) @ T(0, 0, t)):
                rect_wall(self.g, 'bld_dark', -L / 2 + t, L / 2 - t, self.F, min(self.E, self.F + 2.5), 0.0, pts_h)

    def lap_wall(self, side, L, holes, y0, y1, mat, col, exp=0.17, u0=None, u1=None):
        g = self.g
        u0 = -L / 2 if u0 is None else u0
        u1 = L / 2 if u1 is None else u1
        y = y0 + 0.05
        k = 0
        tu, tv = lib.TILE.get(mat, (1, 1))
        while y < y1 - 0.02:
            yt = min(y + exp, y1)
            tone = 1 + 0.035 * self.rng.u(-1, 1)
            c = tuple(v * tone for v in col)
            for s0, s1 in spans(u0, u1, y, yt, holes):
                nb, nt = 0.03, 0.008
                # the board face, tilted out at the bottom, and its lower lip
                pts = [(s0, y, nb), (s1, y, nb), (s1, yt, nt), (s0, yt, nt)]
                vo = (k * 0.37) % 1.0
                uv = [(p[0] / tu, vo + (p[1] - y) / tv) for p in pts]
                with g.tinted(c):
                    g.add(mat, pts, [(0, 1, 2, 3)], uv, smooth=False)
                    lip = [(s0, y, 0.0), (s1, y, 0.0), (s1, y, nb), (s0, y, nb)]
                    g.add(mat, lip, [(0, 1, 2, 3)], [(p[0] / tu, vo + p[2] / tv) for p in lip], smooth=False)
            y = yt
            k += 1
        # a skirt board (water table) at the bottom
        with g.tinted(self.trim_c):
            for s0, s1 in spans(u0, u1, y0 - 0.12, y0 + 0.05, holes):
                g.boxat('bld_paint', (s0 + s1) / 2, y0 - 0.03, 0.02, s1 - s0, 0.17, 0.04, grain='x')

    def board_wall(self, side, L, holes, y0, y1, top=None):
        g = self.g
        with g.tinted(lin(self.sp.get('wall_c', (0.85, 0.82, 0.78)))):
            rect_wall(g, 'bld_board', -L / 2, L / 2, y0, y1, 0.0, holes)
            # battens over the board joints
            u = -L / 2 + 0.3
            while u < L / 2 - 0.1:
                for a, b in self._vspans(u, y0, y1, holes):
                    g.boxat('bld_board', u, (a + b) / 2, 0.012, 0.055, b - a, 0.024, grain='y')
                u += 0.3

    def _vspans(self, u, y0, y1, holes):
        segs = [(y0, y1)]
        for h in holes:
            if h['u0'] - 0.04 < u < h['u1'] + 0.04:
                nxt = []
                for a, b in segs:
                    if h['y0'] - 0.1 > a: nxt.append((a, min(h['y0'] - 0.1, b)))
                    if h['y1'] + 0.12 < b: nxt.append((max(h['y1'] + 0.12, a), b))
                segs = nxt
        return [(a, b) for a, b in segs if b - a > 0.05]

    def gable_fill(self, side, L, holes, how):
        """the gable triangle over the front and back walls"""
        if self.hip:
            return
        if self.shed or side not in ('f', 'b'):
            if self.shed and side in ('l', 'r'):
                self.shed_side_fill(side, L, how)
            return
        g, E, R = self.g, self.E, self.R
        mat = {'lap': 'bld_paint', 'stainlap': 'bld_stain', 'board': 'bld_board', 'shake': 'bld_shake'}.get(how, 'bld_stain')
        col = self.wall_c if how in ('lap', 'stainlap') and self.sp.get('wall') != 'log' else lin(self.sp.get('gable_c', (0.62, 0.5, 0.38)))
        if how in ('lap', 'stainlap'):
            y = E
            k = 0
            exp = 0.17 if how == 'lap' else 0.2
            tu, tv = lib.TILE.get(mat, (1, 1))
            while y < R - 0.05:
                yt = min(y + exp, R)
                half0 = (L / 2) * (R - y) / (R - E)
                half1 = (L / 2) * (R - yt) / (R - E)
                for s0, s1 in spans(-half0, half0, y, yt, holes):
                    a0, a1 = max(s0, -half0), min(s1, half0)
                    b0 = max(s0, -half1) if s0 > -half0 + 1e-6 else -half1
                    b1 = min(s1, half1) if s1 < half0 - 1e-6 else half1
                    if a1 - a0 < 0.02:
                        continue
                    pts = [(a0, y, 0.03), (a1, y, 0.03), (b1, yt, 0.008), (b0, yt, 0.008)]
                    vo = (k * 0.41) % 1
                    with g.tinted(tuple(v * (1 + 0.03 * self.rng.u(-1, 1)) for v in col)):
                        g.add(mat, pts, [(0, 1, 2, 3)], [(p[0] / tu, vo + (p[1] - y) / tv) for p in pts], smooth=False)
                        lip = [(a0, y, 0.0), (a1, y, 0.0), (a1, y, 0.03), (a0, y, 0.03)]
                        g.add(mat, lip, [(0, 1, 2, 3)], [(p[0] / tu, p[2] / tv) for p in lip], smooth=False)
                y = yt
                k += 1
        else:
            with g.tinted(col):
                gable_tri(g, mat, L, E, R, 0.0)
                if how == 'board':
                    u = -L / 2 + 0.3
                    while u < L / 2 - 0.1:
                        top = R - (R - E) * abs(u) / (L / 2)
                        segs = self._vspans(u, E, top - 0.05, holes)
                        for a, b in segs:
                            g.boxat('bld_board', u, (a + b) / 2, 0.012, 0.055, b - a, 0.024, grain='y')
                        u += 0.3
        # the gable's inside (dark)
        with g.tinted((0.4, 0.36, 0.32)):
            with g.at(Ry(math.pi) @ T(0, 0, self.T)):
                gable_tri(g, 'bld_dark', L - 2 * self.T, E, R - 0.1, 0.0)

    def shed_side_fill(self, side, L, how):
        """a shed roof's sloped side walls above the eave line (front high, back low)"""
        g = self.g
        rise_f, drop_b = self.sp.get('shed_hi', 0.45), self.sp.get('shed_lo', -0.3)
        E = self.E
        # u runs -L/2..L/2; on the left wall u = +z (front at +L/2), on the right u = -z (front at -L/2)
        uf = L / 2 if side == 'l' else -L / 2
        ub = -uf
        mat = 'bld_board' if how == 'board' else ('bld_paint' if how == 'lap' else 'bld_stain')
        col = self.wall_c if how != 'log' else lin((0.62, 0.5, 0.38))
        with g.tinted(col):
            pts = [(ub, E, 0.0), (uf, E, 0.0), (uf, E + rise_f, 0.0), (ub, E + drop_b if drop_b > 0 else E + 0.001, 0.0)]
            if uf < ub:
                pts = [pts[1], pts[0], pts[3], pts[2]]
            poly_uv(g, mat, pts, origin=(0, 0, 0), ex=np.array([1.0, 0, 0]), ey=np.array([0, 1.0, 0]), want=(0, 0, 1))

    def corner_boards(self, L):
        g = self.g
        top = self.E
        with g.tinted(self.trim_c):
            for s in (-1, 1):
                # each wall carries the board on its right end, lapped over the neighbour's
                g.boxat('bld_paint', s * (L / 2 - 0.05), (self.F - 0.1 + top) / 2, 0.045, 0.11, top - self.F + 0.12, 0.03, grain='y')
                g.boxat('bld_paint', s * (L / 2 + 0.017), (self.F - 0.1 + top) / 2, -0.03, 0.03, top - self.F + 0.12, 0.11, grain='y')

    # ----------------------------------------------------------------------------- logs
    def log_wall(self, side, L, holes):
        """round logs, saddle-notched at the corners (ends run 0.32 m past), chinked; gables in stained boards"""
        g = self.g
        r = self.sp.get('log_r', 0.15)
        step = r * 1.78
        half = side in ('l', 'r')
        y = self.F + r * (0.95 if not half else 0.95 + 0.89)
        k = 0
        ext = 0.32
        while y < self.E - r * 0.5:
            rr = r * self.rng.u(0.92, 1.07)
            segs = spans(-L / 2 - ext, L / 2 + ext, y - rr * 0.8, y + rr * 0.8, holes, pad=0.0)
            for s0, s1 in segs:
                seed = self.rng.i(0, 9999)
                tone = 1 + 0.08 * self.rng.u(-1, 1)
                c = (0.9 * tone, 0.85 * tone, 0.78 * tone)
                with g.at(T(s0, y, -rr * 0.82)):
                    with g.tinted(c):
                        g.log('bld_log', s1 - s0, rr, seed=seed, seg=11, ring=0.45, taper=0.05, lump=0.025, bow=0.012,
                              capmat='bld_endgrain', capA=True, capB=True, capuv=(0.0, 0.0, 1.0, 1.0), uvo=(0.0, self.rng.u(0, 3)))
            # chinking between this log and the next
            for s0, s1 in spans(-L / 2 + 0.05, L / 2 - 0.05, y, y + step, holes):
                with g.tinted((0.78, 0.74, 0.68)):
                    g.boxat('bld_chink', (s0 + s1) / 2, y + step / 2, -0.07, s1 - s0, 0.07, 0.1, grain='x')
            y += step
            k += 1
        # the plate log under the roof (always full length)
        with g.at(T(-L / 2 - ext, self.E - r * 0.6, -r * 0.82)):
            with g.tinted((0.88, 0.82, 0.75)):
                g.log('bld_log', L + 2 * ext, r * 1.02, seed=k * 31 + 7, seg=11, ring=0.45, capmat='bld_endgrain', capuv=(0, 0, 1, 1))
        # a flat inside for the dark interior
        if side in ('f', 'b'):
            self.gable_fill(side, L, holes, self.sp.get('gable', 'stainlap'))
        elif self.shed:
            self.shed_side_fill(side, L, 'log')

    # ----------------------------------------------------------------------------- openings
    def window(self, h, kind):
        g = self.g
        u0, u1, y0, y1 = h['u0'], h['u1'], h['y0'], h['y1']
        t = self.T
        out = 0.03 if kind in ('clap', 'stain', 'board') else 0.0
        trim = self.trim_c
        mat_t = 'bld_paint'
        w, hh = u1 - u0, y1 - y0
        cw = 0.09
        with g.tinted(trim):
            # jambs / head / stool lining the opening through the wall
            for a, b, c, d in (((u0, y0, out), (u0, y0, -t), (u0, y1, -t), (u0, y1, out)),
                               ((u1, y0, -t), (u1, y0, out), (u1, y1, out), (u1, y1, -t)),
                               ((u0, y1, out), (u0, y1, -t), (u1, y1, -t), (u1, y1, out))):
                quad_uv(g, mat_t, a, b, c, d)
            if kind not in ('log',):
                # casing proud of the siding, a drip cap on the head
                g.boxat(mat_t, (u0 + u1) / 2, y1 + cw / 2, out + 0.012, w + 2 * cw, cw, 0.025, grain='x')
                g.boxat('bld_metal', (u0 + u1) / 2, y1 + cw + 0.012, out + 0.02, w + 2 * cw + 0.03, 0.025, 0.045, grain='x')
                for x in (u0 - cw / 2, u1 + cw / 2):
                    g.boxat(mat_t, x, (y0 + y1) / 2, out + 0.012, cw, hh, 0.025, grain='y')
            else:
                # a log wall: a heavy rough-sawn buck and casing
                with g.tinted((0.75, 0.66, 0.55)):
                    g.boxat('bld_stain', (u0 + u1) / 2, y1 + 0.06, 0.0, w + 0.24, 0.12, 0.05, grain='x')
                    for x in (u0 - 0.06, u1 + 0.06):
                        g.boxat('bld_stain', x, (y0 + y1) / 2, 0.0, 0.12, hh + 0.02, 0.05, grain='y')
            # the sill: sloped, proud, with horns past the casing
            with g.at(T((u0 + u1) / 2, y0 - 0.015, out + 0.03) @ Rx(0.12)):
                g.box(mat_t, w + 2 * cw + 0.08, 0.035, 0.12, grain='x')
            # sashes: double-hung, the upper sash 3 cm outside the lower
            ym = y0 + hh * 0.52
            fr = 0.05
            for (sy0, sy1, nz) in ((y0 + 0.02, ym + 0.02, -0.075), (ym - 0.02, y1 - 0.02, -0.04)):
                g.boxat(mat_t, (u0 + u1) / 2, sy0 + fr / 2, nz, w - 0.03, fr, 0.04, grain='x')
                g.boxat(mat_t, (u0 + u1) / 2, sy1 - fr / 2, nz, w - 0.03, fr, 0.04, grain='x')
                for x in (u0 + 0.015 + fr / 2, u1 - 0.015 - fr / 2):
                    g.boxat(mat_t, x, (sy0 + sy1) / 2, nz, fr, sy1 - sy0, 0.04, grain='y')
                mun = self.sp.get('muntins', 1 if w > 0.8 else 0)
                for kk in range(1, mun + 1):
                    x = u0 + w * kk / (mun + 1)
                    g.boxat(mat_t, x, (sy0 + sy1) / 2, nz + 0.005, 0.022, sy1 - sy0 - fr, 0.025, grain='y')
        # glass: one pane over the whole opening (UV 0..1: the game paints a room behind it)
        gz = -0.06
        g.add('bld_glass', [(u0 + 0.01, y0, gz), (u1 - 0.01, y0, gz), (u1 - 0.01, y1, gz), (u0 + 0.01, y1, gz)], [(0, 1, 2, 3)],
              [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # shutters (old Quebec houses)
        if self.sp.get('shutters') and not h['p'].get('attic') and w < 1.4:
            sc = lin(self.sp['shutters'])
            with g.tinted(sc):
                for s in (-1, 1):
                    x = (u0 - cw - 0.02 - w * 0.25) if s < 0 else (u1 + cw + 0.02 + w * 0.25)
                    g.boxat('bld_paint', x, (y0 + y1) / 2, out + 0.03, w * 0.5, hh + 0.04, 0.03, grain='y')
                    for kk in range(int(hh / 0.09)):
                        yy = y0 + 0.06 + kk * 0.09
                        if yy > y1 - 0.04:
                            break
                        with g.at(T(x, yy, out + 0.05) @ Rx(-0.5)):
                            g.box('bld_paint', w * 0.44, 0.06, 0.008, grain='x')

    def door_open(self, side, M, h):
        """the door's frame, casing, threshold and step; the leaf is its own node (origin on the hinge)"""
        g = self.g
        u0, u1, y0, y1 = h['u0'], h['u1'], h['y0'], h['y1']
        t = self.T
        kind = self.sp.get('wall', 'clap')
        out = 0.03 if kind in ('clap', 'stain', 'board') else 0.0
        cw = 0.1
        with g.tinted(self.trim_c if kind != 'log' else (0.75, 0.66, 0.55)):
            mt = 'bld_paint' if kind != 'log' else 'bld_stain'
            for a, b, c, d in (((u0, y0, out), (u0, y0, -t), (u0, y1, -t), (u0, y1, out)),
                               ((u1, y0, -t), (u1, y0, out), (u1, y1, out), (u1, y1, -t)),
                               ((u0, y1, out), (u0, y1, -t), (u1, y1, -t), (u1, y1, out))):
                quad_uv(g, mt, a, b, c, d)
            g.boxat(mt, (u0 + u1) / 2, y1 + cw / 2, out + 0.014, (u1 - u0) + 2 * cw, cw, 0.028, grain='x')
            for x in (u0 - cw / 2, u1 + cw / 2):
                g.boxat(mt, x, (y0 + y1) / 2 - 0.01, out + 0.014, cw, y1 - y0 + 0.02, 0.028, grain='y')
            if kind not in ('log', 'block'):
                g.boxat('bld_metal', (u0 + u1) / 2, y1 + cw + 0.012, out + 0.022, (u1 - u0) + 2 * cw + 0.03, 0.025, 0.05, grain='x')
        # stop moulding inside the jamb, and the threshold
        with g.tinted((0.7, 0.62, 0.5)):
            g.boxat('bld_deck', (u0 + u1) / 2, y0 + 0.012, -0.05, (u1 - u0), 0.025, 0.16, grain='x')
        # a dark room behind the opening
        with g.tinted((0.25, 0.22, 0.2)):
            quad_uv(g, 'bld_dark', (u0, y0, -t - 1.2), (u1, y0, -t - 1.2), (u1, y1, -t - 1.2), (u0, y1, -t - 1.2), want=(0, 0, 1))
            quad_uv(g, 'bld_dark', (u0, y0, -t), (u0, y0, -t - 1.2), (u1, y0, -t - 1.2), (u1, y0, -t), want=(0, 1, 0))
            quad_uv(g, 'bld_dark', (u0, y1, -t - 1.2), (u0, y1, -t), (u1, y1, -t), (u1, y1, -t - 1.2), want=(0, -1, 0))
            quad_uv(g, 'bld_dark', (u0, y0, -t), (u0, y1, -t), (u0, y1, -t - 1.2), (u0, y0, -t - 1.2), want=(1, 0, 0))
            quad_uv(g, 'bld_dark', (u1, y0, -t - 1.2), (u1, y1, -t - 1.2), (u1, y1, -t), (u1, y0, -t), want=(-1, 0, 0))
        # the hinge in building-local space (the game's gable(): wall-local (u0, y0, n = -0.1))
        hp = M @ np.array([u0, y0, -0.1, 1.0])
        ry = {'f': 0.0, 'b': math.pi, 'r': math.pi / 2, 'l': -math.pi / 2}[side]
        self.doors.append({'i': len(self.doors), 'x': float(hp[0]), 'y': float(hp[1]), 'z': float(hp[2]), 'ry': ry,
                           'w': u1 - u0, 'h': y1 - y0, 'side': side, 'style': h['p'].get('style', self.sp.get('door_style', 'panel'))})
        # steps up to a door that has no porch in front of it
        porch_front = self.sp.get('porch') and side == 'f'
        if self.F > 0.18 and not porch_front:
            self.stoop(M, (u0 + u1) / 2, (u1 - u0) + 0.6, self.F)

    def stoop(self, M, uc, w, F):
        """concrete steps: a landing at floor level (0.9 m deep) and treads down to the ground, with colliders"""
        g = self.g
        n = max(1, int(round(F / 0.19)))
        rise = F / n
        # (called inside the wall's frame: the writer is already at M; the colliders take M explicitly)
        sm = self.sp.get('stoop_mat', 'bld_concrete')
        with g.tinted((0.92, 0.9, 0.86) if sm == 'bld_concrete' else (0.8, 0.78, 0.74)):
            g.boxat(sm, uc, (F - 0.6) / 2, 0.45, w, F + 0.6, 0.9, grain='x', bevel=0.03 if sm != 'bld_concrete' else 0.0)
            for k in range(1, n):
                top = F - k * rise
                g.boxat(sm, uc, (top - 0.6) / 2, 0.9 + (k - 0.5) * 0.28, w, top + 0.6, 0.28, grain='x', bevel=0.03 if sm != 'bld_concrete' else 0.0)
        self.col(M, uc, (F - 0.6) / 2, 0.45, w / 2, (F + 0.6) / 2, 0.45)
        for k in range(1, n):
            top = F - k * rise
            self.col(M, uc, (top - 0.6) / 2, 0.9 + (k - 0.5) * 0.28, w / 2, (top + 0.6) / 2, 0.14)

    def door_leaf(self, d):
        """the leaf in its own frame: hinge at the origin, x across (0..w), y up, z out of the wall (thickness 0.045)"""
        g = self.g
        node = f"door_{d['i']}"
        w, h = d['w'] - 0.012, d['h'] - 0.01
        st = d['style']
        col = lin(self.sp.get('door_c', (0.45, 0.3, 0.2)))
        # static_doors (Main Street: nothing opens): the leaf is part of the shell, shut, at its hinge
        ctx = g.at(T(d['x'], d['y'], d['z']) @ Ry(d['ry'])) if self.sp.get('static_doors') else g.into(node)
        with ctx:
            prev = g.aofn; g.aofn = None
            with g.at(T(0.006, 0.006, 0.02)):
                if st == 'plank':
                    # a rough pine plank door (the whole door is one photographed door)
                    pts = [(0, 0, 0.0225), (w, 0, 0.0225), (w, h, 0.0225), (0, h, 0.0225)]
                    with g.tinted(lin(self.sp.get('plank_c', (0.78, 0.72, 0.68)))):
                        g.add('bld_door', pts, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                        back = [(w, 0, -0.0225), (0, 0, -0.0225), (0, h, -0.0225), (w, h, -0.0225)]
                        g.add('bld_door', back, [(0, 1, 2, 3)], [(1, 0), (0, 0), (0, 1), (1, 1)], smooth=False)
                        for (a, b, c, e) in (((0, 0, -0.0225), (0, 0, 0.0225), (0, h, 0.0225), (0, h, -0.0225)),
                                             ((w, 0, 0.0225), (w, 0, -0.0225), (w, h, -0.0225), (w, h, 0.0225)),
                                             ((0, h, 0.0225), (w, h, 0.0225), (w, h, -0.0225), (0, h, -0.0225))):
                            quad_uv(g, 'bld_stain', a, b, c, e)
                    with g.tinted((0.35, 0.33, 0.32)):
                        for yy in (h * 0.18, h * 0.82):
                            g.boxat('bld_metal', w * 0.3, yy, 0.026, w * 0.6, 0.035, 0.006, grain='x')
                        g.boxat('bld_metal', w - 0.1, h * 0.47, 0.04, 0.025, 0.2, 0.03, grain='y')
                    if d.get('moon'):
                        # the crescent moon cut through the door (a black crescent both sides)
                        cxm, cym, r0 = w / 2, h * 0.84, 0.085
                        outer = [(cxm + r0 * math.cos(a), cym + r0 * math.sin(a)) for a in np.linspace(math.pi * 0.35, math.pi * 1.65, 12)]
                        inner = [(cxm + 0.045 + r0 * 0.82 * math.cos(a), cym + r0 * 0.82 * math.sin(a)) for a in np.linspace(math.pi * 1.55, math.pi * 0.45, 12)]
                        ring = outer + inner
                        with g.tinted((0.02, 0.02, 0.02)):
                            for zz, rev in ((0.0235, False), (-0.0235, True)):
                                ptsm = [(x, y, zz) for x, y in ring]
                                # fan from the crescent's middle line: quads between matching outer/inner points
                                for i in range(11):
                                    q = [ptsm[i], ptsm[i + 1], ptsm[22 - i], ptsm[23 - i]]
                                    if rev:
                                        q = q[::-1]
                                    g.add('bld_black', q, [(0, 1, 2, 3)], [(0, 0)] * 4, smooth=False)
                else:
                    # a painted panel door: stiles, rails, raised panels; a glazed upper lite on houses
                    with g.tinted(col):
                        g.boxat('bld_paint', w / 2, h / 2, 0.0, w, h, 0.03, grain='y')
                        fr = 0.11
                        for x in (fr / 2, w - fr / 2):
                            g.boxat('bld_paint', x, h / 2, 0.0185, fr, h, 0.008, grain='y')
                        for yy, hh2 in ((fr / 2 + 0.06, fr + 0.12), (h * 0.47, fr), (h - fr / 2, fr)):
                            g.boxat('bld_paint', w / 2, yy, 0.0185, w - 2 * fr, hh2, 0.008, grain='x')
                        # lower raised panels
                        pw = (w - 3 * fr) / 2
                        for x in (fr + pw / 2, 2 * fr + pw * 1.5):
                            g.boxat('bld_paint', x, (fr + 0.18 + h * 0.47 - fr / 2) / 2, 0.017, pw - 0.05, h * 0.47 - fr / 2 - fr - 0.2, 0.01, bevel=0.008, grain='y')
                        if st == 'panel':
                            g.boxat('bld_paint', w / 2, h * 0.47 + (h - h * 0.47) / 2, -0.017, w, h - h * 0.47, 0.004)
                    if st in ('panel',):
                        y0g, y1g = h * 0.47 + fr / 2, h - fr
                        g.add('bld_glass', [(fr, y0g, 0.019), (w - fr, y0g, 0.019), (w - fr, y1g, 0.019), (fr, y1g, 0.019)], [(0, 1, 2, 3)],
                              [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
                        with g.tinted(col):
                            g.boxat('bld_paint', w / 2, (y0g + y1g) / 2, 0.021, 0.025, y1g - y0g, 0.012, grain='y')
                    elif st == 'solid':
                        with g.tinted(col):
                            pw = (w - 3 * fr) / 2
                            for x in (fr + pw / 2, 2 * fr + pw * 1.5):
                                g.boxat('bld_paint', x, (h * 0.47 + fr / 2 + h - fr) / 2, 0.017, pw - 0.05, h - fr - h * 0.47 - fr / 2 - 0.05, 0.01, bevel=0.008, grain='y')
                    # a knob and a deadbolt in brass
                    with g.tinted((0.85, 0.65, 0.35)):
                        for zz in (0.035, -0.035):
                            with g.at(T(w - 0.075, h * 0.45, zz) @ Rx(math.pi / 2 if zz > 0 else -math.pi / 2)):
                                g.lathe('bld_metal', [(0.0, 0.0), (0.025, 0.0), (0.012, 0.02), (0.012, 0.035), (0.03, 0.045), (0.028, 0.065), (0.0, 0.07)], seg=10)
                        g.boxat('bld_metal', w - 0.075, h * 0.53, 0.0, 0.05, 0.05, 0.05)
            g.aofn = prev

    # ----------------------------------------------------------------------------- foundation
    def foundation(self):
        g = self.g
        W, D, F = self.W, self.D, self.F
        mat = self.sp.get('found_mat', 'bld_concrete')
        tint = (0.95, 0.93, 0.9) if mat == 'bld_concrete' else (0.9, 0.88, 0.85)
        with g.tinted(tint):
            # a perimeter wall 5 cm proud of the siding, from 1.6 m below grade to just under the floor line
            top = F - 0.02
            for side in ('f', 'b', 'l', 'r'):
                M, L = wall_frame(self.sp, side)
                with g.at(M):
                    g.boxat(mat, 0, (top - 1.6) / 2, 0.05 - 0.12, L + 0.1 + 0.24 * 0, top + 1.6, 0.24, grain='x', faces={'pz', 'py'})
            # the floor deck inside (seen through an open door)
        with g.tinted((0.5, 0.42, 0.35)):
            g.boxat('bld_dark', 0, F - 0.04, 0, W - 0.3, 0.08, D - 0.3, faces={'py'})

    # ----------------------------------------------------------------------------- roof
    def roof(self):
        g = self.g
        W, D, E, R, ov = self.W, self.D, self.E, self.R, self.ov
        mat = self.sp.get('roof', 'bld_shingle')
        rtint = lin(self.sp.get('roof_c', (1, 1, 1)))
        trim = self.trim_c
        th = 0.16  # rafter + sheathing thickness at the edge
        hd = D / 2 + ov
        if self.shed:
            hi, lo = self.sp.get('shed_hi', 0.45), self.sp.get('shed_lo', -0.3)
            # roof plane from the front (high) to the back (low), past the walls by ov
            yf = E + hi + (hi - lo) / D * ov
            yb = E + lo - (hi - lo) / D * ov
            hw = W / 2 + ov * 0.7
            zf, zb = D / 2 + ov, -D / 2 - ov
            with g.tinted(rtint):
                quad_uv(g, mat, (-hw, yb, zb), (hw, yb, zb), (hw, yf, zf), (-hw, yf, zf), want=(0, 1, 0))
            with g.tinted(trim):
                # the underside (soffit / exposed sheathing) and fascia all round
                quad_uv(g, 'bld_stain', (-hw, yf - th, zf), (hw, yf - th, zf), (hw, yb - th, zb), (-hw, yb - th, zb), want=(0, -1, 0))
                for (a, b) in (((-hw, yf, zf), (hw, yf, zf)), ((hw, yb, zb), (-hw, yb, zb))):
                    a, b = np.array(a), np.array(b)
                    quad_uv(g, 'bld_paint', a + (0, -th, 0), b + (0, -th, 0), b + (0, 0.02, 0), a + (0, 0.02, 0), want=(0, 0, 1) if a[2] > 0 else (0, 0, -1))
                for s in (-1, 1):
                    pts = [(s * hw, yb - th, zb), (s * hw, yf - th, zf), (s * hw, yf + 0.02, zf), (s * hw, yb + 0.02, zb)]
                    if s < 0:
                        pts = pts[::-1]
                    poly_uv(g, 'bld_paint', pts, want=(s, 0, 0))
            self.top_y = yf
            return
        if self.hip:
            self.hip_roof(mat, rtint, trim, th)
            return
        hw = W / 2 + ov
        drop = ov * self.pitch
        ye = E - drop
        for s in (-1, 1):
            # the roof surface (ridge along z), its thickness at the eave and the rake, the soffit under the overhang
            a, b, c, d = (s * hw, ye, -hd), (s * hw, ye, hd), (0, R + 0.03, hd), (0, R + 0.03, -hd)
            if s < 0:
                a, b, c, d = b, a, d, c
            with g.tinted(rtint):
                quad_uv(g, mat, a, b, c, d, want=(s, 1, 0))
            with g.tinted(trim):
                # fascia board at the eave
                quad_uv(g, 'bld_paint', (s * hw, ye - th, -hd * s), (s * hw, ye - th, hd * s), (s * hw, ye + 0.01, hd * s), (s * hw, ye + 0.01, -hd * s), want=(s, 0, 0))
                # soffit, level, back to the wall
                p = [(s * hw, ye - th, -hd), (s * W / 2, ye - th, -hd), (s * W / 2, ye - th, hd), (s * hw, ye - th, hd)]
                if s > 0:
                    p = p[::-1]
                quad_uv(g, 'bld_paint', *[np.array(q) for q in p[::-1]], want=(0, -1, 0))
                # frieze board under the soffit
            for sz in (-1, 1):
                # rake board along the sloped gable edge
                with g.tinted(trim):
                    pts = [(0, R + 0.03, sz * hd), (s * hw, ye, sz * hd), (s * hw, ye - th, sz * hd), (0, R + 0.03 - th, sz * hd)]
                    if (s * sz) < 0:
                        pts = pts[::-1]
                    poly_uv(g, 'bld_paint', pts, want=(0, 0, sz))
                    # underside of the rake overhang
                    pts2 = [(0, R + 0.03 - th, sz * hd), (s * hw, ye - th, sz * hd), (s * hw, ye - th, sz * (D / 2)), (0, R + 0.03 - th, sz * (D / 2))]
                    if (s * sz) > 0:
                        pts2 = pts2[::-1]
                    poly_uv(g, 'bld_paint', pts2, want=(0, -1, 0))
        # ridge cap
        with g.tinted(rtint if mat != 'bld_shingle' else tuple(v * 0.85 for v in rtint)):
            rc = 'bld_metal' if mat in ('bld_corr', 'bld_corr_rust') else mat
            for s in (-1, 1):
                a = (0, R + 0.075, -hd - 0.02); b = (0, R + 0.075, hd + 0.02)
                c = (s * 0.16, R + 0.03 - 0.16 * self.pitch + 0.012, hd + 0.02); d = (s * 0.16, R + 0.03 - 0.16 * self.pitch + 0.012, -hd - 0.02)
                if s < 0:
                    quad_uv(g, rc, d, c, b, a, want=(s, 1, 0))
                else:
                    quad_uv(g, rc, a, b, c, d, want=(s, 1, 0))
        # gutters along both eaves and downspouts at the corners
        if self.sp.get('gutters', True):
            with g.tinted((0.9, 0.9, 0.88) if self.sp.get('gutter_c') is None else lin(self.sp['gutter_c'])):
                for s in (-1, 1):
                    x = s * (hw + 0.06)
                    g.boxat('bld_metal', x, ye - 0.06, 0, 0.12, 0.1, 2 * hd, grain='z', faces={'px', 'nx', 'ny', 'pz', 'nz'})
                    for sz in (-1, 1):
                        z = sz * (hd - 0.25)
                        # elbow back to the wall, straight down, kick out at the bottom onto a splash block
                        g.tube('bld_metal', [(x, ye - 0.1, z), (x, ye - 0.3, z), (s * (W / 2 + 0.06), ye - 0.45, z), (s * (W / 2 + 0.06), 0.25, z), (s * (W / 2 + 0.3), 0.08, z)], 0.04, seg=6, smooth=True)
                        with g.tinted((0.9, 0.88, 0.84)):
                            g.boxat('bld_concrete', s * (W / 2 + 0.5), 0.02, z, 0.6, 0.06, 0.3)
        self.top_y = R

    def hip_roof(self, mat, rtint, trim, th):
        """a hipped roof: eaves level all round at the same overhang, ridge along x, hip caps, fascia, soffit, back gutter"""
        g = self.g
        W, D, E, R, ov, p = self.W, self.D, self.E, self.R, self.ov, self.pitch
        hw, hd = W / 2 + ov, D / 2 + ov
        ye = E - ov * p
        rx = hw - hd  # ridge half length
        with g.tinted(rtint):
            for sz in (-1, 1):
                quad_uv(g, mat, (-sz * hw, ye, sz * hd), (sz * hw, ye, sz * hd), (sz * rx, R, 0), (-sz * rx, R, 0), want=(0, 1, sz))
            for sx in (-1, 1):
                poly_uv(g, mat, [(sx * hw, ye, sx * hd), (sx * hw, ye, -sx * hd), (sx * rx, R, 0)], want=(sx, 1, 0))
        with g.tinted(trim):
            # fascia boards all round and the level soffit back to the walls
            ring = [(-hw, hd), (hw, hd), (hw, -hd), (-hw, -hd)]
            wall = [(-W / 2, D / 2), (W / 2, D / 2), (W / 2, -D / 2), (-W / 2, -D / 2)]
            for k in range(4):
                (ax, az), (bx, bz) = ring[k], ring[(k + 1) % 4]
                (cx, cz), (dx, dz) = wall[(k + 1) % 4], wall[k]
                out = np.array([(ax + bx) / 2, 0, (az + bz) / 2]); out = out / np.linalg.norm(out)
                if abs(az - bz) < 1e-6:
                    out = np.array([0, 0, np.sign(az)])
                else:
                    out = np.array([np.sign(ax), 0, 0])
                quad_uv(g, 'bld_paint', (ax, ye - th, az), (bx, ye - th, bz), (bx, ye + 0.01, bz), (ax, ye + 0.01, az), want=tuple(out))
                poly_uv(g, 'bld_paint', [(ax, ye - th, az), (bx, ye - th, bz), (cx, ye - th, cz), (dx, ye - th, dz)], want=(0, -1, 0))
        # ridge cap along x and caps down the four hips
        cap = 'bld_metal' if mat in ('bld_corr', 'bld_corr_rust') else mat
        with g.tinted(rtint if mat != 'bld_shingle' else tuple(v * 0.85 for v in rtint)):
            dd = 0.16
            for sz in (-1, 1):
                quad_uv(g, cap, (-rx - 0.02, R + 0.075, 0), (rx + 0.02, R + 0.075, 0), (rx + 0.02, R + 0.042 - dd * p, sz * dd), (-rx - 0.02, R + 0.042 - dd * p, sz * dd), want=(0, 1, sz))
            for sx in (-1, 1):
                for sz in (-1, 1):
                    A = np.array([sx * hw, ye + 0.045, sz * hd]); B = np.array([sx * rx, R + 0.075, 0.0])
                    for (ox, oz) in ((sx, -sz), (-sx, sz)):
                        o = np.array([ox, 0, oz]) * dd / math.sqrt(2) + np.array([0, -dd / math.sqrt(2) * p - 0.03, 0])
                        quad_uv(g, cap, A, B, B + o, A + o, want=(0, 1, 0))
        # a gutter along the back eave, downspouts at its ends (the front drains onto the porch roof)
        if self.sp.get('gutters', True):
            with g.tinted((0.9, 0.9, 0.88) if self.sp.get('gutter_c') is None else lin(self.sp['gutter_c'])):
                z = -(hd + 0.06)
                g.boxat('bld_metal', 0, ye - 0.06, z, 2 * hw, 0.1, 0.12, grain='x', faces={'px', 'nx', 'ny', 'pz', 'nz'})
                for sx in (-1, 1):
                    x = sx * (hw - 0.25)
                    g.tube('bld_metal', [(x, ye - 0.1, z), (x, ye - 0.3, z), (x, ye - 0.45, -(D / 2 + 0.06)), (x, 0.25, -(D / 2 + 0.06)), (x, 0.08, -(D / 2 + 0.3))], 0.04, seg=6, smooth=True)
                    with g.tinted((0.9, 0.88, 0.84)):
                        g.boxat('bld_concrete', x, 0.02, -(D / 2 + 0.5), 0.3, 0.06, 0.6)
        self.top_y = R

    # ----------------------------------------------------------------------------- porch
    def porch(self):
        P = self.sp.get('porch')
        if not P:
            return
        g = self.g
        W, D, F, E = self.W, self.D, self.F, self.E
        z0, z1 = D / 2, D / 2 + P
        dk = lin(self.sp.get('deck_c', (0.85, 0.82, 0.78)))
        trim = self.trim_c
        # rim joists and the deck boards (running out from the house, 14 cm with gaps)
        with g.tinted(trim):
            g.boxat('bld_paint', 0, F - 0.13, z1 - 0.025, W + 0.2, 0.22, 0.05, grain='x')
            for s in (-1, 1):
                g.boxat('bld_paint', s * (W / 2 + 0.075), F - 0.13, (z0 + z1) / 2, 0.05, 0.22, P - 0.05, grain='z')
        x = -W / 2 - 0.05
        k = 0
        while x < W / 2 + 0.05:
            tone = 1 + 0.05 * self.rng.u(-1, 1)
            with g.tinted(tuple(v * tone for v in dk)):
                g.boxat('bld_deck', x + 0.07, F - 0.015, (z0 + z1) / 2 + 0.02, 0.135, 0.03, P + 0.04, grain='z', uvo=(k * 0.3, k * 0.7))
            x += 0.145
            k += 1
        # skirting under the deck: close vertical boards between the rim and the ground (front and both ends)
        sk = tuple(v * 0.82 for v in trim)
        with g.tinted(sk):
            ytop = F - 0.24
            for (a, b, zz, r) in ((-W / 2 - 0.1, W / 2 + 0.1, z1 - 0.03, 0.0), (z0, z1 - 0.03, -W / 2 - 0.1, 1.0), (z0, z1 - 0.03, W / 2 + 0.1, -1.0)):
                if r == 0.0:
                    pts = [(a, -0.4, zz), (b, -0.4, zz), (b, ytop, zz), (a, ytop, zz)]
                elif r > 0:
                    pts = [(zz, -0.4, b), (zz, -0.4, a), (zz, ytop, a), (zz, ytop, b)]
                else:
                    pts = [(zz, -0.4, a), (zz, -0.4, b), (zz, ytop, b), (zz, ytop, a)]
                quad_uv(g, 'bld_board', *[np.array(p) for p in pts], want=(0, 0, 1) if r == 0.0 else (-r, 0, 0))
        # posts on bases, a beam over them, brackets
        np_ = max(2, int(round(W / 2.6)) + 1)
        xs = [-W / 2 + 0.12 + k * (W - 0.24) / (np_ - 1) for k in range(np_)]
        low = 0.32 if self.hip else 0.0  # under a hipped roof the porch roof tucks in below the main eave
        ph = E - 0.35 - F - low
        with g.tinted(trim):
            for xx in xs:
                g.boxat('bld_paint', xx, F + ph / 2, z1 - 0.12, 0.13, ph, 0.13, grain='y', bevel=0.01)
                g.boxat('bld_paint', xx, F + 0.05, z1 - 0.12, 0.2, 0.1, 0.2)
                g.boxat('bld_paint', xx, F + ph - 0.05, z1 - 0.12, 0.19, 0.08, 0.19)
            g.boxat('bld_paint', 0, F + ph + 0.1, z1 - 0.12, W + 0.25, 0.2, 0.14, grain='x')
        # the porch roof: a shed off the wall below the eave, fascia and soffit
        mat = self.sp.get('roof', 'bld_shingle')
        yh, yl = E - 0.02 - low, F + ph + 0.2
        zz1 = z1 + 0.3
        slope = (yh - yl) / (zz1 - z0)
        with g.tinted(lin(self.sp.get('roof_c', (1, 1, 1)))):
            quad_uv(g, mat, (-W / 2 - 0.25, yl + 0.06, zz1), (W / 2 + 0.25, yl + 0.06, zz1), (W / 2 + 0.25, yh + 0.08, z0), (-W / 2 - 0.25, yh + 0.08, z0), want=(0, 1, 0))
        with g.tinted(trim):
            quad_uv(g, 'bld_paint', (-W / 2 - 0.25, yl - 0.1, zz1), (W / 2 + 0.25, yl - 0.1, zz1), (W / 2 + 0.25, yl + 0.07, zz1), (-W / 2 - 0.25, yl + 0.07, zz1), want=(0, 0, 1))
            quad_uv(g, 'bld_paint', (-W / 2 - 0.25, yh - 0.1, z0), (W / 2 + 0.25, yh - 0.1, z0), (W / 2 + 0.25, yl - 0.1, zz1), (-W / 2 - 0.25, yl - 0.1, zz1), want=(0, -1, 0))
            for s in (-1, 1):
                pts = [(s * (W / 2 + 0.25), yh - 0.1, z0), (s * (W / 2 + 0.25), yl - 0.1, zz1), (s * (W / 2 + 0.25), yl + 0.07, zz1), (s * (W / 2 + 0.25), yh + 0.08, z0)]
                if s < 0:
                    pts = pts[::-1]
                poly_uv(g, 'bld_paint', pts, want=(s, 0, 0))
        # railings on the ends and the front (a gap for the stairs in front of the door)
        sx = self.sp.get('stair_x', self.porch_stair_x())
        sw = 1.3
        rails = [((-W / 2 + 0.12, z0 + 0.1), (-W / 2 + 0.12, z1 - 0.12)), ((W / 2 - 0.12, z0 + 0.1), (W / 2 - 0.12, z1 - 0.12))]
        if F > 0.35:
            rails += [((-W / 2 + 0.12, z1 - 0.12), (sx - sw / 2, z1 - 0.12)), ((sx + sw / 2, z1 - 0.12), (W / 2 - 0.12, z1 - 0.12))]
        else:
            rails = []
        with g.tinted(trim):
            for (ax, az), (bx, bz) in rails:
                L = math.hypot(bx - ax, bz - az)
                if L < 0.2:
                    continue
                with g.at(T((ax + bx) / 2, 0, (az + bz) / 2) @ Ry(math.atan2(bx - ax, bz - az) - math.pi / 2)):
                    g.boxat('bld_paint', 0, F + 0.9, 0, L, 0.06, 0.1, grain='x', bevel=0.01)
                    g.boxat('bld_paint', 0, F + 0.12, 0, L, 0.05, 0.07, grain='x')
                    n = int(L / 0.12)
                    for k in range(1, n):
                        g.boxat('bld_paint', -L / 2 + k * L / n, F + 0.5, 0, 0.04, 0.75, 0.04, grain='y')
        # stairs down to the ground in front of the door: n risers, n-1 treads below the deck, stringers, a pad
        n = max(1, int(round(F / 0.18)))
        rise = F / n
        run = 0.28
        with g.at(T(sx, 0, z1)):
            for k in range(1, n):
                top = F - k * rise
                zc = (k - 0.5) * run
                with g.tinted(dk):
                    g.boxat('bld_deck', 0, top - 0.018, zc, sw - 0.1, 0.035, run + 0.03, grain='x')
                with g.tinted(trim):
                    g.boxat('bld_paint', 0, top - rise / 2 - 0.02, zc - run / 2 + 0.01, sw - 0.14, rise - 0.04, 0.02, grain='x')
            if n > 1:
                with g.tinted(trim):
                    L = math.hypot((n - 1) * run + 0.1, F)
                    for s in (-1, 1):
                        with g.at(T(s * (sw / 2 - 0.05), F / 2 - 0.12, (n - 1) * run / 2) @ Rx(math.atan2(F, (n - 1) * run + 0.1))):
                            g.box('bld_paint', 0.05, 0.24, L, grain='z')
            with g.tinted((0.92, 0.9, 0.86)):
                g.boxat('bld_concrete', 0, -0.1, (n - 1) * run + 0.25, sw + 0.2, 0.3, 0.5)
        # colliders: the deck (walkable at floor height) and each tread
        I = np.eye(4)
        self.col(I, 0, (F - 0.8) / 2, (z0 + z1) / 2, W / 2 + 0.1, (F + 0.8) / 2, P / 2)
        for k in range(1, n):
            top = F - k * rise
            self.col(I, sx, (top - 0.8) / 2, z1 + (k - 0.5) * run, sw / 2, (top + 0.8) / 2, run / 2)
        for xx in xs:
            self.col(I, xx, F + ph / 2, z1 - 0.12, 0.08, ph / 2, 0.08)
        self.porch_depth = P

    def porch_stair_x(self):
        for p in self.sp.get('open', []):
            if p['side'] == 'f' and p.get('door'):
                return p['x']
        return 0.0

    # ----------------------------------------------------------------------------- chimney / extras
    def chimney(self):
        c = self.sp.get('chimney')
        if not c:
            return
        g = self.g
        cx, cz = c
        kind = self.sp.get('chimney_mat', 'bld_brick')
        top = self.R + 0.9
        if kind == 'pipe':
            # a stovepipe (or a vent) through the roof: a storm collar, a rain cap
            pr = self.sp.get('pipe_r', 0.085)
            roof_y = self.E + self.sp.get('shed_hi', 0.45) * (cz / (self.D / 2) + 1) / 2 + self.sp.get('shed_lo', -0.3) * (1 - (cz / (self.D / 2) + 1) / 2) if self.shed else self.E + (self.W / 2 - abs(cx)) * self.pitch
            top = roof_y + self.sp.get('pipe_h', 1.0)
            with g.tinted((0.35, 0.34, 0.33)):
                with g.at(T(cx, self.E - 0.6, cz)):
                    g.lathe('bld_metal', [(0.0, 0.0), (pr, 0.0), (pr, top - self.E + 0.6), (0.0, top - self.E + 0.6)], seg=12)
                with g.at(T(cx, roof_y - 0.02, cz)):
                    g.lathe('bld_metal', [(0.0, 0.0), (pr * 2.2, 0.0), (pr * 1.15, 0.12), (0.0, 0.12)], seg=12)
                with g.at(T(cx, top + pr * 1.2, cz)):
                    g.lathe('bld_metal', [(0.0, 0.0), (pr * 1.05, 0.0), (pr * 2.3, pr * 0.7), (pr * 2.3, pr * 0.9), (0.0, pr * 2.3)], seg=12)
                    for k in range(3):
                        a = k * TAU / 3
                        g.boxat('bld_metal', math.cos(a) * pr, -pr * 0.6, math.sin(a) * pr, 0.012, pr * 1.4, 0.012)
            return
        w = 0.62
        mat = kind
        with g.tinted((0.92, 0.9, 0.88)):
            g.boxat(mat, cx, (top + self.E - 1.0) / 2, cz, w, top - self.E + 1.0, w, grain='y', faces={'px', 'nx', 'pz', 'nz'})
            # corbel and crown
            g.boxat(mat, cx, top - 0.18, cz, w + 0.08, 0.16, w + 0.08, grain='y', faces={'px', 'nx', 'pz', 'nz', 'ny'})
        with g.tinted((0.85, 0.84, 0.82)):
            g.boxat('bld_concrete', cx, top - 0.05, cz, w + 0.14, 0.1, w + 0.14)
        with g.tinted((0.75, 0.5, 0.4)):
            g.boxat('bld_brick', cx, top + 0.12, cz, 0.24, 0.26, 0.24, faces={'px', 'nx', 'pz', 'nz'})
        with g.tinted((0.05, 0.05, 0.05)):
            g.boxat('bld_dark', cx, top + 0.24, cz, 0.18, 0.01, 0.18, faces={'py'})
        # flashing where it meets the roof
        ry = self.E + (self.W / 2 - abs(cx)) * self.pitch if not self.shed else self.E + 0.4
        with g.tinted((0.6, 0.6, 0.58)):
            g.boxat('bld_metal', cx, ry + 0.05, cz, w + 0.1, 0.22, w + 0.1, faces={'px', 'nx', 'pz', 'nz'})

    def extras(self):
        """the little things a lived-in building has: a porch light by each door, a hydro meter, a TV mast"""
        g = self.g
        sp = self.sp
        for d in self.doors:
            if sp.get('nolights') or (d['side'] != 'f' and not sp.get('lights_all')):
                continue
            M, L = wall_frame(sp, d['side'])
            u_hinge = None
            # door centre in wall coordinates
            for h in holes_of(sp, d['side']):
                if h['door'] and abs((M @ np.array([h['u0'], h['y0'], -0.1, 1.0]))[0] - d['x']) < 1e-3 and abs((M @ np.array([h['u0'], h['y0'], -0.1, 1.0]))[2] - d['z']) < 1e-3:
                    u_hinge = h
            if not u_hinge:
                continue
            ux = u_hinge['u1'] + 0.32
            if ux > L / 2 - 0.2:
                ux = u_hinge['u0'] - 0.32
            with g.at(M):
                with g.tinted((0.12, 0.12, 0.12)):
                    g.boxat('bld_metal', ux, u_hinge['y1'] - 0.15, 0.05, 0.12, 0.2, 0.03)
                    g.boxat('bld_metal', ux, u_hinge['y1'] - 0.08, 0.1, 0.05, 0.03, 0.1)
                with g.into('lamps'):
                    with g.tinted((1.0, 0.9, 0.7)):
                        g.boxat('bld_glass', ux, u_hinge['y1'] - 0.18, 0.13, 0.1, 0.14, 0.1)
                with g.tinted((0.12, 0.12, 0.12)):
                    g.boxat('bld_metal', ux, u_hinge['y1'] - 0.1, 0.13, 0.13, 0.025, 0.13)
        if sp.get('meter'):
            side, u = sp['meter']
            M, L = wall_frame(sp, side)
            with g.at(M):
                with g.tinted((0.75, 0.76, 0.74)):
                    g.boxat('bld_metal', u, 1.5, 0.08, 0.26, 0.34, 0.1)
                    with g.at(T(u, 1.62, 0.12) @ Rx(math.pi / 2)):
                        g.lathe('bld_metal', [(0.0, 0.0), (0.08, 0.0), (0.08, 0.07), (0.0, 0.1)], seg=12)
                    g.tube('bld_metal', [(u, 1.7, 0.1), (u, self.E + 0.9, 0.1)], 0.03, seg=6)
        if sp.get('antenna'):
            ax, az = sp['antenna']
            with g.tinted((0.6, 0.6, 0.6)):
                base = self.R if abs(ax) < 0.2 else self.E + (self.W / 2 - abs(ax)) * self.pitch
                g.tube('bld_metal', [(ax, base - 0.4, az), (ax, base + 2.6, az)], 0.022, seg=6)
                for k in range(6):
                    y = base + 1.4 + k * 0.22
                    L = 1.3 - k * 0.15
                    g.tube('bld_metal', [(ax - L / 2, y, az + 0.1 * k), (ax + L / 2, y, az + 0.1 * k)], 0.008, seg=4)
                g.tube('bld_metal', [(ax, base + 1.4, az), (ax, base + 1.4 + 5 * 0.22, az + 0.5)], 0.01, seg=4)
        if sp.get('vent'):
            vx, vz = sp['vent']
            base = self.E + (self.W / 2 - abs(vx)) * self.pitch
            with g.tinted((0.2, 0.2, 0.2)):
                with g.at(T(vx, base - 0.2, vz)):
                    g.lathe('bld_metal', [(0.0, 0.0), (0.05, 0.0), (0.05, 0.6), (0.0, 0.6)], seg=8)

    # ----------------------------------------------------------------------------- build
    def build(self):
        self.walls()
        self.foundation()
        self.roof()
        self.porch()
        self.chimney()
        self.extras()
        for d in self.doors:
            d['moon'] = self.sp.get('moon', False)
            self.door_leaf(d)
        return self.g
