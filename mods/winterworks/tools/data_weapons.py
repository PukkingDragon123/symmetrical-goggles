"""Item models for every Winterworks weapon (docs/ROUND_2.md section 2). Called by gen_data.py with ctx = gen_data.Ctx.

Every weapon is a 3D lowpix model everywhere, in slots too (the user: "Weapons etc. use 3D models"), drawn by its
BuiltinItemRenderer: in the hands (first and third person), on the ground, in item frames, on the head and, turned
three-quarters and sized to fill the slot, in the GUI (client.weapons.WeaponIcons#gui). So each one gets two item models:

* `<name>.json`: `builtin/entity` with the display transforms that hold the 3D model, lit from the side in the GUI like
  a block (`gui_light: side`). Their `gui` transform is the identity: the renderer turns and fits the model itself.
* `<name>_icon.json`: the flat 16 x 16 icon (`item/generated`, or `item/handheld` for the long ones), only the slot's
  fallback while a 3D export is missing; its texture is also the item's particle.

The weapons: the Fang Dagger, the Withered Javelin, the Monolith Wand, the Obsidian Shield, the Snowball Launcher and
the Lionfish Dart. The End Glider is gear, not a weapon (data_end_gear.py). The flat icons are 16 x 16
(examples/src/winterworks_icons16.py); the javelin's Soul Heat shows on its 3D model. Charged in third person it is laid
over the shoulder, point forward (the `winterworks:throwing` override, as vanilla's trident_throwing).
"""
import os


def disp(rot, tr, sc):
    return {"rotation": list(rot), "translation": list(tr), "scale": [sc, sc, sc]}


IDENTITY = disp((0, 0, 0), (0, 0, 0), 1)

# Vanilla item/handheld (+ item/generated): the renderer lays the 3D model along the sprite diagonal (grip at item
# (3, 3, 8) px, the business end up and to the right), so it is held like a sword in either hand.
HANDHELD = {
    "gui": IDENTITY,
    "ground": disp((0, 0, 0), (0, 2, 0), 0.5),
    "fixed": disp((0, 180, 0), (0, 0, 0), 1),
    "head": disp((0, 180, 0), (0, 13, 7), 1),
    "thirdperson_righthand": disp((0, -90, 55), (0, 4.0, 0.5), 0.85),
    "thirdperson_lefthand": disp((0, 90, -55), (0, 4.0, 0.5), 0.85),
    "firstperson_righthand": disp((0, -90, 25), (1.13, 3.2, 1.13), 0.68),
    "firstperson_lefthand": disp((0, 90, -25), (1.13, 3.2, 1.13), 0.68),
}


def handheld(first_person_lift):
    """HANDHELD with the first-person hands a little higher (shorter weapons sit higher in the hand)."""
    d = dict(HANDHELD)
    d["firstperson_righthand"] = disp((0, -90, 25), (1.13, first_person_lift, 1.13), 0.68)
    d["firstperson_lefthand"] = disp((0, 90, -25), (1.13, first_person_lift, 1.13), 0.68)
    return d


# The Withered Javelin (its own model, examples/src/withered_javelin.py): held like the vanilla trident (the renderer
# puts the grip at the item origin, the blade up)
SPEAR = {
    "gui": IDENTITY,
    "thirdperson_righthand": disp((0, 60, 0), (0, 0, 1), 1), "thirdperson_lefthand": disp((0, 60, 0), (0, 0, 1), 1),
    "firstperson_righthand": disp((0, -90, 35), (5, -3, 0), 0.88),
    "firstperson_lefthand": disp((0, 90, -35), (5, -3, 0), 0.88),
    "ground": disp((90, 0, 0), (0, 2, -1.5), 0.4),
    "fixed": disp((-20, 180, -45), (1.5, -1.4, 0), 0.62),
    "head": disp((0, 180, 0), (0, 13, 7), 1),
}
# ... and charged, in third person: the arm is raised (vanilla's THROW_SPEAR pose), the javelin over the shoulder
SPEAR_THROWING = dict(SPEAR, **{
    "thirdperson_righthand": disp((0, 90, 180), (0, 0, 1), 1), "thirdperson_lefthand": disp((0, 90, 180), (0, 0, 1), 1),
})

# The Obsidian Shield: vanilla shield.json and shield_blocking.json (the model is authored on the vanilla shield's layout)
SHIELD = {
    "gui": IDENTITY,
    "thirdperson_righthand": disp((0, 90, 0), (10, 6, -4), 1),
    "thirdperson_lefthand": disp((0, 90, 0), (10, 6, 12), 1),
    "firstperson_righthand": disp((0, 180, 5), (-10, 2, -10), 1.25),
    "firstperson_lefthand": disp((0, 180, 5), (10, 0, -10), 1.25),
    "fixed": disp((0, 180, 0), (-4.5, 4.5, -5), 0.55),
    "ground": disp((0, 0, 0), (2, 4, 2), 0.25),
}
SHIELD_BLOCKING = dict(SHIELD, **{
    "thirdperson_righthand": disp((45, 155, 0), (-3.49, 11, -2), 1),
    "thirdperson_lefthand": disp((45, 155, 0), (11.51, 7, 2.5), 1),
    "firstperson_righthand": disp((0, 180, -5), (-15, 5, -11), 1.25),
    "firstperson_lefthand": disp((0, 180, -5), (5, 5, -11), 1.25),
})

# The Monolith Bulwark: the Obsidian Shield's layout, a tower shield (drawn at about vanilla-shield size in first
# person, so it doesn't fill the view)
BULWARK = dict(SHIELD, **{
    "firstperson_righthand": disp((0, 180, 5), (-12, -1, -10), 0.75),
    "firstperson_lefthand": disp((0, 180, 5), (12, -3, -10), 0.75),
    "fixed": disp((0, 180, 0), (-4.5, 4.5, -5), 0.48),
})
BULWARK_BLOCKING = dict(SHIELD_BLOCKING, **{
    "firstperson_righthand": disp((0, 180, -5), (-16, 2, -11), 0.75),
    "firstperson_lefthand": disp((0, 180, -5), (6, 2, -11), 0.75),
    "fixed": BULWARK["fixed"],
})

# The Snowball Launcher: a heavy gun in both first and third person (0.4 fixes)
LAUNCHER = {
    "gui": IDENTITY,
    "ground": disp((0, 0, 0), (0, 3, 0), 0.5),
    "fixed": disp((0, 90, 0), (0, 0, 0), 0.8),
    "thirdperson_righthand": disp((90, 0, 0), (0, 3, -2), 0.78),
    "thirdperson_lefthand": disp((90, 0, 0), (0, 3, -2), 0.78),
    "firstperson_righthand": disp((0, -6, 0), (-1.0, 6.0, -1.5), 0.66),
    "firstperson_lefthand": disp((0, 6, 0), (1.0, 6.0, -1.5), 0.66),
    "head": disp((0, 180, 0), (0, 8, 0), 1),
}

# name -> (particle / icon texture, the icon's parent, display transforms)
WEAPONS = {
    "fang_dagger": ("item/fang_dagger", "minecraft:item/handheld", handheld(6.0)),
    "withered_javelin": ("item/withered_javelin_icon", "minecraft:item/handheld", SPEAR),
    "monolith_wand": ("item/monolith_wand_icon", "minecraft:item/handheld", handheld(3.2)),
    "obsidian_shield": ("item/obsidian_shield_icon", "minecraft:item/generated", SHIELD),
    "monolith_bulwark": ("item/monolith_bulwark_icon", "minecraft:item/generated", BULWARK),
    "snowball_launcher": ("item/snowball_launcher", "minecraft:item/generated", LAUNCHER),
    "lionfish_dart": ("item/lionfish_dart", "minecraft:item/handheld", handheld(5.6)),
}


def item_models(ctx):
    M = ctx.M
    models = os.path.join(ctx.A, "models", "item")
    for name, (icon, parent, display) in WEAPONS.items():
        model = {"parent": "minecraft:builtin/entity", "gui_light": "side",
                 "textures": {"particle": f"{M}:{icon}"}, "display": display}
        if name in ("obsidian_shield", "monolith_bulwark"):
            model["overrides"] = [{"predicate": {"minecraft:blocking": 1}, "model": f"{M}:item/{name}_blocking"}]
        if name == "withered_javelin":
            model["overrides"] = [{"predicate": {f"{M}:throwing": 1}, "model": f"{M}:item/withered_javelin_throwing"}]
        ctx.write(os.path.join(models, name + ".json"), model)
        ctx.write(os.path.join(models, name + "_icon.json"), {"parent": parent, "textures": {"layer0": f"{M}:{icon}"}})
    ctx.write(os.path.join(models, "withered_javelin_throwing.json"), {
        "parent": "minecraft:builtin/entity", "gui_light": "side",
        "textures": {"particle": f"{M}:item/withered_javelin_icon"}, "display": SPEAR_THROWING})
    ctx.write(os.path.join(models, "obsidian_shield_blocking.json"), {
        "parent": "minecraft:builtin/entity", "gui_light": "side",
        "textures": {"particle": f"{M}:item/obsidian_shield_icon"}, "display": SHIELD_BLOCKING})
    ctx.write(os.path.join(models, "monolith_bulwark_blocking.json"), {
        "parent": "minecraft:builtin/entity", "gui_light": "side",
        "textures": {"particle": f"{M}:item/monolith_bulwark_icon"}, "display": BULWARK_BLOCKING})


def run(ctx):
    item_models(ctx)
