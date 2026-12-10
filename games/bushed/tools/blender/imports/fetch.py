#!/usr/bin/env python3
"""r12-props: download the imported realistic props (Poly Haven CC0 first, then Sketchfab CC0 / CC BY) into
<repo>/out/bushed/imports_dl/<id>/ (gitignored). Run from the repo root:  python3 games/bushed/tools/blender/imports/fetch.py [ids...]
Poly Haven: the 1k glTF (+ bin + textures) and the asset's authors. Sketchfab: lowpix's fetch (downloadable, licence
checked, noai-tagged refused) writes ATTRIBUTION.json beside the glTF. Every download records source.json (author,
licence, url) that prep.py copies into the shipped credits. Existing downloads are skipped. Delete the
sources after prep.py (keep each source.json): fetch.py downloads a model again when its files are gone."""
import json, os, sys, urllib.request, concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
sys.path.insert(0, ROOT)
DL = os.path.join(ROOT, 'out', 'bushed', 'imports_dl')
UA = {'User-Agent': 'bushed-asset-fetch'}
PH = open(os.path.join(HERE, 'polyhaven_picks.txt')).read().split()
SF = json.load(open(os.path.join(HERE, 'sketchfab_picks.json')))


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r, open(path + '.part', 'wb') as f:
        f.write(r.read())
    os.replace(path + '.part', path)


def jget(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def have(base):
    """a finished download: its source.json and the model (the sources are deleted after prep.py, keeping the json)"""
    return os.path.exists(os.path.join(base, 'source.json')) and any(f.endswith(('.gltf', '.glb')) for _, _, fs in os.walk(base) for f in fs)


def polyhaven(aid):
    base = os.path.join(DL, aid)
    if have(base):
        return aid
    d = jget('https://api.polyhaven.com/files/' + aid)['gltf']
    r = '1k' if '1k' in d else sorted(d.keys())[0]
    g = d[r]['gltf']
    get(g['url'], os.path.join(base, f'{aid}_{r}.gltf'))
    for rel, inc in g.get('include', {}).items():
        get(inc['url'], os.path.join(base, rel))
    info = jget('https://api.polyhaven.com/info/' + aid)
    json.dump({'id': aid, 'source': 'Poly Haven', 'name': info['name'], 'author': ', '.join(info['authors'].keys()), 'licence': 'CC0 1.0',
               'url': f'https://polyhaven.com/a/{aid}'}, open(os.path.join(base, 'source.json'), 'w'), indent=1)
    return aid


def sketchfab(p):
    from lowpix.sketchfab import fetch
    base = os.path.join(DL, p['id'])
    if have(base):
        return p['id']
    import time, urllib.error
    for k in range(8):  # Sketchfab rate-limits downloads (429): back off and retry
        try:
            fetch(p['uid'], base)
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 7:
                raise
            time.sleep(30 + 30 * k)
    att = json.load(open(os.path.join(base, 'ATTRIBUTION.json')))
    lic = {'cc0': 'CC0 1.0', 'by': 'CC BY 4.0'}.get(att['licence'])
    if not lic:
        raise ValueError(f"{p['id']}: licence {att['licence']} not allowed (CC0 / CC BY only)")
    json.dump({'id': p['id'], 'source': 'Sketchfab', 'name': att['name'], 'author': att['author'], 'author_url': att.get('author_url'),
               'licence': lic, 'url': att.get('source') or f"https://sketchfab.com/3d-models/{p['uid']}"}, open(os.path.join(base, 'source.json'), 'w'), indent=1)
    return p['id']


if __name__ == '__main__':
    want = set(sys.argv[1:])
    with cf.ThreadPoolExecutor(6) as ex, cf.ThreadPoolExecutor(1) as sx:  # Sketchfab one at a time
        futs = {ex.submit(polyhaven, a): a for a in PH if not want or a in want}
        futs.update({sx.submit(sketchfab, p): p['id'] for p in SF if not want or p['id'] in want})
        for f in cf.as_completed(futs):
            try:
                print('ok', f.result(), flush=True)
            except Exception as e:  # noqa
                print('FAIL', futs[f], str(e)[:200], flush=True)
