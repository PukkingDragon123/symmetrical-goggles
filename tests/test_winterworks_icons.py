"""The soul glint and the cursed / hexed books (mods/winterworks/docs/ROUND_2.md section 1) and the weapons' 16 x 16
icons (section 2): the committed textures are exactly what their generators draw, and they keep the pixel-art rules
(the weapon icons: no black or near-black outline, vanilla's darker shade of the bordering colour instead)."""
import json
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/src"))

import weapon_icons  # noqa: E402
import winterworks_hex_art as hex_art  # noqa: E402
import winterworks_soul_art as soul_art  # noqa: E402

ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"
BOOKS = ["cursed_book", "cursed_book_sin", "hexed_book_lesser", "hexed_book_sin", "hexed_book_hidden"]


def same(a: Image.Image, path: Path) -> bool:
    b = Image.open(path).convert("RGBA")
    return a.convert("RGBA").size == b.size and a.convert("RGBA").tobytes() == b.tobytes()


class SoulArtTest(unittest.TestCase):
    def test_glint_is_pixel_art_at_item_scale(self):
        item = soul_art.OUT["textures/misc/soul_glint_item.png"]
        entity = soul_art.OUT["textures/misc/soul_glint_entity.png"]
        self.assertEqual(item.size, (16, 16))       # one texel = one pixel of a 16 px item (client.hex.SoulGlint)
        self.assertEqual(entity.size, (32, 16))     # one texel = one pixel of a 64 x 32 armour texture
        for rel in ("textures/misc/soul_glint_item.png", "textures/misc/soul_glint_entity.png"):
            im = soul_art.OUT[rel]
            self.assertLessEqual(len(set(im.getdata())), 5, f"{rel}: black + 4 soul tones only")
            self.assertTrue(same(im, ASSETS / rel), rel)

    def test_books_are_32px_and_animated(self):
        for name in BOOKS:
            rel = f"textures/item/{name}.png"
            frames = hex_art.ANIM[rel]
            self.assertTrue(8 <= len(frames) <= 16, name)
            for f in frames:
                self.assertEqual(f.size, (32, 32), name)
                self.assertLessEqual({p[3] for p in f.getdata()}, {0, 255}, name)
            self.assertTrue(same(hex_art.OUT[rel], ASSETS / rel), rel)
            anim = json.loads((ASSETS / f"{rel}.mcmeta").read_text())["animation"]
            self.assertTrue(2 <= anim["frametime"] <= 4, name)
            self.assertFalse(anim.get("interpolate", False), name)
            # every frame keeps the book's silhouette except where its own motion leaves it (cursed_book's wisps)
            base = {i for i, p in enumerate(frames[0].getdata()) if p[3]}
            for f in frames[1:]:
                mask = {i for i, p in enumerate(f.getdata()) if p[3]}
                self.assertLessEqual(len(base ^ mask), 8, name)



class WeaponIconTest(unittest.TestCase):
    """No black outlines on the weapons' GUI icons (the user: "No black outline")."""
    # icon texture -> (generator module, how to get its image)
    ICONS = {
        "fang_dagger": ("winterworks_cold_art", lambda m: m.OUT["textures/item/fang_dagger.png"]),
        "snowball_launcher": ("winterworks_art", lambda m: m.OUT["textures/item/snowball_launcher.png"]),
        "obsidian_shield_icon": ("obsidian_shield", lambda m: m.icon_image()),
        "monolith_wand_icon": ("monolith_wand", lambda m: m.icon_image()),
        "lionfish_dart": ("lionfish_dart", lambda m: m.icon_image()),
    }

    def test_no_black_outline_pixels(self):
        for name in self.ICONS:
            im = Image.open(ASSETS / f"textures/item/{name}.png").convert("RGBA")
            self.assertEqual(im.size, (16, 16), name)
            self.assertLessEqual({p[3] for p in im.getdata()}, {0, 255}, f"{name}: no half-transparent pixels")
            dark = weapon_icons.dark_edges(im)
            self.assertEqual(dark, [], f"{name}: black or near-black outline pixels (x, y, rgba): {dark}")

    def test_icons_are_what_their_generators_draw(self):
        import importlib
        for name, (module, get) in self.ICONS.items():
            self.assertTrue(same(get(importlib.import_module(module)), ASSETS / f"textures/item/{name}.png"), name)

    def test_the_added_outline_is_a_shade_never_black(self):
        grid = ["." * 16] * 6 + ["......" + "kk" + "WW" + "......"] * 4 + ["." * 16] * 6
        for dark in ("#000000", "#07040d", "#1a0f05", "#2a1d44"):
            im = weapon_icons.icon(grid, {"k": dark, "W": "#e6e5e8"})
            self.assertEqual(weapon_icons.dark_edges(im), [], dark)
        # the outline follows the bordered colour's hue: round violet obsidian it is violet, not grey
        im = weapon_icons.icon(grid, {"k": "#372756", "W": "#372756"})
        r, g, b, _ = im.getpixel((5, 7))
        self.assertTrue(b > r > g, (r, g, b))
        # and the lit top-left side is lighter than the shaded bottom-right side
        im = weapon_icons.icon(grid, {"k": "#a2a1a8", "W": "#a2a1a8"})
        self.assertGreater(weapon_icons.luma(im.getpixel((7, 5))), weapon_icons.luma(im.getpixel((7, 10))))


if __name__ == "__main__":
    unittest.main()
