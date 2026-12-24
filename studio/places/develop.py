"""Turns the pictures of a place into what the app needs: python3 studio/places/develop.py <from-dir> public/places/<page>"""
import sys, os, json
import numpy as np, OpenEXR
from PIL import Image, ImageFilter
src, to = sys.argv[1:3]; os.makedirs(to, exist_ok=True)
GRID = (288, 166); NEAREST = 2
def exr(path):
    f = OpenEXR.File(path); c = f.channels(); return c
def grade(im, depth=None):
    """A little more life than the camera gives: haze far away, deeper shade, warmer light."""
    x = np.asarray(im, dtype=np.float32) / 255
    if depth is not None:
        far = np.clip(depth, 0, 140); haze = (1 - np.exp(-np.maximum(far - 13, 0) / 62)) * 0.62 * (depth < 1500)
        from scipy.ndimage import gaussian_filter; haze = gaussian_filter(haze.astype(np.float32), 1.2)
        x = x * (1 - haze[..., None]) + np.array([.74, .81, .88], dtype=np.float32) * haze[..., None]
    lum = (x @ np.array([.2126, .7152, .0722], dtype=np.float32))[..., None]
    x = lum + (x - lum) * 1.16
    x = np.clip(x, 0, 1); x = x + 0.55 * (x * x * (3 - 2 * x) - x) + 0.028 * np.sin(np.pi * x)
    warm = np.clip((lum - 0.35) * 1.8, 0, 1); x = x * (1 + warm * np.array([.035, .008, -.04], dtype=np.float32)) * (1 + (1 - warm) * np.array([-.02, 0, .03], dtype=np.float32))
    return Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8))
z = next(v.pixels for part in OpenEXR.File(f'{src}/place.exr', separate_channels=True).parts for k, v in part.channels.items() if k.endswith('Depth.Z')).astype(np.float32)
print(z.shape, z.min(), np.median(z))
im = grade(Image.open(f'{src}/place.png').convert('RGB'), z); im.save(f'{to}/place.webp', quality=88, method=6)
h, w = z.shape; ys = np.clip(np.round(np.linspace(0, h - 1, GRID[1])).astype(int), 0, h - 1); xs = np.clip(np.round(np.linspace(0, w - 1, GRID[0])).astype(int), 0, w - 1)
# Under the book there is only a dark box, so the ground is drawn straight across.
near = np.clip(z, NEAREST, 1e4)[np.ix_(ys, xs)]
(np.clip(NEAREST / near, 0, 1) * 65535).astype('<u2').tofile(f'{to}/depth.bin')
if os.path.exists(f'{src}/page.png'): grade(Image.open(f'{src}/page.png').convert('RGB')).save(f'{to}/page.webp', quality=90, method=6)
else: Image.new('RGB', (64, 38), (90, 90, 90)).save(f'{to}/page.webp')
if os.path.exists(f'{src}/around.hdr'):
    # Half the size will do for light and reflections. The sun is a lamp of its own, so what is left of it here is dimmed.
    import OpenImageIO as oiio
    x = oiio.ImageBuf(f'{src}/around.hdr').get_pixels(oiio.FLOAT)[..., :3]; x = np.minimum(x, 14)
    x = (x[::2, ::2] + x[1::2, ::2] + x[::2, 1::2] + x[1::2, 1::2]) / 4; h, w = x.shape[:2]
    most = np.maximum(x.max(-1), 1e-9); m, e = np.frexp(most)
    rgbe = np.dstack([np.clip(x * (m * 256 / most)[..., None], 0, 255), np.where(most < 1e-6, 0, e + 128)]).astype(np.uint8)
    open(f'{to}/around.hdr', 'wb').write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {h} +X {w}\n'.encode() + rgbe.tobytes())
print({f: os.path.getsize(f'{to}/{f}') // 1024 for f in os.listdir(to)})
