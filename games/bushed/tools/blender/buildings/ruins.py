"""r12-buildings: the ruins of Camp 7 (1931-1946), the bunkhouse of a logging camp (ruins() in src/world/reserve/sites.ts).

Parts, each its own node so the game can set it on the ground where it stands:
  wall_b  the back wall still standing: six courses of round logs, saddle-notched, grey and checked, moss on the tops,
          one course broken off short, a rotted gap (origin: the wall's centre at the ground; logs along X)
  wall_s  the side wall: four courses stepping down where the logs have fallen (logs along X; the game turns it)
  pier    one fieldstone footing (the game puts twelve)
  stove   the barrel-and-box camp stove, rusted through, its pipe broken off
Same sizes as the old kit's boxes: course k at y = 0.35 + 0.32 k, back wall 7.4 m (odd courses 0.6 m shorter).
"""
import math
import numpy as np
import arch, lib
from arch import lin
from lib import T, Ry, Rx, Rz, Rng

GREY = (0.66, 0.62, 0.56)


def moss_fn(base, seed):
    """per-vertex colour: grey weathered wood, green moss on the upper side, dark rot toward the ends"""
    rng = Rng(seed)
    ph = rng.u(0, 10)

    def f(x, n):
        up = max(0.0, n[1])
        m = np.clip((up - 0.55) * 2.2, 0, 1) * (0.55 + 0.45 * math.sin(x * 2.3 + ph))
        c = np.array(base) * (0.92 + 0.08 * math.sin(x * 5.1 + ph))
        moss = np.array([0.26, 0.32, 0.16])
        return tuple(c * (1 - m) + moss * m)
    return f


def wall(g, rng, lengths, r=0.16, gap=None, broken=()):
    for k, L in enumerate(lengths):
        if L <= 0:
            continue
        y = 0.35 + 0.32 * k
        rr = r * rng.u(0.92, 1.08)
        segs = [(-L / 2, L / 2)]
        if gap and gap[0] == k:
            segs = [(-L / 2, gap[1]), (gap[2], L / 2)]
        for i, (a, b) in enumerate(segs):
            seed = rng.i(0, 9999)
            cutB = (1.0, rng.u(-0.6, 0.6)) if (k in broken or gap and gap[0] == k) else None
            with g.at(T(a, y, 0.0)):
                g.log('bld_log', b - a, rr, seed=seed, seg=10, ring=0.4, taper=0.04, lump=0.03, bow=0.02,
                      capmat='bld_endgrain', capuv=(0.0, 0.0, 1.0, 1.0), cutB=cutB, colfn=moss_fn(lin(GREY), seed))
        # chinking long gone: a few dark gaps between the courses are just shadow; the saddle notches show as the
        # crossing stubs of the missing end walls (short log ends)
        for s in (-1, 1):
            if k % 2 == 1 and L > 1.0:
                with g.at(T(s * (L / 2 - 0.25), y - 0.16, -0.35) @ Ry(-math.pi / 2)):
                    g.log('bld_log', 0.7, rr * 0.95, seed=rng.i(0, 999), seg=10, ring=0.4, capmat='bld_endgrain',
                          capuv=(0.0, 0.0, 1.0, 1.0), cutB=(1.0, rng.u(-0.5, 0.5)), colfn=moss_fn(lin(GREY), k + s))


def build():
    g = arch.BGeo()
    rng = Rng(1931)
    with g.into('wall_b'):
        # the back wall: six courses (odd ones 0.6 m shorter), the top course broken, a rotted gap in course 3
        wall(g, rng, [7.4, 6.8, 7.4, 6.8, 7.4, 4.6], gap=(3, -1.2, -0.3), broken=(5,))
    with g.into('wall_s'):
        wall(g, rng, [5.5, 4.4, 3.3, 2.2], broken=(2, 3))
    with g.into('pier'):
        with g.tinted((0.85, 0.83, 0.8)):
            with g.at(T(0, 0.12, 0)):
                g.stone('bld_stone', rng, 0.62, 0.55, 0.6, sub=2, rough=0.2)
        with g.tinted((0.5, 0.56, 0.36)):
            with g.at(T(0.04, 0.34, -0.02)):
                g.stone('bld_stone', rng, 0.4, 0.12, 0.36, sub=1, rough=0.25)
    with g.into('stove'):
        rust = lin((0.42, 0.25, 0.16))
        with g.tinted(rust):
            # a box stove on short legs, its door hanging open, a collar and a broken-off pipe
            g.boxat('bld_metal', 0, 0.38, 0, 0.6, 0.5, 0.9, bevel=0.02)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    g.boxat('bld_metal', sx * 0.24, 0.07, sz * 0.38, 0.06, 0.14, 0.06)
            with g.at(T(0.3, 0.38, 0.45) @ Ry(-1.1)):
                g.boxat('bld_metal', -0.15, 0, 0.012, 0.3, 0.3, 0.025)
            with g.at(T(0, 0.63, -0.3)):
                g.lathe('bld_metal', [(0.0, 0.0), (0.1, 0.0), (0.1, 0.08), (0.0, 0.08)], seg=10)
            g.tube('bld_metal', [(0, 0.7, -0.3), (0, 1.3, -0.3), (0.05, 1.55, -0.33)], 0.08, seg=10)
            g.tube('bld_metal', [(0.9, 0.06, -0.6), (1.4, 0.1, -0.9)], 0.08, seg=10)
        with g.tinted((0.08, 0.06, 0.05)):
            g.boxat('bld_dark', 0, 0.38, 0.452, 0.36, 0.28, 0.01, faces={'pz'})
    cols = []
    return g, cols
