"""Texture budget pass for the tourist GLBs (system python3 + Pillow; run after the Blender builds).

The Blender bakes come out at one resolution for every map. In the game the colour map carries the look; the normal
and ORM maps can be smaller without anyone seeing it. This rewrites each GLB in place:
  * baseColor / emissive maps: capped at MAX_COLOR (the statue keeps its 2k colour map)
  * normal maps: capped at MAX_NORMAL
  * occlusion / roughness / metalness maps: capped at MAX_ORM
Images shared between slots keep the largest cap of the slots that use them. Re-encoded as JPEG (normals q92, others
q86) unless the image has alpha.

  python3 tools/blender/tourist/shrink.py [names...]
"""
import io, json, struct, sys, os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'public', 'assets', 'models', 'tourist')
# (colour, normal, ORM) caps; TILE_CAP applies to square tiling photo maps (walls, floors: 512 px per metre is plenty)
CAPS = {
    'bigfoot_statue': (2048, 1024, 512),
    'annex': (2048, 512, 256),
    'exhibits': (512, 256, 128),
    'souvenirs': (1024, 256, 128),
    'bobble': (512, 128, 128),
    'museum2': (1024, 512, 256),
    'shop2': (1024, 512, 256),
}
TILE_CAP = {'annex': 512}
# printed matter (lettering, maps, photographs) keeps its full resolution whatever the cap
KEEP = {'m2_notes': 2048, 'map_laurentides': 2048, 'diorama_back': 1536, 's2_prints': 2048, 's2_tees': 2048, 's2_photoop_art': 1536,
        's2_rack_col': 2048, 'bull_col': 1024,
        'box_print': 2048, 'banner': 1024}  # r11-toys: the blind box's printed atlas and the counter's display card


def shrink(name):
    path = os.path.join(OUT, name + '.glb')
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    bin_start = 20 + jl + 8
    binl = struct.unpack('<I', b[20 + jl:24 + jl])[0]
    blob = b[bin_start:bin_start + binl]
    mc, mn, mo = CAPS[name]
    cap = {}  # image index -> (cap, kind)

    def mark(tex, c, kind):
        if tex is None:
            return
        t = j['textures'][tex['index']]
        src = t.get('source', t.get('extensions', {}).get('EXT_texture_webp', {}).get('source'))
        if src is None:
            return
        old = cap.get(src)
        if old is None or c > old[0]:
            cap[src] = (c, kind)

    for m in j.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        mark(pbr.get('baseColorTexture'), mc, 'color')
        mark(m.get('emissiveTexture'), mc, 'color')
        mark(m.get('normalTexture'), mn, 'normal')
        mark(pbr.get('metallicRoughnessTexture'), mo, 'orm')
        mark(m.get('occlusionTexture'), mo, 'orm')
    # r11-toys: Blender exports one copy of a print per material that uses it (s2_prints, s2_prints.001, ...): textures
    # of a same-named image with the same pixels point at the first copy and the spare shrinks to 4 px (never loaded)
    views = j['bufferViews']
    spare = set()
    imgs = j.get('images', [])
    for a in range(len(imgs)):
        for c in range(a + 1, len(imgs)):
            if c in spare or a in spare or imgs[a].get('name') != imgs[c].get('name') or 'bufferView' not in imgs[c]:
                continue
            ga, gc = (Image.open(io.BytesIO(blob[views[imgs[k]['bufferView']].get('byteOffset', 0):][:views[imgs[k]['bufferView']]['byteLength']]))
                      for k in (a, c))
            if ga.size != gc.size:
                continue
            pa, pc = (g.convert('L').resize((64, 64)).tobytes() for g in (ga, gc))
            if sum(abs(x - y) for x, y in zip(pa, pc)) / 4096 < 3:
                spare.add(c)
                for t in j['textures']:
                    if t.get('source') == c:
                        t['source'] = a
                cap[c] = (4, 'color')
    # rebuild the binary chunk: every bufferView in order, images replaced
    img_view = {im['bufferView']: i for i, im in enumerate(j.get('images', [])) if 'bufferView' in im}
    out = bytearray()
    before = after = 0
    for vi, v in enumerate(views):
        data = blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        if vi in img_view:
            ii = img_view[vi]
            im = Image.open(io.BytesIO(data))
            c, kind = cap.get(ii, (mc, 'color'))
            nm = j['images'][ii].get('name', '')
            if nm in KEEP and ii not in spare:
                c = KEEP[nm]
            if kind == 'color' and im.width == im.height and name in TILE_CAP:
                c = min(c, TILE_CAP[name])
            before += im.width * im.height
            if max(im.size) > c:
                k = c / max(im.size)
                im = im.resize((max(4, round(im.width * k)), max(4, round(im.height * k))), Image.LANCZOS)
                alpha = im.mode in ('RGBA', 'LA') and im.getextrema()[-1][0] < 255
                buf = io.BytesIO()
                if alpha:
                    im.save(buf, 'PNG', optimize=True)
                    j['images'][ii]['mimeType'] = 'image/png'
                else:
                    im.convert('RGB').save(buf, 'JPEG', quality=92 if kind == 'normal' else 86, optimize=True)
                    j['images'][ii]['mimeType'] = 'image/jpeg'
                data = buf.getvalue()
            after += im.width * im.height
        while len(out) % 4:
            out.append(0)
        v['byteOffset'] = len(out)
        v['byteLength'] = len(data)
        out += data
    while len(out) % 4:
        out.append(0)
    j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
    open(path, 'wb').write(glb)
    print(f'{name}: texels {before / 1e6:.1f}M -> {after / 1e6:.1f}M, file {len(b) / 1e6:.1f} -> {len(glb) / 1e6:.1f} MB')


def swap(name, material, image_path):
    """put a regenerated print (print2d.py) into a built GLB in place: the base colour image of `material`"""
    path = os.path.join(OUT, name + '.glb')
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    mat = next(m for m in j['materials'] if m['name'] == material)
    img = j['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']
    new = open(image_path, 'rb').read()
    bin_start = 20 + jl + 8
    blob = b[bin_start:bin_start + struct.unpack('<I', b[20 + jl:24 + jl])[0]]
    out = bytearray()
    for vi, v in enumerate(j['bufferViews']):
        data = new if vi == j['images'][img]['bufferView'] else blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        while len(out) % 4:
            out.append(0)
        v['byteOffset'] = len(out)
        v['byteLength'] = len(data)
        out += data
    while len(out) % 4:
        out.append(0)
    j['images'][img]['mimeType'] = 'image/png' if image_path.endswith('.png') else 'image/jpeg'
    j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out))
    print(f'{name}: {material} <- {image_path}')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--swap']:
        swap(*sys.argv[2:5])
    else:
        for n in sys.argv[1:] or list(CAPS):
            shrink(n)
