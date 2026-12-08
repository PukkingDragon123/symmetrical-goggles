"""A small pixel painter for 32 x 32 item icons in Mojang's item style (examples/src/winterworks_icons32.py).

It does what an item artist does by hand, step by step, so each icon is a short, readable recipe:

1. silhouette: parts are built from exact pixel shapes (polygons, ellipses, tapered strokes, hand grids), each
   pixel either in or out (no anti-aliasing);
2. flat colours: each part has one material ramp, six tones dark -> light with hue shift (shadows cooler and more
   saturated, highlights warmer): 0 is its outline, 1-4 its shading, 5 its highlight;
3. ramp shading: one light from the top left. A part's form (`dome`, `slab`, `tube` along a stroke, `flat`, or hand
   facets) gives each pixel a normal and the light picks one of tones 1-4. Forms are lit, never pillow-shaded;
4. clean-up: a lone pixel of a shading tone inside a part takes its neighbours' tone (no single-pixel speckle);
5. material marks: deliberate tone changes laid on top (grain, seams, scales, fur locks, rings), drawn as shapes or
   as small clusters on a fixed staggered grid, never per-pixel noise or random dithering;
6. outline: the silhouette's own edge pixels take the part's darkest tone, a lighter one where the light hits the
   top-left edge; a part lying over another is edged in its outline tone where they meet;
7. highlights: crisp specular pixels placed by hand on metal, gems and glass.

Everything is deterministic: no random numbers anywhere.
"""
from __future__ import annotations

import colorsys
import math

import numpy as np
from PIL import Image

N = 32
_YY, _XX = np.mgrid[0:N, 0:N]
CX, CY = _XX + 0.5, _YY + 0.5           # pixel centres
_L = np.array([-0.62, -0.72, 0.62])
LIGHT = _L / np.linalg.norm(_L)         # from the top left, a little in front
FLAT = float(LIGHT[2])                  # the light on a face looking straight out


# ============================================================================================ colour
def hexrgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _srgb_to_lin(v):
    v = v / 255.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def _lin_to_srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055) * 255.0


def oklch(rgb):
    r, g, b = _srgb_to_lin(np.array(rgb, dtype=float))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return float(L), float(math.hypot(a, bb)), math.degrees(math.atan2(bb, a)) % 360


def from_oklch(L, C, H):
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bl = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    out = _lin_to_srgb(np.array([r, g, bl]))
    return tuple(int(round(v)) for v in out)


def _toward(h, target, amount):
    d = (target - h + 540) % 360 - 180
    step = max(-abs(d), min(abs(d), amount)) if d >= 0 else -min(abs(d), amount)
    return (h + step) % 360


def ramp(base: str, shift: float = 1.0, spread: float = 1.0, sat: float = 1.0, light: float = 0.0,
         outline: float = 1.0) -> list[tuple[int, int, int]]:
    """Six tones for a material, from its middle colour `base` (tone 3): 0 outline, 1-2 shadow, 3 base, 4 lit,
    5 highlight. Shadows turn toward blue-violet, highlights toward warm yellow (`shift` scales it), `spread` scales
    the light steps, `sat` the chroma, `light` lifts the whole ramp, `outline` how far down the outline goes."""
    L0, C0, H0 = oklch(hexrgb(base))
    L0 += light
    dl = [-0.33 * outline, -0.19, -0.095, 0.0, 0.085, 0.165]
    dc = [0.95, 1.08, 1.05, 1.0, 0.88, 0.62]
    dh = [-16, -11, -5, 0, 6, 11]
    out = []
    for i in range(6):
        L = min(0.97, max(0.16, L0 + dl[i] * spread))
        C = C0 * dc[i] * sat
        H = H0
        if C0 > 0.012:
            target = 280 if dh[i] < 0 else 95
            H = _toward(H0, target, abs(dh[i]) * shift)
        out.append(from_oklch(L, C, H))
    return out


def tones(*hexes) -> list[tuple[int, int, int]]:
    """A hand-picked ramp (six '#rrggbb', dark -> light: outline, 1-4, highlight)."""
    assert len(hexes) == 6, hexes
    return [hexrgb(h) for h in hexes]


def luma(c):
    r, g, b = c[:3]
    return 0.299 * r + 0.587 * g + 0.114 * b


EDGE_LUMA = 48      # an outline darker than this reads as black (tests: weapon_icons.dark_edges, limit 44)
_LIFTED = {}


def lift(rgb):
    """The same colour, lightened in OKLCH (hue and chroma kept) until its luma reaches EDGE_LUMA."""
    if luma(rgb) >= EDGE_LUMA:
        return rgb
    if rgb not in _LIFTED:
        L, C, H = oklch(rgb)
        out = rgb
        while luma(out) < EDGE_LUMA and L < 1:
            L += 0.005
            out = from_oklch(L, C, H)
        _LIFTED[rgb] = out
    return _LIFTED[rgb]


# ============================================================================================ shapes
class Shape:
    """A pixel mask, plus (for tubes) each pixel's surface normal across the stroke."""

    def __init__(self, mask, normal=None):
        self.mask = np.asarray(mask, dtype=bool)
        self.normal = normal

    def __or__(self, o):
        n = None
        if self.normal is not None or o.normal is not None:
            n = np.zeros((N, N, 3))
            n[..., 2] = 1
            if self.normal is not None:
                n[self.mask] = self.normal[self.mask]
            if o.normal is not None:
                n[o.mask] = o.normal[o.mask]
        return Shape(self.mask | o.mask, n)

    def __sub__(self, o):
        return Shape(self.mask & ~_m(o), self.normal)

    def __and__(self, o):
        return Shape(self.mask & _m(o), self.normal)

    def __invert__(self):
        return Shape(~self.mask)

    def shift(self, dx, dy):
        m = np.zeros_like(self.mask)
        ys, xs = np.nonzero(self.mask)
        ys, xs = ys + dy, xs + dx
        ok = (ys >= 0) & (ys < N) & (xs >= 0) & (xs < N)
        m[ys[ok], xs[ok]] = True
        nrm = None
        if self.normal is not None:
            nrm = np.zeros((N, N, 3))
            nrm[..., 2] = 1
            nrm[ys[ok], xs[ok]] = self.normal[ys[ok] - dy, xs[ok] - dx]
        return Shape(m, nrm)

    def grow(self, k=1):
        m = self.mask.copy()
        for _ in range(k):
            m = m | _neigh(m)
        return Shape(m)

    def shrink(self, k=1):
        m = self.mask.copy()
        for _ in range(k):
            m = m & ~_neigh(~m, outside=True)
        return Shape(m, self.normal)

    def edge(self):
        """Its own boundary pixels (4-neighbour)."""
        return Shape(self.mask & _neigh(~self.mask, outside=True))

    @property
    def count(self):
        return int(self.mask.sum())


def _m(s):
    return s.mask if isinstance(s, Shape) else np.asarray(s, dtype=bool)


def _neigh(m, outside=False):
    """Pixels with a 4-neighbour set in m (outside=True: the canvas border counts as set)."""
    p = np.pad(m, 1, constant_values=outside)
    return p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def empty():
    return Shape(np.zeros((N, N), dtype=bool))


def poly(*pts) -> Shape:
    """A polygon in pixel units ((0, 0) the top-left corner of the canvas); a pixel is in when its centre is."""
    if len(pts) == 1:
        pts = pts[0]
    inside = np.zeros((N, N), dtype=bool)
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if y1 == y2:
            continue
        cond = (CY >= min(y1, y2)) & (CY < max(y1, y2))
        xc = x1 + (CY - y1) * (x2 - x1) / (y2 - y1)
        inside ^= cond & (CX < xc)
    return Shape(inside)


def rect(x0, y0, x1, y1) -> Shape:
    """Pixels x0..x1, y0..y1 inclusive."""
    m = (_XX >= x0) & (_XX <= x1) & (_YY >= y0) & (_YY <= y1)
    return Shape(m)


def ellipse(cx, cy, rx, ry, angle=0.0) -> Shape:
    a = math.radians(angle)
    dx, dy = CX - cx, CY - cy
    u = dx * math.cos(a) + dy * math.sin(a)
    v = -dx * math.sin(a) + dy * math.cos(a)
    return Shape((u / rx) ** 2 + (v / ry) ** 2 <= 1.0)


def stroke(pts, radii, caps=True) -> Shape:
    """A tapered tube along a polyline: `radii` per point (or one number). Carries a normal across the tube, so
    a `tube` form lights it as a cylinder."""
    pts = [tuple(map(float, p)) for p in pts]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(pts)
    best = np.full((N, N), np.inf)
    off = np.zeros((N, N, 2))
    rad = np.ones((N, N))
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        vx, vy = x2 - x1, y2 - y1
        ll = vx * vx + vy * vy or 1e-9
        t = ((CX - x1) * vx + (CY - y1) * vy) / ll
        if not caps:
            t_raw = t
        t = np.clip(t, 0, 1)
        px, py = x1 + t * vx, y1 + t * vy
        dx, dy = CX - px, CY - py
        d = np.hypot(dx, dy)
        r = radii[i] + t * (radii[i + 1] - radii[i])
        score = d / np.maximum(r, 1e-6)
        if not caps:
            score = np.where((t_raw < 0) & (i == 0) | (t_raw > 1) & (i == len(pts) - 2), np.inf, score)
        better = score < best
        best = np.where(better, score, best)
        off[better] = np.stack([dx, dy], -1)[better]
        rad = np.where(better, r, rad)
    mask = best <= 1.0
    nx, ny = off[..., 0] / np.maximum(rad, 1e-6), off[..., 1] / np.maximum(rad, 1e-6)
    s2 = np.clip(nx * nx + ny * ny, 0, 1)
    nrm = np.stack([nx, ny, np.sqrt(1 - s2)], -1)
    nrm = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True)
    return Shape(mask, nrm)


def line(pts, width=1) -> Shape:
    """A pixel line (Bresenham) through points, `width` pixels thick (square brush)."""
    m = np.zeros((N, N), dtype=bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            for ox in range(width):
                for oy in range(width):
                    if 0 <= x0 + ox < N and 0 <= y0 + oy < N:
                        m[y0 + oy, x0 + ox] = True
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy
    return Shape(m)


def grid(rows, x0=0, y0=0, chars=None) -> Shape:
    """A hand-drawn mask: rows of characters, any non-'.' pixel set (or only `chars`)."""
    if isinstance(rows, str):
        rows = [r for r in rows.strip("\n").splitlines()]
    m = np.zeros((N, N), dtype=bool)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch not in ". " and (chars is None or ch in chars) and 0 <= x + x0 < N and 0 <= y + y0 < N:
                m[y + y0, x + x0] = True
    return Shape(m)


def pts(*xy) -> Shape:
    """Single pixels."""
    m = np.zeros((N, N), dtype=bool)
    for x, y in xy:
        if 0 <= x < N and 0 <= y < N:
            m[y, x] = True
    return Shape(m)


def mirror(s: Shape) -> Shape:
    m = s.mask[:, ::-1]
    nrm = None
    if s.normal is not None:
        nrm = s.normal[:, ::-1].copy()
        nrm[..., 0] *= -1
    return Shape(m, nrm)


def half_plane(x1, y1, x2, y2) -> Shape:
    """Pixels to the left of the directed line (x1, y1) -> (x2, y2) (y down)."""
    return Shape((x2 - x1) * (CY - y1) - (y2 - y1) * (CX - x1) < 0)


# ============================================================================================ the painter
def _dist_inside(mask):
    """Distance of each inside pixel to the nearest outside pixel centre (the canvas border is outside)."""
    out = ~np.pad(mask, 1, constant_values=False)
    oy, ox = np.nonzero(out)
    oy, ox = oy - 1, ox - 1
    iy, ix = np.nonzero(mask)
    d = np.zeros((N, N))
    if len(iy) == 0:
        return d
    dd = np.sqrt((iy[:, None] - oy[None, :]) ** 2 + (ix[:, None] - ox[None, :]) ** 2).min(axis=1)
    d[iy, ix] = dd
    return d


class Part:
    def __init__(self, name, shape, ramp_, form, z, opts):
        self.name, self.shape, self.ramp, self.form, self.z, self.o = name, shape, ramp_, form, z, opts


class Icon:
    """One icon: parts painted bottom to top, then marks, clean-up, outline and highlights (see the module doc)."""

    def __init__(self, name=""):
        self.name = name
        self.parts: list[Part] = []
        self.marks = []          # (part, mask, op, value)
        self.after = []          # (mask, rgb) painted last, over the outline
        self.keep = np.zeros((N, N), dtype=bool)     # pixels clean-up must leave alone

    # ---- building
    def part(self, name, shape: Shape, ramp_, form="dome", z=None, **opts):
        """form: 'dome' (rounded from its own silhouette; `height` its depth), 'slab' (flat top, `bevel` px rims),
        'tube' (a stroke's cylinder), 'flat' (one face; `face`=(nx, ny) to tilt it), 'facets' (`facets`=[(shape,
        tone)])."""
        self.parts.append(Part(name, shape, ramp_, form, len(self.parts) if z is None else z, opts))
        return self

    def tone(self, part, shape, delta):
        """Shift the tone of these pixels of `part` by delta (stays within 1-4; 'keep' protects them)."""
        self.marks.append((part, _m(shape), "add", delta))
        return self

    def set(self, part, shape, t, keep=False):
        """Set these pixels of `part` to tone t (0-5)."""
        self.marks.append((part, _m(shape), "set", t))
        if keep:
            self.keep |= _m(shape)
        return self

    def paint(self, shape, rgb, keep=True):
        """Paint pixels a fixed colour after the outline (highlights, eyes, glints)."""
        self.after.append((_m(shape), hexrgb(rgb) if isinstance(rgb, str) else tuple(rgb)))
        return self

    def hi(self, part, *xy):
        """Highlight pixels (tone 5) on a part, after the outline."""
        p = self._p(part)
        self.after.append((pts(*xy).mask, p.ramp[5]))
        return self

    def _p(self, name):
        for p in self.parts:
            if p.name == name:
                return p
        raise KeyError(f"{self.name}: no part {name!r}")

    # ---- rendering
    def _owner(self):
        own = np.full((N, N), -1)
        for i, p in sorted(enumerate(self.parts), key=lambda t: (t[1].z, t[0])):
            own[p.shape.mask] = i
        return own

    def _shade(self, p: Part):
        m = p.shape.mask
        o = p.o
        nrm = np.zeros((N, N, 3))
        nrm[..., 2] = 1
        if p.form == "tube" and p.shape.normal is not None:
            nrm = p.shape.normal.copy()
            k = o.get("round", 1.0)
            nrm[..., :2] *= k
        elif p.form in ("dome", "slab"):
            d = _dist_inside(m)
            if p.form == "dome":
                r = o.get("radius") or max(d.max(), 1.0)
                u = np.clip(d / r, 0, 1)
                h = np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1)) * r * o.get("height", 0.9)
            else:
                b = o.get("bevel", 1.5)
                h = np.minimum(d, b) * o.get("height", 1.0)
            # gradient using only inside pixels (outside counts as height 0)
            hp = np.pad(h, 1)
            gx = (hp[1:-1, 2:] - hp[1:-1, :-2]) / 2
            gy = (hp[2:, 1:-1] - hp[:-2, 1:-1]) / 2
            nrm = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        elif p.form == "flat":
            fx, fy = o.get("face", (0.0, 0.0))
            nrm[..., 0], nrm[..., 1] = fx, fy
        nrm = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True)
        if o.get("clear"):
            # see-through (glass, amber, ice, liquid): light passes through and gathers on the far side
            nrm = nrm * np.array([-1.0, -1.0, 1.0])
        s = nrm @ LIGHT
        if "facets" in o:
            t = np.full((N, N), 3)
        else:
            th = o.get("th", (-0.42, -0.13, 0.11))
            bias = o.get("bias", 0.0)
            v = s - FLAT + bias
            t = 1 + (v > th[0]).astype(int) + (v > th[1]).astype(int) + (v > th[2]).astype(int)
        for fs, ft in o.get("facets", []):
            t = np.where(_m(fs), ft, t)
        lo, hi_ = o.get("range", (1, 4))
        return np.clip(t, lo, hi_)

    def render(self) -> Image.Image:
        own = self._owner()
        T = np.zeros((N, N), dtype=int)
        for i, p in enumerate(self.parts):
            t = self._shade(p)
            sel = own == i
            T[sel] = t[sel]
        # clean-up: lone pixels take their neighbours' tone
        for _ in range(2):
            T2 = T.copy()
            for y in range(N):
                for x in range(N):
                    if own[y, x] < 0 or self.keep[y, x] or T[y, x] in (0, 5):
                        continue
                    nb = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                          if 0 <= x + dx < N and 0 <= y + dy < N and own[y + dy, x + dx] == own[y, x]]
                    if len(nb) >= 3 and all(T[b, a] != T[y, x] for a, b in nb):
                        vals = [T[b, a] for a, b in nb if T[b, a] not in (0, 5)]
                        if vals:
                            T2[y, x] = max(set(vals), key=lambda v: (vals.count(v), -abs(v - T[y, x])))
            T = T2
        # marks (after the clean-up: they are deliberate)
        for name, mask, op, val in self.marks:
            i = self.parts.index(self._p(name))
            sel = mask & (own == i)
            if op == "add":
                T[sel] = np.clip(T[sel] + val, 1, 4)
            else:
                T[sel] = val
        # outline: the silhouette edge, lighter where it faces the light
        sil = own >= 0
        pad = np.pad(sil, 1, constant_values=False)
        up, down = ~pad[:-2, 1:-1], ~pad[2:, 1:-1]
        left, right = ~pad[1:-1, :-2], ~pad[1:-1, 2:]
        edge = sil & (up | down | left | right)
        lit = edge & (up | left) & ~down & ~right
        out = np.full((N, N), -1)
        for i, p in enumerate(self.parts):
            sel = own == i
            ol = p.o.get("outline", True)
            if not ol:
                continue
            brk = p.o.get("lit_outline", 1)
            out[sel & edge] = 0
            if brk is not None:
                out[sel & lit] = brk
        # inner outline: a part lying over a lower one is edged where they meet
        zs = np.full((N, N), -1e9)
        for i, p in enumerate(self.parts):
            zs[own == i] = p.z
        for i, p in enumerate(self.parts):
            inner = p.o.get("inner", 0)
            if inner is None:
                continue
            sel = own == i
            zp = np.pad(zs, 1, constant_values=1e9)
            lower = np.zeros((N, N), dtype=bool)
            for sl in ((slice(0, -2), slice(1, -1)), (slice(2, None), slice(1, -1)),
                       (slice(1, -1), slice(0, -2)), (slice(1, -1), slice(2, None))):
                nb = zp[sl]
                lower |= (nb < p.z) & (nb > -1e8)
            m = sel & lower & (out < 0)
            out[m] = inner
        T = np.where(out >= 0, out, T)
        # marks that must win over the outline (set with tone 0-5 after outline)
        for name, mask, op, val in self.marks:
            if op == "set" and val in (0, 5):
                i = self.parts.index(self._p(name))
                T[mask & (own == i)] = val
        img = np.zeros((N, N, 4), dtype=np.uint8)
        for i, p in enumerate(self.parts):
            sel = own == i
            for t in range(6):
                s2 = sel & (T == t)
                if s2.any():
                    img[s2, :3] = p.ramp[t]
                    img[s2, 3] = 255
        for mask, rgb in self.after:
            img[mask, :3] = rgb
            img[mask, 3] = 255
        # never a black outline: a silhouette pixel darker than EDGE_LUMA is lifted (same hue) until it is not
        sil = img[..., 3] > 0
        pad = np.pad(sil, 1, constant_values=False)
        edge = sil & (~pad[:-2, 1:-1] | ~pad[2:, 1:-1] | ~pad[1:-1, :-2] | ~pad[1:-1, 2:])
        for y, x in zip(*np.nonzero(edge)):
            img[y, x, :3] = lift(tuple(int(v) for v in img[y, x, :3]))
        return Image.fromarray(img, "RGBA")


def _hash(x, y, seed):
    h = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h ^ (h >> 16)


CLUSTERS = {
    "h2": [(0, 0), (1, 0)], "v2": [(0, 0), (0, 1)], "d2": [(0, 0), (1, 1)], "a2": [(1, 0), (0, 1)],
    "h3": [(0, 0), (1, 0), (2, 0)], "L": [(0, 0), (1, 0), (0, 1)], "J": [(0, 0), (1, 0), (1, 1)],
    "sq": [(0, 0), (1, 0), (0, 1), (1, 1)], "lock": [(0, 0), (1, 1), (1, 2)],
    "fl": [(0, 0), (0, 1), (1, 2)], "fr": [(1, 0), (1, 1), (0, 2)], "dash": [(0, 0), (1, 0), (2, 1)],
}


def clusters(area, step=5, kinds=("h2", "L"), seed=1, jitter=2, stagger=True) -> Shape:
    """Small clusters (2-4 pixels) on a staggered grid `step` apart, each nudged and shaped by a fixed hash of its
    grid cell: a material's texture as a hand would dot it, never per-pixel noise."""
    m = np.zeros((N, N), dtype=bool)
    for gy, y in enumerate(range(0, N, step)):
        for gx, x in enumerate(range(0, N, step)):
            ox = (step // 2 if stagger and gy % 2 else 0)
            h = _hash(gx, gy, seed)
            jx, jy = (h % (2 * jitter + 1)) - jitter if jitter else 0, ((h >> 8) % (2 * jitter + 1)) - jitter if jitter else 0
            k = kinds[(h >> 16) % len(kinds)]
            for dx, dy in CLUSTERS[k]:
                px, py = x + ox + jx + dx, y + jy + dy
                if 0 <= px < N and 0 <= py < N:
                    m[py, px] = True
    return Shape(m & _m(area))
