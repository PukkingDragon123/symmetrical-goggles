"""Data for the whale and cannons (docs/OCEAN_UPDATE.md sections 8, 9). Called by gen_data.py with ctx = gen_data.Ctx.

The belly dimension (dimension + dimension type), the flesh and hide blocks' models, block loot (the cannon, the lure,
the horn keeping its binding, flesh), the whale's own loot (ambergris is added in Java: one always) and the belly's
treasure barrels, recipes (Whale Lure, Nautilus Horn, cannon), tool tags, the `ocean/whale_song` advancement and
lang/whale.json.
"""
import os


def models(ctx):
    M, A = ctx.M, ctx.A
    for b in ("whale_flesh", "whale_hide"):
        ctx.write(os.path.join(A, "models", "block", b + ".json"),
                  {"parent": "minecraft:block/cube_all", "textures": {"all": f"{M}:block/{b}"}})
        ctx.write(os.path.join(A, "blockstates", b + ".json"), {"variants": {"": [
            {"model": f"{M}:block/{b}"}, {"model": f"{M}:block/{b}", "y": 90}, {"model": f"{M}:block/{b}", "y": 180},
            {"model": f"{M}:block/{b}", "y": 270}]}})
    ctx.write(os.path.join(A, "models", "item", "whale_spawn_egg.json"), {"parent": "minecraft:item/template_spawn_egg"})


def dimension(ctx):
    M, D = ctx.M, ctx.D
    ctx.write(os.path.join(D, M, "dimension_type", "whale_belly.json"), {
        "ultrawarm": False, "natural": False, "coordinate_scale": 1.0, "has_skylight": False, "has_ceiling": True,
        "ambient_light": 0.12, "fixed_time": 18000, "monster_spawn_light_level": 0, "monster_spawn_block_light_limit": 0,
        "piglin_safe": False, "bed_works": False, "respawn_anchor_works": False, "has_raids": False,
        "logical_height": 256, "min_y": 0, "height": 256, "infiniburn": "#minecraft:infiniburn_overworld",
        "effects": "minecraft:the_end"})
    ctx.write(os.path.join(D, M, "dimension", "whale_belly.json"), {
        "type": f"{M}:whale_belly",
        "generator": {"type": "minecraft:flat", "settings": {
            "biome": "minecraft:the_void", "layers": [], "lakes": False, "features": False, "structure_overrides": []}}})


def loot(ctx):
    M, D = ctx.M, ctx.D
    lt = os.path.join(D, M, "loot_table")
    explosion = [{"condition": "minecraft:survives_explosion"}]
    for b in ("cannon", "whale_lure"):
        ctx.write(os.path.join(lt, "blocks", b + ".json"), {"type": "minecraft:block", "pools": [{
            "rolls": 1, "entries": [{"type": "minecraft:item", "name": f"{M}:{b}"}], "conditions": explosion}]})
    # a placed horn keeps its binding (the block entity hands its custom data back)
    ctx.write(os.path.join(lt, "blocks", "nautilus_horn.json"), {"type": "minecraft:block", "pools": [{
        "rolls": 1, "entries": [{"type": "minecraft:item", "name": f"{M}:nautilus_horn", "functions": [{
            "function": "minecraft:copy_components", "source": "block_entity", "include": ["minecraft:custom_data"]}]}],
        "conditions": explosion}]})
    ctx.write(os.path.join(lt, "blocks", "whale_flesh.json"), {"type": "minecraft:block", "pools": [{
        "rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:rotten_flesh"}],
        "conditions": [{"condition": "minecraft:random_chance", "chance": 0.3}]}]})
    ctx.write(os.path.join(lt, "entities", "whale.json"), {"type": "minecraft:entity", "pools": [
        {"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:bone", "functions": [
            {"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 4, "max": 9}},
            {"function": "minecraft:enchanted_count_increase", "enchantment": "minecraft:looting",
             "count": {"type": "minecraft:uniform", "min": 0, "max": 2}}]}]},
        {"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:cod", "functions": [
            {"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 0, "max": 4}}]}]},
        {"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:nautilus_shell"}],
         "conditions": [{"condition": "minecraft:random_chance", "chance": 0.25}]}]})

    def item(name, weight, lo=1, hi=1, enchant=False):
        e = {"type": "minecraft:item", "name": name, "weight": weight}
        fns = []
        if hi > 1:
            fns.append({"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": lo, "max": hi}})
        if enchant:
            fns.append({"function": "minecraft:enchant_randomly"})
        if fns:
            e["functions"] = fns
        return e

    # what the whale swallowed over the years: a sailor's bits and pieces and the odd treasure
    ctx.write(os.path.join(lt, "chests", "whale_belly.json"), {"type": "minecraft:chest", "pools": [
        {"rolls": {"type": "minecraft:uniform", "min": 3, "max": 6}, "entries": [
            item("minecraft:bone", 20, 2, 6), item("minecraft:rotten_flesh", 15, 2, 7), item("minecraft:kelp", 12, 3, 9),
            item("minecraft:gold_nugget", 12, 3, 12), item("minecraft:iron_nugget", 10, 3, 10), item("minecraft:nautilus_shell", 8),
            item("minecraft:prismarine_crystals", 8, 2, 5), item("minecraft:gunpowder", 8, 1, 4), item("minecraft:compass", 3),
            item("minecraft:gold_ingot", 5, 1, 3), item("minecraft:emerald", 5, 1, 4), item("minecraft:diamond", 2),
            item("minecraft:saddle", 2), item("minecraft:book", 4, enchant=True), item(f"{M}:ambergris", 3)]},
        {"rolls": 1, "entries": [item("minecraft:heart_of_the_sea", 1), {"type": "minecraft:empty", "weight": 11}]}]})


def recipes(ctx):
    M = ctx.M

    def shaped(name, pattern, key, category="misc"):
        k = {c: ({"tag": v[1:]} if v.startswith("#") else {"item": v}) for c, v in key.items()}
        ctx.write(os.path.join(ctx.D, M, "recipe", name + ".json"), {
            "type": "minecraft:crafting_shaped", "category": category, "pattern": pattern, "key": k,
            "result": {"id": f"{M}:{name}", "count": 1}})

    shaped("whale_lure", ["PPP", "PAP", "PPP"], {"P": "minecraft:prismarine_crystals", "A": f"{M}:angler_light"})
    shaped("nautilus_horn", ["SSS", "SGS", "SSS"], {"S": "minecraft:nautilus_shell", "G": "minecraft:goat_horn"})
    shaped("cannon", ["I I", "IGI", "LBL"], {"I": "minecraft:iron_ingot", "G": "minecraft:gunpowder", "B": "minecraft:iron_block",
                                             "L": "#minecraft:logs"})


def tags(ctx):
    M, D = ctx.M, ctx.D
    ctx.write(os.path.join(D, "minecraft", "tags", "block", "mineable", "pickaxe.json"),
              {"replace": False, "values": [f"{M}:cannon", f"{M}:whale_lure", f"{M}:nautilus_horn"]})
    ctx.write(os.path.join(D, "minecraft", "tags", "block", "mineable", "hoe.json"),
              {"replace": False, "values": [f"{M}:whale_flesh"]})


def advancement(ctx):
    M = ctx.M
    ctx.write(os.path.join(ctx.D, M, "advancement", "ocean", "whale_song.json"), {
        "parent": "minecraft:husbandry/root",
        "display": {"icon": {"id": "minecraft:goat_horn"}, "title": {"translate": "advancements.winterworks.ocean.whale_song.title"},
                    "description": {"translate": "advancements.winterworks.ocean.whale_song.description"},
                    "frame": "challenge", "show_toast": True, "announce_to_chat": True, "hidden": False},
        "criteria": {"tamed": {"trigger": "minecraft:impossible"}},
        "requirements": [["tamed"]]})


def lang(ctx):
    ctx.write(os.path.join(ctx.L, "whale.json"), {
        "entity.winterworks.whale": "Whale",
        "entity.winterworks.cannonball": "Cannonball",
        "item.winterworks.whale_spawn_egg": "Whale Spawn Egg",
        "block.winterworks.whale_lure": "Whale Lure",
        "block.winterworks.cannon": "Cannon",
        "block.winterworks.whale_flesh": "Whale Flesh",
        "block.winterworks.whale_hide": "Whale Hide",
        "block.winterworks.nautilus_horn": "Nautilus Horn",
        "item.winterworks.nautilus_horn": "Nautilus Horn",
        "item.winterworks.nautilus_horn.bound": "Bound to %s",
        "item.winterworks.nautilus_horn.unbound": "Use on your tamed whale to bind it",
        "message.winterworks.whale.wild": "Only a whale you have tamed with its song answers a horn",
        "message.winterworks.whale.not_yours": "This whale answers its owner's horn",
        "message.winterworks.whale.bound": "The horn is bound to this whale",
        "message.winterworks.whale.tamed": "The whale sings back: it is yours",
        "message.winterworks.whale.song_failed": "The whale falls silent and swims off",
        "message.winterworks.whale.swallowed": "Swallowed whole! Wait for the whale to open its mouth",
        "message.winterworks.whale.spat_out": "The whale spits you out",
        "message.winterworks.horn.unbound": "This horn isn't bound to a whale",
        "message.winterworks.horn.no_whale": "No answer: your whale is too far away",
        "message.winterworks.horn.not_trusted": "The whale doesn't know you",
        "message.winterworks.horn.go": "The whale turns and swims where you point",
        "message.winterworks.horn.stop": "The whale slows and waits",
        "advancements.winterworks.ocean.whale_song.title": "Song of the Deep",
        "advancements.winterworks.ocean.whale_song.description": "Answer a whale's song with goat horns and tame it",
        "dimension.winterworks.whale_belly": "Whale Belly",
    })


def run(ctx):
    models(ctx)
    dimension(ctx)
    loot(ctx)
    recipes(ctx)
    tags(ctx)
    advancement(ctx)
    lang(ctx)
