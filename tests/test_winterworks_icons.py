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



class WeaponIconTest(unittest.TestCase):
    """No black outlines on the weapons' GUI icons (the user: "No black outline")."""
    # icon texture -> (size, generator module, how to get its image); add each weapon icon here as it is redrawn
    ICONS = {
        "obsidian_shield_icon": (32, "obsidian_shield", lambda m: m.icon_image()),
        "monolith_bulwark_icon": (32, "monolith_bulwark", lambda m: m.icon_image()),
        "monolith_plate": (32, "monolith_bulwark", lambda m: m.plate_icon_image()),
        "monolith_crest": (32, "monolith_bulwark", lambda m: m.crest_icon_image()),
    }

    def test_no_black_outline_pixels(self):
        for name, (size, _, _) in self.ICONS.items():
            im = Image.open(ASSETS / f"textures/item/{name}.png").convert("RGBA")
            self.assertEqual(im.size, (size, size), name)
            self.assertLessEqual({p[3] for p in im.getdata()}, {0, 255}, f"{name}: no half-transparent pixels")
            dark = weapon_icons.dark_edges(im)
            self.assertEqual(dark, [], f"{name}: black or near-black outline pixels (x, y, rgba): {dark}")

    def test_icons_are_what_their_generators_draw(self):
        import importlib
        for name, (_, module, get) in self.ICONS.items():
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


class VanillaIconsTest(unittest.TestCase):
    """The Amberwood wood set is vanilla's oak set recoloured at atlas build time (winterworks_vanilla_icons.py)."""

    @classmethod
    def setUpClass(cls):
        import winterworks_vanilla_icons as icons
        cls.icons = icons
        cls.res = ROOT / "mods/winterworks/src/main/resources"

    def test_committed_pngs_match_the_generator(self):
        for rel, im in self.icons.images().items():
            self.assertTrue(same(im, ASSETS / rel), rel)

    def test_palettes_line_up_with_their_keys(self):
        for f in self.icons.FAMILIES:
            key = Image.open(ASSETS / f"textures/{self.icons.PALETTES}/{f.name}_key.png").convert("RGBA")
            self.assertEqual(key.height, 1, f.name)
            colours = [p[:3] for p in key.getdata()]
            self.assertEqual(len(set(colours)), len(colours), f"{f.name}: a key colour twice")
            self.assertTrue(all(p[3] == 255 for p in key.getdata()), f.name)
            for p in f.perms:
                pal = Image.open(ASSETS / f"textures/{self.icons.PALETTES}/{f.name}_{p}.png")
                self.assertEqual(pal.size, key.size, f"{f.name}_{p}")

    def test_atlas_holds_every_family_and_keeps_the_others(self):
        body = json.loads((self.res / "assets/minecraft/atlases/blocks.json").read_text())
        types = [s["type"] for s in body["sources"]]
        self.assertIn("winterworks:glow_mask", types)            # the Harvester's glow masks stay
        self.assertIn("winterworks:overlay", types)              # the cracked eggs
        keys = {s.get("palette_key") for s in body["sources"]}
        for f in self.icons.FAMILIES:
            self.assertIn(f"winterworks:{self.icons.PALETTES}/{f.name}_key", keys)

    def test_item_models_point_at_sprites_that_will_exist(self):
        sprites = {f.sprite(t, p) for f in self.icons.FAMILIES for t in f.textures for p in f.perms}
        for name in [*self.icons.ICONS, *self.icons.EGGS, *self.icons.DRAWN32]:
            model = json.loads((ASSETS / f"models/item/{name}.json").read_text())
            for tex in model["textures"].values():
                ns, path = tex.split(":")
                if "_winterworks_" in path:
                    self.assertIn(tex, sprites, name)
                elif ns == "winterworks" and name not in self.icons.EGGS:
                    self.assertTrue((ASSETS / f"textures/{path}.png").exists(), tex)
            self.assertFalse((ASSETS / f"textures/item/{name}.png").exists() and name in self.icons.ICONS,
                             f"{name}: the old drawn icon is still there")

    def test_only_the_wood_set_is_recoloured(self):
        self.assertEqual(set(self.icons.ICONS), {"amberwood_boat", "amberwood_chest_boat", "amberwood_sign",
                                                 "amberwood_hanging_sign", "amberwood_door"})
        self.assertEqual([f.name for f in self.icons.FAMILIES], ["oak"])

    def test_block_items_show_their_3d_models(self):
        for name, parent in self.icons.THREE_D.items():
            model = json.loads((ASSETS / f"models/item/{name}.json").read_text())
            self.assertEqual(model["parent"], parent, name)
            self.assertIn("gui", model["display"], name)
            self.assertFalse((ASSETS / f"textures/item/{name}.png").exists(), name)

    def test_other_art_scripts_no_longer_write_them(self):   # (the 32 px icons and the recoloured ones)
        import tempfile
        import winterworks_ocean_art as ocean
        self.assertIn("textures/item/raw_anglerfish.png", ocean.OUT)          # still drawn, for its own previews
        with tempfile.TemporaryDirectory() as tmp:
            ocean.write_all(Path(tmp))
            for rel in self.icons.OWNED:
                self.assertFalse((Path(tmp) / rel).exists(), rel)
            self.assertTrue(any(Path(tmp).rglob("*.png")))                       # the rest is still written


class Icons32Test(unittest.TestCase):
    """Every other icon is an original 32 x 32 design (examples/src/winterworks_icons32.py)."""

    @classmethod
    def setUpClass(cls):
        import winterworks_icons32 as icons32
        import winterworks_vanilla_icons as icons
        cls.icons32, cls.icons = icons32, icons

    def test_the_two_scripts_agree_on_the_list(self):
        self.assertEqual(set(self.icons32.ICONS), set(self.icons.DRAWN32))

    def test_committed_icons_match_the_specs(self):
        for name in self.icons32.ICONS:
            im = self.icons32.render(name)
            self.assertEqual(im.size, (32, 32), name)
            self.assertLessEqual({p[3] for p in im.getdata()}, {0, 255}, name)   # crisp: no soft edges
            self.assertTrue(same(im, ASSETS / f"textures/item/{name}.png"), name)
            model = json.loads((ASSETS / f"models/item/{name}.json").read_text())
            self.assertEqual(model["textures"]["layer0"], f"winterworks:item/{name}", name)

    def test_no_elixirs(self):     # their own owner draws those
        self.assertFalse({"soul_elixir", "elixir_of_greed", "cursed_elixir", "elixir_bottle"} & set(self.icons32.ICONS))


def dark_edge_pixels(im, limit=38):
    """Opaque pixels on the silhouette (a fully transparent 4-neighbour, or the image border) darker than ~15 %
    value: a black or near-black outline. Vanilla outlines in a darker shade of the item's own colour instead."""
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    out = []
    for y in range(h):
        for x in range(w):
            p = px[x, y]
            if p[3] < 128 or max(p[:3]) >= limit:
                continue
            if x in (0, w - 1) or y in (0, h - 1) or any(px[x + dx, y + dy][3] == 0
                                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.append((x, y))
    return out


class NoBlackOutlineTest(unittest.TestCase):
    """The user's rule: no icon in the mod has a black or near-black outline."""
    # weapon icons (being redone by the weapons owner) and particle-only textures of 3D items (never a GUI icon)
    ELSEWHERE = {"fang_dagger", "snowball_launcher", "netherite_spear_icon", "monolith_wand_icon",
                 "obsidian_shield_icon", "end_glider_icon", "lionfish_dart", "withered_glaive", "locomotive",
                 "dragon_locomotive", "fox_cart",
                 "zombie_cart"}

    def test_drawn_icons(self):
        for path in sorted((ASSETS / "textures/item").rglob("*.png")):
            if "icon_marks" in path.parts or path.stem in self.ELSEWHERE:
                continue                     # marks are layers: checked on the finished icons below
            im = Image.open(path).convert("RGBA")
            w = im.width
            for f in range(max(1, im.height // w)):
                dark = dark_edge_pixels(im.crop((0, f * w, w, (f + 1) * w)))
                self.assertFalse(dark, f"{path.name} frame {f}: near-black outline at {dark[:6]}")

    def test_icons_restyled_from_vanilla(self):
        import winterworks_vanilla_icons as icons
        try:
            game = icons.Game()              # the game's own textures, from the Gradle cache (study only)
        except SystemExit:
            self.skipTest("no minecraft-client.jar in the Gradle cache")
        for name, layers in icons.ICONS.items():
            dark = dark_edge_pixels(icons.layers(game, layers))
            self.assertFalse(dark, f"{name}: near-black outline at {dark[:6]}")

    def test_spawn_eggs(self):
        """Vanilla's spawn egg template tinted by our colours (registry/*.java): its rim is a shade of the primary."""
        import re
        import winterworks_vanilla_icons as icons
        try:
            game = icons.Game()
        except SystemExit:
            self.skipTest("no minecraft-client.jar in the Gradle cache")

        def tint(im, c):
            out = im.copy()
            px = out.load()
            k = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
            for y in range(out.height):
                for x in range(out.width):
                    p = px[x, y]
                    px[x, y] = tuple(p[i] * k[i] // 255 for i in range(3)) + (p[3],)
            return out
        egg = re.compile(r"SpawnEggItem\(\w+\.(\w+), 0x([0-9A-Fa-f]{6}), 0x([0-9A-Fa-f]{6})")
        java = ROOT / "mods/winterworks/src/main/java/dev/lowpix/winterworks/registry"
        found = 0
        for path in java.glob("*.java"):
            for m in egg.finditer(path.read_text()):
                im = tint(game.tex("item/spawn_egg"), m.group(2))
                im.alpha_composite(tint(game.tex("item/spawn_egg_overlay"), m.group(3)))
                found += 1
                self.assertFalse(dark_edge_pixels(im), f"{m.group(1)} spawn egg: near-black rim")
        self.assertGreater(found, 10)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


class TurtleVanillaTest(unittest.TestCase):
    """Turtles keep vanilla's look, and the Turtle Shell diving set is textured turtle in the vanilla turtle's palette: no
    brass, prismarine only as small accents, no flat areas (mods/winterworks/docs/OCEAN_UPDATE.md sections 4 and 5)."""

    def test_vanilla_draws_turtles(self):
        java = ROOT / "mods/winterworks/src/main/java/dev/lowpix/winterworks"
        self.assertNotIn("EntityType.TURTLE", (java / "client/oceanmob/OceanMobClient.java").read_text())
        self.assertFalse(list(java.rglob("SeaTurtle*Model*.java")) + list(java.rglob("SeaTurtleRenderer.java")))
        self.assertFalse(list(ASSETS.rglob("sea_turtle*")))
        self.assertFalse(list((ROOT / "examples").rglob("sea_turtle*")))
        mixins = json.loads((ROOT / "mods/winterworks/src/main/resources/winterworks.mixins.json").read_text())
        self.assertIn("oceanmob.client.TurtleModelMixin", mixins["client"])     # the hide tuck on vanilla's model

    def test_gear_icons_and_layers_in_the_vanilla_turtle_palette(self):
        import winterworks_ocean_art as ocean
        import turtle_shell_armor as gear
        allowed = {rgb(h) for h in ocean.TSG32.values()}
        prism = {rgb(h) for h in gear.RAMPS["prism"]}
        for piece in ("helmet", "chestplate", "leggings", "boots"):
            rel = f"textures/item/turtle_shell_{piece}.png"
            im = ocean.OUT[rel].convert("RGBA")
            self.assertEqual(im.size, (32, 32), rel)
            self.assertTrue(same(im, ASSETS / rel), rel)
            colours = {p[:3] for p in im.getdata() if p[3]}
            self.assertLessEqual(colours, allowed, rel)
            px = [p[:3] for p in im.getdata() if p[3]]
            green = sum(1 for p in px if p[1] > p[0] + 10 and p[1] > p[2])
            self.assertGreater(green, 0.5 * len(px), f"{rel}: mostly turtle green and olive")
            teal = sum(1 for p in px if p in prism)
            self.assertLess(teal, (0.25 if piece == "helmet" else 0.08) * len(px), f"{rel}: prismarine accents only")
            self.assertGreaterEqual(len(colours), 18, f"{rel}: textured, not flat")
        for n in (1, 2):
            rel = f"textures/models/armor/turtle_shell_layer_{n}.png"
            self.assertTrue(same(ocean.OUT[rel], ASSETS / rel), rel)
            px = [p[:3] for p in ocean.OUT[rel].convert("RGBA").getdata() if p[3]]
            self.assertLess(sum(1 for p in px if p in prism), 0.02 * len(px), rel)
            self.assertGreaterEqual(len(set(px)), 15, f"{rel}: textured, not flat")

    def test_gear_model_texture_has_no_brass(self):
        import turtle_shell_armor as gear
        self.assertNotIn("brass", gear.RAMPS)
        allowed = {rgb(h) for ramp in gear.RAMPS.values() for h in ramp}
        im = Image.open(ASSETS / "textures/entity/turtle_shell_armor.png").convert("RGBA")
        px = [p[:3] for p in im.getdata() if p[3]]
        self.assertLessEqual(set(px), allowed)
        prism = {rgb(h) for h in gear.RAMPS["prism"]}
        self.assertLess(sum(1 for p in px if p in prism), 0.08 * len(px), "prismarine accents only")


if __name__ == "__main__":
    unittest.main()
