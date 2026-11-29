"""Builds examples/obsidian_shield.json: the Obsidian Shield (Winterworks "Living End" gear; a 3D item everywhere).

    python examples/src/obsidian_shield.py examples/obsidian_shield.json

A vanilla-proportioned shield (12 x 22 px) of fitted obsidian plates: faceted, glassy slabs set in an iron rim with
riveted corner caps, the hairline seams between the plates glowing crying-obsidian violet. In the middle an
Obolisk-eye motif: a round, domed obsidian boss ringed in violet-gold, a round socket cut through it, and in the
socket one round eye: a pale shaded eyeball, a round glowing violet iris with a round pupil and a soft catch-light,
and a heavy obsidian upper lid across the top of the iris. On the back, iron straps across the obsidian and a
leather-wrapped iron grip.

Laid out exactly like the vanilla ShieldModel in Minecraft model space (plate addBox(-6, -11, -2, 12, 22, 1), handle
from z -1 to 5 behind it), so the vanilla shield's item display transforms and its BEWLR set-up
(pose.scale(1, -1, -1)) draw it as-is: the root sits at lowpix (0, 24, 0) = Minecraft (0, 0, 0), the plate's front
faces +Z (Minecraft -Z), the decorations stand out up to 1.5 px in front of it. Units are Minecraft pixels, density
4 (four texels per pixel), every box size a multiple of 0.25.

Contract (mods/winterworks/docs/END_UPDATE.md section 9). Bones: shield (root: plate, rim, boss), handle (the grip
behind it), eye (the eye in the boss: eye_ball, the eyeball behind the socket; eye_iris, a card with the round iris,
pupil and catch-light, which glances about; eye_lid, the upper lid, whose pivot is its top edge so scaling it in y
blinks). Glow: the iris and every crying-obsidian texel (the seams, the socket's rim). Clip: idle (4 s loop: the eye
glances about and blinks). The eye looks out through a see-through socket and its iris is a card: draw the shield
with a cutout render type (entityCutoutNoCull), not the vanilla shield's entitySolid.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, keys  # noqa: E402
from obsidian_kit import RAMPS, eye_hole, eyeball, iris_card  # noqa: E402
import weapon_icons  # noqa: E402

R = Rig(density=4, bone_style="iron")
part, bone, card = R.part, R.bone, R.card

C = 24.0                      # the plate's centre height (Minecraft y = 0)
bone("shield", None, at=(0, C, 0))
# the plate itself (vanilla: 12 x 22 x 1 at Minecraft z -2..-1); its front shows only in the glowing seams
part("plate", "shield", [12, 22, 1], "plate_back", centre=(0, C, 1.5))

# ======================================================================= the obsidian plates (a fitted mosaic)
# (x0, x1, y0, y1, z-rotation): the gaps between them are the glowing seams
PLATES = [(-4.75, 4.75, 29.75, 34.0, 1.5), (-4.75, -0.5, 18.75, 29.25, -1.0), (0.5, 4.75, 18.5, 29.25, 1.0),
          (-4.75, 4.75, 14.0, 18.25, -1.5)]
for k, (x0, x1, y0, y1, rz) in enumerate(PLATES):
    part(f"slab_{k}", "shield", [x1 - x0, y1 - y0, 0.75], "slab", centre=((x0 + x1) / 2, (y0 + y1) / 2, 2.375),
         rot=(0, 0, rz))

# ======================================================================= the iron rim with riveted corner caps
for s, n in ((1, "l"), (-1, "r")):
    part(f"rim_{n}", "shield", [1.25, 21.0, 2.0], "rim", centre=(s * 5.625, C, 1.75))
for n, y in (("top", 34.625), ("bot", 13.375)):
    part(f"rim_{n}", "shield", [10.0, 1.25, 2.0], "rim", centre=(0, y, 1.75))
for k, (x, y) in enumerate([(5.5, 34.5), (-5.5, 34.5), (-5.5, 13.5), (5.5, 13.5)]):
    part(f"cap_{k}", "shield", [2.0, 2.0, 2.5], "rim_cap", centre=(x, y, 1.75))
# a pointed iron crest on top and a foot below, so the outline is not a bare rectangle
part("crest", "shield", [3.0, 1.0, 1.75], "rim", centre=(0, 35.75, 1.75))
part("crest_tip", "crest", [1.5, 0.75, 1.5], "rim_cap", centre=(0, 36.5, 1.75))
part("foot", "shield", [3.0, 1.0, 1.75], "rim", centre=(0, 12.25, 1.75))

# ======================================================================= the Obolisk eye: ring, boss, eye
# Round, not boxy: each disc is a stepped pixel-art circle of four boxes (wide-and-short to narrow-and-tall, their
# corners on the circle), stepped back a little one behind the other so no faces fight; the violet-gold ring is a
# size bigger behind the obsidian boss.
def disc(id, parent, r, z_front, style, depth=0.5):
    """A stepped disc of radius r px (four boxes, fronts at z_front, z_front - 0.05, -0.05, -0.1; the second box,
    the one that holds the eye socket, frontmost)."""
    q = lambda v: round(v * 4) / 4      # noqa: E731  (whole texels)
    boxes = [(q(2 * r), q(2 * r * 0.46)), (q(2 * r * 0.85), q(2 * r * 0.69)), (q(2 * r * 0.69), q(2 * r * 0.85)),
             (q(2 * r * 0.46), q(2 * r))]
    fronts = [z_front - 0.05, z_front, z_front - 0.05, z_front - 0.1]
    ids = [id, f"{id}_b", f"{id}_c", f"{id}_d"]
    for k, ((w, h), zf) in enumerate(zip(boxes, fronts)):
        d = depth if k != 1 else depth + 0.25
        part(ids[k], parent if k == 0 else id, [w, h, d], style, centre=(0, C, zf - d / 2))
    return ids


disc("boss_ring", "shield", 3.75, 3.0, "gold_ring")
disc("boss", "shield", 3.25, 3.5, "boss")
# the eye looks out through a round hole cut through the boss's faces: eyeball, iris card and upper lid sit behind it
bone("eye", "shield", at=(0, C, 3.5))
part("eye_ball", "eye", [4.5, 4.0, 0.5], "eye_ball", rel=(0, 0, -0.7))                      # front z 3.05
card("eye_iris", "eye", iris_card(10), "iris", rel=(0, -0.25, -0.4))                        # z 3.1
part("eye_lid", "eye", [5.0, 1.0, 0.25], "eye_lid", rel=(0, 2.0, -0.35), offset=(0, -0.5, 0))  # front z 3.275

# ======================================================================= the back: grip and brackets
bone("handle", "shield", at=(0, C, -1.5))
part("grip", "handle", [1.75, 6.0, 1.5], "grip", centre=(0, C, -4.25))
for n, y in (("top", 27.5), ("bot", 20.5)):
    part(f"bracket_{n}", "handle", [2.0, 1.0, 4.0], "bracket", centre=(0, y, -2.5))

# ======================================================================= palette and paint
ramps = {k: RAMPS[k] for k in ("obsidian", "crying", "eye", "sclera", "iron", "gold")}
ramps["leather"] = ["#1c1016", "#2c1a20", "#3f262b", "#553536", "#6d4743", "#875c52"]
OBS_RIM = {"light": 1, "dark": 1, "light_shift": 2.4, "dark_shift": -1.0, "outline": "dark"}
IRON_RIM = {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.6, "outline": "dark"}
FACETS = {"id": "facets", "op": "patches", "scale": 1.4, "threshold": 0.55, "shift": 1.1,
          "bevel": {"shadow": 1, "highlight": 1, "shadow_shift": -1.0, "highlight_shift": 2.0}}
FRACTURES = {"id": "fractures", "op": "cracks", "scale": 2.4, "width": 0.025, "shift": -1.6,
             "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.4}}
VEINS = {"id": "veins", "op": "cracks", "scale": 3.0, "width": 0.02, "threshold": 0.6, "ramp": "crying", "tone": 3.2,
         "seed": 4, "faces": ["front"]}
GLINT = {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 3, "inset": 1, "density": 0.45,
         "shift": 2.4, "ramps": ["obsidian"]}
styles = {
    "iron": {"ramp": "iron", "tone": 3.0, "rim": IRON_RIM, "dither": 0},
    # the plate: crying obsidian on the front (only the seams show), obsidian strapped with iron on the back
    "plate_back": {"ramp": "obsidian", "tone": 3.0, "rim": OBS_RIM,
                   "layers": [FACETS, FRACTURES,
                              {"id": "seam", "op": "fill", "ramp": "crying", "tone": 4.6, "faces": ["front"]},
                              {"id": "seam_hot", "op": "stripes", "axis": "y", "period": 1.5, "width": 0.3,
                               "ramp": "crying", "tone": 6.0, "faces": ["front"]},
                              {"id": "straps", "op": "stripes", "axis": "y", "period": 7.0, "width": 0.22,
                               "phase": 2.0, "ramp": "iron", "tone": 3.2, "faces": ["back"],
                               "bevel": {"shadow": 1, "highlight": 1}},
                              {"id": "strap_rivets", "op": "stripes", "axis": "x", "period": 3.0, "width": 0.1,
                               "shift": 2.0, "faces": ["back"]}]},
    "slab": {"ramp": "obsidian", "tone": 3.4, "rim": OBS_RIM,
             "layers": [FACETS, FRACTURES, VEINS, GLINT,
                        {"id": "sheen", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.7}]},
    "rim": {"ramp": "iron", "tone": 2.8, "rim": IRON_RIM, "brush": {"off": True}, "dither": 0,
            "layers": [{"id": "rivets", "op": "rivets", "inset": 2, "spacing": 10, "ramp": "iron", "tone": 6.2,
                        "shadow": -1.8, "min_size": 5, "faces": ["front"]},
                       {"id": "wear", "op": "wear", "width": 1, "density": 0.15, "ramp": "iron", "tone": 1.4},
                       {"id": "sheen", "op": "band", "axis": "x", "from": -0.2, "to": 0.2, "shift": 0.8,
                        "faces": ["front", "back"]}]},
    "rim_cap": {"ramp": "iron", "tone": 3.6, "rim": IRON_RIM, "brush": {"off": True}, "dither": 0,
                "layers": [{"id": "bolt", "op": "rect", "rect": [0.35, 0.35, 0.65, 0.65], "ramp": "iron", "tone": 6.4,
                            "faces": ["front"], "bevel": {"shadow": 1, "highlight": 0}},
                           {"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0,
                            "density": 0.6, "shift": 2.0}]},
    # the domed boss: no rims or outlines between its stepped boxes, so it reads as one round disc; every front face
    # carries the round socket (cut through), a dark crease, the lower lid's lit margin and a glowing rim
    "boss": {"ramp": "obsidian", "tone": 3.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
             "layers": [FACETS, GLINT, {"id": "dome", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.6,
                                        "faces": ["front"]}],
             "stamps": [{"face": "front", "at": "center", "art": eye_hole(16, 14, pad=2),
                         "key": {"k": "obsidian:0", "l": "obsidian:7", "S": "crying:3", "s": "crying:2"}}]},
    "gold_ring": {"ramp": "gold", "tone": 4.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
                  "layers": [{"id": "lit", "op": "gradient", "axis": [-1, 1, 0], "amount": 1.2},
                             {"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0,
                              "density": 0.6, "shift": 2.0}]},
    # the eyeball behind the socket: pale, shaded at the rim and under the lid
    "eye_ball": {"ramp": "sclera", "tone": 1.0, "light": 0.2, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
                 "stamps": [{"face": "front", "at": "center", "art": eyeball(18, 16, 16, 14, lid_shade=5),
                             "key": {"L": "sclera:1", "k": "sclera:1", "l": "sclera:1", "u": "sclera:1",
                                     "d": "sclera:2", "s": "sclera:4", "S": "sclera:5"}}]},
    "iris": {"ramp": "eye", "tone": 3.0, "light": 0, "brush": {"off": True},
             "art_key": {"o": "eye:0", "i": "eye:2", "I": "eye:3", "J": "eye:4", "c": "eye:5", "p": "obsidian:0",
                         "W": "eye:7", "w": "eye:6"}},
    # the upper lid: rounded obsidian, a lit margin over a dark lash line
    "eye_lid": {"ramp": "obsidian", "tone": 4.0, "light": 0.4, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
                "layers": [{"id": "round", "op": "gradient", "axis": "y", "amount": -1.2}],
                "stamps": [{"face": "front", "at": "bottom-left", "art": ["M" * 20, "u" * 20],
                            "key": {"M": "obsidian:7", "u": "obsidian:0"}}]},
    "grip": {"ramp": "leather", "tone": 3.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -1.2},
             "brush": {"off": True},
             "layers": [{"id": "wrap", "op": "stripes", "axis": [0, 1, 0.4], "period": 1.0, "width": 0.3,
                         "shift": -1.2}]},
    "bracket": {"ramp": "iron", "tone": 3.0, "rim": IRON_RIM, "brush": {"off": True}, "dither": 0},
}

# ======================================================================= clip
# idle: the iris looks left, holds, glances right, the lid drops over the eye and lifts (a blink)
L = 4.0
SHUT = 3.0                  # the 1 px lid stretched to 4 px, over the whole opening
BLINK = [[0, [0, 0, 0]], [2.6, [0, 0, 0]], [2.66, [0, SHUT, 0]], [2.76, [0, SHUT, 0]], [2.86, [0, 0, 0]],
         [L, [0, 0, 0]]]
ANIM = {"idle": {"length": L, "loop": True, "tracks": [
    keys("eye_iris", None, [[0, [0, 0, 0]], [0.5, [-0.75, 0, 0]], [1.4, [-0.75, 0, 0]], [1.7, [0.75, 0.1, 0]],
                            [2.5, [0.75, 0.1, 0]], [3.0, [0, 0, 0]], [L, [0, 0, 0]]], ease="ease", ch="position"),
    {"part": "eye_lid", "channel": "scale", "keys": BLINK, "ease": "ease"},
]}}

spec = {
    "name": "Obsidian Shield",
    "description": "The Winterworks Obsidian Shield: fitted obsidian plates with glowing crying-obsidian seams in an "
                   "iron rim, a round Obolisk eye glowing in a round gold-ringed boss in the middle, a "
                   "leather-wrapped grip behind. Vanilla "
                   "shield proportions and layout; Minecraft pixel units, density 4.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": 4,
    "grounded": False,
    "budget": {"tris": 500, "colors": 56},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
    "brush": {"flow": "horizontal", "length": 1.2, "width": 0.25, "rough": 0.45, "overshoot": 0.3,
              "textures": {"obsidian": "crystal", "iron": "metal", "gold": "metal", "leather": "leather"}},
    "minecraft": {"fps": 20, "glow_parts": ["eye_iris"], "glow_ramps": ["crying", "eye"]},
    "render": {"background": "#2a2735", "hero": [-28, 12], "shadow": 0.3},
    "palette": {"ramps": ramps},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

# ======================================================================= the 32 x 32 icon
# The shield face-on, drawn at 32 x 32 (docs/ROUND_2.md section 8: higher resolution, detailed, original). A bevelled
# iron rim (lit on its outer top and left edges, shaded on the right and bottom) studded with rivets, a riveted cap on
# each corner standing proud of the rim, the crest on top and the foot below; inside, three glassy obsidian plates,
# each in the rim's shadow along its top, then a lit upper edge, a face shading away from the top-left light, a few
# long diagonal glints and a fine crying-obsidian crack; between them the two seams glow crying-obsidian violet, hot
# in the middle. In the middle the boss: a thick gold ring (bright where the light catches it top-left, bronze at the
# bottom right), a domed obsidian rim inside it and the eye: a pale shaded eyeball, a round violet iris lit low, the
# pupil, a catch-light, and the heavy obsidian lid across the top of it. The outline is added by weapon_icons (a
# darker shade of the iron, never black).
ICON_KEY = {
    # iron, dark to light
    "1": RAMPS["iron"][2], "2": RAMPS["iron"][3], "3": RAMPS["iron"][4], "4": RAMPS["iron"][5], "5": RAMPS["iron"][6],
    "6": RAMPS["iron"][7],
    # obsidian, dark to light
    "a": RAMPS["obsidian"][2], "b": RAMPS["obsidian"][3], "c": RAMPS["obsidian"][4], "d": RAMPS["obsidian"][5],
    "e": RAMPS["obsidian"][6], "f": RAMPS["obsidian"][7], "g": RAMPS["obsidian"][8],
    # crying obsidian: the seams and cracks
    "p": RAMPS["crying"][2], "q": RAMPS["crying"][3], "r": RAMPS["crying"][4], "s": RAMPS["crying"][5],
    "t": RAMPS["crying"][6],
    # gold, dark to light
    "h": RAMPS["gold"][2], "i": RAMPS["gold"][3], "j": RAMPS["gold"][4], "k": RAMPS["gold"][5], "l": RAMPS["gold"][6],
    "m": RAMPS["gold"][7],
    # the eye: iris (dark to light), pupil, catch-lights; the eyeball, shaded to lit
    "u": RAMPS["eye"][0], "v": RAMPS["eye"][2], "w": RAMPS["eye"][3], "x": RAMPS["eye"][4], "y": RAMPS["eye"][6],
    "z": RAMPS["eye"][7], "A": RAMPS["sclera"][3], "B": RAMPS["sclera"][4], "C": RAMPS["sclera"][5],
    "D": RAMPS["sclera"][6],
}
OBS = "abcdefg"                       # obsidian chars, dark to light (ramp entries 2..8)
GOLD = "hijklm"


def icon_grid():
    """The 32 x 32 grid (characters of ICON_KEY, '.' empty)."""
    N = 32
    g = [["."] * N for _ in range(N)]

    def put(x, y, c):
        g[y][x] = c

    X0, X1, Y0, Y1 = 7, 24, 2, 29                     # the shield's body (the rim's outer edge)
    CX, CY = 16.0, 16.0                               # the boss's centre (between pixels 15 and 16)
    # ---- the plates: rim shadow along the top, a lit upper edge, the face shading away from the top-left light
    for y0, y1 in ((4, 8), (10, 21), (23, 27)):
        for y in range(y0, y1 + 1):
            for x in range(9, 23):
                t = 3.6 - (x - 9) / 13.0 * 1.4 - (y - y0) / max(1, y1 - y0) * 0.8
                if y == y0:
                    t = 1.0                            # in the shadow of the rim or the seam's lip
                elif y == y0 + 1:
                    t += 1.6                           # the plate's lit upper edge
                put(x, y, OBS[max(0, min(6, int(round(t))))])
        # the plate's left edge catches the light, its right edge falls into shadow
        for y in range(y0 + 1, y1 + 1):
            put(9, y, OBS[min(6, OBS.index(g[y][9]) + 1)])
            put(22, y, OBS[max(0, OBS.index(g[y][22]) - 1)])
    # long diagonal glints on the glassy plates
    for x, y, n in ((11, 7, 3), (19, 8, 2), (11, 26, 3), (18, 26, 2), (10, 13, 2), (10, 19, 2)):
        for k in range(n):
            if g[y - k][x + k] in OBS:
                put(x + k, y - k, "g" if k < n - 1 else "f")
    # fine crying-obsidian cracks: a smooth, branching hairline in the top and the bottom plate
    for x, y in ((16, 6), (17, 6), (18, 7), (19, 7), (20, 8), (13, 24), (14, 25), (15, 25), (16, 25), (17, 26),
                 (14, 26), (13, 27)):
        put(x, y, "p")
    put(17, 6, "q")
    put(15, 25, "q")
    # ---- the seams between the plates: crying obsidian, hot in the middle
    for y in (9, 22):
        for x in range(9, 23):
            d = abs(x + 0.5 - CX)
            put(x, y, "t" if d < 1.5 else ("s" if d < 4 else ("r" if d < 6 else "q")))
    # ---- the boss: a thick gold ring round a domed obsidian rim
    for y in range(9, 23):
        for x in range(8, 24):
            dx, dy = x + 0.5 - CX, y + 0.5 - CY
            r = math.hypot(dx, dy)
            light = (-dx - dy) / (r * math.sqrt(2)) if r > 0 else 0.0   # 1 where it faces the top-left light
            if 4.4 <= r < 6.4:
                t = 2.6 + 2.0 * light - (0.9 if r < 5.0 else 0.0)        # its inner edge falls away into shadow
                put(x, y, GOLD[max(0, min(5, int(round(t))))])
            elif r < 4.4:
                t = 2.6 + 1.6 * light * min(1.0, r / 3.0)
                put(x, y, OBS[max(0, min(6, int(round(t))))])
    # the ring's catch-light: a short bright arc high on the left
    for x, y in ((11, 12), (12, 11), (13, 10)):
        put(x, y, "m")
    # the eye: the opening (an oval), the eyeball shaded at its rim and under the lid, lit low on the left
    ex, ey = 16.0, 16.6
    for y in range(12, 22):
        for x in range(11, 22):
            u, v = (x + 0.5 - ex) / 3.4, (y + 0.5 - ey) / 2.8
            q = u * u + v * v
            if q <= 1.0:
                put(x, y, "A" if (q > 0.7 or v < -0.35) else ("D" if v > 0.25 and u < 0.0 else "C"))
    # the iris: violet, its rim dark, lit low where the light pools; the pupil; catch-lights
    ix, iy = 16.0, 16.8
    for y in range(13, 21):
        for x in range(13, 20):
            r = math.hypot(x + 0.5 - ix, y + 0.5 - iy)
            if r <= 2.4:
                put(x, y, "v" if r > 1.8 else ("x" if y + 0.5 > iy + 0.4 else "w"))
            if r <= 1.0:
                put(x, y, "u")
    put(14, 15, "z")
    put(17, 18, "y")
    # the heavy upper lid across the top of the eye: obsidian with a lit margin, a dark lash line under it
    for x in range(12, 20):
        put(x, 14, "b")
    for x in range(13, 19):
        put(x, 13, "e")
    for x in range(14, 18):
        put(x, 12, "f")
    # ---- the iron rim, 2 px, bevelled; rivets along it
    for y in range(Y0, Y1 + 1):
        put(X0, y, "4")
        put(X0 + 1, y, "3")
        put(X1 - 1, y, "3")
        put(X1, y, "2")
    for x in range(X0, X1 + 1):
        put(x, Y0, "5")
        put(x, Y0 + 1, "4")
        put(x, Y1 - 1, "3")
        put(x, Y1, "2")
    for y in (8, 12, 16, 20, 24):                       # rivets: a bright head with a shadow under it
        put(X0, y, "6")
        put(X0, y + 1, "2")
        put(X1, y, "4")
        put(X1, y + 1, "1")
    for x in (11, 15, 19):
        put(x, Y0, "6")
        put(x + 1, Y0 + 1, "2")
        put(x, Y1 - 1, "4")
        put(x + 1, Y1, "1")
    # ---- the corner caps: 4 x 4, standing proud of the rim, a bolt in each
    for cx, cy in ((6, 1), (22, 1), (6, 27), (22, 27)):
        for y in range(cy, cy + 4):
            for x in range(cx, cx + 4):
                put(x, y, "5" if (x == cx or y == cy) else ("2" if (x == cx + 3 or y == cy + 3) else "4"))
        put(cx + 1, cy + 1, "6")
        put(cx + 2, cy + 1, "4")
        put(cx + 1, cy + 2, "3")
        put(cx + 2, cy + 2, "1")
    # ---- the crest on top and the foot below
    for x, c in zip(range(13, 19), "455443"):
        put(x, 1, c)
    for x, c in zip(range(14, 18), "6543"):
        put(x, 0, c)
    for x, c in zip(range(13, 19), "443322"):
        put(x, 30, c)
    for x, c in zip(range(14, 18), "3221"):
        put(x, 31, c)
    return ["".join(row) for row in g]


ICON = icon_grid()


def icon_image():
    return weapon_icons.icon(ICON, ICON_KEY)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "obsidian_shield.json"))
    ap.add_argument("--preview", default=None, help="also write the icon at 8x into this folder")
    a = ap.parse_args()
    dump(spec, a.out)
    weapon_icons.save(icon_image(), "obsidian_shield_icon", preview=a.preview)
