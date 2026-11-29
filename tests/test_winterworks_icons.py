"""The Winterworks Icons pack, the soul glint and the cursed / hexed books (mods/winterworks/docs/ROUND_2.md section 1):
the committed textures are exactly what their generators draw, and they keep the pixel-art rules."""
import json
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/src"))

import winterworks_hex_art as hex_art  # noqa: E402
import winterworks_icon_pack as pack  # noqa: E402
import winterworks_soul_art as soul_art  # noqa: E402

ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"
BOOKS = ["cursed_book", "cursed_book_sin", "hexed_book_lesser", "hexed_book_sin", "hexed_book_hidden"]


def same(a: Image.Image, path: Path) -> bool:
    b = Image.open(path).convert("RGBA")
    return a.convert("RGBA").size == b.size and a.convert("RGBA").tobytes() == b.tobytes()


class IconPackTest(unittest.TestCase):
    def test_pack_matches_generator(self):
        for rel, im in pack.OUT.items():
            path = pack.TEX / f"{rel}.png"
            self.assertTrue(path.exists(), rel)
            self.assertTrue(same(im, path), f"{rel} differs from winterworks_icon_pack.py: regenerate the pack")
        on_disk = {str(p.relative_to(pack.TEX))[:-4] for p in pack.TEX.rglob("*.png")}
        self.assertEqual(on_disk, set(pack.OUT), "stale or missing icons in the pack")

    def test_pack_metadata(self):
        meta = json.loads((pack.PACK / "pack.mcmeta").read_text())
        self.assertEqual(meta["pack"]["pack_format"], 34)          # Minecraft 1.21.1
        self.assertTrue((pack.PACK / "pack.png").exists())

    def test_icons_are_crisp_pixel_art(self):
        for rel, im in pack.OUT.items():
            self.assertEqual(im.size, (16, 16), rel)
            px = list(im.convert("RGBA").getdata())
            alphas = {p[3] for p in px}
            if rel not in pack.CATEGORY["potions"]:      # only glass may be see-through (its glints)
                self.assertLessEqual(alphas, {0, 255}, f"{rel}: semi-transparent pixels (no anti-aliasing)")
            colours = {p for p in px if p[3]}
            self.assertGreater(len(colours), 1, rel)
            self.assertLessEqual(len(colours), 28, f"{rel}: too many colours for a 16 px icon")

    def test_required_sets(self):
        need = ["item/book", "item/writable_book", "item/written_book", "item/enchanted_book", "item/knowledge_book",
                "item/bamboo_raft", "item/bamboo_chest_raft", "item/mangrove_propagule", "block/azalea_top",
                "block/flowering_azalea_side", "block/wither_rose", "block/torchflower", "item/pitcher_plant",
                "block/spore_blossom", "block/sunflower_front", "block/lilac_top", "block/peony_top",
                "block/rose_bush_top"]
        for wood in ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry"):
            need += [f"item/{wood}_boat", f"item/{wood}_chest_boat"]
            if wood != "mangrove":
                need.append(f"block/{wood}_sapling")
        for flower in ("dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "red_tulip", "orange_tulip",
                       "white_tulip", "pink_tulip", "oxeye_daisy", "cornflower", "lily_of_the_valley"):
            need.append(f"block/{flower}")
        for rel in need:
            self.assertIn(rel, pack.OUT)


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


if __name__ == "__main__":
    unittest.main()
