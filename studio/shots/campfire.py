"""A small fire that burns by itself: python3 studio/shots/campfire.py <out folder> [--n=72] [--look]
Gas streams out of a bed of embers, rolls up into itself as it rises, and burns wherever it meets enough air. That is a thin sheet, and light comes from there.
Two seconds of it are kept, and their end flows into their beginning, so that it can burn for ever. The pictures lie in rows of eight, from left to right."""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import fft
from scipy.ndimage import gaussian_filter, map_coordinates, zoom

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); N = int(next((a[4:] for a in sys.argv if a.startswith('--n=')), 72)); H = N * 7 // 4
#: Pictures that are kept, how many of them run into one another, and how long it burns before that. 32 pictures a second.
MANY, MELT, FIRST, DT = 64, 18, 56, 1 / 32
WIDE = 1.15; CELL = WIDE / N  # Metres.
R = np.random.default_rng(6); X, Y, Z = np.meshgrid((np.arange(N) + .5) * CELL - WIDE / 2, (np.arange(H) + .5) * CELL, (np.arange(N) + .5) * CELL - WIDE / 2, indexing='ij'); G = np.stack(np.meshgrid(np.arange(N, dtype=np.float32), np.arange(H, dtype=np.float32), np.arange(N, dtype=np.float32), indexing='ij'))
k = [2 * np.pi * np.fft.fftfreq(n).astype(np.float32) for n in (N, H * 2)]; kz = 2 * np.pi * np.fft.rfftfreq(N).astype(np.float32); K = np.stack(np.meshgrid(k[0], k[1], kz, indexing='ij')); K2 = (K ** 2).sum(0); K2[0, 0, 0] = 1


def carried(a, u, dt): return map_coordinates(a, G - u * (dt / CELL), order=1, mode='nearest')


def solid(u):
    """Air cannot be squeezed. The ground is a mirror: what is below it goes the other way."""
    v = np.concatenate([u, u[:, :, ::-1] * np.array((1, -1, 1))[:, None, None, None]], 2); f = [fft.rfftn(c, workers=3) for c in v]; d = sum(K[i] * f[i] for i in range(3)) / K2; return np.stack([fft.irfftn(f[i] - K[i] * d, s=(N, H * 2, N), workers=3)[:, :H] for i in range(3)]).astype(np.float32)


def curl(u):
    d = lambda a, i: (np.roll(a, -1, i) - np.roll(a, 1, i)) / (2 * CELL); return np.stack([d(u[2], 1) - d(u[1], 2), d(u[0], 2) - d(u[2], 0), d(u[1], 0) - d(u[0], 1)])


BEDS = [(.25 * math.sqrt((i + .3) / 15) * math.cos(i * 2.4), .20 * math.sqrt((i + .3) / 15) * math.sin(i * 2.4), .034 + .024 * R.random(), R.uniform(1.4, 3.6), R.uniform(0, 6.28)) for i in range(15)]
GUSTS = [(R.uniform(3, 9), R.uniform(0, 6.28), R.uniform(9, 22), R.uniform(0, 6.28), R.uniform(8, 20)) for _ in range(6)]
u = np.zeros((3, N, H, N), np.float32); gas = np.zeros((N, H, N), np.float32); heat = np.zeros_like(gas); kept = []; edge = np.clip(np.minimum(np.minimum(X + WIDE / 2, WIDE / 2 - X), np.minimum(Z + WIDE / 2, WIDE / 2 - Z)) / .10, 0, 1) * np.clip((H * CELL - Y) / .15, 0, 1)
for step in range(FIRST + MANY + MELT):
    for half in range(2):
        t = (step + half / 2) * DT; dt = DT / 2; source = np.zeros_like(gas)
        for x, z, r, quick, late in BEDS: much = .58 + .42 * math.sin(t * quick * 2.2 + late) + .12 * math.sin(t * 11 + late * 3); source = np.maximum(source, np.exp(-(((X - x) / r) ** 2 + ((Z - z) / r) ** 2 + ((Y - .035) / .035) ** 2)) * much)
        gas = np.maximum(gas, source.astype(np.float32)); heat = np.maximum(heat, (source * 1.0).astype(np.float32)); w = curl(u); size = np.sqrt((w ** 2).sum(0)); n = np.stack(np.gradient(size, CELL)); n /= np.sqrt((n ** 2).sum(0)) + 1e-3; u += (.55 * CELL * np.cross(n, w, axis=0) * 11 * dt).astype(np.float32); u[1] += 15.0 * heat * dt; u[0] += .10 * dt
        for quick, late, kx, lz, ky in GUSTS: u[0] += (1.1 * dt * heat * np.sin(X * kx + Y * ky - t * quick * 2 + late)).astype(np.float32); u[2] += (1.1 * dt * heat * np.sin(Z * kx + Y * ky - t * quick * 2 + lz)).astype(np.float32)
        u = solid(u) * edge
        u = np.stack([carried(c, u, dt) for c in u]); gas, heat = carried(gas, u, dt), carried(heat, u, dt); gas = np.clip(gaussian_filter(gas, .32) * math.exp(-1.55 * dt) - .05 * dt, 0, 2); burning = np.exp(-((gas - .24) / .13) ** 2); heat = np.clip((heat + burning * .9 * dt) * math.exp(-1.9 * dt), 0, 1.6)
    if step < FIRST: continue
    # Its light, all the way through it. Fine sheets need finer cells than the wind does.
    g, q = zoom(gas, 2, order=3), zoom(heat, 2, order=1); hot = np.clip(q / .75, 0, 1); sheet = np.exp(-((g - .22) / .062) ** 2) * hot ** 1.3; core = np.clip((g - .30) / .5, 0, 1) * hot ** 2; soft = np.exp(-((g - .12) / .06) ** 2) * hot ** 2 * .25
    low = np.clip(1 - np.arange(H * 2) / (H * 2) / .16, 0, 1)[None, :, None]; light = np.stack([(sheet * 1.00 + core * .62 + soft * .8), (sheet * (.26 + .20 * hot) + core * .30 + soft * .13), (sheet * .045 * hot + core * .075 + soft * .012 + sheet * low * .05)]); kept.append(light.sum(3) * CELL / 2 * 30); print(step, kept[-1].max(), gas.max(), u[1].max(), flush=True) if step % 8 == 0 else None
kept = np.array(kept); ends = np.linspace(0, 1, MELT + 2)[1:-1][:, None, None, None]; kept[:MELT] = kept[:MELT] * ends + kept[MANY:] * (1 - ends); kept = kept[:MANY]
np.save(OUT / 'fire.npy', kept.astype(np.float16)); W2, H2 = 192, 336; tiles = []
for q in kept: p = np.clip(1 - np.exp(-q), 0, 1).transpose(2, 1, 0)[::-1]; p = np.where(p < .0031308, p * 12.92, 1.055 * np.maximum(p, 1e-6) ** (1 / 2.4) - .055); tiles.append(Image.fromarray((p * 255 + .5).astype(np.uint8)).resize((W2, H2), Image.LANCZOS))
sheet = Image.new('RGB', (W2 * 8, H2 * 8)); [sheet.paste(t, (W2 * (i % 8), H2 * (i // 8))) for i, t in enumerate(tiles)]; sheet.save(OUT / 'campfire.png'); print('done')
