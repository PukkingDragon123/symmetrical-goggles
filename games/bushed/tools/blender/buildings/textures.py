#!/usr/bin/env python3
"""r12-buildings: fetch and prepare the CC0 scan textures the realistic buildings are made of (run `python3 -I textures.py`).

Sources: Poly Haven (CC0) and ambientCG (CC0). Downloads land in <repo>/out/bushed/bld_dl/ (gitignored); the game set
is written to games/bushed/public/assets/textures/bld/<name>_d.jpg (base colour, sRGB) and <name>_n.jpg (OpenGL normal),
1024 px (512 for the small trims), shared by every building through src/world/reserve/bmats.ts. Paint sets are
desaturated to a near-white base so one texture takes any paint colour from the mesh's vertex colours.
"""
import io, json, os, sys, zipfile, urllib.request
from PIL import Image, ImageOps, ImageEnhance

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))
DL = os.path.join(ROOT, 'out', 'bushed', 'bld_dl')
OUT = os.path.join(ROOT, 'games', 'bushed', 'public', 'assets', 'textures', 'bld')

# game name -> (source, size, post)   source: 'ph:<id>' Poly Haven, 'acg:<id>' ambientCG
SETS = {
    'paint': ('acg:PaintedWood004', 1024, 'whiten'),     # painted clapboard / trim / sash base (tinted per building)
    'shingle': ('ph:grey_roof_01', 1024, 'lift'),           # asphalt shingles
    'shake': ('ph:roof_09', 1024, None),                  # cedar shakes
    'corr': ('ph:corrugated_iron', 1024, None),           # galvanised corrugated steel
    'corr_rust': ('ph:rusty_corrugated_iron', 1024, None),
    'log': ('ph:rough_wood', 1024, None),                 # peeled, weathered logs (grain along v)
    'endgrain': ('acg:TreeEnd005', 512, 'lift'),
    'block': ('ph:concrete_block_wall', 1024, 'lift'),      # concrete masonry units
    'concrete': ('ph:concrete_floor_02', 1024, 'lift'),     # poured foundations, slabs, steps
    'stone': ('ph:old_stone_wall', 1024, None),       # fieldstone footings and chimneys
    'brick': ('ph:brick_wall_02', 1024, None),
    'deck': ('ph:wood_planks_grey', 1024, None),          # porch decks and stairs (weathered grey)
    'board': ('ph:weathered_planks', 1024, None),         # rough board-and-batten (outhouse, sheds)
    'door': ('ph:rough_pine_door', 1024, None),           # a real plank door, as a whole-door texture
    'metal': ('ph:metal_plate_02', 512, 'lift'),            # galvanised flashing, gutters, steel
    'stain': ('ph:brown_planks_05', 1024, None),          # stained lap siding (log-home gables, motel)
}


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'bushed-build/1.0'})
    with urllib.request.urlopen(req, timeout=180) as r, open(path + '.part', 'wb') as f:
        f.write(r.read())
    os.replace(path + '.part', path)
    return path


def ph(asset, res):
    meta = json.load(open(get(f'https://api.polyhaven.com/files/{asset}', os.path.join(DL, 'meta', asset + '.json'))))
    out = {}
    for key, mk in (('d', 'Diffuse'), ('n', 'nor_gl')):
        f = meta[mk][res]['jpg']['url'] if 'jpg' in meta[mk][res] else meta[mk][res]['png']['url']
        out[key] = get(f, os.path.join(DL, 'ph', asset, os.path.basename(f)))
    return out


def acg(asset):
    z = get(f'https://ambientcg.com/get?file={asset}_1K-JPG.zip', os.path.join(DL, 'acg', asset + '.zip'))
    zf = zipfile.ZipFile(z)
    out = {}
    for n in zf.namelist():
        if n.endswith('_Color.jpg'): out['d'] = (zf, n)
        if n.endswith('_NormalGL.jpg'): out['n'] = (zf, n)
    return out


def load(src):
    if isinstance(src, tuple):
        return Image.open(io.BytesIO(src[0].read(src[1])))
    return Image.open(src)


def whiten(im):
    """a painted surface to a near-white paint base: keep the wear and grain as value, drop the hue"""
    g = ImageOps.grayscale(im)
    # high-pass: keep the grain and small chips, drop the big blotches (they read as dirt on a whole wall)
    from PIL import ImageFilter, ImageChops
    low = g.filter(ImageFilter.GaussianBlur(24))
    g = ImageChops.add(ImageChops.subtract(g, low, 1, 128), Image.new('L', g.size, 0))
    g = ImageOps.autocontrast(g, cutoff=1)
    # lift: paint is light, worn spots stay a little darker
    g = g.point(lambda v: int(196 + v * 0.22))
    return Image.merge('RGB', (g, g, g))


def lift(im, to=150, sat=0.35):
    """a dark scan to a lighter, greyer one (concrete block, galvanised steel): same texture, mean value moved to `to`"""
    im = ImageEnhance.Color(im).enhance(sat)
    g = ImageOps.grayscale(im)
    mean = sum(i * c for i, c in enumerate(g.histogram())) / (im.size[0] * im.size[1])
    k = to / max(mean, 1)
    return im.point(lambda v: min(255, int(v * k)))


def main():
    os.makedirs(OUT, exist_ok=True)
    credits = {}
    for name, (src, size, post) in SETS.items():
        kind, asset = src.split(':')
        files = ph(asset, '1k' if size <= 1024 else '2k') if kind == 'ph' else acg(asset)
        for key in ('d', 'n'):
            im = load(files[key]).convert('RGB')
            if im.size != (size, size):
                im = im.resize((size, size), Image.LANCZOS)
            if key == 'd' and post == 'whiten':
                im = whiten(im)
            if key == 'd' and post == 'lift':
                im = lift(im, {'metal': 165, 'shingle': 100, 'endgrain': 118}.get(name, 150), 0.6 if name == 'shingle' else 0.35)
            im.save(os.path.join(OUT, f'{name}_{key}.jpg'), quality=86, optimize=True)
        credits[name] = {'source': 'Poly Haven' if kind == 'ph' else 'ambientCG', 'id': asset, 'licence': 'CC0',
                         'url': f'https://polyhaven.com/a/{asset}' if kind == 'ph' else f'https://ambientcg.com/view?id={asset}'}
        print(name, '<-', src)
    json.dump(credits, open(os.path.join(OUT, 'index.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
