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


def flyer(key, w_m, h_m, draw, uses, ppm=1300, tabs=None, **age):
    W, H = size_px(w_m, h_m, ppm)
    P = Panel(W, H, age.pop('bg', 0xfbfaf6))
    draw(P, W, H)
    im = P.image()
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


def fl_dog(P, W, H):
    P.text('PERDU · LOST', 'oswald', H * 0.085, W / 2, H * 0.075, INK, maxw=W * 0.9)
    pic = photocopy(cover(img('ph_beagle', (0.06, 0.06, 0.96, 0.92)), int(W * 0.84 * SS), int(H * 0.36 * SS), (0.55, 0.55, 1.35)))
    P.paste(pic, W * 0.08, H * 0.14)
    lines = ['Beagle « PISTACHE », 6 ans', 'Collier rouge. Peureuse.', 'Vue près du lac à la Truite.', 'Red collar. Shy, answers to', 'Pistache. Last seen by the lake.']
    for i, s in enumerate(lines): P.text(s, 'courier', H * 0.03, W / 2, H * (0.54 + i * 0.045), INK, maxw=W * 0.88)
    P.text('RÉCOMPENSE · REWARD', 'oswald', H * 0.045, W / 2, H * 0.8, RED, maxw=W * 0.9)
    tabs_text(P, W, H, 7, 'Lise 555-0142')


def fl_puppies(P, W, H):
    P.text('Chiots à donner!', 'caveat', H * 0.09, W / 2, H * 0.08, 0x1a3a8a, maxw=W * 0.92)
    P.text('Free puppies', 'caveat', H * 0.06, W / 2, H * 0.155, 0x1a3a8a)
    pic = photocopy(cover(img('ph_puppies', (0.01, 0.01, 0.99, 0.97)), int(W * 0.84 * SS), int(H * 0.4 * SS), (0.5, 0.45, 1.25)), con=1.3)
    P.paste(pic, W * 0.08, H * 0.21)
    for i, s in enumerate(['Bâtards, 8 semaines', 'propres, vaccinés', 'Rang 4, après le pont']):
        P.text(s, 'caveat', H * 0.05, W / 2, H * (0.67 + i * 0.06), 0x1a3a8a, maxw=W * 0.9)
    tabs_text(P, W, H, 6, 'Gilles 555-0187')


def fl_moose(P, W, H):
    P.rect(0, 0, W, H * 0.16, 0x1f3326)
    P.text('POURVOIRIE DU LAC NOIR', 'oswald', H * 0.05, W / 2, H * 0.055, 0xf2ead6, maxw=W * 0.92)
    P.text('guide de chasse · moose hunting guide', 'barlow', H * 0.032, W / 2, H * 0.115, 0xe0d4b0, maxw=W * 0.92)
    pic = photocopy(cover(img('ph_moose', (0.02, 0.02, 0.98, 0.93)), int(W * SS), int(H * 0.42 * SS), (0.35, 0.55, 1.2)), con=1.25)
    P.paste(pic, 0, H * 0.16)
    for i, s in enumerate(['Orignal · chevreuil · ours', 'Chalets, canots, permis', 'Moose · deer · bear', 'Cabins, canoes, licences']):
        P.text(s, 'barlow', H * 0.04, W / 2, H * (0.65 + i * 0.055), INK, maxw=W * 0.9)
    P.text('Réservez tôt! 555-0119', 'oswald', H * 0.045, W / 2, H * 0.9, RED, maxw=W * 0.9)


def fl_derby(P, W, H):
    P.text('DERBY DE PÊCHE', 'alfa', H * 0.07, W / 2, H * 0.07, 0x16365a, maxw=W * 0.92)
    P.text('FISHING DERBY · LAC À LA TRUITE', 'barlow', H * 0.032, W / 2, H * 0.13, 0x16365a, maxw=W * 0.92)
    pic = cover(img('ci_trout', (0.13, 0.12, 0.88, 0.72)), int(W * 0.9 * SS), int(H * 0.4 * SS))
    pic = ImageEnhance.Contrast(pic).enhance(1.1)
    P.paste(pic, W * 0.05, H * 0.17)
    for i, s in enumerate(['Samedi 6 h — dimanche midi', 'Plus grosse truite: 100 $', 'Inscription au magasin Pruneau', 'Biggest trout wins $100']):
        P.text(s, 'barlow', H * 0.038, W / 2, H * (0.64 + i * 0.06), INK, maxw=W * 0.9)
    P.text('2 $ · enfants gratuit', 'oswald', H * 0.04, W / 2, H * 0.9, RED)


def fl_bingo(P, W, H):
    P.text('BINGO', 'alfa', H * 0.18, W / 2, H * 0.16, 0xa0182a, maxw=W * 0.92)
    P.text('SALLE PAROISSIALE', 'oswald', H * 0.055, W / 2, H * 0.33, INK, maxw=W * 0.9)
    P.text('PARISH HALL', 'oswald', H * 0.04, W / 2, H * 0.4, INK)
    for i, s in enumerate(['tous les vendredis 19 h', 'every Friday 7 pm', 'gros lot 500 $', 'cantine · café · sucre à la crème']):
        P.text(s, 'barlow', H * 0.045, W / 2, H * (0.52 + i * 0.075), INK, maxw=W * 0.9)
    P.text('Au profit de la fabrique', 'caveat', H * 0.05, W / 2, H * 0.88, 0x3a3a3a)


def card(lines):
    def fn(P, W, H):
        P.rect(W * 0.04, H * 0.08, W * 0.92, H * 0.84, 0x6a5a4a, line=0.6)
        for i, (s, face, sz, col) in enumerate(lines):
            P.text(s, face, H * sz, W / 2, H * (0.25 + i * 0.22), col, maxw=W * 0.86)
    return fn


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
    flyer('fl_dog', 0.216, 0.279, fl_dog, ['ph_beagle'], tabs=(7, (1, 4)), fade=0.15, seed=21, **out)
    flyer('fl_puppies', 0.2, 0.26, fl_puppies, ['ph_puppies'], tabs=(6, (0, 2, 3)), fade=0.25, bg=0xf7f0da, seed=22, **out)
    flyer('fl_moose', 0.216, 0.279, fl_moose, ['ph_moose'], fade=0.3, folds=(1, 0), seed=23, **out)
    flyer('fl_derby', 0.216, 0.279, fl_derby, ['ci_trout'], fade=0.2, seed=24, **out)
    flyer('fl_bingo', 0.2, 0.26, fl_bingo, [], fade=0.35, bg=0xf4c8cf, seed=25, **out)
    poster('fl_fireposter', 'wpa_fire', (0.0, 0.0, 1.0, 0.985), 0.24, ppm=1300, fade=0.3, yellow=0.4, torn=('br',), seed=26, **out)
    poster('fl_faded', 'wpa_clean', (0.047, 0.052, 0.941, 0.949), 0.22, ppm=1300, fade=0.85, yellow=0.8, specks=0.5, torn=('bl',), seed=27, paper='Paper001', streak=0.9, crease=0.9)
    flyer('fl_card1', 0.089, 0.051, card([('Réjean Bouchard', 'oswald', 0.2, INK), ('TAXIDERMISTE', 'barlow', 0.14, 0x7a2a1a), ('Rang 2 · 555-0166', 'courier', 0.12, INK)]), [], ppm=2400, fade=0.2, seed=28, paper='Paper001', crease=0.3)
    flyer('fl_card2', 0.089, 0.051, card([('DÉBOSSELAGE GAGNON', 'oswald', 0.17, 0x1a3a6a), ('Auto · Ski-doo · VTT', 'barlow', 0.14, INK), ('555-0103', 'courier', 0.14, INK)]), [], ppm=2400, fade=0.3, seed=29, paper='Paper001', crease=0.3)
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
    sheet, idx = pack(ims)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT, quality=90, method=6, alpha_quality=95)
    sizes = {k: v[1] for k, v in ims.items()}
    with open(TS, 'w') as f:
        f.write('// generated by src/places/tools/print/bake_posters.py: pixel rectangles [x, y, w, h] in\n'
                '// public/assets/textures/places/posters.webp and each print\'s physical size [w, h] in metres. Do not edit by hand.\n'
                '// Every picture is a real public-domain image (posters_sources.json, CREDITS.md).\n')
        f.write('export const POSTER_RECTS: Record<string, [number, number, number, number]> = %s;\n' % json.dumps(idx, separators=(', ', ': ')))
        f.write('export const POSTER_SIZES: Record<string, [number, number]> = %s;\n' % json.dumps(sizes, separators=(', ', ': ')))
        f.write('export const POSTER_SOURCES: Record<string, string[]> = %s;\n' % json.dumps(USES, separators=(', ', ': ')))
        f.write('export const POSTER_ATLAS: [number, number] = [%d, %d];\n' % sheet.size)
    print('posters', sheet.size, os.path.getsize(OUT) // 1024, 'KB', len(idx), 'prints')
    if '--sheet' in sys.argv:
        p = sys.argv[sys.argv.index('--sheet') + 1]
        bg = Image.new('RGBA', sheet.size, (92, 84, 74, 255)); bg.alpha_composite(sheet); bg.convert('RGB').save(p)
        print('sheet', p)
