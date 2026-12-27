"""The sky over the sleepy forest: python3 studio/shots/night.py <out.exr> <sky of evening.py.exr> --moon=<degrees to the right>,<up> [--seed=4] [--dusk=1: how much of the evening is left] [--look=picture.png]
The clouds are those of evening.py, lit by the moon instead of the sun, so there is a lot less light and it is blue. Behind them are the stars, and round the place of the moon its light hangs in the air.
The moon itself is not in it: it is somebody in the book, and comes from moonface.py."""
import sys

import cv2
import numpy as np

import os
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
from evening import keep  # noqa: E402

sys.path += [str(p) for p in Path(bpy.utils.resource_path('LOCAL')).glob('python/lib/python*/site-packages')]

ARG = lambda k, d: next((a[len(k) + 3:] for a in sys.argv if a.startswith(f'--{k}=')), d)


def read(file):
    i = bpy.data.images.load(str(Path(file).resolve())); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1, :, :3].copy()


if __name__ == '__main__':
    out, day = Path(sys.argv[1]), read(sys.argv[2]); h, w = day.shape[:2]; r = np.random.default_rng(int(ARG('seed', '4'))); az, up = (float(q) for q in ARG('moon', '14,14').split(',')); light = day.mean(2, keepdims=True); blue = np.clip((day[..., 2:] + 1e-4) / (day[..., :1] + 1e-4), 1, 6)
    lon = (np.arange(w) + .5) / w * 360 - 180; lat = 90 - (np.arange(h) + .5) / h * 180; T, P = np.meshgrid(np.radians(lon), np.radians(lat)); d = np.stack([np.sin(T) * np.cos(P), np.cos(T) * np.cos(P), np.sin(P)], -1).astype(np.float32); m = np.array([np.sin(np.radians(az)) * np.cos(np.radians(up)), np.cos(np.radians(az)) * np.cos(np.radians(up)), np.sin(np.radians(up))]); far = np.degrees(np.arccos(np.clip(d @ m, -1, 1)))
    # Where the day was blue there is nothing in the way; where it was white there is a cloud.
    veil = np.clip((2.6 - blue[..., 0]) / 1.5, 0, 1); top = np.percentile(light, 97); cloud = np.clip(light[..., 0] / top, 0, 1.6); clear = np.array([.010, .024, .070]) * (1 + 1.2 * np.exp(-np.maximum(P, 0) / .22))[..., None]; glow = np.exp(-far / 7.0) * .55 + np.exp(-far / 24.0) * .16
    night = clear * (1 - veil[..., None]) + (np.array([.075, .105, .170]) * (cloud ** 1.5)[..., None] * (1 + 7 * glow)[..., None]) * veil[..., None] + (np.array([.22, .30, .42]) * glow[..., None]) * (.55 + .45 * veil[..., None])
    n = int(5200 * (w / 4096)); u = r.uniform(-1, 1, n); t = r.uniform(-np.pi, np.pi, n); size = r.pareto(1.7, n) * .10 + .06; stars = np.zeros((h, w, 3), np.float32); y = ((90 - np.degrees(np.arcsin(u))) / 180 * h).astype(int) % h; x = ((np.degrees(t) + 180) / 360 * w).astype(int) % w; tone = np.stack([r.uniform(.75, 1.1, n), np.full(n, .95), r.uniform(.9, 1.35, n)], 1); np.maximum.at(stars, (y, x), (np.minimum(size, 2.6)[:, None] * tone).astype(np.float32)); s = max(.55, w / 8192 * 1.0); stars = cv2.GaussianBlur(stars, (0, 0), s) * (2 * np.pi * s * s) * .9; band = np.exp(-((d @ np.array([.55, -.35, .76])) / .20) ** 2)[..., None]; dusty = cv2.GaussianBlur(r.standard_normal((h // 4, w // 4)).astype(np.float32), (0, 0), w / 4096 * 9); dusty = cv2.resize(dusty / dusty.std(), (w, h))[..., None]
    late = float(ARG('dusk', '0')); low = (np.exp(-np.maximum(P, 0) / .13) * np.exp(-((np.degrees(T) - az + 30) / 75) ** 2))[..., None]; night = night + late * low * np.array([.62, .235, .150]) * (.35 + .65 * veil[..., None] + .35 * (1 - veil[..., None])) + late * np.exp(-np.maximum(P, 0) / .5)[..., None] * np.array([.040, .022, .055])
    behind = ((1 - veil) ** 2 * np.clip(1 - glow * 1.6, 0, 1) * np.clip(P / .10, 0, 1))[..., None]; night = night + (stars * 1.0 + band * np.clip(.5 + .28 * dusty, 0, 1) * np.array([.020, .026, .042])) * behind; night[P < 0] = night[P < 0] * .3; night = night.astype(np.float32); keep(night, out); print('night', night.max(), night.mean())
    if ARG('look', None): a, b = int(w * (180 - 58) / 360), int(w * (180 + 58) / 360); q = night[int(h * (90 - 46) / 180):int(h * (90 + 6) / 180), a:b]; cv2.imwrite(ARG('look', ''), (np.clip(1 - np.exp(-q * 2.4), 0, 1) ** (1 / 2.2) * 255)[:, :, ::-1].astype(np.uint8))
