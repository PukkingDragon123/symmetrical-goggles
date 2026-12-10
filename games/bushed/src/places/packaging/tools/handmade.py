# r12-snacks (UPDATE 1): the handmade general-store print kit for the snack aisle. Kraft and oatmeal stock, two or
# three muted inks, woodcut and engraved plates in one ink, screen-printed pictures in flat inks with a little
# misregistration, rubber stamps with patchy ink, paper labels glued on (ragged edges, a lift shadow), and every word
# in high-resolution pixel type (pxtype.py: whole texels, never blurred). Nothing glows, bursts or shines.
#
#   from handmade import PAL, label, stamp, rule, frame, upc, nutri, screenprint, woodcut, price, perforation
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import pk
from pk import hexc, _noise
import pxtype as PX
from snackkit import place, plate, src_img, sub_img

# the muted palette: paper, inks (no pure hues anywhere)
PAL = {
    'kraft': '#a8865e', 'kraft_d': '#8e6e4b', 'kraft_l': '#bb9b72', 'oat': '#e6dbc2', 'oat_d': '#d4c4a2', 'cream': '#eee5d0',
    'moss': '#5d6944', 'moss_d': '#434d30', 'red': '#994a3a', 'rust': '#a0573b', 'ochre': '#b38a42', 'ink': '#2b2622',
    'pine': '#33473a', 'slate': '#4e6173', 'slate_l': '#8796a0', 'mauve': '#76596a', 'alu': '#b9b8b2', 'alu_d': '#9c9b95',
    'white': '#f2ede1',
}


def unit(c) -> int:
    """canvas px per 2048-atlas texel (4: SS 2 x the 2:1 master reduction)"""
    return int(round(c.s * PX.tex_mm(c)))


def snap(c, v):
    return PX.snap(c, v)


# ------------------------------------------------------------------------------------------------ rules and frames
def rule(c, x, y, w, color, t=1, ink='ink'):
    """a horizontal rule t texels thick on the texel grid"""
    g = PX.tex_mm(c)
    c.rect(snap(c, x), snap(c, y), snap(c, w), t * g, fill=color, ink=ink)


def vrule(c, x, y, h, color, t=1, ink='ink'):
    g = PX.tex_mm(c)
    c.rect(snap(c, x), snap(c, y), t * g, snap(c, h), fill=color, ink=ink)


def frame(c, x, y, w, h, color, t=1, double=0, ink='ink'):
    """a ruled box on the texel grid; double: a second rule that many texels inside"""
    g = PX.tex_mm(c)
    x, y, w, h = snap(c, x), snap(c, y), snap(c, w), snap(c, h)
    for i in ([0, double + t] if double else [0]):
        o = i * g
        rule(c, x + o, y + o, w - 2 * o, color, t, ink)
        rule(c, x + o, y + h - o - t * g, w - 2 * o, color, t, ink)
        vrule(c, x + o, y + o, h - 2 * o, color, t, ink)
        vrule(c, x + w - o - t * g, y + o, h - 2 * o, color, t, ink)


def perforation(c, x0, x1, y, color, dash=4, gap=3, t=1):
    """a dashed tear line on the texel grid (dash / gap in texels)"""
    g = PX.tex_mm(c)
    x = snap(c, x0)
    while x < x1:
        c.rect(x, snap(c, y), min(dash * g, x1 - x), t * g, fill=color)
        x += (dash + gap) * g


# ------------------------------------------------------------------------------------------------ paper labels
def label(c, x, y, w, h, paper=None, seed=1, rag=0.5, lift=0.35, aged=0.25, emboss=0.12):
    """a paper label glued on: a sheet with slightly ragged edges, darker at the rim, a faint lift shadow, matte.
    Returns (x, y, w, h) in mm (the sheet's box)."""
    paper = paper or PAL['oat']
    rs = np.random.RandomState(seed)
    W, H = int(c.p(w)), int(c.p(h))
    pad = int(c.p(2.0))
    m = Image.new('L', (W + 2 * pad, H + 2 * pad), 0)
    ImageDraw.Draw(m).rectangle([pad, pad, pad + W - 1, pad + H - 1], fill=255)
    if rag:
        m = m.filter(ImageFilter.GaussianBlur(c.p(rag)))
        n = _noise(m.width, m.height, max(2, int(c.p(0.7))), rs)
        a = np.asarray(m).astype(np.float32) / 255 + (n - 0.5) * 0.55
        m = Image.fromarray(((a > 0.5) * 255).astype(np.uint8))
    pos = (int(c.p(x)) - pad, int(c.p(y)) - pad)
    if lift:
        sh = ImageChops.offset(m, int(c.p(lift * 0.6)), int(c.p(lift))).filter(ImageFilter.GaussianBlur(c.p(lift)))
        c.col.paste(hexc('#000000'), pos, sh.point(lambda v: int(v * 0.16)))
    c.col.paste(hexc(paper), pos, m)
    if aged:
        rim = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(max(3, int(c.p(0.9)) | 1))))
        rim = rim.filter(ImageFilter.GaussianBlur(c.p(0.5)))
        c.col.paste(hexc(PAL['kraft_d']), pos, rim.point(lambda v: int(v * aged)))
    r, mt = c._inkmat('matte')
    c.rough.paste(int(r * 255), pos, m)
    c.metal.paste(0, pos, m)
    if emboss:
        c.height.paste(int(128 + emboss * 120), pos, m)
    return (x, y, w, h)


# ------------------------------------------------------------------------------------------------ rubber stamps
def _speckle(c, size, seed, amt):
    """an ink-coverage field for a rubber stamp: mostly full, thin and gappy in patches"""
    rs = np.random.RandomState(seed)
    W, H = size
    n1 = _noise(W, H, max(2, int(c.p(2.5))), rs)
    n2 = _noise(W, H, max(2, int(c.p(0.35))), rs)
    cov = np.clip(1.15 - amt * (0.9 * np.clip(n1 - 0.35, 0, 1) + 0.7 * np.clip(n2 - 0.55, 0, 1) * 2.2), 0, 1)
    return cov


def stamp(c, x, y, lines, color=None, pad=2, border=1, double=2, shape='rect', seed=3, amt=0.8, anchor='lt', min_w=0):
    """a rubber stamp: lines [(text, face, q), ...] centred, a ruled border (double: a second rule that many texels
    inside), patchy ink. x, y in mm at the anchor (l/m/r + t/m/b of the stamp's box). Returns the box in mm."""
    color = color or PAL['red']
    u = unit(c)
    g = PX.tex_mm(c)
    ims = [PX.mask_px(t, f, q, u) for t, f, q in lines]
    gap = 3 * u
    content_w = max(im.width for im, _, _ in ims)
    caps = [cap for _, _, cap in ims]
    # the ink above the cap line (accents, ascenders) and below the baseline (descenders), so nothing runs into a rule
    ext = []
    for im, base, cap in ims:
        rows = np.nonzero(np.asarray(im).max(1))[0]
        t0, t1 = (rows[0], rows[-1] + 1) if len(rows) else (base - cap, base)
        ext.append((max(0, (base - cap) - t0), max(0, t1 - base)))
    gaps = [max(gap, ext[i][1] + ext[i + 1][0] + 2 * u) for i in range(len(ims) - 1)]
    content_h = ext[0][0] + sum(caps) + sum(gaps) + ext[-1][1]
    inset = (pad + border + (double + border if double else 0)) * u
    W = max(content_w + 2 * inset, int(min_w / g) * u)
    H = content_h + 2 * inset
    if shape == 'round':
        W = H = max(W, H)
    W, H = (W // u) * u + (u if W % u else 0), (H // u) * u + (u if H % u else 0)
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    b = border * u
    if shape == 'round':
        for o in ([0, (double + border) * u] if double else [0]):
            d.ellipse([o, o, W - 1 - o, H - 1 - o], outline=255, width=b)
    else:
        for o in ([0, (double + border) * u] if double else [0]):
            d.rectangle([o, o, W - 1 - o, H - 1 - o], outline=255, width=b)
    yy = (H - content_h) // 2 + ext[0][0]
    yy -= yy % u
    for i, (im, base, cap) in enumerate(ims):
        top = base - cap  # the cap line in the mask image
        xx = (W - im.width) // 2
        xx -= xx % u
        m.paste(255, (xx, yy - top), im)
        yy += cap + (gaps[i] if i < len(gaps) else 0)
    cov = _speckle(c, (W, H), seed, amt)
    a = (np.asarray(m).astype(np.float32) / 255 * cov * 255).astype(np.uint8)
    am = Image.fromarray(a)
    ax = {'l': 0, 'm': W / 2, 'r': W}[anchor[0]]
    ay = {'t': 0, 'm': H / 2, 'b': H}[anchor[1]]
    px0 = int(round((c.p(x) - ax) / u)) * u
    py0 = int(round((c.p(y) - ay) / u)) * u
    c.col.paste(hexc(color), (px0, py0), am)
    r, mt = c._inkmat('ink')
    c.rough.paste(int(r * 255), (px0, py0), am)
    return (px0 / c.s, py0 / c.s, (px0 + W) / c.s, (py0 + H) / c.s)


# ------------------------------------------------------------------------------------------------ pictures
def woodcut(c, key, x, y, w, h, ink=None, box=None, lo=0.3, hi=0.82, paper=None, focus=(0.5, 0.5), mask=None, tint=None):
    """a public-domain plate printed in one ink (the line only: the stock shows through)"""
    im = sub_img(key, box) if box else src_img(key)
    plate(c, im, x, y, w, h, ink=ink or PAL['ink'], paper=paper, lo=lo, hi=hi, focus=focus, mask=mask, tint=tint)


def screenprint(c, key, x, y, w, h, inks, box=None, focus=(0.5, 0.5), misreg=1, seed=5, smooth=1.2):
    """a picture pulled as a screen print: flat inks over the stock, a texel or so out of register. key: a sources.json
    key or a PIL image. inks: [(colour,
    sel), ...] in printing order; sel is a lum threshold (covers what is darker) or fn(r, g, b, lum) -> bool array
    (the separation by colour: sea, grass, sky...), all on the autocontrasted picture (0..1)"""
    from PIL import ImageOps
    if isinstance(key, Image.Image):  # a picture already in hand (the blind boxes' CC0 photos live beside their tool)
        im = key.crop((int(box[0] * key.width), int(box[1] * key.height), int(box[2] * key.width), int(box[3] * key.height))) if box else key
    else:
        im = sub_img(key, box) if box else src_img(key)
    W, H = int(c.p(w)), int(c.p(h))
    s = max(W / im.width, H / im.height)
    nw, nh = max(W, int(im.width * s)), max(H, int(im.height * s))
    rgb = im.convert('RGB').resize((nw, nh), Image.LANCZOS)
    ox, oy = int((nw - W) * focus[0]), int((nh - H) * focus[1])
    rgb = ImageOps.autocontrast(rgb.crop((ox, oy, ox + W, oy + H)), cutoff=1)
    if smooth:
        rgb = rgb.filter(ImageFilter.GaussianBlur(c.p(smooth * 0.25)))
    a = np.asarray(rgb).astype(np.float32) / 255
    r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
    lum = a.mean(-1)
    u = unit(c)
    rs = np.random.RandomState(seed)
    for i, (col, sel) in enumerate(inks):
        sm = (lum < sel) if not callable(sel) else sel(r_, g_, b_, lum)
        mk = Image.fromarray((sm * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
        dx, dy = (rs.randint(-misreg, misreg + 1) * u // 2, rs.randint(-misreg, misreg + 1) * u // 2) if (misreg and i) else (0, 0)
        cov = _speckle(c, (W, H), seed + i * 7, 0.25)
        mk = Image.fromarray((np.asarray(mk).astype(np.float32) * cov).astype(np.uint8))
        c.col.paste(hexc(col), (int(c.p(x)) + dx, int(c.p(y)) + dy), mk)


def botanical(c, key, x, y, w, h, box=None, sat=0.45, fade=0.25, focus=(0.5, 0.5)):
    """a hand-coloured plate, muted (a tipped-in print): its paper keyed out"""
    from snackkit import paper_cut
    im = sub_img(key, box) if box else src_img(key)
    im = paper_cut(im.convert('RGB'))
    a = np.asarray(im).astype(np.float32) / 255
    rgb = a[..., :3]
    lum = rgb.mean(-1, keepdims=True)
    rgb = lum + (rgb - lum) * sat
    rgb = rgb + (np.array([0.86, 0.82, 0.70]) - rgb) * fade
    out = np.concatenate([np.clip(rgb, 0, 1), a[..., 3:4]], -1)
    place(c, Image.fromarray((out * 255).astype(np.uint8), 'RGBA'), x, y, w, h, fit='contain', focus=focus, ink='matte')


# ------------------------------------------------------------------------------------------------ the small print
def upc(c, x, y, digits, h=9.0, color=None, bg=None, mod=1, anchor='lt'):
    """a UPC-A on the texel grid: modules mod texels wide, digits in pixel type below. Returns the box (mm)"""
    color = color or PAL['ink']
    g = PX.tex_mm(c)
    d = [int(v) for v in digits[:11]]
    d.append((10 - (sum(d[0::2]) * 3 + sum(d[1::2])) % 10) % 10)
    L = ['0001101', '0011001', '0010011', '0111101', '0100011', '0110001', '0101111', '0111011', '0110111', '0001011']
    R = [''.join('1' if b == '0' else '0' for b in cc) for cc in L]
    bits = '101' + ''.join(L[v] for v in d[:6]) + '01010' + ''.join(R[v] for v in d[6:]) + '101'
    quiet = 9 * mod
    wt = len(bits) * mod + 2 * quiet
    w = wt * g
    ax = {'l': 0, 'm': w / 2, 'r': w}[anchor[0]]
    x0 = snap(c, x - ax)
    y0 = snap(c, y)
    if bg:
        c.rect(x0, y0, w, h, fill=bg)
    bh = snap(c, h - 4.2 * g * 2)
    for i, b in enumerate(bits):
        if b == '1':
            long = i < 3 or 45 <= i < 50 or i >= 92
            c.rect(x0 + (quiet + i * mod) * g, y0 + 2 * g, mod * g, bh + (4 * g if long else 0), fill=color)
    s = ''.join(map(str, d))
    ty = y0 + 2 * g + bh + 1 * g
    PX.put(c, x0 + 2 * g, ty, s[0], 'micro', 1, color, 'lt')
    PX.put(c, x0 + (quiet + 3 * mod + 21 * mod) * g, ty, s[1:6], 'micro', 1, color, 'mt')
    PX.put(c, x0 + (quiet + 50 * mod + 21 * mod) * g, ty, s[6:11], 'micro', 1, color, 'mt')
    PX.put(c, x0 + w - 2 * g, ty, s[11], 'micro', 1, color, 'rt')
    return (x0, y0, x0 + w, y0 + h)


FOOT = "5% ou moins c'est peu, 15% ou plus c'est beaucoup"


def nutri(c, x, y, w, serving, cal, rows, color=None, bg=None, face='micro', dry=False):
    """a quiet bilingual Nutrition Facts / Valeur nutritive block in pixel type; rows: (label, amount, dv) with a
    leading ' ' for sub-rows. Returns the height (mm)."""
    color = color or PAL['ink']
    g = PX.tex_mm(c)
    cap = PX.FACES[face][2]
    pitch = (cap + 4) * g
    pad = 3 * g
    n = len(rows)
    nf = len(PX.wrap(FOOT, face, 1, w - 2 * pad, c))
    h = pad * 2 + 34 * g + pitch * (n + 1 + nf) + cap * g
    x, y, w = snap(c, x), snap(c, y), snap(c, w)
    h = snap(c, h)
    if dry:
        return h
    if bg:
        c.rect(x, y, w, h, fill=bg)
    frame(c, x, y, w, h, color)
    yy = y + pad
    PX.put(c, x + pad, yy, 'Nutrition Facts', 'je10', 1, color, 'lt', maxw=w)
    yy += 12 * g
    PX.put(c, x + pad, yy, 'Valeur nutritive', 'je10', 1, color, 'lt', maxw=w)
    yy += 12 * g + 2 * g
    PX.put(c, x + pad, yy, serving, face, 1, color, 'lt')
    yy += pitch
    rule(c, x + pad, yy - 2 * g, w - 2 * pad, color, 2)
    PX.put(c, x + pad, yy + 1 * g, 'Calories ' + str(cal), face, 1, color, 'lt')
    PX.put(c, x + w - pad, yy + 1 * g, '% VQ / DV', face, 1, color, 'rt')
    yy += pitch + 1 * g
    rule(c, x + pad, yy - 2 * g, w - 2 * pad, color, 1)
    for lab, amt, dv in rows:
        ind = 4 * g if lab.startswith(' ') else 0
        PX.put(c, x + pad + ind, yy, lab.strip() + ' ' + amt, face, 1, color, 'lt')
        if dv:
            PX.put(c, x + w - pad, yy, dv, face, 1, color, 'rt')
        yy += pitch
    rule(c, x + pad, yy - 2 * g, w - 2 * pad, color, 1)
    PX.para(c, x + pad, yy, w - 2 * pad, FOOT, face, 1, color, lh=cap + 4)
    return h


def price(c, x, y, amount, anchor='lt'):
    """Pruneau's price-gun sticker in pixel type, square to the grid (stuck on straight, like a careful clerk)"""
    g = PX.tex_mm(c)
    u = unit(c)
    m1, b1, c1 = PX.mask_px('PRUNEAU', 'micro', 1, u)
    m2, b2, c2 = PX.mask_px(amount, 'je15', 1, u)
    W = max(m1.width, m2.width) + 10 * u
    H = c1 + c2 + 12 * u
    wm, hm = W / c.s, H / c.s
    ax = {'l': 0, 'm': wm / 2, 'r': wm}[anchor[0]]
    ay = {'t': 0, 'm': hm / 2, 'b': hm}[anchor[1]]
    x0, y0 = snap(c, x - ax), snap(c, y - ay)
    c.rect(x0 + g, y0 + g, wm, hm, fill='#000000', ink=None)  # the sticker's edge shadow
    c.rect(x0, y0, wm, hm, fill=PAL['white'], ink='matte')
    frame(c, x0 + g, y0 + g, wm - 2 * g, hm - 2 * g, PAL['red'])
    PX.put(c, x0 + wm / 2, y0 + 4 * g, 'PRUNEAU', 'micro', 1, PAL['red'], 'mt')
    PX.put(c, x0 + wm / 2, y0 + 4 * g + c1 / u * g + 3 * g, amount, 'je15', 1, PAL['ink'], 'mt')
    return (x0, y0, x0 + wm, y0 + hm)


def twine(c, x0, y0, x1, y1, color='#c8b48a', shade='#8f7a52', width=1.4):
    """a hand-tied cotton string: a twisted cord drawn as alternating short strands"""
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(2, int(L / (width * 0.9)))
    dx, dy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -dy, dx
    c.line([(x0, y0), (x1, y1)], shade, width * 1.1)
    for i in range(n):
        t = (i + 0.5) / n
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        a = (cx - dx * width * 0.35 + nx * width * 0.4, cy - dy * width * 0.35 + ny * width * 0.4)
        b = (cx + dx * width * 0.35 - nx * width * 0.4, cy + dy * width * 0.35 - ny * width * 0.4)
        c.line([a, b], color, width * 0.45)
