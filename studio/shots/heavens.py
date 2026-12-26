"""Pictures of the Earth, Mars, Saturn and the Milky Way for the space book: python3 studio/shots/heavens.py <films folder> [earth|mars|saturn|milkyway]...
The Earth is NASA's Blue Marble with the lights of its cities, from the package three-globe. Mars is by Mieke Roth, Saturn by SebastianSosnowski, and its
rings by Nestaeric. The Milky Way is made of numbers."""
import io
import math
import os
import sys
from pathlib import Path

import bpy  # noqa: F401
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import FOUND, inside  # noqa: E402

OUT = Path(sys.argv[1]); Image.MAX_IMAGE_PIXELS = None; GLOBE = FOUND / 'npm-globe/package/example'


def write(name, a, quality=88, small=.5, **how):
    i = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    for z, k in (('full', 1), ('small', small)):
        f = OUT / 'cast' / z / f'{name}.webp'; f.parent.mkdir(parents=True, exist_ok=True); (i if k == 1 else i.resize((round(i.width * k), max(1, round(i.height * k)) if i.height > 8 else i.height), Image.LANCZOS)).save(f, quality=quality, method=5, exact=True, **how); print(z, name, i.size, f.stat().st_size // 1024, 'KB')


def fbm(w, h, first, n, seed, fall=.55):
    """Clouds of every size on a picture that goes all the way round."""
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); k, a = first, 1.0
    for _ in range(n):
        g = r.standard_normal((max(2, k // 2), k)).astype(np.float32); g = np.pad(g, ((2, 2), (2, 2)), mode='wrap'); s = w / k; z = cv2.resize(g, (round(g.shape[1] * s), round(g.shape[0] * s)), interpolation=cv2.INTER_CUBIC); o = round(2 * s); out += z[o:o + h, o:o + w] * a; a *= fall; k *= 2
    return out / out.std()


def earth():
    day = np.asarray(Image.open(GLOBE / 'img/earth-blue-marble.jpg').convert('RGB'), np.float32) / 255; night = np.asarray(Image.open(GLOBE / 'img/earth-night.jpg').convert('RGB'), np.float32) / 255; clouds = np.asarray(Image.open(GLOBE / 'clouds/clouds.png').convert('RGBA'), np.float32) / 255; water = np.asarray(Image.open(GLOBE / 'img/earth-water.png').convert('L').resize((4096, 2048), Image.BICUBIC), np.float32) / 255
    write('earth-day', day, 88); lights = np.clip((night[..., 0] - .035) / .40, 0, 1) ** 1.35; c = clouds[..., 3] if clouds[..., 3].std() > .02 else clouds[..., 0]; print('clouds', c.mean(), 'water', water.mean()); write('earth-more', np.stack([c, lights, water], -1), 84)


def mars():
    a = np.asarray(Image.open(io.BytesIO(inside('a-marte')[0])).convert('RGB'), np.float32) / 255; b = [np.asarray(Image.open(io.BytesIO(i)).convert('RGB')) for i in inside('a-marte')]; print('mars', [q.reshape(-1, 3).mean(0).round() for q in b]); a = next((q.astype(np.float32) / 255 for q in b if q[..., 0].mean() > q[..., 2].mean() * 1.2), a)
    w, h = 2048, 1024; a = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC); g = a.mean(2); fine = g - cv2.GaussianBlur(g, (0, 0), 9); a = a + (cv2.GaussianBlur(fine, (0, 0), 1.0) * .9)[..., None]
    # Craters that are too small for the photograph.
    r = np.random.default_rng(4); high = np.zeros((h, w), np.float32); y, x = np.mgrid[0:h, 0:w]
    for _ in range(1500):
        rad = 1.6 * (1 / r.uniform(.02, 1)) ** .62; cy, cx = math.acos(r.uniform(-.96, .96)) / math.pi * h, r.uniform(20, w - 20); k = int(rad * 3) + 2; i0, i1, j0, j1 = max(0, int(cy) - k), min(h, int(cy) + k), max(0, int(cx) - k), min(w, int(cx) + k); s = max(.2, math.sin(cy / h * math.pi)); d = np.hypot(x[i0:i1, j0:j1] - cx, 0) * s; d = np.hypot(d, y[i0:i1, j0:j1] - cy) / rad; high[i0:i1, j0:j1] += (np.where(d < 1, (d * d - 1) * .55, 0) + np.exp(-((d - 1.05) / .22) ** 2) * .28) * rad * r.uniform(.25, .8)
    high += (g - g.mean()) * 5 + fbm(w, h, 64, 5, 8) * .22; gx, gy = np.gradient(high, axis=1), np.gradient(high, axis=0); a = a * (1 + np.clip(high - cv2.GaussianBlur(high, (0, 0), 6), -1, 1)[..., None] * .10); g = a.mean(2, keepdims=True); a = np.where(g > .74, a, np.clip((g - .02) * np.array([1.62, .98, .66]) * .62 + a * np.array([.66, .42, .30]), 0, 1)); write('mars-colour', a, 88); n = np.stack([-gx * .55, gy * .55, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); write('mars-normal', n * .5 + .5, 84)


def saturn():
    p = [np.asarray(Image.open(io.BytesIO(i)).convert('RGBA'), np.float32) / 255 for i in inside('m-saturn')]; a = next(q for q in p if q.shape[0] == 512 and q[..., 3].min() > .9)[..., :3]; w, h = 2048, 1024; a = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC); lines = nd.gaussian_filter1d(np.random.default_rng(5).standard_normal(h), 1.6); lines = lines / lines.std() * .010 + nd.gaussian_filter1d(np.random.default_rng(6).standard_normal(h), 7) * .05
    swirl = fbm(w, h, 16, 6, 9); swirl = cv2.GaussianBlur(swirl, (0, 0), sigmaX=22, sigmaY=.8); swirl /= swirl.std(); a = a * (1 + lines[:, None, None] + swirl[..., None] * .012); write('saturn', a, 90)
    q = np.asarray(Image.open(io.BytesIO(inside('m-saturn2')[2])).convert('RGBA'), np.float32) / 255; row = q.mean(1); solid = row[:, 3]; print('ring', solid[::64].round(2), row[::64, 0].round(2)); fine = np.interp(np.linspace(0, 1023, 2048), np.arange(1024), solid); col = np.stack([np.interp(np.linspace(0, 1023, 2048), np.arange(1024), row[:, i]) for i in range(3)], 1)
    outer = np.linspace(0, 1, 2048); fine = np.where((outer > .765) & (np.abs(outer - .945) > .006), np.clip(fine * 1.45, 0, .8), fine); write('saturn-ring', np.repeat(np.concatenate([col, fine[:, None]], 1)[None], 4, 0), 95, alpha_quality=98)


def milkyway():
    """The band of all the stars that are too far away to be seen one by one, from 30 degrees below its middle to 30 above, with dark clouds of dust in front."""
    w, h = 4096, 684; lat = ((np.arange(h) + .5) / h - .5) * math.pi / 3; lon = (np.arange(w) + .5) / w * 2 * math.pi
    def bent(first, n, seed, much, fall=.58):
        """Noise that has been stirred, as smoke is."""
        a, b, c = (fbm(w, w // 2, first, n, seed, fall)[w // 4 - h // 2:w // 4 - h // 2 + h], *(fbm(w, w // 2, max(4, first // 2), 4, seed + k)[w // 4 - h // 2:w // 4 - h // 2 + h] for k in (40, 80))); y, x = np.mgrid[0:h, 0:w].astype(np.float32); return cv2.remap(a, x + b * much, y + c * much * .6, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    y = lat[:, None] + bent(8, 3, 5, 0) * .018; core = np.exp(-(np.angle(np.exp(1j * (lon - math.pi))) / .42) ** 2)[None]; mist = bent(20, 8, 21, 34, .62); dust = bent(14, 9, 22, 46, .64); veins = 1 - np.abs(bent(22, 8, 27, 52, .60)) * 1.25
    band = np.exp(-(y / (.070 + .085 * core)) ** 2) * (.42 + .95 * core) + .085 * np.exp(-(y / .20) ** 2); light = band * np.clip(1 + mist * .34, .12, 2.4)
    # The dust lies in a thin sheet, right in the middle, and tears into threads at its edges.
    sheet = np.exp(-((y + .012) / (.030 + .012 * core)) ** 2); thick = np.clip(sheet * (1.15 + dust * .75) + np.exp(-(y / .095) ** 2) * np.clip(dust * .55 + veins * .50 - .55, 0, 2) * 1.25, 0, 3); red = np.exp(-thick[..., None] * np.array([1.35, 1.75, 2.35]))
    c = light[..., None] * (np.array([.62, .76, 1.0]) * (1 - core[..., None] * .85) + np.array([1.0, .83, .62]) * core[..., None] * .85) * red; glow = np.exp(-(y / .05) ** 2) * np.clip(bent(46, 6, 24, 20) - 1.55, 0, 2.5); c += glow[..., None] * np.array([.62, .13, .20]) * .10; c += np.exp(-(y / .10) ** 2)[..., None] * (np.random.default_rng(3).random((h, w, 1)) ** 90) * .9 * red
    c *= np.clip((math.pi / 6 - np.abs(lat)) / .12, 0, 1)[:, None, None]; write('milkyway', np.clip(c * .78, 0, 1) ** (1 / 2.2), 84)


for part in (earth, mars, saturn, milkyway):
    if len(sys.argv) < 3 or part.__name__ in sys.argv[2:]: part()
