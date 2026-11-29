"""Builds examples/netherite_spear.json (the Netherite Spear held in 3D, Winterworks 0.4, mods/winterworks/docs/
FIXES_0_4.md "Piglins, hoglins and the Withered Commander") and its 16 x 16 icon item/netherite_spear_icon.png.

    python examples/src/netherite_spear.py                   # the spec and the icon (written into the mod)
    python examples/src/netherite_spear.py --preview DIR     # also the icon at 8x in DIR

The Withered Commander's spear, as the player holds it: a long shaft of blackened netherite with gold bands and a
crimson-leather grip between two gold rings, a gold ferrule and butt spike, a gold collar and a netherite socket with
two small gold lugs (wings), and a leaf blade with a honed edge and a gold midline inlay on a diamond midrib. A small
crimson swallow-tailed pennant with a gold hem and spearhead mark hangs under the socket. About 41.5 px long, the blade
3 px across. No glow.

Held like a trident: the hand holds the shaft at the root joint `spear`, which sits at lowpix (0, 24, 0) = Minecraft
model (0, 0, 0). The spear stands straight up from there (lowpix +Y, Minecraft -Y): 25 px of shaft, socket and blade
above the hand, 16.5 px of shaft and butt below it. The blade's broad face lies in the XY plane (facing +-Z), like
the trident's prongs. Units are Minecraft pixels, density 4 (four texels per pixel), every box size a multiple of
0.25. Bones: spear (root), pennant (a card, child of spear). Clip: idle (2 s loop: the pennant flutters).

Suggested item model (models/item/netherite_spear.json: "parent": "minecraft:builtin/entity", "gui_light": "front"),
for a renderer that draws the model with the grip at the item origin and the blade up, i.e. in render():
`pose.translate(0.5f, 0.5f, 0.5f); pose.scale(1f, -1f, -1f);` then the model in Minecraft model space. Held like the
vanilla trident (the hand grips where the trident's hand does), long, the 3D model in the GUI too:

    thirdperson_righthand  rotation [0, 60, 0]     translation [0, 0, 1]       scale 1
    thirdperson_lefthand   rotation [0, 60, 0]     translation [0, 0, 1]       scale 1
    firstperson_righthand  rotation [0, -90, 35]   translation [5, -1, 0]      scale 1
    firstperson_lefthand   rotation [0, 90, -35]   translation [5, -1, 0]      scale 1
    gui                    rotation [20, 0, -45]   translation [-1.5, -1.4, 0] scale 0.5
    ground                 rotation [90, 0, 0]     translation [0, 2, -1.5]    scale 0.4
    fixed                  rotation [-20, 180, -45] translation [1.5, -1.4, 0] scale 0.5
    head                   rotation [0, 180, 0]    translation [0, 13, 7]      scale 1
"""
import argparse
import copy
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, osc  # noqa: E402
from withered_commander import RAMPS, SPEAR_STYLES, STYLES, leaf_blade, pennant  # noqa: E402

ITEM_DIR = os.path.join(ROOT, "mods", "winterworks", "src", "main", "resources", "assets", "winterworks", "textures",
                        "item")

# ======================================================================= the 3D spear
R = Rig(density=4, bone_style="spear_shaft")
part, bone, card = R.part, R.bone, R.card

G = 24.0                                    # the grip (Minecraft y = 0)
BUTT, SHAFT_TOP, SOCK, TIP = -16.5, 15.5, 18.0, 25.0
bone("spear", None, at=(0, G, 0))
part("shaft", "spear", [1, SHAFT_TOP - (BUTT + 2.0), 1], "spear_shaft",
     centre=(0, G + (SHAFT_TOP + BUTT + 2.0) / 2, 0))
# the grip: crimson leather wound between two gold rings
part("grip", "spear", [1.5, 5, 1.5], "grip", centre=(0, G, 0))
for k, y in enumerate((-2.75, 2.75)):
    part(f"grip_ring_{k}", "spear", [1.75, 0.5, 1.75], "gold", centre=(0, G + y, 0))
for k, y in enumerate((-9.0, 8.0, 12.0)):
    part(f"band_{k}", "spear", [1.5, 0.75, 1.5], "gold", centre=(0, G + y, 0))
# the butt: a gold ferrule and a short square spike, turned 45 degrees
part("ferrule", "spear", [1.5, 1.25, 1.5], "gold", centre=(0, G + BUTT + 1.375, 0))
part("butt", "spear", [0.75, 1.5, 0.75], "gold_tip", centre=(0, G + BUTT + 0.0, 0), rot=(0, 45, 0))
part("butt_tip", "butt", [0.5, 0.75, 0.5], "gold_tip", centre=(0, G + BUTT - 0.25, 0), rot=(0, 45, 0))
# the head: a gold collar, a netherite socket, two small gold lugs (wings) swept up
part("collar", "spear", [2, 0.75, 2], "gold", centre=(0, G + SHAFT_TOP + 0.375, 0))
part("socket", "spear", [1.5, 2, 1.5], "spear_socket", centre=(0, G + SHAFT_TOP + 1.5, 0), rot=(0, 45, 0))
for s, n in ((1, "l"), (-1, "r")):
    lug = part(f"lug_{n}", "spear", [0.75, 1.25, 0.5], "gold", at=(s * 0.7, G + SHAFT_TOP + 1.0, 0),
               offset=(0, 0.5, 0), rot=(0, 0, -s * 58))
    part(f"lug_{n}_tip", lug["id"], [0.5, 0.75, 0.5], "gold_tip", rel=(0, 1.25, 0), rot=(0, 0, s * 18))
# the leaf blade: a diamond midrib and the leaf (an alpha-cut card in the XY plane: honed edge, gold midline)
part("midrib", "spear", [0.5, TIP - SOCK - 0.5, 0.5], "spear_rib", centre=(0, G + (SOCK + TIP - 0.5) / 2, 0),
     rot=(0, 45, 0))
card("blade", "spear", leaf_blade(12, int(round((TIP - SOCK) * 4)), inlay=2.5), "spear_blade",
     centre=(0, G + (SOCK + TIP) / 2, 0), plane="xy")
# the pennant under the socket, hanging off the -X side
card("pennant", "spear", pennant(9, 15), "pennant", at=(-0.6, G + SHAFT_TOP - 0.5, 0), offset=(-1.125, -1.875, 0),
     plane="xy")

# ======================================================================= palette and paint
ramps = {k: RAMPS[k] for k in ("netherite", "gold", "crimson", "leather")}
styles = copy.deepcopy(SPEAR_STYLES)
styles.update({k: copy.deepcopy(STYLES[k]) for k in ("gold", "gold_tip", "grip")})
styles["spear_shaft"]["layers"][0].update({"period": 1.25, "width": 0.25})
styles["grip"]["layers"][0].update({"period": 0.75, "width": 0.4})

ANIM = {"idle": {"length": 2.0, "loop": True, "tracks": [
    osc("pennant", "y", 18, 2, 0.0), osc("pennant", "z", 5, 1, 0.3)]}}

spec = {
    "name": "Netherite Spear",
    "description": "The Winterworks Netherite Spear (the Withered Commander's): a long blackened-netherite shaft with "
                   "gold bands and a crimson-leather grip, a gold butt spike, a gold collar and lugs, a leaf blade "
                   "with a honed edge and a gold midline, a crimson pennant. Minecraft pixel units, density 4; the "
                   "grip at the root joint, held like a trident.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": 4,
    "grounded": False,
    "budget": {"tris": 500, "colors": 48},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
    "brush": {"flow": "long", "length": 1.0, "width": 0.25, "rough": 0.4, "overshoot": 0.3,
              "textures": {"netherite": "metal", "gold": "metal", "crimson": "cloth", "leather": "leather"}},
    "minecraft": {"fps": 20},
    "render": {"background": "#3a2a2e", "hero": [-34, 16], "shadow": 0.3},
    "palette": {"ramps": ramps},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}


# ======================================================================= the 16 x 16 icon
OUTLINE = "netherite:0"


def C(ref):
    ramp, i = ref.split(":")
    return RAMPS[ramp][int(i)]


# Hand-placed on the vanilla tool diagonal, the butt spike at the bottom left, the blade at the top right: a leaf blade
# with a honed lit edge, a gold midline and a dark lower half; gold lugs and collar; a little crimson swallow-tailed
# pennant with a gold hem and mark hanging under the collar; the shaft (lit upper-left pixel, shaded right), a gold
# band, the crimson-leather grip between gold rings, the gold ferrule and spike. Light from the top left; an outline in
# the darkest netherite goes round it all ('.' empty: the outline is added).
GRID = [
    "...............E",
    "..............ED",
    "............EBDk",
    "...........EGDk.",
    "..........YNnY..",
    "..........Yy....",
    ".........NnYYY..",
    "........Nn.CcK..",
    ".......Yy..CHK..",
    "......Ll...C.K..",
    ".....Ll.........",
    "....Yy..........",
    "...Nn...........",
    "..Nn............",
    ".Yy.............",
    "Y...............",
]
KEY = {
    "E": "netherite:11", "B": "netherite:9", "D": "netherite:5", "k": "netherite:2", "G": "gold:7",   # the blade
    "N": "netherite:7", "n": "netherite:3",                                          # the shaft and socket
    "Y": "gold:7", "y": "gold:4", "H": "gold:8",                                     # gold: lugs, collar, bands, the mark
    "C": "crimson:7", "c": "crimson:5", "K": "crimson:3",                            # the pennant
    "L": "leather:6", "l": "leather:3",                                              # the grip
}


def icon():
    g = [list(row) for row in GRID]
    assert len(g) == 16 and all(len(r) == 16 for r in g)
    out = [r[:] for r in g]
    for y in range(16):
        for x in range(16):
            if g[y][x] == "." and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and g[y + dy][x + dx] != "."
                                      for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = "o"
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(out):
        for x, ch in enumerate(row):
            if ch != ".":
                c = C(OUTLINE if ch == "o" else KEY[ch])
                im.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "netherite_spear.json"))
    ap.add_argument("--preview", default=None)
    ap.add_argument("--icon-dir", default=ITEM_DIR)
    a = ap.parse_args()
    dump(spec, a.out)
    im = icon()
    os.makedirs(a.icon_dir, exist_ok=True)
    path = os.path.join(a.icon_dir, "netherite_spear_icon.png")
    im.save(path)
    print(path)
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        big = im.resize((128, 128), Image.NEAREST)
        sheet = Image.new("RGBA", (160, 160), (58, 42, 46, 255))
        sheet.alpha_composite(big, (16, 16))
        sheet.save(os.path.join(a.preview, "netherite_spear_icon_x8.png"))
        print(os.path.join(a.preview, "netherite_spear_icon_x8.png"))


if __name__ == "__main__":
    main()
