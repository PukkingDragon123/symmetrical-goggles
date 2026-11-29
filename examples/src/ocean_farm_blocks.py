"""Builds the Winterworks pearl and shell blocks (Tides & Treasures, mods/winterworks/docs/OCEAN_UPDATE.md section 13):
examples/oyster_cluster.json, pearl_sprinkler.json, crab_burrow.json and sea_glass_pebbles.json, and with --mod their
block models and textures.

    python examples/src/ocean_farm_blocks.py                          # the four specs
    python examples/src/ocean_farm_blocks.py --mod mods/winterworks   # + block models, textures

* **Oyster cluster** (four roots, one per pearl stage 0-3): a clump of rough, ring-ridged pearl oysters on a bed of shell
  grit. The big oyster in front opens as its pearl grows: shut (0), ajar with its nacre showing (1), ajar with a small
  pearl (2), gaping wide over a big pearl (3).
* **Pearl Sprinkler** (two roots: standing, hanging): a copper sprinkler with verdigris in its seams, a squat head with
  four nozzles and a pearl set in a four-pronged crown.
* **Crab Burrow**: a low dome of damp packed sand with a dark entrance at the front, shell bits pressed into it and a
  little starfish on top.
* **Sea glass** (three roots: 1-3 pebbles): smooth frosted pebbles; one texture per colour (green, aqua, amber, white)
  on the same layout.

Units are Minecraft pixels, density 2 (32 x 32 texels a block face). Only boxes and cards, each turned about one axis by
22.5 or 45 degrees at most, so every part is a legal block-model element (ocean_kit.block_models).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hex_kit import ROOT, Rig, dump  # noqa: E402
from ocean_kit import block_models, res_dir, write_json  # noqa: E402

RAMPS = {
    # rough oyster shell: grey-brown with lavender in the shadows, chalky light
    "oyster": ["#2a2430", "#3b3340", "#4f4651", "#655a62", "#7c7073", "#958784", "#afa197", "#cabcaf", "#e2d7c8"],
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


# ======================================================================= oyster cluster
def oysters():
    R = Rig(density=2, bone_style="grit")
    part, bone = R.part, R.bone
    roots = {}
    for stage in range(4):
        x0 = (stage - 1.5) * 18.0
        root = f"stage{stage}"
        roots[root] = (x0, 0.0)
        bone(root, None, at=(x0, 0, 0))
        p = lambda n: f"{root}_{n}"  # noqa: E731
        # the grit bed and a few shell bits
        part(p("bed"), root, [11, 1, 10], "grit", centre=(x0, 0.5, 0))
        part(p("bed_top"), root, [7.5, 0.5, 7], "grit", centre=(x0 - 0.5, 1.25, -0.5))
        for k, (bx, bz, r) in enumerate(((4.5, 3.5, 0), (-4.5, 3.75, 45), (-1.0, -4.25, 22.5))):
            part(p(f"bit{k}"), root, [1.5, 0.5, 1], "bit", centre=(x0 + bx, 1.25, bz), rot=(0, r, 0))
        # the oysters behind: shut, one leaning on the big one, one flat and turned
        for name, size, c, r in (("back_l", [4.5, 2, 3.5], (x0 - 3.25, 2.25, -2.25), (0, 0, 22.5)),
                                 ("back_r", [4, 2, 3], (x0 + 3.0, 2.0, -2.75), (0, 45, 0)),
                                 ("small", [3, 1.5, 2.5], (x0 - 3.25, 1.75, 2.75), (0, 22.5, 0))):
            part(p(name), root, size, "oyster_side", centre=c, rot=r)
            part(p(name + "_cap"), p(name), [size[0] - 1.5, 0.5, size[2] - 1], "oyster_lid", rel=(0, size[1] / 2 + 0.25, 0))
        # the big oyster: its lower valve, the nacre inside it, the lid on a hinge at the back
        part(p("valve"), root, [6.5, 1.5, 5.5], "oyster", centre=(x0 + 0.75, 2.25, 0.75))
        open_deg = {0: 0, 1: -22.5, 2: -22.5, 3: -45}[stage]
        if stage > 0:
            part(p("nacre"), root, [5.5, 0.5, 4.5], "nacre", centre=(x0 + 0.75, 3.25, 0.75))
        hinge = (x0 + 0.75, 3.0, -2.0)
        bone(p("hinge"), root, at=hinge, rot=(open_deg, 0, 0))
        part(p("lid"), p("hinge"), [6.5, 1, 5.5], "oyster_lid", rel=(0, 0, 0), offset=(0, 0.5, 2.75))
        part(p("lid_cap"), p("hinge"), [5, 0.5, 4], "oyster_side", rel=(0, 0, 0), offset=(0, 1.25, 2.5))
        if stage >= 2:
            size = 1.0 if stage == 2 else 1.5
            part(p("pearl"), root, [size, size, size], "pearl", centre=(x0 + 0.75, 3.5 + size / 2, 1.25))
    rings = {"id": "rings", "op": "stripes", "axis": "z", "period": 0.75, "width": 0.3, "shift": -1.1, "wobble": 0.35,
             "faces": ["top", "sides"]}
    styles = {
        "grit": {"ramp": "grit", "tone": 3.4, "rim": RIM, "layers": [
            {"id": "grain", "op": "noise", "scale": 0.7, "amount": 1.0},
            {"id": "flecks", "op": "patches", "scale": 0.6, "threshold": 0.62, "ramp": "shellbit", "tone": 4.0}]},
        "bit": {"ramp": "shellbit", "tone": 3.6, "rim": RIM},
        "oyster": {"ramp": "oyster", "tone": 4.0, "rim": RIM, "layers": [
            rings, {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.8},
            {"id": "lilac", "op": "patches", "scale": 1.0, "threshold": 0.6, "shift": 0.8}]},
        "oyster_side": {"ramp": "oyster", "tone": 3.6, "rim": RIM, "layers": [
            dict(rings, axis="x"), {"id": "seam", "op": "band", "axis": "y", "from": -0.15, "to": 0.12, "shift": -1.6,
                                    "faces": ["sides"]},
            {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.8}]},
        "oyster_lid": {"ramp": "oyster", "tone": 4.6, "rim": RIM, "layers": [
            rings, {"id": "grain", "op": "noise", "scale": 0.8, "amount": 0.9},
            {"id": "inside", "op": "fill", "ramp": "nacre", "tone": 3.6, "faces": ["bottom"]}]},
        "nacre": {"ramp": "nacre", "tone": 3.8, "light": 0.6, "rim": {"light": 1, "dark": 0, "light_shift": 1.5},
                  "layers": [{"id": "sheen", "op": "stripes", "axis": [1, 0, 0.6], "period": 1.25, "width": 0.4, "shift": 1.2,
                              "wobble": 0.4}]},
        "pearl": {"ramp": "pearl", "tone": 3.6, "rim": {"light": 1, "dark": 1, "light_shift": 1.5, "dark_shift": -1.2},
                  "brush": {"off": True}},
    }
    return R, roots, spec("Oyster Cluster", "Winterworks oyster cluster: four pearl stages of a clump of ring-ridged "
                          "pearl oysters on a grit bed (block models, density 2).", R, styles,
                          {k: RAMPS[k] for k in ("oyster", "nacre", "pearl", "grit", "shellbit")})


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
    R, oroots, osp = oysters()
    dump(osp, os.path.join(ex, "oyster_cluster.json"))
    R, sroots, ssp = sprinkler()
    dump(ssp, os.path.join(ex, "pearl_sprinkler.json"))
    R, broots, bsp = burrow()
    dump(bsp, os.path.join(ex, "crab_burrow.json"))
    R, proots, psp = pebbles("green")
    dump(psp, os.path.join(ex, "sea_glass_pebbles.json"))
    if mod:
        res = res_dir(mod)
        export(osp, oroots, "oyster_cluster", "oyster_cluster", res, {f"stage{n}": f"oyster_cluster_{n}" for n in range(4)})
        export(ssp, sroots, "pearl_sprinkler", "pearl_sprinkler", res, {"standing": "pearl_sprinkler", "hanging": "pearl_sprinkler_hanging"})
        export(bsp, broots, "crab_burrow", "crab_burrow", res, {"burrow": "crab_burrow"})
        for c in GLASS:
            _, roots, sp = pebbles(c)
            export(sp, roots, f"{c}_sea_glass", f"{c}_sea_glass_pebbles", res, {f"pile{n}": f"{c}_sea_glass_{n}" for n in (1, 2, 3)})
