"""Builds examples/monolith_wand.json: the Monolith Wand (Winterworks "Living End" gear; a 3D weapon in the hands, on
the ground and in item frames, its 16 x 16 icon in slots: mods/winterworks/docs/ROUND_2.md section 2).

    python examples/src/monolith_wand.py [examples/monolith_wand.json] [--preview DIR]

writes the spec and the 16 x 16 icon textures/item/monolith_wand_icon.png (an 8x preview in DIR).

Exported into the mod with a fixed hash seed (PYTHONHASHSEED=0):

    python -m lowpix mc export examples/monolith_wand.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/monolith_wand

A staff that carries a splinter of the Monolith. The shaft is a void rod (violet-black, a drifting nebula, pin-prick
stars) with a grip wound in dark chorus cord, banded by two rings of meteorite crust with molten seams glowing through;
under the grip a crusted pommel and the glowing meteorite core turned on its point like a gem. At the top a flared
crust cup holds four meteorite talons that curve up and in like a cage, their tips white-hot, and in the cage floats
the splinter: a little stepped obsidian monolith with crying-obsidian veins and the Monolith's eye on each of its four
faces (a heavy lid, a violet iris in rings, a dark slit pupil, a bright catch-light), amid orbiting meteorite embers.

The hand holds the shaft at the root joint, which sits at lowpix (0, 24, 0) = Minecraft model (0, 0, 0); the wand
stands straight up from there (lowpix +Y, Minecraft -Y), one eye looks forward (lowpix +Z, Minecraft -Z). Units are
Minecraft pixels, density 2 (two texels per pixel), every box size a multiple of 0.5.

Contract (mods/winterworks/docs/END_UPDATE.md sections 11 and 16; client.endgear.MonolithWandRenderer). Bones: rod
(root: shaft, grip, bands, pommel), head (the cup and the talons claw_0..3, on top of the rod), eye (the splinter
inside them: eye_ball and its cap), embers (the orbiting embers ember_0..5, a child of head). Extra: pommel_tip (the
core). Glow: the eyes, the veins, the stars, every molten texel (seams, talon tips, the core, the hot embers). Clip:
idle (4 s loop: the splinter bobs, throbs and turns a quarter round so each eye takes a turn looking out, the embers
circle it, the talons breathe, the hot chips pulse).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_vanilla_kit import ROOT, Rig, dump, euler, osc, ramps, rot_matrix, spin  # noqa: E402
import weapon_icons  # noqa: E402

D = 2
R = Rig(density=D, bone_style="crust")
part, bone = R.part, R.bone


def lean(a, deg, twist=0.0):
    """A world rotation that tips +Y `deg` degrees out toward compass angle `a` (degrees, 0 = +Z, 90 = +X), after a
    `twist` about the part's own long axis."""
    ax, az = math.sin(math.radians(a)), math.cos(math.radians(a))
    return euler(rot_matrix((deg * az, 0, -deg * ax)) @ rot_matrix((0, twist, 0)))


G = 24.0                      # the grip (Minecraft y = 0)
bone("rod", None, at=(0, G, 0))
part("shaft", "rod", [1.5, 19.5, 1.5], "void", centre=(0, G + 1.25, 0))          # y 15.5 .. 35

# ======================================================================= the grip, the bands
part("grip", "rod", [2.0, 5.0, 2.0], "cord", centre=(0, G - 0.5, 0))
for k, y in enumerate((G + 2.5, G - 3.5)):
    part(f"grip_ring_{k}", "rod", [2.5, 0.5, 2.5], "crust_ring", centre=(0, y, 0))
part("band_0", "rod", [2.5, 1.5, 2.5], "crust_band", centre=(0, G + 6.5, 0), rot=(0, 45, 0))
part("band_1", "rod", [2.0, 0.5, 2.0], "crust_ring", centre=(0, G + 8.5, 0))

# ======================================================================= the meteorite-core pommel
PY = G - 7.5
part("pommel", "rod", [2.5, 1.5, 2.5], "crust", centre=(0, PY, 0))
part("pommel_lip", "pommel", [3.0, 0.5, 3.0], "crust_ring", centre=(0, PY + 1.0, 0))
part("pommel_tip", "pommel", [1.5, 1.5, 1.5], "core", centre=(0, PY - 1.6, 0), rot=(35.264, 45, 0))

# ======================================================================= the head: a crust cup and four talons
HY = G + 11.0
bone("head", "rod", at=(0, HY, 0))
part("cup", "head", [3.0, 1.0, 3.0], "crust_band", centre=(0, HY + 0.5, 0))
part("cup_rim", "cup", [4.0, 1.0, 4.0], "crust", centre=(0, HY + 1.5, 0))
part("cup_lip", "cup_rim", [4.5, 0.5, 4.5], "crust_ring", centre=(0, HY + 2.25, 0), rot=(0, 45, 0))
# each talon: three segments curving up and in round the splinter (compass angle, lean of each segment)
for k, a in enumerate((45, 135, 225, 315)):
    ax, az = math.sin(math.radians(a)), math.cos(math.radians(a))
    c0 = part(f"claw_{k}", "head", [1.0, 2.5, 1.0], "talon", at=(1.9 * ax, HY + 2.0, 1.9 * az), offset=(0, 1.0, 0),
              wrot=lean(a, 28, 45))
    c1 = part(f"claw_{k}_mid", c0["id"], [1.0, 2.5, 1.0], "talon", rel=(0, 2.25, 0), offset=(0, 1.0, 0),
              wrot=lean(a, -4, 45))
    part(f"claw_{k}_tip", c1["id"], [0.5, 2.0, 0.5], "talon_tip", rel=(0, 2.25, 0), offset=(0, 0.75, 0),
         wrot=lean(a, -34, 45))

# ======================================================================= the splinter: a little four-eyed monolith
EY = HY + 6.0
bone("eye", "head", at=(0, EY, 0))
part("eye_ball", "eye", [3.5, 5.0, 3.5], "monolith", rel=(0, 0, 0))
part("eye_cap", "eye_ball", [2.5, 1.0, 2.5], "monolith_cap", centre=(0, EY + 3.0, 0))
part("eye_peak", "eye_cap", [1.5, 1.0, 1.5], "monolith_cap", centre=(0, EY + 4.0, 0))
part("eye_base", "eye_ball", [2.5, 0.5, 2.5], "monolith_cap", centre=(0, EY - 2.75, 0))

# ======================================================================= the embers
bone("embers", "head", at=(0, EY, 0))
# (radius, height, size, hot?): white-hot chips and crusted cinders
EMBERS = [(4.0, 1.5, 1.0, True), (4.5, -1.0, 0.5, True), (4.0, 0.5, 1.0, False), (4.5, -2.0, 1.0, True),
          (4.0, 2.5, 0.5, True), (4.5, 0.0, 0.5, False)]
for k, (rr, y, s, hot) in enumerate(EMBERS):
    a = math.radians(60 * k + 25)
    part(f"ember_{k}", "embers", [s, s, s], "ember" if hot else "cinder", rel=(rr * math.sin(a), y, rr * math.cos(a)),
         rot=(35 + 20 * k, 30 * k, 45))

# ======================================================================= palette and paint
RAMPS = ramps("eyeglow", "obsidian", "crying", "void", "star", "meteor", "molten", "chorus")
OUT = {"outline": "dark"}


def paint(ramp, tone, light=1.0, lip=1.2, shade=-1.0, layers=(), **kw):
    """Clean hand-painted texels at density 2: the painted light, a lit lip and a dark outline on shaded edges, no
    dithering and no strokes; markings in `layers`."""
    st = {"ramp": ramp, "tone": tone, "light": light, "brush": {"off": True}, "dither": 0.0,
          "rim": {"light": 1, "dark": 1, "light_shift": lip, "dark_shift": shade, **OUT}, "layers": list(layers)}
    st.update(kw)
    return st


SEAM = {"id": "seam", "op": "band", "axis": "y", "from": -0.25, "to": 0.25, "ramp": "molten", "tone": 3.4,
        "faces": ["sides"], "wobble": 0.3, "wobble_scale": 1.5}
CRUST = [{"id": "clumps", "op": "noise", "scale": 1.2, "amount": 0.9, "octaves": 2},
         {"id": "pits", "op": "spots", "count": 3, "radius": [0.3, 0.45], "shift": -1.4}]
# pin-prick stars up the rod (3 x 39 texels a face): single specks, a few brighter, one twinkle
STARS = ["." * 3] * 39
for _y, _x, _c in ((2, 1, "S"), (6, 0, "s"), (11, 2, "s"), (15, 1, "t"), (16, 1, "s"), (21, 0, "s"), (25, 2, "S"),
                   (29, 1, "s"), (33, 0, "S"), (36, 2, "s")):
    STARS[_y] = STARS[_y][:_x] + _c + STARS[_y][_x + 1:]
# the Monolith's eye, flat on each face of the splinter (7 x 6 texels): a heavy lid, the iris in rings, a slit pupil,
# a catch-light; the lower lid lit violet
EYE = [".kkkkk.",
       "kkaaakk",
       "kabWbak",
       "kbcpcbk",
       ".kbpbk.",
       "..kkk.."]
EYE_KEY = {"k": "obsidian:0", "a": "eyeglow:1", "b": "eyeglow:3", "c": "eyeglow:5", "W": "eyeglow:6", "p": "void:0"}
styles = {
    # meteorite crust: scorched warm black-brown in clumps, pitted, a molten seam glowing through
    "crust": paint("meteor", 3.8, layers=CRUST + [SEAM]),
    "crust_band": paint("meteor", 4.2, layers=CRUST + [
        {"id": "seam", "op": "cracks", "scale": 0.6, "width": 0.12, "threshold": 0.5, "ramp": "molten", "tone": 3.8,
         "faces": ["sides", "top"]}]),
    "crust_ring": paint("meteor", 5.0, lip=1.6, layers=[{"id": "clumps", "op": "noise", "scale": 1.0, "amount": 0.6}]),
    # the talons: crust darkening toward the root, a molten crack up the outer face
    "talon": paint("meteor", 4.4, layers=[{"id": "rise", "op": "gradient", "axis": "y", "amount": 1.2},
                                          {"id": "clumps", "op": "noise", "scale": 1.0, "amount": 0.6},
                                          {"id": "crack", "op": "band", "axis": "x", "from": -0.25, "to": 0.25,
                                           "ramp": "molten", "tone": 2.8, "faces": ["front", "back"]}]),
    # white-hot talon tips: rose at the root, orange, gold, white at the point
    "talon_tip": paint("molten", 4.8, light=0.3, lip=1.0, shade=-1.6,
                       layers=[{"id": "heat", "op": "gradient", "axis": "y", "amount": 2.4}], rim={"light": 1, "dark": 0}),
    "core": paint("molten", 5.2, light=0.3, lip=1.2, shade=-1.8, rim={"light": 1, "dark": 1, "light_shift": 1.2,
                                                                       "dark_shift": -1.8}),
    "ember": paint("molten", 5.4, light=0.3, lip=1.2, shade=-1.6, rim={"light": 1, "dark": 0}),
    "cinder": paint("meteor", 3.4, lip=1.6),
    # the void rod: violet-black, a drifting nebula, glowing stars
    "void": paint("void", 2.6, light=0.7, lip=1.2,
                  layers=[{"id": "nebula", "op": "patches", "scale": 1.6, "threshold": 0.5, "shift": 1.6},
                          {"id": "nebula_core", "op": "patches", "scale": 1.6, "threshold": 0.68, "ramp": "chorus",
                           "tone": 3.0}],
                  stamps=[{"faces": ["sides"], "at": [0, 0], "art": STARS,
                           "key": {"s": "star:1", "S": "star:2", "t": "star:3"}}]),
    # the grip: dark chorus cord wound in diagonal turns
    "cord": paint("chorus", 2.4, lip=1.4, layers=[
        {"id": "turns", "op": "stripes", "axis": [0.5, 1.0, 0.0], "period": 1.0, "width": 0.45, "shift": -1.4,
         "faces": ["sides"]},
        {"id": "sheen", "op": "stripes", "axis": [0.5, 1.0, 0.0], "period": 1.0, "width": 0.15, "phase": 0.55,
         "shift": 1.4, "faces": ["sides"]}]),
    # the splinter: obsidian streaked with glowing crying-obsidian veins, the Monolith's eye on every face
    "monolith": paint("obsidian", 3.6, lip=1.8, shade=-1.0, layers=[
        {"id": "streaks", "op": "patches", "scale": 1.4, "threshold": 0.62, "shift": 1.8},
        {"id": "veins", "op": "cracks", "scale": 0.8, "width": 0.07, "threshold": 0.6, "ramp": "crying", "tone": 4.0,
         "faces": ["sides"]}],
        stamps=[{"faces": ["sides"], "at": [0, 2], "art": EYE, "key": EYE_KEY}]),
    "monolith_cap": paint("obsidian", 4.2, lip=2.0, shade=-1.0, layers=[
        {"id": "streaks", "op": "patches", "scale": 1.2, "threshold": 0.6, "shift": 1.6}]),
}

# ======================================================================= clip
L = 4.0
HOT_EMBERS = [k for k, e in enumerate(EMBERS) if e[3]]
ANIM = {"idle": {"length": L, "loop": True, "tracks": [
    spin("embers", L, 1.0),
    {"part": "eye", "axis": "y", "keys": [[0.0, 0.0], [0.7, 0.0], [1.0, 90.0], [1.7, 90.0], [2.0, 180.0],
                                          [2.7, 180.0], [3.0, 270.0], [3.7, 270.0], [4.0, 360.0]], "ease": "ease"},
    osc("eye", None, [0, 0.35, 0], 1, ch="position"),
    osc("eye", None, [0.06, 0.06, 0.06], 2, 0.2, ch="scale"),
    osc("embers", None, [0, 0.4, 0], 2, 0.3, ch="position"),
] + [osc(f"claw_{k}", "x", 3, 1, k / 4.0) for k in range(4)]
  + [osc(f"ember_{k}", None, [0.25, 0.25, 0.25], 3, k / 6.0, ch="scale") for k in HOT_EMBERS]}}

GLOW = ["pommel_tip"] + [f"ember_{k}" for k in HOT_EMBERS] + [f"claw_{k}_tip" for k in range(4)]
spec = {
    "name": "Monolith Wand",
    "description": "The Winterworks Monolith Wand: a starry void-rod shaft with a chorus-cord grip and molten-seamed "
                   "meteorite bands, a glowing meteorite-core pommel, and a cage of four white-hot meteorite talons "
                   "holding a floating splinter of the Monolith, a stepped obsidian block with a glowing violet eye on "
                   "each face, amid orbiting embers. Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 700, "colors": 64},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.35, "ao": 0.0},
    "minecraft": {"fps": 20, "glow_parts": GLOW, "glow_ramps": ["eyeglow", "crying", "star", "molten"]},
    "render": {"background": "#2a2735", "hero": [-30, 14], "shadow": 0.3},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

# ======================================================================= the 16 x 16 icon
# The staff on the vanilla tool diagonal, the core pommel at the bottom left; at the top right the talon cage (a talon
# each side, white-hot tips) round the splinter, its eye looking out (a dark lid, the violet iris, a slit pupil, a
# catch-light), the crust cup with a molten seam under it; the void rod with a star, a crust band, the chorus-cord grip.
ICON = [
    "............O...",
    ".....e...T.OOQ.T",
    ".........H.kkk.H",
    ".........r.aWa.R",
    "........er.cpc.R",
    ".........r.aba.R",
    ".........rRqqqRR",
    "........VrmrmrR.",
    ".......Vv.......",
    "......rm........",
    ".....Vs.........",
    "....Cc..........",
    "...Cc...........",
    "..rR............",
    ".RR.............",
    "TH..............",
]
ICON_KEY = {
    "O": RAMPS["obsidian"][7], "Q": RAMPS["obsidian"][5], "q": RAMPS["obsidian"][3], "k": RAMPS["obsidian"][0],
    "a": RAMPS["eyeglow"][2], "c": RAMPS["eyeglow"][4], "W": RAMPS["eyeglow"][6], "b": RAMPS["eyeglow"][1],
    "p": RAMPS["void"][0],
    "r": RAMPS["meteor"][6], "R": RAMPS["meteor"][3], "m": RAMPS["molten"][4], "T": RAMPS["molten"][6],
    "H": RAMPS["molten"][3], "e": RAMPS["molten"][5],
    "V": RAMPS["void"][5], "v": RAMPS["void"][3], "s": RAMPS["star"][2],
    "C": RAMPS["chorus"][6], "c2": RAMPS["chorus"][3],
}


def icon_image():
    key = dict(ICON_KEY, c=RAMPS["eyeglow"][4])
    grid = [row.replace("Cc", "CX") for row in ICON]
    key["X"] = ICON_KEY["c2"]
    return weapon_icons.icon(grid, key, RAMPS["obsidian"][0])


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "monolith_wand.json"))
    ap.add_argument("--preview", default=None)
    a = ap.parse_args()
    dump(spec, a.out)
    weapon_icons.save(icon_image(), "monolith_wand_icon", preview=a.preview)
