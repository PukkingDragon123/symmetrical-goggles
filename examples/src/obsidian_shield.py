"""Builds examples/obsidian_shield.json: the Obsidian Shield (Winterworks "Living End" gear; a 3D weapon in the hands, on
the ground and in item frames, its 16 x 16 icon in slots: mods/winterworks/docs/ROUND_2.md section 2).

    python examples/src/obsidian_shield.py [examples/obsidian_shield.json] [--preview DIR]

writes the spec and the 16 x 16 icon textures/item/obsidian_shield_icon.png (an 8x preview in DIR). Exported into the
mod with a fixed hash seed (PYTHONHASHSEED=0):

    python -m lowpix mc export examples/obsidian_shield.json --mod mods/winterworks --modid winterworks \\
        --package dev.lowpix.winterworks.client.lowpix -o out/obsidian_shield

A vanilla-proportioned tower shield (12 x 22 px) of fitted obsidian slabs laid like masonry, the seams between them
glowing crying-obsidian violet, each slab lit along its upper edge. A bevelled dark-iron frame with rivets runs round
it, diamond studs on the corners and two at the waist, a crown of three obsidian shards on top and a pointed foot
below, so the outline reads as a weapon, not a board. In the middle the Obolisk-eye boss: a gold diamond with an
obsidian block on it bearing the Obolisk's flat glowing eye (a violet slit, a bright pupil that glances about, an
obsidian lid that drops to blink). On the back, iron straps across the obsidian, iron brackets and a leather grip.

Laid out exactly like the vanilla ShieldModel in Minecraft model space (plate addBox(-6, -11, -2, 12, 22, 1), handle
from z -1 to 5 behind it), so the vanilla shield's item display transforms and its BEWLR set-up
(pose.scale(1, -1, -1)) draw it as-is: the root sits at lowpix (0, 24, 0) = Minecraft (0, 0, 0), the plate's front
faces +Z (Minecraft -Z), the frame and boss stand out up to 2.5 px in front of it. Units are Minecraft pixels,
density 2 (two texels per pixel), every box size a multiple of 0.5.

Contract (mods/winterworks/docs/END_UPDATE.md section 9; client.endgear.ObsidianShieldRenderer). Bones: shield (root:
plate, frame, boss), handle (the grip behind it), eye (the eye on the boss: eye_ball, the glowing slit; eye_iris, a
card with the bright pupil, which glances about; eye_lid, the lid card, whose pivot is its top edge so scaling it in
y blinks; all three are flat cards a hair in front of the boss), crest (the three shards on top). Glow: the eye and
every crying-obsidian texel (the seams). Clip: idle (4 s loop: the eye glances about and blinks). Its eye is cards:
draw the shield with a cutout render type (entityCutoutNoCull), not the vanilla shield's entitySolid.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_vanilla_kit import EPS, ROOT, Rig, dump, keys, ramps  # noqa: E402
import weapon_icons  # noqa: E402

D = 2
R = Rig(density=D, bone_style="iron")
part, bone, card = R.part, R.bone, R.card

C = 24.0                      # the plate's centre height (Minecraft y = 0)
bone("shield", None, at=(0, C, 0))
# the plate itself (vanilla: 12 x 22 x 1 at Minecraft z -2..-1): fitted obsidian slabs, glowing seams
part("plate", "shield", [12, 22, 1], "plate", centre=(0, C, 1.5))

# ======================================================================= the dark-iron frame
for s, n in ((1, "l"), (-1, "r")):
    part(f"rim_{n}", "shield", [1, 21, 1], "rim_v", centre=(s * 5.5, C, 2.5))
for n, y in (("top", C + 10.5), ("bot", C - 10.5)):
    part(f"rim_{n}", "shield", [10, 1, 1], "rim_h", centre=(0, y, 2.5))
for k, (x, y) in enumerate([(5.5, C + 10.5), (-5.5, C + 10.5), (-5.5, C - 10.5), (5.5, C - 10.5)]):
    part(f"cap_{k}", "shield", [2, 2, 1.5], "stud", centre=(x, y, 2.6), rot=(0, 0, 45))
# studs at the waist, each with a short shard pointing out
for s, n in ((1, "l"), (-1, "r")):
    part(f"waist_{n}", "shield", [1.5, 1.5, 1.5], "stud", centre=(s * 5.75, C, 2.6), rot=(0, 0, 45))
    part(f"waist_{n}_spike", f"waist_{n}", [1.0, 1.0, 1.0], "shard", centre=(s * 6.9, C, 2.4), rot=(0, 0, 45))

# ======================================================================= a crown of shards on top, a pointed foot
bone("crest", "shield", at=(0, C + 11.0, 1.5))
part("crest_base", "crest", [5, 1, 1.5], "rim_h", centre=(0, C + 11.5, 2.0))
for k, (x, h, lean) in enumerate(((0, 3.5, 0), (-2.0, 2.5, 22), (2.0, 2.5, -22))):
    sh = part(f"crest_{k}", "crest", [1.5, h, 1.0], "shard", at=(x, C + 11.75, 2.0), offset=(0, h / 2, 0),
              rot=(0, 0, lean))
    part(f"crest_{k}_tip", sh["id"], [1.0, 1.0, 1.0], "shard_tip", rel=(0, h, 0), rot=(0, 0, 45))
part("foot", "shield", [2.5, 2.5, 1.0], "rim_h", centre=(0, C - 11.25, 2.0), rot=(0, 0, 45))

# ======================================================================= the Obolisk-eye boss
part("boss_ring", "shield", [7, 7, 1], "gold_ring", centre=(0, C, 2.5), rot=(0, 0, 45))
part("boss", "shield", [5, 5, 1], "boss", centre=(0, C, 3.5))
# the flat eye on the boss's face: three cards a hair apart (slit, pupil, lid)
bone("eye", "shield", at=(0, C, 4.0))
card("eye_ball", "eye", ["..kkkk..", ".kabbak.", "kabccbak", ".kabbak.", "..kkkk.."], "eye_slit", rel=(0, 0, EPS))
card("eye_iris", "eye", ["W", "w", "W"], "eye_pupil", rel=(0, 0, 2 * EPS))
card("eye_lid", "eye", ["LLLLLLLL", ".LLLLLL."], "eye_lid", rel=(0, 1.5, 3 * EPS), offset=(0, -0.5, 0))

# ======================================================================= the back: grip and brackets
bone("handle", "shield", at=(0, C, -1.5))
part("grip", "handle", [2, 6, 2], "grip", centre=(0, C, -4))
for n, y in (("top", C + 3.5), ("bot", C - 3.5)):
    part(f"bracket_{n}", "handle", [2.5, 1, 4], "bracket", centre=(0, y, -1))

# ======================================================================= palette and paint
RAMPS = ramps("obsidian", "crying", "eyeglow", "iron", "gold", "leather")
OUT = {"outline": "dark"}


def paint(ramp, tone, light=1.0, lip=1.2, shade=-1.0, layers=(), **kw):
    """Clean hand-painted texels at density 2: the painted light, a lit lip and a dark outline on shaded edges."""
    st = {"ramp": ramp, "tone": tone, "light": light, "brush": {"off": True}, "dither": 0.0,
          "rim": {"light": 1, "dark": 1, "light_shift": lip, "dark_shift": shade, **OUT}, "layers": list(layers)}
    st.update(kw)
    return st


def seams(w=24, h=44):
    """The front face's masonry (w x h texels): seams of crying obsidian between the slabs ('s', brighter 'S' where
    they meet), each slab's upper edge and left edge lit ('h'), its lower edge shaded ('d'). Courses (top to bottom):
    rows 0-12 split at x 8, rows 14-29 at x 15, rows 31-43 at x 6."""
    rows = [["."] * w for _ in range(h)]
    courses = [(0, 12, 8), (14, 29, 15), (31, h - 1, 6)]
    for k, (y0, y1, xs) in enumerate(courses):
        for y in range(y0, y1 + 1):
            rows[y][xs] = "s"
        for xa, xb in ((0, xs - 1), (xs + 1, w - 1)):
            for x in range(xa, xb + 1):
                if y0 > 0:
                    rows[y0][x] = "h"
                if y1 < h - 1:
                    rows[y1][x] = "d"
            for y in range(y0 + (1 if y0 > 0 else 0), y1 + (0 if y1 < h - 1 else 1)):
                if xa > 0:
                    rows[y][xa] = "h"
        if y1 < h - 1:
            for x in range(w):
                rows[y1 + 1][x] = "s"
            rows[y1 + 1][xs] = "S"
            rows[y1 + 1][courses[k + 1][2]] = "S"
    return ["".join(r) for r in rows]


styles = {
    "plate": paint("obsidian", 3.2, lip=1.0, layers=[
        {"id": "clouds", "op": "noise", "scale": 1.6, "amount": 0.8, "octaves": 2},
        {"id": "streaks", "op": "patches", "scale": 2.0, "threshold": 0.64, "shift": 1.6},
        {"id": "straps", "op": "stripes", "axis": "y", "period": 7.0, "width": 0.14, "phase": 0.5, "ramp": "iron",
         "tone": 3.6, "faces": ["back"], "bevel": {"shadow": 1, "highlight": 1}}],
        stamps=[{"face": "front", "at": "top-left", "art": seams(),
                 "key": {"s": "crying:1", "S": "crying:5", "h": "obsidian:6", "d": "obsidian:1"}},
                # the back (what the holder sees): the same masonry mirrored, its seams dull, the slab edges lit
                {"face": "back", "at": "top-left", "art": [row[::-1] for row in seams()],
                 "key": {"s": "crying:0", "S": "crying:3", "h": "obsidian:5", "d": "obsidian:1"}}]),
    # dark iron, a bright rivet head every 3.5 px along the front
    "rim_v": paint("iron", 2.2, light=0.6, lip=2.4, shade=-1.0, layers=[
        {"id": "rivets", "op": "stripes", "axis": "y", "period": 3.5, "width": 0.15, "shift": 3.0, "faces": ["front"]},
        {"id": "rivet_shadow", "op": "stripes", "axis": "y", "period": 3.5, "width": 0.15, "phase": 0.85,
         "shift": -1.0, "faces": ["front"]}]),
    "rim_h": paint("iron", 2.2, light=0.6, lip=2.4, shade=-1.0, layers=[
        {"id": "rivets", "op": "stripes", "axis": "x", "period": 3.5, "width": 0.15, "shift": 3.0, "faces": ["front"]},
        {"id": "rivet_shadow", "op": "stripes", "axis": "x", "period": 3.5, "width": 0.15, "phase": 0.85,
         "shift": -1.0, "faces": ["front"]}]),
    "stud": paint("iron", 3.6, lip=2.4, shade=-1.4, layers=[
        {"id": "facet", "op": "gradient", "axis": [1, 1, 0], "amount": 1.2}]),
    "shard": paint("obsidian", 4.0, lip=2.0, shade=-1.2, layers=[
        {"id": "rise", "op": "gradient", "axis": "y", "amount": 1.4},
        {"id": "vein", "op": "band", "axis": "x", "from": -0.2, "to": 0.2, "ramp": "crying", "tone": 3.0,
         "faces": ["front"]}]),
    "shard_tip": paint("crying", 5.0, light=0.4, lip=1.2, shade=-1.4),
    "gold_ring": paint("gold", 4.2, lip=1.8, shade=-1.4, layers=[
        {"id": "facet", "op": "gradient", "axis": [1, 1, 0], "amount": 1.0},
        {"id": "inner", "op": "rect", "rect": [0.22, 0.22, 0.78, 0.78], "shift": -1.6, "faces": ["front"]}]),
    "boss": paint("obsidian", 3.6, lip=2.0, shade=-1.2, layers=[
        {"id": "streaks", "op": "patches", "scale": 1.4, "threshold": 0.6, "shift": 1.4}]),
    "eye_slit": {"ramp": "eyeglow", "tone": 3, "light": 0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
                 "art_key": {"k": "obsidian:0", "a": "eyeglow:1", "b": "eyeglow:3", "c": "eyeglow:5"}},
    "eye_pupil": {"ramp": "eyeglow", "tone": 6, "light": 0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
                  "art_key": {"W": "eyeglow:6", "w": "eyeglow:5"}},
    "eye_lid": {"ramp": "obsidian", "tone": 5, "light": 0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
                "art_key": {"L": "obsidian:6"}},
    "grip": paint("leather", 3.4, lip=1.2, shade=-1.2, layers=[
        {"id": "wrap", "op": "stripes", "axis": [0, 1, 0.4], "period": 1.0, "width": 0.45, "shift": -1.2}]),
    "bracket": paint("iron", 2.8, lip=1.8, shade=-1.2),
    "iron": {"ramp": "iron", "tone": 3},
}

# ======================================================================= clip
# idle: the pupil looks left, holds, glances right, the lid drops over the eye and lifts (a blink)
L = 4.0
SHUT = 2.0                  # the lid stretched over the whole slit
BLINK = [[0, [0, 0, 0]], [2.6, [0, 0, 0]], [2.66, [0, SHUT, 0]], [2.76, [0, SHUT, 0]], [2.86, [0, 0, 0]],
         [L, [0, 0, 0]]]
ANIM = {"idle": {"length": L, "loop": True, "tracks": [
    keys("eye_iris", None, [[0, [0, 0, 0]], [0.5, [-1, 0, 0]], [1.4, [-1, 0, 0]], [1.7, [1, 0, 0]],
                            [2.5, [1, 0, 0]], [3.0, [0, 0, 0]], [L, [0, 0, 0]]], ease="ease", ch="position"),
    {"part": "eye_lid", "channel": "scale", "keys": BLINK, "ease": "ease"},
]}}

spec = {
    "name": "Obsidian Shield",
    "description": "The Winterworks Obsidian Shield: fitted obsidian slabs laid like masonry with glowing "
                   "crying-obsidian seams, a riveted dark-iron frame with diamond studs, a crown of obsidian shards and "
                   "a pointed foot, a gold-diamond boss bearing the Obolisk's flat glowing violet eye, a leather grip "
                   "behind. Vanilla shield proportions and layout; Minecraft pixel units, density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 500, "colors": 56},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
    "minecraft": {"fps": 20, "glow_parts": ["eye_iris", "eye_ball"], "glow_ramps": ["crying", "eyeglow"]},
    "render": {"background": "#2a2735", "hero": [-28, 12], "shadow": 0.3},
    "palette": {"ramps": RAMPS},
    "styles": styles,
    "parts": R.P,
    "animations": ANIM,
}

# ======================================================================= the 16 x 16 icon
# The shield seen from the front like a vanilla shield icon: the frame with its studs, the shard crown and the foot,
# the masonry with glowing seams, the gold diamond and the violet eye. Light from the top left.
# (built row by row: the frame round a 8 x 10 interior of masonry, studs at the waist)
INTERIOR = ["hhsHHHHH",
            "OOsOOQQq",
            "ssSsssss",
            "hhhGGhsh",
            "OOgabgsO",
            "OGbWpaGQ",
            "OOgbagsq",
            "ssSggSss",
            "hhshhhhh",
            "OQsOQQqq"]
ICON = [".......TV.......", "....V..TV..V....", "...JIjIjIjIJ...."[:3] + "JIjIjIjIjJ" + "..."]
for _k, _mid in enumerate(INTERIOR):
    _waist = _k == 5
    ICON.append(("..J" if _waist else "...") + "JIJIJIJIJI"[_k] + _mid + "iIiIiIiIiI"[_k] + ("J.." if _waist else "..."))
ICON += ["..." + "JiIiIiIiIJ" + "...", "......iJJi......", ".......ii......."]
ICON_KEY = {
    "I": RAMPS["iron"][4], "J": RAMPS["iron"][7], "i": RAMPS["iron"][2], "j": RAMPS["iron"][5],
    "h": RAMPS["obsidian"][6], "O": RAMPS["obsidian"][4], "Q": RAMPS["obsidian"][3], "q": RAMPS["obsidian"][2],
    "H": RAMPS["obsidian"][5],
    "s": RAMPS["crying"][2], "S": RAMPS["crying"][5],
    "g": RAMPS["gold"][4], "G": RAMPS["gold"][6],
    "a": RAMPS["eyeglow"][1], "b": RAMPS["eyeglow"][3], "W": RAMPS["eyeglow"][6],
    "p": "#0b0614",
    "T": RAMPS["crying"][6], "V": RAMPS["crying"][3],
}


def icon_image():
    return weapon_icons.icon(ICON, ICON_KEY, "#0c0912")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "obsidian_shield.json"))
    ap.add_argument("--preview", default=None)
    a = ap.parse_args()
    dump(spec, a.out)
    weapon_icons.save(icon_image(), "obsidian_shield_icon", preview=a.preview)
