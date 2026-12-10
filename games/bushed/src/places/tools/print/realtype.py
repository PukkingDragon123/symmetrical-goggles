# r12-fonts: BUSHED's real type for every bake (posters, signs, flyers, calendars, packaging labels, store print).
"""realtype.py: the game's eight real typefaces (all SIL OFL, from the Google Fonts repository; the same families the
game ships as woff2 in public/assets/fonts) set at bake time as smooth, antialiased, kerned type (libraqm shaping,
so GPOS kerning and ligatures apply). It replaces the round 11 pixel-type module (pixtype.py) with the same call
shape, so a layout written for it keeps its positions and anchors; sizes are no longer snapped to whole scales.

  role      family / weight              caps at k=1   used for
  display   Source Serif 4  650          11 px         titles, headings, the game's voice
  serif     Source Serif 4  400          10 px         reading text, newsprint
  italic    Source Serif 4 Italic 500    10 px         italics, brand scripts
  body      Inter           500          10 px         labels, notices, readable print
  ui        Inter           500          10 px         (alias of body)
  label     Inter           700 caps     5 px          tags, badges, stamps (tracked capitals)
  small     Inter           500          5 px          the fine print
  big       Oswald          600          15 px         sign lettering, brand names, big numbers (condensed)
  sign      Overpass        700          10 px         road / park signs (a Highway Gothic descendant)
  type      Courier Prime   400          10 px         typewriter, receipts, forms
  typeb     Courier Prime   700          10 px
  hand      Caveat          700          10 px         handwriting, markers, chalk
  slab      Alfa Slab One                10 px         wood type, flyers, the BUSHED title
  toy       Lilita One                   10 px         the blind-box face, chunky toy lettering

  mask(s, face, k=1, track=0, bold=False) -> Mask(im 'L' antialiased, ox pen-start column, base baseline row, adv width)
  width(s, face, k=1, track=0)              advance width in output px (kerned)
  scale_for(face, size)                     the scale matching a vector em of `size` px (caps ~0.7 em); a float
  fit(s, face, size, maxw, track=0)         (face, k): the scale shrunk until the line fits maxw
  face_for(key)                             the role that stands in for a font key ('oswald', 'caveat', 'playfair'...)
  put(im, s, x, y, face, k, fill, anchor='ls', outline=None, shadow=None, bold=False, track=0, maxw=None, alpha=255, rot=0)
    anchor: x 'l' / 'm' / 'r'; y 'a' (accent room above the caps) / 't' (top of caps) / 'm' (middle of caps) /
    's' (baseline) / 'b' (bottom of descenders). outline=(n, colour) and shadow=(dx, dy, colour) in k=1 px; track in
    k=1 px; maxw condenses the line (to 80%), then scales it.
  font_path(fam), ttf(fam, px, wght=None, opsz=None)  the files themselves (printkit / pk use them for their own type)
"""
import math, os, urllib.request
from collections import namedtuple
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

CACHE = os.environ.get('ART_CACHE', os.path.join(os.path.expanduser('~'), '.cache', 'bushed-print'))
GF = 'https://raw.githubusercontent.com/google/fonts/main/ofl/'
UA = {'User-Agent': 'bushed-print-bake/1.0 (offline game asset bake)'}
FAMILIES = {  # key: path in the Google Fonts repo (all SIL OFL 1.1)
    'inter': 'inter/Inter[opsz,wght].ttf',
    'inter_i': 'inter/Inter-Italic[opsz,wght].ttf',
    'serif': 'sourceserif4/SourceSerif4[opsz,wght].ttf',
    'serif_i': 'sourceserif4/SourceSerif4-Italic[opsz,wght].ttf',
    'overpass': 'overpass/Overpass[wght].ttf',
    'oswald': 'oswald/Oswald[wght].ttf',
    'courier': 'courierprime/CourierPrime-Regular.ttf',
    'courier_b': 'courierprime/CourierPrime-Bold.ttf',
    'courier_i': 'courierprime/CourierPrime-Italic.ttf',
    'caveat': 'caveat/Caveat[wght].ttf',
    'alfa': 'alfaslabone/AlfaSlabOne-Regular.ttf',
    'lilita': 'lilitaone/LilitaOne-Regular.ttf',
}
CREDIT = {
    'inter': 'Inter, Rasmus Andersson (SIL OFL 1.1)', 'serif': 'Source Serif 4, Frank Griesshammer / Adobe (SIL OFL 1.1)',
    'overpass': 'Overpass, Delve Withrington, Dave Bailey, Thomas Jockin (SIL OFL 1.1)', 'oswald': 'Oswald, Vernon Adams et al. (SIL OFL 1.1)',
    'courier': 'Courier Prime, Alan Dague-Greene (SIL OFL 1.1)', 'caveat': 'Caveat, Impallari Type (SIL OFL 1.1)',
    'alfa': 'Alfa Slab One, JM Sole (SIL OFL 1.1)', 'lilita': 'Lilita One, Juan Montoreano (SIL OFL 1.1)',
}
# role: (family, weight or None, caps at k=1 in px, upper-case?, tracking in em)
ROLES = {
    'display': ('serif', 650, 11, False, 0.0),
    'serif': ('serif', 420, 10, False, 0.0),
    'italic': ('serif_i', 520, 10, False, 0.0),
    'body': ('inter', 520, 10, False, 0.0),
    'ui': ('inter', 520, 10, False, 0.0),
    'heavy': ('inter', 800, 10, False, 0.0),
    'label': ('inter', 700, 5, True, 0.08),
    'small': ('inter', 520, 5, False, 0.01),
    'big': ('oswald', 600, 15, False, 0.0),
    'sign': ('overpass', 700, 10, False, 0.01),
    'type': ('courier', None, 10, False, 0.0),
    'typeb': ('courier_b', None, 10, False, 0.0),
    'hand': ('caveat', 700, 10, False, 0.0),
    'slab': ('alfa', None, 10, False, 0.01),
    'toy': ('lilita', None, 10, False, 0.01),
}
Mask = namedtuple('Mask', 'im ox base adv')
SPACES = {' ': ' ', ' ': ' ', ' ': ' ', ' ': ' ', ' ': ' '}
_paths, _ttfs, _metrics, _masks = {}, {}, {}, {}
PAD = 3


def font_path(fam):
    if fam not in _paths:
        rel = FAMILIES[fam]
        p = os.path.join(CACHE, 'fonts', os.path.basename(rel))
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            url = GF + rel.replace('[', '%5B').replace(']', '%5D')
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
            with open(p, 'wb') as f: f.write(data)
        _paths[fam] = p
    return _paths[fam]


def ttf(fam, px, wght=None, opsz=None):
    """a FreeType font of a family at px (float), its variable axes set by name (weight; optical size from px)"""
    px = max(1.0, round(float(px) * 4) / 4)
    key = (fam, px, wght, opsz)
    f = _ttfs.get(key)
    if f is None:
        f = ImageFont.truetype(font_path(fam), px, layout_engine=ImageFont.Layout.RAQM)
        try:
            axes = f.get_variation_axes()
        except Exception:
            axes = None
        if axes:
            vals = []
            for a in axes:
                nm = a.get('name', b'')
                nm = nm.decode('latin-1', 'ignore') if isinstance(nm, bytes) else str(nm)
                lo, hi, dv = a['minimum'], a['maximum'], a['default']
                if 'eight' in nm: v = wght if wght is not None else dv
                elif 'ptical' in nm: v = opsz if opsz is not None else px * 0.75
                else: v = dv
                vals.append(max(lo, min(hi, v)))
            try: f.set_variation_by_axes(vals)
            except Exception: pass
        if len(_ttfs) > 600: _ttfs.clear()
        _ttfs[key] = f
    return f


def _cap_ratio(fam, wght):
    k = (fam, wght)
    if k not in _metrics:
        f = ttf(fam, 400, wght)
        bb = f.getbbox('H', anchor='ls')
        cap = -bb[1] / 400.0
        bd = f.getbbox('gjpqy', anchor='ls')
        desc = bd[3] / 400.0
        _metrics[k] = (cap, desc)
    return _metrics[k]


def _role(face):
    return ROLES.get(face, ROLES['body'])


class _FaceTable(dict):
    """FACES[face] -> (family file, em px at k=1, cap px, ascent rows, descent rows), the pixtype tuple shape"""
    def __missing__(self, face):
        fam, w, cap, _, _ = _role(face)
        cr, dr = _cap_ratio(fam, w)
        em = cap / cr
        v = (FAMILIES[fam], em, cap, int(math.ceil(cap * 1.32)), int(math.ceil(dr * em)))
        self[face] = v
        return v


FACES = _FaceTable()


def plain(s, face):
    s = ''.join(SPACES.get(c, c) for c in s)
    if _role(face)[0] == 'overpass':  # r12-fonts: Overpass's middle dot is a GDEF mark (no advance once shaped)
        s = s.replace('\u00b7', '\u2219')
    return s.upper() if _role(face)[3] else s


def em_px(face, k=1):
    return FACES[face][1] * k


def _font(face, k, bold=False, ss=1):
    fam, w, _, _, _ = _role(face)
    if bold and w is not None: w = min(900, w + 180)
    if bold and fam == 'courier': fam = 'courier_b'
    px = em_px(face, k)
    return ttf(fam, px * ss, w, opsz=px * 0.75)


def _track_px(face, k, track):
    return track * k + _role(face)[4] * em_px(face, k)


def width(s, face='body', k=1, track=0, bold=False):
    s = plain(s, face)
    if not s: return 0.0
    f = _font(face, k, bold, 4)
    tr = _track_px(face, k, track)
    return f.getlength(s) / 4 + (tr if abs(tr) >= 0.3 else 0) * max(0, len(s) - 1)


def mask(s, face='body', k=1, track=0, bold=False, ss=None, sub=(0.0, 0.0)):
    """the line as an antialiased 'L' mask; pen start at ox, baseline at row base, advance adv (output px)"""
    s = plain(s, face)
    cap = FACES[face][2] * k
    if ss is None: ss = 3 if cap < 6.5 else 4  # (1x hinting squeezes word spaces at tiny sizes: always reduce)
    key = (s, face, round(k, 4), track, bold, ss, round(sub[0], 2), round(sub[1], 2))
    m = _masks.get(key)
    if m is not None: return m
    f = _font(face, k, bold, ss)
    tr = _track_px(face, k, track) * ss
    asc = int(math.ceil((FACES[face][3] + 2) * k * ss)); desc = int(math.ceil((FACES[face][4] + 2) * k * ss))
    if abs(tr) < 0.3 * ss: tr = 0
    adv = f.getlength(s) + tr * max(0, len(s) - 1)
    pad = PAD * ss
    W = int(math.ceil(adv + pad * 2 + 4 * ss)); W += (-W) % ss
    H = asc + desc + pad * 2; H += (-H) % ss
    im = Image.new('L', (max(ss, W), max(ss, H)), 0)
    d = ImageDraw.Draw(im)
    x0, y0 = pad + sub[0] * ss, pad + asc + sub[1] * ss
    if s.strip():
        if abs(tr) >= 0.3 * ss:
            for i, ch in enumerate(s):
                d.text((x0 + f.getlength(s[:i]) + tr * i, y0), ch, font=f, fill=255, anchor='ls')
        else:
            d.text((x0, y0), s, font=f, fill=255, anchor='ls')
    if ss > 1:
        im = im.resize((im.width // ss, im.height // ss), Image.BOX)
    m = Mask(im, PAD, (pad + asc) / ss, adv / ss)
    if len(_masks) > 3000: _masks.clear()
    _masks[key] = m
    return m


def acc_room(face):
    cap = FACES[face][2]
    return max(2, int(round(cap * 0.3)))


def scale_for(face, size):
    return max(0.2, size * 0.7 / FACES[face][2])


def face_for(key):
    """a font key (printkit FONTS, packaging sources.json, pixel role) -> the real role that stands in for it"""
    k = (key or '').lower().partition(':')[0]
    if k in ROLES: return k
    if any(t in k for t in ('caveat', 'brush', 'hand', 'marker', 'patrick', 'yusei', 'chalk', 'pencil', 'cav')): return 'hand'
    if any(t in k for t in ('lilita', 'fredoka', 'mochiy', 'toy', 'luckiest', 'bungee')): return 'toy'
    if any(t in k for t in ('script', 'lobster', 'pacifico', 'vibes', 'yesteryear', 'kaushan', '_i', 'italic', 'cali', 'freei')): return 'italic'
    if any(t in k for t in ('micro', 'small', 'tiny', 'fine')): return 'small'
    if any(t in k for t in ('silk', 'label', 'stencil')): return 'label'
    if any(t in k for t in ('courier', 'typewriter', 'special', 'mono', 'sharetech', 'type')): return 'type'
    if any(t in k for t in ('overpass', 'highway', 'interstate', 'sign')): return 'sign'
    if any(t in k for t in ('alfa', 'rye', 'sancreek', 'ewert', 'vast', 'bevan', 'graduate', 'patua', 'arvo', 'slab', 'train', 'reggae', 'dela')): return 'slab'
    if any(t in k for t in ('oswald', 'anton', 'bebas', 'barlow', 'fjalla', 'narrow', 'condensed', 'archivo', 'blackops', 'limelight', 'big', 'sans', 'kaku', 'mplus', 'maru', 'rock', 'tokumin')): return 'big'
    if any(t in k for t in ('serif', 'playfair', 'fell', 'oldstd', 'oldstandard', 'crimson', 'cinzel', 'abril', 'antique', 'shippori', 'decol', 'alagard', 'alag', 'georgia', 'display', 'cal', 'free', 'mincho')): return 'display'
    return 'body'


def fit(s, face, size, maxw, track=0):
    k = scale_for(face, size)
    if not maxw: return face, k
    w = width(s, face, k, track)
    if w > maxw: k *= max(0.55, maxw / w)
    return face, k


def _rgb(c):
    if isinstance(c, str): c = int(c.lstrip('#'), 16)
    if isinstance(c, int): return ((c >> 16) & 255, (c >> 8) & 255, c & 255)
    return tuple(c[:3])


def put(im, s, x, y, face='body', k=1, fill=0x1d1b19, anchor='ls', outline=None, shadow=None, bold=False, track=0, maxw=None, alpha=255, rot=0):
    """lay a line of real type into a PIL image (RGB or RGBA), in place; returns (w, h) of the line in output px"""
    cap = FACES[face][2] * k
    adv0 = width(s, face, k, track, bold)
    ax, ay = anchor[0], anchor[1] if len(anchor) > 1 else 's'
    kx = 1.0
    if maxw and adv0 > maxw: kx = maxw / adv0
    sq = max(kx, 0.8); kk = kx / sq  # condense to 80%, then scale the whole line
    if kk < 1: k *= kk; cap *= kk
    adv = adv0 * kx
    by = {'a': cap + acc_room(face) * k, 't': cap, 'm': cap / 2, 's': 0, 'b': -FACES[face][4] * k, 'd': -FACES[face][4] * k}[ay]
    X = x - {'l': 0, 'm': adv / 2, 'r': adv}[ax]
    Y = y + by
    if not rot and sq == 1:
        ix, iy = math.floor(X), math.floor(Y)
        m = mask(s, face, k, track, bold, sub=(X - ix, Y - iy))
        a = m.im; X0, Y0 = ix - m.ox, iy - int(round(m.base))
    else:
        m = mask(s, face, k, track, bold)
        a = m.im
        if sq < 1: a = a.resize((max(1, int(round(a.width * sq))), a.height), Image.LANCZOS)
        ox, base = m.ox * sq, m.base
        if rot:
            a2 = Image.new('L', (a.width + 8, a.height + 8), 0); a2.paste(a, (4, 4)); a = a2.rotate(rot, expand=True, resample=Image.BICUBIC)
            bb = a.getbbox() or (0, 0, a.width, a.height)
            X0 = int(round(x - {'l': bb[0], 'm': (bb[0] + bb[2]) / 2, 'r': bb[2]}[ax]))
            Y0 = int(round(y - {'a': bb[1], 't': bb[1], 'm': (bb[1] + bb[3]) / 2, 's': bb[3], 'b': bb[3], 'd': bb[3]}[ay]))
        else:
            X0, Y0 = int(round(X - ox)), int(round(Y - base))
    if alpha < 255: a = a.point(lambda v: v * alpha // 255)

    def lay(mask_im, col, dx=0, dy=0):
        solid = Image.new(im.mode, mask_im.size, _rgb(col) + ((255,) if im.mode == 'RGBA' else ()))
        if im.mode == 'RGBA':
            layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); layer.paste(solid, (X0 + dx, Y0 + dy), mask_im); im.alpha_composite(layer)
        else:
            im.paste(solid, (X0 + dx, Y0 + dy), mask_im)
    if shadow:
        dx, dy, col = shadow
        lay(a.filter(ImageFilter.GaussianBlur(0.4)), col, int(round(dx * k)), int(round(dy * k)))
    if outline:
        n, col = outline
        r = max(1, int(round(n * k)))
        big = Image.new('L', (a.width + 2 * r, a.height + 2 * r), 0); big.paste(a, (r, r))
        big = big.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.GaussianBlur(0.5))
        X0 -= r; Y0 -= r; lay(big, col); X0 += r; Y0 += r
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
    _, em, cap, asc, desc = FACES[face]
    return max(em * 1.22, cap + desc + gap + 2) * k
