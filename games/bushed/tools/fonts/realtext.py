"""realtext.py (r12-fonts): pxtext's call shape, set in the game's real typefaces instead of pixel faces.

The Blender-side 2D bakes written for tools/fonts/pxtext.py (the BUSHED BOBBLERS packaging) import this in its place.
A pixel face name and a scale k still pick the cap height that face had, so a layout keeps its sizes and anchors; the
letters are real type now (src/places/tools/print/realtype.py: Lilita One, Inter, Oswald, Caveat; all SIL OFL 1.1),
antialiased and kerned, never snapped to a pixel grid.

  pixel face  ->  real role (realtype.py)          caps at k=1
  ggd             toy    Lilita One                 16 px   the chunky display lines
  silkb / ps2p    label  Inter 700, tracked caps    5 / 6.5 px
  silk            small  Inter 500                  5 px    barcode digits
  micro           big    Oswald 600                 5 px    the small print (condensed, as Micro 5 was)
  j10 / j15       big    Oswald 600                 10 / 15 px
  tiny5i          hand   Caveat 700                 10 px
  (any realtype role name, e.g. 'sign', 'display', 'serif', 'type', 'hand', 'slab', also works, at its own caps)

  size(s, face, k)   (w, h) of the line in output px
  mask(s, face)      the line's coverage at k=1 (float rows x cols, 0..1)
  put(im, s, x, y, face, k, fill, anchor='lt', outline=[(r, col), ...], shadow=(dx, dy, col), track)
                     anchor: 'l' / 'm' / 'r' + 't' (cap top) / 'm' (cap middle) / 'b' (baseline); returns the bbox
  fit(s, maxw, options)  the first (face, k) of options that fits maxw
  para(im, text, x, y, w, face, k, fill)  word-wrapped lines; returns the y after the last
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'src', 'places', 'tools', 'print'))
import realtype as RT  # noqa: E402

FACE = {'ggd': ('toy', 1.6), 'silkb': ('label', 1.0), 'ps2p': ('label', 1.3), 'silk': ('small', 1.0), 'micro': ('big', 1 / 3),
        'j10': ('big', 10 / 15), 'j15': ('big', 1.0), 'tiny5i': ('hand', 1.0)}


def _f(face):
    if face in FACE:
        return FACE[face]
    return (face, 1.0) if face in RT.ROLES else ('body', 0.5)  # a realtype role by name (sign, display, serif, hand, ...)


def size(s, face='silk', k=1, track=0):
    role, kk = _f(face)
    return RT.width(s, role, kk * k, track / kk), RT.FACES[role][2] * kk * k


def mask(s, face='silk', track=0):
    role, kk = _f(face)
    return np.asarray(RT.mask(s, role, kk, track / kk).im, dtype=np.float32) / 255.0


def _put(im, s, x, y, role, K, col, anchor, outline=None, track=0):
    if im.mode == 'L':  # a mask print (the fill is a grey level): set the type white on black, paste through it
        tmp = Image.new('RGB', im.size, (0, 0, 0))
        r = RT.put(tmp, s, x, y, role, K, (255, 255, 255), anchor, outline=(outline[0], (255, 255, 255)) if outline else None, track=track)
        im.paste(Image.new('L', im.size, int(col) if not isinstance(col, (tuple, str)) else 255), (0, 0), tmp.convert('L'))
        return r
    return RT.put(im, s, x, y, role, K, col, anchor, outline=outline, track=track)


def put(im, s, x, y, face='silk', k=1, fill=0x1a1412, anchor='lt', outline=None, shadow=None, track=0, fills=None):
    role, kk = _f(face)
    K = kk * k
    a = anchor[0] + {'t': 't', 'm': 'm', 'b': 's'}[anchor[1]]
    tr = track / kk
    cum, rr = [], 0
    for r, col in (outline or []):
        rr += r
        cum.append((rr, col))
    if shadow:  # cast by the outermost silhouette
        dx, dy, col = shadow
        R = cum[-1][0] if cum else 0
        _put(im, s, x + dx * k, y + dy * k, role, K, col, a, (R / kk, col) if R else None, tr)
    for R, col in reversed(cum):
        _put(im, s, x, y, role, K, col, a, (R / kk, col), tr)
    w, h = _put(im, s, x, y, role, K, fills[0][1] if fills else fill, a, None, tr)
    x0 = x - {'l': 0, 'm': w / 2, 'r': w}[anchor[0]]
    y0 = y - {'t': 0, 'm': h / 2, 'b': h}[anchor[1]]
    p = (cum[-1][0] * k) if cum else 0
    return (x0 - p, y0 - p, x0 + w + p, y0 + h + p)


def fit(s, maxw, options=(('j15', 3), ('j15', 2), ('j10', 2), ('j10', 1), ('micro', 1))):
    for face, k in options:
        if size(s, face, k)[0] <= maxw:
            return face, k
    return options[-1]


def para(im, text, x, y, w, face='micro', k=1, fill=0x1a1412, lh=None, align='l'):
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
    lh = lh or size('H', face, k)[1] * 1.9
    for ln in lines:
        lw = size(ln, face, k)[0]
        xx = x if align == 'l' else x + (w - lw) / 2 if align == 'm' else x + w - lw
        put(im, ln, xx, y, face, k, fill)
        y += lh
    return y
