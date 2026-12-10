# r13-fonts: cut the game's pixel faces down to the characters it can use (Basic Latin, Latin-1, Latin Extended-A,
# general punctuation, currency, letterlike symbols) and save them as WOFF2 (glyph outlines unchanged).
# python3 tools/fonts/pixel_subset.py <src.ttf> <out.woff2> [...pairs]
import sys
from fontTools import subset
from fontTools.ttLib import TTFont

RANGES = [(0x20, 0x7E), (0xA0, 0x17F), (0x2010, 0x205E), (0x20A0, 0x20C0), (0x2100, 0x215F), (0x2190, 0x21FF),
          (0x2200, 0x22FF), (0x25A0, 0x25FF), (0x2600, 0x27BF)]

def cut(src, out):
    f = TTFont(src)
    cm = f.getBestCmap()
    keep = [cp for a, b in RANGES for cp in range(a, b + 1) if cp in cm]
    o = subset.Options()
    o.flavor = 'woff2'; o.layout_features = ['kern', 'liga', 'calt', 'ccmp', 'locl', 'mark', 'mkmk']
    o.name_IDs = ['*']; o.name_legacy = True; o.name_languages = ['*']; o.notdef_outline = True
    o.hinting = False; o.desubroutinize = True
    s = subset.Subsetter(o); s.populate(unicodes=keep); s.subset(f)
    f.flavor = 'woff2'; f.save(out)
    return len(keep)

if __name__ == '__main__':
    a = sys.argv[1:]
    for i in range(0, len(a), 2): print(a[i + 1], cut(a[i], a[i + 1]))
