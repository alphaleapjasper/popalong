"""The moon of the sleepy forest: python3 studio/shots/moonface.py <moon.webp> [how large]
Two moons beside each other: on the left one that is awake, and on the right one that sleeps. It is grey rock with craters and dark plains, like the real one; the plains only happen to lie where a face would be.
Everything is made of numbers."""
import sys

import cv2
import numpy as np
from PIL import Image

N = int(sys.argv[2]) if len(sys.argv) > 2 else 768
K = 2; n = N * K; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2.06 - 1.03; y = -y; rr = np.hypot(x, y); z = np.sqrt(np.clip(1 - rr ** 2, 0, 1)); r = np.random.default_rng(12)


def noise(size, seed):
    g = np.random.default_rng(seed); m = max(4, int(2.06 / size) + 3); q = cv2.resize(g.standard_normal((m, m)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); return q / q.std()


def cloud(size, octaves, seed): return sum(noise(size / 2 ** i, seed + i) * .55 ** i for i in range(octaves))


WX, WY = cloud(.30, 6, 40) * .015, cloud(.30, 6, 60) * .015  # Shores are never straight.
def pool(cx, cy, a, b, turn=0.0, power=2.0, soft=.16):
    u, v = x + WX - cx, y + WY - cy; c, s = np.cos(turn), np.sin(turn); d = (np.abs((u * c + v * s) / a) ** power + np.abs((-u * s + v * c) / b) ** power) ** (1 / power); t = np.clip((1 + soft - d) / (2 * soft), 0, 1); return t * t * (3 - 2 * t)


def curve(pts, w):
    p = np.array(pts); t = np.linspace(0, 1, 60)[:, None]; q = (1 - t) ** 2 * p[0] + 2 * t * (1 - t) * p[1] + t ** 2 * p[2]; d = np.full(x.shape, 9.0)
    for i, (a, b) in enumerate(q): k = w * (.35 + .65 * np.sin(np.pi * (i + .5) / 60)); d = np.minimum(d, np.hypot(x + WX - a, y + WY - b) / k)
    t = np.clip((1.22 - d) / .44, 0, 1); return t * t * (3 - 2 * t)


def face(asleep):
    """Two seas for its eyes, a ridge for its nose, and a bay for its smile."""
    if asleep: sea = np.maximum.reduce([curve(((-.50, .19), (-.32, .02), (-.13, .17)), .062), curve(((.13, .17), (.32, .02), (.50, .19)), .062), curve(((-.17, -.40), (.0, -.50), (.17, -.40)), .040)])
    else: sea = np.maximum.reduce([pool(-.31, .16, .125, .185, .06, 2.0, .10), pool(.31, .16, .125, .185, -.06, 2.0, .10), curve(((-.33, -.33), (.0, -.60), (.33, -.33)), .052)])
    brow = np.maximum(pool(-.36, .50, .20, .055, .22) , pool(.36, .50, .20, .055, -.22)) * .45; nose = pool(.03, -.10, .055, .11, .15) * .40; rest = pool(-.62, -.42, .17, .12, .6) * .35 + pool(.60, -.52, .14, .10, -.5) * .30 + pool(.05, .74, .22, .09, .1) * .35 + pool(-.70, .30, .07, .15) * .25; return np.clip(sea * .95 + brow + nose + rest, 0, 1)


def craters():
    """Every one a dish with a bright edge, and round the youngest there are rays."""
    h = np.zeros((n, n), np.float32); bright = np.zeros((n, n), np.float32); g = np.random.default_rng(9)
    for i in range(900):
        s = min(.095, .0065 * (1 - g.random()) ** -.62); a, d = g.uniform(0, 6.283), np.sqrt(g.random()) * .985; cx, cy = np.cos(a) * d, np.sin(a) * d; flat = max(.18, np.sqrt(max(0, 1 - d * d))); m = int(s * 3.2 / 2.06 * n) + 3; px, py = int((cx + 1.03) / 2.06 * n), int((1.03 - cy) / 2.06 * n); X0, X1, Y0, Y1 = max(0, px - m), min(n, px + m), max(0, py - m), min(n, py + m)
        if X1 - X0 < 3 or Y1 - Y0 < 3 or s > .024 and (abs(abs(cx) - .31) < .28 and abs(cy - .14) < .30 or abs(cx) < .42 and abs(cy + .42) < .20): continue  # None that is large lies in its face.
        u, v = x[Y0:Y1, X0:X1] - cx, y[Y0:Y1, X0:X1] - cy; c_, s_ = np.cos(a), np.sin(a); e = np.hypot((u * c_ + v * s_) / flat, -u * s_ + v * c_) / s; h[Y0:Y1, X0:X1] += s * (np.where(e < 1, (e ** 2 - 1) * .55, 0) + .30 * np.exp(-((e - 1.02) / .20) ** 2)); bright[Y0:Y1, X0:X1] += .20 * np.exp(-((e - 1) / .22) ** 2) * min(1, s / .02)
    for cx, cy, s in ((.10, -.78, .05), (-.60, .02, .032), (.72, .22, .028)):
        u, v = x - cx, y - cy; e = np.hypot(u, v) / s; t = np.arctan2(v, u); ray = np.clip(sum(np.cos(t * k + p) for k, p in ((7, 1), (11, 2.4), (17, .5), (23, 4))) / 2.2, 0, 1); bright += (.85 * np.exp(-(e / 1.3) ** 2) + ray * .50 * np.exp(-e / 5.5)).astype(np.float32)
    return h, bright


def main():
    h, bright = craters(); soil = cloud(.5, 7, 80); moons = []
    for asleep in (False, True):
        sea = face(asleep) * np.clip(1 + .10 * cloud(.12, 5, 90), .7, 1.3); high = h * n / 2.06 + cloud(.14, 7, 20) * .0045 * n / 2.06 * (1 - .75 * sea); gx, gy = np.gradient(high, axis=1), -np.gradient(high, axis=0); nx, ny, nz = x - gx * .30 * z, y - gy * .30 * z, z + .02; ln = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2); sun = np.array([-.42, .50, .76]); sun /= np.linalg.norm(sun); lit = np.clip((nx * sun[0] + ny * sun[1] + nz * sun[2]) / ln, 0, 1); flat = np.clip(x * sun[0] + y * sun[1] + z * sun[2], 0, 1)
        # A full moon is as bright at its edge as in its middle: only a little shape is left in.
        light = (.62 + .38 * flat ** .6) * (1 + 1.5 * (lit - flat)); tone = .80 + .050 * soil + .55 * bright; tone = tone * (1 - .62 * sea) - .02 * sea; c = np.stack([tone * 1.02, tone * .985, tone * .93], -1) * light[..., None]; c = c * (1 - sea[..., None] * np.array([.10, .05, .0])); edge = np.clip((1 - rr) * n / 2.06 / 1.6 + .5, 0, 1); rgba = np.concatenate([np.clip(c, 0, 1) ** (1 / 1.35), edge[..., None]], -1); moons.append(cv2.resize((rgba * 255).astype(np.uint8), (N, N), interpolation=cv2.INTER_AREA))
    out = np.concatenate(moons, 1); Image.fromarray(out).save(sys.argv[1], quality=90, method=6, exact=True); print('moon', out.shape)


if __name__ == '__main__': main()
