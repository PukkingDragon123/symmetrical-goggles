"""Cabin plan (metres, cabin-local game space: +Z = the front/door wall, origin = centre of the footprint at grade).
Keep in sync with src/places/cabinplan.ts (CABIN): the game reads W, D, R, FLOOR from there (stash crate placement).
"""
W = 5.4          # side-wall log centrelines at x = +-W/2
D = 6.6          # front/back-wall log centrelines at z = +-D/2
R = 0.17         # mean log radius
S = 0.29         # course spacing (per wall)
OH = 0.45        # log ends overhang the corner centrelines
FLOOR = 0.56     # top of the floorboards above grade
Y0 = 0.36        # first side-wall course centre (the sills)
NC = 10          # side-wall courses (the top one is the plate)
K = 0.75         # roof slope (rise / run): 9 in 12
PORCH = 2.2      # porch depth in front of the front wall centreline
EAVE = Y0 + (NC - 1) * S + R          # top of the side plates (3.14)
XE = W / 2 + 0.62                     # eave edge (horizontal distance from the ridge line)
ZB = -D / 2 - 0.62                    # back of the roof
ZP = D / 2 + PORCH                    # porch front (post line)
ZF = ZP + 0.4                         # front of the roof (over the porch steps)
BOARD = 0.026                         # roof boards


def deckY(x):
    """underside of the roof boards"""
    return EAVE + K * (W / 2 - abs(x))


RIDGE = deckY(0)


def ySide(k):
    return Y0 + k * S


def yEnd(k):
    return Y0 + S / 2 + k * S


IN = dict(x0=-W / 2 + R, x1=W / 2 - R, z0=-D / 2 + R, z1=D / 2 - R)

# openings. wall, centre along the wall (x for front/back, z for the side walls), width, cut courses k0..k1
OPENINGS = [
    dict(name='door', wall='front', c=-1.05, w=0.94, k0=0, k1=7, kind='door'),
    dict(name='win_front', wall='front', c=1.3, w=1.0, k0=4, k1=6, kind='window', panes=(3, 2)),
    dict(name='win_left', wall='left', c=-0.3, w=1.0, k0=4, k1=6, kind='window', panes=(3, 2)),
    dict(name='win_right', wall='right', c=1.55, w=0.86, k0=4, k1=6, kind='window', panes=(2, 2)),
]


def opening_y(o):
    if o['wall'] in ('front', 'back'):
        yc = yEnd
    else:
        yc = ySide
    y0 = FLOOR if o['kind'] == 'door' else yc(o['k0']) - S / 2
    return y0, yc(o['k1']) + S / 2


# the stove (barrel stove kit) and its cooking station footprint (see src/game/cooking/cookware.ts)
STOVE = dict(x=1.74, z=-2.35, R=0.29, L=0.86, AXIS_Y=0.56, HEARTH=0.1)
HEARTH = dict(x0=1.1, x1=W / 2 - R, z0=-D / 2 + R, z1=-1.55)
