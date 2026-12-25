"""Houses, barns, bridges, rockets on their pads, and furniture."""
from kinds import *  # noqa: F403
from nature import *  # noqa: F403
from nature import _blossom, _shrub, _stones
from workshop import toy

LIME, WHITEWASH, CREAM = render("#e6dcc6"), render("#efe9dc"), render("#e4d2ac")
PAINTED, SASH = boards("#e8e2d4", rough=0.6), timber("#ece6d8", rough=0.5)
OAK, DARK_OAK, PINE_WOOD, OLD_WOOD = timber("#94683e"), timber("#5c3e26"), timber("#b88a58"), timber("#7c6c58", rough=0.85)
SLATE, CLAY_TILE, RED_TILE = Mat("#5c6470", rough=0.7, fuzz=0, stuff="shingle"), Mat("#a4583a", rough=0.85, fuzz=0, stuff="shingle"), Mat("#8c4030", rough=0.8, fuzz=0, stuff="shingle")
BRICK, ASHLAR = Mat("#a05a40", rough=0.92, fuzz=0, stuff="brick"), Mat("#b8a684", rough=0.92, fuzz=0, stuff="masonry")
THATCH = Mat("#a08450", rough=0.95, fuzz=0.2, stuff="thatch")
STRAW = Mat("#cda650", rough=0.95, fuzz=0.3, stuff="hay")
CONCRETE = render("#a8a49c")
TERRACOTTA = Mat("#b0623c", rough=0.85, fuzz=0, stuff="plaster")


def slabs(m: Model, mat: Mat, *boxes: tuple[Vec, Vec] | tuple[Vec, Vec, Vec], soft: float = 0.005) -> None:
    for box in boxes:
        m.solid(R, mat, block(box[1], soft).moved(box[0], box[2] if len(box) > 2 else None))


def gable(m: Model, c: Clay, at: Vec, half: Vec, rise: float, walls: Mat, roof: Mat, over: float = 0.06, thick: float = 0.022, side: bool = False) -> None:
    """A house: walls with a pitched roof. The ridge runs front to back, or from side to side."""
    x, y, z = at
    w, h, d = half
    a, b = (d, w) if side else (w, d)
    shape = np.array([(-a, -h), (a, -h), (a, h), (0, h + rise), (-a, h)], dtype=F)
    c.slab(R, (x, y, z), shape, b, walls, (0, 90, 0) if side else None, soft=0.006, k=0.002)
    slope = math.degrees(math.atan2(rise, a))
    long = math.hypot(rise, a) / 2 + over * 0.62
    for s in (-1, 1):
        out, up = s * (a / 2 + over * 0.3), y + h + rise / 2 - over * 0.3 * math.tan(math.radians(slope)) + thick * 0.8
        size, rot, mid = ((b + over, thick, long), (s * slope, 0, 0), (x, up, z + out)) if side else ((long, thick, b + over), (0, 0, -s * slope), (x + out, up, z))
        m.solid(R, roof, block(size, thick * 0.3).moved(mid, rot))
        for e in (-1, 1):  # Boards along the edge of the roof.
            edge = vec(mid) + turn(rot) @ (vec((e * (b + over), -thick * 0.6, 0)) if side else vec((0, -thick * 0.6, e * (b + over))))
            m.solid(R, SASH, block((0.008, thick * 1.3, long) if side else (long, thick * 1.3, 0.008), 0.003).moved(edge, rot))
    ridge = [(x - b - over, y + h + rise + thick * 1.5, z), (x + b + over, y + h + rise + thick * 1.5, z)] if side else [(x, y + h + rise + thick * 1.5, z - b - over), (x, y + h + rise + thick * 1.5, z + b + over)]
    m.solid(R, roof, rod(ridge, thick * 0.9, 8, 2))


def door(m: Model, at: Vec, half: tuple[float, float], mat: Mat, step: bool = True) -> None:
    x, y, z = at
    w, h = half
    slabs(m, SASH, ((x, y + h + 0.012, z + 0.004), (w + 0.024, 0.012, 0.018)), *(((x + s * (w + 0.012), y, z + 0.004), (0.012, h, 0.018)) for s in (-1, 1)), soft=0.003)
    slabs(m, mat, ((x, y, z), (w, h, 0.012)), soft=0.003)
    for px, py, pw, ph in ((-0.48, 0.42, 0.34, 0.36), (0.48, 0.42, 0.34, 0.36), (-0.48, -0.45, 0.34, 0.38), (0.48, -0.45, 0.34, 0.38)):
        slabs(m, mat, ((x + px * w, y + py * h, z + 0.012), (pw * w, ph * h, 0.004)), soft=0.003)
    m.solid(R, BRASS, sphere(0.0095, 10).moved((x + w * 0.78, y - h * 0.02, z + 0.024)))
    if step:
        slabs(m, ASHLAR, ((x, 0.012, z + 0.03), (w * 1.35, 0.014, 0.036)), soft=0.006)


def spire(c: Clay, at: Vec, half: float, rise: float, mat: Mat, round_: bool = False) -> None:
    """A steep roof that comes to a point."""
    x, y, z = at
    steep = rise / math.hypot(rise, half)
    wide = (lambda p: np.hypot(p[:, 0] - x, p[:, 2] - z)) if round_ else (lambda p: np.maximum(np.abs(p[:, 0] - x), np.abs(p[:, 2] - z)))
    c._add([(R, mat, lambda p: np.maximum((wide(p) - half * (1 - (p[:, 1] - y) / rise)) * steep, y - p[:, 1]))], None, (x - half, y, z - half), (x + half, y + rise, z + half))


def chimney(m: Model, at: Vec, high: float, wide: float = 0.045) -> None:
    x, y, z = at
    slabs(m, BRICK, ((x, y, z), (wide, high, wide)), ((x, y + high, z), (wide * 1.18, 0.012, wide * 1.18)), soft=0.003)
    m.solid(R, TERRACOTTA, lathe([(wide * 0.42, 0), (wide * 0.5, 0.05), (wide * 0.56, 0.055), (wide * 0.56, 0.068), (wide * 0.4, 0.068), (wide * 0.38, 0.02), (0, 0.02)], 16, 40).moved((x, y + high + 0.01, z)))


def flowerbox(m: Model, at: Vec, wide: float, seed: int) -> None:
    x, y, z = at
    slabs(m, OAK, ((x, y, z), (wide, 0.016, 0.02)), soft=0.003)
    r = np.random.default_rng(seed)
    p = np.stack([r.uniform(-wide, wide, 34), np.full(34, 0.014), r.uniform(-0.014, 0.02, 34)], axis=1) + vec(at)
    way = unit(r.normal(0, 0.6, (34, 3)) + vec((0, 0.8, 0.5)))
    m.solid(R, SUMMER, leaves(p.astype(F), way, 0.034, seed, "oval", way, 0.6))
    for i in range(7):
        q = vec((x + r.uniform(-wide, wide), y + 0.036 + 0.016 * r.random(), z + r.uniform(-0.005, 0.026)))
        bloom(m, q, (r.normal(0, 0.3), 0.8, 0.7), 5, 0.0135, 1.4, 0.2, petal(("#d8506a", "#f0ece4", "#e0a040")[i % 3]), seed + i)


# --- the farm ------------------------------------------------------------------------------------


@toy
def barn() -> Model:
    m, c = prop("barn", 150, 3600, 0.002)
    red = boards("#7c2a20", rough=0.85)
    w, h = 0.62, 0.42
    shape = np.array([(-w, 0), (w, 0), (w, h * 1.45), (w * 0.62, h * 2.25), (0, h * 2.65), (-w * 0.62, h * 2.25), (-w, h * 1.45)], dtype=F)
    c.slab(R, (0, 0, 0), shape, 0.5, red, soft=0.008)
    tin = Mat("#6c7078", rough=0.55, metal=0.4, fuzz=0, stuff="shingle")
    for x0, y0, x1, y1 in ((w, h * 1.45, w * 0.62, h * 2.25), (w * 0.62, h * 2.25, 0, h * 2.65)):
        for s in (-1, 1):
            a = math.degrees(math.atan2(y1 - y0, x1 - x0))
            m.solid(R, tin, block((math.hypot(x1 - x0, y1 - y0) / 2 + 0.03, 0.014, 0.57), 0.005).moved((s * (x0 + x1) / 2, (y0 + y1) / 2 + 0.02, 0), (0, 0, s * a)))
            m.solid(R, SASH, block((math.hypot(x1 - x0, y1 - y0) / 2 + 0.03, 0.022, 0.01), 0.003).moved((s * (x0 + x1) / 2, (y0 + y1) / 2 + 0.012, 0.565), (0, 0, s * a)))
    slabs(m, ASHLAR, ((0, 0.02, 0), (w + 0.015, 0.035, 0.515)))
    dark = boards("#6c241c", rough=0.85)
    for s in (-1, 1):
        slabs(m, dark, ((s * 0.148, 0.3, 0.512), (0.142, 0.27, 0.01)))
        for t in (-1, 1):
            slabs(m, SASH, ((s * 0.148, 0.3, 0.526), (0.285, 0.014, 0.006), (0, 0, t * 63.5)), soft=0.003)
        slabs(m, SASH, ((s * 0.148, 0.565, 0.526), (0.145, 0.016, 0.007)), ((s * 0.148, 0.045, 0.526), (0.145, 0.016, 0.007)), ((s * 0.284, 0.3, 0.526), (0.014, 0.27, 0.007)), ((s * 0.012, 0.3, 0.526), (0.011, 0.27, 0.007)), ((s * 0.612, 0.32, 0.505), (0.016, 0.29, 0.01)), soft=0.003)
        slabs(m, IRON, ((s * 0.148, 0.6, 0.53), (0.012, 0.03, 0.006)))
    slabs(m, IRON, ((0, 0.625, 0.524), (0.4, 0.008, 0.008)))
    slabs(m, SASH, ((0, 0.84, 0.508), (0.13, 0.11, 0.01)))
    slabs(m, Mat("#1c1410", rough=0.9, fuzz=0), ((0, 0.84, 0.514), (0.11, 0.09, 0.008)))
    r = np.random.default_rng(3)
    at = np.stack([r.uniform(-0.1, 0.1, 60), r.uniform(0.75, 0.82, 60), r.uniform(0.515, 0.54, 60)], axis=1).astype(F)
    m.solid(R, STRAW, blades(at, r.uniform(0.03, 0.08, 60), 0.003, 1.3, 2, 3))
    for i, x in enumerate((-0.3, 0.32)):
        window(m, (x, 0.75, 0.505), 0.05)
    return m


@toy
def silo() -> Model:
    m = Model("silo", yaw=0)
    m.solid(R, steel("#9ca2a8", 0.42), lathe([(0, 0), (0.25, 0), (0.25, 1.2), (0.24, 1.24), (0.18, 1.38), (0.08, 1.47), (0, 1.49)], 48, 46))
    for i in range(33):  # Corrugated iron, hoop above hoop.
        m.solid(R, steel("#a4aab0", 0.4), ring(0.2495, 0.0065, 40, 6).moved((0, 0.03 + i * 0.036, 0)))
    for i in range(22):
        m.solid(R, IRON, rod([(0.03, 0.06 + i * 0.054, 0.264), (-0.03, 0.06 + i * 0.054, 0.264)], 0.0035, 5, 1))
    for s in (-1, 1):
        m.solid(R, IRON, rod([(s * 0.032, 0.02, 0.264), (s * 0.032, 1.26, 0.264)], 0.005, 6, 1))
    m.solid(R, CONCRETE, cylinder(0.265, 0.025, 0.006, 36).moved((0, 0.02, 0)))
    return m


@toy
def coop() -> Model:
    m, c = prop("coop", 120, 2600, 0.002)
    gable(m, c, (0, 0.72, 0), (0.42, 0.24, 0.36), 0.32, boards("#a87c4c"), RED_TILE)
    for sx in (-1, 1):
        for z in (-0.28, 0.3):
            slabs(m, OLD_WOOD, ((sx * 0.36, 0.24, z), (0.022, 0.25, 0.022)))
        slabs(m, SASH, ((sx * 0.412, 0.72, 0.364), (0.014, 0.245, 0.008)))
    m.solid(R, Mat("#1c140e", rough=0.95, fuzz=0), cylinder(0.125, 0.008, 0.003, 30, "z").moved((0, 0.7, 0.36)))
    m.solid(R, SASH, ring(0.13, 0.012, 34, 7, "z").moved((0, 0.7, 0.366)))
    slabs(m, OLD_WOOD, ((0, 0.27, 0.62), (0.1, 0.009, 0.36), (42, 0, 0)))
    for i in range(9):
        slabs(m, OAK, ((0, 0.052 + i * 0.056, 0.865 - i * 0.0615), (0.1, 0.007, 0.007), (42, 0, 0)), soft=0.002)
    window(m, (0.27, 0.78, 0.365), 0.06)
    r = np.random.default_rng(5)
    at = np.stack([r.uniform(-0.1, 0.1, 50), r.uniform(0.575, 0.6, 50), r.uniform(0.33, 0.4, 50)], axis=1).astype(F)
    m.solid(R, STRAW, blades(at, r.uniform(0.02, 0.06, 50), 0.003, 1.4, 1, 3))
    return m


@toy
def windmill() -> Model:
    m, c = prop("windmill", 130, 3200, 0.006)
    c.limb(R, (0, 0.05, 0), (0, 1.15, 0), 0.4, 0.25, WHITEWASH)
    c.weather(0.006, 7, 2)
    c.cut(lambda p: p[:, 1], 0.004)
    c.patch(lambda p: p[:, 1] - 0.1 - 0.02 * noise(p, 9, 3), ASHLAR)
    cap = m.clay(k=0.004, detail=80, tris=900)
    spire(cap, (0, 1.2, 0), 0.31, 0.33, boards("#5c4a38"), round_=True)
    m.solid(R, OAK, cylinder(0.31, 0.012, 0.004, 32).moved((0, 1.2, 0)))
    door(m, (0, 0.2, 0.388), (0.085, 0.17), boards("#3c5c6c"))
    window(m, (0, 0.68, 0.31), 0.07)
    window(m, (0.16, 0.95, 0.225), 0.05, turn_=34)
    m.solid(R, IRON, cylinder(0.04, 0.1, 0.01, 18, "z").moved((0, 1.12, 0.32)))
    return m


@toy
def windmill_sails() -> Model:
    m = Model("windmill-sails", yaw=0)
    sail = fabric("#dccfb0")
    for i in range(4):
        way = turn((0, 0, i * 90 + 20))
        put = lambda x, y, z, way=way: way @ vec((x, y, z))  # noqa: E731
        m.solid(R, DARK_OAK, block((0.013, 0.4, 0.011), 0.003).moved(put(0, 0.42, 0), way))
        for x in (0.05, 0.1, 0.152):
            m.solid(R, OLD_WOOD, block((0.004, 0.31, 0.004), 0.001).moved(put(x, 0.5, 0.004), way))
        for y in np.linspace(0.2, 0.8, 12):
            m.solid(R, OLD_WOOD, block((0.078, 0.004, 0.005), 0.001).moved(put(0.076, y, 0.004), way))
        g = np.linspace(0, 1, 9)
        x, y = np.meshgrid(0.02 + 0.13 * np.linspace(0, 1, 5), 0.2 + 0.6 * g, indexing="ij")
        z = 0.012 + 0.012 * np.sin(np.linspace(0, 1, 5) * np.pi)[:, None] * np.sin(g * 3.1 * 3)[None] ** 2
        v = np.stack([x, y, z], axis=-1).reshape(-1, 3) @ way.T
        f = [(a * 9 + b, (a + 1) * 9 + b, a * 9 + b + 1) for a in range(4) for b in range(8)] + [(a * 9 + b + 1, (a + 1) * 9 + b, (a + 1) * 9 + b + 1) for a in range(4) for b in range(8)]
        m.solid(R, sail, Solid(v.astype(F), np.tile(vec((0, 0, 1)), (45, 1)), np.asarray(f)))
    m.solid(R, IRON, sphere(0.045, 16), cylinder(0.07, 0.014, 0.004, 24, "z"))
    m.traits["turns"] = "z"
    return m


@toy
def fence() -> Model:
    m = Model("fence", yaw=0)
    c = m.clay(k=0.004, detail=110, tris=1500)
    grey = Mat("#8c7c66", rough=0.9, fuzz=0, stuff="wood")
    lying = Mat("#94846c", rough=0.9, fuzz=0, stuff="wood", along="x")
    for x in (-0.42, 0.42):
        c.box(R, (x, 0.2, 0), (0.036, 0.22, 0.034), 0.008, grey, (0, 6 * x, 2 * x))
    for y, tilt in ((0.13, 1.6), (0.245, -1.1), (0.34, 0.7)):
        c.box(R, (0, y, 0.03), (0.49, 0.026, 0.012), 0.005, lying, (0, 0, tilt))
    c.weather(0.005, 14, 3, 3, True)
    for x in (-0.42, 0.42):
        for y in (0.13, 0.245, 0.34):
            m.solid(R, IRON, sphere((0.005, 0.005, 0.003), 7).moved((x, y, 0.044)))
    return m


@toy
def fence_picket() -> Model:
    m = Model("fence-picket", yaw=0)
    c = m.clay(k=0.002, detail=120, tris=2400)
    white = Mat("#e6e0d2", rough=0.7, fuzz=0, stuff="wood")
    for i in range(8):
        x = -0.41 + i * 0.117
        lift = 0.004 * math.sin(i * 5.1)
        c.slab(R, (x, lift, 0), np.array([(-0.034, 0), (0.034, 0), (0.034, 0.32), (0, 0.375), (-0.034, 0.32)], dtype=F), 0.009, white, (0, 0, 0.8 * math.sin(i * 3.3)), soft=0.003)
    for y in (0.1, 0.25):
        c.box(R, (0, y, -0.019), (0.46, 0.018, 0.01), 0.003, Mat("#dcd6c8", rough=0.7, fuzz=0, stuff="wood", along="x"))
    return m


@toy
def haybale() -> Model:
    m, c = prop("haybale", 90, 1600, 0.01)
    c.disc(R, (0, 0.2, 0), 0.195, 0.17, 0.02, STRAW, rot=(90, 0, 0))
    c.weather(0.012, 14, 2, 3)
    c.cut(lambda p: p[:, 1], 0.01)
    for s in (-1, 1):  # Rolled up like a rug.
        a = np.linspace(0, 6 * math.pi, 90)
        q = 0.012 + 0.0088 * a
        m.solid(R, Mat("#b08c3c", rough=0.95, fuzz=0, stuff="hay"), rod([(math.cos(t) * u, 0.2 + math.sin(t) * u, s * 0.168) for t, u in zip(a, q)], 0.0055, 5, 89, smooth=False))
    r = np.random.default_rng(3)
    n = 420
    a, z = r.uniform(0, 6.28, n), r.uniform(-0.17, 0.17, n)
    out = np.stack([np.cos(a), np.sin(a), np.zeros(n)], axis=1)
    at = out * 0.19 + np.stack([np.zeros(n), np.full(n, 0.2), z], axis=1)
    way = unit(np.cross(out, vec((0, 0, 1))) + out * 0.3 + r.normal(0, 0.3, (n, 3)))
    for i, hexed in enumerate(("#d8b464", "#b89444")):
        m.solid(R, Mat(hexed, rough=0.8, fuzz=0, stuff="leaf"), leaves(at[i::2].astype(F), way[i::2], 0.075, i, "needle", out[i::2], 0.7, wide=1.6))
    for z in (-0.08, 0.08):
        m.solid(R, Mat("#5c7c8c", rough=0.6, fuzz=0), ring(0.203, 0.0022, 40, 5, "z").moved((0, 0.2, z)))
    return m


@toy
def bunting() -> Model:
    m = Model("bunting", yaw=0)
    line = lambda x: 0.26 * x * x  # noqa: E731
    m.solid(R, Mat("#cfc4ac", rough=0.9, stuff="thatch", along="x"), rod([(x, line(x), 0) for x in np.linspace(-1, 1, 13)], 0.0045, 6, 40))
    for i in range(11):  # Printed cotton, each flag with a curl of its own.
        x = -0.9 + i * 0.18
        w, h = 0.072, 0.17
        u, t = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, 7), indexing="ij")
        px, py = u * w * (1 - t), -t * h
        pz = 0.014 * np.sin(u * 2.2 + i) * t + 0.022 * t * t * math.sin(i * 1.7)
        a = math.atan(0.52 * x)
        v = np.stack([x + px * math.cos(a) - py * math.sin(a), line(x) + px * math.sin(a) + py * math.cos(a), pz], axis=-1).reshape(-1, 3)
        f = [(p * 7 + q, (p + 1) * 7 + q, p * 7 + q + 1) for p in range(6) for q in range(6)] + [(p * 7 + q + 1, (p + 1) * 7 + q, (p + 1) * 7 + q + 1) for p in range(6) for q in range(6)]
        n = np.stack([-0.3 * np.cos(u * 2.2 + i) * t, np.zeros_like(u), np.ones_like(u)], axis=-1).reshape(-1, 3)
        m.solid(R, fabric(("#a8362c", "#d8a03c", "#3c6888", "#4c7c50", "#c47888")[i % 5]), Solid(v.astype(F), unit(n).astype(F), np.asarray(f)))
    m.traits["sways"] = 0.05
    return m


# --- the town ------------------------------------------------------------------------------------


def _townhouse(name: str, wall: Mat, roof: Mat, doors: str, w: float, h: float, shop: str | None = None, side: bool = False) -> Model:
    m, c = prop(name, 120, 1700, 0.002)
    gable(m, c, (0, h / 2, 0), (w, h / 2, 0.26), 0.26 if not side else 0.2, wall, roof, side=side)
    chimney(m, (w * 0.55, h + 0.22, -0.08), 0.14)
    slabs(m, ASHLAR, ((0, 0.03, 0), (w + 0.008, 0.03, 0.268)))
    for s in (-1, 1):  # Dressed corners.
        for i in range(int(h / 0.1)):
            slabs(m, LIME, ((s * (w - 0.018 - 0.008 * (i % 2)), 0.1 + i * 0.1, 0.262), (0.024 + 0.008 * (i % 2), 0.042, 0.007)), soft=0.003)
    paint_ = paintwork(doors, 0.4)
    for y in np.arange(0.62 if shop else 0.24, h - 0.02, 0.36):
        for s in (-1, 1):
            if y < 0.3 and s < 0:
                continue
            window(m, (s * w * 0.48, y, 0.262), 0.08)
            slabs(m, LIME, ((s * w * 0.48, y - 0.09, 0.275), (0.08, 0.008, 0.02)), ((s * w * 0.48, y + 0.092, 0.268), (0.082, 0.012, 0.01)), soft=0.003)
            for e in (-1, 1):
                slabs(m, Mat(doors, rough=0.5, fuzz=0, stuff="planks"), ((s * w * 0.48 + e * 0.088, y, 0.268), (0.022, 0.078, 0.005)), soft=0.002)
    if shop:
        slabs(m, paint_, ((0, 0.42, 0.268), (w * 0.95, 0.03, 0.014)))
        door(m, (-w * 0.55, 0.19, 0.262), (0.07, 0.16), paint_)
        slabs(m, paint_, ((w * 0.28, 0.2, 0.262), (w * 0.58, 0.14, 0.01)))
        slabs(m, PANE, ((w * 0.28, 0.215, 0.27), (w * 0.53, 0.11, 0.008)))
        n = 14
        for i in range(n):  # A striped canvas awning.
            x = -w * 0.86 + (i + 0.5) * w * 1.72 / n
            cloth_ = fabric(shop) if i % 2 else fabric("#e8dfcc")
            m.solid(R, cloth_, block((w * 0.86 / n, 0.003, 0.1), 0.001).moved((x, 0.392, 0.35), (28, 0, 0)))
            m.solid(R, cloth_, block((w * 0.86 / n, 0.018, 0.0025), 0.001).moved((x, 0.328, 0.438)))
    else:
        door(m, (-w * 0.48, 0.2, 0.262), (0.075, 0.165), paint_)
        if side:
            flowerbox(m, (w * 0.48, 0.145, 0.292), 0.07, len(name))
    m.solid(R, IRON, rod([(-w - 0.012, h - 0.01, 0.27), (-w - 0.012, 0.02, 0.27)], 0.008, 7, 1))
    return m


@toy
def house_red() -> Model:
    return _townhouse("house-red", BRICK, SLATE, "#2c4c44", 0.34, 1.12)


@toy
def house_blue() -> Model:
    return _townhouse("house-blue", render("#8ca8b4"), SLATE, "#7c3428", 0.32, 1.3, shop="#a43c30")


@toy
def house_yellow() -> Model:
    return _townhouse("house-yellow", render("#d8b878"), CLAY_TILE, "#34506c", 0.38, 0.98, side=True)


@toy
def house_green() -> Model:
    return _townhouse("house-green", render("#a4ae8c"), CLAY_TILE, "#7c2c38", 0.33, 1.2, shop="#3c6c48")


@toy
def house_pink() -> Model:
    return _townhouse("house-pink", render("#cc9c90"), SLATE, "#3c4c64", 0.35, 1.06, side=True)


@toy
def clock_tower() -> Model:
    m, c = prop("clock-tower", 140, 2600, 0.002)
    c.box(R, (0, 0.75, 0), (0.21, 0.76, 0.21), 0.006, ASHLAR)
    spire(c, (0, 1.53, 0), 0.24, 0.62, SLATE)
    slabs(m, LIME, ((0, 1.5, 0), (0.25, 0.026, 0.25)), ((0, 1.03, 0), (0.222, 0.012, 0.222)), ((0, 0.5, 0), (0.222, 0.012, 0.222)), ((0, 0.03, 0), (0.23, 0.035, 0.23)))
    for s in (-1, 1):
        slabs(m, LIME, ((s * 0.2, 0.76, 0.205), (0.022, 0.74, 0.012)))
    m.solid(R, Mat("#e8e2d0", rough=0.4, fuzz=0), cylinder(0.145, 0.012, 0.004, 40, "z").moved((0, 1.24, 0.21)))
    m.solid(R, BRASS, ring(0.15, 0.011, 44, 8, "z").moved((0, 1.24, 0.222)))
    ink = Mat("#1c1c20", rough=0.4, fuzz=0)
    for i in range(12):
        a = i * math.pi / 6
        slabs(m, ink, ((math.sin(a) * 0.122, 1.24 + math.cos(a) * 0.122, 0.224), (0.003 + 0.002 * (i % 3 == 0), 0.013, 0.002), (0, 0, -math.degrees(a))), soft=0.0006)
    slabs(m, ink, ((0.0, 1.29, 0.227), (0.004, 0.056, 0.002)), ((0.034, 1.232, 0.228), (0.04, 0.005, 0.002), (0, 0, -12)), soft=0.001)
    m.solid(R, BRASS, sphere(0.01, 10).moved((0, 1.24, 0.229)))
    door(m, (0, 0.2, 0.212), (0.08, 0.17), boards("#4c3420"))
    window(m, (0, 0.76, 0.212), 0.09)
    m.solid(R, GOLD, sphere(0.022, 14).moved((0, 2.16, 0)), rod([(0, 2.14, 0), (0, 2.26, 0)], 0.005, 7, 1))
    return m


@toy
def lamppost() -> Model:
    m = Model("lamppost", yaw=0)
    iron = Mat("#24302c", rough=0.42, metal=0.3, fuzz=0, stuff="metal")
    m.solid(R, iron, lathe([(0, 0), (0.07, 0), (0.07, 0.018), (0.056, 0.03), (0.05, 0.09), (0.036, 0.105), (0.03, 0.15), (0.02, 0.165), (0.0165, 0.4), (0.021, 0.41), (0.021, 0.425), (0.0155, 0.435), (0.0135, 0.77), (0.022, 0.785), (0.02, 0.8), (0.045, 0.815), (0.047, 0.825), (0, 0.825)], 24, 30))
    m.solid(R, iron, lathe([(0.0, 0.982), (0.092, 0.982), (0.096, 0.992), (0.04, 1.045), (0.03, 1.06), (0.012, 1.072), (0.014, 1.088), (0, 1.1)], 24, 34))
    for s in (-1, 1):
        m.solid(R, iron, rod([(s * 0.012, 0.74, 0), (s * 0.075, 0.745, 0)], 0.0055, 7, 2), sphere(0.0085, 8).moved((s * 0.079, 0.745, 0)))
    for i in range(6):
        a = i * math.pi / 3
        m.solid(R, iron, rod([(math.sin(a) * 0.044, 0.82, math.cos(a) * 0.044), (math.sin(a) * 0.08, 0.985, math.cos(a) * 0.08)], 0.0035, 5, 1))
    m.solid(R, LAMP, lathe([(0.041, 0.825), (0.076, 0.98), (0, 0.981)], 6, 10))
    return m


@toy
def viaduct() -> Model:
    m, c = prop("viaduct", 170, 5200, 0.002)
    c.box(R, (0, 0.72, 0), (2.75, 0.72, 0.2), 0.01, ASHLAR)
    for i in range(5):
        x = -2.2 + i * 1.1
        c.cut(lambda p, x=x: np.minimum(d_limb(p * vec((1, 1, 0)), (x, 0.0, 0), (x, 0.72, 0), 0.42, 0.42), 1), 0.002)
        for a in np.linspace(0, math.pi, 19):
            slabs(m, LIME, ((x + math.cos(a) * 0.455, 0.72 + math.sin(a) * 0.455, 0.2), (0.035, 0.034, 0.012), (0, 0, math.degrees(a))), soft=0.005)
        slabs(m, LIME, ((x + 0.55, 0.72, 0), (0.15, 0.022, 0.225)), soft=0.008)
    slabs(m, LIME, ((-2.75, 0.72, 0), (0.13, 0.022, 0.225)), ((0, 1.43, 0), (2.8, 0.028, 0.25)), soft=0.008)
    for x in np.linspace(-2.72, 2.72, 60):
        slabs(m, OLD_WOOD, ((x, 1.468, 0), (0.018, 0.012, 0.16)), soft=0.003)
    for z in (-0.11, 0.11):
        slabs(m, steel("#8c8078", 0.35), ((0, 1.494, z), (2.75, 0.013, 0.008)), ((0, 1.483, z), (2.75, 0.003, 0.018)), soft=0.002)
    r = np.random.default_rng(6)
    for i in range(18):
        x = r.uniform(-2.7, 2.7)
        m.solid(R, leafy(("#5c7a34", "#70883e")[i % 2]), blades(scatter(7, 0.03, 0.02, i) + vec((x, 1.44, 0.22)), r.uniform(0.04, 0.1, 7), 0.004, 0.9, i, 3))
    return m


@toy
def crane() -> Model:
    m = Model("crane", yaw=0)
    y = paintwork("#d89c1c", 0.4)

    def truss(a: Vec, b: Vec, wide: float, count: int) -> None:
        a, b = vec(a), vec(b)
        up = abs(b[1] - a[1]) > abs(b[0] - a[0])
        ex, ez = (vec((wide, 0, 0)) if up else vec((0, wide, 0))), vec((0, 0, wide))
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.solid(R, y, rod([a + ex * sx + ez * sz, b + ex * sx + ez * sz], 0.0095, 6, 1))
        for i in range(count):
            p, q = a + (b - a) * i / count, a + (b - a) * (i + 1) / count
            f = 1 if i % 2 else -1
            m.solid(R, y, rod([p + ex * f + ez, q - ex * f + ez], 0.0055, 5, 1), rod([p - ex * f - ez, q + ex * f - ez], 0.0055, 5, 1), rod([p + ex + ez * f, q + ex - ez * f], 0.0055, 5, 1), rod([p - ex - ez * f, q - ex + ez * f], 0.0055, 5, 1), rod([p + ex + ez, p - ex + ez], 0.0055, 5, 1))

    truss((0, 0.06, 0), (0, 1.9, 0), 0.07, 18)
    truss((-0.45, 1.95, 0), (1.25, 1.95, 0), 0.048, 20)
    slabs(m, CONCRETE, ((0, 0.03, 0), (0.2, 0.04, 0.2)), *(((-0.42 + 0.075 * i, 1.85, 0), (0.034, 0.1, 0.085)) for i in range(-1, 2)))
    slabs(m, y, ((0.06, 1.76, 0.12), (0.085, 0.09, 0.07)))
    slabs(m, GLASS, ((0.072, 1.775, 0.192), (0.062, 0.06, 0.004)), ((0.146, 1.775, 0.12), (0.004, 0.06, 0.055)))
    m.solid(R, y, rod([(-0.05, 2.0, 0), (0, 2.28, 0)], 0.01, 6, 1), rod([(0.05, 2.0, 0), (0, 2.28, 0)], 0.01, 6, 1))
    cable = steel("#5c5c60", 0.4)
    m.solid(R, cable, rod([(0, 2.27, 0), (1.2, 2.0, 0)], 0.0035, 5, 1), rod([(0, 2.27, 0), (0.6, 2.0, 0)], 0.0035, 5, 1), rod([(0, 2.27, 0), (-0.42, 2.0, 0)], 0.0035, 5, 1), rod([(0.94, 1.9, 0), (0.945, 1.2, 0)], 0.003, 5, 1), rod([(0.96, 1.9, 0), (0.955, 1.2, 0)], 0.003, 5, 1))
    slabs(m, y, ((0.95, 1.19, 0), (0.026, 0.034, 0.014)), ((0.95, 1.885, 0), (0.05, 0.014, 0.04)))
    m.solid(R, IRON, rod([(0.95, 1.16, 0), (0.95, 1.12, 0), (0.99, 1.075, 0), (0.955, 1.035, 0), (0.925, 1.06, 0)], [0.009, 0.01, 0.012, 0.01, 0.005], 9, 14))
    return m


@toy
def brickwork() -> Model:
    """A house that is only half built."""
    m, c = prop("brickwork", 140, 3600, 0.002)
    c.box(R, (0, 0.6, 0), (0.7, 0.6, 0.3), 0.004, BRICK)
    for x, y, w, h in ((-0.36, 0.4, 0.13, 0.17), (0.32, 0.33, 0.13, 0.34), (0.36, 0.92, 0.12, 0.14), (-0.1, 0.88, 0.1, 0.14)):
        c.cut(lambda p, x=x, y=y, w=w, h=h: d_box(p, (x, y, 0.2), (w, h, 0.4), 0.002), 0.002)
        slabs(m, CONCRETE, ((x, y + h + 0.018, 0.298), (w + 0.04, 0.02, 0.012)))
    r = np.random.default_rng(3)
    for i in range(23):  # The top course steps up and down where the bricklayer has got to.
        x = -0.68 + i * 0.062
        low = 1.2 - 0.0312 * (2 + 3 * abs(math.sin(i * 0.55)) + r.integers(0, 2))
        c.cut(lambda p, x=x, low=low: np.maximum(np.abs(p[:, 0] - x) - 0.0312, low - p[:, 1]), 0.001)
    pole = steel("#9c9c98", 0.45)
    for s in (-1, 0, 1):
        for z in (0.36, 0.52):
            m.solid(R, pole, rod([(s * 0.75, 0, z), (s * 0.75, 1.3, z)], 0.0105, 9, 1))
        for y in (0.6, 1.1):
            m.solid(R, pole, rod([(s * 0.75, y, 0.3), (s * 0.75, y, 0.56)], 0.0095, 8, 1))
    for y in (0.6, 0.8, 1.1, 1.28):
        m.solid(R, pole, rod([(-0.86, y, 0.52), (0.86, y, 0.52)], 0.0095, 8, 1))
    m.solid(R, pole, rod([(-0.75, 0.04, 0.53), (0, 1.1, 0.53)], 0.0085, 8, 1))
    for y in (0.62, 1.12):
        for i in range(4):
            slabs(m, Mat("#a88a60", rough=0.85, fuzz=0, stuff="wood", along="x"), ((0.01 * (i % 2), y, 0.375 + i * 0.042), (0.86, 0.008, 0.019)), soft=0.002)
    for i in range(14):
        slabs(m, BRICK, ((0.5 + 0.03 * (i % 3), 1.14 + 0.022 * (i // 3), 0.4 + 0.026 * (i % 3)), (0.028, 0.01, 0.012), (0, 7 * (i % 4), 0)), soft=0.002)
    return m


@toy
def cone() -> Model:
    m = Model("cone", yaw=0)
    o = Mat("#d85418", rough=0.5, fuzz=0, stuff="leather")
    m.solid(R, RUBBER, block((0.108, 0.009, 0.108), 0.005).moved((0, 0.009, 0)))
    m.solid(R, o, lathe([(0.084, 0.018), (0.076, 0.026), (0.02, 0.272), (0.016, 0.278), (0.011, 0.278), (0.011, 0.24), (0, 0.24)], 36, 40))
    for lo, hi in ((0.12, 0.165), (0.195, 0.22)):
        wide = lambda y: 0.0768 - (y - 0.026) * 0.2276  # noqa: E731
        m.solid(R, Mat("#e8e8e4", rough=0.3, fuzz=0), lathe([(wide(lo), lo), (wide(hi), hi)], 36, 40))
    return m


@toy
def sandpile() -> Model:
    m, c = prop("sandpile", 110, 3200, 0.12)
    grit = Mat("#c8a468", rough=0.95, fuzz=0, stuff="sand")
    c.limb(R, (0, 0, 0), (0, 0.4, 0), 0.5, 0.02, grit)
    c.limb(R, (0.42, 0, 0.08), (0.4, 0.2, 0.06), 0.3, 0.02, grit)
    c.weather(0.03, 4, 3, 4)
    c.cut(lambda p: p[:, 1], 0.004)
    m.solid(R, OAK, rod([(0.12, 0.3, 0.16), (0.34, 0.72, 0.3)], 0.012, 8, 1))
    slabs(m, IRON, ((0.075, 0.215, 0.13), (0.05, 0.075, 0.004), (26, 0, -26)))
    return m


def _tower(name: str, wall: Mat, trim: Mat, w: float, h: float) -> Model:
    m, c = prop(name, 110, 700, 0.002)
    c.box(R, (0, h / 2, 0), (w, h / 2, 0.24), 0.006, wall)
    slabs(m, trim, ((0, h, 0), (w + 0.02, 0.022, 0.26)), ((0, 0.12, 0.002), (w + 0.008, 0.014, 0.245)))
    slabs(m, CONCRETE, ((w * 0.3, h + 0.08, 0), (0.09, 0.07, 0.09)), ((-w * 0.45, h + 0.05, 0.06), (0.05, 0.035, 0.05)))
    m.solid(R, IRON, rod([(-w * 0.1, h, -0.05), (-w * 0.1, h + 0.24, -0.05)], 0.005, 6, 1))
    r = np.random.default_rng(int(h * 100))
    for i, y in enumerate(np.arange(0.24, h - 0.06, 0.155)):
        for x in np.linspace(-w * 0.7, w * 0.7, 4):
            slabs(m, SASH, ((x, y, 0.241), (w * 0.165, 0.052, 0.006)), soft=0.002)
            slabs(m, PANE if r.random() < 0.72 else GLASS, ((x, y, 0.245), (w * 0.14, 0.045, 0.005)), soft=0.001)
            slabs(m, SASH, ((x, y, 0.25), (0.0025, 0.045, 0.002)), soft=0.0005)
        for s in (-1, 1):
            for z in (-0.13, 0, 0.13):
                slabs(m, GLASS, ((s * (w + 0.0005), y, z), (0.004, 0.045, 0.034)), soft=0.001)
    return m


@toy
def tower_blue() -> Model:
    return _tower("tower-blue", render("#8898a4"), CONCRETE, 0.27, 1.75)


@toy
def tower_coral() -> Model:
    return _tower("tower-coral", BRICK, LIME, 0.25, 1.45)


@toy
def tower_yellow() -> Model:
    return _tower("tower-yellow", render("#c4ac80"), LIME, 0.29, 1.95)


@toy
def fire_station() -> Model:
    m, c = prop("fire-station", 150, 3600, 0.002)
    c.box(R, (0, 0.42, 0), (0.85, 0.42, 0.36), 0.006, BRICK)
    c.box(R, (0.72, 0.85, 0.02), (0.21, 0.86, 0.25), 0.006, BRICK)
    spire(c, (0.72, 1.72, 0.02), 0.26, 0.38, SLATE)
    slabs(m, LIME, ((0, 0.86, 0), (0.88, 0.028, 0.39)), ((0.72, 1.7, 0.02), (0.24, 0.022, 0.28)), ((0.72, 1.08, 0.02), (0.222, 0.012, 0.262)), ((0, 0.03, 0), (0.86, 0.035, 0.37)))
    slabs(m, LIME, ((-0.24, 0.34, 0.362), (0.44, 0.34, 0.01)))
    red = paintwork("#a01c14", 0.32)
    for i in range(7):
        slabs(m, red, ((-0.24, 0.048 + i * 0.09, 0.374), (0.39, 0.042, 0.008)), soft=0.004)
        for x in (-0.5, -0.24, 0.02):
            slabs(m, red, ((x, 0.048 + i * 0.09, 0.383), (0.11, 0.027, 0.004)), soft=0.003)
    for x in (-0.5, -0.24, 0.02):
        slabs(m, PANE, ((x, 0.498, 0.388), (0.105, 0.03, 0.003)), soft=0.001)
    slabs(m, red, ((-0.24, 0.735, 0.376), (0.4, 0.042, 0.012)))
    m.solid(R, BRASS, sphere((0.045, 0.045, 0.018), 18).moved((-0.24, 0.735, 0.39)))
    door(m, (0.72, 0.21, 0.275), (0.085, 0.18), red)
    window(m, (0.72, 0.8, 0.275), 0.09)
    window(m, (0.72, 1.36, 0.275), 0.09, round_=True)
    m.solid(R, STEEL, rod([(0.72, 2.08, 0.02), (0.72, 2.42, 0.02)], 0.006, 8, 1))
    u, t = np.meshgrid(np.linspace(0, 1, 12), np.linspace(-1, 1, 5), indexing="ij")
    v = np.stack([0.728 + u * 0.21, 2.345 + t * 0.055 - 0.02 * u, 0.02 + 0.02 * np.sin(u * 8) * u], axis=-1).reshape(-1, 3)
    f = [(a * 5 + b, (a + 1) * 5 + b, a * 5 + b + 1) for a in range(11) for b in range(4)] + [(a * 5 + b + 1, (a + 1) * 5 + b, (a + 1) * 5 + b + 1) for a in range(11) for b in range(4)]
    m.solid(R, fabric("#a8281c"), Solid(v.astype(F), unit(np.stack([-np.cos(u * 8) * 0.5 * u, np.zeros_like(u), np.ones_like(u)], axis=-1).reshape(-1, 3)).astype(F), np.asarray(f)))
    return m


@toy
def control_tower() -> Model:
    m = Model("control-tower", yaw=0)
    m.solid(R, CONCRETE, lathe([(0, 0), (0.17, 0), (0.12, 0.12), (0.1, 0.9), (0.2, 1.05), (0.25, 1.08), (0, 1.08)], 36, 30), lathe([(0, 1.33), (0.32, 1.33), (0.33, 1.36), (0.31, 1.38), (0.2, 1.42), (0, 1.44)], 36, 30))
    m.solid(R, Mat("#ffe0a0", rough=0.05, glow=0.42, fuzz=0), lathe([(0.25, 1.08), (0.3, 1.33)], 12, 5))
    for i in range(12):
        a = (i + 0.0) * math.pi / 6
        m.solid(R, IRON, rod([(math.sin(a) * 0.252, 1.08, math.cos(a) * 0.252), (math.sin(a) * 0.302, 1.33, math.cos(a) * 0.302)], 0.006, 6, 1))
    m.solid(R, STEEL, rod([(0, 1.43, 0), (0, 1.72, 0)], 0.007, 8, 1), rod([(0.14, 1.4, 0), (0.14, 1.56, 0)], 0.004, 6, 1), sphere((0.05, 0.05, 0.015), 16).moved((-0.13, 1.5, 0.02), (-20, 0, 0)))
    m.solid(R, Mat("#ff4a34", rough=0.2, glow=0.85, fuzz=0), sphere(0.018, 12).moved((0, 1.73, 0)))
    for i in range(14):
        a = i * 2 * math.pi / 14
        m.solid(R, STEEL, rod([(math.sin(a) * 0.27, 1.08, math.cos(a) * 0.27), (math.sin(a) * 0.285, 1.16, math.cos(a) * 0.285)], 0.003, 5, 1))
    slabs(m, CONCRETE, ((0.5, 0.18, 0), (0.42, 0.18, 0.2)), ((0.5, 0.372, 0), (0.45, 0.016, 0.23)))
    for i in range(7):
        slabs(m, PANE, ((0.18 + i * 0.106, 0.21, 0.2), (0.046, 0.07, 0.004)), soft=0.001)
    slabs(m, STEEL, ((0.62, 0.41, 0.02), (0.07, 0.03, 0.06)))
    return m


# --- the countryside -----------------------------------------------------------------------------


@toy
def cottage() -> Model:
    m, c = prop("cottage", 130, 2200, 0.02)
    c.box(R, (0, 0.27, 0), (0.48, 0.28, 0.32), 0.012, WHITEWASH, k=0.002)
    c.weather(0.005, 6, 3)
    roof = m.clay(k=0.05, detail=140, tris=5200)
    for s in (-1, 1):
        roof.box(R, (0, 0.655, s * 0.2), (0.57, 0.05, 0.27), 0.03, THATCH, (s * 45, 0, 0))
    roof.limb(R, (-0.5, 0.83, 0), (0.5, 0.83, 0), 0.05, 0.05, THATCH, k=0.04)
    roof.weather(0.012, 9, 2, 3)
    roof.cut(lambda p: d_box(p, (0, 0.27, 0), (0.46, 0.24, 0.3), 0.01), 0.004)
    r = np.random.default_rng(9)
    n = 700
    x, t, s = r.uniform(-0.57, 0.57, n), r.random(n) ** 1.5, r.choice([-1, 1], n)
    at = np.stack([x, 0.86 - 0.36 * t, s * (0.045 + 0.355 * t)], axis=1)
    way = unit(np.stack([r.normal(0, 0.12, n), np.full(n, -0.72), s * 0.7], axis=1))
    m.solid(R, Mat("#b89a60", rough=0.8, fuzz=0, stuff="leaf"), leaves(at.astype(F), way, 0.11, 2, "needle", np.stack([np.zeros(n), np.full(n, 0.7), s * 0.7], axis=1), 0.8, wide=1.5))
    chimney(m, (0.32, 0.92, -0.02), 0.13, 0.055)
    beam = Mat("#3c2a1c", rough=0.85, fuzz=0, stuff="wood")
    for x in (-0.455, -0.15, 0.15, 0.455):
        slabs(m, beam, ((x, 0.27, 0.318), (0.016, 0.27, 0.01)))
    slabs(m, Mat("#3c2a1c", rough=0.85, fuzz=0, stuff="wood", along="x"), ((0, 0.45, 0.319), (0.47, 0.016, 0.01)))
    door(m, (0, 0.19, 0.325), (0.08, 0.165), boards("#3c5c6c"))
    for s in (-1, 1):
        window(m, (s * 0.3, 0.29, 0.325), 0.075)
        flowerbox(m, (s * 0.3, 0.195, 0.35), 0.065, 5 + s)
    r = np.random.default_rng(2)
    spots = np.stack([r.uniform(-0.55, 0.55, 90), np.zeros(90), r.uniform(0.34, 0.42, 90)], axis=1)
    spots = spots[np.abs(spots[:, 0]) > 0.13]
    m.solid(R, SUMMER, leaves(spots.astype(F), unit(r.normal(0, 0.5, spots.shape) + vec((0, 1, 0.4))), 0.08, 5, "long", spots + UP, 0.5))
    for i in range(12):
        x = r.uniform(0.16, 0.5) * r.choice([-1, 1])
        bloom(m, (x, r.uniform(0.06, 0.13), 0.41), (0, 0.5, 1), 6, 0.022, 1.0, 0.2, petal(("#c8506c", "#e8dcd0", "#7c68a8")[i % 3]), i)
    return m


@toy
def villa() -> Model:
    m, c = prop("villa", 130, 1800, 0.002)
    gable(m, c, (0, 0.34, 0), (0.46, 0.34, 0.3), 0.2, Mat("#c0a478", rough=0.92, fuzz=0, stuff="masonry"), CLAY_TILE, side=True, thick=0.026)
    chimney(m, (0.3, 0.92, -0.05), 0.1, 0.055)
    for x in (-0.16, 0.22):  # Stone lintels.
        slabs(m, LIME, ((x, 0.445 if x < 0 else 0.51, 0.302), (0.13, 0.016, 0.014)))
    door(m, (-0.16, 0.215, 0.305), (0.09, 0.2), boards("#4c6448"))
    window(m, (0.22, 0.4, 0.305), 0.09)
    for e in (-1, 1):
        slabs(m, boards("#4c6448"), ((0.22 + e * 0.105, 0.4, 0.31), (0.03, 0.09, 0.006)), soft=0.002)
    flowerbox(m, (0.22, 0.295, 0.33), 0.08, 9)
    # A vine climbs the corner.
    r = np.random.default_rng(4)
    stem = wander((-0.42, 0, 0.32), (-0.3, 0.66, 0.315), 9, 0.05, 6)
    m.solid(R, bark("#5c4a38"), limb(stem, 0.014, 0.006, 7, lumps=0.2))
    n = 330
    t = r.random(n)
    at = np.stack([np.interp(t, np.linspace(0, 1, 10), stem[:, i]) for i in range(3)], axis=1) + np.stack([r.normal(0, 0.05 + 0.03 * t), r.normal(0, 0.02, n), r.uniform(0.0, 0.03, n)], axis=1)
    m.solid(R, SUMMER, leaves(at.astype(F), unit(r.normal(0, 0.6, (n, 3)) + vec((0, -0.3, 0.6))), 0.052, 4, "round", np.tile(vec((0, 0.3, 1)), (n, 1)), 0.6))
    m.solid(R, TERRACOTTA, lathe([(0, 0), (0.05, 0), (0.066, 0.09), (0.074, 0.09), (0.074, 0.11), (0.055, 0.11), (0.055, 0.09), (0, 0.09)], 24, 40).moved((0.02, 0, 0.38)))
    m.solid(R, SHADY, crown([(0.02, 0.18, 0.38, 0.075)], 130, 0.045, 3, gaps=0.1))
    return m


@toy
def church() -> Model:
    m, c = prop("church", 140, 2600, 0.002)
    grey = Mat("#a49c8c", rough=0.92, fuzz=0, stuff="masonry")
    gable(m, c, (0.2, 0.28, 0), (0.28, 0.28, 0.3), 0.26, grey, SLATE)
    c.box(R, (-0.22, 0.5, 0.05), (0.16, 0.5, 0.17), 0.006, grey)
    spire(c, (-0.22, 1.0, 0.05), 0.185, 0.6, SLATE)
    slabs(m, LIME, ((-0.22, 0.99, 0.05), (0.178, 0.016, 0.188)), ((-0.22, 0.55, 0.05), (0.166, 0.009, 0.176)))
    for s in (-1, 1):
        for y in (0.1, 0.26, 0.42):
            slabs(m, LIME, ((-0.22 + s * 0.15, y, 0.21), (0.02, 0.05, 0.016)))
        slabs(m, Mat("#1c1814", rough=0.9, fuzz=0), ((-0.22 + s * 0.055, 0.85, 0.222), (0.028, 0.065, 0.003)), soft=0.001)
        for i in range(4):
            slabs(m, OLD_WOOD, ((-0.22 + s * 0.055, 0.8 + i * 0.034, 0.228), (0.028, 0.004, 0.008), (30, 0, 0)), soft=0.001)
    door(m, (-0.22, 0.165, 0.225), (0.07, 0.145), boards("#4c3420"))
    window(m, (-0.22, 0.66, 0.225), 0.06, round_=True)
    window(m, (0.22, 0.34, 0.305), 0.085, round_=True)
    m.solid(R, GOLD, rod([(-0.22, 1.58, 0.05), (-0.22, 1.7, 0.05)], 0.006, 7, 1), rod([(-0.25, 1.665, 0.05), (-0.19, 1.665, 0.05)], 0.0055, 7, 1))
    return m


@toy
def bridge() -> Model:
    m, c = prop("bridge", 150, 6500, 0.004)
    r = np.random.default_rng(4)
    for i, a in enumerate(np.linspace(math.pi, 0, 21)):
        grey = stone(("#94897a", "#847a6c", "#a39886")[i % 3])
        c.box(R, (math.cos(a) * 0.8, 0.02 + math.sin(a) * 0.42, 0), (0.066, 0.13, 0.26), 0.014, grey, (0, 0, math.degrees(a) - 90 + r.normal(0, 1.2)))
        for s in (-1, 1):
            c.box(R, (math.cos(a) * 0.86, 0.17 + math.sin(a) * 0.44, s * 0.24), (0.058, r.uniform(0.07, 0.092), 0.045), 0.012, grey, (0, r.normal(0, 3), math.degrees(a) - 90 + r.normal(0, 2)))
    c.weather(0.008, 12, 3, 3, True)
    c.cut(lambda p: p[:, 1], 0.004)
    c.patch(lambda p: 0.0 - 0.45 * noise(p, 5, 4) + 0.12 + 0.3 * np.clip(0.5 - p[:, 1], 0, 1), mossy("#55663a"))
    return m


@toy
def castle() -> Model:
    m, c = prop("castle", 160, 6000, 0.002)
    wall = Mat("#a89c88", rough=0.92, fuzz=0, stuff="masonry")
    c.box(R, (0, 0.24, 0), (0.5, 0.24, 0.22), 0.006, wall)
    for i, (x, h, r) in enumerate(((-0.5, 0.62, 0.13), (0.5, 0.72, 0.13), (-0.14, 0.9, 0.12), (0.2, 0.78, 0.1))):
        c.disc(R, (x, h / 2, 0), r, h / 2, 0.006, wall)
        c.disc(R, (x, h - 0.03, 0), r + 0.022, 0.03, 0.006, wall)
        spire(c, (x, h, 0), r + 0.035, 0.34, SLATE, round_=True)
        m.solid(R, IRON, rod([(x, h + 0.32, 0), (x, h + 0.45, 0)], 0.0035, 6, 1))
        u, t = np.meshgrid(np.linspace(0, 1, 8), np.linspace(-1, 1, 3), indexing="ij")
        v = np.stack([x + u * 0.1, h + 0.425 + t * 0.024 * (1 - 0.8 * u), 0.008 * np.sin(u * 7 + i)], axis=-1).reshape(-1, 3)
        f = [(a * 3 + b, (a + 1) * 3 + b, a * 3 + b + 1) for a in range(7) for b in range(2)] + [(a * 3 + b + 1, (a + 1) * 3 + b, (a + 1) * 3 + b + 1) for a in range(7) for b in range(2)]
        m.solid(R, fabric("#a4342c"), Solid(v.astype(F), np.tile(vec((0, 0, 1)), (24, 1)), np.asarray(f)))
        for y in (0.45, 0.75):
            slabs(m, PANE, ((x, h * y, r + 0.001), (0.011, 0.034, 0.004)), soft=0.001)
    for i in range(11):
        c.box(R, (-0.4 + i * 0.08, 0.5, 0.19), (0.024, 0.034, 0.03), 0.004, wall)
    c.weather(0.003, 18, 2)
    m.solid(R, boards("#4c3420"), block((0.085, 0.12, 0.01), 0.003).moved((0.02, 0.12, 0.222)))
    m.solid(R, LIME, ring(0.09, 0.014, 24, 7, "z", 360).moved((0.02, 0.2, 0.218), None, (1, 1, 0.6)))
    for y in (0.07, 0.17):
        slabs(m, IRON, ((0.02, y, 0.234), (0.08, 0.006, 0.003)), soft=0.001)
    return m


def _tent(name: str, a: str, b: str) -> Model:
    m, c = prop(name, 150, 6800, 0.004)
    p1, p2 = fabric(a, 0.8), fabric(b, 0.8)
    turns = lambda p: np.arctan2(p[:, 0], p[:, 2]) / (2 * np.pi)  # noqa: E731
    sag = lambda p: 0.012 * np.abs(np.sin(turns(p) * np.pi * 16))  # noqa: E731
    c._add([(R, p1, lambda p: np.maximum((np.hypot(p[:, 0], p[:, 2]) - np.interp(p[:, 1], [0, 0.42, 0.6, 0.95], [0.41, 0.46, 0.27, 0.012]) + sag(p)) * 0.7, -p[:, 1]))], None, (-0.5, 0, -0.5), (0.5, 0.96, 0.5))
    c.patch(lambda p: (np.abs(((turns(p) * 8) % 1) - 0.5) - 0.25) * np.maximum(np.hypot(p[:, 0], p[:, 2]), 0.03) * 0.78, p2)
    c.weather(0.006, 9, 3, 2)
    c.cut(lambda p: np.maximum(np.abs(p[:, 0]) - 0.11 * (1 - p[:, 1] / 0.4), 0.15 - p[:, 2]), 0.004)
    m.solid(R, Mat("#1c1410", rough=0.95, fuzz=0), sphere((0.36, 0.38, 0.36), 18).moved((0, 0.02, 0)))
    for i in range(16):
        t = (i + 0.5) * math.pi / 8
        m.solid(R, p2 if i % 4 in (1, 2) else p1, block((0.084, 0.032, 0.003), 0.001).moved((math.sin(t) * 0.462, 0.4, math.cos(t) * 0.462), (0, math.degrees(t), 0)))
        if i % 2:
            m.solid(R, Mat("#b8a888", rough=0.9, stuff="thatch"), rod([(math.sin(t) * 0.46, 0.42, math.cos(t) * 0.46), (math.sin(t) * 0.62, 0.0, math.cos(t) * 0.62)], 0.0028, 5, 1))
    m.solid(R, DARK_OAK, rod([(0, 0.92, 0), (0, 1.12, 0)], 0.008, 8, 1))
    m.solid(R, fabric("#d09c3c"), Solid(np.array([(0.004, 1.11, 0), (0.004, 1.04, 0), (0.14, 1.07, 0.012)], dtype=F), np.tile(vec((0, 0, 1)), (3, 1)), np.array([(0, 1, 2)])))
    return m


@toy
def tent_red() -> Model:
    return _tent("tent-red", "#a42c22", "#e4dac4")


@toy
def tent_yellow() -> Model:
    return _tent("tent-yellow", "#cc942c", "#e4dac4")


@toy
def race_arch() -> Model:
    m, c = prop("race-arch", 110, 2600, 0.004)
    for s in (-1, 1):
        c.limb(R, (s * 0.75, -0.02, 0), (s * 0.75, 1.2, 0), 0.042, 0.04, Mat("#e4ddcc", rough=0.6, fuzz=0, stuff="wood"))
        c.patch(lambda p, s=s: (np.abs((((p[:, 1] - np.arctan2(p[:, 0] - s * 0.75, p[:, 2]) * 0.035) / 0.22) % 1) - 0.5) - 0.25) * 0.2, Mat("#a42c22", rough=0.6, fuzz=0, stuff="wood"))
        m.solid(R, GOLD, sphere(0.055, 18).moved((s * 0.75, 1.27, 0)))
    n, k = 15, 4
    u, t = np.meshgrid(np.linspace(0, 1, 61), np.linspace(0, 1, 9), indexing="ij")
    z = 0.012 * np.sin(u * 19) * np.sin(t * 3.1) + 0.02
    x, y = -0.71 + 1.42 * u, 1.24 - 0.23 * t - 0.03 * np.sin(u * math.pi) * (0.5 + t)
    v = np.stack([x, y, z], axis=-1).reshape(-1, 3)
    f = np.array([q for a in range(60) for b in range(8) for q in ((a * 9 + b, (a + 1) * 9 + b, a * 9 + b + 1), (a * 9 + b + 1, (a + 1) * 9 + b, (a + 1) * 9 + b + 1))])
    who = np.array([(int((a + 0.5) / 60 * n) + int((b + 0.5) / 8 * k)) % 2 for a in range(60) for b in range(8) for _ in (0, 1)])
    normal = np.tile(vec((0, 0, 1)), (len(v), 1))
    m.solid(R, fabric("#e8e0d0"), Solid(v.astype(F), normal, f[who == 0]))
    m.solid(R, fabric("#1c1c20"), Solid(v.astype(F), normal, f[who == 1]))
    return m


@toy
def fountain() -> Model:
    m = Model("fountain", yaw=0)
    marble = Mat("#c4bcac", rough=0.6, fuzz=0, stuff="plaster")
    m.solid(R, marble, lathe([(0, 0), (0.62, 0), (0.64, 0.03), (0.6, 0.05), (0.59, 0.14), (0.62, 0.16), (0.64, 0.18), (0.64, 0.2), (0.56, 0.2), (0.54, 0.12), (0, 0.12)], 56, 34), lathe([(0.11, 0.1), (0.11, 0.14), (0.07, 0.17), (0.055, 0.28), (0.07, 0.38), (0.06, 0.41), (0.2, 0.47), (0.27, 0.52), (0.28, 0.54), (0.25, 0.545), (0.2, 0.5), (0, 0.48)], 44, 34), lathe([(0.045, 0.48), (0.03, 0.55), (0.04, 0.66), (0.03, 0.69), (0.1, 0.745), (0.12, 0.77), (0.1, 0.775), (0, 0.745)], 32, 34))
    pool = Mat("#3c5c5c", rough=0.04, fuzz=0)
    m.solid(R, pool, cylinder(0.55, 0.004, 0.002, 44).moved((0, 0.165, 0)), cylinder(0.25, 0.003, 0.002, 32).moved((0, 0.53, 0)), cylinder(0.1, 0.003, 0.002, 24).moved((0, 0.768, 0)))
    r = np.random.default_rng(3)
    for i in range(34):
        a = i * 2 * math.pi / 34
        x, z = math.sin(a), math.cos(a)
        far, high = r.uniform(0.33, 0.4), r.uniform(0.88, 0.95)
        m.solid(R, Mat("#c8d8dc", rough=0.05, fuzz=0), rod([(0, 0.77, 0), (x * 0.09, high, z * 0.09), (x * 0.23, 0.78, z * 0.23), (x * far, 0.17, z * far)], [0.006, 0.0058, 0.0045, 0.0032], 5, 14))
        for _ in range(4):
            m.solid(R, FOAM, sphere(r.uniform(0.004, 0.011), 5).moved((x * far * r.uniform(0.9, 1.12), 0.17 + r.uniform(0, 0.035), z * far * r.uniform(0.9, 1.12))))
    return m


def _vine(m: Model, spots: Sequence[tuple[float, float, float, float]], count: int, size: float, seed: int) -> None:
    r = np.random.default_rng(seed)
    b = np.asarray(spots)
    who = r.integers(0, len(b), count)
    d = unit(r.normal(size=(count, 3)))
    at = b[who, :3] + d * b[who, 3:4] * r.uniform(0.3, 1.05, (count, 1)) * vec((1, 0.8, 1))
    way = unit(d * 0.6 + r.normal(0, 0.5, (count, 3)) - UP * 0.45)
    for i, mat in enumerate((SUMMER, leafy("#7c8f3c"), SHADY)):
        m.solid(R, mat, leaves(at[i::3].astype(F), way[i::3], size, seed + i, "round", unit(d[i::3] + UP * 0.4), 0.55, wide=1.15))


@toy
def pergola() -> Model:
    """A frame for vines. Grapes hang underneath."""
    m = Model("pergola", yaw=0)
    for x in (-1.3, 1.3):
        for z in (-0.16, 0.16):
            slabs(m, OLD_WOOD, ((x, 1.05, z), (0.042, 1.05, 0.042)))
            slabs(m, ASHLAR, ((x, 0.05, z), (0.065, 0.055, 0.065)), soft=0.012)
            slabs(m, OLD_WOOD, ((x * 0.88, 1.97, z), (0.02, 0.16, 0.018), (0, 0, 45 if x > 0 else -45)))
    along = Mat("#7c6c58", rough=0.85, fuzz=0, stuff="wood", along="x")
    slabs(m, along, ((0, 2.12, 0.16), (1.55, 0.046, 0.028)), ((0, 2.12, -0.16), (1.55, 0.046, 0.028)))
    for i in range(10):
        slabs(m, Mat("#6c5c48", rough=0.85, fuzz=0, stuff="wood", along="z"), ((-1.38 + i * 0.307, 2.19, 0), (0.024, 0.03, 0.36)))
    for s in (-1, 1):
        m.solid(R, bark("#5c4838"), limb(wander((s * 1.36, -0.02, 0.2), (s * 1.24, 2.1, 0.14), 14, 0.02, 5 + s), 0.034, 0.018, 9, lumps=0.25, seed=s + 2))
        m.solid(R, bark("#5c4838"), limb(wander((s * 1.24, 2.1, 0.14), (-s * 0.1, 2.24, 0.02), 14, 0.03, 9 + s), 0.02, 0.008, 7, lumps=0.25))
    top = [(-1.5 + i * 0.125, 2.27 + 0.03 * math.sin(i * 2.1), 0.12 * math.sin(i * 1.3), 0.17) for i in range(25)]
    sides = [(s * 1.32 + 0.05 * math.sin(i * 2), 0.6 + i * 0.22, 0.2 + 0.03 * math.cos(i * 2), 0.11) for s in (-1, 1) for i in range(8)]
    _vine(m, top + sides, 2600, 0.085, 4)
    return m


GRAPES = Mat("#4c2c50", rough=0.32, fuzz=0.35, stuff="plain")


@toy
def vine_stand() -> Model:
    """An old vine on two posts and a beam, down to the ground. The bunch called "grape-bunch" hangs from it."""
    m = plant("vine-stand", 0.0)
    old = Mat("#6c6052", rough=0.92, fuzz=0, stuff="wood", along="y")
    beam_ = Mat("#6c6052", rough=0.92, fuzz=0, stuff="wood", along="x")
    for x, lean in ((-0.82, 1.5), (0.8, -2)):
        m.solid(R, old, block((0.038, 1.36, 0.038), 0.008).moved((x, -0.22, -0.12), (0, 0, lean)))
    m.solid(R, beam_, block((0.98, 0.034, 0.034), 0.008).moved((0, 1.03, -0.09), (0, 0, 0.6)))
    wood = bark("#5c4838")
    stem = wander((-0.98, -1.55, -0.1), (-0.72, 1.05, -0.03), 18, 0.055, 6)
    stem[:, 0] += 0.07 * np.sin(np.linspace(0, 9, len(stem)))
    m.solid(R, wood, limb(stem, 0.062, 0.03, 12, flare=0.05, lumps=0.22, seed=6))
    arm = wander((-0.74, 1.02, -0.03), (0.92, 1.09, -0.04), 22, 0.035, 9)
    m.solid(R, wood, limb(arm, 0.032, 0.012, 10, lumps=0.22, seed=9))
    for i in range(7):
        j = 2 + i * 3
        end = arm[j] + vec((0.12 * math.sin(i * 2.3), 0.2 + 0.08 * math.cos(i * 1.7), 0.12 * math.cos(i * 3.1)))
        m.solid(R, wood, limb(wander(arm[j], end, 6, 0.03, 30 + i), 0.011, 0.004, 6))
    spots = [(-0.9 + i * 0.18, 1.12 + 0.05 * math.sin(i * 2.1), -0.04 + 0.05 * math.sin(i * 3.3), 0.15 + 0.03 * math.sin(i * 1.3)) for i in range(11)]
    _vine(m, [q for q in spots if abs(q[0]) > 0.02] + [(-0.88, 0.6, -0.04, 0.12), (-0.86, 0.15, -0.02, 0.09), (0.86, 0.82, -0.06, 0.12)], 1500, 0.1, 5)
    return m


@toy
def vine_row() -> Model:
    m = plant("vine-row", 0.02)
    for x in (-0.5, 0, 0.5):
        slabs(m, OLD_WOOD, ((x, 0.24, 0), (0.014, 0.26, 0.014)))
        m.solid(R, bark("#5c4838"), limb(wander((x + 0.05, -0.01, 0.02), (x + 0.1, 0.36, 0.01), 7, 0.07, int(x * 10) + 20), 0.02, 0.01, 8, lumps=0.3, seed=int(x * 10) + 9))
    for y in (0.28, 0.42):
        m.solid(R, STEEL, rod([(-0.7, y, 0), (0.7, y, 0)], 0.0018, 4, 1))
    _vine(m, [(-0.64 + i * 0.107, 0.42 + 0.04 * math.sin(i * 2), 0.02 * math.sin(i * 3), 0.125) for i in range(13)], 1000, 0.066, 7)
    for i, x in enumerate((-0.42, -0.12, 0.16, 0.44)):
        cluster(m, (x, 0.33, 0.1), 0.12, 0.0145, GRAPES, i)
    return m


@toy
def lighthouse() -> Model:
    m, c = prop("lighthouse", 130, 3600, 0.004)
    rocks_ = m.clay(k=0.01, detail=100, tris=3400)
    boulders(rocks_, (GREY, DARK_GREY, PALE_GREY), [(-0.12, 0.05, 0.02, 0.4), (0.12, 0.06, 0.08, 0.36), (0.3, 0.02, -0.05, 0.24), (-0.34, 0.02, 0.1, 0.2), (0.05, 0.02, 0.34, 0.16)], 4)
    rocks_.cut(lambda p: p[:, 1], 0.006)
    white, red = render("#e8e4d8"), render("#a43428")
    c.limb(R, (0, 0.2, 0), (0, 1.15, 0), 0.2, 0.13, white)
    c.cut(lambda p: 1.2 - p[:, 1], 0.002)
    for y in (0.42, 0.74, 1.04):
        c.patch(lambda p, y=y: np.abs(p[:, 1] - y) - 0.075, red)
    m.solid(R, IRON, cylinder(0.185, 0.012, 0.004, 32).moved((0, 1.215, 0)), ring(0.178, 0.0035, 36, 6).moved((0, 1.3, 0)), ring(0.178, 0.0025, 36, 6).moved((0, 1.26, 0)))
    for i in range(16):
        a = i * math.pi / 8
        m.solid(R, IRON, rod([(math.sin(a) * 0.178, 1.215, math.cos(a) * 0.178), (math.sin(a) * 0.178, 1.302, math.cos(a) * 0.178)], 0.0025, 5, 1))
        if i % 2:
            m.solid(R, IRON, rod([(math.sin(a) * 0.105, 1.23, math.cos(a) * 0.105), (math.sin(a) * 0.105, 1.45, math.cos(a) * 0.105)], 0.004, 5, 1))
    m.solid(R, GLASS, cylinder(0.1, 0.105, 0.004, 8).moved((0, 1.335, 0)))
    m.solid(R, Mat("#fff0c4", rough=0.15, glow=0.9, fuzz=0), cylinder(0.104, 0.05, 0.02, 24).moved((0, 1.34, 0)))
    m.solid(R, red, lathe([(0.0, 1.44), (0.14, 1.44), (0.13, 1.46), (0.08, 1.53), (0.03, 1.56), (0, 1.565)], 32, 40))
    m.solid(R, IRON, rod([(0, 1.56, 0), (0, 1.62, 0)], 0.004, 5, 1))
    door(m, (0, 0.36, 0.187), (0.045, 0.085), boards("#34506c"), step=False)
    window(m, (0, 0.88, 0.153), 0.032)
    return m


# --- the garden ----------------------------------------------------------------------------------


@toy
def shed() -> Model:
    m, c = prop("shed", 110, 1200, 0.002)
    gable(m, c, (0, 0.36, 0), (0.38, 0.36, 0.3), 0.24, boards("#6c8890", rough=0.85), Mat("#54585c", rough=0.9, fuzz=0, stuff="shingle"))
    door(m, (-0.1, 0.27, 0.305), (0.12, 0.25), boards("#4c6870"))
    window(m, (0.21, 0.42, 0.305), 0.07)
    m.solid(R, OAK, rod([(0.33, 0.02, 0.38), (0.31, 0.62, 0.32)], 0.01, 8, 1))
    slabs(m, IRON, ((0.332, 0.06, 0.385), (0.036, 0.055, 0.004), (-6, 0, 0)))
    m.solid(R, TERRACOTTA, lathe([(0, 0), (0.04, 0), (0.054, 0.075), (0.06, 0.075), (0.06, 0.092), (0.045, 0.092), (0.045, 0.07), (0, 0.07)], 20, 40).moved((0.2, 0, 0.36)))
    return m


@toy
def greenhouse() -> Model:
    m = Model("greenhouse", yaw=0)
    w, h, d, rise = 0.6, 0.55, 0.36, 0.28
    frame = Mat("#dcdcd4", rough=0.5, fuzz=0, stuff="wood")
    slabs(m, BRICK, ((0, 0.06, d), (w, 0.06, 0.02)), ((0, 0.06, -d), (w, 0.06, 0.02)), ((-w, 0.06, 0), (0.02, 0.06, d)), ((w, 0.06, 0), (0.02, 0.06, d)))
    glass = Mat("#5c7470", rough=0.04, metal=0.1, fuzz=0)
    slabs(m, glass, ((0, h / 2 + 0.05, -d), (w, h / 2 - 0.05, 0.003)), soft=0.001)
    tilt = math.degrees(math.atan2(rise, d))
    long = math.hypot(rise, d) / 2
    slabs(m, glass, ((0, h + rise / 2, -d / 2), (w, 0.003, long), (-tilt, 0, 0)), soft=0.001)
    for x in np.linspace(-w, w, 9):
        for z in (-d, d):
            slabs(m, frame, ((x, h / 2 + 0.05, z), (0.009, h / 2 - 0.05, 0.01)), soft=0.002)
        for s in (-1, 1):
            slabs(m, frame, ((x, h + rise / 2, s * d / 2), (0.008, 0.008, long), (s * tilt, 0, 0)), soft=0.002)
    for y, z in ((0.125, d), (h, d), (h, -d), (h + rise, 0), (0.33, d)):
        slabs(m, frame, ((0, y, z), (w + 0.012, 0.011, 0.012)), soft=0.002)
    slabs(m, OLD_WOOD, ((0, 0.24, -0.05), (w * 0.92, 0.01, 0.18)), *(((x, 0.12, z), (0.012, 0.12, 0.012)) for x in (-0.5, 0, 0.5) for z in (-0.2, 0.1)))
    r = np.random.default_rng(8)
    for i in range(12):
        x, z = -0.5 + (i % 6) * 0.2, (-0.13, 0.05)[i // 6]
        m.solid(R, TERRACOTTA, lathe([(0, 0), (0.034, 0), (0.046, 0.065), (0.051, 0.065), (0.051, 0.08), (0.038, 0.08), (0.038, 0.062), (0, 0.062)], 18, 40).moved((x, 0.25, z)))
        blobs = [(x, 0.37 + 0.03 * r.random(), z, 0.06)]
        m.solid(R, (SUMMER, SPRING, SHADY)[i % 3], crown(blobs, 60, 0.05, i, gaps=0.05, droop=-0.3))
        if i % 2:
            _blossom(m, blobs, (petal(("#d05070", "#e8b048", "#c83c2c")[i % 3]),), 5, 0.019, i)
    return m


@toy
def beanpoles() -> Model:
    m = plant("beanpoles", 0.02)
    cane = Mat("#b09458", rough=0.6, fuzz=0, stuff="wood")
    r = np.random.default_rng(3)
    red = Mat("#b42c1c", rough=0.2, fuzz=0)
    for s in (-1, 1):
        for x in (-0.42, -0.14, 0.14, 0.42):
            a, b = vec((x, -0.02, s * 0.22)), vec((x + 0.02 * s, 1.04, s * -0.04))
            m.solid(R, cane, rod([a, b], 0.0085, 7, 2))
            t = np.linspace(0.02, 0.92, 30)
            turnn = t * 30 + x * 9
            line = (a + (b - a) * t[:, None] + np.stack([np.cos(turnn), np.zeros(30), np.sin(turnn)], axis=1) * 0.016).astype(F)
            m.solid(R, STEM, limb(line, 0.0048, 0.002, 5, lumps=0))
            m.solid(R, (SUMMER, SPRING)[s > 0], sprigs(line, 46, 0.085, int(x * 50) + 60 + s, "oval", 1.1, 0.02))
            if s > 0:
                for _ in range(5):
                    k = r.integers(3, 24)
                    q = line[k] + vec((r.normal(0, 0.03), -0.035, 0.035 + 0.02 * r.random()))
                    m.solid(R, red, sphere((0.03, 0.027, 0.03), 14).moved(q).toned((1, 0.7 + 1.6 * r.random() ** 3, 1)))
                    bloom(m, q + vec((0, 0.027, 0)), (0, 1, 0.1), 5, 0.02, 0.6, -0.1, STEM, k, "long")
    m.solid(R, cane, rod([(-0.5, 0.98, 0), (0.5, 0.98, 0)], 0.008, 7, 1))
    return m


@toy
def cabbage() -> Model:
    m = plant("cabbage", 0.03)
    r = np.random.default_rng(2)
    for ring_n, (count, out, size, lift) in enumerate(((7, 0.03, 0.15, 0.28), (6, 0.025, 0.13, 0.62), (5, 0.018, 0.11, 0.95), (4, 0.01, 0.09, 1.25))):
        for i in range(count):
            a = i / count * 6.28 + ring_n * 0.5 + r.normal(0, 0.1)
            d = vec((math.cos(a), 0, math.sin(a)))
            u, t = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 7), indexing="ij")
            wide = size * 0.62 * np.sin(np.clip(0.12 + t * 0.8, 0, 1) * np.pi) ** 0.7
            side = np.cross(d, UP)
            tip = lift * 1.1
            along = d * math.cos(tip) + UP * math.sin(tip)
            up = np.cross(side, along) * -1
            ruffle = 0.012 * np.abs(u) ** 2 * np.sin(u * 9 + t * 16 + i) + 0.45 * size * (u * 0.62) ** 2 + 0.2 * size * t**2 * (1 if lift > 0.5 else -0.4)
            v = vec((0, 0.03, 0)) + d * out + (along[None, None] * (t * size)[..., None] + side[None, None] * (u * wide)[..., None] + up[None, None] * ruffle[..., None])
            f = [(p * 7 + q, (p + 1) * 7 + q, p * 7 + q + 1) for p in range(8) for q in range(6)] + [(p * 7 + q + 1, (p + 1) * 7 + q, (p + 1) * 7 + q + 1) for p in range(8) for q in range(6)]
            n = unit(up[None, None] - side[None, None] * (u * 0.5)[..., None])
            rib = 1 + 0.45 * np.exp(-((u / 0.09) ** 2))
            m.solid(R, leafy(("#6c8c54", "#7c9c5c", "#94b06c", "#a8c07c")[ring_n]), Solid(v.reshape(-1, 3).astype(F), n.reshape(-1, 3).astype(F), np.asarray(f), (rib[..., None] * np.ones(3)).reshape(-1, 3).astype(F)))
    m.solid(R, leafy("#b0c484"), sphere((0.05, 0.052, 0.05), 14).moved((0, 0.095, 0)))
    return m


@toy
def flowerpot() -> Model:
    m = plant("flowerpot", 0.04)
    m.solid(R, TERRACOTTA, lathe([(0, 0), (0.08, 0), (0.104, 0.155), (0.12, 0.158), (0.124, 0.165), (0.124, 0.2), (0.118, 0.206), (0.104, 0.206), (0.1, 0.18), (0, 0.18)], 40, 36))
    m.solid(R, EARTH, cylinder(0.102, 0.004, 0.002, 24).moved((0, 0.186, 0)))
    blobs = [(0, 0.27, 0, 0.11), (0.085, 0.28, 0.02, 0.08), (-0.085, 0.28, 0.03, 0.08), (0, 0.33, 0, 0.09)]
    for i, mat in enumerate((SHADY, SUMMER)):
        m.solid(R, mat, crown(blobs, 230, 0.05, i + 4, gaps=0.05, droop=0.1))
    _blossom(m, blobs, (petal("#c43c4c"), petal("#e08094")), 22, 0.024, 3, 5, 1, 0.3, 1.7)
    return m


# --- out in space --------------------------------------------------------------------------------


@toy
def gantry() -> Model:
    m = Model("gantry", yaw=0)
    o = Mat("#a8481c", rough=0.6, metal=0.2, fuzz=0, stuff="metal")
    for s in (-1, 1):
        for z in (-0.16, 0.16):
            m.solid(R, o, rod([(s * 0.16, 0, z), (s * 0.16, 2.1, z)], 0.0135, 8, 1))
    for i in range(13):
        y = 0.03 + i * 0.172
        slabs(m, IRON, ((0, y, 0), (0.172, 0.005, 0.172)), soft=0.002)
        for z in (-0.16, 0.16):
            m.solid(R, o, rod([(-0.16, y + 0.05, z), (0.16, y + 0.05, z)], 0.004, 6, 1))
        if i < 12:
            f = 1 if i % 2 else -1
            m.solid(R, o, rod([(-0.16 * f, y, 0.16), (0.16 * f, y + 0.172, 0.16)], 0.007, 6, 1), rod([(-0.16, y, -0.16 * f), (-0.16, y + 0.172, 0.16 * f)], 0.007, 6, 1), rod([(0.16, y, 0.16 * f), (0.16, y + 0.172, -0.16 * f)], 0.007, 6, 1))
            m.solid(R, STEEL, rod([(-0.1 * f, y, 0.0), (0.1 * f, y + 0.172, 0.0)], 0.012, 6, 1))
    for y in (1.05, 1.6):
        for z in (-0.045, 0.045):
            m.solid(R, STEEL, rod([(-0.14, y, z), (-0.58, y, z)], 0.008, 7, 1), rod([(-0.14, y + 0.07, z), (-0.58, y + 0.07, z)], 0.005, 6, 1))
        slabs(m, STEEL, ((-0.36, y, 0), (0.22, 0.005, 0.045)), soft=0.001)
        for x in np.linspace(-0.56, -0.18, 6):
            m.solid(R, STEEL, rod([(x, y, 0.045), (x, y + 0.07, 0.045)], 0.003, 5, 1))
    m.solid(R, IRON, rod([(0, 2.1, 0), (0, 2.18, 0)], 0.006, 6, 1))
    m.solid(R, Mat("#ff4a34", rough=0.2, glow=0.9, fuzz=0), sphere(0.02, 12).moved((0, 2.19, 0)))
    m.solid(R, RUBBER, rod([(0.12, 0.05, 0.17), (0.13, 1.0, 0.18), (-0.1, 1.5, 0.18), (-0.42, 1.45, 0.05)], 0.009, 7, 20))
    return m


@toy
def gas_dome() -> Model:
    m = Model("gas-dome", yaw=0)
    white = paintwork("#d8d8d2", 0.4)
    m.solid(R, white, sphere(0.3, 40).moved((0, 0.36, 0)))
    m.solid(R, IRON, ring(0.302, 0.006, 44, 7).moved((0, 0.36, 0)))
    for i in range(10):
        a = i * 2 * math.pi / 10
        m.solid(R, white, rod([(math.sin(a) * 0.285, 0.31, math.cos(a) * 0.285), (math.sin(a) * 0.3, 0, math.cos(a) * 0.3)], 0.0095, 8, 1))
        m.solid(R, STEEL, rod([(math.sin(a) * 0.29, 0.26, math.cos(a) * 0.29), (math.sin(a + 0.628) * 0.299, 0.02, math.cos(a + 0.628) * 0.299)], 0.003, 5, 1))
    m.solid(R, STEEL, cylinder(0.05, 0.03, 0.006, 20).moved((0, 0.67, 0)), rod([(0.02, 0.68, 0.02), (0.2, 0.62, 0.2), (0.26, 0.4, 0.24), (0.28, 0.0, 0.27)], 0.008, 8, 18))
    return m


@toy
def crater() -> Model:
    m, c = prop("crater", 130, 3600, 0.05)
    c.ring(R, (0, -0.02, 0), 0.31, 0.095, Mat("#8a8884", rough=0.95, fuzz=0, stuff="regolith"))
    c.disc(R, (0, -0.012, 0), 0.31, 0.03, 0.02, Mat("#6c6a67", rough=0.95, fuzz=0, stuff="regolith"))
    c.weather(0.026, 6, 3, 4)
    c.cut(lambda p: p[:, 1] - 0.002, 0.004)
    r = np.random.default_rng(3)
    for i in range(46):
        a, q, s = r.uniform(0, 6.28), r.uniform(0.3, 0.42), r.uniform(0.005, 0.02)
        m.solid(R, Mat("#7c7a76", rough=0.95, fuzz=0, stuff="regolith"), sphere((s, s * 0.7, s), 6).moved((math.cos(a) * q, 0.07 - 0.12 * abs(q - 0.33), math.sin(a) * q)))
    return m


def motes(m: Model, at: np.ndarray, size: np.ndarray, mats: Sequence[Mat], bone: str = R) -> None:
    """Hundreds of points of light."""
    base = sphere(1, 5)
    for g, mat in enumerate(mats):
        who = np.arange(len(at)) % len(mats) == g
        p, s = at[who], size[who]
        v = (p[:, None] + base.v[None] * s[:, None, None]).reshape(-1, 3)
        f = (base.f[None] + (np.arange(len(p)) * len(base.v))[:, None, None]).reshape(-1, 3)
        m.solid(bone, mat, Solid(v.astype(F), np.tile(base.n, (len(p), 1)), f))


@toy
def galaxy() -> Model:
    m = Model("galaxy", yaw=0)
    r = np.random.default_rng(7)
    n = 620
    arm, t = r.integers(0, 2, n), r.random(n) ** 0.8
    a = arm * math.pi + t * 5.2 + r.normal(0, 0.28, n)
    q = 0.06 + t * 0.62 + r.normal(0, 0.03, n)
    at = np.stack([np.cos(a) * q, np.sin(a) * q * 0.68, r.normal(0, 0.02, n)], axis=1)
    size = 0.0035 + 0.011 * r.random(n) ** 5 + 0.003 * (1 - t)
    motes(m, at, size, [Mat(h, rough=0.4, glow=g, fuzz=0) for h, g in (("#ffe8c8", 1.0), ("#c4d8ff", 0.95), ("#ffd0c0", 0.9), ("#e4dcff", 0.95), ("#ffffff", 1.0))])
    core = r.normal(0, 1, (150, 3)) * vec((0.055, 0.038, 0.02))
    motes(m, core, r.uniform(0.004, 0.012, 150), [Mat("#fff0d0", rough=0.4, glow=1.0, fuzz=0)])
    m.solid(R, Mat("#ffe0b0", rough=0.4, glow=0.95, fuzz=0), sphere((0.05, 0.036, 0.02), 16))
    m.traits["turns"] = "z"
    return m


@toy
def comet() -> Model:
    m = Model("comet", yaw=0)
    m.solid(R, Mat("#fff8e8", rough=0.4, glow=1.0, fuzz=0), sphere(0.034, 16))
    r = np.random.default_rng(3)
    n = 520
    t = r.random(n) ** 1.5
    spread_ = 0.012 + 0.07 * t
    at = np.stack([t * 0.85, t * 0.36 + r.normal(0, 1, n) * spread_ * 0.5, r.normal(0, 1, n) * spread_ * 0.4], axis=1)
    motes(m, at, 0.009 * (1 - t) ** 0.6 * r.uniform(0.3, 1, n) + 0.0015, [Mat("#cfe4ff", rough=0.4, glow=0.9, fuzz=0), Mat("#fff4e0", rough=0.4, glow=0.95, fuzz=0)])
    return m


def _planet(name: str, bands: Sequence[str], rough_: float, ring_: str | None = None, seed: int = 0) -> Model:
    """A gas giant: bands of cloud, torn into eddies where they meet."""
    m = Model(name, yaw=0)
    ball_ = sphere(0.26, 72)
    p = ball_.v / 0.26
    swirl = noise(p * vec((1.6, 3.4, 1.6)), 2.2, seed, 4)
    lat = p[:, 1] * 4.4 + 0.42 * swirl + 0.1 * noise(p, 9, seed + 2, 3)
    colours = np.array([Mat(h).rgb for h in bands])
    u = np.clip((np.sin(lat * 1.9 + seed) * 0.5 + 0.5) * 0.65 + (np.sin(lat * 4.7 + 1) * 0.5 + 0.5) * 0.35, 0, 0.999) * (len(bands) - 1)
    i = u.astype(int)
    tone = colours[i] * (1 - (u - i))[:, None] + colours[np.minimum(i + 1, len(bands) - 1)] * (u - i)[:, None]
    tone *= (1 - 0.25 * np.abs(p[:, 1:2]) ** 3) * (1 + 0.05 * swirl[:, None])
    ball_.tone = tone.astype(F)
    m.solid(R, Mat("#ffffff", rough=rough_, glow=0.1, fuzz=0.3), ball_)
    if ring_:
        hue = np.array(Mat(ring_).rgb)
        for q in np.linspace(0.33, 0.46, 14):
            shade_ = 0.45 + 0.65 * abs(math.sin(q * 61))
            if 0.405 < q < 0.418:
                continue
            m.solid(R, Mat("#ffffff", rough=0.8, glow=0.1, fuzz=0), lathe([(q + 0.0085, 0), (q, 0.0004)], 64, 40).toned(hue * shade_).moved((0, 0, 0), (18, 0, 16)))
    return m


@toy
def planet_pink() -> Model:
    return _planet("planet-pink", ("#7c4a48", "#b87868", "#d8a890", "#e8ccb4", "#a86458"), 0.9, seed=2)


@toy
def planet_teal() -> Model:
    return _planet("planet-teal", ("#2c5c74", "#4c8898", "#8cb8bc", "#c0d8d4", "#3c7488"), 0.9, "#c8b490", seed=5)


@toy
def planet_violet() -> Model:
    return _planet("planet-violet", ("#3c3464", "#5c5488", "#8478a8", "#a8a0c4", "#4c4474"), 0.9, seed=8)


# --- indoors and at play -------------------------------------------------------------------------


@toy
def slide() -> Model:
    m, c = prop("slide", 130, 3000, 0.01)
    red, blue = Mat("#a82820", rough=0.3, fuzz=0, stuff="plain"), paintwork("#2c5c84", 0.4)
    for sx in (-1, 1):
        for z in (-0.18, 0.18):
            slabs(m, OAK, ((-0.42 + sx * 0.18, 0.62, z), (0.02, 0.62, 0.02)))
    for i in range(6):
        slabs(m, PINE_WOOD, ((-0.6 + i * 0.073, 0.72, 0), (0.034, 0.012, 0.21)))
    for s in (-1, 1):
        for z in (-0.18, 0.18):
            slabs(m, OAK, ((-0.42, 0.9, z), (0.19, 0.012, 0.01))) if s > 0 else None
    gable(m, c, (-0.42, 1.24, 0), (0.2, 0.002, 0.2), 0.22, OAK, boards("#7c3428", along="x"), 0.07, 0.012)
    c.tube(R, [(-0.2, 0.74, 0), (0.05, 0.62, 0.02), (0.38, 0.24, 0.06), (0.66, 0.08, 0.1), (0.84, 0.07, 0.12)], 0.14, red, 20)
    c.cut(lambda p: d_tube(p, [(-0.24, 0.86, 0), (0.05, 0.74, 0.02), (0.38, 0.36, 0.06), (0.66, 0.2, 0.1), (0.95, 0.19, 0.12)], 0.142), 0.006)
    _ladder_to(m, (-0.42, 0.02, 0.42), (-0.42, 0.76, 0.21), 0.11, 7, blue)
    return m


def d_tube(p: np.ndarray, points: Sequence[Vec], r: float) -> np.ndarray:
    path = curve(points, 14)
    d = np.full(len(p), np.inf, dtype=F)
    for a, b in zip(path[:-1], path[1:]):
        d = np.minimum(d, d_limb(p, a, b, r, r))
    return d


def _ladder_to(m: Model, a: Vec, b: Vec, wide: float, rungs: int, mat: Mat) -> None:
    a, b = vec(a), vec(b)
    for s in (-1, 1):
        m.solid(R, mat, rod([a + vec((s * wide, 0, 0)), b + vec((s * wide, 0, 0))], 0.012, 9, 1))
    for i in range(rungs):
        m.solid(R, mat, cylinder(0.0095, wide, 0.003, 10, "x").moved(a + (b - a) * (i + 0.5) / rungs))


@toy
def swing() -> Model:
    m = Model("swing", yaw=0)
    green = paintwork("#2c5c50", 0.42)
    for s in (-1, 1):
        for z in (-1, 1):
            m.solid(R, green, rod([(s * 0.62, -0.02, z * 0.26), (s * 0.55, 1.05, 0)], 0.0185, 12, 1))
        m.solid(R, green, rod([(s * 0.592, 0.4, -0.16), (s * 0.592, 0.4, 0.16)], 0.011, 9, 1))
    m.solid(R, green, rod([(-0.6, 1.05, 0), (0.6, 1.05, 0)], 0.021, 12, 1))
    for x in (-0.25, 0.25):
        for s in (-1, 1):
            for i in range(26):  # Chain.
                m.solid(R, STEEL, ring(0.0095, 0.0024, 10, 5, "z" if i % 2 else "x").moved((x + s * 0.1, 1.02 - i * 0.026, 0), None, (1, 1.45, 1)))
        slabs(m, OAK, ((x, 0.35, 0), (0.13, 0.01, 0.055)), soft=0.006)
    return m


SCOOPS = ("#c8848c", "#e4d4ac", "#5c3c28", "#a8bc94")


def scoop(m: Model, at: Vec, r: float, hexed: str, seed: int) -> None:
    c = m.clay(k=0.01, detail=60, tris=1100)
    ice = Mat(hexed, rough=0.42, fuzz=0, stuff="coral")
    c.ball(R, at, r, ice)
    c.ring(R, vec(at) - vec((0, r * 0.45, 0)), r * 0.86, r * 0.2, ice, k=r * 0.2)
    c.weather(r * 0.1, 3.2 / r, seed, 3, True)


@toy
def ice_cream_cart() -> Model:
    m, c = prop("ice-cream-cart", 120, 1500, 0.002)
    teal = Mat("#4c7c74", rough=0.45, fuzz=0, stuff="planks")
    c.box(R, (0, 0.42, 0), (0.42, 0.22, 0.24), 0.012, teal)
    slabs(m, SASH, ((0, 0.655, 0), (0.45, 0.016, 0.27)), ((0, 0.24, 0.243), (0.42, 0.016, 0.006)), ((0, 0.6, 0.243), (0.42, 0.016, 0.006)))
    for s in (-1, 1):
        for z in (-0.22, 0.22):
            m.solid(R, BRASS, rod([(s * 0.4, 0.66, z), (s * 0.4, 1.24, z)], 0.0085, 10, 1))
    n = 16
    for i in range(n):
        x = -0.47 + (i + 0.5) * 0.94 / n
        cloth_ = fabric("#b84c50" if i % 2 else "#ece2cc")
        for s in (-1, 1):
            m.solid(R, cloth_, block((0.47 / n, 0.003, 0.155), 0.001).moved((x, 1.285, s * 0.145), (s * 16, 0, 0)))
            m.solid(R, cloth_, lathe([(0, 0), (0.47 / n, 0.045)], 14, 60).moved((x, 1.196, s * 0.295), None, (1, 1, 0.1)))
    for x in (-0.24, 0.24):
        for s in (-1, 1):
            z = s * 0.26
            m.solid(R, DARK_OAK, ring(0.165, 0.012, 40, 8, "z").moved((x, 0.18, z)), cylinder(0.026, 0.02, 0.005, 16, "z").moved((x, 0.18, z)), *(rod([(x, 0.18, z), (x + math.cos(a) * 0.16, 0.18 + math.sin(a) * 0.16, z)], 0.0055, 6, 1) for a in np.linspace(0, math.pi * 2, 13)[:-1]))
            m.solid(R, IRON, ring(0.176, 0.004, 40, 6, "z").moved((x, 0.18, z)))
    for i, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
        m.solid(R, STEEL, lathe([(0.0, 0), (0.078, 0), (0.084, 0.03), (0.076, 0.03), (0.07, 0.006), (0, 0.006)], 28, 40).moved((x, 0.67, 0.05)))
        scoop(m, (x, 0.72, 0.05), 0.062, SCOOPS[i], i)
    m.solid(R, BRASS, sphere(0.03, 16).moved((0.36, 0.73, -0.1)), rod([(0.36, 0.67, -0.1), (0.36, 0.72, -0.1)], 0.006, 7, 1))
    return m


@toy
def railing() -> Model:
    m = Model("railing", yaw=0)
    iron = Mat("#2c3c48", rough=0.42, metal=0.35, fuzz=0, stuff="metal")
    for i in range(13):
        x = -0.48 + i * 0.08
        m.solid(R, iron, rod([(x, 0.02, 0), (x, 0.37, 0)], 0.0052, 7, 1), sphere(0.0095, 8).moved((x, 0.21, 0)))
    for y in (0.07, 0.35, 0.385):
        m.solid(R, iron, rod([(-0.52, y, 0), (0.52, y, 0)], 0.0075, 8, 1))
    for x in (-0.51, 0.51):
        m.solid(R, iron, lathe([(0, 0), (0.026, 0), (0.026, 0.02), (0.016, 0.03), (0.014, 0.39), (0.022, 0.4), (0.014, 0.41), (0.024, 0.435), (0.014, 0.458), (0, 0.462)], 18, 34).moved((x, -0.005, 0)))
    return m


@toy
def bookshelf() -> Model:
    m = Model("bookshelf", yaw=0)
    flat = Mat("#94683e", rough=0.5, fuzz=0, stuff="wood", along="x")
    slabs(m, OAK, ((-0.53, 0.62, 0), (0.018, 0.62, 0.15)), ((0.53, 0.62, 0), (0.018, 0.62, 0.15)), ((0, 0.62, -0.14), (0.52, 0.62, 0.008)))
    slabs(m, flat, *(((0, y, 0), (0.52, 0.013, 0.148)) for y in (0.05, 0.43, 0.83)), ((0, 1.238, 0), (0.565, 0.015, 0.16)), ((0, 0.018, 0.0), (0.55, 0.02, 0.15)))
    hues = ("#7c2820", "#b08430", "#2c4c64", "#3c5c40", "#5c3c5c", "#8c5428", "#c8bca0", "#28343c")
    r = np.random.default_rng(3)
    for row, y in enumerate((0.063, 0.443)):
        x = -0.505
        i = row * 3
        while x < (0.46 if row else 0.12):
            w, h, d = r.uniform(0.009, 0.021), r.uniform(0.22, 0.32), r.uniform(0.09, 0.115)
            cloth_ = Mat(hues[int(r.integers(8))], rough=0.7, fuzz=0, stuff="cloth")
            slabs(m, cloth_, ((x + w, y + h / 2, 0.02), (w, h / 2, d)), soft=0.003)
            slabs(m, GOLD, ((x + w, y + h * 0.78, 0.02 + d), (w * 0.82, 0.0025, 0.0006)), ((x + w, y + h * 0.22, 0.02 + d), (w * 0.82, 0.0025, 0.0006)), soft=0.0002)
            slabs(m, Mat("#e4d8bc", rough=0.9, fuzz=0, stuff="paper"), ((x + w, y + h / 2 + 0.0006, 0.018), (w * 0.82, h / 2 - 0.004, d - 0.002)), soft=0.001)
            x += w * 2 + 0.0015
            i += 1
    # A tin globe, some blocks, a ball and a fern.
    m.solid(R, Mat("#b04030", rough=0.3, fuzz=0, stuff="leather"), sphere(0.095, 26).moved((-0.32, 0.938, 0.02)))
    for x, y, a, hexed in ((0.02, 0.892, 6, "#3c6c8c"), (0.17, 0.892, -14, "#c89438"), (0.09, 0.985, 20, "#a43c30")):
        slabs(m, Mat(hexed, rough=0.5, fuzz=0, stuff="wood"), ((x, y, 0.02), (0.048, 0.048, 0.048), (0, a, 0)), soft=0.006)
    m.solid(R, BRASS, lathe([(0, 0), (0.05, 0), (0.05, 0.01), (0.01, 0.02), (0.008, 0.05), (0, 0.05)], 22, 40).moved((0.38, 0.843, 0.02)), ring(0.082, 0.004, 32, 6, "z").moved((0.38, 0.972, 0.02), (0, 0, 20)))
    m.solid(R, Mat("#3c6478", rough=0.35, fuzz=0, stuff="plaster"), sphere(0.074, 24).moved((0.38, 0.972, 0.02)))
    m.solid(R, TERRACOTTA, lathe([(0, 0), (0.055, 0), (0.074, 0.1), (0.082, 0.1), (0.082, 0.12), (0.06, 0.12), (0.06, 0.1), (0, 0.1)], 26, 40).moved((-0.28, 1.253, 0)))
    for i in range(12):
        a = i * 2.4
        rib, green = frond((-0.28, 1.36, 0), (math.cos(a), 1.3 - 0.06 * i, math.sin(a) * 0.8 + 0.2), 0.24, 13, 0.8, 0.6, i, 0.32, 0.3)
        m.solid(R, STEM, rib)
        m.solid(R, SUMMER, green)
    for x, z in ((0.32, 0.03),):
        b_ = wool("#8c6440", 0.0)
        c = m.clay(k=0.012, detail=70, tris=1300)
        for at, q in (((x, 0.15, z), (0.066, 0.075, 0.056)), ((x, 0.265, z + 0.01), 0.055), ((x - 0.042, 0.31, z), 0.02), ((x + 0.042, 0.31, z), 0.02), ((x - 0.05, 0.09, z + 0.05), 0.026), ((x + 0.05, 0.09, z + 0.05), 0.026), ((x, 0.252, z + 0.055), 0.022)):
            c.ball(R, at, q, b_)
        for s in (-1, 1):
            m.solid(R, NOSE, sphere(0.006, 8).moved((x + s * 0.02, 0.28, z + 0.06)))
        m.solid(R, NOSE, sphere((0.008, 0.006, 0.005), 8).moved((x, 0.26, z + 0.077)))
    return m


def _drape(m: Model, s: int, mat: Mat, seed: int) -> None:
    """A curtain: heavy cloth in deep folds, tied back at the waist."""
    t, u = np.linspace(0, 1, 26), np.linspace(0, 1, 40)
    uu, tt = np.meshgrid(u, t, indexing="ij")
    y = 1.35 - 1.2 * tt
    tied = np.exp(-(((tt - 0.62) / 0.13) ** 2))
    left, wide = 0.42 + 0.24 * tied, 0.42 - 0.28 * tied
    x = s * (left + uu * wide)
    z = 0.085 + 0.03 * np.sin(uu * 34 + seed) * (1 - 0.35 * tied) + 0.012 * np.sin(uu * 71 + tt * 3) + 0.03 * tied
    v = np.stack([x, y, z], axis=-1).reshape(-1, 3)
    f = np.array([q for a in range(39) for b in range(25) for q in ((a * 26 + b, (a + 1) * 26 + b, a * 26 + b + 1), (a * 26 + b + 1, (a + 1) * 26 + b, (a + 1) * 26 + b + 1))])
    n = np.zeros_like(v)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], face)
    n *= np.sign(n[:, 2:3] + 1e-9)
    m.solid(R, mat, Solid(v.astype(F), unit(n).astype(F), f))
    m.solid(R, Mat("#b89450", rough=0.8, fuzz=0, stuff="thatch", along="x"), rod([(s * 0.62, 0.6, 0.15), (s * 0.73, 0.585, 0.165), (s * 0.84, 0.62, 0.1)], 0.011, 8, 10))


def _pane(name: str, frame: Mat, night: bool) -> Model:
    m = Model(name, yaw=0)
    # The view: sky and hills, or a night full of stars, seen through old glass.
    g = 34
    u, t = np.meshgrid(np.linspace(-1, 1, g), np.linspace(0, 1, g), indexing="ij")
    v = np.stack([u * 0.56, 0.22 + t, np.full_like(u, -0.03)], axis=-1).reshape(-1, 3)
    f = np.array([q for a in range(g - 1) for b in range(g - 1) for q in ((a * g + b, (a + 1) * g + b, a * g + b + 1), (a * g + b + 1, (a + 1) * g + b, (a + 1) * g + b + 1))])
    hill = 0.3 + 0.1 * np.sin(u * 2.6 + 1) + 0.05 * np.sin(u * 7) + 0.02 * np.sin(u * 23)
    if night:
        top, low, land = vec((0.03, 0.05, 0.13)), vec((0.13, 0.17, 0.32)), vec((0.02, 0.04, 0.05))
    else:
        top, low, land = vec((0.36, 0.56, 0.82)), vec((0.82, 0.88, 0.92)), vec((0.36, 0.46, 0.22))
    sky = low + (top - low) * np.clip(t[..., None] * 1.3 - 0.35, 0, 1)
    if not night:
        puff_ = np.clip(noise(np.stack([u * 1.4, t * 3, 0 * u], axis=-1).reshape(-1, 3), 1.6, 3, 4).reshape(g, g) * 2.4, 0, 1)[..., None] * np.clip(t[..., None] * 3 - 1.4, 0, 1)
        sky = sky + (vec((1, 1, 1)) - sky) * puff_ * 0.8
    tone = np.where((t < hill)[..., None], land * (0.8 + 0.5 * t[..., None] / 0.4), sky)
    m.solid(R, Mat("#ffffff", rough=0.06, glow=0.6 if not night else 0.55, fuzz=0), Solid(v.astype(F), np.tile(vec((0, 0, 1)), (len(v), 1)), f, tone.reshape(-1, 3).astype(F)))
    if night:
        r = np.random.default_rng(5)
        at = np.stack([r.uniform(-0.55, 0.55, 90), 0.22 + r.uniform(0.42, 0.99, 90), np.full(90, -0.027)], axis=1)
        motes(m, at, 0.0015 + 0.004 * r.random(90) ** 4, [Mat("#fff8e8", rough=0.4, glow=1.0, fuzz=0)])
        m.solid(R, Mat("#ece4d0", rough=0.9, glow=0.85, fuzz=0, stuff="regolith"), sphere((0.09, 0.09, 0.01), 26).moved((0.3, 0.95, -0.02)))
    flat = Mat(frame.hex, rough=frame.rough, fuzz=0, stuff="wood", along="x")
    slabs(m, flat, ((0, 0.2, 0), (0.62, 0.03, 0.035)), ((0, 1.235, 0), (0.62, 0.03, 0.035)), ((0, 0.72, 0), (0.56, 0.011, 0.014)), ((0, 0.158, 0.055), (0.69, 0.014, 0.085)))
    slabs(m, frame, ((-0.59, 0.72, 0), (0.03, 0.51, 0.035)), ((0.59, 0.72, 0), (0.03, 0.51, 0.035)), ((0, 0.72, 0), (0.014, 0.5, 0.016)), ((-0.29, 0.72, 0), (0.008, 0.5, 0.012)), ((0.29, 0.72, 0), (0.008, 0.5, 0.012)))
    for s in (-1, 1):
        _drape(m, s, fabric("#34486c" if night else "#c08c3c"), 3 + s)
    m.solid(R, BRASS, rod([(-0.88, 1.36, 0.08), (0.88, 1.36, 0.08)], 0.0115, 12, 1), sphere(0.024, 14).moved((-0.89, 1.36, 0.08)), sphere(0.024, 14).moved((0.89, 1.36, 0.08)))
    return m


@toy
def window_day() -> Model:
    return _pane("window-day", SASH, False)


@toy
def window_night() -> Model:
    return _pane("window-night", SASH, True)


@toy
def cushions() -> Model:
    m, c = prop("cushions", 130, 5600, 0.004)
    for i, (x, y, z, tilt, mat) in enumerate(((-0.3, 0.13, 0, 0, fabric("#c08c3c")), (0.12, 0.12, 0.05, 8, knitted("#3c6c64")), (-0.1, 0.32, -0.04, -14, fabric("#a85058")), (0.42, 0.14, -0.02, 62, knitted("#4c6484")))):
        at, rot = vec((x, y, z)), (0, i * 24, tilt)

        def pillow(p: np.ndarray, at=at, rot=rot) -> np.ndarray:
            q = (p - at) @ turn(rot)
            e = np.clip(1 - (np.abs(q[:, 0]) / 0.225) ** 3, 0, 1) * np.clip(1 - (np.abs(q[:, 2]) / 0.19) ** 3, 0, 1)
            return (np.abs(q[:, 1]) - 0.105 * e**0.45 - 0.004) * 0.6 + 0.4 * np.maximum(np.maximum(np.abs(q[:, 0]) - 0.225, np.abs(q[:, 2]) - 0.19), 0)

        c._add([(R, mat, pillow)], None, at - 0.27, at + 0.27)
    c.weather(0.008, 9, 3, 3)
    c.cut(lambda p: p[:, 1], 0.004)
    return m


@toy
def blocks() -> Model:
    m = Model("blocks", yaw=0)
    for i, (x, y, z, a, hexed) in enumerate(((-0.12, 0.085, 0, 10, "#a4382c"), (0.09, 0.085, 0.03, -14, "#34648c"), (0.0, 0.255, 0.0, 24, "#c8963c"), (0.28, 0.085, -0.03, 32, "#4c7c4c"))):
        way = turn((0, a, 0))
        wood_ = Mat("#c89c64", rough=0.55, fuzz=0, stuff="wood")
        m.solid(R, wood_, block((0.08, 0.08, 0.08), 0.009, 2).moved((x, y, z), way))
        ink = Mat(hexed, rough=0.5, fuzz=0, stuff="wood")
        for n, rot in (((0, 0, 1), (0, 0, 0)), ((1, 0, 0), (0, 90, 0)), ((0, 1, 0), (-90, 0, 0)), ((-1, 0, 0), (0, -90, 0))):
            face = way @ turn(rot)
            for s in (-1, 1):
                m.solid(R, ink, block((0.062, 0.0045, 0.0012), 0.0004).moved(vec((x, y, z)) + face @ vec((0, s * 0.058, 0.0802)), face), block((0.0045, 0.062, 0.0012), 0.0004).moved(vec((x, y, z)) + face @ vec((s * 0.058, 0, 0.0802)), face))
            m.solid(R, ink, *(block(q, 0.0004).moved(vec((x, y, z)) + face @ vec(o), face @ turn((0, 0, w))) for q, o, w in (((0.006, 0.036, 0.0014), (-0.012, 0, 0.0804), -18), ((0.006, 0.036, 0.0014), (0.012, 0, 0.0804), 18), ((0.013, 0.005, 0.0014), (0, -0.008, 0.0804), 0))))
    return m


@toy
def bed() -> Model:
    m, c = prop("bed", 140, 5600, 0.02)
    flat = Mat("#94683e", rough=0.5, fuzz=0, stuff="wood", along="x")
    for x, h in ((-0.8, 0.5), (0.8, 0.3)):
        for z in (-0.41, 0.41):
            m.solid(R, OAK, lathe([(0, 0), (0.026, 0), (0.034, 0.08), (0.03, 0.12), (0.032, h * 1.7), (0.04, h * 1.8), (0.026, h * 1.88), (0.042, h * 2.0), (0.026, h * 2.1), (0, h * 2.12)], 20, 34).moved((x, 0, z)))
        slabs(m, Mat("#94683e", rough=0.5, fuzz=0, stuff="planks"), ((x, h * 1.1, 0), (0.014, h * 0.62, 0.39)))
    slabs(m, flat, ((0, 0.24, 0.41), (0.79, 0.05, 0.014)), ((0, 0.24, -0.41), (0.79, 0.05, 0.014)))
    linen, blanket = fabric("#e8e2d4"), knitted("#34507c")
    c.box(R, (0, 0.37, 0), (0.75, 0.085, 0.4), 0.05, linen)
    c.box(R, (-0.56, 0.5, 0), (0.15, 0.07, 0.29), 0.065, linen, (0, 0, 14), k=0.002)
    c.box(R, (0.17, 0.4, 0), (0.62, 0.105, 0.45), 0.07, blanket, k=0.002)
    c.box(R, (-0.42, 0.49, 0), (0.06, 0.028, 0.44), 0.024, linen, k=0.002)
    c.weather(0.016, 5.5, 3, 4)
    for x in np.linspace(-0.4, 0.75, 9):
        c.patch(lambda p, x=x: np.maximum(np.maximum(np.abs(p[:, 0] - x) - 0.009, -0.38 - p[:, 0]), 0.3 - p[:, 1]), knitted("#c4b48c"))
    return m


@toy
def bedside() -> Model:
    m = Model("bedside", yaw=0)
    flat = Mat("#94683e", rough=0.45, fuzz=0, stuff="wood", along="x")
    slabs(m, OAK, ((0, 0.27, 0), (0.21, 0.21, 0.18)))
    for x in (-0.19, 0.19):
        for z in (-0.16, 0.16):
            m.solid(R, OAK, rod([(x, 0.07, z), (x, 0.0, z)], [0.018, 0.012], 10, 2))
    slabs(m, flat, ((0, 0.495, 0), (0.245, 0.012, 0.215)))
    for y in (0.36, 0.18):
        slabs(m, flat, ((0, y, 0.184), (0.18, 0.074, 0.006)), soft=0.004)
        m.solid(R, BRASS, sphere(0.015, 14).moved((0, y, 0.206)), rod([(0, y, 0.188), (0, y, 0.204)], 0.005, 8, 1))
    for y, a, hexed, w in ((0.522, 14, "#7c2c24", 0.11), (0.55, -10, "#c0943c", 0.095)):
        cloth_ = Mat(hexed, rough=0.7, fuzz=0, stuff="cloth")
        slabs(m, Mat("#e4d8bc", rough=0.9, fuzz=0, stuff="paper"), ((-0.03, y, 0.02), (w - 0.004, 0.0105, 0.076), (0, a, 0)), soft=0.001)
        slabs(m, cloth_, ((-0.03, y + 0.012, 0.02), (w, 0.0015, 0.08), (0, a, 0)), ((-0.03, y - 0.012, 0.02), (w, 0.0015, 0.08), (0, a, 0)), soft=0.0006)
        m.solid(R, cloth_, block((0.002, 0.0135, 0.08), 0.001).moved(vec((-0.03, y, 0.02)) + turn((0, a, 0)) @ vec((-w, 0, 0)), (0, a, 0)))
    # A candle in a dish.
    m.solid(R, BRASS, lathe([(0, 0), (0.046, 0), (0.052, 0.012), (0.046, 0.012), (0.04, 0.004), (0.014, 0.004), (0.014, 0.02), (0, 0.02)], 26, 40).moved((0.15, 0.508, 0.09)))
    m.solid(R, Mat("#ece0c4", rough=0.4, fuzz=0, stuff="skin"), cylinder(0.011, 0.034, 0.003, 14).moved((0.15, 0.554, 0.09)))
    m.solid(R, Mat("#ffd070", rough=0.4, glow=1.0, fuzz=0), lathe([(0, 0), (0.0055, 0.006), (0.0045, 0.014), (0, 0.027)], 12, 80).moved((0.15, 0.592, 0.09)))
    return m


@toy
def lockers() -> Model:
    m = Model("lockers", yaw=0)
    red, dark = paintwork("#8c2018", 0.45), Mat("#2c1410", rough=0.8, fuzz=0)
    for i in range(4):
        x = -0.48 + i * 0.32
        slabs(m, red, ((x, 0.55, 0), (0.156, 0.55, 0.16)), ((x, 0.55, 0.163), (0.142, 0.52, 0.006)), soft=0.004)
        for y in (0.9, 0.925, 0.95, 0.975, 0.2, 0.225, 0.25):
            slabs(m, dark, ((x, y, 0.1695), (0.062, 0.0045, 0.0012)), soft=0.0005)
        slabs(m, STEEL, ((x + 0.11, 0.57, 0.174), (0.011, 0.035, 0.005)))
        slabs(m, Mat("#e4dcc8", rough=0.8, fuzz=0, stuff="paper"), ((x, 1.03, 0.1695), (0.04, 0.012, 0.001)), soft=0.0004)
        for y in (0.15, 0.95):
            m.solid(R, STEEL, rod([(x - 0.143, y - 0.03, 0.166), (x - 0.143, y + 0.03, 0.166)], 0.005, 7, 1))
        # A helmet on top of each.
        c = m.clay(k=0.012, detail=70, tris=1100)
        yellow = Mat("#c89018", rough=0.34, fuzz=0, stuff="leather")
        c.ball(R, (x, 1.13, 0), (0.098, 0.1, 0.11), yellow)
        c.disc(R, (x, 1.128, -0.01), 0.135, 0.006, 0.005, yellow)
        c.cut(lambda p: p[:, 1] - 1.12, 0.003)
        m.solid(R, yellow, rod([(x, 1.19, 0.085), (x, 1.236, 0.02), (x, 1.215, -0.07)], 0.0085, 8, 8))
        m.solid(R, BRASS, sphere((0.026, 0.032, 0.007), 14).moved((x, 1.176, 0.1), (-34, 0, 0)))
    return m


@toy
def garage() -> Model:
    m, c = prop("garage", 120, 1200, 0.002)
    c.box(R, (0, 0.95, 0), (1.0, 0.95, 0.09), 0.006, BRICK)
    c.cut(lambda p: d_box(p, (0, 0.62, 0), (0.76, 0.68, 0.3), 0.01), 0.002)
    slabs(m, LIME, ((0, 1.33, 0.092), (0.82, 0.035, 0.012)), *(((s * 0.79, 0.65, 0.092), (0.03, 0.65, 0.012)) for s in (-1, 1)), ((0, 1.88, 0.0), (1.02, 0.024, 0.11)))
    red = paintwork("#a01c14", 0.32)
    for i in range(7):
        slabs(m, red, ((0, 0.093 + i * 0.178, 0), (0.75, 0.085, 0.024)), soft=0.005)
        for x in (-0.56, -0.19, 0.19, 0.56):
            if i == 4:
                slabs(m, SASH, ((x, 0.093 + i * 0.178, 0.026), (0.155, 0.062, 0.004)), soft=0.002)
                slabs(m, PANE, ((x, 0.093 + i * 0.178, 0.03), (0.142, 0.05, 0.003)), soft=0.001)
            else:
                slabs(m, red, ((x, 0.093 + i * 0.178, 0.027), (0.155, 0.056, 0.005)), soft=0.005)
    slabs(m, STEEL, ((0, 0.14, 0.036), (0.07, 0.009, 0.01)))
    slabs(m, red, ((0, 1.54, 0.098), (0.62, 0.09, 0.012)))
    slabs(m, BRASS, *(((0, 1.54 + s * 0.083, 0.111), (0.6, 0.003, 0.002)) for s in (-1, 1)), soft=0.001)
    m.solid(R, BRASS, sphere((0.062, 0.062, 0.02), 24).moved((0, 1.54, 0.112)))
    for s in (-1, 1):
        m.solid(R, IRON, rod([(s * 0.89, 1.2, 0.09), (s * 0.89, 1.24, 0.15), (s * 0.89, 1.18, 0.17)], 0.007, 7, 6))
        m.solid(R, LAMP, sphere((0.028, 0.034, 0.028), 14).moved((s * 0.89, 1.145, 0.17)))
    return m


@toy
def firepole_ring() -> Model:
    """The hole in the ceiling that the pole comes through."""
    m = Model("firepole-ring", yaw=0)
    m.solid(R, BRASS, ring(0.35, 0.022, 48, 12).moved((0, 0.03, 0)))
    m.solid(R, RUBBER, ring(0.352, 0.03, 48, 10).moved((0, -0.012, 0)))
    flat = Mat("#8c6440", rough=0.6, fuzz=0, stuff="planks", along="x")
    m.solid(R, flat, lathe([(0.36, -0.03), (0.62, -0.03), (0.62, 0.03), (0.36, 0.03), (0.36, -0.03)], 48))
    return m


@toy
def signpost() -> Model:
    m = Model("signpost", yaw=0)
    c = m.clay(k=0.002, detail=110, tris=1500)
    flat = Mat("#a48860", rough=0.85, fuzz=0, stuff="wood", along="x")
    c.box(R, (0, 0.4, 0), (0.028, 0.41, 0.028), 0.006, OLD_WOOD, (0, 8, 1))
    for y, s, tilt in ((0.67, 1, -3), (0.49, -1, 2.5)):
        c.slab(R, (0, y, 0.038), np.array([(-0.2 * s, -0.052), (0.2 * s, -0.052), (0.29 * s, 0), (0.2 * s, 0.052), (-0.2 * s, 0.052)], dtype=F)[::s], 0.01, flat, (0, 0, tilt), soft=0.003)
        ink = Mat("#3c2c20", rough=0.8, fuzz=0)
        r = np.random.default_rng(int(y * 100))
        for i in range(8):  # Lettering, worn away by the weather.
            x = -0.15 + i * 0.038
            slabs(m, ink, ((x, y + 0.002 - x * math.tan(math.radians(-tilt)), 0.0485), (0.0025, 0.017, 0.0006), (0, 0, r.uniform(-12, 12))), ((x + 0.007, y + r.choice([-0.012, 0.0, 0.014]) - x * math.tan(math.radians(-tilt)), 0.0485), (0.008, 0.0022, 0.0006)), soft=0.0002)
        for x in (-0.012, 0.012):
            m.solid(R, IRON, sphere((0.004, 0.004, 0.002), 7).moved((x, y, 0.05)))
    c.weather(0.0035, 18, 2, 3, True)
    m.solid(R, SUMMER, blades(scatter(16, 0.05, 0.05, 2, -0.01), np.random.default_rng(1).uniform(0.05, 0.13, 16), 0.005, 0.7, 4, 3))
    return m


@toy
def pond_edge() -> Model:
    r = np.random.default_rng(2)
    spots = [(math.sin(a) * 0.3 * r.uniform(0.92, 1.08), 0.01, math.cos(a) * 0.3 * r.uniform(0.92, 1.08), r.uniform(0.05, 0.095)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    return _stones("pond-edge", (GREY, PALE_GREY, DARK_GREY), spots, 3400, 5)
