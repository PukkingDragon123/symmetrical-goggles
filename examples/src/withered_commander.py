"""Builds examples/withered_commander.json: the Withered Commander (Winterworks 0.4, mods/winterworks/docs/FIXES_0_4.md
"Piglins, hoglins and the Withered Commander"; redrawn in round 3 as "a wither skeleton in a suit, with scars").

    python examples/src/withered_commander.py

A Wither Skeleton officer, about 1.3 times a Wither Skeleton (50 px, just over three blocks, to the top of the skull),
built on a Wither Skeleton's proportions: a big cubic skull, a narrow ribcage, a bare spine at the waist and long thin
bone limbs, all in a Wither Skeleton's charcoal greys. The skull has square hollow eye sockets (recessed, rounded at
the corners) with a small ember glinting in each, a nose hole and a row of square teeth on the upper jaw and on the
hinged lower jaw. It wears a commander's suit of blackened netherite trimmed in gold: a gold circlet tied with
crimson ribbons, a gorget, a cuirass over the upper ribs (the lower ribs, the flanks of the ribcage and the spine bare),
rounded layered pauldrons, a leather war belt with a gold buckle and a crimson tabard, vambraces over the wrists and
short greaves and sabatons; its upper arms, elbows, hands, thighs, knees and shins are bare bone. A crimson cape with a
gold border and a gold winged-spear sigil hangs from its shoulders, torn at the hem. Scars: cracks and gouges across
the skull and the bones, chips and nicks on the armour. In its right fist it holds a long netherite spear upright: a
leaf blade with a gold inlay beside its midrib, gold lugs and socket, a crimson pennant, gold bands and a butt spike.

The rest pose holds the spear upright in front of the right hip (the grip, bone `spear`, in the right fist). In the
`ride` pose the bottom of the pelvis sits at y = 17.5 or so: the Soul Bull's `rider` locator (the top of its saddle,
y = 35.25 in the bull's model) and the entity's riding offset (-1.15 blocks) put the feet origin 18.4 px below the seat.

Units are Minecraft pixels (16 per block), density 2: every box is a whole number of texels, so the model exports 1:1
to a vanilla entity model (python -m lowpix mc export). Faces +Z, ground at y = 0, "left" is +X.

Contract bones: body (root, pivot between the hips), head, helm (in head: the circlet), cape, arm_l, arm_r, spear (in
arm_r, held in the right fist: arm_r > forearm_r > fist_r > spear), leg_l, leg_r, pauldron_l, pauldron_r. Extra joints:
chest (the torso, on body), jaw, plume (the circlet's ribbon tails), cape_1 (the cape's lower half), tabard,
forearm_l/r, fist_l/r, shin_l/r, foot_l/r, eye_l/r (each socket's floor with its ember glint; glow), pennant (on the
spear). Clips: idle, walk, ride (sitting on a Soul Bull: the hips on the saddle), lunge (0.8 s), spin (1.2 s),
war_cry (1.5 s), death (1.5 s, ends lying on the ground). Glow: the ember glints in the sockets (ramp `ember`).

Exported into the mod with a fixed hash seed:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/withered_commander.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/withered_commander
"""
import copy
import math
import os
import sys
import types

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_kit import (DENSITY, LR, ROOT, Rig, add, dump, euler, ground_lock, keys, osc, pos,  # noqa: E402
                     r, rest_on_ground, ring, rot_matrix, sc, shake, tatters, timeline, wave)
from hex_kit import side  # noqa: E402

# ======================================================================= palette
RAMPS = {
    # wither bone: a Wither Skeleton's charcoal greys (as on the Soul Bull it rides), lighter worn edges
    "bone": ["#0b0b0c", "#111112", "#171718", "#1d1d1e", "#232424", "#2a2b2b", "#323333", "#3b3d3d", "#464949",
             "#525656", "#606464", "#727675"],
    # the inside of sockets, the nose and the ribcage
    "void": ["#020103", "#050307", "#09060c", "#0e0a12"],
    # blackened netherite: warm violet-brown greys, a cool sheen on the edges
    "netherite": ["#09070a", "#100d10", "#171316", "#1f191d", "#282025", "#31292e", "#3c3238", "#493e45", "#574b53",
                  "#675b63", "#7a6e76", "#8f848b"],
    "gold": ["#2c1503", "#4a2405", "#6e3706", "#94500a", "#b86b0e", "#d68b12", "#eaa91c", "#f6c934", "#fde35c",
             "#fff399"],
    # the ember glints in the sockets (glow): soot red -> orange -> white-hot yellow
    "ember": ["#2e0805", "#4f1006", "#7d1b07", "#ad300a", "#d84e10", "#f5781d", "#ffa83c", "#ffd77a", "#fff4c8"],
    # the cape, the tabard, the ribbons: deep crimson
    "crimson": ["#16040a", "#25060f", "#370a16", "#4c0e1d", "#631426", "#7c1b2f", "#962539", "#b03243", "#c9444f"],
    # the belt, the straps, the spear's grip wrap
    "leather": ["#120a08", "#1d110c", "#2a1912", "#382218", "#472c1f", "#583827", "#6a4530"],
}
LIGHT = {"dir": [-0.45, 1.0, 0.6], "strength": 0.75, "gradient": 0.45, "ao": 0.5, "ao_height": 6.0}
BRUSH = {"flow": "long", "length": 1.6, "width": 0.6, "rough": 0.55, "overshoot": 0.25,
         "textures": {"bone": "organic", "netherite": "metal", "gold": "metal", "crimson": "cloth",
                      "leather": "leather"}}

# bone: charred, sooty, pitted; scars are thin dark cracks with a lit lip
RIM = {"light": 1, "dark": 1, "light_shift": 2.6, "dark_shift": -1.2}
GRAIN = {"id": "grain", "op": "noise", "scale": 0.6, "amount": 0.7}
SOOT = {"id": "soot", "op": "patches", "scale": 1.1, "threshold": 0.55, "shift": -1.2}
PITS = {"id": "pits", "op": "spots", "count": 2, "radius": [0.3, 0.5], "shift": -1.6}
SHEEN = {"id": "sheen", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 1, "density": 0.4,
         "shift": 2.0}
UNDER = {"id": "under", "op": "gradient", "axis": "y", "amount": 0.8}
SCARS = {"id": "scars", "op": "cracks", "scale": 0.9, "width": 0.05, "threshold": 0.74, "shift": -3.0,
         "bevel": {"shadow": 0, "highlight": 1, "highlight_shift": 1.6}}

# netherite plate: hammered, a polished edge (no outline), sparse bright chips and nicks
PLATE_RIM = {"light": 1, "dark": 1, "light_shift": 2.8, "dark_shift": -1.4}
HAMMER = {"id": "hammer", "op": "noise", "scale": 0.9, "amount": 0.55}
SCUFF = {"id": "scuff", "op": "wear", "width": 1, "density": 0.1, "shift": 1.8}
PGLOSS = {"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 1, "density": 0.6,
          "shift": 2.4, "ramps": ["netherite"]}


def trim(lo=-1.01, hi=-0.7, axis="y", faces=("sides",), tone=5.4, id="trim"):
    """A gold trim band along one edge of a plate (a slab of the part between `lo` and `hi`, normalised)."""
    return {"id": id, "op": "band", "axis": axis, "from": lo, "to": hi, "ramp": "gold", "tone": tone,
            "faces": list(faces), "bevel": {"shadow": 1, "highlight": 1, "shadow_shift": -1.6, "highlight_shift": 1.6}}


def plate(tone=4.2, *extra, embers=False, gloss=True):
    """Netherite plate: hammered, chipped at the edges (`embers` is kept for the spear's old call and ignored)."""
    layers = [HAMMER] + list(extra) + [SCUFF] + ([PGLOSS] if gloss else [])
    return {"ramp": "netherite", "tone": tone, "rim": PLATE_RIM, "brush": {"off": True}, "dither": 0.0,
            "layers": layers}


def gouge(n, lit="l", dark="d", core="c", slope=1):
    """A diagonal gouge `n` texels long: a dark cut, darkest in the middle of its run, with a lit lip under it (a cut
    into a surface lit from above). slope 1 runs down to the right, -1 down to the left."""
    w = n
    rows = [["."] * w for _ in range(n + 1)]
    for k in range(n):
        x = k if slope > 0 else w - 1 - k
        rows[k][x] = core if 0 < k < n - 1 else dark
        rows[k + 1][x] = lit
    return ["".join(r) for r in rows]


def nick(lit="l", dark="d"):
    """A small V-shaped nick in a plate's edge: a dark cut with a lit lip."""
    return [dark + "." + dark, "." + dark + ".", "." + lit + "."]


GOLD_RIM = {"light": 1, "dark": 1, "light_shift": 2.2, "dark_shift": -1.8}
GGLOSS = {"id": "ggloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0, "density": 0.7,
          "shift": 2.0, "ramps": ["gold"]}
BONE_SCAR_KEY = {"d": "bone:1", "c": "bone:0", "l": "bone:8"}
PLATE_NICK_KEY = {"d": "netherite:1", "c": "netherite:0", "l": "netherite:10"}


def bone_style(tone=4.6, *extra, scars=True, sheen=True, flow=None):
    layers = [GRAIN, SOOT, PITS, UNDER] + ([SCARS] if scars else []) + list(extra) + ([SHEEN] if sheen else [])
    st = {"ramp": "bone", "tone": tone, "rim": RIM, "layers": layers}
    if flow:
        st["brush"] = {"flow": flow}
    return st


def teeth_row(w, tooth=2):
    """A row of square teeth `w` texels wide (two rows): each tooth `tooth` texels, a dark gap between them; the lower
    row a shade darker so they read rounded. Square teeth, never pointed."""
    top, bot = [], []
    x, j = 0, 0
    lead = (w - ((w + 1) // (tooth + 1)) * (tooth + 1) + 1) // 2
    while x < w:
        if x < lead or (x - lead) % (tooth + 1) == tooth:
            top.append("v")
            bot.append("v")
        else:
            lit = (x - lead) % (tooth + 1) == 0
            top.append("T" if lit else "t")
            bot.append("t" if lit else "r")
        x += 1
    return ["".join(top), "".join(bot)]


TEETH_KEY = {"t": "bone:9", "T": "bone:11", "r": "bone:7", "v": "void:1"}

STYLES = {
    # ---------------------------------------------------------------- bones
    "bone": bone_style(3.8),
    "bone_dark": bone_style(2.8, scars=False, sheen=False),
    "joint": {"ramp": "bone", "tone": 3.4, "rim": dict(RIM, light_shift=2.2), "layers": [GRAIN, SOOT, UNDER]},
    "rib": {"ramp": "bone", "tone": 5.2, "rim": dict(RIM, light_shift=2.8), "brush": {"flow": "horizontal"},
            "layers": [GRAIN, {"id": "rib_edge", "op": "gradient", "axis": "y", "amount": -0.6}, SCARS, SHEEN]},
    "skull": {"ramp": "bone", "tone": 4.0, "rim": dict(RIM, light_shift=2.8),
              "layers": [GRAIN, SOOT, PITS, dict(SCARS, threshold=0.7), SHEEN]},
    "face": {"ramp": "bone", "tone": 4.4, "rim": dict(RIM, light_shift=2.6), "brush": {"off": True},
             "layers": [GRAIN, {"id": "face_soot", "op": "patches", "scale": 1.4, "threshold": 0.62, "shift": -1.0}]},
    "socket_wall": {"ramp": "bone", "tone": 2.0, "light": 0.3, "brush": {"off": True},
                    "rim": {"light": 0, "dark": 0}},
    "void": {"ramp": "void", "tone": 1.0, "light": 0.2, "brush": {"off": True}, "rim": {"light": 0, "dark": 0}},
    # ---------------------------------------------------------------- netherite plate
    "plate": plate(4.6),
    "plate_dark": plate(3.6),
    "gold": {"ramp": "gold", "tone": 5.2, "rim": GOLD_RIM, "brush": {"off": True}, "layers": [GGLOSS]},
    "gold_dark": {"ramp": "gold", "tone": 3.8, "rim": GOLD_RIM, "brush": {"off": True}},
    "gold_tip": {"ramp": "gold", "tone": 6.6, "rim": {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -2.0},
                 "brush": {"off": True}},
    "strap": {"ramp": "leather", "tone": 3.0, "rim": RIM, "brush": {"off": True}},
    # ---------------------------------------------------------------- cloth
    "cape": {"ramp": "crimson", "tone": 4.6, "rim": RIM, "brush": {"flow": "y"},
             "layers": [{"id": "folds", "op": "stripes", "axis": "x", "period": 2.5, "width": 0.35, "shift": -1.0,
                         "wobble": 0.3},
                        {"id": "stain", "op": "patches", "scale": 1.0, "threshold": 0.6, "shift": -1.0},
                        {"id": "border_l", "op": "band", "axis": "x", "from": 0.78, "to": 0.9, "ramp": "gold",
                         "tone": 4.6, "faces": ["back"]},
                        {"id": "border_r", "op": "band", "axis": "x", "from": -0.9, "to": -0.78, "ramp": "gold",
                         "tone": 4.6, "faces": ["back"]},
                        {"id": "lining", "op": "fill", "ramp": "crimson", "tone": 2.2, "faces": ["front"]}]},
    "cape_card": {"ramp": "crimson", "tone": 4.4, "brush": {"off": True},
                  "art_key": {"t": "crimson:2", "m": "crimson:3"},
                  "layers": [{"id": "fray", "op": "gradient", "axis": "y", "amount": 1.4}]},
    "ribbon": {"ramp": "crimson", "tone": 5.0, "brush": {"off": True}, "light": 0.5,
               "art_key": {"c": "crimson:6", "C": "crimson:7", "k": "crimson:3", "g": "gold:6"}},
    "grip": {"ramp": "leather", "tone": 3.6, "rim": RIM, "brush": {"off": True},
             "layers": [{"id": "wrap", "op": "stripes", "axis": [0, 1, 0.6], "period": 1.0, "width": 0.35,
                         "shift": -1.4}]},
}


# ======================================================================= card art
def ribbons(w, h):
    """The circlet's two ribbon tails hanging from the knot at the back of the skull (image top = the knot): two strips
    splaying a little apart, each ending in a forked (swallow-tail) cut, a gold edge stripe. Characters: 'c' cloth,
    'C' lit cloth, 'k' shade, 'g' the gold edge."""
    rows = [["."] * w for _ in range(h)]
    sw = 4
    for s in (-1, 1):
        for y in range(h):
            u = y / (h - 1)
            cx = (w - 1) / 2 + s * (1.2 + 3.0 * u)
            x0 = int(round(cx - sw / 2 + 0.5))
            for k in range(sw):
                x = x0 + k
                if not 0 <= x < w:
                    continue
                if u > 0.82 and k in (1, 2) and y >= h - 2:
                    continue                                  # the forked end
                edge = k == (0 if s < 0 else sw - 1)
                rows[y][x] = "g" if edge else ("C" if k == (1 if s < 0 else 2) and y < h * 0.4 else
                                               ("k" if k == (2 if s < 0 else 1) else "c"))
    return ["".join(r) for r in rows]


def leaf_blade(w, h, inlay=1.5):
    """A leaf-shaped spear blade (image top = the point): widest a third of the way up, pointed at the tip, narrowing
    into the socket at the bottom. A gold inlay line runs up each side of the midrib, `inlay` texels out from the
    centre line (the midrib box covers the middle). Characters: 'e' the honed edge (light), 'b' the blade, 'd' the
    shaded half, 'g' the gold inlay, 'G' its lit texels."""
    rows = [["."] * w for _ in range(h)]
    cx = (w - 1) / 2
    for y in range(h):
        u = 1 - (y + 0.5) / h                       # 0 at the bottom .. 1 at the point
        if u < 0.33:
            half = (w / 2) * (0.45 + 0.55 * math.sin(u / 0.33 * math.pi / 2))
        else:
            half = (w / 2) * ((1 - u) / 0.67) ** 0.85
        for x in range(w):
            d = x - cx
            if abs(d) <= half - 0.05:
                edge = abs(d) > half - 1.0
                rows[y][x] = "e" if edge else ("b" if d <= 0 else "d")
        if inlay and 0.06 < u < 0.7:
            for x in range(w):
                if abs(abs(x - cx) - inlay) < 0.5 and rows[y][x] in "bd" and abs(x - cx) < half - 1.5:
                    rows[y][x] = "G" if x < cx else "g"
    return ["".join(r) for r in rows]


def pennant(w, h):
    """A swallow-tailed crimson pennant hanging from its top edge (image top = the shaft side): gold hem along the
    top, a gold spearhead mark, the forked tail at the bottom. Characters: 'c' cloth, 'C' lit cloth, 'k' shade,
    'g' gold hem, 'G' gold mark."""
    rows = [["."] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            u = y / (h - 1)
            notch = u > 0.72 and abs(x - (w - 1) / 2) < (u - 0.72) / 0.28 * (w / 2) * 0.7
            if not notch:
                rows[y][x] = "C" if x < w * 0.35 else ("k" if x > w * 0.75 else "c")
    for x in range(w):
        rows[0][x] = "g"
    mid = w // 2
    for y, half in ((2, 0), (3, 1), (4, 1), (5, 0)):
        for x in range(mid - half - (1 if w % 2 == 0 else 0), mid + half + 1):
            if 0 <= x < w and y < h and rows[y][x] != ".":
                rows[y][x] = "G"
    return ["".join(r) for r in rows]


# the gold winged-spear sigil on the back of the cape (an original crest), and the breastplate medallion's gem
SIGIL = [
    ".......G.......",
    "......GGG......",
    ".....GGgGG.....",
    ".....GgggG.....",
    "......GgG......",
    "GG....GgG....GG",
    ".GGG..GgG..GGG.",
    "..GGGGGgGGGGG..",
    "...GGGGgGGGG...",
    ".......G.......",
    "......GGG......",
    ".......G.......",
]
SIGIL_KEY = {"G": "gold:6", "g": "gold:3"}


def tear(w, at, art):
    """A rent through a one-texel-thick cloth: the same holes punched through its back face (at `at`, face `w` texels
    wide) and its front face (mirrored, since the front face is seen from the other side)."""
    n = max(len(r) for r in art)
    art = [r.ljust(n, ".") for r in art]
    return [{"face": "back", "at": list(at), "art": art, "key": {}},
            {"face": "front", "at": [w - at[0] - n, at[1]], "art": [r[::-1] for r in art], "key": {}}]


# ======================================================================= the spear (the Commander's own)
def build_spear(R, parent, at, wrot=(0, 0, 0)):
    """The commander's netherite spear in the frame of a `spear` bone at `at` (the grip; world), standing up along its
    local +Y (the Withered Javelin the player throws has its own model: examples/src/withered_javelin.py).
    Returns the local tip height."""
    part, bone, card = R.part, R.bone, R.card
    bone("spear", parent, at=at, wrot=wrot)
    BUTT, SHAFT_TOP, SOCK, TIP = -17.0, 19.0, 22.5, 31.5
    # shaft: blackened netherite, a leather grip wrap round the hand, gold bands
    part("spear_shaft", "spear", [1.5, SHAFT_TOP - BUTT + 1, 1.5], "spear_shaft",
         rel=(0, 0, 0), offset=(0, (SHAFT_TOP + BUTT + 1) / 2 - 0.5, 0))
    part("spear_grip", "spear", [2, 6, 2], "grip", rel=(0, 0, 0))
    for j, y in enumerate((-11.0, -4.0, 4.0, 12.0)):
        part(f"spear_band_{j}", "spear", [2, 1, 2], "gold", rel=(0, y, 0))
    part("spear_ferrule", "spear", [2, 1.5, 2], "gold", rel=(0, BUTT + 1.25, 0))
    part("spear_butt", "spear", [1, 2, 1], "gold_tip", rel=(0, BUTT - 0.5, 0), rot=(0, 45, 0))
    # the socket: a gold collar, a netherite socket, gold lugs (wings) sweeping up
    part("spear_collar", "spear", [2.5, 1, 2.5], "gold", rel=(0, SHAFT_TOP + 0.5, 0))
    part("spear_socket", "spear", [2, 2.5, 2], "spear_socket", rel=(0, SHAFT_TOP + 2.0, 0), rot=(0, 45, 0))
    for s in (1, -1):
        lug = part(f"spear_lug_{LR(s)}", "spear", [1, 1.5, 1], "gold", rel=(0, SHAFT_TOP + 1.2, s * 1.0),
                   offset=(0, 0.6, 0), rot=(s * 62, 0, 0))
        part(f"spear_lug_{LR(s)}_tip", lug["id"], [0.5, 1, 0.5], "gold_tip", rel=(0, 1.6, 0), rot=(-s * 20, 0, 0))
    # the leaf blade: a diamond midrib, the leaf itself an alpha-cut card (broad along local Z), a gold inlay
    blade_len = TIP - SOCK
    part("spear_midrib", "spear", [1, blade_len - 1, 1], "spear_rib", rel=(0, SOCK + (blade_len - 1) / 2, 0),
         rot=(0, 45, 0))
    card("spear_blade", "spear", leaf_blade(8, int(round(blade_len * 2)), inlay=1.5), "spear_blade",
         rel=(0, SOCK + blade_len / 2, 0), plane="yz")
    # a crimson pennant tied under the socket, fluttering back
    card("pennant", "spear", pennant(7, 12), "pennant", rel=(0, SHAFT_TOP - 0.5, -0.8), offset=(0, -3.0, -1.75),
         plane="yz", rot=(0, 0, 0))
    return TIP


SPEAR_STYLES = {
    "spear_shaft": {"ramp": "netherite", "tone": 4.4, "rim": PLATE_RIM, "brush": {"off": True},
                    "layers": [{"id": "grain", "op": "stripes", "axis": "y", "period": 1.5, "width": 0.2,
                                "shift": -0.8}, PGLOSS]},
    "spear_socket": plate(4.6, trim(0.6, 1.01, id="collar_trim", faces=("sides",)), embers=False),
    "spear_rib": {"ramp": "netherite", "tone": 7.4, "rim": PLATE_RIM, "brush": {"off": True},
                  "layers": [{"id": "tipward", "op": "gradient", "axis": "y", "amount": 1.0}, PGLOSS]},
    "spear_blade": {"ramp": "netherite", "tone": 5.0, "light": 0.6, "brush": {"off": True},
                    "art_key": {"e": "netherite:11", "b": "netherite:8", "d": "netherite:5", "g": "gold:5",
                                "G": "gold:7"}},
    "pennant": {"ramp": "crimson", "tone": 4.6, "light": 0.5, "brush": {"off": True},
                "art_key": {"c": "crimson:5", "C": "crimson:7", "k": "crimson:3", "g": "gold:6", "G": "gold:7"}},
}



# ======================================================================= the commander
HIP_Y = 20.0


def build():
    R = Rig(density=DENSITY, bone_style="bone")
    part, bone, card = R.part, R.bone, R.card
    glow = []

    # ---------------------------------------------------------------- hips: pelvis, war belt, tabard
    bone("body", None, at=(0, HIP_Y, 0))
    part("pelvis", "body", [6, 2.5, 3.5], "bone_dark", centre=(0, 19.75, -0.6))
    for s in (1, -1):
        part(f"ilium_{LR(s)}", "pelvis", [2, 3.5, 3], "bone", centre=(s * 2.9, 20.4, -0.8), wrot=(0, 0, -s * 16))
    part("belt", "body", [9.5, 2, 5.5], "belt", centre=(0, 21.6, -0.6))
    part("buckle", "belt", [3, 2.5, 0.5], "buckle", centre=(0, 21.6, 2.4))
    bone("tabard", "belt", at=(0, 21.0, 2.45))
    part("tabard_cloth", "tabard", [3, 7, 0.5], "tabard", rel=(0, 0, 0), offset=(0, -3.5, 0))
    # the lumbar spine, bare between the belt and the ribs
    part("spine_lo", "body", [2, 4.5, 2], "bone", centre=(0, 24.6, -1.4))
    for j, y in enumerate((23.6, 25.4)):
        part(f"vert_{j}", "spine_lo", [3, 1, 2.5], "joint", centre=(0, y, -1.5))

    # ---------------------------------------------------------------- the torso: a ribcage of hoops round a dark hollow
    bone("chest", "body", at=(0, 25.0, -1.0))
    part("ribcage", "chest", [7.5, 10, 4], "void", centre=(0, 31.5, -1.0))
    part("spine_up", "chest", [2, 11, 2], "bone", centre=(0, 31.5, -3.4))
    # five ribs, each a hoop (its top and bottom left open) sloping down to the front, the cage widest at the middle
    for j, (y, w, d) in enumerate(((27.0, 8.5, 5.0), (28.8, 10.0, 5.5), (30.6, 11.0, 6.0), (32.4, 11.0, 6.0),
                                   (34.2, 10.5, 5.5))):
        part(f"rib_{j}", "chest", [w, 1, d], "rib", centre=(0, y, -0.9), wrot=(9, 0, 0), hide=["top", "bottom"])
    part("sternum", "chest", [1.5, 6, 1], "bone_dark", centre=(0, 31.0, 2.0), wrot=(-6, 0, 0))
    # the cuirass over the upper ribs (the two lowest ribs bare), a gold keel and medallion; leather straps over the
    # shoulders to the back
    part("breastplate", "chest", [11.5, 6.5, 2], "breastplate", centre=(0, 34.0, 2.3), wrot=(-5, 0, 0))
    part("plackart", "breastplate", [9, 1.5, 1.5], "plackart", centre=(0, 30.6, 2.5), wrot=(6, 0, 0))
    part("medallion", "breastplate", [2.5, 2.5, 0.5], "medallion", centre=(0, 34.6, 3.45), wrot=(-5, 0, 45))
    for s in (1, -1):
        part(f"strap_{LR(s)}", "chest", [1.5, 1, 7], "strap", centre=(s * 3.6, 37.2, -0.7))
    part("gorget", "chest", [7.5, 1.5, 6], "gorget", centre=(0, 37.6, -0.6))
    part("neck", "chest", [2, 2.5, 2], "bone", centre=(0, 38.6, -1.0))

    # ---------------------------------------------------------------- the head: a Wither Skeleton's cubic skull
    bone("head", "chest", at=(0, 38.75, -0.5))
    # head frame (rel): the skull from y 0 (the jaw's underside) to 11.5, the face plane at z 5.5
    part("skull", "head", [12, 9.5, 10.5], "skull", rel=(0, 6.75, -0.75), hide=["front"])
    part("brow", "head", [12, 2.5, 1], "brow", rel=(0, 10.25, 5.0))
    part("nasal_bridge", "head", [2, 3.5, 1], "face", rel=(0, 7.25, 5.0))
    for s in (1, -1):
        n = LR(s)
        part(f"temple_{n}", "head", [1.5, 3.5, 1], "face", rel=(s * 5.25, 7.25, 5.0))
        # the socket, 1 px deep: a near-black floor, a small ember glint painted flat on it (eye_l/r, glow)
        part(f"socket_{n}", "head", [3.5, 3.5, 0.5], "socket", rel=(s * 2.75, 7.25, 4.25))
        bone(f"eye_{n}", "head", rel=(s * 2.75, 7.0, 4.52))
        card(f"eye_{n}_ember", f"eye_{n}", ["aE" if s > 0 else "Ea", "ba" if s > 0 else "ab"], "eye_ember",
             rel=(0, 0, 0), plane="xy")
        glow.append(f"eye_{n}_ember")
        # the socket's corners filled so the hole reads rounded
        for j, (cx, cy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
            part(f"socket_{n}_c{j}", "head", [0.5, 0.5, 1], "socket_wall",
                 rel=(s * 2.75 + cx * 1.5, 7.25 + cy * 1.5, 5.0))
    part("cheeks", "head", [12, 2, 1], "cheeks", rel=(0, 4.5, 5.0))
    part("maxilla", "head", [11, 1.5, 1], "maxilla", rel=(0, 2.75, 5.0))
    # the jaw, hinged under the back of the skull, square teeth along its front
    part("jaw", "head", [11.5, 2, 11], "jaw", rel=(0, 2.0, -5.0), offset=(0, -1.0, 4.75))

    # ---------------------------------------------------------------- the circlet (helm) and its ribbons (plume)
    bone("helm", "head", rel=(0, 10.0, -0.5))
    part("circlet", "helm", [12.5, 1, 12], "gold", rel=(0, 0, 0.25))
    part("circlet_crest", "helm", [3, 2, 0.5], "crest", rel=(0, 0.5, 6.25))
    bone("plume", "helm", rel=(0, 0, -6.4))
    part("ribbon_knot", "plume", [2, 1.5, 0.5], "ribbon_knot", rel=(0, -0.25, 0))
    card("ribbon_tails", "plume", ribbons(14, 16), "ribbon", rel=(0, -0.5, -0.05), offset=(0, -4.0, 0), plane="xy",
         rot=(14, 0, 0))

    # ---------------------------------------------------------------- pauldrons: rounded layered plates, gold trim
    for s in (1, -1):
        n = LR(s)
        pid = f"pauldron_{n}"
        bone(pid, "chest", at=(s * 6.9, 37.6, -0.9))
        top = part(f"{pid}_plate", pid, [5.5, 2.5, 6.5], "pauldron", rel=(s * 0.6, -0.2, 0), rot=(0, 0, -s * 20))
        part(f"{pid}_ridge", top["id"], [3.5, 1, 1], "gold", rel=(s * 0.4, 1.5, 0))
        part(f"{pid}_lame_0", pid, [5, 1.5, 6], "pauldron_lame", rel=(s * 2.5, -2.3, 0), rot=(0, 0, -s * 38))
        part(f"{pid}_lame_1", pid, [4.5, 1.5, 5.5], "pauldron_lame_trim", rel=(s * 3.4, -3.6, 0),
             rot=(0, 0, -s * 52))
        part(f"{pid}_rivet", top["id"], [1, 1, 0.5], "gold", rel=(s * 0.8, 0, 3.3))

    # ---------------------------------------------------------------- arms: long bare bones, vambraces, bony hands
    for s in (1, -1):
        n = LR(s)
        aid = f"arm_{n}"
        part(aid, "chest", [3, 3, 3], "joint", at=(s * 7.25, 35.5, -0.9), rot=(0, 0, s * 4))
        part(f"humerus_{n}", aid, [3, 8, 3], f"long_bone_{n}", rel=(0, -3.4, 0))
        part(f"elbow_{n}", aid, [3.5, 2, 3.5], "joint", rel=(0, -7.6, -0.2))
        fa_rot = (-72, 0, -s * 4) if s < 0 else (-12, 0, -s * 3)
        fa = part(f"forearm_{n}", aid, [2.5, 7, 2.5], "bone", rel=(0, -7.8, 0), offset=(0, -3.4, 0), rot=fa_rot)
        part(f"vambrace_{n}", fa["id"], [3.5, 3.5, 3.5], "vambrace", rel=(0, -5.0, 0))
        part(f"cuff_{n}", fa["id"], [4, 1, 4], "gold", rel=(0, -3.0, 0))
        fist = part(f"fist_{n}", fa["id"], [3, 3.5, 3], "hand", rel=(0, -7.0, 0), offset=(0, -1.6, 0.2))
        part(f"knuckles_{n}", fist["id"], [3.5, 1, 1], "joint", rel=(0, -2.4, 1.3))

    # ---------------------------------------------------------------- the spear in the right fist, upright
    grip = R.wpos("fist_r", (0, -1.6, 0.2))
    tip = build_spear(R, "fist_r", at=grip)

    # ---------------------------------------------------------------- legs: bare femurs and knees, greaves, sabatons
    feet = []
    for s in (1, -1):
        n = LR(s)
        lid = f"leg_{n}"
        part(lid, "body", [3.5, 2.5, 3.5], "joint", at=(s * 3.25, HIP_Y - 0.5, -0.4), rot=(0, 0, s * 2))
        part(f"femur_{n}", lid, [3, 7.5, 3], f"long_bone_{'r' if s > 0 else 'l'}", rel=(0, -4.4, 0))
        sid = f"shin_{n}"
        part(sid, lid, [3.5, 2.5, 3.5], "joint", rel=(0, -8.5, 0.2), rot=(0, 0, -s * 2))
        part(f"tibia_{n}", sid, [2.5, 4, 2.5], "bone", rel=(0, -2.8, 0))
        part(f"greave_{n}", sid, [3.5, 4.5, 3.5], "greave", rel=(0, -6.5, 0))
        part(f"greave_{n}_rim", sid, [4, 1, 4], "gold", rel=(0, -4.4, 0))
        fid = f"foot_{n}"
        part(fid, sid, [4, 2.5, 6], "sabaton", at=R.wpos(sid, (0, -8.2, 0)), centre=R.wpos(sid, (0, -9.0, 1.2)),
             wrot=(0, s * 4, 0))
        part(f"toe_{n}", fid, [3, 1.5, 1.5], "sabaton", rel=(0, -0.8, 3.6))
        feet += [fid, f"toe_{n}"]

    # ---------------------------------------------------------------- the torn banner cape
    bone("cape", "chest", at=(0, 37.4, -4.7), rot=(6, 0, 0))
    part("cape_top", "cape", [11, 13, 0.5], "cape_upper", rel=(0, 0, 0), offset=(0, -6.5, 0))
    part("cape_clasp_l", "cape", [1.5, 1.5, 0.5], "gold", rel=(4.6, -0.6, 0.4))
    part("cape_clasp_r", "cape", [1.5, 1.5, 0.5], "gold", rel=(-4.6, -0.6, 0.4))
    bone("cape_1", "cape", rel=(0, -13.0, 0), rot=(4, 0, 0))
    part("cape_low", "cape_1", [11.5, 8, 0.5], "cape_lower", rel=(0, 0, 0), offset=(0, -4.0, 0))
    card("cape_hem", "cape_1", tatters(23, 7, 17, min_len=0.3, holes=0.03), "cape_card", rel=(0, -8.0, 0),
         offset=(0, -1.75, 0), plane="xy")

    # ---------------------------------------------------------------- styles
    G = lambda n, **kw: dict(face=kw.pop("face", "front"), art=gouge(n, slope=kw.pop("slope", 1)),  # noqa: E731
                             key=BONE_SCAR_KEY, **kw)
    N = lambda **kw: dict(face=kw.pop("face", "front"), art=nick(), key=PLATE_NICK_KEY, **kw)  # noqa: E731
    styles = copy.deepcopy(STYLES)
    styles.update(copy.deepcopy(SPEAR_STYLES))
    styles.update({
        # bones with their own scars: gouges across the thighs and the upper arms
        "skull": dict(styles["skull"], stamps=[
            # three parallel claw gouges across the crown, a long gouge down the left side, a crack at the back
            G(5, face="top", at=[3, 4]), G(6, face="top", at=[8, 3]), G(5, face="top", at=[13, 4]),
            G(9, face="left", at=[5, 3], slope=-1), G(4, face="right", at=[12, 9]),
            G(5, face="back", at=[15, 5], slope=-1)]),
        "brow": {"ramp": "bone", "tone": 4.6, "rim": dict(RIM, light_shift=3.0), "brush": {"flow": "x"},
                 "layers": [GRAIN, SOOT, SHEEN],
                 # a crack splitting the brow over the left socket (image right = the skull's left)
                 "stamps": [{"face": "front", "at": [15, 0], "art": ["l.d..", ".dc..", ".dcl.", "..dc.", "..dcl"],
                             "key": BONE_SCAR_KEY},
                            {"face": "top", "at": [16, 18], "art": ["..d", ".dc", "dcl"], "key": BONE_SCAR_KEY}]},
        "cheeks": dict(copy.deepcopy(STYLES["face"]), stamps=[
            # the nose hole between the sockets
            {"face": "front", "at": [10, 0], "art": ["vVVv", ".VV."], "key": {"v": "void:3", "V": "void:0"}},
            {"face": "front", "at": [3, 0], "art": ["dc", ".l"], "key": BONE_SCAR_KEY}]),
        "maxilla": {"ramp": "bone", "tone": 4.0, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
                    "layers": [GRAIN],
                    "stamps": [{"face": "front", "at": "bottom", "art": teeth_row(22), "key": TEETH_KEY}]},
        "jaw": dict(bone_style(3.8, sheen=True), stamps=[
            {"face": "front", "at": "top", "art": teeth_row(23), "key": TEETH_KEY},
            G(3, face="left", at=[14, 0])]),
        "socket": {"ramp": "void", "tone": 0.6, "light": 0.1, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
                   "layers": [{"id": "depth", "op": "gradient", "axis": "y", "amount": 0.8}]},
        "eye_ember": {"ramp": "ember", "tone": 4, "light": 0, "brush": {"off": True},
                      "art_key": {"a": "ember:3", "E": "ember:7", "b": "ember:1"}},
        "belt": {"ramp": "leather", "tone": 3.4, "rim": RIM, "brush": {"flow": "x"},
                 "layers": [{"id": "stitch", "op": "band", "axis": "y", "from": 0.55, "to": 0.75, "shift": 1.2,
                             "faces": ["sides"]},
                            {"id": "studs", "op": "rivets", "inset": 1, "spacing": 3, "ramp": "gold", "tone": 5.0,
                             "faces": ["sides"]}]},
        "buckle": {"ramp": "gold", "tone": 5.6, "rim": GOLD_RIM, "brush": {"off": True}, "layers": [GGLOSS],
                   "stamps": [{"face": "front", "at": "center", "art": ["bbbb", "bvvb", "bbbb"],
                               "key": {"v": "leather:1", "b": "gold:4"}}]},
        "tabard": {"ramp": "crimson", "tone": 4.8, "rim": RIM, "brush": {"flow": "y"},
                   "layers": [{"id": "fold", "op": "stripes", "axis": "x", "period": 1.5, "width": 0.3, "shift": -0.8},
                              {"id": "hem", "op": "band", "axis": "y", "from": -1.01, "to": -0.8, "ramp": "gold",
                               "tone": 4.8, "faces": ["front", "back", "sides"]},
                              {"id": "edge", "op": "band", "axis": "x", "from": -1.01, "to": -0.62, "ramp": "gold",
                               "tone": 4.2, "faces": ["front", "back"]},
                              {"id": "edge2", "op": "band", "axis": "x", "from": 0.62, "to": 1.01, "ramp": "gold",
                               "tone": 4.2, "faces": ["front", "back"]}],
                   "stamps": [{"face": "front", "at": [2, 3], "art": [".G", "GG", ".g", ".g"],
                               "key": {"G": "gold:7", "g": "gold:4"}}]},
        "breastplate": plate(4.8, trim(0.7, 1.01, id="neck_trim", faces=("front", "sides")),
                             trim(-1.01, -0.78, id="waist_trim", faces=("front", "sides"), tone=4.6),
                             {"id": "keel", "op": "band", "axis": "x", "from": -0.06, "to": 0.06, "ramp": "gold",
                              "tone": 5.0, "faces": ["front"], "bevel": {"shadow": 1, "highlight": 1}}),
        "plackart": plate(4.2, trim(-1.01, -0.3, id="plackart_trim", faces=("front", "sides"), tone=4.4)),
        "medallion": {"ramp": "gold", "tone": 5.8, "rim": GOLD_RIM, "brush": {"off": True},
                      "stamps": [{"face": "front", "at": "center", "art": [".cc.", "cCCc", "cCkc", ".cc."],
                                  "key": {"c": "crimson:5", "C": "crimson:8", "k": "crimson:3"}}]},
        "gorget": plate(4.4, trim(0.3, 1.01, id="gorget_trim", faces=("sides",))),
        "crest": {"ramp": "gold", "tone": 5.8, "rim": GOLD_RIM, "brush": {"off": True},
                  "stamps": [{"face": "front", "at": "center", "art": ["..cc..", ".cCCc.", ".ckkc.", "..cc.."],
                              "key": {"c": "crimson:5", "C": "crimson:8", "k": "crimson:3"}}]},
        "ribbon_knot": {"ramp": "crimson", "tone": 5.0, "rim": RIM, "brush": {"off": True}},
        "pauldron": plate(5.0, trim(-1.01, -0.6, faces=("sides",), id="pauldron_trim"),
                          {"id": "bands", "op": "stripes", "axis": "z", "period": 3.0, "width": 0.12, "shift": -1.2,
                           "faces": ["top"]}),
        "pauldron_lame": plate(4.4),
        "pauldron_lame_trim": plate(4.2, trim(-1.01, -0.3, faces=("sides",), id="lame_trim", tone=4.8)),
        "vambrace": plate(4.6, trim(-1.01, -0.72, faces=("sides",), id="vambrace_trim", tone=4.6),
                          {"id": "ridge", "op": "band", "axis": "x", "from": -0.15, "to": 0.15, "shift": 1.4,
                           "faces": ["front", "back"]}),
        "hand": bone_style(3.6, {"id": "fingers", "op": "stripes", "axis": "x", "period": 0.75, "width": 0.3,
                                 "ramp": "void", "tone": 2.0, "faces": ["front", "bottom"]}, scars=False),
        "greave": plate(4.6, {"id": "ridge", "op": "band", "axis": "x", "from": -0.12, "to": 0.12, "shift": 1.6,
                              "faces": ["front"]}),
        "sabaton": plate(4.0, {"id": "lames", "op": "stripes", "axis": "z", "period": 1.5, "width": 0.2,
                               "shift": -1.6, "faces": ["top", "flanks"]}),
        "cape_upper": copy.deepcopy(STYLES["cape"]),
        "cape_lower": copy.deepcopy(STYLES["cape"]),
    })
    # battle-worn nicks on the armour's edges, gouges across the long bones
    styles["breastplate"]["stamps"] = [{"face": "front", "at": [15, 4], "art": ["dl...", ".dl..", "..dl.", "...dl"],
                                        "key": PLATE_NICK_KEY},
                                       {"face": "front", "at": [3, 6], "art": ["..ld", ".ld.", "ld.."],
                                        "key": PLATE_NICK_KEY},
                                       N(face="left", at=[4, 1])]
    styles["pauldron"]["stamps"] = [N(face="left", at=[5, 1]), N(face="right", at=[7, 1])]
    styles["greave"]["stamps"] = [N(at=[2, 4])]
    for n, st in (("l", [G(3, at=[1, 4]), G(4, face="left", at=[0, 9], slope=-1)]),
                  ("r", [G(4, at=[0, 8], slope=-1), G(3, face="right", at=[1, 3])])):
        styles[f"long_bone_{n}"] = dict(copy.deepcopy(styles["bone"]), stamps=st)
    styles.pop("cape")
    styles["cape_upper"]["layers"].append({"id": "border_top", "op": "band", "axis": "y", "from": 0.86, "to": 0.97,
                                           "ramp": "gold", "tone": 4.6, "faces": ["back"]})
    styles["cape_upper"]["stamps"] = ([{"face": "back", "at": [4, 7], "art": SIGIL, "key": SIGIL_KEY}]
                                      + tear(22, [17, 18], ["_", "__", ".__", "..__", "...__"]))
    styles["cape_lower"]["stamps"] = (tear(23, [5, 3], ["_.", "__", ".__", ".__", "..__", "..._"])
                                      + tear(23, [15, 9], [".__", "___", "__."]))

    spec = {
        "name": "Withered Commander",
        "description": "The Winterworks Withered Commander: a Wither Skeleton officer in a commander's suit. A Wither "
                       "Skeleton's proportions and charcoal bones (a cubic skull with square hollow sockets, each with "
                       "a small ember glint, a bare ribcage and spine, long thin limbs), scarred with cracks and "
                       "gouges; blackened netherite trimmed in gold (a circlet, a gorget, a cuirass, layered "
                       "pauldrons, vambraces, greaves and sabatons), a leather war belt and crimson tabard, a torn "
                       "crimson cape with a gold sigil, and a long netherite spear with a leaf blade. Minecraft pixel "
                       "units, density 2: exports 1:1 to a vanilla entity model.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": DENSITY,
        "budget": {"tris": 2600, "colors": 128},
        "light": LIGHT,
        "brush": BRUSH,
        "minecraft": {"fps": 20, "glow_parts": glow, "glow_ramps": ["ember"]},
        "anim_ground_tolerance": 0.4,
        "render": {"background": "#6b4a3a", "hero": [34, 14], "shadow": 0.5},
        "palette": {"ramps": RAMPS},
        "styles": styles,
        "parts": R.P,
        "animations": {},
    }
    return spec, R, feet, tip


# ======================================================================= animation
def arm(s, a=0, out=0, twist=0, elbow=0, wrist=0):
    """Shoulder pitch (- raises forward), abduction (+ out), twist; elbow (- bends the forearm forward/up), wrist."""
    n = LR(s)
    return add({f"arm_{n}": {"r": [a, twist * s, out * s]}}, {f"forearm_{n}": {"r": [elbow, 0, 0]}},
               {f"fist_{n}": {"r": [wrist, 0, 0]}})


def leg(s, a=0, knee=0, foot=0, splay=0, twist=0):
    """Hip pitch (- forward), knee (+ bends the shin back), foot pitch, splay (+ out), twist."""
    n = LR(s)
    return add({f"leg_{n}": {"r": [a, twist * s, splay * s]}}, {f"shin_{n}": {"r": [knee, 0, 0]}},
               {f"foot_{n}": {"r": [foot, 0, 0]}})


def paul(s, lift=0, x=0):
    """A pauldron lifting (+) with its arm."""
    return {f"pauldron_{LR(s)}": {"r": [x, 0, lift * s]}}


def cloth(L, amp=1.0, cycles=1, phase=0.0, bias=0.0):
    """Looping secondary motion: the cape billowing, the plume and the pennant streaming."""
    return [wave(["cape", "cape_1"], "x", 3 * amp, cycles, lag=0.15, growth=1.5, phase=phase, bias=bias),
            osc("cape", "z", 1.5 * amp, cycles, phase + 0.3),
            osc("cape_hem", "x", 6 * amp, cycles * 2, phase + 0.4),
            osc("plume", "x", 6 * amp, cycles, phase + 0.2), osc("plume", "z", 4 * amp, cycles, phase + 0.45),
            osc("pennant", "y", 14 * amp, cycles * 2, phase + 0.1),
            osc("tabard", "x", 4 * amp, cycles, phase + 0.25)]


def embers(L, k=1.0, fast=1.0):
    """The ember glints in the sockets breathe and flicker."""
    c = lambda n: max(1, int(round(n * L * fast)))  # noqa: E731
    return [osc("eye_l", None, [0.25 * k, 0.25 * k, 0], c(2), 0.1, ch="scale"),
            osc("eye_r", None, [0.25 * k, 0.25 * k, 0], c(2), 0.55, ch="scale")]


class Poser:
    """Evaluates the rig's world matrices for a pose dict (as timeline() takes), so a joint can be aimed in world or
    body space whatever the arm above it is doing (the spear is held in the fist, so its local turn depends on the
    whole arm)."""

    def __init__(self, spec):
        sys.path.insert(0, ROOT)
        from lowpix.anim import Animator
        from lowpix.geometry import expand_instances
        self.Animator = Animator
        self.insts = expand_instances(spec["parts"], float(spec["density"]))
        self.parent = {i.id: i.parent for i in self.insts}
        self.rest = {p["id"]: p.get("rotation", [0, 0, 0]) for p in spec["parts"]}

    def world(self, pose):
        clip = timeline(1.0, [(0.0, pose, None), (1.0, pose, None)], lock=False)
        m = types.SimpleNamespace(instances=self.insts, spec={"animations": {"_": clip}})
        return self.Animator(m).world_matrices("_", 0.0)

    def aim(self, pose, pid, d, side=(1, 0, 0), frame="world"):
        """The rotation offset for `pid` so that, in `pose`, its local +Y points along `d` and its local +X leans toward
        `side` (world axes; frame="body": the body's own turn is left out, so the aim turns with the body)."""
        p = {k: v for k, v in pose.items() if k != pid and not (frame == "body" and k == "body")}
        W = self.world(p)
        Wp = W[self.parent[pid]][:3, :3]
        Wp = Wp / np.linalg.norm(Wp, axis=0)
        y = np.array(d, float)
        y /= np.linalg.norm(y)
        x = np.array(side, float)
        x = x - (x @ y) * y
        x /= np.linalg.norm(x)
        T = np.stack([x, y, np.cross(x, y)], axis=1)
        A = rot_matrix(self.rest[pid]).T @ Wp.T @ T
        return {pid: {"r": euler(A)}}


def animate(spec):
    A = {}
    REST = {}
    P = Poser(spec)

    def spear(pose, d, side=(1, 0, 0), frame="world"):
        """`pose` with the spear aimed along d (its blade's flat facing `side`)."""
        return add(pose, P.aim(pose, "spear", d, side, frame))

    # idle: slow heavy breaths, the head turning to survey, the jaw creaking, the spear swaying, the cape stirring
    L = 4.0
    A["idle"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True, extra=[
        osc("chest", "x", -1.2, 1, 0.0), osc("chest", None, [0.02, 0.03, 0.02], 1, 0.0, ch="scale"),
        osc("head", "y", 9, 1, 0.25), osc("head", "x", 2.5, 2, 0.1),
        keys("jaw", "x", [[0, 0], [2.4, 0], [2.55, 7], [2.75, 2], [2.95, 6], [3.2, 0], [L, 0]]),
        osc("arm_r", "x", 1.5, 1, 0.1), osc("spear", "z", 1.5, 1, 0.35),
        osc("arm_l", "x", -2.5, 1, 0.15), osc("forearm_l", "x", -3, 1, 0.3),
        osc("pauldron_l", "z", 1.2, 1, 0.05), osc("pauldron_r", "z", -1.2, 1, 0.05),
    ] + cloth(L, 1.0, 1) + embers(L))

    # walk: a heavy, measured march; the spear carried upright, the left fist swinging, the cape trailing
    L = 1.4
    sw = 22

    def stride(s, ph):
        n = LR(s)
        tr = [osc(f"leg_{n}", "x", sw, 1, ph)]
        tr.append({"part": f"shin_{n}", "axis": "x", "keys": sorted(
            [[((u + ph) % 1.0) * L, v] for u, v in ((0.0, 4), (0.25, 0), (0.5, 8), (0.72, 46), (0.9, 18))]),
            "ease": "smooth"})
        tr.append({"part": f"foot_{n}", "axis": "x", "keys": sorted(
            [[((u + ph) % 1.0) * L, v] for u, v in ((0.0, -14), (0.12, 0), (0.5, 12), (0.72, -6), (0.9, -16))]),
            "ease": "smooth"})
        return tr

    A["walk"] = timeline(L, [(0.0, REST, None), (L, REST, None)], loop=True,
                         extra=stride(1, 0.25) + stride(-1, 0.75) + [
                             osc("body", "y", 4, 1, 0.0), osc("body", "z", 1.5, 1, 0.25),
                             osc("chest", "y", -5, 1, 0.0), osc("chest", "x", 2, 2, 0.1, bias=2),
                             osc("head", "y", 3, 1, 0.5), osc("head", "x", -1.5, 2, 0.2),
                             osc("arm_l", "x", -20, 1, 0.75), osc("forearm_l", "x", -10, 1, 0.85, bias=-8),
                             osc("arm_r", "x", 4, 1, 0.25), osc("spear", "x", -3, 1, 0.3),
                             osc("pauldron_l", "z", 2, 2, 0.1), osc("pauldron_r", "z", -2, 2, 0.1),
                             osc("pauldron_l", "x", 3, 1, 0.75), osc("pauldron_r", "x", -3, 1, 0.75),
                         ] + cloth(L, 1.8, 1, 0.0, bias=6) + embers(L),
                         lift=[[0, 0], [L * 0.25, 0.4], [L * 0.5, 0], [L * 0.75, 0.4], [L, 0]])

    # ride: sitting a Soul Bull, the hips on the saddle: thighs spread wide over its barrel, the shins down its
    # flanks, the left fist low on the reins, the spear upright, the cape spread over the bull's back
    L = 2.0
    SEAT = add(leg(1, -30, 30, -10, 68, 6), leg(-1, -30, 30, -10, 68, 6), side("shin", 1, 0, 0, -44),
               side("shin", -1, 0, 0, -44), r("body", -4), r("chest", 3),
               arm(1, -34, 8, 0, -38, 0), arm(-1, -6, 0, 0, -4, 0),
               r("cape", 60), r("cape_1", -36), r("tabard", -62),
               paul(1, 3), paul(-1, 3))
    SEAT = spear(SEAT, (0, 1, 0.12))
    A["ride"] = timeline(L, [(0.0, SEAT, None), (L, SEAT, None)], loop=True, lock=False, extra=[
        osc("body", None, [0, 0.35, 0], 2, 0.0, ch="position"), osc("body", "x", -1.5, 2, 0.1),
        osc("chest", "x", 1.5, 2, 0.2), osc("head", "x", -2, 2, 0.3), osc("head", "y", 6, 1, 0.2),
        osc("arm_l", "x", -4, 2, 0.25), osc("forearm_l", "x", -3, 2, 0.35),
        osc("spear", "x", -2, 2, 0.35), osc("leg_l", "x", 2, 2, 0.15), osc("leg_r", "x", 2, 2, 0.15),
    ] + cloth(L, 1.2, 1, 0.0) + embers(L))

    # lunge (0.8 s): turns its right shoulder back and draws the spear level beside its head, the left hand out
    # (anticipation), then drives forward in a long lunge, the arm and spear fully extended at the target (the thrust
    # lands at 0.38 s), holds the strike, and hauls back to guard
    WIND = add(pos("body", 0, 0, -2.0), r("body", -3, -22), r("chest", -6, -22),
               arm(-1, 30, 30, 0, -40, 0), arm(1, -44, 16, 0, -40),
               leg(1, -16, 14, 0), leg(-1, 18, 16, -6), r("head", 4, 34), paul(-1, 12, -8),
               r("cape", 10), r("jaw", 6))
    WIND = spear(WIND, (0.06, 0.1, 1), side=(0, 1, 0))
    THRUST = add(pos("body", 0, 0, 7.0), r("body", 12, 12), r("chest", 8, 14),
                 arm(-1, -86, 4, 0, 62, 0), arm(1, 40, 24, 0, -24),
                 leg(1, -56, 64, -8), leg(-1, 36, 6, 12), r("head", -14, -40), paul(-1, 16, -14), paul(1, -4),
                 r("cape", 28), r("cape_1", 16), r("jaw", 18))
    THRUST = spear(THRUST, (0.0, -0.08, 1), side=(0, 1, 0))
    HOLD = add(THRUST, pos("body", 0, 0, 0.6), r("chest", 2))
    A["lunge"] = timeline(0.8, [(0.0, REST, None), (0.24, WIND, "out"), (0.38, THRUST, "out_back"),
                                (0.52, HOLD, "ease"), (0.8, REST, "ease")],
                          extra=[ring("cape_hem", 0.4, 14, freq=5), ring("pennant", 0.4, 30, freq=6, axis=1)]
                          + embers(0.8, 1.0, 2.0))

    # spin (1.2 s): coils back with the spear swung out level to the right, then whirls round a full turn, crouched,
    # sweeping it in a wide circle (the cape and plume flung out), and comes back to guard
    OUT = arm(-1, -6, 84, 0, 50)
    COIL = add(r("body", 0, -46), r("chest", 4, -16), OUT, arm(1, -40, 40, 0, -60),
               leg(1, -24, 36, 0), leg(-1, -10, 30, 0), r("head", 6, 40), paul(-1, 24), r("cape", 14))
    COIL = spear(COIL, (-0.95, 0.12, 0.2), side=(0, 1, 0), frame="body")
    SWEEP = add(r("body", 0, 150), r("chest", 8, 10), OUT, arm(1, -30, 46, 0, -50),
                leg(1, -30, 40, 0), leg(-1, -30, 40, 0), r("head", 6, -8), paul(-1, 26), r("cape", 34),
                r("cape_1", 12), r("plume", 20))
    SWEEP = spear(SWEEP, (-0.85, 0.0, 0.55), side=(0, 1, 0), frame="body")
    SWEEP2 = add(SWEEP, r("body", 0, 165))
    LAND = add(r("body", 0, 360), r("chest", 4, 4), arm(-1, -20, 50, 0, -30), arm(1, -16, 20, 0, -30),
               leg(1, -18, 26, 0), leg(-1, -8, 20, 0), r("cape", 18), paul(-1, 14))
    LAND = spear(LAND, (-0.35, 0.45, 0.8), side=(0, 1, 0), frame="body")
    A["spin"] = timeline(1.2, [(0.0, REST, None), (0.26, COIL, "out"), (0.52, SWEEP, "in"), (0.74, SWEEP2, "linear"),
                               (0.9, LAND, "out"), (1.2, add(REST, r("body", 0, 360)), "ease")],
                         lift=[[0, 0], [0.4, 0], [0.6, 1.2], [0.8, 0.4], [0.9, 0], [1.2, 0]],
                         extra=[ring("cape_hem", 0.9, 16, freq=5), ring("pennant", 0.9, 30, freq=6, axis=1)]
                         + embers(1.2, 1.0, 2.0))

    # war cry (1.5 s): gathers itself hunched, then rears up, head thrown back and the jaw wide in a roar, the spear
    # thrust to the sky and the left fist raised; the embers in its eyes flare; it trembles with the roar and settles
    GATHER = add(r("body", 10), r("chest", 16), r("head", 22), arm(-1, 8, 14, 0, -40), arm(1, 4, 20, 0, -110),
                 leg(1, -20, 34, -10), leg(-1, -20, 34, -10), paul(1, -6), paul(-1, -6),
                 sc("eye_l", -0.4, -0.4, 0), sc("eye_r", -0.4, -0.4, 0), r("cape", -6))
    GATHER = spear(GATHER, (0.15, 1, 0.5))
    ROAR = add(r("body", -6), r("chest", -14), r("head", -34), r("jaw", 40),
               arm(-1, -168, 14, 0, 64), arm(1, -16, 122, 0, -34, 0),
               leg(1, -14, 24, -10, 14), leg(-1, -14, 24, -10, 14), paul(-1, 34, -10), paul(1, 36, -8),
               sc("eye_l", 1.6, 1.6, 0), sc("eye_r", 1.6, 1.6, 0), r("cape", 22), r("cape_1", 12), r("plume", -20),
               sc("chest", 0.05, 0.06, 0.05))
    ROAR = spear(ROAR, (0.06, 1, 0.1))
    A["war_cry"] = timeline(1.5, [(0.0, REST, None), (0.3, GATHER, "ease"), (0.5, ROAR, "out_back"),
                                  (1.1, add(ROAR, r("head", -4), r("jaw", 4)), "ease"), (1.5, REST, "ease")],
                            extra=[shake("head", 0.55, 1.15, [0, 4, 3], freq=11),
                                   shake("chest", 0.55, 1.15, [1.5, 0, 1.5], freq=11, phase=-1),
                                   shake("jaw", 0.55, 1.15, 5, freq=13),
                                   ring("cape_hem", 0.5, 16, freq=5), ring("plume", 0.52, 18, freq=5)]
                            + [osc("pennant", "y", 20, 6, 0.0)])

    # death (1.5 s): struck, it reels back and its grip on the spear loosens; the knees buckle and it drops onto
    # them, sways, then topples forward onto its face, the spear across the ground; the embers in its sockets die
    REEL = add(r("chest", -14, 10), r("head", -22, 14), r("jaw", 20), arm(-1, 14, 30, 0, -50),
               arm(1, 16, 30, 0, -10), leg(1, -8, 10), leg(-1, 10, 6))
    REEL = spear(REEL, (-0.35, 0.85, -0.3))
    KNEEL = add(r("body", 4), leg(1, -80, 118, 34), leg(-1, -76, 116, 34), r("chest", 16, 6, -6),
                r("head", 24, -6, 10), r("jaw", 24), arm(-1, -10, 20, 0, -30), arm(1, 8, 12, 0, -6),
                r("cape", -4), r("cape_1", 8), sc("eye_l", -0.5, -0.5, -0.5), sc("eye_r", -0.5, -0.5, -0.5))
    KNEEL = spear(KNEEL, (-0.25, -0.45, 1))
    SLUMP = add(KNEEL, r("chest", 6), r("head", 10))
    SLUMP = add({k: v for k, v in SLUMP.items() if k != "spear"}, P.aim(SLUMP, "spear", (-0.3, -0.5, 1)))
    FALL = add(r("body", 82), leg(1, -12, 6, 26, 8), leg(-1, -9, 10, 26, 10), r("chest", 4, 4, -4),
               r("head", -26, 26, 10), r("jaw", 30), arm(-1, -150, 26, 0, -10), arm(1, -20, 40, 0, -20),
               paul(1, 10), paul(-1, 10), r("cape", -40), r("cape_1", -10), r("plume", -30),
               sc("eye_l", -0.9, -0.9, -0.9), sc("eye_r", -0.9, -0.9, -0.9))
    FALL = spear(FALL, (-0.25, 0.0, 1), side=(0, 1, 0))
    A["death"] = timeline(1.5, [(0.0, REST, None), (0.18, REEL, "out"), (0.55, KNEEL, "in"), (0.8, SLUMP, "ease"),
                                (1.15, FALL, "in"), (1.25, add(FALL, r("head", -6), r("chest", -3)), "out"),
                                (1.5, FALL, "ease")],
                            extra=[ring("cape_hem", 1.15, 18, freq=6), ring("plume", 1.15, 20, freq=6)])
    # the spear's aimed turns are solved one key at a time: unwrap each angle so it takes the short way between keys
    # (adding 360 to one Euler angle leaves the rotation unchanged)
    for clip in A.values():
        for tr in clip["tracks"]:
            if tr.get("part") == "spear" and tr.get("channel") == "rotation" and "keys" in tr:
                for prev, k in zip(tr["keys"], tr["keys"][1:]):
                    k[1] = [v + 360 * round((p - v) / 360) for p, v in zip(prev[1], k[1])]
    spec["animations"] = A


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "withered_commander.json")
    spec, R, feet, tip = build()
    animate(spec)
    rest_on_ground(spec["parts"], DENSITY, feet)
    death = {"death": spec["animations"].pop("death")}
    ground_lock(spec, "body", feet)                     # the sabatons stay on the ground
    rest, spec["animations"] = spec["animations"], death
    ground_lock(spec, "body", None)                     # the body lies on the ground
    spec["animations"] = dict(rest, **death)
    dump(spec, out)
