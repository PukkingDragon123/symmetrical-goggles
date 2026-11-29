"""Data for the nether area of Hexes & Havoc (docs/HEXES_UPDATE.md sections 1, 6, 7 and 8) and its 0.4 fixes
(docs/FIXES_0_4.md "The Hex Fortress, reworked", "Piglins, hoglins and the Withered Commander"): the Hex Fortress
(structure, structure set, biome tag, chest and experiments loot), the Piglin Witch (her stash), the Golden Piglin
(entity loot, golden piglin bartering), the Withered Commander (its loot, spawn egg) and the Withered Javelin (its
recipe, its parts' item models, its four enchantments and their tags, its sounds; its own item models: data_weapons.py;
the bastion loot is added in Java: nether.Javelin), Cursed Elixir in #minecraft:piglin_loved, placeholder sounds and
the gold glint particle when no art or sound map provides them, and lang/nether.json. Called by gen_data.py with
ctx = gen_data.Ctx."""
import json
import os


def item(name, weight=1, count=None, functions=()):
    e = {"type": "minecraft:item", "name": name, "weight": weight}
    fs = []
    if count:
        fs.append({"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": count[0], "max": count[1]}})
    fs.extend(functions)
    if fs:
        e["functions"] = fs
    return e


EMPTY = lambda weight: {"type": "minecraft:empty", "weight": weight}  # noqa: E731


def loot(ctx, path, typ, pools):
    ctx.write(os.path.join(ctx.D, ctx.M, "loot_table", *path.split("/")) + ".json", {"type": typ, "pools": pools})


# placeholder sounds (re-pitched vanilla files) for events nothing else defines yet: name -> ([(file, pitch)], subtitle)
SOUNDS = {
    "entity.piglin_witch.ambient": ([("entity/witch/ambient1", 0.7), ("entity/witch/ambient3", 0.7), ("mob/piglin/idle2", 0.75),
                                     ("mob/piglin/idle4", 0.7)], "Piglin Witch mutters"),
    "entity.piglin_witch.hiccup": ([("random/burp", 1.9), ("mob/piglin/idle1", 1.6)], "Piglin Witch hiccups"),
    "entity.piglin_witch.drink": ([("entity/witch/drink1", 0.8), ("entity/witch/drink2", 0.8), ("random/drink", 0.7)],
                                  "Piglin Witch drinks"),
    "entity.piglin_witch.burp": ([("random/burp", 0.6), ("random/burp", 0.75)], "Piglin Witch burps"),
    "entity.piglin_witch.rummage": ([("item/bundle/remove_one1", 0.7), ("item/bundle/insert2", 0.6), ("item/bundle/drop_contents1", 0.8)],
                                    "Piglin Witch rummages"),
    "entity.piglin_witch.refuse": ([("mob/piglin/jealous2", 0.7), ("mob/piglin/jealous4", 0.75)], "Piglin Witch refuses"),
    "entity.piglin_witch.cackle": ([("entity/witch/celebrate", 0.75), ("entity/witch/ambient5", 0.8)], "Piglin Witch cackles"),
    "entity.piglin_witch.hurt": ([("entity/witch/hurt1", 0.75), ("entity/witch/hurt2", 0.75), ("mob/piglin/hurt2", 0.7)],
                                 "Piglin Witch hurts"),
    "entity.piglin_witch.death": ([("entity/witch/death1", 0.7), ("entity/witch/death2", 0.7)], "Piglin Witch dies"),
    "entity.piglin_witch.trade": ([("mob/piglin/admire1", 0.75), ("mob/piglin/admire2", 0.7)], "Piglin Witch trades"),
    "entity.golden_piglin.groan": ([("mob/piglin/retreat1", 0.5), ("mob/piglin/retreat3", 0.45), ("mob/piglin/angry2", 0.4)],
                                   "Golden Piglin groans"),
    "entity.golden_piglin.creak": ([("block/chain/step2", 0.5), ("block/netherite/step3", 0.45), ("mob/zombie/metal2", 1.3)],
                                   "Golden Piglin creaks"),
    "entity.golden_piglin.hurt": ([("mob/piglin/hurt1", 0.55), ("item/armor/equip_gold2", 0.7)], "Golden Piglin hurts"),
    "entity.golden_piglin.death": ([("mob/piglin/death2", 0.5), ("random/anvil_land", 1.4)], "Golden Piglin crumbles"),
    # the Withered Javelin (docs/FIXES_0_4.md "The Withered Javelin"): re-pitched vanilla sounds
    "item.withered_javelin.throw": ([("item/trident/throw1", 0.75), ("item/trident/throw2", 0.8), ("mob/blaze/breathe1", 1.6)],
                                    "Javelin flies"),
    "item.withered_javelin.charge": ([("item/crossbow/loading_end", 0.7), ("fire/ignite", 1.5)], "Javelin charged"),
    "item.withered_javelin.hit": ([("item/trident/pierce1", 0.8), ("item/trident/pierce2", 0.75), ("item/trident/pierce3", 0.85)],
                                  "Javelin pierces"),
    "item.withered_javelin.stick": ([("item/trident/ground_impact1", 0.7), ("item/trident/ground_impact2", 0.72),
                                     ("item/trident/ground_impact3", 0.68), ("item/trident/ground_impact4", 0.7)], "Javelin sticks"),
    "item.withered_javelin.heat": ([("enchant/soulspeed/soulspeed3", 1.4), ("enchant/soulspeed/soulspeed7", 1.5)], "Soul Heat builds"),
    "item.withered_javelin.ignite": ([("fire/ignite", 0.7), ("mob/blaze/breathe2", 0.8)], "Javelin ignites"),
    "item.withered_javelin.burst": ([("random/explode1", 1.3), ("random/explode3", 1.25), ("entity/wind_charge/wind_burst1", 0.7)],
                                    "Soul fire bursts"),
    "item.withered_javelin.plunge": ([("item/mace/smash_ground_heavy", 0.75)], "Plunge lands"),
    "item.withered_javelin.recall": ([("item/trident/return1", 0.7), ("item/trident/return2", 0.75), ("block/chain/break1", 0.6)],
                                     "Javelin recalled"),
    "item.withered_javelin.catch": ([("item/armor/equip_netherite1", 1.2), ("item/armor/equip_netherite2", 1.3)], "Javelin caught"),
    "item.withered_javelin.vault": ([("item/trident/riptide1", 1.2), ("item/trident/riptide2", 1.25)], "Vault"),
}


# the javelin's enchantments (javelin-only, from the enchanting table and books): name -> (max level, weight, anvil cost,
# min cost (base, per level), max cost (base, per level), name, description)
JAVELIN_ENCHANTMENTS = {
    "tether": (3, 5, 2, (12, 7), (50, 0), "Tether",
               "The recall chain pulls faster and hits harder; at III the javelin comes home by itself after a hit."),
    "skewer": (3, 10, 1, (1, 10), (50, 0), "Skewer",
               "Thrown, the javelin pierces one more target per level and pins the last in place."),
    "pyre": (3, 2, 4, (10, 20), (60, 20), "Pyre",
             "Bigger soul-fire bursts, and Soul Heat burns longer between hits."),
    "vault": (2, 2, 4, (17, 7), (50, 0), "Vault",
              "Sneak-jump to dash to your stuck javelin. Not with Tether."),
}


def javelin(ctx):
    """The Withered Javelin's data (docs/FIXES_0_4.md "The Withered Javelin")."""
    M = ctx.M
    T = os.path.join(ctx.D, M, "tags")
    ctx.write(os.path.join(T, "item", "enchantable", "withered_javelin.json"), {"replace": False, "values": [f"{M}:withered_javelin"]})
    # Unbreaking and Mending
    ctx.write(os.path.join(ctx.D, "minecraft", "tags", "item", "enchantable", "durability.json"),
              {"replace": False, "values": [f"{M}:withered_javelin"]})
    for name, (top, weight, anvil, lo, hi, _, _) in JAVELIN_ENCHANTMENTS.items():
        e = {"description": {"translate": f"enchantment.{M}.{name}"},
             "supported_items": f"#{M}:enchantable/withered_javelin",
             "primary_items": f"#{M}:enchantable/withered_javelin",
             "weight": weight, "max_level": top,
             "min_cost": {"base": lo[0], "per_level_above_first": lo[1]},
             "max_cost": {"base": hi[0], "per_level_above_first": hi[1]},
             "anvil_cost": anvil, "slots": ["mainhand"]}
        if name in ("tether", "vault"):
            e["exclusive_set"] = f"#{M}:exclusive_set/javelin_return"
        ctx.write(os.path.join(ctx.D, M, "enchantment", name + ".json"), e)
    ctx.write(os.path.join(T, "enchantment", "exclusive_set", "javelin_return.json"),
              {"replace": False, "values": [f"{M}:tether", f"{M}:vault"]})
    for tag in ("in_enchanting_table", "non_treasure", "tradeable", "on_random_loot"):
        ctx.write(os.path.join(ctx.D, "minecraft", "tags", "enchantment", tag + ".json"),
                  {"replace": False, "values": [f"{M}:{n}" for n in JAVELIN_ENCHANTMENTS]})
    # spearhead over binding over blaze rod, in one column
    ctx.shaped("withered_javelin", ["S", "B", "R"], {"S": f"{M}:withered_spearhead", "B": f"{M}:gilded_binding",
                                                    "R": "minecraft:blaze_rod"}, f"{M}:withered_javelin")
    for item in ("withered_spearhead", "gilded_binding"):   # 32 x 32 icons: examples/src/withered_javelin_icons.py
        ctx.write(os.path.join(ctx.A, "models", "item", item + ".json"),
                  {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/{item}"}})


def sounds(ctx):
    """Adds placeholders to sounds.json only for events nobody else (gen_data's list, the sound map) has defined;
    returns their subtitles for lang/nether.json, so no subtitle key is ever defined twice."""
    path = os.path.join(ctx.A, "sounds.json")
    with open(path, encoding="utf-8") as fh:
        defs = json.load(fh)
    subs = {}
    for name, (files, subtitle) in SOUNDS.items():
        if name in defs:
            continue
        defs[name] = {"sounds": [{"name": "minecraft:" + f, "pitch": p} for f, p in files],
                      "subtitle": f"subtitles.{ctx.M}.{name}"}
        subs[f"subtitles.{ctx.M}.{name}"] = subtitle
    ctx.write(path, defs)
    return subs


def particles(ctx):
    """The gold glint: the art's frames (textures/particle/gold_glint_N.png) if there are any, else vanilla glitter."""
    tex = os.path.join(ctx.A, "textures", "particle")
    frames = sorted(f[:-4] for f in os.listdir(tex) if f.startswith("gold_glint_") and f.endswith(".png")) if os.path.isdir(tex) else []
    names = [f"{ctx.M}:{f}" for f in frames] or [f"minecraft:glitter_{i}" for i in range(7, -1, -1)]
    ctx.write(os.path.join(ctx.A, "particles", "gold_glint.json"), {"textures": names})


def run(ctx):
    M = ctx.M
    W = os.path.join(ctx.D, M, "worldgen")
    # ---- the Hex Fortress (reworked, about 40 x 40): any Nether biome, spacing 20, separation 8, clear of fortresses and bastions
    ctx.write(os.path.join(ctx.D, M, "tags", "worldgen", "biome", "has_hex_fortress.json"),
              {"replace": False, "values": ["#minecraft:is_nether"]})
    ctx.write(os.path.join(W, "structure", "hex_fortress.json"), {
        "type": f"{M}:hex_fortress", "biomes": f"#{M}:has_hex_fortress", "step": "underground_decoration",
        "spawn_overrides": {}, "terrain_adaptation": "none"})
    ctx.write(os.path.join(W, "structure_set", "hex_fortress.json"), {
        "structures": [{"structure": f"{M}:hex_fortress", "weight": 1}],
        "placement": {"type": "minecraft:random_spread", "spacing": 20, "separation": 8, "salt": 1170936,
                      "exclusion_zone": {"other_set": "minecraft:nether_complexes", "chunk_count": 4}}})
    # ---- loot
    loot(ctx, "chests/hex_fortress", "minecraft:chest", [
        {"rolls": {"type": "minecraft:uniform", "min": 3, "max": 6}, "entries": [
            item("minecraft:gold_ingot", 12, (2, 6)), item("minecraft:gold_nugget", 10, (4, 12)), item("minecraft:soul_sand", 10, (2, 8)),
            item("minecraft:nether_wart", 10, (2, 6)), item("minecraft:blaze_rod", 6, (1, 3)), item(f"{M}:elixir_bottle", 6, (1, 2)),
            item(f"{M}:soul_elixir", 6, (1, 3)), item("minecraft:ghast_tear", 4, (1, 2)), item("minecraft:crying_obsidian", 5, (1, 3)),
            item("minecraft:gold_block", 2), item("minecraft:glass_bottle", 5, (1, 3)), item("minecraft:blaze_powder", 4, (1, 4))]},
        {"rolls": 1, "entries": [EMPTY(17), item(f"{M}:elixir_of_greed", 3)]}])
    # the experiments' chests in the witch's laboratory
    loot(ctx, "chests/hex_fortress_experiments", "minecraft:chest", [
        {"rolls": {"type": "minecraft:uniform", "min": 3, "max": 5}, "entries": [
            item(f"{M}:soul_elixir", 10, (1, 3)), item(f"{M}:cursed_elixir", 5, (1, 2)), item(f"{M}:elixir_of_greed", 4),
            item(f"{M}:elixir_bottle", 8, (1, 3)), item(f"{M}:wither_bone", 10, (1, 4)), item("minecraft:bone", 10, (2, 6)),
            item("minecraft:gold_ingot", 10, (2, 5)), item("minecraft:gold_nugget", 8, (4, 10)), item("minecraft:ghast_tear", 4, (1, 2)),
            item("minecraft:fermented_spider_eye", 6, (1, 3)), item("minecraft:magma_cream", 6, (1, 3)),
            item("minecraft:glowstone_dust", 5, (2, 5)), item("minecraft:crying_obsidian", 4, (1, 2)),
            item(f"{M}:soul_bull_skull", 1)]},
        {"rolls": 1, "entries": [EMPTY(4), item("minecraft:splash_potion", 2, functions=[{"function": "minecraft:set_potion",
                                                                                            "id": "minecraft:strong_harming"}]),
                                 item("minecraft:potion", 2, functions=[{"function": "minecraft:set_potion", "id": "minecraft:fire_resistance"}])]}])
    loot(ctx, "entities/golden_piglin", "minecraft:entity", [
        {"rolls": 1, "entries": [item("minecraft:gold_block", 1, (2, 4))]}])
    looting = lambda lo, hi: {"function": "minecraft:enchanted_count_increase", "enchantment": "minecraft:looting",  # noqa: E731
                              "count": {"type": "minecraft:uniform", "min": lo, "max": hi}}
    # the Piglin Witch: her stash (her spellbook, a hexed book, is dropped by the Java side)
    loot(ctx, "entities/piglin_witch", "minecraft:entity", [
        {"rolls": 1, "entries": [item("minecraft:gold_nugget", 1, (2, 6), [looting(0, 2)])]},
        {"rolls": 1, "entries": [item("minecraft:glass_bottle", 1, (0, 2))]},
        {"rolls": 1, "entries": [item("minecraft:nether_wart", 1, (0, 3), [looting(0, 1)])]},
        {"rolls": 1, "entries": [EMPTY(3), item(f"{M}:soul_elixir", 1)]},
        {"rolls": 1, "entries": [item("minecraft:gold_ingot", 1, (4, 10), [looting(0, 3)])]},
        {"rolls": 1, "entries": [EMPTY(1), item("minecraft:gold_block", 1, (1, 2))]},
        {"rolls": {"type": "minecraft:uniform", "min": 2, "max": 3}, "entries": [
            item(f"{M}:soul_elixir", 6, (1, 3)), item(f"{M}:elixir_of_greed", 3), item(f"{M}:cursed_elixir", 2),
            item(f"{M}:elixir_bottle", 4, (1, 2)), item("minecraft:ghast_tear", 3, (1, 2)), item("minecraft:crying_obsidian", 3, (1, 3)),
            item("minecraft:golden_carrot", 3, (2, 5)), item("minecraft:blaze_powder", 3, (2, 4))]}])
    # the Withered Commander: 1-3 Ancient Debris, always its Withered Spearhead, wither bones (XP from the Java side)
    loot(ctx, "entities/withered_commander", "minecraft:entity", [
        {"rolls": 1, "entries": [item("minecraft:ancient_debris", 1, (1, 3))]},
        {"rolls": 1, "entries": [item(f"{M}:wither_bone", 1, (2, 4), [looting(0, 1)])]},
        {"rolls": 1, "entries": [item("minecraft:bone", 1, (1, 4), [looting(0, 1)])]},
        {"rolls": 1, "entries": [item(f"{M}:withered_spearhead", 1)]},
        {"rolls": 1, "conditions": [{"condition": "minecraft:killed_by_player"},
                                    {"condition": "minecraft:random_chance", "chance": 0.1}],
         "entries": [item("minecraft:wither_skeleton_skull", 1)]}])
    fire_res = {"function": "minecraft:set_potion", "id": "minecraft:fire_resistance"}
    soul_speed = {"function": "minecraft:enchant_randomly", "options": "minecraft:soul_speed"}
    loot(ctx, "gameplay/golden_piglin_bartering", "minecraft:barter", [{"rolls": 1, "entries": [
        item("minecraft:gold_block", 10), item("minecraft:diamond", 8, (1, 2)), item("minecraft:netherite_scrap", 5),
        item("minecraft:ancient_debris", 4), item("minecraft:golden_apple", 8), item("minecraft:enchanted_golden_apple", 1),
        item("minecraft:netherite_upgrade_smithing_template", 1), item("minecraft:crying_obsidian", 20, (2, 4)),
        item("minecraft:ender_pearl", 20, (4, 8)), item("minecraft:blaze_rod", 15, (2, 4)), item("minecraft:ghast_tear", 10, (1, 2)),
        item("minecraft:golden_carrot", 10, (3, 6)), item("minecraft:potion", 10, functions=[fire_res]),
        item("minecraft:splash_potion", 6, functions=[fire_res]), item("minecraft:book", 8, functions=[soul_speed]),
        item(f"{M}:soul_elixir", 12, (1, 3)), item(f"{M}:elixir_bottle", 8), item(f"{M}:elixir_of_greed", 3)]}])
    # ---- piglins want Cursed Elixir like gold
    for egg in ("piglin_witch_spawn_egg", "golden_piglin_spawn_egg", "withered_commander_spawn_egg"):
        ctx.write(os.path.join(ctx.A, "models", "item", egg + ".json"), {"parent": "minecraft:item/template_spawn_egg"})
    ctx.write(os.path.join(ctx.D, "minecraft", "tags", "item", "piglin_loved.json"), {"replace": False, "values": [f"{M}:cursed_elixir"]})
    # ---- the Withered Javelin (its item models: data_weapons.py)
    javelin(ctx)
    # ---- assets nobody else provides yet
    subs = sounds(ctx)
    particles(ctx)
    # ---- lang
    lang = {
        "entity.winterworks.piglin_witch": "Piglin Witch",
        "entity.winterworks.golden_piglin": "Golden Piglin",
        "item.winterworks.piglin_witch_spawn_egg": "Piglin Witch Spawn Egg",
        "item.winterworks.golden_piglin_spawn_egg": "Golden Piglin Spawn Egg",
        "effect.winterworks.golden": "Golden",
        "message.winterworks.piglin_witch.refuse": "The Piglin Witch shakes her head and burps. She's thirsty for something golden...",
        "message.winterworks.piglin_witch.busy": "The Piglin Witch waves you off: she's busy.",
        "message.winterworks.hexfortress.built": "Built a Hex Fortress at %s, %s, %s (%s x %s blocks)",
        # ---- 0.4 fixes: Nether
        "entity.winterworks.withered_commander": "Withered Commander",
        "entity.winterworks.hex_bolt": "Hex Bolt",
        "item.winterworks.withered_javelin": "Withered Javelin",
        "item.winterworks.withered_javelin.tip": "Hold use to charge, let go to throw. Hits build Soul Heat; a full charge spends it",
        "item.winterworks.withered_javelin.tip2": "Throw it down while falling to plunge. Sneak-use with an empty hand to recall",
        "item.winterworks.withered_spearhead": "Withered Spearhead",
        "item.winterworks.gilded_binding": "Gilded Binding",
        "entity.winterworks.withered_javelin": "Withered Javelin",
        "item.winterworks.withered_commander_spawn_egg": "Withered Commander Spawn Egg",
    }
    for name, (*_, title, desc) in JAVELIN_ENCHANTMENTS.items():
        lang[f"enchantment.winterworks.{name}"] = title
        lang[f"enchantment.winterworks.{name}.desc"] = desc
    lang.update(subs)
    ctx.write(os.path.join(ctx.L, "nether.json"), lang)
