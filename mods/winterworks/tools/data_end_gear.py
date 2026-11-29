"""Data for the gear (docs/END_UPDATE.md sections 9, 11-13): End Glider, Obsidian Shield, Monolith Wand, petrification,
Dragon Egg cracking, Dragonling. Called by gen_data.py with ctx = gen_data.Ctx.

Item models (the glider is 3D everywhere, drawn by client.endgear's BuiltinItemRenderer with identity transforms; the
shield's and the wand's are in data_weapons.py with the other weapons), the cracked Dragon Egg item models and the
override on minecraft:dragon_egg, recipes, the petrify_immune entity tag, enchantability tags, placeholder sounds for
any gear event sounds.json doesn't map yet, and lang/end_gear.json.
"""
import json
import os

# Re-pitched vanilla sounds for the gear's events, used only while sounds.json has no entry for them:
# name -> ([(file, pitch)], subtitle)
PLACEHOLDER_SOUNDS = {
    "item.end_glider.flap": ([("mob/phantom/flap1", 0.9), ("mob/phantom/flap2", 1.0), ("mob/phantom/flap3", 0.95)],
                             "Glider wings beat"),
    "item.end_glider.jet": ([("fire/fire", 1.6), ("fire/ignite", 1.8), ("mob/blaze/breathe1", 1.4)], "Glider jets roar"),
    "item.end_glider.overheat": ([("random/fizz", 0.6), ("mob/ghast/fireball4", 0.7), ("liquid/lavapop", 0.6)],
                                 "Glider overheats"),
    "item.end_glider.cooled": ([("block/amethyst/resonate1", 1.6), ("random/fizz", 1.6)], "Glider cools"),
    "item.end_glider.empty": ([("block/beacon/deactivate", 1.4), ("block/respawn_anchor/deplete1", 1.5)], "Glider runs flat"),
    "item.end_glider.recharge": ([("block/beacon/activate", 1.7), ("block/amethyst/resonate3", 1.3)], "Glider charges"),
    "item.end_glider.boost": ([("fireworks/launch1", 0.8), ("mob/breeze/shoot", 0.7)], "Glider boosts"),
    "item.obsidian_shield.reflect": ([("random/anvil_land", 1.6), ("random/glass1", 0.6)], "Shield reflects"),
    "item.obsidian_shield.shockwave": ([("random/explode1", 1.4), ("mob/warden/sonic_boom1", 1.6)], "Shield shockwave"),
    "item.monolith_wand.petrify": ([("block/beacon/power1", 1.6), ("mob/evocation_illager/cast1", 0.6)], "Wand petrifies"),
    "effect.petrified.encase": ([("dig/stone1", 0.5), ("dig/stone2", 0.55), ("block/respawn_anchor/charge1", 0.6)],
                                "Encased in obsidian"),
    "effect.petrified.shatter": ([("random/glass1", 0.5), ("random/glass2", 0.45), ("random/glass3", 0.5)], "Obsidian shatters"),
    "entity.dragonling.ambient": ([("mob/enderdragon/growl1", 2.0), ("mob/enderdragon/growl2", 2.0), ("mob/enderdragon/growl3", 1.9)],
                                  "Dragonling chirrs"),
    "entity.dragonling.hurt": ([("mob/enderdragon/hit1", 1.8), ("mob/enderdragon/hit2", 1.8), ("mob/enderdragon/hit3", 1.9)],
                               "Dragonling hurts"),
    "entity.dragonling.death": ([("mob/enderdragon/end", 2.0)], "Dragonling dies"),
    "entity.dragonling.eat": ([("random/eat1", 1.2), ("random/eat2", 1.3), ("random/eat3", 1.2)], "Dragonling eats"),
    "entity.dragonling.roar": ([("mob/enderdragon/growl3", 1.4), ("mob/enderdragon/growl4", 1.3)], "Dragonling roars"),
    "entity.dragonling.flap": ([("mob/enderdragon/wings1", 1.6), ("mob/enderdragon/wings2", 1.6), ("mob/enderdragon/wings3", 1.5)],
                               "Dragonling flaps"),
    "entity.dragonling.breath": ([("mob/enderdragon/growl1", 1.1), ("mob/ghast/fireball4", 0.8), ("fire/ignite", 0.7)],
                                 "Dragonling breathes fire"),
    "entity.dragonling.hatch": ([("random/glass2", 0.6), ("mob/turtle/baby/egg_hatched1", 0.7), ("mob/turtle/baby/egg_hatched2", 0.7)],
                                "Dragonling hatches"),
    "item.dragon_egg.crack": ([("mob/turtle/egg/egg_crack1", 0.6), ("mob/turtle/egg/egg_crack2", 0.6), ("mob/turtle/egg/egg_crack3", 0.6)],
                              "Dragon Egg cracks"),
}

IDENTITY = {k: {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]}
            for k in ("gui", "ground", "fixed", "head", "thirdperson_righthand", "thirdperson_lefthand",
                      "firstperson_righthand", "firstperson_lefthand")}


def has_texture(ctx, path):
    return os.path.exists(os.path.join(ctx.A, "textures", path + ".png"))


def item_models(ctx):
    M = ctx.M
    models = os.path.join(ctx.A, "models", "item")

    def item(name, obj):
        ctx.write(os.path.join(models, name + ".json"), obj)

    # (the Obsidian Shield's and the Monolith Wand's item models: data_weapons.py)
    item("end_glider", {"parent": "minecraft:builtin/entity", "gui_light": "front",
                        "textures": {"particle": "minecraft:item/phantom_membrane"}, "display": IDENTITY})
    item("dragonling_spawn_egg", {"parent": "minecraft:item/template_spawn_egg"})
    # End Pollen, the Stew of Eclipse, the Void Rod and the cracked Dragon Eggs (vanilla's 3D egg with our cracks): their
    # item models are vanilla's icons restyled, written by tools/data_icons.py
    ctx.write(os.path.join(ctx.RES, "assets", "minecraft", "models", "item", "dragon_egg.json"), {
        "parent": "minecraft:block/dragon_egg",
        "overrides": [{"predicate": {f"{M}:egg_cracks": 0.5}, "model": f"{M}:item/dragon_egg_cracked_1"},
                      {"predicate": {f"{M}:egg_cracks": 1.0}, "model": f"{M}:item/dragon_egg_cracked_2"}]})


def recipe(ctx, name, pattern, key):
    k = {c: ({"tag": v[1:]} if v.startswith("#") else {"item": v}) for c, v in key.items()}
    ctx.write(os.path.join(ctx.D, ctx.M, "recipe", name + ".json"), {
        "type": "minecraft:crafting_shaped", "category": "equipment", "pattern": pattern, "key": k,
        "result": {"id": f"{ctx.M}:{name}", "count": 1}})


def recipes(ctx):
    M = ctx.M
    recipe(ctx, "obsidian_shield", ["SIS", "SSS", " S "], {"S": f"{M}:obsidian_shard", "I": "minecraft:iron_ingot"})
    # the Monolith Brute's plates (section 17): a second way to the Obsidian Shield, and its upgrade, the Bulwark
    ctx.write(os.path.join(ctx.D, M, "recipe", "obsidian_shield_from_plates.json"), {
        "type": "minecraft:crafting_shaped", "category": "equipment", "pattern": ["SPS", "SPS", " S "],
        "key": {"S": {"item": f"{M}:obsidian_shard"}, "P": {"item": f"{M}:monolith_plate"}},
        "result": {"id": f"{M}:obsidian_shield", "count": 1}})
    ctx.write(os.path.join(ctx.D, M, "recipe", "monolith_bulwark_smithing.json"), {
        "type": "minecraft:smithing_transform", "template": {"item": f"{M}:monolith_crest"},
        "base": {"item": f"{M}:obsidian_shield"}, "addition": {"item": f"{M}:monolith_plate"},
        "result": {"id": f"{M}:monolith_bulwark", "count": 1}})
    recipe(ctx, "monolith_wand", [" E ", "OCO", " R "], {"E": f"{M}:monolith_eye", "O": "minecraft:obsidian",
                                                          "C": f"{M}:meteorite_core", "R": f"{M}:void_rod"})
    recipe(ctx, "end_glider", ["WSW", "GMG", "PSP"], {"W": f"{M}:enderfly_wing", "S": "minecraft:shulker_shell",
                                                      "G": f"{M}:gucker_gland", "M": f"{M}:meteorite",
                                                      "P": "minecraft:phantom_membrane"})
    ctx.write(os.path.join(ctx.D, M, "recipe", "stew_of_eclipse.json"), {
        "type": "minecraft:crafting_shapeless", "category": "misc",
        "ingredients": [{"item": f"{M}:end_pollen"}, {"item": "minecraft:chorus_fruit"}, {"item": "minecraft:bowl"}],
        "result": {"id": f"{M}:stew_of_eclipse", "count": 1}})


def tags(ctx):
    M = ctx.M
    ctx.write(os.path.join(ctx.D, M, "tags", "entity_type", "petrify_immune.json"), {"replace": False, "values": [
        "minecraft:ender_dragon", "minecraft:wither", "minecraft:warden", f"{M}:monolith", f"{M}:frost_mauler"]})
    # (no Unbreaking or Mending: every End gear item runs on End Power, not durability; END_UPDATE.md section 19)


def placeholder_sounds(ctx):
    """Adds the gear sound events that sounds.json doesn't have yet; returns the subtitles for those (only)."""
    path = os.path.join(ctx.A, "sounds.json")
    sounds = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    subs = {}
    for name, (files, subtitle) in PLACEHOLDER_SOUNDS.items():
        if name in sounds:
            continue
        sounds[name] = {"sounds": [{"name": "minecraft:" + f, "pitch": p} for f, p in files],
                        "subtitle": f"subtitles.{ctx.M}.{name}"}
        subs[f"subtitles.{ctx.M}.{name}"] = subtitle
    if subs:
        ctx.write(path, sounds)
    return subs


def lang(ctx, subtitles):
    L = {
        "item.winterworks.obsidian_shield": "Obsidian Shield",
        "item.winterworks.obsidian_shield.tip": "Throws half of every blocked hit back at the attacker",
        "item.winterworks.obsidian_shield.tip2": "Sneak as you raise it: a knockback shockwave (5 s cooldown)",
        "item.winterworks.monolith_bulwark": "Monolith Bulwark",
        "item.winterworks.monolith_bulwark.tip": "A tower shield: it stops blows from wider round you",
        "item.winterworks.monolith_bulwark.tip2": "Sneak as you raise it: a mighty shockwave (5 s cooldown)",
        "item.winterworks.monolith_wand": "Monolith Wand",
        "item.winterworks.monolith_wand.tip": "Petrifies a creature in obsidian for 8 s. Bosses resist",
        "item.winterworks.monolith_wand.tip2": "Sneak and hold use to charge it, then let go: a meteorite falls where you look",
        "block.winterworks.impact_light": "Meteor Flash",
        "item.winterworks.end_glider": "End Glider",
        "item.winterworks.end_glider.tip": "Hold use while falling to glide: dive for speed, pull up to climb",
        "item.winterworks.end_glider.tip2": "With an Elytra: press use to beat the wings",
        "item.winterworks.end_glider.tip4": "Flying too fast overheats it: it cuts out and burns you",
        "item.winterworks.end_glider.heat": "Heat: %s%%",
        "item.winterworks.end_glider.overheated": "Overheated! Cooling down...",
        "item.winterworks.end_bulb.tip2": "Tops up the End Power of the End gear you carry",
        # End Power (END_UPDATE.md section 19): every End gear item's tooltip
        "item.winterworks.end_power": "End Power: %s%%",
        "item.winterworks.end_power.depleted": "Depleted",
        "item.winterworks.end_power.depleted2": "Its power is spent: useless until repaired",
        "item.winterworks.end_power.recharge": "Recharges slowly in the End, fast under an eclipse; End Bulbs top it up",
        "item.winterworks.obsidian_shield.repair": "Repair: Obsidian Shards (+25%) or Monolith Plates (+50%), in an anvil or clicked onto it",
        "item.winterworks.monolith_bulwark.repair": "Repair: Obsidian Shards (+25%) or Monolith Plates (+50%), in an anvil or clicked onto it",
        "item.winterworks.monolith_wand.repair": "Repair: a Monolith Eye (full power), in an anvil or clicked onto it",
        "item.winterworks.end_glider.repair": "Repair: Enderfly Wings (+25% each), in an anvil or clicked onto it",
        "item.winterworks.end_pollen": "End Pollen",
        "item.winterworks.end_pollen.tip": "Shorn from an open End Bloom",
        "item.winterworks.stew_of_eclipse": "Stew of Eclipse",
        "item.winterworks.stew_of_eclipse.tip": "Its power wakes only beneath an End Eclipse",
        "item.winterworks.stew_of_eclipse.tip2": "Otherwise, just a thin violet broth",
        "item.winterworks.dragonling_spawn_egg": "Dragonling Spawn Egg",
        "entity.winterworks.dragonling": "Dragonling",
        "effect.winterworks.petrified": "Petrified",
        "key.winterworks.dragon_breath": "Dragon Breath (riding a Dragonling)",
        "key.categories.winterworks": "Winterworks",
        "message.winterworks.dragonling.breath": "Dragon's breath: %s / %s",
        "message.winterworks.dragonling.no_breath": "Out of breath: feed it a bottle of Dragon's Breath",
    }
    L.update(subtitles)
    ctx.write(os.path.join(ctx.L, "end_gear.json"), L)


def wand_fx(ctx):
    """The Monolith Wand's particles (textures: examples/src/monolith_wand_fx.py) and its meteor's flash of light, an
    invisible block like vanilla's light (endgear.ImpactLightBlock: levels 0-15, waterlogged or not)."""
    M = ctx.M
    for name, n in (("wand_mote", 4), ("wand_rune", 8)):
        ctx.write(os.path.join(ctx.A, "particles", name + ".json"), {"textures": [f"{M}:{name}_{k}" for k in range(n)]})
    ctx.write(os.path.join(ctx.A, "blockstates", "impact_light.json"), {"variants": {"": {"model": f"{M}:block/impact_light"}}})
    ctx.write(os.path.join(ctx.A, "models", "block", "impact_light.json"), {"textures": {"particle": "minecraft:item/light_15"}})


def run(ctx):
    item_models(ctx)
    recipes(ctx)
    tags(ctx)
    wand_fx(ctx)
    lang(ctx, placeholder_sounds(ctx))
