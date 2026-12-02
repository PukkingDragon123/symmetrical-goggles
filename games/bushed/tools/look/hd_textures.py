#!/usr/bin/env python3
"""BUSHED photoreal HD textures (round 7 look pass): Poly Haven CC0 photoscans -> seamless, full-colour PBR sets for
the terrain (albedo + height, normal, roughness, AO) and the tree bark. No palette quantisation, no pixel grid, no
stylisation: the scan as shot, only graded to sit together and with the very-low-frequency blotches evened out so
the tiling does not show. (PAINT > 0 brings back the softly painted variant of the first round-7 pass.)

    cd /home/user/symmetrical-goggles
    python games/bushed/tools/look/hd_textures.py            # everything
    python games/bushed/tools/look/hd_textures.py terrain    # one group (terrain | bark)
    python games/bushed/tools/look/hd_textures.py moss rock  # some names

Albedo: diffuse x (cavity) AO -> part of the very-low-frequency light/dark removed (less visible tiling) -> grade ->
exact 2:1 box downsample (stays seamless) -> a light Kuwahara pass blended with the photo (noise settles into painted
shapes, the structure stays) -> a gentle local-contrast lift. JPEG, sRGB. Normals: OpenGL (+Y), box-downsampled and
renormalised, JPEG. Height (terrain only, for height blending): Poly Haven displacement where it exists, else
luminance; grey JPEG.

Writes public/assets/textures/terrain_hd/<name>_{albedo,normal,height}.jpg + index.json and
public/assets/textures/trees/bark_<species>_hd{,_n}.jpg (+ bark_hd.json). Downloads are cached in out/bushed/texdl.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import make_textures as mt  # noqa: E402  (fetch / info / load / blur_wrap / box_down / grade / flatten_lowfreq)

OUT = os.path.join(HERE, "..", "..", "public", "assets", "textures")

# name: (Poly Haven id, tile metres, px, grade (sat, bright, tint), paint 0..1, opts)
TERRAIN: dict[str, tuple] = {
    "needles": ("forest_leaves_04", 2.2, 1024, (1.0, 0.86, (1.0, 0.95, 0.88)), 0.55, {}),
    "leaves": ("leaves_forest_ground", 2.6, 1024, (0.86, 0.86, (1.0, 0.94, 0.88)), 0.5, {}),
    "moss": ("forest_leaves_02", 2.0, 1024, (1.15, 0.92, (0.92, 1.06, 0.8)), 0.6, {}),
    "grass": ("forrest_ground_01", 2.0, 1024, (1.08, 0.95, (0.98, 1.02, 0.9)), 0.55, {}),
    "dirt": ("forest_ground_04", 2.0, 1024, (1.0, 0.9, (1.0, 0.96, 0.9)), 0.5, {}),
    "mud": ("mud_forest", 1.6, 1024, (1.0, 0.95, (1.0, 0.97, 0.94)), 0.45, {}),
    "gravel": ("gravel_ground_01", 2.0, 1024, (0.95, 0.92, (1.0, 0.98, 0.95)), 0.4, {}),
    "rock": ("rock_08", 2.0, 1024, (1.0, 0.78, (0.98, 0.97, 1.0)), 0.55, {}),
    "lichen": ("mossy_rock", 2.2, 1024, (1.0, 0.9, (1.0, 1.0, 0.95)), 0.55, {}),
    "pebbles": ("river_small_rocks", 2.0, 1024, (1.0, 0.92, (1.0, 0.98, 0.95)), 0.45, {}),
    "mudruts": ("muddy_tracks", 2.25, 1024, (0.8, 1.1, (1.0, 0.98, 0.96)), 0.45, {}),
}
# road strip (synthesised): gravel, packed-dirt ruts, grassy crown
ROAD = dict(name="roadruts", tile=4.0, px=1024, gravel="gravel_ground_01", dirt="gravel_ground_01", grass="forrest_ground_01")

# bark: species -> (Poly Haven id, grade, paint, texels per metre)
BARK: dict[str, tuple] = {
    "spruce": ("bark_brown_02", (0.8, 0.92, (0.98, 0.96, 0.96)), 0.5, 400),
    "fir": ("chinese_hackberry_bark", (0.35, 1.25, (0.98, 0.99, 1.0)), 0.5, 400),
    "pine": ("pine_bark", (1.0, 1.0, (1.0, 0.97, 0.94)), 0.45, 400),
    "cedar": ("metasequoia_bark", (0.8, 1.08, (1.0, 0.94, 0.9)), 0.45, 400),
}


def wrap_kuwahara(img: np.ndarray, r: int) -> np.ndarray:
    from lowpix.photo import kuwahara
    p = 2 * r + 2
    pad = np.pad(img, ((p, p), (p, p), (0, 0)), mode="wrap")
    return kuwahara(pad, r)[p:-p, p:-p]


PAINT = 0.0  # photoreal: no painterly pass


def paint(rgb: np.ndarray, amount: float) -> np.ndarray:
    """settle photo noise into soft painted shapes (two Kuwahara scales), keep the photo's structure underneath,
    then lift the local contrast a touch so it never reads flat"""
    amount *= PAINT
    if amount <= 0:
        return rgb
    k1 = wrap_kuwahara(rgb, 2)
    k2 = wrap_kuwahara(k1, 3)
    pt = k1 * 0.55 + k2 * 0.45
    out = rgb * (1 - amount) + pt * amount
    soft = mt.blur_wrap(out, out.shape[0] / 128)
    out = out + (out - soft) * 0.35
    return np.clip(out, 0, 1)


def to_res(a: np.ndarray, n: int) -> np.ndarray:
    if a.shape[0] == n:
        return a
    if a.shape[0] % n == 0:
        return mt.box_down(a, n)
    # non-integer: tile 3x3, resample, crop the middle (seamless)
    H = a.shape[0]
    big = np.tile(a, (3, 3) + ((1,) if a.ndim == 3 else ()))
    im = Image.fromarray((np.clip(big, 0, 1) * 255).astype(np.uint8))
    im = im.resize((n * 3, n * 3), Image.LANCZOS)
    out = np.asarray(im, np.float64) / 255.0
    return out[n:2 * n, n:2 * n]


def save_jpg(path: str, a: np.ndarray, q: int = 90) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "L" if a.ndim == 2 else "RGB")
    if a.ndim == 2:
        im.save(path, quality=q)
    else:
        im.save(path, quality=q, subsampling=0)


def norm_out(n: np.ndarray) -> np.ndarray:
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    return n * 0.5 + 0.5


def maps(asset: str, n: int, grade_, flatten=0.35, ao_amt=0.3, extra=False):
    """(albedo, normal xyz -1..1, height 0..1[, roughness 0..1, ao 0..1]) at n px. A little of the AO stays in the
    albedo (cavities); the rest goes to the AO channel the shader applies to the ambient light"""
    diff = mt.load(mt.fetch(asset, "Diffuse"))
    aop = mt.fetch(asset, "AO")
    ao = mt.load(aop, "L") if aop else np.ones(diff.shape[:2])
    nor = mt.load(mt.fetch(asset, "nor_gl")) * 2 - 1
    dp = mt.fetch(asset, "Displacement", "1k")
    rp = mt.fetch(asset, "Rough", "1k")
    alb = mt.grade(mt.flatten_lowfreq(diff * ((1 - ao_amt) + ao_amt * ao)[..., None], flatten), *grade_)
    alb, nor = to_res(alb, n), to_res(nor, n)
    if dp:
        h = mt.load(dp, "L", size=1024)
        h = to_res(h, n)
    else:
        h = alb @ np.array([0.3, 0.55, 0.15])
    h = (h - h.min()) / max(1e-6, h.max() - h.min())
    if not extra:
        return alb, nor, h
    r = to_res(mt.load(rp, "L", size=1024), n) if rp else np.full((n, n), 0.85)
    a = to_res(ao, n)
    return alb, nor, h, r, a


def make_terrain(name: str) -> dict:
    asset, tile, n, gr, amt, _ = TERRAIN[name]
    alb, nor, h, r, a = maps(asset, n, gr, extra=True)
    alb = paint(alb, amt)
    d = os.path.join(OUT, "terrain_hd")
    save_jpg(os.path.join(d, f"{name}_albedo.jpg"), alb, 88)
    save_jpg(os.path.join(d, f"{name}_normal.jpg"), norm_out(nor), 80)
    # R roughness, G ambient occlusion, B height (for height blending)
    save_jpg(os.path.join(d, f"{name}_rao.jpg"), np.dstack([r, a, h]), 85)
    hp = os.path.join(d, f"{name}_height.jpg")
    if os.path.exists(hp):
        os.remove(hp)
    inf = mt.info(asset)
    print(name, asset, "ok")
    return {"set": "terrain_hd", "name": name, "tile": tile, "px": n, "source": asset, "url": f"https://polyhaven.com/a/{asset}",
            "authors": sorted((inf.get("authors") or {}).keys()), "licence": "CC0"}


def make_road() -> dict:
    n, tile = ROAD["px"], ROAD["tile"]
    half = n // 2
    g_alb, g_nor, g_h, g_r, g_a = maps(ROAD["gravel"], half, (0.95, 0.92, (1.0, 0.98, 0.95)), extra=True)
    # the wheel tracks: the same gravel packed down (darker, browner, smoother), not bare dirt: a graded gravel road
    d_alb, d_nor, d_h = maps(ROAD["gravel"], half, (0.85, 0.8, (1.0, 0.95, 0.86)))
    d_alb = paint(d_alb, 0.8)
    d_nor = d_nor * np.array([0.5, 0.5, 1.0])
    r_alb, r_nor, r_h, r_r, r_a = maps(ROAD["grass"], half, (1.08, 0.95, (0.98, 1.02, 0.9)), extra=True)
    T2 = lambda a: np.tile(a, (2, 2, 1)) if a.ndim == 3 else np.tile(a, (2, 2))  # noqa: E731
    g_alb, g_nor, d_alb, d_nor, r_alb, r_nor, g_h, d_h, r_h = map(T2, (g_alb, g_nor, d_alb, d_nor, r_alb, r_nor, g_h, d_h, r_h))
    g_r, g_a, r_r, r_a = map(T2, (g_r, g_a, r_r, r_a))
    y = np.arange(n)[:, None] / n * tile
    x = np.arange(n)[None, :] / n * tile
    wob = 0.05 * np.sin(2 * np.pi * y / tile * 3 + 1.0) + 0.03 * np.sin(2 * np.pi * y / tile * 7 + 2.0)
    rng = np.random.default_rng(11)
    noise = mt.blur_wrap(rng.standard_normal((n, n)), 6.0)
    noise = (noise - noise.mean()) / (noise.std() + 1e-9)
    track = 1.3
    rut = np.zeros((n, n))
    for c in (tile / 2 - track / 2, tile / 2 + track / 2):
        dx = np.abs(x - c - wob)
        rut = np.maximum(rut, np.clip((0.26 - dx) / 0.1, 0, 1))
    crown = np.clip((0.3 - np.abs(x - tile / 2 + wob * 0.5)) / 0.2, 0, 1) * np.clip(0.5 + 0.5 * noise, 0, 1)
    edge = np.clip((np.abs(x - tile / 2) - 1.6) / 0.35, 0, 1) * np.clip(0.6 + 0.5 * noise, 0, 1)
    grassm = np.clip(np.maximum(crown, edge), 0, 1)[..., None]
    rutm = (rut * np.clip(0.75 + 0.3 * noise, 0, 1))[..., None]
    alb = g_alb * (1 - rutm) + d_alb * rutm
    alb = alb * (1 - grassm) + r_alb * grassm
    alb = alb * (1 - 0.06 * rutm)  # packed, a little darker
    hgt = g_h * (1 - rutm[..., 0]) + d_h * rutm[..., 0] * 0.6
    hgt = hgt * (1 - grassm[..., 0]) + (0.4 + 0.6 * r_h) * grassm[..., 0]
    hd = -0.045 * mt.blur_wrap(rut, 3.0)
    gy, gx = np.gradient(hd, tile / n)
    hn = np.dstack([-gx, gy, np.ones_like(hd)])
    base_n = g_nor * (1 - rutm) + d_nor * rutm
    base_n = base_n * (1 - grassm) + r_nor * grassm
    nrm = base_n / np.maximum(np.linalg.norm(base_n, axis=-1, keepdims=True), 1e-9)
    nrm = nrm + hn - np.array([0, 0, 1.0])
    alb = paint(alb, 0.45)
    d = os.path.join(OUT, "terrain_hd")
    save_jpg(os.path.join(d, "roadruts_albedo.jpg"), alb, 88)
    save_jpg(os.path.join(d, "roadruts_normal.jpg"), norm_out(nrm), 80)
    rough = g_r * (1 - rutm[..., 0]) + np.clip(g_r * 0.92, 0, 1) * rutm[..., 0]
    rough = rough * (1 - grassm[..., 0]) + r_r * grassm[..., 0]
    aoc = g_a * (1 - grassm[..., 0]) + r_a * grassm[..., 0]
    save_jpg(os.path.join(d, "roadruts_rao.jpg"), np.dstack([rough, aoc, np.clip(hgt, 0, 1)]), 85)
    hp = os.path.join(d, "roadruts_height.jpg")
    if os.path.exists(hp):
        os.remove(hp)
    authors = sorted({a for k in (ROAD["gravel"], ROAD["dirt"], ROAD["grass"]) for a in (mt.info(k).get("authors") or {})})
    print("roadruts ok")
    return {"set": "terrain_hd", "name": "roadruts", "tile": tile, "px": n, "source": f"{ROAD['gravel']} + {ROAD['dirt']} + {ROAD['grass']}",
            "url": f"https://polyhaven.com/a/{ROAD['gravel']}", "authors": authors, "licence": "CC0",
            "note": "synthesised road strip: U across the road (ruts 1.3 m apart about the centre), V along it"}


def make_bark(sp: str) -> dict:
    asset, gr, amt, ppm = BARK[sp]
    inf = mt.info(asset)
    w_m = inf["dimensions"][0] / 1000.0
    h_m = inf["dimensions"][1] / 1000.0
    W = int(round(w_m * ppm / 64.0)) * 64
    W = min(1024, max(256, W))
    diff = mt.load(mt.fetch(asset, "Diffuse"))
    aop = mt.fetch(asset, "AO")
    ao = mt.load(aop, "L") if aop else np.ones(diff.shape[:2])
    nor = mt.load(mt.fetch(asset, "nor_gl")) * 2 - 1
    alb = mt.grade(mt.flatten_lowfreq(diff * (0.45 + 0.55 * ao)[..., None], 0.6), *gr)
    alb, nor = to_res(alb, W), to_res(nor, W)
    alb = paint(alb, amt)
    d = os.path.join(OUT, "trees")
    save_jpg(os.path.join(d, f"bark_{sp}_hd.jpg"), alb, 88)
    save_jpg(os.path.join(d, f"bark_{sp}_hd_n.jpg"), norm_out(nor), 82)
    print("bark", sp, asset, W, "ok")
    return {"species": sp, "asset": asset, "tile": [round(w_m, 3), round(h_m, 3)], "px": [W, W],
            "authors": sorted((inf.get("authors") or {}).keys()), "url": f"https://polyhaven.com/a/{asset}", "licence": "CC0"}


def make_birch() -> dict:
    """paper birch: the procedural design of tools/forest/bark.py (chalk-white paper, lenticels, peels, scars) made
    without the palette, then upsampled 2x and lightly painted"""
    sys.path.insert(0, os.path.join(HERE, "..", "forest"))
    import bark as fb  # noqa: E402
    keep: dict = {}
    fb.kmeans = lambda px, k, seed=1: None
    fb.quantize = lambda rgb, pal, dither=0.0: (rgb, rgb)
    fb.despeckle = lambda idx, pal: (idx, idx)
    fb.save_rgb = lambda path, a: keep.__setitem__("n" if path.endswith("_n.png") else "c", np.asarray(a, np.float64))
    meta = fb.birch(out="birch_tmp")
    c, n = keep["c"], keep["n"]
    if c.max() > 1.5:
        c = c / 255.0
    if n.max() > 1.5:
        n = n / 255.0
    H, W = c.shape[:2]
    up = lambda a: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((W * 2, H * 2), Image.LANCZOS), np.float64) / 255.0  # noqa: E731
    c2 = paint(up(c), 0.3)
    n2 = up(n) * 2 - 1
    d = os.path.join(OUT, "trees")
    save_jpg(os.path.join(d, "bark_birch_hd.jpg"), c2, 90)
    save_jpg(os.path.join(d, "bark_birch_hd_n.jpg"), norm_out(n2), 85)
    print("bark birch procedural", W * 2, H * 2, "ok")
    meta["species"] = "birch"
    meta["px"] = [W * 2, H * 2]
    meta["licence"] = "CC0"
    return meta


def make_foliage() -> None:
    """the foliage card atlases of tools/forest/foliage.py at twice the resolution (1024 x 1024, cells 512 x 256):
    the same sprays drawn at the same supersampled size, downsampled 2:1 instead of 4:1, full colour and soft alpha
    (alpha-tested at 0.5 in the game) instead of a palette and a hard mask"""
    sys.path.insert(0, os.path.join(HERE, "..", "forest"))
    import foliage as fo  # noqa: E402
    from pix import bleed  # noqa: E402
    fo.Cell.final = lambda self: self.im.resize((self.size[0] * 2, self.size[1] * 2), Image.Resampling.BOX)

    def assemble(cells, name, colours=40, grade=None, seed=5):
        fo.CW, fo.CH = 512, 256
        atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        for i, im in enumerate(cells):
            atlas.alpha_composite(im, ((i % 2) * 512, (i // 2) * 256))
        a = np.asarray(atlas).astype(np.float32) / 255
        rgb, alpha = a[..., :3], a[..., 3]
        if grade:
            rgb = grade(rgb)
        rgb = bleed(rgb, alpha)
        out = np.concatenate([np.clip(rgb, 0, 1), alpha[..., None]], -1)
        Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "trees", f"foliage_{name}_hd.png"), optimize=True)
        print("foliage", name, "ok")
        fo.CW, fo.CH = 256, 128
        return rgb, alpha

    fo.assemble = assemble
    fo.main()


def make_veg() -> None:
    """the ground-cover atlas of tools/forest/veg.py without its 112-colour palette (full colour; same layout, same
    hard alpha), written next to it as veg_atlas_hd.png"""
    sys.path.insert(0, os.path.join(HERE, "..", "forest"))
    import veg as fv  # noqa: E402
    from pix import save_rgba  # noqa: E402
    fv.kmeans = lambda px, k, seed=1: None
    fv.quantize = lambda rgb, pal, dither=0.0: (rgb, None)
    fv.save_rgba = lambda path, rgb, alpha: save_rgba(path.replace("veg_atlas.png", "veg_atlas_hd.png"), rgb, alpha)
    fv.main()
    print("veg atlas ok")


def main() -> None:
    args = sys.argv[1:]
    want = lambda n, grp: not args or n in args or grp in args  # noqa: E731
    d = os.path.join(OUT, "terrain_hd")
    idxp = os.path.join(d, "index.json")
    idx = {e["name"]: e for e in (json.load(open(idxp)) if os.path.exists(idxp) else [])}
    for name in TERRAIN:
        if want(name, "terrain"):
            idx[name] = make_terrain(name)
    if want("roadruts", "terrain"):
        idx["roadruts"] = make_road()
    if idx:
        os.makedirs(d, exist_ok=True)
        json.dump([idx[k] for k in sorted(idx)], open(idxp, "w"), indent=1)
    bp = os.path.join(OUT, "trees", "bark_hd.json")
    bidx = {e["species"]: e for e in (json.load(open(bp)) if os.path.exists(bp) else [])}
    for sp in BARK:
        if want(sp, "bark"):
            bidx[sp] = make_bark(sp)
    if want("birch", "bark"):
        bidx["birch"] = make_birch()
    if want("foliage", "foliage"):
        make_foliage()
    if want("veg", "veg"):
        make_veg()
    if bidx:
        json.dump([bidx[k] for k in sorted(bidx)], open(bp, "w"), indent=1)


if __name__ == "__main__":
    main()
