"""Builds examples/anglerfish_male.json: the male Anglerfish (Winterworks, Tides & Treasures; round 5: a small,
detailed anglerfish in the female's style).

    python examples/src/anglerfish_male.py examples/anglerfish_male.json

The male is a small anglerfish built with the female's design language (anglerfish.py) and painted with her paint
(sea_detail_kit.angler_look): the same dark, velvety, lumpy globe of a head and trunk (warts, pale freckle pores,
darker mottling, a row of lateral-line pits), the same underbite jaw lined with glassy needle fangs (fewer and
shorter: the hooked denticles he latches on with), the female's milky round eyes painted flat on the head (bigger
for his size: males hunt females by sight and smell), ragged torn fins, a fan tail, and on the forehead only a
**tiny stubby lure** (a short ringed stub with a small dull bulb that does not glow).

Built at **density 4** at about 3 times its in-game size (about 12 x 11 x 18 px with the fins and tail): draw it at
0.3 (Anglerfish.MALE_SCALE; the male's hitbox is 0.4). Every box is a whole number of texels, so the model exports
1:1 to a vanilla entity model:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/anglerfish_male.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/anglerfish_male

Faces +Z, the lowest point at y = 0, "left" is +X; the root (body) pivots in the middle of the trunk (its height is
read by Anglerfish.MALE_PIVOT_Y from the export).

Bones: body, head, jaw, teeth, fin_l, fin_r, fin_top, fin_anal, tail, tail_fin, eye_l, eye_r (empty bones at the
painted eyes), stalk and lure (the stub lure), and the locator `bite` (the tip of the lower jaw: the point that
touches the female's skin when it latches). Clips: swim 1.0, idle 2.5 (loops), **latched** 2.0 (loop: clamped onto
a female by the jaw at `bite`, the body trailing back and down at about 30 degrees, limp, the tail and fins waving in
her wake), bite 0.4 (the snap of latching on). No glow. Place a latched male so its `bite` locator sits on one of the
female's `latch_l`, `latch_r` or `latch_belly` locators (anglerfish.json), turned to face into her skin.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import (FINISH_LIGHT, LR, M, ROOT, Rig, add, angler_look, dump, fan_fin, fangs,  # noqa
                            flat_eye, keys, limb, osc, pattern_stamps, pos, r, ragged_fin, rest_on_ground, rounded,
                            sc, shake, timeline, wave)

DENSITY = 4
K = 0.32                      # the male against the female: every female measure (in her pixels) times K
R = Rig(density=DENSITY, bone_style="skin")
part, bone, card = R.part, R.bone, R.card


def q(v):
    """A size in the female's pixels -> the male's, snapped to whole texels."""
    return max(1.0 / DENSITY, round(v * K * DENSITY) / DENSITY)


def p3(x, y, z):
    """A point in the female's pixels -> the male's (on the half-texel grid)."""
    return tuple(round(v * K * DENSITY * 2) / (DENSITY * 2) for v in (x, y, z))


def S(*v):
    return [q(a) for a in v]


def art_k(n):
    """A card-art length (texels at her density 2) -> texels at his density."""
    return max(2, int(round(n * K * DENSITY / 2)))


# ======================================================================= trunk: the back half of a lumpy globe
rounded(R, "body", None, S(19, 18, 12), "skin_body", centre=p3(0, 15.5, -5.5), at=p3(0, 15, -3.0), cut=(0.62, 0.8),
        steps=4)
part("belly", "body", S(14, 2, 9), "skin_belly", centre=p3(0, 6.5, -5.0))
rounded(R, "rump", "body", S(12, 12, 5), "skin_body", centre=p3(0, 15.0, -13.0), skip=("y",), cut=(0.66, 0.8))
for s in (1, -1):
    n = LR(s)
    for k, (x, y, z, sz) in enumerate(((9.75, 20.0, -3.5, 3.0), (9.75, 11.5, -8.0, 2.5))):
        part(f"wart_{n}{k}", "body", S(1.5, sz, sz), "wart", centre=M(p3(x, y, z), s))
part("wart_top0", "body", S(2.5, 1, 2.5), "wart", centre=p3(2.5, 25.0, -5.0))

# ======================================================================= head: the front half, the upper jaw, eyes
EYE = p3(11.0, 19.5, 4.0)        # the left eye's centre, painted flat on the head's flat side
rounded(R, "head", "body", S(22, 18, 11), "skin_head", centre=p3(0, 17.5, 3.5), at=p3(0, 15.0, -1.0), cut=(0.6, 0.8),
        steps=4)
rounded(R, "crown", "head", S(15, 2, 8), "skin_back", centre=p3(0, 27.0, 2.5), skip=("y",))
rounded(R, "face", "head", S(19, 8, 7), "skin_head", centre=p3(0, 20.5, 8.0), rot=(32, 0, 0), skip=("m",),
        cut=(0.7, 0.85))
rounded(R, "snout", "head", S(18, 5, 4), "skin_snout", centre=p3(0, 14.0, 10.5), skip=("y",))
part("lip_up", "head", S(19, 1.5, 7), "lip", centre=p3(0, 11.0, 8.5))
for s in (1, -1):
    n = LR(s)
    part(f"brow_{n}", "head", S(3, 2.5, 4), "wart", centre=M(p3(8.0, 25.0, 5.5), s))
    bone(f"eye_{n}", "head", at=M(EYE, s))

# ======================================================================= the jaw: a smaller underbite, hooked fangs
JAW_AT = p3(0, 10.5, -1.5)
part("jaw", "head", S(24, 4, 15), "skin_jaw", at=JAW_AT, centre=p3(0, 7.0, 6.5), rot=(-6, 0, 0))
rounded(R, "chin", "jaw", S(23, 7, 3), "skin_jaw", centre=p3(0, 9.0, 14.5), skip=("y",))
part("jaw_floor", "jaw", S(20, 1, 12), "maw", centre=p3(0, 9.0, 7.0), hide=["bottom"])
for s in (1, -1):
    n = LR(s)
    part(f"jaw_side_{n}", "jaw", S(1.5, 3.5, 12), "skin_jaw", centre=M(p3(11.25, 9.75, 7.0), s))
# the locator `bite`: the top of the lower jaw's tip (between the front fangs), where he clamps onto a female
bone("bite", "jaw", at=p3(0, 12.5, 16.0))
bone("teeth", "jaw", at=p3(0, 13.0, 14.5))
def half(n):
    """Half a card-art length (texels) in pixels."""
    return n / DENSITY / 2


card("teeth_front", "teeth", fangs(art_k(42), art_k(11), every=3, seed=3, lean=1.5, minlen=0.5), "teeth",
     at=p3(0, 12.5, 16.1), offset=(0, half(art_k(11)), 0), plane="xy", rot=(-14, 0, 0))
for s in (1, -1):
    n = LR(s)
    card(f"teeth_{n}", "teeth", fangs(art_k(24), art_k(8), every=3, seed=5 + s, lean=1.0, minlen=0.45), "teeth",
         at=M(p3(10.6, 11.5, 7.5), s), offset=(0, half(art_k(8)), 0), plane="yz", rot=(0, 0, s * 16))
card("teeth_up", "head", fangs(art_k(34), art_k(7), every=3, seed=8, up=False, lean=0.8, minlen=0.5), "teeth",
     at=p3(0, 11.0, 12.0), offset=(0, -half(art_k(7)), 0), plane="xy")

# ======================================================================= the tiny stubby lure
BASE = np.array(p3(0, 27.5, 5.0))
part("stalk_base", "head", S(4, 1.5, 4), "wart", centre=BASE + (0, q(0.75), 0))
tip = limb(R, "stalk", "head", BASE, BASE + (0, q(4.5), q(2.5)), q(1.5), "stalk")
bone("lure", "stalk", at=tip)
rounded(R, "lure_bulb", "lure", S(4, 4, 4), "bulb_dull", centre=tip + (0, -q(0.5), q(1.0)), cut=(0.62, 0.81))

# ======================================================================= fins and tail
TIPS = [(17.5, 1.0), (21.5, 3.5), (23.5, 7.5), (23.0, 11.5), (20.5, 15.0), (16.0, 17.0)]

def sc_pts(pts, k):
    return [(x * k, y * k) for x, y in pts]


FK = K * DENSITY / 2                 # her card art (texels at density 2) -> his
for s in (1, -1):
    n = LR(s)
    card(f"fin_{n}", "body", fan_fin(art_k(24), art_k(18), (1.0, 9.0 * FK), sc_pts(TIPS, FK), seed=11 + s,
                                     torn=0.5, scallop=0.3), "fin",
         at=M(p3(9.5, 11.0, -4.0), s), offset=(0, 0, -half(art_k(24)) + 0.25), plane="yz", rot=(0, s * -48, s * -12))
card("fin_top", "body", ragged_fin(art_k(22), art_k(11), seed=22, rays=5, torn=0.2), "fin", at=p3(0, 24.0, -8.5),
     offset=(0, half(art_k(11)), -half(art_k(22))), plane="yz", rot=(-6, 0, 0))
rounded(R, "tail", "body", S(9, 10, 5), "skin_tail", centre=p3(0, 15.0, -16.5), at=p3(0, 15.0, -14.0))
part("tail_stalk", "tail", S(6, 7, 3), "skin_tail", centre=p3(0, 15.0, -20.0))
card("tail_fin", "tail", fan_fin(art_k(22), art_k(24), (0.5, 12.0 * FK),
                                 sc_pts([(10.0, 0.8), (16.5, 2.0), (20.8, 7.0), (21.6, 12.0), (20.8, 17.0),
                                         (16.5, 22.0), (10.0, 23.2)], FK), seed=31, torn=0.6, scallop=0.32),
     "fin", at=p3(0, 15.0, -21.0), offset=(0, 0, -half(art_k(22)) + 0.25), plane="yz")
card("fin_anal", "tail", ragged_fin(art_k(14), art_k(7), seed=41, rays=4, root_side="top", torn=0.3), "fin",
     at=p3(0, 10.5, -14.5), offset=(0, -half(art_k(7)), -half(art_k(14)) + 0.25), plane="yz", rot=(12, 0, 0))

# ======================================================================= paint: the female's, at his size
RAMPS, brush, styles, EYE_ART, EYE_KEY = angler_look(K)
# his lure is only a stub: a small, dull bulb of pale skin with a faint teal sheen (it does not glow)
styles["bulb_dull"] = {"ramp": "abyss", "tone": 8.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.8,
                                                              "dark_shift": -1.4},
                       "brush": {"off": True}, "dither": 0,
                       "layers": [{"id": "sheen", "op": "band", "axis": "y", "from": -1.01, "to": -0.2,
                                   "ramp": "lureglow", "tone": 2.4, "faces": ["sides", "front", "bottom"]},
                                  {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 1,
                                   "inset": 0, "density": 0.8, "shift": 2.0}]}


def lateral_line(size, centre, y, every=3):
    """A row of pale lateral-line pits (a lit texel over a dark one) along both flanks of a box at height y."""
    def fn(x, yy, z):
        k = int(round((z + 100) * DENSITY))
        if k % every:
            return "."
        if abs(yy - y) < 0.13:
            return "P"
        if abs(yy - (y - 0.25)) < 0.13:
            return "Q"
        return "."
    return [dict(st, key={"P": "abyss:11", "Q": "abyss:1"})
            for st in pattern_stamps(size, DENSITY, fn, centre, faces=("left", "right"))]


for p_ in R.P:
    if p_["id"] == "body":
        p_["paint"] = {"stamps": lateral_line(p_["size"], p3(0, 15.5, -5.5), p3(0, 17.0, 0)[1])}
    if p_["id"] == "head":
        p_["paint"] = {"stamps": lateral_line(p_["size"], p3(0, 17.5, 3.5), p3(0, 17.0, 0)[1])}
flat_eye(R, "head", EYE, EYE_ART, EYE_KEY)

# ======================================================================= animation
REST = {}
TAIL = ["tail", "tail_fin"]


def fins(amp=1.0, cycles=2, phase=0.0):
    """Pectoral fins sculling (alternating), the dorsal and anal fins rippling."""
    return [osc("fin_l", "y", 20 * amp, cycles, phase), osc("fin_r", "y", -20 * amp, cycles, phase + 0.5),
            osc("fin_l", "x", 8 * amp, cycles, phase + 0.25), osc("fin_r", "x", 8 * amp, cycles, phase + 0.75),
            osc("fin_top", "z", 7 * amp, cycles, phase + 0.1), osc("fin_anal", "z", -7 * amp, cycles, phase + 0.3)]


def stub(amp=1.0, cycles=1, phase=0.0):
    """The little lure stub nods and the bulb wobbles behind it."""
    return [osc("stalk", "x", -6 * amp, cycles, phase), osc("lure", "x", 12 * amp, cycles, phase + 0.2),
            osc("lure", "z", 8 * amp, cycles, phase + 0.45)]


ANIM = {}
# swim: a quick, eager beat: the tail sweeps, the body counter-yaws and bobs, the fins scull, the jaw hangs open
L = 1.0
ANIM["swim"] = timeline(L, [(0.0, r("jaw", 5), None), (L, r("jaw", 5), None)], loop=True,
                        extra=fins(1.0, 2) + stub(1.2, 1, 0.1) + [
    wave(TAIL, "y", 28, 2, lag=0.15, growth=1.3), osc("body", "y", -6, 2, 0.05), osc("head", "y", -3, 2, 0.12),
    osc("body", "z", 2, 1, 0.3), osc("jaw", "x", 3, 2, 0.4),
    osc("body", None, [0, 0.25, 0], 2, 0.2, ch="position")])
# idle: hanging in the dark: fins sculling, a slow tail sway, the jaw breathing open and shut, the eyes roving
L = 2.5
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=fins(0.6, 3) + stub(1.0, 1) + [
    wave(TAIL, "y", 10, 1, lag=0.18, growth=1.3),
    keys("jaw", "x", [[0, 2], [0.8, 2], [1.2, 14], [1.5, 14], [1.9, 2], [2.5, 2]]),
    osc("body", None, [0, 0.3, 0], 1, 0.0, ch="position"), osc("body", "x", 2.5, 1, 0.3),
    osc("head", "x", -2, 1, 0.45)])
# latched: clamped onto a female by the jaw (the `bite` locator stays put): the jaw shut tight on her skin, the body
# trailing back and down at about 30 degrees, limp in her wake: the tail and fins waving slowly, a tug now and then
HANG = add(r("jaw", -4), r("head", 12), r("body", -28), r("tail", -12), r("fin_l", 0, 30, 20), r("fin_r", 0, -30, -20),
           r("fin_top", -10), r("fin_anal", 12), r("stalk", 14))
L = 2.0
ANIM["latched"] = timeline(L, [(0.0, HANG, None), (L, HANG, None)], loop=True, extra=[
    wave(TAIL, "y", 14, 1, lag=0.2, growth=1.4), osc("body", "y", 5, 1, 0.1), osc("body", "z", 4, 1, 0.35),
    osc("fin_l", "y", 10, 2, 0.0), osc("fin_r", "y", -10, 2, 0.5), osc("lure", "x", 10, 1, 0.3),
    keys("head", "y", [[0, 0], [1.2, 0], [1.3, 6], [1.45, -5], [1.6, 0], [2.0, 0]]),
])
# bite: the snap of latching on: the jaw drops open, the fish darts forward, the jaw clamps shut with a shake
OPEN = add(r("jaw", 38), r("head", -8), r("teeth", -10), pos("body", 0, 0, -0.6))
SNAP = add(r("jaw", -4), pos("body", 0, 0, 1.0), r("head", 4), sc("body", 0.05, -0.05, 0.05))
ANIM["bite"] = timeline(0.4, [(0.0, REST, None), (0.12, OPEN, "out"), (0.2, SNAP, "in"), (0.4, HANG, "ease")],
                        extra=[shake("body", 0.2, 0.38, 8, freq=14, axis=1)])

for clip in ANIM.values():
    clip["grounded"] = False

spec = {
    "name": "Anglerfish Male",
    "description": "The Winterworks male anglerfish: a small anglerfish in the female's style: a dark, velvety, "
                   "lumpy globe of a head and trunk with warts and pale freckle pores, an underbite jaw of glassy "
                   "hooked fangs, the female's milky round eyes painted flat, ragged fins and a fan tail, and a tiny "
                   "stubby lure that does not glow. Built at about 3x its in-game size (draw at 0.3). Minecraft "
                   "pixel units, density 4.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "grounded": False,
    "budget": {"tris": 1200, "colors": 64},
    "light": dict(FINISH_LIGHT, ao_height=2.0),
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
