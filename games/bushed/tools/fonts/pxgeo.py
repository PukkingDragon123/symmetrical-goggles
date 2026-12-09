"""r11-toys: pixel-art type as geometry, for Blender scripts (no vector font anywhere: the owner, round 11).

    import pxgeo
    o = pxgeo.words('DONS · DONATIONS', 'silkb', px=0.006, at=(0, -0.12, 1.2))       # a flat decal facing -Y
    o = pxgeo.words('PHOTO ICI', 'ggd', width=0.5, plane='up', at=(0, -0.3, 0.04))    # lying on the ground, reads from -Y

The text comes from tools/fonts/pxfont.py (bitmaps baked from OFL pixel faces into pxfonts.json, GG Display from
gg_display.py). Each run of lit pixels becomes one quad (runs that repeat on the next row merge into one taller quad),
so a line of type costs about a hundred triangles. depth > 0 extrudes the letters (raised cast or routed type).
"""
import os
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pxfont  # noqa: E402


def rects(m):
    """Lit pixels of a bool mask (rows, cols; row 0 on top) as rectangles (x0, y0, x1, y1), greedy in rows."""
    H, W = m.shape
    out, live = [], {}
    for y in range(H):
        runs, x = [], 0
        while x < W:
            if m[y, x]:
                x0 = x
                while x < W and m[y, x]:
                    x += 1
                runs.append((x0, x))
            else:
                x += 1
        nxt = {}
        for r in runs:
            nxt[r] = live.pop(r) if r in live else y
        for (x0, x1), y0 in live.items():
            out.append((x0, y0, x1, y))
        live = nxt
    for (x0, x1), y0 in live.items():
        out.append((x0, y0, x1, H))
    return out


def mask(s, face):
    return pxfont.mask(s, face)


def words(s, face='silkb', px=None, width=None, height=None, at=(0, 0, 0), plane='front', yaw=0.0, depth=0.0, align='m',
          mat=None, name='pxwords'):
    """One mesh of the text s. Size: px (metres per font pixel), or the width / cap height it must fill. plane 'front'
    = upright, facing -Y (the model's front); 'up' = lying flat, facing +Z, read from -Y. yaw turns it about Z (deg)."""
    m = mask(s, face)
    H, W = m.shape
    if px is None:
        px = width / W if width else height / H
    ox = {'l': 0.0, 'm': W / 2, 'r': W}[align]
    V, F = [], []
    for x0, y0, x1, y1 in rects(m):
        a = [((x0 - ox) * px, 0.0, (H - y1) * px), ((x1 - ox) * px, 0.0, (H - y1) * px),
             ((x1 - ox) * px, 0.0, (H - y0) * px), ((x0 - ox) * px, 0.0, (H - y0) * px)]
        b = len(V)
        V += a
        F.append((b, b + 1, b + 2, b + 3))
        if depth:  # raised letters: the four sides back to the surface (no back face)
            V += [(x, depth, z) for x, _, z in a]
            for i in range(4):
                j = (i + 1) % 4
                F.append((b + 4 + i, b + 4 + j, b + j, b + i))
    P = np.asarray(V, float).reshape(-1, 3)
    if depth:
        P[:, 1] -= depth  # the letter faces stand proud of the surface at y = -depth
    if plane == 'up':  # rotate -90 about X: the face looks up, the top of the letters points +Y
        P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)
    if yaw:
        c, s_ = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        P = np.stack([c * P[:, 0] - s_ * P[:, 1], s_ * P[:, 0] + c * P[:, 1], P[:, 2]], 1)
    P += np.asarray(at, float)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in P], [], F)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=px * 1e-3)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat is not None:
        o.data.materials.append(mat)
    o['px_size'] = px
    o['px_box'] = (W * px, H * px)
    return o
