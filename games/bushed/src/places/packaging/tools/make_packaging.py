#!/usr/bin/env python3
# Builds the packaging atlas: every label, carton dieline, tin lid and food surface in designs.py painted at real
# size, packed into one 4096 colour atlas with matching normal and roughness/metalness maps.
#
#   python3 src/places/packaging/tools/make_packaging.py            (from games/bushed)
#   python3 src/places/packaging/tools/make_packaging.py --only coffee,beans --sheet /tmp/x.png   (preview pieces)
#
# Outputs public/assets/textures/packaging/{pack_2k.jpg, pack_1k.jpg, pack_n.jpg, pack_orm.jpg} and
# src/places/packaging/atlas.ts. Sources (images, fonts) are listed with their licences in sources.json and cached
# in ~/.cache/bushed-packaging.
import os, sys, json, math, argparse, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import designs
from pk import Canvas, PIXEL  # r11-fonts: PIXEL picks the 2k filter

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
OUT_TEX = os.path.join(ROOT, 'public', 'assets', 'textures', 'packaging')
OUT_TS = os.path.join(ROOT, 'src', 'places', 'packaging', 'atlas.ts')
S = 4096
PAD = 6


def pack(sizes, width):
    """shelf packer: {key: (w, h)} -> {key: (x, y)} or None"""
    order = sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0]))
    pos, x, y, row = {}, 0, 0, 0
    for k in order:
        w, h = sizes[k][0] + PAD * 2, sizes[k][1] + PAD * 2
        w, h = w + (w & 1), h + (h & 1)  # r11-fonts: even origins, so a pixel-type texel of pack_2k is a whole 2x2 here
        if x + w > width:
            x, y, row = 0, y + row, 0
        if w > width:
            return None
        pos[k] = (x + PAD, y + PAD)
        x += w
        row = max(row, h)
    if y + row > width:
        return None
    return pos


def normal_from_height(h, strength):
    a = h.astype(np.float32) / 255.0
    gx = np.zeros_like(a)
    gy = np.zeros_like(a)
    gx[:, 1:-1] = (a[:, 2:] - a[:, :-2]) * 0.5
    gy[1:-1, :] = (a[2:, :] - a[:-2, :]) * 0.5
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(a)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / l, ny / l, nz / l], -1)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)


def bleed(arr, p):
    pad = [(p, p), (p, p)] + ([(0, 0)] if arr.ndim == 3 else [])
    return np.pad(arr, pad, mode='edge')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--sheet', default='')
    ap.add_argument('--dpm', type=float, default=0)
    args = ap.parse_args()
    P = designs.PIECES
    only = [k for k in args.only.split(',') if k]
    if only:
        # preview: paint the named pieces and lay them out on a sheet
        dpm = args.dpm or 2.4
        ims = []
        for k in only:
            p = P[k]
            c = Canvas(p['w'], p['h'], dpm * p['k'], p['bg'], p['sub'], seed=sum(map(ord, k)))
            t = time.time()
            p['fn'](c)
            rgb, r, m, h = c.render()
            print(k, rgb.size, f'{time.time() - t:.1f}s')
            ims.append(rgb)
        W = max(i.width for i in ims)
        H = sum(i.height + 10 for i in ims)
        sheet = Image.new('RGB', (W, H), (40, 40, 40))
        y = 0
        for i in ims:
            sheet.paste(i, (0, y))
            y += i.height + 10
        sheet.save(args.sheet or '/tmp/pack_preview.png')
        return
    # choose the density: fill ~80 % of the atlas
    area = sum(p['w'] * p['h'] * p['k'] ** 2 for p in P.values())
    dpm = args.dpm or math.sqrt(0.8 * S * S / area)
    while True:
        sizes = {k: (max(4, int(round(p['w'] * dpm * p['k']))), max(4, int(round(p['h'] * dpm * p['k'])))) for k, p in P.items()}
        pos = pack(sizes, S)
        if pos:
            break
        dpm *= 0.97
    print(f'{len(P)} pieces, {dpm:.3f} px/mm base')
    col = np.zeros((S, S, 3), np.uint8)
    col[:] = (128, 120, 110)
    nrm = np.zeros((S, S, 3), np.uint8)
    nrm[:] = (128, 128, 255)
    orm = np.zeros((S, S, 3), np.uint8)
    orm[:] = (255, 200, 0)
    rects, mm = {}, {}
    t0 = time.time()
    for k, p in P.items():
        w, h = sizes[k]
        x, y = pos[k]
        c = Canvas(p['w'], p['h'], dpm * p['k'], p['bg'], p['sub'], seed=sum(map(ord, k)))
        p['fn'](c)
        rgb, r, m, hh = c.render()
        rgb = np.asarray(rgb.resize((w, h), Image.LANCZOS))
        r = np.asarray(r.resize((w, h), Image.BOX))
        m = np.asarray(m.resize((w, h), Image.BOX))
        hh = np.asarray(hh.resize((w, h), Image.BOX))
        n = normal_from_height(hh, strength=2.2 * dpm * p['k'])
        o = np.stack([np.full_like(r, 255), r, m], -1)
        col[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = bleed(rgb, PAD)
        nrm[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = bleed(n, PAD)
        orm[y - PAD:y + h + PAD, x - PAD:x + w + PAD] = bleed(o, PAD)
        rects[k] = [x, y, w, h]
        mm[k] = [round(p['w'], 3), round(p['h'], 3)]
    print(f'painted in {time.time() - t0:.0f}s')
    os.makedirs(OUT_TEX, exist_ok=True)
    # art direction v3 (texture crunch): ship 2048 and 1024 colour, 1024 normal and roughness/metal; the 4096 paint
    # is the master the smaller ones are filtered from
    ci = Image.fromarray(col)
    # r11-fonts: the 2k colour by an exact 2:1 box in pixel mode, so pixel type set on whole 2k texels stays hard-edged
    ci.resize((S // 2, S // 2), Image.BOX if PIXEL else Image.LANCZOS).save(os.path.join(OUT_TEX, 'pack_2k.jpg'), quality=90, subsampling=0, optimize=True)
    ci.resize((S // 4, S // 4), Image.BOX if PIXEL else Image.LANCZOS).save(os.path.join(OUT_TEX, 'pack_1k.jpg'), quality=92, subsampling=0, optimize=True)  # r11-fonts: low/medium: an even average, no ringing
    Image.fromarray(nrm).resize((S // 4, S // 4), Image.LANCZOS).save(os.path.join(OUT_TEX, 'pack_n.jpg'), quality=92, subsampling=0, optimize=True)
    Image.fromarray(orm).resize((S // 4, S // 4), Image.BOX).save(os.path.join(OUT_TEX, 'pack_orm.jpg'), quality=92, subsampling=0, optimize=True)
    with open(OUT_TS, 'w') as f:
        f.write('// generated by src/places/packaging/tools/make_packaging.py: pixel rectangles [x, y, w, h] in the 4096 packaging atlas\n')
        f.write('// (public/assets/textures/packaging/pack_2k.jpg / pack_1k.jpg + pack_n.jpg + pack_orm.jpg), each piece\'s size in millimetres, and the\n')
        f.write('// product dimensions the labels were drawn for (mm). Do not edit by hand.\n')
        f.write(f'export const PACK_SIZE = {S};\n')
        f.write('export const PACK_RECTS: Record<string, [number, number, number, number]> = ' + json.dumps(rects) + ';\n')
        f.write('export const PACK_MM: Record<string, [number, number]> = ' + json.dumps(mm) + ';\n')
        f.write('export const PACK_DIMS: Record<string, Record<string, number | number[]>> = ' + json.dumps(designs.DIMS) + ';\n')
    if args.sheet:
        ci.resize((2048, 2048), Image.LANCZOS).save(args.sheet)
    print('wrote', OUT_TEX, OUT_TS)


if __name__ == '__main__':
    main()
