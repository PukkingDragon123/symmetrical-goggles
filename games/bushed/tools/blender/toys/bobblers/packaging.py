"""r11-toys: the BUSHED BOBBLERS packaging, built the way Gacha Garage builds its gacha banner cards (gg-latest
tools/card6.py: the owner's reference structure): a real photo for the ground, the chunky 3D pixel-block title with
toys sitting on it (../logo3d/title.py), the hero toy big with a hard contact shadow, a two-line tagline, the price coin
and its ticket, the "9 TYPES" badge, feature callouts, the series line-up on numbered tabs with the secret one a black
'?' silhouette, and the cream bottom strip: checklist, small print, age mark, barcode, maker's logo.

Every letter is pixel type (tools/fonts/pxtext.py: GG Display, Silkscreen, Jersey, Micro 5; OFL). The pixel layer
(type, rules, badges, tabs) is drawn on a half-resolution grid and blown up 2x nearest, so every type pixel is a hard
2 x 2 block; the photo, the title and the toy renders sit underneath at full resolution.

Photos: CC0 (public domain dedication), W. Bayer, Algonquin Provincial Park, Ontario (Flickr 76319087@N08,
photos 23946186058 and 23946188588), in ./photos (CREDITS.md).

    python3 tools/blender/toys/bobblers/packaging.py
      -> _build/bobblers/box_print.png   the box atlas, 2048 x 1024: four sides 512 x 750 (front, right, back, left)
                                        across the top, the lid and the bottom (264 x 264) below
         _build/bobblers/banner.png      the counter's display card, 640 x 560 (GG's card size, 2x)
Needs: _build/bobblers/shots/<id>.png (shots.py) and _build/logo3d/bobblers_title.png (title.py).
"""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'fonts'))
import pxtext as T  # noqa: E402

BUILD = os.path.join(HERE, '..', '_build', 'bobblers')
SHOTS = os.path.join(BUILD, 'shots')
TITLE = os.path.join(HERE, '..', '_build', 'logo3d', 'bobblers_title.png')
PHOTO = {k: os.path.join(HERE, 'photos', f'algonquin_{k}.jpg') for k in ('lake', 'canoes')}

SERIES = [('gerard', 'GÉRARD', 'STOREKEEPER', 'c'), ('odile', 'ODILE', 'AT THE TILL', 'c'), ('doug', 'DOUG', 'CAMPING DAD', 'c'),
          ('jojo', 'JOJO', 'AGE 9 3/4', 'c'), ('lucien', 'LUCIEN', 'CAMP COOK', 'u'), ('hollis', 'HOLLIS', 'OLD-TIMER', 'u'),
          ('esko', 'ESKO', 'TRAPPER', 'r'), ('megan', 'MEGAN', 'PARK RANGER', 'r'), ('bigfoot', '???', 'SECRET', 's')]
INK = (26, 20, 18)
CREAM = (247, 242, 230)
WHITE = (255, 252, 244)
MUST = (240, 176, 48)
RED = (194, 52, 40)
PINE = (34, 74, 52)
GREY = (138, 132, 128)
GOLD = (232, 182, 58)
RAR = {'c': (88, 120, 70), 'u': (54, 98, 150), 'r': (168, 60, 44), 's': (26, 20, 18)}
OUT = [(1, INK)]


# ------------------------------------------------------------------ the pieces
def cover(path, w, h, fx=0.5, fy=0.5, sat=1.12, con=1.06, bright=1.0):
    """the photo cropped to fill w x h round the focus (fx, fy), graded a little toward print"""
    im = Image.open(path).convert('RGB')
    s = max(w / im.width, h / im.height)
    W, H = int(round(im.width * s)), int(round(im.height * s))
    im = im.resize((W, H), Image.LANCZOS)
    x0 = int(np.clip(fx * W - w / 2, 0, W - w))
    y0 = int(np.clip(fy * H - h / 2, 0, H - h))
    im = im.crop((x0, y0, x0 + w, y0 + h))
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(con)
    return ImageEnhance.Brightness(im).enhance(bright).convert('RGBA')


def shot(fid):
    p = os.path.join(SHOTS, f'{fid}.png')
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert('RGBA')
    bb = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
    return im.crop(bb) if bb else im


def figure(im, fid, cx, base, h, secret=False, shadow=True):
    """a toy render standing at (cx, base), h tall, a hard contact shadow under it; secret = an ink silhouette"""
    s = shot(fid)
    if s is None:
        return None
    w = max(1, int(round(s.width * h / s.height)))
    s = s.resize((w, h), Image.LANCZOS)
    if secret:
        a = s.getchannel('A').point(lambda v: 255 if v > 100 else 0)
        s = Image.new('RGBA', s.size, INK + (255,))
        s.putalpha(a)
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((cx - w * 0.42, base - h * 0.035, cx + w * 0.42, base + h * 0.035), fill=(20, 14, 10, 120))
        im.alpha_composite(sh)
    im.alpha_composite(s, (int(cx - w / 2), int(base - h)))
    return (int(cx - w / 2), int(base - h), int(cx + w / 2), int(base))


def title(im, x, y, w):
    if not os.path.exists(TITLE):
        return 0
    t = Image.open(TITLE).convert('RGBA')
    bb = t.getchannel('A').getbbox()
    t = t.crop(bb)
    h = int(round(t.height * w / t.width))
    t = t.resize((w, h), Image.NEAREST)  # (it is pixel-snapped already: stay hard)
    im.alpha_composite(t, (int(x), int(y)))
    return h


def _top(t, face):
    m = T.mask(t, face)
    ys = np.nonzero(m.any(1))[0]
    return int(ys[0]) if len(ys) else 0


class Px:
    """the half-resolution pixel layer: rules, badges, tabs, type; blown up 2x nearest onto the face"""
    def __init__(s, w, h):
        s.im = Image.new('RGBA', (w // 2, h // 2), (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)

    def text(s, t, x, y, face='silkb', k=1, fill=WHITE, anchor='lt', outline=OUT, shadow=None, maxw=None, opts=None):
        if maxw:
            face, k = T.fit(t, maxw - (2 * outline[-1][0] * k if outline else 0), opts or [(face, j) for j in range(k, 0, -1)] + [('silkb', 1), ('micro', 1)])
        if anchor[1] == 't':  # hang the line from the cap height, not from its accents (lines with É and È stay on the grid)
            y += (_top(t, face) - _top('H', face)) * k
        return T.put(s.im, t, x, y, face, k, fill, anchor=anchor, outline=outline, shadow=shadow)

    def box(s, x0, y0, x1, y1, fill=WHITE, line=INK, w=1):
        s.d.rectangle((x0, y0, x1, y1), fill=fill, outline=line, width=w)

    def onto(s, im):
        im.alpha_composite(s.im.resize(im.size, Image.NEAREST))


def coin(P, cx, cy, r, price='$6', unit='CAD'):
    P.d.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill=INK)
    P.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD)
    P.d.ellipse((cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2), fill=(250, 214, 96), outline=(176, 120, 30))
    P.d.arc((cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4), 200, 300, fill=(255, 240, 170))
    P.text(price, cx, cy - 2, 'ggd', 1, RED, 'mm', outline=[(1, INK)])
    P.text(unit, cx, cy + r - 6, 'silkb', 1, INK, 'mm', outline=None)


def ticket(P, x, y, l1='PRIX', l2='PRICE'):
    w = max(T.size(l1, 'silkb')[0], T.size(l2, 'silkb')[0]) + 8
    P.box(x, y, x + w, y + 17, fill=CREAM)
    for yy in range(y + 2, y + 17, 3):  # the perforation on its left edge
        P.d.point((x + 2, yy), fill=GREY)
    P.text(l1, x + 5, y + 3, 'silkb', 1, INK, outline=None)
    P.text(l2, x + 5, y + 10, 'silkb', 1, INK, outline=None)
    return x + w


def callout(P, t, x, y, fill=WHITE, ink=INK, face='silkb', anchor='lt'):
    w, h = T.size(t, face)
    if anchor == 'mt':
        x -= (w + 8) // 2
    P.box(x, y, x + w + 7, y + h + 6, fill=fill, line=ink)
    P.d.line((x + 1, y + h + 7, x + w + 8, y + h + 7), fill=ink)  # a hard drop shadow, one pixel
    P.d.line((x + w + 8, y + 1, x + w + 8, y + h + 7), fill=ink)
    P.text(t, x + 4, y + 3, face, 1, ink, outline=None)
    return x + w + 9


def tab(P, n, cx, y, col=INK, txt=WHITE):
    s = f'{n:02d}'
    w = T.size(s, 'silkb')[0]
    P.box(cx - w // 2 - 3, y, cx + w // 2 + 3, y + 9, fill=col, line=col)
    P.text(s, cx, y + 2, 'silkb', 1, txt, 'mt', outline=None)


def ean13(digits12):
    L = ['0001101', '0011001', '0010011', '0111101', '0100011', '0110001', '0101111', '0111011', '0110111', '0001011']
    G = ['0100111', '0110011', '0011011', '0100001', '0011101', '0111001', '0000101', '0010001', '0001001', '0010111']
    R = ['1110010', '1100110', '1101100', '1000010', '1011100', '1001110', '1010000', '1000100', '1001000', '1110100']
    PAR = ['LLLLLL', 'LLGLGG', 'LLGGLG', 'LLGGGL', 'LGLLGG', 'LGGLLG', 'LGGGLL', 'LGLGLG', 'LGLGGL', 'LGGLGL']
    d = [int(c) for c in digits12]
    chk = (10 - sum(v * (3 if i % 2 else 1) for i, v in enumerate(d)) % 10) % 10
    d.append(chk)
    bits = '101' + ''.join((L if p == 'L' else G)[v] for p, v in zip(PAR[d[0]], d[1:7])) + '01010' + ''.join(R[v] for v in d[7:]) + '101'
    return bits, ''.join(map(str, d))


def barcode(im, x, y, h, mod=1, digits='062539011091'):
    """a real EAN-13 (a made-up maker number) at full resolution, the digits under it in pixel type"""
    bits, code = ean13(digits)
    d = ImageDraw.Draw(im)
    W = len(bits) * mod
    d.rectangle((x - 6 * mod, y - 2, x + W + 4 * mod, y + h + 12), fill=WHITE)
    guard = {0, 1, 2, 45, 46, 47, 48, 49, 92, 93, 94}
    for i, b in enumerate(bits):
        if b == '1':
            d.rectangle((x + i * mod, y, x + (i + 1) * mod - 1, y + h + (5 if i in guard else 0)), fill=INK)
    T.put(im, code[0], x - 6 * mod, y + h + 1, 'silk', 1, INK)
    T.put(im, code[1:7], x + 4 * mod, y + h + 1, 'silk', 1, INK, track=1)
    T.put(im, code[7:], x + 50 * mod, y + h + 1, 'silk', 1, INK, track=1)
    return x + W + 4 * mod


def age_mark(P, cx, cy, r=9):
    P.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE, outline=INK, width=1)
    P.text('3+', cx, cy - 2, 'silkb', 1, INK, 'mm', outline=None)
    P.text('AGE', cx, cy + 5, 'micro', 1, INK, 'mm', outline=None)


def pine(P, x, y, s=1, col=PINE):
    for i, w in enumerate((1, 2, 3, 2, 3, 4, 3, 4, 5)):
        P.d.line((x - w * s, y + i * s, x + w * s, y + i * s), fill=col, width=s)
    P.d.rectangle((x - s, y + 9 * s, x + s - 1, y + 11 * s), fill=(90, 60, 36))


def maker(P, x, y, ink=INK, compact=False):
    pine(P, x + 5, y)
    if compact:
        P.text('PRUNEAU', x + 13, y + 1, 'silkb', 1, ink, outline=None)
        P.text('NOVELTY CO.', x + 13, y + 8, 'micro', 1, ink, outline=None)
        P.text('KETTLE LAKE, QC', x, y + 16, 'micro', 1, GREY, outline=None)
        return
    P.text('PRUNEAU NOVELTY CO.', x + 13, y + 1, 'silkb', 1, ink, outline=None)
    P.text('KETTLE LAKE, QC · SINCE 1967', x + 13, y + 8, 'micro', 1, ink, outline=None)


def checklist(P, x, y, cols=3, colw=58, rowh=10, names=True, face='silkb'):
    for i, (fid, nm, job, r) in enumerate(SERIES):
        cx, cy = x + (i // 3) * colw if cols == 3 else x + (i % cols) * colw, y + (i % 3) * rowh if cols == 3 else y + (i // cols) * rowh
        P.box(cx, cy, cx + 11, cy + 8, fill=RAR[r], line=RAR[r])
        P.text(f'{i + 1:02d}', cx + 6, cy + 2, 'silkb', 1, WHITE, 'mt', outline=None)
        if names:
            P.text(nm if r != 's' else '???', cx + 14, cy + 2, face, 1, INK, outline=None)


def small_print(P, x, y, w, lines, face='micro'):
    for i, ln in enumerate(lines):
        f, k = T.fit(ln, w, ((face, 1), ('micro', 1)))
        P.text(ln, x, y + i * 7, f, k, INK, outline=None)


def lineup(im, P, x0, x1, base, h, tab_y):
    """the nine on a row, numbered; the secret one an ink silhouette with a '?'"""
    n = len(SERIES)
    step = (x1 - x0) / n
    for i, (fid, nm, job, r) in enumerate(SERIES):
        cx = x0 + step * (i + 0.5)
        figure(im, fid, cx, base, int(h * (1.08 if fid == 'bigfoot' else 1.0)), secret=(r == 's'))
        tab(P, i + 1, int(cx / 2), tab_y, col=RAR[r] if r != 's' else MUST, txt=WHITE if r != 's' else INK)
    sx = x0 + step * (n - 0.5)
    P.text('?', int(sx / 2), int((base - h * 0.62) / 2), 'ggd', 1, MUST, 'mm', outline=[(1, INK)])


# ------------------------------------------------------------------ the banner card (the counter's display card)
def banner():
    """640 x 560 (the pixel grid 320 x 280, GG's card6 grid): photo, hero, title, tagline, price, callouts, line-up, strip"""
    W, H = 640, 560
    im = cover(PHOTO['lake'], W, H, fx=0.45, fy=0.42)
    P = Px(W, H)  # under the line-up: its ledge and the strip
    Q = Px(W, H)  # over everything: type, tabs, coin, callouts
    # the hero, big, on the left, a friend behind him
    figure(im, 'jojo', 228, 448, 190)
    figure(im, 'gerard', 128, 462, 330)
    # the title, upper right (its toys already sit on it)
    th = title(im, 262, 8, 368)
    # the series tab, top left (GG's VOL.1)
    Q.box(4, 4, 59, 14, fill=INK, line=INK)
    Q.text('SERIES 1', 32, 7, 'silkb', 1, MUST, 'mt', outline=None)
    # the nod: a shout by the hero's head and its motion ticks
    Q.text('BOING!', 8, 26, 'ggd', 1, MUST, outline=[(1, INK)], shadow=(1, 1, INK))
    # the tagline under the title
    ty = (8 + th) // 2 + 6
    o2 = [('ps2p', 1), ('silkb', 1)]
    Q.text("KETTLE LAKE'S FINEST,", 140, ty, 'ps2p', 1, WHITE, maxw=178, opts=o2, shadow=(1, 1, INK))
    Q.text('AND NOW THEY NOD!', 140, ty + 11, 'ps2p', 1, MUST, maxw=178, opts=o2, shadow=(1, 1, INK))
    # the price coin and its ticket, the 9 TYPES badge
    t2 = ty + 26
    coin(Q, 156, t2 + 15, 15)
    ticket(Q, 174, t2 + 6)
    Q.d.ellipse((212, t2 + 6, 230, t2 + 24), fill=WHITE, outline=INK)
    Q.text('9 TYPES', 234, t2 + 8, 'silkb', 1, WHITE)
    Q.text('+ 1 SECRET', 234, t2 + 17, 'micro', 1, MUST)
    # feature callouts
    t3 = t2 + 36
    callout(Q, 'FLICK HIM: HE NODS!', 150, t3)
    callout(Q, 'HAND-PAINTED VINYL', 166, t3 + 14, fill=MUST)
    # the line-up on its ledge
    P.d.rectangle((0, 236, 319, 244), fill=(60, 44, 30))
    P.d.line((0, 236, 319, 236), fill=(120, 92, 60))
    # the bottom strip: checklist, small print, age mark, barcode, maker
    P.d.rectangle((0, 246, 319, 279), fill=CREAM)
    P.d.line((0, 245, 319, 245), fill=INK)
    P.onto(im)
    lineup(im, Q, 4, 636, 472, 64, 237)
    checklist(Q, 3, 249, colw=39, rowh=10, face='micro')
    Q.d.line((121, 249, 121, 277), fill=GREY)
    small_print(Q, 124, 249, 58, ['SMALL PARTS.', 'NOT FOR UNDER 3.', 'PETITES PIÈCES.', 'PVC · 10 CM.'])
    age_mark(Q, 190, 262)
    Q.d.line((254, 249, 254, 277), fill=GREY)
    maker(Q, 257, 249, compact=True)
    Q.text('SINCE 1967', 257, 272, 'micro', 1, GREY, outline=None)
    Q.onto(im)
    s = shot('bigfoot') or shot('hollis')  # the badge's face: the secret's head, in ink
    if s:
        hd = s.crop((0, 0, s.width, int(s.height * 0.5)))
        hd = hd.resize((30, max(1, int(30 * hd.height / hd.width))), Image.LANCZOS)
        a = hd.getchannel('A').point(lambda v: 255 if v > 100 else 0)
        hd = Image.new('RGBA', hd.size, INK + (255,))
        hd.putalpha(a)
        im.alpha_composite(hd, (2 * 221 - 15, 2 * (t2 + 15) - hd.height // 2 + 2))
    R = Px(W, H)
    R.text('?', 221, t2 + 15, 'silkb', 1, MUST, 'mm', outline=[(1, INK)])
    R.onto(im)
    barcode(im, 408, 500, 28, 1)
    return im.convert('RGB')


# ------------------------------------------------------------------ the box faces (512 x 750; the pixel grid 256 x 375)
FW, FH = 512, 750


def face_front():
    im = cover(PHOTO['lake'], FW, FH, fx=0.18, fy=0.5, bright=0.98)
    sh = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))  # the bottom darkened under the tagline
    for y in range(470, FH):
        ImageDraw.Draw(sh).line((0, y, FW, y), fill=(12, 18, 14, int(min(150, (y - 470) * 0.9))))
    im.alpha_composite(sh)
    P = Px(FW, FH)
    th = title(im, 14, 10, 484)
    figure(im, 'jojo', 370, 610, 200)
    figure(im, 'gerard', 210, 640, 360)
    coin(P, 222, 30 + th // 2 + 26, 17)
    ticket(P, 196, 30 + th // 2 + 48)
    P.text('THE FOLKS OF', 10, 278, 'ggd', 1, WHITE)
    P.text('KETTLE LAKE!', 10, 296, 'ggd', 1, MUST)
    P.text('SPRING HEADS! THEY NOD!', 128, 340, 'silkb', 1, WHITE, 'mt')
    P.d.rectangle((0, 350, 255, 374), fill=INK)
    P.d.line((0, 350, 255, 350), fill=MUST)
    P.text('BLIND BOX · BOÎTE MYSTÈRE', 128, 354, 'silkb', 1, WHITE, 'mt', outline=None)
    P.text('SERIES 1  ·  9 TYPES + 1 SECRET', 128, 364, 'silkb', 1, MUST, 'mt', outline=None, maxw=250)
    P.onto(im)
    return im


def face_right():
    im = cover(PHOTO['canoes'], FW, FH, fx=0.5, fy=0.5, sat=1.0, bright=0.9)
    im = Image.alpha_composite(im, Image.new('RGBA', (FW, FH), (247, 242, 230, 120)))
    P = Px(FW, FH)
    P.d.rectangle((0, 0, 255, 30), fill=PINE)
    P.text('COLLECT ALL 9!', 128, 4, 'ggd', 1, WHITE, 'mt', maxw=240)
    P.text('COLLECTIONNEZ LES 9!', 128, 22, 'silkb', 1, MUST, 'mt', outline=None)
    tiles = []
    for i, (fid, nm, job, r) in enumerate(SERIES):
        c, rr = i % 3, i // 3
        x0, y0 = 6 + c * 83, 36 + rr * 112
        P.box(x0, y0, x0 + 78, y0 + 106, fill=WHITE if r != 's' else (40, 34, 30), line=INK)
        P.d.rectangle((x0 + 1, y0 + 1, x0 + 77, y0 + 10), fill=RAR[r] if r != 's' else MUST)
        P.text(f'{i + 1:02d}', x0 + 4, y0 + 3, 'silkb', 1, WHITE if r != 's' else INK, outline=None)
        P.text(nm, x0 + 74, y0 + 3, 'silkb', 1, WHITE if r != 's' else INK, 'rt', outline=None)
        P.text(job, x0 + 39, y0 + 96, 'micro', 1, INK if r != 's' else MUST, 'mt', outline=None, maxw=74)
        tiles.append((fid, r, x0, y0))
    P.onto(im)
    for fid, r, x0, y0 in tiles:
        figure(im, fid, 2 * (x0 + 39), 2 * (y0 + 92), 150, secret=(r == 's'), shadow=True)
    Q = Px(FW, FH)
    fid, r, x0, y0 = tiles[-1]
    Q.text('?', x0 + 39, y0 + 50, 'ggd', 2, MUST, 'mm', outline=[(1, INK)])
    Q.text('1 IN 50', x0 + 39, y0 + 84, 'silkb', 1, MUST, 'mt')
    Q.onto(im)
    return im


def face_back():
    im = Image.new('RGBA', (FW, FH), CREAM + (255,))
    # a thin band of the lake photo across the top under the small title
    band = cover(PHOTO['lake'], FW, 150, fx=0.6, fy=0.35)
    im.alpha_composite(band, (0, 0))
    title(im, 136, 4, 240)
    P = Px(FW, FH)
    P.d.line((0, 75, 255, 75), fill=INK)
    P.text("WHAT'S INSIDE · CONTENU", 8, 82, 'silkb', 1, INK, outline=None)
    for i, (fid, nm, job, r) in enumerate(SERIES):
        y = 94 + i * 15
        P.box(8, y, 15, y + 7, fill=WHITE)  # the tick box
        P.box(20, y, 32, y + 8, fill=RAR[r], line=RAR[r])
        P.text(f'{i + 1:02d}', 26, y + 2, 'silkb', 1, WHITE if r != 's' else MUST, 'mt', outline=None)
        P.text(nm if r != 's' else '??? SECRET', 36, y + 2, 'silkb', 1, INK, outline=None)
        P.text(job if r != 's' else 'ONE IN FIFTY', 128, y + 2, 'silkb', 1, GREY, outline=None, maxw=120)
    y = 94 + 9 * 15 + 4
    P.d.line((8, y, 247, y), fill=GREY)
    for k, (col, lab) in enumerate(((RAR['c'], 'COMMON'), (RAR['u'], 'UNCOMMON'), (RAR['r'], 'RARE'), (MUST, 'SECRET'))):
        x = 8 + k * 62
        P.box(x, y + 6, x + 6, y + 12, fill=col, line=col)
        P.text(lab, x + 9, y + 7, 'micro', 1, INK, outline=None)
    y += 20
    for t in ('A SPRING IN THE NECK: FLICK IT, IT NODS.', 'HAND-PAINTED VINYL, ABOUT 10 CM TALL.', 'ONE FIGURE PER BOX, IN A FOIL BAG.',
              'RESSORT AU COU · VINYLE PEINT À LA MAIN.'):
        P.text('·', 10, y + 1, 'silkb', 1, RED, outline=None)
        P.text(t, 18, y + 1, 'silkb', 1, INK, outline=None, maxw=232)
        y += 11
    # the bottom strip
    P.d.rectangle((0, 316, 255, 374), fill=WHITE)
    P.d.line((0, 316, 255, 316), fill=INK)
    small_print(P, 6, 321, 120, ['WARNING: SMALL PARTS. NOT FOR', 'CHILDREN UNDER 3. ATTENTION:', 'PETITES PIÈCES. 3 ANS ET +.', 'PVC / ABS. ILLUSTRATIVE.', 'MADE FOR KETTLE LAKE, QC.'])
    age_mark(P, 142, 334, 11)
    maker(P, 6, 358)
    P.onto(im)
    barcode(im, 330, 640, 48, 1)
    return im


def face_left():
    im = cover(PHOTO['canoes'], FW, FH, fx=0.35, fy=0.5)
    P = Px(FW, FH)
    P.d.rectangle((0, 0, 255, 22), fill=RED)
    P.text('BUSHED BOBBLERS', 128, 4, 'ggd', 1, WHITE, 'mt', maxw=246)
    x = callout(P, 'SPRING HEAD!', 10, 40, fill=MUST)
    callout(P, 'FLICK IT, IT NODS.', 10, 56)
    callout(P, 'HAND-PAINTED VINYL', 10, 80)
    callout(P, '10 CM OF KETTLE LAKE', 10, 96)
    P.text('1 IN 50:', 10, 128, 'ggd', 1, MUST)
    P.text('THE SECRET', 10, 148, 'ggd', 1, WHITE, maxw=150)
    P.text('ONE. WHO?', 10, 168, 'ggd', 1, WHITE, maxw=150)
    coin(P, 220, 52, 18)
    P.d.rectangle((0, 350, 255, 374), fill=INK)
    P.text('SÉRIE 1 · SERIES 1', 128, 358, 'silkb', 1, MUST, 'mt', outline=None)
    P.onto(im)
    figure(im, 'bigfoot', 380, 690, 330, secret=True)
    figure(im, 'hollis', 120, 690, 220)
    Q = Px(FW, FH)
    Q.text('?', 190, 250, 'ggd', 3, MUST, 'mm', outline=[(1, INK)])
    Q.onto(im)
    return im


def face_lid(n=264):
    im = Image.new('RGBA', (n, n), CREAM + (255,))
    title(im, 12, 26, n - 24)
    P = Px(n, n)
    h = n // 2
    for x in range(4, h - 4, 4):  # the dashed tear line
        P.d.line((x, h - 30, x + 1, h - 30), fill=INK)
    P.text('OPEN HERE', h // 2, h - 24, 'silkb', 1, RED, 'mt', outline=None)
    P.text('OUVRIR ICI', h // 2, h - 15, 'silkb', 1, RED, 'mt', outline=None)
    P.text('V', h // 2, h - 7, 'silkb', 1, RED, 'mt', outline=None)
    P.onto(im)
    return im


def face_bottom(n=264):
    im = Image.new('RGBA', (n, n), CREAM + (255,))
    P = Px(n, n)
    small_print(P, 6, 8, n // 2 - 12, ['BUSHED BOBBLERS · SERIES 1', 'SMALL PARTS. AGES 3 AND UP.', 'PETITES PIÈCES. 3 ANS ET +.'])
    age_mark(P, n // 2 - 16, 56, 9)
    maker(P, 6, 106, compact=True)
    P.onto(im)
    barcode(im, 50, 150, 40, 1)
    return im


def atlas():
    A = Image.new('RGBA', (2048, 1024), CREAM + (255,))
    for i, f in enumerate((face_front, face_right, face_back, face_left)):
        A.alpha_composite(f(), (i * 512, 0))
    A.alpha_composite(face_lid(), (0, 760))
    A.alpha_composite(face_bottom(), (272, 760))
    return A.convert('RGB')


if __name__ == '__main__':
    os.makedirs(BUILD, exist_ok=True)
    b = banner()
    b.save(os.path.join(BUILD, 'banner.png'))
    a = atlas()
    a.save(os.path.join(BUILD, 'box_print.png'))
    print('banner', b.size, 'box_print', a.size)
