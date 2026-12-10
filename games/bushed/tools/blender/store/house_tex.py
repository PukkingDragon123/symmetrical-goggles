#!/usr/bin/env python3
"""r12-shop: the house's surfaces, prepared once (system python: PIL + numpy) for tools/blender/store/house.py.
Every material is a real CC0 Poly Haven scan (or a real CC0 Cooper Hewitt wallpaper, wallpaper.py) recoloured here,
not in a shader graph, so the GLB carries exactly what Blender shows: albedo (saturation / value / tint), the OpenGL
normal map, and the AO-roughness-metal map (roughness scaled where a surface is glossier or duller than the scan).
Writes <repo>/out/bushed/house_build/tex/<mat>_{diff,nor,arm}.jpg at 1024 px (ARM 512).
  python3 -I tools/blender/store/house_tex.py"""
import glob, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ROOT = os.path.abspath(os.path.join(GAME, '..', '..'))
SRC = os.path.join(ROOT, 'out', 'bushed', 'store_dl', 'tex')
HD = os.path.join(GAME, 'public', 'assets', 'textures', 'store_hd')
OUT = os.path.join(ROOT, 'out', 'bushed', 'house_build', 'tex')
os.makedirs(OUT, exist_ok=True)

# name: (scan id | store_hd:<name> | wallpaper:<name>, saturation, target mean luminance (None: keep), tint rgb,
#        roughness scale, metal override or None, (diff, nor, arm) px)
BIG, MID, SMALL = (1024, 512, 256), (512, 256, 256), (256, 128, 128)
MATS = {
    'siding': ('blue_painted_planks', 0.22, 0.66, (1.0, 0.96, 0.86), 1.0, None, BIG),             # weathered white clapboard
    'trim': ('fine_grained_wood', 0.12, 0.8, (1.0, 0.99, 0.95), 0.9, None, MID),                 # white-painted trim boards
    'paint_green': ('distressed_painted_planks', 0.3, 0.17, (0.55, 0.75, 0.5), 1.0, None, MID),  # dark green paint (sign, door frame)
    'door_red': ('distressed_painted_planks', 0.35, 0.2, (1.0, 0.42, 0.34), 1.0, None, MID),     # oxblood paint
    'roof': ('green_metal_rust', 1.0, None, (1.0, 1.0, 1.0), 1.0, None, BIG),                     # painted standing-seam tin
    'stone': ('stacked_stone_wall', 0.55, None, (1.0, 1.0, 1.0), 1.0, None, BIG),                 # fieldstone foundation
    'deck': ('wood_planks_grey', 0.7, 0.36, (1.0, 0.98, 0.95), 1.0, None, BIG),                  # grey porch boards
    'brick': ('large_red_bricks', 0.85, 0.36, (1.0, 0.95, 0.92), 1.0, None, (512, 512, 256)),     # chimneys
    'concrete': ('chipped_concrete', 0.3, 0.5, (1.0, 1.0, 0.98), 1.0, None, MID),                # splash blocks, stoop
    'galv': ('store_hd:alu_trim', 0.1, 0.55, (1.0, 1.0, 1.0), 0.9, 1.0, MID),                     # gutters, flashing, mast
    'alu': ('store_hd:enamel_white', 0.1, 0.8, (1.0, 1.0, 0.99), 0.9, 0.0, SMALL),                 # white aluminium (storm door)
    'iron': ('store_hd:cast_iron', 0.6, None, (1.0, 1.0, 1.0), 1.0, None, SMALL),                 # hinges, hooks, hardware
    'brass': ('store_hd:alu_trim', 0.0, 0.5, (1.0, 0.78, 0.45), 0.6, 1.0, SMALL),
    'chrome': ('store_hd:alu_trim', 0.0, 0.72, (1.0, 1.0, 1.0), 0.4, 1.0, SMALL),
    'enamel': ('store_hd:enamel_white', 0.05, 0.86, (1.0, 1.0, 1.0), 0.45, 0.0, SMALL),          # the sink
    'floor': ('wood_floor_worn', 0.8, None, (1.0, 1.0, 1.0), 1.0, None, (1024, 1024, 512)),
    'wallpaper': ('wallpaper:shop', 1.0, None, (1.0, 1.0, 1.0), 0.9, None, BIG),
    'wallpaper_k': ('wallpaper:kitchen', 1.0, None, (1.0, 1.0, 1.0), 0.9, None, BIG),
    'room': ('wallpaper:kitchen', 0.8, 0.42, (1.0, 0.95, 0.88), 0.9, None, SMALL),                # upstairs rooms seen through glass
    'wainscot': ('white_planks_clean', 0.4, 0.42, (0.8, 0.92, 0.74), 1.0, None, MID),             # sage-green beadboard (the shop)
    'wainscot_k': ('white_planks_clean', 0.4, 0.72, (1.0, 0.96, 0.84), 1.0, None, MID),           # cream beadboard (the kitchen)
    'ceiling': ('white_planks_clean', 0.35, 0.74, (1.0, 0.97, 0.88), 1.0, None, MID),             # painted beadboard ceiling
    'plaster': ('painted_plaster_wall', 0.5, 0.76, (1.0, 0.97, 0.9), 1.0, None, MID),
    'lino': ('old_linoleum_flooring_01', 0.85, None, (1.0, 1.0, 1.0), 0.8, None, BIG),
    'cabinet': ('white_planks_clean', 0.35, 0.74, (1.0, 0.98, 0.86), 0.9, None, MID),             # painted kitchen cabinets
    'counter': ('painted_plaster_wall', 0.2, 0.3, (0.86, 0.3, 0.26), 0.45, None, SMALL),           # red arborite counter top
    'curtain': ('rough_linen', 0.2, 0.84, (1.0, 0.99, 0.96), 1.0, None, MID),                    # sheer white curtains
    'gingham': ('gingham_check', 1.0, None, (1.0, 1.0, 1.0), 1.0, None, MID),                     # kitchen cafe curtains
    'blind': ('painted_plaster_wall', 0.3, 0.7, (1.0, 0.94, 0.78), 1.0, None, SMALL),              # roller blinds
    'butcher': ('kitchen_wood', 1.0, None, (1.0, 1.0, 1.0), 1.0, None, MID),
    'plaid': ('store_hd:blanket_plaid', 1.0, None, (1.0, 1.0, 1.0), 1.0, None, MID),             # the mackinaw
    'parka': ('store_hd:poly_wool_herringbone', 0.5, 0.2, (0.55, 0.62, 0.5), 1.0, None, MID),     # an olive work coat
    'rubber': ('store_hd:cast_iron', 0.0, 0.08, (1.0, 1.0, 1.0), 0.9, 0.0, SMALL),                # boot tray, weatherstrip
}


def load(path, mode='RGB'):
    return Image.open(path).convert(mode)


def files(tid):
    if tid.startswith('wallpaper:'):
        n = tid.split(':')[1]
        return os.path.join(HD, f'wallpaper_{n}_diff.jpg'), os.path.join(HD, f'wallpaper_{n}_nor.jpg'), None
    if tid.startswith('store_hd:'):
        n = tid.split(':')[1]
        return os.path.join(HD, f'{n}_diff.jpg'), os.path.join(HD, f'{n}_nor.jpg'), os.path.join(HD, f'{n}_arm.jpg')
    d = sorted(glob.glob(os.path.join(SRC, tid, f'{tid}_diff_*')))
    n = sorted(glob.glob(os.path.join(SRC, tid, f'{tid}_nor_*')))
    a = sorted(glob.glob(os.path.join(SRC, tid, f'{tid}_arm_*')))
    return d[0], n[0] if n else None, a[0] if a else None


info = {}
only = set(sys.argv[1:])
for name, (tid, sat, lum, tint, rk, metal, (sd, sn, sa)) in MATS.items():
    if only and name not in only:
        continue
    d, n, a = files(tid)
    im = load(d).resize((sd, sd), Image.LANCZOS)
    c = np.asarray(im, np.float32) / 255
    W3 = np.array([0.3, 0.59, 0.11])
    l0 = (c * W3).sum(axis=2, keepdims=True)
    c = l0 + (c - l0) * sat
    if lum is not None:
        c = c * (lum / max(1e-3, float((c * W3).sum(axis=2).mean())))
    t = np.array(tint, np.float32)
    c = c * (t / float((t * W3).sum()))
    Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, f'{name}_diff.jpg'), quality=84)
    if n:
        load(n).resize((sn, sn), Image.LANCZOS).save(os.path.join(OUT, f'{name}_nor.jpg'), quality=88)
    if a:
        arm = np.asarray(load(a).resize((sa, sa), Image.LANCZOS), np.float32) / 255
    else:
        arm = np.dstack([np.ones((sa, sa)), np.full((sa, sa), 0.8), np.zeros((sa, sa))]).astype(np.float32)
    arm[..., 1] = np.clip(arm[..., 1] * rk, 0.04, 1)
    if metal is not None:
        arm[..., 2] = metal
    Image.fromarray((arm * 255).astype(np.uint8)).save(os.path.join(OUT, f'{name}_arm.jpg'), quality=88)
    info[name] = {'src': tid, 'nor': bool(n)}
    print(name, tid)
json.dump(info, open(os.path.join(OUT, 'mats.json'), 'w'), indent=1)
