"""Builds examples/monolith_wand.json: the Monolith Wand (Winterworks "Living End" gear; a 3D item everywhere).

    python examples/src/monolith_wand.py examples/monolith_wand.json

A void rod for a shaft (a sliver of starry night: violet-black, speckled with glowing stars, ringed with violet-gold
bands round the grip) ending below in a faceted obsidian pommel set with a meteorite-core ember, and above in a cage of
four curved obsidian prongs on a collar. In the cage floats one of the Monolith's eyes: a round eyeball (a stepped
sphere of four boxes, pale and shaded, faintly veined toward the back) whose cornea bulges forward under a round
glowing violet iris with a round pupil and a catch-light; round it drift hot embers of meteorite core.

The hand holds the shaft at the root joint, which sits at lowpix (0, 24, 0) = Minecraft model (0, 0, 0); the wand
stands straight up from there (lowpix +Y, Minecraft -Y), the eye looks forward (lowpix +Z, Minecraft -Z). Units are
Minecraft pixels, density 4 (four texels per pixel), every box size a multiple of 0.25.

Contract (mods/winterworks/docs/END_UPDATE.md section 11). Bones: rod (root: shaft, bands, pommel), head (the cage,
on top of the rod), eye (the eye inside it: eye_ball and its bars eye_ball_x, eye_ball_y, eye_ball_z, the last
the bulging cornea with the iris). Extra: embers (the meteorite-core embers, a child of head; glow). Glow: the iris,
embers, the stars and every ember texel. Clip: idle (3 s loop: the eye throbs and bobs, the embers
circle it).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, keys, osc, spin  # noqa: E402
from obsidian_kit import RAMPS, iris_card, scatter  # noqa: E402
import weapon_icons  # noqa: E402

R = Rig(density=4, bone_style="obsidian")
part, bone, card = R.part, R.bone, R.card

G = 24.0                      # the grip (Minecraft y = 0)
bone("rod", None, at=(0, G, 0))
part("shaft", "rod", [1.5, 15.0, 1.5], "void", centre=(0, G + 1.5, 0))          # y 16.5 .. 31.5
for k, (y, w) in enumerate([(G + 3.0, 2.0), (G - 3.0, 2.0)]):
    part(f"band_{k}", "rod", [w, 0.75, w], "gold_band", centre=(0, y, 0))
part("pommel", "rod", [2.5, 2.0, 2.5], "obsidian", centre=(0, G - 7.5, 0), rot=(0, 45, 0))
part("pommel_tip", "pommel", [1.25, 1.25, 1.25], "ember_gem", centre=(0, G - 9.0, 0), rot=(0, 45, 0))

# ======================================================================= the head: collar, four prongs, cap
HY = G + 8.0                  # the top of the shaft
bone("head", "rod", at=(0, HY, 0))
part("collar", "head", [3.0, 1.25, 3.0], "obsidian", centre=(0, HY + 0.25, 0), rot=(0, 45, 0))
part("collar_ring", "collar", [3.5, 0.5, 3.5], "gold_band", centre=(0, HY + 0.75, 0), rot=(0, 45, 0))
for k in range(4):
    a = 45 + 90 * k
    ax, az = math.sin(math.radians(a)), math.cos(math.radians(a))
    # each prong bows out from the collar, then curls back in over the eye
    lo = part(f"prong_{k}", "head", [0.75, 3.5, 0.75], "prong", at=(1.1 * ax, HY + 0.75, 1.1 * az),
              offset=(0, 1.75, 0), wrot=(26 * az, 0, -26 * ax))
    up = part(f"prong_{k}_top", lo["id"], [0.75, 3.25, 0.75], "prong", rel=(0, 3.25, 0), offset=(0, 1.6, 0),
              wrot=(-30 * az, 0, 30 * ax))
    part(f"prong_{k}_barb", lo["id"], [0.5, 1.0, 0.5], "prong_tip", rel=(0, 3.0, 0), offset=(0, 0.4, 0),
         wrot=(48 * az, 0, -48 * ax))
part("cap", "head", [2.0, 1.0, 2.0], "obsidian", centre=(0, HY + 7.25, 0), rot=(0, 45, 0))
part("cap_spike", "cap", [1.0, 1.75, 1.0], "prong_tip", centre=(0, HY + 8.5, 0), rot=(0, 45, 0))

# ======================================================================= the eye and the embers
EY = HY + 3.75
bone("eye", "head", at=(0, EY, 0))
# a round eyeball: a stepped sphere of a 10-texel cube crossed by three 8 x 8 x 12 bars; the forward bar is the
# cornea, bulging a texel out of the ball, with the round iris on its face (white in the corners)
part("eye_ball", "eye", [2.5, 2.5, 2.5], "eye_white", rel=(0, 0, 0))
part("eye_ball_x", "eye_ball", [3.0, 2.0, 2.0], "eye_white", rel=(0, 0, 0))
part("eye_ball_y", "eye_ball", [2.0, 3.0, 2.0], "eye_white", rel=(0, 0, 0))
part("eye_ball_z", "eye_ball", [2.0, 2.0, 3.0], "eye_cornea", rel=(0, 0, 0))
bone("embers", "head", at=(0, EY, 0))
for k, (r, y, sz) in enumerate([(2.2, 1.2, 0.75), (2.4, -0.8, 0.5), (2.1, 0.2, 0.75), (2.5, -1.4, 0.5), (2.0, 1.6, 0.5)]):
    a = math.radians(72 * k + 20)
    part(f"ember_{k}", "embers", [sz, sz, sz], "ember", rel=(r * math.sin(a), y, r * math.cos(a)), rot=(45, 30 * k, 45))

# ======================================================================= palette and paint
ramps = {k: RAMPS[k] for k in ("obsidian", "eye", "sclera", "gold", "void", "star", "ember")}
OBS_RIM = {"light": 1, "dark": 1, "light_shift": 2.4, "dark_shift": -1.0, "outline": "dark"}
GOLD_RIM = {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.8}
GLINT = {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0, "density": 0.5,
         "shift": 2.4, "ramps": ["obsidian"]}
STARS = scatter(6, 60, seed=7, density=0.07, chars="sSt")
IRIS = iris_card(8)
IRIS_KEY = {"o": "eye:1", "i": "eye:3", "I": "eye:4", "J": "eye:5", "c": "eye:5", "p": "obsidian:0", "q": "eye:0",
            "W": "eye:7", "w": "eye:6"}
styles = {
    "obsidian": {"ramp": "obsidian", "tone": 3.6, "rim": OBS_RIM, "brush": {"off": True},
                 "layers": [{"id": "facets", "op": "patches", "scale": 0.8, "threshold": 0.55, "shift": 1.0,
                             "bevel": {"shadow": 1, "highlight": 1, "highlight_shift": 1.8}}, GLINT]},
    # the void rod: violet-black, deepening toward the ends, a drifting nebula band, glowing stars
    "void": {"ramp": "void", "tone": 2.6, "light": 0.5, "brush": {"off": True},
             "rim": {"light": 1, "dark": 1, "light_shift": 1.6, "dark_shift": -1.0},
             "layers": [{"id": "nebula", "op": "patches", "scale": 1.6, "threshold": 0.5, "shift": 1.4},
                        {"id": "swirl", "op": "stripes", "axis": [0.4, 1, 0.3], "period": 3.0, "width": 0.2,
                         "shift": 1.0, "faces": ["sides"]}],
             "stamps": [{"faces": ["sides"], "at": [0, 0], "art": STARS,
                         "key": {"s": "star:1", "S": "star:2", "t": "star:3"}}]},
    "gold_band": {"ramp": "gold", "tone": 4.8, "rim": GOLD_RIM, "brush": {"off": True},
                  "layers": [{"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0,
                              "density": 0.6, "shift": 2.0}]},
    "prong": {"ramp": "obsidian", "tone": 3.8, "rim": OBS_RIM, "brush": {"off": True},
              "layers": [{"id": "rise", "op": "gradient", "axis": "y", "amount": 0.8}, GLINT]},
    "prong_tip": {"ramp": "obsidian", "tone": 5.0, "rim": OBS_RIM, "brush": {"off": True}, "layers": [GLINT]},
    # the whites: pale lilac, lit from the top-left, shading toward the back, a few fine violet veins behind
    "eye_white": {"ramp": "sclera", "tone": 4.6, "light": 0.6, "brush": {"off": True},
                  "rim": {"light": 0, "dark": 0},
                  "layers": [{"id": "back", "op": "gradient", "axis": "z", "amount": 1.4},
                             {"id": "veins", "op": "cracks", "scale": 1.2, "width": 0.05, "threshold": 0.5,
                              "shift": -1.6, "faces": ["back", "sides"], "seed": 4}]},
    # the cornea: the forward bar, its face the round glowing iris (pupil, catch-light) with white in the corners
    "eye_cornea": {"ramp": "sclera", "tone": 4.6, "light": 0.6, "brush": {"off": True},
                   "rim": {"light": 0, "dark": 0},
                   "layers": [{"id": "back", "op": "gradient", "axis": "z", "amount": 1.4}],
                   "stamps": [{"face": "front", "at": "center", "art": IRIS, "key": IRIS_KEY}]},
    "ember": {"ramp": "ember", "tone": 5.0, "light": 0.2, "brush": {"off": True},
              "rim": {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -1.6}},
    "ember_gem": {"ramp": "ember", "tone": 4.4, "light": 0.3, "brush": {"off": True},
                  "rim": {"light": 1, "dark": 1, "light_shift": 1.6, "dark_shift": -1.8}},
}

# ======================================================================= clip
L = 3.0
ANIM = {"idle": {"length": L, "loop": True, "tracks": [
    spin("embers", L, 1.0),
    osc("eye", None, [0, 0.25, 0], 1, ch="position"),
    osc("eye", None, [0.08, 0.08, 0.08], 2, 0.2, ch="scale"),
    osc("eye", "y", 8, 1, 0.5),
    osc("embers", None, [0, 0.3, 0], 2, 0.3, ch="position"),
] + [osc(f"ember_{k}", None, [0.25, 0.25, 0.25], 3, k / 5.0, ch="scale") for k in range(5)]}}

GLOW = ["pommel_tip"] + [f"ember_{k}" for k in range(5)]
spec = {
    "name": "Monolith Wand",
    "description": "The Winterworks Monolith Wand: a starry void-rod shaft with violet-gold bands and an obsidian "
                   "pommel, and an obsidian cage head holding a round Monolith eye with a glowing violet iris amid "
                   "drifting meteorite-core "
                   "embers. Minecraft pixel units, density 4.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": 4,
    "grounded": False,
    "budget": {"tris": 500, "colors": 48},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
    "brush": {"flow": "long", "length": 1.0, "width": 0.25, "rough": 0.4, "overshoot": 0.3,
              "textures": {"obsidian": "crystal", "gold": "metal"}},
    "minecraft": {"fps": 20, "glow_parts": GLOW, "glow_ramps": ["eye", "star", "ember"]},
    "render": {"background": "#2a2735", "hero": [-30, 14], "shadow": 0.3},
    "palette": {"ramps": ramps},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

# ======================================================================= the 16 x 16 icon
# On the vanilla tool diagonal like the blaze rod: the ember gem and obsidian pommel at the bottom left, the starry
# void rod (lit along its upper-left edge) with its two gold bands, the gold collar, and at the top right the
# obsidian cage, its two prongs bowing round the round eye (a pale eyeball, the violet iris, its pupil and a
# catch-light) to meet at the cap and its spike; two embers cling to the cage. The outline is added by weapon_icons
# (a darker shade of each material, never black).
ICON = [
    "..............O.",
    ".........OOoOo..",
    "........OzzzxkF.",
    ".......OzcEexk..",
    "......FOzEpdxk..",
    ".......ozedexk..",
    ".......ooxxxk...",
    "......YGgooo....",
    ".....Vvu........",
    "....YGg.........",
    "...V*u..........",
    "..YGg...........",
    ".Vvu............",
    ".OOk............",
    ".ok.............",
    "F...............",
]
ICON_KEY = {
    # the void rod: violet, lit along its upper-left edge, a star in it
    "V": RAMPS["obsidian"][8], "v": RAMPS["obsidian"][6], "u": RAMPS["obsidian"][5], "*": RAMPS["star"][1],
    # gold: bands and collar
    "Y": RAMPS["gold"][6], "G": RAMPS["gold"][5], "g": RAMPS["gold"][3],
    # obsidian: the pommel, the cage and the cap
    "O": RAMPS["obsidian"][8], "o": RAMPS["obsidian"][6], "k": RAMPS["obsidian"][5],
    # the eye: pale eyeball (lit, shaded), iris (light, dark), pupil, catch-light
    "z": RAMPS["sclera"][6], "x": RAMPS["sclera"][4], "E": RAMPS["eye"][4], "e": RAMPS["eye"][3], "d": RAMPS["eye"][2],
    "p": RAMPS["eye"][0], "c": RAMPS["eye"][7],
    # embers and the ember gem
    "F": RAMPS["ember"][5],
}


def icon_image():
    return weapon_icons.icon(ICON, ICON_KEY)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "monolith_wand.json"))
    ap.add_argument("--preview", default=None, help="also write the icon at 8x into this folder")
    a = ap.parse_args()
    dump(spec, a.out)
    weapon_icons.save(icon_image(), "monolith_wand_icon", preview=a.preview)
