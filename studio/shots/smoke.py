"""Smoke for the shots: python3 studio/shots/smoke.py <out folder>. A hot burst of gas is let loose in a box of air, and followed as it
rolls up into itself. Every picture says how bright the smoke is with light from six sides (right, left, above, below, in front, behind),
so that the app can light it with the sun and with fire at the same time, and how much of what is behind it can be seen."""
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import fft
from scipy.ndimage import gaussian_filter, map_coordinates

N, FRAMES, ACROSS, CELL = 88, 64, 8, 256
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 5)
grid = np.stack(np.meshgrid(*[np.arange(N, dtype=np.float32)] * 3, indexing='ij'))  # x to the right, y up, z towards the reader
k = 2 * np.pi * np.fft.fftfreq(N).astype(np.float32); kz = 2 * np.pi * np.fft.rfftfreq(N).astype(np.float32); K = np.stack(np.meshgrid(k, k, kz, indexing='ij')); K2 = (K ** 2).sum(0); K2[0, 0, 0] = 1


def carried(a, u, dt): return map_coordinates(a, grid - u * dt, order=1, mode='constant')
def sharper(a, u, dt):
    """Follows the air there and back again, so that nothing is smeared more than it has to be."""
    b = carried(a, u, dt); c = carried(b, -u, dt); d = b + .5 * (a - c)
    lo = np.minimum.reduce([np.roll(b, s, i) for i in range(3) for s in (-1, 0, 1)]); hi = np.maximum.reduce([np.roll(b, s, i) for i in range(3) for s in (-1, 0, 1)])
    return np.clip(d, lo, hi)
def solid(u):
    """Air cannot be squeezed: whatever flows in has to flow out."""
    f = [fft.rfftn(c, workers=2) for c in u]; d = sum(K[i] * f[i] for i in range(3)) / K2
    return np.stack([fft.irfftn(f[i] - K[i] * d, s=(N,) * 3, workers=2) for i in range(3)]).astype(np.float32)
def curl(u):
    d = lambda a, i: (np.roll(a, -1, i) - np.roll(a, 1, i)) * .5
    return np.stack([d(u[2], 1) - d(u[1], 2), d(u[0], 2) - d(u[2], 0), d(u[1], 0) - d(u[0], 1)])


mid = (N - 1) / 2; p = (grid - np.array([mid, mid * .92, mid])[:, None, None, None]) / N; r = np.sqrt((p ** 2).sum(0))
lumps = gaussian_filter(rng.normal(size=(N,) * 3), 5, mode='wrap'); lumps /= lumps.std(); fine = gaussian_filter(rng.normal(size=(N,) * 3), 2, mode='wrap'); fine /= fine.std()
smoke = (np.clip((.125 + .022 * lumps + .010 * fine - r) / .03, 0, 1) * (1 + .25 * fine)).astype(np.float32).clip(0, 2); heat = smoke.copy()
swirl = np.stack([gaussian_filter(rng.normal(size=(N,) * 3), 4.5, mode='wrap') for _ in range(3)]); swirl /= swirl.std(); u = (p / (r + .02) * np.exp(-(r / .16) ** 2) * 2.3 + curl(swirl) * 2.6 * np.exp(-(r / .2) ** 2)).astype(np.float32); u = solid(u)
fade = np.clip((.49 - np.abs(p).max(0)) / .06, 0, 1); shots = []
for f in range(FRAMES):
    for _ in range(2):
        w = curl(u); m = np.sqrt((w ** 2).sum(0)); g = np.stack(np.gradient(m)); g /= np.sqrt((g ** 2).sum(0)) + 1e-4
        push = .42 * np.exp(-f / 26); u += push * np.stack([g[1] * w[2] - g[2] * w[1], g[2] * w[0] - g[0] * w[2], g[0] * w[1] - g[1] * w[0]])  # Small eddies that the coarse grid would lose.
        u += p / (r + .03) * np.gradient(heat)[0][None] * 0 + p * heat[None] * .9 * np.exp(-f / 7); u[1] += heat * .012  # Hot gas swells, and rises.
        u = solid(u) * (1 - .012); v = u.copy(); u = np.stack([carried(v[i], v, 1.0) for i in range(3)]).astype(np.float32)
        smoke = sharper(smoke, u, 1.0) * fade; heat = carried(heat, u, 1.0) * .955 * fade
    thick = 7.5 / N * 4.6; a = np.clip(smoke * np.exp(-f / 70) - .012, 0, None) * thick
    seen = np.exp(-(np.cumsum(a[:, :, ::-1], 2)[:, :, ::-1] - a * .5) * 1.0); share = a * seen; whole = share.sum(2) + 1e-6
    lights = []
    soft = gaussian_filter(a, 1.6)
    for axis, way in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1)):  # The side the light comes from.
        b = np.flip(a, axis) if way > 0 else a; c = np.flip(soft, axis) if way > 0 else soft
        deep, wide = np.cumsum(b, axis) - b * .5, np.cumsum(c, axis) - c * .5
        t = .62 * np.exp(-deep * 1.15) + .26 * np.exp(-wide * .38) + .12 * np.exp(-wide * .12)  # Once, a few times, and many times scattered.
        t = np.flip(t, axis) if way > 0 else t; lights.append((share * t).sum(2) / whole)
    shots.append(np.stack([*lights, 1 - np.exp(-a.sum(2))], -1)); print(f, end=' ', flush=True)
W = ACROSS * CELL; one, two = np.zeros((W, W, 4), np.float32), np.zeros((W, W, 4), np.float32)
for f, s in enumerate(shots):
    m = int(N * .15); s = s[m:N - m, m:N - m]  # The rest of the box is only there to give it room.
    s = cv2.resize(np.transpose(s, (1, 0, 2))[::-1], (CELL - 4, CELL - 4), interpolation=cv2.INTER_CUBIC).clip(0, 1); y, x = divmod(f, ACROSS); at = (slice(y * CELL + 2, (y + 1) * CELL - 2), slice(x * CELL + 2, (x + 1) * CELL - 2))
    one[at] = s[:, :, [0, 1, 2, 6]]; two[at] = np.concatenate([s[:, :, [3, 4, 5]], np.ones(s.shape[:2] + (1,))], -1)
for name, a in (('smoke-a', one), ('smoke-b', two)): cv2.imwrite(str(out / f'{name}.png'), (a[:, :, [2, 1, 0, 3]] * 255 + .5).astype(np.uint8))
print('\nwritten')
