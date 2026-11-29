"""16 x 16 pixel-art icons for the Winterworks weapons (mods/winterworks/docs/ROUND_2.md section 2: every weapon is a 3D
model in the hands and a flat 16 x 16 icon in slots, the vanilla trident approach).

Used by lionfish_dart.py, netherite_spear.py, monolith_wand.py and obsidian_shield.py (all in this folder). An icon is
a hand-drawn grid, one character per pixel ('.' empty), and a key from characters to colours; a 1 px outline in a dark
shade of the weapon's own colour is added round everything (4-neighbour, so diagonal steps stay crisp). Light from the
top left, no anti-aliasing.
"""
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ITEM_DIR = os.path.join(ROOT, "mods", "winterworks", "src", "main", "resources", "assets", "winterworks", "textures",
                        "item")


def rgba(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def icon(grid, key, outline, outline_on=True):
    """The icon image from `grid` (16 strings of 16 characters) and `key` (character -> '#rrggbb'). `outline` is the
    outline colour; characters already in the grid are never overwritten."""
    g = [list(row) for row in grid]
    assert len(g) == 16 and all(len(r) == 16 for r in g), [len(r) for r in g]
    out = [r[:] for r in g]
    if outline_on:
        for y in range(16):
            for x in range(16):
                if g[y][x] == "." and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] != "."
                                          for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    out[y][x] = "\0"
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(out):
        for x, ch in enumerate(row):
            if ch == "\0":
                im.putpixel((x, y), rgba(outline))
            elif ch != ".":
                im.putpixel((x, y), rgba(key[ch]))
    return im


def save(im, name, item_dir=ITEM_DIR, preview=None, background=(40, 40, 48, 255)):
    """Writes textures/item/<name>.png (and an 8x preview into `preview`, if given); returns the path."""
    os.makedirs(item_dir, exist_ok=True)
    path = os.path.join(item_dir, name + ".png")
    im.save(path)
    print(path)
    if preview:
        os.makedirs(preview, exist_ok=True)
        sheet = Image.new("RGBA", (160, 160), background)
        sheet.alpha_composite(im.resize((128, 128), Image.NEAREST), (16, 16))
        sheet.save(os.path.join(preview, name + "_x8.png"))
    return path
