"""Draws the Monolith's aura particles (mods/winterworks/docs/END_UPDATE.md section 11), 16 x 16 frames:

    python examples/src/monolith_aura_pixels.py [preview.png]

* `particle/monolith_mote_0..4`: a rising violet mote of crying-obsidian light, a white-violet core in a violet halo;
  the frames swell and shrink as it twinkles (MonolithAuraParticle.Mote plays them over its life).
* `particle/monolith_haze_0..3`: a soft puff of luminous violet haze, four shapes (each Haze particle keeps one): stepped
  alpha rings round a darker heart, wisps at the edge. The game tints and fades them (MonolithAuraParticle.Haze).

Pixel art: hard texel edges, a few tones of the Monolith's ramps (monolith_kit.py), no blur.
"""
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "mods", "winterworks", "src", "main", "resources", "assets", "winterworks", "textures", "particle")


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# violet mote: core, inner halo, outer halo, faint edge
CORE, HOT, MID, EDGE = hexc("#f6ecff"), hexc("#dab8ff"), hexc("#b47dff"), hexc("#7a2fd8", 200)
MOTE = [   # 5 frames, centred
    ["....", ".e..", "eme.", ".e.."],
    ["......", "..e...", ".mhm..", "ehche.", ".mhm..", "..e..."],
    ["......", "..e...", ".mhm..", "ehcce.", ".hcch.", ".mhm..", "..e..."],
    ["......", "..e...", ".ehe..", "ehche.", ".ehe..", "..e..."],
    ["...", ".m.", "mhm", ".m."],
]
KEY = {"c": CORE, "h": HOT, "m": MID, "e": EDGE}


def mote(k):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    art = [r for r in MOTE[k]]
    h = len(art)
    w = max(len(r) for r in art)
    x0, y0 = 8 - (w + 1) // 2, 8 - (h + 1) // 2
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch in KEY:
                img.putpixel((x0 + x, y0 + y), KEY[ch])
    return img


HAZE = [hexc("#3b2470"), hexc("#4d2f8e"), hexc("#6340ad"), hexc("#7b55c8"), hexc("#9a78de")]


def haze(seed):
    """A soft puff: alpha in hard steps (heart 230, then 170, 110, 55), a darker heart and lighter wisps, a ragged
    outline from value noise."""
    rng = random.Random(seed)
    g = [[rng.random() for _ in range(8)] for _ in range(8)]

    def noise(x, y):
        fx, fy = x / 3.2, y / 3.2
        x0, y0 = int(fx), int(fy)
        tx, ty = fx - x0, fy - y0
        a = g[y0][x0] * (1 - tx) + g[y0][x0 + 1] * tx
        b = g[y0 + 1][x0] * (1 - tx) + g[y0 + 1][x0 + 1] * tx
        return a * (1 - ty) + b * ty

    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    cx, cy = 7.5 + rng.uniform(-0.6, 0.6), 7.5 + rng.uniform(-0.6, 0.6)
    for y in range(16):
        for x in range(16):
            d = math.hypot((x - cx) / 7.4, (y - cy) / 6.6) + (noise(x, y) - 0.5) * 0.55
            if d > 1.0:
                continue
            step = 0 if d < 0.38 else 1 if d < 0.62 else 2 if d < 0.82 else 3
            alpha = (230, 170, 110, 55)[step]
            tone = (1, 2, 3, 3)[step]
            if noise(x + 1, y) > 0.72 and step >= 1:
                tone = 4                                   # a lighter wisp
            if step == 0 and noise(x, y + 1) < 0.35:
                tone = 0                                   # the darker heart
            r, gg, b, _ = HAZE[tone]
            img.putpixel((x, y), (r, gg, b, alpha))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    frames = []
    for k in range(len(MOTE)):
        im = mote(k)
        im.save(os.path.join(OUT, f"monolith_mote_{k}.png"))
        frames.append(im)
    for k in range(4):
        im = haze(40 + k * 7)
        im.save(os.path.join(OUT, f"monolith_haze_{k}.png"))
        frames.append(im)
    if len(sys.argv) > 1:
        sheet = Image.new("RGBA", (len(frames) * 136, 136), (58, 52, 70, 255))
        for i, im in enumerate(frames):
            sheet.alpha_composite(im.resize((128, 128), Image.NEAREST), (i * 136 + 4, 4))
        sheet.save(sys.argv[1])
    print("wrote", len(frames), "particle frames to", OUT)


if __name__ == "__main__":
    main()
