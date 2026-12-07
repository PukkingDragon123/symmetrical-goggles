"""The parrots' art (mods/winterworks/docs/feathers/PARROTS.md): the committed textures are exactly what
examples/src/winterworks_parrot_art.py draws, the rare parrot textures keep vanilla's parrot layout, and the tinted
feather icon keeps the icon rules for every breed's colour (no near-black edge, the lit edge lighter than the shaded one,
hard alpha)."""
import statistics
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/src"))

import winterworks_parrot_art as art  # noqa: E402

ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def luma(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def edges(im: Image.Image):
    """(lit, shaded) silhouette pixels: those with an empty neighbour to the top/left, and to the bottom/right."""
    px = im.load()
    op = {(x, y): px[x, y] for x in range(im.width) for y in range(im.height) if px[x, y][3]}
    lit = [op[k] for k in op if (k[0] - 1, k[1]) not in op or (k[0], k[1] - 1) not in op]
    shaded = [op[k] for k in op if (k[0] + 1, k[1]) not in op or (k[0], k[1] + 1) not in op]
    return op, lit, shaded


class ParrotArtTest(unittest.TestCase):
    def test_committed_textures_are_the_generators(self):
        for rel, im in art.outputs().items():
            with self.subTest(rel=rel):
                got = Image.open(ASSETS / rel).convert("RGBA")
                self.assertEqual(got.size, im.size)
                self.assertEqual(got.tobytes(), im.convert("RGBA").tobytes(), f"{rel} differs: run winterworks_parrot_art.py")

    def test_parrot_textures_fill_vanillas_layout(self):
        # every breed's texture is 32 x 32 and paints the same box texels (the crest, a cut-out plane at texture
        # offset 2,18, is each breed's own shape)
        masks = set()
        crest = {(x, y) for x in range(0, 12) for y in range(18, 28)}
        for breed in ("albino", "lutino", "hyacinth", "scarlet", "golden"):
            im = Image.open(ASSETS / f"textures/entity/parrot/parrot_{breed}.png").convert("RGBA")
            self.assertEqual(im.size, (32, 32))
            masks.add(frozenset((x, y) for x in range(32) for y in range(32) if im.getpixel((x, y))[3] and (x, y) not in crest))
            alphas = set(im.getchannel("A").tobytes())
            self.assertTrue(alphas <= {0, 255}, f"{breed}: hard alpha only")
        self.assertEqual(len(masks), 1, "all breeds cover the same texels")

    def test_feather_icon_keeps_the_icon_rules_for_every_colour(self):
        for name, colour in art.FEATHER_COLORS.items():
            with self.subTest(breed=name):
                op, lit, shaded = edges(art.feather_icon(colour))
                dark = [c for c in lit + shaded if luma(c) < 44]
                self.assertFalse(dark, f"{name}: near-black edge pixels {dark[:3]}")
                self.assertGreater(statistics.mean(map(luma, lit)) - statistics.mean(map(luma, shaded)), 2,
                                   f"{name}: the top-left edge should be lighter than the bottom-right")
                self.assertTrue(4 <= len(set(op.values())) <= 12, f"{name}: 4-12 colours")
        _, lit, shaded = edges(art.golden_feather())
        self.assertGreater(statistics.mean(map(luma, lit)) - statistics.mean(map(luma, shaded)), 2)

    def test_feather_masks_cover_the_feather_once(self):
        # the four tinted masks and the quill never overlap and together draw the whole feather
        layers = ["parrot_feather", "parrot_feather_shade", "parrot_feather_light", "parrot_feather_rim", "parrot_feather_quill"]
        seen = {}
        for layer in layers:
            im = Image.open(ASSETS / f"textures/item/{layer}.png").convert("RGBA")
            for y in range(16):
                for x in range(16):
                    if im.getpixel((x, y))[3]:
                        self.assertNotIn((x, y), seen, f"{layer} overlaps {seen.get((x, y))} at {(x, y)}")
                        seen[(x, y)] = layer
        want = {(x, y) for y, row in enumerate(art.FEATHER) for x, t in enumerate(row) if t != "."}
        self.assertEqual(set(seen), want)


if __name__ == "__main__":
    unittest.main()
