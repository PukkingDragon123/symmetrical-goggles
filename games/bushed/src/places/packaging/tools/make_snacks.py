#!/usr/bin/env python3
# r12-snacks: builds the snack atlas (tools/snacks.py: five snacks of Kettle Lake and their store displays) the way
# make_packaging.py builds the main one, but on its own sheet so the snack aisle never shares texels (or a rebuild)
# with the rest of the store's labels.
#
#   python3 src/places/packaging/tools/make_snacks.py                      (from games/bushed)
#   python3 src/places/packaging/tools/make_snacks.py --only gum_bag --sheet /tmp/x.png   (preview pieces at atlas density)
#
# Outputs public/assets/textures/packaging/{snack_2k.jpg, snack_1k.jpg, snack_n.jpg, snack_orm.jpg} and
# src/places/packaging/snack_atlas.ts. Every font and picture is listed in sources.json (cached in
# ~/.cache/bushed-packaging).
import os, sys, json, math, argparse, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import snacks  # noqa: E402
from snackkit import SC  # noqa: E402

PAD = 6


def pack(sizes, width):
    """shelf packer: {key: (w, h)} -> {key: (x, y)} or None (as make_packaging.py's)"""
    order = sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0]))
    pos, x, y, row = {}, 0, 0, 0
    for k in order:
        w, h = sizes[k][0] + PAD * 2, sizes[k][1] + PAD * 2
        w, h = w + (w & 1), h + (h & 1)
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

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
OUT_TEX = os.path.join(ROOT, 'public', 'assets', 'textures', 'packaging')
OUT_TS = os.path.join(ROOT, 'src', 'places', 'packaging', 'snack_atlas.ts')
S = 4096


def paint(k, p, dpm):
    c = SC(p['w'], p['h'], dpm * p['k'], p['bg'], p['sub'], seed=sum(map(ord, k)))
    p['fn'](c)
    rgb, r, m, h = c.render()
    # UPDATE 1: an exact 2:1 box for the colour too, so pixel type set on whole texels stays hard (Lanczos rings)
    return (c.col.resize(rgb.size, Image.BOX), r, m, h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--sheet', default='')
    ap.add_argument('--dpm', type=float, default=0)
    ap.add_argument('--maps', action='store_true', help='preview: also the roughness / metal / height channels')
    args = ap.parse_args()
    P = snacks.PIECES
    only = [k for k in args.only.split(',') if k]
    if only:
        dpm = args.dpm or 5.29   # the full atlas's base density, so previews set type on the same texel grid
        ims = []
        for k in only:
            t = time.time()
            rgb, r, m, h = paint(k, P[k], dpm)
            print(k, rgb.size, f'{time.time() - t:.1f}s')
            ims.append(rgb)
            if args.maps:
                ims += [Image.merge('RGB', (r, r, r)), Image.merge('RGB', (m, m, m)), Image.merge('RGB', (h, h, h))]
        W = max(i.width for i in ims)
        H = sum(i.height + 10 for i in ims)
        sheet = Image.new('RGB', (W, H), (40, 40, 40))
        y = 0
        for i in ims:
            sheet.paste(i, (0, y))
            y += i.height + 10
        sheet.save(args.sheet or '/tmp/snack_preview.png')
        if args.sheet:   # and each piece on its own, beside the sheet
            base = os.path.splitext(args.sheet)[0]
            for k, i in zip(only, ims[::4] if args.maps else ims):
                i.save(f'{base}_{k}.png')
        return
    area = sum(p['w'] * p['h'] * p['k'] ** 2 for p in P.values())
    dpm = args.dpm or math.sqrt(0.98 * S * S / area)  # then shrink until the shelf packer fits
    while True:
        sizes = {k: (max(4, int(round(p['w'] * dpm * p['k']))), max(4, int(round(p['h'] * dpm * p['k'])))) for k, p in P.items()}
        pos = pack(sizes, S)
        if pos:
            break
        dpm *= 0.985
    print(f'{len(P)} pieces, {dpm:.3f} px/mm base (4096 master)')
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
        t = time.time()
        rgb, r, m, hh = paint(k, p, dpm)
        rgb = np.asarray(rgb if rgb.size == (w, h) else rgb.resize((w, h), Image.BOX))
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
        print(f'  {k}: {w}x{h} {time.time() - t:.1f}s')
    print(f'painted in {time.time() - t0:.0f}s')
    os.makedirs(OUT_TEX, exist_ok=True)
    ci = Image.fromarray(col)
    ci.resize((S // 2, S // 2), Image.BOX).save(os.path.join(OUT_TEX, 'snack_2k.jpg'), quality=92, subsampling=0, optimize=True)  # whole texels: pixel type stays hard
    ci.resize((S // 4, S // 4), Image.BOX).save(os.path.join(OUT_TEX, 'snack_1k.jpg'), quality=92, subsampling=0, optimize=True)
    Image.fromarray(nrm).resize((S // 4, S // 4), Image.LANCZOS).save(os.path.join(OUT_TEX, 'snack_n.jpg'), quality=92, subsampling=0, optimize=True)
    Image.fromarray(orm).resize((S // 4, S // 4), Image.BOX).save(os.path.join(OUT_TEX, 'snack_orm.jpg'), quality=92, subsampling=0, optimize=True)
    with open(OUT_TS, 'w') as f:
        f.write('// generated by src/places/packaging/tools/make_snacks.py (r12-snacks): pixel rectangles [x, y, w, h] in the 4096 snack atlas\n')
        f.write('// (public/assets/textures/packaging/snack_2k.jpg / snack_1k.jpg + snack_n.jpg + snack_orm.jpg), each piece\'s size in millimetres,\n')
        f.write('// and the product dimensions the labels were drawn for (mm). Do not edit by hand.\n')
        f.write(f'export const SNACK_SIZE = {S};\n')
        f.write('export const SNACK_RECTS: Record<string, [number, number, number, number]> = ' + json.dumps(rects) + ';\n')
        f.write('export const SNACK_MM: Record<string, [number, number]> = ' + json.dumps(mm) + ';\n')
        f.write('export const SNACK_DIMS: Record<string, Record<string, number | number[]>> = ' + json.dumps(snacks.DIMS) + ';\n')
    if args.sheet:
        ci.resize((2048, 2048), Image.LANCZOS).save(args.sheet)
    print('wrote', OUT_TEX, OUT_TS)


if __name__ == '__main__':
    main()
