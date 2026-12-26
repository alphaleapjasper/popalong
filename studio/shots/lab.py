"""Develops what the camera of a shot has taken: haze, glow, and the response of film. The app does the same to whatever moves
(src/film/look.ts), so that nobody can tell what is alive and what is not."""
import os
import sys
from pathlib import Path

os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2
import numpy as np


def negative(path):
    """The light in the picture, and how far away everything is."""
    import bpy  # noqa: F401  (its libraries come first)
    try: import OpenImageIO as oiio
    except ModuleNotFoundError: sys.path += [str(p) for p in Path(bpy.utils.resource_path('LOCAL')).glob('python/lib/python*/site-packages')]; import OpenImageIO as oiio  # Blender brings one along.
    f = oiio.ImageInput.open(path); layers = {}; k = 0
    while f.seek_subimage(k, 0):
        px = f.read_image(format='float'); px = px.reshape(px.shape[0], px.shape[1], -1)
        for i, name in enumerate(f.spec().channelnames): layers[name.split('.', 1)[-1]] = px[:, :, i]
        k += 1
    f.close()
    rgb = np.stack([layers[f'Combined.{c}'] for c in 'RGB'], -1)
    return rgb.astype(np.float32), layers.get('Depth.Z', np.full(rgb.shape[:2], 1e10)).astype(np.float32), layers.get('Combined.A', np.ones(rgb.shape[:2])).astype(np.float32)


def haze(rgb, z, colour, far=2600.0, most=.93):
    k = np.minimum(1 - np.exp(-np.minimum(z, 60000) / far), most)[..., None]
    k = np.where(z[..., None] > 9000, 0, k)
    return rgb * (1 - k) + np.asarray(colour, np.float32) * k


def glow(rgb, amount=.055, wide=(.006, .02, .07)):
    h = rgb.shape[1]; bright = np.minimum(rgb, 60); out = np.zeros_like(rgb)
    for w, a in zip(wide, (.5, .3, .2)): out += cv2.GaussianBlur(bright, (0, 0), h * w) * a
    return rgb * (1 - amount) + out * amount


def film(rgb, exposure=1.0, contrast=1.0, warmth=0.0):
    """Light to picture. After the curve of AgX by Troy Sobotka, fitted by Benjamin Wrensch, with a little more punch."""
    x = np.maximum(rgb * exposure, 0) @ np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]], np.float32)
    x = np.clip((np.log2(np.maximum(x, 1e-10)) + 12.47393) / 16.5, 0, 1); x2 = x * x; x4 = x2 * x2
    x = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232
    luma = (x @ np.array([.2126, .7152, .0722], np.float32))[..., None]
    x = np.maximum(x * np.array([1 + warmth, 1, 1 - warmth], np.float32), 0) ** (1.22 * contrast); x = luma ** (1.22 * contrast) + (x - luma ** (1.22 * contrast)) * 1.28
    x = x @ np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]], np.float32)
    return np.clip(x, 0, 1)


def print_(path, picture):
    cv2.imwrite(path, (np.clip(picture, 0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8))


if __name__ == '__main__':
    rgb, z, _ = negative(sys.argv[1]); ex = float(sys.argv[3]) if len(sys.argv) > 3 else 1
    rgb = haze(rgb, z, (.42, .30, .31)); print_(sys.argv[2], film(glow(rgb), ex, 1.16))
