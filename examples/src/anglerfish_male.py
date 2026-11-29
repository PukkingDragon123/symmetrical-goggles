"""Builds examples/anglerfish_male.json: the male Anglerfish (Winterworks, Tides & Treasures, round 2).

    python examples/src/anglerfish_male.py examples/anglerfish_male.json

The male is its own little fish, clearly not a small female: a small, pale, big-eyed fish (pallid pinkish cream, a
faint blush on the cheeks, darker freckles down the back), with big vanilla-like eyes (a white behind a black pupil,
a glint), a stubby snout whose jaw is lined with tiny hooked denticles for latching on, soft translucent fins, a fan
tail, and no lure. Males swim in small groups and latch onto females with their jaws (riding them).

Built at **density 1 at about 3 times its in-game size** (12 x 12 x 26 px with the fins): draw it at 0.3 (about
half a block long in game, the male's hitbox is 0.4). Every box is whole pixels:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/anglerfish_male.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/anglerfish_male

Faces +Z, the lowest point at y = 0, "left" is +X; the root (body) pivots in the middle of the body.

Bones: body, head, jaw, teeth, fin_l, fin_r, fin_top, fin_anal, tail, tail_fin, eye_l, eye_r (empty bones at the
painted eyes), and the locator `bite` (the jaw's tip: the point that touches the female's skin when it latches).
Clips: swim 1.0, idle 2.5 (loops), **latched** 2.0 (loop: clamped onto a female by the jaws at `bite`, the body
trailing back and down at about 30 degrees, limp, the tail and fins waving in her wake), bite 0.4 (the snap of
latching on). No glow. Place a latched male so its `bite` locator sits on one of the female's `latch_l`, `latch_r`
or `latch_belly` locators (anglerfish.json), turned to face into her skin.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_life_kit import (LIGHT, LR, M, ROOT, Rig, add, card_style, combine, dump, flat, keys, marks, mottle,  # noqa
                          osc, pos, r, ramps, rest_on_ground, ring, sc, shake, timeline, vanilla_eye, wave)

DENSITY = 1
R = Rig(density=DENSITY, bone_style="skin")
part, bone, card = R.part, R.bone, R.card

# ======================================================================= body, head, tail
part("body", None, [6, 7, 8], "skin", at=(0, 5, -1), centre=(0, 5, -1))            # z -5..3
part("belly", "body", [4, 1, 6], "skin_low", centre=(0, 1, -1))
part("head", "body", [7, 7, 6], "head", at=(0, 5, 3), centre=(0, 5.5, 6))          # z 3..9, y 2..9
part("snout", "head", [5, 3, 2], "head", centre=(0, 4.5, 10))                      # z 9..11
bone("jaw", "head", at=(0, 3, 5))
part("jaw_plate", "jaw", [5, 1, 6], "jaw", centre=(0, 2.5, 8.5))                   # y 2..3, z 5.5..11.5
bone("teeth", "jaw", at=(0, 3, 11.5))
card("teeth_front", "teeth", ["Y.Y.Y"], "teeth", at=(0, 3, 11.55), offset=(0, 0.5, 0), plane="xy")
bone("bite", "jaw", at=(0, 3.5, 12))
for s in (1, -1):
    bone(f"eye_{LR(s)}", "head", at=M((3.5, 6.5, 7), s))
part("tail", "body", [4, 5, 3], "skin", at=(0, 5, -5), centre=(0, 5, -6.5))       # z -8..-5
TAIL_FIN = ["..eme.", ".emrme", "emrmrm", "mrmrmm", "emrmrm", ".emrme", "..eme."]
card("tail_fin", "tail", TAIL_FIN, "fin", at=(0, 5, -8), offset=(0, 0, -3), plane="yz")
PEC = ["mme.", "mrme", "mrrm", "mrme", "mme."]
for s in (1, -1):
    card(f"fin_{LR(s)}", "body", PEC, "fin", at=M((3, 4, 1), s), offset=(0, 0, -2), plane="yz",
         rot=(0, s * -40, s * -12))
card("fin_top", "body", [".em...", "emrme.", "mrmrme"], "fin", at=(0, 8.5, -1), offset=(0, 1.5, -2.5), plane="yz")
card("fin_anal", "body", ["mrmrm", ".emm."], "fin", at=(0, 1.5, -3), offset=(0, -1, -2), plane="yz")

# ======================================================================= palette and paint
RAMPS = ramps("ink", "glint", "eyewhite",
              # pallid, faintly pink-cream skin
              pallid=["#5e504e", "#776764", "#91807b", "#ab9991", "#c3b1a7", "#d8c8bd", "#ebdfd5"],
              # the cheeks' faint blush and the fins' translucent membrane
              blush=["#8e5e60", "#a9767a", "#c39294"],
              tooth=["#a8a59b", "#e6e2d6"])
BELLY = {"id": "belly", "op": "band", "axis": "y", "from": -1.01, "to": -0.4, "shift": 1.2,
         "faces": ["sides", "bottom"]}
styles = {
    "skin": flat("pallid", 3.6, BELLY, grain=0.7),
    "skin_low": flat("pallid", 5.0, grain=0.4),
    "head": flat("pallid", 3.9, BELLY, grain=0.6),
    "jaw": flat("pallid", 3.2, {"id": "inner", "op": "fill", "ramp": "blush", "tone": 0.4, "faces": ["top"]},
                grain=0.3),
    "teeth": card_style("tooth", 1, {"y": "tooth:1", "Y": "tooth:0"}, light=0.1),
    "fin": card_style("blush", 2, {"m": "blush:2", "r": "blush:1", "e": "pallid:6"}),
}
# big vanilla-like eyes (a white behind a black pupil, a glint in the pupil's top front), a blush on the cheeks,
# freckles down the back, a dark mouth line
EYE = vanilla_eye(8.0, 8.0, w=3, h=3, pupil=2, lid=False)


def glint(x, y, z, f):
    return "h" if f in ("left", "right") and 7 < y < 8 and 7 < z < 8 else "."


def cheeks(x, y, z, f):
    return "c" if f in ("left", "right") and 3 < y < 5 and 6 < z < 9 else "."


_frk = mottle(3, 2.2, 0.8, "d")


def freckles(x, y, z, f):
    return _frk(x, y, z, f) if f != "bottom" and y > 6 else "."


def mouth(x, y, z, f):
    return "n" if f in ("left", "right", "front") and 3 < y < 4 and z > 8 else "."


KEY = {"k": "ink:0", "W": "eyewhite:2", "w": "eyewhite:1", "h": "glint:1", "l": "pallid:1", "u": "pallid:1",
       "c": "blush:1", "d": "pallid:2", "n": "pallid:0"}
marks(R, "head", combine(glint, EYE, cheeks, mouth, freckles), KEY)
marks(R, "snout", combine(mouth, freckles), KEY)
for pid in ("body", "tail"):
    marks(R, pid, freckles, KEY)

# ======================================================================= animation
REST = {}
TAIL = ["tail", "tail_fin"]


def fins(amp=1.0, cycles=2, phase=0.0):
    return [osc("fin_l", "y", 22 * amp, cycles, phase), osc("fin_r", "y", -22 * amp, cycles, phase + 0.5),
            osc("fin_top", "z", 8 * amp, cycles, phase + 0.1), osc("fin_anal", "z", -8 * amp, cycles, phase + 0.3)]


ANIM = {}
# swim: a quick, eager wiggle: the tail beats, the body counter-yaws, the fins whir
L = 1.0
ANIM["swim"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=fins(1.0, 3) + [
    wave(TAIL, "y", 28, 2, lag=0.15, growth=1.3), osc("body", "y", -7, 2, 0.05), osc("head", "y", -3, 2, 0.12),
    osc("body", None, [0, 0.3, 0], 2, 0.2, ch="position")])
# idle: hovering in place: fins sculling, a slow tail sway, the mouth working
L = 2.5
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=fins(0.6, 3) + [
    wave(TAIL, "y", 10, 1, lag=0.18, growth=1.3), osc("jaw", "x", 6, 2, 0.2, bias=4),
    osc("body", None, [0, 0.4, 0], 1, 0.0, ch="position"), osc("body", "x", 3, 1, 0.3)])
# latched: clamped onto a female by its jaws (the `bite` locator stays put): the jaw shut tight, the head braced, the
# body trailing back and down at about 30 degrees, limp in her wake: the tail and fins waving slowly, a little tug
# now and then
HANG = add(r("jaw", -4), r("head", 12), r("body", -28), r("tail", -12), r("fin_l", 0, 30, 20), r("fin_r", 0, -30, -20),
           r("fin_top", 0, 0, 0))
L = 2.0
ANIM["latched"] = timeline(L, [(0.0, HANG, None), (L, HANG, None)], loop=True, extra=[
    wave(TAIL, "y", 14, 1, lag=0.2, growth=1.4), osc("body", "y", 5, 1, 0.1), osc("body", "z", 4, 1, 0.35),
    osc("fin_l", "y", 10, 2, 0.0), osc("fin_r", "y", -10, 2, 0.5),
    keys("head", "y", [[0, 0], [1.2, 0], [1.3, 6], [1.45, -5], [1.6, 0], [2.0, 0]]),
])
# bite: the snap of latching on: the jaw gapes, the fish darts forward, the jaw clamps shut with a shake
OPEN = add(r("jaw", 40), r("head", -8), pos("body", 0, 0, -0.6))
SNAP = add(r("jaw", -4), pos("body", 0, 0, 1.0), r("head", 4))
ANIM["bite"] = timeline(0.4, [(0.0, REST, None), (0.12, OPEN, "out"), (0.2, SNAP, "in"), (0.4, HANG, "ease")],
                        extra=[shake("body", 0.2, 0.38, 8, freq=14, axis=1)])

for clip in ANIM.values():
    clip["grounded"] = False

spec = {
    "name": "Anglerfish Male",
    "description": "The Winterworks male anglerfish: a small, pale, big-eyed fish of its own design (vanilla-like "
                   "eyes, a faint blush, hooked denticles on the jaw for latching onto a female, soft translucent "
                   "fins, no lure). Built at about 3x its in-game size (draw at 0.3). Minecraft pixel units, density 1.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "grounded": False,
    "budget": {"tris": 200, "colors": 32},
    "light": LIGHT,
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
