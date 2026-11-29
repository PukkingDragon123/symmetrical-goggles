"""Builds examples/turtle_shell_armor.json (the Turtle Shell chestplate, worn) and examples/turtle_shell_retreat.json
(the closed shell of the Retreat pose). Winterworks, Tides & Treasures.

    python examples/src/turtle_shell_armor.py [armor.json [retreat.json]]

The chestplate (round 2) is a real turtle shell: on the back a domed carapace built from **rotated scute plates**
(three vertebral scutes down the spine, three costal scutes a side, a ring of 18 marginal scutes tilted out round
the rim, a nuchal scute over the neck, the rim flaring over the hips), each scute painted with a dark seam, a lit
lip, growth rings and pale-green tortoiseshell flames over a dark core that shows in the seams; on the chest a cream
plastron in segments (gular plates at the neck, an anal plate at the waist). The retreat model is the same shell closed on the ground: a low dome on a
flat plastron, dark openings at the front, back and legs, and in the front opening the wearer's two round eyes
peeking out.

Units are Minecraft pixels, density 2.

turtle_shell_armor: bones carapace and plastron (unchanged), both roots with their pivot at the vanilla body's pivot (lowpix
(0, 24, 0) = Minecraft model (0, 0, 0)); the body box is x -4..4, y 12..24 (lowpix), z -2..2. Draw it in a Fabric
ArmorRenderer for turtle_shell_chestplate after `contextModel.body.translateAndRotate(pose)`, so it follows the body
(crouching included); nothing sits where the arms swing (x beyond +-4 only behind z = -2). Clip: idle (empty).

turtle_shell_retreat: bones shell (root, on the ground at the entity's feet), carapace and plastron (its children).
Clips: idle (4 s loop: the shell breathes), hit (0.4 s: it rocks and settles when a blocked hit lands).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump, osc, ring  # noqa: E402
from ocean_kit import RAMPS  # noqa: E402
import sea_life_kit  # noqa: E402,F401

ramps = {k: RAMPS[k] for k in ("carapace", "seam", "plastron", "skin", "sclera", "iris")}
RIM = {"light": 1, "dark": 1, "light_shift": 1.4, "dark_shift": -1.4, "outline": "dark"}
GRAIN = {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.6}


def seams(axis, period, faces, width=0.14, phase=0.0):
    return {"id": f"seams_{axis}_{'_'.join(faces)}", "op": "stripes", "axis": axis, "period": period, "width": width,
            "phase": phase, "ramp": "seam", "tone": 2.2, "faces": faces}


def scutes(size, stagger=True, tone=4.0, faces=None):
    """Horny plates: each scute lit at its top, a dark seam under it, a pale lip, a slightly different tone each."""
    layer = {"id": "scutes", "op": "scales", "along": "x", "size": list(size), "shape": "square", "gap": 0.5,
             "stagger": stagger, "ramp": "carapace", "tone": tone, "gradient": 1.8, "highlight": 1.3,
             "shadow": -3.0, "jitter": 0.7}
    if faces:
        layer["faces"] = faces
    return layer


styles = {
    # the marginal ring: small square scutes
    "marginal": {"ramp": "carapace", "tone": 3.6, "rim": RIM, "brush": {"off": True},
                 "layers": [GRAIN, scutes((2.0, 2.0), False, 3.6)]},
    # the costal scutes: big plates either side of the spine
    "costal": {"ramp": "carapace", "tone": 4.2, "rim": RIM, "brush": {"off": True},
               "layers": [GRAIN, scutes((4.25, 3.5), True, 4.2)]},
    # the vertebral row along the spine: three plates, a keel down the middle
    "vertebral": {"ramp": "carapace", "tone": 4.8, "rim": RIM, "brush": {"off": True},
                  "layers": [GRAIN, scutes((5.0, 8.0 / 3.0), False, 4.8),
                             {"id": "keel", "op": "band", "axis": "x", "from": -0.2, "to": 0.2, "shift": 0.8,
                              "faces": ["back"]}]},
    "plastron": {"ramp": "plastron", "tone": 3.4, "rim": RIM, "brush": {"flow": "x"},
                 "layers": [GRAIN, {"id": "midline", "op": "band", "axis": "x", "from": -0.07, "to": 0.07,
                                    "ramp": "seam", "tone": 1.0, "faces": ["front"]},
                            {"id": "across", "op": "stripes", "axis": "y", "period": 2.6, "width": 0.13, "phase": 0.2,
                             "ramp": "seam", "tone": 1.0, "faces": ["front", "left", "right"]}]},
    "dome": {"ramp": "carapace", "tone": 4.0, "rim": RIM, "brush": {"off": True},
             "layers": [GRAIN, scutes((3.5, 3.0), True, 4.0)]},
    "dome_top": {"ramp": "carapace", "tone": 4.6, "rim": RIM, "brush": {"off": True},
                 "layers": [GRAIN, scutes((4.0, 3.4), True, 4.6),
                            {"id": "keel", "op": "band", "axis": "x", "from": -0.2, "to": 0.2, "shift": 0.8,
                             "faces": ["top"]}]},
}


def armor_spec():
    """The chestplate, round 2: a domed carapace of rotated scute plates on the back (each scute painted with a seam,
    a lit lip, growth rings and pale-green flames), a ring of marginal scutes round it flaring over the hips and the
    neck, and a segmented cream plastron on the chest with gular and anal plates."""
    import math
    import random
    import numpy as np
    from sea_life_kit import frame_from, local_marks
    R = Rig(density=2, bone_style="core")
    part, bone = R.part, R.bone
    bone("carapace", None, at=(0, 24, 0))
    # the dome over the back: z = -2 at the body's back, bulging out to z = -2 - H
    A, Bh, YC, H = 6.0, 7.0, 17.75, 4.0

    def dome(x, y):
        s_ = max(0.0, 1 - (x / A) ** 2 - ((y - YC) / Bh) ** 2)
        z = -2.0 - H * math.sqrt(s_)
        n = np.array((x / A ** 2, (y - YC) / Bh ** 2, -max(-(z + 2.0), 0.3) / H ** 2))
        return np.array((x, y, z)), n / np.linalg.norm(n)

    # the dark core under the plates (it shows only in the seams)
    part("core", "carapace", [10, 13, 1.5], "core", centre=(0, 17.75, -2.75))
    part("core_hi", "carapace", [7, 10, 1.5], "core", centre=(0, 17.75, -4.0))
    part("core_top", "carapace", [4, 7, 1], "core", centre=(0, 17.75, -5.0))
    PL = []

    def plate(id, x, y, size, sink=0.4, style="scute"):
        p_, n = dome(x, y)
        c = p_ - n * (size[1] / 2 - sink)
        part(id, "carapace", size, style, at=c, centre=c, wrot=frame_from(n, (0, 1, 0)))
        PL.append(id)

    for k, y in enumerate((22.25, 17.75, 13.25)):
        plate(f"vertebral_{k}", 0.0, y, [4.5, 1, 4.5])
    for sd in (1, -1):
        for k, y in enumerate((21.0, 16.5, 12.5)):
            plate(f"costal_{'l' if sd > 0 else 'r'}{k}", sd * 3.6, y, [3.5, 1, 4.5])
    n_m = 18
    for k in range(n_m):
        th = 2 * math.pi * (k + 0.5) / n_m
        ox, oy = math.sin(th), math.cos(th)
        x, y = ox * A * 0.98, YC + oy * Bh * 0.98
        out = np.array((ox / A, oy / Bh, 0.0))
        out /= np.linalg.norm(out)
        n = out * 0.55 + np.array((0, 0, -0.84))
        n /= np.linalg.norm(n)
        c = np.array((x, y, -2.2)) + out * 0.2 - n * 0.25
        part(f"marginal_{k}", "carapace", [2.5, 1, 2], "marginal", at=c, centre=c, wrot=frame_from(n, out))
        PL.append(f"marginal_{k}")
    # the nuchal scute over the neck and a flared rim over the hips
    part("nuchal", "carapace", [4, 1, 2], "marginal", at=(0, 24.5, -2.8), centre=(0, 24.75, -3.0), rot=(-55, 0, 0))
    PL.append("nuchal")
    part("rear_flare", "carapace", [9, 1, 2.5], "marginal", at=(0, 11.0, -2.5), offset=(0, -0.5, -1.0),
         rot=(-28, 0, 0))
    PL.append("rear_flare")
    # the plastron: a cream chest plate (two gular plates at the neck, an anal plate at the waist)
    bone("plastron", None, at=(0, 24, 0))
    part("plastron_plate", "plastron", [8, 10.5, 1], "plastron", centre=(0, 17.75, 2.5))
    part("gular", "plastron", [5, 1.5, 1], "plastron", centre=(0, 23.5, 2.3), rot=(-12, 0, 0))
    part("anal", "plastron", [6, 1.5, 1], "plastron", centre=(0, 12.0, 2.3), rot=(12, 0, 0))
    key = {"S": "carapace:1", "s": "carapace:3", "L": "carapace:7", "l": "carapace:6", "g": "carapace:3",
           "A": "carapace:7", "F": "seam:3", "f": "seam:2", "R": "seam:1", "P": "seam:0", "p": "plastron:5"}
    rng = random.Random(5)

    def scute(pid, big):
        ang = [rng.uniform(0, 2 * math.pi) for _ in range(rng.randint(2, 4))]

        def fn(u, v, f, W, H):
            if f != "top":
                if f == "bottom":
                    return "."
                return "l" if v == 0 else "s"
            if not big and v == H - 1:
                return "R"
            if u in (0, W - 1) or v in (0, H - 1):
                return "S"
            if u == 1 or v == 1:
                return "L"
            du, dv = (u + 0.5 - W / 2) / (W / 2), (v + 0.5 - H / 2) / (H / 2)
            rd = max(abs(du), abs(dv))
            if rd < 0.3:
                return "A"
            th = math.atan2(dv, du)
            for a0 in ang:
                if abs((th - a0 + math.pi) % (2 * math.pi) - math.pi) < 0.16:
                    return "F" if rd < 0.6 else "f"
            if big and int(rd * W / 2) % 2 == 1:
                return "g"
            return "."
        local_marks(R, pid, fn, key)

    for pid in PL:
        scute(pid, pid.startswith(("vertebral", "costal")))

    def plast(u, v, f, W, H):
        if f != "front":
            return "."
        if abs(u + 0.5 - W / 2) < 0.6 or v in (0, H - 1) or u in (0, W - 1):
            return "P"
        if v % 5 == 0:
            return "P"
        if v % 5 == 1:
            return "p"
        return "."
    for pid in ("plastron_plate", "gular", "anal"):
        local_marks(R, pid, plast, key)
    st = dict(styles)
    st["core"] = {"ramp": "carapace", "tone": 1.2, "light": 0.2, "brush": {"off": True}, "dither": 0,
                  "rim": {"light": 0, "dark": 0}}
    st["scute"] = {"ramp": "carapace", "tone": 4.6, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
                   "layers": [GRAIN]}
    st["marginal"] = {"ramp": "carapace", "tone": 3.9, "rim": {"light": 0, "dark": 0}, "brush": {"off": True},
                      "layers": [GRAIN]}
    return {
        "name": "Turtle Shell Armor",
        "description": "The Winterworks Turtle Shell chestplate: a domed carapace of rotated scutes (growth rings, "
                       "pale-green flames, dark seams) ringed by marginal scutes on the back, a segmented cream "
                       "plastron on the chest. Minecraft pixel units, density 2.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": 2,
        "grounded": False,
        "budget": {"tris": 600, "colors": 40},
        "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.85, "gradient": 0.3, "ao": 0.0},
        "brush": {"flow": "vertical", "length": 1.5, "width": 0.5, "rough": 0.45, "overshoot": 0.3,
                  "textures": {"carapace": "scales", "plastron": "organic"}},
        "minecraft": {"fps": 12},
        "render": {"background": "#14262c", "hero": [-150, 18], "shadow": 0.0},
        "palette": {"ramps": ramps},
        "styles": st,
        "parts": R.P,
        "animations": {"idle": {"length": 1.0, "loop": True, "tracks": []}},
    }


HOLE_FRONT = ["..kkkkkkkk..", ".kkKKKKKKkk.", "kkKwEKKwEKkk", "kkKEEKKEEKkk", "kkKKKKKKKKkk"]
HOLE_BACK = ["..kkkk..", ".kKKKKk.", "kKKKKKKk"]
HOLE_LEG = [".kkkk.", "kKKKKk", "kKKKKk"]


def retreat_spec():
    R = Rig(density=2, bone_style="dome")
    part, bone = R.part, R.bone
    bone("shell", None, at=(0, 0, 0))
    bone("plastron", "shell", at=(0, 0, 0))
    part("plastron_plate", "plastron", [12, 1.5, 15], "plastron", centre=(0, 0.75, 0))
    bone("carapace", "shell", at=(0, 1.5, 0))
    part("rim", "carapace", [14, 2.5, 17], "rim", centre=(0, 2.75, 0))
    part("dome", "carapace", [12.5, 2, 15.5], "dome", centre=(0, 5.0, 0))
    part("dome_hi", "carapace", [10.5, 1.5, 13], "dome", centre=(0, 6.75, 0))
    part("crown", "carapace", [8, 1.5, 10], "dome_top", centre=(0, 8.25, 0))
    part("keel", "carapace", [3, 1, 6], "dome_top", centre=(0, 9.5, 0))
    st = dict(styles)
    st["rim"] = {"ramp": "carapace", "tone": 3.4, "rim": RIM, "brush": {"flow": "x"},
                 "layers": [GRAIN, scutes((2.0, 1.25), False, 3.4)],
                 "stamps": [{"face": "front", "at": "bottom", "art": HOLE_FRONT, "key": KEY},
                            {"face": "back", "at": "bottom", "art": HOLE_BACK, "key": KEY},
                            {"faces": ["left", "right"], "at": "bottom-left", "offset": [3, 0], "art": HOLE_LEG,
                             "key": KEY},
                            {"faces": ["left", "right"], "at": "bottom-right", "offset": [-3, 0], "art": HOLE_LEG,
                             "key": KEY}]}
    L = 4.0
    anim = {"idle": {"length": L, "loop": True,
                     "tracks": [osc("carapace", None, [0.0, 0.025, 0.0], 1, 0.0, ch="scale"),
                                osc("carapace", None, [0, 0.12, 0], 1, 0.0, ch="position")]},
            # a blocked hit: the shell rocks side to side and settles, the dome dips and springs back
            "hit": {"length": 0.4, "loop": False,
                    "tracks": [ring("carapace", 0.0, 6.0, freq=6, decay=8, axis=2, end=0.4),
                               {"part": "carapace", "channel": "position", "ease": "ease",
                                "keys": [[0, [0, 0, 0]], [0.06, [0, -0.3, 0]], [0.18, [0, 0.2, 0]],
                                         [0.4, [0, 0, 0]]]}]}}
    return {
        "name": "Turtle Shell Retreat",
        "description": "The Winterworks Turtle Shell Retreat pose: the shell closed on the ground, dark openings at "
                       "the front, back and legs, two round eyes peeking out. Minecraft pixel units, density 2.",
        "author": "lowpix example", "license": "CC0-1.0",
        "density": 2,
        "budget": {"tris": 120, "colors": 36},
        "light": {"dir": [-0.45, 1.0, 0.6], "strength": 0.85, "gradient": 0.3, "ao": 0.5, "ao_height": 3.0},
        "brush": {"flow": "horizontal", "length": 1.5, "width": 0.5, "rough": 0.45, "overshoot": 0.3,
                  "textures": {"carapace": "scales", "plastron": "organic"}},
        "minecraft": {"fps": 20},
        "render": {"background": "#14262c", "hero": [-30, 22], "shadow": 0.45},
        "palette": {"ramps": ramps},
        "styles": st,
        "parts": R.P,
        "animations": anim,
    }


KEY = {"k": "skin:1", "K": "skin:0", "w": "sclera:7", "E": "iris:0"}

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "examples", "turtle_shell_armor.json")
    b = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "examples", "turtle_shell_retreat.json")
    dump(armor_spec(), a)
    dump(retreat_spec(), b)
