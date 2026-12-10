"""r12-fonts: a line of real type as a coverage mask, for Blender-side painters (Blender's Python has no PIL).

    python3 -I tools/fonts/realmask.py <face> <cap px> <out.npy> <text>

face is a round-11 pixel face name (ggd, silkb, silk, ...; mapped as in tools/fonts/realtext.py) or a realtype role
(toy, label, small, sign, display, hand, ...). The mask is antialiased coverage 0..1 (float16, rows x cols), set by
src/places/tools/print/realtype.py in the game's OFL faces with the line's cap height at <cap px>.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import realtext as T  # noqa: E402


def coverage(s, face, cap_px):
    role, kk = T._f(face)
    k = cap_px / T.RT.FACES[role][2]
    m = np.asarray(T.RT.mask(s, role, k).im, dtype=np.float32) / 255.0
    r, c = np.where(m > 0.02)
    if not len(r):
        return m
    p = max(2, int(cap_px * 0.06))  # cropped to the ink, a little room for a drop shadow
    return np.pad(m[r.min():r.max() + 1, c.min():c.max() + 1], p)


if __name__ == '__main__':
    face, cap, out, text = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
    np.save(out, coverage(text, face, cap).astype(np.float16))
    print(out)
