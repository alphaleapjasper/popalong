"""Trees, flowers, rocks and weather. Props have no bones: they stand still, or sway all in one piece."""
from growth import *  # noqa: F403
from kinds import GOLD
from workshop import toy

R = "root"
OAK_BARK, PINE_BARK, PALE_BARK = bark("#75634f"), bark("#6b4a36"), bark("#8f8474")
SPRING, SUMMER, SHADY = leafy("#7f9a3e"), leafy("#5f8030"), leafy("#456a2a")
STEM = leafy("#5e7c34")
EARTH = Mat("#5c4028", rough=0.95, fuzz=0, stuff="soil")


def stone(hex: str) -> Mat:
    return Mat(hex, rough=0.88, fuzz=0, stuff="rock")


def prop(name: str, detail: int = 84, tris: int = 1500, k: float = 0.05, sways: float = 0) -> tuple[Model, Clay]:
    m = Model(name, yaw=0)
    if sways:
        m.traits["sways"] = sways
    return m, m.clay(k=k, detail=detail, tris=tris, joint=0.01)


def plant(name: str, sways: float = 0.02) -> Model:
    m = Model(name, yaw=0)
    m.traits["sways"] = sways
    return m


# --- trees ---------------------------------------------------------------------------------------

ROUND = [(0, 1.16, 0, 0.4), (-0.32, 1.0, 0.06, 0.29), (0.33, 1.02, 0.03, 0.3), (0.03, 0.96, 0.26, 0.28), (0.02, 1.46, -0.02, 0.29), (0, 0.98, -0.26, 0.28), (-0.2, 1.36, 0.1, 0.24), (0.24, 1.34, 0.08, 0.24)]


@toy
def tree_round() -> Model:
    m = plant("tree-round", 0.018)
    tree(m, high=1.3, trunk=0.075, blobs=ROUND, leaf=SUMMER, second=SPRING, wood=OAK_BARK, count=4300, size=0.072, seed=3)
    return m


@toy
def tree_apple() -> Model:
    m = plant("tree-apple", 0.018)
    blobs = [(x * 1.06, y * 0.95, z, r) for x, y, z, r in ROUND]
    tree(m, high=1.2, trunk=0.085, blobs=blobs, leaf=SUMMER, second=leafy("#6f8e3a"), wood=OAK_BARK, count=4000, size=0.074, seed=8, gaps=0.38)
    r = np.random.default_rng(4)
    red = Mat("#b8281e", rough=0.24, fuzz=0)
    for i in range(26):
        x, y, z, big = blobs[int(r.integers(len(blobs)))]
        d = unit(r.normal(size=3) + vec((0, -0.35, 0.5)))
        at = vec((x, y, z)) + d * big * 0.96
        m.solid(R, red, sphere((0.043, 0.039, 0.043), 12).moved(at).toned((1, 0.8 + 0.9 * r.random() ** 2, 1)))
        m.solid(R, PINE_BARK, rod([at + vec((0, 0.03, 0)), at + vec((0.006, 0.075, 0))], 0.005, 4, 2))
    return m


@toy
def tree_blossom() -> Model:
    m = plant("tree-blossom", 0.018)
    tree(m, high=1.25, trunk=0.07, blobs=ROUND, leaf=petal("#f2c4d0"), second=petal("#fbe6ea"), wood=bark("#5c4a44"), count=3900, size=0.068, shape="round", seed=12, gaps=0.42, droop=0.1)
    m.solid(R, leafy("#8a9a4a"), crown(ROUND, 260, 0.06, 77))
    return m


@toy
def tree_dusk() -> Model:
    """A copper beech, which is dark purple all summer."""
    m = plant("tree-dusk", 0.018)
    tree(m, high=1.3, trunk=0.08, blobs=ROUND, leaf=leafy("#3e2c34"), second=leafy("#553840"), wood=PALE_BARK, count=4300, size=0.072, seed=21)
    return m


@toy
def tree_oak() -> Model:
    m = plant("tree-oak", 0.01)
    blobs = [(0, 1.66, 0, 0.5), (-0.58, 1.42, 0.05, 0.38), (0.6, 1.46, 0.05, 0.38), (-0.28, 1.42, 0.34, 0.34), (0.3, 1.4, 0.35, 0.34), (-0.32, 1.92, 0.08, 0.34), (0.36, 1.92, 0.05, 0.35), (0, 1.5, -0.34, 0.38), (0.02, 2.16, 0, 0.28)]
    tree(m, high=1.7, trunk=0.17, blobs=blobs, leaf=leafy("#54702c"), second=leafy("#6d8a38"), wood=OAK_BARK, count=3000, size=0.105, shape="oak", seed=5, forks=4, low=0.4)
    for i, (x, z) in enumerate(((0.42, 0.14), (-0.4, 0.16), (0.06, 0.44), (0.2, -0.36), (-0.24, -0.32))):
        m.solid(R, OAK_BARK, limb(wander((x * 0.25, 0.2, z * 0.25), (x, -0.03, z), 6, 0.04, 40 + i, -0.12), 0.085, 0.03, 8, seed=i))
    return m


@toy
def tree_pine() -> Model:
    """A Norway spruce: whorls of drooping boughs, thick with needles."""
    m = plant("tree-pine", 0.014)
    r = np.random.default_rng(6)
    trunk = wander((0, -0.02, 0), (0.01, 1.72, 0), 10, 0.006, 6)
    m.solid(R, PINE_BARK, limb(trunk, 0.062, 0.008, 10, flare=0.03, seed=6))
    at, way, out = [], [], []
    wood = []
    for i in range(15):
        y = 0.2 + 1.42 * (i / 14) ** 0.92
        wide = 0.5 * (1 - (y - 0.1) / 1.72) ** 0.86 + 0.02
        n = max(4, round(9 - i * 0.3))
        for j in range(n):
            a = (j + 0.5 * (i % 2)) / n * 6.28 + r.normal(0, 0.12)
            d = vec((math.cos(a), 0, math.sin(a)))
            long = wide * r.uniform(0.86, 1.12)
            path = np.stack([vec((0, y, 0)) + d * long * t + UP * (0.05 * t - 0.26 * t * t) * long * 1.4 for t in np.linspace(0, 1, 6)]).astype(F)
            wood.append(limb(path, 0.011, 0.003, 4, lumps=0))
            side = np.cross(d, UP)
            for t in np.linspace(0.12, 1.0, max(3, int(long * 24))):
                p = np.array([np.interp(t * 5, np.arange(6), path[:, k]) for k in range(3)])
                for s in (-1, 1):
                    reach = 0.085 * (1.15 - t * 0.55) * (0.6 + long)
                    for u in (0.35, 0.8):
                        at.append(p + side * s * reach * u - UP * 0.02 * u)
                        way.append(d * 0.75 + side * s * 0.7 - UP * 0.22 + r.normal(0, 0.14, 3))
                        out.append(d * 0.5 + UP * 0.75)
    m.solid(R, PINE_BARK, *wood)
    at_, way_, out_ = (np.asarray(q, dtype=F) for q in (at, way, out))
    half = np.random.default_rng(1).random(len(at_)) < 0.5
    for pick, mat in ((half, leafy("#2f4c2a")), (~half, leafy("#3f5e34"))):
        m.solid(R, mat, leaves(at_[pick], way_[pick], 0.125, 9, "long", out_[pick], 0.55, uneven=0.16, wide=0.8))
    return m


@toy
def tree_cypress() -> Model:
    m = plant("tree-cypress", 0.024)
    m.solid(R, PINE_BARK, limb(wander((0, -0.02, 0), (0, 0.5, 0), 5, 0.01, 2), 0.05, 0.03, 9, flare=0.02))
    r = np.random.default_rng(9)
    n = 2600
    y = 0.16 + 1.44 * r.random(n) ** 0.92
    wide = 0.17 * np.sin(np.clip((y - 0.08) / 1.56, 0, 1) ** 0.62 * np.pi) ** 0.75 + 0.012
    a = r.uniform(0, 6.28, n)
    q = 1 - 0.35 * r.random(n) ** 2
    p = np.stack([np.cos(a) * wide * q, y, np.sin(a) * wide * q], axis=1).astype(F)
    out = np.stack([np.cos(a), np.full(n, 0.25), np.sin(a)], axis=1)
    for i, mat in enumerate((leafy("#34502c"), leafy("#48663a"))):
        m.solid(R, mat, leaves(p[i::2], (out * 0.42 + UP + r.normal(0, 0.16, p.shape))[i::2], 0.095, 5 + i, "long", out[i::2], 0.6, wide=1.5))
    return m


@toy
def tree_palm() -> Model:
    m = plant("tree-palm", 0.03)
    path = curve([(0, -0.02, 0), (0.1, 0.5, 0), (0.14, 1.0, 0), (0.08, 1.5, 0)], 22)
    # Old leaf scars ring the trunk.
    rings = 0.085 - 0.035 * np.linspace(0, 1, 23) ** 0.5 + 0.007 * (np.arange(23) % 2) + 0.05 * np.exp(-np.linspace(0, 1, 23) * 16)
    m.solid(R, bark("#8c7a64"), rod([tuple(p) for p in path], rings, 14, 22, smooth=False))
    top = path[-1]
    for i in range(15):
        a = i * 2.39996
        lift = 0.95 - 0.95 * i / 14
        way = vec((math.cos(a), lift, math.sin(a)))
        rib, green = frond(top, way, 0.74 + 0.1 * (i % 3), 20, 0.62, 0.42 + 0.2 * (i % 2), 30 + i, 0.44, 0.55)
        m.solid(R, STEM, rib)
        m.solid(R, leafy(("#5f8034", "#4e7030", "#738f3e")[i % 3]), green)
    for i in range(4):
        a = i * 1.6
        m.solid(R, Mat("#5c4020", rough=0.7, stuff="wood"), sphere((0.05, 0.058, 0.05), 12).moved(top + vec((math.sin(a) * 0.075, -0.07, math.cos(a) * 0.075))))
    return m


@toy
def tree_acacia() -> Model:
    m = plant("tree-acacia", 0.01)
    blobs = [(0, 1.3, 0, 0.44), (0.52, 1.24, 0.08, 0.36), (-0.52, 1.22, 0.05, 0.38), (0.12, 1.22, 0.36, 0.34), (0, 1.24, -0.34, 0.34), (0.26, 1.4, 0.02, 0.28), (-0.27, 1.39, 0, 0.28)]
    path = wander((0, -0.02, 0), (0.02, 0.62, 0), 7, 0.05, 3)
    wood = bark("#7c6a52")
    m.solid(R, wood, limb(path, 0.082, 0.055, 12, flare=0.05, seed=3), *boughs(path, 0.09, [(x, y - 0.06, z) for x, y, z, _ in blobs], 3, 3, 2, low=0.75))
    for i, mat in enumerate((leafy("#7c8a3e"), leafy("#94994a"))):
        m.solid(R, mat, crown(blobs, 1700, 0.06, 5 + i, squash=0.3, droop=0.05, gaps=0.3))
    return m


@toy
def tree_fern() -> Model:
    """Tall prehistoric trees with a feathery crown."""
    m = plant("tree-fern", 0.02)
    path = curve([(0, -0.02, 0), (0.04, 0.8, 0), (0, 1.7, 0)], 24)
    rings = 0.1 - 0.035 * np.linspace(0, 1, 25) + 0.009 * (np.arange(25) % 2)
    m.solid(R, bark("#54402e"), rod([tuple(p) for p in path], rings, 14, 24, smooth=False))
    for i in range(17):
        a = i * 2.39996
        rib, green = frond(path[-1], (math.cos(a), 0.9 - 0.045 * i, math.sin(a)), 0.7 + 0.07 * (i % 3), 24, 0.6, 0.5, 60 + i, 0.32, 0.28)
        m.solid(R, STEM, rib)
        m.solid(R, leafy(("#587a34", "#6b8b3c", "#4a6b2e")[i % 3]), green)
    return m


@toy
def tree_willow() -> Model:
    m = plant("tree-willow", 0.02)
    blobs = [(0, 1.62, 0, 0.36), (-0.34, 1.48, 0, 0.26), (0.34, 1.48, 0, 0.26), (0, 1.5, 0.27, 0.25), (0, 1.5, -0.27, 0.25)]
    path = wander((0, -0.02, 0), (0, 1.4, 0), 10, 0.03, 9)
    m.solid(R, OAK_BARK, limb(path, 0.115, 0.04, 14, flare=0.07, seed=9), *boughs(path, 0.115, [b[:3] for b in blobs], 9, 3, 2))
    green = leafy("#8a9c4c")
    m.solid(R, green, crown(blobs, 700, 0.075, 4, "long", wide=1.4))
    r = np.random.default_rng(8)
    for i in range(64):  # Withies hang almost to the ground.
        a, q = i * 2.39996, 0.34 + 0.32 * r.random()
        top = vec((math.cos(a) * q, 1.62 - 0.35 * q + 0.1 * r.random(), math.sin(a) * q * 0.92))
        low = 0.3 + 0.55 * r.random()
        line = curve([top, top + vec((math.cos(a) * 0.09, -0.2, math.sin(a) * 0.09)), (top[0] * 1.24, (top[1] + low) / 2, top[2] * 1.24), (top[0] * 1.2, low, top[2] * 1.2)], 7)
        m.solid(R, STEM, limb(line, 0.005, 0.002, 3, lumps=0))
        m.solid(R, green if i % 2 else leafy("#74883e"), sprigs(line, 22, 0.075, 200 + i, "long", 0.42, 0.05))
    return m


@toy
def tree_bent() -> Model:
    """Blown over by the wind, towards the left of the page."""
    m = plant("tree-bent", 0.05)
    path = curve([(0.1, -0.02, 0), (0.05, 0.35, 0), (-0.14, 0.72, 0), (-0.4, 0.98, 0)], 9)
    blobs = [(-0.34, 1.06, 0, 0.27), (-0.62, 1.02, 0.05, 0.24), (-0.18, 1.14, 0, 0.2), (-0.88, 0.96, 0, 0.18), (-0.52, 1.18, -0.04, 0.2), (-1.08, 0.92, 0, 0.12)]
    m.solid(R, PALE_BARK, limb(path, 0.085, 0.035, 12, flare=0.05, seed=4), *boughs(path, 0.08, [b[:3] for b in blobs], 14, 3, 2))
    r = np.random.default_rng(15)
    for i, mat in enumerate((SUMMER, SPRING)):
        blown = crown(blobs, 1100, 0.085, 31 + i, squash=0.7, gaps=0.4)
        blown.v = blown.v + (blown.v - blown.root) @ np.array([[0.4, 0, 0], [0, 0, 0], [0, 0, 0]], dtype=F) + vec((-0.02, 0, 0)) * r.random((len(blown.v), 1)).astype(F)
        m.solid(R, mat, blown)
    return m


@toy
def tree_jungle() -> Model:
    m = plant("tree-jungle", 0.008)
    blobs = [(0, 2.02, 0, 0.46), (-0.54, 1.8, 0.05, 0.36), (0.54, 1.84, 0.02, 0.36), (0.02, 1.76, 0.36, 0.33), (0.0, 2.3, 0, 0.32), (0, 1.8, -0.34, 0.34)]
    tree(m, high=2.0, trunk=0.14, blobs=blobs, leaf=leafy("#3a5c28"), second=leafy("#547834"), wood=bark("#6c6050"), count=3900, size=0.1, seed=17, low=0.6, shape="oval", wide=1.2)
    for i, a in enumerate((0.4, 1.7, 2.9, 4.2, 5.3)):  # Buttress roots.
        m.solid(R, bark("#6c6050"), limb(wander((math.sin(a) * 0.05, 0.42, math.cos(a) * 0.05), (math.sin(a) * 0.42, -0.02, math.cos(a) * 0.36), 7, 0.03, 90 + i, -0.16), 0.075, 0.035, 8, seed=i))
    for i, (x, z, low) in enumerate(((-0.6, 0.2, 0.8), (0.42, 0.3, 0.95), (0.72, 0.1, 0.7), (-0.2, 0.42, 1.1), (0.2, 0.44, 0.75))):
        line = curve([(x, 1.72, z), (x * 1.05, 1.3, z * 1.1), (x * 0.95, low, z)], 10)
        m.solid(R, bark("#5a5a34"), limb(line, 0.012, 0.007, 5, lumps=0.2, seed=i))
        m.solid(R, leafy("#5c8038"), sprigs(line, 26, 0.09, 300 + i, "oval", 0.9, 0.1))
    return m


# --- bushes, ferns and grass ---------------------------------------------------------------------

LOW = [(0, 0.17, 0, 0.21), (-0.24, 0.12, 0.03, 0.17), (0.25, 0.13, 0.02, 0.18), (0.1, 0.15, 0.13, 0.15), (-0.12, 0.26, 0, 0.15)]


def _shrub(name: str, blobs: Sequence[tuple[float, float, float, float]], count: int, size: float, mats: Sequence[Mat], sways: float, seed: int = 2) -> Model:
    m = plant(name, sways)
    r = np.random.default_rng(seed)
    for i in range(12):
        x, y, z, big = blobs[i % len(blobs)]
        end = vec((x, y, z)) + unit(r.normal(size=3) + UP) * big * 0.8
        m.solid(R, PINE_BARK, limb(wander((x * 0.3, -0.01, z * 0.3), end, 5, 0.08, seed * 9 + i), 0.012, 0.004, 5, seed=i))
    for i, mat in enumerate(mats):
        leavesof = crown(blobs, count // len(mats), size, seed + i * 7, squash=0.92, droop=0.0, gaps=0.2, deep=0.4)
        leavesof.v[:, 1] = np.maximum(leavesof.v[:, 1], 0.004)
        m.solid(R, mat, leavesof)
    return m


@toy
def bush() -> Model:
    return _shrub("bush", LOW, 1500, 0.058, (SHADY, SUMMER), 0.03)


def _blossom(m: Model, blobs: Sequence[tuple[float, float, float, float]], mats: Sequence[Mat], count: int, r: float, seed: int, petals: int = 5, rows: int = 1, cup: float = 0.25, wide: float = 1.5) -> None:
    g = np.random.default_rng(seed)
    done = 0
    while done < count:
        x, y, z, big = blobs[int(g.integers(len(blobs)))]
        d = unit(g.normal(size=3) + vec((0, 0.75, 0.25)))
        at = vec((x, y, z)) + d * big * 1.02
        if at[1] < 0.04 or any(np.linalg.norm(at - vec(b[:3])) < b[3] * 0.92 for b in blobs):
            continue
        bloom(m, at, d, petals, r, wide, cup, mats[done % len(mats)], seed * 31 + done, rows=rows)
        m.solid(R, Mat("#d8a83a", rough=0.8, stuff="moss"), sphere((r * 0.24, r * 0.24, r * 0.16), 7).moved(at + d * r * 0.12, facing(d)))
        done += 1


@toy
def bush_flower() -> Model:
    m = _shrub("bush-flower", LOW, 1400, 0.058, (SHADY, SUMMER), 0.03, 6)
    _blossom(m, LOW, (petal("#e88aa0"), petal("#f6eee6"), petal("#efb060")), 26, 0.034, 5)
    return m


@toy
def rosebush() -> Model:
    blobs = [(0, 0.3, 0, 0.27), (-0.3, 0.25, 0, 0.23), (0.3, 0.26, 0, 0.23), (0, 0.54, 0, 0.21), (-0.25, 0.47, 0.02, 0.18), (0.24, 0.49, 0.02, 0.18)]
    m = _shrub("rosebush", blobs, 1700, 0.066, (SHADY, leafy("#4f7430")), 0.02, 11)
    _blossom(m, blobs, (petal("#d8607c"), petal("#f0c4c8"), petal("#c43c58")), 26, 0.044, 9, 6, 3, 0.45, 1.7)
    return m


def _tuft(name: str, mats: Sequence[Mat], count: int, high: float, wide: float, r: float, bend: float, sways: float, seed: int) -> Model:
    m = plant(name, sways)
    g = np.random.default_rng(seed)
    for i, mat in enumerate(mats):
        n = count // len(mats)
        m.solid(R, mat, blades(scatter(n, r, r, seed + i, -0.01), high * g.uniform(0.55, 1.05, n), wide, bend, seed + i * 5))
    return m


@toy
def grass() -> Model:
    return _tuft("grass", (leafy("#6d8a3a"), leafy("#86a04a"), leafy("#a89c5c")), 30, 0.2, 0.0055, 0.05, 0.42, 1.4, 3)


@toy
def grass_tall() -> Model:
    m = _tuft("grass-tall", (leafy("#c4a565"), leafy("#b08e50"), leafy("#d4bc84")), 48, 0.42, 0.006, 0.09, 0.42, 0.5, 5)
    r = np.random.default_rng(2)
    for i in range(9):  # Seed heads.
        a = i * 2.4
        line = curve([(math.cos(a) * 0.03, 0, math.sin(a) * 0.03), (math.cos(a) * 0.07, 0.3, math.sin(a) * 0.07), (math.cos(a) * 0.17, 0.46 + 0.05 * r.random(), math.sin(a) * 0.17)], 9)
        m.solid(R, leafy("#c8aa6c"), limb(line, 0.003, 0.002, 4, lumps=0), sprigs(line[5:], 14, 0.032, 50 + i, "long", 0.5, 0.1))
    return m


@toy
def grass_night() -> Model:
    return _tuft("grass-night", (leafy("#5c7c40"), leafy("#6e8c4c"), leafy("#4c6a38")), 30, 0.21, 0.0055, 0.05, 0.42, 1.3, 9)


@toy
def reeds() -> Model:
    m = _tuft("reeds", (leafy("#66803a"), leafy("#7c9046"), leafy("#a0945a")), 42, 0.82, 0.011, 0.11, 0.24, 0.22, 7)
    for i, (x, h, z) in enumerate(((0.0, 0.84, 0.0), (0.1, 0.7, 0.03), (-0.09, 0.76, -0.02), (0.04, 0.62, -0.07))):
        m.solid(R, STEM, limb(np.array([(x * 0.4, 0, z), (x * 0.8, h * 0.5, z), (x, h, z), (x * 1.08, h + 0.15, z)], dtype=F), 0.007, 0.003, 5, lumps=0))
        m.solid(R, Mat("#6a4426", rough=0.95, fuzz=0.7, stuff="moss"), rod([(x, h, z), (x * 1.06, h + 0.12, z)], 0.021, 12, 5))
    return m


@toy
def fern() -> Model:
    m = plant("fern", 0.28)
    for i in range(12):
        a = i * 2.39996
        rib, green = frond((0, 0, 0), (math.cos(a), 1.5 - 0.06 * i, math.sin(a)), 0.56 + 0.07 * (i % 3), 20, 0.8, 0.55, 20 + i, 0.34, 0.3)
        m.solid(R, STEM, rib)
        m.solid(R, leafy(("#5a7c34", "#6d8f3e", "#4c6e2e")[i % 3]), green)
    return m


@toy
def monstera() -> Model:
    m = plant("monstera", 0.16)
    outline = np.array([(0, 0.0), (0.2, -0.1), (0.42, 0.04), (0.5, 0.2), (0.24, 0.26), (0.53, 0.36), (0.5, 0.5), (0.22, 0.46), (0.44, 0.66), (0.34, 0.8), (0.16, 0.66), (0.2, 0.92), (0, 1.06)])
    outline = np.vstack([outline, outline[-2:0:-1] * [-1, 1]])
    rib = np.stack([np.zeros(6), np.linspace(0, 1.06, 6)], axis=1)
    from scipy.spatial import Delaunay

    inner = np.array([(x * k, 0.45 + (y - 0.45) * k) for k in (0.4, 0.7) for x, y in outline])
    flat = np.vstack([outline, rib, inner])
    tri = Delaunay(flat).simplices
    centre = flat[tri].mean(axis=1)
    tri = tri[d_outline(centre.astype(F), outline.astype(F)) < -0.002]
    for i in range(12):
        a, lean, size = i * 2.39996, 0.35 + 0.055 * i, 0.44 - 0.012 * i
        way = vec((math.cos(a) * math.sin(lean), math.cos(lean), math.sin(a) * math.sin(lean)))
        base = way * (0.5 - 0.02 * i)
        m.solid(R, STEM, limb(curve([(0, 0, 0), tuple(base * 0.55 + UP * 0.03), tuple(base)], 6), 0.013, 0.008, 6, lumps=0))
        out = unit(vec((math.cos(a), -0.25 - 0.3 * lean, math.sin(a))))
        up = unit(UP * 0.8 + out * 0.55)
        x = unit(np.cross(out, up))
        up = np.cross(x, out)
        p = flat * size
        sag = -0.35 * (p[:, 1] / size) ** 2 * size + 0.35 * np.abs(p[:, 0])
        v = base + p[:, :1] * x + p[:, 1:] * out + sag[:, None] * up
        n = unit(up - np.sign(p[:, :1]) * x * 0.3 + out * 0.3 * (p[:, 1:] / size))
        vein = 1.0 + 0.5 * np.exp(-((p[:, :1] / size / 0.03) ** 2))
        m.solid(R, Mat(("#2f5a28", "#3a6a2e", "#28502a")[i % 3], rough=0.3, stuff="leaf"), Solid(v.astype(F), n.astype(F), tri[:, ::-1].copy(), np.tile(vein, (1, 3)).astype(F)))
    return m


# --- flowers -------------------------------------------------------------------------------------


def _flower(name: str, sways: float = 0.7, high: float = 0.27, foliage: int = 7, leaf_size: float = 0.1, shape: str = "long", heads: int = 1) -> tuple[Model, list[np.ndarray]]:
    """Stems and foliage. Returns the top of each stem."""
    m = plant(name, sways)
    r = np.random.default_rng(len(name) * 7)
    tops = []
    for i in range(heads):
        a = i * 2.4
        q = 0.05 * (i > 0)
        end = (math.cos(a) * (0.02 + q), high * (1 - 0.13 * i), 0.02 + math.sin(a) * q)
        line = wander((math.cos(a) * q * 0.4, -0.01, math.sin(a) * q * 0.4), end, 6, 0.03, len(name) + i)
        m.solid(R, STEM, limb(line, 0.0065, 0.0045, 5, lumps=0))
        tops.append(line[-1])
    a = np.arange(foliage) * 2.39996
    way = np.stack([np.cos(a), r.uniform(0.35, 1.0, foliage), np.sin(a)], axis=1)
    m.solid(R, SUMMER, leaves(np.zeros((foliage, 3), dtype=F) + vec((0, 0.004, 0)), way, leaf_size, 3, shape, way + UP, 0.6, spin=0, wide=1.6))
    return m, tops


@toy
def daisy() -> Model:
    m, tops = _flower("daisy", heads=2, foliage=9, leaf_size=0.085)
    for i, top in enumerate(tops):
        way = vec((0.12 * (1 if i else -1), 0.75, 0.6))
        bloom(m, top, way, 17, 0.062 - 0.008 * i, 0.6, 0.12, petal("#f7f4ec"), 4 + i)
        m.solid(R, Mat("#dca528", rough=0.9, stuff="moss"), sphere((0.021, 0.021, 0.013), 12).moved(top + unit(way) * 0.006, facing(way)))
    return m


@toy
def poppy() -> Model:
    m, tops = _flower("poppy", heads=2, high=0.31, foliage=8, leaf_size=0.09)
    for i, top in enumerate(tops):
        way = vec((0.15 * (1 if i else -1), 0.85, 0.5))
        bloom(m, top, way, 4, 0.07 - 0.01 * i, 2.5, 0.42, petal("#d03a20"), 7 + i, rows=2)
        m.solid(R, Mat("#28241c", rough=0.8, stuff="moss"), sphere((0.016, 0.016, 0.014), 10).moved(top + unit(way) * 0.012, facing(way)))
    return m


@toy
def tulip() -> Model:
    m, tops = _flower("tulip", heads=1, high=0.3, foliage=4, leaf_size=0.23)
    bloom(m, tops[0], (0.05, 1, 0.1), 3, 0.092, 2.3, 0.94, petal("#d8587a"), 3, rows=2)
    return m


@toy
def bluebell() -> Model:
    m = plant("bluebell", 0.7)
    line = curve([(0, 0, 0), (0.0, 0.2, 0.01), (0.03, 0.31, 0.03), (0.09, 0.32, 0.05)], 12)
    m.solid(R, STEM, limb(line, 0.0065, 0.003, 5, lumps=0))
    for i in range(9):
        p = line[5 + min(6, i * 7 // 9)]
        a = i * 2.2
        hang_ = p + vec((math.cos(a) * 0.02, -0.018, math.sin(a) * 0.02))
        bloom(m, hang_, (math.cos(a) * 0.35, -1, math.sin(a) * 0.35), 6, 0.034, 1.0, 0.74, petal("#5c60b8"), 20 + i)
    a = np.arange(6) * 1.05
    way = np.stack([np.cos(a), np.full(6, 1.1), np.sin(a)], axis=1)
    m.solid(R, SUMMER, leaves(np.zeros((6, 3), dtype=F), way, 0.2, 3, "long", way, 0.6, spin=0, wide=0.7))
    return m


@toy
def lavender() -> Model:
    m = plant("lavender", 0.45)
    r = np.random.default_rng(3)
    for i in range(15):
        a, q = i * 2.4, 0.02 + 0.1 * math.sqrt(i / 15)
        h = 0.3 + 0.1 * r.random()
        line = wander((math.cos(a) * q * 0.4, 0, math.sin(a) * q * 0.4), (math.cos(a) * q, h, math.sin(a) * q), 5, 0.03, i)
        m.solid(R, leafy("#7c8a64"), limb(line, 0.003, 0.002, 4, lumps=0))
        tip = np.linspace(line[-2] * 0.45 + line[-1] * 0.55, line[-1] + unit(line[-1] - line[-2]) * 0.05, 5).astype(F)
        m.solid(R, petal("#75609c" if i % 2 else "#8a74b0"), sprigs(tip, 26, 0.021, 60 + i, "oval", 1.2, 0.0))
    p = scatter(44, 0.05, 0.05, 6)
    way = unit(p * 9 + UP)
    m.solid(R, leafy("#7f8c6c"), leaves(p, way, 0.11, 8, "long", way, 0.6, wide=0.55))
    return m


# --- mushrooms and lily pads ---------------------------------------------------------------------


def _mushrooms(name: str, spots: Sequence[tuple[float, float, float, float]], cap: Mat, stalk: Mat, gill: Mat, warts: Mat | None) -> Model:
    m, c = prop(name, 88, 3200, 0.008)
    g = np.random.default_rng(5)
    for i, (x, z, h, r) in enumerate(spots):
        c.tube(R, [(x * 0.92, -0.02, z), (x * 0.98, h * 0.5, z), (x, h, z)], [r * 0.34, r * 0.24, r * 0.2], stalk, 8)
        c.ball(R, (x * 0.92, 0.0, z), (r * 0.4, r * 0.24, r * 0.4), stalk, k=0.02)
        c.disc(R, (x, h * 0.72, z), r * 0.34, r * 0.03, r * 0.025, stalk, k=0.012)
        c.ball(R, (x, h + r * 0.05, z), (r, r * 0.78, r), cap, k=0.003)
        c.patch(lambda p, x=x, z=z, h=h, r=r: np.maximum(np.hypot(p[:, 0] - x, p[:, 2] - z) - r * 0.32, p[:, 1] - h - r * 0.1), stalk)
        c.cut(lambda p, x=x, z=z, h=h, r=r: np.maximum(d_ball(p, (x, h - r * 0.5, z), (r * 1.25, r * 0.66, r * 1.25)), r * 0.24 - np.hypot(p[:, 0] - x, p[:, 2] - z)), 0.006)
        a = np.linspace(0, 2 * np.pi, 41)[:-1]
        for s in a:  # Gills, like the pages of a book.
            d = vec((math.cos(s), 0, math.sin(s)))
            low, far = vec((x, h + r * 0.02, z)) + d * r * 0.22, vec((x, h + r * 0.1, z)) + d * r * 0.9
            v = np.stack([low, far, far + UP * r * 0.12, low + UP * r * 0.2])
            n = np.tile(np.cross(d, UP), (4, 1))
            m.solid(R, gill, Solid(v.astype(F), n.astype(F), np.array([(0, 1, 2), (0, 2, 3)])))
        for _ in range(16 if warts else 0):
            t, q = g.uniform(0, 6.28), g.uniform(0.05, 0.92) ** 0.7
            p, n = c.hit((x + math.cos(t) * r * q, h + r * 3, z + math.sin(t) * r * q), (0, -1, 0))
            m.solid(R, warts, sphere(vec((1, 1, 0.5)) * r * g.uniform(0.05, 0.11), 7).moved(p, facing(n)))
    return m


@toy
def mushroom() -> Model:
    ivory = Mat("#e8dcc4", rough=0.8, stuff="skin")
    return _mushrooms("mushroom", ((0, 0, 0.18, 0.13), (0.15, 0.05, 0.1, 0.075), (-0.1, 0.09, 0.06, 0.045)), Mat("#a8281a", rough=0.32, stuff="leather"), ivory, Mat("#f0e6d0", rough=0.8, stuff="leaf"), Mat("#eee4cc", rough=0.9, stuff="moss"))


@toy
def mushroom_glow() -> Model:
    return _mushrooms("mushroom-glow", ((0, 0, 0.19, 0.11), (0.13, 0.05, 0.12, 0.075), (-0.1, 0.07, 0.09, 0.06), (0.05, 0.12, 0.06, 0.04)), Mat("#7ac4bc", rough=0.4, glow=0.46, stuff="leather"), Mat("#b8d0c4", rough=0.6, glow=0.3, stuff="skin"), Mat("#a8f0dc", rough=0.6, glow=0.6, stuff="leaf"), None)


@toy
def lily_pad() -> Model:
    m = Model("lily-pad", yaw=0)
    a = np.linspace(0.16, 2 * np.pi - 0.16, 40)
    rows = []
    for k in np.linspace(0, 1, 7):
        rim = 0.012 + 0.02 * k**8 + 0.003 * np.sin(a * 7) * k
        rows.append(np.stack([np.sin(a) * 0.2 * k, rim, np.cos(a) * 0.2 * k], axis=1))
    v = np.concatenate(rows).astype(F)
    f = []
    for i in range(6):
        for j in range(39):
            p = i * 40 + j
            f += [(p, p + 40, p + 1), (p + 1, p + 40, p + 41)]
    vein = 0.86 + 0.3 * np.clip(np.cos(np.tile(a, 7) * 14), 0, 1) ** 6
    n = np.tile(UP, (len(v), 1)) - v * vec((0.6, 0, 0.6))
    m.solid(R, Mat("#54783a", rough=0.28, stuff="leaf"), Solid(v, unit(n).astype(F), np.asarray(f), np.tile(vein[:, None], (1, 3)).astype(F)))
    bloom(m, (-0.05, 0.026, -0.03), (0, 1, 0.12), 9, 0.082, 1.0, 0.24, petal("#f3cfda"), 2, rows=3)
    m.solid(R, Mat("#e0ae34", rough=0.9, stuff="moss"), sphere((0.017, 0.015, 0.017), 9).moved((-0.05, 0.045, -0.03)))
    return m


# --- stone, earth and water ----------------------------------------------------------------------


def boulders(c: Clay, mats: Sequence[Mat], spots: Sequence[tuple[float, float, float, float]], seed: int = 0, tall: float = 0.8, k: float = 0.012, craggy: float = 0.3, heart: float = 0.0) -> None:
    """Broken stone: blocks with flat faces, worn round at the edges."""
    r = np.random.default_rng(seed + 11)
    for i, (x, y, z, big) in enumerate(spots):
        planes = [(unit(r.normal(size=3)).astype(F), r.uniform(0.52, 0.86)) for _ in range(13)]
        at = vec((x, y, z))

        def field(p: np.ndarray, at=at, big=big, planes=planes) -> np.ndarray:
            q = (p - at) / vec((1, tall, 0.92))
            d = np.linalg.norm(q, axis=1) - big
            for n, off in planes:
                d = -smin(-d, -(q @ n - big * off), big * 0.035)
            return d * 0.9

        c._add([(R, mats[i % len(mats)], field)], k, at - big, at + big)
        if heart:
            c.ball(R, at, big * heart, mats[i % len(mats)], k=big * 0.3)
    big = max(s[3] for s in spots)
    c.weather(big * craggy * 0.3, 1.5 / big, seed, 5, True)


GREY, PALE_GREY, DARK_GREY = stone("#84807a"), stone("#9b968c"), stone("#6a665f")


def _stones(name: str, mats: Sequence[Mat], spots: Sequence[tuple[float, float, float, float]], tris: int = 1400, seed: int = 0, moss: bool = False, tall: float = 0.8, heart: float = 0.0) -> Model:
    m, c = prop(name, 84, tris)
    boulders(c, mats, spots, seed, tall, heart=heart)
    c.cut(lambda p: p[:, 1], 0.008)
    if moss:  # It grows on the tops, where rain sits.
        c.patch(lambda p: 0.13 * max(s[3] for s in spots) * 6 - p[:, 1] - 0.1 * noise(p, 9, seed) - 0.02, mossy())
    return m


@toy
def rock() -> Model:
    return _stones("rock", (GREY, PALE_GREY), [(0, 0.07, 0, 0.16), (0.18, 0.03, 0.05, 0.09), (-0.13, 0.02, 0.08, 0.06)], 1100, 2)


@toy
def rocks() -> Model:
    return _stones("rocks", (GREY, PALE_GREY, DARK_GREY), [(0, 0.2, 0, 0.35), (0.34, 0.1, 0.08, 0.22), (-0.32, 0.1, 0.1, 0.21), (0.08, 0.04, 0.32, 0.14), (-0.06, 0.4, -0.05, 0.22)], 2600, 4, heart=0.6)


@toy
def rocks_red() -> Model:
    return _stones("rocks-red", (stone("#a8683f"), stone("#94553a"), stone("#b87e54")), [(0, 0.22, 0, 0.36), (0.36, 0.12, 0.08, 0.24), (-0.34, 0.1, 0.1, 0.22), (0.0, 0.5, -0.05, 0.25), (0.1, 0.04, 0.32, 0.15)], 2600, 7, heart=0.7)


@toy
def rocks_moon() -> Model:
    grey = Mat("#8a8884", rough=0.95, fuzz=0, stuff="regolith")
    return _stones("rocks-moon", (grey, Mat("#74726e", rough=0.95, fuzz=0, stuff="regolith")), [(0, 0.12, 0, 0.22), (0.21, 0.05, 0.05, 0.13), (-0.19, 0.04, 0.06, 0.11)], 1500, 9)


@toy
def log() -> Model:
    m, c = prop("log", 110, 2600, 0.02)
    side = bark("#6e5844", along="x")
    c.limb(R, (-0.36, 0.105, 0), (0.36, 0.11, 0), 0.115, 0.108, side)
    c.limb(R, (0.1, 0.15, 0), (0.17, 0.3, 0.05), 0.036, 0.028, side)
    c.weather(0.014, 9, 3, 3, True)
    c.patch(lambda p: 0.19 - p[:, 1] - 0.05 * noise(p, 8, 2), mossy())
    cut = Mat("#c09a68", rough=0.8, stuff="wood", along="z")
    for s in (-1, 1):
        c.cut(lambda p, s=s: 0.345 - s * p[:, 0], 0.004)
        for j, r in enumerate((0.094, 0.078, 0.062, 0.046, 0.03, 0.015)):  # A ring for every year.
            m.solid(R, cut, cylinder(r, 0.004, 0.002, 24, "x").moved((s * (0.343 + j * 0.0012), 0.107, 0)).toned(0.72 + 0.3 * (j % 2) + 0.04 * j))
    m.solid(R, cut, cylinder(0.026, 0.004, 0.002, 14, "y").moved((0.17, 0.302, 0.05), (10, 0, -14)))
    return m


def _cavern(name: str, mats: Sequence[Mat], moss: Mat, inside: str, seed: int) -> Model:
    m, c = prop(name, 124, 6500, 0.02)
    boulders(c, mats, [(-0.62, 0.3, 0, 0.42), (0.62, 0.3, 0, 0.43), (-0.42, 0.74, 0, 0.4), (0.42, 0.74, 0, 0.41), (0, 0.97, -0.03, 0.42), (-0.95, 0.17, 0.05, 0.28), (0.96, 0.18, 0.05, 0.29), (0, 0.5, -0.42, 0.66), (0.72, 0.05, 0.36, 0.17), (-0.76, 0.04, 0.38, 0.14)], seed, heart=0.86)
    c.cut(lambda p: np.minimum(d_ball(p, (0, 0.42, 0.25), (0.36, 0.38, 0.55)), d_box(p, (0, 0.15, 0.25), (0.36, 0.28, 0.5), 0.05)) + 0.03 * noise(p, 7, 1), 0.03)
    c.cut(lambda p: p[:, 1], 0.01)
    c.patch(lambda p: d_ball(p, (0, 0.38, 0.0), (0.36, 0.4, 0.4)), Mat(inside, rough=0.95, fuzz=0, stuff="soil"))
    c.patch(lambda p: 1.0 - p[:, 1] - 0.16 * np.abs(p[:, 0]) - 0.16 * noise(p, 5, seed), moss)
    r = np.random.default_rng(seed)
    for i in range(16):  # Ferns and grass in the cracks.
        x = r.uniform(-0.8, 0.8)
        p, _ = c.hit((x, 3, r.uniform(-0.1, 0.3)), (0, -1, 0))
        m.solid(R, leafy(("#5c7a34", "#73893e")[i % 2]), blades(scatter(9, 0.03, 0.03, i) + p, r.uniform(0.07, 0.17, 9), 0.005, 0.6, i, 3))
    return m


@toy
def cave() -> Model:
    return _cavern("cave", (stone("#76747a"), stone("#66656c"), stone("#88868a")), mossy("#4e6234"), "#1a1816", 3)


@toy
def den() -> Model:
    return _cavern("den", (stone("#a06a44"), stone("#8e5a3a"), stone("#b48058")), mossy("#7c7a3c"), "#2e1c12", 8)


FALL = Mat("#cfe0e4", rough=0.12, fuzz=0, glow=0.0)
FOAM = Mat("#eef4f4", rough=0.7, fuzz=0.3, stuff="fleece")


@toy
def waterfall() -> Model:
    m, c = prop("waterfall", 124, 6500, 0.02)
    wet = (stone("#625f5a"), stone("#545250"), stone("#75716a"))
    boulders(c, wet, [(-0.58, 0.3, 0, 0.42), (0.58, 0.3, 0, 0.42), (-0.52, 0.85, -0.04, 0.4), (0.52, 0.85, -0.04, 0.4), (-0.5, 1.3, -0.1, 0.33), (0.5, 1.3, -0.1, 0.33), (0, 0.6, -0.34, 0.6), (0, 1.15, -0.34, 0.44), (-0.92, 0.2, 0.08, 0.29), (0.94, 0.2, 0.08, 0.3)], 5, heart=0.86)
    c.cut(lambda p: p[:, 1], 0.01)
    c.patch(lambda p: 1.42 - p[:, 1] - 0.42 * np.abs(p[:, 0]) - 0.2 * noise(p, 5, 2), mossy())
    # A sheet of water: it slides over the lip in one piece, and falls apart into white threads.
    r = np.random.default_rng(12)
    line = curve([(0, 1.44, -0.2), (0, 1.45, -0.02), (0, 1.36, 0.1), (0, 0.75, 0.24), (0, 0.02, 0.32)], 44)
    for layer in range(3):
        n = 56
        x = np.linspace(-1, 1, n)
        wide = 0.27 + 0.05 * np.linspace(0, 1, 45) ** 2 - 0.02 * layer
        streak = noise(np.stack([x * 9, np.full(n, layer * 3.0), np.zeros(n)], axis=1), 1.7, 3 + layer, 3)
        v = np.stack([line + np.stack([wide * q, np.zeros(45), 0.02 * layer + 0.05 * streak[i] * np.linspace(0.1, 1, 45) - 0.05 * q * q + 0.012 * np.sin(np.linspace(0, 9, 45) + i)], axis=1) for i, q in enumerate(x)]).reshape(-1, 3)
        foam_ = np.clip(noise(np.stack([np.repeat(x * 11, 45), np.tile(np.linspace(0, 1.6, 45), n), np.full(n * 45, layer * 5.0)], axis=1), 1.3, 7, 4) * 1.5 + np.tile(np.linspace(-0.35, 0.95, 45), n), 0, 1)
        f = np.array([(i * 45 + j, (i + 1) * 45 + j, i * 45 + j + 1) for i in range(n - 1) for j in range(44)] + [(i * 45 + j + 1, (i + 1) * 45 + j, (i + 1) * 45 + j + 1) for i in range(n - 1) for j in range(44)])
        holes = np.array([layer > 0 and foam_[t[0]] < 0.32 for t in f])
        tone = foam_[:, None] * vec((0.93, 0.97, 0.98)) + (1 - foam_[:, None]) * vec((0.3, 0.43, 0.46))
        slope_ = np.zeros_like(v)
        for i in range(3):
            np.add.at(slope_, f[:, i], np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
        m.solid(R, Mat("#ffffff", rough=0.2, fuzz=0), Solid(v.astype(F), unit(slope_ * np.sign(slope_[:, 2:3] + 1e-9)).astype(F), f[~holes], tone.astype(F)))
    for i in range(110):
        a, q = r.uniform(0, 6.28), r.random() ** 0.5
        m.solid(R, FOAM, sphere(r.uniform(0.008, 0.034), 7).moved((math.cos(a) * 0.42 * q, 0.015 + 0.06 * r.random() ** 2, 0.36 + math.sin(a) * 0.17 * q), None, (1, 0.6, 1)))
    for i in range(22):
        x = r.uniform(0.35, 1.0) * r.choice([-1, 1])
        p, n = c.hit((x, 3, r.uniform(-0.15, 0.25)), (0, -1, 0))
        rib, green = frond(p, unit(n + r.normal(0, 0.5, 3)), r.uniform(0.16, 0.3), 11, 0.9, 0.5, 100 + i, 0.4, 0.3)
        m.solid(R, leafy(("#4e7030", "#66883a")[i % 2]), rib, green)
    m.traits["flows"] = 1
    return m


@toy
def cliff_white() -> Model:
    m, c = prop("cliff-white", 116, 5200, 0.02)
    chalk = (stone("#e4dcc8"), stone("#d4cab4"), stone("#ece6d6"))
    boulders(c, chalk, [(0, 0.35, 0, 0.5), (0.5, 0.28, 0.02, 0.43), (-0.45, 0.42, 0, 0.47), (-0.2, 0.92, -0.05, 0.47), (0.3, 0.78, -0.05, 0.41), (-0.62, 0.92, -0.05, 0.39), (0.72, 0.05, 0.2, 0.18), (0.1, 0.04, 0.32, 0.14)], 6, 1.05, heart=0.95)
    c.weather(0.018, 3.2, 8, 3, True)
    c.cut(lambda p: p[:, 1], 0.01)
    turf = Mat("#6c8038", rough=0.95, fuzz=0.5, stuff="turf")
    c.patch(lambda p: 1.16 - p[:, 1] + 0.24 * p[:, 0] - 0.09 * noise(p, 6, 3), turf)
    r = np.random.default_rng(4)
    at = np.array([c.hit((x, 3, z), (0, -1, 0))[0] for x, z in zip(r.uniform(-0.85, 0.5, 90), r.uniform(-0.28, 0.2, 90))])
    at = at[at[:, 1] > 1.12 + 0.22 * at[:, 0]]
    for i, mat in enumerate((SUMMER, leafy("#94924c"))):
        spots = np.repeat(at[i::2], 6, axis=0) + scatter(len(at[i::2]) * 6, 0.04, 0.04, i)
        m.solid(R, mat, blades(spots, r.uniform(0.05, 0.13, len(spots)), 0.005, 0.5, i, 3))
    return m


@toy
def mountain() -> Model:
    m, c = prop("mountain", 150, 9000, 0.08)
    crag = stone("#7c7f88")
    peaks = ((0, 0, 1.52, 0.95), (0.66, 0.05, 1.08, 0.72), (-0.63, 0.02, 1.2, 0.76), (0.3, 0.14, 0.92, 0.62), (-0.32, 0.16, 0.86, 0.6), (1.02, 0.04, 0.6, 0.45), (-1.0, 0.04, 0.66, 0.46))

    def massif(p: np.ndarray) -> np.ndarray:
        high = np.full(len(p), -1.0)
        for x, z, h, wide in peaks:
            dx, dz = p[:, 0] - x, p[:, 2] - z
            a, q = np.arctan2(dx, dz), np.hypot(dx, dz) / wide
            spur = 0.13 * np.abs(np.sin(a * 2.5 + x * 7 + 2.2 * q)) + 0.07 * np.abs(np.sin(a * 6 + q * 5))
            high = np.maximum(high, h * (1 - q * (0.82 + spur) - 0.12 * np.sin(np.clip(q, 0, 1) * 3.1)))
        flat = p * vec((1, 0.25, 1))
        high = high + 0.1 * noise(flat, 3.4, 4, 5, True) * np.clip(high + 0.25, 0, 1)
        return (p[:, 1] - high) * 0.5

    c._add([(R, crag, massif)], None, (-1.25, -0.02, -0.74), (1.25, 1.6, 0.76))
    c.cut(lambda p: 0.7 - np.hypot(p[:, 0] * 0.56, p[:, 2]), 0.02)
    c.cut(lambda p: p[:, 1], 0.01)
    # Snow lies on the shoulders and slides off the steep faces.
    c.patch(lambda p: 0.74 - p[:, 1] + 0.3 * noise(p * vec((1, 0.35, 1)), 7, 7, 3, True) + 0.1 * np.abs(p[:, 0]), Mat("#eef2f6", rough=0.7, fuzz=0.2, stuff="sand"))
    c.patch(lambda p: p[:, 1] - 0.26 - 0.15 * noise(p, 5, 9), Mat("#46583a", rough=0.95, fuzz=0.2, stuff="moss"))
    return m


@toy
def hill_house() -> Model:
    """A cosy front door in the side of a hill."""
    m, c = prop("hill-house", 126, 5200, 0.08)
    turf = Mat("#66783a", rough=0.95, fuzz=0.6, stuff="turf")
    c.ball(R, (0, 0.1, -0.1), (1.0, 0.98, 0.62), turf)
    c.weather(0.02, 3, 2)
    c.cut(lambda p: p[:, 1], 0.01)
    c.disc(R, (-0.18, 0.42, 0.44), 0.4, 0.06, 0.03, Mat("#9a8f80", rough=0.9, stuff="masonry"), rot=(82, 0, 0), k=0.02)
    door = Mat("#54683c", rough=0.5, stuff="planks")
    m.solid(R, door, cylinder(0.31, 0.03, 0.012, 36, "z").moved((-0.18, 0.42, 0.51), (-8, 0, 0)))
    iron = Mat("#2c2a28", rough=0.5, metal=0.7, stuff="metal")
    for y in (0.3, 0.54):
        m.solid(R, iron, block((0.17, 0.012, 0.005), 0.004).moved((-0.3, y, 0.54 + (0.42 - y) * 0.14), (-8, 0, 0)))
    m.solid(R, GOLD, sphere(0.022, 12).moved((-0.02, 0.4, 0.56)))
    window(m, (0.48, 0.52, 0.36), 0.15, round_=True, turn_=24)
    c.limb(R, (0.3, 0.9, -0.15), (0.3, 1.2, -0.15), 0.075, 0.07, Mat("#8c4c36", rough=0.9, stuff="brick"), k=0.02)
    r = np.random.default_rng(3)
    at = np.array([c.hit((x, 3, z), (0, -1, 0))[0] for x, z in zip(r.uniform(-0.85, 0.85, 240), r.uniform(-0.45, 0.32, 240))])
    for i, mat in enumerate((SUMMER, SPRING, leafy("#a49a58"))):
        spots = np.repeat(at[i::3], 5, axis=0) + scatter(len(at[i::3]) * 5, 0.05, 0.05, i)
        m.solid(R, mat, blades(spots, r.uniform(0.05, 0.12, len(spots)), 0.005, 0.5, i, 3))
    for i in range(12):
        p = at[i * 9]
        bloom(m, p + vec((0, 0.08, 0)), (0, 1, 0.5), 7, 0.032, 1.0, 0.2, petal(("#f4eee4", "#eab050", "#e08098")[i % 3]), i)
    for i in range(4):
        m.solid(R, GREY, cylinder(0.13, 0.02, 0.014, 11).moved((-0.18 + i * 0.05, 0.012, 0.7 + i * 0.17), (0, i * 40, 0), (1.15, 1, 0.6)))
    return m


#: Lit from inside once it is dark.
PANE = Mat("#ffd58a", rough=0.08, glow=0.45, fuzz=0)


def window(m: Model, at: Vec, r: float, round_: bool = False, turn_: float = 0, frame: Mat | None = None) -> None:
    """Glows warmly after dark."""
    rim = frame or Mat("#e4dcc8", rough=0.6, fuzz=0, stuff="wood")
    way = turn((0, turn_, 0))
    parts = [(PANE, cylinder(r, 0.012, 0.004, 24, "z") if round_ else block((r * 0.8, r, 0.012), 0.004)), (rim, ring(r, r * 0.12, 24, 8, "z") if round_ else join(*(block((r * 0.92, r * 0.08, 0.02), 0.005).moved((0, s * r, 0)) for s in (-1, 1)), *(block((r * 0.08, r, 0.02), 0.005).moved((s * r * 0.84, 0, 0)) for s in (-1, 1)))), (rim, block((r * 0.032, r * 0.95, 0.016), 0.004)), (rim, block((r * 0.8, r * 0.032, 0.016), 0.004))]
    for mat, solid in parts:
        m.solid(R, mat, solid.moved(at, way))


# --- sky -----------------------------------------------------------------------------------------


#: Drops of water too small to see. The shader lets the edges fade away.
VAPOUR = Mat("#ffffff", rough=1.0, fuzz=1.0, stuff="vapour")


def vapour(c: Clay, spots: Sequence[tuple[float, float, float, float]], mat: Mat, bone: str = R, seed: int = 0, fine: float = 1.0) -> None:
    """Heaped cloud: big lobes, covered in smaller ones, covered in smaller ones still."""
    r = np.random.default_rng(seed)
    mat = replace(mat, hair=float(np.clip(np.mean([s[3] for s in spots]) * 0.82, 0.012, 0.24)))
    for x, y, z, big in spots:
        c.ball(bone, (x, y, z), (big, big, big * 0.85), mat, k=big * 0.25)
        for _ in range(9):
            d = unit(r.normal(size=3) + vec((0, 0.45, 0.2)))
            c.ball(bone, vec((x, y, z)) + d * big * 0.82, big * r.uniform(0.3, 0.55), mat, k=big * 0.3)
    c.weather(0.05 * fine, 7, seed, 5)


@toy
def cloud() -> Model:
    m, c = prop("cloud", 120, 5200, 0.04)
    vapour(c, ((0, 0.2, 0, 0.2), (-0.25, 0.13, 0, 0.14), (0.26, 0.14, 0, 0.15), (0.1, 0.31, 0, 0.14), (-0.12, 0.28, 0, 0.12), (0.42, 0.09, 0, 0.085), (-0.41, 0.08, 0, 0.085)), VAPOUR, seed=2)
    c.cut(lambda p: p[:, 1] - 0.045 + 0.02 * noise(p, 9, 3), 0.05)
    return m


@toy
def star_() -> Model:
    """A star is only a point of light."""
    m = Model("star", yaw=0)
    m.solid(R, Mat("#fff4d8", rough=0.4, glow=1.0, fuzz=0), sphere(0.022, 10))
    return m


@toy
def crescent() -> Model:
    m, c = prop("crescent", 110, 3600, 0.01)
    c.ball(R, (0, 0, 0), 0.32, Mat("#e8e2d0", rough=0.95, glow=0.72, fuzz=0, stuff="regolith"))
    c.cut(lambda p: d_ball(p, (0.15, 0.09, 0), (0.29, 0.29, 0.9)), 0.006)
    return m


@toy
def sundown() -> Model:
    m = Model("sundown", yaw=0)
    m.solid(R, Mat("#ffb45a", rough=0.5, glow=1.0, fuzz=0, stuff="ember"), sphere(0.42, 40))
    return m


@toy
def rainbow() -> Model:
    m = Model("rainbow", yaw=0)
    bands = ("#c84a44", "#d8833c", "#d8b84a", "#6fa85a", "#4a86b8", "#6c5ca0")
    for i, hexed in enumerate(bands):
        r = 1.52 - i * 0.075
        a = np.linspace(math.pi, 0, 61)
        v = np.concatenate([np.stack([np.cos(a) * q, np.sin(a) * q, np.zeros(61)], axis=1) for q in (r + 0.039, r - 0.039)]).astype(F)
        f = np.array([(j, j + 61, j + 1) for j in range(60)] + [(j + 1, j + 61, j + 62) for j in range(60)])
        m.solid(R, Mat(hexed, rough=1.0, fuzz=0, glow=0.55), Solid(v, np.tile(vec((0, 0, 1)), (122, 1)), f))
    c = m.clay(k=0.05, detail=130, tris=5000)
    for s in (-1, 1):
        vapour(c, [(s * 1.25 + x, y, 0.04, r) for x, y, r in ((0, 0.05, 0.24), (-0.26, 0.0, 0.17), (0.25, 0.02, 0.18), (0.05, 0.22, 0.15))], VAPOUR, seed=4 + s, fine=0.5)
    return m


@toy
def sun_paper() -> Model:
    """A distant sun, for the back of a page."""
    m = Model("sun-paper", yaw=0)
    m.solid(R, Mat("#ffdc8a", rough=0.5, glow=1.0, fuzz=0, stuff="ember"), sphere(0.22, 32))
    return m


# --- under the sea -------------------------------------------------------------------------------


def reef(hex: str, rough: float = 0.75) -> Mat:
    return Mat(hex, rough=rough, fuzz=0.15, stuff="coral")


@toy
def coral_branch() -> Model:
    m, c = prop("coral-branch", 120, 5200, 0.016)
    r = np.random.default_rng(3)
    mat, tip = reef("#c8665c"), reef("#ecc0a8")

    def grow(at: np.ndarray, way: np.ndarray, length: float, big: float, depth: int) -> None:
        end = at + way * length
        c.limb(R, at, end, big, big * 0.84, mat if depth else tip)
        if depth:
            for s in (-1, 1) if depth < 4 else (-1, 0, 1):
                side = unit(np.cross(way, r.normal(size=3)))
                grow(end, unit(way + side * s * r.uniform(0.4, 0.75) + UP * 0.28), length * r.uniform(0.68, 0.86), big * 0.8, depth - 1)

    grow(vec((0, -0.04, 0)), UP, 0.16, 0.045, 4)
    c.weather(0.004, 26, 2)
    return m


@toy
def coral_tube() -> Model:
    m, c = prop("coral-tube", 116, 4600, 0.02)
    for i, (x, z, h, r) in enumerate(((0, 0, 0.54, 0.085), (0.18, 0.04, 0.38, 0.07), (-0.17, 0.05, 0.42, 0.075), (0.07, 0.17, 0.27, 0.062), (-0.09, 0.18, 0.21, 0.055), (0.25, 0.15, 0.2, 0.045))):
        mat = reef(("#7c5c90", "#94709f")[i % 2])
        c.tube(R, [(x * 0.8, -0.04, z), (x * 1.2, h * 0.5, z * 1.1), (x * 1.5, h, z * 1.3)], [r * 0.62, r * 0.86, r], mat, 8)
        c.cut(lambda p, x=x, z=z, h=h, r=r: d_limb(p, (x * 1.4, h * 0.78, z * 1.24), (x * 1.56, h * 1.12 + r, z * 1.34), r * 0.5, r * 0.8), 0.008)
        c.patch(lambda p, x=x, z=z, h=h, r=r: d_limb(p, (x * 1.4, h * 0.76, z * 1.24), (x * 1.54, h * 1.08 + r, z * 1.33), r * 0.56, r * 0.84), reef("#3c2a44"))
    c.weather(0.008, 13, 2, 3, True)
    return m


@toy
def coral_fan() -> Model:
    """A sea fan: one flat net of branches, spread across the current."""
    m = plant("coral-fan", 0.1)
    r = np.random.default_rng(2)
    mat = reef("#b8703a")
    twigs: list[Solid] = []

    def grow(at: np.ndarray, a: float, length: float, big: float, depth: int) -> None:
        way = vec((math.sin(a), math.cos(a), r.normal(0, 0.05)))
        path = wander(at, at + way * length, 3, 0.05, int(r.integers(1e6)))
        twigs.append(limb(path, big, big * 0.7, 5, lumps=0.15))
        if depth:
            for s in (-1, 1):
                grow(path[-1], a * 0.94 + s * r.uniform(0.16, 0.36), length * r.uniform(0.74, 0.92), big * 0.7, depth - 1)
            if depth > 2:
                grow(path[2], a + r.choice([-1, 1]) * r.uniform(0.4, 0.7), length * 0.7, big * 0.55, depth - 2)

    for a in (-0.75, -0.25, 0.25, 0.75):
        grow(vec((0, 0.02, 0)), a, 0.17, 0.016, 5)
    m.solid(R, mat, *twigs)
    return m


@toy
def coral_arch() -> Model:
    m, c = prop("coral-arch", 130, 7000, 0.03)
    boulders(c, (stone("#8c8272"), stone("#7a7264"), stone("#9c907c")), [(math.cos(a) * 0.55, math.sin(a) * 0.62, 0.02 * (i % 2), 0.23 - 0.03 * math.sin(a)) for i, a in enumerate(np.linspace(0, math.pi, 10))], 3, 1.0)
    c.patch(lambda p: -0.05 - 0.4 * noise(p, 4.5, 5), reef("#a8685c"))
    c.patch(lambda p: 0.1 - 0.4 * noise(p, 5, 9), reef("#b08c4a"))
    c.cut(lambda p: p[:, 1], 0.01)
    r = np.random.default_rng(6)
    for i in range(34):  # Polyps, sponges and weed find a hold on every ledge.
        a = r.uniform(0.15, 3.0)
        d = vec((math.cos(a), math.sin(a) * 1.1, r.uniform(-0.1, 0.7)))
        p, n = c.hit(vec((0, 0.05, 0)) + unit(d) * 1.9, -unit(d))
        kind = i % 3
        if kind == 0:
            bloom(m, p, n, 11, 0.055, 0.5, 0.55, Mat(("#d89a7c", "#c46a74")[i % 2], rough=0.6, stuff="leaf"), i, "long")
        elif kind == 1:
            for j in range(4):
                e = p + unit(n + r.normal(0, 0.4, 3)) * r.uniform(0.06, 0.13)
                m.solid(R, reef(("#94709f", "#c8a04c", "#c8665c")[i % 3]), rod([p - n * 0.01, e], [0.02, 0.016], 7, 3))
        else:
            m.solid(R, leafy("#5c7038"), blades(scatter(6, 0.02, 0.02, i) + p, r.uniform(0.07, 0.16, 6), 0.007, 0.5, i, 3))
    return m


@toy
def seaweed() -> Model:
    """Kelp: long wavy ribbons with ruffled edges."""
    m = plant("seaweed", 0.14)
    r = np.random.default_rng(4)
    for i in range(11):
        a, q = i * 2.4, 0.03 + 0.11 * (i / 11) ** 0.5
        h = r.uniform(0.55, 1.04)
        x, z = math.cos(a) * q, math.sin(a) * q * 0.6
        t = np.linspace(0, 1, 15)
        phase = r.random() * 6
        path = np.stack([x + 0.07 * np.sin(t * 8 + phase) * t**0.5, t * h, z + 0.04 * np.sin(t * 6.5 + phase * 2)], axis=1)
        face = r.uniform(0, 3.1)
        side = vec((math.cos(face), 0, math.sin(face)))
        out = vec((-math.sin(face), 0, math.cos(face)))
        wide = 0.044 * np.sin(np.clip(t * 0.94 + 0.05, 0, 1) * np.pi) ** 0.6
        rows = []
        for u in (-1, -0.5, 0, 0.5, 1):
            ruffle = 0.018 * abs(u) * np.sin(t * 34 + u * 2 + phase)
            rows.append(path + side * (wide * u)[:, None] + out * ruffle[:, None])
        v = np.stack(rows, axis=1).reshape(-1, 3).astype(F)
        f = [(j * 5 + k, j * 5 + k + 1, j * 5 + k + 5) for j in range(14) for k in range(4)] + [(j * 5 + k + 1, j * 5 + k + 6, j * 5 + k + 5) for j in range(14) for k in range(4)]
        n = np.tile(unit(out + UP * 0.35), (len(v), 1)).astype(F)
        tone = np.repeat((0.7 + 0.4 * t)[:, None], 5, axis=0) * np.tile(np.array([1.12, 1, 0.78, 1, 1.12]), 15)[:, None] * np.ones(3)
        m.solid(R, Mat(("#6a7434", "#54682e", "#7f7c3a")[i % 3], rough=0.32, stuff="leaf"), Solid(v, n, np.asarray(f), tone.astype(F)))
    return m


@toy
def shell() -> Model:
    m = Model("shell", yaw=0)
    a = np.linspace(-1.25, 1.25, 49)
    rows = []
    for k in np.linspace(0.04, 1, 12):
        rib = 0.007 * np.cos(a * 22) * k
        far = 0.15 * k * (1 - 0.1 * a**2)
        rows.append(np.stack([np.sin(a) * far * 0.9, 0.012 + 0.05 * np.sin(k * 2.7) * np.cos(a * 0.9) + rib, -0.07 + np.cos(a) * far], axis=1))
    v = np.concatenate(rows).astype(F)
    f = np.array([t for i in range(11) for j in range(48) for t in ((i * 49 + j, (i + 1) * 49 + j, i * 49 + j + 1), (i * 49 + j + 1, (i + 1) * 49 + j, (i + 1) * 49 + j + 1))])
    n = np.zeros_like(v)
    for t in range(3):
        np.add.at(n, f[:, t], np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
    band = np.repeat(0.82 + 0.2 * np.sin(np.linspace(0, 1, 12) * 19), 49)[:, None]
    m.solid(R, Mat("#dcae94", rough=0.36, fuzz=0), Solid(v, unit(n).astype(F), f, np.hstack([np.ones_like(band), band, band * 0.96]).astype(F)))
    return m


@toy
def shipwreck() -> Model:
    m, c = prop("shipwreck", 136, 7000, 0.004)
    wood, dark = Mat("#5e4c38", rough=0.95, fuzz=0.1, stuff="planks", along="x"), Mat("#463828", rough=0.95, fuzz=0, stuff="bark")
    tilt = turn((0, 24, 16))
    inv = lambda p: (p - vec((0, 0.2, 0))) @ tilt  # noqa: E731
    hull = lambda p: np.maximum(np.maximum(d_ball(inv(p), (0, 0.24, 0), (0.92, 0.46, 0.36)), inv(p)[:, 1] - 0.3 - 0.35 * np.abs(inv(p)[:, 0]) ** 2), -d_ball(inv(p), (0, 0.3, 0), (0.85, 0.4, 0.3)))  # noqa: E731
    c._add([(R, wood, hull)], None, (-1.1, -0.1, -0.8), (1.1, 1.1, 0.8))
    c.cut(lambda p: d_ball(inv(p), (0.25, 0.08, 0.36), (0.19, 0.14, 0.2)) + 0.03 * noise(p, 12, 2), 0.004)
    c.cut(lambda p: d_ball(inv(p), (-0.5, 0.3, 0.3), (0.12, 0.1, 0.2)) + 0.03 * noise(p, 14, 5), 0.004)
    c.cut(lambda p: p[:, 1], 0.01)
    c.patch(lambda p: 0.04 - 0.4 * noise(p, 4, 6), mossy("#4a5a34"))

    def at(x: float, y: float, z: float) -> np.ndarray:
        return tilt @ vec((x, y, z)) + vec((0, 0.2, 0))

    for i, x in enumerate(np.linspace(-0.72, 0.72, 13)):  # Bare ribs where the planking has gone.
        w = 0.32 * math.sqrt(max(0.05, 1 - (x / 0.9) ** 2))
        m.solid(R, dark, rod([at(x, 0.02, 0.0), at(x, 0.12, w * 0.8), at(x, 0.42 + 0.3 * x * x + 0.07 * (i % 3), w * 1.06)], 0.017, 6, 7), rod([at(x, 0.02, 0.0), at(x, 0.12, -w * 0.8), at(x, 0.4 + 0.3 * x * x, -w * 1.06)], 0.017, 6, 7))
    m.solid(R, dark, limb(np.array([at(0.1, 0, 0), at(0.11, 0.4, 0), at(0.09, 0.8, 0), at(0.1, 1.15, 0)]), 0.04, 0.026, 10), limb(np.array([at(-0.4, 0, 0), at(-0.4, 0.4, 0.01), at(-0.41, 0.75, 0)]), 0.034, 0.024, 10), limb(np.array([at(0.1, 0.85, -0.34), at(0.1, 0.84, 0), at(0.1, 0.83, 0.34)]), 0.021, 0.018, 8))
    rope = Mat("#8a7a58", rough=0.95, stuff="thatch")
    m.solid(R, rope, rod([at(0.1, 1.1, 0), at(0.42, 0.62, 0.1), at(0.78, 0.44, 0.14)], 0.006, 5, 10), rod([at(0.1, 1.1, 0), at(-0.2, 0.7, 0.12), at(-0.4, 0.7, 0.0)], 0.006, 5, 10))
    r = np.random.default_rng(3)
    for i in range(20):
        try:
            p, n = c.hit((r.uniform(-0.7, 0.7), r.uniform(0.0, 0.3), 1.5), (0, 0, -1))
        except ValueError:  # Past the end of the hull.
            continue
        if i % 2:
            m.solid(R, leafy("#5c7038"), blades(scatter(5, 0.02, 0.02, i) + p, r.uniform(0.06, 0.15, 5), 0.006, 0.5, i, 3))
        else:
            bloom(m, p, n, 9, 0.045, 0.6, 0.5, Mat(("#c8785c", "#b89a5c")[i % 4 // 2], rough=0.6, stuff="leaf"), i, "long")
    return m


@toy
def sea_rock() -> Model:
    m = _stones("sea-rock", (stone("#5c6068"), stone("#4e525c"), stone("#6c6e72")), [(0, 0.35, 0, 0.55), (0.45, 0.2, 0.05, 0.36), (-0.45, 0.22, 0.05, 0.38), (0.05, 0.85, -0.05, 0.42), (-0.1, 1.24, -0.08, 0.29), (0.3, 0.6, 0.05, 0.3)], 5200, 12, heart=0.92)
    c = m.clays[0]
    c.patch(lambda p: 0.06 - 0.4 * noise(p, 4, 6), reef("#7c5a5c"))
    r = np.random.default_rng(8)
    for i in range(26):
        a = r.uniform(0, 6.28)
        p, n = c.hit((math.cos(a) * 1.6, r.uniform(0.1, 1.3), 0.4 + abs(math.sin(a)) * 1.4), unit(vec((-math.cos(a), 0, -0.4 - abs(math.sin(a)) * 1.2))))
        if i % 3 == 0:  # Animals of the deep make their own light.
            m.solid(R, Mat(("#8ae0dc", "#a89ae0")[i % 2], rough=0.3, glow=0.8), sphere(0.018, 8).moved(p + n * 0.02))
            m.solid(R, reef("#6c5c70"), rod([p, p + n * 0.02], [0.02, 0.014], 7, 2))
        else:
            bloom(m, p, n, 10, 0.055, 0.5, 0.6, Mat(("#94687c", "#a8845c")[i % 2], rough=0.6, stuff="leaf"), i, "long")
    return m


@toy
def wave() -> Model:
    """A breaker: a smooth glassy back, a hollow face, and foam where the lip is tearing."""
    m = Model("wave", yaw=0)
    long, high = 0.36, 0.62
    # The outline of the wave from its back, over the lip, and down the hollow, seen from the side.
    side = curve([(-0.95, 0.0, 0), (-0.55, 0.09, 0), (-0.2, 0.32, 0), (0.08, 0.56, 0), (0.3, high, 0), (0.46, 0.55, 0), (0.5, 0.44, 0), (0.42, 0.47, 0), (0.29, 0.47, 0), (0.17, 0.36, 0), (0.15, 0.19, 0), (0.26, 0.06, 0), (0.5, 0.0, 0)], 80)
    n, rows = len(side), 37
    r = np.random.default_rng(1)
    grid = np.zeros((rows, n, 3), dtype=F)
    for j, t in enumerate(np.sin(np.linspace(-1, 1, rows) * math.pi / 2)):
        tall = (1 - abs(t) ** 2.4) ** 0.6 * (1 + 0.07 * math.sin(t * 5 + 0.6)) + 0.002
        grid[j] = side * vec((1, tall, 1)) + vec((0.07 * math.sin(t * 3.1) - 0.16 * t * t, 0, t * long))
    flat = grid.reshape(-1, 3)
    flat += np.stack([noise(flat, 6, 3, 3), 0.6 * noise(flat, 9, 5, 3), 0 * flat[:, 0]], axis=1) * 0.02 * np.clip(flat[:, 1:2] * 6, 0, 1)
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i) for j in range(rows - 1) for i in range(n - 1)] + [(j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(rows - 1) for i in range(n - 1)]
    f = np.array(f)
    way = np.zeros_like(flat)
    turned = np.cross(flat[f[:, 1]] - flat[f[:, 0]], flat[f[:, 2]] - flat[f[:, 0]])
    for k in range(3):
        np.add.at(way, f[:, k], turned)
    way /= np.linalg.norm(way, axis=1, keepdims=True) + 1e-9
    if way[(rows // 2) * n + n // 4][1] < 0:
        f, way = f[:, [0, 2, 1]], -way
    along = np.tile(np.arange(n) / (n - 1), rows)
    def rise(x: np.ndarray, low: float, high_: float) -> np.ndarray:
        t = np.clip((x - low) / (high_ - low), 0, 1)
        return (t * t * (3 - 2 * t))[:, None]

    lace = 0.17 * (noise(flat, 11, 7, 4, True) - 0.42) + 0.09 * noise(flat, 34, 8, 3)
    foam = np.maximum(np.maximum(rise(0.13 + lace - np.abs(along - 0.43), -0.015, 0.02), rise(along + lace, 0.92, 0.97)), 0.8 * rise(lace, 0.06, 0.1))
    thin = rise(along + 0.3 * lace, 0.1, 0.36)  # Light comes through where the water is thin.
    deep, green, white = (np.array(Mat(h).rgb, dtype=F) for h in ("#1b5766", "#458f96", "#eef4f5"))
    water = (deep * (1 - thin) + green * thin) * (1 - foam) + white * foam
    m.solid(R, Mat("#ffffff", rough=0.09, fuzz=0.2, stuff="plain"), Solid(flat, way.astype(F), f, water.astype(F)))
    for _ in range(230):  # Spray, thrown off the lip.
        t, back = r.uniform(-0.85, 0.85), r.random()
        at = vec((0.4 - 0.3 * back - 0.16 * t * t, high * (1 - abs(t) ** 2.4) ** 0.6 + 0.02 + 0.09 * back * r.random(), t * long)) + r.normal(0, 1, 3) * vec((0.05, 0.022, 0.015))
        m.solid(R, FOAM, sphere(float(r.uniform(0.003, 0.012)), 6).moved(at))
    return m


@toy
def roots() -> Model:
    """A slice through the ground, with roots hanging down from the turf on top."""
    m, c = prop("roots", 130, 6000, 0.03)
    dark, pale = Mat("#4a3322", rough=0.95, fuzz=0, stuff="soil"), Mat("#7c5c3e", rough=0.95, fuzz=0, stuff="soil")
    c.box(R, (0, 0.42, 0), (1.17, 0.44, 0.17), 0.05, dark)
    c.weather(0.035, 5, 4, 4)
    c.cut(lambda p: p[:, 1], 0.01)
    c.patch(lambda p: p[:, 1] - 0.42 - 0.12 * noise(p, 3, 4), pale)
    c.patch(lambda p: 0.8 - p[:, 1] - 0.05 * noise(p, 8, 6), Mat("#64783a", rough=0.95, fuzz=0.5, stuff="turf"))
    r = np.random.default_rng(5)
    spots = np.stack([r.uniform(-1.15, 1.15, 560), np.full(560, 0.84), r.uniform(-0.16, 0.19, 560)], axis=1).astype(F)
    for i, mat in enumerate((SUMMER, SPRING, leafy("#a49a58"))):
        m.solid(R, mat, blades(spots[i::3], r.uniform(0.06, 0.15, len(spots[i::3])), 0.006, 0.5, i, 3))
    pale_root = Mat("#cdb890", rough=0.8, fuzz=0, stuff="wood")
    for x in (-0.85, -0.52, -0.2, 0.12, 0.42, 0.8):
        main = wander((x, 0.84, 0.17), (x + r.normal(0, 0.1), r.uniform(0.15, 0.35), 0.19), 9, 0.05, int(x * 99) + 200)
        m.solid(R, pale_root, limb(main, 0.017, 0.003, 6, lumps=0.2))
        for j in range(2, 9):
            for s in (-1, 1):
                end = main[j] + vec((s * r.uniform(0.08, 0.2), -r.uniform(0.05, 0.16), 0.004))
                m.solid(R, pale_root, limb(wander(main[j], end, 5, 0.09, int(r.integers(1e6))), 0.006, 0.0015, 4, lumps=0.2))
    for i in range(24):
        q = r.uniform(0.022, 0.06)
        x, y = r.uniform(-1.05, 1.05), r.uniform(0.06, 0.6)
        p, _ = c.hit((x, y, 2), (0, 0, -1))
        m.solid(R, (GREY, stone("#a08a6c"), PALE_GREY)[i % 3], sphere((q, q * 0.74, q * 0.6), 9).moved(p, (0, 0, r.uniform(0, 180))))
    return m
