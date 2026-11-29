"""Builds examples/anglerfish_male.json: the male Anglerfish (Winterworks, Tides & Treasures; round 4: a cute little
boxy fish, the user's "blob fish").

    python examples/src/anglerfish_male.py examples/anglerfish_male.json

The male is a tiny cutie, clearly not a small female, and built like a Minecraft mob: one chunky head-body block
with softly stepped corners (nested boxes), a flat face with two small glossy round eyes (a dark iris, a big black
pupil and bright catch-lights) and rosy cheeks, a little underbite with two tiny teeth (the hooked denticles he
latches on with), small fins, a stubby tail with a round fan, and no lure. Pale peach-pink skin, a rosier back, a
cream belly, a few faint freckles; lit tops, shaded sides.

Built at **density 4** at about 3 times its in-game size (about 13 x 10 x 17 px with the fins and tail): draw it at
0.3 (Anglerfish.MALE_SCALE: about 0.3 blocks long in game; the male's hitbox is 0.4). Every box is a whole number of
texels, so the model exports 1:1 to a vanilla entity model:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/anglerfish_male.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/anglerfish_male

Faces +Z, the lowest point at y = 0, "left" is +X; the root (body) pivots in the middle of the body.

Bones: body, head, jaw, teeth, fin_l, fin_r, fin_top, fin_anal, tail, tail_fin, eye_l, eye_r (empty bones at the
painted eyes), and the locator `bite` (the lower lip's tip: the point that touches the female's skin when it
latches). Clips: swim 1.0, idle 2.5 (loops), **latched** 2.0 (loop: clamped onto a female by the lip at `bite`, the
body trailing back and down at about 30 degrees, limp, the tail and fins waving in her wake), bite 0.4 (the snap of
latching on). No glow. Place a latched male so its `bite` locator sits on one of the female's `latch_l`, `latch_r`
or `latch_belly` locators (anglerfish.json), turned to face into her skin.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (LIGHT, LR, M, ROOT, Canvas, Rig, add, dump, keep_names, keys, marks, osc, pos,  # noqa
                            r, ramps, rest_on_ground, round_eye, rounded, sc, shake, timeline, wave)

DENSITY = 4
R = Rig(density=DENSITY, bone_style="skin")
part, bone, card = R.part, R.bone, R.card

# ======================================================================= the head-body: one chunky, stepped block
CY = 5.0
FRONT = 4.5                                    # the flat face
bone("body", None, at=(0, CY, 0.0))
bone("head", "body", at=(0, CY, 2.0))
rounded(R, "torso", "body", [9.0, 8.0, 9.0], "skin", centre=(0, CY, 0.0), cut=(0.72, 0.84), steps=4)
# a soft brow-to-back hump and a fuller belly, both stepped boxes
part("crown", "torso", [6.0, 0.75, 6.5], "skin_back", centre=(0, CY + 4.25, -0.25))
part("belly", "torso", [6.5, 0.75, 6.5], "skin_belly", centre=(0, CY - 4.25, 0.25))

# ======================================================================= the face: glossy eyes, cheeks, an underbite
EYE = (2.0, CY + 0.75)                        # the left eye's centre (x, y) on the flat face
for s in (1, -1):
    bone(f"eye_{LR(s)}", "head", at=(s * EYE[0], EYE[1], FRONT))
bone("jaw", "head", at=(0, CY - 2.25, 3.0))
part("jaw_plate", "jaw", [3.0, 1.0, 1.5], "lip", centre=(0, CY - 2.75, FRONT))
bone("teeth", "jaw", at=(0, CY - 2.25, FRONT + 0.75))
card("teeth_front", "teeth", ["yy..yy", "yY..Yy"], "teeth", at=(0, CY - 2.0, FRONT + 0.76), plane="xy")
bone("bite", "jaw", at=(0, CY - 2.75, FRONT + 0.75))


# ======================================================================= fins and tail: small and round
def round_fan(w, h, root, ray="r", membrane="m", edge="e", rays=4):
    """A soft round fan fin (no tears): a rounded membrane from a root, a pale edge, a few faint rays."""
    c = Canvas(w, h)
    rx, ry = root
    pts = []
    for k in range(13):
        a = -math.pi / 2 + math.pi * k / 12
        pts.append((rx + math.cos(a) * (w - rx - 0.3), ry + math.sin(a) * (h / 2 - 0.3)))
    c.shape([(rx, ry - h * 0.18)] + pts + [(rx, ry + h * 0.18)], membrane)
    c.edge(membrane, edge)
    for k in range(rays):
        a = -math.pi / 2 + math.pi * (k + 1) / (rays + 1)
        c.line((rx + 0.5, ry), (rx + math.cos(a) * (w - rx - 1.6), ry + math.sin(a) * (h / 2 - 1.6)), ray,
               where=membrane)
    return c.rows()


for s in (1, -1):
    n = LR(s)
    card(f"fin_{n}", "body", round_fan(14, 14, (1.0, 7.0), rays=4), "fin", at=M((4.5, CY - 1.5, 0.5), s),
         offset=(0, 0, -1.75), plane="yz", rot=(0, s * -40, s * -18))
card("fin_top", "body", round_fan(12, 9, (1.0, 4.5), rays=3), "fin", at=(0, CY + 4.5, -1.5), offset=(0, 0.9, -1.0),
     plane="yz", rot=(-70, 0, 0))
card("fin_anal", "body", round_fan(9, 7, (1.0, 3.5), rays=2), "fin", at=(0, CY - 4.5, -2.5), offset=(0, -0.6, -0.9),
     plane="yz", rot=(60, 0, 0))
bone("tail", "body", at=(0, CY, -4.5))
rounded(R, "tail_stalk", "tail", [3.0, 3.5, 2.5], "skin", centre=(0, CY, -5.5), skip=("m",), cut=(0.75, 0.75))
card("tail_fin", "tail", round_fan(14, 20, (1.0, 10.0), rays=5), "fin", at=(0, CY, -6.6), offset=(0, 0, -1.75),
     plane="yz")

# ======================================================================= palette and paint
RAMPS = ramps("pupil",
              # soft pale peach-pink skin: rosy shadows up to a warm cream
              peach=["#4d2c33", "#653a41", "#7e4b50", "#985d5f", "#b07170", "#c58683", "#d79b95", "#e5b0a8",
                     "#efc4bb", "#f6d7ce", "#fbe7e0", "#fff5f1"],
              # rosy cheeks and the lip
              rose=["#9c4a5c", "#bb5f71", "#d67b89", "#ea9aa3", "#f5b9bd"],
              # the fins: a translucent pink membrane
              fin=["#b0727a", "#c98a90", "#dca4a8", "#ebbfc0", "#f6d9d8"],
              # the eyes: a deep plum-brown iris
              iris=["#1d1016", "#2e1a22", "#462833", "#5f3a44"],
              tooth=["#c9c1b8", "#f2ede6", "#ffffff"])
# Minecraft-style: the painted light does the shading per face (lit tops, shaded sides), a lit rim on the upper edges,
# never a dark outline
SOFT = {"light": 1, "dark": 0, "light_shift": 0.8}
styles = {
    "skin": {"ramp": "peach", "tone": 7.6, "light": 1.0, "rim": SOFT, "brush": {"off": True}, "dither": 0,
             "layers": [{"id": "back", "op": "fill", "shift": -0.5, "faces": ["top"]},
                        {"id": "under", "op": "fill", "shift": 1.4, "faces": ["bottom"]},
                        {"id": "low", "op": "band", "axis": "y", "from": -1.01, "to": -0.45, "shift": 0.9,
                         "faces": ["sides"]}]},
    "skin_back": {"ramp": "peach", "tone": 7.0, "light": 1.0, "rim": SOFT, "brush": {"off": True}, "dither": 0},
    "skin_belly": {"ramp": "peach", "tone": 9.0, "light": 0.8, "rim": SOFT, "brush": {"off": True}, "dither": 0},
    "lip": {"ramp": "peach", "tone": 7.8, "light": 0.8, "rim": SOFT, "brush": {"off": True}, "dither": 0,
            "layers": [{"id": "inner", "op": "fill", "ramp": "rose", "tone": 1.0, "faces": ["top"]}]},
    "teeth": {"ramp": "tooth", "tone": 2, "light": 0, "brush": {"off": True},
              "art_key": {"y": "tooth:2", "Y": "tooth:1"}},
    "fin": {"ramp": "fin", "tone": 2.0, "light": 0.2, "brush": {"off": True},
            "art_key": {"m": "fin:2", "e": "fin:3", "r": "fin:1"}},
}


def glossy_eye(d):
    """A small round eye d texels across in the first models' family (round_eye: a dark ring, an iris, a round
    pupil), made glossy and cute: a big pupil, a 2 x 2 catch-light at its upper front and a small second glint below
    it."""
    art = [list(row) for row in round_eye(d, pupil=d - 4)]
    gy, gx = next((y, x) for y in range(d) for x in range(d) if art[y][x] == "W")
    for yy, xx in ((gy, gx + 1), (gy + 1, gx), (gy + 1, gx + 1)):
        if art[yy][xx] in "p":
            art[yy][xx] = "W"
    art[d - 3][d - 3] = "w"
    return ["".join(row) for row in art]


EYE_ART = glossy_eye(8)
KEY = {"k": "iris:1", "i": "iris:2", "I": "iris:3", "J": "iris:3", "p": "pupil:0", "W": "peach:11", "w": "peach:9",
       "b": "rose:4", "B": "rose:3", "m": "rose:0", "s": "peach:6"}


def face(x, y, z, f):
    """The flat face and the skin's details: the two eyes, rosy cheeks under them (a soft two-tone blush), a small
    mouth line over the lip, and a few faint freckles over the back."""
    d = DENSITY
    if f == "front":
        for s in (1, -1):
            cx, cy = s * EYE[0], EYE[1]
            col = math.floor((x - (cx - len(EYE_ART[0]) / (2.0 * d))) * d)
            row = math.floor(((cy + len(EYE_ART) / (2.0 * d)) - y) * d)
            if 0 <= row < len(EYE_ART) and 0 <= col < len(EYE_ART[0]):
                ch = EYE_ART[row][col]
                if ch != ".":
                    return ch
            e = ((x - s * 2.7) / 1.0) ** 2 + ((y - (CY - 0.9)) / 0.6) ** 2
            if e < 0.4:
                return "B"
            if e < 1.0:
                return "b"
        if abs(x) < 1.0 and CY - 2.0 < y < CY - 1.5:
            return "m"
    if f == "top" and (int(math.floor(x * 4)) * 73856093 ^ int(math.floor(z * 4)) * 83492791) % 53 == 0:
        return "s"
    return "."


for pid in ("torso", "torso_y", "torso_z", "torso_m", "crown"):
    marks(R, pid, face, KEY, faces=("front", "top"))

keep_names(R, {})
# ======================================================================= animation
REST = {}
TAIL = ["tail", "tail_fin"]


def fins(amp=1.0, cycles=2, phase=0.0):
    """Pectoral fins whirring (alternating), the dorsal and anal fins rippling."""
    return [osc("fin_l", "y", 22 * amp, cycles, phase), osc("fin_r", "y", -22 * amp, cycles, phase + 0.5),
            osc("fin_l", "x", 8 * amp, cycles, phase + 0.25), osc("fin_r", "x", 8 * amp, cycles, phase + 0.75),
            osc("fin_top", "z", 8 * amp, cycles, phase + 0.1), osc("fin_anal", "z", -8 * amp, cycles, phase + 0.3)]


ANIM = {}
# swim: a quick, eager wiggle: the tail beats, the body counter-yaws and bobs, the fins whir
L = 1.0
ANIM["swim"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=fins(1.0, 3) + [
    wave(TAIL, "y", 30, 2, lag=0.15, growth=1.3), osc("body", "y", -7, 2, 0.05), osc("head", "y", -3, 2, 0.12),
    osc("body", "z", 2, 1, 0.3), osc("jaw", "x", 4, 2, 0.4, bias=2),
    osc("body", None, [0, 0.3, 0], 2, 0.2, ch="position"),
    osc("body", None, [0.03, -0.03, 0.03], 2, 0.0, ch="scale")])
# idle: hovering in place: fins sculling, a slow tail sway, the mouth working, a soft squishy breath
L = 2.5
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=fins(0.6, 3) + [
    wave(TAIL, "y", 12, 1, lag=0.18, growth=1.3),
    keys("jaw", "x", [[0, 2], [0.8, 2], [1.1, 12], [1.4, 12], [1.8, 2], [2.5, 2]]),
    osc("body", None, [0, 0.4, 0], 1, 0.0, ch="position"), osc("body", "x", 3, 1, 0.3),
    osc("body", None, [0.025, 0.04, 0.0], 1, 0.15, ch="scale"),
    osc("head", "x", -2, 1, 0.45)])
# latched: clamped onto a female by its lip (the `bite` locator stays put): the jaw shut tight, the body trailing
# back and down at about 30 degrees, limp in her wake: the tail and fins waving slowly, a little tug now and then
HANG = add(r("jaw", -4), r("head", 12), r("body", -28), r("tail", -12), r("fin_l", 0, 30, 20), r("fin_r", 0, -30, -20),
           r("fin_top", -10), r("fin_anal", 12))
L = 2.0
ANIM["latched"] = timeline(L, [(0.0, HANG, None), (L, HANG, None)], loop=True, extra=[
    wave(TAIL, "y", 14, 1, lag=0.2, growth=1.4), osc("body", "y", 5, 1, 0.1), osc("body", "z", 4, 1, 0.35),
    osc("fin_l", "y", 10, 2, 0.0), osc("fin_r", "y", -10, 2, 0.5),
    keys("head", "y", [[0, 0], [1.2, 0], [1.3, 6], [1.45, -5], [1.6, 0], [2.0, 0]]),
])
# bite: the snap of latching on: the lip drops open, the fish darts forward, the lip clamps shut with a shake
OPEN = add(r("jaw", 40), r("head", -8), r("teeth", -10), pos("body", 0, 0, -0.6))
SNAP = add(r("jaw", -4), pos("body", 0, 0, 1.0), r("head", 4), sc("body", 0.06, -0.06, 0.06))
ANIM["bite"] = timeline(0.4, [(0.0, REST, None), (0.12, OPEN, "out"), (0.2, SNAP, "in"), (0.4, HANG, "ease")],
                        extra=[shake("body", 0.2, 0.38, 8, freq=14, axis=1)])

for clip in ANIM.values():
    clip["grounded"] = False

spec = {
    "name": "Anglerfish Male",
    "description": "The Winterworks male anglerfish: a tiny, cute, Minecraft-style fish: a soft peach-pink "
                   "boxy head-body of softly stepped boxes, small glossy round eyes, rosy cheeks, a little underbite "
                   "with two tiny teeth, soft round fins and a round fan tail; no lure. Built at about 3x its "
                   "in-game size (draw at 0.3). Minecraft pixel units, density 4.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "grounded": False,
    "budget": {"tris": 1200, "colors": 40},
    "light": dict(LIGHT, ao=0.25),
    "minecraft": {"fps": 20},
    "render": {"background": "#16283a", "hero": [38, 18], "shadow": 0.4},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "anglerfish_male.json")
    rest_on_ground(spec["parts"], DENSITY)
    dump(spec, out)
