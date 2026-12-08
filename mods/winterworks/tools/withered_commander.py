"""The Withered Commander, v5: vanilla's wither skeleton with an overlay of its own, the way armour goes over a mob.

The skeleton itself (head and face, body, limbs, rig and animation) is vanilla's: the game draws it with vanilla's model
layer and vanilla's own texture, minecraft:textures/entity/skeleton/wither_skeleton.png, which this mod only refers to
and never ships. The Commander's additions are cubes on the same vanilla bones (client.nether.WitheredCommanderModel
.Overlay; OVERLAY below mirrors it): a thin gold circlet, the faint soul-flame wisp over the skull, the soul trapped in
the ribcage and the cracks in its ribs that it shines through, a broken rib, and tattered soul-wrap on the forearms.

This script draws their 64 x 64 texture in vanilla mob-texture style (flat tone ramps, light from the top, no noise,
no outlines; original pixels), the glow texture (the soul fire, drawn full-bright) and writes
blockbench/withered_commander.bbmodel (the vanilla skeleton's cubes referring to vanilla's texture, plus the overlay).

    python3 mods/winterworks/tools/withered_commander.py [--preview out/commander_overlay_x8.png]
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
BONE = [(24, 24, 23), (34, 34, 33), (45, 45, 44), (58, 58, 57)]   # charcoal, to sit with a wither skeleton's bones
GOLD = [(104, 56, 10), (158, 96, 16), (208, 144, 26), (238, 192, 54), (255, 234, 124)]
# soul fire: deep teal -> near-white (glows)
SOUL = [(8, 52, 60), (14, 102, 112), (32, 160, 170), (96, 222, 228), (200, 255, 255)]
# the wisp over the skull: faint (glow only, added over the scene)
WISP = {"x": (4, 30, 34), "X": (8, 58, 64), "W": (24, 96, 102)}
# soul-wrap: grave cloth gone dark and cold
WRAP = [(20, 25, 29), (30, 37, 42), (42, 51, 57), (56, 67, 73)]

# ------------------------------------------------------------------------------------------------ geometry
# Minecraft model space (y down, the face at -z, the feet at y = 24). Vanilla's wither skeleton (SkeletonModel: its
# bones, pivots and cubes, texture 64 x 32) and the overlay's cubes on the same bones, texture 64 x 64:
# bone: (pivot, vanilla cubes, overlay cubes); a cube is (u, v, x, y, z, w, h, d, inflate, mirror)
BONES = {
    "head": ((0, 0, 0), [(0, 0, -4, -8, -4, 8, 8, 8, 0.0, False)],
             [(0, 0, -4, -8, -4, 8, 8, 8, 0.6, False),       # the circlet
              (32, 0, -3, -16, 0, 6, 8, 0, 0.0, False),      # the wisp: two crossed planes
              (44, 0, 0, -16, -3, 0, 8, 6, 0.0, False)]),
    "hat": ((0, 0, 0), [(32, 0, -4, -8, -4, 8, 8, 8, 0.5, False)], []),
    "body": ((0, 0, 0), [(16, 16, -4, 0, -2, 8, 12, 4, 0.0, False)],
             [(0, 16, -2.5, 1, -1.5, 5, 7, 3, 0.0, False),   # the soul
              (16, 16, -4, 0, -2, 8, 12, 4, 0.05, False),    # the cracks it shines through
              (40, 16, -6, 4, -1, 2, 1, 1, 0.0, False)]),    # the broken rib
    "right_arm": ((-5, 2, 0), [(40, 16, -1, -2, -1, 2, 12, 2, 0.0, False)],
                  [(0, 32, -1, 5, -1, 2, 4, 2, 0.25, False), (8, 32, -1.3, 7, -0.5, 0, 5, 1, 0.0, False)]),
    "left_arm": ((5, 2, 0), [(40, 16, -1, -2, -1, 2, 12, 2, 0.0, True)],
                 [(0, 32, -1, 5, -1, 2, 4, 2, 0.25, True), (8, 32, 1.3, 7, -0.5, 0, 5, 1, 0.0, True)]),
    "right_leg": ((-2, 12, 0), [(0, 16, -1, 0, -1, 2, 12, 2, 0.0, False)], []),
    "left_leg": ((2, 12, 0), [(0, 16, -1, 0, -1, 2, 12, 2, 0.0, True)], []),
}
VANILLA_TEXTURE = "minecraft:textures/entity/skeleton/wither_skeleton.png"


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
        """Drawn only by the full-bright glow layer (the lit pass leaves it out)."""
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


# ------------------------------------------------------------------------------------------------ painting
def paint_circlet(cv):
    """Its one piece of gold: a thin circlet round the brow, a small point over the face, the rest of the box clear."""
    f = faces(0, 0, 8, 8, 8)
    for k in ("right", "front", "left", "back"):
        x0, y0, w, h = f[k]
        for i in range(w):
            lit = k in ("front", "right")
            c = GOLD[4] if k == "front" and i in (3, 4) else GOLD[3] if lit else GOLD[2]
            cv.px(x0 + i, y0 + 2, GOLD[1] if i % 4 == 3 and k != "front" else c)
    x0, y0, _, _ = f["front"]
    cv.px(x0 + 3, y0 + 1, GOLD[4])
    cv.px(x0 + 4, y0 + 1, GOLD[3])


def paint_wisp(cv):
    """The faint soul flame over the skull: two crossed planes, glow only (both sides of each)."""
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
    a, b = faces(32, 0, 6, 8, 0), faces(44, 0, 0, 8, 6)
    for shape, (r1, r2) in zip(shapes, ((a["front"], a["back"]), (b["right"], b["left"]))):
        for j, row in enumerate(shape):
            for i, ch in enumerate(row.split()):
                if ch in WISP:
                    cv.glow_only(r1[0] + i, r1[1] + j, WISP[ch])
                    cv.glow_only(r2[0] + 5 - i, r2[1] + j, WISP[ch])   # its other side, mirrored


def paint_soul(cv):
    """The soul in the ribcage: a teal fire, brightest at its heart (seen between the skeleton's ribs)."""
    f = faces(0, 16, 5, 7, 3)

    def blaze(i, j, w, h):
        dx, dy = abs(i - (w - 1) / 2) / (w / 2), abs(j - (h - 1) / 2) / (h / 2)
        r = max(dx, dy)
        return SOUL[4] if r < 0.2 else SOUL[3] if r < 0.45 else SOUL[2] if r < 0.75 else SOUL[1]

    for k in ("front", "back"):
        cv.rect(f[k], blaze, glow=True)
    for k in ("right", "left"):
        cv.rect(f[k], lambda i, j, w, h: SOUL[3] if 2 <= j <= 4 else SOUL[2], glow=True)
    cv.rect(f["top"], lambda i, j, w, h: SOUL[2], glow=True)
    cv.rect(f["bottom"], lambda i, j, w, h: SOUL[1], glow=True)


# Cracks in the ribs, where the soul shines out (glow only). They lie on the skeleton's rib texels: the chest's upper
# rows, the side ribs (rows 0, 2 and 4) and the back ribs and spine, so each one is a lit crack in a bone.
RIB_CRACKS = {
    "front": [(5, 1, 3), (5, 2, 3), (6, 3, 2), (2, 3, 3), (1, 4, 2)],
    "right": [(1, 2, 2)],
    "left": [(2, 4, 2)],
    "back": [(1, 2, 2), (6, 4, 3), (4, 7, 2)],
}


def paint_cracks(cv):
    f = faces(16, 16, 8, 12, 4)
    for k, pts in RIB_CRACKS.items():
        for (i, j, t) in pts:
            cv.glow_only(f[k][0] + i, f[k][1] + j, SOUL[t])


def paint_broken_rib(cv):
    """A rib snapped and sprung out of the cage's right side, its broken end jagged and dark."""
    f = faces(40, 16, 2, 1, 1)
    cv.fill(f["top"], BONE[3])
    cv.rect(f["front"], lambda i, j, w, h: BONE[2] if i else BONE[1])   # col 0 is the outer, broken end
    cv.fill(f["back"], BONE[1])
    cv.fill(f["right"], BONE[0])
    cv.fill(f["left"], BONE[1])
    cv.fill(f["bottom"], BONE[0])
    cv.px(f["top"][0], f["top"][1], BONE[2])


# the soul-wrap's tatters: texels torn away on each face (col, row)
WRAP_TORN = {"front": {(1, 0), (0, 3)}, "right": {(0, 0), (1, 3)}, "left": {(1, 0)}, "back": {(0, 3), (1, 0)}}


def paint_wrap(cv):
    """Tattered grave cloth wound round the forearm in strips, a loose end hanging from it."""
    f = faces(0, 32, 2, 4, 2)
    tone = {"front": 2, "right": 2, "left": 1, "back": 1}
    for k, t in tone.items():
        def fn(i, j, w, h, t=t, k=k):
            if (i, j) in WRAP_TORN[k]:
                return None
            edge = (i + j) % 2 == 0   # the strips wind on a slant
            return WRAP[t + (1 if edge and j < 2 else 0) - (1 if j == h - 1 else 0)]
        cv.rect(f[k], fn)
    tail = faces(8, 32, 0, 5, 1)
    cv.rect(tail["right"], lambda i, j, w, h: None if j == h - 1 else WRAP[2 if j < 2 else 1])
    cv.rect(tail["left"], lambda i, j, w, h: WRAP[1 if j < 2 else 0])


def paint():
    cv = Canvas()
    paint_circlet(cv)
    paint_wisp(cv)
    paint_soul(cv)
    paint_cracks(cv)
    paint_broken_rib(cv)
    paint_wrap(cv)
    return cv


# ------------------------------------------------------------------------------------------------ Blockbench
def png_b64(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "winterworks/withered_commander/" + name))


def element(name, origin, cube, texture, n):
    u, v, x, y, z, w, h, d, inflate, mirror = cube
    to_x = origin[0] - x
    from_y = origin[1] - y - h
    from_z = origin[2] + z
    uv = faces(u, v, w, h, d)
    r = lambda k: [uv[k][0], uv[k][1], uv[k][0] + uv[k][2], uv[k][1] + uv[k][3]]  # noqa: E731
    return {
        "name": name, "box_uv": True, "rescale": False, "locked": False, "render_order": "default",
        "allow_mirror_modeling": True, "from": [to_x - w, from_y, from_z], "to": [to_x, from_y + h, from_z + d],
        "autouv": 0, "color": texture, "inflate": inflate, "origin": origin, "uv_offset": [u, v], "mirror_uv": mirror,
        "faces": {k2: {"uv": r(k), "texture": texture} for k2, k in (("north", "front"), ("east", "right"), ("south", "back"),
                                                                      ("west", "left"), ("up", "top"), ("down", "bottom"))},
        "type": "cube", "uuid": uid(name + "/" + str(n))}


def bbmodel(img):
    """A Blockbench `modded_entity` project: vanilla's wither skeleton (texture 1, vanilla's own, referred to by its
    resource location and not embedded) with the overlay's cubes in the same bones (texture 0, embedded)."""
    elements, outliner = [], []
    for bone, (p, vanilla, overlay) in BONES.items():
        origin = [-p[0], 24 - p[1], p[2]]
        g = {"name": bone, "origin": origin, "color": 0, "uuid": uid(bone), "export": True, "mirror_uv": False,
             "isOpen": True, "locked": False, "visibility": True, "autouv": 0, "rotation": [0, 0, 0], "children": []}
        for n, cube in enumerate(vanilla):
            elements.append(element(bone, origin, cube, 1, n))
            g["children"].append(elements[-1]["uuid"])
        for n, cube in enumerate(overlay):
            elements.append(element(bone + "_overlay", origin, cube, 0, n))
            g["children"].append(elements[-1]["uuid"])
        outliner.append(g)
    tex = {"folder": "", "particle": False, "use_as_default": False, "layers_enabled": False, "render_mode": "default",
           "render_sides": "auto", "frame_time": 1, "frame_order_type": "loop", "frame_order": "",
           "frame_interpolate": False, "visible": True, "internal": True, "saved": False}
    return {
        "meta": {"format_version": "4.10", "model_format": "modded_entity", "box_uv": True},
        "name": "withered_commander", "model_identifier": "withered_commander", "modded_entity_entity_class": "WitheredCommander",
        "modded_entity_version": "1.17", "modded_entity_flip_y": True, "visible_box": [0.85, 2.9, 0],
        "variable_placeholders": "", "variable_placeholder_buttons": [], "timeline_setups": [], "unhandled_root_fields": {},
        "resolution": {"width": 64, "height": 64}, "elements": elements, "outliner": outliner,
        "textures": [
            dict(tex, path="", name="withered_commander_overlay.png", namespace="winterworks", id="0", width=64, height=64,
                 uv_width=64, uv_height=64, uuid=uid("texture/overlay"), source=png_b64(img)),
            dict(tex, path="", name="wither_skeleton.png", namespace="minecraft", id="1", width=64, height=32,
                 uv_width=64, uv_height=32, internal=False, uuid=uid("texture/vanilla"),
                 relative_path=VANILLA_TEXTURE),
        ],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="also save the overlay and its glow 8x here")
    a = ap.parse_args()
    cv = paint()
    cv.img.save(os.path.join(TEX, "withered_commander_overlay.png"))
    cv.glow.save(os.path.join(TEX, "withered_commander_overlay_glow.png"))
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
