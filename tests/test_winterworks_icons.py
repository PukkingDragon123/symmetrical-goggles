"""The soul glint and the cursed / hexed books (mods/winterworks/docs/ROUND_2.md section 1):
the committed textures are exactly what their generators draw, and they keep the pixel-art rules."""
import json
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/src"))

import elixir_icons  # noqa: E402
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


class ElixirIconTest(unittest.TestCase):
    def test_elixirs_are_32px_first_version_flasks(self):
        for name in ("elixir_bottle", "soul_elixir", "elixir_of_greed", "cursed_elixir"):
            rel = f"textures/item/{name}.png"
            frames = elixir_icons.ANIM[rel]
            self.assertTrue(same(elixir_icons.OUT[rel], ASSETS / rel), rel)
            meta = ASSETS / f"{rel}.mcmeta"
            self.assertEqual(meta.exists(), len(frames) > 1, name)      # the filled ones shimmer, the empty one is still
            if len(frames) > 1:
                self.assertTrue(2 <= json.loads(meta.read_text())["animation"]["frametime"] <= 4, name)
            for f in frames:
                self.assertEqual(f.size, (32, 32), name)
                # no black outline: every opaque pixel is a colour of its own material, never near-black
                dark = [p for p in f.getdata() if p[3] == 255 and max(p[:3]) < 40]
                self.assertEqual(dark, [], name)
            base = {i for i, p in enumerate(frames[0].getdata()) if p[3]}
            for f in frames[1:]:
                self.assertEqual({i for i, p in enumerate(f.getdata()) if p[3]}, base, name)   # one silhouette


if __name__ == "__main__":
    unittest.main()
