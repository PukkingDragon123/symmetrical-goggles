# Packaging print engine: one Canvas per atlas piece, painted in millimetres at 2x supersampling, with three
# extra channels that follow every mark (roughness, metalness, height) so the atlas carries real material
# response: varnished tinplate, gold ink, matte kraft, glossy film, embossed lids, creased folds.
#
# Everything here is generic (type, rules, banners, roundels, images in ink, barcodes, nutrition panels, ink-jet
# codes, price stickers, wear). The product designs live in designs.py.
import math, os, random, json, io, hashlib, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageOps

SS = 2  # supersampling of the working canvas
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.expanduser('~/.cache/bushed-packaging')
UA = 'Mozilla/5.0 (X11; Linux x86_64) bushed-packaging/1.0'
SOURCES = json.load(open(os.path.join(HERE, 'sources.json')))


# ------------------------------------------------------------------------------------------------ sources
def fetch(url: str, name: str) -> str:
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        data = urllib.request.urlopen(req, timeout=180).read()
        open(p, 'wb').write(data)
    return p


_fonts = {}


def font(key: str, px: float) -> ImageFont.FreeTypeFont:
    """a font from sources.json 'fonts' (key or key:weight for variable fonts), at a pixel size"""
    k, _, wght = key.partition(':')
    src = SOURCES['fonts'][k]
    path = src['path'] if 'path' in src else fetch(src['url'], os.path.basename(src['url']).replace('%5B', '[').replace('%5D', ']'))
    ck = (key, int(px))
    f = _fonts.get(ck)
    if f is None:
        f = ImageFont.truetype(path, max(4, int(px)))
        if wght:
            try:
                f.set_variation_by_axes([int(wght)])
            except Exception:
                pass
        _fonts[ck] = f
    return f


_imgs = {}


def source_image(key: str) -> Image.Image:
    """a source picture from sources.json 'images', cropped by its crop box (fractions)"""
    if key in _imgs:
        return _imgs[key]
    s = SOURCES['images'][key]
    ext = '.png' if s['url'].endswith('.png') else '.jpg'
    p = fetch(s['url'], key + ext)
    im = Image.open(p).convert('RGB')
    if 'crop' in s:
        x0, y0, x1, y1 = s['crop']
        W, H = im.size
        im = im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)))
    _imgs[key] = im
    return im


def hexc(c):
    if isinstance(c, tuple):
        return c
    c = c.lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a, b = hexc(a), hexc(b)
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------------------------------------------ materials
# (roughness, metalness) of the surface the ink sits on and of each ink
SUBSTRATE = {
    'paper': (0.86, 0.0), 'coated': (0.55, 0.0), 'kraft': (0.92, 0.0), 'board': (0.8, 0.0), 'film': (0.22, 0.0),
    'tin': (0.3, 0.9), 'tin_lacq': (0.33, 0.75), 'foil': (0.3, 1.0), 'pulp': (0.96, 0.0), 'plastic': (0.45, 0.0),
    'glass': (0.08, 0.0), 'wax': (0.5, 0.0), 'cloth': (0.97, 0.0), 'food': (0.7, 0.0),
}
INK = {
    'ink': None,               # the substrate's own response (paper stays paper, tin gets a varnished print)
    'gold': (0.28, 1.0), 'silver': (0.3, 1.0), 'varnish': (0.3, 0.0), 'matte': (0.9, 0.0),
}


class Canvas:
    def __init__(self, w_mm: float, h_mm: float, dpm: float, bg='#ffffff', sub='paper', seed=1):
        self.w_mm, self.h_mm, self.dpm = w_mm, h_mm, dpm
        self.s = dpm * SS
        self.W = max(4, int(round(w_mm * dpm))) * SS
        self.H = max(4, int(round(h_mm * dpm))) * SS
        self.sub = sub
        r, m = SUBSTRATE[sub]
        self.col = Image.new('RGB', (self.W, self.H), hexc(bg))
        self.rough = Image.new('L', (self.W, self.H), int(r * 255))
        self.metal = Image.new('L', (self.W, self.H), int(m * 255))
        self.height = Image.new('L', (self.W, self.H), 128)
        self.dc = ImageDraw.Draw(self.col)
        self.dr = ImageDraw.Draw(self.rough)
        self.dm = ImageDraw.Draw(self.metal)
        self.dh = ImageDraw.Draw(self.height)
        self.rng = random.Random(seed)
        self.seed = seed

    # ---- units
    def p(self, mm: float) -> float: return mm * self.s
    def pt(self, x, y): return (x * self.s, y * self.s)
    def box(self, x, y, w, h): return [x * self.s, y * self.s, (x + w) * self.s, (y + h) * self.s]

    def _inkmat(self, ink):
        """(rough, metal) for marks in an ink on this substrate"""
        if ink in INK and INK[ink]:
            return INK[ink]
        r, m = SUBSTRATE[self.sub]
        if ink == 'ink':
            if self.sub in ('tin', 'tin_lacq', 'foil'):
                return (0.34, 0.18)  # opaque printed enamel over tinplate
            return (r, m)
        return (r, m)

    def _mat(self, fn, ink, emboss=0):
        """apply a drawing function to the material channels"""
        if ink is None:
            return
        r, m = self._inkmat(ink)
        fn(self.dr, int(r * 255))
        fn(self.dm, int(m * 255))
        if emboss:
            fn(self.dh, int(128 + emboss * 120))

    # ---- shapes
    def rect(self, x, y, w, h, fill=None, outline=None, width=0.0, ink='ink', radius=0.0, emboss=0):
        b = self.box(x, y, w, h)
        rr = self.p(radius)
        if fill is not None:
            if rr > 0:
                self.dc.rounded_rectangle(b, rr, fill=hexc(fill))
                self._mat(lambda d, v: d.rounded_rectangle(b, rr, fill=v), ink, emboss)
            else:
                self.dc.rectangle(b, fill=hexc(fill))
                self._mat(lambda d, v: d.rectangle(b, fill=v), ink, emboss)
        if outline is not None and width > 0:
            wp = max(1, int(round(self.p(width))))
            if rr > 0:
                self.dc.rounded_rectangle(b, rr, outline=hexc(outline), width=wp)
                self._mat(lambda d, v: d.rounded_rectangle(b, rr, outline=v, width=wp), ink, emboss)
            else:
                self.dc.rectangle(b, outline=hexc(outline), width=wp)
                self._mat(lambda d, v: d.rectangle(b, outline=v, width=wp), ink, emboss)

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, width=0.0, ink='ink', emboss=0):
        b = [(cx - rx) * self.s, (cy - ry) * self.s, (cx + rx) * self.s, (cy + ry) * self.s]
        if fill is not None:
            self.dc.ellipse(b, fill=hexc(fill))
            self._mat(lambda d, v: d.ellipse(b, fill=v), ink, emboss)
        if outline is not None and width > 0:
            wp = max(1, int(round(self.p(width))))
            self.dc.ellipse(b, outline=hexc(outline), width=wp)
            self._mat(lambda d, v: d.ellipse(b, outline=v, width=wp), ink, emboss)

    def poly(self, pts, fill=None, outline=None, width=0.0, ink='ink', emboss=0):
        pp = [(x * self.s, y * self.s) for x, y in pts]
        if fill is not None:
            self.dc.polygon(pp, fill=hexc(fill))
            self._mat(lambda d, v: d.polygon(pp, fill=v), ink, emboss)
        if outline is not None and width > 0:
            wp = max(1, int(round(self.p(width))))
            self.dc.line(pp + [pp[0]], fill=hexc(outline), width=wp, joint='curve')
            self._mat(lambda d, v: d.line(pp + [pp[0]], fill=v, width=wp, joint='curve'), ink, emboss)

    def line(self, pts, color, width, ink='ink', emboss=0):
        pp = [(x * self.s, y * self.s) for x, y in pts]
        wp = max(1, int(round(self.p(width))))
        self.dc.line(pp, fill=hexc(color), width=wp, joint='curve')
        self._mat(lambda d, v: d.line(pp, fill=v, width=wp, joint='curve'), ink, emboss)

    def hrule(self, x, y, w, color, t=0.4, double=False, gap=0.6, ink='ink'):
        self.rect(x, y - t / 2, w, t, fill=color, ink=ink)
        if double:
            self.rect(x, y + gap, w, t * 0.5, fill=color, ink=ink)

    def stripes(self, x, y, w, h, colors, n, vertical=True, ink='ink'):
        for i in range(n):
            c = colors[i % len(colors)]
            if vertical:
                self.rect(x + w * i / n, y, w / n + 0.02, h, fill=c, ink=ink)
            else:
                self.rect(x, y + h * i / n, w, h / n + 0.02, fill=c, ink=ink)

    # ---- type
    def _textimg(self, s, fkey, size_mm, fill, tracking=0.0, stroke=0.0, stroke_fill=None):
        f = font(fkey, self.p(size_mm))
        tr = self.p(tracking)
        sw = int(round(self.p(stroke)))
        if tr == 0:
            bb = f.getbbox(s, stroke_width=sw)
            w, h = bb[2] - bb[0], bb[3] - bb[1]
            im = Image.new('L', (max(1, w + 4), max(1, h + 4)), 0)
            ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), s, font=f, fill=255, stroke_width=sw, stroke_fill=255)
            core = None
            if sw:
                core = Image.new('L', im.size, 0)
                ImageDraw.Draw(core).text((2 - bb[0], 2 - bb[1]), s, font=f, fill=255)
            return im, core, -bb[1] + 2
        # tracked: glyph by glyph
        asc, desc = f.getmetrics()
        widths = [f.getlength(ch) for ch in s]
        W = int(sum(widths) + tr * (len(s) - 1) + sw * 2 + 8)
        H = asc + desc + sw * 2 + 8
        im = Image.new('L', (max(1, W), H), 0)
        core = Image.new('L', (max(1, W), H), 0) if sw else None
        x = 4 + sw
        d = ImageDraw.Draw(im)
        dco = ImageDraw.Draw(core) if core else None
        for ch, wd in zip(s, widths):
            d.text((x, 4 + sw), ch, font=f, fill=255, stroke_width=sw, stroke_fill=255)
            if dco:
                dco.text((x, 4 + sw), ch, font=f, fill=255)
            x += wd + tr
        bb = im.getbbox() or (0, 0, 1, 1)
        im = im.crop((bb[0], 0, bb[2], H))
        if core:
            core = core.crop((bb[0], 0, bb[2], H))
        return im, core, 4 + sw

    def text(self, x, y, s, fkey, size_mm, fill='#000000', anchor='mm', tracking=0.0, maxw=None, ink='ink', squash=1.0,
             stroke=0.0, stroke_fill=None, emboss=0, rot=0.0, shadow=None):
        """text in mm; anchor like PIL ('mm', 'lm', 'rm', 'ls' ...): x/y are the anchor point; maxw condenses"""
        if not s:
            return 0
        im, core, base = self._textimg(s, fkey, size_mm, fill, tracking, stroke, stroke_fill)
        sx = squash
        if maxw is not None and im.width * sx > self.p(maxw):
            sx = self.p(maxw) / im.width
        if sx != 1.0:
            nw = max(1, int(im.width * sx))
            im = im.resize((nw, im.height), Image.LANCZOS)
            if core:
                core = core.resize((nw, core.height), Image.LANCZOS)
        if rot:
            im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
            if core:
                core = core.rotate(rot, resample=Image.BICUBIC, expand=True)
        w, h = im.size
        px, py = self.pt(x, y)
        ax = {'l': 0, 'm': 0.5, 'r': 1}[anchor[0]]
        ay = {'t': 0, 'm': 0.5, 'b': 1, 's': None}[anchor[1]]
        ox = px - w * ax
        oy = py - (base + self.p(size_mm) * 0.72 if ay is None else h * ay) if ay is not None else py - base - self.p(size_mm) * 0.0
        if ay is None:  # baseline anchor: approximate with ascent
            f = font(fkey, self.p(size_mm))
            oy = py - f.getmetrics()[0] - (base - 4 if tracking else 0)
        pos = (int(round(ox)), int(round(oy)))
        if shadow:
            sc, sdx, sdy = shadow
            self.col.paste(Image.new('RGB', im.size, hexc(sc)), (pos[0] + int(self.p(sdx)), pos[1] + int(self.p(sdy))), im)
        if core is not None:
            self.col.paste(Image.new('RGB', im.size, hexc(stroke_fill or '#000000')), pos, im)
            self.col.paste(Image.new('RGB', core.size, hexc(fill)), pos, core)
        else:
            self.col.paste(Image.new('RGB', im.size, hexc(fill)), pos, im)
        if ink is not None:
            r, m = self._inkmat(ink)
            self.rough.paste(int(r * 255), pos, im)
            self.metal.paste(int(m * 255), pos, im)
            if emboss:
                self.height.paste(int(128 + emboss * 120), pos, im)
        return w / self.s

    def textw(self, s, fkey, size_mm, tracking=0.0):
        f = font(fkey, self.p(size_mm))
        return (f.getlength(s) + self.p(tracking) * (len(s) - 1)) / self.s

    def para(self, x, y, w, s, fkey, size_mm, fill='#000', lead=1.25, align='l', ink='ink'):
        """wrapped paragraph from the top-left; returns the height used (mm)"""
        f = font(fkey, self.p(size_mm))
        words = s.split(' ')
        lines, cur = [], ''
        for wd in words:
            t = (cur + ' ' + wd).strip()
            if f.getlength(t) > self.p(w) and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = t
        if cur:
            lines.append(cur)
        yy = y
        for ln in lines:
            ax = {'l': 'l', 'c': 'm', 'r': 'r'}[align]
            xx = x if align == 'l' else (x + w / 2 if align == 'c' else x + w)
            self.text(xx, yy, ln, fkey, size_mm, fill, anchor=ax + 't', ink=ink)
            yy += size_mm * lead
        return yy - y

    def arc_text(self, cx, cy, r, s, fkey, size_mm, fill, start_deg=-90, tracking=0.0, inside=False, ink='ink'):
        """text along a circle centred on start_deg (degrees, 0 = +x, -90 = top), reading clockwise on top"""
        f = font(fkey, self.p(size_mm))
        widths = [f.getlength(ch) + self.p(tracking) for ch in s]
        total = sum(widths)
        R = self.p(r)
        ang = math.radians(start_deg) - (total / R) / 2 * (-1 if inside else 1)
        sgn = -1 if inside else 1
        for ch, wd in zip(s, widths):
            a = ang + sgn * (wd / 2) / R
            gx, gy = cx * self.s + math.cos(a) * R, cy * self.s + math.sin(a) * R
            bb = f.getbbox(ch)
            g = Image.new('L', (int(wd + 8), int(self.p(size_mm) * 1.6)), 0)
            ImageDraw.Draw(g).text((4, 2), ch, font=f, fill=255)
            deg = -math.degrees(a) - 90 if not inside else -math.degrees(a) + 90
            g = g.rotate(deg, resample=Image.BICUBIC, expand=True)
            pos = (int(gx - g.width / 2), int(gy - g.height / 2))
            self.col.paste(Image.new('RGB', g.size, hexc(fill)), pos, g)
            if ink is not None:
                rr, mm = self._inkmat(ink)
                self.rough.paste(int(rr * 255), pos, g)
                self.metal.paste(int(mm * 255), pos, g)
            ang += sgn * wd / R

    # ---- ornaments
    def banner(self, cx, cy, w, h, fill, text=None, fkey='oswald:700', size=None, tcolor='#fff', tail=None, curve=0.0, ink='ink', shade=None):
        """a ribbon banner with swallowtail ends; curve bows it (mm of sag)"""
        tail = tail if tail is not None else h * 0.8
        n = 24
        top, bot = [], []
        for i in range(n + 1):
            t = i / n
            x = cx - w / 2 + w * t
            sag = curve * (1 - (2 * t - 1) ** 2)
            top.append((x, cy - h / 2 + sag))
            bot.append((x, cy + h / 2 + sag))
        # tails behind
        sh = shade or mix(fill, '#000000', 0.35)
        for side in (-1, 1):
            ex = cx + side * w / 2
            y0 = cy - h / 2 + h * 0.35
            pts = [(ex - side * tail * 0.2, y0), (ex + side * tail, y0), (ex + side * tail * 0.62, y0 + h / 2), (ex + side * tail, y0 + h), (ex - side * tail * 0.2, y0 + h)]
            self.poly(pts, fill=sh, ink=ink)
        self.poly(top + bot[::-1], fill=fill, ink=ink)
        if text:
            self.text(cx, cy + curve * 0.6, text, fkey, size or h * 0.62, tcolor, maxw=w * 0.9, ink=ink)

    def starburst(self, cx, cy, r, n, fill, inner=0.82, rot=0.0, ink='ink'):
        pts = []
        for i in range(n * 2):
            a = rot + math.pi * i / n
            rr = r if i % 2 == 0 else r * inner
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        self.poly(pts, fill=fill, ink=ink)

    def scallop(self, cx, cy, r, n, fill, depth=0.06, ink='ink'):
        pts = []
        for i in range(n * 8):
            a = 2 * math.pi * i / (n * 8)
            rr = r * (1 - depth * (1 - abs(math.cos(a * n / 2))))
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        self.poly(pts, fill=fill, ink=ink)

    def corner_flourish(self, x, y, s, color, flip=(1, 1), width=0.35, ink='ink'):
        fx, fy = flip
        pts = []
        for i in range(30):
            t = i / 29
            a = t * math.pi * 1.5
            r = s * (1 - t * 0.75)
            pts.append((x + fx * (s - math.cos(a) * r) * 0.9, y + fy * (s * 0.1 + math.sin(a) * r * 0.9)))
        self.line(pts, color, width, ink=ink)
        self.ellipse(pts[-1][0], pts[-1][1], width * 1.2, width * 1.2, fill=color, ink=ink)

    def frame(self, x, y, w, h, color, t=0.5, inset=1.2, corners=True, ink='ink'):
        """double-ruled frame with notched corners"""
        self.rect(x, y, w, h, outline=color, width=t, ink=ink)
        self.rect(x + inset, y + inset, w - inset * 2, h - inset * 2, outline=color, width=t * 0.45, ink=ink)
        if corners:
            k = inset * 2.2
            for cx, cy in ((x, y), (x + w, y), (x, y + h), (x + w, y + h)):
                self.ellipse(cx, cy, k * 0.5, k * 0.5, fill=color, ink=ink)

    def dots_row(self, x, y, w, r, color, gap=None, ink='ink'):
        gap = gap or r * 3
        n = int(w // gap)
        for i in range(n + 1):
            self.ellipse(x + (w - n * gap) / 2 + i * gap, y, r, r, fill=color, ink=ink)

    # ---- pictures
    def picture(self, key, x, y, w, h, mode='color', ink='#2a2018', fit='cover', mask=None, levels=(0.0, 1.0), feather=0.0,
                key_bg=None, key_tol=0.18, opacity=1.0, sat=1.0, tint=None, grain=0.0, focus=(0.5, 0.5), flip=False, mat='ink',
                paper=None):
        """place a source image in a box: 'color' (four-colour print), 'ink' (one ink, white knocks out to the label),
        'duo' (shadows in ink, lights in `paper`). mask: None | 'oval' | 'round' (rounded rect) | 'fade' | Image(L).
        key_bg: an RGB to key out (a coloured card behind a subject)."""
        src = source_image(key)
        if flip:
            src = ImageOps.mirror(src)
        W, H = int(self.p(w)), int(self.p(h))
        sw, sh = src.size
        if fit == 'cover':
            sc = max(W / sw, H / sh)
        else:
            sc = min(W / sw, H / sh)
        nw, nh = max(1, int(sw * sc)), max(1, int(sh * sc))
        im = src.resize((nw, nh), Image.LANCZOS)
        ox = int((W - nw) * focus[0])
        oy = int((H - nh) * focus[1])
        canvas = Image.new('RGB', (W, H), (255, 255, 255))
        canvas.paste(im, (ox, oy))
        alpha = Image.new('L', (W, H), 0)
        alpha.paste(255, (max(0, ox), max(0, oy), min(W, ox + nw), min(H, oy + nh)))
        a = np.asarray(canvas).astype(np.float32) / 255
        if key_bg is not None:
            kb = np.array(hexc(key_bg), np.float32) / 255
            dist = np.sqrt(((a - kb) ** 2).sum(-1))
            km = np.clip((dist - key_tol) / (key_tol * 0.8), 0, 1)
            al = np.asarray(alpha).astype(np.float32) / 255 * km
            alpha = Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(self.s * 0.15))
        lum = a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
        lo, hi = levels
        if mode in ('ink', 'duo'):
            t = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1)
            if grain:
                rs = np.random.RandomState(self.seed)
                t = np.clip(t + (rs.rand(*t.shape) - 0.5) * grain, 0, 1)
            ic = np.array(hexc(ink), np.float32) / 255
            if mode == 'ink':
                cov = 1 - t  # ink coverage
                al = np.asarray(alpha).astype(np.float32) / 255 * cov
                alpha = Image.fromarray((al * 255).astype(np.uint8))
                rgb = np.broadcast_to(ic, a.shape)
            else:
                pc = np.array(hexc(paper or '#f4ead2'), np.float32) / 255
                rgb = ic + (pc - ic) * t[..., None]
            out = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
        else:
            t = (a - lo) / max(1e-3, hi - lo)
            if sat != 1.0:
                g = (t[..., 0] * 0.3 + t[..., 1] * 0.59 + t[..., 2] * 0.11)[..., None]
                t = g + (t - g) * sat
            if tint is not None:
                tc = np.array(hexc(tint[0]), np.float32) / 255
                t = t * (1 - tint[1]) + t * tc * tint[1]
            out = Image.fromarray((np.clip(t, 0, 1) * 255).astype(np.uint8))
        if mask is not None:
            m = Image.new('L', (W, H), 0)
            md = ImageDraw.Draw(m)
            if mask == 'oval':
                md.ellipse([0, 0, W - 1, H - 1], fill=255)
            elif mask == 'round':
                md.rounded_rectangle([0, 0, W - 1, H - 1], int(min(W, H) * 0.08), fill=255)
            elif mask == 'fade':
                g = np.ones((H, W), np.float32)
                yy, xx = np.mgrid[0:H, 0:W]
                dx = np.minimum(xx, W - 1 - xx) / max(1, W * 0.18)
                dy = np.minimum(yy, H - 1 - yy) / max(1, H * 0.18)
                g = np.clip(np.minimum(dx, dy), 0, 1)
                m = Image.fromarray((g * 255).astype(np.uint8))
            elif isinstance(mask, Image.Image):
                m = mask.resize((W, H))
            if feather:
                m = m.filter(ImageFilter.GaussianBlur(self.p(feather)))
            alpha = ImageChops.multiply(alpha, m)
        if opacity < 1:
            alpha = alpha.point(lambda v: int(v * opacity))
        pos = (int(self.p(x)), int(self.p(y)))
        self.col.paste(out, pos, alpha)
        if mat is not None:
            r, mm = self._inkmat(mat)
            self.rough.paste(int(r * 255), pos, alpha)
            self.metal.paste(int(mm * 255), pos, alpha)

    def paste_rgba(self, im: Image.Image, x, y, w=None, h=None, mat='ink'):
        """paste an RGBA image (made by another Canvas or drawn) at mm coords"""
        if w is not None:
            im = im.resize((int(self.p(w)), int(self.p(h if h is not None else w * im.height / im.width))), Image.LANCZOS)
        pos = (int(self.p(x)), int(self.p(y)))
        a = im.getchannel('A')
        self.col.paste(im.convert('RGB'), pos, a)
        if mat is not None:
            r, m = self._inkmat(mat)
            self.rough.paste(int(r * 255), pos, a)
            self.metal.paste(int(m * 255), pos, a)

    # ---- regulatory and retail
    def barcode(self, x, y, w, h, digits='062345678905', bg='#ffffff', color='#111111'):
        """UPC-A with human-readable digits; x,y top-left of the white box"""
        d = [int(c) for c in digits[:11]]
        chk = (10 - (sum(d[0::2]) * 3 + sum(d[1::2])) % 10) % 10
        d.append(chk)
        L = ['0001101', '0011001', '0010011', '0111101', '0100011', '0110001', '0101111', '0111011', '0110111', '0001011']
        R = [''.join('1' if b == '0' else '0' for b in c) for c in L]
        bits = '101' + ''.join(L[v] for v in d[:6]) + '01010' + ''.join(R[v] for v in d[6:]) + '101'
        self.rect(x, y, w, h, fill=bg)
        mod = (w * 0.86) / len(bits)
        x0 = x + w * 0.07
        guard = {0, 1, 2, 45, 46, 47, 48, 49, 92, 93, 94}
        for i, b in enumerate(bits):
            if b == '1':
                long = i in guard or i < 10 or i > 84
                bh = h * (0.8 if long else 0.7)
                self.rect(x0 + i * mod, y + h * 0.06, mod * 1.02, bh, fill=color)
        fs = h * 0.17
        s = ''.join(map(str, d))
        self.text(x + w * 0.035, y + h * 0.88, s[0], 'mono', fs * 0.8, color)
        self.text(x0 + mod * 26, y + h * 0.88, s[1:6], 'mono', fs, color, tracking=fs * 0.12)
        self.text(x0 + mod * 69, y + h * 0.88, s[6:11], 'mono', fs, color, tracking=fs * 0.12)
        self.text(x + w * 0.965, y + h * 0.88, s[11], 'mono', fs * 0.8, color)

    def nutrition(self, x, y, w, serving_en, serving_fr, cal, rows, fs=None, color='#111111', bg='#ffffff'):
        """Canadian bilingual Nutrition Facts / Valeur nutritive table; returns its height (mm).
        rows: list of (en, fr, amount, dv or '') with en starting '  ' for sub-rows"""
        fs = fs or w / 15
        pad = fs * 0.4
        lines = 6 + len(rows)
        h = fs * (lines * 1.15 + 3.6)
        self.rect(x, y, w, h, fill=bg, outline=color, width=fs * 0.08)
        cy = y + pad
        self.text(x + pad, cy, 'Nutrition Facts', 'narrow:700', fs * 1.35, color, anchor='lt')
        cy += fs * 1.45
        self.text(x + pad, cy, 'Valeur nutritive', 'narrow:700', fs * 1.35, color, anchor='lt')
        cy += fs * 1.65
        self.text(x + pad, cy, f'Per {serving_en} / pour {serving_fr}', 'narrow:400', fs * 0.82, color, anchor='lt', maxw=w - pad * 2)
        cy += fs * 1.05
        self.rect(x + pad, cy, w - pad * 2, fs * 0.08, fill=color)
        cy += fs * 0.25
        self.text(x + pad, cy, f'Calories {cal}', 'narrow:700', fs * 1.15, color, anchor='lt')
        self.text(x + w - pad, cy + fs * 0.15, '% Daily Value* / % valeur quotidienne*', 'narrow:400', fs * 0.62, color, anchor='rt', maxw=w * 0.48)
        cy += fs * 1.3
        self.rect(x + pad, cy, w - pad * 2, fs * 0.22, fill=color)
        cy += fs * 0.4
        for en, fr, amt, dv in rows:
            sub = en.startswith('  ')
            lab = f'{en.strip()} / {fr} {amt}'
            self.text(x + pad + (fs if sub else 0), cy, lab, 'narrow:700' if not sub else 'narrow:400', fs * 0.82, color, anchor='lt', maxw=w * 0.72)
            if dv != '':
                self.text(x + w - pad, cy, f'{dv} %', 'narrow:700', fs * 0.82, color, anchor='rt')
            cy += fs * 1.0
            self.rect(x + pad, cy - fs * 0.1, w - pad * 2, fs * 0.04, fill=color)
        cy += fs * 0.15
        self.text(x + pad, cy, '*5% or less is a little, 15% or more is a lot', 'narrow:400', fs * 0.6, color, anchor='lt', maxw=w - pad * 2)
        cy += fs * 0.75
        self.text(x + pad, cy, '*5 % ou moins c\'est peu, 15 % ou plus c\'est beaucoup', 'narrow:400', fs * 0.6, color, anchor='lt', maxw=w - pad * 2)
        return h

    def inkjet(self, x, y, s, size_mm, color='#1d1d2a', anchor='lt', rot=0.0):
        """a dot-matrix ink-jet code (best-before, lot): the text rasterised on a 7-row grid, one ink dot per cell"""
        f = font('mono', 20)
        w = int(f.getlength(s)) + 4
        g = Image.new('L', (w, 22), 0)
        ImageDraw.Draw(g).text((2, -1), s, font=f, fill=255)
        bb = g.getbbox() or (0, 0, w, 22)
        g = g.crop(bb)
        rows = 7
        cols = max(1, int(round(g.width * rows / max(1, g.height) * 0.8)))
        a = np.asarray(g.resize((cols, rows), Image.BOX)) > 90
        dot = size_mm / rows
        W = cols * dot * 1.05
        x0 = x - (W if anchor[0] == 'r' else (W / 2 if anchor[0] == 'm' else 0))
        rng = self.rng
        for j in range(rows):
            for i in range(cols):
                if a[j, i]:
                    jx = (rng.random() - 0.5) * dot * 0.2
                    self.ellipse(x0 + i * dot * 1.05 + jx, y + j * dot, dot * 0.4, dot * 0.4, fill=color)

    def price_sticker(self, cx, cy, price, w=22.0, h=11.0, style='white', rot=0.0):
        """a price-gun label from Pruneau's (white with a red rule, or day-glo orange)"""
        S = Canvas(w, h, self.dpm, bg='#f7f4ea' if style == 'white' else '#f59a3a', sub='coated', seed=self.seed + 7)
        rc = '#c23a2a' if style == 'white' else '#7a2a10'
        S.rect(0.6, 0.6, w - 1.2, h - 1.2, outline=rc, width=0.35)
        S.text(w / 2, h * 0.24, "PRUNEAU · MAGASIN GÉNÉRAL", 'narrow:600', h * 0.13, rc, maxw=w * 0.86)
        S.text(w / 2, h * 0.62, price, 'oswald:700', h * 0.5, '#1a1410', maxw=w * 0.86)
        im = S.render_rgba(round_mm=0.8)
        if rot:
            im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
        ww = w * im.width / S.W
        hh = h * im.height / S.H
        self.paste_rgba(im, cx - ww / 2, cy - hh / 2, ww, hh, mat=None)
        a = im.getchannel('A').resize((int(self.p(ww)), int(self.p(hh))))
        pos = (int(self.p(cx - ww / 2)), int(self.p(cy - hh / 2)))
        self.rough.paste(int(0.6 * 255), pos, a)
        self.metal.paste(0, pos, a)
        self.height.paste(150, pos, a)

    def grease_price(self, cx, cy, price, size=8.0, color='#1c1a26', rot=-8.0):
        """a price written on with a china marker"""
        self.text(cx, cy, price, 'hand', size, color, rot=rot, ink='matte')

    # ---- surface and wear
    def finish(self, grain=0.5, mottle=0.5, fade=0.0, fibre=True):
        """paper fibre, ink mottle and age, applied to colour and height"""
        rs = np.random.RandomState(self.seed * 7 + 3)
        a = np.asarray(self.col).astype(np.float32) / 255
        H, W = a.shape[:2]
        n1 = _noise(W, H, max(2, int(self.s * 0.5)), rs)
        n2 = _noise(W, H, max(2, int(self.s * 4)), rs)
        sp = rs.rand(H, W).astype(np.float32)
        if self.sub in ('paper', 'kraft', 'board', 'pulp', 'cloth', 'coated'):
            k = {'paper': 0.035, 'kraft': 0.045, 'board': 0.04, 'pulp': 0.1, 'cloth': 0.08, 'coated': 0.02}[self.sub] * grain
            mult = 1 + (n1 - 0.5) * k * 1.6 + (sp - 0.5) * k * 0.8 + (n2 - 0.5) * k * 0.6
            a = a * mult[..., None]
            if fibre and self.sub in ('kraft', 'paper', 'board'):
                fib = _fibres(W, H, self.s, rs)
                a = a * (1 - fib[..., None] * 0.06 * grain) + fib[..., None] * 0.02 * grain
            h = np.asarray(self.height).astype(np.float32) + (n1 - 0.5) * 22 * grain + (sp - 0.5) * 10 * grain
            self.height = Image.fromarray(np.clip(h, 0, 255).astype(np.uint8))
        else:
            mult = 1 + (n2 - 0.5) * 0.03 * grain + (sp - 0.5) * 0.012 * grain
            a = a * mult[..., None]
        if mottle:
            lum = a.mean(-1)
            inked = np.clip((0.85 - lum) * 2, 0, 1)
            a = a * (1 + (n1 - 0.5)[..., None] * 0.08 * mottle * inked[..., None])
        if fade:
            g = a.mean(-1, keepdims=True)
            a = a + (g - a) * fade * 0.5
            a = a + (np.array([0.98, 0.95, 0.86]) - a) * fade * 0.12
        self.col = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        self.dc = ImageDraw.Draw(self.col)
        self.dh = ImageDraw.Draw(self.height)

    def wear_edges(self, amt=1.0, edges='tblr', width=2.5, color=None):
        """scuffed edges: paper lightens and shows fibre; tin loses its print to bright metal"""
        rs = np.random.RandomState(self.seed * 13 + 1)
        H, W = self.H, self.W
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.full((H, W), 1e9, np.float32)
        if 't' in edges: d = np.minimum(d, yy)
        if 'b' in edges: d = np.minimum(d, H - 1 - yy)
        if 'l' in edges: d = np.minimum(d, xx)
        if 'r' in edges: d = np.minimum(d, W - 1 - xx)
        n = _noise(W, H, max(2, int(self.s * 1.2)), rs)
        sp = rs.rand(H, W).astype(np.float32)
        wpx = self.p(width)
        if self.sub in ('tin', 'tin_lacq', 'foil'):
            # tinplate chips along the rolled edge: thin, bright and broken, not a fuzzy band
            m = np.clip(1 - d / (wpx * (0.12 + n * 0.5)), 0, 1) ** 2 * amt
            m = m * (sp > 0.35)
        else:
            m = np.clip(1 - d / (wpx * (0.4 + n * 1.2)), 0, 1) ** 1.5 * amt
            m = m * (0.6 + 0.4 * sp)
        self._apply_wear(m, color)

    def wear_line(self, pts, width=1.2, amt=0.8, color=None):
        """wear along a fold or crease (mm polyline)"""
        L = Image.new('L', (self.W, self.H), 0)
        ImageDraw.Draw(L).line([(x * self.s, y * self.s) for x, y in pts], fill=255, width=max(1, int(self.p(width))))
        L = L.filter(ImageFilter.GaussianBlur(self.p(width) * 0.4))
        rs = np.random.RandomState(self.seed * 17 + len(pts))
        n = _noise(self.W, self.H, max(2, int(self.s * 0.8)), rs)
        m = (np.asarray(L).astype(np.float32) / 255) * (0.3 + n) * amt
        if self.sub in ('tin', 'tin_lacq', 'foil'):
            sp = rs.rand(self.H, self.W).astype(np.float32)
            m = np.clip(m * 1.6 - 0.6, 0, 1) * (sp > 0.5)
        self._apply_wear(np.clip(m, 0, 1), color)

    def _apply_wear(self, m, color=None):
        a = np.asarray(self.col).astype(np.float32) / 255
        r = np.asarray(self.rough).astype(np.float32) / 255
        mt = np.asarray(self.metal).astype(np.float32) / 255
        if self.sub in ('tin', 'tin_lacq', 'foil'):
            bright = np.array(hexc(color or '#c9c6bd'), np.float32) / 255
            a = a + (bright - a) * m[..., None]
            mt = mt + (0.95 - mt) * m
            r = r + (0.42 - r) * m
        else:
            base = np.array(hexc(color or ('#d8c7a4' if self.sub == 'kraft' else '#efe6d2')), np.float32) / 255
            a = a + (base - a) * (m[..., None] * 0.75)
            r = r + (0.95 - r) * m
        self.col = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        self.rough = Image.fromarray((np.clip(r, 0, 1) * 255).astype(np.uint8))
        self.metal = Image.fromarray((np.clip(mt, 0, 1) * 255).astype(np.uint8))
        self.dc, self.dr, self.dm = ImageDraw.Draw(self.col), ImageDraw.Draw(self.rough), ImageDraw.Draw(self.metal)

    def crease(self, pts, depth=1.0, width=0.7, shade=0.06):
        """a fold: a valley in the height map and a faint line in the colour"""
        L = Image.new('L', (self.W, self.H), 0)
        ImageDraw.Draw(L).line([(x * self.s, y * self.s) for x, y in pts], fill=255, width=max(1, int(self.p(width))))
        L = L.filter(ImageFilter.GaussianBlur(self.p(width) * 0.6))
        l = np.asarray(L).astype(np.float32) / 255
        h = np.asarray(self.height).astype(np.float32) - l * 60 * depth
        self.height = Image.fromarray(np.clip(h, 0, 255).astype(np.uint8))
        a = np.asarray(self.col).astype(np.float32) / 255
        a = a * (1 - l[..., None] * shade)
        self.col = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        self.dc, self.dh = ImageDraw.Draw(self.col), ImageDraw.Draw(self.height)

    def crinkle(self, amt=1.0, scale=6.0, lines=14):
        """crumpled film or paper: soft folds in the height map (and a whisper of shading)"""
        rs = np.random.RandomState(self.seed * 31 + 5)
        h = np.asarray(self.height).astype(np.float32)
        L = Image.new('L', (self.W, self.H), 0)
        d = ImageDraw.Draw(L)
        for i in range(lines):
            x0, y0 = rs.rand() * self.W, rs.rand() * self.H
            a = rs.rand() * math.pi
            ln = (0.2 + rs.rand() * 0.5) * max(self.W, self.H)
            d.line([(x0 - math.cos(a) * ln, y0 - math.sin(a) * ln), (x0 + math.cos(a) * ln, y0 + math.sin(a) * ln)], fill=int(120 + rs.rand() * 135), width=max(1, int(self.s * 0.5)))
        L = L.filter(ImageFilter.GaussianBlur(self.p(scale) * 0.25))
        n = _noise(self.W, self.H, max(2, int(self.p(scale))), rs)
        hh = h + (np.asarray(L).astype(np.float32) / 255 * 40 + (n - 0.5) * 50) * amt
        self.height = Image.fromarray(np.clip(hh, 0, 255).astype(np.uint8))
        self.dh = ImageDraw.Draw(self.height)

    def scratches(self, n=20, amt=0.8, length=8.0):
        rs = np.random.RandomState(self.seed * 41 + 9)
        L = Image.new('L', (self.W, self.H), 0)
        d = ImageDraw.Draw(L)
        for i in range(n):
            x0, y0 = rs.rand() * self.W, rs.rand() * self.H
            a = rs.rand() * math.pi
            ln = self.p(length) * (0.3 + rs.rand())
            d.line([(x0, y0), (x0 + math.cos(a) * ln, y0 + math.sin(a) * ln)], fill=int(90 + rs.rand() * 165), width=max(1, int(self.s * 0.18)))
        m = np.asarray(L).astype(np.float32) / 255 * amt
        self._apply_wear(m)

    def stain(self, cx, cy, r, color='#8a6a40', amt=0.12):
        rs = np.random.RandomState(self.seed * 53 + int(cx * 10))
        H, W = self.H, self.W
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt((xx - cx * self.s) ** 2 + (yy - cy * self.s) ** 2) / self.p(r)
        n = _noise(W, H, max(2, int(self.p(r) * 0.3)), rs)
        ring = np.exp(-((d + (n - 0.5) * 0.3 - 1) ** 2) * 40) * 0.8 + np.clip(1 - d, 0, 1) * 0.25
        a = np.asarray(self.col).astype(np.float32) / 255
        c = np.array(hexc(color), np.float32) / 255
        a = a * (1 - ring[..., None] * amt) + a * c * ring[..., None] * amt
        self.col = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        self.dc = ImageDraw.Draw(self.col)

    def grime(self, amt=0.3, bottom=True):
        """handled dirt: a little grey in the low (bottom) part and the noise"""
        rs = np.random.RandomState(self.seed * 61 + 2)
        H, W = self.H, self.W
        n = _noise(W, H, max(2, int(self.s * 3)), rs)
        yy = np.mgrid[0:H, 0:W][0].astype(np.float32) / H
        g = np.clip((n - 0.45) * 2.5, 0, 1) * amt * (0.4 + (yy if bottom else 0.6))
        a = np.asarray(self.col).astype(np.float32) / 255
        a = a * (1 - g[..., None] * 0.35) + np.array([0.32, 0.28, 0.22]) * g[..., None] * 0.35 * 0.4
        self.col = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        self.dc = ImageDraw.Draw(self.col)

    # ---- output
    def render(self):
        """(rgb, rough, metal, height) at 1x"""
        size = (self.W // SS, self.H // SS)
        return (self.col.resize(size, Image.LANCZOS), self.rough.resize(size, Image.BOX), self.metal.resize(size, Image.BOX),
                self.height.resize(size, Image.BOX))

    def render_rgba(self, round_mm=0.0):
        im = self.col.convert('RGBA')
        a = Image.new('L', im.size, 0)
        ImageDraw.Draw(a).rounded_rectangle([0, 0, im.width - 1, im.height - 1], int(self.p(round_mm)), fill=255)
        im.putalpha(a)
        return im


def _noise(W, H, cell, rs):
    """value noise in 0..1 at a cell size (px), bicubic upsampled"""
    gw, gh = max(2, W // cell + 2), max(2, H // cell + 2)
    g = Image.fromarray((rs.rand(gh, gw) * 255).astype(np.uint8))
    g = g.resize((gw * cell, gh * cell), Image.BICUBIC).crop((0, 0, W, H))
    return np.asarray(g).astype(np.float32) / 255


def _fibres(W, H, s, rs):
    L = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(L)
    n = int(W * H / (s * s) * 0.15)
    for _ in range(min(n, 40000)):
        x, y = rs.rand() * W, rs.rand() * H
        a = rs.rand() * math.pi
        ln = s * (0.3 + rs.rand() * 1.4)
        d.line([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)], fill=int(rs.rand() * 255), width=1)
    return np.asarray(L).astype(np.float32) / 255
