# Drawn illustration elements for the labels (vector shapes with engraved hatching): maple leaves, wheat and oat
# ears, spruces, sugar shacks, windmills, beans, peppercorns, canola, flames, bolts, snowflakes, macaroni, potatoes.
# All coordinates in mm on a pk.Canvas.
import math
from PIL import Image, ImageDraw
from pk import mix, hexc


def maple_leaf_pts(cx, cy, s, rot=0.0):
    """a Canadian maple leaf (11 points, stem down), s = height"""
    P = [(0, -0.5), (0.06, -0.34), (0.16, -0.39), (0.12, -0.12), (0.3, -0.27), (0.27, -0.2), (0.42, -0.17), (0.37, -0.06),
         (0.47, -0.02), (0.22, 0.14), (0.25, 0.22), (0.02, 0.19), (0.02, 0.44), (-0.02, 0.44), (-0.02, 0.19), (-0.25, 0.22),
         (-0.22, 0.14), (-0.47, -0.02), (-0.37, -0.06), (-0.42, -0.17), (-0.27, -0.2), (-0.3, -0.27), (-0.12, -0.12),
         (-0.16, -0.39), (-0.06, -0.34)]
    ca, sa = math.cos(rot), math.sin(rot)
    return [(cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s) for x, y in P]


def maple_leaf(c, cx, cy, s, fill, rot=0.0, ink='ink', vein=None):
    c.poly(maple_leaf_pts(cx, cy, s, rot), fill=fill, ink=ink)
    if vein:
        for a in (-0.6, 0.0, 0.6):
            x1 = cx + math.sin(a + rot) * s * 0.3
            y1 = cy - math.cos(a + rot) * s * 0.3
            c.line([(cx, cy + s * 0.15), (x1, y1)], vein, s * 0.012, ink=ink)


def hatch(c, pts, color, angle=45, spacing=0.6, width=0.15, ink='ink'):
    """engraved hatching clipped to a polygon (mm)"""
    m = Image.new('L', (c.W, c.H), 0)
    ImageDraw.Draw(m).polygon([(x * c.s, y * c.s) for x, y in pts], fill=255)
    L = Image.new('L', (c.W, c.H), 0)
    d = ImageDraw.Draw(L)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    a = math.radians(angle)
    diag = math.hypot(x1 - x0, y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    n = int(diag / spacing) + 2
    for i in range(-n, n + 1):
        o = i * spacing
        px, py = cx + math.cos(a + math.pi / 2) * o, cy + math.sin(a + math.pi / 2) * o
        d.line([((px - math.cos(a) * diag) * c.s, (py - math.sin(a) * diag) * c.s), ((px + math.cos(a) * diag) * c.s, (py + math.sin(a) * diag) * c.s)],
               fill=255, width=max(1, int(c.p(width))))
    from PIL import ImageChops
    L = ImageChops.multiply(L, m)
    c.col.paste(Image.new('RGB', L.size, hexc(color)), (0, 0), L)
    r, mt = c._inkmat(ink)
    c.rough.paste(int(r * 255), (0, 0), L)
    c.metal.paste(int(mt * 255), (0, 0), L)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=28):
    ca, sa = math.cos(rot), math.sin(rot)
    return [(cx + (math.cos(t) * rx) * ca - (math.sin(t) * ry) * sa, cy + (math.cos(t) * rx) * sa + (math.sin(t) * ry) * ca)
            for t in [2 * math.pi * i / n for i in range(n)]]


def wheat_ear(c, x, y, length, angle, color, shade=None, awns=True, ink='ink'):
    """an ear of wheat from its stem base (x,y) along angle (radians, 0 = up)"""
    shade = shade or mix(color, '#000000', 0.35)
    ux, uy = math.sin(angle), -math.cos(angle)
    px, py = -uy, ux
    stem = length * 0.45
    c.line([(x, y), (x + ux * stem, y + uy * stem)], color, length * 0.025, ink=ink)
    n = 9
    for i in range(n):
        t = stem + (length - stem) * (i / n) * 0.92
        g = length * 0.065 * (1 - i / n * 0.35)
        for side in (-1, 1):
            gx = x + ux * t + px * side * g * 0.7
            gy = y + uy * t + py * side * g * 0.7
            rot = angle + side * 0.45 - math.pi / 2
            pts = ellipse_pts(gx, gy, g * 1.1, g * 0.62, rot)
            c.poly(pts, fill=color, ink=ink)
            hatch(c, pts[len(pts) // 2:] + [pts[0]], shade, angle=math.degrees(angle) + 30, spacing=g * 0.32, width=g * 0.08, ink=ink)
            if awns:
                ax = gx + (math.sin(angle + side * 0.25)) * length * 0.32
                ay = gy - (math.cos(angle + side * 0.25)) * length * 0.32
                c.line([(gx, gy), (ax, ay)], color, length * 0.008, ink=ink)
    tx, ty = x + ux * length, y + uy * length
    c.poly(ellipse_pts(tx - ux * length * 0.03, ty - uy * length * 0.03, length * 0.045, length * 0.03, angle - math.pi / 2), fill=color, ink=ink)


def oat_sprig(c, x, y, length, angle, color, ink='ink'):
    """a nodding oat panicle"""
    ux, uy = math.sin(angle), -math.cos(angle)
    pts = [(x + ux * length * t + math.sin(t * 3) * length * 0.04 * -uy, y + uy * length * t + math.sin(t * 3) * length * 0.04 * ux) for t in [i / 12 for i in range(13)]]
    c.line(pts, color, length * 0.018, ink=ink)
    for i in range(3, 12):
        bx, by = pts[i]
        for side in (-1, 1):
            a = angle + side * (0.9 - i * 0.03)
            l = length * (0.16 - i * 0.006)
            ex, ey = bx + math.sin(a) * l, by - math.cos(a) * l + l * 0.35
            c.line([(bx, by), (ex, ey)], color, length * 0.008, ink=ink)
            c.poly(ellipse_pts(ex, ey + l * 0.12, l * 0.11, l * 0.26, a * 0.2), fill=color, ink=ink)


def spruce(c, x, y, h, color, ink='ink', snow=None):
    """a black spruce silhouette standing on (x, y)"""
    tiers = 9
    c.rect(x - h * 0.02, y - h * 0.12, h * 0.04, h * 0.12, fill=color, ink=ink)
    for i in range(tiers):
        t = i / tiers
        yy = y - h * 0.1 - t * h * 0.88
        w = h * 0.3 * (1 - t) ** 0.9 + h * 0.02
        pts = [(x - w, yy), (x, yy - h * 0.2), (x + w, yy), (x + w * 0.4, yy - h * 0.03), (x, yy - h * 0.02), (x - w * 0.4, yy - h * 0.03)]
        c.poly(pts, fill=color, ink=ink)
        if snow:
            c.poly([(x - w * 0.8, yy - h * 0.04), (x, yy - h * 0.17), (x + w * 0.5, yy - h * 0.07), (x, yy - h * 0.1)], fill=snow, ink=ink)
    c.line([(x, y - h * 0.98), (x, y - h * 1.05)], color, h * 0.012, ink=ink)


def sugar_shack(c, x, y, w, wall='#6b3a22', roof='#3a2a22', snow='#f4f1ea', smoke=True, ink='ink'):
    """a cabane à sucre on the ground line y, x = left: board walls, a steep roof with the steam cupola"""
    h = w * 0.45
    c.rect(x, y - h, w, h, fill=wall, ink=ink)
    for i in range(1, 9):
        c.rect(x + w * i / 9, y - h, w * 0.006, h, fill=mix(wall, '#000', 0.35), ink=ink)
    c.rect(x + w * 0.42, y - h * 0.62, w * 0.16, h * 0.62, fill=mix(wall, '#000', 0.55), ink=ink)
    c.rect(x + w * 0.12, y - h * 0.7, w * 0.14, h * 0.24, fill='#e9b44c', ink=ink)
    c.rect(x + w * 0.74, y - h * 0.7, w * 0.14, h * 0.24, fill='#e9b44c', ink=ink)
    c.poly([(x - w * 0.08, y - h), (x + w * 0.5, y - h - w * 0.36), (x + w * 1.08, y - h)], fill=roof, ink=ink)
    c.poly([(x - w * 0.08, y - h), (x + w * 0.5, y - h - w * 0.36), (x + w * 1.08, y - h), (x + w * 0.5, y - h - w * 0.3)], fill=snow, ink=ink)
    cx = x + w * 0.5
    c.rect(cx - w * 0.12, y - h - w * 0.5, w * 0.24, w * 0.16, fill=wall, ink=ink)
    c.poly([(cx - w * 0.16, y - h - w * 0.5), (cx, y - h - w * 0.6), (cx + w * 0.16, y - h - w * 0.5)], fill=snow, ink=ink)
    if smoke:
        for i in range(5):
            c.ellipse(cx + i * w * 0.05 - w * 0.02, y - h - w * (0.68 + i * 0.12), w * (0.07 + i * 0.03), w * (0.05 + i * 0.02), fill=mix(snow, '#c8c8c8', 0.3 + i * 0.1), ink=ink)


def sap_bucket_tree(c, x, y, h, bark='#4a3a2e', bucket='#b9bcbe', ink='ink'):
    """a bare sugar maple with a sap bucket on the trunk"""
    import random
    rng = random.Random(int(x * 13 + h))
    c.poly([(x - h * 0.035, y), (x - h * 0.012, y - h), (x + h * 0.012, y - h), (x + h * 0.035, y)], fill=bark, ink=ink)
    hatch(c, [(x, y), (x, y - h), (x + h * 0.012, y - h), (x + h * 0.035, y)], mix(bark, '#000', 0.5), angle=88, spacing=h * 0.012, width=h * 0.004, ink=ink)

    def branch(bx, by, a, l, wdt, depth):
        ex, ey = bx + math.sin(a) * l, by - math.cos(a) * l
        c.line([(bx, by), (ex, ey)], bark, wdt, ink=ink)
        if depth > 0:
            for d in (-1, 1):
                branch(ex, ey, a + d * (0.35 + rng.random() * 0.3), l * 0.62, wdt * 0.6, depth - 1)
    for k, t in enumerate((0.45, 0.6, 0.72, 0.84)):
        sd = -1 if k % 2 else 1
        branch(x, y - h * t, sd * (0.6 + rng.random() * 0.3), h * (0.28 - t * 0.12), h * 0.014, 2)
    branch(x, y - h, 0.0, h * 0.12, h * 0.01, 2)
    c.poly([(x - h * 0.05, y - h * 0.3), (x + h * 0.05, y - h * 0.3), (x + h * 0.042, y - h * 0.2), (x - h * 0.042, y - h * 0.2)], fill=bucket, ink=ink)
    c.poly([(x - h * 0.055, y - h * 0.32), (x + h * 0.055, y - h * 0.32), (x + h * 0.05, y - h * 0.3), (x - h * 0.05, y - h * 0.3)], fill=mix(bucket, '#000', 0.3), ink=ink)
    c.line([(x - h * 0.03, y - h * 0.3), (x, y - h * 0.36), (x + h * 0.03, y - h * 0.3)], mix(bucket, '#000', 0.4), h * 0.004, ink=ink)


def windmill(c, x, y, h, color, sails=None, ink='ink'):
    """a tower windmill standing on y"""
    sails = sails or color
    c.poly([(x - h * 0.16, y), (x - h * 0.1, y - h * 0.62), (x + h * 0.1, y - h * 0.62), (x + h * 0.16, y)], fill=color, ink=ink)
    c.poly([(x - h * 0.13, y - h * 0.62), (x, y - h * 0.74), (x + h * 0.13, y - h * 0.62)], fill=color, ink=ink)
    c.rect(x - h * 0.04, y - h * 0.2, h * 0.08, h * 0.2, fill=mix(color, '#fff', 0.6), ink=ink)
    hx, hy = x, y - h * 0.66
    for k in range(4):
        a = math.radians(25 + k * 90)
        ex, ey = hx + math.cos(a) * h * 0.5, hy + math.sin(a) * h * 0.5
        c.line([(hx, hy), (ex, ey)], sails, h * 0.02, ink=ink)
        px, py = -math.sin(a), math.cos(a)
        pts = [(hx + math.cos(a) * h * 0.12 + px * h * 0.0, hy + math.sin(a) * h * 0.12 + py * h * 0.0), (ex, ey),
               (ex + px * h * 0.09, ey + py * h * 0.09), (hx + math.cos(a) * h * 0.12 + px * h * 0.09, hy + math.sin(a) * h * 0.12 + py * h * 0.09)]
        c.poly(pts, outline=sails, width=h * 0.01, ink=ink)
        for t in (0.35, 0.55, 0.75, 0.95):
            qx, qy = hx + math.cos(a) * h * 0.5 * t, hy + math.sin(a) * h * 0.5 * t
            c.line([(qx, qy), (qx + px * h * 0.09, qy + py * h * 0.09)], sails, h * 0.006, ink=ink)
    c.ellipse(hx, hy, h * 0.03, h * 0.03, fill=sails, ink=ink)


def bean(c, cx, cy, s, rot, fill, shade, ink='ink'):
    pts = []
    for i in range(30):
        t = 2 * math.pi * i / 30
        x = math.cos(t) * s
        y = math.sin(t) * s * 0.6 * (1 - 0.18 * math.cos(t * 1) ** 2) - (0.12 * s if math.sin(t) > 0 and abs(math.cos(t)) < 0.4 else 0)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    c.poly(pts, fill=fill, ink=ink)
    hatch(c, pts[15:], shade, angle=math.degrees(rot) + 60, spacing=s * 0.22, width=s * 0.06, ink=ink)
    c.ellipse(cx - s * 0.3 * math.cos(rot), cy - s * 0.3 * math.sin(rot) - s * 0.15, s * 0.18, s * 0.08, fill=mix(fill, '#ffffff', 0.45), ink=ink)


def coffee_bean(c, cx, cy, s, rot, fill='#4a2a18', ink='ink'):
    pts = ellipse_pts(cx, cy, s, s * 0.7, rot)
    c.poly(pts, fill=fill, ink=ink)
    a = rot
    c.line([(cx - math.cos(a) * s * 0.85, cy - math.sin(a) * s * 0.85), (cx + math.sin(a) * s * 0.1, cy - math.cos(a) * s * 0.1),
            (cx + math.cos(a) * s * 0.85, cy + math.sin(a) * s * 0.85)], mix(fill, '#000', 0.6), s * 0.12, ink=ink)
    c.ellipse(cx - math.sin(a) * s * 0.3, cy + math.cos(a) * s * 0.3 - s * 0.1, s * 0.25, s * 0.1, fill=mix(fill, '#fff', 0.25), ink=ink)


def peppercorn(c, cx, cy, r, ink='ink'):
    c.ellipse(cx, cy, r, r, fill='#2a2420', ink=ink)
    for i in range(5):
        a = i * 1.3
        c.ellipse(cx + math.cos(a) * r * 0.45, cy + math.sin(a) * r * 0.45, r * 0.28, r * 0.2, fill='#3d352e', ink=ink)
    c.ellipse(cx - r * 0.35, cy - r * 0.35, r * 0.22, r * 0.16, fill='#6a5e54', ink=ink)


def canola_flower(c, cx, cy, r, petal='#f2c71c', ink='ink'):
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        c.poly(ellipse_pts(cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55, r * 0.55, r * 0.38, a), fill=petal, ink=ink)
        hatch(c, ellipse_pts(cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55, r * 0.55, r * 0.38, a), mix(petal, '#a06a00', 0.6), angle=math.degrees(a), spacing=r * 0.18, width=r * 0.04, ink=ink)
    c.ellipse(cx, cy, r * 0.2, r * 0.2, fill='#8a6a12', ink=ink)


def flame(c, cx, by, h, outer='#e0582a', inner='#f6c443', ink='ink'):
    def fl(s, col):
        pts = []
        for i in range(31):
            t = i / 30
            ang = t * math.pi * 2
            x = math.sin(ang) * h * 0.28 * s * (1 - (1 - math.cos(ang)) * 0)
            y = -h * s * (0.5 - 0.5 * math.cos(ang)) * (1.0 if math.sin(ang) * 0 == 0 else 1)
            pts.append((x, y))
        P = []
        for i in range(41):
            t = i / 40
            yy = -t * h * s
            w = h * 0.3 * s * math.sin(math.pi * min(1, t * 1.15) ** 0.8) * (1 - t * 0.25)
            P.append((cx + w + math.sin(t * 9) * h * 0.02 * s, by + yy))
        for i in range(40, -1, -1):
            t = i / 40
            yy = -t * h * s
            w = h * 0.3 * s * math.sin(math.pi * min(1, t * 1.15) ** 0.8) * (1 - t * 0.25)
            P.append((cx - w + math.sin(t * 7 + 1) * h * 0.02 * s, by + yy))
        c.poly(P, fill=col, ink=ink)
    fl(1.0, outer)
    fl(0.62, inner)


def bolt(c, cx, cy, h, fill, ink='ink'):
    P = [(0.12, -0.5), (-0.22, 0.05), (-0.02, 0.05), (-0.14, 0.5), (0.24, -0.08), (0.03, -0.08), (0.18, -0.5)]
    c.poly([(cx + x * h, cy + y * h) for x, y in P], fill=fill, ink=ink)


def snowflake(c, cx, cy, r, color, width=None, ink='ink'):
    w = width or r * 0.08
    for k in range(6):
        a = k * math.pi / 3
        ex, ey = cx + math.cos(a) * r, cy + math.sin(a) * r
        c.line([(cx, cy), (ex, ey)], color, w, ink=ink)
        for t in (0.45, 0.72):
            bx, by = cx + math.cos(a) * r * t, cy + math.sin(a) * r * t
            for s in (-1, 1):
                b = a + s * 0.7
                c.line([(bx, by), (bx + math.cos(b) * r * 0.25, by + math.sin(b) * r * 0.25)], color, w * 0.8, ink=ink)


def macaroni(c, cx, cy, s, rot, fill='#f0c45a', ink='ink'):
    """an elbow: a bent tube seen from the side, ridged, with its open end"""
    outer, inner = [], []
    for i in range(21):
        t = i / 20 * math.pi * 0.85
        outer.append((cx + math.cos(t + rot) * s, cy + math.sin(t + rot) * s))
        inner.append((cx + math.cos(t + rot) * s * 0.42, cy + math.sin(t + rot) * s * 0.42))
    shade = mix(fill, '#8a5a10', 0.55)
    c.poly(outer + inner[::-1], fill=fill, outline=shade, width=s * 0.07, ink=ink)
    for i in range(2, 19, 3):
        c.line([outer[i], inner[i]], mix(fill, '#a87018', 0.4), s * 0.05, ink=ink)
    ex, ey = (outer[0][0] + inner[0][0]) / 2, (outer[0][1] + inner[0][1]) / 2
    c.poly(ellipse_pts(ex, ey, s * 0.29, s * 0.14, rot), fill=shade, ink=ink)
    c.poly(ellipse_pts(ex, ey, s * 0.18, s * 0.08, rot), fill=mix(shade, '#000', 0.3), ink=ink)


def potato(c, cx, cy, s, rot, fill='#c8a06a', ink='ink'):
    pts = []
    for i in range(36):
        t = 2 * math.pi * i / 36
        r = 1 + 0.07 * math.sin(t * 3 + rot * 5) + 0.05 * math.sin(t * 5 + 1)
        x, y = math.cos(t) * s * r, math.sin(t) * s * 0.68 * r
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    c.poly(pts, fill=fill, ink=ink)
    hatch(c, pts[18:], mix(fill, '#3a2a10', 0.55), angle=math.degrees(rot) + 50, spacing=s * 0.14, width=s * 0.035, ink=ink)
    for k in range(4):
        a = k * 1.7 + rot
        c.ellipse(cx + math.cos(a) * s * 0.5, cy + math.sin(a) * s * 0.3, s * 0.05, s * 0.035, fill=mix(fill, '#3a2a10', 0.6), ink=ink)


def berry(c, cx, cy, r, ink='ink'):
    c.ellipse(cx, cy, r, r, fill='#2e3a6e', ink=ink)
    c.ellipse(cx - r * 0.3, cy - r * 0.35, r * 0.45, r * 0.3, fill='#5a6aa8', ink=ink)
    c.poly([(cx - r * 0.25, cy - r * 0.95), (cx, cy - r * 0.7), (cx + r * 0.25, cy - r * 0.95), (cx, cy - r * 1.1)], fill='#1c2240', ink=ink)


def crossed_axes(c, cx, cy, s, head='#2b2b2b', handle='#8a5a2e', ink='ink'):
    for side in (-1, 1):
        a = side * 0.75
        ux, uy = math.sin(a), -math.cos(a)
        x0, y0 = cx - ux * s * 0.5, cy - uy * s * 0.5
        x1, y1 = cx + ux * s * 0.55, cy + uy * s * 0.55
        c.line([(x0, y0), (x1, y1)], handle, s * 0.06, ink=ink)
        px, py = -uy * side, ux * side
        hx, hy = x1 - ux * s * 0.05, y1 - uy * s * 0.05
        c.poly([(hx - px * s * 0.05, hy - py * s * 0.05), (hx + px * s * 0.28 + ux * s * 0.1, hy + py * s * 0.28 + uy * s * 0.1),
                (hx + px * s * 0.32 - ux * s * 0.14, hy + py * s * 0.32 - uy * s * 0.14), (hx - px * s * 0.05 - ux * s * 0.1, hy - py * s * 0.05 - uy * s * 0.1)], fill=head, ink=ink)


def stump(c, cx, by, w, color='#5a3a22', top='#c99a5a', ink='ink'):
    h = w * 0.75
    c.poly([(cx - w * 0.62, by), (cx - w * 0.45, by - h * 0.25), (cx - w * 0.42, by - h), (cx + w * 0.42, by - h), (cx + w * 0.45, by - h * 0.25), (cx + w * 0.66, by)], fill=color, ink=ink)
    c.ellipse(cx, by - h, w * 0.42, w * 0.12, fill=top, ink=ink)
    for k in range(1, 4):
        c.ellipse(cx, by - h, w * 0.42 * k / 4, w * 0.12 * k / 4, outline=mix(top, '#5a3a1a', 0.6), width=w * 0.012, ink=ink)
    hatch(c, [(cx + w * 0.1, by - h), (cx + w * 0.42, by - h), (cx + w * 0.45, by - h * 0.25), (cx + w * 0.66, by), (cx + w * 0.1, by)], mix(color, '#000', 0.5), angle=80, spacing=w * 0.04, width=w * 0.01, ink=ink)


def egg(c, cx, cy, s, fill='#f3e6cf', ink='ink'):
    pts = []
    for i in range(30):
        t = 2 * math.pi * i / 30
        y = -math.cos(t) * s
        x = math.sin(t) * s * 0.72 * (1 - 0.18 * (-math.cos(t)))
        pts.append((cx + x, cy + y))
    c.poly(pts, fill=fill, ink=ink)
    hatch(c, pts[15:], mix(fill, '#8a6a40', 0.45), angle=70, spacing=s * 0.16, width=s * 0.03, ink=ink)


def mountains(c, x, y, w, h, color, ink='ink'):
    pts = [(x, y)]
    import random
    rng = random.Random(int(w * 10))
    n = 7
    for i in range(n + 1):
        t = i / n
        pts.append((x + w * t, y - h * (0.35 + 0.65 * abs(math.sin(t * 3.1 + 0.4))) * (0.7 + rng.random() * 0.3)))
    pts.append((x + w, y))
    c.poly(pts, fill=color, ink=ink)


def bean_crock(c, cx, by, w, belly='#e9dcc0', glaze='#5a2e16', ink='ink'):
    """a two-tone stoneware bean pot standing on y = by, w wide"""
    ry = w * 0.36
    cy = by - ry
    body = ellipse_pts(cx, cy, w * 0.5, ry, 0, 48)
    c.poly(body, fill=belly, ink=ink)
    upper = [p for p in body if p[1] <= cy + ry * 0.05]
    upper.sort(key=lambda p: p[0])
    c.poly(upper, fill=glaze, ink=ink)
    hatch(c, [p for p in body if p[0] > cx + w * 0.1], mix(belly, '#5a4a30', 0.5), angle=80, spacing=w * 0.035, width=w * 0.008, ink=ink)
    c.poly(ellipse_pts(cx, cy - ry * 0.82, w * 0.3, w * 0.07), fill=mix(glaze, '#000', 0.35), ink=ink)
    c.poly(ellipse_pts(cx, cy - ry * 0.95, w * 0.26, w * 0.065), fill=glaze, ink=ink)
    c.poly(ellipse_pts(cx, cy - ry * 1.12, w * 0.07, w * 0.045), fill=mix(glaze, '#fff', 0.12), ink=ink)
    for sd in (-1, 1):
        c.poly(ellipse_pts(cx + sd * w * 0.5, cy - ry * 0.25, w * 0.08, w * 0.045, sd * 0.4), fill=glaze, ink=ink)
    c.ellipse(cx - w * 0.2, cy - ry * 0.45, w * 0.06, w * 0.028, fill=mix(glaze, '#fff', 0.4), ink=ink)
    c.ellipse(cx - w * 0.22, cy + ry * 0.35, w * 0.05, w * 0.03, fill='#fbf4e4', ink=ink)
