"""Data for Feathers & Flight: the parrots (docs/feathers/PARROTS.md). Called by gen_data.py with ctx = gen_data.Ctx.

The feather item models (the parrot feather stacks four tinted masks and an untinted quill: client/parrot/ParrotClient
tints them from the feather's dyed_color), the particle definitions, the parrots' sound events (re-pitched vanilla
sounds, added to sounds.json), the bundle recipe (bundles are experimental in 1.21.1 and the parrots carry them), a
GameTest field and lang/parrots.json. The textures come from examples/src/winterworks_parrot_art.py.
"""
import json
import os

# Re-pitched vanilla sounds (no new audio): event -> [(file, pitch)], subtitle
SOUNDS = {
    "entity.parrot.scream": ([("mob/parrot/hurt1", 1.55), ("mob/parrot/hurt2", 1.6), ("mob/parrot/idle5", 1.7)], "Parrot screams"),
    "entity.parrot.call": ([("mob/parrot/idle1", 1.3), ("mob/parrot/idle2", 1.35), ("mob/parrot/idle3", 1.3)], "Parrot calls out"),
    "entity.parrot.grumble": ([("mob/parrot/idle4", 0.7), ("mob/parrot/idle6", 0.72)], "Parrot grumbles"),
    "entity.parrot.deliver": ([("item/bundle/drop_contents1", 1.2), ("mob/parrot/idle2", 1.5)], "Parrot delivers a bundle"),
    "entity.parrot.shed": ([("mob/chicken/plop", 1.6)], "Parrot sheds a feather"),
}

BREEDS = {"red_blue": "Red", "blue": "Blue", "green": "Green", "yellow_blue": "Cyan", "gray": "Gray", "albino": "Albino",
          "lutino": "Lutino", "hyacinth": "Hyacinth", "scarlet": "Scarlet", "golden": "Golden"}

INSTRUMENTS = {"harp": "Harp", "basedrum": "Bass Drum", "snare": "Snare Drum", "hat": "Hi-Hat", "bass": "Bass", "flute": "Flute",
               "bell": "Bell", "guitar": "Guitar", "chime": "Chime", "xylophone": "Xylophone", "iron_xylophone": "Iron Xylophone",
               "cow_bell": "Cow Bell", "didgeridoo": "Didgeridoo", "bit": "Bit", "banjo": "Banjo", "pling": "Pling",
               "zombie": "Zombie head", "skeleton": "Skeleton skull", "creeper": "Creeper head", "dragon": "Dragon head",
               "wither_skeleton": "Wither skeleton skull", "piglin": "Piglin head", "custom_head": "Player head"}

MESSAGES = {
    "bundle_given": "Your parrot takes the bundle in its feet",
    "trusts": "%1$s now trusts %2$s",
    "trusts_you": "%s trusts you now",
    "stats": "%s parrot: flies %s blocks/s, up to %s blocks away, %s hearts, knows %s of %s notes",
    "knows": "Knows %s: %s",
    "note": "%s %s",
    "nothing_to_carry": "%s knows that note, but has nothing to carry",
    "learned": "%s learned your note: %s",
    "learned_owner": "%s learned %s's note: %s",
    "learned_forgot": "%s learned %s's note (%s) and forgot %s's",
    "cant.offline": "%s shakes its head: %s is not online",
    "cant.elsewhere": "%s shakes its head: %s is in another dimension",
    "cant.too_far": "%s shakes its head: %s is too far away for it",
    "cant.busy": "%s shakes its head: the sky is full of parrots right now",
    "departs": "%s flies off to %s (%s blocks)",
    "waiting": "%s brought you a bundle from %s and waits outside for %s minutes",
    "delivered_you": "%s delivered a bundle from %s",
    "gave_up_you": "%s gave up waiting and flew home",
    "returned_failed": "%s is back: it couldn't reach %s and brought the bundle home",
    "returned": "%s is back from %s",
    "someone": "someone",
}


def run(ctx):
    M = ctx.M
    w = ctx.write
    A, D = ctx.A, ctx.D

    # ---------------------------------------------------------------------------------------- items
    # tint 0 mid, 1 shade, 2 light, 3 rim (parrot.ParrotFeatherColors); layer4, the quill, is not tinted
    w(os.path.join(A, "models", "item", "parrot_feather.json"), {"parent": "minecraft:item/generated", "textures": {
        "layer0": f"{M}:item/parrot_feather", "layer1": f"{M}:item/parrot_feather_shade", "layer2": f"{M}:item/parrot_feather_light",
        "layer3": f"{M}:item/parrot_feather_rim", "layer4": f"{M}:item/parrot_feather_quill"}})
    w(os.path.join(A, "models", "item", "golden_feather.json"),
      {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/golden_feather"}})

    # ---------------------------------------------------------------------------------------- particles
    w(os.path.join(A, "particles", "parrot_alarm.json"), {"textures": [f"{M}:parrot_alarm"]})
    w(os.path.join(A, "particles", "parrot_glint.json"), {"textures": [f"{M}:parrot_glint_{i}" for i in range(4)]})

    # ---------------------------------------------------------------------------------------- sounds
    path = os.path.join(A, "sounds.json")
    sounds = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    subs = {}
    for name, (files, subtitle) in SOUNDS.items():
        sounds[name] = {"sounds": [{"name": "minecraft:" + f, "pitch": p} for f, p in files], "subtitle": f"subtitles.{M}.{name}"}
        subs[f"subtitles.{M}.{name}"] = subtitle
    w(path, sounds)

    # ---------------------------------------------------------------------------------------- recipes
    # the bundle is still an experiment in 1.21.1; parrots carry them, so Winterworks gives it a recipe
    ctx.shaped("bundle", ["S", "L"], {"S": "minecraft:string", "L": "minecraft:leather"}, "minecraft:bundle")

    # ---------------------------------------------------------------------------------------- GameTests
    # an empty 24x12x24 field (test.ParrotTests): note blocks, parrots and short deliveries
    path = os.path.join(D, M, "gametest", "structure", "parrot_field.snbt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('{\n    DataVersion: 3955,\n    size: [24, 12, 24],\n    data: [\n'
                 '        {pos: [0, 0, 0], state: "minecraft:air"}\n    ],\n    entities: [],\n'
                 '    palette: [\n        "minecraft:air"\n    ]\n}\n')

    # ---------------------------------------------------------------------------------------- lang
    lang = {
        f"item.{M}.parrot_feather": "Parrot Feather",
        f"item.{M}.golden_feather": "Golden Feather",
    }
    lang.update({f"parrot.{M}.breed.{k}": v for k, v in BREEDS.items()})
    lang.update({f"parrot.{M}.instrument.{k}": v for k, v in INSTRUMENTS.items()})
    lang.update({f"message.{M}.parrot.{k}": v for k, v in MESSAGES.items()})
    lang.update(subs)
    w(os.path.join(ctx.L, "parrots.json"), lang)
