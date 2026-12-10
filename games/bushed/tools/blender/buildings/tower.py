"""r12-buildings: the Grosnez fire tower (1958): a four-legged galvanised steel lookout tower of the Aermotor kind the
Ontario and Quebec forest services put up by the hundred, with a closed cab on top.

Same frame and numbers as tower() in src/world/reserve/sites.ts: origin on the ground at the tower's centre, +Z facing
the lake; legs at (+-B, +-B) on the ground tapering to (+-Tp, +-Tp) at the cab floor CY = TH; the cab CW square.
  - legs: 3 x 3 in angle iron on concrete piers, horizontal girts every section, X-braced faces (rods)
  - a stair column inside: 16 flights of 45 degree stairs switching back between two lanes, landings at each turn,
    handrails, the last flight up through a trap opening in the cab floor
  - the cab: a steel frame floor, tongue-and-groove lower walls, a band of 12 four-pane windows all round, a hip roof
    in galvanised steel with hip caps, a lightning rod (and its ground cable down a leg)
  - inside: the fire finder pedestal (0.5 x 1.0 x 0.5 like the game's, the brass finder is the game's own part),
    the lookout's lightning stool on glass insulators, a shelf with a radio
"""
import math
import numpy as np
import arch, lib
from arch import lin, quad_uv, poly_uv
from lib import T, Ry, Rng

TH, B, Tp, CW = 24.0, 3.0, 1.3, 3.2
NSEC = 7          # bracing sections
NFL = 16          # stair flights
LANE = 0.45       # stair lanes at z = +-LANE
RUN = 0.75        # flights run x = -RUN .. +RUN
GALV = (0.6, 0.61, 0.6)
GREEN = (0.24, 0.36, 0.25)
WHITE = (0.9, 0.89, 0.86)


def leg(sx, sz, h):
    k = B + (Tp - B) * (h / TH)
    return np.array([sx * k, h, sz * k])


def extrude(g, mat, prof, p0, p1, u, v, caps=True):
    """a prism: 2D profile [(a, b)] at p0 and p1 (offsets along u and v), side faces facing out"""
    p0, p1, u, v = (np.asarray(x, float) for x in (p0, p1, u, v))
    A = sum(prof[i][0] * prof[(i + 1) % len(prof)][1] - prof[(i + 1) % len(prof)][0] * prof[i][1] for i in range(len(prof))) / 2
    n = len(prof)
    P0 = [p0 + u * a + v * b for a, b in prof]
    P1 = [p1 + u * a + v * b for a, b in prof]
    for i in range(n):
        j = (i + 1) % n
        da, db = prof[j][0] - prof[i][0], prof[j][1] - prof[i][1]
        n2 = (db, -da) if A > 0 else (-db, da)
        quad_uv(g, mat, P0[i], P0[j], P1[j], P1[i], want=u * n2[0] + v * n2[1])
    if caps:
        w = p1 - p0
        poly_uv(g, mat, P1, want=w)
        poly_uv(g, mat, P0, want=-w)


def angle(g, mat, p0, p1, out_u, out_v, f=0.08, t=0.008):
    """an angle iron from p0 to p1: the heel on the line, its flanges running along -out_u and -out_v"""
    prof = [(0, 0), (f, 0), (f, t), (t, t), (t, f), (0, f)]
    extrude(g, mat, prof, p0, p1, -np.asarray(out_u, float), -np.asarray(out_v, float))


def rod(g, a, b, r=0.012):
    g.tube('bld_metal', [a, b], r, seg=5, smooth=True)


def build():
    g = arch.BGeo()
    rng = Rng(1958)
    cols = []

    def col(cx, cy, cz, hx, hy, hz):
        cols.append({'c': [round(cx, 3), round(cy, 3), round(cz, 3)], 'h': [round(hx, 3), round(hy, 3), round(hz, 3)], 'ry': 0.0})

    # ------------------------------------------------------------------ footings and legs
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        with g.tinted((0.86, 0.85, 0.82)):
            g.boxat('bld_concrete', sx * B, -0.1, sz * B, 0.62, 0.9, 0.62, bevel=0.03, grain='y')
        with g.tinted((0.3, 0.29, 0.28)):
            for ax, az in ((-0.07, -0.07), (0.07, 0.07), (-0.07, 0.07), (0.07, -0.07)):
                g.boxat('bld_metal', sx * B + ax, 0.38, sz * B + az, 0.03, 0.06, 0.03)
            # base plate
            g.boxat('bld_metal', sx * B, 0.36, sz * B, 0.26, 0.02, 0.26)
        with g.tinted(GALV):
            angle(g, 'bld_metal', leg(sx, sz, 0.35), leg(sx, sz, TH + 0.02), (sx, 0, 0), (0, 0, sz), f=0.1, t=0.01)
    # girts (horizontal angles) and X-bracing rods on each face
    levels = [0.5 + k * (TH - 0.5) / NSEC for k in range(NSEC + 1)]
    faces = [((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))]
    for li, h in enumerate(levels):
        for (a, b) in faces:
            pa, pb = leg(*a, h), leg(*b, h)
            outn = np.array([a[0] + b[0], 0, a[1] + b[1]], float) / 2
            # inset the girt a little inside the leg heel
            ins = -outn * 0.012
            with g.tinted(GALV):
                angle(g, 'bld_metal', pa + ins, pb + ins, outn, (0, 1, 0), f=0.065, t=0.007)
            if li < NSEC:
                h2 = levels[li + 1]
                qa, qb = leg(*a, h2), leg(*b, h2)
                with g.tinted((0.55, 0.56, 0.55)):
                    rod(g, pa + 0.03 * np.array([0, 1, 0]) - outn * 0.03, qb - 0.03 * np.array([0, 1, 0]) - outn * 0.03)
                    rod(g, pb + 0.03 * np.array([0, 1, 0]) - outn * 0.045, qa - 0.03 * np.array([0, 1, 0]) - outn * 0.045)
                    # a turnbuckle in the middle of each rod
                    for (s0, s1, off) in ((pa, qb, 0.03), (pb, qa, 0.045)):
                        m = (s0 + s1) / 2 - outn * off
                        d = s1 - s0
                        d = d / np.linalg.norm(d)
                        g.tube('bld_metal', [m - d * 0.09, m + d * 0.09], 0.022, seg=6)

    # ------------------------------------------------------------------ the stair column
    # four corner posts of the column, cross members at each landing
    PX, PZ = RUN + 0.42, LANE + 0.37
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        with g.tinted(GALV):
            angle(g, 'bld_metal', np.array([sx * PX, 0.0, sz * PZ]), np.array([sx * PX, TH - 0.12, sz * PZ]), (sx, 0, 0), (0, 0, sz), f=0.06, t=0.006)
        with g.tinted((0.86, 0.85, 0.82)):
            g.boxat('bld_concrete', sx * PX, 0.0, sz * PZ, 0.3, 0.2, 0.3)
    rise = TH / NFL
    nst = 8
    for k in range(NFL):
        y0 = k * rise
        lz = LANE if k % 2 == 0 else -LANE
        xa, xb = (RUN, -RUN) if k % 2 == 0 else (-RUN, RUN)   # bottom x -> top x
        dirx = np.sign(xb - xa)
        # stringers (channels) along both edges of the lane
        for ez in (lz - 0.36, lz + 0.36):
            a = np.array([xa, y0 - 0.08, ez])
            b = np.array([xb, y0 + rise - 0.08, ez])
            with g.tinted(GALV):
                extrude(g, 'bld_metal', [(-0.0, -0.09), (0.0, 0.09), (0.012, 0.09), (0.012, -0.09)], a, b, (0, 0, 1 if ez > lz else -1), np.cross([0, 0, 1], (b - a) / np.linalg.norm(b - a)))
        # treads (weathered planks on angle clips) and the risers' open gaps
        run = (xb - xa) / nst
        with g.tinted((0.72, 0.7, 0.66)):
            for j in range(1, nst):
                tx = xa + run * j
                ty = y0 + rise * j / nst
                g.boxat('bld_deck', tx + dirx * 0.0, ty - 0.017, lz, abs(run) + 0.04, 0.035, 0.7, grain='z')
        # handrail on the outer side (and the inner side for the lane next to the column's middle)
        for side in (1, -1):
            ez = lz + side * 0.37
            if side * lz < 0 and k not in (0, NFL - 1):
                continue   # the inner rail is shared with the next flight's outer one: skip it
            a = np.array([xa, y0 + 0.9, ez])
            b = np.array([xb, y0 + rise + 0.9, ez])
            with g.tinted(GALV):
                g.tube('bld_metal', [a, b], 0.022, seg=6)
                g.tube('bld_metal', [a - np.array([0, 0.45, 0]), b - np.array([0, 0.45, 0])], 0.016, seg=5)
                for t in (0.15, 0.5, 0.85):
                    p = a + (b - a) * t
                    g.tube('bld_metal', [p - np.array([0, 0.92, 0]), p], 0.017, seg=5)
        # the landing at the top of this flight (not under the cab)
        if k < NFL - 1:
            lx = xb + dirx * 0.2
            ly = y0 + rise
            with g.tinted((0.7, 0.68, 0.64)):
                for q in range(4):
                    g.boxat('bld_deck', lx, ly - 0.02, -0.66 + q * 0.44, 0.42, 0.04, 0.42, grain='x')
            with g.tinted(GALV):
                angle(g, 'bld_metal', np.array([lx + dirx * 0.21, ly - 0.04, -PZ]), np.array([lx + dirx * 0.21, ly - 0.04, PZ]), (dirx, 0, 0), (0, 1, 0), f=0.06, t=0.006)
                angle(g, 'bld_metal', np.array([xb, ly - 0.04, -PZ]), np.array([xb, ly - 0.04, PZ]), (-dirx, 0, 0), (0, 1, 0), f=0.06, t=0.006)
                # guard rail round the landing's end
                g.tube('bld_metal', [np.array([lx + dirx * 0.2, ly + 0.95, -PZ]), np.array([lx + dirx * 0.2, ly + 0.95, PZ])], 0.022, seg=6)
                g.tube('bld_metal', [np.array([lx + dirx * 0.2, ly + 0.5, -PZ]), np.array([lx + dirx * 0.2, ly + 0.5, PZ])], 0.016, seg=5)
    # a step-off pad at the foot of the stairs
    with g.tinted((0.86, 0.85, 0.82)):
        g.boxat('bld_concrete', RUN + 0.55, 0.0, LANE, 0.9, 0.16, 1.0, bevel=0.02)

    # ------------------------------------------------------------------ the cab
    CY = TH
    hw = CW / 2
    # floor frame (channels round the edge) and joists, a plank floor
    with g.tinted(GALV):
        for s in (-1, 1):
            g.boxat('bld_metal', 0, CY - 0.09, s * (hw + 0.18), CW + 0.44, 0.18, 0.06)
            g.boxat('bld_metal', s * (hw + 0.18), CY - 0.09, 0, 0.06, 0.18, CW + 0.32)
        for q in range(5):
            x = -hw + 0.2 + q * (CW - 0.4) / 4
            g.boxat('bld_metal', x, CY - 0.09, 0, 0.08, 0.16, CW + 0.3)
    hatch = (-RUN - 0.05, RUN + 0.1, -LANE - 0.38, -LANE + 0.38)   # the trap opening over the last flight (x0, x1, z0, z1)
    with g.tinted((0.66, 0.6, 0.52)):
        n = 14
        wpl = (CW + 0.4) / n
        for q in range(n):
            z = -hw - 0.2 + (q + 0.5) * wpl
            z0, z1 = z - wpl / 2, z + wpl / 2
            if z1 > hatch[2] and z0 < hatch[3]:
                # planks cut round the hatch
                for (x0, x1) in ((-hw - 0.2, hatch[0]), (hatch[1], hw + 0.2)):
                    g.boxat('bld_deck', (x0 + x1) / 2, CY + 0.02, z, x1 - x0, 0.04, wpl - 0.006, grain='x')
            else:
                g.boxat('bld_deck', 0, CY + 0.02, z, CW + 0.4, 0.04, wpl - 0.006, grain='x')
    # the trap door, propped open against a post, and a guard rail round the opening
    with g.tinted((0.6, 0.55, 0.48)):
        g.boxat('bld_deck', (hatch[0] + hatch[1]) / 2, CY + 0.04 + (hatch[3] - hatch[2]) / 2, hatch[2] - 0.03, hatch[1] - hatch[0], hatch[3] - hatch[2], 0.04, grain='y')
    with g.tinted(GALV):
        g.tube('bld_metal', [np.array([hatch[0], CY + 0.95, hatch[3] + 0.03]), np.array([hatch[1] - 0.2, CY + 0.95, hatch[3] + 0.03])], 0.02, seg=6)
        for x in (hatch[0], hatch[1] - 0.2):
            g.tube('bld_metal', [np.array([x, CY + 0.04, hatch[3] + 0.03]), np.array([x, CY + 0.95, hatch[3] + 0.03])], 0.018, seg=5)
    # four walls
    SILL, HEAD, TOP = 1.0, 2.2, 2.32
    for r in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        M = T(0, CY, 0) @ Ry(r) @ T(0, 0, hw)
        with g.at(M):
            # lower wall: tongue-and-groove boards, painted, outside and in
            with g.tinted(lin(GREEN)):
                nb = 20
                bw = CW / nb
                for q in range(nb):
                    x = -hw + (q + 0.5) * bw
                    g.boxat('bld_paint', x, (0.04 + SILL) / 2, 0.012, bw - 0.008, SILL - 0.04, 0.024, grain='y', bevel=0.004)
            with g.tinted(lin((0.86, 0.84, 0.76))):
                quad_uv(g, 'bld_paint', (-hw, 0.04, -0.06), (hw, 0.04, -0.06), (hw, SILL, -0.06), (-hw, SILL, -0.06), want=(0, 0, -1))
                quad_uv(g, 'bld_paint', (-hw, HEAD, -0.06), (hw, HEAD, -0.06), (hw, TOP, -0.06), (-hw, TOP, -0.06), want=(0, 0, -1))
            with g.tinted(lin(WHITE)):
                # the corner post (each wall brings its right-hand one), mullions, sill (sloped), head and frieze
                g.boxat('bld_paint', hw, (0.04 + TOP) / 2, 0.0, 0.12, TOP - 0.04, 0.12, grain='y')
                for q in (1, 2):
                    x = -hw + q * CW / 3
                    g.boxat('bld_paint', x, (SILL + HEAD) / 2, 0.0, 0.1, HEAD - SILL, 0.1, grain='y')
                with g.at(T(0, SILL, 0.03) @ lib.Rx(0.12)):
                    g.box('bld_paint', CW + 0.16, 0.04, 0.12)
                g.boxat('bld_paint', 0, HEAD + 0.03, 0.01, CW + 0.1, 0.07, 0.1)
                g.boxat('bld_paint', 0, (HEAD + TOP) / 2 + 0.03, 0.02, CW + 0.12, TOP - HEAD - 0.05, 0.03)
                # four-pane sashes in each bay
                for q in range(3):
                    x0, x1 = -hw + q * CW / 3 + 0.05, -hw + (q + 1) * CW / 3 - 0.05
                    y0, y1 = SILL + 0.02, HEAD
                    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
                    fr = 0.055
                    for (bx, by, sx, sy) in ((xc, y0 + fr / 2, x1 - x0, fr), (xc, y1 - fr / 2, x1 - x0, fr),
                                             (x0 + fr / 2, yc, fr, y1 - y0), (x1 - fr / 2, yc, fr, y1 - y0),
                                             (xc, yc, x1 - x0, 0.03), (xc, yc, 0.03, y1 - y0)):
                        g.boxat('bld_paint', bx, by, -0.02, sx, sy, 0.04)
                    quad_uv(g, 'bld_glass', (x0, y0, -0.035), (x1, y0, -0.035), (x1, y1, -0.035), (x0, y1, -0.035), want=(0, 0, 1))
    # the hip roof
    RY0, RY1, OV = TOP, 3.1, 0.38
    slope = (RY1 - RY0) / hw
    ey = RY0 - OV * slope
    E = hw + OV
    apex = np.array([0, CY + RY1, 0])
    for r in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        R4 = Ry(r)[:3, :3]
        a = R4 @ np.array([-E, CY + ey, E]); b = R4 @ np.array([E, CY + ey, E])
        nrm = R4 @ np.array([0, 1.0, slope])
        exv = R4 @ np.array([1.0, 0, 0])
        eyv = np.cross(nrm, exv); eyv = eyv / np.linalg.norm(eyv)
        with g.tinted(lin((0.68, 0.69, 0.68))):
            poly_uv(g, 'bld_corr', [a, b, apex + nrm * 0.0], origin=a, ex=exv, ey=-eyv if eyv[1] < 0 else eyv, want=nrm)
            # the roof deck's thickness at the eave (fascia) and the soffit under the overhang
            a2, b2 = a - np.array([0, 0.14, 0]), b - np.array([0, 0.14, 0])
            out = R4 @ np.array([0, 0, 1.0])
            quad_uv(g, 'bld_paint', a2, b2, b, a, want=out)
        with g.tinted(lin(WHITE)):
            ai, bi = R4 @ np.array([-hw, CY + TOP - 0.02, hw]), R4 @ np.array([hw, CY + TOP - 0.02, hw])
            quad_uv(g, 'bld_paint', a - np.array([0, 0.14, 0]), b - np.array([0, 0.14, 0]), bi, ai, want=(0, -1, 0))
        # the ceiling inside (boards under the rafters)
        with g.tinted(lin((0.95, 0.9, 0.8))):
            ci = [R4 @ np.array([-hw + 0.06, CY + TOP, hw - 0.06]), R4 @ np.array([hw - 0.06, CY + TOP, hw - 0.06]), apex - np.array([0, 0.12, 0])]
            poly_uv(g, 'bld_board', ci, want=-nrm)
        # hip caps
        with g.tinted(lin((0.6, 0.61, 0.6))):
            h0 = R4 @ np.array([E, CY + ey, E])
            g.tube('bld_metal', [h0 + np.array([0, 0.03, 0]), apex + np.array([0, 0.03, 0])], 0.035, seg=6)
    # the cap, the finial and the lightning rod, its cable down the (+x, -z) leg
    with g.tinted(lin((0.55, 0.56, 0.55))):
        g.boxat('bld_metal', 0, CY + RY1 + 0.03, 0, 0.18, 0.08, 0.18)
        g.tube('bld_metal', [apex + np.array([0, 0.05, 0]), apex + np.array([0, 1.2, 0])], 0.012, seg=5)
        g.tube('bld_metal', [apex + np.array([0, 1.15, 0]), apex + np.array([0, 1.32, 0])], 0.012, r_end=0.002, seg=5)
    with g.tinted((0.25, 0.2, 0.15)):
        pts = [apex + np.array([0.03, 0.05, 0]), np.array([E, CY + ey + 0.05, -E]), np.array([hw + 0.2, CY - 0.1, -hw - 0.2])]
        pts += [leg(1, -1, h) + np.array([0.04, 0, -0.04]) for h in np.linspace(TH - 0.2, 0.3, 6)]
        pts.append(np.array([B + 0.3, -0.3, -B - 0.3]))
        g.tube('bld_metal', pts, 0.006, seg=4)

    # ------------------------------------------------------------------ inside the cab
    # the fire finder's pedestal (the game's finder sits at CY + 1.1): a wooden box, a round brass-rimmed table
    with g.tinted(lin((0.55, 0.42, 0.3))):
        g.boxat('bld_stain', 0, CY + 0.04 + 0.48, 0, 0.5, 0.96, 0.5, grain='y', bevel=0.01)
    with g.at(T(0, CY + 1.0, 0)):
        with g.tinted(lin((0.45, 0.35, 0.25))):
            g.boxat('bld_stain', 0, 0.01, 0, 0.3, 0.02, 0.3)
        with g.tinted(lin((0.82, 0.78, 0.68))):
            g.lathe('bld_paint', [(0.4, 0.05), (0.0, 0.05)], seg=20, smooth=False)   # the map table (faces up)
        with g.tinted(lin((0.75, 0.55, 0.25))):
            g.lathe('bld_metal', [(0.4, 0.02), (0.42, 0.02), (0.42, 0.065), (0.4, 0.065), (0.4, 0.05)], seg=20, smooth=False)
        with g.tinted(lin((0.4, 0.3, 0.2))):
            g.lathe('bld_stain', [(0.0, 0.02), (0.4, 0.02)], seg=20, smooth=False)   # its underside (faces down)
    # the lightning stool: a wooden stool on four glass insulators
    with g.at(T(-0.9, CY + 0.04, -0.8)):
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            with g.at(T(sx * 0.16, 0, sz * 0.16)):
                with g.tinted((0.3, 0.55, 0.5)):
                    g.lathe('bld_glass', [(0.0, 0.0), (0.045, 0.0), (0.05, 0.03), (0.035, 0.06), (0.04, 0.08), (0.02, 0.1), (0.0, 0.1)], seg=8, smooth=True)
            with g.tinted(lin((0.5, 0.38, 0.26))):
                g.boxat('bld_stain', sx * 0.16, 0.36, sz * 0.16, 0.04, 0.52, 0.04, grain='y')
        with g.tinted(lin((0.55, 0.42, 0.3))):
            g.boxat('bld_stain', 0, 0.63, 0, 0.42, 0.035, 0.42)
            for s in (-1, 1):
                g.boxat('bld_stain', 0, 0.3, s * 0.16, 0.32, 0.03, 0.02)
    # a shelf under the +x window with a two-way radio and a logbook
    with g.at(T(hw - 0.2, CY + 0.04, 0.6)):
        with g.tinted(lin((0.55, 0.42, 0.3))):
            g.boxat('bld_stain', 0, 0.78, 0, 0.32, 0.03, 0.9)
            for s in (-1, 1):
                g.boxat('bld_stain', 0.1, 0.4, s * 0.4, 0.03, 0.76, 0.03, grain='y')
        with g.tinted((0.12, 0.12, 0.12)):
            g.boxat('bld_metal', -0.02, 0.88, 0.1, 0.22, 0.17, 0.3)
        with g.tinted((0.5, 0.5, 0.5)):
            g.boxat('bld_metal', -0.13, 0.9, 0.1, 0.01, 0.1, 0.24)
        with g.tinted(lin((0.45, 0.2, 0.15))):
            g.boxat('bld_board', 0.0, 0.81, -0.25, 0.2, 0.03, 0.28)

    # ------------------------------------------------------------------ colliders (the game keeps its own legs, floor and walls)
    # the stair column's posts and the concrete footings
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        col(sx * B, 0.1, sz * B, 0.31, 0.25, 0.31)
    col(0, 1.5, 0, PX + 0.05, 1.5, PZ + 0.05)   # the stair column (the climb itself is the game's teleport)
    return g, cols, {'hatch': [(hatch[0] + hatch[1]) / 2, CY + 0.15, (hatch[2] + hatch[3]) / 2], 'up': [0.8, CY + 0.1, 0.8]}
