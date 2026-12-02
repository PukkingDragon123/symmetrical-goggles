# The American black bear: WildMesh_3D's "Realistic Animated Bear 3D Model" (Sketchfab, CC-BY 4.0), rebaked onto
# the game's cervid-style rig (same bone names as the deer and moose), recoloured from the source's brown bear to a
# black bear (near-black coat, tan muzzle, dark bead eyes), one 2048x1024 atlas, ~25 named clips.
#   blender -b --python bear.py -- <downloads dir> <out dir>
# downloads dir holds <uid>/sketchfab_<uid>/scene.gltf (python -m lowpix sketchfab fetch <uid> -o <dir>/<uid>).
import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import common as C
import numpy as np
from mathutils import Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
DL, OUT = argv[0], argv[1]
UID = 'bffc3c87d2d148ff8533e1cc8a11c9f1'
WITHERS = 0.86
BONES = [('root', 'RigRoot'), ('pelvis', 'RigPelvis'), ('spine1', 'RigSpine1'), ('spine2', 'RigSpine2'), ('chest', 'RigChest'),
         ('neck1', 'RigNeck1'), ('neck2', 'RigNeck2'), ('head', 'RigHead'), ('jaw', 'RigJaw'),
         ('ear_a', 'RigRigLEar1'), ('ear_b', 'RigRigREar1'), ('lid_a', 'RigLEyelid'), ('lid_b', 'RigREyelid'),
         ('tail1', 'RigTail1'), ('tail2', 'RigTail2'),
         ('hl1_a', 'RigLBLeg1'), ('hl2_a', 'RigLBLeg2'), ('hf_a', 'RigLBLegAnkle'), ('ht_a', 'RigLBLegDigit11'),
         ('hl1_b', 'RigRBLeg1'), ('hl2_b', 'RigRBLeg2'), ('hf_b', 'RigRBLegAnkle'), ('ht_b', 'RigRBLegDigit11'),
         ('sc_a', 'RigLFLegCollarbone'), ('fl1_a', 'RigLFLeg1'), ('fl2_a', 'RigLFLeg2'), ('ff_a', 'RigLFLegAnkle'), ('ft_a', 'RigLFLegDigit11'),
         ('sc_b', 'RigRFLegCollarbone'), ('fl1_b', 'RigRFLeg1'), ('fl2_b', 'RigRFLeg2'), ('ff_b', 'RigRFLegAnkle'), ('ft_b', 'RigRFLegDigit11')]
# game clip <- source action (loop?)
CLIPS = [('idle', 'Stand_Idle_01', 1), ('idle2', 'Stand_Idle_02', 1), ('alert', 'Stand_Breathing_01', 1), ('eat', 'Stand_Eating_01', 1),
         ('walk', 'Walk', 1), ('amble', 'WalkSlow', 1), ('sneak', 'Sneak', 1), ('trot', 'Trot', 1), ('run', 'Run', 1), ('sprint', 'Sprint', 1),
         ('rise', 'Trans_Stand_to_StandHind', 0), ('stand', 'StandHind_Idle_01', 1), ('stand2', 'StandHind_Breathing_01', 1), ('drop', 'Trans_StandHind_to_Stand', 0),
         ('sitdown', 'Trans_Stand_to_Sitting', 0), ('sit', 'Sitting_Idle_01', 1), ('getup', 'Trans_Sitting_to_Stand', 0),
         ('liedown', 'Trans_Stand_to_Lying', 0), ('lie', 'Lying_Idle_01', 1), ('sleep', 'Lying_Breathing_01', 1), ('rise_lie', 'Trans_Lying_to_Stand', 0),
         ('huff', 'StandAngry_Breathing_01', 1), ('bluff', 'Trans_Stand_to_StandAngry', 0), ('swat', 'Attack_StandAngry_01_High', 0),
         ('charge', 'Attack_Run_01_AttackF', 0), ('flinch', 'Hit_Stand_F01', 0), ('death', 'Death_Stand_R01', 0), ('turnL', 'Trans_TurnL', 0), ('turnR', 'Trans_TurnR', 0)]

BLACK = [(0, (0.010, 0.009, 0.009)), (0.35, (0.026, 0.022, 0.02)), (0.7, (0.06, 0.052, 0.046)), (1, (0.15, 0.13, 0.115))]
TAN = [(0, (0.06, 0.04, 0.025)), (0.4, (0.2, 0.13, 0.075)), (0.75, (0.36, 0.25, 0.15)), (1, (0.5, 0.38, 0.26))]


def keep_pink(fn):
    """recolour the fur, but keep the tongue, gums and pads (saturated reds and pinks) as they are"""
    def g(a):
        out = fn(a)
        rgb = a[..., :3]
        mx, mn = rgb.max(axis=2), rgb.min(axis=2)
        pink = ((rgb[..., 0] > rgb[..., 1] * 1.25) & (mx - mn > 0.12)).astype(np.float32)[..., None]
        pink = C._blur(pink, 1.5)
        out[..., :3] = out[..., :3] * (1 - pink) + rgb * pink
        return out
    return g


def head_fn(a):
    # a black coat with the tan muzzle: the source's nose points to the image's left (u small); blend tan in there
    black = C.realify(BLACK, soft=2.5, keep_hue=0.1, fur=0.18, streak=(1, 7))(a)
    tan = C.realify(TAN, soft=2.5, keep_hue=0.15, fur=0.14, streak=(1, 7), seed=3)(a)
    h, w = a.shape[:2]
    u = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    m = np.clip((0.36 - u) / 0.12, 0, 1) * np.clip((v - 0.35) / 0.1, 0, 1) * np.clip((0.86 - v) / 0.1, 0, 1)
    out = black * (1 - m) + tan * m
    # the nose leather stays near black
    lum = a[..., :3].mean(axis=2, keepdims=True)
    nose = (lum < 0.12).astype(np.float32) * (u < 0.2)
    out[..., :3] = out[..., :3] * (1 - nose) + np.array([0.02, 0.018, 0.018]) * nose
    return out


def mouth_fn(a):
    # the eyeball (bottom-left circle) and the bead (bottom middle): dark glossy beads, the teeth and gums as they are
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    out = a.copy()
    for cx, cy, r in ((0.17, 0.2, 0.17), (0.43, 0.1, 0.09)):   # rows bottom-up (img_array)
        d = np.sqrt((xx / w - cx) ** 2 + (yy / h - cy) ** 2) / r
        m = np.clip((1.0 - d) / 0.12, 0, 1)[..., None]
        bead = np.array([0.025, 0.02, 0.018], np.float32) * (1 + 0.6 * np.clip(1 - d, 0, 1)[..., None])
        out[..., :3] = out[..., :3] * (1 - m) + bead * m
    return out


def post(col, sd, nrm):
    # eye shine (R) and gloss on the two eye circles of the mouth sheet at (1792, 0, 256, 256)
    x0, y0, s = 1792, 0, 256
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    for cx, cy, r in ((0.17, 0.2, 0.17), (0.43, 0.1, 0.09)):
        d = np.sqrt((xx / s - cx) ** 2 + (yy / s - cy) ** 2) / r
        m = (d < 1).astype(np.float32)
        sd[y0:y0 + s, x0:x0 + s, 0] = np.maximum(sd[y0:y0 + s, x0:x0 + s, 0], m)
        sd[y0:y0 + s, x0:x0 + s, 1] = sd[y0:y0 + s, x0:x0 + s, 1] * (1 - m) + 0.12 * m


C.reset()
arm, meshes, fps = C.load(os.path.join(DL, UID, f'sketchfab_{UID}', 'scene.gltf'))
meshes = [o for o in meshes if o.type == 'MESH' and o.data.materials and len(o.data.materials) and o.find_armature()]
print('meshes', [o.name for o in meshes])
ref = (C.action('Stand_Idle_01'), 0)
arm.animation_data.action = ref[0]; C.set_frame(0)
dg = bpy.context.evaluated_depsgraph_get()
pts = []
for o in meshes:
    me = o.evaluated_get(dg).to_mesh()
    pts += [tuple(o.matrix_world @ v.co) for v in me.vertices]
    o.evaluated_get(dg).to_mesh_clear()
P = np.array(pts)
chest = (arm.matrix_world @ arm.pose.bones[C.find_bone(arm, 'RigChest')].matrix).translation
pelvis = (arm.matrix_world @ arm.pose.bones[C.find_bone(arm, 'RigPelvis')].matrix).translation
zmin = P[:, 2].min()
band = P[np.abs(P[:, 1] - chest.y) < 0.06 * (P[:, 1].max() - P[:, 1].min())]
top = band[:, 2].max()
s = WITHERS / (top - zmin)
cy = (chest.y + pelvis.y) / 2
T = Matrix.Scale(s, 4) @ Matrix.Translation((0, -cy, -zmin))
print('scale', s, 'withers src', top - zmin)
a_left = (arm.matrix_world @ arm.pose.bones[C.find_bone(arm, 'RigRigLEar1')].matrix).translation.x > 0
keep = [((n[:-2] + ('L' if (n.endswith('_a')) == a_left else 'R')) if n.endswith(('_a', '_b')) else n, C.find_bone(arm, sb)) for n, sb in BONES]
clips = [dict(name=n, action=C.action(a), loop=bool(l)) for n, a, l in CLIPS]
ao, outs, acts = C.rebake(arm, meshes, keep, ref, clips, T, src_fps=fps, name='bear', anchor='pelvis')
mats = {}
for o in outs:
    for sl in o.material_slots:
        mats[sl.material.name] = sl.material
print('materials', list(mats))
layout = {'Material_003': (0, 0, 1024, 1024), 'Material_001': (1024, 0, 768, 768), 'Material_002': (1792, 0, 256, 256)}
rough = {'Material_003': 0.88, 'Material_001': 0.84, 'Material_002': 0.5}
recolor = {'Material_003': keep_pink(C.realify(BLACK, soft=2.5, keep_hue=0.1, fur=0.2, streak=(1, 9))), 'Material_001': keep_pink(head_fn), 'Material_002': mouth_fn}
mat = C.atlas(outs, layout, (2048, 1024), os.path.join(OUT, '_tex'), 'bear', rough=rough, recolor=recolor, post=post)
body = C.join(outs, 'bear_body')
tris = C.finish_mesh(body, mat, 1.0)
C.limit_weights(body)
C.drop_source([ao, body])
lo, hi = C.bbox([body])
dims = {'withers': WITHERS, 'length': hi.y - lo.y, 'height': hi.z - lo.z, 'width': hi.x - lo.x}
print('bear tris', tris, 'dims', dims)
C.export(ao, body, os.path.join(OUT, 'bear', 'bear.glb'), acts)
C.write_meta(os.path.join(OUT, 'bear', 'bear.json'), {'tris': tris, 'bones': len(ao.data.bones), 'dims': dims, 'clips': [a.name for a in acts]})
