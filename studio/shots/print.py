"""Turns what was drawn for a shot into files for the app: python3 studio/shots/print.py <folder with .exr> <out folder> [share of the size]
[--haze=r,g,b] the colour of the air, [--far=metres] how far one sees through it, [--rays=right,high,strength --frame=left,right,bottom,top] lets the sun shine through that air, [--stars] adds the stars, [--night] keeps more of what is dark, [--smoke] also prints the smoke, [--black] leaves out the sky,
[--flat] is for places where nobody is ever behind anything: the picture hides nobody, and where water stands is a picture of its own;
[--dry=left,right,bottom,top] is a part of that, as shares of the picture, that shows nobody.
Without a picture of the sky above, that comes from the photograph of the evening of the first page."""
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import FOUND  # noqa: E402
from lab import air, haze, negative  # noqa: E402

HERE, OUT = Path(sys.argv[1]), Path(sys.argv[2]); ARGS = [a for a in sys.argv[3:] if not a.startswith('--')]; FLAGS = dict((a[2:] + '=').split('=')[:2] for a in sys.argv[3:] if a.startswith('--')); SHARE = float(ARGS[0]) if ARGS else 1.0
OUT.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(1)
#: The fire is drawn with lamps of 600 million watts. This makes it as bright as it looks next to the evening.
FIRE = .0773


AIR, FAR = tuple(float(v) for v in FLAGS.get('haze', '.42,.30,.31').split(',')), float(FLAGS.get('far', 2600))


def with_stars(light, frame, clear):
    """Real stars are points: a few bright ones, and thousands that one hardly sees. They fade towards the horizon."""
    if 'stars' not in FLAGS: return light
    r = np.random.default_rng(77); n = 9000; up = np.arcsin(r.uniform(.02, 1, n)); lon = r.uniform(-math.pi, math.pi, n); band = np.abs(np.sin(up) * .55 + np.cos(up) * np.sin(lon - .6) * .83); keep = r.uniform(0, 1, n) < .30 + .70 * np.exp(-(band / .16) ** 2); up, lon = up[keep], lon[keep]; power = .035 * r.pareto(1.35, len(up)) + .025; warm = r.uniform(-1, 1, len(up)); left, right, bottom, top = (math.radians(q) for q in frame); h, w = light.shape[:2]; out = light.copy(); size = max(.62, w / (right - left) * .00042)
    for a, b, p, c in zip(lon, up, np.minimum(power, 3.2), warm):
        x, y = (a - left) / (right - left) * w, (top - b) / (top - bottom) * h
        if not (3 < x < w - 4 and 3 < y < h - 4): continue
        i, j = int(y), int(x); k = 3; yy, xx = np.mgrid[i - k:i + k + 1, j - k:j + k + 1]; g = np.exp(-(((xx + .5 - x) * math.cos(b)) ** 2 + (yy + .5 - y) ** 2) / (2 * size ** 2)) / (2 * math.pi * size ** 2); out[i - k:i + k + 1, j - k:j + k + 1] += (g * p * (1 - math.exp(-b * 4.2)) * clear[i, j])[..., None] * np.array([1 + .16 * c, 1, 1 - .20 * c])
    return out


def logged(light):
    v = np.log2(1 + 400 * np.clip(light, 0, 48)) / 14.2289 if 'night' in FLAGS else np.log2(1 + 16 * np.clip(light, 0, 48)) / 9.5868
    return np.clip(v * 255 + rng.uniform(0, 1, v.shape), 0, 255).astype(np.uint8)


def write(name, light, alpha=None, quality=90, share=1.0):
    h, w = light.shape[:2]; alpha = alpha if alpha is None or alpha.shape == (h, w) else cv2.resize(alpha, (w, h), interpolation=cv2.INTER_LINEAR); size = (round(w * SHARE * share / 4) * 4, round(h * SHARE * share / 4) * 4)
    if size != (w, h): light = cv2.resize(light, size, interpolation=cv2.INTER_AREA); alpha = None if alpha is None else cv2.resize(alpha, size, interpolation=cv2.INTER_AREA)
    a = logged(light)
    if alpha is not None: a = np.dstack([a, np.clip(alpha * 255 + .5, 0, 255).astype(np.uint8)])
    Image.fromarray(a).save(OUT / f'{name}.webp', quality=int(quality), method=5, exact=True, alpha_quality=90); print(name, a.shape, (OUT / f'{name}.webp').stat().st_size // 1024, 'KB')


for name in ('fire', 'high'):
    f = HERE / f'{name}.exr'
    if f.exists():
        pool = HERE / 'pool.exr'  # Where water stands goes along with the fire.
        light = np.minimum(negative(str(f))[0] * FIRE, 40); write(name, light, cv2.resize(np.clip(negative(str(pool))[0][:, :, 0], 0, 1), light.shape[1::-1], interpolation=cv2.INTER_AREA) if pool.exists() and name == 'fire' else None, quality=88)
for name in ('alarm-a', 'alarm-b'):  # The light of a red lamp, which comes and goes.
    if (HERE / f'{name}.exr').exists(): write(name, np.minimum(cv2.GaussianBlur(negative(str(HERE / f'{name}.exr'))[0], (0, 0), .8), 40), quality=86, share=.5)
f = HERE / 'plate.exr'
if f.exists():
    light, z, _ = negative(str(f)); near = negative(str(HERE / 'near.exr'))[2] if (HERE / 'near.exr').exists() else (z < 40).astype(np.float32)
    if (HERE / 'patch.exr').exists():  # A part of it that was drawn again. Its edges melt into the rest.
        new, deep, _ = negative(str(HERE / 'patch.exr')); own = cv2.distanceTransform((new.sum(2) > 0).astype(np.uint8), cv2.DIST_L2, 5); k = np.clip((own - 2) / 14, 0, 1)[..., None]; light = light * (1 - k) + new * k; hides = ((k[..., 0] > .5) & (deep < z - .2)).astype(np.float32); z = np.where(k[..., 0] > .5, deep, z)
    write('plate', haze(with_stars(light, (-54, 54, -35, 40), (z > 9000).astype(np.float32)), z, air(light.shape, tuple(float(q) for q in FLAGS['frame'].split(',')), AIR, tuple(float(q) for q in FLAGS['rays'].split(','))[:2], float(FLAGS['rays'].split(',')[2])) if 'rays' in FLAGS else AIR, FAR), None if 'flat' in FLAGS else near, quality=float(FLAGS.get('quality') or 93))
if 'flat' in FLAGS and (HERE / 'pool.exr').exists():  # Where water stands on the ground.
    a = np.clip(negative(str(HERE / 'pool.exr'))[0][:, :, 0], 0, 1)
    if (HERE / 'patch.exr').exists(): a = a * (1 - cv2.dilate(cv2.resize(hides, a.shape[::-1], interpolation=cv2.INTER_AREA), np.ones((3, 3))))  # What stands there now is not wet.
    if FLAGS.get('dry'):  # Small puddles that would only show a patch of something large: left, right, bottom and top of the picture and of the dry part, as shares of it.
        l, r_, b, t = (float(q) for q in FLAGS['dry'].split(',')); h, w = a.shape; a[int((1 - t) * h):int((1 - b) * h), int(l * w):int(r_ * w)] = 0
    a = cv2.resize(a, (round(a.shape[1] * SHARE * .5 / 4) * 4, round(a.shape[0] * SHARE * .5 / 4) * 4), interpolation=cv2.INTER_AREA); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(OUT / 'water.webp', quality=88, method=5); print('water', a.shape, (OUT / 'water.webp').stat().st_size // 1024, 'KB')
elif 'flat' in FLAGS and (HERE / 'plate.exr').exists(): Image.new('L', (8, 8), 0).save(OUT / 'water.webp')  # Nowhere.
f = HERE / 'around.exr'
if f.exists():
    a = np.roll(negative(str(f))[0], -negative(str(f))[0].shape[1] // 4, axis=1); a = cv2.resize(a, (int(1024 * SHARE), int(512 * SHARE)), interpolation=cv2.INTER_AREA)
    # The sun is far brighter than anything on a plate, so this one is written down more coarsely.
    v = np.log2(1 + 16 * np.clip(a, 0, 200)) / 11.6444; Image.fromarray(np.clip(v * 255 + rng.uniform(0, 1, v.shape), 0, 255).astype(np.uint8)).save(OUT / 'around.webp', quality=95, method=5); print('around', v.shape, (OUT / 'around.webp').stat().st_size // 1024, 'KB')
f = HERE / 'ground.exr'
if f.exists():  # What the ground is made of. Where it is see-through, water stands on it.
    a, _, there = negative(str(f)); pool = np.clip(negative(str(HERE / 'pool.exr'))[0][:, :, 0], 0, 1); a = np.dstack([(np.clip(a * there[..., None], 0, 1) * 9.5868 / 9.5868), 1 - pool])
    size = (round(a.shape[1] * SHARE * .75 / 4) * 4, round(a.shape[0] * SHARE * .75 / 4) * 4); a = cv2.resize(a.astype(np.float32), size, interpolation=cv2.INTER_AREA); a[..., :3] = np.sqrt(a[..., :3]); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / 'ground.webp', quality=88, method=5, exact=True, alpha_quality=88); print('ground', a.shape, (OUT / 'ground.webp').stat().st_size // 1024, 'KB')
# The sky above what was drawn, from the photograph itself.
f = HERE / 'sky.exr'
if 'black' in FLAGS: pass  # Above it there is only darkness.
elif f.exists(): light = negative(str(f))[0]; write('sky', with_stars(light, (-62, 62, 30, 88), np.ones(light.shape[:2])), quality=95)
else:
    s = cv2.imread(str(FOUND / 'skies/belfast_8k.hdr'), -1)[:, :, ::-1]; H, W = s.shape[:2]; lon, lat = np.meshgrid(np.linspace(-62, 62, 1984), np.linspace(88, 18, 1120))
    u = (.5 - np.radians(12.45 - lon) / (2 * math.pi)) % 1; v = .5 - np.radians(lat) / math.pi
    sky = cv2.remap(s, (u * W - .5).astype(np.float32), (v * H - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); write('sky', sky, quality=96)
for k in 'ab' if 'smoke' in FLAGS else '':
    i = cv2.imread(str(HERE.parent / 'smoke' / f'smoke-{k}.png'), -1); i = i if SHARE == 1 else cv2.resize(i, None, fx=SHARE, fy=SHARE, interpolation=cv2.INTER_AREA)
    Image.fromarray(i[:, :, [2, 1, 0, 3]]).save(OUT / f'smoke-{k}.webp', quality=90, method=5, exact=True); print('smoke', k, (OUT / f'smoke-{k}.webp').stat().st_size // 1024, 'KB')
