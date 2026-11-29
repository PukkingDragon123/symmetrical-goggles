"""Builds the Winterworks pearl and shell blocks (Tides & Treasures, mods/winterworks/docs/OCEAN_UPDATE.md section 13):
examples/oyster_cluster.json (the oyster block's 16 looks), pearl_sprinkler.json, crab_burrow.json and
sea_glass_pebbles.json, and with --mod their block models and textures.

    python examples/src/ocean_farm_blocks.py                          # the specs
    python examples/src/ocean_farm_blocks.py --mod mods/winterworks   # + block models, textures

* **Pearl oysters** (the `oyster_cluster` block: 1-4 oysters placed like sea pickles, no bed under them): one rough
  pearl oyster per pearl stage and facing, painted once (growth lamellae round the hinge, radial rays, chalky flakes
  and lilac scales; a pearly inside with a bright nacre lip), then put together into the 16 block models
  `oyster_cluster_<oysters>_<stage>`, which share one small texture. Each opens as its pearl grows: shut (0), ajar
  with its pearly lip showing (1), ajar with a small pearl (2), gaping over a big pearl (3).
* **Shell decorations** (`moon_shell`, `conch_shell`, `turban_shell`, written to examples/hermit_crab_shells.json): the
  hermit crab's three shells as blocks, lying on their sides, the mouth to the south (what shears take off a crab).
* **Pearl Sprinkler** (two roots: standing, hanging): a copper sprinkler with verdigris in its seams, a squat head with
  four nozzles and a pearl set in a four-pronged crown.
* **Crab Burrow**: a low dome of damp packed sand with a dark entrance at the front, shell bits pressed into it and a
  little starfish on top.
* **Sea glass** (three roots: 1-3 pebbles): smooth frosted pebbles; one texture per colour (green, aqua, amber, white)
  on the same layout.

Units are Minecraft pixels, density 2 (32 x 32 texels a block face). Only boxes and cards, each turned about one axis by
22.5 or 45 degrees at most, so every part is a legal block-model element (ocean_kit.block_models).
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump  # noqa: E402
from ocean_kit import block_models, res_dir, write_json  # noqa: E402
from sea_life_kit import local_marks, marks  # noqa: E402

RAMPS = {
    # rough oyster shell: grey-brown with lavender in the shadows, chalky light; lilac scales
    "oyster": ["#2a2430", "#3b3340", "#4f4651", "#655a62", "#7c7073", "#958784", "#afa197", "#cabcaf", "#e2d7c8"],
    "lilac": ["#4a3a58", "#6a5478", "#8c7298", "#ad94b6", "#cbb6d0"],
    # nacre: iridescent pastel, lilac to aqua to pink-white
    "nacre": ["#5b5674", "#7d7b9c", "#a2a6c6", "#c0d2df", "#d8ebe8", "#eee6f0", "#fff6f4"],
    "pearl": ["#8a87a1", "#b1afc5", "#d3d3e2", "#eaebf1", "#f8f7f4", "#fffffd"],
    # shell grit and sand
    "grit": ["#5c4b37", "#78644a", "#95805e", "#ae9a74", "#c6b48c", "#dccda6", "#ece2c4"],
    "sand": ["#6a5638", "#86704a", "#a28b5d", "#baa472", "#d0bc88", "#e2d1a0", "#efe3bf"],
    "hole": ["#120c08", "#1d140d", "#2a1e14", "#3a2b1d"],
    "shellbit": ["#7d5f55", "#a07e70", "#c49f8d", "#dfc0ab", "#f2dccb", "#fff2e6"],
    "star": ["#6e2418", "#93321e", "#b84a28", "#d66a38", "#ea8f52", "#f6b47a"],
    # copper and its verdigris
    "copper": ["#33170e", "#532614", "#783a1c", "#9b5026", "#b96732", "#d38443", "#e6a463", "#f2c48f"],
    "verdigris": ["#1d3934", "#2b554b", "#3f7868", "#5a9d87", "#80bfa6"],
}
GLASS = {   # frosted sea glass ramps (dark -> light): soft, milky, never saturated
    "green": ["#20402e", "#2f5c40", "#457a55", "#61986c", "#82b487", "#a7cda4", "#cde5c8"],
    "aqua": ["#1d4148", "#2b5f66", "#40808a", "#5ea1a8", "#82bfc3", "#a9d8d8", "#d1eeec"],
    "amber": ["#4a2a0e", "#6c3f14", "#91591d", "#b5772a", "#cf9744", "#e3b86a", "#f2d79c"],
    "white": ["#5c6466", "#7b8485", "#9ba3a3", "#b9c0bd", "#d2d8d4", "#e6ebe7", "#f6f8f5"],
}
RIM = {"light": 1, "dark": 1, "light_shift": 1.3, "dark_shift": -1.2}
LIGHT = {"dir": [-0.45, 1.0, 0.6], "strength": 0.9, "gradient": 0.4, "ao": 0.4, "ao_height": 3.0}


def spec(name, desc, R, styles, ramps, roots_render=None):
    return {
        "name": name, "description": desc, "author": "lowpix example", "license": "CC0-1.0", "density": 2,
        "budget": {"tris": 900, "colors": 64}, "light": LIGHT,
        "brush": {"flow": "horizontal", "length": 1.2, "width": 0.5, "rough": 0.45, "overshoot": 0.2},
        "minecraft": {"fps": 12}, "render": {"background": "#20333d", "hero": [-30, 22], "shadow": 0.4},
        "palette": {"ramps": ramps}, "styles": styles, "parts": R.P,
        "animations": {"idle": {"length": 1.0, "loop": True, "tracks": []}},
    }


# ======================================================================= pearl oysters
# One pearl oyster, built once per pearl stage (0-3) and facing (the way its mouth opens: S, E, N, W), and the
# block's 1-4 oysters placed like sea pickles. Each oyster: a cupped lower valve (rough outside; its top face the
# pearly inside with a bright nacre lip round the margin), a flatter lid on a hinge at the back (rough, with a raised
# umbo; nacre underneath) that opens 0, 22.5, 22.5 and 45 degrees, and a pearl on the nacre at stages 2 and 3.
OYSTER_W, OYSTER_D = 5.5, 5.0             # across the hinge, hinge to mouth
FACINGS = {"S": (0, 1), "E": (1, 0), "N": (0, -1), "W": (-1, 0)}
# where the oysters sit in the block (block pixels from its centre) and which way each opens
ARRANGE = {1: [(0.0, 0.0, "S")],
           2: [(-2.75, 2.0, "S"), (2.75, -1.75, "E")],
           3: [(-3.0, 2.75, "S"), (3.25, 1.5, "E"), (-0.75, -3.25, "W")],
           4: [(-3.0, 3.0, "S"), (3.25, 2.5, "E"), (-3.25, -2.75, "W"), (2.75, -3.25, "N")]}
OPEN = {0: 0.0, 1: 22.5, 2: 22.5, 3: 45.0}
OYSTER_KEY = {}
for _ramp, _chars in (("oyster", "abcdefghi"), ("nacre", "ABCDEFG"), ("lilac", "lmn")):
    for _i, _c in enumerate(_chars):
        OYSTER_KEY[_c] = f"{_ramp}:{_i}"
_LN = np.array([-0.45, 1.0, 0.6]) / np.linalg.norm([-0.45, 1.0, 0.6])
_FN = {"front": (0, 0, 1), "back": (0, 0, -1), "right": (1, 0, 0), "left": (-1, 0, 0), "top": (0, 1, 0), "bottom": (0, -1, 0)}


def _hash(*v):
    return (math.sin(sum(a * b for a, b in zip(v, (12.9898, 78.233, 37.719)))) * 43758.5453) % 1.0


def oyster(R, root, cx, cz, facing, stage):
    """One oyster centred at (cx, cz) on the ground, its mouth toward `facing`; returns its paint jobs.

    The shell is built the way an oyster grows, in layers: the lower valve is two rough lamellae under a nacre floor
    with a rim round it (a real cup: the rim's inner faces are the pearly lip), a flake of an old lamella juts out at
    the mouth; the lid is three terraced plates (nacre underneath, the raised umbo by the hinge)."""
    part, bone = R.part, R.bone
    fx, fz = FACINGS[facing]
    W, D = OYSTER_W, OYSTER_D
    along_x = fx != 0           # the oyster's depth runs along x
    jit = [(round((_hash(len(facing) + k, stage + 0.37 * k, ord(facing[0])) - 0.5) * 2) * 0.25) for k in range(6)]

    def size(w, h, d):          # oyster-frame (across, up, along) -> world box size
        return [d, h, w] if along_x else [w, h, d]

    def at(a, y, b):            # oyster-frame (along the facing, up, across) -> world point
        return (cx + fx * a + (-fz) * b, y, cz + fz * a + fx * b)

    def off(a, y, b):           # an offset in the oyster frame -> world offset
        return (fx * a + (-fz) * b, y, fz * a + fx * b)

    p = lambda n: f"{root}_{n}"  # noqa: E731
    turn = 22.5 if jit[0] >= 0 else -22.5
    part(p("keel"), root, size(W - 1.0, 0.5, D - 1.0), "oyster_out", centre=at(0.0, 0.25, jit[0]), rot=(0, turn, 0))
    part(p("skirt"), root, size(W - 0.5, 0.5, D - 1.5), "oyster_frill", centre=at(0.25, 0.5, jit[1]), rot=(0, -turn, 0))
    part(p("layer"), root, size(W, 0.5, D), "oyster_out", centre=at(0.0, 0.75, 0.0))
    part(p("flake"), root, size(2.5, 0.5, 1.0), "oyster_frill", centre=at(D / 2 + 0.25, 0.75, 1.0 * (1 if jit[2] >= 0 else -1)))
    part(p("floor"), root, size(W - 0.5, 0.5, D - 0.5), "oyster_out", centre=at(0.0, 1.25, 0.0))
    # the rim round the floor: the cup's walls
    part(p("rim_f"), root, size(W - 0.5, 0.5, 0.5), "oyster_rim", centre=at(D / 2 - 0.5, 1.75, 0.0))
    part(p("rim_b"), root, size(W - 0.5, 0.5, 0.5), "oyster_rim", centre=at(-D / 2 + 0.5, 1.75, 0.0))
    for side in (1, -1):
        part(p(f"rim_{'l' if side > 0 else 'r'}"), root, size(0.5, 0.5, D - 2.0), "oyster_rim",
             centre=at(0.0, 1.75, side * (W / 2 - 0.5)))
    # the lid, on a hinge along the back edge
    ang = OPEN[stage]
    rot = (-ang * fz, 0, ang * fx) if ang else None
    bone(p("hinge"), root, at=at(-D / 2 + 0.25, 2.0, 0.0), rot=rot)
    part(p("lid"), p("hinge"), size(W - 0.5, 0.5, D - 0.5), "oyster_lid", rel=(0, 0, 0), offset=off((D - 0.5) / 2, 0.25, 0.0))
    part(p("lid_mid"), p("hinge"), size(W - 1.5, 0.5, D - 1.5), "oyster_out", rel=(0, 0, 0),
         offset=off((D - 1.5) / 2 + 0.25, 0.75, jit[3]))
    part(p("umbo"), p("hinge"), size(W - 3.0, 0.5, D - 3.0), "oyster_out", rel=(0, 0, 0),
         offset=off((D - 3.0) / 2 + 0.25, 1.25, jit[4]))
    if stage >= 2:
        sz = 1.0 if stage == 2 else 1.5
        part(p("pearl"), root, [sz, sz, sz], "pearl", centre=at(0.25, 1.5 + sz / 2, 0.0))
    hinge_pt = np.array(at(-D / 2 + 0.25, 2.0, 0.0))
    fvec, svec = np.array([fx, 0.0, fz]), np.array([-fz, 0.0, fx])

    def rough(pid):
        """The outside: a lit lamella edge along each layer's top, radial pale rays from the hinge, a few chalky flakes
        and lilac scales; the undersides shaded."""
        Rw = R.F[pid][0]

        def fn(x, y, z, face):
            n = Rw @ np.array(_FN[face], float)
            if n[1] < -0.5:
                return "."
            lit = float(n @ _LN)
            q = np.array([x, y, z]) - hinge_pt
            a, b = float(q @ fvec), float(q @ svec)
            th = math.atan2(b, max(a, 0.05))
            r = math.hypot(a, b)
            t = 4.0 + 1.5 * lit
            if n[1] > 0.5:   # a top face: growth rings round the hinge
                ring = (r * 0.8 + 0.3 * math.sin(th * 3.0 + r)) % 1.0
                if ring < 0.24:
                    t -= 1.3
            ray = abs(((th / math.pi) * 2.5 + 0.08 * r) % 1.0 - 0.5)
            if ray < 0.06:
                t += 1.1                                   # a pale radial ray
            if n[1] < 0.5:
                t += 0.6 * (y % 0.5 > 0.25) - 0.3          # each lamella lit along its top, shaded under
            if _hash(x * 2, y * 2, z * 2) > 0.975:
                t += 1.2                                   # a chalky flake
            if _hash(x * 2 + 5, y * 2, z * 2 - 3) > 0.985:
                return "lmn"[min(2, max(0, int(t / 3)))]   # a lilac scale
            return "abcdefghi"[int(min(8, max(0, round(t))))]
        return fn

    def nacre_face(face_name, lip_px=1):
        """A pearly inside: iridescent nacre in soft pastel bands, a bright lip round its margin."""
        def fn(u, v, face, Wt, Ht):
            if face != face_name:
                return "."
            e = min(u, v, Wt - 1 - u, Ht - 1 - v)
            if e < lip_px:
                return "G"
            band = (u * 0.55 + v * 0.4 + 0.7 * math.sin(v * 0.8 + u * 0.3)) % 3.0
            return "BCD"[int(band)]
        return fn

    def lip_faces(pid):
        """The rim: its top and inner faces pearly (the lip), its outer faces rough."""
        Rw, c = R.F[pid]
        centre = np.array(at(0.0, 0.0, 0.0))
        inner = []
        for fname, nv in _FN.items():
            n = Rw @ np.array(nv, float)
            if abs(n[1]) < 0.5 and float(n @ (centre - np.array(c))) > 0:
                inner.append(fname)

        def fn(u, v, face, Wt, Ht):
            if face == "top":
                return "g" if (u + v) % 4 else "h"
            if face in inner:
                return "GE"[min(1, v)]
            return "."
        return fn, tuple(inner) + ("top",)

    jobs = []
    for n in ("keel", "skirt", "layer", "flake", "floor", "lid_mid", "umbo"):
        jobs.append(("marks", p(n), rough(p(n)), ("front", "back", "left", "right", "top")))
    jobs.append(("marks", p("lid"), rough(p("lid")), ("front", "back", "left", "right", "top")))
    for n in ("rim_f", "rim_b", "rim_l", "rim_r"):
        jobs.append(("marks", p(n), rough(p(n)), ("front", "back", "left", "right")))
        fn, faces = lip_faces(p(n))
        jobs.append(("local", p(n), fn, faces))
    jobs.append(("local", p("floor"), nacre_face("top", 0), ("top",)))
    jobs.append(("local", p("lid"), nacre_face("bottom"), ("bottom",)))
    return jobs


def paint_oysters(R, jobs):
    for kind, pid, fn, faces in jobs:
        (marks if kind == "marks" else local_marks)(R, pid, fn, OYSTER_KEY, faces=faces)


OYSTER_STYLES = {
    "grit": {"ramp": "oyster", "tone": 4.0},
    "oyster_out": {"ramp": "oyster", "tone": 4.2, "rim": RIM, "brush": {"off": True}},
    "oyster_frill": {"ramp": "oyster", "tone": 5.0, "rim": RIM, "brush": {"off": True}},
    "oyster_lid": {"ramp": "oyster", "tone": 4.6, "rim": RIM, "brush": {"off": True}},
    "oyster_rim": {"ramp": "oyster", "tone": 4.4, "rim": RIM, "brush": {"off": True}},
    "pearl": {"ramp": "pearl", "tone": 3.6, "light": 1.1, "rim": {"light": 1, "dark": 1, "light_shift": 1.5, "dark_shift": -1.2},
              "brush": {"off": True}},
}
OYSTER_RAMPS = ("oyster", "nacre", "pearl", "lilac")


def oysters():
    """The block models' oysters: one root per (stage, facing), each centred on its own block (for block_models)."""
    R = Rig(density=2, bone_style="grit")
    roots, jobs = {}, []
    for stage in range(4):
        for j, f in enumerate(FACINGS):
            x0, z0 = j * 10.0, stage * 10.0
            root = f"o{stage}{f.lower()}"
            R.bone(root, None, at=(x0, 0, z0))
            roots[root] = (x0, z0)
            jobs += oyster(R, root, x0, z0, f, stage)
    paint_oysters(R, jobs)
    return R, roots, spec("Pearl Oysters", "Winterworks pearl oysters: one rough pearl oyster per pearl stage (rows: shut, "
                          "ajar, a small pearl, gaping over a big pearl) and facing (columns), from which the block's 1-4 "
                          "oyster models are put together (block models, density 2).", R, OYSTER_STYLES,
                          {k: RAMPS[k] for k in OYSTER_RAMPS})


def oyster_clusters():
    """A preview spec: the block's 16 looks (rows: 1-4 oysters, columns: pearl stages 0-3), as the game puts them
    together from oysters()."""
    R = Rig(density=2, bone_style="grit")
    jobs = []
    for n, spots in ARRANGE.items():
        for stage in range(4):
            x0, z0 = stage * 18.0, (n - 1) * 18.0
            root = f"c{n}{stage}"
            R.bone(root, None, at=(x0, 0, z0))
            for i, (dx, dz, f) in enumerate(spots):
                R.bone(f"{root}_{i}", root, at=(x0 + dx, 0, z0 + dz))
                jobs += oyster(R, f"{root}_{i}", x0 + dx, z0 + dz, f, stage)
    paint_oysters(R, jobs)
    sp = spec("Oyster Cluster", "Winterworks pearl oysters as placed: 1-4 rough pearl oysters to a block (rows), "
              "their pearls at each stage (columns): shut, ajar with the pearly lip showing, a small pearl, gaping "
              "over a big pearl (block models, density 2).", R, OYSTER_STYLES, {k: RAMPS[k] for k in OYSTER_RAMPS})
    sp["budget"]["tris"] = 6400     # sixteen blocks' worth side by side (the game draws one)
    return R, sp


def cluster_models(models, tex_ref):
    """The block models oyster_cluster_<n>_<stage>: each oyster's elements (from its (stage, facing) model) moved to its
    place in the block. The elements keep their UVs, so all 16 share the one small texture."""
    out = {}
    for n, spots in ARRANGE.items():
        for stage in range(4):
            els = []
            for dx, dz, f in spots:
                for el in models[f"o{stage}{f.lower()}"]["elements"]:
                    e = json.loads(json.dumps(el))
                    for k in ("from", "to"):
                        e[k] = [round(e[k][0] + dx, 4), e[k][1], round(e[k][2] + dz, 4)]
                    if "rotation" in e:
                        o = e["rotation"]["origin"]
                        e["rotation"]["origin"] = [round(o[0] + dx, 4), o[1], round(o[2] + dz, 4)]
                    for face in e.get("faces", {}).values():
                        face.pop("cullface", None)
                    els.append(e)
            out[f"oyster_cluster_{n}_{stage}"] = {"parent": "minecraft:block/block", "ambientocclusion": False,
                                                  "textures": {"particle": tex_ref, "tex": tex_ref}, "elements": els}
    return out


# ======================================================================= shell decorations
# The three hermit-crab shells as blocks (`moon_shell`, `conch_shell`, `turban_shell`: what shears take off a crab):
# the crab's own shell profiles (examples/src/hermit_crab.py), a little bigger, lying on their side with the apex to
# the north and the aperture to the south, turned on a lathe of plus-shaped slices round the axis (each a legal 0,
# 22.5 or 45 degree turn about z, cycling, so the corners spiral round the spire), with the same painted helical
# sutures, spiral bands, flames or cords, and the mouth on the base.
SHELL_KINDS = {"moon": "shell_moon", "conch": "shell_conch", "turban": "shell_turban"}
SHELL_SCALE = 1.2
SHELL_KEY = {}
_SHELL_CH = {"cream": "abcdefgh", "rust": "ABCDEF", "sand": "ijklmnop", "umber": "IJKLM", "olive": "qrstuvwxy",
             "tort": "QRSTU", "rose": "0123456", "nacre": "789!@#$", "hole": "%^&*"}
for _ramp, _chars in _SHELL_CH.items():
    for _i, _c in enumerate(_chars):
        SHELL_KEY[_c] = f"{_ramp}:{_i}"


def _crab():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import hermit_crab
    return hermit_crab


def _tone(ramp, base, light):
    chars = _SHELL_CH[ramp]
    return chars[int(min(len(chars) - 1, max(0, round(base + 1.7 * light - 0.3))))]


def shells():
    hc = _crab()
    R = Rig(density=2, bone_style="shell_base")
    roots = {}
    q = lambda v: max(0.5, round(v * SHELL_SCALE * 2) / 2)  # noqa: E731
    paint = []
    for i, (kind, sid) in enumerate(SHELL_KINDS.items()):
        tilt, yaw, roll, body_sl, spire, st = hc.SHELLS[sid]
        x0 = (i - 1) * 18.0
        roots[kind] = (x0, 0.0)
        R.bone(kind, None, at=(x0, 0, 0))
        # standing on its base, the spire up: slices up the axis, each two crossing bars at 0 and 45 degrees round y
        slices = list(body_sl) + [(w, h0, h1) for w, h0, h1 in spire]
        ids = []
        for k, (w, h0, h1) in enumerate(slices):
            c = (x0, SHELL_SCALE * (h0 + h1) / 2, 0.0)
            ln = q(h1 - h0)
            for j, turn in enumerate((0.0, 45.0)):
                sl = f"{kind}_sl{k}_{j}"
                hh = ln if j == 0 or ln <= 0.5 else ln - 0.5
                R.part(sl, kind, [q(w), hh, q(w * 0.5)], kind, at=c, rot=(0, turn, 0) if turn else None)
                R.part(sl + "_x", sl, [q(w * 0.5), hh, q(w)], kind, rel=(0, 0, 0))
                ids += [sl, sl + "_x"]
        wb = max(w for w, _, _ in body_sl)
        lip = {"moon": [3.5, 3.5, 0.5], "conch": [2.5, 4.0, 0.5], "turban": [3.5, 3.0, 0.5]}[st]
        R.part(f"{kind}_lip", kind, lip, kind, centre=(x0 + 0.5, lip[1] / 2 + 0.5, q(wb) / 2 + 0.2))
        if st == "conch":
            R.part("conch_flare", kind, [0.5, 4.0, 3.5], kind, centre=(x0 - q(wb) / 2 - 0.1, 2.75, 1.25), rot=(0, 0, -22.5))
            ids.append("conch_flare")
            for j in range(8):
                a = j * 45.0
                rr = q(2.6)
                R.part(f"conch_knob{j}", kind, [1.0, 1.0, 1.0], kind, centre=(x0 + rr * math.sin(math.radians(a)),
                       SHELL_SCALE * 4.1, rr * math.cos(math.radians(a))), rot=(0, 45.0, 0) if j % 2 else None)
                ids.append(f"conch_knob{j}")
        elif st == "moon":
            R.part("moon_callus", kind, [1.5, 2.5, 1.0], "moon_callus", centre=(x0 - 1.5, 1.75, q(wb) / 2 - 0.25))
        tops = [body_sl[-1][2]] + [h1 for _, _, h1 in spire[:-1]]
        heights = [body_sl[-1][2]] + [h1 - h0 for _, h0, h1 in spire]
        paint.append((kind, st, ids, (x0, 0.0, 0.0), tops, heights, spire[-1][2]))

    def pattern(st, axis, tops, heights, apex, pid):
        Rw = R.F[pid][0]

        def whorl_at(h, th):
            k = 0
            for i, t in enumerate(tops):
                if h > t + 0.35 * heights[i + 1] * (th / math.pi):
                    k = i + 1
            lo = 0.0 if k == 0 else tops[k - 1] + 0.35 * heights[k] * (th / math.pi)
            hi = (tops[k] + 0.35 * heights[min(k + 1, len(heights) - 1)] * (th / math.pi)) if k < len(tops) else apex
            return k, (h - lo) / max(0.25, hi - lo)

        def fn(x, y, z, face):
            n = Rw @ np.array(_FN[face], float)
            L = float(n @ _LN)
            h = y / SHELL_SCALE
            th = math.atan2(x - axis[0], z - axis[2])
            if h < 0.3:
                return "."
            k, u = whorl_at(h, th)
            seam = 0.25 / max(0.75, heights[k])
            if k > 0 and u < seam:
                return _tone({"moon": "rust", "conch": "umber", "turban": "tort"}[st], 0.6, 0.0)
            if k > 0 and u < 2.2 * seam:
                return _tone({"moon": "cream", "conch": "sand", "turban": "olive"}[st], 6.4, L)
            if st == "moon":
                f = (th / (2 * math.pi)) * 9 + 0.22 * math.sin(u * 5.0 + k * 1.7) + 0.08 * math.sin(h * 3.1)
                w = 0.34 * (1.0 - 0.65 * u) if k > 0 else 0.32 * min(1.0, u * 1.6)
                return _tone("rust", 3.6, L) if (f % 1.0) < w else "."
            if st == "conch":
                if 0.45 < u < 0.6 or (k == 0 and (0.16 < u < 0.24 or 0.74 < u < 0.8)):
                    return _tone("umber", 3.2, L)
                if k == 0 and (u * heights[k] * 2.5) % 1.0 < 0.3:
                    return _tone("sand", 4.2, L)
                return "."
            cord = (u * heights[k] * 1.6) % 1.0
            if cord < 0.2:
                return _tone("olive", 2.6, L)
            if cord < 0.4:
                return _tone("olive", 5.8, L)
            return "."
        return fn

    def mouth(ramp, lip_tone):
        def fn(u, v, face, Wt, Ht):
            if face != "front":
                return "."
            cx, cy = (Wt - 1) / 2.0, (Ht - 1) / 2.0
            dx, dy = (u - cx) / (Wt / 2.0), (v - cy) / (Ht / 2.0)
            d = math.hypot(dx, dy)
            if d > 1.02:
                return "."
            if d > 0.72:
                return _tone(ramp, lip_tone + (0.6 if dx < 0 else -0.4), 0.0)
            return _SHELL_CH["hole"][min(3, int((1.0 - d) * 2.0 + (0 if dy < 0 else 1)))]
        return fn

    for kind, st, ids, axis, tops, heights, apex in paint:
        for pid in ids:
            marks(R, pid, pattern(st, axis, tops, heights, apex, pid), SHELL_KEY)
        ramp, tone = {"moon": ("cream", 6.2), "conch": ("rose", 4.8), "turban": ("nacre", 5.0)}[st]
        local_marks(R, f"{kind}_lip", mouth(ramp, tone), SHELL_KEY, faces=("front",))
    if "conch_flare" in R.F:
        local_marks(R, "conch_flare", lambda u, v, f, W, H: _tone("rose", 4.6, 0.0), SHELL_KEY, faces=("right",))
    st_ = {k: v for k, v in hc.styles.items() if k in ("moon", "conch", "turban", "moon_callus")}
    st_["shell_base"] = {"ramp": "cream", "tone": 5.0}
    ramps = {k: hc.RAMPS[k] for k in _SHELL_CH}
    sp = spec("Hermit Crab Shells", "Winterworks shell decorations: the hermit crab's moon shell, whelk and green turban, "
              "lying on their sides (block models, density 2).", R, st_, ramps)
    sp["budget"]["tris"] = 1800     # three blocks side by side
    return R, roots, sp


# ======================================================================= pearl sprinkler
def sprinkler():
    R = Rig(density=2, bone_style="copper")
    part, bone = R.part, R.bone
    roots = {"standing": (-10.0, 0.0), "hanging": (10.0, 0.0)}

    def head(root, x0, y, down):
        """The sprinkler head round height y (its drum's bottom), the pearl crown above it (or below, hanging)."""
        p = lambda n: f"{root}_{n}"  # noqa: E731
        part(p("drum"), root, [7, 2, 7], "copper", centre=(x0, y + 1.0, 0))
        part(p("drum_cap"), root, [5.5, 0.5, 5.5], "copper_bright", centre=(x0, y - 0.25 if down else y + 2.25, 0))
        for k, (dx, dz) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            size = [2.5, 1, 1] if dx else [1, 1, 2.5]
            part(p(f"nozzle{k}"), root, size, "nozzle", centre=(x0 + dx * 4.25, y + 1.0, dz * 4.25))
        s = -1 if down else 1
        cy = y - 2.0 if down else y + 4.0
        part(p("pearl"), root, [2, 2, 2], "pearl", centre=(x0, cy, 0))
        for k, (dx, dz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
            part(p(f"prong{k}"), root, [0.5, 1.5, 0.5], "copper_bright", centre=(x0 + dx * 1.0, cy - s * 0.5, dz * 1.0))
        part(p("seat"), root, [3, 0.5, 3], "copper_dark", centre=(x0, y - 0.75 if down else y + 2.75, 0))

    x0 = roots["standing"][0]
    bone("standing", None, at=(x0, 0, 0))
    part("standing_base", "standing", [8, 1.5, 8], "copper_dark", centre=(x0, 0.75, 0))
    part("standing_foot", "standing", [6, 1, 6], "copper", centre=(x0, 2.0, 0))
    part("standing_pipe", "standing", [2.5, 6.5, 2.5], "pipe", centre=(x0, 5.75, 0))
    part("standing_collar", "standing", [4, 1, 4], "copper_bright", centre=(x0, 8.5, 0))
    head("standing", x0, 9.0, False)
    x1 = roots["hanging"][0]
    bone("hanging", None, at=(x1, 0, 0))
    part("hanging_mount", "hanging", [6, 1, 6], "copper_dark", centre=(x1, 15.5, 0))
    part("hanging_pipe", "hanging", [2.5, 4, 2.5], "pipe", centre=(x1, 13.0, 0))
    part("hanging_collar", "hanging", [4, 1, 4], "copper_bright", centre=(x1, 10.5, 0))
    head("hanging", x1, 8.0, True)
    patina = {"id": "patina", "op": "patches", "scale": 0.7, "threshold": 0.7, "ramp": "verdigris", "tone": 2.6,
              "bevel": {"shadow": 1, "highlight": 0}}
    styles = {
        "copper": {"ramp": "copper", "tone": 4.6, "rim": RIM, "layers": [patina,
                                                                       {"id": "grain", "op": "noise", "scale": 1.0, "amount": 0.5}]},
        "copper_dark": {"ramp": "copper", "tone": 3.6, "rim": RIM, "layers": [dict(patina, threshold=0.64),
                                                                            {"id": "panel", "op": "panel", "inset": 1, "shift": -0.8,
                                                                             "highlight": 0.8, "shadow": -0.8, "min_size": 5}]},
        "copper_bright": {"ramp": "copper", "tone": 5.6, "rim": RIM},
        "pipe": {"ramp": "copper", "tone": 4.2, "rim": RIM, "layers": [
            {"id": "bands", "op": "stripes", "axis": "y", "period": 2.0, "width": 0.18, "shift": 1.2, "faces": ["sides"]},
            dict(patina, threshold=0.72)]},
        "nozzle": {"ramp": "copper", "tone": 5.0, "rim": RIM, "layers": [
            {"id": "hole", "op": "rect", "rect": [0.25, 0.25, 0.75, 0.75], "ramp": "verdigris", "tone": 0.4,
             "faces": ["front", "back", "left", "right"]}]},
        "pearl": {"ramp": "pearl", "tone": 3.6, "rim": {"light": 1, "dark": 1, "light_shift": 1.5, "dark_shift": -1.2},
                  "brush": {"off": True}},
    }
    return R, roots, spec("Pearl Sprinkler", "Winterworks Pearl Sprinkler: a copper sprinkler with four nozzles and a "
                          "pearl in a pronged crown, standing and hanging (block models, density 2).", R, styles,
                          {k: RAMPS[k] for k in ("copper", "verdigris", "pearl")})


# ======================================================================= crab burrow
STAR = ["...s...", "..sSs..", "sssSsss", ".sSSSs.", "..sSs..", ".ss.ss.", "ss...ss"]


def burrow():
    R = Rig(density=2, bone_style="sand")
    part, bone, card = R.part, R.bone, R.card
    bone("burrow", None, at=(0, 0, 0))
    # a low dome of packed sand: nested boxes (a stepped chamfer all round, no stairs)
    part("mound", "burrow", [14, 3, 13], "sand", centre=(0, 1.5, -0.5))
    part("mound_y", "burrow", [11, 5, 10], "sand", centre=(0, 2.5, -1.0))
    part("mound_z", "burrow", [12, 4, 12], "sand_wet", centre=(0, 2.0, -0.5))
    part("crown", "burrow", [7, 6, 6], "sand", centre=(0, 3.0, -1.5))
    # the entrance: a dark mouth in the front, a lip of sand over it
    part("mouth", "burrow", [5, 3, 1], "hole", centre=(0, 1.5, 5.6))
    part("lip", "burrow", [6.5, 1, 2], "sand_wet", centre=(0, 3.5, 5.25))
    part("ramp", "burrow", [5, 0.5, 2.5], "sand_wet", centre=(0, 0.25, 7.0))
    for k, (x, y, z, r) in enumerate(((4.5, 3.25, 1.5, 22.5), (-5.0, 2.75, -2.0, 45), (2.0, 5.25, -3.5, 0),
                                      (-3.0, 4.25, 2.5, 22.5))):
        part(f"bit{k}", "burrow", [1.5, 0.5, 1], "bit", centre=(x, y, z), rot=(0, r, 0))
    card("star", "burrow", STAR, "star", plane="xz", at=(-1.5, 6.05, -2.0))
    styles = {
        "sand": {"ramp": "sand", "tone": 3.8, "rim": RIM, "layers": [
            {"id": "grain", "op": "noise", "scale": 0.6, "amount": 1.0},
            {"id": "flecks", "op": "patches", "scale": 0.5, "threshold": 0.66, "ramp": "shellbit", "tone": 4.2}]},
        "sand_wet": {"ramp": "sand", "tone": 3.0, "rim": RIM, "layers": [
            {"id": "grain", "op": "noise", "scale": 0.6, "amount": 1.0},
            {"id": "damp", "op": "gradient", "axis": "y", "amount": 1.0}]},
        "hole": {"ramp": "hole", "tone": 1.0, "light": 0.3, "brush": {"off": True}},
        "bit": {"ramp": "shellbit", "tone": 3.8, "rim": RIM},
        "star": {"ramp": "star", "tone": 3, "light": 0.3, "brush": {"off": True}, "art_key": {"s": "star:3", "S": "star:5"}},
    }
    return R, {"burrow": (0.0, 0.0)}, spec("Crab Burrow", "Winterworks Crab Burrow: a low dome of packed sand with a dark "
                                           "entrance, shell bits and a starfish (block model, density 2).", R, styles,
                                           {k: RAMPS[k] for k in ("sand", "hole", "shellbit", "star")})


# ======================================================================= sea glass
def pebbles(colour="green"):
    R = Rig(density=2, bone_style="glass")
    part, bone = R.part, R.bone
    roots = {}
    stones = [((0.5, 0.5), [4, 1, 3], 22.5), ((-3.0, -2.5), [3, 1, 2.5], -45), ((3.0, -3.0), [3, 1, 2], 0)]
    for n in (1, 2, 3):
        x0 = (n - 2) * 16.0
        root = f"pile{n}"
        roots[root] = (x0, 0.0)
        bone(root, None, at=(x0, 0, 0))
        for k, ((x, z), size, r) in enumerate(stones[:n]):
            part(f"{root}_stone{k}", root, size, "glass", centre=(x0 + x, 0.5, z), rot=(0, r, 0))
            part(f"{root}_dome{k}", root, [size[0] - 1, 0.5, size[2] - 1], "glass_top", centre=(x0 + x, 1.25, z), rot=(0, r, 0))
    styles = {
        "glass": {"ramp": "glass", "tone": 3.6, "light": 0.8, "rim": {"light": 1, "dark": 1, "light_shift": 1.2, "dark_shift": -1.0},
                  "brush": {"off": True}, "layers": [{"id": "frost", "op": "noise", "scale": 0.5, "amount": 0.6}]},
        "glass_top": {"ramp": "glass", "tone": 4.8, "light": 0.8, "rim": {"light": 1, "dark": 0, "light_shift": 1.3},
                      "brush": {"off": True}},
    }
    return R, roots, spec("Sea Glass Pebbles", f"Winterworks sea glass ({colour}): one, two and three smooth frosted "
                          "pebbles (block models, density 2).", R, styles, {"glass": GLASS[colour]})


def export(sp, roots, name, tex_name, res, models_as):
    tex, _, models, _ = block_models(sp, roots, f"winterworks:block/{tex_name}", tex_name)
    tex.save(os.path.join(res, "textures", "block", tex_name + ".png"))
    for root, model_name in models_as.items():
        write_json(os.path.join(res, "models", "block", model_name + ".json"), models[root], compact=True)
    print(name, tex.size, {k: len(v["elements"]) for k, v in models.items()})


if __name__ == "__main__":
    args = sys.argv[1:]
    mod = args[args.index("--mod") + 1] if "--mod" in args else None
    ex = os.path.join(ROOT, "examples")
    R, csp = oyster_clusters()
    dump(csp, os.path.join(ex, "oyster_cluster.json"))
    R, hroots, hsp = shells()
    dump(hsp, os.path.join(ex, "hermit_crab_shells.json"))
    R, sroots, ssp = sprinkler()
    dump(ssp, os.path.join(ex, "pearl_sprinkler.json"))
    R, broots, bsp = burrow()
    dump(bsp, os.path.join(ex, "crab_burrow.json"))
    R, proots, psp = pebbles("green")
    dump(psp, os.path.join(ex, "sea_glass_pebbles.json"))
    if mod:
        res = res_dir(mod)
        _, oroots, osp = oysters()
        tex, _, omodels, _ = block_models(osp, oroots, "winterworks:block/oyster_cluster", "oyster_cluster")
        tex.save(os.path.join(res, "textures", "block", "oyster_cluster.png"))
        for name, model in cluster_models(omodels, "winterworks:block/oyster_cluster").items():
            write_json(os.path.join(res, "models", "block", name + ".json"), model, compact=True)
        print("oyster_cluster", tex.size, {k: len(v["elements"]) for k, v in omodels.items()})
        export(hsp, hroots, "hermit_crab_shells", "hermit_crab_shells", res, {k: f"{k}_shell" for k in SHELL_KINDS})
        export(ssp, sroots, "pearl_sprinkler", "pearl_sprinkler", res, {"standing": "pearl_sprinkler", "hanging": "pearl_sprinkler_hanging"})
        export(bsp, broots, "crab_burrow", "crab_burrow", res, {"burrow": "crab_burrow"})
        for c in GLASS:
            _, roots, sp = pebbles(c)
            export(sp, roots, f"{c}_sea_glass", f"{c}_sea_glass_pebbles", res, {f"pile{n}": f"{c}_sea_glass_{n}" for n in (1, 2, 3)})
