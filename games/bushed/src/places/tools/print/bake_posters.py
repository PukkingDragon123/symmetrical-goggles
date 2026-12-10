#!/usr/bin/env python3
"""BUSHED r10-posters: every poster, flyer, calendar, framed print and clipping in the reserve, from REAL images.

Nothing here is drawn by us. The pictures are public-domain prints and photographs (Library of Congress: WPA posters,
Currier & Ives, Detroit Publishing photochroms, Harris & Ewing, Chronicling America newspapers, Champlain's 1612 map;
see posters_sources.json, credited in CREDITS.md). Our part is only what a print shop or the person who pinned it up
would add: type on the community flyers and calendars (OFL faces), and the life of the sheet, aged on real CC0 paper
scans with Gacha Garage's paperkit (sun fade, yellowing, folds, creases, rain runs, tape, torn corners).

Output: public/assets/textures/places/posters.webp (RGBA, ~1100 px/m on wall posters, 2400 px/m on clippings so they
read in a close-up) and src/places/poster_rects.ts (the pixel rectangles + each print's physical size in metres).

    cd games/bushed && python3 -I src/places/tools/print/bake_posters.py [--sheet /path/contact.png]

Downloads (posters_sources.json `file`, relative to the cache, ~/.cache/bushed-print or $ART_CACHE) are fetched on
first run; they are data, never code.
"""
import json, os, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance
from printkit import Panel, CACHE, UA, SS, cover, printed, font
import paperkit as PK

GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
OUT = os.path.join(GAME, 'public', 'assets', 'textures', 'places', 'posters.webp')
TS = os.path.join(GAME, 'src', 'places', 'poster_rects.ts')
SRC = json.load(open(os.path.join(HERE, 'posters_sources.json')))


def fetch_all():
    for k, s in SRC.items():
        p = os.path.join(CACHE, s['file'])
        if os.path.exists(p) or k.startswith('acg_'): continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(urllib.request.urlopen(urllib.request.Request(s['image'], headers=UA), timeout=180).read())
        print('fetched', k)


def img(key, crop=(0, 0, 1, 1)):
    im = ImageOps.exif_transpose(Image.open(os.path.join(CACHE, SRC[key]['file']))).convert('RGB')
    W, H = im.size
    return im.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))


INK = 0x1d1b19; RED = 0xb8261c; PAPER = 0xf6f1e4
PRINTS = {}   # key -> (image RGBA, (w_m, h_m))
USES = {}     # key -> the sources it shows (for the generated .ts and the credits check)


def put(key, im, w_m, h_m, uses):
    PRINTS[key] = (im, (round(w_m, 4), round(h_m, 4)))
    USES[key] = uses


def size_px(w_m, h_m, ppm): return max(8, round(w_m * ppm)), max(8, round(h_m * ppm))


# ------------------------------------------------------------------ a real poster, hung: crop, print, age
def poster(key, src, crop, w_m, ppm=1100, **age):
    im = img(src, crop)
    h_m = w_m * im.height / im.width
    W, H = size_px(w_m, h_m, ppm)
    im = im.resize((W, H), Image.LANCZOS)
    im = printed(im, sat=0.97, con=1.02)
    put(key, PK.age(im, **age), w_m, h_m, [src])


# ------------------------------------------------------------------ a framed print: the sheet with its margin (the frame is geometry)
def framed(key, src, crop, w_m, ppm=1100, **age):
    poster(key, src, crop, w_m, ppm, **age)


# ------------------------------------------------------------------ a newspaper clipping: newsprint, scissor-cut, yellowed
def clipping(key, src, crop, w_m, ppm=2400, **age):
    im = img(src, crop)
    h_m = w_m * im.height / im.width
    W, H = size_px(w_m, h_m, ppm)
    g = ImageOps.grayscale(im.resize((W, H), Image.LANCZOS))
    g = ImageOps.autocontrast(g, cutoff=(1, 0.5))
    a = np.asarray(g, np.float32) / 255
    ink = np.array([0.10, 0.09, 0.08], np.float32); news = np.array([0.93, 0.89, 0.78], np.float32)
    rgb = news * a[..., None] + ink * (1 - a[..., None])
    out = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    out = PK.age(out, **age)
    # scissor cut: slightly crooked straight edges
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    r = np.random.default_rng(len(key))
    j = lambda: float(r.uniform(-0.006, 0.006)) * W
    d.polygon([(2 + j(), 2 + j()), (W - 3 + j(), 2 + j()), (W - 3 + j(), H - 3 + j()), (2 + j(), H - 3 + j())], fill=255)
    al = np.minimum(np.asarray(out)[..., 3], np.asarray(m))
    out.putalpha(Image.fromarray(al.astype(np.uint8)))
    put(key, out, w_m, h_m, [src])


# ------------------------------------------------------------------ a calendar: a real photochrom on top, the month below
MONTHS = {3: ('MARS', 'MARCH', 31, 3), 4: ('AVRIL', 'APRIL', 30, 0), 10: ('OCTOBRE', 'OCTOBER', 31, 2)}  # (fr, en, days, weekday of the 1st, 0 = Sunday)


def calendar(key, src, crop, w_m, h_m, month, head, sub, year='', ppm=1100, **age):
    W, H = size_px(w_m, h_m, ppm)
    P = Panel(W, H, PAPER)
    pad = W * 0.05
    ph = H * 0.46
    pic = printed(cover(img(src, crop), int((W - 2 * pad) * SS), int(ph * SS)), sat=0.95, con=1.03)
    P.paste(pic, pad, pad * 1.4)
    P.rect(pad, pad * 1.4, W - 2 * pad, ph, 0x5a5048, line=0.6)
    fr, en, nd, start = MONTHS[month]
    y = pad * 1.4 + ph + H * 0.055
    P.text(fr + ' · ' + en + ((' ' + year) if year else ''), 'oswald', H * 0.045, W / 2, y, RED, maxw=W - 2 * pad)
    y += H * 0.05
    days = 'DLMMJVS'
    cw = (W - 2 * pad) / 7
    for i, c in enumerate(days):
        P.text(c, 'barlow', H * 0.028, pad + cw * (i + 0.5), y, RED if i == 0 else INK)
    y += H * 0.012
    P.hline(pad, y, W - 2 * pad, 0x8a8078, 0.7)
    rh = H * 0.042
    for dday in range(1, nd + 1):
        k = dday - 1 + start; i, jrow = k % 7, k // 7
        P.text(str(dday), 'barlow', H * 0.03, pad + cw * (i + 0.5), y + rh * (jrow + 0.62), RED if i == 0 else INK)
    P.hline(pad, H - H * 0.085, W - 2 * pad, 0x8a8078, 0.7)
    P.text(head, 'oswald', H * 0.03, W / 2, H - H * 0.058, INK, maxw=W - 2 * pad)
    P.text(sub, 'barlow', H * 0.021, W / 2, H - H * 0.028, 0x4a4440, maxw=W - 2 * pad)
    # the punched hanging hole
    P.ellipse(W / 2 - W * 0.025, H * 0.012, W * 0.05, W * 0.05, 0x2a2420)
    im = P.image()
    put(key, PK.age(im, **age), w_m, h_m, [src])


# ------------------------------------------------------------------ community flyers: a real photo, photocopied, and typed / hand-lettered words
def photocopy(im, con=1.5, bright=1.05):
    g = ImageOps.grayscale(im)
    g = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(con)
    g = ImageEnhance.Brightness(g).enhance(bright)
    return Image.merge('RGB', (g, g, g))


def handmade(im, sat=0.66, k=0.0016):
    """r12-fonts (round 12 UPDATE 1: muted print colours, a handmade feel): the colour plate printed a hair off the
    black one (the chroma shifted by ~0.15 % of the sheet) and every ink pulled toward grey, like a small-shop offset or
    screen print on uncoated stock"""
    a = np.asarray(im.convert('RGBA'), np.float32)
    rgb, al = a[..., :3], a[..., 3:]
    y = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    ch = (rgb - y[..., None]) * sat
    dx, dy = max(1, round(im.width * k)), max(1, round(im.height * k * 0.6))
    ch = np.roll(np.roll(ch, dx, 1), dy, 0)
    out = np.clip(y[..., None] + ch, 0, 255)
    return Image.fromarray(np.concatenate([out, al], -1).astype(np.uint8), 'RGBA').convert(im.mode)


def flyer(key, w_m, h_m, draw, uses, ppm=1300, tabs=None, **age):
    W, H = size_px(w_m, h_m, ppm)
    P = Panel(W, H, age.pop('bg', 0xfbfaf6))
    draw(P, W, H)
    im = handmade(P.image())  # r12-fonts UPDATE 1
    out = PK.age(im, **age)
    if tabs:  # tear-off phone-number tabs along the bottom, some taken
        n, taken = tabs
        out = PK.lost_tabs(out, 0, int(H * 0.86), W // n, n, taken)
    put(key, out, w_m, h_m, uses)


def tabs_text(P, W, H, n, s):
    y0 = H * 0.86
    P.hline(0, y0, W, 0x9a948a, 0.5)
    for i in range(n):
        x = W * (i + 0.5) / n
        if i: P.rect(W * i / n, y0, 0.5, H - y0, 0x9a948a)
        P.text(s, 'courier', H * 0.024, x, y0 + (H - y0) / 2, INK, rot=90, maxw=(H - y0) * 0.92)


# ------------------------------------------------------------------ r12-fonts: the flyers, maximalist and image-led
# UPDATE 1 (user, mid round 12): still image-led and dense, but no starbursts, glows or bursts (price discs are cut
# paper, C.roundel), no printer's marks or colour bars, muted inks, and the colour plate a hair off register (handmade).
# Owner, round 12: "a lot more real posters, not just text, never just text, make it absolutely maximalist". Every
# flyer is built on real public-domain photographs (FSA/OWI, Detroit Publishing, Harris & Ewing, Currier & Ives: LoC)
# cut, screened, taped and stamped the way a church-basement print run and a glue stick would, with bold real type
# (Alfa Slab One, Oswald, Source Serif 4, Courier Prime, Caveat: OFL). No flyer is only words.
import collage as C

NAVY = 0x2b4058; GOLD = 0xd4ad5c; CREAMP = 0xf6efdc  # r12-fonts UPDATE 1: muted print inks (ochre, slate), no neon yellow


def fl_dog(P, W, H):
    C.overprint(P, 'PERDU', 'alfa', H * 0.11, W * 0.5, H * 0.07, INK, rot=-2, mode='normal')
    P.rect(W * 0.1, H * 0.125, W * 0.8, H * 0.008, RED)
    P.text('LOST DOG · CHIENNE PERDUE', 'oswald', H * 0.034, W / 2, H * 0.155, INK, maxw=W * 0.9, track=1.5)
    C.snapshot(P, img('ph_beagle'), W * 0.07, H * 0.19, W * 0.62, H * 0.36, f=(0.55, 0.55, 1.3), style='bw', rot=-3,
               tapes=((0.12, 0.02, W * 0.18, -20), (0.88, 0.02, W * 0.18, 25)))
    C.snapshot(P, img('ph_beagle'), W * 0.6, H * 0.29, W * 0.34, H * 0.22, f=(0.42, 0.62, 2.6), style='bw', rot=9, caption='Pistache', tapes=((0.5, 0.0, W * 0.16, -6),))
    P.text("c'est elle!", 'caveat', H * 0.045, W * 0.77, H * 0.215, 0x1a3a8a, rot=8)
    lines = ['Beagle « PISTACHE », 6 ans', 'Collier rouge. Peureuse.', 'Vue près du lac à la Truite.', 'Red collar. Shy, answers to Pistache.']
    for i, s in enumerate(lines): P.text(s, 'courier', H * 0.028, W * 0.06, H * (0.6 + i * 0.04), INK, anchor='lm', maxw=W * 0.62)
    C.roundel(P, W * 0.82, H * 0.66, W * 0.13, GOLD, [('RÉCOMPENSE', 'oswald', 0.2), ('50 $', 'alfa', 0.46)], edge=RED, rot=8)
    C.stamp(P, W * 0.2, H * 0.79, W * 0.085, (180, 30, 26), 'URGENT · URGENT · ', 'APPELEZ', 'CALL', rot=-16, seed=4)
    P.text('Lise · 555-0142', 'oswald', H * 0.038, W * 0.62, H * 0.795, RED, maxw=W * 0.6)
    tabs_text(P, W, H, 7, 'Lise 555-0142')


def fl_puppies(P, W, H):
    P.text('Chiots à donner!', 'caveat', H * 0.095, W / 2, H * 0.07, 0x1a3a8a, maxw=W * 0.94, rot=-2)
    P.text('Free puppies', 'caveat', H * 0.06, W / 2, H * 0.145, RED, rot=-2)
    C.snapshot(P, img('ph_puppies'), W * 0.06, H * 0.19, W * 0.66, H * 0.38, f=(0.5, 0.45, 1.25), style='bw', rot=-4, tapes=((0.5, 0.0, W * 0.22, 3),))
    C.snapshot(P, img('ph_puppies'), W * 0.58, H * 0.4, W * 0.36, H * 0.24, f=(0.3, 0.55, 2.4), style='bw', rot=10, caption='le petit brun', tapes=((0.5, 0.0, W * 0.15, -8),))
    for i, s in enumerate(['Bâtards, 8 semaines', 'propres, vaccinés', 'Rang 4, après le pont']):
        P.text(s, 'caveat', H * 0.048, W * 0.06, H * (0.65 + i * 0.055), 0x1a3a8a, anchor='lm', maxw=W * 0.6)
    C.stamp(P, W * 0.8, H * 0.76, W * 0.1, (26, 58, 138), 'VACCINÉS · VACCINATED · ', '3 CHIOTS', 'RESTANTS', rot=12, seed=8)
    tabs_text(P, W, H, 6, 'Gilles 555-0187')


def fl_moose(P, W, H):
    P.rect(0, 0, W, H * 0.15, 0x1f3326)
    P.text('POURVOIRIE', 'oswald', H * 0.05, W / 2, H * 0.042, 0xe2b94a, track=3)
    P.text('DU LAC NOIR', 'alfa', H * 0.07, W / 2, H * 0.1, 0xf2ead6, maxw=W * 0.92)
    C.snapshot(P, img('ph_moose'), 0, H * 0.15, W, H * 0.38, f=(0.35, 0.55, 1.2), style='duo', ink=(24, 44, 30), paper=(236, 226, 196), border=0)
    C.overprint(P, 'ORIGNAL · CHEVREUIL · OURS', 'oswald', H * 0.032, W / 2, H * 0.185, 0xf2ead6, mode='normal', stroke=(H * 0.004, 0x1f3326), track=1)
    C.snapshot(P, img('fsa_deerhunter'), W * 0.04, H * 0.47, W * 0.44, H * 0.24, f=(0.6, 0.45, 1.25), style='bw', rot=-6, tapes=((0.5, 0.0, W * 0.16, 4),))
    C.snapshot(P, img('det_gogebic'), W * 0.5, H * 0.5, W * 0.46, H * 0.22, f=(0.5, 0.5, 1.1), style='photo', rot=5, tapes=((0.9, 0.05, W * 0.14, 30),))
    C.banner(P, W * 0.06, H * 0.75, W * 0.88, H * 0.06, 0x8c2a1e, 'CHALETS · CANOTS · PERMIS · GUIDES')
    for i, s in enumerate(['Moose · deer · bear — cabins, canoes, licences', 'Réservez tôt · book early']):
        P.text(s, 'barlow', H * 0.029, W / 2, H * (0.835 + i * 0.038), INK, maxw=W * 0.9)
    C.ticket(P, W * 0.05, H * 0.895, W * 0.5, H * 0.085, 0xf0dc9a, 'FORFAIT 3 JOURS', '45 $ / jour · repas compris', 'Nº 000318', rot=-4)
    C.stamp(P, W * 0.8, H * 0.91, W * 0.085, (31, 51, 38), 'ACCRÉDITÉE · LICENSED · ', '555-0119', rot=10, seed=12)


def fl_derby(P, W, H):
    C.overprint(P, 'DERBY', 'alfa', H * 0.12, W * 0.5, H * 0.075, NAVY, rot=-3, mode='normal', misreg=(1.2, 1.0, 0xd8461e))
    C.banner(P, W * 0.05, H * 0.14, W * 0.9, H * 0.055, 0xd8461e, 'DE PÊCHE · FISHING DERBY · LAC À LA TRUITE', size=0.6)
    C.snapshot(P, img('det_bass'), W * 0.05, H * 0.215, W * 0.9, H * 0.36, f=(0.5, 0.55, 1.15), style='duo', ink=(22, 54, 90), paper=(240, 232, 212), border=0.03, rot=1.5)
    C.cutout(P, img('ci_trout', (0.13, 0.12, 0.88, 0.72)), W * 0.4, H * 0.48, W * 0.56, H * 0.2, rot=-7)
    C.roundel(P, W * 0.2, H * 0.59, W * 0.14, GOLD, [('1er PRIX', 'oswald', 0.24), ('100 $', 'alfa', 0.48)], edge=0xd8461e, rot=-6)  # r12-fonts: clears the dates
    for i, s in enumerate(['Samedi 6 h — dimanche midi', 'Pesée au magasin Pruneau', 'Biggest trout wins $100']):
        P.text(s, 'barlow', H * 0.032, W * 0.05, H * (0.72 + i * 0.04), INK, anchor='lm', maxw=W * 0.43)  # r12-fonts
    C.ticket(P, W * 0.5, H * 0.7, W * 0.45, H * 0.085, 0xf6efdc, 'INSCRIPTION', '2 $ · enfants gratuit', 'Nº 002201', rot=6)
    C.stamp(P, W * 0.85, H * 0.8, W * 0.07, (184, 38, 28), 'OFFICIEL · OFFICIAL · ', 'DERBY', rot=-10, seed=15)
    tabs_text(P, W, H, 7, 'Inscription 555-0131')


def fl_bingo(P, W, H):
    C.snapshot(P, img('fsa_bingo', (0.03, 0.03, 0.97, 0.9)), 0, 0, W, H * 0.44, f=(0.5, 0.5, 1.0), style='halftone', ink=(128, 52, 56), paper=(238, 222, 210), border=0, cell=SS * 2.4)
    C.overprint(P, 'BINGO', 'alfa', H * 0.2, W * 0.5, H * 0.24, 0xfdf6e6, rot=-5, mode='normal', stroke=(H * 0.01, 0x2a0c10), misreg=(1.8, 1.5, 0x1a3a8a))
    C.banner(P, W * 0.05, H * 0.45, W * 0.9, H * 0.065, 0x1d1b19, 'SALLE PAROISSIALE · PARISH HALL', tcolour=GOLD)
    bh = C.bingo_card(P, W * 0.06, H * 0.54, W * 0.4, ink=0x8a1430)
    cw = W * 0.4 / 5
    for (i, j) in ((0, 1), (1, 2), (3, 2), (2, 4), (4, 3)): C.dauber(P, W * 0.06 + cw * (i + 0.5), H * 0.54 + cw * (j + 1.5), cw * 0.42, seed=i * 7 + j)
    P.text('VENDREDI', 'alfa', H * 0.05, W * 0.73, H * 0.565, 0x8a1430, maxw=W * 0.48)
    P.text('19 h · Friday 7 pm', 'oswald', H * 0.034, W * 0.73, H * 0.615, INK, maxw=W * 0.48)
    C.roundel(P, W * 0.73, H * 0.74, W * 0.15, GOLD, [('GROS LOT', 'oswald', 0.24), ('500 $', 'alfa', 0.48)], edge=0x8a1430, rot=6)
    P.text('cantine · café · sucre à la crème', 'caveat', H * 0.032, W * 0.73, H * 0.865, 0x3a3a3a, maxw=W * 0.46)  # r12-fonts
    C.ticket(P, W * 0.5, H * 0.895, W * 0.46, H * 0.08, 0xf0e2b0, 'ADMISSION', '2 $ la carte · 3 pour 5 $', 'Nº 004127', rot=-5)
    C.stamp(P, W * 0.17, H * 0.92, W * 0.075, (26, 58, 138), 'FABRIQUE STE-ANNE · ', 'BINGO', rot=-14, seed=3)


def fl_dance(P, W, H):
    P.rect(0, 0, W, H, 0xf3e6c4)
    C.snapshot(P, img('fsa_dance_c', (0.03, 0.03, 0.97, 0.95)), W * 0.04, H * 0.14, W * 0.92, H * 0.42, f=(0.5, 0.5, 1.05), style='photo', rot=-1.5, border=0.03)
    C.overprint(P, 'DANSE', 'alfa', H * 0.1, W * 0.5, H * 0.065, 0xb8261c, rot=-3, mode='normal', misreg=(1.2, 1.0, 0x1a3a8a))
    C.banner(P, W * 0.08, H * 0.12, W * 0.84, H * 0.05, 0x1d1b19, 'CARRÉE · SOIRÉE CANADIENNE · SQUARE DANCE', tcolour=GOLD, size=0.6)
    C.snapshot(P, img('fsa_dance', (0.04, 0.04, 0.96, 0.92)), W * 0.53, H * 0.47, W * 0.43, H * 0.22, style='halftone', ink=(30, 30, 60), paper=(246, 240, 226), rot=7, tapes=((0.5, 0.0, W * 0.16, -4),))
    for i, (s, face, sz, col) in enumerate([('SAMEDI 20 h', 'alfa', 0.045, INK), ('Salle des Chevaliers', 'oswald', 0.034, INK), ('violon : Ti-Jean Lapointe', 'courier', 0.026, INK), ('câlleur : Rosaire', 'courier', 0.026, INK)]):
        P.text(s, face, H * sz, W * 0.05, H * (0.62 + i * 0.05), col, anchor='lm', maxw=W * 0.42)
    C.roundel(P, W * 0.76, H * 0.82, W * 0.14, GOLD, [('ENTRÉE', 'oswald', 0.26), ('1 $', 'alfa', 0.56)], edge=0xb8261c, rot=-8)
    C.ticket(P, W * 0.05, H * 0.85, W * 0.48, H * 0.085, 0xe8c6c0, 'ADMIS UN', 'buffet · tirage · 50/50', 'Nº 000562', rot=3)
    C.stamp(P, W * 0.42, H * 0.955, W * 0.05, (31, 51, 38), 'CERCLE DES FERMIÈRES · ', '1961', rot=-12, seed=21)


def fl_carnival(P, W, H):
    P.rect(0, 0, W, H, 0xece6d8)  # r12-fonts UPDATE 1: oatmeal stock
    C.overprint(P, 'CARNAVAL', 'alfa', H * 0.085, W * 0.5, H * 0.06, 0x1a3a8a, rot=-2, mode='normal', misreg=(1.4, 1.2, 0xd8461e))
    C.overprint(P, "D'HIVER", 'alfa', H * 0.075, W * 0.5, H * 0.13, 0xd8461e, rot=-2, mode='normal')
    P.text('LAC KETTLE · WINTER CARNIVAL · 1-2 FÉVRIER', 'oswald', H * 0.024, W / 2, H * 0.18, INK, maxw=W * 0.92, track=1.5)
    C.snapshot(P, img('fsa_carnival', (0.04, 0.04, 0.96, 0.93)), W * 0.04, H * 0.2, W * 0.56, H * 0.38, f=(0.5, 0.5, 1.0), style='duo', ink=(16, 34, 80), paper=(236, 242, 246), rot=-3, tapes=((0.5, 0.0, W * 0.18, 2),))
    C.snapshot(P, img('fsa_carnival2', (0.06, 0.06, 0.95, 0.93)), W * 0.58, H * 0.21, W * 0.38, H * 0.3, f=(0.5, 0.5, 1.0), style='bw', rot=6, tapes=((0.5, 0.0, W * 0.14, -6),))
    C.snapshot(P, img('fsa_snowshoe', (0.05, 0.05, 0.95, 0.9)), W * 0.6, H * 0.465, W * 0.36, H * 0.14, f=(0.55, 0.5, 1.2), style='halftone', ink=(16, 34, 80), paper=(238, 242, 246), rot=-5)
    ev = [('SAMEDI', 'courses de raquettes · snowshoe race 10 h'), ('', 'patinage de vitesse · speed skating 13 h'), ('', 'tir au poignet · arm wrestling 15 h'),
          ('DIMANCHE', 'pêche blanche · ice fishing 7 h'), ('', 'souper aux fèves · bean supper 17 h'), ('', 'feux · fireworks 20 h')]
    y = H * 0.6  # r12-fonts: day headings on their own rows
    for d, t in ev:
        if d:
            P.text(d, 'alfa', H * 0.024, W * 0.05, y, 0xd8461e, anchor='lm'); y += H * 0.028
        P.text(t, 'courier', H * 0.018, W * 0.07, y, INK, anchor='lm', maxw=W * 0.6)
        y += H * 0.026
    C.roundel(P, W * 0.82, H * 0.72, W * 0.12, GOLD, [('MACARON', 'oswald', 0.24), ('2 $', 'alfa', 0.52)], edge=0x1a3a8a, rot=10)
    C.ticket(P, W * 0.05, H * 0.84, W * 0.44, H * 0.07, 0xf2d7a0, 'BON POUR UN', 'chocolat chaud · hot chocolate', 'Nº 001956', rot=-4)
    C.ticket(P, W * 0.5, H * 0.875, W * 0.4, H * 0.065, 0xd8e4c0, 'TIRAGE', 'une motoneige! 1 $', 'Nº 07731', rot=5)
    C.stamp(P, W * 0.15, H * 0.955, W * 0.045, (184, 38, 28), 'COMITÉ DES LOISIRS · ', 'LAC KETTLE', rot=-8, seed=31)


def fl_icefish(P, W, H):
    P.rect(0, 0, W, H * 0.5, 0x163a6e)  # r12-fonts: the FSA photo is mostly snow, so it sits as a taped strip on a navy field
    C.snapshot(P, img('fsa_icefish', (0.03, 0.1, 0.97, 0.52)), W * 0.04, H * 0.27, W * 0.92, H * 0.2, f=(0.5, 0.5, 1.0), style='duo', ink=(14, 34, 72), paper=(236, 242, 248), rot=-2, tapes=((0.08, 0.0, W * 0.14, -20), (0.92, 0.0, W * 0.14, 20)))
    C.overprint(P, 'PÊCHE', 'alfa', H * 0.11, W * 0.5, H * 0.09, 0xfdf6e6, rot=-4, mode='normal', misreg=(1.2, 1.0, 0xd8461e))
    C.overprint(P, 'BLANCHE', 'alfa', H * 0.095, W * 0.52, H * 0.2, 0xd8461e, rot=-4, mode='normal', stroke=(H * 0.006, 0x0e1a30))
    C.banner(P, W * 0.05, H * 0.5, W * 0.9, H * 0.06, 0x1d1b19, 'DERBY SUR GLACE · ICE FISHING DERBY', tcolour=GOLD)
    C.cutout(P, img('ci_trout', (0.13, 0.12, 0.88, 0.72)), W * 0.05, H * 0.59, W * 0.5, H * 0.17, rot=5)
    for i, s in enumerate(['Dimanche dès 7 h', 'Cabanes à louer : 10 $', 'Perchaude · doré · brochet']):
        P.text(s, 'barlow', H * 0.03, W * 0.06, H * (0.8 + i * 0.037), INK, anchor='lm', maxw=W * 0.55)
    C.roundel(P, W * 0.78, H * 0.68, W * 0.15, GOLD, [('PRIX', 'oswald', 0.26), ('200 $', 'alfa', 0.46)], edge=0xd8461e, rot=-6)
    C.stamp(P, W * 0.8, H * 0.87, W * 0.08, (18, 44, 96), 'GLACE ÉPAISSE · THICK ICE · ', '40 cm', rot=12, seed=41)
    C.ticket(P, W * 0.5, H * 0.92, W * 0.44, H * 0.065, 0xd8e4c0, 'CABANE Nº 12', 'poêle · bois · trous percés', 'Nº 001212', rot=-3)


def fl_lumber(P, W, H):
    P.rect(0, 0, W, H, 0xefe6cf)
    C.overprint(P, 'ON DEMANDE', 'alfa', H * 0.075, W * 0.5, H * 0.06, INK, rot=-1.5, mode='normal')
    C.overprint(P, 'BÛCHERONS', 'alfa', H * 0.085, W * 0.5, H * 0.132, RED, rot=-1.5, mode='normal', misreg=(1.2, 1.0, 0x1d1b19))
    P.text('MEN WANTED · CAMP 3 · RANG 4 TIMBER CO.', 'oswald', H * 0.024, W / 2, H * 0.197, INK, maxw=W * 0.92, track=1.5)
    C.snapshot(P, img('fsa_lumberjack', (0.03, 0.03, 0.97, 0.93)), W * 0.05, H * 0.22, W * 0.62, H * 0.4, f=(0.55, 0.45, 1.1), style='halftone', ink=(29, 27, 25), paper=(239, 230, 207), rot=-2, tapes=((0.1, 0.0, W * 0.16, -25), (0.9, 0.0, W * 0.16, 25)))
    C.snapshot(P, img('fsa_lumberjack', (0.03, 0.03, 0.97, 0.93)), W * 0.62, H * 0.3, W * 0.33, H * 0.24, f=(0.25, 0.65, 2.0), style='bw', rot=8)
    rows = [('Bûcheron · cutter', '6,50 $ / corde'), ('Charretier · teamster', '4 $ / jour'), ('Cuisinier · cook', '5 $ / jour'), ('Logé, nourri · room & board', '')]
    for i, (a, b) in enumerate(rows):
        y = H * (0.67 + i * 0.045)
        P.text(a, 'courier', H * 0.026, W * 0.06, y, INK, anchor='lm', maxw=W * 0.6)
        if b: P.text(b, 'courier', H * 0.026, W * 0.94, y, RED, anchor='rm')
        P.rect(W * 0.06, y + H * 0.018, W * 0.88, 0.6, 0x9a8a70)
    C.stamp(P, W * 0.22, H * 0.89, W * 0.085, (184, 38, 28), 'RANG 4 TIMBER CO. · ', 'EMBAUCHE', 'HIRING', rot=-12, seed=51)
    C.ticket(P, W * 0.45, H * 0.87, W * 0.5, H * 0.08, 0xe9d9a6, 'BON POUR 1 REPAS', 'cookerie du camp 3', 'Nº 000044', rot=4)


def card_taxi(P, W, H):
    C.snapshot(P, img('fsa_deerheads'), 0, 0, W * 0.38, H, f=(0.45, 0.5, 1.2), style='halftone', ink=(60, 30, 20), paper=(240, 232, 214), border=0, cell=SS * 1.6)
    P.rect(W * 0.38, 0, W * 0.012, H, 0x7a2a1a)
    P.text('Réjean Bouchard', 'serifb', H * 0.17, W * 0.69, H * 0.24, INK, maxw=W * 0.58)
    P.text('TAXIDERMISTE', 'oswald', H * 0.13, W * 0.69, H * 0.46, 0x7a2a1a, track=1.2, maxw=W * 0.58)
    P.text('têtes · poissons · oiseaux', 'caveat', H * 0.13, W * 0.69, H * 0.66, INK, maxw=W * 0.58)
    P.text('Rang 2 · 555-0166', 'courier', H * 0.1, W * 0.69, H * 0.85, INK, maxw=W * 0.58)


def card_body(P, W, H):
    C.snapshot(P, img('fsa_truck', (0.45, 0.35, 0.98, 0.9)), W * 0.6, 0, W * 0.4, H, f=(0.5, 0.5, 1.0), style='halftone', ink=(26, 58, 106), paper=(236, 238, 240), border=0, cell=SS * 1.6)
    P.rect(W * 0.588, 0, W * 0.012, H, 0x1a3a6a)
    P.text('DÉBOSSELAGE', 'alfa', H * 0.15, W * 0.3, H * 0.22, 0x1a3a6a, maxw=W * 0.54)
    P.text('GAGNON', 'alfa', H * 0.2, W * 0.3, H * 0.44, 0xb8261c, maxw=W * 0.54)
    P.text('Auto · Ski-doo · VTT', 'oswald', H * 0.11, W * 0.3, H * 0.66, INK, maxw=W * 0.54)
    P.text('555-0103', 'courier', H * 0.12, W * 0.3, H * 0.85, INK, maxw=W * 0.54)


# ================================================================== r10-posters follow-up: the signs (signs.webp)
# The lettered signs of the store / tourist centre, the camp, the forge and Camp Kettle, made the way they are made:
# OFL type on real scanned surfaces (signkit.py: painted planks, routed stained boards, burned boards, porcelain
# enamel, cardboard, paper). They pack into their own atlas, public/assets/textures/places/signs.webp.
import signkit as SK

SIGN_KEYS = set()
# r12-fonts: signs cut from the world (src/places/posters.ts CUT_SIGNS): no longer baked
CUT_SIGNS = {'tc_sign', 'sg_jobboard', 'sg_bait', 'sg_bait_wide', 'sg_logs', 'sg_ice', 'sg_phone', 'sg_mail', 'sg_post', 'sg_pump',
             'sg_wormcard', 'sg_camp_rules', 'sg_forge', 'st_kettle'}
CREAM = 0xeadfbf; GREEN = 0x23432f; BROWN = 0x4a2f1e; BLUE_INK = 0x1f2f6e; PENCIL = 0x4a4a50


def sign(key, w_m, h_m, ppm, maker, *a, uses=(), **kw):
    if key in CUT_SIGNS: return  # r12-fonts
    W, H = size_px(w_m, h_m, ppm)
    put(key, maker(W, H, ppm, *a, **kw), w_m, h_m, list(uses))
    SIGN_KEYS.add(key)


def note(key, w_m, h_m, draw, ppm=1500, uses=(), **age):
    if key in CUT_SIGNS: return  # r12-fonts
    flyer(key, w_m, h_m, draw, list(uses), ppm=ppm, **age)
    SIGN_KEYS.add(key)


def d_store(P, W, H):
    """the false-front sign: one-shot paint on six planks, the name in a shaded serif, the tourist-centre banner"""
    RED_ = 0x8c2a1e
    P.rect(H * 0.035, H * 0.035, W - H * 0.07, H - H * 0.07, RED_, line=H * 0.04)
    P.rect(H * 0.11, H * 0.11, W - H * 0.22, H - H * 0.22, GREEN, line=H * 0.012)
    P.text('PRUNEAU', 'serif', H * 0.44, W / 2 + H * 0.022, H * 0.33 + H * 0.026, 0x241812)
    P.text('PRUNEAU', 'serif', H * 0.44, W / 2, H * 0.33, RED_)
    for x, a, b in ((W * 0.165, 'MAGASIN', 'GÉNÉRAL'), (W * 0.835, 'GENERAL', 'STORE')):
        P.text(a, 'oswald', H * 0.13, x, H * 0.25, GREEN, maxw=W * 0.19)
        P.text(b, 'oswald', H * 0.13, x, H * 0.43, GREEN, maxw=W * 0.19)
    P.rect(W * 0.1, H * 0.575, W * 0.8, H * 0.19, GREEN)
    P.text("CENTRE D'ACCUEIL · RÉSERVE FAUNIQUE · VISITOR CENTRE", 'oswald', H * 0.115, W / 2, H * 0.67, CREAM, maxw=W * 0.76, track=2)
    P.text('ESSENCE · APPÂTS · BUREAU DE POSTE · EST. 1931', 'barlow', H * 0.068, W / 2, H * 0.825, 0x2a2018, maxw=W * 0.7, track=3)  # r10-posters: clear of the frame


def d_tc(P, W, H, ink):
    """the reserve's routed sign by the lot (white = routed and painted)"""
    P.rect(H * 0.045, H * 0.045, W - H * 0.09, H - H * 0.09, ink, line=H * 0.016)
    P.text('RÉSERVE FAUNIQUE DU LAC KETTLE', 'oswald', H * 0.075, W / 2, H * 0.15, ink, maxw=W * 0.8, track=3)
    P.text("CENTRE D'ACCUEIL", 'alfa', H * 0.165, W / 2, H * 0.32, ink, maxw=W * 0.84)
    P.rect(W * 0.22, H * 0.455, W * 0.56, H * 0.014, ink)
    P.text('VISITOR CENTRE', 'alfa', H * 0.165, W / 2, H * 0.59, ink, maxw=W * 0.84)
    P.text('KETTLE LAKE WILDLIFE RESERVE', 'oswald', H * 0.075, W / 2, H * 0.755, ink, maxw=W * 0.8, track=3)
    P.text('Information · Permis · Cartes   —   Information · Permits · Maps', 'barlow', H * 0.06, W / 2, H * 0.875, ink, maxw=W * 0.84)


def d_jobboard(P, W, H):
    P.text('BABILLARD · JOB BOARD', 'oswald', H * 0.46, W / 2, H * 0.4, CREAM, maxw=W * 0.9, track=3)
    P.text('contrats · contracts — demandez au comptoir · ask at the counter', 'barlow', H * 0.2, W / 2, H * 0.8, 0xd9c9a0, maxw=W * 0.9)


def d_camp(P, W, H):
    P.rect(W * 0.035, W * 0.035, W - W * 0.07, H - W * 0.07, CREAM, line=W * 0.01)
    P.text('CAMPING', 'alfa', H * 0.1, W / 2, H * 0.1, CREAM, maxw=W * 0.86)
    P.text("DOUG'S LAKESIDE · AU BORD DU LAC", 'oswald', H * 0.043, W / 2, H * 0.19, 0xe2b94a, maxw=W * 0.86)
    P.rect(W * 0.12, H * 0.235, W * 0.76, H * 0.006, CREAM)
    rules = [('Silence après 23 h', 'Quiet after 11 pm'), ('Feux dans les foyers seulement', 'Fires in the rings only'),
             ('Bois local seulement', 'Buy local wood'), ('Barrez votre glacière', 'Lock your cooler'),
             ('Les ours savent lire', 'Bears can read'), ('Départ : quand vous voulez', 'Checkout: whenever'), ('Payez Doug', 'Pay Doug')]
    y = H * 0.29
    for fr, en in rules:
        P.text(fr, 'barlow', H * 0.042, W / 2, y, CREAM, maxw=W * 0.86)
        P.text(en, 'barlow', H * 0.034, W / 2, y + H * 0.041, 0xc9bb94, maxw=W * 0.86)
        y += H * 0.096


def d_bait(P, W, H):
    P.rect(H * 0.05, H * 0.05, W - H * 0.1, H - H * 0.1, 0x24507a, line=H * 0.03)
    P.text('APPÂTS', 'alfa', H * 0.3, W / 2, H * 0.3, 0x24507a, maxw=W * 0.84)
    P.text('BAIT', 'oswald', H * 0.2, W / 2, H * 0.58, 0x2a1e16)
    P.text('vers vivants · live worms · ménés · minnows', 'barlow', H * 0.1, W / 2, H * 0.8, 0x2a1e16, maxw=W * 0.84)


def d_logs(P, W, H):
    P.text('BOIS DE CHAUFFAGE', 'oswald', H * 0.2, W / 2, H * 0.24, 0x8c2a1e, maxw=W * 0.88)
    P.text('FIREWOOD', 'alfa', H * 0.26, W / 2, H * 0.52, 0x2a1e16, maxw=W * 0.88)
    P.text('déposez les bûches au quai · drop logs at the deck', 'barlow', H * 0.11, W / 2, H * 0.8, 0x2a1e16, maxw=W * 0.88)


def d_forge(P, W, H, ink):
    P.text('FORGE · CHAUD · HOT', 'serifb', H * 0.55, W / 2, H * 0.5, ink, maxw=W * 0.9)


def d_site(P, W, H):
    P.text('7', 'alfa', H * 0.7, W / 2, H * 0.5, CREAM)


def en_ice(P, W, H):
    P.rect(W * 0.06, H * 0.07, W * 0.88, H * 0.5, 0x2659a3)
    P.rect(W * 0.09, H * 0.095, W * 0.82, H * 0.45, 0xeef2f6, line=W * 0.006)
    P.text('GLACE', 'alfa', H * 0.2, W / 2, H * 0.25, 0xf4f7fa, maxw=W * 0.76)
    P.text('ICE', 'oswald', H * 0.14, W / 2, H * 0.44, 0xf4f7fa)
    P.text('SACS · BAGS  2,99 $', 'oswald', H * 0.075, W / 2, H * 0.67, 0x1c3f78, maxw=W * 0.86)
    P.text("servez-vous, payez à l'intérieur", 'barlow', H * 0.05, W / 2, H * 0.78, 0x2a2a2a, maxw=W * 0.86)
    P.text('help yourself, pay inside', 'barlow', H * 0.05, W / 2, H * 0.85, 0x2a2a2a, maxw=W * 0.86)


def en_phone(P, W, H):
    P.rect(0, 0, W, H * 0.2, 0x1f3a7a)
    P.text('TÉLÉPHONE', 'oswald', H * 0.1, W / 2, H * 0.1, 0xf2f2ee, maxw=W * 0.86)
    rows = [('Appels locaux · Local calls', '25¢'), ('Interurbain · Long distance', '0'), ('Opératrice · Operator', '0'), ('Urgence · Emergency', '911')]
    for i, (a, b) in enumerate(rows):
        y = H * (0.31 + i * 0.13)
        P.text(a, 'barlow', H * 0.055, W * 0.08, y, 0x1c1c1c, anchor='lm', maxw=W * 0.66)
        P.text(b, 'oswald', H * 0.06, W * 0.92, y, 0x8c2a1e, anchor='rm')
    P.hline(W * 0.08, H * 0.84, W * 0.84, 0x1c1c1c, H * 0.006)
    P.text('Déposez la pièce · Insert coin', 'barlow', H * 0.05, W / 2, H * 0.91, 0x1c1c1c, maxw=W * 0.84)


def en_mail(P, W, H):
    P.rect(H * 0.08, H * 0.08, W - H * 0.16, H - H * 0.16, 0xf0e8d6, line=H * 0.03)
    P.text('POSTE · MAIL', 'oswald', H * 0.4, W / 2, H * 0.4, 0xf4ecda, maxw=W * 0.86, track=2)
    P.text('R.R. 2 — CHEMIN DU LAC', 'barlow', H * 0.18, W / 2, H * 0.74, 0xf4ecda, maxw=W * 0.86, track=2)


def en_post(P, W, H):
    P.rect(H * 0.07, H * 0.07, W - H * 0.14, H - H * 0.14, 0xf0e8d6, line=H * 0.025)
    P.text('BUREAU DE POSTE', 'oswald', H * 0.33, W / 2, H * 0.37, 0xf4ecda, maxw=W * 0.86, track=2)
    P.text('POST OFFICE', 'oswald', H * 0.24, W / 2, H * 0.7, 0xf4ecda, maxw=W * 0.86, track=4)


def en_pump(P, W, H):
    P.rect(W * 0.1, H * 0.06, W * 0.8, H * 0.32, 0xe9e2d0)
    P.rect(W * 0.1, H * 0.06, W * 0.8, H * 0.32, 0x2a2420, line=W * 0.012)
    for i, (a, b) in enumerate((('0 0 1 4', 'LITRES'), ('0 0 2 1', '$  CENTS'))):
        P.text(a, 'courier', H * 0.06, W * 0.5, H * (0.13 + i * 0.15), 0x1c1c1c)
        P.text(b, 'barlow', H * 0.034, W * 0.5, H * (0.19 + i * 0.15), 0x5a5048)
    P.text('BORÉAL', 'serif', H * 0.1, W / 2, H * 0.5, 0xf2ead6, maxw=W * 0.84)
    P.text('ESSENCE', 'oswald', H * 0.055, W / 2, H * 0.62, 0xf2ead6, track=3)
    P.text('GASOLINE', 'oswald', H * 0.055, W / 2, H * 0.69, 0xf2ead6, track=3)
    P.text('ordinaire · regular', 'barlow', H * 0.04, W / 2, H * 0.78, 0xf2ead6)


def n_dogs(P, W, H):
    P.text('Chiens de traîneau', 'caveat', H * 0.115, W / 2, H * 0.13, BLUE_INK, maxw=W * 0.9)
    P.text('à vendre!', 'caveat', H * 0.115, W / 2, H * 0.25, BLUE_INK)
    for i, s in enumerate(['Sled dogs for sale', '3 huskies, harnais inclus', 'harness included', 'demandez Lucien, rang 6']):
        P.text(s, 'caveat', H * 0.075, W / 2, H * (0.42 + i * 0.1), BLUE_INK, maxw=W * 0.9)
    P.text('555-0177', 'caveat', H * 0.1, W / 2, H * 0.86, 0xa0201c)


def n_bears(P, W, H):
    P.text('AVIS · NOTICE', 'courier', H * 0.075, W / 2, H * 0.1, INK)
    P.hline(W * 0.12, H * 0.16, W * 0.76, INK, 1)
    for i, s in enumerate(['NE NOURRISSEZ PAS', 'LES OURS.', 'DO NOT FEED', 'THE BEARS.']):
        P.text(s, 'courier', H * 0.075, W / 2, H * (0.26 + i * 0.09 + (0.04 if i > 1 else 0)), INK, maxw=W * 0.88)
    P.text('— la Direction', 'courier', H * 0.05, W * 0.9, H * 0.66, INK, anchor='rm')
    P.text('...ni les autres choses.', 'caveat', H * 0.075, W / 2, H * 0.79, PENCIL, maxw=W * 0.9, rot=3)
    P.text('...or the other things.', 'caveat', H * 0.075, W / 2, H * 0.89, PENCIL, maxw=W * 0.9, rot=3)


def n_forge(P, W, H):
    for i, (s, c) in enumerate([('Lachance — chaîne', BLUE_INK), ('4 fers — Gagnon', BLUE_INK), ('fer de hache, Doug ???', BLUE_INK)]):
        P.text(s, 'caveat', H * 0.16, W * 0.06, H * (0.15 + i * 0.2), c, anchor='lm', maxw=W * 0.9)
    P.hline(W * 0.06, H * 0.71, W * 0.55, PENCIL, 1.2)
    P.text('charbon : 2 sacs', 'caveat', H * 0.15, W * 0.06, H * 0.84, PENCIL, anchor='lm')


def n_worms(P, W, H):
    P.text('VERS', 'brushhand', H * 0.3, W / 2, H * 0.2, 0xa31c18, maxw=W * 0.9)
    P.text('WORMS', 'brushhand', H * 0.2, W / 2, H * 0.45, 0x161412, maxw=W * 0.9)
    P.hline(W * 0.12, H * 0.58, W * 0.76, 0x161412, H * 0.012)
    P.text('gros vers · crawlers  4,50 $', 'brushhand', H * 0.1, W / 2, H * 0.68, 0x161412, maxw=W * 0.88)
    P.text("ménés · minnows : à l'intérieur", 'brushhand', H * 0.09, W / 2, H * 0.79, 0x161412, maxw=W * 0.88)
    P.text('voir Odile', 'brushhand', H * 0.1, W / 2, H * 0.9, 0xa31c18)


def n_honour(P, W, H):
    P.text('BOIS 5 $', 'brushhand', H * 0.28, W / 2, H * 0.2, 0x161412, maxw=W * 0.9)
    P.text('WOOD $5', 'brushhand', H * 0.2, W / 2, H * 0.42, 0x161412)
    P.text("boîte d'honneur · honour box", 'brushhand', H * 0.11, W / 2, H * 0.6, 0x161412, maxw=W * 0.9)
    P.text('Doug vous surveille', 'brushhand', H * 0.11, W / 2, H * 0.75, 0xa31c18, maxw=W * 0.9)
    P.text('(pas vraiment)', 'caveat', H * 0.11, W / 2, H * 0.88, PENCIL)


def n_bundle(P, W, H):
    P.text('BOIS DE FEU DE CAMP', 'oswald', H * 0.15, W / 2, H * 0.18, 0x1f3a22, maxw=W * 0.9)
    P.text('CAMPFIRE WOOD', 'oswald', H * 0.15, W / 2, H * 0.38, 0x1f3a22, maxw=W * 0.9)
    P.rect(W * 0.06, H * 0.55, W * 0.88, H * 0.3, 0x1f3a22)
    P.text('BOIS LOCAL · LOCAL WOOD', 'barlow', H * 0.15, W / 2, H * 0.7, 0xeedc80, maxw=W * 0.84)


def stencil(key, w_m, h_m, ppm, lines, seed):
    """spray-stencilled letters straight on the cookhouse boards (alpha: the boards show between the letters)"""
    if key in CUT_SIGNS: return  # r12-fonts
    W, H = size_px(w_m, h_m, ppm)
    def dr(P, W_, H_, ink):
        for s, face, sz, y in lines: P.text(s, face, H_ * sz, W_ / 2, H_ * y, ink, maxw=W_ * 0.94, track=4)
    M = SK._mask(W, H, dr)
    over = np.asarray(Image.fromarray((M * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(ppm * 0.0025)), np.float32) / 255
    g = PK.tile(PK._opacity('SurfaceImperfections007')[..., None], W, H, 0.6, seed * 13, seed * 7)[..., 0]
    al = np.clip(np.maximum(M, over * 0.35) * (1 - np.clip(g, 0, 1) * 0.7) * 0.88, 0, 1)
    rgbv = np.zeros((H, W, 3), np.float32) + np.array([0.15, 0.13, 0.12], np.float32)
    out = Image.fromarray((rgbv * 255).astype(np.uint8)).convert('RGBA'); out.putalpha(Image.fromarray((al * 255).astype(np.uint8)))
    put(key, out, w_m, h_m, []); SIGN_KEYS.add(key)


def trail_map(key, w_m, ppm=900):
    """the trail-map board's print: the reserve's own header and key over the real 1939 park map (Quebec Department of
    Mines and Fisheries), the 'you are here' sticker on it, behind plexi on the kiosk (sun-faded a little)"""
    src = img('ia_laurentides_map_1939')                       # page n13: the park half of the spread, turned to read
    src = src.crop((436, 0, src.width, src.height)).transpose(Image.ROTATE_270)
    src = src.crop((int(src.width * 0.012), 0, src.width, int(src.height * 0.94)))
    head = 0.15
    map_h = w_m * src.height / src.width
    h_m = map_h + head + 0.05
    W, H = size_px(w_m, h_m, ppm)
    P = Panel(W, H, 0xf1ead8)
    hh = head * ppm
    P.rect(0, 0, W, hh, GREEN)
    P.text('SENTIERS ET CAMPS · TRAILS AND CAMPS', 'oswald', hh * 0.36, W / 2, hh * 0.36, CREAM, maxw=W * 0.92, track=3)
    P.text('Réserve faunique · Wildlife Reserve   —   carte du parc, 1939 · the park map of 1939', 'barlow', hh * 0.2, W / 2, hh * 0.76, 0xd8cfae, maxw=W * 0.92)
    mp = printed(src.resize((int(W * SS), int(map_h * ppm * SS)), Image.LANCZOS), sat=1.0, con=1.04)
    P.paste(mp, 0, hh)
    # the red 'you are here' dot sticker where Route 54 comes in at the south end
    fx, fy = 0.628, hh + map_h * ppm * 0.955
    P.ellipse(W * fx - W * 0.018, fy - W * 0.018, W * 0.036, W * 0.036, 0xc81e1e)
    P.ellipse(W * fx - W * 0.006, fy - W * 0.006, W * 0.012, W * 0.012, 0xf4efe4)
    P.rect(W * fx + W * 0.024, fy - hh * 0.13, W * 0.2, hh * 0.26, 0xc81e1e)
    P.text('VOUS ÊTES ICI · YOU ARE HERE', 'oswald', hh * 0.15, W * fx + W * 0.124, fy, 0xf8f2e4, maxw=W * 0.19)
    P.text("Carte : Le Parc national des Laurentides, ministère des Mines et des Pêcheries du Québec, 1939 (domaine public)", 'barlow', H * 0.018, W / 2, H - 0.025 * ppm, 0x3a342c, maxw=W * 0.95)
    im = PK.age(P.image(), paper='Paper001', grain_k=0.5, fade=0.18, yellow=0.15, seed=61)
    put(key, im, w_m, h_m, ['ia_laurentides_map_1939']); SIGN_KEYS.add(key)


def build_signs():
    # ---- the store, now the reserve's tourist centre
    sign('sg_store', 5.6, 1.15, 300, SK.painted, 0xe4d6b0, d_store, seed=71, wear=0.25, grime=0.35, fade=0.08, runs=0.4, planks=0.19, uses=['acg_PaintedWood008A', 'acg_PaintedWood009B'])
    sign('tc_sign', 2.4, 1.2, 450, SK.routed, 0x5a3a26, 0xead9a6, d_tc, seed=73, grime=0.25, uses=['acg_PaintedWood007C'])
    trail_map('tc_map', 1.2)
    sign('sg_jobboard', 1.2, 0.18, 900, SK.painted, 0x4f3322, d_jobboard, seed=75, wear=0.15, grime=0.2, uses=['acg_PaintedWood008A', 'acg_PaintedWood009B'])
    sign('sg_bait', 0.4, 0.2, 1100, SK.painted, 0xe6dcc0, d_bait, seed=77, wear=0.12, grime=0.25, uses=['acg_PaintedWood008A', 'acg_PaintedWood009B'])
    sign('sg_bait_wide', 0.72, 0.2, 1000, SK.painted, 0xe6dcc0, d_bait, seed=78, wear=0.1, grime=0.2, uses=['acg_PaintedWood008A', 'acg_PaintedWood009B'])
    sign('sg_logs', 0.8, 0.32, 800, SK.painted, 0xe4d8b8, d_logs, seed=79, wear=0.3, grime=0.4, runs=0.5, fade=0.1, uses=['acg_PaintedWood008A', 'acg_PaintedWood009B'])
    sign('sg_ice', 0.86, 0.95, 520, SK.enamel, 0xf1f2ee, en_ice, seed=81, chips=0.35, grime=0.12, uses=['acg_PaintedMetal010', 'acg_PaintedMetal012'])
    sign('sg_phone', 0.14, 0.19, 1600, SK.enamel, 0xdcdcd6, en_phone, seed=83, chips=0.3, grime=0.2, uses=['acg_PaintedMetal010', 'acg_PaintedMetal012'])
    sign('sg_mail', 0.6, 0.15, 1000, SK.enamel, 0xa82a22, en_mail, seed=85, chips=0.4, grime=0.2, uses=['acg_PaintedMetal010', 'acg_PaintedMetal012'])
    sign('sg_post', 0.72, 0.2, 900, SK.enamel, 0xa82a22, en_post, seed=87, chips=0.25, grime=0.1, uses=['acg_PaintedMetal010', 'acg_PaintedMetal012'])
    sign('sg_pump', 0.3, 0.56, 1000, SK.enamel, 0xa82a22, en_pump, seed=89, chips=0.5, grime=0.3, uses=['acg_PaintedMetal010', 'acg_PaintedMetal012'])
    out = dict(paper='Cardboard004', grain_k=1.0, crease=0.4, streak=0.4)
    note('sg_wormcard', 0.42, 0.31, n_worms, ppm=1000, bg=0xc9a272, fade=0.1, seed=91, uses=['acg_Cardboard004'], **out)
    note('sg_honour', 0.27, 0.16, n_honour, ppm=1400, bg=0xc9a272, fade=0.15, seed=93, uses=['acg_Cardboard004'], **out)
    # ---- the job board's old notes
    note('nt_dogs', 0.15, 0.18, n_dogs, ppm=1600, bg=0xf6f3ea, paper='Paper001', fade=0.12, crease=0.3, seed=95)
    note('nt_bears', 0.15, 0.19, n_bears, ppm=1600, bg=0xf2eedf, paper='Paper001', fade=0.2, crease=0.5, yellow=0.4, seed=97)
    note('nb_bundle', 0.16, 0.08, n_bundle, ppm=1600, bg=0xeedc80, paper='Paper001', fade=0.1, seed=99)
    # ---- the camp, the forge, Camp Kettle
    sign('sg_camp_rules', 0.66, 0.77, 750, SK.painted, 0x2c4a36, d_camp, seed=101, wear=0.35, grime=0.35, runs=0.5, fade=0.12, planks=0.128, uses=['acg_PaintedWood008A', 'acg_PaintedWood009B'])
    sign('sg_site7', 0.08, 0.08, 1600, SK.painted, 0x2c4a36, d_site, seed=103, wear=0.3, grime=0.3, uses=['acg_PaintedWood008A', 'acg_PaintedWood009B'])
    sign('sg_forge', 0.7, 0.18, 900, SK.burned, d_forge, seed=105, uses=['acg_PaintedWood007C'])
    note('nt_forge', 0.22, 0.12, n_forge, ppm=1500, bg=0xeee6d2, paper='Paper001', fade=0.25, crease=0.6, specks=0.5, yellow=0.5, seed=107)
    stencil('st_kettle', 0.9, 0.22, 700, [('RANG 4 TIMBER CO.', 'courier', 0.42, 0.33), ('CAMP 3 — KETTLE', 'courier', 0.3, 0.78)], 109)


# ================================================================== r10-posters follow-up: the town (Grosnez)
TOWN = os.path.join(GAME, 'public', 'assets', 'textures', 'town')


def mural(ppm=200):
    """the ghost sign on the hardware's side wall (10.4 x 3.25 m): a 1939 tourist ad for the Laurentides park, its two
    pictures the real covers of the Quebec government's brochure (public domain), the words in OFL type, painted on
    the brick decades ago and weathered back to it (alpha: where the paint has gone, the brick shows)"""
    w_m, h_m = 10.4, 3.25
    W, H = size_px(w_m, h_m, ppm)
    P = Panel(W, H, 0x2c1d14)
    pad = H * 0.05
    P.rect(H * 0.02, H * 0.02, W - H * 0.04, H - H * 0.04, 0xd9822b, line=H * 0.012)
    left = img('ia_laurentides_cover_1939a', (0.0, 0.0, 1.0, 0.955))
    lh = H - 2 * pad; lw = lh * left.width / left.height
    P.paste(printed(left.resize((int(lw * SS), int(lh * SS)), Image.LANCZOS), sat=1.05, con=1.05, bright=1.25), pad, pad)
    right = img('ia_laurentides_cover_1939b', (0.0, 0.3, 1.0, 0.955))
    rw = lh * right.width / right.height
    P.paste(printed(right.resize((int(rw * SS), int(lh * SS)), Image.LANCZOS), sat=1.05, con=1.05, bright=1.15), W - pad - rw, pad)
    x0, x1 = pad * 2 + lw, W - pad * 2 - rw
    cx, tw = (x0 + x1) / 2, (x1 - x0) * 0.94
    P.text('PARC  NATIONAL', 'limelight', H * 0.2, cx, H * 0.2, 0xd9822b, maxw=tw, track=4)
    P.text('DES  LAURENTIDES', 'limelight', H * 0.2, cx, H * 0.42, 0xd9822b, maxw=tw, track=4)
    P.rect(x0 + tw * 0.15, H * 0.565, tw * 0.7, H * 0.012, 0xe8dcc0)
    P.text('le paradis des pêcheurs · the fisherman\'s paradise', 'barlow', H * 0.095, cx, H * 0.665, 0xe8dcc0, maxw=tw)
    P.text('CAMPS · CHALETS · PERMIS DE PÊCHE  —  PAR LA ROUTE 54', 'oswald', H * 0.075, cx, H * 0.82, 0xe8dcc0, maxw=tw, track=3)
    a = np.asarray(P.image().convert('RGB'), np.float32) / 255
    # decades of sun: chalky and pale
    a = a * 0.72 + np.array([0.82, 0.78, 0.7], np.float32) * 0.28 * (0.5 + 0.5 * a)
    # the paint gone back to the brick: the real flaking of PaintedWood009B (big patches) and SurfaceImperfections003
    w9 = PK.stock('PaintedWood009B', W, H, 0.55, 300, 120)
    flake = np.clip((0.16 - SK._sat(w9)) / 0.04, 0, 1)
    g = PK.tile(PK._opacity('SurfaceImperfections003')[..., None], W, H, 0.7, 40, 80)[..., 0]
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    al = np.clip(0.92 - flake * 0.8 - np.clip(g, 0, 1) * 0.3 - 0.12 * yy, 0, 1)
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    out.putalpha(Image.fromarray((al * 255).astype(np.uint8)))
    p = os.path.join(TOWN, 'mural_laurentides.webp'); out.save(p, quality=88, method=6, alpha_quality=90)
    USES['town_mural'] = ['ia_laurentides_cover_1939a', 'ia_laurentides_cover_1939b', 'acg_PaintedWood009B', 'acg_SurfaceImperfections003']
    print('mural', out.size, os.path.getsize(p) // 1024, 'KB')
    return out


def town_weather():
    """the real weathering layers the town's runtime sign painter (src/places/town/signs.ts) lays over its boards:
    sign_wear.webp (bare grey wood where paint wore through, PaintedWood009B), enamel_chips.webp (chips to the steel,
    PaintedMetal010) and sign_grime.webp (SurfaceImperfections003); 512 px tiles, RGBA"""
    N = 512
    w9 = PK.stock('PaintedWood009B', N, N, 0.5)
    m = np.clip((0.21 - SK._sat(w9)) / 0.05, 0, 1)
    L = PK._lum(w9); L = L / max(1e-3, L.mean())
    bare = np.array([0.56, 0.53, 0.48], np.float32) * np.clip(1 + (L - 1) * 1.6, 0.5, 1.4)[..., None]
    o = Image.fromarray((np.clip(bare, 0, 1) * 255).astype(np.uint8)).convert('RGBA'); o.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
    o.save(os.path.join(TOWN, 'sign_wear.webp'), quality=88, alpha_quality=90)
    s = PK.stock('PaintedMetal010', N, N, 0.5)
    Ls = PK._lum(s)
    chip = np.clip((0.62 - Ls) / 0.1, 0, 1)
    ring = np.asarray(Image.fromarray((chip * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    col = s * chip[..., None] + np.array([0.07, 0.07, 0.08], np.float32) * (1 - chip[..., None])
    o = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert('RGBA'); o.putalpha(Image.fromarray((ring * 255).astype(np.uint8)))
    o.save(os.path.join(TOWN, 'enamel_chips.webp'), quality=88, alpha_quality=90)
    g = PK.tile(PK._opacity('SurfaceImperfections003')[..., None], N, N, 0.5)[..., 0]
    o = Image.new('RGBA', (N, N), (58, 44, 30, 0)); o.putalpha(Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)))
    o.save(os.path.join(TOWN, 'sign_grime.webp'), quality=88, alpha_quality=90)
    print('town weather layers', N)


def paper_scan():
    """r10-posters: the real paper the job board's contract notes are painted on at runtime (src/ui/paper.ts,
    `real: true`): Paper001's fibres with SurfaceImperfections007's specks, a neutral multiply layer (1 = white)."""
    W, H = 512, 680
    s = PK.stock('Paper001', W, H, 0.55, 211, 87)
    L = PK._lum(s); L = L / max(1e-3, L.mean())
    L = np.clip(1 + (L - 1) * 2.2, 0.7, 1.25)
    g = PK.tile(PK._opacity('SurfaceImperfections007')[..., None], W, H, 0.6, 40, 300)[..., 0]
    v = np.clip(L * 0.965, 0, 1) * (1 - 0.05 * np.clip(g, 0, 1))
    rgb = np.stack([v, v * 0.995, v * 0.985], -1)
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(os.path.join(GAME, 'public', 'assets', 'textures', 'places', 'paper_scan.webp'), quality=86)
    USES['paper_scan'] = ['acg_Paper001', 'acg_SurfaceImperfections007']
    print('paper scan', W, H)


def build():
    fetch_all()
    # ---- the store / tourist centre interior
    poster('st_poster_a', 'wpa_bighorn', (0.021, 0.02, 0.979, 0.981), 0.5, paper='Paper001', fade=0.12, crease=0.45, yellow=0.25, tape=('tl', 'tr'), seed=3)
    poster('st_poster_b', 'wpa_deer', (0.063, 0.123, 0.91, 0.887), 0.46, paper='Paper001', fade=0.16, crease=0.5, yellow=0.3, folds=(1, 1), seed=5)
    calendar('st_calendar', 'pc_moraine', (0.02, 0.02, 0.98, 0.92), 0.32, 0.5, 10, 'MAGASIN GÉNÉRAL PRUNEAU', 'Centre d\'accueil de la réserve faunique · Visitor centre', paper='Paper001', fade=0.06, crease=0.25, seed=7)
    poster('st_map', 'map_champlain_1612', (0, 0, 1, 1), 0.7, ppm=1200, paper='Paper001', fade=0.1, crease=0.6, folds=(1, 3), yellow=0.5, tape=('tl', 'tr', 'bl', 'br'), seed=9)
    clipping('clip_wildman_1907', 'news_wildman_1907', (0.15, 0.0, 0.725, 0.995), 0.1, paper='Paper002', fade=0.2, yellow=0.9, crease=0.7, specks=0.3, seed=11)
    clipping('clip_hairyman_1885', 'news_hairyman_1885', (0.012, 0.0, 0.575, 1.0), 0.09, paper='Paper002', fade=0.25, yellow=1.0, crease=0.8, specks=0.4, seed=13)
    # ---- the porch bulletin board (outdoors: rain runs, sun fade)
    out = dict(paper='Paper001', streak=0.5, rings=0.2, crease=0.6)
    flyer('fl_dog', 0.216, 0.279, fl_dog, ['ph_beagle'], ppm=2000, tabs=(7, (1, 4)), fade=0.15, seed=21, **out)
    flyer('fl_puppies', 0.2, 0.26, fl_puppies, ['ph_puppies'], ppm=2000, tabs=(6, (0, 2, 3)), fade=0.25, bg=0xf7f0da, seed=22, **out)
    flyer('fl_moose', 0.216, 0.279, fl_moose, ['ph_moose', 'fsa_deerhunter', 'det_gogebic'], ppm=2000, fade=0.3, folds=(1, 0), seed=23, **out)
    flyer('fl_derby', 0.216, 0.279, fl_derby, ['det_bass', 'ci_trout'], ppm=2000, tabs=(7, (2,)), fade=0.2, seed=24, **out)
    flyer('fl_bingo', 0.2, 0.26, fl_bingo, ['fsa_bingo'], ppm=2000, fade=0.3, bg=0xeedcd0, seed=25, **out)
    flyer('fl_dance', 0.216, 0.279, fl_dance, ['fsa_dance_c', 'fsa_dance'], ppm=2000, fade=0.2, seed=26, **out)
    flyer('fl_carnival', 0.28, 0.43, fl_carnival, ['fsa_carnival', 'fsa_carnival2', 'fsa_snowshoe'], ppm=1700, fade=0.15, crease=0.5, seed=27, paper='Paper001', streak=0.4, rings=0.1)
    flyer('fl_icefish', 0.216, 0.279, fl_icefish, ['fsa_icefish', 'ci_trout'], ppm=2000, fade=0.25, bg=0xede8dc, seed=28, **out)
    flyer('fl_lumber', 0.216, 0.279, fl_lumber, ['fsa_lumberjack'], ppm=2000, fade=0.45, yellow=0.5, specks=0.4, seed=29, paper='Paper001', crease=0.7, streak=0.3)
    poster('fl_fireposter', 'wpa_fire', (0.0, 0.0, 1.0, 0.985), 0.24, ppm=1300, fade=0.3, yellow=0.4, torn=('br',), seed=26, **out)
    poster('fl_faded', 'wpa_clean', (0.047, 0.052, 0.941, 0.949), 0.22, ppm=1300, fade=0.85, yellow=0.8, specks=0.5, torn=('bl',), seed=27, paper='Paper001', streak=0.9, crease=0.9)
    flyer('fl_card1', 0.089, 0.051, card_taxi, ['fsa_deerheads'], ppm=3000, fade=0.2, seed=28, paper='Paper001', crease=0.3)
    flyer('fl_card2', 0.089, 0.051, card_body, ['fsa_truck'], ppm=3000, fade=0.3, seed=29, paper='Paper001', crease=0.3)
    # ---- r12-fonts: more real posters (LoC WPA Federal Art Project, public domain), for the store, the museum, the kiosks
    poster('wpa_seeamerica', 'wpa_seeamerica', (0.06, 0.115, 0.94, 0.875), 0.42, fade=0.12, crease=0.4, yellow=0.3, tape=('tl', 'tr'), seed=48)
    poster('wpa_yellowstone', 'wpa_yellowstone', (0.025, 0.012, 0.975, 0.872), 0.42, fade=0.15, crease=0.45, yellow=0.25, tape=('tl', 'tr', 'bl'), seed=49)
    # ---- the forge lean-to and Camp Kettle (the camp's calendar stopped at April 1951, the month the camp closed)
    calendar('forge_cal', 'pc_tadousac', (0.02, 0.02, 0.98, 0.92), 0.2, 0.3, 3, 'QUINCAILLERIE PRUNEAU', 'Outils · ferronnerie · Tools and hardware', paper='Paper001', fade=0.35, crease=0.5, yellow=0.5, specks=0.4, seed=31)
    poster('kettle_poster', 'wpa_fire', (0.0, 0.0, 1.0, 0.985), 0.32, fade=0.45, yellow=0.7, crease=0.9, specks=0.5, torn=('bl', 'tr'), seed=33, paper='Paper001')
    calendar('kettle_cal', 'pc_emerald', (0.02, 0.02, 0.98, 0.92), 0.27, 0.4, 4, 'RANG 4 TIMBER CO.', 'Bois de pulpe · Pulpwood · Lac Noir, Qué.', year='1951', paper='Paper001', fade=0.55, crease=0.7, yellow=0.9, specks=0.6, rings=0.4, seed=35)
    # ---- for the museum, statue and gift shop (src/places/posters.ts POSTER_KEYS): framed prints, plates, photos, posters
    framed('pr_moose_wolves', 'ci_moose', (0, 0, 1, 1), 0.5, paper='Paper001', fade=0.08, yellow=0.4, seed=41)
    framed('pr_brook_trout', 'ci_trout', (0, 0, 1, 1), 0.46, paper='Paper001', fade=0.08, yellow=0.4, seed=42)
    framed('pr_loon_stereo', 'pl_loon', (0.01, 0.02, 0.99, 0.98), 0.18, ppm=2000, fade=0.1, seed=43)
    framed('ph_bear_1916', 'ph_bear', (0.03, 0.04, 0.97, 0.94), 0.25, ppm=1600, fade=0.1, yellow=0.6, seed=44)
    poster('wpa_dontkill', 'wpa_dontkill', (0.023, 0.019, 0.978, 0.98), 0.46, fade=0.12, crease=0.4, yellow=0.25, tape=('tl', 'tr'), seed=45)
    poster('wpa_gamecrop', 'wpa_gamecrop', (0.067, 0.044, 0.934, 0.968), 0.46, fade=0.15, crease=0.4, yellow=0.3, tape=('tl', 'tr'), seed=46)
    poster('wpa_protect', 'wpa_protect', (0.047, 0.049, 0.94, 0.954), 0.46, fade=0.12, crease=0.4, yellow=0.25, tape=('tl', 'tr'), seed=47)
    build_signs()  # r10-posters follow-up: the lettered signs, in their own atlas (signs.webp)
    if '--only-signs' not in sys.argv:
        mural(); town_weather(); paper_scan()  # the town's ghost sign, the weathering layers its sign painter uses, the notes' paper
    return PRINTS


def pack(ims, width=2048, gutter=3):
    order = sorted(ims, key=lambda k: (-ims[k][0].height, -ims[k][0].width))
    x = y = rh = 0; idx = {}
    for k in order:
        w, h = ims[k][0].size
        if x + w + gutter * 2 > width: x = 0; y += rh + gutter * 2; rh = 0
        idx[k] = [x + gutter, y + gutter, w, h]; x += w + gutter * 2; rh = max(rh, h)
    H = (y + rh + gutter * 2 + 3) // 4 * 4
    out = Image.new('RGBA', (width, H), (0, 0, 0, 0))
    for k, (x, y, w, h) in idx.items():
        im = ims[k][0]
        # bleed each print's colour (not its alpha) into the gutter so mip levels don't pick up black
        big = im.resize((w + 2 * gutter, h + 2 * gutter), Image.LANCZOS)
        big.putalpha(0); out.paste(big, (x - gutter, y - gutter))
        out.paste(im, (x, y))
    return out, idx


if __name__ == '__main__':
    ims = build()
    if '--only-signs' in sys.argv:  # quick look while tuning the signs
        sheet, idx = pack({k: v for k, v in ims.items() if k in SIGN_KEYS})
        p = sys.argv[sys.argv.index('--only-signs') + 1]
        bg = Image.new('RGBA', sheet.size, (92, 84, 74, 255)); bg.alpha_composite(sheet); bg.convert('RGB').save(p)
        print('signs sheet', p, sheet.size); sys.exit()
    # two atlases: the prints (posters.webp) and the signs (signs.webp)
    post, sg = {k: v for k, v in ims.items() if k not in SIGN_KEYS}, {k: v for k, v in ims.items() if k in SIGN_KEYS}
    def tall(part, width=2048, gutter=3):  # r12-fonts: the packed height, without drawing
        x = y = rh = 0
        for k in sorted(part, key=lambda k: (-part[k][0].height, -part[k][0].width)):
            w, h = part[k][0].size
            if x + w + gutter * 2 > width: x = 0; y += rh + gutter * 2; rh = 0
            x += w + gutter * 2; rh = max(rh, h)
        return y + rh + gutter * 2
    while tall(post) > 4096:  # r12-fonts: keep each atlas within 4096 px; the overflow (the largest prints) rides in signs.webp (matte too)
        k = max(post, key=lambda k: post[k][0].width * post[k][0].height); sg[k] = post.pop(k)
        print('  overflow to signs.webp:', k)
    atl = [('posters.webp', post), ('signs.webp', sg)]
    idx, of, sizes_px, sheets = {}, {}, [], []
    for i, (name, part) in enumerate(atl):
        sheet, ix = pack(part)
        out = os.path.join(os.path.dirname(OUT), name)
        sheet.save(out, quality=90, method=6, alpha_quality=95)
        print(name, sheet.size, os.path.getsize(out) // 1024, 'KB', len(ix), 'prints')
        idx.update(ix); of.update({k: i for k in ix}); sizes_px.append(list(sheet.size)); sheets.append(sheet)
    sizes = {k: v[1] for k, v in ims.items()}
    with open(TS, 'w') as f:
        f.write('// generated by src/places/tools/print/bake_posters.py: pixel rectangles [x, y, w, h] in\n'
                '// public/assets/textures/places/posters.webp (atlas 0) or signs.webp (atlas 1, POSTER_ATLAS_OF), and each\n'
                '// print\'s physical size [w, h] in metres. Do not edit by hand.\n'
                '// Every picture is a real public-domain image and every surface a real CC0 scan (posters_sources.json, CREDITS.md).\n')
        f.write('export const POSTER_RECTS: Record<string, [number, number, number, number]> = %s;\n' % json.dumps(idx, separators=(', ', ': ')))
        f.write('export const POSTER_SIZES: Record<string, [number, number]> = %s;\n' % json.dumps(sizes, separators=(', ', ': ')))
        f.write('export const POSTER_SOURCES: Record<string, string[]> = %s;\n' % json.dumps(USES, separators=(', ', ': ')))
        f.write('export const POSTER_ATLAS_OF: Record<string, number> = %s;\n' % json.dumps({k: v for k, v in of.items() if v}, separators=(', ', ': ')))
        f.write('export const POSTER_ATLASES: [number, number][] = %s;\n' % json.dumps(sizes_px))
        f.write('export const POSTER_ATLAS: [number, number] = [%d, %d];\n' % tuple(sizes_px[0]))
    if '--sheet' in sys.argv:
        p = sys.argv[sys.argv.index('--sheet') + 1]
        for i, sh in enumerate(sheets):
            bg = Image.new('RGBA', sh.size, (92, 84, 74, 255)); bg.alpha_composite(sh)
            q = p if i == 0 else p.replace('.png', '_signs.png'); bg.convert('RGB').save(q)
            print('sheet', q)
