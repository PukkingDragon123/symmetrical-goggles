# r12-fonts: the collage kit for BUSHED's community flyers (owner, round 12: "a lot more real posters, not just text,
# never just text, make it absolutely maximalist").
"""collage.py: what a small-town print shop and a glue stick do to real public-domain photographs. Every picture is
a real PD / CC0 image (bake_posters.py posters_sources.json); every word is one of the game's real OFL faces
(printkit FONTS -> realtype.py). Nothing here invents imagery: it screens, crops, tapes, stamps and overprints.

All coordinates are output pixels of a printkit Panel (drawn SS times larger and reduced at the end).

  halftone(im, cell, angle, ink)            an RGB picture as an AM dot screen (RGBA layer: the ink dots)
  duotone(im, dark, light)                  a two-ink print of a photo
  snapshot(P, src, x, y, w, h, ...)         a photo print (white border, drop shadow, tilt), optionally screened
  cutout(P, src, x, y, w, h, ...)           a scissor-cut picture with no border (a clipped ad)
  tape(P, cx, cy, w, h, rot)                a strip of yellowed masking tape (translucent, torn ends)
  stamp(P, cx, cy, r, colour, ring, mid)    a rubber stamp in ink, ring lettering round it, distressed
  ticket(P, x, y, w, h, colour, ...)        an admission ticket: notched ends, a perforated stub, a serial number
  starburst(P, cx, cy, r, colour, lines)    a price burst
  banner(P, x, y, w, h, colour, text)       a notched ribbon
  overprint(P, s, face, size, x, y, colour) big type laid over the pictures (multiply, slight misregistration)
  bingo_card(P, x, y, w, ink)               a bingo card
  marks(P)                                  printer's registration marks in the margin
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance, ImageChops
from printkit import SS, rgb, cover, printed, font


def _rng(seed):
    return np.random.default_rng(abs(int(seed * 1000)) % (2 ** 31))


def comp(P, layer, x, y, mode='normal'):
    """composite an RGBA layer (at SS scale) onto the panel with its top-left at output px (x, y)"""
    X, Y = int(round(x * SS)), int(round(y * SS))
    if mode == 'multiply':
        box = (max(0, X), max(0, Y), min(P.im.width, X + layer.width), min(P.im.height, Y + layer.height))
        if box[2] <= box[0] or box[3] <= box[1]: return
        lay = layer.crop((box[0] - X, box[1] - Y, box[2] - X, box[3] - Y))
        base = P.im.crop(box)
        mul = ImageChops.multiply(base, lay.convert('RGB'))
        P.im.paste(Image.composite(mul, base, lay.split()[3]), box[:2])
    else:
        P.im.paste(layer.convert('RGB'), (X, Y), layer.split()[3])


def halftone(im, cell, angle=45.0, ink=(22, 20, 18), gamma=1.0, lift=0.0):
    """an AM dot screen of a picture: RGBA, the ink colour where the dots are (cell: the screen pitch in im px)"""
    g = np.asarray(ImageOps.grayscale(im), np.float32) / 255
    dark = np.clip((1 - g) * (1 - lift), 0, 1) ** gamma
    H, W = dark.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = math.radians(angle)
    u = xx * math.cos(a) + yy * math.sin(a); v = -xx * math.sin(a) + yy * math.cos(a)
    scr = 0.5 + 0.25 * (np.cos(2 * math.pi * u / cell) + np.cos(2 * math.pi * v / cell))
    cov = np.clip((dark - (1 - scr)) * cell * 0.9 + 0.5, 0, 1)
    out = Image.new('RGBA', (W, H), tuple(ink) + (0,))
    out.putalpha(Image.fromarray((cov * 255).astype(np.uint8)))
    return out


def duotone(im, dark, light):
    g = np.asarray(ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1), np.float32)[..., None] / 255
    d, l = np.array(rgb(dark), np.float32), np.array(rgb(light), np.float32)
    return Image.fromarray(np.clip(d * (1 - g) + l * g, 0, 255).astype(np.uint8))


def _shadowed(card, rot, blur, off, alpha=0.45):
    """rotate an RGBA card and give it a soft drop shadow (both at SS scale)"""
    pad = int(blur * 3 + abs(off) + 4)
    big = Image.new('RGBA', (card.width + 2 * pad, card.height + 2 * pad), (0, 0, 0, 0))
    big.paste(card, (pad, pad), card)
    if rot: big = big.rotate(rot, resample=Image.BICUBIC, expand=True)
    sh = Image.new('RGBA', big.size, (20, 14, 8, 0))
    sa = big.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha))
    sh.putalpha(sa)
    out = Image.new('RGBA', (big.width + int(off), big.height + int(off)), (0, 0, 0, 0))
    out.alpha_composite(sh, (int(off), int(off)))
    out.alpha_composite(big, (0, 0))
    return out


def picture(src, w, h, f=(0.5, 0.5, 1.0), style='photo', ink=(22, 20, 18), paper=(244, 238, 224), cell=None, sat=0.95, con=1.05):
    """a picture at w x h output px, as a photo ('photo'), a black-and-white print ('bw'), a screened print
    ('halftone', ink on paper), or a two-ink print ('duo', ink + paper)"""
    W, H = int(round(w * SS)), int(round(h * SS))
    pic = cover(src, W, H, f)
    if style == 'photo': return printed(pic, sat=sat, con=con).convert('RGBA')
    if style == 'bw':
        g = ImageEnhance.Contrast(ImageOps.autocontrast(ImageOps.grayscale(pic), cutoff=1)).enhance(con)
        return Image.merge('RGB', (g, g, g)).convert('RGBA')
    if style == 'duo': return duotone(pic, ink, paper).convert('RGBA')
    if style == 'halftone':
        base = Image.new('RGBA', (W, H), tuple(paper) + (255,))
        pic = ImageEnhance.Contrast(ImageOps.autocontrast(pic, cutoff=1)).enhance(con)
        base.alpha_composite(halftone(pic, cell or max(5.0, SS * 2.6), 45, ink))
        return base
    raise ValueError(style)


def snapshot(P, src, x, y, w, h, f=(0.5, 0.5, 1.0), style='photo', rot=0.0, border=0.055, ink=(22, 20, 18), paper=(244, 238, 224),
             cell=None, caption=None, cap_face='caveat', tapes=(), mode='normal'):
    """a photo print: the picture with a white border (or none), tilted, a soft shadow under it, tape on its corners"""
    b = int(round(min(w, h) * border * SS)) if border else 0
    capb = int(round(h * 0.16 * SS)) if caption else 0
    pic = picture(src, w - 2 * b / SS, h - 2 * b / SS - capb / SS, f, style, ink, paper, cell)
    card = Image.new('RGBA', (int(round(w * SS)), int(round(h * SS))), (250, 248, 240, 255) if b else (0, 0, 0, 0))
    card.paste(pic, (b, b), pic)
    if caption:
        d = ImageDraw.Draw(card)
        fo = font(cap_face, capb * 0.62)
        d.text((card.width / 2, card.height - b - capb * 0.5), caption, font=fo, fill=(40, 46, 90), anchor='mm')
    lay = _shadowed(card, rot, blur=SS * max(1.0, min(w, h) * 0.012), off=SS * max(1.0, min(w, h) * 0.012))
    cx, cy = x + w / 2, y + h / 2
    comp(P, lay, cx - lay.width / SS / 2, cy - lay.height / SS / 2, mode)
    for (tx, ty, tw, tr) in tapes:  # tape: fractions of the card, its width in output px, its tilt
        a = math.radians(-rot)
        dx, dy = (tx - 0.5) * w, (ty - 0.5) * h
        tape(P, cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a), tw, tw * 0.32, rot + tr)


def cutout(P, src, x, y, w, h, f=(0.5, 0.5, 1.0), style='photo', rot=0.0, ink=(22, 20, 18), paper=(244, 238, 224), cell=None, shadow=True, mode='normal'):
    pic = picture(src, w, h, f, style, ink, paper, cell)
    r = _rng(w * 7 + h)
    m = Image.new('L', pic.size, 0); d = ImageDraw.Draw(m)
    j = lambda: float(r.uniform(-0.008, 0.008)) * pic.width
    d.polygon([(j(), j()), (pic.width + j(), j()), (pic.width + j(), pic.height + j()), (j(), pic.height + j())], fill=255)
    pic.putalpha(ImageChops.multiply(pic.split()[3], m))
    lay = _shadowed(pic, rot, blur=SS * 1.2, off=SS * 1.2, alpha=0.35 if shadow else 0.0)
    comp(P, lay, x + w / 2 - lay.width / SS / 2, y + h / 2 - lay.height / SS / 2, mode)


def tape(P, cx, cy, w, h, rot=0.0, colour=(232, 220, 178), alpha=0.62, seed=None):
    W, H = max(4, int(w * SS)), max(4, int(h * SS))
    r = _rng(seed if seed is not None else cx * 3.1 + cy)
    n = 7
    top = [(i * W / n, float(r.uniform(0, H * 0.12))) for i in range(n + 1)]
    pts = [(float(r.uniform(-W * 0.03, W * 0.02)), 0)] + top[1:-1] + [(W + float(r.uniform(-W * 0.02, W * 0.03)), 0)]
    # torn ends: zig-zags down both short sides
    right = [(W - float(r.uniform(0, W * 0.04)), H * k / 6) for k in range(1, 6)]
    left = [(float(r.uniform(0, W * 0.04)), H * k / 6) for k in range(5, 0, -1)]
    bot = [(W, H), (0, H)]
    poly = pts + right + bot + left
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(poly, fill=int(255 * alpha))
    tex = (r.random((H // 3 + 1, W // 3 + 1)) * 26).astype(np.uint8)
    tex = Image.fromarray(tex).resize((W, H), Image.BILINEAR)
    col = Image.new('RGB', (W, H), colour)
    col = ImageChops.subtract(col, Image.merge('RGB', (tex, tex, tex)))
    lay = col.convert('RGBA'); lay.putalpha(m)
    lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True)
    comp(P, lay, cx - lay.width / SS / 2, cy - lay.height / SS / 2, 'multiply')


def text_layer(s, face, size, fill, track=0.0, stroke=None):
    """a line of type as an RGBA layer at SS scale (stroke = (px, colour) behind)"""
    f = font(face, size * SS)
    sw = int(round(stroke[0] * SS)) if stroke else 0
    tr = track * SS
    w = int(f.getlength(s) + tr * max(0, len(s) - 1) + 2 * sw + 8)
    asc, desc = f.getmetrics()
    lay = Image.new('RGBA', (max(1, w), asc + desc + 2 * sw + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = sw + 4
    for i, ch in enumerate(s if tr else [s]):
        if stroke: d.text((x, sw + 4), ch, font=f, fill=rgb(stroke[1]) + (255,), stroke_width=sw, stroke_fill=rgb(stroke[1]) + (255,))
        d.text((x, sw + 4), ch, font=f, fill=rgb(fill) + (255,))
        if tr: x += f.getlength(ch) + tr
    bb = lay.getbbox()
    return lay.crop(bb) if bb else lay


def overprint(P, s, face, size, cx, cy, colour, rot=0.0, mode='multiply', misreg=None, stroke=None, track=0.0, maxw=None):
    """big type laid over everything; misreg=(dx, dy, colour): a second ink printed a hair off register under it"""
    lay = text_layer(s, face, size, colour, track, stroke)
    if maxw and lay.width > maxw * SS:
        k = maxw * SS / lay.width
        lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.LANCZOS)
    if rot: lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True)
    if misreg:
        dx, dy, c2 = misreg
        l2 = Image.new('RGBA', lay.size, rgb(c2) + (0,)); l2.putalpha(lay.split()[3])
        comp(P, l2, cx - lay.width / SS / 2 + dx, cy - lay.height / SS / 2 + dy, mode)
    comp(P, lay, cx - lay.width / SS / 2, cy - lay.height / SS / 2, mode)
    return lay.width / SS, lay.height / SS


def stamp(P, cx, cy, r, colour, ring, mid, sub='', rot=-12.0, alpha=0.82, seed=1):
    """a round rubber stamp: two rings, the ring words round the top, a bar across with the middle words"""
    R = int(r * SS); S = 2 * R + 8
    lay = Image.new('L', (S, S), 0); d = ImageDraw.Draw(lay)
    c = S / 2
    d.ellipse((c - R, c - R, c + R, c + R), outline=255, width=max(2, int(R * 0.07)))
    d.ellipse((c - R * 0.78, c - R * 0.78, c + R * 0.78, c + R * 0.78), outline=255, width=max(1, int(R * 0.03)))
    f = font('oswald', R * 0.2)
    n = len(ring); span = min(300.0, n * 13.0)
    for i, ch in enumerate(ring):
        a = math.radians(-90 - span / 2 + span * (i + 0.5) / n)
        g = Image.new('L', (int(R * 0.4), int(R * 0.4)), 0)
        ImageDraw.Draw(g).text((g.width / 2, g.height / 2), ch, font=f, fill=255, anchor='mm')
        g = g.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        px, py = c + math.cos(a) * R * 0.885, c + math.sin(a) * R * 0.885
        lay.paste(255, (int(px - g.width / 2), int(py - g.height / 2)), g)
    d.rectangle((c - R * 0.92, c - R * 0.2, c + R * 0.92, c + R * 0.2), fill=255)
    fm = font('oswald', R * 0.3)
    w = fm.getlength(mid); k = min(1.0, R * 1.6 / max(1, w))
    fm = font('oswald', R * 0.3 * k)
    d.text((c, c), mid, font=fm, fill=0, anchor='mm')
    if sub:
        fs = font('oswald', R * 0.16)
        d.text((c, c + R * 0.42), sub, font=fs, fill=255, anchor='mm')
    # distress: the rubber's wear and an uneven inking
    rr = _rng(seed)
    noise = Image.fromarray((rr.random((S // 4 + 1, S // 4 + 1)) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC)
    holes = noise.point(lambda v: 0 if v > 205 else 255)
    lay = ImageChops.multiply(lay, holes).point(lambda v: int(v * alpha))
    lay = lay.rotate(rot, resample=Image.BICUBIC)
    out = Image.new('RGBA', lay.size, rgb(colour) + (0,)); out.putalpha(lay)
    comp(P, out, cx - S / SS / 2, cy - S / SS / 2, 'multiply')


def ticket(P, x, y, w, h, colour, title, sub='', serial='Nº 004127', rot=0.0, ink=0x1d1b19):
    """an admission ticket: coloured card, round notches at both ends, a dashed perforation before the stub"""
    W, H = int(w * SS), int(h * SS)
    card = Image.new('RGBA', (W, H), rgb(colour) + (255,))
    d = ImageDraw.Draw(card)
    nr = H * 0.16
    for nx in (0, W):
        d.ellipse((nx - nr, H / 2 - nr, nx + nr, H / 2 + nr), fill=(0, 0, 0, 0))
    inset = H * 0.08
    d.rectangle((inset + nr * 0.6, inset, W - inset - nr * 0.6, H - inset), outline=rgb(ink) + (255,), width=max(1, int(H * 0.018)))
    px = W * 0.74
    for yy in np.arange(inset, H - inset, H * 0.06):
        d.line((px, yy, px, yy + H * 0.03), fill=rgb(ink) + (255,), width=max(1, int(H * 0.014)))
    ft = font('alfa', H * 0.3); k = min(1.0, (px - nr * 2) * 0.9 / max(1, ft.getlength(title)))
    ft = font('alfa', H * 0.3 * k)
    d.text(((px + nr * 0.6) / 2 + inset / 2, H * 0.44), title, font=ft, fill=rgb(ink) + (255,), anchor='mm')
    if sub:
        fs = font('oswald', H * 0.14); k = min(1.0, (px - nr * 2) * 0.9 / max(1, fs.getlength(sub)))
        fs = font('oswald', H * 0.14 * k)
        d.text(((px + nr * 0.6) / 2 + inset / 2, H * 0.74), sub, font=fs, fill=rgb(ink) + (255,), anchor='mm')
    sl = Image.new('RGBA', (int(H * 0.86), int(W * 0.2)), (0, 0, 0, 0))
    fs2 = font('courier', min(H * 0.13, W * 0.07))
    ImageDraw.Draw(sl).text((sl.width / 2, sl.height / 2), serial, font=fs2, fill=(150, 30, 26, 255), anchor='mm')
    sl = sl.rotate(90, expand=True)
    card.alpha_composite(sl, (int(px + (W - px) / 2 - sl.width / 2), int(H / 2 - sl.height / 2)))
    lay = _shadowed(card, rot, blur=SS * 1.0, off=SS * 1.0, alpha=0.4)
    comp(P, lay, x + w / 2 - lay.width / SS / 2, y + h / 2 - lay.height / SS / 2)


def starburst(P, cx, cy, r, colour, lines, n=22, inner=0.78, rot=0.0, ink=0x1d1b19, edge=None):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot) + math.pi * i / n
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    if edge:
        P.poly([(cx + (x - cx) * 1.06, cy + (y - cy) * 1.06) for x, y in pts], edge)
    P.poly(pts, colour)
    tot = sum(sz for _, _, sz in lines) * 1.08
    yy = cy - tot * r / 2
    for s, face, sz in lines:
        P.text(s, face, sz * r, cx, yy + sz * r * 0.54, ink, maxw=r * 1.4)
        yy += sz * r * 1.08


def banner(P, x, y, w, h, colour, text, face='oswald', tcolour=0xf6efdc, notch=0.35, size=0.62, track=1.5):
    n = h * notch
    P.poly([(x - n * 0.2, y), (x + w + n * 0.2, y), (x + w - n, y + h / 2), (x + w + n * 0.2, y + h), (x - n * 0.2, y + h), (x + n, y + h / 2)], colour)
    P.text(text, face, h * size, x + w / 2, y + h / 2, tcolour, maxw=w - 2.4 * n, track=track)


def bingo_card(P, x, y, w, ink=0x7a1424, paper=0xf8f1e2, seed=3):
    cw = w / 5; h = cw * 6
    P.rect(x, y, w, h, paper)
    P.rect(x, y, w, cw, ink)
    for i, ch in enumerate('BINGO'):
        P.text(ch, 'alfa', cw * 0.62, x + cw * (i + 0.5), y + cw * 0.52, paper)
    r = _rng(seed)
    for i in range(5):
        col = r.choice(np.arange(1 + 15 * i, 16 + 15 * i), 5, replace=False)
        for j in range(5):
            cx, cy = x + cw * (i + 0.5), y + cw * (j + 1.5)
            if i == 2 and j == 2:
                P.text('LIBRE', 'oswald', cw * 0.3, cx, cy, ink)
            else:
                P.text(str(int(col[j])), 'oswald', cw * 0.42, cx, cy, 0x1d1b19)
    for k in range(6):
        P.rect(x + cw * k - 0.3, y + cw, 0.6, h - cw, ink)
    for k in range(1, 7):
        P.rect(x, y + cw * k - 0.3, w, 0.6, ink)
    P.rect(x, y, w, h, ink, line=1.2)
    return h


def dauber(P, cx, cy, r, colour=(200, 30, 90), alpha=0.7, seed=5):
    """a bingo dauber's blot (multiply)"""
    R = int(r * SS) + 2
    m = Image.new('L', (2 * R, 2 * R), 0)
    ImageDraw.Draw(m).ellipse((2, 2, 2 * R - 2, 2 * R - 2), fill=int(255 * alpha))
    rr = _rng(seed)
    n = Image.fromarray((rr.random((R // 2 + 1, R // 2 + 1)) * 60).astype(np.uint8)).resize((2 * R, 2 * R), Image.BICUBIC)
    m = ImageChops.subtract(m, n)
    lay = Image.new('RGBA', m.size, tuple(colour) + (0,)); lay.putalpha(m)
    comp(P, lay, cx - R / SS, cy - R / SS, 'multiply')


def marks(P, ink=0x1d1b19, k=1.0):
    """registration targets in the four margins, as a print shop leaves them"""
    s = min(P.w, P.h) * 0.025 * k
    for (mx, my) in ((P.w * 0.5, s * 1.6), (P.w * 0.5, P.h - s * 1.6)):
        P.ellipse(mx - s, my - s, 2 * s, 2 * s, ink, line=max(0.5, s * 0.12))
        P.rect(mx - s * 1.5, my - s * 0.05, s * 3, max(0.4, s * 0.1), ink)
        P.rect(mx - s * 0.05, my - s * 1.5, max(0.4, s * 0.1), s * 3, ink)


def colour_bars(P, x, y, w, h):
    """a printer's colour control strip"""
    cols = [0x00a0d8, 0xe0287a, 0xf6d313, 0x1d1b19, 0x6a8a3a, 0xd8461e, 0x2a4a9a]
    for i, c in enumerate(cols):
        P.rect(x + w * i / len(cols), y, w / len(cols) - 0.3, h, c)
