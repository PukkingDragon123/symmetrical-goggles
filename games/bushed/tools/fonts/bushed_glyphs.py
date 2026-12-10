# r13-fonts: BUSHED Glyphs, a tiny pixel-art symbol font drawn for the game (CC0, our own work). The pixel faces the
# game uses (Pixel Operator, Jersey, Jacquard) have no arrows, notes, stars, hearts or fractions; this face is last in
# every font stack (src/ui/type.ts FONT, src/ui/typeset.ts), so those characters are pixel art too instead of falling
# back to a smooth system font. Same grid as Pixel Operator: 16 px em, 100 units per pixel, baseline 3 px above the
# bottom, capitals 9 px. Usage: python3 tools/fonts/bushed_glyphs.py public/assets/fonts/BushedGlyphs.ttf
import sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

U = 100  # font units per pixel
# each glyph: rows top to bottom ('#' = ink), and how many of the rows sit above the baseline
G = {
  0x2192: (5, ['....#..', '.....#.', '#######', '.....#.', '....#..']),                       # →
  0x2190: (5, ['..#....', '.#.....', '#######', '.#.....', '..#....']),                       # ←
  0x2191: (8, ['..#..', '.###.', '#.#.#', '..#..', '..#..', '..#..', '..#..', '..#..']),     # ↑
  0x2193: (8, ['..#..', '..#..', '..#..', '..#..', '..#..', '#.#.#', '.###.', '..#..']),     # ↓
  0x27A4: (8, ['#......', '###....', '#####..', '#######', '#######', '#####..', '###....', '#......']),  # ➤
  0x27B9: (8, ['...####', '.....##', '....#.#', '...#..#', '..#....', '.#.....', '#......', '.......']),  # ➹
  0x270E: (9, ['......##.', '.....#..#', '....#..#.', '...#..#..', '..#..#...', '.#..#....', '.#.#.....', '###......', '##.......']),  # ✎
  0x2766: (8, ['.##...##.', '####.####', '#########', '#########', '.#######.', '..#####..', '...###...', '....#....', '...#.....', '..#......']),  # ❦ (stem below)
  0x25C6: (8, ['...#...', '..###..', '.#####.', '#######', '.#####.', '..###..', '...#...']),    # ◆
  0x2665: (8, ['.##...##.', '####.####', '#########', '#########', '.#######.', '..#####..', '...###...', '....#....']),  # ♥
  0x266A: (9, ['...##..', '...#.#.', '...#..#', '...#...', '...#...', '.###...', '####...', '####...', '.##....']),  # ♪
  0x2605: (8, ['....#....', '....#....', '...###...', '#########', '.#######.', '..#####..', '..##.##..', '.##...##.', '##.....##']),  # ★
  0x2606: (8, ['....#....', '...#.#...', '...#.#...', '###...###', '.#.....#.', '..#...#..', '..#.#.#..', '.#.#.#.#.', '##.....##']),  # ☆
  0x263C: (8, ['#..#..#', '.#...#.', '..###..', '###.###', '..###..', '.#...#.', '#..#..#']),    # ☼
  0x25CF: (7, ['..###..', '.#####.', '#######', '#######', '#######', '.#####.', '..###..']),    # ●
  0x25C9: (7, ['..###..', '.#...#.', '#..#..#', '#.###.#', '#..#..#', '.#...#.', '..###..']),    # ◉
  0x25CD: (7, ['..###..', '.#.#.#.', '#.#.#.#', '##.#.##', '#.#.#.#', '.#.#.#.', '..###..']),    # ◍
  0x25C0: (7, ['.....##', '...####', '.######', '#######', '.######', '...####', '.....##']),    # ◀
  0x25B6: (7, ['##.....', '####...', '######.', '#######', '######.', '####...', '##.....']),    # ▶
  0x273F: (8, ['..#.#..', '.##.##.', '#.###.#', '.##.##.', '#.###.#', '.##.##.', '..#.#..']),    # ✿
  0x2709: (7, ['#########', '##.....##', '#.#...#.#', '#..#.#..#', '#...#...#', '#.......#', '#########']),  # ✉
  0x2601: (6, ['...###...', '..#####..', '.#######.', '#########', '#########', '.#######.']),  # ☁
  0x2261: (6, ['#######', '.......', '#######', '.......', '#######']),                       # ≡
  0x00B9: (9, ['.#.', '##.', '.#.', '.#.', '###']),                                           # ¹
  0x00B2: (9, ['###', '..#', '###', '#..', '###']),                                           # ²
  0x00B3: (9, ['###', '..#', '.##', '..#', '###']),                                           # ³
  0x00BD: (9, ['.#.....#', '##....#.', '.#...#..', '.#..#...', '###.###.', '...#..#.', '..#.###.', '.#..#...', '#...###.']),  # ½
  0x00BC: (9, ['.#.....#', '##....#.', '.#...#..', '.#..#...', '###.#.#.', '...#.#.#', '..#..###', '.#....#.', '#.....#.']),  # ¼
  0x00BE: (9, ['###....#', '..#...#.', '.##..#..', '..#.#...', '###.#.#.', '...#.#.#', '..#..###', '.#....#.', '#.....#.']),  # ¾
  0x2153: (9, ['.#.....#', '##....#.', '.#...#..', '.#..#...', '###.###.', '...#..#.', '..#..##.', '.#....#.', '#...###.']),  # ⅓
  0x00B1: (8, ['..#..', '..#..', '#####', '..#..', '..#..', '.....', '#####']),               # ±
  0x00A7: (9, ['.###.', '#....', '.##..', '#..#.', '.#..#', '..##.', '....#', '###..']),     # §
  0x00AA: (9, ['.##.', '..#.', '.##.', '###.', '....', '###.']),                              # ª
  0x00BA: (9, ['.#.', '#.#', '.#.', '...', '###']),                                           # º
  0x00AF: (10, ['#####']),                                                                    # ¯
  0x00A6: (9, ['#', '#', '#', '#', '.', '.', '#', '#', '#', '#']),                             # ¦
  0x00AC: (5, ['#####', '....#', '....#']),                                                   # ¬
  0x00A4: (7, ['#.....#', '.#####.', '.#...#.', '.#...#.', '.#####.', '#.....#']),           # ¤
  0x00B5: (7, ['#...#', '#...#', '#...#', '#...#', '#..##', '###.#', '#....', '#....']),     # µ
  0x2020: (9, ['..#..', '..#..', '#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..']),  # †
  0x2021: (9, ['..#..', '#####', '..#..', '..#..', '..#..', '..#..', '#####', '..#..', '..#..']),  # ‡
  0x2713: (7, ['......#', '.....#.', '.....#.', '#...#..', '.#.#...', '.#.#...', '..#....']),   # ✓
  0x2717: (7, ['#.....#', '.#...#.', '..#.#..', '...#...', '..#.#..', '.#...#.', '#.....#']),   # ✗
  0x2726: (8, ['...#...', '...#...', '..###..', '#######', '..###..', '...#...', '...#...']),   # ✦
}

def build(out):
    fb = FontBuilder(16 * U, isTTF=True)
    names = ['.notdef', 'space'] + [f'uni{cp:04X}' for cp in G]
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({0x20: 'space', **{cp: f'uni{cp:04X}' for cp in G}})
    glyphs, metrics = {}, {}
    pen = TTGlyphPen(None); glyphs['.notdef'] = pen.glyph(); metrics['.notdef'] = (8 * U, 0)
    pen = TTGlyphPen(None); glyphs['space'] = pen.glyph(); metrics['space'] = (4 * U, 0)
    for cp, (above, rows) in G.items():
        pen = TTGlyphPen(None)
        w = max(len(r) for r in rows)
        for i, row in enumerate(rows):
            y1 = (above - i) * U; y0 = y1 - U  # this row spans [y0, y1]
            x = 0
            while x < len(row):
                if row[x] != '#': x += 1; continue
                x2 = x
                while x2 < len(row) and row[x2] == '#': x2 += 1
                # one rectangle per run, clockwise (TrueType outer contours)
                pen.moveTo((x * U + U, y0)); pen.lineTo((x * U + U, y1))
                pen.lineTo((x2 * U + U, y1)); pen.lineTo((x2 * U + U, y0)); pen.closePath()
                # (the 1 px left bearing is in the +U)
                x = x2
        glyphs[f'uni{cp:04X}'] = pen.glyph()
        metrics[f'uni{cp:04X}'] = ((w + 2) * U, U)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=13 * U, descent=-3 * U)
    fb.setupOS2(sTypoAscender=13 * U, sTypoDescender=-3 * U, sTypoLineGap=0, usWinAscent=13 * U, usWinDescent=3 * U,
                sCapHeight=9 * U, sxHeight=7 * U, fsType=0)
    fb.setupNameTable({'familyName': 'BUSHED Glyphs', 'styleName': 'Regular', 'uniqueFontIdentifier': 'BUSHED Glyphs r13',
                       'fullName': 'BUSHED Glyphs', 'psName': 'BUSHEDGlyphs-Regular', 'version': 'Version 1.0',
                       'licenseDescription': 'CC0 1.0 Universal (public domain dedication)',
                       'licenseInfoURL': 'https://creativecommons.org/publicdomain/zero/1.0/'})
    fb.setupPost(); fb.setupDummyDSIG() if hasattr(fb, 'setupDummyDSIG') else None
    fb.save(out)

if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else 'BushedGlyphs.ttf')
