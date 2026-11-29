"""Builds examples/obolisk.json: the Obolisk (Winterworks, The Living End).

    python examples/src/obolisk.py examples/obolisk.json

A giant one-eyed obsidian monolith on four stubby legs, the guardian of the Living End's ruins. The body is a tall
slab of glassy, faceted obsidian built up from leaning plates: a front plate framing the eye socket, side plates, a
back plate with a ridge of crystal spines, a jagged crown of tilted blocks with two crystal spires rising out of it
like horns, and two massive shoulder slabs sloping out from its upper flanks, each bristling with crystal shards, so
it is broad and top-heavy, a mountain leaning over you. It stands on a broad plinth over four thick legs splayed wide,
each foot a slab with three obsidian claws. Crying-obsidian veins glow violet through every face, crying obsidian
weeps in glowing specks and pools, the crystals burn violet at their cores, and tears of it run down from the eye.

The single eye is round and glows, a stylised gem rather than flesh: a deep violet crystal orb lit from within, set in
a socket whose rim bleeds violet light and framed by obsidian lids with a round opening, with a big round blazing
violet core (a round dark heart, a bright catch-light) that roves about; the heavy obsidian hood of the upper lid hangs low over it (and slides down to shut it), and over that two
slabs of brow meet in a frown. In the `disguised` clip the legs fold out flat like boulders round the base, the body
sinks and leans, the shoulders slump, the shards splay and the eye shuts: an obsidian rock formation.

The clips move like a boss: it breathes (the whole mass swells and settles), its shoulders heave, it glares; it
walks with a heavy, ground-shaking tread; it rises with a rumble, unfolding and heaving itself up before the lid
grinds open on a blazing stare; it slams by rearing high on its hind legs, swelling, and crashing its whole front
down (the impact at 0.68 s, as endmob/Obolisk's SLAM_IMPACT).

Units are Minecraft pixels (16 per block), density 2: every box is a whole number of texels, so the model exports 1:1
to a vanilla entity model (python -m lowpix mc export). About 38 x 63 x 28 px (with its crystals; the main mass about
28 x 58 x 22); faces +Z, ground at y = 0, "left" is +X; the root (body) pivots between the four hips. The eye's centre
is 36 px up (eye height 2.25 blocks).

Contract (mods/winterworks/docs/END_UPDATE.md section 9): bones body, eye (the eyeball), eyelid, leg_fl, leg_fr,
leg_bl, leg_br. Extra joints: core (the slab: it breathes), pupil (a card with the round iris, pupil and catch-light;
it roves over the eyeball and the lids clip it), lids (the card with the round opening), brow_l/r, shoulder_l/r,
foot_* (feet), shard_* (the splaying crystal shards), spine_* (the back's crystal spines), crown (its spires
crown_4 and crown_5). Clips: disguised (loop), rise (2.0 s), idle, walk, slam (1.2 s), settle (1.5 s). Glow: the iris
and every crying-obsidian texel (ramps eyeglow and crying: the veins, specks and pools, the crystal cores, the
socket's rim, the tears).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_kit import (DENSITY, LR, M, ROOT, Rig, add, eyeball, finish, iris_card, keys, lid_frame, osc, pos,  # noqa: E402
                     r, ramps, ring, sc, shake, timeline)

R = Rig(density=DENSITY, bone_style="obsidian")
part, bone, card = R.part, R.bone, R.card

HIP = 11.0
# ======================================================================= body: a tall faceted slab on a broad plinth
part("body", None, [26, 5, 20], "plinth", at=(0, HIP, 0), centre=(0, HIP + 2.5, 0))
# heavy haunches of fallen plate over the hips, so the base is as massive as the top
for s in (1, -1):
    part(f"haunch_{LR(s)}", "body", [5, 8, 17], "obsidian_b", centre=M((12.5, HIP + 3.5, -0.5), s), rot=(0, 0, s * 9))
part("core", "body", [22, 32, 16], "obsidian", centre=(0, HIP + 21.0, 0))
part("cap", "core", [19, 4, 14], "obsidian_b", centre=(0, HIP + 38.5, -0.5), rot=(2, 6, -3))
# the front plate is built round the eye socket, so the eye sits in a real recess
EY = HIP + 25.0              # eye centre height
part("face_low", "core", [18, 14, 2], "face", centre=(0, EY - 13.0, 8.9), rot=(-2, 0, 0))
part("face_l", "core", [2, 12, 2], "face", centre=(8.0, EY, 8.9))
part("face_r", "core", [2, 12, 2], "face", centre=(-8.0, EY, 8.9))
part("face_top", "core", [18, 6, 2], "face", centre=(0, EY + 9.0, 8.9), rot=(3, 0, 0))
part("socket", "core", [14, 12, 1], "socket", centre=(0, EY, 8.4))
part("eye", "core", [12, 10, 2], "eye", at=(0, EY, 7.5), centre=(0, EY, 8.6))             # front at z 9.6
# the iris card roves over the eyeball; the lids card in front of it rounds the opening and clips it
card("pupil", "eye", iris_card(14, 6), "iris", at=(0, EY - 0.5, 9.7))
card("lids", "core", lid_frame(28, 24, 22, 18, dy=1), "lids", at=(0, EY, 9.85))
# the eyelid: a heavy obsidian hood hanging low over the eye, rising into the crown; it slides down 10 px to shut
part("eyelid", "core", [15, 10, 1.5], "lid", at=(0, EY + 3.0, 10.2), centre=(0, EY + 7.5, 10.4), rot=(-4, 0, 0))
# the brow: two heavy slabs jutting over the hood, meeting low in the middle in a frown
for s in (1, -1):
    part(f"brow_{LR(s)}", "core", [10, 3, 4], "brow", at=M((0.5, EY + 6.5, 10.5), s), centre=M((5.2, EY + 7.6, 11.2), s),
         rot=(16, 0, s * 13))
for s in (1, -1):
    n = LR(s)
    part(f"side_{n}", "core", [3, 30, 13], "obsidian", centre=M((11.3, HIP + 19.0, -0.5), s), rot=(0, 0, s * 3))
    part(f"cheek_{n}", "core", [4, 12, 6], "obsidian_b", centre=M((10.0, HIP + 11.0, 6.0), s), rot=(0, s * -14, s * 5))
part("back_plate", "core", [16, 28, 2], "obsidian_b", centre=(0, HIP + 20.0, -8.6), rot=(3, 0, 0))

# the shoulders: two massive slabs sloping out and down from the upper flanks, so it is broad and top-heavy
# (a top slab, and under it a broken plate wedged into the flank, so each reads as a rock mass, not a box)
for s in (1, -1):
    n = LR(s)
    part(f"shoulder_{n}", "core", [9, 12, 15], "shoulder", at=M((10.5, HIP + 36.0, 0.5), s),
         centre=M((14.5, HIP + 33.0, 0.5), s), rot=(4, 0, -s * 15))
    part(f"shoulder_{n}_low", f"shoulder_{n}", [6, 9, 12], "obsidian_b", centre=M((13.6, HIP + 25.5, 1.0), s),
         rot=(-6, s * 8, -s * 24))

# the crown: a jagged top of tilted blocks and two crystal spires rising from it like horns
bone("crown", "core", at=(0, HIP + 40.0, 0))
part("crown_0", "crown", [15, 6, 12], "obsidian", rel=(-0.5, 1.5, -0.5), rot=(5, 12, 6))
part("crown_1", "crown", [9, 6, 8], "obsidian_b", rel=(2.0, 4.5, -1.5), rot=(-9, 34, -10))
part("crown_2", "crown", [4, 7, 4], "shard", rel=(0.5, 8.0, -1.0), rot=(12, 20, 16))
part("crown_3", "crown", [6, 4, 6], "obsidian", rel=(-5.5, 3.5, 0.5), rot=(-6, -22, 22))
part("crown_4", "crown", [3.5, 13, 3.5], "shard", rel=(5.0, 3.0, -2.0), offset=(0, 5.5, 0), rot=(-14, 10, -24))
part("crown_5", "crown", [3, 10, 3], "shard", rel=(-5.5, 4.0, -1.5), offset=(0, 4.0, 0), rot=(-18, -12, 28))

# crystal shards jutting from the shoulders, the flanks and the back: in disguise they splay out like an outcrop
SHARDS = {  # name: (parent, root (world), size, rotation)
    "shard_l": ("shoulder_l", (14.0, HIP + 37.0, -1.0), [4, 14, 4], (10, 20, -22)),
    "shard_l2": ("shoulder_l", (17.5, HIP + 34.5, 3.5), [3, 8, 3], (18, 30, -50)),
    "shard_r": ("shoulder_r", (-14.0, HIP + 37.0, 0.0), [4.5, 12, 4.5], (-8, -18, 24)),
    "shard_r2": ("shoulder_r", (-17.5, HIP + 34.0, -3.0), [3, 7, 3], (-12, -24, 46)),
    "shard_b0": ("core", (3.0, HIP + 33.0, -7.5), [4, 11, 4], (-36, 10, -10)),
    "shard_b1": ("core", (-4.0, HIP + 26.0, -8.0), [3, 9, 3], (-48, -12, 12)),
    "spine_0": ("core", (0.5, HIP + 39.0, -6.5), [3.5, 12, 3.5], (-30, -6, 4)),
    "spine_1": ("core", (-0.5, HIP + 18.0, -9.0), [3, 7, 3], (-58, 6, -4)),
    "spine_2": ("body", (1.0, HIP + 5.0, -10.0), [3, 6, 3], (-64, 0, 6)),
}
for nm, (par, root, size, rot) in SHARDS.items():
    part(nm, par, size, "shard", at=root, offset=(0, size[1] / 2 - 1.0, 0), rot=rot)

# ======================================================================= legs: four thick columns splayed wide, clawed feet
for k, z in (("f", 5.5), ("b", -5.5)):
    for s in (1, -1):
        n = LR(s)
        lid = f"leg_{k}{n}"
        part(lid, "body", [9, 10, 9], "leg", at=M((8.5, HIP + 0.5, z), s), offset=(0, -5.0, 0), rot=(0, 0, s * 5))
        foot = f"foot_{k}{n}"
        part(foot, lid, [10, 2.5, 11], "foot", at=M((9.3, 2.5, z), s), centre=M((9.4, 1.25, z + 0.5), s),
             wrot=(0, 0, 0))
        # three obsidian claws: forward on the front feet, back on the hind feet
        f = 1 if k == "f" else -1
        for j, dx in enumerate((-3.0, 0.0, 3.0)):
            part(f"claw_{k}{n}_{j}", foot, [2, 1.5, 3], "claw", centre=M((9.4 + dx, 0.75, z + f * 6.8), s),
                 wrot=(-8 * f, s * f * dx * 5, 0))

# ======================================================================= palette and paint
RAMPS = ramps(
    "eyeglow", "crying",
    # glassy obsidian: blue-black body, violet facets, cold lavender glints
    obsidian=["#04030a", "#090614", "#0f0b1e", "#161029", "#1e1635", "#271d43", "#312552", "#3d2f63", "#4b3a76",
              "#5e4c8c", "#7b6aa8", "#a497c9"],
)
light = {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.6, "ao_height": 10.0}
brush = {"flow": "long", "length": 3.0, "width": 1.0, "rough": 0.5, "overshoot": 0.3,
         "textures": {"obsidian": "crystal"}}

RIM = {"light": 1, "dark": 1, "light_shift": 2.6, "dark_shift": -1.4}
GLASS = {"id": "glass", "op": "gloss", "post": True, "dash": True, "length": 3, "inset": 1, "density": 0.5,
         "shift": 3.0}
FACETS = {"id": "facets", "op": "patches", "scale": 3.0, "threshold": 0.58, "shift": 1.4,
          "bevel": {"shadow": 1, "highlight": 1, "shadow_shift": -1.0, "highlight_shift": 1.6}}
CONCH = {"id": "conch", "op": "noise", "scale": 1.6, "amount": 0.7}
# conchoidal fracture ridges: fine curved lit lines in the glass
RIDGES = {"id": "ridges", "op": "cracks", "scale": 5.0, "width": 0.02, "threshold": 0.45, "shift": 1.6, "seed": 17}
VEINS = {"id": "veins", "op": "cracks", "scale": 9.0, "width": 0.03, "threshold": 0.48, "ramp": "crying", "tone": 3.0,
         "bevel": {"shadow": 1, "highlight": 0, "shadow_ramp": "obsidian", "shadow_shift": -2.0}}
VEINS_FINE = {"id": "veins_fine", "op": "cracks", "scale": 4.0, "width": 0.02, "threshold": 0.6, "ramp": "crying",
              "tone": 1.6, "seed": 5}
POOLS = {"id": "pools", "op": "spots", "count": 1, "radius": [0.4, 0.7], "ramp": "crying", "tone": 3.4,
         "roughness": 0.6, "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.2}}
# crying obsidian's own glowing specks
SPECKS = {"id": "specks", "op": "speckle", "density": 0.018, "ramp": "crying", "tone": 4.2, "seed": 23}

styles = {
    "obsidian": {"ramp": "obsidian", "tone": 4.0, "rim": RIM,
                 "layers": [CONCH, FACETS, RIDGES, {"id": "dark_low", "op": "gradient", "axis": "y", "amount": 0.6},
                            VEINS, VEINS_FINE, POOLS, SPECKS, GLASS]},
    "obsidian_b": {"ramp": "obsidian", "tone": 3.4, "rim": RIM,
                   "layers": [CONCH, dict(FACETS, seed=3), dict(RIDGES, seed=18), dict(VEINS, seed=7),
                              dict(POOLS, count=2, seed=4), dict(SPECKS, seed=24), GLASS]},
    "plinth": {"ramp": "obsidian", "tone": 3.2, "rim": RIM,
               "layers": [CONCH, dict(FACETS, seed=8), dict(VEINS, seed=9), dict(SPECKS, seed=25),
                          {"id": "chips", "op": "wear", "width": 1, "density": 0.25, "shift": 2.0}, GLASS]},
    # the shoulders: the biggest, glassiest slabs, lit along their upper edges, veined and weeping
    "shoulder": {"ramp": "obsidian", "tone": 4.2, "rim": dict(RIM, light_shift=3.0),
                 "layers": [CONCH, dict(FACETS, seed=51, scale=2.4), dict(RIDGES, seed=52),
                            {"id": "crest", "op": "gradient", "axis": "y", "amount": 1.0},
                            dict(VEINS, seed=53, scale=7.0), dict(VEINS_FINE, seed=54), dict(POOLS, count=2, seed=55),
                            dict(SPECKS, seed=56), GLASS]},
    # the face plates: tears of crying obsidian running down from the eye
    "face": {"ramp": "obsidian", "tone": 4.4, "rim": RIM,
             "layers": [CONCH, dict(FACETS, seed=11), dict(VEINS, seed=12, scale=7.0), VEINS_FINE,
                        {"id": "tears", "op": "stripes", "axis": "x", "period": 4.5, "width": 0.12, "ramp": "crying",
                         "tone": 2.8, "wobble": 0.6, "faces": ["front"], "range": [-0.2, 1.0]},
                        dict(SPECKS, seed=26), GLASS]},
    # the brow: dark, heavy and jagged, its lit ridge catching the light, its underside in deep shadow
    "brow": {"ramp": "obsidian", "tone": 3.6, "rim": {"light": 1, "dark": 1, "light_shift": 3.2, "dark_shift": -1.8},
             "layers": [CONCH, dict(FACETS, seed=61, scale=1.6), {"id": "under", "op": "gradient", "axis": "y",
                                                                  "amount": 1.4}, GLASS]},
    # the socket: deep, its rim bleeding violet light round the eye
    "socket": {"ramp": "obsidian", "tone": 0.6, "light": 0.3, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
               "layers": [{"id": "rim_glow", "op": "band", "axis": "y", "from": -1.01, "to": -0.7, "ramp": "crying",
                           "tone": 2.0, "faces": ["front"]},
                          {"id": "rim_glow_x", "op": "band", "axis": "x", "from": 0.82, "to": 1.01, "ramp": "crying",
                           "tone": 1.4, "faces": ["front"]},
                          {"id": "rim_glow_x2", "op": "band", "axis": "x", "from": -1.01, "to": -0.82,
                           "ramp": "crying", "tone": 1.4, "faces": ["front"]}]},
    # the eye is a gem, not flesh: a deep violet crystal orb glowing from within, darker at its rim and under the hood
    "eye": {"ramp": "crying", "tone": 1.0, "light": 0.2, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
            "stamps": [{"face": "front", "at": "top-left", "art": eyeball(24, 20, 22, 18, lid_shade=7),
                        "key": {"L": "obsidian:1", "k": "obsidian:0", "l": "obsidian:1", "u": "obsidian:1",
                                "d": "crying:0", "s": "crying:1", "S": "crying:2"}}]},
    # the iris card: a big round blazing violet core in the gem, a round dark heart, a bright catch-light
    "iris": {"ramp": "eyeglow", "tone": 3.0, "light": 0, "brush": {"off": True},
             "art_key": {"o": "eyeglow:1", "i": "eyeglow:2", "I": "eyeglow:3", "J": "eyeglow:4", "c": "eyeglow:5",
                         "p": "obsidian:0", "W": "eyeglow:6", "w": "eyeglow:5"}},
    # the lids round the opening: a glowing crease, the lower lid's lit margin, the upper lid's fold and lit ridge
    "lids": {"ramp": "obsidian", "tone": 4.6, "light": 0.3, "brush": {"off": True},
             "layers": [CONCH, dict(FACETS, seed=41)],
             "art_key": {"k": "crying:1", "l": "obsidian:8", "F": "obsidian:2", "M": "obsidian:7"}},
    "lid": {"ramp": "obsidian", "tone": 4.6, "rim": {"light": 1, "dark": 1, "light_shift": 2.8, "dark_shift": -1.8},
            "layers": [CONCH, dict(FACETS, seed=21), dict(VEINS, seed=22, scale=5.0),
                       {"id": "lash", "op": "band", "axis": "y", "from": -1.01, "to": -0.7, "ramp": "obsidian",
                        "tone": 1.4, "faces": ["front", "sides"]}, GLASS]},
    # the crystals: violet glass burning at the core, bright at the tip
    "shard": {"ramp": "obsidian", "tone": 5.0, "rim": {"light": 1, "dark": 1, "light_shift": 3.0, "dark_shift": -1.6},
              "brush": {"flow": "y"},
              "layers": [{"id": "core", "op": "band", "axis": "x", "from": -0.3, "to": 0.3, "ramp": "crying",
                          "tone": 3.0, "faces": ["sides"], "wobble": 0.2},
                         {"id": "core_hot", "op": "band", "axis": "x", "from": -0.1, "to": 0.1, "ramp": "crying",
                          "tone": 4.6, "faces": ["sides"], "range": [0.0, 1.0]},
                         {"id": "tip", "op": "band", "axis": "y", "from": 0.6, "to": 1.01, "shift": 2.0},
                         dict(GLASS, density=0.8)]},
    "leg": {"ramp": "obsidian", "tone": 3.6, "rim": RIM, "brush": {"flow": "y"},
            "layers": [CONCH, dict(FACETS, seed=31), dict(RIDGES, seed=34), dict(VEINS, seed=32),
                       dict(SPECKS, seed=33), GLASS, {"id": "dark_low", "op": "gradient", "axis": "y", "amount": 0.8}]},
    "foot": {"ramp": "obsidian", "tone": 3.0, "rim": RIM,
             "layers": [CONCH, {"id": "chips", "op": "wear", "width": 1, "density": 0.3, "shift": 2.0}]},
    # the claws: dark, worn bright at their points
    "claw": {"ramp": "obsidian", "tone": 3.2, "rim": dict(RIM, light_shift=3.0), "brush": {"off": True},
             "layers": [{"id": "point", "op": "band", "axis": "z", "from": 0.4, "to": 1.01, "shift": 2.2},
                        dict(GLASS, density=0.7)]},
}

# ======================================================================= animation
REST = {}
SHUT_DY = -8.0              # the hood slides this far down to cover the opening
SHUT = pos("eyelid", 0, SHUT_DY, 0.3)
SHARD_PARTS = list(SHARDS)


def legs(fl=(0, 0, 0), fr=(0, 0, 0), bl=(0, 0, 0), br=(0, 0, 0)):
    return add(r("leg_fl", *fl), r("leg_fr", *fr), r("leg_bl", *bl), r("leg_br", *br))


def shoulders(z=0, x=0):
    """Both shoulders: + lifts their outer ends (heave, flare), - slumps them."""
    return add(r("shoulder_l", x, 0, z), r("shoulder_r", x, 0, -z))


# disguised: legs folded out flat like boulders round the base, the body sunk and leaning, the shoulders slumped, the
# eye shut, the shards and spires splayed out: an obsidian outcrop
DISG = add(legs((-14, 20, -88), (-14, -20, 88), (14, -20, -88), (14, 20, 88)),
           r("body", 3, 10, -8), SHUT, sc("pupil", -0.3, -0.3, 0), shoulders(-16, 6),
           r("shard_l", 0, 0, -36), r("shard_r", 0, 0, 30), r("shard_b0", -26, 0, 0), r("shard_b1", -22, 0, 0),
           r("shard_l2", 0, 0, -28), r("shard_r2", 0, 0, 24), r("spine_0", -20, 0, 0),
           r("crown", 6, 0, -10), r("crown_1", 0, 0, 14), r("crown_4", 0, 0, -26), r("crown_5", 0, 0, 22))


def blink(t, dur=0.3):
    return keys("eyelid", None, [[0, [0, 0, 0]], [t, [0, 0, 0]], [t + dur * 0.4, [0, SHUT_DY, 0.3]],
                                 [t + dur * 0.55, [0, SHUT_DY, 0.3]], [t + dur, [0, 0, 0]]], ch="position")


ANIM = {}
L = 4.0
# disguised: motionless rock; only the crying veins breathe (texture) and a shard creaks once
ANIM["disguised"] = timeline(L, [(0.0, DISG, None), (L, DISG, None)], loop=True, extra=[
    keys("shard_l", "z", [[0, 0], [2.6, 0], [2.7, -1.5, "out"], [3.0, 0], [4.0, 0]]),
])

# rise: a deep rumble, the shards draw in, the legs unfold and heave it up, it rears to full height, the shoulders
# lift and flare, and the lid grinds open on a blazing stare
CROUCH = add(legs((-8, 8, -44), (-8, -8, 44), (8, -8, -44), (8, 8, 44)), r("body", -3, 4, -3), SHUT, shoulders(-6))
TALL = add(REST, SHUT, r("body", -7), shoulders(9, -4), r("crown", -4), sc("core", 0.03, 0.05, 0.03))
GLARE = add(REST, sc("eye", 0.22, 0.22, 0), sc("pupil", -0.25, -0.25, 0), pos("eyelid", 0, 1.5, 0), shoulders(5))
ANIM["rise"] = timeline(2.0, [(0.0, DISG, None), (0.45, add(DISG, r("body", 0, 0, 3)), "ease"),
                              (1.0, CROUCH, "ease"), (1.35, TALL, "out"),
                              (1.5, add(REST, SHUT, shoulders(4)), "ease"), (1.68, GLARE, "out"),
                              (2.0, REST, "ease")],
                        extra=[shake("body", 0.05, 0.95, 1.8, freq=11, axis=2),
                               shake("crown", 0.1, 0.95, 2.4, freq=9, axis=0),
                               ring("shard_l", 1.0, -8, freq=5, decay=5, axis=2, end=2.0),
                               ring("shard_r", 1.05, 8, freq=5, decay=5, axis=2, end=2.0),
                               ring("crown_4", 1.35, -6, freq=6, decay=5, axis=2, end=2.0),
                               ring("crown_5", 1.38, 6, freq=6, decay=5, axis=2, end=2.0),
                               shake("eye", 1.68, 1.95, [0, 0, 0], freq=14)])

# idle: it breathes, a slow swell of the whole mass, the shoulders heaving with it; it sways; the eye roves, then
# fixes you in a hard stare, swelling; it blinks once; the crystals hum
L = 4.0
ANIM["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=[
    osc("core", None, [0.015, 0.03, 0.015], 1, 0.0, ch="scale"),
    osc("shoulder_l", "z", 2.5, 1, 0.05), osc("shoulder_r", "z", -2.5, 1, 0.05),
    osc("body", "z", 1.2, 1, 0.0), osc("body", "x", -1.0, 1, 0.25),
    keys("pupil", None, [[0, [0, 0, 0]], [0.5, [0, 0, 0]], [0.75, [2.5, 0.5, 0]], [1.3, [2.5, 0.5, 0]],
                         [1.55, [-2.5, -0.5, 0]], [2.1, [-2.5, -0.5, 0]], [2.3, [0, 0, 0]], [L, [0, 0, 0]]],
         ch="position"),
    keys("eye", "y", [[0, 0], [0.5, 0], [0.75, 6], [1.3, 6], [1.55, -6], [2.1, -6], [2.3, 0], [L, 0]]),
    # the stare: the eye swells and the pupil narrows, then relaxes
    keys("eye", None, [[0, [0, 0, 0]], [2.3, [0, 0, 0]], [2.6, [0.12, 0.12, 0]], [3.2, [0.12, 0.12, 0]],
                       [3.5, [0, 0, 0]], [L, [0, 0, 0]]], ch="scale"),
    keys("pupil", None, [[0, [0, 0, 0]], [2.3, [0, 0, 0]], [2.6, [-0.18, -0.18, 0]], [3.2, [-0.18, -0.18, 0]],
                         [3.5, [0, 0, 0]], [L, [0, 0, 0]]], ch="scale"),
    blink(3.6),
    osc("shard_l", "z", 1.5, 2, 0.1), osc("shard_r", "z", -1.5, 2, 0.4), osc("crown", "z", 1, 1, 0.2),
    osc("crown_4", "z", -1.5, 2, 0.3), osc("crown_5", "z", 1.5, 2, 0.6), osc("spine_0", "x", 2, 2, 0.15),
])

# walk: a lumbering, ground-shaking tread, diagonal legs together; it rolls and bobs, the shoulders rolling against
# the body, and at each footfall the whole mass drops and everything on it shudders
L = 2.0
FALLS = (0.0, 1.0)
ANIM["walk"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=[
    osc("leg_fl", "x", 24, 1, 0.0), osc("leg_br", "x", 24, 1, 0.0),
    osc("leg_fr", "x", 24, 1, 0.5), osc("leg_bl", "x", 24, 1, 0.5),
    osc("leg_fl", "z", -6, 1, 0.25, bias=-3), osc("leg_br", "z", 6, 1, 0.25, bias=3),
    osc("leg_fr", "z", 6, 1, 0.75, bias=3), osc("leg_bl", "z", -6, 1, 0.75, bias=-3),
    osc("body", "z", 4.5, 1, 0.0), osc("body", "y", 4, 1, 0.25), osc("body", "x", 2, 2, 0.1),
    osc("shoulder_l", "z", -4, 1, 0.05), osc("shoulder_r", "z", -4, 1, 0.05),
    osc("core", None, [0.0, -0.025, 0.0], 2, 0.0, ch="scale"),
    osc("crown", "z", -2, 1, 0.15), osc("shard_l", "z", 3, 2, 0.2), osc("shard_r", "z", -3, 2, 0.3),
    osc("crown_4", "z", -3, 2, 0.25), osc("crown_5", "z", 3, 2, 0.35), osc("spine_0", "x", 3, 2, 0.1),
    osc("pupil", None, [0.8, 0, 0], 1, 0.3, ch="position"),
], lift=[[0, 0], [0.25, 1.1], [0.5, 0], [0.75, 1.1], [1.0, 0], [1.25, 1.1], [1.5, 0], [1.75, 1.1], [2.0, 0]])

# slam: it crouches, then rears high on its hind legs, swelling, shoulders flared, the eye blazing wide; it hangs
# there, then topples forward and crashes its whole front down (0.68 s); the ground shudders through it, and it
# heaves itself upright again
REAR = add(r("body", -24), legs((-56, 0, -8), (-56, 0, 8), (18, 0, 0), (18, 0, 0)), sc("eye", 0.2, 0.25, 0),
           sc("pupil", -0.25, -0.25, 0), pos("eyelid", 0, 1.5, 0), r("crown", -8), shoulders(12, -6),
           r("shard_l", 0, 0, 12), r("shard_r", 0, 0, -12), r("crown_4", 0, 0, -8), r("crown_5", 0, 0, 8),
           sc("core", 0.04, 0.05, 0.04))
SLAM = add(r("body", 34), pos("body", 0, 0, 7.0), legs((-34, 0, -10), (-34, 0, 10), (-26, 0, 0), (-26, 0, 0)),
           sc("eye", -0.05, -0.3, 0), r("crown", 10), shoulders(-10, 8), r("shard_l", 0, 0, -12),
           r("shard_r", 0, 0, 12), sc("core", 0.02, -0.04, 0.02))
ANIM["slam"] = timeline(1.2, [(0.0, REST, None), (0.18, add(REST, r("body", 5), shoulders(-4)), "ease"),
                              (0.46, REAR, "out"), (0.56, add(REAR, r("body", -2)), "ease"), (0.68, SLAM, "in"),
                              (0.86, add(SLAM, r("body", -4)), "ease"), (1.2, REST, "ease")],
                        extra=[shake("body", 0.68, 0.92, 2.6, freq=14, axis=2),
                               shake("core", 0.68, 0.9, [1.2, 0, 1.2], freq=16),
                               ring("crown", 0.68, 8, freq=7, decay=6, axis=0, end=1.2),
                               ring("crown_4", 0.68, 10, freq=7, decay=5, axis=0, end=1.2),
                               ring("crown_5", 0.7, 10, freq=7, decay=5, axis=0, end=1.2),
                               ring("shard_b0", 0.68, 10, freq=6, decay=5, axis=0, end=1.2),
                               ring("shard_b1", 0.7, 10, freq=6, decay=5, axis=0, end=1.2),
                               ring("spine_0", 0.7, 12, freq=6, decay=5, axis=0, end=1.2)])

# settle: the lid slides shut, the shoulders slump, the legs fold out, it sinks and leans, the shards splay: rock again
ANIM["settle"] = timeline(1.5, [(0.0, REST, None), (0.3, add(REST, SHUT), "ease"),
                                (0.9, add(CROUCH, r("body", 2)), "ease"),
                                (1.3, add(DISG, r("body", 0, 0, -1.5)), "out"), (1.5, DISG, "ease")],
                          extra=[shake("body", 0.95, 1.3, 1.2, freq=10, axis=2)])

spec = {
    "name": "Obolisk",
    "description": "The Winterworks Obolisk: a giant one-eyed obsidian monolith on four thick clawed legs: glassy "
                   "faceted obsidian plates, massive sloping shoulders bristling with crystals, a jagged crown with "
                   "two crystal spires, a ridge of crystal spines down its back, crying-obsidian veins, specks and "
                   "tears glowing violet, one big round blazing violet eye under a heavy sliding lid and a frowning "
                   "brow; in disguise it folds into an obsidian rock formation. "
                   "Minecraft pixel units, density 2: exports 1:1 to a vanilla entity model.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": DENSITY,
    "budget": {"tris": 1100, "colors": 64},
    "light": light,
    "brush": brush,
    "minecraft": {"fps": 20, "glow_ramps": ["eyeglow", "crying"]},
    "anim_ground_tolerance": 0.3,
    "render": {"background": "#cfcf9c", "hero": [30, 14], "shadow": 0.5},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "obolisk.json")
    finish(spec, out, root="body")
