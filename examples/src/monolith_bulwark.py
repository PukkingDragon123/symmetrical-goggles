"""Builds examples/monolith_bulwark.json: the Monolith Bulwark, a tower shield made from the Obsidian Shield and the
Monolith Brute's plates (Winterworks "Living End" gear, mods/winterworks/docs/END_UPDATE.md section 17), and the 32 x 32
icons of the Bulwark, the Monolith Plate and the Monolith Crest.

    python examples/src/monolith_bulwark.py examples/monolith_bulwark.json [--preview DIR]

A tower shield 14 x 28 px (the vanilla shield is 12 x 22), its face the Brute's guard: two stone gauntlets in relief
side by side, fingers up and armoured backs out, their little fingers meeting in the middle over a glowing seam, each
with a back plate carved with a glowing rune ring, a knuckle bar set with meteorite studs, short armoured fingers
curling over with crystal claw tips, a thumb on the outer side and a gold-banded bracer at the foot; round them a
field of glassy obsidian with hairline violet seams in a banded meteorite rim with gold corner caps; on the crest a
gem eye in a gold setting; a pointed foot. On the back, meteorite straps and a leather-wrapped grip.

Laid out like the vanilla ShieldModel in Minecraft model space, as obsidian_shield.py is (the root at lowpix
(0, 24, 0) = Minecraft (0, 0, 0); the plate at Minecraft z -2..-1; the grip behind it), so the vanilla shield's item
display transforms hold it, a little bigger. Units are Minecraft pixels, density 2.

Contract (END_UPDATE.md section 17). Bones: shield (root), handle, gauntlet_l, gauntlet_r (each with fingers
finger_<n>_0..3), gem (the crest's gem eye: gem, gem_iris), crest. Clip: idle (4 s loop: the claws flex, the gem's iris
glances about). Glow: the gem's iris and every crying-obsidian, eye, crystal and molten texel.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, keys, osc  # noqa: E402
from monolith_kit import FLAT_RIM, GEM_IRIS_KEY, GLOW_RAMPS, PALETTE, RUNE_KEY, gem_iris, meteorite, obsidian  # noqa: E402
import weapon_icons  # noqa: E402

D = 2
R = Rig(density=D, bone_style="pivot")
part, bone, card = R.part, R.bone, R.card


def st(face, at, art, key):
    return {"face": face, "at": list(at) if not isinstance(at, str) else at, "art": art, "key": key}


C = 24.0
bone("shield", None, at=(0, C, 0))
# ======================================================================= the plate, the rim, the foot and the crest
part("plate", "shield", [14, 26, 1], "plate", centre=(0, 23, 1.5))                       # y 10..36
for s, n in ((1, "l"), (-1, "r")):
    part(f"rim_{n}", "shield", [1.5, 26, 2], "rim", centre=(s * 6.75, 23, 1.75))
for n, y in (("top", 35.25), ("bot", 10.75)):
    part(f"rim_{n}", "shield", [11, 1.5, 2], "rim", centre=(0, y, 1.75))
for k, (x, y) in enumerate([(6.5, 35.5), (-6.5, 35.5), (-6.5, 10.5), (6.5, 10.5)]):
    part(f"cap_{k}", "shield", [2.5, 2.5, 2.5], "cap", centre=(x, y, 1.75))
part("foot", "shield", [9, 2, 1.5], "rim", centre=(0, 9, 1.75))
part("foot_tip", "foot", [4, 2, 1.5], "rim", centre=(0, 7, 1.75))
bone("crest", "shield", at=(0, 36, 1.75))
part("crest_plate", "crest", [8, 2.5, 1.5], "rim", centre=(0, 37.25, 1.75))
part("crest_ring", "crest", [4, 4, 1], "cap", centre=(0, 38, 2.5), rot=(0, 0, 45))
bone("gem", "crest", at=(0, 38, 3.0))
part("gem_stone", "gem", [2.5, 2.5, 1], "gem", rel=(0, 0, 0), rot=(0, 0, 45))
card("gem_iris", "gem", gem_iris(6), "iris", rel=(0, 0, 0.55))

# ======================================================================= the two gauntlets in relief
# fingers up, backs out, little fingers meeting over the seam in the middle; x is outward for gauntlet_<n>
part("seam", "shield", [1, 18, 0.5], "seam", centre=(0, 22, 2.25))
for s, n in ((1, "l"), (-1, "r")):
    g = bone(f"gauntlet_{n}", "shield", at=(s * 3.25, 21, 2.5))
    part(f"glow_{n}", g["id"], [5.5, 11, 0.5], "seam", centre=(s * 3.25, 21.5, 2.25))
    part(f"back_{n}", g["id"], [5, 10, 1], "back", centre=(s * 3.25, 21.5, 2.75))
    part(f"cuff_{n}", g["id"], [5, 3.5, 1], "cuff", centre=(s * 3.25, 14.75, 2.5))
    part(f"band_{n}", g["id"], [5.5, 1, 1.5], "band", centre=(s * 3.25, 16.5, 2.5))
    part(f"knuckles_{n}", g["id"], [5.5, 2, 1.5], "knuckles", centre=(s * 3.25, 27.5, 2.75))
    for j, x in enumerate((1.75, 4.75)):
        part(f"stud_{n}_{j}", f"knuckles_{n}", [1, 1, 1], "stud", centre=(s * x, 27.5, 3.5), rot=(0, 0, 45))
    for k in range(4):   # index finger (0) on the inner side (the middle) to the little finger (3) outside...
        x = s * (0.85 + 1.3 * k + 0.25)
        f = part(f"finger_{n}_{k}", g["id"], [1, 2.5, 1], "finger", at=(x, 28.5, 2.75), offset=(0, 1.25, 0),
                 rot=(-12 - 4 * (k % 2), 0, 0))
        part(f"finger_{n}_{k}_claw", f["id"], [1, 1, 1], "claw", rel=(0, 2.5, 0.0), offset=(0, 0.4, 0.25), rot=(-25, 0, 0))
    th = part(f"thumb_{n}", g["id"], [1.5, 3.5, 1], "finger", at=(s * 6.0, 19.0, 2.75), offset=(0, 1.75, 0),
              rot=(0, 0, s * -18))
    part(f"thumb_{n}_claw", th["id"], [1, 1, 1], "claw", rel=(0, 3.5, 0), offset=(0, 0.4, 0.25), rot=(-25, 0, 0))

# ======================================================================= the back: grip and brackets
bone("handle", "shield", at=(0, C, -1.5))
part("grip", "handle", [1.5, 6, 1.5], "grip", centre=(0, C, -4.25))
for n, y in (("top", 27.5), ("bot", 20.5)):
    part(f"bracket_{n}", "handle", [2, 1, 4], "rim", centre=(0, y, -2.5))

# ======================================================================= paint
HAND_RUNE = [".rr.", "rRRr", "rRRr", ".rr."]
ramps = dict(PALETTE)
ramps["leather"] = ["#1c1016", "#2c1a20", "#3f262b", "#553536", "#6d4743", "#875c52"]
GOLD_RIM = {"light": 1, "dark": 1, "light_shift": 1.8, "dark_shift": -1.4, "outline": "dark"}
styles = {
    "pivot": {"ramp": "obsidian"},
    "plate": obsidian(3.2, extra=[{"id": "sheen", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.6},
                                  {"id": "straps", "op": "stripes", "axis": "y", "period": 8.0, "width": 0.2,
                                   "phase": 2.0, "ramp": "meteor", "tone": 4.0, "faces": ["back"],
                                   "bevel": {"shadow": 1, "highlight": 1}}]),
    "rim": meteorite(3.8, small=True, brush={"off": True}),
    "cap": {"ramp": "gold", "tone": 4.4, "rim": GOLD_RIM, "brush": {"off": True},
            "layers": [{"id": "lit", "op": "gradient", "axis": [-1, 1, 0], "amount": 1.0},
                       {"id": "gloss", "op": "gloss", "post": True, "dash": True, "length": 2, "inset": 0,
                        "density": 0.6, "shift": 2.0}]},
    "seam": {"ramp": "crying", "tone": 4.6, "light": 0.2, "rim": FLAT_RIM, "brush": {"off": True}},
    "back": obsidian(3.8, seams=False, brush={"off": True}, stamps=[st("front", "center", HAND_RUNE, RUNE_KEY)],
                     extra=[{"id": "sheen", "op": "gradient", "axis": [-1, 1, 0], "amount": 0.8}]),
    "cuff": obsidian(3.0, seams=False, brush={"off": True}),
    "band": {"ramp": "gold", "tone": 4.0, "rim": GOLD_RIM, "brush": {"off": True}},
    "knuckles": obsidian(4.2, seams=False, brush={"off": True}),
    "stud": {"ramp": "molten", "tone": 4.6, "light": 0.4, "rim": FLAT_RIM, "brush": {"off": True}},
    "finger": meteorite(3.6, small=True, brush={"off": True}),
    "claw": {"ramp": "crystal", "tone": 4.6, "light": 0.5, "rim": FLAT_RIM, "brush": {"off": True}},
    "gem": {"ramp": "eye", "tone": 2.0, "light": 0.8, "rim": {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -0.8},
            "brush": {"off": True}},
    "iris": {"ramp": "eye", "tone": 3, "light": 0, "rim": FLAT_RIM, "brush": {"off": True}, "art_key": GEM_IRIS_KEY},
    "grip": {"ramp": "leather", "tone": 3.0, "rim": {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -1.2},
             "brush": {"off": True},
             "layers": [{"id": "wrap", "op": "stripes", "axis": [0, 1, 0.4], "period": 1.0, "width": 0.3,
                         "shift": -1.2}]},
}

# ======================================================================= clip: idle (the claws flex, the gem glances)
L = 4.0
tr = [keys("gem_iris", None, [[0, [0, 0, 0]], [0.6, [-0.3, 0, 0]], [1.5, [-0.3, 0, 0]], [1.8, [0.3, 0.05, 0]],
                              [2.7, [0.3, 0.05, 0]], [3.1, [0, 0, 0]], [L, [0, 0, 0]]], ease="ease", ch="position")]
for s, n in ((1, "l"), (-1, "r")):
    for k in range(4):
        tr.append(osc(f"finger_{n}_{k}", "x", 8, 1, 0.08 * k + (0 if s > 0 else 0.5)))
ANIM = {"idle": {"length": L, "loop": True, "tracks": tr}}

spec = {
    "name": "Monolith Bulwark",
    "description": "The Winterworks Monolith Bulwark: a tower shield whose face is the Monolith Brute's guard: two stone "
                   "gauntlets in relief, backs out, little fingers meeting over a glowing seam, knuckle studs of "
                   "meteorite and crystal claw tips, in a field of glassy obsidian with a banded meteorite rim, gold "
                   "corner caps and a gem eye on the crest. Vanilla shield layout, larger; Minecraft pixel units, "
                   "density 2.",
    "author": "lowpix example", "license": "CC0-1.0",
    "density": D,
    "grounded": False,
    "budget": {"tris": 800, "colors": 72},
    "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.3, "ao": 0.0},
    "brush": {"flow": "horizontal", "length": 1.2, "width": 0.4, "rough": 0.45, "overshoot": 0.3,
              "textures": {"obsidian": "crystal", "meteor": "stone", "gold": "metal", "leather": "leather"}},
    "minecraft": {"fps": 20, "glow_parts": ["gem_iris"], "glow_ramps": GLOW_RAMPS},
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


ICON = bulwark_grid()
PLATE = plate_grid()
CREST = crest_grid()


def icon_image():
    return weapon_icons.icon(ICON, ICON_KEY)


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
