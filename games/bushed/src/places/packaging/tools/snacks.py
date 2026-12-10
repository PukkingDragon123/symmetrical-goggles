# r12-snacks: five snacks of the Kettle Lake country and their store displays, drawn on their real dielines for the
# snack atlas (make_snacks.py). UPDATE 1 (the owner: "high res pixel art font, more simple text, no ai effects and
# exploding effects, less saturated colour, more nature handmade vibes"): small-batch general-store goods. Kraft and
# oatmeal stock, two or three muted inks, a woodcut or engraved plate on every front, rubber stamps, glued paper
# labels, and every word in high-resolution pixel type (pxtype.py). A front says the name, one descriptor, the weight
# and the maker; the back keeps a quiet legal block. No bursts, rays, dots, bubbles, glows or gradients.
# Every brand is invented for the game's world; every mascot is a real public-domain picture of the critter the game
# is haunted by (Coert Du Bois's plates for William T. Cox's "Fearsome Creatures of the Lumberwoods", 1910;
# Schongauer's wild man; Vedder's sea serpent pulled as a three-ink screen print).
#
#   GUMBEROO  tout garni / all-dressed kettle chips, 200 g kraft pillow bag   Croustilles du Brûlé Ltée, Grosnez (Ont.)
#   SASQUATCH maple milk chocolate, 85 g (paper band over plain foil)         Chocolaterie Grosnez
#   HODAG     smoked pepperoni stick, 50 g (waxed kraft wrap, crimped ends)   Fumoir Gagnon & Fils, Lac-Kettle (Ont.)
#   SQUONK    Larmes de Squonk / Squonk Tears, blueberry hard candy, 45 g     Confiserie Boréale, Kettle Lake
#   BRUMES    maple cream soda, 355 mL can with a glued paper label           Breuvages du Lac-des-Brumes, Grosnez
#
# Dielines (mm, x right, y down; the 3D forms in src/places/packaging/snacks.ts read the same numbers from DIMS):
#   gum_bag      [front 230][back 230] x 330: crimped seals 14 top and bottom, the back's fin seal at its centre
#   sas_band     [front 136 x 55][top edge 12][back 55][bottom edge 12] rows (the paper band, 136 long)
#   hodag_stick  230 (along the stick) x [front 24][side 13][back 24][side 13][fin 8] rows; crimps 16 at each end
#   squonk_box   [front 62][right 24][back 62][left 24] x [top 24][body 95][bottom 24]
#   brumes_body  208.6 round x 92 (y 10..102 of the can); brumes_lid 66 x 66 twice (lid, base)
#   *_tray       header card, front wall, side wall (+ plain inner board), as in snacks.ts
import math
import random as _random
import pk
import pxtype as PX
from handmade import (PAL, label, stamp, rule, vrule, frame, perforation, woodcut, screenprint, botanical, upc, nutri,
                      price, twine, unit)
from snackkit import SC, crimp_overlay, jet, mobius, maple_leaf, src_img, sub_img

PIECES = {}
DIMS = {
    'gumberoo': {'w': 230, 'h': 330, 'seal': 14, 'fin': 12, 'puff': 26},
    'sasquatch': {'l': 150, 'h': 55, 't': 12, 'band': 136},
    'hodag': {'w': 24, 't': 13, 'l': 230, 'crimp': 16},
    'squonk': {'w': 62, 'h': 95, 'd': 24},
    'brumes': {'r': 33.2, 'h': 122, 'y0': 10, 'y1': 102},
    'sas_tray': {'w': 196, 'd': 160, 'h': 50, 'hh': 132},
    'hodag_tray': {'w': 136, 'd': 76, 'h': 92, 'hh': 120},
    'squonk_tray': {'w': 142, 'd': 108, 'h': 40, 'hh': 70},
    'brumes_case': {'w': 206, 'd': 274, 'h': 74},
    'gum_rack': {'w': 300, 'h': 110},
}


def piece(key, w, h, bg='#ffffff', sub='paper', k=1.0):
    def deco(fn):
        PIECES[key] = {'w': w, 'h': h, 'bg': bg, 'sub': sub, 'k': k, 'fn': fn}
        return fn
    return deco


K = PAL
INK = PAL['ink']
MAKERS = {
    'gum': ('Croustilles du Brûlé Ltée', '14, chemin du Brûlé', 'Grosnez (Ontario) P0L 1X0'),
    'sas': ('Chocolaterie Grosnez', '3, rue Principale', 'Grosnez (Ontario) P0L 1X0'),
    'hod': ('Fumoir Gagnon & Fils', 'R.R. 2, Lac-Kettle', '(Ontario) P0L 1X0'),
    'sqk': ('Confiserie Boréale Inc.', '88, route 11 Nord', 'Kettle Lake (Ontario) P0L 1X0'),
    'brm': ('Breuvages du Lac-des-Brumes', '2, quai des Brumes', 'Grosnez (Ontario) P0L 1X0'),
}


def maker(c, x, y, key, color=INK, made=True, w=90):
    """the maker's name and address in pixel type (and Product of Canada), wrapped to w mm; returns y below (mm)"""
    g = PX.tex_mm(c)
    n, a1, a2 = MAKERS[key]
    y = PX.para(c, x, y, w, n, 'je10', 1, color, lh=13) + 3 * g
    for ln in (a1, a2) + (('Produit du Canada · Product of Canada',) if made else ()):
        y = PX.para(c, x, y, w, ln, 'micro', 1, color, lh=8) + 3 * g
    return y


def lines(c, x, y, rows, color=INK, anchor='l', gap=4):
    """stacked single lines: rows [(text, face, q), ...] from the cap top at y; returns y below (mm)"""
    g = PX.tex_mm(c)
    for t, f, q in rows:
        PX.put(c, x, y, t, f, q, color, anchor + 't')
        y += (PX.FACES[f][2] * q + gap) * g
    return y


def para(c, x, y, w, text, face='micro', color=INK, q=1):
    return PX.para(c, x, y, w, text, face, q, color) + PX.FACES[face][2] * 0.9 * PX.tex_mm(c)


# ================================================================================================== GUMBEROO chips
GW, GH = 230, 330
GUM_BOX = (0.04, 0.22, 0.52, 0.8)  # the gumberoo in its hollow trunk (fractions of the plate)
GUM_NUTRI = [('Lipides / Fat', '10 g', '13 %'), (' saturés / Saturated', '1 g', '5 %'), (' + trans', '0 g', ''),
             ('Glucides / Carbohydrate', '15 g', ''), (' Fibres / Fibre', '1 g', '4 %'), (' Sucres / Sugars', '1 g', '1 %'),
             ('Protéines / Protein', '2 g', ''), ('Cholestérol / Cholesterol', '0 mg', ''), ('Sodium', '220 mg', '10 %'),
             ('Potassium', '350 mg', '7 %'), ('Calcium', '10 mg', '1 %'), ('Fer / Iron', '0,4 mg', '2 %')]


def gum_seal(c, x0, w=GW):
    for y in (0, GH - 14):
        c.rect(x0, y, w, 14, fill=K['kraft_d'])
        rule(c, x0, y + (11 if y == 0 else 2), w, K['red'], 2)
        crimp_overlay(c, x0, y, w, 14, pitch=1.3, amt=0.12)


@piece('gum_bag', 2 * GW, GH, bg=PAL['kraft'], sub='kraft', k=1.0)
def gum_bag(c: SC):
    g = PX.tex_mm(c)
    # ---------------------------------------------------------------- front: one glued label on a kraft bag
    x0 = 0
    PX.put(c, x0 + GW / 2, 21, 'Croustilles du Brûlé · Grosnez, Ont.', 'bast9', 1, INK, 'mt', maxw=GW - 24)
    label(c, x0 + 22, 33, 186, 218, seed=11)
    frame(c, x0 + 27, 38, 176, 208, K['red'], t=1, double=2)
    PX.put(c, x0 + GW / 2, 47, 'Gumberoo', 'jq24', 2, INK, 'mt', under=(1, 1, K['red']), maxw=168)
    woodcut(c, 'snk_gumberoo', x0 + 37, 80, 156, 114, ink=INK, lo=0.3, hi=0.8)
    frame(c, x0 + 35.5, 78.5, 159, 117, INK)
    PX.put(c, x0 + GW / 2, 203, 'Croustilles tout garni', 'je15', 1, K['red'], 'mt', maxw=168)
    PX.put(c, x0 + GW / 2, 213, 'All-dressed kettle chips', 'je15', 1, K['red'], 'mt', maxw=168)
    PX.put(c, x0 + GW / 2, 228, '200 g', 'je25', 1, INK, 'mt')
    stamp(c, x0 + 26, 268, [('LOT 0731', 'je10', 1)], K['red'], seed=4, amt=0.9)
    price(c, x0 + 204, 266, '$4.00', anchor='rt')
    # ---------------------------------------------------------------- back: printed straight on the kraft, one ink
    x0 = GW
    fx = x0 + GW / 2 - 6
    lx, lw = x0 + 10, 96
    rx, rw = x0 + 126, 96
    perforation(c, x0 + 8, x0 + GW - 8, 20, INK)
    PX.put(c, lx, 24, 'Ouvrir ici · Open here', 'micro', 1, INK, 'lt')
    y = 33
    PX.put(c, lx, y, 'Gumberoo', 'jq12', 2, INK, 'lt')
    y += 36 * g
    y = para(c, lx, y, lw, "Le gumberoo vit dans les troncs creux du Brûlé. Il mange tout ce qu'il trouve, même les balles.", 'je10')
    y = para(c, lx, y + 1, lw, 'The gumberoo lives in the hollow trunks of the Burn. It eats whatever it finds, even bullets.', 'je10')
    y += 3
    rule(c, lx, y, lw, INK)
    y += 3
    y = para(c, lx, y, lw, "INGRÉDIENTS : pommes de terre, huile de canola, assaisonnement (sel, sucre, poudre d'oignon, poudre de "
             "tomate, vinaigre, épices, paprika).")
    y = para(c, lx, y + 0.5, lw, 'INGREDIENTS: potatoes, canola oil, seasoning (salt, sugar, onion powder, tomato powder, '
             'vinegar, spices, paprika).')
    y = para(c, lx, y + 0.5, lw, 'Peut contenir : lait. May contain: milk.')
    y += 2
    woodcut(c, 'snk_gumberoo', lx, y, lw, GH - 22 - y, box=(0.5, 0.12, 1.0, 0.95), ink=INK, lo=0.3, hi=0.8)
    # right column: the nutrition on a small glued label, the code, the maker
    nh = nutri(c, rx, 32, rw, 'par 28 g / per 28 g (15)', 160, GUM_NUTRI, INK, dry=True)
    label(c, rx - 3, 30, rw + 6, nh + 4, seed=12)
    nutri(c, rx, 32, rw, 'par 28 g / per 28 g (15)', 160, GUM_NUTRI, INK)
    y = 32 + nh + 12
    y = maker(c, rx, y, 'gum', w=rw)
    y += 6
    mobius(c, rx + 6, y + 6, 5, INK)
    PX.put(c, rx + 15, y + 3, 'Sac de papier', 'micro', 1, INK, 'lt')
    PX.put(c, rx + 15, y + 7, 'Paper bag', 'micro', 1, INK, 'lt')
    stamp(c, rx + 70, y + 1, [('TOUT', 'je10', 1), ('GARNI', 'je10', 1)], K['red'], seed=9, amt=0.8)
    y = GH - 50
    label(c, rx - 3, y - 2, 52, 22, seed=13)
    upc(c, rx, y, '06742913052', h=17)
    jet(c, rx + 54, y + 1, 'MA/BB 2027 JA 14', 2.6, seed=7)
    jet(c, rx + 54, y + 5, 'L4213 14:22', 2.6, seed=8)
    # the fin seal
    c.rect(fx, 14, 12, GH - 28, fill=K['kraft_d'])
    crimp_overlay(c, fx, 14, 12, GH - 28, pitch=1.3, amt=0.1, vertical=False)
    for x in (0, GW):
        gum_seal(c, x)
    c.finish(grain=0.6, mottle=0.35, fibre=True)
    c.crinkle(amt=0.5, scale=9, lines=10)
    c.wear_edges(amt=0.5, width=2.0)
    c.wear_line([(GW, 0), (GW, GH)], width=1.6, amt=0.5)


# ================================================================================================== SASQUATCH bar
SB = 136  # band length (the bar is 150: 7 mm of foil shows at each end)
SAS_NUTRI = [('Lipides / Fat', '22 g', '29 %'), (' saturés / Sat.', '13 g', '68 %'), ('Glucides / Carb.', '49 g', ''),
             (' Sucres / Sugars', '43 g', '43 %'), ('Protéines / Protein', '5 g', ''), ('Sodium', '60 mg', '3 %'),
             ('Fer / Iron', '1 mg', '6 %')]


@piece('sas_band', SB, 134, bg=PAL['oat'], sub='paper', k=1.6)
def sas_band(c: SC):
    g = PX.tex_mm(c)
    moss, md = K['moss'], K['moss_d']
    # ---- front 0..55
    frame(c, 2, 2, SB - 4, 51, moss, t=1, double=2)
    woodcut(c, 'snk_wildman', 6, 6.5, 42, 42, ink=md, lo=0.25, hi=0.78, mask='circle')
    cx = 50 + (SB - 54) / 2
    PX.put(c, cx, 8, 'Chocolaterie Grosnez', 'bast9', 1, INK, 'mt', maxw=80)
    PX.put(c, cx, 14.5, 'Sasquatch', 'jq24', 2, INK, 'mt', under=(1, 1, moss), maxw=80)
    PX.put(c, cx, 33, "Chocolat au lait à l'érable", 'je10', 1, md, 'mt', maxw=80)
    PX.put(c, cx, 37.5, 'Maple milk chocolate', 'je10', 1, md, 'mt', maxw=80)
    PX.put(c, cx, 44, '85 g', 'je15', 1, INK, 'mt')
    # ---- top edge 55..67
    y = 55
    rule(c, 0, y + 1.2, SB, moss)
    rule(c, 0, y + 10.5, SB, moss)
    PX.put(c, SB / 2, y + 6, 'Sasquatch · Chocolaterie Grosnez · depuis 1948', 'bast9', 1, md, 'mm', maxw=SB - 8)
    # ---- back 67..122
    y = 67
    frame(c, 2, y + 2, SB - 4, 51, moss)
    lx, lw = 5, 62
    yy = para(c, lx, y + 5, lw, "INGRÉDIENTS : chocolat au lait (sucre, beurre de cacao, lait, liqueur de cacao, lécithine de "
              "soya, vanille), sirop d'érable.")
    yy = para(c, lx, yy + 0.4, lw, 'INGREDIENTS: milk chocolate (sugar, cocoa butter, milk, cocoa liquor, soy lecithin, '
              'vanilla), maple syrup.')
    yy = para(c, lx, yy + 0.4, lw, 'Contient : lait, soya. Contains: milk, soy.')
    upc(c, lx, y + 38, '06742911085', h=12)
    maker(c, lx + 30, y + 39, 'sas', made=False, w=34)
    nutri(c, 70, y + 4.5, 62, 'par 85 g / per 85 g', 420, SAS_NUTRI, INK)
    # ---- bottom edge 122..134
    y = 122
    rule(c, 0, y + 1.2, SB, moss)
    PX.put(c, 6, y + 6, 'Produit du Canada · Product of Canada', 'micro', 1, md, 'lm')
    jet(c, SB - 6, y + 4.2, 'MA/BB 2027 MR 02', 2.2, anchor='rt', seed=11)
    c.finish(grain=0.6, mottle=0.35, fade=0.1)
    c.wear_edges(amt=0.45, width=1.6)
    for yy in (55, 67, 122):
        c.wear_line([(0, yy), (SB, yy)], width=0.8, amt=0.45)


@piece('sas_foil', 50, 50, bg=PAL['alu'], sub='foil', k=1.0)
def sas_foil(c: SC):
    """the plain foil inner wrap (dull aluminium, creased)"""
    c.crinkle(amt=1.0, scale=3.5, lines=26)
    c.scratches(n=30, amt=0.5, length=6)
    c.finish(grain=0.3, mottle=0.0, fibre=False)


# ================================================================================================== HODAG stick
HL, HW, HT, HF = 230, 24, 13, 8
H_ROWS = {'front': 0, 'side1': HW, 'back': HW + HT, 'side2': 2 * HW + HT, 'fin': 2 * HW + 2 * HT}
HOD_BOX = (0.3, 0.3, 0.95, 0.9)


@piece('hodag_stick', HL, 2 * HW + 2 * HT + HF, bg='#b0916b', sub='wax', k=1.4)
def hodag_stick(c: SC):
    g = PX.tex_mm(c)
    rust = K['rust']
    x0, x1 = 18, HL - 18
    # ---- front
    y = H_ROWS['front']
    label(c, x0, y + 1.2, 44, 21.6, seed=21)
    woodcut(c, 'snk_hodag', x0 + 1.5, y + 2.6, 41, 18.8, box=HOD_BOX, ink=INK, lo=0.3, hi=0.8)
    frame(c, x0 + 1, y + 2.1, 42, 19.8, INK)
    PX.put(c, x0 + 50, y + 4.6, 'Hodag', 'jq24', 2, INK, 'lt', under=(1, 1, rust))
    PX.put(c, x0 + 108, y + 4.8, 'Bâton de pepperoni fumé', 'je10', 1, INK, 'lt')
    PX.put(c, x0 + 108, y + 9.6, 'Smoked pepperoni stick', 'je10', 1, INK, 'lt')
    PX.put(c, x0 + 108, y + 16.4, 'Fumoir Gagnon & Fils', 'bast9', 1, '#6b3626', 'lt')  # a darker rust: the blackletter reads on the waxed kraft
    PX.put(c, x1 - 2, y + 7.5, '50 g', 'je25', 1, INK, 'rt')
    # ---- side 1: one rust band
    y = H_ROWS['side1']
    c.rect(0, y, HL, HT, fill=rust)
    PX.put(c, HL / 2, y + HT / 2, "Fumé à l'érable · Maple smoked", 'je10', 1, K['oat'], 'mm')
    # ---- back
    y = H_ROWS['back']
    yy = para(c, x0 + 2, y + 2.4, 78, 'INGRÉDIENTS : porc, boeuf, sel, épices, sirop d\'érable, ail, nitrite de sodium, fumée.')
    para(c, x0 + 2, yy + 0.3, 78, 'INGREDIENTS: pork, beef, salt, spices, maple syrup, garlic, sodium nitrite, smoke.')
    para(c, x0 + 84, y + 2.4, 66, 'Valeur nutritive / Nutrition Facts, par bâton / per stick (50 g): Calories 230, '
         'Lipides / Fat 19 g (26 %), Sodium 880 mg (38 %), Glucides / Carb. 2 g, Protéines / Protein 12 g.')
    upc(c, x1 - 1, y + 2.4, '06742917050', h=19, anchor='r')
    # ---- side 2: the inspection legend, the code
    y = H_ROWS['side2']
    c.ellipse(x0 + 14, y + HT / 2, 11, 5.2, outline=INK, width=2 * g)
    PX.put(c, x0 + 14, y + HT / 2 - 1.4, 'CANADA', 'micro', 1, INK, 'mm')
    PX.put(c, x0 + 14, y + HT / 2 + 1.6, '1288', 'micro', 1, INK, 'mm')
    PX.put(c, x0 + 32, y + 4.2, 'Réfrigérer après ouverture.', 'micro', 1, INK, 'lm')
    PX.put(c, x0 + 32, y + 8.6, 'Refrigerate after opening.', 'micro', 1, INK, 'lm')
    maker_line = 'Fumoir Gagnon & Fils · R.R. 2, Lac-Kettle (Ontario) · Produit du Canada'
    PX.put(c, x0 + 100, y + 4.2, maker_line, 'micro', 1, INK, 'lm', maxw=x1 - x0 - 100)
    jet(c, x0 + 100, y + 7.2, 'BB 27 FE 09  L1957', 2.2, seed=13)
    # ---- the fin, the crimped ends
    y = H_ROWS['fin']
    c.rect(0, y, HL, HF, fill='#9d7f5c')
    crimp_overlay(c, 0, y, HL, HF, pitch=1.1, amt=0.1, vertical=False)
    for x in (0, HL - 16):
        c.rect(x, 0, 16, c.H / c.s, fill='#a2835f')
        crimp_overlay(c, x, 0, 16, c.H / c.s, pitch=1.1, amt=0.14)
    # the print runs from the stick's top down (snacks.ts maps x = 0 to the bottom): the icon poser lays a long thing
    # with its wider end top right and its front up, so this way the name reads left to right in the hotbar too
    for k in ('front', 'side1', 'back', 'side2'):
        flip_band(c, H_ROWS[k], HT if k.startswith('side') else HW)
    c.finish(grain=0.5, mottle=0.3, fibre=True)
    c.crinkle(amt=0.45, scale=5, lines=8)
    c.wear_edges(amt=0.4, width=1.4)


def flip_band(c, y, h):
    """turn a full-width band of the piece (y .. y + h mm) half round, in every channel, keeping the texel grid (a
    half-texel nudge when the band's edges are off it)"""
    Y0, Y1 = int(round(c.p(y))), int(round(c.p(y + h)))
    ox, oy = -(c.W % 4), -((Y0 + Y1) % 4)
    for im in (c.col, c.rough, c.metal, c.height):
        band = im.crop((0, Y0, c.W, Y1)).rotate(180)
        im.paste(band, (ox, Y0 + oy))


# ================================================================================================== SQUONK tears
QW, QD, QH = 62, 24, 95
SQ_BOX = (0.27, 0.42, 0.66, 0.86)
SQK_NUTRI = [('Lipides / Fat', '0 g', '0 %'), ('Glucides / Carb.', '11 g', ''), (' Sucres / Sugars', '9 g', '9 %'),
             ('Protéines / Protein', '0 g', ''), ('Sodium', '5 mg', '0 %')]


@piece('squonk_box', 2 * QW + 2 * QD, QD + QH + QD, bg=PAL['oat'], sub='board', k=1.6)
def squonk_box(c: SC):
    g = PX.tex_mm(c)
    sl, red = K['slate'], K['mauve']
    y0 = QD
    # ---- front
    frame(c, 2, y0 + 2, QW - 4, QH - 4, sl, t=1, double=2)
    PX.put(c, QW / 2, y0 + 6, 'Confiserie Boréale', 'bast9', 1, INK, 'mt', maxw=QW - 10)
    PX.put(c, QW / 2, y0 + 11.5, 'Larmes de', 'jq12', 1, sl, 'mt')
    PX.put(c, QW / 2, y0 + 16.5, 'Squonk', 'jq24', 2, INK, 'mt', under=(1, 1, red), maxw=QW - 8)
    woodcut(c, 'snk_squonk', 7, y0 + 35, QW - 14, 36, box=SQ_BOX, ink=sl, lo=0.3, hi=0.8)
    frame(c, 6.5, y0 + 34.5, QW - 13, 37, sl)
    PX.put(c, QW / 2, y0 + 74, 'Squonk Tears', 'je15', 1, INK, 'mt')
    PX.put(c, QW / 2, y0 + 79.6, 'Bonbons durs au bleuet', 'je10', 1, sl, 'mt', maxw=QW - 8)
    PX.put(c, QW / 2, y0 + 83.4, 'Wild blueberry hard candy', 'je10', 1, sl, 'mt', maxw=QW - 8)
    PX.put(c, QW / 2, y0 + 87.4, '45 g', 'je10', 1, INK, 'mt')
    # ---- right side: a tipped-in blueberry plate, the name upward
    x = QW
    frame(c, x + 2, y0 + 2, QD - 4, QH - 4, sl)
    botanical(c, 'snk_blossom', x + 3, y0 + 4, QD - 6, 60)
    PX.put(c, x + QD / 2, y0 + 77, 'Bleuets sauvages', 'bast9', 1, sl, 'mm', rot=90)
    # ---- back: a line about the squonk, the ingredients, the nutrition, the code
    x = QW + QD
    frame(c, x + 2, y0 + 2, QW - 4, QH - 4, sl)
    yy = para(c, x + 5, y0 + 5.5, QW - 10, "Le squonk est si laid qu'il pleure sans arrêt. Ses larmes goûtent le bleuet.", 'je10', sl)
    yy = para(c, x + 5, yy + 0.6, QW - 10, 'The squonk is so ugly it never stops crying. Its tears taste of blueberries.', 'je10', sl)
    yy = para(c, x + 5, yy + 1.2, QW - 10, 'INGRÉDIENTS : sucre, sirop de glucose, jus de bleuet, acide malique, '
              'arôme naturel.')
    yy = para(c, x + 5, yy + 0.3, QW - 10, 'INGREDIENTS: sugar, glucose syrup, blueberry juice, malic acid, natural flavour.')
    nh = nutri(c, x + 5, yy + 1.0, QW - 10, 'par 4 / per 4 (15 g)', 60, SQK_NUTRI, INK)
    upc(c, x + 5, y0 + QH - 17, '06742914045', h=12)
    # ---- left side: the maker, the caution
    x = 2 * QW + QD
    n, a1, a2 = MAKERS['sqk']
    yy = para(c, x + 2.5, y0 + 6, QD - 5, n, 'je10', INK)
    yy = para(c, x + 2.5, yy + 0.5, QD - 5, f'{a1}, {a2}. Produit du Canada · Product of Canada.')
    yy = para(c, x + 2.5, yy + 3, QD - 5, "Attention : risque d'étouffement. Ne convient pas aux enfants de moins de 3 ans.")
    para(c, x + 2.5, yy + 0.5, QD - 5, 'Caution: choking hazard. Not for children under 3.')
    mobius(c, x + QD / 2, y0 + QH - 14, 4.2, sl)
    PX.put(c, x + QD / 2, y0 + QH - 7.5, 'Carton', 'micro', 1, sl, 'mt')
    # ---- top flap (above the front): the opening tab, the price
    perforation(c, 6, QW - 6, 15, sl)
    PX.put(c, QW / 2, 6.2, 'Ouvrir ici · Open here', 'je10', 1, sl, 'mt', maxw=QW - 8)
    price(c, QW - 4, 22.5, '$2.00', anchor='rb')
    # ---- bottom flap (below the front): the code, the origin
    y = QD + QH
    jet(c, QW / 2, y + 4, 'MA/BB 2028 JN 30', 2.4, anchor='mt', seed=17)
    jet(c, QW / 2, y + 8, 'L0417 09:52', 2.4, anchor='mt', seed=18)
    PX.put(c, QW / 2, y + 15, 'Fabriqué au Canada · Made in Canada', 'micro', 1, sl, 'mt', maxw=QW - 6)
    c.finish(grain=0.5, mottle=0.3, fade=0.08)
    c.wear_edges(amt=0.4, width=1.4)
    for xx in (QW, QW + QD, 2 * QW + QD):
        c.wear_line([(xx, QD), (xx, QD + QH)], width=0.8, amt=0.4)
    for yy in (QD, QD + QH):
        c.wear_line([(0, yy), (2 * QW + 2 * QD, yy)], width=0.8, amt=0.4)


# ================================================================================================== BRUMES soda
BR_W, BR_H = 208.6, 92
BRM_NUTRI = [('Lipides / Fat', '0 g', '0 %'), ('Glucides / Carb.', '46 g', ''), (' Sucres / Sugars', '45 g', '45 %'),
             ('Protéines / Protein', '0 g', ''), ('Sodium', '45 mg', '2 %')]


@piece('brumes_body', BR_W, BR_H, bg=PAL['alu'], sub='tin_lacq', k=1.4)
def brumes_body(c: SC):
    g = PX.tex_mm(c)
    sl, sll, oc = K['slate'], K['slate_l'], K['ochre']
    F = BR_W / 2
    # the glued paper label all the way round (its overlap at the back, x = 0 / W)
    label(c, -3, 9, BR_W + 6, 74, seed=31, lift=0.3)
    c.rect(BR_W - 5, 9.2, 5, 73.6, fill=PAL['oat_d'], ink='matte')
    vrule(c, BR_W - 5, 9.4, 73.2, PAL['kraft_d'])
    # ---- front
    frame(c, F - 50, 12, 100, 68, sl, t=1, double=2)
    PX.put(c, F, 15.5, 'Breuvages du Lac-des-Brumes', 'bast9', 1, INK, 'mt', maxw=94)
    # the separation: sky and far water in the light slate, the dune grass in ochre, the near sea in slate, the serpent
    # and the deepest shadows in ink; sand and clouds are the paper
    sky = lambda r, g, b, l: (b > r + 0.02) & (l < 0.9)
    grass = lambda r, g, b, l: (r > b + 0.1) & (l < 0.72)
    sea = lambda r, g, b, l: (b > r + 0.06) & (l < 0.62)
    dark = lambda r, g, b, l: l < 0.24
    screenprint(c, 'snk_vedder', F - 45, 21, 90, 30, [(sll, sky), (oc, grass), (sl, sea), (INK, dark)], focus=(0.6, 0.5), seed=9)
    frame(c, F - 45.5, 20.5, 91, 31, INK)
    PX.put(c, F, 54.5, 'Brumes', 'jq24', 2, INK, 'mt', under=(1, 1, oc), maxw=94)
    PX.put(c, F, 70, "Crème soda à l'érable · Maple cream soda", 'je10', 1, sl, 'mt', maxw=94)
    PX.put(c, F, 74.5, '355 mL', 'je10', 1, INK, 'mt')
    # ---- back, right of the front: the nutrition
    nutri(c, F + 56, 14, 44, 'par canette / per can', 180, BRM_NUTRI, INK)
    yy = para(c, F + 56, 58, 44, "INGRÉDIENTS : eau gazéifiée, sucre, sirop d'érable, arôme naturel, acide citrique.")
    para(c, F + 56, yy + 0.4, 44, "INGREDIENTS: carbonated water, sugar, maple syrup, natural flavour, citric acid.")
    # ---- back, left of the front: the maker, the code, the deposit
    yy = maker(c, 5, 14, 'brm', w=44)
    yy = para(c, 5, yy + 2, 44, "Les soirs de brume, on voit des bosses noires sur le lac. Nessie, qu'ils disent.", 'je10', sl)
    upc(c, 5, 60, '06742918355', h=13)
    stamp(c, 48, 62, [('CONSIGNÉE', 'micro', 1), ('QUÉBEC 10¢', 'micro', 1)], INK, anchor='rt', seed=6, amt=0.4, double=0)
    # the bare can above and below the label: the deposit in a line, nothing else
    PX.put(c, F, 4.5, 'CONSIGNÉE QUÉBEC 10¢ · RECYCLEZ', 'micro', 1, '#6d6c68', 'mm', ink='ink')
    c.finish(grain=0.4, mottle=0.25, fibre=False)
    c.scratches(n=14, amt=0.35, length=5)
    c.wear_edges(amt=0.3, edges='tb', width=1.2)


@piece('brumes_lid', 66, 132, bg=PAL['alu'], sub='tin', k=1.4)
def brumes_lid(c: SC):
    """the can's ends in plan, 66 mm across: the lid (top square) and the domed bottom (lower square). Plain aluminium:
    hairlines from the spinning, the rings, the stay-on tab; no gradients"""
    g = PX.tex_mm(c)
    for oy in (0, 66):
        cx, cy = 33, oy + 33
        rng = _random.Random(oy + 3)
        for k in range(160):
            r = rng.uniform(2, 33)
            c.ellipse(cx, cy, r, r, outline=rng.choice(['#b1b0aa', '#c6c5bf']), width=0.08, ink='silver')
    cx, cy = 33, 33
    for r, col, w, e in [(27.0, '#d2d1cb', 0.9, 0.6), (26.0, '#8d8c86', 0.5, -0.5), (25.2, '#a3a29c', 0.4, -0.3),
                         (22.5, '#b6b5af', 0.35, 0.25), (19.5, '#b6b5af', 0.3, 0.2)]:
        c.ellipse(cx, cy, r, r, outline=col, width=w, ink='silver', emboss=e)
    pts = [(cx + 6.5 * math.cos(a), cy + 10 + 5.2 * math.sin(a)) for a in [i / 30 * 2 * math.pi for i in range(31)]]
    c.line(pts, '#8a8983', 0.35, ink='silver', emboss=-0.4)
    tab = [(cx - 4.2, cy - 12.5), (cx + 4.2, cy - 12.5), (cx + 5.0, cy - 8), (cx + 4.6, cy + 6.5), (cx + 3.2, cy + 8.5),
           (cx - 3.2, cy + 8.5), (cx - 4.6, cy + 6.5), (cx - 5.0, cy - 8)]
    c.poly([(x + 0.4, y + 0.6) for x, y in tab], fill='#7c7b75', ink='silver')
    c.poly(tab, fill='#cfcec8', ink='silver', emboss=0.6)
    c.ellipse(cx, cy - 7.8, 3.3, 3.0, fill='#6c6b66', ink='silver', emboss=-0.8)
    c.ellipse(cx, cy - 7.8, 2.6, 2.3, fill='#3a3936', ink='silver')
    c.ellipse(cx, cy + 0.8, 1.6, 1.6, fill='#aeada7', ink='silver', emboss=0.9)
    PX.put(c, cx, cy - 16.5, 'RECYCLEZ · RECYCLE', 'micro', 1, '#7c7b75', 'mm', ink='silver')
    PX.put(c, cx, cy + 18, 'CONSIGNÉE QUÉBEC 10¢', 'micro', 1, '#7c7b75', 'mm', ink='silver')
    price(c, cx - 14.2, cy - 0.5, '$2.00', anchor='mm')
    # the bottom: the dome, its stand ring, the code
    cy = 66 + 33
    for r, col, w, e in [(26.0, '#d0cfc9', 1.2, 0.7), (24.5, '#94938d', 0.5, -0.4), (21.5, '#a9a8a2', 0.4, -0.2)]:
        c.ellipse(cx, cy, r, r, outline=col, width=w, ink='silver', emboss=e)
    PX.put(c, cx, cy - 15, 'ALUMINIUM · CANADA', 'micro', 1, '#7c7b75', 'mm', ink='silver')
    jet(c, cx, cy - 4, 'BB/MA 2027 AL 03', 2.4, anchor='mt', color='#24231f', seed=21)
    jet(c, cx, cy + 0.2, 'L2 0731 14:07', 2.4, anchor='mt', color='#24231f', seed=22)
    c.finish(grain=0.1, mottle=0.1, fibre=False)
    c.scratches(n=18, amt=0.4, length=5)


# ================================================================================================== the store displays
def price_stamp(c, x, y, fr, en, color=None, anchor='mt', q=1, seed=5):
    return stamp(c, x, y, [(fr, 'je15', q), (en, 'je10', q)], color or PAL['red'], anchor=anchor, seed=seed, amt=0.7)


@piece('gum_rack', 300, 110, bg=PAL['kraft'], sub='board', k=0.6)
def gum_rack(c: SC):
    W, H = 300, 110
    # the top strip doubles as the sign's back (snacks.ts)
    PX.put(c, W / 2, 6, 'Croustilles du Brûlé · Grosnez, Ont.', 'bast9', 1, INK, 'mm', maxw=W - 20)
    label(c, 8, 14, 284, 90, seed=41)
    frame(c, 12, 18, 276, 82, PAL['red'], t=1, double=2)
    for x in (18, 222):
        woodcut(c, 'snk_gumberoo', x, 24, 60, 70, box=GUM_BOX, ink=INK, lo=0.3, hi=0.8)
        frame(c, x - 1, 23, 62, 72, INK)
    PX.put(c, W / 2, 24, 'Gumberoo', 'jq24', 1, INK, 'mt', under=(1, 1, PAL['red']), maxw=140)
    PX.put(c, W / 2, 46, 'Tout garni', 'je15', 1, PAL['red'], 'mt', maxw=130)
    PX.put(c, W / 2, 56.5, 'All dressed', 'je15', 1, PAL['red'], 'mt', maxw=130)
    price_stamp(c, W / 2, 70, '4 $', 'chacun · each', anchor='mt')
    c.finish(grain=0.5, mottle=0.3)
    c.wear_edges(amt=0.5, width=2.0)


@piece('sas_tray', 196, 232, bg=PAL['oat'], sub='board', k=0.6)
def sas_tray(c: SC):
    W = 196
    moss, md = PAL['moss'], PAL['moss_d']
    # header card
    frame(c, 4, 4, W - 8, 124, moss, t=1, double=2)
    woodcut(c, 'snk_wildman', W / 2 - 34, 12, 68, 68, ink=md, lo=0.25, hi=0.78, mask='circle')
    PX.put(c, W / 2, 86, 'Sasquatch', 'jq24', 1, INK, 'mt', under=(1, 1, moss), maxw=W - 20)
    PX.put(c, W / 2, 108, "Chocolat au lait à l'érable", 'je10', 1, md, 'mt', maxw=W - 20)
    PX.put(c, W / 2, 117, 'Maple milk chocolate', 'je10', 1, md, 'mt', maxw=W - 20)
    # front wall
    y = 132
    rule(c, 0, y + 2, W, moss, 2)
    PX.put(c, 74, y + 10, 'Sasquatch', 'jq24', 1, INK, 'mt', maxw=140)
    PX.put(c, 74, y + 36, 'Chocolaterie Grosnez', 'bast9', 1, md, 'mt', maxw=140)
    price_stamp(c, 168, y + 25, '2 $', 'chacune', anchor='mm', seed=6)
    # side wall
    y = 182
    rule(c, 0, y + 2, 160, moss, 2)
    PX.put(c, 80, y + 14, 'Chocolaterie Grosnez', 'bast9', 1, INK, 'mt', maxw=150)
    PX.put(c, 80, y + 30, 'depuis 1948 · since 1948', 'je10', 1, md, 'mt', maxw=150)
    c.finish(grain=0.5, mottle=0.3, fade=0.06)
    c.wear_edges(amt=0.5, width=2.0)


@piece('hodag_tray', 136, 304, bg=PAL['kraft'], sub='board', k=0.6)
def hodag_tray(c: SC):
    W = 136
    rust = PAL['rust']
    # header: a glued label on kraft board
    label(c, 6, 6, W - 12, 108, seed=51)
    frame(c, 10, 10, W - 20, 100, rust, t=1, double=2)
    woodcut(c, 'snk_hodag', 16, 16, W - 32, 50, box=HOD_BOX, ink=INK, lo=0.3, hi=0.8)
    frame(c, 15, 15, W - 30, 52, INK)
    PX.put(c, W / 2, 72, 'Hodag', 'jq24', 1, INK, 'mt', under=(1, 1, rust))
    PX.put(c, W / 2, 92, 'Pepperoni fumé', 'je10', 1, rust, 'mt', maxw=W - 28)
    PX.put(c, W / 2, 100, 'Smoked pepperoni', 'je10', 1, rust, 'mt', maxw=W - 28)
    # front wall: printed on the kraft
    y = 120
    PX.put(c, W / 2, y + 10, 'Hodag', 'je25', 1, INK, 'mt')
    PX.put(c, W / 2, y + 32, 'Fumoir Gagnon & Fils', 'bast9', 1, '#6b3626', 'mt', maxw=W - 16)
    price_stamp(c, W / 2, y + 50, '2 $', 'chacun · each', anchor='mt', seed=7)
    # side wall (and the plain inner board beside it)
    y = 212
    PX.put(c, 38, y + 46, 'Hodag', 'je25', 1, INK, 'mm', rot=90)
    c.rect(76, y, W - 76, 92, fill=PAL['kraft_l'])
    c.finish(grain=0.55, mottle=0.3)
    c.wear_edges(amt=0.5, width=2.0)


@piece('squonk_tray', 142, 150, bg=PAL['oat'], sub='board', k=0.6)
def squonk_tray(c: SC):
    W = 142
    sl = PAL['slate']
    # header
    frame(c, 3, 3, W - 6, 64, sl, t=1, double=2)
    woodcut(c, 'snk_squonk', 8, 8, 54, 54, box=SQ_BOX, ink=sl, lo=0.3, hi=0.8)
    frame(c, 7, 7, 56, 56, sl)
    PX.put(c, 101, 13, 'Larmes de', 'jq12', 1, sl, 'mt')
    PX.put(c, 101, 24, 'Squonk', 'jq24', 1, INK, 'mt', under=(1, 1, PAL['mauve']), maxw=70)
    PX.put(c, 101, 49, 'Squonk Tears', 'je10', 1, sl, 'mt', maxw=70)
    # front wall
    y = 70
    rule(c, 0, y + 2, W, sl, 2)
    PX.put(c, 50, y + 10, 'Bonbons au bleuet', 'je10', 1, sl, 'mt', maxw=90)
    PX.put(c, 50, y + 20, 'Blueberry candy', 'je10', 1, sl, 'mt', maxw=90)
    price_stamp(c, 118, y + 20, '2 $', 'la boîte', anchor='mm', seed=8)
    # side wall + plain inner board
    y = 110
    rule(c, 0, y + 2, 108, sl, 2)
    PX.put(c, 54, y + 16, 'Confiserie Boréale', 'bast9', 1, INK, 'mm', maxw=100)
    PX.put(c, 54, y + 27, 'Kettle Lake, Ont.', 'je10', 1, sl, 'mm', maxw=100)
    c.rect(108, y, W - 108, 40, fill=PAL['cream'])
    c.finish(grain=0.5, mottle=0.3, fade=0.06)
    c.wear_edges(amt=0.4, width=1.6)


@piece('brumes_case', 274, 148, bg='#ad8a62', sub='kraft', k=0.6)
def brumes_case(c: SC):
    """a corrugated case of 24, cut down into a tray: one ink on kraft"""
    kr, sl = '#ad8a62', PAL['slate']
    for (y, w) in ((0, 206), (74, 274)):
        c.rect(0, y, w, 74, fill=kr)
        x = 0.0
        while x < w:   # the flutes showing through the liner
            c.rect(x, y, 1.2, 74, fill='#a48159', ink=None)
            x += 3.2
        frame(c, 3, y + 3, w - 6, 68, sl)
    # front: the brand, the count
    PX.put(c, 70, 12, 'Brumes', 'jq24', 1, sl, 'mt')
    PX.put(c, 70, 40, "Crème soda à l'érable", 'je10', 1, sl, 'mt', maxw=124)
    PX.put(c, 70, 49, 'Maple cream soda', 'je10', 1, sl, 'mt', maxw=124)
    PX.put(c, 70, 60, 'Breuvages du Lac-des-Brumes', 'bast9', 1, INK, 'mt', maxw=124)
    frame(c, 140, 10, 58, 54, sl)
    PX.put(c, 169, 16, '24', 'je25', 1, sl, 'mt')
    PX.put(c, 169, 38, 'x 355 mL', 'je15', 1, sl, 'mt', maxw=52)
    PX.put(c, 169, 53, 'canettes · cans', 'micro', 1, sl, 'mt', maxw=52)
    # side: this way up, keep cool, the code
    y = 74
    PX.put(c, 62, y + 16, 'Garder au frais', 'je10', 1, sl, 'mt', maxw=110)
    PX.put(c, 62, y + 26, 'Keep cool', 'je10', 1, sl, 'mt', maxw=110)
    PX.put(c, 62, y + 40, 'Ne pas empiler plus de 8', 'micro', 1, sl, 'mt', maxw=110)
    PX.put(c, 62, y + 47, 'Do not stack over 8', 'micro', 1, sl, 'mt', maxw=110)
    for xx in (140, 164):
        c.poly([(xx, y + 18), (xx + 8, y + 30), (xx + 3, y + 30), (xx + 3, y + 50), (xx - 3, y + 50), (xx - 3, y + 30), (xx - 8, y + 30)], fill=sl)
    PX.put(c, 152, y + 56, 'ce côté en haut', 'micro', 1, sl, 'mt', maxw=46)
    PX.put(c, 152, y + 62, 'this side up', 'micro', 1, sl, 'mt', maxw=46)
    label(c, 189, y + 9, 79, 56, paper=PAL['white'], seed=61)
    upc(c, 228.5, y + 13, '10067429183', h=26, anchor='m')
    PX.put(c, 228.5, y + 44, 'LOT 0731', 'micro', 1, INK, 'mt')
    jet(c, 228.5, y + 51, 'BB/MA 2027 AL 03', 3.0, anchor='mt', seed=31)
    c.finish(grain=0.6, mottle=0.4, fibre=True)
    c.wear_edges(amt=0.8, width=2.5)
    c.stain(60, 120, 14, amt=0.06)
