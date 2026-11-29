"""Builds examples/fang_dagger.json: the Fang Dagger (Winterworks held weapon, drawn by an item renderer: a 3D model in
the hands, on the ground and in item frames, its 16 x 16 icon in slots; mods/winterworks/docs/ROUND_2.md section 2).

    python examples/src/fang_dagger.py examples/fang_dagger.json

Exported into the mod:

    python -m lowpix mc export examples/fang_dagger.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/fang_dagger

A dagger whose blade is one huge curved Frost Mauler fang: old ivory streaked lengthwise with enamel lines, mottled
and chipped along the spine, and a frost-blue cutting edge along its curved underside, rimed
with frost crystals and a hard glint. A crossguard of jagged ice crystals (clear blue prisms with bright facets and
dark cores) bursts out round the root of the fang. The grip is a core of dark ringed horn wound with three bands of
white polar-bear fur, the locks hanging back toward the pommel with frost-pale tips, tufts sticking out between the
turns; the pommel is a knuckle of bone with a short spur and a tail of fur.

Oriented like the Snowball Launcher (examples/src/snowball_launcher.py), so the same renderer set-up draws it: the
blade points toward +Z (forward, curving up), the hand sits on the grip at the root joint, the lowest point is on y = 0
and it is centred on x = 0. Units are Minecraft pixels, density 4 (four texels per pixel), every box size a multiple of
0.25. The blade is eight tapering segments, each hung from the bottom-front of the one before and bent a little more,
so the cutting edge runs unbroken while the spine curves; the steps between them are a quarter pixel.

Part contract (mods/winterworks/docs/COLD_UPDATE.md section 9; client.dagger.FangDaggerRenderer finds the grip by the
names grip / wrap*, the pommel by pommel*, and lays the blade's curve in the sprite plane): dagger (root). Clip: idle
(static).
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig  # noqa: E402

D = 4
R = Rig(density=D)
part, card = R.part, R.card


def tuft(w, h, seed, up=True):
    """A tuft of white fur, w x h texels: pointed locks of random length standing up from the bottom row (or hanging
    from the top), dark at the root, frost-pale at the tips."""
    rng = random.Random(seed)
    rows = [["."] * w for _ in range(h)]
    x = 0
    while x < w:
        lw = rng.choice((2, 3, 3))
        L = max(2, int(round(h * rng.uniform(0.45, 1.0))))
        for k in range(lw):
            if x + k < w:
                Lk = max(1, L - (1 if k in (0, lw - 1) and lw > 2 else 0))
                for j in range(Lk):
                    ch = "t" if j >= Lk - 1 else ("m" if j >= Lk - 3 else ("d" if j == 0 else "f"))
                    rows[(h - 1 - j) if up else j][x + k] = ch
        x += lw
    return ["".join(r) for r in rows]


# ======================================================================= root: the hand's grip point
part("dagger", None, None, "horn", at=(0, 2, -3.75), shape="bone")
part("grip", "dagger", [1.75, 1.75, 4.5], "horn", centre=(0, 2, -3.75))
# white polar-bear fur wound round the grip in three bands, tufts poking out between the turns
for k, (z, rz) in enumerate(((-5.35, 8), (-4.0, -10), (-2.65, 6))):
    part(f"wrap{k}", "grip", [2.25, 2.25, 1.0], "fur_wrap", centre=(0, 2, z), rot=(4 * (k - 1), 0, rz))
for k, (z, rz, w) in enumerate(((-4.7, 30, 10), (-3.35, -40, 8), (-2.0, 150, 10), (-4.0, 200, 8))):
    card(f"fur_tuft{k}", "grip", tuft(w, 7, 7 + k), "fur_card", at=(0, 2, z), offset=(0, 1.85, 0), plane="xy",
         rot=(0, 0, rz))
card("fur_tail", "grip", tuft(10, 14, 21, up=False), "fur_card", at=(0, 1.2, -6.1), offset=(0, -1.75, 0), plane="yz",
     rot=(35, 0, 180))
# the pommel: a knuckle of bone with a short spur
part("pommel", "grip", [2.5, 2.5, 1.5], "bone", centre=(0, 2, -6.75), rot=(0, 0, 45))
part("pommel_cap", "pommel", [1.75, 1.75, 1.0], "bone_dark", centre=(0, 2, -7.75))
part("pommel_spur", "pommel_cap", [0.75, 0.75, 1.25], "bone", centre=(0, 2, -8.6), rot=(0, 0, 45))

# ======================================================================= the guard: a burst of ice crystals
part("guard", "dagger", [3.5, 2.5, 1.25], "ice_plate", centre=(0, 2, -0.75), rot=(0, 0, 45))
# (joint on the guard, length, thickness, rotation): crystals jutting out and a little forward, the big pair sideways
GUARD = [((1.0, 0.4, 0), 3.25, 1.0, (14, 0, -66)), ((-1.0, 0.3, 0), 2.75, 1.0, (10, 0, 72)),
         ((0.6, 1.0, 0.2), 1.5, 0.75, (20, 10, -18)), ((-0.5, -1.0, 0), 2.0, 0.75, (-165, 0, -24)),
         ((1.0, -0.8, 0.2), 1.25, 0.75, (160, 0, 50)), ((-0.8, 1.0, 0.3), 1.25, 0.5, (24, 0, 34)),
         ((0.2, -1.1, 0.1), 1.0, 0.5, (-175, 0, 18))]
for k, (rel, L, w, rot) in enumerate(GUARD):
    c = part(f"guard_crystal{k}", "guard", [w, L, w], "crystal" if k % 2 == 0 else "crystal_b", rel=rel,
             offset=(0, L / 2, 0), rot=rot)
    tip = max(0.5, w - 0.5)
    part(f"guard_crystal{k}_tip", c["id"], [tip, 0.75, tip], "crystal_tip", rel=(0, L, 0), offset=(0, 0.25, 0),
         rot=(0, 45, 0))

# ======================================================================= the blade: one huge curved fang
# (id, [thick, tall, long], bend): each hangs from the bottom-front of the one before, bent up a little more
# (no two neighbours are equally thick, or their side faces would share a plane where they overlap)
SEGS = [("blade", [2.0, 3.25, 1.75], -2), ("blade1", [1.75, 3.0, 1.75], -5), ("blade2", [1.5, 2.75, 1.75], -6),
        ("blade3", [1.25, 2.5, 1.5], -7), ("blade4", [1.0, 2.0, 1.5], -8), ("blade5", [0.75, 1.75, 1.5], -9),
        ("blade6", [0.5, 1.25, 1.25], -10), ("blade_tip", [0.25, 0.75, 1.25], -12)]
parent, joint = "dagger", (0, 0.25, 0)
for k, (bid, size, rx) in enumerate(SEGS):
    at = None if k else (0, 0.25, -0.25)
    part(bid, parent, size, "fang_tip" if bid == "blade_tip" else "fang", at=at, rel=None if at else joint,
         offset=(0, size[1] / 2, size[2] / 2), rot=(rx, 0, 0))
    parent, joint = bid, (0, 0, size[2] - 0.25)

# ======================================================================= palette and paint
# The same hues as the 16 x 16 icon (examples/src/winterworks_cold_art.py): bone-yellow ivory, cobalt-to-cyan ice,
# cream polar fur, dark horn.
ramps = {
    "bone": ["#2a1a10", "#46301e", "#6a4a2c", "#8e6c40", "#b08c56", "#c9a868", "#dfc488", "#efdcaa", "#fbf0cf",
             "#fffaea"],
    "ice": ["#151446", "#1f2a78", "#2443a3", "#2a66c6", "#3392dc", "#4bbde9", "#8de3f6", "#d0f7fd", "#ffffff"],
    "white": ["#2e2a38", "#4a4452", "#6e6670", "#968c88", "#bdb096", "#d8cbaa", "#ebe0c4", "#f6efdb", "#fffbee"],
    "horn": ["#140d09", "#1d130d", "#2a1c13", "#3a2819", "#4d3622", "#62462d"],
}
OUT = {"outline": "dark"}
FUR = {"id": "strands", "op": "fur", "flow": [0, 0, -1], "flow_cap": [0, -1, 0], "size": [1.0, 1.0], "length": 1.4,
       "length_jitter": 0.2, "curl": 0.25, "gradient": 1.8, "edge": 0.7, "side": 0.4, "strands": 0.2, "jitter": 0.15,
       "under": -1.6, "shadow": -1.0, "tip_from": 0.7, "tip_shift": 1.2}
styles = {
    # old ivory: a lit spine, lengthwise enamel lines, mottled, chips on the spine, a frost-blue cutting
    # edge along the underside rimed with frost flecks and a hard glint
    "fang": {"ramp": "bone", "tone": 5.0, "brush": {"off": True}, "dither": 0.0,
             "rim": {"light": 0, "dark": 1, "light_shift": 0.0, "dark_shift": -1.2, **OUT},
             "layers": [{"id": "spine", "op": "band", "axis": "y", "from": 0.5, "to": 1.01, "shift": 1.2,
                         "faces": ["left", "right"]},
                        {"id": "enamel", "op": "stripes", "axis": "y", "period": 0.75, "width": 0.2, "shift": -1.3,
                         "wobble": 0.15, "faces": ["left", "right"]},
                        {"id": "mottle", "op": "noise", "scale": 1.2, "amount": 0.6},
                        {"id": "enamel_hi", "op": "stripes", "axis": "y", "period": 0.75, "width": 0.12, "phase": 0.4,
                         "shift": 0.6, "faces": ["left", "right"]},
                        {"id": "chips", "op": "spots", "count": 2, "radius": [0.15, 0.3], "shift": -2.2,
                         "where": {"y": [0.6, 1.0]}},
                        {"id": "edge", "op": "band", "axis": "y", "from": -1.01, "to": -0.45, "ramp": "ice", "tone": 5.2,
                         "faces": ["left", "right", "bottom", "front"]},
                        {"id": "edge_dark", "op": "band", "axis": "y", "from": -0.52, "to": -0.42, "ramp": "ice",
                         "tone": 2.6, "faces": ["left", "right"]},
                        {"id": "rime", "op": "spots", "count": 3, "radius": [0.12, 0.25], "ramp": "ice", "tone": 7.0,
                         "where": {"y": [-0.45, -0.1]}, "faces": ["left", "right"]},
                        {"id": "edge_glint", "op": "band", "axis": "y", "from": -0.8, "to": -0.66, "ramp": "ice",
                         "tone": 8, "faces": ["left", "right"], "post": True}]},
    "fang_tip": {"ramp": "ice", "tone": 6.6, "brush": {"off": True}, "dither": 0.0,
                 "rim": {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.2, **OUT}},
    "bone": {"ramp": "bone", "tone": 5.4, "brush": {"off": True}, "dither": 0.0,
             "rim": {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.6, **OUT},
             "layers": [{"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.7},
                        {"id": "cracks", "op": "cracks", "scale": 0.7, "width": 0.05, "threshold": 0.6, "shift": -1.6}]},
    "bone_dark": {"ramp": "bone", "tone": 4.2, "brush": {"off": True}, "dither": 0.0,
                  "rim": {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.4, **OUT},
                  "layers": [{"id": "grain", "op": "noise", "scale": 0.6, "amount": 0.6}]},
    "horn": {"ramp": "horn", "tone": 3.0, "brush": {"off": True}, "dither": 0.0,
             "rim": {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -1.0},
             "layers": [{"id": "rings", "op": "stripes", "axis": "z", "period": 0.5, "width": 0.35, "shift": -1.0}]},
    "fur_wrap": {"ramp": "white", "tone": 6.4, "brush": {"off": True}, "dither": 0.0,
                 "rim": {"light": 1, "dark": 1, "light_shift": 1.0, "dark_shift": -1.4, **OUT},
                 "layers": [FUR, {"id": "under", "op": "gradient", "axis": "y", "amount": 1.0}]},
    "fur_card": {"ramp": "white", "tone": 6.0, "brush": {"off": True},
                 "art_key": {"t": "white:8", "m": "white:6", "f": "white:5", "d": "white:3"}},
    "ice_plate": {"ramp": "ice", "tone": 4.4, "light": 0.8, "brush": {"off": True}, "dither": 0.0,
                  "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.0, **OUT},
                  "layers": [{"id": "cracks", "op": "cracks", "scale": 0.9, "width": 0.06, "shift": 1.8}]},
    # clear ice prisms: bright facet edges, a dark core down the middle, paler toward the tip
    "crystal": {"ramp": "ice", "tone": 5.4, "light": 0.6, "brush": {"off": True}, "dither": 0.0,
                "rim": {"light": 1, "dark": 1, "light_shift": 2.4, "dark_shift": 0.6},
                "layers": [{"id": "core", "op": "band", "axis": "x", "from": -0.3, "to": 0.3, "shift": -2.2,
                            "faces": ["front", "back"]},
                           {"id": "core_s", "op": "band", "axis": "z", "from": -0.3, "to": 0.3, "shift": -2.2,
                            "faces": ["left", "right"]},
                           {"id": "base", "op": "gradient", "axis": "y", "amount": 1.4},
                           {"id": "facet", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 1,
                            "density": 0.5, "shift": 2.0}]},
    "crystal_b": {"ramp": "ice", "tone": 6.2, "light": 0.6, "brush": {"off": True}, "dither": 0.0,
                  "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": 0.6},
                  "layers": [{"id": "core", "op": "band", "axis": "x", "from": -0.3, "to": 0.3, "shift": -1.8,
                              "faces": ["front", "back"]},
                             {"id": "base", "op": "gradient", "axis": "y", "amount": 1.2}]},
    "crystal_tip": {"ramp": "ice", "tone": 7.2, "light": 0.4, "brush": {"off": True}, "dither": 0.0,
                    "rim": {"light": 1, "dark": 1, "light_shift": 1.0, "dark_shift": -1.2}},
}

spec = {
    "name": "Fang Dagger",
    "description": "A Winterworks dagger whose blade is one huge curved Frost Mauler fang: old ivory with enamel "
                   "lines and a frost-blue rimed cutting edge, a crossguard of jagged ice crystals, a horn grip wound "
                   "in white polar-bear fur, a bone knuckle pommel. Minecraft pixel units, density 4; oriented like "
                   "the Snowball Launcher (blade toward +Z).",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 700, "colors": 64},
    "light": {"dir": [0.35, 1.0, 0.45], "strength": 0.7, "gradient": 0.3, "ao": 0.0},
    "minecraft": {"fps": 20},
    "render": {"background": "#1b1d22", "hero": [62, 20], "shadow": 0.4},
    "palette": {"ramps": ramps},
    "styles": styles,
    "parts": R.P,
    "animations": {"idle": {"length": 1.0, "loop": True, "tracks": []}},
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "fang_dagger.json")
    # put the lowest point on y = 0 (like the launcher's grip)
    sys.path.insert(0, ROOT)
    from lowpix.geometry import expand_instances
    from lowpix.mathutil import transform_points
    lo = min(float(transform_points(i.world, f.pts)[:, 1].min()) for i in expand_instances(R.P, float(D)) for f in i.faces)
    R.P[0]["pivot"][1] = round(R.P[0]["pivot"][1] - lo, 4)
    with open(out, "w") as fh:
        json.dump(spec, fh, indent=1)
    print(out, len(R.P), "parts", f"(lifted {-lo:+.3f})")
