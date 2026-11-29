"""The Monolith Wand's particle textures (Winterworks, mods/winterworks/docs/END_UPDATE.md section 17), 16 x 16 pixel art:

    python examples/src/monolith_wand_fx.py [--preview DIR]

* wand_mote_0..3: a mote of the Monolith's violet energy, from a bright white-hearted star to a dim violet speck (the
  game plays the frames as it ages); a round mote with a plus-shaped glint, crisp texels, no blur.
* wand_rune_0..7: rune glyphs of violet light (the same original 5 x 7 carved alphabet as the wand's targeting ring,
  client.endgear.WandFx.GLYPHS): pale strokes with a 1-texel violet glow round them.

Written to mods/winterworks/src/main/resources/assets/winterworks/textures/particle/ (the particle JSONs come from
tools/data_end_gear.py).
"""
import argparse
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "mods", "winterworks", "src", "main", "resources", "assets", "winterworks", "textures", "particle")

CRYING = ["#3a0b6e", "#5a12a0", "#7a1fd0", "#9a3cf0", "#b866ff", "#d397ff", "#ecc9ff", "#fbf0ff"]

GLYPHS = [
    ["#.#.#", "#.#.#", "#####", "..#..", "..#..", ".###.", "..#.."],
    [".....", ".###.", "#.#.#", ".###.", "..#..", "..#..", ".###."],
    ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    ["..#..", ".#.#.", "#.#.#", ".#.#.", "..#..", "..#..", "#####"],
    ["..#..", "..#..", "#.#.#", "#####", "#.#.#", "..#..", "..#.."],
    ["#####", "#.#.#", "#.#.#", ".....", "..#..", ".###.", "#.#.#"],
    ["..#..", ".###.", "#.#.#", "..#..", "..#..", ".#.#.", "#...#"],
    ["####.", "...#.", ".#.#.", ".#.#.", ".###.", ".#...", ".#..."],
]


def rgba(c, a=255):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (a,)


def mote(frame):
    """A round mote with a plus-shaped glint: white heart, lilac body, violet rim; smaller and dimmer each frame."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    rings = [  # (radius, colour) from the outside in, per frame
        [(4.6, CRYING[3]), (3.4, CRYING[5]), (2.2, CRYING[6]), (1.2, CRYING[7])],
        [(3.8, CRYING[3]), (2.7, CRYING[5]), (1.6, CRYING[6]), (0.8, CRYING[7])],
        [(3.0, CRYING[2]), (2.0, CRYING[4]), (1.0, CRYING[6])],
        [(2.2, CRYING[1]), (1.2, CRYING[3])],
    ][frame]
    for y in range(16):
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            col = None
            for r, c in rings:
                if d <= r:
                    col = c
            if col:
                im.putpixel((x, y), rgba(col))
    # the glint: a plus of light through the middle, longer on the brighter frames
    arm = [6, 5, 3, 0][frame]
    for k in range(-arm, arm + 1):
        for (x, y) in ((7 + k, 7), (8 + k, 8), (7, 7 + k), (8, 8 + k)):
            if 0 <= x < 16 and 0 <= y < 16 and im.getpixel((x, y))[3] == 0:
                im.putpixel((x, y), rgba(CRYING[4] if abs(k) > arm // 2 else CRYING[6]))
    return im


def rune(glyph):
    """A glyph of light: strokes 2 x 2 texels (pale lilac, lit top-left), a 1-texel violet glow round them."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    h, w = len(glyph), len(glyph[0])
    ox, oy = (16 - w * 2) // 2, (16 - h * 2) // 2
    strokes = set()
    for y in range(h):
        for x in range(w):
            if glyph[y][x] == "#":
                for dx in (0, 1):
                    for dy in (0, 1):
                        strokes.add((ox + x * 2 + dx, oy + y * 2 + dy))
    for (x, y) in strokes:
        lit = (x - 1, y) not in strokes or (x, y - 1) not in strokes
        im.putpixel((x, y), rgba(CRYING[7] if lit else CRYING[6]))
    for (x, y) in list(strokes):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, y + dy)
            if p not in strokes and 0 <= p[0] < 16 and 0 <= p[1] < 16 and im.getpixel(p)[3] == 0:
                im.putpixel(p, rgba(CRYING[3], 200))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", default=None)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    ims = []
    for f in range(4):
        im = mote(f)
        im.save(os.path.join(OUT, f"wand_mote_{f}.png"))
        ims.append(im)
    for k, g in enumerate(GLYPHS):
        im = rune(g)
        im.save(os.path.join(OUT, f"wand_rune_{k}.png"))
        ims.append(im)
    print(OUT)
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        sheet = Image.new("RGBA", (len(ims) * 136 + 8, 144), (28, 24, 38, 255))
        for i, im in enumerate(ims):
            sheet.alpha_composite(im.resize((128, 128), Image.NEAREST), (8 + i * 136, 8))
        sheet.save(os.path.join(a.preview, "wand_fx_x8.png"))


if __name__ == "__main__":
    main()
