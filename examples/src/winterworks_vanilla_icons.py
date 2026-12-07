#!/usr/bin/env python3
"""Winterworks' 2D item icons as Mojang's own icons, restyled (mods/winterworks/docs/ROUND_2.md, section 1.4).

    python examples/src/winterworks_vanilla_icons.py                 # palettes, marks, atlas sources, item models
    python examples/src/winterworks_vanilla_icons.py --preview DIR   # also simulate the icons against the game's
                                                                     # own textures (Gradle cache) into DIR, to study

The user's rules: only true variants of a vanilla item keep vanilla's icon, recoloured as the game builds its
block/item atlas (so no Mojang pixel ships in our jar): the Amberwood wood set (vanilla's oak set in another wood, with
its door and trapdoor textures), the cursed and hexed books (vanilla's enchanted book, each kind its own cover and
ribbon, with a small emblem of ours on top) and the Wither Bone (vanilla's bone, charred, with our soul cracks on top).
Every other icon is an original 16 x 16 design drawn to Mojang's item conventions (examples/src/winterworks_icons16.py,
mods/winterworks/docs/ICON_STYLE.md), and block items show their 3D block models (`THREE_D` here). Vanilla's own `paletted_permutations` atlas source does the recolouring (the source armour
trims use; assets/minecraft/atlases/blocks.json): for every texture of a *family* it reads a palette key (a strip of the
vanilla colours we recolour) and, per permutation, our palette strip of the same length, and adds the sprite
`<texture>_winterworks_<permutation>` (e.g. minecraft:item/oak_boat_winterworks_amberwood) in which every key colour is
swapped for ours; colours not in the key (a chest's, a chain's, a hinge's) stay vanilla. The key strips hold only
colour values; our strips are ours. Our palettes are hue-shifted ramps mapped by luminance (`Ramp`), so vanilla's
shading, outline and light direction survive. The cracked dragon eggs are vanilla's 3D egg with our cracks composited
over its texture (`winterworks:overlay`, client icons.OverlaySource). `REDRAWN` is empty now.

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


# ================================================================ the game's colours (palette keys come from these)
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
    "item/enchanted_book": "161005 312104 611414 44250a 6c1717 443310 522e10 543e13 892120 9d1b37 c51339 654b17 "
                           "a42c2b 5b5b5b 999999 d4961a d3a216 b7b7b7 d6d6d6",
    "item/bone": "7b7e6b cbc6a5 e8e5d2 fcfbed fffffd",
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


# the books: vanilla's enchanted book, its brown cover (7 tones, the outline included, re-toned by brightness through 5
# anchors), its red ribbon (6 tones, mapped one for one: the dark end over the top, the bright body, the lower end
# over the pages) and its gold clasp (2 tones, for the cursed books silver); the grey pages stay vanilla's
BOOK = "item/enchanted_book"
BOOK_COVER = "161005 312104 44250a 443310 522e10 543e13 654b17"
BOOK_ANCHORS = "161005 312104 44250a 543e13 654b17"
BOOK_RIBBON = "611414 6c1717 892120 9d1b37 c51339 a42c2b"
BOOK_CLASP = "d4961a d3a216"


def book(cover, ribbon, clasp=""):
    """A book's palette: `cover` 5 tones (dark -> light; the darkest are the outline, so never near-black),
    `ribbon` 6 tones in BOOK_RIBBON's order, `clasp` 2 (or vanilla's gold)."""
    groups = [Ramp(BOOK_COVER, BOOK_ANCHORS, cover),
              Pairs([f"{k}:{v}" for k, v in zip(cols(BOOK_RIBBON), cols(ribbon))])]
    if clasp:
        groups.append(Pairs([f"{k}:{v}" for k, v in zip(cols(BOOK_CLASP), cols(clasp))]))
    return groups


FAMILIES = [
    # ---------------------------------------------------------------- the Amberwood wood set (vanilla's oak in amber)
    Family("oak", OAK_TEXTURES, {
        "amberwood": [Ramp(union(OAK_TEXTURES, OAK_KEEP), cols(OAK_WOOD), cols(AMBER_WOOD))]}),
    # ---------------------------------------------------------------- the cursed and hexed books (vanilla's enchanted book)
    Family("book", [BOOK], {
        # a curse: violet leather, a soul-teal ribbon, silver
        "cursed_book": book("3a2a56 4a3070 583a84 6e489c 8458b4", "1a5a64 1e6a72 24808a 2a9aa0 5ad0cc 3cb0b4",
                            "9ea2ae c0c4ce"),
        # a sin: crimson leather, a gold ribbon, silver
        "cursed_book_sin": book("5a1a28 6a1e2e 7c2436 922c40 a8384e", "7a4a10 8a5a14 a8701a b47e1c f2cc54 d4a22a",
                                "9ea2ae c0c4ce"),
        # the Hexed Book's tiers: Lesser deep blue with a cyan ribbon, Sin burnt orange with a blood ribbon, a hidden
        # hex slate with a pale blue one; all keep vanilla's gold
        "hexed_book": book("20305e 28407e 30509a 3c62b2 5078c8", "14607a 1a7088 1c8aa8 2aa0bc 64d8ee 30b4d0"),
        "hexed_book_sin": book("5a2412 6e2c14 843418 a0421c b85424", "5a1410 6a1814 8a1e1a a02424 d83a30 b82c28"),
        "hexed_book_hidden": book("3c3e4c 4c4e5e 5c5f70 6c7082 808496", "3a6080 44708e 5084a8 5c94b8 98cce8 70a8cc"),
    }),
    # ---------------------------------------------------------------- the Wither Bone (vanilla's bone, charred)
    Family("bone", ["item/bone"], {
        "withered": [Pairs("7b7e6b:36323e cbc6a5:4c4854 e8e5d2:64606c fcfbed:7e7a86 fffffd:9c98a0")]}),
]
FAM = {f.name: f for f in FAMILIES}


def S(family, texture, perm):
    f = FAM[family]
    assert texture in f.textures and perm in f.perms, (family, texture, perm)
    return f.sprite(texture, perm)


# ====================================================================== marks: small extra layers we draw
# 16 x 16 hand-placed grids ('.' transparent) drawn over a recoloured icon as the item model's next layer, adding only
# what the vanilla shape lacks: the Wither Bone's soul cracks, across its shaft. The books' emblems (animated) are
# drawn in winterworks_icons16.py (EMBLEMS) and written here beside them.
MARKS: dict[str, tuple[dict, str]] = {
    "wither_bone": ({".": None, "C": "#7ae8e0", "c": "#2a9aa0"}, """
        ................
        ................
        ................
        ................
        ................
        ................
        ................
        ........Cc......
        .......c........
        ................
        ................
        ................
        ................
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
        ........C.......
        .......C........
        .......C........
        .......c........
        ................
        ................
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
        ........C.......
        ....c...C.......
        ....C..C....c...
        .....C.C....C...
        .....cCc...C....
        .......C...C....
        .......c...c....
        ................
        ................
        ................
        ................
        ................"""),
}
EGGS = {"dragon_egg_cracked_1": "dragon_egg_cracks_1", "dragon_egg_cracked_2": "dragon_egg_cracks_2"}

# ====================================================================== hand-drawn: everything that is not a variant
# The user's rule: only true variants of a vanilla item (a wood set, an armour set in another material) are vanilla's
# icon recoloured; every other icon is a new design of ours, drawn pixel by pixel in vanilla's manner after studying
# similar vanilla icons side by side (the shards beside amethyst and echo shards, the meats beside beef and porkchop,
# the flasks beside potions and the honey bottle, and so on): a 1 px outline in a darker shade of the item's own colour
# (never black), light from the top left, 4-7 tones a material, a clean silhouette that reads at 16 x 16, no noise.
REDRAWN: dict[str, tuple[dict, str]] = {}

# ====================================================================== which item gets which layers
ICONS = {
    "cursed_book": [S("book", BOOK, "cursed_book"), f"{M}:{MARKS_DIR}/cursed_book"],
    "cursed_book_sin": [S("book", BOOK, "cursed_book_sin"), f"{M}:{MARKS_DIR}/cursed_book_sin"],
    "hexed_book": [S("book", BOOK, "hexed_book"), f"{M}:{MARKS_DIR}/hexed_book_lesser"],
    "hexed_book_sin": [S("book", BOOK, "hexed_book_sin"), f"{M}:{MARKS_DIR}/hexed_book_sin"],
    "hexed_book_hidden": [S("book", BOOK, "hexed_book_hidden"), f"{M}:{MARKS_DIR}/hexed_book_hidden"],
    "wither_bone": [S("bone", "item/bone", "withered"), f"{M}:{MARKS_DIR}/wither_bone"],
    "amberwood_boat": [S("oak", "item/oak_boat", "amberwood")],
    "amberwood_chest_boat": [S("oak", "item/oak_chest_boat", "amberwood")],
    "amberwood_sign": [S("oak", "item/oak_sign", "amberwood")],
    "amberwood_hanging_sign": [S("oak", "item/oak_hanging_sign", "amberwood")],
    "amberwood_door": [S("oak", "item/oak_door", "amberwood")],
}
# the Hexed Book's tiers (winterworks:hex_tier, client.hex.HexClient: 0 lesser, 0.5 sin, 1 hidden); the cursed books are
# overrides client.hex.CursedBooks adds to vanilla's enchanted book model as it loads
OVERRIDES = {"hexed_book": [{"predicate": {f"{M}:hex_tier": 0.5}, "model": f"{M}:item/hexed_book_sin"},
                            {"predicate": {f"{M}:hex_tier": 1.0}, "model": f"{M}:item/hexed_book_hidden"}]}
# block items whose flat icon gave way to the block's own 3D model (vanilla's block display: gui 30/225/0, 0.625)
BLOCK_DISPLAY = {
    "gui": {"rotation": [30, 225, 0], "translation": [0, 0, 0], "scale": [0.625, 0.625, 0.625]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.25, 0.25, 0.25]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.5, 0.5, 0.5]},
    "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375, 0.375, 0.375]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 0, 0], "scale": [0.4, 0.4, 0.4]},
    "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 0, 0], "scale": [0.4, 0.4, 0.4]}}
THREE_D = {"harvester_egg": f"{M}:block/harvester_egg_not_cracked"}

# block textures that are vanilla's restyled: the Amberwood set's oak door and trapdoor and its bloom (data_amber.py
# points its models at these), the End's plants (data_end_world.py)
BLOCKS = {
    "amberwood_door_top": S("oak", "block/oak_door_top", "amberwood"),
    "amberwood_door_bottom": S("oak", "block/oak_door_bottom", "amberwood"),
    "amberwood_trapdoor": S("oak", "block/oak_trapdoor", "amberwood"),
}

# our old drawings these replace (removed from the generators that drew them)
REPLACED = ([f"textures/item/{n}.png" for n in ICONS] + [f"textures/block/{n}.png" for n in BLOCKS]
            + [f"textures/item/{n}.png" for n in [*EGGS, *THREE_D, "hexed_book_lesser"]])
# what the other art scripts must not write any more (winterworks_*_art.py, *_pixels.py skip these)
# the 16 x 16 icons drawn by examples/src/winterworks_icons16.py: DRAWN are those whose plain item model we write here,
# ICONS16 every texture that script owns (the fur armour, the 3D items' particles too)
import winterworks_icons16 as _icons16  # noqa: E402  (no side effects)
DRAWN = tuple(_icons16.MODELS)
ICONS16 = tuple(_icons16.ICONS)
HANDHELD = set(_icons16.HANDHELD)
OWNED = set(REPLACED) | {f"textures/item/{n}.png" for n in [*REDRAWN, *ICONS16]}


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
    for name, (fn, n, _) in _icons16.EMBLEMS.items():      # the books' emblems: frames stacked down
        strip_im = Image.new("RGBA", (16, 16 * n), (0, 0, 0, 0))
        for i in range(n):
            strip_im.paste(fn(i), (0, 16 * i))
        out[f"textures/{MARKS_DIR}/{name}.png"] = strip_im
    for name, (palette, grid) in CRACKS.items():
        out[f"textures/{CRACKS_DIR}/{name}.png"] = draw(parse(grid), palette, (16, 16), name)
    for name, (palette, grid) in REDRAWN.items():
        out[f"textures/item/{name}.png"] = draw(parse(grid), {".": None, **palette}, (16, 16), name)
    return out


def metas():
    """Relative path -> .mcmeta body for the animated textures this script owns (the books' emblems)."""
    return {f"textures/{MARKS_DIR}/{name}.png.mcmeta": {"animation": {"frametime": ft, "interpolate": False}}
            for name, (_, n, ft) in _icons16.EMBLEMS.items() if n > 1}


def item_model(name):
    if name in EGGS:      # vanilla's 3D egg, its texture swapped for the cracked one
        tex = f"{M}:block/{name}"
        return {"parent": "minecraft:block/dragon_egg", "textures": {"all": tex, "particle": tex}}
    if name in THREE_D:     # with vanilla's block display, as some of these block models have no block/block parent
        return {"parent": THREE_D[name], "display": BLOCK_DISPLAY}
    if name in REDRAWN or name in DRAWN:
        parent = "minecraft:item/handheld" if name in HANDHELD else "minecraft:item/generated"
        return {"parent": parent, "textures": {"layer0": f"{M}:item/{name}"}}
    layers = ICONS[name]
    parent = "minecraft:item/handheld" if name in HANDHELD else "minecraft:item/generated"
    model = {"parent": parent, "textures": {f"layer{i}": t for i, t in enumerate(layers)}}
    if name in OVERRIDES:
        model["overrides"] = OVERRIDES[name]
    return model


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
    for name in [*ICONS, *EGGS, *REDRAWN, *THREE_D, *DRAWN]:
        write(str(ASSETS / "models/item" / f"{name}.json"), item_model(name))


def write_all():
    for rel, im in sorted(images().items()):
        dst = ASSETS / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        im.save(dst)
    for rel, body in sorted(metas().items()):
        (ASSETS / rel).write_text(json.dumps(body, indent=2) + "\n")
    for rel in REPLACED:
        for p in (ASSETS / rel, ASSETS / (rel + ".mcmeta")):
            if p.exists():
                p.unlink()
    owned = set(images()) | set(metas())
    for folder in (f"textures/{PALETTES}", f"textures/{MARKS_DIR}", f"textures/{CRACKS_DIR}"):   # ours alone
        for p in [*(ASSETS / folder).glob("*.png"), *(ASSETS / folder).glob("*.png.mcmeta")]:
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
            return images()[f"textures/{MARKS_DIR}/{ident.split('/')[-1]}.png"].crop((0, 0, 16, 16))   # frame 0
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
