"""Shepherds, bakers, firefighters and an astronaut."""
from kinds import *  # noqa: F403
from workshop import toy

BUTTON = horn("#4c3424", 0.4)


def _front(b: Build, x: float, y: float, bone: str = "torso", clay_: Clay | None = None) -> tuple[np.ndarray, np.ndarray]:
    return (clay_ or b.clothes).hit((x, y, 1), (0, 0, -1))


def _buttons(b: Build, x: float, ys: Sequence[float], r: float = 0.0055, mat: Mat = BUTTON) -> None:
    for y in ys:
        p, n = _front(b, x, y)
        b.m.solid("torso", mat, lathe([(r, -0.001), (r, 0.0016), (r * 0.82, 0.0024), (r * 0.6, 0.0014), (0, 0.0014)], 12, 40, "z").moved(p, facing(n)))


def _straw_hat(m: Model, ribbon: Mat, tilt: float = -9, wide: float = 0.178) -> None:
    """Plaited straw, sewn round and round in a coil."""
    shape = curve([(0.0, 0.088, 0), (0.05, 0.086, 0), (0.08, 0.068, 0), (0.0905, 0.02, 0), (0.094, 0.0, 0), (0.125, -0.006, 0), (wide * 0.9, -0.013, 0), (wide, -0.02, 0)], 88)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(shape, axis=0), axis=1))])
    lump = 0.0016 * np.abs(np.sin(far / 0.0095 * math.pi))
    top = [(float(x), float(y + q)) for (x, y, _), q in zip(shape, lump)]
    under = [(float(x), float(y - 0.004)) for x, y, _ in shape[::-6]]
    at, way = (0, 0.945, -0.008), turn((tilt, 0, 0))
    straw_ = Mat("#b49a64", rough=0.75, fuzz=0.3, stuff="cloth")
    m.solid("head", straw_, lathe(top[::-1], 36, 80).moved(at, way), lathe(under[::-1], 30, 80).moved(at, way))
    band = [(0.0925, 0.006), (0.0945, 0.008), (0.0925, 0.028), (0.0905, 0.029)]
    m.solid("head", ribbon, lathe(band, 40, 60).moved(at, way))
    for s in (-1, 1):  # A bow at the side.
        root = vec(at) + way @ vec((0.094, 0.018, -0.012))
        m.solid("head", ribbon, sphere((0.004, 0.0105, 0.017), 10).moved(root + vec((0.002, 0, s * 0.017)), (s * 24, 0, 0)))
        m.solid("head", ribbon, block((0.0014, 0.02, 0.006), 0.001).moved(root + vec((0.004, -0.02, s * 0.008)), (s * 12, 0, 8)))


def _crook(m: Model, bone: str, x: float, z: float, tall: float = 0.98, flip: bool = False) -> None:
    hazel = Mat("#6c4a2c", rough=0.6, fuzz=0, stuff="bark")
    path = [(x, 0.0, z), (x + 0.004, tall * 0.3, z), (x - 0.003, tall * 0.6, z), (x, tall * 0.86, z), (x + 0.02, tall * 0.965, z), (x + 0.066, tall, z), (x + 0.11, tall * 0.95, z), (x + 0.106, tall * 0.885, z), (x + 0.125, tall * 0.862, z)]
    if flip:
        path = [(2 * x - px, py, pz) for px, py, pz in path]
    m.solid(bone, hazel, rod(path, [0.0105, 0.01, 0.0095, 0.009, 0.0085, 0.0085, 0.008, 0.0075, 0.007], 10, 44))
    m.solid(bone, IRON, cylinder(0.0115, 0.02, 0.003, 12).moved((x, 0.02, z)))
    m.solid(bone, hidebound("#3c2818"), cylinder(0.0116, 0.028, 0.003, 14).moved((x - 0.001, tall * 0.78, z)))


BOX = ((-0.17, 0.43, -0.15), (0.17, 0.76, 0.15))


def _belt(b: Build, y: float, mat: Mat, buckle: Mat = BRASS, half: float = 0.0095) -> None:
    c = layer(b, mat, 0.0032, lambda p: np.abs(p[:, 1] - y) - half, (-0.15, y - 0.015, -0.13), (0.15, y + 0.015, 0.13), detail=120, tris=900)
    p, n = c.hit((0, y, 1), (0, 0, -1))
    f = facing(n)
    for at, half_ in (((0, half * 1.05, 0), (0.0145, 0.002, 0.002)), ((0, -half * 1.05, 0), (0.0145, 0.002, 0.002)), ((0.0135, 0, 0), (0.002, half * 1.05, 0.002)), ((-0.0135, 0, 0), (0.002, half * 1.05, 0.002)), ((0.004, 0, 0.001), (0.01, 0.0014, 0.0014))):
        b.m.solid("torso", buckle, block(half_, 0.001).moved(p + f @ vec(at), f))


def _bib(b: Build, mat: Mat, wide: float, straps: float, top: float = 0.632) -> Clay:
    """Dungarees: a bib in front, and straps that go over the shoulders and cross behind."""

    def cloth(p: np.ndarray) -> np.ndarray:
        waist = p[:, 1] - 0.522
        bib = np.maximum(np.maximum(np.abs(p[:, 0]) - wide - 0.12 * np.clip(0.58 - p[:, 1], 0, 1), p[:, 1] - top), -p[:, 2])
        lane = np.where(p[:, 2] > 0, np.abs(np.abs(p[:, 0]) - straps), np.abs(np.abs(p[:, 0]) - np.interp(p[:, 1], [0.52, 0.72], [0.012, straps])))
        return np.minimum(np.minimum(waist, bib), np.maximum(lane - 0.0105, 0.5 - p[:, 1]))

    c = layer(b, mat, 0.0036, cloth, *BOX, detail=150, tris=3600)
    for s in (-1, 1):
        p, n = c.hit((s * straps, top - 0.011, 1), (0, 0, -1))
        b.m.solid("torso", BRASS, lathe([(0.0066, 0), (0.0062, 0.003), (0, 0.0036)], 14, 40, "z").moved(p, facing(n)))
    p, n = c.hit((0, 0.582, 1), (0, 0, -1))  # A pocket.
    b.m.solid("torso", mat, block((0.028, 0.021, 0.0022), 0.0018).moved(p, facing(n)))
    return c


def _collar(b: Build, mat: Mat, y: float = 0.742) -> None:
    c = b.m.clay(k=0.006, detail=56, tris=700, joint=0.006)
    for s in (-1, 1):
        c.slab("torso", (s * 0.024, y - 0.004, 0.042), blob([(-0.02 * s, 0.014), (0.026 * s, 0.012), (0.02 * s, -0.022), (-0.012 * s, -0.012)], 14), 0.0022, mat, (-46, s * 24, 0), soft=0.0015)
    c.ring("torso", (0, y + 0.004, -0.004), 0.039, 0.0065, mat, rot=(8, 0, 0))


def _shepherd(name: str, look: tuple[str, str], speaks: str | None = "b", **more) -> Build:
    linen, moleskin, wool_ = fabric("#d4c8ac"), fabric("#5c4830"), Mat("#34506c", rough=0.95, fuzz=0.6, stuff="cloth")
    b = person(name, skin="#cc9470", hair="#4c3020", iris="#4c5c34", top=linen, sleeve=linen, legs=moleskin, shoes=hidebound("#4c3020"), style="curly", hat=0.945, look=look, speaks=speaks, **more)
    c = b.clothes
    c.patch(lambda p: p[:, 1] - 0.478, moleskin, on="torso")
    arms = lambda p: 0.036 - np.min([np.linalg.norm(p - vec((s * 0.137, 0.7, 0.0)), axis=1) for s in (-1, 1)], axis=0)  # noqa: E731

    def vest(p: np.ndarray) -> np.ndarray:  # Open at the neck, with points at the front.
        gap = np.maximum(np.abs(p[:, 0]) - 0.0022 - 0.42 * np.clip(p[:, 1] - 0.575, 0, 1), -p[:, 2])
        hem = 0.474 - 0.02 * np.clip(1 - np.abs(np.abs(p[:, 0]) - 0.026) / 0.026, 0, 1) * (p[:, 2] > 0) - p[:, 1]
        return np.maximum(np.maximum(np.maximum(-gap, hem), arms(p)), p[:, 1] - 0.752)

    w = layer(b, wool_, 0.0055, vest, *BOX, detail=150, tris=3200)
    for y in (0.505, 0.532, 0.559):
        p, n = w.hit((0.0125, y, 1), (0, 0, -1))
        b.m.solid("torso", BUTTON, lathe([(0.0055, -0.001), (0.0055, 0.0016), (0.0045, 0.0024), (0.0033, 0.0014), (0, 0.0014)], 12, 40, "z").moved(p, facing(n)))
    _collar(b, linen)
    _straw_hat(b.m, fabric("#3c5474"))
    c.patch(lambda p: p[:, 1] - 0.15 + 0.006 * np.sin(np.arctan2(p[:, 0] % 0.1 - 0.05, p[:, 2]) * 5), knitted("#8c8474"), on=("legL", "legR"))  # Thick socks.
    return b


@toy
def shepherd() -> Model:
    b = _shepherd("shepherd", ("open", "shut"), bend=(24, 74))
    m = b.m
    crook = m.bone("crook", (-0.2, 0.27, 0.16))
    grip = reach(b, "a", "R", (-0.24, 0.55, 0.13))
    x, _, z = grip.palm
    _crook(m, crook, float(x) - 0.004, float(z), flip=True)
    reach(b, "b", "R", (-0.24, 0.55, 0.13))
    reach(b, "a", "L", (0.2, 0.42, 0.06))
    reach(b, "b", "L", (0.2, 1.0, 0.05))
    m.pose("a", head=(4, 0, -7))
    m.pose("b", head=(-14, 0, 6), body=(-3, 0, 0))
    return m


@toy
def shepherd_shout() -> Model:
    b = _shepherd("shepherd-shout", ("wide", "open"), speaks="ab", bend=(74, 74), inward=12)
    for side, s in (("L", 1), ("R", -1)):  # Hands cupped round the mouth.
        reach(b, "a", side, (s * 0.062, 0.835, 0.135), twist=s * 24)
        reach(b, "b", side, (s * 0.28, 0.9 if s < 0 else 0.8, 0.12))
    b.m.pose("a", head=(-8, 0, 0))
    b.m.pose("b", head=(-10, 0, 8), legR=(-26, 0, 0))
    return b.m


@toy
def shepherd_scared() -> Model:
    b = _shepherd("shepherd-scared", ("worry", "wide"), bend=(74, 74), frown=True)
    m = b.m
    crook = m.bone("crook", (-0.2, 0.27, 0.16))
    grip = reach(b, "a", "R", (-0.24, 0.55, 0.13))
    x, _, z = grip.palm
    _crook(m, crook, float(x) - 0.004, float(z), flip=True)
    reach(b, "a", "L", (0.02, 0.72, 0.18))
    for side, s in (("L", 1), ("R", -1)):
        reach(b, "b", side, (s * 0.3, 0.86, 0.1))
    m.pose("a", body=(6, 0, 0))
    m.pose("b", crook=dict(r=(0, 0, 70), t=(-0.12, -0.24, 0.02)), head=(-6, 0, 0))
    return m


@toy
def shepherd_sorry() -> Model:
    b = _shepherd("shepherd-sorry", ("sad", "soft"), speaks=None, bend=(96, 96), inward=34)
    m = b.m
    _crook(m, m.bone("crook", (-0.27, 0.27, 0.02)), -0.27, 0.02, flip=True)
    lamb = m.bone("lamb", (0.0, 0.56, 0.17), "body")
    fleece_, face = wool("#e4dcc8", 0.022), coat("#d8ccb8", 0.006)
    c = m.clay(k=0.03, detail=90, tris=3200, joint=0.01)
    c.ball(lamb, (-0.01, 0.565, 0.165), (0.105, 0.058, 0.056), fleece_)
    c.ball(lamb, (0.05, 0.585, 0.165), (0.06, 0.055, 0.05), fleece_)
    c.weather(0.006, 34, 3, 2)
    h = m.clay(k=0.02, detail=80, tris=2400, joint=0.006)
    at = vec((0.115, 0.655, 0.185))
    w = Build(m, h, at, turn((14, 26, 0)))
    h.limb(lamb, (0.075, 0.6, 0.165), tuple(at), 0.036, 0.03, fleece_)
    h.ball(lamb, tuple(at), (0.034, 0.036, 0.04), face, (14, 26, 0))
    h.limb(lamb, tuple(w.on_head(0, -0.006, 0.02)), tuple(w.on_head(0, -0.016, 0.06)), 0.026, 0.017, face)
    h.ball(lamb, tuple(w.on_head(0, 0.026, -0.008)), (0.028, 0.02, 0.028), fleece_, k=0.012)
    for s in (-1, 1):
        root = w.on_head(s * 0.03, 0.014, -0.01)
        h.limb(lamb, tuple(root), tuple(w.on_head(s * 0.07, 0.0, -0.012)), 0.0115, 0.006, face, k=0.008)
        q, n = h.hit(w.on_head(s * 0.2, 0.004, 0.018), -(w.tilt @ vec((s, 0, 0))))
        m.solid(lamb, Mat("#1c140e", rough=0.05, fuzz=0), sphere(0.0072, 12).moved(q - n * 0.002))
        m.solid(lamb, GLINT, sphere(0.0013, 5).moved(q + n * 0.0044 + vec((0, 0.0024, 0))))
        for x in (-0.07, 0.035):
            leg_ = [(x + s * 0.012, 0.54, 0.185 + s * 0.012), (x + 0.012 + s * 0.012, 0.49, 0.205 + s * 0.012), (x + 0.006 + s * 0.012, 0.455, 0.19 + s * 0.012)]
            h.tube(lamb, leg_, [0.017, 0.011, 0.0095], face, 6, k=0.01)
            m.solid(lamb, HOOF, sphere((0.0105, 0.009, 0.012), 8).moved((x + 0.006 + s * 0.012, 0.449, 0.191 + s * 0.012)))
    q, n = h.hit(w.on_head(0, -0.012, 0.3), -(w.tilt @ vec((0, 0, 1))))
    m.solid(lamb, PINK_NOSE, sphere((0.0095, 0.006, 0.005), 9).moved(q, facing(n)))
    h.trim(tuple(w.on_head(0, 0, 0.05)), 0.04, 0.3, 0.03)
    m.comb(lamb, lambda p: p - vec((0, 0.56, 0.16)) + vec((-0.02, -0.03, 0)))
    m.only("b", lamb)
    for side, s in (("L", 1), ("R", -1)):
        reach(b, "a", side, (s * 0.02, 0.5, 0.155))
        reach(b, "b", side, (s * 0.02, 0.52, 0.25))
    m.pose("a", head=(20, 0, 0))
    m.pose("b", head=(10, 0, -8))
    return m


@toy
def baker() -> Model:
    white, print_ = fabric("#dcd8cc"), fabric("#a86c64")
    b = person("baker", skin="#d8a080", hair="#4c2c1c", iris="#4c3420", top=print_, legs=knitted("#c8bca8"), shoes=hidebound("#3c2018"), style="bun", long_coat=True, look=("open", "cross"), stout=1.12, bend=(50, 50), inward=16, speaks=None)
    m, c = b.m, b.clothes
    bib = lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 0.058, p[:, 1] - 0.655), -p[:, 2])  # noqa: E731
    lanes = lambda p: np.maximum(np.where(p[:, 2] > 0, np.abs(np.abs(p[:, 0]) - 0.05), np.abs(np.abs(p[:, 0]) - np.interp(p[:, 1], [0.52, 0.72], [0.01, 0.05]))) - 0.0085, 0.51 - p[:, 1])  # noqa: E731
    layer(b, white, 0.0038, lambda p: np.minimum(np.minimum(bib(p), lanes(p)), np.abs(p[:, 1] - 0.515) - 0.0085), *BOX, detail=140, tris=2600)
    skirt = [x for x in m.clays if x.lumps and x.lumps[0].pieces[0][1] is print_ and x is not c and x.lumps[0].pieces[0][0] == "torso"][0]
    layer(b, white, 0.0045, lambda p: np.maximum(np.maximum(np.abs(np.arctan2(p[:, 0], p[:, 2])) - 1.05, p[:, 1] - 0.522), 0.35 - p[:, 1]), (-0.17, 0.33, 0.0), (0.17, 0.53, 0.18), over=skirt, detail=120, tris=2000)
    _collar(b, white)
    # A tall hat, starched into pleats.
    band = [(0.0885, 0.0), (0.0905, 0.002), (0.092, 0.03), (0.0915, 0.045)]
    at, way = (0, 0.94, -0.006), turn((-7, 0, 0))
    m.solid("head", white, lathe(band, 44, 60).moved(at, way))
    seg, rows = 120, 22
    a = np.linspace(0, 2 * np.pi, seg + 1)
    prof = curve([(0.0905, 0.042, 0), (0.108, 0.075, 0), (0.127, 0.112, 0), (0.118, 0.142, 0), (0.07, 0.154, 0), (0.0, 0.15, 0)], rows)
    t = np.linspace(0, 1, rows + 1)
    fold = 0.0065 * np.cos(a * 22)[None] * np.interp(t, [0, 0.25, 0.7, 1], [1.0, 1.0, 0.6, 0.0])[:, None]
    droop = 0.012 * np.sin(a * 3 + 1)[None] * np.interp(t, [0, 0.3, 0.7, 1], [0, 0.5, 1, 0.4])[:, None]
    p = np.stack([np.sin(a)[None] * (prof[:, :1] + fold), prof[:, 1:2] + droop, np.cos(a)[None] * (prof[:, :1] + fold)], axis=2).astype(F)
    n = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
    if n[rows // 2, 0, 2] < 0:
        n = -n
    n[-1] = UP
    i, j = np.meshgrid(np.arange(rows), np.arange(seg), indexing="ij")
    q = (i * (seg + 1) + j).ravel()
    m.solid("head", white, Solid(p.reshape(-1, 3), n.reshape(-1, 3).astype(F), np.concatenate([np.stack([q, q + seg + 1, q + 1], 1), np.stack([q + seg + 1, q + seg + 2, q + 1], 1)])).moved(at, way))
    grip = reach(b, "a", "L", (0.22, 0.86, 0.12))
    pin = m.bone("pin", tuple(b.palms["L"]), "armL")
    beech = timber("#b88c58", "y", 0.55)
    axis = grip.turn @ turn((0, 0, -62))
    for solid_ in (cylinder(0.0225, 0.085, 0.006, 24), rod([(0, -0.13, 0), (0, 0.13, 0)], 0.0085, 10, 2), sphere((0.0125, 0.014, 0.0125), 10).moved((0, 0.132, 0)), sphere((0.0125, 0.014, 0.0125), 10).moved((0, -0.132, 0))):
        m.solid(pin, beech, solid_.moved((0, 0.108, 0)).moved(b.palms["L"], axis))
    reach(b, "a", "R", (-0.24, 0.5, -0.08))
    for side, s in (("L", 1), ("R", -1)):  # Hands on hips.
        reach(b, "b", side, (s * 0.13, 0.46, 0.05), twist=s * 60)
    m.pose("a", body=(8, 0, 0), legL=(-30, 0, 0), legR=(26, 0, 0), head=(-6, 0, 0))
    m.pose("b", head=(6, 0, 0))
    m.only("a", pin)
    return m


@toy
def farmer() -> Model:
    red, denim, felt = fabric("#8c2c20"), Mat("#34485c", rough=0.95, fuzz=0.2, stuff="cloth"), Mat("#3c4a30", rough=1, fuzz=0.8, stuff="fleece")
    b = person("farmer", skin="#c88c6c", hair="#8c8680", iris="#4c5c68", top=red, legs=denim, shoes=Mat("#34402c", rough=0.4, fuzz=0, stuff="leather"), style="short", hat=0.94, speaks=None, look=("soft", "cross"), stout=1.18, bend=(30, 66))
    m, c = b.m, b.clothes
    c.patch(lambda p: p[:, 1] - 0.505, denim, on="torso")
    _bib(b, denim, 0.05, 0.045)
    _collar(b, red)
    beard(b, "#a8a29a", 0.045)
    prof = [(0.0, 0.088), (0.03, 0.082), (0.062, 0.086), (0.08, 0.074), (0.0905, 0.012), (0.096, 0.0), (0.13, -0.005), (0.156, -0.002), (0.158, -0.006), (0.13, -0.0095), (0.094, -0.004)]
    at, way = (0, 0.938, -0.008), turn((-8, 0, 0))
    hat = lathe(prof[::-1], 48, 50)
    v = hat.v.copy()
    r = np.hypot(v[:, 0], v[:, 2])
    v[:, 1] += np.clip((r - 0.09) / 0.07, 0, 1) * (0.02 * (np.abs(v[:, 0]) / np.maximum(r, 1e-6)) ** 2 - 0.008) + 0.003 * np.sin(np.arctan2(v[:, 0], v[:, 2]) * 3)
    m.solid("head", felt, Solid(v, hat.n, hat.f).moved(at, way))
    m.solid("head", hidebound("#2c1c12"), lathe([(0.0925, 0.007), (0.094, 0.009), (0.0915, 0.024), (0.0895, 0.025)], 40, 60).moved(at, way))
    grip = reach(b, "a", "R", (-0.2, 0.52, 0.2))
    x, y, z = (float(q) for q in grip.palm)
    broom = m.bone("broom", (x, 0.3, z), "root")
    low, top = vec((x - 0.05, 0.12, z + 0.05)), vec((x + 0.045, 0.94, z - 0.045))
    m.solid(broom, timber("#a07c50"), rod([low, top], [0.0105, 0.0095], 10, 2))
    g = np.random.default_rng(4)
    d = unit(low - top)
    for i in range(110):  # Birch twigs, bound with wire.
        a, q = g.uniform(0, 6.283), math.sqrt(g.random())
        out = vec((math.sin(a), 0, math.cos(a))) * q
        m.solid(broom, Mat("#7c5c34", rough=0.85, fuzz=0, stuff="bark"), rod([low - d * 0.06 + out * 0.018, low + d * 0.02 + out * 0.028, low + d * g.uniform(0.09, 0.115) + out * 0.052], [0.0024, 0.002, 0.0008], 4, 3).toned(float(g.uniform(0.6, 1.4))))
    for k in (-0.045, -0.028):
        m.solid(broom, STEEL, ring(0.0205, 0.002, 20, 6).moved(low + d * -k * -1, facing(d) @ turn((90, 0, 0))))
    reach(b, "b", "R", (-0.2, 0.52, 0.2))
    reach(b, "a", "L", (0.21, 0.44, -0.04))
    reach(b, "b", "L", (0.24, 0.86, 0.2))
    m.pose("a", legL=(-16, 0, 0), legR=(14, 0, 0))
    m.pose("b", head=(-4, 24, 0))
    return m


def _scarf_tail(m: Model, mat: Mat, at: Vec, long: float = 0.2) -> None:
    tail = m.bone("tail2", at, "body")
    c = m.clay(k=0.01, detail=70, tris=1300, joint=0.006)
    x, y, z = at
    c.tube(tail, [at, (x + 0.004, y - long * 0.4, z + 0.03), (x + 0.012, y - long, z + 0.026)], [0.02, 0.03, 0.032], mat, 10)
    c.cut(lambda p: 0.0085 - np.abs((p - vec(at)) @ vec((0, 0.1, 1)) - 0.028 * np.clip((y - p[:, 1]) / (long * 0.4), 0, 1) + 0.0), 0.004)
    c.bumps.append(lambda p: 0.003 * np.sin(p[:, 0] * 190))
    g = np.random.default_rng(3)
    for i in range(15):
        q = vec((x + 0.012 + (i - 7) * 0.0042, y - long - 0.024, z + 0.03))
        m.solid(tail, mat, rod([q + vec((0, 0.01, 0)), q - vec((g.normal(0, 0.003), 0.026, g.normal(0, 0.004)))], [0.0021, 0.0011], 5, 2))


def _traveller(name: str, look: tuple[str, str], coated: bool = True, speaks: str | None = "b", **more) -> Build:
    red, linen, gold = Mat("#8c241c", rough=1, fuzz=0.7, stuff="cloth"), fabric("#d8d0bc"), knitted("#b8842c")
    b = person(name, skin="#cc9470", hair="#4c3020", iris="#4c3824", top=red if coated else linen, legs=fabric("#34383c"), shoes=hidebound("#3c2418"), style="short", long_coat=coated, look=look, speaks=speaks, **more)
    m, c = b.m, b.clothes
    if coated:
        c.patch(lambda p: np.maximum(np.abs(p[:, 0] - 0.012) - 0.0022, -p[:, 2]), fabric("#4c1410"), on="torso")
        _buttons(b, 0.026, (0.42, 0.48, 0.54, 0.6, 0.66), 0.0085, BRASS)
        _buttons(b, -0.03, (0.48, 0.54, 0.6, 0.66), 0.0085, BRASS)
        for s in (-1, 1):  # Pocket flaps.
            p, n = _front(b, s * 0.068, 0.455)
            m.solid("torso", red, block((0.027, 0.0095, 0.0028), 0.002).moved(p, facing(n) @ turn((0, 0, s * -5))))
    else:
        c.patch(lambda p: p[:, 1] - 0.482, fabric("#34383c"), on="torso")
        _belt(b, 0.482, hidebound("#2c1a10"))
        c.patch(lambda p: np.maximum(np.abs(p[:, 0]) - 0.0022, -p[:, 2]), fabric("#b4ac98"), on="torso")
        _buttons(b, 0.0, (0.53, 0.575, 0.62, 0.665), 0.0045, IVORY)
        _collar(b, linen)
    s_ = m.clay(k=0.014, detail=90, tris=2200, joint=0.02)
    s_.ring("body", (0, 0.752, 0.002), 0.056, 0.0215, gold, rot=(9, 0, 4))
    s_.ring("body", (0, 0.728, 0.006), 0.062, 0.02, gold, rot=(5, 0, -6))
    s_.ball("body", (0.036, 0.722, 0.066), (0.024, 0.022, 0.018), gold)
    s_.bumps.append(lambda p: 0.003 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 46))
    _scarf_tail(m, gold, (0.042, 0.71, 0.07))
    beard(b, "#4c3020", 0.014, full=False)
    return b


@toy
def traveller() -> Model:
    b = _traveller("traveller", ("open", "open"))
    m = b.m
    reach(b, "a", "L", (0.2, 0.46, 0.14))
    reach(b, "a", "R", (-0.2, 0.46, -0.12))
    reach(b, "b", "L", (0.26, 0.95, 0.08))
    reach(b, "b", "R", (-0.2, 0.46, -0.08))
    m.pose("a", legL=(22, 0, 0), legR=(-22, 0, 0))
    m.pose("b", legL=(-18, 0, 0), legR=(18, 0, 0), head=(-6, 0, -6))
    m.traits["walks"] = 1
    return m


@toy
def traveller_cold() -> Model:
    b = _traveller("traveller-cold", ("worry", "shut"), speaks=None, bend=(112, 112), inward=52, frown=True)
    m = b.m
    for side, s in (("L", 1), ("R", -1)):  # Hugging himself.
        reach(b, "a", side, (s * -0.03, 0.6 + 0.02 * s, 0.17))
        reach(b, "b", side, (s * -0.02, 0.63 + 0.02 * s, 0.17))
    m.pose("a", head=(10, 0, 0), body=(4, 0, -3))
    m.pose("b", head=(18, -14, 0), body=(8, 0, -10), tail2=(-50, 0, 70))
    m.traits["shivers"] = 1
    return m


@toy
def traveller_warm() -> Model:
    b = _traveller("traveller-warm", ("soft", "open"), coated=False, bend=(80, 40))
    m = b.m
    red, inner = Mat("#8c241c", rough=1, fuzz=0.7, stuff="cloth"), fabric("#3c2420")
    worn = m.bone("coat", (0, 0.5, 0), "body")
    gap = lambda p: np.maximum(np.abs(p[:, 0]) - 0.022 - 0.24 * np.abs(p[:, 1] - 0.6), -p[:, 2])  # noqa: E731
    layer(b, red, 0.011, lambda p: np.maximum(-gap(p), np.maximum(p[:, 1] - 0.752, 0.5 - p[:, 1])), (-0.18, 0.49, -0.15), (0.18, 0.76, 0.15), bone=worn, detail=140, tris=2600, soft=0.004)
    skirt = m.clay(k=0.02, detail=120, tris=2800, joint=0.012)
    skirt.limb(worn, (0, 0.55, 0), (0, 0.42, 0), 0.116, 0.128, red)
    skirt.limb(worn, (0, 0.42, 0), (0, 0.3, 0), 0.128, 0.146, red)
    hang = lambda p: 0.0075 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 8 + 1) * np.clip((0.5 - p[:, 1]) * 7, 0, 1) + 0.005 * noise(p * vec((1, 0.45, 1)), 15, 5, 2, True)  # noqa: E731
    skirt.exact = False
    skirt.bumps.append(hang)
    skirt.cut(lambda p: p[:, 1] - 0.325, 0.004)
    skirt.cut(lambda p: 0.52 - p[:, 1], 0.004)
    lining = lambda p: np.minimum(d_limb(p, (0, 0.55, 0), (0, 0.42, 0), 0.116, 0.128), d_limb(p, (0, 0.42, 0), (0, 0.27, 0), 0.128, 0.15)) + hang(p)  # noqa: E731
    skirt.cut(lambda p: lining(p) + 0.0095, 0.003)
    skirt.cut(gap, 0.006)
    skirt.patch(lambda p: lining(p) + 0.005, inner)
    for s, t in LR:
        sl = m.bone(f"cuff{t}", (s * 0.112, 0.7, 0), f"arm{t}")
        elbow = vec((s * 0.157, 0.57, -0.006))
        way = turn((0, 0, s * 2)) @ turn((-(80 if s > 0 else 40), 0, 0))
        sleeve = m.clay(k=0.02, detail=70, tris=1300, joint=0.01)
        sleeve.limb(sl, (s * 0.112, 0.7, 0), tuple(elbow), 0.048, 0.041, red)
        sleeve.limb(sl, tuple(elbow), tuple(elbow + way @ vec((0, -0.105, 0))), 0.041, 0.037, red)
        sleeve.bumps.append(lambda p: 0.0055 * noise(p * vec((1, 0.7, 1)), 21, 8, 2, True))
        m.only("a", sl)
    m.only("a", worn)
    grip = reach(b, "b", "L", (0.2, 0.62, 0.17))
    held = m.bone("held", tuple(b.palms["L"]), "armL")
    drape = m.clay(k=0.014, detail=90, tris=2600, joint=0.01)
    px, py, pz = (float(v) for v in grip.palm)
    for i in range(9):  # Folded over his arm.
        u = i / 8 - 0.5
        a_, z_ = vec((px + 0.004, py + 0.012, pz - 0.05 + u * 0.12)), vec((px + 0.035 + 0.012 * (i % 2), py - 0.27 + 0.03 * math.sin(i * 2.2), pz - 0.05 + u * 0.17))
        drape.limb(held, tuple(grip(a_)), tuple(grip(z_)), 0.017, 0.021, red if i % 4 != 2 else inner, k=0.012)
        drape.limb(held, tuple(grip(a_)), tuple(grip(a_ + vec((-0.045, -0.15, 0)))), 0.017, 0.02, red, k=0.012)
    m.only("b", held)
    reach(b, "a", "R", (-0.12, 0.95, 0.16))
    reach(b, "a", "L", (0.2, 0.5, 0.12))
    reach(b, "b", "R", (-0.3, 0.8, 0.12))
    m.pose("a", head=(4, 0, 4))
    m.pose("b", head=(-8, 0, 6))
    return m


# --- gardeners -----------------------------------------------------------------------------------


def _gardener(name: str, look: tuple[str, str], **more) -> Build:
    denim, linen, rubber = Mat("#4c5c38", rough=0.95, fuzz=0.25, stuff="cloth"), fabric("#dcd4c0"), Mat("#8c1c18", rough=0.22, fuzz=0, stuff="leather")
    b = person(name, skin="#a8714c", hair="#1c1412", iris="#2c1a10", top=linen, legs=denim, shoes=rubber, style="plaits", look=look, **more)
    m, c = b.m, b.clothes
    c.patch(lambda p: p[:, 1] - 0.505, denim, on="torso")
    _bib(b, denim, 0.046, 0.04)
    _collar(b, linen)
    for s, t in LR:  # Rubber boots, a little too wide at the top.
        boot = m.clay(k=0.01, detail=64, tris=1200, joint=0.008)
        boot.limb(f"leg{t}", (s * 0.056, 0.19, 0.002), (s * 0.056, 0.075, -0.008), 0.0535, 0.043, rubber)
        boot.cut(lambda p: 0.2 - p[:, 1], 0.002)
        boot.cut(lambda p, s=s: np.where(p[:, 1] > 0.15, np.hypot(p[:, 0] - s * 0.056, p[:, 2]) - 0.047, 1.0), 0.002)
        m.solid(f"leg{t}", rubber, ring(0.0525, 0.0032, 26, 8).moved((s * 0.056, 0.198, 0.002)))
    return b


@toy
def gardener() -> Model:
    b = _gardener("gardener", ("open", "wide"), bend=(62, 62), inward=8)
    m = b.m
    tin = steel("#8c9494", 0.42)
    grip = reach(b, "a", "L", (0.24, 0.56, 0.24))
    palm = grip.palm
    can = m.bone("can", tuple(b.palms["L"]), "armL")

    def put(solid_: Solid) -> Solid:
        return solid_.moved((0, 0, 0)).moved(grip((0, 0, 0)), grip.turn)

    x, y, z = (float(v) for v in palm)
    cy = y - 0.135
    body_ = lathe([(0, -0.062), (0.057, -0.062), (0.06, -0.058), (0.0605, -0.05), (0.058, -0.046), (0.058, 0.045), (0.0605, 0.049), (0.0605, 0.055), (0.058, 0.058), (0.054, 0.056), (0.054, -0.05), (0, -0.05)][::-1], 32, 40)
    m.solid(can, tin, put(body_.moved((x, cy, z))))
    handle = [(x, cy + 0.05, z - 0.058), (x, cy + 0.115, z - 0.05), (x, y - 0.004, z), (x, cy + 0.12, z + 0.04), (x, cy + 0.055, z + 0.057)]
    m.solid(can, tin, put(rod(handle, 0.0058, 9, 26)))
    spout = [(x + 0.02, cy - 0.035, z + 0.05), (x + 0.045, cy + 0.02, z + 0.105), (x + 0.075, cy + 0.075, z + 0.16)]
    m.solid(can, tin, put(rod(spout, [0.0165, 0.012, 0.0095], 12, 10)))
    m.solid(can, tin, put(rod([(x + 0.005, cy + 0.045, z + 0.057), (x + 0.056, cy + 0.045, z + 0.128)], 0.003, 6, 2)))
    end, way = vec(spout[2]), unit(vec(spout[2]) - vec(spout[1]))
    m.solid(can, BRASS, put(lathe([(0.009, -0.012), (0.028, 0.012), (0.029, 0.017), (0, 0.021)], 24, 40, "z").moved(end, facing(way))))
    m.solid(can, tin, put(ring(0.0605, 0.002, 30, 6).moved((x, cy - 0.02, z))), put(ring(0.0605, 0.002, 30, 6).moved((x, cy + 0.02, z))))
    reach(b, "b", "L", (0.24, 0.6, 0.25))
    m.pose("b", can=(34, 0, -14))
    pour = m.bone("pour", (x + 0.08, cy + 0.06, z + 0.17), "root")
    g = np.random.default_rng(3)
    for i in range(26):  # Fine streams from the rose, breaking into drops.
        a, q = i * 2.4, 0.02 * math.sqrt((i + 0.5) / 26)
        s0 = vec((x + 0.095 + math.sin(a) * q, cy + 0.075 + math.cos(a) * q, z + 0.215))
        out = vec((0.05 + math.sin(a) * q * 2.4, 0, 0.085 + math.cos(a) * q * 1.6)) * g.uniform(0.85, 1.15)
        line = [s0, s0 + out * 0.4 - vec((0, 0.035, 0)), s0 + out * 0.8 - vec((0, 0.15, 0)), vec((s0[0] + out[0] * 1.15, 0.012, s0[2] + out[2] * 1.15))]
        pts = curve([tuple(p) for p in line], 15)
        cut_ = g.integers(6, 10)
        m.solid(pour, WATER, rod([tuple(p) for p in pts[:cut_]], [0.0024, 0.0019], 5, 6))
        for p in pts[cut_ + 1:]:
            m.solid(pour, WATER, sphere((0.0026, 0.0055, 0.0026), 5).moved(p + g.normal(0, 1, 3) * vec((0.003, 0.014, 0.003))))
    m.only("b", pour)
    reach(b, "a", "R", (-0.08, 0.5, 0.19))
    reach(b, "b", "R", (-0.06, 0.58, 0.2))
    m.pose("b", head=(8, 0, -5))
    return m


@toy
def gardener_seeds() -> Model:
    b = _gardener("gardener-seeds", ("soft", "open"), bend=(88, 88), inward=26)
    m = b.m
    husk, stripe = Mat("#2c2420", rough=0.5, fuzz=0, stuff="leather"), Mat("#d0c4a8", rough=0.55, fuzz=0, stuff="leather")
    for side, s in (("L", 1), ("R", -1)):
        reach(b, "a", side, (s * 0.022, 0.6, 0.22), twist=s * -60)
        reach(b, "b", side, (s * 0.26, 1.0, 0.08))
    heap, air = m.bone("heap", (0, 0.62, 0.22), "body"), m.bone("spinseeds", (0, 0.98, 0.05), "body")

    def seed_(bone: str, at: Vec, rot: Vec, q: float) -> None:
        shell_ = lathe([(0, -0.009), (0.0036, -0.007), (0.0052, -0.001), (0.0042, 0.005), (0, 0.0115)], 9, 60)
        m.solid(bone, husk, shell_.moved(at, rot, (q, q, q * 0.55)))
        f = turn(rot)
        for x in (-0.0022, 0.0022):
            m.solid(bone, stripe, rod([vec(at) + f @ vec((x * 0.6, -0.006, 0.0026)) * q, vec(at) + f @ vec((x, 0.0, 0.0029)) * q, vec(at) + f @ vec((x * 0.3, 0.008, 0.0018)) * q], [0.0003, 0.0008, 0.0002], 4, 4))

    for i in range(34):
        r, a = 0.0072 * math.sqrt(i), i * 2.4
        seed_(heap, (math.sin(a) * r * 1.4, 0.633 - r * 0.3 + 0.004 * (i % 3), 0.222 + math.cos(a) * r), (78 + (i * 17) % 30, i * 40, 0), 1.25)
    for i in range(26):
        a, r = i * 2.4, 0.2 + 0.05 * (i % 3)
        seed_(air, (math.sin(a) * r, 0.92 + 0.045 * (i % 6), math.cos(a) * r * 0.7), (i * 50, i * 30, 0), 1.7)
    m.only("a", heap)
    m.only("b", air)
    m.traits["spinseeds"] = "y"
    m.pose("a", head=(14, 0, 0))
    m.pose("b", head=(-10, 0, 6))
    return m


# --- firefighters --------------------------------------------------------------------------------

TAN, LIME, SILVER = Mat("#a8803c", rough=0.95, fuzz=0.15, stuff="cloth"), Mat("#b8c430", rough=0.6, glow=0.06, fuzz=0, stuff="cloth"), Mat("#c8ccd0", rough=0.3, metal=0.35, fuzz=0, stuff="cloth")
GLOVE = hidebound("#4c3c2c", 0.7)


def _firefighter(name: str, look: tuple[str, str], *, helmet: bool = True, hair: str = "#3c2418", skin: str = "#d0966f", style: str = "bun", suit: Mat = TAN, **more) -> Build:
    b = person(name, skin=skin, hair=hair, top=suit, legs=suit, shoes=Mat("#1c1a1a", rough=0.45, fuzz=0, stuff="leather"), hands=GLOVE, style=style, long_coat=True, hat=0.955 if helmet else None, look=look, stout=1.12, bulk=1.2, **more)
    m, c = b.m, b.clothes

    def tape(d: Callable[[np.ndarray], np.ndarray], bone: str, over: Clay, low: Vec, high: Vec) -> None:  # Silver between two lines of lime.
        layer(b, LIME, 0.0018, lambda p: np.abs(d(p)) - 0.0145, low, high, bone=bone, over=over, detail=80, tris=420, soft=0.0005)
        layer(b, SILVER, 0.0028, lambda p: np.abs(d(p)) - 0.0068, low, high, bone=bone, over=over, detail=80, tris=300, soft=0.0005)

    tape(lambda p: p[:, 1] - 0.565, "torso", c, (-0.18, 0.54, -0.16), (0.18, 0.59, 0.16))
    skirt = [x for x in m.clays if x.lumps and x.lumps[0].pieces[0][:2] == ("torso", suit) and x is not c][0]
    tape(lambda p: p[:, 1] - 0.372, "torso", skirt, (-0.2, 0.35, -0.2), (0.2, 0.395, 0.2))
    for s, t in LR:
        tape(lambda p: p[:, 1] - 0.165, f"leg{t}", c, (min(0, s * 0.13), 0.145, -0.08), (max(0, s * 0.13), 0.185, 0.08))
        palm = b.palms[t]
        elbow = vec((s * (0.112 * 1.12 + 0.045), 0.57, -0.006))
        d = unit(palm - elbow)
        for sleeve in [x for x in m.clays if x.lumps and x.lumps[0].pieces[0][:2] == (f"arm{t}", suit)]:
            mid = elbow + d * 0.075
            tape(lambda p, d=d, elbow=elbow: (p - elbow) @ d - 0.075, f"arm{t}", sleeve, tuple(mid - 0.055), tuple(mid + 0.055))
    c.patch(lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 0.0125, p[:, 1] - 0.7), -p[:, 2]), Mat("#8c6a30", rough=0.95, fuzz=0.15, stuff="cloth"), on="torso")
    for y in (0.44, 0.5, 0.62, 0.67):  # Snap hooks.
        p, n = _front(b, 0, y)
        m.solid("torso", STEEL, block((0.0165, 0.0032, 0.003), 0.0015).moved(p, facing(n)), ring(0.006, 0.0016, 14, 6, "z").moved(p + n * 0.002 + vec((0.012, 0, 0)), facing(n)))
    for s in (-1, 1):
        p, n = _front(b, s * 0.074, 0.45)
        m.solid("torso", suit, block((0.033, 0.034, 0.007), 0.005).moved(p, facing(n)))
        m.solid("torso", LIME, block((0.034, 0.005, 0.0074), 0.003).moved(p + vec((0, 0.027, 0.0006)), facing(n)))
    n_ = m.clay(k=0.01, detail=60, tris=900, joint=0.01)
    n_.ring("body", (0, 0.752, -0.002), 0.048, 0.0165, suit, rot=(8, 0, 0))
    n_.patch(lambda p: 0.758 - p[:, 1], Mat("#2c2420", rough=0.95, fuzz=0.5, stuff="cloth"))
    if helmet:
        fire_helmet(m, "head", (0, 0.928, -0.006))
        for s in (-1, 1):
            m.solid("head", hidebound("#1c1816"), rod([(s * 0.09, 0.91, 0.01), (s * 0.078, 0.85, 0.028), (s * 0.05, 0.802, 0.05), (0, 0.786, 0.058)], 0.0036, 6, 14))
    return b


@toy
def firefighter_slide() -> Model:
    """Sliding down a pole. The pole is a model of its own, called "fire-pole", so that it stays where it is."""
    b = _firefighter("firefighter-slide", ("open", "open"), helmet=False, bend=(66, 66), inward=10, hair="#2c1a12", skin="#a8714c")
    m = b.m
    # The pole stands at (-0.19, 0.26). The body is lifted and leans, so the hands have to allow for that.
    t, r = vec((0.0, 0.14, 0.04)), turn((0, 0, 10))
    at = vec(m.bones["body"].at)
    inside = lambda p: r.T @ (vec(p) - at - t) + at  # noqa: E731
    reach(b, "a", "R", inside((-0.19, 0.98, 0.26)))
    reach(b, "a", "L", inside((-0.17, 0.82, 0.26)))
    reach(b, "b", "R", inside((-0.19, 0.94, 0.26)))
    reach(b, "b", "L", (0.3, 1.0, 0.1))
    m.pose("a", body=dict(t=tuple(t), r=(0, 0, 10)), legL=(-58, 0, -24), legR=(-40, 0, -14), head=(0, 0, -6))
    m.pose("b", body=dict(t=tuple(t), r=(0, 0, 10)), legL=(-58, 0, -24), legR=(-40, 0, -14), head=(-4, 0, 0))
    return m


@toy
def firefighter_climb() -> Model:
    b = _firefighter("firefighter-climb", ("open", "open"), hair="#3c2418", style="short", bend=(58, 58))
    m = b.m
    beard(b, "#3c2418", 0.02)
    ladder = m.bone("ladder", (0, 0.5, 0.2), "root")
    alloy = steel("#a8adb0", 0.34)
    lean = lambda y: 0.235 - (y - 0.1) * 0.12  # noqa: E731
    for s in (-1, 1):
        a, e = vec((s * 0.15, 0.0, lean(0.0))), vec((s * 0.15, 1.12, lean(1.12)))
        m.solid(ladder, alloy, block((0.009, 0.562, 0.018), 0.003).moved((a + e) / 2, (-math.degrees(math.atan(0.12)), 0, 0)))
        m.solid(ladder, RUBBER, block((0.012, 0.014, 0.022), 0.004).moved(a + vec((0, 0.012, 0))))
    for i in range(9):
        y = 0.08 + i * 0.125
        m.solid(ladder, alloy, cylinder(0.0085, 0.146, 0.002, 12, "x").moved((0, y, lean(y))))
    lift = vec((0, 0.17, 0.0))
    for side, s in (("L", 1), ("R", -1)):
        reach(b, "a", side, vec((s * 0.13, 0.955 if s > 0 else 0.83, lean(0.9))) - lift)
    reach(b, "b", "L", (0.3, 1.02, 0.02))
    reach(b, "b", "R", vec((-0.13, 0.955, lean(0.95))) - lift - vec((0, 0.04, 0)))
    m.pose("a", body=dict(t=tuple(lift)), legL=(-36, 0, 0), legR=(-14, 0, 0))
    m.pose("b", body=dict(t=(0, 0.21, 0.0)), legL=(-16, 0, 0), legR=(-34, 0, 0), head=(-6, -34, 0))
    m.pose("a", head=(0, -20, 0))
    m.yaw = 56  # Seen from the side, or the ladder would hide them.
    return m


@toy
def firefighter_hose() -> Model:
    b = _firefighter("firefighter-hose", ("open", "open"), style="plaits", hair="#5c3820", bend=(70, 84), inward=14)
    m = b.m
    canvas = Mat("#8c7c5c", rough=0.95, fuzz=0.2, stuff="cloth")
    left, right = vec((0.235, 0.535, 0.24)), vec((0.02, 0.5, 0.2))
    hose = m.bone("hose", (0.1, 0.5, 0.2), "body")
    path = [(-0.5, 0.034, -0.16), (-0.36, 0.034, 0.05), (-0.2, 0.09, 0.14), (-0.12, 0.33, 0.17), tuple(right), tuple(left), (0.3, 0.55, 0.25)]
    m.solid(hose, canvas, rod(path, 0.0265, 14, 46))
    way = unit(vec((0.16, 0.045, 0.025)))
    f = facing(way)
    tip = vec((0.3, 0.55, 0.25))
    m.solid(hose, BRASS, lathe([(0, 0.135), (0.0135, 0.135), (0.0165, 0.13), (0.0165, 0.118), (0.0145, 0.112), (0.0225, 0.04), (0.0305, 0.034), (0.0305, 0.018), (0.028, 0.014), (0.028, -0.01), (0, -0.01)], 26, 40, "z").moved(tip, f))
    for k in range(4):
        a = k * math.pi / 2
        m.solid(hose, BRASS, cylinder(0.005, 0.0065, 0.002, 8).moved(tip + f @ vec((math.sin(a) * 0.033, math.cos(a) * 0.033, 0.026)), f @ turn((0, 0, -math.degrees(a)))))
    spray = m.bone("spray", tuple(tip + way * 0.13), "body")
    g = np.random.default_rng(6)
    for i in range(18):
        a, q = i * 2.4, math.sqrt((i + 0.5) / 18)
        s0 = tip + way * 0.13
        spread = vec((0, math.cos(a), math.sin(a))) * q
        pts = curve([tuple(s0), tuple(s0 + vec((0.2, 0.062, 0.03)) + spread * 0.02), tuple(s0 + vec((0.42, 0.07, 0.06)) + spread * 0.062), tuple(s0 + vec((0.62, -0.04, 0.09)) + spread * 0.12)], 24)
        cut_ = int(g.integers(8, 14))
        m.solid(spray, WATER, rod([tuple(p) for p in pts[:cut_]], [0.0045, 0.0036], 5, 8))
        for p in pts[cut_:]:
            z_ = g.uniform(0.0035, 0.0085)
            m.solid(spray, WATER if g.random() < 0.75 else FROTH, sphere((z_ * 1.7, z_, z_), 5).moved(p + g.normal(0, 0.012, 3)))
    m.only("b", spray)
    for which in "ab":
        reach(b, which, "L", tuple(left - vec((0, 0.012, 0))))
        reach(b, which, "R", tuple(right - vec((0, 0.012, 0))))
    m.pose("a", legL=(-12, 0, 6), legR=(12, 0, -6))
    m.pose("b", body=(-6, 0, 4), legL=(-16, 0, 8), legR=(20, 0, -6))
    m.yaw = 6
    return m


# --- the astronaut -------------------------------------------------------------------------------


def _astronaut(name: str, helmet: str, look: tuple[str, str], **more) -> Build:
    suit, red, grey = Mat("#dcdad2", rough=0.9, fuzz=0.15, stuff="cloth"), Mat("#a83420", rough=0.9, fuzz=0.15, stuff="cloth"), Mat("#8c9094", rough=0.7, fuzz=0, stuff="cloth")
    hard, visor = Mat("#e0dfda", rough=0.28, fuzz=0), Mat("#c88c28", rough=0.07, metal=0.9, fuzz=0)
    b = person(name, skin="#b87c58", hair="#2c1a14", iris="#3c2414", top=suit, legs=suit, shoes=Mat("#b4b4b0", rough=0.6, fuzz=0, stuff="leather"), hands=grey, style="bun", look=look, stout=1.3, bulk=1.5, **more)
    m, c = b.m, b.clothes
    c.bumps.append(lambda p: 0.0045 * np.sin(p[:, 1] * 120) * np.exp(-(((p[:, 1] - 0.25) / 0.035) ** 2)))  # Pleats, so that knees can bend.
    for t in ("L", "R"):
        c.patch(lambda p: np.abs(p[:, 1] - 0.325) - 0.0105, red, on=f"leg{t}")
        for sleeve in m.clays:
            if sleeve is not b.c and sleeve.lumps and sleeve.lumps[0].pieces[0][:2] == (f"arm{t}", suit):
                sleeve.patch(lambda p: np.abs(p[:, 1] - 0.632) - 0.0105, red)
                sleeve.bumps.append(lambda p: 0.0036 * np.sin(p[:, 1] * 130) * np.exp(-(((p[:, 1] - 0.57) / 0.03) ** 2)))
    for s, t in LR:  # Metal rings where the gloves join on.
        elbow = vec((s * (0.112 * 1.3 + 0.045), 0.57, -0.006))
        d = unit(b.palms[t] - elbow)
        m.solid(f"arm{t}", steel("#9ca4ac", 0.3), ring(0.0375, 0.0085, 26, 8, "z").moved(elbow + d * 0.112, facing(d)))
    kit = m.clay(k=0.014, detail=110, tris=3400, joint=0.01)
    kit.box("body", (0, 0.625, -0.152), (0.105, 0.145, 0.056), 0.022, hard)
    kit.box("body", (0, 0.61, 0.125), (0.066, 0.043, 0.026), 0.01, hard)
    kit.patch(lambda p: np.maximum(np.abs(p[:, 1] - 0.61) - 0.0022, -p[:, 2]), grey)
    ring_at = (0, 0.758, -0.002)
    m.solid("body", steel("#9ca4ac", 0.26), ring(0.082, 0.0125, 44, 12).moved(ring_at, (4, 0, 0)), ring(0.086, 0.006, 44, 8).moved((0, 0.744, -0.002), (4, 0, 0)))
    for i, hexed in enumerate(("#c81c14", "#e0a014", "#1c7cc8")):
        p, n = kit.hit((-0.034 + i * 0.022, 0.632, 1), (0, 0, -1))
        m.solid("body", Mat(hexed, rough=0.25, glow=0.35, fuzz=0), cylinder(0.0062, 0.003, 0.0014, 12, "z").moved(p))
    p, n = kit.hit((0.036, 0.63, 1), (0, 0, -1))
    m.solid("body", GLASS, cylinder(0.0115, 0.002, 0.001, 18, "z").moved(p))
    m.solid("body", CHROME, ring(0.0122, 0.0018, 20, 6, "z").moved(p + n * 0.002))
    for x in (-0.03, 0.0, 0.03):
        p, n = kit.hit((x, 0.586, 1), (0, 0, -1))
        m.solid("body", STEEL, cylinder(0.0065, 0.006, 0.002, 10, "z").moved(p))
    for s in (-1, 1):  # Hoses round to the pack.
        m.solid("body", Mat("#6c7074" if s > 0 else "#94301c", rough=0.6, fuzz=0, stuff="knit"), rod([(s * 0.055, 0.575, 0.142), (s * 0.12, 0.53, 0.13), (s * 0.165, 0.56, 0.03), (s * 0.12, 0.58, -0.12)], 0.0098, 9, 24))
        m.solid("body", grey, rod([(s * 0.075, 0.6, 0.11), (s * 0.095, 0.735, 0.06), (s * 0.09, 0.76, -0.04), (s * 0.085, 0.7, -0.12)], 0.011, 8, 20))
    patch_at, n = c.hit((0.075, 0.68, 1), (0, 0, -1))
    m.solid("torso", Mat("#1c3468", rough=0.8, fuzz=0.3, stuff="cloth"), cylinder(0.017, 0.0014, 0.001, 22, "z").moved(patch_at, facing(n)))
    m.solid("torso", Mat("#e8c050", rough=0.8, fuzz=0.3, stuff="cloth"), sphere((0.0042, 0.0042, 0.001), 8).moved(patch_at + n * 0.002, facing(n)), ring(0.0165, 0.0012, 24, 6, "z").moved(patch_at + n * 0.001, facing(n)))

    def bubble(bone: str, mid: np.ndarray, q: float, way: np.ndarray, empty: bool) -> None:
        """A hard shell, open in front, with its gold sun visor pushed up."""
        g = m.clay(k=0.012, detail=120, tris=4200, joint=0.01)
        local = lambda p: ((p - mid) @ way) / q  # noqa: E731
        ball_ = lambda p, r_: (np.sqrt(((local(p) / vec(r_)) ** 2).sum(axis=1)) - 1) * min(r_) * q  # noqa: E731
        g._add([(bone, hard, lambda p: ball_(p, (0.132, 0.142, 0.138)))], None, mid - 0.2, mid + 0.2)
        g.cut(lambda p: ball_(p, (0.121, 0.131, 0.127)), 0.003)
        g.cut(lambda p: (np.sqrt((((local(p) - vec((0, -0.004, 0.125))) / vec((0.099, 0.09, 0.1))) ** 2).sum(axis=1)) - 1) * 0.09 * q, 0.004)
        g.cut(lambda p: (local(p)[:, 1] + 0.108) * q, 0.006)
        rim_ = [(math.sin(a) * 0.099, -0.004 + math.cos(a) * 0.09) for a in np.linspace(0, 2 * math.pi, 41)]
        loop = []
        for x, y in rim_:
            z = 0.1365 * math.sqrt(max(0.0, 1 - (x / 0.131) ** 2 - (y / 0.141) ** 2))
            loop.append(tuple(mid + way @ vec((x, y, z)) * q))
        m.solid(bone, steel("#9ca4ac", 0.28), rod(loop, 0.0055 * q, 8, 60))
        v = m.clay(k=0.004, detail=90, tris=1500, joint=0.01)
        v._add([(bone, visor, lambda p: ball_(p, (0.1385, 0.1485, 0.1445)))], None, mid - 0.2, mid + 0.2)
        v.cut(lambda p: ball_(p, (0.134, 0.144, 0.14)), 0.002)
        v.cut(lambda p: (local(p)[:, 1] * 0.8 + local(p)[:, 2] * 0.35 - 0.094) * q, 0.002)
        v.cut(lambda p: (0.115 - np.abs(local(p)[:, 0])) * q, 0.002)
        v.cut(lambda p: (local(p)[:, 2] + 0.02) * q, 0.002)
        for s in (-1, 1):
            m.solid(bone, hard, cylinder(0.026 * q, 0.0085 * q, 0.004, 22, "x").moved(mid + way @ vec((s * 0.134, 0.004, 0.0)) * q, way))
            m.solid(bone, STEEL, cylinder(0.011 * q, 0.0115 * q, 0.002, 16, "x").moved(mid + way @ vec((s * 0.134, 0.004, 0.0)) * q, way))
        if empty:
            m.solid(bone, Mat("#1c1e22", rough=0.7, fuzz=0, stuff="cloth"), sphere((0.117 * q, 0.1 * q, 0.1 * q), 22).moved(mid + way @ vec((0, 0, -0.014)) * q, way))

    hat = m.bone("helmet", (0, 0.89, 0), "head")
    bubble(hat, vec((0, 0.893, 0.004)), 1.0, np.eye(3, dtype=F), False)
    if helmet == "b":
        m.only("b", hat)
        grip = reach(b, "a", "L", (0.2, 0.545, 0.2))
        spare = m.bone("spare", tuple(b.palms["L"]), "armL")
        bubble(spare, grip((0.28, 0.555, 0.11)), 0.92, grip.turn @ turn((-6, 24, 0)), True)
        m.only("a", spare)
    return b


@toy
def astronaut() -> Model:
    b = _astronaut("astronaut", "b", ("open", "open"), bend=(72, 24))
    reach(b, "a", "R", (-0.24, 0.45, 0.05))
    reach(b, "b", "L", (0.3, 1.0, 0.12))
    reach(b, "b", "R", (-0.3, 1.0, 0.12))
    b.m.pose("b", head=(-4, 0, 6))
    return b.m


@toy
def astronaut_bounce() -> Model:
    b = _astronaut("astronaut-bounce", "both", ("soft", "open"), bend=(60, 24))
    m = b.m
    grip = reach(b, "a", "L", (0.27, 0.6, 0.18))
    flag = m.bone("flag", tuple(b.palms["L"]), "armL")
    x, y, z = (float(v) for v in grip.palm)
    m.solid(flag, STEEL, rod([(x, y - 0.3, z), (x, y + 0.42, z)], 0.0058, 10, 2).moved(grip((0, 0, 0)), grip.turn))
    m.solid(flag, STEEL, rod([(x, y + 0.405, z), (x + 0.2, y + 0.405, z)], 0.0032, 8, 2).moved(grip((0, 0, 0)), grip.turn))
    n, k = 26, 14
    u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, k + 1), indexing="ij")
    wave = 0.0075 * np.sin(u * 13 + v * 2.2) * (0.35 + 0.65 * v)
    p = np.stack([x + 0.004 + u * 0.19, y + 0.402 - v * 0.125 - 0.006 * u * v, z + wave], axis=2)
    nn = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
    nn = np.where(nn[..., 2:3] < 0, -nn, nn)
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
    q = (i * (k + 1) + j).ravel()
    f = np.concatenate([np.stack([q, q + k + 1, q + 1], 1), np.stack([q + k + 1, q + k + 2, q + 1], 1)])
    blue, gold = np.array(Mat("#1c3c7c").rgb), np.array(Mat("#e4b43c").rgb)
    d = np.hypot((u - 0.5) * 0.19, (v - 0.5) * 0.125)
    a = np.arctan2(v - 0.5, u - 0.5)
    sun_ = (d < 0.026) | ((d > 0.031) & (d < 0.031 + 0.013 * np.clip(np.cos(a * 10) * 2, 0, 1)))
    tone = np.where(sun_[..., None], gold, blue)
    m.solid(flag, Mat("#ffffff", rough=0.8, fuzz=0.3, stuff="cloth"), Solid(p.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), f, tone.reshape(-1, 3).astype(F)).moved(grip((0, 0, 0)), grip.turn))
    reach(b, "a", "R", (-0.25, 0.48, 0.1))
    reach(b, "b", "L", (0.32, 0.9, 0.12))
    reach(b, "b", "R", (-0.34, 0.9, 0.05))
    m.pose("b", legL=(-48, 0, 8), legR=(30, 0, -6), head=(-8, 0, 6))
    return m
