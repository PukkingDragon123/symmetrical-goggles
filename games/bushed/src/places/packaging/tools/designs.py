# The packaging of every product Pruneau's sells (and the kitchen uses): invented northern-Ontario and Québec brands,
# bilingual English / French as Canadian law wants, with nutrition panels, UPC codes, ink-jet best-before dates,
# price-gun stickers and the wear of a general store's shelves.
#
# A piece is one atlas rectangle in millimetres. Its layout convention is what src/places/packaging/forms.ts maps:
#   wrap  (cans, tins, bottles)  width = circumference, the front panel centred (x = W/2 faces the shopper)
#   box   (cartons)              [front w][right d][back w][left d] across, rows [top d][body h][bottom d]
#   band  (sleeves)              [front w][right d][back w][left d] x h
#   bag   (gusseted paper bags)  [front w][gusset d][back w][gusset d] x h
#   pouch (film / paper pouches) [front w][back w] x h
#   disc  (lids)                 a square holding the circle
#   flat  (stickers, labels, swatches)
import math
from pk import Canvas, mix, hexc
import art

PIECES = {}   # key -> dict(w, h, bg, sub, k, fn, kind)
DIMS = {}     # product geometry shared with forms.ts (mm)


def piece(key, w, h, bg='#ffffff', sub='paper', k=1.0, kind='flat'):
    def deco(fn):
        PIECES[key] = dict(w=w, h=h, bg=bg, sub=sub, k=k, fn=fn, kind=kind)
        return fn
    return deco


TAU = math.pi * 2
INK = '#1b1714'
CREAM = '#f3ead3'


# ------------------------------------------------------------------------------------------------ shared bits
def back_text(c, x, y, w, en, fr, fs=2.2, color=INK, fk='crimson'):
    hh = c.para(x, y, w, en, fk, fs, color)
    hh += fs * 0.5
    hh += c.para(x, y + hh, w, fr, fk + '_i' if fk in ('crimson', 'oldstd') else fk, fs, color)
    return hh


def made_in(c, x, y, w, company, place, color=INK, fs=1.7, align='l'):
    c.para(x, y, w, f'{company} · {place} · Product of Canada / Produit du Canada', 'narrow:500', fs, color, align=align)


def recycle(c, cx, cy, s, color=INK):
    for k in range(3):
        a = -math.pi / 2 + k * TAU / 3
        x0, y0 = cx + math.cos(a) * s * 0.55, cy + math.sin(a) * s * 0.55
        a2 = a + TAU / 3
        x1, y1 = cx + math.cos(a2) * s * 0.55, cy + math.sin(a2) * s * 0.55
        c.line([(x0, y0), (x1 * 0.85 + x0 * 0.15, y1 * 0.85 + y0 * 0.15)], color, s * 0.1)
        c.poly([(x1, y1), (x1 * 0.75 + x0 * 0.25 + (y1 - y0) * 0.12, y1 * 0.75 + y0 * 0.25 - (x1 - x0) * 0.12),
                (x1 * 0.75 + x0 * 0.25 - (y1 - y0) * 0.12, y1 * 0.75 + y0 * 0.25 + (x1 - x0) * 0.12)], fill=color)


def roundel_frame(c, cx, cy, r, ring, gold='#c9a24a', ink='gold', text_top=None, text_bot=None, fk='cinzel:700', fs=None, tcol=None):
    c.ellipse(cx, cy, r, r, fill=ring, ink='ink')
    c.ellipse(cx, cy, r, r, outline=gold, width=r * 0.03, ink=ink)
    c.ellipse(cx, cy, r * 0.78, r * 0.78, outline=gold, width=r * 0.02, ink=ink)
    fs = fs or r * 0.15
    if text_top:
        c.arc_text(cx, cy, r * 0.84, text_top, fk, fs, tcol or gold, start_deg=-90, tracking=fs * 0.15, ink=ink)
    if text_bot:
        c.arc_text(cx, cy, r * 0.84 - fs * 0.05, text_bot, fk, fs, tcol or gold, start_deg=90, tracking=fs * 0.15, inside=True, ink=ink)


def lid_disc(c, D, ring_text, center, colors, emboss=True):
    """a printed tin lid: concentric beads, an arc of text and a centre mark"""
    cx = cy = D / 2
    bg, fg, gold = colors
    c.ellipse(cx, cy, D / 2, D / 2, fill=bg)
    for k, rr in enumerate((0.98, 0.9, 0.86)):
        c.ellipse(cx, cy, D / 2 * rr, D / 2 * rr, outline=gold, width=D * 0.006, ink='gold', emboss=0.5 if emboss else 0)
    c.arc_text(cx, cy, D * 0.4, ring_text, 'cinzel:700', D * 0.055, gold, start_deg=-90, tracking=D * 0.006, ink='gold')
    center(c, cx, cy)


def nutri(c, x, y, w, kind, fs=None):
    """canned nutrition panels per product kind"""
    T = {
        'coffee': ('1 tbsp (5 g)', '1 c. à soupe (5 g)', 0, [('Fat', 'Lipides', '0 g', 0), ('Carbohydrate', 'Glucides', '0 g', ''), ('Protein', 'Protéines', '0 g', ''), ('Sodium', 'Sodium', '0 mg', 0)]),
        'beans': ('125 mL (130 g)', '125 mL (130 g)', 150, [('Fat', 'Lipides', '1 g', 1), ('  Saturated', 'saturés', '0.2 g', 1), ('Carbohydrate', 'Glucides', '28 g', ''), ('  Fibre', 'Fibres', '7 g', 25), ('  Sugars', 'Sucres', '11 g', 11), ('Protein', 'Protéines', '7 g', ''), ('Sodium', 'Sodium', '390 mg', 17), ('Iron', 'Fer', '2 mg', 11)]),
        'syrup': ('60 mL (80 g)', '60 mL (80 g)', 210, [('Fat', 'Lipides', '0 g', 0), ('Carbohydrate', 'Glucides', '53 g', ''), ('  Sugars', 'Sucres', '53 g', 53), ('Sodium', 'Sodium', '10 mg', 0), ('Potassium', 'Potassium', '170 mg', 4), ('Calcium', 'Calcium', '80 mg', 6)]),
        'cookies': ('2 cookies (28 g)', '2 biscuits (28 g)', 130, [('Fat', 'Lipides', '5 g', 7), ('  Saturated', 'saturés', '2 g', 10), ('Carbohydrate', 'Glucides', '19 g', ''), ('  Sugars', 'Sucres', '8 g', 8), ('Protein', 'Protéines', '2 g', ''), ('Sodium', 'Sodium', '95 mg', 4)]),
        'jerky': ('1 piece (25 g)', '1 morceau (25 g)', 80, [('Fat', 'Lipides', '1 g', 1), ('Carbohydrate', 'Glucides', '6 g', ''), ('  Sugars', 'Sucres', '5 g', 5), ('Protein', 'Protéines', '12 g', ''), ('Sodium', 'Sodium', '520 mg', 23)]),
        'oil': ('1 tbsp (14 mL)', '1 c. à soupe (14 mL)', 120, [('Fat', 'Lipides', '14 g', 19), ('  Saturated', 'saturés', '1 g', 5), ('  Trans', 'trans', '0 g', ''), ('Carbohydrate', 'Glucides', '0 g', ''), ('Sodium', 'Sodium', '0 mg', 0)]),
        'butter': ('2 tsp (10 g)', '2 c. à thé (10 g)', 70, [('Fat', 'Lipides', '8 g', 11), ('  Saturated', 'saturés', '5 g', 27), ('Cholesterol', 'Cholestérol', '20 mg', ''), ('Sodium', 'Sodium', '60 mg', 3)]),
        'lard': ('1 tbsp (13 g)', '1 c. à soupe (13 g)', 115, [('Fat', 'Lipides', '13 g', 17), ('  Saturated', 'saturés', '5 g', 25), ('Cholesterol', 'Cholestérol', '12 mg', ''), ('Sodium', 'Sodium', '0 mg', 0)]),
        'flour': ('¾ cup (30 g)', '¾ tasse (30 g)', 110, [('Fat', 'Lipides', '0.3 g', 0), ('Carbohydrate', 'Glucides', '23 g', ''), ('  Fibre', 'Fibres', '1 g', 4), ('Protein', 'Protéines', '4 g', ''), ('Iron', 'Fer', '1.3 mg', 7), ('Folate', 'Folate', '45 µg', 11)]),
        'sugar': ('1 tsp (4 g)', '1 c. à thé (4 g)', 15, [('Carbohydrate', 'Glucides', '4 g', ''), ('  Sugars', 'Sucres', '4 g', 4), ('Sodium', 'Sodium', '0 mg', 0)]),
        'oats': ('½ cup (30 g)', '½ tasse (30 g)', 110, [('Fat', 'Lipides', '2 g', 3), ('Carbohydrate', 'Glucides', '20 g', ''), ('  Fibre', 'Fibres', '3 g', 11), ('Protein', 'Protéines', '4 g', ''), ('Iron', 'Fer', '1.4 mg', 8)]),
        'rice': ('¼ cup (45 g)', '¼ tasse (45 g)', 160, [('Fat', 'Lipides', '0.3 g', 0), ('Carbohydrate', 'Glucides', '36 g', ''), ('Protein', 'Protéines', '3 g', ''), ('Sodium', 'Sodium', '0 mg', 0)]),
        'peas': ('¼ cup (50 g)', '¼ tasse (50 g)', 170, [('Fat', 'Lipides', '0.5 g', 1), ('Carbohydrate', 'Glucides', '30 g', ''), ('  Fibre', 'Fibres', '11 g', 39), ('Protein', 'Protéines', '12 g', ''), ('Iron', 'Fer', '2 mg', 11)]),
        'pasta': ('¾ cup (85 g)', '¾ tasse (85 g)', 300, [('Fat', 'Lipides', '1.5 g', 2), ('Carbohydrate', 'Glucides', '62 g', ''), ('Protein', 'Protéines', '11 g', ''), ('Iron', 'Fer', '3 mg', 17)]),
        'milk': ('1 cup (250 mL)', '1 tasse (250 mL)', 160, [('Fat', 'Lipides', '8 g', 11), ('  Saturated', 'saturés', '5 g', 25), ('Carbohydrate', 'Glucides', '12 g', ''), ('  Sugars', 'Sucres', '12 g', 12), ('Protein', 'Protéines', '9 g', ''), ('Calcium', 'Calcium', '300 mg', 23)]),
        'tomatoes': ('125 mL (130 g)', '125 mL (130 g)', 25, [('Fat', 'Lipides', '0 g', 0), ('Carbohydrate', 'Glucides', '5 g', ''), ('  Fibre', 'Fibres', '1 g', 4), ('Sodium', 'Sodium', '200 mg', 9), ('Potassium', 'Potassium', '300 mg', 6)]),
        'soup': ('250 mL', '250 mL', 160, [('Fat', 'Lipides', '3 g', 4), ('Carbohydrate', 'Glucides', '24 g', ''), ('  Fibre', 'Fibres', '6 g', 21), ('Protein', 'Protéines', '9 g', ''), ('Sodium', 'Sodium', '780 mg', 34)]),
        'salt': ('¼ tsp (1.5 g)', '¼ c. à thé (1,5 g)', 0, [('Sodium', 'Sodium', '590 mg', 26), ('Iodide', 'Iodure', '45 µg', '')]),
        'cheese': ('3 cm cube (30 g)', 'cube de 3 cm (30 g)', 120, [('Fat', 'Lipides', '10 g', 13), ('  Saturated', 'saturés', '6 g', 30), ('Protein', 'Protéines', '7 g', ''), ('Calcium', 'Calcium', '210 mg', 16)]),
        'tea': ('1 tea bag (2 g)', '1 sachet (2 g)', 0, [('Fat', 'Lipides', '0 g', 0), ('Carbohydrate', 'Glucides', '0 g', ''), ('Sodium', 'Sodium', '0 mg', 0)]),
    }
    se, sf, cal, rows = T[kind]
    return c.nutrition(x, y, w, se, sf, cal, rows, fs=fs)


def upc(n):
    return '0' + str(62000000000 + (n * 7919) % 999999999)[:10]


def wrap_seam(c, color='#000000'):
    """the glue seam at the back of a wrapped label: a narrow overlap with a darker edge"""
    c.rect(0, 0, 1.2, c.h_mm, fill=mix(color, '#000000', 0.0), ink=None)


# ================================================================================================ BEER: Old Stump
DIMS['beer'] = dict(r=32.2, frontA=2.62, backA=1.7, labelY=[15, 71], backY=[20, 66], neckY=[93, 108])

@piece('beer_front', 32.4 * 2.62, 56, bg='#efe4c8', sub='paper', k=1.25)
def beer_front(c):
    W, H = c.w_mm, c.h_mm
    green, red, gold = '#1f3d2c', '#a3261f', '#c8a04a'
    c.rect(0, 0, W, H, fill=green)
    c.rect(1.6, 1.6, W - 3.2, H - 3.2, fill='#efe4c8')
    c.rect(2.6, 2.6, W - 5.2, H - 5.2, outline=gold, width=0.45, ink='gold')
    # the lake at dusk in an oval vignette
    c.picture('lake', W / 2 - 19, 6.5, 38, 22, mode='color', mask='oval', feather=0.3, focus=(0.55, 0.5), sat=0.95)
    c.ellipse(W / 2, 17.5, 19, 11, outline=gold, width=0.6, ink='gold')
    c.ellipse(W / 2, 17.5, 20.2, 12.2, outline=green, width=0.35)
    c.banner(W / 2, 33.6, 60, 9.2, red, 'OLD STUMP', 'rye', 7.2, '#f6ecd2', tail=6, curve=-1.2)
    c.text(W / 2, 41.2, 'LAGER  ·  BIÈRE BLONDE', 'cinzel:700', 3.1, green, tracking=0.35)
    c.hrule(W / 2 - 26, 44.2, 52, gold, t=0.35, ink='gold')
    c.text(14, 49.5, '341 mL', 'oswald:500', 2.6, green, anchor='lm')
    c.text(W / 2, 49.5, 'Brasserie du Vieux Chicot · Hearst, Ont.', 'crimson_i', 2.1, INK)
    c.text(W - 14, 49.5, '5% alc./vol.', 'oswald:500', 2.6, green, anchor='rm')
    for x in (8, W - 8):
        art.spruce(c, x, 30, 18, green)
    c.text(W / 2, 4.4, 'EST. 1931', 'cinzel:700', 1.8, red, tracking=0.5)
    c.finish(grain=0.6)
    c.wear_edges(0.6, width=1.2)


@piece('beer_back', 32.4 * 1.7, 46, bg='#efe4c8', sub='paper', k=1.25)
def beer_back(c):
    W, H = c.w_mm, c.h_mm
    c.rect(0, 0, W, H, outline='#1f3d2c', width=0.8)
    c.text(W / 2, 5, 'OLD STUMP', 'rye', 4, '#a3261f')
    back_text(c, 4, 8.5, W - 8, 'Brewed slow and cold on the Mattawishkwia, from two-row barley and northern water. Best poured into a cold glass after a long day in the bush.',
              'Brassée lentement au froid, sur la Mattawishkwia, d\'orge à deux rangs et d\'eau du nord. À verser dans un verre froid après une longue journée dans le bois.', fs=1.75)
    c.rect(4, 31, 18, 10, fill='#ffffff', outline='#1f3d2c', width=0.3)
    c.text(13, 34, 'DÉPÔT 10¢', 'oswald:700', 2.3, '#1f3d2c')
    c.text(13, 38, 'DEPOSIT ONT.', 'oswald:500', 1.7, '#1f3d2c')
    c.barcode(W - 26, 30, 22, 12, upc(1))
    c.inkjet(4, 43, 'BB/MA 27 JA 14', 2.0)
    c.finish(grain=0.6)
    c.wear_edges(0.5, width=1.0)


@piece('beer_neck', TAU * 16.5, 15, bg='#1f3d2c', sub='paper', k=1.25)
def beer_neck(c):
    W, H = c.w_mm, c.h_mm
    c.rect(0, 1.2, W, 0.4, fill='#c8a04a', ink='gold')
    c.rect(0, H - 1.6, W, 0.4, fill='#c8a04a', ink='gold')
    c.text(W / 2, H / 2, 'OLD STUMP', 'rye', 6, '#f0e4c4')
    c.text(W / 2 - 34, H / 2, 'HEARST', 'cinzel:700', 2.6, '#c8a04a', tracking=0.4, ink='gold')
    c.text(W / 2 + 34, H / 2, 'ONTARIO', 'cinzel:700', 2.6, '#c8a04a', tracking=0.4, ink='gold')
    c.finish(grain=0.5)


@piece('beer_cap', 30, 30, bg='#c8a04a', sub='tin')
def beer_cap(c):
    c.ellipse(15, 15, 15, 15, fill='#b8902e', ink='gold')
    c.ellipse(15, 15, 11.5, 11.5, fill='#a3261f')
    art.stump(c, 15, 18.5, 9, '#f0e0b8', '#c8a04a')
    c.arc_text(15, 15, 8.6, 'OLD STUMP', 'cinzel:700', 2.1, '#f0e0b8', start_deg=-90, tracking=0.2)
    for k in range(21):
        a = k * TAU / 21
        c.ellipse(15 + math.cos(a) * 13.6, 15 + math.sin(a) * 13.6, 0.9, 0.9, fill='#8a6a22', ink='gold', emboss=-0.6)
    c.finish(grain=0.4)
    c.scratches(10, 0.5, 4)


# ================================================================================================ COFFEE: Café Bûcheron
DIMS['coffee'] = dict(r=50.5, h=131, labelY=[6, 122])

@piece('coffee', TAU * 50.5, 116, bg='#7d1d18', sub='tin_lacq', k=1.0, kind='wrap')
def coffee(c):
    W, H = c.w_mm, c.h_mm
    red, black, gold, cream = '#7d1d18', '#1c1512', '#c9a24a', '#efe3c4'
    c.rect(0, 0, W, H, fill=red)
    for y in (0, H - 14):
        c.rect(0, y, W, 14, fill=black)
    for y in (13.2, H - 14.8):
        c.rect(0, y, W, 1.6, fill=gold, ink='gold')
    c.rect(0, 15.6, W, 0.5, fill=gold, ink='gold')
    c.rect(0, H - 16.1, W, 0.5, fill=gold, ink='gold')
    # band texts
    for i in range(3):
        x = W * (i + 0.5) / 3
        c.text(x, 7, 'TORRÉFACTION FONCÉE  ·  DARK ROAST', 'cinzel:700', 3.2, gold, tracking=0.5, ink='gold')
        c.text(x, H - 7, '454 g  ·  1 lb  ·  MOULU FIN  ·  FINE GRIND', 'cinzel:700', 3.2, gold, tracking=0.4, ink='gold')
        c.ellipse(W * i / 3, 7, 1, 1, fill=gold, ink='gold')
        c.ellipse(W * i / 3, H - 7, 1, 1, fill=gold, ink='gold')
    cx = W / 2
    # front: cream cartouche with the lake and crossed axes
    c.rect(cx - 52, 21, 104, 74, fill=cream, radius=4)
    c.rect(cx - 50, 23, 100, 70, outline=gold, width=0.8, radius=3, ink='gold')
    c.rect(cx - 48.5, 24.5, 97, 67, outline=red, width=0.35, radius=2.5)
    c.text(cx, 32, 'CAFÉ', 'playfair_sc', 9, red, tracking=1.2)
    c.text(cx, 46, 'BÛCHERON', 'playfair_sc', 15, black, tracking=0.6, maxw=92)
    c.hrule(cx - 40, 54.5, 80, gold, t=0.5, ink='gold')
    c.picture('lake', cx - 21, 57.5, 42, 25, mode='duo', ink='#3a1a14', paper=cream, levels=(0.05, 0.85), mask='oval', feather=0.6, focus=(0.55, 0.45))
    art.crossed_axes(c, cx, 70, 26, '#2a2420', '#8a5a2e')
    c.text(cx, 87.5, 'LUMBERJACK ROAST', 'cinzel:700', 4.4, red, tracking=0.6)
    for sx in (-1, 1):
        for k in range(3):
            art.coffee_bean(c, cx + sx * (40 - k * 3.5), 64 + k * 6, 2.2, sx * 0.6 + k, '#3b2416')
    # sides: back panel story, nutrition, barcode
    lx = cx - 96
    c.text(lx, 26, 'Cowboy coffee', 'yesteryear', 7, gold, anchor='mm', ink='gold')
    back_text(c, lx - 30, 31, 60, 'Bring a pot of water to the boil. Off the heat, add a heaping tablespoon per cup. Stir, wait four minutes, splash in cold water to settle the grounds. Pour slow.',
              'Amener l\'eau à ébullition. Hors du feu, une bonne cuillère à soupe par tasse. Remuer, attendre quatre minutes, un trait d\'eau froide pour faire tomber le marc. Verser doucement.', fs=2.4, color=cream)
    made_in(c, lx - 30, 84, 60, 'Torréfacteur Bûcheron Ltée', 'Sudbury, Ont.', color=cream, fs=2.0)
    rx = cx + 96
    nutri(c, rx - 26, 22, 52, 'coffee', fs=2.6)
    c.barcode(rx - 18, 70, 36, 18, upc(2))
    c.inkjet(rx - 20, 92, 'BB/MA 27 MR 02  L4471', 2.3, color='#efe3c4')
    c.finish(grain=0.5, mottle=0.6)
    c.scratches(26, 0.7, 10)
    c.wear_edges(0.8, edges='tb', width=2.5)


@piece('coffee_lid', 105, 105, bg='#c9a24a', sub='tin', kind='disc')
def coffee_lid(c):
    def centre(c, cx, cy):
        c.ellipse(cx, cy, 30, 30, fill='#7d1d18')
        c.ellipse(cx, cy, 30, 30, outline='#c9a24a', width=0.8, ink='gold')
        art.crossed_axes(c, cx, cy + 1, 34, '#c9a24a', '#c9a24a', ink='gold')
        c.text(cx, cy + 20, 'OUVRIR ICI · OPEN HERE', 'narrow:700', 2.6, '#efe3c4')
    lid_disc(c, 105, 'CAFÉ BÛCHERON · SUDBURY · ONTARIO · DEPUIS 1948 ·', centre, ('#b89040', '#7d1d18', '#6a4a18'))
    c.grease_price(66, 30, '9.00', 9, rot=-12)
    c.finish(grain=0.5)
    c.scratches(30, 0.7, 12)


# ================================================================================================ BEANS: Tante Rita
DIMS['beans'] = dict(r=37.8, h=110, labelY=[8, 104])

@piece('beans', TAU * 37.8, 96, bg='#e6b53c', sub='paper', kind='wrap')
def beans(c):
    W, H = c.w_mm, c.h_mm
    mustard, brown, red, cream = '#e2ad37', '#4a2a16', '#a3321f', '#f4e7c6'
    c.rect(0, 0, W, H, fill=mustard)
    c.rect(0, 0, W, 9, fill=brown)
    c.rect(0, H - 9, W, 9, fill=brown)
    for i in range(int(W // 9) + 1):
        art.maple_leaf(c, i * 9 + 4.5, 4.5, 6, '#c47a2a', rot=0.3 * (i % 3 - 1))
        art.maple_leaf(c, i * 9 + 4.5, H - 4.5, 6, '#c47a2a', rot=-0.3 * (i % 3 - 1))
    cx = W / 2
    c.ellipse(cx, H / 2, 44, 36, fill=cream)
    c.ellipse(cx, H / 2, 42.5, 34.5, outline=brown, width=0.6)
    c.text(cx, 22, "Tante Rita's", 'yesteryear', 10, red)
    c.text(cx, 36, 'FÈVES AU LARD', 'rye', 9.5, brown, maxw=72)
    c.text(cx, 45, 'BAKED BEANS', 'oswald:700', 7, brown, tracking=0.6)
    c.hrule(cx - 22, 50.5, 44, red, t=0.5)
    c.text(cx, 55.5, 'au sirop d\'érable · with maple syrup', 'crimson_i', 3.4, INK)
    # a stoneware bean crock (cream belly, brown glaze) with beans spilling
    art.bean_crock(c, cx, 73, 22)
    for k, (bx, by, rt) in enumerate([(-15, 71, 0.4), (-19, 68, -0.6), (14, 72, 1.0), (18, 69, 0.2), (-12, 74, 2.0), (16, 74.5, -0.4)]):
        art.bean(c, cx + bx, by, 1.9, rt, '#9a4a26', '#5a2410')
    c.text(cx, 79.5, '398 mL', 'oswald:600', 3.6, brown)
    # back panels
    nutri(c, cx - 98, 13, 46, 'beans', fs=2.2)
    lx = cx + 56
    c.text(lx + 20, 15, 'INGREDIENTS', 'oswald:700', 2.6, brown, anchor='mm')
    c.para(lx, 18, 40, 'White pea beans, water, maple syrup, sugar, salt pork, molasses, onion, mustard, spices.', 'crimson', 2.3, INK)
    c.text(lx + 20, 34, 'INGRÉDIENTS', 'oswald:700', 2.6, brown, anchor='mm')
    c.para(lx, 37, 40, 'Haricots blancs, eau, sirop d\'érable, sucre, lard salé, mélasse, oignon, moutarde, épices.', 'crimson_i', 2.3, INK)
    made_in(c, lx, 55, 40, 'Conserverie Tante Rita', 'Kapuskasing, Ont.', fs=1.9)
    c.barcode(lx + 4, 66, 30, 15, upc(3))
    c.price_sticker(cx + 52, 80, '$4.00', rot=-6)
    c.finish(grain=0.7, fade=0.15)
    c.wear_edges(0.9, edges='tb', width=2.2)
    c.stain(cx - 60, 70, 7, amt=0.12)


@piece('can_end', 80, 80, bg='#b9b7b0', sub='tin', kind='disc')
def can_end(c):
    c.ellipse(40, 40, 40, 40, fill='#b4b2ab')
    for rr, e in ((39, 0.6), (35, -0.7), (31, 0.4), (24, -0.3), (16, 0.3)):
        c.ellipse(40, 40, rr, rr, outline=mix('#b4b2ab', '#ffffff' if e > 0 else '#000000', 0.12), width=0.9, ink='silver', emboss=e)
    c.inkjet(28, 44, 'L 6R14', 2.6)
    c.finish(grain=0.4)
    c.scratches(18, 0.4, 8)


@piece('tin_plain', 60, 60, bg='#b7b4ab', sub='tin')
def tin_plain(c):
    for i in range(60):
        c.rect(0, i, 60, 0.5, fill=mix('#b7b4ab', '#d8d6cf' if i % 3 else '#9a978e', 0.3), ink='silver')
    c.finish(grain=0.5)
    c.scratches(20, 0.3, 10)


@piece('tin_gold', 60, 60, bg='#b8913f', sub='tin')
def tin_gold(c):
    for i in range(60):
        c.rect(0, i, 60, 0.5, fill=mix('#b8913f', '#d8b468' if i % 3 else '#8a6a28', 0.3), ink='gold')
    c.finish(grain=0.5)
    c.scratches(16, 0.35, 10)


# ================================================================================================ SYRUP: Cabane Lapointe
DIMS['syrup'] = dict(w=130, h=170, d=55)

@piece('syrup', 2 * 130 + 2 * 55, 170, bg='#f3eee2', sub='tin_lacq', k=0.95, kind='band')
def syrup(c):
    W, H = c.w_mm, c.h_mm
    red, cream, gold, ink = '#9e2a22', '#f4ecd8', '#c9a24a', '#2a1a14'

    def face(x0, back=False):
        c.rect(x0, 0, 130, H, fill=red)
        c.rect(x0 + 5, 5, 120, H - 10, fill=cream)
        c.rect(x0 + 7, 7, 116, H - 14, outline=gold, width=0.8, ink='gold')
        if not back:
            c.picture('snowfield', x0 + 9, 30, 112, 74, mode='color', sat=0.85, focus=(0.5, 0.25))
            # the sugar bush and the shack on the snow
            art.sugar_shack(c, x0 + 52, 96, 34, '#6a3420', '#3a2a22', '#f6f3ec')
            for tx, th in ((x0 + 18, 58), (x0 + 34, 50), (x0 + 98, 60), (x0 + 112, 46)):
                art.sap_bucket_tree(c, tx, 101, th, '#3e3026')
            art.spruce(c, x0 + 120, 99, 30, '#26352a', snow='#f2f0ea')
            c.rect(x0 + 9, 30, 112, 74, outline=ink, width=0.5)
            c.text(x0 + 65, 17, 'CABANE LAPOINTE', 'playfair_sc', 9.5, red, tracking=0.5, maxw=110)
            c.text(x0 + 65, 25.5, 'Mattice · Ontario', 'crimson_i', 4, ink)
            c.banner(x0 + 65, 113, 112, 13, red, 'SIROP D\'ÉRABLE PUR', 'playfair_sc', 8, cream, tail=7)
            c.text(x0 + 65, 127.5, 'PURE MAPLE SYRUP', 'cinzel:700', 6.5, ink, tracking=1.0)
            art.maple_leaf(c, x0 + 22, 143, 14, red)
            art.maple_leaf(c, x0 + 108, 143, 14, red)
            c.text(x0 + 65, 139, 'Canada No.1  ·  Ambré / Amber', 'oswald:500', 4.0, ink)
            c.text(x0 + 65, 147, 'Goût riche · Rich taste', 'crimson_i', 3.6, ink)
            c.text(x0 + 65, 157, '540 mL', 'oswald:700', 5, red)
        else:
            c.text(x0 + 65, 18, 'Grands-pères dans le sirop', 'yesteryear', 9, red)
            c.text(x0 + 65, 26, 'MAPLE DUMPLINGS', 'cinzel:700', 4.2, ink, tracking=0.6)
            back_text(c, x0 + 14, 32, 102, 'Bring 2 cups of syrup and 1 cup of water to a simmer in a wide pot. Mix 1½ cups flour, 2 tsp baking powder, a pinch of salt, 3 tbsp butter and ¾ cup milk. Drop by spoonfuls into the syrup, cover, and do not lift the lid for 15 minutes.',
                      'Amener 2 tasses de sirop et 1 tasse d\'eau à frémissement. Mélanger 1½ tasse de farine, 2 c. à thé de poudre à pâte, une pincée de sel, 3 c. à soupe de beurre et ¾ tasse de lait. Laisser tomber par cuillerées dans le sirop, couvrir, et ne pas soulever le couvercle pendant 15 minutes.', fs=4.4)
            art.maple_leaf(c, x0 + 65, 136, 30, red, vein=cream)
            made_in(c, x0 + 14, 156, 102, 'Cabane à sucre Lapointe et fils', 'Mattice, Ont.', fs=2.6, align='c')

    def side(x0, k):
        c.rect(x0, 0, 55, H, fill=red)
        c.rect(x0 + 3, 3, 49, H - 6, outline=gold, width=0.6, ink='gold')
        if k == 0:
            nutri(c, x0 + 5.5, 12, 44, 'syrup', fs=2.5)
            c.barcode(x0 + 9, 128, 37, 20, upc(4))
        else:
            for i in range(5):
                art.maple_leaf(c, x0 + 27.5, 22 + i * 30, 16, mix(red, '#000000', 0.25) if i % 2 else gold, rot=(i - 2) * 0.2, ink='gold' if i % 2 == 0 else 'ink')
            c.text(x0 + 27.5, 160, 'Récolte 2026', 'crimson_i', 3.4, cream)
    face(0)
    side(130, 0)
    face(185, back=True)
    side(315, 1)
    c.grease_price(165, 8, '11.00', 7, color='#f4ecd8', rot=-4)
    c.finish(grain=0.4, mottle=0.5)
    c.scratches(30, 0.6, 14)
    for x in (0, 130, 185, 315, W):
        c.wear_line([(x, 0), (x, H)], width=2.2, amt=0.7)
    c.wear_edges(0.7, edges='tb', width=3)


# ================================================================================================ COOKIES: Mme Pruneau
DIMS['cookies'] = dict(r=98.5, h=60, lidR=101.5, lidY=[56, 82])

@piece('cookies', TAU * 98.5, 52, bg='#1d2c4a', sub='tin_lacq', k=0.75, kind='wrap')
def cookies(c):
    W, H = c.w_mm, c.h_mm
    navy, gold, cream, red = '#1d2c4a', '#c9a24a', '#efe3c4', '#9a2a22'
    c.rect(0, 0, W, H, fill=navy)
    c.rect(0, 3, W, 0.8, fill=gold, ink='gold')
    c.rect(0, H - 3.8, W, 0.8, fill=gold, ink='gold')
    n = 6
    for i in range(n):
        x = W * (i + 0.5) / n
        c.rect(x - 38, 7, 76, H - 14, fill=cream, radius=3)
        c.rect(x - 36.5, 8.5, 73, H - 17, outline=gold, width=0.5, radius=2.4, ink='gold')
        if i % 2 == 0:
            c.text(x, 17, 'Mme Pruneau', 'vibes', 9, red)
            c.text(x, 29, 'BISCUITS À L\'AVOINE', 'playfair_sc', 5.2, navy, tracking=0.4, maxw=68)
            c.text(x, 36, 'OATMEAL COOKIES  ·  12', 'cinzel:700', 3.2, navy, tracking=0.4)
        else:
            c.picture('cows_jacque', x - 33, 10, 66, 32, mode='duo', ink='#1d2c4a', paper=cream, levels=(0.1, 0.9), mask='round')
        for sx in (-1, 1):
            art.oat_sprig(c, x + sx * 33, H - 9, 14, sx * 0.4, gold, ink='gold')
    c.finish(grain=0.4, mottle=0.4)
    c.scratches(40, 0.7, 12)
    c.wear_edges(0.9, edges='tb', width=2)


@piece('cookies_band', TAU * 101.5, 24, bg='#1d2c4a', sub='tin_lacq', k=0.75, kind='wrap')
def cookies_band(c):
    W, H = c.w_mm, c.h_mm
    c.rect(0, 2, W, 0.6, fill='#c9a24a', ink='gold')
    c.rect(0, H - 2.6, W, 0.6, fill='#c9a24a', ink='gold')
    for i in range(int(W // 22)):
        x = i * 22 + 11
        art.oat_sprig(c, x, 18, 11, 0.6 * (1 if i % 2 else -1), '#c9a24a', ink='gold')
        c.ellipse(x + 11, H / 2, 1, 1, fill='#9a2a22')
    c.finish(grain=0.4)
    c.scratches(30, 0.7, 10)
    c.wear_edges(1.0, edges='tb', width=1.5)


@piece('cookies_lid', 203, 203, bg='#1d2c4a', sub='tin_lacq', k=0.75, kind='disc')
def cookies_lid(c):
    cx = cy = 101.5
    navy, gold, cream, red = '#1d2c4a', '#c9a24a', '#efe3c4', '#9a2a22'
    c.ellipse(cx, cy, 101.5, 101.5, fill=navy)
    c.ellipse(cx, cy, 96, 96, outline=gold, width=1.5, ink='gold', emboss=0.6)
    for k in range(36):
        a = k * TAU / 36
        art.oat_sprig(c, cx + math.cos(a) * 88, cy + math.sin(a) * 88, 9, a + math.pi / 2, gold, ink='gold')
    c.ellipse(cx, cy, 76, 76, fill=cream)
    c.ellipse(cx, cy, 74, 74, outline=gold, width=1, ink='gold')
    c.picture('lake', cx - 58, cy - 46, 116, 66, mode='color', mask='oval', feather=1.0, sat=0.9)
    c.ellipse(cx, cy - 13, 58, 33, outline=navy, width=0.6)
    c.text(cx, cy + 32, 'Mme Pruneau', 'vibes', 22, red)
    c.text(cx, cy + 46, 'BISCUITS À L\'AVOINE · OATMEAL COOKIES', 'cinzel:700', 4.2, navy, tracking=0.4, maxw=96)
    c.text(cx, cy + 55, 'Magasin général · Kettle Lake', 'crimson_i', 4.4, '#3a2a20')
    c.price_sticker(cx + 52, cy - 58, '$7.00', w=26, h=13, rot=10)
    c.finish(grain=0.4, mottle=0.5)
    c.scratches(60, 0.8, 18)


# ================================================================================================ JERKY: Le Bœuf Têtu
DIMS['jerky'] = dict(w=120, h=180, d=20)

@piece('jerky', 240, 180, bg='#b48a5a', sub='kraft', k=0.85, kind='pouch')
def jerky(c):
    W, H = c.w_mm, c.h_mm
    red, black, cream = '#8e1f17', '#1b1612', '#f0e2c2'
    # front
    c.rect(0, 0, 120, 14, fill=black)
    c.text(60, 7, '· DÉCHIRER ICI · TEAR HERE ·', 'narrow:600', 2.6, cream, tracking=0.4)
    c.rect(0, 14.5, 120, 0.4, fill=black)
    c.rect(4, 20, 112, 30, fill=red)
    c.text(60, 29, 'LE BŒUF', 'rye', 12, cream, tracking=0.6)
    c.text(60, 43, 'TÊTU', 'rye', 15, cream, tracking=1.5)
    c.picture('bull', 6, 50, 108, 70, mode='ink', ink=black, levels=(0.25, 0.92), fit='contain', focus=(0.5, 0.5))
    c.banner(60, 124, 104, 12, black, 'STUBBORN BEEF JERKY', 'oswald:700', 7, cream, tail=6)
    c.text(60, 137, 'BŒUF SÉCHÉ  ·  POIVRÉ  ·  PEPPERED', 'cinzel:700', 4, black, tracking=0.5)
    c.hrule(14, 142, 92, red, t=0.6)
    c.text(60, 149, 'Fumé au bois d\'érable · Maple-smoked', 'crimson_i', 4.4, black)
    c.starburst(98, 96, 13, 18, '#d8a23a')
    c.text(98, 92.5, 'TOUGH', 'oswald:700', 3.6, black)
    c.text(98, 97, 'AS A', 'oswald:500', 2.8, black)
    c.text(98, 101.5, 'BOOT', 'oswald:700', 3.6, black)
    c.text(60, 165, '80 g', 'oswald:700', 6, black)
    c.text(10, 172, 'Moonbeam, Ont.', 'crimson_i', 3, black, anchor='lm')
    # back
    bx = 120
    c.rect(bx, 0, 120, 14, fill=black)
    c.text(bx + 60, 7, '· DÉCHIRER ICI · TEAR HERE ·', 'narrow:600', 2.6, cream, tracking=0.4)
    c.text(bx + 60, 24, 'LE BŒUF TÊTU', 'rye', 7, red)
    back_text(c, bx + 8, 31, 104, 'Strips of Northern Ontario beef, marinated three days in maple, pepper and spite, then smoked low over sugar maple until they give up. Chew slowly. Share with nobody.',
              'Lanières de bœuf du Nord de l\'Ontario, marinées trois jours dans l\'érable, le poivre et la rancune, puis fumées doucement à l\'érable jusqu\'à ce qu\'elles abandonnent. Mâcher lentement. Ne partager avec personne.', fs=3.4)
    nutri(c, bx + 8, 92, 56, 'jerky', fs=2.6)
    c.barcode(bx + 72, 128, 40, 20, upc(5))
    c.para(bx + 72, 100, 40, 'Keep in a cool, dry place. Refrigerate after opening. / Conserver au frais et au sec. Réfrigérer après ouverture.', 'narrow:500', 2.4, black)
    c.inkjet(bx + 72, 154, 'BB/MA 27 FE 21', 2.5)
    made_in(c, bx + 8, 160, 104, 'Les Viandes Têtues', 'Moonbeam, Ont.', fs=2.6)
    c.price_sticker(96, 158, '$6.00', rot=8)
    c.finish(grain=0.8)
    c.crinkle(1.0, 8, 24)
    c.crease([(0, 15.5), (W, 15.5)], depth=1.2, width=0.8)
    c.crease([(0, H - 10), (W, H - 10)], depth=0.8, width=1.2)
    c.wear_edges(0.5, width=2)


# ================================================================================================ MATCHES: Feu Follet
DIMS['matches'] = dict(w=110, h=30, d=65)

@piece('matches', 110, 65 + 30 + 65 + 30, bg='#e9c22e', sub='board', kind='sleeve')
def matches(c):
    W = c.w_mm
    yel, black, red, cream = '#e8bf2a', '#1b1612', '#b22a1e', '#f4e8c8'
    # rows: [top 65][striker side 30][bottom 65][striker side 30]
    c.rect(0, 0, W, 65, fill=yel)
    c.rect(3, 3, W - 6, 59, outline=black, width=0.8)
    c.rect(4.5, 4.5, W - 9, 56, outline=black, width=0.3)
    art.flame(c, 26, 46, 30, red, '#f6d45a')
    c.ellipse(26, 47, 6, 2, fill=black)
    c.text(70, 17, 'FEU FOLLET', 'sancreek', 11, black, maxw=72)
    c.banner(70, 30, 70, 8, red, 'STRIKE ANYWHERE', 'oswald:700', 4.6, cream, tail=4)
    c.text(70, 39.5, 'FROTTER PARTOUT', 'oswald:700', 4.2, black, tracking=0.4)
    c.text(70, 48, '250 allumettes · matches', 'crimson_i', 3.2, black)
    c.text(70, 55.5, 'Trois-Rivières · Québec', 'cinzel:700', 2.4, black, tracking=0.3)
    for y0 in (65, 160):
        c.rect(0, y0, W, 30, fill='#5a2a1c')
        c.rect(0, y0, W, 2, fill=black)
        c.rect(0, y0 + 28, W, 2, fill=black)
    c.rect(0, 95, W, 65, fill=yel)
    c.text(W / 2, 104, 'WARNING · ATTENTION', 'oswald:700', 4, red)
    c.para(8, 109, W - 16, 'Keep away from children. Strike away from body. Close cover before striking. Do not use near gasoline.', 'narrow:500', 2.7, black, align='c')
    c.para(8, 122, W - 16, 'Garder hors de la portée des enfants. Frotter loin du corps. Ne pas utiliser près de l\'essence.', 'narrow:500', 2.7, black, align='c')
    c.barcode(W / 2 - 17, 136, 34, 16, upc(6))
    c.finish(grain=0.7)
    # the striker grit (rough, bumpy)
    for y0 in (65, 160):
        for i in range(600):
            x, y = c.rng.random() * W, y0 + 3 + c.rng.random() * 24
            c.ellipse(x, y, 0.25, 0.25, fill=mix('#3a1a10', '#8a5a3a', c.rng.random()), ink='matte', emboss=0.4 * (c.rng.random() - 0.3))
        for i in range(8):
            x = 10 + c.rng.random() * (W - 20)
            c.line([(x, y0 + 5 + c.rng.random() * 8), (x + 6 + c.rng.random() * 10, y0 + 15 + c.rng.random() * 8)], '#7a5a4a', 0.6, ink='matte')
    for y in (65, 95, 160):
        c.wear_line([(0, y), (W, y)], width=1.5, amt=0.6)
    c.wear_edges(0.6, edges='lr', width=1.5)
    c.price_sticker(92, 56, '$3.00', w=18, h=9, rot=-4)


# ================================================================================================ BATTERIES: Voltigeur
DIMS['batteries'] = dict(r=17, h=61, band=[74, 30, 36])

@piece('battery', TAU * 17, 56, bg='#26422f', sub='film', kind='wrap')
def battery(c):
    W, H = c.w_mm, c.h_mm
    green, cream, gold = '#24402e', '#f1e6c6', '#d9b04a'
    c.rect(0, 0, W, H, fill=green)
    c.rect(0, 0, W, 10, fill=cream)
    c.rect(0, 10, W, 0.8, fill=gold, ink='gold')
    cx = W / 2
    c.text(cx, 5.5, '+  1.5 V  ·  D  ·  LR20', 'oswald:700', 4.4, green, tracking=0.4)
    art.bolt(c, cx, 24, 18, gold, ink='gold')
    c.text(cx, 38, 'VOLTIGEUR', 'graduate', 7.2, cream, tracking=0.4, maxw=W * 0.45)
    c.text(cx, 45, 'ALKALINE · ALCALINE', 'oswald:500', 3.2, gold, tracking=0.4)
    c.text(cx - 34, 30, 'Made in Canada / Fabriqué au Canada. Do not recharge, dispose of in fire, or mix with used batteries. Ne pas recharger.', 'narrow:500', 1.7, cream, maxw=32, anchor='mm')
    c.para(cx + 18, 22, 30, 'Insert with + toward the lens. Expires 2031 / Expire en 2031.', 'narrow:500', 2.0, cream)
    c.text(cx, 52, '—', 'oswald:700', 4, cream)
    c.finish(grain=0.3)
    c.scratches(10, 0.4, 6)


@piece('battery_band', 2 * 74 + 2 * 36, 30, bg='#f1e6c6', sub='board', kind='band')
def battery_band(c):
    green, gold = '#24402e', '#d9b04a'
    for x0, w, front in ((0, 74, True), (74, 36, False), (110, 74, False), (184, 36, False)):
        c.rect(x0, 0, w, 30, fill='#f1e6c6')
        if front:
            c.rect(x0, 0, w, 7, fill=green)
            c.text(x0 + w / 2, 3.6, '2 × D', 'oswald:700', 4.6, '#f1e6c6')
            c.text(x0 + w / 2, 14, 'VOLTIGEUR', 'graduate', 6.4, green, maxw=w - 6)
            c.text(x0 + w / 2, 21, '2 PILES ALCALINES · 2 ALKALINE', 'oswald:500', 2.6, green, maxw=w - 6)
            art.bolt(c, x0 + 8, 21, 8, gold, ink='gold')
            c.price_sticker(x0 + w - 12, 25, '$6.00', w=18, h=8)
        elif w == 74:
            c.barcode(x0 + 6, 4, 30, 18, upc(7))
            c.para(x0 + 40, 4, 30, 'Mississauga, Ont. Keep away from children / Garder hors de la portée des enfants.', 'narrow:500', 2.1, green)
        else:
            art.bolt(c, x0 + w / 2, 15, 18, green)
    c.finish(grain=0.6)
    for x in (74, 110, 184):
        c.wear_line([(x, 0), (x, 30)], width=1.2, amt=0.5)


# ================================================================================================ EGGS
DIMS['eggs'] = dict(w=155, h=66, d=105)

@piece('eggs_label', 120, 80, bg='#f3ead2', sub='paper')
def eggs_label(c):
    W, H = c.w_mm, c.h_mm
    blue, red = '#24406a', '#a52a20'
    c.rect(2, 2, W - 4, H - 4, outline=blue, width=0.6)
    c.picture('hen', 6, 8, 42, 54, mode='duo', ink='#2a2a36', paper='#f3ead2', levels=(0.15, 0.95), mask='oval', feather=0.8, focus=(0.4, 0.6))
    c.text(84, 14, 'ŒUFS FRAIS', 'playfair_sc', 8.5, red, maxw=66)
    c.text(84, 23.5, 'FRESH EGGS', 'cinzel:700', 5.6, blue, tracking=0.6)
    c.hrule(54, 29, 60, blue, t=0.4)
    c.text(84, 35, 'Catégorie A · Grade A', 'oswald:600', 4, blue)
    c.text(84, 42, 'GROS · LARGE', 'oswald:700', 5.6, INK)
    c.text(84, 50, 'Poules de Pruneau', 'yesteryear', 7.5, red)
    c.text(84, 58, '6 ŒUFS · EGGS', 'oswald:500', 3.6, blue, tracking=0.4)
    c.para(6, 66, 70, 'Keep refrigerated · Garder au froid. Kettle Lake, Ont.', 'narrow:500', 2.6, blue)
    c.inkjet(80, 66, 'MA/BB DE 19', 2.6, color='#5a2a8a')
    c.rect(78, 71, 36, 5, fill='#ffffff', outline=blue, width=0.2)
    c.text(96, 73.5, 'Lot 04-ON-1127', 'mono', 2.4, INK)
    c.price_sticker(104, 64, '$5.00', w=18, h=9, rot=-6)
    c.finish(grain=0.7)
    c.wear_edges(0.6, width=1.8)


@piece('pulp', 90, 90, bg='#b9b3a5', sub='pulp')
def pulp(c):
    c.finish(grain=1.6)
    rs = c.rng
    for i in range(400):
        c.ellipse(rs.random() * 90, rs.random() * 90, 0.3 + rs.random() * 0.6, 0.2 + rs.random() * 0.3, fill=mix('#b9b3a5', '#8a8476' if rs.random() < 0.6 else '#d8d2c4', 0.6), ink='matte', emboss=(rs.random() - 0.5) * 0.6)


# ================================================================================================ MEAT COUNTER LABELS (Pruneau's scale)
def scale_label(c, name_en, name_fr, kg, per_kg, price, n, icon=None):
    W, H = c.w_mm, c.h_mm
    red = '#b0281e'
    c.rect(0, 0, W, 9, fill=red)
    c.text(W / 2, 4.5, 'PRUNEAU · BOUCHERIE · BUTCHER', 'oswald:700', 3.6, '#ffffff', tracking=0.3, maxw=W - 4)
    c.text(3, 14, name_en, 'narrow:700', 4.4, INK, anchor='lm', maxw=W - 6)
    c.text(3, 19.5, name_fr, 'narrow:500', 3.6, INK, anchor='lm', maxw=W - 6)
    c.rect(3, 23, W - 6, 0.3, fill=INK)
    c.text(3, 26.5, 'NET kg', 'narrow:600', 2.2, INK, anchor='lm')
    c.text(W * 0.36, 26.5, '$/kg', 'narrow:600', 2.2, INK, anchor='lm')
    c.text(W - 3, 26.5, 'TOTAL', 'narrow:600', 2.2, INK, anchor='rm')
    c.text(3, 31.5, kg, 'oswald:500', 4.4, INK, anchor='lm')
    c.text(W * 0.36, 31.5, per_kg, 'oswald:500', 4.4, INK, anchor='lm')
    c.text(W - 3, 31.5, price, 'oswald:700', 6, INK, anchor='rm')
    c.barcode(3, 35, W * 0.48, H - 36, '2' + str(10000 + n * 37)[:5] + '00' + price.replace('$', '').replace('.', '').rjust(3, '0'))
    c.text(W * 0.76, 38, 'Garder au froid', 'narrow:500', 2.3, INK)
    c.text(W * 0.76, 41.5, 'Keep refrigerated', 'narrow:500', 2.3, INK)
    c.inkjet(W * 0.56, H - 4.2, 'EMB 26 DE 01', 2.0)
    c.finish(grain=0.3, fibre=False)


@piece('lbl_bacon', 62, 48, bg='#fbfaf6', sub='coated')
def lbl_bacon(c):
    scale_label(c, 'PEAMEAL BACK BACON', 'BACON DE DOS À LA SEMOULE', '0.510', '17.65', '$9.00', 1)


@piece('lbl_beef', 62, 48, bg='#fbfaf6', sub='coated')
def lbl_beef(c):
    scale_label(c, 'LEAN GROUND BEEF', 'BŒUF HACHÉ MAIGRE', '0.454', '17.62', '$8.00', 2)


@piece('lbl_sausage', 62, 48, bg='#fbfaf6', sub='coated')
def lbl_sausage(c):
    scale_label(c, 'PORK SAUSAGES (4)', 'SAUCISSES DE PORC (4)', '0.450', '15.56', '$7.00', 3)


@piece('lbl_bread', 50, 34, bg='#f3ead2', sub='paper')
def lbl_bread(c):
    W, H = c.w_mm, c.h_mm
    c.rect(1.2, 1.2, W - 2.4, H - 2.4, outline='#7a3a1a', width=0.5, radius=2)
    c.text(W / 2, 7.5, 'Bannock', 'yesteryear', 8.5, '#7a3a1a')
    c.text(W / 2, 15.5, 'FAIT CE MATIN', 'oswald:700', 3.6, INK, tracking=0.3)
    c.text(W / 2, 20.5, 'MADE THIS MORNING', 'oswald:500', 3, INK, tracking=0.3)
    c.text(W / 2, 27.5, 'Pruneau · $5.00', 'crimson_i', 3.6, '#7a3a1a')
    c.finish(grain=0.6)


@piece('butcher', 90, 90, bg='#efe2d8', sub='paper')
def butcher(c):
    c.finish(grain=1.2)
    c.crinkle(1.2, 10, 30)
    c.stain(30, 60, 10, '#c08a80', 0.18)
    c.stain(65, 25, 6, '#c08a80', 0.12)


@piece('foam', 60, 60, bg='#f2f1ec', sub='plastic')
def foam(c):
    for i in range(500):
        c.ellipse(c.rng.random() * 60, c.rng.random() * 60, 0.6, 0.6, outline='#e2e0da', width=0.12, ink=None, emboss=0)
    c.finish(grain=0.8, fibre=False)


@piece('film', 40, 40, bg='#ffffff', sub='film')
def film(c):
    c.crinkle(1.2, 5, 20)


# ================================================================================================ NUTS, ROPE, FATWOOD, KINDLING, BANNOCK MIX
DIMS['nuts'] = dict(w=80, h=130, d=40)

@piece('nuts', 160, 130, bg='#b78d5c', sub='kraft', kind='pouch')
def nuts(c):
    red = '#8e2a1e'
    for x0 in (0, 80):
        c.rect(x0 + 10, 40, 60, 56, outline=red, width=0.8, radius=3)
        c.text(x0 + 40, 52, 'NOISETTES', 'alfa', 8, red, maxw=54)
        c.text(x0 + 40, 61, 'GRILLÉES', 'alfa', 6.4, red)
        c.text(x0 + 40, 70, 'ROASTED HAZELNUTS', 'oswald:700', 4, INK, tracking=0.3)
        c.text(x0 + 40, 79, '150 g · Pruneau', 'crimson_i', 4, INK)
        c.text(x0 + 40, 88, 'Peut contenir des noix · May contain nuts. Obviously.', 'narrow:500', 2.4, INK, maxw=54)
    c.price_sticker(40, 108, '$4.00', rot=-8)
    c.finish(grain=1.0)
    c.crinkle(1.4, 8, 30)
    c.crease([(0, 20), (160, 20)], 1.2, 1.2)
    c.wear_edges(0.5, width=2)


@piece('rope_band', 140, 75, bg='#e6d6b0', sub='paper', kind='band')
def rope_band(c):
    blue = '#22406a'
    c.rect(0, 0, 140, 75, fill='#e6d6b0')
    c.rect(0, 0, 40, 75, fill=blue)
    c.text(20, 12, 'MANILLE', 'graduate', 6.2, '#f2e6c8', maxw=36)
    c.text(20, 22, 'MANILA ROPE', 'oswald:700', 3.8, '#f2e6c8')
    c.text(20, 38, '15 m', 'oswald:700', 12, '#f2e6c8')
    c.text(20, 49, '10 mm · ⅜"', 'oswald:500', 4.4, '#f2e6c8')
    c.text(20, 58, 'charge de travail', 'crimson_i', 3, '#f2e6c8')
    c.text(20, 62.5, 'working load 120 kg', 'crimson_i', 3, '#f2e6c8')
    c.text(20, 70, '$14.00', 'oswald:700', 4.4, '#f5c04a')
    c.text(55, 37.5, 'Cordages Nord-Ouest', 'crimson_i', 3.6, blue, rot=90)
    c.barcode(72, 25, 26, 25, upc(8))
    c.text(120, 37.5, 'Do not use for climbing · Ne pas utiliser pour l\'escalade', 'narrow:500', 2.8, blue, rot=90, maxw=70)
    c.finish(grain=0.8)
    for x in (40, 70, 110):
        c.wear_line([(x, 0), (x, 75)], width=1.5, amt=0.6)


@piece('fatwood_band', 4 * 74, 30, bg='#a3321f', sub='paper', kind='band')
def fatwood_band(c):
    cream = '#f2e4c4'
    for i in range(4):
        x0 = i * 74
        c.rect(x0 + 2, 2, 70, 26, outline=cream, width=0.5)
        if i % 2 == 0:
            art.flame(c, x0 + 12, 24, 16, '#f6c443', '#fff0b0')
            c.text(x0 + 44, 10.5, 'BOIS GRAS', 'rye', 6.6, cream)
            c.text(x0 + 44, 18.5, 'FATWOOD FIRE STARTER', 'oswald:700', 3.2, cream, tracking=0.2)
            c.text(x0 + 44, 24, 'allume-feu naturel · lights wet', 'crimson_i', 2.8, cream)
        else:
            c.barcode(x0 + 6, 5, 26, 20, upc(9))
            c.text(x0 + 52, 12, '$7.00', 'oswald:700', 7, '#f6c443')
            c.text(x0 + 52, 21, 'Pin résineux · Ont.', 'crimson_i', 3, cream)
    c.finish(grain=0.8)


@piece('kindling_tag', 64, 40, bg='#e9dcc0', sub='board')
def kindling_tag(c):
    c.ellipse(7, 20, 2.5, 2.5, fill='#8a7a60', outline='#5a4a30', width=0.4)
    c.text(36, 11, 'PETIT BOIS', 'typewriter', 7.4, INK)
    c.text(36, 20, 'KINDLING', 'typewriter', 6, INK)
    c.text(36, 30, 'sec · dry · $2', 'hand', 5, '#2a3a8a', rot=-3)
    c.finish(grain=0.9)
    c.wear_edges(0.8, width=2)


DIMS['bannock_mix'] = dict(w=130, h=200, d=85)

@piece('bannock_mix', 2 * 130 + 2 * 85, 200, bg='#b98f5e', sub='kraft', k=0.8, kind='bag')
def bannock_mix(c):
    red, black = '#8e2a1e', '#1b1612'
    c.rect(10, 26, 110, 140, outline=red, width=1.2)
    c.rect(13, 29, 104, 134, outline=red, width=0.4)
    c.text(65, 44, 'MÉLANGE À', 'alfa', 9, red)
    c.text(65, 60, 'BANNIQUE', 'alfa', 14, red, maxw=100)
    c.text(65, 74, 'BANNOCK MIX', 'oswald:700', 9, black, tracking=0.6)
    for k in range(5):
        art.wheat_ear(c, 30 + k * 17.5, 132, 46, (k - 2) * 0.18, '#3a2a1a')
    c.text(65, 146, 'Ajouter de l\'eau · Just add water', 'crimson_i', 5, black)
    c.text(65, 156, '900 g', 'oswald:700', 6, red)
    bx = 130 + 85
    c.text(bx + 65, 32, 'Bannock in a pan', 'yesteryear', 11, red)
    back_text(c, bx + 10, 42, 110, 'Stir 2 cups of mix with ¾ cup of water to a soft dough. Pat it flat in a greased cast-iron pan and fry on medium coals, 8 minutes a side, till it sounds hollow.',
              'Mélanger 2 tasses de mélange et ¾ tasse d\'eau jusqu\'à obtenir une pâte souple. Aplatir dans une poêle en fonte graissée, cuire sur la braise 8 minutes par côté, jusqu\'à ce qu\'elle sonne creux.', fs=4)
    nutri(c, 135, 30, 72, 'flour', fs=3.2)
    c.barcode(bx + 30, 150, 50, 28, upc(10))
    made_in(c, bx + 10, 184, 110, 'Pruneau · Magasin général', 'Kettle Lake, Ont.', fs=3)
    c.price_sticker(100, 182, '$6.00', rot=6)
    c.finish(grain=1.0)
    c.crinkle(0.8, 14, 20)
    for x in (130, 215, 345):
        c.crease([(x, 0), (x, 200)], 1.0, 1.5)
    c.crease([(0, 16), (430, 16)], 1.2, 1.5)
    c.wear_edges(0.6, width=3)


# ================================================================================================ CHARCOAL, COAL
DIMS['charcoal_sack'] = dict(w=280, h=320, d=130)

@piece('charcoal', 2 * 280 + 2 * 130, 320, bg='#b48958', sub='kraft', k=0.55, kind='bag')
def charcoal(c):
    black, red = '#1b1612', '#a3321f'
    for x0 in (0, 410):
        c.rect(x0 + 18, 40, 244, 240, outline=black, width=2)
        c.text(x0 + 140, 78, 'CHARBON', 'alfa', 34, black, maxw=220)
        c.text(x0 + 140, 112, 'DE BOIS FRANC', 'alfa', 18, black, maxw=220)
        c.rect(x0 + 30, 128, 220, 22, fill=red)
        c.text(x0 + 140, 139, 'HARDWOOD LUMP CHARCOAL', 'oswald:700', 12, '#f2e4c4', tracking=0.6, maxw=210)
        art.flame(c, x0 + 140, 232, 70, red, '#e8a23a')
        c.text(x0 + 140, 258, 'Érable et chêne · Maple and oak', 'crimson_i', 10, black)
        c.text(x0 + 140, 272, '4 kg', 'oswald:700', 12, black)
    for x0 in (280, 690):
        c.para(x0 + 10, 60, 110, 'Danger: carbon monoxide. Never use indoors or in a tent. / Danger : monoxyde de carbone. Ne jamais utiliser à l\'intérieur ou dans une tente.', 'oswald:500', 6, red, align='c')
        c.barcode(x0 + 25, 200, 80, 40, upc(11))
    c.price_sticker(240, 300, '$7.00', w=30, h=15, rot=-6)
    c.finish(grain=1.2)
    c.crinkle(1.2, 30, 26)
    c.grime(0.8)
    for x in (280, 410, 690):
        c.crease([(x, 0), (x, 320)], 1.0, 2.5)


@piece('coal_print', 240, 170, bg='#8f7a5c', sub='cloth', k=0.6)
def coal_print(c):
    c.picture('hessian', 0, 0, 240, 170, mode='color', fit='cover', mat=None)
    black = '#18140f'
    c.text(120, 45, 'CHARBON', 'stencil', 40, black, ink='matte')
    c.text(120, 92, 'SMITHING COAL', 'stencil', 22, black, ink='matte')
    c.text(120, 128, '9 kg · BITUMINEUX · No 2', 'stencil', 14, black, ink='matte')
    c.grime(1.2)
    c.finish(grain=0.6, fibre=False)


@piece('hessian', 100, 100, bg='#8f7a5c', sub='cloth', k=0.8)
def hessian(c):
    c.picture('hessian', 0, 0, 100, 100, mode='color', fit='cover', mat=None)
    c.grime(0.6)


# ================================================================================================ AMMO: Munitions Boréales
DIMS['cartridges'] = dict(w=105, h=32, d=60)

@piece('cartridges', 2 * 105 + 2 * 60, 32 + 2 * 60, bg='#efe4c8', sub='board', kind='box')
def cartridges(c):
    red, black, cream, gold = '#9e2a22', '#1b1612', '#efe4c8', '#c9a24a'
    d, w, h = 60, 105, 32
    # top (above front)
    c.rect(0, 0, w, d, fill=red)
    c.rect(4, 4, w - 8, d - 8, outline=cream, width=0.8)
    for x, hh in ((16, 26), (24, 32), (88, 30), (95, 22)):
        art.spruce(c, x, 50, hh, '#2a1410')
    c.text(w / 2, 15, 'MUNITIONS BORÉALES', 'graduate', 6.4, cream, maxw=w - 16)
    c.text(w / 2, 28, '7.62×54R', 'oswald:700', 12, cream)
    c.text(w / 2, 39, 'SOFT POINT · POINTE MOLLE · 174 gr', 'oswald:500', 3.8, cream, maxw=w - 20)
    c.text(w / 2, 48, '20 CARTOUCHES · CARTRIDGES', 'oswald:700', 4, '#f2c96a')
    # front
    c.rect(0, d, w, h, fill=cream)
    c.rect(0, d, w, 6, fill=black)
    c.text(w / 2, d + 3, 'CENTERFIRE · PERCUSSION CENTRALE', 'oswald:600', 3, cream, tracking=0.3)
    c.text(w / 2, d + 15, '7.62×54R  174 gr SP', 'oswald:700', 7.5, red)
    c.text(w / 2, d + 25, 'Val-d\'Or · Québec', 'crimson_i', 4, black)
    # right side
    c.rect(w, d, d, h, fill=red)
    c.text(w + d / 2, d + 10, 'DANGER', 'oswald:700', 5, cream)
    c.para(w + 3, d + 15, d - 6, 'Keep out of reach of children. Tenir hors de la portée des enfants.', 'narrow:500', 2.4, cream, align='c')
    # back
    c.rect(w + d, d, w, h, fill=cream)
    c.barcode(w + d + 6, d + 5, 34, 20, upc(12))
    c.para(w + d + 44, d + 4, 56, 'Use only in firearms chambered for this cartridge. N\'utiliser que dans les armes chambrées pour cette cartouche.', 'narrow:500', 2.5, black)
    c.inkjet(w + d + 44, d + 26, 'LOT 2611-074', 2.4)
    # left
    c.rect(2 * w + d, d, d, h, fill=red)
    c.text(2 * w + d + d / 2, d + h / 2, '20', 'oswald:700', 18, cream)
    # bottom
    c.rect(0, d + h, w, d, fill=cream)
    c.text(w / 2, d + h + 30, 'Munitions Boréales Inc.', 'crimson_i', 5, black)
    c.price_sticker(w * 0.82, d + h * 0.55, '$28.00', w=20, h=9, rot=6)
    c.finish(grain=0.6)
    for x in (w, w + d, 2 * w + d):
        c.wear_line([(x, d), (x, d + h)], width=1.4, amt=0.8)
    c.wear_line([(0, d), (w, d)], width=1.4, amt=0.9)
    c.wear_line([(0, d + h), (w, d + h)], width=1.4, amt=0.6)


# ================================================================================================ CHAINSAW decal
@piece('saw_decal', 200, 60, bg='#e4dccb', sub='film')
def saw_decal(c):
    W, H = c.w_mm, c.h_mm
    c.rect(0, 0, W, H, fill='#e4dccb')
    c.rect(0, 0, 50, H, fill='#1b1612')
    c.text(25, 30, '64', 'blackops', 26, '#e8b23a')
    c.text(125, 22, 'CARCAJOU', 'blackops', 22, '#1b1612', maxw=140)
    c.text(125, 42, 'SCIE À CHAÎNE · CHAINSAW · 64 cc', 'oswald:700', 6, '#9e2a22', maxw=140)
    c.text(125, 53, 'Chicoutimi, Qc', 'oswald:500', 4, '#1b1612')
    c.finish(grain=0.3, fibre=False)
    c.scratches(30, 0.8, 16)
    c.grime(0.8)


# ================================================================================================ GROCERIES
DIMS['oil'] = dict(r=37.3, labelY=[30, 130])

@piece('oil', TAU * 37.3, 100, bg='#f2c32e', sub='film', kind='wrap')
def oil(c):
    W, H = c.w_mm, c.h_mm
    gold, green, cream = '#efbd28', '#2a5a2e', '#fbf3d8'
    c.rect(0, 0, W, H, fill=gold)
    c.rect(0, H - 16, W, 16, fill=green)
    cx = W / 2
    c.ellipse(cx, 38, 34, 30, fill=cream)
    for k in range(9):
        art.canola_flower(c, cx - 22 + (k % 3) * 22 + (k // 3) * 3, 22 + (k // 3) * 11, 5)
    c.text(cx, 52, 'PRAIRIE GOLD', 'abril', 9.5, green, maxw=64)
    c.text(cx, 61, 'Saskatoon · Sask.', 'crimson_i', 3.4, green)
    c.text(cx, 74, 'HUILE DE CANOLA', 'oswald:700', 6.6, green, tracking=0.4)
    c.text(cx, 82, 'CANOLA OIL · 100% PURE', 'oswald:500', 4.6, '#5a3a10', tracking=0.4)
    c.text(cx, H - 8, '1 L', 'oswald:700', 9, cream)
    nutri(c, cx - 104, 8, 50, 'oil', fs=2.4)
    c.barcode(cx + 60, 30, 36, 18, upc(13))
    c.para(cx + 56, 54, 44, 'Ideal for frying and baking. Store in a cool, dark place. / Idéale pour la friture et la pâtisserie.', 'narrow:500', 2.6, '#3a2a10')
    c.inkjet(cx + 56, H - 10, 'BB/MA 27 AL 30', 2.4, color=cream)
    c.price_sticker(cx - 30, H - 26, '$6.00', rot=-5)
    c.finish(grain=0.3, fibre=False)
    c.crinkle(0.4, 6, 10)


DIMS['butter'] = dict(w=125, h=60, d=65)

def wrapper_dieline(c, w, h, d, front, back, color):
    """a butter-style paper wrap on a box dieline: the end panels carry the folded paper ends"""
    front(c, 0, d, w, h)
    back(c, w + d, d, w, h)
    for x0 in (w, 2 * w + d):
        c.poly([(x0, d), (x0 + d / 2, d + h * 0.45), (x0 + d, d)], fill=mix(color, '#000000', 0.08))
        c.poly([(x0, d + h), (x0 + d / 2, d + h * 0.55), (x0 + d, d + h)], fill=mix(color, '#000000', 0.12))
        c.crease([(x0, d), (x0 + d / 2, d + h * 0.45), (x0 + d, d)], 1.0, 0.8, 0.12)
        c.crease([(x0, d + h), (x0 + d / 2, d + h * 0.55), (x0 + d, d + h)], 1.0, 0.8, 0.12)
        c.crease([(x0 + d / 2, d + h * 0.45), (x0 + d / 2, d + h * 0.55)], 0.8, 0.6, 0.1)


@piece('butter', 2 * 125 + 2 * 65, 60 + 2 * 65, bg='#e9d9a3', sub='foil', k=0.9, kind='box')
def butter(c):
    blue, gold, cream = '#1f3a6a', '#d8bd6a', '#f8efcf'
    w, h, d = 125, 60, 65
    c.rect(0, 0, c.w_mm, c.h_mm, fill='#e6d49a')
    # top panel (the face you see on the shelf)
    c.rect(4, 4, w - 8, d - 8, fill=cream, ink='ink')
    c.picture('cow_lying', 8, 8, 44, d - 16, mode='duo', ink=blue, paper=cream, levels=(0.15, 0.9), mask='round')
    c.text(88, 18, 'LAURENTIDE', 'playfair_sc', 8, blue, maxw=66)
    c.text(88, 30, 'BEURRE', 'abril', 11, blue)
    c.text(88, 41, 'BUTTER', 'abril', 9, '#a3321f')
    c.text(88, 51, 'salé · salted · 454 g', 'crimson_i', 4.4, blue)

    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill=blue)
        c.text(x + w / 2, y + 16, 'BEURRE SALÉ', 'abril', 12, cream)
        c.text(x + w / 2, y + 30, 'SALTED BUTTER', 'cinzel:700', 7.4, gold, tracking=0.8, ink='gold')
        c.text(x + w / 2, y + 42, 'Laiterie Laurentide · Cochrane, Ont.', 'crimson_i', 4.6, cream)
        c.text(x + w / 2, y + 52, 'Canada Grade AA · Catégorie AA', 'oswald:500', 3.8, gold, ink='gold')

    def back(c, x, y, w, h):
        c.rect(x, y, w, h, fill=cream)
        nutri(c, x + 4, y + 3, 48, 'butter', fs=2.4)
        c.barcode(x + 60, y + 4, 34, 18, upc(14))
        for i in range(4):
            c.rect(x + 60, y + 26 + i * 7, 58, 0.4, fill=blue)
            c.text(x + 120, y + 25 + i * 7, f'{i + 1}/4', 'narrow:600', 2.4, blue, anchor='rb')
        c.text(x + 88, y + 56, 'Garder au froid · Keep refrigerated', 'narrow:600', 2.6, blue)
    wrapper_dieline(c, w, h, d, front, back, '#e6d49a')
    c.rect(0, d + h, w, d, fill='#e6d49a')
    c.inkjet(20, d + h + 20, 'MA/BB 27 JA 06', 3)
    c.price_sticker(110, 52, '$6.00', rot=-8)
    c.finish(grain=0.4, fibre=False)
    c.crinkle(0.9, 8, 30)
    c.wear_line([(0, d), (w, d)], 1.2, 0.5)


DIMS['lard'] = dict(w=120, h=65, d=60)

@piece('lard', 2 * 120 + 2 * 60, 65 + 2 * 60, bg='#f6f3ea', sub='paper', k=0.9, kind='box')
def lard(c):
    red, blue = '#b0281e', '#24406a'
    w, h, d = 120, 65, 60
    c.rect(4, 4, w - 8, d - 8, outline=red, width=0.8)
    c.text(w / 2, 20, 'FLAKEWHITE', 'bevan', 10, red, maxw=w - 16)
    c.text(w / 2, 34, 'SAINDOUX PUR · PURE LARD', 'oswald:700', 5.4, blue, tracking=0.3)
    c.text(w / 2, 46, '454 g', 'oswald:700', 6.4, red)

    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill='#f6f3ea')
        c.rect(x, y + 6, w, 14, fill=red)
        c.text(x + w / 2, y + 13, 'FLAKEWHITE', 'bevan', 9, '#ffffff')
        c.text(x + w / 2, y + 30, 'SAINDOUX PUR', 'oswald:700', 8.6, blue, tracking=0.5)
        c.text(x + w / 2, y + 41, 'PURE LARD', 'oswald:700', 7, blue, tracking=0.5)
        c.text(x + w / 2, y + 53, 'Pour une pâte feuilletée · For flaky pastry', 'crimson_i', 4.2, INK, maxw=w - 8)

    def back(c, x, y, w, h):
        nutri(c, x + 4, y + 3, 50, 'lard', fs=2.3)
        c.barcode(x + 64, y + 6, 34, 18, upc(15))
        c.para(x + 62, y + 30, 54, 'Keep refrigerated. / Garder au réfrigérateur. Meat packers of Northern Ontario, Timmins.', 'narrow:500', 2.8, blue)
    wrapper_dieline(c, w, h, d, front, back, '#f6f3ea')
    c.price_sticker(100, 50, '$4.00', rot=5)
    c.finish(grain=0.6)
    c.crinkle(0.6, 8, 20)
    c.grime(0.3)


DIMS['flour'] = dict(w=160, h=240, d=85)

@piece('flour', 2 * 160 + 2 * 85, 240, bg='#f4f1e8', sub='paper', k=0.8, kind='bag')
def flour(c):
    blue, red = '#1f4a8a', '#b0281e'
    w, h, d = 160, 240, 85
    c.rect(0, 0, c.w_mm, 20, fill=blue)
    c.rect(0, 20, c.w_mm, 1.5, fill=red)
    c.text(w / 2, 10, 'BLUE MILL · MOULIN BLEU', 'cinzel:700', 7, '#f4f1e8', tracking=0.8)
    c.ellipse(w / 2, 70, 58, 44, fill='#e8eef6')
    art.windmill(c, w / 2, 104, 72, blue, sails=blue)
    for k in range(4):
        art.wheat_ear(c, 18 + k * 8, 116, 52, -0.45 + k * 0.12, '#c49a3a')
        art.wheat_ear(c, w - 18 - k * 8, 116, 52, 0.45 - k * 0.12, '#c49a3a')
    c.text(w / 2, 136, 'FARINE', 'abril', 28, blue)
    c.text(w / 2, 158, 'TOUT USAGE', 'oswald:700', 12, red, tracking=0.8)
    c.text(w / 2, 175, 'ALL PURPOSE FLOUR', 'oswald:700', 11, blue, tracking=0.6, maxw=w - 20)
    c.hrule(25, 184, w - 50, red, t=0.8, double=True)
    c.text(w / 2, 196, 'Blé canadien · Canadian wheat · Enrichie / Enriched', 'crimson_i', 5.2, INK, maxw=w - 16)
    c.text(w / 2, 222, '2,5 kg', 'oswald:700', 16, blue)
    gx = w
    nutri(c, gx + 6, 30, d - 12, 'flour', fs=3.6)
    c.barcode(gx + 10, 200, d - 20, 30, upc(16))
    bx = w + d
    c.text(bx + w / 2, 34, 'Bannock', 'yesteryear', 18, red)
    c.text(bx + w / 2, 48, 'THE BUSH BREAD · LE PAIN DU BOIS', 'cinzel:700', 5, blue, tracking=0.4)
    back_text(c, bx + 12, 56, w - 24, '3 cups flour, 1 tbsp baking powder, 1 tsp salt, ¼ cup lard, 1 cup water. Rub the lard into the dry, add the water, knead only until it holds. Fry in a greased pan or wrap around a green stick over the coals.',
              '3 tasses de farine, 1 c. à soupe de poudre à pâte, 1 c. à thé de sel, ¼ tasse de saindoux, 1 tasse d\'eau. Sabler le saindoux, ajouter l\'eau, pétrir juste assez. Cuire à la poêle ou enroulée sur un bâton vert au-dessus des braises.', fs=5)
    made_in(c, bx + 12, 214, w - 24, 'Moulin Bleu', 'Saint-Boniface, Man.', fs=3.6)
    gx2 = 2 * w + d
    c.text(gx2 + d / 2, 120, 'BLUE MILL · FARINE · FLOUR · 2,5 kg', 'oswald:700', 9, blue, rot=90, maxw=200)
    c.inkjet(gx2 + 10, 225, 'BB/MA 27 AU 11', 3.4)
    c.price_sticker(w * 0.78, 30, '$7.00', w=26, h=13, rot=-6)
    c.finish(grain=0.9)
    c.crinkle(0.9, 18, 30)
    for x in (w, w + d, 2 * w + d):
        c.crease([(x, 0), (x, h)], 1.0, 1.5)
    c.crease([(w + d / 2, 0), (w + d / 2, h)], 0.8, 1.0)
    c.crease([(2 * w + d * 1.5, 0), (2 * w + d * 1.5, h)], 0.8, 1.0)
    c.wear_edges(0.5, width=3)
    c.stain(40, 200, 14, '#d8d0c0', 0.25)


DIMS['sugar'] = dict(w=120, h=180, d=70)

@piece('sugar', 2 * 120 + 2 * 70, 180, bg='#f7f5ef', sub='paper', k=0.85, kind='bag')
def sugar(c):
    red, blue = '#b0281e', '#1f3f7a'
    w, h, d = 120, 180, 70
    c.rect(0, 0, c.w_mm, 14, fill=red)
    c.text(w / 2, 7, 'RAFFINERIE ST-LAURENT', 'cinzel:700', 5, '#f7f5ef', tracking=0.5)
    c.text(w / 2, 34, 'St-Laurent', 'lobster', 20, red)
    for i in range(3):
        for j in range(3 - i):
            x = w / 2 - 15 + j * 11 + i * 5.5
            y = 70 - i * 10
            c.rect(x, y, 10, 10, fill='#ffffff', outline='#b8c4d8', width=0.4)
            c.poly([(x, y), (x + 3, y - 3), (x + 13, y - 3), (x + 10, y)], fill='#eef2f8', outline='#b8c4d8', width=0.3)
    c.text(w / 2, 96, 'SUCRE BLANC', 'abril', 15, blue)
    c.text(w / 2, 110, 'GRANULÉ', 'oswald:700', 8, red, tracking=1.2)
    c.text(w / 2, 124, 'WHITE GRANULATED SUGAR', 'oswald:700', 6.4, blue, tracking=0.4, maxw=w - 14)
    c.hrule(20, 132, w - 40, red, t=0.6)
    c.text(w / 2, 162, '2 kg', 'oswald:700', 14, red)
    nutri(c, w + 5, 20, d - 10, 'sugar', fs=3.2)
    bx = w + d
    back_text(c, bx + 10, 26, w - 20, 'Pure cane and beet sugar, refined on the St. Lawrence since 1854. For pouding chômeur, sugar pie, and the coffee of anyone who works outside.',
              'Pur sucre de canne et de betterave, raffiné sur le Saint-Laurent depuis 1854. Pour le pouding chômeur, la tarte au sucre et le café de ceux qui travaillent dehors.', fs=4.2)
    c.barcode(bx + 30, 120, 60, 28, upc(17))
    made_in(c, bx + 10, 156, w - 20, 'Raffinerie St-Laurent', 'Montréal, Qc', fs=3.2)
    c.text(2 * w + d + d / 2, 90, 'ST-LAURENT · SUCRE · SUGAR', 'oswald:700', 8, red, rot=90, maxw=150)
    c.price_sticker(w * 0.75, 148, '$4.00', rot=7)
    c.finish(grain=0.7)
    c.crinkle(0.8, 16, 26)
    for x in (w, w + d, 2 * w + d):
        c.crease([(x, 0), (x, h)], 1.0, 1.5)
    c.wear_edges(0.4, width=2.5)


DIMS['salt'] = dict(r=45, h=139, labelY=[4, 134])

@piece('salt', TAU * 45, 130, bg='#1f4a8a', sub='board', k=0.9, kind='wrap')
def salt(c):
    W, H = c.w_mm, c.h_mm
    blue, white, red = '#1f4a8a', '#f4f6f8', '#c22a24'
    c.rect(0, 0, W, H, fill=blue)
    cx = W / 2
    c.ellipse(cx, 56, 34, 34, fill=white)
    art.snowflake(c, cx, 56, 26, blue, width=1.8)
    c.text(cx, 14, 'NORTHERN', 'graduate', 10, white, tracking=0.6)
    c.text(cx, 103, 'SEL DE TABLE', 'oswald:700', 9, white, tracking=0.5)
    c.text(cx, 114, 'TABLE SALT · IODIZED · IODÉ', 'oswald:500', 5, '#b8c8e8', tracking=0.4)
    c.rect(cx - 16, 119, 32, 8, fill=red)
    c.text(cx, 123, '1 kg', 'oswald:700', 6, white)
    lx = cx - 84
    c.text(lx, 20, 'Goderich, Ont.', 'crimson_i', 5, white)
    nutri(c, lx - 26, 28, 52, 'salt', fs=2.8)
    c.para(lx - 26, 88, 52, 'Iodized salt is a dietary source of iodine. / Le sel iodé est une source alimentaire d\'iode.', 'narrow:500', 3, white)
    rx = cx + 84
    c.barcode(rx - 20, 30, 40, 22, upc(18))
    c.text(rx, 72, 'Ouvrir ici', 'yesteryear', 7, white)
    c.text(rx, 82, '← Pull spout · Tirer le bec', 'narrow:600', 3.4, white)
    c.finish(grain=0.6)
    c.wear_edges(0.8, edges='tb', width=2.5)
    c.grime(0.4)


@piece('salt_lid', 92, 92, bg='#1f4a8a', sub='board', kind='disc')
def salt_lid(c):
    c.ellipse(46, 46, 46, 46, fill='#1f4a8a')
    art.snowflake(c, 46, 46, 30, '#f4f6f8', width=2.2)
    c.ellipse(46, 46, 44, 44, outline='#f4f6f8', width=0.8)
    c.price_sticker(46, 66, '$2.00', w=20, h=10, rot=-4)
    c.finish(grain=0.6)


DIMS['pepper'] = dict(r=25, h=87, labelY=[3, 75])

@piece('pepper', TAU * 25, 72, bg='#151210', sub='tin_lacq', kind='wrap')
def pepper(c):
    W, H = c.w_mm, c.h_mm
    gold, black, red = '#c9a24a', '#151210', '#8e2a1e'
    c.rect(0, 0, W, H, fill=black)
    for y in (3, H - 4):
        c.rect(0, y, W, 0.6, fill=gold, ink='gold')
    cx = W / 2
    c.rect(cx - 26, 8, 52, 56, outline=gold, width=0.6, ink='gold')
    c.text(cx, 16, 'ÉPICES BORÉALES', 'cinzel:700', 3.4, gold, tracking=0.4, ink='gold')
    for i in range(9):
        art.peppercorn(c, cx - 12 + (i % 3) * 12 + (i // 3) * 2, 25 + (i // 3) * 5.5, 2.4)
    c.text(cx, 46, 'POIVRE NOIR', 'playfair_sc', 6.5, gold, ink='gold')
    c.text(cx, 53, 'GROUND BLACK PEPPER', 'oswald:600', 3.4, '#e8dcc0', tracking=0.3)
    c.text(cx, 60, '100 g · moulu', 'crimson_i', 3.2, '#e8dcc0')
    c.barcode(cx + 32, 20, 22, 14, upc(19))
    c.para(cx - 54, 18, 24, 'Timmins, Ont. Store in a cool dry place. / Conserver au sec.', 'narrow:500', 2.4, '#e8dcc0')
    c.finish(grain=0.4)
    c.scratches(20, 0.7, 6)
    c.wear_edges(0.8, edges='tb', width=1.5)


@piece('pepper_lid', 52, 52, bg='#b7b4ab', sub='tin', kind='disc')
def pepper_lid(c):
    c.ellipse(26, 26, 26, 26, fill='#bdb9af')
    c.ellipse(26, 26, 24, 24, outline='#8a877e', width=0.6, ink='silver', emboss=0.5)
    for k in range(12):
        a = k * TAU / 12
        c.ellipse(26 + math.cos(a) * 12, 26 + math.sin(a) * 12, 1.1, 1.1, fill='#1a1814', ink='matte', emboss=-0.9)
    for k in range(6):
        a = k * TAU / 6
        c.ellipse(26 + math.cos(a) * 6, 26 + math.sin(a) * 6, 1.1, 1.1, fill='#1a1814', ink='matte', emboss=-0.9)
    c.grease_price(26, 40, '4.00', 6, rot=-6)
    c.finish(grain=0.4)
    c.scratches(10, 0.5, 6)


DIMS['baking_powder'] = dict(r=38.5, h=97, labelY=[7, 90])

@piece('baking_powder', TAU * 38.5, 83, bg='#c22a24', sub='tin_lacq', kind='wrap')
def baking_powder(c):
    W, H = c.w_mm, c.h_mm
    red, yel, cream, navy = '#c02a22', '#f2c22e', '#fbf1d6', '#1f2a4a'
    c.rect(0, 0, W, H, fill=red)
    cx = W / 2
    c.starburst(cx, 36, 30, 24, yel, inner=0.86)
    c.ellipse(cx, 36, 22, 22, fill=cream)
    c.text(cx, 34, 'LIFT', 'alfa', 15, red)
    c.text(cx, 46, 'LEVURE · RISING', 'oswald:600', 3.2, navy, tracking=0.4)
    c.text(cx, 70, 'POUDRE À PÂTE', 'oswald:700', 7.4, cream, tracking=0.4)
    c.text(cx, 78, 'BAKING POWDER · 225 g', 'oswald:500', 4.2, yel, tracking=0.4)
    lx = cx - 66
    c.text(lx, 14, 'Double action', 'yesteryear', 7, yel)
    c.para(lx - 26, 20, 52, 'For biscuits, bannock and pancakes that stand up. 2 tsp per cup of flour. / Pour des biscuits, de la bannique et des crêpes qui lèvent. 2 c. à thé par tasse de farine.', 'narrow:500', 2.9, cream)
    rx = cx + 66
    c.barcode(rx - 18, 20, 36, 18, upc(20))
    made_in(c, rx - 26, 44, 52, 'Poudres Lift Ltée', 'Toronto, Ont.', color=cream, fs=2.6)
    c.finish(grain=0.4, mottle=0.5)
    c.scratches(24, 0.7, 8)
    c.wear_edges(0.9, edges='tb', width=2)


@piece('bp_lid', 80, 80, bg='#b7b4ab', sub='tin', kind='disc')
def bp_lid(c):
    c.ellipse(40, 40, 40, 40, fill='#c02a22')
    c.ellipse(40, 40, 37, 37, outline='#f2c22e', width=0.8, ink='gold', emboss=0.4)
    c.text(40, 40, 'LIFT', 'alfa', 18, '#f2c22e')
    c.arc_text(40, 40, 30, 'POUDRE À PÂTE · BAKING POWDER', 'oswald:600', 3.6, '#fbf1d6', start_deg=-90, tracking=0.4)
    c.grease_price(40, 60, '3.00', 7, color='#fbf1d6', rot=-6)
    c.finish(grain=0.4)
    c.scratches(20, 0.6, 10)


DIMS['oats'] = dict(r=62, h=180, labelY=[4, 170])

@piece('oats', TAU * 62, 166, bg='#efe3c4', sub='board', k=0.75, kind='wrap')
def oats(c):
    W, H = c.w_mm, c.h_mm
    red, cream, brown, green = '#9e2a22', '#efe3c4', '#4a2a16', '#3a5a2e'
    c.rect(0, 0, W, H, fill=cream)
    c.rect(0, 0, W, 20, fill=red)
    c.rect(0, H - 26, W, 26, fill=red)
    cx = W / 2
    c.text(cx, 10, 'HEARTH MILLS · PETERBOROUGH', 'cinzel:700', 6, cream, tracking=0.8)
    c.picture('cows_jacque', cx - 56, 30, 112, 62, mode='duo', ink=brown, paper=cream, levels=(0.1, 0.92), mask='round')
    c.rect(cx - 56, 30, 112, 62, outline=brown, width=0.6, radius=2)
    for k in range(5):
        art.oat_sprig(c, cx - 70 + k * 3, 118 - k * 2, 40, -0.35 + k * 0.06, '#b8903a')
        art.oat_sprig(c, cx + 70 - k * 3, 118 - k * 2, 40, 0.35 - k * 0.06, '#b8903a')
    c.text(cx, 104, 'Hearth', 'yesteryear', 26, red)
    c.text(cx, 122, 'FLOCONS D\'AVOINE', 'oswald:700', 10, brown, tracking=0.6)
    c.text(cx, 134, 'ROLLED OATS · À L\'ANCIENNE · OLD FASHIONED', 'oswald:500', 5.6, green, tracking=0.3, maxw=150)
    c.text(cx, H - 13, '1 kg', 'oswald:700', 12, cream)
    lx = cx - 125
    c.text(lx, 30, 'Porridge', 'yesteryear', 14, red)
    back_text(c, lx - 50, 40, 100, 'Bring 2 cups of water and a pinch of salt to a boil. Stir in 1 cup of oats, simmer 5 minutes, stirring now and then. Let it stand a minute. Brown sugar, cream, and the woodstove going.',
              'Amener 2 tasses d\'eau salée à ébullition. Ajouter 1 tasse de flocons, mijoter 5 minutes en remuant. Laisser reposer une minute. Cassonade, crème, et le poêle à bois qui ronronne.', fs=4)
    rx = cx + 125
    nutri(c, rx - 38, 28, 76, 'oats', fs=3.4)
    c.barcode(rx - 26, 108, 52, 26, upc(21))
    c.finish(grain=0.8, fade=0.1)
    c.wear_edges(0.9, edges='tb', width=3)
    c.grime(0.5)


@piece('oats_lid', 127, 127, bg='#9e2a22', sub='board', k=0.75, kind='disc')
def oats_lid(c):
    cx = cy = 63.5
    c.ellipse(cx, cy, 63.5, 63.5, fill='#9e2a22')
    c.ellipse(cx, cy, 52, 52, fill='#efe3c4')
    c.arc_text(cx, cy, 57, 'HEARTH · FLOCONS D\'AVOINE · ROLLED OATS ·', 'oswald:700', 5, '#efe3c4', start_deg=-90, tracking=0.6)
    c.text(cx, cy - 6, 'Hearth', 'yesteryear', 22, '#9e2a22')
    c.text(cx, cy + 14, 'depuis 1902', 'crimson_i', 6, '#4a2a16')
    c.price_sticker(cx + 14, cy + 32, '$5.00', w=24, h=12, rot=-5)
    c.finish(grain=0.7)
    c.wear_edges(0.4, width=3)


def film_pouch(c, front, back):
    front(c, 0)
    back(c, c.w_mm / 2)
    c.finish(grain=0.2, fibre=False)
    c.crinkle(1.2, 7, 26)
    c.crease([(0, 12), (c.w_mm, 12)], 1.0, 1.0)
    c.crease([(0, c.h_mm - 8), (c.w_mm, c.h_mm - 8)], 1.0, 1.0)


DIMS['rice'] = dict(w=110, h=170, d=50)

@piece('rice', 220, 170, bg='#f6f2e6', sub='film', kind='pouch')
def rice(c):
    green, red = '#2a5a3a', '#b0281e'

    def front(c, x0):
        c.rect(x0, 0, 110, 170, fill='#f6f2e6')
        c.rect(x0, 0, 110, 12, fill=green)
        c.picture('rice', x0 + 4, 18, 102, 70, mode='color', sat=0.9, fit='cover', focus=(0.4, 0.5))
        c.rect(x0, 92, 110, 50, fill=green)
        c.text(x0 + 55, 104, 'RIZ À GRAINS', 'oswald:700', 9, '#f6f2e6', tracking=0.4)
        c.text(x0 + 55, 115, 'LONGS', 'oswald:700', 9, '#f6f2e6', tracking=1.2)
        c.text(x0 + 55, 127, 'LONG GRAIN RICE', 'cinzel:700', 5.6, '#e8d8a0', tracking=0.6)
        c.text(x0 + 55, 136, 'Épicerie Boréale · North Bay', 'crimson_i', 3.6, '#f6f2e6')
        c.text(x0 + 55, 156, '900 g', 'oswald:700', 9, green)
        c.price_sticker(x0 + 88, 80, '$4.00', rot=8)

    def back(c, x0):
        c.rect(x0, 0, 110, 12, fill=green)
        nutri(c, x0 + 6, 18, 52, 'rice', fs=2.5)
        c.para(x0 + 62, 20, 42, 'Rinse. 2 cups water to 1 cup rice, bring to a boil, cover, simmer 18 minutes. / Rincer. 2 tasses d\'eau pour 1 tasse de riz, couvrir, mijoter 18 minutes.', 'narrow:500', 3, INK)
        c.barcode(x0 + 30, 120, 50, 24, upc(22))
        c.inkjet(x0 + 30, 150, 'BB/MA 28 MR 03', 3)
    film_pouch(c, front, back)


DIMS['peas'] = dict(w=110, h=170, d=50)

@piece('peas', 220, 170, bg='#f2c94a', sub='film', kind='pouch')
def peas(c):
    brown, green = '#4a2a16', '#3a5a2e'

    def front(c, x0):
        c.rect(x0, 0, 110, 170, fill='#efc84a')
        c.rect(x0 + 6, 18, 98, 80, fill='#fbf3d6', radius=3)
        c.picture('pea', x0 + 8, 20, 94, 76, mode='color', fit='contain')
        c.text(x0 + 55, 112, 'POIS CASSÉS', 'abril', 12, brown)
        c.text(x0 + 55, 124, 'JAUNES', 'oswald:700', 8, green, tracking=1.2)
        c.text(x0 + 55, 135, 'YELLOW SPLIT PEAS', 'oswald:700', 6, brown, tracking=0.4)
        c.text(x0 + 55, 146, 'Ferme Gauthier · Earlton, Ont.', 'crimson_i', 3.8, brown)
        c.text(x0 + 55, 160, '900 g', 'oswald:700', 8, brown)
        c.price_sticker(x0 + 86, 26, '$4.00', rot=-6)

    def back(c, x0):
        c.text(x0 + 55, 14, 'Soupe aux pois', 'yesteryear', 11, brown)
        back_text(c, x0 + 8, 21, 94, 'Soak 2 cups overnight. Simmer with a ham bone or salt pork, an onion, a carrot and a bay leaf for three hours. Salt at the end.',
                  'Faire tremper 2 tasses toute la nuit. Mijoter trois heures avec un os de jambon ou du lard salé, un oignon, une carotte et une feuille de laurier. Saler à la fin.', fs=3.4)
        nutri(c, x0 + 6, 76, 52, 'peas', fs=2.5)
        c.barcode(x0 + 62, 120, 42, 22, upc(23))
    film_pouch(c, front, back)


DIMS['macaroni'] = dict(w=110, h=165, d=45)

def box_frame(c, w, h, d, color):
    """fold wear and tuck flaps on a box dieline"""
    for x in (w, w + d, 2 * w + d):
        c.wear_line([(x, d), (x, d + h)], width=1.4, amt=0.7)
    c.wear_line([(0, d), (w, d)], width=1.4, amt=0.7)
    c.wear_line([(0, d + h), (w, d + h)], width=1.4, amt=0.6)


@piece('macaroni', 2 * 110 + 2 * 45, 165 + 2 * 45, bg='#1f4a8a', sub='board', k=0.85, kind='box')
def macaroni(c):
    blue, yel, cream, red = '#1f4a8a', '#f2c22e', '#f8f1dc', '#c02a22'
    w, h, d = 110, 165, 45
    c.rect(0, 0, w, d, fill=blue)
    c.text(w / 2, d / 2 - 5, 'MACARONI', 'alfa', 11, yel)
    c.text(w / 2, d / 2 + 8, 'COUDES · ELBOWS · 500 g', 'oswald:600', 4.6, cream)
    y0 = d
    c.rect(0, y0, w, h, fill=blue)
    c.text(w / 2, y0 + 14, 'Épicerie Boréale', 'lobster', 9, cream)
    # a white enamel bowl heaped with elbows
    c.ellipse(w / 2, y0 + 70, 44, 38, fill=mix(blue, '#000000', 0.25))
    c.poly([(w / 2 - 40, y0 + 66), (w / 2 + 40, y0 + 66), (w / 2 + 30, y0 + 96), (w / 2 - 30, y0 + 96)], fill='#f2efe6')
    c.ellipse(w / 2, y0 + 96, 30, 4, fill='#d8d4c8')
    art.hatch(c, [(w / 2 + 10, y0 + 66), (w / 2 + 40, y0 + 66), (w / 2 + 30, y0 + 96), (w / 2 + 10, y0 + 96)], '#b8b4aa', angle=75, spacing=0.9, width=0.25)
    c.rect(w / 2 - 40, y0 + 66, 80, 2.2, fill='#2a4a8a')
    import random as _r
    rr = _r.Random(5)
    for k in range(34):
        mx = w / 2 + rr.uniform(-34, 34) * (1 - k / 60)
        my = y0 + 64 - rr.uniform(0, 22) * (1 - abs(mx - w / 2) / 44)
        art.macaroni(c, mx, my, 5.2, rr.uniform(0, 6.28), '#f6d27a')
    c.text(w / 2, y0 + 118, 'MACARONI', 'alfa', 18, yel)
    c.text(w / 2, y0 + 133, 'COUDES · ELBOW', 'oswald:700', 8, cream, tracking=0.6)
    c.rect(18, y0 + 142, w - 36, 12, fill=red)
    c.text(w / 2, y0 + 148, 'Blé dur · Durum wheat', 'oswald:600', 5, cream)
    c.text(w / 2, y0 + 160, '500 g', 'oswald:700', 4.6, yel)
    c.rect(w, y0, d, h, fill=blue)
    nutri(c, w + 3, y0 + 4, d - 6, 'pasta', fs=2.2)
    c.rect(w + d, y0, w, h, fill=cream)
    c.text(w + d + w / 2, y0 + 16, 'Mac & cheese', 'lobster', 11, red)
    back_text(c, w + d + 10, y0 + 24, w - 20, 'Boil 2 cups of macaroni in salted water, 7 minutes. Drain. Melt 2 tbsp butter, stir in 2 tbsp flour, then 1½ cups milk till thick. Add a good handful of old cheddar. Fold it all together.',
              'Cuire 2 tasses de macaroni 7 minutes à l\'eau salée. Égoutter. Fondre 2 c. à soupe de beurre, ajouter 2 c. à soupe de farine, puis 1½ tasse de lait. Une bonne poignée de cheddar fort. Mélanger.', fs=3.6)
    c.barcode(w + d + 28, y0 + 128, 54, 26, upc(24))
    c.rect(2 * w + d, y0, d, h, fill=blue)
    c.text(2 * w + d + d / 2, y0 + h / 2, 'MACARONI · 500 g', 'alfa', 9, yel, rot=90)
    c.rect(0, y0 + h, w, d, fill=blue)
    c.inkjet(20, y0 + h + 20, 'BB/MA 28 JN 19', 3.2, color=cream)
    c.price_sticker(w * 0.8, y0 + 106, '$3.00', rot=8)
    c.finish(grain=0.7)
    box_frame(c, w, h, d, blue)


DIMS['milk'] = dict(w=70, h=190, gable=32)

@piece('milk', 4 * 70, 190 + 40, bg='#f7f8f8', sub='coated', k=0.9, kind='carton')
def milk(c):
    blue, red, cream = '#1f4a8a', '#c02a22', '#f7f8f8'
    G = 40
    for i in range(4):
        x0 = i * 70
        # gable roof row (front/back panels carry the roof slope; sides carry the gusset triangle)
        c.rect(x0, 0, 70, G, fill=blue if i % 2 == 0 else cream)
        if i % 2 == 0:
            c.text(x0 + 35, G * 0.55, 'LAURENTIDE', 'playfair_sc', 6.4, cream, maxw=62)
            c.text(x0 + 35, G * 0.82, 'OUVRIR ICI · OPEN', 'narrow:600', 2.6, '#b8c8e8')
        else:
            c.poly([(x0, G), (x0 + 35, 4), (x0 + 70, G)], fill=mix(blue, cream, 0.75))
            c.crease([(x0, G), (x0 + 35, 4), (x0 + 70, G)], 1.0, 0.8, 0.1)
        c.rect(x0, G, 70, 190, fill=cream)
        if i % 2 == 0:
            c.rect(x0, G, 70, 22, fill=blue)
            c.text(x0 + 35, G + 11, 'Laiterie Laurentide', 'yesteryear', 7.4, cream, maxw=64)
            c.picture('cow', x0 + 4, G + 28, 62, 50, mode='ink', ink=blue, levels=(0.25, 0.9), fit='contain')
            c.text(x0 + 35, G + 92, 'LAIT', 'abril', 16, blue)
            c.text(x0 + 35, G + 106, 'HOMOGÉNÉISÉ', 'oswald:700', 6.2, blue, tracking=0.3)
            c.text(x0 + 35, G + 116, 'HOMOGENIZED MILK', 'oswald:700', 5.2, red, tracking=0.2, maxw=64)
            c.rect(x0 + 15, G + 123, 40, 14, fill=red)
            c.text(x0 + 35, G + 130, '3,25 % M.G.', 'oswald:700', 6, cream)
            c.text(x0 + 35, G + 150, 'Vitamine D', 'crimson_i', 5, blue)
            c.text(x0 + 35, G + 175, '1 L', 'oswald:700', 14, blue)
        elif i == 1:
            nutri(c, x0 + 3, G + 6, 64, 'milk', fs=3.0)
            c.barcode(x0 + 10, G + 150, 50, 28, upc(25))
        else:
            c.text(x0 + 35, G + 14, 'Garder au froid', 'oswald:700', 5, blue)
            c.text(x0 + 35, G + 22, 'Keep refrigerated', 'oswald:600', 4.4, blue)
            c.para(x0 + 6, G + 34, 58, 'From the cows of the Clay Belt, milked twice a day, Cochrane, Ontario. / Des vaches de la Ceinture d\'argile, traites deux fois par jour.', 'crimson', 4, INK, align='c')
            c.inkjet(x0 + 10, G + 120, 'MA/BB DE 14', 3.2, color='#3a2a6a')
            recycle(c, x0 + 35, G + 160, 12, blue)
    c.price_sticker(35, G + 140, '$3.00', w=22, h=10, rot=-6)
    c.finish(grain=0.3, fibre=False)
    for x in (70, 140, 210):
        c.crease([(x, 0), (x, 230)], 0.8, 1.0, 0.04)
    c.crease([(0, G), (280, G)], 1.0, 1.0, 0.05)


DIMS['potatoes'] = dict(w=160, h=220, d=100)

@piece('potatoes', 2 * 160 + 2 * 100, 220, bg='#b98f5e', sub='kraft', k=0.7, kind='bag')
def potatoes(c):
    green, red = '#2a5a2e', '#8e2a1e'
    w, d = 160, 100
    for x0 in (0, w + d):
        c.rect(x0 + 10, 20, w - 20, 34, fill=green)
        c.text(x0 + w / 2, 31, 'ONTARIO No. 1', 'graduate', 10, '#efe3c4')
        c.text(x0 + w / 2, 45, 'POMMES DE TERRE · POTATOES', 'oswald:700', 7, '#efe3c4', maxw=w - 26)
        # the mesh window: potatoes behind a green net
        c.rect(x0 + 20, 62, w - 40, 96, fill='#4a3a22', radius=8)
        for k in range(10):
            art.potato(c, x0 + 36 + (k % 4) * 30 + (k // 4) * 8 - (8 if k // 4 == 1 else 0), 78 + (k // 4) * 30, 19, k * 0.9 + 0.3, '#d2ae72')
        for i in range(0, 46):
            c.line([(x0 + 20 + i * 3.6, 62), (x0 + 20 + i * 3.6 - 48, 158)], '#3a5a2a', 0.28)
            c.line([(x0 + 20 + i * 3.6 - 48, 62), (x0 + 20 + i * 3.6, 158)], '#3a5a2a', 0.28)
        c.rect(x0 + 10, 56, 20, 108, fill='#b98f5e')
        c.rect(x0 + w - 30, 56, 20, 108, fill='#b98f5e')
        c.rect(x0 + 20, 62, w - 40, 96, outline=green, width=1.4, radius=8)
        c.text(x0 + w / 2, 172, 'JAUNES · YELLOW · Ferme Gauthier', 'oswald:600', 6, green, maxw=w - 20)
        c.text(x0 + w / 2, 190, '5 lb · 2,27 kg', 'oswald:700', 10, red)
    for x0 in (w, 2 * w + d):
        c.para(x0 + 8, 30, d - 16, 'Store in a cool, dark, airy place. Do not refrigerate. / Conserver dans un endroit frais, sombre et aéré.', 'oswald:500', 5, green, align='c')
        c.barcode(x0 + 18, 140, d - 36, 32, upc(26))
    c.price_sticker(w * 0.8, 205, '$5.00', w=26, h=12, rot=-8)
    c.finish(grain=1.1)
    c.crinkle(1.2, 20, 30)
    c.grime(0.9)
    for x in (w, w + d, 2 * w + d):
        c.crease([(x, 0), (x, 220)], 1.0, 2)


DIMS['tomatoes'] = dict(r=50.5, h=115, labelY=[8, 108])

@piece('tomatoes', TAU * 50.5, 100, bg='#b8241e', sub='paper', kind='wrap')
def tomatoes(c):
    W, H = c.w_mm, c.h_mm
    red, green, cream = '#b8241e', '#2a5a2e', '#f6ecd2'
    c.rect(0, 0, W, H, fill=red)
    c.rect(0, H - 16, W, 16, fill=green)
    c.rect(0, H - 17.2, W, 1.2, fill='#d8b04a')
    cx = W / 2
    c.rect(cx - 52, 6, 104, 70, fill=cream, radius=3)
    c.picture('tomatoes', cx - 50, 8, 100, 50, mode='color', fit='cover', sat=1.05, mask='round')
    c.rect(cx - 50, 8, 100, 50, outline=green, width=0.5, radius=3)
    c.text(cx, 65, 'TOMATES EN DÉS', 'abril', 9.6, red)
    c.text(cx, 73, 'DICED TOMATOES', 'oswald:700', 5.4, green, tracking=0.6)
    c.text(cx, H - 8, 'NIAGARA · 796 mL', 'cinzel:700', 6, cream, tracking=0.8)
    nutri(c, cx - 104, 10, 46, 'tomatoes', fs=2.3)
    rx = cx + 80
    c.text(rx, 14, 'Conserverie Niagara', 'crimson_i', 4.4, cream)
    c.para(rx - 22, 20, 44, 'Ripe Niagara tomatoes, tomato juice, salt, calcium chloride, citric acid. / Tomates mûres du Niagara, jus de tomate, sel, chlorure de calcium, acide citrique.', 'narrow:500', 2.6, cream)
    c.barcode(rx - 18, 56, 36, 18, upc(27))
    c.price_sticker(cx + 40, 14, '$3.00', rot=10)
    c.finish(grain=0.7, fade=0.1)
    c.wear_edges(0.9, edges='tb', width=2.4)


DIMS['bouillon'] = dict(w=90, h=60, d=40)

@piece('bouillon', 2 * 90 + 2 * 40, 60 + 2 * 40, bg='#6a2a16', sub='board', kind='box')
def bouillon(c):
    brown, gold, cream = '#5a2414', '#e2b048', '#f6ead0'
    w, h, d = 90, 60, 40
    c.rect(0, 0, c.w_mm, c.h_mm, fill=brown)
    c.rect(4, 4, w - 8, d - 8, outline=gold, width=0.6)
    c.text(w / 2, d / 2, '6 CUBES', 'oswald:700', 8, gold)
    y0 = d
    c.rect(4, y0 + 4, w - 8, h - 8, fill=cream, radius=2)
    c.text(w / 2, y0 + 14, 'BOUILLON', 'abril', 10, brown)
    c.text(w / 2, y0 + 24, 'DE BŒUF · BEEF', 'oswald:700', 5, '#a3321f', tracking=0.4)
    for k in range(3):
        x = w / 2 - 15 + k * 10
        c.rect(x, y0 + 32, 8, 8, fill='#a0642a', outline='#5a2a10', width=0.3)
        c.poly([(x, y0 + 32), (x + 2.5, y0 + 29.5), (x + 10.5, y0 + 29.5), (x + 8, y0 + 32)], fill='#c48a48')
    c.text(w / 2, y0 + 49, 'Épicerie Boréale · 6 × 10 g', 'crimson_i', 3.4, brown)
    nutri(c, w + 2, y0 + 2, d - 4, 'soup', fs=1.9)
    c.barcode(w + d + 6, y0 + 8, 34, 20, upc(28))
    c.para(w + d + 44, y0 + 6, 42, 'Dissolve 1 cube in 1 cup of boiling water. / Dissoudre 1 cube dans 1 tasse d\'eau bouillante.', 'narrow:500', 2.8, cream)
    c.text(2 * w + d + d / 2, y0 + h / 2, 'BOUILLON', 'abril', 6, gold, rot=90)
    c.price_sticker(w * 0.7, y0 + h - 6, '$3.00', w=18, h=9, rot=6)
    c.finish(grain=0.6)
    box_frame(c, w, h, d, brown)


DIMS['cheese'] = dict(w=120, h=45, d=70)

@piece('cheese_band', 60, 45 + 70 + 45 + 70, bg='#f3ead2', sub='paper', kind='sleeve')
def cheese_band(c):
    W = 60
    red, blue = '#a3321f', '#1f3a6a'
    # rows: [front 45][top 70][back 45][bottom 70]
    c.rect(0, 0, W, 45, fill=blue)
    c.text(W / 2, 12, 'CHEDDAR', 'abril', 9, '#f3ead2')
    c.text(W / 2, 22, 'FORT · OLD', 'oswald:700', 6, '#e2c26a', tracking=0.4)
    c.text(W / 2, 32, 'Laurentide', 'yesteryear', 7, '#f3ead2')
    c.text(W / 2, 40, '400 g', 'oswald:600', 3.6, '#f3ead2')
    c.picture('cows_jacque', 3, 48, W - 6, 30, mode='duo', ink=blue, paper='#f3ead2', mask='round')
    c.text(W / 2, 86, 'Affiné 2 ans', 'crimson_i', 5, red)
    c.text(W / 2, 94, 'Aged 2 years', 'crimson_i', 5, red)
    c.text(W / 2, 106, 'Cochrane, Ont.', 'oswald:500', 3.6, blue)
    nutri(c, 4, 116, W - 8, 'cheese', fs=1.9)
    c.barcode(8, 162, W - 16, 22, upc(29))
    c.price_sticker(W / 2, 200, '$8.00', w=20, h=10, rot=-6)
    c.finish(grain=0.6)
    for y in (45, 115, 160):
        c.wear_line([(0, y), (W, y)], width=1.2, amt=0.6)


DIMS['tea'] = dict(w=120, h=65, d=60)

@piece('tea', 2 * 120 + 2 * 60, 65 + 2 * 60, bg='#2a4a3a', sub='board', k=0.9, kind='box')
def tea(c):
    green, gold, cream, red = '#24423a', '#d4a84a', '#f4ead2', '#a3321f'
    w, h, d = 120, 65, 60
    c.rect(0, 0, c.w_mm, c.h_mm, fill=green)
    # top: the loon on the lake
    c.picture('mink_lake', 6, 6, w - 12, d - 12, mode='color', sat=0.75, mask='round', focus=(0.5, 0.6))
    c.rect(6, 6, 50, d - 12, fill=green, radius=3)
    c.picture('loon', 58, 8, 54, d - 16, mode='color', mask='oval', feather=1.5, focus=(0.5, 0.35))
    c.rect(6, 6, w - 12, d - 12, outline=gold, width=0.8, radius=3, ink='gold')
    c.text(31, 18, 'Thé du', 'yesteryear', 9, cream)
    c.text(31, 31, 'HUARD', 'playfair_sc', 11, gold, ink='gold')
    c.text(31, 42, 'ORANGE PEKOE', 'cinzel:700', 3.2, cream, tracking=0.3)
    y0 = d
    c.rect(4, y0 + 4, w - 8, h - 8, outline=gold, width=0.6, ink='gold')
    c.text(w / 2, y0 + 16, 'THÉ DU HUARD', 'playfair_sc', 10, gold, ink='gold')
    c.text(w / 2, y0 + 29, 'ORANGE PEKOE', 'cinzel:700', 7, cream, tracking=1.0)
    c.text(w / 2, y0 + 39, 'thé noir · black tea', 'crimson_i', 5, cream)
    c.text(w / 2, y0 + 52, '72 sachets · tea bags · 216 g', 'oswald:500', 4, gold, ink='gold')
    c.rect(w, y0, d, h, fill=cream)
    nutri(c, w + 4, y0 + 4, d - 8, 'tea', fs=2.4)
    c.rect(w + d, y0, w, h, fill=cream)
    back_text(c, w + d + 6, y0 + 6, 70, 'Warm the pot. One bag per cup and one for the pot. Boiling water, five minutes. Strong enough to trot a mouse on.',
              'Réchauffer la théière. Un sachet par tasse et un pour la théière. Eau bouillante, cinq minutes.', fs=3)
    c.barcode(w + d + 80, y0 + 8, 34, 20, upc(30))
    made_in(c, w + d + 78, y0 + 34, 38, 'Thé du Huard', 'Thunder Bay, Ont.', fs=2.4)
    c.text(2 * w + d + d / 2, y0 + h / 2, 'HUARD', 'playfair_sc', 9, gold, ink='gold')
    c.price_sticker(w * 0.82, d - 8, '$5.00', w=20, h=10, rot=-5)
    c.finish(grain=0.6)
    box_frame(c, w, h, d, green)


DIMS['labrador_tea'] = dict(w=100, h=150, d=60)

@piece('labrador_tea', 200, 150, bg='#b98f5e', sub='kraft', kind='pouch')
def labrador_tea(c):
    green = '#2a4a32'
    for x0 in (0, 100):
        c.rect(x0 + 12, 50, 76, 62, fill='#f3ead2', radius=2)
        c.rect(x0 + 14, 52, 72, 58, outline=green, width=0.6, radius=1.6)
        c.text(x0 + 50, 62, 'Thé du Labrador', 'yesteryear', 9, green)
        c.text(x0 + 50, 72, 'LABRADOR TEA', 'oswald:700', 4.6, '#5a3a1a', tracking=0.5)
        for k in range(5):
            a = -0.8 + k * 0.4
            px, py = x0 + 50 + math.sin(a) * 14, 98 - math.cos(a) * 12
            c.poly(art.ellipse_pts(px, py, 2.2, 6, a), fill='#3a5a32')
        c.line([(x0 + 50, 104), (x0 + 50, 90)], '#5a3a1a', 0.6)
        c.text(x0 + 50, 107, 'cueilli à la main · hand picked', 'crimson_i', 2.8, '#5a3a1a')
    c.text(50, 132, '30 g · Steep, never boil', 'typewriter', 4, '#2a2420')
    c.text(150, 132, 'Infuser, ne pas bouillir', 'typewriter', 4, '#2a2420')
    c.price_sticker(78, 40, '$6.00', rot=6)
    c.finish(grain=1.0)
    c.crinkle(1.2, 10, 26)
    c.crease([(0, 30), (200, 30)], 1.2, 1.4)
    c.crease([(0, 36), (200, 36)], 1.0, 1.2)


@piece('onion_tag', 45, 24, bg='#efe3c4', sub='board')
def onion_tag(c):
    c.ellipse(4, 12, 1.6, 1.6, fill='#8a7a60')
    c.text(25, 8, 'OIGNONS', 'typewriter', 4.4, INK)
    c.text(25, 15, 'ONIONS · 3', 'typewriter', 3.6, INK)
    c.text(25, 20.5, '$3', 'hand', 4, '#2a3a8a', rot=-4)
    c.finish(grain=0.9)
    c.wear_edges(0.6, width=1.4)


# ================================================================================================ DECOR (shelf stock, not items)
DIMS['soup'] = dict(r=33, h=100, labelY=[6, 94])

@piece('soup_pea', TAU * 33, 88, bg='#e8c24a', sub='paper', kind='wrap')
def soup_pea(c):
    W, H = c.w_mm, c.h_mm
    yel, green, brown, cream = '#e6be42', '#2f5a2e', '#4a2a16', '#f6ecd0'
    c.rect(0, 0, W, H, fill=yel)
    c.rect(0, 0, W, 14, fill=green)
    c.rect(0, H - 12, W, 12, fill=green)
    cx = W / 2
    c.text(cx, 7, 'Mère Gagnon', 'yesteryear', 8, cream)
    c.text(cx, 30, 'SOUPE AUX POIS', 'rye', 8.6, brown, maxw=74)
    c.text(cx, 40, 'FRENCH CANADIAN PEA SOUP', 'oswald:700', 3.6, green, tracking=0.2)
    c.picture('pea', cx - 18, 44, 36, 30, mode='color', fit='contain')
    c.text(cx, H - 6, '796 mL', 'oswald:700', 5, cream)
    nutri(c, cx - 98, 18, 42, 'soup', fs=2.0)
    c.barcode(cx + 56, 30, 32, 16, upc(31))
    c.finish(grain=0.7, fade=0.2)
    c.wear_edges(0.9, edges='tb', width=2)


@piece('soup_veg', TAU * 33, 88, bg='#f2ead6', sub='paper', kind='wrap')
def soup_veg(c):
    W, H = c.w_mm, c.h_mm
    red, cream = '#a3261f', '#f2ead6'
    c.rect(0, 0, W, H, fill=red)
    cx = W / 2
    c.rect(cx - 40, 0, 80, H, fill=cream)
    c.picture('vegetables', cx - 38, 30, 76, 40, mode='color', fit='cover', focus=(0.6, 0.5), mask='round')
    c.text(cx, 10, 'Mère Gagnon', 'yesteryear', 8, red)
    c.text(cx, 21, 'SOUPE AUX LÉGUMES', 'oswald:700', 5.4, INK, tracking=0.2)
    c.text(cx, 76, 'VEGETABLE SOUP · 796 mL', 'oswald:700', 4, red, tracking=0.2)
    nutri(c, cx - 98, 12, 42, 'soup', fs=2.0)
    c.barcode(cx + 56, 30, 32, 16, upc(32))
    c.finish(grain=0.7, fade=0.1)
    c.wear_edges(0.8, edges='tb', width=2)


DIMS['evap'] = dict(r=37, h=78, labelY=[5, 73])

@piece('evap', TAU * 37, 68, bg='#1f4a8a', sub='paper', kind='wrap')
def evap(c):
    W, H = c.w_mm, c.h_mm
    blue, cream, red = '#1f4a8a', '#f6f2e4', '#c02a22'
    c.rect(0, 0, W, H, fill=blue)
    c.rect(0, 22, W, 26, fill=cream)
    cx = W / 2
    c.text(cx, 11, 'LAURENTIDE', 'playfair_sc', 7, cream)
    c.picture('cow', cx - 40, 23, 30, 24, mode='ink', ink=blue, fit='contain')
    c.text(cx + 12, 31, 'LAIT ÉVAPORÉ', 'abril', 6.5, blue)
    c.text(cx + 12, 40, 'EVAPORATED MILK', 'oswald:700', 4, red, tracking=0.3)
    c.text(cx, 57, '370 mL · 2 %', 'oswald:700', 5, cream)
    c.barcode(cx + 60, 24, 28, 14, upc(33))
    c.finish(grain=0.6, fade=0.15)
    c.wear_edges(0.8, edges='tb', width=2)


DIMS['sardines'] = dict(w=105, h=25, d=75)

@piece('sardines', 2 * 105 + 2 * 75, 25 + 2 * 75, bg='#2a5a7a', sub='board', k=0.9, kind='box')
def sardines(c):
    blue, cream, gold, red = '#244e6e', '#f4ead2', '#d6b056', '#a3261f'
    w, h, d = 105, 25, 75
    c.rect(0, 0, c.w_mm, c.h_mm, fill=blue)
    c.rect(4, 4, w - 8, d - 8, fill=cream, radius=3)
    c.picture('lake_trout', 6, 22, w - 12, 34, mode='color', fit='contain', key_bg='#d9c47e', key_tol=0.2)
    c.text(w / 2, 13, 'SARDINES', 'abril', 10, blue)
    c.text(w / 2, 62, 'Baie-des-Chaleurs · à l\'huile · in oil · 106 g', 'crimson_i', 3.6, INK, maxw=w - 14)
    c.text(w / 2, d + h / 2, 'SARDINES À L\'HUILE · IN OIL', 'oswald:700', 5, gold, tracking=0.3)
    c.barcode(w + d + 6, d + 2, 26, h - 4, upc(34))
    c.finish(grain=0.6)
    box_frame(c, w, h, d, blue)


DIMS['jam'] = dict(r=36, h=95, labelY=[22, 62])

@piece('jam_label', 36 * 2.4, 40, bg='#f3ead2', sub='paper')
def jam_label(c):
    W, H = c.w_mm, c.h_mm
    navy, red = '#24305a', '#8e2a3a'
    c.rect(1, 1, W - 2, H - 2, outline=navy, width=0.5, radius=6)
    c.text(W / 2, 9, 'Confiture de', 'yesteryear', 6, red)
    c.text(W / 2, 19, 'BLEUETS SAUVAGES', 'playfair_sc', 6.2, navy, maxw=W - 10)
    c.text(W / 2, 26, 'WILD BLUEBERRY JAM', 'oswald:600', 3.2, navy, tracking=0.3)
    for k in range(7):
        art.berry(c, W / 2 - 16 + k * 5.4, 33 + (k % 2), 2.2)
    c.text(W / 2, 38, 'Mme Pruneau · 250 mL', 'crimson_i', 2.4, INK)
    c.finish(grain=0.7)
    c.wear_edges(0.4, width=1)


@piece('gingham', 80, 80, bg='#f4ece0', sub='cloth')
def gingham(c):
    for i in range(10):
        c.rect(i * 8, 0, 4, 80, fill=mix('#f4ece0', '#b0283a', 0.55), ink=None)
        c.rect(0, i * 8, 80, 4, fill=mix('#f4ece0', '#b0283a', 0.55), ink=None)
    for i in range(10):
        for j in range(10):
            c.rect(i * 8, j * 8, 4, 4, fill='#9a2030', ink=None)
    c.finish(grain=1.2, fibre=False)
    c.crinkle(0.8, 6, 16)


DIMS['dope'] = dict(w=50, h=110, d=28)

@piece('dope', 50, 80, bg='#e8dcc0', sub='film')
def dope(c):
    W, H = c.w_mm, c.h_mm
    green, red, black = '#2a4a32', '#b0281e', '#151210'
    c.rect(0, 0, W, H, fill=black)
    c.picture('mink_lake', 0, 22, W, 28, mode='color', fit='cover', sat=0.8)
    c.text(W / 2, 8, 'MOUCHE', 'blackops', 8, '#e8c23a')
    c.text(W / 2, 17, 'NOIRE', 'blackops', 8, '#e8c23a')
    c.text(W / 2, 56, 'INSECTIFUGE', 'oswald:700', 4.6, '#f2e6c8')
    c.text(W / 2, 62, 'INSECT REPELLENT', 'oswald:600', 3.6, '#f2e6c8')
    c.rect(4, 66, W - 8, 8, fill=red)
    c.text(W / 2, 70, 'DEET 30 % · 100 mL', 'oswald:700', 3.6, '#ffffff')
    c.finish(grain=0.3, fibre=False)
    c.scratches(10, 0.4, 6)


@piece('seeds_radish', 152, 114, bg='#f4ead2', sub='paper', kind='pouch')
def seeds_radish(c):
    seed_packet(c, 'radish', 'RADIS', 'RADISH', 'Rond écarlate · Scarlet Globe', '#a3261f', 'color')


@piece('seeds_pea', 152, 114, bg='#f4ead2', sub='paper', kind='pouch')
def seeds_pea(c):
    seed_packet(c, 'pea', 'POIS DE SENTEUR', 'SWEET PEA', 'Vivace · Perennial', '#6a2a5a', 'color')


@piece('seeds_tomato', 152, 114, bg='#f4ead2', sub='paper', kind='pouch')
def seeds_tomato(c):
    seed_packet(c, 'tomatoes', 'TOMATE', 'TOMATO', 'Précoce du Nord · Northern Early', '#b0281e', 'color')


def seed_packet(c, img, fr, en, var, color, mode):
    W, H = 76, 114
    c.rect(0, 0, W, H, fill='#f4ead2')
    c.rect(0, 0, W, 14, fill=color)
    c.text(W / 2, 7, 'SEMENCES BORÉALES', 'cinzel:700', 3.8, '#f4ead2', tracking=0.4)
    c.picture(img, 4, 17, W - 8, 66, mode=mode, fit='cover' if img == 'tomatoes' else 'contain')
    c.rect(4, 17, W - 8, 66, outline=color, width=0.4)
    c.text(W / 2, 90, fr, 'playfair_sc', 6.4, color, maxw=W - 8)
    c.text(W / 2, 97, en, 'oswald:700', 4.4, INK, tracking=0.4)
    c.text(W / 2, 103.5, var, 'crimson_i', 3.2, INK, maxw=W - 8)
    c.text(W / 2, 110, '2 g · 79¢', 'oswald:600', 3, color)
    bx = 76
    c.rect(bx, 0, W, H, fill='#f4ead2')
    c.text(bx + W / 2, 10, en.title(), 'yesteryear', 8, color)
    c.para(bx + 6, 18, W - 12, 'Sow outdoors after the last frost, 1 cm deep, in full sun. Keep moist. Thin to 5 cm. Northern Ontario: early June.', 'crimson', 3.2, INK)
    c.para(bx + 6, 50, W - 12, 'Semer à l\'extérieur après le dernier gel, à 1 cm de profondeur, en plein soleil. Garder humide.', 'crimson_i', 3.2, INK)
    c.barcode(bx + 14, 82, W - 28, 18, upc(len(img) * 13))
    c.text(bx + W / 2, 108, 'Lot 2026 · Emballé pour la saison', 'narrow:500', 2.4, INK)
    c.finish(grain=0.8, fade=0.15)
    c.crease([(0, 8), (152, 8)], 0.6, 0.8)
    c.wear_edges(0.6, width=2)


DIMS['worms'] = dict(r=48, h=55)

@piece('worms_lid', 96, 96, bg='#f4f1e8', sub='paper', kind='disc')
def worms_lid(c):
    cx = cy = 48
    c.ellipse(cx, cy, 48, 48, fill='#f4f1e8')
    c.ellipse(cx, cy, 46, 46, outline='#2a5a3a', width=1)
    c.picture('trout_leap', cx - 38, cy - 30, 76, 44, mode='color', fit='cover', mask='oval', feather=1.2, focus=(0.5, 0.45))
    c.text(cx, 14, 'VERS DE NUIT', 'graduate', 6.4, '#2a5a3a')
    c.text(cx, cy + 22, 'NIGHTCRAWLERS · 12', 'oswald:700', 5, '#1b1612')
    c.text(cx, cy + 30, 'Garder au frais · Keep cool', 'crimson_i', 4, '#1b1612')
    c.text(cx, cy + 37, 'Appâts Pruneau · $4.50', 'oswald:600', 3.6, '#a3261f')
    c.finish(grain=0.7)
    c.stain(60, 70, 8, '#6a5a3a', 0.2)


@piece('shells', 2 * 100 + 2 * 55, 65 + 2 * 55, bg='#2a3a2a', sub='board', k=0.9, kind='box')
def shells(c):
    w, h, d = 100, 65, 55
    green, yel, cream, red = '#2a3a2a', '#e8c23a', '#efe4c8', '#a3261f'
    c.rect(0, 0, c.w_mm, c.h_mm, fill=green)
    c.rect(4, 4, w - 8, d - 8, outline=yel, width=0.8)
    c.text(w / 2, 18, 'MUNITIONS BORÉALES', 'graduate', 5.6, cream, maxw=w - 12)
    c.text(w / 2, 32, 'CALIBRE 12 GA', 'oswald:700', 9, yel)
    c.text(w / 2, 43, '2¾" · plomb No 4 · 25', 'oswald:500', 4.6, cream)
    y0 = d
    c.rect(0, y0 + 8, w, 20, fill=red)
    c.text(w / 2, y0 + 18, 'BIRD SHOT · PETIT GIBIER', 'oswald:700', 6, cream, maxw=w - 8)
    for k in range(5):
        x = 14 + k * 18
        c.rect(x - 5, y0 + 34, 10, 22, fill=red, radius=1)
        c.rect(x - 5.5, y0 + 50, 11, 6, fill='#c9a24a', ink='gold')
    c.barcode(w + d + 6, y0 + 8, 34, 20, upc(35))
    c.finish(grain=0.6)
    box_frame(c, w, h, d, green)


# ================================================================================================ FOOD SURFACES (the kitchen's produce)
def organic(c, base, spots, n=300, rmin=0.4, rmax=2.0, emb=0.4):
    rs = c.rng
    for i in range(n):
        col = spots[i % len(spots)]
        c.ellipse(rs.random() * c.w_mm, rs.random() * c.h_mm, rmin + rs.random() * (rmax - rmin), rmin + rs.random() * (rmax - rmin) * 0.7,
                  fill=mix(base, col, 0.25 + rs.random() * 0.5), ink='ink', emboss=(rs.random() - 0.5) * emb)


@piece('onion_skin', 64, 64, bg='#b8762e', sub='food')
def onion_skin(c):
    for i in range(64):
        c.line([(i + math.sin(i) * 0.5, 0), (i + math.sin(i * 1.3) * 2, 64)], mix('#b8762e', '#e0a85a' if i % 3 else '#7a4a1a', 0.4), 0.5, emboss=0.3 * (1 if i % 2 else -1))
    c.finish(grain=1.0, fibre=False)


@piece('potato_skin', 64, 64, bg='#c6a06a', sub='food')
def potato_skin(c):
    organic(c, '#c6a06a', ['#8a6a3a', '#d8b884', '#6a5030'], 500, 0.3, 1.6, 0.6)
    c.finish(grain=1.4, fibre=False)


@piece('carrot', 64, 64, bg='#e0721e', sub='food')
def carrot(c):
    for i in range(0, 64, 3):
        c.line([(0, i + c.rng.random()), (64, i + c.rng.random() * 2)], mix('#e0721e', '#a84a10', 0.5), 0.35, emboss=-0.5)
    organic(c, '#e0721e', ['#f09a4a', '#c05a10'], 200, 0.3, 1.2, 0.3)
    c.finish(grain=0.9, fibre=False)


@piece('leaf', 64, 64, bg='#4a7a32', sub='food')
def leaf(c):
    for i in range(0, 64, 4):
        c.line([(i, 0), (i + 2, 64)], mix('#4a7a32', '#2a4a1a', 0.5), 0.4, emboss=-0.3)
    organic(c, '#4a7a32', ['#6a9a42', '#2a5a1a'], 200, 0.4, 1.4, 0.2)
    c.finish(grain=0.6, fibre=False)


@piece('garlic', 64, 64, bg='#ece4d6', sub='food')
def garlic(c):
    for i in range(0, 64, 2):
        c.line([(i, 0), (i + math.sin(i) * 3, 64)], mix('#ece4d6', '#b89a8a' if i % 6 == 0 else '#d8cec0', 0.5), 0.4, emboss=0.4)
    c.finish(grain=0.9, fibre=False)


@piece('beef', 64, 64, bg='#a8343a', sub='food')
def beef(c):
    organic(c, '#a8343a', ['#d8706a', '#6a1a1e', '#e8b0a0'], 900, 0.3, 1.0, 0.8)
    c.finish(grain=0.8, fibre=False)


@piece('sausage', 64, 64, bg='#c47a5a', sub='food')
def sausage(c):
    organic(c, '#c47a5a', ['#e0a080', '#8a4a30', '#f0d0b0'], 500, 0.3, 1.2, 0.3)
    c.finish(grain=0.6, fibre=False)


@piece('bacon_meat', 64, 64, bg='#c86a5a', sub='food')
def bacon_meat(c):
    organic(c, '#c86a5a', ['#f0c890', '#a84a3a'], 300, 0.4, 2.0, 0.4)
    c.finish(grain=0.8, fibre=False)


@piece('cheese_body', 64, 64, bg='#f0b84a', sub='food')
def cheese_body(c):
    organic(c, '#f0b84a', ['#f8d080', '#d89a30'], 200, 0.3, 1.0, 0.3)
    c.finish(grain=0.7, fibre=False)


@piece('wax_red', 40, 40, bg='#a8201e', sub='wax')
def wax_red(c):
    c.finish(grain=0.4, fibre=False)
    c.crinkle(0.5, 5, 8)


@piece('bread', 64, 64, bg='#b9803e', sub='food')
def bread(c):
    organic(c, '#b9803e', ['#9a5e26', '#c99652', '#7a4818', '#d8b072'], 900, 0.2, 0.9, 0.5)
    for i in range(40):
        c.ellipse(c.rng.random() * 64, c.rng.random() * 64, 0.4 + c.rng.random() * 1.2, 0.3 + c.rng.random() * 0.8, fill=mix('#b9803e', '#f2e6cc', 0.55), ink='matte', emboss=0.2)
    c.finish(grain=0.8, fibre=False)


@piece('wax_paper', 64, 64, bg='#efe8d8', sub='wax')
def wax_paper(c):
    c.crinkle(1.2, 8, 30)
    c.finish(grain=0.6, fibre=False)


@piece('kraft', 80, 80, bg='#b98f5e', sub='kraft')
def kraft(c):
    c.finish(grain=1.2)
    c.crinkle(0.6, 12, 16)


@piece('tomato_flesh', 50, 50, bg='#b0281e', sub='food')
def tomato_flesh(c):
    organic(c, '#b0281e', ['#d8482a', '#7a1410', '#e87a4a'], 300, 0.5, 2.5, 0.6)
    c.finish(grain=0.5, fibre=False)


@piece('egg_shell', 40, 40, bg='#d9b08a', sub='food')
def egg_shell(c):
    organic(c, '#d9b08a', ['#c4946a', '#e8c8a4'], 200, 0.2, 0.8, 0.1)
    c.finish(grain=0.5, fibre=False)


@piece('blueberry', 40, 40, bg='#2e3a6e', sub='food')
def blueberry(c):
    organic(c, '#2e3a6e', ['#5a6aa8', '#1a2040', '#8a94c0'], 200, 0.4, 1.6, 0.2)
    c.finish(grain=0.4, fibre=False)


# plastic caps and closures
for _k, _c in (('cap_red', '#b0281e'), ('cap_white', '#efefea'), ('cap_black', '#1b1a18'), ('cap_blue', '#1f4a8a'), ('cap_yellow', '#e8b82a'), ('cap_green', '#2a5a2e')):
    def _mk(col):
        def f(c):
            for i in range(0, 30, 1):
                c.rect(i, 0, 0.5, 30, fill=mix(col, '#000000', 0.12), ink='ink', emboss=-0.5)
            c.finish(grain=0.3, fibre=False)
        return f
    PIECES[_k] = dict(w=30, h=30, bg=_c, sub='plastic', k=1.0, fn=_mk(_c), kind='flat')


# ================================================================================================ round 7 photoreal pass
@piece('mince', 90, 90, bg='#7a1f22', sub='food', k=1.6)
def mince(c):
    """lean ground beef: extruded strands of red meat streaked with fat, packed in a mound"""
    import random
    rs = random.Random(77)
    reds = ['#8a2628', '#a3363a', '#74202a', '#b24844', '#943030', '#b85a56', '#9c3c3e']
    for i in range(1800):
        x, y = rs.random() * 96 - 3, rs.random() * 96 - 3
        a = rs.random() * math.tau
        pts = [(x, y)]
        for k in range(rs.randint(2, 5)):
            a += rs.uniform(-1.0, 1.0)
            x += math.cos(a) * 1.3
            y += math.sin(a) * 1.3
            pts.append((x, y))
        w = rs.uniform(2.0, 3.0)
        fat = rs.random() < 0.1
        col = mix(rs.choice(reds), '#ecc8bc', rs.uniform(0.55, 0.8)) if fat else mix(rs.choice(reds), '#5a1418', rs.uniform(0, 0.25))
        c.line(pts, mix(col, '#2a0808', 0.45), w * 1.1, emboss=0.25)
        c.line(pts, col, w * 0.85, emboss=0.7)
        c.line([(px - 0.2, py - 0.3) for px, py in pts], mix(col, '#f6c8bc', 0.18), w * 0.25, emboss=0.85)
    c.finish(grain=0.5, mottle=0.8, fibre=False)


@piece('pop_spruce', TAU * 33.2, 92, bg='#1e4a32', sub='tin_lacq', kind='wrap')
def pop_spruce(c):
    W, H = c.w_mm, c.h_mm
    green, cream, gold, red = '#1c4630', '#f2e8cc', '#d4aa4a', '#a3261f'
    c.rect(0, 0, W, H, fill=green)
    for i in range(int(W // 14) + 1):
        art.spruce(c, i * 14 + 7, H - 4, 22 + (i % 3) * 4, mix(green, '#0c2418', 0.5))
    cx = W / 2
    c.text(cx, 18, 'Boréale', 'yesteryear', 11, cream)
    c.text(cx, 36, 'BIÈRE', 'alfa', 10, gold, ink='gold')
    c.text(cx, 47, "D'ÉPINETTE", 'alfa', 8, gold, ink='gold')
    c.text(cx, 57, 'SPRUCE BEER · SOFT DRINK', 'oswald:600', 3.6, cream, tracking=0.3)
    c.text(cx, 64, 'boisson gazeuse · sans alcool', 'crimson_i', 3.4, cream)
    c.text(cx, 72, '355 mL', 'oswald:700', 4.6, cream)
    c.barcode(cx + 44, 20, 22, 12, upc(40))
    c.para(cx - 70, 18, 30, 'Carbonated water, sugar, spruce extract, caramel colour. / Eau gazéifiée, sucre, extrait d\'épinette, caramel. Dépôt 10¢', 'narrow:500', 2.4, cream)
    c.finish(grain=0.3, mottle=0.3)
    c.scratches(14, 0.5, 6)


@piece('can_alu', 60, 60, bg='#c8ccd0', sub='tin')
def can_alu(c):
    for i in range(60):
        c.rect(0, i, 60, 0.5, fill=mix('#c8ccd0', '#e8eaec' if i % 2 else '#a8acb0', 0.3), ink='silver')
    c.finish(grain=0.3)


@piece('bars', 180, 36 * 4, bg='#ffffff', sub='film', k=1.2)
def bars(c):
    for i, (n, s, f, bg, fg, ac) in enumerate([
            ('CASTOR', 'CARAMEL · PEANUTS', 'caramel et arachides · 52 g', '#6a2a1a', '#f4d27a', '#d8a23a'),
            ('HUARD NOIR', 'DARK CHOCOLATE', 'chocolat noir 70 % · 45 g', '#14181c', '#e8e0d0', '#8a8a8a'),
            ('ÉRABLE', 'MAPLE CRUNCH', 'croquant à l\'érable · 50 g', '#c47a1a', '#fff4dc', '#8e2a1e'),
            ('BONHOMME', 'COCONUT · NOIX DE COCO', 'enrobé de chocolat · 48 g', '#e8e2d4', '#8e2a1e', '#2a4a8a')]):
        y0 = i * 36
        c.rect(0, y0, 180, 36, fill=bg)
        _bar_row(c, y0, n, s, f, bg, fg, ac)
    c.finish(grain=0.2, fibre=False)
    c.crinkle(0.8, 4, 30)


def _bar_row(c, y0, name, sub, fr, bg, fg, accent):
    c.rect(0, y0, 180, 3, fill=accent)
    c.rect(0, y0 + 33, 180, 3, fill=accent)
    c.text(45, y0 + 14, name, 'alfa', 9, fg, maxw=80)
    c.text(45, y0 + 23.5, sub, 'oswald:600', 3.6, fg, tracking=0.3, maxw=80)
    c.text(45, y0 + 29, fr, 'crimson_i', 2.8, fg, maxw=80)
    c.barcode(140, y0 + 8, 30, 18, upc(len(name) * 7))
    c.para(96, y0 + 6, 40, 'Sugar, glucose, milk, cocoa butter, peanuts. / Sucre, glucose, lait, beurre de cacao.', 'narrow:500', 2.3, fg)


# ================================================================================================ r9-pack: more of a northern general store
def r9_box(c, w, h, d, bg, front, back_en, back_fr, n, maker, side=None, side_col='#ffffff', flap=None, price=None, kind=None):
    """a printed carton on the [front w][right d][back w][left d] x [top d][body h][bottom d] dieline: the hero front,
    a bilingual back with nutrition (food) or directions, branded sides, flaps, folds and shelf wear"""
    W, H = c.w_mm, c.h_mm
    c.rect(0, 0, W, H, fill=bg)
    front(c, 0, d, w, h)
    bx = w + d
    c.rect(bx + 3, d + 3, w - 6, h - 6, fill='#f6efdc', radius=1.5)
    y = d + 6
    if kind:
        nutri(c, bx + 5, y, min(48, w - 10), kind, fs=2.2)
        y += 52
    y += back_text(c, bx + 6, y, w - 12, back_en, back_fr, fs=min(3.0, w / 30))
    made_in(c, bx + 6, d + h - 30, w - 12, *maker)
    c.barcode(bx + w / 2 - 15, d + h - 22, 30, 16, upc(n))
    for sx in (w, 2 * w + d):
        if side:
            c.text(sx + d / 2, d + h / 2, side, 'oswald:700', min(d * 0.42, 9), side_col, rot=90, maxw=h - 10)
    if flap:
        c.text(w / 2, d / 2, flap, 'oswald:700', min(d * 0.35, 6), side_col, maxw=w - 8)
    c.inkjet(bx + 6, d + 2, 'BB/MA 27 JA %02d' % (n % 28 + 1), 2.4)
    c.finish(grain=0.6, fade=0.12)
    box_frame(c, w, h, d, bg)
    c.wear_edges(0.7, width=1.8)
    if price:
        c.price_sticker(w * 0.74, d + h * 0.9, price, w=min(22, w * 0.34), h=min(11, w * 0.17), rot=-7)


def r9_can(c, bg, hero, n, kind, price=None, rim=None):
    """a paper can label: the hero centred (x = W/2 faces the shopper), nutrition and the UPC round the back"""
    W, H = c.w_mm, c.h_mm
    c.rect(0, 0, W, H, fill=bg)
    hero(c, W / 2, H)
    if kind:
        nutri(c, W / 2 + W * 0.27, 6, 40, kind, fs=1.9)
    c.barcode(W / 2 - W * 0.34 - 14, H * 0.3, 28, 15, upc(n))
    c.finish(grain=0.7, fade=0.15)
    c.wear_edges(0.9, edges='tb', width=2)
    if price:
        c.price_sticker(W / 2 + 26, H * 0.2, price, rot=-6)


DIMS['stew'] = dict(r=37.8, h=110, labelY=[8, 104])

@piece('stew', TAU * 37.8, 96, bg='#5a1e16', sub='paper', kind='wrap')
def stew(c):
    oxb, gold, cream = '#5a1e16', '#d8a84a', '#f4e8cc'
    def hero(c, cx, H):
        c.rect(cx - 44, 0, 88, H, fill=cream)
        c.rect(cx - 44, 0, 88, 16, fill=oxb)
        c.text(cx, 8.5, 'LE BŒUF TÊTU', 'rye', 7.6, gold, maxw=82)
        c.picture('bull', cx - 34, 19, 68, 34, mode='ink', ink=oxb, fit='contain', levels=(0.2, 0.9))
        c.text(cx, 62, 'RAGOÛT DE BŒUF', 'alfa', 8.4, oxb, maxw=84)
        c.text(cx, 71, 'BEEF STEW', 'oswald:700', 6.4, '#2a2a2a', tracking=0.4)
        c.rect(cx - 44, 78, 88, 18, fill=oxb)
        c.text(cx, 84, 'pommes de terre · carottes · potatoes · carrots', 'crimson_i', 3.2, cream, maxw=84)
        c.text(cx, 91, '425 g', 'oswald:700', 5.4, gold)
    r9_can(c, oxb, hero, 41, 'soup', '$3.75')


DIMS['soup_tomato'] = dict(r=33, h=100, labelY=[6, 94])

@piece('soup_tomato', TAU * 33, 88, bg='#b02a1e', sub='paper', kind='wrap')
def soup_tomato(c):
    red, cream, green = '#b02a1e', '#f6ecd0', '#2f5a2e'
    def hero(c, cx, H):
        c.rect(0, 0, c.w_mm, 14, fill=green)
        c.text(cx, 7, 'Mère Gagnon', 'yesteryear', 8, cream)
        c.ellipse(cx, 40, 24, 22, fill=cream)
        c.picture('tomatoes', cx - 22, 20, 44, 40, mode='color', fit='cover', mask='oval', feather=0.8)
        c.text(cx, 69, 'SOUPE AUX TOMATES', 'rye', 6.6, cream, maxw=74)
        c.text(cx, 77, 'TOMATO SOUP · 284 mL', 'oswald:700', 4, '#f2c84a', tracking=0.2)
    r9_can(c, red, hero, 42, 'soup')


DIMS['coffee_dark'] = dict(r=50.5, h=131, labelY=[6, 122])

@piece('coffee_dark', TAU * 50.65, 116, bg='#141210', sub='tin_lacq', kind='wrap')
def coffee_dark(c):
    blk, gold, oxb, cream = '#141210', '#c9a24a', '#6a1a16', '#efe2c2'
    W, H = c.w_mm, c.h_mm
    c.rect(0, 0, W, H, fill=blk)
    for y in (6, H - 8):
        c.rect(0, y, W, 2, fill=gold, ink='gold')
    cx = W / 2
    c.rect(cx - 52, 14, 104, 88, fill=oxb, radius=3)
    c.rect(cx - 49, 17, 98, 82, outline=gold, width=0.6, ink='gold', radius=2)
    c.text(cx, 28, 'CAFÉ', 'cinzel:700', 7, gold, tracking=1.2, ink='gold')
    c.text(cx, 44, 'BÛCHERON', 'abril', 15, cream, maxw=94)
    art.crossed_axes(c, cx, 62, 14, head=gold, handle=cream)
    c.text(cx, 78, 'MÉLANGE FORT', 'oswald:700', 7, gold, tracking=0.5, ink='gold')
    c.text(cx, 87, 'DARK ROAST · GROUND · MOULU', 'oswald:600', 4.2, cream, tracking=0.3)
    c.text(cx, 95, '454 g · 1 lb', 'oswald:700', 4.6, gold, ink='gold')
    for k in range(9):
        art.coffee_bean(c, cx + 70 + (k % 3) * 9, 30 + (k // 3) * 12, 3.2, k * 0.7)
    nutri(c, cx + 104, 14, 44, 'coffee', fs=2.0)
    c.barcode(cx - 100, 60, 32, 16, upc(43))
    c.para(cx - 150, 18, 60, 'Roasted dark over maple wood in Hearst, Ontario, for the men who start before the sun. / Torréfié foncé au bois d\'érable à Hearst.', 'crimson_i', 3.4, cream)
    c.finish(grain=0.4, fade=0.1)
    c.scratches(18, 0.6, 8)
    c.wear_edges(0.8, edges='tb', width=2)


DIMS['corned_beef'] = dict(w=95, h=50, d=60)

@piece('corned_beef', 2 * 95 + 2 * 60, 50 + 2 * 60, bg='#c8b27a', sub='tin_lacq', k=0.9, kind='box')
def corned_beef(c):
    oxb, gold, cream = '#7a1e18', '#d8b04a', '#f2e6c4'
    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill=oxb)
        c.rect(x, y + 3, w, 1.2, fill=gold, ink='gold')
        c.rect(x, y + h - 4, w, 1.2, fill=gold, ink='gold')
        c.text(x + w / 2, y + 13, 'BŒUF SALÉ', 'alfa', 9, cream, maxw=w - 6)
        c.text(x + w / 2, y + 24, 'CORNED BEEF', 'oswald:700', 7, gold, tracking=0.4, ink='gold')
        c.text(x + w / 2, y + 34, 'Le Bœuf Têtu', 'yesteryear', 6.4, cream)
        c.text(x + w / 2, y + 42, '340 g', 'oswald:700', 4.6, gold, ink='gold')
    r9_box(c, 95, 50, 60, '#c8b27a', front, 'Open with the key. Slice cold for sandwiches or fry with onions and potatoes for hash.',
           'Ouvrir avec la clé. Trancher froid ou faire revenir avec oignons et pommes de terre.', 44, ('Le Bœuf Têtu', 'Kapuskasing, Ont.'),
           side='BŒUF SALÉ · CORNED BEEF', side_col=oxb, price='$4.50')


DIMS['crackers'] = dict(w=150, h=200, d=60)

@piece('crackers', 2 * 150 + 2 * 60, 200 + 2 * 60, bg='#1f4a8a', sub='board', k=0.85, kind='box')
def crackers(c):
    blue, red, cream, gold = '#1f4a8a', '#b02a22', '#f6efdc', '#e2b84a'
    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill=blue)
        c.rect(x, y + 34, w, 108, fill=cream)
        c.text(x + w / 2, y + 12, 'ÉPICERIE BORÉALE', 'cinzel:700', 6, gold, tracking=0.6)
        c.text(x + w / 2, y + 25, 'Biscuits soda', 'lobster', 12, cream)
        for i in range(3):
            for j in range(2):
                cx, cy = x + 30 + i * 45, y + 58 + j * 40
                c.rect(cx - 19, cy - 16, 38, 32, fill='#e8cf94', radius=2.4, emboss=0.6)
                for a in range(3):
                    for b in range(3):
                        c.ellipse(cx - 10 + a * 10, cy - 9 + b * 9, 0.9, 0.9, fill='#a88a50')
        c.text(x + w / 2, y + 128, 'SODA CRACKERS', 'oswald:700', 11, blue, tracking=0.5)
        c.banner(x + w / 2, y + 156, w - 20, 16, red, 'SALÉS · SALTED TOPS', size=6.4, tcolor=cream)
        c.text(x + w / 2, y + 182, '450 g · 4 sachets frais · 4 fresh packs', 'oswald:600', 5, cream, maxw=w - 10)
        art.wheat_ear(c, x + 12, y + 196, 26, -1.2, gold)
        art.wheat_ear(c, x + w - 12, y + 196, 26, -1.9, gold)
    r9_box(c, 150, 200, 60, '#1f4a8a', front, 'Crisp, flaky soda crackers baked in Timmins since 1931. With soup, cheese or a can of sardines at the camp.',
           'Biscuits soda croustillants cuits à Timmins depuis 1931. Avec la soupe, le fromage ou les sardines au camp.', 45,
           ('Épicerie Boréale', 'Timmins, Ont.'), side='BISCUITS SODA · SODA CRACKERS', side_col='#f6efdc', flap='ÉPICERIE BORÉALE', price='$3.50', kind='cookies')


DIMS['spaghetti'] = dict(w=75, h=250, d=32)

@piece('spaghetti', 2 * 75 + 2 * 32, 250 + 2 * 32, bg='#f2c22e', sub='board', k=0.85, kind='box')
def spaghetti(c):
    blue, yel, cream, red = '#1f4a8a', '#f2c22e', '#f8f1dc', '#c02a22'
    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill=blue)
        c.text(x + w / 2, y + 12, 'MOULIN BLEU', 'cinzel:700', 5.6, yel, tracking=0.4, maxw=w - 6)
        art.windmill(c, x + w / 2, y + 62, 40, cream)
        c.rect(x + 6, y + 74, w - 12, 120, fill=yel)
        for k in range(16):
            c.rect(x + 12 + k * 3.3, y + 80, 1.1, 74, fill='#e8b23a', emboss=0.4)
        c.text(x + w / 2, y + 168, 'SPAGHETTI', 'alfa', 9.6, blue, maxw=w - 14)
        c.text(x + w / 2, y + 182, 'pâtes de blé dur', 'crimson_i', 4.6, INK)
        c.text(x + w / 2, y + 189, 'durum wheat pasta', 'crimson_i', 4.6, INK)
        c.text(x + w / 2, y + 214, '900 g', 'oswald:700', 10, yel)
        c.text(x + w / 2, y + 230, 'Cuisson 10 min · Cook 10 min', 'oswald:600', 3.8, cream, maxw=w - 6)
    r9_box(c, 75, 250, 32, '#1f4a8a', front, 'Boil 4 L of salted water, add the spaghetti, cook 10 minutes, drain.',
           'Porter 4 L d\'eau salée à ébullition, ajouter les pâtes, cuire 10 minutes, égoutter.', 46,
           ('Moulin Bleu', 'New Liskeard, Ont.'), side='SPAGHETTI · MOULIN BLEU', side_col='#f2c22e', price='$2.75', kind='cookies')


DIMS['candles'] = dict(w=70, h=170, d=42)

@piece('candles', 2 * 70 + 2 * 42, 170 + 2 * 42, bg='#f4ead2', sub='board', k=0.9, kind='box')
def candles(c):
    blk, yel, cream, red = '#1c1814', '#e8c23a', '#f4ead2', '#b02a1e'
    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill=cream)
        c.rect(x, y, w, 26, fill=blk)
        c.text(x + w / 2, y + 13, 'FEU FOLLET', 'rye', 7.6, yel, maxw=w - 6)
        for k in range(3):
            cx = x + 18 + k * 17
            c.rect(cx - 4.5, y + 70, 9, 64, fill='#f8f4ea', outline='#c8bca0', width=0.3)
            c.line([(cx, y + 70), (cx, y + 64)], blk, 0.7)
            art.flame(c, cx, y + 64, 16)
        c.text(x + w / 2, y + 144, 'CHANDELLES', 'alfa', 7.4, red, maxw=w - 6)
        c.text(x + w / 2, y + 153, 'UTILITY CANDLES', 'oswald:700', 4.6, blk, tracking=0.2, maxw=w - 6)
        c.text(x + w / 2, y + 162, '6 × 7 h', 'oswald:700', 5, blk)
    r9_box(c, 70, 170, 42, '#1c1814', front, 'For the camp and the power cut. Never leave a burning candle unattended. Keep away from children and curtains.',
           'Pour le camp et les pannes. Ne jamais laisser une chandelle allumée sans surveillance.', 47,
           ('Allumettes Feu Follet', 'Pembroke, Ont.'), side='CHANDELLES · CANDLES', side_col='#e8c23a', price='$3.25')


DIMS['coils'] = dict(w=130, h=130, d=28)

@piece('coils', 2 * 130 + 2 * 28, 130 + 2 * 28, bg='#151210', sub='board', k=0.85, kind='box')
def coils(c):
    blk, yel, green, cream = '#151210', '#e8c23a', '#3a6a2a', '#f2e6c8'
    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill=blk)
        c.text(x + w / 2, y + 12, 'MOUCHE NOIRE', 'blackops', 10, yel, maxw=w - 8)
        cx, cy = x + w / 2, y + 58
        c.ellipse(cx, cy, 34, 34, fill='#24301c')
        pts = []
        for i in range(260):
            t = i / 259 * 4.2 * TAU
            r = 4 + 28 * i / 259
            pts.append((cx + math.cos(t) * r, cy + math.sin(t) * r))
        c.line(pts, green, 2.6, emboss=0.6)
        c.text(x + w / 2, y + 102, 'SPIRALES ANTI-MOUSTIQUES', 'oswald:700', 6, cream, maxw=w - 8)
        c.text(x + w / 2, y + 111, 'MOSQUITO COILS', 'oswald:700', 7, yel, tracking=0.3)
        c.text(x + w / 2, y + 122, '10 spirales · 10 coils · 7 h', 'oswald:500', 4.4, cream)
    r9_box(c, 130, 130, 28, '#151210', front, 'CAUTION: Use outdoors only. Burn on the metal stand on a non-flammable surface. Do not inhale smoke.',
           'ATTENTION : Usage extérieur seulement. Brûler sur le support métallique. Ne pas inhaler la fumée.', 48,
           ('Mouche Noire', 'Kenora, Ont.'), side='MOUCHE NOIRE', side_col='#e8c23a', price='$4.25')


DIMS['soap'] = dict(w=62, h=92, d=30)

@piece('soap_box', 2 * 62 + 2 * 30, 92 + 2 * 30, bg='#2a4a32', sub='board', k=1.0, kind='box')
def soap_box(c):
    green, cream, gold, brown = '#2a4a32', '#f2e6c8', '#d6b056', '#4a2a16'
    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill=green)
        c.rect(x + 3, y + 3, w - 6, h - 6, outline=gold, width=0.5, ink='gold')
        c.text(x + w / 2, y + 12, 'Savonnerie', 'yesteryear', 6, cream)
        c.text(x + w / 2, y + 20, 'DU LAC', 'playfair_sc', 6.6, gold, ink='gold')
        art.spruce(c, x + w / 2 - 10, y + 52, 26, '#16301c', snow=None)
        art.spruce(c, x + w / 2 + 9, y + 54, 22, '#1e3a24', snow=None)
        c.text(x + w / 2, y + 64, 'GOUDRON DE PIN', 'oswald:700', 4.4, cream, maxw=w - 8)
        c.text(x + w / 2, y + 72, 'PINE TAR SOAP', 'oswald:700', 5, gold, ink='gold', maxw=w - 8)
        c.text(x + w / 2, y + 84, '110 g', 'oswald:600', 4, cream)
    r9_box(c, 62, 92, 30, '#2a4a32', front, 'For hands black with pitch and the black fly season.',
           'Pour les mains noires de gomme et la saison des mouches.', 49, ('Savonnerie du Lac', 'Kettle Lake, Ont.'), side='PINE TAR', side_col='#d6b056', price='$2.50')


DIMS['bandages'] = dict(w=80, h=105, d=32)

@piece('bandages', 2 * 80 + 2 * 32, 105 + 2 * 32, bg='#f6f2e8', sub='board', k=0.95, kind='box')
def bandages(c):
    green, cream, blk = '#1e6a4a', '#f6f2e8', '#1b1714'
    def front(c, x, y, w, h):
        c.rect(x, y, w, h, fill=cream)
        c.rect(x, y, w, 22, fill=green)
        c.text(x + w / 2, y + 11, 'PHARMACIE BORÉALE', 'oswald:700', 4.8, cream, tracking=0.3, maxw=w - 6)
        c.rect(x + w / 2 - 6, y + 30, 12, 32, fill=green)
        c.rect(x + w / 2 - 16, y + 40, 32, 12, fill=green)
        c.rect(x + 8, y + 68, w - 16, 9, fill='#e2b48a', radius=4.5)
        c.rect(x + w / 2 - 7, y + 69, 14, 7, fill='#f2e2cc')
        c.text(x + w / 2, y + 86, 'PANSEMENTS', 'alfa', 7, green, maxw=w - 6)
        c.text(x + w / 2, y + 94, 'ADHESIVE BANDAGES · 30', 'oswald:700', 3.8, blk, maxw=w - 6)
    r9_box(c, 80, 105, 32, '#1e6a4a', front, 'Clean and dry the wound. Apply the pad without touching it. Change daily.',
           'Nettoyer et sécher la plaie. Appliquer sans toucher le tampon. Changer chaque jour.', 50,
           ('Pharmacie Boréale', 'Cochrane, Ont.'), side='PANSEMENTS · BANDAGES', side_col='#f6f2e8', price='$3.00')


DIMS['lamp_oil'] = dict(w=95, h=185, d=58)

@piece('lamp_oil', 2 * 95 + 2 * 58, 185, bg='#a3261f', sub='tin_lacq', kind='band')
def lamp_oil(c):
    red, blk, cream, yel = '#a3261f', '#1c1814', '#f4ead2', '#e8c23a'
    W, H = c.w_mm, c.h_mm
    w, d = 95, 58
    c.rect(0, 0, W, H, fill=red)
    c.rect(0, 0, w, 30, fill=blk)
    c.text(w / 2, 15, 'FEU FOLLET', 'rye', 9.4, yel, maxw=w - 8)
    c.ellipse(w / 2, 70, 30, 30, fill=cream)
    art.flame(c, w / 2, 92, 42)
    c.text(w / 2, 116, 'HUILE À LAMPE', 'alfa', 10, cream, maxw=w - 8)
    c.text(w / 2, 128, 'LAMP OIL · KEROSENE', 'oswald:700', 6.2, yel, tracking=0.2, maxw=w - 8)
    c.text(w / 2, 140, 'sans odeur · odourless', 'crimson_i', 5, cream)
    c.rect(6, 148, w - 12, 18, fill=blk)
    c.text(w / 2, 157, 'COMBUSTIBLE · 1 L', 'oswald:700', 6, yel)
    bx = w + d
    c.rect(bx + 3, 6, w - 6, H - 12, fill=cream)
    back_text(c, bx + 7, 12, w - 14, 'CAUTION: Combustible. Keep away from flame and children. Harmful or fatal if swallowed: do not induce vomiting. Fill lamps cold, outdoors.',
              'ATTENTION : Combustible. Garder loin des flammes et des enfants. Nocif ou mortel en cas d\'ingestion.', fs=2.8)
    made_in(c, bx + 7, H - 40, w - 14, 'Feu Follet', 'Pembroke, Ont.')
    c.barcode(bx + w / 2 - 15, H - 30, 30, 16, upc(51))
    for sx in (w, 2 * w + d):
        c.text(sx + d / 2, H / 2, 'HUILE À LAMPE · LAMP OIL', 'oswald:700', 8, cream, rot=90, maxw=H - 20)
    c.finish(grain=0.4, fade=0.1)
    c.scratches(20, 0.7, 9)
    c.wear_edges(1.0, width=2.5)
    c.price_sticker(w * 0.76, 140, '$6.50', rot=8)


DIMS['bar_oil'] = dict(w=105, h=200, d=62)

@piece('bar_oil', 2 * 105 + 2 * 62, 200, bg='#e8c23a', sub='plastic', kind='band')
def bar_oil(c):
    yel, blk, cream, oxb = '#e8b22a', '#1c1814', '#f6f0dc', '#6a1a16'
    W, H = c.w_mm, c.h_mm
    w, d = 105, 62
    c.rect(0, 0, W, H, fill=yel)
    c.rect(4, 10, w - 8, H - 20, fill=blk, radius=3)
    c.text(w / 2, 26, 'VOLTIGEUR', 'graduate', 11, yel, maxw=w - 14)
    art.bolt(c, w / 2, 58, 36, yel)
    c.text(w / 2, 92, 'HUILE À CHAÎNE', 'oswald:700', 9.4, cream, maxw=w - 14)
    c.text(w / 2, 104, 'BAR & CHAIN OIL', 'oswald:700', 8.4, yel, maxw=w - 14)
    c.rect(10, 114, w - 20, 0.6, fill=yel)
    c.text(w / 2, 124, 'tout temps · all season', 'crimson_i', 5.4, cream)
    c.text(w / 2, 136, 'anti-projection · tacky', 'crimson_i', 5.4, cream)
    c.text(w / 2, 166, '1 L', 'oswald:700', 16, yel)
    bx = w + d
    c.rect(bx + 4, 10, w - 8, H - 20, fill=cream)
    back_text(c, bx + 8, 16, w - 16, 'Fill the bar oil reservoir every time you fill the saw with gas. Check the chain is oiling before you cut.',
              'Remplir le réservoir d\'huile à chaque plein d\'essence. Vérifier que la chaîne est lubrifiée.', fs=3.0)
    made_in(c, bx + 8, H - 46, w - 16, 'Voltigeur', 'Sudbury, Ont.')
    c.barcode(bx + w / 2 - 16, H - 34, 32, 18, upc(52))
    for sx in (w, 2 * w + d):
        c.text(sx + d / 2, H / 2, 'VOLTIGEUR · BAR & CHAIN', 'oswald:700', 9, blk, rot=90, maxw=H - 20)
    c.finish(grain=0.3, fibre=False)
    c.scratches(14, 0.5, 8)
    c.grime(0.25)
    c.wear_edges(0.6, width=2)


DIMS['pop_bottle'] = dict(r=30, h=200)

def pop_label(c, fr, en, bg, fg, accent):
    W, H = c.w_mm, c.h_mm
    c.rect(0, 0, W, H, fill=bg)
    c.rect(0, 2, W, 1.2, fill=accent)
    c.rect(0, H - 3.2, W, 1.2, fill=accent)
    cx = W / 2
    c.text(cx, 11, 'Breuvages Huard', 'yesteryear', 6.4, fg)
    c.text(cx, 24, fr, 'alfa', 7.4, accent, maxw=W - 6)
    c.text(cx, 33, en, 'oswald:700', 4.6, fg, tracking=0.3, maxw=W - 6)
    c.text(cx, 41, '355 mL · consignée 10¢ · deposit', 'oswald:500', 2.8, fg, maxw=W - 6)
    c.finish(grain=0.5)
    c.wear_edges(0.5, width=1.2)


@piece('pop_ginger', 94, 46, bg='#1e5a32', sub='paper')
def pop_ginger(c):
    pop_label(c, 'SODA GINGEMBRE', 'GINGER ALE', '#1e5a32', '#f4ead2', '#e8c23a')


@piece('pop_grape', 94, 46, bg='#f4ead2', sub='paper')
def pop_grape(c):
    pop_label(c, 'SODA AUX RAISINS', 'GRAPE SODA', '#f4ead2', '#2a1a3a', '#6a2a7a')


@piece('milk_choc', 4 * 70, 190 + 40, bg='#f7f8f8', sub='coated', k=0.9, kind='carton')
def milk_choc(c):
    brown, red, cream = '#5a3220', '#c02a22', '#f7f2e8'
    G = 40
    for i in range(4):
        x0 = i * 70
        c.rect(x0, 0, 70, G, fill=brown if i % 2 == 0 else cream)
        if i % 2 == 0:
            c.text(x0 + 35, G * 0.55, 'LAURENTIDE', 'playfair_sc', 6.4, cream, maxw=62)
        else:
            c.poly([(x0, G), (x0 + 35, 4), (x0 + 70, G)], fill=mix(brown, cream, 0.75))
            c.crease([(x0, G), (x0 + 35, 4), (x0 + 70, G)], 1.0, 0.8, 0.1)
        c.rect(x0, G, 70, 190, fill=cream)
        if i % 2 == 0:
            c.rect(x0, G, 70, 22, fill=brown)
            c.text(x0 + 35, G + 11, 'Laiterie Laurentide', 'yesteryear', 7.4, cream, maxw=64)
            c.picture('cow', x0 + 4, G + 28, 62, 50, mode='ink', ink=brown, levels=(0.25, 0.9), fit='contain')
            c.text(x0 + 35, G + 92, 'LAIT AU', 'abril', 10, brown)
            c.text(x0 + 35, G + 106, 'CHOCOLAT', 'abril', 11, brown, maxw=64)
            c.text(x0 + 35, G + 118, 'CHOCOLATE MILK', 'oswald:700', 5.2, red, tracking=0.2, maxw=64)
            c.rect(x0 + 15, G + 126, 40, 14, fill=brown)
            c.text(x0 + 35, G + 133, '1 % M.G.', 'oswald:700', 6, cream)
            c.text(x0 + 35, G + 175, '1 L', 'oswald:700', 14, brown)
        elif i == 1:
            nutri(c, x0 + 3, G + 6, 64, 'milk', fs=3.0)
            c.barcode(x0 + 10, G + 150, 50, 28, upc(53))
        else:
            c.text(x0 + 35, G + 14, 'Garder au froid', 'oswald:700', 5, brown)
            c.text(x0 + 35, G + 22, 'Keep refrigerated', 'oswald:600', 4.4, brown)
            c.inkjet(x0 + 10, G + 120, 'MA/BB DE 11', 3.2, color='#3a2a6a')
    c.finish(grain=0.4, fibre=False)
    for i in range(1, 4):
        c.crease([(i * 70, 0), (i * 70, 230)], 0.8, 0.6, 0.05)
