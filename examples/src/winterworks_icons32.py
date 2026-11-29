#!/usr/bin/env python3
"""Winterworks' 32 x 32 item icons (mods/winterworks/docs/ROUND_2.md section 1.4).

    python examples/src/winterworks_icons32.py                   # write the icons into the mod
    python examples/src/winterworks_icons32.py --preview DIR     # also 1x / 4x sheets and a slot mock-up
    python examples/src/winterworks_icons32.py --only a,b ...    # just these

The user's standard: every Winterworks item icon is an original design at 32 x 32, detailed and richly shaded, with a
Minecraft pixel-art feel (crisp pixels, light from the top left, an outline in a darker shade of the local colour and
never black, no blur, no noise soup, no sawtooth). Only the Amberwood wood set stays vanilla's icons recoloured
(winterworks_vanilla_icons.py), and blocks and cores show their 3D models. The game draws a 32 px item texture in the
same slot as a 16 px one, at twice the pixel density.

Each icon is a lowpix sprite spec (docs/SPRITES.md): shapes with forms and materials (hue-shifted ramps, form-following
brush strokes, `selout` outline: the lit side's rim lighter, the shaded side's darker, both in the local colour), plus
hand-placed `pixels` for the details a brush shouldn't decide (eyes, toggles, glints).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lowpix.sprite import render_sprite  # noqa: E402

ASSETS = ROOT / "mods/winterworks/src/main/resources/assets/winterworks"


def spec(shapes, materials, **kw):
    s = {"size": [32, 32], "paint": "strokes", "outline": "selout", "materials": materials, "shapes": shapes}
    s.update(kw)
    return s


ICONS: dict[str, dict] = {}

# ---------------------------------------------------------------- fur coat: thick white polar fur, a hood collar,
# leather straps, bone toggles down the front
ICONS["fur_coat"] = spec([
    {"type": "polygon", "points": [[9, 6], [13, 5], [19, 5], [23, 6], [27, 10], [29, 17], [25, 18], [24, 15], [24, 26],
                                   [8, 26], [8, 15], [7, 18], [3, 17], [5, 10]],
     "material": "fur", "form": "pillow", "bevel": 3, "part": "coat"},
    {"type": "ellipse", "center": [4.5, 18.5], "radii": [3, 2.2], "material": "fur", "form": "dome", "part": "cuff1",
     "z": 2, "bias": 0.1},
    {"type": "ellipse", "center": [27.5, 18.5], "radii": [3, 2.2], "material": "fur", "form": "dome", "part": "cuff2",
     "z": 2, "bias": 0.02},
    {"type": "ellipse", "center": [11, 26.5], "radii": [4.2, 2.4], "material": "fur", "form": "dome", "part": "hem1",
     "z": 2, "bias": 0.08},
    {"type": "ellipse", "center": [16.5, 27], "radii": [3.4, 2.2], "material": "fur", "form": "dome", "part": "hem2",
     "z": 2.1, "bias": 0.0},
    {"type": "ellipse", "center": [21.5, 26.5], "radii": [3.6, 2.3], "material": "fur", "form": "dome", "part": "hem3",
     "z": 2, "bias": -0.06},
    {"type": "polygon", "points": [[8, 6], [12, 3], [16, 6], [20, 3], [24, 6], [22, 10], [16, 12], [10, 10]],
     "material": "fur", "form": "dome", "part": "collar", "z": 3, "bias": 0.16},
    {"type": "polygon", "points": [[15, 12], [17, 12], [17, 25], [15, 25]], "material": "furshade", "form": "flat",
     "part": "seam", "z": 3},
    {"type": "stroke", "points": [[9, 9], [12, 15], [14, 21]], "width": 1.8, "material": "leather", "form": "cylinder",
     "part": "strap", "z": 4},
    {"type": "polygon", "points": [[8, 20], [24, 20], [24, 22.5], [8, 22.5]], "material": "leather", "form": "pillow",
     "bevel": 1, "part": "belt", "z": 4},
    {"type": "pixels", "at": [14, 13], "art": ["lbbBl", ".....", "lbbBl", ".....", "lbbBl"],
     "key": {"b": "#f4ecd8", "B": "#bfae8c", "l": "#6a4428"}},
    {"type": "pixels", "at": [14, 20], "art": ["yYYy", "yyyy"], "key": {"Y": "#e6c46a", "y": "#a07a30"}},
], {
    "fur": {"base": "#eeebe6", "steps": 7, "hue_shift": 24, "contrast": 1.3, "texture": "fur"},
    "furshade": {"base": "#b8b4bc", "steps": 4, "hue_shift": 24},
    "leather": {"base": "#7a4c2c", "steps": 6, "hue_shift": 14, "texture": "leather"},
}, seed=3)

# ---------------------------------------------------------------- amber shard: a pear of honey amber, a mosquito
# caught inside, a glint on its facets
ICONS["amber_shard"] = spec([
    {"type": "gem", "outer": [[16, 3], [20, 8], [24, 14], [26, 20], [24, 26], [18, 29], [13, 29], [8, 26], [6, 20],
                              [8, 14], [12, 8]],
     "material": "amber", "table_scale": 0.5, "table_offset": [-1, 1], "tilt": 0.6, "part": "amber",
     "edge": {"light": 1.0, "width": 0.9}},
    {"type": "pixels", "at": [14, 18], "art": ["k.k.", ".kk.", "kkkk", ".kk.", "k..k"], "key": {"k": "#6e3008"}},
], {"amber": {"base": "#e2861e", "steps": 8, "hue_shift": 26, "spec": 1.0, "spec_threshold": 0.93, "contrast": 1.5,
              "rim": 1.0, "texture": "crystal"}},
    effects={"sparkle": "auto"}, seed=5)

# ---------------------------------------------------------------- frost crystal: a cluster of ice prisms from a frozen
# stone, cold light inside
ICONS["frost_crystal"] = spec([
    {"type": "ellipse", "center": [16, 26], "radii": [12, 3.5], "material": "rime", "form": "dome", "part": "base"},
    {"type": "polygon", "points": [[13, 26], [13, 8], [16, 3], [19, 8], [19, 26]], "material": "ice", "form": "ridge",
     "part": "c1", "z": 2},
    {"type": "polygon", "points": [[6, 26], [5, 15], [7, 11], [10, 14], [11, 26]], "material": "ice", "form": "ridge",
     "part": "c2", "z": 1, "bias": -0.08},
    {"type": "polygon", "points": [[20, 26], [22, 13], [25, 10], [27, 13], [26, 26]], "material": "ice", "form": "ridge",
     "part": "c3", "z": 1, "bias": -0.12},
    {"type": "polygon", "points": [[10, 27], [9, 19], [11, 17], [13, 20], [13, 27]], "material": "ice", "form": "ridge",
     "part": "c4", "z": 3, "bias": 0.05},
], {"ice": {"base": "#7cc4f0", "steps": 8, "hue_shift": 28, "spec": 1.0, "spec_threshold": 0.92, "contrast": 1.6,
            "rim": 1.2, "texture": "crystal"},
    "rime": {"base": "#c8dcea", "steps": 5, "hue_shift": 20, "texture": "stone"}},
    effects={"sparkle": "auto"}, seed=7)

# ---------------------------------------------------------------- raw anglerfish: a round dark fish, one fang above and
# one below, a pale belly, and its lure glowing on a stalk over its mouth
ICONS["raw_anglerfish"] = spec([
    {"type": "polygon", "points": [[23, 13], [30, 8], [30, 24], [23, 19]], "material": "skin", "form": "bevel",
     "bevel": 1.5, "part": "tail", "z": 0, "bias": -0.1},
    {"type": "ellipse", "center": [15, 17], "radii": [11, 9], "material": "skin", "form": "dome", "part": "body", "z": 1},
    {"type": "ellipse", "center": [13, 22], "radii": [8, 3.5], "material": "belly", "form": "dome", "part": "belly",
     "z": 2, "clip": ["body"]},
    {"type": "polygon", "points": [[3, 17], [11, 19], [11, 21], [4, 24]], "material": "mouth", "form": "flat",
     "part": "mouth", "z": 3},
    {"type": "stroke", "points": [[12, 9], [10, 4], [5, 3], [3, 7]], "width": 1.2, "material": "skin", "form": "cylinder",
     "part": "stalk", "z": 2},
    {"type": "pixels", "at": [1, 7], "art": [".ccc.", "cWwcc", "cwccC", "ccccC", ".CCC."],
     "key": {"c": "#6fe6ee", "W": "#ffffff", "w": "#c8fbff", "C": "#2aa8b8"}},
    {"type": "pixels", "at": [9, 12], "art": ["oo", "Ww", "wo"], "key": {"o": "#2a2232", "W": "#f6eea0", "w": "#c8b048"}},
    {"type": "pixels", "at": [5, 18], "art": ["t.", "t."], "key": {"t": "#ece6d8"}},
    {"type": "pixels", "at": [8, 21], "art": ["t", "t"], "key": {"t": "#d8d0c0"}},
], {"skin": {"base": "#5a4c62", "steps": 7, "hue_shift": -16, "contrast": 1.3, "texture": "organic"},
    "belly": {"base": "#9a8c96", "steps": 5, "hue_shift": -10},
    "mouth": {"base": "#4a1a28", "steps": 3},
    "lure": {"base": "#6fe6ee", "steps": 5, "emissive": 1.0, "hue_shift": 12}},
    effects={"glow": {"color": "#6fe6ee", "radius": 2.5, "alpha": 0.45}}, seed=11)

# ---------------------------------------------------------------- raw Gucker meat: a thick violet steak, a cap of pale
# fat and marbling
ICONS["gucker_meat"] = spec([
    {"type": "stroke", "points": [[18, 13], [24, 7], [27, 4]], "width": 2.4, "material": "bone", "form": "cylinder",
     "part": "bone", "z": 0},
    {"type": "ellipse", "center": [27.5, 3.8], "radii": [2.4, 2.0], "material": "bone", "form": "dome", "part": "knob1",
     "z": 0.5},
    {"type": "ellipse", "center": [29, 5.5], "radii": [1.8, 1.8], "material": "bone", "form": "dome", "part": "knob2",
     "z": 0.4, "bias": -0.1},
    {"type": "polygon", "points": [[4, 18], [6, 12], [11, 8], [18, 8], [23, 12], [24, 18], [21, 24], [14, 28], [8, 27],
                                   [5, 23]],
     "material": "flesh", "form": "pillow", "bevel": 3.5, "part": "meat", "z": 1},
    {"type": "polygon", "points": [[4, 18], [6, 12], [11, 8], [18, 8], [23, 12], [21, 13], [17, 11], [11, 11], [7, 14],
                                   [6, 18]],
     "material": "fat", "form": "pillow", "bevel": 1.2, "part": "fat", "z": 2},
], {"flesh": {"base": "#b04c8e", "steps": 7, "hue_shift": -14, "contrast": 1.3, "texture": "organic"},
    "fat": {"base": "#f2dcea", "steps": 5, "hue_shift": -10},
    "bone": {"base": "#e8e0cc", "steps": 5, "hue_shift": 10}}, seed=13)

# ---------------------------------------------------------------- Monolith Eye: a chip of the Monolith's obsidian with one
# of its gem-like violet eyes still glowing in it
ICONS["monolith_eye"] = spec([
    {"type": "polygon", "points": [[6, 6], [24, 4], [29, 12], [27, 26], [12, 29], [4, 22], [3, 12]],
     "material": "obsidian", "form": "bevel", "bevel": 3, "part": "stone"},
    {"type": "ellipse", "center": [16, 16], "radii": [8.5, 6], "material": "rim", "form": "dome", "part": "socket", "z": 2},
    {"type": "ellipse", "center": [16, 16], "radii": [6.5, 4.5], "material": "iris", "form": "dome", "part": "iris", "z": 3},
    {"type": "ellipse", "center": [16, 16], "radii": [1.2, 4.0], "material": "pupil", "form": "flat", "part": "pupil",
     "z": 4},
    {"type": "pixels", "at": [12, 13], "art": ["WW", "W."], "key": {"W": "#f6eaff"}},
], {"obsidian": {"base": "#3e3052", "steps": 7, "hue_shift": 20, "contrast": 1.3, "texture": "stone", "spec": 0.6},
    "rim": {"base": "#2e2440", "steps": 4},
    "iris": {"base": "#9a4ae8", "steps": 6, "emissive": 1.0, "hue_shift": 18, "spec": 1.0},
    "pupil": {"base": "#24103a", "steps": 2}},
    effects={"glow": {"color": "#b070ff", "radius": 2.0, "alpha": 0.35}}, seed=17)

# ---------------------------------------------------------------- Heavy Shears: broad steel blades closed on a brass
# pivot, the grips bound in leather
ICONS["heavy_shears"] = spec([
    {"type": "polygon", "points": [[13, 15], [23, 5], [27, 2], [29, 2], [28, 5], [17, 17]],
     "material": "steel", "form": "ridge", "part": "blade1", "z": 2},
    {"type": "polygon", "points": [[16, 17], [26, 10], [30, 9], [30, 11], [27, 14], [18, 20]],
     "material": "steel", "form": "ridge", "part": "blade2", "z": 1, "bias": -0.2},
    {"type": "stroke", "points": [[13, 18], [9, 22], [5, 27]], "width": 3.4, "material": "leather", "form": "cylinder",
     "part": "grip1", "z": 3},
    {"type": "stroke", "points": [[16, 20], [14, 25], [12, 30]], "width": 3.4, "material": "leather", "form": "cylinder",
     "part": "grip2", "z": 2, "bias": -0.12},
    {"type": "ellipse", "center": [15, 17.5], "radii": [2.8, 2.8], "material": "brass", "form": "dome", "part": "pivot",
     "z": 4},
], {"steel": {"base": "#9aa4b2", "steps": 8, "hue_shift": 16, "spec": 1.0, "contrast": 1.6, "texture": "metal"},
    "leather": {"base": "#7a4c2c", "steps": 6, "hue_shift": 14, "texture": "leather"},
    "brass": {"base": "#d8aa48", "steps": 6, "hue_shift": 20, "spec": 1.0}}, seed=19)

# ---------------------------------------------------------------- Icebreaker horn: the Icebreaker's great curved horn,
# icy blue-white with growth rings, sheared flat at the base
ICONS["icebreaker_horn"] = spec([
    {"type": "stroke", "points": [[6, 26], [10, 20], [15, 15], [21, 10], [26, 7], [29, 4]],
     "width": [6.0, 5.4, 4.6, 3.4, 2.2, 0.8], "material": "horn", "form": "cylinder", "part": "horn"},
    {"type": "stroke", "points": [[7.5, 18.5], [12, 22]], "width": 0.9, "material": "ring", "form": "flat",
     "part": "ring1", "z": 2, "clip": ["horn"]},
    {"type": "stroke", "points": [[12.5, 13], [17, 17]], "width": 0.9, "material": "ring", "form": "flat",
     "part": "ring2", "z": 2, "clip": ["horn"]},
    {"type": "stroke", "points": [[18.5, 8.5], [22, 12]], "width": 0.8, "material": "ring", "form": "flat",
     "part": "ring3", "z": 2, "clip": ["horn"]},
    {"type": "ellipse", "center": [6, 26], "radii": [3.2, 2.4], "angle": -35, "material": "cut", "form": "flat",
     "part": "cut", "z": 3},
], {"horn": {"base": "#8fb8d8", "steps": 8, "hue_shift": 18, "contrast": 1.4, "spec": 0.7, "texture": "stone"},
    "ring": {"base": "#4c7298", "steps": 3},
    "cut": {"base": "#cfe2ee", "steps": 4}}, seed=23)

SAMPLE = list(ICONS)


# ====================================================================== output
def render(name):
    return render_sprite(ICONS[name], seed=ICONS[name].get("seed", 0)).convert("RGBA")


def write_all(names):
    for n in names:
        dst = ASSETS / "textures/item" / f"{n}.png"
        render(n).save(dst)


def preview(names, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    ims = [render(n) for n in names]
    # 1x and 4x on slot grey, and a slot mock-up at GUI scale 2 (a 32 px icon fills a 16 px slot at double density)
    pad = 8
    big = Image.new("RGBA", (len(ims) * (128 + pad) + pad, 128 + 2 * pad + 40), (139, 139, 139, 255))
    d = ImageDraw.Draw(big)
    for i, im in enumerate(ims):
        x = pad + i * (128 + pad)
        big.alpha_composite(im.resize((128, 128), Image.NEAREST), (x, pad))
        big.alpha_composite(im, (x, 128 + 2 * pad))
        d.text((x + 36, 128 + 2 * pad + 8), names[i][:16], fill=(0, 0, 0))
    big.save(dst / "icons32_4x.png")
    slot = 36
    inv = Image.new("RGBA", (len(ims) * slot + 4, slot + 4), (198, 198, 198, 255))
    di = ImageDraw.Draw(inv)
    for i, im in enumerate(ims):
        x = 2 + i * slot
        di.rectangle((x, 2, x + 33, 35), fill=(55, 55, 55, 255))
        di.rectangle((x + 1, 3, x + 33, 35), fill=(255, 255, 255, 255))
        di.rectangle((x + 1, 3, x + 32, 34), fill=(139, 139, 139, 255))
        inv.alpha_composite(im, (x + 1, 3))
    inv.resize((inv.width * 2, inv.height * 2), Image.NEAREST).save(dst / "icons32_slots.png")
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
