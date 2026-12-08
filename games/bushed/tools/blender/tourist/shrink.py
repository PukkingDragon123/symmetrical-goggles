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
CAPS = {
    'bigfoot_statue': (2048, 1024, 1024),
    'annex': (1024, 512, 512),
    'exhibits': (1024, 512, 256),
    'souvenirs': (2048, 256, 256),
    'bobble': (512, 256, 256),
}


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
        src = j['textures'][tex['index']]['source']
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
    # rebuild the binary chunk: every bufferView in order, images replaced
    views = j['bufferViews']
    img_view = {im['bufferView']: i for i, im in enumerate(j.get('images', [])) if 'bufferView' in im}
    out = bytearray()
    before = after = 0
    for vi, v in enumerate(views):
        data = blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        if vi in img_view:
            ii = img_view[vi]
            im = Image.open(io.BytesIO(data))
            c, kind = cap.get(ii, (mc, 'color'))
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


if __name__ == '__main__':
    for n in sys.argv[1:] or list(CAPS):
        shrink(n)
