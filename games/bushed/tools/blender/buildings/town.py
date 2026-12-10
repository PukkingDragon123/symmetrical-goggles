"""r12-buildings: Grosnez Main Street (src/places/town/index.ts): the false-front shops, the houses, the church.

Same numbers as the town's shop() / house() / church() calls, in the building frame of arch.py (origin on the ground at
the footprint centre, the front facing +Z): the game puts a model at the facade frame's (0, 0, -D/2).

Shop: a small-town commercial front of the 1900s-1950s. A storefront (panelled bulkheads, display windows with transom
lights, a recessed entry with a glazed door and a transom, pilasters, a storefront cornice), a plain sign band (the
game hangs its sign there), the upper wall in siding or brick with double-hung windows (stone lintels on brick), a
bracketed wooden cornice (corbelled brick and a coping on brick fronts). Behind the false front: side walls with
windows, a low roof sloping to the back with a gutter and downspouts, the back of the false front in rough boards.
Church: a white clapboard Quebec country church, Gothic-headed windows, a standing-seam tin roof, a belfry with
louvres and an octagonal tin spire with its cross.
"""
import math
import numpy as np
import arch, lib
from arch import lin, quad_uv, poly_uv, rect_wall, spans
from lib import T, Ry, Rx


class Shop(arch.Building):
    def __init__(self, sp, seed=1):
        sp = dict(sp)
        sp.setdefault('found', 0.08)
        sp.setdefault('pitch', 0.0)
        sp.setdefault('static_doors', True)
        sp.setdefault('found_mat', 'bld_concrete')
        super().__init__(sp, seed)
        self.H = sp['h']
        self.Eb = self.E - 0.1           # side walls' top at the back
        self.Ef = self.E + 0.25          # the roof against the back of the false front
        self.R = self.H
        self.SF = 3.0                    # top of the storefront
        self.kind = sp.get('wall', 'clap')

    # the wall material for a run of wall in the frame already set
    def wall_run(self, side, L, holes, y0, y1, u0=None, u1=None):
        kind, g = self.kind, self.g
        u0 = -L / 2 if u0 is None else u0
        u1 = L / 2 if u1 is None else u1
        if kind == 'clap':
            self.lap_wall(side, L, holes, y0, y1, 'bld_paint', self.wall_c, u0=u0, u1=u1)
        elif kind == 'stain':
            self.lap_wall(side, L, holes, y0, y1, 'bld_stain', self.wall_c, exp=0.2, u0=u0, u1=u1)
        elif kind == 'board':
            with g.tinted(self.wall_c):
                rect_wall(g, 'bld_board', u0, u1, y0, y1, 0.0, holes)
                u = u0 + 0.3
                while u < u1 - 0.1:
                    for a, b in self._vspans(u, y0, y1, holes):
                        g.boxat('bld_board', u, (a + b) / 2, 0.012, 0.055, b - a, 0.024, grain='y')
                    u += 0.3
        else:
            with g.tinted(self.wall_c):
                rect_wall(g, 'bld_brick', u0, u1, y0, y1, 0.0, holes)

    def wall_mat(self):
        return {'clap': 'bld_paint', 'stain': 'bld_stain', 'board': 'bld_board'}.get(self.kind, 'bld_brick')

    def lintel(self, h):
        """stone lintel and sill on a brick wall"""
        if self.kind != 'brick':
            return
        g = self.g
        with g.tinted((0.82, 0.8, 0.74)):
            g.boxat('bld_concrete', (h['u0'] + h['u1']) / 2, h['y1'] + 0.21, 0.025, h['u1'] - h['u0'] + 0.36, 0.2, 0.06, grain='x', bevel=0.01)

    # ----------------------------------------------------------------------------- the false front
    def facade(self):
        g, W, H, sp, SF = self.g, self.W, self.H, self.sp, self.SF
        M, L = arch.wall_frame(sp, 'f')
        dx, dw = sp.get('door', 0.0), 1.05
        wins = []
        for a, b in ((-W / 2 + 0.55, dx - dw / 2 - 0.45), (dx + dw / 2 + 0.45, W / 2 - 0.55)):
            if b - a < 0.9:
                continue
            n = max(1, int(round((b - a) / 3.2)))
            seg = (b - a) / n
            for k in range(n):
                wins.append({'u0': a + seg * k + 0.12, 'u1': a + seg * (k + 1) - 0.12, 'y0': 0.72, 'y1': 2.75, 'door': False, 'p': {}})
        door = {'u0': dx - dw / 2, 'u1': dx + dw / 2, 'y0': 0.0, 'y1': 2.75, 'door': True, 'p': {}}
        trim = self.trim_c
        with g.at(M):
            # ---- the storefront: trim-coloured boards round the openings
            with g.tinted(trim):
                rect_wall(g, 'bld_paint', -W / 2, W / 2, 0.0, SF, 0.0, wins + [door])
            for h in wins:
                self.display_window(h)
            self.entry(door)
            # pilasters at the corners and either side of the entry
            pil = [-(W / 2 - 0.13), W / 2 - 0.13]
            if door['u0'] - 0.2 > -W / 2 + 0.6:
                pil.append(door['u0'] - 0.2)
            if door['u1'] + 0.2 < W / 2 - 0.6:
                pil.append(door['u1'] + 0.2)
            with g.tinted(trim):
                for u in pil:
                    g.boxat('bld_paint', u, SF / 2, 0.05, 0.24, SF, 0.1, grain='y', bevel=0.01)
                    g.boxat('bld_paint', u, 0.15, 0.07, 0.3, 0.3, 0.14, bevel=0.01)
                    g.boxat('bld_paint', u, SF - 0.2, 0.07, 0.3, 0.12, 0.14, bevel=0.01)
                    for k in range(3):
                        g.boxat('bld_paint', u - 0.06 + k * 0.06, SF / 2 + 0.1, 0.103, 0.02, SF - 0.9, 0.006, grain='y')
                # the storefront cornice (a beam with a drip cap)
                g.boxat('bld_paint', 0, SF + 0.02, 0.08, W + 0.12, 0.24, 0.16, grain='x', bevel=0.01)
                g.boxat('bld_paint', 0, SF + 0.16, 0.12, W + 0.2, 0.05, 0.24, grain='x')
            with g.tinted((0.55, 0.55, 0.53)):
                g.boxat('bld_metal', 0, SF + 0.195, 0.12, W + 0.22, 0.02, 0.26, grain='x')
            # ---- the upper wall: the sign band, the upper storey, the cornice
            up = []
            if sp.get('storeys', 1) == 2:
                n = sp.get('upper') or max(2, int(W // 3))
                for k in range(n):
                    x = -W / 2 + W * (k + 0.5) / n
                    up.append({'u0': x - 0.45, 'u1': x + 0.45, 'y0': 4.35, 'y1': 5.85, 'door': False, 'p': {}})
            top = H - 0.75 if self.kind != 'brick' else H - 0.62
            self.wall_run('f', L, up, SF + 0.2, H - 0.05, u0=-W / 2, u1=W / 2)   # (on up behind the cornice)
            for h in up:
                self.window(h, self.kind)
                self.lintel(h)
            # the corner pilasters run on up the false front
            with g.tinted(trim):
                for s in (-1, 1):
                    g.boxat('bld_paint', s * (W / 2 - 0.1), (SF + top) / 2 + 0.1, 0.04, 0.2, top - SF, 0.08, grain='y')
            if self.kind != 'brick':
                with g.tinted(trim):
                    # frieze, scroll brackets, crown moulding, cap
                    g.boxat('bld_paint', 0, H - 0.6, 0.05, W + 0.04, 0.32, 0.1, grain='x')
                    nb = max(3, int(round(W / 1.7)) + 1)
                    for k in range(nb):
                        u = -W / 2 + 0.2 + k * (W - 0.4) / (nb - 1)
                        g.boxat('bld_paint', u, H - 0.58, 0.16, 0.1, 0.36, 0.14, grain='y')
                        g.boxat('bld_paint', u, H - 0.45, 0.25, 0.1, 0.12, 0.12)
                        g.boxat('bld_paint', u, H - 0.76, 0.13, 0.08, 0.1, 0.06)
                    g.boxat('bld_paint', 0, H - 0.3, 0.2, W + 0.5, 0.18, 0.42, grain='x', bevel=0.02)
                    g.boxat('bld_paint', 0, H - 0.13, 0.17, W + 0.42, 0.16, 0.36, grain='x', bevel=0.02)
            else:
                # corbelled brick courses, a dentil row and a stone coping
                with g.tinted(self.wall_c):
                    for k in range(3):
                        g.boxat('bld_brick', 0, top + 0.09 + k * 0.13, 0.03 + k * 0.035, W + 0.06 * k, 0.13, 0.06 + k * 0.07, grain='x')
                    for k in range(int(W / 0.22)):
                        g.boxat('bld_brick', -W / 2 + 0.11 + k * 0.22, top + 0.03, 0.04, 0.1, 0.06, 0.08)
                with g.tinted((0.8, 0.78, 0.72)):
                    g.boxat('bld_concrete', 0, H - 0.08, 0.05, W + 0.3, 0.16, 0.42, grain='x', bevel=0.015)
            with g.tinted((0.5, 0.5, 0.49)):
                g.boxat('bld_metal', 0, H + 0.012, 0.02 - self.T / 2, W + 0.3, 0.025, self.T + 0.4, grain='x')
            # the ends of the false front above the side walls, and its back (rough boards) above the roof
            for s in (-1, 1):
                with g.tinted(trim):
                    g.boxat('bld_paint', s * (W / 2 - 0.01), (self.Eb + H) / 2, -self.T / 2 + 0.02, 0.06, H - self.Eb, self.T + 0.05, grain='y')
            with g.at(Ry(math.pi) @ T(0, 0, self.T)):
                with g.tinted(lin((0.62, 0.56, 0.48))):
                    rect_wall(g, 'bld_board', -W / 2, W / 2, self.Ef - 0.05, H, 0.0, [])
                with g.tinted(lin((0.5, 0.45, 0.38))):
                    for k in range(int(W / 1.2) + 1):
                        u = -W / 2 + 0.1 + k * (W - 0.2) / max(1, int(W / 1.2))
                        g.boxat('bld_board', u, (self.Ef + H) / 2, 0.03, 0.09, H - self.Ef, 0.05, grain='y')

    def display_window(self, h):
        g = self.g
        u0, u1, y0, y1 = h['u0'], h['u1'], h['y0'], h['y1']
        w = u1 - u0
        trim = self.trim_c
        dep = 0.14
        with g.tinted(trim):
            for a, b, c, d in (((u0, y0, 0), (u0, y0, -dep), (u0, y1, -dep), (u0, y1, 0)),
                               ((u1, y0, -dep), (u1, y0, 0), (u1, y1, 0), (u1, y1, -dep)),
                               ((u0, y1, 0), (u0, y1, -dep), (u1, y1, -dep), (u1, y1, 0))):
                quad_uv(g, 'bld_paint', a, b, c, d)
            # frame, sloped sill, the transom bar and its lights' muntins, a mullion on wide windows
            fr = 0.07
            g.boxat('bld_paint', (u0 + u1) / 2, y1 - fr / 2, -0.06, w, fr, 0.08, grain='x')
            for x in (u0 + fr / 2, u1 - fr / 2):
                g.boxat('bld_paint', x, (y0 + y1) / 2, -0.06, fr, y1 - y0, 0.08, grain='y')
            with g.at(T((u0 + u1) / 2, y0 + 0.02, 0.02) @ Rx(0.18)):
                g.box('bld_paint', w + 0.12, 0.05, 0.18, grain='x')
            yt = y1 - 0.45
            g.boxat('bld_paint', (u0 + u1) / 2, yt, -0.05, w, 0.08, 0.1, grain='x')
            nt = max(2, int(round(w / 0.45)))
            for k in range(1, nt):
                g.boxat('bld_paint', u0 + w * k / nt, (yt + y1) / 2, -0.07, 0.03, y1 - yt, 0.03, grain='y')
            if w > 2.2:
                g.boxat('bld_paint', (u0 + u1) / 2, (y0 + yt) / 2, -0.06, 0.07, yt - y0, 0.07, grain='y')
            # the bulkhead under the window: two or three raised panels on a kick rail
            n = max(1, int(round(w / 1.1)))
            pw = (w + 0.1) / n
            for k in range(n):
                cx = u0 - 0.05 + pw * (k + 0.5)
                g.boxat('bld_paint', cx, 0.38, 0.02, pw - 0.14, 0.44, 0.02, bevel=0.006)
                g.boxat('bld_paint', cx, 0.38, 0.032, pw - 0.26, 0.3, 0.012, bevel=0.006)
            g.boxat('bld_paint', (u0 + u1) / 2, 0.06, 0.03, w + 0.2, 0.12, 0.06, grain='x')
        g.add('bld_glass', [(u0 + 0.02, y0, -0.09), (u1 - 0.02, y0, -0.09), (u1 - 0.02, y1, -0.09), (u0 + 0.02, y1, -0.09)], [(0, 1, 2, 3)],
              [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    def entry(self, h):
        """a recessed entry: the alcove, a step, a transom over a glazed door in a frame at the back"""
        g = self.g
        u0, u1 = h['u0'], h['u1']
        rd = 0.6                         # recess depth
        yc = 2.27                        # alcove ceiling (the transom light above it at the facade)
        trim = self.trim_c
        with g.tinted(trim):
            quad_uv(g, 'bld_paint', (u0, 0.08, 0), (u0, 0.08, -rd), (u0, yc, -rd), (u0, yc, 0), want=(1, 0, 0))
            quad_uv(g, 'bld_paint', (u1, 0.08, -rd), (u1, 0.08, 0), (u1, yc, 0), (u1, yc, -rd), want=(-1, 0, 0))
            quad_uv(g, 'bld_paint', (u0, yc, 0), (u0, yc, -rd), (u1, yc, -rd), (u1, yc, 0), want=(0, -1, 0))
            # transom frame and bar
            g.boxat('bld_paint', (u0 + u1) / 2, yc + 0.02, -0.03, u1 - u0, 0.06, 0.1, grain='x')
            g.boxat('bld_paint', (u0 + u1) / 2, 2.73, -0.03, u1 - u0, 0.05, 0.1, grain='x')
            g.boxat('bld_paint', (u0 + u1) / 2, (yc + 2.75) / 2, -0.05, 0.03, 2.75 - yc, 0.03, grain='y')
        g.add('bld_glass', [(u0, yc + 0.05, -0.07), (u1, yc + 0.05, -0.07), (u1, 2.71, -0.07), (u0, 2.71, -0.07)], [(0, 1, 2, 3)],
              [(0, 0.8), (1, 0.8), (1, 1), (0, 1)], smooth=False)
        # the alcove floor: hex tile (pale concrete here) up one step from the sidewalk
        with g.tinted((0.9, 0.88, 0.84)):
            g.boxat('bld_concrete', (u0 + u1) / 2, 0.04, -rd / 2 + 0.03, u1 - u0, 0.08, rd + 0.06)
        # the door itself: stiles and rails round a big pane, a kick panel, a brass push bar
        col = lin(self.sp.get('door_c', (0.4, 0.28, 0.2)))
        w, hh = u1 - u0, yc - 0.08
        with g.at(T(u0, 0.08, -rd + 0.03)):
            with g.tinted(col):
                fr = 0.11
                g.boxat('bld_paint', w / 2, fr / 2, 0, w, fr, 0.045, grain='x')
                g.boxat('bld_paint', w / 2, 0.55, 0, w, 0.16, 0.045, grain='x')
                g.boxat('bld_paint', w / 2, hh - fr / 2, 0, w, fr, 0.045, grain='x')
                for x in (fr / 2, w - fr / 2):
                    g.boxat('bld_paint', x, hh / 2, 0, fr, hh, 0.045, grain='y')
                g.boxat('bld_paint', w / 2, 0.3, 0.0, w - 2 * fr, 0.36, 0.03, bevel=0.006)
            g.add('bld_glass', [(fr, 0.63, 0.0), (w - fr, 0.63, 0.0), (w - fr, hh - fr, 0.0), (fr, hh - fr, 0.0)], [(0, 1, 2, 3)],
                  [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)], smooth=False)
            with g.tinted((0.85, 0.65, 0.35)):
                g.boxat('bld_metal', w / 2, 1.0, 0.05, w - 0.3, 0.03, 0.03, grain='x')
                g.boxat('bld_metal', w / 2, 0.75, 0.03, w - 0.25, 0.05, 0.012, grain='x')
        # a dark room above / beside the recess, seen through the transom
        with g.tinted((0.2, 0.18, 0.16)):
            quad_uv(g, 'bld_dark', (u0, yc, -0.25), (u1, yc, -0.25), (u1, 2.75, -0.25), (u0, 2.75, -0.25), want=(0, 0, 1))

    # ----------------------------------------------------------------------------- the body behind the front
    def body(self):
        g, sp, W, D = self.g, self.sp, self.W, self.D
        Eb, Ef, F = self.Eb, self.Ef, self.F
        two = sp.get('storeys', 1) == 2
        for side in ('l', 'r'):
            M, L = arch.wall_frame(sp, side)
            uf = -L / 2 if side == 'r' else L / 2       # the front end of this wall in its own u
            sg = 1 if side == 'r' else -1               # u increases toward the back on the right wall
            holes = []
            dist = 2.5
            while dist < D - 1.5:
                u = uf + sg * dist
                holes.append({'u0': u - 0.5, 'u1': u + 0.5, 'y0': 1.0, 'y1': 2.2, 'door': False, 'p': {}})
                if two:
                    holes.append({'u0': u - 0.45, 'u1': u + 0.45, 'y0': 4.35, 'y1': 5.65, 'door': False, 'p': {}})
                dist += 4.0
            with g.at(M):
                self.wall_run(side, L, holes, F, Eb)
                # the slope under the roof edge, then the rake board over it
                ub = -uf
                with g.tinted(self.wall_c):
                    poly_uv(g, self.wall_mat(), [(uf, Eb, 0.0), (uf, Ef, 0.0), (ub, Eb, 0.0)], want=(0, 0, 1))
                self.inner(side, L, holes)
                for h in holes:
                    self.window(h, self.kind)
                    self.lintel(h)
                if self.kind != 'brick':
                    with g.tinted(self.trim_c):
                        g.boxat('bld_paint', ub - sg * 0.06, (F - 0.1 + Eb) / 2, 0.045, 0.12, Eb - F + 0.1, 0.03, grain='y')
        # the back wall: a back door (shut), a window
        M, L = arch.wall_frame(sp, 'b')
        bd = {'u0': -W / 4 - 0.45, 'u1': -W / 4 + 0.45, 'y0': F, 'y1': F + 2.05, 'door': True, 'p': {'style': 'solid'}}
        bw = {'u0': W / 4 - 0.5, 'u1': W / 4 + 0.5, 'y0': 1.0, 'y1': 2.2, 'door': False, 'p': {}}
        holes = [bd, bw]
        if two:
            holes += [{'u0': x - 0.45, 'u1': x + 0.45, 'y0': 4.35, 'y1': 5.65, 'door': False, 'p': {}} for x in (-W / 4, W / 4)]
        with g.at(M):
            self.wall_run('b', L, holes, F, Eb)
            self.inner('b', L, holes)
            for h in holes:
                if h['door']:
                    self.door_open('b', M, h)
                else:
                    self.window(h, self.kind)
                    self.lintel(h)
            if self.kind != 'brick':
                with g.tinted(self.trim_c):
                    for s in (-1, 1):
                        g.boxat('bld_paint', s * (L / 2 - 0.05), (F - 0.1 + Eb) / 2, 0.045, 0.11, Eb - F + 0.1, 0.03, grain='y')

    def roof(self):
        g, W, D = self.g, self.W, self.D
        Eb, Ef = self.Eb, self.Ef
        zf, zb = D / 2 - self.T, -D / 2 - 0.35
        slope = (Ef - Eb) / (D - self.T)
        yb = Eb - slope * 0.35 + 0.02
        hw = W / 2 + 0.12
        th = 0.18
        with g.tinted(lin(self.sp.get('roof_c', (0.7, 0.71, 0.7)))):
            quad_uv(g, self.sp.get('roof', 'bld_corr'), (-hw, yb, zb), (hw, yb, zb), (hw, Ef + 0.02, zf), (-hw, Ef + 0.02, zf), want=(0, 1, 0))
        with g.tinted(self.trim_c):
            # fascia at the back, the rake boards along the sides (they hide the slope), the soffit
            quad_uv(g, 'bld_paint', (-hw, yb - th, zb), (hw, yb - th, zb), (hw, yb + 0.02, zb), (-hw, yb + 0.02, zb), want=(0, 0, -1))
            for s in (-1, 1):
                pts = [(s * hw, yb - 0.4, zb), (s * hw, Ef - 0.4, zf), (s * hw, Ef + 0.03, zf), (s * hw, yb + 0.03, zb)]
                poly_uv(g, 'bld_paint', pts, want=(s, 0, 0))
                pts2 = [(s * hw, yb - 0.4, zb), (s * W / 2, yb - 0.4, zb), (s * W / 2, Ef - 0.4, zf), (s * hw, Ef - 0.4, zf)]
                poly_uv(g, 'bld_paint', pts2, want=(0, -1, 0))
            quad_uv(g, 'bld_paint', (-hw, yb - th, zb), (hw, yb - th, zb), (hw, Eb - 0.02, -D / 2), (-hw, Eb - 0.02, -D / 2), want=(0, -1, 0))
        # counter-flashing up the back of the false front
        with g.tinted((0.55, 0.55, 0.54)):
            g.boxat('bld_metal', 0, Ef + 0.1, zf - 0.02, W, 0.2, 0.04, grain='x')
        # a gutter along the back, downspouts at the corners onto splash blocks
        with g.tinted((0.88, 0.88, 0.86)):
            g.boxat('bld_metal', 0, yb - 0.08, zb - 0.06, 2 * hw, 0.1, 0.12, grain='x', faces={'pz', 'nz', 'ny', 'px', 'nx'})
            for s in (-1, 1):
                x = s * (W / 2 - 0.25)
                g.tube('bld_metal', [(x, yb - 0.12, zb - 0.06), (x, yb - 0.3, zb - 0.06), (x, yb - 0.45, -D / 2 - 0.06), (x, 0.25, -D / 2 - 0.06), (x, 0.08, -D / 2 - 0.3)], 0.04, seg=6)
                with g.tinted((0.9, 0.88, 0.84)):
                    g.boxat('bld_concrete', x, 0.02, -D / 2 - 0.5, 0.3, 0.06, 0.6)
        # vents and a chimney through the roof
        for vx, vz in self.sp.get('vents', [(-W / 4, -D / 4)]):
            ry = Eb + slope * (vz + D / 2)
            with g.tinted((0.25, 0.25, 0.25)):
                with g.at(T(vx, ry - 0.2, vz)):
                    g.lathe('bld_metal', [(0.0, 0.0), (0.06, 0.0), (0.06, 0.7), (0.0, 0.7)], seg=8)
                with g.at(T(vx, ry + 0.5, vz)):
                    g.lathe('bld_metal', [(0.0, 0.0), (0.09, 0.0), (0.12, 0.05), (0.0, 0.12)], seg=8)
        if self.sp.get('stack'):
            cx, cz = self.sp['stack']
            ry = Eb + slope * (cz + D / 2)
            top = ry + 1.3
            with g.tinted(lin((0.75, 0.55, 0.45))):
                g.boxat('bld_brick', cx, (top + ry - 0.5) / 2, cz, 0.6, top - ry + 0.5, 0.6, grain='y', faces={'px', 'nx', 'pz', 'nz'})
                g.boxat('bld_brick', cx, top - 0.1, cz, 0.68, 0.14, 0.68, faces={'px', 'nx', 'pz', 'nz', 'ny'})
            with g.tinted((0.8, 0.79, 0.76)):
                g.boxat('bld_concrete', cx, top + 0.03, cz, 0.72, 0.08, 0.72)
            with g.tinted((0.05, 0.05, 0.05)):
                g.boxat('bld_dark', cx, top + 0.075, cz, 0.36, 0.01, 0.36, faces={'py'})
        self.top_y = self.H

    def build(self):
        self.facade()
        self.body()
        self.foundation()
        self.roof()
        self.extras()
        for d in self.doors:
            d['moon'] = False
            self.door_leaf(d)
        return self.g


class Church(arch.Building):
    """the Eglise Saint-Ignace: arch.Building's walls, roof and stoop, Gothic window heads, a standing-seam roof,
    the steeple over the front"""

    def window(self, h, kind):
        super().window(h, kind)
        if not h['p'].get('gothic'):
            return
        g = self.g
        u0, u1, y1 = h['u0'], h['u1'], h['y1']
        w = u1 - u0
        uc, rise = (u0 + u1) / 2, w * math.sin(math.pi / 3)
        n = 7
        # an equilateral lancet: two arcs of radius w struck from the opposite jambs, meeting at the apex
        left = [(u1 + w * math.cos(t), y1 + w * math.sin(t)) for t in np.linspace(math.pi, 2 * math.pi / 3, n + 1)]
        right = [(u0 + w * math.cos(t), y1 + w * math.sin(t)) for t in np.linspace(math.pi / 3, 0.0, n + 1)]
        outline = left + right[1:]
        with g.tinted(self.trim_c):
            # a moulded band round the head, proud of the siding, and a mullion up the middle
            for i in range(len(outline) - 1):
                a = np.array([outline[i][0], outline[i][1], 0.05])
                b = np.array([outline[i + 1][0], outline[i + 1][1], 0.05])
                m, Lg = lib.along(a, b)
                with g.at(m @ T(Lg / 2, 0, 0)):
                    g.box('bld_paint', Lg + 0.04, 0.09, 0.03, grain='x')
            g.boxat('bld_paint', uc, y1 + rise / 2 - 0.02, 0.045, 0.035, rise, 0.02, grain='y')
            g.boxat('bld_paint', uc, y1 + 0.02, 0.045, w + 0.1, 0.05, 0.03, grain='x')
        # the glass of the head, facing out (clockwise outline seen from the front: reversed)
        pts = [(x, y, 0.036) for x, y in outline][::-1]
        uv = [((x - u0) / w, 0.88 + 0.12 * (y - y1) / rise) for x, y, _ in pts]
        g.add('bld_glass', pts, [tuple(range(len(pts)))], uv, smooth=False)

    def roof(self):
        super().roof()
        g, W, D, E, R, ov = self.g, self.W, self.D, self.E, self.R, self.ov
        hw, hd = W / 2 + ov, D / 2 + ov
        ye = E - ov * self.pitch
        with g.tinted(lin((0.8, 0.82, 0.84))):
            z = -hd + 0.25
            while z < hd - 0.1:
                for s in (-1, 1):
                    a = np.array([s * (hw - 0.02), ye + 0.025, z])
                    b = np.array([s * 0.12, R - 0.12 * self.pitch + 0.05, z])
                    g.tube('bld_metal', [a, b], 0.014, seg=3, smooth=False)
                z += 0.55

    def steeple(self):
        g, sp = self.g, self.sp
        W, D, E, R = self.W, self.D, self.E, self.R
        tw, zc = 3.2, D / 2 - 1.6 - 0.45   # behind the front rake
        y0 = E + (W / 2 - tw / 2) * self.pitch - 0.15
        tb = R - 1.2
        top = tb + 4.6
        white, trim = self.wall_c, self.trim_c
        for r in (0.0, math.pi / 2, math.pi, -math.pi / 2):
            M = T(0, 0, zc) @ Ry(r) @ T(0, 0, tw / 2)
            lv = {'u0': -0.65, 'u1': 0.65, 'y0': tb + 1.3, 'y1': tb + 3.5, 'door': False, 'p': {}}
            with g.at(M):
                self.lap_wall('t', tw, [lv], y0, top - 0.3, 'bld_paint', white)
                with g.tinted(trim):
                    g.boxat('bld_paint', tw / 2 - 0.05, (y0 + top) / 2, 0.045, 0.12, top - y0, 0.03, grain='y')
                    g.boxat('bld_paint', tw / 2 + 0.017, (y0 + top) / 2, -0.03, 0.03, top - y0, 0.12, grain='y')
                    # the belfry opening: reveals, a pointed head, louvres
                    u0, u1, a, b = lv['u0'], lv['u1'], lv['y0'], lv['y1']
                    for p, q, c2, d2 in (((u0, a, 0), (u0, a, -0.3), (u0, b, -0.3), (u0, b, 0)), ((u1, a, -0.3), (u1, a, 0), (u1, b, 0), (u1, b, -0.3)),
                                         ((u0, a, -0.3), (u0, a, 0), (u1, a, 0), (u1, a, -0.3))):
                        quad_uv(g, 'bld_paint', p, q, c2, d2)
                    g.boxat('bld_paint', 0, b + 0.05, 0.02, 1.6, 0.1, 0.06, grain='x')
                    poly_uv(g, 'bld_paint', [(u0 - 0.15, b + 0.1, 0.04), (u1 + 0.15, b + 0.1, 0.04), (0, b + 0.75, 0.04)], want=(0, 0, 1))
                    for k in range(8):
                        yy = a + 0.15 + k * 0.26
                        with g.at(T(0, yy, -0.12) @ Rx(0.6)):
                            g.box('bld_paint', u1 - u0, 0.2, 0.02, grain='x')
                    for s in (-1, 1):
                        g.boxat('bld_paint', s * 0.75, (a + b) / 2, 0.02, 0.1, b - a + 0.1, 0.05, grain='y')
                with g.tinted((0.08, 0.08, 0.08)):
                    quad_uv(g, 'bld_dark', (u0, a, -0.3), (u1, a, -0.3), (u1, b, -0.3), (u0, b, -0.3), want=(0, 0, 1))
                # the cornice round the top of the tower
                with g.tinted(trim):
                    g.boxat('bld_paint', 0, top - 0.22, 0.03, tw + 0.06, 0.24, 0.06, grain='x')
                    g.boxat('bld_paint', 0, top - 0.05, 0.12, tw + 0.3, 0.12, 0.24, grain='x', bevel=0.015)
        # a low square cap and the octagonal spire, its ball and cross
        silver = lin((0.82, 0.84, 0.86))
        with g.tinted(silver):
            for r in (0.0, math.pi / 2, math.pi, -math.pi / 2):
                R4 = Ry(r)[:3, :3]
                a = R4 @ np.array([-tw / 2 - 0.15, 0, tw / 2 + 0.15]) + np.array([0, top + 0.01, zc])
                b = R4 @ np.array([tw / 2 + 0.15, 0, tw / 2 + 0.15]) + np.array([0, top + 0.01, zc])
                c = np.array([0, top + 0.75, zc])
                poly_uv(g, 'bld_metal', [a, b, c], want=R4 @ np.array([0, 1, 0.8]))
            with g.at(T(0, top + 0.35, zc) @ Ry(math.pi / 8)):
                g.lathe('bld_metal', [(1.0, 0.0), (0.92, 0.6), (0.62, 2.2), (0.3, 5.0), (0.06, 7.4), (0.0, 7.5)], seg=8, smooth=False)
        with g.tinted(lin((0.75, 0.6, 0.3))):
            with g.at(T(0, top + 7.8, zc)):
                g.lathe('bld_metal', [(0.0, -0.18), (0.1, -0.14), (0.16, 0.0), (0.1, 0.14), (0.0, 0.18)], seg=10)
        with g.tinted((0.12, 0.12, 0.12)):
            g.boxat('bld_metal', 0, top + 8.75, zc, 0.08, 1.7, 0.08, grain='y')
            g.boxat('bld_metal', 0, top + 9.15, zc, 0.8, 0.08, 0.08, grain='x')

    def door_leaf(self, d):
        if d['w'] > 1.4:
            # a pair of leaves
            h = d['w'] / 2
            super().door_leaf(dict(d, w=h))
            c, s = math.cos(d['ry']), math.sin(d['ry'])
            super().door_leaf(dict(d, w=h, x=d['x'] + c * h, z=d['z'] - s * h))
            return
        super().door_leaf(d)

    def build(self):
        super().build()
        self.steeple()
        return self.g


def town_house(name, W, D, wall_c, trim_c, roof='bld_shingle', roof_c=(0.65, 0.63, 0.62), **kw):
    sp = dict(name=name, w=W, d=D, e=3.0, pitch=0.84, found=0.6, porch=2.2, wall='clap', wall_c=wall_c, trim_c=trim_c, roof=roof,
              roof_c=roof_c, static_doors=True, door_style='panel', attic=0.7,
              open=[dict(side='f', x=0, door=True, w=0.9, h=2.1), dict(side='f', x=-W / 4, y0=0.4, h=1.3), dict(side='f', x=W / 4, y0=0.4, h=1.3),
                    dict(side='l', x=0, y0=0.5, h=1.1), dict(side='r', x=0, y0=0.5, h=1.1),
                    dict(side='b', x=-W / 4, y0=0.5, h=1.1), dict(side='b', x=W / 4, y0=0.5, h=1.1)],
              chimney=[W / 4, -D / 4], chimney_mat='bld_brick', meter=('l', -D / 2 + 1.0), vent=(-W / 4, D / 6))
    sp.update(kw)
    return sp


CREAM = (0.92, 0.86, 0.7)
WHITE = (0.93, 0.92, 0.9)
TRIM_RED = (0.55, 0.16, 0.12)
TRIM_GREEN = (0.2, 0.32, 0.24)
TRIM_BROWN = (0.38, 0.28, 0.2)

SPECS = {
    # Chez Ginette: a cream clapboard false front, red trim, the awning over the windows (the game's)
    'town_diner': dict(kind='shop', w=15, d=12, h=5.2, e=4.0, storeys=1, wall='clap', wall_c=CREAM, trim_c=TRIM_RED, door=-2.2,
                       door_c=TRIM_RED, stack=(4.5, -3.5), vents=[(-3, -2), (2, -4)], meter=('r', 2.0)),
    # the hardware: two storeys of brick, a green storefront
    'town_hardware': dict(kind='shop', w=13, d=14, h=8.3, e=7.0, storeys=2, wall='brick', wall_c=(0.85, 0.8, 0.76), trim_c=TRIM_GREEN, door=0,
                          upper=4, door_c=TRIM_GREEN, vents=[(-2, -3)]),
    # the post office: green clapboard, white trim
    'town_post': dict(kind='shop', w=10, d=10, h=5.4, e=4.2, storeys=1, wall='clap', wall_c=(0.5, 0.62, 0.52), trim_c=WHITE, door=1.6,
                      door_c=(0.2, 0.3, 0.25)),
    # Hotel Grosnez: two storeys of red clapboard, six upper windows
    'town_hotel': dict(kind='shop', w=18, d=14, h=8.8, e=7.4, storeys=2, wall='clap', wall_c=(0.62, 0.2, 0.15), trim_c=WHITE, door=3.5,
                       upper=6, door_c=(0.3, 0.12, 0.1), stack=(-5, -4), vents=[(3, -2), (5, -5)]),
    # the bait shop and laundromat: blue clapboard
    'town_bait': dict(kind='shop', w=12, d=12, h=5.0, e=4.0, storeys=1, wall='clap', wall_c=(0.5, 0.62, 0.72), trim_c=WHITE, door=-1.5,
                      door_c=(0.22, 0.4, 0.35), vents=[(-2, -3), (3, -3)], meter=('l', -2.0)),
    # the old magasin general: weathered stained siding, brown trim
    'town_general': dict(kind='shop', w=10, d=10, h=5.4, e=4.2, storeys=1, wall='stain', wall_c=(0.6, 0.52, 0.42), trim_c=TRIM_BROWN, door=0,
                         door_c=TRIM_BROWN, roof_c=(0.55, 0.45, 0.38), roof='bld_corr_rust'),
    # the Gaz Bar's kiosk (depanneur): white boards, red trim
    'town_kiosk': dict(kind='shop', w=10, d=7, h=4.4, e=3.6, storeys=1, wall='clap', wall_c=(0.9, 0.88, 0.84), trim_c=TRIM_RED, door=-2.4,
                       door_c=TRIM_RED, meter=('r', 1.5)),
    # the houses along Main Street, gable end to the street, a porch
    'town_house_w': town_house('town_house_w', 8, 8, (0.85, 0.68, 0.32), WHITE),
    'town_house_e1': town_house('town_house_e1', 8.5, 9, CREAM, TRIM_GREEN, roof='bld_corr', roof_c=(0.45, 0.55, 0.45), shutters=TRIM_GREEN),
    'town_house_e2': town_house('town_house_e2', 8, 8, (0.62, 0.2, 0.15), WHITE, shutters=WHITE),
    # the church
    'town_church': dict(kind='church', w=11, d=19, e=6.2, pitch=1.0, found=0.45, wall='clap', wall_c=WHITE, trim_c=WHITE, roof='bld_metal',
                        roof_c=(0.82, 0.84, 0.86), static_doors=True, door_style='solid', door_c=(0.55, 0.16, 0.12), gutters=False, ov=0.4,
                        open=[dict(side='f', x=0, door=True, w=1.8, h=2.95), dict(side='f', x=-3.1, y0=1.55, h=2.6, gothic=True),
                              dict(side='f', x=3.1, y0=1.55, h=2.6, gothic=True)]
                        + [dict(side=s, x=u, w=1.1, y0=1.15, h=3.0, gothic=True) for s in ('l', 'r') for u in (-6.7, -2.3, 2.1, 6.5)]),
}


def make(name, seed):
    sp = dict(SPECS[name]); sp['name'] = name
    kind = sp.pop('kind', 'house')
    if kind == 'shop':
        b = Shop(sp, seed=seed)
    elif kind == 'church':
        b = Church(sp, seed=seed)
    else:
        b = arch.Building(sp, seed=seed)
    return b


# ---------------------------------------------------------------------------------------------- the Gaz Bar canopy
def canopy(CW=12.0, CD=7.4, CH=4.7):
    """the gas bar's canopy: a steel-framed deck on four square columns on concrete bollard bases; a fascia band (the
    game lays its painted sign over the long faces), a drip edge and cap flashing, a ribbed metal soffit with a frame,
    a downspout down one column. Origin on the forecourt at the canopy's centre."""
    g = arch.BGeo()
    cream, red, steel = lin((0.93, 0.9, 0.84)), lin((0.62, 0.15, 0.12)), lin((0.42, 0.43, 0.44))
    hx, hz = CW / 2, CD / 2
    y0, y1 = CH, CH + 0.7
    # fascia band all round (the long faces carry the game's sign; the short ends show cream with red stripes)
    with g.tinted(cream):
        for s in (-1, 1):
            quad_uv(g, 'bld_paint', (-hx, y0, s * hz), (hx, y0, s * hz), (hx, y1, s * hz), (-hx, y1, s * hz), want=(0, 0, s))
            quad_uv(g, 'bld_paint', (s * hx, y0, -hz), (s * hx, y0, hz), (s * hx, y1, hz), (s * hx, y1, -hz), want=(s, 0, 0))
    with g.tinted(red):
        for s in (-1, 1):
            for yy in (y0 + 0.06, y1 - 0.06):
                g.boxat('bld_paint', s * (hx + 0.006), yy, 0, 0.012, 0.08, CD - 0.02)
    # cap flashing over the top edge, a drip edge under the bottom edge, the roof deck (a membrane, slightly sloped)
    with g.tinted(steel):
        for s in (-1, 1):
            g.boxat('bld_metal', 0, y1 + 0.03, s * (hz + 0.02), CW + 0.08, 0.06, 0.08, grain='x')
            g.boxat('bld_metal', s * (hx + 0.02), y1 + 0.03, 0, 0.08, 0.06, CD + 0.08, grain='z')
            g.boxat('bld_metal', 0, y0 - 0.02, s * (hz + 0.015), CW + 0.06, 0.04, 0.05, grain='x')
            g.boxat('bld_metal', s * (hx + 0.015), y0 - 0.02, 0, 0.05, 0.04, CD + 0.06, grain='z')
    with g.tinted(lin((0.55, 0.55, 0.53))):
        quad_uv(g, 'bld_concrete', (-hx, y1 - 0.05, hz), (hx, y1 - 0.05, hz), (hx, y1 - 0.02, -hz), (-hx, y1 - 0.02, -hz), want=(0, 1, 0))
    # the soffit: ribbed metal panels running across, a frame round them, a centre beam
    with g.tinted(lin((0.9, 0.89, 0.86))):
        quad_uv(g, 'bld_corr', (-hx, y0 + 0.002, -hz), (hx, y0 + 0.002, -hz), (hx, y0 + 0.002, hz), (-hx, y0 + 0.002, hz), want=(0, -1, 0))
    with g.tinted(cream):
        for s in (-1, 1):
            g.boxat('bld_paint', 0, y0 - 0.04, s * (hz - 0.06), CW, 0.08, 0.12, grain='x', faces={'ny', 'pz', 'nz'})
            g.boxat('bld_paint', s * (hx - 0.06), y0 - 0.04, 0, 0.12, 0.08, CD - 0.24, grain='z', faces={'ny', 'px', 'nx'})
        g.boxat('bld_paint', 0, y0 - 0.06, 0, CW - 0.24, 0.12, 0.2, grain='x', faces={'ny', 'pz', 'nz'})
    # four square steel columns with cap and base plates on round concrete bollard bases
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (hx - 1.2), sz * (hz - 1.0)
            with g.tinted(lin((0.86, 0.85, 0.82))):
                with g.at(T(x, 0, z)):
                    g.lathe('bld_concrete', [(0.0, 0.0), (0.3, 0.0), (0.3, 0.62), (0.27, 0.68), (0.0, 0.68)], seg=20)
            with g.tinted(lin((0.2, 0.32, 0.26))):
                g.boxat('bld_metal', x, 0.69, z, 0.4, 0.02, 0.4)
                for (dx, dz) in ((0.15, 0.15), (-0.15, 0.15), (0.15, -0.15), (-0.15, -0.15)):
                    g.boxat('bld_metal', x + dx, 0.71, z + dz, 0.03, 0.03, 0.03)
                g.boxat('bld_metal', x, (0.7 + y0) / 2, z, 0.26, y0 - 0.7, 0.26, grain='y', bevel=0.015)
                g.boxat('bld_metal', x, y0 - 0.12, z, 0.4, 0.02, 0.4)
            # yellow-and-black impact guard on the bollard
            with g.tinted(lin((0.85, 0.7, 0.1))):
                with g.at(T(x, 0.3, z)):
                    g.lathe('bld_paint', [(0.0, 0.0), (0.305, 0.0), (0.305, 0.12), (0.0, 0.12)], seg=20)
    # a downspout from the deck down the back-left column onto the forecourt
    with g.tinted(lin((0.2, 0.32, 0.26))):
        x, z = -(hx - 1.2) - 0.19, -(hz - 1.0)
        g.tube('bld_metal', [(x, y1 - 0.1, -hz + 0.2), (x, y0 - 0.2, -hz + 0.2), (x, y0 - 0.5, z), (x, 0.75, z), (x + 0.05, 0.69, z + 0.25)], 0.045, seg=8, smooth=True)
    return g
