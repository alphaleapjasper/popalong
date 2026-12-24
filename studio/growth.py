"""How plants grow: branches that fork, leaves set along them, petals, needles and blades.

The method follows `geo_trees.py` in Squirrel View (MIT License, see THIRD-PARTY.md): wood first, as tubes that narrow and
wander, and then real leaves, each its own small folded sheet with its own size, turn and shade of green.
"""
from __future__ import annotations

from clay import *  # noqa: F403

UP = np.array([0, 1, 0], dtype=F)


# --- what plants are made of ---------------------------------------------------------------------


def bark(hex: str = "#6e5a48", along: str = "y") -> Mat:
    return Mat(hex, rough=0.92, fuzz=0, stuff="bark", along=along)


def leafy(hex: str) -> Mat:
    return Mat(hex, rough=0.46, fuzz=0, stuff="leaf")


def petal(hex: str) -> Mat:
    return Mat(hex, rough=0.6, fuzz=0.2, stuff="leaf")


def mossy(hex: str = "#5c7030") -> Mat:
    return Mat(hex, rough=0.95, fuzz=0.7, stuff="moss")


# --- small helpers -------------------------------------------------------------------------------


def unit(v: np.ndarray) -> np.ndarray:
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def frames(way: np.ndarray, spin: np.ndarray) -> np.ndarray:
    """For each direction, a frame whose y axis points along it, turned about it by `spin`."""
    y = unit(way)
    helper = np.where(np.abs(y[:, 1:2]) < 0.94, [[0, 1, 0]], [[1, 0, 0]])
    x = unit(np.cross(helper, y))
    z = np.cross(x, y)
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    return np.stack([x * c + z * s, y, z * c - x * s], axis=2).astype(F)


# --- wood ----------------------------------------------------------------------------------------


def limb(path: np.ndarray, r0: float, r1: float, seg: int = 7, flare: float = 0.0, lumps: float = 0.05, seed: int = 0) -> Solid:
    """A branch: round, but never perfectly, and wider where it meets the ground."""
    r = np.random.default_rng(seed)
    n = len(path)
    t = np.linspace(0, 1, n)
    rs = r0 + (r1 - r0) * t**0.8 + flare * np.exp(-t * 14)
    solid = rod([tuple(p) for p in path], rs, seg, n - 1, smooth=False)
    a = np.arctan2(solid.n[:, 0], solid.n[:, 2])
    wave = np.sin(a * 3 + solid.v[:, 1] * 9 + r.random() * 6) * 0.6 + np.sin(a * 5 - solid.v[:, 1] * 17 + r.random() * 6) * 0.4
    near = np.exp(-np.clip(solid.v[:, 1:2] - path[0][1], 0, None) * 6)
    solid.v = (solid.v + solid.n * (wave[:, None] * lumps * (r0 * (0.5 + 2.2 * near * (flare > 0))))).astype(F)
    return solid


def wander(start: Vec, end: Vec, steps: int, stray: float, seed: int, sag: float = 0.0) -> np.ndarray:
    """A path between two places that never quite goes straight there."""
    r = np.random.default_rng(seed)
    t = np.linspace(0, 1, steps + 1)[:, None]
    a, b = vec(start), vec(end)
    p = a * (1 - t) + b * t
    long = float(np.linalg.norm(b - a))
    for k in (1, 2, 3):
        p = p + np.sin(t * np.pi * k) * r.normal(0, stray * long / k, 3)
    p[:, 1] += (np.sin(t * np.pi)[:, 0] * sag * long).astype(F)
    return p.astype(F)


def boughs(trunk: np.ndarray, r0: float, tops: Sequence[Vec], seed: int, forks: int = 3, twigs: int = 2, stray: float = 0.06, low: float = 0.45) -> list[Solid]:
    """Main branches from a trunk to each part of the crown, each forking on its way."""
    r = np.random.default_rng(seed)
    out = []
    for i, top in enumerate(tops):
        at = low + (0.97 - low) * (i + 0.5) / len(tops)
        k = at * (len(trunk) - 1)
        j = min(int(k), len(trunk) - 2)
        start = trunk[j] * (1 - k + j) + trunk[j + 1] * (k - j)
        big = r0 * (0.52 - 0.18 * at)
        path = wander(start, top, 7, stray, seed * 31 + i, 0.06)
        out.append(limb(path, big, big * 0.34, 6, seed=seed + i))
        for f in range(forks):
            m = 2 + int(r.integers(0, 5))
            way = unit(path[min(m + 1, 7)] - path[m] + r.normal(0, 0.09, 3))
            side = unit(way + r.normal(0, 0.75, 3) + vec((0, 0.25, 0)))
            long = float(np.linalg.norm(vec(top) - start)) * r.uniform(0.28, 0.5)
            branch = wander(path[m], path[m] + side * long, 5, stray, seed * 77 + i * 9 + f, 0.05)
            thin = big * (0.42 - 0.04 * m)
            out.append(limb(branch, thin, thin * 0.3, 5, seed=seed + i * 7 + f))
            for g in range(twigs):
                n = 2 + int(r.integers(0, 3))
                end = branch[n] + unit(side + r.normal(0, 0.8, 3)) * long * r.uniform(0.3, 0.6)
                out.append(limb(wander(branch[n], end, 3, stray, seed * 5 + i * 99 + f * 11 + g), thin * 0.42, thin * 0.14, 4, seed=g))
    return out


# --- leaves --------------------------------------------------------------------------------------

#: Each shape is points (across, along, up) for a leaf one unit long, and its triangles. All of them are folded along the rib.
SHAPES: dict[str, tuple[np.ndarray, np.ndarray]] = {
    "oval": (np.array([(0, 0, 0), (0.3, 0.42, 0.09), (0, 1, -0.1), (-0.3, 0.42, 0.09)]), np.array([(0, 1, 2), (0, 2, 3)])),
    "long": (np.array([(0, 0, 0), (0.12, 0.35, 0.03), (0, 1, -0.16), (-0.12, 0.35, 0.03)]), np.array([(0, 1, 2), (0, 2, 3)])),
    "round": (np.array([(0, 0, 0), (0.42, 0.3, 0.06), (0.34, 0.78, 0.05), (0, 1, -0.05), (-0.34, 0.78, 0.05), (-0.42, 0.3, 0.06)]), np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)])),
    "needle": (np.array([(-0.022, 0, 0), (0.022, 0, 0), (0, 1, 0)]), np.array([(0, 1, 2)])),
    "petal": (np.array([(0, 0, 0), (0.2, 0.3, 0.05), (0.27, 0.68, 0.0), (0.12, 0.97, -0.08), (-0.12, 0.97, -0.08), (-0.27, 0.68, 0.0), (-0.2, 0.3, 0.05), (0, 0.6, -0.05)]), np.array([(0, 1, 7), (1, 2, 7), (2, 3, 7), (3, 4, 7), (4, 5, 7), (5, 6, 7), (6, 0, 7)])),
    "ray": (np.array([(0, 0, 0), (0.15, 0.22, 0.03), (0.19, 0.55, 0.0), (0.1, 0.85, -0.05), (0, 1, -0.1), (-0.1, 0.85, -0.05), (-0.19, 0.55, 0.0), (-0.15, 0.22, 0.03), (0, 0.5, -0.05)]), np.array([(0, 1, 8), (1, 2, 8), (2, 3, 8), (3, 4, 8), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 0, 8)])),
    "oak": (np.array([(0, 0, 0), (0.1, 0.2, 0.02), (0.26, 0.34, 0.05), (0.15, 0.45, 0.02), (0.33, 0.62, 0.05), (0.18, 0.74, 0.02), (0.18, 0.9, 0.0), (0, 1, -0.06), (-0.18, 0.9, 0.0), (-0.18, 0.74, 0.02), (-0.33, 0.62, 0.05), (-0.15, 0.45, 0.02), (-0.26, 0.34, 0.05), (-0.1, 0.2, 0.02)]), np.array([(0, 1, 3), (1, 2, 3), (0, 3, 7), (3, 4, 5), (3, 5, 7), (5, 6, 7), (0, 7, 11), (7, 9, 11), (7, 8, 9), (9, 10, 11), (0, 11, 13), (11, 12, 13)])),
}


def leaves(at: np.ndarray, way: np.ndarray, size: np.ndarray | float, seed: int, shape: str = "oval", round_: np.ndarray | None = None, soft: float = 0.6, spin: float | None = None, uneven: float = 0.16, warm: float = 0.1, wide: float = 1.0) -> Solid:
    """Sets one leaf at every place. `round_` is which way is out of the crown, which is mixed into the shading so that a tree looks full instead of glittering."""
    r = np.random.default_rng(seed)
    n = len(at)
    pts, tri = SHAPES[shape]
    pts = pts * [wide, 1, 1]
    f = frames(way, r.uniform(0, 6.28, n) if spin is None else np.full(n, spin) + r.normal(0, 0.35, n))
    big = (np.full(n, size) if np.isscalar(size) else np.asarray(size)) * r.uniform(0.72, 1.2, n)
    v = at[:, None] + np.einsum("nij,kj->nki", f, pts) * big[:, None, None]
    a, b, c = (pts[tri[:, i]] for i in range(3))
    faces = unit(np.cross(b - a, c - a))
    flat = np.zeros((len(pts), 3))
    for t, m in zip(tri, faces):
        flat[t] += m
    normals = np.einsum("nij,kj->nki", f, unit(flat))
    if round_ is not None:
        out = unit(round_)[:, None]
        normals = np.where((normals * out).sum(-1, keepdims=True) < 0, -normals, normals)
        normals = unit(normals * (1 - soft) + out * soft)
    shade = 1 + r.normal(0, uneven, (n, 1))
    old = r.random((n, 1)) ** 4 * warm * 3
    tone = np.hstack([shade * (1 + old * 1.3), shade * (1 + old * 0.25), shade * (1 - old)])
    k = len(pts)
    return Solid(
        v.reshape(-1, 3).astype(F), normals.reshape(-1, 3).astype(F),
        (tri[None] + (np.arange(n) * k)[:, None, None]).reshape(-1, 3),
        np.repeat(np.clip(tone, 0.4, 2), k, axis=0).astype(F), np.repeat(np.arange(n), k), np.repeat(at, k, axis=0).astype(F),
    )


def crown(blobs: Sequence[tuple[float, float, float, float]], count: int, size: float, seed: int, shape: str = "oval", squash: float = 0.86, droop: float = 0.35, gaps: float = 0.32, soft: float = 0.6, wide: float = 1.0, deep: float = 0.3) -> Solid:
    """Leaves in and around round masses, thickest near the outside, with ragged holes where the sky shows through."""
    r = np.random.default_rng(seed)
    b = np.asarray(blobs, dtype=float)
    share = b[:, 3] ** 2
    who = r.choice(len(b), count * 3, p=share / share.sum())
    way = unit(r.normal(size=(count * 3, 3)))
    far = 1 - deep * r.random(count * 3) ** 1.6 + 0.12 * r.normal(size=count * 3)
    p = b[who, :3] + way * (b[who, 3] * far)[:, None] * [1, squash, 1]
    # Leave out whatever would be buried inside another mass, or falls in a gap.
    inside = np.zeros(len(p), dtype=bool)
    for i, (x, y, z, big) in enumerate(b):
        inside |= (who != i) & (np.linalg.norm((p - [x, y, z]) / [1, squash, 1], axis=1) < big * 0.72)
    clump = np.sin(p[:, 0] * 13 + seed) * np.sin(p[:, 1] * 15 + 1.7 * seed) * np.sin(p[:, 2] * 14 + 0.6 * seed)
    p, way = (q[~inside & (clump > -0.75 + gaps)] for q in (p, way)) if gaps > 0.6 else (q[~inside & (clump > -1 + gaps * 1.6)] for q in (p, way))
    p, way = p[:count], way[:count]
    middle = b[:, :3].mean(axis=0)
    out = unit(way * 0.65 + unit(p - middle) * 0.5)
    lean = unit(out * 0.75 + r.normal(0, 0.55, p.shape) - UP * droop)
    return leaves(p.astype(F), lean, size, seed + 1, shape, out, soft, wide=wide)


def tree(m: Model, *, high: float, trunk: float, blobs: Sequence[tuple[float, float, float, float]], leaf: Mat, wood: Mat, count: int = 3600, size: float = 0.07, shape: str = "oval", seed: int = 1, lean: float = 0.03, second: Mat | None = None, gaps: float = 0.32, droop: float = 0.35, forks: int = 3, wide: float = 1.0, low: float = 0.45) -> None:
    """A broad-leaved tree: trunk, boughs to each mass of the crown, and its leaves."""
    top = max(b[1] for b in blobs)
    path = wander((0, -0.02, 0), (lean, min(high, top), lean * 0.4), 12, 0.018, seed)
    m.solid("root", wood, limb(path, trunk, trunk * 0.26, 14, flare=trunk * 0.7, lumps=0.09, seed=seed), *boughs(path, trunk, [b[:3] for b in blobs], seed, forks, low=low))
    if second:
        m.solid("root", leaf, crown(blobs, count // 2, size, seed, shape, droop=droop, gaps=gaps, wide=wide))
        m.solid("root", second, crown(blobs, count - count // 2, size, seed + 50, shape, droop=droop, gaps=gaps, wide=wide))
    else:
        m.solid("root", leaf, crown(blobs, count, size, seed, shape, droop=droop, gaps=gaps, wide=wide))


def frond(start: Vec, way: Vec, long: float, pairs: int, wide: float, droop: float, seed: int, leaf: float = 0.5, tilt: float = 0.5, shape: str = "long") -> tuple[Solid, Solid]:
    """A fern or a palm leaf: a rib that arches over, with leaflets down both sides. Returns the rib and the leaflets."""
    r = np.random.default_rng(seed)
    a, d = vec(start), unit(vec(way))
    t = np.linspace(0, 1, 9)[:, None]
    path = a + d * long * t + vec((0, -1, 0)) * droop * long * t**2.2
    rib = limb(path.astype(F), long * 0.012, long * 0.004, 4, lumps=0)
    s = np.repeat(np.linspace(0.12, 0.99, pairs), 2)
    side = np.tile([1.0, -1.0], pairs)
    at = np.stack([np.interp(s, t[:, 0], path[:, i]) for i in range(3)], axis=1)
    slope = np.gradient(path, axis=0)
    along = unit(np.stack([np.interp(s, t[:, 0], slope[:, i]) for i in range(3)], axis=1))
    across = unit(np.cross(along, UP)) * side[:, None]
    above = unit(np.cross(across, along) * side[:, None])
    lean = unit(across + along * tilt + above * 0.12 + r.normal(0, 0.05, across.shape))
    size = long * leaf * wide * np.sin(np.clip(s * 0.93 + 0.1, 0, 1) * np.pi) ** 0.6
    return rib, leaves(at.astype(F), lean, size, seed, shape, above, 0.75, uneven=0.1)


def sprigs(path: np.ndarray, count: int, size: float, seed: int, shape: str = "oval", spread: float = 1.0, start: float = 0.15) -> Solid:
    """Leaves spiralling up a stem."""
    r = np.random.default_rng(seed)
    s = np.linspace(start, 1, count)
    t = np.linspace(0, 1, len(path))
    at = np.stack([np.interp(s, t, path[:, i]) for i in range(3)], axis=1)
    slope = unit(np.gradient(path, axis=0))
    along = unit(np.stack([np.interp(s, t, slope[:, i]) for i in range(3)], axis=1))
    a = np.arange(count) * 2.39996 + r.random() * 6
    out = np.stack([np.cos(a), np.zeros(count), np.sin(a)], axis=1)
    way = unit(out * spread + along * 0.55)
    return leaves(at.astype(F), way, size * (1.15 - 0.5 * s), seed, shape, unit(out + UP * 0.9), 0.6, spin=0)


def blades(spots: np.ndarray, high: np.ndarray, wide: float, bend: float, seed: int, steps: int = 4, way: np.ndarray | None = None) -> Solid:
    """Grass, reeds and long leaves: strips that arch over as they rise."""
    r = np.random.default_rng(seed)
    n = len(spots)
    a = r.uniform(0, 6.28, n) if way is None else way
    over = np.stack([np.cos(a), np.zeros(n), np.sin(a)], axis=1)
    side = np.stack([-np.sin(a), np.zeros(n), np.cos(a)], axis=1)
    lean = bend * r.uniform(0.3, 1.3, n)
    v, m, tone, rows = [], [], [], []
    shade = 1 + r.normal(0, 0.13, n)
    for i in range(steps + 1):
        t = i / steps
        w = wide * (0.75 + 0.6 * t - 1.35 * t * t) if i < steps else 0
        mid = spots + over * (lean * t * t * high)[:, None] + UP * (high * (t - 0.32 * lean * t * t))[:, None]
        for s in (-1, 1):
            v.append(mid + side * w * s)
            m.append(unit(-over * (lean * 1.2 * t)[:, None] + UP * 0.8 + side * s * 0.35 + over * 0.4))
            tone.append((shade * (0.62 + 0.42 * t))[:, None] * np.ones(3))
    k = 2 * (steps + 1)
    v, m, tone = (np.stack(q, axis=1).reshape(-1, 3).astype(F) for q in (v, m, tone))
    for i in range(steps):
        rows += [(i * 2, i * 2 + 1, i * 2 + 2), (i * 2 + 1, i * 2 + 3, i * 2 + 2)]
    f = (np.asarray(rows)[None] + (np.arange(n) * k)[:, None, None]).reshape(-1, 3)
    return Solid(v, m, f, tone, np.repeat(np.arange(n), k), np.repeat(spots, k, axis=0).astype(F))


def bloom(m: Model, at: Vec, way: Vec, petals: int, long: float, wide: float, cup: float, mat: Mat, seed: int, shape: str = "petal", rows: int = 1, bone: str = "root", twist: float = 0.0) -> None:
    """A ring of petals. `cup` is how far they stand up: 0 lies flat, 1 points straight ahead."""
    r = np.random.default_rng(seed)
    f = facing(vec(way))
    for row in range(rows):
        n = petals
        a = (np.arange(n) + 0.5 * (row % 2)) / n * 2 * np.pi + twist
        lift = np.clip(cup + row * 0.22 + r.normal(0, 0.05, n), -0.4, 1.2)
        out = np.stack([np.cos(a) * np.cos(lift * 1.4), np.sin(a) * np.cos(lift * 1.4), np.sin(lift * 1.4)], axis=1) @ f.T
        size = long * (1 - 0.16 * row) * r.uniform(0.92, 1.08, n)
        pts, tri = SHAPES[shape]
        pts = pts * [wide, 1, 1]
        front = f[:, 2]
        x = unit(np.cross(out, np.tile(front, (n, 1)) + 1e-4))
        z = np.cross(x, out)
        frame = np.stack([x, out, z], axis=2)
        v = vec(at) + np.einsum("nij,kj->nki", frame, pts) * size[:, None, None]
        nn = np.repeat(unit(z * 0.8 + front * 0.4)[:, None], len(pts), axis=1)
        tone = (1 + r.normal(0, 0.05, (n, 1)))[:, None] * (0.78 + 0.26 * pts[None, :, 1:2]) * np.ones(3)
        m.solid(bone, mat, Solid(v.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), (tri[None] + (np.arange(n) * len(pts))[:, None, None]).reshape(-1, 3), tone.reshape(-1, 3).astype(F)))


def scatter(count: int, wide: float, deep: float, seed: int, y: float = 0.0) -> np.ndarray:
    """Places spread over an oval."""
    r = np.random.default_rng(seed)
    a, q = r.uniform(0, 6.28, count), np.sqrt(r.random(count))
    return np.stack([np.cos(a) * q * wide, np.full(count, y), np.sin(a) * q * deep], axis=1).astype(F)


def cluster(m: Model, at: Vec, high: float, r: float, mat: Mat, seed: int, bone: str = "root") -> None:
    """A bunch of grapes, with bloom on their skins."""
    g = np.random.default_rng(seed)
    n = int(high / r * 5)
    for i in range(n):
        t = i / n
        a, q = i * 2.4, high * 0.34 * math.sin(math.pi * min(1, 0.22 + 0.8 * (1 - t))) * (1 - 0.65 * t) + 0.002
        p = vec(at) + vec((math.cos(a) * q, -t * high, math.sin(a) * q))
        m.solid(bone, mat, sphere((r, r * 1.1, r), 10).moved(p).toned(g.uniform(0.75, 1.35)))
    m.solid(bone, bark("#6c5a3c"), rod([vec(at) + vec((0, r * 3, 0)), at], r * 0.24, 6, 2))
