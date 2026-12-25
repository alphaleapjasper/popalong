"""Turns the pictures of a place into what the app needs: python3 studio/places/develop.py lion-1 [--try]

Reads studio/places/.built/<page>, writes public/places/<page>, and enters the page in src/data/places.json."""
import json, math, os, sys
import numpy as np, OpenEXR
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
NEAREST = 2

def horizon(x, depth, haze):
    """What stands behind the furthest ground, column by column: distance paints everything in its colour."""
    h, w, _ = x.shape; sky = depth >= 1500; low = np.where(sky.any(0), h - 1 - sky[::-1].argmax(0), -1); rows = np.arange(h)[:, None]
    band = sky & (rows <= low) & (rows > low - max(4, h // 28)); share = band.sum(0).astype(np.float32); colour = np.where(band[..., None], x, 0).sum(0) / np.maximum(share, 1)[:, None]
    wide = w * 0.05; seen = gaussian_filter1d((share > 0).astype(np.float32), wide); soft = gaussian_filter1d(colour * (share > 0)[:, None], wide, axis=0) / np.maximum(seen, 1e-3)[:, None]; k = np.clip(seen * 2, 0, 1)[:, None]
    return soft * k * 0.85 + np.array(haze, dtype=np.float32) * (1 - k * 0.85)

def grade(im, depth=None, haze_=(.74, .81, .88), mist=62.0, life=1.0, thick=0.62, clear_to=13):
    """A little more life than the camera gives: haze far away, deeper shade, warmer light."""
    x = np.asarray(im, dtype=np.float32) / 255
    if depth is not None:
        haze = gaussian_filter(((1 - np.exp(-np.maximum(np.clip(depth, 0, 140) - clear_to, 0) / mist)) * thick * (depth < 1500)).astype(np.float32), 1.2)
        far = np.clip((np.clip(depth, 0, 170) - 45) / 90, 0, 1) * (depth < 1500); haze = np.maximum(haze, gaussian_filter((far * far * (3 - 2 * far) * 0.62).astype(np.float32), 1.0))
        x = x * (1 - haze[..., None]) + horizon(x, depth, haze_)[None] * haze[..., None]
    lum = (x @ np.array([.2126, .7152, .0722], dtype=np.float32))[..., None]
    x = lum + (x - lum) * (1 + 0.16 * life)
    x = np.clip(x, 0, 1); x = x + 0.5 * life * (x * x * (3 - 2 * x) - x) + 0.028 * np.sin(np.pi * x)
    warm = np.clip((lum - 0.35) * 1.8, 0, 1); x = x * (1 + warm * np.array([.035, .008, -.04], dtype=np.float32)) * (1 + (1 - warm) * np.array([-.02, 0, .03], dtype=np.float32))
    return Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8))

def flattened(z, spec):
    """How far away everything is, but with the book left out: the app draws that itself, and people have to stand on it."""
    h, w = z.shape; f = spec['frame']; GRID = spec['grid']; across, deep_ = spec.get('book', (3.0, 1.75)); lean = math.radians(spec['pitch']); far = spec['far']; top = spec['top']
    ys = np.clip(np.round(np.linspace(0, h - 1, GRID[1])).astype(int), 0, h - 1); xs = np.clip(np.round(np.linspace(0, w - 1, GRID[0])).astype(int), 0, w - 1)
    near = np.clip(z, NEAREST, 1e4)[np.ix_(ys, xs)]
    tx, ty = np.meshgrid(np.linspace(f['left'], f['right'], GRID[0]), np.linspace(f['top'], f['bottom'], GRID[1]))
    # Slopes in the room for each step away from the camera, which looks down a little.
    down, deep = ty * math.cos(lean) - math.sin(lean), -(ty * math.sin(lean) + math.cos(lean)); ey, ez = math.sin(lean) * far, math.cos(lean) * far
    high = ey + down * near
    for level, wide, long, sunk in ((0.0, across + 0.3, deep_ + 0.3, 0.02), (top, across + 0.03, deep_ + 0.04, 0.035)):
        with np.errstate(divide='ignore', invalid='ignore'): t = np.where(down < -1e-4, (level - sunk - ey) / down, 1e9)
        x, zz = tx * t, ez + deep * t
        inside = (np.abs(x) < wide) & (np.abs(zz) < long) & (high < top + (0.42 if level else 0.06)); near = np.where(inside, t, near)
    return near

def light(path, to, across=256):
    """The view all round, small, for light and reflections. The sun is a lamp of its own, so what is left of it here is dimmed."""
    import OpenImageIO as oiio
    x = np.minimum(oiio.ImageBuf(path).get_pixels(oiio.FLOAT)[..., :3], 14); k = x.shape[1] // across
    x = x[: x.shape[0] // k * k, : across * k].reshape(x.shape[0] // k, k, across, k, 3).mean((1, 3)); h, w = x.shape[:2]
    most = np.maximum(x.max(-1), 1e-9); m, e = np.frexp(most)
    rgbe = np.dstack([np.clip(x * (m * 256 / most)[..., None], 0, 255), np.where(most < 1e-6, 0, e + 128)]).astype(np.uint8)
    open(to, 'wb').write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {h} +X {w}\n'.encode() + rgbe.tobytes())

def develop(name, quick):
    src = f'{HERE}/.built/{"try" if quick else name}'; stem = f'{src}/{name if quick else "place"}'; to = f'{ROOT}/public/places/{name}'; os.makedirs(to, exist_ok=True)
    spec = json.load(open(f'{stem}.json'))
    z = next(v.pixels for part in OpenEXR.File(f'{stem}.exr', separate_channels=True).parts for k, v in part.channels.items() if k.endswith('Depth.Z')).astype(np.float32)
    grade(Image.open(f'{stem}.png').convert('RGB'), z, spec['haze'], spec['mist'], thick=spec.get('thick', 0.62), clear_to=spec.get('clear_to', 13)).save(f'{to}/place.webp', quality=80, method=6)
    (np.clip(NEAREST / flattened(z, spec), 0, 1) * 65535).astype('<u2').tofile(f'{to}/depth.bin')
    if os.path.exists(f'{src}/around.hdr') and not quick: light(f'{src}/around.hdr', f'{to}/around.hdr')
    book = f'{ROOT}/src/data/places.json'; known = json.load(open(book)); known[name] = {k: spec[k] for k in ('pitch', 'far', 'frame', 'grid', 'sun', 'sky', 'night', 'print')}
    json.dump(dict(sorted(known.items())), open(book, 'w'), indent=1)
    print(name, {f: os.path.getsize(f'{to}/{f}') // 1024 for f in sorted(os.listdir(to))})

def proof(name):
    """A test picture, developed like a finished one, to look at."""
    stem = f'{HERE}/.built/try/{name}'; spec = json.load(open(f'{stem}.json')); z = next(v.pixels for part in OpenEXR.File(f'{stem}.exr', separate_channels=True).parts for k, v in part.channels.items() if k.endswith('Depth.Z')).astype(np.float32)
    grade(Image.open(f'{stem}.png').convert('RGB'), z, spec['haze'], spec['mist'], thick=spec.get('thick', 0.62), clear_to=spec.get('clear_to', 13)).save(f'{stem}.jpg', quality=92)

if __name__ == '__main__':
    for n in [a for a in sys.argv[1:] if not a.startswith('--')]: proof(n) if '--proof' in sys.argv else develop(n, '--try' in sys.argv)
