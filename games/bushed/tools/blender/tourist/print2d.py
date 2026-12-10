"""BUSHED r10-tourist: typography for the tourist-centre assets (system python3 + Pillow; Blender's Python has no PIL).

    python3 tools/blender/tourist/print2d.py <what> <out.png>

Only type and rules are set here (cast letters, printed labels); every picture on a print is a real photo or a render
of the game's own models, never drawn.
r12-fonts: every letter is real, antialiased OFL type (tools/fonts/realtext.py over src/places/tools/print/realtype.py:
Source Serif 4 on the cast plaque, Overpass on the routed signs, Oswald / Alfa Slab One / Lilita One on labels and
souvenirs, Courier Prime and Caveat on the specimen jar); the owner, round 12: "only normal, professional fonts".
"""
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'fonts'))
import realtext as T  # noqa: E402  (r12-fonts: real type; was pxtext)


def centred(im, lines, W, fill=255, margin=80):
    """lines: (text, face, scale, y top); a line too wide for W - 2 margin is set smaller (r12-fonts)"""
    for s_, face, k, y in lines:
        while k > 0.5 and T.size(s_, face, k)[0] > W - 2 * margin:
            k *= 0.96
        T.put(im, s_, W / 2, y, face, k, fill, anchor='mt')


def plaque(out):
    # r12-fonts: cast-bronze letters in a real serif, as on a historic plaque (the mask is the raised metal)
    m = Image.new('L', (1600, 992), 0)
    d = ImageDraw.Draw(m)
    centred(m, [('SASQUATCH', 'display', 10.5, 76), ('LE SASQUATCH', 'display', 4.6, 238),
                ('KETTLE LAKE WILDLIFE RESERVE', 'display', 3.3, 380), ('RÉSERVE FAUNIQUE DU LAC-KETTLE', 'display', 3.3, 440),
                ('Erected 1967 by the Grosnez Chamber of Commerce', 'serif', 3.0, 548),
                ('Érigé en 1967 par la Chambre de commerce de Grosnez', 'serif', 3.0, 604),
                ('Height 5 m  ·  Hauteur 5 m', 'serif', 3.0, 690), ('PLEASE DO NOT CLIMB  ·  DÉFENSE DE GRIMPER', 'display', 2.9, 772),
                ('“He was here first.”  /  « Il était là avant nous. »', 'italic', 3.0, 852)], 1600, margin=110)
    d.rectangle([40, 40, 1559, 951], outline=255, width=12)
    d.rectangle([300, 340, 1300, 347], fill=255)
    d.rectangle([300, 516, 1300, 523], fill=255)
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
    """lines: (text, face, scale, y top), painted on in real type (r12-fonts), worn where the grain shows through"""
    W, H = base.size
    m = Image.new('L', base.size, 0)
    centred(m, lines, W)
    # wear: the paint is thin where the wood shows through (the scan's own light grain)
    g = base.convert('L').point(lambda v: 255 if v < 150 else int(255 * (1 - worn)))
    m = Image.composite(m, Image.new('L', base.size, 0), g)
    layer = Image.new('RGB', base.size, colour)
    return Image.composite(layer, base, m)


def museum_sign(out):
    b = wood(2048, 384, 5)
    # r11-toys: a visitor centre, not a museum: information, gifts, curios
    b = paint_text(b, [("TOURIST CENTRE · CENTRE D'ACCUEIL", 'sign', 9.0, 44),  # r12-fonts: Overpass, a park sign's face
                       ('INFORMATION · GIFTS · CURIOS · SOUVENIRS', 'sign', 4.0, 182),
                       ('KETTLE LAKE WILDLIFE RESERVE  ·  RÉSERVE FAUNIQUE DU LAC-KETTLE', 'sign', 2.6, 288)])
    b.save(out, quality=92)


def header_sign(out):
    b = wood(1024, 192, 9, 'stained_pine')
    b = paint_text(b, [('INFORMATION', 'sign', 8.0, 20), ('ACCUEIL · TRAIL MAPS · PERMITS · CURIOS', 'sign', 2.6, 132)], colour=(40, 30, 22),
                   worn=0.15)  # r12-fonts: Overpass
    b.save(out, quality=92)


def labels(out):
    W, H = 512, 256
    A = Image.new('RGB', (W * 4, H * 4), (240, 236, 226))
    d = ImageDraw.Draw(A)
    for i, (eid, en, fr, sub) in enumerate(EXHIBITS):
        x, y = (i % 4) * W, (i // 4) * H
        d.rectangle([x, y, x + W - 1, y + H - 1], fill=(238, 233, 220) if eid not in ('grosnez', 'bobble') else (28, 26, 24))
        ink = (24, 22, 20) if eid not in ('grosnez', 'bobble') else (226, 208, 150)
        d.rectangle([x + 14, y + 14, x + W - 15, y + H - 15], outline=ink, width=4)
        face, k = T.fit(en, W - 68, (('display', 2.6), ('display', 2.2), ('display', 1.8)))
        T.put(A, en, x + 34, y + 36, face, k, ink)
        face, k = T.fit(fr, W - 68, (('italic', 2.0), ('italic', 1.7), ('italic', 1.4)))
        T.put(A, fr, x + 34, y + 104, face, k, ink)
        face, k = T.fit(sub, W - 68, (('small', 3.2), ('small', 2.6), ('small', 2.2)))
        T.put(A, sub, x + 34, y + 172, face, k, ink)
        d.rectangle([x + 34, y + 150, x + W - 34, y + 153], fill=ink)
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
        k = 5.0  # r12-fonts: Alfa Slab One, the big-letter postcard face
        while T.size(line, 'slab', k)[0] > 940:
            k *= 0.96
        T.put(b, line, 506, 468, 'slab', k, (250, 232, 120), anchor='mb', outline=[(3, (20, 16, 12))], shadow=(3, 3, (20, 16, 12)))
        x, y = (i % 2) * 1024 + 6, (i // 2) * 512 + 6
        A.paste(b, (x, y))
    A.save(out, quality=90)


def box(out):
    # r11-toys: the blind box's print is tools/blender/toys/bobblers/packaging.py now (photo, 3D pixel-block title, the
    # line-up, price coin, callouts, the checklist strip); this copies it for the old pipeline
    src = os.path.join(HERE, '..', 'toys', '_build', 'bobblers', 'box_print.png')
    Image.open(src).convert('RGB').save(out, quality=92)


def mug(out):
    m = Image.new('L', (1024, 384), 0)
    d = ImageDraw.Draw(m)
    centred(m, [('I SURVIVED', 'toy', 7.6, 28), ('KETTLE LAKE', 'toy', 7.6, 132), ('WILDLIFE RESERVE · RÉSERVE FAUNIQUE', 'label', 4.0, 262)], 1024)  # r12-fonts
    d.rectangle([150, 240, 874, 245], fill=255)
    m.save(out)


def jar_label(out):
    b = Image.new('RGB', (512, 256), (232, 222, 190))
    d = ImageDraw.Draw(b)
    d.rectangle([8, 8, 503, 247], outline=(60, 40, 30), width=4)
    T.put(b, 'SAMPLE 79-3', 26, 28, 'typeb', 3.4, (40, 30, 26))  # r12-fonts: a typed specimen label, notes in pen
    T.put(b, 'Concession 9 fence wire', 26, 100, 'hand', 3.4, (40, 30, 26))
    T.put(b, 'Oct. 14 1979 - not bear', 26, 150, 'hand', 3.4, (110, 30, 24))
    T.put(b, 'DO NOT OPEN', 26, 204, 'typeb', 2.8, (40, 30, 26))
    b.save(out, quality=90)


if __name__ == '__main__':
    globals()[sys.argv[1]](sys.argv[2])
