# r11-fonts: fill Alagard UI's French gaps (public/assets/fonts/AlagardUI.ttf, the r9 build of Alagard with composite
# accents) so the game's voice sets French whole instead of swapping letters: î ï (on a dotless i), Î Ï Û Ù Ë Ä Ÿ ÿ
# (composites of the font's own letters and its acc_* marks, the way its existing É À Ç Ô are built), and « » ° cut on
# its 64-unit pixel grid. Idempotent: a glyph that is already mapped is left alone.
#   python3 -I src/places/tools/print/alagard_ui_patch.py
import os

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
PATH = os.path.join(GAME, 'public', 'assets', 'fonts', 'AlagardUI.ttf')
U = 64  # font units per pixel (1024 upm, 16 px em)

t = TTFont(PATH)
glyf, hmtx = t['glyf'], t['hmtx']
cmap = t.getBestCmap()
order = list(t.getGlyphOrder())
added = []


def bounds(name):
    g = glyf[name]
    g.recalcBounds(glyf)
    return g.xMin, g.xMax


def add(name, glyph, adv, code):
    if code in cmap and cmap[code] != 'i':  # (î and ï were mapped to the plain i)
        return
    if name not in glyf.glyphs:
        glyf.glyphs[name] = glyph
        order.append(name)
    glyph.recalcBounds(glyf)
    hmtx.metrics[name] = (adv, getattr(glyph, 'xMin', 0) or 0)
    for tb in t['cmap'].tables:
        if tb.isUnicode():
            tb.cmap[code] = name
    added.append(chr(code))


def pixels(rows, y0):
    """a simple glyph from '#' rows (top row first); y0 = the bottom row's height above the baseline, in px"""
    pen = TTGlyphPen(None)
    n = len(rows)
    for r, line in enumerate(rows):
        y = (y0 + n - 1 - r) * U
        for x, c in enumerate(line):
            if c == '#':
                pen.moveTo((x * U, y)); pen.lineTo((x * U, y + U)); pen.lineTo((x * U + U, y + U)); pen.lineTo((x * U + U, y)); pen.closePath()
    return pen.glyph()


def composite(base, acc, y):
    bx0, bx1 = bounds(base)
    ax0, ax1 = bounds(acc)
    x = bx0 + ((bx1 - bx0) - (ax1 - ax0)) // 2 // U * U - ax0
    g = Glyph()
    g.numberOfContours = -1
    g.components = []
    for n, dx, dy in ((base, 0, 0), (acc, x, y)):
        c = GlyphComponent()
        c.glyphName, c.x, c.y, c.flags = n, dx, dy, 0
        g.components.append(c)
    return g


# the dotless i: Alagard's i is a dot (contour 0) over a stem (contour 1)
if 'dotlessi' not in glyf.glyphs:
    rec = RecordingPen()
    glyf['i'].draw(rec, glyf)
    pen = TTGlyphPen(None)
    k = -1
    for op, args in rec.value:
        if op == 'moveTo':
            k += 1
        if k == 1:
            getattr(pen, op)(*args)
    di = pen.glyph()
    glyf.glyphs['dotlessi'] = di
    order.append('dotlessi')
    di.recalcBounds(glyf)
    hmtx.metrics['dotlessi'] = hmtx['i']
    t.setGlyphOrder(order)

LOW, CAP = 576, 768  # where the font's own composites put the marks over lower case and capitals
for name, base, acc, y, code in (
        ('uni00EE', 'dotlessi', 'acc_circ', LOW - U, 0xEE), ('uni00EF', 'dotlessi', 'acc_uml', LOW - U, 0xEF),
        ('uni00CE', 'I', 'acc_circ', CAP, 0xCE), ('uni00CF', 'I', 'acc_uml', CAP, 0xCF),
        ('uni00DB', 'U', 'acc_circ', CAP, 0xDB), ('uni00D9', 'U', 'acc_grave', CAP - U, 0xD9),
        ('uni00CB', 'E', 'acc_uml', CAP, 0xCB), ('uni00C4', 'A', 'acc_uml', CAP, 0xC4),
        ('uni00FF', 'y', 'acc_uml', LOW, 0xFF), ('uni0178', 'Y', 'acc_uml', CAP, 0x178)):
    t.setGlyphOrder(order)
    add(name, composite(base, acc, y), hmtx[base][0], code)

t.setGlyphOrder(order)
add('uni00AB', pixels(['..#..#', '.#..#.', '#..#..', '.#..#.', '..#..#'], 2), 7 * U, 0xAB)  # «
add('uni00BB', pixels(['#..#..', '.#..#.', '..#..#', '.#..#.', '#..#..'], 2), 7 * U, 0xBB)  # »
add('uni00B0', pixels(['.##.', '#..#', '#..#', '.##.'], 7), 5 * U, 0xB0)  # °
t.setGlyphOrder(order)
if added:
    t.save(PATH)
print('Alagard UI: added', ''.join(added) or 'nothing (already complete)')
