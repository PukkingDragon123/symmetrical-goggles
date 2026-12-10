"""r12-toys2: the collector's album sheets (src/game/blindbox/album.ts): one row of portraits per series, CELL (160 x 200)
px each, in series order, cut from the catalogue shots (transparent renders of the finished figures):
    series 1: tools/blender/toys/_build/bobblers/shots/<id>.png   (bobblers/shots.py)
    series 2: tools/blender/toys/_build/critters/shots/<id>.png   (critters/shots2.py)
Each figure is cropped to its pixels, fitted into the cell (bottom-aligned, a little margin) and kept transparent; the
album page darkens the missing ones into silhouettes itself.
    python3 tools/blender/toys/critters/album_sheet.py   ->  public/assets/textures/toys/album_s1.png, album_s2.png
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TOYS = os.path.join(HERE, '..')
GAME = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
OUT = os.path.join(GAME, 'public', 'assets', 'textures', 'toys')
CELL = (160, 200)
SERIES = {
    'album_s1': (os.path.join(TOYS, '_build', 'bobblers', 'shots'),
                 ['gerard', 'odile', 'doug', 'jojo', 'lucien', 'hollis', 'esko', 'megan', 'bigfoot']),
    'album_s2': (os.path.join(TOYS, '_build', 'critters', 'shots'),
                 ['hodag', 'squonk', 'agropelter', 'teakettler', 'wasset', 'hoopsnake', 'hound', 'gouger', 'nessie', 'hidebehind']),
}


def portrait(path):
    im = Image.open(path).convert('RGBA')
    a = im.getchannel('A').point(lambda v: 255 if v > 8 else 0)
    im = im.crop(a.getbbox())
    mw, mh = CELL[0] - 8, CELL[1] - 8
    k = min(mw / im.width, mh / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    cell = Image.new('RGBA', CELL, (0, 0, 0, 0))
    cell.alpha_composite(im, ((CELL[0] - im.width) // 2, CELL[1] - 4 - im.height))
    return cell


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (src, ids) in SERIES.items():
        sheet = Image.new('RGBA', (CELL[0] * len(ids), CELL[1]), (0, 0, 0, 0))
        for i, fid in enumerate(ids):
            sheet.alpha_composite(portrait(os.path.join(src, fid + '.png')), (i * CELL[0], 0))
        path = os.path.join(OUT, name + '.png')
        sheet.save(path, optimize=True)
        print(path, sheet.size, os.path.getsize(path) // 1024, 'KB')


if __name__ == '__main__':
    main()
