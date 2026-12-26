"""The earth of the building site as a picture that repeats, from the same scans as the ground in works.py: python3 studio/shots/soil.py <out folder>"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import FOUND  # noqa: E402

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); SIZE = 1024


def read(file): return cv2.resize(cv2.imread(str(FOUND / file)), (SIZE, SIZE), interpolation=cv2.INTER_AREA).astype(np.float32)
def light(file, tint): return (read(file) / 255) ** 2.2 * np.array(tint[::-1])


clay, sand = light('brown_mud_03/Diffuse.jpg', (1.75, 1.32, .92)), light('gravelly_sand/Diffuse.jpg', (.80, .74, .66)); rng = np.random.default_rng(3)
# Slow waves that go on where the picture ends, for where there is more sand in it.
f = np.hypot(*np.meshgrid(np.fft.fftfreq(SIZE), np.fft.fftfreq(SIZE))); n = np.fft.ifft2(np.fft.fft2(rng.normal(size=(SIZE, SIZE))) * np.where(f > 0, 1 / np.maximum(f, .004) ** 1.5, 0) * (f < .05)).real; k = np.clip((n - n.mean()) / n.std() * .35 + .42, 0, 1)[..., None]
cv2.imwrite(str(OUT / 'soil-colour.webp'), np.uint8(np.clip(clay * (1 - k) + sand * k, 0, 1) ** (1 / 2.2) * 255 + .5), [cv2.IMWRITE_WEBP_QUALITY, 82])
a, b = (read(f'{name}/nor_gl.jpg') / 127.5 - 1 for name in ('brown_mud_03', 'gravelly_sand')); v = a * (1 - k * .6) + b * k * .6; v /= np.linalg.norm(v, axis=2, keepdims=True); cv2.imwrite(str(OUT / 'soil-normal.webp'), np.uint8(v * 127.5 + 127.5), [cv2.IMWRITE_WEBP_QUALITY, 84])
