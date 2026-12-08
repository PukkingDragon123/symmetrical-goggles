"""Tools for Winterworks' 16 x 16 item icons (examples/src/winterworks_icons16.py), drawn to the rules measured on
vanilla's own item art in mods/winterworks/docs/ICON_STYLE.md.

An icon is drawn by hand, pixel by pixel: sixteen rows of sixteen characters, one character a pixel ('.' is clear),
and a palette that maps each character to a colour. The palette is built from material ramps (`ramp`): one hue-shifted
row of tones a material, dark -> light, so an icon is written in tone numbers ("0" the outline, "5" the highlight)
and reads like a value study.

`metrics` measures an icon the way ICON_STYLE.md measured vanilla, and `problems` lists every rule it breaks (the
tests run it on every icon). No randomness anywhere: every pixel is placed by hand.
"""
from __future__ import annotations

import math
import statistics

from PIL import Image

N = 16
CLEAR = "."


# ============================================================================================ colour
def hexrgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def hexa(rgb) -> str:
    return "#%02x%02x%02x" % tuple(rgb[:3])


def luma(c) -> float:
    r, g, b = c[:3]
    return 0.299 * r + 0.587 * g + 0.114 * b


def _lin(v):
    v /= 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _srgb(v):
    v = min(1.0, max(0.0, v))
    return 255.0 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


def oklch(rgb):
    r, g, b = (_lin(float(c)) for c in rgb[:3])
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def from_oklch(L, C, H):
    a, b = C * math.cos(math.radians(H)), C * math.sin(math.radians(H))
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bl = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return tuple(int(round(_srgb(v))) for v in (r, g, bl))


def _toward(h, target, amount):
    d = (target - h + 540) % 360 - 180
    return (h + max(-amount, min(amount, d))) % 360


def ramp(dark: str, light: str, n: int = 6, shift: float = 12.0, chroma: float = 1.0) -> list[str]:
    """`n` tones from `dark` (the outline) to `light` (the highlight), evenly spaced in OKLCH lightness, with the
    middle tones' hue pulled `shift` degrees further: shadows toward violet-blue, lights toward warm yellow (the hue
    shift ICON_STYLE.md measured on vanilla: a few degrees on leather and meat, 20-50 on crystals and magic).
    `chroma` scales the middle tones' saturation (vanilla's midtones are its most saturated)."""
    L0, C0, H0 = oklch(hexrgb(dark))
    L1, C1, H1 = oklch(hexrgb(light))
    dh = (H1 - H0 + 540) % 360 - 180
    out = []
    for i in range(n):
        t = i / (n - 1)
        L = L0 + (L1 - L0) * t
        C = (C0 + (C1 - C0) * t) * (1 + (chroma - 1) * math.sin(math.pi * t))
        H = H0 + dh * t
        if C > 0.015 and 0 < t < 1:
            H = _toward(H, 280 if t < 0.5 else 95, shift * math.sin(math.pi * t) * abs(0.5 - t) * 2)
        out.append(hexa(from_oklch(L, C, H)))
    return out


def pal(chars: str, tones) -> dict[str, str]:
    """Characters -> colours: `pal("012345", ramp(...))`."""
    assert len(chars) == len(tones), (chars, tones)
    return dict(zip(chars, tones))


# ============================================================================================ drawing
def draw(rows, palette: dict[str, str]) -> Image.Image:
    """Sixteen rows of sixteen characters -> a 16 x 16 RGBA image ('.' clear, every other character a palette key)."""
    assert len(rows) == N, f"{len(rows)} rows"
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        assert len(row) == N, f"row {y} is {len(row)} wide: {row!r}"
        for x, ch in enumerate(row):
            if ch != CLEAR:
                if ch not in palette:
                    raise KeyError(f"row {y} col {x}: {ch!r} not in the palette")
                px[x, y] = hexrgb(palette[ch]) + (255,)
    return im


def overlay(rows, edits: dict) -> list[str]:
    """A copy of `rows` with single pixels changed: {(x, y): char}. For animation frames."""
    out = [list(r) for r in rows]
    for (x, y), ch in edits.items():
        out[y][x] = ch
    return ["".join(r) for r in out]


# ============================================================================================ the rules
NEAR_BLACK = 44          # luma: a silhouette pixel darker than this reads as a black outline (never allowed)
RULES = {                # from vanilla 1.21.1, ~50 comparable items (ICON_STYLE.md, "The numbers")
    "colours": (4, 18),          # distinct colours a frame (vanilla 4-12; the enchanted book 19)
    "fill": (0.13, 0.66),        # share of the 256 pixels that are opaque (vanilla 0.18-0.62, median 0.41)
    "span": (8, 16),             # the silhouette's longer side, px (vanilla 11-16)
    "outline": 0.5,              # at least this share of silhouette pixels darker than the inside (vanilla median 1.0)
    "lit_edge": 2.0,             # lit (top/left) outline at least this much lighter than the shaded one (median +15)
    "flat": 0.22,                # at most this share of inside pixels in a flat run (all 4 neighbours alike; max 0.20)
    "highlight_y": 2.5,          # the brightest pixels sit no lower than this below the centre (vanilla p90 +0.5)
}
_N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def metrics(im: Image.Image) -> dict:
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    op = {(x, y): px[x, y][:3] for x in range(w) for y in range(h) if px[x, y][3]}
    sil = [k for k in op if any((k[0] + dx, k[1] + dy) not in op for dx, dy in _N4)]
    inner = [k for k in op if k not in sil]
    xs = [k[0] for k in op]
    ys = [k[1] for k in op]
    mi = statistics.mean(luma(op[k]) for k in inner) if inner else 0
    lit = [luma(op[k]) for k in sil if (k[0] - 1, k[1]) not in op or (k[0], k[1] - 1) not in op]
    shade = [luma(op[k]) for k in sil if (k[0] + 1, k[1]) not in op or (k[0], k[1] + 1) not in op]
    order = sorted(op, key=lambda k: luma(op[k]))
    top = order[-max(2, len(order) // 12):]
    cy = statistics.mean(ys)
    flat = sum(1 for k in inner if all(op.get((k[0] + dx, k[1] + dy)) == op[k] for dx, dy in _N4))
    return {
        "colours": len(set(op.values())),
        "fill": len(op) / (w * h),
        "span": max(max(xs) - min(xs) + 1, max(ys) - min(ys) + 1),
        "outline": sum(1 for k in sil if luma(op[k]) < mi - 20) / len(sil),
        "lit_edge": statistics.mean(lit) - statistics.mean(shade),
        "flat": flat / max(1, len(inner)),
        "highlight_y": statistics.mean(k[1] for k in top) - cy,
        "dark_edge": [k for k in sil if luma(op[k]) < NEAR_BLACK],
        "soft_alpha": any(0 < px[x, y][3] < 255 for x in range(w) for y in range(h)),
    }


def problems(im: Image.Image, skip=()) -> list[str]:
    """Every ICON_STYLE.md rule this icon breaks (empty when it passes)."""
    m = metrics(im)
    out = []
    if im.size != (N, N):
        out.append(f"size {im.size}")
    if m["soft_alpha"]:
        out.append("soft alpha")
    if m["dark_edge"]:
        out.append(f"black or near-black outline at {m['dark_edge'][:4]}")
    for k in ("colours", "fill", "span"):
        lo, hi = RULES[k]
        if k not in skip and not lo <= m[k] <= hi:
            out.append(f"{k} {m[k]:.2f} outside {lo}-{hi}")
    if "outline" not in skip and m["outline"] < RULES["outline"]:
        out.append(f"outline {m['outline']:.2f}: the silhouette is not edged in a darker shade")
    if "lit_edge" not in skip and m["lit_edge"] < RULES["lit_edge"]:
        out.append(f"lit_edge {m['lit_edge']:.1f}: the top-left outline should be lighter than the bottom-right")
    if "flat" not in skip and m["flat"] > RULES["flat"]:
        out.append(f"flat {m['flat']:.2f}: flat colour fills, not a textured material")
    if "highlight_y" not in skip and m["highlight_y"] > RULES["highlight_y"]:
        out.append(f"highlight_y {m['highlight_y']:.1f}: the light comes from above")
    return out
