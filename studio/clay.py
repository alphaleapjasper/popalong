"""A small sculpting kit for toy characters.

Shapes are lumps of clay described by distance fields, so they melt into each other the way real clay does. From one
description the kit works out everything a model needs: a smooth mesh, crisp paint edges, skin weights and soft shading in
the creases.

Models stand on y = 0, are about 1 unit tall, and look towards +z. "L" is the model's own left, which is +x.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np

F = np.float32
Vec = Sequence[float]
Region = Callable[[np.ndarray], np.ndarray]
LR = ((1, "L"), (-1, "R"))


# --- paint ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Mat:
    """What something is made of: its colour, how it catches the light, and its surface."""

    hex: str
    rough: float = 0.62
    metal: float = 0.0
    glow: float = 0.0
    fuzz: float = 0.35
    #: One of the surfaces in src/data/surfaces.json.
    stuff: str = "plain"
    #: Which way its grain runs: x, y or z.
    along: str = "y"
    #: Length of the hairs growing out of it, in model units.
    hair: float = 0.0

    @property
    def rgb(self) -> tuple[float, float, float]:
        h = self.hex.lstrip("#")
        return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


STUFF: dict[str, int] = {s["name"]: i for i, s in enumerate(json.loads((Path(__file__).resolve().parents[1] / "src/data/surfaces.json").read_text()))}


def code(mat: Mat) -> int:
    """Surface and grain, packed into one number for the shader."""
    return STUFF[mat.stuff] + 64 * "yxz".index(mat.along)


def mix(a: str, b: str, t: float) -> str:
    pa, pb = Mat(a).rgb, Mat(b).rgb
    return "#" + "".join(f"{round((x + (y - x) * t) * 255):02x}" for x, y in zip(pa, pb))


# --- small maths ---------------------------------------------------------------------------------


def vec(v: Vec) -> np.ndarray:
    return np.asarray(v, dtype=F)


def radii(r: float | Vec) -> np.ndarray:
    return np.full(3, r, dtype=F) if np.isscalar(r) else vec(r)  # type: ignore[arg-type]


def turn(rot: Vec) -> np.ndarray:
    """Rotation from degrees about x, then y, then z (matrix = Rx Ry Rz, as Three.js does it)."""
    x, y, z = (math.radians(a) for a in rot)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return (rx @ ry @ rz).astype(F)


def facing(normal: np.ndarray) -> np.ndarray:
    """A frame whose z axis is `normal` and whose y axis is as upright as it can be."""
    z = normal / (np.linalg.norm(normal) + 1e-9)
    up = np.array([0, 1, 0]) if abs(z[1]) < 0.95 else np.array([0, 0, -1])
    x = np.cross(up, z)
    x /= np.linalg.norm(x) + 1e-9
    return np.stack([x, np.cross(z, x), z], axis=1).astype(F)


def curve(points: Sequence[Vec], steps: int) -> np.ndarray:
    """A smooth line through every point."""
    p = np.asarray(points, dtype=float)
    if len(p) == 2:
        t = np.linspace(0, 1, steps + 1)[:, None]
        return (p[0] * (1 - t) + p[1] * t).astype(F)
    ext = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    n = len(p) - 1
    for s in np.linspace(0, n, steps + 1):
        i = min(int(s), n - 1)
        t = s - i
        a, b, c, d = ext[i : i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return np.asarray(out, dtype=F)


def smin(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    if k <= 1e-6:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


_LATTICE = np.random.default_rng(5).random((32, 32, 32)).astype(F) * 2 - 1


def noise(p: np.ndarray, scale: float, seed: int = 0, octaves: int = 3, ridged: bool = False) -> np.ndarray:
    """Soft lumps, about -1 to 1. `scale` is how many there are in one unit. Ridged ones have sharp crests, like rock."""
    total, power, weight = np.zeros(len(p), dtype=F), 1.0, 0.0
    for o in range(octaves):
        q = p * (scale * 2.03**o) + np.array([seed * 7.31 + o * 3.7, seed * 3.17 + o * 9.1, seed * 5.9 + o * 1.3], dtype=F)
        i = np.floor(q).astype(np.int64)
        f = q - i
        f = f * f * (3 - 2 * f)
        value = np.zeros(len(p), dtype=F)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    value += w * _LATTICE[(i[:, 0] + dx) % 32, (i[:, 1] + dy) % 32, (i[:, 2] + dz) % 32]
        total += power * (1 - 2 * np.abs(value) if ridged else value)
        weight += power
        power *= 0.5
    return total / weight


# --- distance fields -----------------------------------------------------------------------------


def d_ball(p: np.ndarray, at: Vec, r: float | Vec, rot: Vec | None = None) -> np.ndarray:
    q = p - vec(at)
    if rot is not None:
        q = q @ turn(rot)
    r = radii(r)
    if np.ptp(r) < 1e-6:
        return np.linalg.norm(q, axis=1) - r[0]
    a = np.linalg.norm(q / r, axis=1)
    b = np.linalg.norm(q / (r * r), axis=1)
    return np.where(b > 1e-6, a * (a - 1) / np.maximum(b, 1e-6), -r.min())


def d_limb(p: np.ndarray, a: Vec, b: Vec, ra: float, rb: float) -> np.ndarray:
    a, b = vec(a), vec(b)
    ba = b - a
    pa = p - a
    t = np.clip(pa @ ba / max(float(ba @ ba), 1e-9), 0, 1)
    return np.linalg.norm(pa - t[:, None] * ba, axis=1) - (ra + (rb - ra) * t)


def d_box(p: np.ndarray, at: Vec, half: Vec, soft: float, rot: Vec | None = None) -> np.ndarray:
    q = p - vec(at)
    if rot is not None:
        q = q @ turn(rot)
    e = np.abs(q) - np.maximum(vec(half) - soft, 1e-4)
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(axis=1), 0) - soft


def d_disc(p: np.ndarray, at: Vec, r: float, half: float, soft: float, rot: Vec | None = None) -> np.ndarray:
    """A round slab whose axis is y."""
    q = p - vec(at)
    if rot is not None:
        q = q @ turn(rot)
    e = np.stack([np.linalg.norm(q[:, [0, 2]], axis=1) - (r - soft), np.abs(q[:, 1]) - (half - soft)], axis=1)
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(axis=1), 0) - soft


def d_ring(p: np.ndarray, at: Vec, big: float, small: float, rot: Vec | None = None) -> np.ndarray:
    """A doughnut lying flat, with its axis along y."""
    q = p - vec(at)
    if rot is not None:
        q = q @ turn(rot)
    return np.hypot(np.linalg.norm(q[:, [0, 2]], axis=1) - big, q[:, 1]) - small


def d_outline(q: np.ndarray, outline: np.ndarray) -> np.ndarray:
    """Signed distance to a closed shape in the xy plane."""
    d = np.full(len(q), np.inf, dtype=F)
    inside = np.zeros(len(q), dtype=bool)
    for i in range(len(outline)):
        a, b = outline[i], outline[(i + 1) % len(outline)]
        e, w = b - a, q - a
        t = np.clip(w @ e / max(float(e @ e), 1e-12), 0, 1)
        d = np.minimum(d, np.linalg.norm(w - t[:, None] * e, axis=1))
        crosses = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            x = (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0]
        inside ^= crosses & (q[:, 0] < x)
    return np.where(inside, -d, d)


def d_slab(p: np.ndarray, at: Vec, outline: np.ndarray, half: float, soft: float, rot: Vec | None = None, puff: float = 0) -> np.ndarray:
    """A flat shape with thickness, like something cut from rolled-out clay. `puff` plumps up the middle."""
    q = p - vec(at)
    if rot is not None:
        q = q @ turn(rot)
    flat = d_outline(q[:, :2], outline)
    thick = half + (puff * np.sqrt(np.clip(-flat, 0, None) + 1e-9) if puff else 0)
    e = np.stack([flat + soft, np.abs(q[:, 2]) - (thick - soft)], axis=1)
    return np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(axis=1), 0) - soft


# --- outlines ------------------------------------------------------------------------------------


def star(points: int, outer: float, inner: float, soft: int = 0) -> np.ndarray:
    a = np.arange(points * 2) * math.pi / points + math.pi / 2
    r = np.where(np.arange(points * 2) % 2 == 0, outer, inner)
    return np.stack([np.cos(a) * r, np.sin(a) * r], axis=1).astype(F)


def blob(points: Sequence[Sequence[float]], steps: int = 28) -> np.ndarray:
    """A closed smooth outline through the points."""
    p = np.asarray(points, dtype=float)
    n = len(p)
    out = []
    for s in np.linspace(0, n, steps, endpoint=False):
        i = int(s)
        t = s - i
        a, b, c, d = (p[(i + j) % n] for j in (-1, 0, 1, 2))
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return np.asarray(out, dtype=F)


def leaf(length: float, width: float, tip: float = 0.6) -> np.ndarray:
    """A pointed leaf growing up from the origin."""
    t = np.linspace(0, 1, 11)
    w = width * np.sin(np.pi * t**tip) ** 0.85
    right = np.stack([w, t * length], axis=1)
    left = np.stack([-w[-2:0:-1], t[-2:0:-1] * length], axis=1)
    return np.vstack([right, left]).astype(F)


# --- clay ----------------------------------------------------------------------------------------


@dataclass
class Lump:
    """One piece of clay: a distance, and the paint and bone it belongs to."""

    pieces: list[tuple[str, Mat, Callable[[np.ndarray], np.ndarray]]]
    k: float
    low: np.ndarray
    high: np.ndarray


@dataclass
class Patch:
    region: Region
    mat: Mat
    on: tuple[str, ...] | None


@dataclass
class Blush:
    """A colour that fades in over `soft`, the way skin does. `amount` is how much of it shows in the middle."""

    region: Region
    hex: str
    soft: float
    amount: float


@dataclass
class Trim:
    """Makes hair shorter or longer near a place, fading in over `soft`."""

    region: Region
    by: float
    soft: float


class Clay:
    """Lumps that melt together into one smooth body."""

    def __init__(self, k: float, detail: int, tris: int, joint: float, crisp: bool = False) -> None:
        self.k, self.detail, self.tris, self.joint, self.crisp = k, detail, tris, joint, crisp
        self.lumps: list[Lump] = []
        self.cuts: list[tuple[Callable[[np.ndarray], np.ndarray], float]] = []
        self.patches: list[Patch] = []
        self.trims: list[Trim] = []
        self.blushes: list[Blush] = []
        self.bumps: list[Callable[[np.ndarray], np.ndarray]] = []
        #: Last of all, a photograph or anything else that has a colour for every place: gets the places and the paint, and gives new paint.
        self.dye: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None
        #: Whether to cut the mesh along every line of paint. Mottled things look the same without, and are much lighter.
        self.exact = True

    # Adding clay

    def _add(self, pieces, k, low, high) -> "Clay":
        self.lumps.append(Lump(pieces, self.k if k is None else k, vec(low), vec(high)))
        return self

    def ball(self, bone: str, at: Vec, r: float | Vec, mat: Mat, rot: Vec | None = None, k: float | None = None) -> "Clay":
        reach = float(radii(r).max())
        return self._add([(bone, mat, lambda p: d_ball(p, at, r, rot))], k, vec(at) - reach, vec(at) + reach)

    def limb(self, bone: str, a: Vec, b: Vec, ra: float, rb: float, mat: Mat, k: float | None = None) -> "Clay":
        reach = max(ra, rb)
        low, high = np.minimum(vec(a), vec(b)) - reach, np.maximum(vec(a), vec(b)) + reach
        return self._add([(bone, mat, lambda p: d_limb(p, a, b, ra, rb))], k, low, high)

    def box(self, bone: str, at: Vec, half: Vec, soft: float, mat: Mat, rot: Vec | None = None, k: float | None = None) -> "Clay":
        reach = float(np.linalg.norm(vec(half)))
        span = vec(half) if rot is None else np.full(3, reach, dtype=F)
        return self._add([(bone, mat, lambda p: d_box(p, at, half, soft, rot))], k, vec(at) - span, vec(at) + span)

    def disc(self, bone: str, at: Vec, r: float, half: float, soft: float, mat: Mat, rot: Vec | None = None, k: float | None = None) -> "Clay":
        reach = max(r, half) * (1 if rot is None else 1.1)
        return self._add([(bone, mat, lambda p: d_disc(p, at, r, half, soft, rot))], k, vec(at) - reach, vec(at) + reach)

    def ring(self, bone: str, at: Vec, big: float, small: float, mat: Mat, rot: Vec | None = None, k: float | None = None) -> "Clay":
        reach = big + small
        return self._add([(bone, mat, lambda p: d_ring(p, at, big, small, rot))], k, vec(at) - reach, vec(at) + reach)

    def slab(self, bone: str, at: Vec, outline: np.ndarray, half: float, mat: Mat, rot: Vec | None = None, soft: float | None = None, k: float | None = None, puff: float = 0) -> "Clay":
        soft = half * 0.95 if soft is None else soft
        reach = float(np.linalg.norm(outline, axis=1).max()) + half
        return self._add([(bone, mat, lambda p: d_slab(p, at, outline, half, soft, rot, puff))], k, vec(at) - reach, vec(at) + reach)

    def tube(self, bones: str | Sequence[str], points: Sequence[Vec], r: Sequence[float] | float, mat: Mat | Sequence[Mat], steps: int = 14, k: float | None = None) -> "Clay":
        """A bendy length of clay. Give several bones and they share it out from start to finish; give several paints for bands."""
        bones = [bones] if isinstance(bones, str) else list(bones)
        mats = [mat] if isinstance(mat, Mat) else list(mat)
        rs = [r, r] if np.isscalar(r) else list(r)  # type: ignore[list-item]
        path = curve(points, steps)
        t = np.linspace(0, 1, steps + 1)
        width = np.interp(t, np.linspace(0, 1, len(rs)), rs)
        parts: dict[tuple[str, Mat], list[int]] = {}
        for i in range(steps):
            m = (t[i] + t[i + 1]) / 2
            key = (bones[min(int(m * len(bones)), len(bones) - 1)], mats[min(int(m * len(mats)), len(mats) - 1)])
            parts.setdefault(key, []).append(i)

        def field(segments: list[int]) -> Callable[[np.ndarray], np.ndarray]:
            def run(p: np.ndarray) -> np.ndarray:
                d = np.full(len(p), np.inf, dtype=F)
                for i in segments:
                    d = np.minimum(d, d_limb(p, path[i], path[i + 1], width[i], width[i + 1]))
                return d

            return run

        reach = float(max(rs))
        return self._add([(b, m, field(s)) for (b, m), s in parts.items()], k, path.min(axis=0) - reach, path.max(axis=0) + reach)

    # Taking clay away, and painting

    def cut(self, field: Callable[[np.ndarray], np.ndarray], k: float = 0.02) -> "Clay":
        self.cuts.append((field, k))
        return self

    def weather(self, amount: float, scale: float, seed: int = 0, octaves: int = 3, ridged: bool = False) -> "Clay":
        """Roughens the whole shape, the way wind and frost do."""
        self.bumps.append(lambda p: noise(p, scale, seed, octaves, ridged) * amount)
        return self

    def patch(self, region: Region, mat: Mat, on: str | Iterable[str] | None = None) -> "Clay":
        """Paints wherever `region` is negative."""
        self.patches.append(Patch(region, mat, (on,) if isinstance(on, str) else tuple(on) if on else None))
        return self

    def blush(self, region: Region, hex: str, amount: float = 0.5, soft: float = 0.03) -> "Clay":
        """Tints softly, with no edge to be seen."""
        self.blushes.append(Blush(region, hex, soft, amount))
        return self

    def spot(self, at: Vec, r: float | Vec, mat: Mat, rot: Vec | None = None, on: str | Iterable[str] | None = None) -> "Clay":
        return self.patch(lambda p: d_ball(p, at, r, rot), mat, on)

    def trim(self, at: Vec, r: float | Vec, by: float, soft: float = 0.05, rot: Vec | None = None) -> "Clay":
        """Clips the hair round a place: 0 shaves it, and 2 lets it grow twice as long."""
        self.trims.append(Trim(lambda p: d_ball(p, at, r, rot), by, soft))
        return self

    def mow(self, region: Region, by: float, soft: float = 0.05) -> "Clay":
        """The same, for any shape of place."""
        self.trims.append(Trim(region, by, soft))
        return self

    def length(self, p: np.ndarray) -> np.ndarray:
        """How long the hair may grow at each point, as a share of its full length."""
        share = np.ones(len(p), dtype=F)
        for t in self.trims:
            near = np.clip(0.5 - t.region(p) / t.soft, 0, 1)
            share *= 1 + (t.by - 1) * near * near * (3 - 2 * near)
        return share

    # Reading the shape

    def raw(self, p: np.ndarray) -> tuple[np.ndarray, list[tuple[str, Mat, np.ndarray]]]:
        total: np.ndarray | None = None
        pieces = []
        for lump in self.lumps:
            whole: np.ndarray | None = None
            for bone, mat, f in lump.pieces:
                d = f(p).astype(F)
                pieces.append((bone, mat, d))
                whole = d if whole is None else np.minimum(whole, d)
            total = whole if total is None else smin(total, whole, lump.k)
        for bump in self.bumps:
            total = total + bump(p)
        for f, k in self.cuts:
            total = -smin(-total, f(p).astype(F), k)
        return total, pieces

    def owner(self, p: np.ndarray) -> str:
        """The bone whose clay is nearest to a point."""
        _, pieces = self.raw(np.atleast_2d(p).astype(F))
        return min(pieces, key=lambda piece: float(piece[2][0]))[0]

    def distance(self, p: np.ndarray) -> np.ndarray:
        return self.raw(np.atleast_2d(p).astype(F))[0]

    def slope(self, p: np.ndarray, e: float = 0.0025) -> np.ndarray:
        g = np.empty_like(p)
        for i in range(3):
            step = np.zeros(3, dtype=F)
            step[i] = e
            g[:, i] = self.distance(p + step) - self.distance(p - step)
        return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)

    def hits(self, origins: np.ndarray, direction: Vec) -> tuple[np.ndarray, np.ndarray]:
        """Where straight lines first touch the clay, and which way the surface faces there."""
        d = vec(direction) / np.linalg.norm(direction)
        t = np.zeros(len(origins), dtype=F)
        best, best_t = np.full(len(origins), np.inf, dtype=F), t.copy()
        for _ in range(70):
            step = self.distance(origins + d * t[:, None])
            closer = step < best - 1e-5
            best, best_t = np.where(closer, step, best), np.where(closer, t, best_t)
            if (np.abs(step) < 5e-4).all() or t.min() > 6:
                break
            t = t + step * 0.85
        # A line that only just misses settles for the nearest it came.
        if best.max() > 0.12:
            raise ValueError(f"{self} has nothing to touch from {origins[best.argmax()]} towards {tuple(direction)}")
        p = origins + d * best_t[:, None]
        return p, self.slope(p)

    def hit(self, origin: Vec, direction: Vec) -> tuple[np.ndarray, np.ndarray]:
        p, n = self.hits(vec(origin)[None], direction)
        return p[0], n[0]

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        return np.min([l.low for l in self.lumps], axis=0), np.max([l.high for l in self.lumps], axis=0)

    # Turning it into a mesh

    def sculpt(self) -> tuple[np.ndarray, np.ndarray]:
        import fast_simplification
        from skimage.measure import marching_cubes

        low, high = self.bounds()
        cell = float((high - low).max()) / self.detail
        low, high = low - cell * 2.5, high + cell * 2.5
        n = np.ceil((high - low) / cell).astype(int) + 1
        axes = [low[i] + np.arange(n[i], dtype=F) * cell for i in range(3)]
        grid = np.empty(tuple(n), dtype=F)
        yz = np.stack(np.meshgrid(axes[1], axes[2], indexing="ij"), axis=-1).reshape(-1, 2)
        for start in range(0, n[0], 12):  # A slice at a time keeps memory down.
            xs = axes[0][start : start + 12]
            p = np.empty((len(xs) * len(yz), 3), dtype=F)
            p[:, 0] = np.repeat(xs, len(yz))
            p[:, 1:] = np.tile(yz, (len(xs), 1))
            grid[start : start + 12] = self.distance(p).reshape(len(xs), n[1], n[2])
        v, f, _, _ = marching_cubes(grid, 0.0, spacing=(cell,) * 3)
        v = v.astype(F) + low
        f = f[:, ::-1].astype(np.int64)
        if len(f) > self.tris:
            v, f = fast_simplification.simplify(v.astype(F), f.astype(np.int32), target_count=self.tris, agg=4)
            v, f = np.asarray(v, dtype=F), np.asarray(f, dtype=np.int64)
        v = self.settle(v, cell)
        furry = any(mat.hair for lump in self.lumps for _, mat, _ in lump.pieces)  # Hairs of two colours mix where they meet, so no line is needed.
        for _ in range(8 if self.exact and not furry else 0):  # Big flat sides start with big triangles, which take a few goes.
            v, f, done = self.sharpen(v, f, cell)
            if done:
                break
        # Marching cubes does not promise which way is out, so ask the clay.
        a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
        n_face = np.cross(b - a, c - a)
        out = self.slope((a + b + c) / 3)
        if (np.einsum("ij,ij->i", n_face, out) < 0).mean() > 0.5:
            f = f[:, ::-1]
        return v, f

    def settle(self, v: np.ndarray, cell: float) -> np.ndarray:
        """Slides points onto the true surface."""
        for _ in range(3):
            d = np.clip(self.distance(v), -cell, cell)
            v = v - self.slope(v) * d[:, None] * 0.9
        return v

    def sharpen(self, v: np.ndarray, f: np.ndarray, cell: float) -> tuple[np.ndarray, np.ndarray, bool]:
        """Splits triangles that straddle two paints, so that the line between them is smooth."""
        who = self.paint(v)[1].argmax(axis=1)
        edges = [(0, 1), (1, 2), (2, 0)]
        split = np.zeros((len(f), 3), dtype=bool)
        for e, (i, j) in enumerate(edges):
            a, b = f[:, i], f[:, j]
            long = np.linalg.norm(v[a] - v[b], axis=1)
            split[:, e] = (who[a] != who[b]) & (long > cell * 1.15)
            # A thin stripe can cross a long edge without touching either end, so look along it as well.
            far = np.flatnonzero((long > cell * 3) & (who[a] == who[b]))
            for t in (0.2, 0.35, 0.5, 0.65, 0.8) if self.patches and len(far) else ():
                between = v[a[far]] * (1 - t) + v[b[far]] * t
                split[far, e] |= self.paint(between)[1].argmax(axis=1) != who[a[far]]
        if not split.any():
            return v, f, True
        pairs = np.concatenate([np.sort(f[split[:, e]][:, list(edges[e])], axis=1) for e in range(3)])
        unique = np.unique(pairs, axis=0)
        middles = self.settle((v[unique[:, 0]] + v[unique[:, 1]]) / 2, cell)
        where = {(int(a), int(b)): len(v) + i for i, (a, b) in enumerate(unique)}
        faces = [f[~split.any(axis=1)]]
        extra: list[tuple[int, int, int]] = []

        def mid(a: int, b: int) -> int | None:
            return where.get((min(a, b), max(a, b)))

        for tri in f[split.any(axis=1)]:
            a, b, c = (int(i) for i in tri)
            for _ in range(3):  # Turn it so that the first side is split and the last is not, if possible.
                if mid(a, b) is not None and (mid(c, a) is None or mid(b, c) is not None and mid(c, a) is not None):
                    break
                a, b, c = b, c, a
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            if ab is not None and bc is not None and ca is not None:
                extra += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
            elif ab is not None and bc is not None:
                extra += [(a, ab, c), (ab, bc, c), (ab, b, bc)]
            elif ab is not None:
                extra += [(a, ab, c), (ab, b, c)]
            else:
                extra.append((a, b, c))
        faces.append(np.asarray(extra, dtype=np.int64))
        return np.vstack([v, middles]).astype(F), np.concatenate(faces), False

    def paint(self, p: np.ndarray) -> tuple[list[Mat], np.ndarray]:
        """How strongly each paint claims each point. The strongest wins, and two are equal along the line between them."""
        _, pieces = self.raw(p)
        mats: list[Mat] = []
        scores: list[np.ndarray] = []

        def claim(mat: Mat, score: np.ndarray) -> None:
            if mat in mats:
                i = mats.index(mat)
                scores[i] = np.maximum(scores[i], score)
            else:
                mats.append(mat)
                scores.append(score)

        for _, mat, d in pieces:
            claim(mat, -d)
        if self.patches:
            for patch in self.patches:
                r = patch.region(p).astype(F)
                others = [d for b, _, d in pieces if patch.on and b not in patch.on]
                if others:
                    mine = np.min([d for b, _, d in pieces if b in patch.on], axis=0)
                    r = np.maximum(r, (mine - np.min(others, axis=0)) / 2)
                claim(patch.mat, np.max(scores, axis=0) - r)
        return mats, np.stack(scores, axis=1)

    def weights(self, p: np.ndarray) -> dict[str, np.ndarray]:
        _, pieces = self.raw(p)
        by_bone: dict[str, np.ndarray] = {}
        for bone, _, d in pieces:
            by_bone[bone] = np.minimum(by_bone[bone], d) if bone in by_bone else d
        near = np.min(list(by_bone.values()), axis=0)
        return {b: np.exp(-(d - near) / self.joint) for b, d in by_bone.items()}


# --- hard parts ----------------------------------------------------------------------------------


@dataclass
class Solid:
    """A machined part: wheels, eyes, planks."""

    v: np.ndarray
    n: np.ndarray
    f: np.ndarray
    #: Colour of each point, as a share of its paint. Left out, it is the paint itself.
    tone: np.ndarray | None = None
    #: Which leaf each point belongs to and where that leaf is joined on, so that phones can have fewer, bigger ones.
    leaf: np.ndarray | None = None
    root: np.ndarray | None = None

    def moved(self, at: Vec = (0, 0, 0), rot: Vec | np.ndarray | None = None, scale: float | Vec = 1) -> "Solid":
        s = radii(scale)
        m = np.eye(3, dtype=F) if rot is None else rot if isinstance(rot, np.ndarray) and rot.ndim == 2 else turn(rot)  # type: ignore[arg-type]
        n = self.n / s
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        f = self.f if np.prod(s) > 0 else self.f[:, ::-1]
        return Solid((self.v * s) @ m.T + vec(at), n @ m.T, f, self.tone, self.leaf, None if self.root is None else (self.root * s) @ m.T + vec(at))

    def toned(self, shade: float | Vec) -> "Solid":
        """The same thing, a little lighter or darker."""
        return replace(self, tone=np.tile(radii(shade), (len(self.v), 1)) * (1 if self.tone is None else self.tone))


def _grid(nu: int, nv: int, flip: bool = False) -> np.ndarray:
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    a = (i * (nv + 1) + j).ravel()
    b, c, d = a + nv + 1, a + 1, a + nv + 2
    f = np.concatenate([np.stack([a, b, c], 1), np.stack([b, d, c], 1)])
    return f[:, ::-1] if flip else f


def sphere(r: float | Vec, seg: int = 16) -> Solid:
    u = np.linspace(0, 2 * np.pi, seg + 1)
    w = np.linspace(0, np.pi, seg // 2 + 1)
    uu, ww = np.meshgrid(u, w, indexing="ij")
    n = np.stack([np.sin(ww) * np.sin(uu), np.cos(ww), np.sin(ww) * np.cos(uu)], axis=-1).reshape(-1, 3).astype(F)
    s = Solid(n.copy(), n, _grid(seg, seg // 2)[:, ::-1])
    return s.moved(scale=r)


def lathe(profile: Sequence[Sequence[float]], seg: int = 24, crease: float = 40, axis: str = "y") -> Solid:
    """Spins a profile of (radius, height) points, from the bottom up, around the upright axis."""
    if profile[0][0] < 1e-6 and profile[-1][0] < 1e-6:  # A whole solid, so there is only one way out.
        r, h = np.asarray(profile, dtype=float).T
        if float(r[:-1] @ h[1:] - r[1:] @ h[:-1]) < 0:
            profile = list(profile)[::-1]
    p = np.asarray(profile, dtype=float)
    keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]
    p = p[keep]
    e = np.diff(p, axis=0)
    seg_n = np.stack([e[:, 1], -e[:, 0]], axis=1)
    seg_n /= np.linalg.norm(seg_n, axis=1, keepdims=True) + 1e-12
    pts, ns, faces = [], [], []
    for i in range(len(e)):
        def corner(j: int, other: int) -> np.ndarray:
            if 0 <= other < len(e) and seg_n[i] @ seg_n[other] > math.cos(math.radians(crease)):
                m = seg_n[i] + seg_n[other]
                return m / np.linalg.norm(m)
            return seg_n[i]

        u = np.linspace(0, 2 * np.pi, seg + 1)
        base = sum(len(x) for x in pts)
        for q, m in ((p[i], corner(i, i - 1)), (p[i + 1], corner(i + 1, i + 1))):
            pts.append(np.stack([q[0] * np.sin(u), np.full_like(u, q[1]), q[0] * np.cos(u)], axis=1))
            ns.append(np.stack([m[0] * np.sin(u), np.full_like(u, m[1]), m[0] * np.cos(u)], axis=1))
        a = base + np.arange(seg)
        b = a + seg + 1
        if p[i][0] > 1e-6:
            faces.append(np.stack([a, a + 1, b], 1))
        if p[i + 1][0] > 1e-6:
            faces.append(np.stack([a + 1, b + 1, b], 1))
    s = Solid(np.vstack(pts).astype(F), np.vstack(ns).astype(F), np.vstack(faces))
    return s if axis == "y" else s.moved(rot=(0, 0, -90) if axis == "x" else (90, 0, 0))


def cylinder(r: float, half: float, soft: float = 0.01, seg: int = 24, axis: str = "y", top: float | None = None) -> Solid:
    """A round bar with softened edges. `top` makes it a cone."""
    t = r if top is None else top
    s = min(soft, half * 0.9, r * 0.9)
    arc = [(math.sin(a), math.cos(a)) for a in np.linspace(0, math.pi / 2, 4)]
    rise = min(s, max(t, 1e-4) * 0.9)
    low = [(0, -half)] + [(r - s + s * x, -half + s - s * c) for x, c in arc]
    high = [(max(t - rise + rise * c, 0), half - rise + rise * x) for x, c in arc] + [(0, half)]
    return lathe(low + high, seg, 50, axis)


def ring(big: float, small: float, seg: int = 24, tube: int = 10, axis: str = "y", arc: float = 360) -> Solid:
    u = np.linspace(0, math.radians(arc), seg + 1)
    w = np.linspace(0, 2 * np.pi, tube + 1)
    uu, ww = np.meshgrid(u, w, indexing="ij")
    n = np.stack([np.cos(ww) * np.sin(uu), np.sin(ww), np.cos(ww) * np.cos(uu)], axis=-1).reshape(-1, 3)
    centre = np.stack([big * np.sin(uu), np.zeros_like(uu), big * np.cos(uu)], axis=-1).reshape(-1, 3)
    s = Solid((centre + n * small).astype(F), n.astype(F), _grid(seg, tube))
    return s if axis == "y" else s.moved(rot=(0, 0, -90) if axis == "x" else (90, 0, 0))


def rod(points: Sequence[Vec], r: float | Sequence[float], seg: int = 8, steps: int = 12, smooth: bool = True) -> Solid:
    """A bent bar with rounded ends."""
    path = curve(points, steps) if smooth else np.asarray(points, dtype=F)
    n = len(path)
    rs = np.full(n, r) if np.isscalar(r) else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r)  # type: ignore[arg-type]
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True) + 1e-9
    side = np.cross(tangent[0], [0, 1, 0] if abs(tangent[0][1]) < 0.9 else [1, 0, 0])
    rings, normals = [], []
    caps = [(0.0, 0.0), (0.7, 0.72)]
    rows = [(path[0] - tangent[0] * rs[0] * c, 0, k, -1.0) for k, c in ((0.02, 1), (0.71, 0.71))]
    rows += [(path[i], i, 1.0, 0.0) for i in range(n)]
    rows += [(path[-1] + tangent[-1] * rs[-1] * c, n - 1, k, 1.0) for k, c in ((0.71, 0.71), (0.02, 1))]
    del caps
    w = np.linspace(0, 2 * np.pi, seg + 1)
    for at, i, k, end in rows:
        t = tangent[i]
        side = side - t * (side @ t)
        side = side / (np.linalg.norm(side) + 1e-9)
        up = np.cross(t, side)
        out = np.cos(w)[:, None] * side + np.sin(w)[:, None] * up
        rings.append(at + out * rs[i] * k)
        m = out * k + t * end * math.sqrt(max(0, 1 - k * k))
        normals.append(m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-9))
    return Solid(np.vstack(rings).astype(F), np.vstack(normals).astype(F), _grid(len(rows) - 1, seg))


def block(half: Vec, soft: float = 0.012, steps: int = 1) -> Solid:
    """A box with rounded edges. Very small ones, or any with no `steps`, are left square, since nobody could tell."""
    h = vec(half)
    if steps == 0 or np.sort(h)[1] < 0.0075:
        vs, ns, fs = [], [], []
        for axis in range(3):
            a, b = [i for i in range(3) if i != axis]
            for sign in (-1, 1):
                p, n = np.zeros((4, 3)), np.zeros((4, 3))
                p[:, axis], n[:, axis] = sign, sign
                p[:, a], p[:, b] = (-1, 1, 1, -1), (-1, -1, 1, 1)
                fs += [(len(vs) * 4 + i, len(vs) * 4 + j, len(vs) * 4 + k) for i, j, k in ((0, 1, 2), (0, 2, 3))]
                vs.append(p * h)
                ns.append(n)
        return Solid(np.vstack(vs).astype(F), np.vstack(ns).astype(F), np.asarray(fs))
    s = float(min(soft, h.min() * 0.98))
    inner = h - s
    t = np.r_[-1 - np.linspace(1, 0, steps + 1), 1 + np.linspace(0, 1, steps + 1)]  # Bevel, flat, bevel.
    m = len(t) - 1
    vs, ns, fs = [], [], []
    for axis in range(3):
        for sign in (-1, 1):
            a, b = [i for i in range(3) if i != axis]
            tu, tv = np.meshgrid(t, t, indexing="ij")
            p = np.empty((tu.size, 3))
            bend = np.pi / 4
            for i, tt in ((a, tu.ravel()), (b, tv.ravel())):
                over = np.maximum(np.abs(tt) - 1, 0) * np.sign(tt)
                p[:, i] = np.tan(over * bend)
            p[:, axis] = sign
            n = p / np.linalg.norm(p, axis=1, keepdims=True)
            centre = np.empty_like(p)
            centre[:, a] = np.sign(tu.ravel()) * inner[a]
            centre[:, b] = np.sign(tv.ravel()) * inner[b]
            centre[:, axis] = sign * inner[axis]
            base = sum(len(x) for x in vs)
            vs.append(centre + n * s)
            ns.append(n)
            flip = (sign > 0) == (axis == 1)
            fs.append(_grid(m, m, flip) + base)
    return Solid(np.vstack(vs).astype(F), np.vstack(ns).astype(F), np.vstack(fs))


def join(*solids: Solid) -> Solid:
    base = np.cumsum([0] + [len(s.v) for s in solids[:-1]])
    tone = np.vstack([np.ones_like(s.v) if s.tone is None else s.tone for s in solids]).astype(F) if any(s.tone is not None for s in solids) else None
    leaf = root = None
    if any(s.leaf is not None for s in solids):
        first = np.cumsum([0] + [0 if s.leaf is None else int(s.leaf.max()) + 1 for s in solids[:-1]])
        leaf = np.concatenate([np.full(len(s.v), -1) if s.leaf is None else s.leaf + b for s, b in zip(solids, first)])
        root = np.vstack([s.v if s.root is None else s.root for s in solids])
    return Solid(np.vstack([s.v for s in solids]), np.vstack([s.n for s in solids]), np.vstack([s.f + b for s, b in zip(solids, base)]), tone, leaf, root)


# --- models --------------------------------------------------------------------------------------


@dataclass
class Bone:
    name: str
    parent: str | None
    at: np.ndarray


@dataclass
class Model:
    """A finished toy: clay and solid parts on a set of bones, with a resting pose and a tapped one."""

    name: str
    #: Which way it likes to stand, in degrees. Positive turns it towards the right-hand page.
    yaw: float = 28
    bones: dict[str, Bone] = field(default_factory=dict)
    clays: list[Clay] = field(default_factory=list)
    #: Real animals, taken from life. See studio/pelt.py.
    pelts: list = field(default_factory=list)
    solids: list[tuple[str, Mat, Solid]] = field(default_factory=list)
    poses: dict[str, dict[str, dict[str, list[float]]]] = field(default_factory=lambda: {"a": {}, "b": {}})
    hidden: dict[str, set[str]] = field(default_factory=lambda: {"a": set(), "b": set()})
    #: Parts that come out of the dark when tapped, so the shade they rest in must not be baked into them.
    bright: set[str] = field(default_factory=set)
    #: How it behaves: "floats", "flies" and so on. Read by the app.
    traits: dict[str, object] = field(default_factory=dict)
    #: Which way the hair on each bone lies: a direction, or a function from points to directions.
    combs: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.bone("root", (0, 0, 0), None)

    def bone(self, name: str, at: Vec, parent: str | None = "root") -> str:
        self.bones[name] = Bone(name, parent, vec(at))
        return name

    def clay(self, k: float = 0.05, detail: int = 92, tris: int = 4600, joint: float = 0.03) -> Clay:
        c = Clay(k, detail, tris, joint)
        self.clays.append(c)
        return c

    def solid(self, bone: str, mat: Mat, *solids: Solid) -> "Model":
        self.solids.append((bone, mat, join(*solids) if len(solids) > 1 else solids[0]))
        return self

    def comb(self, bone: str, way) -> "Model":
        """Lays the hair on a bone. `way` is a direction, or works one out for every point."""
        self.combs[bone] = way
        return self

    def lie(self, bone: str, p: np.ndarray) -> np.ndarray:
        """Which way the hair lies at each point that belongs to a bone."""
        way = self.combs.get(bone)
        if callable(way):
            d = np.asarray(way(p), dtype=F)
        elif way is not None:
            d = np.tile(vec(way), (len(p), 1))  # type: ignore[arg-type]
        elif bone.startswith("ear"):
            d = p - self.bones[bone].at + vec((0, 0.01, 0))
        elif bone.startswith("tail"):
            d = p - self.bones[bone].at + vec((0, 0, -0.03))
        elif bone.startswith("head"):  # Away from the nose.
            d = p - (self.bones[bone].at + vec((0, 0.02, 0.6)))
        elif bone.startswith(("leg", "arm")):
            d = np.tile(vec((0, -1, -0.1)), (len(p), 1))
        else:
            d = np.tile(vec((0, -0.55, -0.85)), (len(p), 1))
        return d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9)

    def pose(self, which: str, **bones) -> "Model":
        """Turns bones, in degrees. Give a dict with r, t or s to move or scale as well."""
        for name, value in bones.items():
            if name not in self.bones:
                raise KeyError(f"{self.name} has no bone called {name}")
            entry = dict(value) if isinstance(value, dict) else {"r": value}
            if "s" in entry and np.isscalar(entry["s"]):
                entry["s"] = [entry["s"]] * 3
            self.poses[which].setdefault(name, {}).update({k: [float(x) for x in v] for k, v in entry.items()})
        return self

    def only(self, which: str, *bones: str) -> "Model":
        """These parts are seen in one pose and hidden in the other."""
        self.hidden["b" if which == "a" else "a"].update(bones)
        return self
