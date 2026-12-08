#!/usr/bin/env python3
"""The elixirs' 32 x 32 slot icons (Winterworks Hexes & Havoc; mods/winterworks/docs/ROUND_2.md section 8): the
Elixir Bottle, the Soul Elixir, the Elixir of Greed and the Cursed Elixir, in the first version's design (commit
779c685) drawn at twice the size and finished like their 3D models (examples/src/elixir_flasks.py).

    python examples/src/elixir_icons.py                  # write textures/item/<name>.png (+ .mcmeta) into the mod
    python examples/src/elixir_icons.py --preview DIR    # also an 8x contact sheet of every frame in DIR

The flask: a soul-gem finial on a gold cap; under it the cork, sealed with coloured wax that runs down over the gold
lip; a glass neck with a turn of gold wire; a gold collar; a round glass belly with a gold band round its widest part,
set with a soul gem in a gold bezel; a gold foot. Light from the top left, every edge a darker shade of its own
material (no black outline), flat clusters of colour, no dithering. The glass above the liquid (and the whole empty
bottle) is see-through, as in the first version.

Each filled elixir is animated (8 frames, 4 ticks each): a glint runs along the liquid's skin and down the glass, and
the motif moves: the Soul Elixir's little soul bobs (white head, two dark eyes, a curling cyan tail; motes rise round
it), the Elixir of Greed's bubbles rise through the molten gold over a sunk coin, the Cursed Elixir's soul-blue vein
writhes through the gold. The empty bottle is still.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"

GOLD = ["#3b1608", "#6a2c0c", "#9c4f12", "#c97e1b", "#e8ad2f", "#fad55a", "#fff1a8", "#fffbe6"]
SOUL = ["#0a1230", "#0f2a55", "#11507a", "#0f8199", "#1cb4c4", "#4fe3e0", "#b4fff5", "#ffffff"]
DULL = ["#141c26", "#1f2d3a", "#2e4352", "#3f5a68", "#58777f", "#7c9a9e", "#a3bcbc", "#c8dada"]
CORK = ["#3e2516", "#5c3a22", "#7f5532", "#a37346", "#c99a6b", "#e2bf8e"]
# the glass's rim, dark (bottom right) to lit (top left), and the see-through glass (rgba)
RIM = ["#3e566e", "#58779f", "#7aa2cc", "#a9cbe8", "#d8ecfa", "#ffffff"]
AIR = ["#86a0b84c", "#b2c8da48", "#d2e4f050", "#eef8ff90", "#ffffffd0"]
LIQUIDS = {
    "soul": ["#0e2d4c", "#1d5680", "#2f86ad", "#53b4cf", "#8fdbe6", "#c4f3f4", "#ecfffd"],
    "greed": ["#4e1d06", "#8a3c0c", "#c97316", "#f0ad2a", "#ffda62", "#ffe68c", "#fff6c8"],
}
WAX = {
    "soul": ["#0b1428", "#132a4a", "#1c406c", "#285a8e", "#3d7ab0", "#6aa6d4"],
    "greed": ["#2c0610", "#4e0c18", "#741424", "#9a1e2c", "#c03a36", "#e26a48"],
    "cursed": ["#0e0814", "#1c1026", "#2c1a3a", "#40264f", "#583668", "#7a5288"],
}
KINDS = {
    "elixir_bottle": {"liquid": None, "wax": None},
    "soul_elixir": {"liquid": "soul", "wax": "soul"},
    "elixir_of_greed": {"liquid": "greed", "wax": "greed"},
    "cursed_elixir": {"liquid": "greed", "wax": "cursed"},
}
FRAMES, FRAMETIME = 8, 4

# ---------------------------------------------------------------------- the silhouette (half-widths about x = 15.5)
FINIAL = 0                   # rows 0-3
CAP_TOP, CAP, WAX_ROW, CORK_ROW, LIP_ROW = 4, (5, 6), 7, 8, 9
NECK = (10, 13)
COLLAR = (14, 15)
# the belly: the first version's onion, 24 wide and 14 tall: shoulders sloping out at 45 degrees from the collar to
# the band round its widest part, and in again to the foot
BELLY = {16: 8, 17: 9, 18: 10, 19: 11, 20: 12, 21: 12, 22: 12, 23: 12, 24: 12, 25: 12, 26: 11, 27: 10, 28: 9, 29: 8}
BAND = (22, 23)
SURFACE = 18                 # the liquid's skin
FOOT, FOOT_BASE = 30, 31
CX, CY, RX, RY = 16.0, 23.0, 12.5, 7.0
LIGHT = (-0.5, -0.55, 0.67)


def span(hw):
    return 16 - hw, 15 + hw


def rgba(c):
    c = c.lstrip("#")
    if len(c) == 6:
        c += "ff"
    return tuple(int(c[i:i + 2], 16) for i in range(0, 8, 2))


class Canvas:
    def __init__(self):
        self.px = [[None] * 32 for _ in range(32)]

    def set(self, x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            self.px[y][x] = c

    def get(self, x, y):
        return self.px[y][x] if 0 <= x < 32 and 0 <= y < 32 else None

    def stamp(self, x0, y0, art, key):
        for dy, row in enumerate(art):
            for dx, ch in enumerate(row):
                if ch != ".":
                    self.set(x0 + dx, y0 + dy, key[ch])

    def image(self):
        im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        for y in range(32):
            for x in range(32):
                if self.px[y][x]:
                    im.putpixel((x, y), rgba(self.px[y][x]))
        return im


def lit(x, y):
    """The light on the belly at pixel (x, y), as on a sphere lit from the top left: -1..1."""
    nx = (x + 0.5 - CX) / RX
    ny = (y + 0.5 - CY) / RY
    nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
    L = math.sqrt(sum(c * c for c in LIGHT))
    return (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / L


def metal_row(cv, y, hw, ramp, lift=0):
    """A row of a round metal piece lit from the left: a lit rim, a highlight, the body, the shade, a dark right edge
    (the darker shade of the metal itself)."""
    x0, x1 = span(hw)
    n = x1 - x0
    for x in range(x0, x1 + 1):
        u = (x - x0) / max(n, 1)
        t = 4 if u < 0.1 else 6 if u < 0.3 else 5 if u < 0.52 else 4 if u < 0.72 else 3 if u < 0.9 else 2
        cv.set(x, y, ramp[max(0, min(len(ramp) - 1, t + lift))])


def gold_piece(cv, rows, hw):
    """Gold rows: the top row lit, the bottom row shaded."""
    for i, y in enumerate(rows):
        lift = 1 if i == 0 and len(rows) > 1 else (-1 if i == len(rows) - 1 and len(rows) > 1 else 0)
        metal_row(cv, y, hw, GOLD, lift)


GEM_KEY = lambda gem: {"W": gem[7], "w": gem[6], "v": gem[5], "E": gem[4], "t": gem[3], "m": gem[2]}  # noqa: E731
BEZEL = ["..fe..", ".fWvd.", "gWwvtc", "ewvtmb", ".dtmc.", "..cb.."]


def band(cv, gem):
    gold_piece(cv, list(BAND), BELLY[BAND[0]])
    cv.stamp(13, BAND[0] - 2, BEZEL, {"f": GOLD[5], "e": GOLD[4], "g": GOLD[6], "d": GOLD[3], "c": GOLD[2],
                                       "b": GOLD[1], **GEM_KEY(gem)})


def draw_base(kind, f):
    k = KINDS[kind]
    full = k["liquid"] is not None
    liq = LIQUIDS[k["liquid"]] if full else None
    gem = SOUL if full else DULL
    cv = Canvas()
    # ------------------------------------------------------------------ the finial: a soul gem on its point
    tw = full and f in (0, 1)           # it twinkles at the top of the loop
    cv.stamp(14, 0, [".WE.", "WwvE", "vvtm", ".tm."] if not tw else [".WW.", "WWwv", "wvtm", ".tm."], GEM_KEY(gem))
    # ------------------------------------------------------------------ the cap and its top step
    gold_piece(cv, [CAP_TOP], 2)
    gold_piece(cv, list(CAP), 4)
    # ------------------------------------------------------------------ the wax seal over the cork, or the bare cork
    if k["wax"]:
        wax = WAX[k["wax"]]
        metal_row(cv, WAX_ROW, 3, wax, 0)
        metal_row(cv, CORK_ROW, 2, CORK, -1)
        gold_piece(cv, [LIP_ROW], 4)
        # the wax runs down over the cork and the lip in rounded drips, a lit bead at each tip
        for x, length in ((13, 2), (15, 1), (17, 3), (18, 2)):
            for d in range(length):
                tip = d == length - 1
                c = (wax[4] if x < 16 else wax[3]) if tip else (wax[3] if x < 16 else wax[2])
                cv.set(x, CORK_ROW + d, c)
    else:
        metal_row(cv, WAX_ROW, 2, CORK, 0)
        metal_row(cv, CORK_ROW, 2, CORK, -1)
        gold_piece(cv, [LIP_ROW], 4)
    # ------------------------------------------------------------------ the glass neck
    for y in range(NECK[0], NECK[1] + 1):
        x0, x1 = span(3)
        cv.set(x0, y, RIM[4])
        cv.set(x1, y, RIM[1])
        cv.set(x0 + 1, y, AIR[3])
        for x in range(x0 + 2, x1):
            cv.set(x, y, AIR[2] if x < 16 else AIR[1])
    # ------------------------------------------------------------------ the collar
    gold_piece(cv, list(COLLAR), 6)
    # ------------------------------------------------------------------ the belly: rim, liquid or air
    rows = sorted(BELLY)
    for y in rows:
        x0, x1 = span(BELLY[y])
        for x in range(x0, x1 + 1):
            ring = x in (x0, x1) or y == rows[-1] or (y > rows[0] and (x < span(BELLY[y - 1])[0]
                                                                         or x > span(BELLY[y - 1])[1]))
            # the top row: rim only on the shoulders either side of the collar; under it the glass curves in
            ring = ring or (y == rows[0] and not span(6)[0] <= x <= span(6)[1])
            i = lit(x, y)
            if ring:
                cv.set(x, y, RIM[4] if i > 0.55 else RIM[3] if i > 0.2 else RIM[2] if i > -0.1 else RIM[1]
                       if i > -0.45 else RIM[0])
            elif full and y > SURFACE:
                t = 5 if i > 0.88 else 4 if i > 0.62 else 3 if i > 0.3 else 2 if i > 0.02 else 1
                cv.set(x, y, liq[t])
            elif full and y == SURFACE:
                cv.set(x, y, liq[5] if i > 0.45 else liq[4])
            else:
                cv.set(x, y, AIR[2] if i > 0.45 else AIR[1] if i > 0.05 else AIR[0])
    if not full:
        # the empty bottle's back wall: the far rim's curve low in the belly, a glint on the far side
        for x in range(8, 24):
            cv.set(x, 27, AIR[0])
        for x in range(11, 21):
            cv.set(x, 28, AIR[0])
        cv.set(21, 19, AIR[3])
        cv.set(22, 20, AIR[3])
    # the sheen: a streak inside the lit left wall, following its curve, and a short one beside it
    for y in range(19, 28):
        if y not in BAND:
            cv.set(span(BELLY[y])[0] + 2, y, AIR[4] if not full else liq[6])
    for y in (19, 20):
        cv.set(span(BELLY[y])[0] + 4, y, AIR[3] if not full else liq[6])
    # ------------------------------------------------------------------ the band round the widest part, its gem
    band(cv, gem)
    # ------------------------------------------------------------------ the foot
    metal_row(cv, FOOT, 4, GOLD, 0)
    metal_row(cv, FOOT_BASE, 6, GOLD, -1)
    return cv


# ---------------------------------------------------------------------- the motifs, frame by frame
def soul_motif(cv, f):
    liq = LIQUIDS["soul"]
    dy = [0, 0, 1, 1, 1, 0, 0, 0][f]
    # its head above the band: white, two dark eyes
    cv.stamp(17, 18 + dy, [".xWx.", "xeWex", "xWWWx", ".xWx."], {"W": SOUL[7], "x": SOUL[6], "e": liq[0]})
    # its tail curling below the band, swaying
    sway = [0, 0, 1, 1, 1, 0, 0, 0][f]
    cv.stamp(17 + sway, 24, ["..uv.", ".u...", "..u.."], {"u": SOUL[5], "v": SOUL[4]})
    # motes rising on the left
    for x, y0 in ((8, 27), (11, 21)):
        y = y0 - (f % 4)
        if SURFACE < y <= 28 and y not in BAND:
            cv.set(x, y, SOUL[6])


def greed_motif(cv, f):
    liq = LIQUIDS["greed"]
    # a coin sunk to the bottom, tipped: a bright face, a dark rim
    cv.stamp(15, 26, [".bggb.", "bgxxgb", ".bbbb."], {"g": GOLD[6], "x": GOLD[7], "b": GOLD[2]})
    # slow fat bubbles: one rising on the left, one on the right half a loop behind
    for x, phase in ((9, 0), (20, 4)):
        y = 28 - ((f + phase) % FRAMES)
        if SURFACE < y - 1 and y not in BAND and y - 1 not in BAND:
            cv.stamp(x, y - 1, [".x", "xy"], {"x": liq[6], "y": liq[5]})
    # the skin flashes where they burst
    if f in (7, 3):
        x = 9 if f == 7 else 20
        cv.set(x, SURFACE, liq[6])
        cv.set(x + 1, SURFACE, liq[6])


def cursed_motif(cv, f):
    # the soul-blue vein: an S from the shoulder to the foot, writhing (its curve shifts a pixel back and forth)
    w = [0, 1, 1, 0, 0, -1, -1, 0][f]
    upper = [(20, 19), (19, 19), (18, 20), (17, 20), (16, 21), (15, 21)]
    lower = [(13, 24), (13, 25), (14, 26), (15, 26), (16, 27), (17, 27)]
    for n, (x, y) in enumerate(upper):
        xx = x + (w if n < 3 else 0)
        cv.set(xx, y, SOUL[6] if n % 2 == 0 else SOUL[5])
        cv.set(xx + 1, y, SOUL[4])
    for n, (x, y) in enumerate(lower):
        xx = x - (w if n > 2 else 0)
        cv.set(xx, y, SOUL[5] if n % 2 else SOUL[6])
        cv.set(xx - 1, y, SOUL[4] if n > 0 else SOUL[3])


def glint(cv, kind, f):
    """The shimmer: a bright pair of pixels runs along the liquid's skin, left to right, once a loop."""
    liq = LIQUIDS[KINDS[kind]["liquid"]]
    x0, x1 = span(BELLY[SURFACE])
    x = x0 + 2 + f * (x1 - x0 - 4) // FRAMES
    cv.set(x, SURFACE, liq[6])
    if x + 1 < x1:
        cv.set(x + 1, SURFACE, liq[6])


def frames(kind):
    out = []
    full = KINDS[kind]["liquid"] is not None
    for f in range(FRAMES if full else 1):
        cv = draw_base(kind, f)
        if kind == "soul_elixir":
            soul_motif(cv, f)
        elif kind == "elixir_of_greed":
            greed_motif(cv, f)
        elif kind == "cursed_elixir":
            cursed_motif(cv, f)
        if full:
            glint(cv, kind, f)
            band(cv, SOUL)          # the band and its gem stay in front of the motifs
        out.append(cv.image())
    return out


OUT: dict[str, Image.Image] = {}
JSON: dict[str, dict] = {}
ANIM: dict[str, list] = {}
for _kind in KINDS:
    _fr = frames(_kind)
    _rel = f"textures/item/{_kind}.png"
    ANIM[_rel] = _fr
    if len(_fr) == 1:
        OUT[_rel] = _fr[0]
    else:
        _strip = Image.new("RGBA", (32, 32 * len(_fr)), (0, 0, 0, 0))
        for _i, _im in enumerate(_fr):
            _strip.alpha_composite(_im, (0, 32 * _i))
        OUT[_rel] = _strip
        JSON[_rel + ".mcmeta"] = {"animation": {"frametime": FRAMETIME}}


def write_all():
    """Nothing of the icons any more: winterworks_icons32.py draws the elixirs' 32 x 32 particles (their slots show the
    3D flasks); these 32 x 32 drawings stay for the hex previews."""
    from winterworks_vanilla_icons import OWNED
    for rel, im in OUT.items():
        if rel in OWNED or rel + ".mcmeta" in OWNED:
            continue
        p = ASSETS / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        im.save(p)
    for kind in KINDS:          # a still icon leaves no stale animation behind
        if f"textures/item/{kind}.png" in OWNED:
            continue
        meta = ASSETS / f"textures/item/{kind}.png.mcmeta"
        if f"textures/item/{kind}.png.mcmeta" in JSON:
            meta.write_text(json.dumps(JSON[f"textures/item/{kind}.png.mcmeta"], indent=2) + "\n")
        elif meta.exists():
            meta.unlink()


def contact(dst, scale=8):
    bg = [(40, 40, 48, 255), (148, 148, 156, 255)]
    rows = list(ANIM.items())
    W = 32 * scale * FRAMES + 8 * (FRAMES + 1)
    H = (32 * scale + 8) * len(rows) * 2 + 8
    sheet = Image.new("RGBA", (W, H), (24, 24, 30, 255))
    for r, (rel, fr) in enumerate(rows):
        for b, col in enumerate(bg):
            for i, im in enumerate(fr):
                tile = Image.new("RGBA", (32, 32), col)
                tile.alpha_composite(im)
                tile = tile.resize((32 * scale, 32 * scale), Image.NEAREST)
                sheet.paste(tile, (8 + i * (32 * scale + 8), 8 + (2 * r + b) * (32 * scale + 8)))
    sheet.save(dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preview", help="write an 8x contact sheet here")
    a = ap.parse_args()
    write_all()
    if a.preview:
        Path(a.preview).mkdir(parents=True, exist_ok=True)
        contact(Path(a.preview) / "elixir_icons.png")
    print("wrote", ", ".join(sorted(OUT)))


if __name__ == "__main__":
    main()
