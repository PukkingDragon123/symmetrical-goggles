# r10-humans: a 3.5 lb felling axe for BUSHED (Grandpa's axe), modelled in code for Blender 4.2 (run headless):
#   /usr/local/bin/blender -b -P games/bushed/tools/felling_axe.py -- games/bushed/public/assets/models/felling_axe.glb [preview.png]
#   then: python3 games/bushed/tools/gen_prop_meta.py
# Forged head: a flat poll with chamfered rim, an eye (the handle shows through it at the top with a hardwood wedge
# and a round steel wedge), cheeks that taper and flare into a curved bit with a beard, the last centimetre ground
# bright to a bevelled edge. Curved hickory handle: a throat under the head, a gentle S, a palm swell and a fawn-foot
# knob, its grain along the length. Blender: Z up (the handle), the bit toward -Y (glTF +Z), X the thickness.
import bpy, bmesh, math, sys
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/felling_axe.glb'
PREVIEW = argv[1] if len(argv) > 1 else None
rng = np.random.default_rng(1977)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)

# ------------------------------------------------------------------ dimensions (metres)
L = 0.66                 # handle length (knob to the top of the eye)
EYE_A, EYE_B = 0.0128, 0.0215   # the eye's half width (x) and half length (y)
HEAD_TOP = 0.656         # top of the head at the eye
HEAD_H = 0.073           # head height at the eye / poll
POLL_Y = 0.050           # poll face
EYE_FRONT = -EYE_B - 0.004
EDGE_Y = -0.124          # bit edge (at its middle)
T_EYE = 0.0195           # half thickness at the eye

# ------------------------------------------------------------------ textures (numpy -> Blender images)
def noise2(h, w, scale, seed, octaves=4):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh, gw = max(2, int(h / scale) + 2), max(2, int(w / scale) + 2)
        g = r.random((gh, gw))
        ys = np.linspace(0, gh - 1.001, h); xs = np.linspace(0, gw - 1.001, w)
        y0 = ys.astype(int); x0 = xs.astype(int); fy = smooth(ys - y0)[:, None]; fx = smooth(xs - x0)[None, :]
        a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
        out += amp * (a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy)
        tot += amp; amp *= 0.5; scale = max(1, scale / 2)
    return out / tot

def make_image(name, rgb):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=False)
    px = np.ones((h, w, 4), dtype=np.float32)
    # stored linear in Blender; our arrays are sRGB 0..1
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    px[:, :, :3] = lin[::-1]   # Blender images start at the bottom row
    img.pixels.foreach_set(px.ravel())
    img.file_format = 'JPEG'
    img.pack()
    return img

# handle: u around (0..1), v along the length (0 = knob .. 1 = top); 256 x 1024
HW, HH = 256, 1024
u = np.linspace(0, 1, HW, endpoint=False)[None, :]
v = np.linspace(0, 1, HH)[:, None]
# hickory: creamy sapwood with reddish-brown heartwood streaks running the length, fine dark grain lines, pores
heart = smooth((noise2(HH, HW, 64, 3, 3) - 0.42) * 4)
heart = np.maximum(heart, smooth((np.sin(u * 2 * math.pi * 1 + 0.6) - 0.55) * 3) * 0.5)  # a heartwood band round the back
grain_phase = u * 2 * math.pi * 9 + 2.2 * noise2(HH, HW, 120, 5, 3) * 2 * math.pi + v * 3.0
lines = (0.5 + 0.5 * np.sin(grain_phase)) ** 10
fine = (0.5 + 0.5 * np.sin(u * 2 * math.pi * 31 + 4 * noise2(HH, HW, 40, 7, 2))) ** 6
pores = (noise2(HH, HW, 3, 11, 1) > 0.83) * 1.0
sap = np.array([0.86, 0.76, 0.58]); hw_ = np.array([0.62, 0.42, 0.26])
col = sap[None, None, :] * (1 - heart[..., None] * 0.35) + hw_[None, None, :] * (heart[..., None] * 0.35)
col *= (1 - 0.09 * lines - 0.05 * fine - 0.04 * pores)[..., None]
col *= (0.94 + 0.08 * noise2(HH, HW, 16, 13, 3))[..., None]
# linseed-oiled and handled: darker and warmer at the grip and the throat, grime in the knob
grip = smooth((0.34 - np.abs(v - 0.2)) / 0.16) * 0.22 + smooth((0.05 - v) / 0.05) * 0.18 + smooth((v - 0.86) / 0.1) * 0.16
col = col * (1 - grip[..., None]) + (col * np.array([0.62, 0.48, 0.34]))[..., :] * grip[..., None]
handle_img = make_image('hickory', np.clip(col, 0, 1))

# head: planar side projection, u along the head (poll .. edge), v up; 512 x 512
SW_ = 512
hu = np.linspace(0, 1, SW_)[None, :]; hv = np.linspace(0, 1, SW_)[:, None]
scale_n = noise2(SW_, SW_, 48, 21, 4)
blotch = noise2(SW_, SW_, 14, 23, 3)
forge = np.array([0.5, 0.505, 0.525]) * (0.8 + 0.4 * scale_n[..., None])        # blue-grey forge scale (lit matte in game, no env: 0.3 read coal black)
forge = forge + np.array([0.09, 0.085, 0.08]) * smooth((blotch - 0.55) * 5)[..., None]   # greyer, worn patches
hammer = noise2(SW_, SW_, 6, 25, 1)
forge *= (0.92 + 0.16 * smooth((hammer - 0.5) * 3))[..., None]                     # hammer facets
rust = smooth((noise2(SW_, SW_, 20, 27, 4) - 0.66) * 7)
forge = forge * (1 - 0.55 * rust[..., None]) + np.array([0.36, 0.2, 0.11]) * 0.55 * rust[..., None]
# the ground bevel: bright steel along the bit (u > EDGE_U), with grinding scratches, the transition ragged
EDGE_U = 0.845 + 0.03 * (noise2(SW_, SW_, 30, 29, 2) - 0.5)
bright = smooth((hu - EDGE_U) / 0.025)
scratch = (0.5 + 0.5 * np.sin(hv * 2 * math.pi * 140 + hu * 30 + 6 * noise2(SW_, SW_, 8, 31, 2))) ** 4
steel = np.array([0.8, 0.81, 0.82]) * (0.85 + 0.15 * scratch[..., None]) * (0.92 + 0.1 * scale_n[..., None])
hcol = forge * (1 - bright[..., None]) + steel * bright[..., None]
# the poll: battered, a little lighter where it has been used as a hammer
hcol += np.array([0.05, 0.05, 0.05]) * smooth((0.05 - hu) / 0.05)[..., None] * hammer[..., None]
# a maker's stamp, faint, on the cheek (a little oval)
st = ((hu - 0.48) / 0.06) ** 2 + ((hv - 0.55) / 0.09) ** 2
hcol *= (1 - 0.25 * ((st > 0.7) & (st < 1.0)))[..., None]
head_img = make_image('forged', np.clip(hcol, 0, 1))

def material(name, img, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = 0.0
    return m

M_HEAD = material('axe_head', head_img, 0.42)
M_HANDLE = material('axe_handle', handle_img, 0.62)

# ------------------------------------------------------------------ the handle (a loft along z)
def handle_centre(z):
    # a gentle S: straight through the eye, bowing back (toward the poll, +y) along the middle, the knob end forward
    t = z / L
    y = 0.007 * math.sin(math.pi * min(1, max(0, (t - 0.08) / 0.8))) - 0.011 * smooth(np.array((0.2 - t) / 0.2)).item()
    return 0.0, y

# (t along the handle, half width x, half depth y, knob's forward reach)
PROFILE = [
    (0.000, 0.0085, 0.0130, 0.000),
    (0.006, 0.0135, 0.0215, 0.003),
    (0.018, 0.0158, 0.0255, 0.006),   # fawn-foot knob
    (0.040, 0.0148, 0.0222, 0.003),
    (0.070, 0.0128, 0.0180, 0.000),   # neck above the knob
    (0.160, 0.0142, 0.0202, 0.000),   # palm swell
    (0.300, 0.0137, 0.0195, 0.000),
    (0.550, 0.0130, 0.0186, 0.000),
    (0.780, 0.0124, 0.0180, 0.000),   # throat
    (0.860, 0.0122, 0.0182, 0.000),
    (0.880, EYE_A * 1.00, EYE_B * 0.96, 0.000),   # shoulder into the eye
    (0.905, EYE_A, EYE_B, 0.000),
    (1.000, EYE_A, EYE_B, 0.000),
]
def prof(t):
    for i in range(len(PROFILE) - 1):
        a, b = PROFILE[i], PROFILE[i + 1]
        if t <= b[0]:
            f = (t - a[0]) / (b[0] - a[0])
            f = f * f * (3 - 2 * f)
            return [a[k] + (b[k] - a[k]) * f for k in range(1, 4)]
    return list(PROFILE[-1][1:])

NU = 28
bm = bmesh.new()
uvl = bm.loops.layers.uv.new('UVMap')
rows = []
ts = sorted(set([round(i / 56, 6) for i in range(57)] + [p[0] for p in PROFILE] + [0.003, 0.012, 0.028]))
top_z = HEAD_TOP + 0.004
for t in ts:
    z = t * top_z
    a, b, knob = prof(t)
    cx, cy = handle_centre(z)
    ring = []
    for k in range(NU):
        ang = 2 * math.pi * k / NU
        c, s = math.cos(ang), math.sin(ang)
        # an oval, a little egg-shaped: the front (bit side, -y) edge fuller, the back slimmer; the knob reaches forward
        ex = 2.3
        x = a * math.copysign(abs(c) ** (2 / ex), c)
        yy = b * math.copysign(abs(s) ** (2 / ex), s)
        if s < 0: yy *= 1.04; yy -= knob * (-s)
        ring.append(bm.verts.new((cx + x, cy + yy, z)))
    rows.append((ring, z))
bm.verts.ensure_lookup_table()
for r in range(len(rows) - 1):
    A, B = rows[r][0], rows[r + 1][0]
    va, vb = rows[r][1] / top_z, rows[r + 1][1] / top_z
    for k in range(NU):
        k2 = (k + 1) % NU
        f = bm.faces.new((A[k], A[k2], B[k2], B[k]))
        us = [k / NU, (k + 1) / NU, (k + 1) / NU, k / NU]
        vs = [va, va, vb, vb]
        for lp, uu, vv in zip(f.loops, us, vs): lp[uvl].uv = (uu, vv)
# end caps: the knob's butt (a shallow dome) and the top in the eye (flat, with the wedge kerf as its own strip)
def cap(ring, z, dz, v0):
    cx = sum(p.co.x for p in ring) / len(ring); cy = sum(p.co.y for p in ring) / len(ring)
    c = bm.verts.new((cx, cy, z + dz))
    for k in range(NU):
        k2 = (k + 1) % NU
        f = bm.faces.new((ring[k2], ring[k], c) if dz < 0 else (ring[k], ring[k2], c))
        for lp in f.loops:
            p = lp.vert.co
            lp[uvl].uv = (0.5 + (p.x - cx) * 6, v0 + (p.y - cy) * 3)
cap(rows[0][0], rows[0][1], -0.003, 0.02)
cap(rows[-1][0], rows[-1][1], 0.0, 0.985)
bm.normal_update()
me = bpy.data.meshes.new('handle')
bm.to_mesh(me); bm.free()
handle = bpy.data.objects.new('handle', me)
handle.data.materials.append(M_HANDLE)
scene.collection.objects.link(handle)
for p in handle.data.polygons: p.use_smooth = True

# the wedges in the eye's top: a hardwood wedge along the eye's length and a round steel wedge across it
def box(name, mat, cx, cy, cz, hx, hy, hz, uv_box):
    bm2 = bmesh.new(); uvl2 = bm2.loops.layers.uv.new('UVMap')
    bmesh.ops.create_cube(bm2, size=1.0)
    for vv in bm2.verts: vv.co.x = cx + vv.co.x * 2 * hx; vv.co.y = cy + vv.co.y * 2 * hy; vv.co.z = cz + vv.co.z * 2 * hz
    for f in bm2.faces:
        for lp in f.loops: lp[uvl2].uv = (uv_box[0] + (lp.vert.co.x - cx + lp.vert.co.y - cy) * 4, uv_box[1])
    me2 = bpy.data.meshes.new(name); bm2.to_mesh(me2); bm2.free()
    o = bpy.data.objects.new(name, me2); o.data.materials.append(mat); scene.collection.objects.link(o)
    return o
cxe, cye = handle_centre(top_z)
wedge = box('wedge', M_HANDLE, cxe, cye, top_z + 0.0006, 0.0016, EYE_B * 0.92, 0.0012, (0.08, 0.92))
bm3 = bmesh.new(); uvl3 = bm3.loops.layers.uv.new('UVMap')
bmesh.ops.create_cone(bm3, cap_ends=True, segments=12, radius1=0.0042, radius2=0.0038, depth=0.0024)
for vv in bm3.verts: vv.co.z += top_z + 0.0010; vv.co.y += cye + 0.0
for f in bm3.faces:
    for lp in f.loops: lp[uvl3].uv = (0.93, 0.6)
me3 = bpy.data.meshes.new('steel_wedge'); bm3.to_mesh(me3); bm3.free()
steel_wedge = bpy.data.objects.new('steel_wedge', me3); steel_wedge.data.materials.append(M_HEAD); scene.collection.objects.link(steel_wedge)

# ------------------------------------------------------------------ the head (a loft from the poll to the edge)
ZC = HEAD_TOP - HEAD_H / 2
NY, NV = 34, 18
Y_SPAN = POLL_Y - EDGE_Y

def section(s, w):
    """s: 0 at the poll .. 1 at the edge (middle), w: -1 bottom .. 1 top -> (y, z, half thickness, squareness)"""
    # where the cheek starts (just ahead of the eye)
    s_eye = (POLL_Y - EYE_FRONT) / Y_SPAN
    q = max(0.0, (s - s_eye) / (1 - s_eye))           # 0 at the eye front .. 1 at the edge
    # side profile: the bit flares up a little and down into a beard, the edge itself a convex curve
    top = HEAD_TOP + 0.010 * q ** 2.0
    bot = HEAD_TOP - HEAD_H - 0.036 * q ** 1.8
    z = bot + (top - bot) * (w * 0.5 + 0.5)
    hh = (top - bot) / 2
    # the edge's curve: the middle reaches furthest
    edge_y = EDGE_Y - 0.002 + 0.006 * w * w
    y = POLL_Y + (EYE_FRONT - POLL_Y) * (s / s_eye) if s < s_eye else EYE_FRONT + (edge_y - EYE_FRONT) * q
    # thickness: full round the eye, the cheeks taper (slightly convex) to the bevel, the last 9 mm ground to an edge
    t = T_EYE
    if q > 0:
        t = T_EYE * (1 - q) ** 1.05 * (1 + 0.18 * math.sin(math.pi * q) ** 1.2)
        dist_to_edge = abs(y - edge_y)
        if dist_to_edge < 0.009: t = min(t, 0.0005 + (0.0032 - 0.0005) * dist_to_edge / 0.009)
    # the poll: a slightly smaller face (chamfered rim)
    if s < 0.035: t *= 0.88 + 0.12 * (s / 0.035)
    sq = 6.0 if q <= 0 else 6.0 - 3.0 * min(1, q * 1.3)
    return y, z, max(t, 0.0004), sq, hh

ss = [0.0, 0.006, 0.018, 0.035] + [0.035 + (1 - 0.035) * (i / (NY - 1)) ** 0.9 for i in range(1, NY)]
ws = [-1 + 2 * (j / (NV - 1)) for j in range(NV)]
bm = bmesh.new(); uvh = bm.loops.layers.uv.new('UVMap')
grid = []   # grid[i][j] = (left vert (-x), right vert (+x))
for s in ss:
    row = []
    for w in ws:
        y, z, t, sq, hh = section(s, w)
        # a superellipse across the height: flat-ish faces, rounded top / bottom (the chamfers)
        xx = t * (1 - abs(w) ** sq) ** (1 / sq) if abs(w) < 1 else 0.0
        if s < 0.035: z = ZC + (z - ZC) * (0.9 + 0.1 * s / 0.035)  # poll chamfer, top and bottom
        xx = max(xx, 0.00025)
        row.append((bm.verts.new((-xx, y, z)), bm.verts.new((xx, y, z))))
    grid.append(row)
U0, U1 = EDGE_Y - 0.006, POLL_Y
V0, V1 = HEAD_TOP - HEAD_H - 0.04, HEAD_TOP + 0.015
def huv(p): return ((U1 - p.y) / (U1 - U0), (p.z - V0) / (V1 - V0))
def face(vs):
    f = bm.faces.new(vs)
    for lp in f.loops: lp[uvh].uv = huv(lp.vert.co)
    return f
for i in range(len(ss) - 1):
    for j in range(NV - 1):
        a, b, c, d = grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]
        face((a[1], b[1], c[1], d[1]))            # +x cheek
        face((d[0], c[0], b[0], a[0]))            # -x cheek
# top and bottom strips (join the two sides along w = +-1) and the edge
for i in range(len(ss) - 1):
    a, b = grid[i][NV - 1], grid[i + 1][NV - 1]
    face((a[0], b[0], b[1], a[1]))
    a, b = grid[i][0], grid[i + 1][0]
    face((a[1], b[1], b[0], a[0]))
for j in range(NV - 1):
    a, d = grid[-1][j], grid[-1][j + 1]
    face((a[1], d[1], d[0], a[0]))
    # the poll face
    a, d = grid[0][j], grid[0][j + 1]
    face((a[0], d[0], d[1], a[1]))
bm.normal_update()
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('head'); bm.to_mesh(me); bm.free()
head = bpy.data.objects.new('body', me)
head.data.materials.append(M_HEAD)
scene.collection.objects.link(head)
# smooth, but keep the poll's rim, the edge and the chamfer lines crisp (auto smooth by angle)
for p in head.data.polygons: p.use_smooth = True
bpy.context.view_layer.objects.active = head
head.select_set(True)
try:
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
except Exception:
    pass
head.select_set(False)

# ------------------------------------------------------------------ root, recentre (x / z bounds centred, y = 0 at the lowest point in glTF)
root = bpy.data.objects.new('felling_axe', None)
SRC = 'games/bushed/tools/felling_axe.py (Blender, BUSHED r10)'
root['source'] = SRC
scene.collection.objects.link(root)
objs = [head, handle, wedge, steel_wedge]
mn = np.array([1e9] * 3); mx = -mn
for o in objs:
    for vv in o.data.vertices:
        co = np.array(vv.co[:]); mn = np.minimum(mn, co); mx = np.maximum(mx, co)
off = np.array([-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2]])
for o in objs:
    for vv in o.data.vertices: vv.co = (vv.co.x + off[0], vv.co.y + off[1], vv.co.z + off[2])
    o.parent = root
    o['source'] = SRC   # (gen_prop_meta.py reads the first node's extras)
print('AXE size', (mx - mn).round(4).tolist(), 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs))

# apply the smooth-by-angle modifier if Blender added one
for o in objs:
    for m in list(o.modifiers):
        bpy.context.view_layer.objects.active = o
        try: bpy.ops.object.modifier_apply(modifier=m.name)
        except Exception as e: print('modifier', e)

bpy.ops.object.select_all(action='DESELECT')
for o in objs + [root]: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                          export_image_format='JPEG', export_jpeg_quality=90, export_normals=True, export_texcoords=True,
                          export_materials='EXPORT', export_extras=True, export_cameras=False, export_lights=False)
print('AXE wrote', OUT)

if PREVIEW:
    # a quick look: Cycles on the CPU, three views
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 24; scene.cycles.device = 'CPU'
    scene.render.resolution_x = 900; scene.render.resolution_y = 900
    world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.58, 0.6, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(30)); scene.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam
    import mathutils
    views = [('side', (0.55, 0.0, 0.40), (0, 0, 0.36), 0.78), ('head', (0.24, -0.10, 0.70), (0, 0, 0.60), 0.27), ('top', (0.10, 0.12, 0.88), (0, 0, 0.62), 0.20)]
    base = PREVIEW[:-4]
    for name, pos, look, ortho in views:
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
        cam.location = pos
        d = mathutils.Vector(look) - mathutils.Vector(pos)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = base + '_' + name + '.png'
        bpy.ops.render.render(write_still=True)
