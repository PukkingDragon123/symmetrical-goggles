"""Type as geometry, for Blender scripts (r12-fonts: real OFL type; it was pixel-font quads in round 11).

    import pxgeo
    o = pxgeo.words('DONS · DONATIONS', 'silkb', px=0.006, at=(0, -0.12, 1.2))       # a flat decal facing -Y
    o = pxgeo.words('PHOTO ICI', 'ggd', width=0.5, plane='up', at=(0, -0.3, 0.04))    # lying on the ground, reads from -Y

The owner, round 12: "only normal, professional, non-pixel fonts". The letters are Blender text objects set in the game's
real typefaces (src/places/tools/print/realtype.py, all SIL OFL 1.1), as static instances cut by tools/fonts/static_font.py
(Blender's FreeType text drops glyphs from variable fonts), converted to a mesh. The round-11 face names still pick the
stand-in face and, with px, the cap height the pixel face had:

  face            real face                  caps (font px)      face      real face             caps
  silkb / ps2p    Inter 700, caps            5 / 7               ggd       Lilita One            16
  silk            Inter 560                  5                   tiny5i    Caveat 700            10
  micro           Oswald 600                 5                   j10 / j15 Oswald 600            10 / 15
  realtype role names also work: sign (Overpass 700), display (Source Serif 4 650), slab (Alfa Slab One), hand, big, label

Size: px (metres per old font pixel: cap = caps x px), or the width / cap height it must fill; maxw squeezes it to fit.
depth > 0 extrudes the letters (raised cast or routed type), standing proud of the surface toward -Y.
"""
import os
import subprocess

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, 'static_font.py')

# face: (realtype family, weight, optical size, upper-case?)
REAL = {'silkb': ('inter', 700, 18, True), 'ps2p': ('inter', 700, 18, False), 'silk': ('inter', 560, 18, False),
        'label': ('inter', 700, 18, True), 'micro': ('oswald', 600, None, False), 'j10': ('oswald', 600, None, False),
        'j15': ('oswald', 600, None, False), 'big': ('oswald', 600, None, False), 'ggd': ('lilita', None, None, False),
        'toy': ('lilita', None, None, False), 'tiny5i': ('caveat', 700, None, False), 'hand': ('caveat', 700, None, False),
        'sign': ('overpass', 700, None, False), 'display': ('serif', 650, 24, False), 'slab': ('alfa', None, None, False)}
CAPS = {'silkb': 5, 'silk': 5, 'micro': 5, 'ps2p': 7, 'j10': 10, 'j15': 15, 'ggd': 16, 'tiny5i': 10}
_files, _caps = {}, {}


def font_file(face):
    """the static TTF standing in for a face (made once by tools/fonts/static_font.py with the system python3)"""
    fam, w, o, _ = REAL.get(face, REAL['silk'])
    key = (fam, w, o)
    if key not in _files:
        args = ['python3', '-I', STATIC, fam, '-' if w is None else str(w)] + ([str(o)] if o else [])
        _files[key] = subprocess.run(args, check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1]
    return _files[key]


def _text_mesh(s, path, extrude=0.0, align='m'):
    """the text as a mesh at Blender text size 1 (reads +X, up +Y, baseline at y = 0, extruded +-extrude along Z)"""
    cu = bpy.data.curves.new('pxwords_tmp', 'FONT')
    cu.body = s
    cu.size = 1.0
    cu.extrude = extrude
    cu.align_x = {'l': 'LEFT', 'm': 'CENTER', 'r': 'RIGHT'}[align]
    cu.align_y = 'BOTTOM_BASELINE'
    cu.resolution_u = 5
    cu.font = bpy.data.fonts.load(path, check_existing=True)
    ob = bpy.data.objects.new('pxwords_tmp', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return me


def _verts(me):
    P = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get('co', P)
    return P.reshape(-1, 3)


def cap_height(face):
    """the cap height of a face at Blender text size 1 (an H, measured)"""
    path = font_file(face)
    if path not in _caps:
        me = _text_mesh('H', path)
        _caps[path] = float(_verts(me)[:, 1].max())
        bpy.data.meshes.remove(me)
    return _caps[path]


def words(s, face='silkb', px=None, width=None, height=None, at=(0, 0, 0), plane='front', yaw=0.0, depth=0.0, align='m',
          mat=None, name='pxwords', maxw=None):
    """One mesh of the text s. Size: px (metres per old font pixel), or the width / cap height it must fill; maxw caps the
    width. plane 'front' = upright, facing -Y (the model's front); 'up' = lying flat, facing +Z, read from -Y. yaw turns
    it about Z (deg)."""
    fam, _, _, upper = REAL.get(face, REAL['silk'])
    if upper:
        s = s.upper()
    if fam == 'overpass':
        s = s.replace('·', '∙')
    path = font_file(face)
    capH = cap_height(face)
    me = _text_mesh(s, path, 0.0, align)
    P = _verts(me)
    Wm = float(P[:, 0].max() - P[:, 0].min()) if len(P) else 1.0
    if px is not None:
        sc = CAPS.get(face, 10) * px / capH
    elif width:
        sc = width / Wm
    else:
        sc = height / capH
    if maxw and Wm * sc > maxw:
        sc = maxw / Wm
    if depth:  # rebuild extruded, now that the scale is known (Blender extrudes +-extrude about the curve plane)
        bpy.data.meshes.remove(me)
        me = _text_mesh(s, path, depth / 2 / sc, align)
        P = _verts(me)
    # (x, y, z) -> (x, -z - depth / 2, y) scaled: a +90 deg turn about X, the letter faces toward -Y at y = -depth
    Q = np.stack([P[:, 0] * sc, -P[:, 2] * sc - depth / 2, P[:, 1] * sc], 1)
    if plane == 'up':  # rotate -90 about X: the face looks up, the top of the letters points +Y
        Q = np.stack([Q[:, 0], Q[:, 2], -Q[:, 1]], 1)
    if yaw:
        c, s_ = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        Q = np.stack([c * Q[:, 0] - s_ * Q[:, 1], s_ * Q[:, 0] + c * Q[:, 1], Q[:, 2]], 1)
    Q += np.asarray(at, float)
    me.vertices.foreach_set('co', Q.ravel())
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=sc * 1e-4)
    bm.to_mesh(me)
    bm.free()
    me.name = name
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat is not None:
        o.data.materials.clear()
        o.data.materials.append(mat)
    o['px_size'] = sc * capH / CAPS.get(face, 10)
    o['px_box'] = (Wm * sc, capH * sc)
    return o
