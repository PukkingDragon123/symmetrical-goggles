#!/usr/bin/env python3
"""r10-shop (round 2): derive the store's extra full-resolution sets from CC0 Poly Haven scans (fetch.py downloads them
to out/bushed/store_dl/tex/). Each set is <name>_diff / _nor / _arm .jpg (1024 px, AO / roughness / metal like Poly
Haven's arm) in public/assets/textures/store_hd/. The albedo is the scan's own (remapped: repainted, recoloured), the
normal and arm maps are the scan's. Run: python3 -I derive_tex.py"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..'))
SRC = os.path.join(ROOT, 'out', 'bushed', 'store_dl', 'tex')
OUT = os.path.join(ROOT, 'games', 'bushed', 'public', 'assets', 'textures', 'store_hd')
N = 1024


def load(tid, m):
    for f in os.listdir(os.path.join(SRC, tid)):
        if f.startswith(f'{tid}_{m}_'):
            return np.asarray(Image.open(os.path.join(SRC, tid, f)).convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32) / 255
    raise FileNotFoundError(tid + m)


def save(name, diff, nor, arm, size=N):
    os.makedirs(OUT, exist_ok=True)
    for suf, a in (('diff', diff), ('nor', nor), ('arm', arm)):
        im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
        if im.size[0] != size:
            im = im.resize((size, im.size[1] * size // im.size[0]), Image.LANCZOS)
        im.save(os.path.join(OUT, f'{name}_{suf}.jpg'), quality=88, optimize=True)
    print('wrote', name)


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def sat(a):
    mx, mn = a.max(-1), a.min(-1)
    return (mx - mn) / np.maximum(mx, 1e-4)


def srgb(hexv):
    return np.array([(hexv >> 16) & 255, (hexv >> 8) & 255, hexv & 255], np.float32) / 255


def set_arm(arm, ao=None, rough=None, metal=None):
    a = arm.copy()
    if ao is not None: a[..., 0] = ao
    if rough is not None: a[..., 1] = rough
    if metal is not None: a[..., 2] = metal
    return a


# ---- the barrel stove's drum: stove-black paint (the scan's grey paint) burned through to rust (the scan's rust)
d, n, a = load('rusty_metal_04', 'diff'), load('rusty_metal_04', 'nor'), load('rusty_metal_04', 'arm')
s = sat(d)
rust = np.clip((s - 0.34) / 0.3, 0, 1)[..., None] ** 1.5               # 0 = paint, 1 = rust (burned through in patches)
paint = (0.055 + 0.07 * lum(d)[..., None]) * srgb(0xb8b4b0)            # black stove paint keeps the scan's mottling
burnt = d * 0.62
save('stove_black', paint * (1 - rust) + burnt * rust, n,
     set_arm(a, rough=np.clip(0.62 + 0.3 * rust[..., 0], 0, 1), metal=0.35 * (1 - rust[..., 0])))

# ---- cast iron (legs, door, faceplate, collar): coarse rust darkened to a sooty iron, rust in the hollows
d, n, a = load('rust_coarse_01', 'diff'), load('rust_coarse_01', 'nor'), load('rust_coarse_01', 'arm')
L = lum(d)[..., None]
iron = 0.05 + 0.1 * L
save('cast_iron', iron * srgb(0xc8c0b8) * (1 - 0.35 * sat(d)[..., None]) + d * 0.18 * sat(d)[..., None], n,
     set_arm(a, rough=np.clip(0.7 + 0.25 * a[..., 1], 0, 1), metal=0.45))

# ---- stovepipe: blued black sheet steel (rusty_metal_05: rust streaks at the seams)
d, n, a = load('rusty_metal_05', 'diff'), load('rusty_metal_05', 'nor'), load('rusty_metal_05', 'arm')
s = sat(d)
rust = np.clip((s - 0.35) / 0.35, 0, 1)[..., None] * 0.6
paint = (0.06 + 0.08 * lum(d)[..., None]) * srgb(0xb0b4bc)
save('stovepipe', paint * (1 - rust) + d * 0.55 * rust, n, set_arm(a, rough=0.55 + 0.3 * rust[..., 0], metal=0.6 * (1 - rust[..., 0])))

# ---- white enamel sheet steel (the cooler cabinet, enamelware): a worn white over the painted plate's dents and grime
d, n, a = load('blue_metal_plate', 'diff'), load('blue_metal_plate', 'nor'), load('blue_metal_plate', 'arm')
L = lum(d)
rel = (L - L.mean()) / (L.std() + 1e-4)
white = np.clip(0.87 + 0.03 * rel, 0.6, 0.95)[..., None] * srgb(0xf4f1ea)
save('enamel_white', white, n * 0.5 + np.array([0.25, 0.25, 0.5], np.float32), set_arm(a, ao=np.clip(0.85 + 0.15 * a[..., 0], 0, 1), rough=np.clip(0.32 + 0.25 * a[..., 1], 0, 1), metal=0.0))

# ---- brushed aluminium trim (the cooler's door frames and kick plate): the plate desaturated and lifted
alum = np.clip(0.55 + 0.25 * (rel[..., None] * 0.35), 0.3, 0.85) * srgb(0xe6e8ea)
save('alu_trim', alum, n * 0.4 + np.array([0.3, 0.3, 0.6], np.float32), set_arm(a, ao=1.0, rough=np.clip(0.3 + 0.2 * a[..., 1], 0, 1), metal=1.0))

# ---- moulded orange plastic (the chainsaw's housing) and black rubber (handles, trigger) from rubberized_track
d, n, a = load('rubberized_track', 'diff'), load('rubberized_track', 'nor'), load('rubberized_track', 'arm')
L = lum(d)
rel = ((L - L.mean()) / (L.std() + 1e-4))[..., None]
save('saw_orange', np.clip(srgb(0xd8621c) * (1 + 0.06 * rel), 0, 1), n * 0.6 + np.array([0.2, 0.2, 0.4], np.float32),
     set_arm(a, ao=1.0, rough=np.clip(0.45 + 0.2 * a[..., 1], 0, 1), metal=0.0))
save('saw_black', np.clip(srgb(0x1c1c1e) * (1 + 0.12 * rel), 0, 1), n, set_arm(a, ao=1.0, rough=np.clip(0.75 + 0.2 * a[..., 1], 0, 1), metal=0.0))

# ---- hemp rope: the linen's fibres in a hemp tan, with the lay (three strands twisted, diagonal) shaded in
d, n, a = load('rough_linen', 'diff'), load('rough_linen', 'nor'), load('rough_linen', 'arm')
L = lum(d)
rel = ((L - L.mean()) / (L.std() + 1e-4))
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N
lay = 0.5 + 0.5 * np.cos((xx * 3 + yy * 6) * 2 * np.pi * 4)           # 4 strand repeats diagonally across the image
shade = (0.62 + 0.38 * np.sqrt(lay))[..., None]
fib = 1 + 0.18 * rel[..., None]
rope = srgb(0xb59a6c) * shade * fib
gx, gy = np.gradient(lay)
rn = np.stack([0.5 - gx * 40, 0.5 - gy * 40, np.ones_like(lay)], -1)
rn = rn / np.linalg.norm(rn - np.array([0.5, 0.5, 0]), axis=-1, keepdims=True) * 0.5 + 0
rn = np.clip(np.stack([0.5 - gx * 18, 0.5 - gy * 18, np.full_like(lay, 0.95)], -1), 0, 1)
save('rope_hemp', np.clip(rope, 0, 1), np.clip(rn * 0.7 + n * 0.3, 0, 1), set_arm(a, ao=0.6 + 0.4 * lay, rough=0.95, metal=0.0))

# ---- chinking: lime mortar between the logs / boards (clay plaster lightened to an old lime white)
d, n, a = load('clay_plaster', 'diff'), load('clay_plaster', 'nor'), load('clay_plaster', 'arm')
L = lum(d)
rel = ((L - L.mean()) / (L.std() + 1e-4))[..., None]
save('chink_lime', np.clip(srgb(0xcfc4ae) * (1 + 0.1 * rel), 0, 1), n, set_arm(a, rough=0.95, metal=0.0))

# ---- the blankets: the scan's wool plaid as it is
d, n, a = load('wool_boucle', 'diff'), load('wool_boucle', 'nor'), load('wool_boucle', 'arm')
save('blanket_plaid', d, n, set_arm(a, rough=0.97, metal=0.0))

# ---- pelt fur, 1024 x 512: beaver on the left half, red fox on the right (v along the pelt: the white tail tip at
# the bottom, the orange body, the darker head and nose at the top); curly_teddy's pile for the hair's light and shade
t = np.asarray(Image.open(os.path.join(SRC, 'curly_teddy_natural', [f for f in os.listdir(os.path.join(SRC, 'curly_teddy_natural')) if '_diff_' in f][0])).convert('RGB').resize((512, 512), Image.LANCZOS)).astype(np.float32) / 255
tn = np.asarray(Image.open(os.path.join(SRC, 'curly_teddy_natural', [f for f in os.listdir(os.path.join(SRC, 'curly_teddy_natural')) if '_nor_' in f][0])).convert('RGB').resize((512, 512), Image.LANCZOS)).astype(np.float32) / 255
TL = lum(t)
pile = (TL / TL.mean())[..., None]
pile = 1 + (pile - 1) * 2.2                                            # the pale fleece's shading, stronger for fur
v = 1 - np.mgrid[0:512, 0:512][0].astype(np.float32) / 511             # image row 0 = v 1 (the nose end)
stops = [(0.0, 0xefe8dc), (0.08, 0xefe8dc), (0.12, 0x3a2a20), (0.2, 0xb8642a), (0.75, 0xc8763a), (0.9, 0x9a5426), (0.97, 0x2a1c14), (1.0, 0x2a1c14)]
fox = np.zeros((512, 512, 3), np.float32)
for (v0, c0), (v1, c1) in zip(stops, stops[1:]):
    m = (v >= v0) & (v <= v1)
    k = ((v - v0) / max(v1 - v0, 1e-4))[..., None]
    fox[m] = (srgb(c0) * (1 - k) + srgb(c1) * k)[m]
beaver = srgb(0x5a3a22) * (1 + 0.08 * np.sin(np.mgrid[0:512, 0:512][1] / 512 * 6.28)[..., None])
fur = np.concatenate([np.clip(beaver * pile, 0, 1), np.clip(fox * pile, 0, 1)], 1)
nor = np.concatenate([tn, tn], 1)
arm = np.ones((512, 1024, 3), np.float32); arm[..., 0] = np.clip(np.concatenate([TL, TL], 1) / TL.max() * 1.2, 0, 1); arm[..., 1] = 1.0; arm[..., 2] = 0
save('pelt_fur', fur, nor, arm)
