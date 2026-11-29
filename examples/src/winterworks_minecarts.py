"""Builds the Winterworks minecarts (docs/ROUND_2.md section 4): a new 3D model for every vanilla minecart.

    python examples/src/winterworks_minecarts.py            # writes examples/<name>.json for all seven
    python examples/src/winterworks_minecarts.py --mod      # ... and exports them into mods/winterworks

minecart, chest_minecart, furnace_minecart, hopper_minecart, tnt_minecart, command_block_minecart, spawner_minecart.
One running gear and one riveted tub for all of them; each carries its own cargo, seated on the tub's plank floor:

  minecart       an open riveted steel tub with a plank floor and a padded bench (people ride in it)
  chest          a banded oak sea chest with brass corners and a latch, its lid on a hinge
  furnace        a stone firebox with an iron door and a glowing grate, a stubby brass-banded stack, a coal heap
  hopper         a steel funnel with a grate over its mouth, rising out of the tub
  tnt            a crate of dynamite bundles tied with cord, a coiled fuse on top (it glows once lit)
  command block  a copper-cased machine with glowing screens and a little signal lamp on a mast
  spawner        a blackened iron cage holding a slowly turning soul-flame core

Units are Minecraft pixels, density 2. lowpix axes: Y up, the cart runs along Z (it faces +Z), rail top at y = 0.

Contract (client/express/MinecartModels and VanillaCartRenderer): parts `cart` (root bone on the rail), `body`
(bone over the suspension at (0, 5, 0): the renderer bounces, sways and leans it, the wheels stay on the rails),
`wheel_fl` / `wheel_fr` / `wheel_bl` / `wheel_br` (bones on the axles, spun about X by distance travelled; l = +X),
and by cargo: `lid` (chest, hinge at the back edge), `fire` + `grate` (furnace: lit and cold grate, glow), `fuse`
(tnt, glow), `screen` (command block, glow), `core` (spawner: spun about Y, glow). Clips: run (wheels, 1 s = 1 turn),
idle (2 s).
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump  # noqa: E402

# ======================================================================= palette (dark -> light, hue-shifted)
RAMPS = {
    # blued steel plates and the darker iron underneath their paint
    "steel": ["#111318", "#191c23", "#22262f", "#2c313c", "#383e4b", "#464d5b", "#57606e", "#6b7482", "#848c98",
              "#a3a9b2"],
    "iron": ["#0e0e11", "#17171b", "#212126", "#2c2c32", "#38383f", "#46464e", "#56565f", "#6a6a72", "#83838a"],
    # red oxide paint: buffer beams and the trim stripe
    "oxide": ["#1e0b08", "#33120c", "#4a1a10", "#632414", "#7d311a", "#974222", "#ae562c", "#c26e3a"],
    "rust": ["#2a1408", "#43200c", "#5e2f12", "#7a421a", "#955824", "#ad7032"],
    "oak": ["#1c120b", "#2a1b10", "#3a2716", "#4d351e", "#614427", "#775532", "#8e683e", "#a57d4c"],
    "brass": ["#3b2408", "#5e3c0e", "#855a18", "#ab7d26", "#cda040", "#e8c66a", "#faeaa6"],
    "leather": ["#1f110b", "#311b10", "#462716", "#5c351d", "#744526", "#8d5a32"],
    "stone": ["#1d1d20", "#2a2a2e", "#38383d", "#47474c", "#57575c", "#68686d", "#7b7b7f", "#909094", "#a7a7aa"],
    "coal": ["#09090b", "#111114", "#1a1a1e", "#24242a", "#303037", "#3e3e46"],
    "fire": ["#3a0a06", "#6e1508", "#a8260a", "#d8440e", "#f2701c", "#ffa13a", "#ffd06a", "#fff1b8"],
    "dyn": ["#2a0606", "#480a0a", "#6c1010", "#921816", "#b4241d", "#d23b2a", "#e8603c", "#f58c5c"],
    "paper": ["#4c4436", "#6d6350", "#8f846c", "#b0a68a", "#cfc6a8", "#e8e1c8"],
    "cord": ["#2e2214", "#4a3820", "#6a5230", "#8a6e44", "#a88c5c"],
    "copper": ["#2a1209", "#43200f", "#5e2f16", "#7c421e", "#9b5828", "#b97034", "#d38c46", "#e8ad66"],
    "verdigris": ["#173029", "#24493d", "#346452", "#4a8169"],
    "screen": ["#04161a", "#073038", "#0b5560", "#12808a", "#22aeb2", "#52d8d2", "#a6f4ec", "#effffd"],
    "soul": ["#06181e", "#0b3640", "#0f5a66", "#16858e", "#28b2b4", "#5ad8d0", "#a8f4ea", "#f0fffb"],
    "cage": ["#08080a", "#0f0f13", "#17171c", "#202027", "#2b2b33", "#383841", "#474751"],
}

RIM = {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.3, "outline": "dark"}
SOFT_RIM = {"light": 1, "dark": 1, "light_shift": 1.0, "dark_shift": -1.0}
METAL = {"flow": "long", "length": 2.0, "rough": 0.4}

STYLES = {
    # ---- running gear
    "frame": {"ramp": "iron", "tone": 3.0, "rim": RIM, "brush": METAL,
              "layers": [{"id": "bolts", "op": "rivets", "inset": 1, "spacing": 5, "highlight": 1.8, "shadow": -0.9,
                          "min_size": 4, "faces": ["left", "right"]}]},
    "axle": {"ramp": "iron", "tone": 2.0, "rim": RIM, "brush": {"off": True}},
    "tyre": {"ramp": "steel", "tone": 5.5, "brush": {"off": True}, "rim": {"light": 0, "dark": 0}},
    "hub": {"ramp": "brass", "tone": 3.6, "rim": RIM, "brush": {"off": True}},
    "beam": {"ramp": "oxide", "tone": 4.0, "rim": RIM, "brush": METAL,
             "layers": [{"id": "wear", "op": "wear", "width": 1, "density": 0.4, "ramp": "iron", "tone": 2.5},
                        {"id": "bolts", "op": "rivets", "inset": 1, "spacing": 4, "highlight": 1.6, "shadow": -0.8,
                         "min_size": 3, "faces": ["front", "back"]}]},
    "buffer": {"ramp": "steel", "tone": 6.0, "rim": RIM, "brush": {"off": True},
               "layers": [{"id": "face", "op": "panel", "inset": 0, "shift": -0.8, "highlight": 1.4, "shadow": -0.6,
                           "min_size": 3, "faces": ["front", "back"]}]},
    "hook": {"ramp": "iron", "tone": 4.0, "rim": RIM, "brush": {"off": True}},
    # ---- the tub
    "hull": {"ramp": "steel", "tone": 3.8, "rim": RIM, "brush": METAL,
             "layers": [{"id": "seam", "op": "stripes", "axis": "z", "period": 6.0, "width": 0.09, "phase": 0.5,
                         "shift": -1.2, "faces": ["left", "right", "bottom"]},
                        {"id": "bolts", "op": "rivets", "inset": 1, "spacing": 3, "highlight": 1.6, "shadow": -0.8,
                         "faces": ["left", "right"]}]},
    "plate": {"ramp": "steel", "tone": 5.8, "rim": RIM, "brush": METAL,
              "layers": [{"id": "panels", "op": "stripes", "axis": "z", "period": 6.67, "width": 0.08, "phase": 0.5,
                          "shift": -1.6, "faces": ["left", "right"]},
                         {"id": "panel_lip", "op": "stripes", "axis": "z", "period": 6.67, "width": 0.08, "phase": 0.58,
                          "shift": 1.0, "faces": ["left", "right"]},
                         {"id": "ends", "op": "stripes", "axis": "x", "period": 6.0, "width": 0.09, "phase": 0.5,
                          "shift": -1.6, "faces": ["front", "back"]},
                         {"id": "stain", "op": "patches", "scale": 1.6, "threshold": 0.72, "ramp": "rust", "tone": 2.6,
                          "space": "world", "max_light": 0.3},
                         {"id": "wear", "op": "wear", "width": 1, "density": 0.3, "scratches": 0.03, "shift": 1.2},
                         {"id": "grime", "op": "gradient", "axis": "y", "amount": 1.4}]},
    "inner": {"ramp": "steel", "tone": 2.6, "rim": SOFT_RIM, "brush": METAL,
              "layers": [{"id": "grime", "op": "gradient", "axis": "y", "amount": 1.2}]},
    "floor": {"ramp": "oak", "tone": 3.8, "rim": SOFT_RIM, "brush": {"flow": "z", "length": 3.0, "rough": 0.5},
              "layers": [{"id": "planks", "op": "stripes", "axis": "x", "period": 2.6, "width": 0.2, "shift": -1.4,
                          "faces": ["top"]},
                         {"id": "grain", "op": "noise", "scale": 0.7, "amount": 0.5},
                         {"id": "nails", "op": "rivets", "inset": 1, "spacing": 5, "highlight": 1.4, "shadow": 0,
                          "faces": ["top"]}]},
    "lip": {"ramp": "steel", "tone": 7.0, "rim": RIM, "brush": {"off": True},
            "layers": [{"id": "bolts", "op": "rivets", "inset": 1, "spacing": 4, "highlight": 1.6, "shadow": -1.0,
                        "min_size": 2, "faces": ["top"]},
                       {"id": "wear", "op": "wear", "width": 1, "density": 0.45, "shift": 1.4}]},
    "post": {"ramp": "steel", "tone": 5.0, "rim": RIM, "brush": {"off": True},
             "layers": [{"id": "bolts", "op": "rivets", "inset": 0, "spacing": 3, "highlight": 1.8, "shadow": -0.9,
                         "min_size": 2, "faces": ["front", "back", "left", "right"]}]},
    "band": {"ramp": "oxide", "tone": 4.2, "rim": RIM, "brush": METAL,
             "layers": [{"id": "wear", "op": "wear", "width": 1, "density": 0.35, "ramp": "steel", "tone": 3.0}]},
    "plaque": {"ramp": "brass", "tone": 4.0, "rim": RIM, "brush": {"off": True},
               "layers": [{"id": "rim", "op": "panel", "inset": 0, "shift": -1.0, "highlight": 1.2, "shadow": -0.8,
                           "min_size": 3}]},
}

WHEEL_R = 3.5     # wheel radius (px): 14 x 14 texels at density 2
AXLE_Y = 3.5
WHEEL_X = 4.75     # on the rails: the 3D track's rail centre lines are 4.75 px either side of the middle
AXLE_Z = 6.0


def wheel_art(n=14):
    """A spoked iron wheel, drawn texel by texel: punched round, a bright steel tyre with a dark edge, an inner rim,
    eight spokes (lit on their upper-left side) over dark gaps, a brass hub with a highlight."""
    rows = []
    c = n / 2
    for j in range(n):
        row = ""
        for i in range(n):
            x, y = i + 0.5 - c, j + 0.5 - c
            r = math.hypot(x, y)
            a = math.atan2(y, x)
            if r > c:
                ch = "_"
            elif r > c - 0.9:
                ch = "T" if (x + y) > 0 else "U"        # the tyre's outer edge: shaded lower right, lit upper left
            elif r > c - 1.8:
                ch = "t" if (x + y) > 2 else "u"
            elif r > c - 2.5:
                ch = "R"
            elif r < 1.5:
                ch = "h" if (x < 0 and y < 0) else "H"
            elif r < 2.1:
                ch = "R"
            else:
                d = min(abs(((a - k * math.pi / 4) + math.pi) % (2 * math.pi) - math.pi) for k in range(8))
                if d * r < 0.62:
                    ch = "S" if (x + y) < 0 else "s"
                else:
                    ch = "o"
            row += ch
        rows.append(row)
    return rows


def wheel_paint():
    # T/U: tyre edge (shaded/lit), t/u: tyre, R: inner rim, S/s: spokes (lit/shaded), o: the gaps, H/h: brass hub
    key = {"T": "steel:3", "U": "steel:6", "t": "steel:5", "u": "steel:8", "R": "iron:3", "S": "iron:7",
           "s": "iron:5", "o": "iron:0", "H": "brass:3", "h": "brass:6"}
    n = int(WHEEL_R * 4)
    edge = int(round(n * 0.3))
    return {"stamps": [
        {"faces": ["left", "right"], "at": [0, 0], "art": wheel_art(n), "key": key},
        # the tread: punch the corners so the silhouette stays round from every side
        {"faces": ["top", "bottom", "front", "back"], "at": [0, 0],
         "art": ["___"] * edge + ["..."] * (n - 2 * edge) + ["___"] * edge, "key": {}},
    ]}


def running_gear(R):
    """The chassis, axles, wheels and buffers (children of the root `cart`)."""
    part, bone = R.part, R.bone
    bone("cart", None, at=(0, 0, 0))
    for s, x in (("l", 3.0), ("r", -3.0)):   # sole bars, inside the wheels
        part(f"sole_{s}", "cart", [1.5, 2, 17], "frame", centre=(x, 4.0, 0))
    for k, z in enumerate((-AXLE_Z, AXLE_Z)):
        part(f"axle_{k}", "cart", [9, 1, 1], "axle", centre=(0, AXLE_Y, z), hide=["left", "right"])
    for name, sx, sz in (("wheel_fl", 1, 1), ("wheel_fr", -1, 1), ("wheel_bl", 1, -1), ("wheel_br", -1, -1)):
        bone(name, "cart", at=(sx * WHEEL_X, AXLE_Y, sz * AXLE_Z))
        part(name + "_rim", name, [1.5, 2 * WHEEL_R, 2 * WHEEL_R], "tyre", centre=(sx * WHEEL_X, AXLE_Y, sz * AXLE_Z),
             paint=wheel_paint())
        part(name + "_hub", name, [0.5, 1.5, 1.5], "hub", centre=(sx * (WHEEL_X + 1.0), AXLE_Y, sz * AXLE_Z),
             rot=(45, 0, 0))
    for s, z in (("f", 1), ("b", -1)):         # buffer beams with two sprung buffers and a coupling hook
        part(f"beam_{s}", "cart", [11, 2, 1], "beam", centre=(0, 4.5, z * 9.5))
        for side, x in (("l", 3.75), ("r", -3.75)):
            part(f"buffer_{s}{side}", "cart", [2, 2, 1], "buffer", centre=(x, 4.5, z * 10.5))
            part(f"buffer_{s}{side}_stem", "cart", [1, 1, 0.5], "hook", centre=(x, 4.5, z * 10.25))
        part(f"hook_{s}", "cart", [1, 1, 1.5], "hook", centre=(0, 4.5, z * 10.75))


def tub(R, wall_h=6.0, plate="plate", band="band", lip="lip", floor="floor"):
    """The riveted tub on the suspension bone `body`: a narrow hull, a plank floor, walls flared over the wheels, a
    rolled lip, angle-iron corner posts and a painted band. Interior x -6..6, z -9..9, floor top y = 7."""
    part, bone = R.part, R.bone
    bone("body", "cart", at=(0, 5.0, 0))
    part("hull", "body", [7, 2, 18], "hull", centre=(0, 5.0, 0), hide=["top"])
    part("floor", "body", [12, 1, 18], floor, centre=(0, 6.5, 0), hide=["bottom"])
    top = 7 + wall_h
    for s, x in (("l", 6.5), ("r", -6.5)):
        inner = "left" if x > 0 else "right"
        part(f"wall_{s}", "body", [1, wall_h + 1, 20], plate, centre=(x, 6 + (wall_h + 1) / 2, 0),
             paint={"layers": [{"id": "inner", "op": "fill", "ramp": "steel", "tone": 2.4, "faces": [inner]}]})
        part(f"lip_{s}", "body", [2, 1, 21], lip, centre=(x * 1.04, top + 0.5, 0))
        part(f"band_{s}", "body", [0.5, 1.5, 20], band, centre=(x + (0.75 if x > 0 else -0.75), 9.75, 0),
             hide=["left" if x > 0 else "right"])
    for s, z in (("f", 9.5), ("b", -9.5)):
        inner = "back" if z > 0 else "front"
        part(f"end_{s}", "body", [12, wall_h + 1, 1], plate, centre=(0, 6 + (wall_h + 1) / 2, z),
             hide=["left", "right"],
             paint={"layers": [{"id": "inner", "op": "fill", "ramp": "steel", "tone": 2.4, "faces": [inner]}]})
        part(f"lip_{s}", "body", [12, 1, 2], lip, centre=(0, top + 0.5, z * 1.026), hide=["left", "right"])
        part(f"bandend_{s}", "body", [12, 1.5, 0.5], band, centre=(0, 9.75, z + (0.75 if z > 0 else -0.75)),
             hide=["back" if z > 0 else "front", "left", "right"])
    for k, (x, z) in enumerate(((7, 10), (-7, 10), (7, -10), (-7, -10))):
        part(f"post_{k}", "body", [1.5, wall_h + 2.5, 1.5], "post", centre=(x, 5.5 + (wall_h + 2.5) / 2, z))
    # a brass maker's plaque on each side
    for s, x in (("l", 7.25), ("r", -7.25)):
        part(f"plaque_{s}", "body", [0.5, 1.5, 3], "plaque", centre=(x, 11.75, 0), hide=["left" if x > 0 else "right"])
    return top


# ======================================================================= the cargo of each kind
def cargo_minecart(R, st):
    """The plain minecart: a padded leather bench across the middle and a lantern hook."""
    part = R.part
    part("bench", "body", [11, 2, 5], "bench", centre=(0, 8.5, -1.5))
    part("bench_back", "body", [11, 4, 1.5], "bench", centre=(0, 11.0, -4.25), rot=(-10, 0, 0))
    for s, x in (("l", 4.5), ("r", -4.5)):
        part(f"bench_leg_{s}", "body", [1, 1, 4], "frame", centre=(x, 7.25, -1.5))
    st["bench"] = {"ramp": "leather", "tone": 3.6, "rim": SOFT_RIM, "brush": {"flow": "x", "length": 2, "rough": 0.5},
                   "layers": [{"id": "tufts", "op": "rivets", "inset": 1, "spacing": 3, "highlight": -1.4,
                               "shadow": 0.6, "faces": ["top", "front"]},
                              {"id": "piping", "op": "panel", "inset": 0, "shift": 0.8, "highlight": 0.6,
                               "shadow": -0.8, "min_size": 3}]}


def cargo_chest(R, st):
    """A banded oak sea chest along the tub: brass corners, three iron bands, a latch on the +X side."""
    part, bone = R.part, R.bone
    for k, z in enumerate((-4.5, 4.5)):   # two oak chocks lift it so it stands well clear of the rim
        part(f"chock{k}", "body", [11, 2, 2], "chest", centre=(0, 8.0, z))
    part("chest", "body", [9, 6, 13], "chest", centre=(0, 12.0, 0))
    bone("lid", "body", at=(-4.5, 15.0, 0))   # hinged along the -X edge (the latch is on +X); it rattles on bumps
    part("lid_box", "lid", [9.5, 2, 13.5], "chest_lid", centre=(0, 16.0, 0))
    part("lid_top", "lid", [7.5, 1, 12.5], "chest_lid", centre=(0, 17.5, 0))
    for k, z in enumerate((-4.5, 0, 4.5)):
        part(f"chest_band{k}", "body", [9.5, 6.5, 1], "chest_band", centre=(0, 12.25, z), hide=["bottom"])
        part(f"lid_band{k}", "lid", [10, 2.5, 1], "chest_band", centre=(0, 16.25, z))
        part(f"lid_bandt{k}", "lid", [8, 1, 1], "chest_band", centre=(0, 17.75, z))
    for k, (x, z) in enumerate(((4.75, 6.5), (-4.75, 6.5), (4.75, -6.5), (-4.75, -6.5))):
        part(f"chest_corner{k}", "lid", [1, 2.5, 1], "brass_fit", centre=(x, 16.25, z))
    part("latch", "lid", [1, 2, 2], "brass_fit", centre=(5.0, 15.5, 0))
    part("lock", "body", [0.5, 1.5, 1.5], "brass_fit", centre=(4.75, 14.0, 0), hide=["left"])
    st["chest"] = {"ramp": "oak", "tone": 4.4, "rim": RIM, "brush": {"flow": "z", "length": 3, "rough": 0.5},
                   "layers": [{"id": "boards", "op": "stripes", "axis": "y", "period": 2.0, "width": 0.18, "shift": -1.4,
                               "faces": ["left", "right", "front", "back"]},
                              {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.6},
                              {"id": "grime", "op": "gradient", "axis": "y", "amount": 1.2}]}
    st["chest_lid"] = {"ramp": "oak", "tone": 4.8, "rim": RIM, "brush": {"flow": "z", "length": 3, "rough": 0.5},
                       "layers": [{"id": "boards", "op": "stripes", "axis": "x", "period": 2.0, "width": 0.18,
                                   "shift": -1.3, "faces": ["top"]},
                                  {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.6}]}
    st["chest_band"] = {"ramp": "iron", "tone": 3.4, "rim": RIM, "brush": {"off": True},
                        "layers": [{"id": "bolts", "op": "rivets", "inset": 0, "spacing": 3, "highlight": 2.0,
                                    "shadow": -0.8, "min_size": 2, "faces": ["left", "right", "top"]}]}
    st["brass_fit"] = {"ramp": "brass", "tone": 4.0, "rim": RIM, "brush": {"off": True}}


def cargo_furnace(R, st):
    """A stone firebox with an iron door over a glowing grate (+X side), a brass-banded stack, a heap of coal."""
    part = R.part
    part("firebox", "body", [9, 10, 9], "firebox", centre=(0, 12.0, 2.5))
    part("firebox_cap", "body", [10, 1, 10], "firecap", centre=(0, 17.5, 2.5))
    for s, x in (("", 1), ("_r", -1)):   # a fire door on each side
        outer = "right" if x > 0 else "left"
        inner = "left" if x > 0 else "right"
        part("door" + s, "body", [0.5, 2, 4], "door", centre=(x * 4.75, 16.0, 2.5), hide=[inner])
        part("grate" + s, "body", [0.5, 1.5, 4], "grate", centre=(x * 4.75, 14.25, 2.5), hide=[inner],
             paint={"stamps": [{"faces": [outer], "at": [0, 0], "art": ["babababa", "abababab", "babababa"],
                                "key": {"a": "iron:3", "b": "iron:0"}}]})
        part("fire" + s, "body", [0.5, 1.5, 4], "fire", centre=(x * 4.8, 14.25, 2.5), hide=[inner],
             paint={"stamps": [{"faces": [outer], "at": [0, 0], "art": ["babcbabc", "cbcdcbcd", "bdcdbdcd"],
                                "key": {"a": "iron:1", "b": "fire:4", "c": "fire:6", "d": "fire:7"}}]})
    part("stack", "body", [3.5, 5, 3.5], "stack", centre=(0, 20.5, 3.5))
    part("stack_r", "body", [3, 5, 3], "stack", centre=(0, 20.5, 3.5), rot=(0, 45, 0))
    part("stack_band", "body", [4, 1, 4], "brass_band", centre=(0, 21.5, 3.5))
    part("stack_lip", "body", [4.5, 1, 4.5], "stack", centre=(0, 23.5, 3.5))
    part("stack_lip_r", "body", [4, 1, 4], "stack", centre=(0, 23.5, 3.5), rot=(0, 45, 0))
    for k, (x, y, z, w) in enumerate(((2, 11.0, -5.5, 4), (-2, 11.0, -5, 4.5), (0, 13.0, -5.5, 3.5), (3.5, 11.5, -7.5, 2.5),
                                      (-3.5, 11.5, -7.5, 2.5), (0.5, 11.0, -8, 3), (0, 9.0, -6.5, 8))):
        part(f"coal{k}", "body", [w, round(w * 0.75 * 2) / 2 + 0.5, w], "coal", centre=(x, y, z), rot=(0, 25 * k, 8 * (k % 3 - 1)))
    st["firebox"] = {"ramp": "stone", "tone": 4.6, "rim": RIM, "brush": {"flow": "x", "length": 1.5, "rough": 0.5},
                     "layers": [{"id": "bricks", "op": "scales", "along": "x", "size": [3.0, 1.5], "shape": "square",
                                 "gap": 0.25, "highlight": 1.0, "shadow": -1.2, "jitter": 0.5},
                                {"id": "soot", "op": "gradient", "axis": "y", "amount": -1.6}]}
    st["firecap"] = {"ramp": "iron", "tone": 3.6, "rim": RIM, "brush": {"off": True},
                     "layers": [{"id": "bolts", "op": "rivets", "inset": 1, "spacing": 4, "highlight": 1.8,
                                 "shadow": -0.8, "min_size": 2}]}
    st["door"] = {"ramp": "iron", "tone": 4.4, "rim": RIM, "brush": {"off": True},
                  "layers": [{"id": "rivet", "op": "rivets", "inset": 0, "spacing": 0, "highlight": 2.0, "shadow": -0.8,
                              "min_size": 2}]}
    st["grate"] = {"ramp": "iron", "tone": 1.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}}
    st["fire"] = {"ramp": "fire", "tone": 5.0, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "light": 0}
    st["stack"] = {"ramp": "iron", "tone": 3.0, "rim": RIM, "brush": METAL,
                   "layers": [{"id": "soot", "op": "gradient", "axis": "y", "amount": -1.2}]}
    st["brass_band"] = {"ramp": "brass", "tone": 4.2, "rim": RIM, "brush": {"off": True}}
    st["coal"] = {"ramp": "coal", "tone": 2.4, "rim": {"light": 1, "dark": 1, "light_shift": 2.2, "dark_shift": -1.0},
                  "brush": {"off": True},
                  "layers": [{"id": "glint", "op": "speckle", "density": 0.08, "shift": 2.6}]}


def cargo_hopper(R, st):
    """A steel hopper funnel standing in the tub, its wide mouth above the rim, a grate over it."""
    part = R.part
    part("funnel", "body", [11, 4, 15], "funnel", centre=(0, 14.5, 0))
    part("funnel_mid", "body", [8, 4, 11], "funnel_mid", centre=(0, 10.5, 0))
    part("mouth", "body", [9, 0.5, 13], "mouth", centre=(0, 16.25, 0))
    for k, z in enumerate((-4.5, -1.5, 1.5, 4.5)):
        part(f"grate{k}", "body", [9, 0.5, 0.5], "grate_bar", centre=(0, 16.75, z))
    part("grate_spine", "body", [0.5, 0.5, 13], "grate_bar", centre=(0, 16.75, 0))
    for k, (x, z) in enumerate(((5.75, 7.75), (-5.75, 7.75), (5.75, -7.75), (-5.75, -7.75))):
        part(f"funnel_corner{k}", "body", [1, 4.5, 1], "post", centre=(x, 14.75, z))
    st["funnel"] = {"ramp": "steel", "tone": 5.4, "rim": RIM, "brush": METAL,
                    "layers": [{"id": "hazard", "op": "stripes", "axis": [1, 1, 1], "period": 2.0, "width": 0.5,
                                "ramp": "brass", "tone": 4.0, "faces": ["left", "right", "front", "back"],
                                "range": [-99, 99]},
                               {"id": "hazard_band", "op": "band", "axis": "y", "from": -1.0, "to": -0.25,
                                "ramp": "steel", "tone": 5.0},
                               {"id": "bolts", "op": "rivets", "inset": 1, "spacing": 3, "highlight": 1.6,
                                "shadow": -0.9, "faces": ["left", "right", "front", "back"]},
                               {"id": "wear", "op": "wear", "width": 1, "density": 0.4, "ramp": "iron", "tone": 2.5}]}
    st["funnel_mid"] = {"ramp": "steel", "tone": 3.6, "rim": RIM, "brush": METAL}
    st["mouth"] = {"ramp": "iron", "tone": 0.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "light": 0.3}
    st["grate_bar"] = {"ramp": "steel", "tone": 6.5, "rim": RIM, "brush": {"off": True}}


def cargo_tnt(R, st):
    """A crate of dynamite: bundles of red sticks tied with cord standing in a slatted crate, a coiled fuse on top."""
    part = R.part
    part("crate", "body", [10, 4, 15], "crate", centre=(0, 9.0, 0))
    for k, (x, z) in enumerate(((-2.25, -4.5), (2.25, -4.5), (-2.25, 0.5), (2.25, 0.5), (-2.25, 5.5), (2.25, 5.5))):
        h = 9 if k % 3 != 1 else 9.5
        part(f"sticks{k}", "body", [4, h, 4], "dynamite", centre=(x, 8 + h / 2, z))
        part(f"cord{k}", "body", [4.5, 1, 4.5], "cord", centre=(x, 14.5, z))
        part(f"cap{k}", "body", [3, 0.5, 3], "dyn_cap", centre=(x, 8 + h + 0.25, z))
    part("fuse", "body", [1, 1, 9], "fuse", centre=(0, 18.0, 0.5))
    part("fuse_coil", "body", [2.5, 1, 2.5], "fuse", centre=(0, 18.0, -4.5), rot=(0, 45, 0))
    part("warning_l", "body", [0.5, 3, 5], "warning", centre=(7.5, 11.0, -5), hide=["left"])
    part("warning_r", "body", [0.5, 3, 5], "warning", centre=(-7.5, 11.0, -5), hide=["right"])
    st["crate"] = {"ramp": "oak", "tone": 4.6, "rim": RIM, "brush": {"flow": "z", "length": 3, "rough": 0.5},
                   "layers": [{"id": "slats", "op": "stripes", "axis": "y", "period": 2.0, "width": 0.25, "shift": -1.5},
                              {"id": "nails", "op": "rivets", "inset": 0, "spacing": 4, "highlight": 1.4,
                               "shadow": -0.8, "min_size": 3},
                              {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.5}]}
    st["dynamite"] = {"ramp": "dyn", "tone": 4.4, "rim": RIM, "brush": {"flow": "y", "length": 2, "rough": 0.4},
                      "layers": [{"id": "sticks", "op": "stripes", "axis": "x", "period": 1.0, "width": 0.25,
                                  "shift": -1.6, "faces": ["front", "back"]},
                                 {"id": "sticks2", "op": "stripes", "axis": "z", "period": 1.0, "width": 0.25,
                                  "shift": -1.6, "faces": ["left", "right"]},
                                 {"id": "label", "op": "band", "axis": "y", "from": 0.25, "to": 0.6, "ramp": "paper",
                                  "tone": 3.6, "faces": ["sides"]}]}
    st["dyn_cap"] = {"ramp": "dyn", "tone": 3.0, "rim": RIM, "brush": {"off": True},
                     "stamps": [{"faces": ["top"], "at": "center", "art": ["ab", "ba"], "key": {"a": "dyn:6", "b": "dyn:2"}}]}
    st["cord"] = {"ramp": "cord", "tone": 2.6, "rim": RIM, "brush": {"off": True},
                  "layers": [{"id": "twist", "op": "stripes", "axis": [1, 1, 1], "period": 1.0, "width": 0.4,
                              "shift": 1.2}]}
    st["fuse"] = {"ramp": "cord", "tone": 1.6, "rim": RIM, "brush": {"off": True},
                  "layers": [{"id": "twist", "op": "stripes", "axis": [1, 0, 1], "period": 1.0, "width": 0.4,
                              "shift": 1.0}]}
    st["warning"] = {"ramp": "paper", "tone": 4.4, "rim": RIM, "brush": {"off": True},
                     "stamps": [{"faces": ["left", "right"], "at": [0, 0],
                                 "art": ["dddddddddd", "dppppppppd", "dpXpXXpXpd", "dpXXpXpXpd", "dpXpXpXXpd",
                                         "dddddddddd"],
                                 "key": {"d": "dyn:4", "p": "paper:4", "X": "dyn:1"}}]}


def cargo_command(R, st):
    """A copper-cased machine: riveted panels, a glowing screen on each side, a signal lamp on a little mast."""
    part = R.part
    part("console", "body", [10, 9, 14], "console", centre=(0, 11.5, 0))
    part("console_top", "body", [9, 1, 13], "console_top", centre=(0, 16.5, 0))
    part("screen", "body", [0.5, 2.5, 8], "screen", centre=(5.0, 14.25, 0))
    part("screen_r", "body", [0.5, 2.5, 8], "screen", centre=(-5.0, 14.25, 0))
    part("screen_f", "body", [6, 2.5, 0.5], "screen", centre=(0, 14.25, 7.0))
    part("mast", "body", [1, 4, 1], "hook", centre=(2.5, 19.0, -4.5))
    part("lamp", "body", [2, 2, 2], "lamp", centre=(2.5, 22.0, -4.5))
    for k, z in enumerate((-4, 4)):
        part(f"knob{k}", "body", [1.5, 1, 1.5], "brass_fit", centre=(-2.5, 17.5, z), rot=(0, 45, 0))
    part("vent", "body", [4, 0.5, 5], "vent", centre=(-1, 17.0, 0))
    st["console"] = {"ramp": "copper", "tone": 4.6, "rim": RIM, "brush": METAL,
                     "layers": [{"id": "panel", "op": "panel", "inset": 1, "shift": -1.4, "highlight": 1.2,
                                 "shadow": -1.0},
                                {"id": "bolts", "op": "rivets", "inset": 0, "spacing": 4, "highlight": 1.6,
                                 "shadow": -0.8},
                                {"id": "verdigris", "op": "patches", "scale": 1.2, "threshold": 0.7, "ramp": "verdigris",
                                 "tone": 2.4, "space": "world", "max_light": 0.2},
                                {"id": "grime", "op": "gradient", "axis": "y", "amount": 1.0}]}
    st["console_top"] = {"ramp": "copper", "tone": 5.4, "rim": RIM, "brush": METAL}
    st["screen"] = {"ramp": "screen", "tone": 4.0, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}, "light": 0,
                    "layers": [{"id": "scan", "op": "stripes", "axis": "y", "period": 1.0, "width": 0.5, "shift": -1.2},
                               {"id": "frame", "op": "panel", "inset": 0, "shift": -3.0, "highlight": 0, "shadow": 0,
                                "min_size": 2}],
                    "stamps": [{"faces": ["left", "right"], "at": [3, 1],
                                "art": ["gg.g.gg.gg", "...g..g..."], "key": {"g": "screen:7"}}]}
    st["lamp"] = {"ramp": "fire", "tone": 6.0, "rim": RIM, "brush": {"off": True}, "light": 0.3}
    st["vent"] = {"ramp": "iron", "tone": 2.0, "rim": RIM, "brush": {"off": True},
                  "layers": [{"id": "slits", "op": "grille", "rect": [0, 0, 1, 1], "period": 2, "dir": "h",
                              "slit_tone": 0.3, "lip": 0.8, "faces": ["top"]}]}
    st["brass_fit"] = {"ramp": "brass", "tone": 4.0, "rim": RIM, "brush": {"off": True}}


def cargo_spawner(R, st):
    """A blackened iron cage (bars punched through its faces) around a slowly turning soul-flame core."""
    part, bone = R.part, R.bone
    part("cage", "body", [10, 8, 12], "cage", centre=(0, 13.0, 0), double_sided=True)
    part("cage_top", "body", [11, 1, 13], "cage_frame", centre=(0, 17.5, 0))
    part("cage_base", "body", [11, 2, 13], "cage_frame", centre=(0, 8.0, 0))
    bone("core", "body", at=(0, 13.0, 0))
    part("core_a", "core", [3, 3, 3], "core", centre=(0, 13.0, 0), rot=(45, 0, 45))
    part("core_b", "core", [4, 1, 4], "core_ring", centre=(0, 13.0, 0), rot=(0, 45, 0))
    for k, (x, z) in enumerate(((5, 6), (-5, 6), (5, -6), (-5, -6))):
        part(f"cage_post{k}", "body", [1.5, 10, 1.5], "cage_frame", centre=(x, 13.0, z))
    bars_side = ["." + "".join("_." if i % 2 else "._" for i in range(11))[:22] + "." for _ in range(16)]
    st["cage"] = {"ramp": "cage", "tone": 3.0, "rim": RIM, "brush": {"off": True},
                  "stamps": [{"faces": ["left", "right"], "at": [0, 0],
                              "art": [".." + "_." * 10 + ".."] * 16, "key": {}},
                             {"faces": ["front", "back"], "at": [0, 0],
                              "art": [".." + "_." * 8 + ".."] * 16, "key": {}},
                             {"faces": ["top", "bottom"], "at": [0, 0],
                              "art": [".." + "_." * 8 + ".."] * 24, "key": {}}]}
    del bars_side
    st["cage_frame"] = {"ramp": "cage", "tone": 3.6, "rim": RIM, "brush": {"off": True},
                        "layers": [{"id": "bolts", "op": "rivets", "inset": 1, "spacing": 4, "highlight": 2.0,
                                    "shadow": -0.8, "min_size": 2}]}
    st["core"] = {"ramp": "soul", "tone": 5.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.5, "dark_shift": -1.5},
                  "brush": {"off": True}, "light": 0.4}
    st["core_ring"] = {"ramp": "soul", "tone": 3.6, "rim": RIM, "brush": {"off": True}, "light": 0.4}


KINDS = {
    "minecart": ("Minecart", cargo_minecart, [], "steel"),
    "chest_minecart": ("Chest Minecart", cargo_chest, [], "steel"),
    "furnace_minecart": ("Furnace Minecart", cargo_furnace, ["fire", "fire_r"], "steel"),
    "hopper_minecart": ("Hopper Minecart", cargo_hopper, [], "steel"),
    "tnt_minecart": ("TNT Minecart", cargo_tnt, ["fuse", "fuse_coil"], "steel"),
    "command_block_minecart": ("Command Block Minecart", cargo_command, ["screen", "screen_r", "screen_f", "lamp"], "steel"),
    "spawner_minecart": ("Spawner Minecart", cargo_spawner, ["core_a", "core_b"], "steel"),
}

DESCRIBE = {
    "minecart": "an open riveted steel tub with a plank floor and a padded leather bench",
    "chest_minecart": "carrying a banded oak sea chest with brass corners and a hinged lid",
    "furnace_minecart": "carrying a stone firebox with a glowing grate, a brass-banded stack and a heap of coal",
    "hopper_minecart": "carrying a steel hopper funnel with hazard stripes and a grate over its mouth",
    "tnt_minecart": "carrying a slatted crate of dynamite bundles tied with cord, a coiled fuse on top",
    "command_block_minecart": "carrying a copper-cased machine with glowing screens and a signal lamp",
    "spawner_minecart": "carrying a blackened iron cage round a turning soul-flame core",
}


def build(kind):
    title, cargo, glow, _ = KINDS[kind]
    R = Rig(density=2, bone_style="axle")
    st = dict(STYLES)
    running_gear(R)
    tub(R)
    cargo(R, st)
    wheels = ["wheel_fl", "wheel_fr", "wheel_bl", "wheel_br"]
    anim = {
        "run": {"length": 1.0, "loop": True, "tracks": [
            {"part": w, "axis": "x", "keys": [[0, 0], [1.0, 360]], "ease": "linear"} for w in wheels] + [
            {"part": "body", "channel": "position", "osc": {"amp": [0, 0.25, 0], "cycles": 4, "shape": "bounce"}},
            {"part": "body", "axis": "z", "osc": {"amp": 1.2, "cycles": 1}}]},
        "idle": {"length": 2.0, "loop": True, "tracks": [
            {"part": "body", "axis": "z", "osc": {"amp": 0.4, "cycles": 1}}]},
    }
    if kind == "spawner_minecart":
        anim["idle"]["tracks"].append({"part": "core", "axis": "y", "keys": [[0, 0], [2.0, 360]], "ease": "linear"})
    used = {s for p in R.P for s in ([p["style"]] if isinstance(p.get("style"), str) else p.get("style") or [])}
    styles = {k: v for k, v in st.items() if k in used}
    ramps_used = {"steel", "iron", "brass"}
    for v in styles.values():
        ramps_used.add(v["ramp"])
        for L in v.get("layers", []):
            if "ramp" in L:
                ramps_used.add(L["ramp"])
        for S in v.get("stamps", []):
            for c in S.get("key", {}).values():
                ramps_used.add(c.split(":")[0])
    for p in R.P:
        for L in p.get("paint", {}).get("layers", []):
            if "ramp" in L:
                ramps_used.add(L["ramp"])
    return {
        "name": title,
        "description": f"A Winterworks minecart (round 2): {DESCRIBE[kind]}, on spoked wheels and sprung buffers. "
                       "Minecraft pixel units, density 2.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": 2,
        "budget": {"tris": 900, "colors": 72},
        "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.8, "gradient": 0.4, "ao": 0.6, "ao_height": 5.0},
        "brush": {"flow": "horizontal", "length": 1.5, "width": 0.5, "rough": 0.45, "overshoot": 0.3,
                  "textures": {"oak": "wood", "steel": "metal", "iron": "metal", "brass": "metal", "copper": "metal",
                               "stone": "stone", "leather": "leather", "cage": "metal", "oxide": "metal"}},
        "minecraft": {"fps": 12, "glow_parts": glow},
        # the wheels are punched square boxes: their invisible corners dip under the rail as they roll
        "anim_ground_tolerance": 1.5,
        "render": {"background": "#1b2026", "hero": [-38, 20], "shadow": 0.5},
        "palette": {"ramps": {k: RAMPS[k] for k in RAMPS if k in ramps_used}},
        "styles": styles,
        "parts": R.P,
        "animations": anim,
    }


# the brake spark particle (8 x 8, four frames: a white-hot fleck with a streak, cooling to an orange ember)
SPARK_FRAMES = [
    ["........", "........", "...a....", "..aHa...", "...aWb..", "....bo..", ".....o..", "........"],
    ["........", "........", "........", "...aa...", "...aWb..", "....bo..", "........", "........"],
    ["........", "........", "........", "...ab...", "...bo...", "........", "........", "........"],
    ["........", "........", "........", "...o....", "....r...", "........", "........", "........"],
]
SPARK_KEY = {"W": "#fffbe8", "H": "#ffe9a0", "a": "#ffc24a", "b": "#ff8a1e", "o": "#e2561a", "r": "#9c2a10"}


def write_spark_textures():
    from PIL import Image
    folder = os.path.join(ROOT, "mods", "winterworks", "src", "main", "resources", "assets", "winterworks", "textures",
                          "particle")
    for i, rows in enumerate(SPARK_FRAMES):
        im = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    h = SPARK_KEY[ch].lstrip("#")
                    im.putpixel((x, y), tuple(int(h[k:k + 2], 16) for k in (0, 2, 4)) + (255,))
        im.save(os.path.join(folder, f"rail_spark_{i}.png"))


def main():
    mod = "--mod" in sys.argv
    if mod:
        write_spark_textures()
    for kind in KINDS:
        spec = build(kind)
        out = os.path.join(ROOT, "examples", kind + ".json")
        dump(spec, out)
        if mod:
            subprocess.run([sys.executable, "-m", "lowpix", "mc", "export", out, "--mod",
                            os.path.join(ROOT, "mods", "winterworks"), "--modid", "winterworks", "--package",
                            "dev.lowpix.winterworks.client.lowpix", "-o", os.path.join(ROOT, "out", "minecarts", kind)],
                           check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
