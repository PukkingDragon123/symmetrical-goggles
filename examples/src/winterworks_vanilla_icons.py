#!/usr/bin/env python3
"""Winterworks' 2D item icons as Mojang's own icons, restyled (mods/winterworks/docs/ROUND_2.md, section 1.4).

    python examples/src/winterworks_vanilla_icons.py                 # palettes, marks, atlas sources, item models
    python examples/src/winterworks_vanilla_icons.py --preview DIR   # also simulate the icons against the game's
                                                                     # own textures (Gradle cache) into DIR, to study

Where a Winterworks item has a vanilla counterpart, even a loose one (a boat, a sign, a sapling, a shard, a fish, a
bottle, a lantern ...), its icon
IS the vanilla icon, recoloured when the game builds its block/item atlas, so it sits in the inventory as if Mojang drew
it and no Mojang pixel ships in our jar. Vanilla's own `paletted_permutations` atlas source does the work (the source
armour trims use; assets/minecraft/atlases/blocks.json): for every texture of a *family* it reads a palette key (a strip
of the vanilla colours we recolour) and, per permutation, our palette strip of the same length, and adds the sprite
`<texture>_winterworks_<permutation>` (e.g. minecraft:item/oak_boat_winterworks_amberwood) in which every key colour is
swapped for ours; colours not in the key (a chest's, a chain's, a bucket's) stay vanilla. The key strips hold only
colour values (lists of the game's colours); our strips are ours. A resource pack that redraws a vanilla texture with
other colours makes our sprite fall back to its pixels unrecoloured, as vanilla's trims do.

Our palettes are hue-shifted ramps mapped by luminance (`Ramp`): each vanilla colour goes where its brightness falls
between a few vanilla anchor colours, at the same place between our anchors, so vanilla's shading, outline and light
direction survive exactly, and no outline is ever black (dark outline tones are lifted to a dark shade of their own
colour). Where an item needs a small extra mark (an anglerfish's lure, a guardian spike, a plume), we draw it as a second
layer of the item model (`MARKS`, textures/item/icon_marks/*.png, our own pixels). The cracked dragon eggs are vanilla's
3D egg with our cracks composited over its texture (`winterworks:overlay`, client icons.OverlaySource). An item with no
vanilla base at all would be redrawn in vanilla's manner (`REDRAWN`; none is left).

This script owns textures/palette/icons, textures/item/icon_marks and textures/icon_marks, and in
assets/minecraft/atlases/blocks.json only the entries whose palette keys live in palette/icons (plus the eggs' overlay):
every other area's sources are kept as they are.
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from winterworks_art import ASSETS, draw, parse  # noqa: E402  (no side effects)

RES = ASSETS.parent.parent                      # src/main/resources
ATLAS = RES / "assets/minecraft/atlases/blocks.json"
M = "winterworks"
SUFFIX = "winterworks_"                         # permutation names (and so sprite suffixes) start with this
PALETTES = "palette/icons"                      # textures/palette/icons: our palette keys and palettes
MARKS_DIR = "item/icon_marks"                   # textures/item/icon_marks: the marks we layer on icons (block atlas)
CRACKS_DIR = "icon_marks"                       # textures/icon_marks: overlay-source inputs (in no atlas)


# ====================================================================== the game's colours (palette keys come from these)
# Every colour of each vanilla texture we restyle, dark -> light. Only colour values: no pixel positions.
VANILLA = {
    "item/oak_boat": "39241b 473a24 59482d 6f5a38 836c3d 9f844d bc9862 c5a678",
    "item/oak_chest_boat": "281e0b 39241b 422f0b 373127 473725 473a24 59482d 684e1e 6f5a38 7f5f22 8f691d 836c3d "
                           "a76e1f ab792d 9f844d bc9862 c5a678",
    "item/oak_sign": "382b18 4c3d26 5f4a2b 614a26 695433 745a36 7e6237 917142 967441 9f844d af8f55 b8945f c29d62",
    "item/oak_hanging_sign": "323232 4a4a4a 67502c 5f5f5f 7e6237 6f6f6f 967441 9f844d af8f55 b8945f c29d62",
    "item/oak_door": "695433 7e6237 6b6f7a 967441 9f844d 808b95",
    "block/oak_door_top": "513d24 67502c 7e6237 6f6f6f 6b6f7a 967441 a6824d 808b95 b58d50 b8945f",
    "block/oak_door_bottom": "513d24 67502c 7e6237 6b6f7a 967441 a6824d 808b95 b58d50 b8945f",
    "block/oak_trapdoor": "4a3c20 625029 735d31 8b7141 9c794a b38c51",
    "block/cherry_sapling": "27111e 271620 301d29 3b232d 462c39 543543 e986bb ec95bf efa7cd f7b9dc fccbe7 f5daef",
    "item/amethyst_shard": "54398a 6f4fab 8d6acc b38ef3 cfa0f3 fecbe6 fffdd5",
    "item/pointed_dripstone": "735450 836356 927965 a08d71",
    "item/prismarine_crystals": "49645c 72a498 91c5b7 b4d8ca dfe9dc",
    "item/goat_horn": "292724 372f2f 363232 433e3d 494845 595959 666460 817e76 a3a393",
    "item/shears": "5c2d1f 424242 6f352b 8b4336 a64f3f 707070 a8a8a8 d5d5d5",
    "item/snowball": "7ba6a6 afcaca c2dada d0f1f1 e8f8f8 ffffff",
    "item/fire_charge": "1f1615 372a28 562a00 373529 514931 993500 7a5c43 6c6056 c16d0b 95896d eeac18",
    "item/leather": "3d1c10 542716 893b25 9e492a c65c35 d76b43",
    "item/leather_helmet": "353535 535353 737373 969696 b3b3b3 cfcfcf",
    "item/leather_chestplate": "353535 535353 737373 969696 b3b3b3 cfcfcf",
    "item/leather_leggings": "353535 535353 737373 969696 b3b3b3 cfcfcf",
    "item/leather_boots": "353535 535353 969696 b3b3b3 cfcfcf",
    "item/leather_leggings_overlay": "21150d 342115 72482e 955e3b",
    "item/leather_boots_overlay": "21150d 342115 553521 72482e 955e3b",
    "item/bone": "7b7e6b cbc6a5 e8e5d2 fcfbed fffffd",
    "item/echo_shard": "0d1217 111b21 052a32 034150 0a5060 009295 29dfeb",
    "item/breeze_rod": "2f527f 3e5e87 576c9d 6c76ab 7a82c4 958dd3 b5a5ca bfafc9",
    "item/ender_eye": "1b2b10 102c31 1e4835 316364 4e8386 579143 659b7d 71ac49 88c35a 97d16b b5e45a cbfcdd",
    "item/phantom_membrane": "6f516c 7e627b 826d72 8e7f7a 958c79 9c8a83 a99b87 c3b9a1 dcd9c0",
    "item/beef": "470a06 7b1713 ad1d17 e03e35 e2534a e2625a e27269 ea8873",
    "item/cooked_beef": "2a160d 3f2116 4e2719 522f1f 673728 713f2d 7c4835 8e523c 985c43",
    "item/ink_sac": "181b32 353451 3a3a44 4a404a 565664 636373 796571 91685f bd8c81",
    "item/glowstone_dust": "5a391c 7e4821 8e562e b47140 ebaa4e ffbc5e f9d49c",
    "item/chorus_fruit": "3a143a 5e2e5c 654864 785978 8e678d a381a2 ba9bba e1d7e1 f7f4f7",
    "item/beetroot_soup": "1f1502 302109 3a2706 3f2b0b 6d1615 45320d 84160d 533909 714f0f b82a30",
    "item/turtle_egg": "3a382c 5f563c 30705f 347967 40967f 928c5e 4baf95 59d1b1 b7be85 eae0bb fff3cc fffef9",
    "item/clay_ball": "373944 40445a 5e6c8d 757d90 9499a4 a1a7b1 acaebd afb9d6",
    "item/spider_eye": "2a0010 550222 65062b 7b0d27 9d1e2d c45f6b e0aeb4 e0c9cc",
    "item/cod": "000000 6b442b 986d4e b18953 c6a271 d6c5ad",
    "item/cod_bucket": "000000 353535 6b442b 234fcc 345fda 446fe9 727272 986d4e b18953 969696 c6a271 a8a8a8 "
                       "d6c5ad d8d8d8 ffffff",
    "item/cooked_cod": "000000 6b442b 986d4e b18953 ae8b67 c6a271 cfb88c d6c5ad e2e5c6",
    "item/tropical_fish": "000000 692e09 a44222 bb502c df590a f46f20 f58a48 ebb08f efbda1 fbd8c2",
    "item/armadillo_scute": "5c2d30 713e3e 824848 965954 a06460 b67b76 c68884",
    "item/turtle_scute": "206a43 297d49 388d3a 3fa442 47bf4a",
    "item/iron_chestplate": "191919 2d2d2d 6b6b6b 969696 c6c6c6 d8d8d8 ffffff",
    "item/iron_leggings": "191919 2d2d2d 6b6b6b 969696 c6c6c6 d8d8d8 ffffff",
    "item/iron_boots": "191919 2d2d2d 6b6b6b 969696 c6c6c6 d8d8d8 ffffff",
    "item/nautilus_shell": "413c2d 80411f 6d533f ae4635 8a6a53 ca7548 a6846a d48080 baad96 d4ccc3",
    "block/dead_bush": "513d24 67502c 946428 b17a36",
    "block/short_grass": "6c6c6c 767776 838183 919191 a0a0a0 b8b7b8",
    "block/tall_grass_top": "676967 737573 838183 949194 acaaac",
    "block/tall_grass_bottom": "676967 737573 838183 949194 acaaac",
    "item/soul_lantern": "3e4453 495065 03969a 2ac9cf 74f1f5 cffdff ffffff",
    "item/lantern": "3e4453 814023 495065 8b5230 c36322 f09149 f9c966 fdfd8b ffffd5",
    "item/heart_of_the_sea": "082054 0b3a4d 0d485f 0f5875 1d6d8d 2180a1 1f96b1 1dc2d1",
    "block/allium": "177c04 7b4ea0 4a8f28 529a2e a65ee1 55ab2d b878ed d2a6f6 e8cffe",
    "item/candle": "212034 333065 ac7a38 d1ad64 e4cd82 fde4ab feeec8 fff7e6",
    "item/glass_bottle": "973716 a94725 5d8fc2 d46d49 8badd0 ccafa5 b3cfec d4e5f7",
    "item/honey_bottle": "973716 a94725 ba5f1b d76f18 5d8fc2 d46d49 ff9116 8badd0 ccafa5 b3cfec ffd32d d4e5f7",
}


def cols(s):
    return s.split() if isinstance(s, str) else list(s)


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in range(0, len(h), 2))


def hexa(c):
    return "".join(f"{v:02x}" for v in c)


def lum(h):
    r, g, b = rgb(h)[:3]
    return 0.299 * r + 0.587 * g + 0.114 * b


def minus(texture, keep):
    """The colours of a vanilla texture except those that stay vanilla (`keep`)."""
    k = set(cols(keep))
    return [c for c in cols(VANILLA[texture]) if c not in k]


# ====================================================================== recolouring
class Ramp:
    """Recolour `keys` by luminance: `src` are vanilla anchor colours and `dst` ours (same count, dark -> light); a key
    lands where its brightness falls between two src anchors, at the same place between the matching dst anchors
    (beyond the ends the end segment carries on), so the vanilla shading is kept tone for tone."""

    def __init__(self, keys, src, dst):
        self.keys, self.src, self.dst = cols(keys), cols(src), cols(dst)
        assert len(self.src) == len(self.dst) >= 2, (self.src, self.dst)
        ls = [lum(c) for c in self.src]
        assert all(a < b for a, b in zip(ls, ls[1:])), f"src anchors must brighten: {self.src}"

    def mapping(self):
        ls = [lum(c) for c in self.src]
        out = {}
        for k in self.keys:
            L = lum(k)
            i = 0
            while i < len(ls) - 2 and L > ls[i + 1]:
                i += 1
            t = (L - ls[i]) / (ls[i + 1] - ls[i])
            a, b = rgb(self.dst[i]), rgb(self.dst[i + 1])
            out[k] = hexa(tuple(max(0, min(255, round(x + t * (y - x)))) for x, y in zip(a, b)))
        return out


class Pairs:
    """Explicit vanilla:ours pairs ("ffffff:e0f0ff ..."); ours may carry alpha (rrggbbaa; 00 alpha erases)."""

    def __init__(self, pairs):
        self.pairs = dict(p.split(":") for p in cols(pairs))

    def mapping(self):
        return dict(self.pairs)


def ramp(keys, src_dst):
    """Ramp from "vanilla>ours vanilla>ours ..." anchor pairs."""
    pairs = [p.split(">") for p in src_dst.split()]
    return Ramp(keys, [a for a, _ in pairs], [b for _, b in pairs])


class Family:
    """One `paletted_permutations` source: every texture x every permutation becomes a sprite."""

    def __init__(self, name, textures, perms):
        self.name, self.textures, self.perms = name, list(textures), perms
        self.maps = {}
        for p, groups in perms.items():
            m = {}
            for g in groups:
                for k, v in g.mapping().items():
                    assert k not in m, f"{name}/{p}: {k} mapped twice"
                    m[k] = v
            self.maps[p] = m
        keys = []
        for m in self.maps.values():
            keys += [k for k in m if k not in keys]
        self.key = keys
        known = {c for t in self.textures for c in cols(VANILLA[t])}
        stray = [k for k in keys if k not in known]
        assert not stray, f"{name}: key colours {stray} are in none of {self.textures}"

    def palette(self, perm):
        m = self.maps[perm]
        return [m.get(k, k) for k in self.key]

    def sprite(self, texture, perm):
        return f"minecraft:{texture}_{SUFFIX}{perm}"

    def source(self):
        return {"type": "paletted_permutations",
                "textures": [f"minecraft:{t}" for t in self.textures],
                "palette_key": f"{M}:{PALETTES}/{self.name}_key",
                "permutations": {SUFFIX + p: f"{M}:{PALETTES}/{self.name}_{p}" for p in self.perms}}


# ====================================================================== our ramps (dark -> light, hue-shifted)
OAK_WOOD = ("39241b 67502c 7e6237 967441 9f844d af8f55 b8945f c29d62 c5a678")
AMBER_WOOD = ("3b1d0a 6a3f17 82511f 966025 a66d2a b57a30 c38736 cf943f d9a24c")   # amberwood planks, 1:1
OAK_KEEP = ("281e0b 422f0b 373127 473725 684e1e 7f5f22 8f691d a76e1f ab792d "      # the chest of a chest boat
            "323232 4a4a4a 5f5f5f 6f6f6f 6b6f7a 808b95")                           # chains, hinges and handles
OAK_TEXTURES = ["item/oak_boat", "item/oak_chest_boat", "item/oak_sign", "item/oak_hanging_sign", "item/oak_door",
                "block/oak_door_top", "block/oak_door_bottom", "block/oak_trapdoor"]


def union(textures, keep=""):
    out = []
    for t in textures:
        out += [c for c in minus(t, keep) if c not in out]
    return out


FAMILIES = [
    # ---------------------------------------------------------------- Amber Age: the Amberwood set and amber
    Family("oak", OAK_TEXTURES, {
        "amberwood": [Ramp(union(OAK_TEXTURES, OAK_KEEP), cols(OAK_WOOD), cols(AMBER_WOOD))]}),
    Family("cherry_sapling", ["block/cherry_sapling"], {
        "amberwood_bloom": [
            ramp("27111e 271620 301d29 3b232d 462c39 543543", "27111e>3a392c 543543>7a7b62"),   # trunk: amberwood bark
            ramp("e986bb ec95bf efa7cd f7b9dc fccbe7 f5daef", "e986bb>d58a2a f7b9dc>f6d9a0 f5daef>fff8ec")]}),
    Family("amethyst_shard", ["item/amethyst_shard"], {
        "amber_shard": [ramp(VANILLA["item/amethyst_shard"],
                             "54398a>7a2e0c 8d6acc>cd6614 cfa0f3>f2a634 fffdd5>fff2c0")]}),
    # ---------------------------------------------------------------- the Cold Zone
    Family("pointed_dripstone", ["item/pointed_dripstone"], {
        "icicle": [ramp(VANILLA["item/pointed_dripstone"], "735450>3a74c8 a08d71>dcf6fe")],
        # the Frost Mauler's fang: the dripstone's point in old ivory
        "mauler_fang": [ramp(VANILLA["item/pointed_dripstone"], "735450>857b63 a08d71>eee8d6")]}),
    Family("prismarine_crystals", ["item/prismarine_crystals"], {
        "frost_crystal": [ramp(VANILLA["item/prismarine_crystals"],
                               "49645c>22468f 72a498>3d86d0 b4d8ca>9fdcf6 dfe9dc>f0fcff")]}),
    Family("goat_horn", ["item/goat_horn"], {
        "icebreaker_horn": [ramp(VANILLA["item/goat_horn"], "292724>172338 595959>476f93 a3a393>cfe4ee")]}),
    Family("shears", ["item/shears"], {
        "heavy_shears": [ramp("424242 707070 a8a8a8 d5d5d5", "424242>2a2e36 a8a8a8>7e8794 d5d5d5>bcc6cf"),
                         ramp("5c2d1f 6f352b 8b4336 a64f3f", "5c2d1f>1f3340 a64f3f>4d7a92")]}),
    Family("fire_charge", ["item/fire_charge"], {
        "cobble_ball": [ramp(VANILLA["item/fire_charge"], "1f1615>232227 562a00>4f4e54 7a5c43>7c7a7c eeac18>c8c4bc")]}),
    Family("leather", ["item/leather"], {
        "polar_bear_fur": [ramp(VANILLA["item/leather"], "3d1c10>4f4a58 893b25>bdb4a2 d76b43>fffbee")]}),
    Family("leather_armour", ["item/leather_helmet", "item/leather_chestplate", "item/leather_leggings",
                              "item/leather_boots"], {
        "fur": [ramp(VANILLA["item/leather_helmet"], "353535>4f4a58 737373>a8a29c cfcfcf>fbf8ee")]}),
    # the leather soles and buttons on the fur boots and leggings, their near-black rims lifted to a dark leather brown
    Family("leather_overlay", ["item/leather_leggings_overlay", "item/leather_boots_overlay"], {
        "fur": [Pairs("21150d:3e2818 342115:543620")]}),
    Family("bone", ["item/bone"], {
        "wither_bone": [ramp(VANILLA["item/bone"], "7b7e6b>2e2b34 cbc6a5>4a4752 fffffd>8a8794")]}),
    # ---------------------------------------------------------------- the End
    Family("echo_shard", ["item/echo_shard"], {
        "obsidian_shard": [Ramp(VANILLA["item/echo_shard"], VANILLA["item/echo_shard"],
                                "2b1d44 33234f 3d2a5c 4a336e 5a3e84 7e5cb4 c4a8f0")]}),
    Family("breeze_rod", ["item/breeze_rod"], {
        "void_rod": [ramp(VANILLA["item/breeze_rod"], "2f527f>2a1846 7a82c4>5a3490 bfafc9>cfb0f4")]}),
    Family("ender_eye", ["item/ender_eye"], {
        "monolith_eye": [Pairs("1b2b10:1e0a2e"),
                         ramp("102c31 1e4835 316364 4e8386 659b7d", "102c31>2a1f3c 659b7d>6a5a8a"),
                         ramp("579143 71ac49 88c35a 97d16b b5e45a cbfcdd", "579143>5a1a9a 97d16b>b060f0 cbfcdd>f4e0ff")],
        "elder_guardian_eye": [Pairs("1b2b10:1a0c06"),
                               ramp("102c31 1e4835 316364 4e8386 659b7d", "102c31>3e3a36 659b7d>e4dcc8"),
                               ramp("579143 71ac49 88c35a 97d16b b5e45a cbfcdd", "579143>8a2e0c 97d16b>e88c34 cbfcdd>ffe8b0")]}),
    Family("phantom_membrane", ["item/phantom_membrane"], {
        "enderfly_wing": [ramp("6f516c 7e627b 826d72 8e7f7a", "6f516c>2a1838 8e7f7a>5e4272"),
                          ramp("958c79 9c8a83 a99b87 c3b9a1 dcd9c0", "958c79>8a76a6 dcd9c0>e4dcf2")]}),
    # the End Bloom (the plant you place): an allium, its globe a violet bloom tipped with gold pollen, its stem a pale root
    Family("allium", ["block/allium"], {
        "end_bloom": [ramp("7b4ea0 a65ee1 b878ed d2a6f6", "7b4ea0>3c1462 a65ee1>7128a8 d2a6f6>cb91ec"),
                      Pairs("e8cffe:f6c84c"),
                      ramp("177c04 4a8f28 529a2e 55ab2d", "177c04>6f5e63 55ab2d>ddd0c8")]}),
    Family("beef", ["item/beef"], {
        "gucker_meat": [Ramp(VANILLA["item/beef"], VANILLA["item/beef"],
                             "3e1432 5e1c48 8a3070 a65084 b45c90 c472a0 cc80aa dc9cbe")]}),
    Family("cooked_beef", ["item/cooked_beef"], {
        "cooked_gucker_meat": [ramp(VANILLA["item/cooked_beef"], "2a160d>3a1c2c 985c43>8a5a6c")]}),
    Family("ink_sac", ["item/ink_sac"], {
        "gucker_gland": [ramp(VANILLA["item/ink_sac"], "181b32>3c1636 636373>92487a bd8c81>e8a0c0")]}),
    Family("glowstone_dust", ["item/glowstone_dust"], {
        "end_pollen": [Ramp(VANILLA["item/glowstone_dust"], VANILLA["item/glowstone_dust"],
                            "2e1448 4a2068 6a3088 c89a3a f0c850 ffe68a fff6c8")]}),
    Family("chorus_fruit", ["item/chorus_fruit"], {
        "end_bulb": [ramp("3a143a 5e2e5c 654864 785978 8e678d a381a2 ba9bba", "3a143a>240b3c ba9bba>cb91ec"),
                     ramp("e1d7e1 f7f4f7", "e1d7e1>ddd0c8 f7f4f7>f3ece2")]}),
    Family("beetroot_soup", ["item/beetroot_soup"], {
        "stew_of_eclipse": [ramp("6d1615 84160d b82a30", "6d1615>2a0c3c b82a30>7c2c8e"),
                            # vanilla's bowl, its near-black rim lifted to a dark wood brown
                            ramp("1f1502 302109 3a2706 3f2b0b 45320d 533909 714f0f", "1f1502>3a2810 714f0f>7e5a16")]}),
    Family("turtle_egg", ["item/turtle_egg"], {
        "harvester_egg": [ramp("3a382c 5f563c 928c5e b7be85 eae0bb fff3cc fffef9", "3a382c>24124a b7be85>6c6bae fffef9>dfe4f5"),
                          ramp("30705f 347967 40967f 4baf95 59d1b1", "30705f>36196a 59d1b1>9a5ae0")]}),
    # the End's plants: vanilla's dead bush and (untinted, greyscale) grasses in the End's violet and ash
    Family("dead_bush", ["block/dead_bush"], {
        "dry_end_bush": [Ramp(VANILLA["block/dead_bush"], VANILLA["block/dead_bush"], "4a4252 5e5668 7a7084 9a90a2")]}),
    Family("short_grass", ["block/short_grass"], {
        "end_grass": [Ramp(VANILLA["block/short_grass"], VANILLA["block/short_grass"],
                           "4a2470 56307e 6c3c98 7e4cab 9462bc b48ad6")]}),
    Family("tall_grass", ["block/tall_grass_top", "block/tall_grass_bottom"], {
        "tall_end_grass": [Ramp(VANILLA["block/tall_grass_top"], VANILLA["block/tall_grass_top"],
                                "4a2470 5a2e84 6c3c98 8452b0 a878cc")]}),
    # ---------------------------------------------------------------- Tides & Treasures (the ocean)
    # tube worms: a candle's white tube with a red plume for a wick (plus a few plume tufts we draw)
    Family("candle", ["item/candle"], {
        "tube_worms": [Ramp("ac7a38 d1ad64 e4cd82 fde4ab feeec8 fff7e6", "ac7a38 d1ad64 e4cd82 fde4ab feeec8 fff7e6",
                            "9a8e86 c8bcb2 ddd4ca eee8e0 f6f2ec fffcf8"),
                       Pairs("212034:7a1a1c 333065:c03030")]}),
    Family("clay_ball", ["item/clay_ball"], {
        "ambergris": [ramp(VANILLA["item/clay_ball"], "373944>3a3228 757d90>7e7260 afb9d6>c8c0a8")]}),
    Family("spider_eye", ["item/spider_eye"], {
        "angler_lure": [ramp("2a0010 550222", "2a0010>3a3046 550222>544a5e"),
                        ramp("65062b 7b0d27 9d1e2d c45f6b e0aeb4 e0c9cc", "65062b>17606e 9d1e2d>2aa8b8 c45f6b>56cdcd e0c9cc>f4fffd")]}),
    Family("cod", ["item/cod", "item/cod_bucket"], {
        "anglerfish": [ramp("6b442b 986d4e b18953 c6a271 d6c5ad", "6b442b>221c28 d6c5ad>8e8090")]}),
    Family("cooked_cod", ["item/cooked_cod"], {
        "anglerfish": [ramp("6b442b 986d4e b18953 ae8b67 c6a271 cfb88c d6c5ad e2e5c6", "6b442b>3a2422 e2e5c6>c8a07a")]}),
    Family("tropical_fish", ["item/tropical_fish"], {
        "lionfish": [ramp("692e09 a44222 bb502c", "692e09>2a0d10 bb502c>922623"),
                     ramp("df590a f46f20 f58a48", "df590a>9a2020 f58a48>d0553a"),
                     ramp("ebb08f efbda1 fbd8c2", "ebb08f>e7c8ae fbd8c2>fffaf0")],
        "cooked_lionfish": [ramp("692e09 a44222 bb502c", "692e09>3a1e10 bb502c>74401e"),
                            ramp("df590a f46f20 f58a48", "df590a>8a5228 f58a48>b47e48"),
                            ramp("ebb08f efbda1 fbd8c2", "ebb08f>cfae86 fbd8c2>e8d4b4")]}),
    Family("armadillo_scute", ["item/armadillo_scute"], {
        "guardian_scale": [Ramp(VANILLA["item/armadillo_scute"], VANILLA["item/armadillo_scute"],
                                "0e2628 1d4746 2b6660 3c867a 4a9a8a 55a591 78c3aa")]}),
    Family("turtle_scute", ["item/turtle_scute"], {
        "turtle_shell_shard": [Ramp(VANILLA["item/turtle_scute"], VANILLA["item/turtle_scute"],
                                    "18260f 2a421b 3a5c25 4c772f 62933a")]}),
    Family("iron_armour", ["item/iron_chestplate", "item/iron_leggings", "item/iron_boots"], {
        "turtle_shell": [Ramp(VANILLA["item/iron_chestplate"], VANILLA["item/iron_chestplate"],
                              "174428 1a5030 1b5b31 30723f 3fa442 47bf4a 7fd87a")]}),
    Family("nautilus_shell", ["item/nautilus_shell"], {
        "nautilus_horn": [ramp("80411f ae4635 ca7548 d48080", "80411f>1f5a6a d48080>6ac4c8"),
                          ramp("baad96 d4ccc3", "baad96>d8dcec d4ccc3>f2f0fa"),
                          ramp("413c2d 6d533f 8a6a53 a6846a", "413c2d>2a2a3a a6846a>9696b0")]}),
    # ---------------------------------------------------------------- Hexes & Havoc: the 3D items' slot icons
    # the Soul Tank: a soul lantern in netherite; the Elixir Jar: a lantern in brass, glowing with
    # soul elixir instead of flame; the Hex Core: a heart of the sea turned to netherite round a soul-fire core
    Family("soul_lantern", ["item/soul_lantern"], {
        "soul_tank": [Pairs("3e4453:3b2f3e 495065:65546c")]}),
    Family("lantern", ["item/lantern"], {
        "elixir_jar": [Pairs("3e4453:553018 495065:a87a3a 814023:6a4420 8b5230:cfa65a"),
                       ramp("c36322 f09149 f9c966 fdfd8b ffffd5", "c36322>1f7896 f9c966>6fd6dc ffffd5>f4fffd")]}),
    Family("heart_of_the_sea", ["item/heart_of_the_sea"], {
        "hex_core": [ramp(VANILLA["item/heart_of_the_sea"], "082054>2a1f3a 0f5875>4a3552 1d6d8d>6a4a78 1dc2d1>4fe3e0")]}),
    # ---------------------------------------------------------------- Hexes & Havoc: elixirs
    Family("glass_bottle", ["item/glass_bottle"], {
        "elixir_bottle": [ramp("973716 a94725 d46d49 ccafa5", "973716>7a4a0c d46d49>e9b636 ccafa5>fff0a0")]}),
    Family("honey_bottle", ["item/honey_bottle"], {
        p: [ramp("973716 a94725 d46d49 ccafa5", "973716>7a4a0c d46d49>e9b636 ccafa5>fff0a0"),
            ramp("ba5f1b d76f18 ff9116 ffd32d", liquid)]
        for p, liquid in (("soul_elixir", "ba5f1b>1d4f8a ffd32d>7ff0ec"),
                          ("elixir_of_greed", "ba5f1b>b07a10 ffd32d>fff4b0"),
                          ("cursed_elixir", "ba5f1b>2a0a3a ffd32d>c070f0"))}),
]
FAM = {f.name: f for f in FAMILIES}


def S(family, texture, perm):
    f = FAM[family]
    assert texture in f.textures and perm in f.perms, (family, texture, perm)
    return f.sprite(texture, perm)


# ====================================================================== marks: small extra layers we draw
# 16 x 16 hand-placed grids ('.' transparent) drawn over the recoloured icon as the item model's next layer. They only
# add what the vanilla shape lacks; they never redraw it. Same light (top-left) and outline rules as vanilla.
LURE = {".": None, "d": "#3a3046", "s": "#4e4258", "G": "#f4fffd", "g": "#86e3dd", "b": "#33b2b9"}
MARKS: dict[str, tuple[dict, str]] = {
    # the anglerfish's lure: a stalk off its brow, arching over the mouth to a glowing bulb
    "anglerfish_lure": (LURE, """
        ................
        ................
        ................
        ................
        ................
        ................
        .ss.............
        Gg.d............
        gb..............
        ................
        ................
        ................
        ................
        ................
        ................
        ................"""),
    "anglerfish_bucket_lure": (LURE, """
        ...sd...........
        ..G.............
        ..b.............
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................"""),
    # the lionfish's venomous spines: striped rays along the back and a fanned fin under the belly
    "lionfish_spines": ({".": None, "r": "#b5392c", "w": "#f6e6d2"}, """
        ................
        ................
        ..r..r..........
        ...w..w.........
        .r..w..w........
        ..w.............
        ...w............
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................"""),
    # a guardian's orange spike on the scale
    "guardian_spike": ({".": None, "o": "#c96d27", "O": "#f0a64c"}, """
        ................
        ................
        ............O...
        ...........o....
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................"""),
    # the Nautilus Horn's brass mouthpiece at the shell's tip
    "nautilus_mouthpiece": ({".": None, "b": "#7a5418", "y": "#c9962e", "Y": "#f0d070"}, """
        Yy..............
        yb..............
        ..b.............
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................"""),
    # the eclipse in the stew: a dark disc in a ring of gold
    "eclipse": ({".": None, "k": "#0b0412", "G": "#f6c84c", "g": "#c58a3a"}, """
        ................
        ................
        ................
        ................
        ................
        ................
        .......GG.......
        ......GkkG......
        .......gg.......
        ................
        ................
        ................
        ................
        ................
        ................
        ................"""),
    # tube worms: red plume tufts round the wick-plume
    "tube_worm_plume": ({".": None, "r": "#8a1e22", "R": "#d04a3a"}, """
        ................
        .......r.r......
        ......rR.Rr.....
        .......R.R......
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ................"""),
    # End Bulb: glowing pollen on the bloom
    "end_pollen_specks": ({".": None, "P": "#ffe68a", "p": "#f6c84c"}, """
        ................
        ................
        ................
        ................
        ................
        ..........P.....
        ................
        ................
        .......p........
        ...........p....
        ....P...........
        ................
        .........P......
        ................
        ................
        ................"""),
}

# the cracked dragon eggs: vanilla's 3D egg with these cracks drawn over its texture (the `winterworks:overlay`
# source; textures/mark is in no atlas of its own). The egg's faces sample the texture where they stand, so a crack
# down the middle runs down every side. Violet light shows through, like the egg's own specks.
CRACK = {".": None, "C": "#e2a8ff", "c": "#9a4ae0"}
CRACKS = {
    "dragon_egg_cracks_1": (CRACK, """
        ................
        ................
        ................
        ........c.......
        ........C.......
        .......C........
        .......c........
        ........C.c.....
        ........cC......
        .......C........
        ......c.........
        ................
        ................
        ................
        ................
        ................"""),
    "dragon_egg_cracks_2": (CRACK, """
        ................
        ................
        ................
        ........c.......
        ....c...C.......
        ...C...C....c...
        ...C...c...C....
        ....c...C.c.C...
        ...C....cC..c...
        ...c...C...C....
        ......c.....c...
        ......C.........
        .......c........
        ................
        ................
        ................"""),
}
EGGS = {"dragon_egg_cracked_1": "dragon_egg_cracks_1", "dragon_egg_cracked_2": "dragon_egg_cracks_2"}

# ====================================================================== redrawn: no vanilla counterpart
# Drawn in vanilla's manner (studied beside bone, goat horn and the like): a 1 px outline in a darker shade of the
# item's own colour, light from the top-left, a highlight edge and a shadow edge, 4-6 tones, no noise.
REDRAWN: dict[str, tuple[dict, str]] = {}


# ====================================================================== which item gets which layers
ICONS = {
    "amberwood_boat": [S("oak", "item/oak_boat", "amberwood")],
    "amberwood_chest_boat": [S("oak", "item/oak_chest_boat", "amberwood")],
    "amberwood_sign": [S("oak", "item/oak_sign", "amberwood")],
    "amberwood_hanging_sign": [S("oak", "item/oak_hanging_sign", "amberwood")],
    "amberwood_door": [S("oak", "item/oak_door", "amberwood")],
    "amberwood_bloom": [S("cherry_sapling", "block/cherry_sapling", "amberwood_bloom")],
    "amber_shard": [S("amethyst_shard", "item/amethyst_shard", "amber_shard")],
    "icicle": [S("pointed_dripstone", "item/pointed_dripstone", "icicle")],
    "frost_crystal": [S("prismarine_crystals", "item/prismarine_crystals", "frost_crystal")],
    "icebreaker_horn": [S("goat_horn", "item/goat_horn", "icebreaker_horn")],
    "heavy_shears": [S("shears", "item/shears", "heavy_shears")],
    "cobble_ball": [S("fire_charge", "item/fire_charge", "cobble_ball")],
    "polar_bear_fur": [S("leather", "item/leather", "polar_bear_fur")],
    "fur_hood": [S("leather_armour", "item/leather_helmet", "fur")],
    "fur_coat": [S("leather_armour", "item/leather_chestplate", "fur")],
    "fur_leggings": [S("leather_armour", "item/leather_leggings", "fur"),
                     S("leather_overlay", "item/leather_leggings_overlay", "fur")],
    "fur_boots": [S("leather_armour", "item/leather_boots", "fur"), S("leather_overlay", "item/leather_boots_overlay", "fur")],
    "wither_bone": [S("bone", "item/bone", "wither_bone")],
    "obsidian_shard": [S("echo_shard", "item/echo_shard", "obsidian_shard")],
    "void_rod": [S("breeze_rod", "item/breeze_rod", "void_rod")],
    "monolith_eye": [S("ender_eye", "item/ender_eye", "monolith_eye")],
    "enderfly_wing": [S("phantom_membrane", "item/phantom_membrane", "enderfly_wing")],
    "gucker_meat": [S("beef", "item/beef", "gucker_meat")],
    "cooked_gucker_meat": [S("cooked_beef", "item/cooked_beef", "cooked_gucker_meat")],
    "gucker_gland": [S("ink_sac", "item/ink_sac", "gucker_gland")],
    "end_pollen": [S("glowstone_dust", "item/glowstone_dust", "end_pollen")],
    "end_bulb": [S("chorus_fruit", "item/chorus_fruit", "end_bulb"), f"{M}:{MARKS_DIR}/end_pollen_specks"],
    "stew_of_eclipse": [S("beetroot_soup", "item/beetroot_soup", "stew_of_eclipse"), f"{M}:{MARKS_DIR}/eclipse"],
    "harvester_egg": [S("turtle_egg", "item/turtle_egg", "harvester_egg")],
    "dry_end_bush": [S("dead_bush", "block/dead_bush", "dry_end_bush")],
    "end_grass": [S("short_grass", "block/short_grass", "end_grass")],
    "tall_end_grass": [S("tall_grass", "block/tall_grass_top", "tall_end_grass")],
    "ambergris": [S("clay_ball", "item/clay_ball", "ambergris")],
    "angler_lure": [S("spider_eye", "item/spider_eye", "angler_lure")],
    "raw_anglerfish": [S("cod", "item/cod", "anglerfish"), f"{M}:{MARKS_DIR}/anglerfish_lure"],
    "anglerfish_bucket": [S("cod", "item/cod_bucket", "anglerfish"), f"{M}:{MARKS_DIR}/anglerfish_bucket_lure"],
    "cooked_anglerfish": [S("cooked_cod", "item/cooked_cod", "anglerfish")],
    "lionfish": [S("tropical_fish", "item/tropical_fish", "lionfish"), f"{M}:{MARKS_DIR}/lionfish_spines"],
    "cooked_lionfish": [S("tropical_fish", "item/tropical_fish", "cooked_lionfish")],
    "elder_guardian_eye": [S("ender_eye", "item/ender_eye", "elder_guardian_eye")],
    "guardian_scale": [S("armadillo_scute", "item/armadillo_scute", "guardian_scale"), f"{M}:{MARKS_DIR}/guardian_spike"],
    "turtle_shell_shard": [S("turtle_scute", "item/turtle_scute", "turtle_shell_shard")],
    "turtle_shell_chestplate": [S("iron_armour", "item/iron_chestplate", "turtle_shell")],
    "turtle_shell_leggings": [S("iron_armour", "item/iron_leggings", "turtle_shell")],
    "turtle_shell_boots": [S("iron_armour", "item/iron_boots", "turtle_shell")],
    "nautilus_horn": [S("nautilus_shell", "item/nautilus_shell", "nautilus_horn"), f"{M}:{MARKS_DIR}/nautilus_mouthpiece"],
    "elixir_bottle": [S("glass_bottle", "item/glass_bottle", "elixir_bottle")],
    "soul_elixir": [S("honey_bottle", "item/honey_bottle", "soul_elixir")],
    "elixir_of_greed": [S("honey_bottle", "item/honey_bottle", "elixir_of_greed")],
    "cursed_elixir": [S("honey_bottle", "item/honey_bottle", "cursed_elixir")],
    "mauler_fang": [S("pointed_dripstone", "item/pointed_dripstone", "mauler_fang")],
    "end_bloom": [S("allium", "block/allium", "end_bloom")],
    "tube_worms": [S("candle", "item/candle", "tube_worms"), f"{M}:{MARKS_DIR}/tube_worm_plume"],
    # the slot icons of 3D items (their models are *_icon; the drawn textures stay as the items' particles)
    "soul_tank_icon": [S("soul_lantern", "item/soul_lantern", "soul_tank")],
    "elixir_jar_icon": [S("lantern", "item/lantern", "elixir_jar")],
    "hex_core_icon": [S("heart_of_the_sea", "item/heart_of_the_sea", "hex_core")],
}
HANDHELD = {"heavy_shears", "void_rod"}          # held like a tool (vanilla's shears are generated; ours are heavy)

# block textures that are vanilla's restyled: the Amberwood set's oak door and trapdoor and its bloom (data_amber.py
# points its models at these), the End's plants (data_end_world.py)
BLOCKS = {
    "dry_end_bush": S("dead_bush", "block/dead_bush", "dry_end_bush"),
    "end_grass": S("short_grass", "block/short_grass", "end_grass"),
    "tall_end_grass_top": S("tall_grass", "block/tall_grass_top", "tall_end_grass"),
    "tall_end_grass_bottom": S("tall_grass", "block/tall_grass_bottom", "tall_end_grass"),
    "amberwood_door_top": S("oak", "block/oak_door_top", "amberwood"),
    "amberwood_door_bottom": S("oak", "block/oak_door_bottom", "amberwood"),
    "amberwood_trapdoor": S("oak", "block/oak_trapdoor", "amberwood"),
    "amberwood_bloom": S("cherry_sapling", "block/cherry_sapling", "amberwood_bloom"),
}

# our old drawings these replace (removed from the generators that drew them)
REPLACED = ([f"textures/item/{n}.png" for n in ICONS if not n.endswith("_icon")]
            + [f"textures/block/{n}.png" for n in BLOCKS]
            + [f"textures/item/{n}.png" for n in EGGS])
# what the other art scripts must not write any more (winterworks_*_art.py, *_pixels.py skip these)
OWNED = set(REPLACED) | {f"textures/item/{n}.png" for n in REDRAWN}


# ====================================================================== writing
def strip(colours):
    im = Image.new("RGBA", (len(colours), 1))
    for i, c in enumerate(colours):
        v = rgb(c)
        im.putpixel((i, 0), v if len(v) == 4 else v + (255,))
    return im


def images():
    """Relative path (under assets/winterworks) -> image, for every PNG this script owns."""
    out = {}
    for f in FAMILIES:
        out[f"textures/{PALETTES}/{f.name}_key.png"] = strip(f.key)
        for p in f.perms:
            out[f"textures/{PALETTES}/{f.name}_{p}.png"] = strip(f.palette(p))
    for name, (palette, grid) in MARKS.items():
        out[f"textures/{MARKS_DIR}/{name}.png"] = draw(parse(grid), palette, (16, 16), name)
    for name, (palette, grid) in CRACKS.items():
        out[f"textures/{CRACKS_DIR}/{name}.png"] = draw(parse(grid), palette, (16, 16), name)
    for name, (palette, grid) in REDRAWN.items():
        out[f"textures/item/{name}.png"] = draw(parse(grid), palette, (16, 16), name)
    return out


def item_model(name):
    if name in EGGS:      # vanilla's 3D egg, its texture swapped for the cracked one
        tex = f"{M}:block/{name}"
        return {"parent": "minecraft:block/dragon_egg", "textures": {"all": tex, "particle": tex}}
    if name in REDRAWN:
        return {"parent": "minecraft:item/generated", "textures": {"layer0": f"{M}:item/{name}"}}
    layers = ICONS[name]
    parent = "minecraft:item/handheld" if name in HANDHELD else "minecraft:item/generated"
    return {"parent": parent, "textures": {f"layer{i}": t for i, t in enumerate(layers)}}


def atlas():
    """assets/minecraft/atlases/blocks.json: everyone else's sources as they are, then ours."""
    body = json.loads(ATLAS.read_text()) if ATLAS.exists() else {"sources": []}

    def ours(src):          # only our own entries: our palette folder, or our cracked eggs' overlay
        key = str(src.get("palette_key", ""))
        return (src.get("type") == "paletted_permutations" and key.startswith(f"{M}:{PALETTES}/")) or (
            src.get("type") == f"{M}:overlay" and set(src.get("sprites", {})) <= {f"{M}:block/{e}" for e in EGGS})
    rest = [s for s in body["sources"] if not ours(s)]
    overlay = {"type": f"{M}:overlay",
               "sprites": {f"{M}:block/{egg}": ["minecraft:block/dragon_egg", f"{M}:{CRACKS_DIR}/{cracks}"]
                           for egg, cracks in EGGS.items()}}
    return {"sources": rest + [f.source() for f in FAMILIES] + [overlay]}


def write_data(write=None):
    """The atlas sources and item models (also run by mods/winterworks/tools/gen_data.py, after every area)."""
    def default(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=2)
            fh.write("\n")
    write = write or default
    write(str(ATLAS), atlas())
    for name in [*ICONS, *EGGS, *REDRAWN]:
        write(str(ASSETS / "models/item" / f"{name}.json"), item_model(name))


def write_all():
    for rel, im in sorted(images().items()):
        dst = ASSETS / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst)
    for rel in REPLACED:
        p = ASSETS / rel
        if p.exists():
            p.unlink()
    owned = set(images())
    for folder in (f"textures/{PALETTES}", f"textures/{MARKS_DIR}", f"textures/{CRACKS_DIR}"):   # ours alone
        for p in (ASSETS / folder).glob("*.png"):
            if f"{folder}/{p.name}" not in owned:
                p.unlink()
    write_data()


# ====================================================================== preview (study only: reads the game's textures)
def client_jar():
    pats = [os.path.expanduser("~/.gradle/caches/fabric-loom/*/minecraft-client.jar"),
            str(RES.parents[2] / ".gradle/loom-cache/**/minecraft-client*.jar")]
    for p in pats:
        hits = sorted(glob.glob(p, recursive=True))
        if hits:
            return hits[-1]
    raise SystemExit("no minecraft-client.jar in the Gradle cache: run ./gradlew compileJava once")


class Game:
    def __init__(self):
        self.zip = zipfile.ZipFile(client_jar())

    def tex(self, ident):
        ns, path = ident.split(":") if ":" in ident else ("minecraft", ident)
        if ns != "minecraft":
            p = ASSETS / "textures" / f"{path}.png"
            return Image.open(p).convert("RGBA")
        im = Image.open(io.BytesIO(self.zip.read(f"assets/minecraft/textures/{path}.png"))).convert("RGBA")
        return im.crop((0, 0, im.width, im.width)) if im.height > im.width else im

    def sprite(self, ident):
        """A sprite as the atlas will hold it: a vanilla texture, a paletted one, or one of ours."""
        if SUFFIX in ident:
            base, perm = ident.split("_" + SUFFIX)
            path = base.split(":")[1]
            fam = next(f for f in FAMILIES if path in f.textures and perm in f.perms)
            return paletted(self.tex(base), fam.key, fam.palette(perm))
        if ident.startswith(f"{M}:{MARKS_DIR}/"):
            return images()[f"textures/{MARKS_DIR}/{ident.split('/')[-1]}.png"]
        if ident.startswith(f"{M}:block/dragon_egg_cracked_"):
            im = self.tex("block/dragon_egg")
            im.alpha_composite(images()[f"textures/{CRACKS_DIR}/{EGGS[ident.split('/')[-1]]}.png"])
            return im
        if ident.split(":")[-1].split("/")[-1] in REDRAWN:
            return images()[f"textures/item/{ident.split('/')[-1]}.png"]
        return self.tex(ident)

    def check(self):
        bad = []
        for t, cs in VANILLA.items():
            got = {hexa(p[:3]) for p in self.tex(t).getdata() if p[3]}
            if got != set(cols(cs)):
                bad.append((t, sorted(got ^ set(cols(cs)))))
        return bad


def paletted(im, key, pal):
    """Vanilla's PalettedPermutations, pixel for pixel: key colour -> ours (alpha multiplied), others untouched."""
    m = {rgb(k)[:3]: (rgb(v) + (255,))[:4] for k, v in zip(key, pal)}
    out = im.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            q = m.get((r, g, b))
            if q:
                px[x, y] = q[:3] + (a * q[3] // 255,)
    return out


def layers(game, ids):
    im = Image.new("RGBA", (16, 16))
    for i in ids:
        im.alpha_composite(game.sprite(i))
    return im


def preview(dst: Path, old_dir: Path | None):
    game = Game()
    bad = game.check()
    if bad:
        print("WARNING: vanilla colours changed:", bad)
    dst.mkdir(parents=True, exist_ok=True)
    scale, pad = 8, 10
    cell = 16 * scale + pad
    names = [*ICONS, *EGGS, *REDRAWN]
    rows = []
    for n in names:
        base = ICONS.get(n, [f"{M}:block/{n}" if n in EGGS else f"{M}:item/{n}"])[0]
        vid = base.split("_" + SUFFIX)[0] if SUFFIX in base else base
        new = layers(game, ICONS.get(n, [base]))
        old = None
        if old_dir and (old_dir / f"{n}.png").exists():
            old = Image.open(old_dir / f"{n}.png").convert("RGBA")
            old = old.crop((0, 0, old.width, old.width))
        van = game.tex("block/dragon_egg" if n in EGGS else ("item/bone" if n in REDRAWN else vid))
        rows.append((n, van, old, new))
    cols_n = 3
    W = cols_n * (3 * cell + 30)
    H = ((len(rows) + cols_n - 1) // cols_n) * (cell + 16) + pad
    sheet = Image.new("RGBA", (W, H), (139, 139, 139, 255))
    d = ImageDraw.Draw(sheet)
    for k, (n, van, old, new) in enumerate(rows):
        x0 = (k % cols_n) * (3 * cell + 30) + pad
        y0 = (k // cols_n) * (cell + 16) + pad
        for j, im in enumerate((van, old, new)):
            if im is None:
                continue
            big = im.resize((16 * scale, 16 * scale), Image.NEAREST)
            sheet.alpha_composite(big, (x0 + j * cell, y0))
        d.text((x0, y0 + 16 * scale + 1), n, fill=(0, 0, 0))
    sheet.save(dst / "vanilla_icons_8x.png")
    # an inventory-like strip at 3x: vanilla neighbour, ours
    slot = 18
    inv = Image.new("RGBA", (slot * 18 + 2, slot * ((len(rows) + 8) // 9) + 2), (198, 198, 198, 255))
    for k, (n, van, old, new) in enumerate(rows):
        for j, im in enumerate((van, new)):
            x = (k % 9) * 2 * slot + j * slot + 1
            y = (k // 9) * slot + 1
            ImageDraw.Draw(inv).rectangle((x, y, x + 17, y + 17), fill=(139, 139, 139, 255))
            inv.alpha_composite(im, (x + 1, y + 1))
    inv.resize((inv.width * 3, inv.height * 3), Image.NEAREST).save(dst / "vanilla_icons_inventory_3x.png")
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preview", type=Path, help="simulate the icons against the game's textures into this folder")
    ap.add_argument("--old", type=Path, help="(preview) a folder of the old drawn icons to show beside the new")
    ap.add_argument("--no-write", action="store_true", help="do not write into the mod")
    a = ap.parse_args()
    if not a.no_write:
        write_all()
    for rel in sorted(images()):
        print(rel)
    if a.preview:
        print("preview:", preview(a.preview, a.old))


if __name__ == "__main__":
    main()
