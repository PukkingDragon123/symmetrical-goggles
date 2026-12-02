#!/usr/bin/env python3
"""Download the CC0 Poly Haven textures and models the cabin is built from (run with `python3 -I fetch.py`).

Everything lands in <repo>/out/bushed/cabin_dl/ (gitignored): tex/<id>/<id>_<map>_<res>.jpg and
models/<id>/<id>_<res>.gltf (+ .bin + textures/). Existing files are skipped. Poly Haven assets are CC0.
"""
import json, os, sys, urllib.request, concurrent.futures as cf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))
DL = os.path.join(ROOT, 'out', 'bushed', 'cabin_dl')

# texture id -> {map: resolution}
TEXTURES = {
    'rough_wood': {'Diffuse': '2k', 'nor_gl': '1k', 'arm': '1k'},
    'weathered_planks': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'old_wood_floor': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'wood_planks_grey': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'stacked_stone_wall': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'white_rough_plaster': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'rusty_metal_02': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'pine_bark': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'fabric_pattern_07': {'Diffuse': '1k', 'nor_gl': '1k'},
    'poly_wool_herringbone': {'Diffuse': '1k', 'nor_gl': '1k'},
    'caban': {'Diffuse': '1k', 'nor_gl': '1k'},
    'wood_chips': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'brown_mud_leaves_01': {'Diffuse': '1k', 'nor_gl': '1k'},
    'mossy_rock': {'Diffuse': '1k', 'nor_gl': '1k'},
}

MODELS = [
    'WoodenChair_01', 'Rockingchair_01', 'wooden_stool_02', 'Lantern_01', 'vintage_oil_lamp', 'wooden_candlestick',
    'pot_enamel_01', 'brass_pot_01', 'brass_pan_01', 'jug_01', 'metal_jug', 'wooden_bucket_01', 'wooden_bucket_02',
    'wooden_bowl_01', 'wooden_spoon', 'wooden_cutting_board', 'wicker_basket_01', 'can_rusted', 'oil_tin',
    'rubber_boots', 'fishermans_hat', 'garden_gloves_01', 'binoculars', 'bolt_action_rifle_7_62', 'hatchet',
    'wooden_axe', 'wooden_axe_02', 'handsaw_wood', 'mantel_clock_01', 'hanging_picture_frame_01', 'hanging_picture_frame_02',
    'standing_picture_frame_01', 'postcard_set_01', 'round_spectacles', 'pocket_watch', 'vintage_suitcase', 'ammo_box',
    'wooden_crate_01', 'mousetrap', 'modified_thermos', 'decorative_book_set_01', 'wooden_broom', 'tree_stump_01',
    'stone_fire_pit', 'metal_jerrycan', 'rusted_spade_01', 'wine_bottles_01', 'wooden_ladder', 'rock_moss_set_01',
    'watering_can_metal_01', 'barrel_stove', 'Barrel_01', 'dead_tree_trunk', 'bark_debris_01', 'wooden_lantern_01',
]


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'bushed-cabin-build/1.0'})
    with urllib.request.urlopen(req, timeout=120) as r, open(path + '.part', 'wb') as f:
        f.write(r.read())
    os.replace(path + '.part', path)
    return path


def files(asset):
    p = os.path.join(DL, 'meta', asset + '.json')
    if not os.path.exists(p):
        get(f'https://api.polyhaven.com/files/{asset}', p)
    return json.load(open(p))


def texture_jobs(tid, maps):
    f = files(tid)
    out = []
    for m, res in maps.items():
        if m not in f and m == 'Diffuse':  # fabrics ship colour variants instead
            m = sorted(k for k in f if k.startswith('col'))[0]
        if m not in f:
            print('no map', tid, m); continue
        e = f[m][res]['jpg']
        out.append((e['url'], os.path.join(DL, 'tex', tid, os.path.basename(e['url']))))
    return out


def model_jobs(mid, res='1k'):
    f = files(mid)
    g = f['gltf'][res]['gltf']
    base = os.path.join(DL, 'models', mid)
    out = [(g['url'], os.path.join(base, os.path.basename(g['url'])))]
    for rel, e in g.get('include', {}).items():
        out.append((e['url'], os.path.join(base, rel)))
    return out


def main():
    only = set(sys.argv[1:])
    jobs = []
    for tid, maps in TEXTURES.items():
        if not only or tid in only:
            jobs += texture_jobs(tid, maps)
    for mid in MODELS:
        if not only or mid in only:
            try:
                jobs += model_jobs(mid)
            except Exception as e:  # noqa: BLE001
                print('no model', mid, e)
    with cf.ThreadPoolExecutor(8) as ex:
        futs = {ex.submit(get, u, p): p for u, p in jobs}
        for fu in cf.as_completed(futs):
            try:
                fu.result()
            except Exception as e:  # noqa: BLE001
                print('FAIL', futs[fu], e)
    print('files', len(jobs))


if __name__ == '__main__':
    main()
