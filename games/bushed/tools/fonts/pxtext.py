"""r11-toys: pixel-art type for PIL prints (packaging, plaques, labels): each line rasterised once on the face's native
pixel grid (FreeType coverage thresholded to 1 bit, never anti-aliased), then scaled by a whole number (nearest), with
hard pixel outlines and hard offset shadows only (Gacha Garage's pixprint rules).

Faces (tools/fonts/px, OFL; GG Display is Gacha Garage's own hand-pixelled title face, tools/fonts/gg_display.py):
  ggd (caps 16)  silk / silkb (caps 5)  ps2p (caps 7)  j10 (caps 10)  j15 (caps 15)  micro (caps 5)

  m = mask(s, face)                       numpy bool (rows, cols) at the native grid
  put(im, s, x, y, face, k, fill, anchor='lt', outline=[(r, col), ...], shadow=(dx, dy, col)) -> (x0, y0, x1, y1)
  size(s, face, k) -> (w, h)
  para(im, text, x, y, w, face, k, fill, lh=None) -> y after
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TTF = {'tiny5i': ('../../../public/assets/fonts/Tiny5-Italic.ttf', 16),  # its italic shear sits on a half-pixel grid: 16 px = clean 2x  # (the game's own hand face, OFL)
       'silk': ('Silkscreen-Regular.ttf', 8), 'silkb': ('Silkscreen-Bold.ttf', 8), 'ps2p': ('PressStart2P-Regular.ttf', 8),
       'j10': ('Jersey10-Regular.ttf', 1400 / 75), 'j15': ('Jersey15-Regular.ttf', 27), 'micro': ('Micro5-Regular.ttf', 11)}
_FONTS = {}

# GG Display has A-Z 0-9 and ! & ' , - . ?: the rest, drawn on its 16-row cap grid with its 4-pixel strokes
EXTRA = {
    '·': ['......'] * 6 + ['.####.'] * 4 + ['......'] * 6,
    '–': ['..........'] * 6 + ['##########'] * 4 + ['..........'] * 6,
    '+': ['............'] * 2 + ['....####....'] * 4 + ['############'] * 4 + ['....####....'] * 4 + ['............'] * 2,
    ':': ['....'] * 3 + ['####'] * 4 + ['....'] * 3 + ['####'] * 4 + ['....'] * 2,
    '/': ['........####', '........####', '.......####.', '.......####.', '......####..', '......####..', '.....####...', '.....####...',
          '....####....', '....####....', '...####.....', '...####.....', '..####......', '..####......', '.####.......', '####........'],
    '$': ['.....###.....', '..##########.', '.############', '#####.###.###', '####..###....', '####..###....', '############.', '.############',
          '..##########.', '......###.###', '......###.###', '###...###.###', '#####.#######', '#############', '.###########.', '.....###.....'],
    '¢': ['.....###....', '..#########.', '.##########.', '####.###....', '####.###....', '####.###....', '####.###....', '####.###....',
          '####.###....', '####.###....', '.##########.', '..#########.', '.....###....', '.....###....', '............', '............'],
    '♥': ['..............', '.####....####.', '######..######', '##############', '##############', '##############', '##############',
          '.############.', '..##########..', '...########...', '....######....', '.....####.....', '......##......', '..............',
          '..............', '..............'],
    '(': ['...####', '..####.', '.####..', '.####..', '####...', '####...', '####...', '####...', '####...', '####...', '####...', '####...',
          '.####..', '.####..', '..####.', '...####'],
    ')': ['####...', '.####..', '..####.', '..####.', '...####', '...####', '...####', '...####', '...####', '...####', '...####', '...####',
          '..####.', '..####.', '.####..', '####...'],
    '#': ['...###..###.', '...###..###.', '...###..###.', '############', '############', '..###..###..', '..###..###..', '..###..###..',
          '..###..###..', '############', '############', '.###..###...', '.###..###...', '.###..###...', '.###..###...', '............'],
}


def _font(face):
    if face not in _FONTS:
        fn, px = TTF[face]
        _FONTS[face] = ImageFont.truetype(os.path.join(HERE, 'px', fn), int(round(px)) if abs(px - round(px)) < 0.01 else px)
    return _FONTS[face]


def mask(s, face='silk', track=0):
    if face == 'ggd':
        import sys
        sys.path.insert(0, HERE)
        import gg_display as gd
        cols, x = [], 0
        for ch in s.upper():
            if ch == ' ':
                x += gd.glyph('I')[1] if 'I' in gd.GLYPHS else 8
                continue
            if ch in EXTRA:  # glyphs GG Display lacks, pixelled in its weight (16 rows, 4-px strokes)
                rows = EXTRA[ch]
                cols.append((rows, x, ch))
                x += len(rows[0]) + gd.TRACK + track
                continue
            g = ch if ch in gd.GLYPHS else {'É': 'E', 'È': 'E', 'À': 'A', 'Ç': 'C', 'Ô': 'O'}.get(ch, '?')
            if g not in gd.GLYPHS:
                continue
            rows, adv, _ = gd.glyph(g)
            cols.append((rows, x, ch))
            x += len(rows[0]) + gd.TRACK + track
        h = max([gd.CAP] + [len(r) for r, _, _ in cols]) + 4
        m = np.zeros((h, max(1, x - gd.TRACK - track)), bool)
        for rows, x0, ch in cols:
            for y, r in enumerate(rows):
                for xx, c in enumerate(r):
                    if c == '#':
                        m[4 + y, x0 + xx] = True
            if ch in 'ÉÈ':  # an accent pixelled on
                w = len(rows[0])
                c0 = x0 + w // 2
                for yy, (a, b) in enumerate(((1, 4), (-1, 2), (-3, 0)) if ch == 'É' else ((-3, 0), (-1, 2), (1, 4))):
                    m[yy, max(0, c0 + a):c0 + b] = True
        return m
    f = _font(face)
    asc, desc = f.getmetrics()
    w = int(np.ceil(f.getlength(s))) + 2 + track * len(s)
    im = Image.new('1', (max(w, 1), asc + desc + 2), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    if track:
        x = 0
        for ch in s:
            d.text((x, 0), ch, font=f, fill=1)
            x += f.getlength(ch) + track
    else:
        d.text((0, 0), s, font=f, fill=1)
    m = np.array(im, bool)
    cols = np.nonzero(m.any(0))[0]
    m = m[:, :cols[-1] + 1] if len(cols) else m[:, :1]
    return m


def _dilate(m, r):
    if r <= 0:
        return m
    out = np.zeros((m.shape[0] + 2 * r, m.shape[1] + 2 * r), bool)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                out[r + dy:r + dy + m.shape[0], r + dx:r + dx + m.shape[1]] |= m
    return out


def _rgb(c):
    if isinstance(c, str):
        c = int(c.lstrip('#'), 16)
    if isinstance(c, tuple):
        return c
    return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


def _stamp(im, m, x, y, col):
    a = Image.fromarray((np.asarray(m) * 255).astype(np.uint8), 'L')
    if im.mode == 'L':  # a mask print: col is a grey level (an int 0..255)
        im.paste(Image.new('L', a.size, int(col) if not isinstance(col, (tuple, str)) else 255), (int(x), int(y)), a)
        return
    alpha = col[3] if isinstance(col, tuple) and len(col) == 4 else 255
    c = _rgb(col)[:3]
    im.paste(Image.new('RGBA' if im.mode == 'RGBA' else 'RGB', a.size, c + ((alpha,) if im.mode == 'RGBA' else ())), (int(x), int(y)), a)


def size(s, face='silk', k=1, track=0):
    m = mask(s, face, track)
    ys = np.nonzero(m.any(1))[0]
    return m.shape[1] * k, (ys[-1] - ys[0] + 1) * k if len(ys) else 0


def put(im, s, x, y, face='silk', k=1, fill=0x1a1412, anchor='lt', outline=None, shadow=None, track=0, fills=None):
    """Set s at (x, y). anchor: 'l'/'m'/'r' + 't' (top of the ink) / 'm' / 'b' (bottom of the ink). outline: [(r font px,
    col), ...] innermost first; shadow: (dx, dy font px, col), cast by the outermost silhouette."""
    m = mask(s, face, track)
    ys = np.nonzero(m.any(1))[0]
    if not len(ys):
        return (x, y, x, y)
    m = m[ys[0]:ys[-1] + 1]
    M_ = np.repeat(np.repeat(np.asarray(m), k, 0), k, 1)
    w, h = M_.shape[1], M_.shape[0]
    ax = {'l': 0, 'm': w / 2, 'r': w}[anchor[0]]
    ay = {'t': 0, 'm': h / 2, 'b': h}[anchor[1]]
    x0, y0 = int(round(x - ax)), int(round(y - ay))
    layers = []
    sil = M_
    pad = 0
    for r, col in (outline or []):
        sil = _dilate(sil, r * k)
        pad += r * k
        layers.append((sil, pad, col))
    if shadow:
        dx, dy, col = shadow
        _stamp(im, sil, x0 - pad + dx * k, y0 - pad + dy * k, col)
    for sl, pd, col in reversed(layers):
        _stamp(im, sl, x0 - pd, y0 - pd, col)
    if fills:  # per-row colour bands (a two-tone fill)
        for i, (frac, col) in enumerate(fills):
            band = np.zeros_like(M_)
            a, b = int(h * frac[0]), int(h * frac[1])
            band[a:b] = M_[a:b]
            _stamp(im, band, x0, y0, col)
    else:
        _stamp(im, M_, x0, y0, fill)
    return (x0 - pad, y0 - pad, x0 + w + pad, y0 + h + pad)


def fit(s, maxw, options=(('j15', 3), ('j15', 2), ('j10', 2), ('j10', 1), ('micro', 1))):
    """The first (face, scale) of options whose width fits maxw."""
    for face, k in options:
        if size(s, face, k)[0] <= maxw:
            return face, k
    return options[-1]


def para(im, text, x, y, w, face='micro', k=1, fill=0x1a1412, lh=None, align='l'):
    """Word-wrapped lines in width w; returns the y after the last line."""
    words = text.split(' ')
    lines, cur = [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if size(t, face, k)[0] > w and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = t
    if cur:
        lines.append(cur)
    m = mask('Hg', face)
    lh = lh or (m.shape[0] * k + k)
    for ln in lines:
        xx = x if align == 'l' else x + (w - size(ln, face, k)[0]) / 2 if align == 'm' else x + w - size(ln, face, k)[0]
        put(im, ln, xx, y, face, k, fill)
        y += lh
    return y
