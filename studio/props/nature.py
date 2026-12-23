"""Trees, flowers, rocks and weather. Props have no bones: they stand still, or sway all in one piece."""
from kinds import *  # noqa: F403
from workshop import toy

BARK, DARK_BARK = clay("#9a6440"), clay("#6f4634")
GRASS, LEAFY, DEEP = clay("#7cc650"), clay("#5fb04a"), clay("#3f8f48")
R = "root"


def prop(name: str, detail: int = 84, tris: int = 1500, k: float = 0.05, sways: float = 0) -> tuple[Model, Clay]:
    m = Model(name, yaw=0)
    if sways:
        m.traits["sways"] = sways
    return m, m.clay(k=k, detail=detail, tris=tris, joint=0.01)


def puffs(c: Clay, mats: Sequence[Mat], spots: Sequence[tuple[float, float, float, float]], k: float = 0.05) -> None:
    for i, (x, y, z, r) in enumerate(spots):
        c.ball(R, (x, y, z), (r, r * 0.92, r), mats[i % len(mats)], k=k)


def tufted(core: Sequence[tuple[float, float, float, float]], each: int, r: float) -> list[tuple[float, float, float, float]]:
    """Covers round shapes in small tufts, so that a tree looks leafy instead of like a balloon."""
    spots = list(core)
    for n, (x, y, z, big) in enumerate(core):
        for i in range(each):
            v = 1 - (i + 0.5) * 2 / each
            a, q = i * 2.39996 + n * 1.7, math.sqrt(1 - v * v)
            at = (x + math.cos(a) * q * big * 0.92, y + v * big * 0.88, z + math.sin(a) * q * big * 0.92)
            if any(math.dist(at, (cx, cy, cz)) < cr * 0.8 for m, (cx, cy, cz, cr) in enumerate(core) if m != n):
                continue
            spots.append((*at, r * (0.85 + 0.3 * ((i * 7 + n) % 5) / 4)))
    return spots


CROWN = tufted([(0, 1.12, 0, 0.36), (-0.31, 0.98, 0.05, 0.26), (0.32, 1.0, 0.03, 0.27), (0.02, 0.93, 0.24, 0.26), (0.0, 1.4, -0.02, 0.26), (0, 0.95, -0.24, 0.26)], 15, 0.13)


def _tree(name: str, mats: Sequence[Mat], fruit: Mat | None = None, bark: Mat = BARK) -> Model:
    m, c = prop(name, 104, 3800, sways=0.018)
    c.tube(R, [(0, 0, 0), (0.03, 0.4, 0), (0, 0.8, 0)], [0.15, 0.09, 0.1], bark, 8)
    puffs(c, mats, CROWN, 0.02)
    if fruit:
        for i in range(15):
            a, y = i * 2.4, 0.82 + 0.72 * ((i * 7) % 15) / 15
            d = vec((math.sin(a), 0, math.cos(a)))
            p, n = c.hit(vec((0, y, 0)) + d * 2, -d)
            m.solid(R, fruit, sphere(0.062, 9).moved(p + n * 0.02))
    return m


@toy
def tree_round() -> Model:
    return _tree("tree-round", (LEAFY, GRASS, clay("#6cbc4c")))


@toy
def tree_apple() -> Model:
    return _tree("tree-apple", (LEAFY, clay("#6cbc4c")), Mat("#ec3a30", rough=0.25, fuzz=0.2))


@toy
def tree_blossom() -> Model:
    return _tree("tree-blossom", (clay("#ffb3cd"), clay("#ff9dbd"), clay("#ffc9dc")), Mat("#fff3f7", rough=0.7))


@toy
def tree_dusk() -> Model:
    return _tree("tree-dusk", (clay("#7d63c8"), clay("#6a52b4"), clay("#8f76d6")), bark=clay("#5a4378"))


@toy
def tree_oak() -> Model:
    m, c = prop("tree-oak", 120, 5600, sways=0.012)
    c.tube(R, [(0, 0, 0), (0.05, 0.5, 0), (0, 1.0, 0)], [0.3, 0.18, 0.2], BARK, 8)
    for x, z in ((0.36, 0.1), (-0.34, 0.12), (0.05, 0.36)):
        c.limb(R, (x * 0.5, 0.08, z * 0.5), (x, 0.0, z), 0.12, 0.04, BARK)
    for s in (-1, 1):
        c.limb(R, (0, 0.8, 0), (s * 0.5, 1.25, 0.05), 0.12, 0.07, BARK)
    puffs(c, (LEAFY, GRASS, DEEP), tufted([(0, 1.62, 0, 0.48), (-0.55, 1.42, 0.05, 0.36), (0.56, 1.44, 0.05, 0.36), (-0.26, 1.42, 0.32, 0.3), (0.28, 1.4, 0.33, 0.3), (-0.3, 1.86, 0.08, 0.3), (0.34, 1.88, 0.05, 0.32), (0, 1.5, -0.33, 0.36)], 14, 0.16), 0.022)
    return m


@toy
def tree_pine() -> Model:
    m, c = prop("tree-pine", 96, 2200, 0.02, sways=0.02)
    c.limb(R, (0, 0, 0), (0, 0.5, 0), 0.1, 0.08, DARK_BARK)
    for i, (y, r) in enumerate(((0.36, 0.44), (0.68, 0.37), (0.98, 0.29), (1.25, 0.2))):
        mat = (DEEP, clay("#4c9f52"))[i % 2]
        c.limb(R, (0, y, 0), (0, y + 0.42, 0), r, 0.03, mat)
        for j in range(8):
            a = j * math.pi / 4 + i * 0.4
            c.ball(R, (math.sin(a) * r * 0.86, y - 0.03, math.cos(a) * r * 0.86), r * 0.26, mat, k=0.03)
        c.cut(lambda p, y=y, r=r: np.maximum(np.abs(p[:, 1] - y + 0.21) - 0.09, 0.12 - np.hypot(p[:, 0], p[:, 2])) if y < 0.5 else p[:, 1] * 0 + 1, 0.02)
    return m


@toy
def tree_cypress() -> Model:
    m, c = prop("tree-cypress", 84, 1200, 0.08, sways=0.03)
    c.limb(R, (0, 0, 0), (0, 0.3, 0), 0.06, 0.05, DARK_BARK)
    c.limb(R, (0, 0.38, 0), (0, 1.0, 0), 0.19, 0.15, DEEP)
    c.limb(R, (0, 1.0, 0), (0, 1.55, 0), 0.15, 0.02, DEEP)
    for i in range(10):
        a = i * 2.4
        c.ball(R, (math.sin(a) * 0.13, 0.35 + i * 0.085, math.cos(a) * 0.13), 0.085, clay("#4c9f52") if i % 2 else DEEP, k=0.04)
    return m


@toy
def tree_palm() -> Model:
    m, c = prop("tree-palm", 104, 3000, 0.02, sways=0.03)
    c.tube(R, [(0, 0, 0), (0.1, 0.5, 0), (0.14, 1.0, 0), (0.08, 1.5, 0)], [0.12, 0.08, 0.075, 0.07], [clay("#b98a5a"), clay("#9a6e44")] * 5, 20)
    leaves = m.clay(k=0.004, detail=112, tris=2600, joint=0.01)
    for i in range(8):
        a = i * 45 + 10
        t = math.radians(a)
        x, z = math.sin(t), math.cos(t)
        for j in range(5):  # Each frond is a row of overlapping leaves along a curve.
            u = j / 4
            q0 = vec((0.08 + x * 0.68 * u, 1.55 + 0.16 * math.sin(u * 2.4) - 0.42 * u * u, z * 0.68 * u))
            u2 = u + 0.24
            q1 = vec((0.08 + x * 0.68 * u2, 1.55 + 0.16 * math.sin(u2 * 2.4) - 0.42 * u2 * u2, z * 0.68 * u2))
            leaves.limb(R, q0, q1, 0.085 - 0.012 * j, 0.07 - 0.013 * j, LEAFY if i % 2 else GRASS, k=0.02)
    for i in range(3):
        a = i * 2.1
        m.solid(R, clay("#7a4a2a"), sphere(0.07, 10).moved((0.08 + math.sin(a) * 0.09, 1.44, math.cos(a) * 0.09)))
    return m


@toy
def tree_acacia() -> Model:
    m, c = prop("tree-acacia", 104, 2600, 0.04, sways=0.012)
    c.tube(R, [(0, 0, 0), (0.04, 0.4, 0), (-0.02, 0.75, 0)], [0.11, 0.07, 0.06], BARK, 7)
    for x, z in ((0.42, 0.08), (-0.4, 0.05), (0.05, -0.25)):
        c.limb(R, (0, 0.65, 0), (x, 1.12, z), 0.055, 0.035, BARK)
    for i, (x, y, z, r) in enumerate(((0, 1.26, 0, 0.5), (0.5, 1.2, 0.08, 0.36), (-0.5, 1.18, 0.05, 0.38), (0.1, 1.2, 0.32, 0.34), (0, 1.22, -0.3, 0.36), (0.15, 1.4, 0, 0.3), (-0.25, 1.37, 0, 0.28))):
        c.ball(R, (x, y, z), (r, r * 0.32, r * 0.85), (clay("#8fae3e"), clay("#7a9a38"), clay("#a5bf4e"))[i % 3], k=0.04)
    return m


@toy
def tree_fern() -> Model:
    """Tall prehistoric trees with a feathery crown."""
    m, c = prop("tree-fern", 110, 2600, 0.02, sways=0.02)
    c.tube(R, [(0, 0, 0), (0.04, 0.8, 0), (0, 1.7, 0)], [0.13, 0.085, 0.075], [clay("#8a5f42"), clay("#74503a")] * 7, 28)
    for i in range(10):
        t = i * 2 * math.pi / 10
        x, z = math.sin(t), math.cos(t)
        c.tube(R, [(0, 1.7, 0), (x * 0.3, 1.92, z * 0.3), (x * 0.58, 1.82, z * 0.58), (x * 0.74, 1.6, z * 0.74)], [0.06, 0.09, 0.085, 0.02], GRASS if i % 2 else LEAFY, 8, k=0.012)
    c.ball(R, (0, 1.76, 0), 0.13, LEAFY)
    return m


@toy
def tree_willow() -> Model:
    m, c = prop("tree-willow", 110, 4200, 0.03, sways=0.02)
    c.tube(R, [(0, 0, 0), (-0.05, 0.5, 0), (0, 1.1, 0)], [0.18, 0.11, 0.12], BARK, 8)
    puffs(c, (clay("#7fb65a"), clay("#6aa550"), clay("#94c46a")), tufted([(0, 1.5, 0, 0.36), (-0.33, 1.4, 0, 0.24), (0.33, 1.4, 0, 0.24), (0, 1.42, 0.26, 0.24)], 13, 0.12), 0.02)
    for i in range(24):
        a = i * 2 * math.pi / 24
        r = 0.6 + 0.06 * (i % 3)
        c.tube(R, [(math.sin(a) * 0.4, 1.45, math.cos(a) * 0.36), (math.sin(a) * r, 1.05, math.cos(a) * r * 0.85), (math.sin(a) * r * 1.02, 0.42 + 0.14 * (i % 4), math.cos(a) * r * 0.88)], [0.06, 0.05, 0.02], (clay("#8cc262"), clay("#6aa550"), clay("#9fd074"))[i % 3], 8, k=0.008)
    return m


@toy
def tree_bent() -> Model:
    """Blown over by the wind, towards the left of the page."""
    m, c = prop("tree-bent", 100, 2600, 0.05, sways=0.05)
    c.tube(R, [(0.1, 0, 0), (0.05, 0.35, 0), (-0.14, 0.72, 0), (-0.4, 0.95, 0)], [0.12, 0.08, 0.07, 0.05], BARK, 10)
    for i, (x, y, z, r) in enumerate(((-0.35, 1.02, 0, 0.27), (-0.62, 0.98, 0.05, 0.23), (-0.18, 1.1, 0, 0.21), (-0.88, 0.92, 0, 0.17), (-0.5, 1.15, -0.04, 0.2), (-1.08, 0.88, 0, 0.1))):
        c.ball(R, (x, y, z), (r * 1.25, r * 0.78, r), (LEAFY, DEEP, GRASS)[i % 3], (0, 0, 10), k=0.05)
    return m


@toy
def tree_jungle() -> Model:
    m, c = prop("tree-jungle", 120, 5200, 0.04, sways=0.01)
    c.tube(R, [(0, 0, 0), (0.06, 0.7, 0), (0, 1.5, 0)], [0.27, 0.16, 0.16], BARK, 10)
    for a in (0.4, 2.2, 4.2):
        c.limb(R, (math.sin(a) * 0.1, 0.2, math.cos(a) * 0.1), (math.sin(a) * 0.42, 0.0, math.cos(a) * 0.36), 0.1, 0.05, BARK)
    puffs(c, (DEEP, LEAFY, clay("#4fa04a")), tufted([(0, 1.95, 0, 0.44), (-0.5, 1.75, 0.05, 0.33), (0.5, 1.78, 0.02, 0.33), (0.0, 1.7, 0.34, 0.3), (0.0, 2.2, 0, 0.3)], 14, 0.16), 0.022)
    for x, z, low in ((-0.6, 0.2, 0.8), (0.42, 0.3, 0.95), (0.72, 0.1, 0.7), (-0.2, 0.42, 1.1)):
        c.tube(R, [(x, 1.6, z), (x * 1.05, 1.25, z * 1.1), (x * 0.95, low, z)], [0.03, 0.024, 0.03], clay("#6cbc4c"), 8, k=0.01)
    return m


@toy
def bush() -> Model:
    m, c = prop("bush", 80, 1700, 0.03, sways=0.04)
    puffs(c, (LEAFY, GRASS, DEEP), tufted([(0, 0.2, 0, 0.21), (-0.22, 0.14, 0.03, 0.16), (0.23, 0.15, 0.02, 0.17)], 13, 0.085), 0.014)
    c.cut(lambda p: p[:, 1], 0.01)
    return m


def _blooms(m: Model, c: Clay, mats: Sequence[Mat], count: int, r: float, wide: float, high: float) -> None:
    for i in range(count):
        a, y = i * 2.4, high * (0.25 + 0.75 * ((i * 5) % count) / count)
        d = vec((math.sin(a), 0.35, math.cos(a)))
        d /= np.linalg.norm(d)
        p, n = c.hit(vec((0, y * 0.6, 0)) + d * wide * 2, -d)
        m.solid(R, mats[i % len(mats)], sphere((r, r * 0.7, r), 8).moved(p + n * r * 0.3, facing(n) @ turn((90, 0, 0))))
        m.solid(R, clay("#ffd23f"), sphere(r * 0.36, 6).moved(p + n * r * 0.95))


@toy
def bush_flower() -> Model:
    m = bush()
    m.name = "bush-flower"
    _blooms(m, m.clays[0], (clay("#ff8fb0"), clay("#fff6f0"), clay("#ffb84a")), 12, 0.045, 0.5, 0.42)
    return m


@toy
def rosebush() -> Model:
    m, c = prop("rosebush", 80, 1500, 0.03, sways=0.02)
    puffs(c, (LEAFY, DEEP), [(0, 0.3, 0, 0.3), (-0.3, 0.26, 0, 0.26), (0.3, 0.27, 0, 0.26), (0, 0.55, 0, 0.24), (-0.26, 0.5, 0, 0.19), (0.25, 0.52, 0, 0.2)], 0.03)
    c.cut(lambda p: p[:, 1], 0.01)
    _blooms(m, c, (clay("#ff8fb0"), clay("#ffd3e0"), clay("#f56a95")), 18, 0.062, 0.7, 0.8)
    return m


def _blades(name: str, mats: Sequence[Mat], count: int, high: float, r: float, sways: float) -> Model:
    m, c = prop(name, 64, 520, 0.004, sways)
    for i in range(count):
        a = i * 2.4
        x, z = math.sin(a) * r * math.sqrt(i / count), math.cos(a) * r * math.sqrt(i / count)
        h = high * (0.7 + 0.3 * ((i * 3) % 5) / 4)
        c.limb(R, (x, 0, z), (x * 2.0 + math.sin(i) * 0.02, h, z * 1.8), high * 0.085, high * 0.014, mats[i % len(mats)])
    return m


@toy
def grass() -> Model:
    return _blades("grass", (GRASS, LEAFY, clay("#93d460")), 9, 0.17, 0.06, 1.6)


@toy
def grass_tall() -> Model:
    return _blades("grass-tall", (clay("#e8c25a"), clay("#d6a944"), clay("#f2d47c")), 13, 0.4, 0.1, 0.6)


@toy
def grass_night() -> Model:
    return _blades("grass-night", (clay("#4f7fae"), clay("#3f6a9c"), clay("#6a97c4")), 9, 0.19, 0.06, 1.4)


@toy
def reeds() -> Model:
    m = _blades("reeds", (LEAFY, DEEP, GRASS), 11, 0.7, 0.1, 0.25)
    for x, h, z in ((0.0, 0.82, 0.0), (0.1, 0.7, 0.03), (-0.09, 0.74, -0.02)):
        m.solid(R, LEAFY, rod([(x * 0.4, 0, z), (x, h, z)], 0.011, 6, 2))
        m.solid(R, clay("#8a5a3a"), rod([(x, h - 0.02, z), (x * 1.06, h + 0.12, z)], 0.032, 8, 3))
    return m


@toy
def fern() -> Model:
    m, c = prop("fern", 84, 1500, 0.006, 0.35)
    for i in range(9):
        t = i * 2 * math.pi / 9
        x, z = math.sin(t), math.cos(t)
        h = 0.36 + 0.08 * (i % 3)
        c.tube(R, [(0, 0, 0), (x * 0.14, h, z * 0.14), (x * 0.34, h * 0.95, z * 0.34), (x * 0.48, h * 0.5, z * 0.48)], [0.025, 0.06, 0.055, 0.01], (LEAFY, GRASS, DEEP)[i % 3], 8)
    return m


@toy
def monstera() -> Model:
    m, c = prop("monstera", 100, 2200, 0.004, 0.2)
    for i, (a, lean, size) in enumerate(((0, 34, 0.5), (72, 46, 0.46), (-70, 46, 0.46), (150, 50, 0.4), (-150, 50, 0.42), (30, 12, 0.56))):
        shape = blob([(0, 0), (0.42, 0.12), (0.5, 0.44), (0.28, 0.8), (0, 1.0), (-0.28, 0.8), (-0.5, 0.44), (-0.42, 0.12)], 30) * size
        t, tilt = math.radians(a), math.radians(lean)
        base = vec((math.sin(t) * math.sin(tilt) * 0.3, 0.3 * math.cos(tilt) + 0.02, math.cos(t) * math.sin(tilt) * 0.3))
        c.limb(R, (0, 0, 0), base, 0.02, 0.016, LEAFY)
        way = turn((0, a, 0)) @ turn((lean + 8, 0, 0))
        mat = (DEEP, LEAFY, clay("#4fa04a"))[i % 3]
        c._add([(R, mat, lambda p, base=base, way=way, shape=shape: d_slab((p - base) @ way, (0, 0, 0), shape, 0.012, 0.011, None, 0.05))], None, base - size * 1.1, base + size * 1.1)
    return m


def _flower(name: str, head: Callable[[Model, Clay], None], sways: float = 0.7) -> Model:
    m, c = prop(name, 60, 700, 0.006, sways)
    c.limb(R, (0, 0, 0), (0, 0.27, 0), 0.013, 0.011, LEAFY)
    for s in (-1, 1):
        c.slab(R, (0, 0.03, 0), leaf(0.17, 0.034), 0.007, LEAFY, (0, 0, s * -46), puff=0.03)
    head(m, c)
    return m


@toy
def daisy() -> Model:
    def head(m: Model, c: Clay) -> None:
        for i in range(9):
            t = i * 2 * math.pi / 9
            c.ball(R, (math.sin(t) * 0.062, 0.285 - math.cos(t) * 0.028, math.cos(t) * 0.05 + 0.02), (0.022, 0.012, 0.04), clay("#ffffff"), (28, math.degrees(t), 0), k=0.004)
        m.solid(R, clay("#ffc93a"), sphere((0.034, 0.024, 0.034), 10).moved((0, 0.297, 0.028), (28, 0, 0)))

    return _flower("daisy", head)


@toy
def poppy() -> Model:
    def head(m: Model, c: Clay) -> None:
        for i in range(5):
            t = i * 2 * math.pi / 5
            c.ball(R, (math.sin(t) * 0.045, 0.3, math.cos(t) * 0.045), (0.045, 0.045, 0.018), clay("#ff6a4a"), (-16, math.degrees(t), 0), k=0.008)
        m.solid(R, clay("#4a3038"), sphere(0.024, 8).moved((0, 0.3, 0.01)))

    return _flower("poppy", head)


@toy
def tulip() -> Model:
    def head(m: Model, c: Clay) -> None:
        for i in range(5):
            t = i * 2 * math.pi / 5
            c.ball(R, (math.sin(t) * 0.028, 0.315, math.cos(t) * 0.028), (0.034, 0.058, 0.022), clay("#ff9ac0" if i % 2 else "#ff7fae"), (0, math.degrees(t), 0), k=0.008)

    return _flower("tulip", head)


@toy
def bluebell() -> Model:
    def head(m: Model, c: Clay) -> None:
        for i in range(5):
            a = i * 2.4
            c.ball(R, (math.sin(a) * 0.036, 0.17 + i * 0.034, math.cos(a) * 0.036), (0.027, 0.03, 0.027), clay("#8a8cf0" if i % 2 else "#a9a6fa"), k=0.006)

    return _flower("bluebell", head)


@toy
def lavender() -> Model:
    m, c = prop("lavender", 64, 900, 0.006, 0.5)
    for i in range(6):
        a = i * 2.4
        x, z, h = math.sin(a) * 0.08, math.cos(a) * 0.08, 0.3 + 0.05 * (i % 3)
        c.limb(R, (x * 0.4, 0, z * 0.4), (x, h, z), 0.012, 0.01, LEAFY)
        c.limb(R, (x, h - 0.06, z), (x * 1.15, h + 0.09, z * 1.15), 0.03, 0.014, clay("#a07ae0" if i % 2 else "#b896ee"))
    return m


@toy
def mushroom() -> Model:
    m, c = prop("mushroom", 64, 900, 0.015)
    for x, z, h, r in ((0, 0, 0.17, 0.13), (0.14, 0.05, 0.1, 0.08)):
        c.limb(R, (x, 0, z), (x, h, z), r * 0.42, r * 0.34, clay("#fff3dc"))
        c.ball(R, (x, h + r * 0.16, z), (r, r * 0.72, r), clay("#ee5a48"), k=0.004)
        c.cut(lambda p, x=x, z=z, h=h, r=r: np.maximum(d_ball(p, (x, h - r * 0.42, z), (r * 1.2, r * 0.5, r * 1.2)), r * 0.4 - np.hypot(p[:, 0] - x, p[:, 2] - z)), 0.01)
        for i in range(5):
            a = i * 1.4
            c.spot((x + math.sin(a) * r * 0.62, h + r * 0.56, z + math.cos(a) * r * 0.62), r * 0.2, clay("#fff6ea"))
    return m


@toy
def mushroom_glow() -> Model:
    m, c = prop("mushroom-glow", 64, 900, 0.015)
    for x, z, h, r in ((0, 0, 0.18, 0.11), (0.13, 0.05, 0.11, 0.075), (-0.1, 0.07, 0.08, 0.06)):
        c.limb(R, (x, 0, z), (x, h, z), r * 0.36, r * 0.28, clay("#d8e6ff"))
        c.ball(R, (x, h + r * 0.1, z), (r, r * 0.75, r), Mat("#6fe0e8", rough=0.5, glow=0.6), k=0.004)
    return m


@toy
def lily_pad() -> Model:
    m, c = prop("lily-pad", 60, 700, 0.006)
    c.disc(R, (0, 0.014, 0), 0.2, 0.014, 0.012, LEAFY)
    c.cut(lambda p: np.maximum(np.abs(p[:, 0]) - (p[:, 2] - 0.02) * 0.35, 0.02 - p[:, 2]), 0.006)
    for i in range(8):
        t = i * math.pi / 4
        up = 0.75 if i % 2 else 0.35
        c.limb(R, (-0.06, 0.03, -0.04), (-0.06 + math.sin(t) * 0.075, 0.03 + up * 0.09, -0.04 + math.cos(t) * 0.075), 0.022, 0.009, clay("#ffb3cf" if i % 2 else "#fff0f5"))
    c.ball(R, (-0.06, 0.055, -0.04), 0.018, clay("#ffd23f"))
    return m


# --- stone, earth and water ----------------------------------------------------------------------


def _stones(name: str, mats: Sequence[Mat], spots: Sequence[tuple[float, float, float, float]], tris: int = 700, k: float = 0.02) -> Model:
    m, c = prop(name, 64, tris, k)
    for i, (x, y, z, r) in enumerate(spots):
        c.box(R, (x, y, z), (r, r * 0.76, r * 0.88), r * 0.52, mats[i % len(mats)], (i * 31 % 40 - 20, i * 57 % 90, i * 23 % 30 - 15))
    c.cut(lambda p: p[:, 1], 0.008)
    return m


GREY, PALE_GREY = clay("#a9a6b4"), clay("#c2bfca")


@toy
def rock() -> Model:
    return _stones("rock", (GREY, PALE_GREY), [(0, 0.08, 0, 0.15), (0.17, 0.04, 0.05, 0.09)])


@toy
def rocks() -> Model:
    return _stones("rocks", (GREY, PALE_GREY, clay("#96929f")), [(0, 0.2, 0, 0.32), (0.32, 0.1, 0.08, 0.2), (-0.3, 0.1, 0.1, 0.19), (0.08, 0.05, 0.3, 0.13), (-0.05, 0.4, -0.05, 0.2)], 1300)


@toy
def rocks_red() -> Model:
    return _stones("rocks-red", (clay("#e0824a"), clay("#c9683a"), clay("#eb9a62")), [(0, 0.2, 0, 0.34), (0.34, 0.12, 0.08, 0.22), (-0.32, 0.1, 0.1, 0.2), (0.0, 0.48, -0.05, 0.24), (0.1, 0.05, 0.3, 0.14)], 1400)


@toy
def rocks_moon() -> Model:
    return _stones("rocks-moon", (clay("#b9bac8"), clay("#a3a5b6")), [(0, 0.12, 0, 0.2), (0.2, 0.06, 0.05, 0.12), (-0.17, 0.05, 0.06, 0.1)], 800)


@toy
def log() -> Model:
    m, c = prop("log", 72, 1000, 0.02)
    c.limb(R, (-0.36, 0.11, 0), (0.36, 0.11, 0), 0.12, 0.115, BARK)
    c.limb(R, (0.1, 0.15, 0), (0.16, 0.3, 0.05), 0.045, 0.035, BARK)
    for s in (-1, 1):
        c.cut(lambda p, s=s: 0.36 - s * p[:, 0], 0.004)
        m.solid(R, clay("#e8c290"), cylinder(0.092, 0.008, 0.004, 18, "x").moved((s * 0.36, 0.11, 0)))
        m.solid(R, clay("#c99a62"), ring(0.05, 0.008, 18, 6, "x").moved((s * 0.366, 0.11, 0)))
    for i in range(4):
        c.ball(R, (-0.25 + i * 0.14, 0.21, 0.03), (0.075, 0.03, 0.06), clay("#7cc650"), k=0.01)
    return m


def _cavern(name: str, mats: Sequence[Mat], grass: Mat, inside: str) -> Model:
    m, c = prop(name, 108, 3400, 0.05)
    for i, (x, y, z, r) in enumerate(((-0.62, 0.3, 0, 0.36), (0.62, 0.3, 0, 0.37), (-0.42, 0.72, 0, 0.34), (0.42, 0.72, 0, 0.35), (0, 0.95, -0.03, 0.38), (-0.95, 0.17, 0.05, 0.24), (0.96, 0.18, 0.05, 0.25), (0, 0.5, -0.38, 0.6))):
        c.box(R, (x, y, z), (r, r * 0.86, r * 0.86), r * 0.45, mats[i % len(mats)], (0, i * 37 % 60, i * 19 % 24 - 12))
    c.cut(lambda p: np.minimum(d_ball(p, (0, 0.42, 0.25), (0.34, 0.36, 0.55)), d_box(p, (0, 0.15, 0.25), (0.34, 0.28, 0.5), 0.05)), 0.04)
    c.cut(lambda p: p[:, 1], 0.01)
    c.patch(lambda p: d_ball(p, (0, 0.38, 0.1), (0.37, 0.4, 0.42)), clay(inside))
    for i in range(6):
        c.ball(R, (-0.55 + i * 0.22, 1.02 + 0.2 * math.sin(i * 0.62 + 0.1), 0.02), (0.16, 0.05, 0.16), grass, k=0.02)
    return m


@toy
def cave() -> Model:
    return _cavern("cave", (clay("#7f8fc0"), clay("#6f7db2"), clay("#93a2cf")), clay("#5a83b8"), "#2c3260")


@toy
def den() -> Model:
    return _cavern("den", (clay("#e8904e"), clay("#d67a3c"), clay("#f0a566")), clay("#a9b84a"), "#5f3426")


@toy
def waterfall() -> Model:
    m, c = prop("waterfall", 108, 3400, 0.05)
    stone = (clay("#9a9aa8"), clay("#868796"), clay("#adadba"))
    for i, (x, y, z, r) in enumerate(((-0.55, 0.3, 0, 0.36), (0.55, 0.3, 0, 0.36), (-0.5, 0.85, -0.04, 0.34), (0.5, 0.85, -0.04, 0.34), (-0.48, 1.3, -0.1, 0.27), (0.48, 1.3, -0.1, 0.27), (0, 0.6, -0.3, 0.5), (0, 1.15, -0.3, 0.36), (-0.88, 0.2, 0.08, 0.25), (0.9, 0.2, 0.08, 0.26))):
        c.box(R, (x, y, z), (r, r * 0.95, r * 0.8), r * 0.42, stone[i % 3], (0, i * 37 % 50, i * 19 % 20 - 10))
    c.cut(lambda p: p[:, 1], 0.01)
    for x, y in ((-0.6, 1.55), (0.6, 1.55), (-0.85, 1.08), (0.86, 1.1), (-1.0, 0.45), (1.02, 0.45)):
        c.ball(R, (x, y, 0.0), (0.27, 0.11, 0.24), LEAFY if x > 0 else DEEP, k=0.03)
    fall = m.clay(k=0.03, detail=90, tris=1700, joint=0.01)
    white = Mat("#eafaff", rough=0.3, glow=0.12, fuzz=0)
    for i in range(-3, 4):
        x = i * 0.075
        fall.tube(R, [(x, 1.42, -0.12), (x, 1.4, 0.1), (x * 1.06, 0.8, 0.2), (x * 1.15, 0.05, 0.26)], [0.045, 0.055, 0.055, 0.065], WATER if i % 2 else white, 10)
    for i in range(9):
        a = i * 0.7 - 1.4
        fall.ball(R, (math.sin(a) * 0.36, 0.05, 0.28 + math.cos(a) * 0.12), 0.085, white)
    m.traits["flows"] = 1
    return m


@toy
def cliff_white() -> Model:
    m, c = prop("cliff-white", 100, 2600, 0.06)
    chalk = (clay("#fdf6e6"), clay("#f0e4cc"), clay("#fffaf0"))
    for i, (x, y, z, r) in enumerate(((0, 0.35, 0, 0.45), (0.5, 0.28, 0.02, 0.38), (-0.45, 0.42, 0, 0.42), (-0.2, 0.95, -0.05, 0.42), (0.3, 0.8, -0.05, 0.36), (-0.62, 0.95, -0.05, 0.34))):
        c.box(R, (x, y, z), (r, r * 1.1, r * 0.7), r * 0.4, chalk[i % 3], (0, i * 20 % 40 - 20, i * 13 % 14 - 7))
    c.cut(lambda p: p[:, 1], 0.01)
    c.patch(lambda p: 1.18 - p[:, 1] - 0.35 * p[:, 0] * -1 + 0.03 * np.sin(p[:, 0] * 15), GRASS)
    for x, y in ((-0.5, 1.36), (-0.15, 1.38), (0.32, 1.17)):
        c.ball(R, (x, y, -0.05), (0.26, 0.09, 0.24), GRASS, k=0.05)
    return m


@toy
def mountain() -> Model:
    m, c = prop("mountain", 92, 1800, 0.1)
    for i, (x, z, h, r) in enumerate(((0, 0, 1.5, 0.75), (0.65, 0.05, 1.05, 0.55), (-0.62, 0.02, 1.15, 0.58))):
        c.limb(R, (x, 0, z), (x * 0.96, h, z), r, 0.05, clay("#8f9ccc" if i % 2 else "#a0acd8"))
    c.cut(lambda p: p[:, 1], 0.01)
    c.patch(lambda p: 1.02 - p[:, 1] + 0.09 * np.sin(p[:, 0] * 12) + 0.2 * np.abs(p[:, 0]), clay("#ffffff"))
    return m


@toy
def hill_house() -> Model:
    """A cosy front door in the side of a hill."""
    m, c = prop("hill-house", 116, 4200, 0.08)
    turf, wood = clay("#5f9f6a"), clay("#a5673a")
    c.ball(R, (0, 0.1, -0.1), (1.0, 0.98, 0.62), turf)
    c.cut(lambda p: p[:, 1], 0.01)
    c.disc(R, (-0.18, 0.42, 0.44), 0.4, 0.06, 0.03, clay("#d9cdb8"), rot=(82, 0, 0), k=0.02)
    m.solid(R, wood, cylinder(0.31, 0.03, 0.012, 30, "z").moved((-0.18, 0.42, 0.51), (-8, 0, 0)))
    for x in (-0.3, -0.18, -0.06):
        m.solid(R, clay("#7f4a2a"), block((0.006, 0.28, 0.006), 0.004).moved((x, 0.42, 0.54), (-8, 0, 0)))
    m.solid(R, GOLD, sphere(0.03, 10).moved((-0.02, 0.4, 0.56)))
    window(m, (0.48, 0.52, 0.36), 0.15, round_=True, turn_=24)
    c.limb(R, (0.3, 0.9, -0.15), (0.3, 1.2, -0.15), 0.08, 0.075, clay("#c97a5a"), k=0.02)
    for i in range(9):
        a = i * 2.4
        m.solid(R, clay(("#fff6f0", "#ffb84a", "#ff8fb0")[i % 3]), sphere(0.035, 7).moved(c.hit((math.sin(a) * 0.6, 3, math.cos(a) * 0.26 - 0.05), (0, -1, 0))[0]))
    for i in range(3):
        m.solid(R, clay("#c9bfae"), cylinder(0.13, 0.016, 0.012, 14).moved((-0.18 + i * 0.05, 0.015, 0.72 + i * 0.2), None, (1.2, 1, 0.8)))
    return m


def window(m: Model, at: Vec, r: float, round_: bool = False, turn_: float = 0, frame: Mat | None = None) -> None:
    """Glows warmly after dark."""
    lit = Mat("#ffe49a", rough=0.25, glow=0.45, fuzz=0)
    rim = frame or clay("#fff6df")
    way = turn((0, turn_, 0))
    parts = [(lit, cylinder(r, 0.012, 0.004, 24, "z") if round_ else block((r * 0.8, r, 0.012), 0.008)), (rim, ring(r, r * 0.14, 24, 8, "z") if round_ else join(*(block((r * 0.94, r * 0.11, 0.022), 0.012).moved((0, s * r, 0)) for s in (-1, 1)), *(block((r * 0.11, r, 0.022), 0.012).moved((s * r * 0.84, 0, 0)) for s in (-1, 1)))), (rim, block((r * 0.055, r * 0.95, 0.017), 0.008)), (rim, block((r * 0.8, r * 0.055, 0.017), 0.008))]
    for mat, solid in parts:
        m.solid(R, mat, solid.moved(at, way))


# --- sky -----------------------------------------------------------------------------------------


@toy
def cloud() -> Model:
    m, c = prop("cloud", 84, 1500, 0.04)
    white = Mat("#ffffff", rough=0.95, fuzz=1.0, glow=0.0)
    for x, y, z, r in ((0, 0.2, 0, 0.22), (-0.25, 0.13, 0, 0.16), (0.26, 0.14, 0, 0.17), (0.1, 0.32, 0, 0.17), (-0.12, 0.29, 0, 0.14), (0.44, 0.09, 0, 0.1), (-0.43, 0.08, 0, 0.1)):
        c.ball(R, (x, y, z), (r, r, r * 0.85), white)
    c.cut(lambda p: p[:, 1] - 0.03, 0.04)
    return m


@toy
def star_() -> Model:
    m, c = prop("star", 44, 260, 0.01)
    c.slab(R, (0, 0, 0), star(5, 0.1, 0.05), 0.02, Mat("#ffe89a", rough=0.4, glow=0.9, fuzz=0), puff=0.12)
    return m


@toy
def crescent() -> Model:
    m, c = prop("crescent", 80, 1300, 0.01)
    c.disc(R, (0, 0, 0), 0.34, 0.09, 0.08, Mat("#ffeeb0", rough=0.6, glow=0.7, fuzz=0.3), rot=(90, 0, 0))
    c.cut(lambda p: d_disc(p, (0.15, 0.08, 0), 0.28, 0.3, 0.01, (90, 0, 0)), 0.05)
    return m


@toy
def sundown() -> Model:
    m, c = prop("sundown", 60, 700, 0.02)
    c.ball(R, (0, 0, 0), (0.42, 0.42, 0.12), Mat("#ffd25a", rough=0.5, glow=0.85, fuzz=0.2))
    return m


@toy
def rainbow() -> Model:
    m = Model("rainbow", yaw=0)
    for i, hexed in enumerate(("#ee4a42", "#ff9430", "#ffd23f", "#5fbf5a", "#46a0ea", "#8f66d8")):
        r = 1.5 - i * 0.115
        m.solid(R, Mat(hexed, rough=0.55, fuzz=0.5, glow=0.0), rod([(math.cos(a) * r, math.sin(a) * r, 0) for a in np.linspace(math.pi, 0, 30)], 0.062, 12, 60))
    c = m.clay(k=0.05, detail=100, tris=2400)
    for s in (-1, 1):
        for x, y, r in ((0, 0.05, 0.27), (-0.26, 0.0, 0.2), (0.25, 0.02, 0.21), (0.05, 0.22, 0.18)):
            c.ball(R, (s * 1.2 + x, y, 0.04), r, Mat("#ffffff", rough=0.95, fuzz=1.0))
    return m


@toy
def sun_paper() -> Model:
    """A distant sun with stubby rays, for the back of a page."""
    m, c = prop("sun-paper", 76, 1500, 0.015)
    c.ball(R, (0, 0, 0), (0.2, 0.2, 0.09), Mat("#ffd23f", rough=0.5, glow=0.6, fuzz=0.3))
    for i in range(12):
        a = i * math.pi / 6
        c.limb(R, (math.sin(a) * 0.24, math.cos(a) * 0.24, 0), (math.sin(a) * 0.33, math.cos(a) * 0.33, 0), 0.034, 0.016, Mat("#ffb52e", rough=0.5, glow=0.55, fuzz=0.3), k=0.004)
    return m


# --- under the sea -------------------------------------------------------------------------------


@toy
def coral_branch() -> Model:
    m, c = prop("coral-branch", 84, 1700, 0.03)
    mat = clay("#ff7f8a")

    def grow(at: np.ndarray, a: float, b: float, length: float, r: float, depth: int) -> None:
        end = at + vec((math.sin(a) * math.cos(b), math.cos(a), math.sin(b) * 0.6)) * length
        c.limb(R, at, end, r, r * 0.8, mat)
        if depth:
            grow(end, a - 0.5, b + 0.5, length * 0.76, r * 0.78, depth - 1)
            grow(end, a + 0.55, b - 0.4, length * 0.72, r * 0.78, depth - 1)
        else:
            c.ball(R, end, r * 1.25, clay("#ffc2b0"), k=0.006)

    grow(vec((0, 0, 0)), 0.05, 0, 0.24, 0.062, 3)
    return m


@toy
def coral_tube() -> Model:
    m, c = prop("coral-tube", 80, 1700, 0.03)
    for i, (x, z, h, r) in enumerate(((0, 0, 0.52, 0.09), (0.17, 0.04, 0.36, 0.075), (-0.16, 0.05, 0.4, 0.08), (0.06, 0.16, 0.26, 0.07), (-0.08, 0.17, 0.2, 0.06))):
        mat = clay(("#b47af0", "#c896f6")[i % 2])
        c.limb(R, (x, 0, z), (x * 1.5, h, z * 1.3), r * 0.8, r, mat)
        c.cut(lambda p, x=x, z=z, h=h, r=r: d_ball(p, (x * 1.5, h + r * 0.6, z * 1.3), (r * 0.66, r * 1.1, r * 0.66)), 0.02)
        c.patch(lambda p, x=x, z=z, h=h, r=r: d_ball(p, (x * 1.5, h + r * 0.6, z * 1.3), (r * 0.8, r * 1.2, r * 0.8)), clay("#ffd3f2"))
    return m


@toy
def coral_fan() -> Model:
    m, c = prop("coral-fan", 84, 1500, 0.01, 0.12)
    c.limb(R, (0, 0, 0), (0, 0.14, 0), 0.05, 0.035, clay("#ff9a3e"))
    for i in range(9):
        a = math.radians(-64 + i * 16)
        c.tube(R, [(0, 0.1, 0), (math.sin(a) * 0.24, 0.12 + math.cos(a) * 0.26, 0.02 * (i % 2)), (math.sin(a) * 0.44, 0.14 + math.cos(a) * 0.46, 0)], [0.03, 0.05, 0.045], clay("#ffab4a" if i % 2 else "#ff9232"), 6)
    return m


@toy
def coral_arch() -> Model:
    m, c = prop("coral-arch", 96, 2200, 0.05)
    for i, a in enumerate(np.linspace(0, math.pi, 12)):
        c.ball(R, (math.cos(a) * 0.55, math.sin(a) * 0.62, 0), 0.2 - 0.03 * math.sin(a), clay(("#ff9a76", "#ffb08e", "#f5855f")[i % 3]))
    c.cut(lambda p: p[:, 1], 0.01)
    for i in range(8):
        a = 0.3 + i * 0.36
        c.limb(R, (math.cos(a) * 0.62, math.sin(a) * 0.7, 0.05), (math.cos(a) * 0.82, math.sin(a) * 0.9, 0.08), 0.045, 0.03, clay("#ff7f8a" if i % 2 else "#ffd25a"), k=0.012)
    return m


@toy
def seaweed() -> Model:
    m, c = prop("seaweed", 88, 1300, 0.012, 0.16)
    for i, (x, z, h) in enumerate(((0, 0, 1.0), (0.12, 0.04, 0.72), (-0.12, 0.03, 0.82))):
        w = 0.07 if i % 2 else -0.07
        c.tube(R, [(x, 0, z), (x + w, h * 0.25, z), (x - w, h * 0.5, z), (x + w, h * 0.75, z), (x, h, z)], [0.04, 0.06, 0.055, 0.045, 0.01], (LEAFY, DEEP, GRASS)[i], 14)
    return m


@toy
def shell() -> Model:
    m, c = prop("shell", 48, 520, 0.008)
    for i in range(7):
        a = math.radians((i - 3) * 22)
        c.limb(R, (0, 0.03, -0.07), (math.sin(a) * 0.12, 0.035, -0.05 + math.cos(a) * 0.14), 0.016, 0.028, clay("#ffd0b8" if i % 2 else "#ffb79a"))
    return m


@toy
def shipwreck() -> Model:
    m, c = prop("shipwreck", 116, 3400, 0.004)
    wood, dark = clay("#a9724a"), clay("#7f5236")
    tilt = turn((0, 24, 16))
    inv = lambda p: (p - vec((0, 0.2, 0))) @ tilt  # noqa: E731
    hull = lambda p: np.maximum(np.maximum(d_ball(inv(p), (0, 0.24, 0), (0.92, 0.46, 0.36)), inv(p)[:, 1] - 0.3 - 0.35 * np.abs(inv(p)[:, 0]) ** 2), -d_ball(inv(p), (0, 0.3, 0), (0.82, 0.38, 0.28)))  # noqa: E731
    c._add([(R, wood, hull)], None, (-1.1, -0.1, -0.8), (1.1, 1.1, 0.8))
    c.cut(lambda p: d_ball(inv(p), (0.25, 0.08, 0.36), (0.17, 0.12, 0.2)), 0.004)
    for y in (0.0, 0.1, 0.2):
        c.patch(lambda p, y=y: np.abs(inv(p)[:, 1] - y) - 0.009, dark)
    c.cut(lambda p: p[:, 1], 0.01)

    def at(x: float, y: float, z: float) -> np.ndarray:
        return tilt @ vec((x, y, z)) + vec((0, 0.2, 0))

    m.solid(R, dark, rod([at(0.1, 0.0, 0), at(0.1, 1.15, 0)], 0.035, 9, 2), rod([at(-0.4, 0.0, 0), at(-0.4, 0.75, 0)], 0.03, 9, 2), rod([at(0.1, 0.85, -0.3), at(0.1, 0.85, 0.32)], 0.022, 8, 2))
    for i in range(6):
        c.ball(R, at(-0.7 + i * 0.27, 0.02 + 0.03 * (i % 2), 0.3), 0.06, LEAFY if i % 2 else clay("#ff9a76"), k=0.01)
    return m


@toy
def sea_rock() -> Model:
    m = _stones("sea-rock", (clay("#4f62b0"), clay("#42549e"), clay("#6074c4")), [(0, 0.35, 0, 0.5), (0.45, 0.2, 0.05, 0.32), (-0.45, 0.22, 0.05, 0.34), (0.05, 0.85, -0.05, 0.38), (-0.1, 1.25, -0.08, 0.26), (0.3, 0.6, 0.05, 0.26)], 2200, 0.04)
    for i in range(9):
        a = i * 2.4
        m.solid(R, Mat(("#7fe8f0", "#c79aff", "#ff9ad0")[i % 3], rough=0.3, glow=0.8), sphere(0.036, 8).moved((math.sin(a) * 0.52, 0.15 + i * 0.11, 0.36 + 0.1 * math.cos(a) - i * 0.02)))
    return m


@toy
def wave() -> Model:
    m, c = prop("wave", 96, 1900, 0.04)
    sea, foam = Mat("#3fb4e0", rough=0.16, fuzz=0.0), Mat("#f2fcff", rough=0.5, fuzz=0.5)
    c.tube(R, [(-0.7, 0, 0), (-0.35, 0.14, 0), (0.0, 0.42, 0), (0.28, 0.58, 0), (0.48, 0.46, 0), (0.42, 0.3, 0)], [0.1, 0.17, 0.2, 0.16, 0.1, 0.05], sea, 18)
    c.ball(R, (-0.1, 0.02, 0), (0.7, 0.16, 0.24), sea)
    for i in range(9):
        t = i / 8
        c.ball(R, (0.02 + 0.52 * t, 0.62 + 0.13 * math.sin(t * 3.1) - 0.3 * t * t, 0.03), 0.075, foam, k=0.02)
    c.cut(lambda p: p[:, 1], 0.01)
    return m


@toy
def roots() -> Model:
    """A slice through the ground, with roots hanging down from the turf on top."""
    m, c = prop("roots", 110, 3000, 0.03)
    soil = Mat("#8f5f3e", rough=0.95, fuzz=0.6)
    c.box(R, (0, 0.42, 0), (1.15, 0.42, 0.16), 0.08, soil)
    c.box(R, (0, 0.86, 0), (1.19, 0.08, 0.2), 0.07, GRASS, k=0.02)
    for i in range(12):
        c.ball(R, (-1.1 + i * 0.2, 0.8, 0.15), (0.09, 0.075, 0.07), GRASS, k=0.03)
    white = clay("#f5e2c0")
    for x in (-0.75, -0.2, 0.35, 0.85):
        m.solid(R, white, rod([(x, 0.8, 0.17), (x + 0.03, 0.55, 0.19), (x - 0.02, 0.28, 0.18)], [0.026, 0.02, 0.006], 7, 8))
        for s in (-1, 1):
            m.solid(R, white, rod([(x + 0.02, 0.64, 0.18), (x + s * 0.12, 0.48, 0.19), (x + s * 0.2, 0.38, 0.18)], [0.016, 0.012, 0.004], 6, 6))
    for i in range(12):
        a = i * 0.618 % 1
        m.solid(R, (GREY, clay("#c9a27a"), PALE_GREY)[i % 3], sphere((0.055, 0.042, 0.035), 8).moved((-1.05 + a * 2.1, 0.12 + 0.5 * ((i * 5) % 12) / 12, 0.155), (0, 0, i * 40)))
    return m
