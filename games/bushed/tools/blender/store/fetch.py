#!/usr/bin/env python3
"""r10-shop: download the CC0 Poly Haven models and PBR textures the tourist centre / general store is dressed with
(run with `python3 -I fetch.py [ids...]`). Everything lands in <repo>/out/bushed/store_dl/ (gitignored):
models/<id>/<id>_<res>.gltf (+ .bin + textures/), tex/<id>/<id>_<map>_<res>.jpg. Existing files are skipped."""
import json, os, sys, urllib.request, concurrent.futures as cf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))
DL = os.path.join(ROOT, 'out', 'bushed', 'store_dl')
API = 'https://api.polyhaven.com/files/'

MODELS = ['CashRegister_01', 'vintage_radio_transceiver', 'hanging_industrial_lamp', 'caged_hanging_light', 'standing_chalkboard_01',
          'wooden_barrels_01', 'barrel_03', 'wicker_basket_01', 'wicker_basket_02', 'wooden_bucket_01', 'wooden_bucket_02',
          'old_military_crate', 'wooden_military_crate', 'cardboard_box_01', 'hand_truck', 'wooden_broom', 'dustpan',
          'WoodenChair_01', 'painted_wooden_chair_01', 'rubber_boots', 'fishermans_hat', 'life_jacket', 'binoculars',
          'vintage_binocular', 'seadogs_compass', 'metal_trash_can', 'propane_tank', 'wooden_ladder', 'painted_wooden_bench',
          'can_rusted', 'oil_tin', 'watering_can_metal_01', 'metal_jug', 'jug_01', 'vintage_oil_lamp', 'small_oil_can_01',
          'russian_food_cans_01', 'wooden_lantern_01', 'folding_wooden_stool', 'wine_barrel_01', 'mantel_clock_01',
          'vintage_telephone_wall_clock', 'barrel_stove', 'pull_chain_light_socket', 'lightbulb_01', 'wooden_bowl_01',
          'magnifying_glass_01', 'measuring_tape_01', 'pocket_watch', 'vintage_lighter', 'old_tyre', 'Barrel_02',
          # r12-shop: the owners' kitchen and front room behind the shop, the yard round the house
          'painted_wooden_table', 'painted_wooden_chair_02', 'electric_stove', 'painted_wooden_cabinet', 'painted_wooden_sofa',
          'ArmChair_01', 'vintage_electric_kettle', 'pot_enamel_01', 'wooden_cutting_board', 'planter_box_01', 'planter_box_02',
          'potted_plant_01', 'potted_plant_02', 'small_lpg_tank', 'security_light', 'side_table_01', 'watering_can_metal_01']
TEXTURES = {  # id -> {map: res}
    'wood_floor_worn': '2k', 'stained_pine': '1k', 'wood_cabinet_worn_long': '1k', 'white_planks_clean': '1k',
    'wood_planks_grey': '1k', 'weathered_brown_planks': '1k', 'worn_corrugated_iron': '1k', 'rusty_metal_02': '1k',
    'rusty_painted_metal': '1k', 'plywood': '1k', 'painted_plaster_wall': '1k', 'old_planks_02': '1k', 'wood_table_001': '1k',
    'dark_wood': '1k', 'brown_planks_03': '1k', 'green_metal_rust': '1k', 'painted_metal_shutter': '1k', 'corrugated_iron': '1k',
    'wood_peeling_paint_weathered': '1k', 'rough_wood': '1k', 'fine_grained_wood': '1k', 'laminate_floor_02': '1k',
    'worn_planks': '1k', 'beige_wall_001': '1k', 'metal_plate': '1k', 'leather_red_02': '1k', 'church_bricks_02': '1k',
    'distressed_painted_planks': '1k', 'blue_painted_planks': '1k', 'rusty_metal_sheet': '1k', 'metal_plate_02': '1k', 'rusty_metal_03': '1k',
    'chipped_concrete': '1k', 'painted_concrete': '1k', 'peeling_painted_wall': '1k', 'poly_wool_herringbone': '1k',
    # round 2: the stove, the cooler, the chainsaw, the pelts / snowshoes / blankets / rope / chinking
    'rusty_metal_04': '1k', 'rusty_metal_05': '1k', 'rust_coarse_01': '1k', 'metal_grate_rusty': '1k', 'rusty_metal_grid': '1k',
    'wool_boucle': '1k', 'knitted_fleece': '1k', 'brown_leather': '1k', 'fabric_leather_01': '1k', 'rough_linen': '1k',
    # r12-shop: the house (wallpaper, kitchen linoleum, curtains, chimney brick, kitchen cabinets, fieldstone)
    'decrepit_wallpaper': '2k', 'old_linoleum_flooring_01': '1k', 'gingham_check': '1k', 'fabric_pattern_05': '1k',
    'fabric_pattern_07': '1k', 'large_red_bricks': '1k', 'kitchen_wood': '1k', 'stacked_stone_wall': '1k', 'dirty_carpet': '1k',
    'clay_plaster': '1k', 'white_plaster_rough_01': '1k', 'rubberized_track': '1k', 'blue_metal_plate': '1k', 'faux_fur_geometric': '1k', 'curly_teddy_natural': '1k',
}


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'bushed-asset-fetch'})
    with urllib.request.urlopen(req, timeout=120) as r, open(path + '.part', 'wb') as f:
        f.write(r.read())
    os.replace(path + '.part', path)


def files(aid):
    req = urllib.request.Request(API + aid, headers={'User-Agent': 'bushed-asset-fetch'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def model(aid, res='1k'):
    d = files(aid)['gltf']
    r = res if res in d else sorted(d.keys())[0]
    g = d[r]['gltf']
    base = os.path.join(DL, 'models', aid)
    jobs = [(g['url'], os.path.join(base, f'{aid}_{r}.gltf'))]
    for rel, inc in g.get('include', {}).items():
        jobs.append((inc['url'], os.path.join(base, rel)))
    for u, p in jobs:
        get(u, p)
    return aid, r


def texture(tid, res):
    d = files(tid)
    out = []
    for mp in ('Diffuse', 'nor_gl', 'arm'):
        if mp not in d:
            continue
        rr = res if res in d[mp] else '1k'
        f = d[mp][rr]['jpg'] if 'jpg' in d[mp][rr] else d[mp][rr]['png']
        ext = f['url'].rsplit('.', 1)[1]
        name = {'Diffuse': 'diff', 'nor_gl': 'nor', 'arm': 'arm'}[mp]
        p = os.path.join(DL, 'tex', tid, f'{tid}_{name}_{rr}.{ext}')
        get(f['url'], p)
        out.append(p)
    return tid, out


if __name__ == '__main__':
    want = sys.argv[1:]
    with cf.ThreadPoolExecutor(8) as ex:
        futs = [ex.submit(model, m) for m in MODELS if not want or m in want]
        futs += [ex.submit(texture, t, r) for t, r in TEXTURES.items() if not want or t in want]
        for f in cf.as_completed(futs):
            try:
                print('ok', f.result()[0], flush=True)
            except Exception as e:  # noqa
                print('FAIL', e, flush=True)
