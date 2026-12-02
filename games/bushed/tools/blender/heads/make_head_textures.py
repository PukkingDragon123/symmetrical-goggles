# r7-faces: the textures for BUSHED's heads (run after build_heads.py; system python with numpy + Pillow).
#
#   python3 tools/blender/heads/make_head_textures.py <downloads> public/assets/humans <work dir>
#
# From the MakeHuman CC0 system assets (photo-based skins, eyes, hair, brows, lashes):
#   skin_<age>_<sex>_<tone>.jpg  the head's islands of a 2048 MakeHuman skin repacked into 1024x1024 (the layout
#                                build_heads.py wrote into heads.json), the painted buzz-cut on the scalp replaced by
#                                clean skin (so a bald crown is skin), teeth and tongue patches
#   hl_*.png                     alpha layers the game tints and stacks per person on a canvas: hair on the scalp
#                                (full / receding / thin), beard and moustache stubble, ruddy cheeks and nose
#   eye_<colour>.jpg             one eye of each MakeHuman eye texture, centred on the pupil
#   hair_*.png, brow_*.png, lash_*.png  the cards' textures, made grey (the game tints them with the hair colour)
#   beard.png                    a strand texture for the beard and moustache shells
import sys, os, json, math
import numpy as np
from PIL import Image, ImageFilter

DL, OUT, WORK = sys.argv[1], sys.argv[2], sys.argv[3]
SYS = os.path.join(DL, 'mhsys')
man = json.load(open(os.path.join(OUT, 'heads.json')))
ISL, DST = man['islands']['src'], man['islands']['dst']
S = 1024
Z = np.load(os.path.join(WORK, 'uvmask.npz'))
UV, TRI, MK = Z['uv'], Z['tri'], Z['masks']
rng = np.random.default_rng(11)


def raster(vals):
    """per-vertex values (n, C) over the full-res head's UV triangles -> (S, S, C) image, coverage"""
    C = vals.shape[1]
    img = np.zeros((S, S, C), np.float32); cov = np.zeros((S, S), np.float32)
    for k in range(len(TRI)):
        p = UV[k] * S
        x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0 - 1, 0), max(y0 - 1, 0); x1, y1 = min(x1 + 1, S - 1), min(y1 + 1, S - 1)
        if x1 < x0 or y1 < y0: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        a, b, c = p
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
        l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not m.any(): continue
        v = vals[TRI[k]]
        val = l1[..., None] * v[0] + l2[..., None] * v[1] + l3[..., None] * v[2]
        sub = img[y0:y1 + 1, x0:x1 + 1]; cs = cov[y0:y1 + 1, x0:x1 + 1]
        sub[m] = val[m]; cs[m] = 1
    return img, cov


def blur(a, r):
    """gaussian blur (sigma r px) of a float image (H, W[, C]) via the FFT, edges reflected"""
    if r <= 0: return a
    two = a.ndim == 2
    if two: a = a[..., None]
    pad = int(min(3 * r + 2, min(a.shape[:2]) - 1))
    ap = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode='reflect')
    H, W = ap.shape[:2]
    fy = np.fft.fftfreq(H)[:, None]; fx = np.fft.rfftfreq(W)[None, :]
    g = np.exp(-2 * (math.pi * r) ** 2 * (fx ** 2 + fy ** 2))
    out = np.empty_like(ap)
    for c in range(ap.shape[2]):
        out[..., c] = np.fft.irfft2(np.fft.rfft2(ap[..., c]) * g, s=(H, W))
    out = out[pad:pad + a.shape[0], pad:pad + a.shape[1]].astype(np.float32)
    return out[..., 0] if two else out


ONLY = os.environ.get('ONLY', '')
_rc = os.path.join(WORK, 'raster.npz')
if os.path.exists(_rc) and os.path.getmtime(_rc) > os.path.getmtime(os.path.join(WORK, 'uvmask.npz')):
    _r = np.load(_rc); MASK, COV = _r['mask'], _r['cov']
else:
    print('rasterising masks...')
    MASK, COV = raster(MK)
    np.savez(_rc, mask=MASK, cov=COV)
MASK = np.clip(MASK, 0, 1)
scalp, reced, beard, must, rud = [MASK[..., i] for i in range(5)]
mainw = int(DST['main'][2] * S)


def repack(path):
    src = Image.open(path).convert('RGB')
    out = Image.new('RGB', (S, S), (180, 120, 110))
    for name in ('main', 'sock', 'neck'):
        x0, y0, x1, y1 = ISL[name]; d = DST[name]
        w, h = round((d[2] - d[0]) * S), round((d[3] - d[1]) * S)
        out.paste(src.crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS), (round(d[0] * S), round(d[1] * S)))
    return np.asarray(out, np.float32) / 255


lum = lambda a: a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
MAIN = np.zeros((S, S), bool); MAIN[:, :mainw] = True
FACE = (COV > 0) & MAIN & (scalp < 0.01) & (beard < 0.05) & (rud < 0.3) & (must < 0.01)
ALLOWED = np.clip(blur((scalp > 0.4).astype(np.float32), 22) * 12, 0, 1) * COV * MAIN


def painted_hair(img):
    """where the skin has its buzz-cut painted: darker than the face's skin and busy (strands)"""
    L = lum(img)
    ref = float(np.median(L[FACE]))
    dark = np.clip((ref - blur(L, 2.5)) / (ref * 0.22), 0, 1)
    hf = L - blur(L, 1.5)
    var = blur(hf * hf, 4)
    busy = np.clip(var / (np.percentile(var[FACE], 85) * 2.5), 0, 1)
    h = blur(dark * (0.35 + 0.65 * busy), 5)
    h = np.clip((h - 0.12) / 0.25, 0, 1)
    return np.maximum(h * ALLOWED, np.clip(scalp, 0, 1)) * COV


def clean_scalp(img):
    """replace the painted hair on the scalp with skin: the surrounding skin's colour + face-like pore detail"""
    hair = painted_hair(img)
    m = np.clip(blur(hair, 2) * 1.6, 0, 1) * COV
    w = (1 - np.clip(blur(hair, 3) * 4, 0, 1)) * COV * MAIN
    num, den = img * w[..., None], w
    low = np.zeros_like(img)
    filled = np.zeros(img.shape[:2], bool)
    for r in (10, 24, 50, 100):
        bn, bd = blur(num, r), blur(den, r)
        ok = (bd > 0.03) & ~filled
        low[ok] = bn[ok] / bd[ok][:, None]
        filled |= ok
    # pore detail: noise matched to the fine grain of the face's own skin (a tiled patch would repeat visibly)
    hf = img - blur(img, 1.2)
    sd = np.array([hf[..., c][FACE].std() for c in range(3)], np.float32)
    n = rng.normal(0, 1, img.shape[:2]).astype(np.float32)
    n = blur(n, 0.7); n /= n.std() + 1e-6
    n2 = blur(rng.normal(0, 1, img.shape[:2]).astype(np.float32), 3); n2 /= n2.std() + 1e-6
    det = (n[..., None] * sd[None, None] * 0.9 + n2[..., None] * sd[None, None] * 0.6)
    clean = np.clip(low + det * 0.9, 0, 1)
    out = img * (1 - m[..., None]) + clean * m[..., None]
    # bleed the islands' edge colours outward so mipmaps never pull in the background
    cov = blur(COV, 0.8) > 0.5
    cov[:, mainw:] = True   # the other panels are solid
    fill = out.copy()
    acc = np.zeros(img.shape[:2], bool) | cov
    for r in (2, 5, 12, 30, 80):
        bn, bd = blur(out * cov[..., None], r), blur(cov.astype(np.float32), r)
        ok = (bd > 0.01) & ~acc
        fill[ok] = bn[ok] / bd[ok][:, None]
        acc |= ok
    fill[~acc] = out[FACE].mean(0)
    out = np.where(cov[..., None], out, fill)
    return out, img, hair


def mouth_patches(img):
    """teeth (off-white, darker toward the back and at the gaps) and tongue (wet pink) in their patches"""
    for name, base, var in (('teeth', (0.86, 0.82, 0.72), 0.05), ('tongue', (0.62, 0.27, 0.28), 0.08)):
        d = DST[name]
        x0, y0, x1, y1 = int(d[0] * S), int(d[1] * S), int(d[2] * S), int(d[3] * S)
        h, w = y1 - y0, x1 - x0
        n = rng.normal(0, 1, (h, w, 1)).astype(np.float32)
        n = blur(n[..., 0], 1.2)[..., None]
        col = np.array(base, np.float32)[None, None] * (1 + var * n)
        if name == 'teeth':
            xx = np.linspace(0, 1, w)[None, :, None]
            gaps = 1 - 0.18 * np.clip(np.cos(xx * math.pi * 14) * 4 - 3.2, 0, 1)
            col = col * gaps
            yy = np.linspace(0, 1, h)[:, None, None]
            col = col * (1 - 0.25 * np.abs(yy - 0.5) * 2)
        img[y0:y1, x0:x1] = np.clip(col, 0, 1)
    return img


SKINS = {
    'young_m_light': 'young_caucasian_male/young_lightskinned_male_diffuse.png',
    'middle_m_light': 'middleage_caucasian_male/middleage_lightskinned_male_diffuse.png',
    'old_m_light': 'old_caucasian_male/old_lightskinned_male_diffuse.png',
    'young_f_light': 'young_caucasian_female/young_lightskinned_female_diffuse.png',
    'middle_f_light': 'middleage_caucasian_female/middleage_lightskinned_female_diffuse.png',
    'old_f_light': 'old_caucasian_female/old_lightskinned_female_diffuse.png',
    'young_m_medium': 'young_asian_male/young_lightskinned_male_diffuse3.png',
    'young_f_medium': 'young_asian_female/young_lightskinned_female_diffuse3.png',
    'middle_m_dark': 'middleage_african_male/middleage_darkskinned_male_diffuse.png',
    'middle_f_dark': 'middleage_african_female/middleage_darkskinned_female_diffuse.png',
}
pattern = None
for key, rel in (SKINS.items() if ONLY != 'cards' else []):
    img = repack(os.path.join(SYS, 'skins', rel))
    clean, orig, hair = clean_scalp(img)
    if key == 'old_f_light':
        HAIRZONE = hair
        # the buzz-cut on this skin is the crispest: its darkness against the clean skin is the hair pattern
        lum = lambda a: a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
        pattern = np.clip((lum(clean) - lum(orig)) / np.maximum(lum(clean), 0.05) * 2.2, 0, 1) * np.clip(hair * 1.5, 0, 1)
    clean = mouth_patches(clean)
    Image.fromarray((clean * 255).astype(np.uint8)).save(os.path.join(OUT, 'skin_%s.jpg' % key), quality=90)
    print('skin', key)
if ONLY != 'cards': man['skins'] = list(SKINS.keys())

# alpha layers (white, alpha = the layer)
if ONLY == 'cards': HAIRZONE = None
def save_alpha(name, a):
    if ONLY == 'cards': return
    a = np.clip(a, 0, 1)
    im = np.zeros((S, S, 4), np.uint8); im[..., :3] = 255; im[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(im, 'RGBA').save(os.path.join(OUT, name), optimize=True)


# hair density on the scalp: the photo pattern, filled out (it is sparse where the painted hair was thin)
if ONLY == 'cards': pattern = np.zeros((S, S), np.float32); HAIRZONE = np.zeros((S, S), np.float32)
pat = np.clip(pattern * 0.75 + 0.35 * blur(pattern, 3) + 0.15, 0, 1)
zone = np.clip(blur(HAIRZONE, 1.5), 0, 1)
save_alpha('hl_scalp.png', pat * zone)
save_alpha('hl_reced.png', pat * zone * np.clip(reced / np.maximum(scalp, 1e-3), 0, 1) * np.where(scalp > 0.05, 1, 0.6))
thin = pat * zone * (0.45 + 0.55 * (rng.random((S, S)) > 0.35))
save_alpha('hl_thin.png', blur(thin, 0.6))
# stubble: fine dark dots (hair cut flush at the skin), denser on the chin and upper lip
dots = (rng.random((S, S)) > 0.55).astype(np.float32)
dots = np.clip(blur(dots, 0.9) * 1.6, 0, 1)   # fine and soft: a shadow with grain, not pepper
shade = blur(beard, 2.5)
save_alpha('hl_beard.png', np.clip(dots * 0.6 + 0.4, 0, 1) * shade)
save_alpha('hl_must.png', np.clip(dots * 0.6 + 0.45, 0, 1) * blur(must, 2))
save_alpha('hl_ruddy.png', blur(rud, 6) * COV)

# eyes: one eye of each texture, the iris centred
EYES = {'brown': 'brown_eye.png', 'brownlight': 'brownlight_eye.png', 'blue': 'lightblue_eye.png', 'deepblue': 'deepblue_eye.png',
        'green': 'green_eye.png', 'grey': 'grey_eye.png', 'bluegreen': 'bluegreen_eye.png', 'ice': 'ice_eye.png'}
eye_done = []
for k, f in (EYES.items() if ONLY != 'cards' else []):
    p = os.path.join(SYS, 'eyes/materials', f)
    if not os.path.exists(p): continue
    im = Image.open(p).convert('RGB')
    a = np.asarray(im, np.float32)
    # the pupil of the top-right eye: the darkest blob in that quadrant
    q = a[:512, 512:].sum(2)
    sm = blur(q, 6)
    y, x = np.unravel_index(np.argmin(sm), sm.shape)
    cx, cy = 512 + x, y
    R = 232   # the crop: the iris (~116 px radius) at about half the eyeball's front
    crop = im.crop((cx - R, cy - R, cx + R, cy + R)).resize((256, 256), Image.LANCZOS)
    crop.save(os.path.join(OUT, 'eye_%s.jpg' % k), quality=92)
    eye_done.append(k)
if eye_done: man['eyes'] = eye_done
print('eyes', eye_done)


def grey_card(src, dst, size, gain=1.0):
    """a card texture made grey and bright (the material colour tints it), alpha kept"""
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im, np.float32) / 255
    rgb, al = a[..., :3], a[..., 3]
    lum = rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11
    sel = al > 0.5
    ref = np.percentile(lum[sel], 92) if sel.any() else 0.5
    # tamed contrast: painted highlights would turn into white paper once tinted
    g = np.clip(0.36 + 0.56 * (lum / max(ref, 1e-3)) ** 1.15, 0, 1) * gain
    out = np.stack([g, g, g, al], -1)
    # bleed colour into the transparent texels so mipmaps don't fringe dark
    rgbm = out[..., :3] * al[..., None]
    bl, bw = blur(rgbm, 4), blur(al, 4)
    fill = bl / np.maximum(bw, 1e-3)[..., None]
    out[..., :3] = np.where(al[..., None] > 0.02, out[..., :3], np.clip(fill, 0, 1))
    Image.fromarray((out * 255).astype(np.uint8), 'RGBA').resize((size, size), Image.LANCZOS).save(dst, optimize=True)


HAIR = {'short': 'short02/short02_diffuse.png', 'crew': 'short04/short04_diffuse.png', 'shaggy': 'short03/short03_diffuse.png',
        'ponytail': 'ponytail01/ponytail01_diffuse.png', 'bob': 'bob02/bob02_diffuse.png'}
for k, f in HAIR.items():
    grey_card(os.path.join(SYS, 'hair', f), os.path.join(OUT, 'hair_%s.png' % k), 512)
for k, f in (('bushy', 'eyebrow009/eyebrow009.png'), ('male', 'eyebrow012/eyebrow012.png'), ('female', 'eyebrow001/eyebrow001.png'), ('thin', 'eyebrow010/eyebrow010.png')):
    grey_card(os.path.join(SYS, 'eyebrows', f), os.path.join(OUT, 'brow_%s.png' % k), 256)
for k, f in (('male', 'eyelashes01/eyelashes01.png'), ('female', 'eyelashes02/eyelashes02.png')):
    im = Image.open(os.path.join(SYS, 'eyelashes', f)).convert('RGBA').resize((256, 256), Image.LANCZOS)
    im.save(os.path.join(OUT, 'lash_%s.png' % k), optimize=True)

# beard strands: short curly strands in clumps, mostly running down but leaning and curling, light at the tips
B = 256
acc_a = np.zeros((B, B), np.float32); acc_c = np.zeros((B, B), np.float32)
for clump in range(240):
    cx, cy = rng.random() * B, rng.random() * B
    lean = (rng.random() - 0.5) * 1.3
    for i in range(18):
        x, y = cx + rng.normal(0, 5), cy + rng.normal(0, 5)
        L = 10 + rng.random() * 26
        ang = math.pi / 2 + lean + rng.normal(0, 0.25)
        curl = rng.normal(0, 0.03)
        g = 0.45 + rng.random() * 0.45
        n = int(L * 1.5)
        for k in range(n):
            t = k / n
            a_ = ang + curl * k
            x += math.cos(a_) * 0.67; y += math.sin(a_) * 0.67
            xi, yi = int(x) % B, int(y) % B
            al = 0.95 * (1 - t * 0.55)
            if al > acc_a[yi, xi]: acc_a[yi, xi] = al; acc_c[yi, xi] = 0.62 + 0.38 * g * (0.8 + 0.25 * t)
acc_a = np.clip(blur(acc_a, 0.45) * 1.9, 0, 1)
col = acc_c / np.maximum(blur((acc_c > 0).astype(np.float32), 0.45) * 1.0, 0.3)
fill = blur(acc_c, 3) / np.maximum(blur((acc_c > 0).astype(np.float32), 3), 1e-3)
colr = np.where(acc_c > 0, acc_c, fill)
colr = np.clip(blur(colr, 0.4), 0, 1)
bimg = np.stack([colr, colr, colr, acc_a], -1)
Image.fromarray((np.clip(bimg, 0, 1) * 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'beard.png'), optimize=True)

# beard and moustache cards: four clumps of strands side by side (each 128 x 256: the root along the top, the strands
# drawing together and thinning toward a tapered tip at the bottom), a little wave, light and dark hairs mixed
CW, CH = 128, 256
cards = np.zeros((CH, CW * 4, 4), np.float32)
for v in range(4):
    acc_a = np.zeros((CH, CW), np.float32); acc_c = np.zeros((CH, CW), np.float32)
    n = 230 + v * 30
    for i in range(n):
        # strands of uneven length, drawing only slightly together: a ragged hem, not a point
        x0 = CW * (0.08 + 0.84 * rng.random()); y0 = rng.random() * 14
        L = CH * (0.4 + 0.58 * rng.random() ** 0.7)
        tipx = x0 + (CW / 2 - x0) * 0.22 + (rng.random() - 0.5) * 10
        ph, amp = rng.random() * 6.28, 1 + rng.random() * 3
        g = 0.55 + rng.random() * 0.45
        steps = int(L)
        for k in range(steps):
            t = k / steps
            x = x0 + (tipx - x0) * (t ** 1.3) + amp * math.sin(ph + t * 5) * t
            y = y0 + t * L
            xi, yi = int(x), int(y)
            if 0 <= xi < CW and 0 <= yi < CH:
                a = 0.9 * (1 - t ** 2.5 * 0.85)
                if a > acc_a[yi, xi]: acc_a[yi, xi] = a; acc_c[yi, xi] = g * (0.8 + 0.3 * t)
    acc_a = np.clip(blur(acc_a, 0.5) * 1.8, 0, 1)
    fillc = blur(acc_c, 3) / np.maximum(blur((acc_c > 0).astype(np.float32), 3), 1e-3)
    col = np.clip(np.where(acc_c > 0, acc_c, fillc), 0, 1)
    cards[:, v * CW:(v + 1) * CW, 0] = col; cards[:, v * CW:(v + 1) * CW, 1] = col; cards[:, v * CW:(v + 1) * CW, 2] = col
    cards[:, v * CW:(v + 1) * CW, 3] = acc_a
Image.fromarray((np.clip(cards, 0, 1) * 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'beardcards.png'), optimize=True)

json.dump(man, open(os.path.join(OUT, 'heads.json'), 'w'), indent=1)
print('done')
