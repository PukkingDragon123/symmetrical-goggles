# r12-snacks: five snacks of the Kettle Lake country and their store displays, drawn on their real dielines for the
# snack atlas (make_snacks.py). Maximalist on purpose: the dépanneur end of the store, where every package shouts.
# Every brand is invented for the game's world (Grosnez, Kettle Lake, Lac des Brumes); every mascot is a real
# public-domain picture of the very critter the game is haunted by (Coert Du Bois's plates for William T. Cox's
# "Fearsome Creatures of the Lumberwoods", 1910; Schongauer's wild man; Vedder's sea serpent).
#
#   GUMBEROO  Tout garni / All Dressed ripple chips, 200 g pillow bag      Croustilles du Brûlé Ltée, Grosnez (Ont.)
#   SASQUATCH maple-caramel peanut bar, 85 g (paper band over gold foil)   Chocolaterie Grosnez
#   HODAG     smoked pepperoni stick, 50 g (flow wrap, crimped ends)       Fumoir Gagnon, Lac-Kettle (Ont.)
#   SQUONK    Larmes de Squonk / Squonk Tears sour blueberry drops, 45 g   Confiserie Boréale, Kettle Lake
#   BRUMES    maple cream soda, 355 mL can                                 Breuvages du Lac-des-Brumes, Grosnez
#
# Dielines (mm, x right, y down; the 3D forms in src/places/packaging/snacks.ts read the same numbers from DIMS):
#   gum_bag      [front 230][back 230] x 330: crimped seals 14 top and bottom, the back's fin seal at its centre
#   sas_band     [front 136 x 55][top edge 12][back 55][bottom edge 12] rows (the paper band, 136 long)
#   hodag_stick  230 (along the stick) x [front 24][side 13][back 24][side 13][fin 8] rows; crimps 16 at each end
#   squonk_box   [front 62][right 24][back 62][left 24] x [top 24][body 95][bottom 24]
#   brumes_body  208.6 round x 92 (y 10..102 of the can); brumes_lid 66 x 66
#   *_tray       [front w][right d][back w][left d] x h walls; *_header both faces side by side
import math
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import pk
from pk import mix, hexc
from snackkit import (SC, T, para, arc, fit_size, grad, radial, rays, halftone, stripes_diag, burst, scallop_badge,
                      ribbon, src_img, sub_img, lineart, cutout, place, plate, photo, crimp, crimp_overlay, maple_leaf,
                      recycle_bin, mobius, dashed, film_gloss, tfont, jet, scissors, paper_cut)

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


# ------------------------------------------------------------------------------------------------ shared text
MAKERS = {
    'gum': ('Croustilles du Brûlé Ltée', '14, chemin du Brûlé, Grosnez (Ontario)  P0L 1X0', '1-800-555-0162'),
    'sas': ('Chocolaterie Grosnez', '3, rue Principale, Grosnez (Ontario)  P0L 1X0', '1-800-555-0119'),
    'hod': ('Fumoir Gagnon & Fils', 'R.R. 2, Lac-Kettle (Ontario)  P0L 1X0', '1-800-555-0177'),
    'sqk': ('Confiserie Boréale Inc.', '88, route 11 Nord, Kettle Lake (Ontario)  P0L 1X0', '1-800-555-0130'),
    'brm': ('Breuvages du Lac-des-Brumes', '2, quai des Brumes, Grosnez (Ontario)  P0L 1X0', '1-800-555-0148'),
}


def maker_block(c, x, y, w, key, color, size=2.1, spec='barlow_cs'):
    n, a, t = MAKERS[key]
    T(c, x, y, n.upper(), spec, size * 1.08, color, anchor='lt', maxw=w, track=0.15)
    T(c, x, y + size * 1.25, a, 'barlow_cm', size, color, anchor='lt', maxw=w)
    T(c, x, y + size * 2.4, f'Questions? Commentaires? / Comments?  {t}', 'barlow_cm', size, color, anchor='lt', maxw=w)
    return size * 3.5


def nutri(c, x, y, w, sv_en, sv_fr, cal, rows, color='#111111', bg='#ffffff', fs=None):
    """a bilingual Canadian Nutrition Facts table (2022 format: calories big, the DV column, the footnote), set in
    Libre Franklin like the regulation's Helvetica; returns its height"""
    fs = fs or w / 15.5
    pad = fs * 0.45
    hrow = fs * 1.08
    h = fs * 6.9 + hrow * len(rows) + fs * 2.4
    c.rect(x, y, w, h, fill=bg)
    c.rect(x, y, w, h, outline=color, width=fs * 0.07)
    cy = y + pad
    T(c, x + pad, cy, 'Nutrition Facts', 'franklin:w800', fs * 1.32, color, anchor='lt', maxw=w - 2 * pad)
    cy += fs * 1.35
    T(c, x + pad, cy, 'Valeur nutritive', 'franklin:w800', fs * 1.32, color, anchor='lt', maxw=w - 2 * pad)
    cy += fs * 1.55
    T(c, x + pad, cy, f'Per {sv_en} / pour {sv_fr}', 'franklin:w500', fs * 0.82, color, anchor='lt', maxw=w - 2 * pad)
    cy += fs * 1.05
    c.rect(x + pad, cy, w - 2 * pad, fs * 0.07, fill=color)
    cy += fs * 0.25
    T(c, x + pad, cy + fs * 0.1, 'Calories', 'franklin:w800', fs * 1.2, color, anchor='lt')
    T(c, x + pad + fs * 5.6, cy, str(cal), 'franklin:w800', fs * 1.6, color, anchor='lt')
    T(c, x + w - pad, cy + fs * 0.05, '% valeur quotidienne*', 'franklin:w500', fs * 0.62, color, anchor='rt')
    T(c, x + w - pad, cy + fs * 0.75, '% Daily Value*', 'franklin:w500', fs * 0.62, color, anchor='rt')
    cy += fs * 1.75
    c.rect(x + pad, cy, w - 2 * pad, fs * 0.22, fill=color)
    cy += fs * 0.4
    for en, fr, amt, dv in rows:
        sub = en.startswith('  ')
        if en == '-':
            c.rect(x + pad, cy - fs * 0.12, w - 2 * pad, fs * 0.2, fill=color)
            cy += fs * 0.18
            continue
        lab = f'{en.strip()} / {fr} '
        xx = x + pad + (fs * 0.9 if sub else 0)
        lw = T(c, xx, cy, lab, 'franklin:w700' if not sub else 'franklin:w400', fs * 0.82, color, anchor='lt', maxw=w * 0.66)
        T(c, xx + lw, cy, amt, 'franklin:w400', fs * 0.82, color, anchor='lt')
        if dv != '':
            T(c, x + w - pad, cy, f'{dv} %', 'franklin:w700', fs * 0.82, color, anchor='rt')
        cy += hrow
        c.rect(x + pad, cy - fs * 0.16, w - 2 * pad, fs * 0.035, fill=color)
    cy += fs * 0.1
    T(c, x + pad, cy, '*5% or less is a little, 15% or more is a lot', 'franklin:w400', fs * 0.62, color, anchor='lt', maxw=w - 2 * pad)
    cy += fs * 0.78
    T(c, x + pad, cy, '*5 % ou moins c\'est peu, 15 % ou plus c\'est beaucoup', 'franklin:w400', fs * 0.62, color, anchor='lt', maxw=w - 2 * pad)
    return h


def price_tag(c, cx, cy, price, w=20.0, h=10.0, rot=0.0, style='white'):
    """Pruneau's price-gun sticker, in real type (r12: never pixel type)"""
    S = SC(w, h, c.dpm, bg='#f7f4ea' if style == 'white' else '#ffb238', sub='coated', seed=c.seed + 7)
    rc = '#c23a2a' if style == 'white' else '#7a2a10'
    S.rect(0.6, 0.6, w - 1.2, h - 1.2, outline=rc, width=0.3)
    T(S, w / 2, h * 0.27, 'PRUNEAU · MAGASIN GÉNÉRAL', 'barlow_cb', h * 0.15, rc, maxw=w * 0.86, track=0.1)
    T(S, w / 2, h * 0.64, price, 'barlow_ck', h * 0.5, '#1a1410', maxw=w * 0.86)
    im = S.render_rgba(round_mm=0.9)
    place(c, im, cx - w / 2, cy - h / 2, w, h, rot=rot, ink=None)
    pos_w, pos_h = c.p(w), c.p(h)
    c.rough.paste(150, (int(c.p(cx) - pos_w / 2), int(c.p(cy) - pos_h / 2), int(c.p(cx) + pos_w / 2), int(c.p(cy) + pos_h / 2)))


def seasoning(c, x, y, w, h, n, cols, seed=3, size=(0.25, 0.7)):
    """flecks of seasoning dust"""
    import random
    r = random.Random(seed)
    for _ in range(n):
        px, py = x + r.random() * w, y + r.random() * h
        s = r.uniform(*size)
        c.ellipse(px, py, s, s * r.uniform(0.5, 1.0), fill=r.choice(cols))


def chip_pile(w, top, bottom, seed=1):
    """a heaped-chips silhouette: chip-sized scallops along a mound, flat at the bottom (mm polygon)"""
    import random
    r = random.Random(seed)
    pts = [(-2, bottom + 4)]
    x = -2
    while x < w + 2:
        cw = r.uniform(14, 26)
        t0, t1 = x / w, min(1, (x + cw) / w)
        y0 = top + (bottom - top) * 0.32 * ((2 * t0 - 1) ** 2) + r.uniform(-3, 3)
        y1 = top + (bottom - top) * 0.32 * ((2 * t1 - 1) ** 2) + r.uniform(-3, 3)
        for k in range(9):
            t = k / 8
            bump = math.sin(math.pi * t) * r.uniform(4, 7) if k not in (0, 8) else 0
            pts.append((x + cw * t, y0 + (y1 - y0) * t - bump))
        x += cw * 0.86
    pts.append((w + 2, bottom + 4))
    return pts


def seasoned(im):
    """kettle chips dusted all-dressed: a warm orange-red cast in the hollows, pepper specks"""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    lum = a.mean(-1, keepdims=True)
    dust = np.array([0.92, 0.42, 0.16])
    k = np.clip((0.9 - lum) * 1.6, 0, 0.55)
    a = a * (1 - k) + a * dust * 1.5 * k
    rs = np.random.RandomState(3)
    sp = rs.rand(*a.shape[:2]) > 0.9975
    a[sp] = a[sp] * 0.35
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


# ================================================================================================== GUMBEROO
GW, GH = 230, 330
G_BG, G_DK, G_CREAM, G_YEL, G_RED, G_ORG, G_INK = '#5e1035', '#2a0616', '#fff1cf', '#ffd21f', '#d8261d', '#ff7a12', '#26080f'
GUM_BOX = (0.04, 0.22, 0.52, 0.8)  # the gumberoo in its hollow trunk (fractions of the cropped plate)
GUM_TINT = [('#e8a66a', [(0.5 + 0.36 * math.cos(a / 16 * 2 * math.pi), 0.5 + 0.33 * math.sin(a / 16 * 2 * math.pi)) for a in range(16)], 0.02)]


def gum_ground(c, x0, back=False):
    """the bag's ground: wine to near-black, rays behind the chips, halftone dots in the corners"""
    grad(c, x0, 0, GW, GH, [G_BG, '#4a0b2a', '#33071d'])
    with c.clip(('rect', x0, 0, GW, GH)):
        if not back:
            rays(c, x0 + GW / 2, 262, 230, 26, '#741a46', rot=0.05)
            radial(c, x0 + GW / 2, 262, 120, '#a8285a', '#5e1035', power=0.8)
        halftone(c, x0, 0, GW, 120, '#7d1c4b', cell=3.2, angle=20, fn=lambda u, v: (1 - v) * (0.35 + 0.65 * abs(u - 0.5) * 2) * 0.9)
        halftone(c, x0, GH - 90, GW, 90, '#1e0410', cell=3.0, angle=20, fn=lambda u, v: v * 0.9)


def gum_seals(c, x0):
    """the crimped seals top and bottom: metallised film under the print, ridged"""
    for y in (0, GH - 14):
        c.rect(x0, y, GW, 14, fill='#b9b4b8', ink='silver')
        c.rect(x0, y + (3 if y == 0 else 2), GW, 9, fill=G_DK)
        c.rect(x0, y + (5 if y == 0 else 4), GW, 1.0, fill=G_YEL)
        c.rect(x0, y + (8 if y == 0 else 7), GW, 1.0, fill=G_ORG)
        crimp_overlay(c, x0, y, GW, 14, pitch=1.3, amt=0.22)


@piece('gum_bag', 2 * GW, GH, bg=G_BG, sub='film', k=1.0)
def gum_bag(c: SC):
    # ---------------------------------------------------------------- front
    gum_ground(c, 0)
    # maker's ribbon over the top
    c.rect(0, 14, GW, 15, fill=G_DK)
    c.rect(0, 29, GW, 1.2, fill=G_YEL)
    T(c, GW / 2, 22.2, 'CROUSTILLES DU BRÛLÉ  ·  GROSNEZ, ONT.  ·  DEPUIS 1962', 'barlow_cb', 6.2, G_CREAM, track=0.5, maxw=GW - 16)
    # the logo: arched, outlined, extruded
    T(c, GW / 2 + 2, 64, 'Gumberoo', 'shrikhand', 54, ('v', '#fff8e2', '#ffd27a'), strokes=[(4.4, G_INK), (2.8, G_ORG)],
      extrude=(0.6, 3.6, G_INK), warp=('arch', 9), maxw=GW - 14, shine=('#ffffff', 0.35))
    ribbon(c, 32, 96, 198, 96, 12, G_YEL, shade='#c79a10', tail=10)
    T(c, GW / 2, 96.3, 'CROUSTILLES ONDULÉES  ·  RIPPLE CHIPS', 'barlow_ck', 7.2, G_INK, track=0.3, maxw=150)
    # the mascot: Du Bois's gumberoo in a porthole, a lettered ring round it
    cx, cy, r = 160, 146, 35
    c.ellipse(cx + 1.5, cy + 2.5, r + 9, r + 9, fill='#1c0410')
    c.ellipse(cx, cy, r + 9, r + 9, fill=G_INK)
    c.ellipse(cx, cy, r + 8, r + 8, fill=G_YEL)
    c.ellipse(cx, cy, r + 1.2, r + 1.2, fill=G_INK)
    gum = sub_img('snk_gumberoo', GUM_BOX)
    with c.clip(('ellipse', cx, cy, r, r)):
        c.ellipse(cx, cy, r, r, fill='#f6e6c2')
        plate(c, gum, cx - r, cy - r, 2 * r, 2 * r, ink='#2b1208', paper='#f6e6c2', tint=GUM_TINT, lo=0.3, hi=0.8, fit='cover')
    arc(c, cx, cy, r + 4.6, 'LE GUMBEROO MANGE TOUT!', 'barlow_ck', 4.7, G_RED, start=-142, track=0.25)
    arc(c, cx, cy, r + 4.6, 'IT EATS ANYTHING!', 'barlow_ck', 4.7, G_INK, start=-48, track=0.25)
    for a in (-95, 167, 13):
        c.ellipse(cx + math.cos(math.radians(a)) * (r + 4.6), cy + math.sin(math.radians(a)) * (r + 4.6), 1.0, 1.0, fill=G_INK)
    # the NEW burst
    burst(c, 52, 140, 30, 14, G_INK, inner=0.76, rot=0.1, jag=0.18, seed=4)
    burst(c, 51, 138, 28, 14, G_YEL, inner=0.76, rot=0.1, jag=0.18, seed=4)
    burst(c, 51, 138, 22.5, 14, G_RED, inner=0.8, rot=0.35, jag=0.1, seed=7)
    T(c, 51, 131, 'NOUVEAU!', 'barlow_ck', 9.5, G_CREAM, rot=12, strokes=[(0.8, G_INK)])
    T(c, 51, 143, 'NEW!', 'shrikhand', 11, G_YEL, rot=12, strokes=[(0.9, G_INK)])
    T(c, 52, 152.5, 'PLUS DE SAVEUR!', 'barlow_ck', 3.4, G_CREAM, rot=12, maxw=26)
    # the flavour band
    ribbon(c, -6, 206, GW + 6, 184, 42, G_YEL, fold=False)
    c.poly([(-6, 206 - 21 + 2.2), (GW + 6, 184 - 21 + 2.2), (GW + 6, 184 - 21 + 3.6), (-6, 206 - 21 + 3.6)], fill=G_RED)
    c.poly([(-6, 206 + 21 - 3.6), (GW + 6, 184 + 21 - 3.6), (GW + 6, 184 + 21 - 2.2), (-6, 206 + 21 - 2.2)], fill=G_RED)
    rot = math.degrees(math.atan2(22, GW + 12))
    T(c, GW / 2 - 4, 189.5, 'TOUT GARNI', 'barlow_ck', 28, G_RED, rot=rot, strokes=[(1.0, G_INK)], extrude=(0.5, 1.4, G_INK), track=0.6, maxw=210)
    T(c, GW / 2 - 4, 206.5, 'ALL DRESSED  ·  4 SAVEURS EN 1  ·  4 FLAVOURS IN 1', 'barlow_ck', 7.4, G_INK, rot=rot, track=0.35, maxw=200)
    # the chips: Evan-Amos's pile, cut from its white sweep, a hot glow behind
    radial(c, GW / 2, 280, 110, '#ffb15a', '#a8285a', power=1.2, ry=50)
    pile = chip_pile(GW, 228, 318, seed=5)
    chips = seasoned(src_img('snk_chips'))
    photo(c, chips, 0, 222, GW, 100, sat=1.15, warm=1.0, levels=(0.03, 1.0), mask=('poly', [(x / GW, (y - 222) / 100) for x, y in pile]),
          sticker=[(2.2, G_INK), (1.3, G_YEL)], shadow=(0, 2.0, '#1c0410', 2.0, 0.7), focus=(0.5, 0.35))
    seasoning(c, 10, 240, 210, 70, 220, ['#c2361c', '#7a2a10', '#4a7a2a', '#e89a2a'], seed=11, size=(0.2, 0.55))
    # the four flavours, in roundels
    fl = [('KETCHUP', '#d8261d', G_CREAM), ('VINAIGRE', '#dfe9b8', G_INK), ('B.B.Q.', '#7a3510', G_CREAM), ('OIGNON', '#f6f0dc', G_INK)]
    for i, (nm, bg, fg) in enumerate(fl):
        x, y = 22 + i * 20.5, 232 - i * 1.9
        c.ellipse(x, y + 0.6, 9.6, 9.6, fill='#1c0410')
        c.ellipse(x, y, 9.6, 9.6, fill=G_INK)
        c.ellipse(x, y, 8.6, 8.6, fill=bg)
        T(c, x, y, nm, 'barlow_ck', 3.6, fg, maxw=15.5, track=0.1)
    T(c, 120, 244, 'Cuites en chaudron', 'yellowtail', 9.5, G_CREAM, strokes=[(1.1, G_INK)], rot=4)
    T(c, 154, 253, 'kettle cooked', 'yellowtail', 8, G_YEL, strokes=[(1.0, G_INK)], rot=4)
    # net quantity, origin
    c.rect(8, 296, 46, 17, fill=G_INK, radius=2)
    T(c, 31, 302.5, '200 g', 'barlow_ck', 11.5, G_CREAM, maxw=40)
    T(c, 31, 310, 'CONTENU NET · NET WT', 'barlow_cb', 3.1, G_YEL, maxw=42, track=0.2)
    c.rect(170, 298, 54, 15, fill=G_INK, radius=2)
    maple_leaf(c, 178.5, 305.5, 10, G_RED)
    T(c, 186, 302.2, 'FABRIQUÉ AU CANADA', 'barlow_ck', 3.7, G_CREAM, anchor='lm', maxw=36)
    T(c, 186, 308.4, 'MADE IN CANADA', 'barlow_ck', 3.7, G_YEL, anchor='lm', maxw=36)
    gum_seals(c, 0)
    price_tag(c, 207, 282, '$4.00', w=20, h=10, rot=-8)   # Pruneau's price gun
    # ---------------------------------------------------------------- back
    x0 = GW
    gum_ground(c, x0, back=True)
    fx = x0 + GW / 2 - 6                      # the fin seal: nothing printed under it
    lx, lw = x0 + 8, 98                       # left column
    rx, rw = x0 + 124, 98                     # right column
    for xa, txt, sg in ((lx + lw / 2, 'OUVRIR ICI', 1), (rx + rw / 2, 'TEAR HERE', -1)):
        tw = T(c, xa, 22.5, txt, 'barlow_ck', 4.8, G_YEL, track=0.6)
        scissors(c, xa + sg * (tw / 2 + 3) - (6 if sg < 0 else 0), 22.5, 6, G_YEL, hole='#4a0b2a', rot=0 if sg > 0 else 180)
    dashed(c, [(x0 + 6, 28.5), (x0 + GW - 6, 28.5)], G_YEL, 0.45, dash=2.2, gap=1.6)
    for xx in (x0 + 4, x0 + GW - 4):
        c.poly([(xx - 2.5, 26.5), (xx + 2.5, 26.5), (xx, 30.5)], fill=G_CREAM)
    # the logo again, small, left; the crunch-o-meter right
    T(c, lx + lw / 2, 44, 'Gumberoo', 'shrikhand', 19, G_CREAM, strokes=[(1.8, G_INK), (1.1, G_ORG)], extrude=(0.2, 1.2, G_INK), maxw=92)
    T(c, lx + lw / 2, 56.5, 'TOUT GARNI · ALL DRESSED', 'barlow_ck', 5.0, G_YEL, track=0.4, maxw=92)
    gx, gy, gr = rx + 26, 56, 18
    c.ellipse(gx, gy, gr + 1.6, gr + 1.6, fill=G_INK)
    c.ellipse(gx, gy, gr, gr, fill=G_CREAM)
    segs = ['#f3e2a0', G_YEL, G_ORG, G_RED, '#8a0f1e']
    for i, col in enumerate(segs):
        a0, a1 = math.pi + i * math.pi / 5, math.pi + (i + 1) * math.pi / 5
        pts = [(gx, gy)] + [(gx + math.cos(a0 + (a1 - a0) * t / 8) * (gr - 1.5), gy + math.sin(a0 + (a1 - a0) * t / 8) * (gr - 1.5)) for t in range(9)]
        c.poly(pts, fill=col)
    c.ellipse(gx, gy, gr * 0.42, gr * 0.42, fill=G_CREAM)
    c.rect(gx - gr - 2, gy, 2 * gr + 4, gr + 2, fill=G_BG)
    na = math.pi + math.pi * 0.93
    c.line([(gx, gy), (gx + math.cos(na) * (gr - 2), gy + math.sin(na) * (gr - 2))], G_INK, 1.1)
    c.ellipse(gx, gy, 1.8, 1.8, fill=G_INK)
    T(c, gx, gy + 3.6, 'CROQUANT-O-MÈTRE', 'barlow_ck', 3.0, G_YEL, track=0.25, maxw=2 * gr + 4)
    T(c, rx + 52, 42, 'CROUSTILLANCE :', 'barlow_ck', 4.2, G_CREAM, anchor='lt', track=0.3)
    T(c, rx + 52, 48, 'GUMBEROO!', 'shrikhand', 7.0, G_YEL, anchor='lt', strokes=[(0.8, G_INK)], maxw=44)
    T(c, rx + 52, 55.5, 'CRUNCH LEVEL: MAX', 'barlow_cb', 3.4, G_CREAM, anchor='lt', track=0.25, maxw=44)
    # left column: the story card
    c.rect(lx + 1, 64 + 1.5, lw, 152, fill='#1c0410', radius=3)
    c.rect(lx, 64, lw, 152, fill='#fbf1da', radius=3)
    c.rect(lx + 2, 66, lw - 4, 148, outline=G_RED, width=0.5, radius=2)
    T(c, lx + lw / 2, 72, 'QUI EST LE GUMBEROO?', 'barlow_ck', 5.4, G_RED, track=0.3, maxw=lw - 8)
    T(c, lx + lw / 2, 78.5, 'WHO IS THE GUMBEROO?', 'barlow_cb', 4.2, G_INK, track=0.3, maxw=lw - 8)
    plate(c, src_img('snk_gumberoo'), lx + 5, 83, lw - 10, 62, ink='#2b1208', paper='#f6e6c2',
          tint=[(t[0], [(GUM_BOX[0] + u * (GUM_BOX[2] - GUM_BOX[0]), GUM_BOX[1] + v * (GUM_BOX[3] - GUM_BOX[1])) for u, v in t[1]], t[2]) for t in GUM_TINT],
          focus=(0.5, 0.5))
    c.rect(lx + 5, 83, lw - 10, 62, outline=G_INK, width=0.4)
    T(c, lx + lw / 2, 148.5, 'Coert Du Bois, « Fearsome Creatures of the Lumberwoods », 1910', 'barlow_cm', 2.5, '#6a4a3a', maxw=lw - 8)
    hh = para(c, lx + 5, 152, lw - 10, "Dans le Brûlé, au nord du lac Kettle, vit le Gumberoo : rond, chauve, la peau dure comme un pneu. "
              "Il mange tout ce qu'il trouve, la boîte de conserve comprise. Une balle rebondit sur lui. Seul le feu en vient à bout, et alors il éclate comme une croustille.",
              'barlow_cm', 3.05, G_INK, lead=1.18)
    para(c, lx + 5, 153.5 + hh, lw - 10, "Up in the Burn north of Kettle Lake lives the Gumberoo: round, hairless, hide like a tire. "
         "It eats anything, tin included. Bullets bounce off it. Only fire will do it in, and then it pops like a chip.",
         'barlow_cm', 3.05, '#5a2030', lead=1.18)
    # the fact file under the story
    fy = 186
    c.rect(lx + 5, fy, lw - 10, 25, fill='#f3e0b8', radius=1)
    T(c, lx + 8, fy + 3, 'FICHE · FACT FILE', 'barlow_ck', 3.3, G_RED, anchor='lt', track=0.4)
    facts = [('Habitat', 'Le Brûlé, lac Kettle', 'the Burn, Kettle Lake'), ('Taille · Size', 'un tonneau', 'a rain barrel'),
             ('Mange · Eats', 'tout!', 'anything!'), ('Craint · Fears', 'le feu', 'fire')]
    for i, (k, fr, en) in enumerate(facts):
        yy2 = fy + 8 + i * 4.1
        T(c, lx + 8, yy2, k.upper(), 'barlow_cb', 2.6, G_INK, anchor='lt', track=0.2)
        T(c, lx + 33, yy2, f'{fr}  /  {en}', 'barlow_cm', 2.6, '#5a2030', anchor='lt', maxw=lw - 40)
        c.rect(lx + 8, yy2 + 3.4, lw - 16, 0.15, fill='#b08a6a')
    # left column, under the story: the contest
    c.rect(lx + 1, 221.5, lw, 26, fill='#1c0410', radius=2)
    c.rect(lx, 220, lw, 26, fill=G_RED, radius=2)
    c.rect(lx + 1.5, 221.5, lw - 3, 23, outline=G_YEL, width=0.4, radius=1.5)
    burst(c, lx + 11, 233, 8.5, 12, G_YEL, inner=0.7, rot=0.2, jag=0.0, seed=2)
    T(c, lx + 11, 233, 'OR', 'barlow_ck', 4.6, G_RED)
    T(c, lx + 57, 226.5, 'TROUVEZ LE GUMBEROO D\'OR!', 'barlow_ck', 5.2, G_YEL, track=0.2, maxw=lw - 26)
    T(c, lx + 57, 233.2, 'FIND THE GOLDEN GUMBEROO!', 'barlow_ck', 4.0, G_CREAM, track=0.2, maxw=lw - 26)
    T(c, lx + 57, 238.6, 'Dans les sacs identifiés · In specially marked bags.', 'barlow_cm', 2.35, G_CREAM, maxw=lw - 26)
    T(c, lx + 57, 241.8, 'Aucun achat requis · No purchase necessary.', 'barlow_cm', 2.35, G_CREAM, maxw=lw - 26)
    # right column: nutrition, ingredients
    nh = nutri(c, rx, 64, rw, '28 g (about 15 chips)', '28 g (environ 15 croustilles)', 160, [
        ('Fat', 'Lipides', '10 g', 13), ('  Saturated', 'saturés', '1 g', ''), ('  + Trans', 'trans', '0 g', 5),
        ('Carbohydrate', 'Glucides', '15 g', ''), ('  Fibre', 'Fibres', '1 g', 4), ('  Sugars', 'Sucres', '1 g', 1),
        ('Protein', 'Protéines', '2 g', ''), ('Cholesterol', 'Cholestérol', '0 mg', ''), ('Sodium', 'Sodium', '220 mg', 10),
        ('-', '', '', ''), ('Potassium', 'Potassium', '350 mg', 7), ('Calcium', 'Calcium', '10 mg', 1), ('Iron', 'Fer', '0.4 mg', 2)],
        fs=5.0)
    iy = 64 + nh + 3
    c.rect(rx, iy, rw, 246 - iy, fill='#fbf1da', radius=2)
    yy = iy + 2.5
    yy += para(c, rx + 3, yy, rw - 6, 'INGREDIENTS: Potatoes, canola oil, seasoning (sugar, salt, onion powder, tomato powder, '
               'vinegar powder, garlic powder, spices, paprika extract, citric acid, natural flavour).', 'barlow_cm', 2.75, G_INK, lead=1.15)
    yy += 1
    yy += para(c, rx + 3, yy, rw - 6, 'INGRÉDIENTS : Pommes de terre, huile de canola, assaisonnement (sucre, sel, poudre d\'oignon, '
               'poudre de tomate, poudre de vinaigre, poudre d\'ail, épices, extrait de paprika, acide citrique, arôme naturel).', 'barlow_cm', 2.75, G_INK, lead=1.15)
    yy += 1.2
    T(c, rx + 3, yy, 'Peut contenir : lait. May contain: milk.', 'barlow_cb', 2.9, G_RED, anchor='lt', maxw=rw - 6)
    yy += 4.4
    c.rect(rx + 3, yy, rw - 6, 0.3, fill=G_INK)
    yy += 1.6
    T(c, rx + 3, yy, 'Conserver au frais et au sec. Store in a cool, dry place.', 'barlow_cm', 2.6, G_INK, anchor='lt', maxw=rw - 6)
    yy += 4.2
    T(c, rx + 3, yy, 'MEILLEUR AVANT / BEST BEFORE', 'barlow_cb', 2.7, G_INK, anchor='lt', track=0.2, maxw=rw - 30)
    c.rect(rx + rw - 27, yy - 1.2, 24, 11.5, fill='#ffffff', radius=1)
    jet(c, rx + rw - 15, yy + 0.4, '2027 JA 14', 3.6, anchor='mt', seed=1)
    jet(c, rx + rw - 15, yy + 5.2, 'L4213 1422', 3.6, anchor='mt', seed=2)
    T(c, rx + 3, yy + 4.3, 'voir ci-contre · see code', 'barlow_cm', 2.5, G_INK, anchor='lt', maxw=rw - 32)
    yy += 12.5
    c.rect(rx + 3, yy, rw - 6, 0.3, fill=G_INK)
    para(c, rx + 3, yy + 1.6, rw - 6, 'GARANTIE : si ce produit ne vous satisfait pas, retournez-nous le sac avec vos nom et adresse. '
         'GUARANTEE: if you are not satisfied, return the bag to us with your name and address.', 'barlow_cm', 2.45, G_INK, lead=1.15)
    # bottom: barcode card (left), maker card (right)
    by, bh = 251, 61
    for xx, ww in ((lx, lw), (rx, rw)):
        c.rect(xx, by, ww, bh, fill='#fbf1da', radius=2)
    c.barcode(lx + 4, by + 4, 42, 27, digits='06742913052')
    T(c, lx + 50, by + 6, 'Sac rempli au poids,', 'barlow_cb', 2.7, G_INK, anchor='lt', maxw=lw - 53)
    T(c, lx + 50, by + 9.4, 'non au volume; le contenu', 'barlow_cm', 2.6, G_INK, anchor='lt', maxw=lw - 53)
    T(c, lx + 50, by + 12.6, 'peut se tasser.', 'barlow_cm', 2.6, G_INK, anchor='lt', maxw=lw - 53)
    T(c, lx + 50, by + 17, 'Bag filled by weight,', 'barlow_cb', 2.7, G_INK, anchor='lt', maxw=lw - 53)
    T(c, lx + 50, by + 20.4, 'not volume; contents', 'barlow_cm', 2.6, G_INK, anchor='lt', maxw=lw - 53)
    T(c, lx + 50, by + 23.6, 'may settle.', 'barlow_cm', 2.6, G_INK, anchor='lt', maxw=lw - 53)
    c.rect(lx + 4, by + 35, lw - 8, 0.3, fill=G_INK)
    maple_leaf(c, lx + 10, by + 43, 9, G_RED)
    T(c, lx + 17, by + 40.5, 'Produit du Canada', 'barlow_ck', 3.6, G_INK, anchor='lm')
    T(c, lx + 17, by + 45, 'Product of Canada', 'barlow_ck', 3.6, G_RED, anchor='lm')
    T(c, lx + 4, by + 52, 'Pommes de terre de l\'Île-du-Prince-Édouard et du', 'barlow_cm', 2.4, G_INK, anchor='lt', maxw=lw - 8)
    T(c, lx + 4, by + 55.2, 'Témiscamingue · Potatoes from P.E.I. and Temiskaming', 'barlow_cm', 2.4, G_INK, anchor='lt', maxw=lw - 8)
    maker_block(c, rx + 4, by + 5, rw - 8, 'gum', G_INK, size=2.45)
    c.rect(rx + 4, by + 16, rw - 8, 0.3, fill=G_INK)
    recycle_bin(c, rx + 5, by + 19.5, 12, G_INK)
    T(c, rx + 21, by + 22, 'Ne jetez pas. Don\'t litter.', 'barlow_cb', 2.8, G_INK, anchor='lt', maxw=rw - 25)
    T(c, rx + 21, by + 26, 'Emballage non recyclable dans', 'barlow_cm', 2.5, G_INK, anchor='lt', maxw=rw - 25)
    T(c, rx + 21, by + 29.2, 'la plupart des municipalités.', 'barlow_cm', 2.5, G_INK, anchor='lt', maxw=rw - 25)
    T(c, rx + 21, by + 32.4, 'Not recyclable in most areas.', 'barlow_cm', 2.5, G_INK, anchor='lt', maxw=rw - 25)
    c.rect(rx + 4, by + 37, rw - 8, 20, fill=G_DK, radius=1.5)
    T(c, rx + rw / 2, by + 42.5, 'AUSSI · ALSO', 'barlow_ck', 3.2, G_YEL, track=0.5)
    for i, (nm, col) in enumerate([('SEL & VINAIGRE', '#dfe9b8'), ('B.B.Q. FUMÉ', '#e8873a'), ('CRÈME SURE', '#bfe0ff')]):
        xx = rx + 6 + i * 29.3
        c.rect(xx, by + 46, 27.3, 8.5, fill=col, radius=1)
        T(c, xx + 13.65, by + 50.3, nm, 'barlow_ck', 2.9, G_INK, maxw=25)
    # the fin seal down the middle of the back
    c.rect(fx, 0, 12, GH, fill=mix(G_BG, '#000000', 0.25))
    c.rect(fx, 0, 0.6, GH, fill='#1a0410')
    c.rect(fx + 11.4, 0, 0.6, GH, fill='#e8b0c8')
    crimp_overlay(c, fx, 0, 12, GH, pitch=1.1, amt=0.2, vertical=False)
    gum_seals(c, x0)
    # film: gloss, a few creases from the case and the rack
    c.finish(grain=0.3, mottle=0.25)
    c.crinkle(amt=0.7, scale=9, lines=22)
    for (a, b) in [((6, 30), (40, 70)), ((224, 40), (190, 80)), ((10, 300), (50, 270)), ((GW + 8, 300), (GW + 40, 280)), ((2 * GW - 6, 34), (2 * GW - 30, 60))]:
        c.crease([a, b], depth=0.6, width=1.2, shade=0.08)
    film_gloss(c)


# ------------------------------------------------------------------------------------------------ more shared bits
import random as _random
import art


def nutri_lin(c, x, y, w, sv_en, sv_fr, cal, rows, color='#111111', bg='#ffffff', fs=2.2, lead=1.13):
    """the linear Nutrition Facts table small packages may use (Canada): one bilingual box, set run-on; returns height"""
    en = ', '.join([f'Calories {cal}'] + [f'{a} {v}' + (f' ({d} %)' if d != '' else '') for a, _, v, d in rows])
    fr = ', '.join([f'Calories {cal}'] + [f'{b} {v}' + (f' ({d} %)' if d != '' else '') for _, b, v, d in rows])
    pad = fs * 0.6
    # a dry run for the height (para draws; draw into a throwaway clip far away is not possible, so measure)
    f = tfont('franklin:w400', c.p(fs))

    def nlines(s, ww):
        n, cur = 0, ''
        for wd in s.split(' '):
            t = (cur + ' ' + wd).strip()
            if f.getlength(t) > c.p(ww) and cur:
                n += 1
                cur = wd
            else:
                cur = t
        return n + 1
    iw = w - 2 * pad
    h = pad + fs * 1.35 + fs * 1.15 + (nlines(en, iw) + nlines(fr, iw)) * fs * lead + fs * 0.4 + fs * 1.1 * 2 + pad
    c.rect(x, y, w, h, fill=bg)
    c.rect(x, y, w, h, outline=color, width=fs * 0.09)
    yy = y + pad
    T(c, x + pad, yy, 'Nutrition Facts / Valeur nutritive', 'franklin:w800', fs * 1.3, color, anchor='lt', maxw=iw)
    yy += fs * 1.5
    T(c, x + pad, yy, f'Per {sv_en} / pour {sv_fr}', 'franklin:w600', fs, color, anchor='lt', maxw=iw)
    yy += fs * 1.2
    c.rect(x + pad, yy - fs * 0.15, iw, fs * 0.12, fill=color)
    yy += para(c, x + pad, yy, iw, en + '.', 'franklin:w400', fs, color, lead=lead)
    yy += para(c, x + pad, yy, iw, fr + '.', 'franklin:w400', fs, color, lead=lead)
    yy += fs * 0.3
    T(c, x + pad, yy, '% = % Daily Value / % valeur quotidienne. 5% or less is a little, 15% or more is a lot.', 'franklin:w400', fs * 0.82, color, anchor='lt', maxw=iw)
    yy += fs * 1.0
    T(c, x + pad, yy, '5 % ou moins c\'est peu, 15 % ou plus c\'est beaucoup.', 'franklin:w400', fs * 0.82, color, anchor='lt', maxw=iw)
    return h


def footprint(c, cx, cy, s, rot, col):
    """a sasquatch footprint (s = its length mm)"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (cx + (u * ca - v * sa) * s, cy + (u * sa + v * ca) * s)
    sole = [P(0.17 * math.cos(t) * (1.0 - 0.25 * math.sin(t)) + 0.02 * math.sin(t), 0.36 * math.sin(t) + 0.05) for t in [i / 24 * 2 * math.pi for i in range(24)]]
    c.poly(sole, fill=col)
    for i, (u, v, r) in enumerate([(-0.13, -0.38, 0.07), (-0.04, -0.43, 0.058), (0.05, -0.42, 0.052), (0.12, -0.37, 0.046), (0.18, -0.29, 0.04)]):
        x, y = P(u, v)
        c.ellipse(x, y, r * s, r * s * 1.15, fill=col)


def peanut(c, cx, cy, s, rot, fill='#d8a865', shade='#a8743a'):
    """a peanut in its shell (s = length mm)"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (cx + (u * ca - v * sa) * s, cy + (u * sa + v * ca) * s)
    pts = []
    for i in range(40):
        t = i / 40 * 2 * math.pi
        u = 0.5 * math.cos(t)
        w = 0.22 * (1 - 0.32 * math.cos(2 * math.pi * (u + 0.5)) ** 2 * (1 if abs(u) < 0.12 else 0.5)) if True else 0.22
        w = 0.21 - 0.06 * math.exp(-(u / 0.08) ** 2)
        pts.append(P(u, w * math.sin(t)))
    c.poly([(x + s * 0.03, y + s * 0.04) for x, y in pts], fill=shade)
    c.poly(pts, fill=fill)
    for k in range(-3, 4):
        x0, y0 = P(k * 0.12, -0.15)
        x1, y1 = P(k * 0.12, 0.15)
        c.line([(x0, y0), (x1, y1)], mix(fill, shade, 0.6), s * 0.018)
    for k in range(-2, 3):
        x0, y0 = P(-0.45, k * 0.06)
        x1, y1 = P(0.45, k * 0.06)
        c.line([(x0, y0), (x1, y1)], mix(fill, shade, 0.35), s * 0.012)


def chili(c, cx, cy, s, rot, fill='#d4231a', cap='#3f7a2a'):
    """a hot pepper (s = length mm)"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (cx + (u * ca - v * sa) * s, cy + (u * sa + v * ca) * s)
    top, bot = [], []
    for i in range(17):
        t = i / 16
        w = 0.13 * math.sin(math.pi * (0.15 + 0.85 * t) / 1.0) ** 0.6 * (1 - t) ** 0.4 + 0.004
        bend = 0.12 * t * t
        top.append(P(-0.45 + 0.9 * t, bend - w))
        bot.append(P(-0.45 + 0.9 * t, bend + w))
    c.poly(top + bot[::-1], fill=fill)
    x, y = P(-0.3, -0.06)
    c.ellipse(x, y, s * 0.08, s * 0.025, fill=mix(fill, '#ffffff', 0.45))
    c.poly([P(-0.5, -0.1), P(-0.42, -0.13), P(-0.38, 0.0), P(-0.42, 0.12), P(-0.5, 0.1)], fill=cap)
    c.line([P(-0.48, 0.0), P(-0.6, -0.08)], cap, s * 0.04)


def teardrop(c, cx, cy, r, fill, hi=None, ink='ink', tip=2.3):
    """a drop: round below, pointed above (r = the round part's radius)"""
    d = tip * r
    th = math.acos(r / d)
    pts = [(cx, cy - d)]
    a0, a1 = -math.pi / 2 + th, 3 * math.pi / 2 - th
    for i in range(25):
        a = a0 + (a1 - a0) * i / 24
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    c.poly(pts, fill=fill, ink=ink)
    if hi:
        c.ellipse(cx - r * 0.35, cy - r * 0.25, r * 0.22, r * 0.38, fill=hi, ink=ink)


def candy_drop(c, cx, cy, r, base='#3b46b8', rot=0.0):
    """a glossy hard candy drop seen from above-front: a domed lens with a sugar-glass shine"""
    c.ellipse(cx + r * 0.12, cy + r * 0.18, r * 1.02, r * 0.86, fill=mix(base, '#000000', 0.55))
    c.ellipse(cx, cy, r, r * 0.84, fill=base)
    c.ellipse(cx + r * 0.1, cy + r * 0.12, r * 0.78, r * 0.6, fill=mix(base, '#000000', 0.18))
    c.ellipse(cx - r * 0.12, cy - r * 0.05, r * 0.62, r * 0.48, fill=mix(base, '#7fd0ff', 0.25))
    c.ellipse(cx - r * 0.38, cy - r * 0.33, r * 0.26, r * 0.14, fill='#ffffff')
    c.ellipse(cx + r * 0.45, cy + r * 0.35, r * 0.1, r * 0.06, fill=mix(base, '#ffffff', 0.6))


def sparkle(c, cx, cy, r, col):
    """a four-point twinkle"""
    k = r * 0.22
    c.poly([(cx, cy - r), (cx + k, cy - k), (cx + r, cy), (cx + k, cy + k), (cx, cy + r), (cx - k, cy + k), (cx - r, cy), (cx - k, cy - k)], fill=col)


def maze(c, x, y, w, h, nx, ny, wall, width=0.5, seed=5):
    """a little perfect maze (depth-first), entrance top-left, exit bottom-right; returns the cell size"""
    rng = _random.Random(seed)
    cw, ch = w / nx, h / ny
    E = {(i, j): {'n', 's', 'e', 'w'} for i in range(nx) for j in range(ny)}
    seen, st = {(0, 0)}, [(0, 0)]
    D = {'n': (0, -1, 's'), 's': (0, 1, 'n'), 'e': (1, 0, 'w'), 'w': (-1, 0, 'e')}
    while st:
        i, j = st[-1]
        opts = [(d, i + D[d][0], j + D[d][1]) for d in 'nsew' if (i + D[d][0], j + D[d][1]) in E and (i + D[d][0], j + D[d][1]) not in seen]
        if not opts:
            st.pop()
            continue
        d, a, b = rng.choice(opts)
        E[(i, j)].discard(d)
        E[(a, b)].discard(D[d][2])
        seen.add((a, b))
        st.append((a, b))
    E[(0, 0)].discard('n')
    E[(nx - 1, ny - 1)].discard('s')
    for (i, j), ws in E.items():
        x0, y0 = x + i * cw, y + j * ch
        if 'n' in ws: c.line([(x0, y0), (x0 + cw, y0)], wall, width)
        if 'w' in ws: c.line([(x0, y0), (x0, y0 + ch)], wall, width)
        if i == nx - 1 and 'e' in ws: c.line([(x0 + cw, y0), (x0 + cw, y0 + ch)], wall, width)
        if j == ny - 1 and 's' in ws: c.line([(x0, y0 + ch), (x0 + cw, y0 + ch)], wall, width)
    return cw, ch


def pepperoni(c, x, y, w, h, seed=3):
    """a smoked pepperoni stick seen through clear film: wrinkled casing, fat, pepper, a film highlight"""
    rng = _random.Random(seed)
    grad(c, x, y, w, h, ['#5a1a12', '#8a2a1a', '#6e2014', '#3e100b'])
    for i in range(int(w / 1.6)):
        xx = x + rng.random() * w
        c.line([(xx, y), (xx + rng.uniform(-1.5, 1.5), y + h)], rng.choice(['#3a0e08', '#7a2416']), rng.uniform(0.15, 0.4))
    for _ in range(int(w * h / 5)):
        px, py = x + rng.random() * w, y + rng.random() * h
        rr = rng.uniform(0.12, 0.38)
        c.ellipse(px, py, rr * 1.5, rr, fill=rng.choice(['#d89a86', '#b86a54', '#e6bca8', '#2a0c08', '#2a0c08']))
    c.rect(x, y + h * 0.2, w, h * 0.07, fill=mix('#8a2a1a', '#ffffff', 0.35), ink='varnish')
    c.rect(x, y + h * 0.27, w, h * 0.03, fill=mix('#8a2a1a', '#ffffff', 0.18), ink='varnish')


# ================================================================================================== SASQUATCH
SB = 136        # band length (the bar is 150: 7 mm of gold foil shows at each end)
S_PUR, S_DK, S_GOLD, S_RED, S_CREAM, S_CAR, S_INK = '#3d1650', '#200a2c', '#d8a444', '#b8202a', '#fbefd6', '#c47a2c', '#1a0822'


def sas_logo(c, cx, cy, size, maxw, shadow=True):
    T(c, cx, cy, 'Sasquatch', 'fraunces:w900:s100:o144', size, ('v', '#fff6e0', '#f1cf86'), strokes=[(size * 0.11, S_INK), (size * 0.06, S_GOLD)],
      extrude=(size * 0.02, size * 0.1, S_INK) if shadow else None, maxw=maxw, warp=('arch', size * 0.12))


def sas_crest(c, cx, cy, r, ring=S_GOLD, top='CHOCOLATERIE GROSNEZ', bot='DEPUIS 1948'):
    c.ellipse(cx, cy, r + 0.6, r + 0.6, fill=S_INK)
    c.ellipse(cx, cy, r, r, fill=ring, ink='gold')
    c.ellipse(cx, cy, r * 0.76, r * 0.76, fill=S_INK)
    wm = sub_img('snk_wildman', (0.17, 0.03, 0.85, 0.97))
    with c.clip(('ellipse', cx, cy, r * 0.73, r * 0.73)):
        c.ellipse(cx, cy, r * 0.73, r * 0.73, fill='#f6e7c4')
        plate(c, wm, cx - r * 0.73, cy - r * 0.73, r * 1.46, r * 1.46, ink='#3a1a10', paper='#f6e7c4', lo=0.25, hi=0.75,
              tint=[('#e2b880', [(0.25, 0.1), (0.55, 0.05), (0.62, 0.5), (0.5, 0.95), (0.2, 0.95)], 0.03)], focus=(0.5, 0.3))
    arc(c, cx, cy, r * 0.88, top, 'barlow_ck', r * 0.2, S_INK, start=-90, track=r * 0.02)
    arc(c, cx, cy, r * 0.88, bot, 'barlow_ck', r * 0.2, S_INK, start=90, inside=True, track=r * 0.03)
    for a in (180, 0):
        c.ellipse(cx + math.cos(math.radians(a)) * r * 0.88, cy, r * 0.04, r * 0.04, fill=S_INK)


def caramel_drips(c, x, y, w, depth, col=S_CAR, seed=2):
    rng = _random.Random(seed)
    pts = [(x, y - 1)]
    xx = x
    while xx < x + w:
        dw = rng.uniform(5, 11)
        dd = rng.uniform(0.3, 1.0) * depth
        for k in range(11):
            t = k / 10
            pts.append((xx + dw * t, y + depth * 0.25 + dd * (math.sin(math.pi * t) ** 3)))
        xx += dw
    pts.append((x + w, y - 1))
    c.poly(pts, fill=mix(col, '#000000', 0.35))
    c.poly([(px, py - 0.7) for px, py in pts], fill=col)
    for px, py in pts[5::11]:
        c.ellipse(px - 0.6, py - 2.2, 0.5, 1.0, fill=mix(col, '#ffffff', 0.5))


@piece('sas_band', SB, 134, bg=S_PUR, sub='coated', k=1.6)
def sas_band(c: SC):
    # ---------------------------------------------------------------- front (0..55)
    grad(c, 0, 0, SB, 55, ['#4a1c60', S_PUR, '#2a0e38'])
    rng = _random.Random(4)
    with c.clip(('rect', 0, 0, SB, 55)):
        for i in range(16):
            t = i / 15
            footprint(c, 4 + t * 140, 50 - t * 44 + (i % 2) * 5, 9, -60 + (i % 2) * 12, '#4f2266')
        rays(c, 96, 30, 90, 22, '#451a5a', rot=0.1)
    caramel_drips(c, 0, 0, SB, 6)
    sas_crest(c, 24, 30, 20)
    sas_logo(c, 83, 22.5, 19, 76)
    ribbon(c, 46, 37.5, 128, 37.5, 7.5, S_RED, shade='#7a1018', tail=6)
    T(c, 87, 37.6, 'ÉRABLE · CARAMEL · ARACHIDES', 'barlow_ck', 4.4, S_CREAM, track=0.25, maxw=76)
    T(c, 87, 44.6, 'MAPLE · CARAMEL · PEANUTS', 'barlow_ck', 3.9, S_GOLD, track=0.35, maxw=70, ink='gold')
    for i, (px, py, rr) in enumerate([(52, 47.5, 8), (119, 47.5, 8)]):
        peanut(c, px, py, rr, -20 + i * 40)
    maple_leaf(c, 61, 48.5, 5.5, S_RED, rot=-12)
    maple_leaf(c, 110, 48.5, 5.5, S_RED, rot=12)
    # the size flash
    burst(c, 127.5, 10, 9.2, 14, S_INK, inner=0.8, rot=0.1)
    burst(c, 127.5, 10, 8.4, 14, S_GOLD, inner=0.8, rot=0.1, ink='gold')
    T(c, 127.5, 7.9, 'GÉANTE!', 'barlow_ck', 2.6, S_INK, maxw=12, rot=-10)
    T(c, 127.5, 11.9, '85 g', 'barlow_ck', 4.3, S_RED, maxw=12.5, rot=-10)
    T(c, 87, 52.3, 'BARRE DE CHOCOLAT AU LAIT  ·  MILK CHOCOLATE BAR', 'barlow_cb', 2.6, S_CREAM, track=0.25, maxw=84)
    # ---------------------------------------------------------------- top edge (55..67)
    c.rect(0, 55, SB, 12, fill=S_DK)
    c.rect(0, 55.8, SB, 0.4, fill=S_GOLD, ink='gold')
    c.rect(0, 65.8, SB, 0.4, fill=S_GOLD, ink='gold')
    T(c, SB / 2, 61, 'SASQUATCH  ·  LA BARRE GÉANTE DU NORD  ·  THE BIG BAR OF THE NORTH  ·  SASQUATCH', 'barlow_ck', 3.6, S_GOLD, track=0.3, maxw=SB - 6, ink='gold')
    # ---------------------------------------------------------------- back (67..122)
    y0 = 67
    c.rect(0, y0, SB, 55, fill=S_CREAM)
    with c.clip(('rect', 0, y0, SB, 55)):
        halftone(c, 0, y0, SB, 55, '#f0dcb6', cell=2.2, angle=30, fn=lambda u, v: 0.6)
    c.rect(1.5, y0 + 1.5, SB - 3, 52, outline=S_PUR, width=0.4)
    # the story with the sugar-bush photograph
    T(c, 4, y0 + 4.5, 'AVEZ-VOUS VU LE SASQUATCH?', 'barlow_ck', 3.4, S_RED, anchor='lt', track=0.2, maxw=48)
    T(c, 4, y0 + 8.6, 'HAVE YOU SEEN THE SASQUATCH?', 'barlow_cb', 2.7, S_PUR, anchor='lt', track=0.2, maxw=48)
    sap = sub_img('snk_sap', (0.0, 0.07, 1.0, 0.92))
    photo(c, sap.convert('L').convert('RGB'), 4, y0 + 12, 48, 21, levels=(0.08, 0.95), sticker=[(0.5, S_PUR)], focus=(0.5, 0.45))
    T(c, 28, y0 + 35, 'Les sucres au nord, vers 1905 · Sugaring off up north, c. 1905', 'barlow_cm', 1.7, '#6a4a5a', maxw=48)
    hh = para(c, 4, y0 + 37.5, 48, "Chaque printemps, aux sucres, il manque un seau de réduit. On a vu des pistes de quarante centimètres.",
              'barlow_cm', 2.1, S_INK, lead=1.12)
    para(c, 4, y0 + 38 + hh, 48, "Every spring, at sugaring time, a bucket of syrup goes missing. The tracks are sixteen inches long.",
         'barlow_cm', 2.1, S_PUR, lead=1.12)
    # ingredients and maker
    mx, mw = 55, 40
    hh = para(c, mx, y0 + 4, mw, 'INGRÉDIENTS : chocolat au lait (sucre, beurre de cacao, lait, liqueur de cacao, lécithine de soya, vanille), '
              'caramel à l\'érable (sirop d\'érable, sucre, crème, beurre, sel), arachides rôties.', 'barlow_cm', 1.85, S_INK, lead=1.12)
    hh += para(c, mx, y0 + 5 + hh, mw, 'INGREDIENTS: milk chocolate (sugar, cocoa butter, milk, cocoa liquor, soy lecithin, vanilla), '
               'maple caramel (maple syrup, sugar, cream, butter, salt), roasted peanuts.', 'barlow_cm', 1.85, S_INK, lead=1.12)
    T(c, mx, y0 + 6.5 + hh, 'Contient : arachides, lait, soya.', 'barlow_cb', 1.95, S_RED, anchor='lt', maxw=mw)
    T(c, mx, y0 + 9.2 + hh, 'Contains: peanuts, milk, soy.', 'barlow_cb', 1.95, S_RED, anchor='lt', maxw=mw)
    c.rect(mx, y0 + 29.5, mw, 12, fill='#f7e6c6', radius=1)
    dashed(c, [(mx + 0.6, y0 + 30.1), (mx + mw - 0.6, y0 + 30.1), (mx + mw - 0.6, y0 + 40.9), (mx + 0.6, y0 + 40.9), (mx + 0.6, y0 + 30.1)], S_PUR, 0.25, dash=1.0, gap=0.7)
    for i in range(4):
        footprint(c, mx + 4.5 + i * 3.6, y0 + 35.5 + (i % 2) * 1.2, 3.6, 10, S_PUR if i < 3 else S_RED)
    T(c, mx + 19, y0 + 32.6, 'COLLECTIONNEZ LES PISTES!', 'barlow_ck', 2.1, S_RED, anchor='lt', maxw=mw - 20)
    T(c, mx + 19, y0 + 35.4, 'Collect the tracks! 5 wrappers =', 'barlow_cm', 1.75, S_INK, anchor='lt', maxw=mw - 20)
    T(c, mx + 19, y0 + 37.8, '1 free bar · 5 emballages = 1 barre', 'barlow_cm', 1.75, S_INK, anchor='lt', maxw=mw - 20)
    maker_block(c, mx, y0 + 43.5, mw, 'sas', S_INK, size=1.75)
    # nutrition, code, recycling
    nx_, nw = 98, 35
    nh = nutri_lin(c, nx_, y0 + 3, nw, '1 bar (85 g)', '1 barre (85 g)', 420, [
        ('Fat', 'Lipides', '22 g', 29), ('Saturated + Trans', 'saturés + trans', '11 g', 57), ('Carbohydrate', 'Glucides', '49 g', ''),
        ('Fibre', 'Fibres', '2 g', 7), ('Sugars', 'Sucres', '38 g', 38), ('Protein', 'Protéines', '7 g', ''),
        ('Cholesterol', 'Cholestérol', '10 mg', ''), ('Sodium', 'Sodium', '150 mg', 7), ('Potassium', 'Potassium', '300 mg', 6),
        ('Calcium', 'Calcium', '100 mg', 8), ('Iron', 'Fer', '1 mg', 6)], color=S_INK, fs=1.65)
    by = y0 + 4 + nh + 1.5
    c.barcode(nx_ + 1, by, 21, 53 - (by - y0) - 1, digits='06742911085')
    mobius(c, nx_ + 28, by + 4, 3.0, S_PUR)
    T(c, nx_ + 28, by + 9.5, 'Papier', 'barlow_cb', 1.7, S_PUR)
    T(c, nx_ + 28, by + 11.6, 'Paper', 'barlow_cb', 1.7, S_PUR)
    # ---------------------------------------------------------------- bottom edge (122..134)
    c.rect(0, 122, SB, 12, fill=S_DK)
    c.rect(0, 122.8, SB, 0.4, fill=S_GOLD, ink='gold')
    c.rect(0, 132.8, SB, 0.4, fill=S_GOLD, ink='gold')
    maple_leaf(c, 8, 128, 6, S_RED)
    T(c, 13, 128, 'PRODUIT DU CANADA · PRODUCT OF CANADA', 'barlow_ck', 3.0, S_CREAM, anchor='lm', track=0.25, maxw=70)
    c.rect(SB - 50, 124.3, 46, 7.4, fill='#efe4cc')
    jet(c, SB - 27, 125.0, 'MA/BB 2027 MR 02  L1188', 2.6, anchor='mt', seed=4)
    # print: a coated paper band, a little handled
    c.finish(grain=0.25, mottle=0.3)
    c.wear_edges(amt=0.5, edges='tb', width=1.4)
    for yy in (55, 67, 122):
        c.wear_line([(0, yy), (SB, yy)], width=0.8, amt=0.5)


@piece('sas_foil', 50, 50, bg='#caa24a', sub='foil', k=1.0)
def sas_foil(c: SC):
    """the gold foil under the band, crumpled at the bar's folded ends"""
    grad(c, 0, 0, 50, 50, ['#e6c46a', '#b8892e', '#f0d27a', '#a87c2a'], ink='gold')
    with c.clip(('rect', 0, 0, 50, 50)):
        for i in range(9):
            stripes_diag(c, 0, 0, 50, 50, '#d7b45a', 0.3, 5.5 + i * 0.4, angle=30 + i * 17, ink='gold')
    c.crinkle(amt=1.4, scale=4, lines=30)
    c.scratches(n=30, amt=0.6, length=6)


# ================================================================================================== HODAG
HL, HW, HT, HF, HC = 230, 24, 13, 8, 16     # length, front/back width, side thickness, fin, end crimp
H_ORG, H_BLK, H_RED, H_CREAM, H_KRAFT, H_YEL = '#ff5a0a', '#141010', '#c3161c', '#fff0d8', '#c9a47a', '#ffc21a'
H_ROWS = {'front': 0, 'side1': HW, 'back': HW + HT, 'side2': 2 * HW + HT, 'fin': 2 * HW + 2 * HT}


def hodag_logo(c, x, y, size, maxw, anchor='lm', fill=H_CREAM):
    return T(c, x, y, 'HODAG', 'ultra', size, ('v', '#fffaf0', fill), strokes=[(size * 0.12, H_BLK), (size * 0.06, H_YEL)],
             extrude=(size * 0.05, size * 0.1, H_BLK), anchor=anchor, maxw=maxw, skew=-0.12)


def flames_row(c, x, y, w, h, seed=1, outer='#ff8a1a', inner='#ffd84a'):
    rng = _random.Random(seed)
    xx = x
    while xx < x + w:
        hh = h * rng.uniform(0.6, 1.0)
        art.flame(c, xx, y, hh, outer=outer, inner=inner)
        xx += h * rng.uniform(0.28, 0.42)


@piece('hodag_stick', HL, 2 * HW + 2 * HT + HF, bg=H_BLK, sub='film', k=1.4)
def hodag_stick(c: SC):
    x0, x1 = HC, HL - HC
    L = x1 - x0
    # ---------------------------------------------------------------- front
    y = H_ROWS['front']
    grad(c, 0, y, HL, HW, ['#ff7a1a', H_ORG, '#e04000'])
    with c.clip(('rect', 0, y, HL, HW)):
        stripes_diag(c, 0, y, HL, HW, '#ff6c12', 2.0, 3.0, angle=60)
        flames_row(c, 0, y + HW + 1.5, HL, 7, seed=3, outer=H_RED, inner='#ff9a1a')
    # the hodag vignette in a cream cartouche
    c.ellipse(x0 + 21, y + HW / 2, 19.5, 11.6, fill=H_BLK)
    c.ellipse(x0 + 21, y + HW / 2, 18.3, 10.6, fill=H_YEL)
    hod = sub_img('snk_hodag', (0.42, 0.36, 0.86, 0.8))
    with c.clip(('ellipse', x0 + 21, y + HW / 2, 17.3, 9.8)):
        c.rect(x0, y, 44, HW, fill='#f7e8c8')
        plate(c, hod, x0 + 3.7, y + 2.2, 34.6, 19.6, ink='#1c120c', paper='#f7e8c8', lo=0.3, hi=0.8,
              tint=[('#e7a070', [(0.15, 0.25), (0.6, 0.12), (0.95, 0.3), (0.9, 0.85), (0.15, 0.95)], 0.03)])
    hodag_logo(c, x0 + 45, y + HW / 2 - 2.0, 16, 60)
    c.rect(x0 + 45, y + HW - 5.2, 60, 4.0, fill=H_BLK, radius=2.0)
    T(c, x0 + 75, y + HW - 3.2, 'LE BÂTON QUI MORD · THE STICK THAT BITES', 'barlow_ck', 2.6, H_YEL, track=0.3, maxw=57)
    # flavour, script
    T(c, x0 + 128, y + 7.2, 'Fumé à l\'érable', 'smokum', 6.6, H_CREAM, strokes=[(0.6, H_BLK)], maxw=40)
    T(c, x0 + 128, y + 14.2, 'Maple smoked', 'smokum', 5.4, H_YEL, strokes=[(0.55, H_BLK)], maxw=38)
    T(c, x0 + 128, y + 19.8, 'BÂTON DE PEPPERONI · PEPPERONI STICK', 'barlow_ck', 2.0, H_BLK, maxw=42, track=0.1)
    # the window onto the stick
    wx, ww = x0 + 151, 25
    c.rect(wx - 0.8, y + 2.2, ww + 1.6, HW - 4.4, fill=H_BLK, radius=3.2)
    with c.clip(('rect', wx, y + 3, ww, HW - 6, 2.6)):
        pepperoni(c, wx, y + 3, ww, HW - 6)
    T(c, wx + ww / 2, y + HW - 1.2, 'VOYEZ LE BÂTON · SEE THE STICK', 'barlow_cb', 1.45, H_BLK, maxw=ww + 2)
    # heat flash, weight
    burst(c, x1 - 11, y + HW / 2, 10.5, 12, H_BLK, inner=0.78, rot=0.2)
    burst(c, x1 - 11, y + HW / 2, 9.6, 12, H_RED, inner=0.78, rot=0.2)
    T(c, x1 - 11, y + HW / 2 - 3, 'EXTRA', 'barlow_ck', 3.0, H_YEL, rot=-8)
    T(c, x1 - 11, y + HW / 2 + 0.4, 'FORT!', 'barlow_ck', 3.6, H_CREAM, rot=-8)
    T(c, x1 - 11, y + HW / 2 + 4.2, 'HOT!', 'barlow_ck', 3.0, H_YEL, rot=-8)
    c.rect(x0 + 1, y + 16.2, 12.5, 6.6, fill=H_BLK, radius=1.2)
    T(c, x0 + 7.25, y + 18.6, '50 g', 'barlow_ck', 3.6, H_CREAM)
    T(c, x0 + 7.25, y + 21.4, 'NET', 'barlow_ck', 1.5, H_YEL, track=0.2)
    # ---------------------------------------------------------------- side 1: the running brand line
    y = H_ROWS['side1']
    c.rect(0, y, HL, HT, fill=H_BLK)
    c.rect(0, y + 0.6, HL, 0.5, fill=H_ORG)
    c.rect(0, y + HT - 1.1, HL, 0.5, fill=H_ORG)
    T(c, x0 + L / 2, y + HT / 2, 'FUMOIR GAGNON & FILS  ·  LAC-KETTLE, ONT.  ·  FUMÉ AU BOIS D\'ÉRABLE  ·  SMOKED OVER MAPLE WOOD',
      'barlow_ck', 3.7, H_ORG, track=0.35, maxw=L - 6)
    # ---------------------------------------------------------------- back: the facts, on kraft
    y = H_ROWS['back']
    c.rect(0, y, HL, HW, fill=H_KRAFT)
    with c.clip(('rect', 0, y, HL, HW)):
        halftone(c, 0, y, HL, HW, '#b8916a', cell=1.6, angle=10, fn=lambda u, v: 0.5)
    nutri_lin(c, x0 + 1, y + 1.2, 62, '1 stick (50 g)', '1 bâton (50 g)', 230, [
        ('Fat', 'Lipides', '19 g', 25), ('Saturated + Trans', 'saturés + trans', '7 g', 35), ('Carbohydrate', 'Glucides', '2 g', ''),
        ('Sugars', 'Sucres', '1 g', 1), ('Protein', 'Protéines', '13 g', ''), ('Sodium', 'Sodium', '880 mg', 38),
        ('Iron', 'Fer', '1.5 mg', 8)], color=H_BLK, fs=1.5)
    para(c, x0 + 66, y + 1.6, 66, 'INGRÉDIENTS : porc, bœuf, sel, épices, sirop d\'érable, ail, piment, culture bactérienne, nitrite de sodium, fumée d\'érable. '
         'INGREDIENTS: pork, beef, salt, spices, maple syrup, garlic, chili, bacterial culture, sodium nitrite, maple smoke.', 'barlow_cm', 1.75, H_BLK, lead=1.12)
    T(c, x0 + 66, y + 15.6, 'Garder au frais. Réfrigérer après ouverture. Keep cool. Refrigerate after opening.', 'barlow_cb', 1.75, H_RED, anchor='lt', maxw=66)
    T(c, x0 + 66, y + 18.6, 'Inspecté Canada · Canada Inspected  Établ. 1288', 'barlow_cb', 1.75, H_BLK, anchor='lt', maxw=66)
    c.ellipse(x0 + 141, y + HW / 2, 8.2, 6.0, fill=H_BLK)
    c.ellipse(x0 + 141, y + HW / 2, 7.5, 5.3, fill=H_CREAM)
    maple_leaf(c, x0 + 141, y + HW / 2 - 1.6, 4.2, H_RED)
    T(c, x0 + 141, y + HW / 2 + 1.8, 'CANADA', 'barlow_ck', 1.7, H_BLK)
    T(c, x0 + 141, y + HW / 2 + 3.6, '1288', 'barlow_ck', 1.5, H_BLK)
    c.barcode(x0 + 151, y + 1.5, 29, HW - 3, digits='06742917050')
    maker_block(c, x0 + 182, y + 2.5, 16, 'hod', H_BLK, size=1.25)
    T(c, x0 + 190, y + 9, 'Fumé depuis', 'barlow_cb', 1.6, H_BLK)
    T(c, x0 + 190, y + 13, '1957', 'ultra', 4.0, H_RED)
    jet(c, x0 + 190, y + 17.0, 'BB 27 FE 09', 2.2, anchor='mt', seed=8)
    # ---------------------------------------------------------------- side 2: the heat meter and the legend
    y = H_ROWS['side2']
    c.rect(0, y, HL, HT, fill=H_ORG)
    with c.clip(('rect', 0, y, HL, HT)):
        stripes_diag(c, 0, y, HL, HT, '#ff6c12', 1.4, 2.4, angle=-60)
    T(c, x0 + 3, y + HT / 2, 'PIQUANT · HEAT', 'barlow_ck', 3.3, H_BLK, anchor='lm', track=0.3)
    for i in range(5):
        chili(c, x0 + 36 + i * 9, y + HT / 2, 8, -20, fill=H_RED if i < 4 else '#7a2a18')
    T(c, x0 + 82, y + HT / 2 - 2.2, 'Le Hodag mange du bacon de dos. Il en mangerait de celui-ci.', 'barlow_cb', 2.4, H_BLK, anchor='lm', maxw=110)
    T(c, x0 + 82, y + HT / 2 + 2.2, 'The Hodag eats back bacon. It would eat this too.', 'barlow_cm', 2.4, H_BLK, anchor='lm', maxw=110)
    # ---------------------------------------------------------------- fin (folded flat along the back)
    y = H_ROWS['fin']
    c.rect(0, y, HL, HF, fill='#2a2220')
    c.rect(0, y + 1.0, HL, 0.6, fill=H_ORG)
    crimp_overlay(c, 0, y, HL, HF, pitch=1.0, amt=0.2, vertical=True)
    # ---------------------------------------------------------------- the crimped end seals (printed film, pinched flat)
    HH = 2 * HW + 2 * HT + HF
    for ex in (0, HL - 9):
        crimp_overlay(c, ex, 0, 9, HH, pitch=0.9, amt=0.28, vertical=False)
        c.rect(ex + (0 if ex == 0 else 8.4), 0, 0.6, HH, fill='#2a1a14')
    c.finish(grain=0.2, mottle=0.25)
    c.crinkle(amt=0.6, scale=5, lines=18)
    film_gloss(c)


# ================================================================================================== SQUONK
QW, QH, QD = 62, 95, 24
Q_SKY, Q_LIL, Q_BLUE, Q_NAVY, Q_PINK, Q_YEL, Q_WH = '#a9dcff', '#c9b4ff', '#3550d0', '#17195c', '#ff5fa8', '#ffe347', '#ffffff'
SQ_BOX = (0.27, 0.42, 0.66, 0.86)   # the squonk in Du Bois's plate


def squonk_logo(c, cx, y, s=1.0, maxw=58):
    T(c, cx, y - 1.6 * s, 'LARMES DE', 'chewy', 6.4 * s, Q_PINK, strokes=[(1.3 * s, Q_NAVY), (0.7 * s, Q_WH)], maxw=maxw * 0.7, track=0.3 * s)
    T(c, cx, y + 11 * s, 'SQUONK', 'mochiy', 14.5 * s, ('v', Q_WH, '#dff0ff'), strokes=[(2.4 * s, Q_PINK), (1.4 * s, Q_NAVY)],
      extrude=(0.3 * s, 1.6 * s, Q_NAVY), warp=('wave', 1.2 * s, 1.0), maxw=maxw, shine=('#ffffff', 0.5))
    T(c, cx, y + 21.5 * s, 'SQUONK TEARS', 'chewy', 6.0 * s, Q_NAVY, strokes=[(0.9 * s, Q_WH)], maxw=maxw * 0.8, track=0.4 * s)


def squonk_ground(c, x, y, w, h, cx=None, cy=None):
    grad(c, x, y, w, h, [Q_SKY, '#bfe6ff', Q_LIL])
    with c.clip(('rect', x, y, w, h)):
        rays(c, cx if cx is not None else x + w / 2, cy if cy is not None else y + h * 0.6, max(w, h) * 1.2, 18, '#d8f0ff', rot=0.12)
        halftone(c, x, y, w, h, '#ffffff', cell=3.4, angle=30, fn=lambda u, v: 0.35 + 0.3 * v)
        rng = _random.Random(int(x * 7 + y))
        for _ in range(int(w * h / 260)):
            sparkle(c, x + rng.random() * w, y + rng.random() * h, rng.uniform(0.8, 1.8), rng.choice([Q_WH, Q_YEL, Q_PINK]))


@piece('squonk_box', 2 * QW + 2 * QD, QD + QH + QD, bg=Q_WH, sub='coated', k=1.6)
def squonk_box(c: SC):
    y0 = QD
    # ---------------------------------------------------------------- front
    squonk_ground(c, 0, y0, QW, QH, cx=31, cy=y0 + 58)
    c.rect(3, y0 + 2.2, 41, 4.6, fill=Q_NAVY, radius=2.3)
    T(c, 23.5, y0 + 4.5, 'CONFISERIE BORÉALE · KETTLE LAKE', 'barlow_ck', 2.3, Q_WH, track=0.2, maxw=37)
    squonk_logo(c, QW / 2, y0 + 13.5, 1.0, 58)
    # the squonk in its cloud, crying
    cx, cy = 30, y0 + 58
    for dx, dy, rr in [(-16, 2, 11), (-7, -7, 12), (6, -8, 12), (16, 0, 11), (10, 9, 10), (-9, 9, 10), (0, 3, 14)]:
        c.ellipse(cx + dx, cy + dy + 0.8, rr + 1.4, rr + 1.4, fill=Q_NAVY)
    for dx, dy, rr in [(-16, 2, 11), (-7, -7, 12), (6, -8, 12), (16, 0, 11), (10, 9, 10), (-9, 9, 10), (0, 3, 14)]:
        c.ellipse(cx + dx, cy + dy, rr + 0.6, rr + 0.6, fill=Q_WH)
    sq = sub_img('snk_squonk', SQ_BOX)
    with c.clip(('ellipse', cx, cy + 1, 23, 15.5)):
        plate(c, sq, cx - 24, cy - 15, 48, 32, ink='#1c1e48', paper='#ffffff', lo=0.3, hi=0.82,
              tint=[('#cdb8ff', [(0.25, 0.25), (0.55, 0.2), (0.8, 0.35), (0.78, 0.75), (0.3, 0.8)], 0.04),
                    ('#ffd2e4', [(0.1, 0.3), (0.35, 0.28), (0.4, 0.6), (0.12, 0.62)], 0.04)])
    for (tx, ty, tr) in [(8, y0 + 66, 1.5), (4.5, y0 + 72, 1.7), (53, y0 + 64, 1.6), (57, y0 + 70.5, 1.3)]:
        teardrop(c, tx, ty, tr + 0.4, Q_NAVY)
        teardrop(c, tx, ty, tr, '#5fb4ff', hi=Q_WH)
    # the speech bubble
    c.ellipse(49, y0 + 42.5, 9, 5.2, fill=Q_NAVY)
    c.ellipse(49, y0 + 42.5, 8.3, 4.6, fill=Q_WH)
    c.poly([(44, y0 + 45.5), (41.5, y0 + 49.5), (46.5, y0 + 46.4)], fill=Q_WH)
    T(c, 49, y0 + 42.5, 'Snif! Snif!', 'chewy', 3.6, Q_BLUE, maxw=15, rot=-6)
    # the candies and the blueberries
    ribbon(c, -4, y0 + 80, QW + 4, y0 + 75, 7.2, Q_PINK, fold=False)
    T(c, QW / 2 - 3, y0 + 77.9, 'BLEUETS SAUVAGES · WILD BLUEBERRY', 'barlow_ck', 3.0, Q_WH, rot=-4.6, maxw=QW - 18, track=0.1)
    place(c, src_img('snk_berries'), 35, y0 + 82.8, 25, 8.6, fit='cover', focus=(0.5, 0.6), mask=('round', 2.5), sticker=[(1.0, Q_NAVY), (0.6, Q_WH)])
    for (px, py, pr, col) in [(7, y0 + 87, 3.6, '#3b46b8'), (15, y0 + 88.2, 3.3, '#5a3fb8'), (23.5, y0 + 87, 3.5, '#2f5fd0'), (11.5, y0 + 83.6, 2.9, '#7a4ad8')]:
        candy_drop(c, px, py, pr, base=col)
    # weight and description
    burst(c, 53.5, y0 + 8.2, 8.0, 13, Q_NAVY, inner=0.75, rot=0.25)
    burst(c, 53.5, y0 + 8.2, 7.3, 13, Q_YEL, inner=0.75, rot=0.25)
    T(c, 53.5, y0 + 6.6, 'SÛRES!', 'chewy', 3.4, Q_PINK, rot=-12, strokes=[(0.45, Q_NAVY)])
    T(c, 53.5, y0 + 10.2, 'SOUR!', 'chewy', 3.2, Q_NAVY, rot=-12)
    c.rect(2.0, y0 + 39.5, 12.5, 8.2, fill=Q_NAVY, radius=1.5)
    T(c, 8.25, y0 + 42.6, '45 g', 'barlow_ck', 4.6, Q_WH)
    T(c, 8.25, y0 + 45.9, 'NET', 'barlow_ck', 1.7, Q_YEL, track=0.2)
    c.rect(0, y0 + QH - 4.2, QW, 4.2, fill=Q_NAVY)
    T(c, QW / 2, y0 + QH - 2.1, 'BONBONS DURS SURETS · SOUR HARD CANDIES', 'barlow_ck', 2.3, Q_WH, maxw=QW - 4, track=0.15)
    # ---------------------------------------------------------------- right side: the vertical logo and the sour-o-meter
    x = QW
    squonk_ground(c, x, y0, QD, QH)
    T(c, x + QD / 2, y0 + 30, 'SQUONK', 'mochiy', 10, Q_WH, strokes=[(1.6, Q_PINK), (0.9, Q_NAVY)], rot=90, maxw=56)
    c.rect(x + 2, y0 + 58, QD - 4, 35, fill=Q_WH, radius=2)
    c.rect(x + 2, y0 + 58, QD - 4, 35, outline=Q_NAVY, width=0.4, radius=2)
    T(c, x + QD / 2, y0 + 61, 'ACIDITÉ', 'barlow_ck', 2.6, Q_NAVY, track=0.2, maxw=QD - 6)
    T(c, x + QD / 2, y0 + 64, 'SOUR-O-METER', 'barlow_ck', 1.9, Q_PINK, track=0.1, maxw=QD - 6)
    for i in range(5):
        yy = y0 + 89 - i * 5.2
        teardrop(c, x + 8, yy, 1.6, '#5fb4ff' if i < 4 else '#ff3c8a', hi=Q_WH)
        c.rect(x + 11, yy - 1.0, 3 + i * 1.6, 2.0, fill=Q_BLUE if i < 4 else Q_PINK, radius=0.6)
    # ---------------------------------------------------------------- back: the legend and a maze
    x = QW + QD
    c.rect(x, y0, QW, QH, fill='#f4f8ff')
    with c.clip(('rect', x, y0, QW, QH)):
        halftone(c, x, y0, QW, QH, '#dde9ff', cell=2.6, angle=30, fn=lambda u, v: 0.5)
    c.rect(x, y0, QW, 13, fill=Q_BLUE)
    T(c, x + QW / 2, y0 + 4.6, 'QU\'EST-CE QU\'UN SQUONK?', 'chewy', 4.4, Q_YEL, maxw=QW - 6)
    T(c, x + QW / 2, y0 + 9.6, 'WHAT IS A SQUONK?', 'chewy', 3.8, Q_WH, maxw=QW - 6)
    plate(c, src_img('snk_squonk'), x + 3, y0 + 15, 24, 16, ink='#1c1e48', paper='#fffaf0',
          tint=[('#cdb8ff', [(u * 0.39 + 0.27, v * 0.44 + 0.42) for u, v in [(0.25, 0.25), (0.55, 0.2), (0.8, 0.35), (0.78, 0.75), (0.3, 0.8)]], 0.01)],
          focus=(0.45, 0.65))
    c.rect(x + 3, y0 + 15, 24, 16, outline=Q_NAVY, width=0.35)
    para(c, x + 29, y0 + 15, 30, "Le squonk est si laid qu'il pleure sans arrêt. Attrapé, il fond en larmes, pour de vrai : il ne reste qu'une flaque.",
         'barlow_cm', 1.9, Q_NAVY, lead=1.12)
    para(c, x + 3, y0 + 32.5, QW - 6, "The squonk is so ugly it never stops crying. Catch one and it dissolves into a puddle of tears. Ours taste of wild blueberries.",
         'barlow_cm', 1.9, '#4a3a9a', lead=1.12)
    c.rect(x + 3, y0 + 40, QW - 6, 34, fill=Q_WH, radius=1.6)
    c.rect(x + 3, y0 + 40, QW - 6, 34, outline=Q_PINK, width=0.4, radius=1.6)
    T(c, x + QW / 2, y0 + 42.6, 'AIDE LE SQUONK À TROUVER LES BLEUETS!', 'barlow_ck', 2.2, Q_PINK, maxw=QW - 8)
    T(c, x + QW / 2, y0 + 45.2, 'Help the squonk find the blueberries!', 'barlow_cb', 2.0, Q_NAVY, maxw=QW - 8)
    maze(c, x + 9, y0 + 47.5, QW - 18, 24, 13, 7, Q_NAVY, width=0.45, seed=11)
    teardrop(c, x + 9 + (QW - 18) / 26, y0 + 46.0, 0.9, '#5fb4ff')
    for k in range(3):
        art.berry(c, x + QW - 9 - (QW - 18) / 26 + (k - 1) * 1.6, y0 + 73.2 + (k % 2) * 0.6, 0.85)
    c.rect(x + 3, y0 + 76, QW - 6, 17, fill=Q_WH, radius=1.6)
    c.barcode(x + 5, y0 + 77.5, 19, 14, digits='06742914045')
    maker_block(c, x + 26, y0 + 78, QW - 30, 'sqk', Q_NAVY, size=1.55)
    maple_leaf(c, x + 29, y0 + 88.5, 3.6, '#d8261d')
    T(c, x + 32, y0 + 88.5, 'Produit du Canada · Product of Canada', 'barlow_cb', 1.8, Q_NAVY, anchor='lm', maxw=QW - 37)
    # ---------------------------------------------------------------- left side: nutrition and ingredients
    x = 2 * QW + QD
    c.rect(x, y0, QD, QH, fill='#f4f8ff')
    nh = nutri_lin(c, x + 1.2, y0 + 1.5, QD - 2.4, '6 drops (15 g)', '6 bonbons (15 g)', 60, [
        ('Fat', 'Lipides', '0 g', 0), ('Carbohydrate', 'Glucides', '15 g', ''), ('Sugars', 'Sucres', '11 g', 11),
        ('Protein', 'Protéines', '0 g', ''), ('Sodium', 'Sodium', '5 mg', 0)], color=Q_NAVY, fs=1.45)
    yy = y0 + 3 + nh
    yy += para(c, x + 1.5, yy, QD - 3, 'INGRÉDIENTS : sucre, sirop de glucose, acide malique, jus de bleuet sauvage concentré, arôme naturel, '
               'couleur (jus de carotte noire, spiruline).', 'barlow_cm', 1.5, Q_NAVY, lead=1.12)
    yy += 0.8
    yy += para(c, x + 1.5, yy, QD - 3, 'INGREDIENTS: sugar, glucose syrup, malic acid, concentrated wild blueberry juice, natural flavour, '
               'colour (black carrot juice, spirulina).', 'barlow_cm', 1.5, Q_NAVY, lead=1.12)
    yy += 1.0
    para(c, x + 1.5, yy, QD - 3, 'Attention : les bonbons durs peuvent étouffer les jeunes enfants. Caution: hard candy is a choking hazard for small children.',
         'barlow_cb', 1.5, '#c2185b', lead=1.12)
    # ---------------------------------------------------------------- top flap: open here
    squonk_ground(c, 0, 0, QW, QD)
    with c.clip(('rect', 0, 0, QW, QD)):
        place(c, paper_cut(src_img('snk_blossom')), 36, -4, 30, 32, fit='contain', ink='ink', opacity=0.95)
    c.rect(4, 4, 34, 16, fill=Q_WH, radius=8)
    dashed(c, [(4 + 8 + 8 * math.cos(a / 12 * math.pi + math.pi / 2), 12 + 8 * math.sin(a / 12 * math.pi + math.pi / 2)) for a in range(13)] +
           [(30 + 8 * math.cos(a / 12 * math.pi - math.pi / 2), 12 + 8 * math.sin(a / 12 * math.pi - math.pi / 2)) for a in range(13)] + [(12, 20)],
           Q_PINK, 0.35, dash=1.0, gap=0.8)
    T(c, 21, 10.2, 'OUVRIR ICI', 'chewy', 4.2, Q_PINK)
    T(c, 21, 14.6, 'OPEN HERE', 'chewy', 3.4, Q_NAVY)
    price_tag(c, 50, 17.5, '$2.00', w=15, h=7.5, rot=-6)
    # ---------------------------------------------------------------- bottom flap: codes
    c.rect(0, y0 + QH, QW, QD, fill='#f4f8ff')
    c.rect(4, y0 + QH + 4, 30, 9, fill=Q_WH)
    jet(c, 19, y0 + QH + 5, 'MA/BB 2028 JN 30', 2.6, anchor='mt', seed=12)
    jet(c, 19, y0 + QH + 8.6, 'L0417 09:52', 2.6, anchor='mt', seed=13)
    mobius(c, 44, y0 + QH + 9, 4.4, Q_NAVY)
    T(c, 44, y0 + QH + 16.4, 'Carton recyclable', 'barlow_cb', 1.9, Q_NAVY)
    T(c, 44, y0 + QH + 18.8, 'Recyclable carton', 'barlow_cb', 1.9, Q_NAVY)
    T(c, 19, y0 + QH + 17.5, 'FABRIQUÉ AU CANADA · MADE IN CANADA', 'barlow_ck', 1.7, Q_NAVY, maxw=28)
    # print and handling
    c.finish(grain=0.22, mottle=0.25)
    c.wear_edges(amt=0.35, edges='tblr', width=1.0)
    for xx in (QW, QW + QD, 2 * QW + QD):
        c.wear_line([(xx, y0), (xx, y0 + QH)], width=0.7, amt=0.6)
    for yy in (y0, y0 + QH):
        c.wear_line([(0, yy), (QW, yy)], width=0.7, amt=0.6)


# ================================================================================================== BRUMES
BR_W, BR_H = 2 * math.pi * 33.2, 92
B_NAVY, B_TEAL, B_CREAM, B_AMB, B_PINK, B_GOLD, B_RED = '#14284a', '#1f6f7a', '#fff4dc', '#d8862a', '#f3b2a0', '#e0b050', '#b8262a'


def fog(w, h, seed=1, scale=14):
    """a soft white mist (RGBA): blurred noise, banded"""
    rs = np.random.RandomState(seed)
    a = rs.rand(max(2, h // scale), max(2, w // scale))
    im = Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(scale * 0.6))
    v = np.linspace(0, 1, h)[:, None]
    band = np.exp(-((v - 0.5) / 0.28) ** 2)
    al = np.clip(np.asarray(im).astype(np.float32) / 255 * 1.4 - 0.2, 0, 1) * band
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = 255
    out[..., 3] = (al * 255).astype(np.uint8)
    return Image.fromarray(out)


def brumes_logo(c, cx, cy, size, maxw):
    T(c, cx, cy - size * 0.78, 'LAC-DES-', 'bungee_inline', size * 0.26, B_CREAM, track=size * 0.04, strokes=[(size * 0.04, B_NAVY)], maxw=maxw * 0.5)
    T(c, cx, cy, 'Brumes', 'lobster', size, ('v', '#fffaf0', '#ffe2b0'), strokes=[(size * 0.1, B_NAVY), (size * 0.05, B_GOLD)],
      extrude=(size * 0.02, size * 0.08, B_NAVY), maxw=maxw, shine=('#ffffff', 0.4))


@piece('brumes_body', BR_W, BR_H, bg='#c9ccd0', sub='tin_lacq', k=1.4)
def brumes_body(c: SC):
    W, H = BR_W, BR_H
    F = W / 2
    # the painting, round the whole can: Vedder's sea serpent on the dunes, a sunset sky over it
    grad(c, 0, 0, W, H, ['#f6c9a8', '#cfe0e6', '#8fb8c4'])
    photo(c, src_img('snk_vedder'), -30, 10, W + 30, 82, sat=1.15, warm=0.6, levels=(0.02, 0.98), focus=(0.5, 0.0))
    # mist off the lake
    place(c, fog(900, 160, seed=3), 0, 36, W, 16, fit='cover', ink='ink', opacity=0.6)
    # bubbles rising up the left of the face
    rng = _random.Random(5)
    for _ in range(40):
        bx, by = F - 44 + rng.gauss(0, 7), 20 + rng.random() * 62
        br = rng.uniform(0.4, 1.6)
        c.ellipse(bx, by, br, br, outline='#ffffff', width=0.25)
        c.ellipse(bx - br * 0.35, by - br * 0.35, br * 0.25, br * 0.25, fill='#ffffff')
    # the logo
    brumes_logo(c, F, 32, 20, 70)
    ribbon(c, F - 37, 43, F + 37, 43, 7.6, B_RED, shade='#6a1014', tail=6)
    T(c, F, 43.1, 'CRÈME SODA À L\'ÉRABLE', 'barlow_ck', 4.6, B_CREAM, track=0.35, maxw=68)
    T(c, F, 50.2, 'MAPLE CREAM SODA', 'bungee_inline', 4.2, B_CREAM, strokes=[(0.7, B_NAVY)], track=0.3, maxw=66)
    # the Nessie callout, pointing at the serpent in the painting
    c.ellipse(F + 47, 20.5, 14, 7.2, fill=B_NAVY)
    c.ellipse(F + 47, 20.5, 13.2, 6.5, fill=B_CREAM)
    T(c, F + 47, 18.4, 'Avez-vous vu Nessie?', 'lobster', 3.2, B_NAVY, maxw=23)
    T(c, F + 47, 23.0, 'SEEN NESSIE?', 'barlow_ck', 2.7, B_RED, maxw=22, track=0.3)
    c.line([(F + 49, 27.8), (F + 48, 40), (F + 42, 53)], B_CREAM, 0.7)
    c.poly([(F + 40.4, 56.4), (F + 40.4, 52.2), (F + 43.8, 54.0)], fill=B_CREAM)
    # the real-syrup seal and the volume
    cx, cy = F + 34, 73
    scallop_badge(c, cx, cy, 10.5, 16, B_NAVY, depth=0.07)
    scallop_badge(c, cx, cy, 9.6, 16, B_GOLD, depth=0.07)
    c.ellipse(cx, cy, 7.6, 7.6, fill=B_NAVY)
    maple_leaf(c, cx, cy - 2.6, 4.6, B_RED)
    T(c, cx, cy + 1.6, 'VRAI SIROP', 'barlow_ck', 2.0, B_CREAM, maxw=13)
    T(c, cx, cy + 3.9, 'REAL SYRUP', 'barlow_ck', 1.8, B_GOLD, maxw=13)
    arc(c, cx, cy, 8.5, 'FAIT AVEC · MADE WITH', 'barlow_ck', 1.3, B_NAVY, start=-90)
    c.rect(F - 46, 67, 22, 12, fill=B_NAVY, radius=2)
    T(c, F - 35, 71.6, '355 mL', 'barlow_ck', 6.2, B_CREAM, maxw=19)
    T(c, F - 35, 76.4, '12 fl oz US', 'barlow_cb', 2.0, B_GOLD, maxw=19)
    T(c, F - 1, 81.5, 'Pétillante · fraîche · faite au bord du lac', 'lobster', 3.8, B_CREAM, strokes=[(0.6, B_NAVY)], maxw=52)
    # ---------------------------------------------------------------- back (the seam is at x = 0 = W): the facts on a cream panel
    for (px, pw) in ((W - 42, 42), (0, 43)):
        c.rect(px, 12, pw, 74, fill=B_CREAM)
    c.rect(W - 42, 12, 0.5, 74, fill=B_NAVY)
    c.rect(42.5, 12, 0.5, 74, fill=B_NAVY)
    nutri(c, W - 40, 14, 38, '1 can (355 mL)', '1 canette (355 mL)', 180, [
        ('Fat', 'Lipides', '0 g', 0), ('Carbohydrate', 'Glucides', '46 g', ''), ('  Sugars', 'Sucres', '45 g', 45),
        ('Protein', 'Protéines', '0 g', ''), ('Sodium', 'Sodium', '45 mg', 2), ('Potassium', 'Potassium', '10 mg', 0),
        ('Calcium', 'Calcium', '10 mg', 1)], color=B_NAVY, bg='#ffffff', fs=2.3)
    yy = 15
    T(c, 3, yy, 'BREUVAGES DU LAC-DES-BRUMES', 'barlow_ck', 2.6, B_RED, anchor='lt', maxw=38, track=0.1)
    yy += 4
    yy += para(c, 3, yy, 38, 'INGRÉDIENTS : eau gazéifiée, sucre, sirop d\'érable, couleur caramel, acide citrique, benzoate de sodium, arômes naturels et artificiels (vanille).',
               'barlow_cm', 1.95, B_NAVY, lead=1.12)
    yy += 0.8
    yy += para(c, 3, yy, 38, 'INGREDIENTS: carbonated water, sugar, maple syrup, caramel colour, citric acid, sodium benzoate, natural and artificial flavour (vanilla).',
               'barlow_cm', 1.95, B_NAVY, lead=1.12)
    yy += 1.2
    yy += para(c, 3, yy, 38, "Les soirs de brume, au quai des Brumes, on voit des bosses noires sur l'eau. Les vieux disent que c'est Nessie. Nous, on dit : santé!",
               'barlow_cm', 1.95, '#5a2a2a', lead=1.12)
    yy += para(c, 3, yy + 0.6, 38, "On misty nights at the Brumes wharf, black humps rise on the water. The old-timers say Nessie. We say: cheers!",
               'barlow_cm', 1.95, '#5a2a2a', lead=1.12)
    c.barcode(2.5, 66, 19, 16, digits='06742918355')
    c.rect(23, 66, 18, 16, fill='#ffffff')
    c.rect(23, 66, 18, 16, outline=B_NAVY, width=0.3)
    T(c, 32, 69, 'CONSIGNÉE', 'barlow_ck', 2.4, B_NAVY, maxw=16)
    T(c, 32, 72.2, 'QUÉBEC 10¢', 'barlow_ck', 2.4, B_NAVY, maxw=16)
    T(c, 32, 75.4, 'REFUND N.S. N.B. 10¢', 'barlow_cb', 1.45, B_NAVY, maxw=16)
    mobius(c, 27, 79.3, 1.6, B_NAVY)
    T(c, 29.4, 79.3, 'Recyclez-moi', 'barlow_cb', 1.4, B_NAVY, anchor='lm', maxw=10.5)
    maker_block(c, W - 40, 77.5, 38, 'brm', B_NAVY, size=1.45)
    # ---------------------------------------------------------------- the metal bands top and bottom (bare aluminium, printed rules)
    for (yb, hb) in ((0, 12), (86, 6)):
        c.rect(0, yb, W, hb, fill='#d4d7db', ink='silver')
    c.rect(0, 10.6, W, 1.4, fill=B_NAVY)
    c.rect(0, 9.6, W, 0.5, fill=B_RED)
    c.rect(0, 86, W, 1.2, fill=B_NAVY)
    for k in range(3):
        xx = F - W / 3 + k * W / 3
        T(c, xx, 5.4, 'CRÈME SODA À L\'ÉRABLE  ·  MAPLE CREAM SODA', 'barlow_ck', 3.4, B_NAVY, track=0.3, maxw=W / 3 - 8)
    T(c, F, 89.4, 'BREUVAGES DU LAC-DES-BRUMES · GROSNEZ (ONTARIO) · DEPUIS 1931', 'barlow_cb', 2.2, B_NAVY, track=0.3, maxw=W - 20)
    c.finish(grain=0.12, mottle=0.18)
    c.scratches(n=26, amt=0.5, length=7)
    c.wear_edges(amt=0.4, edges='tb', width=1.2)


@piece('brumes_lid', 66, 132, bg='#cfd2d6', sub='tin', k=1.4)
def brumes_lid(c: SC):
    """the can's ends in plan, 66 mm across: the lid (top square) and the domed bottom (lower square)"""
    for oy in (0, 66):
        cx, cy = 33, oy + 33
        radial(c, cx, cy, 34, '#e9ecef', '#b7bcc2', ink='silver', power=0.8)
        rng = _random.Random(oy + 3)
        for k in range(160):      # spun-metal hairlines
            r = rng.uniform(2, 33)
            c.ellipse(cx, cy, r, r, outline=rng.choice(['#c4c8cd', '#e2e5e8']), width=0.08, ink='silver')
    # ---- the lid: chime, countersink, panel rings, the stay-on tab
    cx, cy = 33, 33
    for r, col, w, e in [(27.0, '#f4f6f8', 0.9, 0.6), (26.0, '#8c9298', 0.5, -0.5), (25.2, '#a8aeb4', 0.4, -0.3), (22.5, '#c0c5ca', 0.35, 0.25), (19.5, '#c0c5ca', 0.3, 0.2)]:
        c.ellipse(cx, cy, r, r, outline=col, width=w, ink='silver', emboss=e)
    arc(c, cx, cy, 23.6, 'CONSIGNÉE QUÉBEC 10¢', 'barlow_ck', 2.2, '#9aa0a6', start=90, inside=True, track=0.25, ink='silver')
    arc(c, cx, cy, 23.6, 'RECYCLEZ · RECYCLE', 'barlow_ck', 1.9, '#9aa0a6', start=-90, track=0.25, ink='silver')
    # the opening score (the tear panel), toward +y (the front of the can, where you drink)
    pts = [(cx + 6.5 * math.cos(a), cy + 10 + 5.2 * math.sin(a)) for a in [i / 30 * 2 * math.pi for i in range(31)]]
    c.line(pts, '#8e949a', 0.35, ink='silver', emboss=-0.4)
    # the tab: a rounded plate with a finger hole, riveted at the centre
    tab = [(cx - 4.2, cy - 12.5), (cx + 4.2, cy - 12.5), (cx + 5.0, cy - 8), (cx + 4.6, cy + 6.5), (cx + 3.2, cy + 8.5),
           (cx - 3.2, cy + 8.5), (cx - 4.6, cy + 6.5), (cx - 5.0, cy - 8)]
    c.poly([(x + 0.4, y + 0.6) for x, y in tab], fill='#7d838a', ink='silver')
    c.poly(tab, fill='#dfe3e7', ink='silver', emboss=0.6)
    c.ellipse(cx, cy - 7.8, 3.3, 3.0, fill='#6d737a', ink='silver', emboss=-0.8)
    c.ellipse(cx, cy - 7.8, 2.6, 2.3, fill='#3a3f44', ink='silver')
    c.ellipse(cx, cy + 0.8, 1.6, 1.6, fill='#b9bec4', ink='silver', emboss=0.9)
    c.rect(cx - 3.4, cy + 4.8, 6.8, 0.25, fill='#a2a8ae', ink='silver')
    T(c, cx, cy + 15.5, 'OUVRIR · OPEN', 'barlow_cb', 1.4, '#8e949a', ink='silver')
    price_tag(c, cx - 14.5, cy + 3, '$2.00', w=13, h=6.5, rot=80)   # Pruneau's price gun, on the lid
    # ---- the bottom: the dome, its stand ring, the code
    cy = 66 + 33
    for r, col, w, e in [(26.0, '#f2f4f6', 1.2, 0.7), (24.5, '#9aa0a6', 0.5, -0.4), (21.5, '#b0b5bb', 0.4, -0.2)]:
        c.ellipse(cx, cy, r, r, outline=col, width=w, ink='silver', emboss=e)
    arc(c, cx, cy, 19.0, 'ALUMINIUM · CANADA', 'barlow_ck', 1.9, '#9aa0a6', start=-90, track=0.3, ink='silver')
    jet(c, cx, cy - 4, 'BB/MA 2027 AL 03', 2.4, anchor='mt', color='#20242a', seed=21)
    jet(c, cx, cy + 0.2, 'L2 0731 14:07', 2.4, anchor='mt', color='#20242a', seed=22)
    c.finish(grain=0.1, mottle=0.12, fibre=False)
    c.scratches(n=18, amt=0.4, length=5)


# ================================================================================================== the store displays
def price_flash(c, cx, cy, r, price, sub_fr='CHACUN', sub_en='EACH', fill=G_YEL, ink_col='#1a1010', edge='#1a1010'):
    burst(c, cx, cy, r + 0.8, 16, edge, inner=0.8, rot=0.1)
    burst(c, cx, cy, r, 16, fill, inner=0.8, rot=0.1)
    T(c, cx, cy - r * 0.08, price, 'barlow_ck', r * 0.72, ink_col, maxw=r * 1.3)
    T(c, cx, cy + r * 0.42, f'{sub_fr} · {sub_en}', 'barlow_ck', r * 0.17, ink_col, maxw=r * 1.2)


@piece('gum_rack', 300, 110, bg=G_BG, sub='coated', k=0.6)
def gum_rack(c: SC):
    W, H = 300, 110
    grad(c, 0, 0, W, H, [G_BG, '#4a0b2a', '#33071d'])
    with c.clip(('rect', 0, 0, W, H)):
        rays(c, 150, 70, 200, 30, '#741a46', rot=0.05)
        halftone(c, 0, 0, W, H, '#7d1c4b', cell=4.0, angle=20, fn=lambda u, v: abs(u - 0.5) * 1.4)
        chips = seasoned(src_img('snk_chips'))
        pile = chip_pile(W, 76, 112, seed=9)
        photo(c, chips, 0, 72, W, 40, sat=1.15, warm=1.0, mask=('poly', [(x / W, (y - 72) / 40) for x, y in pile]), sticker=[(2.0, G_INK), (1.2, G_YEL)], focus=(0.5, 0.3))
    c.rect(0, 0, W, 12, fill=G_DK)
    T(c, W / 2, 6.2, 'CROUSTILLES DU BRÛLÉ  ·  GROSNEZ, ONT.  ·  CUITES EN CHAUDRON  ·  KETTLE COOKED', 'barlow_cb', 5.4, G_CREAM, track=0.6, maxw=W - 20)
    T(c, 150, 42, 'Gumberoo', 'shrikhand', 46, ('v', '#fff8e2', '#ffd27a'), strokes=[(3.6, G_INK), (2.2, G_ORG)], extrude=(0.5, 3.0, G_INK),
      warp=('arch', 7), maxw=170, shine=('#ffffff', 0.35))
    ribbon(c, 90, 68, 210, 68, 10, G_YEL, shade='#c79a10', tail=8)
    T(c, 150, 68.2, 'TOUT GARNI · ALL DRESSED', 'barlow_ck', 6.8, G_INK, track=0.4, maxw=110)
    for cx in (34, 266):
        c.ellipse(cx, 50, 30, 30, fill=G_INK)
        c.ellipse(cx, 50, 28.6, 28.6, fill=G_YEL)
        with c.clip(('ellipse', cx, 50, 25, 25)):
            plate(c, sub_img('snk_gumberoo', GUM_BOX), cx - 25, 25, 50, 50, ink='#2b1208', paper='#f6e6c2', tint=GUM_TINT, lo=0.3, hi=0.8)
    arc(c, 34, 50, 26.8, 'LE GUMBEROO MANGE TOUT!', 'barlow_ck', 3.4, G_RED, start=-90, track=0.3)
    arc(c, 266, 50, 26.8, 'IT EATS ANYTHING!', 'barlow_ck', 3.4, G_RED, start=-90, track=0.3)
    price_flash(c, 228, 92, 13, '4 $', sub_fr='LE SAC', sub_en='A BAG')
    c.finish(grain=0.2, mottle=0.2)
    c.wear_edges(amt=0.4, width=2.0)


@piece('sas_tray', 196, 232, bg=S_PUR, sub='coated', k=0.6)
def sas_tray(c: SC):
    W = 196
    # header card
    grad(c, 0, 0, W, 132, ['#4a1c60', S_PUR, '#2a0e38'])
    with c.clip(('rect', 0, 0, W, 132)):
        rays(c, W / 2, 70, 180, 28, '#451a5a', rot=0.1)
        for i in range(14):
            footprint(c, 10 + i * 14, 125 - i * 7 + (i % 2) * 8, 13, 20 + (i % 2) * 14, '#4f2266')
    caramel_drips(c, 0, 0, W, 10, seed=5)
    sas_crest(c, W / 2, 56, 40)
    sas_logo(c, W / 2, 112, 30, 180)
    T(c, W / 2, 127, 'LA BARRE GÉANTE DU NORD · THE BIG BAR OF THE NORTH', 'barlow_ck', 5.2, S_GOLD, track=0.4, maxw=W - 12, ink='gold')
    for (px, rot) in ((22, -20), (174, 20)):
        peanut(c, px, 30, 22, rot)
        maple_leaf(c, px, 62, 22, S_RED, rot=rot / 2)
    # front of the tray
    y = 132
    c.rect(0, y, W, 50, fill=S_DK)
    c.rect(0, y + 1.5, W, 1.0, fill=S_GOLD, ink='gold')
    c.rect(0, y + 47.5, W, 1.0, fill=S_GOLD, ink='gold')
    sas_logo(c, 82, y + 22, 22, 140, shadow=False)
    T(c, 82, y + 40, 'ÉRABLE · CARAMEL · ARACHIDES  —  MAPLE · CARAMEL · PEANUTS', 'barlow_ck', 4.0, S_CREAM, track=0.3, maxw=150)
    price_flash(c, 176, y + 25, 15, '2 $', fill=S_GOLD, ink_col=S_INK, edge=S_INK)
    # side of the tray
    y = 182
    c.rect(0, y, 160, 50, fill=S_PUR)
    with c.clip(('rect', 0, y, 160, 50)):
        for i in range(12):
            footprint(c, 8 + i * 14, y + 40 - (i % 2) * 18, 12, 80, '#4f2266')
    sas_crest(c, 26, y + 25, 21)
    T(c, 98, y + 18, 'CHOCOLATERIE GROSNEZ', 'barlow_ck', 8, S_GOLD, track=0.6, maxw=110, ink='gold')
    T(c, 98, y + 31, 'Depuis 1948 · Since 1948', 'fraunces_i', 7.0, S_CREAM, maxw=110)
    c.finish(grain=0.2, mottle=0.25)
    c.wear_edges(amt=0.5, width=2.0)


@piece('hodag_tray', 136, 304, bg=H_BLK, sub='coated', k=0.6)
def hodag_tray(c: SC):
    W = 136
    # header
    grad(c, 0, 0, W, 120, ['#ff7a1a', H_ORG, '#d83a00'])
    with c.clip(('rect', 0, 0, W, 120)):
        stripes_diag(c, 0, 0, W, 120, '#ff6c12', 4.0, 6.0, angle=60)
        flames_row(c, -4, 124, W + 8, 44, seed=6, outer=H_RED, inner='#ffb21a')
    c.rect(0, 0, W, 14, fill=H_BLK)
    T(c, W / 2, 7.2, 'FUMOIR GAGNON & FILS · LAC-KETTLE', 'barlow_ck', 5.4, H_ORG, track=0.5, maxw=W - 10)
    c.ellipse(W / 2, 50, 52, 33, fill=H_BLK)
    c.ellipse(W / 2, 50, 49.5, 30.8, fill=H_YEL)
    with c.clip(('ellipse', W / 2, 50, 47, 28.8)):
        c.rect(0, 20, W, 60, fill='#f7e8c8')
        plate(c, sub_img('snk_hodag', (0.36, 0.3, 0.92, 0.86)), W / 2 - 47, 21, 94, 58, ink='#1c120c', paper='#f7e8c8', lo=0.3, hi=0.8,
              tint=[('#e7a070', [(0.25, 0.3), (0.62, 0.2), (0.9, 0.35), (0.85, 0.85), (0.25, 0.92)], 0.03)])
    hodag_logo(c, W / 2, 93, 26, W - 12, anchor='mm')
    T(c, W / 2, 110, 'Fumé à l\'érable · Maple smoked', 'smokum', 7.4, H_CREAM, strokes=[(0.8, H_BLK)], maxw=W - 12)
    # front
    y = 120
    c.rect(0, y, W, 92, fill=H_BLK)
    with c.clip(('rect', 0, y, W, 92)):
        flames_row(c, -4, y + 96, W + 8, 40, seed=2, outer='#7a1a0a', inner='#c3361c')
    hodag_logo(c, W / 2, y + 22, 24, W - 16, anchor='mm')
    T(c, W / 2, y + 41, 'BÂTONS DE PEPPERONI FUMÉ', 'barlow_ck', 7.0, H_ORG, track=0.3, maxw=W - 14)
    T(c, W / 2, y + 50, 'SMOKED PEPPERONI STICKS', 'barlow_ck', 6.0, H_CREAM, track=0.3, maxw=W - 14)
    for i in range(5):
        chili(c, 30 + i * 12, y + 64, 11, -20)
    price_flash(c, 106, y + 70, 15, '2 $', fill=H_YEL, ink_col=H_BLK, edge=H_BLK)
    T(c, 40, y + 80, 'EXTRA FORT · EXTRA HOT', 'barlow_ck', 5.0, H_YEL, maxw=66)
    # side + inner
    y = 212
    c.rect(0, y, 76, 92, fill=H_ORG)
    with c.clip(('rect', 0, y, 76, 92)):
        stripes_diag(c, 0, y, 76, 92, '#ff6c12', 3, 5, angle=-60)
    T(c, 38, y + 46, 'HODAG', 'ultra', 18, H_BLK, rot=90, maxw=84)
    c.rect(76, y, W - 76, 92, fill=H_KRAFT)
    c.finish(grain=0.25, mottle=0.25)
    c.wear_edges(amt=0.5, width=2.0)


@piece('squonk_tray', 142, 150, bg=Q_WH, sub='coated', k=0.6)
def squonk_tray(c: SC):
    W = 142
    squonk_ground(c, 0, 0, W, 70, cx=W / 2, cy=50)
    squonk_logo(c, 48, 10, 1.55, 90)
    with c.clip(('ellipse', 112, 38, 27, 24)):
        c.ellipse(112, 38, 27, 24, fill=Q_WH)
        plate(c, sub_img('snk_squonk', SQ_BOX), 85, 14, 54, 48, ink='#1c1e48', paper='#ffffff', lo=0.3, hi=0.82,
              tint=[('#cdb8ff', [(0.25, 0.25), (0.55, 0.2), (0.8, 0.35), (0.78, 0.75), (0.3, 0.8)], 0.04)])
    c.ellipse(112, 38, 27, 24, outline=Q_NAVY, width=1.2)
    for (tx, ty, tr) in [(84, 50, 2.6), (80, 60, 2.0), (140, 52, 2.2)]:
        teardrop(c, tx, ty, tr, '#5fb4ff', hi=Q_WH)
    # front
    y = 70
    squonk_ground(c, 0, y, W, 40)
    squonk_logo(c, 52, y + 6, 0.95, 80)
    price_flash(c, 118, y + 20, 13, '2 $', fill=Q_YEL, ink_col=Q_NAVY, edge=Q_NAVY)
    # side + inner
    y = 110
    squonk_ground(c, 0, y, 108, 40)
    T(c, 54, y + 20, 'SÛRES! SOUR!', 'chewy', 12, Q_PINK, strokes=[(1.4, Q_NAVY), (0.8, Q_WH)], maxw=96)
    c.rect(108, y, W - 108, 40, fill='#f4f8ff')
    c.finish(grain=0.2, mottle=0.2)
    c.wear_edges(amt=0.4, width=1.6)


@piece('brumes_case', 274, 148, bg='#b98d5e', sub='kraft', k=0.6)
def brumes_case(c: SC):
    """a corrugated case of 24, cut down into a tray: two inks on kraft"""
    kr = '#b98d5e'
    for (y, w) in ((0, 206), (74, 274)):
        c.rect(0, y, w, 74, fill=kr)
        with c.clip(('rect', 0, y, w, 74)):
            for i in range(int(w / 3.2) + 1):   # the flutes showing through the liner
                c.rect(i * 3.2, y, 1.4, 74, fill='#b2865a')
        c.rect(3, y + 3, w - 6, 68, outline=B_NAVY, width=0.8)
    # front: the brand, the count
    T(c, 70, 30, 'Brumes', 'lobster', 34, B_NAVY, maxw=120)
    T(c, 70, 52, 'CRÈME SODA À L\'ÉRABLE · MAPLE CREAM SODA', 'barlow_ck', 6.0, B_RED, track=0.4, maxw=124)
    T(c, 70, 62, 'BREUVAGES DU LAC-DES-BRUMES · GROSNEZ (ONT.)', 'barlow_cb', 4.2, B_NAVY, track=0.3, maxw=124)
    c.rect(140, 10, 58, 54, outline=B_NAVY, width=0.7)
    T(c, 169, 26, '24', 'bungee', 24, B_NAVY)
    T(c, 169, 44, 'x 355 mL', 'barlow_ck', 9, B_NAVY, maxw=52)
    T(c, 169, 56, 'CANETTES · CANS', 'barlow_ck', 4.6, B_RED, maxw=52, track=0.3)
    # side: this way up, the serpent in line, keep cool
    y = 74
    T(c, 70, y + 24, 'Avez-vous vu Nessie?', 'lobster', 13, B_NAVY, maxw=124)
    T(c, 70, y + 40, 'HAVE YOU SEEN NESSIE?', 'barlow_ck', 8, B_RED, track=0.4, maxw=124)
    T(c, 70, y + 56, 'GARDER AU FRAIS · KEEP COOL · NE PAS EMPILER À PLUS DE 8 · DO NOT STACK OVER 8', 'barlow_cb', 3.6, B_NAVY, maxw=124)
    for k, xx in enumerate((160, 184)):
        c.poly([(xx, y + 18), (xx + 8, y + 30), (xx + 3, y + 30), (xx + 3, y + 50), (xx - 3, y + 50), (xx - 3, y + 30), (xx - 8, y + 30)], fill=B_NAVY)
    T(c, 172, y + 58, 'CE CÔTÉ EN HAUT', 'barlow_ck', 4.6, B_NAVY, maxw=50)
    T(c, 172, y + 64, 'THIS SIDE UP', 'barlow_ck', 4.6, B_NAVY, maxw=50)
    c.rect(212, y + 10, 52, 54, fill='#ffffff')
    c.barcode(216, y + 14, 44, 32, digits='10067429183552'[:11])
    T(c, 238, y + 52, 'LOT 0731 · 24 x 355 mL', 'barlow_cb', 3.4, '#222222', maxw=46)
    jet(c, 238, y + 56, 'BB/MA 2027 AL 03', 3.0, anchor='mt', seed=31)
    c.finish(grain=0.4, mottle=0.4, fibre=True)
    c.wear_edges(amt=0.8, width=2.5)
    c.stain(60, 120, 14, amt=0.08)
