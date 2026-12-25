"""Turns what was drawn for a shot into files for the app: python3 studio/shots/print.py <folder with .exr> <out folder> [share of the size]"""
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import FOUND  # noqa: E402
from lab import haze, negative  # noqa: E402

HERE, OUT = Path(sys.argv[1]), Path(sys.argv[2]); SHARE = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
OUT.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(1)
#: The fire is drawn with lamps of 600 million watts. This makes it as bright as it looks next to the evening.
FIRE = .0773


def logged(light):
    v = np.log2(1 + 16 * np.clip(light, 0, 48)) / 9.5868
    return np.clip(v * 255 + rng.uniform(0, 1, v.shape), 0, 255).astype(np.uint8)


def write(name, light, alpha=None, quality=90, share=1.0):
    h, w = light.shape[:2]; size = (round(w * SHARE * share / 4) * 4, round(h * SHARE * share / 4) * 4)
    if size != (w, h): light = cv2.resize(light, size, interpolation=cv2.INTER_AREA); alpha = None if alpha is None else cv2.resize(alpha, size, interpolation=cv2.INTER_AREA)
    a = logged(light)
    if alpha is not None: a = np.dstack([a, np.clip(alpha * 255 + .5, 0, 255).astype(np.uint8)])
    Image.fromarray(a).save(OUT / f'{name}.webp', quality=quality, method=5, exact=True, alpha_quality=90); print(name, a.shape, (OUT / f'{name}.webp').stat().st_size // 1024, 'KB')


for name in ('fire', 'high'):
    f = HERE / f'{name}.exr'
    if f.exists():
        pool = HERE / 'pool.exr'  # Where water stands goes along with the fire.
        light = np.minimum(negative(str(f))[0] * FIRE, 40); write(name, light, cv2.resize(np.clip(negative(str(pool))[0][:, :, 0], 0, 1), light.shape[1::-1], interpolation=cv2.INTER_AREA) if pool.exists() and name == 'fire' else None, quality=88)
f = HERE / 'plate.exr'
if f.exists():
    light, z, _ = negative(str(f)); near = negative(str(HERE / 'near.exr'))[2] if (HERE / 'near.exr').exists() else (z < 40).astype(np.float32)
    write('plate', haze(light, z, (.42, .30, .31)), near, quality=93)
f = HERE / 'around.exr'
if f.exists():
    a = np.roll(negative(str(f))[0], -negative(str(f))[0].shape[1] // 4, axis=1); a = cv2.resize(a, (int(1024 * SHARE), int(512 * SHARE)), interpolation=cv2.INTER_AREA)
    # The sun is far brighter than anything on a plate, so this one is written down more coarsely.
    v = np.log2(1 + 16 * np.clip(a, 0, 200)) / 11.6444; Image.fromarray(np.clip(v * 255 + rng.uniform(0, 1, v.shape), 0, 255).astype(np.uint8)).save(OUT / 'around.webp', quality=95, method=5); print('around', v.shape, (OUT / 'around.webp').stat().st_size // 1024, 'KB')
# The sky above what was drawn, from the photograph itself.
s = cv2.imread(str(FOUND / 'skies/belfast_8k.hdr'), -1)[:, :, ::-1]; H, W = s.shape[:2]; lon, lat = np.meshgrid(np.linspace(-62, 62, 1984), np.linspace(88, 18, 1120))
u = (.5 - np.radians(12.45 - lon) / (2 * math.pi)) % 1; v = .5 - np.radians(lat) / math.pi
sky = cv2.remap(s, (u * W - .5).astype(np.float32), (v * H - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); write('sky', sky, quality=96)
for k in 'ab':
    i = cv2.imread(str(HERE.parent / 'smoke' / f'smoke-{k}.png'), -1); i = i if SHARE == 1 else cv2.resize(i, None, fx=SHARE, fy=SHARE, interpolation=cv2.INTER_AREA)
    Image.fromarray(i[:, :, [2, 1, 0, 3]]).save(OUT / f'smoke-{k}.webp', quality=90, method=5, exact=True); print('smoke', k, (OUT / f'smoke-{k}.webp').stat().st_size // 1024, 'KB')
