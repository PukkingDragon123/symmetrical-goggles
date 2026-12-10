"""r11-toys: public/assets/models/tourist/bobble.glb from the GG-style BUSHED BOBBLERS (blender -b -P this).

Packs the nine faceted figures (bobble.py -> _build/bobblers/<id>_game.glb: bb_<id>_body, bb_<id>_head with its origin
on the neck spring) at the series' scale, and builds the packaging round them: the blind box (bb_box, five faces of the
printed atlas from packaging.py, kraft inside), its lid flap hinged on the back top edge (bb_lid), the foil bag in two
halves that tear across the middle (bb_foil_a / bb_foil_b) and the counter's display card (bb_card: the GG-style
banner on a kraft easel). Node names are what src/game/blindbox and src/places/tourist expect.
    python3 tools/blender/toys/bobblers/packaging.py && blender -b -P tools/blender/toys/bobblers/assemble.py
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tourist'))
import tk  # noqa: E402
import tkit  # noqa: E402

BUILD = os.path.join(HERE, '..', '_build', 'bobblers')
IDS = ['gerard', 'odile', 'doug', 'jojo', 'lucien', 'hollis', 'esko', 'megan', 'bigfoot']
SCALE = 0.92  # the GG figures come out 11 cm tall: 10 cm, so a figure fits its 11 cm box with the foil round it
BW, BD, BH = 0.075, 0.075, 0.11

tkit.reset()
out = []
# ------------------------------------------------------------------ the figures
for fid in IDS:
    p = os.path.join(BUILD, f'{fid}_game.glb')
    if not os.path.exists(p):
        print('MISSING', p)
        continue
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    for o in set(bpy.data.objects) - before:
        if o.type != 'MESH':
            continue
        o.data.transform(Matrix.Scale(SCALE, 4))
        o.location = o.location * SCALE
        out.append(o)
        print(fid, o.name, tk.tri_count(o), tuple(round(v, 4) for v in o.location))


# ------------------------------------------------------------------ the box: the printed atlas (2048 x 1024)
def face(name, V, px):
    """a quad with its corners mapped (by vertex, in V's order: bottom-left, bottom-right, top-right, top-left of the
    print) to the atlas rectangle px = (x0, y0, x1, y1) in pixels (y down)"""
    x0, y0, x1, y1 = px
    u0, u1 = (x0 + 2) / 2048, (x1 - 2) / 2048
    v0, v1 = 1 - (y1 - 2) / 1024, 1 - (y0 + 2) / 1024
    o = tk.from_pydata(name, V, [[0, 1, 2, 3]])
    uvl = o.data.uv_layers.new(name='UVMap')
    corner = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for li in o.data.polygons[0].loop_indices:
        uvl.data[li].uv = corner[o.data.loops[li].vertex_index]
    return o


x, y = BW / 2, BD / 2
SIDE = lambda i: (i * 512, 0, (i + 1) * 512, 750)  # noqa: E731  front, right, back, left
faces = [face('f', [(-x, -y, 0), (x, -y, 0), (x, -y, BH), (-x, -y, BH)], SIDE(0)),
         face('r', [(x, -y, 0), (x, y, 0), (x, y, BH), (x, -y, BH)], SIDE(1)),
         face('b', [(x, y, 0), (-x, y, 0), (-x, y, BH), (x, y, BH)], SIDE(2)),
         face('l', [(-x, y, 0), (-x, -y, 0), (-x, -y, BH), (-x, y, BH)], SIDE(3)),
         face('bt', [(-x, y, 0), (x, y, 0), (x, -y, 0), (-x, -y, 0)], (272, 760, 536, 1024))]
for o in faces:  # outward normals (from_pydata may have turned a loop round)
    c = np.mean([v.co for v in o.data.vertices], axis=0)
    if np.dot(np.array(o.data.polygons[0].normal), c - np.array([0, 0, BH / 2])) < 0:
        o.data.flip_normals()
bx = tkit.obj_join(faces, 'bb_box')
pmat = tkit.image_mat('bb_print', os.path.join(BUILD, 'box_print.png'), 0.55)
for _n in pmat.node_tree.nodes:  # r12-snacks: the box print is pixel type on whole texels: magnify it Nearest
    if _n.type == 'TEX_IMAGE':
        _n.interpolation = 'Closest'
kraft = bpy.data.materials.new('bb_kraft')
kraft.use_nodes = True
kp = kraft.node_tree.nodes['Principled BSDF']
kp.inputs['Base Color'].default_value = (0.28, 0.17, 0.08, 1)
kp.inputs['Roughness'].default_value = 0.92
tkit.assign(bx, pmat)
bx.data.materials.append(kraft)
sol = bx.modifiers.new('s', 'SOLIDIFY')
sol.thickness = 0.0012
sol.offset = -1
sol.material_offset = 1
sol.material_offset_rim = 1
tk.apply(bx)
# the lid: hinged on the back top edge, lying flat over the opening, its print up (front edge toward -Y)
lid = face('bb_lid', [(-x, -BD, 0), (x, -BD, 0), (x, 0, 0), (-x, 0, 0)], (0, 760, 264, 1024))
if lid.data.polygons[0].normal.z < 0:
    lid.data.flip_normals()
tkit.assign(lid, pmat)
lid.data.materials.append(kraft)
sol = lid.modifiers.new('s', 'SOLIDIFY')
sol.thickness = 0.0012
sol.offset = -1
sol.material_offset = 1
sol.material_offset_rim = 1
tk.apply(lid)
lid.location = (0, y, BH)
out += [bx, lid]

# ------------------------------------------------------------------ the foil bag (low poly: the crinkle is in its little map)
W_ = 48
rng = np.random.default_rng(5)
crk = np.zeros((W_, W_))
for _ in range(60):  # creases: random straight folds, a light and a dark side
    a, c0 = rng.uniform(0, math.pi), rng.uniform(0, W_, 2)
    yy, xx = np.mgrid[0:W_, 0:W_]
    d = (xx - c0[0]) * math.cos(a) + (yy - c0[1]) * math.sin(a)
    crk += np.clip(1 - np.abs(d) / rng.uniform(0.6, 1.6), 0, 1) * np.sign(d + 1e-6) * rng.uniform(0.1, 0.3)
crk = np.clip(0.72 + crk * 0.5, 0.35, 1.0)
img = bpy.data.images.new('bb_foil_crinkle', W_, W_)
px = np.ones((W_, W_, 4))
px[..., 0] = crk * 0.80
px[..., 1] = crk * 0.82
px[..., 2] = crk * 0.86
img.pixels = px.ravel().tolist()
img.file_format = 'PNG'
img.filepath_raw = os.path.join(BUILD, 'bb_foil_crinkle.png')
img.save()
foil_m = tkit.image_mat('bb_foil', os.path.join(BUILD, 'bb_foil_crinkle.png'), 0.25, metal=1.0)
for k, (z0, z1) in enumerate(((0.0, 0.05), (0.05, 0.1))):
    rings = []
    for z in np.linspace(z0, z1, 4):
        tcrimp = min(z, 0.1 - z) / 0.012
        rings.append({'c': (0, 0, z), 'w': 0.06 * min(1, 0.35 + tcrimp), 'h': max(0.001, 0.014 * min(1, tcrimp)), 'e': 2.2})
    o = tk.loft(f'bb_foil_{"ab"[k]}', rings, n=10, up=(0, 1, 0), cap0='flat' if k == 0 else None, cap1=None if k == 0 else 'flat')
    V = tk.verts(o)
    V[:, 1] += 0.0012 * np.sin(V[:, 0] * 700 + V[:, 2] * 300)
    tk.set_verts(o, V)
    uvl = o.data.uv_layers.new(name='UVMap')
    for li, l in enumerate(o.data.loops):
        co = o.data.vertices[l.vertex_index].co
        uvl.data[li].uv = (co.x / 0.06 + 0.5 + (0.5 if co.y > 0 else 0), co.z / 0.1)
    tkit.assign(o, foil_m)
    out.append(o)

# ------------------------------------------------------------------ the display card: the banner on a kraft easel
CW = 0.25
CH = CW * 560 / 640
bmat = tkit.image_mat('bb_banner', os.path.join(BUILD, 'banner.png'), 0.6)
for _n in bmat.node_tree.nodes:  # r12-snacks: the card too
    if _n.type == 'TEX_IMAGE':
        _n.interpolation = 'Closest'
card = tkit.card('bb_card', CW, CH, bmat, at=(0, 0, CH / 2))
back = tk.rbox('cardback', (CW + 0.004, 0.003, CH + 0.004), (0, 0.0018, CH / 2), bevel=0.0, segs=0)
tkit.assign(back, kraft)
strut = tk.rbox('strut', (0.05, 0.003, CH * 0.8), (0, 0, 0), bevel=0.0, segs=0)
tk.rotate(strut, -28, 'X')
tk.move(strut, (0, 0.05, CH * 0.36))
tkit.assign(strut, kraft)
cardo = tkit.obj_join([card, back, strut], 'bb_card')
tk.rotate(cardo, -10, 'X')  # leaning back on its strut
out.append(cardo)

print('tris', {o.name: tk.tri_count(o) for o in out})
tkit.export(out, 'bobble.glb')
# a look: the line-up, the box, the card
for i, o in enumerate([o for o in out if o.name.endswith('_body')]):
    for oo in out:
        if oo.name.startswith(o.name[:-5]):
            oo.location.x += (i - 4) * 0.07
bx.location = (0.4, 0, 0)
lid.location = (0.4, y, BH)
cardo.location = (-0.45, 0.05, 0)
for o in [o for o in out if o.name.startswith('bb_foil')]:
    o.location = (0.55, 0, 0)
tkit.preview(os.path.join(BUILD, 'assemble_look.png'), cam=((0.0, -1.25, 0.32), (0.0, 0, 0.07)), res=(1600, 700), lens=50, samples=24)
