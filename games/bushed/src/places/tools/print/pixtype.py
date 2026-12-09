# r11-fonts: BUSHED's pixel type for every bake (posters, signs, flyers, calendars, packaging labels, store print).
"""pixtype.py: the six pixel-art faces the game ships (public/assets/fonts, see src/ui/pixfont.ts), set at bake time
on their native pixel grid: each line is rasterised once at the face's native em with no antialiasing (FreeType
coverage thresholded to 1 bit), then scaled by a whole number with nearest sampling. No vector faces, no smoothing:
a font pixel is always a whole block of output pixels.

  display  Alagard UI    16 px em, caps 11     titles, the game's voice (Hewett Tsoi; credit)
  body     Jersey 10     18.67 px em, caps 10  readable print, labels, notices (OFL)
  big      Jersey 15     27 px em, caps 15     sign lettering, brand names, big numbers (OFL)
  label    Silkscreen    8 px em, caps 5       small caps: tags, badges, stamps (OFL)
  small    Micro 5       11 px em, caps 5      the fine print (OFL)
  hand     Tiny5 Italic  16 px em, caps 10     handwriting, markers, chalk (OFL; its slant needs the 16 px grid)

  mask(s, face, k=1, track=0, bold=False) -> Mask(im 'L' 0/255, ox pen-start column, base baseline row, adv width)
  width(s, face, k=1, track=0)              advance width in output px
  scale_for(face, size)                     the whole scale matching a vector em of `size` px (caps ~0.7 em)
  fit(s, face, size, maxw, track=0)         (face, k): steps the scale down (then big -> body -> small) to fit maxw
  face_for(key)                             the pixel face that stands in for a vector font key ('oswald', 'caveat'...)
  put(im, s, x, y, face, k, fill, anchor='ls', outline=None, shadow=None, bold=False, track=0, maxw=None) -> (w, h)
    anchor: x 'l' / 'm' / 'r'; y 'a' (accent room above the caps, see acc_room) / 't' (top of caps) / 'm' (middle of caps) / 's' (baseline)
    / 'b' (bottom of descenders). outline=(n font px, colour); shadow=(dx, dy font px, colour). maxw: whole columns
    dropped (nearest) if it still does not fit.
"""
import os
from collections import namedtuple
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
FONT_DIR = os.path.join(GAME, 'public', 'assets', 'fonts')
FACES = {  # key: (file, native em px, cap px, ascent rows above baseline incl. accents, descent rows)
    'display': ('AlagardUI.ttf', 16, 11, 16, 3),
    'body': ('Jersey10.ttf', 1400 / 75, 10, 15, 3),
    'big': ('Jersey15.ttf', 27, 15, 21, 5),
    'label': ('Silkscreen.ttf', 8, 5, 9, 2),
    'small': ('Micro5.ttf', 11, 5, 8, 2),
    'hand': ('Tiny5-Italic.ttf', 16, 10, 18, 4),  # its slant steps on half pixels: 16 px is the clean native grid (8 px garbles)
}
# what Alagard UI lacks, swapped for what it has
FRAC = {'½': '1/2', '¼': '1/4', '¾': '3/4', '⅓': '1/3', '²': '2', '³': '3'}
SUBST = {'display': {**FRAC, 'œ': 'oe', 'Œ': 'OE', '×': 'x', '©': '(c)', '®': '(r)', '™': 'TM'},  # (« » ° î ï Î Ï Û Ù Ë Ä Ÿ ÿ: alagard_ui_patch.py)
         'body': FRAC, 'big': FRAC, 'small': FRAC, 'label': {'⅓': '1/3'}}  # what each face lacks (checked against its cmap)
SPACES = {' ': ' ', ' ': ' ', ' ': ' ', ' ': ' ', ' ': ' '}
Mask = namedtuple('Mask', 'im ox base adv')
_fonts, _masks = {}, {}
PAD = 3


def plain(s, face):
    t = SUBST.get(face, {})
    return ''.join(SPACES.get(c, t.get(c, c)) for c in s)


def _font(face):
    if face not in _fonts:
        f, em = FACES[face][0], FACES[face][1]
        _fonts[face] = ImageFont.truetype(os.path.join(FONT_DIR, f), em)
    return _fonts[face]


def _mask1(s, face):
    """the line at 1x: a hard 0/255 mask, pen start at column PAD, baseline at row PAD + asc"""
    key = (face, s)
    m = _masks.get(key)
    if m is None:
        f = _font(face)
        _, _, _, asc, desc = FACES[face]
        adv = int(round(f.getlength(s)))
        W, H = adv + PAD * 2 + 4, asc + desc + PAD * 2
        im = Image.new('L', (max(1, W), H), 0)
        d = ImageDraw.Draw(im); d.fontmode = '1'  # no antialiasing at all
        if s.strip(): d.text((PAD, PAD + asc), s, font=f, fill=255, anchor='ls')
        im = im.point(lambda v: 255 if v >= 128 else 0)
        m = Mask(im, PAD, PAD + asc, adv)
        if len(_masks) > 4000: _masks.clear()
        _masks[key] = m
    return m


def mask(s, face='body', k=1, track=0, bold=False):
    s = plain(s, face)
    k = max(1, int(k))
    if track:
        parts = [_mask1(c, face) for c in s]
        adv = sum(p.adv for p in parts) + track * max(0, len(parts) - 1)
        H = parts[0].im.height if parts else 1
        im = Image.new('L', (adv + PAD * 2 + 4, H), 0); x = PAD
        for p in parts:
            im.paste(255, (x - p.ox, 0), p.im) if p.im.getbbox() else None
            x += p.adv + track
        m = Mask(im, PAD, parts[0].base if parts else PAD, adv)
    else:
        m = _mask1(s, face)
    im, adv = m.im, m.adv
    if bold:  # a pixel bold: every stroke one font pixel wider to the right
        a = np.asarray(im) > 0; b = a.copy(); b[:, 1:] |= a[:, :-1]
        im = Image.fromarray(b.astype(np.uint8) * 255); adv += 1
    if k > 1: im = im.resize((im.width * k, im.height * k), Image.NEAREST)
    return Mask(im, m.ox * k, m.base * k, adv * k)


def acc_room(face):
    """rows kept above the capitals by the 'a' anchor (a vector font's ascender line): room for an accent, about
    0.3 cap, rather than the face's full ascent (Jersey's is 5 rows), so a line lands where the vector design put it"""
    _, _, cap, asc, _ = FACES[face]
    return min(asc - cap, max(2, int(round(cap * 0.3))))


def width(s, face='body', k=1, track=0):
    return mask(s, face, k, track).adv


def scale_for(face, size):
    return max(1, int(round(size * 0.7 / FACES[face][2] - 0.1)))


def face_for(key):
    """a vector font key (printkit FONTS, packaging sources.json) -> the pixel face that stands in for it"""
    k = (key or '').lower()
    if any(t in k for t in ('caveat', 'brush', 'hand', 'script', 'lobster', 'pacifico', 'vibes', 'yesteryear', 'kaushan', 'marker', 'apple', 'patrick', 'yusei', 'mochiy')):
        return 'hand'
    if any(t in k for t in ('micro', 'small', 'tiny', 'fine')): return 'small'
    if any(t in k for t in ('silk', 'label', 'stencil', 'mono', 'sharetech', 'courier', 'typewriter', 'special')): return 'label' if 'silk' in k or 'label' in k or 'stencil' in k else 'body'
    if any(t in k for t in ('alfa', 'abril', 'bevan', 'rye', 'sancreek', 'ewert', 'vastshadow', 'graduate', 'bebas', 'anton', 'archivoblack', 'archivo', 'blackops',
                            'limelight', 'dela', 'kaku', 'mplus', 'maru', 'rock', 'barlowx', 'tokumin', 'mincho', 'fjalla', 'patua', 'train', 'reggae')):
        return 'big'
    if any(t in k for t in ('serif', 'playfair', 'fell', 'oldstd', 'oldstandard', 'crimson', 'cinzel', 'antique', 'shippori', 'decol', 'arvo', 'alagard', 'georgia')):
        return 'display'
    return 'body'


def fit(s, face, size, maxw, track=0):
    """(face, k) for a line set at vector size `size`: the face's matching scale, stepped down until it fits maxw"""
    k = scale_for(face, size)
    if not maxw: return face, k
    chain = {'big': ['big', 'body', 'small'], 'display': ['display', 'body', 'small'], 'body': ['body', 'small'], 'hand': ['hand', 'small'], 'label': ['label', 'small'], 'small': ['small']}[face]
    for f in chain:
        kk = k if f == face else min(k * FACES[face][2] // FACES[f][2] or 1, scale_for(f, size))
        while kk >= 1:
            if width(s, f, kk, track) <= maxw: return f, kk
            kk -= 1
    return chain[-1], 1


def _rgb(c):
    if isinstance(c, str): c = int(c.lstrip('#'), 16)
    if isinstance(c, int): return ((c >> 16) & 255, (c >> 8) & 255, c & 255)
    return tuple(c[:3])


def put(im, s, x, y, face='body', k=1, fill=0x1d1b19, anchor='ls', outline=None, shadow=None, bold=False, track=0, maxw=None, alpha=255, rot=0):
    """lay a line of pixel type into a PIL image (RGB or RGBA), in place; returns (w, h) of the line in output px"""
    m = mask(s, face, k, track, bold)
    a = m.im; adv = m.adv; ox, base = m.ox, m.base
    if maxw and adv > maxw:  # drop whole columns (nearest), never smear
        kx = maxw / adv
        a = a.resize((max(1, int(round(a.width * kx))), a.height), Image.NEAREST); ox = int(round(ox * kx)); adv = int(round(adv * kx))
    cap = FACES[face][2] * k
    if rot:  # quarter turns only (exact)
        a = a.rotate(rot, expand=True, resample=Image.NEAREST)
    ax, ay = anchor[0], anchor[1] if len(anchor) > 1 else 's'
    if not rot:
        X = x - {'l': 0, 'm': adv / 2, 'r': adv}[ax] - ox
        by = {'a': cap + acc_room(face) * k, 't': cap, 'm': cap / 2, 's': 0, 'b': -FACES[face][4] * k, 'd': -FACES[face][4] * k}[ay]
        Y = y + by - base
    else:  # rotated: anchor on the ink box
        bb = a.getbbox() or (0, 0, a.width, a.height)
        X = x - {'l': bb[0], 'm': (bb[0] + bb[2]) / 2, 'r': bb[2]}[ax]
        Y = y - {'a': bb[1], 't': bb[1], 'm': (bb[1] + bb[3]) / 2, 's': bb[3], 'b': bb[3], 'd': bb[3]}[ay]
    X, Y = int(round(X)), int(round(Y))
    if alpha < 255: a = a.point(lambda v: alpha if v else 0)

    def lay(mask_im, col, dx=0, dy=0):
        solid = Image.new(im.mode, mask_im.size, _rgb(col) + ((255,) if im.mode == 'RGBA' else ()))
        if im.mode == 'RGBA':
            layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); layer.paste(solid, (X + dx, Y + dy), mask_im); im.alpha_composite(layer)
        else:
            im.paste(solid, (X + dx, Y + dy), mask_im)
    if shadow:
        dx, dy, col = shadow
        lay(a, col, int(dx * k), int(dy * k))
    if outline:
        n, col = outline
        r = max(1, int(n * k))
        big = Image.new('L', (a.width + 2 * r, a.height + 2 * r), 0); big.paste(a, (r, r))
        big = big.filter(ImageFilter.MaxFilter(2 * r + 1))
        X -= r; Y -= r; lay(big, col); X += r; Y += r
    lay(a, fill)
    return (adv, cap) if not rot else (a.height, a.width)


def lines(s, face, k, maxw, track=0):
    out = []
    for para in s.split('\n'):
        cur = ''
        for w in para.split():
            t = (cur + ' ' + w) if cur else w
            if cur and width(t, face, k, track) > maxw: out.append(cur); cur = w
            else: cur = t
        out.append(cur)
    return out


def line_h(face, k, gap=2):
    _, _, cap, asc, desc = FACES[face]
    return (cap + desc + gap + 2) * k
