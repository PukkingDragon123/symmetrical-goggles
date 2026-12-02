"""The cabin shell: saddle-notched round-log walls with chinking, log gables, purlin roof with roof boards and cedar
shakes, the porch (deck, posts, truss, rails, steps), windows (bucks, casing, sashes, glass), the door frame and the
door leaf (its own node, origin on the hinge), the fieldstone footing, the floor and the stovepipe.
"""
import math
import numpy as np
from lib import T, Ry, Rx, Rz, Rng, along, vnoise1, vnoise2
from plan import *  # noqa: F401,F403

# linear vertex-colour tints (multiply the textures)
EXT = (0.93, 0.9, 0.86)
INT = (1.0, 0.72, 0.44)


def wpt(wall, u, y, n):
    """wall coordinates (u along the wall, y up, n outward from the wall centreline) -> cabin local"""
    if wall == 'front':
        return (u, y, D / 2 + n)
    if wall == 'back':
        return (u, y, -D / 2 - n)
    if wall == 'left':
        return (-W / 2 - n, y, u)
    return (W / 2 + n, y, u)


def outward(wall):
    return {'front': (0, 0, 1), 'back': (0, 0, -1), 'left': (-1, 0, 0), 'right': (1, 0, 0)}[wall]


def wall_len(wall):
    return W if wall in ('front', 'back') else D


def openings_on(wall, k):
    return [o for o in OPENINGS if o['wall'] == wall and o['k0'] <= k <= o['k1']]


def log_colour(rng, y, interior_span, wall, under_porch=False):
    """per-log tone; returns colfn(x_local, n_local, M) closure builder"""
    t = rng.u(-1, 1)
    ext = np.array(EXT) * (1 + 0.07 * t)
    # splash zone near the ground: darker, a little green
    if y < 0.9:
        ext = ext * np.array([0.82, 0.86, 0.8])
    if under_porch:
        ext = ext * np.array([1.0, 0.93, 0.84])
    intc = np.array(INT) * (1 + 0.06 * rng.u(-1, 1))
    return ext, intc


def make_colfn(M, wall, a_in, b_in, ext, intc):
    """colour by world normal: faces pointing into the room within the interior span get the honey interior tone"""
    o = np.array(outward(wall), float)
    R3 = M[:3, :3]
    def f(x, n):
        if x < 0:  # caps
            return ext * 0.95
        wn = R3 @ n
        inside = a_in <= x <= b_in and np.dot(wn, o) < -0.05
        return intc if inside else ext
    return f


# ---------------------------------------------------------------------------------------------- walls
def walls(g, rec):
    rng = Rng(41)
    spans = {}  # (wall, k) -> list of (u0, u1) actually built (for the chinking)
    def build_course(wall, k, y, u0, u1, gable=None):
        L = wall_len(wall)
        cuts = openings_on(wall, k) if gable is None else []
        segs = [(u0, u1)]
        for o in cuts:
            a, b = o['c'] - o['w'] / 2, o['c'] + o['w'] / 2
            nxt = []
            for s0, s1 in segs:
                if a > s0: nxt.append((s0, min(a, s1)))
                if b < s1: nxt.append((max(b, s0), s1))
            segs = nxt
        built = []
        r = R * rng.u(0.92, 1.08) * (1.1 if (k == 0 and wall in ('left', 'right')) else 1.0)
        taper = 0.08 * (1 if (k + (wall in ('left', 'right'))) % 2 else -1)
        seed = rng.i(1, 99999)
        ext, intc = log_colour(rng, y, None, wall, under_porch=False)
        for (s0, s1) in segs:
            if s1 - s0 < 0.06:
                continue
            a = np.array(wpt(wall, s0, y, 0.0)); b = np.array(wpt(wall, s1, y, 0.0))
            M, Ln = along(a, b)
            inside0, inside1 = (-L / 2 + R) - s0, (L / 2 - R) - s0
            # along() maps +X onto a->b; for walls whose u runs against the build direction this is still u order
            colfn = make_colfn(g.stack[-1] @ M, wall, inside0, inside1, ext, intc)
            cutA = cutB = None
            capA = capB = True
            if gable is not None:
                cutA, cutB = gable
            # cut ends at openings are hidden by the bucks: no caps there
            if any(abs(s0 - (o['c'] + o['w'] / 2)) < 1e-6 for o in cuts):
                capA = False
            if any(abs(s1 - (o['c'] - o['w'] / 2)) < 1e-6 for o in cuts):
                capB = False
            with g.at(M):
                g.log('wood', Ln, r, seed=seed, seg=14, ring=0.25, taper=taper if gable is None else 0.0, lump=0.035,
                      bow=0.012, capA=capA, capB=capB, cutA=cutA, cutB=cutB, colfn=colfn, uvo=(rng.u(0, 3), rng.u(0, 3)))
            built.append((s0, s1))
        spans[(wall, k)] = (built, r)
        return built

    # side walls: NC courses; the plate (top course) runs out over the porch to the posts
    for wall in ('left', 'right'):
        for k in range(NC):
            ja, jb = rng.u(-0.12, 0.1), rng.u(-0.12, 0.1)
            u0 = -D / 2 - OH + ja
            u1 = (ZP + 0.28) if k == NC - 1 else D / 2 + OH + jb
            build_course(wall, k, ySide(k), u0, u1)
    # end walls: full courses below the eave, then the log gables cut to the roof
    for wall in ('front', 'back'):
        k = 0
        while True:
            y = yEnd(k)
            if k <= NC - 2:
                ja, jb = rng.u(-0.12, 0.1), rng.u(-0.12, 0.1)
                build_course(wall, k, y, -W / 2 - OH + ja, W / 2 + OH + jb)
            else:
                hx = W / 2 - (y - EAVE) / K
                if hx < 0.32:
                    break
                n = math.hypot(K, 1.0)
                build_course(wall, k, y, -hx, hx, gable=((-K / n, 1 / n), (K / n, 1 / n)))
            k += 1
        spans[(wall, 'top')] = k - 1
    return spans


def chinking(g, spans):
    """recessed mortar strips between the logs on both faces of every wall"""
    d = R * 0.68
    for wall in ('front', 'back', 'left', 'right'):
        yc = yEnd if wall in ('front', 'back') else ySide
        kmax = spans.get((wall, 'top'), NC - 1)
        L = wall_len(wall)
        for k in range(0, kmax):
            lo = spans.get((wall, k)); hi = spans.get((wall, k + 1))
            if not lo or not hi:
                continue
            y0, y1 = yc(k) + 0.03, yc(k + 1) - 0.03
            # the strip spans where both logs exist, clipped to the corners
            for (a0, a1) in lo[0]:
                for (b0, b1) in hi[0]:
                    u0 = max(a0, b0, -L / 2 - 0.05); u1 = min(a1, b1, L / 2 + 0.05)
                    if u1 - u0 < 0.05:
                        continue
                    for side in (1, -1):
                        n = side * d
                        p = [wpt(wall, u0, y0, n), wpt(wall, u1, y0, n), wpt(wall, u1, y1, n), wpt(wall, u0, y1, n)]
                        uv = [(u0 / 0.8, y0 / 0.8), (u1 / 0.8, y0 / 0.8), (u1 / 0.8, y1 / 0.8), (u0 / 0.8, y1 / 0.8)]
                        # face outward on the outer side, inward on the inner side
                        o = np.array(outward(wall))
                        nrm = np.cross(np.subtract(p[1], p[0]), np.subtract(p[3], p[0]))
                        if np.dot(nrm, o) * side < 0:
                            p = p[::-1]; uv = uv[::-1]
                        tint = (0.95, 0.92, 0.86) if side > 0 else (0.9, 0.84, 0.74)
                        with g.tinted(tint):
                            g.poly('chink', p, uv)


def wall_colliders(rec):
    th = R + 0.02
    hW, hD = W / 2 + R, D / 2 + R
    top = EAVE + 0.05
    rec.box(0, top / 2, -D / 2, hW, top / 2, th)
    rec.box(-W / 2, top / 2, 0, th, top / 2, hD)
    rec.box(W / 2, top / 2, 0, th, top / 2, hD)
    door = OPENINGS[0]
    dx0, dx1 = door['c'] - door['w'] / 2 + 0.03, door['c'] + door['w'] / 2 - 0.03
    rec.box((-hW + dx0) / 2, top / 2, D / 2, (dx0 + hW) / 2, top / 2, th)
    rec.box((dx1 + hW) / 2, top / 2, D / 2, (hW - dx1) / 2, top / 2, th)
    dy1 = opening_y(door)[1]
    rec.box(door['c'], (dy1 + top) / 2, D / 2, door['w'] / 2, (top - dy1) / 2, th)
    # gables (keep thrown things in / out)
    for z in (-D / 2, D / 2):
        pts = []
        for x, y in ((-W / 2, EAVE), (W / 2, EAVE), (0, RIDGE)):
            pts += [x, y, z - th, x, y, z + th]
        rec.hull(pts)


# ---------------------------------------------------------------------------------------------- openings
def openings(g, rec):
    rng = Rng(77)
    door_info = None
    for o in OPENINGS:
        y0, y1 = opening_y(o)
        w = o['w']
        h = y1 - y0
        wall = o['wall']
        c = o['c']
        # frame: local x along the wall (u), local z outward
        ox, oy, oz = wpt(wall, c, 0.0, 0.0)
        ang = {'front': 0.0, 'back': math.pi, 'left': -math.pi / 2, 'right': math.pi / 2}[wall]
        M = T(ox, 0, oz) @ Ry(ang)
        if wall == 'left':
            # wall u runs along +z on the side walls; local +x of this frame (after the yaw) points to -z... keep the
            # opening symmetric, it does not matter which way local x runs
            pass
        dep = 2 * R + 0.03
        with g.at(M):
            with g.tinted((0.86, 0.8, 0.72)):
                # bucks: jambs, head, sill (rough sawn, full wall depth)
                for s in (-1, 1):
                    g.boxat('wood', s * (w / 2 + 0.025), y0 + h / 2, 0, 0.05, h + 0.1, dep, grain='y', bevel=0.003, uvo=(rng.u(0, 3), 0))
                g.boxat('wood', 0, y1 + 0.03, 0, w + 0.1, 0.06, dep, grain='x', bevel=0.003, uvo=(rng.u(0, 3), 0))
                if o['kind'] == 'window':
                    g.boxat('wood', 0, y0 - 0.03, 0, w + 0.1, 0.06, dep, grain='x', bevel=0.003)
            # casings, outside (grey) and inside (honey)
            for side, tint in ((1, (0.8, 0.78, 0.74)), (-1, (0.95, 0.72, 0.48))):
                zf = side * (R + 0.012)
                cw = 0.11
                with g.tinted(tint):
                    for s in (-1, 1):
                        g.boxat('wood', s * (w / 2 + cw / 2), (y0 + y1 + 0.1) / 2 - (0.0 if o['kind'] == 'window' else 0.02), zf, cw, h + 0.1 + (0.16 if o['kind'] == 'window' else 0.12), 0.03, grain='y', bevel=0.004, uvo=(rng.u(0, 3), 0))
                    g.boxat('wood', 0, y1 + 0.11, zf + side * 0.004, w + 2 * cw + 0.04, 0.14, 0.035, grain='x', bevel=0.005, uvo=(rng.u(0, 3), 0))
                    if o['kind'] == 'window':
                        if side > 0:
                            # sloped sill outside
                            with g.at(T(0, y0 - 0.04, R + 0.06) @ Rx(0.12)):
                                g.box('wood', w + 2 * cw + 0.08, 0.04, 0.16, grain='x', bevel=0.005, uvo=(rng.u(0, 3), 0))
                        else:
                            # stool (inside sill shelf) and apron
                            g.boxat('wood', 0, y0 - 0.02, -R - 0.05, w + 0.22, 0.035, 0.16, grain='x', bevel=0.005, uvo=(rng.u(0, 3), 0))
                            g.boxat('wood', 0, y0 - 0.1, -R - 0.012, w + 0.1, 0.12, 0.025, grain='x', bevel=0.004)
            if o['kind'] == 'window':
                window_sash(g, rng, w, y0, y1, o.get('panes', (2, 2)))
                # lamplight spilling out of the window at night (a spot just outside the glass, aimed out and down)
                rec.push(M)
                rec.light(o['name'] + '_spill', 'spot', 0, (y0 + y1) / 2, R + 0.08, [1.0, 0.62, 0.3], 7.0, 9.0, 1.6, False, role='spill',
                          target=[float(v) for v in (M[:3, :3] @ np.array((0, 0.0, 3.2)) + M[:3, 3])])
                rec.pop()
            else:
                # threshold
                with g.tinted((0.75, 0.7, 0.62)):
                    g.boxat('wood', 0, FLOOR - 0.005, 0.02, w + 0.06, 0.04, dep + 0.06, grain='x', bevel=0.006)
                door_info = dict(M=M, w=w, y0=y0, y1=y1)
    return door_info


def window_sash(g, rng, w, y0, y1, panes):
    """a fixed sash in the middle of the wall: frame, muntins, glass panes (outside face + inside face)"""
    h = y1 - y0
    fw = 0.055
    zc = 0.0
    nx, ny = panes
    iw, ih = w - 2 * fw, h - 2 * fw
    with g.tinted((0.62, 0.58, 0.52)):
        # stiles and rails
        g.boxat('wood', -w / 2 + fw / 2, y0 + h / 2, zc, fw, h, 0.05, grain='y', bevel=0.004)
        g.boxat('wood', w / 2 - fw / 2, y0 + h / 2, zc, fw, h, 0.05, grain='y', bevel=0.004)
        g.boxat('wood', 0, y0 + fw / 2 + 0.01, zc, w - 2 * fw, fw + 0.02, 0.05, grain='x', bevel=0.004)
        g.boxat('wood', 0, y1 - fw / 2, zc, w - 2 * fw, fw, 0.05, grain='x', bevel=0.004)
        for i in range(1, nx):
            x = -iw / 2 + iw * i / nx
            g.boxat('wood', x, y0 + h / 2, zc, 0.022, ih, 0.035, grain='y', bevel=0.003)
        for j in range(1, ny):
            y = y0 + fw + ih * j / ny
            g.boxat('wood', 0, y, zc, iw, 0.022, 0.035, grain='x', bevel=0.003)
    # glass: one quad each side over the whole opening (the muntins sit in front)
    xa, xb = -iw / 2, iw / 2
    ya, yb = y0 + fw, y1 - fw
    g.quad('glass_out', (xa, ya, zc + 0.004), (xb, ya, zc + 0.004), (xb, yb, zc + 0.004), (xa, yb, zc + 0.004), (0, 0), (1, 0), (1, 1), (0, 1))
    g.quad('glass_in', (xb, ya, zc - 0.004), (xa, ya, zc - 0.004), (xa, yb, zc - 0.004), (xb, yb, zc - 0.004), (0, 0), (1, 0), (1, 1), (0, 1))


def door_leaf(g, info):
    """the plank door, built in its own node with the hinge at the origin (the game swings it about local Y)"""
    w, y0, y1 = info['w'], info['y0'], info['y1']
    lw = w - 0.03
    lh = (y1 - y0) - 0.035
    t = 0.045
    rng = Rng(13)
    # leaf frame: origin at the hinge axis (on the leaf's inner face, bottom), leaf along +x, outside = +z
    nb = 5
    bw = lw / nb
    for i in range(nb):
        tint = np.array((0.82, 0.78, 0.72)) * (1 + 0.06 * rng.u(-1, 1))
        with g.tinted(tuple(tint)):
            g.boxat('wood', bw * (i + 0.5), lh / 2 + 0.01, t / 2, bw - 0.004, lh, t, grain='y', bevel=0.004, uvo=(rng.u(0, 4), rng.u(0, 4)))
    # Z brace on the inside face: two ledges and a diagonal
    with g.tinted((0.95, 0.74, 0.5)):
        for y in (0.28, lh - 0.3):
            g.boxat('wood', lw / 2, y, -0.014, lw - 0.08, 0.14, 0.028, grain='x', bevel=0.005)
        a = np.array((0.08, 0.36, -0.016)); b = np.array((lw - 0.08, lh - 0.38, -0.016))
        g.board('wood', a, b, 0.12, 0.028, up=(0, 0, 1))
    # strap hinges (outside, toward the hinge side) and the pull + thumb latch
    with g.tinted((0.16, 0.15, 0.14)):
        for y in (0.3, lh - 0.32):
            g.boxat('metal', 0.32, y, t + 0.004, 0.62, 0.045, 0.006, grain='x')
            g.boxat('metal', 0.012, y, t / 2, 0.03, 0.06, t + 0.02, grain='y')
            for k in range(4):
                g.boxat('metal', 0.08 + k * 0.15, y, t + 0.009, 0.014, 0.014, 0.006)
        # pull handle outside
        hx = lw - 0.12
        g.tube('metal', [(hx, 1.0, t + 0.004), (hx, 1.02, t + 0.055), (hx, 1.2, t + 0.06), (hx, 1.22, t + 0.004)], 0.009, seg=6)
        g.boxat('metal', hx, 1.24, t + 0.004, 0.03, 0.05, 0.008)
        # latch bar inside
        g.boxat('metal', lw - 0.2, 1.12, -0.03, 0.3, 0.02, 0.012, grain='x')
    return lw, lh, t


# ---------------------------------------------------------------------------------------------- floor + footing
def floor(g, rec):
    x0, x1, z0, z1 = IN['x0'] - 0.04, IN['x1'] + 0.04, IN['z0'] - 0.04, IN['z1'] + 0.04
    with g.tinted((0.92, 0.84, 0.74)):
        # planks run front to back (texture v along z)
        g.quad('floor', (x0, FLOOR, z1), (x1, FLOOR, z1), (x1, FLOOR, z0), (x0, FLOOR, z0),
               (x0 / 2, z1 / 2), (x1 / 2, z1 / 2), (x1 / 2, z0 / 2), (x0 / 2, z0 / 2))
    rec.box(0, FLOOR / 2, 0, W / 2, FLOOR / 2, D / 2)


def footing(g, rec):
    rng = Rng(5)
    # dry-stacked fieldstone skirting under the walls, lumpy
    def skirt(wall, u0, u1, ytop):
        n = max(2, int((u1 - u0) / 0.12))
        th = 0.2
        for side in (1, -1):
            pts = []
            for i in range(n + 1):
                u = u0 + (u1 - u0) * i / n
                row = []
                for j, y in enumerate(np.linspace(-0.12, ytop, 5)):
                    bulge = 0.03 * vnoise2(u * 3.1, y * 5.0, 7 + side) + 0.012 * vnoise2(u * 11, y * 13, 9)
                    taper = 1.0 - 0.25 * (y / max(ytop, 0.1))
                    row.append(wpt(wall, u, y, side * (th * taper + bulge)))
                pts.append(row)
            V, UV, F = [], [], []
            for i, row in enumerate(pts):
                for j, p in enumerate(row):
                    V.append(p); u = u0 + (u1 - u0) * i / n
                    UV.append((u / 1.4, p[1] / 1.4))
            m = 5
            for i in range(n):
                for j in range(m - 1):
                    a = i * m + j
                    f = (a, a + m, a + m + 1, a + 1)
                    # orient outward for side>0
                    pa, pb, pd = np.array(V[f[0]]), np.array(V[f[1]]), np.array(V[f[3]])
                    nn = np.cross(pb - pa, pd - pa)
                    o = np.array(outward(wall)) * side
                    F.append(f if np.dot(nn, o) > 0 else f[::-1])
            with g.tinted((0.8, 0.78, 0.74)):
                g.add('stone', V, F, UV)
    for wall in ('left', 'right'):
        skirt(wall, -D / 2 - 0.15, D / 2 + 0.15, ySide(0) - R * 0.6)
    for wall in ('front', 'back'):
        skirt(wall, -W / 2 - 0.1, W / 2 + 0.1, yEnd(0) - R * 0.6)
    # big corner stones under the crossing log ends
    for sx in (-1, 1):
        for sz in (-1, 1):
            with g.at(T(sx * W / 2, 0.02, sz * D / 2)):
                with g.tinted((0.82, 0.8, 0.76)):
                    g.stone('stone', rng, 0.62, 0.42, 0.6, sub=2, rough=0.16)


# ---------------------------------------------------------------------------------------------- roof
def roof(g, rec, pipe_xz):
    rng = Rng(99)
    # purlins + ridge pole (logs along z, out to the porch front and the back overhang)
    purl = [(0.0, 0.16), (-1.36, 0.135), (1.36, 0.135)]
    for x, r in purl:
        y = deckY(x) - r * 0.92
        ext, intc = np.array(EXT), np.array(INT)
        def colfn(xl, n, a=ZB, ext=ext, intc=intc):
            if xl < 0:
                return ext * 0.9
            z = a + xl
            return intc * 0.82 if -D / 2 + R < z < D / 2 - R else ext * np.array([1.0, 0.95, 0.88])
        g.logAB('wood', (x, y, ZB - 0.05), (x, y, ZF + 0.05), r, seed=300 + int(x * 10), seg=14, ring=0.3, taper=0.05,
                lump=0.03, bow=0.008, colfn=colfn, uvo=(rng.u(0, 3), rng.u(0, 3)))
    # tie beams across the room (hang lanterns, drying things)
    for z in (-0.5, 1.45):
        g.logAB('wood', (-W / 2 + 0.05, EAVE - 0.16, z), (W / 2 - 0.05, EAVE - 0.16, z), 0.12, seed=330 + int(z * 10), seg=12,
                ring=0.3, capA=False, capB=False, colfn=lambda xl, n: np.array(INT) * 0.85, uvo=(rng.u(0, 3), 0))
    # roof boards: run down the slope (perpendicular to the purlins), seen from inside and under the eaves
    bw = 0.2
    hyp = math.sqrt(1 + K * K)
    for s in (-1, 1):
        z = ZB
        i = 0
        while z < ZF - 1e-3:
            z1 = min(z + bw, ZF)
            zc = (z + z1) / 2
            a = np.array((0.0, deckY(0) + BOARD / 2, zc)); b = np.array((s * XE, deckY(XE) + BOARD / 2, zc))
            inside = -D / 2 + R < zc < D / 2 - R
            tint = np.array((0.55, 0.42, 0.3)) if inside else np.array((0.78, 0.74, 0.68))
            tint = tint * (1 + 0.08 * rng.u(-1, 1))
            with g.tinted(tuple(tint)):
                g.board('wood', a, b, (z1 - z) + 0.002, BOARD, up=(0, 1, 0), uvo=(rng.u(0, 4), rng.u(0, 4)), bevel=0.0)
            z = z1; i += 1
    # fascia along the eaves, barge boards up the rakes
    for s in (-1, 1):
        ya = deckY(XE)
        with g.tinted((0.7, 0.68, 0.64)):
            g.boxat('wood', s * (XE + 0.015), ya - 0.03, (ZB + ZF) / 2, 0.03, 0.2, ZF - ZB + 0.06, grain='z', bevel=0.004)
            for z in (ZB - 0.02, ZF + 0.02):
                a = np.array((0.0, RIDGE + 0.06, z)); b = np.array((s * (XE + 0.03), deckY(XE) + 0.06, z))
                g.board('wood', a, b, 0.035, 0.2, up=(0, 0, 1), bevel=0.004)
    # underlayment: a dark felt sheet on the boards so no daylight pinholes through the shake gaps
    for s in (-1, 1):
        y0, y1 = deckY(0) + BOARD + 0.002, deckY(XE) + BOARD + 0.002
        p = [(0.0, y0, ZB), (s * XE, y1, ZB), (s * XE, y1, ZF), (0.0, y0, ZF)]
        if s < 0:
            p = p[::-1]
        with g.tinted((0.12, 0.11, 0.1)):
            g.poly('wood', p, [(0, 0), (1, 0), (1, 8), (0, 8)])
    shakes(g, rng, pipe_xz)
    # ridge cap: two boards meeting over the ridge
    base = RIDGE + BOARD + 0.05
    for s in (-1, 1):
        with g.tinted((0.72, 0.7, 0.66)):
            with g.at(T(s * 0.08, base, (ZB + ZF) / 2) @ Rz(-s * math.atan(K))):
                g.box('wood', 0.2, 0.025, ZF - ZB + 0.08, grain='z', bevel=0.004)
    # roof colliders (things can land on it)
    for s in (-1, 1):
        pts = []
        for x, y in ((0, RIDGE + 0.12), (s * XE, deckY(XE) + 0.08)):
            for z in (ZB, ZF):
                pts += [x, y, z, x, y - 0.12, z]
        rec.hull(pts)


def shakes(g, rng, pipe_xz):
    """split cedar shakes in courses, each one a tapered slab lying on the course below, mottled and mossy"""
    hyp = math.sqrt(1 + K * K)
    slope_len = XE * hyp  # along the slope from eave edge to ridge
    exposure = 0.24
    length = 0.52
    n_courses = int(slope_len / exposure) + 1
    px, pz = pipe_xz
    for s in (-1, 1):
        # local roof frame: origin at the eave edge at z=0, +u up the slope toward the ridge, z along z, n = normal
        e0 = np.array((s * XE, deckY(XE) + BOARD, 0.0))
        up = np.array((-s * 1.0, K, 0.0)) / hyp
        nrm = np.array((s * K, 1.0, 0.0)) / hyp
        for c in range(n_courses):
            u_butt = c * exposure - 0.03
            if u_butt > slope_len - 0.05:
                break
            z = ZB - 0.04 + rng.u(-0.05, 0.0)
            while z < ZF + 0.04:
                w = rng.u(0.08, 0.24)
                z1 = min(z + w, ZF + 0.05)
                zc = (z + z1) / 2
                ww = z1 - z - 0.008
                lift = 0.014 if c > 0 else 0.004
                L = min(length, slope_len - u_butt + 0.02)
                # skip around the stovepipe
                bp = e0 + up * (u_butt + L / 2) + np.array((0, 0, zc))
                if abs(bp[0] - px) < 0.2 and abs(zc - pz) < 0.2 and np.sign(px) == s:
                    z = z1; continue
                # mottled weathered cedar, moss on the back half of the left slope near the eaves
                tone = rng.u(-1, 1)
                col = np.array((0.78, 0.72, 0.64)) * (1 + 0.14 * tone)
                if rng.u() < 0.12:
                    col = col * np.array((1.12, 0.92, 0.72))  # a fresher, browner replacement shake
                moss = 0.0
                if s < 0:
                    moss = max(0.0, 1 - u_butt / 1.6) * max(0.0, (0.6 - zc) / 4.0) * (0.6 + 0.6 * vnoise2(zc * 0.9, u_butt * 1.4, 3))
                moss = min(1.0, max(0.0, moss))
                col = col * (1 - moss) + np.array((0.34, 0.42, 0.18)) * moss
                # the slab: thickness tapers from the butt to the tip; tilted by the lift at the butt
                tb, tt = 0.016 + rng.u(0, 0.006), 0.004
                corners = []
                for (uu, th, lf) in ((u_butt, tb, lift), (u_butt + L, tt, 0.0)):
                    for zz in (zc - ww / 2, zc + ww / 2):
                        base = e0 + up * uu + np.array((0, 0, zz)) + nrm * lf
                        corners.append((base, base + nrm * th))
                # corners: [butt-z0, butt-z1, tip-z0, tip-z1] each (bottom, top)
                (b0, B0), (b1, B1), (t0, T0), (t1, T1) = corners
                V = [b0, b1, t1, t0, B0, B1, T1, T0]
                F = [(4, 5, 6, 7), (0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)]
                # fix winding per face by the outward direction from the slab centre
                cen = np.mean(V, 0)
                F2 = []
                for f in F:
                    pa, pb, pc = np.array(V[f[0]]), np.array(V[f[1]]), np.array(V[f[2]])
                    nn = np.cross(pb - pa, pc - pa)
                    fc = np.mean([V[i] for i in f], 0)
                    F2.append(f if np.dot(nn, fc - cen) > 0 else f[::-1])
                # per-face vertices so the slab is flat shaded; uv along the grain (v up the slope)
                ou, ov = rng.u(0, 5), rng.u(0, 5)
                for f in F2:
                    pts = [V[i] for i in f]
                    uvs = []
                    for p in pts:
                        du = np.dot(p - e0, up); dz = p[2]
                        uvs.append(((dz + ou) / 0.6, (du + ov) / 0.6))
                    with g.tinted(tuple(col)):
                        g.add('wood', pts, [(0, 1, 2, 3)], uvs, smooth=False)
                z = z1


# ---------------------------------------------------------------------------------------------- porch
def porch(g, rec):
    rng = Rng(55)
    z0, z1 = D / 2 + R * 0.7, ZP + 0.12
    x0, x1 = -W / 2 - 0.32, W / 2 + 0.32
    deck = FLOOR
    sag = lambda x, z: -0.03 * (1 - ((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2) * max(0.0, (z - z0) / (z1 - z0))
    # rim log under the front edge and joists
    g.logAB('wood', (x0 - 0.15, deck - 0.17, z1 - 0.05), (x1 + 0.15, deck - 0.17, z1 - 0.05), 0.13, seed=501, seg=12,
            colfn=lambda xl, n: np.array(EXT) * 0.9, uvo=(1.0, 0.0))
    for x in (x0 + 0.1, -1.6, -0.5, 0.6, 1.7, x1 - 0.1):
        g.logAB('wood', (x, deck - 0.14, z0 - 0.05), (x, deck - 0.14, z1 - 0.1), 0.085, seed=510 + int(x * 10), seg=10, capA=False,
                colfn=lambda xl, n: np.array(EXT) * 0.75)
    # deck boards along z; boards near the side-wall log ends start past them
    bw = 0.142
    x = x0
    i = 0
    door = OPENINGS[0]
    while x < x1 - 0.02:
        w = min(bw - 0.01, x1 - x)
        xc = x + w / 2
        zs = z0
        for sx in (-1, 1):
            if abs(xc - sx * W / 2) < R + 0.08:
                zs = D / 2 + OH + 0.06
        L = z1 - zs + rng.u(-0.02, 0.02)
        fresh = i in (9, 27)
        tint = np.array((0.92, 0.84, 0.72)) if fresh else np.array((0.8, 0.77, 0.73)) * (1 + 0.07 * rng.u(-1, 1))
        # boards in front of the door are worn lighter
        if abs(xc - door['c']) < 0.5:
            tint = tint * 1.08
        za, zb = zs, zs + L
        ya, yb = deck - 0.018 + sag(xc, za), deck - 0.018 + sag(xc, zb)
        with g.tinted(tuple(tint)):
            g.board('wood', (xc, ya, za), (xc, yb, zb), w, 0.034, up=(0, 1, 0), uvo=(rng.u(0, 4), rng.u(0, 4)), bevel=0.004)
        # nail heads
        with g.tinted((0.18, 0.16, 0.15)):
            for zz in (za + 0.06, (za + zb) / 2, zb - 0.07):
                g.boxat('metal', xc + rng.u(-0.02, 0.02), deck + 0.0 + sag(xc, zz), zz, 0.012, 0.004, 0.012)
        x += bw; i += 1
    rec.box((x0 + x1) / 2, deck / 2, (z0 + z1) / 2 + 0.03, (x1 - x0) / 2, deck / 2, (z1 - z0) / 2 + 0.04)
    # fieldstone piers under the rim log
    for xx in (x0 - 0.05, -1.75, 0.3, 1.6, x1 + 0.05):
        with g.at(T(xx, 0.06, z1 - 0.05)):
            with g.tinted((0.8, 0.78, 0.74)):
                g.stone('stone', rng, 0.45, deck - 0.3 + 0.18, 0.42, sub=2, rough=0.16)
    # dark crawlspace shadow board behind the rim (so you can't see daylight under the porch)
    with g.tinted((0.22, 0.2, 0.18)):
        g.quad('wood', (x0, 0.0, z1 - 0.2), (x1, 0.0, z1 - 0.2), (x1, deck - 0.2, z1 - 0.2), (x0, deck - 0.2, z1 - 0.2), (0, 0), (4, 0), (4, 0.4), (0, 0.4))
    # posts under the plates, front tie beam (porch truss) with struts up to the purlins and a king post
    for sx in (-1, 1):
        px = sx * W / 2
        g.logAB('wood', (px, deck + sag(px, ZP), ZP), (px + (0.03 if sx < 0 else 0.0), ySide(NC - 1) - 0.1, ZP), 0.115, seed=610 + sx,
                seg=12, taper=0.12, capA=False, capB=False, colfn=lambda xl, n: np.array(EXT) * 0.95)
        rec.box(px, (deck + EAVE) / 2, ZP, 0.12, (EAVE - deck) / 2, 0.12)
    ty = ySide(NC - 1) + 0.22
    g.logAB('wood', (-W / 2 - 0.42, ty, ZP), (W / 2 + 0.42, ty, ZP), 0.14, seed=620, seg=12, colfn=lambda xl, n: np.array(EXT) * 0.97)
    for x, r in ((0.0, 0.16), (-1.36, 0.135), (1.36, 0.135)):
        top = deckY(x) - r * 1.8
        g.logAB('wood', (x, ty + 0.1, ZP), (x, top, ZP), 0.08 if x else 0.1, seed=640 + int(x * 10), seg=10, capA=False, capB=False,
                colfn=lambda xl, n: np.array(EXT) * 0.95)
    for sx in (-1, 1):
        g.logAB('wood', (sx * 0.08, ty + 0.55, ZP), (sx * 1.25, deckY(1.25) - 0.25, ZP), 0.065, seed=650 + sx, seg=10, capA=False, capB=False,
                colfn=lambda xl, n: np.array(EXT) * 0.95)
    # rails: left of the steps, right of the steps, both porch ends (two peeled poles + short posts)
    sx0, sx1 = door['c'] - 0.7, door['c'] + 0.7
    runs = [((x0 + 0.06, ZP), (sx0, ZP)), ((sx1, ZP), (x1 - 0.06, ZP)), ((x0 + 0.06, ZP), (x0 + 0.06, D / 2 + OH + 0.1)), ((x1 - 0.06, ZP), (x1 - 0.06, D / 2 + OH + 0.1))]
    for (ax, az), (bx, bz) in runs:
        for yy, r in ((deck + 0.9, 0.05), (deck + 0.45, 0.04)):
            g.logAB('wood', (ax, yy + sag(ax, az), az), (bx, yy + sag(bx, bz), bz), r, seed=700 + int(yy * 10 + ax * 3), seg=8,
                    lump=0.06, bow=0.012, colfn=lambda xl, n: np.array(EXT) * 1.02)
        for (px, pz) in ((ax, az), (bx, bz)):
            if abs(abs(px) - W / 2) < 0.05 and abs(pz - ZP) < 0.05:
                continue
            g.logAB('wood', (px, deck - 0.02, pz), (px, deck + 0.96, pz), 0.055, seed=760 + int(px * 7 + pz * 3), seg=8, capA=False,
                    colfn=lambda xl, n: np.array(EXT) * 0.95)
        cx, cz = (ax + bx) / 2, (az + bz) / 2
        hx, hz = max(abs(bx - ax) / 2, 0.06), max(abs(bz - az) / 2, 0.06)
        rec.box(cx, deck + 0.55, cz, hx, 0.55, hz)
    # steps: two treads on stringers down to a flat stone, centred on the door
    nst = 3
    rise = deck / nst
    run = 0.3
    zt = z1
    for i in range(1, nst):
        top = deck - rise * i
        zc = zt + run * (i - 0.5)
        for k in range(2):
            with g.tinted(tuple(np.array((0.8, 0.77, 0.72)) * (1 + 0.05 * rng.u(-1, 1)))):
                g.boxat('wood', door['c'], top - 0.02, zc - 0.075 + k * 0.15, 1.36, 0.036, 0.145, grain='x', bevel=0.005, uvo=(rng.u(0, 3), rng.u(0, 3)))
    for sx in (-1, 1):
        a = np.array((door['c'] + sx * 0.64, deck - 0.05, zt - 0.05)); b = np.array((door['c'] + sx * 0.64, 0.02, zt + run * (nst - 1) + 0.1))
        with g.tinted((0.72, 0.7, 0.66)):
            g.board('wood', a, b, 0.045, 0.24, up=(1, 0, 0), bevel=0.004)
    with g.at(T(door['c'], -0.03, zt + run * (nst - 1) + 0.35)):
        with g.tinted((0.78, 0.76, 0.72)):
            g.stone('stone', rng, 1.5, 0.16, 0.6, sub=2, rough=0.1)
    # walk-up ramp collider over the steps (smooth for the character controller)
    xa, xb = door['c'] - 0.68, door['c'] + 0.68
    zb_ = zt + run * nst + 0.05
    rec.hull([xa, 0.0, zt - 0.02, xb, 0.0, zt - 0.02, xa, deck, zt - 0.02, xb, deck, zt - 0.02, xa, 0.0, zb_, xb, 0.0, zb_])
    return dict(x0=x0, x1=x1, z0=z0, z1=z1)


# ---------------------------------------------------------------------------------------------- stovepipe
def stovepipe(g, rec):
    sx, sz = STOVE['x'], STOVE['z'] - STOVE['L'] / 2 + 0.17
    y0 = FLOOR + STOVE['HEARTH'] + STOVE['AXIS_Y'] + STOVE['R'] + 0.06
    yr = deckY(sx)
    top = RIDGE + 0.75
    r = 0.077
    rng = Rng(3)
    with g.tinted((0.09, 0.085, 0.08)):
        # black pipe sections with crimped joints, a damper handle
        ys = np.arange(y0, yr - 0.05, 0.61)
        for i, ya in enumerate(ys):
            yb = min(ya + 0.61, yr + 0.02)
            g.logAB('metal', (sx, ya, sz), (sx, yb, sz), r, seg=16, ring=0.3, taper=0.0, lump=0.0, bow=0.0, capA=False, capB=False, capmat='metal', r_end=r)
            g.logAB('metal', (sx, ya, sz), (sx, ya + 0.04, sz), r + 0.006, seg=16, taper=0, lump=0, bow=0, capA=False, capB=False, r_end=r + 0.006)
        g.boxat('metal', sx + 0.11, y0 + 0.45, sz, 0.08, 0.012, 0.012, grain='x')
        g.logAB('metal', (sx + 0.13, y0 + 0.45, sz), (sx + 0.2, y0 + 0.45, sz), 0.016, seg=8, lump=0, bow=0, taper=0)
    # ceiling support box + insulated chimney through the roof (galvanised, sooty), flashing, storm collar, cap
    with g.tinted((0.55, 0.55, 0.53)):
        g.boxat('metal', sx, yr - 0.05, sz, 0.36, 0.1, 0.36)
        g.logAB('metal', (sx, yr - 0.1, sz), (sx, top, sz), 0.1, seg=18, ring=0.5, taper=0, lump=0, bow=0, capA=False, capB=False, r_end=0.1)
        # flashing boot on the slope
        ang = math.atan(K) * (1 if sx > 0 else -1)
        with g.at(T(sx, deckY(sx) + BOARD + 0.025, sz) @ Rz(-ang)):
            g.box('metal', 0.62, 0.01, 0.62)
        g.lathe('metal', [(0.21, yr + 0.3), (0.105, yr + 0.42)], seg=18)
    with g.tinted((0.08, 0.075, 0.07)):
        with g.at(T(sx, top, sz)):
            g.lathe('metal', [(0.0, 0.18), (0.2, 0.08), (0.21, 0.065), (0.12, 0.07)][::-1], seg=18)
            for k in range(3):
                a = k / 3 * math.tau
                g.boxat('metal', math.cos(a) * 0.1, 0.04, math.sin(a) * 0.1, 0.012, 0.09, 0.02)
    # guy wire to the ridge
    g.tube('metal', [(sx, top - 0.4, sz), (0.02, RIDGE + 0.12, sz - 0.9)], 0.003, seg=4)
    return (sx, sz)
