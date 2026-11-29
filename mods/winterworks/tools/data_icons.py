"""Our 2D item icons as vanilla's own icons, restyled (docs/ROUND_2.md section 1, "Our icons are vanilla's").

The palettes, marks and the table of which item takes which vanilla icon live in
examples/src/winterworks_vanilla_icons.py; this writes the data that points at them: the `paletted_permutations` and
`winterworks:overlay` sources in assets/minecraft/atlases/blocks.json (merged with everyone else's sources) and the item
models of the restyled icons. It runs after every other area, so its item models replace those the areas wrote first.
"""
import os
import sys


def run(ctx):
    src = os.path.join(ctx.ROOT, "..", "..", "examples", "src")
    sys.path.insert(0, os.path.abspath(src))
    import winterworks_vanilla_icons as icons
    icons.write_data(ctx.write)
