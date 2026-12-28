"""Takes real stones, house fronts, bricks and a sky out of pictures that are in the app already: python3 studio/shots/harvest.py <out folder>
The streets of the bus book and the evening of the space book were drawn with scans of real things (THIRD-PARTY.md says whose). A picture of them that holds
the light in full can be unrolled again: the ground seen from straight above, a row of houses seen from straight ahead. oldstreet.py builds with what comes out."""
import os
import sys
from pathlib import Path

os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import bpy  # noqa: F401, E402  It brings OpenImageIO.

sys.path += [str(p) for p in Path(bpy.utils.resource_path('LOCAL')).glob('python/lib/python*/site-packages')]
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import OpenImageIO as oiio  # noqa: E402
from PIL import Image  # noqa: E402
from scipy import ndimage as nd  # noqa: E402

FILMS, OUT = Path(__file__).resolve().parents[2] / 'public/films', Path(sys.argv[1])
#: What part of the world a picture shows, in degrees: left, right, bottom, top.
FRAMES = {'space-1': (-54, 54, -35, 27)}
DOTS = 460  # Dots in a metre of ground.


# --- looking at a picture -------------------------------------------------------------------------


def light(file):
    return (np.exp2(np.asarray(Image.open(file).convert('RGB')).astype(np.float32) / 255 * 9.5868) - 1) / 16


def plate(page): return light(FILMS / page / 'full/plate.webp'), FRAMES.get(page, (-58, 58, -38, 46))


def at(image, frame, lon, lat, how=cv2.INTER_CUBIC):
    left, right, bottom, top = frame; h, w = image.shape[:2]
    x, y = (np.degrees(lon) - left) / (right - left) * w - .5, (top - np.degrees(lat)) / (top - bottom) * h - .5
    return cv2.remap(image, x.astype(np.float32), y.astype(np.float32), how, borderMode=cv2.BORDER_REPLICATE)


def blur(a, s): return nd.gaussian_filter(a, (s, s) + (0,) * (a.ndim - 2), mode='wrap')


def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def keep(name, a): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / f'{name}.png')


# --- the ground -----------------------------------------------------------------------------------


def tile(page, eye, size, across, near, far, rows, turn=0, until=99):
    """The scan repeats every `size` metres. Every repeat is looked up from above, and the sharpest of them that agree are put together."""
    image, frame = plate(page); n = round(size * DOTS); seen, how = [], []
    water = np.asarray(Image.open(FILMS / page / 'full/water.webp').convert('L')).astype(np.float32) / 255
    for i in across:
        for j in rows:
            x, y = np.meshgrid((i + (np.arange(n) + .5) / n) * size, (j + 1 - (np.arange(n) + .5) / n) * size)
            gx, gy = (x * np.sin(turn) - y * np.cos(turn), x * np.cos(turn) + y * np.sin(turn)) if turn else (x, y)
            d = np.hypot(gx, gy); lon, lat = np.arctan2(gx, gy), -np.arctan2(eye, d)
            ok = (gy > near) & (gy < far) & (abs(np.degrees(lon)) < 56) & (np.degrees(-lat) < 37.5)
            if ok.mean() < .05: continue
            c = at(image, frame, lon, lat); ok &= (y < until) & (at(water, frame, lon, lat, cv2.INTER_LINEAR) < .05)
            c = np.where(ok[..., None], c, np.nan); seen.append(c / np.nanmedian(c, (0, 1))); how.append(1 / (d * d + eye * eye))
    seen = np.array(seen); middle = np.nanmedian(seen, 0); w = np.array(how)[..., None]
    # Whatever stood there, or its shadow, is unlike all the others.
    w = np.where(np.isnan(seen).any(-1, keepdims=True) | (np.abs(seen - middle).mean(-1, keepdims=True) > .35), 0, (w / w.max()) ** 9)
    return np.nan_to_num(np.where(w.sum(0) > 0, np.nansum(np.nan_to_num(seen) * w, 0) / np.maximum(w.sum(0), 1e-20), middle), nan=1).astype(np.float32)


def relief(name, a, gaps, dome, deep, moss):
    """How high every stone is, from the dark gaps round it, and its colour without the light of that day."""
    n = len(a); g = a.mean(-1); green = (a[..., 1] - (a[..., 0] + a[..., 2]) / 2) / g
    r = blur(g / blur(g, .09 * DOTS) - np.clip(green - blur(green, .1 * DOTS), 0, 1) * moss, .004 * DOTS)
    m = (r > np.quantile(r, gaps)).astype(np.float32); big = (cv2.GaussianBlur(np.tile(m, (3, 3)), (0, 0), .007 * DOTS) > .5).astype(np.uint8)
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(.014 * DOTS) | 1,) * 2); big = cv2.morphologyEx(cv2.morphologyEx(big, cv2.MORPH_OPEN, disc), cv2.MORPH_CLOSE, disc)
    holes, count = nd.label(1 - big); size = nd.sum(1 - big, holes, range(count + 1)); big = np.where((size[holes] < (.02 * DOTS) ** 2) & (big == 0), 1, big).astype(np.uint8)
    mid = (slice(n, 2 * n),) * 2; d = cv2.distanceTransform(big, cv2.DIST_L2, 5)[mid] / DOTS; h = (1 - (1 - np.clip(d / dome, 0, 1)) ** 2.2) ** .8 * deep
    stone = nd.label(big)[0][mid]; tall = np.random.default_rng(3).normal(0, 1, stone.max() + 1)
    h += np.where(d > 0, np.clip(tall[stone], -1.5, 1.5) * deep * .10 * np.clip(d / .01, 0, 1), 0)
    h = (blur(h, .0025 * DOTS) + np.clip(g / blur(g, .012 * DOTS) - 1, -.3, .3) * .0035).astype(np.float32); np.save(OUT / f'{name}_h.npy', h)
    keep(f'{name}_h', np.repeat((h / h.max())[..., None], 3, 2)); keep(f'{name}_c', a / np.clip(blur(g, .25 * DOTS), .2, 9)[..., None] / 2)


# --- houses and bricks ----------------------------------------------------------------------------


def face(page, eye, o, u, along, high, dots):
    """The picture on an upright plane: through `o`, along `u` (both x, y), so many metres of it."""
    image, frame = plate(page); w, h = round((along[1] - along[0]) * dots), round((high[1] - high[0]) * dots)
    a, z = np.meshgrid(along[0] + (np.arange(w) + .5) / dots, high[1] - (np.arange(h) + .5) / dots); x, y = o[0] + u[0] * a, o[1] + u[1] * a
    return at(image, frame, np.arctan2(x, y), np.arctan2(z - eye, np.hypot(x, y)))


def houses():
    b = np.radians(26); day = np.array([1.10, 1.0, .84])
    ahead = face('bus-4', 1.45, (0, 33.75), (1, 0), (-3.5, 31), (0, 16), 64)
    side = face('bus-1', 1.25, (-13.35 * np.cos(b), 13.35 * np.sin(b)), (np.sin(b), np.cos(b)), (-13, 40), (0, 16), 100)[:, 1750:]
    right = face('bus-4', 1.45, (21.7, 0), (0, -1), (-33, -12.5), (0, 16), 64)
    for name, a, k in (('row4', ahead, .75), ('row1', side, .40), ('row4r', right, 1.0)): keep(name, srgb(a / day * k))
    # Bricks between the windows: every dot is the colour of a real one.
    p = np.concatenate([right[575:745, 1018:1088].reshape(-1, 3), right[820:960, 1018:1090].reshape(-1, 3)]) / np.array([1.12, 1.0, .82]); grey = p.mean(1)
    p = p[(grey > np.quantile(grey, .12)) & (grey < np.quantile(grey, .96))]; np.save(OUT / 'bricks.npy', (p * (.135 / p.mean())).astype(np.float32))


# --- the sky --------------------------------------------------------------------------------------


def sky():
    low, frame = plate('space-1'); high = light(FILMS / 'space-1/full/sky.webp'); dots = low.shape[1] / 108; w, h = round(124 * dots), round(90 * dots)
    lon, lat = np.meshgrid(-62 + (np.arange(w) + .5) / dots, 90 - (np.arange(h) + .5) / dots); a, b = np.radians(lon), np.radians(lat)
    k = (np.clip((26 - lat) / 3, 0, 1) * np.clip((54 - abs(lon)) / 1.5, 0, 1))[..., None]; s = at(high, (-62, 62, 18, 88), a, b) * (1 - k) + at(low, frame, a, b) * k
    # The rocket and its tower stand in front of it: from, to, and up to how high.
    m = lat < 6.04
    for left, right, top in ((-15.62, -12.46, 24.34), (-3.16, 4.15, 21.43), (5.57, 7.64, 18.27), (18.28, 23.26, 24.09)): m |= (lon > left) & (lon < right) & (lat < top)
    m = cv2.GaussianBlur(cv2.dilate(m.astype(np.float32), np.ones((9, 9))), (0, 0), 3); gone = (m > .02).astype(np.float32)
    def round_it(sigma): return cv2.GaussianBlur(s * (1 - gone)[..., None], (0, 0), sigma) / np.maximum(cv2.GaussianBlur(1 - gone, (0, 0), sigma), 1e-3)[..., None]
    # What is missing comes from a little to the side, brought to the same brightness.
    step = -int(9 * dots); cloud = np.roll(s / np.maximum(round_it(25), 1e-3), step, 1); cloud = np.where(((gone > 0) & (np.roll(gone, step, 1) > 0))[..., None], 1, cloud)
    s = s * (1 - m[..., None]) + round_it(60) * np.clip(cloud, .6, 1.6) * m[..., None]
    row = int((90 - 4.6) * dots)
    for i in range(row, h): s[i] = s[row - (i - row) // 3] * (1 + (i - row) / (h - row) * .12)
    # All the way round: its sunny side is put on the left, and it comes back the long way.
    w, h = 8192, 4096; d = (-180 + (np.arange(w) + .5) * 360 / w) % 360; x = np.clip(np.where(d < 106, 54 - d, -52 + (d - 106) / 254 * 106), -54, 54); y = 90 - (np.arange(h) + .5) * 180 / h
    o = cv2.remap(s.astype(np.float32), np.tile(((x + 62) * dots - .5).astype(np.float32), (h, 1)), np.tile(((90 - np.abs(y)) * dots - .5).astype(np.float32)[:, None], (1, w)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    o[y < 0] = (.10, .09, .08); o *= np.array([1.0, .98, .90], np.float32)
    f = str(OUT / 'sky.exr'); e = oiio.ImageOutput.create(f); e.open(f, oiio.ImageSpec(w, h, 3, 'half')); e.write_image(o.astype(np.float32)); e.close()


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    relief('cobble', tile('bus-2', 1.65, 2.2, range(-3, 3), 2.0, 6.0, range(-1, 6)), .29, .042, .021, 1.6)
    relief('flags', tile('bus-1', 1.238, 1.7, range(-3, 5), 1.6, 5.0, range(-4, 2), np.radians(26), 2.75), .045, .010, .007, 0)
    houses(); sky()
