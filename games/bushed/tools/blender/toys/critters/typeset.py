"""r12-toys2: set a line of text in a real typeface (PIL) and save the ink mask as .npy.

Blender's bundled Python has no PIL, so critter.py runs this with the system python3:
    python3 typeset.py "<text>" <font.ttf> <px> <out.npy>
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

s, font, px, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
f = ImageFont.truetype(font, px)
l, t, r, b = f.getbbox(s)
im = Image.new('L', (r - l + 4, b - t + 4), 0)
ImageDraw.Draw(im).text((2 - l, 2 - t), s, font=f, fill=255)
np.save(out, np.asarray(im) > 127)
