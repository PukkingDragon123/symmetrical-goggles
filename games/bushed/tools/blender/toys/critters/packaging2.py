"""r12-toys2 (UPDATE 1): the FEARSOME CRITTERS blind-box print (BUSHED BOBBLERS series 2), a small-batch general-store
box made the same way as series 1 (../bobblers/packaging.py), so the two sit together on Pruneau's counter.

Kraft board printed in muted inks (slate and ink black, with series 1's faded red and ochre for the stamps and the
rarity marks), oatmeal paper labels glued on, Coert Du Bois's 1910 plates for William T. Cox's "Fearsome Creatures of
the Lumberwoods" printed in one ink as engravings, a W. Bayer photo of Doe Lake at dusk pulled as a flat-ink screen
print, rubber stamps, Pruneau's price sticker, and every word in high-resolution pixel type (src/places/packaging/
tools/pxtype.py: Jacquard 24, Jersey 10 / 15 / 25, Jacquarda Bastarda 9, Micro 5; SIL OFL 1.1) set on whole texels of
the final image. No bursts, coins, callouts or glows.

The figures are the toy renders in _build/critters/shots/<id>.png (shots2.py); the secret one prints as an ink
silhouette.

Pictures: the Cox plates (Hodag, Squonk, Agropelter, Snow Wasset; 1910, public domain, archive.org
fearsomecreatur00coxgoog, fetched into the packaging kit's cache), the photo: CC0, W. Bayer, Algonquin Provincial Park
(Flickr 76319087@N08, 37775817622, clouds over Doe Lake), in ./photos. All in CREDITS.md.

    python3 -I tools/blender/toys/critters/packaging2.py
      -> _build/critters/box_print.png   the box atlas, 2048 x 1024: four sides 512 x 750 (front, right, back, left)
                                         across the top, the lid and the bottom (264 x 264) below (series 1's layout)
         _build/critters/banner.png      the stand's header card, 640 x 560 (series 1's card)
         _build/critters/apron.png       the stand's front apron, 640 x 640
    (and a .jpg of each for assemble2.py; then blender -b -P tools/blender/toys/critters/assemble2.py)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', '..', 'src', 'places', 'packaging', 'tools'))
import pxtype as PX  # noqa: E402
import pk  # noqa: E402
from handmade import PAL, label, frame, rule, stamp, price, upc, perforation, screenprint  # noqa: E402
from snackkit import SC, jet, mobius, plate  # noqa: E402

BUILD = os.path.join(HERE, '..', '_build', 'critters')
SHOTS = os.path.join(BUILD, 'shots')
PHOTO = os.path.join(HERE, 'photos', 'algonquin_doe_clouds.jpg')
COX_URL = 'https://archive.org/download/fearsomecreatur00coxgoog/page/{}.jpg'
# the plates: archive.org page, turn (degrees counter-clockwise), crop (fractions of the turned page)
COX = {'hodag': ('n33', -90, (0.19, 0.10, 0.86, 0.86)), 'squonk': ('n35', 0, (0.10, 0.25, 0.88, 0.60)),
       'agropelter': ('n39', 0, (0.12, 0.12, 0.86, 0.50)), 'wasset': ('n43', -90, (0.19, 0.23, 0.85, 0.70))}

# id, name, its trick (fr · en), rarity: c common, u uncommon, r rare, s secret (critters.ts: weights 15/10/5/2)
SERIES = [('hodag', 'Hodag', 'hoche la tête · nods', 'c'), ('squonk', 'Squonk', 'se berce · rocks', 'c'),
          ('agropelter', 'Agropelter', 'lance sa branche · throws', 'c'), ('teakettler', 'Teakettler', 'regarde derrière · looks back', 'c'),
          ('wasset', 'Snow Wasset', 'sort du trou · pops up', 'u'), ('hoopsnake', 'Hoop Snake', 'roule · spins', 'u'),
          ('hound', 'Axehandle Hound', 'remue la queue · wags', 'u'), ('gouger', 'Sidehill Gouger', 'fait le tour · goes round', 'r'),
          ('nessie', 'Nessie', 'hoche le cou · bobs', 'r'), ('hidebehind', '???', '1 sur 50 · 1 in 50', 's')]
INK, PINE, RED, OCHRE, SLATE = PAL['ink'], PAL['pine'], PAL['red'], PAL['ochre'], PAL['slate']
RAR = {'c': PAL['moss'], 'u': PAL['slate'], 'r': PAL['red'], 's': PAL['ochre']}
KRAFT = PAL['kraft']
MAKER = ('Pruneau Novelty Co.', '1, rue Principale', 'Kettle Lake (Ontario) P0L 1X0')
PRICE = '$7.00'


# ------------------------------------------------------------------ pages: a print canvas whose texel is one final pixel
def page(w_mm, px_w, px_h, bg=KRAFT, sub='board', seed=1):
    dpm = 2.0 * px_w / w_mm
    c = SC(w_mm, 2.0 * px_h / dpm, dpm, bg, sub, seed=seed)
    assert (c.W, c.H) == (4 * px_w, 4 * px_h), (c.W, c.H)
    return c


def done(c, px_w, px_h):
    return c.col.resize((px_w, px_h), Image.BOX)


_shots, _cox = {}, {}


def shot(fid):
    if fid not in _shots:
        p = os.path.join(SHOTS, f'{fid}.png')
        im = None
        if os.path.exists(p):
            im = Image.open(p).convert('RGBA')
            bb = im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
            im = im.crop(bb) if bb else im
        _shots[fid] = im
    return _shots[fid]


def cox(key):
    """a Cox plate: fetched once into the kit's cache, turned, cropped"""
    if key not in _cox:
        n, rot, (x0, y0, x1, y1) = COX[key]
        im = Image.open(pk.fetch(COX_URL.format(n), f'cox_{key}.jpg')).convert('L').convert('RGB')
        if rot:
            im = im.rotate(rot, expand=True, fillcolor=(255, 255, 255))
        W, H = im.size
        _cox[key] = im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))
    return _cox[key]


def engraving(c, key, x, y, w, h, ink=None, paper=None, focus=(0.5, 0.5)):
    """a Cox plate printed in one ink on whatever stock is under it (or on its own paper)"""
    plate(c, cox(key), x, y, w, h, ink=ink or INK, paper=paper, lo=0.34, hi=0.84, focus=focus)


def fig(c, fid, cx, base, h, secret=False, sat=0.8, shadow=0.22):
    """a toy render standing at (cx, base) mm, h mm tall, a little muted to sit with the inks; secret: an ink silhouette"""
    s = shot(fid)
    if s is None:
        return None
    H = max(1, int(c.p(h)))
    W = max(1, int(round(s.width * H / s.height)))
    s = s.resize((W, H), Image.LANCZOS)
    x0, y0 = int(c.p(cx) - W / 2), int(c.p(base) - H)
    a = s.getchannel('A')
    if shadow:
        sh = Image.new('L', (int(W * 1.05), max(2, int(H * 0.06))), 0)
        ImageDraw.Draw(sh).ellipse((0, 0, sh.width - 1, sh.height - 1), fill=int(255 * shadow))
        c.col.paste(pk.hexc(INK), (int(c.p(cx) - sh.width / 2), int(c.p(base) - sh.height * 0.6)), sh)
    if secret:
        c.col.paste(pk.hexc(INK), (x0, y0), a.point(lambda v: 255 if v > 110 else 0))
    else:
        rgb = ImageEnhance.Color(s.convert('RGB')).enhance(sat)
        c.col.paste(rgb, (x0, y0), a)
        c.rough.paste(150, (x0, y0), a)
    return (cx - W / c.s / 2, base - h, cx + W / c.s / 2, base)


def dusk(c, x, y, w, h, focus=(0.5, 0.45), seed=9):
    """Doe Lake at dusk pulled in five flat inks on whatever stock is under it (the kraft is the sunset)"""
    im = Image.open(PHOTO).convert('RGB')
    sky = lambda r, g, b, l: (b > r - 0.04) & (l > 0.42)
    cloud = lambda r, g, b, l: l > 0.74
    sun = lambda r, g, b, l: (r > b + 0.1) & (l > 0.55)
    water = lambda r, g, b, l: (l < 0.5) & (b > r - 0.08)
    hills = lambda r, g, b, l: l < 0.2
    screenprint(c, im, x, y, w, h, [(PAL['slate_l'], sky), (PAL['oat'], cloud), (OCHRE, sun), (SLATE, water), (INK, hills)],
                focus=focus, seed=seed)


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
    c = page(BW, FW, FH, seed=21)
    g = PX.tex_mm(c)
    W = c.w_mm
    PX.put(c, W / 2, 3.2, 'Pruneau Novelty Co. · Kettle Lake', 'bast9', 2, INK, 'mt', maxw=W - 6)
    label(c, 4.5, 8, W - 9, 77, seed=41)
    frame(c, 6.2, 9.7, W - 12.4, 73.6, SLATE, t=1, double=2)
    PX.put(c, W / 2, 11.8, 'Bushed Bobblers', 'je10', 2, RED, 'mt')
    PX.put(c, W / 2, 15.6, 'Fearsome', 'jq24', 2, INK, 'mt')
    PX.put(c, W / 2, 23.0, 'Critters', 'jq24', 3, INK, 'mt', under=(1, 1, RED))
    # Doe Lake at dusk, the Hodag and the Squonk on its shore
    dusk(c, 9.5, 37, W - 19, 27)
    frame(c, 9.5 - g, 37 - g, W - 19 + 2 * g, 27 + 2 * g, INK)
    fig(c, 'squonk', 50, 62.8, 22)
    fig(c, 'hodag', 26, 63.6, 18)
    PX.put(c, W / 2, 67.4, 'Bêtes des bois · Fearsome critters', 'je10', 2, INK, 'mt', maxw=W - 14)
    PX.put(c, W / 2, 73.4, 'Série 2 · Series 2', 'bast9', 2, SLATE, 'mt')
    stamp(c, 5, 88.5, [('BOÎTE MYSTÈRE', 'je10', 2), ('blind box', 'je10', 2)], RED, anchor='lt', seed=24, amt=0.7)
    price(c, W - 5, 88.5, PRICE, anchor='rt')
    PX.put(c, W / 2, 104.4, 'Une figurine par boîte · One figure per box', 'micro', 2, INK, 'mt', maxw=W - 6)
    wear(c)
    return done(c, FW, FH)


def face_right():
    """the checklist: ten little cards glued on, each with its figure"""
    c = page(BW, FW, FH, seed=22)
    W = c.w_mm
    PX.put(c, W / 2, 3.4, '10 à collectionner', 'je15', 2, INK, 'mt')
    PX.put(c, W / 2, 9.6, '10 to collect', 'je10', 2, SLATE, 'mt')
    cw, ch, gap = 21.4, 20.6, 1.6
    x0 = (W - 3 * cw - 2 * gap) / 2
    for i, (fid, nm, job, r) in enumerate(SERIES):
        row, col = divmod(i, 3)
        x = x0 + (col if i < 9 else 1) * (cw + gap)
        y = 16.0 + row * (ch + gap)
        sec = r == 's'
        label(c, x, y, cw, ch, paper=PAL['kraft_d'] if sec else PAL['oat'], seed=60 + i, lift=0.25)
        PX.put(c, x + 1.6, y + 1.6, f'{i + 1:02d}', 'micro', 2, RAR[r], 'lt')
        fig(c, fid, x + cw / 2, y + ch - 4.6, 13.4, secret=sec, shadow=0 if sec else 0.18)
        PX.put(c, x + cw / 2, y + ch - 3.6, nm.split(' ')[-1] if len(nm) > 10 else nm, 'je10', 1, INK, 'mt', maxw=cw - 1)
        if sec:
            PX.put(c, x + cw / 2 + 5.0, y + 4.0, '?', 'je25', 1, OCHRE, 'mt')
    PX.put(c, W / 2, 16.0 + 4 * (ch + gap) + 0.2, '1 secrète sur 50 · 1 secret in 50', 'micro', 2, INK, 'mt', maxw=W - 6)
    wear(c)
    return done(c, FW, FH)


def face_back():
    c = page(BW, FW, FH, seed=23)
    g = PX.tex_mm(c)
    W = c.w_mm
    label(c, 4, 4, W - 8, 76, seed=43)
    x = 7.0
    PX.put(c, x, 7.2, "Contenu · What's inside", 'je10', 2, SLATE, 'lt')
    rule(c, x, 11.4, W - 2 * x, SLATE, 1)
    for i, (fid, nm, job, r) in enumerate(SERIES):
        y = 13.2 + i * 4.3
        frame(c, x, y, 2.6, 2.6, INK)
        PX.put(c, x + 4.0, y + 0.4, f'{i + 1:02d}', 'micro', 2, RAR[r], 'lt')
        PX.put(c, x + 8.4, y + 0.3, nm if r != 's' else 'Secret', 'je10', 1, INK, 'lt')
        PX.put(c, x + 29.0, y + 0.3, job, 'je10', 1, INK, 'lt', maxw=W - x - 29.0 - 2)
    y = 13.2 + 10 * 4.3 + 0.4
    rule(c, x, y, W - 2 * x, SLATE, 1)
    for k, (r, lab) in enumerate((('c', 'commune'), ('u', 'peu commune'), ('r', 'rare'), ('s', 'secrète'))):
        xx = x + k * 15.4
        c.rect(PX.snap(c, xx), PX.snap(c, y + 1.8), 6 * g, 6 * g, fill=RAR[r])
        PX.put(c, xx + 1.6, y + 1.8, lab, 'micro', 1, INK, 'lt')
    y += 5.6
    y = PX.para(c, x, y, W - 2 * x, "Dix bêtes des chantiers, d'après W. T. Cox (1910). Chacune a son truc : une chiquenaude, elle bouge.",
                'je10', 1, INK) + 1.0
    PX.para(c, x, y, W - 2 * x, "Ten lumber-camp creatures after W. T. Cox, 1910. Each has a trick: flick it and it moves.", 'je10', 1, INK)
    y = 82.0
    y = PX.para(c, 5, y, 40, "ATTENTION : petites pièces. Ne convient pas aux enfants de moins de 3 ans.", 'micro', 2, INK, lh=8) + 1.0
    PX.para(c, 5, y, 40, 'WARNING: small parts. Not for children under 3.', 'micro', 2, INK, lh=8)
    age_mark(c, W - 9, 86.0)
    maker(c, 5, 96.0, 40)
    label(c, W - 26.5, 93.0, 22, 14.2, paper=PAL['white'], seed=49, lift=0.2)
    upc(c, W - 15.5, 94.4, '06253901209', h=8.6, anchor='m')
    jet(c, W - 15.5, 107.4, 'L1968 10:02', 1.6, anchor='mt', seed=15)
    mobius(c, W - 37, 99.4, 2.6, SLATE)
    PX.put(c, W - 37, 103.0, 'Carton', 'micro', 1, SLATE, 'mt')
    wear(c)
    return done(c, FW, FH)


def face_left():
    """the agropelter in its snag (Cox's plate), and the secret: who is it?"""
    c = page(BW, FW, FH, seed=24)
    W = c.w_mm
    label(c, 5, 4, W - 10, 46, paper=PAL['oat'], seed=47, lift=0.3)
    engraving(c, 'agropelter', 8, 6.5, W - 16, 36)
    PX.put(c, W / 2, 44.2, "L'Agropelter · The Agropelter", 'micro', 2, INK, 'mt', maxw=W - 14)
    PX.put(c, W / 2, 54.0, 'La secrète', 'jq12', 2, INK, 'mt')
    PX.put(c, W / 2, 61.0, 'The secret one', 'je10', 2, SLATE, 'mt')
    fig(c, 'hidebehind', 25, 99, 32, secret=True, shadow=0)
    PX.put(c, 54, 70, '?', 'je25', 3, OCHRE, 'mt')
    PX.put(c, 54, 87.5, '1 sur 50', 'je15', 2, INK, 'mt')
    PX.put(c, 54, 93.5, '1 in 50', 'je15', 2, INK, 'mt')
    rule(c, 4, 100.4, W - 8, SLATE, 1)
    PX.put(c, W / 2, 103.0, 'Série 2 · Series 2', 'bast9', 2, SLATE, 'mt')
    wear(c)
    return done(c, FW, FH)


def face_lid(n=264):
    c = page(BW, n, n, seed=25)
    W = c.w_mm
    PX.put(c, W / 2, 6, 'Bushed Bobblers', 'je10', 2, RED, 'mt')
    PX.put(c, W / 2, 13.5, 'Critters', 'jq24', 1, INK, 'mt', under=(1, 1, RED))
    PX.put(c, W / 2, 25.5, 'Série 2 · Series 2', 'bast9', 1, SLATE, 'mt')
    perforation(c, 5, W - 5, 52, INK)
    PX.put(c, W / 2, 55.5, 'Ouvrir ici · Open here', 'je10', 1, RED, 'mt')
    c.poly([(W / 2 - 2.2, 63), (W / 2 + 2.2, 63), (W / 2, 66.2)], fill=RED)
    wear(c, 0.35)
    return done(c, n, n)


def face_bottom(n=264):
    c = page(BW, n, n, seed=26)
    W = c.w_mm
    y = PX.para(c, 5, 5, W - 26, 'Bushed Bobblers · Série 2 · Series 2', 'je10', 1, INK) + 1.6
    PX.para(c, 5, y, W - 26, "Petites pièces. 3 ans et plus. Small parts. Ages 3 and up.", 'micro', 1, INK, lh=8)
    age_mark(c, W - 11, 9, 4.2)
    maker(c, 5, 34, 44)
    label(c, W - 30, 32, 25, 17, paper=PAL['white'], seed=51, lift=0.2)
    upc(c, W - 17.5, 33.6, '06253901209', h=10.5, anchor='m')
    jet(c, W / 2, 62, 'MA/BB --  L1968 10:02', 2.2, anchor='mt', seed=18)
    wear(c, 0.35)
    return done(c, n, n)


# ------------------------------------------------------------------ the stand's header card (250 mm on 640 x 560)
def banner():
    W0, PXW, PXH = 250.0, 640, 560
    c = page(W0, PXW, PXH, seed=27)
    g = PX.tex_mm(c)
    W, H = c.w_mm, c.h_mm
    label(c, 6, 6, W - 12, H - 12, seed=57)
    frame(c, 9, 9, W - 18, H - 18, SLATE, t=1, double=2)
    PX.put(c, W / 2, 14, 'Bushed Bobblers · Série 2', 'je15', 1, RED, 'mt')
    PX.put(c, W / 2, 22, 'Fearsome Critters', 'jq24', 2, INK, 'mt', under=(1, 1, RED))
    PX.put(c, W / 2, 46, 'Bêtes des bois · Lumberwoods critters', 'je10', 2, SLATE, 'mt', maxw=W - 24)
    # the dusk lake and the ten of them along its shore
    bx, by, bw, bh = 16, 56, W - 32, 98
    dusk(c, bx, by, bw, bh, focus=(0.5, 0.42), seed=14)
    frame(c, bx - g, by - g, bw + 2 * g, bh + 2 * g, INK)
    step = bw / 10
    hs = {'hoopsnake': 32, 'nessie': 33, 'wasset': 29, 'hidebehind': 40}
    for i, (fid, nm, job, r) in enumerate(SERIES):
        cx = bx + step * (i + 0.5)
        fig(c, fid, cx, by + bh - 3, hs.get(fid, 31), secret=(r == 's'))
        PX.put(c, cx, by + bh + 3, f'{i + 1:02d}', 'je10', 1, RAR[r], 'mt')
    PX.put(c, bx + step * 9.5 + 6, by + 22, '?', 'je25', 2, OCHRE, 'mt')
    y = by + bh + 11
    PX.put(c, 18, y, 'Série 2 · Series 2', 'bast9', 2, SLATE, 'lt')
    PX.put(c, 18, y + 10, '10 à collectionner · 10 to collect', 'je10', 1, INK, 'lt')
    PX.put(c, 18, y + 16, '1 secrète sur 50 · 1 secret in 50', 'je10', 1, INK, 'lt')
    stamp(c, W - 18, y - 1, [('7 $', 'je25', 1), ('la boîte · a box', 'je10', 1)], RED, anchor='rt', seed=16, amt=0.7)
    PX.put(c, W / 2, H - 21, 'Pruneau Novelty Co. · Kettle Lake (Ontario)', 'bast9', 1, INK, 'mt')
    PX.put(c, W / 2, H - 15.5, 'Petites pièces, 3 ans et plus · Small parts, ages 3 and up', 'micro', 1, INK, 'mt')
    wear(c, 0.5)
    return done(c, PXW, PXH)


# ------------------------------------------------------------------ the stand's front apron (250 mm square on 640 x 640)
def apron():
    W0, PX_ = 250.0, 640
    c = page(W0, PX_, PX_, seed=28)
    W = c.w_mm
    PX.put(c, W / 2, 10, 'Fearsome Critters', 'jq24', 2, INK, 'mt', under=(1, 1, RED))
    PX.put(c, W / 2, 34, "D'après W. T. Cox, 1910 · After W. T. Cox, 1910", 'je10', 2, SLATE, 'mt', maxw=W - 20)
    # four of Cox's plates on glued labels, two by two, a caption under each
    caps = [('hodag', 'Le Hodag · The Hodag'), ('squonk', 'Le Squonk · The Squonk'), ('agropelter', "L'Agropelter · The Agropelter"),
            ('wasset', 'Le Snow Wasset · The Snow Wasset')]
    lw, lh, gap = 106.0, 70.0, 7.0
    x0 = (W - 2 * lw - gap) / 2
    for i, (key, cap) in enumerate(caps):
        x, y = x0 + (i % 2) * (lw + gap), 46.0 + (i // 2) * (lh + 5.0)
        label(c, x, y, lw, lh, paper=PAL['oat'], seed=70 + i, lift=0.35)
        frame(c, x + 2.4, y + 2.4, lw - 4.8, lh - 4.8, SLATE, t=1)
        engraving(c, key, x + 4.4, y + 4.4, lw - 8.8, lh - 17.0)
        PX.put(c, x + lw / 2, y + lh - 10.6, cap, 'je10', 1, INK, 'mt', maxw=lw - 8)
    # the series line, the price stamp, the maker
    y = 198.0
    rule(c, 14, y, W - 28, INK, 1)
    PX.put(c, 16, y + 6, 'Bushed Bobblers · Série 2 · Series 2', 'bast9', 1, INK, 'lt')
    PX.put(c, 16, y + 20, 'Pruneau Novelty Co. · Kettle Lake (Ontario)', 'bast9', 1, INK, 'lt')
    PX.put(c, 16, y + 28, 'Petites pièces, 3 ans et plus · Small parts, ages 3 and up', 'micro', 1, INK, 'lt')
    stamp(c, W - 16, y + 5, [('7 $', 'je25', 1), ('la boîte · a box', 'je10', 1)], RED, anchor='rt', seed=26, amt=0.7)
    wear(c, 0.5)
    return done(c, PX_, PX_)


def atlas():
    A = Image.new('RGB', (2048, 1024), pk.hexc(KRAFT))
    for i, f in enumerate((face_front, face_right, face_back, face_left)):
        A.paste(f(), (i * 512, 0))
    A.paste(face_lid(), (0, 760))
    A.paste(face_bottom(), (272, 760))
    return A


if __name__ == '__main__':
    if '--out' in sys.argv:  # a preview somewhere else (the build's files are what assemble2.py packs)
        BUILD = sys.argv[sys.argv.index('--out') + 1]
    os.makedirs(BUILD, exist_ok=True)
    missing = [fid for fid, *_ in SERIES if shot(fid) is None]
    if missing:
        print('no render for', missing, '(shots2.py): those cards print without a figure')
    for name, fn in (('banner', banner), ('apron', apron), ('box_print', atlas)):
        im = fn()
        im.save(os.path.join(BUILD, name + '.png'))
        im.save(os.path.join(BUILD, name + '.jpg'), quality=92)  # (what the game's glb carries)
        print(name, im.size)
