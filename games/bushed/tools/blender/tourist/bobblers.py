"""BUSHED r10-tourist round 2: the BUSHED BOBBLERS figures, one per cast member, painted from their real looks.

The looks come from src/humans/cast.ts (castLook / castSpec), dumped to cast_looks.json by castdump.ts
(npx rolldown castdump.ts --format esm --platform node -o /tmp/cd.mjs && node /tmp/cd.mjs > cast_looks.json).
Each figure is bright painted vinyl: a big round head on a coiled spring (the head node, origin = the spring's pivot),
a chunky little body, and a black vinyl base with the name stamped across the front in raised gold letters (the
secret Sasquatch stands on a gold base with black letters). Signature pieces per person, from their look:
  Gerard  walrus moustache, receding white hair, reading glasses on a chain, pencil behind the ear, tartan + cardigan
  Odile   a white set perm, reading glasses hanging on a chain on her chest, the plum cardigan
  Doug    cap, stubble, quilted vest over a blue check flannel with rolled sleeves, a hatchet he is still learning
  Jojo    pom-pom toque, twin tails, red buffalo-check flannel
  Lucien  white knit toque, moustache, thermal with rolled sleeves, a cook's apron and a cast-iron pan
  Hollis  long white beard, thin hair, half-moon reading glasses, cardigan, a cane
  Esko    fur trapper hat with ear flaps, brown beard, red buffalo-check mackinaw, a trap on a chain
  Megan   green toque with a gold band, long black hair, closed parka with a fur-ruff hood, a clipboard
Colours are the look's sRGB hex converted to linear (Blender's colour sockets are linear) and pushed a little brighter
and more saturated, as factory vinyl paint is.
"""
import sys as _sys  # r11-toys: retired. The BUSHED BOBBLERS are tools/blender/toys/bobblers (bobble.py, packaging.py,
_sys.exit('bobblers.py is retired (r11): build bobble.glb with tools/blender/toys/bobblers/assemble.py')  # assemble.py)

import colorsys
import json
import math
import os

import numpy as np
from mathutils import Matrix, Vector

import tk
import tkit

_sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts'))
import pxgeo  # noqa: E402  (r11-toys)

HERE = os.path.dirname(os.path.abspath(__file__))
LOOKS = json.load(open(os.path.join(HERE, 'cast_looks.json')))
BASE_H = 0.022


def lin(c):
    return tuple((v / 255) ** 2.2 for v in c)


def hx(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def vinyl(c, sat=1.22, val=1.08):
    """a look colour (sRGB 0..255 or '#hex') as factory vinyl paint, linear"""
    if isinstance(c, str):
        c = hx(c)
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    r, g, b = colorsys.hsv_to_rgb(h, min(1, s * sat), min(1, v * val))
    return lin((r * 255, g * 255, b * 255))


def build(MB, finish, region, plaid, P, SMP):
    out = []
    base_black = P('bb_base', (0.012, 0.011, 0.010), 0.28, ao=0.5, var=0.02)
    gold = tkit.photo_mat('bb_gold', 'metal_plate', 0.2, tint=(1.0, 0.78, 0.3), sat=0.2, metal=1.0, ao=0.5, ao_dist=0.01, rough_k=0.5)
    white = P('bb_white', (0.86, 0.85, 0.82), 0.22, ao=0.25, var=0.0, bump=0.0)
    black = P('bb_eye', (0.008, 0.007, 0.006), 0.1, ao=0.1, var=0.0, bump=0.0)
    lip = P('bb_mouth', (0.22, 0.04, 0.03), 0.3, ao=0.3, var=0.0, bump=0.0)
    wire = P('bb_wire', (0.5, 0.42, 0.22), 0.3, metal=1.0, ao=0.2, var=0.0, bump=0.0)
    steel = P('bb_steel', (0.18, 0.18, 0.18), 0.35, metal=1.0, ao=0.3, var=0.05, bump=0.0)
    letters = P('bb_letters', vinyl('#f0c858'), 0.3, metal=0.4, ao=0.2, var=0.0, bump=0.0)
    wood = tkit.photo_mat('bb_wood', 'stained_pine', 0.25, tint=(1.0, 0.85, 0.65), ao=0.5, ao_dist=0.01)

    def base(name, secret):
        b = tk.rbox('base', (0.07, 0.058, 0.016), (0, 0, 0.008), bevel=0.004, segs=3)
        top = tk.rbox('btop', (0.062, 0.05, 0.008), (0, 0, 0.018), bevel=0.003, segs=3)
        tkit.assign(b, gold if secret else base_black)
        tkit.assign(top, gold if secret else base_black)
        # r11-toys: pixel type (tools/fonts/pxgeo.py), never a vector face
        t = pxgeo.words(name.upper(), 'silkb', height=0.008, at=(0, -0.029 - 0.0002, 0.0042), depth=0.0009)
        lo, hi = tkit.bbox(t)
        w = hi[0] - lo[0]
        if w > 0.062:
            tk.scale(t, (0.062 / w, 1, 1))
        tkit.assign(t, base_black if secret else letters)
        s1 = pxgeo.words('BUSHED BOBBLERS SERIES 1', 'micro', width=0.05, at=(0, 0.029 + 0.0002, 0.0065), yaw=180, depth=0.0005)
        tkit.assign(s1, base_black if secret else gold)
        return [b, top, t, s1]

    def spring(r=0.0058, h=0.016, turns=5, wr=0.0011):
        pts = [(r * math.cos(a), r * math.sin(a), h * a / (2 * math.pi * turns)) for a in np.linspace(0, 2 * math.pi * turns, turns * 14)]
        s = tk.tube('spring', pts, wr, n=6)
        tkit.assign(s, steel)
        return s

    def ring(c, r, wr, axis='Y', n=20, half=None):
        a0, a1 = (0, 2 * math.pi) if half is None else half
        pts = []
        for a in np.linspace(a0, a1, n + 1 if half else n, endpoint=bool(half)):
            if axis == 'Y':
                pts.append((c[0] + r * math.cos(a), c[1], c[2] + r * math.sin(a)))
            else:
                pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2]))
        return tk.tube('ring', pts, wr, n=5, closed=half is None)

    def sag(a, b, drop, n=10):
        a, b = Vector(a), Vector(b)
        return [tuple(a.lerp(b, t) - Vector((0, 0, drop * 4 * t * (1 - t)))) for t in np.linspace(0, 1, n)]

    for fid, L in LOOKS.items():
        look, spec = L['look'], L['spec']
        kid = look.get('age', 0.5) < 0.1
        s = 0.9 if kid else 1.0
        hr = 0.04 if kid else 0.042
        name = {'gerard': 'Gérard', 'odile': 'Odile', 'doug': 'Doug', 'jojo': 'Jojo', 'lucien': 'Lucien', 'hollis': 'Hollis', 'esko': 'Esko', 'megan': 'Megan'}[fid]
        skin_c = vinyl(spec['skin'], 1.12, 1.0)
        m_skin = P(f'bb_skin_{fid}', skin_c, 0.38, ao=0.55, var=0.03, bump=0.05)
        blush = tuple(min(1, x * k) for x, k in zip(skin_c, (1.12, 0.78, 0.74)))
        m_blush = P(f'bb_blush_{fid}', blush, 0.38, ao=0.55, var=0.03, bump=0.05)
        hair_c = vinyl(look['hair']['color'], 1.15, 1.0)
        m_hair = P(f'bb_hair_{fid}', hair_c, 0.42, ao=0.85, ao_dist=0.008, bump=0.7, bump_scale=500, bump_stretch=(1, 1, 0.25), var=0.08)
        sh = look['shirt']
        if sh.get('sett'):
            st = [c for c, _ in sh['sett']['stripes']]
            uniq = list(dict.fromkeys(st))
            m_shirt = plaid(f'bb_shirt_{fid}', vinyl(uniq[0]), vinyl(uniq[1]), vinyl(uniq[2]) if len(uniq) > 2 else None, period=0.011, rough=0.55)
        else:
            m_shirt = P(f'bb_shirt_{fid}', vinyl(sh['color']), 0.5, ao=0.7, bump=0.3, bump_scale=700)
        ou = look.get('outer') or {}
        okind = ou.get('kind', 'none')
        if okind == 'none':
            m_out = None
        elif ou.get('sett'):
            st = list(dict.fromkeys(c for c, _ in ou['sett']['stripes']))
            m_out = plaid(f'bb_out_{fid}', vinyl(st[0]), vinyl(st[1]), None, period=0.013, rough=0.6)
        else:
            m_out = P(f'bb_out_{fid}', vinyl(ou['color']), 0.5 if okind != 'cardigan' else 0.62, ao=0.7, bump=0.6 if okind == 'cardigan' else 0.25,
                      bump_scale=900 if okind == 'cardigan' else 400)
        legs_c = {'gerard': '#4a4036', 'odile': '#3a3a48', 'doug': '#7a6a4c', 'jojo': '#3a4e7a', 'lucien': '#5a5040', 'hollis': '#3a3a36', 'esko': '#4a4236', 'megan': '#4e5038'}[fid]
        m_legs = P(f'bb_legs_{fid}', vinyl(legs_c), 0.5, ao=0.7, bump=0.3, bump_scale=600)
        boots_c = {'jojo': '#c23a2a', 'megan': '#4a3020', 'esko': '#3a2618'}.get(fid, '#3a2a1e')
        m_boot = P(f'bb_boot_{fid}', vinyl(boots_c), 0.3, ao=0.6)

        # ---------------------------------------------------------------- the body (feet at z = 0): assembled from parts
        # like a real vinyl figure (shoes, legs, torso, shirt front, sleeves, hands, neck), so every colour edge is a
        # clean seam where two pieces meet, never a jagged run of faces
        rolled = sh.get('sleeve') == 'rolled'
        sleeve_m = m_out if (m_out is not None and okind != 'quiltVest') else m_shirt
        torso_m = m_out if m_out is not None else m_shirt

        def pc(elems, mat, tris, res=0.0019):
            o = MB(elems, res, 'p')
            if not len(o.data.vertices):
                tk.delete(o)
                return None
            finish(o, tris)
            tkit.assign(o, mat)
            return o
        parts = []
        parts.append(pc([('E', (sx * 0.012 * s, -0.007, 0.0065), (0.0108, 0.0168, 0.0068)) for sx in (1, -1)] +
                        [('C', (sx * 0.012 * s, -0.001, 0.008), (sx * 0.012 * s, -0.001, 0.016), 0.0085 * s) for sx in (1, -1)], m_boot, 1600))
        legs = [('C', (sx * 0.011 * s, 0, 0.038 * s), (sx * 0.012 * s, -0.001, 0.014), 0.0098 * s) for sx in (1, -1)] + [('E', (0, 0.0, 0.037 * s), (0.022 * s, 0.017 * s, 0.011))]
        parts.append(pc(legs, m_legs, 2000))
        tor = [('E', (0, 0.0, 0.06 * s), (0.026 * s, 0.019 * s, 0.022 * s)), ('E', (0, -0.002, 0.045 * s), (0.025 * s, 0.019 * s, 0.016 * s)),
               ('E', (0, 0.0, 0.074 * s), (0.029 * s, 0.018 * s, 0.01 * s))]
        if okind == 'parka':
            tor += [('E', (0, 0.0, 0.036 * s), (0.028 * s, 0.021 * s, 0.017 * s))]
        if fid in ('hollis', 'lucien', 'gerard'):
            tor += [('E', (0, -0.006, 0.047 * s), (0.026 * s, 0.021 * s, 0.017 * s))]  # a belly
        parts.append(pc(tor, torso_m, 3200))
        if okind in ('cardigan', 'mackinaw', 'quiltVest'):  # the shirt showing down the open front
            parts.append(pc([('E', (0, -0.0175 * s, 0.059 * s), (0.0088 * s, 0.0052, 0.02 * s)), ('E', (0, -0.019 * s, 0.045 * s), (0.0086 * s, 0.0056, 0.014 * s))], m_shirt, 900, 0.0012))
        if fid == 'lucien':  # a cook's apron, its neck strap
            parts.append(pc([('E', (0, -0.0205, 0.05 * s), (0.0165, 0.0034, 0.025))], P('bb_apron', (0.72, 0.71, 0.67), 0.5, ao=0.7, bump=0.3, bump_scale=700), 900, 0.0012))
        parts.append(pc([('C', (0, 0, 0.074 * s), (0, 0, 0.088 * s), 0.0074 * s)], m_skin, 500))
        for sx in (1, -1):
            sh_, el_, wr_ = Vector((sx * 0.03 * s, 0, 0.074 * s)), Vector((sx * 0.036 * s, -0.004, 0.052 * s)), Vector((sx * 0.034 * s, -0.012, 0.037 * s))
            if rolled:
                parts.append(pc([('C', tuple(sh_), tuple(el_), 0.0078 * s), ('C', tuple(el_), tuple(el_.lerp(wr_, 0.25)), 0.0076 * s)], sleeve_m, 1100))
                parts.append(pc([('C', tuple(el_.lerp(wr_, 0.2)), tuple(wr_), 0.0064 * s)], m_skin, 600))
                cuff = ring(tuple(el_.lerp(wr_, 0.24)), 0.0072 * s, 0.0016, axis='Z', n=16)
                d = (wr_ - el_).normalized()
                q = Vector((0, 0, 1)).rotation_difference(d)
                cc_ = el_.lerp(wr_, 0.24)
                tk.transform(cuff, Matrix.Translation(cc_) @ q.to_matrix().to_4x4() @ Matrix.Translation(-cc_))
                tkit.assign(cuff, sleeve_m)
                parts.append(cuff)
            else:
                parts.append(pc([('C', tuple(sh_), tuple(el_), 0.0078 * s), ('C', tuple(el_), tuple(wr_), 0.0071 * s)], sleeve_m, 1500))
            parts.append(pc([('E', (sx * 0.033 * s, -0.014, 0.03 * s), (0.0068, 0.0062, 0.0078))], m_skin, 500, 0.0012))
        parts = [o for o in parts if o]
        # open-front edges and buttons (cardigan, mackinaw, vest), the parka's zip and hood ruff
        if okind in ('cardigan', 'mackinaw', 'quiltVest'):
            band = m_out
            for sx in (1, -1):
                e = tk.tube('band', [(sx * 0.009 * s, -0.0185 * s, 0.037 * s), (sx * 0.0092 * s, -0.0205 * s, 0.05 * s), (sx * 0.009 * s, -0.019 * s, 0.065 * s), (sx * 0.012 * s, -0.016 * s, 0.077 * s)], 0.0016, n=6)
                tkit.assign(e, band)
                parts.append(e)
            for k in range(3):
                bt = tk.lathe('btn', [(0, -0.0008), (0.0016, -0.0006), (0.0017, 0.0), (0.0012, 0.0008), (0, 0.001)], n=10, axis='Y')
                tk.move(bt, (0.0105 * s, -0.0215 * s, (0.042 + k * 0.011) * s))
                tkit.assign(bt, P('bb_button', (0.06, 0.04, 0.03), 0.25, ao=0.2, var=0, bump=0))
                parts.append(bt)
        if okind == 'quiltVest':
            for z in np.linspace(0.04, 0.072, 4):
                for sx in (1, -1):
                    q = tk.tube('quilt', [(sx * 0.009, -0.0205, z * s), (sx * 0.024, -0.012, z * s + 0.001)], 0.0007, n=4)
                    tkit.assign(q, m_out)
                    parts.append(q)
        if okind == 'parka':
            z = tk.tube('zip', [(0, -0.0225 * s, 0.03 * s), (0, -0.0232 * s, 0.05 * s), (0, -0.0205 * s, 0.072 * s)], 0.0009, n=5)
            tkit.assign(z, wire)
            ruff = MB([('E', (0, 0.006, 0.081 * s), (0.02, 0.016, 0.007))] + [('E', (0.017 * math.cos(a), 0.006 + 0.013 * math.sin(a), 0.081 * s), (0.006, 0.006, 0.006)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], 0.0016, 'ruff')
            finish(ruff, 900)
            tkit.assign(ruff, P('bb_ruff', vinyl('#8a7a64'), 0.75, ao=0.8, bump=1.0, bump_scale=900, bump_stretch=(1, 1, 0.3), var=0.12))
            patch = tk.slab('patch', [(-0.005, -0.006), (0.005, -0.006), (0.006, 0.004), (0, 0.008), (-0.006, 0.004)], 0.0012, plane='YZ', bevel=0.0004, segs=1)
            tk.move(patch, (0.0365 * s, -0.002, 0.066 * s))
            tkit.assign(patch, P('bb_patch', vinyl('#c8a020'), 0.4, ao=0.4, var=0, bump=0.3, bump_scale=2000))
            parts += [z, ruff, patch]
        if fid == 'odile':  # her reading glasses on their chain, resting on the cardigan
            for sx in (1, -1):
                r_ = ring((sx * 0.0072, -0.0222, 0.059), 0.0052, 0.0006)
                tk.rotate(r_, -12, 'X', pivot=(0, -0.0222, 0.059))
                tkit.assign(r_, wire)
                parts.append(r_)
            ch = tk.tube('chain', sag((-0.0124, -0.022, 0.061), (-0.02, -0.012, 0.08), -0.004) + sag((0.02, -0.012, 0.08), (0.0124, -0.022, 0.061), -0.004), 0.00045, n=4)
            tkit.assign(ch, wire)
            parts.append(ch)
        # ---- what they hold
        hand_r = Vector((-0.033 * s, -0.016, 0.031 * s))
        if fid == 'doug':  # a hatchet, head up
            hd_ = tk.tube('handle', [tuple(hand_r + Vector((0, 0, -0.016))), tuple(hand_r + Vector((0, -0.004, 0.022)))], 0.0019, n=6)
            tkit.assign(hd_, wood)
            ax = tk.slab('axe', [(-0.0015, 0.0), (0.012, -0.002), (0.014, 0.007), (0.0, 0.006)], 0.0024, plane='YZ', bevel=0.0005, segs=1)
            tk.move(ax, tuple(hand_r + Vector((0, -0.006, 0.018))))
            tkit.assign(ax, steel)
            parts += [hd_, ax]
        if fid == 'lucien':  # the cast-iron pan
            pan = tk.lathe('pan', [(0, 0), (0.014, 0.0), (0.0155, 0.002), (0.016, 0.0045), (0.0148, 0.0045), (0.0138, 0.0014), (0, 0.0014)], n=24)
            tk.rotate(pan, 80, 'Y')
            tk.move(pan, tuple(hand_r + Vector((-0.004, -0.024, 0.0))))
            hdl = tk.tube('ph', [tuple(hand_r + Vector((0.002, 0, 0))), tuple(hand_r + Vector((-0.002, -0.011, 0.0)))], 0.0017, n=6)
            tkit.assign(pan, P('bb_iron', (0.03, 0.03, 0.032), 0.45, metal=0.6, ao=0.5, var=0.1, bump=0.5, bump_scale=900))
            tkit.assign(hdl, P('bb_iron', (0.03, 0.03, 0.032), 0.45, metal=0.6))
            parts += [pan, hdl]
        if fid == 'hollis':  # a crook-handled cane to the base
            c0 = hand_r + Vector((0, -0.002, 0))
            cane = tk.tube('cane', [(c0.x, c0.y - 0.004, -0.0), (c0.x, c0.y - 0.002, c0.z + 0.004), (c0.x + 0.004, c0.y, c0.z + 0.01), (c0.x + 0.009, c0.y + 0.001, c0.z + 0.007)], 0.0019, n=6)
            tkit.assign(cane, wood)
            parts.append(cane)
        if fid == 'megan':  # a clipboard
            cb = tk.rbox('clip', (0.0026, 0.022, 0.028), tuple(hand_r + Vector((-0.004, -0.004, 0.008))), bevel=0.0006, segs=1)
            tk.rotate(cb, -20, 'Z', pivot=tuple(hand_r))
            tkit.assign(cb, P('bb_board', vinyl('#a07a4a'), 0.5, ao=0.5))
            pp = tk.rbox('paper', (0.0006, 0.019, 0.022), tuple(hand_r + Vector((-0.0058, -0.004, 0.006))), bevel=0.0002, segs=1)
            tk.rotate(pp, -20, 'Z', pivot=tuple(hand_r))
            tkit.assign(pp, white)
            parts += [cb, pp]
        if fid == 'esko':  # a leg-hold trap on a short chain
            c0 = hand_r + Vector((0, -0.002, -0.004))
            links = []
            for k in range(4):
                lk = ring((c0.x, c0.y, c0.z - k * 0.0034), 0.0019, 0.0005, axis='Y' if k % 2 else 'Z', n=8)
                links.append(lk)
            jaws = ring((c0.x, c0.y, c0.z - 0.022), 0.0075, 0.0009, axis='Y', n=18)
            plate = tk.cyl('plate', 0.0028, c0.y - 0.0008, c0.y + 0.0008, n=10, at=(c0.x, c0.z - 0.022), axis='Y', bevel=0.0003, segs=1)
            for o in links + [jaws, plate]:
                tkit.assign(o, steel)
            parts += links + [jaws, plate]
        for o in parts:
            tk.move(o, (0, 0, BASE_H))
        body = tkit.obj_join(base(name, False) + parts, f'bb_{fid}_body')
        tkit.bake(body, 512, SMP)
        out.append(body)

        # ---------------------------------------------------------------- the head (origin = the spring's pivot)
        neck = 0.086 * s
        c = Vector((0, 0, 0.056))
        face = look.get('face') or {}
        noseK = spec.get('face', {}).get('noseK', 1.0) if isinstance(spec.get('face'), dict) else 1.0
        hel = [('E', tuple(c), (hr, hr * 0.94, hr * 1.02)), ('E', tuple(c + Vector((0, -0.012, -0.019))), (hr * 0.8, hr * 0.7, hr * 0.56)),
               ('E', tuple(c + Vector((0, -hr * 1.0, -0.005))), (0.0074 * noseK, 0.0068, 0.008 * noseK))]
        for sx in (1, -1):
            hel += [('E', tuple(c + Vector((sx * hr * 0.96, 0.002, -0.003))), (0.0042, 0.0075, 0.0105))]
        hd = MB(hel, 0.0016, 'h')
        finish(hd, 3800)
        cheek = [c + Vector((sx * 0.021, -hr * 0.8, -0.011)) for sx in (1, -1)]
        stubble = look.get('facial') == 'stubble'

        def face_post(t, col, co, cheek=cheek, blush=blush, stubble=stubble, skin_c=skin_c, cz=c.z):
            # painted cheeks (soft round blush) and, for Doug, a sprayed-on five o'clock shadow on the jaw
            f = None
            for q in cheek:
                vm = t.n('ShaderNodeVectorMath', operation='DISTANCE')
                t.l(co, vm.inputs[0])
                vm.inputs[1].default_value = tuple(q)
                k = t.math('DIVIDE', t.math('SUBTRACT', 0.0125, vm.outputs['Value']), 0.0075, True)
                f = k if f is None else t.math('MAXIMUM', f, k)
            col = t.mix(col, blush, t.math('MULTIPLY', f, 0.7))
            if stubble:
                sx_ = t.n('ShaderNodeSeparateXYZ')
                t.l(co, sx_.inputs[0])
                fz = t.math('DIVIDE', t.math('SUBTRACT', cz - 0.01, sx_.outputs[2]), 0.007, True)
                fy = t.math('DIVIDE', t.math('SUBTRACT', -0.006, sx_.outputs[1]), 0.012, True)
                nz = t.noise(1400, 2, 0.5, co)
                fs = t.math('MULTIPLY', t.math('MULTIPLY', fz, fy), t.math('ADD', 0.45, t.math('MULTIPLY', nz, 0.7)))
                col = t.mix(col, tuple(x * 0.45 for x in skin_c), t.math('MINIMUM', fs, 0.8))
            return col
        tkit.assign(hd, P(f'bb_face_{fid}', skin_c, 0.38, ao=0.55, var=0.03, bump=0.05, post=face_post))
        hp = [hd]
        # eyes: white, a coloured iris, a black pupil, a catchlight; brows; a smile
        iris = vinyl(spec.get('face', {}).get('iris', [80, 60, 40]) if isinstance(spec.get('face'), dict) else [80, 60, 40], 1.2, 1.0)
        m_iris = P(f'bb_iris_{fid}', iris, 0.15, ao=0.1, var=0, bump=0)
        for sx in (1, -1):
            ec = c + Vector((sx * 0.0135, -hr * 0.915, 0.004))
            w = tk.lathe('ew', [(0, -0.0035), (0.004, -0.0028), (0.0058, 0), (0.004, 0.0028), (0, 0.0035)], n=14, axis='Y')
            tk.scale(w, (1.0, 0.5, 1.18))
            tk.move(w, tuple(ec))
            ir = tk.lathe('ei', [(0, -0.0016), (0.0034, -0.0012), (0.0038, 0), (0.0034, 0.0012), (0, 0.0016)], n=14, axis='Y')
            tk.scale(ir, (1, 0.5, 1.1))
            tk.move(ir, tuple(ec + Vector((0, -0.0014, -0.0004))))
            pu = tk.lathe('ep', [(0, -0.001), (0.0018, -0.0006), (0.002, 0), (0.0018, 0.0006), (0, 0.001)], n=10, axis='Y')
            tk.move(pu, tuple(ec + Vector((0, -0.0024, -0.0004))))
            hl_ = tk.lathe('hl', [(0, -0.0006), (0.0009, 0), (0, 0.0006)], n=6, axis='Y')
            tk.move(hl_, tuple(ec + Vector((sx * 0.001 + 0.001, -0.003, 0.0016))))
            tkit.assign(w, white)
            tkit.assign(ir, m_iris)
            tkit.assign(pu, black)
            tkit.assign(hl_, white)
            bushy = isinstance(spec.get('face'), dict) and spec['face'].get('browShape') == 'bushy'
            br = tk.tube('br', [tuple(c + Vector((sx * 0.006, -hr * 0.93, 0.0125))), tuple(c + Vector((sx * 0.0135, -hr * 0.93, 0.0152))), tuple(c + Vector((sx * 0.021, -hr * 0.86, 0.0128)))],
                         0.0021 if bushy else 0.0014, n=6, squash=0.6)
            tkit.assign(br, m_hair)
            hp += [w, ir, pu, hl_, br]
        # the smile sits on the face's real surface (overlapping blobs bulge the face out past their half-axes)
        Vh = tk.verts(hp[0])
        sel = Vh[(np.abs(Vh[:, 0]) < 0.004) & (np.abs(Vh[:, 2] - (c.z - 0.0195)) < 0.003)]
        my = (sel[:, 1].min() - c.y + 0.0003) if len(sel) else -0.044
        mouth = tk.tube('mouth', [tuple(c + Vector((x, my + 28 * x * x, -0.0195 + 24 * x * x))) for x in np.linspace(-0.0095, 0.0095, 9)], 0.0013, n=6, squash=0.75)
        tkit.assign(mouth, lip)
        hp.append(mouth)
        # ---- hair
        hs = look['hair']['style']
        hl = []
        if hs in ('receding', 'thin'):
            hl += [('E', tuple(c + Vector((0, 0.008, 0.0))), (hr * 1.1, hr * 1.04, hr * 0.9)),
                   ('E', tuple(c + Vector((0, -0.042, 0.0))), (hr * 1.4, hr * 0.62, hr * 1.2), True),
                   ('E', tuple(c + Vector((0, -0.004, 0.034))), (hr * 0.8, hr * 0.9, 0.02 if hs == 'receding' else 0.017), True),
                   ('E', tuple(c + Vector((0, 0.0, -0.036))), (hr * 1.2, hr * 1.2, 0.014), True)]
        elif hs == 'perm':
            gr = (1 + 5 ** 0.5) / 2
            for k in range(90):
                zf = 1 - 2 * (k + 0.5) / 90
                r_ = math.sqrt(1 - zf * zf)
                a = 2 * math.pi * k / gr
                d = Vector((r_ * math.cos(a), r_ * math.sin(a), zf))
                if d.z < -0.3 or (d.y < -0.35 and d.z < 0.55):
                    continue
                hl.append(('E', tuple(c + d * hr * 1.0 + Vector((0, 0.003, 0.004))), (0.0105, 0.0105, 0.0095)))
        elif hs in ('short', 'messy', 'shaggy', 'long', 'twintails', 'buzz', 'crop'):
            hl += [('E', tuple(c + Vector((0, 0.005, 0.006))), (hr * 1.05, hr * 1.0, hr * 0.96)),
                   ('E', tuple(c + Vector((0, -0.032, -0.004))), (hr * 1.3, hr * 0.7, hr * 0.98), True),
                   ('E', tuple(c + Vector((0, 0.0, -0.036))), (hr * 1.2, hr * 1.2, 0.016), True)]
            if hs in ('messy', 'shaggy'):
                for a in np.linspace(-2.2, 2.2, 9):
                    hl.append(('E', tuple(c + Vector((math.sin(a) * hr * 0.95, math.cos(a) * hr * 0.9, -0.012))), (0.009, 0.009, 0.013)))
            if hs == 'long':
                hl += [('C', tuple(c + Vector((0, 0.03, 0.0))), tuple(c + Vector((0, 0.034, -0.05))), 0.016)]
                for sx in (1, -1):
                    hl += [('C', tuple(c + Vector((sx * 0.03, 0.012, 0.0))), tuple(c + Vector((sx * 0.032, 0.016, -0.044))), 0.008)]
            if hs == 'twintails':
                for sx in (1, -1):
                    hl += [('C', tuple(c + Vector((sx * 0.036, 0.008, -0.004))), tuple(c + Vector((sx * 0.054, 0.012, -0.03))), 0.0095),
                           ('E', tuple(c + Vector((sx * 0.056, 0.012, -0.036))), (0.008, 0.008, 0.01))]
        fl, ml = [], []
        if look.get('facial') in ('beard', 'fullBeard'):
            full = look['facial'] == 'fullBeard'
            fl += [('E', tuple(c + Vector((0, -0.025, -0.03 - (0.006 if full else 0)))), (hr * 0.92, hr * 0.6, hr * (0.7 if full else 0.55))),
                   ('E', tuple(c + Vector((0, -0.034, -0.045 if full else -0.042))), (0.019 if full else 0.016, 0.014, 0.016 if full else 0.012)),
                   ('E', tuple(c + Vector((0, -0.047, -0.016))), (0.011, 0.012, 0.0055), True)]
            for sx in (1, -1):
                fl += [('C', tuple(c + Vector((sx * hr * 0.92, -0.004, 0.0))), tuple(c + Vector((sx * hr * 0.82, -0.016, -0.024))), 0.0075)]
            if full:
                fl += [('C', tuple(c + Vector((0, -0.036, -0.05))), tuple(c + Vector((0, -0.038, -0.084))), 0.016),
                       ('C', tuple(c + Vector((0.012, -0.034, -0.05))), tuple(c + Vector((0.01, -0.035, -0.076))), 0.012),
                       ('C', tuple(c + Vector((-0.012, -0.034, -0.05))), tuple(c + Vector((-0.01, -0.035, -0.076))), 0.012)]
        if look.get('facial') in ('walrus', 'moustache', 'beard', 'fullBeard'):
            walrus = look['facial'] == 'walrus'
            w_ = 0.0125 if walrus else 0.0092
            for sx in (1, -1):
                ml += [('E', tuple(c + Vector((sx * w_ * 0.6, -0.0445, -0.0125))), (w_ * 0.74, 0.0058, 0.006 if walrus else 0.0042)),
                       ('C', tuple(c + Vector((sx * w_ * 1.05, -0.0435, -0.014))), tuple(c + Vector((sx * w_ * 1.45, -0.039, -0.03 if walrus else -0.021))), 0.0038 if walrus else 0.0026)]
        for els, nm, tris in ((hl, 'hair', 4200), (fl, 'beard', 3000), (ml, 'tache', 1200)):
            if not els:
                continue
            hh = MB(els, 0.0014, nm)
            if len(hh.data.vertices):
                finish(hh, tris)
                tkit.assign(hh, m_hair)
                hp.append(hh)
            else:
                tk.delete(hh)
        # ---- hats
        hat = look.get('hat') or {}
        hk = hat.get('kind', 'none')
        if hk in ('toque', 'toquePom'):
            c1 = vinyl(hat['color'])
            c2 = vinyl(hat.get('color2', hat['color']))
            m_hat = P(f'bb_hat_{fid}', c1, 0.62, ao=0.7, bump=0.9, bump_scale=700, bump_stretch=(1, 1, 3.0), var=0.04)
            z0 = c.z + 0.014
            tq = tk.lathe('tq', [(hr * 1.06, z0 + 0.004), (hr * 1.08, z0 + 0.016), (hr * 1.0, z0 + 0.03), (hr * 0.76, z0 + 0.044), (hr * 0.36, z0 + 0.052), (0, z0 + 0.053)], n=28)
            cuff = tk.lathe('cuff', [(hr * 1.06, z0 - 0.004), (hr * 1.12, z0 - 0.001), (hr * 1.13, z0 + 0.008), (hr * 1.12, z0 + 0.014), (hr * 1.06, z0 + 0.016)], n=28)
            tkit.assign(tq, m_hat)
            tkit.assign(cuff, P(f'bb_hat2_{fid}', c2, 0.62, ao=0.6, bump=0.9, bump_scale=700, bump_stretch=(1, 1, 3.0)) if c2 != c1 else m_hat)
            hp += [tq, cuff]
            if hk == 'toquePom':
                pom = MB([('E', (0, 0, z0 + 0.06), (0.012, 0.012, 0.011))], 0.0014, 'pom')
                finish(pom, 900)
                tkit.assign(pom, P(f'bb_pom_{fid}', c2, 0.9, ao=0.6, bump=1.0, bump_scale=1400, var=0.1))
                hp.append(pom)
        elif hk == 'cap':
            m_hat = P(f'bb_hat_{fid}', vinyl(hat['color']), 0.55, ao=0.7, bump=0.4, bump_scale=900)
            z0 = c.z + 0.008
            crown = tk.lathe('crown', [(hr * 1.06, z0), (hr * 1.07, z0 + 0.012), (hr * 0.88, z0 + 0.03), (hr * 0.45, z0 + 0.039), (0, z0 + 0.04)], n=28)
            brim = tk.slab('brim', [(-0.024, 0.0), (0.024, 0.0), (0.022, -0.02), (0.0, -0.027), (-0.022, -0.02)], 0.0032, plane='XY', at=z0 + 0.004, bevel=0.0012, segs=1)
            tk.move(brim, (0, -hr * 0.9, 0))
            tk.rotate(brim, -8, 'X', pivot=(0, -hr * 0.9, z0 + 0.004))
            btn = MB([('E', (0, 0, z0 + 0.04), (0.004, 0.004, 0.0025))], 0.001, 'btn')
            finish(btn, 200)
            for o in (crown, brim, btn):
                tkit.assign(o, m_hat)
            hp += [crown, brim, btn]
        elif hk == 'capFlaps':  # the trapper: a leather crown, a fur brim turned up at the front, fur ear flaps
            m_hat = P(f'bb_hat_{fid}', vinyl(hat['color']), 0.5, ao=0.7, bump=0.4, bump_scale=600)
            m_fur = tkit.photo_mat(f'bb_fur_{fid}', 'faux_fur_geometric', 0.08, tint=tuple(x * 1.6 for x in vinyl(hat.get('color2', '#8a6a48'))), sat=0.7, ao=0.8, ao_dist=0.006)
            z0 = c.z + 0.006
            crown = tk.lathe('crown', [(hr * 1.07, z0), (hr * 1.08, z0 + 0.016), (hr * 0.92, z0 + 0.034), (hr * 0.5, z0 + 0.045), (0, z0 + 0.047)], n=28)
            tkit.assign(crown, m_hat)
            fur = MB([('E', (0, -hr * 0.95, z0 + 0.018), (hr * 0.95, 0.009, 0.013))] +
                     [('C', (sx * hr * 1.02, 0.0, z0 + 0.004), (sx * hr * 1.08, -0.004, z0 - 0.036), 0.0105) for sx in (1, -1)] +
                     [('E', (0, hr * 0.98, z0 + 0.002), (hr * 0.9, 0.009, 0.014))], 0.0016, 'fur')
            finish(fur, 2600)
            tkit.assign(fur, m_fur)
            hp += [crown, fur]
        # ---- glasses
        gl = look.get('glasses', 'none')
        if gl in ('readingChain', 'reading') and fid != 'odile':
            half = gl == 'reading'
            gz = c.z + (0.0 if not half else -0.003)
            for sx in (1, -1):
                r_ = ring((sx * 0.0135, -hr * 1.0, gz), 0.0078, 0.00075, half=(math.pi, 2 * math.pi) if half else None)
                tkit.assign(r_, wire)
                tm = tk.tube('temple', [(sx * 0.0213, -hr * 1.0, gz), (sx * hr * 0.98, -0.006, gz + 0.002), (sx * hr * 0.97, 0.004, gz - 0.002)], 0.0006, n=4)
                tkit.assign(tm, wire)
                hp += [r_, tm]
            if half:
                for sx in (1, -1):
                    tp = tk.tube('top', [(sx * 0.0057, -hr * 1.0, gz), (sx * 0.0213, -hr * 1.0, gz)], 0.0006, n=4)
                    tkit.assign(tp, wire)
                    hp.append(tp)
            bridge = tk.tube('bridge', [(-0.0057, -hr * 1.0, gz + 0.001), (0, -hr * 1.04, gz + 0.003), (0.0057, -hr * 1.0, gz + 0.001)], 0.0007, n=4)
            tkit.assign(bridge, wire)
            hp.append(bridge)
            if gl == 'readingChain':
                ch = tk.tube('chain', sag((hr * 0.97, 0.002, gz - 0.002), (-hr * 0.97, 0.002, gz - 0.002), 0.07, n=16), 0.00045, n=4)
                tkit.assign(ch, wire)
                hp.append(ch)
        if fid == 'gerard':  # the pencil behind his ear
            pc = tk.tube('pencil', [(-hr * 0.9, 0.014, c.z + 0.012), (-hr * 1.02, -0.02, c.z - 0.004)], 0.0022, n=6, cap0='flat', cap1='flat')
            tkit.assign(pc, P('bb_pencil', vinyl('#e8b020'), 0.4, ao=0.4))
            tip = tk.lathe('tip', [(0.0022, 0), (0.0008, 0.005), (0, 0.0062)], n=6)
            d = Vector((-hr * 1.02, -0.02, c.z - 0.004)) - Vector((-hr * 0.9, 0.014, c.z + 0.012))
            q = Vector((0, 0, 1)).rotation_difference(d.normalized())
            tk.transform(tip, Matrix.Translation(Vector((-hr * 1.02, -0.02, c.z - 0.004))) @ q.to_matrix().to_4x4())
            tkit.assign(tip, P('bb_wood_tip', vinyl('#d8b080'), 0.6, ao=0.3))
            hp += [pc, tip]
        sp = spring()
        hp.append(sp)
        hd = tkit.obj_join(hp, f'bb_{fid}_head')
        tkit.bake(hd, 512, SMP)
        hd.location = (0, 0, BASE_H + neck)
        hd['spring'] = 1
        body['bobble'] = fid
        out.append(hd)

    # ---------------------------------------------------------------- the secret chase figure: the Sasquatch, gold base
    fur = P('bb_bf_fur', vinyl('#5a3a22', 1.1, 1.05), 0.5, ao=0.9, ao_dist=0.008, bump=1.4, bump_scale=420, bump_stretch=(1, 1, 0.22), var=0.14)
    face = P('bb_bf_face', vinyl('#2a1e18'), 0.4, ao=0.7)
    el = [('E', (0, 0.0, 0.058), (0.03, 0.024, 0.032)), ('E', (0, -0.004, 0.04), (0.027, 0.022, 0.018)), ('E', (0, 0.002, 0.08), (0.034, 0.022, 0.013))]
    for sx in (1, -1):
        el += [('C', (sx * 0.012, 0, 0.034), (sx * 0.014, -0.002, 0.012), 0.011), ('E', (sx * 0.014, -0.009, 0.006), (0.012, 0.02, 0.007)),
               ('C', (sx * 0.034, 0.0, 0.078), (sx * 0.042, -0.006, 0.048), 0.0095), ('C', (sx * 0.042, -0.006, 0.048), (sx * 0.04, -0.014, 0.026), 0.0085),
               ('E', (sx * 0.039, -0.016, 0.02), (0.008, 0.008, 0.011))]
    body = MB(el, 0.002, 'bf')
    finish(body, 4000)
    region(body, lambda cc, n: face if (cc[2] < 0.0125 or (abs(cc[0]) > 0.032 and cc[2] < 0.026 and cc[1] < -0.012)) else fur)
    for o in [body]:
        tk.move(o, (0, 0, BASE_H))
    body = tkit.obj_join(base('Sasquatch', True) + [body], 'bb_bigfoot_body')
    tkit.bake(body, 512, SMP)
    body['bobble'] = 'bigfoot'
    out.append(body)
    c = Vector((0, 0, 0.05))
    hel = [('E', tuple(c), (0.04, 0.038, 0.042)), ('E', tuple(c + Vector((0, 0.008, 0.034))), (0.012, 0.026, 0.016)),
           ('E', tuple(c + Vector((0, -0.033, 0.013))), (0.03, 0.01, 0.007)), ('E', tuple(c + Vector((0, -0.03, -0.016))), (0.022, 0.014, 0.013)),
           ('E', tuple(c + Vector((0, -0.04, -0.004))), (0.007, 0.006, 0.007))]
    hd = MB(hel, 0.0016, 'bfh')
    finish(hd, 3600)
    face_l = P('bb_bf_face2', vinyl('#8a644a'), 0.4, ao=0.6)
    region(hd, lambda cc, n: face_l if (cc[1] < -0.026 and abs(cc[0]) < 0.024 and c.z - 0.034 < cc[2] < c.z + 0.009) else fur)
    hp = [hd]
    for sx in (1, -1):
        ec = c + Vector((sx * 0.012, -0.0395, 0.004))
        w = tk.lathe('ew', [(0, -0.003), (0.0034, -0.0024), (0.0045, 0), (0.0034, 0.0024), (0, 0.003)], n=12, axis='Y')
        tk.move(w, tuple(ec))
        tkit.assign(w, P('bb_bf_eye', vinyl('#e0b040'), 0.12, ao=0.1, var=0, bump=0))
        pu = tk.lathe('ep', [(0, -0.001), (0.0018, -0.0006), (0.002, 0), (0.0018, 0.0006), (0, 0.001)], n=10, axis='Y')
        tk.move(pu, tuple(ec + Vector((0, -0.0018, 0))))
        tkit.assign(pu, black)
        hp += [w, pu]
    grin = tk.tube('grin', [tuple(c + Vector((x, -0.046 + 25 * x * x, -0.017 + 30 * x * x))) for x in np.linspace(-0.012, 0.012, 9)], 0.0018, n=5, squash=0.7)
    tkit.assign(grin, white)
    hp.append(grin)
    hp.append(spring())
    hd = tkit.obj_join(hp, 'bb_bigfoot_head')
    tkit.bake(hd, 512, SMP)
    hd.location = (0, 0, BASE_H + 0.09)
    hd['spring'] = 1
    out.append(hd)
    return out
