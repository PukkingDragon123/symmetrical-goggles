# r7-faces pass 2: clothing detail textures from Poly Haven fabric scans (CC0, ~27 cm tiles).
#   python3 tools/blender/heads/make_cloth_textures.py <dir of Poly Haven 1k diffuse jpgs> public/assets/humans
# Each scan becomes a seamless 256 px grey detail tile (luminance about its mean, so the game tints it with the
# garment's colour; the flannel plaid is drawn from the look's sett and multiplied with the poplin tile).
import sys, os
import numpy as np
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]
MAP = {'denim': 'denim_fabric_05', 'denimlight': 'denim_fabric_03', 'knit': 'knitted_fleece', 'jersey': 'cotton_jersey',
       'waffle': 'waffle_pique_cotton', 'linen': 'rough_linen', 'canvas': 'hessian_230', 'leather': 'brown_leather',
       'wool': 'caban', 'poplin': 'stretch_poplin', 'herringbone': 'poly_wool_herringbone', 'hide': 'fabric_leather_02'}
for k, f in MAP.items():
    im = Image.open(os.path.join(SRC, f + '.jpg')).convert('RGB')
    w, h = im.size; s = min(w, h)
    im = im.crop((0, 0, s, s)).resize((256, 256), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    L = a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
    m = L.mean()
    # contrast kept but centred: mean 0.78, clipped highlights
    g = np.clip(0.78 + (L - m) * min(14.0, max(1.0, 0.07 / max(float(L.std()), 1e-4))), 0.25, 1.0)
    Image.fromarray((g * 255).astype(np.uint8), 'L').save(os.path.join(OUT, 'cloth_%s.jpg' % k), quality=90)
    print(k, round(float(L.std()), 3))

# the bare skin of the body (hands, forearms under rolled sleeves, the chest in an open collar): each MakeHuman
# skin photo at 1024 px in its own UV layout (the body keeps the base mesh's UVs)
if len(sys.argv) > 3:
    SYS = sys.argv[3]
    SK = {'young_m_light': 'young_caucasian_male/young_lightskinned_male_diffuse.png', 'middle_m_light': 'middleage_caucasian_male/middleage_lightskinned_male_diffuse.png',
          'old_m_light': 'old_caucasian_male/old_lightskinned_male_diffuse.png', 'young_f_light': 'young_caucasian_female/young_lightskinned_female_diffuse.png',
          'middle_f_light': 'middleage_caucasian_female/middleage_lightskinned_female_diffuse.png', 'old_f_light': 'old_caucasian_female/old_lightskinned_female_diffuse.png',
          'young_m_medium': 'young_asian_male/young_lightskinned_male_diffuse3.png', 'young_f_medium': 'young_asian_female/young_lightskinned_female_diffuse3.png',
          'middle_m_dark': 'middleage_african_male/middleage_darkskinned_male_diffuse.png', 'middle_f_dark': 'middleage_african_female/middleage_darkskinned_female_diffuse.png'}
    for k, f in SK.items():
        Image.open(os.path.join(SYS, 'skins', f)).convert('RGB').resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, 'body_%s.jpg' % k), quality=86)
        print('body skin', k)
