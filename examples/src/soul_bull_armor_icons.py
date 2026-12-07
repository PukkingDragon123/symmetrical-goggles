#!/usr/bin/env python3
"""The Soul Bull armour icons, 16 x 16 (Winterworks; the user's rule: mod item icons in exact vanilla style): Iron,
Golden and Diamond Soul Bull Armor.

    python examples/src/soul_bull_armor_icons.py                  # write textures/item/<metal>_soul_bull_armor.png
    python examples/src/soul_bull_armor_icons.py --preview DIR    # also an 8x sheet of the three in DIR

An original design in the manner of vanilla's horse armour icons (studied for style only; no pixel copied): the bull's
armour seen from the side, facing left. A chanfron over the low head with a ridge, an eye hole and a curved horn guard;
a crinet of lames up the neck to the hump; a broad barding of two riveted plates over the shoulder and flank, cut away
in an arch over the belly. One shape and one tone map, recoloured per metal (seven tones, the same ramps as the worn
armour, examples/src/soul_bull.py ARMOR_RAMPS): light from the top left, a lit rim inside the top and left edges, a
shaded rim inside the bottom and right ones, and an outline in the metal's own darkest shade, never black.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ITEMS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks/textures/item"

RAMPS = {
    "iron": ["#2f3236", "#4a4e54", "#6b7077", "#8e939a", "#b4b8bd", "#d6d9dc", "#f4f5f6"],
    "golden": ["#4a2304", "#7c3f08", "#b0650c", "#dc9a17", "#f4c434", "#fde46d", "#fffbd0"],
    "diamond": ["#073436", "#0f5c5e", "#178a89", "#2bb8b0", "#4fdcd1", "#9cf2ea", "#e6fffb"],
}

# regions: H chanfron, h horn guard, e eye hole, N crinet (neck lames), B barding, r rivet
SHAPE = [
    "................",
    "................",
    "........BBBB....",
    "......NNBBBBBB..",
    "..h..NNNBBBBBBB.",
    ".hh.NNNNBrBBBrBB",
    ".hHHNNNBBBBBBBBB",
    ".HHHHNNBBBBBBBBB",
    "HHHHHHNBBBBBBBBB",
    "HHeHHH.BBBBBBBBB",
    "HHHHHH.BrBBBBrBB",
    ".HHHH..BBBBBBBBB",
    ".HHH...BBB...BBB",
    "..H....BB.....BB",
    ".......B........",
    "................",
]
SEAM_X = 11          # the seam between the barding's two plates


def tone_map():
    H, W = len(SHAPE), len(SHAPE[0])
    at = lambda x, y: SHAPE[y][x] if 0 <= x < W and 0 <= y < H else "."  # noqa: E731
    out = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            c = at(x, y)
            if c == ".":
                continue
            empty = lambda dx, dy: at(x + dx, y + dy) == "."  # noqa: E731
            if c == "e":
                out[y][x] = 0
                continue
            if c == "r":   # a rivet: a bright head
                out[y][x] = 6
                continue
            if empty(1, 0) or empty(0, 1):
                out[y][x] = 0                                  # the outline, shaded side
                continue
            if empty(-1, 0) or empty(0, -1):
                out[y][x] = 1                                  # the outline, lit side
                continue
            region = "B" if c == "r" else c
            t = 4 if y < 8 else 3                              # top light
            if empty(-1, -1) or empty(-2, 0) or empty(0, -2):
                t = 5                                          # the lit rim inside the top and left edges
            if empty(1, 1) or empty(2, 0) or empty(0, 2):
                t = 2                                          # the shaded rim inside the bottom and right edges
            if region == "h":
                t = 6 if at(x, y - 1) == "." else 4
            elif region == "H":
                if at(x - 1, y) in ".h" and at(x, y - 1) == ".":
                    t = 6
                if x == 3 and 7 <= y <= 10:
                    t = 5                                      # the ridge down the face
                elif x == 4 and 7 <= y <= 10:
                    t = 2
            elif region == "N":
                if (x - y) % 3 == 0:
                    t = 2                                      # the seams between lames
                elif (x - y) % 3 == 2:
                    t = max(t, 5)                              # each lame's lit leading edge
            elif region == "B":
                if at(x - 1, y) in "NH":
                    t = 1                                      # the seam where the barding meets the neck
                elif x == SEAM_X:
                    t = 1
                elif x == SEAM_X + 1 and y < 9:
                    t = max(t, 5)
                elif at(x + 1, y) == "r" or at(x, y + 1) == "r":
                    t = min(t, 3)                              # a darker plate round each rivet head
                elif at(x - 1, y - 1) == "r" or at(x, y - 1) == "r":
                    t = 1                                      # the rivet's shadow
                if (x, y) in ((9, 3), (8, 4)):
                    t = 6                                      # glints on the plates' lit corners
            out[y][x] = t
    return out


def icon(metal):
    ramp = RAMPS[metal]
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(tone_map()):
        for x, t in enumerate(row):
            if t is not None:
                c = ramp[t].lstrip("#")
                img.putpixel((x, y), (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    icons = {m: icon(m) for m in RAMPS}
    from winterworks_vanilla_icons import OWNED   # the 32 x 32 icons: winterworks_icons32.py draws those
    for m, im in icons.items():
        p = ITEMS / f"{m}_soul_bull_armor.png"
        if f"textures/item/{m}_soul_bull_armor.png" in OWNED:
            continue
        im.save(p)
        print("wrote", p.relative_to(ROOT))
    if a.preview:
        sheet = Image.new("RGBA", (16 * 3 * 8 + 4 * 8 * 2, 16 * 8), (139, 139, 139, 255))
        for i, im in enumerate(icons.values()):
            sheet.paste(im.resize((128, 128), Image.NEAREST), (i * (128 + 32), 0), im.resize((128, 128), Image.NEAREST))
        Path(a.preview).mkdir(parents=True, exist_ok=True)
        sheet.save(Path(a.preview) / "soul_bull_armor_icons.png")


if __name__ == "__main__":
    main()
