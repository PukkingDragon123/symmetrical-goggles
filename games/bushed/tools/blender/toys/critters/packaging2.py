"""r12-toys2: the FEARSOME CRITTERS packaging (BUSHED BOBBLERS series 2), built the way Gacha Garage builds its gacha
banner cards (the series-1 ../bobblers/packaging.py layout): a real photo for the ground, the chunky 3D title with toys
sitting on it (title.py), the hero toys big with hard contact shadows, a two-line tagline, the price coin and its ticket,
the "9 TYPES + 1 SECRET" badge, feature callouts, the series line-up on numbered tabs with the secret one a black '?'
silhouette, and the cream bottom strip: checklist, small print, age mark, barcode, maker's logo.

Art direction v7: no pixel type anywhere. Every letter is set in a real typeface from ./fonts: Ultra (Astigmatic,
Apache 2.0) for the display lines and the price, Alfa Slab One (OFL) for the badges, Barlow Condensed and Barlow
(Jeremy Tribby, OFL) for callouts, tabs, the checklist and the small print.

Photos (./photos, CC0 1.0, W. Bayer, Algonquin Provincial Park, Ontario; Flickr 76319087@N08: 37089306064 the spruce
shore of Lake Jake, 23946188898 Lake Jake at dusk, 37775817622 clouds over Doe Lake, 23946186718 lily pads), each
graded day-for-night here (exposure down, moonlit blue, a moon, stars in the sky, mist on the water).

    python3 tools/blender/toys/critters/packaging2.py
      -> _build/critters/box_print.png   the box atlas, 2048 x 1024: four sides 512 x 750 (front, right, back, left)
                                         across the top, the lid and the bottom (264 x 264) below (series 1's layout)
         _build/critters/banner.png      the stand's header card, 1280 x 1120 (GG's card, 4x)
         _build/critters/apron.png       the stand's front apron, 1024 x 1024
(and a .jpg of each for assemble2.py)
Needs: _build/critters/shots/<id>.png (shots2.py) and _build/critters/title.png (title.py).
"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, '..', '_build', 'critters')
SHOTS = os.path.join(BUILD, 'shots')
TITLE = os.path.join(BUILD, 'title.png')
FONTS = os.path.join(HERE, 'fonts')
PHOTO = {k: os.path.join(HERE, 'photos', f'algonquin_{k}.jpg') for k in ('jake_shore', 'jake_dusk', 'doe_clouds', 'jake_lilies')}

# id, name on the packaging, the gimmick word, rarity (c, u, r, s)
SERIES = [('hodag', 'HODAG', 'NODS', 'c'), ('squonk', 'SQUONK', 'ROCKS', 'c'), ('agropelter', 'AGROPELTER', 'THROWS', 'c'),
          ('teakettler', 'TEAKETTLER', 'LOOKS BACK', 'c'), ('wasset', 'SNOW WASSET', 'POPS UP', 'u'), ('hoopsnake', 'HOOP SNAKE', 'SPINS', 'u'),
          ('hound', 'AXEHANDLE HOUND', 'WAGS', 'u'), ('gouger', 'SIDEHILL GOUGER', 'GOES ROUND', 'r'), ('nessie', 'NESSIE', 'BOBS', 'r'),
          ('hidebehind', 'HIDEBEHIND', 'HIDES + GLOWS', 's')]
INK = (22, 20, 18)
CREAM = (244, 236, 214)
WHITE = (255, 252, 244)
MUST = (240, 180, 52)
EMBER = (222, 88, 40)
SPRUCE = (30, 58, 44)
GREY = (120, 116, 108)
GOLD = (232, 182, 58)
GLOW = (150, 255, 120)
RAR = {'c': (88, 124, 72), 'u': (54, 98, 150), 'r': (176, 62, 44), 's': (22, 20, 18)}
RARN = {'c': 'COMMON', 'u': 'UNCOMMON', 'r': 'RARE', 's': 'SECRET'}
_fc = {}


def F(name, px):
    k = (name, int(px))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(FONTS, name + '.ttf'), int(px))
    return _fc[k]


# ------------------------------------------------------------------ type (real fonts only)
def size(s, font, px):
    l, t, r, b = F(font, px).getbbox(s)
    return r - l, b - t


def fit(s, font, px, maxw):
    while px > 6 and size(s, font, px)[0] > maxw:
        px -= 1
    return px


def text(im, s, x, y, font, px, fill=WHITE, anchor='la', stroke=0, ink=INK, shadow=0, maxw=None, track=0):
    """a line of type; stroke: an ink outline (px), shadow: a hard ink drop shadow (px)"""
    if maxw:
        px = fit(s, font, px, maxw)
    d = ImageDraw.Draw(im)
    f = F(font, px)
    if track:
        w = sum(size(ch, font, px)[0] for ch in s) + track * (len(s) - 1)
        x0 = x - (w / 2 if anchor[0] == 'm' else w if anchor[0] == 'r' else 0)
        for ch in s:
            text(im, ch, x0, y, font, px, fill, 'l' + anchor[1], stroke, ink, shadow)
            x0 += size(ch, font, px)[0] + track
        return px
    if shadow:
        d.text((x + shadow, y + shadow), s, font=f, fill=ink, anchor=anchor, stroke_width=stroke, stroke_fill=ink)
    d.text((x, y), s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=ink)
    return px


# ------------------------------------------------------------------ the photos, day-for-night
def night(key, w, h, fx=0.5, fy=0.5, moon=(0.8, 0.16), mist=None, stars=True, blur=0.0, bright=1.0, seed=3):
    """the photo cropped to fill w x h round (fx, fy), graded to a moonlit night"""
    im = Image.open(PHOTO[key]).convert('RGB')
    s = max(w / im.width, h / im.height)
    W, H = int(round(im.width * s)), int(round(im.height * s))
    im = im.resize((W, H), Image.LANCZOS)
    x0 = int(np.clip(fx * W - w / 2, 0, W - w))
    y0 = int(np.clip(fy * H - h / 2, 0, H - h))
    im = im.crop((x0, y0, x0 + w, y0 + h))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(im).astype(np.float32) / 255.0
    lum = a @ np.array([0.3, 0.59, 0.11], np.float32)
    sky = np.clip((a[:, :, 2] - a[:, :, 0]) * 3.0 + (lum - 0.45) * 2.0, 0, 1)  # the bright blue sky (and its reflection)
    yy = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    xx = np.ones((h, 1)) * np.linspace(0, 1, w)[None, :]
    g = lum[:, :, None] * 0.35 + a * 0.65 * 0.4            # desaturate
    g = g ** 1.25 * 0.62 * bright                          # exposure down, a little contrast
    g *= np.array([0.55, 0.78, 1.25], np.float32)          # moonlight blue
    # the sky: deep indigo to a lighter blue at the horizon line, the moon's glow
    top = np.array([0.03, 0.05, 0.14], np.float32)
    hor = np.array([0.12, 0.2, 0.36], np.float32)
    skyc = top[None, None] * (1 - yy[:, :, None]) + hor[None, None] * yy[:, :, None]
    mx, my = moon
    dm = np.sqrt(((xx - mx) * w / h) ** 2 + (yy - my) ** 2)
    glow = np.exp(-(dm / 0.22) ** 2)[:, :, None] * np.array([0.32, 0.38, 0.45], np.float32)
    skym = (sky * (yy < 0.75))[:, :, None]
    g = g * (1 - skym * 0.85) + (skyc + glow) * skym * 0.85 + glow * 0.35
    if mist:  # a band of mist over the water
        m0, m1 = mist
        band = np.clip(1 - np.abs(yy - (m0 + m1) / 2) / ((m1 - m0) / 2), 0, 1) ** 1.5
        g = g + band[:, :, None] * np.array([0.1, 0.13, 0.18], np.float32)
    out = Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    if stars:
        rnd = random.Random(seed)
        for _ in range(int(w * h / 2600)):
            x, y = rnd.random() * w, rnd.random() * h * 0.6
            if sky[min(h - 1, int(y)), min(w - 1, int(x))] < 0.5:
                continue
            r = rnd.choice((0.6, 0.8, 1.0, 1.0, 1.4, 2.0))
            c = rnd.choice(((255, 255, 240), (220, 230, 255), (255, 240, 210)))
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)
    # the moon
    R = max(10, int(h * 0.045))
    cx, cy = mx * w, my * h
    halo = Image.new('RGBA', out.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse((cx - R * 2.2, cy - R * 2.2, cx + R * 2.2, cy + R * 2.2), fill=(200, 215, 255, 60))
    halo = halo.filter(ImageFilter.GaussianBlur(R * 0.8))
    out = out.convert('RGBA')
    out.alpha_composite(halo)
    d = ImageDraw.Draw(out)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(246, 240, 216))
    d.ellipse((cx - R * 0.45, cy - R * 0.2, cx - R * 0.05, cy + R * 0.2), fill=(222, 214, 190))
    d.ellipse((cx + R * 0.15, cy + R * 0.25, cx + R * 0.5, cy + R * 0.55), fill=(228, 220, 196))
    return out


def fireflies(im, box, n, seed=5, col=(214, 255, 140)):
    """little glowing dots in the night (fireflies over the marsh)"""
    x0, y0, x1, y1 = box
    rnd = random.Random(seed)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pts = [(rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(2, 4.5)) for _ in range(n)]
    for x, y, r in pts:
        d.ellipse((x - r * 3, y - r * 3, x + r * 3, y + r * 3), fill=col + (70,))
    lay = lay.filter(ImageFilter.GaussianBlur(4))
    d = ImageDraw.Draw(lay)
    for x, y, r in pts:
        d.ellipse((x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6), fill=(250, 255, 220, 255))
    im.alpha_composite(lay)


# ------------------------------------------------------------------ the toys and the title
def shot(fid):
    p = os.path.join(SHOTS, f'{fid}.png')
    if not os.path.exists(p):
        return None
    im = Image.open(p).convert('RGBA')
    bb = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
    return im.crop(bb) if bb else im


def figure(im, fid, cx, base, h, secret=False, shadow=True, glow=False, rim=0):
    """a toy render standing at (cx, base), h tall, a contact shadow under it; secret = an ink silhouette (its eyes lit)"""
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
        ImageDraw.Draw(sh).ellipse((cx - w * 0.45, base - h * 0.04, cx + w * 0.45, base + h * 0.04), fill=(6, 8, 14, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(1, h * 0.012))))
    x, y = int(cx - w / 2), int(base - h)
    if glow or rim:
        a = s.getchannel('A')
        g = Image.new('RGBA', s.size, (GLOW if glow else (150, 190, 255)) + (0,))
        g.putalpha(a)
        pad = 30
        big = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        big.alpha_composite(g, (pad, pad))
        big = big.filter(ImageFilter.GaussianBlur(12 if glow else 6))
        if rim:
            arr = np.asarray(big).astype(np.float32)
            arr[:, :, 3] = np.clip(arr[:, :, 3] * rim, 0, 255)
            big = Image.fromarray(arr.astype(np.uint8))
        im.alpha_composite(big, (x - pad, y - pad))
    im.alpha_composite(s, (x, y))
    return (x, y, x + w, int(base))


def title(im, x, y, w, ink=6):
    """the 3D title with an ink keyline and a soft night shadow"""
    if not os.path.exists(TITLE):
        return 0
    t = Image.open(TITLE).convert('RGBA')
    a = np.asarray(t).astype(np.float32)
    dim = (a[:, :, :3].max(2) < 60) & (a[:, :, 3] < 250)   # the shadow catchers' soft shadows: lighter, so the night shows
    a[:, :, 3] = np.where(dim, a[:, :, 3] * 0.45, a[:, :, 3])
    t = Image.fromarray(a.astype(np.uint8))
    t = t.crop(t.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox())
    h = int(round(t.height * w / t.width))
    t = t.resize((w, h), Image.LANCZOS)
    a = t.getchannel('A')
    k = a.filter(ImageFilter.MaxFilter(2 * ink + 1)).point(lambda v: 255 if v > 60 else 0)
    pad = ink + 24
    lay = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 255))
    sh.putalpha(k.point(lambda v: v * 0.55))
    lay.alpha_composite(sh, (pad + 10, pad + 14))
    lay = lay.filter(ImageFilter.GaussianBlur(8))
    ko = Image.new('RGBA', (w, h), INK + (255,))
    ko.putalpha(k)
    lay.alpha_composite(ko, (pad, pad))
    lay.alpha_composite(t, (pad, pad))
    im.alpha_composite(lay, (int(x - pad), int(y - pad)))
    return h


# ------------------------------------------------------------------ the printed bits
def coin(im, cx, cy, r, price='$7', unit='CAD'):
    d = ImageDraw.Draw(im)
    d.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill=INK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=GOLD)
    d.ellipse((cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86), fill=(250, 214, 96), outline=(176, 120, 30), width=max(1, r // 18))
    d.arc((cx - r * 0.72, cy - r * 0.72, cx + r * 0.72, cy + r * 0.72), 200, 300, fill=(255, 242, 180), width=max(2, r // 12))
    text(im, price, cx, cy - r * 0.08, 'Ultra-Regular', int(r * 0.78), EMBER, 'mm', stroke=max(1, r // 16), maxw=r * 1.5)
    text(im, unit, cx, cy + r * 0.56, 'BarlowCondensed-Bold', int(r * 0.26), INK, 'mm')


def ticket(im, x, y, h, l1='PRIX', l2='PRICE'):
    px = int(h * 0.34)
    w = max(size(l1, 'BarlowCondensed-Bold', px)[0], size(l2, 'BarlowCondensed-Bold', px)[0]) + int(h * 0.55)
    d = ImageDraw.Draw(im)
    d.rectangle((x, y, x + w, y + h), fill=CREAM, outline=INK, width=2)
    for yy in range(y + 5, y + h - 2, 7):
        d.ellipse((x + 5, yy, x + 8, yy + 3), fill=GREY)
    text(im, l1, x + h * 0.36, y + h * 0.08, 'BarlowCondensed-Bold', px, INK)
    text(im, l2, x + h * 0.36, y + h * 0.5, 'BarlowCondensed-Bold', px, INK)
    return x + w


def callout(im, s, x, y, px, fill=WHITE, ink=INK, font='BarlowCondensed-ExtraBold', anchor='lt', tilt=0.0):
    w, h = size(s, font, px)
    pad = int(px * 0.32)
    box = Image.new('RGBA', (w + 2 * pad + 6, h + 2 * pad + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(box)
    d.rounded_rectangle((5, 5, w + 2 * pad + 5, h + 2 * pad + 5), radius=pad // 2, fill=ink)
    d.rounded_rectangle((0, 0, w + 2 * pad, h + 2 * pad), radius=pad // 2, fill=fill, outline=ink, width=3)
    l, t, r, b = F(font, px).getbbox(s)
    d.text((pad - l, pad - t), s, font=F(font, px), fill=ink)
    if tilt:
        box = box.rotate(tilt, Image.BICUBIC, expand=True)
    if anchor == 'mt':
        x -= box.width // 2
    im.alpha_composite(box, (int(x), int(y)))
    return x + box.width


def burst(im, cx, cy, r, s1, s2=None, fill=MUST, n=14):
    """a starburst badge"""
    d = ImageDraw.Draw(im)
    pts = []
    for i in range(n * 2):
        a = np.pi * i / n
        rr = r if i % 2 == 0 else r * 0.78
        pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
    d.polygon([(x + 4, y + 5) for x, y in pts], fill=INK)
    d.polygon(pts, fill=fill, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=3)
    text(im, s1, cx, cy - (r * 0.14 if s2 else 0), 'AlfaSlabOne-Regular', int(r * 0.42), INK, 'mm', maxw=r * 1.45)
    if s2:
        text(im, s2, cx, cy + r * 0.3, 'BarlowCondensed-ExtraBold', int(r * 0.28), INK, 'mm', maxw=r * 1.4)


def tab(im, n, cx, y, h, col=INK, txt=WHITE):
    s = f'{n:02d}'
    px = int(h * 0.78)
    w = size(s, 'BarlowCondensed-Black', px)[0] + int(h * 0.7)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((cx - w / 2, y, cx + w / 2, y + h), radius=h // 4, fill=col, outline=INK, width=2)
    text(im, s, cx, y + h / 2 + 1, 'BarlowCondensed-Black', px, txt, 'mm')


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


def barcode(im, x, y, h, mod=2, digits='062539012098'):
    """a real EAN-13 (a made-up maker number), the digits under it in Barlow"""
    bits, code = ean13(digits)
    d = ImageDraw.Draw(im)
    W = len(bits) * mod
    px = int(mod * 7.5)
    d.rectangle((x - 9 * mod, y - 3 * mod, x + W + 5 * mod, y + h + px + 4 * mod), fill=WHITE)
    guard = {0, 1, 2, 45, 46, 47, 48, 49, 92, 93, 94}
    for i, b in enumerate(bits):
        if b == '1':
            d.rectangle((x + i * mod, y, x + (i + 1) * mod - 1, y + h + (px * 0.6 if i in guard else 0)), fill=INK)
    text(im, code[0], x - 8 * mod, y + h + 1, 'Barlow-Medium', px, INK)
    text(im, code[1:7], x + 4 * mod, y + h + 1, 'Barlow-Medium', px, INK, track=int(mod * 1.6))
    text(im, code[7:], x + 50 * mod, y + h + 1, 'Barlow-Medium', px, INK, track=int(mod * 1.6))
    return x + W + 5 * mod


def age_mark(im, cx, cy, r):
    d = ImageDraw.Draw(im)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE, outline=INK, width=max(2, r // 9))
    text(im, '3+', cx, cy - r * 0.18, 'BarlowCondensed-Black', int(r * 0.95), INK, 'mm')
    text(im, 'AGE · ÂGE', cx, cy + r * 0.52, 'BarlowCondensed-Bold', int(r * 0.3), INK, 'mm')


def pine(im, x, y, s, col=SPRUCE):
    d = ImageDraw.Draw(im)
    for i, (w0, w1) in enumerate(((0.0, 0.32), (0.18, 0.5), (0.34, 0.66))):
        y0 = y + i * s * 0.3
        d.polygon([(x, y0), (x - s * w1 * 0.9, y0 + s * 0.42), (x + s * w1 * 0.9, y0 + s * 0.42)], fill=col)
    d.rectangle((x - s * 0.07, y + s * 1.02, x + s * 0.07, y + s * 1.2), fill=(96, 62, 36))


def maker(im, x, y, h, ink=INK, compact=False):
    pine(im, x + h * 0.5, y, h)
    text(im, 'PRUNEAU NOVELTY CO.', x + h * 1.15, y + h * 0.05, 'BarlowCondensed-ExtraBold', int(h * 0.55), ink)
    text(im, 'KETTLE LAKE, QC · SINCE 1967' if not compact else 'KETTLE LAKE, QC', x + h * 1.15, y + h * 0.64, 'Barlow-Medium', int(h * 0.38), ink)


def checklist(im, x, y, cols, colw, rowh, px):
    d = ImageDraw.Draw(im)
    per = (len(SERIES) + cols - 1) // cols
    for i, (fid, nm, gim, r) in enumerate(SERIES):
        cx, cy = x + (i // per) * colw, y + (i % per) * rowh
        d.rectangle((cx, cy + 2, cx + rowh - 4, cy + rowh - 4), fill=WHITE, outline=INK, width=2)  # the tick box
        d.rounded_rectangle((cx + rowh + 2, cy + 1, cx + rowh * 2.3, cy + rowh - 3), radius=4, fill=RAR[r] if r != 's' else INK)
        text(im, f'{i + 1:02d}', cx + rowh * 1.65 + 1, cy + rowh / 2 - 1, 'BarlowCondensed-Black', px, WHITE if r != 's' else GLOW, 'mm')
        text(im, nm if r != 's' else '? ? ?  SECRET', cx + rowh * 2.5, cy + rowh / 2 - 1, 'BarlowCondensed-Bold', px, INK, 'lm', maxw=colw - rowh * 2.7)


def small_print(im, x, y, w, lines, px, lead=1.25, font='Barlow-Medium'):
    for i, ln in enumerate(lines):
        text(im, ln, x, y + i * px * lead, font, px, INK, maxw=w)


def lineup(im, x0, x1, base, h, tab_y, tab_h):
    """the ten on a row, numbered; the secret an ink silhouette with a glowing '?'"""
    n = len(SERIES)
    step = (x1 - x0) / n
    for i, (fid, nm, gim, r) in enumerate(SERIES):
        cx = x0 + step * (i + 0.5)
        hh = int(h * {'hidebehind': 1.12, 'nessie': 1.0, 'wasset': 0.86, 'hoopsnake': 1.0}.get(fid, 0.94))
        b = figure(im, fid, cx, base, hh, secret=(r == 's'), rim=0.6 if r != 's' else 0)
        tab(im, i + 1, cx, tab_y, tab_h, col=RAR[r] if r != 's' else INK, txt=WHITE if r != 's' else GLOW)
        if r == 's' and b:
            text(im, '?', cx, base - hh * 0.55, 'Ultra-Regular', int(h * 0.42), GLOW, 'mm', stroke=4)


def hide_peek(im, x, y, h, flip=False):
    """the Hidebehind as a black silhouette leaning out from behind an edge, its two green eyes lit"""
    s = shot('hidebehind')
    if s is None:
        return
    w = int(s.width * h / s.height)
    s = s.resize((w, h), Image.LANCZOS)
    a = s.getchannel('A').point(lambda v: 255 if v > 100 else 0)
    sil = Image.new('RGBA', s.size, (8, 10, 12, 255))
    sil.putalpha(a)
    if flip:
        sil = sil.transpose(Image.FLIP_LEFT_RIGHT)
    im.alpha_composite(sil, (int(x - w / 2), int(y)))


# ------------------------------------------------------------------ the header card (the stand's display card)
def banner():
    W, H = 1280, 1120
    im = night('jake_shore', W, H, fx=0.5, fy=0.42, moon=(0.335, 0.075), mist=(0.48, 0.62), blur=1.2, seed=11)
    # a darker vignette so the type reads
    vg = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(vg).rectangle((0, 0, W, H), fill=(4, 6, 14, 0))
    arr = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    v = np.clip((np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.45) / (H * 0.6)) ** 2) - 0.55) * 1.6, 0, 1)
    arr[:, :, 3] = (v * 170).astype(np.uint8)
    arr[:, :, 0:3] = (4, 6, 14)
    im.alpha_composite(Image.fromarray(arr))
    fireflies(im, (40, 520, 1240, 820), 26, seed=4)
    # the hero, big, on the left; the Squonk weeping behind him; Nessie rising on the right
    figure(im, 'nessie', 1110, 800, 300, rim=0.8)
    figure(im, 'squonk', 400, 760, 250, rim=0.8)
    figure(im, 'hodag', 235, 840, 400, rim=0.9)
    # the title, upper right (its toys sit on it)
    th = title(im, 470, 26, 790)
    # the series tab, top left
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((16, 16, 300, 66), radius=8, fill=INK)
    text(im, 'BUSHED BOBBLERS', 158, 30, 'BarlowCondensed-Black', 30, MUST, 'mt')
    d.rounded_rectangle((16, 70, 196, 106), radius=8, fill=EMBER, outline=INK, width=3)
    text(im, 'SERIES 2', 106, 88, 'BarlowCondensed-Black', 28, WHITE, 'mm')
    # the shout by the hero's head
    text(im, 'BOING!', 30, 150, 'Ultra-Regular', 54, MUST, stroke=4, shadow=5)
    # the tagline under the title
    ty = 26 + th + 14
    text(im, 'THE CRYPTIDS OF KETTLE LAKE,', 865, ty, 'BarlowCondensed-Black', 50, WHITE, 'mt', stroke=4, shadow=4, maxw=760)
    text(im, 'AND EVERY ONE OF THEM DOES SOMETHING!', 865, ty + 54, 'BarlowCondensed-Black', 42, MUST, 'mt', stroke=4, shadow=4, maxw=760)
    # the price coin and its ticket, the 9 + 1 badge
    t2 = ty + 112
    coin(im, 560, t2 + 62, 62)
    ticket(im, 632, t2 + 28, 66)
    burst(im, 800, t2 + 60, 64, '9+1', 'TYPES', fill=WHITE)
    s = shot('hidebehind')
    if s:
        hd = s.crop((0, 0, s.width, int(s.height * 0.62)))
        hd = hd.resize((64, max(1, int(64 * hd.height / hd.width))), Image.LANCZOS)
        a = hd.getchannel('A').point(lambda v: 255 if v > 100 else 0)
        hs = Image.new('RGBA', hd.size, INK + (255,))
        hs.putalpha(a)
        im.alpha_composite(hs, (870, t2 + 4))
    text(im, '+ 1 SECRET', 940, t2 + 76, 'BarlowCondensed-Black', 30, GLOW, 'lt', stroke=3)
    text(im, 'IT GLOWS!', 940, t2 + 108, 'BarlowCondensed-Black', 24, WHITE, 'lt', stroke=3)
    # feature callouts
    t3 = t2 + 150
    callout(im, 'FLICK IT: IT NODS, THROWS, WAGS, SPINS!', 520, t3, 30, tilt=1.5)
    callout(im, 'HAND-PAINTED VINYL · 10 CM', 600, t3 + 58, 28, fill=MUST, tilt=-1.0)
    # the line-up on its ledge, then the cream strip
    d = ImageDraw.Draw(im)
    d.rectangle((0, 922, W, 946), fill=(52, 36, 24))
    d.line((0, 922, W, 922), fill=(120, 90, 58), width=3)
    lineup(im, 8, W - 8, 926, 150, 928, 26)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 958, W, H), fill=CREAM)
    d.line((0, 958, W, 958), fill=INK, width=4)
    checklist(im, 14, 970, 2, 250, 28, 22)
    d.line((520, 972, 520, H - 12), fill=GREY, width=2)
    small_print(im, 534, 972, 250, ['WARNING: SMALL PARTS.', 'NOT FOR CHILDREN UNDER 3.', 'ATTENTION : PETITES PIÈCES.', 'PVC · ABS · ABOUT 10 CM.',
                                    'ONE FIGURE PER BOX.'], 22)
    age_mark(im, 838, 1036, 46)
    d.line((900, 972, 900, H - 12), fill=GREY, width=2)
    maker(im, 914, 976, 48)
    barcode(im, 960, 1040, 42, 2)
    return im.convert('RGB')


# ------------------------------------------------------------------ the box faces (512 x 750)
FW, FH = 512, 750


def face_front():
    im = night('jake_dusk', FW, FH, fx=0.4, fy=0.5, moon=(0.78, 0.1), mist=(0.42, 0.56), seed=21)
    sh = np.zeros((FH, FW, 4), np.uint8)
    sh[:, :, 3] = (np.clip((np.arange(FH) - 470) / 280, 0, 1) * 170).astype(np.uint8)[:, None]
    sh[:, :, 0:3] = (6, 10, 16)
    im.alpha_composite(Image.fromarray(sh))
    fireflies(im, (20, 330, 490, 560), 10, seed=8)
    th = title(im, 18, 14, 476, ink=4)
    figure(im, 'teakettler', 390, 640, 190, rim=0.9)
    figure(im, 'hodag', 200, 660, 300, rim=0.9)
    coin(im, 438, 34 + th + 46, 40)
    text(im, 'THE CRYPTIDS OF', 18, 352, 'Ultra-Regular', 34, WHITE, stroke=3, shadow=3, maxw=300)
    text(im, 'KETTLE LAKE!', 18, 392, 'Ultra-Regular', 40, MUST, stroke=3, shadow=3, maxw=300)
    text(im, 'EVERY ONE DOES SOMETHING!', 256, 678, 'BarlowCondensed-Black', 30, WHITE, 'mm', stroke=3)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 698, FW, FH), fill=INK)
    d.line((0, 698, FW, 698), fill=EMBER, width=4)
    text(im, 'BLIND BOX · BOÎTE MYSTÈRE', 256, 712, 'BarlowCondensed-Black', 22, WHITE, 'mt')
    text(im, 'BOBBLERS SERIES 2 · 9 TYPES + 1 SECRET', 256, 732, 'BarlowCondensed-Bold', 17, MUST, 'mt', maxw=490)
    return im


def face_right():
    im = night('doe_clouds', FW, FH, fx=0.5, fy=0.45, moon=(0.2, 0.08), stars=True, seed=31)
    im.alpha_composite(Image.new('RGBA', (FW, FH), (10, 16, 30, 90)))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, FW, 70), fill=SPRUCE)
    d.line((0, 70, FW, 70), fill=GOLD, width=3)
    text(im, 'COLLECT ALL 10!', 256, 8, 'Ultra-Regular', 34, WHITE, 'mt', stroke=2, maxw=480)
    text(im, 'COLLECTIONNEZ LES 10 !', 256, 48, 'BarlowCondensed-Bold', 17, MUST, 'mt')
    tiles = []
    for i, (fid, nm, gim, r) in enumerate(SERIES):
        if i < 9:
            c, rr = i % 3, i // 3
            x0, y0 = 10 + c * 166, 80 + rr * 160
        else:
            x0, y0 = 176, 560
        tiles.append((fid, nm, gim, r, x0, y0))
        d.rounded_rectangle((x0, y0, x0 + 158, y0 + 152 if i < 9 else y0 + 182), radius=8, fill=WHITE if r != 's' else (16, 18, 20), outline=INK, width=3)
        d.rounded_rectangle((x0 + 3, y0 + 3, x0 + 155, y0 + 26), radius=6, fill=RAR[r] if r != 's' else (40, 70, 40))
        text(im, f'{i + 1:02d}', x0 + 8, y0 + 14, 'BarlowCondensed-Black', 20, WHITE if r != 's' else GLOW, 'lm')
        text(im, nm if r != 's' else '? ? ?', x0 + 152, y0 + 14, 'BarlowCondensed-Black', 18, WHITE if r != 's' else GLOW, 'rm', maxw=118)
        text(im, gim, x0 + 79, y0 + (140 if i < 9 else 170), 'BarlowCondensed-ExtraBold', 16, INK if r != 's' else GLOW, 'mm', maxw=150)
    for fid, nm, gim, r, x0, y0 in tiles:
        figure(im, fid, x0 + 79, y0 + (128 if r != 's' else 156), 96 if r != 's' else 122, secret=(r == 's'), shadow=True)
    fid, nm, gim, r, x0, y0 = tiles[-1]
    text(im, '?', x0 + 79, y0 + 84, 'Ultra-Regular', 60, GLOW, 'mm', stroke=4)
    text(im, '1 IN 50', x0 - 90, y0 + 70, 'Ultra-Regular', 30, MUST, 'mm', stroke=3)
    text(im, 'IT GLOWS', x0 + 250, y0 + 70, 'Ultra-Regular', 26, GLOW, 'mm', stroke=3)
    return im


def face_back():
    im = Image.new('RGBA', (FW, FH), CREAM + (255,))
    band = night('jake_lilies', FW, 170, fx=0.5, fy=0.5, stars=False, moon=(0.9, 0.2), seed=41, bright=1.3)
    im.alpha_composite(band, (0, 0))
    title(im, 70, 12, 372, ink=4)
    d = ImageDraw.Draw(im)
    d.line((0, 170, FW, 170), fill=INK, width=3)
    text(im, "WHAT'S INSIDE · CONTENU", 16, 182, 'BarlowCondensed-Black', 26, INK)
    for i, (fid, nm, gim, r) in enumerate(SERIES):
        y = 218 + i * 27
        d.rectangle((16, y + 3, 32, y + 19), fill=WHITE, outline=INK, width=2)
        d.rounded_rectangle((40, y + 1, 72, y + 21), radius=4, fill=RAR[r])
        text(im, f'{i + 1:02d}', 56, y + 11, 'BarlowCondensed-Black', 17, WHITE if r != 's' else GLOW, 'mm')
        text(im, nm if r != 's' else '? ? ?  THE SECRET ONE', 80, y + 11, 'BarlowCondensed-ExtraBold', 19, INK, 'lm', maxw=230)
        text(im, gim if r != 's' else 'GLOWS IN THE DARK', 496, y + 11, 'BarlowCondensed-Bold', 18, GREY, 'rm', maxw=170)
    y = 218 + 10 * 27 + 6
    d.line((16, y, 496, y), fill=GREY, width=2)
    for k, (col, lab) in enumerate(((RAR['c'], 'COMMON'), (RAR['u'], 'UNCOMMON'), (RAR['r'], 'RARE'), (INK, 'SECRET 1:50'))):
        x = 16 + k * 122
        d.rectangle((x, y + 10, x + 14, y + 24), fill=col)
        text(im, lab, x + 20, y + 17, 'BarlowCondensed-Bold', 17, INK, 'lm')
    y += 40
    for t in ('EVERY FIGURE HAS A GIMMICK: FLICK IT.', 'HAND-PAINTED VINYL ON A LACQUERED PLINTH, ABOUT 10 CM.', 'ONE FIGURE PER BOX, IN A FOIL BAG.',
              'CHAQUE FIGURINE BOUGE : DONNEZ-LUI UNE CHIQUENAUDE.'):
        d.ellipse((18, y + 6, 26, y + 14), fill=EMBER)
        text(im, t, 34, y + 10, 'Barlow-SemiBold', 17, INK, 'lm', maxw=462)
        y += 26
    d.rectangle((0, 640, FW, FH), fill=WHITE)
    d.line((0, 640, FW, 640), fill=INK, width=3)
    small_print(im, 12, 650, 250, ['WARNING: SMALL PARTS. NOT FOR CHILDREN', 'UNDER 3. ATTENTION : PETITES PIÈCES.', 'PVC / ABS. COLOURS MAY VARY.'], 15)
    maker(im, 12, 716, 26, compact=True)  # (the maker mark says Kettle Lake: a fourth small-print line ran into it)
    age_mark(im, 300, 690, 30)
    barcode(im, 350, 660, 44, 1)
    return im


def face_left():
    im = night('jake_shore', FW, FH, fx=0.78, fy=0.45, moon=(0.82, 0.12), mist=(0.5, 0.62), seed=51, blur=0.8)
    im.alpha_composite(Image.new('RGBA', (FW, FH), (6, 10, 20, 60)))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, FW, 58), fill=EMBER)
    d.line((0, 58, FW, 58), fill=INK, width=4)
    text(im, 'FEARSOME CRITTERS', 256, 29, 'Ultra-Regular', 34, WHITE, 'mm', stroke=2, maxw=490)
    x = 18
    callout(im, 'IT NODS! IT THROWS!', x, 80, 24, fill=MUST)
    callout(im, 'IT WAGS! IT SPINS!', x, 126, 24)
    callout(im, 'IT POPS UP OUT OF THE SNOW!', x, 172, 22)
    callout(im, 'HAND-PAINTED VINYL', x, 216, 22, fill=MUST)
    text(im, '1 IN 50:', 18, 290, 'Ultra-Regular', 40, MUST, stroke=3, shadow=3)
    text(im, 'THE ONE', 18, 340, 'Ultra-Regular', 34, WHITE, stroke=3, shadow=3)
    text(im, 'BEHIND', 18, 382, 'Ultra-Regular', 34, WHITE, stroke=3, shadow=3)
    text(im, 'THE TREE.', 18, 424, 'Ultra-Regular', 34, GLOW, stroke=3, shadow=3)
    coin(im, 446, 118, 46)
    figure(im, 'hidebehind', 384, 700, 330, secret=True, glow=True)
    figure(im, 'squonk', 130, 712, 200, rim=0.9)
    text(im, '?', 372, 470, 'Ultra-Regular', 110, GLOW, 'mm', stroke=5)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 714, FW, FH), fill=INK)
    text(im, 'SÉRIE 2 · SERIES 2 · BUSHED BOBBLERS', 256, 732, 'BarlowCondensed-Black', 20, MUST, 'mm')
    return im


def face_lid(n=264):
    im = night('jake_dusk', n, n, fx=0.5, fy=0.4, moon=(0.85, 0.15), seed=61)
    im.alpha_composite(Image.new('RGBA', (n, n), (8, 12, 22, 70)))
    title(im, 14, 18, n - 28, ink=3)
    d = ImageDraw.Draw(im)
    h = n // 2
    for x in range(8, n - 8, 12):
        d.line((x, h + 40, x + 6, h + 40), fill=CREAM, width=2)
    text(im, 'OPEN HERE · OUVRIR ICI', h, h + 54, 'BarlowCondensed-Black', 18, MUST, 'mt')
    ImageDraw.Draw(im).polygon([(h - 8, h + 80), (h + 8, h + 80), (h, h + 92)], fill=MUST)  # the arrow (drawn, not a glyph)
    return im


def face_bottom(n=264):
    im = Image.new('RGBA', (n, n), CREAM + (255,))
    small_print(im, 10, 12, n - 20, ['FEARSOME CRITTERS · BOBBLERS SERIES 2', 'SMALL PARTS. AGES 3 AND UP.', 'PETITES PIÈCES. 3 ANS ET +.'], 15)
    age_mark(im, 40, 104, 26)
    maker(im, 80, 84, 30, compact=True)
    barcode(im, 50, 160, 50, 1)
    return im


def atlas():
    A = Image.new('RGBA', (2048, 1024), CREAM + (255,))
    for i, f in enumerate((face_front, face_right, face_back, face_left)):
        A.alpha_composite(f(), (i * 512, 0))
    A.alpha_composite(face_lid(), (0, 760))
    A.alpha_composite(face_bottom(), (272, 760))
    return A.convert('RGB')


# ------------------------------------------------------------------ the stand's front apron (1024 x 1024)
def apron():
    N = 1024
    im = night('jake_dusk', N, N, fx=0.5, fy=0.5, moon=(0.84, 0.12), mist=(0.4, 0.55), seed=71)
    im.alpha_composite(Image.new('RGBA', (N, N), (6, 10, 18, 60)))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, N, 110), fill=SPRUCE)
    d.line((0, 110, N, 110), fill=GOLD, width=6)
    text(im, 'BLIND BOXES · BOÎTES MYSTÈRE', 512, 55, 'BarlowCondensed-Black', 62, CREAM, 'mm', maxw=980)
    th = title(im, 60, 150, 904, ink=6)
    fireflies(im, (40, 560, 980, 860), 18, seed=7)
    y = 150 + th + 30
    for k, (fid, hh) in enumerate((('agropelter', 300), ('hound', 260), ('gouger', 280), ('wasset', 240))):
        figure(im, fid, 150 + k * 240, 930, hh, rim=0.9)
    coin(im, 880, y + 70, 80)
    callout(im, 'FLICK THEM!', 70, y + 20, 48, fill=MUST, tilt=3)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 944, N, N), fill=INK)
    d.line((0, 944, N, 944), fill=EMBER, width=6)
    text(im, 'BUSHED BOBBLERS · SERIES 2 · 9 TYPES + 1 SECRET', 512, 984, 'BarlowCondensed-Black', 40, MUST, 'mm', maxw=980)
    return im.convert('RGB')


if __name__ == '__main__':
    os.makedirs(BUILD, exist_ok=True)
    b = banner()
    a = atlas()
    p = apron()
    for im, n in ((b, 'banner'), (a, 'box_print'), (p, 'apron')):
        im.save(os.path.join(BUILD, n + '.png'))
        im.save(os.path.join(BUILD, n + '.jpg'), quality=90)  # (what the game's glb carries)
    print('banner', b.size, 'box_print', a.size, 'apron', p.size)
