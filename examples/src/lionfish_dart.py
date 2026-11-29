"""Builds examples/lionfish_dart.json (the Lionfish Dart held in 3D, Winterworks Tides & Treasures, mods/winterworks/docs/
ROUND_2.md section 2) and its 16 x 16 icon item/lionfish_dart.png.

    python examples/src/lionfish_dart.py                     # the spec and the icon (written into the mod)
    python examples/src/lionfish_dart.py --preview DIR       # also the icon at 8x in DIR

Exported into the mod:

    python -m lowpix mc export examples/lionfish_dart.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/lionfish_dart

A throwing dart made from a lionfish's venomous dorsal spine: a slender ray banded maroon, coral and cream, bound to
the grip with a turn of kelp twine; a barbed head of bleached spine with a dark venom groove, two hooked barbs and a
needle point; behind it a little glowing venom sac lashed on with twine, a drop of venom beading under it; and for
fletching three of the fish's pectoral fins, fans of striped rays with a pale membrane between them, the rays
standing out past the ragged trailing edge. A cream bone nock at the butt. About 18 px long.

Held like the Netherite Spear and the Monolith Wand: the hand holds the shaft at the root joint `dart`, which sits at
lowpix (0, 24, 0) = Minecraft model (0, 0, 0). The dart stands straight up from there (lowpix +Y, Minecraft -Y): 11 px
of shaft, sac and head above the hand, 7 px of fletching and nock below it. Units are Minecraft pixels, density 4
(four texels per pixel), every box size a multiple of 0.25. Bones: dart (root), fins (the three fin cards, a child of
dart, so a renderer can flare them). Glow: the venom sac and its drop. Clip: idle (2 s loop: the fins ripple a little).
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, osc  # noqa: E402

ITEM_DIR = os.path.join(ROOT, "mods", "winterworks", "src", "main", "resources", "assets", "winterworks", "textures",
                        "item")

# ======================================================================= palette
RAMPS = {
    # the lionfish's own coral and cream (examples/lionfish.json), a deeper maroon for the dark bands and outlines
    "coral": ["#2e0b09", "#4a130e", "#6b1c13", "#8a2717", "#ad3e20", "#c84f28", "#e06a36", "#f08a52"],
    "cream": ["#6e5c4c", "#9a8570", "#bcab94", "#d8c9b0", "#ece2cf", "#faf5ea"],
    # the fin membrane: pale, warm and thin
    "veil": ["#6f4238", "#a06a5a", "#c69282", "#e0b6a4", "#f2d6c8"],
    # bleached spine for the head and the nock
    "bone": ["#3b2c24", "#6a5544", "#998068", "#c3ad90", "#e2d4bb", "#fbf4e6"],
    # kelp twine
    "kelp": ["#141c10", "#223018", "#33451f", "#4a5f28", "#647a34", "#869a48"],
    # venom: a sickly green that glows
    "venom": ["#12260f", "#1f4517", "#2f6a1f", "#4c9a2a", "#7cc63c", "#b6ea6a", "#ecffc2"],
}

R = Rig(density=4, bone_style="spine")
part, bone, card = R.part, R.bone, R.card

G = 24.0                                    # the grip (Minecraft y = 0)
BUTT, FLETCH_TOP, SHAFT_TOP, HEAD0, TIP = -6.75, -0.75, 6.5, 6.75, 11.5


def flip(art):
    return [row[::-1] for row in art]


# ======================================================================= the spine shaft
bone("dart", None, at=(0, G, 0))
part("shaft", "dart", [0.75, SHAFT_TOP - BUTT - 0.5, 0.75], "spine", centre=(0, G + (SHAFT_TOP + BUTT + 0.5) / 2, 0))
# the grip: a turn of kelp twine where the fingers go, a knot, and a lashing under the head
part("grip", "dart", [1.0, 2.25, 1.0], "twine", centre=(0, G + 0.375, 0))
part("grip_knot", "grip", [0.5, 0.5, 0.5], "twine_knot", centre=(0.45, G + 1.4, 0.45), rot=(0, 45, 0))
part("lashing", "dart", [1.0, 0.5, 1.0], "twine", centre=(0, G + SHAFT_TOP - 0.25, 0))

# ======================================================================= the venom sac, lashed on under the head
# a bulb (a diamond core with smaller caps above and below, so it reads round), a strap of twine round its waist, a
# drop of venom beading underneath
SAC = G + 4.5
part("venom_sac", "dart", [1.5, 1.25, 1.5], "venom", centre=(0, SAC, 0), rot=(0, 45, 0))
part("venom_cap", "venom_sac", [1.0, 0.5, 1.0], "venom_top", centre=(0, SAC + 0.875, 0), rot=(0, 45, 0))
part("venom_base", "venom_sac", [1.0, 0.5, 1.0], "venom", centre=(0, SAC - 0.875, 0), rot=(0, 45, 0))
part("venom_strap", "venom_sac", [1.25, 0.25, 1.25], "twine", centre=(0, SAC, 0))
card("venom_drop", "venom_sac", [".d.", "dDd", ".d."], "venom_drop", centre=(0.25, SAC - 1.55, 0.6), plane="xy")

# ======================================================================= the barbed head
part("head", "dart", [1.0, 0.75, 1.0], "bone", centre=(0, G + HEAD0 + 0.375, 0), rot=(0, 45, 0))
part("tip", "head", [0.75, 2.0, 0.75], "spine_tip", centre=(0, G + HEAD0 + 1.75, 0), rot=(0, 45, 0))
part("tip_fore", "tip", [0.5, 1.75, 0.5], "spine_tip", centre=(0, G + HEAD0 + 3.6, 0), rot=(0, 45, 0))


def point_art(w=3, h=6):
    """The needle point (image top = the point): a narrowing spike, lit on the left."""
    rows = []
    for y in range(h):
        half = (w / 2) * (y + 1) / h
        row = ""
        for x in range(w):
            d = x - (w - 1) / 2
            row += ("p" if d < 0 else ("q" if d > 0 else "P")) if abs(d) <= half - 0.25 else "."
        rows.append(row)
    rows[0] = "." * (w // 2) + "P" + "." * (w // 2)
    return rows


for k, plane in enumerate(("xy", "yz")):
    card(f"point_{k}", "tip_fore", point_art(), "point", centre=(0, G + TIP - 0.75, 0), plane=plane)

# two pairs of hooked barbs swept back from the head, the lower pair turned a quarter round from the upper
BARB = ["cb.....", ".cbb...", "..cbb..", "...cbB.", "....cbB", ".....cB", "......B"]
for k, (plane, ang, y) in enumerate((("xy", 0, 1.9), ("xy", 180, 1.9), ("yz", 0, 0.9), ("yz", 180, 0.9))):
    off = (0.875, -0.875, 0) if plane == "xy" else (0, -0.875, 0.875)
    card(f"barb_{k}", "tip", BARB if plane == "xy" else flip(BARB), "barb", at=(0, G + HEAD0 + y, 0), offset=off,
         plane=plane, rot=(0, ang, 0))

# ======================================================================= the fletching: three pectoral fins
bone("fins", "dart", at=(0, G + FLETCH_TOP, 0))
FIN_W, FIN_H = 14, 26                       # texels: 3.5 x 6.5 px


def fin_art(w, h, seed):
    """A lionfish pectoral fin as a fletching vane. Image column 0 is the shaft side, row 0 the leading (tip-ward)
    end. The fan is banded like the fish's own fins, broad bars of coral and cream across it; darker rays run through
    it from the shaft down and out, and stand out past the ragged trailing edge as spines. Characters: 'a' coral
    membrane, 'b' cream membrane, 'A'/'B' the rays through them, 'l' the lit leading edge, 'e' the shaded trailing
    edge, 'T' a ray's dark tip."""
    rng = random.Random(seed)
    rows = [["."] * w for _ in range(h)]

    def outer(y):                          # how far the fan reaches at row y: a swept leading edge, a round fan
        u = (y + 0.5) / h
        if u < 0.58:
            return 1.0 + (w - 1.5) * math.sin(u / 0.58 * math.pi / 2) ** 1.3
        return 1.5 + (w - 2.0) * (1 - (u - 0.58) / 0.42) ** 1.2

    root = (0.0, -3.0)                      # the rays and bars fan out from just above the fin
    for y in range(h):
        ext = outer(y)
        for x in range(w):
            if x + 0.5 <= ext:
                d = math.hypot(x + 0.5 - root[0], y + 0.5 - root[1])
                rows[y][x] = "a" if int(d / 4.0) % 2 == 0 else "b"
    # rays from the shaft, fanning down and out, every other one longer, poking out past the edge
    for k in range(6):
        ang = math.radians(8 + k * 14.5)    # from almost straight down the shaft to well out
        dx, dy = math.sin(ang), math.cos(ang)
        last = None
        for t in range(1, 3 * (w + h)):
            x, y = int(root[0] + dx * t * 0.5), int(root[1] + dy * t * 0.5)
            if not (0 <= x < w and 0 <= y < h):
                break
            if rows[y][x] == ".":
                if last is not None and k % 2 == 0:
                    rows[y][x] = "T"        # a spine standing out past the membrane
                    nx, ny = int(root[0] + dx * (t + 2) * 0.5), int(root[1] + dy * (t + 2) * 0.5)
                    if 0 <= nx < w and 0 <= ny < h and rows[ny][nx] == ".":
                        rows[ny][nx] = "T"
                break
            if rows[y][x] in "ab":
                rows[y][x] = rows[y][x].upper()
            last = (x, y)
    # edges: the leading edge (top and left of the fan) catches the light, the trailing edge is shaded and ragged
    out = [r[:] for r in rows]
    for y in range(h):
        for x in range(w):
            if rows[y][x] in "ab":
                up = y == 0 or rows[y - 1][x] == "."
                right = x == w - 1 or rows[y][x + 1] == "."
                down = y == h - 1 or rows[y + 1][x] == "."
                if up and y < h * 0.5:
                    out[y][x] = "l"
                elif (down or right) and y > h * 0.45:
                    out[y][x] = "e" if rng.random() < 0.8 else "."
    return ["".join(r) for r in out]


for k, ang in enumerate((0, 120, 240)):
    card(f"fin_{k}", "fins", flip(fin_art(FIN_W, FIN_H, 11 + k)), "fin", at=(0, G + FLETCH_TOP, 0),
         offset=(0, -FIN_H / 8, FIN_W / 8 + 0.3), plane="yz", rot=(0, ang, 0))

# ======================================================================= the nock
part("nock", "dart", [1.0, 0.75, 1.0], "bone", centre=(0, G + BUTT + 0.375, 0))
for s in (1, -1):
    part(f"nock_prong_{'l' if s > 0 else 'r'}", "nock", [0.25, 0.75, 0.75], "bone",
         centre=(0.375 * s, G + BUTT - 0.375, 0))

# ======================================================================= paint
OUT = {"outline": "dark"}
styles = {
    # the spine: maroon / coral / cream bands round a slender ray, lit from above, a dark groove down its front
    "spine": {"ramp": "coral", "tone": 4.6, "brush": {"off": True},
              "rim": {"light_shift": 1.2, "dark_shift": -1.4, **OUT},
              "layers": [{"id": "bands", "op": "stripes", "axis": "y", "period": 1.5, "width": 0.34, "ramp": "cream",
                          "tone": 4.0},
                         {"id": "dark_bands", "op": "stripes", "axis": "y", "period": 1.5, "width": 0.22, "phase": 0.5,
                          "shift": -2.0},
                         {"id": "groove", "op": "band", "axis": "x", "from": -0.2, "to": 0.2, "shift": -0.8,
                          "faces": ["front", "back"]}]},
    "twine": {"ramp": "kelp", "tone": 3.4, "brush": {"off": True},
              "rim": {"light_shift": 1.0, "dark_shift": -1.2, **OUT},
              "layers": [{"id": "turns", "op": "stripes", "axis": [0.45, 1.0, 0.0], "period": 0.5, "width": 0.45,
                          "shift": -1.3, "faces": ["sides"]}]},
    "twine_knot": {"ramp": "kelp", "tone": 4.2, "brush": {"off": True}, "rim": {"light_shift": 1.0, "dark_shift": -1.0}},
    # the venom sac: a glossy green bulb, bright at the top, a wet glint
    "venom": {"ramp": "venom", "tone": 3.0, "light": 0.8, "brush": {"off": True},
              "rim": {"light_shift": 1.6, "dark_shift": -1.2, **OUT},
              "layers": [{"id": "fill_up", "op": "gradient", "axis": "y", "amount": 1.2},
                         {"id": "glint", "op": "gloss", "post": True, "density": 0.5, "shift": 2.0}]},
    "venom_top": {"ramp": "venom", "tone": 4.0, "light": 0.8, "brush": {"off": True},
                  "rim": {"light_shift": 1.4, "dark_shift": -1.0, **OUT}},
    "venom_drop": {"ramp": "venom", "tone": 5.0, "brush": {"off": True}, "art_key": {"d": "venom:4", "D": "venom:6"}},
    "bone": {"ramp": "bone", "tone": 3.6, "brush": {"off": True},
             "rim": {"light_shift": 1.2, "dark_shift": -1.4, **OUT},
             "layers": [{"id": "grain", "op": "stripes", "axis": "y", "period": 0.5, "width": 0.25, "shift": -0.5,
                         "faces": ["sides"]}]},
    # the head's spike: bleached spine with a venom groove up each face
    "spine_tip": {"ramp": "bone", "tone": 4.0, "brush": {"off": True},
                  "rim": {"light_shift": 1.4, "dark_shift": -1.4, **OUT},
                  "layers": [{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.0},
                             {"id": "groove", "op": "band", "axis": "x", "from": -0.25, "to": 0.25, "ramp": "venom",
                              "tone": 2.4, "faces": ["front", "back", "left", "right"]}]},
    "point": {"ramp": "bone", "tone": 4.5, "brush": {"off": True},
              "art_key": {"p": "bone:5", "P": "bone:4", "q": "bone:3"}},
    "barb": {"ramp": "bone", "tone": 4.0, "brush": {"off": True}, "art_key": {"c": "bone:5", "b": "bone:4", "B": "bone:2"}},
    "fin": {"ramp": "veil", "tone": 2.5, "brush": {"off": True},
            "art_key": {"a": "coral:5", "A": "coral:3", "b": "cream:4", "B": "veil:2", "l": "veil:4", "e": "coral:2",
                        "T": "coral:1"}},
}

ANIM = {"idle": {"length": 2.0, "loop": True, "tracks": [
    osc("fins", "y", 4, 1, 0.0),
    osc("fin_0", "y", 5, 2, 0.0), osc("fin_1", "y", 5, 2, 0.33), osc("fin_2", "y", 5, 2, 0.66),
    osc("venom_sac", None, [0.05, 0.05, 0.05], 1, 0.2, ch="scale")]}}

spec = {
    "name": "Lionfish Dart",
    "description": "The Winterworks Lionfish Dart: a slender venomous lionfish spine banded maroon, coral and cream, "
                   "a kelp-twine grip, a barbed head of bleached spine with a venom groove, a glowing venom sac, and "
                   "three striped pectoral fins as fletching. Minecraft pixel units, density 4; the grip at the root "
                   "joint, the point up.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": 4,
    "grounded": False,
    "budget": {"tris": 400, "colors": 48},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
    "minecraft": {"fps": 20, "glow_parts": ["venom_sac", "venom_cap", "venom_base", "venom_drop"]},
    "render": {"background": "#1e3a44", "hero": [-34, 16], "shadow": 0.3},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}


# ======================================================================= the 16 x 16 icon
def hexrgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def C(ref):
    ramp, i = ref.split(":")
    return RAMPS[ramp][int(i)]


# Hand-placed, the point at the top right, the fins at the bottom left (the vanilla arrow's diagonal, one row up so the
# lower fin has room). The shaft is two pixels: its upper-left pixel (x + y = 14) lit, the one to its right shaded.
# Light from the top left. An outline in the dart's own darkest maroon goes round it all.
GRID = [   # '.' empty (the outline is added round everything)
    "...............P",
    "..............Pq",
    "...........B.hq.",
    "............hq..",
    "...........kK.B.",
    ".........VWVv...",
    "........vVvg....",
    "........Rr.d....",
    ".......Cc.......",
    "......kK........",
    "...l.kK.........",
    "..alRre.........",
    ".laCcfee........",
    "llRreffe........",
    "aNnfee..........",
    "N...............",
]
ICON_KEY = {
    "o": "coral:0",                                                                   # outline: the darkest maroon
    "P": "bone:5", "q": "bone:3", "h": "bone:4", "B": "bone:2",                       # the point, head and barbs
    "V": "venom:5", "W": "venom:6", "v": "venom:3", "g": "venom:2", "d": "venom:4",   # the venom sac and its drop
    "C": "cream:4", "c": "cream:2",                                                   # cream bands
    "R": "coral:6", "r": "coral:4",                                                   # coral bands
    "k": "kelp:4", "K": "kelp:2",                                                     # the twine
    "l": "cream:5", "b": "cream:4", "a": "coral:5", "f": "cream:3", "e": "coral:3", "T": "coral:2",   # the fins
    "N": "bone:4", "n": "bone:2",                                                     # the nock
}


def icon_grid():
    g = [list(row) for row in GRID]
    assert len(g) == 16 and all(len(r) == 16 for r in g)
    out = [r[:] for r in g]
    for y in range(16):
        for x in range(16):
            if g[y][x] == "." and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] != "."
                                      for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = "o"
    return ["".join(r) for r in out]


def icon_image():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(icon_grid()):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), hexrgb(C(ICON_KEY[ch])) + (255,))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "lionfish_dart.json"))
    ap.add_argument("--preview", default=None)
    ap.add_argument("--icon-dir", default=ITEM_DIR)
    a = ap.parse_args()
    dump(spec, a.out)
    im = icon_image()
    os.makedirs(a.icon_dir, exist_ok=True)
    path = os.path.join(a.icon_dir, "lionfish_dart.png")
    im.save(path)
    print(path)
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        big = im.resize((128, 128), Image.NEAREST)
        sheet = Image.new("RGBA", (160, 160), (30, 58, 68, 255))
        sheet.alpha_composite(big, (16, 16))
        sheet.save(os.path.join(a.preview, "lionfish_dart_icon_x8.png"))
        print(os.path.join(a.preview, "lionfish_dart_icon_x8.png"))


if __name__ == "__main__":
    main()
