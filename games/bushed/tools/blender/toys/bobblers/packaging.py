"""r12-snacks (UPDATE 1): the BUSHED BOBBLERS series-1 blind-box print, redone as a small-batch general-store box.

Kraft board printed in two muted inks (pine and a faded red) plus ink black, an oatmeal paper label glued on the front,
the Algonquin photos pulled as flat-ink screen prints, rubber stamps, Pruneau's price sticker, and every word in
high-resolution pixel type (src/places/packaging/tools/pxtype.py: Jacquard 24, Jersey 10 / 15 / 25, Jacquarda Bastarda 9,
Micro 5; SIL OFL 1.1), set on whole texels of the final image so it stays hard. No bursts, coins, callouts or glows.
The pages are painted with the snack aisle's print kit (handmade.py over pk.Canvas) at 4x and box-reduced.

The figures are the toy renders in _build/bobblers/shots/<id>.png (shots.py; the toy2 worker owns the figure
geometry and its final renders): drop new renders there and run this again. The secret one prints as an ink silhouette.

Photos: CC0 (public domain dedication), W. Bayer, Algonquin Provincial Park, Ontario (Flickr 76319087@N08,
photos 23946186058 and 23946188588), in ./photos (CREDITS.md).

    python3 tools/blender/toys/bobblers/packaging.py
      -> _build/bobblers/box_print.png   the box atlas, 2048 x 1024: four sides 512 x 750 (front, right, back, left)
                                        across the top, the lid and the bottom (264 x 264) below
         _build/bobblers/banner.png      the counter's display card, 640 x 560 (25 cm wide on its easel)
    then: blender -b -P tools/blender/toys/bobblers/assemble.py   (bobble.glb)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', '..', 'src', 'places', 'packaging', 'tools'))
import pxtype as PX  # noqa: E402
from handmade import PAL, label, frame, rule, stamp, price, upc, perforation, screenprint  # noqa: E402
from snackkit import SC, jet, mobius  # noqa: E402

BUILD = os.path.join(HERE, '..', '_build', 'bobblers')
SHOTS = os.path.join(BUILD, 'shots')
PHOTO = {k: os.path.join(HERE, 'photos', f'algonquin_{k}.jpg') for k in ('lake', 'canoes')}

# id, name, job (fr · en), rarity: c common, u uncommon, r rare, s secret (series.ts: weights 17/10/5/2 = 1 in 50)
SERIES = [('gerard', 'Gérard', 'Épicier · storekeeper', 'c'), ('odile', 'Odile', 'À la caisse · at the till', 'c'),
          ('doug', 'Doug', 'Papa campeur · camping dad', 'c'), ('jojo', 'Jojo', '9 ans 3/4 · age 9 3/4', 'c'),
          ('lucien', 'Lucien', 'Cuistot · camp cook', 'u'), ('hollis', 'Hollis', 'Ancien · old-timer', 'u'),
          ('esko', 'Esko', 'Trappeur · trapper', 'r'), ('megan', 'Megan', 'Garde-parc · park ranger', 'r'),
          ('bigfoot', '???', '1 sur 50 · 1 in 50', 's')]
INK, PINE, RED, OCHRE, SLATE = PAL['ink'], PAL['pine'], PAL['red'], PAL['ochre'], PAL['slate']
RAR = {'c': PAL['moss'], 'u': PAL['slate'], 'r': PAL['red'], 's': PAL['ochre']}
KRAFT = PAL['kraft']
MAKER = ('Pruneau Novelty Co.', '1, rue Principale', 'Kettle Lake (Ontario) P0L 1X0')


# ------------------------------------------------------------------ pages: a print canvas whose texel is one final pixel
def page(w_mm, px_w, px_h, bg=KRAFT, sub='board', seed=1):
    """an SC canvas w_mm wide that box-reduces 4:1 to px_w x px_h (pxtype's texel = one final pixel)"""
    dpm = 2.0 * px_w / w_mm
    c = SC(w_mm, 2.0 * px_h / dpm, dpm, bg, sub, seed=seed)
    assert (c.W, c.H) == (4 * px_w, 4 * px_h), (c.W, c.H)
    return c


def done(c, px_w, px_h):
    return c.col.resize((px_w, px_h), Image.BOX)


_shots = {}


def shot(fid):
    if fid in _shots:
        return _shots[fid]
    p = os.path.join(SHOTS, f'{fid}.png')
    im = None
    if os.path.exists(p):
        im = Image.open(p).convert('RGBA')
        bb = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
        im = im.crop(bb) if bb else im
    _shots[fid] = im
    return im


def fig(c, fid, cx, base, h, secret=False, sat=0.82, shadow=0.22, ink=INK):
    """a toy render standing at (cx, base) mm, h mm tall, a little muted to sit with the inks; secret: an ink silhouette
    pulled like the rest of the print (patchy at the edges). Returns its box (mm) or None."""
    s = shot(fid)
    if s is None:
        return None
    H = max(1, int(c.p(h)))
    W = max(1, int(round(s.width * H / s.height)))
    s = s.resize((W, H), Image.LANCZOS)
    x0, y0 = int(c.p(cx) - W / 2), int(c.p(base) - H)
    a = s.getchannel('A')
    if shadow:  # the contact shadow of a toy on a table, flat and soft
        sh = Image.new('L', (int(W * 1.1), max(2, int(H * 0.06))), 0)
        ImageDraw.Draw(sh).ellipse((0, 0, sh.width - 1, sh.height - 1), fill=int(255 * shadow))
        c.col.paste(PX.pk.hexc(INK), (int(c.p(cx) - sh.width / 2), int(c.p(base) - sh.height * 0.6)), sh)
    if secret:
        m = a.point(lambda v: 255 if v > 110 else 0)
        c.col.paste(PX.pk.hexc(ink), (x0, y0), m)
    else:
        rgb = ImageEnhance.Color(s.convert('RGB')).enhance(sat)
        c.col.paste(rgb, (x0, y0), a)
        c.rough.paste(150, (x0, y0), a)
    return (cx - W / c.s / 2, base - h, cx + W / c.s / 2, base)


def lake(c, x, y, w, h, focus=(0.45, 0.55), seed=9):
    """the Algonquin lake pulled in four flat inks on whatever stock is under it"""
    im = Image.open(PHOTO['lake']).convert('RGB')
    sky = lambda r, g, b, l: (b > r + 0.12) & (l > 0.5)
    grass = lambda r, g, b, l: (r > b + 0.1) & (l > 0.3) & (l < 0.85)
    forest = lambda r, g, b, l: (g > b - 0.02) & (l < 0.42)
    water = lambda r, g, b, l: (b > r + 0.06) & (l < 0.5)
    dark = lambda r, g, b, l: l < 0.12
    screenprint(c, im, x, y, w, h, [(PAL['slate_l'], sky), (OCHRE, grass), (PINE, forest), (SLATE, water), (INK, dark)],
                focus=focus, seed=seed)


def canoes(c, x, y, w, h, focus=(0.5, 0.5), seed=12):
    """the three canoes on the shore, close, in four flat inks: ochre hulls and dry grass, slate water, pine shade"""
    im = Image.open(PHOTO['canoes']).convert('RGB')
    hull = lambda r, g, b, l: (r > b + 0.12) & (r >= g - 0.02) & (l > 0.42)
    water = lambda r, g, b, l: (b > r + 0.05) & (l < 0.62)
    shade = lambda r, g, b, l: l < 0.34
    dark = lambda r, g, b, l: l < 0.12
    screenprint(c, im, x, y, w, h, [(OCHRE, hull), (SLATE, water), (PINE, shade), (INK, dark)], box=(0.02, 0.42, 0.78, 0.97),
                focus=focus, seed=seed, smooth=0.8)


def age_mark(c, cx, cy, r=3.2, color=INK):
    g = PX.tex_mm(c)
    c.ellipse(cx, cy, r, r, outline=color, width=g * 1.2)
    PX.put(c, cx, cy - 0.3, '3+', 'je10', 1, color, 'mm')


def maker(c, x, y, w, color=INK, q=1):
    g = PX.tex_mm(c)
    n, a1, a2 = MAKER
    y = PX.para(c, x, y, w, n, 'bast9', q, color, lh=14) + 3 * g * q
    for ln in (a1, a2, 'Fabriqué au Canada · Made in Canada'):
        y = PX.para(c, x, y, w, ln, 'micro', q, color, lh=8) + 3 * g * q
    return y


def wear(c, amt=0.45):
    c.finish(grain=0.55, mottle=0.35, fade=0.05)
    c.wear_edges(amt=amt, width=1.6)


# ------------------------------------------------------------------ the box faces (75 x 110 mm on 512 x 750)
FW, FH, BW = 512, 750, 75.0


def face_front():
    c = page(BW, FW, FH, seed=11)
    g = PX.tex_mm(c)
    W, H = c.w_mm, c.h_mm
    PX.put(c, W / 2, 3.2, 'Pruneau Novelty Co. · Kettle Lake', 'bast9', 2, INK, 'mt', maxw=W - 6)
    # the label, glued on a touch off square (its edges only: the type sits on the grid)
    label(c, 4.5, 8, W - 9, 77, seed=21)
    frame(c, 6.2, 9.7, W - 12.4, 73.6, PINE, t=1, double=2)
    PX.put(c, W / 2, 12.6, 'Bushed', 'je15', 2, RED, 'mt')
    PX.put(c, W / 2, 18.8, 'Bobblers', 'jq24', 3, INK, 'mt', under=(1, 1, RED))
    # the lake, and the two of them in front of it
    lake(c, 9.5, 33, W - 19, 31)
    frame(c, 9.5 - g, 33 - g, W - 19 + 2 * g, 31 + 2 * g, INK)
    fig(c, 'jojo', 50, 62.8, 19)
    fig(c, 'gerard', 28, 63.6, 28)
    PX.put(c, W / 2, 67.4, 'Têtes branlantes · Bobbleheads', 'je10', 2, INK, 'mt', maxw=W - 14)
    PX.put(c, W / 2, 73.4, 'Série 1 · Series 1', 'je10', 2, PINE, 'mt')
    # below the label: the stamp, the price
    stamp(c, 5, 88.5, [('BOÎTE MYSTÈRE', 'je10', 2), ('blind box', 'je10', 2)], RED, anchor='lt', seed=4, amt=0.7)
    price(c, W - 5, 88.5, '$6.00', anchor='rt')
    PX.put(c, W / 2, 104.4, 'Une figurine par boîte · One figure per box', 'micro', 2, INK, 'mt', maxw=W - 6)
    wear(c)
    return done(c, FW, FH)


def face_right():
    """the checklist: nine little cards glued on, each with its figure"""
    c = page(BW, FW, FH, seed=12)
    W = c.w_mm
    PX.put(c, W / 2, 3.4, '9 à collectionner', 'je15', 2, INK, 'mt')
    PX.put(c, W / 2, 9.6, '9 to collect', 'je10', 2, PINE, 'mt')
    cw, ch, gap = 21.4, 27.2, 1.9
    x0 = (W - 3 * cw - 2 * gap) / 2
    for i, (fid, nm, job, r) in enumerate(SERIES):
        x, y = x0 + (i % 3) * (cw + gap), 16.4 + (i // 3) * (ch + gap)
        sec = r == 's'
        label(c, x, y, cw, ch, paper=PAL['kraft_d'] if sec else PAL['oat'], seed=40 + i, lift=0.25)
        PX.put(c, x + 1.6, y + 1.6, f'{i + 1:02d}', 'micro', 2, RAR[r], 'lt')
        fig(c, fid, x + cw / 2, y + ch - 5.6, 18.5, secret=sec, shadow=0 if sec else 0.18)
        PX.put(c, x + cw / 2, y + ch - 4.0, nm, 'je10', 2, INK, 'mt', maxw=cw - 1)
        if sec:
            PX.put(c, x + cw / 2 + 4.5, y + 6.5, '?', 'je25', 2, PAL['oat'], 'mt')
    yy = 16.4 + 3 * (ch + gap) + 0.6
    PX.put(c, W / 2, yy, '1 secrète sur 50 · 1 secret in 50', 'micro', 2, INK, 'mt', maxw=W - 6)
    wear(c)
    return done(c, FW, FH)


def face_back():
    c = page(BW, FW, FH, seed=13)
    g = PX.tex_mm(c)
    W, H = c.w_mm, c.h_mm
    label(c, 4, 4, W - 8, 74, seed=23)
    x = 7.0
    PX.put(c, x, 7.2, "Contenu · What's inside", 'je10', 2, PINE, 'lt')
    rule(c, x, 11.4, W - 2 * x, PINE, 1)
    for i, (fid, nm, job, r) in enumerate(SERIES):
        y = 13.4 + i * 4.6
        frame(c, x, y, 2.6, 2.6, INK)  # the tick box
        PX.put(c, x + 4.0, y + 0.4, f'{i + 1:02d}', 'micro', 2, RAR[r], 'lt')
        PX.put(c, x + 8.4, y + 0.0, nm if r != 's' else 'Secret', 'je10', 2, INK, 'lt')
        PX.put(c, x + 25.5, y + 0.8, job, 'je10', 1, INK, 'lt', maxw=W - x - 25.5 - 3)
    y = 13.4 + 9 * 4.6 + 0.6
    rule(c, x, y, W - 2 * x, PINE, 1)
    for k, (r, lab) in enumerate((('c', 'commun'), ('u', 'peu commun'), ('r', 'rare'), ('s', 'secrète'))):
        xx = x + k * 15.4
        c.rect(PX.snap(c, xx), PX.snap(c, y + 1.8), 6 * g, 6 * g, fill=RAR[r])
        PX.put(c, xx + 1.4, y + 1.8, lab, 'micro', 2, INK, 'lt', maxw=13.6)
    y += 5.6
    y = PX.para(c, x, y, W - 2 * x, "Une tête sur ressort : une chiquenaude, elle hoche. Vinyle peint à la main, 10 cm.", 'je10', 1, INK) + 1.0
    PX.para(c, x, y, W - 2 * x, 'A head on a spring: flick it and it nods. Hand-painted vinyl, 10 cm.', 'je10', 1, INK)
    # below the label, on the kraft: the warning, the maker, the code
    y = 80.6
    y = PX.para(c, 5, y, 40, "ATTENTION : petites pièces. Ne convient pas aux enfants de moins de 3 ans.", 'micro', 2, INK, lh=8) + 1.0
    PX.para(c, 5, y, 40, 'WARNING: small parts. Not for children under 3.', 'micro', 2, INK, lh=8)
    age_mark(c, W - 9, 85.0)
    maker(c, 5, 94.2, 42, q=2)
    label(c, W - 26.5, 92.6, 22, 14.2, paper=PAL['white'], seed=29, lift=0.2)
    upc(c, W - 15.5, 94.0, '06253901109', h=8.6, anchor='m')
    jet(c, W - 15.5, 107.2, 'L1967 08:14', 1.6, anchor='mt', seed=5)
    mobius(c, W - 21, 84.4, 2.6, PINE)
    PX.put(c, W - 21, 88.0, 'Carton', 'micro', 2, PINE, 'mt')
    wear(c)
    return done(c, FW, FH)


def face_left():
    """the secret: who is it?"""
    c = page(BW, FW, FH, seed=14)
    g = PX.tex_mm(c)
    W, H = c.w_mm, c.h_mm
    canoes(c, 4, 4, W - 8, 32)
    frame(c, 4 - g, 4 - g, W - 8 + 2 * g, 32 + 2 * g, INK)
    PX.put(c, W / 2, 40.4, 'La secrète', 'jq12', 2, INK, 'mt')
    PX.put(c, W / 2, 47.4, 'The secret one', 'je10', 2, PINE, 'mt')
    fig(c, 'bigfoot', 26, 98, 44, secret=True, shadow=0)
    PX.put(c, 53, 58, '?', 'je25', 3, PAL['oat'], 'mt')
    PX.put(c, 53, 77.5, '1 sur 50', 'je15', 2, INK, 'mt')
    PX.put(c, 53, 83.5, '1 in 50', 'je15', 2, INK, 'mt')
    rule(c, 4, 99.6, W - 8, PINE, 1)
    PX.put(c, W / 2, 102.4, 'Série 1 · Series 1', 'je10', 2, PINE, 'mt')
    wear(c)
    return done(c, FW, FH)


def face_lid(n=264):
    c = page(BW, n, n, seed=15)
    g = PX.tex_mm(c)
    W = c.w_mm
    PX.put(c, W / 2, 6, 'Bushed', 'je10', 2, RED, 'mt')
    PX.put(c, W / 2, 13.5, 'Bobblers', 'jq24', 1, INK, 'mt', under=(1, 1, RED))
    PX.put(c, W / 2, 25.5, 'Série 1 · Series 1', 'je10', 1, PINE, 'mt')
    perforation(c, 5, W - 5, 52, INK)
    PX.put(c, W / 2, 55.5, 'Ouvrir ici · Open here', 'je10', 1, RED, 'mt')
    c.poly([(W / 2 - 2.2, 63), (W / 2 + 2.2, 63), (W / 2, 66.2)], fill=RED)
    wear(c, 0.35)
    # assemble.py maps this square's top edge to the lid's hinge (the back): the name reads from the front of the box
    # and the tear line sits at the front edge, where the flap opens
    return done(c, n, n)


def face_bottom(n=264):
    c = page(BW, n, n, seed=16)
    W = c.w_mm
    y = PX.para(c, 5, 5, W - 26, 'Bushed Bobblers', 'je10', 1, INK) + 1.6
    PX.para(c, 5, y, W - 26, "Petites pièces. 3 ans et plus. Small parts. Ages 3 and up.", 'micro', 1, INK, lh=8)
    age_mark(c, W - 11, 9, 4.2)
    label(c, W - 41, 24, 36, 18, paper=PAL['white'], seed=31, lift=0.2)
    upc(c, W - 23, 25.8, '06253901109', h=11, anchor='m')
    jet(c, 5, 31, 'L1967 08:14', 2.2, anchor='lt', seed=8)
    maker(c, 5, 50, W - 10)
    wear(c, 0.35)
    return done(c, n, n)


# ------------------------------------------------------------------ the counter's display card (250 mm on 640 x 560)
def banner():
    W0, PXW, PXH = 250.0, 640, 560
    c = page(W0, PXW, PXH, seed=17)
    g = PX.tex_mm(c)
    W, H = c.w_mm, c.h_mm
    label(c, 6, 6, W - 12, H - 12, seed=27)
    frame(c, 9, 9, W - 18, H - 18, PINE, t=1, double=2)
    PX.put(c, W / 2, 15, 'Bushed Bobblers', 'jq24', 2, INK, 'mt', under=(1, 1, RED))
    PX.put(c, W / 2, 39.5, 'Têtes branlantes · Bobbleheads', 'je10', 2, PINE, 'mt')
    # the lake and the nine of them along its shore
    bx, by, bw, bh = 16, 50, W - 32, 104
    lake(c, bx, by, bw, bh, focus=(0.5, 0.5), seed=14)
    frame(c, bx - g, by - g, bw + 2 * g, bh + 2 * g, INK)
    step = bw / 9
    for i, (fid, nm, job, r) in enumerate(SERIES):
        cx = bx + step * (i + 0.5)
        bb = fig(c, fid, cx, by + bh - 4, 46 if r != 's' else 50, secret=(r == 's'), ink=OCHRE if r == 's' else INK)
        PX.put(c, cx, by + bh + 3, f'{i + 1:02d}', 'je10', 1, RAR[r], 'mt')
        if r == 's' and bb:
            PX.put(c, cx, bb[1] + 9, '?', 'je25', 1, INK, 'mt')
    # the price, the series, the maker
    y = by + bh + 11
    PX.put(c, 18, y, 'Série 1 · Series 1', 'je15', 1, PINE, 'lt')
    PX.put(c, 18, y + 10, '9 à collectionner · 9 to collect', 'je10', 1, INK, 'lt')
    PX.put(c, 18, y + 16, '1 secrète sur 50 · 1 secret in 50', 'je10', 1, INK, 'lt')
    stamp(c, W - 18, y - 1, [('6 $', 'je25', 1), ('la boîte · a box', 'je10', 1)], RED, anchor='rt', seed=6, amt=0.7)
    PX.put(c, W / 2, H - 21, 'Pruneau Novelty Co. · Kettle Lake (Ontario)', 'bast9', 1, INK, 'mt')
    PX.put(c, W / 2, H - 15.5, 'Petites pièces, 3 ans et plus · Small parts, ages 3 and up', 'micro', 1, INK, 'mt')
    wear(c, 0.5)
    return done(c, PXW, PXH)


def atlas():
    A = Image.new('RGB', (2048, 1024), PX.pk.hexc(KRAFT))
    for i, f in enumerate((face_front, face_right, face_back, face_left)):
        A.paste(f(), (i * 512, 0))
    A.paste(face_lid(), (0, 760))
    A.paste(face_bottom(), (272, 760))
    return A


if __name__ == '__main__':
    if '--out' in sys.argv:  # a preview somewhere else (the build's files are what assemble.py packs)
        BUILD = sys.argv[sys.argv.index('--out') + 1]
    os.makedirs(BUILD, exist_ok=True)
    missing = [fid for fid, *_ in SERIES if shot(fid) is None]
    if missing:
        print('no render for', missing, '(shots.py): those cards print without a figure')
    b = banner()
    b.save(os.path.join(BUILD, 'banner.png'))
    a = atlas()
    a.save(os.path.join(BUILD, 'box_print.png'))
    print('banner', b.size, 'box_print', a.size)
