"""Builds examples/withered_javelin.json: the Withered Javelin's 3D model (Winterworks, mods/winterworks/docs/FIXES_0_4.md
"The Withered Javelin"; round 3: its own model, no longer the Withered Commander's old spear). Its 16 x 16 icon (the particle; slots
show the 3D model) is drawn by winterworks_icons16.py.

    python examples/src/withered_javelin.py                  # the spec

A sleek thrown javelin, about the old spear's length (42 px) but slimmer and lighter, in three materials: blaze, the
Commander's wither-black netherite and gold, and Nether soul fire.

* **Haft**: a real blaze rod, 0.75 px thick, glowing golden-orange down its core, with four raised ember bands and tiny
  ember specks floating in its texture (all emissive: ramp `flare`). At the grip it is wrapped in the **Gilded
  Binding**: a crimson leather sleeve wound with gold wire between two gold rings. A gold ferrule and a short gold
  point at the butt.
* **Collar**: between haft and head, a small **caged soul flame**: two gold rings joined by four bowed gold bars round a
  teal flame (crossed flame cards round a white-hot core; emissive, ramp `soul`), and two crimson ribbons edged in gold
  trailing from little gold ties under the cage.
* **Head** (the Withered Spearhead): a **wither-skull socket** (charcoal bone, a gold crown band, gem-like soul-fire
  eyes on both faces, small swept gold horns at its temples) and a long slender blade of wither-black netherite: a
  raised midrib with a channel of soul-fire runes, gold trim along the lower edges and a gold seat at its base, a honed
  upper edge, and a soul-fire teal glow round the whole edge (emissive).

No sawtooth, no black outlines (rims shade to a darker tone of the local colour; nothing is outlined in a near-black).

Held like a trident: the hand holds the binding at the root joint `javelin`, which sits at lowpix (0, 24, 0) =
Minecraft model (0, 0, 0). The javelin stands straight up from there (lowpix +Y, Minecraft -Y): 26.5 px of haft,
cage, skull and blade above the hand, 15.75 px of haft and butt below it. The blade's broad face lies in the XY plane
(facing +-Z), like the old spear's and the trident's prongs, so the item display transforms are unchanged. Units are
Minecraft pixels, density 4 (four texels per pixel), every box size a multiple of 0.25.

Bones: javelin (root), soul_flame (the caged flame), ribbon_l, ribbon_l_1, ribbon_r, ribbon_r_1 (the ribbons, two
joints each). Clip: idle (2 s loop: the ribbons stream and curl, the soul flame flickers). The renderer
(client.nether.WitheredJavelinRenderer) brightens the emissive soul fire and swells the caged flame per Soul Heat stack.
Exported into the mod with a fixed hash seed:

    PYTHONHASHSEED=0 python -m lowpix mc export examples/withered_javelin.json --mod mods/winterworks \\
        --modid winterworks --package dev.lowpix.winterworks.client.lowpix -o out/withered_javelin
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, osc, wave  # noqa: E402

# ======================================================================= palette
RAMPS = {
    # blackened netherite: warm violet-brown greys, a cool sheen on the edges
    "netherite": ["#09070a", "#100d10", "#171316", "#1f191d", "#282025", "#31292e", "#3c3238", "#493e45", "#574b53",
                  "#675b63", "#7a6e76", "#8f848b"],
    "gold": ["#2c1503", "#4a2405", "#6e3706", "#94500a", "#b86b0e", "#d68b12", "#eaa91c", "#f6c934", "#fde35c",
             "#fff399"],
    # deep crimson ribbons
    "crimson": ["#16040a", "#25060f", "#370a16", "#4c0e1d", "#631426", "#7c1b2f", "#962539", "#b03243", "#c9444f"],
    # wither bone: charcoal greys, lighter worn edges
    "bone": ["#0b0b0c", "#111112", "#171718", "#1d1d1e", "#232424", "#2a2b2b", "#323333", "#3b3d3d", "#464949",
             "#525656", "#606464", "#727675"],
    "void": ["#020103", "#050307", "#09060c", "#0e0a12"],
    # the blaze rod's body: burnt orange-brown -> orange -> gold (lit by the painted light, not emissive)
    "blaze": ["#3f1704", "#5a2206", "#7a3008", "#9b410a", "#ba550c", "#d36d10", "#e88a18", "#f5a826", "#fcc63c"],
    # the blaze rod's fire (emissive): its glowing core, the ember bands and the floating ember specks
    "flare": ["#a83e09", "#cc560e", "#e87014", "#fa8e1e", "#ffab30", "#ffc54c", "#ffdc78", "#ffefae", "#fffbe2"],
    # soul fire (emissive): the Soul Bull's, vanilla soul fire's colours, deep teal -> near-white
    "soul": ["#018085", "#018e93", "#019fa4", "#01b0b6", "#01c0c6", "#12d5db", "#32e8ee", "#7bfafe", "#d4feff"],
}


# ======================================================================= card and stamp art
def blade_art(w=13, h=36, rib_top=0.75):
    """The javelin's blade, broad face on (image top = the point): a narrow gold seat at the base, swelling to its
    widest a quarter of the way up, then a long slender taper to the point. Characters: 'W' the white-hot tip, 'E' /
    'e' the soul-fire edge glow (lit left / shaded right), 'G' / 'g' gold trim inside the edge on the lower half (and
    'T' / 'G' / 'g' the gold seat), 'h' / 'k' the honed edge above it, 'b' / 'd' the netherite (lit / shaded half),
    'n' the shadowed groove beside the midrib (which covers the middle three columns up to `rib_top`, a fraction of
    the height; above it the card carries a lit ridge on to the point)."""
    cx = (w - 1) / 2
    inside = [[False] * w for _ in range(h)]
    for y in range(h):
        u = 1 - (y + 0.5) / h                               # 0 at the base .. 1 at the point
        if u < 0.07:
            hw = 3.0
        elif u < 0.26:
            hw = 3.0 + 4.0 * math.sin((u - 0.07) / 0.19 * math.pi / 2)
        elif u < 0.42:
            hw = 7.0 - 0.45 * (u - 0.26) / 0.16
        else:
            hw = 6.55 * ((1 - u) / 0.58) ** 0.85
        for x in range(w):
            inside[y][x] = abs(x - cx) <= max(hw - 0.5, 0.0) + 1e-6
    rows = [["."] * w for _ in range(h)]
    for y in range(h):
        u = 1 - (y + 0.5) / h
        xs = [x for x in range(w) if inside[y][x]]
        if not xs:
            continue
        lo, hi = xs[0], xs[-1]
        for x in xs:
            d = x - cx
            left = d < 0
            up = y > 0 and inside[y - 1][x]
            if u < 0.07:                                    # the gold seat, set into the skull's crown
                rows[y][x] = "T" if x == lo else ("G" if left or d == 0 else "g")
                continue
            if hi == lo:                                    # the needle point: white-hot at the very tip
                rows[y][x] = "W" if not up else "E"
                continue
            if x in (lo, hi) or not up:                     # the edge, glowing with soul fire
                rows[y][x] = "W" if (not up and hi - lo <= 2) else ("E" if left or d == 0 else "e")
                continue
            if x in (lo + 1, hi - 1):
                if u < 0.56:
                    rows[y][x] = "G" if left else "g"       # gold trim inside the edge
                else:
                    rows[y][x] = "h" if left or d == 0 else "k"   # the honed upper edge
                continue
            if u > rib_top and d == 0:
                rows[y][x] = "h"                            # past the midrib: its lit ridge runs on to the point
            elif u > rib_top and d == 1:
                rows[y][x] = "n"
            elif abs(d) <= 2 and u <= rib_top:
                rows[y][x] = "n"                            # the groove beside the midrib
            else:
                rows[y][x] = "b" if left else "d"
    return ["".join(r) for r in rows]


# the runes in the midrib's channel (3 texels wide), top to bottom: soul-fire glyphs with dark gaps between
GLYPHS = [
    [".R.", "r.r", ".r."],
    ["R..", "Rr.", "r.."],
    ["RRr", ".r.", ".r."],
    ["..R", ".rR", "..r"],
    ["R.R", ".r.", "r.r"],
    [".R.", "rR.", ".r."],
]


def rune_column(h):
    """A 3-texel channel of runes `h` texels tall (image top = the point): glyphs of three rows, two dark rows
    between."""
    rows = []
    k = 0
    while len(rows) < h:
        g = GLYPHS[k % len(GLYPHS)]
        rows += ["---", "---"] + [r.replace(".", "-") for r in g]
        k += 1
    rows = rows[:h]
    return rows


def skull_face():
    """The socket's wither skull, 8 x 8 (both broad faces): a gold crown band, a heavy brow, gem-like soul-fire eyes
    (lit facet top left), a dark nose, cheekbones, a shut mouth line and a squared jaw. Light from the top left."""
    return ["TGGGGGGg",
            "SSSSSSSs",
            "sAasSAas",
            "saQssaQs",
            "SssvvsSs",
            "SSssssSo",
            "_ovvvvo_",
            "__osso__"]


SKULL_KEY = {"T": "gold:8", "G": "gold:6", "g": "gold:4", "S": "bone:9", "s": "bone:6", "o": "bone:4", "v": "void:2",
             "A": "soul:8", "a": "soul:6", "Q": "soul:3"}

# the caged soul flame: a teardrop with a curling tip and a white-hot heart (no jagged tongues)
FLAME = ["..e..",
         "..Ee.",
         ".eE..",
         ".EwE.",
         "eEWwe",
         "EwWWE",
         "EWWwE",
         "eEwEe",
         ".eEe."]
FLAME_KEY = {"W": "soul:8", "w": "soul:7", "E": "soul:5", "e": "soul:3"}


def ribbon_art(h, tail=False):
    """A ribbon 4 texels wide hanging from its top (image top = the tie): gold edges, crimson between, lit on the left.
    The lower piece ends in a single swallow-tail notch."""
    rows = ["GCcg"] * h
    if tail:
        rows[-2:] = ["G..g", "G..g"]
    return rows


RIBBON_KEY = {"G": "gold:7", "g": "gold:4", "C": "crimson:7", "c": "crimson:5"}


# ======================================================================= the 3D javelin
R = Rig(density=4, bone_style="gold")
part, bone, card = R.part, R.bone, R.card

G = 24.0                                    # the grip (Minecraft y = 0)
BUTT, HAFT_TOP = -13.5, 12.0
CAGE_LO, CAGE_HI = 12.5, 15.0
SKULL_LO, SKULL_HI = 15.5, 17.5
TIP = 26.5
bone("javelin", None, at=(0, G, 0))

# ---------------------------------------------------------------- the haft: a blaze rod
part("haft", "javelin", [0.75, HAFT_TOP - BUTT, 0.75], "haft", centre=(0, G + (HAFT_TOP + BUTT) / 2, 0),
     hide=["top", "bottom"])
for k, y in enumerate((-11.0, -7.25, 5.5, 9.0)):
    part(f"ember_band_{k}", "javelin", [1.0, 0.5, 1.0], "ember_band", centre=(0, G + y, 0))
# the Gilded Binding: a crimson sleeve wound with gold wire, between two gold rings
part("binding", "javelin", [1.25, 6.0, 1.25], "binding", centre=(0, G, 0), hide=["top", "bottom"])
for k, y in enumerate((-3.25, 3.25)):
    part(f"binding_ring_{k}", "javelin", [1.5, 0.5, 1.5], "gold", centre=(0, G + y, 0))
# the butt: a gold ferrule and a short gold point
part("ferrule", "javelin", [1.25, 1.0, 1.25], "gold", centre=(0, G + BUTT - 0.5, 0))
part("butt", "javelin", [0.75, 0.75, 0.75], "gold_tip", centre=(0, G + BUTT - 1.25, 0), rot=(0, 45, 0))
part("butt_tip", "javelin", [0.5, 0.5, 0.5], "gold_tip", centre=(0, G + BUTT - 1.75, 0), rot=(0, 45, 0))

# ---------------------------------------------------------------- the collar: a caged soul flame
part("collar_lo", "javelin", [1.5, 0.5, 1.5], "gold", centre=(0, G + CAGE_LO - 0.25, 0))
part("collar_hi", "javelin", [1.5, 0.5, 1.5], "gold", centre=(0, G + CAGE_HI + 0.25, 0))
BOW = 16.0                                  # how far the bars bow out (degrees each half)
half = (CAGE_HI - CAGE_LO) / 2
for sx, sz, n in ((1, 1, "a"), (-1, 1, "b"), (1, -1, "c"), (-1, -1, "d")):
    base = (sx * 0.625, G + CAGE_LO, sz * 0.625)
    lo = part(f"cage_{n}", "javelin", [0.25, half, 0.25], "cage", at=base, offset=(0, half / 2, 0),
              rot=(sz * BOW * 0.7, 0, -sx * BOW * 0.7))
    part(f"cage_{n}_1", lo["id"], [0.25, half, 0.25], "cage", rel=(0, half, 0), offset=(0, half / 2, 0),
         wrot=(-sz * BOW * 0.7, 0, sx * BOW * 0.7))
bone("soul_flame", "javelin", at=(0, G + CAGE_LO, 0))
part("soul_core", "soul_flame", [0.5, 0.75, 0.5], "soul_core", rel=(0, 0.9, 0))
card("flame_a", "soul_flame", FLAME, "flame", rel=(0, 0.05, 0), offset=(0, 9 / 8, 0), plane="xy")
card("flame_b", "soul_flame", FLAME, "flame", rel=(0, 0.05, 0), offset=(0, 9 / 8, 0), plane="yz")
# two crimson ribbons, edged in gold, trailing from gold ties under the cage
for s, n in ((1, "l"), (-1, "r")):
    part(f"tie_{n}", "javelin", [0.5, 0.5, 0.5], "gold", centre=(s * 0.9, G + CAGE_LO - 0.25, 0))
    rb = bone(f"ribbon_{n}", "javelin", at=(s * 0.95, G + CAGE_LO - 0.5, 0), rot=(0, 0, s * 7))
    card(f"ribbon_{n}_a", rb["id"], ribbon_art(10), "ribbon", rel=(0, 0, 0), offset=(0, -1.25, 0), plane="xy")
    rb1 = bone(f"ribbon_{n}_1", rb["id"], rel=(0, -2.5, 0), rot=(0, 0, -s * 4))
    card(f"ribbon_{n}_b", rb1["id"], ribbon_art(12, tail=True), "ribbon", rel=(0, 0, 0), offset=(0, -1.5, 0),
         plane="xy")

# ---------------------------------------------------------------- the head: the wither-skull socket and the blade
part("skull", "javelin", [2.0, SKULL_HI - SKULL_LO, 1.75], "skull", centre=(0, G + (SKULL_LO + SKULL_HI) / 2, 0))
for s, n in ((1, "l"), (-1, "r")):
    horn = part(f"horn_{n}", "javelin", [0.5, 1.0, 0.5], "gold", at=(s * 0.9, G + SKULL_HI - 0.6, 0),
                offset=(0, 0.5, 0), rot=(0, 0, -s * 42))
    part(f"horn_{n}_tip", horn["id"], [0.25, 0.75, 0.25], "gold_tip", rel=(0, 1.0, 0), offset=(0, 0.375, 0),
         rot=(0, 0, s * 26))
BLADE_W, BLADE_H = 13, 36                   # texels (3.25 x 9 px)
blade_lo = SKULL_HI
RIB_H = 6.25                                # px: the midrib runs three quarters of the way up
card("blade", "javelin", blade_art(BLADE_W, BLADE_H, rib_top=(0.5 + RIB_H) / (BLADE_H / 4)), "blade",
     centre=(0, G + blade_lo + BLADE_H / 8, 0), plane="xy")
part("midrib", "javelin", [0.75, RIB_H, 0.5], "midrib", centre=(0, G + blade_lo + 0.5 + RIB_H / 2, 0),
     hide=["bottom"])

# ======================================================================= styles
RIM = {"light": 1, "dark": 1, "light_shift": 1.6, "dark_shift": -1.2}
GOLD_RIM = {"light": 1, "dark": 1, "light_shift": 2.0, "dark_shift": -1.6}
GGLOSS = {"id": "ggloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0, "density": 0.7,
          "shift": 1.8, "ramps": ["gold"]}
STYLES = {
    # the blaze rod: a glowing core column on every face, segment seams, floating ember specks
    "haft": {"ramp": "blaze", "tone": 3.8, "rim": RIM, "brush": {"off": True}, "dither": 0.0,
             "layers": [{"id": "core_x", "op": "band", "axis": "x", "from": -0.34, "to": 0.34, "ramp": "flare",
                         "tone": 4.4, "faces": ["front", "back"]},
                        {"id": "core_z", "op": "band", "axis": "z", "from": -0.34, "to": 0.34, "ramp": "flare",
                         "tone": 4.4, "faces": ["left", "right"]},
                        {"id": "seams", "op": "stripes", "axis": "y", "period": 1.75, "width": 0.14, "shift": -1.6},
                        {"id": "heat", "op": "noise", "scale": 1.4, "amount": 0.6},
                        {"id": "embers", "op": "spots", "count": 26, "radius": [0.1, 0.16], "ramp": "flare",
                         "tone": 7.2, "min_gap": 0.8}]},
    "ember_band": {"ramp": "flare", "tone": 2.4, "light": 0.6, "rim": {"light": 1, "dark": 1, "light_shift": 2.2,
                                                                         "dark_shift": -1.6},
                   "brush": {"off": True},
                   "layers": [{"id": "glow", "op": "band", "axis": "y", "from": -0.3, "to": 0.3, "shift": 3.6,
                               "faces": ["sides"]}]},
    "binding": {"ramp": "crimson", "tone": 4.4, "rim": RIM, "brush": {"off": True}, "dither": 0.0,
                "layers": [{"id": "wire", "op": "stripes", "axis": [0, 1, 0.6], "period": 0.75, "width": 0.34,
                            "ramp": "gold", "tone": 5.4,
                            "bevel": {"shadow": 1, "highlight": 0, "shadow_shift": -1.4}}]},
    "gold": {"ramp": "gold", "tone": 5.2, "rim": GOLD_RIM, "brush": {"off": True}, "layers": [GGLOSS]},
    "gold_tip": {"ramp": "gold", "tone": 6.4, "rim": GOLD_RIM, "brush": {"off": True}},
    "cage": {"ramp": "gold", "tone": 5.8, "light": 0.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}},
    "soul_core": {"ramp": "soul", "tone": 7.4, "light": 0.0, "rim": {"light": 0, "dark": 0}, "brush": {"off": True}},
    "flame": {"ramp": "soul", "tone": 5.0, "light": 0.0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
              "art_key": FLAME_KEY},
    "ribbon": {"ramp": "crimson", "tone": 5.0, "light": 0.0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
               "art_key": RIBBON_KEY},
    # the wither-skull socket: charcoal bone, a gold crown on top, the face on both broad sides
    "skull": {"ramp": "bone", "tone": 6.0, "rim": RIM, "brush": {"off": True}, "dither": 0.0,
              "layers": [{"id": "crown", "op": "band", "axis": "y", "from": 0.74, "to": 1.01, "ramp": "gold",
                          "tone": 5.6, "faces": ["sides"]},
                         {"id": "crown_top", "op": "fill", "ramp": "gold", "tone": 5.0, "faces": ["top"]},
                         {"id": "jaw", "op": "band", "axis": "y", "from": -1.01, "to": -0.7, "shift": -1.0,
                          "faces": ["flanks"]}],
              "stamps": [{"face": "front", "at": [0, 0], "art": skull_face(), "key": SKULL_KEY},
                         {"face": "back", "at": [0, 0], "art": skull_face(), "key": SKULL_KEY}]},
    # the midrib: wither-black netherite, a channel of soul-fire runes down both broad faces
    "midrib": {"ramp": "netherite", "tone": 6.4, "rim": RIM, "brush": {"off": True}, "dither": 0.0,
               "layers": [{"id": "tipward", "op": "gradient", "axis": "y", "amount": 0.8}],
               "stamps": [{"face": f, "at": [0, 0], "art": rune_column(int(RIB_H * 4)),
                           "key": {"R": "soul:7", "r": "soul:5", "-": "netherite:3"}} for f in ("front", "back")]},
    "blade": {"ramp": "netherite", "tone": 6.0, "light": 0.0, "brush": {"off": True}, "rim": {"light": 0, "dark": 0},
              "art_key": {"W": "soul:8", "E": "soul:6", "e": "soul:4", "T": "gold:8", "G": "gold:6", "g": "gold:4",
                          "h": "netherite:10", "k": "netherite:6", "b": "netherite:6", "d": "netherite:4",
                          "n": "netherite:3"}},
}

SOUL_PARTS = ["blade", "midrib", "skull", "soul_core", "flame_a", "flame_b"]

ANIM = {"idle": {"length": 2.0, "loop": True, "tracks": [
    # the ribbons stream and curl (each its own phase), the tails lagging the roots
    wave(["ribbon_l", "ribbon_l_1"], "z", 5, 1, lag=0.18, growth=1.6, phase=0.0),
    wave(["ribbon_l", "ribbon_l_1"], "x", 9, 2, lag=0.2, growth=1.5, phase=0.1),
    wave(["ribbon_r", "ribbon_r_1"], "z", -5, 1, lag=0.18, growth=1.6, phase=0.45),
    wave(["ribbon_r", "ribbon_r_1"], "x", 9, 2, lag=0.2, growth=1.5, phase=0.6),
    # the soul flame flickers in its cage
    osc("soul_flame", None, [0.08, 0.16, 0.08], 4, 0.0, ch="scale"),
    osc("soul_flame", "y", 9, 2, 0.25),
    osc("soul_core", None, [0.12, 0.1, 0.12], 6, 0.3, ch="scale"),
]}}

spec = {
    "name": "Withered Javelin",
    "description": "The Winterworks Withered Javelin: a glowing blaze-rod haft with ember bands, wrapped at the grip in "
                   "a crimson sleeve wound with gold wire; a gold cage round a soul flame with two gold-edged crimson "
                   "ribbons; a wither-skull socket with soul-fire eyes; a slender wither-black netherite blade with "
                   "gold trim, a channel of soul-fire runes and a soul-fire edge. Minecraft pixel units, density 4; "
                   "the grip at the root joint, held like a trident.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": 4,
    "grounded": False,
    "budget": {"tris": 600, "colors": 72},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
    "brush": {"flow": "long", "length": 1.0, "width": 0.25, "rough": 0.4, "overshoot": 0.3,
              "textures": {"netherite": "metal", "gold": "metal", "crimson": "leather", "bone": "organic"}},
    "minecraft": {"fps": 20, "glow_parts": ["soul_core", "flame_a", "flame_b"], "glow_ramps": ["flare", "soul"]},
    "render": {"background": "#2a2230", "hero": [-34, 16], "shadow": 0.3},
    "palette": {"ramps": RAMPS},
    "styles": STYLES,
    "parts": R.P,
    "animations": ANIM,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "examples", "withered_javelin.json"))
    a = ap.parse_args()
    dump(spec, a.out)


if __name__ == "__main__":
    main()
