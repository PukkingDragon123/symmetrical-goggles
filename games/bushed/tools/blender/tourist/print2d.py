"""BUSHED r10-tourist: typography for the tourist-centre assets (system python3 + Pillow; Blender's Python has no PIL).

    python3 tools/blender/tourist/print2d.py <what> <out.png>

Only type and rules are set here (cast letters, printed labels); every picture on a print is a real photo or a render
of the game's own models, never drawn.
"""
import sys

from PIL import Image, ImageDraw, ImageFont

SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
SERIF_I = '/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf'
COND = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'


def F(path, n):
    return ImageFont.truetype(path, n)


def centred(d, lines, W):
    for s, f, y in lines:
        w = d.textlength(s, font=f)
        d.text(((W - w) / 2, y), s, fill=255, font=f)


def plaque(out):
    m = Image.new('L', (1600, 992), 0)
    d = ImageDraw.Draw(m)
    centred(d, [('SASQUATCH', F(SERIF, 150), 70), ('LE SASQUATCH', F(SERIF, 74), 250),
                ('KETTLE LAKE WILDLIFE RESERVE', F(SANS, 50), 372), ('RÉSERVE FAUNIQUE DU LAC-KETTLE', F(SANS, 50), 440),
                ('Erected 1967 by the Grosnez Chamber of Commerce', F(SANS, 38), 548),
                ('Érigé en 1967 par la Chambre de commerce de Grosnez', F(SANS, 38), 600),
                ('Height 5 m  ·  Hauteur 5 m', F(SANS, 40), 700), ('PLEASE DO NOT CLIMB  —  DÉFENSE DE GRIMPER', F(SANS, 40), 770),
                ('"He was here first."  /  « Il était là avant nous. »', F(SERIF_I, 36), 862)], 1600)
    d.rectangle([40, 40, 1559, 951], outline=255, width=10)
    d.line([300, 345, 1300, 345], fill=255, width=6)
    d.line([300, 520, 1300, 520], fill=255, width=6)
    m.save(out)


import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
PBR = os.path.join(HERE, '..', '..', '..', 'public', 'assets', 'textures', 'store_pbr')
CACHE = os.path.join(HERE, '_cache')

EXHIBITS = [
    ('cast_left', 'Plaster cast, left foot', 'Moulage en plâtre, pied gauche', 'Grosnez Creek, 1971'),
    ('cast_right', 'Plaster cast, right foot', 'Moulage, pied droit (« le boiteux »)', 'Kettle Lake shore, 1988'),
    ('femur', 'Femur, unidentified', 'Fémur, non identifié', 'Burned Hill, 1954'),
    ('jaw', 'Jawbone "too big for a bear"', 'Mâchoire « trop grosse pour un ours »', 'Found by Délima Pruneau, 1932'),
    ('relics', "Ovila Gagnon's trapline kit", 'Le nécessaire de trappe d’Ovila Gagnon', 'Walked out of the bush in 1911'),
    ('snowshoes', "Ovila's snowshoes", 'Les raquettes d’Ovila', 'Ash frame, rawhide babiche'),
    ('hair', 'Hair sample, in a jar', 'Échantillon de poils', 'Concession 9 fence, 1979'),
    ('photo', 'The Kettle Lake Photograph', 'La photo du lac Kettle', 'From a canoe, 1967'),
    ('jackalope', 'Jackalope (Lepus antilocapra)', 'Lièvre cornu', 'Gift of the Grosnez Legion'),
    ('carving', 'Whittled figure, cedar', 'Figurine sculptée, cèdre', 'Lac-aux-Sables camp, about 1920'),
    ('grosnez', 'THE GROSNEZ CAST  43 cm', 'LE MOULAGE DE GROSNEZ', 'Largest track ever cast in Canada'),
    ('bobble', 'BUSHED BOBBLERS  Series 1', 'Figurines à ressort  Série 1', 'Blind box $6  ·  9 to collect, 1 secret'),
]


def wood(w, h, seed=1, tid='weathered_brown_planks'):
    im = Image.open(os.path.join(PBR, f'{tid}_diff.jpg')).convert('RGB')
    random.seed(seed)
    k = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * k) + 1, int(im.height * k) + 1))
    x, y = random.randint(0, im.width - w), random.randint(0, im.height - h)
    return im.crop((x, y, x + w, y + h))


def paint_text(base, lines, colour=(232, 222, 196), worn=0.35, seed=3):
    W, H = base.size
    m = Image.new('L', base.size, 0)
    d = ImageDraw.Draw(m)
    for s, f, y in lines:
        w = d.textlength(s, font=f)
        d.text(((W - w) / 2, y), s, fill=255, font=f)
    # wear: the paint is thin where the wood shows through (the scan's own light grain)
    g = base.convert('L').point(lambda v: 255 if v < 150 else int(255 * (1 - worn)))
    m = Image.composite(m, Image.new('L', base.size, 0), g)
    layer = Image.new('RGB', base.size, colour)
    return Image.composite(layer, base, m)


def museum_sign(out):
    b = wood(2048, 384, 5)
    b = paint_text(b, [('CRYPTID MUSEUM  ·  MUSÉE DES CRYPTIDES', F(SERIF, 66), 60),
                       ("TOURIST CENTRE  ·  CENTRE D'ACCUEIL  ·  SOUVENIRS", F(SANS, 64), 196),
                       ('KETTLE LAKE WILDLIFE RESERVE  —  RÉSERVE FAUNIQUE DU LAC-KETTLE', F(SANS, 44), 296)])
    b.save(out, quality=92)


def header_sign(out):
    b = wood(1024, 192, 9, 'stained_pine')
    b = paint_text(b, [('MUSÉE  ·  MUSEUM', F(SERIF, 92), 18), ('rare cryptid relics  ·  reliques rares', F(SANS, 34), 128)], colour=(40, 30, 22), worn=0.15)
    b.save(out, quality=92)


def labels(out):
    W, H = 512, 256
    A = Image.new('RGB', (W * 4, H * 4), (240, 236, 226))
    d = ImageDraw.Draw(A)
    for i, (eid, en, fr, sub) in enumerate(EXHIBITS):
        x, y = (i % 4) * W, (i // 4) * H
        d.rectangle([x, y, x + W - 1, y + H - 1], fill=(238, 233, 220) if eid not in ('grosnez', 'bobble') else (28, 26, 24))
        ink = (24, 22, 20) if eid not in ('grosnez', 'bobble') else (226, 208, 150)
        d.rectangle([x + 14, y + 14, x + W - 15, y + H - 15], outline=ink, width=3)
        fsz = 40 if len(en) < 26 else 32
        d.text((x + 34, y + 40), en, font=F(SANS, fsz), fill=ink)
        d.text((x + 34, y + 100), fr, font=F(SERIF_I, 30), fill=ink)
        d.text((x + 34, y + 160), sub, font=F(SANS, 26), fill=ink)
        d.line([x + 34, y + 148, x + W - 34, y + 148], fill=ink, width=2)
    A.save(out, quality=92)


from PIL import ImageFilter, ImageOps, ImageEnhance  # noqa: E402

PHOTO = os.path.join(CACHE, 'photo')


def pano(name, yaw, w=1600, h=1100, vy=0.5):
    """a crop of a Poly Haven CC0 HDRI (tonemapped JPG) round the horizon at a yaw 0..1"""
    im = Image.open(os.path.join(PHOTO, f'{name}.jpg')).convert('RGB')
    cx, cy = int(yaw * im.width), int(vy * im.height)
    return im.crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2))


def silhouette(hgt):
    st = Image.open(os.path.join(HERE, '_build', 'statue_front.png')).convert('RGB')
    bg = st.getpixel((5, 5))
    m = Image.new('L', st.size, 0)
    px, pm = st.load(), m.load()
    for y in range(st.height):
        for x in range(st.width):
            r, g, b = px[x, y]
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 40 and y < st.height * 0.72:
                pm[x, y] = 255
    bb = m.getbbox()
    m = m.crop(bb)
    k = hgt / m.height
    return m.resize((max(1, int(m.width * k)), hgt), Image.LANCZOS)


def photo(out):
    # The Kettle Lake Photograph (1967): a misty treeline from a canoe, a dark upright figure at the edge of the trees.
    # A CC0 photo (Poly Haven 'misty_pines') with a render of the game's own Sasquatch statue, blurred, faded, grained.
    b = pano('misty_pines', 0.62, 1500, 1050, 0.53)
    sil = silhouette(118).filter(ImageFilter.GaussianBlur(2.2))
    dark = Image.new('RGB', sil.size, (26, 20, 16))
    b.paste(dark, (930, 455), sil)
    b = b.filter(ImageFilter.GaussianBlur(3.0))
    b = ImageEnhance.Color(b).enhance(0.45)
    b = ImageOps.colorize(ImageOps.grayscale(b), (30, 26, 24), (236, 222, 196)).convert('RGB')
    random.seed(7)
    g = Image.effect_noise(b.size, 38).convert('RGB')
    b = Image.blend(b, g, 0.12)
    out_im = Image.new('RGB', (b.width + 80, b.height + 80), (232, 226, 208))
    out_im.paste(b, (40, 40))
    out_im = out_im.resize((1024, int(1024 * out_im.height / out_im.width)), Image.LANCZOS)
    out_im.save(out, quality=90)


def postcards(out):
    A = Image.new('RGB', (2048, 1024), (240, 236, 226))
    for i, (pn, yaw, vy, line) in enumerate([('lakeside', 0.3, 0.52, 'Greetings from KETTLE LAKE'), ('autumn_forest_01', 0.55, 0.5, 'Salutations du LAC-KETTLE'),
                                            ('frozen_lake', 0.4, 0.52, 'I SAW HIM AT KETTLE LAKE'), ('lakeside_dawn', 0.7, 0.52, 'Wildlife Reserve · Réserve faunique')]):
        b = pano(pn, yaw, 1500, 1000, vy).resize((1012, 500), Image.LANCZOS)
        b = ImageEnhance.Color(b).enhance(1.25)
        d = ImageDraw.Draw(b)
        f = F(SERIF, 54)
        w = d.textlength(line, font=f)
        for dx, dy in ((3, 3), (2, 2)):
            d.text(((1012 - w) / 2 + dx, 400 + dy), line, font=f, fill=(20, 16, 12))
        d.text(((1012 - w) / 2, 400), line, font=f, fill=(250, 232, 120))
        x, y = (i % 2) * 1024 + 6, (i // 2) * 512 + 6
        A.paste(b, (x, y))
    A.save(out, quality=90)


def box(out):
    # the blind box: 4 x 2 cells of 256 x 384 (front, back, left, right / top, bottom, lid, -): print colour, type,
    # and on the front a photo of the series' hero (a render of the game's own statue model)
    A = Image.new('RGB', (1024, 768), (24, 58, 42))
    d = ImageDraw.Draw(A)
    cream, gold, red = (238, 226, 196), (226, 178, 64), (176, 40, 30)
    for c in range(4):
        x = c * 256
        d.rectangle([x + 8, 8, x + 247, 375], outline=gold, width=4)
        d.text((x + 128 - d.textlength('BUSHED', font=F(SERIF, 46)) / 2, 22), 'BUSHED', font=F(SERIF, 46), fill=cream)
        d.text((x + 128 - d.textlength('BOBBLERS', font=F(SANS, 34)) / 2, 76), 'BOBBLERS', font=F(SANS, 34), fill=gold)
    sil = Image.open(os.path.join(HERE, '_build', 'statue_front.png')).convert('RGB').crop((300, 40, 640, 600)).resize((170, 280))
    A.paste(sil.resize((150, 170)), (53, 128))
    d.rectangle([53, 128, 203, 298], outline=cream, width=3)
    d.text((128 - d.textlength('?', font=F(SERIF, 90)) / 2, 160), '?', font=F(SERIF, 90), fill=cream)
    for c, (a, b) in enumerate([('SERIES 1', 'SÉRIE 1'), ('9 TO COLLECT', '9 À COLLECTIONNER'), ('1 SECRET', 'CHASE FIGURE'), ('KETTLE LAKE', 'RÉSERVE FAUNIQUE')]):
        x = c * 256
        y0 = 306 if c == 0 else 150
        d.text((x + 128 - d.textlength(a, font=F(SANS, 26)) / 2, y0), a, font=F(SANS, 26), fill=cream)
        d.text((x + 128 - d.textlength(b, font=F(SANS, 20)) / 2, y0 + 34), b, font=F(SANS, 20), fill=gold)
    names = ['Gérard', 'Odile', 'Doug', 'Jojo', 'Lucien', 'Hollis', 'Esko', 'Megan', '???']
    for i, n in enumerate(names):
        d.text((256 + 40 + (i % 2) * 96, 220 + (i // 2) * 28), n, font=F(SANS, 18), fill=cream if n != '???' else red)
    for c in range(3):
        x = c * 256
        d.rectangle([x + 8, 392, x + 247, 759], outline=gold, width=4)
        d.text((x + 128 - d.textlength('?', font=F(SERIF, 150)) / 2, 470), '?', font=F(SERIF, 150), fill=gold)
    d.text((768 + 20, 420), 'Ages 8+ · 8 ans +', font=F(SANS, 18), fill=cream)
    d.text((768 + 20, 450), 'Made for the Kettle Lake', font=F(SANS, 18), fill=cream)
    d.text((768 + 20, 474), 'Tourist Centre', font=F(SANS, 18), fill=cream)
    A.save(out, quality=92)


def mug(out):
    m = Image.new('L', (1024, 384), 0)
    d = ImageDraw.Draw(m)
    centred(d, [('I SURVIVED', F(SANS, 92), 30), ('KETTLE LAKE', F(SERIF, 84), 140), ('WILDLIFE RESERVE · RÉSERVE FAUNIQUE', F(SANS, 30), 260)], 1024)
    d.rectangle([150, 245, 874, 249], fill=255)
    m.save(out)


def jar_label(out):
    b = Image.new('RGB', (512, 256), (232, 222, 190))
    d = ImageDraw.Draw(b)
    d.rectangle([8, 8, 503, 247], outline=(60, 40, 30), width=4)
    d.text((24, 22), 'SAMPLE 79-3', font=F(SANS, 52), fill=(40, 30, 26))
    d.text((24, 96), 'Concession 9 fence wire', font=F(SERIF_I, 32), fill=(40, 30, 26))
    d.text((24, 146), 'Oct. 14 1979   — not bear', font=F(SERIF_I, 32), fill=(110, 30, 24))
    d.text((24, 196), 'DO NOT OPEN', font=F(SANS, 30), fill=(40, 30, 26))
    b.save(out, quality=90)


if __name__ == '__main__':
    globals()[sys.argv[1]](sys.argv[2])
