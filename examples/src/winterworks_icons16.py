#!/usr/bin/env python3
"""Winterworks' 16 x 16 item icons, drawn to Mojang's item conventions (mods/winterworks/docs/ICON_STYLE.md).

    python examples/src/winterworks_icons16.py                  # write the icons (and .mcmeta) into the mod
    python examples/src/winterworks_icons16.py --preview DIR    # also an 8x sheet of them in DIR
    python examples/src/winterworks_icons16.py --compare DIR    # each beside its vanilla counterparts, 8x and 1x
    python examples/src/winterworks_icons16.py --only a,b ...   # just these

Every icon is drawn by hand, pixel by pixel: sixteen rows of sixteen characters in a material's tone numbers
(examples/src/icon16_kit.py). `--compare` reads vanilla's textures from the Gradle cache for the side-by-side study
sheet only (write it to the scratchpad; no Mojang pixel is copied, traced or committed).

Weapons, shields, the launcher, the glider and the elixirs show their 3D models in slots (client.weapons.WeaponIcons
#gui); their textures here are the particles and the fallback. The Amberwood wood set stays vanilla's oak recoloured
(winterworks_vanilla_icons.py) and block items show their block models.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from icon16_kit import N, draw, overlay, pal, problems  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"
ITEMS = ASSETS / "textures/item"

# name -> (function(frame) -> Image, frame count, frametime)
ICONS: dict[str, tuple] = {}
# name -> the vanilla items it was studied beside (ICON_STYLE.md; the --compare sheet and the in-game pairs)
STUDIED: dict[str, tuple[str, ...]] = {}
# rules an icon is excused from, with the vanilla precedent (books: white pages are their lightest pixels, low down)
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


ASH = pal("0123456", ["#46444f", "#5a5864", "#6e6c76", "#85838a", "#9d9a9c", "#b6b2ac", "#cdc8bd"])


@icon("wither_bone", "bone")
def wither_bone(f):
    return draw([
        "................",
        "...........11...",
        "..........1551..",
        "..........15441.",
        ".........144330.",
        "........143200..",
        ".......1430.....",
        "......1yx0......",
        ".....1430.......",
        "....1430........",
        "..11430.........",
        ".15542..........",
        ".15430..........",
        "..1430..........",
        "...10...........",
        "................",
    ], {**ASH, "x": "#2a8a8e", "y": "#62e0d4"})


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
        "......1110......",
        "...111525510....",
        "...1554254230...",
        "..154442322320..",
        "..154440000130..",
        ".133220....1320.",
        ".156420.....120.",
        ".154420......1..",
        ".133220......0..",
        ".164420.........",
        ".bcccba.........",
        ".bcbbba.........",
        ".abbba..........",
        "..aaaa..........",
        "................",
    ], {**HORN, **pal("abc", ["#4a4258", "#6a5e74", "#8a7c8e"])})


BULB = pal("0123456", ["#4c2a6c", "#6a3c92", "#8452b0", "#9e6ccc", "#b88ae0", "#d4aef0", "#f0dcfa"])


@icon("end_bulb", "chorus_fruit", "apple")
def end_bulb(f):
    return draw([
        "................",
        "........s.......",
        ".......sSTT.....",
        "......sS.sTT....",
        ".....11S110.....",
        "...1156445431...",
        "..156543443320..",
        ".15654344433320.",
        ".15543444433220.",
        ".14543444433220.",
        ".14434444332210.",
        "..143443332210..",
        "..012333222100..",
        "....00111000....",
        "................",
        "................",
    ], {**BULB, **pal("sST", ["#2c5a48", "#3e8462", "#66b47e"])})


PAGES = pal("pqr", ["#958c7a", "#c9c0a6", "#eee8d4"])
PULSE = (0, 1, 2, 3, 3, 2, 1, 0)


def book(cover, metal, glow, emblem, frame):
    """A closed book on vanilla's book build (the same silhouette and angle), our own pixels: the cover in `cover`
    (6 tones), raised bands on the spine in `metal`, and one small emblem whose glow (`glow`, 6 tones) pulses."""
    p = PULSE[frame]
    rows = [
        "................",
        "........111.....",
        "......114431....",
        "....114454331...",
        "..114444433331..",
        "114444443333321.",
        "1h34444433333321",
        "1h233344333321rr",
        "1233333333321rrq",
        "1h2333332221rrqq",
        ".1h233321rrqqpp0",
        "..1h221rrqqpp0..",
        "...12rrqqpp0....",
        "....1hqpp0......",
        ".....100........",
        "................",
    ]
    marks = {}
    for (x, y), t in emblem.items():
        marks[(x, y)] = "xyz"[min(2, t)] if p < 2 else "yzZ"[min(2, t)]
    rows = overlay(rows, marks)
    g = glow
    tones = {"x": g[1 + min(p, 2)], "y": g[2 + min(p, 2)], "z": g[3 + min(p, 2) // 2 * 1], "Z": g[5]}
    return draw(rows, {**pal("012345", cover), **PAGES, "h": metal, **tones})


@icon("cursed_book", "book", "enchanted_book", frames=8, frametime=3, excused=("highlight_y", "lit_edge"))
def cursed_book(f):
    return book(["#3a2252", "#4e2c70", "#603888", "#72449c", "#8656b2", "#9e70c8"], "#b4b8c4",
                ["#5a1a78", "#8a2ab0", "#b444d8", "#d870f0", "#f0a8ff", "#ffe4ff"],
                {(7, 4): 0, (6, 5): 0, (7, 5): 2, (8, 5): 0, (7, 6): 0}, f)


MODELS = ("polar_bear_fur", "fur_coat", "stew_of_eclipse", "wither_bone", "amber_shard", "icebreaker_horn",
          "end_bulb")
HANDHELD: set[str] = set()


# ================================================================================================ output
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
        ims = [(n, frames(n)[0])] + [(v, game.tex(f"item/{v}")) for v in STUDIED[n]]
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
