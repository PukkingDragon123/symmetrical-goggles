"""The Withered Javelin's icons (mods/winterworks/docs/FIXES_0_4.md "The Withered Javelin"): the committed textures are
exactly what examples/src/withered_javelin_icons.py draws, and they keep the pixel-art rules (32 x 32, hard edges,
never a black outline)."""
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/src"))

import withered_javelin_icons as icons  # noqa: E402

ITEMS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks/textures/item"


def pixels(im):
    return list(im.convert("RGBA").getdata())


class JavelinIconsTest(unittest.TestCase):
    def test_committed_icons_match_the_generator(self):
        for name, im in icons.icons().items():
            committed = Image.open(ITEMS / f"{name}.png").convert("RGBA")
            self.assertEqual(committed.size, (32, 32), name)
            self.assertEqual(committed.tobytes(), im.convert("RGBA").tobytes(), f"{name}: re-run withered_javelin_icons.py")

    def test_pixel_art_rules(self):
        for name, im in icons.icons().items():
            px = pixels(im)
            self.assertLessEqual({p[3] for p in px}, {0, 255}, f"{name}: no soft alpha")
            opaque = [p for p in px if p[3]]
            self.assertGreater(len(opaque), 120, f"{name}: a real silhouette")
            darkest = min(0.299 * r + 0.587 * g + 0.114 * b for r, g, b, _ in opaque)
            self.assertGreater(darkest, 30, f"{name}: no black (outlines are a darker shade of their colour)")
            self.assertLessEqual(len({p[:3] for p in opaque}), 32, f"{name}: a small palette, no noise")

    def test_heat_glows_hotter(self):
        ims = icons.icons()
        teal = []
        for s in range(4):
            name = "withered_javelin_icon" + (f"_heat_{s}" if s else "")
            teal.append(sum(1 for r, g, b, a in pixels(ims[name]) if a and g > r + 40 and b > r + 40))
        # cold, it already burns a little (the blade's soul-fire edge glow, its runes, the caged flame: the 3D model's
        # look); every Soul Heat stack adds more
        self.assertGreater(teal[0], 0, "a cold javelin keeps its soul-fire glow")
        self.assertTrue(teal[0] < teal[1] < teal[2] < teal[3], teal)


if __name__ == "__main__":
    unittest.main()
