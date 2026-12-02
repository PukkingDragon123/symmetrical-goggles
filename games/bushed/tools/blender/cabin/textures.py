#!/usr/bin/env python3
"""Cabin textures (run with `python3 -I textures.py`, before the Blender build).

* Poly Haven CC0 PBR sets (downloaded by fetch.py) get a light painterly pass: a Kuwahara filter that merges the
  photo noise into brush-like patches while keeping the grain, cracks and edges, a touch more saturation, and the
  set's own ambient occlusion multiplied into the colour. Output: <name>_d.jpg (sRGB colour), <name>_n.jpg (OpenGL
  normal), <name>_orm.jpg (R unused = 1, G roughness, B metal).
* Painted here: end grain (rings, pith, radial checks), the cloth + paper atlas (buffalo-check and army wool
  blankets, a mackinaw, gingham, a braided rag rug, ticking, canvas, letters, a calendar, old photographs).
* The props atlas: every Poly Haven prop's own texture set (colour x AO, normal, roughness/metal) scaled into one
  2048 atlas; atlas.json says where each prop material went so the Blender build can remap its UVs.

Output: <repo>/out/bushed/cabin_build/tex/
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))
DL = os.path.join(ROOT, 'out', 'bushed', 'cabin_dl')
OUT = os.path.join(ROOT, 'out', 'bushed', 'cabin_build', 'tex')
os.makedirs(OUT, exist_ok=True)
RNG = np.random.default_rng(7)


# ---------------------------------------------------------------------------------------------- image helpers
def load(path, size=None, mode='RGB'):
    im = Image.open(path).convert(mode)
    if size and im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0


def save(a, name, q=88):
    a = np.clip(a, 0, 1)
    if a.ndim == 2:
        im = Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'L')
    else:
        im = Image.fromarray((a[..., :3] * 255 + 0.5).astype(np.uint8), 'RGB')
    p = os.path.join(OUT, name)
    if name.endswith('.png'):
        im.save(p, optimize=True)
    else:
        im.save(p, quality=q, optimize=True)
    return p


def box_sum(I, r):
    """sum over (2r+1)^2 windows via an integral image (I padded already by r)"""
    c = np.cumsum(np.cumsum(I, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0)) + ((0, 0),) * (I.ndim - 2))
    k = 2 * r + 1
    return c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]


def kuwahara(img, r):
    """classic 4-quadrant Kuwahara on an HxWx3 float image (wraps: the textures tile)"""
    H, W, _ = img.shape
    lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
    P = np.pad(img, ((r, r), (r, r), (0, 0)), mode='wrap')
    L = np.pad(lum, ((r, r), (r, r)), mode='wrap')
    def quad_stats(dy, dx):
        # window of size (r+1)^2 with its corner at offset (dy, dx) in {-r, 0}
        k = r + 1
        def wsum(A):
            c = np.cumsum(np.cumsum(A, 0), 1)
            c = np.pad(c, ((1, 0), (1, 0)) + ((0, 0),) * (A.ndim - 2))
            y0 = r + dy; x0 = r + dx
            ys = slice(y0, y0 + H); xs = slice(x0, x0 + W)
            ye = slice(y0 + k, y0 + k + H); xe = slice(x0 + k, x0 + k + W)
            return c[ye, xe] - c[ys, xe] - c[ye, xs] + c[ys, xs]
        n = k * k
        m = wsum(P) / n
        ml = wsum(L) / n
        v = wsum(L * L) / n - ml * ml
        return m, v
    best_m = None; best_v = None
    for dy in (-r, 0):
        for dx in (-r, 0):
            m, v = quad_stats(dy, dx)
            if best_m is None:
                best_m, best_v = m, v
            else:
                sel = v < best_v
                best_m = np.where(sel[..., None], m, best_m)
                best_v = np.minimum(v, best_v)
    return best_m


def painterly(img, r=3, amount=0.7, sat=1.08, contrast=1.04):
    k = kuwahara(img, r)
    out = img * (1 - amount) + k * amount
    g = out.mean(2, keepdims=True)
    out = g + (out - g) * sat
    m = out.mean()
    out = m + (out - m) * contrast
    return np.clip(out, 0, 1)


def height_to_normal(h, strength=2.0):
    """height (HxW, wraps) -> OpenGL tangent normal map RGB 0..1"""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def fbm(H, W, scale, oct=4, seed=0, wrap=True):
    """tileable value-noise fbm in 0..1"""
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32); amp = 1.0; tot = 0
    for o in range(oct):
        n = max(2, int(scale * (2 ** o)))
        g = rng.random((n, n)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8), 'L')
        # tile 3x3 then crop the middle for seamless bicubic upsampling
        big = Image.new('L', (n * 3, n * 3))
        for i in range(3):
            for j in range(3):
                big.paste(im, (i * n, j * n))
        big = big.resize((W * 3, H * 3), Image.BICUBIC)
        a = np.asarray(big).astype(np.float32)[H:2 * H, W:2 * W] / 255.0
        out += a * amp; tot += amp; amp *= 0.5
    return out / tot


# ---------------------------------------------------------------------------------------------- PBR sets
def tex_path(tid, kind, res):
    import glob
    pat = {'diff': '_diff_', 'nor': '_nor_gl_', 'arm': '_arm_'}[kind]
    g = [p for p in glob.glob(os.path.join(DL, 'tex', tid, '*.jpg')) if pat in os.path.basename(p) and res in os.path.basename(p)]
    if not g and kind == 'diff':
        g = [p for p in glob.glob(os.path.join(DL, 'tex', tid, '*.jpg')) if '_col_' in os.path.basename(p)]
    return g[0] if g else None


def pbr_set(name, tid, size=1024, nsize=1024, r=3, amount=0.7, tint=(1, 1, 1), ao=0.6, sat=1.08, rough_mul=1.0, metal=None, dres='1k', target=None):
    d = load(tex_path(tid, 'diff', dres), size)
    ap = tex_path(tid, 'arm', '1k')
    arm = load(ap, size) if ap else None
    if arm is not None and ao > 0:
        d = d * (1 - ao + ao * arm[..., :1])
    d = painterly(d, r=r, amount=amount, sat=sat) * np.asarray(tint, np.float32)
    if target is not None:
        # plausible albedo: scale (in linear light) so the mean sRGB luminance lands on target
        lin = np.where(d <= 0.04045, d / 12.92, ((d + 0.055) / 1.055) ** 2.4)
        cur = float((d @ np.array([0.299, 0.587, 0.114])).mean())
        k = ((target + 0.055) / 1.055) ** 2.4 / (((cur + 0.055) / 1.055) ** 2.4)
        lin = np.clip(lin * k, 0, 1)
        d = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    save(d, f'{name}_d.jpg', 90)
    npth = tex_path(tid, 'nor', '1k')
    if npth:
        n = load(npth, nsize)
        save(n, f'{name}_n.jpg', 92)
    if arm is not None:
        a = load(ap, nsize)
        orm = np.stack([np.ones_like(a[..., 0]), np.clip(a[..., 1] * rough_mul, 0.05, 1), a[..., 2] if metal is None else np.full_like(a[..., 2], metal)], -1)
        save(orm, f'{name}_orm.jpg', 90)


# ---------------------------------------------------------------------------------------------- end grain
def endgrain(size=1024):
    H = W = size
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.5
    dx, dy = (x - cx) / (W * 0.42), (y - cy) / (H * 0.42)
    ang = np.arctan2(dy, dx)
    rr = np.sqrt(dx * dx + dy * dy)
    wob = fbm(H, W, 3, 3, seed=11) - 0.5
    r2 = rr * (1 + 0.06 * np.sin(ang * 3 + 1.3) + 0.08 * wob)
    rings = 0.5 + 0.5 * np.cos(r2 * 2 * math.pi * 26)
    late = np.clip((rings - 0.55) * 3, 0, 1)
    base = np.stack([0.80, 0.66, 0.47])[None, None, :] * np.ones((H, W, 1), np.float32)
    col = base * (1 - 0.28 * late[..., None])
    # heartwood darker / warmer in the middle
    heart = np.clip(1 - r2 / 0.62, 0, 1) ** 0.8
    col = col * (1 - 0.12 * heart[..., None]) + np.array([0.05, 0.02, -0.01]) * heart[..., None]
    # sapwood band and a thin dark bark rind at the rim
    rim = np.clip((r2 - 0.9) / 0.12, 0, 1)
    col = col * (1 - 0.55 * rim[..., None]) + np.array([0.07, 0.05, 0.03]) * rim[..., None]
    # radial checks (drying cracks), dark
    h = 0.5 + 0.25 * late
    for k in range(7):
        a0 = RNG.uniform(-math.pi, math.pi); w = RNG.uniform(0.006, 0.02); L0 = RNG.uniform(0.25, 0.95)
        da = np.angle(np.exp(1j * (ang - a0)))
        wid = w * (1 - np.clip((r2 - L0) / (1 - L0 + 1e-3), 0, 1)) * np.clip(r2 / 0.25, 0, 1)
        crack = np.clip(1 - np.abs(da) / (wid + 1e-4), 0, 1) * (r2 > 0.12) * (r2 < 1.02)
        col = col * (1 - 0.7 * crack[..., None])
        h = h - 0.5 * crack
    # pith
    pith = np.clip(1 - rr / 0.025, 0, 1)
    col = col * (1 - 0.4 * pith[..., None])
    # saw / axe marks: fine parallel streaks + grime
    streak = fbm(H, W, 64, 2, seed=5)
    col = col * (0.92 + 0.12 * streak[..., None])
    grime = fbm(H, W, 6, 4, seed=9)
    col = col * (0.85 + 0.25 * grime[..., None])
    col = painterly(np.clip(col, 0, 1), r=2, amount=0.6)
    save(col, 'endgrain_d.jpg', 90)
    save(height_to_normal(h + 0.1 * streak, 3.0), 'endgrain_n.jpg', 92)


# ---------------------------------------------------------------------------------------------- cloth + paper atlas
class Atlas:
    def __init__(self, size):
        self.size = size
        self.img = np.ones((size, size, 3), np.float32) * 0.5
        self.nrm = np.zeros((size, size, 3), np.float32); self.nrm[..., 2] = 1.0
        self.rects = {}

    def put(self, key, x, y, img, nrm=None):
        h, w = img.shape[:2]
        self.img[y:y + h, x:x + w] = img[..., :3]
        if nrm is not None:
            self.nrm[y:y + h, x:x + w] = nrm * 2 - 1
        S = self.size
        # uv rect (u0, v0, u1, v1) with v up (glTF/Blender convention v = 1 - y/S)
        self.rects[key] = [x / S, 1 - (y + h) / S, (x + w) / S, 1 - y / S]


def weave_normal(h, w, period=4, strength=0.35):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.sin(x * 2 * math.pi / period) * np.sin(y * 2 * math.pi / period)
    return height_to_normal(a * strength, 1.0)


def plaid(h, w, colA, colB, colC, check=64, stripe=6, fuzz=0.06, seed=1):
    y, x = np.mgrid[0:h, 0:w]
    bx = ((x // check) % 2).astype(np.float32); by = ((y // check) % 2).astype(np.float32)
    A = np.asarray(colA, np.float32); B = np.asarray(colB, np.float32); Cc = np.asarray(colC, np.float32)
    # buffalo check: both dark = dark, one dark = mid (twill mix), none = light
    k = bx + by
    img = np.where((k == 2)[..., None], B, np.where((k == 1)[..., None], (A + B) * 0.5, A))
    # thin accent stripes
    sx = ((x % (check * 2)) < stripe) | ((y % (check * 2)) < stripe)
    img = np.where(sx[..., None], img * 0.6 + Cc * 0.4, img)
    # twill diagonal + wool fuzz
    tw = (((x + y) // 2) % 3 == 0).astype(np.float32)
    img = img * (0.93 + 0.07 * tw[..., None])
    n = fbm(h, w, 32, 3, seed=seed)
    img = img * (1 - fuzz + 2 * fuzz * n[..., None])
    return np.clip(img, 0, 1)


def rug(h, w, seed=3):
    """braided rag rug: rows (v) are rings of braid, u runs around the oval. Colours per ring."""
    rng = np.random.default_rng(seed)
    pal = [(0.42, 0.13, 0.1), (0.30, 0.22, 0.14), (0.52, 0.42, 0.28), (0.20, 0.26, 0.20), (0.36, 0.30, 0.32), (0.55, 0.30, 0.16), (0.22, 0.20, 0.26)]
    rings = 16
    img = np.zeros((h, w, 3), np.float32); hgt = np.zeros((h, w), np.float32)
    rh = h / rings
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    ri = np.floor(y / rh).astype(int)
    fy = (y / rh) - ri
    cols = [pal[rng.integers(0, len(pal))] for _ in range(rings)]
    cols2 = [pal[rng.integers(0, len(pal))] for _ in range(rings)]
    C1 = np.array(cols, np.float32)[ri]; C2 = np.array(cols2, np.float32)[ri]
    # three strands braid: chevrons along u
    ph = (x / (rh * 0.9) + (fy > 0.5) * 0.5) % 1.0
    strand = (np.floor(x / (rh * 0.9) * 1.5 + fy * 1.5) % 3)
    img = np.where((strand == 1)[..., None], C2, C1)
    bump = np.sin(fy * math.pi) * (0.6 + 0.4 * np.sin(ph * math.pi))
    img = img * (0.55 + 0.45 * bump[..., None])
    n = fbm(h, w, 24, 3, seed=seed + 1)
    img = img * (0.85 + 0.3 * n[..., None])
    hgt = bump * 0.8
    return np.clip(img, 0, 1), height_to_normal(hgt, 1.5)


def paper_bg(h, w, seed, base=(0.86, 0.80, 0.66), age=0.25):
    n = fbm(h, w, 5, 4, seed=seed); n2 = fbm(h, w, 40, 2, seed=seed + 1)
    img = np.asarray(base, np.float32) * (1 - age * 0.3 + age * 0.3 * n[..., None]) * (0.96 + 0.04 * n2[..., None])
    # foxing spots
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    for _ in range(int(6 * age * 4)):
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(2, 10)
        d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        img = img * (1 - 0.18 * np.clip(1 - d / r, 0, 1)[..., None])
    # darker edges
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    img = img * (0.8 + 0.2 * np.clip(e / 12, 0, 1))[..., None]
    return img


def scribble(draw, x0, y0, x1, y1, rng, ink=(40, 34, 60), line_h=14, slant=0.3, width=1):
    """handwriting-like lines of wiggles"""
    y = y0
    while y < y1 - line_h * 0.5:
        x = x0 + rng.uniform(0, 8)
        end = x1 - rng.uniform(0, 40)
        while x < end:
            wl = rng.uniform(12, 46)
            pts = []
            for k in range(int(wl / 2)):
                t = k * 2
                pts.append((x + t + slant * math.sin(t * 0.9), y + math.sin(t * 1.3 + rng.uniform(0, 1)) * line_h * 0.22 - (rng.uniform(0, line_h * 0.4) if rng.random() < 0.12 else 0)))
            if len(pts) > 1:
                draw.line(pts, fill=ink, width=width)
            x += wl + rng.uniform(5, 10)
        y += line_h


def letter(h, w, seed, lined=False):
    img = paper_bg(h, w, seed, base=(0.88, 0.84, 0.72) if not lined else (0.9, 0.9, 0.84))
    im = Image.fromarray((img * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    if lined:
        for yy in range(30, h, 16):
            d.line([(6, yy), (w - 6, yy)], fill=(150, 170, 200), width=1)
        d.line([(28, 0), (28, h)], fill=(200, 120, 120), width=1)
    scribble(d, 34 if lined else 18, 26, w - 14, h - 20, rng, line_h=16 if lined else 15, ink=(30, 30, 70) if seed % 2 else (60, 40, 30))
    # fold creases
    a = np.asarray(im).astype(np.float32) / 255
    for fy in (h // 3, 2 * h // 3):
        a[fy - 1:fy + 1] *= 0.86
    return a


def calendar(h, w, seed):
    img = paper_bg(h, w, seed, base=(0.92, 0.9, 0.84), age=0.15)
    im = Image.fromarray((img * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    # picture on top: a painted lake at dusk (simple bands)
    for yy in range(0, h // 2 - 10):
        t = yy / (h / 2)
        c = (int(200 - 80 * t), int(150 - 60 * t), int(120 + 20 * t))
        d.line([(10, yy + 10), (w - 10, yy + 10)], fill=c)
    for k in range(12):
        x = 10 + k * (w - 20) / 12
        d.polygon([(x, h // 2 - 30), (x + 8, h // 2 - 70 - (k % 3) * 12), (x + 16, h // 2 - 30)], fill=(30, 40, 35))
    d.rectangle([10, h // 2 - 30, w - 10, h // 2], fill=(60, 70, 90))
    # month grid
    gx0, gy0 = 14, h // 2 + 30
    cw, ch = (w - 28) / 7, (h - gy0 - 14) / 5
    d.rectangle([10, h // 2 + 6, w - 10, h // 2 + 24], fill=(150, 30, 30))
    for i in range(8):
        d.line([(gx0 + i * cw, gy0), (gx0 + i * cw, h - 14)], fill=(120, 110, 100))
    for j in range(6):
        d.line([(gx0, gy0 + j * ch), (w - 14, gy0 + j * ch)], fill=(120, 110, 100))
    rng = np.random.default_rng(seed)
    for k in range(9):  # crossed-off days
        i, j = int(rng.integers(0, 7)), int(rng.integers(0, 3))
        x, y = gx0 + i * cw, gy0 + j * ch
        d.line([(x + 3, y + 3), (x + cw - 3, y + ch - 3)], fill=(40, 40, 40), width=2)
    return np.asarray(im).astype(np.float32) / 255


def photo(src, h, w, seed, sepia=True):
    im = Image.open(src).convert('RGB')
    W0, H0 = im.size
    # equirectangular previews: crop a horizon band
    cw = int(W0 * 0.28); chh = int(cw * h / w)
    x0 = int(W0 * (0.2 + 0.5 * ((seed * 0.37) % 1))) % max(1, W0 - cw)
    y0 = max(0, int(H0 * 0.5 - chh * 0.55))
    im = im.crop((x0, y0, x0 + cw, y0 + chh)).resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    g = a @ np.array([0.3, 0.59, 0.11], np.float32)
    if sepia:
        a = np.stack([g * 1.07 + 0.05, g * 0.93 + 0.03, g * 0.72], -1)
    else:
        a = a * 0.75 + g[..., None] * 0.25
        a = a * np.array([1.05, 0.98, 0.85])
    # fade, vignette, grain, white border
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 1 - 0.45 * (((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 2.2)
    a = (a * 0.8 + 0.12) * v[..., None]
    a = a + (np.random.default_rng(seed).random((h, w, 1)) - 0.5) * 0.06
    b = 8
    out = np.ones((h, w, 3), np.float32) * np.array([0.9, 0.87, 0.78])
    out[b:h - b, b:w - b] = a[b:h - b, b:w - b]
    return np.clip(out, 0, 1)


def label(h, w, seed, kind):
    rng = np.random.default_rng(seed)
    pal = {'beans': ((0.75, 0.2, 0.15), (0.95, 0.85, 0.5)), 'coffee': ((0.15, 0.25, 0.45), (0.9, 0.8, 0.55)),
           'lard': ((0.85, 0.82, 0.7), (0.6, 0.15, 0.1)), 'tea': ((0.2, 0.4, 0.25), (0.85, 0.75, 0.45)),
           'milk': ((0.9, 0.9, 0.88), (0.2, 0.35, 0.6)), 'tobacco': ((0.55, 0.12, 0.1), (0.9, 0.78, 0.4)),
           'syrup': ((0.6, 0.35, 0.1), (0.95, 0.9, 0.75)), 'shells': ((0.85, 0.65, 0.15), (0.15, 0.15, 0.15))}[kind]
    a, b = pal
    img = np.ones((h, w, 3), np.float32) * np.asarray(a)
    im = Image.fromarray((img * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, h * 0.3, w, h * 0.7], fill=tuple(int(c * 255) for c in b))
    d.ellipse([w * 0.3, h * 0.33, w * 0.7, h * 0.67], fill=tuple(int(c * 200) for c in a))
    for k in range(3):
        y = h * (0.42 + 0.06 * k)
        d.line([(w * 0.08, y), (w * 0.26, y)], fill=(40, 30, 20), width=2)
        d.line([(w * 0.74, y), (w * 0.92, y)], fill=(40, 30, 20), width=2)
    arr = np.asarray(im).astype(np.float32) / 255
    n = fbm(h, w, 8, 3, seed=seed)
    arr = arr * (0.82 + 0.25 * n[..., None])  # worn, rusty
    return arr


def cloth_atlas():
    A = Atlas(2048)
    wool = load(tex_path('poly_wool_herringbone', 'diff', '1k'), 512)
    woolg = wool.mean(2, keepdims=True)
    wn = load(tex_path('poly_wool_herringbone', 'nor', '1k'), 512)
    # buffalo check blanket (red/black) and green mackinaw: wool texture as the fibre detail
    det = (woolg / woolg.mean()) ** 0.7
    A.put('blanket_check', 0, 0, plaid(512, 512, (0.55, 0.07, 0.06), (0.05, 0.04, 0.04), (0.4, 0.05, 0.05), check=64, stripe=0) * det, wn)
    A.put('mackinaw', 512, 0, plaid(512, 512, (0.18, 0.28, 0.17), (0.05, 0.06, 0.05), (0.6, 0.5, 0.2), check=48, stripe=4) * det, wn)
    # army blanket: grey wool, two dark bands near one end (v)
    g = np.ones((512, 512, 3), np.float32) * np.array([0.36, 0.34, 0.3]) * det
    g[40:64] *= 0.45; g[80:92] *= 0.45
    A.put('blanket_grey', 1024, 0, g, wn)
    # cream wool with a red stripe (pillow / second blanket)
    cr = np.ones((512, 512, 3), np.float32) * np.array([0.78, 0.72, 0.6]) * det
    cr[200:240] = cr[200:240] * np.array([0.7, 0.15, 0.12]) / 0.75
    A.put('blanket_cream', 1536, 0, cr, wn)
    # gingham (curtains, tablecloth)
    gp = tex_path('fabric_pattern_07', 'diff', '1k')
    gim = load(gp, 512)
    A.put('gingham', 0, 512, gim, load(tex_path('fabric_pattern_07', 'nor', '1k'), 512))
    # caban wool (coat body, toque), tinted dark navy / brown
    cab = load(tex_path('caban', 'diff', '1k'), 512)
    cg = cab.mean(2, keepdims=True) / cab.mean()
    A.put('wool_navy', 512, 512, np.clip(cg * np.array([0.12, 0.14, 0.2]), 0, 1), load(tex_path('caban', 'nor', '1k'), 512))
    A.put('wool_brown', 1024, 512, np.clip(cg * np.array([0.32, 0.22, 0.14]), 0, 1), load(tex_path('caban', 'nor', '1k'), 512))
    # rag rug 1024x512
    rimg, rn = rug(512, 1024)
    A.put('rug', 0, 1024, rimg, rn)
    # ticking (mattress / pillow): cream with blue pinstripes
    t = np.ones((256, 256, 3), np.float32) * np.array([0.82, 0.8, 0.72])
    for x in range(0, 256, 16):
        t[:, x:x + 3] = np.array([0.22, 0.28, 0.45])
    t *= (0.9 + 0.15 * fbm(256, 256, 16, 2, seed=4))[..., None]
    A.put('ticking', 1024, 1024, t, weave_normal(256, 256))
    # canvas (packs, tarp): olive duck
    cv = np.ones((256, 256, 3), np.float32) * np.array([0.4, 0.38, 0.26]) * (0.8 + 0.35 * fbm(256, 256, 8, 4, seed=8))[..., None]
    A.put('canvas', 1280, 1024, cv, weave_normal(256, 256, 3, 0.5))
    # leather (straps, snowshoe bindings, sheath) and rawhide (lacing)
    le = np.ones((256, 256, 3), np.float32) * np.array([0.3, 0.17, 0.09]) * (0.75 + 0.45 * fbm(256, 256, 12, 4, seed=12))[..., None]
    A.put('leather', 1536, 1024, le, height_to_normal(fbm(256, 256, 30, 3, seed=13), 2))
    rh = np.ones((256, 256, 3), np.float32) * np.array([0.72, 0.6, 0.42]) * (0.8 + 0.3 * fbm(256, 256, 10, 4, seed=14))[..., None]
    A.put('rawhide', 1792, 1024, rh, None)
    # fur (pelts on stretchers, the hat): beaver brown / marten
    fu = fbm(256, 256, 60, 3, seed=15)
    fur = np.stack([0.32 + 0.2 * fu, 0.2 + 0.13 * fu, 0.1 + 0.07 * fu], -1)
    A.put('fur', 1024, 1280, fur, height_to_normal(fu, 4))
    pelt = np.ones((256, 256, 3), np.float32) * np.array([0.78, 0.68, 0.5]) * (0.8 + 0.3 * fbm(256, 256, 6, 4, seed=16))[..., None]
    A.put('pelt_skin', 1280, 1280, pelt, None)
    # papers: two letters, lined notebook page, calendar
    A.put('letter_a', 1536, 1280, letter(320, 256, 21), None)
    A.put('letter_b', 1792, 1280, letter(320, 256, 22), None)
    A.put('notebook', 1024, 1600, letter(320, 256, 23, lined=True), None)
    A.put('calendar', 1280, 1600, calendar(384, 256, 31), None)
    # photographs from Poly Haven HDRI previews (CC0): lakes and bush, sepia and faded colour
    import glob
    srcs = sorted(glob.glob(os.path.join(DL, 'photos', '*.jpg')) + glob.glob(os.path.join(DL, 'photos', '*.png')))
    px = [(0, 1536, 256, 192), (256, 1536, 256, 192), (512, 1536, 256, 192), (768, 1536, 192, 256), (0, 1728, 256, 192), (256, 1728, 256, 192), (512, 1728, 192, 256), (768, 1792, 256, 192)]
    for i, (x, y, w, h) in enumerate(px):
        if srcs:
            A.put(f'photo_{i}', x, y, photo(srcs[i % len(srcs)], h, w, i + 1, sepia=(i % 3 != 2)), None)
    # tin and jar labels
    for i, k in enumerate(['beans', 'coffee', 'lard', 'tea', 'milk', 'tobacco', 'syrup', 'shells']):
        A.put(f'label_{k}', 1536 + (i % 4) * 128, 1600 + (i // 4) * 96, label(96, 128, 40 + i, k), None)
    # flat colours (small swatches): rope, wax, wick, enamel...
    sw = {'rope': (0.55, 0.45, 0.3), 'wick': (0.15, 0.12, 0.1), 'enamel_white': (0.86, 0.86, 0.82), 'enamel_blue': (0.18, 0.28, 0.5),
          'enamel_red': (0.6, 0.12, 0.1), 'paper_brown': (0.55, 0.42, 0.28), 'black': (0.05, 0.05, 0.05), 'red_paint': (0.5, 0.08, 0.06),
          'jar_glass': (0.55, 0.62, 0.55), 'preserve_red': (0.35, 0.05, 0.06), 'preserve_gold': (0.6, 0.38, 0.08), 'beans_dry': (0.55, 0.42, 0.3),
          'flour': (0.9, 0.88, 0.82), 'wax': (0.85, 0.8, 0.65), 'thermo_red': (0.75, 0.05, 0.04), 'tin': (0.6, 0.6, 0.58)}
    for i, (k, c) in enumerate(sw.items()):
        x = 1536 + (i % 8) * 64; y = 1808 + (i // 8) * 64
        sw_img = np.ones((64, 64, 3), np.float32) * np.asarray(c) * (0.9 + 0.15 * fbm(64, 64, 4, 3, seed=i)[..., None])
        A.put(f'sw_{k}', x, y, sw_img, None)
    out = painterly(A.img, r=2, amount=0.45, sat=1.04, contrast=1.0)
    save(out, 'cloth_d.jpg', 90)
    save(A.nrm * 0.5 + 0.5, 'cloth_n.jpg', 92)
    return A.rects


# ---------------------------------------------------------------------------------------------- props atlas
def gltf_images(gpath):
    g = json.load(open(gpath))
    base = os.path.dirname(gpath)
    imgs = [os.path.join(base, im['uri']) for im in g.get('images', [])]
    tex = g.get('textures', [])
    out = {}
    for m in g.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        def img_of(info):
            if not info:
                return None
            t = tex[info['index']]
            return imgs[t['source']]
        out[m['name']] = {
            'diff': img_of(pbr.get('baseColorTexture')), 'arm': img_of(pbr.get('metallicRoughnessTexture')),
            'nor': img_of(m.get('normalTexture')), 'occ': img_of(m.get('occlusionTexture')),
            'factor': pbr.get('baseColorFactor', [1, 1, 1, 1]), 'rough': pbr.get('roughnessFactor', 1), 'metal': pbr.get('metallicFactor', 1),
            'blend': m.get('alphaMode', 'OPAQUE'),
        }
    return out


# atlas size (px) per prop material; glass/blended materials are skipped (the build gives them the glass material)
PROPS = {
    'Rockingchair_01': 512, 'Lantern_01': 512, 'vintage_oil_lamp': 512, 'bolt_action_rifle_7_62': 512, 'rubber_boots': 256,
    'wooden_bucket_01': 256, 'wooden_bucket_02': 256, 'pot_enamel_01': 256, 'brass_pot_01': 128, 'brass_pan_01': 128,
    'jug_01': 128, 'metal_jug': 128, 'wooden_bowl_01': 128, 'wooden_spoon': 64, 'wooden_cutting_board': 128, 'wicker_basket_01': 256,
    'can_rusted': 128, 'oil_tin': 128, 'fishermans_hat': 128, 'garden_gloves_01': 128, 'binoculars': 128, 'hatchet': 128,
    'wooden_axe': 128, 'handsaw_wood': 128, 'mantel_clock_01': 256, 'hanging_picture_frame_01': 256, 'hanging_picture_frame_02': 256,
    'standing_picture_frame_01': 128, 'postcard_set_01': 256, 'round_spectacles': 64, 'pocket_watch': 64, 'vintage_suitcase': 256,
    'ammo_box': 128, 'wooden_crate_01': 256, 'mousetrap': 64, 'modified_thermos': 128, 'wooden_broom': 256, 'stone_fire_pit': 256,
    'metal_jerrycan': 128, 'rusted_spade_01': 128, 'wooden_ladder': 256, 'rock_moss_set_01': 512, 'watering_can_metal_01': 128,
    'Barrel_01': 256, 'dead_tree_trunk': 256, 'wooden_stool_02': 128, 'wooden_candlestick': 64, 'tree_stump_01': 256,
}
SKIP_MATS = ('glass', 'flame', 'artwork')


def props_atlas(size=2048):
    import glob
    items = []
    for pid, px in PROPS.items():
        g = glob.glob(os.path.join(DL, 'models', pid, '*.gltf'))
        if not g:
            print('missing prop', pid); continue
        mats = gltf_images(g[0])
        for mname, m in mats.items():
            if any(s in mname.lower() for s in SKIP_MATS) or m['blend'] == 'BLEND':
                continue
            if not m['diff']:
                continue
            sz = px
            if pid == 'bolt_action_rifle_7_62' and 'acces' in mname:
                sz = 256
            if pid == 'rubber_boots' and 'dirty' not in mname:
                continue
            items.append((pid, mname, sz, m))
    items.sort(key=lambda t: -t[2])
    # shelf packing in power-of-two cells (cells never straddle a mip boundary of their own size)
    D = np.zeros((size, size, 3), np.float32); N = np.zeros((size, size, 3), np.float32); N[..., 2] = 1
    O = np.ones((size, size, 3), np.float32)
    rects = {}
    x = y = 0; row_h = 0
    pad = 4
    for pid, mname, sz, m in items:
        if x + sz > size:
            x = 0; y += row_h; row_h = 0
        if y + sz > size:
            print('ATLAS FULL at', pid, mname); break
        inner = sz - 2 * pad
        d = load(m['diff'], inner)
        f = np.asarray(m['factor'][:3], np.float32)
        d = d * f
        if m['arm']:
            arm = load(m['arm'], inner)
            occ = arm[..., 0]
            if m['occ'] and m['occ'] != m['arm']:
                occ = load(m['occ'], inner)[..., 0]
            d = d * (0.45 + 0.55 * occ[..., None])
            rough = np.clip(arm[..., 1] * m['rough'], 0.04, 1); metal = np.clip(arm[..., 2] * m['metal'], 0, 1)
        else:
            rough = np.full((inner, inner), m['rough'], np.float32); metal = np.full((inner, inner), 0.0 if m['metal'] == 1 and not m['arm'] else m['metal'], np.float32)
        nn = load(m['nor'], inner) if m['nor'] else np.dstack([np.full((inner, inner), 0.5), np.full((inner, inner), 0.5), np.ones((inner, inner))]).astype(np.float32)
        d = painterly(d, r=2 if sz >= 256 else 1, amount=0.55, sat=1.06)
        orm = np.stack([np.ones_like(rough), rough, metal], -1)
        def blit(dst, src):
            # edge-extend padding so mips don't bleed
            e = np.pad(src, ((pad, pad), (pad, pad), (0, 0)), mode='edge')
            dst[y:y + sz, x:x + sz] = e
        blit(D, d); blit(N, nn); blit(O, orm)
        S = float(size)
        # uv rect of the inner area, v up
        rects[f'{pid}/{mname}'] = [(x + pad) / S, 1 - (y + pad + inner) / S, (x + pad + inner) / S, 1 - (y + pad) / S]
        x += sz; row_h = max(row_h, sz)
    print('props atlas used rows to', y + row_h, 'of', size)
    save(D, 'props_d.jpg', 90); save(N, 'props_n.jpg', 92); save(O, 'props_orm.jpg', 90)
    return rects


# ---------------------------------------------------------------------------------------------- main
def main():
    which = set(sys.argv[1:])
    def want(k):
        return not which or k in which
    if want('pbr'):
        pbr_set('wood', 'rough_wood', size=2048, nsize=1024, r=3, amount=0.65, ao=0.5, dres='2k', target=0.56)
        pbr_set('floor', 'weathered_planks', r=3, amount=0.6, ao=0.7, target=0.44)
        pbr_set('chink', 'white_rough_plaster', size=1024, nsize=512, r=3, amount=0.7, tint=(0.86, 0.82, 0.74), ao=0.6, target=0.62)
        pbr_set('stone', 'stacked_stone_wall', r=3, amount=0.6, ao=0.7, sat=0.75, target=0.5)
        pbr_set('metal', 'rusty_metal_02', size=1024, nsize=512, r=2, amount=0.5, ao=0.5, target=0.5)
        pbr_set('bark', 'pine_bark', r=3, amount=0.6, ao=0.6, target=0.42)
        pbr_set('chips', 'wood_chips', size=1024, nsize=512, r=2, amount=0.5, ao=0.7)
        pbr_set('mossrock', 'mossy_rock', size=1024, nsize=512, r=3, amount=0.6, ao=0.6)
    if want('endgrain'):
        endgrain()
    meta_p = os.path.join(OUT, 'atlas.json')
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    if want('cloth'):
        meta['cloth'] = cloth_atlas()
    if want('props'):
        meta['props'] = props_atlas()
    json.dump(meta, open(meta_p, 'w'), indent=0)
    print('ok', OUT)


if __name__ == '__main__':
    main()
