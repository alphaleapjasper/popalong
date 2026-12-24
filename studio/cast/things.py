"""Sky, space, garden and household things, and four big feelings."""
from growth import blades, bloom, leafy, leaves, petal, scatter, sprigs, unit as unit_
from kinds import *  # noqa: F403
from nature import VAPOUR, vapour
from sea import _grid_
from workshop import toy

GREEN, STEM = leafy("#4c7430"), leafy("#6c8c40")
ROOT = Mat("#d8cca8", rough=0.6, fuzz=0.2, stuff="skin")


def _plain(name: str, yaw: float = 0, y: float = 0.4) -> Model:
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, y, 0))
    m.bone("torso", (0, y, 0), body)
    m.bone("head", (0, y, 0), body)
    return m


def _pebbles(m: Model, r: float, count: int = 26, seed: int = 3, bone: str = "root") -> None:
    g = np.random.default_rng(seed)
    for i in range(count):
        a, q, s = g.uniform(0, 6.283), r * g.uniform(0.55, 1.2), g.uniform(0.006, 0.022)
        m.solid(bone, Mat(("#8c7c68", "#6c6054", "#a89880")[i % 3], rough=0.8, fuzz=0, stuff="rock"), sphere((s, s * 0.65, s * 0.85), 7).moved((math.sin(a) * q, s * 0.4 + 0.07 * max(0.0, 1 - (q / r) ** 2), math.cos(a) * q * 0.82), (g.uniform(-20, 20), g.uniform(0, 360), 0)))


def _surface(m: Model, bone: str, mat: Mat, p: np.ndarray, tone: np.ndarray | None = None, out: np.ndarray | None = None) -> None:
    """A sheet given as a grid of points."""
    n = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
    if out is not None and float((n * out).sum()) < 0:
        n = -n
    m.solid(bone, mat, Solid(p.reshape(-1, 3).astype(F), n.reshape(-1, 3).astype(F), _grid_(p.shape[0] - 1, p.shape[1] - 1), None if tone is None else np.clip(tone, 0, 1.6).reshape(-1, 3).astype(F)))


def _leafblade(m: Model, bone: str, root: Vec, way: Vec, long: float, wide: float, hexed: str = "#4c7430", droop: float = 0.35, heart: float = 0.5, teeth: int = 0, up: Vec = (0, 1, 0)) -> None:
    """One big leaf, seen from close by: a folded blade with veins, and teeth along its edge if it has them."""
    n, k = 30, 16
    u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(-1, 1, k + 1), indexing="ij")
    d = unit(vec(way))
    side = unit(np.cross(d, vec(up)))
    top = np.cross(side, d)
    w = wide * np.sin(np.clip(u, 0, 1) ** (0.62 + 0.3 * (1 - heart)) * np.pi) ** 0.8 * (1 - 0.35 * u)
    if teeth:
        w = w * (1 + 0.07 * (np.abs(((u * teeth) % 1) - 0.5) * 2 - 0.5) * (np.abs(v) > 0.8))
    back = heart * wide * 0.35 * np.abs(v) ** 1.5 * np.clip(1 - u * 5, 0, 1)
    p = vec(root) + d * (u * long - back)[..., None] + side * (v * w)[..., None]
    fold = 0.22 * np.abs(v) * w - droop * long * u**2 * 0.6
    vein = np.exp(-((v / 0.045) ** 2)) + 0.75 * np.exp(-((((u * 7.5 - np.abs(v) * 2.1) % 1 - 0.5) / 0.09) ** 2)) * np.clip(1.1 - np.abs(v), 0, 1)
    p = p + top * (fold - 0.004 * vein + 0.006 * np.sin(u * 17 + v * 5) * np.abs(v))[..., None]
    p[..., 1] -= droop * long * 0.3 * u**2
    tone = (0.92 + 0.42 * vein + 0.1 * np.sin(u * 5 + v * 3))[..., None] * np.ones(3)
    _surface(m, bone, Mat(hexed, rough=0.42, fuzz=0.25, stuff="leaf"), p, tone, np.broadcast_to(top, p.shape))


# --- clouds --------------------------------------------------------------------------------------


def _cloud(name: str, hexed: str, shade: str, look: tuple[str, str], speaks: str | None = "b", seed: int = 2, brow: float = 0.024) -> tuple[Model, Build]:
    """Heaped cloud with a face in it, the sort you see when you lie on your back and look up."""
    m = _plain(name, 0, 0.45)
    m.traits["floats"] = 1
    mist, deep = replace(VAPOUR, hex=hexed), replace(VAPOUR, hex=shade)
    c = m.clay(k=0.05, detail=150, tris=8500)
    c.exact = False
    vapour(c, ((0, 0.52, 0, 0.25), (-0.27, 0.44, -0.02, 0.17), (0.27, 0.45, -0.02, 0.18), (-0.13, 0.7, -0.06, 0.15), (0.14, 0.72, -0.06, 0.145), (-0.44, 0.38, -0.03, 0.1), (0.44, 0.38, -0.03, 0.105)), mist, "torso", seed)
    c.ball("torso", (0, 0.49, 0.1), (0.24, 0.19, 0.17), mist, k=0.09)
    b = Build(m, c, vec((0, 0.48, 0.05)), np.eye(3, dtype=F))
    for s in (-1, 1):
        c.ball("torso", (s * 0.155, 0.44, 0.2), (0.075, 0.06, 0.05), mist, k=0.06)
        c.ball("torso", (s * 0.1, 0.575, 0.225), (0.07, brow, 0.035), mist, (0, 0, s * -6), k=0.04)
    c.ball("torso", (0, 0.475, 0.275), (0.032, 0.036, 0.036), mist, k=0.04)
    face = lambda p: np.clip(d_ball(p, (0, 0.5, 0.25), (0.25, 0.15, 0.12)) / 0.08, 0.08, 1)  # noqa: E731
    rough_ = c.bumps[:]
    c.bumps = [lambda p: face(p) * sum(f(p) for f in rough_)]
    c.blush(lambda p: p[:, 1] - 0.36 + 0.05 * noise(p, 5, 2), shade, 0.85, 0.2)
    c.mow(lambda p: d_ball(p, (0, 0.48, 0.28), (0.2, 0.13, 0.1)), 0.35, 0.07)
    visage(b, 0.1, 0.03, 0.036, mist, deep, look=look, iris="#5c6c7c", side=6, mouth_y=-0.082, mouth=0.075, speaks=speaks, bone="torso", white="#d8dce0")
    return m, b


def _gust(m: Model, hexed: str, leafed: bool = False, seed: int = 4) -> None:
    """Wind, seen by what it carries: fine streams of mist and dust, curling over at their ends."""
    w = m.bone("gust", (-0.3, 0.42, 0.26), "body")
    g = np.random.default_rng(seed)
    air = replace(VAPOUR, hex=hexed)
    for i in range(30):
        lane = g.uniform(-1, 1)
        far, y, z = g.uniform(0.65, 1.15), 0.41 + lane * 0.13, 0.27 + g.normal(0, 0.05)
        turn_ = g.uniform(0.04, 0.11) * (1 if g.random() < 0.7 else -1)
        pts = [(-0.24, 0.41 + lane * 0.025, 0.29), (-0.46, y * 0.7 + 0.12, z), (-far + turn_, y + 0.03, z), (-far, y + 0.03 + abs(turn_) * 0.8, z), (-far + abs(turn_) * 0.8, y + 0.03 + abs(turn_) * 1.4, z), (-far + abs(turn_) * 1.1, y + 0.03 + abs(turn_) * 0.7, z)]
        if i % 3:
            pts = pts[:3] + [(-far - 0.05, y + 0.03, z)]
        r = g.uniform(0.002, 0.0055)
        m.solid(w, air, rod(pts, [r * 0.3, r, r, r * 0.8, r * 0.5, r * 0.1], 5, 26))
    for i in range(46):
        r = g.uniform(0.0025, 0.007)
        m.solid(w, air, sphere(r, 5).moved((-0.3 - g.random() * 0.85, 0.42 + g.normal(0, 0.1), 0.28 + g.normal(0, 0.05))))
    count = 26 if leafed else 7
    at = np.stack([-0.35 - g.random(count) * 0.8, 0.44 + g.normal(0, 0.12, count), 0.3 + g.normal(0, 0.05, count)], axis=1).astype(F)
    m.solid(w, leafy("#6c8434") if leafed else leafy("#a87430"), leaves(at, unit_(g.normal(0, 1, (count, 3)) + vec((-1, 0.2, 0))), 0.075 if leafed else 0.055, seed, "oval"))
    m.only("b", w)


@toy
def rain_cloud() -> Model:
    m, b = _cloud("rain-cloud", "#8c949c", "#4c5660", ("soft", "open"))
    rain = m.bone("rain", (0, 0.1, 0), "body")
    g = np.random.default_rng(5)
    for _ in range(110):
        x = g.uniform(-0.42, 0.42)
        y, r = g.uniform(-0.3, 0.24), g.uniform(0.0022, 0.0042)
        long = g.uniform(0.03, 0.075)
        m.solid(rain, WATER, rod([(x, y + long, z := g.uniform(-0.1, 0.16)), (x, y + long * 0.3, z), (x, y, z)], [r * 0.15, r * 0.7, r], 5, 4))
    m.only("b", rain)
    m.traits["rains"] = 1
    return m


@toy
def wind() -> Model:
    m, b = _cloud("wind", "#74828f", "#3c4a5c", ("cross", "open"), seed=5, brow=0.036)
    _gust(m, "#dce4ea")
    m.pose("b", torso=dict(s=(1.08, 1.05, 1.1)), body=(0, 0, 4))
    return m


@toy
def wind_puff() -> Model:
    m, b = _cloud("wind-puff", "#9c98ac", "#64607c", ("worry", "wide"), seed=8)
    _gust(m, "#e4e2ec", seed=7)
    m.pose("b", torso=dict(s=(1.1, 1.06, 1.14)), body=(0, 0, 5))
    return m


@toy
def wind_friend() -> Model:
    m, b = _cloud("wind-friend", "#dce4e8", "#a0b4c4", ("soft", "open"), seed=3)
    _gust(m, "#f4f8fa", True, 9)
    return m


# --- space ---------------------------------------------------------------------------------------

#: The land, as (longitude, latitude) all the way round each piece. Close enough to know which is which.
LANDS = {
    "africa": ((-17, 15), (-16, 22), (-9, 31), (-5, 36), (10, 37), (20, 32), (32, 31), (37, 20), (43, 12), (51, 12), (42, 0), (39, -8), (40, -16), (33, -26), (27, -34), (18, -34), (13, -20), (12, -8), (9, 3), (3, 6), (-8, 4), (-13, 9)),
    "eurasia": ((-10, 37), (-9, 43), (-2, 44), (-4, 49), (4, 52), (8, 57), (5, 61), (14, 68), (28, 71), (42, 66), (60, 69), (72, 73), (100, 77), (130, 72), (160, 70), (180, 68), (178, 62), (162, 60), (160, 52), (142, 58), (138, 48), (128, 40), (122, 38), (122, 30), (112, 21), (107, 12), (103, 4), (99, 10), (94, 18), (88, 22), (80, 12), (77, 8), (72, 20), (60, 25), (56, 26), (52, 16), (44, 13), (36, 28), (36, 36), (27, 37), (22, 38), (16, 40), (8, 44), (0, 39)),
    "north": ((-166, 66), (-156, 71), (-128, 70), (-95, 72), (-82, 68), (-94, 60), (-82, 53), (-78, 62), (-64, 59), (-56, 52), (-66, 45), (-75, 38), (-81, 31), (-81, 25), (-90, 30), (-97, 26), (-95, 18), (-87, 21), (-83, 10), (-92, 14), (-105, 20), (-114, 31), (-124, 40), (-125, 50), (-138, 59), (-152, 58)),
    "south": ((-80, -3), (-77, 8), (-62, 10), (-50, 0), (-35, -6), (-39, -18), (-48, -28), (-58, -38), (-66, -46), (-69, -54), (-74, -48), (-71, -30), (-70, -18)),
    "australia": ((114, -22), (122, -18), (131, -11), (137, -12), (142, -11), (146, -19), (153, -27), (150, -37), (140, -38), (130, -32), (116, -34)),
    "greenland": ((-55, 60), (-44, 60), (-22, 70), (-20, 80), (-50, 82), (-66, 77)),
    "islands": ((95, 5), (105, -5), (115, -8), (125, -8), (150, -10), (140, -3), (118, 3), (110, 2)),
}


def _globe(rows: int, seg: int, r: float, mid: Vec = (0, 0.5, 0)) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    lat, lon = np.meshgrid(np.linspace(math.pi / 2, -math.pi / 2, rows + 1), np.linspace(-math.pi, math.pi, seg + 1), indexing="ij")
    d = np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)], axis=2).astype(F)
    return d, vec(mid) + d * r, np.degrees(lat), np.degrees(lon)


def _ball_of(m: Model, bone: str, mat: Mat, d: np.ndarray, p: np.ndarray, tone: np.ndarray, keep: np.ndarray | None = None) -> None:
    f = _grid_(p.shape[0] - 1, p.shape[1] - 1)
    if keep is not None:
        f = f[keep.ravel()[f].all(axis=1)]
    m.solid(bone, mat, Solid(p.reshape(-1, 3).astype(F), d.reshape(-1, 3).astype(F), f, tone.reshape(-1, 3).astype(F)))


def _mix(a: np.ndarray, b: str, t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + np.array(Mat(b).rgb) * t


@toy
def earth() -> Model:
    m = _plain("earth", 0, 0.5)
    m.traits["floats"] = 1
    # The whole globe turns, weather and all.
    globe = m.bone("spinsky", (0, 0.5, 0), "body")
    m.traits["spinsky"] = "y"
    d, p, lat, lon = _globe(112, 184, 0.46)
    flat = d.reshape(-1, 3)
    wob = lambda s, seed, o=4: noise(flat, s, seed, o).reshape(lat.shape)  # noqa: E731
    q = np.stack([(lon + 14 + 7 * wob(5, 2)).ravel(), (lat + 5 * wob(5, 3)).ravel()], axis=1).astype(F)
    q[:, 0] = (q[:, 0] + 180) % 360 - 180
    land = np.min([d_outline(q, np.asarray(v, dtype=F)) for v in LANDS.values()], axis=0).reshape(lat.shape)
    sea = _mix(_mix(np.ones(d.shape) * np.array(Mat("#0c2c54").rgb), "#1c5478", 0.35 + 0.9 * wob(4, 7)), "#3c8c94", 1.1 - land / 3.2)
    dry = np.exp(-(((np.abs(lat) - 23) / 11) ** 2)) + 0.35 * wob(6, 5)
    ground = _mix(_mix(np.ones(d.shape) * np.array(Mat("#3c5c2c").rgb), "#a88c5c", dry * 1.1), "#6c7460", (np.abs(lat) - 52) / 12)
    ground = _mix(ground, "#54402c", 1.6 * wob(9, 11) - 0.2)
    ice = (np.abs(lat + 6 * wob(5, 9)) - 71) / 3
    tone = np.where((land < 0)[..., None], ground, sea)
    tone = _mix(tone, "#e8ecf0", ice)
    # Weather: bands of cloud that spiral, and the shadows they throw.
    curl = np.stack([flat[:, 0] + 0.16 * noise(flat, 3.2, 21), flat[:, 1] * 1.9 + 0.22 * noise(flat, 3.2, 22), flat[:, 2] + 0.16 * noise(flat, 3.2, 23)], axis=1).astype(F)
    cover = lambda v: noise(v, 3.6, 24, 6).reshape(lat.shape) + 0.14 * np.cos(np.radians(lat * 5)) + 0.1 * np.exp(-(((np.abs(lat) - 55) / 12) ** 2))  # noqa: E731
    tone = tone * (1 - 0.35 * np.clip((cover(curl + vec((0.012, 0.012, 0))) - 0.04) / 0.2, 0, 1))[..., None]
    tone = _mix(tone, "#f0f2f4", np.clip((cover(curl) - 0.02) / 0.24, 0, 1) ** 1.2 * 0.95)
    _ball_of(m, globe, Mat("#ffffff", rough=0.42, glow=0.05, fuzz=0.7), d, p, tone)
    m.pose("b", body=(0, 0, 8))
    return m


@toy
def mars() -> Model:
    m = _plain("mars", 0, 0.5)
    m.traits["floats"] = 1
    d, p, lat, lon = _globe(100, 160, 0.46)
    flat = d.reshape(-1, 3)
    wob = lambda s, seed, o=5: noise(flat, s, seed, o).reshape(lat.shape)  # noqa: E731
    tone = _mix(_mix(np.ones(d.shape) * np.array(Mat("#a85430").rgb), "#c8804c", 0.45 + 1.2 * wob(3, 2)), "#54281c", (wob(2.4, 8) - 0.06 + 0.12 * np.cos(np.radians(lat * 4))) * 4.5)
    tone = _mix(tone, "#8c4428", 1.4 * wob(12, 6))
    tone = _mix(tone, "#ece4dc", (np.abs(lat + 5 * wob(6, 3)) - 77) / 3)
    lift = 0.012 * wob(6, 4)
    g = np.random.default_rng(6)
    for i in range(46):  # Craters, big and small.
        a = unit(g.normal(size=3))
        size = g.uniform(0.02, 0.05) if i > 7 else g.uniform(0.07, 0.13)
        far = np.arccos(np.clip(d @ a.astype(F), -1, 1)) / size
        lift = lift - 0.13 * size * np.clip(1 - far**2, 0, 1) + 0.055 * size * np.exp(-(((far - 1.05) / 0.16) ** 2))
        tone = tone * (1 - 0.24 * np.clip(1 - far, 0, 1) + 0.16 * np.exp(-(((far - 1.05) / 0.2) ** 2)))[..., None]
    rift = np.hypot((lat + 8 + 5 * np.sin(np.radians(lon * 4))) / 1.6, np.clip(np.abs(lon - 4) - 38, 0, 90) / 3)  # The great canyon.
    lift = lift - 0.012 * np.exp(-(rift**2))
    tone = _mix(tone, "#441c14", 0.75 * np.exp(-(rift**2)))
    q = p + d * lift[..., None]
    n = unit(np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0)) + d * 1e-7)
    n = np.where((n * d).sum(axis=2, keepdims=True) < 0, -n, n)
    n[0], n[-1] = UP, -UP
    n[:, 0] = n[:, -1] = unit(n[:, 0] + n[:, -1])
    _ball_of(m, "torso", Mat("#ffffff", rough=0.95, glow=0.04, fuzz=0.35, stuff="sand"), n, q, tone)
    dust = m.bone("smoke", (-0.42, 0.24, 0.15), "body")
    c = m.clay(k=0.03, detail=70, tris=1900, joint=0.01)
    for i in range(22):
        t = i / 21
        a = 0.5 + 4.6 * t
        c.ball(dust, (-0.34 - 0.13 * t + math.cos(a) * 0.1 * (1 - 0.5 * t), 0.24 + 0.12 * t + math.sin(a) * 0.08 * (1 - 0.5 * t), 0.36 - 0.1 * t), 0.024 + 0.03 * math.sin(t * 3.0), replace(VAPOUR, hex="#c88c64"))
    m.only("b", dust)
    m.pose("b", body=(0, 0, -8))
    return m


@toy
def saturn() -> Model:
    m = _plain("saturn", 0, 0.5)
    m.traits["floats"] = 1
    d, p, lat, lon = _globe(90, 96, 0.36)
    p = vec((0, 0.5, 0)) + (p - vec((0, 0.5, 0))) * vec((1, 0.92, 1))
    flat = d.reshape(-1, 3)
    at = lat + 1.6 * noise(flat * vec((1, 0.2, 1)), 6, 4).reshape(lat.shape)
    belts = 0.5 + 0.28 * np.sin(np.radians(at * 9.5)) + 0.2 * np.sin(np.radians(at * 21 + 40)) + 0.14 * np.sin(np.radians(at * 47))
    tone = _mix(_mix(np.ones(d.shape) * np.array(Mat("#b8905c").rgb), "#e4cc9c", belts), "#8c6c4c", (np.abs(lat) - 60) / 40)
    shade = np.exp(-(((lat + 6) / 3.4) ** 2)) * 0.45  # The rings lay their shadow on it.
    _ball_of(m, "torso", Mat("#ffffff", rough=0.7, glow=0.05, fuzz=0.4), d, p, tone * (1 - shade[..., None]))
    rings = m.bone("rings", (0, 0.5, 0), "body")
    g = np.random.default_rng(3)
    r = np.linspace(0.44, 0.76, 64)
    share = np.convolve(g.uniform(0.35, 1.0, 84), np.ones(4) / 4, "same")[10:74]
    share = share * np.interp(r, [0.44, 0.5, 0.52, 0.76], [0.35, 0.55, 1.0, 0.8])
    gap = (np.abs(r - 0.655) < 0.0085) | (np.abs(r - 0.735) < 0.0035)
    a = np.linspace(0, 2 * np.pi, 97)
    sheet = np.stack([r[:, None] * np.sin(a), 0.5 + 0 * r[:, None] * a, r[:, None] * np.cos(a)], axis=2)
    hue = np.array(Mat("#c8b088").rgb) * share[:, None, None] * np.ones((64, 97, 3))
    for side in (1, -1):
        f = _grid_(63, 96)
        f = f[~np.repeat(gap[:, None], 97, axis=1).ravel()[f].any(axis=1)]
        m.solid(rings, Mat("#ffffff", rough=0.8, glow=0.08, fuzz=0.3), Solid((sheet + vec((0, 0.0008 * side, 0))).reshape(-1, 3).astype(F), np.tile(vec((0, side, 0)), (64 * 97, 1)), f if side > 0 else f[:, ::-1], hue.reshape(-1, 3).astype(F)))
    m.pose("a", rings=(16, 0, 14), body=(0, 0, 0))
    m.pose("b", rings=(24, 0, -10), body=(0, 0, 8))
    return m


def _rocket(name: str, port: float) -> Model:
    m = _plain(name, 0, 0.45)
    white, red, alloy = paintwork("#dcd8d0", 0.28), paintwork("#a01c14", 0.24), steel("#a8acb0", 0.3)
    prof = [(0.0, 0.16), (0.125, 0.16), (0.142, 0.17), (0.17, 0.27), (0.181, 0.4), (0.178, 0.52), (0.16, 0.66), (0.128, 0.79), (0.084, 0.895), (0.044, 0.955), (0.014, 0.992), (0, 0.998)]
    line = curve([(x, y, 0) for x, y in prof[2:-1]], 60)
    ys, rs = line[:, 1], line[:, 0]
    hull = lathe([(0, 1.0)] + [(float(x), float(y)) for x, y, _ in line[::-1]] + [(0.125, 0.16), (0, 0.16)], 72, 40)
    y = hull.v[:, 1]
    a = np.arctan2(hull.v[:, 0], hull.v[:, 2])
    chequer = (np.floor(a / (2 * math.pi) * 12) % 2 == 0) & (np.abs(y - 0.245) < 0.034)
    tone = np.where((y > 0.795)[:, None], np.array(red.rgb), np.array(white.rgb))
    tone = np.where(chequer[:, None], np.array([0.02, 0.02, 0.022]), tone)
    m.solid("torso", Mat("#ffffff", rough=0.26, fuzz=0, stuff="metal"), Solid(hull.v, hull.n, hull.f, tone.astype(F)))
    wide = lambda h: float(np.interp(h, ys, rs))  # noqa: E731
    for h in (0.29, 0.43, 0.57, 0.7, 0.795):  # Plates, held on with rows of rivets.
        m.solid("torso", alloy if h in (0.29, 0.795) else Mat("#6c6860", rough=0.5, fuzz=0), ring(wide(h) + 0.0002, 0.0042 if h in (0.29, 0.795) else 0.0014, 72, 7).moved((0, h, 0)))
        for i in range(36):
            t = i * 2 * math.pi / 36
            m.solid("torso", alloy, sphere((0.0026, 0.0026, 0.0026), 5).moved((math.sin(t) * wide(h + 0.012), h + 0.012, math.cos(t) * wide(h + 0.012))))
    for i in range(4):
        t = math.radians(i * 90 + 45)
        out = vec((math.sin(t), 0, math.cos(t)))
        shape = blob([(0.12, 0.44), (0.2, 0.33), (0.27, 0.16), (0.29, 0.0), (0.262, -0.005), (0.215, 0.09), (0.13, 0.175)], 36)
        g = m.clay(k=0.004, detail=90, tris=900, joint=0.006)
        g.slab("torso", (0, 0, 0), shape, 0.0115, red, (0, math.degrees(t) - 90, 0), soft=0.01)
        m.solid("torso", alloy, rod([tuple(out * 0.292 + UP * 0.045), tuple(out * 0.29 - UP * 0.0)], 0.009, 8, 1))
    bell = lathe([(0.05, 0.17), (0.055, 0.14), (0.078, 0.1), (0.104, 0.05), (0.112, 0.03), (0.107, 0.03), (0.098, 0.05), (0.072, 0.1), (0.048, 0.14), (0, 0.145)][::-1], 40, 40)
    m.solid("torso", steel("#7c7670", 0.34), bell)
    for k in range(5):
        h = 0.05 + k * 0.022
        m.solid("torso", steel("#8c8680", 0.34), ring(float(np.interp(h, [0.03, 0.05, 0.1, 0.14], [0.112, 0.104, 0.078, 0.055])) + 0.001, 0.0026, 40, 6).moved((0, h, 0)))
    for h, q in ((port, 0.052), (port - 0.17, 0.034)):  # Portholes, in brass.
        z = wide(h)
        lean = math.degrees(math.atan2(wide(h - 0.02) - wide(h + 0.02), 0.04))
        f = turn((-lean, 0, 0))
        p = vec((0, h, z - 0.004))
        m.solid("torso", BRASS, ring(q, q * 0.2, 40, 11, "z").moved(p, f))
        m.solid("torso", GLASS, sphere((q * 0.94, q * 0.94, q * 0.34), 26).moved(p, f))
        for i in range(10):
            t = i * math.pi / 5
            m.solid("torso", steel("#e0c488", 0.2), sphere(q * 0.075, 6).moved(p + f @ vec((math.sin(t) * q, math.cos(t) * q, q * 0.19))))
    m.solid("torso", alloy, rod([(0, 0.995, 0), (0, 1.06, 0)], [0.005, 0.0012], 7, 2))
    return m


def _blaze(hexed: str, size: float) -> Mat:
    """Fire. The app draws it as soft puffs of light, of about this size, that climb and vanish."""
    return Mat(hexed, rough=1, glow=0.95, fuzz=0, stuff="vapour", hair=size)


def _exhaust(m: Model, bone: str, long: float, wide: float) -> None:
    """Fire from a rocket engine: white-hot in the middle, with knots of shock in it."""
    c = m.clay(k=0.02, detail=80, tris=1800, joint=0.01)
    for r, h, hexed in ((wide, long, "#ff6414"), (wide * 0.66, long * 0.8, "#ffa03c"), (wide * 0.36, long * 0.55, "#ffe8b8")):
        c.tube(bone, [(0, 0.06, 0), (0, 0.04 - h * 0.45, 0), (0, 0.04 - h, 0)], [r * 0.9, r * 0.8, r * 0.14], _blaze(hexed, r * 0.62), 10, k=0.0)
    g = np.random.default_rng(4)
    for i in range(34):
        a, u = g.uniform(0, 6.283), g.random()
        r = wide * (0.55 + 0.5 * u)
        y = 0.04 - long * (0.5 + 0.62 * u)
        q = g.uniform(0.004, 0.011)
        m.solid(bone, Mat("#ff9c3c", rough=0.6, glow=0.95, fuzz=0), rod([(math.sin(a) * r * 0.7, y + q * 4, math.cos(a) * r * 0.7), (math.sin(a) * r * 0.8, y, math.cos(a) * r * 0.8), (math.sin(a) * r, y - q * 4, math.cos(a) * r)], [0.0005, q * 0.5, 0.0005], 5, 5))


@toy
def rocket() -> Model:
    m = _rocket("rocket", 0.62)
    fire = m.bone("fire", (0, 0.12, 0), "body")
    _exhaust(m, fire, 0.24, 0.088)
    smoke = m.bone("smoke", (0, 0.04, 0))
    puff = m.clay(k=0.05, detail=120, tris=5200, joint=0.01)
    vapour(puff, [(math.sin(i * 2.4) * (0.2 + 0.012 * i), 0.05 + 0.03 * (i % 3), math.cos(i * 2.4) * (0.17 + 0.01 * i), 0.085 + 0.014 * (i % 3)) for i in range(13)], replace(VAPOUR, hex="#e0d8d0"), smoke, 3)
    m.only("b", fire, smoke)
    m.pose("b", body=dict(t=(0, 0.1, 0)))
    m.traits["rumbles"] = 1
    return m


@toy
def rocket_fly() -> Model:
    m = _rocket("rocket-fly", 0.7)
    m.traits["hovers"] = 1
    fire = m.bone("fire", (0, 0.12, 0), "body")
    _exhaust(m, fire, 0.34, 0.1)
    trail = m.bone("trail", (0, -0.2, 0), "body")
    puff = m.clay(k=0.04, detail=80, tris=2200, joint=0.01)
    vapour(puff, [(0.03 * math.sin(i * 2.1), -0.3 - i * 0.07, 0.03 * math.cos(i * 1.7), 0.045 + 0.007 * i) for i in range(6)], replace(VAPOUR, hex="#dcd4cc"), trail, 5)
    g = np.random.default_rng(8)
    for _ in range(60):
        t = g.random()
        q = g.uniform(0.002, 0.007)
        m.solid(trail, Mat("#ffc070", rough=0.5, glow=0.95, fuzz=0), sphere(q, 5).moved((g.normal(0, 0.03 + 0.05 * t), -0.25 - 0.46 * t, g.normal(0, 0.03 + 0.05 * t))))
    m.only("b", trail)
    m.pose("a", body=(0, 0, -42), fire=dict(s=0.8))
    m.pose("b", body=(0, 0, -54), fire=dict(s=1.25))
    return m


@toy
def satellite() -> Model:
    m = _plain("satellite", 0, 0.45)
    m.traits["floats"] = 1
    foil, alloy = Mat("#c08428", rough=0.2, metal=0.85, fuzz=0, stuff="metal"), steel("#b4b8bc", 0.3)
    c = m.clay(k=0.004, detail=130, tris=5200, joint=0.004)
    c.box("torso", (0, 0.44, 0), (0.135, 0.165, 0.13), 0.012, foil)
    c.bumps.append(lambda p: 0.01 * noise(p, 15, 3, 4, True))  # Crinkled gold blanket.
    for x in (-1, 1):
        for z in (-1, 1):
            m.solid("torso", alloy, block((0.006, 0.172, 0.006), 0.002).moved((x * 0.137, 0.44, z * 0.132)))
    for y in (0.27, 0.61):
        m.solid("torso", alloy, block((0.143, 0.006, 0.138), 0.003).moved((0, y, 0)))
    m.solid("torso", Mat("#202226", rough=0.4, fuzz=0), cylinder(0.052, 0.02, 0.004, 32, "z").moved((-0.05, 0.5, 0.14)))
    m.solid("torso", alloy, ring(0.052, 0.006, 32, 8, "z").moved((-0.05, 0.5, 0.16)))
    m.solid("torso", GLASS, sphere((0.045, 0.045, 0.012), 24).moved((-0.05, 0.5, 0.158)))
    m.solid("torso", steel("#8c9094", 0.4), block((0.036, 0.05, 0.007), 0.003).moved((0.07, 0.5, 0.137)), block((0.09, 0.024, 0.007), 0.003).moved((0, 0.36, 0.137)))
    for i in range(6):
        m.solid("torso", CHROME, cylinder(0.0045, 0.005, 0.001, 8, "z").moved((-0.075 + i * 0.03, 0.36, 0.146)))
    m.solid("torso", Mat("#c02418", rough=0.2, glow=0.6, fuzz=0), sphere(0.006, 8).moved((0.07, 0.535, 0.146)))
    m.solid("torso", steel("#6c6864", 0.36), lathe([(0.02, 0.0), (0.024, -0.02), (0.042, -0.055), (0.038, -0.055), (0.02, -0.02), (0, -0.018)], 26, 40).moved((0, 0.268, 0)))
    cell = Mat("#142450", rough=0.12, metal=0.45, fuzz=0)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.14, 0.44, 0), "body")
        m.solid(w, alloy, cylinder(0.0105, 0.045, 0.002, 12, "x").moved((s * 0.18, 0.44, 0)), rod([(s * 0.21, 0.44, 0), (s * 0.25, 0.56, 0)], 0.0045, 7, 1), rod([(s * 0.21, 0.44, 0), (s * 0.25, 0.32, 0)], 0.0045, 7, 1))
        for k in range(3):
            x = s * (0.32 + k * 0.158)
            m.solid(w, alloy, block((0.0765, 0.138, 0.0045), 0.002).moved((x, 0.44, 0)))
            for i in range(4):
                for j in range(7):
                    m.solid(w, cell, block((0.0166, 0.0178, 0.0012), 0, 0).moved((x + (i - 1.5) * 0.0365, 0.44 + (j - 3) * 0.0382, 0.0052)).toned(0.8 + 0.5 * ((i * 7 + j * 3 + k) % 5) / 5))
            if k:
                for y in (0.36, 0.52):
                    m.solid(w, STEEL, cylinder(0.0055, 0.012, 0.001, 8).moved((x - s * 0.079, y, 0)))
    dish = m.bone("tail1", (0.05, 0.62, 0), "body")
    way = turn((38, 0, -20))
    mid = vec((0.05, 0.72, 0.02))
    m.solid(dish, alloy, rod([(0.05, 0.61, 0), tuple(mid)], 0.0075, 9, 1))
    bowl = [(0, 0), (0.05, 0.009), (0.095, 0.033), (0.118, 0.054), (0.1155, 0.0565), (0.094, 0.036), (0.05, 0.012), (0, 0.003)]
    m.solid(dish, Mat("#d8d6d0", rough=0.36, fuzz=0), lathe(bowl, 44, 40).moved(mid, way))
    for a in np.arange(3) * 2.094:
        m.solid(dish, alloy, rod([tuple(mid + way @ vec((math.sin(a) * 0.1, 0.038, math.cos(a) * 0.1))), tuple(mid + way @ vec((0, 0.095, 0)))], 0.0022, 5, 1))
    m.solid(dish, BRASS, cylinder(0.0105, 0.009, 0.002, 14).moved(mid + way @ vec((0, 0.093, 0)), way))
    m.solid("torso", alloy, rod([(-0.09, 0.6, 0), (-0.09, 0.8, 0)], [0.0035, 0.0012], 6, 2), rod([(-0.12, 0.6, 0.06), (-0.17, 0.75, 0.1)], [0.0032, 0.001], 6, 2))
    waves = m.bone("waves", (0.05, 0.78, 0.04), "body")
    o, up = mid + way @ vec((0, 0.1, 0)), way @ UP
    side = way @ vec((1, 0, 0))
    for i in range(4):  # Ripples of radio, made just visible.
        r = 0.05 + i * 0.045
        m.solid(waves, Mat("#ffd890", rough=0.5, glow=0.85, fuzz=0), rod([tuple(o + up * math.cos(a) * r + side * math.sin(a) * r) for a in np.linspace(-0.62, 0.62, 13)], [0.0008, 0.0024, 0.0008], 5, 20))
    m.only("b", waves)
    m.pose("a", body=(0, 0, -8))
    m.pose("b", body=(0, 0, 8), tail1=(0, 0, 14))
    return m


@toy
def robot() -> Model:
    m = Model("robot", yaw=14)
    white, orange, dark, alloy = Mat("#c8c6be", rough=0.4, fuzz=0, stuff="metal"), paintwork("#b85414", 0.36), Mat("#1c1e22", rough=0.2, fuzz=0), steel("#94989c", 0.34)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.2, 0), body)
    head_ = m.bone("head", (0, 0.52, 0), body)
    c = m.clay(k=0.004, detail=140, tris=5200, joint=0.004)
    c.exact = False
    c.box("torso", (0, 0.35, 0), (0.135, 0.125, 0.1), 0.03, white)
    c.box(head_, (0, 0.71, 0), (0.17, 0.12, 0.125), 0.045, white)
    c.weather(0.0022, 24, 5, 3)
    c.patch(lambda p: 0.03 + 0.06 * noise(p, 22, 7), Mat("#7c7468", rough=0.6, fuzz=0, stuff="metal"))
    m.solid(head_, dark, block((0.142, 0.084, 0.008), 0.007, 2).moved((0, 0.712, 0.122)))
    m.solid(head_, alloy, *(cylinder(0.0045, 0.003, 0.001, 8, "z").moved((x, y, 0.127)) for x in (-0.152, 0.152) for y in (0.62, 0.805)))
    m.solid(head_, RUBBER, *(ring(0.043, 0.0085, 26, 8).moved((0, 0.485 + i * 0.0165, 0)) for i in range(7)))
    lit = Mat("#ffd084", rough=0.3, glow=0.95, fuzz=0)
    for s, t in LR:
        eye = m.bone(f"eye{t}", (s * 0.062, 0.725, 0.128), head_)  # A ring of small lamps for each eye.
        for i in range(14):
            a = i * 2 * math.pi / 14
            m.solid(eye, lit, sphere((0.0062, 0.0062, 0.004), 8).moved((s * 0.062 + math.sin(a) * 0.027, 0.725 + math.cos(a) * 0.027, 0.131)))
        m.solid(head_, GLASS, sphere((0.0165, 0.0165, 0.009), 18).moved((s * 0.062, 0.725, 0.13)))
        m.solid(head_, alloy, ring(0.0185, 0.0028, 24, 7, "z").moved((s * 0.062, 0.725, 0.131)))
        m.solid(head_, orange, cylinder(0.046, 0.018, 0.005, 30, "x").moved((s * 0.185, 0.712, 0)))
        m.solid(head_, alloy, cylinder(0.026, 0.024, 0.003, 24, "x").moved((s * 0.187, 0.712, 0)))
        a = m.bone(f"arm{t}", (s * 0.15, 0.42, 0), body)
        m.solid(a, orange, sphere(0.044, 22).moved((s * 0.17, 0.42, 0)))
        m.solid(a, alloy, cylinder(0.024, 0.05, 0.003, 18, "x").moved((s * 0.165, 0.42, 0)))
        elbow, wrist = vec((s * 0.215, 0.315, 0.01)), vec((s * 0.215, 0.225, 0.06))
        m.solid(a, alloy, rod([(s * 0.182, 0.395, 0), tuple(elbow)], 0.0165, 12, 1), rod([tuple(elbow), tuple(wrist)], 0.015, 12, 1))
        m.solid(a, orange, cylinder(0.026, 0.022, 0.004, 22, "x").moved(elbow))
        m.solid(a, white, rod([tuple(elbow * 0.7 + wrist * 0.3), tuple(elbow * 0.12 + wrist * 0.88)], 0.0245, 16, 1))
        m.solid(a, RUBBER, rod([(s * 0.196, 0.4, -0.022), (s * 0.236, 0.34, -0.03), (s * 0.236, 0.27, 0.0), (s * 0.224, 0.235, 0.03)], 0.0055, 7, 18))
        m.solid(a, dark, cylinder(0.022, 0.0095, 0.003, 20).moved(wrist, (60, 0, 0)))
        for q in (-1, 1):  # A gripper.
            base = wrist + vec((q * 0.0165, -0.012, 0.012))
            m.solid(a, alloy, rod([tuple(base), tuple(base + vec((q * 0.0165, -0.024, 0.014))), tuple(base + vec((q * 0.0045, -0.052, 0.03)))], [0.0075, 0.007, 0.0055], 7, 8))
            m.solid(a, RUBBER, sphere((0.0075, 0.011, 0.0075), 10).moved(base + vec((q * 0.002, -0.05, 0.029))))
        g = m.bone(f"leg{t}", (s * 0.075, 0.22, 0), body)
        m.solid(g, alloy, cylinder(0.03, 0.022, 0.003, 20, "x").moved((s * 0.075, 0.222, 0)), rod([(s * 0.075, 0.22, 0), (s * 0.075, 0.13, 0.016), (s * 0.075, 0.055, -0.006)], 0.0165, 12, 8, smooth=False))
        m.solid(g, orange, cylinder(0.025, 0.021, 0.004, 22, "x").moved((s * 0.075, 0.13, 0.016)))
        m.solid(g, RUBBER, *(ring(0.022, 0.006, 20, 7).moved((s * 0.075, 0.066 + i * 0.012, -0.004 + i * 0.002)) for i in range(4)))
        m.solid(g, white, block((0.044, 0.022, 0.074), 0.018, 2).moved((s * 0.08, 0.034, 0.022)))
        m.solid(g, RUBBER, block((0.047, 0.0085, 0.079), 0.004).moved((s * 0.08, 0.0085, 0.022)))
    for i in range(7):  # Its mouth is a row of lamps too.
        x = (i - 3) * 0.0145
        m.solid(head_, lit, sphere((0.0042, 0.0042, 0.003), 7).moved((x, 0.664 + 0.0009 * (i - 3) ** 2, 0.1305)))
    m.traits["blinks"] = ["eyeL", "eyeR"]
    m.solid("torso", steel("#6c7074", 0.4), block((0.09, 0.052, 0.006), 0.004).moved((0, 0.375, 0.1)))
    for i, hexed in enumerate(("#d83424", "#e0a020", "#34a05c", "#3488d0")):
        m.solid("torso", Mat(hexed, rough=0.22, glow=0.55, fuzz=0), cylinder(0.0095, 0.006, 0.002, 16, "z").moved((-0.054 + i * 0.036, 0.397, 0.108)))
        m.solid("torso", CHROME, ring(0.0105, 0.0022, 18, 6, "z").moved((-0.054 + i * 0.036, 0.397, 0.107)))
    for i in range(6):
        m.solid("torso", dark, block((0.066, 0.0022, 0.0015), 0.001).moved((0, 0.367 - i * 0.0062, 0.1068)))
    for x in (-0.12, 0.12):
        for y in (0.245, 0.455):
            m.solid("torso", alloy, cylinder(0.0052, 0.003, 0.001, 6, "z").moved((x, y, 0.1)))
    for i in range(5):
        m.solid("torso", orange if i % 2 == 0 else dark, block((0.013, 0.0095, 0.0014), 0, 0).moved((-0.052 + i * 0.026, 0.27, 0.1005), turn((0, 0, -24))))
    m.solid(head_, alloy, rod([(0, 0.825, 0), (0, 0.93, 0)], 0.0055, 8, 1), cylinder(0.018, 0.009, 0.003, 18).moved((0, 0.832, 0)))
    bulb = m.bone("tail1", (0, 0.93, 0), head_)
    m.solid(bulb, Mat("#e02c1c", rough=0.1, glow=0.75, fuzz=0), sphere((0.02, 0.025, 0.02), 16).moved((0, 0.95, 0)))
    m.solid(bulb, BRASS, cylinder(0.013, 0.008, 0.002, 16).moved((0, 0.93, 0)))
    m.pose("b", armL=(0, 0, 104), armR=(0, 0, -104), head=(0, 0, 8), tail1=dict(s=1.3))
    return m


@toy
def alien() -> Model:
    """It might have grown up in a pond, if there were ponds where it lives."""
    m = Model("alien", yaw=0)
    skin, pale, dark = wet("#6c9c44", 0.24), wet("#c8d098", 0.26), wet("#34582c", 0.24)
    grit = Mat("#8c867c", rough=0.95, fuzz=0, stuff="regolith")
    body = m.bone("body", (0, 0.1, 0))
    m.bone("torso", (0, 0.1, 0), body)
    m.bone("head", (0, 0.45, 0), body)
    c = m.clay(k=0.05, detail=150, tris=8500)
    c.exact = False
    b = Build(m, c, vec((0, 0.6, 0.03)), np.eye(3, dtype=F))
    c.limb("torso", (0, 0.08, 0), (0, 0.42, 0), 0.13, 0.1, skin)
    c.ball("torso", (0, 0.24, 0.02), (0.14, 0.13, 0.125), skin)
    c.ball("head", (0, 0.62, 0), (0.2, 0.15, 0.155), skin)
    c.ball("head", (0, 0.545, 0.06), (0.145, 0.085, 0.125), skin, k=0.06)
    for x in (-0.105, 0.0, 0.105):
        c.ball("head", (x, 0.665 + (0.03 if x == 0 else 0), 0.1), 0.055, skin, k=0.03)
    for x, tilt in ((-0.09, -0.07), (0.0, 0.0), (0.09, 0.07)):  # Feelers.
        c.tube("head", [(x, 0.74, -0.03), (x + tilt * 0.5, 0.84, -0.02), (x + tilt * 1.2, 0.92, 0.02)], [0.0185, 0.0105, 0.0095], skin, 8, k=0.025)
        c.ball("head", (x + tilt * 1.25, 0.932, 0.026), (0.0215, 0.0225, 0.0215), pale, k=0.01)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.11, 0.37, 0.04), body)
        c.limb(a, (s * 0.1, 0.37, 0.03), (s * 0.19, 0.27, 0.08), 0.034, 0.024, skin, k=0.03)
        c.limb(a, (s * 0.19, 0.27, 0.08), (s * 0.255, 0.255, 0.14), 0.024, 0.02, skin, k=0.01)
        for i in (-1, 0, 1):
            tip = (s * (0.305 + 0.01 * (1 - abs(i))), 0.255 + i * 0.03, 0.17 + 0.01 * (i == 0))
            c.limb(a, (s * 0.255, 0.255, 0.14), tip, 0.0125, 0.009, skin, k=0.012)
            c.ball(a, tip, 0.0145, pale, k=0.006)
    c.weather(0.004, 26, 3, 2)
    c.patch(lambda p: d_ball(p, (0, 0.25, 0.13), (0.085, 0.15, 0.08)) + 0.02 * noise(p, 12, 3), pale, on="torso")
    c.patch(lambda p: 0.022 + 0.06 * noise(p, 13, 4) - 0.14 * np.clip(p[:, 1] - 0.62, 0, 0.1), dark, on=("head", "torso"))
    lips(b, -0.07, 0.115, 0.0, smile=0.18, mat=wet("#2c401c", 0.3), thick=0.0046)
    for s in (-1, 1):
        m.solid("head", NOSE, sphere((0.0042, 0.0055, 0.003), 7).moved(c.hit((s * 0.012, 0.578, 1), (0, 0, -1))[0]))
    eyes(b, 0.105, 0.07, 0.039, side=8, iris="#c88c1c", white="#c88c1c", pupil=26, ring=72, lid=skin, rim=dark, out=0.44, look=("open", "wide"))
    eyes(b, 0.0, 0.1, 0.041, side=0, iris="#c88c1c", white="#c88c1c", pupil=26, ring=72, lid=skin, rim=dark, out=0.44, look=("open", "soft"), one=1, tag="M")
    o = m.bone("mouth_open", (0, 0.53, 0.17), "head")
    p, n = c.hit((0, 0.522, 1), (0, 0, -1))
    m.solid(o, Mat("#3c1420", rough=0.3, fuzz=0), sphere((0.046, 0.026, 0.012), 20).moved(p, facing(n)))
    m.solid(o, TONGUE_WET, sphere((0.03, 0.0135, 0.011), 16).moved(p + n * 0.003 - vec((0, 0.01, 0)), facing(n)))
    m.solid(o, dark, ring(1, 0.1, 30, 8, "z").moved(p + n * 0.001, facing(n), (0.047, 0.027, 0.03)))
    m.only("b", o)
    crater = m.clay(k=0.05, detail=140, tris=5200, joint=0.01)
    crater.ring("root", (0, 0.045, 0), 0.31, 0.1, grit)
    crater.weather(0.05, 9, 4, 5)
    crater.cut(lambda p: p[:, 1], 0.006)
    g = np.random.default_rng(5)
    for i in range(16):
        a, q = g.uniform(0, 6.283), g.uniform(0.27, 0.42)
        r = g.uniform(0.016, 0.045)
        try:
            p, _ = crater.hit((math.sin(a) * q, 1, math.cos(a) * q), (0, -1, 0))
        except ValueError:
            continue
        crater.cut(lambda v, p=p, r=r: d_ball(v, tuple(p + vec((0, r * 0.35, 0))), r), 0.014)
    _pebbles(m, 0.42, 40, 6)
    m.solids = [(bone, replace(mat, hex=mix(mat.hex, "#8c867c", 0.75)) if bone == "root" else mat, s) for bone, mat, s in m.solids]
    m.pose("a", body=dict(t=(0, -0.26, 0)), armL=(0, 0, -30), armR=(0, 0, 30))
    m.pose("b", armL=(0, 0, 80), armR=(0, 0, -80), head=(0, 0, 7))
    return m


# --- lamps, sirens and bells ---------------------------------------------------------------------


def _motes(m: Model, bone: str, mid: Vec, r0: float, r1: float, count: int, hexed: str, seed: int = 4) -> None:
    """Dust, caught in the light."""
    g = np.random.default_rng(seed)
    for _ in range(count):
        a, q = g.uniform(-2.1, 2.1), g.uniform(r0, r1)
        s = g.uniform(0.0018, 0.0052) * (1.25 - 0.5 * (q - r0) / (r1 - r0))
        m.solid(bone, Mat(hexed, rough=0.5, glow=0.95, fuzz=0), sphere(s, 6).moved((mid[0] + math.sin(a) * q, mid[1] + math.cos(a) * q, mid[2] + g.uniform(-0.05, 0.16))))


def _lampish(name: str, cloth_: str, lit: str, foot: Mat, pleats: int) -> Model:
    """A bedside lamp that really lights up: the lit shade takes the place of the dark one."""
    m = _plain(name, 0, 0.1)
    m.bones["head"].at[:] = (0, 0.4, 0)
    seg, rows = pleats * 6, 14
    a = np.linspace(0, 2 * np.pi, seg + 1)
    t = np.linspace(0, 1, rows + 1)
    rad = np.interp(t, [0, 0.5, 1], [0.345, 0.27, 0.185])[:, None] * (1 + 0.016 * np.cos(a * pleats)[None])
    p = np.stack([np.sin(a)[None] * rad, 0.39 + t[:, None] * 0.4 + 0 * rad, np.cos(a)[None] * rad], axis=2)
    for bone, hexed, glow_ in (("dark", cloth_, 0.0), ("lit", lit, 0.92)):
        q = m.bone(bone, (0, 0.42, 0), "head")
        shine = (0.72 + 0.5 * np.exp(-(((t - 0.42) / 0.3) ** 2)))[:, None] * (1 - 0.1 * (np.cos(a * pleats)[None] < -0.4))
        _surface(m, q, Mat(hexed, rough=0.9, fuzz=0.4 if not glow_ else 0, glow=glow_, stuff="cloth"), p, (shine if glow_ else 1 - 0.18 * (np.cos(a * pleats)[None] < -0.4) + 0 * shine)[..., None] * np.ones(3), p - vec((0, 0.55, 0)))
        _surface(m, q, Mat("#d8ccb0" if not glow_ else "#fff4d8", rough=0.9, fuzz=0, glow=0.0 if not glow_ else 0.98), p * vec((0.985, 1, 0.985)), None, -(p - vec((0, 0.55, 0))))
        for y, r in ((0.392, 0.346), (0.789, 0.186)):
            m.solid(q, Mat(mix(cloth_, "#4c3420", 0.4), rough=0.7, fuzz=0.2, glow=0.35 if glow_ else 0, stuff="cloth"), ring(r, 0.0062, 72, 8).moved((0, y, 0)))
        m.solid(q, Mat("#fff6e0" if glow_ else "#e0dcd0", rough=0.2, glow=0.99 if glow_ else 0, fuzz=0), lathe([(0, 0.6), (0.026, 0.592), (0.042, 0.56), (0.036, 0.52), (0.018, 0.485), (0.017, 0.46)], 22, 60))
    m.solid("torso", foot, lathe([(0, 0.385), (0.026, 0.385), (0.03, 0.36), (0.045, 0.335), (0.088, 0.25), (0.106, 0.17), (0.095, 0.1), (0.07, 0.062), (0.088, 0.05), (0.11, 0.042), (0.115, 0.03), (0, 0.03)], 44, 34))
    m.solid("torso", BRASS, lathe([(0, 0.46), (0.017, 0.46), (0.019, 0.42), (0.013, 0.415), (0.013, 0.385), (0.028, 0.38), (0.03, 0.372), (0, 0.372)], 26, 40), lathe([(0, 0.032), (0.122, 0.032), (0.128, 0.026), (0.128, 0.006), (0.122, 0.0), (0, 0.0)], 44, 40))
    m.solid("torso", BRASS, rod([(0.0, 0.8, 0), (0.0, 0.83, 0)], 0.004, 8, 1), sphere((0.0125, 0.0165, 0.0125), 14).moved((0, 0.84, 0)), *(rod([(0, 0.79, 0), (math.sin(q) * 0.185, 0.788, math.cos(q) * 0.185)], 0.0026, 6, 1) for q in np.arange(3) * 2.094))
    chain = [(0.02, 0.44 - i * 0.0085, 0.02) for i in range(15)]
    m.solid("torso", BRASS, *(sphere(0.0033, 6).moved(q) for q in chain), sphere((0.0065, 0.0095, 0.0065), 9).moved((0.02, 0.305, 0.02)))
    m.solid("torso", Mat("#4c3824", rough=0.8, fuzz=0.3, stuff="cloth"), rod([(0, 0.012, -0.12), (0.05, 0.005, -0.2), (0.16, 0.005, -0.23), (0.26, 0.005, -0.16)], 0.0052, 7, 24))
    m.only("a", "dark")
    m.only("b", "lit")
    glow_ = m.bone("spinrays", (0, 0.58, -0.05), "body")
    _motes(m, glow_, (0, 0.56, 0.0), 0.3, 0.52, 70, "#ffe0a0")
    m.only("b", glow_)
    m.traits["lights"] = 1
    return m


@toy
def count_light() -> Model:
    return _lampish("count-light", "#8c9498", "#ffd884", Mat("#5c3c24", rough=0.3, fuzz=0, stuff="wood"), 34)


@toy
def lamp() -> Model:
    return _lampish("lamp", "#c8bc98", "#ffe0a0", Mat("#2c5470", rough=0.08, fuzz=0), 28)


@toy
def siren() -> Model:
    m = _plain("siren", 0, 0.1)
    m.traits["floats"] = 0.6
    dome = [(0, 0.63), (0.11, 0.622), (0.2, 0.58), (0.25, 0.5), (0.268, 0.38), (0.272, 0.235)]
    line = curve([(x, y, 0) for x, y in dome], 26)
    for bone, hexed, glow_ in (("dark", "#143c94", 0.12), ("lit", "#3c8cff", 0.93)):
        b = m.bone(bone, (0, 0.24, 0), "body")
        s_ = lathe([(float(x), float(y)) for x, y, _ in line[::-1]], 96, 80)
        a, y = np.arctan2(s_.v[:, 0], s_.v[:, 2]), s_.v[:, 1]
        rib = np.cos(a * 32)  # The glass is moulded in ribs, to spread the light.
        v = s_.v * (1 + 0.012 * rib * np.clip((0.6 - y) * 12, 0, 1))[:, None] * vec((1, 0, 1)) + s_.v * vec((0, 1, 0))
        tone = (0.78 + 0.3 * np.clip(rib, 0, 1)) * (1 if not glow_ > 0.5 else 0.7 + 0.7 * np.exp(-(((y - 0.42) / 0.12) ** 2)))
        m.solid(b, Mat(hexed, rough=0.05, glow=glow_, fuzz=0), Solid(v.astype(F), s_.n, s_.f, (tone[:, None] * np.ones(3)).astype(F)))
        if glow_ > 0.5:
            m.solid(b, Mat("#e8f4ff", rough=0.2, glow=0.99, fuzz=0), sphere((0.05, 0.075, 0.03), 20).moved((0, 0.42, 0.245)))
    m.solid("body", CHROME, lathe([(0, 0.24), (0.29, 0.24), (0.3, 0.232), (0.3, 0.215), (0.286, 0.205), (0.29, 0.13), (0.325, 0.112), (0.345, 0.085), (0.35, 0.03), (0.345, 0.0), (0, 0)], 64, 35))
    m.solid("body", RUBBER, ring(0.352, 0.0135, 60, 9).moved((0, 0.018, 0)), ring(0.279, 0.0085, 60, 8).moved((0, 0.242, 0)))
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        m.solid("body", STEEL, cylinder(0.0125, 0.005, 0.002, 6).moved((math.sin(a) * 0.318, 0.116, math.cos(a) * 0.318)))
    m.only("a", "dark")
    m.only("b", "lit")
    rays = m.bone("spinrays", (0, 0.5, -0.05), "body")
    _motes(m, rays, (0, 0.42, 0.0), 0.32, 0.56, 80, "#a0d0ff", 6)
    m.only("b", rays)
    m.traits["flashes"] = 1
    return m


@toy
def alarm_bell() -> Model:
    m = _plain("alarm-bell", 0, 0.8)
    red = paintwork("#a01810", 0.16)
    # A gong on a cast-iron box, with an electric hammer underneath.
    m.solid("torso", red, lathe([(0, 0.17), (0.05, 0.168), (0.18, 0.15), (0.285, 0.105), (0.335, 0.045), (0.35, 0.0), (0.352, -0.012), (0.342, -0.012), (0.33, 0.02), (0.27, 0.09), (0, 0.14)][::-1], 72, 40, "z").moved((0, 0.55, 0.02)))
    m.solid("torso", CHROME, lathe([(0, 0.192), (0.02, 0.19), (0.028, 0.18), (0.028, 0.168), (0, 0.168)][::-1], 28, 40, "z").moved((0, 0.55, 0.02)), cylinder(0.013, 0.01, 0.002, 6, "z").moved((0, 0.55, 0.215)))
    m.solid("torso", CHROME, ring(0.351, 0.005, 72, 8, "z").moved((0, 0.55, 0.01)))
    m.solid("torso", IRON, block((0.09, 0.12, 0.05), 0.012, 2).moved((0, 0.55, -0.05)), cylinder(0.12, 0.014, 0.004, 36, "z").moved((0, 0.55, -0.1)))
    m.solid("torso", IRON, block((0.055, 0.052, 0.045), 0.01, 2).moved((0, 0.155, -0.03)))
    m.solid("torso", BRASS, *(cylinder(0.0062, 0.003, 0.001, 8, "z").moved((x, 0.12, 0.016)) for x in (-0.036, 0.036)), *(cylinder(0.0062, 0.003, 0.001, 8, "z").moved((x, 0.19, 0.016)) for x in (-0.036, 0.036)))
    m.solid("torso", STEEL, rod([(0, 0.16, 0.0), (0.1, 0.13, 0.01), (0.2, 0.19, 0.01)], 0.0062, 8, 14), sphere(0.026, 18).moved((0.21, 0.205, 0.01)))
    m.solid("torso", Mat("#2c2c2e", rough=0.8, fuzz=0, stuff="leather"), rod([(0, 0.66, -0.1), (0.02, 0.86, -0.11), (0.0, 1.0, -0.1)], 0.011, 9, 14))
    zap = m.bone("zap", (0, 0.5, 0), "body")
    for s in (-1, 1):  # The air shivers beside it.
        for k in range(4):
            r = 0.395 + k * 0.026
            m.solid(zap, Mat("#ffe8c0", rough=0.5, glow=0.75, fuzz=0), rod([(s * math.sin(a) * r, 0.55 + math.cos(a) * r, 0.02) for a in np.linspace(1.15 - 0.07 * k, 1.95 + 0.07 * k, 13)], [0.0004, 0.0024 - 0.0004 * k, 0.0004], 5, 22))
    m.only("b", zap)
    m.pose("b", torso=(0, 0, 9))
    m.traits["shivers"] = 1
    return m


# --- toys and household --------------------------------------------------------------------------


@toy
def ball() -> Model:
    """A beach ball."""
    m = _plain("ball", 0, 0.4)
    d, p, lat, lon = _globe(60, 144, 0.44, (0, 0.45, 0))
    way = turn((14, 0, -16))
    hues = [np.array(Mat(h).rgb) for h in ("#d8a01c", "#a81c14", "#e4e0d4", "#14549c", "#e4e0d4", "#2c7c34")]
    i = np.floor((lon + 180) / 60 + 1e-4).astype(int) % 6
    tone = np.array(hues)[i]
    edge = np.abs(((lon + 180) % 60) - 30) / 30
    near = np.exp(-(((1 - edge) * 30 * np.cos(np.radians(lat)) / 0.9) ** 2))
    q = p - d * (0.0032 * near)[..., None]
    tone = tone * (1 - 0.32 * near[..., None])
    pole = np.abs(lat) > 79
    tone = np.where(pole[..., None], np.array(hues[2]), tone)
    mid = vec((0, 0.45, 0))
    turned = lambda v: mid + (v - mid) @ way.T  # noqa: E731
    _ball_of(m, "torso", Mat("#ffffff", rough=0.16, fuzz=0.15, stuff="leather"), d @ way.T, turned(q), tone)
    top = turned(mid + vec((0, 0.44, 0)))
    m.solid("torso", Mat("#d8d4c8", rough=0.3, fuzz=0), cylinder(0.016, 0.006, 0.003, 18).moved(top, way), cylinder(0.0075, 0.012, 0.002, 12).moved(top + way @ vec((0, 0.006, 0)), way))
    m.pose("b", torso=dict(s=(1.1, 0.86, 1.1)))
    return m


@toy
def teddy() -> Model:
    """An old bear of mohair and straw, with boot-button eyes and a patch."""
    m = Model("teddy", yaw=0)
    plush, pad = wool("#a8743c", 0.018), fabric("#c8ac80")
    thread = Mat("#2c1c14", rough=0.8, fuzz=0.2, stuff="cloth")
    body = m.bone("body", (0, 0.1, 0))
    m.bone("torso", (0, 0.1, 0), body)
    m.bone("head", (0, 0.46, 0.01), body)
    c = m.clay(k=0.02, detail=130, tris=5600, joint=0.012)
    c.exact = False
    c.ball("torso", (0, 0.27, -0.01), (0.148, 0.185, 0.13), plush)
    c.ball("torso", (0, 0.21, 0.02), (0.155, 0.14, 0.135), plush, k=0.05)
    h = m.clay(k=0.03, detail=130, tris=4600, joint=0.012)
    h.exact = False
    b = Build(m, h, vec((0, 0.6, 0.0)), np.eye(3, dtype=F))
    h.ball("head", (0, 0.6, 0), (0.16, 0.145, 0.14), plush)
    h.ball("head", (0, 0.565, 0.12), (0.075, 0.06, 0.066), plush, k=0.02)
    for s, t in LR:
        e = m.bone(f"ear{t}", (s * 0.11, 0.7, -0.01), "head")
        g = m.clay(k=0.008, detail=56, tris=700, joint=0.006)
        g.ball(e, (s * 0.125, 0.722, -0.01), (0.056, 0.056, 0.024), plush, (0, 0, s * -20))
        g.cut(lambda p, s=s: d_ball(p, (s * 0.127, 0.722, 0.022), (0.038, 0.038, 0.02)), 0.006)
        g.patch(lambda p, s=s: d_ball(p, (s * 0.127, 0.722, 0.022), (0.041, 0.041, 0.024)), pad)
        a = m.bone(f"arm{t}", (s * 0.125, 0.4, 0.02), body)
        g = m.clay(k=0.02, detail=70, tris=1300, joint=0.01)
        g.limb(a, (s * 0.125, 0.4, 0.015), (s * 0.16, 0.24, 0.07), 0.058, 0.05, plush)
        g.ball(a, (s * 0.163, 0.222, 0.078), (0.05, 0.05, 0.05), plush)
        g.patch(lambda p, s=s: d_ball(p, (s * 0.158, 0.198, 0.118), (0.04, 0.034, 0.034)), pad)
        l = m.bone(f"leg{t}", (s * 0.095, 0.12, 0.06), body)
        g = m.clay(k=0.03, detail=80, tris=1700, joint=0.01)
        g.limb(l, (s * 0.09, 0.12, 0.03), (s * 0.13, 0.085, 0.22), 0.075, 0.062, plush)
        g.ball(l, (s * 0.133, 0.1, 0.255), (0.062, 0.076, 0.04), plush)
        g.patch(lambda p, s=s: d_ball(p, (s * 0.135, 0.1, 0.302), (0.05, 0.064, 0.03)), pad)
        for i in (-1, 0, 1):
            m.solid(l, thread, rod([(s * 0.135 + i * 0.018, 0.162, 0.283), (s * 0.135 + i * 0.018, 0.178, 0.262)], 0.0026, 5, 2))
        p, n = h.hit((s * 0.062, 0.632, 1), (0, 0, -1))
        m.solid("head", Mat("#100c0a", rough=0.06, fuzz=0), sphere((0.0175, 0.0175, 0.01), 18).moved(p + n * 0.004, facing(n)))
        m.solid("head", GLINT, sphere(0.0024, 6).moved(p + n * 0.013 + vec((-0.005, 0.006, 0))))
        h.trim(tuple(p), 0.03, 0.2, 0.02)
        m.pose("a", **{f"leg{t}": (-8, s * 10, 0), f"arm{t}": (-14, 0, s * 20)})
        m.pose("b", **{f"leg{t}": (-8, s * 10, 0), f"arm{t}": (-30, 0, s * 92)})
    p, n = h.hit((0, 0.592, 1), (0, 0, -1))
    for i in range(11):  # A nose, stitched in wool.
        x = (i - 5) * 0.0044
        m.solid("head", thread, rod([p + vec((x, 0.0105, 0.002 - 9 * x * x)), p + vec((x * 0.72, -0.0125 + 14 * x * x, 0.004 - 9 * x * x))], 0.0027, 5, 2))
    for q in ([(0, 0.578), (0, 0.556)], [(0, 0.556), (-0.014, 0.545), (-0.03, 0.548)], [(0, 0.556), (0.014, 0.545), (0.03, 0.548)]):
        m.solid("head", thread, rod([tuple(h.hit((x, y, 1), (0, 0, -1))[0] + vec((0, 0, 0.0085))) for x, y in q], 0.0028, 6, 8))
    seam = [tuple(c.hit((0, y, 1), (0, 0, -1))[0] + vec((0, 0, 0.002))) for y in np.linspace(0.12, 0.43, 12)]
    m.solid("torso", thread, rod(seam, 0.0016, 5, 20))
    patch_at, n = c.hit((0.075, 0.25, 1), (0, 0, -1))
    f = facing(n) @ turn((0, 0, 8))
    m.solid("torso", fabric("#7c3428"), block((0.036, 0.036, 0.0045), 0.002, 1).moved(patch_at + n * 0.012, f))
    for i in range(16):
        side, u = divmod(i, 4)
        u = (u - 1.5) * 0.0185
        at = ((u, 0.036), (0.036, u), (u, -0.036), (-0.036, u))[side]
        d = ((0, 0.006), (0.006, 0), (0, 0.006), (0.006, 0))[side]
        m.solid("torso", Mat("#dccca8", rough=0.8, fuzz=0.2, stuff="cloth"), rod([patch_at + n * 0.0168 + f @ vec((at[0] - d[0], at[1] - d[1], 0)), patch_at + n * 0.0168 + f @ vec((at[0] + d[0], at[1] + d[1], 0))], 0.0016, 5, 1))
    c.trim(tuple(patch_at), 0.052, 0.0, 0.02)
    ribbon = Mat("#8c1c1c", rough=0.4, fuzz=0.5, stuff="cloth")
    bow = m.clay(k=0.006, detail=80, tris=1600, joint=0.01)
    bow.ring("body", (0, 0.455, 0.005), 0.088, 0.0135, ribbon, rot=(12, 0, 0))
    for s in (-1, 1):
        bow.ball("body", (s * 0.045, 0.452, 0.122), (0.042, 0.03, 0.016), ribbon, (0, s * -14, s * 12))
        bow.cut(lambda p, s=s: d_ball(p, (s * 0.052, 0.452, 0.124), (0.024, 0.016, 0.03), (0, 0, s * 12)), 0.005)
        bow.limb("body", (s * 0.008, 0.44, 0.122), (s * 0.034, 0.375, 0.142), 0.0105, 0.0175, ribbon)
    bow.ball("body", (0, 0.45, 0.13), (0.014, 0.0165, 0.013), ribbon)
    m.comb("head", lambda p: p - vec((0, 0.6, 0.0)))
    m.pose("b", head=(-8, 0, 6))
    return m


@toy
def toy_windmill() -> Model:
    """A paper windmill on a stick."""
    m = Model("toy-windmill", yaw=0)
    body = m.bone("body", (0, 0.0, 0))
    m.solid(body, timber("#a8845c", "y", 0.6), cylinder(0.0115, 0.33, 0.003, 14).moved((0, 0.35, 0)))
    m.solid(body, timber("#7c5838", "x", 0.5), lathe([(0, 0.045), (0.02, 0.045), (0.024, 0.04), (0.09, 0.03), (0.1, 0.02), (0.1, 0.0), (0, 0.0)], 40, 40))
    sails = m.bone("spinsails", (0, 0.68, 0.05), body)
    m.traits["spinsails"] = "z"
    paper = lambda h: Mat(h, rough=0.7, fuzz=0.3, stuff="leaf")  # noqa: E731
    k = 18
    for i, front in enumerate(("#b02c20", "#d8a024", "#1c5c94", "#3c7c3c")):
        # One corner of a square of paper, brought round to the pin.
        u, v = np.meshgrid(np.linspace(0, 1, k + 1), np.linspace(0, 1, k + 1), indexing="ij")
        a, b_, d = vec((0, 0, 0)), vec((0.24, 0.24, 0)), vec((0.0, 0.245, 0))
        flat = a * (1 - u)[..., None] + (b_ * (1 - v)[..., None] + d * v[..., None]) * u[..., None]
        bend = np.clip(v, 0, 1) ** 1.3 * u
        curl_ = flat.copy()
        curl_[..., 0] = flat[..., 0] * (1 - 0.15 * bend) - 0.012 * bend
        curl_[..., 1] = flat[..., 1] - 0.22 * bend * (0.3 + 0.7 * v)
        curl_[..., 2] = 0.105 * np.sin(np.clip(bend * 1.25, 0, 1) * np.pi) ** 0.9 + 0.012 * v
        w = turn((0, 0, i * 90))
        p = vec((0, 0.68, 0.05)) + curl_ @ w.T
        _surface(m, sails, paper(front), p, None, None)
    m.solid(sails, BRASS, sphere((0.0145, 0.0145, 0.0085), 18).moved((0, 0.68, 0.082)), cylinder(0.0035, 0.045, 0.001, 8, "z").moved((0, 0.68, 0.035)))
    m.traits["whirls"] = 1
    return m


@toy
def coat_stand() -> Model:
    m = _plain("coat-stand", 0, 0.1)
    beech = timber("#6c4424", "y", 0.34)
    m.solid("body", beech, lathe([(0, 1.02), (0.012, 1.016), (0.02, 1.0), (0.012, 0.982), (0.017, 0.965), (0.017, 0.18), (0.028, 0.15), (0.03, 0.09), (0.02, 0.06), (0, 0.06)], 26, 40).moved((0, 0, -0.05)))
    for i in range(4):
        a = i * math.pi / 2 + 0.6
        d = vec((math.sin(a), 0, math.cos(a)))
        m.solid("body", beech, rod([vec((0, 0.14, -0.05)) + d * 0.02, vec((0, 0.1, -0.05)) + d * 0.09, vec((0, 0.02, -0.05)) + d * 0.17, vec((0, 0.012, -0.05)) + d * 0.21], [0.0145, 0.014, 0.0125, 0.01], 10, 16))
        m.solid("body", beech, rod([vec((0, 0.86, -0.05)) + d * 0.012, vec((0, 0.88, -0.05)) + d * 0.075, vec((0, 0.945, -0.05)) + d * 0.1, vec((0, 0.955, -0.05)) + d * 0.085], [0.0085, 0.0085, 0.0075, 0.01], 9, 14))
    # In the dark it looks like somebody. With the light on it is only a coat.
    for bone, coat_, hat_, lit in (("dark", "#45465e", "#3a3a50", False), ("lit", "#a8642c", "#3c4c3c", True)):
        b = m.bone(bone, (0, 0.5, 0), "body")
        wool_, felt = Mat(coat_, rough=1, fuzz=0.6 if lit else 0.1, stuff="cloth"), Mat(hat_, rough=1, fuzz=0.6 if lit else 0.1, stuff="cloth")
        c = m.clay(k=0.035, detail=130, tris=5200, joint=0.004)
        c.exact = False
        c.limb(b, (0, 0.2, -0.01), (0, 0.62, -0.01), 0.165, 0.1, wool_)
        c.ball(b, (0, 0.66, -0.01), (0.125, 0.05, 0.065), wool_)
        for s in (-1, 1):
            c.limb(b, (s * 0.115, 0.655, 0), (s * 0.2, 0.42, 0.02), 0.05, 0.047, wool_, k=0.02)
            c.limb(b, (s * 0.2, 0.42, 0.02), (s * 0.205, 0.3, 0.055), 0.047, 0.044, wool_, k=0.01)
            c.cut(lambda p, s=s: d_limb(p, (s * 0.206, 0.3, 0.056), (s * 0.208, 0.2, 0.08), 0.034, 0.04), 0.004)
        c.bumps.append(lambda p: 0.011 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 9 + 1.5 * noise(p, 4, 2)) * np.clip((0.55 - p[:, 1]) * 4, 0, 1) + 0.008 * noise(p * vec((1, 0.5, 1)), 13, 3, 3, True))
        c.cut(lambda p: p[:, 1] - 0.13, 0.008)
        c.cut(lambda p: np.maximum(np.abs(p[:, 0]) - 0.004 - 0.05 * np.clip(0.5 - p[:, 1], 0, 1), 0.05 - p[:, 2]), 0.004)
        for s in (-1, 1):
            c.slab(b, (s * 0.034, 0.655, 0.066), blob([(-0.012, 0.05), (0.03, 0.035), (0.022, -0.03), (-s * 0.0, -0.075), (-0.014, -0.02)] if s > 0 else [(0.012, 0.05), (-0.03, 0.035), (-0.022, -0.03), (0.0, -0.075), (0.014, -0.02)], 20), 0.006, wool_, (-16, s * 16, 0), k=0.004)
        shape = [(0.0, 0.115), (0.03, 0.108), (0.07, 0.112), (0.088, 0.096), (0.1, 0.02), (0.106, 0.004), (0.15, -0.004), (0.178, 0.004), (0.18, -0.001), (0.15, -0.01), (0.1, -0.004), (0.09, 0.0)]
        hat_s = lathe(shape[::-1], 50, 50)
        v = hat_s.v.copy()
        r = np.hypot(v[:, 0], v[:, 2])
        v[:, 1] += np.clip((r - 0.1) / 0.08, 0, 1) * (0.02 * (np.abs(v[:, 0]) / np.maximum(r, 1e-6)) ** 2 - 0.008)
        m.solid(b, felt, Solid(v.astype(F), hat_s.n, hat_s.f).moved((0, 0.86, -0.03), (-6, 0, 3)))
        if lit:
            m.solid(b, hidebound("#2c1810"), lathe([(0.1, 0.008), (0.102, 0.01), (0.0985, 0.03), (0.0965, 0.031)], 44, 60).moved((0, 0.86, -0.03), (-6, 0, 3)))
            for y in (0.32, 0.42, 0.52):
                q, n = c.hit((0.03, y, 1), (0, 0, -1))
                m.solid(b, horn("#3c2414", 0.3), lathe([(0.0125, -0.001), (0.0125, 0.003), (0.0095, 0.0045), (0.007, 0.0028), (0, 0.0028)], 18, 40, "z").moved(q, facing(n)))
            for s in (-1, 1):
                q, n = c.hit((s * 0.09, 0.36, 1), (0, 0, -1))
                m.solid(b, wool_, block((0.036, 0.012, 0.0045), 0.003).moved(q, facing(n)))
            k = m.clay(k=0.008, detail=70, tris=1500, joint=0.01)
            red = knitted("#8c2420")
            k.ring(b, (0, 0.715, -0.005), 0.052, 0.018, red, rot=(14, 0, 0))
            k.tube(b, [(-0.03, 0.705, 0.05), (-0.045, 0.62, 0.095), (-0.05, 0.47, 0.11)], [0.019, 0.022, 0.022], red, 10)
        else:
            c.ball(b, (0, 0.775, -0.005), (0.075, 0.08, 0.06), wool_, k=0.02)
            for s in (-1, 1):  # Two glints. They are only the brass buttons of the hood.
                m.solid(b, Mat("#ffe0a0", rough=0.3, glow=0.97, fuzz=0), sphere((0.0125, 0.0135, 0.006), 14).moved((s * 0.031, 0.79, 0.055)))
    m.only("a", "dark")
    m.only("b", "lit")
    return m


@toy
def hat() -> Model:
    m = _plain("hat", 24, 0.1)
    felt = Mat("#6c4a30", rough=1, fuzz=0.8, stuff="cloth")
    seg, prof = 96, curve([(0.0, 0.44, 0), (0.09, 0.45, 0), (0.17, 0.468, 0), (0.212, 0.44, 0), (0.232, 0.34, 0), (0.252, 0.2, 0), (0.268, 0.125, 0), (0.33, 0.105, 0), (0.42, 0.11, 0), (0.495, 0.13, 0), (0.5, 0.122, 0), (0.42, 0.099, 0), (0.33, 0.094, 0), (0.262, 0.108, 0)], 78)
    a = np.linspace(0, 2 * np.pi, seg + 1)
    r = prof[:, :1] * np.ones_like(a)
    x, z = np.sin(a) * r, np.cos(a) * r * 1.06
    y = prof[:, 1:2] * np.ones_like(a)
    crown_ = np.clip((y - 0.25) / 0.2, 0, 1) * (r < 0.25)
    y = y - 0.085 * np.exp(-((x / 0.055) ** 2)) * np.clip((y - 0.36) / 0.08, 0, 1) * (r < 0.24)  # The crease along the top.
    pinch = 0.045 * np.exp(-(((np.abs(a - np.pi) - np.pi + 0.55) / 0.3) ** 2)) * crown_
    x = x * (1 - pinch / np.maximum(r, 0.05))
    brim = np.clip((r - 0.29) / 0.2, 0, 1)
    y = y + brim * (0.055 * np.sin(a) ** 2 - 0.035 * np.clip(np.cos(a), 0, 1))
    _surface(m, "torso", felt, np.stack([x, y - 0.02, z], axis=2), None, np.stack([x, 0 * y + 0.2, z], axis=2))
    band = lathe([(0.262, 0.118), (0.2665, 0.12), (0.2575, 0.18), (0.252, 0.182)], 72, 60)
    m.solid("torso", Mat("#2c1a10", rough=0.4, fuzz=0.4, stuff="cloth"), Solid(band.v * vec((1, 1, 1.06)) - vec((0, 0.02, 0)), band.n, band.f))
    m.solid("torso", Mat("#2c1a10", rough=0.4, fuzz=0.4, stuff="cloth"), block((0.006, 0.028, 0.03), 0.004).moved((0.258, 0.13, 0.0)), block((0.004, 0.022, 0.012), 0.003).moved((0.263, 0.13, 0.036)), block((0.004, 0.022, 0.012), 0.003).moved((0.263, 0.13, -0.036)))
    stitch = [(math.sin(t) * 0.47, 0.108 + 0.9 * (0.055 * math.sin(t) ** 2 - 0.035 * max(0, math.cos(t))) + 0.004, math.cos(t) * 0.47 * 1.06) for t in np.linspace(0, 2 * math.pi, 41)]
    m.solid("torso", Mat("#4c3420", rough=0.8, fuzz=0, stuff="cloth"), rod(stitch, 0.002, 4, 90))
    f = m.bone("tail1", (0.24, 0.16, 0.05), "body")
    roots = np.stack([vec((0.262, 0.115, 0.03)), vec((0.264, 0.115, 0.012))])
    feathers(m, f, roots, np.stack([vec((0.32, 1.0, -0.22)), vec((0.2, 1.0, -0.42))]), np.array([0.44, 0.33]), 0.034, [quill("#24546c"), quill("#8c6c3c")], np.tile(vec((1, 0.1, 0.3)), (2, 1)), 0.16, steps=16)
    m.pose("a", body=(0, 0, 0))
    m.pose("b", body=dict(r=(10, 0, -16), t=(0, 0.1, 0)), tail1=(0, 0, -14))
    return m


@toy
def flower_bud() -> Model:
    """A peony that opens when it is touched."""
    m = Model("flower-bud", yaw=0)
    body = m.bone("body", (0, 0, 0))
    head_ = m.bone("head", (0, 0.45, 0), body)
    c = m.clay(k=0.02, detail=90, tris=1500)
    c.tube([body, head_], [(0, 0, -0.02), (0.015, 0.25, -0.02), (0, 0.52, 0)], [0.017, 0.0145, 0.0165], STEM, 10)
    c.ball(head_, (0, 0.535, 0), (0.05, 0.035, 0.05), GREEN)
    g = np.random.default_rng(2)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.02, 0.1, 0), body)
        d = unit(vec((s * 0.8, 0.75, 0.2)))
        for k in (0, 1):
            for q, w, long in ((0.09, 0.1, 0.24), (0.05, 0.9, 0.18), (0.05, -0.6, 0.18)):
                _leafblade(m, a, tuple(vec((s * 0.012, 0.1 + 0.14 * k, 0)) + d * q), tuple(unit(d + vec((s * w, 0.0, 0.55 * w)))), long * (1 - 0.2 * k), 0.034, "#3c6428", 0.3, 0.0)
        m.solid(a, STEM, rod([(s * 0.01, 0.1, 0), tuple(vec((s * 0.012, 0.1, 0)) + d * 0.1)], [0.006, 0.003], 6, 4), rod([(s * 0.01, 0.24, 0), tuple(vec((s * 0.012, 0.24, 0)) + d * 0.1)], [0.005, 0.0028], 6, 4))
    pinks = ("#d88c9c", "#c86c84", "#e4a8b0")

    def petal_(bone: str, a: float, high: float, wide: float, lean: float, cup: float, hexed: str, r0: float = 0.02) -> None:
        """One cupped petal, frilled along the top, growing up from the base of the flower."""
        n, k = 14, 12
        u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(-1, 1, k + 1), indexing="ij")
        w = wide * np.sin(np.clip(u * 0.86 + 0.14, 0, 1) * np.pi) ** 0.6 * (0.35 + 0.75 * u)
        y = high * u - 0.03 * high * np.abs(v) ** 2 * u + 0.012 * np.sin(v * 9 + a * 3) * u**4
        out = r0 + lean * high * np.sin(u * np.pi * 0.72) + 0.06 * high * np.clip(u - 0.8, 0, 1) * 2
        ang = v * w / np.maximum(out + cup, 0.03)
        p = np.stack([np.sin(ang) * (out + cup) , y, np.cos(ang) * (out + cup) - cup], axis=2)
        p[..., 2] += 0.005 * np.sin(v * 14 + u * 6) * u
        q = p @ turn((0, math.degrees(a), 0)).T + vec((0, 0.545, 0))
        tone = (1.1 - 0.5 * np.exp(-((u / 0.2) ** 2)) - 0.1 * np.abs(np.sin(v * 16)) * (1 - u))[..., None] * np.array([1.0, 0.95, 0.97])
        _surface(m, bone, petal(hexed), q, tone, None)

    for i in range(9):  # The tight heart, which never opens.
        petal_(head_, i * 2.4, 0.2 + 0.012 * (i % 3), 0.075, 0.16, 0.03, pinks[1 if i % 3 else 0], 0.008)
    for i in range(6):
        a = math.radians(i * 60 + 30)
        p = m.bone(f"petal{i}", (math.sin(a) * 0.03, 0.55, math.cos(a) * 0.03), head_)
        for k in range(3):
            petal_(p, a + (k - 1) * 0.32, (0.27, 0.235, 0.25)[k], 0.105, 0.36 + 0.05 * k, 0.05, pinks[(i + k) % 3], 0.018 + 0.006 * k)
        m.pose("b", **{f"petal{i}": (math.cos(a) * 46, 0, -math.sin(a) * 46)})
        m.solid(head_, GREEN, leaves(np.array([[math.sin(a) * 0.035, 0.54, math.cos(a) * 0.035]], dtype=F), np.array([unit(vec((math.sin(a), 0.7, math.cos(a))))]), 0.09, i, "oval"))
    for i in range(60):
        a, r = i * 2.4, 0.004 * math.sqrt(i)
        d = unit(vec((math.sin(a) * r * 6, 1, math.cos(a) * r * 6)))
        s0 = vec((0, 0.56, 0))
        m.solid(head_, Mat("#d8a83c", rough=0.7, fuzz=0.3, stuff="skin"), rod([s0, s0 + d * (0.13 + 0.02 * g.random())], [0.0012, 0.001], 4, 2), sphere((0.003, 0.0048, 0.003), 5).moved(s0 + d * 0.14))
    m.pose("b", armL=(0, 0, -16), armR=(0, 0, 16), head=dict(t=(0, 0.03, 0)))
    return m


@toy
def kite() -> Model:
    m = _plain("kite", 0, 0.6)
    m.traits["hovers"] = 1
    corners = {"t": vec((0, 0.98, 0)), "l": vec((-0.32, 0.66, 0)), "r": vec((0.32, 0.66, 0)), "b": vec((0, 0.16, 0)), "m": vec((0, 0.66, 0.012))}
    k = 18
    for a, b, hexed in (("l", "t", "#a8281c"), ("r", "t", "#d8a024"), ("l", "b", "#1c5488"), ("r", "b", "#3c7c3c")):
        u, v = np.meshgrid(np.linspace(0, 1, k + 1), np.linspace(0, 1, k + 1), indexing="ij")
        w0, w1 = u * (1 - v), u * v
        p = corners["m"] * (1 - u)[..., None] + corners[a] * w0[..., None] + corners[b] * w1[..., None]
        p[..., 2] -= 0.05 * np.sin(np.pi * u) * np.sin(np.pi * v) + 0.002 * np.sin(u * 30 + v * 11)
        hem = np.exp(-(((1 - u) / 0.05) ** 2))
        n = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
        n = n if n[k // 2, k // 2, 2] > 0 else -n
        tone = (1 - 0.3 * hem)[..., None] * np.ones(3)
        m.solid("torso", Mat(hexed, rough=0.5, fuzz=0.3, stuff="leaf"), Solid(p.reshape(-1, 3).astype(F), n.reshape(-1, 3).astype(F), _grid_(k, k), tone.reshape(-1, 3).astype(F)))
    cane = Mat("#b8945c", rough=0.5, fuzz=0, stuff="wood")
    m.solid("torso", cane, rod([corners["t"] - vec((0, 0, 0.01)), corners["b"] - vec((0, 0, 0.01))], 0.0055, 8, 1), rod([corners["l"], corners["m"] - vec((0, 0, 0.004)), corners["r"]], 0.0052, 8, 14))
    cord = Mat("#d8d0b8", rough=0.9, fuzz=0.3, stuff="knit")
    m.solid("torso", cord, rod([corners[q] for q in "trblt"], 0.0032, 6, 4, smooth=False), rod([(0, 0.66, 0.012), (0, 0.6, 0.16), (0, 0.34, 0.012)], 0.0018, 5, 1, smooth=False))
    t1 = m.bone("tail1", (0, 0.16, 0), "body")
    t2 = m.bone("tail2", (0.1, -0.05, 0), t1)
    for bone, pts in ((t1, [(0, 0.17, 0), (0.05, 0.05, 0), (0.1, -0.05, 0)]), (t2, [(0.1, -0.05, 0), (0.05, -0.17, 0), (0.12, -0.32, 0)])):
        m.solid(bone, cord, rod(pts, 0.0036, 6, 12))
    for bone, (x, y), hexed, tilt in ((t1, (0.03, 0.09), "#a8281c", 10), (t1, (0.085, -0.01), "#d8a024", -14), (t2, (0.07, -0.1), "#1c5488", 8), (t2, (0.066, -0.19), "#3c7c3c", -12), (t2, (0.102, -0.28), "#a8281c", 14)):
        for s in (-1, 1):  # Scraps of cloth, knotted on.
            n = 8
            u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(-1, 1, 7), indexing="ij")
            p = np.stack([s * u * 0.062, v * (0.006 + 0.02 * u) + 0.004 * np.sin(u * 7), 0.012 * np.sin(u * 5 + v * 1.6)], axis=2)
            p = p @ turn((0, 0, tilt)).T + vec((x, y, 0))
            nn = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
            m.solid(bone, fabric(hexed), Solid(p.reshape(-1, 3).astype(F), (nn if nn[4, 3, 2] > 0 else -nn).reshape(-1, 3).astype(F), _grid_(n, 6)))
        m.solid(bone, fabric(hexed), sphere((0.0085, 0.01, 0.0085), 9).moved((x, y, 0.001)))
    m.pose("a", body=(-14, 0, 10))
    m.pose("b", body=(-24, 0, -24), tail1=(0, 0, 34), tail2=(0, 0, 26))
    m.traits["wags"] = 1.4
    return m


@toy
def traffic_light() -> Model:
    m = _plain("traffic-light", 0, 0.1)
    black, grey = Mat("#1c1e1e", rough=0.42, fuzz=0, stuff="leather"), steel("#7c8488", 0.46)
    m.solid("torso", grey, cylinder(0.034, 0.17, 0.004, 26).moved((0, 0.19, -0.02)))
    m.solid("torso", grey, lathe([(0, 0.06), (0.04, 0.06), (0.05, 0.05), (0.052, 0.03), (0.12, 0.022), (0.128, 0.012), (0.128, 0.0), (0, 0.0)], 40, 35).moved((0, 0, -0.02)))
    for i in range(4):
        a = i * math.pi / 2 + 0.785
        m.solid("torso", STEEL, cylinder(0.0125, 0.0075, 0.002, 6).moved((math.sin(a) * 0.094, 0.03, math.cos(a) * 0.094 - 0.02)))
    m.solid("torso", black, block((0.112, 0.31, 0.068), 0.016, 2).moved((0, 0.655, -0.01)))
    m.solid("torso", Mat("#dcd8cc", rough=0.5, fuzz=0), block((0.176, 0.37, 0.004), 0.003).moved((0, 0.655, -0.05)))
    m.solid("torso", black, block((0.168, 0.362, 0.0045), 0.003).moved((0, 0.655, -0.049)))
    for name, y, bright, dim in (("red", 0.85, "#ff2c1c", "#4c0c0a"), ("amber", 0.655, "#ffa41c", "#543408"), ("green", 0.46, "#28f078", "#0a3820")):
        for lit in (True, False):
            b = m.bone(f"{name}{'On' if lit else 'Off'}", (0, y, 0.06), "body")
            lens = sphere((0.077, 0.077, 0.024), 34).moved((0, y, 0.058))
            q = np.hypot(np.sin(lens.v[:, 0] * 260), np.sin(lens.v[:, 1] * 260))  # Hundreds of little prisms.
            tone = (0.72 + 0.34 * q) * (0.8 + 0.5 * np.exp(-((np.hypot(lens.v[:, 0], lens.v[:, 1] - y) / 0.05) ** 2)) if lit else 1)
            m.solid(b, Mat(bright if lit else dim, rough=0.12, glow=0.9 if lit else 0.0, fuzz=0), Solid(lens.v, lens.n, lens.f, (tone[:, None] * np.ones(3)).astype(F)))
            if name != "amber":  # Red to start with, green when tapped.
                m.only("a" if (name == "red") == lit else "b", b)
            elif lit:
                m.hidden["a"].add(b)
                m.hidden["b"].add(b)
        m.solid("torso", black, ring(0.081, 0.007, 44, 9, "z").moved((0, y, 0.06)))
        k, n = 22, 8  # A hood over each lamp, to keep the sun off.
        a, u = np.meshgrid(np.linspace(-1.95, 1.95, k + 1), np.linspace(0, 1, n + 1), indexing="ij")
        long = 0.1 * np.clip(np.cos(a * 0.62), 0, 1) ** 0.7
        p = np.stack([np.sin(a) * 0.084, y + np.cos(a) * 0.084 - 0.012 * u, 0.056 + u * long], axis=2)
        out = np.stack([np.sin(a), np.cos(a), 0 * a], axis=2)
        _surface(m, "torso", black, p, None, out)
        _surface(m, "torso", Mat("#0c0c0c", rough=0.9, fuzz=0), p - out * 0.003, None, -out)
    m.solid("torso", grey, block((0.028, 0.02, 0.03), 0.006).moved((0, 0.355, -0.02)))
    m.solid("torso", Mat("#c8a01c", rough=0.4, fuzz=0, stuff="metal"), block((0.042, 0.058, 0.02), 0.008, 2).moved((0, 0.235, 0.03)))
    m.solid("torso", CHROME, cylinder(0.0165, 0.006, 0.003, 22, "z").moved((0, 0.218, 0.053)))
    m.solid("torso", Mat("#e0dcd0", rough=0.4, fuzz=0), block((0.026, 0.013, 0.001), 0.001).moved((0, 0.262, 0.0508)))
    return m


@toy
def helmet_boots() -> Model:
    m = _plain("helmet-boots", 0, 0.45)
    rubber, yellow = Mat("#1c1c1e", rough=0.34, fuzz=0, stuff="leather"), Mat("#c89c1c", rough=0.4, fuzz=0, stuff="leather")
    for s, t in LR:
        g = m.bone(f"leg{t}", (s * 0.17, 0.0, 0), "root")
        c = m.clay(k=0.05, detail=120, tris=3400, joint=0.004)
        c.exact = False
        x = s * 0.165
        c.limb(g, (x, 0.12, -0.04), (x, 0.44, -0.05), 0.082, 0.092, rubber)
        c.ball(g, (x * 1.03, 0.075, 0.06), (0.076, 0.066, 0.135), rubber)
        c.bumps.append(lambda p: 0.0045 * np.sin(p[:, 1] * 74 + 3 * noise(p, 6, 2)) * np.exp(-(((p[:, 1] - 0.17) / 0.05) ** 2)) + 0.004 * noise(p, 9, 3))
        c.cut(lambda p: p[:, 1] - 0.022, 0.004)
        c.cut(lambda p: 0.41 - p[:, 1] - 0.12 * p[:, 2], 0.004)
        c.cut(lambda p, x=x: np.where(p[:, 1] > 0.2, np.hypot(p[:, 0] - x, p[:, 2] + 0.05) - 0.078, 1.0), 0.003)
        rim = [(x + math.sin(a) * 0.087, 0.415 - 0.12 * (0.05 - math.cos(a) * 0.087) * -1, -0.05 + math.cos(a) * 0.087) for a in np.linspace(0, 2 * math.pi, 25)]
        m.solid(g, yellow, rod(rim, 0.0095, 9, 50))
        toe = m.clay(k=0.01, detail=60, tris=900, joint=0.004)
        toe._add([(g, yellow, lambda p, c=c: c.distance(p) - 0.0024)], None, vec((x - 0.1, 0.02, 0.09)), vec((x + 0.1, 0.15, 0.21)))
        toe.cut(lambda p: p[:, 2] - 0.112 - 0.08 * (p[:, 1] - 0.06), 0.002)
        toe.cut(lambda p: p[:, 1] - 0.03, 0.002)
        toe.cut(lambda p, c=c: c.distance(p) + 0.004, 0.001)
        sole = m.clay(k=0.03, detail=80, tris=900, joint=0.004)
        sole.ball(g, (x * 1.03, 0.012, 0.065), (0.08, 0.03, 0.14), yellow)
        sole.ball(g, (x, 0.012, -0.045), (0.074, 0.03, 0.085), yellow)
        sole.cut(lambda p: p[:, 1], 0.002)
        sole.cut(lambda p: 0.026 - p[:, 1], 0.002)
        for q in (-1, 1):  # Loops to pull them on by.
            m.solid(g, yellow, rod([(x + q * 0.09, 0.395, -0.075), (x + q * 0.094, 0.47, -0.066), (x + q * 0.094, 0.47, -0.034), (x + q * 0.09, 0.395, -0.025)], 0.0065, 8, 18))
        m.pose("b", **{f"leg{t}": dict(r=(0, 0, s * -14), t=(s * 0.06, 0.05 if s > 0 else 0.0, 0))})
    top = m.bone("tail1", (0, 0.5, 0), "root")
    fire_helmet(m, top, (0, 0.55, -0.03), 2.55)
    m.pose("b", tail1=dict(t=(0, 0.12, 0), r=(0, 0, 8)))
    return m


@toy
def hose() -> Model:
    m = _plain("hose", 0, 0.3)
    canvas = Mat("#9c8c68", rough=0.95, fuzz=0.25, stuff="cloth")
    turns = 3.1
    coil = [(math.sin(t * 2 * math.pi * turns) * (0.055 + 0.068 * t * turns), 0.3 + math.cos(t * 2 * math.pi * turns) * (0.055 + 0.068 * t * turns), 0.012 * math.sin(t * 19)) for t in np.linspace(0, 1, 46)]
    m.solid("torso", canvas, rod(coil, 0.033, 14, 130))
    m.solid("torso", BRASS, cylinder(0.052, 0.05, 0.006, 30, "z").moved((0, 0.3, 0.0)), ring(0.045, 0.007, 30, 8, "z").moved((0, 0.3, 0.05)))
    neck = m.bone("arm1", (0.0, 0.56, 0.04), "body")
    m.solid(neck, canvas, rod([(-0.24, 0.42, 0.045), (-0.12, 0.62, 0.07), (0.08, 0.7, 0.07), (0.26, 0.755, 0.07)], 0.033, 14, 34))
    way = unit(vec((0.17, 0.088, 0)))
    f, at = facing(way), vec((0.25, 0.752, 0.07))
    m.solid(neck, BRASS, lathe([(0, -0.02), (0.044, -0.02), (0.046, -0.014), (0.046, 0.03), (0.052, 0.034), (0.052, 0.052), (0.044, 0.058), (0.036, 0.09), (0.034, 0.16), (0.03, 0.24), (0.024, 0.29), (0.034, 0.296), (0.036, 0.318), (0.03, 0.325), (0.02, 0.325), (0.018, 0.3), (0, 0.3)][::-1], 36, 35, "z").moved(at, f))
    for i in range(3):
        m.solid(neck, CHROME, ring(0.0465, 0.0024, 34, 6, "z").moved(at + way * (0.0 + i * 0.011), f))
    for a in (0.6, 2.7, 4.8):
        m.solid(neck, BRASS, cylinder(0.008, 0.0085, 0.002, 10).moved(at + way * 0.043 + f @ vec((math.sin(a) * 0.056, math.cos(a) * 0.056, 0)), f @ turn((0, 0, -math.degrees(a)))))
    m.solid(neck, hidebound("#4c2c18"), cylinder(0.0365, 0.038, 0.005, 30, "z").moved(at + way * 0.125, f))
    m.solid(neck, BRASS, rod([at + way * 0.2 + UP * 0.03, at + way * 0.19 + UP * 0.075, at + way * 0.15 + UP * 0.085], 0.0065, 8, 10))
    jet = m.bone("jet", (0.55, 0.92, 0.07), neck)
    g = np.random.default_rng(4)
    s0 = at + way * 0.325
    for i in range(24):
        a, q = i * 2.4, math.sqrt((i + 0.5) / 24)
        e = vec((0, math.cos(a), math.sin(a))) * q
        pts = curve([tuple(s0 + e * 0.012), tuple(vec((0.68, 1.04, 0.08)) + e * 0.024), tuple(vec((0.84, 1.01, 0.1)) + e * 0.05), tuple(vec((0.98, 0.78, 0.12)) + e * 0.1)], 22)
        cut_ = int(g.integers(8, 14))
        m.solid(jet, WATER, rod([tuple(p) for p in pts[:cut_]], [0.0048, 0.0036], 5, 8))
        for p in pts[cut_:]:
            r = g.uniform(0.003, 0.0085)
            m.solid(jet, WATER if g.random() < 0.75 else FROTH, sphere((r, r * 1.3, r), 5).moved(p + g.normal(0, 0.01, 3)))
    m.only("b", jet)
    m.pose("b", arm1=(0, 0, 14), body=(0, 0, -4))
    return m


@toy
def flame() -> Model:
    m = _plain("flame", 0, 0.15)
    fire = m.bone("fire", (0, 0.12, 0), "body")
    g = np.random.default_rng(6)
    # Tongues of flame: red outside, then orange, and nearly white at the heart.
    for hexed, count, r, high, wide, puff in (("#ff4c10", 13, 0.15, 0.56, 0.05, 0.085), ("#ff8a24", 12, 0.105, 0.46, 0.045, 0.075), ("#ffd890", 9, 0.06, 0.28, 0.036, 0.055)):
        c = m.clay(k=0.028, detail=90, tris=1800, joint=0.03)
        for i in range(count):
            a = i * 2.4 + g.uniform(-0.3, 0.3)
            q = r * math.sqrt((i + 0.6) / count)
            h = high * (1.05 - 0.75 * (q / 0.17) ** 1.5) * g.uniform(0.75, 1.15)
            x, z = math.sin(a) * q, math.cos(a) * q * 0.8
            c.tube(fire, [(x, 0.09, z), (x * 1.1, 0.09 + h * 0.4, z * 1.1), (x * 0.7, 0.09 + h, z * 0.6)], [wide * 0.85, wide, 0.006], _blaze(hexed, puff), 7, k=0.02)
    for _ in range(26):
        q = g.uniform(0.002, 0.0055)
        m.solid(fire, Mat("#ffb050", rough=0.5, glow=0.97, fuzz=0), sphere(q, 5).moved((g.normal(0, 0.1), g.uniform(0.45, 0.92), g.normal(0, 0.07))))
    steam = m.bone("smoke", (0, 0.12, 0), "body")
    s_ = m.clay(k=0.05, detail=120, tris=4600)
    vapour(s_, ((0, 0.26, 0, 0.11), (-0.07, 0.38, 0, 0.1), (0.07, 0.5, 0, 0.11), (-0.03, 0.64, 0, 0.12), (0.06, 0.8, 0, 0.11)), replace(VAPOUR, hex="#c8c8c8"), steam, 4)
    char, bark_ = Mat("#1c1614", rough=0.9, fuzz=0, stuff="bark", along="x"), Mat("#5c4430", rough=0.9, fuzz=0, stuff="bark", along="x")
    ember = Mat("#ff6420", rough=0.8, glow=0.7, fuzz=0, stuff="ember")
    for i in range(7):  # Logs, burnt black where they meet.
        a = i * 2 * math.pi / 7 + 0.3
        d = vec((math.cos(a), 0, math.sin(a)))
        o, e = d * 0.24 + UP * 0.035, d * 0.03 + UP * (0.13 + 0.012 * (i % 3))
        r = 0.026 + 0.006 * (i % 2)
        m.solid("root", bark_, rod([o, o * 0.62 + e * 0.38], [r, r * 0.95], 10, 3))
        m.solid("root", char, rod([o * 0.62 + e * 0.38, e], [r * 0.96, r * 0.7], 10, 4))
        m.solid("root", timber("#a8845c", "y", 0.8), cylinder(r * 0.9, 0.003, 0.001, 14, "z").moved(o, facing(unit(o - e))))
        m.solid(fire, ember, sphere((r * 0.9, r * 0.5, r * 0.9), 8).moved(e * 0.8 + o * 0.2 + UP * r * 0.6))
    for i in range(30):
        a, q = g.uniform(0, 6.283), 0.13 * math.sqrt(g.random())
        r = g.uniform(0.01, 0.026)
        m.solid("root", char, sphere((r, r * 0.7, r), 6).moved((math.sin(a) * q, 0.016, math.cos(a) * q), (g.uniform(0, 90), 0, 0)))
    for i in range(13):  # A ring of field stones.
        a = i * 2 * math.pi / 13
        r = g.uniform(0.042, 0.06)
        v = sphere(1.0, 10)
        shape = v.v * (1 + 0.24 * noise(v.v * 0.4, 3, i + 2, 3))[:, None] * vec((r * 1.2, r * 0.82, r))
        m.solid("root", Mat(("#7c766c", "#94897a", "#66625c")[i % 3], rough=0.9, fuzz=0, stuff="rock"), Solid(shape.astype(F), v.n, v.f).moved((math.sin(a) * 0.31, r * 0.5, math.cos(a) * 0.27), (0, -math.degrees(a), 0)))
    m.only("a", fire)
    m.only("b", steam)
    m.traits["flickers"] = 1
    return m


# --- growing things ------------------------------------------------------------------------------


def _husk(m: Model, dark: str, light: str, y: float, size: float, bone: str = "torso", flat: float = 0.5) -> None:
    """A sunflower seed: a teardrop, striped, with a seam down each side."""
    seg, rows = 96, 40
    t = np.linspace(0, 1, rows + 1)
    a = np.linspace(0, 2 * np.pi, seg + 1)
    r = 0.235 * np.sin(np.clip(t, 0, 1) ** 0.72 * np.pi) ** 0.82 * (1 - 0.12 * t)
    ridge = 0.005 * np.cos(a * 30)[None] * np.sin(t * np.pi)[:, None]
    seam = 0.022 * np.exp(-(((np.abs(np.sin(a)) - 1) / 0.03) ** 2))[None] * np.sin(t * np.pi)[:, None]
    rad = (r[:, None] + ridge + seam) * size
    p = np.stack([np.sin(a)[None] * rad, y - 0.3 * size + t[:, None] * 0.72 * size + 0 * rad, np.cos(a)[None] * rad * flat], axis=2)
    lanes = np.cos(a * 11)[None] + 0.55 * noise((p * vec((1, 0.2, 1))).reshape(-1, 3).astype(F), 16, 3).reshape(rad.shape) * 2
    white = np.clip((lanes - 0.15) / 0.12, 0, 1) * np.clip(np.sin(t * np.pi) * 6 - 0.6, 0, 1)[:, None]
    tone = np.array(Mat(dark).rgb) * (1 - white[..., None]) + np.array(Mat(light).rgb) * white[..., None]
    tone = tone * (1 + 0.18 * noise(p.reshape(-1, 3).astype(F), 30, 5).reshape(rad.shape))[..., None]
    _surface(m, bone, Mat("#ffffff", rough=0.46, fuzz=0, stuff="leather"), p, tone, p - vec((0, y, 0)))


@toy
def seed() -> Model:
    m = _plain("seed", 0, 0.1)
    _husk(m, "#2c2420", "#d0c4a8", 0.4, 1.12)
    for s, t in LR:
        m.bone(f"arm{t}", (s * 0.24, 0.4, 0.04), "body")
    mound(m, MUD, 0.42, 0.17)
    _pebbles(m, 0.38)
    m.pose("a", body=(0, 0, 9))
    m.pose("b", body=dict(t=(0, 0.05, 0), r=(0, 0, -5)))
    return m


def _roots(m: Model, bone: str, start: Vec, seed_: int, deep: float, wide: float, count: int = 5) -> None:
    g = np.random.default_rng(seed_)
    main = curve([start, (start[0] + 0.012, start[1] - deep * 0.4, start[2] + 0.02), (start[0] - 0.01, start[1] - deep, start[2] + 0.02)], 16)
    m.solid(bone, ROOT, rod([tuple(p) for p in main], [0.017, 0.011, 0.0035], 9, 18))
    for i in range(count * 2):
        s = -1 if i % 2 else 1
        p = main[2 + int(i * 11 / (count * 2))]
        far = wide * g.uniform(0.5, 1.0) * (1 - 0.4 * i / (count * 2))
        line = curve([tuple(p), tuple(p + vec((s * far * 0.45, -0.02, g.uniform(-0.01, 0.03)))), tuple(p + vec((s * far, -0.07 - 0.04 * g.random(), g.uniform(-0.01, 0.04))))], 10)
        m.solid(bone, ROOT, rod([tuple(q) for q in line], [0.0065, 0.0042, 0.001], 6, 10))
        for q in line[3::2]:  # Root hairs.
            d = unit(vec((s * 0.3, g.uniform(-1, 0.4), g.uniform(-0.3, 0.5))))
            m.solid(bone, ROOT, rod([tuple(q), tuple(q + d * g.uniform(0.015, 0.04))], [0.0016, 0.0004], 4, 2))


@toy
def seed_root() -> Model:
    """A slice of the garden, so that you can see what goes on underneath."""
    m = _plain("seed-root", 0, 0.4)
    earth_ = Mat("#4c3424", rough=0.96, fuzz=0, stuff="soil")
    c = m.clay(k=0.05, detail=150, tris=6500, joint=0.01)
    c.box("root", (0, 0.45, -0.12), (0.44, 0.44, 0.1), 0.05, earth_)
    c.cut(lambda p: 0.94 + 0.05 * noise(p, 5, 3) - p[:, 1], 0.02)
    c.weather(0.035, 9, 4, 5)
    c.cut(lambda p: p[:, 1], 0.006)
    c.cut(lambda p: d_ball(p, (0, 0.52, 0.02), (0.24, 0.3, 0.09)), 0.05)
    c.cut(lambda p: d_ball(p, (0, 0.2, 0.0), (0.27, 0.2, 0.05)), 0.05)
    c.blush(lambda p: 0.8 - p[:, 1] + 0.05 * noise(p, 6, 7), "#2c1c14", 0.7, 0.12)
    g = np.random.default_rng(7)
    for i in range(46):  # Stones, set in the cut face.
        x, y = g.uniform(-0.4, 0.4), g.uniform(0.05, 0.86)
        if abs(x) < 0.2 and 0.2 < y < 0.8:
            continue
        q, _ = c.hit((x, y, 1), (0, 0, -1))
        r = g.uniform(0.008, 0.032)
        m.solid("root", Mat(("#8c7c68", "#6c6054", "#a89880")[i % 3], rough=0.8, fuzz=0, stuff="rock"), sphere((r * 1.2, r, r * 0.6), 9).moved(q, (0, 0, g.uniform(0, 90))))
    spots = scatter(210, 0.4, 0.08, 3)
    top = np.array([c.hit((float(x), 2, float(z) - 0.12), (0, -1, 0))[0] for x, _, z in spots[:150]])
    m.solid("root", leafy("#5c7c34"), blades(top.astype(F), g.uniform(0.05, 0.12, len(top)).astype(F), 0.0048, 0.4, 3))
    _husk(m, "#5c4430", "#c8b894", 0.58, 0.72)
    roots = m.bone("roots", (0, 0.38, 0), "body")
    _roots(m, roots, (0, 0.39, 0.02), 4, 0.32, 0.26, 6)
    m.pose("a", roots=dict(s=(0.3, 0.42, 0.6)))
    m.pose("b", roots=dict(s=1.0), body=dict(t=(0, 0.02, 0)))
    return m


@toy
def sprout() -> Model:
    m = Model("sprout", yaw=0)
    body = m.bone("body", (0, 0.05, 0))
    stem = m.bone("torso", (0, 0.05, 0), body)
    head_ = m.bone("head", (0, 0.42, 0), stem)
    c = m.clay(k=0.02, detail=110, tris=2200, joint=0.06)
    pale = Mat("#b0c078", rough=0.34, fuzz=0.3, stuff="skin")
    c.tube([stem, head_], [(0, 0.02, 0), (0.014, 0.28, 0.01), (0, 0.62, 0)], [0.034, 0.029, 0.025], pale, 14)
    c.blush(lambda p: p[:, 1] - 0.2, "#c89c8c", 0.45, 0.24)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.02, 0.62, 0), head_)
        n, k = 20, 12  # Seed leaves: thick, smooth and spoon-shaped.
        u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(-1, 1, k + 1), indexing="ij")
        w = 0.115 * np.sin(np.clip(u, 0, 1) ** 1.15 * np.pi) ** 0.55 * (0.32 + 0.68 * np.clip(u * 2.2, 0, 1))
        d = unit(vec((s * 0.86, 0.52, 0.0)))
        up = unit(vec((-s * 0.52, 0.86, 0.0)))
        for side in (1, -1):
            bend = 0.4 * u * 0.02 - 0.1 * u**2 + 0.03 * v**2 * np.sin(u * np.pi)
            p = vec((s * 0.012, 0.615, 0)) + d * (u * 0.39)[..., None] + vec((0, 0, 1)) * (v * w)[..., None] + up * (bend + side * 0.0085 * (1 - v**2) * np.sin(np.clip(u, 0.02, 1) * np.pi) ** 0.4)[..., None]
            vein = np.exp(-((v / 0.07) ** 2)) + 0.6 * np.exp(-(((np.abs(v) - 0.85 * u * (1 - u) * 3) / 0.07) ** 2))
            tone = (1 + 0.22 * vein * (side > 0) + 0.12 * (side < 0))[..., None] * np.ones(3)
            _surface(m, a, Mat("#5c8c34" if side > 0 else "#7ca04c", rough=0.36, fuzz=0.2, stuff="leaf"), p, tone, np.broadcast_to(up * side, p.shape))
    for i in range(3):  # The first true leaves are only just showing.
        a = i * 2.1
        m.solid(head_, GREEN, leaves(np.array([[0, 0.62, 0]], dtype=F), np.array([unit(vec((math.sin(a) * 0.35, 1, math.cos(a) * 0.35)))]), 0.1, i, "oval"))
    mound(m, MUD, 0.36, 0.14)
    _pebbles(m, 0.32)
    m.pose("a", torso=dict(s=(1.1, 0.46, 1.1)), head=dict(s=(1, 1.35, 1)), armL=(0, 0, -34), armR=(0, 0, 92))
    m.pose("b", torso=dict(s=(1, 1.08, 1)), armL=(0, 0, 10), armR=(0, 0, -10))
    return m


@toy
def sunflower_bud() -> Model:
    m = Model("sunflower-bud", yaw=0)
    body = m.bone("body", (0, 0.05, 0))
    stem = m.bone("torso", (0, 0.05, 0), body)
    head_ = m.bone("head", (0, 0.6, 0), body)
    fuzzy = Mat("#6c8c40", rough=0.7, fuzz=0.6, stuff="skin", hair=0.013)
    c = m.clay(k=0.02, detail=120, tris=3200, joint=0.05)
    c.tube([stem, stem, head_], [(0, 0.02, 0), (0.02, 0.32, 0), (0, 0.66, 0)], [0.027, 0.0235, 0.0225], fuzzy, 12)
    c.ball(head_, (0, 0.76, 0), (0.115, 0.095, 0.11), fuzzy, k=0.03)
    m.comb(stem, (0, 0.2, 0.0))
    g = np.random.default_rng(3)
    n = 58  # Green scales, packed round the flower that is waiting inside.
    a = np.arange(n) * 2.39996
    u = np.linspace(0, 1, n)
    at = np.stack([np.sin(a) * (0.12 - 0.035 * u), 0.7 + 0.09 * u, np.cos(a) * (0.115 - 0.035 * u)], axis=1)
    way = unit(np.stack([np.sin(a) * (0.75 - 0.85 * u), 0.8 + 0.4 * u, np.cos(a) * (0.75 - 0.85 * u)], axis=1))
    m.solid(head_, leafy("#5c8034"), leaves(at.astype(F), way.astype(F), (0.15 * (1 + 0.15 * g.random(n))).astype(F), 4, "oval", (at + way * 0.05).astype(F)))
    bloom(m, (0, 0.8, 0), (0, 1, 0), 16, 0.14, 0.034, 0.92, petal("#d8a01c"), 5, "ray", 2, head_)
    for i, (y, s, size) in enumerate(((0.16, 1, 0.34), (0.22, -1, 0.34), (0.38, 1, 0.27), (0.45, -1, 0.27))):
        q = m.bone(f"arm{i}", (s * 0.022, y, 0), stem)
        d = unit(vec((s * 0.82, 0.42, 0.22 * (-1) ** i)))
        root = vec((s * 0.022, y, 0))
        m.solid(q, fuzzy, rod([root, root + d * 0.05, root + d * 0.1], [0.0085, 0.006, 0.0042], 7, 5))
        _leafblade(m, q, tuple(root + d * 0.09), tuple(unit(d + vec((0, 0.1, 0)))), size * 0.86, size * 0.36, "#4c7430", 0.45, 0.9, 11)
        m.pose("a", **{f"arm{i}": dict(r=(0, 0, s * -16), s=0.9)})
    mound(m, MUD, 0.36, 0.13)
    _pebbles(m, 0.32)
    m.pose("b", torso=dict(s=(0.92, 1.9, 0.92)), head=dict(t=(0, 0.52, 0)))
    for i in range(4):
        m.pose("b", **{f"arm{i}": dict(s=(1.1, 0.62, 1.1))})
    m.traits["grows"] = 1
    return m


@toy
def worm() -> Model:
    m = Model("worm", yaw=16)
    pink = wet("#a8685c", 0.16)
    body = m.bone("body", (0, 0.05, 0))
    low = m.bone("torso", (-0.05, 0.1, 0), body)
    mid = m.bone("neck", (-0.06, 0.32, 0), low)
    head_ = m.bone("head", (0.02, 0.56, 0.04), mid)
    path = [(0.02, 0.0, 0), (-0.09, 0.2, 0), (-0.06, 0.42, 0.02), (0.03, 0.62, 0.05), (0.13, 0.74, 0.12), (0.2, 0.75, 0.2)]
    c = m.clay(k=0.03, detail=170, tris=11000, joint=0.07)
    c.exact = False
    c.tube([low, low, mid, mid, head_, head_], path, [0.074, 0.078, 0.08, 0.072, 0.056, 0.026], pink, 32)
    line = curve(path, 160)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    along = lambda p: far[np.linalg.norm(p[:, None] - line[None], axis=2).argmin(axis=1)]  # noqa: E731
    c.bumps.append(lambda p: 0.0042 * np.clip(np.cos(along(p) / 0.0195 * 2 * np.pi) * 1.6 - 0.5, 0, 1))
    c.bumps.append(lambda p: -0.0085 * np.clip(1 - (np.abs(along(p) - 0.5) / 0.062) ** 6, 0, 1))
    c.blush(lambda p: np.abs(along(p) - 0.5) - 0.06, "#c88c74", 0.8, 0.012)
    c.blush(lambda p: 0.012 + 0.05 * noise(p, 8, 3), "#7c4440", 0.4, 0.05)
    b = Build(m, c, vec((0.16, 0.755, 0.16)), turn((0, 46, 0)))
    eyes(b, 0.03, 0.022, 0.0125, side=40, iris="#1c100c", white="#1c100c", lid=pink, rim=wet("#7c4440", 0.2), out=0.4, look=("open", "soft"))
    hill = mound(m, MUD, 0.42, 0.15)
    hill.ring("root", (0, 0.1, 0), 0.13, 0.05, MUD)
    _pebbles(m, 0.38)
    m.pose("a", torso=dict(r=(0, 0, 14), t=(0, -0.13, 0)), neck=(20, 0, -44), head=(-6, 0, 26))
    m.pose("b", head=(-6, 0, 6))
    return m


@toy
def kitten() -> Model:
    """A small cat that has climbed too high. The branch it sits on is a model of its own, so that it can be left behind."""
    from farm import moggy

    b = moggy("kitten", coat("#7c7a76", 0.034), coat("#3c3a38", 0.034), coat("#d8d4cc", 0.034), "#4c7c94", PINK_NOSE, small=True)
    b.m.yaw = 10
    b.m.pose("b", body=dict(t=(0, 0.12, 0)), armL=(-30, 0, 70), armR=(-30, 0, -70), head=(-8, 0, 6))
    return b.m


# --- big feelings --------------------------------------------------------------------------------


@toy
def elephant_happy() -> Model:
    grey, pink_, pale = hide("#7c746c", 0.78), hide("#a88478", 0.7), Mat("#c8bca4", rough=0.5, fuzz=0)
    b = sitter("elephant-happy", grey, high=0.46, plump=1.34, front=(0.074, 0.062), size=0.066, claws=None, chest=1.4, wide=1.35, haunch=1.24, detail=150, tris=8500, yaw=14)
    m, c = b.m, b.c
    c.exact = False
    at = (0, 0.7, 0.1)
    b.skull, b.tilt = vec(at), turn((4, 0, 0))
    c.limb("head", (0, 0.46, 0.04), (0, 0.66, 0.06), 0.13, 0.125, grey, k=0.07)
    c.ball("head", at, (0.145, 0.15, 0.14), grey, k=0.05)
    for s in (-1, 1):
        c.ball("head", (s * 0.056, 0.8, 0.09), (0.082, 0.07, 0.085), grey, k=0.05)
        c.ball("head", (s * 0.085, 0.62, 0.155), (0.055, 0.075, 0.065), grey, k=0.05)
    t1 = m.bone("trunk1", (0, 0.62, 0.2), "head")
    t2 = m.bone("trunk2", (0, 0.42, 0.33), t1)
    path = [(0, 0.66, 0.17), (0, 0.6, 0.275), (0, 0.47, 0.325), (0, 0.34, 0.335), (0, 0.265, 0.36), (0, 0.255, 0.42)]
    trunk = m.clay(k=0.04, detail=150, tris=4600, joint=0.05)
    trunk.exact = False
    trunk.tube([t1, t1, t2, t2], path, [0.088, 0.075, 0.056, 0.045, 0.038, 0.034], grey, 24)
    line = curve(path, 120)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    along = lambda p: far[np.linalg.norm(p[:, None] - line[None], axis=2).argmin(axis=1)]  # noqa: E731
    trunk.bumps.append(lambda p: 0.0042 * np.clip(np.cos(along(p) / 0.0215 * 2 * np.pi + 2 * noise(p, 9, 2)) * 1.5 - 0.3, 0, 1) * np.clip(along(p) * 9, 0, 1))
    for x in (-0.0115, 0.0115):
        trunk.cut(lambda p, x=x: d_limb(p, (x, 0.257, 0.44), (x, 0.255, 0.475), 0.0085, 0.0085), 0.004)
    trunk.blush(lambda p: 0.445 - p[:, 2], "#a87468", 0.5, 0.05)
    c.weather(0.009, 15, 4, 4, True)
    trunk.weather(0.005, 18, 6, 3, True)
    for s, t in LR:
        e = m.bone(f"ear{t}", (s * 0.125, 0.74, 0.03), "head")
        n, k = 26, 40
        u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(-1, 1, k + 1), indexing="ij")
        hem = curve([(0.0, -0.1, 0), (0.055, -0.185, 0), (0.13, -0.215, 0), (0.215, -0.13, 0), (0.262, 0.0, 0), (0.255, 0.115, 0), (0.17, 0.195, 0), (0.07, 0.19, 0), (0.0, 0.12, 0)], k)  # From the lobe, round to the top.
        x = u * hem[None, :, 0]
        y = 0.71 + (1 - u) * v * 0.1 + u * hem[None, :, 1]
        z = 0.035 - 0.12 * u + 0.05 * np.sin(u * 3.0) + 0.016 * np.sin(v * 7 + u * 5) * u**1.5
        for side in (1, -1):
            p = np.stack([s * (0.115 + x), y, z + side * 0.0065 * (1 - u**4)], axis=2)
            vein = 0.12 * np.abs(np.sin(v * 9 + 2 * u)) * u
            _surface(m, e, pink_ if side > 0 else grey, p, (1 - vein)[..., None] * np.ones(3) * (1.0 if side < 0 else (0.86 + 0.2 * np.sin(u * 2.6)))[..., None] if side > 0 else None, np.broadcast_to(vec((0, 0, side)), p.shape))
        for i in (-1, 0, 1):  # Toenails.
            for bone, (fx, fz) in ((f"arm{t}", (0.0837, 0.158)), (f"leg{t}", (0.252, 0.13))):
                m.solid(bone, pale, sphere((0.0165, 0.0165, 0.0085), 10).moved((s * fx + i * 0.031, 0.021, fz + 0.088 - 0.011 * abs(i)), (0, i * 24, 0)))
        tusk(m, "head", [(s * 0.072, 0.585, 0.2), (s * 0.085, 0.545, 0.25), (s * 0.084, 0.53, 0.3)], 0.0155, IVORY, tip=1.05, root=0.8)
    jaw(b, (0, -0.1, 0.05), (0, -0.155, 0.115), (0.05, 0.028), grey, open_=22, tongue=0.4, lip=hide("#5c4c48"))
    tail(b, [(0, 0.14, -0.24), (0.08, 0.08, -0.3), (0.16, 0.03, -0.27)], [0.022, 0.012, 0.009], grey)
    tuft = m.clay(k=0.01, detail=40, tris=300, joint=0.01)
    tuft.ball("tail2", (0.17, 0.03, -0.262), (0.02, 0.012, 0.014), coat("#2c2622", 0.05))
    eyes(b, 0.058, 0.0, 0.0165, side=48, iris="#5c3c1c", white="#3c3028", pupil=28, ring=64, lid=grey, rim=hide("#4c4440"), out=0.36, look=("open", "soft"))
    m.pose("b", armL=(-34, 0, 40), armR=(-34, 0, -40), earL=(0, -30, 10), earR=(0, 30, -10), trunk1=(-56, 0, 0), trunk2=(-60, 0, 0), head=(-10, 0, 6))
    return m


@toy
def penguin_sad() -> Model:
    """A young penguin whose ice cream has fallen on the floor."""
    slate, white, dark = plume("#4c5258", 0.016), plume("#d8d4cc", 0.016), plume("#1c1e22", 0.012)
    m = Model("penguin-sad", yaw=14)
    body = m.bone("body", (0, 0.1, 0))
    torso = m.bone("torso", (0, 0.1, 0), body)
    m.bone("head", (0, 0.56, 0), body)
    c = m.clay(k=0.06, detail=140, tris=7500)
    c.exact = False
    c.ball(torso, (0, 0.3, -0.005), (0.175, 0.24, 0.16), slate)
    c.limb(torso, (0, 0.4, 0), (0, 0.56, 0.01), 0.135, 0.09, slate)
    c.limb(torso, (0, 0.14, -0.12), (0, 0.06, -0.2), 0.06, 0.02, slate)
    b = Build(m, c, vec((0, 0.7, 0.035)), np.eye(3, dtype=F))
    c.ball("head", (0, 0.7, 0.02), (0.098, 0.098, 0.105), dark, k=0.05)
    c.patch(lambda p: d_ball(p, (0, 0.32, 0.12), (0.135, 0.22, 0.11)) + 0.014 * noise(p, 12, 3), white, on=torso)
    for s in (-1, 1):
        c.patch(lambda p, s=s: d_ball(p, (s * 0.078, 0.695, 0.05), (0.05, 0.058, 0.055)) + 0.008 * noise(p, 16, 3), white, on="head")
    for s, t in LR:
        w = m.bone(f"arm{t}", (s * 0.145, 0.48, 0), body)
        g = m.clay(k=0.03, detail=80, tris=1200, joint=0.01)
        for i in range(7):
            u = i / 6
            g.ball(w, (s * (0.155 + 0.06 * u), 0.48 - 0.25 * u, -0.005 + 0.02 * math.sin(u * 3)), (0.0165, 0.045, 0.042 * (1 - 0.45 * u)), slate, (0, 0, s * 13), k=0.02)
        g.patch(lambda p, s=s: s * p[:, 0] - 0.165 - 0.24 * (0.48 - p[:, 1]), white)
        l = m.bone(f"leg{t}", (s * 0.075, 0.08, 0.02), body)
        web = Mat("#8c5c34", rough=0.5, fuzz=0, stuff="scales")
        c.ball(l, (s * 0.075, 0.075, 0.02), (0.05, 0.04, 0.05), slate, k=0.03)
        tips = [vec((s * 0.08 + math.sin(a) * 0.105, 0.012, 0.045 + math.cos(a) * 0.105)) for a in (-0.42, 0.0, 0.42)]
        base = vec((s * 0.08, 0.03, 0.03))
        for q in tips:
            m.solid(l, web, rod([base, (base + q) / 2 + UP * 0.008, q], [0.017, 0.0125, 0.0085], 8, 8))
            tusk(m, l, [q, q + unit(q - base) * 0.012, q + unit(q - base) * 0.021 - UP * 0.008], 0.0062, CLAW, steps=4, seg=6)
        for p, q in zip(tips, tips[1:]):
            v = np.stack([base, p, (p + q) / 2 * 0.86 + base * 0.14, q]) + vec((0, -0.002, 0))
            m.solid(l, web, Solid(v.astype(F), np.tile(UP, (4, 1)).astype(F), np.array([(0, 1, 2), (0, 2, 3)])))
    beak(b, 0.085, 0.024, 0.021, Mat("#2c2422", rough=0.36, fuzz=0), y=-0.018, hook=0.35, open_=16)
    m.comb(torso, (0, -1, -0.15))
    m.comb("head", lambda p: p - vec((0, 0.69, 0.16)))
    x = 0.07 * math.cos(math.radians(56)) - 0.05 * math.sin(math.radians(56))
    eyes(b, x, 0.018, 0.0165, side=56, iris="#4c3018", white="#2c1c10", pupil=32, ring=70, lid=dark, rim=Mat("#0c0c0e", rough=0.4, fuzz=0), out=0.4, deep=0.5, look=("sad", "open"))
    cone = m.bone("cone", (0.36, 0.05, 0.16))
    wafer = Mat("#b8803c", rough=0.7, fuzz=0, stuff="cloth")
    f = turn((0, -20, -84))
    m.solid(cone, wafer, lathe([(0, 0.12), (0.004, 0.118), (0.056, -0.095), (0.06, -0.12), (0.055, -0.12), (0.05, -0.095), (0, 0.1)][::-1], 30, 40).moved((0.42, 0.058, 0.16), f))
    for i in range(7):  # The pattern of the wafer iron.
        for s in (-1, 1):
            line = [vec((math.sin(a) * r, y, math.cos(a) * r)) for a, r, y in ((i * 0.898 + s * u * 1.7, 0.0565 * (1 - u) + 0.004, -0.1 + 0.215 * u) for u in np.linspace(0, 1, 7))]
            m.solid(cone, wafer, rod([tuple(vec((0.42, 0.058, 0.16)) + f @ q) for q in line], 0.0018, 4, 10).toned(0.8))
    ice = m.clay(k=0.03, detail=100, tris=2600, joint=0.01)
    cream = Mat("#d89ca4", rough=0.24, fuzz=0, stuff="skin")
    ice.ball(cone, (0.27, 0.05, 0.18), (0.07, 0.056, 0.068), cream)
    ice.ball(cone, (0.24, 0.008, 0.2), (0.135, 0.014, 0.1), cream)
    ice.ball(cone, (0.16, 0.006, 0.25), (0.05, 0.01, 0.04), cream)
    ice.weather(0.012, 16, 3, 3)
    ice.cut(lambda q: q[:, 1], 0.004)
    m.solid(cone, Mat("#7c1018", rough=0.08, fuzz=0), sphere(0.0165, 16).moved((0.255, 0.112, 0.19)))
    m.solid(cone, Mat("#4c5c24", rough=0.5, fuzz=0), rod([(0.255, 0.125, 0.19), (0.262, 0.15, 0.185), (0.28, 0.168, 0.18)], 0.0018, 5, 8))
    tear = m.bone("tear", (0.07, 0.66, 0.1), "head")
    for s, y in ((1, 0.672), (1, 0.645), (-1, 0.66)):
        q, n = c.hit((s * 0.4, y, 0.1), (-s, 0, 0))
        m.solid(tear, WATER, sphere((0.0062, 0.0095, 0.005), 10).moved(q + n * 0.004, facing(n)))
    m.only("a", cone, tear)
    m.pose("a", head=(16, 0, 0), body=(4, 0, 0))
    m.pose("b", armL=(0, 0, 60), armR=(0, 0, -60), head=(-4, 0, 6))
    return m


@toy
def tiger_angry() -> Model:
    """A tiger cub in a temper."""
    orange, black, cream = coat("#b8662c", 0.03), coat("#1c1614", 0.03), coat("#e0d4bc", 0.036)
    b = sitter("tiger-angry", orange, under=cream, high=0.47, plump=1.06, front=(0.054, 0.042), paw_mat=orange, size=0.052, chest=1.1, wide=1.1, haunch=1.05)
    m, c = b.m, b.c
    head(b, (0, 0.685, 0.12), 8, (0.112, 0.1, 0.098), (0.142, 0.036, 0.05, 0.033), orange, snout=cream, wide=1.6, cheek=0.052, brow=0.02, neck=((0, 0.46, 0.05), 0.1, 0.09), k=0.035)
    jaw(b, (0, -0.066, 0.03), (0, -0.072, 0.104), (0.034, 0.022), cream, wide=1.15, open_=0, shut=12, teeth=0.012)
    lips(b, -0.058, 0.05, 0.055, smile=0.42, split=0.018)
    nosepad(b, (0, -0.02, 0), (0.0205, 0.0125, 0.012), PINK_NOSE)
    fangs(b, 0.02, -0.066, 0.112, 0.016)
    ear(b, (0.075, 0.066, -0.014), 0.062, 0.042, orange, coat("#e0d4bc", 0.018), shape="round", tilt=24, turn_=16, lean=0, cup=1.2, hair=0.7, tip=black)
    for s in (-1, 1):
        c.patch(lambda p, s=s: d_ball(p, tuple(b.on_head(s * 0.052, 0.042, 0.07)), (0.03, 0.017, 0.05)) + 0.004 * noise(p, 30, 3), cream, on="head")
        c.patch(lambda p, s=s: d_ball(p, tuple(b.on_head(s * 0.1, -0.045, 0.03)), (0.04, 0.05, 0.06)) + 0.01 * noise(p, 20, 3), cream, on="head")
        for k, (x, y, w, lean) in enumerate(((0.022, 0.082, 0.0055, 12), (0.05, 0.09, 0.006, 24), (0.088, 0.02, 0.0062, 70), (0.1, -0.02, 0.0062, 84), (0.095, -0.06, 0.006, 98))):
            q = b.on_head(s * x, y, 0.045)
            way = turn((0, 0, -s * lean))
            c.patch(lambda p, q=q, way=way, w=w, k=k: np.maximum(np.abs(((p - q) @ way)[:, 0] + 0.003 * np.sin(p[:, 1] * 130 + k)) - w * np.clip(1.3 - np.abs(((p - q) @ way)[:, 1]) / 0.034, 0, 1), np.abs(((p - q) @ way)[:, 1]) - 0.042), black, on="head")
    c.patch(lambda p: np.maximum(np.abs(p[:, 0]) - 0.0055, np.maximum(b.on_head(0, 0.05, 0)[1] - p[:, 1], 0.12 - p[:, 2])), black, on="head")
    bands = lambda p: np.abs(((p[:, 1] * 12.5 + 0.7 * noise(p, 7, 2) + 1.1 * np.abs(p[:, 0]) + 0.6 * p[:, 2]) % 1) - 0.5) - 0.15 + 0.12 * noise(p, 13, 8)  # noqa: E731
    c.patch(lambda p: np.maximum(bands(p) * 0.05, np.maximum(0.045 - np.abs(p[:, 0]), p[:, 2] - 0.08)), black, on=("torso", "legL", "legR"))
    for arm in m.clays:
        if arm.lumps and arm.lumps[0].pieces[0][0] in ("armL", "armR"):
            arm.patch(lambda p: np.maximum(bands(p) * 0.05 + 0.002, 0.09 - p[:, 1]), black)
    tail(b, [(0.0, 0.07, -0.22), (0.16, 0.05, -0.29), (0.31, 0.06, -0.15), (0.32, 0.075, 0.02)], [0.032, 0.034, 0.034, 0.026], [orange, black] * 6, steps=36)
    whiskers(b, (0.034, -0.044, 0.12), 0.1)
    eyes(b, 0.049, 0.012, 0.0205, side=14, iris="#b88c2c", pupil=20, ring=60, lid=orange, look=("cross", "shut"))
    steam = m.bone("smoke", (0, 0.86, 0), "head")
    puff = m.clay(k=0.02, detail=80, tris=1800, joint=0.01)
    for s in (-1, 1):  # Steam, from both ears.
        vapour(puff, ((s * 0.15, 0.84, 0.08, 0.022), (s * 0.2, 0.88, 0.07, 0.034), (s * 0.27, 0.92, 0.06, 0.045)), VAPOUR, steam, 5, 0.5)
    breath = m.bone("gust", (0.06, 0.62, 0.28), "head")
    air = m.clay(k=0.02, detail=70, tris=1200, joint=0.01)
    vapour(air, ((0.03, 0.6, 0.31, 0.018), (0.075, 0.595, 0.37, 0.028), (0.13, 0.6, 0.42, 0.036)), VAPOUR, breath, 6, 0.4)
    m.only("a", steam)
    m.only("b", breath)
    m.pose("a", armL=(-10, 0, 0), head=(6, 0, 0))
    m.pose("b", armL=(-6, 0, 0), head=(-6, 0, 0))
    m.traits["fumes"] = 1
    return m


@toy
def bunny_scared() -> Model:
    white, belly = coat("#d8d0c4", 0.028), coat("#ece6dc", 0.028)
    m = Model("bunny-scared", yaw=8)
    body = m.bone("body", (0, 0.1, 0))
    m.bone("torso", (0, 0.1, 0), body)
    m.bone("head", (0, 0.42, 0), body)
    c = m.clay(k=0.05, detail=120, tris=5200)
    b = Build(m, c)
    c.ball("torso", (0, 0.24, -0.02), (0.15, 0.2, 0.15), white)
    bunny_head(b, white, belly, ("worry", "open"), (0, 0.53, 0.05), ((0, 0.38, 0.0), 0.09, 0.075), big=1.32, ear_long=0.34, iris="#4c3018")
    m.comb("torso", (0, -1, -0.1))
    cloth_, stars = fabric("#34507c"), fabric("#dcc07c")
    star_ = star(5, 0.026, 0.0115)
    g = np.random.default_rng(4)
    for bone, high, z in (("up", 0.47, 0.05), ("down", 0.27, 0.05)):
        q = m.bone(bone, (0, 0.1, 0))
        k, n = 90, 34  # A blanket pulled up over the knees, or thrown back.
        a, u = np.meshgrid(np.linspace(-math.pi, math.pi, k + 1), np.linspace(0, 1, n + 1), indexing="ij")
        lift = high * np.clip(np.interp(u, [0, 0.3, 0.62, 0.85, 1], [1.0, 1.0, 0.72, 0.12, 0.012]), 0, 1)
        r = np.interp(u, [0, 0.3, 0.62, 0.85, 1], [0.34, 0.46, 0.66, 0.86, 1.0])
        fold = np.sin(a * 11 + 3 * np.sin(a * 2)) * np.clip(u * 1.6 - 0.35, 0, 1)
        x, zz = np.sin(a) * 0.44 * r * (1 + 0.045 * fold), z + np.cos(a) * 0.33 * r * (1 + 0.045 * fold)
        y = lift + 0.012 * fold * (u < 0.97) + 0.0
        p = np.stack([x, y, zz], axis=2)
        p[..., 1] += 0.022 * noise(p.reshape(-1, 3).astype(F), 6, 3, 3).reshape(x.shape) * np.clip(1.4 - u, 0, 1)
        p[..., 1] = np.maximum(p[..., 1], 0.004)
        back = np.clip((-np.cos(a) - 0.1) * 2, 0, 1) * np.clip(1 - u * 1.5, 0, 1)
        p[..., 1] -= back * high * 0.75
        n_ = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
        n_ = n_ if n_[k // 2, 8, 1] > 0 else -n_
        tone = np.ones(p.shape) * np.array(Mat(cloth_.hex).rgb)
        edge = np.clip((u - 0.955) / 0.02, 0, 1)
        tone = tone * (1 - 0.35 * edge[..., None])
        m.solid(q, replace(cloth_, hex="#ffffff"), Solid(p.reshape(-1, 3).astype(F), n_.reshape(-1, 3).astype(F), _grid_(k, n), tone.reshape(-1, 3).astype(F)))
        hem = [tuple(p[i, 2] + vec((0, 0.004, 0))) for i in range(18, 73, 3)]
        m.solid(q, cloth_, rod(hem, 0.0125, 8, 50))
        for i in range(17):  # Stars, sewn on.
            i0, j0 = int(g.integers(14, 77)), int(g.integers(5, 27))
            at, nn = p[i0, j0], n_[i0, j0]
            tri = np.vstack([[0, 0], star_ * g.uniform(0.8, 1.15)])
            f = facing(nn) @ turn((0, 0, float(g.uniform(0, 72))))
            v = at + nn * 0.0045 + np.hstack([tri, np.zeros((11, 1))]) @ f.T
            m.solid(q, stars, Solid(v.astype(F), np.tile(nn, (11, 1)).astype(F), np.array([(0, 1 + t, 1 + (t + 1) % 10) for t in range(10)])))
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.12, 0.36, 0.1), body)
        arm = m.clay(k=0.02, detail=64, tris=1100, joint=0.01)
        arm.limb(a, (s * 0.12, 0.36, 0.1), (s * 0.115, 0.43, 0.215), 0.034, 0.028, white)
        paw(arm, a, (s * 0.115, 0.42, 0.225), 0.034, white, claws=None, long=1.2)
        m.comb(a, (0, 0.3, 1))
        m.pose("b", **{f"arm{t}": dict(r=(34, 0, s * 8), t=(0, -0.02, 0.0))})
    m.only("a", "up")
    m.only("b", "down")
    m.pose("a", head=(4, 0, 0), earL=(-20, 0, -18), earR=(-20, 0, 18))
    m.pose("b", head=(-6, 0, 6))
    return m
