"""Builds examples/hermit_crab.json: the Hermit Crab (Winterworks, Tides & Treasures; mods/winterworks/docs/OCEAN_UPDATE.md
section 13).

    python examples/src/hermit_crab.py examples/hermit_crab.json
    PYTHONHASHSEED=0 python -m lowpix mc export examples/hermit_crab.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/hermit_crab

A small, shy beach crab in a borrowed shell: a coral-orange front body with a pale belly, two eyes on stalks (each a
single dark dot with a glint), long thin antennae, one big claw and one small one (pale knuckles, dark-brown pincer
tips, little bumps), and two pairs of red-and-cream banded walking legs a side. It wears one of three shells (the
renderer shows one): `shell_nautilus` (cream with rust tiger flames and a dark navel), `shell_conch` (a sandy spiral
with brown bands and a rosy lip) or `shell_turtle` (a scrap of olive turtle carapace with scute plates).

Units are Minecraft pixels, density 2; faces +Z, ground at y = 0, "left" is +X. The root `crab` holds the `body`
(everything that pulls into the shell) and the `shell`. Locator `item`: the big claw's tip, where a carried item is
held. Clips: idle 2.0, walk 0.5 (loops: a sideways scuttle, the legs rippling), hide 0.5 (one-shot, hold the last
frame: legs, claws, eyes and antennae drawn into the shell), swap 1.2 (it hops out of its shell and back), pick 0.4
(the big claw snaps something up), drop 0.4 (it holds it out and lets go).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sea_detail_kit import LR, M, ROOT, Rig, add, dump, osc, pos, r, rest_on_ground, rounded, sc, timeline, wave  # noqa: E402

DENSITY = 2
R = Rig(density=DENSITY, bone_style="crab")
part, bone, card = R.part, R.bone, R.card

bone("crab", None, at=(0, 0, 0))
bone("body", "crab", at=(0, 2.75, 1.0))
# the front body: the cephalothorax that shows at the shell's mouth
rounded(R, "thorax", "body", [4.5, 2.5, 3.5], "crab", centre=(0, 2.75, 1.75), cut=(0.75, 0.8), skip=("z",))
part("face", "body", [3, 1.5, 0.5], "mouthparts", centre=(0, 2.5, 3.75))
# eyes on stalks: a single dark dot each
for s in (1, -1):
    n = LR(s)
    bone(f"eye_{n}", "body", at=M((0.9, 3.75, 3.25), s), rot=(-10, 0, s * -12))
    part(f"stalk_{n}", f"eye_{n}", [0.5, 2, 0.5], "stalk", rel=(0, 0, 0), offset=(0, 1.0, 0))
    part(f"eyeball_{n}", f"eye_{n}", [1, 1, 1], "eye", rel=(0, 2.25, 0))
    card(f"antenna_{n}", "body", ["a", "a", "a", "A", "a", "a", "A", "a", "a", "a", "A", "a"], "antenna",
         plane="yz", at=M((0.45, 3.25, 3.75), s), offset=(0, 3.0, 0), rot=(-55, s * 30, 0))

# the claws: a big one on the left, a small one on the right
CLAWS = {1: ([1, 1, 2.5], [2.5, 2.5, 3], [1, 0.5, 2]), -1: ([1, 1, 2], [1.5, 1.5, 2], [0.5, 0.5, 1.5])}
for s, (arm, hand, finger) in CLAWS.items():
    n = LR(s)
    bone(f"claw_{n}", "body", at=M((1.9, 2.25, 2.75), s), rot=(0, s * 20, 0))
    part(f"arm_{n}", f"claw_{n}", arm, "crab_limb", rel=(0, 0, 0), offset=(0, 0, arm[2] / 2))
    hz = arm[2] + hand[2] / 2
    part(f"hand_{n}", f"claw_{n}", hand, "claw", rel=(0, 0, hz))
    front = hz + hand[2] / 2
    part(f"finger_{n}", f"claw_{n}", finger, "claw_tip", rel=(0, -hand[1] / 2 + 0.25, front - 0.5), offset=(0, 0, finger[2] / 2))
    bone(f"pincer_{n}", f"claw_{n}", rel=(0, hand[1] / 2 - 0.25, front - 0.5))
    part(f"dactyl_{n}", f"pincer_{n}", finger, "claw_tip", rel=(0, 0, 0), offset=(0, 0, finger[2] / 2))
    if s > 0:
        bone("item", f"claw_{n}", rel=(0, 0, front + 1.5))

# two pairs of banded walking legs a side, splayed forward and back
LEGS = {0: (2.25, 28), 1: (0.75, -18)}
for s in (1, -1):
    n = LR(s)
    for k, (z, yaw) in LEGS.items():
        lid = f"leg_{n}{k}"
        bone(lid, "body", at=M((2.0, 2.5, z), s), rot=(0, s * yaw, s * 32))
        part(f"{lid}_upper", lid, [3, 0.5, 0.5], "leg", rel=(0, 0, 0), offset=(s * 1.5, 0, 0))
        bone(f"{lid}_knee", lid, rel=(s * 3.0, 0, 0), rot=(0, 0, s * -100))
        part(f"{lid}_lower", f"{lid}_knee", [3.5, 0.5, 0.5], "leg_tip", rel=(0, 0, 0), offset=(s * 1.75, 0, 0))

# the shells: one shown at a time
bone("shell", "crab", at=(0, 4.0, -1.5))
bone("shell_nautilus", "shell", at=(0, 4.0, -1.5))
rounded(R, "nautilus", "shell_nautilus", [4.5, 7.5, 8.5], "nautilus", centre=(0, 4.75, -2.0), cut=(0.7, 0.76), steps=4)
part("nautilus_lip", "shell_nautilus", [4, 4.5, 1], "nacre_lip", centre=(0, 3.75, 2.25))
bone("shell_conch", "shell", at=(0, 4.0, -1.5))
rounded(R, "conch", "shell_conch", [6, 5.5, 6.5], "conch", centre=(0, 4.0, -1.25), cut=(0.72, 0.82))
part("conch_whorl", "shell_conch", [4.5, 4, 4.5], "conch", at=(0, 6.0, -3.0), centre=(0, 6.75, -3.5), rot=(-25, 0, 0))
part("conch_whorl2", "shell_conch", [3, 3, 3], "conch", at=(0, 8.0, -4.75), centre=(0, 8.5, -5.0), rot=(-35, 0, 0))
part("conch_tip", "shell_conch", [1.5, 2, 1.5], "conch", at=(0, 9.5, -6.0), centre=(0, 10.0, -6.25), rot=(-45, 0, 0))
part("conch_lip", "shell_conch", [6, 4, 1.5], "conch_lip", centre=(0.25, 3.25, 2.25), rot=(0, 0, 8))
bone("shell_turtle", "shell", at=(0, 4.0, -1.5))
rounded(R, "scrap", "shell_turtle", [6.5, 4.5, 7.5], "turtle", centre=(0, 4.5, -1.25), cut=(0.62, 0.8), steps=4)
part("scrap_rim", "shell_turtle", [7, 1, 8], "turtle_rim", centre=(0, 2.5, -1.25))

# ======================================================================= palette and paint
RAMPS = {
    "crab": ["#3b0f0b", "#5a1a10", "#7c2814", "#9e3a19", "#bd5222", "#d66e31", "#e98d47", "#f5ae68", "#fbcf98"],
    "belly": ["#7a5a46", "#9c7a60", "#bc9a7c", "#d6b898", "#ead3b6", "#f6e8d2"],
    "claw_tip": ["#2a140e", "#3f1f14", "#57301d", "#704329"],
    "eye": ["#120c0e", "#21171a", "#3a2a2c", "#c9d4d8", "#f4f8f8"],
    "cream": ["#5e4c3a", "#7e6950", "#a08a6c", "#bfa98a", "#d9c7a8", "#ece0c6", "#f8f2e2"],
    "rust": ["#3a1508", "#5a220d", "#7a3313", "#9a461a", "#b55c24"],
    "nacre": ["#6a6684", "#9092b0", "#b7c0d4", "#d6e4e6", "#eef0f2", "#fff6f4"],
    "conch": ["#5a4030", "#7a5a42", "#9a7756", "#b8956e", "#d0b18a", "#e4cca8", "#f2e4c8"],
    "rose": ["#7e3f48", "#a25560", "#c4727a", "#dd9698", "#efbcb8", "#fadcd6"],
    "turtle": ["#1d2512", "#2a3519", "#3a4822", "#4c5d2c", "#607337", "#788c45", "#91a656"],
    "seam": ["#5a5226", "#857a3c", "#ae9f52", "#d0c378", "#e8dea2"],
}
RIM = {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.3}
BUMPS = {"id": "bumps", "op": "spots", "count": 6, "radius": [0.25, 0.4], "shift": 1.1, "min_gap": 0.6}
styles = {
    "crab": {"ramp": "crab", "tone": 4.6, "rim": RIM, "layers": [
        {"id": "belly", "op": "band", "axis": "y", "from": -1.01, "to": -0.35, "ramp": "belly", "tone": 3.6, "faces": ["sides", "bottom", "front"]},
        {"id": "speck", "op": "spots", "count": 5, "radius": [0.2, 0.35], "shift": 1.2, "min_gap": 0.8, "faces": ["top"]},
        {"id": "shade", "op": "gradient", "axis": "z", "amount": 0.8}]},
    "mouthparts": {"ramp": "belly", "tone": 3.2, "rim": RIM, "brush": {"off": True}},
    "stalk": {"ramp": "crab", "tone": 5.4, "rim": RIM, "brush": {"off": True}},
    "eye": {"ramp": "eye", "tone": 0.6, "light": 0.2, "brush": {"off": True},
            "layers": [{"id": "glint", "op": "rect", "rect": [0.0, 0.0, 0.5, 0.5], "ramp": "eye", "tone": 4, "faces": ["top", "front"]}]},
    "antenna": {"ramp": "crab", "tone": 5, "light": 0.2, "brush": {"off": True}, "art_key": {"a": "crab:6", "A": "crab:8"}},
    "crab_limb": {"ramp": "crab", "tone": 4.8, "rim": RIM, "layers": [BUMPS]},
    "claw": {"ramp": "crab", "tone": 5.0, "rim": RIM, "layers": [
        BUMPS, {"id": "knuckle", "op": "band", "axis": "z", "from": 0.45, "to": 1.01, "ramp": "belly", "tone": 4.6},
        {"id": "under", "op": "band", "axis": "y", "from": -1.01, "to": -0.5, "ramp": "belly", "tone": 3.8, "faces": ["sides", "bottom"]}]},
    "claw_tip": {"ramp": "claw_tip", "tone": 2.4, "rim": RIM, "brush": {"off": True}},
    "leg": {"ramp": "crab", "tone": 5.0, "rim": RIM, "brush": {"off": True},
            "layers": [{"id": "bands", "op": "stripes", "axis": "x", "period": 1.5, "width": 0.4, "ramp": "cream", "tone": 5.2}]},
    "leg_tip": {"ramp": "crab", "tone": 4.6, "rim": RIM, "brush": {"off": True},
                "layers": [{"id": "bands", "op": "stripes", "axis": "x", "period": 1.5, "width": 0.4, "ramp": "cream", "tone": 5.0},
                           {"id": "tip", "op": "band", "axis": "x", "from": -1.01, "to": -0.55, "ramp": "claw_tip", "tone": 2.4},
                           {"id": "tip2", "op": "band", "axis": "x", "from": 0.55, "to": 1.01, "ramp": "claw_tip", "tone": 2.4}]},
    "nautilus": {"ramp": "cream", "tone": 5.0, "rim": RIM, "layers": [
        {"id": "flames", "op": "stripes", "axis": [0, 0.35, 1], "period": 1.75, "width": 0.38, "ramp": "rust", "tone": 3.0, "wobble": 0.5,
         "range": [-1.0, 0.75], "bevel": {"shadow": 1, "highlight": 0}},
        {"id": "navel", "op": "spots", "centers": [[2.25, 0.5, -0.5, 1.4], [-2.25, 0.5, -0.5, 1.4]], "ramp": "rust", "tone": 1.0,
         "faces": ["left", "right"]},
        {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.5}]},
    "nacre_lip": {"ramp": "nacre", "tone": 3.6, "rim": RIM, "brush": {"off": True},
                  "layers": [{"id": "mouth", "op": "rect", "rect": [0.2, 0.15, 0.8, 0.85], "ramp": "claw_tip", "tone": 0.6, "faces": ["front"]}]},
    "conch": {"ramp": "conch", "tone": 4.6, "rim": RIM, "layers": [
        {"id": "bands", "op": "stripes", "axis": [0, 1, -0.5], "period": 1.5, "width": 0.3, "shift": -1.4, "wobble": 0.3},
        {"id": "knobs", "op": "spots", "count": 5, "radius": [0.3, 0.45], "shift": 1.3, "min_gap": 0.8, "faces": ["top", "sides"]}]},
    "conch_lip": {"ramp": "rose", "tone": 4.0, "rim": RIM, "brush": {"off": True},
                  "layers": [{"id": "mouth", "op": "rect", "rect": [0.25, 0.15, 0.75, 0.85], "ramp": "rose", "tone": 1.0, "faces": ["front"]}]},
    "turtle": {"ramp": "turtle", "tone": 4.2, "rim": RIM, "layers": [
        {"id": "scutes", "op": "scales", "shape": "square", "along": "z", "size": [2.5, 2.0], "gap": 0.25, "highlight": 0.8,
         "shadow": -0.8, "jitter": 0.4, "faces": ["top", "sides"]},
        {"id": "streaks", "op": "patches", "scale": 0.9, "threshold": 0.6, "ramp": "seam", "tone": 2.0}]},
    "turtle_rim": {"ramp": "seam", "tone": 2.6, "rim": RIM, "brush": {"off": True}},
}

# ======================================================================= animation
REST = {}
LEG_IDS = [f"leg_{n}{k}" for n in ("l", "r") for k in (0, 1)]
ANIM = {}
L = 2.0
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, lock=False, extra=[
    osc("antenna_l", "x", 8, 2, 0.0), osc("antenna_r", "x", 8, 2, 0.35), osc("antenna_l", "y", 6, 1, 0.2),
    osc("antenna_r", "y", -6, 1, 0.6),
    osc("eye_l", "z", 6, 1, 0.1), osc("eye_r", "z", -6, 1, 0.55),
    osc("pincer_l", "x", -12, 1, 0.3, bias=-6), osc("pincer_r", "x", -14, 2, 0.0, bias=-6),
    osc("body", None, [0, 0.15, 0], 1, 0.0, ch="position"),
    osc("claw_l", "y", 4, 1, 0.5),
])
# walk: a quick sideways scuttle: the legs ripple front to back, each side out of step with the other
L = 0.5
walk = []
for s, n in ((1, "l"), (-1, "r")):
    for k in (0, 1):
        ph = (0.0 if s > 0 else 0.5) + k * 0.25
        walk.append(osc(f"leg_{n}{k}", "y", 22, 1, ph))
        walk.append(osc(f"leg_{n}{k}", "z", s * 12, 1, ph + 0.25, bias=s * 6))
ANIM["walk"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, lock=False, extra=walk + [
    osc("body", None, [0, 0.25, 0], 2, 0.0, ch="position"), osc("body", "z", 3, 1, 0.1),
    osc("shell", "z", 4, 1, 0.3), osc("antenna_l", "x", 10, 2, 0.0), osc("antenna_r", "x", 10, 2, 0.2),
    osc("claw_l", "x", 6, 2, 0.1), osc("claw_r", "x", 6, 2, 0.4),
])
# hide: everything pulled into the shell
IN = add(pos("body", 0, 0.75, -2.5), r("body", -12),
         *[r(lid, 0, 0, (1 if lid[4] == "l" else -1) * -38) for lid in LEG_IDS],
         *[r(f"{lid}_knee", 0, 0, (1 if lid[4] == "l" else -1) * -40) for lid in LEG_IDS],
         r("claw_l", -30, 25, 0), r("claw_r", -30, -25, 0), r("eye_l", 70), r("eye_r", 70),
         r("antenna_l", 60, -20), r("antenna_r", 60, 20), pos("shell", 0, -0.75, 0))
ANIM["hide"] = timeline(0.5, [(0.0, REST, None), (0.15, add(pos("shell", 0, 0.4, 0)), "out"), (0.5, IN, "in")], lock=False)
# swap: out of the old shell, a look round, back in
OUT = add(pos("body", 0, 0.5, 3.0), r("body", 8), r("claw_l", 0, -20, 0), r("claw_r", 0, 20, 0))
ANIM["swap"] = timeline(1.2, [(0.0, REST, None), (0.25, OUT, "out_back"), (0.75, add(OUT, r("eye_l", 0, 0, 20), r("eye_r", 0, 0, 20)), "ease"),
                              (1.2, REST, "ease")], lock=False, extra=[osc("shell", "x", 6, 2, 0.0)])
# pick: the big claw dips and snaps shut
DIP = add(r("claw_l", 35, 0, 0), r("pincer_l", -35), r("body", 6))
ANIM["pick"] = timeline(0.4, [(0.0, REST, None), (0.15, DIP, "out"), (0.25, add(DIP, r("pincer_l", 30)), "in"), (0.4, REST, "ease")],
                        lock=False)
REACH = add(r("claw_l", -15, -10, 0), pos("body", 0, 0.2, 0.6))
ANIM["drop"] = timeline(0.4, [(0.0, REST, None), (0.15, REACH, "out"), (0.25, add(REACH, r("pincer_l", -40)), "out"), (0.4, REST, "ease")],
                        lock=False)
for clip in ANIM.values():
    clip["grounded"] = False

spec = {
    "name": "Hermit Crab",
    "description": "The Winterworks hermit crab: a small coral-orange beach crab with dot eyes on stalks, one big claw, "
                   "banded legs and a borrowed shell (nautilus, conch or a scrap of turtle shell). Minecraft pixel units, "
                   "density 2: exports 1:1 to a vanilla entity model.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "grounded": False,
    "budget": {"tris": 1100, "colors": 72},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.8, "gradient": 0.5, "ao": 0.5, "ao_height": 4.0},
    "brush": {"flow": "vertical", "length": 1.0, "width": 0.5, "rough": 0.45, "overshoot": 0.2},
    "minecraft": {"fps": 20},
    "render": {"background": "#2c5560", "hero": [35, 20], "shadow": 0.4},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "hermit_crab.json")
    rest_on_ground(spec["parts"], DENSITY)
    dump(spec, out)
