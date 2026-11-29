#!/usr/bin/env python3
"""The Locomotive Engineer's clothes (Winterworks villager profession): 64 x 64 villager overlay textures.

    python examples/src/winterworks_engineer_art.py                      # write the textures into the mod
    python examples/src/winterworks_engineer_art.py --preview DIR        # also write preview renders
    python examples/src/winterworks_engineer_art.py --preview DIR --base villager.png --types DIR

Our own pixel art, drawn face by face onto the vanilla villager box-UV layout (VillagerModel: head, hat, hat rim,
nose, body, jacket, arms, legs). The engineer wears a soft railway cap with a short visor and brass-rimmed goggles on
its band, a red neckerchief knotted at the throat, bib overalls over a work shirt, leather gauntlets and boots, and
soot on his cheeks, sleeves and knees. One overlay per vanilla biome type, each dressed for its climate:

  plains   blue-and-white hickory-stripe cap and overalls          snow     fur-trimmed cap, thick teal coat, fur collar
  desert   sand linen cap with a sun flap, light khaki overalls    taiga    brown leather cap, dark green wool coat
  savanna  rust canvas cap and overalls                            jungle   olive cap, rolled sleeves, olive overalls
  swamp    oilcloth cap and coat in mossy browns

plus the zombie-villager version (same clothes, torn and grimy, on the zombie's arm layout) and the engineer's own
level badges (a pin on the overalls: a stone, iron, copper, gold and diamond locomotive wheel). Light comes from the top
left; every face is shaded on its own (lit top rows and edges, darker undersides), with no noise and no blur.

Paths (assets/winterworks/textures/entity/...): villager/profession/locomotive_engineer.png (+ .mcmeta, the plains
look: the default for modded biome types), villager/profession/locomotive_engineer/<type>.png,
zombie_villager/profession/locomotive_engineer.png, villager/profession_level/locomotive_engineer_<1..5>.png.
client/express/EngineerClothes picks the per-type texture and the badges.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "mods" / "winterworks" / "src" / "main" / "resources" / "assets" / "winterworks" / "textures" / "entity"


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def ramp(*hs):
    return [hexc(h) for h in hs]


# ------------------------------------------------------------------------------------------------ palette
R = {
    # hickory stripe: navy cloth and its off-white stripe
    "navy": ramp("#151a2a", "#1e2640", "#2a3556", "#37456b", "#4a5b84", "#6576a0"),
    "stripe": ramp("#7f8494", "#9fa3ae", "#bfc1c6", "#d8d8d6", "#ecebe6"),
    "denim": ramp("#1a2232", "#243049", "#2f3e5e", "#3c4f74", "#4f6489", "#6a7fa2"),
    "shirt": ramp("#3e3a3a", "#57504c", "#6f6660", "#877d74", "#a0968a"),
    "scarf": ramp("#3e0b0e", "#5e1216", "#831a1d", "#a82522", "#c8382c", "#e2573f"),
    "leather": ramp("#1f130c", "#2f1d12", "#432a19", "#5a3922", "#734b2e", "#8d613d"),
    "brass": ramp("#3b2a0e", "#6a4c16", "#9a7322", "#c39a35", "#e2c15a", "#f6e39a"),
    "glass": ramp("#0c1f24", "#173a42", "#22616a", "#3f9aa0", "#8fd8d4", "#e6fbf6"),
    "soot": ramp("#141212", "#1e1b1a", "#2a2624", "#383230"),
    "skin_soot": ramp("#5e4436", "#73533f", "#8a644d"),
    "iron": ramp("#2a2b2e", "#46484c", "#686a6e", "#8e9094", "#b7b9bb", "#dfe0e0"),
    "gold": ramp("#4a2c08", "#7d4f0f", "#b07a19", "#dba829", "#f4d54a", "#fff3a6"),
    "copper": ramp("#3a1a10", "#6a3220", "#9c5132", "#c4724a", "#e09a6e", "#f2c3a0"),
    "stone": ramp("#2c2c2c", "#454545", "#5f5f5f", "#7b7b7b", "#989898", "#b5b5b5"),
    "diamond": ramp("#0b3b3c", "#16706e", "#24a7a0", "#4fd8cc", "#a6f4ec", "#effffd"),
    "emerald": ramp("#05341a", "#0a5c2c", "#13863f", "#22b155", "#5fd685", "#bdf5cd"),
    # biome looks
    "sand": ramp("#4a3e2a", "#6e5c3e", "#927b55", "#b39b70", "#cdb88c", "#e3d3ac"),
    "khaki": ramp("#3a3522", "#544d33", "#6e6645", "#8a8159", "#a59c72", "#c1b88f"),
    "rust": ramp("#3a1a0e", "#5a2a14", "#7c3d1c", "#9c5327", "#b96d38", "#d18c52"),
    "teal": ramp("#0e2226", "#163338", "#20474d", "#2c5d63", "#3c757a", "#55908f"),
    "fur": ramp("#7f7a72", "#9d978d", "#bab4a9", "#d4cfc4", "#e9e5dc", "#f8f6f0"),
    "brown": ramp("#22150d", "#331f13", "#47301d", "#5d4029", "#765337", "#90694a"),
    "pine": ramp("#141f17", "#1d2c21", "#283b2c", "#344c38", "#425e46", "#557357"),
    "olive": ramp("#23270f", "#343a17", "#474f21", "#5c652d", "#737d3b", "#8f984f"),
    "moss": ramp("#1e1f13", "#2b2d1a", "#3a3d23", "#4b4f2d", "#5f6339", "#777b4a"),
    "oil": ramp("#211a10", "#2f2516", "#41341f", "#54442a", "#6a5736", "#826c45"),
}

# per biome type: cap cloth (+ stripe or not), overalls/coat cloth, sleeves, and extras
LOOKS = {
    "plains": dict(cap="navy", cap_stripe="stripe", coat="navy", coat_stripe="stripe", sleeve="shirt", bib=True),
    "desert": dict(cap="sand", cap_stripe=None, coat="khaki", coat_stripe=None, sleeve="sand", bib=True, flap=True),
    "savanna": dict(cap="rust", cap_stripe=None, coat="rust", coat_stripe=None, sleeve="shirt", bib=True),
    "snow": dict(cap="teal", cap_stripe=None, coat="teal", coat_stripe=None, sleeve="teal", bib=False, fur=True),
    "taiga": dict(cap="brown", cap_stripe=None, coat="pine", coat_stripe=None, sleeve="pine", bib=False),
    "jungle": dict(cap="olive", cap_stripe=None, coat="olive", coat_stripe=None, sleeve="shirt", bib=True, rolled=True),
    "swamp": dict(cap="oil", cap_stripe=None, coat="moss", coat_stripe=None, sleeve="oil", bib=False),
}


# ------------------------------------------------------------------------------------------------ box UV
def faces(u, v, w, h, d):
    """Vanilla box UV: name -> (x0, y0, width, height). right = the wearer's right side (model -X)."""
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h),
            "front": (u + d, v + d, w, h), "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}


HEAD = faces(0, 0, 8, 10, 8)
HAT = faces(32, 0, 8, 10, 8)
RIM = faces(30, 47, 16, 16, 1)
NOSE = faces(24, 0, 2, 4, 2)
BODY = faces(16, 20, 8, 12, 6)
JACKET = faces(0, 38, 8, 20, 6)
ARM = faces(44, 22, 4, 8, 4)          # villager: both upper arms share this
CROSS = faces(40, 38, 8, 4, 4)        # villager: the crossed forearms
ZARM = faces(44, 38, 4, 12, 4)        # zombie villager: both arms
LEG = faces(0, 22, 4, 12, 4)


class Canvas:
    def __init__(self):
        self.im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        self.px = self.im.load()

    def put(self, x, y, c):
        if 0 <= x < 64 and 0 <= y < 64 and c is not None:
            self.px[x, y] = c

    def get(self, x, y):
        return self.px[x, y]

    def clear(self, x, y):
        self.px[x, y] = (0, 0, 0, 0)


def tone(name, t):
    r = R[name]
    return r[max(0, min(len(r) - 1, int(round(t))))]


# side brightness (light from the top left as seen from the front): wearer's right side faces the viewer's left
SIDE = {"top": 1.0, "front": 0.0, "right": 0.4, "left": -0.8, "back": -1.0, "bottom": -1.8}


def shade(face, fx, fy, w, h, base):
    """Tone of texel (fx, fy) on a face of a cloth-like part: lit top edge, shaded bottom, darker away from the light."""
    t = base + SIDE[face]
    if face in ("front", "right", "left", "back"):
        if fy == 0:
            t += 0.8
        t -= 1.2 * (fy / max(1, h - 1)) ** 1.6
        if face == "front" and fx == w - 1:
            t -= 0.6
        if face == "front" and fx == 0:
            t += 0.3
    return t


def cloth(c: Canvas, box, which, mat, base, stripe=None, rows=None, cols=None, period=3, skip=()):
    """Fill faces of a box with cloth: shaded material, optional 1-px vertical stripes every `period` texels."""
    for f in which:
        if f in skip:
            continue
        x0, y0, w, h = box[f]
        for fy in range(h):
            if rows and not (rows[0] <= fy < rows[1]):
                continue
            for fx in range(w):
                if cols and not (cols[0] <= fx < cols[1]):
                    continue
                t = shade(f, fx, fy, w, h, base)
                col = tone(mat, t)
                if stripe and f != "top" and f != "bottom" and fx % period == 1:
                    col = tone(stripe, t - 0.6)
                if stripe and f == "top" and fx % period == 1:
                    col = tone(stripe, t - 0.8)
                c.put(x0 + fx, y0 + fy, col)


def smudge(c: Canvas, box, face, at, art):
    """Soot: darkens what is already painted (s = a little, S = more), so it stays in the cloth's own hue."""
    x0, y0, w, h = box[face]
    for j, row in enumerate(art):
        for i, ch in enumerate(row):
            if ch not in "sS":
                continue
            x, y = x0 + at[0] + i, y0 + at[1] + j
            p = c.get(x, y)
            if p[3] == 0:
                continue
            k = 0.72 if ch == "s" else 0.52
            c.put(x, y, (int(p[0] * k), int(p[1] * k * 0.97), int(p[2] * k * 0.95), 255))


def stamp(c: Canvas, box, face, at, art, key):
    x0, y0, w, h = box[face]
    for j, row in enumerate(art):
        for i, ch in enumerate(row):
            if ch in ". ":
                continue
            if ch == "_":
                c.clear(x0 + at[0] + i, y0 + at[1] + j)
                continue
            c.put(x0 + at[0] + i, y0 + at[1] + j, key[ch])


# ------------------------------------------------------------------------------------------------ the outfit
def cap(c: Canvas, look):
    """Soft railway cap on the hat layer (top 4 rows of the head), goggles on its band, the visor on the hat rim."""
    mat, st = look["cap"], look["cap_stripe"]
    cloth(c, HAT, ["front", "right", "left", "back"], mat, 3.2, stripe=st, rows=(0, 4), period=2)
    # the crown: a soft pleated top with a cloth button
    x0, y0, w, h = HAT["top"]
    for fy in range(h):
        for fx in range(w):
            t = 4.0 - 0.15 * fy + (0.3 if fx < 2 else 0) - (0.4 if fx > 5 else 0)
            col = tone(mat, t)
            if st and fx % 2 == 1:
                col = tone(st, t - 0.8)
            c.put(x0 + fx, y0 + fy, col)
    c.put(x0 + 3, y0 + 3, tone(mat, 1.5))
    c.put(x0 + 4, y0 + 3, tone(mat, 2.0))
    c.put(x0 + 3, y0 + 4, tone(mat, 2.2))
    c.put(x0 + 4, y0 + 4, tone(mat, 1.2))
    # the band: a dark leather strap all round row 3, the goggles' strap on rows 1-2 at the sides and back
    for f in ("front", "right", "left", "back"):
        x0, y0, w, h = HAT[f]
        for fx in range(w):
            c.put(x0 + fx, y0 + 3, tone("leather", 2.2 + SIDE[f] - (0.5 if fx == w - 1 else 0)))
        if f != "front":
            for fx in range(w):
                c.put(x0 + fx, y0 + 1, tone("leather", 1.8 + SIDE[f]))
                c.put(x0 + fx, y0 + 2, tone("leather", 1.0 + SIDE[f]))
    # the goggles on the front of the cap: two round lenses in brass rims
    gk = {"o": tone("brass", 2), "O": tone("brass", 4), "h": tone("brass", 5), "g": tone("glass", 2),
          "G": tone("glass", 4), "w": tone("glass", 5), "d": tone("glass", 1), "s": tone("leather", 2),
          "S": tone("leather", 3)}
    stamp(c, HAT, "front", (0, 1), ["OwGOhwGO", "ogdoOgdo"], gk)
    # the buckle at the back
    stamp(c, HAT, "back", (3, 1), ["hO", "oo"], gk)
    if look.get("fur"):   # a fur band round the cap instead of the leather one
        for f in ("front", "right", "left", "back"):
            x0, y0, w, h = HAT[f]
            for fx in range(w):
                c.put(x0 + fx, y0 + 3, tone("fur", 3.4 + SIDE[f] + (0.6 if fx % 3 == 0 else 0)))
                c.put(x0 + fx, y0 + 4, tone("fur", 2.2 + SIDE[f] - (0.6 if fx % 2 else 0)))
    if look.get("flap"):  # a linen sun flap hanging down over the neck
        for f, cols in (("back", (0, 8)), ("right", (0, 5)), ("left", (3, 8))):
            x0, y0, w, h = HAT[f]
            for fy in range(4, 8):
                for fx in range(*cols):
                    if fy == 7 and fx % 2:
                        continue
                    c.put(x0 + fx, y0 + fy, tone(mat, 3.0 + SIDE[f] - 0.4 * (fy - 4)))
    # the visor: a short stiff peak over the brow (rim rows 12-14 at the front; its underside is dark)
    x0, y0, w, h = RIM["front"]
    for fy, (a, b) in ((12, (4, 12)), (13, (4, 12)), (14, (5, 11))):
        for fx in range(a, b):
            t = 3.0 - 0.6 * (fy - 12) + (0.5 if fx < 6 else 0) - (0.4 if fx > 9 else 0)
            c.put(x0 + fx, y0 + fy, tone("leather" if mat == "navy" else mat, t))
    c.put(x0 + 5, y0 + 13, tone("leather" if mat == "navy" else mat, 4.4))   # a gloss on the peak
    x0, y0, w, h = RIM["back"]   # underside (mirrored in x)
    for fy, (a, b) in ((12, (4, 12)), (13, (4, 12)), (14, (5, 11))):
        for fx in range(a, b):
            c.put(x0 + 15 - fx, y0 + fy, tone("leather", 0.6))


def face_soot(c: Canvas):
    """Soot on the cheeks and a smear across the forehead under the cap (darkened skin, never over the eyes)."""
    k = {"a": tone("skin_soot", 0), "b": tone("skin_soot", 1), "c": tone("skin_soot", 2)}
    stamp(c, HEAD, "front", (0, 4), ["c......b", "........", "........", "bc....ab", "ab.....c"], k)
    stamp(c, HEAD, "right", (5, 7), ["cb.", ".ab"], k)
    stamp(c, HEAD, "left", (0, 7), [".bc", "ba."], k)
    stamp(c, NOSE, "front", (0, 3), ["bc"], k)


def scarf(c: Canvas, box, knot=True):
    """A red neckerchief round the top of the coat (rows 0-1 on every side, a ring on the shoulders), knotted at the
    throat with two short tails."""
    for f in ("front", "right", "left", "back"):
        x0, y0, w, h = box[f]
        for fx in range(w):
            c.put(x0 + fx, y0, tone("scarf", 4.2 + SIDE[f] - (0.6 if fx == w - 1 else 0)))
            c.put(x0 + fx, y0 + 1, tone("scarf", 2.8 + SIDE[f] - (0.5 if fx % 3 == 2 else 0)))
    x0, y0, w, h = box["top"]
    for fy in range(h):
        for fx in range(w):
            inner = 2 <= fx <= 5 and 1 <= fy <= 4
            ring = (1 <= fx <= 6 and fy in (0, 5)) or (fx in (1, 6) and 0 <= fy <= 5)
            if ring or (inner and (fx in (2, 5) or fy in (1, 4))):
                c.put(x0 + fx, y0 + fy, tone("scarf", 3.8 - (0.6 if fy > 3 else 0)))
    if knot:
        k = {"K": tone("scarf", 5), "k": tone("scarf", 3), "d": tone("scarf", 1), "x": tone("scarf", 0)}
        stamp(c, box, "front", (2, 1), [".KKk", "..Kk.", "..kd.", ".Kd.k", ".k..d", ".d..."], k)


def overalls(c: Canvas, look, box, sleeves_box=None, zombie=False):
    """The coat / bib overalls on the jacket (long robe) and the shirt on the body under it."""
    mat, st = look["coat"], look["coat_stripe"]
    sh = look["sleeve"]
    if look["bib"]:
        # shirt rows 0-7 (bib in front, straps over it), overalls from row 8 down
        cloth(c, box, ["front", "right", "left", "back"], sh, 2.8, rows=(0, 8))
        cloth(c, box, ["front", "right", "left", "back"], mat, 3.0, stripe=st, rows=(8, 20), period=3)
        cloth(c, box, ["front"], mat, 3.2, stripe=st, rows=(2, 8), cols=(1, 7), period=3)   # the bib
        cloth(c, box, ["back"], mat, 2.8, stripe=st, rows=(4, 8), cols=(2, 6), period=3)
        x0, y0, w, h = box["front"]
        # straps and their brass buttons
        for fy in range(0, 3):
            c.put(x0 + 1, y0 + fy, tone(mat, 4.2))
            c.put(x0 + 6, y0 + fy, tone(mat, 2.8))
        c.put(x0 + 1, y0 + 2, tone("brass", 4))
        c.put(x0 + 6, y0 + 2, tone("brass", 3))
        x0, y0, w, h = box["back"]
        for fy in range(0, 5):   # crossed straps on the back
            c.put(x0 + 1 + fy, y0 + fy, tone(mat, 2.6))
            c.put(x0 + 6 - fy, y0 + fy, tone(mat, 2.2))
        # bib pocket on the wearer's right chest with a pencil, a waist seam, knee patches
        x0, y0, w, h = box["front"]
        pk = {"p": tone(mat, 2.0), "P": tone(mat, 3.6), "y": tone("brass", 4), "Y": tone("brass", 2)}
        stamp(c, box, "front", (1, 4), ["PPp", "p.p", "ppp"], pk)
        c.put(x0 + 2, y0 + 3, pk["y"])
        for fx in range(w):
            c.put(x0 + fx, y0 + 8, tone(mat, 1.8))
    else:
        # a long wool coat buttoned up the front, collar under the scarf
        cloth(c, box, ["front", "right", "left", "back"], mat, 3.0, rows=(0, 20))
        x0, y0, w, h = box["front"]
        for fy in range(2, 19):
            c.put(x0 + 4, y0 + fy, tone(mat, 1.6))
            if fy % 4 == 2:
                c.put(x0 + 3, y0 + fy, tone("brass", 4))
        for fx in range(w):   # the belt
            c.put(x0 + fx, y0 + 9, tone("leather", 2.0 + (0.6 if fx < 3 else 0)))
        stamp(c, box, "front", (3, 9), ["Oo"], {"O": tone("brass", 5), "o": tone("brass", 3)})
        for f in ("right", "left", "back"):
            x0, y0, w, h = box[f]
            for fx in range(w):
                c.put(x0 + fx, y0 + 9, tone("leather", 1.6 + SIDE[f]))
        if look.get("fur"):   # a fur hem
            for f in ("front", "right", "left", "back"):
                x0, y0, w, h = box[f]
                for fx in range(w):
                    c.put(x0 + fx, y0 + 19, tone("fur", 3.0 + SIDE[f] - (0.8 if fx % 2 else 0)))
                    c.put(x0 + fx, y0 + 18, tone("fur", 3.6 + SIDE[f] + (0.5 if fx % 3 == 0 else 0)))
    # coat top (shoulders): cloth, then the scarf ring
    cloth(c, box, ["top"], sh if look["bib"] else mat, 3.2)
    x0, y0, w, h = box["bottom"]
    for fy in range(h):
        for fx in range(w):
            c.put(x0 + fx, y0 + fy, tone(mat, 1.0))
    # a hanging wrench on the left hip, an oil rag in the right back pocket
    stamp(c, box, "left", (2, 9), ["ii", ".i", ".i", "iI"], {"i": tone("iron", 2), "I": tone("iron", 4)})
    stamp(c, box, "back", (5, 11), ["rR", "rr", "r."], {"r": tone("scarf", 2), "R": tone("scarf", 3)})
    # soot on the knees, the hem and a hand-wiped smear on the hip
    smudge(c, box, "front", (0, 13), ["s.......", "Ss....sS", "SS...sSS", "s.....Ss", "......s."])
    smudge(c, box, "right", (1, 15), ["ss..", "sSs.", ".ss."])
    smudge(c, box, "left", (2, 15), [".s", "sS", "s."])
    smudge(c, box, "back", (1, 17), ["s..s", "Ss.s"])
    scarf(c, box)
    if zombie:   # torn: ragged hem, holes, grime
        x0, y0, w, h = box["front"]
        for f in ("front", "right", "left", "back"):
            x0, y0, w, h = box[f]
            for fx in range(w):
                if (fx * 7 + len(f)) % 3 == 0:
                    c.clear(x0 + fx, y0 + 19)
                if (fx * 5 + len(f)) % 4 == 1:
                    c.clear(x0 + fx, y0 + 18) if fx % 2 else None
        stamp(c, box, "front", (5, 11), ["_", "__"], {})
        stamp(c, box, "back", (1, 15), ["_.", "__"], {})


def body_shirt(c: Canvas, look):
    """The body box under the jacket only shows at the jacket's holes and edges: give it the shirt."""
    cloth(c, BODY, ["front", "right", "left", "back", "top"], look["sleeve"], 2.6)


def gauntlet_key():
    return {"l": tone("leather", 2), "L": tone("leather", 4), "d": tone("leather", 1), "b": tone("brass", 4)}


def arms(c: Canvas, look):
    """Villager arms: sleeves on the upper arms (soot on the elbows), leather gauntlets on the crossed forearms."""
    sh = look["sleeve"]
    if look.get("rolled"):   # rolled sleeves: cloth on the top half, a rolled cuff, bare forearms
        cloth(c, ARM, ["front", "right", "left", "back", "top"], sh, 3.0, rows=(0, 4))
        for f in ("front", "right", "left", "back"):
            x0, y0, w, h = ARM[f]
            for fx in range(w):
                c.put(x0 + fx, y0 + 4, tone(sh, 4.2 + SIDE[f]))
                c.put(x0 + fx, y0 + 5, tone(sh, 2.0 + SIDE[f]))
    else:
        cloth(c, ARM, ["front", "right", "left", "back", "top"], sh, 3.0, rows=(0, 8))
        for f in ("front", "right", "left", "back"):   # cuffs
            x0, y0, w, h = ARM[f]
            for fx in range(w):
                c.put(x0 + fx, y0 + 7, tone(sh, 1.4 + SIDE[f]))
        if look.get("fur"):
            for f in ("front", "right", "left", "back"):
                x0, y0, w, h = ARM[f]
                for fx in range(w):
                    c.put(x0 + fx, y0 + 7, tone("fur", 3.2 + SIDE[f] - (0.7 if fx % 2 else 0)))
    smudge(c, ARM, "front", (1, 2), ["s.", "Ss", ".s"])
    smudge(c, ARM, "right", (0, 4), ["s.", "ss"])
    # gauntlets: the crossed forearms in leather with a flared cuff and a brass stud
    x0, y0, w, h = CROSS["front"]
    for fy in range(h):
        for fx in range(w):
            t = 4.4 - 0.5 * fy + (0.6 if fx in (0, 4) else 0) - (0.8 if fx in (3, 7) else 0)
            c.put(x0 + fx, y0 + fy, tone("leather", t))
    c.put(x0 + 1, y0 + 1, tone("brass", 4))
    c.put(x0 + 6, y0 + 1, tone("brass", 3))
    for f in ("top", "bottom", "right", "left", "back"):
        x0, y0, w, h = CROSS[f]
        for fy in range(h):
            for fx in range(w):
                c.put(x0 + fx, y0 + fy, tone("leather", 3.8 + SIDE[f] - 0.3 * fy))


def zombie_arms(c: Canvas, look):
    """Zombie villager arms (held out, 4x12x4): torn sleeves to the elbow, a ragged edge, bare grey hands below."""
    sh = look["sleeve"]
    cloth(c, ZARM, ["front", "right", "left", "back", "top"], sh, 2.6, rows=(0, 7))
    for f in ("front", "right", "left", "back"):
        x0, y0, w, h = ZARM[f]
        for fx in range(w):
            if (fx + len(f)) % 2:
                c.put(x0 + fx, y0 + 7, tone(sh, 1.2 + SIDE[f]))
    smudge(c, ZARM, "front", (1, 3), ["s.", "Ss"])


def boots(c: Canvas):
    """Work boots on the bottom of the legs (the only bit of leg the long jacket shows)."""
    for f in ("front", "right", "left", "back"):
        x0, y0, w, h = LEG[f]
        for fy in range(8, 12):
            for fx in range(w):
                t = 3.0 + SIDE[f] - 0.6 * (fy - 8) + (0.6 if fy == 8 else 0)
                c.put(x0 + fx, y0 + fy, tone("leather", t))
        for fx in range(w):   # laces / sole
            c.put(x0 + fx, y0 + 11, tone("leather", 0.4))
    x0, y0, w, h = LEG["front"]
    c.put(x0 + 1, y0 + 9, tone("brass", 3))
    c.put(x0 + 2, y0 + 9, tone("brass", 3))
    x0, y0, w, h = LEG["bottom"]
    for fy in range(h):
        for fx in range(w):
            c.put(x0 + fx, y0 + fy, tone("leather", 0.5))


def outfit(look, zombie=False):
    c = Canvas()
    body_shirt(c, look)
    overalls(c, look, JACKET, zombie=zombie)
    if zombie:
        zombie_arms(c, look)
    else:
        arms(c, look)
    boots(c)
    cap(c, look)
    face_soot(c)
    if zombie:   # grime on the cap and a torn visor corner
        stamp(c, HAT, "front", (5, 3), ["_"], {})
        x0, y0, w, h = RIM["front"]
        c.clear(x0 + 10, y0 + 14)
    return c.im


# ------------------------------------------------------------------------------------------------ level badges
BADGE = {1: "stone", 2: "iron", 3: "copper", 4: "gold", 5: "diamond"}


def badge(level):
    """A pin on the overalls just under the crossed arms: a little locomotive wheel in the level's metal,
    gold-rimmed from journeyman up; the master's has a gem hub and a gold band on the cap."""
    c = Canvas()
    m = BADGE[level]
    rim = "gold" if level >= 3 and m != "gold" else m
    k = {"r": tone(rim, 2), "R": tone(rim, 4), "h": tone(rim, 5), "s": tone(m, 3), "S": tone(m, 5), "d": tone(m, 1),
         "x": tone("soot", 1)}
    art = [".hR.", "RsSr", "rSdr", ".rr."]
    if level == 5:
        k["S"] = tone("diamond", 5)
        k["s"] = tone("diamond", 3)
        k["d"] = tone("diamond", 2)
    stamp(c, JACKET, "front", (2, 9), art, k)
    if level >= 4:   # a braid on the cap band
        for f in ("front", "right", "left", "back"):
            x0, y0, w, h = HAT[f]
            for fx in range(w):
                c.put(x0 + fx, y0 + 3, tone("gold", 3.6 + SIDE[f] + (0.8 if fx % 2 == 0 else 0)))
    if level >= 2:   # long-service stripes on the sleeve: one per level above novice
        x0, y0, w, h = ARM["left"]
        for i in range(level - 1):
            for fx in range(w):
                c.put(x0 + fx, y0 + 5 - i, tone(rim, 3.6 if fx < 2 else 2.6))
    return c.im


# ------------------------------------------------------------------------------------------------ preview
def preview(path: Path, layers_list, labels):
    """Renders villagers (front-left and back-right) from stacks of 64 x 64 textures: the vanilla box layout."""
    S = 8
    boxes = [  # (texture faces, origin x y z, size w h d, inflate, part rotation (pivot, x rad))
        (HEAD, (-4, -10, -4), (8, 10, 8), 0.0, None), (HAT, (-4, -10, -4), (8, 10, 8), 0.51, None),
        (NOSE, (-1, -3, -6), (2, 4, 2), 0.0, None),
        (BODY, (-4, 0, -3), (8, 12, 6), 0.0, None), (JACKET, (-4, 0, -3), (8, 20, 6), 0.5, None),
        (ARM, (-8, 1, -3), (4, 8, 4), 0.0, ((0, 3, -1), -0.75)), (ARM, (4, 1, -3), (4, 8, 4), 0.0, ((0, 3, -1), -0.75)),
        (CROSS, (-4, 5, -3), (8, 4, 4), 0.0, ((0, 3, -1), -0.75)),
        (LEG, (-4, 12, -2), (4, 12, 4), 0.0, None), (LEG, (0, 12, -2), (4, 12, 4), 0.0, None),
        (RIM, (-8, -8, -6), (16, 16, 1), 0.0, ((0, 0, 0), -math.pi / 2)),
    ]
    views = [(-35, 22), (145, 22)]
    W, H = 200, 330
    out = Image.new("RGBA", (W * len(views) * len(layers_list), H + 24), (40, 44, 52, 255))
    dr = ImageDraw.Draw(out)
    for li, layers in enumerate(layers_list):
        for vi, (yaw, pitch) in enumerate(views):
            ox, oy = (li * len(views) + vi) * W + W // 2, 100
            polys = []
            cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

            def proj(p, rot):
                x, y, z = p
                if rot:
                    (px, py, pz), a = rot
                    y0, z0 = y - py, z - pz
                    y, z = py + y0 * math.cos(a) - z0 * math.sin(a), pz + y0 * math.sin(a) + z0 * math.cos(a)
                X, Y, Z = x, -y, -z
                X, Z = X * cy + Z * sy, -X * sy + Z * cy
                Y, Z = Y * cp - Z * sp, Y * sp + Z * cp
                return ox + X * S, oy + 24 * S - (Y + 24) * S + 10, Z

            for fcs, o, sz, inf, rot in boxes:
                x0, y0, z0 = o[0] - inf, o[1] - inf, o[2] - inf
                w, h, d = sz[0] + 2 * inf, sz[1] + 2 * inf, sz[2] + 2 * inf
                tw, th, td = sz
                # face: (texture rect, corner, u-axis vector, v-axis vector, texels u, texels v, normal brightness)
                spec = {
                    "front": ((x0, y0, z0), (w, 0, 0), (0, h, 0), tw, th, 0.92),
                    "back": ((x0 + w, y0, z0 + d), (-w, 0, 0), (0, h, 0), tw, th, 0.6),
                    "right": ((x0, y0, z0 + d), (0, 0, -d), (0, h, 0), td, th, 0.78),
                    "left": ((x0 + w, y0, z0), (0, 0, d), (0, h, 0), td, th, 0.7),
                    "top": ((x0, y0, z0 + d), (w, 0, 0), (0, 0, -d), tw, td, 1.0),
                    "bottom": ((x0, y0 + h, z0), (w, 0, 0), (0, 0, d), tw, td, 0.5),
                }
                for fname, (corner, ua, va, nu, nv, br) in spec.items():
                    rx, ry, rw, rh = fcs[fname]
                    for j in range(nv):
                        for i in range(nu):
                            col = None
                            for tex in layers:
                                p = tex.getpixel((rx + i, ry + j))
                                if p[3] > 0:
                                    col = p
                            if col is None:
                                continue
                            pts = []
                            for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                                q = tuple(corner[k] + ua[k] * a / nu + va[k] * b / nv for k in range(3))
                                pts.append(proj(q, rot))
                            zc = sum(p[2] for p in pts) / 4
                            shadec = tuple(int(col[k] * br) for k in range(3)) + (255,)
                            polys.append((zc, [(p[0], p[1]) for p in pts], shadec))
            polys.sort(key=lambda t: t[0])
            for _, pts, col in polys:
                dr.polygon(pts, fill=col)
        dr.text((li * len(views) * W + 8, H + 6), labels[li], fill=(230, 230, 230, 255))
    out.save(path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--base", type=Path, help="a villager base texture for the preview (not shipped)")
    ap.add_argument("--types", type=Path, help="a folder of biome type textures for the preview (not shipped)")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    out = {}
    for name, look in LOOKS.items():
        out[f"villager/profession/locomotive_engineer/{name}.png"] = outfit(look)
    out["villager/profession/locomotive_engineer.png"] = outfit(LOOKS["plains"])
    out["zombie_villager/profession/locomotive_engineer.png"] = outfit(LOOKS["plains"], zombie=True)
    for lv in BADGE:
        out[f"villager/profession_level/locomotive_engineer_{lv}.png"] = badge(lv)
    if not a.no_write:
        for rel, im in out.items():
            p = TEX / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            im.save(p)
            print(p.relative_to(ROOT))
        # a full hat: the biome type's own hat is hidden under the cap
        meta = {"villager": {"hat": "full"}}
        for rel in ("villager/profession/locomotive_engineer.png", "zombie_villager/profession/locomotive_engineer.png"):
            (TEX / (rel + ".mcmeta")).write_text(json.dumps(meta, indent=2) + "\n")
    if a.preview:
        a.preview.mkdir(parents=True, exist_ok=True)
        base = Image.open(a.base).convert("RGBA") if a.base else Image.new("RGBA", (64, 64), (150, 120, 100, 255))
        stacks, labels = [], []
        for name in LOOKS:
            st = [base]
            if a.types and (a.types / f"{name}.png").exists():
                tp = Image.open(a.types / f"{name}.png").convert("RGBA")
                tp = tp.copy()
                for y in range(0, 20):   # the cap is a full hat: the type's hat layer is hidden
                    for x in range(32, 64):
                        tp.putpixel((x, y), (0, 0, 0, 0))
                st.append(tp)
            st.append(out[f"villager/profession/locomotive_engineer/{name}.png"])
            stacks.append(st)
            labels.append(name)
        print(preview(a.preview / "engineer_types.png", stacks, labels))
        lv_stacks = [[base, out["villager/profession/locomotive_engineer.png"],
                      out[f"villager/profession_level/locomotive_engineer_{lv}.png"]] for lv in BADGE]
        print(preview(a.preview / "engineer_levels.png", lv_stacks, [f"level {lv}" for lv in BADGE]))
        sheet = Image.new("RGBA", (64 * 8 * 4, 64 * 8 * 2), (40, 44, 52, 255))
        keys = [f"villager/profession/locomotive_engineer/{n}.png" for n in LOOKS] + \
               ["zombie_villager/profession/locomotive_engineer.png"]
        for i, k in enumerate(keys):
            sheet.alpha_composite(out[k].resize((512, 512), Image.NEAREST), ((i % 4) * 512, (i // 4) * 512))
        sheet.save(a.preview / "engineer_textures_8x.png")


if __name__ == "__main__":
    main()
