"""r11-toys: pixel-art type for everything BUSHED bakes into textures (owner, round 11: "not a single non-pixel-art font").

Faces (all set on their native pixel grid, never anti-aliased):
  ggd    GG Display, Gacha Garage's own hand-pixelled title face (tools/fonts/gg_display.py, the owner's project)
  silk / silkb   Silkscreen Regular / Bold (Jason Kottke, OFL)   cap 5: labels, small print
  ps2p   Press Start 2P (CodeMan38, OFL)                         8 px arcade caps
  j10 / j15      Jersey 10 / 15 (Sarah Cadigan-Fried, OFL)        condensed varsity display
  micro  Micro 5 (Sarah Cadigan-Fried, OFL)                       the tiniest print
The TTFs live in tools/fonts/px (fetched from github.com/google/fonts, OFL.txt beside them).

    python3 tools/fonts/pxfont.py            -> tools/fonts/pxfonts.json (glyph bitmaps, for Blender scripts: no PIL there)
    import pxfont; m = pxfont.mask('GÉRARD', 'ggd')   -> numpy bool (rows, cols), row 0 at the top
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
JSON = os.path.join(HERE, 'pxfonts.json')
TTF = {'silk': ('Silkscreen-Regular.ttf', 8), 'silkb': ('Silkscreen-Bold.ttf', 8), 'ps2p': ('PressStart2P-Regular.ttf', 8),
       'j10': ('Jersey10-Regular.ttf', 1400 / 75), 'j15': ('Jersey15-Regular.ttf', 27), 'micro': ('Micro5-Regular.ttf', 11)}
# the native ems, as src/places/tools/print/pixtype.py FACES has them (Jersey 10 at 18.67 px, Micro 5 at 11 px: on their grids)
CHARS = ''.join(chr(c) for c in range(32, 127)) + 'ÉÈÀÂÇÔÛÎéèàâçôûî·¢$×№'


def _bake():
    from PIL import Image, ImageDraw, ImageFont
    out = {}
    for name, (fn, px) in TTF.items():
        f = ImageFont.truetype(os.path.join(HERE, 'px', fn), int(round(px)) if abs(px - round(px)) < 0.01 else px)
        asc, desc = f.getmetrics()
        H = asc + desc
        g = {}
        for ch in CHARS:
            try:
                w = int(round(f.getlength(ch)))
            except Exception:  # noqa: BLE001
                continue
            if w <= 0 and ch != ' ':
                continue
            im = Image.new('1', (max(w, 1) + 4, H + 4), 0)
            d = ImageDraw.Draw(im)
            d.fontmode = '1'
            d.text((0, 0), ch, font=f, fill=1)
            px_ = im.load()
            rows = [''.join('#' if px_[x, y] else '.' for x in range(max(w, 1))) for y in range(H)]
            g[ch] = rows
        out[name] = {'h': H, 'base': asc, 'g': g}
    # GG Display (hand-pixelled caps): accents drawn on for French names
    import gg_display as gd
    g = {}
    for ch in [' '] + sorted(gd.GLYPHS):
        rows, adv, _ = gd.glyph(ch)
        g[ch] = ['.' * len(rows[0])] * 5 + rows if ch != ' ' else ['.' * adv] * (gd.CAP + 5)
    for src, acc, name in (('E', 'acute', 'É'), ('E', 'grave', 'È'), ('A', 'grave', 'À'), ('C', None, 'Ç')):
        rows = [r for r in g[src]]
        w = len(rows[-1])
        if acc:
            mark = ['......####', '....####..', '...###....'] if acc == 'acute' else ['###.......', '..####....', '....###...']
            mark = [m[:w].ljust(w, '.') for m in mark]
            c0 = (w - 10) // 2
            mark = [('.' * c0 + m)[:w].ljust(w, '.') for m in mark]
            rows = [r for r in rows[:1]] + mark + ['.' * w] + rows[5:]
            rows = rows[:5 + gd.CAP] if len(rows) > 5 + gd.CAP else rows
        g[name] = rows
    from pxtext import EXTRA  # the glyphs GG Display lacks ($ + : / ( ) # · – ♥ ¢), drawn in its weight
    for ch, rows in EXTRA.items():
        g[ch] = ['.' * len(rows[0])] * 5 + rows
    out['ggd'] = {'h': gd.CAP + 5, 'base': gd.CAP + 5, 'g': g, 'track': gd.TRACK}
    json.dump(out, open(JSON, 'w'))
    print('pxfonts.json', {k: len(v['g']) for k, v in out.items()})


_F = None


def faces():
    global _F
    if _F is None:
        _F = json.load(open(JSON))
    return _F


def mask(s, face='silk', track=None, upper=False):
    """The text as a numpy bool bitmap (rows, cols), row 0 at the top (font pixels)."""
    import numpy as np
    F = faces()[face]
    tr = F.get('track', 1) if track is None else track
    g = F['g']
    cols = []
    x = 0
    for ch in (s.upper() if upper or face == 'ggd' else s):
        rows = g.get(ch) or g.get(ch.upper()) or g.get('?')
        cols.append((rows, x))
        x += len(rows[0]) + (tr if ch != ' ' else 0)
    m = np.zeros((F['h'], max(x - tr, 1)), bool)
    for rows, x0 in cols:
        for y, r in enumerate(rows[:F['h']]):
            for xx, c in enumerate(r):
                if c == '#' and x0 + xx < m.shape[1]:
                    m[y, x0 + xx] = True
    # trim empty rows top / bottom
    ys = np.nonzero(m.any(1))[0]
    return m[ys[0]:ys[-1] + 1] if len(ys) else m


if __name__ == '__main__':
    import sys
    sys.path.insert(0, HERE)
    _bake()
