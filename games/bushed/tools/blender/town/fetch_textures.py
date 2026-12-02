# Grosnez's textures: Poly Haven (CC0) photo-scanned PBR sets, kept photographic (albedo with the scan's own ambient
# occlusion multiplied in, normal map, roughness map; recoloured clapboard for the false fronts), then brought down to
# the game's realistic low-poly texel density: ~192 px per metre of the texture's real-world size (a power of two,
# 128..512 px, Lanczos, no dithering). The game shows them with nearest magnification (crisp texels up close).
#   python3 tools/blender/town/fetch_textures.py      (writes public/assets/textures/town/*.jpg)
import json, os, sys, urllib.request, io
import numpy as np
from PIL import Image, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), '../../../public/assets/textures/town')
CACHE = sys.argv[1] if len(sys.argv) > 1 else '/tmp/ph_town'
os.makedirs(OUT, exist_ok=True); os.makedirs(CACHE, exist_ok=True)

# name in game <- (poly haven id, kuwahara radius, recolours {suffix: (hue deg, saturation, value scale)})
SETS = {
    'asphalt': ('asphalt_02', 2, {}),
    'sidewalk': ('concrete_pavement_02', 2, {}),
    'apron': ('concrete_floor_worn_001', 2, {}),
    'lot': ('gravel_concrete', 2, {}),
    'clapboard': ('blue_painted_planks', 2, {'_red': (2, 0.55, 0.9), '_cream': (42, 0.22, 1.25), '_green': (110, 0.28, 0.95), '_mustard': (40, 0.55, 1.15)}),
    'boards': ('white_planks_clean', 2, {}),
    'siding_old': ('weathered_plank_siding', 2, {}),
    'brick': ('brick_wall_02', 2, {}),
    'shingles': ('grey_roof_01', 2, {}),
    'tin': ('corrugated_iron_02', 1, {}),
    'tin_rust': ('rusty_corrugated_iron', 2, {}),
    'shutter': ('painted_metal_shutter', 1, {}),
}

# real-world size of each scan (m), for the texel density
TILE = {'asphalt': 3, 'sidewalk': 1.8, 'apron': 3, 'lot': 2.12, 'clapboard': 1, 'boards': 1.8, 'siding_old': 1.57, 'brick': 2,
        'shingles': 3, 'tin': 2.7, 'tin_rust': 2, 'shutter': 2}
PPM = 192
def px_for(name):
    import math
    return int(min(512, max(128, 2 ** round(math.log2(TILE[name] * PPM)))))
def shrink(im, n):
    return im.resize((n, n), Image.LANCZOS)

def get(url, path):
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={'User-Agent': 'bushed-texture-fetch'})
        with urllib.request.urlopen(req, timeout=60) as r, open(path, 'wb') as f: f.write(r.read())
    return path

def kuwahara(img, r):
    a = np.asarray(img, dtype=np.float32) / 255
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    H, W = lum.shape
    pad = lambda x: np.pad(x, ((r, r), (r, r)) + ((0, 0),) * (x.ndim - 2), mode='wrap')
    def boxsum(x):
        x = pad(x)
        c = x.cumsum(0).cumsum(1)
        c = np.pad(c, ((1, 0), (1, 0)) + ((0, 0),) * (x.ndim - 2))
        return c
    L, L2, C = boxsum(lum), boxsum(lum * lum), boxsum(a)
    n = (r + 1) ** 2
    best = None; bestv = None; out = np.zeros_like(a)
    for dy0, dx0 in ((0, 0), (0, r), (r, 0), (r, r)):
        y0 = np.arange(H)[:, None] + dy0; x0 = np.arange(W)[None, :] + dx0
        y1, x1 = y0 + r + 1, x0 + r + 1
        s = lambda c: c[y1, x1] - c[y0, x1] - c[y1, x0] + c[y0, x0]
        m = s(L) / n; v = s(L2) / n - m * m
        col = np.stack([s(C[..., k]) for k in range(3)], -1) / n
        if bestv is None: bestv = v; out = col
        else:
            sel = v < bestv; bestv = np.where(sel, v, bestv); out = np.where(sel[..., None], col, out)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

def recolour(img, hue, sat, val):
    hsv = np.asarray(img.convert('HSV'), dtype=np.float32)
    hsv[..., 0] = hue / 360 * 255
    hsv[..., 1] = np.clip(hsv[..., 1] * 0 + sat * 255 * (0.6 + 0.4 * hsv[..., 2] / 255), 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * val, 0, 255)
    return Image.fromarray(hsv.astype(np.uint8), 'HSV').convert('RGB')

for name, (pid, kr, recol) in SETS.items():
    files = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{pid}', headers={'User-Agent': 'bushed-texture-fetch'}), timeout=60))
    diff = get(files['Diffuse']['1k']['jpg']['url'], f'{CACHE}/{pid}_diff.jpg')
    nor = get(files['nor_gl']['1k']['jpg']['url'], f'{CACHE}/{pid}_nor.jpg')
    alb = Image.open(diff).convert('RGB')
    rough = get(files['Rough']['1k']['jpg']['url'], f'{CACHE}/{pid}_rough.jpg')
    try:
        ao = Image.open(get(files['AO']['1k']['jpg']['url'], f'{CACHE}/{pid}_ao.jpg')).convert('L')
        a = np.asarray(ao, np.float32)[..., None] / 255
        alb = Image.fromarray(np.clip(np.asarray(alb, np.float32) * (0.45 + 0.55 * a), 0, 255).astype(np.uint8))
    except Exception:
        pass
    n = px_for(name)
    paint = shrink(alb, n)
    paint.save(f'{OUT}/{name}.jpg', quality=92)
    shrink(Image.open(rough).convert('L'), n).save(f'{OUT}/{name}_r.jpg', quality=90)
    for suf, (h, s, v) in recol.items(): recolour(paint, h, s, v).save(f'{OUT}/{name}{suf}.jpg', quality=86)
    shrink(Image.open(nor).convert('RGB'), n).save(f'{OUT}/{name}_n.jpg', quality=92)
    print(name, pid, 'ok')
