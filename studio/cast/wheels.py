"""Things that go. Vehicles face +z, and drive that way."""
from kinds import *  # noqa: F403
from workshop import toy

SEAM = Mat("#141414", rough=0.7, fuzz=0)
TRIM = Mat("#2a2a2c", rough=0.6, fuzz=0, stuff="leather")
AMBER, RUBY, SAPPHIRE = Mat("#e08414", rough=0.08, fuzz=0), Mat("#a81410", rough=0.08, fuzz=0), Mat("#1c50d0", rough=0.06, glow=0.6, fuzz=0)
DUSTY = Mat("#8c8478", rough=1, fuzz=1, stuff="vapour")
STEAM = Mat("#e8e8e4", rough=1, fuzz=1, stuff="vapour")


def _car(name: str, yaw: float = 52, traits: str = "drives") -> Model:
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.2, 0), body)
    m.bone("head", (0, 0.3, 0.3), body)
    m.traits[traits] = 1
    return m


def _shell(m: Model, k: float = 0.02, detail: int = 150, tris: int = 5200) -> Clay:
    return m.clay(k=k, detail=detail, tris=tris, joint=0.004)


def _band(m: Model, c: Clay, mat: Mat, region: Callable[[np.ndarray], np.ndarray], low: Vec, high: Vec, tris: int = 900) -> None:
    """A stripe of another paint, masked off and sprayed on."""
    layer(Build(m, c), mat, 0.0011, region, low, high, over=c, detail=110, tris=tris, soft=0.0004)


def _pane(m: Model, at: Vec, half: Vec, rot: Vec = (0, 0, 0), bone: str = "torso", chrome: bool = False, bar: float | None = None) -> None:
    """A window: dark glass in a rubber seal. The thinnest side of `half` is the one that looks out."""
    way = turn(rot)
    thin = int(np.argmin(half))
    seal = [h + (0.0085 if i != thin else -0.002) for i, h in enumerate(half)]
    m.solid(bone, CHROME if chrome else SEAM, block(seal, 0.004, 1).moved(at, way))
    m.solid(bone, GLASS, block(half, min(half) * 0.7, 1).moved(at, way))
    if bar is not None:  # Where the top part slides open.
        q = [h + 0.001 for h in half]
        q[1] = 0.0028
        m.solid(bone, SEAM, block(q, 0.001).moved(vec(at) + way @ vec((0, bar * half[1], 0)), way))


def _seam(m: Model, points: Sequence[Vec], bone: str = "torso", r: float = 0.0019, mat: Mat = SEAM) -> None:
    """The dark line where two panels meet."""
    for a, b in zip(points, points[1:]):
        m.solid(bone, mat, rod([a, b], r, 4, 1, smooth=False))


def _door(m: Model, x: float, y0: float, y1: float, z0: float, z1: float, handle: bool = True) -> None:
    for s in (-1, 1):
        _seam(m, [(s * x, y1, z0), (s * x, y0, z0), (s * x, y0, z1), (s * x, y1, z1)])
        if handle:
            m.solid("torso", CHROME, block((0.004, 0.0045, 0.017), 0.003).moved((s * (x + 0.004), y0 + (y1 - y0) * 0.72, z0 + 0.026)))


def _lamp(m: Model, at: Vec, r: float, lens: Mat = LAMP, way: Vec = (0, 0, 1), bone: str = "torso") -> None:
    """A headlamp: a chrome rim, a silvered bowl and a ribbed lens."""
    f = facing(unit(vec(way)))
    m.solid(bone, CHROME, ring(1, 0.16, 30, 10, "z").moved(at, f, (r, r, r)))
    m.solid(bone, lens, sphere((r * 0.94, r * 0.94, r * 0.3), 22).moved(at, f))
    for i in range(-2, 3):
        m.solid(bone, lens, block((r * 0.035, r * 0.8 * math.sqrt(1 - (i * 0.3) ** 2), r * 0.04), r * 0.03).moved(vec(at) + f @ vec((i * r * 0.3, 0, r * 0.28 * math.sqrt(1 - (i * 0.3) ** 2))), f))


def _lamps(m: Model, x: float, y: float, z: float, r: float) -> None:
    for s in (-1, 1):
        _lamp(m, (s * x, y, z), r)


def _tail_lamps(m: Model, x: float, y: float, z: float, r: float = 0.018) -> None:
    for s in (-1, 1):
        for i, mat in enumerate((RUBY, AMBER)):
            m.solid("torso", CHROME, cylinder(r * 1.16, 0.004, 0.002, 18, "z").moved((s * x, y - i * r * 2.6, z)))
            m.solid("torso", mat, sphere((r, r, r * 0.4), 14).moved((s * x, y - i * r * 2.6, z - 0.003)))


def _plate(m: Model, at: Vec, yellow: bool = False, seed: int = 1, rot: Vec = (0, 0, 0)) -> None:
    way = turn(rot)
    m.solid("torso", Mat("#e0b420" if yellow else "#e0e0dc", rough=0.4, fuzz=0), block((0.052, 0.0135, 0.0022), 0.0018).moved(at, way))
    r = np.random.default_rng(seed)
    for i in range(7):  # It cannot be read, but it looks as though it could.
        if i == 4:
            continue
        x = -0.039 + i * 0.013
        for _ in range(3):
            up = r.random() < 0.5
            m.solid("torso", SEAM, block((0.0013, 0.0066, 0.0006) if up else (0.0036, 0.0013, 0.0006), 0.0004).moved(vec(at) + way @ vec((x + (r.choice([-0.003, 0.003]) if up else 0), 0 if up else r.choice([-0.0055, 0, 0.0055]), 0.0024)), way))


def _grille(m: Model, at: Vec, half: tuple[float, float], bars: int, mat: Mat = CHROME, rim: Mat = CHROME) -> None:
    m.solid("torso", SEAM, block((half[0], half[1], 0.003), 0.002).moved(at))
    for i in range(bars):
        y = -half[1] + (i + 0.5) * 2 * half[1] / bars
        m.solid("torso", mat, block((half[0] * 0.97, half[1] / bars * 0.42, 0.0035), 0.0015).moved(vec(at) + vec((0, y, 0.003))))
    for s in (-1, 1):
        m.solid("torso", rim, block((0.004, half[1] + 0.004, 0.006), 0.002).moved(vec(at) + vec((s * half[0], 0, 0.002))), block((half[0] + 0.004, 0.004, 0.006), 0.002).moved(vec(at) + vec((0, s * half[1], 0.002))))


def _mirror(m: Model, x: float, y: float, z: float, r: float = 0.022) -> None:
    for s in (-1, 1):
        out = (s * (x + 0.045), y + 0.012, z + 0.02)
        m.solid("torso", TRIM, rod([(s * x, y - 0.03, z), (s * (x + 0.03), y - 0.012, z + 0.018), out], 0.0032, 6, 6))
        m.solid("torso", TRIM, block((r * 0.8, r * 1.4, 0.006), 0.005).moved(out, (0, s * -12, 0)))
        m.solid("torso", CHROME, block((r * 0.66, r * 1.24, 0.001), 0.0008).moved(vec(out) - vec((0, 0, 0.0066)), (0, s * -12, 0)))


def _wipers(m: Model, y: float, z: float, wide: float, high: float, lean: float) -> None:
    for x in (-wide * 0.55, wide * 0.25):
        a = vec((x, y - high * 0.98, z + 0.013))
        b = a + turn((lean, 0, 0)) @ vec((wide * 0.42, high * 1.1, 0.0))
        m.solid("torso", SEAM, rod([a, b], 0.0023, 5, 1))
        m.solid("torso", SEAM, rod([a * 0.35 + b * 0.65 - vec((0.0, high * 0.42, 0)), b + vec((0.006, high * 0.28, 0))], 0.0028, 5, 1))


def _wheels(m: Model, zs: Sequence[float], r: float, x: float, wide: float, hub: Mat | None = None) -> None:
    for i, z in enumerate(zs):
        for s, t in LR:
            wheel(m, f"wheel{i}{t}", (s * x, r, z), r, wide, hub=hub)


def _arch(m: Model, c: Clay, x: float, z: float, r: float, y: float | None = None, lip: bool = True) -> None:
    """Room for a wheel, with a rolled edge round it."""
    y = r * 0.94 if y is None else y
    for s in (-1, 1):
        c.cut(lambda p, s=s: d_disc(p, (s * x, y, z), r * 1.16, 0.1, 0.004, (0, 0, 90)), 0.003)
        if lip:
            arc = [(s * (x + 0.003), y + math.sin(a) * r * 1.18, z + math.cos(a) * r * 1.18) for a in np.linspace(-0.1, math.pi + 0.1, 15)]
            m.solid("torso", TRIM, rod(arc, 0.0052, 6, 24))


def _puffs(m: Model, bone: str, spots: Sequence[tuple[float, float, float, float]], mat: Mat, tris: int = 1800) -> None:
    c = m.clay(k=0.045, detail=70, tris=tris, joint=0.01)
    mat = replace(mat, hair=float(np.mean([s[3] for s in spots])) * 0.8)
    g = np.random.default_rng(len(spots))
    for x, y, z, r in spots:
        c.ball(bone, (x, y, z), r * 0.8, mat)
        for _ in range(5):
            d = unit(g.normal(size=3)) * r * 0.62
            c.ball(bone, (x + d[0], y + d[1], z + d[2]), r * g.uniform(0.32, 0.55), mat, k=0.02)


def _passenger(m: Model, bone: str, at: Vec, yaw: float, who: str, size: float = 1.0) -> None:
    """Somebody small, looking out."""
    looks = {
        "bear": ("#5c3a22", "#a07c54", "round", "#1c1716", 0.02), "rabbit": ("#a08c78", "#e0d4c0", "long", "#a86c64", 0.02), "fox": ("#a8501c", "#e8dcc8", "pointed", "#1c1716", 0.022),
        "duck": ("#e0dccc", "#d88c1c", "none", "#d88c1c", 0.012), "mouse": ("#84786c", "#c8bcac", "big", "#b87870", 0.014), "cat": ("#54483c", "#d8d0c0", "pointed", "#a86c64", 0.018), "pig": ("#d0988c", "#c88478", "flop", "#b87468", 0.004),
    }
    main, snout, ears, tip, long = looks[who]
    fur_ = plume(main, long) if who == "duck" else coat(main, long)
    way = turn((0, yaw, 0))
    put = lambda x, y, z: tuple(vec(at) + way @ (vec((x, y, z)) * size))  # noqa: E731
    c = m.clay(k=0.018 * size, detail=64, tris=1100, joint=0.006)
    c.exact = False
    c.ball(bone, put(0, 0, 0), (0.042 * size, 0.04 * size, 0.042 * size), fur_)
    c.limb(bone, put(0, -0.05, -0.012), put(0, -0.01, 0), 0.034 * size, 0.032 * size, fur_)
    if who == "duck":
        c.ball(bone, put(0, -0.01, 0.052), (0.019 * size, 0.0085 * size, 0.024 * size), Mat(snout, rough=0.35, fuzz=0), (0, yaw, 0), k=0.004)
    else:
        far = {"fox": 0.062, "mouse": 0.058, "cat": 0.044, "pig": 0.054}.get(who, 0.052)
        c.limb(bone, put(0, -0.011, 0.022), put(0, -0.015, far), 0.021 * size, 0.0115 * size if who != "pig" else 0.017 * size, coat(snout, long * 0.4))
        m.solid(bone, Mat(tip, rough=0.3, fuzz=0, stuff="leather"), sphere((0.0085 * size, 0.0065 * size, 0.0055 * size) if who != "pig" else (0.017 * size, 0.0145 * size, 0.004), 10).moved(put(0, -0.008 if who != "pig" else -0.015, far + 0.0115 if who != "pig" else far + 0.016), way))
    for s in (-1, 1):
        if ears == "long":
            c.limb(bone, put(s * 0.017, 0.033, -0.01), put(s * 0.026, 0.118, -0.02), 0.012 * size, 0.0085 * size, fur_, k=0.008)
        elif ears == "round":
            c.ball(bone, put(s * 0.031, 0.034, -0.004), (0.0155 * size, 0.0155 * size, 0.008 * size), fur_, (0, yaw, 0), k=0.006)
        elif ears == "big":
            c.ball(bone, put(s * 0.035, 0.036, -0.006), (0.022 * size, 0.024 * size, 0.005 * size), hide("#b08878"), (0, yaw + s * 16, 0), k=0.004)
        elif ears == "pointed":
            c.limb(bone, put(s * 0.024, 0.026, 0), put(s * 0.032, 0.066, -0.004), 0.014 * size, 0.003 * size, fur_, k=0.008)
        elif ears == "flop":
            c.limb(bone, put(s * 0.028, 0.032, 0), put(s * 0.036, 0.034, 0.028), 0.0125 * size, 0.005 * size, fur_, k=0.006)
        p, n = c.hit(put(s * 0.0185, 0.0075, 0.2), -(way @ vec((0, 0, 1))))
        m.solid(bone, Mat("#120c08", rough=0.04, fuzz=0), sphere(0.0064 * size, 10).moved(p - n * 0.0012))
        m.solid(bone, GLINT, sphere(0.0012 * size, 5).moved(p + n * 0.0044 * size + vec((-0.0016, 0.0026, 0)) * size))
        c.trim(tuple(p), 0.013 * size, 0.1, 0.012 * size)
    m.comb(bone, lambda p: p - vec(put(0, 0, 0.09)))


# --- on the road ---------------------------------------------------------------------------------


@toy
def bus() -> Model:
    m = _car("bus", 46)
    red, cream = paintwork("#a01812", 0.2), paintwork("#e4d8b8", 0.26)
    c = _shell(m, 0.01, 170, 7000)
    long, wide = 0.56, 0.235
    c.box("torso", (0, 0.5, 0), (wide, 0.4, long), 0.055, red)
    c.exact = False
    _band(m, c, cream, lambda p: np.abs(p[:, 1] - 0.552) - 0.019, (-0.26, 0.52, -0.59), (0.26, 0.59, 0.59))
    for z in (0.33, -0.34):
        _arch(m, c, wide - 0.02, z, 0.105)
    _wheels(m, (0.33, -0.34), 0.105, 0.192, 0.036, hub=paintwork("#7c140e", 0.3))
    for s in (-1, 1):
        for y, zs in ((0.705, (-0.42, -0.21, 0.0, 0.21, 0.42)), (0.4, (-0.42, -0.21, 0.0, 0.21))):
            for z in zs:
                _pane(m, (s * wide, y, z), (0.0045, 0.082, 0.086), bar=0.4)
        for y in (0.6, 0.502, 0.285, 0.812):
            _seam(m, [(s * (wide + 0.0004), y, -long + 0.05), (s * (wide + 0.0004), y, long - 0.05)], r=0.0024, mat=cream if y in (0.6, 0.502) else SEAM)
        _seam(m, [(s * (wide + 0.0004), 0.5, 0.315), (s * (wide + 0.0004), 0.24, 0.315)])
        _pane(m, (s * wide, 0.4, 0.44), (0.0045, 0.082, 0.062))
        m.solid("torso", Mat("#d8c8a0", rough=0.5, fuzz=0), block((0.0012, 0.017, 0.17), 0.001).moved((s * (wide + 0.0012), 0.552, 0.02)))
        g = np.random.default_rng(4)
        for i in range(12):
            m.solid("torso", red, block((0.0012, 0.008, 0.0034), 0.0008).moved((s * (wide + 0.0024), 0.552 + g.normal(0, 0.0008), 0.02 + (i - 5.5) * 0.0265 + (0.008 if i > 5 else -0.004))))
    z = long
    for x in (-0.105, 0.105):
        _pane(m, (x, 0.705, z), (0.095, 0.082, 0.0045))
        _pane(m, (x, 0.41, z), (0.097, 0.078, 0.0045))
    m.solid("torso", SEAM, block((0.115, 0.028, 0.004), 0.003).moved((0, 0.555, z + 0.001)))
    for i in range(9):  # Where it is going, in yellow letters on a blind.
        m.solid("torso", Mat("#f0c848", rough=0.5, glow=0.4, fuzz=0), block((0.0068 if i % 3 else 0.004, 0.0115, 0.0008), 0.0008).moved((-0.082 + i * 0.0205, 0.555, z + 0.0055)))
    _wipers(m, 0.41, z, 0.13, 0.07, 0)
    _grille(m, (0, 0.235, z + 0.001), (0.062, 0.058), 9, CHROME)
    m.solid("torso", GOLD, cylinder(0.0165, 0.003, 0.0015, 24, "z").moved((0, 0.312, z + 0.004)))
    _lamps(m, 0.155, 0.225, z + 0.004, 0.03)
    for s in (-1, 1):
        m.solid("torso", AMBER, sphere((0.012, 0.012, 0.005), 12).moved((s * 0.155, 0.283, z + 0.002)))
    m.solid("torso", paintwork("#c8c0ac", 0.3), block((0.228, 0.021, 0.02), 0.014).moved((0, 0.125, z)))
    _plate(m, (0, 0.167, z + 0.004))
    _plate(m, (0.1, 0.24, -z - 0.002), True, 2, (0, 180, 0))
    _pane(m, (0, 0.705, -z), (0.17, 0.082, 0.0045))
    _pane(m, (0, 0.4, -z), (0.15, 0.082, 0.0045))
    _tail_lamps(m, 0.19, 0.27, -z - 0.002)
    _mirror(m, wide - 0.012, 0.44, z - 0.03)
    for i, (z_, y, who) in enumerate(((-0.42, 0.7, "bear"), (-0.21, 0.69, "rabbit"), (0.0, 0.7, "fox"), (0.21, 0.695, "pig"), (-0.42, 0.39, "cat"), (-0.21, 0.395, "duck"), (0.0, 0.39, "mouse"))):
        _passenger(m, "torso", (-wide - 0.006, y, z_ + 0.004), -74 + (i % 3) * 14, who, 1.12)
    m.pose("b", body=dict(r=(-3, 0, 0), t=(0, 0.02, 0)))
    return m


def _roof(m: Model, wide: float, y: float, rise: float, reach_: float, z0: float, z1: float, mat: Mat) -> None:
    """A sheet of steel, bent to the shape of a carriage roof."""
    n = 28
    a = np.linspace(-reach_, reach_, n + 1)
    x, h = np.sin(a) * wide, y + np.cos(a) * rise
    out = unit(np.stack([np.sin(a) / wide, np.cos(a) / rise, 0 * a], axis=1))
    for off, side in ((0.0, 1), (-0.012, -1)):
        p = np.stack([np.stack([x, h, 0 * x + z], axis=1) + out * off for z in (z0, z1)], axis=1).astype(F)
        i = np.arange(n) * 2
        m.solid("torso", mat, Solid(p.reshape(-1, 3), np.repeat(out * side, 2, axis=0).astype(F), np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i + 1, i + 3, i + 2], 1)])))
    for z in (z0, z1):
        m.solid("torso", mat, rod([tuple(vec((u, v, z)) - o * 0.006) for u, v, o in zip(x[::2], h[::2], out[::2])], 0.0068, 7, 30))
    for s in (-1, 1):
        m.solid("torso", mat, rod([(s * x[-1], h[-1] - 0.004, z0), (s * x[-1], h[-1] - 0.004, z1)], 0.0072, 7, 1))


@toy
def train() -> Model:
    m = _car("train", 60)
    green, red, black = paintwork("#1c4a26", 0.2), paintwork("#9c1c14", 0.24), Mat("#1c1c1e", rough=0.42, metal=0.35, fuzz=0, stuff="metal")
    m.solid("torso", green, lathe([(0, 0.1), (0.165, 0.1), (0.172, 0.112), (0.172, 0.6), (0.165, 0.612), (0, 0.612)][::-1], 48, 40, "z").moved((0, 0.42, 0)))
    m.solid("torso", black, lathe([(0, 0.6), (0.178, 0.6), (0.184, 0.608), (0.184, 0.7), (0.176, 0.712), (0.16, 0.716), (0.156, 0.722), (0.11, 0.738), (0, 0.744)][::-1], 48, 35, "z").moved((0, 0.42, 0)))
    for z in (0.16, 0.31, 0.46, 0.598):
        m.solid("torso", GOLD, lathe([(0.1722, -0.009), (0.1755, -0.007), (0.1755, 0.007), (0.1722, 0.009)], 48, 60, "z").moved((0, 0.42, z)))
    for a in np.linspace(0, 2 * math.pi, 18, endpoint=False):
        m.solid("torso", black, sphere((0.0052, 0.0052, 0.004), 7).moved((math.sin(a) * 0.17, 0.42 + math.cos(a) * 0.17, 0.7155)))
    # The smokebox door, with its wheel.
    m.solid("torso", steel("#888c90", 0.36), block((0.118, 0.0055, 0.004), 0.002).moved((-0.012, 0.47, 0.741)), block((0.118, 0.0055, 0.004), 0.002).moved((-0.012, 0.37, 0.741)))
    m.solid("torso", CHROME, ring(0.032, 0.004, 26, 7, "z").moved((0, 0.42, 0.768)), cylinder(0.009, 0.016, 0.002, 14, "z").moved((0, 0.42, 0.756)), *(rod([(0, 0.42, 0.768), (math.sin(a) * 0.032, 0.42 + math.cos(a) * 0.032, 0.768)], 0.0028, 6, 1) for a in np.arange(4) * math.pi / 2 + 0.5))
    c = _shell(m, 0.004, 150, 5000)
    c.box("torso", (0, 0.215, 0.2), (0.195, 0.02, 0.56), 0.006, black)
    c.box("torso", (0, 0.2, 0.755), (0.2, 0.042, 0.014), 0.005, red)
    c.box("torso", (0, 0.5, -0.17), (0.2, 0.28, 0.16), 0.012, green)
    c.cut(lambda p: d_box(p, (0, 0.62, -0.22), (0.4, 0.09, 0.07), 0.02), 0.003)
    c.cut(lambda p: d_box(p, (0, 0.55, -0.2), (0.18, 0.22, 0.17), 0.01), 0.003)
    _roof(m, 0.25, 0.62, 0.205, 1.05, -0.37, 0.03, black)
    for s in (-1, 1):
        for z in (0.5, 0.33, 0.16):
            wheel(m, f"wheel{int(z * 100)}{'L' if s > 0 else 'R'}", (s * 0.165, 0.098, z), 0.093, 0.016, hub=red, tyre=steel("#6c6c70", 0.4), nuts=0, deep=0.2, tread=False)
        wheel(m, f"wheel{-18}{'L' if s > 0 else 'R'}", (s * 0.165, 0.098, -0.18), 0.093, 0.016, hub=red, tyre=steel("#6c6c70", 0.4), nuts=0, deep=0.2, tread=False)
        m.solid("body", steel("#a8acb0", 0.25), block((0.0055, 0.0105, 0.175), 0.003).moved((s * 0.192, 0.075, 0.33)), rod([(s * 0.198, 0.075, 0.5), (s * 0.198, 0.16, 0.66)], 0.0065, 7, 1))
        for z in (0.5, 0.33, 0.16):
            m.solid("body", CHROME, cylinder(0.0125, 0.006, 0.002, 14, "x").moved((s * 0.2, 0.075, z)))
        m.solid("torso", black, cylinder(0.05, 0.078, 0.008, 26, "z").moved((s * 0.165, 0.16, 0.645)))
        m.solid("torso", CHROME, ring(0.05, 0.004, 26, 6, "z").moved((s * 0.165, 0.16, 0.722)))
        m.solid("torso", GOLD, rod([(s * 0.168, 0.515, 0.1), (s * 0.168, 0.515, 0.6)], 0.0042, 7, 1))
        for z in (0.14, 0.34, 0.56):
            m.solid("torso", GOLD, sphere(0.0072, 8).moved((s * 0.166, 0.513, z)))
        for w in (0.012, 0.0):
            _seam(m, [(s * 0.2008, 0.29 + w, -0.31 + w), (s * 0.2008, 0.29 + w, -0.03 - w), (s * 0.2008, 0.47 - w, -0.03 - w), (s * 0.2008, 0.47 - w, -0.31 + w), (s * 0.2008, 0.29 + w, -0.31 + w)], r=0.0015, mat=GOLD if w else red)
        m.solid("torso", CHROME, cylinder(0.024, 0.018, 0.004, 22, "z").moved((s * 0.105, 0.2, 0.79)), cylinder(0.011, 0.022, 0.002, 14, "z").moved((s * 0.105, 0.2, 0.775)))
        _pane(m, (s * 0.115, 0.6, -0.0085), (0.045, 0.045, 0.004), chrome=False)
    m.solid("torso", STEEL, rod([(0, 0.2, 0.77), (0, 0.19, 0.795), (0, 0.165, 0.8), (0, 0.16, 0.78)], 0.006, 7, 8))
    chimney_ = lathe([(0.068, 0), (0.05, 0.012), (0.044, 0.03), (0.047, 0.15), (0.058, 0.165), (0.062, 0.178), (0.058, 0.188), (0.05, 0.188), (0.038, 0.16), (0.036, 0.06), (0, 0.06)], 32, 30)
    m.solid("torso", black, chimney_.moved((0, 0.59, 0.62)))
    m.solid("torso", GOLD, lathe([(0.0585, 0.166), (0.063, 0.172), (0.0635, 0.18), (0.059, 0.189)], 32, 60).moved((0, 0.59, 0.62)))
    m.solid("torso", GOLD, lathe([(0.062, 0), (0.048, 0.012), (0.047, 0.05), (0.036, 0.078), (0.014, 0.092), (0, 0.094)], 30, 50).moved((0, 0.585, 0.38)))
    m.solid("torso", BRASS, cylinder(0.011, 0.034, 0.003, 14).moved((0.02, 0.625, 0.2)), cylinder(0.011, 0.034, 0.003, 14).moved((-0.02, 0.625, 0.2)), sphere((0.017, 0.012, 0.017), 12).moved((0.02, 0.663, 0.2)))
    _lamp(m, (0, 0.64, 0.722), 0.03)
    m.solid("torso", BRASS, cylinder(0.032, 0.022, 0.004, 24, "z").moved((0, 0.64, 0.7)))
    # A carriage behind, in varnished teak.
    car = _shell(m, 0.004, 120, 2600)
    teak, cream = timber("#7c4420", "y", 0.28), paintwork("#dcd0b0", 0.3)
    car.box("torso", (0, 0.43, -0.72), (0.2, 0.22, 0.32), 0.014, teak)
    car.box("torso", (0, 0.195, -0.72), (0.19, 0.022, 0.33), 0.008, black)
    _roof(m, 0.235, 0.545, 0.17, 1.08, -1.07, -0.37, cream)
    ends = [(math.sin(a) * 0.2, 0.53 + math.cos(a) * 0.165) for a in np.linspace(-1.35, 1.35, 13)] + [(0.196, 0.6), (-0.196, 0.6)]
    for z in (-0.405, -1.035):
        g = m.clay(k=0.002, detail=90, tris=400, joint=0.004)
        g.slab("torso", (0, 0, z), np.asarray(ends, dtype=F), 0.012, teak, soft=0.003)
    for s in (-1, 1):
        for z in (-0.92, -0.72, -0.52):
            _pane(m, (s * 0.2, 0.505, z), (0.004, 0.07, 0.07), bar=0.45)
            for q in (-0.1, 0.1):
                m.solid("torso", timber("#542c14", "y", 0.3), block((0.0035, 0.2, 0.006), 0.002).moved((s * 0.201, 0.43, z + q)))
        for y in (0.405, 0.245, 0.6):
            m.solid("torso", timber("#542c14", "z", 0.3), block((0.0035, 0.006, 0.31), 0.002).moved((s * 0.201, y, -0.72)))
        for z in (-0.92, -0.52):
            wheel(m, f"wheel{int(-z * 100)}c{'L' if s > 0 else 'R'}", (s * 0.165, 0.088, z), 0.083, 0.016, hub=black, tyre=steel("#6c6c70", 0.4), nuts=0, deep=0.2, tread=False)
    m.solid("torso", IRON, block((0.02, 0.014, 0.06), 0.004).moved((0, 0.19, -0.375)))
    _passenger(m, "torso", (-0.205, 0.5, -0.92), -76, "rabbit", 1.05)
    _passenger(m, "torso", (-0.205, 0.5, -0.52), -66, "bear", 1.1)
    steam = m.bone("smoke", (0, 0.8, 0.6), "body")
    _puffs(m, steam, ((0, 0.83, 0.6, 0.045), (0.01, 0.89, 0.55, 0.065), (-0.01, 0.95, 0.46, 0.085), (0.02, 1.0, 0.33, 0.095), (0.0, 1.03, 0.18, 0.085)), STEAM, 3000)
    m.pose("a", smoke=dict(s=0.8))
    m.pose("b", smoke=dict(s=1.15), body=dict(t=(0, 0.015, 0)))
    return m


def _truck(name: str, paint: Mat, yaw: float = 45, tall: float = 0.0) -> tuple[Model, Clay]:
    """The front half of a lorry: a cab with doors, a bonnet and a chassis, ready for something to go behind."""
    m = _car(name, yaw)
    c = _shell(m, 0.012, 170, 6000)
    c.box("torso", (0, 0.44 + tall / 2, 0.31), (0.225, 0.25 + tall / 2, 0.16), 0.035, paint)
    c.box("torso", (0, 0.3, 0.45), (0.215, 0.135, 0.115), 0.04, paint, k=0.012)
    c.cut(lambda p: 0.67 + tall - p[:, 1] - 0.28 * np.clip(p[:, 2] - 0.4, 0, 1), 0.01)
    for s in (-1, 1):
        c.ball("torso", (s * 0.19, 0.22, 0.43), (0.06, 0.11, 0.135), paint, k=0.03)
    c.box("torso", (0, 0.165, -0.14), (0.085, 0.03, 0.5), 0.006, IRON, k=0.003)
    _arch(m, c, 0.215, 0.41, 0.115)
    _pane(m, (0, 0.555 + tall, 0.468), (0.178, 0.078, 0.0045), (-7, 0, 0))
    _wipers(m, 0.555 + tall, 0.47, 0.12, 0.07, -7)
    for s in (-1, 1):
        _pane(m, (s * 0.225, 0.555 + tall, 0.315), (0.0045, 0.074, 0.088))
        m.solid("torso", IRON, block((0.035, 0.008, 0.055), 0.003).moved((s * 0.2, 0.19, 0.24)))
        m.solid("torso", AMBER, sphere((0.007, 0.0085, 0.012), 10).moved((s * 0.24, 0.35, 0.52)))
    _door(m, 0.2262, 0.24, 0.65 + tall, 0.2, 0.425)
    _grille(m, (0, 0.33, 0.566), (0.105, 0.066), 7)
    _lamps(m, 0.162, 0.315, 0.561, 0.032)
    m.solid("torso", CHROME, block((0.232, 0.025, 0.014), 0.009).moved((0, 0.165, 0.574)))
    _plate(m, (0, 0.165, 0.589), seed=len(name))
    _mirror(m, 0.218, 0.56 + tall, 0.45)
    _seam(m, [(-0.13, 0.438, 0.482), (-0.13, 0.432, 0.548), (0.13, 0.432, 0.548), (0.13, 0.438, 0.482)])
    m.solid("torso", IRON, cylinder(0.05, 0.075, 0.012, 22, "z").moved((0.15, 0.19, 0.03)))
    _tail_lamps(m, 0.13, 0.185, -0.645, 0.015)
    return m, c


@toy
def dumptruck() -> Model:
    m, c = _truck("dumptruck", paintwork("#c07818", 0.3))
    orange = paintwork("#b87014", 0.42)
    _wheels(m, (0.41, -0.2, -0.47), 0.115, 0.2, 0.05, hub=paintwork("#c8c4b8", 0.4))
    bed = m.bone("bed", (0, 0.24, -0.62), "body")
    t = _shell(m, 0.003, 130, 3600)
    half = np.array([(-0.24, 0.0), (0.24, 0.0), (0.255, 0.3), (-0.255, 0.3)], dtype=F)
    t.slab(bed, (0, 0.27, -0.26), half, 0.355, orange, soft=0.006)
    t.cut(lambda p: d_slab(p, (0, 0.285, -0.26), half * vec((0.94, 1.2))[:2], 0.335, 0.004), 0.003)
    t.weather(0.004, 26, 4, 3)
    for s in (-1, 1):
        for z in (-0.58, -0.42, -0.26, -0.1, 0.06):
            m.solid(bed, orange, block((0.011, 0.142, 0.013), 0.003).moved((s * 0.256, 0.42, z), (0, 0, s * -2.8)))
        m.solid(bed, orange, block((0.014, 0.012, 0.36), 0.004).moved((s * 0.261, 0.565, -0.26)))
    for z in (0.098, -0.618):
        m.solid(bed, orange, block((0.262, 0.012, 0.012), 0.004).moved((0, 0.565, z)))
    m.solid(bed, orange, block((0.21, 0.008, 0.07), 0.004).moved((0, 0.585, 0.15)))
    m.solid("torso", CHROME, cylinder(0.016, 0.075, 0.003, 14).moved((0, 0.235, 0.02)))
    r = np.random.default_rng(3)
    load, fall = m.bone("load", (0, 0.5, -0.27), bed), m.bone("fall", (0, 0.3, -0.7))
    stone = [Mat(h, rough=0.92, fuzz=0, stuff="rock") for h in ("#7c746c", "#94887c", "#5c5650", "#8c7864")]
    heap = m.clay(k=0.02, detail=70, tris=1200, joint=0.01)
    heap.ball(load, (0, 0.5, -0.26), (0.22, 0.14, 0.31), stone[0])
    heap.weather(0.03, 12, 3, 4)

    def rock_(bone: str, at: Vec, q: float) -> None:
        s = sphere(q, 7)
        v = s.v * (1 + 0.32 * noise(s.v / q * 0.3, 3, int(r.integers(1, 999)), 2))[:, None] * vec(r.uniform(0.7, 1.15, 3))
        m.solid(bone, stone[int(r.integers(0, 4))], Solid(v.astype(F), s.n, s.f).moved(at, tuple(r.uniform(0, 360, 3))).toned(float(r.uniform(0.75, 1.25))))

    for i in range(74):
        a, q = i * 2.4, math.sqrt((i + 0.5) / 74)
        x, z = math.sin(a) * q * 0.215, -0.26 + math.cos(a) * q * 0.31
        rock_(load, (x, 0.525 + 0.115 * (1 - q * q) + r.uniform(-0.01, 0.01), z), r.uniform(0.02, 0.046))
    for i in range(26):
        rock_(fall, (r.uniform(-0.18, 0.18), 0.03 + 0.42 * (i / 26) ** 1.6, -0.86 + 0.14 * (i / 26) + r.uniform(-0.09, 0.05)), r.uniform(0.018, 0.042))
    m.only("b", fall)
    m.pose("b", bed=(-34, 0, 0), body=(-3, 0, 0))
    return m


@toy
def mixer() -> Model:
    m, c = _truck("mixer", paintwork("#1c6c6c", 0.24))
    teal, white = paintwork("#1c6c6c", 0.34), paintwork("#dcd8cc", 0.34)
    _wheels(m, (0.41, -0.2, -0.46), 0.112, 0.2, 0.05, hub=paintwork("#c8c4b8", 0.4))
    drum = m.bone("spindrum", (0, 0.55, -0.22), "body")
    axis = vec((0, 0.34, -0.94))
    frame, mid = facing(axis), vec((0, 0.55, -0.22))
    prof = [(0, -0.285), (0.085, -0.285), (0.13, -0.265), (0.195, -0.12), (0.225, 0.0), (0.222, 0.06), (0.125, 0.29), (0.105, 0.345), (0.115, 0.355), (0.115, 0.375), (0.09, 0.375), (0.08, 0.34), (0, 0.3)]
    s_ = lathe(prof[::-1], 96, 22, "z")
    m.solid(drum, white, s_.moved(mid, frame))
    grow = np.interp  # The painted band winds round the drum, so that you can see it turn.
    zs, rs = [q[1] for q in prof[2:8]], [q[0] for q in prof[2:8]]
    for k in range(2):
        n = 90
        a = np.linspace(0, 2 * math.pi * 1.15, n + 1) + k * math.pi
        z = np.linspace(-0.255, 0.3, n + 1)
        rows = []
        for w in (-0.032, 0.0, 0.032):
            zz = np.clip(z + w, -0.264, 0.34)
            rad = grow(zz, zs, rs) + 0.0022
            rows.append(np.stack([np.sin(a) * rad, np.cos(a) * rad, zz], axis=1))
        v = np.stack(rows, axis=1)
        nn = unit(v * vec((1, 1, 0)))
        i, j = np.meshgrid(np.arange(n), np.arange(2), indexing="ij")
        q = (i * 3 + j).ravel()
        m.solid(drum, teal, Solid(v.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), np.concatenate([np.stack([q, q + 3, q + 1], 1), np.stack([q + 3, q + 4, q + 1], 1)])).moved(mid, frame))
        ridge = np.stack([np.sin(a) * (grow(z, zs, rs) + 0.002), np.cos(a) * (grow(z, zs, rs) + 0.002), z], axis=1)
        m.solid(drum, teal, rod([tuple(mid + frame @ p) for p in ridge[::3]], 0.0055, 6, 60))
    m.traits["spindrum"] = [round(float(x), 3) for x in frame[:, 2]]
    m.solid("torso", IRON, ring(0.232, 0.009, 44, 8, "z").moved(mid + frame @ vec((0, 0, 0.03)), frame))
    for s in (-1, 1):
        for z, y in ((-0.5, 0.42), (-0.32, 0.36)):
            m.solid("torso", IRON, rod([(s * 0.08, 0.185, z), (s * 0.13, y, z)], 0.0115, 7, 1))
        m.solid("torso", IRON, rod([(s * 0.07, 0.185, 0.05), (s * 0.07, 0.42, 0.045)], 0.0115, 7, 1), rod([(s * 0.13, 0.42, -0.5), (s * 0.05, 0.6, -0.56)], 0.0095, 7, 1))
    m.solid("torso", CHROME, cylinder(0.055, 0.04, 0.006, 24, "z").moved((0, 0.45, 0.07), (-20, 0, 0)))
    m.solid("torso", paintwork("#8c1c14", 0.3), cylinder(0.034, 0.09, 0.012, 20, "x").moved((0, 0.33, 0.1)))
    chute = m.clay(k=0.003, detail=70, tris=900, joint=0.006)  # A trough behind, for it to run down.
    a0, a1 = vec((0, 0.56, -0.6)), vec((0, 0.34, -0.8))
    chute.limb("torso", tuple(a0), tuple(a1), 0.055, 0.045, teal)
    chute.cut(lambda p: d_limb(p, tuple(a0 + vec((0, 0.012, 0))), tuple(a1 + vec((0, 0.012, 0))), 0.05, 0.04), 0.002)
    up = unit(np.cross(a1 - a0, vec((1, 0, 0))))
    up = up if up[1] > 0 else -up
    chute.cut(lambda p: 0.012 - (p - a0) @ up, 0.002)
    m.solid("torso", IRON, rod([(0, 0.2, -0.62), (0, 0.42, -0.69)], 0.0085, 7, 1))
    ladder_ = [(-0.1, 0.2, -0.645), (-0.1, 0.62, -0.6)]
    m.solid("torso", IRON, rod(ladder_, 0.005, 6, 1), rod([(x + 0.06, y, z) for x, y, z in ladder_], 0.005, 6, 1), *(rod([(-0.1, 0.26 + i * 0.07, -0.64 + i * 0.0075), (-0.04, 0.26 + i * 0.07, -0.64 + i * 0.0075)], 0.004, 5, 1) for i in range(5)))
    m.pose("b", body=dict(t=(0, 0.02, 0), r=(-2, 0, 0)))
    return m


@toy
def digger() -> Model:
    m = Model("digger", yaw=48)
    yellow, worn = paintwork("#c8941c", 0.34), steel("#6c645c", 0.5)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.4, 0), body)
    m.bone("head", (0, 0.4, 0), body)
    grease = Mat("#2c2824", rough=0.6, fuzz=0, metal=0.3, stuff="metal")
    for s in (-1, 1):  # Crawler tracks: steel shoes, linked round a frame with rollers in it.
        x = s * 0.195
        t = m.clay(k=0.004, detail=70, tris=700, joint=0.01)
        t.box("root", (x, 0.11, 0), (0.028, 0.048, 0.24), 0.02, yellow)
        r_, half = 0.083, 0.235
        loop = 4 * half + 2 * math.pi * r_
        n = 40
        for i in range(n):
            q = i / n * loop
            if q < 2 * half:
                y, z, a = 0.11 + r_, -half + q, 0.0
            elif q < 2 * half + math.pi * r_:
                a = (q - 2 * half) / r_
                y, z = 0.11 + math.cos(a) * r_, half + math.sin(a) * r_
            elif q < 4 * half + math.pi * r_:
                y, z, a = 0.11 - r_, half - (q - 2 * half - math.pi * r_), math.pi
            else:
                a = math.pi + (q - 4 * half - math.pi * r_) / r_
                y, z = 0.11 + math.cos(a) * r_, -half + math.sin(a) * r_
            way = (math.degrees(a), 0, 0)
            m.solid("root", grease, block((0.064, 0.0075, 0.0165), 0.002).moved((x, y, z), way))
            m.solid("root", worn, block((0.064, 0.0055, 0.003), 0.001).moved((x, y + math.cos(a) * 0.0125, z + math.sin(a) * 0.0125), way))
        for z, q in ((-half, 0.062), (half, 0.062), (-0.13, 0.026), (-0.045, 0.026), (0.045, 0.026), (0.13, 0.026)):
            y = 0.11 if q > 0.05 else 0.062
            m.solid("root", grease, cylinder(q, 0.036, 0.005, 24, "x").moved((x, y, z)))
            m.solid("root", yellow, cylinder(q * 0.6, 0.044, 0.004, 18, "x").moved((x, y, z)))
            m.solid("root", worn, cylinder(q * 0.2, 0.049, 0.003, 10, "x").moved((x, y, z)))
    m.solid("root", grease, cylinder(0.13, 0.03, 0.006, 30).moved((0, 0.215, 0)))
    c = _shell(m, 0.006, 150, 4600)
    c.box("body", (0, 0.275, -0.05), (0.215, 0.028, 0.27), 0.01, yellow)
    c.box("body", (0, 0.4, -0.215), (0.21, 0.105, 0.12), 0.03, yellow)
    c.box("body", (0.115, 0.36, 0.02), (0.09, 0.07, 0.13), 0.018, yellow)
    c.box("body", (-0.105, 0.5, 0.05), (0.105, 0.21, 0.145), 0.024, yellow)
    c.weather(0.0022, 30, 3, 3)
    _pane(m, (-0.105, 0.57, 0.194), (0.084, 0.118, 0.0045), bone="body")
    _pane(m, (-0.21, 0.6, 0.05), (0.0045, 0.082, 0.108), bone="body")
    _pane(m, (0.0, 0.6, 0.05), (0.0045, 0.082, 0.108), bone="body")
    _seam(m, [(-0.2112, 0.7, 0.18), (-0.2112, 0.315, 0.18), (-0.2112, 0.315, -0.08), (-0.2112, 0.7, -0.08)], "body")
    m.solid("body", SEAM, block((0.004, 0.006, 0.02), 0.002).moved((-0.2125, 0.47, -0.05)))
    for i in range(7):
        m.solid("body", SEAM, block((0.002, 0.0045, 0.075), 0.001).moved((0.2105, 0.35 + i * 0.0165, -0.215)), block((0.002, 0.0045, 0.075), 0.001).moved((-0.2105, 0.35 + i * 0.0165, -0.215)))
        m.solid("body", SEAM, block((0.12, 0.0045, 0.002), 0.001).moved((0, 0.36 + i * 0.0165, -0.3355)))
    m.solid("body", IRON, rod([(0.12, 0.49, -0.24), (0.12, 0.6, -0.24), (0.12, 0.62, -0.262)], 0.0135, 12, 8))
    m.solid("body", AMBER, lathe([(0.02, 0), (0.02, 0.02), (0.012, 0.034), (0, 0.037)], 18).moved((-0.12, 0.712, -0.04)))
    _wipers(m, 0.57, 0.196, 0.06, 0.1, 0)
    rail = [(0.2, 0.43, 0.13), (0.2, 0.52, 0.13), (0.2, 0.52, -0.06), (0.2, 0.5, -0.08)]
    m.solid("body", yellow, rod(rail, 0.0055, 7, 12))
    boom = m.bone("arm1", (0.12, 0.36, 0.16), body)
    stick = m.bone("arm2", (0.12, 0.76, 0.5), boom)
    scoop = m.bone("arm3", (0.12, 0.32, 0.7), stick)
    x = 0.12

    def girder(bone: str, line: Sequence[tuple[float, float]], wide: Sequence[float], half: float) -> None:
        pts = curve([(0, y, z) for y, z in line], 14)
        d = unit(np.gradient(pts, axis=0))
        n = np.stack([0 * d[:, 0], -d[:, 2], d[:, 1]], axis=1)
        w = np.interp(np.linspace(0, 1, 15), np.linspace(0, 1, len(wide)), wide)[:, None]
        g = m.clay(k=0.003, detail=170, tris=1700, joint=0.006)
        edge = np.vstack([(pts + n * w)[:, [2, 1]], (pts - n * w)[::-1][:, [2, 1]]]).astype(F)
        g.slab(bone, (x, 0, 0), edge, half, yellow, (0, -90, 0), soft=0.004)

    girder(boom, ((0.36, 0.16), (0.62, 0.24), (0.76, 0.5)), (0.035, 0.052, 0.03), 0.026)
    girder(stick, ((0.84, 0.44), (0.72, 0.52), (0.33, 0.69)), (0.022, 0.042, 0.022), 0.021)
    for bone, y, z, q in ((boom, 0.36, 0.16, 0.026), (stick, 0.76, 0.5, 0.022), (scoop, 0.32, 0.7, 0.018)):
        m.solid(bone, worn, cylinder(q, 0.036, 0.003, 20, "x").moved((x, y, z)))
        m.solid(bone, grease, cylinder(q * 0.55, 0.041, 0.002, 12, "x").moved((x, y, z)))
    for bone, a, b, q in ((boom, (0.36, 0.24), (0.6, 0.29), 0.0145), (boom, (0.66, 0.26), (0.835, 0.43), 0.0125), (stick, (0.77, 0.545), (0.45, 0.685), 0.0105)):  # Rams.
        a_, b_ = vec((x, a[0], a[1])), vec((x, b[0], b[1]))
        m.solid(bone, grease, rod([a_, a_ * 0.42 + b_ * 0.58], q, 12, 1))
        m.solid(bone, CHROME, rod([a_ * 0.45 + b_ * 0.55, b_], q * 0.6, 10, 1))
    for off in (-0.012, 0.012):
        m.solid(boom, RUBBER, rod([(x + off, 0.4, 0.13), (x + off, 0.64, 0.19), (x + off, 0.79, 0.42), (x + off, 0.75, 0.56)], 0.0038, 6, 18))
    b = m.clay(k=0.004, detail=110, tris=2600, joint=0.01)
    side = blob([(-0.05, 0.045), (0.02, 0.05), (0.075, 0.01), (0.07, -0.075), (0.0, -0.115), (-0.085, -0.075)], 26)
    b.slab(scoop, (x, 0.27, 0.68), side, 0.088, worn, (0, -90, 0), soft=0.004)
    b.cut(lambda p: d_slab(p, (x, 0.272, 0.672), side * 0.9 - np.array([0.012, -0.0], dtype=F), 0.081, 0.004, (0, -90, 0)), 0.003)
    b.weather(0.004, 26, 4, 3)
    for q in (-0.07, -0.035, 0.0, 0.035, 0.07):
        m.solid(scoop, steel("#a09890", 0.4), rod([(x + q, 0.212, 0.612), (x + q, 0.232, 0.58), (x + q, 0.25, 0.56)], [0.0105, 0.0085, 0.002], 6, 4))
    earth = m.bone("earth", (x, 0.27, 0.66), scoop)
    e = m.clay(k=0.02, detail=60, tris=1000, joint=0.01)
    e.ball(earth, (x, 0.27, 0.655), (0.076, 0.05, 0.06), MUD)
    e.weather(0.026, 22, 3, 4)
    r = np.random.default_rng(3)
    for i in range(16):
        q = r.uniform(0.006, 0.016)
        m.solid(earth, MUD, sphere(q, 6).moved((x + r.uniform(-0.06, 0.06), 0.31 + r.uniform(-0.012, 0.012), 0.65 + r.uniform(-0.045, 0.04))).toned(float(r.uniform(0.7, 1.4))))
    m.only("b", earth)
    m.pose("a", arm1=(8, 0, 0))
    m.pose("b", arm1=(-26, 0, 0), arm2=(-22, 0, 0), arm3=(38, 0, 0), body=(0, 6, 0))
    return m


# --- to the rescue -------------------------------------------------------------------------------


def _beacon(m: Model, at: Vec, wide: float, mats: Sequence[Mat] = (SAPPHIRE, SAPPHIRE)) -> str:
    bone = m.bone("beacon", at, "body")
    x, y, z = at
    m.solid(bone, TRIM, block((wide, 0.007, 0.028), 0.004).moved((x, y - 0.01, z)))
    for s, mat in zip((-1, 1), mats):
        m.solid(bone, mat, block((wide * 0.42, 0.018, 0.024), 0.012).moved((x + s * wide * 0.52, y + 0.013, z)))
        for i in range(-2, 3):
            m.solid(bone, mat, block((0.0016, 0.0185, 0.0245), 0.001).moved((x + s * wide * 0.52 + i * wide * 0.15, y + 0.013, z)))
    m.solid(bone, CHROME, block((wide * 0.08, 0.016, 0.022), 0.004).moved((x, y + 0.012, z)))
    return bone


def _fire(name: str, yaw: float = 45) -> tuple[Model, Clay, Mat]:
    red = paintwork("#a01610", 0.18)
    m, c = _truck(name, red, yaw)
    _wheels(m, (0.41, -0.36), 0.115, 0.2, 0.05, hub=CHROME)
    _beacon(m, (0, 0.71, 0.31), 0.13)
    m.solid("torso", GOLD, block((0.0012, 0.0036, 0.1), 0.001).moved((0.227, 0.44, 0.315)), block((0.0012, 0.0036, 0.1), 0.001).moved((-0.227, 0.44, 0.315)))
    for s in (-1, 1):
        g = m.clay(k=0.002, detail=40, tris=260, joint=0.004)
        g.slab("torso", (s * 0.2268, 0.37, 0.315), star(8, 0.032, 0.021), 0.0018, GOLD, (0, 90, 0), soft=0.001)
    return m, c, red


def _ladder(m: Model, bone: str, a: Vec, b: Vec, wide: float, rungs: int, r: float = 0.011) -> None:
    """Alloy rails with a web between them, and rungs you could stand on."""
    alloy = steel("#b4b8bc", 0.32)
    a, b = vec(a), vec(b)
    d = unit(b - a)
    up = unit(np.cross(d, vec((1, 0, 0))))
    up = up if up[1] > 0 else -up
    for s in (-1, 1):
        off = vec((s * wide, 0, 0))
        m.solid(bone, alloy, rod([a + off, b + off], r * 0.72, 7, 1), rod([a + off + up * 0.05, b + off + up * 0.05], r * 0.6, 7, 1))
        for i in range(rungs * 2):
            p, q = a + (b - a) * i / (rungs * 2) + off, a + (b - a) * (i + 1) / (rungs * 2) + off
            m.solid(bone, alloy, rod([p + up * (0.05 if i % 2 else 0), q + up * (0 if i % 2 else 0.05)], r * 0.32, 5, 1))
    for i in range(rungs):
        m.solid(bone, alloy, cylinder(r * 0.62, wide, 0.002, 9, "x").moved(a + (b - a) * (i + 0.5) / rungs))


def _locker(m: Model, s: int, x: float, y: float, z: float, h: float, d: float) -> None:
    """A roller shutter with a bar to lift it by."""
    m.solid("torso", steel("#8c9094", 0.4), block((0.003, h, d), 0.002).moved((s * x, y, z)))
    n = 11
    for i in range(n):
        m.solid("torso", steel("#c0c4c6", 0.3), block((0.0045, h / n * 0.86, d * 0.95), 0.0025).moved((s * (x + 0.001), y - h + (i + 0.5) * 2 * h / n, z)))
    m.solid("torso", CHROME, rod([(s * (x + 0.013), y - h * 0.86, z - d * 0.5), (s * (x + 0.013), y - h * 0.86, z + d * 0.5)], 0.0036, 7, 1))


@toy
def fire_engine() -> Model:
    m, c, red = _fire("fire-engine")
    white = paintwork("#dcd8d0", 0.24)
    c.box("torso", (0, 0.4, -0.25), (0.22, 0.2, 0.39), 0.014, red, k=0.003)
    _arch(m, c, 0.21, -0.36, 0.115)
    for s in (-1, 1):
        m.solid("torso", white, block((0.0015, 0.017, 0.375), 0.001).moved((s * 0.221, 0.265, -0.25)), block((0.0015, 0.017, 0.09), 0.001).moved((s * 0.227, 0.265, 0.315)))
        m.solid("torso", Mat("#c8d020", rough=0.4, glow=0.05, fuzz=0), block((0.0018, 0.0055, 0.375), 0.001).moved((s * 0.2212, 0.265, -0.25)))
        _locker(m, s, 0.221, 0.455, -0.2, 0.105, 0.075)
        _locker(m, s, 0.221, 0.455, -0.53, 0.105, 0.075)
        m.solid("torso", steel("#8c9094", 0.42), block((0.003, 0.1, 0.055), 0.002).moved((s * 0.221, 0.445, 0.055)))  # The pump panel.
        for y, z in ((0.51, 0.03), (0.51, 0.08), (0.47, 0.03), (0.47, 0.08)):
            m.solid("torso", Mat("#e4e4dc", rough=0.3, fuzz=0), cylinder(0.0145, 0.003, 0.001, 18, "x").moved((s * 0.2245, y, z)))
            m.solid("torso", CHROME, ring(0.0152, 0.0026, 20, 6, "x").moved((s * 0.227, y, z)))
            m.solid("torso", RUBY, block((0.001, 0.0056, 0.0009), 0.0006).moved((s * 0.2282, y + 0.004, z), (38 * (1 if z > 0.05 else -1), 0, 0)))
        for z in (0.03, 0.08):
            m.solid("torso", BRASS, cylinder(0.0165, 0.017, 0.003, 18, "x").moved((s * 0.236, 0.395, z)))
        # A hose, wound up flat.
        for k in range(7):
            m.solid("torso", Mat("#94835c", rough=0.95, fuzz=0.2, stuff="cloth"), ring(0.0135 + k * 0.0086, 0.0046, 26, 6, "x").moved((s * 0.23, 0.46, -0.365)))
        m.solid("torso", steel("#6c7074", 0.42), cylinder(0.073, 0.003, 0.002, 30, "x").moved((s * 0.222, 0.46, -0.365)))
        m.solid("torso", CHROME, rod([(s * 0.235, 0.6, -0.6), (s * 0.235, 0.6, 0.08)], 0.0055, 8, 1))
    lad = m.bone("ladder", (0, 0.63, -0.52), "body")
    _ladder(m, lad, (0, 0.645, -0.6), (0, 0.735, 0.3), 0.078, 11)
    m.solid(lad, IRON, block((0.055, 0.018, 0.045), 0.006).moved((0, 0.622, -0.5)))
    _tail_lamps(m, 0.17, 0.35, -0.645)
    m.pose("b", ladder=(-22, 0, 0), body=dict(t=(0, 0.02, 0), r=(-2, 0, 0)))
    m.traits["flashes"] = 1
    return m


@toy
def ladder_truck() -> Model:
    m, c, red = _fire("ladder-truck")
    c.box("torso", (0, 0.32, -0.25), (0.215, 0.12, 0.39), 0.014, red, k=0.003)
    _arch(m, c, 0.205, -0.36, 0.115)
    for s in (-1, 1):
        m.solid("torso", paintwork("#dcd8d0", 0.24), block((0.0015, 0.014, 0.375), 0.001).moved((s * 0.216, 0.265, -0.25)))
        _locker(m, s, 0.216, 0.355, -0.16, 0.062, 0.1)
        _locker(m, s, 0.216, 0.355, 0.05, 0.062, 0.07)
        _locker(m, s, 0.216, 0.385, -0.4, 0.034, 0.11)
        m.solid("torso", CHROME, rod([(s * 0.2, 0.44, -0.62), (s * 0.2, 0.505, -0.62), (s * 0.2, 0.505, 0.1), (s * 0.2, 0.44, 0.1)], 0.0052, 7, 18))
        m.solid("torso", IRON, block((0.03, 0.012, 0.012), 0.003).moved((s * 0.225, 0.2, -0.58)), cylinder(0.011, 0.06, 0.003, 12).moved((s * 0.25, 0.14, -0.58)))
    turn_ = m.bone("arm1", (0, 0.5, -0.42), "body")
    m.solid("torso", IRON, cylinder(0.125, 0.012, 0.004, 34).moved((0, 0.445, -0.42)))
    m.solid(turn_, red, cylinder(0.105, 0.022, 0.006, 32).moved((0, 0.475, -0.42)), block((0.02, 0.05, 0.05), 0.006).moved((0.1, 0.52, -0.43)), block((0.02, 0.05, 0.05), 0.006).moved((-0.1, 0.52, -0.43)))
    for s in (-1, 1):
        m.solid(turn_, CHROME, rod([(s * 0.05, 0.49, -0.34), (s * 0.05, 0.56, -0.12)], 0.011, 10, 1))
    _ladder(m, turn_, (0, 0.53, -0.55), (0, 0.655, 0.34), 0.08, 10, 0.0125)
    out = m.bone("reach", (0, 0.53, -0.4), turn_)
    _ladder(m, out, (0, 0.55, -0.47), (0, 0.685, 0.38), 0.06, 10, 0.011)
    m.solid(out, steel("#b4b8bc", 0.32), block((0.1, 0.006, 0.055), 0.003).moved((0, 0.69, 0.4), (-8, 0, 0)))  # The cage at the top.
    for s in (-1, 1):
        for z in (0.35, 0.45):
            m.solid(out, red, rod([(s * 0.096, 0.692, z), (s * 0.096, 0.775, z)], 0.0045, 6, 1))
        m.solid(out, red, rod([(s * 0.096, 0.775, 0.35), (s * 0.096, 0.775, 0.45)], 0.0045, 6, 1), rod([(s * 0.096, 0.735, 0.35), (s * 0.096, 0.735, 0.45)], 0.0035, 6, 1))
    m.solid(out, red, rod([(-0.096, 0.775, 0.45), (0.096, 0.775, 0.45)], 0.0045, 6, 1), rod([(-0.096, 0.735, 0.45), (0.096, 0.735, 0.45)], 0.0035, 6, 1))
    _tail_lamps(m, 0.17, 0.35, -0.642)
    m.pose("a", arm1=(-3, 0, 0))
    m.pose("b", arm1=(-46, 0, 0), reach=dict(t=(0, 0.09, 0.62)))
    m.traits["flashes"] = 1
    return m


@toy
def engine_tank() -> Model:
    """A fire engine with its side taken off, to show the water inside."""
    m, c, red = _fire("engine-tank", 58)
    c.box("torso", (0, 0.4, -0.25), (0.22, 0.2, 0.39), 0.014, red, k=0.003)
    c.cut(lambda p: np.minimum(d_box(p, (0.1, 0.42, -0.25), (0.3, 0.155, 0.35), 0.012), d_box(p, (-0.1, 0.42, -0.25), (0.3, 0.155, 0.35), 0.012)), 0.003)
    _arch(m, c, 0.21, -0.36, 0.115)
    inside = Mat("#8c9298", rough=0.45, metal=0.5, fuzz=0, stuff="metal")
    m.solid("torso", inside, block((0.2, 0.004, 0.345), 0.002).moved((0, 0.27, -0.25)), block((0.2, 0.155, 0.004), 0.002).moved((0, 0.42, -0.597)), block((0.2, 0.155, 0.004), 0.002).moved((0, 0.42, 0.096)))
    # The tank: water between plates of thick glass, with steel bands.
    n, k = 22, 26
    u, v = np.meshgrid(np.linspace(-1, 1, n + 1), np.linspace(-1, 1, k + 1), indexing="ij")
    p = np.stack([u * 0.175, 0.505 + 0.006 * np.sin(u * 9 + v * 4) + 0.004 * np.sin(v * 15 - u * 5), -0.37 + v * 0.205], axis=2)
    nn = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
    q = (i * (k + 1) + j).ravel()
    water = Mat("#4c8c9c", rough=0.03, metal=0.15, glow=0.08, fuzz=0)
    m.solid("torso", water, Solid(p.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), np.concatenate([np.stack([q, q + k + 1, q + 1], 1), np.stack([q + k + 1, q + k + 2, q + 1], 1)])))
    m.solid("torso", water, block((0.175, 0.112, 0.205), 0.004).moved((0, 0.39, -0.37)))
    r = np.random.default_rng(4)
    for _ in range(40):  # Bubbles.
        s_ = r.uniform(0.0022, 0.0055)
        side = r.choice([-1, 1])
        m.solid("torso", Mat("#c8dce0", rough=0.03, fuzz=0), sphere(s_, 6).moved((side * 0.1755, r.uniform(0.29, 0.49), r.uniform(-0.56, -0.18))))
    for z in (-0.575, -0.37, -0.165):
        for s in (-1, 1):
            m.solid("torso", CHROME, block((0.0035, 0.135, 0.0095), 0.002).moved((s * 0.181, 0.41, z)))
        m.solid("torso", CHROME, block((0.183, 0.0035, 0.0095), 0.002).moved((0, 0.546, z)))
    for y in (0.276, 0.543):
        for s in (-1, 1):
            m.solid("torso", CHROME, block((0.0035, 0.007, 0.21), 0.002).moved((s * 0.181, y, -0.37)))
    pump = m.bone("spinpump", (-0.17, 0.42, 0.0), "body")
    m.solid("torso", paintwork("#2c4c6c", 0.3), cylinder(0.07, 0.1, 0.012, 30, "x").moved((0, 0.4, 0.0)), block((0.12, 0.03, 0.07), 0.01).moved((0, 0.305, 0.0)))
    m.solid("torso", CHROME, rod([(0, 0.4, -0.16), (0, 0.4, -0.05)], 0.02, 14, 1))
    for a in np.arange(8) * math.pi / 4:
        m.solid("torso", CHROME, cylinder(0.006, 0.103, 0.002, 6, "x").moved((0, 0.4 + math.sin(a) * 0.058, math.cos(a) * 0.058)))
    m.solid(pump, BRASS, ring(0.055, 0.0085, 32, 9, "x").moved((-0.185, 0.42, 0.0)), cylinder(0.014, 0.022, 0.003, 16, "x").moved((-0.175, 0.42, 0.0)), *(rod([(-0.185, 0.42, 0.0), (-0.185, 0.42 + math.cos(a) * 0.053, math.sin(a) * 0.053)], 0.0052, 7, 1) for a in np.arange(5) * 2 * math.pi / 5))
    m.traits["spinpump"] = "x"
    for y, z in ((0.535, -0.03), (0.535, 0.03)):
        m.solid("torso", Mat("#e4e4dc", rough=0.3, fuzz=0), cylinder(0.019, 0.005, 0.001, 20, "x").moved((-0.165, y, z)))
        m.solid("torso", CHROME, ring(0.0195, 0.0034, 22, 7, "x").moved((-0.17, y, z)))
        m.solid("torso", RUBY, block((0.001, 0.0075, 0.0011), 0.0006).moved((-0.1712, y + 0.005, z), (30 if z > 0 else -40, 0, 0)))
    m.solid("torso", BRASS, cylinder(0.024, 0.032, 0.005, 22, "x").moved((-0.215, 0.29, 0.0)), ring(0.024, 0.004, 22, 7, "x").moved((-0.246, 0.29, 0.0)))
    jet = m.bone("jet", (-0.24, 0.29, 0.0), "body")
    for i in range(18):
        a, w = i * 2.4, math.sqrt((i + 0.5) / 18)
        e = vec((0, math.cos(a), math.sin(a))) * w
        pts = curve([tuple(vec((-0.246, 0.29, 0)) + e * 0.014), tuple(vec((-0.36, 0.295, 0.01)) + e * 0.022), tuple(vec((-0.47, 0.2, 0.02)) + e * 0.034), tuple(vec((-0.54, 0.02, 0.03)) + e * 0.05)], 16)
        cut_ = int(r.integers(8, 14))
        m.solid(jet, WATER, rod([tuple(z) for z in pts[:cut_]], [0.006, 0.0045], 5, 8))
        for z in pts[cut_:]:
            s_ = r.uniform(0.003, 0.0065)
            m.solid(jet, WATER, sphere((s_, s_ * 1.5, s_), 5).moved(z + r.normal(0, 0.006, 3)))
    m.only("b", jet)
    m.pose("b", body=(0, 0, 0))
    m.traits["flashes"] = 1
    return m


@toy
def police_car() -> Model:
    m = _car("police-car", 52)
    white, blue = paintwork("#d8d8d4", 0.16), paintwork("#14347c", 0.2)
    c = _shell(m, 0.03, 190, 8500)
    side = blob([(-0.52, 0.2), (-0.52, 0.31), (-0.46, 0.37), (-0.24, 0.39), (0.1, 0.375), (0.36, 0.345), (0.49, 0.295), (0.515, 0.23), (0.49, 0.16), (0.0, 0.13), (-0.48, 0.14)], 60)
    roof = blob([(-0.38, 0.36), (-0.27, 0.49), (-0.16, 0.555), (0.0, 0.56), (0.1, 0.52), (0.26, 0.37), (0.0, 0.33)], 44)
    c.slab("torso", (0, 0, 0), side, 0.225, white, (0, -90, 0), soft=0.05)
    c.slab("torso", (0, 0, 0), roof, 0.185, white, (0, -90, 0), soft=0.05, k=0.02)
    for z in (0.32, -0.32):
        _arch(m, c, 0.2, z, 0.095, lip=False)
    c.exact = False
    for i in range(24):
        for s in (-1, 1):
            m.solid("torso", blue if i % 2 else Mat("#c8c41c", rough=0.3, fuzz=0, stuff="metal"), block((0.0012, 0.027, 0.0187), 0, 0).moved((s * 0.2255, 0.255, -0.432 + i * 0.0374)))
    glass = m.clay(k=0.01, detail=130, tris=3000, joint=0.01)
    glass.slab("torso", (0, 0, 0), roof * 1.0 + np.array([0, 0.0015], dtype=F), 0.1872, GLASS, (0, -90, 0), soft=0.05)
    pillar = lambda p: np.interp(p[:, 1], [0.38, 0.54], [0.0, 1.0])  # noqa: E731
    front = lambda p: 0.232 - 0.135 * pillar(p)  # noqa: E731
    rear = lambda p: -0.352 + 0.15 * pillar(p)  # noqa: E731

    def holes(p: np.ndarray) -> np.ndarray:  # Side windows, windscreen and rear window, between the pillars.
        band = np.maximum(p[:, 1] - 0.522, 0.394 - p[:, 1])
        doors = np.maximum(np.maximum(0.13 - np.abs(p[:, 0]), p[:, 2] - front(p) + 0.036), rear(p) + 0.04 - p[:, 2])
        doors = np.maximum(doors, 0.011 - np.abs(p[:, 2] + 0.075))
        ends = np.maximum(np.abs(p[:, 0]) - 0.142 + 0.02 * pillar(p), np.minimum(front(p) - 0.012 - p[:, 2], p[:, 2] - rear(p) - 0.012))
        return np.maximum(band, np.minimum(doors, ends))

    glass.cut(lambda p: -holes(p), 0.002)
    glass.cut(lambda p: p[:, 1] - 0.36, 0.002)
    _wheels(m, (0.32, -0.32), 0.094, 0.19, 0.036, hub=steel("#a8acb0", 0.26))
    for s in (-1, 1):
        x = s * 0.2256
        for z in (0.165, -0.075, -0.27):
            _seam(m, [(x, 0.365, z), (x, 0.19, z)])
        _seam(m, [(x, 0.175, 0.2), (x, 0.175, -0.2)])
        for z in (-0.045, -0.24):
            m.solid("torso", white, block((0.005, 0.0055, 0.02), 0.004).moved((s * 0.229, 0.318, z)))
        g = m.clay(k=0.002, detail=50, tris=420, joint=0.006)
        g.slab("torso", (s * 0.2275, 0.255, 0.05), star(6, 0.034, 0.02), 0.003, GOLD, (0, 90, 0), soft=0.002)
        lens = facing(unit(vec((s * 0.5, 0.18, 1))))
        p, _ = c.hit((s * 0.165, 0.275, 1), (0, 0, -1))
        m.solid("torso", LAMP, sphere((0.034, 0.021, 0.012), 20).moved(p, lens))
        m.solid("torso", CHROME, ring(1, 0.12, 30, 7, "z").moved(p, lens, (0.034, 0.021, 0.03)))
        p, _ = c.hit((s * 0.17, 0.285, -1), (0, 0, 1))
        m.solid("torso", RUBY, sphere((0.034, 0.018, 0.01), 18).moved(p))
        arm = (s * 0.232, 0.408, 0.17)
        m.solid("torso", white, sphere((0.022, 0.0165, 0.014), 16).moved(arm))
        m.solid("torso", CHROME, sphere((0.0185, 0.0135, 0.002), 14).moved(vec(arm) - vec((0, 0, 0.0128))))
    front_z = float(c.hit((0, 0.24, 1), (0, 0, -1))[0][2])
    _grille(m, (0, 0.245, front_z + 0.001), (0.085, 0.023), 5, SEAM, CHROME)
    m.solid("torso", TRIM, block((0.205, 0.022, 0.02), 0.016, 2).moved((0, 0.175, front_z - 0.002)))
    _plate(m, (0, 0.175, front_z + 0.0195), seed=5)
    back_z = float(c.hit((0, 0.24, -1), (0, 0, 1))[0][2])
    _plate(m, (0, 0.235, back_z - 0.002), True, 6, (0, 180, 0))
    _seam(m, [tuple(c.hit((x, 1, z), (0, -1, 0))[0] + vec((0, 0.0006, 0))) for x, z in [(-0.15, 0.24), (-0.16, 0.34), (-0.13, 0.46), (-0.05, 0.475), (0.05, 0.475), (0.13, 0.46), (0.16, 0.34), (0.15, 0.24)]])
    _beacon(m, (0, 0.575, -0.06), 0.13, (Mat("#d01810", rough=0.06, glow=0.6, fuzz=0), SAPPHIRE))
    m.pose("b", body=dict(t=(0, 0.02, 0), r=(-3, 0, 0)))
    m.traits["flashes"] = 1
    return m


@toy
def moon_buggy() -> Model:
    """Two seats, four wheels of woven wire, and gold foil on everything that must keep cool."""
    m = _car("moon-buggy", 50)
    alloy, foil, cloth_ = steel("#b8bcc0", 0.34), Mat("#c88c28", rough=0.22, metal=0.85, fuzz=0, stuff="metal"), fabric("#c8c4b8")
    wire = steel("#8c9094", 0.36)
    c = _shell(m, 0.004, 130, 2600)
    c.box("torso", (0, 0.27, 0.0), (0.15, 0.018, 0.4), 0.006, alloy)
    c.box("torso", (0, 0.255, 0.31), (0.12, 0.045, 0.09), 0.012, foil)
    c.box("torso", (0, 0.34, -0.34), (0.14, 0.07, 0.07), 0.01, foil)
    c.bumps.append(lambda p: 0.007 * noise(p, 26, 3, 3, True) * ((np.abs(p[:, 2]) > 0.2)))
    for s in (-1, 1):  # Seats made of webbing.
        seat, back_ = vec((s * 0.085, 0.36, -0.06)), vec((s * 0.085, 0.47, -0.16))
        for i in range(5):
            m.solid("torso", cloth_, block((0.066, 0.004, 0.0125), 0.003).moved(seat + vec((0, 0, -0.056 + i * 0.03))), block((0.066, 0.0125, 0.004), 0.003).moved(back_ + vec((0, -0.056 + i * 0.03, -0.004 * i))))
        for q in (-0.07, 0.07):
            m.solid("torso", alloy, rod([seat + vec((q, 0, 0.075)), seat + vec((q, 0, -0.085)), back_ + vec((q, 0.09, -0.02))], 0.0058, 7, 12), rod([seat + vec((q, 0, 0.05)), seat + vec((q, -0.08, 0.05))], 0.0052, 7, 1), rod([seat + vec((q, 0, -0.06)), seat + vec((q, -0.08, -0.06))], 0.0052, 7, 1))
        m.solid("torso", alloy, rod([(s * 0.15, 0.28, 0.2), (s * 0.15, 0.3, 0.3), (s * 0.13, 0.33, 0.39)], 0.0065, 7, 10))
    m.solid("torso", alloy, rod([(0, 0.28, 0.12), (0, 0.42, 0.13), (0, 0.47, 0.12)], 0.0085, 9, 8))
    m.solid("torso", Mat("#4c5054", rough=0.5, fuzz=0, stuff="metal"), block((0.055, 0.034, 0.011), 0.006).moved((0, 0.49, 0.125), (-24, 0, 0)))
    for x, y in ((-0.03, 0.5), (0.0, 0.5), (0.03, 0.5)):
        m.solid("torso", Mat("#e0ded4", rough=0.3, fuzz=0), cylinder(0.0105, 0.002, 0.001, 16, "z").moved((x, y, 0.133), (-24, 0, 0)))
    m.solid("torso", alloy, rod([(0.03, 0.42, 0.0), (0.03, 0.445, 0.02)], 0.0085, 8, 1), rod([(-0.03, 0.41, 0.12), (0, 0.45, 0.12)], 0.005, 7, 1))
    for i, z in enumerate((0.3, -0.28)):
        for s, t in LR:
            b = m.bone(f"wheel{i}{t}", (s * 0.255, 0.14, z), "body")
            at = vec((s * 0.255, 0.14, z))
            m.solid(b, wire, lathe([(0.132, -0.05), (0.1385, -0.03), (0.14, 0), (0.1385, 0.03), (0.132, 0.05), (0.128, 0.05), (0.134, 0.0), (0.128, -0.05), (0.132, -0.05)], 48, 30, "x").moved(at))
            for k in range(22):  # Titanium treads, set in a chevron.
                a = k * 2 * math.pi / 22
                for q in (-1, 1):
                    p = at + vec((q * 0.024, math.cos(a + q * 0.06) * 0.141, math.sin(a + q * 0.06) * 0.141))
                    m.solid(b, alloy, block((0.026, 0.0024, 0.0075), 0.001).moved(p, turn((math.degrees(a), 0, 0)) @ turn((0, q * 28, 0))))
            for k in range(16):
                a = k * 2 * math.pi / 16
                m.solid(b, wire, rod([at + vec((s * 0.02, math.cos(a) * 0.04, math.sin(a) * 0.04)), at + vec((-s * 0.0, math.cos(a + 0.35) * 0.13, math.sin(a + 0.35) * 0.13))], 0.0026, 5, 1), rod([at + vec((s * 0.02, math.cos(a) * 0.04, math.sin(a) * 0.04)), at + vec((0, math.cos(a - 0.35) * 0.13, math.sin(a - 0.35) * 0.13))], 0.0026, 5, 1))
            m.solid(b, Mat("#a85018", rough=0.4, fuzz=0, stuff="metal"), cylinder(0.044, 0.016, 0.005, 26, "x").moved(at + vec((s * 0.02, 0, 0))))
            m.solid("body", alloy, rod([(s * 0.12, 0.28, z + 0.03), (s * 0.23, 0.15, z)], 0.0075, 8, 1), rod([(s * 0.12, 0.28, z - 0.03), (s * 0.23, 0.15, z)], 0.0075, 8, 1))
            arc = [(s * 0.255, 0.14 + math.cos(a) * 0.17, z + math.sin(a) * 0.17) for a in np.linspace(-0.75, 0.75, 9)]
            for (x0, y0, z0), (x1, y1, z1) in zip(arc, arc[1:]):
                m.solid("body", Mat("#a85018", rough=0.4, fuzz=0, stuff="metal"), block((0.062, 0.0022, 0.0165), 0.001).moved((x0, (y0 + y1) / 2, (z0 + z1) / 2), (math.degrees(math.atan2(-(y1 - y0), z1 - z0)), 0, 0)))
            m.solid("body", alloy, rod([(s * 0.18, 0.225, z), (s * 0.22, 0.31, z)], 0.0045, 6, 1))
    dish = m.bone("tail1", (-0.1, 0.6, 0.31), "body")
    m.solid("torso", alloy, rod([(-0.1, 0.29, 0.31), (-0.1, 0.6, 0.31)], 0.0065, 8, 1))
    way = turn((34, 0, 14))
    bowl = lathe([(0, 0), (0.055, 0.01), (0.1, 0.034), (0.128, 0.062), (0.125, 0.0645), (0.098, 0.037), (0.054, 0.0125), (0, 0.0025)], 40, 40)
    m.solid(dish, foil, bowl.moved((-0.1, 0.6, 0.31), way))
    for a in np.arange(12) * math.pi / 6:
        m.solid(dish, alloy, rod([vec((-0.1, 0.6, 0.31)) + way @ vec((math.sin(a) * q, h - 0.002, math.cos(a) * q)) for q, h in ((0.01, 0), (0.055, 0.009), (0.1, 0.033), (0.127, 0.062))], 0.0016, 4, 8))
    m.solid(dish, alloy, rod([vec((-0.1, 0.6, 0.31)), vec((-0.1, 0.6, 0.31)) + way @ vec((0, 0.085, 0))], 0.0032, 6, 1), cylinder(0.011, 0.008, 0.002, 14).moved(vec((-0.1, 0.6, 0.31)) + way @ vec((0, 0.085, 0)), way))
    m.solid("torso", IVORY, block((0.022, 0.02, 0.032), 0.006).moved((0.08, 0.33, 0.34)), cylinder(0.0125, 0.012, 0.003, 18, "z").moved((0.08, 0.33, 0.38)))
    m.solid("torso", GLASS, sphere((0.0105, 0.0105, 0.004), 12).moved((0.08, 0.33, 0.391)))
    _lamps(m, 0.105, 0.265, 0.408, 0.021)
    dust = m.bone("smoke", (0, 0.05, -0.5))
    r = np.random.default_rng(4)
    _puffs(m, dust, ((0.24, 0.06, -0.46, 0.055), (-0.24, 0.06, -0.48, 0.06), (0.18, 0.1, -0.56, 0.05), (-0.16, 0.09, -0.58, 0.05)), DUSTY, 1600)
    for i in range(60):
        q = r.uniform(0.003, 0.009)
        m.solid(dust, Mat("#7c7870", rough=1, fuzz=0, stuff="regolith"), sphere(q, 5).moved((r.choice([-1, 1]) * 0.24 + r.normal(0, 0.05), 0.2 * r.random() ** 1.6, -0.44 - 0.24 * r.random())))
    m.only("b", dust)
    m.pose("b", body=dict(r=(-12, 0, 0), t=(0, 0.04, 0)))
    return m


# --- animals on the move -------------------------------------------------------------------------


@toy
def bear_scooter() -> Model:
    brown, light, jumper, denim = coat("#5c3a22", 0.036), coat("#a07c54", 0.026), knitted("#34587c"), fabric("#3c4654")
    b = upright("bear-scooter", brown, top=jumper, bottoms=denim, head_y=0.76, shoulders=0.112, plump=1.26, arm_r=(0.045, 0.036), leg_r=(0.058, 0.044), hand=brown, shod=hidebound("#4c3020"), size=0.042, foot_size=0.046, claws=None)
    m, c = b.m, b.c
    c.mow(lambda p: p[:, 1] - 0.66, 0.0, 0.004)
    head(b, (0, 0.79, 0.03), 6, (0.104, 0.092, 0.096), (0.165, 0.036, 0.053, 0.036), brown, snout=light, wide=1.2, cheek=0.05, brow=0.024, neck=((0, 0.62, 0), 0.08, 0.075))
    jaw(b, (0, -0.06, 0.026), (0, -0.07, 0.126), (0.032, 0.024), light, open_=16, wide=1.1)
    lips(b, -0.06, 0.044, 0.06, smile=0.3, split=0.018)
    nosepad(b, (0, -0.017, 0), (0.0245, 0.0175, 0.017))
    ear(b, (0.076, 0.052, -0.015), 0.056, 0.036, brown, coat("#7c5a3c", 0.016), shape="round", tilt=40, turn_=14, lean=0, cup=1.4, hair=0.7, thick=0.014)
    eyes(b, 0.039, 0.015, 0.0145, side=16, iris="#2c180c", pupil=34, lid=brown, look=("open", "soft"))
    # A crash helmet, with a strap.
    hat = m.clay(k=0.014, detail=110, tris=3000, joint=0.01)
    paint = paintwork("#9c1c14", 0.16)
    at = b.on_head(0, 0.036, -0.012)
    hat.ball("head", tuple(at), (0.106, 0.092, 0.112), paint, (6, 0, 0))
    hat.cut(lambda p: ((p - at) @ b.tilt)[:, 1] - 0.008 + 0.16 * ((p - at) @ b.tilt)[:, 2], 0.003)
    hat.cut(lambda p: d_ball(p, tuple(at - vec((0, 0.004, 0))), (0.099, 0.085, 0.105), (6, 0, 0)), 0.003)
    hat.patch(lambda p: np.abs(((p - at) @ b.tilt)[:, 0]) - 0.013, paintwork("#dcd8cc", 0.2))
    c.mow(lambda p: d_ball(p, tuple(at), (0.118, 0.102, 0.124), (6, 0, 0)) + np.clip(((at - p) @ b.tilt)[:, 1] + 0.012, 0, 1), 0.0, 0.02)
    m.solid("head", hidebound("#2c1c12"), *(rod([b.on_head(s * 0.102, 0.04, -0.01), b.on_head(s * 0.098, -0.045, 0.018), b.on_head(s * 0.05, -0.098, 0.05)], 0.0046, 6, 14) for s in (-1, 1)))
    scarf(m, 0.665, 0.08, knitted("#a8341c"), 0.006, flying=True, thick=0.021)
    # Its scooter, enamelled yellow.
    yellow = paintwork("#c8941c", 0.2)
    deck = m.bone("scooter", (0, 0.08, 0), "root")
    m.solid(deck, yellow, block((0.062, 0.0095, 0.225), 0.006, 2).moved((0, 0.1, 0.0)))
    m.solid(deck, Mat("#1c1c1c", rough=0.95, fuzz=0, stuff="asphalt"), block((0.054, 0.0012, 0.17), 0.001).moved((0, 0.1105, -0.01)))
    m.solid(deck, yellow, rod([(0, 0.1, 0.2), (0, 0.135, 0.265), (0, 0.17, 0.298)], 0.0165, 12, 10))
    m.solid(deck, CHROME, rod([(0, 0.165, 0.3), (0, 0.6, 0.235)], 0.0115, 12, 1), rod([(-0.17, 0.612, 0.22), (-0.06, 0.602, 0.236), (0.06, 0.602, 0.236), (0.17, 0.612, 0.22)], 0.0085, 10, 16))
    for s in (-1, 1):
        m.solid(deck, RUBBER, cylinder(0.0135, 0.034, 0.004, 14, "x").moved((s * 0.165, 0.611, 0.2205), (0, s * 8, s * 5)))
        m.solid(deck, STEEL, block((0.0035, 0.052, 0.009), 0.002).moved((s * 0.0265, 0.115, 0.318), (-18, 0, 0)))
    m.solid(deck, BRASS, lathe([(0.019, 0), (0.0195, 0.005), (0.0165, 0.0145), (0.007, 0.02), (0, 0.0205)], 22).moved((0.075, 0.612, 0.232)))
    _lamp(m, (0, 0.56, 0.262), 0.0195, bone=deck)
    for i, z in enumerate((0.335, -0.255)):
        wheel(m, f"wheel{i}", (0, 0.076, z), 0.075, 0.0165, parent=deck, hub=CHROME, nuts=0)
    m.yaw = 54
    m.pose("a", body=dict(t=(0, 0.095, 0)), armL=(-72, 0, -20), armR=(-72, 0, 20))
    m.pose("b", body=dict(t=(0, 0.095, 0), r=(8, 0, 0)), armL=(-84, 0, -20), armR=(-84, 0, 20), legL=(52, 0, 0), head=(-10, 0, 0))
    m.traits["drives"] = 1
    return m


@toy
def bunny_traveller() -> Model:
    grey, pale, oil = coat("#8c8074", 0.026), coat("#e4dccc", 0.028), Mat("#c8961c", rough=0.3, fuzz=0, stuff="leather")
    b = upright("bunny-traveller", grey, under=None, top=oil, bottoms=oil, head_y=0.74, plump=1.06, shoulders=0.092, arm_r=(0.036, 0.024), leg_r=(0.05, 0.028), hand=grey, sleeve=oil, shod=oil, size=0.031, foot_size=0.038, claws=None)
    m, c = b.m, b.c
    bunny_head(b, grey, pale, ("open", "soft"), (0, 0.76, 0.03), ((0, 0.6, 0.0), 0.062, 0.05), big=0.98, ear_long=0.25, down=6)
    c.trim((0, 0.58, 0), 0.14, 0.0, 0.03)
    # An oilskin coat, buttoned up, with a hood at the back.
    coat_ = m.clay(k=0.02, detail=120, tris=3600, joint=0.014)
    coat_.limb("torso", (0, 0.6, 0), (0, 0.42, 0), 0.09, 0.118, oil)
    coat_.limb("torso", (0, 0.42, 0), (0, 0.24, 0), 0.118, 0.142, oil)
    hang = lambda p: 0.006 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 7 + 1) * np.clip((0.44 - p[:, 1]) * 6, 0, 1) + 0.004 * noise(p, 14, 3, 2, True)  # noqa: E731
    coat_.bumps.append(hang)
    coat_.cut(lambda p: p[:, 1] - 0.26, 0.004)
    coat_.cut(lambda p: np.minimum(d_limb(p, (0, 0.5, 0), (0, 0.42, 0), 0.1, 0.108), d_limb(p, (0, 0.42, 0), (0, 0.2, 0), 0.108, 0.14)) + hang(p), 0.003)
    hood = m.clay(k=0.02, detail=80, tris=1500, joint=0.01)
    hood.ring("body", (0, 0.645, -0.004), 0.068, 0.02, oil, rot=(10, 0, 0))
    hood.ball("body", (0, 0.61, -0.075), (0.066, 0.055, 0.035), oil)
    hood.weather(0.006, 18, 3, 2)
    for y in (0.34, 0.41, 0.48, 0.55):
        p, n = coat_.hit((0.012, y, 1), (0, 0, -1))
        m.solid("torso", BRASS, block((0.012, 0.0036, 0.003), 0.002).moved(p, facing(n)), ring(0.0075, 0.0018, 14, 6, "z").moved(p + n * 0.003, facing(n)))
    m.solid("torso", SEAM, rod([tuple(coat_.hit((0.0, y, 1), (0, 0, -1))[0] + vec((0, 0, 0.0004))) for y in np.linspace(0.275, 0.62, 9)], 0.0016, 4, 16))
    tail_ = m.bone("tail1", (0, 0.3, -0.13), "body")
    puff = m.clay(k=0.01, detail=40, tris=500, joint=0.01)
    puff.ball(tail_, (0, 0.33, -0.145), 0.034, wool("#e4dccc", 0.035))
    # A leather case with brass corners.
    case = m.bone("case", (0.155, 0.35, 0.03), "armL")
    hidey, dark = hidebound("#7c4c28", 0.42), hidebound("#4c2c16", 0.42)
    x, y0, z0 = 0.17, 0.215, 0.05
    m.solid(case, hidey, block((0.03, 0.078, 0.115), 0.01, 2).moved((x, y0, z0)))
    for z in (-0.06, 0.06):
        m.solid(case, dark, block((0.0315, 0.0795, 0.008), 0.004).moved((x, y0, z0 + z)))
        m.solid(case, BRASS, block((0.004, 0.009, 0.0105), 0.002).moved((x + 0.031, y0 + 0.03, z0 + z)))
    for sy in (-1, 1):
        for sz in (-1, 1):
            m.solid(case, BRASS, block((0.031, 0.013, 0.013), 0.006).moved((x, y0 + sy * 0.067, z0 + sz * 0.104)))
    m.solid(case, dark, rod([(x, y0 + 0.076, z0 - 0.032), (x - 0.004, y0 + 0.108, z0 - 0.022), (x - 0.004, y0 + 0.108, z0 + 0.022), (x, y0 + 0.076, z0 + 0.032)], 0.0058, 9, 18))
    label = Mat("#d8ccb0", rough=0.8, fuzz=0, stuff="paper")
    m.solid(case, label, block((0.001, 0.015, 0.024), 0.0008).moved((x + 0.0308, y0 - 0.02, z0 + 0.0), (8, 0, 0)))
    m.pose("a", armL=(0, 0, 0))
    m.pose("b", armR=(-20, 0, -122), legL=(-26, 0, 0), legR=(20, 0, 0), head=(-8, 0, 6), body=dict(t=(0, 0.02, 0)))
    return m


# --- in the air and on the water -----------------------------------------------------------------


@toy
def sailboat() -> Model:
    m = Model("sailboat", yaw=66)
    body = m.bone("body", (0, 0.1, 0))
    torso = m.bone("torso", (0, 0.1, 0), body)
    m.traits["bobs"] = 1
    teak = timber("#7c4c28", "z", 0.32)
    # Planks run from stem to stern, each one lapped over the next.
    n, rows = 40, 7
    z = np.linspace(-1, 1, n + 1)
    beam = np.interp(z, [-1, -0.8, -0.2, 0.4, 0.8, 1], [0.105, 0.14, 0.168, 0.15, 0.085, 0.004])
    keel = np.interp(z, [-1, -0.6, 0, 0.6, 1], [0.13, 0.085, 0.075, 0.1, 0.235])
    sheer = 0.265 + 0.055 * np.clip(z, 0, 1) ** 2 + 0.02 * np.clip(-z, 0, 1) ** 2
    long = 0.43 * z
    for k in range(rows):
        for s in (-1, 1):
            strips = []
            for t, out in ((k / rows, 0.0045), ((k + 1.1) / rows, 0.0)):
                a = min(t, 1.0)
                w = np.sin(a * np.pi / 2) ** 0.62
                strips.append(np.stack([s * (beam * w + out), keel + (sheer - keel) * a**1.35, long + 0.0 * z], axis=1))
            v = np.stack(strips, axis=1)
            nn = unit(np.cross(np.gradient(v, axis=0), (v[:, 1:] - v[:, :1]).repeat(2, axis=1)) * s * -1)
            if nn[n // 2, 0, 0] * s < 0:
                nn = -nn
            i = np.arange(n) * 2
            m.solid(torso, teak, Solid(v.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), np.concatenate([np.stack([i, i + 2, i + 1], 1), np.stack([i + 2, i + 3, i + 1], 1)])).toned(0.85 + 0.3 * ((k * 7) % 5) / 5))
            inner = v * vec((0.95, 1, 0.985)) + vec((0, 0.004, 0))
            m.solid(torso, timber("#a87c4c", "z", 0.5), Solid(inner.reshape(-1, 3).astype(F), -nn.reshape(-1, 3).astype(F), np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i + 2, i + 1, i + 3], 1)])))
    for s in (-1, 1):
        m.solid(torso, timber("#54301a", "z", 0.3), rod([(s * (b_ + 0.002), y, q) for b_, y, q in zip(beam[::4], sheer[::4], long[::4])], 0.0085, 8, 40))
    stern = [(math.copysign(1, x) * 0.105 * np.sin(min(1, abs(x)) * np.pi / 2) ** 0.62, 0.13 + (0.285 - 0.13) * abs(x) ** 1.35) for x in np.linspace(-1, 1, 21)]
    g = m.clay(k=0.003, detail=60, tris=600, joint=0.006)
    g.slab(torso, (0, 0, -0.428), np.asarray(stern, dtype=F), 0.008, teak, soft=0.003)
    m.solid(torso, timber("#54301a", "y", 0.4), rod([(0, 0.075, 0.0), (0, 0.105, 0.26), (0, 0.23, 0.42), (0, 0.345, 0.44)], 0.0105, 7, 18))
    floor = m.clay(k=0.004, detail=60, tris=500, joint=0.006)
    floor.ball(torso, (0, 0.165, -0.02), (0.14, 0.01, 0.36), boards("#a07848", "z"))
    for q in (-0.24, 0.2):
        m.solid(torso, timber("#8c5c34", "x", 0.5), block((0.142 if q < 0 else 0.13, 0.0065, 0.032), 0.003).moved((0, 0.232, q)))
    m.solid(torso, timber("#8c6038", "y", 0.36), rod([(0, 0.12, 0.06), (0, 1.0, 0.06)], [0.0135, 0.008], 10, 4))
    boom = m.bone("arm1", (0, 0.4, 0.06), torso)
    m.solid(boom, timber("#8c6038", "z", 0.36), rod([(0, 0.4, 0.05), (0, 0.405, -0.36)], 0.0085, 9, 2))

    def sail(bone: str, a: Vec, b: Vec, c_: Vec, belly: float, mat: Mat, bands: int) -> None:
        """Canvas between three corners, filled by the wind, with stitched seams."""
        k = 26
        a_, b_, d_ = vec(a), vec(b), vec(c_)
        u, w = np.meshgrid(np.linspace(0, 1, k + 1), np.linspace(0, 1, k + 1), indexing="ij")
        p = (a_ * (1 - u)[..., None] + b_ * u[..., None]) * (1 - w)[..., None] + (a_ * (1 - u)[..., None] + d_ * u[..., None]) * w[..., None]
        fill = belly * np.sin(u * np.pi) ** 0.8 * np.sin(np.clip(w * 0.86 + 0.07, 0, 1) * np.pi)
        p[..., 0] += fill + 0.0035 * np.sin(u * 40 + w * 9) * u * (1 - w)
        nn = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
        seam = np.exp(-(((u * bands) % 1 - 0.5) / 0.03) ** 2)
        tone = (1 - 0.22 * seam)[..., None] * np.ones(3)
        i, j = np.meshgrid(np.arange(k), np.arange(k), indexing="ij")
        q = (i * (k + 1) + j).ravel()
        m.solid(bone, mat, Solid(p.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), np.concatenate([np.stack([q, q + k + 1, q + 1], 1), np.stack([q + k + 1, q + k + 2, q + 1], 1)]), tone.reshape(-1, 3).astype(F)))

    canvas = Mat("#e0d4b8", rough=0.9, fuzz=0.3, stuff="leaf")
    sail(boom, (0, 0.96, 0.05), (0, 0.42, 0.048), (0, 0.42, -0.35), 0.075, canvas, 7)
    sail(torso, (0, 0.9, 0.07), (0, 0.38, 0.09), (0, 0.37, 0.415), 0.06, Mat("#a8482c", rough=0.9, fuzz=0.3, stuff="leaf"), 6)
    rope = Mat("#b09c70", rough=0.95, fuzz=0.3, stuff="knit")
    for line in ([(0, 0.93, 0.06), (0, 0.34, 0.44)], [(0, 0.93, 0.06), (0, 0.285, -0.43)], [(0.0, 0.8, 0.06), (0.16, 0.275, 0.04)], [(0.0, 0.8, 0.06), (-0.16, 0.275, 0.04)], [(0, 0.4, -0.3), (0.02, 0.26, -0.26)]):
        m.solid(torso, rope, rod(line, 0.0024, 5, 1))
    flag = m.clay(k=0.002, detail=40, tris=260, joint=0.004)
    flag.slab(torso, (0, 0.985, 0.05), np.array([(0, 0.022), (-0.09, 0.0), (0, -0.022)], dtype=F), 0.0032, fabric("#a8281c"), (0, -90, 0), soft=0.002)
    # A duck is the captain.
    white, bill = plume("#dcd6c8", 0.012), Mat("#d08c1c", rough=0.36, fuzz=0, stuff="leather")
    d = m.clay(k=0.03, detail=90, tris=2600, joint=0.014)
    d.exact = False
    captain = m.bone("head", (0, 0.36, 0.215), body)
    d.ball(torso, (0, 0.285, 0.19), (0.062, 0.06, 0.082), white, (-20, 0, 0))
    d.tube([torso, captain], [(0, 0.3, 0.23), (0, 0.36, 0.245), (0, 0.4, 0.24)], [0.045, 0.03, 0.03], white, 6)
    d.ball(captain, (0, 0.415, 0.245), (0.036, 0.036, 0.042), white, k=0.014)
    b = Build(m, d, vec((0, 0.415, 0.245)), np.eye(3, dtype=F))
    beak(b, 0.056, 0.016, 0.017, bill, y=-0.008, flat=0.75, open_=18)
    d.limb(torso, (0, 0.29, 0.12), (0, 0.315, 0.075), 0.035, 0.012, white)
    eyes(b, -0.004, 0.009, 0.0072, side=66, iris="#1c120c", white="#1c120c", lid=white, out=0.4, deep=0.5)
    for s, t in LR:
        w = m.bone(f"arm{t}", (s * 0.052, 0.315, 0.215), torso)
        d.ball(w, (s * 0.064, 0.288, 0.18), (0.014, 0.034, 0.062), white, (-24, s * -8, s * 8), k=0.008)
        u = np.linspace(0, 1, 6)
        starts = np.stack([vec((s * 0.07, 0.31 - 0.034 * q, 0.165 - 0.01 * q)) for q in u])
        feathers(m, w, starts, np.stack([vec((s * -0.05, 0.02 - 0.12 * q, -1)) for q in u]), 0.075 * (1 - 0.3 * u), 0.0085, [quill("#d4cec0")], np.tile(vec((s, 0.3, 0)), (6, 1)), seed=4)
    m.solid(captain, fabric("#1c2c4c"), lathe([(0.034, 0.0), (0.0355, 0.004), (0.034, 0.016), (0.041, 0.026), (0.036, 0.033), (0, 0.035)], 26, 40).moved((0, 0.436, 0.238), (-6, 0, 0)))
    m.solid(captain, Mat("#101014", rough=0.2, fuzz=0, stuff="leather"), sphere((0.028, 0.003, 0.018), 14).moved((0, 0.439, 0.272), (14, 0, 0)))
    m.solid(captain, GOLD, sphere((0.0055, 0.0055, 0.002), 8).moved((0, 0.452, 0.273)))
    # The sea it sits in.
    k, q = 24, 64
    r = np.linspace(0, 1, k + 1)
    a = np.linspace(0, 2 * np.pi, q + 1)
    x, zz = r[:, None] * np.sin(a) * 0.3, r[:, None] * np.cos(a) * 0.55
    flat = np.stack([x, 0 * x, zz], axis=2).reshape(-1, 3).astype(F)
    lift = 0.02 * noise(flat, 9, 4, 3).reshape(x.shape) + 0.01 * np.sin(zz * 26 + x * 9)
    edge = np.clip((1 - r[:, None]) / 0.6, 0, 1)
    p = np.stack([x, (0.1 + lift) * edge * (2 - edge), zz], axis=2)
    nn = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)) + vec((0, 1e-7, 0)))
    nn = np.where(nn[..., 1:2] < 0, -nn, nn)
    i, j = np.meshgrid(np.arange(k), np.arange(q), indexing="ij")
    f = (i * (q + 1) + j).ravel()
    m.solid("root", Mat("#2c5460", rough=0.05, metal=0.1, fuzz=0), Solid(p.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), np.concatenate([np.stack([f, f + q + 1, f + 1], 1), np.stack([f + q + 1, f + q + 2, f + 1], 1)])))
    g_ = np.random.default_rng(3)
    for _ in range(190):  # Foam where the bow cuts through.
        t = g_.random()
        side = g_.choice([-1, 1])
        at = vec((side * (0.02 + 0.2 * t**0.7) + g_.normal(0, 0.012), 0.112 + g_.normal(0, 0.004), 0.44 - 0.7 * t + g_.normal(0, 0.015)))
        s_ = g_.uniform(0.003, 0.0095) * (1.2 - 0.6 * t)
        m.solid("root", FROTH, sphere((s_ * 1.5, s_ * 0.7, s_ * 1.4), 5).moved(at))
    splash = m.bone("splash", (0, 0.1, 0))
    for _ in range(80):
        side = g_.choice([-1, 1])
        t = g_.random()
        s_ = g_.uniform(0.003, 0.0095)
        m.solid(splash, WATER if g_.random() < 0.7 else FROTH, sphere((s_, s_ * g_.uniform(1, 2), s_), 5).moved((side * (0.05 + 0.24 * t), 0.13 + 0.22 * math.sin(t * 2.6) * g_.random(), 0.46 - 0.5 * t)))
    m.only("b", splash)
    m.pose("a", body=(0, 0, 0))
    m.pose("b", body=(-12, 0, 5), armL=(0, 0, 100), head=(-10, 0, 0))
    return m


@toy
def helicopter() -> Model:
    m = Model("helicopter", yaw=50)
    teal, cream = paintwork("#14646c", 0.18), paintwork("#dcd4bc", 0.22)
    body = m.bone("body", (0, 0.45, 0))
    m.bone("torso", (0, 0.45, 0), body)
    m.traits["hovers"] = 1
    c = _shell(m, 0.05, 170, 7500)
    c.ball("torso", (0, 0.4, 0.1), (0.185, 0.18, 0.27), teal)
    c.box("torso", (0, 0.4, -0.02), (0.17, 0.155, 0.17), 0.08, teal)
    c.limb("torso", (0, 0.55, 0.05), (0, 0.55, -0.12), 0.085, 0.07, teal)
    c.limb("torso", (0, 0.46, -0.14), (0, 0.51, -0.66), 0.085, 0.026, teal, k=0.09)
    c.slab("torso", (0, 0, 0), np.array([(-0.6, 0.5), (-0.7, 0.72), (-0.75, 0.72), (-0.72, 0.52), (-0.75, 0.4), (-0.7, 0.4), (-0.63, 0.47)], dtype=F), 0.009, teal, (0, -90, 0), soft=0.006, k=0.012)
    c.box("torso", (0, 0.505, -0.56), (0.13, 0.0065, 0.034), 0.005, teal, k=0.01)
    c.patch(lambda p: p[:, 1] - 0.335 - 0.26 * np.clip(-0.1 - p[:, 2], 0, 1), cream, on="torso")
    shield = m.clay(k=0.01, detail=130, tris=3200, joint=0.01)
    shield._add([("torso", GLASS, lambda p: c.distance(p) - 0.0022)], None, vec((-0.22, 0.25, -0.12)), vec((0.22, 0.6, 0.4)))

    def glazed(p: np.ndarray) -> np.ndarray:  # A bubble at the front, split by a post, and a window in each door.
        nose_ = np.maximum(0.185 - p[:, 2] + 0.3 * (p[:, 1] - 0.4), np.maximum(0.375 - p[:, 1] - 0.12 * np.abs(p[:, 0]) / 0.18, p[:, 1] - 0.56))
        nose_ = np.maximum(nose_, 0.0055 - np.abs(p[:, 0]))
        door_ = np.maximum(np.maximum(np.abs(p[:, 2] - 0.075) - 0.072, np.abs(p[:, 1] - 0.45) - 0.056), 0.1 - np.abs(p[:, 0]))
        rear_ = np.maximum(np.maximum(np.abs(p[:, 2] + 0.085) - 0.05, np.abs(p[:, 1] - 0.455) - 0.045), 0.1 - np.abs(p[:, 0]))
        chin = np.maximum(np.maximum(0.25 - p[:, 2], np.abs(p[:, 1] - 0.305) - 0.034), np.abs(np.abs(p[:, 0]) - 0.075) - 0.045)
        return np.min([nose_, door_, rear_, chin], axis=0)

    shield.cut(lambda p: -glazed(p), 0.002)
    shield.cut(lambda p: c.distance(p) + 0.006, 0.001)
    for s in (-1, 1):
        _seam(m, [tuple(c.hit((s, y, z), (-s, 0, 0))[0] + vec((s * 0.0006, 0, 0))) for y, z in ((0.53, 0.155), (0.4, 0.165), (0.28, 0.15), (0.27, -0.005), (0.4, -0.008), (0.53, -0.008), (0.53, 0.155))])
        p, n = c.hit((s, 0.375, 0.02), (-s, 0, 0))
        m.solid("torso", CHROME, block((0.0045, 0.0045, 0.016), 0.003).moved(p + n * 0.003))
        m.solid("body", STEEL, rod([(s * 0.18, 0.062, -0.27), (s * 0.18, 0.055, -0.05), (s * 0.18, 0.055, 0.26), (s * 0.18, 0.085, 0.35), (s * 0.18, 0.115, 0.375)], 0.0105, 10, 24))
        for z in (-0.1, 0.17):
            m.solid("body", STEEL, rod([(s * 0.09, 0.27, z), (s * 0.15, 0.17, z), (s * 0.18, 0.057, z)], 0.0088, 9, 10))
        for i in range(5):
            m.solid("torso", SEAM, block((0.003, 0.0032, 0.03), 0.001).moved((s * 0.083, 0.545 + i * 0.0095, -0.06)))
        m.solid("torso", IRON, rod([(s * 0.05, 0.575, -0.12), (s * 0.085, 0.585, -0.17)], 0.0165, 12, 1))
    m.solid("torso", STEEL, cylinder(0.0135, 0.055, 0.003, 14).moved((0, 0.665, 0.02)))
    blades = m.bone("spinblades", (0, 0.72, 0.02), body)
    m.traits["spinblades"] = "y"
    m.solid(blades, STEEL, cylinder(0.034, 0.012, 0.004, 22).moved((0, 0.715, 0.02)), cylinder(0.018, 0.02, 0.004, 16).moved((0, 0.728, 0.02)))
    grey = Mat("#3c4044", rough=0.4, fuzz=0, stuff="metal")
    for a in (0, 120, 240):
        w = turn((0, a, 0))
        at = vec((0, 0.72, 0.02))
        m.solid(blades, STEEL, block((0.045, 0.006, 0.011), 0.003).moved(at + w @ vec((0.06, 0, 0)), w))
        m.solid(blades, grey, block((0.235, 0.0032, 0.0235), 0.002, 3).moved(at + w @ vec((0.33, 0.003, 0)), w @ turn((5, 0, 0))))
        m.solid(blades, Mat("#c8961c", rough=0.4, fuzz=0, stuff="metal"), block((0.018, 0.0036, 0.0238), 0.002).moved(at + w @ vec((0.55, 0.003, 0)), w @ turn((5, 0, 0))))
    back = m.bone("spinback", (0.03, 0.56, -0.68), body)
    m.traits["spinback"] = "x"
    m.solid(back, STEEL, cylinder(0.0145, 0.014, 0.003, 16, "x").moved((0.022, 0.56, -0.68)))
    for a in (0, 90, 180, 270):
        w = turn((a, 0, 0))
        m.solid(back, grey, block((0.002, 0.04, 0.0105), 0.001).moved(vec((0.03, 0.56, -0.68)) + w @ vec((0, 0.052, 0)), w @ turn((0, 14, 0))))
    m.solid("torso", RUBY, sphere(0.0085, 10).moved((0, 0.728, -0.725)))
    p, _ = c.hit((0, 0.31, 1), (0, 0, -1))
    _lamp(m, tuple(p), 0.021)
    for i, ch in enumerate((0.012, 0.007, 0.012, 0.004, 0.012)):
        for s in (-1, 1):
            m.solid("torso", cream, block((0.0012, 0.0105, ch * 0.5), 0.0008).moved((s * float(c.hit((1, 0.485, -0.33 - i * 0.026), (-1, 0, 0))[0][0] + 0.0008), 0.485, -0.33 - i * 0.026)))
    m.pose("b", body=(14, 0, 6))
    return m


@toy
def plane() -> Model:
    """A little aeroplane with a propeller."""
    m = Model("plane", yaw=54)
    white, red = paintwork("#dcd8cc", 0.2), paintwork("#a01c14", 0.2)
    body = m.bone("body", (0, 0.4, 0))
    m.bone("torso", (0, 0.4, 0), body)
    m.traits["hovers"] = 1
    c = _shell(m, 0.03, 200, 9000)
    c.exact = True
    c.tube("torso", [(0, 0.42, 0.42), (0, 0.42, 0.24), (0, 0.425, 0.0), (0, 0.45, -0.32), (0, 0.475, -0.6)], [0.105, 0.128, 0.14, 0.08, 0.026], white, 18)
    c.ball("torso", (0, 0.41, 0.4), (0.108, 0.108, 0.075), red, k=0.02)
    wing = np.array([(0.115, -0.68), (0.13, -0.3), (0.13, 0.3), (0.115, 0.68), (0.06, 0.71), (-0.06, 0.7), (-0.1, 0.6), (-0.11, 0.0), (-0.1, -0.6), (-0.06, -0.7), (0.06, -0.71)], dtype=F)

    def foil(p: np.ndarray, at: np.ndarray, shape: np.ndarray, thick: float, lift: float) -> np.ndarray:  # Rounded in front, and thin behind.
        q = p - at
        flat = d_outline(np.stack([q[:, 2], q[:, 0]], axis=1), shape)
        chord = np.clip((q[:, 2] + 0.12) / 0.25, 0, 1)
        half = thick * (0.16 + 1.25 * np.sqrt(np.clip(1 - chord, 0, 1)) * chord**0.7 * 1.5)
        e = np.stack([flat + 0.006, np.abs(q[:, 1] - lift * np.abs(q[:, 0])) - half], axis=1)
        return (np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(axis=1), 0) - 0.004) * 0.7

    c._add([("torso", white, lambda p: foil(p, vec((0, 0.345, 0.1)), wing, 0.016, 0.07))], 0.03, vec((-0.75, 0.3, -0.05)), vec((0.75, 0.45, 0.27)))
    stab = np.array([(0.05, -0.02), (0.02, 0.2), (-0.02, 0.24), (-0.055, 0.22), (-0.055, -0.22), (-0.02, -0.24), (0.02, -0.2)], dtype=F)
    c.slab("torso", (0, 0.485, -0.56), stab[:, ::-1], 0.007, red, (90, 0, 0), soft=0.005, k=0.015)
    c.slab("torso", (0, 0, 0), np.array([(-0.42, 0.47), (-0.56, 0.69), (-0.63, 0.7), (-0.65, 0.66), (-0.63, 0.45)], dtype=F), 0.008, red, (0, -90, 0), soft=0.006, k=0.02)
    c.patch(lambda p: 0.5 - np.abs(p[:, 0]), red)
    c.patch(lambda p: np.maximum(np.abs(p[:, 1] - 0.43 - 0.05 * np.clip(-p[:, 2], 0, 1)) - 0.0095, np.abs(p[:, 0]) - 0.16), red, on="torso")
    # An open cockpit with a windscreen, and somebody flying it.
    c.cut(lambda p: d_ball(p, (0, 0.575, -0.03), (0.078, 0.075, 0.1)), 0.008)
    rim_ = [tuple(c.hit((math.sin(a) * 0.076, 1, -0.03 + math.cos(a) * 0.098), (0, -1, 0))[0]) for a in np.linspace(0, 2 * math.pi, 25)]
    m.solid("torso", hidebound("#4c2c18"), rod(rim_, 0.0072, 8, 48))
    glass = m.clay(k=0.004, detail=60, tris=600, joint=0.006)
    glass.ball("torso", (0, 0.56, 0.02), (0.085, 0.085, 0.085), Mat("#94a8ac", rough=0.03, metal=0.3, fuzz=0))
    glass.cut(lambda p: d_ball(p, (0, 0.56, 0.02), (0.0815, 0.0815, 0.0815)), 0.001)
    glass.cut(lambda p: p[:, 2] - 0.06, 0.001)
    glass.cut(lambda p: 0.632 - p[:, 1], 0.001)
    _passenger(m, "torso", (0, 0.628, -0.035), 0, "fox", 1.18)
    m.solid("torso", hidebound("#5c3820"), sphere((0.052, 0.036, 0.052), 18).moved((0, 0.657, -0.045)))
    for s in (-1, 1):
        m.solid("torso", BRASS, ring(0.0155, 0.0036, 18, 7, "z").moved((s * 0.021, 0.672, 0.0), (-24, s * 18, 0)))
        m.solid("torso", GLASS, sphere((0.0145, 0.0145, 0.005), 12).moved((s * 0.021, 0.672, 0.0), (-24, s * 18, 0)))
    s_ = m.clay(k=0.01, detail=60, tris=800, joint=0.006)
    s_.ring("torso", (0, 0.588, -0.04), 0.038, 0.014, knitted("#c89c2c"), rot=(8, 0, 0))
    s_.tube("torso", [(0.02, 0.595, -0.075), (0.04, 0.62, -0.16), (0.02, 0.6, -0.24)], [0.013, 0.017, 0.016], knitted("#c89c2c"), 8)
    prop = m.bone("spinprop", (0, 0.42, 0.5), body)
    m.traits["spinprop"] = "z"
    m.solid(prop, CHROME, lathe([(0.034, -0.015), (0.034, 0.0), (0.028, 0.03), (0.013, 0.052), (0, 0.057)], 26, 40, "z").moved((0, 0.42, 0.485)))
    for s in (-1, 1):
        w = m.clay(k=0.004, detail=60, tris=500, joint=0.004)
        for i in range(8):
            t = (i + 0.6) / 8
            w.ball(prop, (0, 0.42 + s * 0.21 * t, 0.487), (0.0225 * math.sin(0.45 + t * 2.4) + 0.004, 0.022, 0.0052), timber("#7c4a24", "y", 0.24), (0, 0, 0) if t < 0.05 else (0, s * (44 - 30 * t), 0), k=0.01)
    for i in range(7):  # The cylinders of a radial engine show inside the cowling.
        a = i * 2 * math.pi / 7
        m.solid("torso", IRON, cylinder(0.016, 0.022, 0.003, 12).moved((math.sin(a) * 0.066, 0.41 + math.cos(a) * 0.066, 0.462), (0, 0, -math.degrees(a))))
    for s in (-1, 1):
        for z in (0.17, 0.05):
            m.solid(body, STEEL, rod([(s * 0.075, 0.335, z), (s * 0.15, 0.115, 0.13)], 0.0072, 8, 1))
        wheel(m, f"wheel{'L' if s > 0 else 'R'}", (s * 0.16, 0.085, 0.13), 0.066, 0.017, hub=red, nuts=0)
        _seam(m, [(s * 0.32, 0.353 + 0.07 * 0.32 + 0.0045, -0.005), (s * 0.32, 0.353 + 0.07 * 0.32 + 0.0045, -0.0), (s * 0.62, 0.353 + 0.07 * 0.62 + 0.004, 0.005)])
    m.solid(body, STEEL, rod([(0, 0.44, -0.56), (0, 0.385, -0.63)], 0.0052, 7, 1), cylinder(0.0165, 0.006, 0.003, 16, "x").moved((0, 0.38, -0.635)))
    puff = m.bone("smoke", (0, 0.42, -0.72), body)
    _puffs(m, puff, ((0, 0.46, -0.74, 0.045), (0.02, 0.45, -0.83, 0.06), (-0.02, 0.43, -0.94, 0.07)), STEAM, 1600)
    m.only("b", puff)
    m.pose("b", body=(-20, 0, 12))
    return m


@toy
def balloon() -> Model:
    m = Model("balloon", yaw=0)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.65, 0), body)
    m.traits["floats"] = 1
    # Silk in twenty-four gores, each one bulging between its tapes.
    seg, rows = 192, 40
    a = np.linspace(0, 2 * np.pi, seg + 1)
    prof = curve([(0.082, 0.345, 0), (0.135, 0.43, 0), (0.235, 0.57, 0), (0.292, 0.72, 0), (0.262, 0.87, 0), (0.15, 0.972, 0), (0.0, 1.002, 0)], rows)
    gore = np.abs(np.cos(a * 12))
    bulge = (gore**0.55 - 0.72) * 0.05
    rad = prof[:, :1] * (1 + bulge[None])
    p = np.stack([np.sin(a)[None] * rad, prof[:, 1:2] + 0 * rad, np.cos(a)[None] * rad], axis=2)
    nn = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
    if nn[rows // 2, 0, 2] < 0:
        nn = -nn
    nn[-1] = UP
    red, gold, blue, cream = (np.array(Mat(h).rgb) for h in ("#a82418", "#d09c20", "#1c4c84", "#dcd0b0"))
    which = np.floor((a / (2 * np.pi) * 24 + 0.5) % 24).astype(int)
    t = np.linspace(0, 1, rows + 1)
    base = np.array([red, gold, blue, gold])[which % 4]
    tone = np.tile(base[None], (rows + 1, 1, 1))
    band = (np.abs(t - 0.52) < 0.085)[:, None]
    flip = np.array([gold, red, gold, blue])[which % 4]
    tone = np.where(band[..., None], np.where((np.abs(t - 0.52) < 0.062)[:, None, None], cream * np.ones_like(tone), flip[None]), tone)
    seam = np.exp(-((gore / 0.09) ** 2))[None, :, None]
    tone = tone * (1 - 0.4 * seam)
    from sea import _grid_

    m.solid("torso", Mat("#ffffff", rough=0.55, fuzz=0.3, stuff="cloth"), Solid(p.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), _grid_(rows, seg), np.clip(tone, 0, 1).reshape(-1, 3).astype(F)))
    inside = p[:12] * vec((0.985, 1, 0.985))
    m.solid("torso", fabric("#7c2018"), Solid(inside.reshape(-1, 3).astype(F), -nn[:12].reshape(-1, 3).astype(F), _grid_(11, seg)[:, ::-1]))
    m.solid("torso", GOLD, ring(0.083, 0.006, 40, 8).moved((0, 0.343, 0)))
    # A basket, woven.
    cane, dark = Mat("#a87c44", rough=0.7, fuzz=0, stuff="wood", along="x"), Mat("#7c5428", rough=0.7, fuzz=0, stuff="wood")
    half, d = 0.095, 0.08
    loop = [(half, d), (half, -d), (-half, -d), (-half, d), (half, d)]
    for k in range(15):
        y = 0.018 + k * 0.0092
        pts = []
        for (x0, z0), (x1, z1) in zip(loop, loop[1:]):
            for q in range(9):
                u = q / 9
                x, z = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u
                n_ = unit(vec((abs(x) >= half - 1e-6 and x or 0, 0, abs(z) >= d - 1e-6 and z or 0)))
                pts.append(tuple(vec((x, y, z)) + n_ * 0.0036 * (1 if (q + k) % 2 else -1)))
        pts.append(pts[0])
        m.solid(body, cane, rod(pts, 0.0048, 5, 74, smooth=False).toned(0.8 + 0.3 * ((k * 5) % 7) / 7))
    for (x0, z0), (x1, z1) in zip(loop, loop[1:]):
        for q in range(0, 9):
            u = q / 9
            m.solid(body, dark, rod([(x0 + (x1 - x0) * u, 0.01, z0 + (z1 - z0) * u), (x0 + (x1 - x0) * u, 0.155, z0 + (z1 - z0) * u)], 0.0036, 5, 1))
    m.solid(body, hidebound("#4c2c18"), rod([(x, 0.158, z) for x, z in loop], 0.0105, 9, 4, smooth=False))
    m.solid(body, dark, block((half, 0.006, d), 0.003).moved((0, 0.012, 0)))
    rope = Mat("#b8a47c", rough=0.95, fuzz=0.3, stuff="knit")
    for s in (-1, 1):
        for z in (-1, 1):
            m.solid(body, rope, rod([(s * half * 0.98, 0.16, z * d * 0.98), (s * 0.06, 0.343, z * 0.056)], 0.0034, 6, 1))
            m.solid(body, STEEL, rod([(s * half * 0.98, 0.16, z * d * 0.98), (s * 0.036, 0.262, z * 0.03)], 0.0036, 6, 1))
        q = m.clay(k=0.008, detail=30, tris=220, joint=0.006)  # Sandbags.
        q.ball(body, (s * 0.106, 0.09, 0.03), (0.017, 0.026, 0.017), fabric("#a08c64"))
        q.limb(body, (s * 0.106, 0.11, 0.03), (s * 0.106, 0.125, 0.03), 0.008, 0.01, fabric("#a08c64"))
    m.solid(body, STEEL, ring(0.036, 0.0045, 24, 7).moved((0, 0.262, 0)), cylinder(0.02, 0.014, 0.004, 18).moved((0, 0.27, 0)))
    fire = m.bone("fire", (0, 0.28, 0), body)
    m.solid(fire, Mat("#ffb84c", rough=0.6, glow=0.95, fuzz=0), rod([(0, 0.28, 0), (0.003, 0.33, 0.002), (0, 0.4, 0)], [0.0125, 0.0175, 0.001], 12, 14))
    m.solid(fire, Mat("#5c8cf0", rough=0.6, glow=0.9, fuzz=0), rod([(0, 0.275, 0), (0, 0.305, 0)], [0.0165, 0.008], 10, 4))
    m.only("b", fire)
    # A mouse is along for the ride.
    pal = m.bone("head", (0, 0.17, 0.05), body)
    _passenger(m, pal, (0, 0.205, 0.062), 0, "mouse", 1.0)
    for s, t in LR:
        a_ = m.bone(f"arm{t}", (s * 0.028, 0.165, 0.07), body)
        g = m.clay(k=0.006, detail=30, tris=240, joint=0.004)
        g.limb(a_, (s * 0.028, 0.162, 0.066), (s * 0.034, 0.17, 0.09), 0.0085, 0.0062, coat("#84786c", 0.008))
        for i in (-1, 0, 1):
            m.solid(a_, PINK_NOSE, rod([(s * 0.034, 0.17, 0.092), (s * 0.034 + i * 0.004, 0.165, 0.1)], 0.0018, 5, 2))
    m.pose("b", armL=(-30, 0, 40), armR=(-30, 0, -40), head=(-8, 0, 0), torso=dict(s=(1.04, 1.04, 1.04)))
    return m
