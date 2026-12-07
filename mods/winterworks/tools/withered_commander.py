"""The Withered Commander, v4: a vanilla skeleton model with a few extra cubes, the way the Piglin Brute adds to the piglin.

A wither skeleton soldier with a soul trapped in it and no armour: bare charcoal bones (cracked and scarred), soul-fire
eyes, a soul burning in the ribcage that leaks through the cracks in its ribs, a faint soul-flame wisp over the skull,
tattered soul-wrap on the forearms, a cracked horn-like brow ridge, a broken rib, and one piece of gold: a thin circlet.

The geometry lives in Java (client.nether.WitheredCommanderModel#createBodyLayer: HumanoidModel.createMesh plus the
skeleton's 2 x 12 x 2 limbs and its extra cubes); PARTS below mirrors it for the Blockbench file. This script draws its
64 x 64 texture in vanilla mob-texture style (flat tone ramps, light from the top, no noise, no outlines; original
pixels, not Mojang's), the glow texture (eyes, soul, wisp: drawn full-bright) and writes
blockbench/withered_commander.bbmodel.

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
GOLD = [(104, 56, 10), (158, 96, 16), (208, 144, 26), (238, 192, 54), (255, 234, 124)]
# soul fire: deep teal -> near-white (glows)
SOUL = [(8, 52, 60), (14, 102, 112), (32, 160, 170), (96, 222, 228), (200, 255, 255)]
# the faint wisp over the skull (glow only: added over the scene)
WISP = {"x": (8, 58, 66), "X": (18, 112, 122), "W": (52, 176, 186)}
# soul-wrap: grave cloth gone dark and cold
WRAP = [(20, 25, 29), (30, 37, 42), (42, 51, 57), (56, 67, 73)]
# the eyes (glow)
EYE = {"e": (140, 245, 250), "r": (32, 160, 170)}

# ------------------------------------------------------------------------------------------------ geometry
# (name, parent, pivot relative to the parent, rotation (rad), cubes: (u, v, x, y, z, w, h, d, inflate, mirror))
# in Minecraft model space (y down, the face at -z, the feet at y = 24), exactly as in WitheredCommanderModel.
PARTS = [
    ("head", None, (0, 0, 0), (0, 0, 0), [(0, 0, -4, -8, -4, 8, 8, 8, 0.0, False)]),
    ("hat", None, (0, 0, 0), (0, 0, 0), [(32, 0, -4, -8, -4, 8, 8, 8, 0.5, False)]),
    ("right_brow", "head", (-0.5, -4.5, -4.5), (0, 0, 0.2), [(0, 32, -3, -0.5, -0.5, 3, 1, 1, 0.0, False)]),
    ("left_brow", "head", (0.5, -4.5, -4.5), (0, 0, -0.2), [(8, 32, 0, -0.5, -0.5, 4, 1, 1, 0.0, False)]),
    ("wisp", "head", (0, -8, 0), (0, 0, 0), [(32, 32, -3, -8, 0, 6, 8, 0, 0.0, False),
                                             (44, 32, 0, -8, -3, 0, 8, 6, 0.0, False)]),
    ("body", None, (0, 0, 0), (0, 0, 0), [(16, 16, -4, 0, -2, 8, 12, 4, 0.0, False)]),
    ("soul", "body", (0, 0, 0), (0, 0, 0), [(0, 36, -2.5, 1, -1.5, 5, 6, 3, 0.0, False)]),
    ("broken_rib", "body", (-3.5, 5.5, -1), (0, -0.55, -0.35), [(20, 32, -3, -0.5, -0.5, 3, 1, 1, 0.0, False)]),
    ("right_arm", None, (-5, 2, 0), (0, 0, 0), [(40, 16, -1, -2, -1, 2, 12, 2, 0.0, False)]),
    ("right_wrap", "right_arm", (0, 0, 0), (0, 0, 0), [(16, 36, -1, 5, -1, 2, 4, 2, 0.25, False)]),
    ("right_wrap_tail", "right_arm", (-1.3, 7, 0), (0, 0, 0), [(24, 36, 0, 0, -0.5, 0, 5, 1, 0.0, False)]),
    ("left_arm", None, (5, 2, 0), (0, 0, 0), [(40, 16, -1, -2, -1, 2, 12, 2, 0.0, True)]),
    ("left_wrap", "left_arm", (0, 0, 0), (0, 0, 0), [(16, 36, -1, 5, -1, 2, 4, 2, 0.25, True)]),
    ("left_wrap_tail", "left_arm", (1.3, 7, 0), (0, 0, 0), [(24, 36, 0, 0, -0.5, 0, 5, 1, 0.0, True)]),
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

    def glow_only(self, x, y, c):
        """Drawn only by the full-bright glow layer (the base texture stays clear there)."""
        self.img.putpixel((x, y), (0, 0, 0, 0))
        self.glow.putpixel((x, y), tuple(c) + (255,))

    def rect(self, r, fn, glow=False):
        """fn(col, row, w, h) -> colour (or None for clear) for every texel of a face."""
        x0, y0, w, h = r
        for j in range(h):
            for i in range(w):
                self.px(x0 + i, y0 + j, fn(i, j, w, h), glow)

    def fill(self, r, c):
        self.rect(r, lambda i, j, w, h: c)

    def grid(self, r, rows, legend):
        x0, y0, w, h = r
        for j, row in enumerate(rows):
            for i, ch in enumerate(row.split()):
                if ch in EYE:
                    self.px(x0 + i, y0 + j, EYE[ch], glow=True)
                else:
                    self.px(x0 + i, y0 + j, legend[ch])

    def cracks(self, r, pts, base_of):
        """Scars and cracks: a dark groove with its lower lip catching the light (one tone up), never an outline."""
        x0, y0, w, h = r
        for (i, j) in pts:
            self.px(x0 + i, y0 + j, CRACK)
        for (i, j) in pts:
            if j + 1 < h and (i, j + 1) not in pts:
                self.px(x0 + i, y0 + j + 1, clamp(base_of(i, j + 1) + 1, BONE))


def clamp(t, ramp):
    return ramp[max(0, min(len(ramp) - 1, t))]


# ------------------------------------------------------------------------------------------------ painting
def paint_head(cv):
    f = faces(0, 0, 8, 8, 8)
    B = {"h": BONE[5], "l": BONE[4], "m": BONE[3], "d": BONE[2], "k": BONE[1], "v": VOID}
    # The face: a plain wither-skeleton skull. Square sockets with soul-fire eyes painted flat, a small nasal hole, a
    # plain mouth slot (no teeth), and a scar from the crown down over its right eye to the jaw.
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
    cv.cracks(f["front"], [(3, 0), (2, 1), (1, 3), (1, 6), (0, 7)], lambda i, j: tone[j])

    def side(lit_front):
        def fn(i, j, w, h):
            t = {0: 4, 1: 3, 2: 3, 3: 3, 4: 3, 5: 3, 6: 2, 7: 1}[j]
            front_col = i == (w - 1 if lit_front else 0)
            if front_col and 3 <= j <= 5:
                t -= 1   # the temple falls away beside the socket
            return BONE[t]
        return fn

    cv.rect(f["right"], side(True))
    cv.cracks(f["right"], [(5, 1), (4, 2), (4, 3), (3, 4)], lambda i, j: 3)
    cv.px(f["right"][0] + 2, f["right"][1] + 5, BONE[1])   # the ear hole
    cv.rect(f["left"], side(False))
    cv.cracks(f["left"], [(2, 2), (3, 2), (3, 3)], lambda i, j: 3)
    cv.px(f["left"][0] + 5, f["left"][1] + 5, BONE[1])
    cv.rect(f["back"], lambda i, j, w, h: BONE[{0: 3, 7: 1}.get(j, 2)])
    cv.cracks(f["back"], [(2, 1), (2, 2), (3, 3), (5, 4), (5, 5)], lambda i, j: 2)
    cv.rect(f["top"], lambda i, j, w, h: BONE[4] if j >= 2 else BONE[3])
    # the skull scar runs on over the crown from the forehead
    cv.cracks(f["top"], [(3, 7), (4, 6), (4, 5), (5, 4), (5, 3)], lambda i, j: 4 if j >= 2 else 3)
    cv.fill(f["bottom"], BONE[1])


def paint_circlet(cv):
    """The hat layer: clear but for its one piece of gold, a thin circlet round the brow with a small point in front."""
    f = faces(32, 0, 8, 8, 8)
    for k in ("top", "bottom", "right", "front", "left", "back"):
        cv.fill(f[k], None)
    for k in ("right", "front", "left", "back"):
        x0, y0, w, h = f[k]
        for i in range(w):
            lit = k in ("front", "right")
            c = GOLD[4] if k == "front" and i in (3, 4) else GOLD[3] if lit else GOLD[2]
            cv.px(x0 + i, y0 + 2, GOLD[1] if i % 4 == 3 and k != "front" else c)
    x0, y0, _, _ = f["front"]
    cv.px(x0 + 3, y0 + 1, GOLD[4])
    cv.px(x0 + 4, y0 + 1, GOLD[3])


def paint_brows(cv):
    """The brow ridge: two heavy bone ledges over the sockets, the right one cracked and broken short."""
    for (u, w, cracked) in ((0, 3, True), (8, 4, False)):
        f = faces(u, 32, w, 1, 1)
        cv.fill(f["top"], BONE[5])
        cv.rect(f["front"], lambda i, j, ww, hh: BONE[4])
        cv.fill(f["right"], BONE[3])
        cv.fill(f["left"], BONE[2])
        cv.fill(f["back"], BONE[2])
        cv.fill(f["bottom"], BONE[1])
        if cracked:
            cv.px(f["front"][0] + 1, f["front"][1], CRACK)
            cv.px(f["top"][0] + 1, f["top"][1], BONE[3])
            cv.px(f["right"][0], f["right"][1], BONE[2])   # the broken end


def paint_limb(cv, u, v, leg):
    """A 2 x 12 x 2 bone: each face a lit and a shaded column, a knobbed joint, cracks."""
    f = faces(u, v, 2, 12, 2)
    joint = 5
    shade = {"front": (3, 2), "right": (2, 3), "left": (2, 1), "back": (1, 2)}
    for k, (a, b) in shade.items():
        def fn(i, j, w, h, a=a, b=b):
            t = a if i == 0 else b
            if j <= 1:
                t += 1
            if j == joint:
                t += 1   # the knob of the elbow or knee
            if j == joint + 1:
                t -= 1
            if j >= 10:
                t -= 1   # wrist and hand, ankle and foot
            return clamp(t, BONE)
        cv.rect(f[k], fn)
    cv.cracks(f["front"], [(1, 2), (0, 3)] if not leg else [(1, 8), (1, 9)], lambda i, j: 2)
    cv.cracks(f["right"], [(0, 3)] if not leg else [(0, 2), (1, 3)], lambda i, j: 2)
    cv.cracks(f["back"], [(1, 7)], lambda i, j: 1)
    cv.fill(f["top"], BONE[3])
    cv.fill(f["bottom"], BONE[1])


RIB_ROWS = {0: 4, 1: 4, 3: 3, 5: 3, 7: 2}   # row: tone (0 is the collarbones)
GLOW_CRACKS = {"front": [(5, 3), (2, 5)], "left": [(1, 3)], "back": [(6, 5)]}   # soul light through the ribs


def paint_body(cv):
    """The ribcage with the air between its ribs (the soul inside shows through), the spine and the pelvis."""
    f = faces(16, 16, 8, 12, 4)

    def front(i, j, w, h):
        if j in RIB_ROWS:
            if j == 7 and i in (0, 3, 4, w - 1):
                return None   # the floating ribs
            t = RIB_ROWS[j] - (1 if i in (0, w - 1) else 0)
            return BONE[t]
        if j <= 6 and i in (3, 4):
            return BONE[3 if i == 3 else 2]   # the sternum
        if j >= 10:
            return BONE[(3 if j == 10 else 2) - (1 if i in (0, w - 1) else 0)]   # the pelvis
        return None

    def side(i, j, w, h):
        if j in RIB_ROWS:
            return BONE[RIB_ROWS[j] - 1]
        if j >= 10:
            return BONE[2 if j == 10 else 1]
        return None

    def back(i, j, w, h):
        if i in (3, 4):
            return BONE[2 if i == 3 else 1]   # the spine
        if j in RIB_ROWS:
            return BONE[RIB_ROWS[j] - 1]
        if j >= 10:
            return BONE[2 if j == 10 else 1]
        return None

    cv.rect(f["front"], front)
    cv.rect(f["right"], side)
    cv.rect(f["left"], side)
    cv.rect(f["back"], back)
    cv.px(f["front"][0], f["front"][1] + 5, None)            # the broken rib's stump stands out of the cage here
    cv.px(f["right"][0] + 3, f["right"][1] + 5, None)
    for k, pts in GLOW_CRACKS.items():
        for (i, j) in pts:
            cv.px(f[k][0] + i, f[k][1] + j, SOUL[3], glow=True)
    cv.fill(f["top"], BONE[2])
    cv.fill(f["bottom"], BONE[1])


def paint_soul(cv):
    """The soul in the ribcage: a teal fire, brightest at its heart."""
    f = faces(0, 36, 5, 6, 3)

    def blaze(i, j, w, h):
        dx, dy = abs(i - (w - 1) / 2) / (w / 2), abs(j - (h - 1) / 2 - 0.5) / (h / 2)
        r = max(dx, dy)
        return SOUL[4] if r < 0.25 else SOUL[3] if r < 0.5 else SOUL[2] if r < 0.8 else SOUL[1]

    for k in ("front", "back"):
        cv.rect(f[k], blaze, glow=True)
    for k in ("right", "left"):
        cv.rect(f[k], lambda i, j, w, h: SOUL[2] if 1 <= j <= 4 else SOUL[1], glow=True)
    cv.rect(f["top"], lambda i, j, w, h: SOUL[2], glow=True)
    cv.rect(f["bottom"], lambda i, j, w, h: SOUL[1], glow=True)


def paint_broken_rib(cv):
    f = faces(20, 32, 3, 1, 1)
    cv.fill(f["top"], BONE[4])
    cv.rect(f["front"], lambda i, j, w, h: BONE[3] if i else BONE[2])   # col 0 is the snapped end
    cv.fill(f["back"], BONE[2])
    cv.fill(f["right"], BONE[1])   # the snapped end
    cv.fill(f["left"], BONE[2])
    cv.fill(f["bottom"], BONE[1])
    cv.px(f["top"][0], f["top"][1], BONE[2])


# the soul-wrap's tatters: texels torn away on each face (col, row)
WRAP_TORN = {"front": {(1, 0), (0, 3)}, "right": {(0, 0), (1, 3)}, "left": {(1, 0)}, "back": {(0, 3), (1, 0)}}


def paint_wrap(cv):
    """Tattered grave cloth wound round the forearm in strips, a loose end hanging from it."""
    f = faces(16, 36, 2, 4, 2)
    tone = {"front": 2, "right": 2, "left": 1, "back": 1}
    for k, t in tone.items():
        def fn(i, j, w, h, t=t, k=k):
            if (i, j) in WRAP_TORN[k]:
                return None
            edge = (i + j) % 2 == 0   # the strips wind on a slant
            return WRAP[t + (1 if edge and j < 2 else 0) - (1 if j == h - 1 else 0)]
        cv.rect(f[k], fn)
    cv.fill(f["top"], None)
    cv.fill(f["bottom"], None)
    tail = faces(24, 36, 0, 5, 1)
    for k in ("right", "left"):
        cv.rect(tail[k], lambda i, j, w, h: None if j == h - 1 and k == "right" else WRAP[2 if j < 2 else 1])


def paint_wisp(cv):
    """The faint soul flame over the skull: two crossed planes, drawn only by the glow layer (both sides of each)."""
    shapes = [[
        ". . . x . .",
        ". . x . . .",
        ". . x x . .",
        ". x X x . .",
        ". x X X x .",
        "x X W X x .",
        "x X W W X x",
        ". x X X x .",
    ], [
        ". . x . . .",
        ". . . x . .",
        ". . x x . .",
        ". . x X x .",
        ". x X X x .",
        ". x X W X x",
        "x X W W X x",
        ". x X X x .",
    ]]
    a, b = faces(32, 32, 6, 8, 0), faces(44, 32, 0, 8, 6)
    for shape, (r1, r2) in zip(shapes, ((a["front"], a["back"]), (b["right"], b["left"]))):
        for j, row in enumerate(shape):
            for i, ch in enumerate(row.split()):
                if ch in WISP:
                    cv.glow_only(r1[0] + i, r1[1] + j, WISP[ch])
                    cv.glow_only(r2[0] + 5 - i, r2[1] + j, WISP[ch])   # its other side, mirrored


def paint():
    cv = Canvas()
    paint_head(cv)
    paint_circlet(cv)
    paint_brows(cv)
    paint_body(cv)
    paint_soul(cv)
    paint_broken_rib(cv)
    paint_limb(cv, 40, 16, leg=False)
    paint_limb(cv, 0, 16, leg=True)
    paint_wrap(cv)
    paint_wisp(cv)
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
    ap.add_argument("--preview", help="also save the texture and its glow 8x here")
    a = ap.parse_args()
    cv = paint()
    cv.img.save(os.path.join(TEX, "withered_commander.png"))
    cv.glow.save(os.path.join(TEX, "withered_commander_glow.png"))
    os.makedirs(os.path.dirname(BBMODEL), exist_ok=True)
    with open(BBMODEL, "w") as fh:
        json.dump(bbmodel(cv.img), fh, indent=1)
        fh.write("\n")
    if a.preview:
        big = Image.new("RGBA", (128, 64), (120, 160, 200, 255))
        big.alpha_composite(cv.img)
        big.alpha_composite(cv.glow, (64, 0))
        big.resize((1024, 512), Image.NEAREST).save(a.preview)
    print("wrote", os.path.relpath(TEX), "and", os.path.relpath(BBMODEL))


if __name__ == "__main__":
    main()
