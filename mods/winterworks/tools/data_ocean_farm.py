"""Data for the pearls, sea glass and hermit crabs (docs/OCEAN_UPDATE.md section 13). Called by gen_data.py with
ctx = gen_data.Ctx.

Blockstates and item models (the oysters, the shells, the sprinkler, the burrow and the sea glass piles are lowpix block
models written by examples/src/ocean_farm_blocks.py; the
2D icons and the 16 x 16 block textures by examples/src/winterworks_ocean_farm_art.py), block loot, recipes, tags, the
placed features, the crab's loot and the beach's suspicious sand, three advancements, re-pitched vanilla sounds for
any event sounds.json doesn't map yet, the particle definitions and lang/ocean_farm.json. Pearls and sea glass in
vanilla's and the ocean's chests are added in Java (oceanfarm.OceanFarmFeature).
"""
import json
import os
import sys

M = "winterworks"
COLOURS = ["green", "aqua", "amber", "white"]
COLOUR_NAMES = {"green": "Green", "aqua": "Aqua", "amber": "Amber", "white": "White"}
# the nacre set: base block -> prefix of its stairs/slab/wall
NACRE = {"polished_nacre": "polished_nacre", "nacre_bricks": "nacre_brick"}
# the hermit crab's sea shells as decoration blocks: <kind>_shell
SHELLS = {"moon": "Moon Shell", "conch": "Whelk Shell", "turban": "Turban Shell"}

# re-pitched vanilla sounds: name -> ([(file, pitch)], subtitle)
SOUNDS = {
    "block.oyster_cluster.open": ([("block/decorated_pot/insert_fail1", 1.4), ("mob/turtle/egg/egg_crack1", 1.5),
                                   ("mob/turtle/egg/egg_crack3", 1.6)], "Oyster opens"),
    "block.oyster_cluster.ripen": ([("block/amethyst/resonate1", 1.6), ("block/amethyst/resonate3", 1.7)], "Pearl gleams"),
    "block.oyster_cluster.deposit": ([("ambient/underwater/additions/bubbles2", 1.3), ("block/decorated_pot/insert2", 1.6)],
                                     "Pearl sinks"),
    "block.pearl_sprinkler.mist": ([("ambient/weather/rain1", 1.5), ("ambient/weather/rain4", 1.6), ("random/fizz", 1.9)],
                                   "Sprinkler mists"),
    "block.pearl_sprinkler.drip": ([("block/pointed_dripstone/drip_water1", 1.2), ("block/pointed_dripstone/drip_water4", 1.3)],
                                   None),
    "item.shell_grit.use": ([("block/composter/fill1", 1.2), ("item/brush/brush_sand_complete1", 1.3)], "Shell grit spread"),
    "entity.hermit_crab.ambient": ([("mob/armadillo/ambient1", 1.7), ("mob/armadillo/ambient3", 1.8),
                                    ("block/bamboo/sapling_hit1", 1.9)], "Hermit crab clicks"),
    "entity.hermit_crab.hurt": ([("mob/armadillo/hurt1", 1.6), ("mob/armadillo/hurt2", 1.7)], "Hermit crab hurts"),
    "entity.hermit_crab.death": ([("mob/armadillo/death1", 1.6), ("mob/armadillo/death2", 1.6)], "Hermit crab dies"),
    "entity.hermit_crab.step": ([("mob/spider/step1", 1.9), ("mob/spider/step2", 2.0), ("mob/spider/step3", 1.9)], None),
    "entity.hermit_crab.swap": ([("mob/armadillo/scute_drop1", 1.3), ("block/decorated_pot/insert1", 1.4)],
                                "Hermit crab swaps shells"),
    "entity.hermit_crab.hide": ([("mob/armadillo/hurt_reduced1", 1.6), ("mob/armadillo/hurt_reduced2", 1.7)], "Hermit crab hides"),
    "entity.hermit_crab.pick_up": ([("random/pop", 1.6)], "Hermit crab picks something up"),
    "entity.hermit_crab.drop_off": ([("block/barrel/open1", 1.7), ("random/pop", 1.2)], "Hermit crab stores something"),
    "entity.hermit_crab.eat": ([("mob/armadillo/eat1", 1.5), ("mob/armadillo/eat2", 1.6)], "Hermit crab eats"),
}

COLLECTS = ["#minecraft:villager_plantable_seeds", "#minecraft:saplings", "minecraft:wheat", "minecraft:carrot", "minecraft:potato",
            "minecraft:poisonous_potato", "minecraft:beetroot", "minecraft:melon_slice", "minecraft:melon", "minecraft:pumpkin",
            "minecraft:sugar_cane", "minecraft:cactus", "minecraft:bamboo", "minecraft:kelp", "minecraft:seagrass",
            "minecraft:sea_pickle", "minecraft:sweet_berries", "minecraft:glow_berries", "minecraft:cocoa_beans",
            "minecraft:nether_wart", "minecraft:torchflower", "minecraft:pitcher_plant", "minecraft:apple", "minecraft:pitcher_pod",
            "minecraft:torchflower_seeds"]

# the stairs blockstate: (facing, half, shape) -> (model suffix, x, y, uvlock), as vanilla's
STAIRS = {}
for _f, _y0 in (("east", 0), ("south", 90), ("west", 180), ("north", 270)):
    for _half in ("bottom", "top"):
        _x = 180 if _half == "top" else 0
        for _shape in ("straight", "inner_left", "inner_right", "outer_left", "outer_right"):
            _m = "" if _shape == "straight" else "_" + _shape.split("_")[0]
            _rot = _y0
            if _half == "bottom" and _shape.endswith("left"):
                _rot = _y0 - 90
            if _half == "top" and _shape.endswith("right"):
                _rot = _y0 + 90
            _rot %= 360
            STAIRS[f"facing={_f},half={_half},shape={_shape}"] = (_m, _x, _rot, not (_x == 0 and _rot == 0))


def display(gui_scale=0.625, gui_y=0.0, ground=0.25, fixed=0.5):
    """Block-like display transforms with a bigger inventory icon for small blocks."""
    s = lambda k: [k, k, k]  # noqa: E731
    return {"gui": {"rotation": [30, 225, 0], "translation": [0, gui_y, 0], "scale": s(gui_scale)},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": s(ground)},
            "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": s(fixed)},
            "head": {"rotation": [0, 0, 0], "translation": [0, 13, 7], "scale": s(1.0)},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": s(0.375)},
            "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": s(0.375)},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": s(0.4)},
            "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 0, 0], "scale": s(0.4)}}


def run(ctx):
    w, A, D = ctx.write, ctx.A, ctx.D

    def bs(name, obj):
        w(os.path.join(A, "blockstates", name + ".json"), obj)

    def bm(name, obj):
        w(os.path.join(A, "models", "block", name + ".json"), obj)

    def im(name, obj):
        w(os.path.join(A, "models", "item", name + ".json"), obj)

    def ref(model, **kw):
        return dict({"model": f"{M}:block/{model}"}, **kw)

    def turns(model):
        return [ref(model, y=y) if y else ref(model) for y in (0, 90, 180, 270)]

    def flat(name, texture=None):
        im(name, {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/{texture or name}"}})

    # ---------------------------------------------------------------------------------------- models
    # oysters: 1-4 to a block, four pearl stages (the art's models), each in four turns; the item is one ripe oyster
    bs("oyster_cluster", {"variants": {f"oysters={n},pearl={p},waterlogged={wl}": turns(f"oyster_cluster_{n}_{p}")
                                       for n in range(1, 5) for p in range(4) for wl in ("true", "false")}})
    im("oyster_cluster", {"parent": f"{M}:block/oyster_cluster_1_3", "display": display(1.2, 3.0, 0.5, 1.0)})
    # the hermit crab's shells as decorations: their mouths toward whoever placed them
    for k in SHELLS:
        bs(f"{k}_shell", {"variants": {f"facing={f},waterlogged={wl}": (ref(f"{k}_shell", y=y) if y else ref(f"{k}_shell"))
                                       for f, y in (("south", 0), ("west", 90), ("north", 180), ("east", 270))
                                       for wl in ("true", "false")}})
        im(f"{k}_shell", {"parent": f"{M}:block/{k}_shell", "display": display(0.9, 1.0, 0.45, 0.8)})
    # the sprinkler: standing or hanging (the art's models); powered and misting don't change its look
    bs("pearl_sprinkler", {"variants": {f"hanging={h}": ref("pearl_sprinkler_hanging" if h == "true" else "pearl_sprinkler")
                                        for h in ("true", "false")}})
    im("pearl_sprinkler", {"parent": f"{M}:block/pearl_sprinkler", "display": display(0.9, 0.5, 0.35, 0.7)})
    # the burrow: faces where you placed it from
    bs("crab_burrow", {"variants": {f"facing={f}": (ref("crab_burrow", y=y) if y else ref("crab_burrow"))
                                    for f, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270))}})
    im("crab_burrow", {"parent": f"{M}:block/crab_burrow", "display": display(0.8, 2.0, 0.35, 0.7)})
    # sea glass: 1-3 pebbles (the art's models, one texture per colour), in four turns; 2D icons
    for c in COLOURS:
        bs(f"{c}_sea_glass", {"variants": {f"pebbles={n}": turns(f"{c}_sea_glass_{n}") for n in (1, 2, 3)}})
        flat(f"{c}_sea_glass")
    # the nacre set (16 x 16 textures beside vanilla's stone)
    for base, prefix in NACRE.items():
        t = f"{M}:block/{base}"
        bm(base, {"parent": "minecraft:block/cube_all", "textures": {"all": t}})
        bs(base, {"variants": {"": ref(base)}})
        im(base, {"parent": f"{M}:block/{base}"})
        three = {"bottom": t, "side": t, "top": t}
        bm(prefix + "_stairs", {"parent": "minecraft:block/stairs", "textures": three})
        bm(prefix + "_stairs_inner", {"parent": "minecraft:block/inner_stairs", "textures": three})
        bm(prefix + "_stairs_outer", {"parent": "minecraft:block/outer_stairs", "textures": three})
        v = {}
        for key, (suffix, x, y, uv) in STAIRS.items():
            e = ref(prefix + "_stairs" + suffix)
            if x:
                e["x"] = x
            if y:
                e["y"] = y
            if uv:
                e["uvlock"] = True
            v[key] = e
        bs(prefix + "_stairs", {"variants": v})
        im(prefix + "_stairs", {"parent": f"{M}:block/{prefix}_stairs"})
        bm(prefix + "_slab", {"parent": "minecraft:block/slab", "textures": three})
        bm(prefix + "_slab_top", {"parent": "minecraft:block/slab_top", "textures": three})
        bs(prefix + "_slab", {"variants": {"type=bottom": ref(prefix + "_slab"), "type=double": ref(base),
                                           "type=top": ref(prefix + "_slab_top")}})
        im(prefix + "_slab", {"parent": f"{M}:block/{prefix}_slab"})
        for part in ("post", "side", "side_tall"):
            bm(f"{prefix}_wall_{part}", {"parent": f"minecraft:block/template_wall_{part}", "textures": {"wall": t}})
        bm(prefix + "_wall_inventory", {"parent": "minecraft:block/wall_inventory", "textures": {"wall": t}})
        mp = [{"apply": ref(prefix + "_wall_post"), "when": {"up": "true"}}]
        for kind, model in (("low", "_wall_side"), ("tall", "_wall_side_tall")):
            for side, y in (("north", 0), ("east", 90), ("south", 180), ("west", 270)):
                a = ref(prefix + model, uvlock=True)
                if y:
                    a["y"] = y
                mp.append({"apply": a, "when": {side: kind}})
        bs(prefix + "_wall", {"multipart": mp})
        im(prefix + "_wall", {"parent": f"{M}:block/{prefix}_wall_inventory"})
    # enriched farmland: vanilla's farmland (its own textures, so it matches any pack) with our grit speckles laid over
    # the top in the cutout layer, like the grass block's overlay
    for name, top in (("enriched_farmland", "minecraft:block/farmland"), ("enriched_farmland_moist", "minecraft:block/farmland_moist")):
        side = {"uv": [0, 1, 16, 16], "texture": "#dirt"}
        bm(name, {"parent": "minecraft:block/block", "textures": {"particle": "minecraft:block/dirt", "dirt": "minecraft:block/dirt",
                                                                  "top": top, "overlay": f"{M}:block/enriched_farmland_overlay"},
                  "elements": [
                      {"from": [0, 0, 0], "to": [16, 15, 16], "faces": {
                          "down": {"uv": [0, 0, 16, 16], "texture": "#dirt", "cullface": "down"},
                          "up": {"uv": [0, 0, 16, 16], "texture": "#top"},
                          "north": dict(side, cullface="north"), "south": dict(side, cullface="south"),
                          "west": dict(side, cullface="west"), "east": dict(side, cullface="east")}},
                      {"from": [0, 0, 0], "to": [16, 15, 16], "faces": {"up": {"uv": [0, 0, 16, 16], "texture": "#overlay"}}}]})
    bs("enriched_farmland", {"variants": {f"moisture={m}": ref("enriched_farmland_moist" if m == 7 else "enriched_farmland")
                                          for m in range(8)}})
    im("enriched_farmland", {"parent": f"{M}:block/enriched_farmland_moist"})

    # glass: frosted sea glass in four colours and greenhouse glass, blocks and panes (vanilla's pane templates); the
    # pane items show the pane itself in 3D
    def glass(name):
        t = f"{M}:block/{name}"
        bm(name, {"parent": "minecraft:block/cube_all", "textures": {"all": t}})
        bs(name, {"variants": {"": ref(name)}})
        im(name, {"parent": f"{M}:block/{name}"})
        pane, edge = t, t + "_pane_top"
        p = name + "_pane"
        for part, tmpl in (("post", "template_glass_pane_post"), ("side", "template_glass_pane_side"),
                           ("side_alt", "template_glass_pane_side_alt"), ("noside", "template_glass_pane_noside"),
                           ("noside_alt", "template_glass_pane_noside_alt")):
            bm(f"{p}_{part}", {"parent": f"minecraft:block/{tmpl}", "textures": {"pane": pane, "edge": edge}})
        bs(p, {"multipart": [
            {"apply": ref(p + "_post")},
            {"when": {"north": "true"}, "apply": ref(p + "_side")},
            {"when": {"east": "true"}, "apply": ref(p + "_side", y=90)},
            {"when": {"south": "true"}, "apply": ref(p + "_side_alt")},
            {"when": {"west": "true"}, "apply": ref(p + "_side_alt", y=90)},
            {"when": {"north": "false"}, "apply": ref(p + "_noside")},
            {"when": {"east": "false"}, "apply": ref(p + "_noside_alt")},
            {"when": {"south": "false"}, "apply": ref(p + "_noside_alt", y=90)},
            {"when": {"west": "false"}, "apply": ref(p + "_noside", y=270)}]})
        im(p, {"parent": "minecraft:block/block", "textures": {"particle": pane, "pane": pane, "edge": edge},
               "elements": [{"from": [0, 0, 7], "to": [16, 16, 9], "faces": {
                   "north": {"uv": [16, 0, 0, 16], "texture": "#pane"}, "south": {"uv": [0, 0, 16, 16], "texture": "#pane"},
                   "east": {"uv": [7, 0, 9, 16], "texture": "#edge"}, "west": {"uv": [7, 0, 9, 16], "texture": "#edge"},
                   "up": {"uv": [7, 0, 9, 16], "texture": "#edge", "rotation": 90},
                   "down": {"uv": [7, 0, 9, 16], "texture": "#edge", "rotation": 90}}}],
               "display": dict(display(), gui={"rotation": [30, 225, 0], "translation": [0, 0, 0], "scale": [0.625] * 3})})
    for c in COLOURS:
        glass(f"{c}_frosted_sea_glass")
    glass("greenhouse_glass")

    # items: 32 x 32 icons; the compass turns its needle through 32 frames (vanilla's angle property)
    for n in ("pearl", "shell_fragments", "shell_grit"):
        flat(n)
    # worn in the head slot the necklace is drawn round the neck (client.oceanfarm.NecklaceRenderer): no item on the head
    im("pearl_necklace", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/pearl_necklace"},
                          "display": {"head": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0, 0, 0]}}})
    im("hermit_crab_spawn_egg", {"parent": "minecraft:item/template_spawn_egg"})
    overrides = [{"predicate": {"angle": 0.0}, "model": f"{M}:item/pearl_compass"}]
    for k in range(1, 33):
        frame = (16 + k) % 32
        model = f"{M}:item/pearl_compass" if frame == 16 else f"{M}:item/pearl_compass_{frame:02d}"
        overrides.append({"predicate": {"angle": round((2 * k - 1) / 64, 6)}, "model": model})
    im("pearl_compass", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/pearl_compass_16"},
                         "overrides": overrides})
    for f in range(32):
        if f != 16:
            flat(f"pearl_compass_{f:02d}")

    # ---------------------------------------------------------------------------------------- particles
    for name, n in (("filtered_water", 4), ("sprinkler_mist", 6), ("sprinkler_drop", 3)):
        w(os.path.join(A, "particles", name + ".json"), {"textures": [f"{M}:{name}_{i}" for i in range(n)]})

    # ---------------------------------------------------------------------------------------- loot
    def loot(path, obj):
        w(os.path.join(D, M, "loot_table", *path.split("/")) + ".json", obj)

    survives = [{"condition": "minecraft:survives_explosion"}]
    silk = {"condition": "minecraft:match_tool", "predicate": {"predicates": {"minecraft:enchantments": [
        {"enchantments": "minecraft:silk_touch", "levels": {"min": 1}}]}}}

    def drops(name, item=None):
        loot("blocks/" + name, {"type": "minecraft:block", "pools": [{"rolls": 1, "bonus_rolls": 0, "entries": [
            {"type": "minecraft:item", "name": item or f"{M}:{name}"}], "conditions": survives}]})

    solid = list(NACRE) + [p + s for p in NACRE.values() for s in ("_stairs", "_wall")] + ["pearl_sprinkler", "crab_burrow"] \
        + [f"{k}_shell" for k in SHELLS]
    for b in solid:
        drops(b)
    for prefix in NACRE.values():
        slab = prefix + "_slab"
        loot("blocks/" + slab, {"type": "minecraft:block", "pools": [{"rolls": 1, "bonus_rolls": 0, "entries": [
            {"type": "minecraft:item", "name": f"{M}:{slab}", "functions": [
                {"function": "minecraft:set_count", "count": 2, "add": False, "conditions": [
                    {"condition": "minecraft:block_state_property", "block": f"{M}:{slab}", "properties": {"type": "double"}}]},
                {"function": "minecraft:explosion_decay"}]}]}]})
    # oysters drop themselves, every one, and a pearl each too if they were ripe
    def per_oyster(name):
        return [{"function": "minecraft:set_count", "count": n, "add": False, "conditions": [
            {"condition": "minecraft:block_state_property", "block": f"{M}:oyster_cluster", "properties": {"oysters": str(n)}}]}
            for n in range(1, 5)]
    loot("blocks/oyster_cluster", {"type": "minecraft:block", "pools": [
        {"rolls": 1, "bonus_rolls": 0, "entries": [{"type": "minecraft:item", "name": f"{M}:oyster_cluster",
                                                    "functions": per_oyster("oyster_cluster")}], "conditions": survives},
        {"rolls": 1, "bonus_rolls": 0, "entries": [{"type": "minecraft:item", "name": f"{M}:pearl", "functions": per_oyster("pearl")}],
         "conditions": survives + [
            {"condition": "minecraft:block_state_property", "block": f"{M}:oyster_cluster", "properties": {"pearl": "3"}}]}]})
    drops("enriched_farmland", "minecraft:dirt")
    for c in COLOURS:   # a pile drops all its pebbles
        name = f"{c}_sea_glass"
        loot("blocks/" + name, {"type": "minecraft:block", "pools": [{"rolls": 1, "bonus_rolls": 0, "entries": [
            {"type": "minecraft:item", "name": f"{M}:{name}", "functions": [
                {"function": "minecraft:set_count", "count": n, "add": False, "conditions": [
                    {"condition": "minecraft:block_state_property", "block": f"{M}:{name}", "properties": {"pebbles": str(n)}}]}
                for n in (2, 3)] + [{"function": "minecraft:explosion_decay"}]}]}]})
    for name in [f"{c}_frosted_sea_glass{p}" for c in COLOURS for p in ("", "_pane")] + ["greenhouse_glass", "greenhouse_glass_pane"]:
        loot("blocks/" + name, {"type": "minecraft:block", "pools": [{"rolls": 1, "bonus_rolls": 0, "conditions": [silk],
                                                                      "entries": [{"type": "minecraft:item", "name": f"{M}:{name}"}]}]})
    # the crab: maybe a shell fragment
    loot("entities/hermit_crab", {"type": "minecraft:entity", "pools": [{"rolls": 1, "entries": [
        {"type": "minecraft:item", "name": f"{M}:shell_fragments", "functions": [
            {"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 0, "max": 1}},
            {"function": "minecraft:enchanted_count_increase", "enchantment": "minecraft:looting",
             "count": {"type": "minecraft:uniform", "min": 0, "max": 1}}]}]}]})
    # the beach's suspicious sand: one find a brush
    loot("archaeology/beach_sand", {"type": "minecraft:archaeology", "pools": [{"rolls": 1, "entries": [
        {"type": "minecraft:item", "name": f"{M}:{c}_sea_glass", "weight": 4} for c in COLOURS] + [
        {"type": "minecraft:item", "name": f"{M}:shell_fragments", "weight": 6},
        {"type": "minecraft:item", "name": "minecraft:nautilus_shell", "weight": 1},
        {"type": "minecraft:item", "name": f"{M}:pearl", "weight": 1},
        {"type": "minecraft:item", "name": "minecraft:gold_nugget", "weight": 3},
        {"type": "minecraft:item", "name": "minecraft:bone_meal", "weight": 3},
        {"type": "minecraft:item", "name": f"{M}:turtle_shell_shard", "weight": 1}]}]})

    # ---------------------------------------------------------------------------------------- recipes
    R = os.path.join(D, M, "recipe")

    def recipe(name, obj):
        w(os.path.join(R, name + ".json"), obj)

    def key(d):
        return {c: ({"tag": v[1:]} if v.startswith("#") else {"item": v}) for c, v in d.items()}

    def shaped(name, pattern, k, result, count=1, category="building"):
        recipe(name, {"type": "minecraft:crafting_shaped", "category": category, "pattern": pattern, "key": key(k),
                      "result": {"id": result, "count": count}})

    def cutting(src, dst, count=1):
        recipe(f"{dst.split(':')[1]}_from_{src.split(':')[1]}_stonecutting", {"type": "minecraft:stonecutting",
               "ingredient": {"item": src}, "result": {"id": dst, "count": count}})

    pearl = f"{M}:pearl"
    shaped("polished_nacre", [" C ", "CPC", " C "], {"C": "minecraft:calcite", "P": pearl}, f"{M}:polished_nacre", 4)
    shaped("nacre_bricks", ["##", "##"], {"#": f"{M}:polished_nacre"}, f"{M}:nacre_bricks", 4)
    for base, prefix in NACRE.items():
        b = f"{M}:{base}"
        shaped(prefix + "_stairs", ["#  ", "## ", "###"], {"#": b}, f"{M}:{prefix}_stairs", 4)
        shaped(prefix + "_slab", ["###"], {"#": b}, f"{M}:{prefix}_slab", 6)
        shaped(prefix + "_wall", ["###", "###"], {"#": b}, f"{M}:{prefix}_wall", 6, "misc")
    for src, outs in (("polished_nacre", ["nacre_bricks", "polished_nacre", "nacre_brick"]), ("nacre_bricks", ["nacre_brick"])):
        for o in outs:
            if o == "nacre_bricks":
                cutting(f"{M}:{src}", f"{M}:nacre_bricks")
                continue
            cutting(f"{M}:{src}", f"{M}:{o}_stairs")
            cutting(f"{M}:{src}", f"{M}:{o}_slab", 2)
            cutting(f"{M}:{src}", f"{M}:{o}_wall")
    shaped("pearl_compass", [" P ", "PCP", " P "], {"P": pearl, "C": "minecraft:compass"}, f"{M}:pearl_compass", 1, "equipment")
    shaped("pearl_sprinkler", [" P ", "CBC", " C "], {"P": pearl, "C": "minecraft:copper_ingot", "B": "minecraft:bucket"},
           f"{M}:pearl_sprinkler", 1, "redstone")
    shaped("pearl_necklace", ["S S", "P P", "PPP"], {"S": "minecraft:string", "P": pearl}, f"{M}:pearl_necklace", 1, "equipment")
    shaped("crab_burrow", ["SFS", "SSS"], {"S": "minecraft:sand", "F": f"{M}:shell_fragments"}, f"{M}:crab_burrow", 1, "misc")
    recipe("shell_grit", {"type": "minecraft:crafting_shapeless", "category": "misc",
                          "ingredients": [{"item": f"{M}:shell_fragments"}], "result": {"id": f"{M}:shell_grit", "count": 1}})
    cutting(f"{M}:shell_fragments", f"{M}:shell_grit", 2)
    for c in COLOURS:
        shaped(f"{c}_frosted_sea_glass", ["GGG", "GSG", "GGG"], {"G": "minecraft:glass", "S": f"{M}:{c}_sea_glass"},
               f"{M}:{c}_frosted_sea_glass", 8)
        shaped(f"{c}_frosted_sea_glass_pane", ["###", "###"], {"#": f"{M}:{c}_frosted_sea_glass"}, f"{M}:{c}_frosted_sea_glass_pane", 16,
               "misc")
    shaped("greenhouse_glass", ["GGG", "SSS", "GGG"], {"G": "minecraft:glass", "S": f"#{M}:sea_glass"}, f"{M}:greenhouse_glass", 6)
    shaped("greenhouse_glass_pane", ["###", "###"], {"#": f"{M}:greenhouse_glass"}, f"{M}:greenhouse_glass_pane", 16, "misc")

    # ---------------------------------------------------------------------------------------- tags
    def tag(path, values):
        w(os.path.join(D, *path) + ".json", {"replace": False, "values": values})

    ids = lambda names: [f"{M}:{n}" for n in names]  # noqa: E731
    nacre_blocks = list(NACRE) + [p + s for p in NACRE.values() for s in ("_stairs", "_slab", "_wall")]
    for kind in ("block", "item"):
        tag(["minecraft", "tags", kind, "stairs"], ids([p + "_stairs" for p in NACRE.values()]))
        tag(["minecraft", "tags", kind, "slabs"], ids([p + "_slab" for p in NACRE.values()]))
        tag(["minecraft", "tags", kind, "walls"], ids([p + "_wall" for p in NACRE.values()]))
    tag(["minecraft", "tags", "block", "mineable", "pickaxe"], ids(nacre_blocks + ["pearl_sprinkler", "oyster_cluster"]))
    tag(["minecraft", "tags", "block", "mineable", "shovel"], ids(["crab_burrow", "enriched_farmland"]))
    glass_blocks = ids([f"{c}_frosted_sea_glass" for c in COLOURS] + ["greenhouse_glass"])
    tag(["minecraft", "tags", "block", "impermeable"], glass_blocks)
    tag([M, "tags", "block", "oyster_beds"], ["minecraft:sand", "minecraft:red_sand", "minecraft:gravel", f"{M}:ash_sand"])
    tag([M, "tags", "block", "greenhouse_glass"], ids(["greenhouse_glass", "greenhouse_glass_pane"]))
    tag([M, "tags", "block", "hermit_crabs_spawnable_on"], ["minecraft:sand", "minecraft:gravel", "minecraft:suspicious_sand"])
    tag([M, "tags", "item", "hermit_crab_collects"], COLLECTS)
    tag([M, "tags", "item", "sea_glass"], ids([f"{c}_sea_glass" for c in COLOURS]))
    tag(["minecraft", "tags", "entity_type", "can_breathe_under_water"], [f"{M}:hermit_crab"])
    tag([M, "tags", "entity_type", "filter_breeders"], ["minecraft:turtle", "minecraft:axolotl", "minecraft:frog", f"{M}:hermit_crab"])

    # ---------------------------------------------------------------------------------------- worldgen
    W = os.path.join(D, M, "worldgen")
    floor = [{"type": "minecraft:in_square"}, {"type": "minecraft:heightmap", "heightmap": "OCEAN_FLOOR_WG"}, {"type": "minecraft:biome"}]
    for f in ("oyster_patch", "beach_sea_glass"):
        w(os.path.join(W, "configured_feature", f + ".json"), {"type": f"{M}:{f}", "config": {}})
    w(os.path.join(W, "placed_feature", "reef_oysters.json"), {"feature": f"{M}:oyster_patch", "placement": [
        {"type": "minecraft:count", "count": 2}] + floor})
    w(os.path.join(W, "placed_feature", "shelf_oysters.json"), {"feature": f"{M}:oyster_patch", "placement": [
        {"type": "minecraft:rarity_filter", "chance": 3}] + floor})
    w(os.path.join(W, "placed_feature", "beach_sea_glass.json"), {"feature": f"{M}:beach_sea_glass", "placement": [
        {"type": "minecraft:rarity_filter", "chance": 5}, {"type": "minecraft:in_square"},
        {"type": "minecraft:heightmap", "heightmap": "WORLD_SURFACE_WG"}, {"type": "minecraft:biome"}]})

    # ---------------------------------------------------------------------------------------- advancements
    def adv(name, parent, icon, criteria, frame="task"):
        w(os.path.join(D, M, "advancement", "husbandry", name + ".json"), {
            "parent": parent,
            "display": {"icon": {"id": icon}, "title": {"translate": f"advancements.{M}.{name}.title"},
                        "description": {"translate": f"advancements.{M}.{name}.description"}, "frame": frame,
                        "show_toast": True, "announce_to_chat": True, "hidden": False},
            "criteria": criteria, "requirements": [list(criteria)]})

    adv("pearl_diver", "minecraft:husbandry/root", f"{M}:pearl",
        {"pearl": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": f"{M}:pearl"}]}}})
    adv("treasure_sense", f"{M}:husbandry/pearl_diver", f"{M}:pearl_compass",
        {"compass": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": f"{M}:pearl_compass"}]}}})
    adv("crab_crew", "minecraft:husbandry/root", f"{M}:crab_burrow",
        {"crab": {"trigger": "minecraft:tame_animal", "conditions": {"entity": {"type": f"{M}:hermit_crab"}}}})

    # ---------------------------------------------------------------------------------------- sounds, lang
    subs = sounds(ctx)
    lang = {"entity.winterworks.hermit_crab": "Hermit Crab"}
    blocks = {"oyster_cluster": "Pearl Oyster", "pearl_sprinkler": "Pearl Sprinkler", "crab_burrow": "Crab Burrow",
              "enriched_farmland": "Enriched Farmland", "greenhouse_glass": "Greenhouse Glass",
              "greenhouse_glass_pane": "Greenhouse Glass Pane"}
    for base, prefix in NACRE.items():
        name = "Polished Nacre" if base == "polished_nacre" else "Nacre Brick"
        blocks[base] = "Polished Nacre" if base == "polished_nacre" else "Nacre Bricks"
        blocks[prefix + "_stairs"] = name + " Stairs"
        blocks[prefix + "_slab"] = name + " Slab"
        blocks[prefix + "_wall"] = name + " Wall"
    for k, name in SHELLS.items():
        blocks[f"{k}_shell"] = name
    for c in COLOURS:
        blocks[f"{c}_sea_glass"] = f"{COLOUR_NAMES[c]} Sea Glass"
        blocks[f"{c}_frosted_sea_glass"] = f"{COLOUR_NAMES[c]} Frosted Sea Glass"
        blocks[f"{c}_frosted_sea_glass_pane"] = f"{COLOUR_NAMES[c]} Frosted Sea Glass Pane"
    for b, name in blocks.items():
        lang[f"block.{M}.{b}"] = name
    for i, name in {"pearl": "Pearl", "pearl_compass": "Pearl Compass", "pearl_necklace": "Pearl Necklace",
                    "shell_fragments": "Shell Fragments", "shell_grit": "Shell Grit",
                    "hermit_crab_spawn_egg": "Hermit Crab Spawn Egg"}.items():
        lang[f"item.{M}.{i}"] = name
    tips = {"item.winterworks.pearl_compass.tip": "Points to the nearest sunken treasure or deep shipwreck",
            "item.winterworks.pearl_necklace.tip": "Worn on the head: luck and longer breath",
            "item.winterworks.shell_grit.tip": "Enriches farmland; grows sea plants and coral underwater",
            "block.winterworks.oyster_cluster.tip": "Place up to 4 together; underwater they glow and grow pearls. Shear ripe ones",
            "block.winterworks.moon_shell.tip": "A hermit crab's shell: give it back to a crab",
            "block.winterworks.conch_shell.tip": "A hermit crab's shell: give it back to a crab",
            "block.winterworks.turban_shell.tip": "A hermit crab's shell: give it back to a crab",
            "block.winterworks.pearl_sprinkler.tip": "Waters farmland 4 blocks round; a redstone pulse makes a growing mist",
            "block.winterworks.crab_burrow.tip": "A home for a tamed hermit crab",
            "block.winterworks.enriched_farmland.tip": "Ripe crops drop one more; never trampled",
            "block.winterworks.greenhouse_glass.tip": "Crops under it grow faster and are safe from frost",
            "block.winterworks.greenhouse_glass_pane.tip": "Crops under it grow faster and are safe from frost"}
    lang.update(tips)
    for name, (t, d) in {"pearl_diver": ("Pearl Diver", "Open a ripe oyster with shears and take its pearl"),
                         "treasure_sense": ("Treasure Sense", "Make a Pearl Compass that points to the treasure of the deep"),
                         "crab_crew": ("Crab Crew", "Tame a hermit crab with kelp")}.items():
        lang[f"advancements.{M}.{name}.title"] = t
        lang[f"advancements.{M}.{name}.description"] = d
    lang.update(subs)
    w(os.path.join(ctx.L, "ocean_farm.json"), lang)


def sounds(ctx):
    """Adds the re-pitched vanilla sounds for events nobody else (gen_data's list, the sound map) has defined; returns
    their subtitles. Unknown vanilla files are reported (with the vanilla sound index, if there is one)."""
    path = os.path.join(ctx.A, "sounds.json")
    with open(path, encoding="utf-8") as fh:
        defs = json.load(fh)
    known = None
    idx = "/tmp/claude-0/sounds_121.json"
    if os.path.exists(idx):
        known = {s.replace("minecraft/sounds/", "").replace(".ogg", "") for s in json.load(open(idx))}
    subs = {}
    for name, (files, subtitle) in SOUNDS.items():
        if known is not None:
            for f, _ in files:
                if f not in known:
                    print("unknown vanilla sound", f, file=sys.stderr)
        if name in defs:
            continue
        d = {"sounds": [{"name": "minecraft:" + f, "pitch": p} for f, p in files]}
        if subtitle:
            d["subtitle"] = f"subtitles.{ctx.M}.{name}"
        defs[name] = d
    for name, (_, subtitle) in SOUNDS.items():
        if subtitle and defs.get(name, {}).get("subtitle") == f"subtitles.{ctx.M}.{name}":
            subs[f"subtitles.{ctx.M}.{name}"] = subtitle
    ctx.write(path, defs)
    return subs
