"""Builds the four Winterworks elixir flasks in 3D (Hexes & Havoc, mods/winterworks/docs/HEXES_UPDATE.md section 1):
examples/elixir_bottle.json, soul_elixir.json, elixir_of_greed.json and cursed_elixir.json.

    python examples/src/elixir_flasks.py                 # the four specs
    python examples/src/elixir_icons.py                  # their 32 x 32 slot icons (drawn separately)

Exported into the mod (one model each):

    for n in elixir_bottle soul_elixir elixir_of_greed cursed_elixir; do
        python -m lowpix mc export examples/$n.json --mod mods/winterworks --modid winterworks \\
            --package dev.lowpix.winterworks.client.lowpix -o out/$n; done

The first design of the elixirs, in the round: a round-bellied glass flask on a gold foot, a gold belly band set with a
soul gem front and back, a gold collar at the neck, a gold lip, and on top a gold cap crowned with a soul-gem finial
(four gold ingots' worth, on purpose). Then the finish: a cork under the cap, sealed with coloured wax that runs down
over the lip; a turn of gold wire round the neck with two legs up to the cap (a muselet); a parchment label pasted on
the shoulder with a wax medallion pressed on it, stamped with the elixir's emblem.

Inside, glowing liquid (Minecraft: translucent, and in the glow layer) that sloshes and bubbles, and each elixir's own
motif from the first version:

* elixir_bottle: empty, clear glass, a bare cork (no wax, a blank label), the soul gems dark until it is filled;
* soul_elixir: pale soul-blue, a little soul (white head, two dark eyes, a curling cyan tail) drifting inside, soul
  motes rising; blue-black wax, a soul-flame seal;
* elixir_of_greed: molten gold with a bright skin and slow fat bubbles, a gold coin sunk at the bottom glinting;
  crimson wax, a coin seal;
* cursed_elixir: molten gold with a vein of soul blue twisting through it (a ribbon that turns), soul bubbles; black
  wax, a cursed-glyph seal.

Units are Minecraft pixels, density 4 (every box size a multiple of 0.25). Centred on x = z = 0, the foot on y = 0, the
front (+Z) is the side with the label. About 7.5 px wide and 13.5 px tall.

Contract (client.hex.ElixirFlaskRenderer): bones flask (root), liquid (pivot on the liquid's floor: scaling it in Y
lowers the level as you drink), liquid_mid (the belly's liquid; pivot at its centre: the renderer tips it against the
bottle's tilt so the surface stays level). Parts named glass* are glass (alpha 0.35), liquid* and bubble* are the
liquid (alpha 0.8: draw both translucent). Glow: the liquid, the bubbles, the soul gems and the motifs. Clip: idle
(3 s loop: the liquid sloshes, bubbles rise, the motif drifts).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, WISP_C, Rig, dump, drips, keys, osc, spin  # noqa: E402

# ======================================================================= palette
GOLD = ["#3b1608", "#6a2c0c", "#9c4f12", "#c97e1b", "#e8ad2f", "#fad55a", "#fff1a8", "#fffbe6"]
BASE_RAMPS = {
    "gold": GOLD,
    # the glass of the first version's flask: pale blue-white, lit from the top left
    "glass": ["#4a6078", "#6f8aa4", "#9ab4c8", "#c4d8e6", "#e2eef6", "#ffffff"],
    # soul fire (the gems): ink-indigo -> teal -> cyan -> white
    "soul": ["#0a1230", "#0f2a55", "#11507a", "#0f8199", "#1cb4c4", "#4fe3e0", "#b4fff5", "#ffffff"],
    # the soul gems of the empty flask, unlit: smoky teal glass
    "dull": ["#141c26", "#1f2d3a", "#2e4352", "#3f5a68", "#58777f", "#7c9a9e"],
    "cork": ["#3e2516", "#5c3a22", "#7f5532", "#a37346", "#c99a6b", "#e2bf8e"],
    "paper": ["#5e4a34", "#8a7152", "#b59b74", "#d8c39a", "#eee0bd", "#fbf4e0"],
    "ink": ["#2a1420", "#4a1e33"],
}
LIQUIDS = {
    "soul": ["#0e2d4c", "#1d5680", "#2f86ad", "#53b4cf", "#8fdbe6", "#c4f3f4", "#ecfffd"],
    "greed": ["#4e1d06", "#8a3c0c", "#c97316", "#f0ad2a", "#ffda62", "#ffe68c", "#fff6c8"],
}
WAX = {
    "soul": ["#0b1428", "#132a4a", "#1c406c", "#285a8e", "#3d7ab0", "#6aa6d4"],          # blue-black sealing wax
    "greed": ["#2c0610", "#4e0c18", "#741424", "#9a1e2c", "#c03a36", "#e26a48"],         # crimson
    "cursed": ["#0e0814", "#1c1026", "#2c1a3a", "#40264f", "#583668", "#7a5288"],        # violet-black
}

# ======================================================================= the elixirs
# kind -> liquid ramp (None: empty), wax ramp (None: a bare cork), the seal's and the label's emblem
KINDS = {
    "elixir_bottle": {"name": "Elixir Bottle", "liquid": None, "wax": None, "emblem": None},
    "soul_elixir": {"name": "Soul Elixir", "liquid": "soul", "wax": "soul", "emblem": "flame"},
    "elixir_of_greed": {"name": "Elixir of Greed", "liquid": "greed", "wax": "greed", "emblem": "coin"},
    "cursed_elixir": {"name": "Cursed Elixir", "liquid": "greed", "wax": "cursed", "emblem": "glyph"},
}

# the seal: a round medallion of wax, 8 x 8 texels, lit from the top left (L lit rim, M, B body, D shade, K deep);
# the corners are cut away
SEAL = ["__LLMM__", "_LMBBBD_", "LMBBBBBD", "LBBBBBBD", "MBBBBBBD", "MBBBBBDK", "_DBBBDK_", "__DDKK__"]
# the emblem pressed into its middle, 4 x 4 (e the groove, E its lit lip): soul flame, coin, cursed glyph
EMBLEM = {
    "flame": ["..E.", ".Ee.", "EeeE", ".ee."],
    "coin": [".EE.", "EeeD", "EeeD", ".DD."],
    "glyph": ["E..e", ".Ee.", ".ee.", "e..e"],
}

# heights, px: the glass tiers (bottom, top, width, corner cut), the liquid's floor and surface
GLASS = [("glass_low", 1.25, 2.0, 5.0, 1.5), ("glass_bowl", 2.0, 2.75, 6.5, 1.75), ("glass_mid", 2.75, 5.25, 7.5, 2.0),
         ("glass_shoulder", 5.25, 6.0, 6.5, 1.75), ("glass_up", 6.0, 6.75, 5.0, 1.5)]
NECK, LIP, CORK_TOP, WAX_TOP = 6.75, 9.25, 10.25, 10.75
LIQ_FLOOR, LIQ_TOP = 1.55, 4.8
BAND_Y = 3.1                       # the belly band (0.5 px), a little below the belly's middle
LABEL_Y = 4.575                    # the label above it
SQ2 = math.sqrt(2.0)


def cut_stamps(W, h, c, top=True, bottom=True):
    """Stamps that cut a W x h x W box's four vertical corners away by c (transparent texels), so four 45-degree
    cards can close it into an octagonal prism."""
    Wt, Ht, ct = round(W * 4), round(h * 4), round(c * 4)
    col = ["_" * ct] * Ht
    st = []
    for f in ("front", "back", "left", "right"):
        st += [{"face": f, "at": [0, 0], "art": col, "key": {}}, {"face": f, "at": [Wt - ct, 0], "art": col, "key": {}}]
    tl = ["_" * max(ct - r - 1, 0) + "." * (r + 1) for r in range(ct)]
    tr = [row[::-1] for row in tl]
    bl, br = tl[::-1], tr[::-1]
    for f, on in (("top", top), ("bottom", bottom)):
        if on:
            st += [{"face": f, "at": [0, 0], "art": tl, "key": {}}, {"face": f, "at": [Wt - ct, 0], "art": tr, "key": {}},
                   {"face": f, "at": [0, Wt - ct], "art": bl, "key": {}},
                   {"face": f, "at": [Wt - ct, Wt - ct], "art": br, "key": {}}]
    return st


def octo(R, id, parent, W, y0, y1, c, style, hide=(), at=None):
    """An octagonal prism W wide from y0 to y1: a box with its vertical corners cut away by c, closed by four cards
    turned 45 degrees (named <id>_c0..3, children of the box). `at`: the box's joint (default its centre)."""
    h = y1 - y0
    yc = (y0 + y1) / 2
    R.part(id, parent, [W, h, W], style, centre=(0, yc, 0), at=at, hide=list(hide),
           paint={"stamps": cut_stamps(W, h, c, "top" not in hide, "bottom" not in hide)})
    cols = math.ceil(c * SQ2 * 4 - 1e-6)
    art = ["#" * cols] * round(h * 4)
    m = W / 2 - c / 2
    for n, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
        yaw = math.degrees(math.atan2(sx, sz))
        R.card(f"{id}_c{n}", id, art, style, centre=(sx * m, yc, sz * m), plane="xy", rot=(0, yaw, 0))


def octo_ring(R, id, parent, W, c, h, t, y, style):
    """A gold ring round an octagonal prism (W, c): eight slabs t thick, their inner faces hidden."""
    flat, diag = W - 2 * c, math.ceil((c * SQ2 + 0.83 * t) * 4) / 4
    for n in range(8):
        yaw = 45 * n
        a = math.radians(yaw)
        if n % 2 == 0:
            r = W / 2 + t / 2
            L = flat
        else:
            r = (W - c) / SQ2 + t / 2
            L = diag
        R.part(f"{id}_{n}", parent, [L, h, t], style, centre=(r * math.sin(a), y, r * math.cos(a)), rot=(0, yaw, 0),
               hide=["back"])


def ring(R, id, parent, outer, h, t, y, style, hide=()):
    """A square ring of four slabs (outer width `outer`, height h, wall t) centred at height y, so the glass inside
    shows through. The slabs' inner faces and the ends where they meet are hidden."""
    part = R.part
    o = outer / 2 - t / 2
    part(f"{id}_f", parent, [outer, h, t], style, centre=(0, y, o), hide=["back", *hide])
    part(f"{id}_b", parent, [outer, h, t], style, centre=(0, y, -o), hide=["front", *hide])
    part(f"{id}_l", parent, [t, h, outer - 2 * t], style, centre=(o, y, 0), hide=["right", "front", "back", *hide])
    part(f"{id}_r", parent, [t, h, outer - 2 * t], style, centre=(-o, y, 0), hide=["left", "front", "back", *hide])


def flask(kind):
    k = KINDS[kind]
    R = Rig(density=4, bone_style="gold")
    part, bone, card = R.part, R.bone, R.card
    full = k["liquid"] is not None

    bone("flask", None, at=(0, 0, 0))
    # ------------------------------------------------------------------ the gold foot: a base and a cup the glass sits
    # in (its top is the flask's floor, seen through the glass)
    octo(R, "foot_base", "flask", 5.0, 0.0, 0.5, 1.5, "gold_dark")
    octo(R, "foot", "flask", 4.0, 0.5, 1.5, 1.25, "gold", hide=["bottom"])
    # ------------------------------------------------------------------ the glass: an onion of octagonal tiers (each
    # internal floor drawn once), the neck
    for n, (gid, y0, y1, W, c) in enumerate(GLASS):
        hide = []
        if n + 1 < len(GLASS) and GLASS[n + 1][3] > W:
            hide.append("top")                   # the wider tier above draws the floor between them
        if n > 0 and GLASS[n - 1][3] >= W:
            hide.append("bottom")
        octo(R, gid, "flask", W, y0, y1, c, "glass_belly" if gid == "glass_mid" else "glass", hide=hide)
    part("glass_neck", "flask", [2.25, LIP - NECK, 2.25], "glass_neck", centre=(0, (NECK + LIP) / 2, 0),
         hide=["bottom", "top"])
    # ------------------------------------------------------------------ gold: the belly band and its soul gems, the
    # collar, two turns of wire round the neck, the lip
    octo_ring(R, "band", "flask", 7.5, 2.0, 0.5, 0.25, BAND_Y, "gold_band")
    gem = "gem" if full else "gem_dull"
    for s, side in ((1, "f"), (-1, "b")):
        part(f"bezel_{side}", "flask", [1.5, 1.5, 0.5], "gold_bezel", centre=(0, BAND_Y, s * 4.25), rot=(0, 0, 45),
             hide=["back" if s > 0 else "front"])
        part(f"gem_{side}", f"bezel_{side}", [1.0, 1.0, 0.5], gem + "_cut", centre=(0, BAND_Y, s * 4.5),
             rot=(0, 0, 45))
    ring(R, "collar", "flask", 3.25, 0.75, 0.5, NECK + 0.375, "gold", hide=["bottom"])
    ring(R, "wire", "flask", 2.75, 0.25, 0.25, 8.0, "wire")
    part("lip", "flask", [2.75, 0.5, 2.75], "gold", centre=(0, LIP + 0.25, 0))
    # ------------------------------------------------------------------ the stopper: a cork, the wax seal over it
    # running down over the lip, the gold cap and its soul-gem finial
    part("cork", "flask", [1.75, CORK_TOP - LIP + 0.25, 1.75], "cork", centre=(0, (LIP - 0.25 + CORK_TOP) / 2, 0),
         hide=["top"])
    if k["wax"]:
        part("wax", "flask", [2.5, WAX_TOP - CORK_TOP, 2.5], "wax", centre=(0, (CORK_TOP + WAX_TOP) / 2, 0))
        for n, (plane, rel, rot) in enumerate((("xy", (0, 0, 1.4), 0), ("xy", (0, 0, -1.4), 180),
                                               ("yz", (1.4, 0, 0), 0), ("yz", (-1.4, 0, 0), 180))):
            art = drips(10, 5, 31 + n, fill=0.65, root="g", body="d", bulb="b", glint="h")
            card(f"wax_drip_{n}", "wax", art, "wax_drip", at=(rel[0], CORK_TOP + 0.05, rel[2]), offset=(0, -0.625, 0),
                 plane=plane, rot=(0, rot, 0))
        cap_parent = "wax"
    else:
        cap_parent = "cork"
    cap_y0 = WAX_TOP if k["wax"] else CORK_TOP
    part("cap", cap_parent, [2.75, 0.75, 2.75], "gold", centre=(0, cap_y0 + 0.375, 0))
    part("cap_top", "cap", [1.75, 0.5, 1.75], "gold_dark", centre=(0, cap_y0 + 1.0, 0), hide=["bottom"])
    part("finial", "cap_top", [1.0, 1.0, 1.0], gem, centre=(0, cap_y0 + 1.95, 0), rot=(45, 0, 35.264))
    # ------------------------------------------------------------------ the label on the belly and its wax seal
    part("label", "flask", [2.5, 1.25, 0.25], "label" if k["emblem"] else "label_blank",
         centre=(-0.5, LABEL_Y, 3.875), hide=["back"])
    if k["wax"]:
        part("seal", "label", [2.0, 2.0, 0.5], "seal", centre=(1.0, LABEL_Y, 4.125), rot=(0, 0, -10),
             hide=["back"])
    # ------------------------------------------------------------------ the liquid, in octagonal tiers inside the
    # glass's (their floors stop short of the glass's, so no two faces lie in one plane)
    if full:
        bone("liquid", "flask", at=(0, LIQ_FLOOR, 0))
        octo(R, "liquid_low", "liquid", 4.5, LIQ_FLOOR, 2.05, 1.25, "liquid_deep", hide=["top"])
        octo(R, "liquid_bowl", "liquid", 6.0, 2.05, 2.8, 1.5, "liquid_deep", hide=["top"])
        octo(R, "liquid_mid", "liquid", 7.0, 2.8, LIQ_TOP, 1.75, "liquid")
        for n, (x, z) in enumerate(BUBBLES):
            part(f"bubble_{n}", "liquid_mid", [0.5, 0.5, 0.5], "bubble", centre=(x, 3.05, z))
    return R, k


BUBBLES = [(-1.75, 1.25), (1.5, -0.75), (0.5, 2.0), (-0.75, -2.0)]


# ======================================================================= the motifs
def motifs(R, kind):
    part, bone, card = R.part, R.bone, R.card
    if kind == "soul_elixir":
        # a little soul drifting in the belly: head up, its tail curling below; two cards crossed so it reads from
        # every side; three soul motes rising round it
        bone("soul", "liquid_mid", at=(0.4, 3.8, 0.4))
        for n, rot in enumerate((0, 90)):
            card(f"soul_wisp_{n}", "soul", WISP_C, "wisp", at=(0.4, 3.8, 0.4), plane="xy", rot=(0, rot, 0))
        for n, (x, z) in enumerate([(-2.2, -1.0), (2.0, 1.6), (-0.6, -2.4)]):
            card(f"mote_{n}", "liquid_mid", ["m"], "mote", centre=(x, 3.4, z), plane="xy", rot=(0, 30 * n, 0))
    elif kind == "elixir_of_greed":
        # two gold coins sunk to the bottom, tipped against the wall
        part("coin", "liquid", [1.75, 0.25, 1.75], "coin", centre=(-1.0, 1.75, 0.75), rot=(-18, 30, 12))
        part("coin_b", "liquid", [1.25, 0.25, 1.25], "coin", centre=(1.2, 1.65, -0.9), rot=(8, -20, -10))
    elif kind == "cursed_elixir":
        # the soul vein: a ribbon of soul blue winding up through the gold (short streaks round a helix, each one
        # tangent to it and tipped along its climb); the clip turns it slowly
        bone("vein", "liquid", at=(0, LIQ_FLOOR, 0))
        for n in range(7):
            th = math.radians(52 * n)
            y = LIQ_FLOOR + 0.45 + 0.44 * n
            card(f"vein_{n}", "vein", VEIN, "vein", at=(1.15 * math.sin(th), y, 1.15 * math.cos(th)), plane="xy",
                 rot=(0, 52 * n, 18))


# a streak of the soul vein (bright core w/W, body E, dark edge e): 2 x 0.75 px
VEIN = ["..eEEe..", "eEwWWwEe", "..eEEe.."]
# a cut soul gem's face, 4 x 4 (seen turned 45 degrees, a diamond): the lit table, darker facets round it
GEM_FACETS = ["WwEu", "wEEt", "EEut", "uttT"]
# the label, 10 x 5 texels: aged paper (a lit top edge, a shaded bottom one) with two lines of cursed script; the
# seal covers its right end
LABEL = ["aaaaaaaaaa", "bkkbkkkbkb", "bbbbbbbbbb", "bkbkkbkkbb", "cccccccccc"]
LABEL_BLANK = ["aaaaaaaaaa", "bbbbbbbbbb", "bbbbbbbbbb", "bbbbbbbbbb", "cccccccccc"]


# ======================================================================= paint
def styles_for(kind):
    k = KINDS[kind]
    liq = k["liquid"]
    RIM = {"light_shift": 1.4, "dark_shift": -1.2, "outline": "dark"}
    GLOSS = {"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0, "density": 0.5,
             "shift": 1.8}
    st = {
        "gold": {"ramp": "gold", "tone": 4.4, "brush": {"off": True}, "rim": RIM, "layers": [GLOSS]},
        "gold_dark": {"ramp": "gold", "tone": 3.4, "brush": {"off": True}, "rim": RIM},
        # the band: a groove round its middle, lit lips above and below it
        "gold_band": {"ramp": "gold", "tone": 4.6, "brush": {"off": True}, "rim": RIM,
                      "layers": [{"id": "groove", "op": "band", "axis": "y", "from": -0.2, "to": 0.2, "shift": -1.6,
                                  "faces": ["sides"]}, GLOSS]},
        "gold_bezel": {"ramp": "gold", "tone": 5.0, "brush": {"off": True}, "rim": RIM},
        "wire": {"ramp": "gold", "tone": 5.2, "brush": {"off": True}, "rim": {"light_shift": 1.2, "dark_shift": -1.0},
                 "layers": [{"id": "twist", "op": "stripes", "axis": [1, 1, 1], "period": 0.5, "width": 0.4,
                             "shift": -1.2}]},
        "gem": {"ramp": "soul", "tone": 4.2, "light": 0.6, "brush": {"off": True},
                "rim": {"light_shift": 2.0, "dark_shift": -1.4, "outline": "dark"},
                "layers": [{"id": "spark", "op": "gloss", "post": True, "density": 1.0, "shift": 2.5}]},
        "gem_dull": {"ramp": "dull", "tone": 3.0, "light": 1.2, "brush": {"off": True},
                     "rim": {"light_shift": 1.6, "dark_shift": -1.0, "outline": "dark"}},
        # the band's gems, cut: a table facet lit at the top left, darker facets round it
        "gem_cut": {"ramp": "soul", "tone": 4.0, "light": 0.4, "brush": {"off": True},
                    "stamps": [{"faces": ["front", "back"], "at": [0, 0], "art": GEM_FACETS,
                                "key": {"W": "soul:7", "w": "soul:6", "E": "soul:5", "u": "soul:4", "t": "soul:3",
                                        "T": "soul:2"}}]},
        "gem_dull_cut": {"ramp": "dull", "tone": 3.0, "light": 0.4, "brush": {"off": True},
                         "stamps": [{"faces": ["front", "back"], "at": [0, 0], "art": GEM_FACETS,
                                     "key": {"W": "dull:5", "w": "dull:5", "E": "dull:4", "u": "dull:3", "t": "dull:2",
                                             "T": "dull:1"}}]},
        # glass: pale, lit from the top left, a long sheen down the left of the front and the right of the side
        # faces, a frosted lip at the top of each piece
        "glass": {"ramp": "glass", "tone": 2.6, "light": 0.5, "brush": {"off": True}, "dither": 0.0,
                  "rim": {"light_shift": 1.8, "dark": 0},
                  "layers": [{"id": "sheen", "op": "band", "axis": "x", "from": -0.8, "to": -0.55, "ramp": "glass",
                              "tone": 5, "faces": ["front", "back"]},
                             {"id": "sheen_s", "op": "band", "axis": "z", "from": 0.55, "to": 0.8, "ramp": "glass",
                              "tone": 4.6, "faces": ["left", "right"]}]},
        "glass_belly": {"ramp": "glass", "tone": 2.6, "light": 0.5, "brush": {"off": True}, "dither": 0.0,
                        "rim": {"light_shift": 1.8, "dark": 0},
                        "layers": [{"id": "sheen", "op": "band", "axis": "x", "from": -0.82, "to": -0.62,
                                    "ramp": "glass", "tone": 5, "faces": ["front", "back"]},
                                   {"id": "sheen2", "op": "band", "axis": "x", "from": -0.5, "to": -0.42,
                                    "ramp": "glass", "tone": 4.2, "faces": ["front", "back"]},
                                   {"id": "sheen_s", "op": "band", "axis": "z", "from": 0.6, "to": 0.82,
                                    "ramp": "glass", "tone": 4.6, "faces": ["left", "right"]},
                                   {"id": "rim_top", "op": "band", "axis": "y", "from": 0.75, "to": 1.01,
                                    "ramp": "glass", "tone": 4.0, "faces": ["sides"]},
                                   {"id": "ring_top", "op": "rect", "rect": [0.18, 0.18, 0.82, 0.82], "ramp": "glass",
                                    "tone": 1.6, "faces": ["top", "bottom"]}]},
        "glass_neck": {"ramp": "glass", "tone": 2.8, "light": 0.5, "brush": {"off": True}, "dither": 0.0,
                       "rim": {"light_shift": 1.8, "dark": 0},
                       "layers": [{"id": "sheen", "op": "band", "axis": "x", "from": -0.7, "to": -0.3,
                                   "ramp": "glass", "tone": 5, "faces": ["front", "back"]}]},
        "cork": {"ramp": "cork", "tone": 3.2, "brush": {"off": True}, "rim": RIM,
                 "layers": [{"id": "pores", "op": "spots", "count": 10, "radius": [0.12, 0.2], "shift": -1.2},
                            {"id": "grain", "op": "stripes", "axis": "y", "period": 0.75, "width": 0.25,
                             "shift": 0.6, "faces": ["sides"]}]},
        "label": {"ramp": "paper", "tone": 3.8, "brush": {"off": True},
                  "rim": {"light_shift": 1.0, "dark_shift": -1.2},
                  "stamps": [{"face": "front", "at": [0, 0], "art": LABEL,
                              "key": {"a": "paper:5", "b": "paper:4", "c": "paper:2", "k": "ink:1"}}]},
        "label_blank": {"ramp": "paper", "tone": 4.0, "brush": {"off": True},
                        "rim": {"light_shift": 1.0, "dark_shift": -1.2},
                        "stamps": [{"face": "front", "at": [0, 0], "art": LABEL_BLANK,
                                    "key": {"a": "paper:5", "b": "paper:4", "c": "paper:2"}}]},
    }
    if k["wax"]:
        wax = "wax"
        st["wax"] = {"ramp": wax, "tone": 3.0, "light": 1.1, "brush": {"off": True},
                     "rim": {"light_shift": 1.6, "dark_shift": -1.0, "outline": "dark"},
                     "layers": [{"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2,
                                 "density": 0.6, "shift": 1.8}]}
        st["wax_drip"] = {"ramp": wax, "tone": 3, "brush": {"off": True},
                          "art_key": {"g": "wax:3", "d": "wax:2", "b": "wax:1", "h": "wax:4"}}
        # the medallion: a round seal of wax with the elixir's emblem pressed into it
        key = {"L": "wax:5", "M": "wax:4", "B": "wax:3", "D": "wax:2", "K": "wax:1", "e": "wax:1", "E": "wax:5"}
        st["seal"] = {"ramp": wax, "tone": 3.0, "light": 0.6, "brush": {"off": True},
                      "rim": {"light_shift": 1.0, "dark_shift": -1.0},
                      "stamps": [{"face": "front", "at": [0, 0], "art": SEAL, "key": key},
                                 {"face": "front", "at": [2, 2], "art": EMBLEM[k["emblem"]], "key": key}]}
    if liq:
        # the liquid: deep at the bottom, a bright skin on top with a meniscus round the walls
        st["liquid"] = {"ramp": "liquid", "tone": 3.0, "light": 0.3, "brush": {"off": True},
                        "rim": {"light": 0, "dark": 0},
                        "layers": [{"id": "deep", "op": "gradient", "axis": "y", "amount": 1.4},
                                   {"id": "skin", "op": "band", "axis": "y", "from": 0.7, "to": 1.01,
                                    "ramp": "liquid", "tone": 4.2, "faces": ["sides"]},
                                   {"id": "swirl", "op": "stripes", "axis": [1, 0.7, 0.3], "period": 2.0,
                                    "width": 0.2, "shift": 0.6, "faces": ["sides"]},
                                   {"id": "surface", "op": "fill", "ramp": "liquid", "tone": 4.3, "faces": ["top"]},
                                   {"id": "meniscus", "op": "rect", "rect": [0.12, 0.12, 0.88, 0.88],
                                    "ramp": "liquid", "tone": 3.5, "faces": ["top"]},
                                   {"id": "foam", "op": "spots", "count": 4, "radius": [0.25, 0.45], "ramp": "liquid",
                                    "tone": 5.5, "faces": ["top"], "seed": 5}]}
        st["liquid_deep"] = {"ramp": "liquid", "tone": 2.0, "light": 0.3, "brush": {"off": True},
                             "rim": {"light": 0, "dark": 0}}
        st["bubble"] = {"ramp": "liquid", "tone": 6.0, "light": 0.2, "brush": {"off": True},
                        "rim": {"light": 0, "dark": 0}}
    if kind == "soul_elixir":
        st["wisp"] = {"ramp": "soul", "tone": 6, "brush": {"off": True},
                      "art_key": {"W": "soul:7", "w": "soul:6", "E": "soul:5", "e": "soul:4"}}
        st["mote"] = {"ramp": "soul", "tone": 6, "brush": {"off": True}, "art_key": {"m": "soul:6"}}
    if kind == "elixir_of_greed":
        st["coin"] = {"ramp": "gold", "tone": 5.0, "brush": {"off": True},
                      "rim": {"light_shift": 1.6, "dark_shift": -1.4, "outline": "dark"},
                      "layers": [{"id": "face", "op": "rect", "rect": [0.3, 0.3, 0.7, 0.7], "shift": 1.2,
                                  "faces": ["top"]}]}
    if kind == "cursed_elixir":
        st["vein"] = {"ramp": "soul", "tone": 5, "brush": {"off": True},
                      "art_key": {"W": "soul:7", "w": "soul:6", "E": "soul:5", "e": "soul:3"}}
    return st


# ======================================================================= clips
def bubble_track(name, length, t0, rise, height, wobble=0.4):
    """One bubble, looping: it swells on the floor at t0, rises `height` px over `rise` s (speeding up), pops at the
    surface, then waits (shrunk to nothing) until its next turn. Keys wrap round the clip's end."""
    rel_p = [(0.0, [0, 0, 0], None), (rise * 0.5, [wobble, height * 0.38, 0], "in"),
             (rise, [-wobble * 0.5, height, 0], "in"), (rise + 0.02, [0, 0, 0], "step")]
    rel_s = [(0.0, [-1, -1, -1], None), (0.1, [0, 0, 0], "out"), (rise - 0.06, [0.3, 0.3, 0.3], None),
             (rise, [-1, -1, -1], "in")]
    out = []
    for ch, rel in (("position", rel_p), ("scale", rel_s)):
        ks = []
        for t, v, e in rel:
            k = [round((t0 + t) % length, 4), v]
            if e:
                k.append(e)
            ks.append(k)
        out.append({"part": name, "channel": ch, "keys": sorted(ks, key=lambda k: k[0]), "ease": "ease"})
    return out


def clips(kind):
    L = 3.0
    full = KINDS[kind]["liquid"] is not None
    tr = []
    if full:
        # the belly's liquid rocks a little, the two axes out of step, so the surface rolls round the flask
        tr += [osc("liquid_mid", "x", 2.5, 2, 0.0), osc("liquid_mid", "z", 2.0, 1, 0.3),
               osc("liquid_mid", None, [0.0, 0.03, 0.0], 3, 0.1, ch="scale")]
        rise = 2.0 if kind == "elixir_of_greed" else 1.3       # molten gold: slow fat bubbles
        h = LIQ_TOP - 3.05 - 0.4
        starts = [0.0, 0.8, 1.6, 2.3]
        for n in range(len(BUBBLES)):
            if kind == "elixir_of_greed" and n % 2:
                tr.append({"part": f"bubble_{n}", "channel": "scale", "keys": [[0, [-1, -1, -1]], [L, [-1, -1, -1]]]})
                continue
            tr += bubble_track(f"bubble_{n}", L, starts[n], rise, h, wobble=0.4 if n % 2 else -0.4)
    if kind == "soul_elixir":
        # the soul drifts: bobs up and down, sways, turns to look round
        tr += [osc("soul", None, [0.25, 0.2, 0.2], 1, 0.0, ch="position"), osc("soul", "z", 8, 1, 0.25),
               keys("soul", "y", [[0, -25], [1.5, 25], [3.0, -25]]),
               osc("mote_0", None, [0, 0.6, 0], 1, 0.0, ch="position"),
               osc("mote_1", None, [0, 0.6, 0], 1, 0.35, ch="position"),
               osc("mote_2", None, [0, 0.6, 0], 1, 0.7, ch="position")]
    if kind == "elixir_of_greed":
        tr += [osc("coin", "y", 6, 1, 0.0), osc("coin_b", "y", -5, 1, 0.5)]
    if kind == "cursed_elixir":
        tr += [spin("vein", L, 1.0)]
    return {"idle": {"length": L, "loop": True, "tracks": tr}}


def build(kind):
    R, k = flask(kind)
    motifs(R, kind)
    ramps = dict(BASE_RAMPS)
    if k["liquid"]:
        ramps["liquid"] = LIQUIDS[k["liquid"]]
    if k["wax"]:
        ramps["wax"] = WAX[k["wax"]]
    glow = []
    if k["liquid"]:
        # (the liquid itself is drawn emissive by the renderer; these glow on top of it)
        glow = [p["id"] for p in R.P if p["id"].startswith(("gem", "finial", "soul", "mote",
                                                             "vein"))]
    alpha = {p["id"]: 0.35 for p in R.P if p["id"].startswith("glass")}
    if k["liquid"]:
        alpha.update({p["id"]: 0.82 for p in R.P if p["id"].startswith(("liquid", "bubble"))})
    return {
        "name": k["name"],
        "description": f"The Winterworks {k['name']} in 3D: the first version's round-bellied flask (a gold foot, a "
                       "gold belly band set with soul gems, a gold collar, a gold cap with a soul-gem finial) with a "
                       "cork, a wax seal, gold wire and a parchment label; glowing liquid that sloshes and bubbles. "
                       "Minecraft pixel units, density 4.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": 4,
        "budget": {"tris": 700, "colors": 64},
        "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
        "minecraft": {"fps": 20, "alpha_parts": alpha, "glow_parts": glow},
        "render": {"background": "#22191f", "hero": [-30, 18], "shadow": 0.4},
        "palette": {"ramps": ramps},
        "styles": styles_for(kind),
        "parts": R.P,
        "animations": clips(kind),
    }


if __name__ == "__main__":
    for kind in KINDS:
        dump(build(kind), os.path.join(ROOT, "examples", kind + ".json"))
