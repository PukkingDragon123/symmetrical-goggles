"""Copies the horse-armour shells of freshly exported Soul Bull armour textures into the mod's textures, leaving every
other texel as committed (the bull itself is unchanged; re-exporting the whole texture would repaint its bones).

    PYTHONHASHSEED=0 python examples/src/soul_bull.py out/soul_bull_src
    for m in iron gold diamond; do PYTHONHASHSEED=0 python -m lowpix mc export \\
        out/soul_bull_src/variants/soul_bull_armor_$m.json --mod out/soul_bull_mod --modid winterworks \\
        --texture-only --name soul_bull_armor_$m -o out/soul_bull; done
    python examples/src/soul_bull_armor_splice.py out/soul_bull_mod

The shells are the `armor_*` boxes of the exported model (lowpix/soul_bull.geo.json, box UV at 2 texels per pixel);
their whole UV rectangles are copied, in both the colour texture and its `_glow` twin.
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS = "src/main/resources/assets/winterworks"
MOD = os.path.join(ROOT, "mods", "winterworks", ASSETS)


def shell_rects(scale=2):
    geo = json.load(open(os.path.join(MOD, "lowpix", "soul_bull.geo.json")))
    for p in geo["parts"]:
        if p["name"].startswith("armor_"):
            _, _, _, w, h, d = p["box"]
            u, v = p["uv"]
            yield tuple(int(round(c * scale)) for c in (u, v, u + 2 * d + 2 * w, v + d + h))


def main(src_mod):
    rects = list(shell_rects())
    for metal in ("iron", "gold", "diamond"):
        for suffix in ("", "_glow"):
            name = f"soul_bull_armor_{metal}{suffix}.png"
            src = Image.open(os.path.join(src_mod, ASSETS, "textures", "entity", name)).convert("RGBA")
            dst_path = os.path.join(MOD, "textures", "entity", name)
            dst = Image.open(dst_path).convert("RGBA")
            for r in rects:
                dst.paste(src.crop(r), r[:2])
            dst.save(dst_path, optimize=True)
            print("wrote", os.path.relpath(dst_path, ROOT))


if __name__ == "__main__":
    main(sys.argv[1])
