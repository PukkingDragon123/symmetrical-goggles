"""The Withered Commander, v3: a vanilla skeleton model with a few extra cubes, the way the Piglin Brute adds to the piglin.

The geometry lives in Java (client.nether.WitheredCommanderModel#createBodyLayer: HumanoidModel.createMesh plus the
skeleton's 2 x 12 x 2 limbs, and nine extra cubes); PARTS below mirrors it for the Blockbench file. This script draws
its 64 x 64 texture in vanilla mob-texture style (flat tone ramps, light from the top, no noise, no outlines; original
pixels, not Mojang's), the glow texture (its ember eyes) and writes blockbench/withered_commander.bbmodel.

    python3 mods/winterworks/tools/withered_commander.py [--preview out/commander_tex_x8.png]
"""
import argparse
import base64
import io
import json
import os
import uuid

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
TEX = os.path.join(MOD, "src", "main", "resources", "assets", "winterworks", "textures", "entity")
BBMODEL = os.path.join(MOD, "blockbench", "withered_commander.bbmodel")

# ------------------------------------------------------------------------------------------------ palette
# charcoal wither bone, a touch warmer than a Wither Skeleton's
BONE = [(20, 19, 18), (30, 29, 28), (42, 40, 38), (56, 53, 51), (72, 69, 66), (90, 86, 82)]
CRACK = (9, 8, 8)
VOID = (7, 5, 6)
# blackened netherite: violet-brown greys
NETH = [(26, 21, 26), (38, 31, 37), (52, 43, 50), (68, 57, 65), (88, 76, 84)]
GOLD = [(104, 56, 10), (158, 96, 16), (208, 144, 26), (238, 192, 54), (255, 234, 124)]
RED = [(38, 8, 11), (60, 13, 17), (84, 19, 23), (110, 29, 31), (136, 42, 39)]
LEATHER = [(30, 19, 14), (46, 30, 21)]
GEM = [(120, 20, 22), (196, 58, 48)]
# the ember eyes (also drawn full-bright by the glow layer)
EMBER = {"r": (178, 52, 14), "e": (255, 150, 40)}

# ------------------------------------------------------------------------------------------------ geometry
# (name, parent, pivot relative to the parent, rotation (rad), cubes: (u, v, x, y, z, w, h, d, inflate, mirror))
# in Minecraft model space (y down, the face at -z, the feet at y = 24), exactly as in WitheredCommanderModel.
PARTS = [
    ("head", None, (0, 0, 0), (0, 0, 0), [(0, 0, -4, -8, -4, 8, 8, 8, 0.0, False)]),
    ("hat", None, (0, 0, 0), (0, 0, 0), [(32, 0, -4, -8, -4, 8, 8, 8, 0.5, False)]),
    ("crest", "head", (0, 0, 0), (0, 0, 0), [(52, 32, -1, -7, -5, 2, 2, 1, 0.0, False)]),
    ("body", None, (0, 0, 0), (0, 0, 0), [(16, 16, -4, 0, -2, 8, 12, 4, 0.0, False)]),
    ("cuirass", "body", (0, 0, 0), (0, 0, 0), [(0, 32, -4, 0, -2, 8, 9, 4, 0.45, False)]),
    ("tabard", "body", (0, 8.5, -2.5), (0, 0, 0), [(20, 45, -2.5, 0, -1, 5, 9, 1, 0.0, False)]),
    ("cape", "body", (0, 0, 2.45), (0.08, 0, 0), [(0, 45, -4.5, 0, 0, 9, 17, 1, 0.0, False)]),
    ("right_arm", None, (-5, 2, 0), (0, 0, 0), [(40, 16, -1, -2, -1, 2, 12, 2, 0.0, False)]),
    ("right_pauldron", "right_arm", (0, 0, 0), (0, 0, 0), [(24, 32, -3, -3, -2.5, 5, 4, 5, 0.0, False)]),
    ("right_vambrace", "right_arm", (0, 0, 0), (0, 0, 0), [(44, 32, -1, 4, -1, 2, 5, 2, 0.3, False)]),
    ("left_arm", None, (5, 2, 0), (0, 0, 0), [(40, 16, -1, -2, -1, 2, 12, 2, 0.0, True)]),
    ("left_pauldron", "left_arm", (0, 0, 0), (0, 0, 0), [(24, 32, -2, -3, -2.5, 5, 4, 5, 0.0, True)]),
    ("left_vambrace", "left_arm", (0, 0, 0), (0, 0, 0), [(44, 32, -1, 4, -1, 2, 5, 2, 0.3, True)]),
    ("right_leg", None, (-2, 12, 0), (0, 0, 0), [(0, 16, -1, 0, -1, 2, 12, 2, 0.0, False)]),
    ("left_leg", None, (2, 12, 0), (0, 0, 0), [(0, 16, -1, 0, -1, 2, 12, 2, 0.0, True)]),
]


def faces(u, v, w, h, d):
    """A box's six faces in the texture (vanilla box UV): x, y, width, height. Side faces wrap round the box
    right -> front -> left -> back; on `front` column 0 is the entity's right, on `back` its left."""
    return {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d), "right": (u, v + d, d, h),
            "front": (u + d, v + d, w, h), "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}


class Canvas:
    def __init__(self, size=64):
        self.img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        self.glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    def px(self, x, y, c, glow=False):
        if c is None:
            self.img.putpixel((x, y), (0, 0, 0, 0))
            return
        self.img.putpixel((x, y), tuple(c) + (255,))
        if glow:
            self.glow.putpixel((x, y), tuple(c) + (255,))

    def rect(self, r, fn):
        """fn(col, row, w, h) -> colour (or None for clear) for every texel of a face."""
        x0, y0, w, h = r
        for j in range(h):
            for i in range(w):
                self.px(x0 + i, y0 + j, fn(i, j, w, h))

    def fill(self, r, c):
        self.rect(r, lambda i, j, w, h: c)

    def grid(self, r, rows, legend):
        x0, y0, w, h = r
        for j, row in enumerate(rows):
            for i, ch in enumerate(row.split()):
                if ch in EMBER:
                    self.px(x0 + i, y0 + j, EMBER[ch], glow=True)
                else:
                    self.px(x0 + i, y0 + j, legend[ch])

    def cracks(self, r, pts, ramp, base_of):
        """Scars and cracks: a dark groove with its lower lip catching the light (one tone up), never an outline."""
        x0, y0, w, h = r
        for (i, j) in pts:
            self.px(x0 + i, y0 + j, CRACK if ramp is BONE else ramp[0])
        for (i, j) in pts:
            if j + 1 < h and (i, j + 1) not in pts:
                t = min(base_of(i, j + 1) + 1, len(ramp) - 1)
                self.px(x0 + i, y0 + j + 1, ramp[t])


def clamp(t, ramp):
    return ramp[max(0, min(len(ramp) - 1, t))]


# ------------------------------------------------------------------------------------------------ painting
def paint_head(cv):
    f = faces(0, 0, 8, 8, 8)
    B = {"h": BONE[5], "l": BONE[4], "m": BONE[3], "d": BONE[2], "k": BONE[1], "v": VOID, "c": CRACK}
    # The face: a plain wither-skeleton skull. Square sockets with ember eyes painted flat, a small nasal hole, a plain
    # mouth slot (no teeth), and a scar from the crown down over its right eye to the jaw.
    cv.grid(f["front"], [
        "l h h h h h h l",
        "m l l l l l l m",
        "m l m m m m l m",
        "m d d m m d d m",
        "m v e m m e v m",
        "l v r d d r v l",
        "d m v v v v m d",
        "d m m m m m m d",
    ], B)
    tone = {0: 5, 1: 4, 2: 3, 3: 2, 4: 3, 5: 4, 6: 3, 7: 2}
    cv.cracks(f["front"], [(3, 0), (2, 1), (1, 3), (1, 6), (0, 7)], BONE, lambda i, j: tone[j])

    def side(lit_front):
        def fn(i, j, w, h):
            t = {0: 4, 1: 3, 2: 3, 3: 3, 4: 3, 5: 3, 6: 2, 7: 1}[j]
            front_col = i == (w - 1 if lit_front else 0)
            if front_col and 3 <= j <= 5:
                t -= 1   # the temple falls away beside the socket
            return BONE[t]
        return fn

    cv.rect(f["right"], side(True))
    cv.cracks(f["right"], [(5, 1), (4, 2), (4, 3), (3, 4)], BONE, lambda i, j: 3)
    cv.px(f["right"][0] + 2, f["right"][1] + 5, BONE[1])   # the ear hole
    cv.rect(f["left"], side(False))
    cv.cracks(f["left"], [(2, 2), (3, 2), (3, 3)], BONE, lambda i, j: 3)
    cv.px(f["left"][0] + 5, f["left"][1] + 5, BONE[1])
    cv.rect(f["back"], lambda i, j, w, h: BONE[{0: 3, 7: 1}.get(j, 2)])
    cv.cracks(f["back"], [(2, 1), (2, 2), (3, 3), (5, 4), (5, 5)], BONE, lambda i, j: 2)
    cv.rect(f["top"], lambda i, j, w, h: BONE[4] if j >= 2 else BONE[3])
    # the skull scar runs on over the crown from the forehead (front edge, the entity's right)
    cv.cracks(f["top"], [(3, 7), (4, 6), (4, 5), (5, 4), (5, 3)], BONE, lambda i, j: 4 if j >= 2 else 3)
    cv.fill(f["bottom"], BONE[1])


def paint_circlet(cv):
    """The hat layer: clear but for a thin gold circlet round the brow."""
    f = faces(32, 0, 8, 8, 8)
    for k in ("top", "bottom", "right", "front", "left", "back"):
        cv.fill(f[k], None)
    for k in ("right", "front", "left", "back"):
        x0, y0, w, h = f[k]
        for i in range(w):
            lit = k in ("front", "right")
            c = GOLD[4] if k == "front" and i in (1, 6) else GOLD[3] if lit else GOLD[2]
            cv.px(x0 + i, y0 + 2, GOLD[1] if i % 4 == 3 and k != "front" else c)
    # the crest: a garnet set in the circlet over the brow
    c = faces(52, 32, 2, 2, 1)
    cv.grid(c["front"], ["G g", "g g"], {"g": GEM[0], "G": GEM[1]})
    cv.fill(c["top"], GOLD[4])
    cv.fill(c["bottom"], GOLD[1])
    cv.fill(c["right"], GOLD[2])
    cv.fill(c["left"], GOLD[1])
    cv.fill(c["back"], GOLD[1])


def paint_limb(cv, u, v, leg):
    """A 2 x 12 x 2 bone: each face a lit and a shaded column, a knobbed joint, cracks."""
    f = faces(u, v, 2, 12, 2)
    joint = 5
    shade = {"front": (3, 2), "right": (2, 3), "left": (2, 1), "back": (1, 2)}
    for k, (a, b) in shade.items():
        def fn(i, j, w, h, a=a, b=b):
            t = a if i == 0 else b
            if j <= 1:
                t += 1 if leg else 0
            if j == joint:
                t += 1   # the knob of the elbow or knee
            if j == joint + 1:
                t -= 1
            if j >= 10:
                t -= 1   # wrist and hand, ankle and foot
            return clamp(t, BONE)
        cv.rect(f[k], fn)
    cv.cracks(f["front"], [(1, 2), (0, 3)] if not leg else [(1, 8), (1, 9)], BONE, lambda i, j: 2)
    cv.cracks(f["right"], [(0, 8)] if not leg else [(0, 2), (1, 3)], BONE, lambda i, j: 2)
    cv.cracks(f["back"], [(1, 7)], BONE, lambda i, j: 1)
    cv.fill(f["top"], BONE[3])
    cv.fill(f["bottom"], BONE[1])


def paint_body(cv):
    """The torso: solid under the cuirass, then the spine and the pelvis with the air between."""
    f = faces(16, 16, 8, 12, 4)

    def front(i, j, w, h, base=0):
        if j <= 8:
            return BONE[1]
        if j == 9:
            return BONE[3 + base] if i == 3 else BONE[2 + base] if i == 4 else None
        t = 3 if j == 10 else 2
        if i in (0, w - 1):
            t -= 1
        return BONE[t + base]

    cv.rect(f["front"], front)
    cv.rect(f["back"], lambda i, j, w, h: front(i, j, w, h, -1))
    cv.rect(f["right"], lambda i, j, w, h: BONE[1] if j <= 8 else None if j == 9 else BONE[2 if j == 10 else 1])
    cv.rect(f["left"], lambda i, j, w, h: BONE[1] if j <= 8 else None if j == 9 else BONE[1 if j == 10 else 0])
    cv.cracks(f["front"], [(5, 10)], BONE, lambda i, j: 2)
    cv.fill(f["top"], BONE[1])
    cv.fill(f["bottom"], BONE[0])


def paint_cuirass(cv):
    f = faces(0, 32, 8, 9, 4)
    row_tone = {1: 3, 2: 3, 3: 2, 4: 1, 5: 2, 6: 1}

    def plate(off):
        def fn(i, j, w, h):
            if j == 0:
                return GOLD[3 + min(off, 0)] if 0 < i < w - 1 else GOLD[2 + min(off, 0)]
            if j == 7:
                return GOLD[3 + min(off, 0)] if 0 < i < w - 1 else GOLD[2 + min(off, 0)]
            if j == 8:
                return LEATHER[1 if off == 0 else 0]
            t = row_tone[j] + off
            if i in (0, w - 1):
                t -= 1
            return clamp(t, NETH)
        return fn

    cv.rect(f["front"], plate(0))
    x0, y0, _, _ = f["front"]
    # the breastplate: a raised ridge down the middle, lit pectoral plates, the plackart seam
    for j in range(1, 7):
        t = row_tone[j]
        cv.px(x0 + 3, y0 + j, clamp(t + 1, NETH))
        cv.px(x0 + 4, y0 + j, clamp(t - 1, NETH))
    for i in (1, 2, 5, 6):
        cv.px(x0 + i, y0 + 2, NETH[4])
    cv.px(x0 + 1, y0 + 1, NETH[4])
    # a sword-cut across the right breast
    cv.cracks(f["front"], [(6, 2), (5, 3)], NETH, lambda i, j: row_tone.get(j, 2))
    # the buckle over the trim and belt
    cv.px(x0 + 3, y0 + 7, GOLD[4])
    cv.px(x0 + 4, y0 + 7, GOLD[3])
    cv.px(x0 + 3, y0 + 8, GOLD[3])
    cv.px(x0 + 4, y0 + 8, GOLD[1])
    cv.rect(f["right"], plate(0))
    cv.rect(f["left"], plate(-1))
    cv.rect(f["back"], plate(-1))

    def top(i, j, w, h):
        return GOLD[2] if j == h - 1 else NETH[3]
    cv.rect(f["top"], top)
    cv.fill(f["bottom"], NETH[0])


def paint_pauldron(cv):
    f = faces(24, 32, 5, 4, 5)
    rows = {"right": (4, 3, 2, 3), "front": (4, 3, 2, 3), "back": (3, 2, 1, 2), "left": (2, 2, 1, 1)}
    for k, (a, b, c, g) in rows.items():
        def fn(i, j, w, h, a=a, b=b, c=c, g=g):
            return NETH[(a, b, c)[j]] if j < 3 else GOLD[g if 0 < i < w - 1 else g - 1]
        cv.rect(f[k], fn)
    cv.cracks(f["right"], [(1, 1), (2, 1)], NETH, lambda i, j: 2)   # a dent
    cv.grid(f["top"], [
        "m m m m m",
        "m h h m m",
        "m h g m d",
        "m m m d d",
        "m m d d d",
    ], {"h": NETH[4], "m": NETH[3], "d": NETH[2], "g": GOLD[3]})
    cv.fill(f["bottom"], NETH[0])


def paint_vambrace(cv):
    f = faces(44, 32, 2, 5, 2)
    tones = {"front": (3, 2, 3), "right": (2, 3, 3), "left": (2, 1, 2), "back": (1, 2, 2)}
    for k, (a, b, g) in tones.items():
        def fn(i, j, w, h, a=a, b=b, g=g):
            if j == 0:
                return GOLD[g]
            if j == h - 1:
                return NETH[1]
            return clamp((a if i == 0 else b) - (1 if j == 3 else 0), NETH)
        cv.rect(f[k], fn)
    cv.fill(f["top"], NETH[3])
    cv.fill(f["bottom"], NETH[0])


# the cape and the tabard are torn: rows of cloth left in each column, counted from the entity's right
CAPE_LEFT = [16, 13, 17, 15, 11, 16, 17, 14, 15]
CAPE_HOLES = {(2, 9), (6, 5), (6, 6)}   # a stab hole and a slash
TABARD_LEFT = [8, 9, 7, 9, 8]


def paint_cloth(cv, u, v, w, h, left, holes, tone_of, outer):
    f = faces(u, v, w, h, 1)

    def cloth(i, j, inner):
        if j >= left[i] or (i, j) in holes:
            return None
        t = tone_of(i, j) - (1 if inner else 0)
        if j == left[i] - 1 and left[i] < h:
            t -= 1   # the frayed edge of a tear
        return clamp(t, RED)

    cv.rect(f["back"], lambda c, j, ww, hh: cloth(w - 1 - c, j, outer != "back"))
    cv.rect(f["front"], lambda c, j, ww, hh: cloth(c, j, outer != "front"))
    cv.rect(f["right"], lambda c, j, ww, hh: cloth(0, j, True))
    cv.rect(f["left"], lambda c, j, ww, hh: cloth(w - 1, j, True))
    cv.fill(f["top"], RED[3])
    cv.fill(f["bottom"], None)
    return f


def paint_cape(cv):
    folds = [2, 3, 3, 2, 1, 2, 3, 2, 1]

    def tone(i, j):
        return folds[i] + (1 if j <= 2 else 0) - (1 if j >= 12 else 0)

    paint_cloth(cv, 0, 45, 9, 17, CAPE_LEFT, CAPE_HOLES, tone, "back")


def paint_tabard(cv):
    def tone(i, j):
        return (2 if i in (0, 4) else 3) + (0 if j <= 4 else -1)

    f = paint_cloth(cv, 20, 45, 5, 9, TABARD_LEFT, set(), tone, "front")
    x0, y0, w, h = f["front"]
    # a small gold crown
    for (i, j, c) in [(2, 1, GOLD[3]), (1, 2, GOLD[3]), (2, 2, GOLD[2]), (3, 2, GOLD[3]), (1, 3, GOLD[2]),
                      (2, 3, GOLD[2]), (3, 3, GOLD[2])]:
        cv.px(x0 + i, y0 + j, c)


def paint():
    cv = Canvas()
    paint_head(cv)
    paint_circlet(cv)
    paint_body(cv)
    paint_limb(cv, 40, 16, leg=False)
    paint_limb(cv, 0, 16, leg=True)
    paint_cuirass(cv)
    paint_pauldron(cv)
    paint_vambrace(cv)
    paint_cape(cv)
    paint_tabard(cv)
    return cv


# ------------------------------------------------------------------------------------------------ Blockbench
def png_b64(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "winterworks/withered_commander/" + name))


def bbmodel(img):
    """A Blockbench `modded_entity` project of the same model (box UV, the texture embedded)."""
    abs_pivot = {}
    elements, groups = [], {}
    roots = []
    for name, parent, pivot, rot, cubes in PARTS:
        base = abs_pivot[parent] if parent else (0, 0, 0)
        p = tuple(base[k] + pivot[k] for k in range(3))
        abs_pivot[name] = p
        origin = [-p[0], 24 - p[1], p[2]]
        g = {"name": name, "origin": origin, "color": 0, "uuid": uid(name), "export": True, "mirror_uv": False,
             "isOpen": True, "locked": False, "visibility": True, "autouv": 0,
             "rotation": [round(-rot[0] * 57.29578, 3), round(-rot[1] * 57.29578, 3), round(rot[2] * 57.29578, 3)],
             "children": []}
        groups[name] = g
        (groups[parent]["children"] if parent else roots).append(g)
        for n, (u, v, x, y, z, w, h, d, inflate, mirror) in enumerate(cubes):
            to_x = origin[0] - x
            from_y = origin[1] - y - h
            from_z = origin[2] + z
            el_uuid = uid(name + "/cube" + str(n))
            uv = faces(u, v, w, h, d)
            r = lambda k: [uv[k][0], uv[k][1], uv[k][0] + uv[k][2], uv[k][1] + uv[k][3]]
            elements.append({
                "name": name, "box_uv": True, "rescale": False, "locked": False, "render_order": "default",
                "allow_mirror_modeling": True, "from": [to_x - w, from_y, from_z], "to": [to_x, from_y + h, from_z + d],
                "autouv": 0, "color": 0, "inflate": inflate, "origin": origin, "uv_offset": [u, v], "mirror_uv": mirror,
                "faces": {"north": {"uv": r("front"), "texture": 0}, "east": {"uv": r("right"), "texture": 0},
                          "south": {"uv": r("back"), "texture": 0}, "west": {"uv": r("left"), "texture": 0},
                          "up": {"uv": r("top"), "texture": 0}, "down": {"uv": r("bottom"), "texture": 0}},
                "type": "cube", "uuid": el_uuid})
            g["children"].append(el_uuid)
    return {
        "meta": {"format_version": "4.10", "model_format": "modded_entity", "box_uv": True},
        "name": "withered_commander", "model_identifier": "withered_commander", "modded_entity_entity_class": "WitheredCommander",
        "modded_entity_version": "1.17", "modded_entity_flip_y": True, "visible_box": [0.85, 2.9, 0],
        "variable_placeholders": "", "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
        "resolution": {"width": 64, "height": 64}, "elements": elements, "outliner": roots,
        "textures": [{"path": "", "name": "withered_commander.png", "folder": "", "namespace": "winterworks", "id": "0",
                      "width": 64, "height": 64, "uv_width": 64, "uv_height": 64, "particle": False,
                      "use_as_default": False, "layers_enabled": False, "render_mode": "default", "render_sides": "auto",
                      "frame_time": 1, "frame_order_type": "loop", "frame_order": "", "frame_interpolate": False,
                      "visible": True, "internal": True, "saved": False, "uuid": uid("texture"), "source": png_b64(img)}],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="also save the texture 8x here")
    a = ap.parse_args()
    cv = paint()
    cv.img.save(os.path.join(TEX, "withered_commander.png"))
    cv.glow.save(os.path.join(TEX, "withered_commander_glow.png"))
    os.makedirs(os.path.dirname(BBMODEL), exist_ok=True)
    with open(BBMODEL, "w") as fh:
        json.dump(bbmodel(cv.img), fh, indent=1)
        fh.write("\n")
    if a.preview:
        big = Image.new("RGBA", (64, 64), (120, 160, 200, 255))
        big.alpha_composite(cv.img)
        big.resize((512, 512), Image.NEAREST).save(a.preview)
    print("wrote", os.path.relpath(TEX), "and", os.path.relpath(BBMODEL))


if __name__ == "__main__":
    main()
