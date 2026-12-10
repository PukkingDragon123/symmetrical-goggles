# r12-snacks (UPDATE 1): high-resolution pixel-art type for packaging prints. Each line is rasterised once on the
# face's own pixel grid (FreeType at 8x, box-reduced, thresholded: never anti-aliased), then scaled by a whole
# number with nearest-neighbour, so every letter is built of crisp square pixels. Detailed OFL pixel faces only:
#
#   key        face                       cap  x-height  use
#   jq24       Jacquard 24                25   17        brand names (woven, blackletter-ish)
#   je25       Jersey 25                  25   19        big product names, weights
#   jq12       Jacquard 12                12   8         small display
#   je15       Jersey 15                  15   11        descriptors
#   bast9      Jacquarda Bastarda 9       9    6         makers' lines, stamps
#   je10       Jersey 10                  10   8         sub-lines
#   dot16      DotGothic16                11   -         plain small text (bilingual blocks)
#   micro      Micro 5                    5    4         fine print, nutrition
#   silk       Silkscreen                 5    -         codes, tiny caps
#
#   m = mask('Gumberoo', 'jq24')            numpy bool (rows, cols); baseline row in m.base (attribute on a wrapper)
#   put(c, x, y, s, face, q, fill, anchor)  on a pk.Canvas: x, y in mm; one font pixel = q texels of the 2048
#                                           atlas, the line snapped to that texel grid (crisp after the 2:1 box
#                                           reductions of make_snacks.py)
#   put_img(im, x, y, s, face, k, fill, anchor)  on a plain PIL image: one font pixel = k image pixels
#   size(s, face, q) -> (w_texels, h_texels);  para(c, x, y, w, text, face, q, fill) -> y after
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    import pk  # the packaging engine (fetch, SOURCES, hexc)
except ImportError:  # imported from elsewhere (the blind-box print): find it next to this file
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import pk

# key: (sources.json font, em in font pixels, cap height, x-height, ascender, descender) on the face's own grid
FACES = {
    'jq24': ('px_jacquard24', 43, 25, 17, 34, 9),
    'je25': ('px_jersey25', 41, 25, 19, 33, 8),
    'jq12': ('px_jacquard12', 21, 12, 8, 16, 5),
    'je15': ('px_jersey15', 27, 15, 11, 21, 6),
    'je10': ('px_jersey10', 18.6667, 10, 8, 15, 5),
    'bast9': ('px_bastarda9', 13, 9, 6, 13, 4),
    'micro': ('px_micro5', 10.9524, 5, 4, 8, 3),
    'silk': ('px_silkscreen', 8, 5, 5, 6, 2),
    'dot16': ('px_dotgothic16', 16, 11, 8, 14, 3),
    'pixi': ('px_pixelify', 16, 10, 7, 13, 3),
}
SUB = {'—': '-', '–': '-', '’': "'", '‘': "'", '“': '"', '”': '"', ' ': ' ', ' ': ' ',
       ' ': ' ', '∙': '·', '×': 'x'}
OS = 8  # oversampling of the rasteriser
_fonts, _masks, _cmaps = {}, {}, {}


class Mask(np.ndarray):
    """a bool pixel mask with its baseline row (font pixels from the top)"""
    base = 0


def _font(face):
    if face not in _fonts:
        key, em = FACES[face][0], FACES[face][1]
        src = pk.SOURCES['fonts'][key]
        path = pk.fetch(src['url'], os.path.basename(src['url']).replace('%5B', '[').replace('%5D', ']'))
        _fonts[face] = ImageFont.truetype(path, int(round(em * OS)), layout_engine=ImageFont.Layout.BASIC)
        try:
            from fontTools.ttLib import TTFont
            _cmaps[face] = set(TTFont(path).getBestCmap())
        except Exception:
            _cmaps[face] = None
    return _fonts[face]


def _clean(s, face):
    s = ''.join(SUB.get(ch, ch) for ch in s)
    cm = _cmaps.get(face)
    if cm is None:
        return s
    out = []
    for ch in s:
        if ord(ch) in cm or ch == ' ':
            out.append(ch)
        elif ch == '·' and ord('.') in cm:
            out.append('.')
        else:
            import unicodedata
            base = unicodedata.normalize('NFD', ch)[0]
            if ord(base) in cm:
                out.append(base)
                print(f'  pxtype: {face} has no {ch!r}: set as {base!r}')
            else:
                print(f'  pxtype: {face} has no {ch!r}: dropped')
    return ''.join(out)


def mask(s: str, face: str, track: int = 0) -> Mask:
    """the line as a bool array on the face's pixel grid (rows from the ascender line to the descender)"""
    ck = (s, face, track)
    if ck in _masks:
        return _masks[ck]
    f = _font(face)
    s = _clean(s, face)
    _, em, cap, xh, asc, desc = FACES[face]
    asc, desc = int(round(asc)), int(round(desc))
    pad = 2
    if track:
        advs = [int(round(f.getlength(ch) / OS)) for ch in s]
        width = sum(advs) + track * max(0, len(s) - 1) + 2 * pad + 4
    else:
        width = int(f.getlength(s) / OS) + 2 * pad + 4
    H = asc + desc + 2 * pad
    big = Image.new('L', (width * OS, H * OS), 0)
    d = ImageDraw.Draw(big)
    by = (pad + asc) * OS
    if track:
        x = pad
        for ch, a in zip(s, advs):
            d.text((x * OS, by), ch, font=f, fill=255, anchor='ls')
            x += a + track
    else:
        d.text((pad * OS, by), s, font=f, fill=255, anchor='ls')
    small = big.resize((width, H), Image.BOX)
    a = np.asarray(small) >= 128
    cols = np.where(a.any(0))[0]
    if len(cols):
        a = a[:, cols[0]:cols[-1] + 1]
    m = a.view(Mask)
    m.base = pad + asc
    _masks[ck] = m
    return m


def size(s, face, q=1, track=0):
    """(width, cap height) in texels of the 2048 atlas at q texels per font pixel"""
    m = mask(s, face, track)
    return m.shape[1] * q, FACES[face][2] * q


def tex_mm(c) -> float:
    """one texel of the 2048 atlas, in mm on this canvas (the 4096 master is the canvas at 1x)"""
    return 2.0 / c.dpm


def snap(c, v_mm: float) -> float:
    g = tex_mm(c)
    return round(v_mm / g) * g


def put(c, x, y, s, face, q=1, fill='#2b2622', anchor='lt', track=0, ink='ink', under=None, maxw=None, alpha=1.0, rot=0):
    """set a line on a pk.Canvas. x, y in mm; anchor: l/m/r + t (cap top) / m (cap middle) / s (baseline) / b (descender);
    q: texels of the 2048 atlas per font pixel (an int); under: (dx, dy, colour) a misregistered second ink, texels;
    maxw (mm): q steps down until the line fits; rot: 0, 90 (reads upward) or -90 (reads downward), exact (no
    resampling). Returns the box (x0, y0, x1, y1) in mm (the cap box when unrotated, the whole line when rotated)."""
    m = mask(s, face, track)
    g = tex_mm(c)
    if maxw:
        while q > 1 and m.shape[1] * q * g > maxw:
            q -= 1
    cap = FACES[face][2]
    w_t, h_t, base = m.shape[1] * q, m.shape[0] * q, m.base * q
    # the anchor point in the line's own frame, texels
    ax = {'l': 0, 'm': w_t / 2, 'r': w_t}[anchor[0]]
    ay = {'t': base - cap * q, 'm': base - cap * q / 2, 's': base, 'b': base + FACES[face][5] * q}[anchor[1]]
    arr = m
    if rot == 90:
        arr, (ax, ay) = np.rot90(m, 1), (ay, w_t - ax)
    elif rot == -90:
        arr, (ax, ay) = np.rot90(m, -1), (h_t - ay, ax)
    tx = int(round(x / g - ax))
    ty = int(round(y / g - ay))
    # one texel = 2 master px = 2 * SS canvas px (SS = 2): a whole number, so the grid survives both reductions
    unit = int(round(c.s * g))
    im = Image.fromarray((np.ascontiguousarray(arr) * 255).astype(np.uint8))
    im = im.resize((im.width * q * unit, im.height * q * unit), Image.NEAREST)
    if alpha < 1:
        im = im.point(lambda v: int(v * alpha))
    pos = (tx * unit, ty * unit)
    if under:
        dx, dy, col = under
        c.col.paste(pk.hexc(col), (pos[0] + dx * unit, pos[1] + dy * unit), im)
    c.col.paste(pk.hexc(fill), pos, im)
    if ink and hasattr(c, '_inkmat'):
        r, mt = c._inkmat(ink)
        c.rough.paste(int(r * 255), pos, im)
        c.metal.paste(int(mt * 255), pos, im)
    x0, y0 = tx * g, ty * g
    if rot:
        return (x0, y0, x0 + im.width / unit * g, y0 + im.height / unit * g)
    return (x0, y0 + (base - cap * q) * g, x0 + w_t * g, y0 + base * g)


def mask_px(s, face, q, unit, rot=0, track=0):
    """the line as an L image at q * unit image px per font pixel, with its baseline (px) and cap (px)"""
    m = mask(s, face, track)
    arr = np.rot90(m, 1) if rot == 90 else np.rot90(m, -1) if rot == -90 else m
    im = Image.fromarray((np.ascontiguousarray(arr) * 255).astype(np.uint8))
    return im.resize((im.width * q * unit, im.height * q * unit), Image.NEAREST), m.base * q * unit, FACES[face][2] * q * unit


def put_img(im, x, y, s, face, k=2, fill=(43, 38, 34), anchor='lt', track=0, under=None):
    """set a line on a plain RGB(A) image; x, y in image px; k image px per font pixel. Returns (x0, y0, x1, y1)"""
    m = mask(s, face, track)
    cap = FACES[face][2]
    w, base = m.shape[1] * k, m.base * k
    ax = {'l': 0, 'm': w / 2, 'r': w}[anchor[0]]
    ay = {'t': base - cap * k, 'm': base - cap * k / 2, 's': base, 'b': base + FACES[face][5] * k}[anchor[1]]
    tx, ty = int(round(x - ax)), int(round(y - ay))
    a = Image.fromarray((m * 255).astype(np.uint8)).resize((m.shape[1] * k, m.shape[0] * k), Image.NEAREST)
    if under:
        dx, dy, col = under
        im.paste(col if isinstance(col, tuple) else pk.hexc(col), (tx + dx, ty + dy), a)
    im.paste(fill if isinstance(fill, tuple) else pk.hexc(fill), (tx, ty), a)
    return (tx, ty + base - cap * k, tx + w, ty + base)


def wrap(text, face, q, w_mm, c, track=0):
    g = tex_mm(c)
    words, lines, cur = text.split(' '), [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if cur and mask(t, face, track).shape[1] * q * g > w_mm:
            lines.append(cur)
            cur = wd
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def para(c, x, y, w, text, face, q=1, fill='#2b2622', lh=None, align='l', track=0, ink='ink'):
    """a wrapped paragraph from (x, y) cap top, w mm wide; lh: line pitch in font pixels (default cap * 1.9). Returns
    y below the last line (mm)"""
    g = tex_mm(c)
    cap = FACES[face][2]
    pitch = (lh or int(round(cap * 1.9))) * q * g
    for i, ln in enumerate(wrap(text, face, q, w, c, track)):
        xx = {'l': x, 'm': x + w / 2, 'r': x + w}[align]
        put(c, xx, y + i * pitch, ln, face, q, fill, align + 't', track, ink)
        y_end = y + i * pitch + cap * q * g
    return y_end if text else y
