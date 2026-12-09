"""r11-toys: the BUSHED BOBBLERS title as chunky 3D pixel-block letters, the way Gacha Garage makes its gacha card titles
(gg-latest/tools/logo3d.py, adapted): every letter is a glyph of the hand-pixelled GG Display face (tools/fonts/
gg_display.py) extruded into a chamfered block, painted like the toy line (BUSHED in red-and-black buffalo check,
BOBBLERS in mustard paint with a grain), tilted and bounced, the top line stacked on the bottom line, two of the
series' own bobbleheads sitting on / pushing the letters, rendered in one Cycles scene (scene.py, copied from GG),
then pixel-snapped: hard alpha, a 64-colour palette, a 1-grid-pixel ink keyline, the real cast shadow as a hard ink
shadow.
    python3 tools/blender/toys/logo3d/title.py [--samples 40]   -> tools/blender/toys/_build/logo3d/bobblers_title.png
"""
import json
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TOYS = os.path.abspath(os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(TOYS, '..', '..', 'fonts'))
sys.path.insert(0, os.path.join(TOYS, 'lib'))
import gg_display as gd  # noqa: E402

OUT = os.path.join(TOYS, '_build', 'logo3d')
BUILD = os.path.join(TOYS, '_build', 'bobblers')
BLENDER = '/usr/local/bin/blender'
INK = 0x1a1412


def _rgb(c):
    return ((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255


def mixc(a, b, t):
    A, B = _rgb(a), _rgb(b)
    return sum(int(round((A[i] * (1 - t) + B[i] * t) * 255)) << (16 - 8 * i) for i in range(3))


def deep(c, k):
    r, g, b = _rgb(c)
    return (int(r * 255 * k) << 16) | (int(g * 255 * k) << 8) | int(b * 255 * k)


def tones(c, ix=(2, 3, 5)):
    import colorsys
    r, g, b = _rgb(c)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i in ix:  # a hue-shifted ramp: darker toward red-purple, lighter toward yellow (the toy line's paint)
        t = (i - 3) / 3.0
        hh = (h + (-0.03 if t < 0 else 0.02) * abs(t)) % 1.0
        vv = min(1.0, v * (1 + 0.45 * t)) if t > 0 else v * (1 + 0.45 * t)
        ss = min(1.0, s * (1 - 0.25 * t))
        out.append(colorsys.hsv_to_rgb(hh, ss, max(0.0, vv)))
    return [tuple(float(x) for x in o) for o in out]


def paint(base, layers, stroke, off, chip, rough=0.6):
    L = []
    for l in layers:
        d = dict(l, c=_rgb(l['c']))
        if l.get('c2'):
            d['c2'] = _rgb(l['c2'])
        L.append(d)
    return dict(t=tones(base), L=L, stroke=stroke, off=off, chip=chip, rough=rough)


def letter_paint(v, rn):
    f = v['f']
    s = v.get('s', deep(f, 0.5))
    L = v['L']
    sL = [dict(l, c=mixc(deep(l['c'], 0.42), s, 0.3)) for l in L]
    rL = [dict(l, c=mixc(l['c'], 0xfff8e8, 0.3)) for l in L]
    st = (rn.uniform(-1.4, 1.4), rn.uniform(2.6, 4.0), rn.uniform(0.7, 1.0))
    off = (rn.uniform(-6, 6), rn.uniform(-6, 6), rn.uniform(-6, 6))
    ch = v.get('chip', mixc(f, 0xf4ecdc, 0.55))
    return dict(front=paint(f, L, st, off, (_rgb(ch), 0.76)),
                rim=dict(paint(mixc(f, 0xfff8e8, 0.4), rL, st, off, (_rgb(deep(s, 0.5)), 0.62)), t=tones(mixc(f, 0xfff8e8, 0.4), (3, 5, 6))),
                side=dict(paint(s, sL, (st[0] + 1.2, st[1], st[2]), off, (_rgb(mixc(s, ch, 0.45)), 0.7)), t=tones(s, (1, 3, 4))))


# the two lines' finishes: a buffalo-check mackinaw for BUSHED, mustard sign paint with a wood grain for BOBBLERS
CHECK = dict(f=0xd23c2a, s=0x5a1410, L=[dict(k='checker', sc=1.5, asp=1.0, c=0x5a160e, w=0.0, a=0.8)], chip=0xf0dcc0)  # (big, dark-red checks: the letters must still read)
MUST = dict(f=0xf0b030, s=0x8a4a14, L=[dict(k='stripes', sc=11.0, thr=0.18, c=0xc88a1c, ax=(0.15, 0, 1), w=0.35, a=1.0)], chip=0xfff0c8)


def glyph(ch):
    rows, adv, _ = gd.glyph(ch)
    return [''.join('1' if c == '#' else '0' for c in r) for r in rows]


def spec(lines, toys, box, name, samples=40, seed=7):
    rn = random.Random(seed)
    cap = gd.CAP
    p = 1.0 / cap
    rows = []
    for j, txt in enumerate(lines):
        row = []
        for ch in txt:
            if ch == ' ':
                row.append(None)
                continue
            r = glyph(ch)
            row.append(dict(ch=ch, rows=r, b=cap, p=p, w=len(r[0]) * p, punct=not ch.isalnum()))
        rows.append(row)

    def width(row, s):
        return sum((g['w'] * s * g['k'] + 0.06 * s) if g else 0.58 * s for g in row)
    for j, row in enumerate(rows):
        big = rn.randrange(1, max(2, len(row)))
        for i, g in enumerate(row):
            if g:
                g['k'] = 1.24 if i == 0 and j == len(rows) - 1 else 1.1 if i == big else 1.0
    n = len(rows)
    sl = [1.0] * n
    wb = width(rows[-1], 1)
    for j in range(n - 1):
        sl[j] = min(1.0, 1.0 * wb / width(rows[j], 1))
    W2 = width(rows[-1], sl[-1])
    L = []
    sgn = 1
    for j, row in enumerate(rows):
        s = sl[j]
        Wj = width(row, s)
        top = j < n - 1
        x = (-Wj / 2 + rn.uniform(-0.1, 0.1)) if top else -W2 / 2
        for i, g in enumerate(row):
            if not g:
                x += 0.58 * s
                continue
            sk = s * g['k']
            w = g['w'] * sk
            sgn = -sgn
            tilt = sgn * rn.choice([2, 3, 5, 6])
            v = CHECK if j == 0 else MUST
            g.update(s=sk, x=x + w / 2, y=(0.05 + rn.uniform(-0.02, 0.04)) if top else (0.08 if i % 2 else 0.0), line=j, depth=0.42, cham=0.03,
                     tilt=tilt, yaw=rn.uniform(-8, 8), pitch=rn.uniform(-4, 5), idx=i, **letter_paint(v, rn))
            L.append(g)
            x += w + 0.06 * s
    T = []
    for t in toys:
        at = [k for k, g in enumerate(L) if g['line'] == t['line']][t['letter']]
        T.append(dict(glb=t['glb'], role=t['role'], at=at, h=t['h'], side=t.get('side', 'r'), yaw=t.get('yaw', 0.0), dx=t.get('dx', 0.0),
                      id=os.path.basename(t['glb'])))
    return dict(letters=L, toys=T, box=list(box), skewers=[], shelf={str(j): 0.98 * sum(sl[j + 1:]) for j in range(n)},
                cam=dict(elev=15.0, azim=-22.0, dist=2.3), out=os.path.join(OUT, name + '_raw.png'), samples=samples)


def _dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r:
                out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def finish(name, ink=INK, grid=2):
    """Pixel-snap a render (GG logo3d.finish): hard alpha, a 64-colour palette, a 1-grid-pixel ink keyline, the cast
    shadows as hard half-ink. The render is made at 1 grid px = `grid` output px, sampled down then up (nearest)."""
    im = Image.open(os.path.join(OUT, name + '_raw.png')).convert('RGBA')
    W, H = im.size
    sm = im.resize((W // grid, H // grid), Image.BOX)
    a = np.asarray(sm).astype(np.int32)
    A = a[..., 3]
    obj = (A > 140) & (a[..., :3].max(-1) > 8)
    shd = ~obj & (A > 95)
    q = np.asarray(Image.fromarray(a[..., :3].astype(np.uint8)).quantize(64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB'))
    pad = 4
    h, w = obj.shape
    out = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    O = np.zeros(out.shape[:2], bool)
    O[pad:pad + h, pad:pad + w] = obj
    S = np.zeros_like(O)
    S[pad:pad + h, pad:pad + w] = shd
    ir = ((ink >> 16) & 255, (ink >> 8) & 255, ink & 255)
    out[S] = ir + (128,)
    out[_dilate(O, 1) & ~O] = ir + (255,)
    sub = out[pad:pad + h, pad:pad + w]
    sub[obj, :3] = q[obj]
    sub[obj, 3] = 255
    res = Image.fromarray(out, 'RGBA')
    res = res.resize((res.width * grid, res.height * grid), Image.NEAREST)
    res.save(os.path.join(OUT, name + '.png'))
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    samples = int(sys.argv[sys.argv.index('--samples') + 1]) if '--samples' in sys.argv else 40
    toys = []
    for fid, role, line, letter, h, extra in (('doug', 'sit', 0, 2, 1.35, {'yaw': 18}), ('jojo', 'push', 1, -1, 1.3, {'side': 'r'}),
                                              ('megan', 'sit', 0, 5, 1.3, {'yaw': -20})):
        g = os.path.join(BUILD, fid + '_game.glb')
        if os.path.exists(g):
            toys.append(dict(glb=g, role=role, line=line, letter=letter, h=h, **extra))
    S = spec(['BUSHED', 'BOBBLERS'], toys, (720, 460), 'bobblers_title', samples)
    p = os.path.join(OUT, 'bobblers_title.json')
    json.dump(S, open(p, 'w'))
    subprocess.run([BLENDER, '-b', '-P', os.path.join(HERE, 'scene.py'), '--', p], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finish('bobblers_title')
    print('wrote', os.path.join(OUT, 'bobblers_title.png'))


if __name__ == '__main__':
    main()
