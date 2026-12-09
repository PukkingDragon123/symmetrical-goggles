"""BUSHED r10-tourist round 2: the museum TV's VHS "sighting footage" (python3 tools/blender/tourist/footage_post.py,
after footage.py). 24 frames of 256 x 192 in a 6 x 4 sheet -> public/assets/models/tourist/footage.jpg.

Background: Poly Haven 'misty_pines' (CC0). The walker: the game's Sasquatch rendered by footage.py. A tree trunk from
Poly Haven 'bark_willow' (CC0). The on-screen display in pixel type (r11-toys: Jersey 10 and Silkscreen, OFL, set by
src/places/tools/print/pixtype.py on their native grids). Everything else is a VHS deck's mistakes.
"""
import os
import random

import numpy as np
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, '_build')
OUT = os.path.join(HERE, '..', '..', '..', 'public', 'assets', 'models', 'tourist', 'footage.jpg')
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'src', 'places', 'tools', 'print'))
import pixtype as PT  # noqa: E402  (r11-toys: pixel type only)
random.seed(87)
rs = np.random.RandomState(87)

W, H, N = 256, 192, 24
bg = Image.open(os.path.join(HERE, '_cache', 'photo', 'misty_pines.jpg')).convert('RGB')
bg = bg.crop((2400, 1150, 6400, 2350)).resize((1600, 480), Image.LANCZOS)  # a strip of treeline at eye level
bark = Image.open(os.path.join(HERE, '_cache', 'bark_willow_diff_1k.jpg')).convert('RGB').resize((120, 900))
figs = [Image.open(os.path.join(B, f'fig_{f:02d}.png')).convert('RGBA') for f in range(8)]
frames = []
for k in range(N):
    t = k / (N - 1)
    # the operator pans after him (he walks right to left), late, with a shaky hand
    pan = int(900 - 520 * t + rs.normal(0, 7))
    tilt = int(150 + rs.normal(0, 4))
    zoom = 1.0 + 0.08 * np.sin(t * 3.0)
    cw, ch = int(W * 2.1 / zoom), int(H * 2.1 / zoom)
    fr = bg.crop((pan, tilt, pan + cw, tilt + ch)).resize((W * 2, H * 2), Image.BILINEAR)
    # the walker: smaller than you would like, darker than the trees
    fx = int(W * 2 * (0.72 - 0.5 * t)) + int(rs.normal(0, 3))
    f = figs[k % 8]
    sc = 0.5
    fi = f.resize((int(f.width * sc), int(f.height * sc)), Image.LANCZOS)
    fi = Image.fromarray((np.asarray(fi).astype(np.float32) * np.array([0.55, 0.5, 0.48, 1.0])).astype(np.uint8), 'RGBA')
    feet = fi.getbbox()[3]  # his soles on the forest floor
    fr.paste(fi, (fx - fi.width // 2, int(H * 2 * 0.8) - feet + int(rs.normal(0, 2))), fi)
    # a birch in the foreground that he passes behind
    tx = int(W * 2 * 0.36) + (pan - 900) // 3
    trunk = Image.new('L', (120, 900), 0)
    ImageDraw.Draw(trunk).rectangle((18, 0, 102, 900), fill=255)
    trunk = trunk.filter(ImageFilter.GaussianBlur(4))
    tb = Image.fromarray((np.asarray(bark).astype(np.float32) * 0.45).astype(np.uint8))
    fr.paste(tb, (tx, -200), trunk)
    # haze: the morning fog sits between him and the lens
    fr = Image.blend(fr, Image.new('RGB', fr.size, (175, 180, 178)), 0.18)
    # the deck: low luma bandwidth, chroma that smears right, noise, a tracking band, dropouts
    lo = fr.resize((W // 2 + 40, H // 2 + 20), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    a = np.asarray(lo).astype(np.float32)
    g = a.mean(2, keepdims=True)
    a = g + (a - g) * 0.7
    a[:, :, 0] = np.roll(a[:, :, 0], 2, 1)
    a[:, :, 2] = np.roll(a[:, :, 2], -1, 1)
    a = a * 0.92 + 18 + rs.normal(0, 7, a.shape[:2])[:, :, None]
    a[::2] *= 0.9
    if k % 7 in (3, 4):
        y0 = rs.randint(H - 50, H - 14)
        for y in range(y0, min(H, y0 + 12)):
            a[y] = np.roll(a[y], rs.randint(-12, 12), 0) * 1.12 + 25
    for _ in range(3):
        y, x = rs.randint(0, H), rs.randint(0, W - 30)
        a[y, x:x + rs.randint(6, 30)] = 235
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    for (x, y, s, anc) in ((12, 12, 'PLAY >', 'lt'), (12, H - 14, 'OCT.14 1987', 'ls'), (W - 12, H - 14, 'PM 6:%02d' % (42 + k // 12), 'rs')):
        PT.put(im, s, x, y, 'body', 1, (236, 236, 228), anchor=anc, shadow=(1, 1, (20, 20, 20)))
    if k < 6:
        PT.put(im, 'SP', W - 60, 12, 'label', 1, (236, 236, 228), anchor='lt', shadow=(1, 1, (20, 20, 20)))
    frames.append(im)
sheet = Image.new('RGB', (W * 6, H * 4))
for k, im in enumerate(frames):
    sheet.paste(im, ((k % 6) * W, (k // 6) * H))
sheet.save(OUT, quality=86)
sheet.save(os.path.join(B, 'footage_sheet.jpg'), quality=86)
print('wrote', OUT, os.path.getsize(OUT) // 1024, 'KB')
