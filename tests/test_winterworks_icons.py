"""The Winterworks icons (mods/winterworks/docs/ROUND_2.md sections 1, 9, 10 and 11): every 2D item icon is 16 x 16,
drawn by hand to the conventions measured on vanilla's own item art (mods/winterworks/docs/ICON_STYLE.md,
examples/src/winterworks_icons16.py): a vanilla-sized palette, a selective outline in a darker shade of the item's own
colour (never black), lit from the top left, textured rather than flat-filled. The committed textures are exactly what
their generators draw, weapons and the elixirs show their 3D models in slots, the books and the Wither Bone are
vanilla's recoloured with an emblem of ours on top, and the soul glint keeps its rules."""
import json
import re
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/src"))

import icon16_kit as kit  # noqa: E402
import weapon_icons  # noqa: E402
import winterworks_icons16 as icons16  # noqa: E402
import winterworks_soul_art as soul_art  # noqa: E402

ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"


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


class WeaponIconTest(unittest.TestCase):
    """Weapons, shields, the launcher, the glider and the elixirs draw their 3D models in slots; their 16 x 16 textures
    are the particles and the fallback while a model is missing."""
    PARTICLES = ["withered_javelin_icon", "monolith_wand_icon", "monolith_bulwark_icon",
                 "snowball_launcher", "end_glider_icon", "elixir_bottle", "soul_elixir", "elixir_of_greed",
                 "cursed_elixir", "fang_dagger"]
    JAVA = ROOT / "mods/winterworks/src/main/java/dev/lowpix/winterworks/client"
    RENDERERS = {"dagger/FangDaggerRenderer.java": "BLADE", "nether/WitheredJavelinRenderer.java": "SPEAR",
                 "endgear/MonolithWandRenderer.java": "BLADE", "endgear/MonolithBulwarkRenderer.java": "SHIELD",
                 "render/LauncherItemRenderer.java": "GUN",
                 "hex/ElixirFlaskRenderer.java": "BOTTLE"}

    def test_particles_are_16px_and_never_black_edged(self):
        for name in self.PARTICLES:
            im = Image.open(ASSETS / f"textures/item/{name}.png").convert("RGBA")
            self.assertEqual(im.size, (16, 16), name)
            self.assertFalse((ASSETS / f"textures/item/{name}.png.mcmeta").exists(), name)
            self.assertTrue(same(icons16.image(name), ASSETS / f"textures/item/{name}.png"), name)
            self.assertEqual(weapon_icons.dark_edges(im), [], name)

    def test_weapons_show_their_3d_models_in_slots(self):
        for rel, view in self.RENDERERS.items():
            src = (self.JAVA / rel).read_text()
            gui = src[src.index("ItemDisplayContext.GUI"):]
            self.assertIn(f"WeaponIcons.gui(", gui[:400], rel)          # the GUI branch draws the 3D model ...
            self.assertIn(f"WeaponIcons.{view}", gui[:400], rel)        # ... turned three-quarters
        models = ASSETS / "models/item"
        for name in ("fang_dagger", "withered_javelin", "monolith_wand", "monolith_bulwark",
                     "snowball_launcher", "elixir_bottle", "soul_elixir", "elixir_of_greed",
                     "cursed_elixir", "end_glider"):
            m = json.loads((models / f"{name}.json").read_text())
            self.assertEqual(m["parent"], "minecraft:builtin/entity", name)
            if name != "end_glider":
                self.assertEqual(m["gui_light"], "side", f"{name}: lit like a block in the GUI")
        self.assertFalse(list(models.glob("withered_javelin_icon_heat_*.json")))     # the 3D javelin shows its heat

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


class VanillaIconsTest(unittest.TestCase):
    """The Amberwood wood set, the cursed and hexed books and the Wither Bone are vanilla's oak set, enchanted book and
    bone recoloured at atlas build time (winterworks_vanilla_icons.py), with marks of ours layered on top."""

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
        for name in [*self.icons.ICONS, *self.icons.EGGS, *self.icons.DRAWN]:
            model = json.loads((ASSETS / f"models/item/{name}.json").read_text())
            for tex in model["textures"].values():
                ns, path = tex.split(":")
                if "_winterworks_" in path:
                    self.assertIn(tex, sprites, name)
                elif ns == "winterworks" and name not in self.icons.EGGS:
                    self.assertTrue((ASSETS / f"textures/{path}.png").exists(), tex)
            self.assertFalse((ASSETS / f"textures/item/{name}.png").exists() and name in self.icons.ICONS,
                             f"{name}: the old drawn icon is still there")

    BOOKS = {"cursed_book": "cursed_book", "cursed_book_sin": "cursed_book_sin", "hexed_book": "hexed_book_lesser",
             "hexed_book_sin": "hexed_book_sin", "hexed_book_hidden": "hexed_book_hidden"}   # item model -> its emblem

    def test_what_is_recoloured(self):
        self.assertEqual(set(self.icons.ICONS), {"amberwood_boat", "amberwood_chest_boat", "amberwood_sign",
                                                 "amberwood_hanging_sign", "amberwood_door", "wither_bone", *self.BOOKS})
        self.assertEqual([f.name for f in self.icons.FAMILIES], ["oak", "book", "bone"])

    def test_books_are_vanillas_book_with_an_animated_emblem(self):
        """Each book is vanilla's enchanted book, shape untouched, its cover and ribbon recoloured (a palette of its own),
        and one small emblem of ours as layer1 whose glow breathes: a strip of 16 x 16 frames with a .mcmeta."""
        covers = set()
        for name, emblem in self.BOOKS.items():
            model = json.loads((ASSETS / f"models/item/{name}.json").read_text())
            self.assertEqual(model["parent"], "minecraft:item/generated", name)
            layer0 = model["textures"]["layer0"]
            self.assertTrue(layer0.startswith("minecraft:item/enchanted_book_winterworks_"), name)
            covers.add(layer0)
            self.assertEqual(model["textures"]["layer1"], f"winterworks:item/icon_marks/{emblem}", name)
            strip = Image.open(ASSETS / f"textures/item/icon_marks/{emblem}.png").convert("RGBA")
            self.assertEqual(strip.width, 16, emblem)
            self.assertTrue(8 <= strip.height // 16 <= 16 and strip.height % 16 == 0, emblem)
            anim = json.loads((ASSETS / f"textures/item/icon_marks/{emblem}.png.mcmeta").read_text())["animation"]
            self.assertTrue(2 <= anim["frametime"] <= 4, emblem)
            self.assertFalse(anim.get("interpolate", False), emblem)
            frames = [strip.crop((0, i * 16, 16, i * 16 + 16)) for i in range(strip.height // 16)]
            shape = {i for i, p in enumerate(frames[0].getdata()) if p[3]}
            self.assertTrue(4 <= len(shape) <= 12, f"{emblem}: a small emblem, {len(shape)} px")
            for f in frames:   # the same few pixels in every frame, only their glow changes
                self.assertEqual({i for i, p in enumerate(f.getdata()) if p[3]}, shape, emblem)
                self.assertLessEqual({p[3] for p in f.getdata()}, {0, 255}, emblem)
            self.assertGreater(len({f.tobytes() for f in frames}), 1, f"{emblem}: it glows up and down")
            self.assertFalse((ASSETS / f"textures/item/{emblem}.png").exists(), f"{emblem}: the old drawn book is gone")
        self.assertEqual(len(covers), len(self.BOOKS), "each book its own cover")
        overrides = json.loads((ASSETS / "models/item/hexed_book.json").read_text())["overrides"]
        self.assertEqual([o["model"] for o in overrides], ["winterworks:item/hexed_book_sin", "winterworks:item/hexed_book_hidden"])

    def test_wither_bone_is_vanillas_bone_charred(self):
        model = json.loads((ASSETS / "models/item/wither_bone.json").read_text())
        self.assertEqual(model["textures"], {"layer0": "minecraft:item/bone_winterworks_withered",
                                             "layer1": "winterworks:item/icon_marks/wither_bone"})
        bone = next(f for f in self.icons.FAMILIES if f.name == "bone")
        pal = Image.open(ASSETS / f"textures/{self.icons.PALETTES}/bone_withered.png").convert("RGB")
        lumas = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in pal.getdata()]
        self.assertTrue(all(44 <= v <= 190 for v in lumas), f"charred black-grey, never black: {lumas}")
        self.assertEqual(lumas, sorted(lumas), "the bone's shading keeps its order")
        self.assertEqual(bone.textures, ["item/bone"])

    def test_marks_are_only_what_the_generator_draws(self):
        written = {p.relative_to(ASSETS).as_posix() for p in (ASSETS / "textures/item/icon_marks").iterdir()}
        want = {rel for rel in self.icons.images() if rel.startswith("textures/item/icon_marks/")}
        want |= {rel for rel in self.icons.metas() if rel.startswith("textures/item/icon_marks/")}
        self.assertEqual(written, want)

    def test_block_items_show_their_3d_models(self):
        for name, parent in self.icons.THREE_D.items():
            model = json.loads((ASSETS / f"models/item/{name}.json").read_text())
            self.assertEqual(model["parent"], parent, name)
            self.assertIn("gui", model["display"], name)
            self.assertFalse((ASSETS / f"textures/item/{name}.png").exists(), name)

    def test_other_art_scripts_no_longer_write_them(self):   # (the 16 px icons and the recoloured ones)
        import tempfile
        import winterworks_cold_art as cold
        self.assertIn("textures/item/fur_coat.png", cold.OUT)                 # still drawn, for its own previews
        with tempfile.TemporaryDirectory() as tmp:
            assets, cold.ASSETS = cold.ASSETS, Path(tmp)
            try:
                cold.write_all()
            finally:
                cold.ASSETS = assets
            for rel in self.icons.OWNED:
                self.assertFalse((Path(tmp) / rel).exists(), rel)
            self.assertTrue(any(Path(tmp).rglob("*.png")))                       # the rest is still written


def specks(im):
    """Single-pixel speckle: an opaque pixel unlike all eight of its neighbours while most of them share one colour (a
    lone dot in a flat field, what noise or random dithering leaves). Deliberate clusters, lines and glints of two
    pixels or more don't count."""
    px = im.convert("RGBA").load()
    w, h = im.size
    out = []
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            p = px[x, y]
            if not p[3]:
                continue
            nb = [px[x + dx, y + dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
            if all(q[3] for q in nb) and all(q != p for q in nb) and max(nb.count(q) for q in nb) >= 6:
                out.append((x, y))
    return out


class Icons16Test(unittest.TestCase):
    """Every 2D item icon is 16 x 16, hand-drawn to Mojang's item conventions (examples/src/winterworks_icons16.py, the
    numbers in mods/winterworks/docs/ICON_STYLE.md)."""

    @classmethod
    def setUpClass(cls):
        import winterworks_vanilla_icons as icons
        cls.icons = icons

    def test_the_two_scripts_agree_on_the_list(self):
        self.assertEqual(set(self.icons.DRAWN), set(icons16.MODELS))
        self.assertLessEqual(set(icons16.MODELS), set(icons16.ICONS))
        self.assertLessEqual(set(icons16.HANDHELD), set(icons16.MODELS))

    def test_committed_icons_match_the_drawings(self):
        for name in icons16.ICONS:
            self.assertTrue(same(icons16.image(name), ASSETS / f"textures/item/{name}.png"), name)
            meta = ASSETS / f"textures/item/{name}.png.mcmeta"
            want = icons16.mcmeta(name)
            self.assertEqual(json.loads(meta.read_text()) if meta.exists() else None, want, name)
        for name in icons16.MODELS:
            model = json.loads((ASSETS / f"models/item/{name}.json").read_text())
            self.assertEqual(model["textures"]["layer0"], f"winterworks:item/{name}", name)
            parent = "minecraft:item/handheld" if name in icons16.HANDHELD else "minecraft:item/generated"
            self.assertEqual(model["parent"], parent, name)

    def test_item_art_rules(self):
        """16 x 16, hard edges, a real silhouette, never black-edged, little single-pixel speckle, and every rule of
        ICON_STYLE.md (kit.RULES: a vanilla-sized palette, fill and span, a darker outline, the lit top-left edge, a
        textured inside, the highlight high up) unless the icon is excused one with a vanilla precedent."""
        for name in icons16.ICONS:
            for i, f in enumerate(icons16.frames(name)):
                self.assertEqual(f.size, (16, 16), name)
                px = list(f.getdata())
                self.assertLessEqual({p[3] for p in px}, {0, 255}, f"{name}: no soft alpha")
                self.assertGreater(sum(1 for p in px if p[3]), 40, f"{name}: a real silhouette")
                self.assertEqual(weapon_icons.dark_edges(f), [], f"{name}: a black or near-black outline")
                self.assertLessEqual(len(specks(f)), 2, f"{name}: single-pixel speckle at {specks(f)[:6]}")
                self.assertEqual(kit.problems(f, skip=icons16.EXCUSED.get(name, ())), [], f"{name} frame {i}")

    def test_colour_counts_stay_in_vanillas_range(self):
        """Vanilla's items use 4-12 colours (median 9; the enchanted book 19). Ours too: the median icon no richer
        than vanilla's richest ordinary item, and none past the enchanted book."""
        counts = sorted(kit.metrics(icons16.frames(n)[0])["colours"] for n in icons16.ICONS)
        self.assertGreaterEqual(counts[0], 4)
        self.assertLessEqual(counts[-1], 19)
        self.assertLessEqual(counts[len(counts) // 2], 12)

    def test_excuses_are_few_and_name_real_rules(self):
        for name, rules in icons16.EXCUSED.items():
            self.assertIn(name, icons16.ICONS)
            self.assertLessEqual(set(rules), set(kit.RULES), name)
            self.assertLessEqual(len(rules), 2, f"{name}: excused from too much to look like vanilla")
        self.assertLessEqual(sum(1 for r in icons16.EXCUSED.values() if r), len(icons16.ICONS) // 3)

    def test_every_icon_was_studied_beside_vanilla(self):
        for name in icons16.ICONS:
            self.assertTrue(icons16.STUDIED.get(name), name)

    def test_the_rules_fit_vanilla(self):
        """The rules are vanilla's own: most of the vanilla items the icons were studied beside pass them too (books,
        bottles, horse armour and the thinnest items are the documented exceptions). The near-black check is left
        out: it is the user's rule, stricter than vanilla, whose outlines go down to luma 13."""
        try:
            game = self.icons.Game()          # the game's own textures, from the Gradle cache (study only)
        except SystemExit:
            self.skipTest("no minecraft-client.jar in the Gradle cache")
        studied = sorted({v for vs in icons16.STUDIED.values() for v in vs})
        passed = [v for v in studied if not [p for p in kit.problems(game.tex(v if "/" in v else f"item/{v}"))
                                             if not p.startswith("black or near-black")]]
        self.assertGreaterEqual(len(passed) / len(studied), 0.65, sorted(set(studied) - set(passed)))

    def test_the_drawings_use_no_randomness(self):
        src = (ROOT / "examples/src/winterworks_icons16.py").read_text() + (ROOT / "examples/src/icon16_kit.py").read_text()
        self.assertNotIn("import random", src)
        self.assertNotIn("np.random", src)

    # Textures of 3D held-item models (not icons) that live under textures/item.
    MODEL_TEXTURES = {"falconers_glove_gauntlet"}

    def test_every_item_texture_is_16px(self):
        for path in sorted((ASSETS / "textures/item").glob("*.png")):
            if path.stem in self.MODEL_TEXTURES:
                continue
            im = Image.open(path)
            self.assertEqual(im.width, 16, path.name)
            self.assertEqual(im.height % 16, 0, path.name)
            self.assertEqual(im.height > 16, (path.parent / (path.name + ".mcmeta")).exists(), path.name)

    def test_the_32px_pipeline_is_gone(self):
        for old in ("examples/src/winterworks_icons32.py", "examples/src/icon32_kit.py"):
            self.assertFalse((ROOT / old).exists(), old)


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
    # particle-only textures of the trains and carts (3D in every slot; never a GUI icon)
    ELSEWHERE = {"locomotive", "dragon_locomotive", "fox_cart", "zombie_cart"}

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


if __name__ == "__main__":
    unittest.main()
