"""r12-toys2: public/assets/models/tourist/critters.glb, the FEARSOME CRITTERS (BUSHED BOBBLERS series 2) for the game.

Packs the ten faceted figures (critter.py -> _build/critters/<id>_game.glb: toy2_<id>_body, toy2_<id>_mov with its
origin on the gimmick's pivot) at the series-1 scale, and builds the packaging round them like ../bobblers/assemble.py:
the blind box (toy2_box: five faces of the printed atlas from packaging2.py, kraft inside), its lid hinged on the back
top edge (toy2_lid), the foil bag in two halves that tear (toy2_foil_a / toy2_foil_b); and the display stand the series
gets in the tourist centre (toy2_stand: a spruce-green cabinet with its printed apron, a front ledge for the boxes, a
three-step riser for the samples, a back board) with its header card (toy2_card: the GG-style banner), and the spots
src/game/blindbox/critters.ts places things on (toy2_spot_boxes, toy2_spot_step_0..2; stand-local, the stand's foot on
the origin, its front toward -Y here, +Z in the game).
    python3 tools/blender/toys/critters/packaging2.py && blender -b -P tools/blender/toys/critters/assemble2.py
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

BUILD = os.path.join(HERE, '..', '_build', 'critters')
IDS = ['hodag', 'squonk', 'agropelter', 'teakettler', 'wasset', 'hoopsnake', 'hound', 'gouger', 'nessie', 'hidebehind']
SCALE = 0.92  # the series-1 scale: a figure about 10 cm tall, in its 11 cm box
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


def mat(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    lin = lambda c: (c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731  (sRGB in, linear for Blender)
    p.inputs['Base Color'].default_value = tuple(lin(c / 255) for c in rgb) + (1,)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    return m


# ------------------------------------------------------------------ the box: the printed atlas (2048 x 1024)
def face(name, V, px, W=2048, H=1024):
    """a quad with its corners (bottom-left, bottom-right, top-right, top-left of the print) on the atlas rectangle px"""
    x0, y0, x1, y1 = px
    u0, u1 = (x0 + 2) / W, (x1 - 2) / W
    v0, v1 = 1 - (y1 - 2) / H, 1 - (y0 + 2) / H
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
for o in faces:  # outward normals
    c = np.mean([v.co for v in o.data.vertices], axis=0)
    if np.dot(np.array(o.data.polygons[0].normal), c - np.array([0, 0, BH / 2])) < 0:
        o.data.flip_normals()
bx = tkit.obj_join(faces, 'toy2_box')
def nearest(m):  # r12-toys2: the print is pixel type on whole texels (PNG): magnify it Nearest, like series 1's box
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.interpolation = 'Closest'
    return m


pmat = nearest(tkit.image_mat('toy2_print', os.path.join(BUILD, 'box_print.png'), 0.55))
kraft = mat('toy2_kraft', (72, 44, 22), 0.92)
tkit.assign(bx, pmat)
bx.data.materials.append(kraft)
sol = bx.modifiers.new('s', 'SOLIDIFY')
sol.thickness = 0.0012
sol.offset = -1
sol.material_offset = 1
sol.material_offset_rim = 1
tk.apply(bx)
lid = face('toy2_lid', [(-x, -BD, 0), (x, -BD, 0), (x, 0, 0), (-x, 0, 0)], (0, 760, 264, 1024))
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

# ------------------------------------------------------------------ the foil bag (green-tinted foil: the series colour)
W_ = 48
rng = np.random.default_rng(7)
crk = np.zeros((W_, W_))
for _ in range(60):
    a, c0 = rng.uniform(0, math.pi), rng.uniform(0, W_, 2)
    yy, xx = np.mgrid[0:W_, 0:W_]
    d = (xx - c0[0]) * math.cos(a) + (yy - c0[1]) * math.sin(a)
    crk += np.clip(1 - np.abs(d) / rng.uniform(0.6, 1.6), 0, 1) * np.sign(d + 1e-6) * rng.uniform(0.1, 0.3)
crk = np.clip(0.72 + crk * 0.5, 0.35, 1.0)
img = bpy.data.images.new('toy2_foil_crinkle', W_, W_)
px = np.ones((W_, W_, 4))
px[..., 0] = crk * 0.62
px[..., 1] = crk * 0.80
px[..., 2] = crk * 0.70
img.pixels = px.ravel().tolist()
img.file_format = 'PNG'
img.filepath_raw = os.path.join(BUILD, 'toy2_foil_crinkle.png')
img.save()
foil_m = tkit.image_mat('toy2_foil', os.path.join(BUILD, 'toy2_foil_crinkle.png'), 0.25, metal=1.0)
for k, (z0, z1) in enumerate(((0.0, 0.05), (0.05, 0.1))):
    rings = []
    for z in np.linspace(z0, z1, 4):
        tcrimp = min(z, 0.1 - z) / 0.012
        rings.append({'c': (0, 0, z), 'w': 0.06 * min(1, 0.35 + tcrimp), 'h': max(0.001, 0.014 * min(1, tcrimp)), 'e': 2.2})
    o = tk.loft(f'toy2_foil_{"ab"[k]}', rings, n=10, up=(0, 1, 0), cap0='flat' if k == 0 else None, cap1=None if k == 0 else 'flat')
    V = tk.verts(o)
    V[:, 1] += 0.0012 * np.sin(V[:, 0] * 700 + V[:, 2] * 300)
    tk.set_verts(o, V)
    uvl = o.data.uv_layers.new(name='UVMap')
    for li, l in enumerate(o.data.loops):
        co = o.data.vertices[l.vertex_index].co
        uvl.data[li].uv = (co.x / 0.06 + 0.5 + (0.5 if co.y > 0 else 0), co.z / 0.1)
    tkit.assign(o, foil_m)
    out.append(o)

# ------------------------------------------------------------------ the display stand and its header card
SW, SD, TOP = 0.50, 0.40, 0.60          # the cabinet: width, depth, top
STEP = [(0.0, 0.065, 0.84), (0.065, 0.13, 0.91), (0.13, 0.195, 0.98)]   # the riser: y0, y1, top
green = mat('toy2_spruce', (30, 58, 44), 0.55)
dark = mat('toy2_spruce_dark', (18, 34, 26), 0.6)
gold = mat('toy2_gold', (200, 162, 74), 0.35, 0.6)
cream = mat('toy2_cream', (239, 228, 196), 0.6)
parts = []
cab = tk.rbox('cab', (SW, SD, TOP - 0.05), (0, 0, 0.05 + (TOP - 0.05) / 2), bevel=0.008, segs=1)
tkit.assign(cab, green)
kick = tk.rbox('kick', (SW + 0.02, SD + 0.02, 0.05), (0, 0, 0.025), bevel=0.004, segs=1)
tkit.assign(kick, dark)
rim = tk.rbox('rim', (SW + 0.016, SD + 0.016, 0.022), (0, 0, TOP - 0.011), bevel=0.004, segs=1)
tkit.assign(rim, gold)
parts += [cab, kick, rim]
for i, (y0, y1, zt) in enumerate(STEP):
    s = tk.rbox(f'step{i}', (SW - 0.02, y1 - y0, zt - TOP), (0, (y0 + y1) / 2, (TOP + zt) / 2), bevel=0.004, segs=1)
    tkit.assign(s, green if i % 2 == 0 else dark)
    lip = tk.rbox(f'lip{i}', (SW - 0.018, 0.006, 0.012), (0, y0 + 0.003, zt - 0.006), bevel=0.0, segs=0)
    tkit.assign(lip, gold)
    parts += [s, lip]
CH = SW * 1120 / 1280
back = tk.rbox('backboard', (SW + 0.02, 0.014, STEP[-1][2] + CH + 0.02 - TOP), (0, 0.207, (TOP + STEP[-1][2] + CH + 0.02) / 2), bevel=0.004, segs=1)
tkit.assign(back, dark)
crest = tk.rbox('crest', (SW + 0.03, 0.03, 0.03), (0, 0.207, STEP[-1][2] + CH + 0.035), bevel=0.006, segs=1)
tkit.assign(crest, gold)
parts += [back, crest]
amat = nearest(tkit.image_mat('toy2_apron', os.path.join(BUILD, 'apron.png'), 0.6))
ap = tkit.card('apron', SW - 0.05, SW - 0.05, amat, at=(0, -SD / 2 - 0.001, 0.05 + (TOP - 0.05) / 2))
parts.append(ap)
stand = tkit.obj_join(parts, 'toy2_stand')
out.append(stand)
bmat = nearest(tkit.image_mat('toy2_banner', os.path.join(BUILD, 'banner.png'), 0.6))
card = tkit.card('toy2_card', SW - 0.02, CH - 0.02, bmat, at=(0, 0.1995, STEP[-1][2] + CH / 2 + 0.01))
out.append(card)
# the spots (the game reads their positions)
for name, p in [('toy2_spot_boxes', (0, -0.10, TOP))] + [(f'toy2_spot_step_{i}', (0, (y0 + y1) / 2, zt)) for i, (y0, y1, zt) in enumerate(STEP)]:
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = p
    out.append(e)

print('tris', {o.name: tk.tri_count(o) for o in out if o.type == 'MESH'})
tkit.export(out, 'critters.glb')

# ------------------------------------------------------------------ a look: the stand dressed as the game dresses it
figs = {}
for o in out:
    if o.name.startswith('toy2_') and (o.name.endswith('_body') or o.name.endswith('_mov')):
        figs.setdefault(o.name.split('_')[1], []).append(o)
samples = [i for i in IDS if i != 'hidebehind']
for k, fid in enumerate(samples):
    r, c = k // 3, k % 3
    y0, y1, zt = STEP[r]
    for o in figs.get(fid, []):
        o.location = o.location + type(o.location)(((c - 1) * 0.15, (y0 + y1) / 2, zt + 0.001))
for k in range(12):
    col, row, lay = k % 3, (k // 3) % 2, k // 6
    b = bx.copy()
    b.data = bx.data
    bpy.context.scene.collection.objects.link(b)
    b.location = ((col - 1) * 0.082, -0.10 + (row - 0.5) * 0.082, TOP + lay * 0.111)
for o in figs.get('hidebehind', []):
    o.location = o.location + type(o.location)((0.42, -0.2, 0.0))
lid.location = (0.55, -0.2, BH)
bx.location = (0.55, -0.2 + y, 0)
lid.location = (0.55, -0.2 + y, BH)
tkit.preview(os.path.join(BUILD, 'assemble_look.png'), cam=((0.9, -2.0, 1.3), (0.05, 0, 0.75)), res=(1100, 1200), lens=50, samples=24)
