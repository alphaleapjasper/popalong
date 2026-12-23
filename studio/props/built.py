"""Houses, barns, bridges, rockets on their pads, and furniture."""
from nature import *  # noqa: F403
from nature import _stones
from workshop import toy

CREAM, WHITE, RED, ROOF = clay("#fff3d9"), clay("#fffaf0"), clay("#e2453a"), clay("#d9694a")
WOOD, DARK_WOOD, SLATE = clay("#b97a48"), clay("#8a5533"), clay("#5f6f96")


def slabs(m: Model, mat: Mat, *boxes: tuple[Vec, Vec] | tuple[Vec, Vec, Vec], soft: float = 0.012) -> None:
    for box in boxes:
        m.solid(R, mat, block(box[1], soft).moved(box[0], box[2] if len(box) > 2 else None))


def gable(c: Clay, at: Vec, half: Vec, rise: float, walls: Mat, roof: Mat, over: float = 0.07, thick: float = 0.045) -> None:
    """A little house: walls with a pitched roof whose ridge runs front to back."""
    x, y, z = at
    w, h, d = half
    shape = np.array([(-w, -h), (w, -h), (w, h), (0, h + rise), (-w, h)], dtype=F)
    c.slab(R, (x, y, z), shape, d, walls, soft=0.02, k=0.004)
    slope = math.atan2(rise, w)
    long = math.hypot(rise, w) / 2 + over * 0.7
    for s in (-1, 1):
        centre = vec((x + s * (w / 2 + over * 0.3), y + h + rise / 2 - over * 0.3 * math.tan(slope) + thick * 0.7, z))
        c.box(R, centre, (long, thick, d + over), thick * 0.9, roof, (0, 0, -s * math.degrees(slope)), k=0.01)


def side_gable(c: Clay, at: Vec, half: Vec, rise: float, walls: Mat, roof: Mat, over: float = 0.07, thick: float = 0.045) -> None:
    """The same, with the roof sloping towards the reader."""
    x, y, z = at
    w, h, d = half
    shape = np.array([(-d, -h), (d, -h), (d, h), (0, h + rise), (-d, h)], dtype=F)
    c.slab(R, (x, y, z), shape, w, walls, (0, 90, 0), soft=0.02, k=0.004)
    slope = math.atan2(rise, d)
    long = math.hypot(rise, d) / 2 + over * 0.7
    for s in (-1, 1):
        centre = vec((x, y + h + rise / 2 - over * 0.3 * math.tan(slope) + thick * 0.7, z + s * (d / 2 + over * 0.3)))
        c.box(R, centre, (w + over, thick, long), thick * 0.9, roof, (s * math.degrees(slope), 0, 0), k=0.01)


def door(m: Model, at: Vec, half: tuple[float, float], mat: Mat) -> None:
    x, y, z = at
    m.solid(R, WHITE, block((half[0] + 0.025, half[1] + 0.025, 0.014), 0.01).moved((x, y, z)))
    m.solid(R, mat, block((half[0], half[1], 0.02), 0.01).moved((x, y - 0.012, z + 0.006)))
    m.solid(R, GOLD, sphere(0.015, 8).moved((x + half[0] * 0.65, y - half[1] * 0.05, z + 0.032)))


def tiles(c: Clay, mat: Mat, step: float = 0.1) -> None:
    c.patch(lambda p: np.abs(((p[:, 1] / step) % 1) - 0.5) * step - step * 0.42, mat)


# --- the farm ------------------------------------------------------------------------------------


@toy
def barn() -> Model:
    m, c = prop("barn", 118, 3600, 0.004)
    red = clay("#d8483c")
    w, h = 0.62, 0.42
    shape = np.array([(-w, 0), (w, 0), (w, h * 1.45), (w * 0.62, h * 2.25), (0, h * 2.65), (-w * 0.62, h * 2.25), (-w, h * 1.45)], dtype=F)
    c.slab(R, (0, 0, 0), shape, 0.5, red, soft=0.02)
    for x0, y0, x1, y1 in ((w, h * 1.45, w * 0.62, h * 2.25), (w * 0.62, h * 2.25, 0, h * 2.65)):
        for s in (-1, 1):
            mid = vec((s * (x0 + x1) / 2, (y0 + y1) / 2 + 0.035, 0))
            c.box(R, mid, (math.hypot(x1 - x0, y1 - y0) / 2 + 0.045, 0.04, 0.58), 0.035, SLATE, (0, 0, s * math.degrees(math.atan2(y1 - y0, x1 - x0)) + (0 if s > 0 else 0)), k=0.01)
    slabs(m, WHITE, ((0, 0.31, 0.505), (0.31, 0.31, 0.012)))
    slabs(m, red, ((-0.145, 0.3, 0.512), (0.135, 0.28, 0.012)), ((0.145, 0.3, 0.512), (0.135, 0.28, 0.012)))
    for s in (-1, 1):
        for t in (-1, 1):
            slabs(m, WHITE, ((s * 0.145, 0.3, 0.522), (0.3, 0.018, 0.01), (0, 0, t * 64)))
        slabs(m, WHITE, ((s * 0.62, 0.3, 0.5), (0.025, 0.3, 0.02)))
    slabs(m, WHITE, ((0, 0.84, 0.505), (0.13, 0.11, 0.012)))
    slabs(m, clay("#5a3030"), ((0, 0.84, 0.512), (0.1, 0.08, 0.012)))
    return m


@toy
def silo() -> Model:
    m = Model("silo", yaw=0)
    grey = shiny("#c9d3e2")
    m.solid(R, grey, lathe([(0, 0), (0.25, 0), (0.25, 1.2), (0.24, 1.24), (0.18, 1.38), (0.08, 1.47), (0, 1.49)], 28, 46))
    for y in (0.3, 0.6, 0.9, 1.2):
        m.solid(R, STEEL, ring(0.252, 0.014, 28, 7).moved((0, y, 0)))
    return m


@toy
def coop() -> Model:
    m, c = prop("coop", 104, 2600, 0.004)
    gable(c, (0, 0.72, 0), (0.42, 0.24, 0.36), 0.32, clay("#f7c46a"), ROOF)
    for y in (0.62, 0.74, 0.86):
        c.patch(lambda p, y=y: np.maximum(np.abs(p[:, 1] - y) - 0.005, 0.3 - p[:, 2]), clay("#d9a24a"))
    for sx in (-1, 1):
        for z in (-0.26, 0.28):
            slabs(m, DARK_WOOD, ((sx * 0.34, 0.24, z), (0.03, 0.25, 0.03)))
    m.solid(R, clay("#5a3830"), cylinder(0.13, 0.012, 0.004, 20, "z").moved((0, 0.7, 0.365)))
    m.solid(R, WHITE, ring(0.135, 0.018, 24, 7, "z").moved((0, 0.7, 0.37)))
    slabs(m, WOOD, ((0, 0.27, 0.62), (0.1, 0.014, 0.36), (42, 0, 0)))
    for i in range(5):
        slabs(m, DARK_WOOD, ((0, 0.07 + i * 0.1, 0.83 - i * 0.11), (0.1, 0.012, 0.012), (42, 0, 0)))
    window(m, (0.27, 0.78, 0.365), 0.07)
    return m


@toy
def windmill() -> Model:
    m, c = prop("windmill", 104, 2600, 0.01)
    c.limb(R, (0, 0.05, 0), (0, 1.15, 0), 0.4, 0.25, CREAM)
    c.cut(lambda p: p[:, 1], 0.01)
    c.limb(R, (0, 1.24, 0), (0, 1.5, 0), 0.29, 0.03, ROOF)
    door(m, (0, 0.24, 0.385), (0.1, 0.18), clay("#4f8fb5"))
    window(m, (0, 0.72, 0.305), 0.08)
    m.solid(R, DARK_WOOD, cylinder(0.05, 0.1, 0.02, 14, "z").moved((0, 1.12, 0.32)))
    return m


@toy
def windmill_sails() -> Model:
    m = Model("windmill-sails", yaw=0)
    for i in range(4):
        way = turn((0, 0, i * 90 + 20))
        m.solid(R, DARK_WOOD, block((0.018, 0.4, 0.014), 0.008).moved(way @ vec((0, 0.42, 0)), way))
        m.solid(R, clay("#fff6e4"), block((0.075, 0.3, 0.008), 0.006).moved(way @ vec((0.08, 0.5, 0)), way))
        for y in (0.3, 0.44, 0.58, 0.72):
            m.solid(R, DARK_WOOD, block((0.082, 0.007, 0.014), 0.004).moved(way @ vec((0.08, y, 0)), way))
    m.solid(R, DARK_WOOD, sphere(0.06, 12))
    m.traits["turns"] = "z"
    return m


def _fence(name: str, mat: Mat, pointed: bool) -> Model:
    m = Model(name, yaw=0)
    c = m.clay(k=0.004, detail=72, tris=760)
    if pointed:
        for i in range(6):
            x = -0.375 + i * 0.15
            c.slab(R, (x, 0, 0), np.array([(-0.045, 0), (0.045, 0), (0.045, 0.33), (0, 0.4), (-0.045, 0.33)], dtype=F), 0.017, mat, soft=0.01)
        for y in (0.11, 0.26):
            c.box(R, (0, y, -0.025), (0.46, 0.022, 0.014), 0.01, mat)
    else:
        for x in (-0.4, 0.4):
            c.box(R, (x, 0.2, 0), (0.042, 0.21, 0.042), 0.02, mat)
        for y, tilt in ((0.14, 1.5), (0.29, -1.5)):
            c.box(R, (0, y, 0.01), (0.48, 0.034, 0.02), 0.016, mat, (0, 0, tilt))
    return m


@toy
def fence() -> Model:
    return _fence("fence", clay("#c08a58"), False)


@toy
def fence_picket() -> Model:
    return _fence("fence-picket", clay("#fffaf0"), True)


@toy
def haybale() -> Model:
    m, c = prop("haybale", 64, 900, 0.01)
    straw = Mat("#f0c65a", rough=0.95, fuzz=0.7)
    c.disc(R, (0, 0.2, 0), 0.2, 0.17, 0.03, straw, rot=(90, 0, 0))
    for r in (0.06, 0.12):
        c.patch(lambda p, r=r: np.maximum(np.abs(np.hypot(p[:, 0], p[:, 1] - 0.2) - r) - 0.009, 0.14 - np.abs(p[:, 2])), clay("#d9a23e"))
    return m


@toy
def bunting() -> Model:
    m = Model("bunting", yaw=0)
    c = m.clay(k=0.004, detail=110, tris=1300)
    line = lambda x: 0.0 + 0.26 * x * x  # noqa: E731
    m.solid(R, WHITE, rod([(x, line(x), 0) for x in np.linspace(-1, 1, 13)], 0.009, 6, 24))
    for i in range(9):
        x = -0.88 + i * 0.22
        c.slab(R, (x, line(x), 0), np.array([(-0.085, 0), (0.085, 0), (0, -0.19)], dtype=F), 0.01, clay(("#ef4a42", "#ffc93a", "#46a0ea", "#5fbf6a", "#ff8fb0")[i % 5]), (0, 0, math.degrees(math.atan(0.52 * x))), soft=0.007)
    m.traits["sways"] = 0.05
    return m


# --- the town ------------------------------------------------------------------------------------


def _townhouse(name: str, wall: str, roof: str, doors: str, w: float, h: float, shop: str | None = None, side: bool = False) -> Model:
    m, c = prop(name, 100, 1700, 0.004)
    (side_gable if side else gable)(c, (0, h / 2, 0), (w, h / 2, 0.26), 0.26 if not side else 0.2, clay(wall), clay(roof))
    c.box(R, (w * 0.5, h + 0.24, -0.08), (0.055, 0.14, 0.055), 0.01, clay("#c9705a"), k=0.004)
    for y in np.arange(0.62 if shop else 0.24, h - 0.02, 0.36):
        for s in (-1, 1):
            if y < 0.3 and s < 0:
                continue
            window(m, (s * w * 0.48, y, 0.262), 0.085)
            slabs(m, clay(doors), ((s * w * 0.48, y - 0.11, 0.285), (0.085, 0.016, 0.026)))
    if shop:
        door(m, (-w * 0.55, 0.19, 0.262), (0.075, 0.16), clay(doors))
        slabs(m, Mat("#ffe9b0", rough=0.2, glow=0.4, fuzz=0), ((w * 0.28, 0.2, 0.262), (w * 0.55, 0.12, 0.012)))
        for i in range(6):
            slabs(m, clay(shop) if i % 2 else WHITE, ((-w * 0.83 + (i + 0.5) * w * 1.66 / 6, 0.4, 0.34), (w * 0.138, 0.014, 0.1), (28, 0, 0)), soft=0.008)
    else:
        door(m, (-w * 0.48, 0.2, 0.262), (0.08, 0.17), clay(doors))
    return m


@toy
def house_red() -> Model:
    return _townhouse("house-red", "#f08a72", "#c9503c", "#4f9f8f", 0.34, 1.12)


@toy
def house_blue() -> Model:
    return _townhouse("house-blue", "#7fc0e0", "#4f7fb0", "#ef6a4a", 0.32, 1.3, shop="#ef6a4a")


@toy
def house_yellow() -> Model:
    return _townhouse("house-yellow", "#ffd274", "#d9694a", "#4f8fd0", 0.38, 0.98, side=True)


@toy
def house_green() -> Model:
    return _townhouse("house-green", "#a5d8a0", "#d98a4a", "#d9566a", 0.33, 1.2, shop="#5fae6a")


@toy
def house_pink() -> Model:
    return _townhouse("house-pink", "#ffb0b8", "#8f6ab0", "#4f7fb0", 0.35, 1.06, side=True)


@toy
def clock_tower() -> Model:
    m, c = prop("clock-tower", 110, 1900, 0.004)
    c.box(R, (0, 0.75, 0), (0.21, 0.76, 0.21), 0.02, CREAM)
    c.box(R, (0, 1.5, 0), (0.25, 0.035, 0.25), 0.02, clay("#e8c98a"))
    c._add([(R, SLATE, lambda p: np.maximum((np.maximum(np.abs(p[:, 0]), np.abs(p[:, 2])) - 0.24 * (1 - (p[:, 1] - 1.53) / 0.62)) * 0.9, 1.53 - p[:, 1]))], None, (-0.26, 1.5, -0.26), (0.26, 2.16, 0.26))
    m.solid(R, WHITE, cylinder(0.15, 0.02, 0.008, 26, "z").moved((0, 1.24, 0.21)))
    m.solid(R, GOLD, ring(0.15, 0.018, 26, 8, "z").moved((0, 1.24, 0.228)))
    slabs(m, INK, ((0, 1.285, 0.234), (0.01, 0.055, 0.005)), ((0.035, 1.235, 0.234), (0.045, 0.009, 0.005)), soft=0.003)
    door(m, (0, 0.2, 0.212), (0.085, 0.17), DARK_WOOD)
    window(m, (0, 0.76, 0.212), 0.1)
    m.solid(R, GOLD, sphere(0.032, 10).moved((0, 2.16, 0)))
    return m


@toy
def lamppost() -> Model:
    m = Model("lamppost", yaw=0)
    iron = shiny("#3f4a66")
    m.solid(R, iron, lathe([(0, 0), (0.075, 0), (0.075, 0.03), (0.035, 0.08), (0.02, 0.14), (0.018, 0.78), (0.045, 0.8), (0.05, 0.82), (0, 0.82)], 14, 40), lathe([(0.095, 0.985), (0.03, 1.05), (0.012, 1.09), (0, 1.1)], 14, 40), cylinder(0.095, 0.008, 0.004, 14).moved((0, 0.985, 0)))
    m.solid(R, Mat("#fff0b8", rough=0.2, glow=0.48, fuzz=0), lathe([(0.05, 0.82), (0.082, 0.975), (0, 0.98)], 14))
    return m


@toy
def viaduct() -> Model:
    m, c = prop("viaduct", 96, 2600, 0.004)
    stone, line = clay("#e6c48e"), clay("#c79d64")
    c.box(R, (0, 0.72, 0), (2.75, 0.72, 0.2), 0.02, stone)
    for i in range(5):
        x = -2.2 + i * 1.1
        c.cut(lambda p, x=x: np.minimum(d_limb(p * vec((1, 1, 0)), (x, 0.0, 0), (x, 0.72, 0), 0.42, 0.42), 1), 0.004)
        for a in np.linspace(0, math.pi, 9):
            slabs(m, line, ((x + math.cos(a) * 0.46, 0.72 + math.sin(a) * 0.46, 0.2), (0.055, 0.035, 0.02), (0, 0, math.degrees(a))))
    c.box(R, (0, 1.44, 0), (2.8, 0.04, 0.26), 0.02, line)
    for y in (0.95, 1.18, 1.31):
        c.patch(lambda p, y=y: np.maximum(np.abs(p[:, 1] - y) - 0.005, 0.15 - p[:, 2]), line)
    slabs(m, STEEL, ((0, 1.495, 0.11), (2.75, 0.016, 0.014)), ((0, 1.495, -0.11), (2.75, 0.016, 0.014)))
    return m


@toy
def crane() -> Model:
    m = Model("crane", yaw=0)
    y = shiny("#ffc42e")

    def truss(a: Vec, b: Vec, wide: float, count: int) -> None:
        a, b = vec(a), vec(b)
        up = abs(b[1] - a[1]) > abs(b[0] - a[0])
        ex, ez = (vec((wide, 0, 0)) if up else vec((0, wide, 0))), vec((0, 0, wide))
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.solid(R, y, rod([a + ex * sx + ez * sz, b + ex * sx + ez * sz], 0.014, 5, 2))
        for i in range(count):
            p, q = a + (b - a) * i / count, a + (b - a) * (i + 1) / count
            f = 1 if i % 2 else -1
            m.solid(R, y, rod([p + ex * f + ez, q - ex * f + ez], 0.01, 5, 2))

    truss((0, 0.06, 0), (0, 1.9, 0), 0.075, 11)
    truss((-0.45, 1.95, 0), (1.25, 1.95, 0), 0.055, 12)
    slabs(m, clay("#8f8a94"), ((0, 0.04, 0), (0.2, 0.05, 0.2)), ((-0.42, 1.86, 0), (0.12, 0.1, 0.1)))
    slabs(m, y, ((0.06, 1.76, 0.1), (0.09, 0.1, 0.08)))
    slabs(m, GLASS, ((0.09, 1.77, 0.175), (0.07, 0.06, 0.012)))
    m.solid(R, y, rod([(0, 2.0, 0), (0, 2.28, 0)], 0.022, 6, 2))
    m.solid(R, STEEL, rod([(0, 2.27, 0), (1.2, 2.0, 0)], 0.007, 5, 2), rod([(0, 2.27, 0), (-0.42, 2.0, 0)], 0.007, 5, 2), rod([(0.95, 1.9, 0), (0.95, 1.2, 0)], 0.007, 5, 2))
    m.solid(R, RED, rod([(0.95, 1.2, 0), (0.95, 1.12, 0), (1.0, 1.06, 0), (0.94, 1.02, 0)], 0.02, 7, 8))
    return m


@toy
def brickwork() -> Model:
    """A house that is only half built."""
    m, c = prop("brickwork", 116, 3000, 0.004)
    brick, mortar = clay("#dd7a52"), clay("#f0c9a8")
    c.box(R, (0, 0.6, 0), (0.7, 0.6, 0.3), 0.01, brick)
    for x, y, w, h in ((-0.36, 0.4, 0.13, 0.17), (0.32, 0.33, 0.13, 0.34), (0.36, 0.92, 0.12, 0.14), (-0.1, 0.88, 0.1, 0.14)):
        c.cut(lambda p, x=x, y=y, w=w, h=h: d_box(p, (x, y, 0.2), (w, h, 0.4), 0.005), 0.004)
    for x, y in ((-0.62, 1.12), (-0.42, 1.2), (0.12, 1.14), (0.66, 1.05)):
        c.cut(lambda p, x=x, y=y: d_box(p, (x, y, 0), (0.12, 0.17, 0.5), 0.005), 0.004)
    for i in range(12):
        c.patch(lambda p, i=i: np.maximum(np.abs(p[:, 1] - i * 0.1) - 0.006, 0.25 - p[:, 2]), mortar)
    for s in (-1, 0, 1):
        m.solid(R, STEEL, rod([(s * 0.75, 0, 0.42), (s * 0.75, 1.3, 0.42)], 0.016, 7, 2))
    for y in (0.62, 1.12):
        slabs(m, WOOD, ((0, y, 0.44), (0.86, 0.02, 0.1)))
    return m


@toy
def cone() -> Model:
    m = Model("cone", yaw=0)
    o = shiny("#ff7f2e")
    m.solid(R, o, block((0.11, 0.014, 0.11), 0.01).moved((0, 0.014, 0)), cylinder(0.075, 0.125, 0.01, 18, top=0.02).moved((0, 0.15, 0)))
    m.solid(R, WHITE, cylinder(0.062, 0.026, 0.002, 18, top=0.05).moved((0, 0.15, 0)))
    return m


@toy
def sandpile() -> Model:
    m, c = prop("sandpile", 72, 1000, 0.12)
    sand = Mat("#f0c878", rough=0.95, fuzz=0.6)
    c.limb(R, (0, 0, 0), (0, 0.4, 0), 0.5, 0.05, sand)
    c.limb(R, (0.42, 0, 0.08), (0.4, 0.2, 0.06), 0.3, 0.05, sand)
    c.cut(lambda p: p[:, 1], 0.01)
    return m


def _tower(name: str, wall: str, trim: str, w: float, h: float) -> Model:
    m, c = prop(name, 100, 900, 0.004)
    c.box(R, (0, h / 2, 0), (w, h / 2, 0.24), 0.03, clay(wall))
    c.box(R, (0, h, 0), (w + 0.03, 0.035, 0.27), 0.02, clay(trim))
    c.box(R, (w * 0.3, h + 0.1, 0), (0.09, 0.09, 0.09), 0.02, clay(trim))
    lit = Mat("#ffeaa8", rough=0.2, glow=0.45, fuzz=0)
    for y in np.arange(0.26, h - 0.08, 0.2):
        for x in np.linspace(-w * 0.62, w * 0.62, 3):
            slabs(m, lit, ((x, y, 0.24), (w * 0.2, 0.06, 0.012)), soft=0.006)
    return m


@toy
def tower_blue() -> Model:
    return _tower("tower-blue", "#6fb4e0", "#3f7fb8", 0.27, 1.75)


@toy
def tower_coral() -> Model:
    return _tower("tower-coral", "#ff9f84", "#d9694a", 0.25, 1.45)


@toy
def tower_yellow() -> Model:
    return _tower("tower-yellow", "#ffd274", "#e0a03a", 0.29, 1.95)


@toy
def fire_station() -> Model:
    m, c = prop("fire-station", 124, 3000, 0.004)
    c.box(R, (0, 0.42, 0), (0.85, 0.42, 0.36), 0.02, CREAM)
    c.box(R, (0, 0.87, 0), (0.9, 0.05, 0.42), 0.03, RED)
    c.box(R, (0.72, 0.85, 0.02), (0.21, 0.86, 0.25), 0.02, CREAM)
    c._add([(R, RED, lambda p: np.maximum((np.maximum(np.abs(p[:, 0] - 0.72), np.abs(p[:, 2] - 0.02)) - 0.27 * (1 - (p[:, 1] - 1.7) / 0.4)) * 0.8, 1.7 - p[:, 1]))], None, (0.44, 1.68, -0.26), (1.0, 2.12, 0.3))
    slabs(m, WHITE, ((-0.24, 0.33, 0.365), (0.43, 0.33, 0.014)))
    for i in range(5):
        slabs(m, RED, ((-0.24, 0.07 + i * 0.12, 0.38), (0.39, 0.052, 0.012)))
    for x in (-0.44, -0.24, -0.04):
        slabs(m, GLASS, ((x, 0.44, 0.394), (0.07, 0.04, 0.008)))
    slabs(m, RED, ((-0.24, 0.735, 0.38), (0.4, 0.05, 0.016)))
    door(m, (0.72, 0.21, 0.275), (0.09, 0.18), RED)
    window(m, (0.72, 0.8, 0.275), 0.1)
    window(m, (0.72, 1.32, 0.275), 0.1, round_=True)
    m.solid(R, STEEL, rod([(0.72, 2.08, 0.02), (0.72, 2.42, 0.02)], 0.011, 6, 2))
    slabs(m, RED, ((0.84, 2.34, 0.02), (0.11, 0.06, 0.006)))
    return m


@toy
def control_tower() -> Model:
    m = Model("control-tower", yaw=0)
    m.solid(R, WHITE, lathe([(0, 0), (0.17, 0), (0.12, 0.12), (0.1, 0.9), (0.2, 1.05), (0.25, 1.08), (0, 1.08)], 20, 30), lathe([(0, 1.33), (0.32, 1.33), (0.33, 1.38), (0.2, 1.44), (0, 1.46)], 20, 30))
    m.solid(R, Mat("#8fd0ee", rough=0.08, glow=0.45, fuzz=0), lathe([(0.25, 1.08), (0.3, 1.33)], 10))
    m.solid(R, STEEL, rod([(0, 1.45, 0), (0, 1.72, 0)], 0.011, 6, 2))
    m.solid(R, Mat("#ff5a4a", rough=0.2, glow=0.8), sphere(0.03, 8).moved((0, 1.73, 0)))
    slabs(m, WHITE, ((0.5, 0.18, 0), (0.42, 0.18, 0.2)))
    slabs(m, clay("#5fa8d8"), ((0.5, 0.2, 0.205), (0.36, 0.07, 0.01)), ((0.5, 0.385, 0), (0.45, 0.03, 0.24)))
    return m


# --- the countryside -----------------------------------------------------------------------------


@toy
def cottage() -> Model:
    m, c = prop("cottage", 104, 2600, 0.05)
    thatch = Mat("#dfae58", rough=0.95, fuzz=0.7)
    c.box(R, (0, 0.27, 0), (0.48, 0.28, 0.32), 0.04, clay("#fff0d4"), k=0.004)
    c.limb(R, (-0.42, 0.74, 0), (0.42, 0.74, 0), 0.16, 0.16, thatch, k=0.004)
    for s in (-1, 1):
        c.box(R, (0, 0.63, s * 0.22), (0.58, 0.08, 0.24), 0.07, thatch, (s * 44, 0, 0))
    c.box(R, (0.32, 0.98, -0.02), (0.065, 0.16, 0.065), 0.02, clay("#c97a5a"), k=0.01)
    door(m, (0, 0.19, 0.325), (0.085, 0.165), clay("#5f9fb5"))
    for s in (-1, 1):
        window(m, (s * 0.29, 0.29, 0.325), 0.082)
        for i in range(3):
            m.solid(R, clay(("#ff8fb0", "#ffc93a", "#ffffff")[i]), sphere(0.03, 7).moved((s * 0.29 + (i - 1) * 0.055, 0.185, 0.36)))
    return m


@toy
def villa() -> Model:
    m, c = prop("villa", 104, 2400, 0.004)
    stone = clay("#eccf9c")
    side_gable(c, (0, 0.34, 0), (0.46, 0.34, 0.3), 0.24, stone, ROOF)
    c.box(R, (0.3, 0.98, -0.05), (0.07, 0.15, 0.07), 0.02, stone)
    tiles(c, clay("#c2563c"), 0.09)
    c.patches[-1].region = lambda p: np.maximum(np.abs(((p[:, 1] / 0.075) % 1) - 0.5) * 0.075 - 0.03, 0.72 - p[:, 1])
    door(m, (-0.16, 0.22, 0.305), (0.1, 0.2), clay("#6f9f5a"))
    window(m, (0.22, 0.4, 0.305), 0.1)
    for i in range(6):
        c.ball(R, (-0.42 + i * 0.03, 0.12 + i * 0.1, 0.31), 0.065, LEAFY if i % 2 else DEEP, k=0.03)
    return m


@toy
def church() -> Model:
    m, c = prop("church", 104, 2000, 0.004)
    gable(c, (0.2, 0.28, 0), (0.28, 0.28, 0.3), 0.26, WHITE, SLATE)
    c.box(R, (-0.22, 0.5, 0.05), (0.16, 0.5, 0.17), 0.015, WHITE)
    c._add([(R, SLATE, lambda p: np.maximum((np.maximum(np.abs(p[:, 0] + 0.22), np.abs(p[:, 2] - 0.05)) - 0.2 * (1 - (p[:, 1] - 1.0) / 0.62)) * 0.9, 1.0 - p[:, 1]))], None, (-0.44, 0.98, -0.18), (0.0, 1.64, 0.28))
    door(m, (-0.22, 0.17, 0.225), (0.07, 0.145), DARK_WOOD)
    window(m, (-0.22, 0.72, 0.225), 0.07, round_=True)
    window(m, (0.22, 0.3, 0.305), 0.09)
    return m


@toy
def bridge() -> Model:
    m, c = prop("bridge", 110, 2600, 0.03)
    stone = (clay("#cdb79a"), clay("#bda487"), clay("#dcc9ae"))
    for i, a in enumerate(np.linspace(math.pi, 0, 15)):
        c.box(R, (math.cos(a) * 0.8, 0.02 + math.sin(a) * 0.42, 0), (0.13, 0.13, 0.26), 0.05, stone[i % 3], (0, 0, math.degrees(a) - 90))
        for s in (-1, 1):
            c.box(R, (math.cos(a) * 0.86, 0.17 + math.sin(a) * 0.44, s * 0.24), (0.075, 0.09, 0.045), 0.035, stone[(i + 1) % 3], (0, 0, math.degrees(a) - 90))
    c.cut(lambda p: p[:, 1], 0.01)
    return m


@toy
def castle() -> Model:
    m, c = prop("castle", 110, 2600, 0.004)
    wall = clay("#ecd9f0")
    c.box(R, (0, 0.24, 0), (0.5, 0.24, 0.22), 0.015, wall)
    for x, h, r in ((-0.5, 0.62, 0.13), (0.5, 0.72, 0.13), (-0.14, 0.9, 0.12), (0.2, 0.78, 0.1)):
        c.disc(R, (x, h / 2, 0), r, h / 2, 0.012, wall)
        c._add([(R, clay("#e2607a"), lambda p, x=x, h=h, r=r: np.maximum((np.hypot(p[:, 0] - x, p[:, 2]) - (r + 0.04) * (1 - (p[:, 1] - h) / 0.32)) * 0.9, h - p[:, 1]))], None, (x - 0.2, h, -0.2), (x + 0.2, h + 0.34, 0.2))
        slabs(m, clay("#ffc93a"), ((x + 0.05, h + 0.37, 0), (0.05, 0.028, 0.005)), soft=0.004)
        window(m, (x, h * 0.72, r), 0.04)
    for i in range(7):
        c.box(R, (-0.36 + i * 0.12, 0.5, 0.18), (0.032, 0.04, 0.04), 0.008, wall)
    m.solid(R, DARK_WOOD, block((0.1, 0.13, 0.014), 0.01).moved((0.02, 0.13, 0.225)))
    return m


def _tent(name: str, a: str, b: str) -> Model:
    m, c = prop(name, 96, 2600, 0.01)
    p1, p2 = clay(a), clay(b)
    c._add([(R, p1, lambda p: np.maximum((np.hypot(p[:, 0], p[:, 2]) - np.interp(p[:, 1], [0, 0.42, 0.95], [0.4, 0.46, 0.02])) * 0.72, -p[:, 1]))], None, (-0.5, 0, -0.5), (0.5, 0.96, 0.5))
    c.patch(lambda p: (np.abs(((np.arctan2(p[:, 0], p[:, 2]) / (2 * np.pi) * 8) % 1) - 0.5) - 0.25) * np.maximum(np.hypot(p[:, 0], p[:, 2]), 0.03) * 0.78, p2)
    c.cut(lambda p: np.maximum(np.abs(p[:, 0]) - 0.11 * (1 - p[:, 1] / 0.4), 0.15 - p[:, 2]), 0.01)
    for i in range(16):
        t = i * math.pi / 8
        c.ball(R, (math.sin(t) * 0.45, 0.4, math.cos(t) * 0.45), (0.088, 0.055, 0.05), p1 if i % 2 else p2, (0, math.degrees(t), 0), k=0.004)
    m.solid(R, DARK_WOOD, rod([(0, 0.9, 0), (0, 1.12, 0)], 0.01, 6, 2))
    slabs(m, clay("#ffc93a"), ((0.07, 1.07, 0), (0.07, 0.036, 0.006)), soft=0.004)
    return m


@toy
def tent_red() -> Model:
    return _tent("tent-red", "#ef5a4c", "#fff6e4")


@toy
def tent_yellow() -> Model:
    return _tent("tent-yellow", "#ffc93a", "#fff6e4")


@toy
def race_arch() -> Model:
    m, c = prop("race-arch", 64, 900, 0.01)
    for s in (-1, 1):
        c.limb(R, (s * 0.75, 0, 0), (s * 0.75, 1.2, 0), 0.06, 0.06, WHITE)
        for i in range(6):
            c.patch(lambda p, i=i: np.abs(p[:, 1] - 0.1 - i * 0.22 - p[:, 0] * 0.3) - 0.05, RED, on=R)
        m.solid(R, GOLD, sphere(0.08, 12).moved((s * 0.75, 1.28, 0)))
    c.box(R, (0, 1.12, 0), (0.75, 0.15, 0.03), 0.02, RED)
    for i in range(12):
        for j in range(2):
            slabs(m, WHITE if (i + j) % 2 else INK, ((-0.605 + i * 0.11, 1.07 + j * 0.1, 0.034), (0.052, 0.047, 0.006)), soft=0.003)
    return m


@toy
def fountain() -> Model:
    m = Model("fountain", yaw=0)
    stone = clay("#e6d9c4")
    m.solid(R, stone, lathe([(0, 0), (0.62, 0), (0.64, 0.05), (0.62, 0.17), (0.64, 0.2), (0.56, 0.2), (0.54, 0.12), (0, 0.12)], 32, 40), lathe([(0.09, 0.1), (0.07, 0.4), (0.26, 0.5), (0.28, 0.54), (0.24, 0.54), (0, 0.49)], 24, 40), lathe([(0.04, 0.5), (0.035, 0.7), (0.12, 0.76), (0.1, 0.78), (0, 0.76)], 18, 40))
    m.solid(R, WATER, cylinder(0.55, 0.012, 0.004, 32).moved((0, 0.15, 0)), cylinder(0.24, 0.01, 0.004, 24).moved((0, 0.52, 0)))
    for i in range(8):
        a = i * math.pi / 4
        x, z = math.sin(a), math.cos(a)
        m.solid(R, WATER, rod([(0, 0.78, 0), (x * 0.1, 0.92, z * 0.1), (x * 0.24, 0.8, z * 0.24), (x * 0.36, 0.17, z * 0.36)], [0.014, 0.018, 0.016, 0.012], 6, 10))
    return m


@toy
def pergola() -> Model:
    """A frame for vines. Grapes hang underneath."""
    m, c = prop("pergola", 124, 4600, 0.03)
    for x in (-1.3, 1.3):
        for z in (-0.16, 0.16):
            slabs(m, WOOD, ((x, 1.05, z), (0.05, 1.05, 0.05)))
    slabs(m, WOOD, ((0, 2.12, 0.16), (1.55, 0.05, 0.04)), ((0, 2.12, -0.16), (1.55, 0.05, 0.04)))
    for i in range(7):
        slabs(m, DARK_WOOD, ((-1.35 + i * 0.45, 2.2, 0), (0.035, 0.035, 0.36)))
    for i in range(26):
        x = -1.5 + i * 0.12
        c.ball(R, (x, 2.24 + 0.05 * math.sin(i * 2.1), 0.16 * math.sin(i * 1.3)), (0.17, 0.11, 0.15), (LEAFY, GRASS, DEEP)[i % 3])
    for s in (-1, 1):
        for i in range(8):
            c.ball(R, (s * 1.3 + 0.08 * math.sin(i * 2), 0.3 + i * 0.24, 0.16 + 0.05 * math.cos(i * 2)), (0.12, 0.12, 0.1), (LEAFY, DEEP)[i % 2])
    return m


@toy
def vine_row() -> Model:
    m, c = prop("vine-row", 90, 1700, 0.03, 0.02)
    for x in (-0.5, 0, 0.5):
        c.limb(R, (x, 0, 0), (x, 0.4, 0), 0.03, 0.026, DARK_WOOD, k=0.004)
    for i in range(12):
        c.ball(R, (-0.6 + i * 0.11, 0.42 + 0.05 * math.sin(i * 2), 0.03 * math.sin(i * 3)), (0.12, 0.12, 0.11), (LEAFY, GRASS, DEEP)[i % 3])
    for x in (-0.36, 0.1, 0.42):
        for j in range(5):
            m.solid(R, Mat("#9450cc", rough=0.25), sphere(0.036, 7).moved((x + 0.03 * math.sin(j * 2.2), 0.34 - j * 0.026, 0.11 + 0.016 * math.cos(j * 2.2))))
    return m


@toy
def lighthouse() -> Model:
    m, c = prop("lighthouse", 104, 2400, 0.004)
    for i, r in enumerate((0.46, 0.34, 0.3)):
        c.box(R, (0.12 * (i - 1), 0.08, 0.1 * math.sin(i * 2)), (r, 0.16, r * 0.7), 0.1, clay(("#a89684", "#bdab98")[i % 2]), (0, i * 40, 0), k=0.04)
    c.limb(R, (0, 0.2, 0), (0, 1.15, 0), 0.2, 0.13, WHITE)
    for y in (0.42, 0.74, 1.04):
        c.patch(lambda p, y=y: np.maximum(np.abs(p[:, 1] - y) - 0.075, np.hypot(p[:, 0], p[:, 2]) - 0.26), RED)
    c.cut(lambda p: p[:, 1], 0.01)
    m.solid(R, clay("#3f4a66"), cylinder(0.19, 0.025, 0.01, 22).moved((0, 1.26, 0)))
    m.solid(R, Mat("#fff0a8", rough=0.15, glow=0.8, fuzz=0), cylinder(0.1, 0.09, 0.02, 18).moved((0, 1.36, 0)))
    m.solid(R, RED, lathe([(0.15, 1.45), (0.09, 1.54), (0, 1.6)], 20, 60))
    return m


# --- the garden ----------------------------------------------------------------------------------


@toy
def shed() -> Model:
    m, c = prop("shed", 96, 1900, 0.004)
    wall, line = clay("#8fb8c8"), clay("#739fb0")
    gable(c, (0, 0.36, 0), (0.38, 0.36, 0.3), 0.24, wall, ROOF)
    for x in np.arange(-0.3, 0.35, 0.1):
        c.patch(lambda p, x=x: np.maximum(np.maximum(np.abs(p[:, 0] - x) - 0.005, 0.26 - p[:, 2]), p[:, 1] - 0.9), line)
    door(m, (-0.1, 0.27, 0.305), (0.13, 0.25), clay("#5f8a9a"))
    window(m, (0.21, 0.42, 0.305), 0.075)
    return m


@toy
def greenhouse() -> Model:
    m = Model("greenhouse", yaw=0)
    w, h, d, rise = 0.6, 0.55, 0.36, 0.28
    glass = Mat("#cdeef5", rough=0.06, glow=0.12, fuzz=0)
    slabs(m, glass, ((0, h / 2, -d), (w, h / 2, 0.008)), ((-w, h / 2, 0), (0.008, h / 2, d)), ((w, h / 2, 0), (0.008, h / 2, d)))
    tilt = math.degrees(math.atan2(rise, d))
    long = math.hypot(rise, d) / 2
    slabs(m, glass, ((0, h + rise / 2, -d / 2), (w, 0.007, long), (-tilt, 0, 0)))
    frame = clay("#fffaf0")
    for x in np.linspace(-w, w, 5):
        for z in (-d, d):
            slabs(m, frame, ((x, h / 2, z), (0.018, h / 2, 0.018)))
        for s in (-1, 1):
            slabs(m, frame, ((x, h + rise / 2, s * d / 2), (0.016, 0.014, long), (s * tilt, 0, 0)))
    for y, z in ((0.02, d), (h, d), (h, -d), (h + rise, 0)):
        slabs(m, frame, ((0, y, z), (w + 0.02, 0.02, 0.02)))
    slabs(m, WOOD, ((0, 0.2, -0.05), (w * 0.88, 0.016, 0.16)))
    for i in range(6):
        x = -0.45 + i * 0.18
        m.solid(R, ROOF, cylinder(0.045, 0.045, 0.006, 12, top=0.056).moved((x, 0.26, -0.03)))
        m.solid(R, (LEAFY, GRASS)[i % 2], sphere(0.07, 9).moved((x, 0.36, -0.03)))
        m.solid(R, clay(("#ff8fb0", "#ffc93a", "#ef5a4c")[i % 3]), sphere(0.03, 7).moved((x + 0.02, 0.42, 0.02)))
    return m


@toy
def beanpoles() -> Model:
    m, c = prop("beanpoles", 100, 2400, 0.02, 0.02)
    for s in (-1, 1):
        for x in (-0.36, 0, 0.36):
            c.limb(R, (x, 0, s * 0.22), (x, 1.0, s * -0.04), 0.02, 0.018, WOOD, k=0.004)
    for i in range(22):
        x, t = -0.36 + 0.36 * (i % 3), i / 22
        c.ball(R, (x + 0.07 * math.sin(i * 2), 0.12 + t * 0.85, 0.2 - 0.2 * t + 0.03 * math.cos(i)), 0.075, (LEAFY, GRASS)[i % 2])
    for i in range(12):
        x, t = -0.36 + 0.36 * (i % 3), (i + 0.5) / 12
        m.solid(R, Mat("#ee3a30", rough=0.25), sphere(0.045, 8).moved((x + 0.09 * math.sin(i * 1.7), 0.15 + t * 0.7, 0.28 - 0.18 * t)))
    return m


@toy
def cabbage() -> Model:
    m, c = prop("cabbage", 52, 700, 0.008, 0.05)
    c.ball(R, (0, 0.09, 0), 0.085, clay("#b8e08a"))
    for i in range(8):
        a = i * math.pi / 4
        c.ball(R, (math.sin(a) * 0.09, 0.075, math.cos(a) * 0.09), (0.07, 0.08, 0.02), clay("#8fce6a" if i % 2 else "#74b858"), (-28, math.degrees(a), 0))
    return m


@toy
def flowerpot() -> Model:
    m, c = prop("flowerpot", 60, 900, 0.02, 0.05)
    m.solid(R, ROOF, lathe([(0, 0), (0.085, 0), (0.11, 0.16), (0.13, 0.16), (0.13, 0.21), (0, 0.21)], 18, 40))
    puffs(c, (LEAFY, GRASS), [(0, 0.27, 0, 0.12), (0.08, 0.3, 0, 0.08), (-0.08, 0.3, 0.02, 0.08)], 0.02)
    for i in range(6):
        a = i * 1.05
        m.solid(R, clay(("#ff8fb0", "#ffc93a", "#ffffff")[i % 3]), sphere(0.036, 7).moved((math.sin(a) * 0.1, 0.35 + 0.02 * (i % 2), math.cos(a) * 0.09)))
    return m


# --- out in space --------------------------------------------------------------------------------


@toy
def gantry() -> Model:
    m = Model("gantry", yaw=0)
    o = shiny("#ff8a3a")
    for s in (-1, 1):
        for z in (-0.16, 0.16):
            m.solid(R, o, rod([(s * 0.16, 0, z), (s * 0.16, 2.1, z)], 0.024, 6, 2))
    for i in range(7):
        y = 0.05 + i * 0.34
        slabs(m, clay("#d9702a"), ((0, y, 0), (0.18, 0.014, 0.18)))
        if i < 6:
            f = 1 if i % 2 else -1
            m.solid(R, o, rod([(-0.16 * f, y, 0.16), (0.16 * f, y + 0.34, 0.16)], 0.014, 5, 2), rod([(-0.16, y, -0.16 * f), (-0.16, y + 0.34, 0.16 * f)], 0.014, 5, 2))
    for y in (1.05, 1.6):
        slabs(m, STEEL, ((-0.36, y, 0), (0.22, 0.03, 0.05)))
    m.solid(R, Mat("#ff5a4a", rough=0.2, glow=0.85), sphere(0.045, 10).moved((0, 2.17, 0)))
    return m


@toy
def gas_dome() -> Model:
    m = Model("gas-dome", yaw=0)
    m.solid(R, WHITE, sphere(0.3, 22).moved((0, 0.36, 0)))
    m.solid(R, shiny("#ff8a3a"), ring(0.302, 0.016, 26, 7).moved((0, 0.36, 0)))
    for i in range(5):
        a = i * 2 * math.pi / 5
        m.solid(R, STEEL, rod([(math.sin(a) * 0.27, 0.3, math.cos(a) * 0.27), (math.sin(a) * 0.3, 0, math.cos(a) * 0.3)], 0.018, 6, 2))
    return m


@toy
def crater() -> Model:
    m, c = prop("crater", 72, 1000, 0.06)
    c.ring(R, (0, 0.0, 0), 0.32, 0.1, clay("#b9bac8"))
    c.disc(R, (0, 0.0, 0), 0.34, 0.03, 0.02, clay("#9294a6"))
    c.cut(lambda p: p[:, 1] - 0.002, 0.006)
    return m


@toy
def galaxy() -> Model:
    m = Model("galaxy", yaw=0)
    for arm, hexed in enumerate(("#c79aff", "#7fc4ff", "#ff9ad0", "#fff0c0")):
        for i in range(16):
            t = i / 15
            a, r = arm * math.pi / 2 + t * 3.6, 0.1 + t * 0.62
            m.solid(R, Mat(mix(hexed, "#ffffff", 0.35 * (1 - t)), rough=0.4, glow=0.85, fuzz=0), sphere(0.05 * (1.15 - t * 0.8), 7).moved((math.cos(a) * r, math.sin(a) * r * 0.72, 0)))
    m.solid(R, Mat("#fff3c4", rough=0.4, glow=0.95, fuzz=0), sphere((0.14, 0.11, 0.07), 14))
    m.traits["turns"] = "z"
    return m


@toy
def comet() -> Model:
    m = Model("comet", yaw=0)
    m.solid(R, Mat("#fff6d0", rough=0.4, glow=0.95, fuzz=0), sphere(0.09, 14))
    for i, (dy, far) in enumerate(((0.0, 0.8), (0.05, 0.6), (-0.05, 0.62))):
        m.solid(R, Mat(("#ffd98a", "#8fd0ff", "#c79aff")[i], rough=0.4, glow=0.75, fuzz=0), rod([(0, dy * 0.6, 0), (far * 0.5, dy + far * 0.24, 0), (far, dy + far * 0.42, 0)], [0.06, 0.036, 0.004], 8, 8))
    return m


def _planet(name: str, a: str, b: str, ring_: str | None = None) -> Model:
    m, c = prop(name, 64, 1500, 0.01)
    c.ball(R, (0, 0, 0), 0.26, Mat(a, rough=0.6, glow=0.16, fuzz=0.7))
    for y, w in ((0.12, 0.03), (-0.02, 0.045), (-0.15, 0.025)):
        c.patch(lambda p, y=y, w=w: np.abs(p[:, 1] - y - 0.02 * np.sin(p[:, 0] * 14)) - w, Mat(b, rough=0.6, glow=0.16, fuzz=0.7))
    if ring_:
        m.solid(R, Mat(ring_, rough=0.5, glow=0.25), lathe([(0.34, -0.006), (0.46, -0.006), (0.46, 0.006), (0.34, 0.006), (0.34, -0.006)], 40).moved((0, 0, 0), (18, 0, 16)))
    return m


@toy
def planet_pink() -> Model:
    return _planet("planet-pink", "#ff9ac8", "#ffc4e0")


@toy
def planet_teal() -> Model:
    return _planet("planet-teal", "#5fd0d8", "#a5ecea", "#ffd98a")


@toy
def planet_violet() -> Model:
    return _planet("planet-violet", "#9a7cf0", "#c0a8fa")


# --- indoors and at play -------------------------------------------------------------------------


@toy
def slide() -> Model:
    m, c = prop("slide", 104, 1900, 0.02)
    red, blue, yellow = shiny("#ef4a42"), shiny("#46a0ea"), shiny("#ffc93a")
    for sx in (-1, 1):
        for z in (-0.18, 0.18):
            slabs(m, blue, ((-0.42 + sx * 0.18, 0.62, z), (0.028, 0.62, 0.028)))
    slabs(m, yellow, ((-0.42, 0.72, 0), (0.22, 0.03, 0.22)))
    gable(c, (-0.42, 1.26, 0), (0.2, 0.01, 0.2), 0.24, red, red, 0.08)
    c.tube(R, [(-0.2, 0.74, 0), (0.05, 0.62, 0.02), (0.38, 0.24, 0.06), (0.66, 0.08, 0.1), (0.84, 0.07, 0.12)], 0.15, red, 16)
    c.cut(lambda p: d_tube(p, [(-0.24, 0.86, 0), (0.05, 0.74, 0.02), (0.38, 0.36, 0.06), (0.66, 0.2, 0.1), (0.95, 0.19, 0.12)], 0.135), 0.012)
    _ladder_to(m, (-0.42, 0.02, 0.42), (-0.42, 0.72, 0.22), 0.11, 6, yellow)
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
        m.solid(R, mat, rod([a + vec((s * wide, 0, 0)), b + vec((s * wide, 0, 0))], 0.02, 7, 2))
    for i in range(rungs):
        m.solid(R, mat, cylinder(0.016, wide, 0.004, 8, "x").moved(a + (b - a) * (i + 0.5) / rungs))


@toy
def swing() -> Model:
    m = Model("swing", yaw=0)
    blue, yellow = shiny("#46b0a0"), shiny("#ffc93a")
    for s in (-1, 1):
        for z in (-1, 1):
            m.solid(R, blue, rod([(s * 0.62, 0, z * 0.26), (s * 0.55, 1.05, 0)], 0.03, 8, 2))
    m.solid(R, blue, rod([(-0.6, 1.05, 0), (0.6, 1.05, 0)], 0.032, 8, 2))
    for x in (-0.25, 0.25):
        for s in (-1, 1):
            m.solid(R, STEEL, rod([(x + s * 0.1, 1.05, 0), (x + s * 0.1, 0.36, 0.0)], 0.008, 5, 2))
        slabs(m, yellow, ((x, 0.35, 0), (0.13, 0.018, 0.07)))
    return m


@toy
def ice_cream_cart() -> Model:
    m, c = prop("ice-cream-cart", 104, 2600, 0.004)
    teal, pink = shiny("#46b8a8"), shiny("#ff9ab0")
    c.box(R, (0, 0.42, 0), (0.42, 0.22, 0.24), 0.04, teal)
    c.box(R, (0, 0.66, 0), (0.46, 0.03, 0.28), 0.02, CREAM)
    c.patch(lambda p: np.abs(p[:, 1] - 0.28) - 0.02, WHITE)
    for s in (-1, 1):
        m.solid(R, WHITE, rod([(s * 0.36, 0.66, -0.12), (s * 0.36, 1.25, -0.12)], 0.018, 8, 2))
    for i in range(8):
        slabs(m, pink if i % 2 else WHITE, ((-0.455 + i * 0.13, 1.28, 0.02), (0.066, 0.018, 0.3), (12, 0, 0)), soft=0.01)
        m.solid(R, pink if i % 2 else WHITE, sphere((0.066, 0.05, 0.016), 9).moved((-0.455 + i * 0.13, 1.215, 0.315)))
    for i, z in enumerate((0.27,)):
        m.solid(R, WOOD, ring(0.17, 0.022, 24, 8, "z").moved((0.16, 0.19, z)), *(rod([(0.16, 0.19, z), (0.16 + math.cos(a) * 0.16, 0.19 + math.sin(a) * 0.16, z)], 0.01, 5, 2) for a in np.linspace(0, math.pi * 2, 7)[:-1]))
    for x, hexed in ((-0.24, "#ff9ab5"), (0, "#fff3d0"), (0.24, "#a8744a")):
        m.solid(R, clay(hexed), sphere(0.085, 12).moved((x, 0.73, 0.02)))
    m.solid(R, clay("#e0a860"), cylinder(0.07, 0.11, 0.01, 14, top=0.01).moved((0, 0.4, 0.28), (180, 0, 0)))
    m.solid(R, clay("#ff9ab5"), sphere(0.08, 12).moved((0, 0.54, 0.28)))
    return m


@toy
def railing() -> Model:
    m = Model("railing", yaw=0)
    iron = shiny("#4a6a8a")
    for i in range(7):
        x = -0.48 + i * 0.16
        m.solid(R, iron, rod([(x, 0, 0), (x, 0.36, 0)], 0.012, 6, 2))
    for y in (0.08, 0.37):
        m.solid(R, iron, rod([(-0.52, y, 0), (0.52, y, 0)], 0.016, 6, 2))
    for x in (-0.5, 0.5):
        m.solid(R, iron, sphere(0.034, 10).moved((x, 0.42, 0)))
    return m


@toy
def bookshelf() -> Model:
    m = Model("bookshelf", yaw=0)
    slabs(m, WOOD, ((-0.52, 0.62, 0), (0.03, 0.62, 0.15)), ((0.52, 0.62, 0), (0.03, 0.62, 0.15)), ((0, 0.62, -0.13), (0.52, 0.62, 0.015)), *(((0, y, 0), (0.55, 0.025, 0.155)) for y in (0.04, 0.42, 0.82, 1.23)))
    hues = ("#ef4a42", "#ffc93a", "#46a0ea", "#5fbf6a", "#a765dc", "#ff8a3a", "#fff3dc")
    for row, y in enumerate((0.065, 0.445)):
        x = -0.46
        i = row * 3
        while x < (0.42 if row else 0.1):
            w, h = 0.026 + 0.012 * (i % 3), 0.24 + 0.05 * ((i * 3) % 4) / 3
            slabs(m, clay(hues[i % 7]), ((x + w, y + h / 2, 0.0), (w, h / 2, 0.1)), soft=0.008)
            x += w * 2 + 0.006
            i += 1
    m.solid(R, fur("#c98a58"), sphere((0.09, 0.1, 0.07), 12).moved((0.32, 0.16, 0.03)), sphere(0.075, 12).moved((0.32, 0.3, 0.03)), sphere(0.028, 8).moved((0.26, 0.36, 0.03)), sphere(0.028, 8).moved((0.38, 0.36, 0.03)))
    m.solid(R, shiny("#ff5a4a"), sphere(0.1, 14).moved((-0.3, 0.95, 0.02)))
    slabs(m, clay("#46a0ea"), ((0.05, 0.9, 0.02), (0.07, 0.07, 0.07)))
    slabs(m, clay("#ffc93a"), ((0.2, 0.9, 0.02), (0.06, 0.06, 0.06), (0, 20, 0)), ((0.12, 1.02, 0.02), (0.055, 0.055, 0.055), (0, -14, 0)))
    m.solid(R, ROOF, cylinder(0.07, 0.06, 0.01, 14, top=0.085).moved((-0.28, 1.31, 0)))
    for i in range(6):
        a = i * 1.05
        m.solid(R, LEAFY, sphere((0.035, 0.12, 0.018), 8).moved((-0.28 + math.sin(a) * 0.08, 1.45, math.cos(a) * 0.08), (0, math.degrees(a), 0)))
    return m


def _pane(name: str, glass: Mat, frame: Mat, night: bool) -> Model:
    m, c = prop(name, 96, 1700, 0.03)
    slabs(m, glass, ((0, 0.72, -0.02), (0.56, 0.5, 0.012)))
    for y in (0.21, 1.23):
        slabs(m, frame, ((0, y, 0), (0.63, 0.045, 0.045)))
    for x in (-0.59, 0, 0.59):
        slabs(m, frame, ((x, 0.72, 0), (0.04 if x else 0.02, 0.53, 0.04 if x else 0.022)))
    slabs(m, frame, ((0, 0.72, 0), (0.58, 0.02, 0.022)), ((0, 0.17, 0.07), (0.7, 0.025, 0.1)))
    if night:
        glowing = Mat("#ffeeb0", rough=0.5, glow=0.9, fuzz=0)
        for x, y, r in ((-0.4, 1.04, 0.03), (0.42, 0.95, 0.024), (-0.2, 0.86, 0.018), (0.14, 1.1, 0.022), (-0.44, 0.5, 0.018), (0.3, 0.4, 0.02)):
            m.solid(R, glowing, sphere((r, r, 0.008), 7).moved((x, y, 0.0)))
        m.solid(R, glowing, sphere((0.12, 0.12, 0.012), 16).moved((0.3, 0.72, 0.0)))
    else:
        c.ball(R, (-0.2, 0.24, -0.02), (0.32, 0.18, 0.02), GRASS)
        c.ball(R, (0.24, 0.24, -0.015), (0.32, 0.24, 0.02), LEAFY)
        m.solid(R, WHITE, sphere((0.13, 0.05, 0.01), 12).moved((-0.26, 1.0, 0.0)), sphere((0.1, 0.045, 0.01), 12).moved((0.3, 0.92, 0.0)))
    drape = clay("#5a7fd8" if night else "#ffc93a")
    for s in (-1, 1):
        for i in range(4):
            c.tube(R, [(s * (0.5 + i * 0.075), 1.3, 0.09), (s * (0.6 + i * 0.05), 0.75, 0.1), (s * (0.52 + i * 0.09), 0.2, 0.1)], [0.05, 0.04, 0.055], drape, 6, k=0.02)
    m.solid(R, DARK_WOOD, rod([(-0.85, 1.36, 0.08), (0.85, 1.36, 0.08)], 0.02, 8, 2), sphere(0.036, 9).moved((-0.86, 1.36, 0.08)), sphere(0.036, 9).moved((0.86, 1.36, 0.08)))
    return m


@toy
def window_day() -> Model:
    return _pane("window-day", Mat("#9fdcf5", rough=0.1, glow=0.3, fuzz=0), clay("#fff6e4"), False)


@toy
def window_night() -> Model:
    return _pane("window-night", Mat("#2f3f86", rough=0.1, glow=0.2, fuzz=0), clay("#cfd8f5"), True)


@toy
def cushions() -> Model:
    m, c = prop("cushions", 80, 1700, 0.008)
    for i, (x, y, z, tilt, hexed) in enumerate(((-0.3, 0.13, 0, 0, "#ffc93a"), (0.12, 0.12, 0.05, 8, "#46b8a8"), (-0.1, 0.32, -0.04, -14, "#ff8a9a"), (0.42, 0.14, -0.02, 62, "#7fa8f0"))):
        c.box(R, (x, y, z), (0.22, 0.1, 0.18), 0.09, fur(hexed), (0, i * 24, tilt))
    return m


@toy
def blocks() -> Model:
    m = Model("blocks", yaw=0)
    for x, y, z, a, hexed in ((-0.12, 0.085, 0, 10, "#ef4a42"), (0.09, 0.085, 0.03, -14, "#46a0ea"), (0.0, 0.255, 0.0, 24, "#ffc93a"), (0.28, 0.085, -0.03, 32, "#5fbf6a")):
        m.solid(R, clay(hexed), block((0.082, 0.082, 0.082), 0.02).moved((x, y, z), (0, a, 0)))
        m.solid(R, WHITE, sphere((0.04, 0.04, 0.01), 5).moved(vec((x, y, z)) + turn((0, a, 0)) @ vec((0, 0, 0.082)), (0, a, 0)))
    return m


@toy
def bed() -> Model:
    m, c = prop("bed", 110, 3000, 0.03)
    slabs(m, WOOD, ((-0.8, 0.5, 0), (0.045, 0.5, 0.44)), ((0.8, 0.3, 0), (0.045, 0.3, 0.44)), ((0, 0.24, 0), (0.8, 0.07, 0.42)))
    for z in (-0.42, 0.42):
        m.solid(R, WOOD, sphere(0.06, 12).moved((-0.8, 1.04, z)), sphere(0.055, 12).moved((0.8, 0.64, z)))
    c.box(R, (0, 0.38, 0), (0.76, 0.1, 0.41), 0.07, WHITE)
    c.box(R, (-0.58, 0.54, 0), (0.16, 0.08, 0.3), 0.075, fur("#ffffff"), (0, 0, 14), k=0.004)
    c.box(R, (0.17, 0.44, 0), (0.62, 0.11, 0.46), 0.09, fur("#4f7fd0"), k=0.004)
    for i in range(15):
        x, z = -0.3 + 0.95 * ((i * 7) % 15) / 15, -0.34 + 0.68 * ((i * 4) % 15) / 15
        c.patch(lambda p, x=x, z=z: d_outline(p[:, [0, 2]] - vec((x, z)), star(5, 0.05, 0.022)) + np.where(p[:, 1] > 0.5, 0, 1), Mat("#ffe08a", rough=0.6, glow=0.3))
    c.box(R, (-0.42, 0.52, 0), (0.07, 0.045, 0.45), 0.04, fur("#dfe8ff"), k=0.004)
    return m


@toy
def bedside() -> Model:
    m, c = prop("bedside", 64, 700, 0.01)
    slabs(m, WOOD, ((0, 0.24, 0), (0.22, 0.24, 0.19)), ((0, 0.5, 0), (0.25, 0.022, 0.22)))
    slabs(m, DARK_WOOD, ((0, 0.33, 0.192), (0.17, 0.075, 0.01)), ((0, 0.14, 0.192), (0.17, 0.085, 0.01)))
    for y in (0.33, 0.14):
        m.solid(R, GOLD, sphere(0.022, 9).moved((0, y, 0.212)))
    slabs(m, clay("#ef6a5a"), ((-0.03, 0.54, 0.02), (0.12, 0.02, 0.09), (0, 14, 0)))
    slabs(m, clay("#ffc93a"), ((-0.02, 0.575, 0.02), (0.1, 0.018, 0.08), (0, -10, 0)))
    c.slab(R, (0.12, 0.56, 0.1), star(5, 0.07, 0.034), 0.02, Mat("#a8c8ff", rough=0.6, glow=0.2), (-20, 0, 0), puff=0.1)
    return m


@toy
def lockers() -> Model:
    m = Model("lockers", yaw=0)
    for i in range(4):
        x = -0.48 + i * 0.32
        slabs(m, shiny("#d8402f"), ((x, 0.55, 0), (0.152, 0.55, 0.16)))
        slabs(m, shiny("#ef5a48"), ((x, 0.55, 0.162), (0.13, 0.51, 0.01)))
        for y in (0.88, 0.92, 0.96):
            slabs(m, clay("#9f2f24"), ((x, y, 0.174), (0.07, 0.008, 0.004)), soft=0.003)
        m.solid(R, STEEL, sphere(0.018, 8).moved((x + 0.09, 0.56, 0.18)))
        m.solid(R, shiny("#ffc93a"), lathe([(0.17, 1.12), (0.12, 1.14), (0.11, 1.2), (0.06, 1.25), (0, 1.26)], 18, 50).moved((x, 0, 0)))
    return m


@toy
def garage() -> Model:
    m, c = prop("garage", 110, 1500, 0.004)
    c.box(R, (0, 0.95, 0), (1.0, 0.95, 0.09), 0.02, CREAM)
    c.cut(lambda p: d_box(p, (0, 0.62, 0), (0.76, 0.68, 0.3), 0.05), 0.004)
    red = shiny("#e2453a")
    for i in range(7):
        slabs(m, red, ((0, 0.09 + i * 0.178, 0), (0.75, 0.082, 0.03)))
    for x in (-0.48, -0.16, 0.16, 0.48):
        slabs(m, Mat("#bfe6f7", rough=0.08, glow=0.3, fuzz=0), ((x, 0.8, 0.034), (0.12, 0.13, 0.008)))
    slabs(m, red, ((0, 1.5, 0.1), (0.62, 0.1, 0.02)))
    m.solid(R, WHITE, sphere((0.07, 0.07, 0.012), 6).moved((0, 1.5, 0.122)))
    return m


@toy
def firepole_ring() -> Model:
    """The hole in the ceiling that the pole comes through."""
    m = Model("firepole-ring", yaw=0)
    m.solid(R, shiny("#e2453a"), ring(0.34, 0.05, 30, 10))
    m.solid(R, CREAM, lathe([(0.36, -0.03), (0.62, -0.03), (0.62, 0.05), (0.36, 0.05), (0.36, -0.03)], 32))
    return m


@toy
def signpost() -> Model:
    m = Model("signpost", yaw=0)
    c = m.clay(k=0.004, detail=60, tris=420)
    slabs(m, DARK_WOOD, ((0, 0.4, 0), (0.035, 0.4, 0.035)))
    for y, s in ((0.66, 1), (0.48, -1)):
        c.slab(R, (0, y, 0.045), np.array([(-0.2 * s, -0.065), (0.2 * s, -0.065), (0.29 * s, 0), (0.2 * s, 0.065), (-0.2 * s, 0.065)], dtype=F), 0.018, WOOD, soft=0.01)
    return m


@toy
def pond_edge() -> Model:
    return _stones("pond-edge", (GREY, PALE_GREY, clay("#8fb86a")), [(math.sin(a) * 0.3, 0.02, math.cos(a) * 0.3, 0.07 + 0.02 * (i % 3)) for i, a in enumerate(np.linspace(0, 2 * math.pi, 9, endpoint=False))], 700, 0.004)
