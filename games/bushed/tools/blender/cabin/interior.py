"""The one room, dense and lived in. Plan (cabin local; interior x -2.53..2.53, z -3.13..3.13, floor at FLOOR):

  back wall:   bunk (left corner) | jar shelves | [stash crate: hotbar.ts] | [larder: cooking] | stove on its hearth
  left wall:   bunk ... table + two chairs under the left window ... gun rack, snowshoes (by the door)
  right wall:  stove corner [cooking counter] ... wood box, traps and stretchers above ... dry sink under the window
  front wall:  door (hinged left, swings in) ... peg rail with coats ... the desk under the front window, photos

The cooking station (src/game/cooking) builds its prep counter, pantry table, larder and spice shelf around the
stove from the stove's frame (STOVE in plan.py), so that corner is left to it apart from the hearth and the heat
shield. Everything here goes into the 'cabin_interior' node; the drawers and the stove door are their own nodes.
"""
import math
import numpy as np
from lib import T, Ry, Rx, Rz, Rng, along, vnoise1, vnoise2, TAU
from plan import *  # noqa
import props as P

F = FLOOR
XL, XR, ZBK, ZFR = -W / 2 + R, W / 2 - R, -D / 2 + R, D / 2 - R   # interior faces (log crowns)
HONEY = (1.0, 0.76, 0.5)
DARKW = (0.62, 0.48, 0.34)
PINE = (1.0, 0.84, 0.62)
IRON = (0.12, 0.115, 0.11)
CL = {}  # cloth atlas rects (set by build.py)


def planks_top(g, rng, x0, x1, z0, z1, y, t, along_axis='z', n=None, tint=PINE, bevel=0.004):
    """a top made of boards (along x or z) with hairline gaps"""
    if along_axis == 'z':
        span = x1 - x0; n = n or max(1, round(span / 0.17))
        bw = span / n
        for i in range(n):
            c = np.array(tint) * (1 + 0.07 * rng.u(-1, 1))
            with g.tinted(tuple(c)):
                g.boxat('wood', x0 + bw * (i + 0.5), y - t / 2, (z0 + z1) / 2, bw - 0.004, t, z1 - z0, grain='z', bevel=bevel, uvo=(rng.u(0, 5), rng.u(0, 5)))
    else:
        span = z1 - z0; n = n or max(1, round(span / 0.17))
        bw = span / n
        for i in range(n):
            c = np.array(tint) * (1 + 0.07 * rng.u(-1, 1))
            with g.tinted(tuple(c)):
                g.boxat('wood', (x0 + x1) / 2, y - t / 2, z0 + bw * (i + 0.5), x1 - x0, t, bw - 0.004, grain='x', bevel=bevel, uvo=(rng.u(0, 5), rng.u(0, 5)))


def leg(g, x, y0, y1, z, r=0.028, tint=PINE, seed=0):
    g.logAB('wood', (x, y0, z), (x, y1, z), r, seed=seed, seg=8, ring=0.3, taper=0.06, lump=0.02, bow=0.004, capA=False,
            capB=True, colfn=lambda xl, n: np.array(tint))


def chair(g, rec, rng, x, z, ry, tint=(0.9, 0.66, 0.42)):
    """a pine ladder-back chair; local +z is the front (where you sit facing)"""
    with g.at(T(x, F, z) @ Ry(ry)):
        sh, sw, sd = 0.45, 0.42, 0.4
        for sx in (-1, 1):
            leg(g, sx * (sw / 2 - 0.03), 0, sh, sd / 2 - 0.03, 0.02, tint, seed=rng.i(1, 999))
            g.logAB('wood', (sx * (sw / 2 - 0.03), 0, -sd / 2 + 0.03), (sx * (sw / 2 - 0.025), 0.98, -sd / 2 + 0.0), 0.021, seed=rng.i(1, 999), seg=8,
                    taper=0.08, lump=0.02, capA=False, colfn=lambda xl, n: np.array(tint))
        with g.tinted(tint):
            # rungs
            for zz in (sd / 2 - 0.03, -sd / 2 + 0.03):
                g.logAB('wood', (-sw / 2 + 0.03, 0.16, zz), (sw / 2 - 0.03, 0.16, zz), 0.011, seg=6, lump=0, bow=0, colfn=lambda xl, n: np.array(tint))
            for sx in (-1, 1):
                g.logAB('wood', (sx * (sw / 2 - 0.03), 0.22, -sd / 2 + 0.03), (sx * (sw / 2 - 0.03), 0.22, sd / 2 - 0.03), 0.011, seg=6, lump=0, bow=0, colfn=lambda xl, n: np.array(tint))
            # seat boards
            for i in range(3):
                g.boxat('wood', -sw / 2 + sw * (i + 0.5) / 3, sh + 0.012, 0.01, sw / 3 - 0.004, 0.025, sd + 0.02, grain='z', bevel=0.004, uvo=(rng.u(0, 4), rng.u(0, 4)))
            # back slats
            for yy in (0.62, 0.76, 0.9):
                with g.at(T(0, yy, -sd / 2 + 0.005) @ Rx(-0.05)):
                    g.box('wood', sw - 0.04, 0.07, 0.018, grain='x', bevel=0.004, uvo=(rng.u(0, 4), 0))
    rec.box(x, F + 0.24, z, 0.22, 0.24, 0.22, ry)


def blanket_drape(g, x0, x1, z0, z1, ytop, drop, rect, sides=('px', 'nz', 'pz'), seed=1, res=0.05, lump=0.02):
    """a blanket lying on a box (x0..x1, z0..z1 at ytop) with its edges falling `drop` over the given sides"""
    ext = {'px': drop if 'px' in sides else 0.03, 'nx': drop if 'nx' in sides else 0.03, 'pz': drop if 'pz' in sides else 0.03, 'nz': drop if 'nz' in sides else 0.03}
    ax0, ax1 = x0 - ext['nx'], x1 + ext['px']
    az0, az1 = z0 - ext['nz'], z1 + ext['pz']
    nu = max(2, int((ax1 - ax0) / res)); nv = max(2, int((az1 - az0) / res))
    V, UV = [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            u = ax0 + (ax1 - ax0) * i / nu; v = az0 + (az1 - az0) * j / nv
            # distance outside the top rectangle -> fall over the edge (rounded)
            ox = max(x0 - u, 0, u - x1); oz = max(z0 - v, 0, v - z1)
            o = max(ox, oz)
            r = 0.05
            y = ytop
            px, pz = u, v
            if o > 0:
                # wrap around a rounded edge of radius r, then straight down
                a = min(o / r, math.pi / 2)
                yy = ytop - r + r * math.cos(a) if o < r * math.pi / 2 else ytop - r - (o - r * math.pi / 2)
                inset = (r * math.sin(a) if o < r * math.pi / 2 else r)
                k = inset / max(o, 1e-6)
                if ox >= oz:
                    px = (x0 - ox * k) if u < x0 else (x1 + ox * k)
                    pz = v if z0 <= v <= z1 else (z0 - oz * k if v < z0 else z1 + oz * k)
                else:
                    pz = (z0 - oz * k) if v < z0 else (z1 + oz * k)
                    px = u if x0 <= u <= x1 else (x0 - ox * k if u < x0 else x1 + ox * k)
                y = yy
                # folds in the hanging part
                y += 0.0
                wav = 0.025 * math.sin((u + v) * 22 + seed) * min(1, o / 0.15)
                if ox >= oz:
                    px += wav * (1 if u > x1 else -1)
                else:
                    pz += wav * (1 if v > z1 else -1)
            else:
                y += lump * vnoise2(u * 6, v * 6, seed) + 0.6 * lump * vnoise2(u * 15, v * 13, seed + 3)
            V.append((px, y, pz)); UV.append((u / 1.0, v / 1.0))
    F = []
    W_ = nv + 1
    for i in range(nu):
        for j in range(nv):
            a = i * W_ + j
            F.append((a, a + 1, a + 1 + W_, a + W_))
    with g.rect(rect, 0.01):
        g.add('cloth', V, F, UV, smooth=True)


# ---------------------------------------------------------------------------------------------- the stove model
def stove_model(g, rec):
    """barrel stove kit: 45-gallon drum on cast cradle legs, cast door kit with spin draft; the door is its own node"""
    sx, sz = STOVE['x'], STOVE['z']
    base = F + STOVE['HEARTH']
    Rr, L, ay = STOVE['R'], STOVE['L'], STOVE['AXIS_Y']
    rng = Rng(9)
    hz = L / 2
    with g.into('stove_body'):
        with g.at(T(sx, base, sz)):
            # the drum along z: lathe about Y rotated onto Z (profile from the back to the front)
            prof = [(0.0, -hz), (Rr - 0.025, -hz), (Rr + 0.006, -hz + 0.01), (Rr, -hz + 0.03)]
            for zz in (-L / 6, L / 6):
                prof += [(Rr, zz - 0.02), (Rr + 0.012, zz - 0.006), (Rr + 0.012, zz + 0.006), (Rr, zz + 0.02)]
            prof += [(Rr, hz - 0.02), (Rr + 0.009, hz - 0.006), (Rr + 0.009, hz)]
            with g.at(T(0, ay, 0) @ Rx(math.pi / 2)):
                with g.tinted((0.16, 0.14, 0.13)):
                    g.lathe('metal', [(r, -y) for r, y in prof][::-1] if False else prof, seg=28)
            # rust bloom near the bottom: a second, slightly larger partial skin is overkill; tint the legs instead
            # cradle legs: two cast arches with splayed feet
            with g.tinted((0.1, 0.095, 0.09)):
                for zz in (-L / 2 + 0.16, L / 2 - 0.16):
                    pts = [(math.cos(a) * (Rr + 0.014), ay + math.sin(a) * (Rr + 0.014), zz) for a in np.linspace(math.pi * 1.05, math.pi * 1.95, 12)]
                    g.tube('metal', pts, 0.018, seg=6)
                    for s in (-1, 1):
                        top = (s * Rr * 0.82, ay - Rr * 0.55, zz)
                        foot = (s * (Rr + 0.06), 0.02, zz + (0.03 if zz > 0 else -0.03))
                        g.tube('metal', [top, (s * Rr * 0.98, ay * 0.4, zz), foot], 0.022, seg=6)
                        g.boxat('metal', foot[0], 0.012, foot[2], 0.09, 0.024, 0.07)
                    g.tube('metal', [(-Rr * 0.92, ay * 0.35, zz), (Rr * 0.92, ay * 0.35, zz)], 0.012, seg=5)
                # front faceplate: a cast ring with the door opening (built as 4 slabs + a disc-ish rim)
                dw, dh = 0.3, 0.25
                fz = hz + 0.007
                with g.at(T(0, ay, fz)):
                    ring = []
                    for a in np.linspace(0, TAU, 33):
                        ring.append((math.cos(a) * (Rr + 0.008), math.sin(a) * (Rr + 0.008)))
                    # faceplate as a fan between the outer circle and the door rectangle (projected)
                    V, UV, Fc = [], [], []
                    for i, (cx, cy) in enumerate(ring[:-1]):
                        a = math.atan2(cy, cx)
                        # matching point on the rectangle along the same ray
                        tx = (dw / 2) / max(abs(math.cos(a)), 1e-6); ty = (dh / 2) / max(abs(math.sin(a)), 1e-6)
                        t_ = min(tx, ty)
                        V += [(cx, cy, 0.012), (math.cos(a) * t_, math.sin(a) * t_, 0.012)]
                        UV += [(cx * 3, cy * 3), (math.cos(a) * t_ * 3, math.sin(a) * t_ * 3)]
                    n = len(ring) - 1
                    for i in range(n):
                        a, b = 2 * i, 2 * ((i + 1) % n)
                        Fc.append((a, b, b + 1, a + 1))
                    g.add('metal', V, Fc, UV, smooth=False)
                    # bolts round the rim and the raised lip round the opening
                    for k in range(8):
                        a = k / 8 * TAU + 0.2
                        g.boxat('metal', math.cos(a) * (Rr - 0.03), math.sin(a) * (Rr - 0.03), 0.02, 0.018, 0.018, 0.012)
                    for yy in (dh / 2 + 0.02, -dh / 2 - 0.02):
                        g.boxat('metal', 0, yy, 0.022, dw + 0.06, 0.035, 0.022, bevel=0.004)
                    for xx in (dw / 2 + 0.02, -dw / 2 - 0.02):
                        g.boxat('metal', xx, 0, 0.022, 0.035, dh + 0.04, 0.022, bevel=0.004)
                    for yy in (-0.07, 0.07):
                        g.logAB('metal', (-dw / 2 - 0.05, yy - 0.03, 0.03), (-dw / 2 - 0.05, yy + 0.03, 0.03), 0.012, seg=6, lump=0, bow=0, taper=0)
                    # dark firebox seen through the opening
                    with g.tinted((0.03, 0.025, 0.02)):
                        g.quad('metal', (-dw / 2, -dh / 2, -0.02), (dw / 2, -dh / 2, -0.02), (dw / 2, dh / 2, -0.02), (-dw / 2, dh / 2, -0.02), (0, 0), (1, 0), (1, 1), (0, 1))
                # flue collar on top toward the back
                with g.at(T(0, ay + Rr - 0.02, -hz + 0.17)):
                    g.lathe('metal', [(0.105, 0.0), (0.105, 0.02), (0.084, 0.03), (0.08, 0.075)], seg=18)
    rec.anchor('stove_origin', sx, base, sz, node='stove_body')
    # the cast door (own node, hinge origin like stove.ts: (-dw/2 - 0.05, ay, fz + 0.03))
    dw, dh = 0.3, 0.25
    fz = hz + 0.004
    hinge = (sx - dw / 2 - 0.05, base + ay, sz + fz + 0.03)
    with g.into('stove_door'):
        with g.at(T(*hinge)):
            with g.tinted((0.11, 0.1, 0.095)):
                x0, x1 = 0.02, dw + 0.06
                g.boxat('metal', (x0 + x1) / 2, 0, 0.0, x1 - x0, dh + 0.02, 0.016, bevel=0.003)
                g.boxat('metal', (x0 + x1) / 2, dh / 2 - 0.01, 0.012, x1 - x0 - 0.02, 0.016, 0.012)
                g.boxat('metal', (x0 + x1) / 2, -dh / 2 + 0.01, 0.012, x1 - x0 - 0.02, 0.016, 0.012)
                cx = (x0 + x1) / 2 + 0.01
                with g.at(T(cx, 0, 0.01) @ Rx(math.pi / 2)):
                    g.lathe('metal', [(0.0, 0.0), (0.072, 0.0), (0.072, 0.006), (0.02, 0.012), (0.0, 0.03)][::-1], seg=16)
                hx = x1 - 0.03
                g.tube('metal', [(hx, 0.05, 0.01), (hx + 0.01, 0.04, 0.06), (hx + 0.01, -0.04, 0.06), (hx, -0.05, 0.01)], 0.008, seg=6)
                for yy in (0.07, -0.07):
                    g.boxat('metal', 0.04, yy, -0.002, 0.06, 0.02, 0.012)
    rec.box(sx, base + 0.45, sz, 0.36, 0.45, L / 2 + 0.06)
    return {'stove_body': {'origin': [sx, base, sz]}, 'stove_door': {'origin': list(hinge)}}


# ---------------------------------------------------------------------------------------------- hearth
def hearth(g, rec):
    rng = Rng(66)
    x0, x1, z0, z1 = HEARTH['x0'], HEARTH['x1'], HEARTH['z0'], HEARTH['z1']
    top = F + STOVE['HEARTH']
    # mortar bed with flagstones, a board kerb on the two room sides
    with g.tinted((0.75, 0.72, 0.68)):
        g.boxat('chink', (x0 + x1) / 2, F + 0.03, (z0 + z1) / 2, x1 - x0, 0.06, z1 - z0)
    # flagstones: irregular slabs in a rough grid
    nx, nz = 4, 5
    for i in range(nx):
        for j in range(nz):
            cx = x0 + (x1 - x0) * (i + 0.5) / nx + rng.u(-0.02, 0.02)
            cz = z0 + (z1 - z0) * (j + 0.5) / nz + rng.u(-0.02, 0.02)
            w, d = (x1 - x0) / nx - 0.025, (z1 - z0) / nz - 0.025
            with g.tinted(tuple(np.array((0.85, 0.83, 0.8)) * (1 + 0.1 * rng.u(-1, 1)))):
                g.boxat('stone', cx, top - 0.02, cz, w, 0.04, d, ry=rng.u(-0.06, 0.06), bevel=0.012, uvo=(rng.u(0, 3), rng.u(0, 3)))
    with g.tinted(DARKW):
        g.boxat('wood', (x0 + x1) / 2, F + 0.05, z1 + 0.02, x1 - x0 + 0.04, 0.1, 0.04, grain='x', bevel=0.005)
        g.boxat('wood', x0 - 0.02, F + 0.05, (z0 + z1) / 2, 0.04, 0.1, z1 - z0, grain='z', bevel=0.005)
    rec.box((x0 + x1) / 2, F + 0.05, (z0 + z1) / 2, (x1 - x0) / 2, 0.05, (z1 - z0) / 2)
    # heat shield: stacked stone on the back logs behind the stove, capped with a board
    sx0, sx1 = 1.2, 2.42
    with g.tinted((0.85, 0.82, 0.78)):
        g.boxat('stone', (sx0 + sx1) / 2, top + 0.7, ZBK + 0.06, sx1 - sx0, 1.4, 0.13, bevel=0.02)
    with g.tinted(DARKW):
        g.boxat('wood', (sx0 + sx1) / 2, top + 1.42, ZBK + 0.11, sx1 - sx0 + 0.08, 0.04, 0.24, grain='x', bevel=0.005)
    rec.box((sx0 + sx1) / 2, top + 0.7, ZBK + 0.06, (sx1 - sx0) / 2, 0.7, 0.07)
    # on the shield shelf: a coffee tin, matches tin, a candle stub (decor)
    return dict(shelf_y=top + 1.44, shelf_z=ZBK + 0.11)


# ---------------------------------------------------------------------------------------------- bunk
def bunk(g, rec):
    rng = Rng(31)
    x0, x1, z0, z1 = XL + 0.02, XL + 0.95, ZBK + 0.02, ZBK + 2.05
    deck = F + 0.42
    # log frame: four posts, side rails, slats
    for (px, pz) in ((x0 + 0.06, z0 + 0.06), (x1 - 0.06, z0 + 0.06), (x0 + 0.06, z1 - 0.06), (x1 - 0.06, z1 - 0.06)):
        h = 0.95 if pz < z0 + 0.2 else 0.72
        g.logAB('wood', (px, F, pz), (px, F + h, pz), 0.07, seed=rng.i(1, 999), seg=10, taper=0.05, lump=0.04,
                capA=False, colfn=lambda xl, n: np.array(HONEY) * 0.9)
    for (ax, az, bx, bz) in ((x0 + 0.06, z0 + 0.06, x0 + 0.06, z1 - 0.06), (x1 - 0.06, z0 + 0.06, x1 - 0.06, z1 - 0.06),
                             (x0 + 0.06, z0 + 0.06, x1 - 0.06, z0 + 0.06), (x0 + 0.06, z1 - 0.06, x1 - 0.06, z1 - 0.06)):
        g.logAB('wood', (ax, deck - 0.08, az), (bx, deck - 0.08, bz), 0.055, seed=rng.i(1, 999), seg=10, lump=0.04,
                capA=False, capB=False, colfn=lambda xl, n: np.array(HONEY) * 0.85)
    # headboard rail
    g.logAB('wood', (x0 + 0.06, F + 0.85, z0 + 0.06), (x1 - 0.06, F + 0.85, z0 + 0.06), 0.045, seed=7, seg=10, capA=False, capB=False,
            colfn=lambda xl, n: np.array(HONEY) * 0.85)
    planks_top(g, rng, x0 + 0.08, x1 - 0.08, z0 + 0.08, z1 - 0.08, deck - 0.02, 0.022, along_axis='x', tint=(0.8, 0.62, 0.42))
    # straw tick mattress (ticking), a little lumpy
    mt = 0.12
    mx0, mx1, mz0, mz1 = x0 + 0.08, x1 - 0.08, z0 + 0.08, z1 - 0.08
    with g.rect(CL['ticking'], 0.02):
        with g.at(T((mx0 + mx1) / 2, deck + mt / 2 - 0.02, (mz0 + mz1) / 2)):
            g.box('cloth', mx1 - mx0, mt, mz1 - mz0, grain='z', bevel=0.04)
    top = deck + mt - 0.02
    # the buffalo-check wool blanket over most of it, hanging over the room side and the foot
    blanket_drape(g, mx0, mx1, mz0 + 0.42, mz1, top + 0.012, 0.22, CL['blanket_check'], sides=('px', 'pz'), seed=3)
    # a folded grey army blanket at the foot, a pillow at the head
    with g.rect(CL['blanket_grey'], 0.03):
        g.boxat('cloth', (mx0 + mx1) / 2 + 0.05, top + 0.06, mz1 - 0.25, 0.55, 0.07, 0.32, ry=0.08, bevel=0.03)
    with g.rect(CL['blanket_cream'], 0.03):
        with g.at(T((mx0 + mx1) / 2, top + 0.06, mz0 + 0.22) @ Ry(0.05)):
            pill = []
            g.box('cloth', 0.58, 0.11, 0.34, grain='x', bevel=0.05)
    rec.box((x0 + x1) / 2, (F + top) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (top - F) / 2, (z1 - z0) / 2)
    rec.hit('bed', (x0 + x1) / 2, top + 0.05, (z0 + z1) / 2, (x1 - x0) / 2 + 0.03, 0.12, (z1 - z0) / 2 + 0.03, kind='bed', label='Sleep', action='sleep')
    rec.anchor('bed', (x0 + x1) / 2, top + 0.1, (z0 + z1) / 2, 0.0)
    # under the bunk: the old suitcase and a pair of boots
    P.place('cabin_interior', 'vintage_suitcase', (x0 + x1) / 2 + 0.05, F, z0 + 0.7, ry=math.pi / 2, s=0.62)
    # shelf over the bunk on the back wall: books, clock, candle, a photo
    sy = F + 1.62
    with g.tinted(PINE):
        g.boxat('wood', (x0 + x1) / 2 + 0.05, sy, ZBK + 0.12, 0.95, 0.03, 0.22, grain='x', bevel=0.004)
        for xx in (x0 + 0.15, x1 - 0.1):
            with g.at(T(xx, sy - 0.08, ZBK + 0.08) @ Rx(0.0)):
                g.box('wood', 0.03, 0.14, 0.14, grain='y', bevel=0.003)
    P.place('cabin_interior', 'mantel_clock_01', x0 + 0.35, sy + 0.015, ZBK + 0.12, ry=0.1, s=0.85)
    P.place('cabin_interior', 'wooden_candlestick', x1 - 0.12, sy + 0.015, ZBK + 0.12, ry=0.3, s=0.9)
    books(g, rng, x0 + 0.6, sy + 0.015, ZBK + 0.12, 5)
    return dict(x0=x0, x1=x1, z0=z0, z1=z1)


def books(g, rng, x, y, z, n, dx=1):
    cols = [(0.35, 0.08, 0.06), (0.12, 0.2, 0.3), (0.2, 0.25, 0.14), (0.45, 0.32, 0.18), (0.15, 0.12, 0.1), (0.5, 0.4, 0.25)]
    xx = x
    for i in range(n):
        t = rng.u(0.025, 0.05); h = rng.u(0.17, 0.24); d = rng.u(0.12, 0.16)
        lean = 0.0 if i < n - 1 else 0.25
        with g.rect(CL['leather'], 0.05):
            with g.tinted(tuple(np.array(cols[rng.i(0, len(cols) - 1)]) * 2.2)):
                with g.at(T(xx + t / 2, y + h / 2, z) @ Rz(-lean)):
                    g.box('cloth', t, h, d, bevel=0.004)
        xx += (t + 0.003) * dx


# ---------------------------------------------------------------------------------------------- table + chairs
def table(g, rec):
    rng = Rng(21)
    x0, x1 = XL + 0.04, XL + 0.84
    z0, z1 = -1.0, 0.36
    h = F + 0.76
    planks_top(g, rng, x0, x1, z0, z1, h, 0.04, along_axis='z', tint=(0.95, 0.72, 0.48), bevel=0.006)
    with g.tinted((0.85, 0.62, 0.4)):
        for (lx, lz) in ((x0 + 0.06, z0 + 0.06), (x1 - 0.06, z0 + 0.06), (x0 + 0.06, z1 - 0.06), (x1 - 0.06, z1 - 0.06)):
            g.boxat('wood', lx, (F + h - 0.04) / 2, lz, 0.06, h - 0.04 - F, 0.06, grain='y', bevel=0.008, uvo=(rng.u(0, 3), 0))
        # aprons (the room-side one is split round the drawer opening)
        g.boxat('wood', x0 + 0.03, h - 0.1, (z0 + z1) / 2, 0.025, 0.11, z1 - z0 - 0.14, grain='z', bevel=0.003)
        dz0, dz1 = (z0 + z1) / 2 - 0.22, (z0 + z1) / 2 + 0.22
        g.boxat('wood', x1 - 0.03, h - 0.1, (z0 + 0.07 + dz0) / 2, 0.025, 0.11, dz0 - z0 - 0.07, grain='z', bevel=0.003)
        g.boxat('wood', x1 - 0.03, h - 0.1, (dz1 + z1 - 0.07) / 2, 0.025, 0.11, z1 - 0.07 - dz1, grain='z', bevel=0.003)
        g.boxat('wood', x1 - 0.03, h - 0.045, (dz0 + dz1) / 2, 0.025, 0.012, dz1 - dz0, grain='z')
        for zz in (z0 + 0.03, z1 - 0.03):
            g.boxat('wood', (x0 + x1) / 2, h - 0.1, zz, x1 - x0 - 0.14, 0.11, 0.025, grain='x', bevel=0.003)
        # stretchers
        g.boxat('wood', (x0 + x1) / 2, F + 0.18, (z0 + z1) / 2, 0.04, 0.05, z1 - z0 - 0.14, grain='z', bevel=0.004)
    rec.box((x0 + x1) / 2, h - 0.02, (z0 + z1) / 2, (x1 - x0) / 2, 0.02, (z1 - z0) / 2, tag='top')
    for (lx, lz) in ((x0 + 0.06, z0 + 0.06), (x1 - 0.06, z0 + 0.06), (x0 + 0.06, z1 - 0.06), (x1 - 0.06, z1 - 0.06)):
        rec.box(lx, (F + h) / 2, lz, 0.05, (h - F) / 2, 0.05)
    rec.anchor('table', (x0 + x1) / 2, h, (z0 + z1) / 2, math.pi / 2)
    # the drawer (node drawer_0): slides toward the room (+x); origin = inside bottom centre of the box
    dzc = (z0 + z1) / 2
    dw, dhh, dd = 0.42, 0.085, 0.5
    org = (x1 - 0.03 - dd / 2 + 0.01, h - 0.135, dzc)
    with g.into('drawer_0'):
        with g.tinted((0.9, 0.68, 0.45)):
            g.boxat('wood', x1 - 0.02, h - 0.1, dzc, 0.02, dhh + 0.02, dw, grain='z', bevel=0.004, uvo=(rng.u(0, 4), 0))
            g.boxat('wood', org[0], org[1] - 0.005, dzc, dd, 0.01, dw - 0.03, grain='x')
            for zz in (dzc - dw / 2 + 0.02, dzc + dw / 2 - 0.02):
                g.boxat('wood', org[0], org[1] + dhh / 2 - 0.01, zz, dd, dhh - 0.01, 0.012, grain='x')
            g.boxat('wood', org[0] - dd / 2, org[1] + dhh / 2 - 0.01, dzc, 0.012, dhh - 0.01, dw - 0.03, grain='z')
        with g.tinted((0.2, 0.18, 0.16)):
            g.lathe('metal', [(0.0, 0.0), (0.016, 0.0), (0.016, 0.01), (0.008, 0.022), (0.0, 0.026)], seg=10) if False else None
            g.boxat('metal', x1 - 0.002, h - 0.1, dzc, 0.02, 0.02, 0.07, bevel=0.004)
        # a few things rattling in it: a pencil, a spool of wire
        with g.tinted((0.8, 0.6, 0.2)):
            g.boxat('wood', org[0] - 0.1, org[1] + 0.006, dzc - 0.12, 0.17, 0.008, 0.008, grain='x')
    # table dressing: tin plate and mug, a jar of preserves, a deck of cards, a candle; the lantern hangs above
    with g.tinted((0.9, 0.9, 0.88)):
        with g.rect(CL['sw_enamel_white']):
            with g.at(T(x0 + 0.45, h + 0.002, z1 - 0.3)):
                g.lathe('cloth', [(0.0, 0.0), (0.09, 0.0), (0.115, 0.018), (0.12, 0.02)], seg=20)
    mug(g, x0 + 0.58, h, z1 - 0.12)
    jar(g, rng, x0 + 0.2, h, z0 + 0.25, 0.13, 0.045, 'preserve_red')
    with g.rect(CL['letter_a'], 0.02):
        g.boxat('cloth', x0 + 0.5, h + 0.004, z0 + 0.35, 0.09, 0.008, 0.06, ry=0.4)
    P.place('cabin_interior', 'wooden_cutting_board', x0 + 0.3, h, z0 + 0.6, ry=1.4, s=0.8)
    P.place('cabin_interior', 'wooden_bowl_01', x0 + 0.3, h + 0.02, z0 + 0.6, ry=0.2, s=0.6)
    P.place('cabin_interior', 'wooden_spoon', x0 + 0.42, h + 0.004, z0 + 0.82, ry=1.9, rx=-math.pi / 2, s=0.9)
    # chairs: one at the room side, one at the front end
    chair(g, rec, rng, x1 + 0.38, (z0 + z1) / 2 + 0.28, -math.pi / 2 - 0.15)
    chair(g, rec, rng, (x0 + x1) / 2 + 0.05, z1 + 0.42, math.pi + 0.12)
    rec.hit('table_chair', x1 + 0.38, F + 0.5, (z0 + z1) / 2 + 0.28, 0.25, 0.08, 0.25, kind='seat', label='Sit', action='sit_bench')
    rec.anchor('chair', x1 + 0.38, F + 0.45, (z0 + z1) / 2 + 0.28, -math.pi / 2 - 0.15)
    return {'drawer_0': {'origin': list(org), 'axis': [1, 0, 0], 'travel': 0.3}}, dict(x0=x0, x1=x1, z0=z0, z1=z1, h=h)


def mug(g, x, y, z, ry=0.0):
    with g.tinted((0.95, 0.95, 0.93)):
        with g.rect(CL['sw_enamel_blue']):
            with g.at(T(x, y, z) @ Ry(ry)):
                g.lathe('cloth', [(0.0, 0.002), (0.038, 0.0), (0.042, 0.004), (0.042, 0.09), (0.045, 0.095), (0.039, 0.095), (0.036, 0.01), (0.0, 0.012)], seg=16)
                g.tube('cloth', [(0.042, 0.075, 0), (0.07, 0.07, 0), (0.07, 0.03, 0), (0.042, 0.025, 0)], 0.006, seg=5)


def jar(g, rng, x, y, z, h, r, content, lid=True):
    with g.rect(CL['sw_' + content], 0.05):
        with g.at(T(x, y, z)):
            g.lathe('cloth', [(0.0, 0.0), (r * 0.92, 0.0), (r, 0.01), (r, h * 0.8), (r * 0.82, h * 0.9), (r * 0.8, h)], seg=14)
    if lid:
        with g.tinted((0.5, 0.45, 0.35)):
            with g.at(T(x, y + h, z)):
                g.lathe('metal', [(r * 0.84, 0.0), (r * 0.84, 0.018), (0.0, 0.02)], seg=14)


def tin(g, rng, x, y, z, h, r, label, ry=0.0):
    with g.rect(CL['label_' + label], 0.01):
        with g.at(T(x, y, z) @ Ry(ry)):
            g.lathe('cloth', [(r, 0.004), (r, h - 0.004)], seg=16)
    with g.tinted((0.55, 0.53, 0.5)):
        with g.at(T(x, y, z)):
            g.lathe('metal', [(0.0, 0.0), (r, 0.0), (r + 0.002, 0.006)], seg=16)
            g.lathe('metal', [(r + 0.002, h - 0.006), (r, h), (0.0, h + 0.002)], seg=16)


# ---------------------------------------------------------------------------------------------- shelves
def jar_shelves(g, rec):
    rng = Rng(51)
    x0, x1 = -1.5, -0.45
    ys = [F + 1.12, F + 1.46, F + 1.8]
    dep = 0.24
    with g.tinted(PINE):
        for y in ys:
            g.boxat('wood', (x0 + x1) / 2, y, ZBK + dep / 2 + 0.01, x1 - x0, 0.028, dep, grain='x', bevel=0.004, uvo=(rng.u(0, 4), 0))
            rec.box((x0 + x1) / 2, y, ZBK + dep / 2 + 0.01, (x1 - x0) / 2, 0.016, dep / 2, tag='shelf')
        for xx in (x0 + 0.02, x1 - 0.02):
            g.boxat('wood', xx, (ys[0] + ys[-1]) / 2 - 0.05, ZBK + dep / 2 + 0.01, 0.025, ys[-1] - ys[0] + 0.22, dep, grain='y', bevel=0.004)
    # top shelf: jars of preserves and dried beans; middle: tins; bottom: crockery and the coffee
    x = x0 + 0.08
    kinds = ['preserve_red', 'preserve_gold', 'beans_dry', 'preserve_red', 'flour', 'preserve_gold']
    for i, k in enumerate(kinds):
        h = rng.u(0.11, 0.17); r = rng.u(0.035, 0.05)
        jar(g, rng, x + r, ys[2] + 0.014, ZBK + 0.12 + rng.u(-0.02, 0.02), h, r, k)
        x += 2 * r + rng.u(0.02, 0.05)
    x = x0 + 0.08
    labels = ['beans', 'beans', 'coffee', 'lard', 'tea', 'milk', 'tobacco']
    for i, k in enumerate(labels):
        h = rng.u(0.1, 0.14) if k != 'tobacco' else 0.05; r = rng.u(0.035, 0.045) if k != 'tobacco' else 0.05
        tin(g, rng, x + r, ys[1] + 0.014, ZBK + 0.12 + rng.u(-0.02, 0.02), h, r, k, ry=rng.u(-0.6, 0.6))
        x += 2 * r + rng.u(0.012, 0.03)
    P.place('cabin_interior', 'jug_01', x0 + 0.2, ys[0] + 0.014, ZBK + 0.12, ry=0.4, s=0.8)
    P.place('cabin_interior', 'oil_tin', x0 + 0.45, ys[0] + 0.014, ZBK + 0.12, ry=-0.3, s=0.8)
    P.place('cabin_interior', 'can_rusted', x0 + 0.62, ys[0] + 0.014, ZBK + 0.12, ry=0.2, s=0.8)
    books(g, rng, x0 + 0.72, ys[0] + 0.014, ZBK + 0.12, 4)
    # under the bottom shelf hangs a pot and the cast pan on nails
    P.place('cabin_interior', 'brass_pan_01', x0 + 0.3, ys[0] - 0.4, ZBK + 0.04, rx=-math.pi / 2 + 0.05, s=1.0)
    P.place('cabin_interior', 'wicker_basket_01', x1 - 0.25, F, ZBK + 0.3, ry=0.3, s=0.9)
    P.place('cabin_interior', 'mousetrap', x0 + 0.25, F, ZBK + 0.12, ry=0.4, s=1.0)
    P.place('cabin_interior', 'ammo_box', x1 - 0.2, ys[2] + 0.014, ZBK + 0.12, ry=math.pi / 2 + 0.2, s=0.9)


# ---------------------------------------------------------------------------------------------- desk + photos
def desk(g, rec):
    rng = Rng(61)
    x0, x1 = 0.72, 1.88
    z1 = ZFR - 0.03; z0 = z1 - 0.55
    h = F + 0.74
    planks_top(g, rng, x0, x1, z0, z1, h, 0.035, along_axis='x', tint=(0.85, 0.6, 0.38), bevel=0.005)
    with g.tinted((0.78, 0.56, 0.36)):
        # two plank pedestals: left one with the drawer
        for (px0, px1) in ((x0 + 0.02, x0 + 0.42), (x1 - 0.12, x1 - 0.02)):
            for xx in (px0, px1):
                g.boxat('wood', xx, (F + h - 0.035) / 2, (z0 + z1) / 2, 0.022, h - 0.035 - F, z1 - z0 - 0.04, grain='y', bevel=0.003, uvo=(rng.u(0, 3), 0))
        g.boxat('wood', (x0 + 0.02 + x0 + 0.42) / 2, F + 0.08, z0 + 0.04, 0.4, 0.14, 0.02, grain='x', bevel=0.003)
        g.boxat('wood', (x0 + 0.02 + x0 + 0.42) / 2, F + 0.34, z0 + 0.04, 0.4, 0.3, 0.02, grain='x', bevel=0.003)
        g.boxat('wood', (x0 + x1) / 2, h - 0.08, z1 - 0.02, x1 - x0 - 0.04, 0.1, 0.02, grain='x', bevel=0.003)
    rec.box((x0 + x1) / 2, h - 0.02, (z0 + z1) / 2, (x1 - x0) / 2, 0.02, (z1 - z0) / 2, tag='top')
    rec.box(x0 + 0.22, (F + h) / 2, (z0 + z1) / 2, 0.21, (h - F) / 2, (z1 - z0) / 2 - 0.02)
    rec.box(x1 - 0.07, (F + h) / 2, (z0 + z1) / 2, 0.06, (h - F) / 2, (z1 - z0) / 2 - 0.02)
    # drawer_1 (in the left pedestal top), slides toward the room (-z)
    dxc = x0 + 0.22
    org = (dxc, h - 0.15, z0 + 0.25)
    with g.into('drawer_1'):
        with g.tinted((0.85, 0.62, 0.4)):
            g.boxat('wood', dxc, h - 0.1, z0 + 0.03, 0.38, 0.1, 0.02, grain='x', bevel=0.004)
            g.boxat('wood', dxc, org[1] - 0.004, org[2], 0.34, 0.008, 0.42, grain='z')
            for xx in (dxc - 0.17, dxc + 0.17):
                g.boxat('wood', xx, org[1] + 0.04, org[2], 0.012, 0.08, 0.42, grain='z')
        with g.tinted(IRON):
            g.boxat('metal', dxc, h - 0.1, z0 + 0.016, 0.06, 0.018, 0.016, bevel=0.003)
    # the journal desk anchor (the stories stand Ray's radio at (0.32, 0, 0.02) in this frame: yaw pi faces the room)
    rec.anchor('journal_desk', x0 + 0.85, h, (z0 + z1) / 2 + 0.02, math.pi)
    # on the desk: oil lamp, spectacles, letters, pocket watch, the standing photo, a notebook and pencil
    P.place('cabin_interior', 'vintage_oil_lamp', x0 + 0.18, h, z1 - 0.16, ry=0.3, s=0.55)
    rec.light('desk_lamp', 'point', x0 + 0.18, h + 0.3, z1 - 0.16, [1.0, 0.62, 0.3], 2.6, 5.5, 2.0, False, role='lamp')
    rec.anchor('desk_flame', x0 + 0.18, h + 0.24, z1 - 0.16)
    P.place('cabin_interior', 'standing_picture_frame_01', x0 + 0.45, h, z1 - 0.08, ry=math.pi - 0.25, s=0.9)
    P.place('cabin_interior', 'round_spectacles', x0 + 0.52, h + 0.002, z0 + 0.2, ry=2.6, s=1.0)
    P.place('cabin_interior', 'pocket_watch', x0 + 0.62, h + 0.004, z0 + 0.14, rx=-math.pi / 2, ry=0.7, s=1.0)
    with g.rect(CL['letter_b'], 0.01):
        g.boxat('cloth', x0 + 0.42, h + 0.003, z0 + 0.28, 0.21, 0.004, 0.27, ry=0.12)
    with g.rect(CL['letter_a'], 0.01):
        g.boxat('cloth', x0 + 0.5, h + 0.007, z0 + 0.3, 0.21, 0.004, 0.27, ry=-0.2)
    with g.rect(CL['notebook'], 0.01):
        g.boxat('cloth', x1 - 0.3, h + 0.006, z0 + 0.25, 0.2, 0.012, 0.25, ry=0.05)
    with g.tinted((0.75, 0.55, 0.2)):
        g.boxat('wood', x1 - 0.18, h + 0.016, z0 + 0.2, 0.15, 0.007, 0.007, ry=0.6, grain='x')
    # Pépère's photographs and his letters pinned up between the window and the coats
    P.place('cabin_interior', 'hanging_picture_frame_01', 0.42, F + 1.55, ZFR - 0.03, ry=math.pi, s=0.45)
    P.place('cabin_interior', 'hanging_picture_frame_02', 0.2, F + 1.98, ZFR - 0.03, ry=math.pi, s=0.4)
    for i, (px, py, key, w, hh, rz) in enumerate(((0.55, F + 2.02, 'photo_0', 0.13, 0.1, 0.05), (0.08, F + 1.42, 'photo_2', 0.12, 0.09, -0.06),
                                                    (0.62, F + 1.25, 'letter_b', 0.15, 0.19, 0.04), (0.38, F + 1.2, 'photo_5', 0.1, 0.13, -0.03))):
        with g.rect(CL[key], 0.0):
            with g.at(T(px, py, ZFR - 0.015) @ Ry(math.pi) @ Rz(rz)):
                g.box('cloth', w, hh, 0.002, faces={'pz', 'nz'})
        with g.tinted((0.3, 0.28, 0.25)):
            g.boxat('metal', px, py + hh / 2 - 0.012, ZFR - 0.02, 0.008, 0.008, 0.01)
    P.place('cabin_interior', 'postcard_set_01', 0.15, F + 1.7, ZFR - 0.012, ry=math.pi, rx=-math.pi / 2, s=0.25)
    rec.hit('photos', 0.35, F + 1.65, ZFR - 0.05, 0.4, 0.5, 0.06, label='Look', say="Pépère and Mémère at the lake, the year the ice went out in May. He wrote the date on every one.")
    rec.hit('letters', x0 + 0.5, h + 0.03, z0 + 0.28, 0.2, 0.04, 0.18, label='Read', say="His letters, never sent. 'The hound came back again. I leave the shed door open for him.'")
    chair(g, rec, Rng(62), x0 + 0.62, z0 - 0.25, 0.2)


# ---------------------------------------------------------------------------------------------- coats, rack, gear
def coats(g, rec):
    rng = Rng(71)
    x0, x1 = -0.42, 0.55
    y = F + 1.66
    z = ZFR - 0.035
    with g.tinted(DARKW):
        g.boxat('wood', (x0 + x1) / 2, y, z, x1 - x0, 0.1, 0.025, grain='x', bevel=0.004)
    pegs = [x0 + 0.12, x0 + 0.37, x0 + 0.62, x0 + 0.86]
    for px in pegs:
        g.logAB('wood', (px, y, z - 0.01), (px, y + 0.03, z - 0.12), 0.013, seg=8, lump=0, bow=0, taper=0.1, capA=False,
                colfn=lambda xl, n: np.array(DARKW))
    coat(g, pegs[0], y, z - 0.08, 'mackinaw', 0.12)
    coat(g, pegs[2], y, z - 0.08, 'wool_navy', -0.08, length=0.95)
    # toque and the fisherman's hat on the other pegs, a canvas pack
    with g.rect(CL['blanket_check'], 0.1):
        with g.at(T(pegs[1], y - 0.02, z - 0.1)):
            g.lathe('cloth', [(0.0, -0.08), (0.09, -0.07), (0.1, -0.02), (0.08, 0.06), (0.03, 0.1), (0.0, 0.11)], seg=12)
    P.place('cabin_interior', 'fishermans_hat', pegs[3], y - 0.16, z - 0.06, ry=math.pi, rx=-1.2, s=0.9)
    with g.rect(CL['canvas'], 0.02):
        with g.at(T(pegs[3] + 0.06, y - 0.42, z - 0.09)):
            g.box('cloth', 0.34, 0.42, 0.16, bevel=0.06)
    with g.rect(CL['leather'], 0.02):
        for sx in (-1, 1):
            g.tube('cloth', [(pegs[3] + 0.06 + sx * 0.1, y - 0.22, z - 0.17), (pegs[3] + 0.06 + sx * 0.1, y - 0.02, z - 0.12), (pegs[3] + 0.03, y + 0.03, z - 0.1)], 0.012, seg=4)
    # boots under the coats, a boot tray
    with g.tinted(DARKW):
        g.boxat('wood', 0.05, F + 0.012, z - 0.22, 0.7, 0.022, 0.32, grain='x', bevel=0.005)
    P.place('cabin_interior', 'rubber_boots', 0.05, F + 0.025, z - 0.22, ry=math.pi + 0.1, s=0.75)
    rec.box(0.05, F + 0.3, z - 0.22, 0.35, 0.3, 0.16)
    rec.hit('coats', 0.05, F + 1.35, z - 0.12, 0.5, 0.45, 0.12, label='Look', say="Pépère's mackinaw. It still smells of woodsmoke and Export A.")


def coat(g, x, y, z, key, lean=0.0, length=0.88):
    """a coat hanging from a peg: shoulders, a body that falls in folds, arms down the sides"""
    rows = []
    n = 14
    for i in range(n + 1):
        t = i / n
        yy = y - 0.04 - t * length
        w = 0.12 + 0.28 * min(1, t * 4) - 0.04 * t
        d = 0.05 + 0.09 * min(1, t * 3)
        rows.append((yy, w, d))
    V, UV, Fc = [], [], []
    seg = 18
    for i, (yy, w, d) in enumerate(rows):
        for j in range(seg + 1):
            a = j / seg * TAU
            fold = 1 + 0.06 * math.sin(a * 5 + i * 0.4) * (i / n)
            V.append((x + math.cos(a) * w * fold + lean * (i / n) * 0.1, yy, z + math.sin(a) * d * fold))
            UV.append((j / seg, i / n))
    W_ = seg + 1
    for i in range(n):
        for j in range(seg):
            a = i * W_ + j
            Fc.append((a, a + W_, a + W_ + 1, a + 1))
    with g.rect(CL[key], 0.02):
        g.add('cloth', V, Fc, UV, smooth=True)
        # sleeves
        for s in (-1, 1):
            g.tube('cloth', [(x + s * 0.3, y - 0.12, z), (x + s * 0.36, y - 0.4, z + 0.01), (x + s * 0.34, y - 0.7, z + 0.02)], 0.06, seg=8)


def gun_rack(g, rec):
    rng = Rng(81)
    z0, z1 = 1.35, 2.55
    x = XL + 0.02
    y = F + 1.72
    with g.tinted(DARKW):
        g.boxat('wood', x + 0.012, y - 0.05, (z0 + z1) / 2, 0.025, 0.14, z1 - z0, grain='z', bevel=0.004)
    # two pairs of antler-tine pegs
    for zz in (z0 + 0.22, z1 - 0.22):
        for k, yy in enumerate((y + 0.0, y - 0.32)):
            g.tube('wood', [(x + 0.02, yy, zz), (x + 0.12, yy + 0.02, zz), (x + 0.17, yy + 0.08, zz)], 0.016, seg=6, r_end=0.008)
        with g.tinted(DARKW):
            g.boxat('wood', x + 0.012, y - 0.2, zz, 0.025, 0.42, 0.08, grain='y', bevel=0.004)
    # the rifle on the upper pegs (pointing to the back of the room), the hatchet hanging below
    P.place('cabin_interior', 'bolt_action_rifle_7_62', x + 0.09, y + 0.03, (z0 + z1) / 2, ry=math.pi / 2, rx=0.0, s=0.95)
    P.place('cabin_interior', 'hatchet', x + 0.05, y - 0.62, z0 + 0.3, ry=math.pi / 2, rz=0.15, s=1.0)
    P.place('cabin_interior', 'binoculars', x + 0.08, y - 0.29, z1 - 0.2, ry=math.pi / 2, s=0.9)
    # snowshoes leaning against the wall in the corner behind the door
    for k, (zz, yaw) in enumerate(((2.75, 0.05), (2.9, -0.04))):
        snowshoe(g, x + 0.12 + k * 0.05, zz, yaw)
    rec.hit('gun_rack', x + 0.1, y - 0.1, (z0 + z1) / 2, 0.12, 0.35, 0.65, label='Look', say="Pépère's .303. Loaded? No. The shells are somewhere. He never kept them near the gun.")


def snowshoe(g, x, z, yaw):
    """bear-paw snowshoe leaning on the wall: ash frame (tube), rawhide webbing"""
    L, Wd = 0.95, 0.32
    with g.at(T(x, F + 0.02, z) @ Ry(yaw) @ Rz(1.32)):
        pts = []
        for a in np.linspace(0, TAU, 25):
            pts.append((L / 2 + math.cos(a) * L / 2, 0.0, math.sin(a) * Wd / 2 * (1 - 0.25 * math.cos(a))))
        with g.tinted((0.85, 0.65, 0.4)):
            g.tube('wood', pts, 0.011, seg=6)
        with g.rect(CL['rawhide'], 0.05):
            V = [(L / 2 + math.cos(a) * L / 2 * 0.96, 0.0, math.sin(a) * Wd / 2 * 0.95 * (1 - 0.25 * math.cos(a))) for a in np.linspace(0, TAU, 25)[:-1]]
            g.add('cloth', V + [(L / 2, 0.0, 0.0)], [(i, (i + 1) % 24, 24) for i in range(24)], [(v[0], v[2]) for v in V] + [(L / 2, 0)], smooth=False)
            g.add('cloth', V + [(L / 2, 0.0, 0.0)], [(i, 24, (i + 1) % 24) for i in range(24)], [(v[0], v[2]) for v in V] + [(L / 2, 0)], smooth=False)


# ---------------------------------------------------------------------------------------------- wood box, traps
def woodbox(g, rec):
    rng = Rng(88)
    x0, x1, z0, z1 = XR - 0.6, XR - 0.02, -1.5, -0.62
    h = 0.55
    with g.tinted((0.85, 0.66, 0.46)):
        for b in range(3):
            y = F + 0.05 + b * 0.175 + 0.08
            for z in (z0 + 0.011, z1 - 0.011):
                g.boxat('wood', (x0 + x1) / 2, y, z, x1 - x0, 0.165, 0.022, grain='x', bevel=0.003, uvo=(rng.u(0, 4), 0))
            g.boxat('wood', x0 + 0.011, y, (z0 + z1) / 2, 0.022, 0.165, z1 - z0 - 0.04, grain='z', bevel=0.003, uvo=(rng.u(0, 4), 0))
        g.boxat('wood', (x0 + x1) / 2, F + 0.03, (z0 + z1) / 2, x1 - x0, 0.03, z1 - z0, grain='z')
    with g.tinted(DARKW):
        for (px, pz) in ((x0 + 0.02, z0 + 0.02), (x0 + 0.02, z1 - 0.02), (x1 - 0.02, z0 + 0.02), (x1 - 0.02, z1 - 0.02)):
            g.boxat('wood', px, F + h / 2 + 0.01, pz, 0.045, h + 0.02, 0.045, grain='y', bevel=0.004)
    # splits inside lying along z
    for layer in range(4):
        for i in range(4):
            if layer == 3 and i > 1:
                continue
            xx = x0 + 0.1 + i * 0.12 + rng.u(-0.02, 0.02)
            split(g, rng, xx, F + 0.1 + layer * 0.1, (z0 + z1) / 2 + rng.u(-0.04, 0.04), 0.42, 0.075, ry=math.pi / 2 + rng.u(-0.1, 0.1), roll=rng.u(0, TAU))
    # colliders: floor of the box and its four walls (wood put in stays in)
    rec.box((x0 + x1) / 2, F + 0.03, (z0 + z1) / 2, (x1 - x0) / 2, 0.03, (z1 - z0) / 2)
    for z in (z0, z1):
        rec.box((x0 + x1) / 2, F + h / 2, z, (x1 - x0) / 2, h / 2, 0.015)
    rec.box(x0, F + h / 2, (z0 + z1) / 2, 0.015, h / 2, (z1 - z0) / 2)
    rec.anchor('woodbox', (x0 + x1) / 2, F + 0.1, (z0 + z1) / 2)
    P.place('cabin_interior', 'garden_gloves_01', x0 + 0.2, F + h + 0.02, z1 - 0.15, ry=0.7, s=0.9)
    P.place('cabin_interior', 'wooden_stool_02', x0 - 0.35, F, z0 - 0.25, ry=0.4, s=1.0)
    rec.box(x0 - 0.35, F + 0.1, z0 - 0.25, 0.14, 0.1, 0.11, 0.4)
    rec.hit('woodbox', (x0 + x1) / 2, F + h / 2, (z0 + z1) / 2, (x1 - x0) / 2 + 0.02, h / 2 + 0.03, (z1 - z0) / 2 + 0.02, kind='container', label='Wood box', action='woodbox')
    # bark scraps on the floor in front of it
    for i in range(6):
        with g.tinted((0.8, 0.7, 0.6)):
            g.boxat('bark', x0 - 0.12 + rng.u(-0.12, 0.08), F + 0.004, z0 + rng.u(0, 0.85), rng.u(0.03, 0.07), 0.008, rng.u(0.02, 0.05), ry=rng.u(0, 3))


def split(g, rng, x, y, z, length, r, ry=0.0, roll=0.0, node=None, tint=None):
    """a split of firewood: a pie wedge with bark on the round side, end grain at both ends"""
    ang = rng.u(0.9, 1.5)
    n = 6
    prof = [(0.0, 0.0)] + [(math.cos(-ang / 2 + ang * i / n) * r, math.sin(-ang / 2 + ang * i / n) * r) for i in range(n + 1)]
    tint = tint or tuple(np.array((0.95, 0.9, 0.82)) * (1 + 0.08 * rng.u(-1, 1)))
    with g.at(T(x, y, z) @ Ry(ry) @ Rx(roll)):
        # side faces along local x
        K = len(prof)
        for i in range(K):
            a = prof[i]; b = prof[(i + 1) % K]
            mat = 'bark' if (i >= 1 and i < K - 1) else 'wood'
            p = [(-length / 2, a[0], a[1]), (length / 2, a[0], a[1]), (length / 2, b[0], b[1]), (-length / 2, b[0], b[1])]
            # outward normal: for CCW profile (a->b) in (y,z) the face (a,b) normal = (0, db_z, -db_y)...
            nrm = np.cross(np.subtract(p[1], p[0]), np.subtract(p[3], p[0]))
            cen = np.array((0, sum(q[0] for q in prof) / K, sum(q[1] for q in prof) / K))
            fc = np.mean(p, 0)
            if np.dot(nrm, fc - cen) < 0:
                p = p[::-1]
            sd = rng.u(0, 3)
            uv = [((q[1] + q[2]) * 2 + sd, q[0] + sd) for q in p]
            with g.tinted(tint if mat == 'wood' else (0.9, 0.85, 0.8)):
                g.add(mat, p, [(0, 1, 2, 3)], uv, smooth=False)
        for s in (-1, 1):
            pts = [(s * length / 2, q[0], q[1]) for q in prof]
            uv = [(0.5 + q[1] / (2.4 * r) * 1.0, 0.5 + q[0] / (2.4 * r)) for q in prof]
            nrm = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))
            if np.dot(nrm, (s, 0, 0)) < 0:
                pts = pts[::-1]; uv = uv[::-1]
            with g.tinted(tint):
                g.add('endgrain', pts, [tuple(range(len(pts)))], uv, smooth=False)


def traps(g, rec):
    """the trapline gear on the right wall above the wood box: leg-hold traps on nails, fur stretchers with pelts"""
    rng = Rng(91)
    x = XR - 0.02
    for k, zz in enumerate((-1.45, -1.12, -0.8)):
        trap(g, rng, x, F + 1.95 - 0.06 * k, zz)
    # stretcher boards (tapered) with two pelts
    for k, (zz, pelt) in enumerate(((-0.35, True), (-0.05, True), (0.22, False))):
        with g.at(T(x - 0.03, F + 1.2, zz) @ Rx(0.04 * (k - 1))):
            prof = [(-0.08, 0.0), (0.08, 0.0), (0.06, 0.95), (0.0, 1.02), (-0.06, 0.95)]
            V = [(-0.006, p[1], p[0]) for p in prof] + [(-0.026, p[1], p[0]) for p in prof]
            with g.tinted((0.9, 0.78, 0.6)):
                g.add('wood', V[:5], [(0, 1, 2, 3, 4)], [(p[0] * 2 + 0.3, p[1]) for p in prof])
            if pelt:
                with g.rect(CL['pelt_skin'], 0.05):
                    pv = [(-0.03, 0.1 + p[1] * 0.8, p[0] * 1.35) for p in prof]
                    g.add('cloth', pv, [(4, 3, 2, 1, 0)], [(p[0], p[1]) for p in prof])
                with g.rect(CL['fur'], 0.05):
                    pv = [(-0.008, 0.1 + p[1] * 0.8, p[0] * 1.35) for p in prof]
                    g.add('cloth', pv, [(0, 1, 2, 3, 4)], [(p[0], p[1]) for p in prof])
    rec.hit('traps', x - 0.1, F + 1.6, -0.6, 0.12, 0.5, 0.95, label='Look', say="Number one-and-a-halfs and a couple of conibears. Marten, fisher. The stretchers still have his pencil marks.")


def trap(g, rng, x, y, z):
    """a leg-hold trap hanging by its chain: two jaws (half rings), springs, the pan"""
    with g.tinted((0.35, 0.26, 0.2)):
        # chain from the nail
        g.boxat('metal', x - 0.01, y + 0.02, z, 0.012, 0.012, 0.012)
        pts = [(x - 0.02, y + 0.02, z), (x - 0.03, y - 0.1, z + 0.01), (x - 0.03, y - 0.22, z)]
        g.tube('metal', pts, 0.005, seg=4)
        cy = y - 0.33
        for s in (-1, 1):
            arc = [(x - 0.03 + 0.0, cy + math.sin(a) * 0.075, z + s * math.cos(a) * 0.0 + math.cos(a) * 0.075 * s * 0 + s * 0.0) for a in np.linspace(0, math.pi, 9)]
            arc = [(x - 0.03, cy + math.cos(a) * 0.075, z + math.sin(a) * 0.075 * s) for a in np.linspace(-math.pi / 2, math.pi / 2, 9)]
            g.tube('metal', arc, 0.006, seg=5)
        g.tube('metal', [(x - 0.03, cy - 0.075, z), (x - 0.03, cy - 0.22, z)], 0.008, seg=5)
        for s in (-1, 1):
            g.tube('metal', [(x - 0.03, cy - 0.08, z + s * 0.02), (x - 0.025, cy - 0.2, z + s * 0.035), (x - 0.03, cy - 0.24, z + s * 0.01)], 0.009, seg=5)
        g.lathe('metal', [(0.0, 0.0), (0.03, 0.0), (0.03, 0.004)], seg=10) if False else None
        with g.at(T(x - 0.03, cy, z) @ Rz(math.pi / 2)):
            g.lathe('metal', [(0.0, -0.003), (0.032, -0.003), (0.032, 0.003), (0.0, 0.003)], seg=10)


# ---------------------------------------------------------------------------------------------- dry sink
def drysink(g, rec):
    rng = Rng(95)
    x0, x1 = XR - 0.56, XR - 0.02
    z0, z1 = 0.95, 2.3
    h = F + 0.8
    with g.tinted((0.62, 0.72, 0.66)):  # old green paint, worn
        for xx in (x0 + 0.012,):
            g.boxat('wood', xx, (F + h) / 2, (z0 + z1) / 2, 0.025, h - F, z1 - z0, grain='y', bevel=0.004, uvo=(rng.u(0, 3), 0))
        for zz in (z0 + 0.012, z1 - 0.012):
            g.boxat('wood', (x0 + x1) / 2, (F + h) / 2, zz, x1 - x0, h - F, 0.025, grain='y', bevel=0.004)
    # cupboard doors on the room side (x0 face): two panels
    with g.tinted((0.58, 0.7, 0.62)):
        for k in range(2):
            zc = z0 + (z1 - z0) * (k + 0.5) / 2
            g.boxat('wood', x0 - 0.01, F + 0.38, zc, 0.02, 0.56, (z1 - z0) / 2 - 0.05, grain='y', bevel=0.006, uvo=(rng.u(0, 3), 0))
    with g.tinted(IRON):
        for k in range(2):
            zc = z0 + (z1 - z0) * (k + 0.5) / 2
            g.boxat('metal', x0 - 0.025, F + 0.5, zc + (0.15 if k == 0 else -0.15), 0.012, 0.03, 0.03)
    # the well top: a shallow trough with boards, the enamel basin, the water pail and dipper
    planks_top(g, rng, x0, x1, z0, z1, h, 0.03, along_axis='z', tint=(0.85, 0.68, 0.48))
    with g.tinted((0.78, 0.62, 0.44)):
        g.boxat('wood', x0 + 0.012, h + 0.05, (z0 + z1) / 2, 0.025, 0.1, z1 - z0, grain='z', bevel=0.004)
        g.boxat('wood', (x0 + x1) / 2, h + 0.05, z0 + 0.012, x1 - x0, 0.1, 0.025, grain='x', bevel=0.004)
        g.boxat('wood', (x0 + x1) / 2, h + 0.05, z1 - 0.012, x1 - x0, 0.1, 0.025, grain='x', bevel=0.004)
    with g.tinted((0.95, 0.95, 0.93)):
        with g.rect(CL['sw_enamel_white']):
            with g.at(T((x0 + x1) / 2, h + 0.002, z0 + 0.45)):
                g.lathe('cloth', [(0.0, 0.0), (0.12, 0.002), (0.17, 0.07), (0.185, 0.085), (0.17, 0.08), (0.12, 0.015), (0.0, 0.012)], seg=26)
    with g.tinted((0.7, 0.75, 1.0)):
        with g.rect(CL['sw_enamel_blue']):
            with g.at(T((x0 + x1) / 2, h + 0.004, z0 + 0.45)):
                g.lathe('cloth', [(0.18, 0.082), (0.188, 0.087)], seg=26)
    P.place('cabin_interior', 'wooden_bucket_01', (x0 + x1) / 2 + 0.02, h, z1 - 0.32, ry=0.4, s=0.6)
    with g.tinted((0.85, 0.85, 0.82)):
        with g.rect(CL['sw_enamel_white']):
            with g.at(T((x0 + x1) / 2 - 0.05, h + 0.3, z1 - 0.3) @ Rz(0.5)):
                g.lathe('cloth', [(0.0, 0.0), (0.05, 0.0), (0.055, 0.06)], seg=12)
                g.tube('cloth', [(0.05, 0.05, 0), (0.25, 0.08, 0)], 0.006, seg=4)
    rec.box((x0 + x1) / 2, (F + h) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (h - F) / 2, (z1 - z0) / 2, tag='top')
    # towel on a rail on the end, a shelf over it on the wall with dishes and the soap
    with g.tinted(DARKW):
        g.logAB('wood', (x0 + 0.05, h - 0.12, z1 + 0.02), (x1 - 0.06, h - 0.12, z1 + 0.02), 0.012, seg=6, lump=0, bow=0)
    with g.rect(CL['ticking'], 0.05):
        blanket_drape(g, x0 + 0.1, x1 - 0.16, z1 + 0.0, z1 + 0.04, h - 0.105, 0.3, CL['ticking'], sides=('pz', 'nz'), seed=8, res=0.04, lump=0.005)
    sy = F + 1.95
    with g.tinted(PINE):
        g.boxat('wood', XR - 0.12, sy, 2.65, 0.22, 0.028, 0.8, grain='z', bevel=0.004)
        for zz in (2.3, 3.0):
            g.boxat('wood', XR - 0.04, sy - 0.08, zz, 0.08, 0.14, 0.025, grain='y')
    for k in range(4):
        with g.tinted((0.92, 0.92, 0.9)):
            with g.rect(CL['sw_enamel_white']):
                with g.at(T(XR - 0.13, sy + 0.015 + k * 0.012, 2.45)):
                    g.lathe('cloth', [(0.0, 0.0), (0.08, 0.0), (0.1, 0.012)], seg=16)
    P.place('cabin_interior', 'metal_jug', XR - 0.13, sy + 0.014, 2.75, ry=0.6, s=0.8)
    P.place('cabin_interior', 'pot_enamel_01', XR - 0.14, sy + 0.014, 2.95, ry=-0.4, s=0.8)
    rec.hit('drysink', (x0 + x1) / 2, h + 0.1, (z0 + z1) / 2, (x1 - x0) / 2, 0.12, (z1 - z0) / 2, label='Look', say="Lake water in the pail. Boil it first, Pépère's rule.")


# ---------------------------------------------------------------------------------------------- rug, lantern, misc
def rug(g, rx, rz, a=0.85, b=0.55):
    """an oval braided rag rug: concentric braids (texture rows) around the centre"""
    rings = 16
    seg = 48
    V, UV, Fc = [], [], []
    for i in range(rings + 1):
        t = i / rings
        for j in range(seg + 1):
            th = j / seg * TAU
            ra, rb = a * t, b * t
            if i == 0:
                ra, rb = 0.0, 0.0
            V.append((rx + math.cos(th) * ra, F + 0.006 + (0.004 if i < rings else 0.0), rz + math.sin(th) * rb))
            UV.append((j / seg * 6, 1 - t))
    W_ = seg + 1
    for i in range(rings):
        for j in range(seg):
            q = i * W_ + j
            Fc.append((q, q + 1, q + 1 + W_, q + W_))
    with g.rect(CL['rug'], 0.0):
        g.add('cloth', V, Fc, UV, smooth=True)


def lanterns(g, rec, tbl):
    # the table lantern hangs from the tie beam over the table on a wire hook
    x, z = tbl['x0'] + 0.42, -0.5
    beam_y = EAVE - 0.16
    y = beam_y - 0.62
    with g.tinted(IRON):
        g.tube('metal', [(x, beam_y - 0.1, z), (x, y + 0.36, z)], 0.003, seg=4)
        g.tube('metal', [(x - 0.02, beam_y - 0.1, z), (x, beam_y - 0.12, z + 0.02), (x + 0.02, beam_y - 0.1, z)], 0.006, seg=4)
    P.place('cabin_interior', 'Lantern_01', x, y, z, ry=0.4, s=1.2)
    rec.light('lantern', 'point', x, y + 0.16, z, [1.0, 0.58, 0.26], 5.5, 8.5, 2.0, True, role='lamp')
    rec.anchor('lantern_flame', x, y + 0.12, z)


def drying_line(g, rec):
    """a line over the stove side with mitts and socks drying (strung from the tie beam to the shield shelf)"""
    rng = Rng(97)
    a = np.array((0.6, EAVE - 0.4, -2.2)); b = np.array((2.45, EAVE - 0.35, -2.0))
    with g.rect(CL['sw_rope'], 0.05):
        g.tube('cloth', [a, (a + b) / 2 + np.array((0, -0.06, 0)), b], 0.004, seg=4)
    for k, (t, key) in enumerate(((0.2, 'wool_brown'), (0.35, 'blanket_grey'), (0.55, 'blanket_cream'), (0.75, 'mackinaw'))):
        p = a + (b - a) * t + np.array((0, -0.06 * math.sin(math.pi * t), 0))
        with g.rect(CL[key], 0.05):
            with g.at(T(*p) @ Ry(0.1)):
                if k % 2:
                    g.box('cloth', 0.09, 0.26, 0.03, bevel=0.012)
                    g.boxat('cloth', 0.05, -0.13, 0, 0.14, 0.06, 0.03, bevel=0.012)
                else:
                    g.box('cloth', 0.12, 0.2, 0.035, bevel=0.015)


def misc(g, rec):
    rng = Rng(101)
    # broom and dustpan in the corner by the shield, kindling basket by the stove
    P.place('cabin_interior', 'wooden_broom', 1.0, F + 0.02, ZBK + 0.15, ry=0.3, rx=0.18, s=0.95)
    # the thermometer by the door (inside), the column is its own node (scale y)
    tx, ty, tz = -0.33, F + 1.3, ZFR - 0.025
    with g.tinted((0.85, 0.8, 0.7)):
        g.boxat('wood', tx, ty, tz, 0.07, 0.32, 0.012, bevel=0.003)
    with g.rect(CL['sw_paper_brown'], 0.1):
        g.boxat('cloth', tx, ty, tz - 0.007, 0.05, 0.28, 0.002)
    with g.rect(CL['sw_jar_glass'], 0.1):
        with g.at(T(tx, ty - 0.12, tz - 0.012)):
            g.lathe('cloth', [(0.0, 0.0), (0.008, 0.004), (0.006, 0.24)], seg=8)
    with g.into('thermo_col'):
        with g.rect(CL['sw_thermo_red'], 0.1):
            with g.at(T(tx, ty - 0.115, tz - 0.016)):
                g.lathe('cloth', [(0.0, 0.0), (0.0035, 0.0), (0.0035, 0.22)], seg=6)
    rec.anchor('thermometer', tx, ty, tz - 0.02, math.pi)
    # calendar on the right wall by the dry sink
    with g.rect(CL['calendar'], 0.0):
        with g.at(T(XR - 0.015, F + 1.55, 0.6) @ Ry(-math.pi / 2)):
            g.box('cloth', 0.26, 0.38, 0.003, faces={'pz'})
    rec.anchor('calendar', XR - 0.02, F + 1.55, 0.6, -math.pi / 2)
    # a water bucket and the axe by the door, a pack basket
    P.place('cabin_interior', 'wooden_bucket_02', 2.05, F, 2.75, ry=0.2, s=0.75)
    rec.box(2.05, F + 0.13, 2.75, 0.24, 0.13, 0.24)


def build(g, rec):
    nodes = {}
    nodes.update(stove_model(g, rec))
    with g.into('cabin_interior'):
        rec.node = 'cabin_interior'
        hearth(g, rec)
        bunk(g, rec)
        d0, tbl = table(g, rec)
        nodes.update(d0)
        jar_shelves(g, rec)
        desk(g, rec)
        coats(g, rec)
        gun_rack(g, rec)
        woodbox(g, rec)
        traps(g, rec)
        drysink(g, rec)
        rug(g, 0.15, 0.35)
        lanterns(g, rec, tbl)
        drying_line(g, rec)
        misc(g, rec)
        rec.node = 'cabin_shell'
    nodes['drawer_1'] = {'origin': [0.72 + 0.22, F + 0.74 - 0.15, ZFR - 0.03 - 0.55 + 0.25], 'axis': [0, 0, -1], 'travel': 0.28}
    nodes['thermo_col'] = {'origin': [-0.33, F + 1.3 - 0.115, ZFR - 0.025 - 0.016]}
    return nodes
