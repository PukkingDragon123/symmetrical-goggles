"""Data for the hex area of Hexes & Havoc (docs/HEXES_UPDATE.md sections 1-2). Called by gen_data.py with ctx = gen_data.Ctx.

Blockstates and block models (the Elixir Jar, Soul Tank and Hexing Table are drawn by their block-entity renderers from
the lowpix models elixir_jar, soul_tank and hexing_table, so their block models only name a particle texture), item
models (3D block items, the elixirs, the hex core, the Hexed Book with its tier overrides), recipes, loot tables, tags,
placeholder sounds for any hex event that sounds.json doesn't map yet, and lang/hex.json. (The curse and sin
enchantments and the hex_rune particle belong to the curses area: data_curses.py.)
"""
import json
import os

# Re-pitched vanilla sounds for the hex events, used only while sounds.json has no entry for them:
# name -> ([(file, pitch)], subtitle)
PLACEHOLDER_SOUNDS = {
    "block.elixir_jar.bubble": ([("block/bubble_column/bubble1", 0.7), ("block/bubble_column/bubble2", 0.75),
                                 ("block/bubble_column/bubble3", 0.65), ("liquid/lavapop", 1.3)], "Elixir bubbles"),
    "block.elixir_jar.fill": ([("item/bottle/fill1", 0.8), ("item/bottle/fill2", 0.85), ("item/bottle/fill3", 0.75)],
                              "Bottle fills with elixir"),
    "block.elixir_jar.brewed": ([("block/brewing_stand/brew1", 0.8), ("block/brewing_stand/brew2", 0.75),
                                 ("block/amethyst/resonate1", 0.7)], "Elixir is ready"),
    "block.soul_tank.absorb": ([("block/soul_sand/break1", 0.5), ("ambient/nether/soulsand_valley/sand1", 1.4),
                                ("ambient/nether/soulsand_valley/whisper1", 1.3)], "Soul Tank absorbs a soul"),
    "block.soul_tank.hum": ([("block/beacon/ambient", 0.5), ("block/respawn_anchor/ambient1", 0.6)], "Soul Tank hums"),
    "block.hexing_table.hex": ([("block/respawn_anchor/charge1", 0.7), ("block/respawn_anchor/charge2", 0.65),
                                ("mob/wither/spawn", 1.6)], "Book is hexed"),
    "block.hexing_table.whisper": ([("ambient/nether/soulsand_valley/whisper2", 0.9), ("ambient/nether/soulsand_valley/whisper3", 0.85),
                                    ("ambient/nether/soulsand_valley/voices1", 1.2)], "Hexing Table whispers"),
    "item.hexed_book.whisper": ([("ambient/nether/soulsand_valley/whisper4", 1.1), ("ambient/nether/soulsand_valley/whisper5", 1.2),
                                 ("ambient/nether/soulsand_valley/whisper6", 1.0), ("ambient/nether/soulsand_valley/whisper7", 1.15)],
                                "Hexed Book whispers"),
    "item.elixir.drink": ([("random/drink", 0.8)], "Elixir is drunk"),
    "item.elixir_of_greed.shatter": ([("random/glass1", 0.8), ("random/glass2", 0.75), ("random/glass3", 0.85)],
                                     "Elixir of Greed shatters"),
}

def run(ctx):
    M = ctx.M
    w = ctx.write
    A, D = ctx.A, ctx.D

    def block_model(name, obj):
        w(os.path.join(A, "models", "block", name + ".json"), obj)

    def blockstate(name, obj):
        w(os.path.join(A, "blockstates", name + ".json"), obj)

    def item_model(name, obj):
        w(os.path.join(A, "models", "item", name + ".json"), obj)

    # ---------------------------------------------------------------------------------------- blocks: drawn by their renderers
    for name in ("elixir_jar", "soul_tank", "hexing_table"):
        block_model(name, {"textures": {"particle": f"{M}:block/{name}_particle"}})
    facing = {"north": 0, "east": 90, "south": 180, "west": 270}
    for name in ("elixir_jar", "soul_tank"):
        blockstate(name, {"variants": {f"facing={f}": ({"model": f"{M}:block/{name}", "y": y} if y else {"model": f"{M}:block/{name}"})
                                       for f, y in facing.items()}})
    blockstate("hexing_table", {"variants": {"": {"model": f"{M}:block/hexing_table"}}})

    # Block items: the 3D lowpix model everywhere, slots included (client.hex renderers; docs/FIXES_0_4.md "3D icons"),
    # turned like a vanilla block in the GUI and lit from the side; the 2D icon (item/<name>_icon) only while the model
    # is missing.
    GUI_3D = {
        "elixir_jar": {"rotation": [25, 225, 0], "translation": [0, 0.5, 0], "scale": [0.95] * 3},
        "soul_tank": {"rotation": [25, 225, 0], "translation": [0, -0.25, 0], "scale": [0.66] * 3},
        "hexing_table": {"rotation": [30, 225, 0], "translation": [0, -0.75, 0], "scale": [0.6] * 3},
    }

    def builtin(name):
        item_model(name + "_icon", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/{name}"}})
        item_model(name, {
            "parent": "minecraft:builtin/entity", "gui_light": "side",
            "textures": {"particle": f"{M}:block/{name}_particle"},
            "display": {
                "gui": GUI_3D[name],
                "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.25] * 3},
                "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.5] * 3},
                "head": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375] * 3},
                "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375] * 3},
                "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [0.4] * 3},
                "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 0, 0], "scale": [0.4] * 3},
            }})

    for name in ("elixir_jar", "soul_tank", "hexing_table"):
        builtin(name)

    # ---------------------------------------------------------------------------------------- items
    # The elixirs: 3D flasks (lowpix models of the same names, client.hex.ElixirFlaskRenderer) in the hands, on the
    # ground, in item frames and on the head, held upright like a bottle, and in slots too (turned three-quarters by the
    # renderer, lit from the side like a block), so the gui transform is the identity; <name>_icon is the flat 16 x 16
    # fallback while a model is missing.
    flask = {
        "gui": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
        "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5] * 3},
        "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
        "head": {"rotation": [0, 180, 0], "translation": [0, 13, 7], "scale": [1, 1, 1]},
        "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.42] * 3},
        "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.42] * 3},
        "firstperson_righthand": {"rotation": [0, -90, 10], "translation": [1.13, 5.6, 1.13], "scale": [0.42] * 3},
        "firstperson_lefthand": {"rotation": [0, 90, -10], "translation": [1.13, 5.6, 1.13], "scale": [0.42] * 3},
    }
    for name in ("elixir_bottle", "soul_elixir", "elixir_of_greed", "cursed_elixir"):
        item_model(name + "_icon", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/{name}"}})
        item_model(name, {"parent": "minecraft:builtin/entity", "gui_light": "side",
                          "textures": {"particle": f"{M}:item/{name}"}, "display": flask})
    # the hex core: a 3D hexagon everywhere, slots included (client.hex.HexCoreRenderer), its 2D icon while the model
    # is missing
    item_model("hex_core_icon", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/hex_core"}})
    item_model("hex_core", {
        "parent": "minecraft:builtin/entity", "gui_light": "side",
        "textures": {"particle": f"{M}:item/hex_core"},
        "display": {
            "gui": {"rotation": [15, -30, 0], "translation": [0, 0, 0], "scale": [0.85] * 3},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5] * 3},
            "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
            "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 3, 1], "scale": [0.55] * 3},
            "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 3, 1], "scale": [0.55] * 3},
            "firstperson_righthand": {"rotation": [0, -90, 25], "translation": [1.13, 3.2, 1.13], "scale": [0.68] * 3},
            "firstperson_lefthand": {"rotation": [0, 90, -25], "translation": [1.13, 3.2, 1.13], "scale": [0.68] * 3},
            "head": {"rotation": [0, 180, 0], "translation": [0, 13, 7], "scale": [1, 1, 1]},
        }})
    # Hexed Books: winterworks:hex_tier is 0 lesser, 0.5 sin, 1 hidden (client.hex.HexClient)
    for tier in ("sin", "hidden"):
        item_model(f"hexed_book_{tier}", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/hexed_book_{tier}"}})
    item_model("hexed_book", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/hexed_book_lesser"},
                              "overrides": [{"predicate": {f"{M}:hex_tier": 0.5}, "model": f"{M}:item/hexed_book_sin"},
                                            {"predicate": {f"{M}:hex_tier": 1.0}, "model": f"{M}:item/hexed_book_hidden"}]})
    # ---- 0.4 fixes: hexes. Cursed books: vanilla's enchanted book model gets overrides to these at load time
    # (client.hex.CursedBooks, property winterworks:cursed: 0.5 a curse, 1 a sin)
    for name in ("cursed_book", "cursed_book_sin"):
        item_model(name, {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/{name}"}})
    # the Wither Bone (registered with the shared 0.4 pieces; it brews the Potion of Decay): its plain item model
    item_model("wither_bone", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/wither_bone"}})

    # ---------------------------------------------------------------------------------------- recipes
    ctx.shaped("elixir_bottle", [" G ", "GBG", " G "], {"G": "minecraft:gold_ingot", "B": "minecraft:glass_bottle"},
               f"{M}:elixir_bottle")
    ctx.shaped("elixir_jar", [" C ", "GPG", " G "], {"C": "minecraft:chain", "G": "minecraft:gold_ingot",
               "P": "minecraft:glass"}, f"{M}:elixir_jar")
    ctx.shaped("soul_tank", ["GNG", "PSP", "GPG"], {"G": "minecraft:gold_ingot", "N": "minecraft:netherite_ingot",
               "P": "minecraft:glass", "S": "minecraft:soul_sand"}, f"{M}:soul_tank")
    # 4 netherite ingots, an enchanting table, the hex core, 2 netherite blocks and crying obsidian: ten items don't
    # fit a 3x3 grid, so one crying obsidian sits under the table
    ctx.shaped("hexing_table", ["NHN", "BEB", "NCN"], {"N": "minecraft:netherite_ingot", "H": f"{M}:hex_core",
               "B": "minecraft:netherite_block", "E": "minecraft:enchanting_table", "C": "minecraft:crying_obsidian"},
               f"{M}:hexing_table")

    # ---------------------------------------------------------------------------------------- loot tables and tags
    def block_loot(name, functions=None):
        entry = {"type": "minecraft:item", "name": f"{M}:{name}"}
        if functions:
            entry["functions"] = functions
        w(os.path.join(D, M, "loot_table", "blocks", name + ".json"), {"type": "minecraft:block", "pools": [{
            "rolls": 1, "bonus_rolls": 0, "entries": [entry], "conditions": [{"condition": "minecraft:survives_explosion"}]}]})

    block_loot("elixir_jar")
    block_loot("soul_tank", [{"function": "minecraft:copy_components", "source": "block_entity", "include": [f"{M}:souls"]}])
    block_loot("hexing_table")
    w(os.path.join(D, "minecraft", "tags", "block", "mineable", "pickaxe.json"),
      {"replace": False, "values": [f"{M}:elixir_jar", f"{M}:soul_tank", f"{M}:hexing_table"]})
    w(os.path.join(D, "minecraft", "tags", "block", "needs_diamond_tool.json"), {"replace": False, "values": [f"{M}:soul_tank"]})

    # ---------------------------------------------------------------------------------------- sounds and lang
    subtitles = placeholder_sounds(ctx)
    lang = {
        "block.winterworks.elixir_jar": "Elixir Jar",
        "block.winterworks.soul_tank": "Soul Tank",
        "block.winterworks.hexing_table": "Hexing Table",
        "item.winterworks.elixir_bottle": "Elixir Bottle",
        "item.winterworks.soul_elixir": "Soul Elixir",
        "item.winterworks.elixir_of_greed": "Elixir of Greed",
        "item.winterworks.cursed_elixir": "Cursed Elixir",
        "item.winterworks.hex_core": "Hex Core",
        "item.winterworks.hexed_book": "Hexed Book",
        "effect.winterworks.hexed": "Hexed",
        # the Elixir Jar
        "block.winterworks.elixir_jar.none": "Nothing",
        "block.winterworks.elixir_jar.soul": "Soul Elixir",
        "block.winterworks.elixir_jar.greed": "Elixir of Greed",
        "block.winterworks.elixir_jar.cursed": "Cursed Elixir",
        "block.winterworks.elixir_jar.blood": "Blood, waiting for its gold. Set the jar over heat and drop in a block of gold",
        "block.winterworks.elixir_jar.blood_hot": "Blood, simmering. Drop in a block of gold",
        "block.winterworks.elixir_jar.needs_blood": "The gold needs blood to dissolve in: pour in a Potion of Blood first",
        "block.winterworks.elixir_jar.cold": "The jar needs heat beneath it: fire, a campfire, lava or magma",
        "block.winterworks.elixir_jar.full": "That won't mix with what's in the jar",
        "block.winterworks.elixir_jar.brewing": "Let it bubble...",
        "block.winterworks.elixir_jar.empty": "An empty jar. Set it over heat and drop in soul sand, or pour in blood",
        "block.winterworks.elixir_jar.empty_hot": "The jar is hot. Drop in soul sand, or pour in a Potion of Blood",
        "block.winterworks.elixir_jar.bubbling": "%s bubbling: %s%%",
        "block.winterworks.elixir_jar.holds": "%s: %s of %s doses. Fill an Elixir Bottle",
        # the Soul Tank
        "block.winterworks.soul_tank.souls": "Souls: %s / %s",
        "block.winterworks.soul_tank.full": "The tank can hold no more souls",
        "item.winterworks.soul_tank.souls": "Souls: %s / %s",
        # the Hexing Table and its screen
        "container.winterworks.hexing_table": "Hexing Table",
        "container.winterworks.hexing_table.no_tank": "The Hexing Table hungers: place a Soul Tank within 3 blocks",
        "container.winterworks.hexing_table.lesser": "Lesser Hex",
        "container.winterworks.hexing_table.sin": "Sin Hex",
        "container.winterworks.hexing_table.lesser.desc": "Every enchantment +1 level (up to VI)",
        "container.winterworks.hexing_table.sin.desc": "%s becomes a deadly sin",
        "container.winterworks.hexing_table.attaches": "Binds: %s",
        "container.winterworks.hexing_table.becomes": "Becomes: %s",
        "container.winterworks.hexing_table.power": "Power +%s",
        "container.winterworks.hexing_table.cost.elixir": "%s Soul Elixir",
        "container.winterworks.hexing_table.cost.souls": "%s souls",
        "container.winterworks.hexing_table.cost.blood": "%s Potion of Blood",
        "container.winterworks.hexing_table.hexed": "Hexed for %s minutes",
        "container.winterworks.hexing_table.spared.lesser": "The Potion of Blood is taken instead of you",
        "container.winterworks.hexing_table.spared.sin": "Three Potions of Blood are taken instead of you",
        "container.winterworks.hexing_table.spare_with.lesser": "...or offer a Potion of Blood in your place",
        "container.winterworks.hexing_table.spare_with.sin": "...or offer three Potions of Blood in your place",
        "container.winterworks.hexing_table.hidden_chance": "...and something may hide in the pages",
        "container.winterworks.hexing_table.hidden": "Hidden Curse",
        "container.winterworks.hexing_table.hidden.desc": "Any hex may bind one more curse (15%%)",
        "container.winterworks.hexing_table.hidden.nameless": "It has no name until it strikes",
        "container.winterworks.hexing_table.souls": "Souls: %s / %s",
        "container.winterworks.hexing_table.tanks": "%s Soul Tanks within reach",
        "container.winterworks.hexing_table.button": "HEX",
        "container.winterworks.hexing_table.button.ready": "Hex the book",
        "container.winterworks.hexing_table.select": "Click to choose this hex",
        "container.winterworks.hexing_table.problem.1": "Place an enchanted book",
        "container.winterworks.hexing_table.problem.2": "Only enchanted books can be hexed",
        "container.winterworks.hexing_table.problem.3.lesser": "Nothing on this book can grow stronger",
        "container.winterworks.hexing_table.problem.3.sin": "No sin sleeps in this book",
        "container.winterworks.hexing_table.problem.4.lesser": "No curse can take hold of this book",
        "container.winterworks.hexing_table.problem.4.sin": "This sin is not known to the world",
        "container.winterworks.hexing_table.problem.5": "No Soul Tank within 3 blocks",
        "container.winterworks.hexing_table.problem.6": "Needs %s Soul Elixir",
        "container.winterworks.hexing_table.problem.7": "Needs %s souls",
        "container.winterworks.hexing_table.problem.8": "A sin hex needs %s Potion of Blood",
        "container.winterworks.hexing_table.already": "This book is already hexed",
        # Hexed Books
        "item.winterworks.hexed_book.lesser": "Lesser Hex",
        "item.winterworks.hexed_book.sin": "Sin Hex",
    }
    # ---- 0.4 fixes: hexes. The Potions of Burning and Decay (potion.PotionFeature)
    for potion, name in (("burning", "Burning"), ("decay", "Decay")):
        lang[f"item.minecraft.potion.effect.{potion}"] = f"Potion of {name}"
        lang[f"item.minecraft.splash_potion.effect.{potion}"] = f"Splash Potion of {name}"
        lang[f"item.minecraft.lingering_potion.effect.{potion}"] = f"Lingering Potion of {name}"
        lang[f"item.minecraft.tipped_arrow.effect.{potion}"] = f"Arrow of {name}"
    lang["effect.winterworks.burning"] = "Burning"
    lang["item.winterworks.wither_bone"] = "Wither Bone"
    lang.update(subtitles)
    w(os.path.join(ctx.L, "hex.json"), lang)


def placeholder_sounds(ctx):
    """Adds the hex sound events that sounds.json doesn't have yet; returns the subtitles for those (only)."""
    path = os.path.join(ctx.A, "sounds.json")
    sounds = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    subs = {}
    added = False
    for name, (files, subtitle) in PLACEHOLDER_SOUNDS.items():
        if name in sounds:
            continue
        sounds[name] = {"sounds": [{"name": "minecraft:" + f, "pitch": p} for f, p in files],
                        "subtitle": f"subtitles.{ctx.M}.{name}"}
        subs[f"subtitles.{ctx.M}.{name}"] = subtitle
        added = True
    if added:
        ctx.write(path, sounds)
    return subs
