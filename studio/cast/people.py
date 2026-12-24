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
