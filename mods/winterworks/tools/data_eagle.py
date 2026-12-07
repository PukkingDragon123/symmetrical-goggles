"""Data for the eagles (docs/feathers/EAGLES.md). Called by gen_data.py with ctx = gen_data.Ctx.

Blockstates for the eagle egg (1-4 eggs, like turtle eggs) and the nest (its eggs and crack stage as a multipart over
the woven bowl), item models (the Falconer's Glove is drawn by client.eagle.FalconersGloveRenderer: its slot icon is
item/falconers_glove_icon, the worn gauntlet item/falconers_glove_gauntlet(_left) from winterworks_eagle_art.py),
recipes, loot tables, the food and habitat tags, the nest worldgen, the placeholder sounds (re-pitched vanilla), a
GameTest field and lang/eagle.json. The textures and block models come from examples/src/winterworks_eagle_art.py.
"""
import json
import os

# sound event -> ([(vanilla file, pitch)], subtitle); all re-pitched vanilla placeholders
SOUNDS = {
    "entity.eagle.ambient": ([("mob/fox/screech1", 1.45), ("mob/fox/screech2", 1.5)], "Eagle cries"),
    "entity.eagle.screech": ([("mob/fox/screech3", 1.3), ("mob/fox/screech4", 1.3)], "Eagle screeches"),
    "entity.eagle.hurt": ([("mob/parrot/hurt1", 0.6), ("mob/parrot/hurt2", 0.6)], "Eagle hurts"),
    "entity.eagle.death": ([("mob/parrot/death1", 0.55), ("mob/parrot/death2", 0.55)], "Eagle dies"),
    "entity.eagle.flap": ([("mob/phantom/flap1", 1.4), ("mob/phantom/flap2", 1.4), ("mob/phantom/flap3", 1.4)], "Eagle flaps"),
    "entity.eagle.dive": ([("mob/phantom/swoop1", 1.2), ("mob/phantom/swoop2", 1.2)], "Eagle dives"),
    "entity.eagle.feed": ([("mob/parrot/eat1", 0.8), ("mob/parrot/eat2", 0.8)], "Eagle feeds"),
    "entity.eagle_chick.ambient": ([("mob/chicken/say1", 1.7), ("mob/chicken/say2", 1.7)], "Eaglet peeps"),
    "entity.eagle_chick.cry": ([("mob/chicken/say3", 1.9), ("mob/chicken/say1", 2.0)], "Eaglet cries"),
    "item.falconers_glove.whistle": ([("note/flute", 1.8), ("note/flute", 2.0)], "Falconer whistles"),
    "block.eagle_egg.crack": ([("mob/turtle/egg/egg_crack1", 1.0), ("mob/turtle/egg/egg_crack2", 1.0)], "Eagle egg cracks"),
    "block.eagle_egg.break": ([("mob/turtle/egg/egg_break1", 1.0), ("mob/turtle/egg/egg_break2", 1.0)], "Eagle egg breaks"),
    "block.eagle_egg.hatch": ([("mob/turtle/egg/egg_crack4", 1.1), ("mob/turtle/egg/egg_crack5", 1.1)], "Eagle egg hatches"),
    "block.eagle_nest.collect_egg": ([("item/brush/brush_sand_complete1", 1.3), ("item/brush/brush_sand_complete2", 1.3)],
                                     "Egg brushed out"),
}

HABITAT = ["#minecraft:is_mountain", "#minecraft:is_taiga", "#minecraft:is_savanna", "minecraft:windswept_hills",
           "minecraft:windswept_gravelly_hills", "minecraft:windswept_forest", "minecraft:windswept_savanna"]
CLIFFS = ["#minecraft:is_mountain", "minecraft:windswept_hills", "minecraft:windswept_gravelly_hills"]


def run(ctx):
    M, A, D, w = ctx.M, ctx.A, ctx.D, ctx.write
    item = lambda n: os.path.join(A, "models", "item", n + ".json")  # noqa: E731

    # ---------------------------------------------------------------------------------------- blockstates
    # eggs on the ground: 1-4 like turtle eggs, each count turned four ways at random
    w(os.path.join(A, "blockstates", "eagle_egg.json"), {"variants": {
        f"eggs={n}": [{"model": f"{M}:block/eagle_egg_{n}", "y": y} for y in (0, 90, 180, 270)] for n in range(1, 5)}})
    # the nest: the bowl, plus its eggs at their crack stage
    parts = [{"apply": {"model": f"{M}:block/eagle_nest"}}]
    for n in range(1, 5):
        for h in range(3):
            parts.append({"when": {"eggs": str(n), "hatch": str(h)}, "apply": {"model": f"{M}:block/eagle_nest_eggs_{n}_{h}"}})
    w(os.path.join(A, "blockstates", "eagle_nest.json"), {"multipart": parts})

    # ---------------------------------------------------------------------------------------- item models
    for n in ("eagle_feather", "eagle_egg", "eagle_nest"):
        w(item(n), {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/{n}"}})
    w(item("falconers_glove_icon"), {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/falconers_glove"}})
    ident = {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]}
    w(item("falconers_glove"), {"parent": "minecraft:builtin/entity", "gui_light": "front",
                                "textures": {"particle": f"{M}:item/falconers_glove"}, "display": {
        "gui": ident, "thirdperson_righthand": ident, "thirdperson_lefthand": ident,
        "firstperson_righthand": ident, "firstperson_lefthand": ident,
        "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
        "fixed": {"rotation": [0, 90, 0], "translation": [0, 0, 0], "scale": [0.75, 0.75, 0.75]}}})
    w(item("eagle_spawn_egg"), {"parent": "minecraft:item/template_spawn_egg"})

    # ---------------------------------------------------------------------------------------- recipes
    ctx.shaped("eagle_nest", ["FFF", "SSS"], {"F": f"{M}:eagle_feather", "S": "minecraft:stick"}, f"{M}:eagle_nest")
    ctx.shaped("falconers_glove", [" F ", "LSL", " L "], {"F": f"{M}:eagle_feather", "L": "minecraft:leather",
                                                          "S": "minecraft:string"}, f"{M}:falconers_glove")

    # ---------------------------------------------------------------------------------------- loot
    def count(lo, hi):
        return {"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": lo, "max": hi}}

    # the nest drops a few sticks and feathers (its eggs smash: EagleNestBlock)
    w(os.path.join(D, M, "loot_table", "blocks", "eagle_nest.json"), {"type": "minecraft:block", "pools": [
        {"rolls": 1, "bonus_rolls": 0, "entries": [{"type": "minecraft:item", "name": "minecraft:stick", "functions": [count(2, 4)]}],
         "conditions": [{"condition": "minecraft:survives_explosion"}]},
        {"rolls": 1, "bonus_rolls": 0, "entries": [{"type": "minecraft:item", "name": f"{M}:eagle_feather", "functions": [count(1, 2)]}],
         "conditions": [{"condition": "minecraft:survives_explosion"}]}]})
    # eggs only come out whole with a brush (EagleEggs): breaking them drops nothing
    w(os.path.join(D, M, "loot_table", "blocks", "eagle_egg.json"), {"type": "minecraft:block", "pools": []})
    w(os.path.join(D, M, "loot_table", "entities", "eagle.json"), {"type": "minecraft:entity", "pools": [{
        "rolls": 1, "bonus_rolls": 0, "entries": [{"type": "minecraft:item", "name": f"{M}:eagle_feather", "functions": [
            count(0, 2), {"function": "minecraft:enchanted_count_increase", "enchantment": "minecraft:looting",
                          "count": {"type": "minecraft:uniform", "min": 0, "max": 1}}]}]}]})

    # ---------------------------------------------------------------------------------------- tags
    w(os.path.join(D, M, "tags", "item", "eagle_food.json"), {"replace": False, "values": ["minecraft:rabbit", "minecraft:chicken"]})
    w(os.path.join(D, M, "tags", "worldgen", "biome", "eagle_habitat.json"), {"replace": False, "values": HABITAT})
    w(os.path.join(D, M, "tags", "worldgen", "biome", "eagle_cliffs.json"), {"replace": False, "values": CLIFFS})

    # ---------------------------------------------------------------------------------------- worldgen
    # one nest attempt in about 1 chunk in 24 (tree crowns) or 1 in 16 (cliff tops); the feature picks its own spot
    w(os.path.join(D, M, "worldgen", "configured_feature", "eagle_nest.json"), {"type": f"{M}:eagle_nest", "config": {}})
    for name, rarity in (("eagle_nest_tree", 24), ("eagle_nest_cliff", 16)):
        w(os.path.join(D, M, "worldgen", "placed_feature", name + ".json"), {"feature": f"{M}:eagle_nest", "placement": [
            {"type": "minecraft:rarity_filter", "chance": rarity}, {"type": "minecraft:in_square"},
            {"type": "minecraft:biome"}]})

    # ---------------------------------------------------------------------------------------- sounds
    path = os.path.join(A, "sounds.json")
    sounds = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    subs = {}
    for name, (files, subtitle) in SOUNDS.items():
        if name not in sounds:
            sounds[name] = {"sounds": [{"name": "minecraft:" + f, "pitch": p} for f, p in files],
                            "subtitle": f"subtitles.{M}.{name}"}
        subs[f"subtitles.{M}.{name}"] = subtitle
    w(path, sounds)

    # ---------------------------------------------------------------------------------------- GameTests
    # an empty 16x16x16 field (test.EagleTests)
    path = os.path.join(D, M, "gametest", "structure", "eagle_field.snbt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('{\n    DataVersion: 3955,\n    size: [16, 16, 16],\n    data: [\n'
                 '        {pos: [0, 0, 0], state: "minecraft:air"}\n    ],\n    entities: [],\n'
                 '    palette: [\n        "minecraft:air"\n    ]\n}\n')

    # ---------------------------------------------------------------------------------------- lang
    lang = {
        "entity.winterworks.eagle": "Eagle",
        "item.winterworks.eagle_feather": "Eagle Feather",
        "block.winterworks.eagle_egg": "Eagle Egg",
        "item.winterworks.eagle_egg": "Eagle Egg",
        "item.winterworks.eagle_egg.tip": "Hatches only in an eagle nest. Brush it out of a nest to keep it whole",
        "block.winterworks.eagle_nest": "Eagle Nest",
        "item.winterworks.falconers_glove": "Falconer's Glove",
        "item.winterworks.falconers_glove.tip": "Held: an eagle you raised perches on this arm. Put away: it circles above you",
        "item.winterworks.falconers_glove.tip2": "Use: whistle. It fetches the item you look at, or dives at the creature",
        "item.winterworks.eagle_spawn_egg": "Eagle Spawn Egg",
    }
    lang.update(subs)
    w(os.path.join(ctx.L, "eagle.json"), lang)
