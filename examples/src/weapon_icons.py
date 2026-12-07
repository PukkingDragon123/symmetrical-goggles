"""Pixel-art icons for the Winterworks weapons (mods/winterworks/docs/ROUND_2.md section 2: every weapon is a 3D model
in the hands and a flat icon in slots, the vanilla trident approach): 16 x 16, or 32 x 32 for the detailed ones
(section 8: higher resolution, more detail, original, never Minecraft's icons copied).

Used by lionfish_dart.py, monolith_wand.py and obsidian_shield.py (all in this folder). An icon is
a hand-drawn grid, one character per pixel ('.' empty), and a key from characters to colours. Light from the top left,
no anti-aliasing.

Outlines work like vanilla's: never black. `icon()` adds a 1 px outline round the silhouette (4-neighbour, so diagonal
steps stay crisp) in which every pixel is a darker shade of the colour it borders, of the same hue: lighter along the
lit top and left, deeper along the shaded bottom and right (vanilla's spyglass and trident), and never darker than
OUTLINE_FLOOR (luma), so it reads as the material's own dark edge and not as a black line. A grid may also draw its
own edge in its materials' darker tones (vanilla's blaze rod has no separate outline) and switch the outline off.
`dark_edges()` lists silhouette pixels that are black or near-black (tests/test_winterworks_icons.py). (Passing one
fixed outline colour, the older form, is still accepted.)
"""
import colorsys
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ITEM_DIR = os.path.join(ROOT, "mods", "winterworks", "src", "main", "resources", "assets", "winterworks", "textures",
                        "item")

OUTLINE_FLOOR = 56        # the darkest an added outline pixel may be (luma 0..255: violet and blue read darker
                          # than their HSV value says, so the floor is perceptual)
NEAR_BLACK = 44           # a silhouette pixel darker than this (luma) reads as a black outline: not allowed
LIT, SHADOW = 0.5, 0.36   # outline value relative to the bordered colour, on the lit and on the shaded side


def rgba(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def hexc(rgb):
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in rgb[:3])


def luma(c):
    """Perceived lightness (0..255) of '#rrggbb' or an (r, g, b[, a]) tuple."""
    r, g, b = (rgba(c) if isinstance(c, str) else c)[:3]
    return 0.299 * r + 0.587 * g + 0.114 * b


def shade(c, k, floor=OUTLINE_FLOOR):
    """A darker shade of '#rrggbb' `c`: the same hue, a little richer, its value times `k`, lifted again until its
    luma is at least `floor` (so it never turns black)."""
    r, g, b = (v / 255.0 for v in rgba(c)[:3])
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s > 0.04:
        s = min(1.0, s * 1.1 + 0.08)
    v *= k
    out = [x * 255 for x in colorsys.hsv_to_rgb(h, s, v)]
    while luma(out) < floor and v < 1.0:   # lift it, a little greyer as it lifts so it doesn't glare
        v = min(1.0, v + 0.01)
        s *= 0.985
        out = [x * 255 for x in colorsys.hsv_to_rgb(h, s, v)]
    return hexc(out)


def icon(grid, key, outline=True, overrides=None):
    """The icon image from `grid` (N strings of N characters, N = 16 or 32) and `key` (character -> '#rrggbb').

    outline: True adds the shaded outline round the silhouette (False: the grid draws its own edges; a '#rrggbb'
    string, the older form, draws the whole outline in that one colour).
    overrides: character -> outline colour, for an outline bordering that character (else it is shaded from it).
    Characters already in the grid are never overwritten."""
    g = [list(row) for row in grid]
    n = len(g)
    assert n in (16, 32) and all(len(r) == n for r in g), [len(r) for r in g]
    fixed = outline if isinstance(outline, str) else None
    overrides = overrides or {}
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    for y, row in enumerate(g):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), rgba(key[ch]))
    if not outline:
        return im
    for y in range(n):
        for x in range(n):
            if g[y][x] != ".":
                continue
            # the filled neighbours: right of / below this pixel means it lies on the shape's lit top-left edge
            near = []
            for dx, dy, lit in ((1, 0, True), (0, 1, True), (-1, 0, False), (0, -1, False)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < n and 0 <= yy < n and g[yy][xx] != ".":
                    near.append((g[yy][xx], lit))
            if not near:
                continue
            if fixed:
                im.putpixel((x, y), rgba(fixed))
                continue
            ch = min((c for c, _ in near), key=lambda c: luma(key[c]))   # follow the darker material
            k = sum(LIT if lit else SHADOW for _, lit in near) / len(near)
            im.putpixel((x, y), rgba(overrides[ch] if ch in overrides else shade(key[ch], k)))
    return im


def dark_edges(im, limit=NEAR_BLACK):
    """Silhouette pixels (opaque, next to a transparent pixel or the image border, 4-neighbour) darker than `limit`
    (luma): black or near-black outline pixels. Returns [(x, y, (r, g, b, a)), ...]."""
    im = im.convert("RGBA")
    w, h = im.size
    out = []
    for y in range(h):
        for x in range(w):
            p = im.getpixel((x, y))
            if p[3] == 0:
                continue
            edge = any(not (0 <= x + dx < w and 0 <= y + dy < h) or im.getpixel((x + dx, y + dy))[3] == 0
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if edge and luma(p) < limit:
                out.append((x, y, p))
    return out


def owned_by_icons32(name):
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import winterworks_icons32
    return name in winterworks_icons32.ICONS


def save(im, name, item_dir=ITEM_DIR, preview=None, background=(139, 139, 139, 255)):
    """Writes textures/item/<name>.png (and a 256 px preview on a slot-grey ground into `preview`, if given); returns the
    path. An icon examples/src/winterworks_icons32.py owns (the 32 x 32 icons in Mojang's item style) is not written: the
    older 32 x 32 drawings stay previews."""
    path = os.path.join(item_dir, name + ".png")
    if item_dir == ITEM_DIR and owned_by_icons32(name):
        print("skipped (winterworks_icons32.py draws it):", name)
    else:
        os.makedirs(item_dir, exist_ok=True)
        im.save(path)
        print(path)
    if preview:
        os.makedirs(preview, exist_ok=True)
        sheet = Image.new("RGBA", (288, 288), background)
        sheet.alpha_composite(im.resize((256, 256), Image.NEAREST), (16, 16))
        sheet.save(os.path.join(preview, name + "_x8.png"))
    return path
