"""r12-fonts: static instances of the game's variable OFL fonts, for Blender scripts.

Blender's text objects read variable fonts badly (glyphs drop out), so tools/fonts/pxgeo.py asks for a static instance of
a family at one weight. The source fonts are realtype's cache of the google/fonts repo (src/places/tools/print/realtype.py,
all SIL OFL 1.1); instances are cut with fontTools and cached next to them (fonts/static/). Run with system python3:

    python3 -I tools/fonts/static_font.py <family> <weight or -> [opsz]   -> prints the static TTF's path
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'src', 'places', 'tools', 'print'))
import realtype as RT  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402
from fontTools.varLib import instancer  # noqa: E402


def static(fam, wght=None, opsz=None):
    src = RT.font_path(fam)
    tag = f"{fam}-{wght if wght is not None else 'd'}" + (f'-o{opsz:g}' if opsz else '')
    out = os.path.join(RT.CACHE, 'fonts', 'static', tag + '.ttf')
    if os.path.exists(out):
        return out
    f = TTFont(src)
    if 'fvar' in f:
        axes = {a.axisTag: a.defaultValue for a in f['fvar'].axes}
        if wght is not None and 'wght' in axes:
            axes['wght'] = float(wght)
        if opsz and 'opsz' in axes:
            axes['opsz'] = float(opsz)
        f = instancer.instantiateVariableFont(f, axes)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    f.save(out)
    return out


if __name__ == '__main__':
    w = None if sys.argv[2] in ('-', 'None') else float(sys.argv[2])
    o = float(sys.argv[3]) if len(sys.argv) > 3 else None
    print(static(sys.argv[1], w, o))
