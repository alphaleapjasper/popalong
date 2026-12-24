"""Paints the surfaces everything is made of: python3 studio/surfaces/make.py [name...]

Nothing here comes from a photograph. Each surface is worked out from noise, cells and strokes, the way Squirrel View makes
its bark and leaves. A surface is a square that repeats, saved as four grey pictures side by side: how it leans sideways,
how it leans up and down, how dark its colour is, and how high it stands. Colour itself comes from the paint on the model,
so one bark does for every tree.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from noise import band, fbm, lerp, sample, sstep, voronoi, wrapblur

N = 512
ROOT = Path(__file__).resolve().parents[2]
SURFACES: dict[str, tuple] = {}


def surface(lean: float, tint: float = 1.0):
    """Marks a function that returns (height, tint). `lean` is how steep its bumps are."""

    def keep(make):
        SURFACES[make.__name__.strip("_")] = (make, lean, tint)
        return make

    return keep


def rough(scale: float, seed: int, beta: float = 1.8, aniso: float = 1.0) -> np.ndarray:
    return fbm(N, N, 1, 1, scale, seed, beta, aniso)


def cells(high: float, wide: float, seed: int, warp=None, jitter: float = 0.9):
    return voronoi(N, N, 1, 1, high, wide, seed, warp, jitter)


def each(ids: np.ndarray, seed: int) -> np.ndarray:
    """A random number for every cell."""
    return np.random.default_rng(seed).random(ids.max() + 1)[ids].astype(np.float32)


def grid() -> tuple[np.ndarray, np.ndarray]:
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    return y, x


def strokes(count: int, long: tuple[float, float], wide: tuple[float, float], angle, seed: int, bend: float = 0.0, ends: float = 0.35) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Lays strands over one another. Returns the height, each strand's own number, and how far along it a point is."""
    k = 2
    size = N * k
    r = np.random.default_rng(seed)
    high, who, along = (np.zeros((size, size), np.float32) for _ in range(3))
    for i in range(count):
        x, y = r.random(2) * size
        a = angle(r)
        length, width = r.uniform(*long) * size, r.uniform(*wide) * size
        turn = r.normal(0, bend)
        t = np.linspace(0, 1, 7)
        heading = a + turn * t
        px = x + np.cumsum(np.cos(heading)) * length / 7
        py = y + np.cumsum(np.sin(heading)) * length / 7
        shade, rise = r.random(), 0.25 + 0.75 * i / count
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                if px.max() + ox < -8 or px.min() + ox > size + 8 or py.max() + oy < -8 or py.min() + oy > size + 8:
                    continue
                for j in range(6):
                    a0, b0 = (int((px[j] + ox) * 16), int((py[j] + oy) * 16)), (int((px[j + 1] + ox) * 16), int((py[j + 1] + oy) * 16))
                    w = max(1, int(round(width * (1 - ends * abs(j / 2.5 - 1)))))
                    cv2.line(high, a0, b0, rise, w, cv2.LINE_AA, 4)
                    cv2.line(who, a0, b0, shade, w, cv2.LINE_8, 4)
                    cv2.line(along, a0, b0, j / 5, w, cv2.LINE_8, 4)
    small = lambda q: cv2.resize(q, (N, N), interpolation=cv2.INTER_AREA)  # noqa: E731
    return small(high), small(who), small(along)


# --- living things -------------------------------------------------------------------------------


@surface(0.05, 0.4)
def plain():
    return rough(0.02, 1, 1.4), 1 + 0.05 * rough(0.2, 2, 2.2) + 0.03 * rough(0.01, 3)


@surface(0.9)
def fur():
    high, who, along = strokes(5200, (0.05, 0.11), (0.003, 0.006), lambda r: r.normal(np.pi / 2, 0.22), 11, 0.4)
    clump = rough(0.09, 12, 2.2, 2.2)
    return high + 0.25 * clump, 0.72 + 0.5 * who * (0.4 + 0.6 * high) + 0.12 * clump + 0.12 * along


@surface(1.0)
def fleece():
    y, x = grid()
    wx, wy = 0.012 * rough(0.05, 21, 2.2), 0.012 * rough(0.05, 22, 2.2)
    f1, f2, ids, off = cells(0.05, 0.05, 23, (wy, wx))
    a = np.arctan2(off[..., 0], off[..., 1]) + each(ids, 24) * 6.28
    curl = np.sin(a * 2 + f1 * 13)
    h = (1 - f1**2) * 0.9 + 0.34 * curl * sstep(0, 0.3, f2 - f1)
    return h, 0.8 + 0.28 * sstep(0, 0.5, h) + 0.06 * curl


@surface(0.75)
def feather():
    y, x = grid()
    rows, across = 18, 13
    h, t = np.full((N, N), -9.0, np.float32), np.zeros((N, N), np.float32)
    r = np.random.default_rng(31)
    shade, nudge = r.random((rows, across)), r.normal(0, 0.9, (rows, across, 2))
    for row in range(rows):
        for back in (0, 1, 2):  # Each feather reaches over the two rows below it.
            v = (y * rows - row + back) % rows if back == 0 else (y * rows - row) % rows
            if back:
                continue
            u = (x * across + 0.5 * (row % 2)) % across
            col = np.floor(u).astype(int) % across
            du = u - np.floor(u) - 0.5 - 0.12 * nudge[row, col, 0]
            dv = v / 2.1 + 0.05 * nudge[row, col, 1]
            tip = 1 - (np.abs(du) / 0.56) ** 2.4 * 0.42
            inside = (dv >= 0) & (dv < tip) & (np.abs(du) < 0.55)
            barbs = np.sin((np.abs(du) * 30 + dv * 26) * 3.1)
            quill = np.exp(-((du / 0.035) ** 2))
            rise = -row * 0.0 + dv * 1.1 + 0.05 * barbs * (1 - quill) + 0.16 * quill
            tone = 0.72 + 0.34 * dv + 0.07 * barbs + 0.18 * (shade[row, col] - 0.5) - 0.12 * quill
            better = inside & (rise > h)
            h, t = np.where(better, rise, h), np.where(better, tone, t)
    return np.clip(h, -0.1, None), np.where(t > 0, t, 0.7)


@surface(0.7)
def skin():
    warp = (0.006 * rough(0.06, 41), 0.006 * rough(0.06, 42))
    a1, a2, _, _ = cells(0.022, 0.026, 43, warp)
    b1, b2, _, _ = cells(0.075, 0.1, 44, warp)
    fold = 1 - sstep(0, 0.16, b2 - b1)
    fine = 1 - sstep(0, 0.3, a2 - a1)
    blotch = rough(0.24, 45, 2.4)
    return -0.55 * fine - 0.8 * fold + 0.12 * rough(0.01, 46, 1.2), 1.02 - 0.08 * fine - 0.14 * fold + 0.05 * blotch


@surface(0.95)
def scales():
    warp = (0.012 * rough(0.2, 51, 3.4), 0.012 * rough(0.2, 52, 3.4))
    f1, f2, ids, _ = cells(0.052, 0.046, 53, warp, 0.62)
    dome = np.sqrt(np.clip(1 - (f1 * 1.15) ** 2, 0, 1)) * sstep(0, 0.22, f2 - f1)
    return dome + 0.05 * rough(0.012, 54), 0.62 + 0.42 * dome + 0.2 * (each(ids, 55) - 0.5) + 0.05 * rough(0.2, 56)


@surface(0.6)
def fishscale():
    y, x = grid()
    rows, across = 24, 20
    best, tone = np.full((N, N), -9.0, np.float32), np.zeros((N, N), np.float32)
    shade = np.random.default_rng(61).random((rows, across))
    for row in range(rows):
        v = (y * rows - row) % rows
        u = (x * across + 0.5 * (row % 2)) % across
        col = np.floor(u).astype(int) % across
        du, dv = u - np.floor(u) - 0.5, v - 0.5
        d = np.sqrt((du / 0.62) ** 2 + (dv / 1.15) ** 2)
        inside = (d < 1) & (v < 3)
        rise = 0.4 * dv + 0.3 * (1 - d)
        better = inside & (rise > best)
        best = np.where(better, rise, best)
        tone = np.where(better, 0.78 + 0.3 * sstep(1, 0.6, d) + 0.16 * (shade[row, col] - 0.5), tone)
    return np.clip(best, -0.3, None), tone


@surface(0.85)
def bark():
    wx, wy = 0.034 * rough(0.3, 71, 2.6) + 0.008 * rough(0.07, 72, 2.4), 0.03 * rough(0.25, 73, 2.4)
    y, x = grid()
    n = sample(band(N, N, 1, 1, 9, 0.42, 2.0, 74), (y + wy) * N, (x + wx) * N) + 0.3 * rough(0.08, 75, 2.2)
    ridge = sstep(-1.2, 0.2, n)
    f1, f2, ids, _ = cells(0.17, 0.085, 76, (wy * 1.2, wx * 1.3))
    crack = 1 - sstep(0.02, 0.2, f2 - f1 + 0.06 * rough(0.02, 77))
    g1, g2, gid, _ = cells(0.05, 0.03, 78, (wy * 0.7, wx))
    flakes = 0.12 * each(gid, 79) - 0.08 * (1 - sstep(0, 0.2, g2 - g1))
    fibre = rough(0.014, 80, 1.7, 8)
    h = ridge + (0.2 * each(ids, 81) - 0.5 * crack) * (0.25 + 0.75 * ridge) + flakes * ridge + 0.05 * fibre
    lichen = sstep(1.25, 1.5, rough(0.09, 82, 2.1) + 0.2 * rough(0.012, 83)) * ridge
    t = 0.34 + 0.72 * sstep(-0.1, 1.25, h) + 0.07 * fibre + 0.14 * (each(ids, 84) - 0.5)
    return h, lerp(t, 1.5, 0.6 * lichen)


@surface(0.4)
def wood():
    y, x = grid()
    wander = 0.05 * rough(0.5, 91, 2.6, 5) + 0.006 * rough(0.08, 92, 2.0, 6)
    rings = sample(rough(0.03, 93, 1.6, 40), y * N, (x + wander) * N)
    grain = sample(rough(0.006, 94, 1.1, 34), y * N, (x + wander) * N)
    pores = sstep(1.0, 2.2, sample(rough(0.004, 95, 1.0, 14), y * N, (x + wander) * N))
    return 0.35 * rings + 0.3 * grain - 0.8 * pores, 0.98 + 0.13 * rings + 0.08 * grain - 0.26 * pores + 0.05 * rough(0.4, 96, 2.4)


@surface(0.8)
def planks():
    h, t = wood()
    y, x = grid()
    boards = 6
    u = x * boards
    who = np.floor(u).astype(int)
    r = np.random.default_rng(97)
    shift, shade, lift = r.integers(0, N, boards), r.random(boards), r.normal(0, 0.18, boards)
    row = ((y * N).astype(int) + shift[who]) % N
    col = ((x * N).astype(int) + shift[who]) % N
    gap = np.minimum(u - who, 1 - (u - who))
    edge = sstep(0.0, 0.055, gap)
    nails = np.zeros((N, N), np.float32)
    for b in range(boards):
        for ny in (0.12, 0.62):
            nails += np.exp(-(((x - (b + 0.5) / boards) ** 2 + (y - ny) ** 2) / 0.004**2))
    return h[row, col] * 0.7 + lift[who] + 2.4 * edge - 0.8 * nails, (t[row, col] + 0.26 * (shade[who] - 0.5)) * (0.34 + 0.66 * edge) * (1 - 0.5 * np.clip(nails, 0, 1))


@surface(0.5)
def leaf():
    warp = (0.01 * rough(0.08, 101), 0.01 * rough(0.08, 102))
    a1, a2, _, _ = cells(0.11, 0.09, 103, warp)
    b1, b2, ids, _ = cells(0.034, 0.03, 104, warp)
    net, fine = 1 - sstep(0.02, 0.14, a2 - a1), 1 - sstep(0.02, 0.26, b2 - b1)
    return -0.6 * net - 0.3 * fine + 0.1 * rough(0.05, 105), 0.96 + 0.2 * net + 0.07 * fine + 0.1 * (each(ids, 106) - 0.5) + 0.09 * rough(0.2, 107, 2.2)


# --- the ground ----------------------------------------------------------------------------------


@surface(1.0)
def moss():
    f1, _, ids, _ = cells(0.036, 0.036, 111)
    fluff = rough(0.012, 112, 1.2)
    h = (1 - f1**1.5) + 0.3 * fluff + 0.25 * rough(0.15, 113, 2)
    return h, 0.62 + 0.42 * sstep(0, 1.4, h) + 0.12 * fluff + 0.2 * (each(ids, 114) - 0.5)


@surface(1.0)
def turf():
    """A lawn from above: blades lying every way over dark earth."""
    high, who, along = strokes(3600, (0.04, 0.1), (0.004, 0.009), lambda r: r.random() * 6.28, 121, 0.7)
    return high + 0.12 * rough(0.2, 122, 2), (0.26 + 0.74 * high**0.8) * (0.72 + 0.5 * who) * (0.86 + 0.24 * along)


@surface(1.0)
def soil():
    n2, n3 = rough(0.06, 131, 1.7), rough(0.014, 132, 1.3)
    f1, f2, ids, _ = cells(0.045, 0.045, 133, (0.008 * n2, 0.006 * n3))
    g1, _, gid, _ = cells(0.016, 0.016, 134, (0.004 * n3, 0.004 * n2))
    r, s = each(ids, 135), each(gid, 136)
    lump = np.clip(1 - f1 * 1.45, 0, 1) ** 0.6 * (r > 0.35) * r + 0.35 * np.clip(1 - g1 * 1.3, 0, 1) ** 0.6 * s
    straw, who, _ = strokes(90, (0.03, 0.09), (0.003, 0.005), lambda q: q.random() * 6.28, 137, 0.5)
    h = lump + 0.14 * n2 + 0.07 * n3 + 0.4 * (straw > 0.05)
    t = 0.68 + 0.4 * lump + 0.12 * n2 + 0.08 * n3
    return h, np.where(straw > 0.05, 1.35 + 0.5 * who, t)


@surface(0.55)
def sand():
    y, x = grid()
    bend = 0.035 * rough(0.3, 141, 2.4)
    ripple = np.sin((y + bend) * 2 * np.pi * 9 + 0.9 * rough(0.12, 142, 2.2))
    grain = rough(0.004, 143, 0.6)
    fleck = sstep(2.2, 2.9, rough(0.005, 144, 0.8))
    return 0.42 * ripple + 0.2 * rough(0.08, 145, 2) + 0.3 * grain, 0.98 + 0.05 * ripple + 0.1 * grain - 0.5 * fleck


@surface(0.95)
def gravel():
    f1, f2, ids, off = cells(0.07, 0.07, 151, (0.008 * rough(0.08, 152, 3.4), 0.008 * rough(0.08, 153, 3.4)))
    g1, g2, gid, _ = cells(0.024, 0.024, 154)
    big = each(ids, 155)
    stone = np.sqrt(np.clip(1 - (f1 * 1.2) ** 2, 0, 1)) * sstep(0.02, 0.2, f2 - f1)
    small = np.sqrt(np.clip(1 - (g1 * 1.2) ** 2, 0, 1)) * sstep(0.02, 0.24, g2 - g1)
    is_big = big > 0.42
    h = np.where(is_big & (stone > 0.1), 0.35 + stone * (0.4 + 0.6 * big), 0.42 * small)
    t = np.where(is_big & (stone > 0.1), 0.62 + 0.62 * each(ids, 156), 0.42 + 0.5 * small * (0.6 + 0.7 * each(gid, 157)))
    return h, t * (1 + 0.05 * rough(0.008, 158, 1))


@surface(0.9)
def litter():
    """Fallen leaves, one over another, down to the humus."""
    k = 2
    size = N * k
    r = np.random.default_rng(161)
    high, tone = np.zeros((size, size), np.float32), np.full((size, size), 0.3, np.float32)
    t = np.linspace(0, np.pi, 14)
    for i in range(1150):
        x, y = r.random(2) * size
        a, long = r.random() * 6.28, r.uniform(0.05, 0.12) * size
        wide = long * r.uniform(0.3, 0.52)
        outline = np.concatenate([np.stack([-np.cos(t), np.sin(t) ** 1.25], 1), np.stack([np.cos(t), -np.sin(t) ** 1.25], 1)]) * [long / 2, wide / 2]
        turn = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        shape = outline @ turn + [x, y]
        rib = np.array([[-long / 2, 0], [long / 2, 0]]) @ turn + [x, y]
        shade, rise = r.uniform(0.55, 1.5), 0.2 + 0.8 * i / 1150
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                p = np.int32((shape + [ox, oy]) * 16)
                if p.max(0).min() < 0 or p[:, 0].min() > size * 16 or p[:, 1].min() > size * 16:
                    continue
                cv2.fillPoly(high, [p], rise, cv2.LINE_AA, 4)
                cv2.fillPoly(tone, [p], shade, cv2.LINE_AA, 4)
                q = np.int32((rib + [ox, oy]) * 16)
                cv2.line(tone, tuple(map(int, q[0])), tuple(map(int, q[1])), shade * 1.25, 3, cv2.LINE_AA, 4)
                cv2.line(high, tuple(map(int, q[0])), tuple(map(int, q[1])), rise + 0.12, 3, cv2.LINE_AA, 4)
    small = lambda q: cv2.resize(q, (N, N), interpolation=cv2.INTER_AREA)  # noqa: E731
    fine = rough(0.02, 162, 1.6)
    return small(high) * 1.1 + 0.08 * fine, small(tone) * (1 + 0.09 * fine)


@surface(1.0)
def regolith():
    y, x = grid()
    h = 0.25 * rough(0.3, 171, 2.2) + 0.14 * rough(0.01, 172, 1.0)
    r = np.random.default_rng(173)
    for i in range(90):
        big = 0.012 + 0.075 * r.random() ** 4
        cx, cy = r.random(2)
        d = np.hypot((x - cx + 0.5) % 1 - 0.5, (y - cy + 0.5) % 1 - 0.5) / big
        h += np.where(d < 1, -(1 - d**2) * 1.0 + 0.35, 0.35 * np.exp(-((d - 1) * 3.2))) * (big * 16) ** 0.7
    return h, 0.96 + 0.1 * np.tanh(h) + 0.05 * rough(0.006, 174, 0.8)


@surface(0.8)
def rock():
    warp = (0.03 * rough(0.14, 181, 2.2), 0.03 * rough(0.14, 182, 2.2))
    f1, f2, ids, _ = cells(0.3, 0.24, 183, warp)
    crack = 1 - sstep(0.0, 0.06, f2 - f1 + 0.02 * rough(0.03, 184))
    face = 0.4 * each(ids, 185)
    grainy = rough(0.03, 186, 1.5)
    pits = sstep(1.1, 2.2, rough(0.018, 187, 1.4))
    speck = rough(0.005, 188, 0.7)
    lichen = sstep(1.2, 1.4, rough(0.12, 189, 2.1) + 0.25 * rough(0.015, 190))
    h = face + 0.3 * rough(0.2, 191, 2.2) + 0.13 * grainy - 0.75 * crack - 0.3 * pits
    return h, lerp(0.92 + 0.12 * grainy + 0.1 * speck - 0.38 * crack - 0.16 * pits + 0.1 * rough(0.3, 192, 2.4), 1.35, 0.5 * lichen)


@surface(0.8)
def asphalt():
    f1, f2, ids, _ = cells(0.02, 0.02, 201)
    s = each(ids, 202)
    chip = np.sqrt(np.clip(1 - (f1 * 1.2) ** 2, 0, 1)) * sstep(0, 0.2, f2 - f1)
    return chip * (0.4 + 0.6 * s) + 0.1 * rough(0.2, 203, 2.4), 0.7 + 0.42 * chip * s + 0.24 * (s > 0.86) + 0.07 * rough(0.3, 204, 2.4)


# --- things people make --------------------------------------------------------------------------


@surface(0.7)
def cloth():
    y, x = grid()
    threads = 52
    u, v = x * threads + 0.12 * rough(0.05, 211), y * threads + 0.12 * rough(0.05, 212)
    over = ((np.floor(u) + np.floor(v)) % 2).astype(np.float32)
    du, dv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    warp_, weft = np.sqrt(np.clip(1 - (du * 2.1) ** 2, 0, 1)) * (0.6 + 0.4 * np.cos(dv * 3.14)), np.sqrt(np.clip(1 - (dv * 2.1) ** 2, 0, 1)) * (0.6 + 0.4 * np.cos(du * 3.14))
    h = np.where(over > 0.5, warp_, weft)
    slub = rough(0.012, 213, 1.4, 9) + rough(0.012, 214, 1.4, 0.11)
    return h + 0.05 * slub, 0.7 + 0.34 * h + 0.05 * slub + 0.05 * rough(0.3, 215, 2.4)


@surface(1.0)
def knit():
    y, x = grid()
    across, rows = 22, 30
    u, v = x * across, y * rows
    du = np.abs(u - np.floor(u) - 0.5) * 2
    lean = (v + du * 0.9) % 1
    strand = np.sqrt(np.clip(1 - ((du - 0.5) / 0.52) ** 2, 0, 1)) * np.sqrt(np.clip(1 - ((lean - 0.5) / 0.56) ** 2, 0, 1))
    ply = np.sin((lean * 2 + du * 3) * 9)
    return strand + 0.06 * ply + 0.05 * rough(0.01, 221, 1), 0.52 + 0.52 * strand + 0.05 * ply + 0.06 * rough(0.02, 222)


@surface(0.16, 0.8)
def metal():
    y, x = grid()
    scratch, _, _ = strokes(260, (0.05, 0.4), (0.001, 0.002), lambda r: r.normal(0, 0.5), 231, 0.05)
    peel = rough(0.03, 232, 2.2)
    grime = sstep(0.4, 2.0, rough(0.2, 233, 2.0) + 0.3 * rough(0.02, 234))
    return 0.25 * peel - 0.5 * (scratch > 0.1), 1.0 - 0.13 * grime + 0.06 * (scratch > 0.1) + 0.03 * rough(0.01, 235)


@surface(0.5)
def plaster():
    trowel = rough(0.13, 241, 2.0, 0.5)
    pits = sstep(1.3, 2.4, rough(0.014, 242, 1.3))
    crack = np.exp(-np.abs(rough(0.35, 243, 2.6)) * 60) * sstep(0.2, 1.2, rough(0.3, 244, 2.4))
    fine = rough(0.008, 245, 1.0)
    return 0.4 * trowel + 0.14 * fine - 0.6 * pits - 0.6 * crack, 0.99 + 0.05 * trowel + 0.03 * fine - 0.12 * pits - 0.35 * crack - 0.07 * sstep(0.3, 1.8, rough(0.3, 246, 2.2))


def _courses(rows: int, across: int, mortar: float, seed: int):
    """Bricks in rows, each a little out of true."""
    y, x = grid()
    wob = 0.0022
    x, y = x + wob * rough(0.05, seed), y + wob * rough(0.05, seed + 1)
    v = y * rows
    row = np.floor(v).astype(int) % rows
    u = x * across + 0.5 * (row % 2)
    col = np.floor(u).astype(int) % across
    r = np.random.default_rng(seed + 2)
    shade, lift = r.random((rows, across)), r.random((rows, across))
    du = (0.5 - np.abs(u - np.floor(u) - 0.5)) / across
    dv = (0.5 - np.abs(v - np.floor(v) - 0.5)) / rows
    d = np.minimum(du, dv)
    return sstep(mortar * 0.6, mortar * 1.5, d + 0.0016 * rough(0.012, seed + 3)), shade[row, col], lift[row, col], v - np.floor(v)


@surface(0.9)
def brick():
    body, shade, lift, _ = _courses(16, 6, 0.004, 251)
    grain = rough(0.012, 252, 1.3)
    pits = sstep(1.2, 2.3, rough(0.012, 253, 1.2))
    return body * (0.8 + 0.3 * lift) + 0.1 * grain - 0.25 * pits * body, lerp(1.25 + 0.06 * grain, 0.66 + 0.5 * shade + 0.09 * grain - 0.2 * pits, body)


@surface(0.9)
def shingle():
    y, x = grid()
    rows, across = 12, 9
    v = y * rows + 0.03 * rough(0.03, 261)
    row = np.floor(v).astype(int) % rows
    u = x * across + 0.5 * (row % 2)
    col = np.floor(u).astype(int) % across
    r = np.random.default_rng(262)
    shade, slip = r.random((rows, across)), r.normal(0, 0.05, (rows, across))
    down = 1 - (v - np.floor(v)) + slip[row, col]
    side = 0.5 - np.abs(u - np.floor(u) - 0.5)
    gap = sstep(0.0, 0.06, side)
    grain = rough(0.02, 263, 1.6, 3)
    h = down * 1.3 * gap + 0.08 * grain
    moss_ = sstep(0.9, 1.6, rough(0.2, 264, 2.2)) * sstep(0.5, 0.1, down)
    return h, (0.62 + 0.42 * shade[row, col] + 0.07 * grain) * (0.42 + 0.58 * gap) * (0.6 + 0.42 * sstep(-0.05, 0.3, 1 - down)) - 0.18 * moss_


@surface(0.95)
def masonry():
    warp = (0.012 * rough(0.1, 271, 3.4) + 0.001 * rough(0.02, 279), 0.012 * rough(0.1, 272, 3.4))
    f1, f2, ids, off = cells(0.13, 0.19, 273, warp, 0.75)
    body = sstep(0.05, 0.22, f2 - f1)
    r = each(ids, 274)
    grain = rough(0.03, 275, 1.6)
    speck = rough(0.006, 276, 0.8)
    h = body * (0.75 + 0.35 * r) + 0.13 * grain * body + 0.05 * speck
    return h, lerp(0.62 + 0.06 * speck, 0.78 + 0.44 * each(ids, 277) + 0.1 * grain + 0.05 * speck, body)


@surface(1.0)
def thatch():
    high, who, along = strokes(3400, (0.12, 0.32), (0.003, 0.007), lambda r: r.normal(np.pi / 2, 0.09), 281, 0.12)
    return high, (0.42 + 0.58 * high) * (0.66 + 0.6 * who)


@surface(1.0)
def hay():
    high, who, along = strokes(3000, (0.08, 0.26), (0.003, 0.006), lambda r: r.normal(0, 0.6), 291, 0.4)
    return high, (0.4 + 0.6 * high) * (0.66 + 0.62 * who)


@surface(0.28)
def paper():
    fibre, who, _ = strokes(900, (0.02, 0.07), (0.001, 0.002), lambda r: r.random() * 6.28, 301, 1.2)
    return 0.4 * rough(0.012, 302, 1.2) + 0.4 * (fibre > 0.1) * who, 1.0 + 0.02 * rough(0.02, 303, 1.4) + 0.03 * (who - 0.4) * (fibre > 0.1)


@surface(0.55)
def leather():
    warp = (0.006 * rough(0.05, 311), 0.006 * rough(0.05, 312))
    f1, f2, ids, _ = cells(0.02, 0.018, 313, warp)
    dome = sstep(0, 0.34, f2 - f1)
    crease = np.exp(-np.abs(rough(0.2, 314, 2.6)) * 40)
    return dome * 0.7 - 0.35 * crease, 0.84 + 0.17 * dome - 0.1 * crease + 0.05 * rough(0.2, 315, 2.4)


@surface(1.0)
def coral():
    warp = (0.008 * rough(0.06, 321), 0.008 * rough(0.06, 322))
    f1, f2, ids, off = cells(0.05, 0.05, 323, warp, 0.8)
    a = np.arctan2(off[..., 0], off[..., 1])
    cup = np.exp(-((f1 - 0.45) ** 2) / 0.02) - 0.9 * np.exp(-((f1 / 0.3) ** 2)) + 0.1 * np.cos(a * 10) * sstep(0.7, 0.3, f1)
    return cup + 0.08 * rough(0.01, 324), 0.82 + 0.26 * cup + 0.05 * rough(0.01, 325)


@surface(0.6)
def ember():
    """The face of the sun: bright cells with darker lanes between them."""
    warp = (0.02 * rough(0.08, 331, 2), 0.02 * rough(0.08, 332, 2))
    f1, f2, ids, _ = cells(0.055, 0.055, 333, warp)
    lane = sstep(0.0, 0.34, f2 - f1)
    swirl = rough(0.2, 334, 2.0)
    return lane + 0.2 * swirl, 0.62 + 0.46 * lane + 0.14 * swirl + 0.08 * (each(ids, 335) - 0.5)


@surface(0.7, 0.35)
def vapour():
    return rough(0.16, 341, 2.3), 1 + 0.05 * rough(0.2, 342, 2.2)


@surface(0.5, 0.5)
def face():
    """Human skin: pores too small to see, over an uneven flush."""
    a1, a2, _, _ = cells(0.02, 0.02, 351, (0.004 * rough(0.05, 352), 0.004 * rough(0.05, 353)))
    pores = 1 - sstep(0, 0.35, a2 - a1)
    return -0.6 * pores + 0.3 * rough(0.012, 354, 1.4), 1 + 0.08 * rough(0.22, 355, 2.3) - 0.03 * pores


@surface(0.8, 0.9)
def tress():
    """Combed hair."""
    high, who, along = strokes(5600, (0.12, 0.26), (0.0018, 0.0034), lambda r: r.normal(np.pi / 2, 0.07), 361, 0.2)
    return high + 0.2 * rough(0.08, 362, 2.2, 3.0), 0.7 + 0.5 * who * (0.4 + 0.6 * high) + 0.1 * along


#: The order is the number each surface goes by in the models and in the shaders.
ORDER = (
    "plain", "fur", "fleece", "feather", "skin", "scales", "fishscale", "bark",
    "wood", "planks", "leaf", "moss", "turf", "soil", "sand", "gravel",
    "litter", "regolith", "rock", "asphalt", "cloth", "knit", "metal", "plaster",
    "brick", "shingle", "masonry", "thatch", "hay", "paper", "leather", "coral",
    "ember", "vapour", "face", "tress",
)


def paint(name: str) -> dict[str, np.ndarray]:
    make, lean, strength = SURFACES[name]
    h, t = make()
    h = (h - h.mean()) / (h.std() + 1e-6)
    soft = wrapblur(h.astype(np.float32), 0.7)
    gx = (np.roll(soft, -1, 1) - np.roll(soft, 1, 1)) * lean * 0.9
    gy = (np.roll(soft, -1, 0) - np.roll(soft, 1, 0)) * lean * 0.9
    t = np.clip(t, 0.05, 2)
    t = 1 + (t / t.mean() - 1) * strength
    high = np.clip(0.5 + soft * 0.2, 0, 1)
    byte = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)  # noqa: E731
    return {"x": byte(0.5 - gx * 0.5), "y": byte(0.5 + gy * 0.5), "tint": byte(t / 2), "high": byte(high)}


def main() -> None:
    asked = sys.argv[1:] or [*ORDER]
    for size, folder in ((512, "full"), (256, "small")):
        (ROOT / "public/surfaces" / folder).mkdir(parents=True, exist_ok=True)
    total = {"full": 0, "small": 0}
    for name in asked:
        maps = paint(name)
        sheet = np.vstack([np.hstack([maps["x"], maps["y"]]), np.hstack([maps["tint"], maps["high"]])])
        for size, folder in ((512, "full"), (256, "small")):
            picture = Image.fromarray(sheet)
            if size != N:
                picture = picture.resize((size * 2, size * 2), Image.LANCZOS)
            file = ROOT / "public/surfaces" / folder / f"{name}.webp"
            picture.save(file, quality=74 if size == 512 else 70, method=6)
            total[folder] += file.stat().st_size
        print(name, flush=True)
    print(json.dumps({k: f"{v // 1024} KB" for k, v in total.items()}))


if __name__ == "__main__":
    main()
