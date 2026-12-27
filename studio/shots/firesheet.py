"""Lays the pictures of the little fire out for the app: python3 studio/shots/firesheet.py <folder of campfire.py> <public/films/cast>"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import zoom

src, to = Path(sys.argv[1]), Path(sys.argv[2]); k = np.load(src / 'fire.npy').astype(np.float32); n, _, w, h = k.shape; a, b, top = round(w * .19), round(w * .81), round(h * .80); k = k[:, :, a:b, :top]; W, H = 176, 384
# A flame ends softly at the edges of its picture, and never at a line.
x, y = np.linspace(-1, 1, b - a), np.linspace(0, 1, top); k *= (np.clip((1 - np.abs(x)) / .12, 0, 1)[None, None, :, None] * np.clip((1 - y) / .2, 0, 1)[None, None, None, :]); sheet = Image.new('RGB', (W * 8, H * 8))
for i, q in enumerate(k): q = np.stack([zoom(c, (W / c.shape[0], H / c.shape[1]), order=3) for c in q]); q = np.clip(q, 0, None) * np.array((1.05, .80, .62))[:, None, None]; p = (1 - np.exp(-q * .8)).transpose(2, 1, 0)[::-1]; sheet.paste(Image.fromarray((np.sqrt(np.clip(p, 0, 1)) * 255 + .5).astype(np.uint8)), (W * (i % 8), H * (i // 8)))
sheet.save(to / 'full/campfire.webp', quality=88, method=6); sheet.resize((W * 4, H * 4), Image.LANCZOS).save(to / 'small/campfire.webp', quality=86, method=6)
print('metres wide', 1.15 * (b - a) / w, 'high', 1.15 / w * top)
