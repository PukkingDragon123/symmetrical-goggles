"""Builds examples/monolith_bulwark.json: the Monolith Bulwark, a tower shield made from the Obsidian Shield, the
Monolith Brute's crest and its plates (Winterworks "Living End" gear, mods/winterworks/docs/END_UPDATE.md section 18),
and older 32 x 32 drawings of their icons, kept as previews (the 16 x 16 icons are winterworks_icons16.py's).

    python examples/src/monolith_bulwark.py examples/monolith_bulwark.json [--preview DIR]

A tower shield 14 x 28 px (the vanilla shield is 12 x 22), density 4, grown from the Obsidian Shield of the first
release (git 2ab4d5c, examples/src/obsidian_shield.py): its fitted mosaic of glassy obsidian plates (here eight, two
set with a meteorite inlay with a molten heart) with violet energy burning in the seams between them, and in the
middle its round domed boss in a violet-gold ring with the round eye looking out through a socket (eyeball, a round
glowing violet iris, a heavy obsidian lid that blinks). Grown up: a banded meteorite rim with gold bands and rivets,
gold corner caps, ten crystal studs round the edge, and two stone gauntlets in relief gripping the rim, one each side,
their wrists meeting over the eye, their armoured fingers reaching out over the rim and curling round its edge,
crystal claws at their tips, knuckle bars set with meteorite studs, a glowing seam under each. A crest with a crystal
on top, a pointed foot, the grip behind.

Laid out like the vanilla ShieldModel in Minecraft model space, as obsidian_shield.py is (the root at lowpix
(0, 24, 0) = Minecraft (0, 0, 0); the plate at Minecraft z -2..-1; the grip behind it), so the vanilla shield's item
display transforms hold it. Units are Minecraft pixels, density 4 (every size a multiple of 0.25).

Contract (END_UPDATE.md section 18). Bones: shield (root), handle, block_0..7 (the plates), seam_0..4 (the glowing
energy behind them, top to bottom), stud_0..9, gauntlet_l / gauntlet_r (finger_<n>_0..3 with _tip, _claw; thumb_<n>),
eye (eye_ball, eye_iris, eye_lid: the lid's pivot is its top edge, scaling it in y blinks), crest. Clips, all played by
client.endgear.ObsidianShieldRenderer over idle: idle (4 s loop: the eye looks about and blinks slowly, the fingers
stir), block (0.3 s, held: the gauntlets clench, the eye opens wide), flex (0.5 s: a blow lands: the gauntlets flare
and clench again), burst (0.6 s: the shockwave: the plates part and close). Glow: the iris, seams, studs, claws and
every crying-obsidian, eye and molten texel; the renderer pulses the seams, ripples a flash down them on a hit, surges
them on the block and the shockwave, makes the studs shimmer and the eye blaze when raised.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, add, dump, keys, osc, timeline  # noqa: E402
from monolith_kit import FLAT_RIM, GLOW_RAMPS, PALETTE, RUNE_KEY, meteorite, obsidian  # noqa: E402
from obsidian_kit import RAMPS as OBS_RAMPS, eye_hole, eyeball, iris_card  # noqa: E402
import weapon_icons  # noqa: E402

D = 4
R = Rig(density=D, bone_style="pivot")
part, bone, card = R.part, R.bone, R.card


def st(face, at, art, key):
    return {"face": face, "at": list(at) if not isinstance(at, str) else at, "art": art, "key": key}


C = 24.0
EYE_Y = 22.5
bone("shield", None, at=(0, C, 0))
# ======================================================================= the glowing core behind the masonry
SEAM_ROWS = [(31.5, 37.0), (26.5, 31.5), (18.5, 26.5), (13.5, 18.5), (9.0, 13.5)]   # top to bottom
for k, (y0, y1) in enumerate(SEAM_ROWS):
    part(f"seam_{k}", "shield", [13, y1 - y0, 1], "core", centre=(0, (y0 + y1) / 2, 1.5))
# ======================================================================= the obsidian plates (the Obsidian Shield's mosaic)
# (x0, x1, y0, y1, z-rotation, inlay): the gaps between them are the glowing seams
PLATES = [(-5.25, 5.25, 31.75, 35.0, 1.5, False), (-5.25, -0.25, 26.75, 31.25, -1.0, False),
          (0.25, 5.25, 26.75, 31.25, 1.0, False), (-5.25, -0.5, 17.75, 26.25, -1.0, False),
          (0.5, 5.25, 17.5, 26.25, 1.0, False), (-5.25, -0.25, 13.75, 17.25, 1.0, True),
          (0.25, 5.25, 13.75, 17.25, -1.0, True), (-5.25, 5.25, 11.0, 13.25, -1.5, False)]
BLOCKS = []
for k, (x0, x1, y0, y1, rz, inlay) in enumerate(PLATES):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    part(f"block_{k}", "shield", [x1 - x0, y1 - y0, 0.75], "slab_inlay" if inlay else "slab", centre=(cx, cy, 2.375),
         rot=(0, 0, rz))
    BLOCKS.append((f"block_{k}", cx, cy))
# ======================================================================= the rim, caps, crest, foot
for s, n in ((1, "l"), (-1, "r")):
    part(f"rim_{n}", "shield", [1.5, 27.5, 2], "rim_side", centre=(s * 6.25, 23, 1.75))
for n, y in (("top", 36.0), ("bot", 10.0)):
    part(f"rim_{n}", "shield", [11, 1.5, 2], "rim", centre=(0, y, 1.75))
for j, (x, y) in enumerate([(6.25, 36.0), (-6.25, 36.0), (-6.25, 10.0), (6.25, 10.0)]):
    part(f"cap_{j}", "shield", [2.25, 2.25, 2.5], "gold", centre=(x, y, 1.75))
bone("crest", "shield", at=(0, 37, 1.75))
part("crest_plate", "crest", [6, 1.5, 1.75], "rim", centre=(0, 37.5, 1.75))
part("crest_gem", "crest", [1.75, 1.75, 1.0], "crystal", centre=(0, 38.5, 2.0), rot=(0, 0, 45))
part("foot", "shield", [6, 1.5, 1.75], "rim", centre=(0, 8.5, 1.75))
part("foot_tip", "foot", [3, 1, 1.5], "rim", centre=(0, 7.25, 1.75))
# ten crystal studs round the edge
STUDS = [(s * 6.25, y) for s in (1, -1) for y in (31.0, 26.25, 19.25, 14.5)] + [(-3.0, 36.0), (3.0, 36.0)]
for j, (x, y) in enumerate(STUDS):
    part(f"stud_{j}", "shield", [1, 1, 0.75], "crystal", centre=(x, y, 3.0), rot=(0, 0, 45))

# ======================================================================= the gauntlets gripping the rim
GY = 29.25
for s, n in ((1, "l"), (-1, "r")):
    g = bone(f"gauntlet_{n}", "shield", at=(s * 3.0, GY, 3.0))
    part(f"seam_g_{n}", g["id"], [3.5, 5.0, 0.25], "glowline", centre=(s * 3.0, GY, 2.875))
    part(f"back_{n}", g["id"], [3.0, 4.5, 0.75], "relief_back", centre=(s * 3.0, GY, 3.375))
    part(f"cuff_{n}", g["id"], [1.5, 3.5, 1.0], "gold", centre=(s * 0.875, GY, 3.25))
    kb = part(f"knuckles_{n}", g["id"], [0.75, 4.5, 1.0], "knuckle_bar", centre=(s * 4.625, GY, 3.5))
    for j, y in enumerate((GY + 1.25, GY - 1.25)):
        part(f"kstud_{n}_{j}", kb["id"], [0.5, 0.5, 0.5], "stud", centre=(s * 4.625, y, 4.1), rot=(0, 0, 45))
    for f_ in range(4):
        y = GY + 1.5 - f_ * 1.0
        f = part(f"finger_{n}_{f_}", g["id"], [1.75, 0.75, 0.75], "finger", at=(s * 4.75, y, 3.5),
                 offset=(s * 0.875, 0, 0), rot=(0, s * 8, 0))
        t = part(f"finger_{n}_{f_}_tip", f["id"], [1.25, 0.75, 0.75], "finger", rel=(s * 1.75, 0, 0),
                 offset=(s * 0.625, 0, 0), rot=(0, s * 62, 0))
        part(f"finger_{n}_{f_}_claw", t["id"], [0.75, 0.5, 0.5], "claw", rel=(s * 1.25, 0, 0), offset=(s * 0.375, 0, 0),
             rot=(0, s * 30, 0))
    th = part(f"thumb_{n}", g["id"], [0.75, 1.75, 0.75], "finger", at=(s * 3.75, GY - 2.25, 3.5), offset=(0, -0.875, 0),
              rot=(0, 0, s * -20))
    part(f"thumb_{n}_claw", th["id"], [0.5, 0.75, 0.5], "claw", rel=(0, -1.75, 0), offset=(0, -0.375, 0))


# ======================================================================= the boss and the eye (the Obsidian Shield's, grown)
def disc(id_, parent, r, z_front, style, depth=0.5):
    """A stepped disc of radius r px (four boxes; the second, the one that holds the eye socket, frontmost)."""
    q = lambda v: round(v * 4) / 4      # noqa: E731  (whole texels)
    boxes = [(q(2 * r), q(2 * r * 0.46)), (q(2 * r * 0.85), q(2 * r * 0.69)), (q(2 * r * 0.69), q(2 * r * 0.85)),
             (q(2 * r * 0.46), q(2 * r))]
    fronts = [z_front - 0.05, z_front, z_front - 0.05, z_front - 0.1]
    ids = [id_, f"{id_}_b", f"{id_}_c", f"{id_}_d"]
    for k, ((w, h), zf) in enumerate(zip(boxes, fronts)):
        d = depth if k != 1 else depth + 0.25
        part(ids[k], parent if k == 0 else id_, [w, h, d], style, centre=(0, EYE_Y, zf - d / 2))


disc("boss_ring", "shield", 4.25, 3.0, "gold_ring")
disc("boss", "shield", 3.75, 3.5, "boss")
bone("eye", "shield", at=(0, EYE_Y, 3.5))
part("eye_ball", "eye", [5.5, 5.0, 0.5], "eye_ball", rel=(0, 0, -0.7))
card("eye_iris", "eye", iris_card(12), "iris", rel=(0, -0.25, -0.4))
part("eye_lid", "eye", [6.0, 1.25, 0.25], "eye_lid", rel=(0, 2.25, -0.35), offset=(0, -0.625, 0))

# ======================================================================= the back: grip and brackets
bone("handle", "shield", at=(0, C, -1.5))
part("grip", "handle", [1.5, 6, 1.5], "grip", centre=(0, C, -4.25))
for n, y in (("top", 27.5), ("bot", 20.5)):
    part(f"bracket_{n}", "handle", [2, 1, 4], "rim", centre=(0, y, -2.5))

# ======================================================================= paint
ramps = dict(PALETTE)
ramps["sclera"] = OBS_RAMPS["sclera"]
ramps["leather"] = ["#1c1016", "#2c1a20", "#3f262b", "#553536", "#6d4743", "#875c52"]
GOLD_RIM = {"light": 1, "dark": 1, "light_shift": 1.8, "dark_shift": -1.4, "outline": "dark"}
MASONRY_RIM = {"light": 1, "dark": 1, "light_shift": 2.4, "dark_shift": -1.4, "outline": "dark"}
HAND_RUNE = ["..rr..", ".r..r.", "r.RR.r", "r.RR.r", ".r..r.", "..rr.."]
INLAY = [".GGGG.", "GmMMmG", "GMnnMG", "GMnnMG", "GmMMmG", ".GGGG."]
INLAY_KEY = {"G": "gold:4", "m": "meteor:4", "M": "meteor:6", "n": "molten:5"}
GOLD_BANDS = [{"id": "bands", "op": "stripes", "axis": "y", "period": 5.0, "width": 0.14, "ramp": "gold", "tone": 4.6,
               "faces": ["front", "left", "right"]}]
FACETS = {"id": "facets", "op": "patches", "scale": 1.4, "threshold": 0.55, "shift": 1.1,
          "bevel": {"shadow": 1, "highlight": 1, "shadow_shift": -1.0, "highlight_shift": 2.0}}
FRACTURES = {"id": "fractures", "op": "cracks", "scale": 2.4, "width": 0.025, "shift": -1.6,
             "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.4}}
VEINS = {"id": "veins", "op": "cracks", "scale": 3.0, "width": 0.02, "threshold": 0.6, "ramp": "crying", "tone": 3.2,
         "seed": 4, "faces": ["front"]}
GLINT = {"id": "glint", "op": "gloss", "post": True, "dash": True, "length": 3, "inset": 1, "density": 0.45,
         "shift": 2.4, "ramps": ["obsidian"]}
RIVETS = {"id": "rivets", "op": "rivets", "inset": 2, "spacing": 8, "ramp": "gold", "tone": 5.4, "shadow": -1.8,
          "min_size": 5, "faces": ["front"]}
styles = {
    "pivot": {"ramp": "obsidian"},
    "core": {"ramp": "obsidian", "tone": 3.0, "rim": FLAT_RIM, "brush": {"off": True},
             "layers": [{"id": "glow", "op": "fill", "ramp": "crying", "tone": 3.2, "faces": ["front"]},
                        {"id": "hot", "op": "stripes", "axis": "x", "period": 2.0, "width": 0.25, "ramp": "crying",
                         "tone": 5.0, "faces": ["front"]},
                        # the back, the side you see in first person: violet energy in channels between banded
                        # meteorite straps, so its pulses, surges and flashes show from behind too
                        {"id": "back_glow", "op": "fill", "ramp": "crying", "tone": 2.0, "faces": ["back"]},
                        {"id": "back_hot", "op": "stripes", "axis": "x", "period": 3.0, "width": 0.18, "ramp": "crying",
                         "tone": 3.8, "faces": ["back"]},
                        {"id": "straps", "op": "stripes", "axis": "y", "period": 3.5, "width": 0.42, "phase": 1.0,
                         "ramp": "meteor", "tone": 4.0, "faces": ["back"], "bevel": {"shadow": 1, "highlight": 1}}]},
    # the plates: the Obsidian Shield's glassy obsidian (facets, fractures, fine violet veins, glints, a sheen)
    "slab": {"ramp": "obsidian", "tone": 3.4, "rim": MASONRY_RIM, "brush": {"off": True},
             "layers": [FACETS, FRACTURES, VEINS, GLINT, {"id": "sheen", "op": "gradient", "axis": [-1, 1, 0],
                                                          "amount": 0.7}]},
    "slab_inlay": {"ramp": "obsidian", "tone": 3.3, "rim": MASONRY_RIM, "brush": {"off": True},
                   "layers": [FACETS, FRACTURES, GLINT, {"id": "sheen", "op": "gradient", "axis": [-1, 1, 0],
                                                         "amount": 0.7}],
                   "stamps": [st("front", "center", INLAY, INLAY_KEY)]},
    "rim": meteorite(3.8, small=True, brush={"off": True}, extra=[RIVETS]),
    "rim_side": meteorite(3.8, small=True, brush={"off": True}, extra=GOLD_BANDS),
    "gold": {"ramp": "gold", "tone": 4.4, "rim": GOLD_RIM, "brush": {"off": True},
             "layers": [{"id": "lit", "op": "gradient", "axis": [-1, 1, 0], "amount": 1.0},
                        {"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0,
                         "density": 0.6, "shift": 2.0}]},
    "gold_ring": {"ramp": "gold", "tone": 4.6, "rim": FLAT_RIM, "brush": {"off": True},
                  "layers": [{"id": "lit", "op": "gradient", "axis": [-1, 1, 0], "amount": 1.2}]},
    # the domed boss: one round disc (no rims between its boxes), the round socket cut through every front face
    "boss": {"ramp": "obsidian", "tone": 3.6, "rim": FLAT_RIM, "brush": {"off": True},
             "layers": [FACETS, GLINT, {"id": "dome", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.6,
                                        "faces": ["front"]}],
             "stamps": [st("front", "center", eye_hole(18, 16, pad=2),
                           {"k": "obsidian:0", "l": "obsidian:7", "S": "crying:3", "s": "crying:2"})]},
    "eye_ball": {"ramp": "sclera", "tone": 1.0, "light": 0.2, "brush": {"off": True}, "rim": FLAT_RIM,
                 "stamps": [st("front", "center", eyeball(22, 20, 18, 16, lid_shade=5),
                               {"L": "sclera:1", "k": "sclera:1", "l": "sclera:1", "u": "sclera:1", "d": "sclera:2",
                                "s": "sclera:4", "S": "sclera:5"})]},
    "eye_lid": {"ramp": "obsidian", "tone": 4.0, "light": 0.4, "rim": FLAT_RIM, "brush": {"off": True},
                "layers": [{"id": "round", "op": "gradient", "axis": "y", "amount": -1.2}],
                "stamps": [st("front", "bottom-left", ["M" * 24, "u" * 24], {"M": "obsidian:7", "u": "obsidian:0"})]},
    "glowline": {"ramp": "crying", "tone": 4.8, "light": 0.2, "rim": FLAT_RIM, "brush": {"off": True}},
    "relief_back": obsidian(3.9, seams=False, brush={"off": True}, stamps=[st("front", "center", HAND_RUNE, RUNE_KEY)],
                            extra=[{"id": "sheen", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.8}]),
    "knuckle_bar": obsidian(4.2, seams=False, brush={"off": True}),
    "stud": {"ramp": "molten", "tone": 4.6, "light": 0.4, "rim": FLAT_RIM, "brush": {"off": True}},
    "finger": meteorite(3.8, small=True, brush={"off": True}),
    "claw": {"ramp": "crystal", "tone": 4.8, "light": 0.5, "rim": FLAT_RIM, "brush": {"off": True}},
    "crystal": {"ramp": "crystal", "tone": 4.2, "light": 0.8, "rim": {"light": 1, "dark": 1, "light_shift": 1.4,
                                                                   "dark_shift": -1.0},
                "brush": {"off": True}, "layers": [{"id": "lit", "op": "gradient", "axis": [-1, 1, 0], "amount": 1.2}]},
    "iris": {"ramp": "eye", "tone": 3.0, "light": 0, "brush": {"off": True},
             "art_key": {"o": "eye:0", "i": "eye:2", "I": "eye:3", "J": "eye:4", "c": "eye:5", "p": "obsidian:0",
                         "W": "eye:7", "w": "eye:6"}},
    "grip": {"ramp": "leather", "tone": 3.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -1.2},
             "brush": {"off": True},
             "layers": [{"id": "wrap", "op": "stripes", "axis": [0, 1, 0.4], "period": 1.0, "width": 0.3,
                         "shift": -1.2}]},
}


# ======================================================================= clips
def fingers(curl=0.0, tip=0.0):
    """Both gauntlets' fingers: `curl` more round the rim at the knuckles (+: tighter), `tip` at the tips."""
    p = {}
    for s, n in ((1, "l"), (-1, "r")):
        for f_ in range(4):
            p[f"finger_{n}_{f_}"] = {"r": [0, s * curl, 0]}
            p[f"finger_{n}_{f_}_tip"] = {"r": [0, s * tip, 0]}
        p[f"thumb_{n}"] = {"r": [0, 0, s * -curl * 0.6]}
    return p


SHUT = 2.4                        # the 1.25 px lid stretched over the whole opening
ANIM = {}
L = 4.0
BLINK = [[0, [0, 0, 0]], [2.5, [0, 0, 0]], [2.62, [0, SHUT, 0]], [2.8, [0, SHUT, 0]], [3.0, [0, 0, 0]], [L, [0, 0, 0]]]
tr = [keys("eye_iris", None, [[0, [0, 0, 0]], [0.6, [-0.9, 0.1, 0]], [1.4, [-0.9, 0.1, 0]], [1.8, [0.9, -0.1, 0]],
                              [2.4, [0.9, -0.1, 0]], [3.4, [0, 0.2, 0]], [L, [0, 0, 0]]], ease="ease", ch="position"),
      {"part": "eye_lid", "channel": "scale", "keys": BLINK, "ease": "ease"}]
for s, n in ((1, "l"), (-1, "r")):
    for f_ in range(4):
        tr.append(osc(f"finger_{n}_{f_}_tip", "y", 5 * s, 1, 0.1 * f_ + (0 if s > 0 else 0.5)))
ANIM["idle"] = {"length": L, "loop": True, "tracks": tr}
# block: raised: the gauntlets clench round the rim, the eye opens wide (the lids draw back, the gem swells)
WIDE = add(fingers(16, 22), {"eye_lid": {"p": [0, 0.75, 0]}, "eye": {"s": [0.12, 0.12, 0.0]}})
ANIM["block"] = timeline(0.3, [(0.0, {}, None), (0.3, WIDE, "out")], lock=False)
# flex: a blow lands: the gauntlets jolt, their fingers flare off the rim and clench back
ANIM["flex"] = timeline(0.5, [
    (0.0, {}, None),
    (0.08, add(fingers(-26, -30), {"gauntlet_l": {"p": [0.25, 0, -0.25]}, "gauntlet_r": {"p": [-0.25, 0, -0.25]}}), "out"),
    (0.25, add(fingers(10, 14)), "ease"),
    (0.5, {}, "ease"),
], lock=False)
# burst: the shockwave: the plates part (each out from the eye and forward), violet energy pours out, they close
PART = {}
for bid, cx, cy in BLOCKS:
    dx, dy = cx, cy - EYE_Y
    d = max(1e-6, math.hypot(dx, dy))
    PART[bid] = {"p": [round(dx / d * 0.9, 3), round(dy / d * 0.9, 3), 0.6]}
ANIM["burst"] = timeline(0.6, [(0.0, {}, None), (0.1, add(PART, fingers(-20, -24)), "out"), (0.3, add(PART, fingers(-10, -10)), "ease"),
                               (0.6, {}, "ease")], lock=False)

spec = {
    "name": "Monolith Bulwark",
    "description": "The Winterworks Monolith Bulwark, grown from the Obsidian Shield: fitted obsidian plates (two "
                   "with meteorite inlays) with violet energy in the seams, a banded meteorite rim with gold bands and "
                   "rivets, gold corner caps and crystal studs round the edge, two stone gauntlets gripping the rim, and "
                   "the round eye in a gold-ringed domed boss. Vanilla shield layout, larger; Minecraft pixel units, "
                   "density 4.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 1400, "colors": 80},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
    "brush": {"flow": "horizontal", "length": 1.2, "width": 0.25, "rough": 0.45, "overshoot": 0.3,
              "textures": {"obsidian": "crystal", "meteor": "stone", "gold": "metal", "leather": "leather"}},
    "minecraft": {"fps": 20, "glow_parts": ["eye_iris"], "glow_ramps": GLOW_RAMPS},
    "render": {"background": "#2a2735", "hero": [-28, 12], "shadow": 0.3},
    "palette": {"ramps": ramps},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

# ======================================================================= the 32 x 32 icons
# Drawn face-on, light from the top left, no blur, no black outline (weapon_icons adds a 1 px outline in a darker shade
# of the colour it borders).
M_, O_, G_, C_, X_, E_, F_ = (PALETTE["meteor"], PALETTE["obsidian"], PALETTE["gold"], PALETTE["crying"],
                              PALETTE["crystal"], PALETTE["eye"], PALETTE["molten"])
ICON_KEY = {
    # meteorite rim, dark to light
    "1": M_[3], "2": M_[4], "3": M_[5], "4": M_[6], "5": M_[7], "6": M_[8],
    # obsidian, dark to light
    "a": O_[2], "b": O_[3], "c": O_[4], "d": O_[5], "e": O_[6], "f": O_[7], "g": O_[8], "G": O_[9],
    # crying obsidian (seams, runes), crystal (claws), the gem, molten (studs), gold
    "p": C_[2], "q": C_[3], "r": C_[4], "s": C_[5], "t": C_[6],
    "x": X_[3], "y": X_[4], "z": X_[5],
    "u": E_[1], "v": E_[3], "w": E_[5], "W": E_[7],
    "m": F_[4], "n": F_[6],
    "h": G_[2], "i": G_[3], "j": G_[4], "k": G_[5], "l": G_[6],
}
OBS = "abcdefgG"


def _grid():
    return [["."] * 32 for _ in range(32)]


def _rows(g):
    return ["".join(r) for r in g]


def bulwark_grid():
    g = _grid()

    def put(x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            g[y][x] = c
    X0, X1, Y0, Y1 = 7, 24, 3, 27                 # the body (the rim's outer edge)
    # ---- the field of obsidian: shaded away from the top-left light, a few long glints, a hairline violet seam
    for y in range(Y0 + 2, Y1 - 1):
        for x in range(X0 + 2, X1 - 1):
            t = 4.0 - (x - X0) / (X1 - X0) * 1.6 - (y - Y0) / (Y1 - Y0) * 1.4
            put(x, y, OBS[max(0, min(7, int(round(t))))])
    for x, y, n in ((10, 7, 3), (21, 24, 2), (10, 24, 2)):
        for k in range(n):
            put(x + k, y - k, "g" if k < n - 1 else "f")
    # ---- the pointed foot under the rim
    for y, (a, b) in zip(range(Y1 + 1, Y1 + 4), ((10, 21), (12, 19), (14, 17))):
        for x in range(a, b + 1):
            put(x, y, "3" if x < (a + b) / 2 else "2")
        put(a, y, "4")
        put(b, y, "1")
    # ---- the two gauntlets: x0 is the gauntlet's left column, 7 wide
    for gx, side in ((9, -1), (16, 1)):
        # the bracer at the foot with its gold band
        for y in range(21, 25):
            for x in range(gx, gx + 7):
                put(x, y, "c" if y > 21 else "e")
        for x in range(gx, gx + 7):
            put(x, 20, "k" if x < gx + 4 else "j")
        put(gx, 20, "l")
        # the glowing seam round the back plate, then the plate: lit top-left, a rune ring
        for y in range(9, 20):
            put(gx, y, "r")
            put(gx + 6, y, "q")
        for y in range(10, 20):
            for x in range(gx + 1, gx + 6):
                t = 5.2 - (x - gx) * 0.35 - (y - 10) * 0.18
                put(x, y, OBS[max(0, min(7, int(round(t))))])
        for x, y in ((gx + 2, 13), (gx + 3, 12), (gx + 4, 13), (gx + 3, 14), (gx + 2, 15), (gx + 4, 15), (gx + 3, 16)):
            put(x, y, "s" if (x, y) != (gx + 3, 14) else "t")
        for x, y in ((gx + 1, 11), (gx + 5, 17)):
            put(x, y, "G" if x == gx + 1 else "c")
        # the knuckle bar with two meteorite studs, molten hearts
        for x in range(gx, gx + 7):
            put(x, 8, "f" if x < gx + 4 else "e")
            put(x, 9, "d")
        for sx in (gx + 1, gx + 4):
            put(sx, 8, "n")
            put(sx + 1, 8, "m")
            put(sx, 9, "m")
            put(sx + 1, 9, "3")
        # four fingers curled over the top, crystal claws glowing
        for k in range(4):
            fx = gx + k * 2 if side < 0 else gx + 6 - k * 2
            if not (gx <= fx < gx + 7):
                continue
            put(fx, 7, "4" if k % 2 == 0 else "3")
            put(fx, 6, "3")
            put(fx, 5, "z" if k in (1, 2) else "y")
        # the thumb on the outer side
        tx = gx - 1 if side < 0 else gx + 7
        for y in range(14, 19):
            put(tx, y, "4" if side < 0 else "2")
        put(tx, 13, "y")
    # the seam between them, hot where the little fingers meet
    for y in range(8, 21):
        put(15, y, "t" if 11 <= y <= 16 else "s")
        put(16, y, "s" if 11 <= y <= 16 else "r")
    # ---- the meteorite rim, 2 px, bevelled, with gold corner caps
    for y in range(Y0, Y1 + 1):
        put(X0, y, "5")
        put(X0 + 1, y, "3")
        put(X1 - 1, y, "2")
        put(X1, y, "1")
    for x in range(X0, X1 + 1):
        put(x, Y0, "6")
        put(x, Y0 + 1, "4")
        put(x, Y1 - 1, "2")
        put(x, Y1, "1")
    for y in (8, 13, 18, 23):                           # bands across the rim
        put(X0, y, "3")
        put(X1, y, "2")
    for cx, cy in ((X0 - 1, Y0 - 1), (X1 - 2, Y0 - 1), (X0 - 1, Y1 - 2), (X1 - 2, Y1 - 2)):
        for y in range(cy, cy + 4):
            for x in range(cx, cx + 4):
                put(x, y, "l" if (x == cx or y == cy) else ("h" if (x == cx + 3 or y == cy + 3) else "j"))
        put(cx + 1, cy + 1, "l")
    # ---- the crest: a gold setting with the gem eye
    for x in range(13, 19):
        put(x, 2, "k" if x < 16 else "j")
        put(x, 1, "j")
    for y, (a, b) in ((0, (14, 17)),):
        for x in range(a, b + 1):
            put(x, y, "l")
    for x, y, c in ((15, 1, "w"), (16, 1, "v"), (15, 2, "W"), (16, 2, "u")):
        put(x, y, c)
    return _rows(g)


def plate_grid():
    """A Monolith Plate: a thick, faceted armour plate of the Brute's gauntlets, seen a little from above: the face of
    glassy obsidian with a glowing rune ring and a hairline seam, two meteorite studs with molten hearts, a gold trim
    along the top edge, its thickness showing along the bottom and right in deeper obsidian."""
    g = _grid()

    def put(x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            g[y][x] = c
    # the outline of the face: an elongated octagon, slightly skewed
    top, bot, left, right, cut = 6, 23, 4, 27, 4
    for y in range(top, bot + 1):
        for x in range(left, right + 1):
            dx0, dx1, dy0, dy1 = x - left, right - x, y - top, bot - y
            if dx0 + dy0 < cut or dx1 + dy0 < cut or dx0 + dy1 < cut or dx1 + dy1 < cut:
                continue
            t = 5.6 - dx0 / (right - left) * 2.2 - dy0 / (bot - top) * 1.8
            put(x, y, OBS[max(0, min(7, int(round(t))))])
    # its thickness below and to the right
    for y in range(top + 2, bot + 4):
        for x in range(left + 2, right + 3):
            if g[y][x] == "." and (0 <= y - 2 < 32 and g[y - 2][x - 1] not in ".1" or g[y - 1][x - 2] not in ".1"):
                pass
    for y in range(top + 1, bot + 3):
        for x in range(left + 1, right + 3):
            if g[y][x] != ".":
                continue
            src = (g[y - 2][x - 2] if y - 2 >= 0 and x - 2 >= 0 else ".")
            if src in OBS:
                put(x, y, "a" if (x + y) % 5 else "b")
    # the lit rim along the top and left edges, a darker lip along the bottom and right of the face
    for y in range(top, bot + 1):
        row = [x for x in range(32) if g[y][x] in OBS and g[y][x] not in "ab"]
        if row:
            put(row[0], y, "G")
    for x in range(left, right + 1):
        col = [y for y in range(32) if g[y][x] in OBS and g[y][x] not in "ab"]
        if col:
            put(x, col[0], "k" if x < 20 else "j")
            put(x, col[-1], "c")
    # a gold trim one row under the top edge
    for x in range(left + cut + 1, right - cut):
        put(x, top + 1, "i")
    # the rune ring in the middle, glowing
    cx, cy = 15.5, 14.5
    for y in range(9, 21):
        for x in range(10, 22):
            r = math.hypot((x + 0.5 - cx - 0.5) / 1.15, y + 0.5 - cy - 0.5)
            if 3.4 <= r < 4.4:
                put(x, y, "s" if (x + y) % 3 else "r")
            elif r < 1.3:
                put(x, y, "t")
    for x, y in ((16, 12), (16, 17), (13, 15), (19, 15)):
        put(x, y, "s")
    # conchoidal facets: a lit ridge across the upper left, a shaded one across the lower right
    for x, y in ((6, 13), (7, 12), (8, 11), (9, 10)):
        put(x, y, "f")
        put(x + 1, y, "e")
    for x, y in ((20, 21), (21, 20), (22, 19), (23, 18), (24, 17)):
        put(x, y, "b")
    # a hairline seam glowing in a crack low on the left
    for x, y in ((6, 19), (7, 19), (8, 20), (9, 20)):
        put(x, y, "q")
    put(7, 19, "r")
    # two meteorite studs with molten hearts
    for sx, sy in ((7, 10), (22, 9)):
        for x, y, c in ((sx, sy, "5"), (sx + 1, sy, "4"), (sx, sy + 1, "3"), (sx + 1, sy + 1, "2"),
                        (sx - 1, sy, "3"), (sx + 2, sy + 1, "1"), (sx, sy - 1, "4"), (sx + 1, sy + 2, "1")):
            put(x, y, c)
        put(sx + 1, sy, "n")
        put(sx, sy + 1, "m")
    for x, y, n in ((9, 20, 2), (12, 21, 2)):        # glints
        for k in range(n):
            put(x + k, y - k, "g")
    return _rows(g)


def crest_grid():
    """The Monolith Crest: the gem eye from the crest of the Brute's shield in its setting: a kite of glassy obsidian
    edged in gold, a gold diamond round a faceted violet gem with a dark slit and a highlight, a crystal spike on top and
    a meteorite stud with a molten heart below."""
    g = _grid()

    def put(x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            g[y][x] = c
    cx, cy = 15.5, 15.5
    for y in range(32):
        for x in range(32):
            dx, dy = x + 0.5 - cx - 0.5, y + 0.5 - cy - 0.5
            k = abs(dx) / 11.5 + abs(dy) / 12.5
            if k > 1.0:
                continue
            lit = (-dx - dy) / 16.0
            if k > 0.86:                                  # the gold edge, lit on its upper left
                put(x, y, "l" if lit > 0.2 else "k" if lit > -0.1 else "j" if lit > -0.45 else "i")
            elif k > 0.8:
                put(x, y, "h")
            else:                                         # the obsidian field, shading away from the light
                t = 3.4 + lit * 2.4 - k * 0.8
                put(x, y, OBS[max(0, min(7, int(round(t))))])
            d = abs(dx) + abs(dy)
            if 5.0 <= d < 7.0:                            # the gold setting round the gem
                put(x, y, "l" if lit > 0.15 else "k" if lit > -0.15 else "j")
            elif d < 5.0:                                 # the gem: lit high on the left, deep low on the right
                v = 1.6 + lit * 3.0 - d * 0.18
                put(x, y, "W" if v > 2.6 else "w" if v > 1.6 else "v" if v > 0.6 else "u")
    for y in range(13, 19):                              # the slit
        put(16, y, "a")
    put(13, 13, "W")
    put(14, 12, "W")
    for x, y, n in ((8, 12, 3), (21, 22, 2)):            # glints on the field
        for k in range(n):
            put(x + k, y - k, "G")
    # a crystal spike on top, a meteorite stud below
    for x, y, c in ((15, 0, "z"), (16, 0, "y"), (15, 1, "z"), (16, 1, "y"), (15, 2, "y"), (16, 2, "x")):
        put(x, y, c)
    for x, y, c in ((15, 28, "4"), (16, 28, "3"), (15, 29, "3"), (16, 29, "2"), (15, 30, "2"), (16, 30, "1")):
        put(x, y, c)
    put(15, 29, "n")
    put(16, 29, "m")
    # glowing seams from the setting out along the field
    for x, y in ((6, 15), (7, 15), (8, 16), (24, 15), (25, 16), (26, 16)):
        put(x, y, "r")
    return _rows(g)


# ---- the Bulwark's icon, grown from the Obsidian Shield's (the first release's design, examples/src/obsidian_shield.py):
# its plates, glowing seams, gold-ringed boss and round eye kept as they are; the iron rim turned to banded meteorite
# with gold rivets, gold corner caps, crystal studs down the rim, a crystal on the crest, and the two gauntlets gripping
# the rim at the top, their claws over its edge and a glowing rune on each back.
def bulwark_icon():
    import obsidian_shield
    key = dict(obsidian_shield.ICON_KEY)
    key.update({"1": M_[4], "2": M_[5], "3": M_[6], "4": M_[7], "5": M_[8], "6": G_[6],
                "E": X_[2], "F": X_[4], "H": X_[5], "K": M_[4], "L": M_[7]})
    g = [list(r) for r in obsidian_shield.icon_grid()]

    def put(x, y, c):
        g[y][x] = c
    X0, X1 = 7, 24
    for y in (10, 16, 22):                               # gold bands across the side rims
        for x, c in ((X0, "k"), (X0 + 1, "j"), (X1 - 1, "i"), (X1, "h")):
            put(x, y, c)
    for y in (6, 13, 19, 25):                            # crystal studs down the rims
        for x0 in (X0, X1 - 1):
            put(x0, y, "H")
            put(x0 + 1, y, "F")
            put(x0, y + 1, "F")
            put(x0 + 1, y + 1, "E")
    for cx, cy in ((6, 1), (22, 1), (6, 27), (22, 27)):  # gold corner caps, a bolt in each
        for y in range(cy, cy + 4):
            for x in range(cx, cx + 4):
                put(x, y, "l" if (x == cx or y == cy) else ("h" if (x == cx + 3 or y == cy + 3) else "j"))
        put(cx + 1, cy + 1, "m")
        put(cx + 2, cy + 2, "i")
    for x, c in ((15, "H"), (16, "F")):                  # the crest's crystal
        put(x, 0, c)
    for s in (1, -1):                                    # the gauntlets gripping the rim, wrists toward the middle
        def px(x):
            return x if s > 0 else 31 - x
        for y in range(4, 9):                            # the armoured back, a glowing rune ring on it
            for x in range(11, 15):
                put(px(x), y, "e" if y == 4 else ("b" if y == 8 else ("d" if x < 13 else "c")))
        put(px(12), 6, "s")
        put(px(13), 6, "r")
        put(px(12), 5, "r")
        put(px(13), 7, "q")
        for y in range(4, 9):                            # the knuckle bar
            put(px(10), y, "L" if y % 2 == 0 else "K")
        for y in (4, 6, 8):                              # fingers over the rim, claws at its outer edge
            put(px(9), y, "4")
            put(px(8), y, "3")
            put(px(7), y, "F")
        put(px(7), 5, "2")
        put(px(7), 7, "2")
    return ["".join(r) for r in g], key


ICON, BULWARK_KEY = bulwark_icon()
PLATE = plate_grid()
CREST = crest_grid()


def icon_image():
    return weapon_icons.icon(ICON, BULWARK_KEY)


def plate_icon_image():
    return weapon_icons.icon(PLATE, ICON_KEY)


def crest_icon_image():
    return weapon_icons.icon(CREST, ICON_KEY)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "monolith_bulwark.json"))
    ap.add_argument("--preview", default=None, help="also write the icons at 8x into this folder")
    a = ap.parse_args()
    dump(spec, a.out)
    weapon_icons.save(icon_image(), "monolith_bulwark_icon", preview=a.preview)
    weapon_icons.save(plate_icon_image(), "monolith_plate", preview=a.preview)
    weapon_icons.save(crest_icon_image(), "monolith_crest", preview=a.preview)
