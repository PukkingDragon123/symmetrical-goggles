#!/usr/bin/env python3
"""Winterworks' 32 x 32 item icons, drawn in Mojang's item style (mods/winterworks/docs/ROUND_2.md section 10).

    python examples/src/winterworks_icons32.py                   # write the icons (and .mcmeta) into the mod
    python examples/src/winterworks_icons32.py --preview DIR     # also an 8x sheet and slot mock-ups in DIR
    python examples/src/winterworks_icons32.py --only a,b ...    # just these

Each icon is a short recipe for examples/src/icon32_kit.py: silhouette, flat colours, ramp shading lit from the top
left, material marks, clean-up, outline, highlights. The technique follows vanilla's item art (studied in the
scratchpad only; no Mojang pixel is copied or shipped): a bold silhouette angled the way vanilla angles tools and food,
a 1 px outline in the darkest hue-shifted shade of the item's own colour (never black) broken where the light hits,
four or five hue-shifted tones per material, crisp specular pixels on metal, gems and glass, and materials that read
as materials. Original designs: our own creatures' drops, gear and keepsakes.

Weapons, shields, the launcher, the glider and the elixirs show their 3D models in slots (client.weapons.WeaponIcons
#gui); their textures here are their particles and the fallback. The Amberwood wood set stays vanilla's oak recoloured
(winterworks_vanilla_icons.py) and block items show their block models.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from icon32_kit import (Icon, N, clusters, ellipse, empty, grid, half_plane, line, mirror, poly, pts, ramp,  # noqa: E402
                        rect, stroke, tones)

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"
ITEMS = ASSETS / "textures/item"

# name -> (function(frame) -> Icon, frame count, frametime)
ICONS: dict[str, tuple] = {}


def icon(name, frames=1, frametime=0):
    def deco(fn):
        ICONS[name] = (fn, frames, frametime)
        return fn
    return deco


def frames(name: str) -> list[Image.Image]:
    fn, n, _ = ICONS[name]
    return [fn(i).render() if n > 1 else fn(0).render() for i in range(n)]


# ================================================================================================ shared marks
def locks(ic, part, area, step=5, seed=1, lift=True, period=None):
    """Fur: little curled locks (three pixels, a shade darker) with a lit pixel at each one's root, set on a staggered
    grid `step` apart, so the fur reads as fur without noise."""
    c = clusters(area, step=step, kinds=("fl", "fr"), seed=seed, jitter=1)
    ic.tone(part, c, -1)
    if lift:
        ic.tone(part, (c.shift(0, -1) | c.shift(1, -1)) - c, +1)


def grooves(ic, part, path, lit=True):
    """A cut line: dark, with a lit lip below-right of it (light from the top left)."""
    ic.set(part, path, 1)
    if lit:
        ic.tone(part, path.shift(1, 1) - path, +1)


# ================================================================================================ food and meat
def angler(raw: bool) -> Icon:
    ic = Icon("anglerfish")
    skin = ramp("#8e3a48", shift=1.3, spread=1.15) if raw else ramp("#965a2e", shift=1.2, spread=1.15)
    belly = ramp("#cc8a7c", shift=1.0) if raw else ramp("#c89a58", shift=1.0)
    fin = ramp("#6c2a3a", shift=1.2) if raw else ramp("#6a4022", shift=1.2)
    tooth = tones("#8a8070", "#b0a890", "#cfc8b0", "#e8e2cc", "#f8f4e6", "#ffffff")
    fin_l = ramp("#b0606a", shift=1.0) if raw else ramp("#b07c48", shift=1.0)
    maw_r = tones("#3a1622", "#4a1c2a", "#5a2434", "#6a2e40", "#7a3a4c", "#8a4858") if raw else \
        tones("#3a2216", "#4a2c1c", "#5a3622", "#6a402a", "#7a4c34", "#8a5a40")
    lure = tones("#1a6676", "#24879a", "#36b0c0", "#5cd6e0", "#a4f2f2", "#efffff") if raw else \
        tones("#6a5024", "#8a6a30", "#ae8a3e", "#cca854", "#e6c878", "#fff0c0")
    head = ellipse(12.5, 19.5, 10, 8.4, -35)
    trunk = stroke([(15, 15.5), (21, 10.5), (24.5, 7.5)], [6.4, 4.0, 2.3])
    tail = poly((22, 9.5), (22.5, 3), (26, 0.5), (27.5, 4.5), (31.5, 3.5), (30.5, 8.5), (26.5, 11.5))
    maw = stroke([(1.5, 22), (6, 24.5), (11, 25.5)], [1.4, 1.3, 0.9])
    jaw = ellipse(6.5, 26.5, 5.5, 3.2, 20)
    ic.part("tail", tail, fin, "slab", bevel=1.2)
    ic.part("dorsal", poly((13, 11), (15, 6.5), (18.5, 7), (19.5, 10)), fin, "slab", bevel=1.2)
    ic.part("body", head | trunk | jaw, skin, "dome", height=0.75)
    ic.part("belly", (ellipse(14.5, 23, 7.5, 3.6, -35) | ellipse(20, 15.5, 4.5, 2.0, -40)) & (head | trunk), belly,
            "dome", height=0.6, inner=None)
    ic.part("maw", maw, maw_r, "flat", inner=None)
    ic.part("teeth", pts((2, 21), (2, 22), (5, 22), (5, 23), (8, 24), (8, 25),
                         (1, 24), (4, 25), (4, 26), (7, 26), (7, 27), (10, 26)),
            tooth, "flat", inner=None, outline=False, range=(3, 3))
    ic.part("pec", poly((15, 21.5), (20.5, 22), (20, 26.5), (16, 25)), fin_l, "slab", bevel=1)
    ic.tone("pec", line([(16, 22), (19, 25)]), -1)
    ic.part("stalk", stroke([(12.5, 11.5), (11.5, 6), (9, 3.2), (6.5, 3.6)], [1.0, 1.0, 0.9, 0.8]), fin, "tube", z=-2)
    ic.part("lure", ellipse(5.0, 6.0, 2.9, 2.9), lure, "dome", lit_outline=2, z=5, height=1.2)
    ic.tone("body", clusters((head | trunk).shrink(2) - maw.grow(1), step=5, kinds=("h2", "L", "sq"), seed=3), -1)
    ic.tone("tail", line([(24, 8), (25, 3)]) | line([(26, 9), (29, 5)]), -1)
    ic.tone("dorsal", line([(16, 8), (16, 9)]), -1)
    if not raw:
        bars = line([(6, 13), (14, 21)], 2) | line([(12, 9), (21, 18)], 2)
        ic.set("body", bars - maw.mask, 1)
        ic.tone("belly", bars, -2)
    ic.paint(pts((11, 16), (12, 16), (11, 17), (12, 17)), "#2a1418" if raw else "#2a1a10")
    ic.paint(pts((11, 16)), "#f4ead2")
    ic.set("lure", ellipse(5.0, 6.0, 2.9, 2.9), 3)
    ic.set("lure", ellipse(4.2, 5.7, 1.9, 1.9), 4)
    ic.set("lure", ellipse(5.5, 7.2, 2.0, 1.4) - ellipse(4.2, 5.7, 1.9, 1.9), 2)
    ic.hi("lure", (3, 4), (4, 4), (3, 5))
    return ic


@icon("raw_anglerfish")
def raw_anglerfish(f):
    return angler(True)


@icon("cooked_anglerfish")
def cooked_anglerfish(f):
    return angler(False)


# ================================================================================================ the sample
FUR = dict(shift=1.5, spread=1.3)


@icon("polar_bear_fur")
def polar_bear_fur(f):
    ic = Icon("polar_bear_fur")
    fur = ramp("#dcd8cc", **FUR)
    skin = ramp("#4e505c")
    body = (ellipse(16, 17.5, 8.4, 10.2) | ellipse(16, 6.8, 4.4, 4.0)
            | stroke([(10, 11), (5.5, 8), (3, 4.5)], [3.2, 2.6, 2.1]) | stroke([(22, 11), (26.5, 8), (29, 4.5)], [3.2, 2.6, 2.1])
            | stroke([(10, 23), (5.5, 26), (3, 29.5)], [3.4, 2.8, 2.2]) | stroke([(22, 23), (26.5, 26), (29, 29.5)], [3.4, 2.8, 2.2])
            | ellipse(12.2, 3.6, 1.7, 1.7) | ellipse(19.8, 3.6, 1.7, 1.7)
            | stroke([(16, 27), (16, 30.5)], [2.0, 1.2]))
    body = body - pts((7, 13), (24, 13), (7, 21), (24, 21), (8, 17), (23, 17), (13, 28), (18, 28), (11, 8), (20, 8),
                      (1, 6), (30, 6), (2, 27), (29, 27))
    ic.part("pelt", body, fur, "slab", bevel=2.4, th=(-0.5, -0.12, 0.12))
    ic.part("claws", pts((2, 3), (4, 2), (27, 2), (29, 3), (2, 30), (4, 31), (27, 31), (29, 30)), skin, "flat",
            inner=None)
    ic.part("nose", rect(15, 8, 16, 9), skin, "flat", lit_outline=2)
    ic.part("eyes", pts((13, 6), (18, 6)), skin, "flat", range=(1, 1), outline=False)
    ic.part("ears", pts((12, 3), (19, 3)), fur, "flat", range=(1, 1), outline=False, inner=None)
    locks(ic, "pelt", body.shrink(2) - ellipse(16, 7, 3.5, 3), step=5, seed=5)
    return ic


@icon("fur_coat")
def fur_coat(f):
    ic = Icon("fur_coat")
    fur = ramp("#e0dcd0", **FUR)
    ruff = ramp("#cdc6b4", shift=1.4, spread=1.25)
    wood = ramp("#a8784a", shift=1.2)
    coat = poly((3, 5), (10, 3), (22, 3), (29, 5), (31.5, 18), (26.5, 19), (25, 12), (26.5, 30), (5.5, 30), (7, 12),
                (5.5, 19), (0.5, 18))
    coat = coat - ellipse(16, 1.8, 5, 4)
    ic.part("coat", coat, fur, "slab", bevel=2.6, th=(-0.5, -0.12, 0.12))
    collar = (ellipse(16, 3.2, 9.6, 6.6) - ellipse(16, 1.8, 5, 4)) - pts((9, 8), (13, 9), (19, 9), (23, 8))
    ic.part("collar", collar, ruff, "dome", height=0.9)
    cuffs = (poly((0.5, 15.5), (6.2, 15.5), (5.5, 19.5), (0.5, 19)) | poly((25.8, 15.5), (31.5, 15.5), (31.5, 19),
                                                                         (26.5, 19.5)))
    ic.part("cuffs", cuffs, ruff, "dome", height=0.8)
    hem = (poly((5.5, 26), (26.5, 26), (27, 30.5), (5, 30.5)) - pts((9, 30), (14, 30), (19, 30), (24, 30)))
    ic.part("hem", hem, ruff, "dome", height=0.8)
    # the front opening, with three wooden toggles on loops
    ic.set("coat", line([(16, 10), (16, 25)]), 1)
    ic.tone("coat", line([(17, 10), (17, 25)]), +1)
    for y in (12, 17, 22):
        ic.paint(rect(14, y, 18, y), wood[3]).paint(rect(14, y + 1, 18, y + 1), wood[1]).paint(pts((14, y)), wood[4])
    locks(ic, "coat", coat.shrink(1), step=5, seed=7)
    locks(ic, "collar", collar.shrink(1), step=3, seed=9, period=3)
    locks(ic, "cuffs", cuffs, step=3, seed=11, period=3)
    locks(ic, "hem", hem, step=3, seed=13, period=3)
    return ic


@icon("stew_of_eclipse")
def stew_of_eclipse(f):
    ic = Icon("stew_of_eclipse")
    wood = ramp("#8e5c30", shift=1.3, spread=1.15)
    stew = ramp("#5c2c7c", shift=0.8, spread=1.15)
    gold = tones("#8a4a14", "#b8701e", "#e09e2a", "#f6c840", "#ffe680", "#fffbe0")
    bowl = ellipse(16, 17.5, 14.8, 7.2) | poly((2, 18), (30, 18), (25, 27), (7, 27)) | ellipse(16, 25.2, 9, 3.8)
    ic.part("bowl", bowl, wood, "dome", height=0.6, th=(-0.4, -0.1, 0.12))
    rim_top = ellipse(16, 17.2, 13.6, 6.0)
    soup = ellipse(16, 17.4, 11.4, 4.6)
    ic.tone("bowl", rim_top - soup, +1)
    ic.part("stew", soup, stew, "flat", face=(0.2, 0.3), inner=0)
    ic.tone("stew", ellipse(13, 16, 6.5, 2.2) - ellipse(14, 17, 6.5, 2.2), +1)
    ic.tone("stew", ellipse(20, 19, 5, 1.6), -1)
    grain = line([(5, 22), (9, 24), (14, 25)]) | line([(18, 25), (23, 24), (27, 22)]) | line([(10, 27), (15, 28)])
    ic.tone("bowl", grain, -1)
    ring = ellipse(17, 17, 4.6, 3.0) - ellipse(17, 17, 2.6, 1.6)
    ic.part("corona", ring, gold, "flat", face=(-0.3, -0.3), inner=None, outline=False)
    ic.part("moon", ellipse(17, 17, 2.6, 1.6), stew, "flat", range=(1, 1), outline=False, inner=None)
    ic.part("chunk", ellipse(8.5, 17, 1.8, 1.2) | ellipse(24, 18.5, 1.6, 1.1) | ellipse(11.5, 20, 1.3, 1.0),
            ramp("#b68ce0", shift=0.8), "dome", inner=1, outline=False)
    ic.part("rays", pts((17, 13), (12, 17), (22, 17), (17, 21), (13, 14), (21, 14), (13, 20), (21, 20)), gold, "flat",
            inner=None, outline=False, range=(3, 3))
    ic.hi("corona", (14, 16), (15, 15))
    return ic


@icon("turtle_shell_shard")
def turtle_shell_shard(f):
    ic = Icon("turtle_shell_shard")
    shell = ramp("#4caa44", shift=1.1, spread=1.15)
    bone = ramp("#dccfa2", shift=1.0)
    out = poly((2, 13), (8, 5), (18, 2), (27.5, 5), (30.5, 13), (28, 18), (24, 21), (21, 25), (16, 27), (13, 30),
               (8, 26), (3, 22))
    top = poly((2, 13), (8, 5), (18, 2), (27.5, 5), (30.5, 12), (26, 15), (23, 19), (18, 21), (14, 25), (8, 22),
               (3, 20))
    ic.part("under", out, bone, "flat", face=(0.4, 0.5))
    ic.part("shell", top, shell, "dome", height=0.55, th=(-0.45, -0.12, 0.12))
    # three scutes: a whole one in the middle and its neighbours, each with a growth ring
    g = (line([(8, 11), (13, 7), (19, 8), (22, 13), (19, 17), (13, 17), (8, 11)]) |
         line([(13, 7), (12, 3)]) | line([(19, 8), (22, 4)]) | line([(22, 13), (29, 11)]) | line([(19, 17), (21, 20)]) |
         line([(13, 17), (11, 23)]) | line([(8, 11), (3, 14)]))
    grooves(ic, "shell", g)
    ic.tone("shell", line([(12, 10), (15, 9), (18, 10), (19, 13), (17, 15), (13, 15), (11, 12)]), +1)
    ic.tone("under", line([(8, 25), (13, 28)]) | line([(18, 24), (24, 20), (28, 16)]), -1)
    ic.hi("shell", (14, 9), (15, 9), (5, 10), (6, 9))
    return ic


def sea_glass(name, base):
    @icon(name)
    def fn(f):
        ic = Icon(name)
        g = ramp(base, shift=0.6, spread=1.25, sat=1.15)
        # a piece of bottle glass tumbled round by the sea: a rounded, slightly curved shard, frosted
        pebble = poly((3, 21), (6, 11), (13, 5), (23, 4), (29, 9), (29, 17), (23.5, 25), (12, 28.5), (5, 27))
        pebble = pebble - pts((6, 11), (13, 5), (23, 4), (28, 8), (29, 17), (23, 25), (12, 28), (5, 27), (3, 21), (5, 26),
                              (24, 4), (29, 9), (3, 20), (3, 19), (4, 26))
        ic.part("glass", pebble, g, "dome", height=0.55, clear=True, th=(-0.45, -0.12, 0.13), lit_outline=2)
        ic.set("glass", stroke([(8, 12), (14, 7.5)], 0.6), 5)
        ic.hi("glass", (7, 14), (7, 15), (17, 6), (18, 6))
        ic.paint(pts((9, 11), (10, 10)), "#ffffff")
        return ic
    return fn


sea_glass("aqua_sea_glass", "#76c6c4")


def book(name, cover, emblem, frame, metal=("#7a4a18", "#a8701e", "#d09a2a", "#ecc444", "#fbe484", "#fffbe0")):
    ic = Icon(name)
    cv = ramp(cover, shift=1.1, spread=1.1)
    page = tones("#8a8478", "#b0a892", "#d4ccb4", "#ece6d0", "#faf6e8", "#ffffff")
    top = poly((1, 13), (15, 4), (31, 12), (17, 22))
    pages = poly((1, 13), (17, 22), (31, 12), (31, 16), (17, 26), (2, 17))
    back = poly((1, 13), (17, 22), (31, 12), (31, 18), (17, 28.5), (1, 18.5))
    ic.part("back", back, cv, "flat", face=(0.1, 0.4))
    ic.part("pages", pages - top, page, "flat", face=(0.2, 0.3))
    ic.part("cover", top, cv, "slab", bevel=1.5)
    ic.part("spine", stroke([(1.6, 13), (1.6, 18)], 1.6), cv, "tube")
    ic.tone("pages", line([(4, 16), (16, 23)]) | line([(18, 23), (30, 15)]), -1)
    # a raised border round the cover
    frame_ = poly((4, 13), (15, 6), (28, 12), (17, 19.5)).edge()
    ic.tone("cover", frame_, -1)
    ic.tone("cover", frame_.shift(0, 1) - frame_, +1)
    m = tones(*metal)
    ic.part("corners", (poly((13, 5.2), (15, 4), (17.4, 5.2), (15, 6.6)) | poly((27.5, 10.4), (31, 12), (31, 13.8), (28.5, 12.4)) |
                        poly((15, 21), (17, 22), (17, 24), (14.6, 22.5))), m, "flat", inner=1)
    pulse = [0, 1, 2, 3, 3, 2, 1, 0][frame % 8]
    e = ramp(emblem, shift=0.6, light=0.035 * pulse - 0.02)
    hexa = poly((11.5, 12.8), (13.5, 10.2), (18.5, 10.2), (20.5, 12.8), (18.5, 15.4), (13.5, 15.4))
    ic.part("sigil", hexa - hexa.shrink(1), e, "flat", inner=None, outline=False, range=(3, 3))
    ic.part("eye", rect(15, 12, 17, 13), e, "flat", inner=None, outline=False, range=(4, 4))
    if pulse >= 2:
        ic.hi("eye", (16, 12))
    return ic


@icon("hexed_book_lesser", frames=8, frametime=3)
def hexed_book_lesser(f):
    return book("hexed_book_lesser", "#3a60b4", "#64d2ea", f)


@icon("wither_bone")
def wither_bone(f):
    ic = Icon("wither_bone")
    b = ramp("#5a5a64", shift=0.8, spread=1.1, light=0.02)
    soul = tones("#1a6a78", "#2a9aa8", "#3ecad2", "#70e8ea", "#b2fbf8", "#f2ffff")
    shaft = stroke([(7, 25), (25, 7)], [2.2, 2.2])
    ends = (ellipse(4.4, 24.2, 3.0, 3.0) | ellipse(7.8, 27.6, 3.0, 3.0) | ellipse(24.2, 4.4, 3.0, 3.0) |
            ellipse(27.6, 7.8, 3.0, 3.0))
    ic.part("knobs", ends, b, "dome", height=1.1)
    ic.part("shaft", shaft, b, "tube", z=1, inner=None)
    ic.tone("shaft", line([(12, 21), (14, 19)]) | line([(20, 13), (21, 12)]), -1)
    crack = line([(10, 20), (12, 18), (13, 18), (15, 16)]) | line([(18, 13), (20, 11)])
    ic.part("crack", crack, soul, "flat", outline=False, inner=None, range=(3, 3))
    ic.paint(pts((13, 17), (19, 12)), soul[4])
    return ic


# ================================================================================================ the cold
ICE = dict(shift=0.5, spread=1.25)


def bands(path, radii, ts, width=1):
    """Lines across a tube (rings, ridges) at fractions `ts` along `path`."""
    import math as _m
    seg = [(_m.dist(a, b)) for a, b in zip(path, path[1:])]
    total = sum(seg)
    out = empty()
    for t in ts:
        d = t * total
        k = 0
        while k < len(seg) - 1 and d > seg[k]:
            d -= seg[k]
            k += 1
        (x1, y1), (x2, y2) = path[k], path[k + 1]
        u = d / seg[k]
        x, y = x1 + u * (x2 - x1), y1 + u * (y2 - y1)
        r = radii[k] + u * (radii[k + 1] - radii[k])
        nx, ny = -(y2 - y1) / seg[k], (x2 - x1) / seg[k]
        out = out | line([(round(x - nx * (r + 1)), round(y - ny * (r + 1))), (round(x + nx * (r + 1)), round(y + ny * (r + 1)))], width)
    return out


@icon("fur_hood")
def fur_hood(f):
    ic = Icon("fur_hood")
    fur = ramp("#e0dcd0", **FUR)
    ruff = ramp("#cdc6b4", shift=1.4, spread=1.25)
    inside = tones("#3a3044", "#3a3044", "#443a50", "#50465e", "#5c526c", "#685e78")
    hood = (ellipse(16, 13.5, 11.5, 11) | poly((12.5, 4), (16, 1), (19.5, 4)) |
            poly((5, 15), (27, 15), (29.5, 27), (27, 30), (5, 30), (2.5, 27)))
    hood = hood - pts((2, 27), (29, 27), (3, 29), (28, 29))
    ic.part("hood", hood, fur, "dome", height=0.55, th=(-0.45, -0.12, 0.12))
    face = ellipse(16, 16.5, 6.2, 7.2)
    ic.part("inside", face, inside, "flat", face=(0.5, 0.6), inner=None)
    # deep in the hood: darkest under the brim, the far (lower right) lining catching a little light
    ic.set("inside", face & half_plane(9, 12.5, 23, 12.5), 1)
    ic.tone("inside", ellipse(18, 20.5, 3.6, 3.4), +1)
    ring = (ellipse(16, 16.5, 9.4, 10.4) - face) - pts((7, 10), (10, 7), (16, 6), (22, 7), (25, 10), (7, 23), (25, 23),
                                                       (10, 26), (22, 26), (16, 27))
    ic.part("ruff", ring, ruff, "dome", height=0.9)
    ic.set("hood", line([(16, 2), (16, 5)]), 2)
    ic.tone("hood", line([(17, 2), (17, 5)]), +1)
    ic.tone("hood", line([(5, 24), (9, 28)]) | line([(26, 24), (22, 28)]), -1)
    locks(ic, "hood", hood.shrink(1) - ring.grow(1), seed=21)
    locks(ic, "ruff", ring.shrink(1), step=3, seed=23, period=3)
    return ic


@icon("fur_leggings")
def fur_leggings(f):
    ic = Icon("fur_leggings")
    fur = ramp("#e0dcd0", **FUR)
    ruff = ramp("#cdc6b4", shift=1.4, spread=1.25)
    leather = ramp("#8e5e38", shift=1.2)
    legs = poly((5, 3), (27, 3), (28, 30), (19, 30), (16.5, 12), (15.5, 12), (13, 30), (4, 30))
    ic.part("legs", legs, fur, "slab", bevel=2.6, th=(-0.5, -0.12, 0.12))
    ic.part("belt", rect(5, 3, 27, 6), leather, "slab", bevel=1)
    ic.tone("belt", rect(6, 4, 26, 4), +1)
    ic.paint(rect(14, 3, 18, 6) - rect(15, 4, 17, 5), "#e0b040").paint(pts((14, 3), (15, 3)), "#fbe48a")
    cuffs = (poly((4, 25), (13.7, 25), (13, 30), (4, 30)) | poly((18.3, 25), (28, 25), (28, 30), (19, 30)))
    cuffs = cuffs - pts((6, 30), (10, 30), (21, 30), (25, 30))
    ic.part("cuffs", cuffs, ruff, "dome", height=0.8)
    ic.tone("legs", line([(10, 8), (10, 22)]) | line([(22, 8), (22, 22)]), -1)
    locks(ic, "legs", legs.shrink(1) - rect(0, 0, 31, 7), step=5, seed=25)
    locks(ic, "cuffs", cuffs, step=3, seed=27, period=3)
    return ic


@icon("fur_boots")
def fur_boots(f):
    ic = Icon("fur_boots")
    fur = ramp("#e0dcd0", **FUR)
    ruff = ramp("#cdc6b4", shift=1.4, spread=1.25)
    sole = ramp("#6e4a34", shift=1.2)
    boot = poly((3, 10), (12, 10), (12.5, 23), (15, 24), (15, 29), (2, 29))
    boots = boot | boot.shift(16, 0)
    ic.part("boots", boots, fur, "slab", bevel=2.2, th=(-0.5, -0.12, 0.12))
    cuff = (rect(2, 8, 13, 13) | rect(18, 8, 29, 13)) - pts((2, 8), (13, 8), (18, 8), (29, 8), (5, 13), (9, 13),
                                                          (21, 13), (25, 13))
    ic.part("cuffs", cuff, ruff, "dome", height=0.8)
    ic.part("soles", (rect(2, 28, 15, 29) | rect(18, 28, 31, 29)), sole, "slab", bevel=1)
    locks(ic, "boots", boots.shrink(1) - rect(0, 26, 31, 31), step=5, seed=29)
    locks(ic, "cuffs", cuff, step=3, seed=31, period=3)
    return ic


@icon("frost_crystal")
def frost_crystal(f):
    ic = Icon("frost_crystal")
    ice = ramp("#8cc8ee", **ICE)
    deep = ramp("#5c9ad8", **ICE)
    snow = tones("#8a9cb4", "#b4c4d8", "#d4e0ee", "#eaf2fa", "#f8fcff", "#ffffff")

    def crystal(x0, x1, base, top, tip):
        """A hexagonal prism standing up: lit left face, darker right face, a pointed tip."""
        mid = (x0 + x1) / 2
        body = poly((x0, base), (x0, top), (mid, tip), (x1, top), (x1, base))
        left = poly((x0, base), (x0, top), (mid, tip), (mid + 0.5, top + 1), (mid + 0.5, base))
        return body, left

    shapes = [(11, 21, 30, 9, 1.5), (3, 11, 30, 16, 9.5), (20.5, 28.5, 30, 14, 7.5), (7, 13, 30, 22, 18),
              (19, 25, 30, 22, 18.5)]
    for k, (x0, x1, b, t, tip) in enumerate(shapes):
        body, left = crystal(x0, x1, b, t, tip)
        r = ice if k in (0, 3) else deep
        ic.part(f"c{k}", body, r, "flat", facets=[(body, 2), (left, 4), (line([((x0 + x1) / 2 + 0.5, t + 1), ((x0 + x1) / 2 + 0.5, b)]), 3)])
    ic.part("snow", ellipse(16, 29, 14, 3.2) | ellipse(8, 28.5, 5, 2.2) | ellipse(25, 28.5, 5, 2.2), snow, "dome",
            height=0.6)
    ic.hi("c0", (13, 6), (13, 7), (14, 5))
    ic.hi("c1", (5, 13), (5, 14))
    ic.hi("c2", (22, 11), (22, 12))
    return ic


@icon("icicle")
def icicle(f):
    ic = Icon("icicle")
    ice = ramp("#94ccf0", **ICE)
    snow = tones("#8a9cb4", "#b4c4d8", "#d4e0ee", "#eaf2fa", "#f8fcff", "#ffffff")
    main = poly((8, 2), (24, 2), (22, 9), (18.5, 20), (16.5, 30.5), (14.5, 20), (11, 10))
    side = poly((21.5, 6), (26, 5), (24.5, 12), (23, 18), (21, 12))
    small = poly((6, 5), (11, 5), (10, 12), (8, 17), (7, 11))
    lit = poly((8, 2), (16, 2), (16, 30), (14.5, 20), (11, 10))
    for n, sh in (("side", side), ("small", small)):
        ic.part(n, sh, ramp("#78b2e2", **ICE), "flat", facets=[(sh, 2), (sh & half_plane(0, 0, 0.0001, 32), 3)])
    ic.part("main", main, ice, "flat", facets=[(main, 2), (lit & main, 4), (line([(16, 4), (16, 26)]), 3)], z=2)
    ic.part("cap", ellipse(16, 2.5, 11.5, 2.6) | ellipse(9, 4, 4, 2) | ellipse(23, 4, 4.5, 2), snow, "dome",
            height=0.6, z=3)
    ic.hi("main", (12, 7), (13, 8), (13, 9), (14, 12), (14, 13))
    ic.paint(pts((16, 31)), ice[3])
    return ic


@icon("icebreaker_horn")
def icebreaker_horn(f):
    ic = Icon("icebreaker_horn")
    horn = ramp("#b4c6d4", shift=0.8, spread=1.25)
    hollow = tones("#26304a", "#28324c", "#2e3a56", "#344262", "#3c4c6e", "#465a7e")
    band = tones("#5a3a18", "#86561e", "#b0802c", "#d8a840", "#f2d06a", "#fff4c0")
    # a ridged ice-blue horn curling up from its wide mouth (lower left) to a fine tip, bound in gold near the mouth
    path = [(9, 27), (6, 18), (8.5, 10), (14.5, 5), (22, 4.5), (27, 8.5), (28, 14.5), (25.5, 19)]
    radii = [5.2, 4.6, 4.0, 3.3, 2.6, 1.9, 1.2, 0.6]
    tube = stroke(path, radii)
    ic.part("horn", tube, horn, "tube", round=1.0)
    rings = bands(path, radii, [0.26, 0.34, 0.42, 0.50, 0.58, 0.66, 0.74])
    ic.set("horn", rings, 2)
    ic.tone("horn", rings.shift(1, 0) - rings, +1)
    ic.part("band", tube & bands(path, radii, [0.13], width=3), band, "tube", z=3)
    # the open mouth, seen end-on: a pale rim around the dark hollow
    ic.part("mouth", ellipse(9.0, 27.0, 5.6, 3.6, -20), horn, "flat", face=(-0.3, -0.5), z=4, range=(3, 4))
    ic.part("hollow", ellipse(9.4, 27.4, 3.8, 2.2, -20), hollow, "flat", face=(0.4, 0.4), z=5, outline=False, inner=None)
    ic.hi("horn", (3, 17), (3, 18), (5, 11), (6, 10))
    ic.hi("band", (4, 22), (5, 22))
    return ic


@icon("mauler_fang")
def mauler_fang(f):
    ic = Icon("mauler_fang")
    ivory = ramp("#e6dcc0", shift=1.2, spread=1.2)
    root = ramp("#a87c5c", shift=1.2)
    path = [(24, 5), (21, 11), (16, 18.5), (10, 24.5), (4, 28.5)]
    radii = [4.6, 4.4, 3.6, 2.2, 0.6]
    fang = stroke(path, radii)
    ic.part("fang", fang, ivory, "tube", round=1.0)
    ic.part("root", stroke(path[:2], [4.8, 4.5]) & ~half_plane(32, 10.5, 14, 4.5) |
            (stroke([(24, 5), (26.5, 2.5)], [4.0, 3.0])), root, "tube", z=-1)
    ic.tone("fang", line([(19, 12), (13, 19)]), +1)
    ic.tone("fang", line([(23, 15), (16, 22)]), -1)
    ic.hi("fang", (17, 11), (16, 12), (12, 18))
    return ic


@icon("cobble_ball")
def cobble_ball(f):
    ic = Icon("cobble_ball")
    stone = ramp("#8c8c90", shift=0.6, spread=1.2)
    moss = ramp("#6a8a3e", shift=1.0)
    ball = ellipse(16, 16.5, 13.2, 13.2)
    ic.part("ball", ball, stone, "dome", height=0.8, th=(-0.42, -0.12, 0.13))
    cracks = (line([(4, 12), (9, 10), (12, 5)]) | line([(9, 10), (11, 16), (7, 21), (4, 22)]) |
              line([(11, 16), (18, 15), (21, 9), (19, 4)]) | line([(21, 9), (28, 11)]) | line([(18, 15), (21, 21), (27, 22)]) |
              line([(21, 21), (17, 27), (18, 29)]) | line([(7, 21), (11, 25), (17, 27)]) | line([(11, 25), (10, 29)]))
    grooves(ic, "ball", cracks)
    ic.part("moss", (ellipse(24, 25, 3, 2) | ellipse(7, 26, 2, 1.5)) & ball.shrink(1), moss, "flat", inner=1, outline=False)
    ic.hi("ball", (10, 7), (11, 7))
    return ic


@icon("heavy_shears")
def heavy_shears(f):
    ic = Icon("heavy_shears")
    iron = ramp("#b8bcc4", shift=0.5, spread=1.3)
    wood = ramp("#8e5c34", shift=1.2, spread=1.15)
    bolt = tones("#6a4416", "#94621e", "#c08a2a", "#e2b040", "#f8d878", "#fff6d0")
    # two broad blades, opened a little, crossing at the bolt
    a = poly((12.5, 16.5), (25, 2.5), (29, 1.5), (28, 5), (16.5, 19.5))
    b = poly((13, 18), (27.5, 8.5), (31, 10), (29, 12.5), (17, 21))
    ic.part("blade_b", b, iron, "flat", facets=[(b, 2), (poly((13, 18), (27.5, 8.5), (31, 10), (15, 19.5)), 3)])
    ic.part("blade_a", a, iron, "flat", facets=[(a, 3), (poly((12.5, 16.5), (25, 2.5), (28, 2), (14.5, 17.5)), 4)])
    # the grips: two wooden handles with loops, splayed apart
    ga = stroke([(13, 17), (8, 18.5), (3, 21)], [2.0, 2.4, 2.6])
    gb = stroke([(15, 19.5), (12, 24.5), (9, 29.5)], [2.0, 2.4, 2.6])
    ic.part("grip_b", gb, wood, "tube", z=-1)
    ic.part("grip_a", ga, wood, "tube")
    ic.tone("grip_a", bands([(13, 17), (8, 18.5), (3, 21)], [2.0, 2.4, 2.6], [0.5]), -1)
    ic.tone("grip_b", bands([(15, 19.5), (12, 24.5), (9, 29.5)], [2.0, 2.4, 2.6], [0.5]), -1)
    ic.part("bolt", ellipse(14.5, 18.2, 2.0, 2.0), bolt, "dome", lit_outline=2, height=1.2)
    ic.hi("blade_a", (25, 3), (24, 4), (23, 5), (26, 2))
    ic.hi("bolt", (14, 17))
    return ic


@icon("amber_shard")
def amber_shard(f):
    ic = Icon("amber_shard")
    amber = tones("#7a3006", "#a8480a", "#d47014", "#f09a26", "#fdc85a", "#fff2b8")
    # a glossy drop of amber, pointed where it broke off (top right)
    drop = stroke([(12, 20), (19, 12.5), (24.5, 6.5)], [9.2, 7.6, 4.2])
    drop = drop - pts((27, 4), (28, 5), (26, 3))
    ic.part("amber", drop, amber, "dome", height=0.6, clear=True, th=(-0.45, -0.12, 0.14))
    ic.part("bug", pts((12, 17), (13, 17), (13, 18), (14, 18), (14, 19), (11, 16), (15, 18), (12, 19), (13, 16),
                       (11, 18)),
            tones("#3a1606", "#56240a", "#6a2e0c", "#7a3812", "#8a461c", "#9a5626"), "flat", outline=False, inner=None,
            range=(1, 1))
    ic.paint(pts((19, 19), (9, 24)), amber[5])
    ic.hi("amber", (6, 14), (7, 13), (7, 12), (8, 11), (9, 10), (6, 15), (20, 7))
    ic.paint(pts((7, 12), (8, 11)), "#ffffff")
    return ic


@icon("amberwood_bloom")
def amberwood_bloom(f):
    ic = Icon("amberwood_bloom")
    bark = ramp("#7a5232", shift=1.2)
    leaf = ramp("#d88a2a", shift=1.2, spread=1.1)
    petal = tones("#a08a7a", "#c8b4a0", "#e4d4c2", "#f6ece0", "#fffaf2", "#ffffff")
    stem = stroke([(16, 31), (15.5, 22), (16.5, 14), (16, 8)], [1.6, 1.5, 1.2, 1.0])
    br1 = stroke([(15.5, 20), (11, 16), (8, 15)], [1.2, 1.0, 0.8])
    br2 = stroke([(16.5, 16), (21, 12), (24, 11)], [1.2, 1.0, 0.8])
    ic.part("stem", stem | br1 | br2, bark, "tube")
    leaves = (ellipse(7, 13, 3.6, 2.2, -30) | ellipse(25, 9, 3.6, 2.2, 30) | ellipse(12, 21, 3.2, 1.9, 25) |
              ellipse(21, 19, 3.2, 1.9, -25) | ellipse(16, 5.5, 2.6, 3.4))
    ic.part("leaves", leaves, leaf, "dome", height=0.8, z=-1)
    ic.tone("leaves", line([(5, 14), (9, 12)]) | line([(23, 8), (27, 10)]) | line([(16, 3), (16, 7)]), -1)
    for cx, cy in ((10, 8), (21, 4), (26, 15), (6, 20), (23, 24)):
        bloom = ellipse(cx, cy, 2.6, 2.6) - pts((cx - 2, cy - 2), (cx + 1, cy - 2), (cx - 2, cy + 1), (cx + 1, cy + 1))
        ic.part(f"b{cx}", bloom, petal, "dome", height=0.7, z=4)
        ic.paint(pts((cx, cy)), "#e8a030").paint(pts((cx - 1, cy)), "#fbe080")
    return ic


# ================================================================================================ the End
OBSIDIAN = tones("#3e2c62", "#1c1230", "#281a44", "#36265c", "#58408a", "#d2bcff")
VIOLET = tones("#5a2a8a", "#7a3cb4", "#9c56d8", "#c07cf0", "#e2b0ff", "#fbeeff")
GOLD = tones("#7a4a14", "#a8701c", "#d09a2a", "#ecc444", "#fbe484", "#fffbe0")
END_STONE = ramp("#e4e2a8", shift=0.8, spread=1.15)


@icon("obsidian_shard")
def obsidian_shard(f):
    ic = Icon("obsidian_shard")
    # a knapped blade of volcanic glass: dark facets, edges catching violet light (like vanilla's dark shards, the
    # rim is lighter than the glass inside)
    shard = poly((2.5, 30), (5, 19), (13, 10), (29.5, 2), (26, 12.5), (16, 22.5))
    facets = [(shard, 1), (poly((2.5, 30), (5, 19), (13, 10), (29.5, 2), (17, 12.5), (9, 20)), 4),
              (poly((29.5, 2), (26, 12.5), (16, 22.5), (2.5, 30), (9, 20), (17, 12.5)), 2)]
    ic.part("shard", shard, OBSIDIAN, "flat", facets=facets)
    ic.set("shard", line([(3, 29), (9, 20), (17, 12), (28, 3)]), 5)
    ic.set("shard", line([(15, 21), (25, 11)]), 1)
    ic.tone("shard", line([(6, 19), (8, 22)]) | line([(10, 14), (12, 17)]) | line([(16, 9), (18, 12)]), -1)
    ic.hi("shard", (28, 2), (27, 3), (8, 21), (9, 20))
    ic.paint(pts((29, 2)), "#ffffff")
    return ic


@icon("void_rod")
def void_rod(f):
    ic = Icon("void_rod")
    rod = ramp("#4a2c78", shift=0.8, spread=1.2)
    glow = tones("#7a3cb4", "#a45ae0", "#c882f6", "#e2b0ff", "#f4dcff", "#ffffff")
    path = [(4.5, 27.5), (27.5, 4.5)]
    ic.part("rod", stroke(path, [2.6, 2.6]), rod, "tube", round=1.0)
    # a spiral of void light round it
    spiral = empty()
    for k in range(6):
        t = 0.12 + k * 0.15
        x, y = 4.5 + 23 * t, 27.5 - 23 * t
        spiral = spiral | line([(round(x - 2), round(y - 1)), (round(x + 1), round(y + 2))])
    ic.part("spiral", spiral & stroke(path, [2.6, 2.6]).shrink(1), glow, "flat", outline=False, inner=None, range=(2, 2))
    for n, (cx, cy) in (("cap_a", (4, 28)), ("cap_b", (28, 4))):
        ic.part(n, ellipse(cx, cy, 3.4, 3.4), END_STONE, "dome", height=1.0, z=3)
    ic.hi("rod", (13, 16), (16, 13), (19, 10))
    return ic


@icon("enderfly_wing")
def enderfly_wing(f):
    ic = Icon("enderfly_wing")
    mem = ramp("#b4a2e4", shift=0.5, spread=1.1)
    vein = tones("#3a285e", "#4a3676", "#5a448c", "#6a52a0", "#7c64b4", "#9884c8")
    spot = tones("#8a2a6a", "#b43a8a", "#dc5aac", "#f284c8", "#fcb4e2", "#ffe6f6")
    # a long insect wing, narrow at the root (bottom left), round at the tip
    wing = stroke([(3.5, 28.5), (9, 20.5), (16, 12.5), (22, 7.5), (25.5, 5.5)], [1.4, 4.6, 6.2, 5.6, 3.6])
    ic.part("wing", wing, mem, "dome", height=0.35, clear=True, th=(-0.45, -0.12, 0.13), lit_outline=1)
    # the leading edge is a thick dark vein, the rest a net of thin ones
    lead = stroke([(3.5, 28.5), (10, 19), (17, 9.5), (23, 4)], [1.1, 1.1, 1.0, 0.9])
    ic.part("lead", lead, vein, "tube", inner=None, z=2)
    net = (line([(6, 25), (12, 20), (19, 13), (26, 7)]) | line([(9, 24), (16, 19), (22, 14), (27, 10)]) |
           line([(12, 16), (13, 21)]) | line([(16, 12), (18, 17)]) | line([(20, 9), (23, 13)]) | line([(24, 6), (27, 9)]))
    ic.paint(net & wing.shrink(1) - lead, vein[2])
    ic.part("spot", ellipse(22.5, 9.5, 2.0, 1.8), spot, "dome", outline=False, inner=None, z=3)
    ic.hi("wing", (15, 17), (16, 16), (21, 12))
    return ic


@icon("monolith_eye")
def monolith_eye(f):
    ic = Icon("monolith_eye")
    stone = OBSIDIAN
    iris = tones("#5a1e8a", "#7a2cb4", "#a044dc", "#c872f4", "#e8b0ff", "#ffffff")
    orb = ellipse(16, 16, 13, 13)
    ic.part("orb", orb, stone, "dome", height=0.9, th=(-0.42, -0.12, 0.13))
    ic.part("iris", ellipse(16, 16, 8.4, 8.4), iris, "dome", height=0.5, clear=True, inner=0)
    ic.tone("iris", (ellipse(16, 16, 6.4, 6.4) - ellipse(16, 16, 5.2, 5.2)), -1)
    ic.part("pupil", ellipse(16, 16, 1.6, 5.2), tones("#1e0c34", "#2a1244", "#2a1244", "#2a1244", "#2a1244", "#2a1244"),
            "flat", outline=False, inner=None, range=(1, 1))
    ic.paint(pts((16, 13), (16, 14)), "#e8b0ff")
    ic.hi("orb", (8, 7), (9, 6), (7, 8))
    ic.hi("iris", (12, 11), (13, 11), (12, 12))
    return ic


@icon("monolith_crest")
def monolith_crest(f):
    ic = Icon("monolith_crest")
    frame = poly((16, 1), (30.5, 16), (16, 31), (1.5, 16))
    inner = poly((16, 5.5), (26, 16), (16, 26.5), (6, 16))
    ic.part("frame", frame, GOLD, "flat",
            facets=[(frame, 3), (poly((16, 1), (1.5, 16), (6, 16), (16, 5.5)), 4), (poly((30.5, 16), (16, 31), (16, 26.5), (26, 16)), 2)])
    ic.part("plate", inner, OBSIDIAN, "flat",
            facets=[(inner, 2), (poly((16, 5.5), (6, 16), (16, 16)), 3), (poly((26, 16), (16, 26.5), (16, 16)), 1)])
    gem = poly((16, 10), (21.5, 16), (16, 22), (10.5, 16))
    ic.part("gem", gem, VIOLET, "flat",
            facets=[(gem, 3), (poly((16, 10), (10.5, 16), (16, 16)), 4), (poly((21.5, 16), (16, 22), (16, 16)), 2),
                    (poly((16, 10), (21.5, 16), (16, 16)), 3)])
    ic.part("studs", pts((16, 3), (28, 16), (16, 28), (4, 16)), GOLD, "flat", outline=False, inner=None, range=(1, 1))
    ic.hi("gem", (14, 13), (15, 12))
    ic.hi("frame", (9, 8), (10, 7))
    return ic


@icon("monolith_plate")
def monolith_plate(f):
    ic = Icon("monolith_plate")
    plate = poly((3, 9), (16, 4), (29, 9), (28, 22), (16, 28.5), (4, 22))
    ic.part("plate", plate, OBSIDIAN, "slab", bevel=2.2, th=(-0.45, -0.12, 0.12))
    ic.tone("plate", poly((5, 10), (16, 6), (16, 26), (6, 21)), +1)
    rim = plate - plate.shrink(2)
    ic.part("rim", rim & (half_plane(0, 23, 32, 23) | ~half_plane(0, 8, 32, 8)), GOLD, "flat", face=(0, -0.2), inner=None)
    rune = line([(16, 9), (16, 23)]) | line([(11, 13), (16, 16), (21, 13)]) | line([(11, 19), (16, 22)]) | line([(21, 19), (16, 22)])
    ic.part("rune", rune, VIOLET, "flat", outline=False, inner=None, range=(3, 3))
    ic.paint(pts((16, 15), (16, 16)), VIOLET[5])
    for x, y in ((7, 11), (25, 11), (7, 20), (25, 20)):
        ic.paint(pts((x, y)), GOLD[4]).paint(pts((x + 1, y + 1)), GOLD[1]).paint(pts((x + 1, y), (x, y + 1)), GOLD[3])
    return ic


@icon("end_bulb")
def end_bulb(f):
    ic = Icon("end_bulb")
    skin = ramp("#b07ad8", shift=0.8, spread=1.2)
    stem = ramp("#6a8a4a", shift=1.0)
    bulb = ellipse(16, 19.5, 11.5, 10.2) | poly((12, 11), (16, 6.5), (20, 11))
    ic.part("bulb", bulb, skin, "dome", height=0.8, th=(-0.42, -0.12, 0.13))
    # the bulb's lobes: soft grooves curving round it
    ic.tone("bulb", line([(16, 10), (15, 14), (15, 22), (16, 29)]) | line([(11, 11), (8, 16), (8, 23), (10, 27)]) |
            line([(21, 11), (24, 16), (24, 23), (22, 27)]), -1)
    ic.part("sprout", stroke([(16, 8), (16.5, 4), (19, 1.5)], [1.0, 0.9, 0.7]), stem, "tube", z=-1)
    ic.part("leaf", ellipse(21.5, 3.5, 3.0, 1.6, -25), stem, "dome", z=-1)
    glow = tones("#8ac8a0", "#a6e6c0", "#c0f6d4", "#dcffe8", "#f0fff6", "#ffffff")
    ic.part("dots", pts((11, 16), (12, 16), (20, 20), (20, 21), (13, 24), (19, 14)), glow, "flat", outline=False,
            inner=None, range=(3, 3))
    ic.hi("bulb", (10, 13), (9, 14), (11, 12))
    return ic


@icon("end_pollen")
def end_pollen(f):
    ic = Icon("end_pollen")
    pollen = tones("#8a4e0e", "#b8781a", "#e0a82a", "#f6d04a", "#fff08a", "#ffffe0")
    # a little heap of round pollen grains, stacked, each lit at its upper left; a few drifting up, glinting violet
    rows = [(27, [5.5, 9.5, 13.5, 17.5, 21.5, 25.5]), (23.5, [7.5, 11.5, 15.5, 19.5, 23.5]),
            (20, [9.5, 13.5, 17.5, 21.5]), (16.5, [11.5, 15.5, 19.5]), (13, [13.5, 17.5])]
    k = 0
    for y, xs in rows:
        for x in xs:
            ic.part(f"g{k}", ellipse(x + (0.5 if k % 3 == 1 else 0), y, 2.4, 2.2), pollen, "dome", height=1.0, inner=1,
                    th=(-0.4, -0.1, 0.16))
            k += 1
    for x, y in ((6, 10), (24, 7), (11, 5), (27, 14)):
        ic.part(f"d{x}", rect(x, y, x + 1, y + 1), pollen, "flat", range=(4, 4), lit_outline=None, inner=None)
    ic.paint(pts((12, 22), (21, 25), (17, 15)), "#d6a8ff")
    return ic


# ================================================================================================ the ocean
PRISMARINE = ramp("#5ea898", shift=0.8, spread=1.2)
NACRE = tones("#8a7c84", "#b4a8b0", "#d6ccd2", "#ece4e6", "#faf4f2", "#ffffff")
SHELL_OUT = ramp("#8a7a68", shift=1.2, spread=1.2)


@icon("elder_guardian_eye")
def elder_guardian_eye(f):
    ic = Icon("elder_guardian_eye")
    # the elder's own eye: a pale cream-grey square eye with ridged lids, an orange-red iris band and a dark
    # rectangular pupil, set in a chunk of prismarine
    ic.part("stone", poly((2, 8), (8, 2.5), (24, 2), (30, 8), (30.5, 24), (24, 30), (8, 30.5), (2, 24.5)), PRISMARINE,
            "slab", bevel=2.5)
    ic.tone("stone", clusters(rect(0, 0, 31, 31), step=6, kinds=("L", "h2", "J"), seed=51, jitter=1), -1)
    eye = ramp("#d6d0c0", shift=1.0, spread=1.2)
    ic.part("eye", rect(6, 7, 25, 24) - pts((6, 7), (25, 7), (6, 24), (25, 24)), eye, "slab", bevel=2.2)
    ridges = rect(8, 9, 23, 9) | rect(8, 22, 23, 22)
    ic.set("eye", ridges, 2)
    ic.tone("eye", ridges.shift(0, 1), +1)
    iris = tones("#6e1c10", "#9a2a14", "#c8441c", "#e8682a", "#f89848", "#ffd090")
    ic.part("iris", rect(9, 12, 22, 19), iris, "slab", bevel=1.5, inner=0)
    ic.part("pupil", rect(14, 12, 17, 19), tones("#3a1420", "#241018", "#2e141e", "#381a26", "#4a2432", "#5a2e3c"),
            "flat", inner=None, range=(1, 1))
    ic.hi("eye", (8, 8), (9, 8))
    ic.hi("iris", (10, 13), (11, 13))
    ic.paint(pts((15, 13)), "#a04a4a")
    return ic


@icon("guardian_scale")
def guardian_scale(f):
    ic = Icon("guardian_scale")
    plate = poly((3.5, 8), (16, 3), (28.5, 8), (27.5, 17), (22, 25), (16, 29.5), (10, 25), (4.5, 17))
    ic.part("scale", plate, PRISMARINE, "dome", height=0.55, th=(-0.45, -0.12, 0.13))
    # growth ridges: nested chevrons, dark with a lit lip under each
    for k in range(3):
        y = 11 + k * 5
        r = line([(6 + k * 2, y - 2), (16, y + 4), (26 - k * 2, y - 2)])
        ic.set("scale", r, 1)
        ic.tone("scale", r.shift(0, 1) - r, +1)
    # the guardian's orange spine stub at its root
    spine = tones("#7a3a14", "#a85a1c", "#d07a26", "#ec9c3a", "#fcc46a", "#fff0c0")
    ic.part("spine", poly((13, 6), (16, 1), (19, 6), (16, 8.5)), spine, "flat",
            facets=[(poly((13, 6), (16, 1), (16, 8.5)), 4), (poly((16, 1), (19, 6), (16, 8.5)), 2)])
    ic.hi("scale", (6, 9), (7, 9), (8, 8))
    return ic


TURTLE = ramp("#4cae46", shift=1.0, spread=1.2)
TURTLE_RIM = ramp("#d4c896", shift=1.0, spread=1.1)


def scutes(ic, part, area, cell=7, seed=0):
    """Turtle scutes: a honeycomb of plates, grooves dark with a lit lip, each plate lit at its upper left."""
    g = empty()
    for row, y in enumerate(range(-2 + seed % 3, N, cell - 1)):
        off = (cell // 2) if row % 2 else 0
        for x in range(-cell + off, N, cell):
            g = g | line([(x, y + 2), (x + 3, y), (x + cell - 1, y + 2)]) | line([(x, y + 2), (x, y + cell - 2)])
    g = g & area
    ic.set(part, g, 1)
    ic.tone(part, (g.shift(1, 1) - g) & area, +1)


@icon("turtle_shell_helmet")
def turtle_shell_helmet(f):
    ic = Icon("turtle_shell_helmet")
    dome = ellipse(16, 17, 14, 12) - rect(0, 22, 31, 31) | rect(2, 17, 29, 23)
    dome = dome - (ellipse(16, 25, 8.5, 5.5) & rect(0, 20, 31, 31))
    ic.part("shell", dome, TURTLE, "dome", height=0.6, th=(-0.45, -0.12, 0.13))
    scutes(ic, "shell", dome.shrink(2), cell=7)
    rim = (dome - dome.shrink(2)) & rect(0, 18, 31, 31)
    ic.part("rim", rim, TURTLE_RIM, "slab", bevel=1)
    ic.hi("shell", (9, 8), (10, 7), (11, 7))
    return ic


@icon("turtle_shell_chestplate")
def turtle_shell_chestplate(f):
    ic = Icon("turtle_shell_chestplate")
    body = poly((3, 4), (11, 3), (16, 6), (21, 3), (29, 4), (30.5, 15), (25, 15), (25.5, 29), (6.5, 29), (7, 15),
                (1.5, 15))
    ic.part("plate", body, TURTLE, "slab", bevel=2.6, th=(-0.45, -0.12, 0.13))
    scutes(ic, "plate", body.shrink(2) - rect(0, 26, 31, 31), cell=7, seed=1)
    trim = (body - body.shrink(2)) & (rect(0, 0, 31, 7) | rect(0, 13, 6, 16) | rect(26, 13, 31, 16) | rect(0, 27, 31, 31))
    ic.part("trim", trim | rect(7, 26, 25, 28) & body, TURTLE_RIM, "slab", bevel=1)
    ic.hi("plate", (5, 6), (6, 5), (7, 5))
    return ic


@icon("turtle_shell_leggings")
def turtle_shell_leggings(f):
    ic = Icon("turtle_shell_leggings")
    legs = poly((5, 3), (27, 3), (28, 30), (19, 30), (16.5, 12), (15.5, 12), (13, 30), (4, 30))
    ic.part("legs", legs, TURTLE, "slab", bevel=2.6, th=(-0.45, -0.12, 0.13))
    scutes(ic, "legs", legs.shrink(2) - rect(0, 0, 31, 7), cell=7, seed=2)
    ic.part("belt", rect(5, 3, 27, 6), TURTLE_RIM, "slab", bevel=1)
    ic.part("cuffs", (poly((4, 27), (13.4, 27), (13, 30), (4, 30)) | poly((18.6, 27), (28, 27), (28, 30), (19, 30))),
            TURTLE_RIM, "slab", bevel=1)
    ic.hi("legs", (7, 9), (7, 10))
    return ic


@icon("turtle_shell_boots")
def turtle_shell_boots(f):
    ic = Icon("turtle_shell_boots")
    boot = poly((3, 10), (12, 10), (12.5, 22), (15, 23), (15, 29), (2, 29))
    boots = boot | boot.shift(16, 0)
    ic.part("boots", boots, TURTLE, "slab", bevel=2.2, th=(-0.45, -0.12, 0.13))
    scutes(ic, "boots", boots.shrink(2) - rect(0, 26, 31, 31), cell=6, seed=1)
    ic.part("trim", (rect(2, 9, 13, 12) | rect(18, 9, 29, 12)) - pts((2, 9), (13, 9), (18, 9), (29, 9)), TURTLE_RIM,
            "slab", bevel=1)
    ic.part("soles", rect(2, 27, 15, 29) | rect(18, 27, 31, 29), TURTLE_RIM, "slab", bevel=1)
    return ic


@icon("angler_lure")
def angler_lure(f):
    ic = Icon("angler_lure")
    stalk = ramp("#8a3444", shift=1.2, spread=1.15)
    lure = tones("#1a6676", "#24879a", "#36b0c0", "#5cd6e0", "#a4f2f2", "#efffff")
    # the anglerfish's fishing rod: a fleshy stalk arching over, the glowing bulb hanging from its tip
    path = [(5, 30), (6.5, 21), (10, 12), (16, 6), (22, 5.5), (25.5, 9)]
    radii = [2.6, 2.3, 2.0, 1.7, 1.4, 1.1]
    ic.part("stalk", stroke(path, radii), stalk, "tube")
    ic.tone("stalk", bands(path, radii, [0.18, 0.36, 0.54]), -1)
    ic.part("base", ellipse(5.5, 28.5, 4.0, 2.6), stalk, "dome", z=3, height=0.7)
    # the esca: a translucent teardrop, glowing from inside, two little filaments trailing below
    drop = ellipse(24.5, 18, 5.6, 5.8) | poly((21.5, 13.5), (27.5, 13.5), (25.5, 10.5), (24, 10.5))
    ic.part("bulb", drop, lure, "dome", z=4, height=1.0, clear=True, lit_outline=2, th=(-0.42, -0.12, 0.13))
    ic.set("bulb", ellipse(25, 19, 3.0, 3.0), 4)
    ic.set("bulb", ellipse(25.5, 19.5, 1.5, 1.5), 5)
    ic.part("f1", stroke([(22.5, 23.5), (21.5, 27), (22.5, 29.5)], [1.1, 0.9, 0.7]), lure, "tube", z=2, range=(2, 3))
    ic.part("f2", stroke([(26.5, 23.5), (27.5, 26.5)], [1.0, 0.7]), lure, "tube", z=2, range=(2, 3))
    ic.paint(pts((21, 15), (21, 16), (22, 14)), "#ffffff")
    return ic


IRON = ramp("#b4b8c0", shift=0.5, spread=1.3)
WATER = tones("#1e3c8a", "#2850a8", "#3466c4", "#4a84dc", "#70a6ee", "#b0d4ff")


@icon("anglerfish_bucket")
def anglerfish_bucket(f):
    ic = Icon("anglerfish_bucket")
    skin = ramp("#8e3a48", shift=1.3, spread=1.15)
    lure = tones("#1a6676", "#24879a", "#36b0c0", "#5cd6e0", "#a4f2f2", "#efffff")
    tooth = tones("#8a8070", "#b0a890", "#cfc8b0", "#e8e2cc", "#f8f4e6", "#ffffff")
    pail = poly((4, 12), (28, 12), (25.5, 29), (6.5, 29))
    ic.part("pail", pail, IRON, "dome", height=0.5, th=(-0.42, -0.12, 0.13))
    ic.tone("pail", rect(0, 18, 31, 18) | rect(0, 24, 31, 24), -1)
    ic.tone("pail", rect(0, 19, 31, 19) | rect(0, 25, 31, 25), +1)
    rim = ellipse(16, 12, 12.5, 3.6)
    ic.part("rim", rim, IRON, "slab", bevel=1)
    ic.part("water", ellipse(16, 12, 10.5, 2.4), WATER, "flat", inner=0)
    ic.part("handle", (ellipse(16, 12, 14, 10) - ellipse(16, 12, 12.6, 8.6)) & rect(0, 0, 31, 11), IRON, "flat",
            face=(-0.2, -0.3), z=-1)
    # the fish's head breaking the water, teeth bared, its lure lit above
    head = ellipse(17, 9.5, 6.5, 4.2) & rect(0, 0, 31, 12)
    ic.part("head", head, skin, "dome", height=0.8)
    ic.part("teeth", pts((12, 10), (14, 11), (16, 11), (18, 11), (20, 10), (13, 9), (19, 9)), tooth, "flat",
            outline=False, inner=None, range=(3, 3))
    ic.paint(pts((14, 7), (20, 7)), "#2a1418")
    ic.part("stalk", stroke([(17, 6), (16.5, 2.5), (13, 1.5)], [0.8, 0.8, 0.7]), skin, "tube", z=-2)
    ic.part("lure", ellipse(10.5, 2.8, 2.2, 2.2), lure, "dome", lit_outline=2, z=6)
    ic.hi("lure", (10, 2))
    ic.hi("pail", (6, 14), (6, 15), (7, 16))
    return ic


def lionfish(raw: bool) -> Icon:
    ic = Icon("lionfish")
    body_c = ramp("#cc5430", shift=1.2, spread=1.15) if raw else ramp("#a86a3a", shift=1.2, spread=1.15)
    stripe = ramp("#f4e6d4", shift=1.0) if raw else ramp("#dab888", shift=1.0)
    fin = ramp("#e0866a", shift=1.0, spread=1.15) if raw else ramp("#9a6638", shift=1.0)
    path = [(7.5, 23.5), (14, 17), (21, 10.5), (24.5, 7.5)]
    radii = [5.6, 6.0, 4.0, 2.0]
    body = stroke(path, radii)
    tail = poly((22.5, 9.5), (24, 3), (27.5, 1.5), (28, 5), (31, 4.5), (30.5, 9), (26.5, 11.5))
    # the lionfish's mane: broad fans of striped fin rays, above (dorsal) and below (pectoral)
    dorsal = poly((6, 17), (2, 10), (5, 5), (11, 2.5), (17, 3), (20, 9), (13, 13))
    pec = poly((12, 21), (8, 30.5), (15, 31), (21.5, 28.5), (23, 23), (18, 19))
    for name, sh, rays in (("dorsal", dorsal, [((8, 15), (4, 8)), ((10, 13), (8, 4)), ((13, 12), (13, 3)),
                                                ((16, 11), (18, 5))]),
                           ("pec", pec, [((13, 22), (10, 30)), ((15, 22), (15, 30)), ((17, 21), (20, 28)),
                                         ((19, 20), (22, 25))])):
        ic.part(name, sh, fin, "slab", bevel=1.2, z=-1)
        r = empty()
        for a, b in rays:
            r = r | line([a, b])
        ic.set(name, r, 1)
        ic.tone(name, r.shift(1, 0) - r, +1)
    ic.part("tail", tail, fin, "slab", bevel=1.2, z=-1)
    ic.tone("tail", line([(24, 8), (25, 3)]) | line([(26, 10), (29, 6)]), -1)
    ic.part("body", body, body_c, "tube", round=0.9)
    ic.set("body", bands(path, radii, [0.2, 0.38, 0.56, 0.74], width=2), 4 if raw else 3)
    if raw:
        ic.part("stripes", body.shrink(1) & bands(path, radii, [0.2, 0.38, 0.56, 0.74], width=2), stripe, "tube",
                z=3, outline=False, inner=None)
    else:
        ic.set("body", bands(path, radii, [0.29, 0.65], width=2), 1)
    ic.paint(pts((6, 20), (7, 20), (6, 21), (7, 21)), "#2a1410")
    ic.paint(pts((6, 20)), "#f6ead6")
    return ic


@icon("lionfish")
def lionfish_raw(f):
    return lionfish(True)


@icon("cooked_lionfish")
def cooked_lionfish(f):
    return lionfish(False)


sea_glass("amber_sea_glass", "#e0a050")
sea_glass("green_sea_glass", "#7cc078")
sea_glass("white_sea_glass", "#d4dee4")


@icon("shell_fragments")
def shell_fragments(f):
    ic = Icon("shell_fragments")
    shell = ramp("#e6cfc4", shift=1.2, spread=1.2)
    pink = ramp("#e4a4a8", shift=1.0)
    pieces = [
        # (fan polygon, hinge point, rib ends)
        (poly((2.5, 22), (6, 14), (12, 12.5), (16.5, 16), (12, 22), (7, 27)), (4, 25), [(7, 13), (11, 13), (15, 16), (13, 21)]),
        (poly((14, 7), (18, 2.5), (25, 2), (29.5, 6), (26, 11), (19, 12)), (17, 10), [(19, 3), (24, 2.5), (28, 5), (27, 9)]),
        (poly((17, 23), (21, 16.5), (28, 16), (30.5, 21), (26, 28), (20, 28.5)), (19, 26), [(22, 17), (27, 16.5), (30, 21), (28, 26)]),
    ]
    for k, (pp, hinge, ribs) in enumerate(pieces):
        ic.part(f"f{k}", pp, shell, "dome", height=0.5, th=(-0.45, -0.12, 0.13))
        r = empty()
        for end in ribs:
            r = r | line([hinge, end])
        ic.tone(f"f{k}", r, -1)
        ic.tone(f"f{k}", r.shift(1, 0) - r, +1)
        ic.part(f"h{k}", ellipse(hinge[0] + 0.5, hinge[1] + 0.5, 1.8, 1.8) & pp, pink, "flat", outline=False, inner=None,
                range=(3, 3))
    ic.paint(pts((8, 16), (21, 5), (23, 19)), "#fff8f2")
    return ic


@icon("shell_grit")
def shell_grit(f):
    ic = Icon("shell_grit")
    grit = ramp("#ddd0c4", shift=1.2, spread=1.2)
    heap = ellipse(16, 22.5, 13, 7) | ellipse(16, 17.5, 8, 7)
    ic.part("heap", heap, grit, "dome", height=0.8, th=(-0.42, -0.12, 0.13))
    grains = clusters(heap.shrink(1), step=4, kinds=("h2", "L", "v2"), seed=61, jitter=1)
    ic.tone("heap", grains, -1)
    ic.tone("heap", grains.shift(-1, -1) - grains, +1)
    ic.paint(pts((12, 14), (20, 19), (9, 23), (23, 25), (16, 22)), "#cfe0f2")
    ic.paint(pts((13, 13), (21, 18), (17, 21)), "#fffaf4")
    ic.part("bits", pts((5, 12), (6, 12), (27, 13), (26, 10), (8, 8)), grit, "flat", outline=False, inner=None,
            range=(3, 3))
    return ic


def oyster(cooked: bool) -> Icon:
    ic = Icon("oyster")
    # a rough, layered half shell (hinge at the bottom left), pearly inside, the oyster lying in it
    outer = poly((2, 26), (3, 16), (7, 8), (14, 3.5), (23, 3), (29.5, 8), (30, 16), (26, 23), (18, 28), (8, 30.5))
    outer = outer - pts((7, 8), (29, 8), (30, 15), (26, 23), (14, 3), (2, 16))
    ic.part("shell", outer, SHELL_OUT, "dome", height=0.45, th=(-0.45, -0.12, 0.13))
    layers = outer.shrink(2).edge() & half_plane(32, 0, 0, 32)
    ic.tone("shell", layers, -1)
    cup = poly((5, 24), (6, 16), (9.5, 10), (15, 6.5), (22.5, 6), (27, 9.5), (27, 16), (23.5, 21.5), (17, 25), (9, 26.5))
    ic.part("nacre", cup, NACRE, "dome", height=0.4, clear=True, inner=0)
    if cooked:
        meat = ramp("#c88a42", shift=1.2, spread=1.2)
        frill = ramp("#7a4a22", shift=1.0)
    else:
        meat = ramp("#cfc2a8", shift=1.0, spread=1.2)
        frill = ramp("#6e6458", shift=0.8, spread=1.1)
    body = poly((9, 21), (9.5, 14), (14, 9.5), (21, 9), (25, 12.5), (24, 18), (19, 22.5), (13, 24))
    ic.part("frill", body, frill, "dome", height=0.6)
    ic.part("meat", body.shrink(2) - pts((12, 12), (22, 19)), meat, "dome", height=0.9, inner=1)
    # a wet shine (raw) or grill bars (cooked)
    if cooked:
        ic.set("meat", line([(12, 18), (19, 12)]) | line([(14, 21), (21, 15)]), 1)
    ic.hi("meat", (14, 12), (15, 12), (13, 13))
    ic.paint(pts((8, 13), (9, 12), (25, 20)), "#e4eefc")
    return ic


@icon("raw_oyster")
def raw_oyster(f):
    return oyster(False)


@icon("cooked_oyster")
def cooked_oyster(f):
    return oyster(True)


@icon("ambergris")
def ambergris(f):
    ic = Icon("ambergris")
    wax = ramp("#c8bc98", shift=1.0, spread=1.25, sat=0.9)
    dark = ramp("#5e5648", shift=0.8, spread=1.1, sat=0.9)
    # a waxy lump washed up by the sea: three soft lobes, grey-cream with darker weathered patches
    ic.part("back", ellipse(19.5, 11.5, 8.5, 6.5, -12), wax, "dome", height=0.8, th=(-0.45, -0.12, 0.13))
    ic.part("left", ellipse(10.5, 18.5, 7.5, 7.0, 10), wax, "dome", height=0.8, th=(-0.45, -0.12, 0.13))
    ic.part("front", ellipse(20.5, 21.5, 8.0, 6.5, -8), wax, "dome", height=0.8, th=(-0.45, -0.12, 0.13))
    # weathered dark patches, set into the surface (their own darker ramp, shaded with the lobe)
    ic.part("p1", (ellipse(23, 9.5, 3.2, 2.0, -15) | ellipse(25.5, 12, 1.6, 1.3)) & ellipse(19.5, 11.5, 8.5, 6.5, -12),
            dark, "dome", height=0.5, outline=False, lit_outline=None, inner=None, range=(2, 3))
    ic.part("p2", (ellipse(7.5, 22, 2.6, 2.2) | ellipse(10.5, 24, 1.8, 1.3)) & ellipse(10.5, 18.5, 7.5, 7.0, 10),
            dark, "dome", height=0.5, outline=False, lit_outline=None, inner=None, range=(2, 3))
    ic.part("p3", (ellipse(23.5, 24, 3.0, 1.6, -20) | ellipse(19, 25.5, 1.6, 1.1)) & ellipse(20.5, 21.5, 8.0, 6.5, -8),
            dark, "dome", height=0.5, outline=False, lit_outline=None, inner=None, range=(2, 3))
    # a waxy sheen on each lobe
    ic.hi("back", (15, 7), (16, 7), (17, 6))
    ic.hi("left", (6, 15), (6, 14), (7, 13))
    ic.hi("front", (16, 18), (17, 17), (18, 17))
    return ic


# ================================================================================================ the Nether's keepsakes
SOUL = tones("#1a6a78", "#2a9aa8", "#3ecad2", "#70e8ea", "#b2fbf8", "#f2ffff")
DARK_STEEL = ramp("#5a5c68", shift=0.7, spread=1.2)
WOOD = ramp("#8e5c34", shift=1.2, spread=1.15)


@icon("withered_spearhead")
def withered_spearhead(f):
    ic = Icon("withered_spearhead")
    # a broad leaf blade of wither-blackened steel, a soul-lit fuller, on a short socket with a gold binding
    blade = poly((10, 22), (10.5, 14), (17, 7.5), (29.5, 2.5), (24.5, 15), (18, 21.5))
    lit = poly((10, 22), (10.5, 14), (17, 7.5), (29.5, 2.5), (14, 18))
    ic.part("blade", blade, DARK_STEEL, "flat", facets=[(blade, 2), (lit, 4)])
    ic.set("blade", line([(11, 21), (29, 3)]), 3)
    ic.part("fuller", line([(14, 18), (24, 8)], 2) & blade.shrink(2), SOUL, "flat", outline=False, inner=None, range=(3, 3))
    ic.paint(pts((19, 13)), SOUL[5])
    ic.part("socket", stroke([(3, 29), (10, 22)], [2.6, 2.2]), DARK_STEEL, "tube", z=2)
    ic.part("binding", stroke([(7.5, 24.5), (9.5, 22.5)], [2.9, 2.7]), GOLD, "tube", z=3)
    ic.tone("socket", line([(3, 27), (5, 29)]), -1)
    ic.hi("blade", (27, 4), (26, 5), (12, 15), (13, 14))
    ic.hi("binding", (6, 23))
    return ic


@icon("gilded_binding")
def gilded_binding(f):
    ic = Icon("gilded_binding")
    # a coil of gilded cord, twisted, fastened with a ruby clasp
    ruby = tones("#5a0a18", "#8a1428", "#b8203a", "#e0405a", "#f88a9a", "#ffe0e6")
    loop1 = ellipse(14.5, 13, 11, 9) - ellipse(14.5, 13, 7.5, 5.6)
    loop2 = ellipse(17.5, 17, 11, 9) - ellipse(17.5, 17, 7.5, 5.6)
    ic.part("back", loop2, GOLD, "dome", height=0.9)
    ic.part("front", loop1 & ~(rect(14, 17, 31, 31)), GOLD, "dome", height=0.9)
    twist = empty()
    for k in range(-32, 64, 4):
        twist = twist | line([(k, 0), (k + 31, 31)])
    ic.tone("back", twist, -1)
    ic.tone("front", twist, -1)
    ic.part("clasp", poly((10, 23), (15, 21), (17, 25), (12, 28)), GOLD, "slab", bevel=1, z=4)
    ic.part("ruby", ellipse(13.5, 24.8, 1.9, 1.9), ruby, "dome", height=1.0, z=5, lit_outline=2)
    ic.hi("ruby", (13, 24))
    ic.hi("front", (6, 9), (7, 8), (8, 7))
    return ic


# ================================================================================================ the books
def book2(name, cover, glow, emblem, frame, metal):
    ic = Icon(name)
    cv = ramp(cover, shift=1.1, spread=1.1)
    page = tones("#8a8478", "#b0a892", "#d4ccb4", "#ece6d0", "#faf6e8", "#ffffff")
    top = poly((1, 13), (15, 4), (31, 12), (17, 22))
    pages = poly((1, 13), (17, 22), (31, 12), (31, 16), (17, 26), (2, 17))
    back = poly((1, 13), (17, 22), (31, 12), (31, 18), (17, 28.5), (1, 18.5))
    ic.part("back", back, cv, "flat", face=(0.1, 0.4))
    ic.part("pages", pages - top, page, "flat", face=(0.2, 0.3))
    ic.part("cover", top, cv, "slab", bevel=1.5)
    ic.part("spine", stroke([(1.6, 13), (1.6, 18)], 1.6), cv, "tube")
    ic.tone("pages", line([(4, 16), (16, 23)]) | line([(18, 23), (30, 15)]), -1)
    frame_ = poly((4, 13), (15, 6), (28, 12), (17, 19.5)).edge()
    ic.tone("cover", frame_, -1)
    ic.tone("cover", frame_.shift(0, 1) - frame_, +1)
    ic.part("corners", (poly((13, 5.2), (15, 4), (17.4, 5.2), (15, 6.6)) | poly((27.5, 10.4), (31, 12), (31, 13.8), (28.5, 12.4)) |
                        poly((15, 21), (17, 22), (17, 24), (14.6, 22.5))), metal, "flat", inner=1)
    pulse = [0, 1, 2, 3, 3, 2, 1, 0][frame % 8]
    e = ramp(glow, shift=0.6, light=0.035 * pulse - 0.02)
    ring, core = emblem
    ic.part("sigil", ring, e, "flat", inner=None, outline=False, range=(3, 3))
    ic.part("eye", core, e, "flat", inner=None, outline=False, range=(4, 4))
    if pulse >= 2:
        ys, xs = core.mask.nonzero()
        if len(xs):
            ic.paint(pts((int(xs[len(xs) // 2]), int(ys[len(ys) // 2]))), e[5])
    return ic


HEX = poly((11.5, 12.8), (13.5, 10.2), (18.5, 10.2), (20.5, 12.8), (18.5, 15.4), (13.5, 15.4))
DIAMOND = poly((16, 8.8), (22, 12.8), (16, 16.8), (10, 12.8))
SILVER = tones("#585c68", "#7a7e8a", "#9ea2ae", "#c2c6ce", "#e2e4ea", "#ffffff")
GOLD_T = tones("#7a4a18", "#a8701e", "#d09a2a", "#ecc444", "#fbe484", "#fffbe0")


@icon("hexed_book_sin", frames=8, frametime=3)
def hexed_book_sin(f):
    flame = poly((16, 10.5), (17.5, 13), (16.8, 14.5), (15.2, 14.5), (14.5, 13))
    return book2("hexed_book_sin", "#b04a24", "#ffb040", (HEX - HEX.shrink(1), flame), f, GOLD_T)


@icon("hexed_book_hidden", frames=8, frametime=3)
def hexed_book_hidden(f):
    lid = rect(14, 13, 18, 13) | pts((13, 12), (19, 12))
    dots = HEX.edge() & ~(clusters(rect(0, 0, 31, 31), step=2, kinds=("h2",), seed=3, jitter=0))
    return book2("hexed_book_hidden", "#6a6e7c", "#b0e0ff", (HEX - HEX.shrink(1), lid), f, GOLD_T)


@icon("cursed_book", frames=8, frametime=3)
def cursed_book(f):
    eye = rect(15, 12, 17, 13) | pts((14, 13), (18, 12))
    return book2("cursed_book", "#5a3488", "#e070ff", (DIAMOND - DIAMOND.shrink(1), eye), f, SILVER)


@icon("cursed_book_sin", frames=8, frametime=3)
def cursed_book_sin(f):
    drop = poly((16, 10.5), (17.6, 13.5), (16, 15), (14.4, 13.5))
    return book2("cursed_book_sin", "#a02434", "#ff5a6a", (DIAMOND - DIAMOND.shrink(1), drop), f, SILVER)


# ================================================================================================ Soul Bull armour
def bull_armor(name, metal, cloth):
    ic = Icon(name)
    m = metal
    c = ramp(cloth, shift=1.0, spread=1.15)
    # the barding side on: a long body plate, the cloth under the saddle, the chanfron (head plate) with horns
    body = poly((1.5, 21), (4, 15.5), (10, 13.5), (20, 13.5), (23, 16), (23.5, 24), (21, 27), (2, 27))
    cloth_s = poly((9, 13.5), (18, 13.5), (18.5, 27), (9.5, 27))
    neck = poly((19.5, 14.5), (22.5, 10), (26.5, 8.5), (29, 10), (31, 20), (29, 22.5), (26.5, 21.5), (24, 18))
    horn_a = stroke([(24.5, 9.5), (28.5, 7), (30.5, 5), (30.5, 2)], [1.9, 1.5, 1.0, 0.5])
    horn_b = stroke([(23, 9.5), (25.5, 6), (26, 3)], [1.5, 1.1, 0.5])
    ic.part("horn_b", horn_b, m, "tube", z=-2)
    ic.part("body", body, m, "slab", bevel=2.0, th=(-0.45, -0.12, 0.13))
    ic.part("neck", neck, m, "slab", bevel=2.0, z=2)
    ic.part("horn_a", horn_a, m, "tube", z=3)
    ic.part("cloth", cloth_s, c, "flat", face=(0.0, 0.1), z=1)
    ic.tone("cloth", line([(11, 15), (11, 26)]) | line([(16, 15), (16, 26)]), -1)
    ic.set("cloth", rect(9, 25, 18, 26), 1)
    # plates overlap: a seam and rivets
    ic.set("body", line([(5, 16), (5, 26)]), 1)
    ic.tone("body", line([(6, 16), (6, 26)]), +1)
    for x, y in ((3, 22), (7, 18), (21, 18), (21, 24), (7, 24)):
        ic.paint(pts((x, y)), m[5]).paint(pts((x + 1, y + 1)), m[1])
    ic.paint(pts((26, 12), (27, 12)), "#5ae6f0").paint(pts((26, 12)), "#e8ffff")
    ic.hi("body", (3, 17), (4, 16))
    ic.hi("neck", (24, 10), (25, 9))
    return ic


@icon("iron_soul_bull_armor")
def iron_soul_bull_armor(f):
    return bull_armor("iron_soul_bull_armor", ramp("#b8bcc4", shift=0.5, spread=1.3), "#3c7a86")


@icon("golden_soul_bull_armor")
def golden_soul_bull_armor(f):
    return bull_armor("golden_soul_bull_armor", tones("#7a4a14", "#b07a1c", "#dca62e", "#f4d04a", "#fff08a", "#fffbe0"),
                      "#3c7a86")


@icon("diamond_soul_bull_armor")
def diamond_soul_bull_armor(f):
    return bull_armor("diamond_soul_bull_armor", tones("#1a6a72", "#2a9c9e", "#3ccac4", "#66e6dc", "#a6faf0", "#f0fffc"),
                      "#6a3a8a")


# ================================================================================================ 3D items' particles
# Weapons, shields, the launcher, the glider and the elixirs draw their 3D models in slots (WeaponIcons#gui); these
# textures are their breaking particles and the flat fallback while a model is missing.
@icon("withered_javelin_icon")
def withered_javelin_icon(f):
    ic = Icon("withered_javelin_icon")
    ic.part("shaft", stroke([(2.5, 29.5), (21, 11)], [1.2, 1.2]), WOOD, "tube")
    ic.tone("shaft", bands([(2.5, 29.5), (21, 11)], [1.2, 1.2], [0.2, 0.4, 0.6]), -1)
    head = poly((19, 10), (21, 7), (30, 1.5), (25, 11), (22, 13))
    ic.part("head", head, DARK_STEEL, "flat", facets=[(head, 2), (poly((19, 10), (21, 7), (30, 1.5), (21, 11)), 4)])
    ic.part("fuller", line([(22, 10), (27, 5)]), SOUL, "flat", outline=False, inner=None, range=(3, 3))
    ic.part("binding", stroke([(18, 13.5), (20, 11.5)], [1.9, 1.9]), GOLD, "tube", z=3)
    ic.hi("head", (28, 3), (27, 4))
    return ic


@icon("monolith_wand_icon")
def monolith_wand_icon(f):
    ic = Icon("monolith_wand_icon")
    ic.part("rod", stroke([(3, 29), (21, 11)], [1.5, 1.5]), OBSIDIAN, "tube")
    ic.part("grip", stroke([(4, 28), (10, 22)], [1.8, 1.8]), GOLD, "tube", z=2)
    ic.tone("grip", bands([(4, 28), (10, 22)], [1.8, 1.8], [0.3, 0.7]), -1)
    ic.part("claw", poly((17, 12), (19, 8), (24, 6), (26, 8), (24, 13), (20, 15)), GOLD, "slab", bevel=1, z=2)
    ic.part("gem", ellipse(24.5, 7.5, 4.5, 4.5), VIOLET, "dome", height=1.0, z=3, lit_outline=2)
    ic.hi("gem", (22, 5), (23, 5), (22, 6))
    return ic


def shield(name, tall):
    ic = Icon(name)
    if tall:
        outline = poly((5, 2), (27, 2), (27, 23), (16, 30.5), (5, 23))
    else:
        outline = poly((4, 3), (16, 1.5), (28, 3), (28, 16), (24, 24), (16, 30), (8, 24), (4, 16))
    ic.part("rim", outline, GOLD if tall else DARK_STEEL, "slab", bevel=1.5)
    face = outline.shrink(2)
    ic.part("face", face, OBSIDIAN, "slab", bevel=2, th=(-0.45, -0.12, 0.13), inner=1)
    ic.part("gem", ellipse(16, 13.5, 4.5, 5.5), VIOLET, "dome", height=0.9, z=3)
    ic.part("pupil", ellipse(16, 13.5, 1.2, 3.2), tones("#1e0c34", "#2a1244", "#2a1244", "#2a1244", "#2a1244",
                                                        "#2a1244"), "flat", outline=False, inner=None, range=(1, 1))
    ic.hi("gem", (14, 10), (14, 11))
    return ic


@icon("obsidian_shield_icon")
def obsidian_shield_icon(f):
    return shield("obsidian_shield_icon", False)


@icon("monolith_bulwark_icon")
def monolith_bulwark_icon(f):
    return shield("monolith_bulwark_icon", True)


def flask(name, liquid, glow=False):
    ic = Icon(name)
    glass = ramp("#a8c8d8", shift=0.5, spread=1.2)
    cork = ramp("#a87a4a", shift=1.2)
    body = ellipse(16, 20.5, 10.5, 9.5)
    neck = rect(12, 6, 19, 13)
    ic.part("glass", body | neck, glass, "dome", height=0.4, clear=True, th=(-0.45, -0.12, 0.13), lit_outline=2)
    if liquid:
        liq = ellipse(16, 20.5, 8.6, 7.6) & ~half_plane(0, 17, 32, 17)
        ic.part("liquid", liq, ramp(liquid, shift=0.8, spread=1.15), "dome", height=0.6, clear=True, inner=None,
                outline=False)
        ic.tone("liquid", rect(0, 17, 31, 17), +1)
    ic.part("band", rect(5, 19, 26, 20) & body, GOLD, "slab", bevel=1, z=4, outline=False, inner=None)
    ic.part("lip", rect(11, 5, 20, 6), glass, "slab", bevel=1, z=5)
    ic.part("cork", rect(12, 1, 19, 4), cork, "slab", bevel=1, z=6)
    ic.hi("glass", (9, 15), (8, 16), (8, 17), (13, 8))
    ic.paint(pts((8, 16)), "#ffffff")
    return ic


@icon("elixir_bottle")
def elixir_bottle(f):
    return flask("elixir_bottle", None)


@icon("soul_elixir")
def soul_elixir(f):
    return flask("soul_elixir", "#3cc8d2")


@icon("elixir_of_greed")
def elixir_of_greed(f):
    return flask("elixir_of_greed", "#f0b838")


@icon("cursed_elixir")
def cursed_elixir(f):
    return flask("cursed_elixir", "#9a3a72")


@icon("snowball_launcher")
def snowball_launcher(f):
    ic = Icon("snowball_launcher")
    snow = tones("#8a9cb4", "#b4c4d8", "#d4e0ee", "#eaf2fa", "#f8fcff", "#ffffff")
    red = tones("#6a1410", "#9a201a", "#c8302a", "#e8503a", "#f88a6a", "#ffd0c0")
    ic.part("stock", stroke([(3, 29), (8, 23), (11, 19)], [2.6, 2.4, 2.2]), WOOD, "tube")
    ic.part("barrel", stroke([(9, 18), (30, 15)], [2.8, 2.6]), IRON, "tube", z=2)
    ic.part("drum", ellipse(13, 18.5, 4.5, 4.5), IRON, "dome", z=3)
    ic.part("hopper", poly((8, 6), (18, 6), (16, 14), (10, 14)), IRON, "slab", bevel=1, z=1)
    for cx, cy in ((10.5, 4.5), (15.5, 4.5), (13, 8.5)):
        ic.part(f"s{cx}{cy}", ellipse(cx, cy, 2.6, 2.6), snow, "dome", z=4)
    ic.part("trigger", stroke([(12, 22.5), (12.5, 25)], 1.0), red, "tube", z=1)
    ic.part("muzzle", rect(28, 13, 30, 17), red, "slab", bevel=1, z=4)
    ic.hi("barrel", (18, 14), (19, 14), (20, 14))
    return ic


@icon("end_glider_icon")
def end_glider_icon(f):
    ic = Icon("end_glider_icon")
    mem = ramp("#8c64c4", shift=0.6, spread=1.2)
    for k, (base, tip) in enumerate((((14, 6), (3, 3)), ((18, 6), (29, 3)))):
        sgn = -1 if k == 0 else 1
        wing = poly(base, tip, (tip[0] - sgn * 1, tip[1] + 10), (base[0] + sgn * -2 + sgn * 6, 28), (base[0], 26))
        ic.part(f"w{k}", wing, mem, "dome", height=0.4, clear=True)
        strut = line([base, (tip[0], tip[1] + 1)], 1) | line([base, (base[0] + sgn * 4, 27)], 1)
        ic.part(f"s{k}", strut, OBSIDIAN, "flat", range=(4, 4), outline=False, inner=None, z=3)
    ic.part("hub", ellipse(16, 6, 2.6, 2.6), END_STONE, "dome", z=4)
    ic.paint(pts((16, 6)), "#5ae2c8")
    return ic


@icon("fang_dagger")
def fang_dagger(f):
    ic = Icon("fang_dagger")
    ivory = ramp("#e6dcc0", shift=1.2, spread=1.2)
    ice = ramp("#94ccf0", **ICE)
    blade = stroke([(12, 20), (19, 13), (25, 6.5), (29.5, 2)], [3.2, 3.0, 2.0, 0.6])
    ic.part("blade", blade, ivory, "tube")
    ic.tone("blade", line([(14, 16), (26, 5)]), +1)
    ic.part("guard", stroke([(8.5, 16), (16, 23.5)], [1.8, 1.8]), ice, "tube", z=2)
    ic.part("grip", stroke([(3, 29), (11, 21)], [1.8, 1.8]), WOOD, "tube", z=1)
    ic.tone("grip", bands([(3, 29), (11, 21)], [1.8, 1.8], [0.25, 0.5, 0.75]), -1)
    ic.hi("blade", (22, 8), (23, 7))
    return ic


@icon("lionfish_dart")
def lionfish_dart(f):
    ic = Icon("lionfish_dart")
    spine = ramp("#e6d8c0", shift=1.0, spread=1.2)
    fletch = ramp("#cc5430", shift=1.2)
    ic.part("shaft", stroke([(4, 28), (26, 6)], [1.2, 1.2]), spine, "tube")
    ic.part("tip", poly((24, 5), (30.5, 1.5), (27, 8)), DARK_STEEL, "flat", facets=[(poly((24, 5), (30.5, 1.5), (26, 6)), 4)],
            z=2)
    for k, off in enumerate(((-3, 0), (0, 3))):
        fl = poly((4, 28), (6 + off[0], 22 + off[1]), (10 + off[0], 20 + off[1]), (9, 24))
        ic.part(f"fl{k}", fl, fletch, "slab", bevel=1, z=1)
    ic.set("fl0", line([(5, 25), (8, 21)]), 4)
    ic.hi("shaft", (14, 17), (15, 16))
    return ic


# ================================================================================================ writing
# Items whose plain item model (`item/generated`, `item/handheld` for HANDHELD) tools/data_icons.py writes; every other
# icon here is a texture whose item model its own area writes (the books' overrides, the armour, the 3D items).
MODELS = ("fur_coat", "amber_shard", "frost_crystal", "monolith_eye", "heavy_shears", "icebreaker_horn", "icicle",
          "cobble_ball", "polar_bear_fur", "mauler_fang", "wither_bone", "fur_hood", "fur_leggings", "fur_boots",
          "raw_anglerfish", "cooked_anglerfish", "obsidian_shard", "void_rod",
          "enderfly_wing", "end_pollen", "end_bulb", "stew_of_eclipse", "angler_lure",
          "anglerfish_bucket", "lionfish", "cooked_lionfish", "elder_guardian_eye", "guardian_scale",
          "turtle_shell_shard", "amberwood_bloom")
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


def preview(names, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    ims = [frames(n)[0] for n in names]
    cols, cell = 8, 264
    rows = (len(ims) + cols - 1) // cols
    big = Image.new("RGBA", (cols * cell, rows * (cell + 14)), (139, 139, 139, 255))
    d = ImageDraw.Draw(big)
    for i, im in enumerate(ims):
        x, y = (i % cols) * cell + 4, (i // cols) * (cell + 14) + 4
        big.alpha_composite(im.resize((256, 256), Image.NEAREST), (x, y))
        d.text((x, y + 257), names[i][:30], fill=(0, 0, 0))
    big.save(dst / "icons32_8x.png")
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--only", help="comma-separated icon names")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    names = a.only.split(",") if a.only else list(ICONS)
    if not a.no_write:
        write_all(names)
    if a.preview:
        print("preview:", preview(names, a.preview))


if __name__ == "__main__":
    main()
