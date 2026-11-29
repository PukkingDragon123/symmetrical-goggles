"""The Winterworks block textures and small block models (examples/src/winterworks_blocks16.py, round 5)."""
import json
import sys
import unittest
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/src"))
ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"


def same(a, b):
    a, b = a.convert("RGBA"), Image.open(b).convert("RGBA")
    return a.size == b.size and ImageChops.difference(a, b).getbbox() is None


class Blocks16Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import winterworks_blocks16 as b16
        cls.b16 = b16

    def test_committed_textures_match_the_script(self):
        for name in self.b16.TEXTURES:
            im, meta = self.b16.build(name)
            self.assertTrue(same(im, ASSETS / f"textures/block/{name}.png"), name)
            mcmeta = ASSETS / f"textures/block/{name}.png.mcmeta"
            self.assertEqual(bool(meta), mcmeta.exists(), name)

    def test_sixteen_texels_a_face_and_small_palettes(self):
        for name in self.b16.TEXTURES:
            im, _ = self.b16.build(name)
            self.assertEqual(im.width, 16, name)
            self.assertEqual(im.height % 16, 0, name)
            frame = im.crop((0, 0, 16, 16)).convert("RGBA")
            colours = {p[:3] for p in frame.getdata() if p[3]}
            self.assertLessEqual(len(colours), 16, name)
            self.assertFalse(any(max(p[:3]) < 8 for p in frame.getdata() if p[3]), f"{name}: no black pixels")

    def test_the_icebreaker_horn_icon_matches(self):
        self.assertTrue(same(self.b16.icebreaker_horn_icon().image(), ASSETS / "textures/item/icebreaker_horn.png"))

    def test_models_are_legal_and_committed(self):
        from mc_blockmodel import Resources
        res = Resources([str(ASSETS.parents[1])])
        for key, fn in self.b16.MODELS.items():
            out = fn()
            many = all(isinstance(v, dict) and "elements" in v for v in out.values())
            for name, m in (out if many else {key: out}).items():
                on_disk = json.loads((ASSETS / f"models/block/{name}.json").read_text())
                self.assertEqual(on_disk, json.loads(json.dumps(m)), name)
                self.assertEqual(res.lint_model(f"winterworks:block/{name}"), [], name)

    def test_dead_textures_are_gone(self):
        for name in self.b16.DEAD:
            self.assertFalse((ASSETS / f"textures/block/{name}.png").exists(), name)


if __name__ == "__main__":
    unittest.main()
