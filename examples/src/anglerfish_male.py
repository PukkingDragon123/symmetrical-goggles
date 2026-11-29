"""Builds examples/anglerfish_male.json: the male Anglerfish (Winterworks, Tides & Treasures; round 3: the detailed
density-2 design, made to match the female in anglerfish.py).

    python examples/src/anglerfish_male.py examples/anglerfish_male.json

The male is its own little fish, clearly not a small female, in the female's style: a plump, pale, velvety body
(pallid pink-cream skin with a soft sheen, tiny warts and pale pores, darker freckles over the back, a row of
lateral-line pits, a faint blush on the cheeks), a big round head with **big round eyes** painted flat on its sides
(a dark lid ring, a silvery iris, a large black pupil and a bright catch-light), the huge nostrils male anglerfish
smell the females by, a stubby snout over a short jaw whose tip is lined with **hooked denticles** for latching on,
soft translucent fan fins with torn edges, a ragged dorsal and anal fin, a rounded fan tail, and no lure.

Built at **density 2, at about 3 times its in-game size** (about 13 x 13 x 27 px with the fins): draw it at 0.3
(Anglerfish.MALE_SCALE: about half a block long in game; the male's hitbox is 0.4). Every box is a whole number of
texels, so the model exports 1:1 to a vanilla entity model:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/anglerfish_male.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/anglerfish_male

Faces +Z, the lowest point at y = 0, "left" is +X; the root (body) pivots in the middle of the body at y = 5.5
(AnglerfishRenderer.MALE_PIVOT_Y).

Bones: body, head, jaw, teeth, fin_l, fin_r, fin_top, fin_anal, tail, tail_fin, eye_l, eye_r (empty bones at the
painted eyes), and the locator `bite` (the jaw's tip, (0, 4, 12): the point that touches the female's skin when it
latches). Clips: swim 1.0, idle 2.5 (loops), **latched** 2.0 (loop: clamped onto a female by the jaws at `bite`, the
body trailing back and down at about 30 degrees, limp, the tail and fins waving in her wake), bite 0.4 (the snap of
latching on). No glow. Place a latched male so its `bite` locator sits on one of the female's `latch_l`, `latch_r`
or `latch_belly` locators (anglerfish.json), turned to face into her skin.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (GLOSS, LIGHT, LR, M, ROOT, Rig, add, disc_eye, dump, fan_fin, fangs, flat_eye,  # noqa
                            keep_names, keys, osc, pattern_stamps, pos, r, ragged_fin, ramps, rest_on_ground, ring,
                            rounded, sc, shake, timeline, wave)

DENSITY = 2
R = Rig(density=DENSITY, bone_style="skin")
part, bone, card = R.part, R.bone, R.card

# ======================================================================= trunk: a plump, pale teardrop
rounded(R, "body", None, [8, 8, 8], "skin_body", centre=(0, 6.0, -2.5), at=(0, 6.0, -1.0), cut=(0.66, 0.8), steps=4)
part("belly", "body", [5.5, 1, 6], "skin_belly", centre=(0, 1.75, -2.0))
for s in (1, -1):
    n = LR(s)
    for k, (x, y, z, sz) in enumerate(((3.75, 8.5, -1.5, 1.5), (3.75, 4.0, -4.5, 1.0))):
        part(f"wart_{n}{k}", "body", [1, sz, sz], "wart", centre=M((x + 0.25, y, z), s))
part("wart_top", "body", [1.5, 0.5, 1.5], "wart", centre=(0.5, 10.25, -3.0))

# ======================================================================= head: big and round, the eyes on its flat sides
EYE = (4.5, 6.5, 4.25)          # the left eye's centre, painted flat on the head's side
rounded(R, "head", "body", [9, 8.5, 6.5], "skin_head", centre=(0, 6.5, 4.25), at=(0, 6.0, 1.5), cut=(0.72, 0.82),
        steps=4)
rounded(R, "crown", "head", [6, 1.5, 4.5], "skin_back", centre=(0, 11.0, 3.75), skip=("y",))
rounded(R, "snout", "head", [6, 4, 2.5], "skin_snout", centre=(0, 7.0, 8.25), skip=("y",))
part("lip_up", "head", [6.5, 1, 3], "lip", centre=(0, 4.75, 8.25))
for s in (1, -1):
    n = LR(s)
    bone(f"eye_{n}", "head", at=M(EYE, s))
    part(f"brow_{n}", "head", [1.5, 1, 3], "wart", centre=M((3.5, 10.5, 4.75), s))
    card(f"tassel_{n}", "head", ["f.", "ff", ".t"], "fin", at=M((4.5, 4.0, 3.0), s), offset=(0, -0.75, 0), plane="yz")

# ======================================================================= the jaw: short, its tip lined with hooked denticles
bone("jaw", "head", at=(0, 4.0, 3.5))
part("jaw_plate", "jaw", [6, 1.5, 6.5], "skin_jaw", centre=(0, 3.25, 7.25))
rounded(R, "chin", "jaw", [5, 2, 1.5], "skin_jaw", centre=(0, 3.5, 10.75), skip=("y", "m"), cut=(0.75, 0.67))
part("jaw_floor", "jaw", [5, 0.5, 5.5], "maw", centre=(0, 4.25, 7.25), hide=["bottom"])
bone("teeth", "jaw", at=(0, 4.5, 11.5))
# hooked denticles: short, curving in, along the chin's tip and down the jaw's sides
card("teeth_front", "teeth", fangs(9, 3, every=3, seed=4, lean=1.0, minlen=0.7, skip=0.0), "teeth",
     at=(0, 4.5, 11.55), offset=(0, 0.75, 0), plane="xy", rot=(-14, 0, 0))
for s in (1, -1):
    card(f"teeth_{LR(s)}", "teeth", fangs(8, 2, every=3, seed=6 + s, lean=0.5, minlen=0.7), "teeth",
         at=M((2.6, 4.25, 8.5), s), offset=(0, 0.75, 0), plane="yz", rot=(0, 0, s * 12))
bone("bite", "jaw", at=(0, 4.25, 12.0))

# ======================================================================= fins and tail
TIPS = [(8.0, 0.8), (10.5, 2.5), (11.5, 5.0), (11.0, 7.5), (9.0, 9.2)]
for s in (1, -1):
    n = LR(s)
    card(f"fin_{n}", "body", fan_fin(12, 10, (0.5, 5.0), TIPS, seed=13 + s, torn=0.4, scallop=0.32, spot="s",
                                     spots=2), "fin", at=M((4.0, 5.0, 0.0), s), offset=(0, 0, -2.75), plane="yz",
         rot=(0, s * -46, s * -14))
card("fin_top", "body", ragged_fin(12, 6, seed=23, rays=5, torn=0.4), "fin", at=(0, 10.0, -4.0),
     offset=(0, 1.5, -2.5), plane="yz", rot=(-6, 0, 0))
rounded(R, "tail", "body", [5, 6, 4], "skin_tail", centre=(0, 6.0, -8.5), at=(0, 6.0, -6.5))
part("tail_stalk", "tail", [3.5, 4.5, 2.5], "skin_tail", centre=(0, 6.0, -11.5))
card("tail_fin", "tail", fan_fin(12, 14, (0.5, 7.0), [(6.0, 0.6), (9.5, 1.6), (11.6, 4.5), (11.8, 7.0), (11.6, 9.5),
                                                       (9.5, 12.4), (6.0, 13.4)], seed=33, torn=0.5, scallop=0.3),
     "fin", at=(0, 6.0, -12.5), offset=(0, 0, -3.0), plane="yz")
card("fin_anal", "tail", ragged_fin(8, 4, seed=43, rays=4, root_side="top", torn=0.3), "fin",
     at=(0, 2.5, -7.0), offset=(0, -1.0, -2.0), plane="yz", rot=(10, 0, 0))

# ======================================================================= palette and paint
RAMPS = ramps("tooth", "pupil", "maw",
              # pallid, faintly pink-cream deep-sea skin: plum-brown shadows up to a pearly sheen
              pallid=["#211819", "#302324", "#413031", "#533f3e", "#674f4d", "#7c615d", "#92746e", "#a88880",
                      "#bd9d93", "#d0b2a7", "#e0c6bb", "#eed9cf", "#f8ebe3"],
              # the cheeks' blush, the gums and the fins' translucent membrane
              blush=["#4a2229", "#663039", "#83414b", "#9f5660", "#b96e76", "#cf8b8f", "#e1a9aa"],
              # big eyes: a silvery, faintly blue iris
              silver=["#151a20", "#252e37", "#3a4550", "#53606b", "#6f7d87", "#8e9ba3", "#b0bcc2", "#d6dee1",
                      "#f4f8f8"])
brush = {"flow": "horizontal", "length": 1.5, "width": 0.6, "rough": 0.45, "overshoot": 0.25,
         "textures": {"pallid": "organic"}}
RIM = {"light": 1, "dark": 1, "light_shift": 1.6, "dark_shift": -1.4}
VELVET = {"id": "velvet", "op": "noise", "scale": 1.6, "amount": 0.45}
WARTS = {"id": "warts", "op": "scales", "shape": "round", "along": "z", "size": [1.0, 1.0], "gap": 0.5,
         "highlight": 0.7, "shadow": -0.8, "jitter": 0.8, "faces": ["top", "sides"]}
PORES = {"id": "pores", "op": "spots", "count": 6, "radius": [0.25, 0.3], "ramp": "pallid", "tone": 12.0,
         "post": True, "min_gap": 1.0, "faces": ["top", "sides"]}
FRECKLES = {"id": "freckles", "op": "spots", "count": 9, "radius": [0.3, 0.6], "ramp": "pallid", "tone": 5.0,
            "min_gap": 1.0, "faces": ["top", "sides"], "where": {"y": [0.1, 1.01]},
            "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 0.8}}
PALE_BELLY = {"id": "pale_belly", "op": "gradient", "axis": "y", "amount": -0.8}
SHEEN = {"id": "sheen", "op": "spots", "count": 2, "radius": [0.6, 0.9], "stretch": [1, 0.5, 2], "shift": 1.4,
         "faces": ["top"], "roughness": 0.4}
BLUSH = {"id": "blush", "op": "patches", "scale": 1.4, "threshold": 0.72, "ramp": "blush", "tone": 6.0,
         "faces": ["sides"], "where": {"y": [-1.01, 0.1]}}
styles = {
    "skin": {"ramp": "pallid", "tone": 8.0, "rim": RIM},
    "skin_body": {"ramp": "pallid", "tone": 8.2, "rim": RIM,
                  "layers": [VELVET, PALE_BELLY, WARTS, FRECKLES, SHEEN, PORES, GLOSS]},
    "skin_back": {"ramp": "pallid", "tone": 7.6, "rim": RIM, "layers": [VELVET, WARTS, dict(FRECKLES, count=5), PORES,
                                                                       GLOSS]},
    "skin_belly": {"ramp": "pallid", "tone": 10.0, "rim": RIM,
                   "layers": [VELVET, {"id": "folds", "op": "stripes", "axis": "x", "period": 1.5, "width": 0.25,
                                       "shift": -1.0, "wobble": 0.3, "faces": ["bottom", "sides"]}]},
    "skin_head": {"ramp": "pallid", "tone": 8.6, "rim": RIM,
                  "layers": [VELVET, PALE_BELLY, WARTS, dict(FRECKLES, seed=5, count=6), BLUSH, SHEEN,
                             dict(PORES, count=8), GLOSS]},
    # the snout: two huge nostrils (male anglerfish smell their way to the females)
    "skin_snout": {"ramp": "pallid", "tone": 8.8, "rim": RIM,
                   "layers": [VELVET, WARTS,
                              {"id": "nostrils", "op": "spots", "centers": [[1.75, 1.25, 1.0, 0.4],
                                                                            [-1.75, 1.25, 1.0, 0.4]],
                               "ramp": "pallid", "tone": 1.0, "faces": ["front", "top"],
                               "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 2.0}}]},
    "lip": {"ramp": "pallid", "tone": 6.4, "rim": {"light": 1, "dark": 0, "light_shift": 1.4}, "brush": {"off": True},
            "layers": [{"id": "gum", "op": "fill", "ramp": "blush", "tone": 2.0, "faces": ["bottom"]}]},
    "skin_jaw": {"ramp": "pallid", "tone": 8.0, "rim": RIM,
                 "layers": [VELVET, WARTS, dict(PORES, count=4),
                            {"id": "inner", "op": "fill", "ramp": "blush", "tone": 2.4, "faces": ["top"]},
                            {"id": "throat", "op": "stripes", "axis": "x", "period": 1.5, "width": 0.22,
                             "shift": -1.0, "faces": ["bottom"]}, GLOSS]},
    "maw": {"ramp": "maw", "tone": 3.0, "light": 0.5, "rim": {"light": 0, "dark": 1, "dark_shift": -1.4},
            "brush": {"off": True},
            "layers": [{"id": "tongue", "op": "band", "axis": "x", "from": -0.35, "to": 0.35, "ramp": "maw",
                        "tone": 5.0, "faces": ["top"]}]},
    "skin_tail": {"ramp": "pallid", "tone": 8.0, "rim": RIM, "brush": {"flow": "z"},
                  "layers": [VELVET, PALE_BELLY, WARTS, dict(FRECKLES, seed=9, count=4), dict(PORES, count=3),
                             GLOSS]},
    "wart": {"ramp": "pallid", "tone": 9.4, "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.8},
             "brush": {"off": True}},
    "teeth": {"ramp": "tooth", "tone": 4, "light": 0, "brush": {"off": True},
              "art_key": {"y": "tooth:4", "z": "tooth:2", "Y": "tooth:6"}},
    # fins: a translucent pink membrane with pale rays and a few freckles
    "fin": {"ramp": "blush", "tone": 4.0, "light": 0.3, "brush": {"off": True},
            "layers": [{"id": "veil", "op": "noise", "scale": 1.0, "amount": 0.6}],
            "art_key": {"r": "pallid:10", "t": "pallid:12", "e": "blush:6", "f": "blush:5", "m": "blush:4",
                        "s": "pallid:6"}},
}


def lateral_line(size, centre, y, every=3):
    """A row of pale lateral-line pits (a lit texel over a dark one) along both flanks of a box at height y."""
    def fn(x, yy, z):
        k = int(round((z + 100) * DENSITY))
        if k % every:
            return "."
        if abs(yy - y) < 0.3:
            return "P"
        if abs(yy - (y - 0.5)) < 0.3:
            return "Q"
        return "."
    return [dict(st, key={"P": "pallid:11", "Q": "pallid:6"})
            for st in pattern_stamps(size, DENSITY, fn, centre, faces=("left", "right"))]


for p_ in R.P:
    if p_["id"] == "body":
        p_["paint"] = {"stamps": lateral_line(p_["size"], (0, 6.0, -2.5), 6.5)}
# the eyes: big and round, flat on the head's sides: a dark lid ring, a silvery iris lit low, a large black pupil
# with a bright catch-light, a pale rim of skin round it
flat_eye(R, "head", EYE, disc_eye(8, iris=6, pupil=4, rim="e"),
         {"e": "pallid:11", "k": "pallid:1", "i": "silver:3", "I": "silver:5", "J": "silver:6", "p": "pupil:0",
          "W": "silver:8", "w": "silver:4"})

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
# swim: a quick, eager wiggle: the tail beats, the body counter-yaws, the head bobs, the fins whir
L = 1.0
ANIM["swim"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=fins(1.0, 3) + [
    wave(TAIL, "y", 28, 2, lag=0.15, growth=1.3), osc("body", "y", -7, 2, 0.05), osc("head", "y", -3, 2, 0.12),
    osc("body", "z", 2, 1, 0.3), osc("jaw", "x", 4, 2, 0.4, bias=2),
    osc("body", None, [0, 0.3, 0], 2, 0.2, ch="position")])
# idle: hovering in place: fins sculling, a slow tail sway, the mouth working, the big eyes' owner bobbing
L = 2.5
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=fins(0.6, 3) + [
    wave(TAIL, "y", 10, 1, lag=0.18, growth=1.3),
    keys("jaw", "x", [[0, 2], [0.8, 2], [1.1, 10], [1.4, 10], [1.8, 2], [2.5, 2]]),
    osc("body", None, [0, 0.4, 0], 1, 0.0, ch="position"), osc("body", "x", 3, 1, 0.3),
    osc("head", "x", -2, 1, 0.45)])
# latched: clamped onto a female by its jaws (the `bite` locator stays put): the jaw shut tight, the head braced, the
# body trailing back and down at about 30 degrees, limp in her wake: the tail and fins waving slowly, a little tug
# now and then
HANG = add(r("jaw", -4), r("head", 12), r("body", -28), r("tail", -12), r("fin_l", 0, 30, 20), r("fin_r", 0, -30, -20),
           r("fin_top", -10), r("fin_anal", 12))
L = 2.0
ANIM["latched"] = timeline(L, [(0.0, HANG, None), (L, HANG, None)], loop=True, extra=[
    wave(TAIL, "y", 14, 1, lag=0.2, growth=1.4), osc("body", "y", 5, 1, 0.1), osc("body", "z", 4, 1, 0.35),
    osc("fin_l", "y", 10, 2, 0.0), osc("fin_r", "y", -10, 2, 0.5),
    keys("head", "y", [[0, 0], [1.2, 0], [1.3, 6], [1.45, -5], [1.6, 0], [2.0, 0]]),
])
# bite: the snap of latching on: the jaw gapes, the fish darts forward, the jaw clamps shut with a shake
OPEN = add(r("jaw", 40), r("head", -8), r("teeth", -10), pos("body", 0, 0, -0.6))
SNAP = add(r("jaw", -4), pos("body", 0, 0, 1.0), r("head", 4))
ANIM["bite"] = timeline(0.4, [(0.0, REST, None), (0.12, OPEN, "out"), (0.2, SNAP, "in"), (0.4, HANG, "ease")],
                        extra=[shake("body", 0.2, 0.38, 8, freq=14, axis=1)])

for clip in ANIM.values():
    clip["grounded"] = False

spec = {
    "name": "Anglerfish Male",
    "description": "The Winterworks male anglerfish: a small, plump, pale velvety fish in the female's style, with "
                   "big round silvery eyes painted flat on its head, huge nostrils, freckles and pale pores, hooked "
                   "denticles on its jaw's tip for latching onto a female, translucent torn fins and no lure. Built at "
                   "about 3x its in-game size (draw at 0.3). Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "grounded": False,
    "budget": {"tris": 600, "colors": 48},
    "light": LIGHT,
    "brush": brush,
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
