#!/usr/bin/env python3
# r8-humans: beard / moustache strand cards (public/assets/humans/beardstrands.png, procedural, CC0).
# Four card variants side by side (128 x 256 each), the root at the top. Each card is a tuft of ~80-100 thin
# anti-aliased strands (1.6 px at the root, tapering to a hair at the tip) with gaps between them, so a card reads as
# hair and not as a sheet; strands of uneven length draw a little together toward the tip. Colour is a light grey
# per strand (the vertex colours carry the person's beard colour, roots and salt-and-pepper).
# python3 tools/blender/heads/make_beard_strands.py
import os, math
import numpy as np
from PIL import Image

rng = np.random.default_rng(8)
CW, CH, NV = 128, 256, 4
img = np.zeros((CH, CW * NV, 4), np.float32)
xs = np.arange(CW, dtype=np.float32) + 0.5
for v in range(NV):
    A = np.zeros((CH, CW), np.float32); C = np.zeros((CH, CW), np.float32)
    n = 80 + v * 8
    cx = CW * (0.5 + (rng.random() - 0.5) * 0.1)
    for i in range(n):
        x0 = CW * (0.1 + 0.8 * rng.random()); y0 = rng.random() * 6
        L = CH * (0.35 + 0.65 * rng.random() ** 0.8)
        tipx = x0 + (cx - x0) * (0.25 + 0.2 * rng.random()) + (rng.random() - 0.5) * 8
        ph, amp = rng.random() * 6.28, 0.6 + rng.random() * 2.2
        g = 0.72 + rng.random() * 0.28
        w0 = 0.7 + rng.random() * 0.25            # half width at the root, px
        for yi in range(int(y0), min(CH, int(y0 + L))):
            t = max(0.0, (yi - y0) / L)
            x = x0 + (tipx - x0) * t ** 1.4 + amp * math.sin(ph + t * 4.5) * t
            hw = w0 * (1 - 0.75 * t) + 0.12
            a = np.clip(hw + 0.5 - np.abs(xs - x), 0, 1) * (1 - 0.95 * t ** 1.6)
            m = a > A[yi]
            A[yi] = np.where(m, a, A[yi]); C[yi] = np.where(m, g * (0.85 + 0.2 * t), C[yi])
    # the root edge fades in (a card's top edge would otherwise read as a line across the beard: scales)
    R = 30
    A[:R] *= (np.linspace(0, 1, R) ** 0.8)[:, None]
    # bleed the strand colour into the gaps (no dark halo when the mips mix in transparent texels)
    k = np.ones(9, np.float32) / 9
    cs = C * (A > 0); ws = (A > 0).astype(np.float32)
    for _ in range(2):
        cs = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, cs); ws = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, ws)
    fill = np.where(ws > 1e-3, cs / np.maximum(ws, 1e-3), 0.85)
    col = np.where(A > 0, C, fill)
    for ch in range(3): img[:, v * CW:(v + 1) * CW, ch] = col
    img[:, v * CW:(v + 1) * CW, 3] = A
out = os.path.join(os.path.dirname(__file__), '../../../public/assets/humans/beardstrands.png')
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), 'RGBA').save(os.path.normpath(out), optimize=True)
print('wrote', os.path.normpath(out))
