#!/usr/bin/env python3
"""The Fletching Table screen sheet, textures/gui/fletching_table.png (256 x 256), drawn from code.

Imported by winterworks_fletching_art.py (which writes it); run on its own for a 3x mock-up:

    python examples/src/winterworks_fletching_gui.py OUT_DIR

REGION MAP (mirrored by mods/winterworks/src/main/java/dev/lowpix/winterworks/client/fletching/FletchingGui.java).
"at" is where the screen draws a sprite, relative to the GUI's top-left; sprites are (u, v, w, h) on the sheet.

    element            sheet (u, v, w, h)       at / notes
    panel              0, 0, 176, 190           0, 0. Title 8,6, "Inventory" 8,96 (0x4A3A2C). A birch work-top
                                                (7,16)-(168,92) holds everything; inventory 8 + 18c, 108 + 18r, hotbar 166
    feather slot       (panel)                  item 12,21 (pocket 11,20); quill groove 11,39 18x5 (pips at 12 + 6i, 40)
    head slot          (panel)                  item 12,46 (pocket 11,45)
    run button         5 x (20 x 20) at 0,226   10,67: normal, hover, running, running+hover (stop), disabled
    rack               (panel)                  board 32,25 108x25, ruler 32,18; the big arrow: shaft at 38,35,
                                                vanes at 41,31, head at 116,31 (so the tip is at 133,37)
    shaft              0,190 82x5 (wood)        38,35
                       0,195 82x5 (gilded)
    heads              18i,200 18x13            116,31; i = flint, iron, gold, gunpowder
    coat masks         72 + 18i,200 18x13       116,31, tinted with the potion colour (grey = full colour)
    vanes              28i,213 28x13            41,31; i = feather, parrot (grey: tinted), golden, eagle
    ghost icons        100 + 16i,226 16x16      feather, arrowhead, potion: in their empty slots
    stat icons         8i,246 8x8               damage, speed, draw, trait, count (dark ink on the card)
    quill pip          40,246 5x4               grey, tinted with the quill colour
    drop               46,246 3x4               grey, tinted; splash 50,246 5x2
    sparkle            56,246 5x5, 61,246 5x5   the glow coat's two frames
    card               (panel)                  34,59 74x31 (parchment, pinned at 70,59)
    output             (panel)                  item 117,66 (frame 112,61 26x26)
    vial glass         176,0 16x50              148,17 (drawn over the liquid)
    vial liquid        192,0 10x34              151, 58 - 2n (n doses, up to 16: liquid rows 26-57), grey: tinted;
                                                the top row is the meniscus
    tube               (panel)                  interior pixels: x 142..147 y 50; x 141 y 20..50; x 125..141 y 20;
                                                x 125 y 20..24; nozzle 124,25 3x2 (Java fills them when full)
    coat slot          (panel)                  item 148,70 (pocket 147,69)
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from winterworks_art import rgba  # noqa: E402

W, H = 176, 190
REGIONS: dict[str, tuple[int, int, int, int]] = {
    "panel": (0, 0, W, H),
    "shaft": (0, 190, 82, 7), "shaft_gilded": (82, 190, 82, 7),
    "heads": (0, 197, 88, 17), "coats": (88, 197, 88, 17), "vanes": (0, 214, 120, 17),
    "vial_glass": (176, 0, 16, 50), "vial_liquid": (192, 0, 10, 34),
    "buttons": (228, 0, 20, 100),
    "ghosts": (176, 100, 48, 16), "stats": (176, 120, 40, 8),
    "pip": (176, 130, 5, 4), "drop": (182, 130, 3, 4), "splash": (186, 130, 5, 2), "sparkle": (192, 130, 10, 5),
}
AT = {"button": (10, 67), "shaft": (38, 34), "vanes": (41, 29), "head": (114, 29), "vial_glass": (148, 17),
      "liquid_x": 151, "liquid_bottom": 58, "card": (34, 59), "pip": (12, 40), "nozzle": (125, 26)}
TUBE = [(x, 50) for x in range(142, 148)] + [(141, y) for y in range(20, 51)] + [(x, 20) for x in range(125, 141)] + \
       [(125, y) for y in range(21, 25)]


def C(h):
    return rgba(h)


def fill(im, x, y, w, h, c):
    if w > 0 and h > 0:
        im.paste(Image.new("RGBA", (w, h), C(c) if isinstance(c, str) else c), (x, y))


def px_set(im, x, y, c):
    im.putpixel((x, y), C(c) if isinstance(c, str) else c)


def bevel(im, x, y, w, h, light, dark, inner=None):
    """A 1 px bevel: light on top and left, dark on bottom and right (swap them for a pocket)."""
    if inner:
        fill(im, x + 1, y + 1, w - 2, h - 2, inner)
    fill(im, x, y, w - 1, 1, light)
    fill(im, x, y, 1, h - 1, light)
    fill(im, x + 1, y + h - 1, w - 1, 1, dark)
    fill(im, x + w - 1, y + 1, 1, h - 1, dark)


def hsh(*a):
    """A small deterministic hash: the same every run (no randomness)."""
    h = 2166136261
    for v in a:
        h = ((h ^ (v & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5bd1e995) & 0xFFFFFFFF
    return h ^ (h >> 15)


# --------------------------------------------------------------------------------------------- palettes
GREY = {"o": "#2e2723", "w": "#fbf7f0", "f": "#cbc5bd", "s": "#5f5750", "slot": "#8c857d", "sd": "#3c3631"}
BIRCH = ["#7a5634", "#966c43", "#ae8455", "#c39b68", "#d5b27f", "#e6c997"]      # 0 seam .. 5 lit edge
WALNUT = ["#3e2b1d", "#573d28", "#6e4f34", "#866440", "#9d7b50"]
BRASS = ["#6b4718", "#956623", "#c2903a", "#e4bb5e", "#fae3a0"]
POCKET = {"top": "#4d3724", "bot": "#ecd4a4", "in": "#7b5c3d", "in2": "#735538"}
PAPER = ["#9c7f55", "#c7ad80", "#e2cfa6", "#efe2c4", "#f8f0dc"]
INK = ["#5a4030", "#7d5c40", "#a07a52"]
GLASS_DARK = "#26303a"


# --------------------------------------------------------------------------------------------- the panel
def frame(im):
    """The vanilla-style outer frame: a warm grey panel, light top-left, shaded bottom-right, rounded corners."""
    o, w_, f, s = GREY["o"], GREY["w"], GREY["f"], GREY["s"]
    fill(im, 0, 0, W, H, f)
    for x in range(W):
        for y in range(H):
            if (x < 3 or x > W - 4) and (y < 3 or y > H - 4):
                im.putpixel((x, y), (0, 0, 0, 0))
    fill(im, 3, 0, W - 6, 1, o)
    fill(im, 3, H - 1, W - 6, 1, o)
    fill(im, 0, 3, 1, H - 6, o)
    fill(im, W - 1, 3, 1, H - 6, o)
    for cx, cy in ((1, 1), (2, 1), (1, 2)):                       # the rounded corners
        for (sx, sy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
            x = cx if sx == 0 else W - 1 - cx
            y = cy if sy == 0 else H - 1 - cy
            if (cx, cy) == (1, 1):
                px_set(im, x, y, o)
            elif (cx == 2) == (sy == 0) or True:
                px_set(im, x, y, o)
    for x, y in ((3, 1), (1, 3)):
        pass
    fill(im, 3, 1, W - 7, 2, w_)
    fill(im, 1, 3, 2, H - 7, w_)
    px_set(im, 3, 3, w_)
    fill(im, 4, H - 3, W - 7, 2, s)
    fill(im, W - 3, 4, 2, H - 7, s)
    px_set(im, W - 4, H - 4, s)
    # the corners between light and shade
    px_set(im, W - 3, 3, f)
    px_set(im, W - 4, 2, f)
    px_set(im, 2, H - 4, f)
    px_set(im, 3, H - 3, f)
    for (x, y) in ((2, 2), (W - 3, H - 3)):
        pass
    px_set(im, 2, 2, w_)
    px_set(im, W - 3, H - 3, s)
    px_set(im, 1, 1, (0, 0, 0, 0))
    px_set(im, W - 2, 1, (0, 0, 0, 0))
    px_set(im, 1, H - 2, (0, 0, 0, 0))
    px_set(im, W - 2, H - 2, (0, 0, 0, 0))
    for x, y in ((2, 1), (1, 2), (W - 3, 1), (W - 2, 2), (2, H - 2), (1, H - 3), (W - 3, H - 2), (W - 2, H - 3)):
        px_set(im, x, y, o)


def inv_slot(im, x, y):
    """A vanilla-style 18 x 18 inventory slot (item at x+1, y+1)."""
    bevel(im, x, y, 18, 18, GREY["sd"], GREY["w"], inner=GREY["slot"])
    px_set(im, x + 17, y, GREY["slot"])
    px_set(im, x, y + 17, GREY["slot"])


def planks(im, x0, y0, w, h):
    """The birch work-top: five horizontal planks, staggered joints with nails, long wavy grain, two knots."""
    fill(im, x0, y0, w, h, BIRCH[3])
    ph = 15
    for p in range((h + ph - 1) // ph):
        top = y0 + p * ph
        bot = min(y0 + h, top + ph)
        joint = x0 + 18 + (hsh(p, 7) % (w - 40))
        for y in range(top, bot):                   # each plank a touch lighter towards its top edge
            row = y - top
            base = BIRCH[4] if row == 1 else BIRCH[3]
            if row >= ph - 3:
                base = BIRCH[2] if row == ph - 1 else BIRCH[3]
            fill(im, x0, y, w, 1, base)
        if p:
            fill(im, x0, top, w, 1, BIRCH[0])        # the seam
        # grain: long streaks that drift up or down a row, slowly
        for k in range(7):
            gy = top + 3 + hsh(p, k, 1) % (ph - 6)
            gx = x0 + hsh(p, k, 2) % w
            ln = 14 + hsh(p, k, 3) % 40
            tone = BIRCH[2] if k % 3 else BIRCH[4]
            drift = 1 if hsh(p, k, 4) % 2 else -1
            for i in range(ln):
                x = gx + i
                if x >= x0 + w:
                    break
                yy = gy + (drift if i > ln // 2 else 0)
                if top + 2 <= yy < bot - 2 and not (i in (0, ln - 1) and tone == BIRCH[4]):
                    px_set(im, x, yy, tone)
        # the joint: a dark line, a lit edge after it, two nails
        if p < 5:
            for y in range(top + (1 if p else 0), bot):
                px_set(im, joint, y, BIRCH[0])
                px_set(im, joint + 1, y, BIRCH[4])
            for ny in (top + 3, bot - 5):
                if ny + 1 < bot:
                    px_set(im, joint - 3, ny, "#8c8f96")
                    px_set(im, joint - 2, ny, "#5e626b")
                    px_set(im, joint - 3, ny + 1, "#5e626b")
                    px_set(im, joint - 2, ny + 1, "#464950")
    # two knots
    for (kx, ky) in ((x0 + 44, y0 + 57), (x0 + 128, y0 + 8)):
        for dx in range(-3, 4):
            for dy in range(-1, 2):
                if abs(dx) / 3.5 + abs(dy) / 1.5 <= 1.0:
                    px_set(im, kx + dx, ky + dy, BIRCH[1] if abs(dx) <= 1 and dy == 0 else BIRCH[2])
        px_set(im, kx - 4, ky, BIRCH[2])
        px_set(im, kx + 4, ky, BIRCH[2])
    # the frame's shadow falls on the wood
    fill(im, x0, y0, w, 1, BIRCH[1])
    fill(im, x0, y0, 1, h, BIRCH[1])


def pocket(im, x, y, w=18, h=18, studs=True):
    """A slot cut into the wood: dark top-left lip, lit bottom-right lip, a walnut floor with a faint grain."""
    fill(im, x - 1, y - 1, w + 2, h + 2, BIRCH[1])
    bevel(im, x, y, w, h, POCKET["top"], POCKET["bot"], inner=POCKET["in"])
    for i in range(1, w - 2, 5):
        fill(im, x + 1 + i, y + 3 + (i * 7) % (h - 6), 3, 1, POCKET["in2"])
    fill(im, x + 1, y + 1, w - 2, 1, "#5f4630")      # the floor in the lip's shade
    if studs:
        for sx, sy in ((x - 1, y - 1), (x + w, y - 1), (x - 1, y + h), (x + w, y + h)):
            px_set(im, sx, sy, BRASS[3])


def brass_ring(im, x, y, w, h):
    fill(im, x, y, w, 1, BRASS[3])
    fill(im, x, y, 1, h, BRASS[3])
    fill(im, x, y + h - 1, w, 1, BRASS[1])
    fill(im, x + w - 1, y, 1, h, BRASS[1])
    px_set(im, x, y, BRASS[4])
    px_set(im, x + w - 1, y + h - 1, BRASS[0])


def rack(im):
    """The walnut jig the arrow is built on, the brass ruler above it and the two clips."""
    x, y, w, h = 32, 25, 108, 25
    fill(im, x + 1, y + h, w, 1, BIRCH[1])                       # its shadow on the table
    fill(im, x + w, y + 1, 1, h, BIRCH[1])
    bevel(im, x, y, w, h, WALNUT[4], WALNUT[0], inner=WALNUT[2])
    for k in range(9):                                              # grain
        gy = y + 2 + hsh(k, 11) % (h - 4)
        gx = x + 2 + hsh(k, 12) % (w - 30)
        fill(im, gx, gy, 10 + hsh(k, 13) % 22, 1, WALNUT[1] if k % 2 else WALNUT[3])
    fill(im, x + 2, 36, w - 4, 3, WALNUT[1])                        # the groove the shaft lies in
    fill(im, x + 2, 36, w - 4, 1, WALNUT[0])
    fill(im, x + 2, 39, w - 4, 1, WALNUT[3])
    for cx in (66, 100):                                             # brass clips under the shaft
        fill(im, cx, 32, 4, 11, BRASS[2])
        fill(im, cx, 32, 1, 11, BRASS[3])
        fill(im, cx + 3, 32, 1, 11, BRASS[1])
        fill(im, cx, 42, 4, 1, BRASS[0])
        fill(im, cx + 1, 32, 2, 1, BRASS[4])
        px_set(im, cx + 1, 40, BRASS[0])
        px_set(im, cx + 2, 40, BRASS[1])
    # chalk marks where the head and vanes go
    for cxm in (41, 69, 116):
        fill(im, cxm, 27, 1, 3, "#c9b9a0")
    # the ruler
    rx, ry, rw = 32, 18, 87
    fill(im, rx, ry, rw, 4, BRASS[2])
    fill(im, rx, ry, rw, 1, BRASS[4])
    fill(im, rx, ry + 3, rw, 1, BRASS[0])
    fill(im, rx + rw, ry + 1, 1, 4, BIRCH[1])
    fill(im, rx + 1, ry + 4, rw, 1, BIRCH[1])
    for i in range(2, rw - 1, 4):
        tall = (i - 2) % 16 == 0
        fill(im, rx + i, ry + 1, 1, 2 if tall else 1, BRASS[1] if not tall else BRASS[0])


def tube(im):
    """The glass siphon from the vial to the nozzle over the arrowhead: walls, a dark empty interior, a brass nozzle."""
    glass, hi = "#9fb7c0", "#dfeef2"
    pts = set(TUBE)
    for (x, y) in TUBE:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in pts and not (147 < q[0]):
                    lit = dx < 0 or dy < 0
                    px_set(im, q[0], q[1], hi if lit else glass)
    for (x, y) in TUBE:
        px_set(im, x, y, GLASS_DARK)
    # the nozzle and a collar where the tube meets the vial
    fill(im, 124, 25, 3, 2, BRASS[2])
    px_set(im, 124, 25, BRASS[4])
    px_set(im, 126, 26, BRASS[0])
    px_set(im, 125, 26, BRASS[1])
    fill(im, 140, 19, 3, 1, BRASS[3])


def vial(im):
    """The vial's back (dark glass), its brass cap and foot, and the feed pipe down to the coating slot."""
    x0 = 148
    fill(im, x0 + 2, 21, 12, 38, GLASS_DARK)                       # the interior, behind the liquid
    fill(im, x0 + 1, 22, 1, 36, "#8aa3ac")
    fill(im, x0 + 14, 22, 1, 36, "#6f8790")
    for y in range(58, 62):                                          # the rounded bottom
        inset = (y - 57)
        fill(im, x0 + 1 + inset, y, 14 - 2 * inset, 1, GLASS_DARK)
        px_set(im, x0 + inset, y, "#8aa3ac")
        px_set(im, x0 + 15 - inset, y, "#6f8790")
    fill(im, x0 + 1, 17, 14, 4, BRASS[2])                            # the cap
    fill(im, x0 + 1, 17, 14, 1, BRASS[4])
    fill(im, x0 + 1, 20, 14, 1, BRASS[0])
    fill(im, x0 + 4, 15, 8, 2, "#a87a4c")                            # the cork
    fill(im, x0 + 4, 15, 8, 1, "#c9a16e")
    fill(im, x0 + 3, 62, 10, 3, BRASS[2])                            # the foot
    fill(im, x0 + 3, 62, 10, 1, BRASS[3])
    fill(im, x0 + 3, 64, 10, 1, BRASS[0])
    fill(im, x0 + 6, 65, 4, 4, BRASS[1])                             # the feed pipe into the slot below
    fill(im, x0 + 6, 65, 1, 4, BRASS[3])
    fill(im, x0 + 9, 65, 1, 4, BRASS[0])


def output_frame(im):
    x, y = 112, 61
    fill(im, x - 1, y - 1, 28, 28, BIRCH[1])
    brass_ring(im, x, y, 26, 26)
    bevel(im, x + 1, y + 1, 24, 24, POCKET["top"], POCKET["bot"], inner=POCKET["in"])
    fill(im, x + 2, y + 2, 22, 1, "#5f4630")
    for sx, sy in ((x + 2, y + 2), (x + 23, y + 2), (x + 2, y + 23), (x + 23, y + 23)):
        px_set(im, sx, sy, BRASS[2])


def card(im):
    """The parchment spec card, pinned to the table, a corner turned up."""
    x, y, w, h = 34, 59, 74, 31
    fill(im, x + 1, y + h, w, 1, BIRCH[1])
    fill(im, x + w, y + 1, 1, h, BIRCH[1])
    fill(im, x, y, w, h, PAPER[3])
    fill(im, x, y, w, 1, PAPER[4])
    fill(im, x, y, 1, h, PAPER[4])
    fill(im, x, y + h - 1, w, 1, PAPER[1])
    fill(im, x + w - 1, y, 1, h, PAPER[1])
    for k in range(10):                                              # fibres
        fx = x + 3 + hsh(k, 21) % (w - 10)
        fy = y + 3 + hsh(k, 22) % (h - 6)
        fill(im, fx, fy, 2 + hsh(k, 23) % 3, 1, PAPER[2])
    for i in range(4):                                               # the turned-up corner
        fill(im, x + w - 4 + i, y + h - 4 + (3 - i), 4 - (3 - i) if False else 1, 1 + i, BIRCH[3])
    for i in range(4):
        for j in range(4 - i):
            px_set(im, x + w - 4 + i + j, y + h - 1 - i, BIRCH[3] if j > 0 else PAPER[1])
    fill(im, x + w - 5, y + h - 5, 3, 1, PAPER[2])
    fill(im, x + w - 5, y + h - 5, 1, 3, PAPER[2])
    px_set(im, x + w - 4, y + h - 4, PAPER[1])
    # the pin
    fill(im, x + 35, y - 1, 3, 3, BRASS[2])
    px_set(im, x + 35, y - 1, BRASS[4])
    px_set(im, x + 37, y + 1, BRASS[0])
    px_set(im, x + 36, y + 2, "#7a5634")


def panel():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    frame(im)
    bevel(im, 7, 16, 162, 77, GREY["s"], GREY["w"])
    planks(im, 8, 17, 160, 75)
    rack(im)
    tube(im)
    vial(im)
    pocket(im, 11, 20)
    pocket(im, 11, 45)
    pocket(im, 147, 69)
    # the quill groove under the feather slot
    bevel(im, 11, 39, 18, 5, POCKET["top"], POCKET["bot"], inner="#5f4630")
    output_frame(im)
    card(im)
    for r in range(3):
        for c in range(9):
            inv_slot(im, 7 + 18 * c, 107 + 18 * r)
    for c in range(9):
        inv_slot(im, 7 + 18 * c, 165)
    return im


# --------------------------------------------------------------------------------------------- the big arrow
WOOD = ["#4f321d", "#6e4628", "#8d6238", "#a9794a", "#c4955f", "#dcb57c"]
GILT = ["#6e3f0e", "#9a5d0f", "#c98a22", "#e9b23c", "#fad577", "#fff0bd"]


def shaft(ramp):
    """82 x 7: a 5 px shaft (lit top, shaded bottom, grain flecks), the nock on the left (lips and a notch)."""
    im = Image.new("RGBA", (82, 7), (0, 0, 0, 0))
    n, d, m, l, hi, sh = (C(c) for c in ramp)
    for x in range(82):
        for y, c in ((1, hi), (2, l), (3, m), (4, d), (5, n)):
            im.putpixel((x, y), c)
    for x in range(9, 78, 7):                                        # grain: short streaks, never a pattern of teeth
        im.putpixel((x, 3), d)
        im.putpixel((x + 1, 3), d)
        im.putpixel((x + 3, 2), m)
        if x % 3 == 0:
            im.putpixel((x + 2, 4), n)
    for x in range(14, 78, 17):
        im.putpixel((x, 1), sh)
        im.putpixel((x + 1, 1), sh)
    for x in range(0, 5):                                            # the nock: lips top and bottom, a notch
        im.putpixel((x, 0), hi if x < 2 else l)
        im.putpixel((x, 6), d if x < 3 else n)
    for x in range(0, 3):
        im.putpixel((x, 3), (0, 0, 0, 0))
    im.putpixel((3, 3), n)
    im.putpixel((0, 2), n)
    im.putpixel((0, 4), n)
    for y in range(1, 6):                                            # a dark glue ring behind the nock
        im.putpixel((5, y), n if y > 2 else d)
    return im


HEAD_PAL = {
    "flint": ["#353a48", "#4b5161", "#666c7b", "#868c98", "#acb0b6", "#d6d5cf", "#f1efe8"],
    "iron": ["#363c49", "#4d5464", "#687080", "#87909e", "#aab1bc", "#d2d6dc", "#f3f5f7"],
    "gold": ["#6e320b", "#99500e", "#c97b18", "#eaa92b", "#f9cc52", "#feea98", "#fff9de"],
    "gunpowder": ["#5f261d", "#843a28", "#a6543a", "#c47450", "#dc9a70", "#ecbf98", "#f7dcc0"],
}
SINEW = ["#5e4329", "#7d5c39", "#a57f50", "#c9a46e"]
HW = 22, 17                                                          # head sprite size; the centre row is 8


def _profile(head):
    """Half-widths of the head per column (22 columns, the socket on the left)."""
    if head == "flint":      # a knapped leaf
        return [1.6] * 5 + [2.5, 3.6, 4.6, 5.4, 6.0, 6.4, 6.4, 6.1, 5.6, 5.0, 4.3, 3.6, 2.8, 2.1, 1.4, 0.8, 0.3]
    if head == "iron":       # a long, heavy bodkin: a socket tube, a collar, a four-sided point
        return [1.7] * 5 + [2.4, 3.1, 3.6, 3.8, 3.7, 3.4, 3.1, 2.8, 2.5, 2.2, 1.9, 1.6, 1.3, 1.0, 0.7, 0.4, 0.2]
    if head == "gold":       # a barbed broadhead
        return [1.6] * 4 + [7.6, 7.2, 6.6, 6.1, 5.6, 5.1, 4.6, 4.2, 3.8, 3.4, 3.0, 2.6, 2.2, 1.8, 1.4, 1.0, 0.6, 0.3]
    return [3.5] + [4.5] * 14 + [4.1, 3.5, 2.8, 2.1, 1.5, 0.9, 0.4]   # a paper cartridge with a powder cone


def head_sprite(head):
    """22 x 17 pointing right: light from the top left, a bright ridge, a dark lower edge, the socket lashed on."""
    w, h = HW
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    t = [C(c) for c in HEAD_PAL[head]]
    prof = _profile(head)

    def inside(x, y):
        if not (0 <= x < w and 0 <= y < h) or abs(y - 8) > prof[x]:
            return False
        if head == "gold" and x in (4, 5) and 2 <= abs(y - 8) <= 4:
            return False                                             # the barbs stand free of the socket
        return True

    for y in range(h):
        for x in range(w):
            if not inside(x, y):
                continue
            dy = y - 8
            top, bot = not inside(x, y - 1), not inside(x, y + 1)
            if top and dy < 0:
                c = t[5]
            elif bot and dy > 0:
                c = t[0]
            elif top:
                c = t[4]
            elif bot:
                c = t[1]
            elif dy == 0:
                c = t[6] if head in ("iron", "gold") else t[5]
            elif dy < 0:
                c = t[4] if dy == -1 else t[3]
            else:
                c = t[2] if dy == 1 else t[1] if dy >= 3 else t[2]
            im.putpixel((x, y), c)
    if head == "flint":                                              # knapping scars: cups of shade beside lit rims
        for (x, y) in ((8, 5), (11, 4), (14, 6), (9, 11), (12, 12), (15, 10), (17, 7)):
            if inside(x, y) and inside(x + 1, y):
                im.putpixel((x, y), t[2] if y < 8 else t[0])
                im.putpixel((x + 1, y), t[4] if y < 8 else t[2])
    if head == "iron":                                               # the collar, then lit and shaded facets
        for y in range(h):
            if inside(5, y):
                im.putpixel((5, y), t[5] if y < 8 else t[2] if y == 8 else t[0])
            if inside(4, y):
                im.putpixel((4, y), t[2] if y < 8 else t[0])
        for x in range(7, w):
            for y in range(h):
                if inside(x, y) and inside(x, y - 1) and inside(x, y + 1):
                    dy = y - 8
                    im.putpixel((x, y), t[6] if dy == 0 else t[4] if dy == -1 else t[3] if dy < 0 else
                                t[1] if dy == 1 else t[0] if dy >= 3 else t[1])
    if head == "gold":                                               # shine on the barbs, a fuller (groove)
        for (x, y) in ((4, 1), (5, 2), (4, 15)):
            if inside(x, y):
                im.putpixel((x, y), t[6] if y < 8 else t[2])
        for x in range(9, 17):
            if inside(x, 10):
                im.putpixel((x, 10), t[3])
    if head == "gunpowder":                                          # string ties, the powder cone, the fuse
        for x in (2, 8, 13):
            for y in range(h):
                if inside(x, y):
                    im.putpixel((x, y), C(SINEW[3] if y < 8 else SINEW[1] if y > 8 else SINEW[2]))
        cone = ["#5a5560", "#6f6a76", "#8a8590", "#a7a2ad", "#c6c1cb"]
        for x in range(15, w):
            for y in range(h):
                if inside(x, y):
                    dy = y - 8
                    im.putpixel((x, y), C(cone[4] if dy < -1 else cone[3] if dy < 0 else cone[2] if dy == 0
                                          else cone[1] if dy < 3 else cone[0]))
        for (x, y, c) in ((6, 3, "#6a646c"), (6, 2, "#6a646c"), (7, 1, "#6a646c"), (8, 0, "#ff7a3a"),
                          (9, 0, "#ffd36a")):
            im.putpixel((x, y), C(c))
    else:                                                            # sinew wrapped round the socket, turn by turn
        for x in range(0, 4):
            for y in range(6, 11):
                turn = x % 2 == 0
                dy = y - 8
                im.putpixel((x, y), C((SINEW[3] if dy < 0 else SINEW[2] if dy == 0 else SINEW[1]) if turn
                                      else (SINEW[1] if dy <= 0 else SINEW[0])))
    return im


def coat_mask(head_im):
    """The coat: the blade's own shading in light greys, tinted by the screen with the potion colour."""
    im = Image.new("RGBA", head_im.size, (0, 0, 0, 0))
    for y in range(head_im.height):
        for x in range(5, head_im.width):
            r, g, b, a = head_im.getpixel((x, y))
            if a:
                lum = int(0.299 * r + 0.587 * g + 0.114 * b)
                v = 140 + lum * 115 // 255
                im.putpixel((x, y), (v, v, v, 210))
    return im


VANE_PAL = {
    "feather": ["#5e627a", "#878ca0", "#b3b6c4", "#dadbe1", "#f4f3ef", "#ffffff"],
    "parrot": ["#6a6a6a", "#8f8f8f", "#b5b5b5", "#d6d6d6", "#efefef", "#ffffff"],
    "golden": ["#83460b", "#b87414", "#e2a62f", "#f6cd5a", "#fde89a", "#fff8d8"],
    "eagle": ["#33200f", "#4f341e", "#6d4b2c", "#8d663d", "#e9e2d2", "#fbf8f0"],
}
VW = 30, 17


def _vane_height(x):
    """The top vane's height over the shaft at column x (2 = the back, by the nock; 27 = the front)."""
    back = {2: 4, 3: 5, 4: 6, 5: 7, 6: 7, 7: 7, 8: 7}
    if x in back:
        return back[x]
    f = (x - 8) / 20
    return max(1, round(7 * (1 - f ** 1.6)))


def vane_sprite(kind):
    """30 x 17: the top vane lit, the bottom vane in shade, barbs as soft parallel strokes sweeping back, a split in
    the top vane, thread wrapped at both ends. The centre row (the shaft) is left clear."""
    w, h = VW
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    t = [C(c) for c in VANE_PAL[kind]]
    for x in range(2, 28):
        hgt = _vane_height(x)
        for k in range(1, hgt + 1):
            for lit, y in ((True, 8 - k), (False, 8 + k)):
                edge = k == hgt
                barb = (x + k) % 4 == 0 and 1 < k < hgt
                if k == 1:
                    c = t[5] if lit else t[2]                          # the quill
                elif edge:
                    c = t[4] if lit else t[1]
                else:
                    c = (t[2] if barb else t[3]) if lit else (t[0] if barb else t[1])
                if kind == "eagle":
                    if x <= 6 and k > 1:
                        c = (t[4] if not barb else t[5]) if lit else t[4] if not barb else t[3]   # the white tips
                    elif k > 1 and (x * 7 + k * 3) % 11 == 0:
                        c = t[3] if lit else t[2]                      # mottling
                if kind == "golden" and lit and k == hgt - 1 and x % 4 == 1:
                    c = t[5]
                if lit and x == 16 and k >= 4:
                    continue                                           # a split in the vane
                im.putpixel((x, y), c)
    for x in (0, 1, 28, 29):                                          # the thread wraps
        for y in (7, 8, 9):
            im.putpixel((x, y), C(SINEW[3] if y == 7 else SINEW[2] if y == 8 else SINEW[0]))
    return im


# --------------------------------------------------------------------------------------------- little sprites
BTN = {"rim": BRASS, "face": ["#5a3c24", "#77522f", "#946a3e", "#b0844f", "#cba066"]}


def button(state):
    """20 x 20: a brass-rimmed walnut button; the icon is an arrow (start) or a square (stop)."""
    im = Image.new("RGBA", (20, 20), (0, 0, 0, 0))
    rim = list(BRASS)
    face = list(BTN["face"])
    if state == "disabled":
        rim = ["#5d5650", "#7a726b", "#948c84", "#aaa39b", "#c4beb7"]
        face = ["#4f4844", "#655c56", "#7a716a", "#8c837b", "#a0978f"]
    if state in ("hover", "running_hover"):
        face = [face[1], face[2], face[3], face[4], "#e2bd84"]
        rim = [rim[1], rim[2], rim[3], rim[4], "#fff4cf"]
    pressed = state in ("running", "running_hover")
    fill(im, 1, 0, 18, 20, rim[1])
    fill(im, 0, 1, 20, 18, rim[1])
    fill(im, 1, 0, 18, 1, rim[3])
    fill(im, 0, 1, 1, 18, rim[3])
    fill(im, 1, 19, 18, 1, rim[0])
    fill(im, 19, 1, 1, 18, rim[0])
    px_set(im, 1, 1, rim[4])
    px_set(im, 18, 18, rim[0])
    # the face, raised or pressed
    fill(im, 2, 2, 16, 16, face[2])
    lt, dk = (face[1], face[4]) if pressed else (face[4], face[0])
    fill(im, 2, 2, 16, 1, lt)
    fill(im, 2, 2, 1, 16, lt)
    fill(im, 2, 17, 16, 1, dk)
    fill(im, 17, 2, 1, 16, dk)
    for k in range(3):
        fill(im, 4 + 4 * k, 5 + 3 * k, 5, 1, face[1] if not pressed else face[3])
    o = 1 if pressed else 0
    ink, shine = ("#3b2716", "#f6e7c2") if state != "disabled" else ("#4a4440", "#b8b0a8")
    if state == "running_hover":
        fill(im, 7, 7 + o, 6, 6, "#c0392b")                              # stop
        fill(im, 7, 7 + o, 6, 1, "#e8735f")
        fill(im, 7, 12 + o, 6, 1, "#7d2018")
        return im
    if state == "running":
        ink, shine = "#6b3a0a", "#ffd76a"
    # a little arrow pointing right: vanes, shaft, head
    for x in range(5, 14):
        px_set(im, x, 10 + o, ink)
    for (x, y) in ((5, 8), (6, 9), (5, 12), (6, 11), (7, 8), (8, 9), (7, 12), (8, 11)):
        px_set(im, x, y + o, ink)
    for (x, y) in ((12, 7), (13, 8), (14, 9), (15, 10), (14, 11), (13, 12), (12, 13), (12, 8), (12, 12), (13, 9),
                   (13, 11), (14, 10)):
        px_set(im, x, y + o, ink)
    for (x, y) in ((12, 7), (13, 8), (14, 9), (6, 9), (8, 9)):
        px_set(im, x, y - 1 + o, shine) if y - 1 + o > 2 else None
    return im


GHOSTS = {
    "feather": """
................
............#...
..........###...
.........####...
........####....
.......####.....
......####......
.....####.......
....####........
....###.........
...###..........
...##...........
..#.............
.#..............
................
................
""",
    "head": """
................
................
..........####..
.........#####..
........######..
........######..
.......######...
......######....
.....######.....
....#####.......
...##...........
..##............
.##.............
................
................
................
""",
    "potion": """
................
......####......
.......##.......
.......##.......
......####......
.....######.....
....########....
...##########...
...##########...
...##########...
...##########...
...##########...
....########....
.....######.....
................
................
""",
}


def ghost(name):
    rows = [r for r in GHOSTS[name].strip("\n").split("\n")]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "#":
                im.putpixel((x, y), (58, 40, 26, 120))
    return im


STATS = {
    "damage": """
......#.
.....#a.
....#a..
.b.#a...
..ba....
..bb....
.b..b...
b.......
""",
    "speed": """
........
.aaa....
....a...
.aaaaa#.
....a...
.aaa....
........
........
""",
    "draw": """
..a.....
..ab....
..a.b...
..a..b..
..a..b..
..a.b...
..ab....
..a.....
""",
    "trait": """
...a....
...a....
.aaaaa..
..aaa...
..a.a...
.a...a..
........
........
""",
    "count": """
........
.a...a..
..a.a...
...a....
..a.a...
.a...a..
........
........
""",
}


def stat_icon(name):
    rows = STATS[name].strip("\n").split("\n")
    im = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    cols = {"#": C(INK[2]), "a": C(INK[0]), "b": C(INK[1])}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in cols:
                im.putpixel((x, y), cols[ch])
    return im


def vial_glass():
    """16 x 50 over the liquid: highlights on the left, graduation ticks on the right, all partly see-through."""
    im = Image.new("RGBA", (16, 50), (0, 0, 0, 0))
    for y in range(6, 40):
        im.putpixel((3, y), (255, 255, 255, 120))
        if 9 <= y <= 30:
            im.putpixel((4, y), (255, 255, 255, 60))
    for k in range(5):                                                # every 4 doses (8 px), from the bottom
        y = 41 - 8 * k
        im.putpixel((12, y), (235, 245, 248, 170))
        im.putpixel((11, y), (235, 245, 248, 110))
    im.putpixel((5, 41), (255, 255, 255, 90))
    im.putpixel((6, 42), (255, 255, 255, 70))
    return im


def vial_liquid():
    """10 x 34 in greys (tinted): the meniscus on top, darker at the walls, a lighter core."""
    im = Image.new("RGBA", (10, 34), (0, 0, 0, 0))
    for y in range(34):
        for x in range(10):
            v = 205
            if x in (0, 9):
                v = 150
            elif x in (1, 8):
                v = 180
            elif x in (3, 4):
                v = 230
            if y == 0:
                v = 255 if 1 <= x <= 8 else 205
            elif y == 1:
                v = min(255, v + 20)
            im.putpixel((x, y), (v, v, v, 235))
    return im


def small_sprites(sheet):
    pip = Image.new("RGBA", (5, 4), (0, 0, 0, 0))
    for (x, y, v) in ((0, 1, 255), (1, 0, 255), (2, 0, 235), (3, 0, 215), (1, 1, 225), (2, 1, 205), (3, 1, 185),
                      (4, 1, 165), (0, 2, 200), (1, 2, 170), (2, 2, 150), (1, 3, 140)):
        pip.putpixel((x, y), (v, v, v, 255))
    sheet.alpha_composite(pip, REGIONS["pip"][:2])
    drop = Image.new("RGBA", (3, 4), (0, 0, 0, 0))
    for (x, y, v) in ((1, 0, 230), (0, 1, 200), (1, 1, 255), (2, 1, 180), (0, 2, 190), (1, 2, 220), (2, 2, 160),
                      (1, 3, 170)):
        drop.putpixel((x, y), (v, v, v, 255))
    sheet.alpha_composite(drop, REGIONS["drop"][:2])
    splash = Image.new("RGBA", (5, 2), (0, 0, 0, 0))
    for (x, y, v) in ((0, 0, 220), (4, 0, 220), (1, 1, 200), (2, 1, 240), (3, 1, 200)):
        splash.putpixel((x, y), (v, v, v, 255))
    sheet.alpha_composite(splash, REGIONS["splash"][:2])
    for f in range(2):
        sp = Image.new("RGBA", (5, 5), (0, 0, 0, 0))
        c, core = C("#ffd65a"), C("#fffbe0")
        if f == 0:
            for (x, y) in ((2, 0), (2, 1), (0, 2), (1, 2), (3, 2), (4, 2), (2, 3), (2, 4)):
                sp.putpixel((x, y), c)
        else:
            for (x, y) in ((1, 1), (3, 1), (1, 3), (3, 3)):
                sp.putpixel((x, y), c)
        sp.putpixel((2, 2), core)
        sheet.alpha_composite(sp, (REGIONS["sparkle"][0] + 5 * f, REGIONS["sparkle"][1]))


CELL = {"heads": (22, 0), "coats": (22, 0), "vanes": (30, 0), "ghosts": (16, 0), "stats": (8, 0), "sparkle": (5, 0),
        "buttons": (0, 20)}


def cell(name, i=0):
    """Sprite i of a strip: (u, v, w, h). Strips run left to right, except the buttons, which are stacked."""
    u, v, w, h = REGIONS[name]
    if name not in CELL:
        return u, v, w, h
    dw, dh = CELL[name]
    return (u + dw * i, v, dw, h) if dw else (u, v + dh * i, w, dh)


def sheet():
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    im.alpha_composite(panel(), (0, 0))
    im.alpha_composite(shaft(WOOD), REGIONS["shaft"][:2])
    im.alpha_composite(shaft(GILT), REGIONS["shaft_gilded"][:2])
    for i, h in enumerate(("flint", "iron", "gold", "gunpowder")):
        hs = head_sprite(h)
        im.alpha_composite(hs, cell("heads", i)[:2])
        im.alpha_composite(coat_mask(hs), cell("coats", i)[:2])
    for i, v in enumerate(("feather", "parrot", "golden", "eagle")):
        im.alpha_composite(vane_sprite(v), cell("vanes", i)[:2])
    for i, s in enumerate(("normal", "hover", "running", "running_hover", "disabled")):
        im.alpha_composite(button(s), cell("buttons", i)[:2])
    for i, g in enumerate(("feather", "head", "potion")):
        im.alpha_composite(ghost(g), cell("ghosts", i)[:2])
    for i, s in enumerate(("damage", "speed", "draw", "trait", "count")):
        im.alpha_composite(stat_icon(s), cell("stats", i)[:2])
    small_sprites(im)
    im.alpha_composite(vial_glass(), REGIONS["vial_glass"][:2])
    im.alpha_composite(vial_liquid(), REGIONS["vial_liquid"][:2])
    return im


# --------------------------------------------------------------------------------------------- mock-up
def crop(sh, name, i=0):
    u, v, w, h = cell(name, i)
    return sh.crop((u, v, u + w, v + h))


def tint(im, rgb, alpha=1.0):
    im = im.copy()
    tr, tg, tb = rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            px[x, y] = (r * tr // 255, g * tg // 255, b * tb // 255, int(a * alpha))
    return im


def mockup(sh, items=None, doses=11, colour=0x9F2DC8, head=1, vane=1, quill=0x2F5FD0, stage=1.0, gilded=False):
    """The screen at 1x as the Java side draws it mid-craft (no text): pass item icons as {slot: image}."""
    im = Image.new("RGBA", (W + 40, H + 20), (24, 22, 30, 255))
    ox, oy = 20, 10
    im.alpha_composite(sh.crop((0, 0, W, H)), (ox, oy))
    for (x, y) in TUBE:
        im.putpixel((ox + x, oy + y), C("#%06x" % colour))
    h = 2 * doses
    if h:
        liq = tint(crop(sh, "vial_liquid").crop((0, 0, 10, h)), colour)
        im.alpha_composite(liq, (ox + AT["liquid_x"], oy + AT["liquid_bottom"] - h))
    im.alpha_composite(crop(sh, "vial_glass"), (ox + 148, oy + 17))
    sx = int(-50 * (1 - min(1, stage / 0.2)))
    im.alpha_composite(crop(sh, "shaft_gilded" if gilded else "shaft"), (ox + AT["shaft"][0] + sx, oy + AT["shaft"][1]))
    if stage > 0.4:
        v = crop(sh, "vanes", vane)
        im.alpha_composite(tint(v, quill) if vane == 1 else v, (ox + AT["vanes"][0], oy + AT["vanes"][1]))
    if stage > 0.2:
        im.alpha_composite(crop(sh, "heads", head), (ox + AT["head"][0], oy + AT["head"][1]))
    if stage > 0.7:
        im.alpha_composite(tint(crop(sh, "coats", head), colour, 0.8), (ox + AT["head"][0], oy + AT["head"][1]))
    im.alpha_composite(tint(crop(sh, "drop"), colour), (ox + 124, oy + 28))
    im.alpha_composite(crop(sh, "buttons", 2), (ox + 10, oy + 67))
    for i in range(3):
        im.alpha_composite(tint(crop(sh, "pip"), quill), (ox + 12 + 6 * i, oy + 40))
    for i in range(3):
        im.alpha_composite(crop(sh, "stats", i), (ox + 56, oy + 62 + 9 * i))
    for slot, (x, y) in {"feather": (12, 21), "head": (12, 46), "coat": (148, 70), "out": (117, 66),
                         "card": (37, 63)}.items():
        if items and slot in items:
            im.alpha_composite(items[slot], (ox + x, oy + y))
        elif slot in ("feather", "head", "coat"):
            im.alpha_composite(crop(sh, "ghosts", ("feather", "head", "coat").index(slot)), (ox + x, oy + y))
    return im


def mockups(sh, out):
    """Four arrows mid-craft, side by side at 3x."""
    combos = [dict(head=0, vane=0, doses=0, stage=0.6), dict(head=1, vane=1, quill=0xE23A2E, colour=0x87A363, doses=9),
              dict(head=2, vane=2, gilded=True, colour=0xF2C14A, doses=3), dict(head=3, vane=3, doses=14)]
    ims = [mockup(sh, **c) for c in combos]
    w, h = ims[0].size
    big = Image.new("RGBA", (w * 2, h * 2))
    for i, m in enumerate(ims):
        big.alpha_composite(m, ((i % 2) * w, (i // 2) * h))
    big.resize((w * 6, h * 6), Image.NEAREST).save(out / "fletching_gui_mock_3x.png")


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    s = sheet()
    s.resize((768, 768), Image.NEAREST).save(out / "fletching_gui_sheet_3x.png")
    mockups(s, out)
    print("ok")
