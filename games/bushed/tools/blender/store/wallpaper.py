#!/usr/bin/env python3
"""r12-shop: two real wallpapers for Pruneau's house (Cooper Hewitt, Smithsonian Design Museum, CC0):
  * shop   - Sidewall, 1905-1915, S.A. Maxwell & Co., Chicago (1979-91-1317): cream stripes, rose bouquets in gilt scrolls
  * kitchen - Sidewall, ca. 1915, S.A. Maxwell & Co. (1992-157-6): rose sprigs on a dotted ground with grey stripes
The museum scan of each roll sample is cropped inside its selvedges, the pattern repeat found by autocorrelation (both
axes), one repeat cut out and its edges cross-faded so it tiles, then aged the way paper on a shop wall ages: yellowed
and faded by the sun, a little grime low-frequency, two faint water stains, the roll seams. Writes
public/assets/textures/store_hd/wallpaper_{shop,kitchen}_diff.jpg (+ a soft paper normal map) and prints the real
repeat size in metres (the house.py materials use it).
  python3 -I tools/blender/store/wallpaper.py <dir with full_12.jpg full_14.jpg>"""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'assets', 'textures', 'store_hd')
JOBS = {
    # name: (file, crop fraction x0, x1 of the printed width, roll print width in metres)
    'shop': ('full_12.jpg', 0.045, 0.925, 0.457),
    'kitchen': ('full_14.jpg', 0.03, 0.915, 0.457),
}


def period(g, axis, lo, hi):
    """best repeat (pixels) of a greyscale array along an axis, between lo and hi"""
    g = g - g.mean()
    best, bp = -1e9, lo
    n = g.shape[axis]
    for p in range(lo, hi):
        if axis == 0:
            a, b = g[:n - p], g[p:]
        else:
            a, b = g[:, :n - p], g[:, p:]
        c = (a * b).mean() / (a.std() * b.std() + 1e-6)
        if c > best:
            best, bp = c, p
    return bp, best


def fbm(h, w, scale, seed, oct=4):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp = 1.0
    for o in range(oct):
        s = max(2, int(scale * 2 ** o))
        n = rng.random((s + 1, s + 1))
        n[-1, :] = n[0, :]; n[:, -1] = n[:, 0]
        im = Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(im, np.float32) / 255 * amp
        amp *= 0.5
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


info = {}
for name, (f, x0, x1, roll_w) in JOBS.items():
    im = Image.open(os.path.join(SRC, f)).convert('RGB')
    W, H = im.size
    a = np.asarray(im, np.float32) / 255
    cx0, cx1 = int(W * x0), int(W * x1)
    cy0, cy1 = int(H * 0.04), int(H * 0.96)
    reg = a[cy0:cy1, cx0:cx1]
    g = reg.mean(axis=2)
    ppm = (cx1 - cx0) / roll_w  # pixels per metre of paper
    px, cxs = period(g, 1, int(g.shape[1] * 0.3), int(g.shape[1] * 0.95))
    py, cys = period(g, 0, int(g.shape[0] * 0.15), int(g.shape[0] * 0.6))
    # one repeat from the middle of the sample, plus a margin to cross-fade
    m = int(min(px, py) * 0.08)
    ty = (g.shape[0] - py - m) // 2
    tx = max(0, (g.shape[1] - px - m) // 2)
    tile = reg[ty:ty + py + m, tx:tx + px + m].copy()
    # cross-fade the overlap so the tile wraps
    for k in range(m):
        t = (k + 0.5) / m
        tile[:, k] = tile[:, k] * t + tile[:, px + k] * (1 - t)
        tile[k, :] = tile[k, :] * t + tile[py + k, :] * (1 - t)
    tile = tile[:py, :px]
    # to a square power-of-two texture covering a whole number of repeats close to 1 m
    nx = max(1, round(1.0 / (px / ppm)))
    ny = max(1, round(1.0 / (py / ppm)))
    big = np.tile(tile, (ny, nx, 1))
    size_m = (nx * px / ppm, ny * py / ppm)
    N = 2048
    img = Image.fromarray((np.clip(big, 0, 1) * 255).astype(np.uint8)).resize((N, N), Image.LANCZOS)
    c = np.asarray(img, np.float32) / 255
    # ageing: sun-yellowed and faded, low-frequency grime, a couple of tide-line water stains, the roll seams
    lum = c.mean(axis=2, keepdims=True)
    c = c * 0.78 + lum * 0.22
    c = c * np.array([1.0, 0.95, 0.82]) + np.array([0.03, 0.02, 0.0])
    grime = fbm(N, N, 3, 11 + len(name))[..., None]
    c = c * (0.86 + 0.14 * grime)
    for s, (sx, sy, r) in enumerate([(0.3, 0.12, 0.16), (0.78, 0.6, 0.11)]):
        yy, xx = np.mgrid[0:N, 0:N] / N
        d = np.sqrt((xx - sx) ** 2 + ((yy - sy) * 0.8) ** 2) / r
        wob = fbm(N, N, 6, 40 + s) * 0.35
        ring = np.exp(-((d + wob - 1.0) / 0.09) ** 2) * 0.05 + np.clip(1 - (d + wob), 0, 1) * 0.025  # faint: the tile repeats every metre
        c = c * (1 - ring[..., None] * np.array([0.25, 0.45, 0.85]))
    seam_px = N * roll_w / size_m[0]
    x = seam_px * 0.5
    while x < N:
        xi = int(x)
        c[:, max(0, xi - 1):xi + 1] *= 0.93
        x += seam_px
    c = np.clip(c, 0, 1)
    Image.fromarray((c * 255).astype(np.uint8)).save(os.path.join(OUT, f'wallpaper_{name}_diff.jpg'), quality=90)
    # paper normal: fine fibre noise and the slight emboss of the ink
    hgt = np.asarray(Image.fromarray((c.mean(axis=2) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    hgt = hgt * 0.6 + fbm(N, N, 64, 7, 2) * 0.4
    gy, gx = np.gradient(hgt)
    nrm = np.dstack([-gx * 6, -gy * 6, np.ones_like(hgt)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, f'wallpaper_{name}_nor.jpg'), quality=90)
    info[name] = {'repeat_px': [px, py], 'corr': [round(float(cxs), 3), round(float(cys), 3)], 'tile_m': [round(float(size_m[0]), 4), round(float(size_m[1]), 4)], 'ppm': round(float(ppm), 1)}
    print(name, json.dumps(info[name]))
json.dump(info, open(os.path.join(OUT, 'wallpaper.json'), 'w'), indent=1)
