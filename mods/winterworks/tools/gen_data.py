"""Writes Winterworks' JSON resources (sounds, models, blockstates, recipes, loot, tags, particles, lang).

    python3 mods/winterworks/tools/gen_data.py

Textures and entity models come from lowpix (examples/src/*.py, `python -m lowpix mc export`) and
examples/src/winterworks_art.py; this script only writes the data that points at them.
"""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "src", "main", "resources")
A = os.path.join(RES, "assets", "winterworks")
D = os.path.join(RES, "data")
M = "winterworks"


_TAGS = {}   # tag files written in this run: several area modules may add to the same tag


def write(path, obj):
    if os.sep + "tags" + os.sep in path and isinstance(obj, dict) and "values" in obj:
        merged = _TAGS.setdefault(path, [])
        for v in obj["values"]:
            if v not in merged:
                merged.append(v)
        obj = dict(obj, values=list(merged))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2)
        fh.write("\n")


# ------------------------------------------------------------------------------------------------ sounds
# Re-pitched vanilla sound files (no new audio): name -> [(file, pitch, volume)], subtitle
S = {
    "entity.icebreaker.ambient": ([("mob/polarbear/idle1", 0.55), ("mob/polarbear/idle2", 0.6), ("mob/polarbear/idle3", 0.5),
                                   ("mob/polarbear/idle4", 0.6)], "Icebreaker grunts"),
    "entity.icebreaker.hurt": ([("mob/polarbear/hurt1", 0.6), ("mob/polarbear/hurt2", 0.6), ("mob/polarbear/hurt3", 0.55)],
                               "Icebreaker hurts"),
    "entity.icebreaker.death": ([("mob/polarbear/death1", 0.55), ("mob/polarbear/death2", 0.5)], "Icebreaker dies"),
    "entity.icebreaker.roar": ([("mob/ravager/roar1", 0.75), ("mob/ravager/roar2", 0.75), ("mob/polarbear/warning1", 0.5)],
                               "Icebreaker bellows"),
    "entity.icebreaker.ram": ([("entity/player/attack/knockback1", 0.6), ("mob/zombie/wood1", 0.5), ("mob/zombie/wood2", 0.5)],
                              "Icebreaker rams"),
    "entity.icebreaker.happy": ([("mob/dolphin/play1", 0.7), ("mob/dolphin/play2", 0.7), ("mob/dolphin/eat1", 0.8)],
                                "Icebreaker chirps"),
    "entity.icebreaker.step": ([("mob/polarbear/step1", 0.6), ("mob/polarbear/step2", 0.6), ("mob/polarbear/step3", 0.6)],
                               None),
    "entity.icebreaker.slap": ([("mob/zombie/wood3", 1.4), ("block/powder_snow/step1", 0.6), ("entity/player/attack/knockback2", 1.3)],
                               "Icebreaker slaps"),
    "entity.icebreaker.splash": ([("random/splash", 0.7)], "Icebreaker splashes"),
    "block.ice.crack": ([("random/glass1", 0.6), ("random/glass2", 0.55), ("random/glass3", 0.65)], "Ice cracks"),
    "entity.icebreaker.shear": ([("mob/sheep/shear", 0.7), ("block/amethyst/break1", 0.8)], "Horn sheared"),
    "entity.icebreaker.horn_regrow": ([("block/amethyst/place1", 0.8), ("block/amethyst/place2", 0.7)], "Horn grows"),
    "item.snowball_launcher.fire": ([("random/bow", 1.6), ("tile/piston/out", 1.9)], "Launcher fires"),
    "item.snowball_launcher.charge": ([("item/crossbow/loading_middle1", 0.8), ("item/crossbow/loading_middle2", 0.8),
                                       ("tile/piston/in", 1.2)], "Launcher charges"),
    "item.snowball_launcher.heavy": ([("random/explode1", 1.7), ("random/explode2", 1.7)], "Launcher booms"),
    "item.snowball_launcher.overheat": ([("random/fizz", 0.7)], "Launcher overheats"),
    "item.snowball_launcher.empty": ([("random/click", 1.6)], "Launcher clicks"),
    "item.snowball_launcher.mode": ([("random/click", 0.8), ("tile/piston/in", 1.6)], "Launcher switches ammo"),
    "item.snowball_launcher.load": ([("block/powder_snow/step1", 1.4), ("block/powder_snow/step2", 1.5), ("random/click", 1.9)],
                                    "Launcher loads a snowball"),
    "effect.ramming.charged": ([("mob/ravager/roar3", 1.4)], "Ram charged"),
    "effect.ramming.impact": ([("entity/player/attack/knockback3", 0.7), ("mob/zombie/metal1", 0.6)], "Ram impact"),
    "entity.locomotive.whistle": ([("note/flute", 1.25), ("note/flute", 1.5)], "Locomotive whistles"),
    "entity.locomotive.chuff": ([("tile/piston/in", 0.5), ("random/fizz", 1.6)], None),
    "entity.dragon_locomotive.roar": ([("mob/enderdragon/growl1", 1.4), ("mob/enderdragon/growl2", 1.5)], "Dragon engine roars"),
    "block.lift_rail.clank": ([("block/chain/step1", 0.8), ("block/chain/step2", 0.8), ("block/chain/step3", 0.9)], None),
    "block.booster_rail.boost": ([("fireworks/launch1", 1.2), ("block/beacon/power1", 2.0)], "Booster rail whooshes"),
    "entity.minecart.couple": ([("block/chain/break1", 1.0), ("block/chain/break2", 1.1)], "Carts coupled"),
    "block.snow_globe.shake": ([("block/amethyst/shimmer", 1.3), ("block/powder_snow/step2", 1.6)], "Snow globe shakes"),
    # ---- Cold Zone placeholders (tools/sound_map.json replaces them with real sounds)
    "ambient.ice_caves.loop": ([("ambient/cave/cave1", 0.6)], None),
    "ambient.ice_caves.additions": ([("block/amethyst/shimmer", 0.6), ("random/glass1", 0.4)], None),
    "ambient.ice_caves.mood": ([("ambient/cave/cave13", 0.6)], None),
    "entity.player.shiver": ([("block/powder_snow/step1", 1.8)], "Teeth chatter"),
    "entity.player.overheat": ([("random/fizz", 1.0)], "Fur sizzles"),
    "block.ancient_ice.break": ([("random/glass1", 0.5), ("random/glass2", 0.5)], None),
    "block.ancient_ice.step": ([("step/stone1", 0.8)], None),
    "block.ancient_ice.place": ([("dig/stone1", 0.7)], None),
    "block.ancient_ice.hit": ([("step/stone2", 0.7)], None),
    "block.ancient_ice.fall": ([("step/stone3", 0.7)], None),
    "block.ancient_ice.burst": ([("random/explode1", 1.4), ("random/glass3", 0.6)], "Ancient ice bursts"),
    "block.ancient_ice.crack": ([("random/glass1", 0.4), ("random/glass2", 0.35)], "Ancient ice cracks"),
    "block.icicle.fall": ([("block/pointed_dripstone/land1", 1.3)], "Icicle falls"),
    "block.icicle.shatter": ([("random/glass2", 1.2), ("random/glass3", 1.3)], "Icicle shatters"),
    "event.frozen_tomb.rumble": ([("ambient/cave/cave10", 0.5)], "The cave rumbles"),
    "entity.frost_mauler.ambient": ([("mob/ravager/idle1", 0.5), ("mob/ravager/idle2", 0.5)], "Frost Mauler growls"),
    "entity.frost_mauler.hurt": ([("mob/ravager/hurt1", 0.55), ("mob/ravager/hurt2", 0.55)], "Frost Mauler hurts"),
    "entity.frost_mauler.death": ([("mob/ravager/death1", 0.5)], "Frost Mauler dies"),
    "entity.frost_mauler.roar": ([("mob/ravager/roar1", 0.5), ("mob/ravager/roar2", 0.5)], "Frost Mauler roars"),
    "entity.frost_mauler.claw": ([("entity/player/attack/sweep1", 0.6), ("entity/player/attack/sweep2", 0.6)], "Frost Mauler claws"),
    "entity.frost_mauler.bite": ([("mob/ravager/bite1", 0.7), ("mob/ravager/bite2", 0.7)], "Frost Mauler bites"),
    "entity.frost_mauler.fury": ([("mob/wolf/growl1", 0.5), ("mob/wolf/growl2", 0.5)], "Frost Mauler snarls"),
    "entity.frost_mauler.stunned": ([("mob/ravager/stun1", 0.6), ("mob/ravager/stun2", 0.6)], "Frost Mauler is stunned"),
    "entity.frost_mauler.step": ([("mob/ravager/step1", 0.6), ("mob/ravager/step2", 0.6)], None),
    "entity.frost_mauler.wake": ([("random/glass1", 0.5), ("mob/ravager/roar3", 0.5)], "Frost Mauler awakens"),
    "entity.frost_mauler.breath": ([("mob/polarbear/idle1", 0.4)], None),
    "entity.frost_mauler.explode": ([("random/explode2", 0.7)], "Frost Mauler bursts"),
    "entity.polar_bear.roar": ([("mob/polarbear/warning1", 0.8), ("mob/polarbear/warning2", 0.8)], "Polar bear roars"),
    "entity.polar_bear.leap": ([("mob/polarbear/warning3", 1.1)], "Polar bear leaps"),
    "entity.polar_bear.slam": ([("mob/ravager/step3", 0.8)], "Polar bear slams down"),
    "entity.polar_bear.munch": ([("random/eat1", 0.7), ("random/eat2", 0.7)], "Polar bear eats"),
    "entity.polar_bear.calm": ([("mob/polarbear/idle2", 1.1)], "Polar bear calms down"),
    "entity.polar_bear.shear": ([("mob/sheep/shear", 0.8)], "Polar bear shorn"),
    "entity.zombie_polar_bear.ambient": ([("mob/polarbear/idle3", 0.6), ("mob/zombie/say1", 0.5)], "Zombie polar bear groans"),
    "entity.zombie_polar_bear.hurt": ([("mob/polarbear/hurt1", 0.6)], "Zombie polar bear hurts"),
    "entity.zombie_polar_bear.death": ([("mob/polarbear/death1", 0.6)], "Zombie polar bear dies"),
    "entity.frost_zombie.ambient": ([("mob/zombie/say1", 0.8), ("mob/zombie/say2", 0.8)], "Frost Zombie groans"),
    "entity.frost_zombie.hurt": ([("mob/zombie/hurt1", 0.85)], "Frost Zombie hurts"),
    "entity.frost_zombie.death": ([("mob/zombie/death", 0.85)], "Frost Zombie dies"),
    "entity.frost_zombie.step": ([("block/powder_snow/step1", 0.9)], None),
    "item.armor.equip_fur": ([("item/armor/equip_leather1", 0.8), ("item/armor/equip_leather2", 0.8)], "Fur armour rustles"),
    "item.fang_dagger.slash": ([("entity/player/attack/sweep1", 1.6), ("entity/player/attack/sweep2", 1.7)], "Fang dagger slashes"),
    "item.fang_dagger.pounce": ([("entity/player/attack/sweep3", 1.1)], "Pounce"),
    "item.fang_dagger.crit": ([("random/glass1", 1.4), ("entity/player/attack/crit1", 1.2)], "Fang crit"),
    "item.fang_dagger.tired": ([("random/click", 0.6)], "Daggers tire"),
    "item.fang_dagger.ready": ([("block/amethyst/shimmer", 1.6)], "Daggers ready"),
    "block.frost_mauler_skull.ignite": ([("block/beacon/activate", 0.7)], "Skull eye glows"),
    "block.frost_mauler_skull.revive": ([("random/explode3", 0.7), ("mob/ravager/roar1", 0.5)], "The Frost Mauler returns"),
    # ---- the Elder Guardian boss's harder fight (docs/OCEAN_UPDATE.md section 6): every attack's telegraph has a sound
    "entity.elder_guardian.windup": ([("mob/guardian/elder_idle1", 1.35), ("mob/guardian/elder_idle3", 1.3)], "Elder Guardian tenses"),
    "entity.elder_guardian.charge": ([("item/trident/riptide1", 0.65), ("item/trident/riptide2", 0.65), ("item/trident/riptide3", 0.6)],
                                     "Elder Guardian rushes"),
    "entity.elder_guardian.ram": ([("item/trident/ground_impact1", 0.55), ("item/trident/ground_impact3", 0.55)], "Elder Guardian rams"),
    "entity.elder_guardian.volley_charge": ([("block/amethyst/resonate1", 0.7), ("block/amethyst/resonate3", 0.75)],
                                            "Prismarine shards gather"),
    "entity.elder_guardian.volley": ([("item/trident/throw1", 1.25), ("item/trident/throw2", 1.3)], "Elder Guardian fires shards"),
    "entity.elder_shard.stick": ([("item/trident/pierce1", 1.3), ("item/trident/pierce2", 1.35)], "Shard sticks"),
    "entity.elder_shard.fuse": ([("block/amethyst/shimmer", 1.5)], "Shard hums"),
    "entity.elder_shard.burst": ([("block/amethyst_cluster/break1", 0.75), ("block/amethyst_cluster/break2", 0.8),
                                  ("block/amethyst_cluster/break3", 0.7)], "Shard bursts"),
    "entity.elder_guardian.pulse_charge": ([("mob/warden/sonic_charge1", 0.6), ("mob/warden/sonic_charge2", 0.6)],
                                           "Elder Guardian gathers pressure"),
    "entity.elder_guardian.pulse": ([("mob/warden/sonic_boom1", 0.5), ("mob/warden/sonic_boom2", 0.5)], "Pressure wave"),
    "entity.elder_guardian.mark": ([("mob/guardian/curse", 0.75)], "Elder Guardian marks its prey"),
    "entity.elder_guardian.column": ([("block/bubble_column/upwards_ambient1", 0.9), ("block/bubble_column/upwards_ambient2", 0.9)],
                                     "Air column bubbles"),
    "entity.elder_guardian.link": ([("block/conduit/activate", 0.75), ("block/beacon/power1", 0.6)], "Elder Guardian empowers guardians"),
    "entity.elder_guardian.vortex": ([("block/bubble_column/whirlpool_inside", 0.6), ("block/bubble_column/whirlpool_ambient1", 0.55)],
                                     "Abyss vortex churns"),
}


def sounds():
    """Real sounds from tools/sound_map.json (tools/sounds/build_sounds.py) win; the rest use re-pitched vanilla files."""
    real = {}
    smap = os.path.join(ROOT, "tools", "sound_map.json")
    if os.path.exists(smap):
        real = json.load(open(smap, encoding="utf-8"))
    known = None
    idx = "/tmp/claude-0/sounds_121.json"
    if os.path.exists(idx):
        known = {s.replace("minecraft/sounds/", "").replace(".ogg", "") for s in json.load(open(idx))}
    out = {}
    for name, (files, subtitle) in S.items():
        entries = []
        for f, pitch in files:
            if known is not None and f not in known:
                print("unknown vanilla sound", f, file=sys.stderr)
                continue
            entries.append({"name": "minecraft:" + f, "pitch": pitch})
        if name in real:
            entries = real[name]["sounds"]
            subtitle = real[name].get("subtitle", subtitle) or subtitle
        d = {"sounds": entries}
        if subtitle:
            d["subtitle"] = f"subtitles.{M}.{name}"
        out[name] = d
        S[name] = (files, subtitle)
    for name, e in real.items():   # events that only the sound map knows (registered in Java's WWSounds)
        if name not in out:
            d = {"sounds": e["sounds"]}
            if e.get("subtitle"):
                d["subtitle"] = f"subtitles.{M}.{name}"
                S[name] = ([], e["subtitle"])
            out[name] = d
    write(os.path.join(A, "sounds.json"), out)
    return {f"subtitles.{M}.{n}": sub for n, (_, sub) in S.items() if sub}


# ------------------------------------------------------------------------------------------------ models
def builtin_3d(particle, gui_scale=0.625, gui_rot=(30, 225, 0)):
    """An item drawn by a BuiltinItemRenderer in the item's 0..1 cube, with vanilla block-like display transforms."""
    s = lambda k: [k, k, k]  # noqa: E731
    return {"parent": "minecraft:builtin/entity", "gui_light": "side", "textures": {"particle": particle},
            "display": {
                "gui": {"rotation": list(gui_rot), "translation": [0, 0, 0], "scale": s(gui_scale)},
                "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": s(0.25)},
                "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": s(0.5)},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": s(0.375)},
                "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": s(0.375)},
                "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": s(0.4)},
                "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 0, 0], "scale": s(0.4)},
            }}


def item_models():
    gen = ["cobble_ball", "icebreaker_horn"]
    for n in gen:
        write(os.path.join(A, "models", "item", n + ".json"),
              {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/{n}"}})
    # the locomotives and carts show their own 3D model (client/express/CartItemRenderer), turned like a block
    for n in ("locomotive", "dragon_locomotive", "fox_cart", "zombie_cart"):
        write(os.path.join(A, "models", "item", n + ".json"), builtin_3d(f"{M}:item/{n}", 0.95, (25, 30, 0)))
    write(os.path.join(A, "models", "item", "heavy_shears.json"),
          {"parent": "minecraft:item/handheld", "textures": {"layer0": f"{M}:item/heavy_shears"}})
    write(os.path.join(A, "models", "item", "icebreaker_spawn_egg.json"), {"parent": "minecraft:item/template_spawn_egg"})
    # (the Snowball Launcher's item models: data_weapons.py)
    write(os.path.join(A, "models", "item", "snow_globe.json"), {
        "parent": "minecraft:builtin/entity", "gui_light": "side",
        "textures": {"particle": "minecraft:block/glass"},
        "display": {
            "gui": {"rotation": [25, 45, 0], "translation": [0, -1.5, 0], "scale": [0.85, 0.85, 0.85]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
            "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.8, 0.8, 0.8]},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.4, 0.4, 0.4]},
            "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.4, 0.4, 0.4]},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
            "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
        }})
    write(os.path.join(A, "models", "block", "snow_globe.json"), {"textures": {"particle": "minecraft:block/glass"}})
    write(os.path.join(A, "blockstates", "snow_globe.json"), {"variants": {"": {"model": f"{M}:block/snow_globe"}}})


def rail_item(block_model, gui_scale=0.68):
    """A rail's inventory icon: its 3D track piece (a block model) seen from a little higher than a block (45 degrees,
    so the track's top reads), lifted so the piece (rail tops at 2 px, the girder down to -6 px) sits mid-slot."""
    s = lambda k: [k, k, k]  # noqa: E731
    return {"parent": block_model, "gui_light": "side", "display": {
        "gui": {"rotation": [45, 225, 0], "translation": [0, 2.25, 0], "scale": s(gui_scale)},
        "ground": {"rotation": [0, 0, 0], "translation": [0, 4, 0], "scale": s(0.3)},
        "fixed": {"rotation": [90, 0, 0], "translation": [0, 0, -2.5], "scale": s(0.6)},
        "head": {"rotation": [0, 0, 0], "translation": [0, 14, 0], "scale": s(1)},
        "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 2], "scale": s(0.375)},
        "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 2], "scale": s(0.375)},
        "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 3, 0], "scale": s(0.4)},
        "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 3, 0], "scale": s(0.4)},
    }}


# every rail is 3D track (docs/FIXES_0_4.md "Every rail is 3D track"): the models and textures are written by
# examples/src/winterworks_track_rails.py (and the coaster rail's by winterworks_coaster_track.py). Straight pieces run
# north-south, ascending pieces rise to the north, corners join the south and east edges; the blockstates turn them.
TRACK_STRAIGHT = {"north_south": 0, "east_west": 90}
TRACK_ASCENDING = {"ascending_north": 0, "ascending_east": 90, "ascending_south": 180, "ascending_west": 270}
TRACK_CORNER = {"south_east": 0, "south_west": 90, "north_west": 180, "north_east": 270}


def _ref(name, y=0):
    return {"model": name, "y": y} if y else {"model": name}


def track_blockstate(prefix, curves=False, powered=True, on=("", "_on")):
    """Variants for every shape (and powered state) of a rail drawn by `prefix`_straight/_ascending(/_corner)."""
    v = {}
    states = (("false", on[0]), ("true", on[1])) if powered else ((None, ""),)
    for pw, suffix in states:
        key = (lambda shape: f"powered={pw},shape={shape}") if pw else (lambda shape: f"shape={shape}")
        for shape, y in TRACK_STRAIGHT.items():
            v[key(shape)] = _ref(f"{prefix}_straight{suffix}", y)
        for shape, y in TRACK_ASCENDING.items():
            v[key(shape)] = _ref(f"{prefix}_ascending{suffix}", y)
        if curves:
            for shape, y in TRACK_CORNER.items():
                v[key(shape)] = _ref(f"{prefix}_corner{suffix}", y)
    return {"variants": v}


def rail_models():
    """Blockstates and item models of every rail; all of them 3D track pieces."""
    m = lambda n, y=0: _ref(f"{M}:block/{n}", y)  # noqa: E731
    # coaster: the free-floating 3D roller-coaster track (examples/src/winterworks_coaster_track.py)
    write(os.path.join(A, "blockstates", "coaster_rail.json"), {"variants": {
        "shape=north_south": m("coaster_rail_straight"), "shape=east_west": m("coaster_rail_straight", 90),
        "shape=ascending_north": m("coaster_rail_ascending"), "shape=ascending_east": m("coaster_rail_ascending", 90),
        "shape=ascending_south": m("coaster_rail_ascending", 180),
        "shape=ascending_west": m("coaster_rail_ascending", 270),
        "shape=south_east": m("coaster_rail_corner"), "shape=south_west": m("coaster_rail_corner", 90),
        "shape=north_west": m("coaster_rail_corner", 180), "shape=north_east": m("coaster_rail_corner", 270)}})
    write(os.path.join(A, "models", "item", "coaster_rail.json"), rail_item(f"{M}:block/coaster_rail_straight"))
    # Booster, Lift, Trap, Drop: powered rails (6 shapes x powered); a Drop Rail opens instead of staying powered
    for rail in ("booster_rail", "lift_rail", "trap_rail", "drop_rail"):
        on = ("", "") if rail == "drop_rail" else ("", "_on")
        write(os.path.join(A, "blockstates", rail + ".json"), track_blockstate(f"{M}:block/{rail}", on=on))
        write(os.path.join(A, "models", "item", rail + ".json"), rail_item(f"{M}:block/{rail}_straight"))
    # the open Drop Rail: the hatch with its leaves hanging down
    write(os.path.join(A, "blockstates", "drop_rail_open.json"), {"variants": {
        "along_x=false": m("drop_rail_open"), "along_x=true": m("drop_rail_open", 90)}})
    # vanilla's rails, overridden (assets/minecraft): our own 3D models and textures, every vanilla state covered
    V = os.path.join(RES, "assets", "minecraft")
    write(os.path.join(V, "blockstates", "rail.json"), track_blockstate(f"{M}:block/track_rail", curves=True, powered=False))
    write(os.path.join(V, "models", "item", "rail.json"), rail_item(f"{M}:block/track_rail_straight"))
    for rail in ("powered_rail", "detector_rail", "activator_rail"):
        write(os.path.join(V, "blockstates", rail + ".json"), track_blockstate(f"{M}:block/track_{rail}"))
        write(os.path.join(V, "models", "item", rail + ".json"), rail_item(f"{M}:block/track_{rail}_straight"))
    # ---- 0.4 fixes: rails (the Coaster Loop was removed in round 2: docs/ROUND_2.md section 4)
    # Switch Rail: the art's models are drawn toe-south (y 0); FACING points from the toe to the fork. The points
    # (SHAPE: straight on, or the curve onto the branch) pick the model: _on is set to the branch, lamp lit.
    # Multipart, so the shapes a switch can never take (express/SwitchRailBlock keeps them consistent) draw nothing.
    yrot = {"north": 0, "east": 90, "south": 180, "west": 270}
    opp = {"north": "south", "south": "north", "east": "west", "west": "east"}
    ccw = {"north": "west", "west": "south", "south": "east", "east": "north"}
    cw = {v: k for k, v in ccw.items()}
    parts = []
    for facing, y in yrot.items():
        for branch in ("left", "right"):
            toe, b = opp[facing], (ccw if branch == "left" else cw)[facing]
            n, e = "north" in (toe, b), "east" in (toe, b)
            curve = ("north_" if n else "south_") + ("east" if e else "west")
            straight = "north_south" if facing in ("north", "south") else "east_west"
            for shape, model in ((straight, f"switch_rail_{branch}"), (curve, f"switch_rail_{branch}_on")):
                parts.append({"when": {"facing": facing, "branch": branch, "shape": shape}, "apply": m(model, y)})
    write(os.path.join(A, "blockstates", "switch_rail.json"), {"multipart": parts})
    write(os.path.join(A, "models", "item", "switch_rail.json"), rail_item(f"{M}:block/switch_rail_right"))


def particles():
    write(os.path.join(A, "particles", "globe_snow.json"), {"textures": [f"{M}:globe_snow_{i}" for i in range(4)]})
    write(os.path.join(A, "particles", "stun_star.json"), {"textures": [f"{M}:stun_star_{i}" for i in range(4)]})


# ------------------------------------------------------------------------------------------------ data
def shaped(name, pattern, key, result, count=1, ns=M):
    k = {c: ({"tag": v[1:]} if v.startswith("#") else {"item": v}) for c, v in key.items()}
    write(os.path.join(D, ns, "recipe", name + ".json"), {"type": "minecraft:crafting_shaped", "category": "misc",
                                                         "pattern": pattern, "key": k,
                                                         "result": {"id": result, "count": count}})


def shapeless(name, items, result, count=1):
    ing = [({"tag": v[1:]} if v.startswith("#") else {"item": v}) for v in items]
    write(os.path.join(D, M, "recipe", name + ".json"), {"type": "minecraft:crafting_shapeless", "category": "misc",
                                                        "ingredients": ing, "result": {"id": result, "count": count}})


def recipes():
    shaped("snowball_launcher", ["RHR", "IDI", "IBI"], {"R": "minecraft:redstone", "H": "minecraft:hopper",
           "I": "minecraft:iron_ingot", "D": "minecraft:dispenser", "B": "minecraft:blaze_rod"}, f"{M}:snowball_launcher")
    shapeless("cobble_ball", ["minecraft:cobblestone"], f"{M}:cobble_ball", 2)
    shaped("heavy_shears", [" D ", "BSB", " D "], {"D": "minecraft:diamond", "B": "minecraft:iron_block",
           "S": "minecraft:shears"}, f"{M}:heavy_shears")
    # round 2 (docs/ROUND_2.md section 4): every Winterworks rail recipe yields 4x what it did in 0.4. The coaster rail
    # would make 128, over a stack, so it makes a full stack (64) from half the old materials instead.
    shaped("coaster_rail", ["I I", "GSG", " I "], {"I": "minecraft:iron_ingot", "G": "minecraft:gold_nugget",
           "S": "minecraft:stick"}, f"{M}:coaster_rail", 64)
    shaped("booster_rail", ["GRG", "GSG", "GRG"], {"G": "minecraft:gold_ingot", "R": "minecraft:redstone",
           "S": "minecraft:stick"}, f"{M}:booster_rail", 48)
    shaped("lift_rail", ["ICI", "IRI", "ICI"], {"I": "minecraft:iron_ingot", "C": "minecraft:chain",
           "R": "minecraft:redstone"}, f"{M}:lift_rail", 48)
    # cheaper vanilla rails (data-pack override of the vanilla recipes)
    shaped("rail", ["I I", "ISI", "I I"], {"I": "minecraft:iron_ingot", "S": "minecraft:stick"}, "minecraft:rail", 32, "minecraft")
    shaped("powered_rail", ["G G", "GSG", "GRG"], {"G": "minecraft:gold_ingot", "S": "minecraft:stick",
           "R": "minecraft:redstone"}, "minecraft:powered_rail", 12, "minecraft")
    shaped("trap_rail", ["IPI", "ISI", "IRI"], {"I": "minecraft:iron_ingot", "P": "minecraft:sticky_piston",
           "S": "minecraft:stick", "R": "minecraft:redstone"}, f"{M}:trap_rail", 24)
    shaped("drop_rail", ["ITI", "ISI", "IRI"], {"I": "minecraft:iron_ingot", "T": "minecraft:iron_trapdoor",
           "S": "minecraft:stick", "R": "minecraft:redstone"}, f"{M}:drop_rail", 24)
    # train parts cost about half what they did in 0.4 (a minecart is 5 iron): the locomotive is a minecart with a
    # furnace in its floor (4 iron + a furnace, was 9 iron + 2 furnaces), the wagons are built on 2 iron instead of a
    # whole minecart, and the dragon head drops its gold ingot. Couplings: one chain makes two (express/Couplings).
    shaped("locomotive", ["I I", "IFI"], {"I": "minecraft:iron_ingot", "F": "minecraft:furnace"}, f"{M}:locomotive")
    shapeless("dragon_locomotive", [f"{M}:locomotive", "minecraft:blaze_powder", "minecraft:fire_charge"],
              f"{M}:dragon_locomotive")
    shaped("fox_cart", ["O W", "IBI"], {"O": "minecraft:orange_wool", "W": "minecraft:white_wool",
           "I": "minecraft:iron_ingot", "B": "minecraft:sweet_berries"}, f"{M}:fox_cart")
    shaped("zombie_cart", ["R R", "IRI"], {"R": "minecraft:rotten_flesh", "I": "minecraft:iron_ingot"}, f"{M}:zombie_cart")
    shaped("snow_globe", ["GGG", "GSG", "SSS"], {"G": "minecraft:glass", "S": "minecraft:snowball"}, f"{M}:snow_globe")
    # ---- 0.4 fixes: rails
    shaped("switch_rail", ["I I", "IRI", "ITI"], {"I": "minecraft:iron_ingot", "R": "minecraft:rail",
           "T": "minecraft:redstone_torch"}, f"{M}:switch_rail", 8)


def loot():
    write(os.path.join(D, M, "loot_table", "blocks", "drop_rail_open.json"), {"type": "minecraft:block", "pools": [{
        "rolls": 1, "entries": [{"type": "minecraft:item", "name": f"{M}:drop_rail"}],
        "conditions": [{"condition": "minecraft:survives_explosion"}]}]})
    for b in ("coaster_rail", "booster_rail", "lift_rail", "trap_rail", "drop_rail", "snow_globe", "switch_rail"):
        write(os.path.join(D, M, "loot_table", "blocks", b + ".json"), {"type": "minecraft:block", "pools": [{
            "rolls": 1, "entries": [{"type": "minecraft:item", "name": f"{M}:{b}"}],
            "conditions": [{"condition": "minecraft:survives_explosion"}]}]})
    write(os.path.join(D, M, "loot_table", "entities", "icebreaker.json"), {"type": "minecraft:entity", "pools": [
        {"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:cod", "functions": [
            {"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 1, "max": 3}},
            {"function": "minecraft:furnace_smelt", "conditions": [{"condition": "minecraft:entity_properties",
                                                                   "entity": "this", "predicate": {"flags": {"is_on_fire": True}}}]},
            {"function": "minecraft:enchanted_count_increase", "enchantment": "minecraft:looting",
             "count": {"type": "minecraft:uniform", "min": 0, "max": 1}}]}]},
        {"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:snowball", "functions": [
            {"function": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 0, "max": 4}}]}]}]})


def tags():
    rails = [f"{M}:coaster_rail", f"{M}:booster_rail", f"{M}:lift_rail", f"{M}:trap_rail", f"{M}:drop_rail",
             f"{M}:switch_rail"]
    write(os.path.join(D, "minecraft", "tags", "block", "rails.json"), {"replace": False, "values": rails})
    write(os.path.join(D, "minecraft", "tags", "item", "rails.json"), {"replace": False, "values": rails})
    write(os.path.join(D, "minecraft", "tags", "block", "mineable", "pickaxe.json"),
          {"replace": False, "values": rails + [f"{M}:drop_rail_open"]})


def lang(subtitles):
    L = os.path.join(ROOT, "lang")
    write(os.path.join(L, "sounds.json"), subtitles)
    write(os.path.join(L, "launcher.json"), {
        "item.winterworks.snowball_launcher": "Snowball Launcher",
        "item.winterworks.snowball_launcher.mode.0": "Ammo: packed snowballs (rapid fire, stuns)",
        "item.winterworks.snowball_launcher.mode.1": "Ammo: cobblestone balls (hold to charge, heavy)",
        "item.winterworks.snowball_launcher.tip": "Hold use to fire. Sneak + use switches ammo. Don't let it overheat!",
        "item.winterworks.cobble_ball": "Cobblestone Ball",
        "entity.winterworks.ice_shot": "Packed Snowball",
        "entity.winterworks.cobble_ball": "Cobblestone Ball",
        "effect.winterworks.stunned": "Stunned",
    })
    write(os.path.join(L, "icebreaker.json"), {
        "entity.winterworks.icebreaker": "Icebreaker",
        "item.winterworks.icebreaker_spawn_egg": "Icebreaker Spawn Egg",
        "item.winterworks.icebreaker_horn": "Icebreaker Horn",
        "item.winterworks.heavy_shears": "Heavy Shears",
        "item.winterworks.heavy_shears.tip": "Cuts whole canopies of leaves, gets more wool, and can take an Icebreaker's horn",
        "effect.winterworks.ramming": "Ramming",
        "item.minecraft.potion.effect.ramming": "Potion of Ramming",
        "item.minecraft.splash_potion.effect.ramming": "Splash Potion of Ramming",
        "item.minecraft.lingering_potion.effect.ramming": "Lingering Potion of Ramming",
        "item.minecraft.tipped_arrow.effect.ramming": "Arrow of Ramming",
    })
    write(os.path.join(L, "express.json"), {
        "item.winterworks.locomotive": "Iron Locomotive",
        "item.winterworks.dragon_locomotive": "Dragon-Head Locomotive",
        "item.winterworks.fox_cart": "Fox Cart",
        "item.winterworks.zombie_cart": "Zombie Cart",
        "entity.winterworks.locomotive": "Iron Locomotive",
        "entity.winterworks.dragon_locomotive": "Dragon-Head Locomotive",
        "entity.winterworks.fox_cart": "Fox Cart",
        "entity.winterworks.zombie_cart": "Zombie Cart",
        "entity.winterworks.locomotive.throttle.0": "Reverse",
        "entity.winterworks.locomotive.throttle.1": "Stopped",
        "entity.winterworks.locomotive.throttle.2": "Full steam ahead!",
        "block.winterworks.coaster_rail": "Coaster Rail",
        "block.winterworks.booster_rail": "Booster Rail",
        "block.winterworks.lift_rail": "Chain Lift Rail",
        "block.winterworks.trap_rail": "Trap Rail",
        "block.winterworks.drop_rail": "Drop Rail",
        "block.winterworks.drop_rail_open": "Open Drop Rail",
        "block.winterworks.switch_rail": "Switch Rail",
        "message.winterworks.couple.first": "Now click the cart behind it",
        "message.winterworks.couple.too_far": "Too far apart to couple",
        "message.winterworks.couple.taken": "That coupler is already in use",
        "message.winterworks.couple.loop": "Can't couple a train into a loop",
        "message.winterworks.couple.done": "Coupled! Train length: %s",
    })
    write(os.path.join(L, "globe.json"), {"block.winterworks.snow_globe": "Snow Globe"})


class Ctx:
    """What the per-area data modules (tools/data_*.py) get: paths and writers."""
    ROOT, RES, A, D, M = ROOT, RES, A, D, M
    L = os.path.join(ROOT, "lang")
    write = staticmethod(write)
    shaped = staticmethod(shaped)
    shapeless = staticmethod(shapeless)


def areas():
    """The Cold Zone areas each keep their data in their own module (docs/COLD_UPDATE.md)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import importlib
    for name in ("data_cold", "data_boss", "data_bear", "data_dagger", "data_archaeology", "data_amber", "data_golem", "data_hex", "data_curses", "data_nether",
                 "data_end_world", "data_end_mobs", "data_end_gear", "data_end_boss", "data_end_meteor",
                 "data_ocean_world", "data_ocean_mobs", "data_ocean_gear", "data_whale", "data_ocean_farm",
                 "data_soulbull", "data_harvester", "data_rails", "data_weapons",
                 "data_icons"):     # last: our 2D icons as vanilla's restyled (they replace models written above)
        importlib.import_module(name).run(Ctx)


if __name__ == "__main__":
    subs = sounds()
    item_models()
    rail_models()
    particles()
    recipes()
    loot()
    tags()
    lang(subs)
    areas()
    print("resources written")
