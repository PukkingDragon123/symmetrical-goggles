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
    'fabric_pattern_05': {'Diffuse': '1k', 'nor_gl': '1k'},
    'roof_09': {'Diffuse': '1k', 'nor_gl': '1k', 'arm': '1k'},
    'brown_leather': {'Diffuse': '1k', 'nor_gl': '1k'},
    'curly_teddy_natural': {'Diffuse': '1k', 'nor_gl': '1k'},
}

# ambientCG (CC0) material sets, fetched as 1K-JPG zips into acg/<id>/
ACG = ['TreeEnd005', 'TreeEnd002', 'Fabric080', 'Fabric016', 'Carpet001', 'Paper001', 'Fabric068']
# Sketchfab (CC-BY 4.0, credited in CREDITS.md): uid -> local name
SKETCHFAB = {'871d7adf536b45c5b2c27f7e2f15e33e': 'snowshoes', '730e9269cdb647f1898b2b87190d6b4e': 'jacket'}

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
    'long_life_food', 'book_encyclopedia_set_01', 'cleaner_tin_01',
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
    # ambientCG zips (unpacked flat, names checked) and Sketchfab downloads (the API is authenticated by the proxy)
    import zipfile
    for k in ACG:
        z = os.path.join(DL, 'acg', k + '.zip')
        get(f'https://ambientcg.com/get?file={k}_1K-JPG.zip', z)
        with zipfile.ZipFile(z) as f:
            os.makedirs(os.path.join(DL, 'acg', k), exist_ok=True)
            for n in f.namelist():
                if '/' in n or '..' in n or not n.lower().endswith(('.jpg', '.png')):
                    continue
                p = os.path.join(DL, 'acg', k, n)
                if not os.path.exists(p):
                    open(p, 'wb').write(f.read(n))
    for uid, name in SKETCHFAB.items():
        out = os.path.join(DL, 'sketchfab', uid)
        if os.path.exists(out):
            continue
        d = json.loads(urllib.request.urlopen(f'https://api.sketchfab.com/v3/models/{uid}/download', timeout=60).read())
        kind = 'glb' if name == 'jacket' else 'gltf'
        z = get(d[kind]['url'], os.path.join(DL, 'sketchfab', f'{uid}.{"glb" if kind == "glb" else "zip"}'))
        os.makedirs(out, exist_ok=True)
        if kind == 'gltf':
            with zipfile.ZipFile(z) as f:
                for n in f.namelist():
                    if '..' in n or n.startswith('/') or n.endswith('/'):
                        continue
                    p = os.path.join(out, n); os.makedirs(os.path.dirname(p), exist_ok=True)
                    open(p, 'wb').write(f.read(n))
        else:
            glb_to_gltf(z, out)


def glb_to_gltf(path, out):
    """split a .glb into scene.gltf + scene.bin + image files (so the atlas builder can read the textures)"""
    import struct
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    o = 20 + jl
    bl = struct.unpack('<I', b[o:o + 4])[0]
    binc = b[o + 8:o + 8 + bl]
    os.makedirs(os.path.join(out, 'textures'), exist_ok=True)
    for i, im in enumerate(j.get('images', [])):
        if 'bufferView' not in im:
            continue
        bv = j['bufferViews'][im['bufferView']]
        data = binc[bv.get('byteOffset', 0): bv.get('byteOffset', 0) + bv['byteLength']]
        ext = '.png' if im.get('mimeType') == 'image/png' else '.jpg'
        name = f'textures/img{i}{ext}'
        open(os.path.join(out, name), 'wb').write(data)
        im.pop('bufferView'); im.pop('mimeType', None); im['uri'] = name
    open(os.path.join(out, 'scene.bin'), 'wb').write(binc)
    j['buffers'] = [{'byteLength': len(binc), 'uri': 'scene.bin'}]
    json.dump(j, open(os.path.join(out, 'scene.gltf'), 'w'))


if __name__ == '__main__':
    main()
