#!/usr/bin/env python3
"""Winterworks' 16 x 16 item icons, drawn to Mojang's item conventions (mods/winterworks/docs/ICON_STYLE.md).

    python examples/src/winterworks_icons16.py                  # write the icons (and .mcmeta) into the mod
    python examples/src/winterworks_icons16.py --preview DIR    # also an 8x sheet of them in DIR
    python examples/src/winterworks_icons16.py --compare DIR    # each beside its vanilla counterparts, 8x and 1x
    python examples/src/winterworks_icons16.py --only a,b ...   # just these

Every icon is drawn by hand, pixel by pixel: sixteen rows of sixteen characters in a material's tone numbers
(examples/src/icon16_kit.py). `--compare` reads vanilla's textures from the Gradle cache for the side-by-side study
sheet only (write it to the scratchpad; no Mojang pixel is copied, traced or committed).

Weapons, the Monolith Bulwark, the launcher, the glider and the elixirs show their 3D models in slots
(client.weapons.WeaponIcons#gui); their textures here are the particles and the fallback. The Amberwood wood set, the
cursed and hexed books and the Wither Bone are vanilla's oak, enchanted book and bone recoloured as the game builds its
atlas (winterworks_vanilla_icons.py; the books' emblems are drawn here), and block items show their block models.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from icon16_kit import N, draw, hexrgb, pal, problems  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"
ITEMS = ASSETS / "textures/item"

# name -> (function(frame) -> Image, frame count, frametime)
ICONS: dict[str, tuple] = {}
# name -> the vanilla items it was studied beside (ICON_STYLE.md; the --compare sheet and the in-game pairs)
STUDIED: dict[str, tuple[str, ...]] = {}
# rules an icon is excused from, with the vanilla precedent (the flasks: clear glass, as vanilla's bottles)
EXCUSED: dict[str, tuple[str, ...]] = {}


def icon(name, *studied, frames=1, frametime=0, excused=()):
    def deco(fn):
        ICONS[name] = (fn, frames, frametime)
        STUDIED[name] = studied
        if excused:
            EXCUSED[name] = excused
        return fn
    return deco


def frames(name: str) -> list[Image.Image]:
    fn, n, _ = ICONS[name]
    return [fn(i) for i in range(n)]


# ================================================================================================ palettes
# Each ramp runs dark -> light: its first tone edges the shaded side, its second the lit side, its last is the glint.
FUR = pal("0123456", ["#6b6470", "#8e8682", "#b3a990", "#d2c8aa", "#e6dfc6", "#f4efdc", "#fdfbf0"])


# ================================================================================================ the icons
@icon("polar_bear_fur", "rabbit_hide", "leather")
def polar_bear_fur(f):
    return draw([
        "................",
        "...111....100...",
        "...1554444430...",
        ".n..14m44m30..n.",
        ".15.145nn430.20.",
        ".15544444444330.",
        "..125444444320..",
        "...1544354430...",
        "...1454435430...",
        "..154435444330..",
        "...1543544430...",
        "...1454435330...",
        "..154435443320..",
        ".1554.4433.4330.",
        ".n10....10...n0.",
        "................",
    ], {**FUR, "n": "#4a4250", "m": "#5a5160"})


WOOD = pal("wWY", ["#6a4026", "#9a6434", "#c88c48"])


@icon("fur_coat", "leather_chestplate")
def fur_coat(f):
    return draw([
        "................",
        "................",
        ".12343....34310.",
        ".145665..566320.",
        ".144565kk565330.",
        ".144455KK543320.",
        ".154434YW433220.",
        ".35154424332042.",
        "...1544YW3320...",
        "...1453423320...",
        "...1544YW3320...",
        "...1434243220...",
        "...3566555421...",
        "....11111000....",
        "................",
        "................",
    ], {**FUR, **WOOD, "k": "#5e4434", "K": "#7a5a44"})


BOWL = pal("abcdef", ["#563820", "#74502c", "#8e6636", "#a87c44", "#c09456", "#d8b070"])


@icon("stew_of_eclipse", "mushroom_stew", "beetroot_soup")
def stew_of_eclipse(f):
    return draw([
        "................",
        "................",
        "................",
        "................",
        "................",
        ".....bdddcb.....",
        "...bcrsHGsrca...",
        "..bcrsGDDGrqca..",
        "..bdqrsGGrqpca..",
        "..cfeeeeeedcba..",
        "...beddddccba...",
        "....bdcccbaa....",
        "......aaaa......",
        "................",
        "................",
        "................",
    ], {**BOWL, **pal("pqrst", ["#3a2258", "#552f84", "#7046aa", "#9062cc", "#b488e6"]),
        "D": "#24163a", "G": "#e2a82c", "H": "#fff0a0"})


AMBER = pal("0123456", ["#7a3c0c", "#a85a10", "#d0801a", "#e8a42c", "#f6c650", "#ffe48a", "#fffad0"])


@icon("amber_shard", "amethyst_shard")
def amber_shard(f):
    return draw([
        "................",
        "................",
        ".......11.......",
        "......1565110...",
        ".....155655550..",
        "....1556554520..",
        "..115545445230..",
        "..144454552230..",
        "..143434452340..",
        "..143k33423340..",
        "..13kk3342450...",
        "..0233332450....",
        "....0122340.....",
        "......0000......",
        "................",
        "................",
    ], {**AMBER, "k": "#5e2c0e"})


HORN = pal("0123456", ["#56607a", "#76819a", "#98a3b6", "#b8c2cc", "#d4dcde", "#eaeee6", "#fbfbf2"])


@icon("icebreaker_horn", "goat_horn")
def icebreaker_horn(f):
    return draw([
        "................",
        "..a.333332......",
        ".bc356356341....",
        ".bc3553553531...",
        ".bc34424424531..",
        ".ba34211113541..",
        ".aa210....3541..",
        "..........3331..",
        "......2...3541..",
        ".....31...3540..",
        ".....341.33430..",
        ".....24434320...",
        ".......1110.....",
        "................",
        "................",
        "................",
    ], {**HORN, **pal("abc", ["#5c5672", "#7e7896", "#a49cb8"])})


# the End Bloom's bulb, as its open flower holds it (winterworks_blocks16.py: violet petals round a gold core): a
# half-open pale lilac bud whose petals curl outward at the tips round a glowing pollen core, a curled tendril and a
# short twisted grey stalk
BULB = pal("0123456", ["#3e2858", "#56357a", "#704896", "#8e62b4", "#ae84d0", "#ccaae6", "#ecdcfa"])
POLLEN_CORE = pal("bcde", ["#9a5212", "#d88a1c", "#f6c040", "#fff4b0"])
STALK = pal("stu", ["#3a3540", "#56505c", "#77707c"])


@icon("end_bulb", "chorus_fruit", "block/torchflower")
def end_bulb(f):
    return draw([
        "................",
        ".....d..........",
        "..4.......c...3.",
        ".264..cdc...341.",
        "...53ceddb.41...",
        "...53cddcb.41...",
        "...542b651331...",
        "...5421651430...",
        "...4432652430...",
        "....43254230....",
        "....13254220....",
        "...u.124310.....",
        "...tts1210......",
        ".......us.......",
        "........t.......",
        ".......s........",
    ], {**BULB, **POLLEN_CORE, **STALK})


# ================================================================================================ the books' emblems
# The cursed and hexed books are vanilla's enchanted book recoloured as the game builds its atlas (each kind its own
# cover and ribbon: winterworks_vanilla_icons.py), so the shape is exactly vanilla's. Each wears one small emblem of ours
# on the clear right-hand side of its cover, a layer of its own whose glow breathes over 8 frames.
PULSE = (0, 1, 2, 3, 3, 2, 1, 0)
# name -> (function(frame) -> Image, frame count, frametime); written to textures/item/icon_marks by
# winterworks_vanilla_icons.py, which layers them over the recoloured book
EMBLEMS: dict[str, tuple] = {}


def emblem(name, glow, pixels):
    """`pixels`: {(x, y): 0-2} (the emblem's dim edge to its bright heart); `glow`: 6 tones, dark -> light."""
    def fn(frame):
        p = PULSE[frame]
        tones = [glow[1 + min(p, 2)], glow[2 + min(p, 2)], glow[3 + min(p, 2) // 2], glow[5]]
        im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        for (x, y), t in pixels.items():
            im.putpixel((x, y), hexrgb(tones[min(2, t) + (1 if p >= 2 else 0)]) + (255,))
        return im
    EMBLEMS[name] = (fn, len(PULSE), 3)


# a soul flame (cursed: a curse), a gold drop (cursed: a sin), the hex ring round its eye (Lesser Hex), a flame
# (Sin Hex) and a shut eye (a hidden hex)
emblem("cursed_book", ["#1a6a70", "#2a9aa0", "#3cc8c8", "#7ae8e0", "#b8f8f2", "#eafffc"],
       {(11, 4): 0, (10, 5): 0, (11, 5): 2, (12, 5): 0, (11, 6): 0})
emblem("cursed_book_sin", ["#8a5a14", "#c8902a", "#f2cc54", "#ffe680", "#fff4c0", "#fffbe8"],
       {(11, 4): 0, (10, 5): 1, (11, 5): 2, (10, 6): 1, (11, 6): 1})
emblem("hexed_book_lesser", ["#14607a", "#1c8aa8", "#30b4d0", "#64d8ee", "#a8f0fa", "#eaffff"],
       {(10, 4): 0, (11, 4): 0, (9, 5): 0, (10, 5): 2, (11, 5): 2, (12, 5): 0, (10, 6): 0, (11, 6): 0})
emblem("hexed_book_sin", ["#8a3a08", "#c05a0c", "#e8861a", "#ffb43c", "#ffd884", "#fff4d0"],
       {(11, 3): 1, (10, 4): 0, (11, 4): 2, (10, 5): 1, (11, 5): 2, (12, 5): 0, (10, 6): 0, (11, 6): 1})
emblem("hexed_book_hidden", ["#3a6080", "#5084a8", "#70a8cc", "#98cce8", "#c4e8f8", "#f0faff"],
       {(9, 5): 0, (10, 5): 1, (11, 5): 2, (12, 5): 1, (10, 6): 0, (12, 6): 0})


LINING = {"k": "#5e4434", "K": "#7a5a44"}
BONE_TOGGLE = {"T": "#ece4cc", "t": "#a89c80"}


@icon("fur_hood", "leather_helmet")
def fur_hood(f):
    return draw([
        "................",
        "................",
        "................",
        ".....222221.....",
        "....25665441....",
        "...2566554331...",
        "...1555444330...",
        "..1554kkkk4330..",
        "..154kKKKKk430..",
        "..154kKKKKk430..",
        "..1543....2430..",
        "..1543....2430..",
        "..3565....5642..",
        "..1100....1000..",
        "................",
        "................",
    ], {**FUR, **LINING, **BONE_TOGGLE})


BELT = pal("abc", ["#5a3a24", "#7a5034", "#9a6a44"])
GILT = {"g": "#b8862a", "G": "#f2d060"}


@icon("fur_leggings", "leather_leggings")
def fur_leggings(f):
    return draw([
        "................",
        "................",
        "...bcccccccba...",
        "...abbbGgbbba...",
        "...1556554430...",
        "...1545434330...",
        "...1542..2430...",
        "...1452..2330...",
        "...1542..2430...",
        "...1452..2330...",
        "...1542..2430...",
        "...1352..2320...",
        "...3565..5642...",
        "...1100..1000...",
        "................",
        "................",
    ], {**FUR, **BELT, **GILT})


LEATHER = pal("lmnop", ["#4e3020", "#6e4630", "#8c5c3c", "#a8744a", "#c08c5c"])


@icon("fur_boots", "leather_boots")
def fur_boots(f):
    return draw([
        "................",
        "................",
        "................",
        "................",
        ".23442...23441..",
        ".35654...35643..",
        "..monl....monl..",
        "..mpnl....mpnl..",
        "..monl....monl..",
        "..mpnl....mpnl..",
        "moponl..moponl..",
        "mnnnnl..mnnnnl..",
        "llllll..llllll..",
        "................",
        "................",
        "................",
    ], {**FUR, **LEATHER})


ICE = pal("0123456", ["#3c5a8a", "#5a82b4", "#7aa4d2", "#9cc4e6", "#c0def2", "#e2f2fa", "#ffffff"])
SNOW = pal("abcde", ["#8a9ab0", "#b4c2d2", "#d6e0ea", "#eef4f8", "#ffffff"])


@icon("frost_crystal", "prismarine_crystals", "amethyst_shard")
def frost_crystal(f):
    return draw([
        "................",
        ".......20.......",
        "......2630......",
        "......2530..20..",
        ".....26530.2530.",
        "..20.25530.2630.",
        ".2530264302530..",
        ".2630155301430..",
        ".2530165301430..",
        ".1430155301330..",
        ".bcdeedddddcba..",
        ".abccdccccbbaa..",
        "...aaaaaaaaa....",
        "................",
        "................",
        "................",
    ], {**ICE, **SNOW})


@icon("icicle", "pointed_dripstone")
def icicle(f):
    return draw([
        "................",
        "................",
        "....bdeeedca....",
        "...bdeeeddccba..",
        "...a1564432a....",
        "....1564320.....",
        "....1653.20.....",
        ".....15320......",
        ".....1630.......",
        "......5320......",
        "......1630......",
        "......150.......",
        "......140.......",
        ".......0........",
        "................",
        "................",
    ], {**ICE, **SNOW})


IVORY = pal("0123456", ["#6e6248", "#948666", "#b4a684", "#cec2a0", "#e2d8ba", "#f2ecd6", "#fffbee"])


@icon("mauler_fang", "bone", "ghast_tear")
def mauler_fang(f):
    return draw([
        "................",
        "..Rqqr..........",
        ".RqRqrr.........",
        ".156540.........",
        ".154430.........",
        "..15430.........",
        "..16330.........",
        "..15430.........",
        "..154430........",
        "...153420.......",
        "....154320......",
        ".....15431110...",
        "......02445560..",
        "........00000...",
        "................",
        "................",
    ], {**IVORY, "R": "#8a6450", "q": "#a88068", "r": "#6a4a3a"})


STONE = pal("012345", ["#4a4a54", "#64646f", "#7e7e88", "#9898a0", "#b2b2b8", "#cacace"])


@icon("cobble_ball", "snowball", "fire_charge")
def cobble_ball(f):
    return draw([
        "................",
        "................",
        ".....222211.....",
        "....25541541....",
        "...2554315430...",
        "..254432143320..",
        "..211m554311m0..",
        "..254154431540..",
        "..244144331430..",
        "..243133321430..",
        "..0321m1111320..",
        "...1444332120...",
        "...023322110....",
        ".....000000.....",
        "................",
        "................",
    ], {**STONE, "m": "#4e7a34"})


STEEL = pal("0123456", ["#4e525e", "#6c707c", "#8a8e98", "#a8acb4", "#c4c8ce", "#dfe2e6", "#f8f9fa"])
GRIP = pal("wYZ", ["#5a3820", "#8a5a34", "#b07a48"])


@icon("heavy_shears", "shears")
def heavy_shears(f):
    return draw([
        "................",
        ".............10.",
        "............160.",
        "..........1550..",
        ".........15410..",
        ".......1154130..",
        "......1554130...",
        ".....1544120....",
        ".....02Gg120....",
        "...ZZY0220......",
        ".ZZYYwZw........",
        "ZYYw.ZYw........",
        "ww..ZYw.........",
        "...ZYw..........",
        "...ww...........",
        "................",
    ], {**STEEL, **GRIP, "g": "#9a6c1c", "G": "#f0c850"})


@icon("amberwood_bloom", "block/torchflower", "block/dandelion")
def amberwood_bloom(f):
    return draw([
        "................",
        "......bcca......",
        "......beda......",
        "...bcbaccabca...",
        "..beda.ba.beca..",
        "..acca.hh.bdca..",
        "...acahiihbca...",
        "....bcbhhbca....",
        "....bda..bda....",
        "....aaaWwaaa....",
        ".......Ww.LL....",
        ".......WwLlL....",
        "......Ww.ll.....",
        "......Ww........",
        "......w.........",
        "................",
    ], {**pal("abcde", ["#a8520c", "#e8901c", "#fcb83a", "#ffd66a", "#fff2b0"]),
        **pal("hi", ["#6e3410", "#b45a16"]), **pal("wW", ["#5a3820", "#8a5a34"]), **pal("lL", ["#5e6e22", "#93a83a"])})


OBSIDIAN = pal("oO0123456", ["#3c2c58", "#5c4a82", "#1c1430", "#2a1e44", "#3a2a5c", "#52407e", "#7a62ae", "#b098e0",
                              "#e8dcff"])


@icon("obsidian_shard", "echo_shard", "amethyst_shard")
def obsidian_shard(f):
    return draw([
        "................",
        "...........Oo...",
        "..........O65o..",
        "........OO6542o.",
        "......OO65431o..",
        "......O654321o..",
        ".....O654321o...",
        "....O543421o....",
        "...O5432421o....",
        "..O6432321o.....",
        ".O5432211o......",
        ".O432311o.......",
        ".O32211o........",
        ".oooooo.........",
        "................",
        "................",
    ], OBSIDIAN)


VOID = pal("abcdef", ["#3e2a5a", "#5a4282", "#6a4c98", "#8a66bc", "#b08ae0", "#e8d4ff"])
GOLD = pal("ghij", ["#8a5a14", "#c8902a", "#f2cc54", "#fff0a8"])


@icon("void_rod", "breeze_rod", "blaze_rod")
def void_rod(f):
    return draw([
        "................",
        "............hg..",
        "...........hjig.",
        ".........bdhig..",
        "........beca....",
        ".......bdca.....",
        "......bfca......",
        ".....beca.......",
        "....bdca........",
        "...beca.........",
        "..beca..........",
        "..higa..........",
        ".hjig...........",
        "..gg............",
        "................",
        "................",
    ], {**VOID, **GOLD})


WING = pal("v0123456", ["#6e5ca4", "#4e3e7c", "#7a68b0", "#9888cc", "#b4a6e0", "#ccc0ee", "#e4dcf8", "#f8f4ff"])


@icon("enderfly_wing", "phantom_membrane", "feather")
def enderfly_wing(f):
    return draw([
        "................",
        "............v0..",
        ".........vv56p0.",
        "........v5652p0.",
        ".......v5542430.",
        "......v5452430..",
        ".....v52424430..",
        "....v55422430...",
        "...v545244330...",
        "...v42524330....",
        "..v45523330.....",
        "..v442330.......",
        "..v42310........",
        "..v210..........",
        "...0............",
        "................",
    ], {**WING, "p": "#e08ad0"})


GLASS_EYE = pal("abcdk", ["#6a2aa8", "#a050e0", "#d88cff", "#f8e0ff", "#160e24"])


@icon("monolith_eye", "ender_eye", "ender_pearl")
def monolith_eye(f):
    return draw([
        "................",
        "................",
        ".....OOOOoo.....",
        "...OO564332oo...",
        "...O54aaaa32o...",
        "..O54abkkba32o..",
        "..O4acdkkbba2o..",
        "..O4acckkbba2o..",
        "..O3abckkbaa2o..",
        "..O3abbkkaaa1o..",
        "..o32abkkaa21o..",
        "...o23aaaa21o...",
        "...oo122221oo...",
        ".....oooooo.....",
        "................",
        "................",
    ], {**OBSIDIAN, **GLASS_EYE})


GEM = pal("abcde", ["#4a2280", "#6a34b0", "#9a5ae0", "#c690f8", "#f2deff"])


@icon("monolith_crest", "heart_of_the_sea", "diamond")
def monolith_crest(f):
    return draw([
        "................",
        "................",
        ".......hg.......",
        "......hjig......",
        ".....hidchg.....",
        "....hiddcbhg....",
        "...hidecccbhg...",
        "..hidcccbbbahg..",
        "..ghccbbbaaahg..",
        "...ghcbbaaahg...",
        "....ghbaaahg....",
        ".....ghaahg.....",
        "......ghhg......",
        ".......gg.......",
        "................",
        "................",
    ], {**GOLD, **GEM})


RUNE = {"r": "#c080ff", "R": "#f4e0ff"}
PLATE = pal("oO123456", ["#3c2c58", "#5a4682", "#4a3a6e", "#5c4886", "#6e58a0", "#8670ba", "#a08ad2", "#c4b2ea"])


@icon("monolith_plate", "netherite_scrap", "iron_ingot")
def monolith_plate(f):
    return draw([
        "................",
        "................",
        "................",
        ".......hhg......",
        ".....hh5654g....",
        "...hh544r4433g..",
        ".h54444rRr3331..",
        ".O464444r43111..",
        ".O343644321211..",
        ".O33433621211o..",
        ".o2332351211o...",
        "...o222411o.....",
        ".....oooo.......",
        "................",
        "................",
        "................",
    ], {**PLATE, **GOLD, **RUNE})


POLLEN = pal("012345", ["#8a6a1a", "#b08a22", "#d0aa30", "#e8c84a", "#f6e07a", "#fff4b8"])


@icon("end_pollen", "glowstone_dust", "sugar")
def end_pollen(f):
    return draw([
        "................",
        "................",
        "................",
        "................",
        "......2310......",
        ".....254320.....",
        "....25435420....",
        "...2543l45320...",
        "..245435l43320..",
        "..253454354320..",
        "..143443l34210..",
        "..134334323210..",
        "..001122211000..",
        "................",
        "................",
        "................",
    ], {**POLLEN, "l": "#c8a8f0"})


DARK_STEEL = pal("012345", ["#3e404c", "#545664", "#6a6c7a", "#848694", "#a0a2ae", "#c4c6d0"])


@icon("withered_spearhead", "flint", "trident")
def withered_spearhead(f):
    return draw([
        "................",
        ".............y0.",
        "............y50.",
        "...........y530.",
        "..........y5430.",
        ".........y54320.",
        "........y54320..",
        ".......y5432x0..",
        ".......y443210..",
        ".......14320....",
        "......hig10.....",
        ".....hiig0......",
        "....1430........",
        "...1430.........",
        "..1320..........",
        "................",
    ], {**DARK_STEEL, **GOLD, "x": "#2a9a96", "y": "#7ee8de"})


@icon("gilded_binding", "lead", "string")
def gilded_binding(f):
    return draw([
        "................",
        ".....hhhhhg.....",
        "....hiihiihg....",
        "...hih....hhg...",
        "...hi......hg...",
        "..hih......hhg..",
        "..hjh......ihg..",
        "..hih......hhg..",
        "...gi......hg...",
        "...ghh....ihg...",
        "....ghRrhihg....",
        "....ghhgggg.....",
        "...hih..........",
        "...gg...........",
        "................",
        "................",
    ], {**GOLD, "r": "#a01e2e", "R": "#f06070"})


WOOD_DARK = pal("wxy", ["#3e2a20", "#5a3e2c", "#7a5438"])


@icon("withered_javelin_icon", "trident", "iron_sword")
def withered_javelin_icon(f):
    return draw([
        "................",
        ".............Y0.",
        "............Y50.",
        "...........Y530.",
        "..........Y5430.",
        ".........Y4320..",
        "........hig0....",
        ".......yxw......",
        "......yxw.......",
        ".....yxw........",
        "....yxw.........",
        "...yxw..........",
        "..yxw...........",
        ".yxw............",
        ".ww.............",
        "................",
    ], {**DARK_STEEL, **GOLD, **WOOD_DARK, "Y": "#7ee8de"})


@icon("monolith_wand_icon", "blaze_rod", "breeze_rod")
def monolith_wand_icon(f):
    return draw([
        "................",
        "...........bba..",
        "..........bedca.",
        "..........bdcca.",
        ".........hbcbba.",
        ".........ihaaa..",
        "........hig.....",
        ".......sTt......",
        "......sTt.......",
        ".....sTt........",
        "....hig.........",
        "...sTt..........",
        "..sTt...........",
        ".hig............",
        ".gg.............",
        "................",
    ], {**GOLD, **GEM, "s": "#7a62b0", "T": "#4e3a7c", "t": "#3a2a5e"})


def shield(rows):
    """The Monolith Bulwark faces the viewer with the Monolith's eye on an obsidian face (a ring of violet glass round a
    dark pupil, lit from the top left)."""
    return draw(rows, {**PLATE, **GLASS_EYE, **GOLD})


@icon("monolith_bulwark_icon", "iron_chestplate", "heart_of_the_sea")
def monolith_bulwark_icon(f):
    return shield([
        "...OOOOOOOOOO...",
        "..OjiiiiiiiihO..",
        "..oi54443332go..",
        "..oi44333322go..",
        "..oi33bccb22go..",
        "..oi3bckkca2go..",
        "..oi3ckkkka2go..",
        "..oi3ckkkka1go..",
        "..oi3bckkaa1go..",
        "..oi32baaa21go..",
        "..oi43222211go..",
        "..oi22221111go..",
        "...oh221111go...",
        "....ohhggggo....",
        ".....oooooo.....",
        "................",
    ])


GLASS = pal("GgW", ["#4a6a7c", "#88b0c4", "#ffffff"])
CORK = pal("kK", ["#6a4a2c", "#a8784a"])


def flask(liquid):
    """A round-bottomed flask with a cork, our own shape: clear glass (only its outline and glints are drawn, like
    vanilla's bottles) over `liquid` (four tones, dark -> light), or empty."""
    rows = [
        "................",
        "......kKKk......",
        "......kKkk......",
        ".....ggGGGG.....",
        "......g..G......",
        "......g..G......",
        ".....gW...G.....",
        "...ggW.....GG...",
        "..gW.........G..",
        "..gNNNNMMMMLLG..",
        "..gWMMNMMLLLLG..",
        "..gMMMMLLNLLLG..",
        "...GMNLLLLLLG...",
        "....GGLLLLGG....",
        "......GGGG......",
        "................",
    ]
    if liquid is None:
        rows = [r.replace("L", ".").replace("M", ".").replace("N", ".") for r in rows]
        return draw(rows, {**GLASS, **CORK})
    return draw(rows, {**GLASS, **CORK, **pal("LMN", liquid)})


@icon("elixir_bottle", "glass_bottle", "potion", excused=("outline", "lit_edge"))
def elixir_bottle(f):
    return flask(None)


@icon("soul_elixir", "potion", "honey_bottle", excused=("outline", "lit_edge"))
def soul_elixir(f):
    return flask(["#1e8a96", "#3cc8d2", "#9cf4f4"])


@icon("elixir_of_greed", "potion", "honey_bottle", excused=("outline", "lit_edge"))
def elixir_of_greed(f):
    return flask(["#c08a14", "#f0b838", "#ffe890"])


@icon("cursed_elixir", "potion", "honey_bottle", excused=("outline", "lit_edge"))
def cursed_elixir(f):
    return flask(["#6a2050", "#9a3a72", "#d070a8"])


@icon("snowball_launcher", "crossbow_standby", "spyglass")
def snowball_launcher(f):
    return draw([
        "................",
        "................",
        "......bccb......",
        ".....cdeedb.....",
        ".....cdddcb.....",
        ".....abccba.....",
        "...11455554110..",
        "..154444444RR30.",
        "..133333333rr20.",
        "..0ZYw00000000..",
        "..ZYw.T.........",
        ".ZYw............",
        ".ZYw............",
        ".www............",
        "................",
        "................",
    ], {**STEEL, **GRIP, **pal("abcde", ["#7a8ca4", "#a8b8cc", "#d0dce8", "#eef4fa", "#ffffff"]),
        "r": "#8a1e24", "R": "#d0444a", "T": "#4e525e"})


@icon("end_glider_icon", "elytra", "phantom_membrane")
def end_glider_icon(f):
    return draw([
        "................",
        ".......Pp.......",
        "...vvvvPpvvvv...",
        "..v6650..v5440..",
        ".v65520..v24430.",
        ".v55240..v42430.",
        ".v5240....v4230.",
        ".v5240....v4230.",
        ".v420......v230.",
        ".v420......v230.",
        "v420........v230",
        "v320........v210",
        "v20..........v10",
        "v20..........v10",
        "v0............v0",
        "................",
    ], {**WING, "p": "#3aa88a", "P": "#9af0c8"})


@icon("fang_dagger", "iron_sword", "bone")
def fang_dagger(f):
    return draw([
        "................",
        "................",
        ".............1..",
        "............160.",
        "...........1540.",
        "..........15430.",
        ".........15430..",
        "...ba...15420...",
        "....cb.1430.....",
        "....bdb30.......",
        ".....zcba.......",
        "....zyw.ba......",
        "...zyw..........",
        "..dcw...........",
        "..ba............",
        "................",
    ], {**IVORY, **pal("abcd", ["#1e6a70", "#2e9aa0", "#5ad0cc", "#a8f4ee"]),
        **pal("wyz", ["#4a2e1e", "#7a5234", "#a87a4c"])})


# ================================================================================================ writing
# Items whose plain item model (`item/generated`, `item/handheld` for HANDHELD) tools/data_icons.py writes; every other
# icon here is a texture whose item model its own area writes (the books' overrides, the armour, the 3D items).
MODELS = ("fur_coat", "amber_shard", "frost_crystal", "monolith_eye", "heavy_shears", "icebreaker_horn", "icicle",
          "cobble_ball", "polar_bear_fur", "mauler_fang", "fur_hood", "fur_leggings", "fur_boots",
          "obsidian_shard", "void_rod", "enderfly_wing", "end_pollen", "end_bulb", "stew_of_eclipse", "amberwood_bloom")
HANDHELD = {"heavy_shears", "void_rod"}


def image(name: str) -> Image.Image:
    fs = frames(name)
    if len(fs) == 1:
        return fs[0]
    strip = Image.new("RGBA", (N, N * len(fs)), (0, 0, 0, 0))
    for i, f in enumerate(fs):
        strip.paste(f, (0, N * i))
    return strip


def mcmeta(name: str):
    _, n, frametime = ICONS[name]
    if n == 1:
        return None
    return {"animation": {"frametime": frametime, "interpolate": False}}


def write_all(names):
    for n in names:
        image(n).save(ITEMS / f"{n}.png")
        meta = mcmeta(n)
        mp = ITEMS / f"{n}.png.mcmeta"
        if meta:
            mp.write_text(json.dumps(meta, indent=2) + "\n")
        elif mp.exists():
            mp.unlink()


SLOT = (139, 139, 139, 255)


def preview(names, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    cols, cell = 8, 136
    rows = (len(names) + cols - 1) // cols
    big = Image.new("RGBA", (cols * cell, rows * (cell + 14)), SLOT)
    d = ImageDraw.Draw(big)
    for i, n in enumerate(names):
        x, y = (i % cols) * cell + 4, (i // cols) * (cell + 14) + 4
        big.alpha_composite(frames(n)[0].resize((128, 128), Image.NEAREST), (x, y))
        d.text((x, y + 129), n[:22], fill=(0, 0, 0))
    big.save(dst / "icons16_8x.png")
    return dst / "icons16_8x.png"


def compare(names, dst: Path):
    """Ours beside the vanilla items each was studied with: 8x, then 1x and 3x on a slot grey (a study sheet for the
    scratchpad; never commit it)."""
    from winterworks_vanilla_icons import Game
    game = Game()
    dst.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in names:
        ims = [(n, frames(n)[0])] + [(v, game.tex(v if "/" in v else f"item/{v}")) for v in STUDIED[n]]
        rows.append(ims)
    w = max(len(r) for r in rows) * 140 + 140
    big = Image.new("RGBA", (w, len(rows) * 148), SLOT)
    d = ImageDraw.Draw(big)
    for j, r in enumerate(rows):
        y = j * 148 + 4
        for i, (label, im) in enumerate(r):
            big.alpha_composite(im.resize((128, 128), Image.NEAREST), (i * 140 + 4, y))
            d.text((i * 140 + 4, y + 129), label[:22], fill=(0, 0, 0))
        x = len(r) * 140 + 4
        for i, (_, im) in enumerate(r):
            big.alpha_composite(im, (x + i * 20, y))
            big.alpha_composite(im.resize((48, 48), Image.NEAREST), (x + i * 52, y + 24))
    big.save(dst / "icons16_compare.png")
    return dst / "icons16_compare.png"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--compare", type=Path)
    ap.add_argument("--only", help="comma-separated icon names")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    names = a.only.split(",") if a.only else list(ICONS)
    for n in names:
        for i, f in enumerate(frames(n)):
            for p in problems(f, skip=EXCUSED.get(n, ())):
                print(f"{n} frame {i}: {p}")
    if not a.no_write:
        write_all(names)
    if a.preview:
        print("preview:", preview(names, a.preview))
    if a.compare:
        print("compare:", compare(names, a.compare))


if __name__ == "__main__":
    main()
