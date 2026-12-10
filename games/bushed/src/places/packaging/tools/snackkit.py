# r12-snacks: the snack-aisle print engine, on top of pk.Canvas. Snack packaging is the loud end of the store:
# kerned vector type in real OFL faces (HarfBuzz shaping through Pillow's raqm layout), stacked outlines and
# extruded 3D letters, arched and bulged logos, sunburst rays, Ben-Day halftones, gradients, clipped layers, photo
# cut-outs and one-ink line art from real public-domain plates (hand-tinted the way a printer would), sticker
# borders, foil and film. Never pixel type: everything here is smooth, antialiased, kerned.
#
#   from snackkit import SC, T, para, rays, halftone, grad, ...
#   c = SC(w_mm, h_mm, dpm, bg, sub, seed)   # a pk.Canvas with clip() and the helpers below as methods too
import math, os, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageOps
import pk
from pk import Canvas, hexc, mix, fetch, SOURCES

pk.PIXEL = False  # r12-snacks: the snack atlas is set in vector type only (art direction v7: no pixel fonts)

# ------------------------------------------------------------------------------------------------ fonts
AX = {'w': 'Weight', 's': 'Softness', 'o': 'Optical Size', 'd': 'Width', 'k': 'Wonky'}
_fonts = {}


def tfont(spec: str, px: float) -> ImageFont.FreeTypeFont:
    """a face from sources.json 'fonts' by key, with variable axes by tag: 'fraunces:w900:s100:o144'"""
    parts = spec.split(':')
    key = parts[0]
    ck = (spec, int(round(px)))
    f = _fonts.get(ck)
    if f is not None:
        return f
    src = SOURCES['fonts'][key]
    path = fetch(src['url'], os.path.basename(src['url']).replace('%5B', '[').replace('%5D', ']'))
    f = ImageFont.truetype(path, max(4, int(round(px))), layout_engine=ImageFont.Layout.RAQM)
    if len(parts) > 1:
        want = {}
        for p in parts[1:]:
            tag = ''.join(ch for ch in p if ch.isalpha())
            val = float(p[len(tag):])
            want[AX[tag]] = val
        try:
            axes = f.get_variation_axes()
            vals = []
            for a in axes:
                n = a['name'].decode() if isinstance(a['name'], bytes) else a['name']
                vals.append(want.get(n, a['default']))
            f.set_variation_by_axes(vals)
        except Exception:
            pass
    f._snk_path = path
    _fonts[ck] = f
    return f


_cmaps = {}


def _check_glyphs(f, s, spec):
    """warn (once per face and character) when a face has no glyph for a character: never ship a tofu box"""
    p = getattr(f, '_snk_path', None)
    if not p:
        return
    if p not in _cmaps:
        from fontTools.ttLib import TTFont
        _cmaps[p] = (set(TTFont(p).getBestCmap().keys()), set())
    cm, warned = _cmaps[p]
    for ch in set(s):
        if ch.strip() and ord(ch) not in cm and ch not in warned:
            warned.add(ch)
            print(f'  ! no glyph {ch!r} (U+{ord(ch):04X}) in {spec}')


# ------------------------------------------------------------------------------------------------ canvas
class SC(Canvas):
    """pk.Canvas plus clipping: with c.clip(mask_fn): ... draws only inside the mask (mm shapes or an L image)"""

    def clip(self, mask):
        return _Clip(self, mask)

    def mask_img(self, mask):
        """an L mask (working px) from: ('rect', x, y, w, h, r) / ('ellipse', cx, cy, rx, ry) / ('poly', pts) /
        Image (already working px) / callable(draw, s) drawing white"""
        if isinstance(mask, Image.Image):
            return mask
        m = Image.new('L', (self.W, self.H), 0)
        d = ImageDraw.Draw(m)
        if callable(mask):
            mask(d, self.s)
        elif mask[0] == 'rect':
            _, x, y, w, h, *r = mask
            rr = self.p(r[0]) if r else 0
            d.rounded_rectangle(self.box(x, y, w, h), rr, fill=255)
        elif mask[0] == 'ellipse':
            _, cx, cy, rx, ry = mask
            d.ellipse([(cx - rx) * self.s, (cy - ry) * self.s, (cx + rx) * self.s, (cy + ry) * self.s], fill=255)
        elif mask[0] == 'poly':
            d.polygon([(x * self.s, y * self.s) for x, y in mask[1]], fill=255)
        return m


class _Clip:
    def __init__(self, c, mask):
        self.c, self.mask = c, mask

    def __enter__(self):
        c = self.c
        self.m = c.mask_img(self.mask)
        self.saved = (c.col.copy(), c.rough.copy(), c.metal.copy(), c.height.copy())
        return c

    def __exit__(self, *a):
        c = self.c
        inv = ImageOps.invert(self.m)
        col, r, m, h = self.saved
        c.col.paste(col, (0, 0), inv)
        c.rough.paste(r, (0, 0), inv)
        c.metal.paste(m, (0, 0), inv)
        c.height.paste(h, (0, 0), inv)
        c.dc, c.dr, c.dm, c.dh = ImageDraw.Draw(c.col), ImageDraw.Draw(c.rough), ImageDraw.Draw(c.metal), ImageDraw.Draw(c.height)


def _mat_paste(c, alpha, pos, ink, emboss=0):
    if ink is None:
        return
    r, m = c._inkmat(ink)
    c.rough.paste(int(r * 255), pos, alpha)
    c.metal.paste(int(m * 255), pos, alpha)
    if emboss:
        c.height.paste(int(128 + emboss * 120), pos, alpha)


def _fillimg(fill, size):
    """a fill: a colour, ('v', top, bottom[, mid]) vertical gradient, ('h', left, right) horizontal"""
    W, H = size
    if isinstance(fill, tuple) and len(fill) >= 3 and fill[0] in ('v', 'h'):
        cols = [np.array(hexc(x), np.float32) for x in fill[1:]]
        n = W if fill[0] == 'h' else H
        t = np.linspace(0, 1, max(2, n))
        seg = len(cols) - 1
        idx = np.minimum((t * seg).astype(int), seg - 1)
        f = (t * seg - idx)[:, None]
        line = np.array([cols[i] for i in idx]) * (1 - f) + np.array([cols[i + 1] for i in idx]) * f
        if fill[0] == 'h':
            a = np.broadcast_to(line[None, :, :], (H, W, 3))
        else:
            a = np.broadcast_to(line[:, None, :], (H, W, 3))
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return Image.new('RGB', size, hexc(fill))


# ------------------------------------------------------------------------------------------------ type
def T(c, x, y, s, spec, size, fill='#000', anchor='mm', track=0.0, maxw=None, sx=1.0, strokes=(), extrude=None,
      shadow=None, rot=0.0, warp=None, ink='ink', emboss=0, shine=None, skew=0.0, fill_ink=None, stroke_ink=None):
    """kerned vector type. size: em in mm. anchor: [lmr][tmbs] (m = middle of the caps, s = baseline).
    strokes: [(width_mm, colour), ...] outermost first. extrude: (dx_mm, dy_mm, colour) a solid 3D drop.
    shadow: (dx, dy, colour, blur_mm, alpha). warp: ('arch', mm) | ('bulge', k) | ('wave', mm, cycles) | ('flag', mm).
    shine: (colour, alpha) a gloss band over the top half of the fill. Returns the advance width in mm."""
    if not s:
        return 0.0
    f = tfont(spec, c.p(size))
    _check_glyphs(f, s, spec)
    tr = c.p(track)
    total = f.getlength(s) + tr * (len(s) - 1)
    sw = [max(1, int(round(c.p(w)))) for w, _ in strokes]
    smax = max(sw or [0])
    ex = (c.p(extrude[0]), c.p(extrude[1])) if extrude else (0, 0)
    sh = (c.p(shadow[0]), c.p(shadow[1]), c.p(shadow[3] if len(shadow) > 3 else 0.5)) if shadow else (0, 0, 0)
    pad = int(smax + abs(ex[0]) + abs(ex[1]) + abs(sh[0]) + abs(sh[1]) + sh[2] * 3 + 6)
    asc, desc = f.getmetrics()
    Wl, Hl = int(total + 2 * pad + 4), int(asc + desc + 2 * pad + 4)
    if warp and warp[0] in ('arch', 'wave', 'flag'):
        extra = int(abs(c.p(warp[1])) + 2)
        Hl += extra * 2
        pad_y = pad + extra
    else:
        pad_y = pad

    def mk(stw):
        m = Image.new('L', (Wl, Hl), 0)
        d = ImageDraw.Draw(m)
        if tr == 0:
            d.text((pad, pad_y), s, font=f, fill=255, stroke_width=stw, stroke_fill=255)
        else:
            for i, ch in enumerate(s):
                d.text((pad + f.getlength(s[:i]) + tr * i, pad_y), ch, font=f, fill=255, stroke_width=stw, stroke_fill=255)
        return m
    core = mk(0)
    outer = mk(smax) if smax else core
    lay = Image.new('RGBA', (Wl, Hl), (0, 0, 0, 0))
    matm = Image.new('L', (Wl, Hl), 0)  # coverage, for the material channels
    if shadow:
        a = outer.filter(ImageFilter.GaussianBlur(sh[2])) if sh[2] > 0.5 else outer
        if len(shadow) > 4:
            a = a.point(lambda v: int(v * shadow[4]))
        sl = Image.new('RGBA', (Wl, Hl), hexc(shadow[2]) + (0,))
        sl.putalpha(ImageChops.offset(a, int(sh[0]), int(sh[1])))
        lay = Image.alpha_composite(lay, sl)
    if extrude:
        n = int(max(abs(ex[0]), abs(ex[1]))) + 1
        ecol = extrude[2]
        acc = Image.new('L', (Wl, Hl), 0)
        for k in range(1, n + 1):
            acc = ImageChops.lighter(acc, ImageChops.offset(outer, int(round(ex[0] * k / n)), int(round(ex[1] * k / n))))
        el = Image.new('RGBA', (Wl, Hl), hexc(ecol) + (0,))
        el.putalpha(acc)
        lay = Image.alpha_composite(lay, el)
        matm = ImageChops.lighter(matm, acc)
    for (w, colr), stw in sorted(zip(strokes, sw), key=lambda z: -z[1]):
        m = mk(stw)
        sl = Image.new('RGBA', (Wl, Hl), hexc(colr) + (0,))
        sl.putalpha(m)
        lay = Image.alpha_composite(lay, sl)
        matm = ImageChops.lighter(matm, m)
    fl = _fillimg(fill, (Wl, Hl)).convert('RGBA') if not (isinstance(fill, tuple) and fill[0] in ('v', 'h')) else None
    if fl is None:
        bb = core.getbbox() or (0, 0, Wl, Hl)
        g = _fillimg(fill, (bb[2] - bb[0], bb[3] - bb[1])).convert('RGBA')
        fl = Image.new('RGBA', (Wl, Hl), (0, 0, 0, 0))
        fl.paste(g, (bb[0], bb[1]))
    fl.putalpha(core)
    lay = Image.alpha_composite(lay, fl)
    if shine:
        bb = core.getbbox() or (0, 0, Wl, Hl)
        gm = Image.new('L', (Wl, Hl), 0)
        gd = ImageDraw.Draw(gm)
        yh = bb[1] + (bb[3] - bb[1]) * 0.46
        gd.rectangle([0, bb[1], Wl, yh], fill=int(255 * shine[1]))
        gm = ImageChops.multiply(gm.filter(ImageFilter.GaussianBlur(max(1, (bb[3] - bb[1]) * 0.04))), core)
        sl = Image.new('RGBA', (Wl, Hl), hexc(shine[0]) + (0,))
        sl.putalpha(gm)
        lay = Image.alpha_composite(lay, sl)
    matm = ImageChops.lighter(matm, core)
    # metrics for anchoring (before any distortion)
    capbb = f.getbbox('H')
    cap_top, cap_bot = pad_y + capbb[1], pad_y + capbb[3]
    base = pad_y + capbb[3]
    x0, x1 = pad, pad + total
    # condense
    scale = sx
    if maxw is not None and total * sx > c.p(maxw):
        scale = c.p(maxw) / total
    if abs(scale - 1) > 1e-3:
        nw = max(1, int(Wl * scale))
        lay = lay.resize((nw, Hl), Image.LANCZOS)
        matm = matm.resize((nw, Hl), Image.LANCZOS)
        x0, x1 = x0 * scale, x1 * scale
        Wl = nw
    if warp:
        lay, matm = _warp(lay, matm, warp, c, x0, x1, (cap_top + cap_bot) / 2)
    if skew:
        k = math.tan(math.radians(skew))
        lay = lay.transform(lay.size, Image.AFFINE, (1, k, -k * base, 0, 1, 0), Image.BICUBIC)
        matm = matm.transform(matm.size, Image.AFFINE, (1, k, -k * base, 0, 1, 0), Image.BICUBIC)
    ax = {'l': x0, 'm': (x0 + x1) / 2, 'r': x1}[anchor[0]]
    ay = {'t': cap_top, 'm': (cap_top + cap_bot) / 2, 'b': cap_bot, 's': base}[anchor[1]]
    if rot:
        # rotate about the anchor point
        cxp, cyp = ax, ay
        big = max(lay.width, lay.height) * 2
        L = Image.new('RGBA', (big, big), (0, 0, 0, 0))
        M = Image.new('L', (big, big), 0)
        ox, oy = int(big / 2 - cxp), int(big / 2 - cyp)
        L.paste(lay, (ox, oy))
        M.paste(matm, (ox, oy))
        lay = L.rotate(rot, resample=Image.BICUBIC)
        matm = M.rotate(rot, resample=Image.BICUBIC)
        ax, ay = big / 2, big / 2
    px, py = c.pt(x, y)
    pos = (int(round(px - ax)), int(round(py - ay)))
    c.col.paste(lay.convert('RGB'), pos, lay.getchannel('A'))
    _mat_paste(c, matm, pos, ink, emboss)
    return total * scale / c.s


def _warp(lay, matm, warp, c, x0, x1, ymid):
    a = np.asarray(lay).astype(np.float32)
    m = np.asarray(matm).astype(np.float32)
    H, W = m.shape
    xs = np.arange(W, dtype=np.float32)
    t = np.clip((xs - x0) / max(1, x1 - x0), 0, 1)
    if warp[0] == 'arch':  # bridge: the middle rises (negative mm sags)
        dy = -c.p(warp[1]) * np.sin(np.pi * t)
        sc = np.ones(W, np.float32)
    elif warp[0] == 'wave':
        cyc = warp[2] if len(warp) > 2 else 1
        dy = -c.p(warp[1]) * np.sin(2 * np.pi * cyc * t)
        sc = np.ones(W, np.float32)
    elif warp[0] == 'flag':
        dy = -c.p(warp[1]) * np.sin(np.pi * 2 * t) * 0.5
        sc = 1 + 0.08 * np.cos(np.pi * 2 * t)
    else:  # bulge: taller in the middle
        dy = np.zeros(W, np.float32)
        sc = 1 + warp[1] * np.sin(np.pi * t)
    ys = np.arange(H, dtype=np.float32)[:, None]
    src_y = ymid + (ys - ymid - dy[None, :]) / sc[None, :]
    y0 = np.clip(np.floor(src_y).astype(int), 0, H - 1)
    y1 = np.clip(y0 + 1, 0, H - 1)
    fy = np.clip(src_y - np.floor(src_y), 0, 1)
    cols = np.arange(W)[None, :].repeat(H, 0)
    valid = ((src_y >= 0) & (src_y <= H - 1)).astype(np.float32)

    def samp(img):
        if img.ndim == 3:
            return (img[y0, cols] * (1 - fy[..., None]) + img[y1, cols] * fy[..., None]) * valid[..., None]
        return (img[y0, cols] * (1 - fy) + img[y1, cols] * fy) * valid
    a2, m2 = samp(a), samp(m)
    return Image.fromarray(np.clip(a2, 0, 255).astype(np.uint8), 'RGBA'), Image.fromarray(np.clip(m2, 0, 255).astype(np.uint8))


def para(c, x, y, w, s, spec, size, fill='#111', lead=1.22, align='l', ink='ink', track=0.0):
    """a wrapped paragraph (kerned) from the top-left; '\\n' breaks; returns the height used (mm)"""
    f = tfont(spec, c.p(size))
    lines = []
    for block in s.split('\n'):
        cur = ''
        for wd in block.split(' '):
            t = (cur + ' ' + wd).strip()
            if f.getlength(t) + c.p(track) * len(t) > c.p(w) and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = t
        lines.append(cur)
    yy = y
    for ln in lines:
        if ln:
            xx = x if align == 'l' else (x + w / 2 if align == 'c' else x + w)
            T(c, xx, yy, ln, spec, size, fill, anchor={'l': 'l', 'c': 'm', 'r': 'r'}[align] + 't', ink=ink, track=track, maxw=w)
        yy += size * lead
    return yy - y


def fit_size(c, s, spec, size, maxw, track=0.0):
    """the largest size <= size at which s fits maxw (mm)"""
    f = tfont(spec, c.p(size))
    w = (f.getlength(s) + c.p(track) * (len(s) - 1)) / c.s
    return size if w <= maxw else size * maxw / w


def arc(c, cx, cy, r, s, spec, size, fill, start=-90.0, track=0.0, inside=False, strokes=(), ink='ink'):
    """kerned type round a circle, centred on `start` degrees (-90 = top); inside reads along the bottom"""
    f = tfont(spec, c.p(size))
    _check_glyphs(f, s, spec)
    tr = c.p(track)
    R = c.p(r)
    adv = [f.getlength(s[:i + 1]) - f.getlength(s[:i]) + tr for i in range(len(s))]
    total = sum(adv)
    sgn = -1 if inside else 1
    ang = math.radians(start) - sgn * total / R / 2
    sw = [max(1, int(round(c.p(w)))) for w, _ in strokes]
    smax = max(sw or [0])
    for ch, a_w in zip(s, adv):
        a = ang + sgn * (a_w / 2) / R
        if ch.strip():
            pad = smax + 4
            gw, gh = int(a_w + 2 * pad + 4), int(f.getmetrics()[0] + f.getmetrics()[1] + 2 * pad)
            lay = Image.new('RGBA', (gw, gh), (0, 0, 0, 0))
            cov = Image.new('L', (gw, gh), 0)
            for (w, colr), st in sorted(zip(strokes, sw), key=lambda z: -z[1]):
                m = Image.new('L', (gw, gh), 0)
                ImageDraw.Draw(m).text((pad, pad), ch, font=f, fill=255, stroke_width=st, stroke_fill=255)
                l2 = Image.new('RGBA', (gw, gh), hexc(colr) + (0,))
                l2.putalpha(m)
                lay = Image.alpha_composite(lay, l2)
                cov = ImageChops.lighter(cov, m)
            m = Image.new('L', (gw, gh), 0)
            ImageDraw.Draw(m).text((pad, pad), ch, font=f, fill=255)
            l2 = Image.new('RGBA', (gw, gh), hexc(fill) + (0,))
            l2.putalpha(m)
            lay = Image.alpha_composite(lay, l2)
            cov = ImageChops.lighter(cov, m)
            capbb = f.getbbox('H')
            cyl = pad + (capbb[1] + capbb[3]) / 2
            cxl = pad + (f.getlength(ch)) / 2
            big = int(max(gw, gh) * 2.2)
            L = Image.new('RGBA', (big, big), (0, 0, 0, 0))
            M = Image.new('L', (big, big), 0)
            L.paste(lay, (int(big / 2 - cxl), int(big / 2 - cyl)))
            M.paste(cov, (int(big / 2 - cxl), int(big / 2 - cyl)))
            deg = -math.degrees(a) - 90 if not inside else -math.degrees(a) + 90
            L = L.rotate(deg, resample=Image.BICUBIC)
            M = M.rotate(deg, resample=Image.BICUBIC)
            gx, gy = cx * c.s + math.cos(a) * R, cy * c.s + math.sin(a) * R
            pos = (int(gx - big / 2), int(gy - big / 2))
            c.col.paste(L.convert('RGB'), pos, L.getchannel('A'))
            _mat_paste(c, M, pos, ink)
        ang += sgn * a_w / R


# ------------------------------------------------------------------------------------------------ fills
def grad(c, x, y, w, h, stops, vertical=True, ink='ink', mask=None):
    """a linear gradient box (stops: colours, evenly spaced)"""
    W, H = int(c.p(w)), int(c.p(h))
    im = _fillimg(('v' if vertical else 'h',) + tuple(stops), (max(1, W), max(1, H)))
    pos = (int(c.p(x)), int(c.p(y)))
    a = Image.new('L', im.size, 255) if mask is None else mask
    c.col.paste(im, pos, a)
    _mat_paste(c, a, pos, ink)


def radial(c, cx, cy, r, c_in, c_out, ink='ink', power=1.0, ry=None):
    """a radial glow (c_in at the centre, c_out at r)"""
    ry = ry or r
    W, H = int(c.p(r * 2)), int(c.p(ry * 2))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    t = np.clip(d, 0, 1) ** power
    a, b = np.array(hexc(c_in), np.float32), np.array(hexc(c_out), np.float32)
    im = a * (1 - t[..., None]) + b * t[..., None]
    al = (np.clip((1 - d) * 8, 0, 1) * 255).astype(np.uint8)
    pos = (int(c.p(cx - r)), int(c.p(cy - ry)))
    A = Image.fromarray(al)
    c.col.paste(Image.fromarray(im.astype(np.uint8)), pos, A)
    _mat_paste(c, A, pos, ink)


def rays(c, cx, cy, r, n, col, col2=None, rot=0.0, ink='ink', taper=1.0):
    """a sunburst: n wedges of col (alternating with col2 if given) from (cx, cy)"""
    if col2:
        c.ellipse(cx, cy, r * 1.5, r * 1.5, fill=col2, ink=ink)
    for i in range(n):
        a0 = rot + 2 * math.pi * i / n
        a1 = a0 + math.pi / n * taper
        c.poly([(cx, cy), (cx + math.cos(a0) * r * 1.5, cy + math.sin(a0) * r * 1.5), (cx + math.cos(a1) * r * 1.5, cy + math.sin(a1) * r * 1.5)], fill=col, ink=ink)


def halftone(c, x, y, w, h, color, cell=2.0, angle=15.0, fn=None, ink='ink', rmax=0.5):
    """Ben-Day dots: fn(u, v) in 0..1 (u, v across the box) gives the dot's size; default a ramp to the bottom right"""
    fn = fn or (lambda u, v: (u + v) / 2)
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    diag = math.hypot(w, h)
    n = int(diag / cell) + 2
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            px, py = i * cell, j * cell
            gx = x + w / 2 + px * ca - py * sa
            gy = y + h / 2 + px * sa + py * ca
            if gx < x - cell or gx > x + w + cell or gy < y - cell or gy > y + h + cell:
                continue
            k = fn((gx - x) / w, (gy - y) / h)
            if k <= 0.02:
                continue
            rr = cell * rmax * min(1.0, k) * 1.05
            c.ellipse(gx, gy, rr, rr, fill=color, ink=ink)


def stripes_diag(c, x, y, w, h, col, width, gap, angle=45.0, ink='ink'):
    """diagonal stripes clipped to the box"""
    with c.clip(('rect', x, y, w, h)):
        L = math.hypot(w, h)
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        k = -L
        while k < L:
            cx, cy = x + w / 2 + k * ca, y + h / 2 + k * sa
            dx, dy = -sa * L, ca * L
            hw = width / 2
            c.poly([(cx - dx - ca * hw, cy - dy - sa * hw), (cx + dx - ca * hw, cy + dy - sa * hw), (cx + dx + ca * hw, cy + dy + sa * hw), (cx - dx + ca * hw, cy - dy + sa * hw)], fill=col, ink=ink)
            k += width + gap


def burst(c, cx, cy, r, n, fill, inner=0.78, rot=0.0, jag=0.0, ink='ink', outline=None, ow=0.0, seed=1):
    """a starburst / price-flash; jag randomises the points (a comic-book explosion)"""
    import random
    rng = random.Random(seed)
    pts = []
    for i in range(n * 2):
        a = rot + math.pi * i / n
        rr = r if i % 2 == 0 else r * inner
        rr *= 1 + (rng.random() - 0.5) * jag
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    if outline:
        c.poly(pts, fill=None, outline=outline, width=ow, ink=ink)
    c.poly(pts, fill=fill, ink=ink)
    if outline:
        c.poly(pts, outline=outline, width=ow, ink=ink)
    return pts


def scallop_badge(c, cx, cy, r, n, fill, depth=0.08, ink='ink'):
    pts = []
    for i in range(n * 10):
        a = 2 * math.pi * i / (n * 10)
        rr = r * (1 - depth * (1 - abs(math.cos(a * n / 2))))
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    c.poly(pts, fill=fill, ink=ink)


def ribbon(c, x0, y0, x1, y1, h, fill, shade=None, tail=8.0, fold=True, ink='ink'):
    """a straight ribbon band from (x0, y0) to (x1, y1) (its centre line), h tall, with folded swallowtail ends"""
    ang = math.atan2(y1 - y0, x1 - x0)
    ca, sa = math.cos(ang), math.sin(ang)
    nx, ny = -sa, ca
    hh = h / 2
    sh = shade or mix(fill, '#000000', 0.4)
    if fold:
        for (px, py, sgn) in ((x0, y0, -1), (x1, y1, 1)):
            bx, by = px + nx * h * 0.35, py + ny * h * 0.35
            tip = (bx + ca * sgn * tail, by + sa * sgn * tail)
            q = [(bx - ca * sgn * 2 - nx * hh, by - sa * sgn * 2 - ny * hh), (tip[0] - nx * hh, tip[1] - ny * hh),
                 (tip[0] - ca * sgn * tail * 0.35, tip[1] - sa * sgn * tail * 0.35), (tip[0] + nx * hh, tip[1] + ny * hh),
                 (bx - ca * sgn * 2 + nx * hh, by - sa * sgn * 2 + ny * hh)]
            c.poly(q, fill=sh, ink=ink)
    c.poly([(x0 - nx * hh, y0 - ny * hh), (x1 - nx * hh, y1 - ny * hh), (x1 + nx * hh, y1 + ny * hh), (x0 + nx * hh, y0 + ny * hh)], fill=fill, ink=ink)


# ------------------------------------------------------------------------------------------------ images
_srcs = {}


def src_img(key: str) -> Image.Image:
    """a sources.json picture: fetched, turned ('rot' degrees, counter-clockwise), cropped ('crop' fractions)"""
    if key in _srcs:
        return _srcs[key]
    s = SOURCES['images'][key]
    ext = '.png' if s['url'].endswith('.png') else '.jpg'
    p = fetch(s['url'], key + ext)
    im = Image.open(p)
    im = im.convert('L').convert('RGB') if im.mode in ('1', 'L', 'LA', 'P') and s.get('gray') else im.convert('RGB')
    if s.get('rot'):
        im = im.rotate(s['rot'], expand=True, fillcolor=(255, 255, 255))
    if 'crop' in s:
        x0, y0, x1, y1 = s['crop']
        W, H = im.size
        im = im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))
    _srcs[key] = im
    return im


def sub_img(key, box):
    """a sub-rectangle (fractions of the cropped source)"""
    im = src_img(key)
    W, H = im.size
    return im.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)))


def lineart(im: Image.Image, lo=0.32, hi=0.82, up=3):
    """a one-ink plate from a scanned line drawing: upscaled, the paper cleaned out; returns an L coverage mask"""
    g = im.convert('L')
    if up > 1:
        g = g.resize((g.width * up, g.height * up), Image.LANCZOS)
    a = np.asarray(g).astype(np.float32) / 255
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    t = t * t * (3 - 2 * t)
    return Image.fromarray(((1 - t) * 255).astype(np.uint8))


def cutout(im: Image.Image, tol=0.12, soft=0.06, grow=0, blur=1.0):
    """an RGBA cut-out of a subject photographed on white (studio sweep)"""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    mx = a.max(-1)
    mn = a.min(-1)
    sat = (mx - mn)
    white = np.clip((mn - (1 - tol)) / soft, 0, 1) * np.clip(1 - sat * 6, 0, 1)
    m = Image.fromarray(((1 - white) * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MedianFilter(5))
    if grow:
        m = m.filter(ImageFilter.MaxFilter(grow * 2 + 1) if grow > 0 else ImageFilter.MinFilter(-grow * 2 + 1))
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    out = im.convert('RGBA')
    out.putalpha(m)
    return out


def place(c, im: Image.Image, x, y, w, h=None, fit='cover', focus=(0.5, 0.5), mask=None, feather=0.0, ink='ink',
          opacity=1.0, sticker=None, shadow=None, rot=0.0):
    """paste an RGB/RGBA image in a box (mm). mask: None | 'oval' | 'circle' | ('poly', pts in 0..1) | ('round', r_mm)
    sticker: [(width_mm, colour), ...] borders round the masked shape (outermost first); shadow: (dx, dy, colour, blur, a)"""
    if h is None:
        h = w * im.height / im.width
    W, H = max(1, int(c.p(w))), max(1, int(c.p(h)))
    sw, sh = im.size
    sc = max(W / sw, H / sh) if fit == 'cover' else min(W / sw, H / sh)
    nw, nh = max(1, int(sw * sc)), max(1, int(sh * sc))
    rim = im.convert('RGBA').resize((nw, nh), Image.LANCZOS)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lay.paste(rim, (int((W - nw) * focus[0]), int((H - nh) * focus[1])))
    m = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(m)
    if mask is None:
        m.paste(255, (0, 0, W, H))
    elif mask in ('oval', 'circle'):
        md.ellipse([0, 0, W - 1, H - 1], fill=255)
    elif mask[0] == 'poly':
        md.polygon([(px * W, py * H) for px, py in mask[1]], fill=255)
    elif mask[0] == 'round':
        md.rounded_rectangle([0, 0, W - 1, H - 1], int(c.p(mask[1])), fill=255)
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(c.p(feather)))
    alpha = ImageChops.multiply(lay.getchannel('A'), m)
    if opacity < 1:
        alpha = alpha.point(lambda v: int(v * opacity))
    pad = int(max([c.p(sw_) for sw_, _ in (sticker or [])] + [0]) + (c.p(abs(shadow[0]) + abs(shadow[1]) + shadow[3] * 3) if shadow else 0) + 4)
    big = Image.new('RGBA', (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
    cov = Image.new('L', big.size, 0)
    base = Image.new('L', big.size, 0)
    base.paste(alpha, (pad, pad))
    hard = base.point(lambda v: 255 if v > 90 else 0)
    if shadow:
        r_ = max([c.p(sw_) for sw_, _ in (sticker or [])] + [0])
        sm = hard.filter(ImageFilter.MaxFilter(int(r_) * 2 + 1)) if r_ else hard
        sm = ImageChops.offset(sm, int(c.p(shadow[0])), int(c.p(shadow[1]))).filter(ImageFilter.GaussianBlur(c.p(shadow[3])))
        if len(shadow) > 4:
            sm = sm.point(lambda v: int(v * shadow[4]))
        sl = Image.new('RGBA', big.size, hexc(shadow[2]) + (0,))
        sl.putalpha(sm)
        big = Image.alpha_composite(big, sl)
    for wmm, colr in (sticker or []):
        r_ = max(1, int(c.p(wmm)))
        sm = hard.filter(ImageFilter.MaxFilter(r_ * 2 + 1)) if r_ < 40 else _grow(hard, r_)
        sm = sm.filter(ImageFilter.GaussianBlur(0.8))
        sl = Image.new('RGBA', big.size, hexc(colr) + (0,))
        sl.putalpha(sm)
        big = Image.alpha_composite(big, sl)
        cov = ImageChops.lighter(cov, sm)
    pl = Image.new('RGBA', big.size, (0, 0, 0, 0))
    pl.paste(lay, (pad, pad))
    pl.putalpha(base)
    big = Image.alpha_composite(big, pl)
    cov = ImageChops.lighter(cov, base)
    if rot:
        big = big.rotate(rot, resample=Image.BICUBIC, expand=True)
        cov = cov.rotate(rot, resample=Image.BICUBIC, expand=True)
        pos = (int(c.p(x + w / 2) - big.width / 2), int(c.p(y + h / 2) - big.height / 2))
    else:
        pos = (int(c.p(x)) - pad, int(c.p(y)) - pad)
    c.col.paste(big.convert('RGB'), pos, big.getchannel('A'))
    _mat_paste(c, cov, pos, ink)


def _grow(m, r):
    """dilate a hard mask by r px (a blur and a threshold: round, fast)"""
    b = m.filter(ImageFilter.GaussianBlur(r * 0.55))
    return b.point(lambda v: 255 if v > 18 else 0)


def plate(c, im: Image.Image, x, y, w, h=None, ink='#2a2018', tint=None, paper=None, lo=0.32, hi=0.82, fit='cover',
          focus=(0.5, 0.5), mask=None, feather=0.0, sticker=None, shadow=None, mat='ink'):
    """a line-art plate printed in one ink (optionally over a paper vignette and hand-tinted areas).
    tint: [(colour, [(u, v) polygon in 0..1 of the image], blur_frac), ...] flat watercolour washes under the line"""
    if h is None:
        h = w * im.height / im.width
    cov = lineart(im, lo, hi)
    W, H = cov.size
    rgb = Image.new('RGB', (W, H), hexc(paper) if paper else (255, 255, 255))
    if tint:
        for colr, pts, bl in tint:
            tm = Image.new('L', (W, H), 0)
            ImageDraw.Draw(tm).polygon([(u * W, v * H) for u, v in pts], fill=255)
            if bl:
                tm = tm.filter(ImageFilter.GaussianBlur(bl * W))
            # a wash is multiplied into the paper: transparent where the paper is, like watercolour
            rgb = Image.composite(ImageChops.multiply(rgb, Image.new('RGB', (W, H), hexc(colr))), rgb, tm)
    ink_l = Image.new('RGB', (W, H), hexc(ink))
    out = Image.composite(ink_l, rgb, cov)
    out = out.convert('RGBA')
    if paper is None:
        # no paper: the plate is transparent where there is no ink (and no tint)
        al = cov
        if tint:
            tmask = Image.new('L', (W, H), 0)
            for colr, pts, bl in tint:
                tm = Image.new('L', (W, H), 0)
                ImageDraw.Draw(tm).polygon([(u * W, v * H) for u, v in pts], fill=255)
                if bl:
                    tm = tm.filter(ImageFilter.GaussianBlur(bl * W))
                tmask = ImageChops.lighter(tmask, tm)
            al = ImageChops.lighter(al, tmask)
        out.putalpha(al)
    place(c, out, x, y, w, h, fit=fit, focus=focus, mask=mask, feather=feather, sticker=sticker, shadow=shadow, ink=mat)


def photo(c, im, x, y, w, h=None, levels=(0.0, 1.0), sat=1.0, warm=0.0, **kw):
    """a four-colour photo/painting: levels, saturation, a warm cast (printers' 1970s reds)"""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    alpha = im.getchannel('A') if im.mode == 'RGBA' else None
    lo, hi = levels
    a = np.clip((a - lo) / max(1e-3, hi - lo), 0, 1)
    if sat != 1.0:
        g = (a * [0.3, 0.59, 0.11]).sum(-1, keepdims=True)
        a = np.clip(g + (a - g) * sat, 0, 1)
    if warm:
        a = np.clip(a * [1 + warm * 0.08, 1 + warm * 0.02, 1 - warm * 0.1], 0, 1)
    out = Image.fromarray((a * 255).astype(np.uint8))
    if alpha is not None:
        out = out.convert('RGBA')
        out.putalpha(alpha)
    place(c, out, x, y, w, h, **kw)


# ------------------------------------------------------------------------------------------------ print furniture
def crimp(c, x, y, w, h, base='#c8c8cc', ink='foil', pitch=1.2, vertical=True, shade=0.18):
    """a heat-sealed crimp: fine ridges (height and shading) across a seal band"""
    with c.clip(('rect', x, y, w, h)):
        n = int((w if vertical else h) / pitch) + 1
        for i in range(n):
            if vertical:
                xx = x + i * pitch
                c.rect(xx, y, pitch * 0.5, h, fill=mix(base, '#000000', shade), ink=ink, emboss=-0.35)
                c.rect(xx + pitch * 0.5, y, pitch * 0.5, h, fill=mix(base, '#ffffff', shade * 0.8), ink=ink, emboss=0.35)
            else:
                yy = y + i * pitch
                c.rect(x, yy, w, pitch * 0.5, fill=mix(base, '#000000', shade), ink=ink, emboss=-0.35)
                c.rect(x, yy + pitch * 0.5, w, pitch * 0.5, fill=mix(base, '#ffffff', shade * 0.8), ink=ink, emboss=0.35)


def crimp_overlay(c, x, y, w, h, pitch=1.2, amt=0.16, vertical=True):
    """ridges over whatever is printed on a seal (keeps the print, adds the corrugation in colour and height)"""
    W, H = c.W, c.H
    X0, Y0, X1, Y1 = int(c.p(x)), int(c.p(y)), int(c.p(x + w)), int(c.p(y + h))
    a = np.asarray(c.col).astype(np.float32)
    hh = np.asarray(c.height).astype(np.float32)
    if vertical:
        xs = np.arange(X0, X1)
        ph = np.sin(2 * np.pi * (xs / c.p(pitch)))
        a[Y0:Y1, X0:X1] *= (1 + amt * ph)[None, :, None]
        hh[Y0:Y1, X0:X1] += (ph * 40)[None, :]
    else:
        ys = np.arange(Y0, Y1)
        ph = np.sin(2 * np.pi * (ys / c.p(pitch)))
        a[Y0:Y1, X0:X1] *= (1 + amt * ph)[:, None, None]
        hh[Y0:Y1, X0:X1] += (ph * 40)[:, None]
    c.col = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    c.height = Image.fromarray(np.clip(hh, 0, 255).astype(np.uint8))
    c.dc, c.dh = ImageDraw.Draw(c.col), ImageDraw.Draw(c.height)


def maple_leaf(c, cx, cy, s, fill, rot=0.0, ink='ink'):
    """the eleven-point maple leaf (the flag's), s = its height in mm"""
    P = [(0, -0.5), (0.06, -0.38), (0.15, -0.42), (0.12, -0.2), (0.27, -0.3), (0.24, -0.22), (0.38, -0.25), (0.32, -0.1),
         (0.42, -0.05), (0.2, 0.08), (0.24, 0.17), (0.04, 0.13), (0.035, 0.42), (-0.035, 0.42), (-0.04, 0.13), (-0.24, 0.17),
         (-0.2, 0.08), (-0.42, -0.05), (-0.32, -0.1), (-0.38, -0.25), (-0.24, -0.22), (-0.27, -0.3), (-0.12, -0.2),
         (-0.15, -0.42), (-0.06, -0.38)]
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    c.poly([(cx + (x * ca - y * sa) * s, cy + (x * sa + y * ca) * s) for x, y in P], fill=fill, ink=ink)


def recycle_bin(c, x, y, s, color):
    """the generic 'put litter in its place' pictogram (a figure and a bin), s = height mm"""
    k = s / 10
    c.ellipse(x + 3.0 * k, y + 1.2 * k, 1.0 * k, 1.0 * k, fill=color)
    c.poly([(x + 2.2 * k, y + 2.6 * k), (x + 3.8 * k, y + 2.6 * k), (x + 4.4 * k, y + 6.2 * k), (x + 3.6 * k, y + 6.2 * k),
            (x + 3.9 * k, y + 10 * k), (x + 3.0 * k, y + 10 * k), (x + 2.8 * k, y + 7 * k), (x + 2.2 * k, y + 10 * k),
            (x + 1.3 * k, y + 10 * k), (x + 1.9 * k, y + 6 * k)], fill=color)
    c.line([(x + 3.6 * k, y + 3.2 * k), (x + 5.6 * k, y + 4.6 * k)], color, 0.6 * k)
    c.ellipse(x + 6.3 * k, y + 5.2 * k, 0.35 * k, 0.35 * k, fill=color)
    c.poly([(x + 6.0 * k, y + 6.4 * k), (x + 9.0 * k, y + 6.4 * k), (x + 8.6 * k, y + 10 * k), (x + 6.4 * k, y + 10 * k)], fill=color)
    c.rect(x + 5.8 * k, y + 5.9 * k, 3.4 * k, 0.4 * k, fill=color)


def mobius(c, cx, cy, r, color):
    """three chasing arrows (the generic recycling loop, not a mark)"""
    for i in range(3):
        a0 = math.radians(-90 + i * 120)
        pts = []
        for k in range(12):
            a = a0 + math.radians(18 + k * 6.5)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        c.line(pts, color, r * 0.24)
        a = a0 + math.radians(18 + 11 * 6.5 + 8)
        tip = (cx + math.cos(a) * r, cy + math.sin(a) * r)
        tx, ty = -math.sin(a), math.cos(a)
        nx, ny = math.cos(a), math.sin(a)
        b = (tip[0] - tx * r * 0.32, tip[1] - ty * r * 0.32)
        c.poly([(tip[0] + tx * r * 0.08, tip[1] + ty * r * 0.08), (b[0] + nx * r * 0.28, b[1] + ny * r * 0.28), (b[0] - nx * r * 0.28, b[1] - ny * r * 0.28)], fill=color)


def dashed(c, pts, color, w, dash=2.0, gap=1.5):
    """a dashed polyline (cut / tear lines)"""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        k = 0.0
        while k < L:
            e = min(L, k + dash)
            c.line([(x0 + (x1 - x0) * k / L, y0 + (y1 - y0) * k / L), (x0 + (x1 - x0) * e / L, y0 + (y1 - y0) * e / L)], color, w)
            k += dash + gap


def film_gloss(c, amt=1.0):
    """the sheen of printed film: a soft diagonal highlight band in roughness only (the shader does the rest)"""
    rs = np.random.RandomState(c.seed)
    r = np.asarray(c.rough).astype(np.float32)
    H, W = r.shape
    n = pk._noise(W, H, max(2, int(c.s * 6)), rs)
    r = r * (1 + (n - 0.5) * 0.25 * amt)
    c.rough = Image.fromarray(np.clip(r, 0, 255).astype(np.uint8))
    c.dr = ImageDraw.Draw(c.rough)


def jet(c, x, y, s, h, color='#1d1d2a', rows=9, anchor='lt', seed=0):
    """a continuous ink-jet code: Share Tech Mono sampled on a `rows`-high grid of round ink dots, each a little
    off its cell, a few lighter (r12: real dot-matrix print, never a pixel font)"""
    import random
    r = random.Random(seed + len(s))
    f = tfont('mono', 96)
    w = int(f.getlength(s)) + 8
    g = Image.new('L', (w, 130), 0)
    ImageDraw.Draw(g).text((4, 4), s, font=f, fill=255)
    bb = g.getbbox() or (0, 0, w, 130)
    g = g.crop((bb[0], bb[1], bb[2], bb[3]))
    cols = max(1, int(round(g.width / g.height * rows * 0.92)))
    a = np.asarray(g.resize((cols, rows), Image.BOX)) > 70
    dot = h / rows
    W = cols * dot
    x0 = x - (W if anchor[0] == 'r' else (W / 2 if anchor[0] == 'm' else 0))
    y0 = y - (h if anchor[1] == 'b' else (h / 2 if anchor[1] == 'm' else 0))
    for j in range(rows):
        for i in range(cols):
            if a[j, i]:
                jx, jy = (r.random() - 0.5) * dot * 0.25, (r.random() - 0.5) * dot * 0.2
                rr = dot * r.uniform(0.36, 0.46)
                c.ellipse(x0 + (i + 0.5) * dot + jx, y0 + (j + 0.5) * dot + jy, rr, rr,
                          fill=color if r.random() > 0.12 else mix(color, '#ffffff', 0.35))
    return W


def scissors(c, x, y, s, color, hole=None, rot=0.0):
    """a little scissors pictogram (the 'cut here' sign), s mm long, pointing +x"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    P = lambda u, v: (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)
    for sg in (1, -1):
        c.poly([P(0.38, sg * 0.04), P(1.0, -sg * 0.10), P(0.98, -sg * 0.05), P(0.42, sg * 0.10)], fill=color)
        cx_, cy_ = P(0.16, sg * 0.2)
        c.ellipse(cx_, cy_, s * 0.15, s * 0.15, fill=color)
        if hole:
            c.ellipse(cx_, cy_, s * 0.085, s * 0.085, fill=hole)
        c.poly([P(0.25, sg * 0.14), P(0.42, sg * 0.04), P(0.45, sg * 0.1), P(0.3, sg * 0.22)], fill=color)


def paper_cut(im, gain=4.0, off=0.12, blur=0.6):
    """lift a drawing off its tinted paper: alpha from each pixel's distance to the paper colour (the border's median)"""
    a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
    H, W = a.shape[:2]
    b = max(2, min(H, W) // 30)
    border = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    paper = np.median(border, 0)
    d = np.sqrt(((a - paper) ** 2).sum(-1))
    al = np.clip((d - off) * gain, 0, 1)
    m = Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
    out = im.convert('RGBA')
    out.putalpha(m)
    return out
