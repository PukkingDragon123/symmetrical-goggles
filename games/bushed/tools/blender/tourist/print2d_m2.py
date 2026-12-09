"""BUSHED r10-tourist round 2: the 2D sources for museum2.py / shop2.py / the statue's graffiti (python3 print2d_m2.py).

Every picture is a real public-domain or CC0 image; every letter is an OFL pixel typeface (r11-toys, tools/fonts/pxtext.py):
  map_laurentides.jpg  "Le Parc national des Laurentides" fishing map, Quebec government 1939 (public domain; Internet
                       Archive scan, cached by src/places/tools/print/bake_posters.py as ia/laurentides1939_n13.jpg)
  diorama_back.jpg     Poly Haven 'misty_pines' (CC0, Greg Zaal / Poly Haven), tonemapped, cropped
  m2_notes.jpg         sighting notes, VHS labels, shirt / patch lettering: Caveat, Caveat Brush, Barlow Condensed,
                       Oswald (OFL) on ambientCG Paper001/Paper002 and Cardboard004 (CC0)
  graffiti.png         tourist graffiti for the statue's plinth (Caveat Brush, Caveat; alpha), white = paint
The caches: ~/.cache/bushed-print (the poster worker's downloads) and _cache/photo (Poly Haven HDRI previews).
"""
import os
import random

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, '_build')
PC = os.path.expanduser(os.environ.get('ART_CACHE', '~/.cache/bushed-print'))
FONTS = os.path.join(PC, 'fonts')
os.makedirs(B, exist_ok=True)
random.seed(31)


import sys  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', '..', 'fonts'))
import pxtext as T  # noqa: E402

# r11-toys: every letter is pixel type now (the owner: "not a single non-pixel-art font"). The old vector faces map to
# pixel faces (handwriting -> Tiny5 Italic, condensed -> Jersey 10 / 15, slab and display -> GG Display) at the whole
# scale nearest their old cap height; ImageDraw's text() on these prints goes through tools/fonts/pxtext.py.
PXMAP = {'Caveat[wght].ttf': ('tiny5i', 10, 0.5), 'CaveatBrush-Regular.ttf': ('j15', 15, 0.62), 'Oswald[wght].ttf': ('j15', 15, 0.72),
         'BarlowCondensed-Bold.ttf': ('j10', 10, 0.7), 'AlfaSlabOne-Regular.ttf': ('ggd', 16, 0.7), 'Limelight-Regular.ttf': ('ggd', 16, 0.68)}


class PxF:
    def __init__(s, face, k, size):
        s.face, s.k, s.size = face, k, size


def F(name, size):
    face, cap, r = PXMAP.get(name, ('j10', 10, 0.7))
    return PxF(face, max(1, int(round(size * r / cap))), size)


class _PD:
    """ImageDraw with text() set in pixel type (pxtext) when the font is a PxF; everything else passes through."""
    def __init__(s, im, d):
        s._im, s._d = im, d

    def text(s, xy, text, font=None, fill=None, anchor=None, **kw):
        if not isinstance(font, PxF):
            return s._d.text(xy, text, font=font, fill=fill, anchor=anchor, **kw)
        a = {'mm': 'mm', 'la': 'lt', 'lt': 'lt', 'ls': 'lb', 'ms': 'mb', 'rm': 'rm'}.get(anchor or 'la', 'lt')
        face, k = font.face, font.k
        maxw = kw.get('maxw')
        if maxw:  # shrink to fit: smaller whole scales, then the narrower faces
            opts = [(face, j) for j in range(k, 0, -1)] + [('j10', j) for j in range(max(1, k), 0, -1)] + [('micro', 1)]
            face, k = T.fit(text, maxw, opts)
        T.put(s._im, text, xy[0], xy[1], face, k, fill if fill is not None else (0, 0, 0), anchor=a)

    def __getattr__(s, k):
        return getattr(s._d, k)


_Draw = ImageDraw.Draw
ImageDraw.Draw = lambda im, mode=None: _PD(im, _Draw(im, mode))


def tone(im, warm=(1.0, 0.94, 0.82), k=0.35):
    """age a print: a little sepia, a little contrast loss"""
    g = ImageOps.grayscale(im).convert('RGB')
    r, gg, b = g.split()
    sep = Image.merge('RGB', (r.point(lambda v: v * warm[0]), gg.point(lambda v: v * warm[1]), b.point(lambda v: v * warm[2])))
    out = Image.blend(im.convert('RGB'), sep, k)
    return ImageEnhance.Contrast(out).enhance(0.92)


# ---------------------------------------------------------------- the 1939 Laurentides map, upright, toned
m = Image.open(os.path.join(PC, 'ia', 'laurentides1939_n13.jpg')).convert('RGB')
W, H = m.size
m = m.crop((int(W * 0.17), 0, W, int(H * 0.99))).rotate(-90, expand=True)
m = tone(m, k=0.45)
m.thumbnail((2048, 2048), Image.LANCZOS)
m.save(os.path.join(B, 'map_laurentides.jpg'), quality=90)
print('map', m.size)

# ---------------------------------------------------------------- the diorama backdrop: misty pines (2:1)
p = Image.open(os.path.join(HERE, '_cache', 'photo', 'misty_pines.jpg')).convert('RGB')
bd = p.crop((3000, 700, 5800, 2100)).resize((2048, 1024), Image.LANCZOS)
bd = ImageEnhance.Color(bd).enhance(0.85)
bd.save(os.path.join(B, 'diorama_back.jpg'), quality=90)

# ---------------------------------------------------------------- notes, tape labels, lettering: one 2048 atlas, 8 x 8 cells
A = 2048
C = A // 8
paper = Image.open(os.path.join(PC, 'acg', 'Paper001.jpg')).convert('RGB').resize((A, A))
paper2 = Image.open(os.path.join(PC, 'acg', 'Paper002.jpg')).convert('RGB').resize((A, A))
card = Image.open(os.path.join(PC, 'acg', 'Cardboard004.jpg')).convert('RGB').resize((A, A))
at = Image.new('RGB', (A, A), (240, 236, 226))
d = ImageDraw.Draw(at)
ink = (34, 40, 74)
pencil = (70, 66, 62)


def cell(i, j, w=1, h=1, src=paper, tint=None):
    x, y = i * C, j * C
    tile = src.crop((x, y, x + w * C, y + h * C))
    if tint:
        tile = Image.blend(tile, Image.new('RGB', tile.size, tint), 0.35)
    at.paste(tile, (x, y))
    return x, y


def write(x, y, w, lines, font, fill=ink, pad=14, lead=1.08, rot=0.0):
    layer = Image.new('RGBA', (w, C), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    yy = pad
    for ln in lines:
        ld.text((pad, yy), ln, font=font, fill=fill + (235,), maxw=w - 2 * pad)
        yy += int(font.size * lead)
    if rot:
        layer = layer.rotate(rot, resample=Image.NEAREST)  # (pixel type stays on the grid)
    at.paste(layer, (x, y), layer)


# row 0-1: eight sighting notes (index cards, 1 cell each)
NOTES = [
    ['June 1885', 'prospector at', 'Lac Grosnez:', '"a hairy man"'],
    ['Oct 1931', 'the Grosnez', 'prints. 17 in.', 'plaster cast!'],
    ['Aug 1952', 'hair on the', 'wire fence,', 'Camp des Roches'],
    ['Jul 1967', 'hiker, Chemin', 'des Canots.', 'smelled it first'],
    ['Nov 1974', 'trapline ran', 'clean. EVERY', 'trap sprung.'],
    ['Oct 1987', 'VIDEO!!', 'see the tape', '(TV, back)'],
    ['Mar 1996', 'tracks on the', 'ice, crossing', 'to the island'],
    ['Sep 2004', 'wood knocks,', '3 nights', 'running. - O.'],
]
fn = F('Caveat[wght].ttf', 40)
for k, lines in enumerate(NOTES):
    x, y = cell(k % 8, k // 8 * 0 + 0, src=paper if k % 2 else paper2)
    d.line((x + 8, y + 52, x + C - 8, y + 52), fill=(200, 90, 90), width=2)
    for r in range(4):
        d.line((x + 8, y + 92 + r * 40, x + C - 8, y + 92 + r * 40), fill=(150, 170, 200), width=1)
    write(x, y, C, lines, fn, fill=ink if k % 3 else pencil, pad=12, lead=1.0, rot=random.uniform(-2, 2))
# row 1: VHS labels (2 cells wide each): white sticker, felt pen
VHS = [('SIGHTING  OCT 87', 'Lac Grosnez - DO NOT TAPE OVER'), ('CURLING  FEB 88', '(Bigfoot @ 1:42:10 ??)'), ('BUSHED', 'Kettle Lk 1988  - copy 2'), ('M. PRUNEAU', 'wedding + the thing in the trees')]
fb = F('CaveatBrush-Regular.ttf', 58)
fs = F('Caveat[wght].ttf', 36)
for k, (t1, t2) in enumerate(VHS):
    x, y = cell((k % 4) * 2, 1, 2, 1, src=paper)
    d.rectangle((x, y, x + 2 * C - 1, y + 26), fill=(196, 40, 36))
    write(x, y + 26, 2 * C, [t1], fb, fill=(20, 20, 24), pad=16)
    write(x, y + 110, 2 * C, [t2], fs, fill=(40, 40, 60), pad=18)
# row 2: header strip for the map: "SIGHTINGS / OBSERVATIONS"
x, y = cell(0, 2, 8, 1, src=card, tint=(40, 28, 20))
fo = F('Oswald[wght].ttf', 120)
write(x, y + 30, 8 * C, ['SIGHTINGS  ·  OBSERVATIONS   1885 –'], fo, fill=(236, 214, 160), pad=40)
# row 3: the brass-plate lines for the skeleton and the diorama (engraved look: dark on brass-coloured card)
plates = [['SASQUATCH  (Gigantopithecus ? canadensis)', 'skeleton - plaster, after the 1931 Grosnez dig', 'squelette - plâtre, d\'après les fouilles de 1931'],
          ['HODAG  (juvenile / jeune)', 'Rhinelander stock, taken at Lac Grosnez, 1952', 'mounted by O. Pruneau, taxidermist']]
fp = F('BarlowCondensed-Bold.ttf', 50)
for k, lines in enumerate(plates):
    x, y = cell(0, 3 + k, 8, 1)
    at.paste(Image.new('RGB', (8 * C, C), (178, 140, 72)), (x, y))
    write(x, y + 8, 8 * C, lines, fp, fill=(46, 30, 16), pad=40, lead=1.15)
at = at.filter(ImageFilter.UnsharpMask(1, 40, 2))
at.save(os.path.join(B, 'm2_notes.jpg'), quality=92)

# ---------------------------------------------------------------- tourist graffiti (white on transparent; tinted per tag)
g = Image.new('RGBA', (2048, 1024), (0, 0, 0, 0))
gd = ImageDraw.Draw(g)
TAGS = [('KEVIN + JULIE 94', 'CaveatBrush-Regular.ttf', 110, (60, 80), -4), ('BIGFOOT IS REAL', 'CaveatBrush-Regular.ttf', 140, (900, 60), 3),
        ('Mathieu était ici', 'Caveat[wght].ttf', 96, (120, 330), 2), ('class of 88', 'Caveat[wght].ttf', 90, (1300, 330), -6),
        ('J ♥ M', 'AlfaSlabOne-Regular.ttf', 120, (760, 520), 0), ('he waved at me!!', 'Caveat[wght].ttf', 86, (120, 620), -3),
        ('S.D. 1979', 'CaveatBrush-Regular.ttf', 120, (1350, 560), 5), ('ALLEZ LES BLEUETS', 'CaveatBrush-Regular.ttf', 88, (380, 820), -2)]
for text, font, size, (x, y), rot in TAGS:
    try:
        f = F(font, size)
    except OSError:
        f = F('Caveat[wght].ttf', size)
    lay = Image.new('RGBA', (1100, 360), (0, 0, 0, 0))  # (room above and below: a tilted tag must not clip)
    ImageDraw.Draw(lay).text((10, 120), text, font=f, fill=(255, 255, 255, 230))
    lay = lay.rotate(rot, resample=Image.NEAREST, expand=False)
    g.alpha_composite(lay, (x, max(0, y - 100)))
g.save(os.path.join(B, 'graffiti.png'))
print('done')

# ---------------------------------------------------------------- the gift shop: s2_prints.jpg, 2048 atlas, 8 x 8 cells of 256
# rows 0-1: three shirt designs (2 x 2 cells each) + the hoodie's chest print (2 x 2); rows 2-3: twelve patches (1 cell);
# row 4: candy-jar label (2 x 1), photo-op caption (4 x 1), price card (2 x 1); rows 5-6: sticker sheet (2 x 2) x 2
LOC = os.path.join(PC, 'loc')
sp = Image.new('RGB', (A, A), (236, 232, 222))
sd = ImageDraw.Draw(sp)


def pd(name, box=None):
    im = Image.open(os.path.join(LOC, name + '.jpg')).convert('RGB')
    if box:
        w, h = im.size
        im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    return im


def fit(im, w, h):
    return ImageOps.fit(im, (w, h), Image.LANCZOS)


def screenprint(im, ink, paper=(255, 255, 255)):
    """a one-colour screen print of a photo / engraving: posterised luminance in the ink colour (alpha-free: drawn on
    the shirt colour later by the shader? no: on white, multiplied over the cloth in the game)"""
    g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=2).point(lambda v: 0 if v < 90 else (128 if v < 160 else 255))
    return Image.merge('RGB', [g.point(lambda v, c=c, p=p: int(c + (p - c) * v / 255)) for c, p in zip(ink, paper)])


def circle_mask(w, h):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).ellipse((4, 4, w - 4, h - 4), fill=255)
    return m


fo2 = F('Oswald[wght].ttf', 54)
fb2 = F('AlfaSlabOne-Regular.ttf', 44)
fl2 = F('Limelight-Regular.ttf', 40)
# shirt A: the Currier & Ives moose in a roundel, KETTLE LAKE / SASQUATCH COUNTRY
x, y = 0, 0
sp.paste((250, 250, 250), (x, y, x + 512, y + 512))
r = screenprint(fit(pd('ci_moose', (0.05, 0.05, 0.95, 0.95)), 360, 300), (30, 40, 30))
mk = circle_mask(360, 300)
sp.paste(r, (x + 76, y + 90), mk)
sd.ellipse((x + 72, y + 86, x + 440, y + 394), outline=(30, 40, 30), width=8)
sd.text((x + 256, y + 50), 'KETTLE LAKE', font=fb2, fill=(30, 40, 30), anchor='mm')
sd.text((x + 256, y + 440), 'SASQUATCH COUNTRY', font=fo2, fill=(30, 40, 30), anchor='mm', maxw=470)
# shirt B: words only
x, y = 512, 0
sp.paste((250, 250, 250), (x, y, x + 512, y + 512))
for k, (t, f) in enumerate((('BIGFOOT', F('AlfaSlabOne-Regular.ttf', 84)), ('BELIEVES', F('AlfaSlabOne-Regular.ttf', 72)), ('IN ME', F('AlfaSlabOne-Regular.ttf', 84)))):
    sd.text((x + 256, y + 120 + k * 120), t, font=f, fill=(150, 30, 26), anchor='mm')
sd.text((x + 256, y + 470), 'Kettle Lake, Qc', font=F('Caveat[wght].ttf', 46), fill=(150, 30, 26), anchor='mm')
# shirt C: the WPA deer poster's buck, LAC GROSNEZ 1931
x, y = 1024, 0
sp.paste((250, 250, 250), (x, y, x + 512, y + 512))
r = screenprint(fit(pd('ci_trout', (0.02, 0.12, 0.98, 0.88)), 400, 300), (120, 60, 20))
sp.paste(r, (x + 56, y + 70))
sd.rectangle((x + 52, y + 66, x + 460, y + 374), outline=(120, 60, 20), width=8)
sd.text((x + 256, y + 420), 'LAC GROSNEZ', font=fl2, fill=(120, 60, 20), anchor='mm')
sd.text((x + 256, y + 470), 'EST. 1931  ·  RESERVE FAUNIQUE', font=F('BarlowCondensed-Bold.ttf', 34), fill=(120, 60, 20), anchor='mm')
# the hoodie's chest print: the loon plate in an oval, KETTLE LAKE
x, y = 1536, 0
sp.paste((250, 250, 250), (x, y, x + 512, y + 512))
r = screenprint(fit(pd('pl_loon', (0.1, 0.1, 0.9, 0.95)), 380, 220), (240, 236, 224), (40, 40, 44))
sp.paste(r, (x + 66, y + 110), circle_mask(380, 220))
sd.text((x + 256, y + 380), 'KETTLE LAKE', font=F('AlfaSlabOne-Regular.ttf', 64), fill=(40, 40, 44), anchor='mm', maxw=470)
sd.text((x + 256, y + 450), 'WILDLIFE RESERVE', font=fo2, fill=(40, 40, 44), anchor='mm', maxw=470)
# patches: twelve embroidered badges (an image crop on a twill ground, a stitched border is modelled)
PATCH = [('ci_moose', (0.2, 0.1, 0.8, 0.9), (40, 70, 50)), ('wpa_bighorn', (0.15, 0.15, 0.85, 0.65), (150, 90, 30)), ('ci_trout', (0.05, 0.2, 0.95, 0.8), (30, 60, 110)),
         ('pl_loon', (0.15, 0.1, 0.85, 0.9), (20, 30, 40)), ('wpa_deer', (0.2, 0.18, 0.8, 0.72), (110, 50, 20)), ('ph_bear', (0.25, 0.1, 0.75, 0.9), (60, 40, 30)),
         ('pc_tadousac', (0.0, 0.1, 1.0, 0.9), (30, 70, 100)), ('ph_moose', (0.15, 0.1, 0.85, 0.9), (70, 60, 30)), ('wpa_fire', (0.1, 0.1, 0.9, 0.6), (160, 40, 20)),
         ('wpa_protect', (0.1, 0.15, 0.9, 0.65), (40, 80, 40)), ('pc_moraine', (0.0, 0.1, 1.0, 0.9), (40, 60, 90)), ('ci_moose', (0.0, 0.3, 0.6, 1.0), (90, 30, 30))]
PTXT = ['KETTLE LAKE', 'SASQUATCH PATROL', 'GONE FISHIN\'', 'LOON LAKE CLUB', 'DEER CAMP', 'BEAR AWARE', 'SAGUENAY', 'MOOSE XING', 'FIRE WARDEN', 'RESERVE', 'BACKCOUNTRY', 'I SURVIVED']
for k, ((nm, box, ink), t) in enumerate(zip(PATCH, PTXT)):
    x, y = (k % 8) * C, (2 + k // 8) * C
    sp.paste(ink, (x, y, x + C, y + C))
    r = screenprint(fit(pd(nm, box), 190, 150), (250, 244, 226), ink)
    sp.paste(r, (x + 33, y + 34))
    sd.text((x + C // 2, y + 215), t, font=F('BarlowCondensed-Bold.ttf', 32), fill=(250, 240, 210), anchor='mm', maxw=C - 16)
# row 4: the candy label (2 cells), the photo-op caption (4 cells), a price card (2 cells)
x, y = 0, 4 * C
sp.paste(paper2.crop((0, 0, 2 * C, C)), (x, y))
sd.text((x + C, y + 70), "SUCRE D'ÉRABLE", font=F('Limelight-Regular.ttf', 54), fill=(110, 40, 16), anchor='mm', maxw=2 * C - 30)
sd.text((x + C, y + 140), 'maple sugar candy', font=F('Caveat[wght].ttf', 50), fill=(110, 40, 16), anchor='mm')
sd.text((x + C, y + 205), '25¢ chaque / each', font=F('BarlowCondensed-Bold.ttf', 40), fill=(60, 30, 16), anchor='mm')
x = 2 * C
sp.paste(card.crop((0, 0, 4 * C, C)), (x, y))
sd.text((x + 2 * C, y + 80), 'I MET THE SASQUATCH', font=F('AlfaSlabOne-Regular.ttf', 72), fill=(250, 236, 200), anchor='mm', maxw=4 * C - 40)
sd.text((x + 2 * C, y + 170), "J'AI RENCONTRÉ LE SASQUATCH  ·  KETTLE LAKE", font=F('BarlowCondensed-Bold.ttf', 50), fill=(250, 236, 200), anchor='mm', maxw=4 * C - 40)
x = 6 * C
sp.paste(paper.crop((0, 0, 2 * C, C)), (x, y))
sd.text((x + C, y + 60), 'PLUSH SASQUATCH', font=F('Oswald[wght].ttf', 50), fill=(30, 30, 30), anchor='mm', maxw=2 * C - 30)
sd.text((x + C, y + 135), '$15', font=F('AlfaSlabOne-Regular.ttf', 80), fill=(170, 30, 26), anchor='mm')
sd.text((x + C, y + 210), 'hug at your own risk', font=F('Caveat[wght].ttf', 40), fill=(30, 30, 30), anchor='mm')
# rows 5-6: two sticker sheets (round and die-cut stickers on a backing card)
for k in range(2):
    x, y = k * 2 * C, 5 * C
    sp.paste((246, 244, 238), (x, y, x + 2 * C, y + 2 * C))
    for j in range(6):
        cx, cy = x + 90 + (j % 3) * 160, y + 110 + (j // 3) * 250
        nm, box, ink = PATCH[(j + k * 6) % 12]
        im = fit(pd(nm, box), 140, 140)
        sp.paste(im, (cx - 70, cy - 70), circle_mask(140, 140))
        sd.ellipse((cx - 72, cy - 72, cx + 72, cy + 72), outline=ink, width=6)
        sd.text((cx, cy + 100), PTXT[(j + k * 6) % 12], font=F('BarlowCondensed-Bold.ttf', 26), fill=ink, anchor='mm', maxw=150)
sp.save(os.path.join(B, 's2_prints.jpg'), quality=92)
# the garment prints as a decal sheet: the top two rows of the atlas keyed off their paper (ink stays, paper goes)
import numpy as np  # noqa: E402
tee = np.asarray(Image.open(os.path.join(B, 's2_prints.jpg')).convert('RGB'))[:2 * C].astype(np.float32) / 255
alpha = np.clip((0.86 - tee.min(axis=2)) / 0.3, 0, 1)
Image.fromarray((np.dstack([tee, alpha]) * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(B, 's2_tees.png'))
print('shop prints')
