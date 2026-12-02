"""Outside the cabin: the porch dressing (rocker, firewood stack, lantern, wash bench), the woodshed (mostly empty:
filling it is the player's job), chopping block and rounds, sawbuck, fire pit with log seats, the outhouse, the rain
barrel, a canoe on trestles behind the cabin, and the jeep park. Outbuildings are their own nodes that settle on the
terrain in the game (meta nodes[...].snap = true): their geometry is built around their own origin on the ground.
"""
import math
import numpy as np
from lib import T, Ry, Rx, Rz, Rng, TAU, along
from plan import *  # noqa
import props as P
import interior as I

CL = {}
GREY = (0.82, 0.79, 0.74)
WEATHER = (0.76, 0.73, 0.68)
ROT = -0.6  # SPOTS.cabin.rot (for world <-> cabin conversions)


def to_local(wx, wz):
    c, s = math.cos(ROT), math.sin(ROT)
    return c * wx - s * wz, s * wx + c * wz


def round_(g, rng, x, y, z, h, r, top='endgrain', seed=0, bark=True):
    """a bucked round standing on end: bark sides, end grain top/bottom"""
    with g.at(T(x, y, z) @ Rz(math.pi / 2)):
        g.log('bark' if bark else 'wood', h, r, seed=seed, seg=14, ring=0.2, taper=0.0, lump=0.05, bow=0.0, capA=True, capB=True,
              capmat=top, capuv=(0.5, 0.0, 1.0, 1.0), colfn=lambda xl, n: np.array((0.9, 0.86, 0.8)) if xl >= 0 else np.array((0.95, 0.9, 0.82)))


# ---------------------------------------------------------------------------------------------- porch dressing
def porch_dressing(g, rec):
    rng = Rng(301)
    F_ = FLOOR
    # the rocker on the right of the porch, looking out over the clearing toward the fire pit
    cx, cz = 1.75, 4.35
    ry = 0.55
    P.place('cabin_shell', 'Rockingchair_01', cx, F_, cz, ry=ry, s=1.0)
    rec.anchor('porch_chair', cx, F_ + 0.45, cz, ry)
    rec.box(cx, F_ + 0.45, cz, 0.32, 0.45, 0.4, ry)
    rec.hit('porch_chair', cx, F_ + 0.5, cz, 0.3, 0.12, 0.3, ry, kind='seat', label='Sit', action='sit_porch')
    # split firewood stacked against the front wall right of the window (ends out), on two poles
    x0, x1 = 0.35, 2.35
    zf = D / 2 + R + 0.25
    for x in (x0, x1):
        g.logAB('wood', (x, F_, zf - 0.2), (x, F_ + 1.05, zf - 0.2), 0.04, seed=int(x * 10), seg=8, capA=False,
                colfn=lambda xl, n: np.array(WEATHER))
    for layer in range(7):
        x = x0 + 0.08 + (layer % 2) * 0.05
        while x < x1 - 0.08:
            r = rng.u(0.06, 0.085)
            I.split(g, rng, x + r, F_ + 0.07 + layer * 0.13 + rng.u(-0.01, 0.01), zf, 0.4 + rng.u(-0.03, 0.02), r * 1.5,
                    ry=math.pi / 2 + rng.u(-0.06, 0.06), roll=rng.u(0, TAU))
            x += r * 2 + 0.01
    rec.box((x0 + x1) / 2, F_ + 0.5, zf, (x1 - x0) / 2, 0.5, 0.22)
    # wash bench on the left of the door with the basin and a towel; boots
    bx, bz = -2.3, 4.0
    with g.tinted(GREY):
        I.planks_top(g, rng, bx - 0.25, bx + 0.25, bz - 0.55, bz + 0.55, F_ + 0.46, 0.04, along_axis='z', tint=GREY)
        for (lx, lz) in ((bx - 0.18, bz - 0.45), (bx + 0.18, bz - 0.45), (bx - 0.18, bz + 0.45), (bx + 0.18, bz + 0.45)):
            g.logAB('wood', (lx, F_, lz), (lx, F_ + 0.44, lz), 0.03, seed=int(lz * 100), seg=8, capA=False, colfn=lambda xl, n: np.array(GREY))
    P.place('cabin_shell', 'wooden_bucket_02', bx, F_ + 0.46, bz - 0.2, ry=0.3, s=0.55)
    P.place('cabin_shell', 'rubber_boots', bx + 0.05, F_, bz + 0.85, ry=0.2, s=0.75)
    rec.box(bx, F_ + 0.23, bz, 0.26, 0.23, 0.56)
    # the porch lantern on a nail on the left post's truss beam
    lx, ly, lz = -W / 2 + 0.25, ySide(NC - 1) - 0.1, ZP - 0.15
    with g.tinted(I.IRON):
        g.tube('metal', [(lx, ly + 0.25, lz), (lx, ly - 0.05, lz)], 0.003, seg=4)
    P.place('cabin_shell', 'Lantern_01', lx, ly - 0.4, lz, ry=0.3, s=1.15)
    rec.light('porch_lamp', 'point', lx, ly - 0.24, lz, [1.0, 0.6, 0.3], 3.2, 9.0, 2.0, False, role='lamp')
    rec.anchor('porch_flame', lx, ly - 0.28, lz)
    # porch anchor (the dingbats roost under the eave above it; the footpaths start in front of it)
    rec.anchor('porch', -0.9, F_, D / 2 + 1.0)
    # an axe leaning by the door, a snow shovel
    P.place('cabin_shell', 'wooden_axe', -0.32, F_, D / 2 + R + 0.12, ry=math.pi, rx=-0.2, s=1.0)
    P.place('cabin_shell', 'rusted_spade_01', 2.65, F_, D / 2 + R + 0.55, ry=-0.4, rx=0.12, s=0.95)


# ---------------------------------------------------------------------------------------------- the woodshed
def woodshed(g, rec, nodes):
    """lean-to woodshed in the woodyard (old site: cabin-local x 14.9..16.6, z -0.6..3.0), open toward the cabin"""
    rng = Rng(401)
    ox, oz = 15.75, 1.2
    node = 'woodshed'
    nodes[node] = {'origin': [ox, 0.0, oz], 'snap': True}
    sw, sd, hf, hb = 3.6, 1.7, 2.3, 1.7       # width (along z), depth (along x), front and back post heights
    # shed frame: local u along cabin z, local v along cabin x (open side toward -x)
    def P_(u, y, v):
        return (ox + v, y, oz + u)
    with g.into(node):
        rec.node = node
        front, back = -sd / 2, sd / 2      # v of the front (open, toward the cabin) and back walls
        posts = [(-sw / 2, front, hf), (0.0, front, hf), (sw / 2, front, hf), (-sw / 2, back, hb), (0.0, back, hb), (sw / 2, back, hb)]
        for (u, v, h) in posts:
            g.logAB('wood', P_(u, -0.15, v), P_(u, h, v), 0.07, seed=rng.i(1, 999), seg=10, taper=0.1, capA=False,
                    colfn=lambda xl, n: np.array(WEATHER))
            rec.box(ox + v, h / 2, oz + u, 0.08, h / 2, 0.08)
        # plates and rafters
        for v, h in ((front, hf), (back, hb)):
            g.logAB('wood', P_(-sw / 2 - 0.25, h + 0.02, v), P_(sw / 2 + 0.25, h + 0.02, v), 0.075, seed=rng.i(1, 999), seg=10,
                    colfn=lambda xl, n: np.array(WEATHER))
        for u in (-sw / 2, -0.6, 0.6, sw / 2):
            g.logAB('wood', P_(u, hf + 0.12, front - 0.4), P_(u, hb + 0.12, back + 0.35), 0.05, seed=rng.i(1, 999), seg=8,
                    colfn=lambda xl, n: np.array(WEATHER))
        # roof: boards down the slope with battens, a row of shakes is overkill on a shed: tar-papered boards
        ya, yb = hf + 0.19, hb + 0.19
        va, vb = front - 0.5, back + 0.45
        u = -sw / 2 - 0.35
        while u < sw / 2 + 0.35:
            w = rng.u(0.17, 0.24)
            uc = u + w / 2
            with g.tinted(tuple(np.array(WEATHER) * (1 + 0.1 * rng.u(-1, 1)))):
                g.board('wood', P_(uc, ya, va), P_(uc, yb, vb), w - 0.01, 0.025, up=(0, 1, 0), uvo=(rng.u(0, 4), rng.u(0, 4)))
            u += w
        for u in np.arange(-sw / 2 - 0.25, sw / 2 + 0.3, 0.42):
            with g.tinted(tuple(np.array(WEATHER) * 0.85)):
                g.board('wood', P_(u, ya + 0.025, va), P_(u, yb + 0.025, vb), 0.05, 0.02, up=(0, 1, 0))
        rec.hull([*P_(-sw / 2 - 0.35, ya + 0.05, va), *P_(sw / 2 + 0.35, ya + 0.05, va), *P_(-sw / 2 - 0.35, yb + 0.05, vb), *P_(sw / 2 + 0.35, yb + 0.05, vb),
                  *P_(-sw / 2 - 0.35, ya - 0.05, va), *P_(sw / 2 + 0.35, ya - 0.05, va), *P_(-sw / 2 - 0.35, yb - 0.05, vb), *P_(sw / 2 + 0.35, yb - 0.05, vb)])
        # back and side walls: rough slabs, horizontal, gaps between (light through)
        for i in range(6):
            y = 0.12 + i * 0.27
            with g.tinted(tuple(np.array(WEATHER) * (1 + 0.08 * rng.u(-1, 1)))):
                g.board('wood', P_(-sw / 2 - 0.05, y, back + 0.08), P_(sw / 2 + 0.05, y, back + 0.08), 0.22, 0.03, up=(0, 0, 1) if False else (1, 0, 0), uvo=(rng.u(0, 4), 0))
            for su in (-1, 1):
                if y < hb + (hf - hb) * 0.1:
                    with g.tinted(tuple(np.array(WEATHER) * (1 + 0.08 * rng.u(-1, 1)))):
                        g.board('wood', P_(su * (sw / 2 + 0.08), y, back), P_(su * (sw / 2 + 0.08), y, front + 0.4), 0.22, 0.03, up=(0, 0, 1), uvo=(rng.u(0, 4), 0))
        rec.box(ox + back + 0.08, 0.9, oz, 0.04, 0.9, sw / 2)
        for su in (-1, 1):
            rec.box(ox + (back + front + 0.4) / 2, 0.9, oz + su * (sw / 2 + 0.08), (back - front - 0.4) / 2, 0.9, 0.04)
        # floor poles (keep the wood off the ground)
        for v in (back - 0.25, 0.0, front + 0.3):
            g.logAB('wood', P_(-sw / 2 + 0.1, 0.05, v), P_(sw / 2 - 0.1, 0.05, v), 0.05, seed=rng.i(1, 999), seg=8, colfn=lambda xl, n: np.array(WEATHER) * 0.8)
        # what's left of last winter: a short stack at the far (+z) end, bark and chips
        for layer in range(4):
            u = sw / 2 - 0.15
            while u > sw / 2 - 0.85 + layer * 0.1:
                r = rng.u(0.06, 0.08)
                I.split(g, rng, ox + 0.05, 0.13 + layer * 0.12, oz + u - r, 0.42, r * 1.5, ry=rng.u(-0.06, 0.06), roll=rng.u(0, TAU))
                u -= r * 2 + 0.01
        for i in range(14):
            with g.tinted((0.85, 0.8, 0.72)):
                g.boxat('bark', ox + rng.u(-0.7, 0.6), 0.012, oz + rng.u(-1.6, 1.6), rng.u(0.04, 0.12), 0.012, rng.u(0.03, 0.08), ry=rng.u(0, 3))
        # the stacking anchor: rows run along the shed (local x of the anchor = cabin +z), courses up
        rec.anchor('woodshed_stack', ox + 0.05, 0.15, oz - 0.35, math.pi / 2)
        rec.hit('woodshed', ox + 0.05, 0.85, oz - 0.2, 0.6, 0.8, 1.5, kind='container', label='Stack firewood', action='woodshed')
        rec.node = 'cabin_shell'


def block_yard(g, rec, nodes):
    """the chopping block (old site: cabin-local (12.86, 2.12)), rounds waiting, chips"""
    rng = Rng(501)
    bx, bz = 12.6, 2.2
    node = 'yard_block'
    nodes[node] = {'origin': [bx, 0.0, bz], 'snap': True}
    with g.into(node):
        rec.node = node
        # the block: a big spruce butt round, the top scarred and checked
        round_(g, rng, bx, -0.04, bz, 0.56, 0.31, seed=91)
        rec.box(bx, 0.26, bz, 0.3, 0.27, 0.3)
        rec.anchor('chopping_block', bx, 0.52, bz)
        rec.hit('block', bx, 0.27, bz, 0.33, 0.28, 0.33, kind='block', label='Chopping block', action='block')
        # wood chips patch
        V, Fc, UV = [], [], []
        n = 20
        for i in range(n + 1):
            for j in range(n + 1):
                x = (i / n - 0.5) * 3.4; z = (j / n - 0.5) * 3.4
                d = math.hypot(x, z) / 1.7
                y = 0.012 - 0.03 * max(0.0, d - 0.85)
                V.append((bx + x, y, bz + z)); UV.append((x / 2, z / 2))
        for i in range(n):
            for j in range(n):
                a = i * (n + 1) + j
                Fc.append((a, a + 1, a + n + 2, a + n + 1))
        with g.tinted((0.9, 0.85, 0.78)):
            g.add('chips', V, Fc, UV, smooth=True)
        # rounds waiting to be split, a few splits lying about
        for (x, z, h, r) in ((1.0, -0.4, 0.42, 0.22), (1.3, 0.25, 0.4, 0.18), (0.9, 0.95, 0.44, 0.24), (1.55, -0.95, 0.38, 0.2)):
            round_(g, rng, bx + x, -0.02, bz + z, h, r, seed=rng.i(1, 999))
            rec.box(bx + x, h / 2, bz + z, r, h / 2, r)
        with g.at(T(bx + 1.75, 0.2, bz + 0.85) @ Ry(0.4)):
            g.log('bark', 0.4, 0.2, seed=333, seg=14, ring=0.2, taper=0.0, lump=0.05, bow=0.0, capmat='endgrain', capuv=(0.5, 0.0, 1.0, 1.0),
                  colfn=lambda xl, n: np.array((0.9, 0.86, 0.8)))
        for i in range(7):
            a = rng.u(0, TAU); d = rng.u(0.45, 1.0)
            I.split(g, rng, bx + math.cos(a) * d, 0.06, bz + math.sin(a) * d, 0.38, 0.1, ry=rng.u(0, TAU), roll=rng.u(0, TAU))
        rec.node = 'cabin_shell'
    # the sawbuck with a log on it, between the block and the cabin
    sx, sz = 11.2, 3.6
    node = 'yard_sawbuck'
    nodes[node] = {'origin': [sx, 0.0, sz], 'snap': True}
    with g.into(node):
        rec.node = node
        for dz in (-0.35, 0.35):
            for s in (-1, 1):
                g.logAB('wood', (sx + s * 0.38, -0.05, sz + dz), (sx - s * 0.22, 1.0, sz + dz), 0.045, seed=rng.i(1, 999), seg=8,
                        colfn=lambda xl, n: np.array(WEATHER))
        g.logAB('wood', (sx, 0.38, sz - 0.42), (sx, 0.38, sz + 0.42), 0.035, seed=5, seg=8, colfn=lambda xl, n: np.array(WEATHER))
        with g.at(T(sx + 0.05, 0.77, sz - 1.05) @ Ry(-math.pi / 2 - 0.04)):
            g.log('bark', 2.1, 0.13, seed=2120, seg=12, ring=0.3, capmat='endgrain', capuv=(0.5, 0.0, 1.0, 1.0), colfn=lambda xl, n: np.array((0.9, 0.86, 0.8)))
        rec.box(sx, 0.45, sz, 0.45, 0.45, 0.5)
        rec.anchor('sawbuck', sx, 0.77, sz)
        P.place(node, 'handsaw_wood', sx + 0.4, 0.0, sz + 0.55, ry=0.6, rz=1.2, s=1.1)
        rec.node = 'cabin_shell'


def firepit(g, rec, nodes):
    rng = Rng(601)
    fx, fz = 3.6, 8.3
    node = 'firepit'
    nodes[node] = {'origin': [fx, 0.0, fz], 'snap': True}
    with g.into(node):
        rec.node = node
        P.place(node, 'stone_fire_pit', fx, -0.02, fz, ry=0.4, s=0.85)
        rec.anchor('firepit', fx, 0.05, fz)
        # log seats: half logs on short rounds
        for (a, ln) in ((0.6, 1.5), (2.3, 1.3), (4.0, 1.4)):
            d = 1.75
            cx, cz = fx + math.cos(a) * d, fz + math.sin(a) * d
            yaw = -a + math.pi / 2
            with g.at(T(cx, 0, cz) @ Ry(yaw)):
                for ox in (-ln / 2 + 0.2, ln / 2 - 0.2):
                    round_(g, rng, ox, -0.02, 0, 0.24, 0.15, seed=rng.i(1, 999))
                with g.at(T(-ln / 2, 0.3, 0)):
                    g.log('wood', ln, 0.17, seed=rng.i(1, 999), seg=14, ring=0.3, flat=('top', 0.02), capmat='endgrain', capuv=(0.5, 0.0, 1.0, 1.0),
                          colfn=lambda xl, n: np.array(WEATHER) if n[1] < 0.9 else np.array((0.95, 0.88, 0.76)))
            rec.box(cx, 0.24, cz, ln / 2, 0.24, 0.18, yaw)
            rec.hit(f'pit_seat_{a}', cx, 0.42, cz, ln / 2, 0.06, 0.16, yaw, kind='seat', label='Sit by the fire', action='sit_firepit')
        # charred ends and ash in the ring
        for k in range(4):
            a = k / 4 * TAU + 0.4
            with g.at(T(fx + math.cos(a) * 0.14, 0.07, fz + math.sin(a) * 0.14) @ Ry(-a) @ Rz(0.3)):
                g.log('wood', 0.42, 0.05, seed=610 + k, seg=8, colfn=lambda xl, n: np.array((0.08, 0.07, 0.06)))
        rec.node = 'cabin_shell'


def outhouse(g, rec, nodes):
    """board-and-batten privy with a shed roof and a moon in the door, behind the cabin to the right"""
    rng = Rng(701)
    ox, oz = 5.6, -9.2
    yaw = 0.5        # door faces roughly toward the cabin
    node = 'outhouse'
    nodes[node] = {'origin': [ox, 0.0, oz], 'snap': True}
    w, d, hf, hb = 1.2, 1.25, 2.25, 1.95
    M = T(ox, 0, oz) @ Ry(yaw)
    with g.into(node):
        rec.node = node
        rec.push(M)
        with g.at(M):
            # corner posts + skids
            for sx in (-1, 1):
                g.logAB('wood', (sx * w / 2, 0.02, -d / 2 - 0.1), (sx * w / 2, 0.02, d / 2 + 0.1), 0.06, seed=rng.i(1, 999), seg=8,
                        colfn=lambda xl, n: np.array(WEATHER) * 0.85)
            # walls: vertical boards with battens; front wall has the door opening
            def wall(z, out, h0, h1, door=False):
                xs = np.arange(-w / 2, w / 2 + 1e-6, 0.2)
                for i in range(len(xs) - 1):
                    xa, xb = xs[i], xs[i + 1]
                    xc = (xa + xb) / 2
                    if door and abs(xc) < 0.35:
                        continue
                    h = h0
                    with g.tinted(tuple(np.array(WEATHER) * (1 + 0.08 * rng.u(-1, 1)))):
                        g.boxat('wood', xc, 0.08 + h / 2, z, 0.2, h, 0.025, grain='y', bevel=0.003, uvo=(rng.u(0, 4), 0))
                    with g.tinted(tuple(np.array(WEATHER) * 0.9)):
                        g.boxat('wood', xb, 0.08 + h / 2, z + out * 0.02, 0.05, h, 0.018, grain='y')
            wall(d / 2, 1, hf - 0.1, hf, door=True)
            wall(-d / 2, -1, hb - 0.1, hb)
            for sx in (-1, 1):
                zs = np.arange(-d / 2, d / 2 + 1e-6, 0.2)
                for i in range(len(zs) - 1):
                    zc = (zs[i] + zs[i + 1]) / 2
                    h = hb + (hf - hb) * ((zc + d / 2) / d) - 0.1
                    with g.tinted(tuple(np.array(WEATHER) * (1 + 0.08 * rng.u(-1, 1)))):
                        g.boxat('wood', sx * w / 2, 0.08 + h / 2, zc, 0.025, h, 0.2, grain='y', bevel=0.003, uvo=(rng.u(0, 4), 0))
            # door frame header
            with g.tinted(WEATHER):
                g.boxat('wood', 0, 1.98, d / 2, 0.8, 0.1, 0.04, grain='x')
                g.boxat('wood', 0, hf - 0.05, d / 2, w, 0.12, 0.04, grain='x')
            # shed roof of boards with a drip edge
            a = (-w / 2 - 0.15, hf + 0.05, d / 2 + 0.25); b = (-w / 2 - 0.15, hb + 0.05, -d / 2 - 0.2)
            xx = -w / 2 - 0.15
            while xx < w / 2 + 0.15:
                ww = min(0.2, w / 2 + 0.15 - xx)
                with g.tinted(tuple(np.array(WEATHER) * 0.85 * (1 + 0.08 * rng.u(-1, 1)))):
                    g.board('wood', (xx + ww / 2, hf + 0.06, d / 2 + 0.25), (xx + ww / 2, hb + 0.06, -d / 2 - 0.22), ww - 0.008, 0.03, up=(0, 1, 0), uvo=(rng.u(0, 4), 0))
                xx += ww
            # inside: the seat box (seen when the door is open), a roll on a nail, the catalogue
            with g.tinted((0.85, 0.75, 0.6)):
                g.boxat('wood', 0, 0.3, -d / 2 + 0.3, w - 0.06, 0.44, 0.55, bevel=0.01)
            with g.tinted((0.1, 0.08, 0.07)):
                with g.at(T(0, 0.525, -d / 2 + 0.3)):
                    g.lathe('wood', [(0.0, 0.0), (0.13, 0.0), (0.13, 0.004)], seg=16)
            rec.box(0, 0.3, -d / 2 + 0.3, w / 2 - 0.03, 0.3, 0.28)
            # walls for the player (front split round the door opening)
            rec.box(0, hb / 2, -d / 2, w / 2 + 0.03, hb / 2, 0.04)
            for sx in (-1, 1):
                rec.box(sx * w / 2, hb / 2, 0, 0.04, hb / 2, d / 2)
                rec.box(sx * (0.35 + (w / 2 - 0.35) / 2), hf / 2, d / 2, (w / 2 - 0.35) / 2 + 0.02, hf / 2, 0.04)
            rec.hull([-w / 2 - 0.15, hf + 0.1, d / 2 + 0.25, w / 2 + 0.15, hf + 0.1, d / 2 + 0.25, -w / 2 - 0.15, hb + 0.1, -d / 2 - 0.2, w / 2 + 0.15, hb + 0.1, -d / 2 - 0.2,
                      -w / 2 - 0.15, hf, d / 2 + 0.25, w / 2 + 0.15, hf, d / 2 + 0.25, -w / 2 - 0.15, hb, -d / 2 - 0.2, w / 2 + 0.15, hb, -d / 2 - 0.2])
        rec.anchor('outhouse_door', 0, 0.0, d / 2 + 0.7, 0.0)
        rec.pop()
    # the door (own node, hinge on the left, swings out)
    dw, dh = 0.68, 1.86
    hl = np.array((-0.34, 0.1, d / 2 + 0.03))
    hw = M[:3, :3] @ hl + M[:3, 3]
    with g.into('outhouse_door'):
        with g.at(M @ T(*hl)):
            for i in range(4):
                with g.tinted(tuple(np.array(WEATHER) * (1 + 0.07 * rng.u(-1, 1)))):
                    g.boxat('wood', dw / 8 * (2 * i + 1), dh / 2, 0.012, dw / 4 - 0.006, dh, 0.025, grain='y', bevel=0.003, uvo=(rng.u(0, 4), 0))
            with g.tinted(tuple(np.array(WEATHER) * 0.9)):
                for y in (0.3, dh - 0.3):
                    g.boxat('wood', dw / 2, y, -0.012, dw - 0.06, 0.12, 0.022, grain='x')
            # the moon: a dark crescent inlay (cut-outs would show through to the dark inside anyway)
            with g.tinted((0.03, 0.03, 0.03)):
                pts = []
                for a in np.linspace(-1.2, 1.2, 9):
                    pts.append((dw / 2 + 0.07 * math.sin(a) - 0.02, dh - 0.32 + 0.07 * math.cos(a), 0.026))
                for a in np.linspace(1.0, -1.0, 7):
                    pts.append((dw / 2 + 0.045 * math.sin(a) + 0.01, dh - 0.32 + 0.055 * math.cos(a), 0.026))
                g.poly('wood', pts[::-1], [(p[0], p[1]) for p in pts[::-1]])
            with g.tinted(I.IRON):
                g.tube('metal', [(dw - 0.08, 1.0, 0.026), (dw - 0.08, 1.02, 0.06), (dw - 0.08, 1.15, 0.06), (dw - 0.08, 1.17, 0.026)], 0.007, seg=5)
    nodes['outhouse_door'] = {'origin': [float(v) for v in hw], 'snap': False, 'w': dw, 'h': dh, 't': 0.025, 'yaw': yaw, 'out': True, 'parent_snap': 'outhouse'}


def extras(g, rec, nodes):
    rng = Rng(801)
    # rain barrel at the back right corner under the eave
    P.place('cabin_shell', 'Barrel_01', W / 2 + 0.75, 0.0, -D / 2 - 0.35, ry=0.4, s=1.0)
    rec.box(W / 2 + 0.75, 0.45, -D / 2 - 0.35, 0.3, 0.45, 0.3)
    P.place('cabin_shell', 'watering_can_metal_01', W / 2 + 1.15, 0.0, -D / 2 - 0.1, ry=2.0, s=0.9)
    # mossy boulders at the clearing's edge, an old stump and a dead trunk
    P.place('cabin_shell', 'rock_moss_set_01', -8.5, -0.15, -7.5, ry=0.8, s=0.55)
    P.place('cabin_shell', 'tree_stump_01', 9.5, -0.08, -4.5, ry=1.3, s=0.8)
    P.place('cabin_shell', 'dead_tree_trunk', 7.0, 0.0, 6.0, ry=0.3, s=1.0)
    rec.box(7.0, 0.13, 6.0, 1.5, 0.13, 0.15, 0.3)
    # the ladder leaning on the back wall, the jerry can, a crate
    P.place('cabin_shell', 'wooden_ladder', -1.0, 0.0, -D / 2 - R - 0.45, ry=math.pi, rx=-0.28, s=1.6)
    P.place('cabin_shell', 'metal_jerrycan', W / 2 + 0.55, 0.0, 1.8, ry=1.2, s=0.95)
    P.place('cabin_shell', 'wooden_crate_01', -W / 2 - 0.75, 0.0, -1.6, ry=1.5, s=0.9)
    rec.box(-W / 2 - 0.75, 0.16, -1.6, 0.2, 0.16, 0.42, 1.5)
    # jeep park at the end of the cabin road
    jx, jz = to_local(-11.5, -6.5)
    rec.anchor('jeep_park', jx, 0.0, jz, -ROT - 1.1)
    nodes['__jeep'] = {'origin': [jx, 0.0, jz], 'snap': True}


def canoe(g, rec, cx, cz, yaw):
    """a 16 ft canvas canoe lying upside down on two sawhorses: a lofted hull, dark green paint, cedar gunwales"""
    L, B, Dp = 4.9, 0.86, 0.33
    node = 'canoe'
    with g.into(node):
        with g.at(T(cx, 0.0, cz) @ Ry(yaw)):
            for x in (-1.2, 1.2):
                for s in (-1, 1):
                    g.logAB('wood', (x - 0.25 * s, 0.0, -0.3), (x + 0.12 * s, 0.75, -0.3), 0.035, seed=int(x * 10 + s), seg=8, colfn=lambda xl, n: np.array(WEATHER))
                    g.logAB('wood', (x - 0.25 * s, 0.0, 0.3), (x + 0.12 * s, 0.75, 0.3), 0.035, seed=int(x * 10 - s), seg=8, colfn=lambda xl, n: np.array(WEATHER))
                g.logAB('wood', (x, 0.72, -0.45), (x, 0.72, 0.45), 0.04, seed=int(x * 7), seg=8, colfn=lambda xl, n: np.array(WEATHER))
            # hull: stations along x, each a U profile (upside down: keel up)
            ns, nr = 24, 14
            V, UV, Fc = [], [], []
            for i in range(ns + 1):
                t = i / ns
                x = (t - 0.5) * L
                bw = B / 2 * math.sin(math.pi * t) ** 0.7
                dp = Dp * (0.7 + 0.3 * math.sin(math.pi * t) ** 0.5) + 0.08 * (abs(t - 0.5) * 2) ** 3
                for j in range(nr + 1):
                    a = j / nr * math.pi
                    yy = 0.76 + dp * math.sin(a) ** 0.85
                    zz = -math.cos(a) * bw
                    V.append((x, yy, zz)); UV.append((x / 1.0, a * 0.4))
            for i in range(ns):
                for j in range(nr):
                    q = i * (nr + 1) + j
                    Fc.append((q, q + nr + 1, q + nr + 2, q + 1))
            with g.tinted((0.16, 0.3, 0.2)):
                with g.rect(CL['canvas'], 0.02):
                    g.add('cloth', V, Fc, UV, smooth=True)
                    # inside (seen from below): reversed faces, cedar strips colour
            with g.tinted((0.95, 0.72, 0.48)):
                g.add('wood', [(v[0], v[1] - 0.006, v[2] * 0.985) for v in V], [f[::-1] for f in Fc], UV, smooth=True)
            # gunwales
            for s in (-1, 1):
                pts = []
                for i in range(ns + 1):
                    t = i / ns
                    pts.append(((t - 0.5) * L, 0.765, s * B / 2 * math.sin(math.pi * t) ** 0.7))
                with g.tinted((0.85, 0.6, 0.38)):
                    g.tube('wood', pts, 0.018, seg=6)
    rec.box(cx, 0.55, cz, 2.5, 0.55, 0.5, yaw)


def build(g, rec):
    nodes = {}
    porch_dressing(g, rec)
    woodshed(g, rec, nodes)
    block_yard(g, rec, nodes)
    firepit(g, rec, nodes)
    outhouse(g, rec, nodes)
    extras(g, rec, nodes)
    return nodes
