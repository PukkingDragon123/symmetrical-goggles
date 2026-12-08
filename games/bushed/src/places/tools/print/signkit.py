"""BUSHED r10-posters: signs the way they are really made, on real scanned surfaces (ambientCG, CC0).

Nothing is drawn freehand: the lettering is set in OFL type (printkit.Panel) and the surface under and around it is
a real scan. What we add is what time does to a sign, driven by real scans too:

  painted(...)   one-shot paint on planks: the planks are the PaintedWood008A scan (grain, knots, brush marks),
                 the paint wears through to bare grey wood where the real worn paint of PaintedWood009B wore through,
                 grime and rain runs from the SurfaceImperfections scans
  routed(...)    a stained board with the letters routed in and painted (park and reserve signs): stained
                 PaintedWood007C, the groove's walls shaded from the letter mask
  burned(...)    letters burned into raw wood (PaintedWood007C)
  enamel(...)    porcelain enamel on steel: flat fired colour with a faint orange peel, chipped where the real chips
                 of the PaintedMetal010 scan are (black ring, then rust), more at the edges and round the screw holes
  cardboard      flyer(..., paper='Cardboard004') in bake_posters.py: marker on a real cardboard scan

Every function returns an RGBA PIL image.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from printkit import Panel, rgb
import paperkit as PK


def _a(im): return np.asarray(im.convert('RGB'), np.float32) / 255
def _im(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
def _c(c): return np.array(rgb(c), np.float32) / 255


def _sat(s):
    mx, mn = s.max(-1), s.min(-1)
    return (mx - mn) / np.maximum(mx, 1e-3)


def _mask(W, H, draw):
    """a white-on-black lettering mask from a Panel draw callback (P, W, H, ink) -> float HxW"""
    P = Panel(W, H, 0x000000)
    draw(P, W, H, 0xffffff)
    return np.asarray(P.image().convert('L'), np.float32) / 255


def _edge(W, H, ppm, reach_m):
    """1 at the board's edges falling to 0 at reach_m in"""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)) / ppm
    return np.clip(1 - d / reach_m, 0, 1)


def _grime(a, W, H, ppm, grime, seed, runs=0.0):
    rnd = np.random.default_rng(seed)
    if grime:
        g = PK.tile(PK._opacity('SurfaceImperfections003')[..., None], W, H, min(1.0, ppm / 900), int(rnd.integers(0, 700)), int(rnd.integers(0, 700)))[..., 0]
        a = a * (1 - np.clip(g, 0, 1) * grime * 0.45)[..., None]
        # dirt settles on the bottom edge
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        a = a * (1 - grime * 0.22 * np.clip((yy - 0.6) / 0.4, 0, 1) ** 2)
    if runs:
        s = PK.tile(PK._lum(PK._scan('SurfaceImperfections003'))[..., None], W, H, min(1.0, ppm / 700), int(rnd.integers(0, 500)), 0)[..., 0]
        s = np.clip((s - 0.18) * 2.2, 0, 1)
        top = np.linspace(1.0, 0.4, H, dtype=np.float32)[:, None]
        a = a * (1 - s * runs * 0.3 * top)[..., None]
    return a


def _wood(W, H, ppm, scan, tile_m, seed):
    """a real plank scan tiled at its true scale (the 1K scan covers about tile_m metres)"""
    return PK.stock(scan, W, H, min(2.0, ppm * tile_m / 1024), seed * 131 % 1024, seed * 71 % 1024)


def painted(W, H, ppm, ground, draw, seed=1, wear=0.2, grime=0.3, fade=0.0, runs=0.0, grain=1.5, planks=0.0, bare=0x8e877b):
    """one-shot sign paint on planks. draw(P, W, H) sets the type on a Panel whose ground is the paint colour.
    wear 0..1: how far the paint has worn through to bare wood (the real wear of PaintedWood009B); planks: the
    board width in metres (seams drawn between them; 0 = one panel)."""
    P = Panel(W, H, ground)
    draw(P, W, H)
    flat = _a(P.image())
    wood = _wood(W, H, ppm, 'PaintedWood008A', 1.2, seed)
    L = PK._lum(wood); L = L / max(1e-3, L.mean())
    a = flat * np.clip(1 + (L - 1) * grain, 0.55, 1.35)[..., None]
    if planks:
        n = max(1, int(round(H / (planks * ppm))))
        for i in range(1, n):
            y = int(H * i / n)
            t = max(1, int(ppm * 0.004))
            a[max(0, y - t):y] *= 0.55
            a[y:min(H, y + t)] *= 1.08
    if wear:
        w9 = PK.stock('PaintedWood009B', W, H, min(2.0, ppm * 1.0 / 1024), seed * 97 % 1024, seed * 41 % 1024)
        t = 0.13 + 0.14 * wear
        m = np.clip((t - _sat(w9)) / 0.05, 0, 1)
        bw = _c(bare) * np.clip(1 + (PK._lum(w9) / max(1e-3, PK._lum(w9).mean()) - 1) * 1.6, 0.5, 1.4)[..., None]
        a = a * (1 - m[..., None]) + bw * m[..., None]
    if fade:  # sun-chalked paint
        a = a * (1 - fade) + np.array([0.86, 0.84, 0.79], np.float32) * fade * (0.6 + 0.4 * a)
    a = _grime(a, W, H, ppm, grime, seed, runs)
    return _im(a)


def routed(W, H, ppm, stain, ink, draw, seed=1, grime=0.2, depth=1.0):
    """a stained board with routed, painted letters. draw(P, W, H, ink) sets the letters (white on black for the mask)."""
    wood = _wood(W, H, ppm, 'PaintedWood007C', 1.0, seed)
    L = PK._lum(wood); L = L / max(1e-3, L.mean())
    st = _c(stain)
    a = st * np.clip(1 + (L - 1) * 2.2, 0.45, 1.6)[..., None]
    M = _mask(W, H, draw)
    # the groove: walls in shadow along the top-left (light from above), the floor painted
    d = max(1, int(round(ppm * 0.004 * depth)))
    sh = np.zeros_like(M); sh[d:, d:] = M[:-d, :-d]
    wall = np.clip(M - sh, 0, 1)
    paint = _c(ink) * np.clip(1 + (L - 1) * 0.6, 0.8, 1.15)[..., None]
    a = a * (1 - M[..., None]) + paint * M[..., None]
    a = a * (1 - 0.55 * wall[..., None])
    # a lit lip on the bottom-right edge of each letter
    lip = np.zeros_like(M); lip[:-d, :-d] = M[d:, d:]
    lip = np.clip(lip - M, 0, 1)
    a = a + 0.12 * lip[..., None]
    a = _grime(a, W, H, ppm, grime, seed)
    return _im(a)


def burned(W, H, ppm, draw, seed=1, grime=0.3):
    """letters burned into a raw board with a hot iron"""
    wood = _wood(W, H, ppm, 'PaintedWood007C', 1.0, seed)
    L = PK._lum(wood); L = L / max(1e-3, L.mean())
    a = _c(0xa8865e) * np.clip(1 + (L - 1) * 2.0, 0.5, 1.5)[..., None]
    M = _mask(W, H, draw)
    halo = np.asarray(Image.fromarray((M * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(ppm * 0.004)), np.float32) / 255
    a = a * (1 - 0.45 * halo[..., None]) * (1 - 0.82 * M[..., None]) + _c(0x1c120c) * (0.6 * M[..., None]) * L[..., None] * 0.3
    a = _grime(a, W, H, ppm, grime, seed)
    return _im(a)


def enamel(W, H, ppm, ground, draw, seed=1, chips=0.4, grime=0.15, holes=True, fade=0.0):
    """porcelain enamel on steel. draw(P, W, H) sets the fired colours and letters on a Panel."""
    P = Panel(W, H, ground)
    draw(P, W, H)
    a = _a(P.image())
    if fade: a = a * (1 - fade) + np.array([0.9, 0.9, 0.88], np.float32) * fade
    # orange peel: the enamel's faint ripple, from the real painted-metal scan, very low
    m12 = PK.stock('PaintedMetal012', W, H, min(2.0, ppm * 0.6 / 1024), seed * 53 % 1024, seed * 29 % 1024)
    Lp = PK._lum(m12); Lp = Lp / max(1e-3, np.median(Lp))
    a = a * np.clip(1 + (Lp - 1) * 0.08, 0.9, 1.05)[..., None]
    # chips where the real scan's enamel is chipped, more at the edges
    s = PK.stock('PaintedMetal010', W, H, min(2.0, ppm * 0.4 / 1024), seed * 137 % 1024, seed * 61 % 1024)
    s = np.asarray(Image.fromarray((s * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(0.6, ppm * 0.0006))), np.float32) / 255
    Ls = PK._lum(s)
    e = _edge(W, H, ppm, 0.03)
    chip = np.clip((0.62 - Ls) / 0.1, 0, 1)                    # the scan's own chips, whole
    m = chip * np.clip(e * (1.2 + chips) - 0.25, 0, 1)        # knocked off along the edges
    m = np.maximum(m, np.clip((0.2 + 0.12 * chips - Ls) / 0.06, 0, 1))  # and the odd stone strike in the field
    t = 0.62
    if holes:
        r = max(3, int(ppm * 0.006))
        hm = np.zeros((H, W), np.float32)
        y, x = np.mgrid[0:H, 0:W]
        for hx, hy in [(0.03, 0.08), (0.97, 0.08), (0.03, 0.92), (0.97, 0.92)] if W > H * 1.6 else [(0.08, 0.06), (0.92, 0.06), (0.08, 0.94), (0.92, 0.94)]:
            cx, cy = hx * W, hy * H
            dd = np.hypot(x - cx, y - cy)
            hm = np.maximum(hm, np.clip(1 - dd / (r * 2.6), 0, 1))
        m = np.maximum(m, chip * np.clip(hm * 2.5, 0, 1))
    ring = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    a = a * (1 - ring[..., None]) + np.array([0.07, 0.07, 0.08], np.float32) * ring[..., None]
    a = a * (1 - m[..., None]) + s * m[..., None]
    a = _grime(a, W, H, ppm, grime, seed)
    out = _im(a)
    if holes:
        d = ImageDraw.Draw(out)
        r = max(2, int(ppm * 0.005))
        for hx, hy in [(0.03, 0.08), (0.97, 0.08), (0.03, 0.92), (0.97, 0.92)] if W > H * 1.6 else [(0.08, 0.06), (0.92, 0.06), (0.08, 0.94), (0.92, 0.94)]:
            cx, cy = hx * W, hy * H
            d.ellipse((cx - r * 1.5, cy - r * 1.5, cx + r * 1.5, cy + r * 1.5), fill=(96, 92, 86, 255))
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(150, 146, 138, 255))
            d.line((cx - r * 0.8, cy, cx + r * 0.8, cy), fill=(60, 58, 54, 255), width=max(1, r // 3))
    return out
