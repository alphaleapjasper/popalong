"""Dinosaurs and their neighbours."""
from growth import blades, leafy, leaves, scatter
from kinds import *  # noqa: F403
from workshop import toy

NAIL = horn("#8c7c60", 0.45)


def _spine(c: Clay, m: Model, z0: float, z1: float, count: int, high: float, mat: Mat, x: float = 0.0) -> None:
    """A row of little horny scutes down the back."""
    for i in range(count):
        t = i / max(1, count - 1)
        try:
            p, n = c.hit((x, 1.4, z0 + (z1 - z0) * t), (0, -1, 0))
        except ValueError:
            continue
        h = high * (0.65 + 0.35 * math.sin(t * math.pi)) * (1 - 0.4 * t)
        bone = c.owner(p[None])
        m.solid(bone if isinstance(bone, str) else bone[0], mat, lathe([(h * 0.5, -h * 0.25), (h * 0.42, h * 0.25), (h * 0.16, h * 0.8), (0, h)], 7, 60).moved(p, (-24, 0, 0), (0.55, 1, 1.25)))


def _nails(m: Model, bone: str, at: Vec, r: float, mat: Mat = NAIL, count: int = 3) -> None:
    for i in range(count):
        a = (i - (count - 1) / 2) * 0.62
        m.solid(bone, mat, sphere((r * 0.24, r * 0.3, r * 0.2), 9).moved((at[0] + math.sin(a) * r * 0.98, r * 0.24, at[2] + math.cos(a) * r * 0.98)))


def _above(line: Sequence[tuple[float, float]]) -> Callable[[np.ndarray], np.ndarray]:
    """How far above the middle of the body a point is. `line` gives the height of the middle at each z."""
    z, y = np.array(sorted(line), dtype=F).T
    return lambda p: p[:, 1] - np.interp(p[:, 2], z, y)


def _theropod(name: str, skin: Mat, dark: Mat, pale: Mat, *, small: bool = False, look: tuple[str, str] = ("open", "open"), open_: float = 24, biped: float = 1.0, snout: float = 1.0) -> Build:
    """A dinosaur on two legs, balanced over its hips, with its tail held clear of the ground."""
    m = Model(name, yaw=40)
    body = m.bone("body", (0, 0.45, -0.05))
    torso = m.bone("torso", (0, 0.45, -0.05), body)
    m.bone("head", (0, 0.64, 0.13), body)
    c = m.clay(k=0.07, detail=176, tris=12000, joint=0.028)
    c.exact = False
    c.ball(torso, (0, 0.47, -0.07), (0.125, 0.15, 0.17), skin)
    c.ball(torso, (0, 0.55, 0.09), (0.118, 0.135, 0.13), skin)
    h = 1.42 if small else 1.0
    at = vec((0, 0.80, 0.2)) if small else vec((0, 0.83, 0.23))
    b = Build(m, c, at, turn((6 if small else 10, 0, 0)))
    c.tube([torso, "head", "head"], [(0, 0.58, 0.08), (0, 0.69, 0.15), tuple(b.on_head(0, -0.01 * h, -0.045 * h))], [0.115, 0.085, 0.078], skin, 10, k=0.06)
    long = (0.13 if small else 0.2) * snout
    c.ball("head", tuple(b.on_head(0, 0.012, -0.02)), (0.074 * h, 0.076 * h, 0.09 * h), skin, (10, 0, 0), k=0.04)
    for s in (-1, 1):
        c.limb("head", tuple(b.on_head(s * 0.022 * h, -0.004 * h, 0.03 * h)), tuple(b.on_head(s * 0.016 * h, -0.018 * h, long)), 0.05 * h, 0.034 * h, skin, k=0.03)
        c.ball("head", tuple(b.on_head(s * 0.046 * h, 0.05 * h, 0.03 * h)), (0.02 * h, 0.017 * h, 0.036 * h), skin, (10, s * -10, 0), k=0.02)
        c.ball("head", tuple(b.on_head(s * 0.05 * h, -0.03 * h, -0.035 * h)), 0.042 * h, skin, k=0.03)
    if not small:
        for i in range(6):
            c.ball("head", tuple(b.on_head(0, 0.044 - i * 0.0045, 0.06 + i * 0.023)), (0.012, 0.0085, 0.013), skin, k=0.012)
    jaw(b, (0, -0.05 * h, -0.02 * h), (0, -0.064 * h, long * 0.9), (0.046 * h, 0.031 * h), skin, open_=open_, tongue=0.5, lip=dark)
    row_of_teeth(b, [(0.044 * h, -0.047 * h, 0.05 * h), (0.045 * h, -0.05 * h, long * 0.62), (0.03 * h, -0.05 * h, long * 1.02), (0.006, -0.05 * h, long * 1.12)], (0.014 if small else 0.019))
    for s in (-1, 1):
        p, n = c.hit(b.on_head(s * 0.022 * h, 0.4, long - 0.002 * h), -(b.tilt @ UP))
        m.solid("head", Mat("#14100c", rough=0.4, fuzz=0), sphere((0.0045 * h, 0.0065 * h, 0.0014 * h), 8).moved(p, facing(n)))
    tail(b, [(0, 0.48, -0.16), (0, 0.46, -0.34), (0, 0.41, -0.52), (0, 0.42, -0.72)], [0.115, 0.07, 0.036, 0.007], skin, apart=False, steps=18, k=0.07)
    for s, t in LR:
        g = leg(b, f"leg{t}", [(s * 0.075, 0.47, -0.06), (s * 0.118, 0.3, 0.055), (s * 0.112, 0.15, -0.075), (s * 0.112, 0.05, 0.0)], (0.105, 0.066, 0.036, 0.031), skin, foot="none", k=0.05)
        for i in (-1, 0, 1):
            tip = (s * 0.112 + i * 0.055, 0.02, 0.115 - 0.022 * abs(i))
            c.limb(g, (s * 0.112, 0.042, 0.004), (s * 0.112 + i * 0.03, 0.03, 0.06), 0.03, 0.022, skin, k=0.018)
            c.limb(g, (s * 0.112 + i * 0.03, 0.03, 0.06), tip, 0.022, 0.0185, skin, k=0.012)
            tusk(m, g, [vec(tip) + vec((0, 0.002, 0.008)), vec(tip) + vec((i * 0.006, 0.0, 0.028)), vec(tip) + vec((i * 0.008, -0.016, 0.044))], 0.0115, horn("#3c342c", 0.3), steps=5, seg=8)
        a = m.bone(f"arm{t}", (s * 0.095, 0.57, 0.16), body)
        size = 1.0 if biped == 1.0 else 1.6
        elbow, wrist = (s * 0.128, 0.57 - 0.07 * size, 0.18), (s * 0.115, 0.57 - 0.085 * size, 0.18 + 0.055 * size)
        c.limb(a, (s * 0.09, 0.575, 0.155), elbow, 0.036, 0.023, skin, k=0.025)
        c.limb(a, elbow, wrist, 0.023, 0.0165, skin, k=0.008)
        for i in (-1, 1) if biped == 1.0 else (-1, 0, 1):
            f0 = vec(wrist) + vec((i * 0.009, -0.006, 0.022))
            c.limb(a, wrist, tuple(f0), 0.013, 0.0095, skin, k=0.006)
            tusk(m, a, [f0, f0 + vec((0, -0.004, 0.014)), f0 + vec((0, -0.02, 0.02))], 0.0065, horn("#3c342c", 0.3), steps=4, seg=6)
    c.weather(0.0075, 17, 4, 3, True)
    lift = _above([(-0.72, 0.42), (-0.52, 0.41), (-0.34, 0.46), (-0.07, 0.49), (0.09, 0.56), (0.2, 0.62)])
    trunk = (torso, "tail1", "tail2")
    c.patch(lambda p: 0.045 - lift(p) - 0.05 * np.sin(p[:, 2] * 46 + 5 * noise(p, 5, 2)) + 0.05 * noise(p, 16, 7) - 0.03 * np.clip(-p[:, 2], 0, 0.7), dark, on=trunk)
    c.patch(lambda p: lift(p) + 0.065 + 0.03 * noise(p, 10, 3) + 0.1 * np.clip(np.abs(p[:, 0]) - 0.05, 0, 1), pale, on=(torso, "tail1"))
    c.patch(lambda p: d_limb(p, (0, 0.55, 0.23), tuple(b.on_head(0, -0.09 * h, 0.03)), 0.06, 0.035) + 0.02 * noise(p, 11, 4), pale, on=("head", torso))
    c.patch(lambda p: np.maximum(0.012 + 0.05 * noise(p, 13, 5), 0.02 * h - ((p - b.skull) @ b.tilt)[:, 1]), dark, on="head")
    c.patch(lambda p: 0.02 + 0.05 * noise(p, 12, 8) + 0.3 * np.clip(0.3 - p[:, 1], 0, 0.1) * 0, dark, on=("legL", "legR"))
    z, side = 0.034 * h, 58
    x = 0.062 * h * math.cos(math.radians(side)) - z * math.sin(math.radians(side))
    eyes(b, x, 0.024 * h, 0.0185 * h if not small else 0.031, side=side, iris="#c8881c", white="#3c2c14", pupil=26 if not small else 36, ring=66, lid=skin, rim=dark, out=0.4, deep=0.5, look=look, up=6)
    if small:
        m.comb("head", (0, 0.1, -1))
        m.comb(torso, (0, -0.3, -1))
    return b


@toy
def trex() -> Model:
    skin, dark, pale = scaly("#6c6638", 0.46), scaly("#33301c", 0.46), scaly("#b8a874", 0.5)
    b = _theropod("trex", skin, dark, pale, open_=27)
    _spine(b.c, b.m, 0.12, -0.66, 26, 0.026, dark)
    b.m.pose("b", head=(-16, 0, 0), armL=(-20, 0, 24), armR=(-20, 0, -24), legR=(-20, 0, 0), tail1=(0, 16, 0), tail2=(0, 14, 0))
    return b.m


@toy
def baby_rex() -> Model:
    """A chick of a tyrannosaur, still in its down."""
    down, dark, pale = coat("#7c6a40", 0.03), coat("#3c321f", 0.03), coat("#c8b88c", 0.028)
    b = _theropod("baby-rex", down, dark, pale, small=True, look=("open", "shut"), open_=0)
    m = b.m
    for t in ("legL", "legR"):
        b.c.mow(lambda p: p[:, 1] - 0.17, 0.0, 0.05)
    b.c.trim(tuple(b.on_head(0, -0.02, 0.15)), 0.07, 0.15, 0.06)
    blanket = m.bone("blanket", (0.08, 0.3, 0.3), "body")
    spread = m.bone("cover", (0, 0.3, -0.1))
    cloth, stars = fabric("#3c5c8c"), fabric("#e4c474")
    star_ = star(5, 0.021, 0.0095)

    def speckle(c: Clay, spots: Sequence[Vec], way: Vec) -> None:
        for i, p in enumerate(spots):
            try:
                at, n = c.hit(p, way)
            except ValueError:
                continue
            f = facing(n) @ turn((0, 0, i * 31))
            c.patch(lambda q, at=at, f=f: np.maximum(d_outline(((q - at) @ f)[:, :2], star_ * 1.2), np.abs(((q - at) @ f)[:, 2]) - 0.03), stars)

    c = m.clay(k=0.02, detail=84, tris=2600, joint=0.01)
    for i in range(7):  # Held by one corner, so it hangs in folds.
        a = i * 0.9
        c.limb(blanket, (0.105 + math.sin(a) * 0.012, 0.475, 0.265 + math.cos(a) * 0.01), (0.06 + i * 0.019, 0.1 + 0.03 * (i % 3), 0.27 + 0.022 * (i % 2)), 0.015, 0.024, cloth, k=0.014)
    c.ball(blanket, (0.108, 0.49, 0.262), (0.03, 0.026, 0.028), cloth, k=0.02)
    c.weather(0.006, 14, 3, 2)
    speckle(c, [(0.07, 0.2, 1), (0.14, 0.27, 1), (0.1, 0.34, 1), (0.16, 0.16, 1), (0.1, 0.13, 1)], (0, 0, -1))
    d = m.clay(k=0.05, detail=130, tris=5200, joint=0.01)
    d.ball(spread, (0, 0.13, -0.18), (0.29, 0.3, 0.45), cloth)
    d.cut(lambda p: p[:, 1] - 0.012, 0.01)
    d.cut(lambda p: 0.125 + 0.02 * np.sin(p[:, 0] * 22) - p[:, 2], 0.02)
    d.bumps.append(lambda p: 0.014 * np.sin(np.arctan2(p[:, 0], p[:, 2] + 0.16) * 13 + 2 * noise(p, 4, 2)) * np.clip(1 - p[:, 1] * 4.2, 0, 1) + 0.016 * noise(p, 6, 8, 2, True))
    speckle(d, [(x, 1, z) for x, z in ((0.1, 0.05), (-0.11, 0.0), (0.03, -0.12), (0.18, -0.12), (-0.16, -0.18), (-0.02, -0.28), (0.13, -0.3), (-0.02, 0.07), (0.2, 0.02), (-0.22, -0.02), (-0.1, -0.36))], (0, -1, 0))
    m.only("a", blanket)
    m.only("b", spread)
    m.pose("a", armL=(-20, 0, -20), armR=(-20, 0, 20))
    m.pose("b", body=dict(t=(0, -0.24, -0.08)), head=dict(t=(0, -0.27, 0.14), r=(8, 0, 10)), torso=dict(s=(1.0, 0.8, 1.0)), legL=dict(t=(0.0, -0.05, 0), r=(82, 0, 0)), legR=dict(t=(0.0, -0.05, 0), r=(82, 0, 0)), tail1=(-14, 34, 0))
    return m


def _frill(m: Model, b: Build, wide: float, high: float, skin: Mat, bright: Mat, dark: Mat, edge: Mat, lean: float = -38) -> None:
    """A shield of bone behind the head, with a scalloped hem and an eye painted on each side."""
    root = b.on_head(0, 0.02, -0.055)
    way = turn((lean, 0, 0))
    flat = blob([(-0.62, -0.32), (-1.0, 0.16), (-0.93, 0.62), (-0.46, 0.98), (0, 0.9), (0.46, 0.98), (0.93, 0.62), (1.0, 0.16), (0.62, -0.32), (0, -0.42)], 44) * vec((wide, high))[:2]
    c = m.clay(k=0.01, detail=130, tris=5200, joint=0.02)
    c.exact = False

    def local(p: np.ndarray) -> np.ndarray:
        q = (p - root) @ way
        q[:, 2] += 0.95 * (q[:, 0] ** 2) / wide * 0.5 + 0.12 * q[:, 1] - 0.5 * np.clip(q[:, 1] - high * 0.5, 0, 1) ** 2 / high
        return q

    def field(p: np.ndarray) -> np.ndarray:
        q = local(p)
        rim_ = 0.007 * np.exp(-((d_outline(q[:, :2], flat) + 0.02) / 0.012) ** 2)
        e = np.stack([d_outline(q[:, :2], flat) + 0.013, np.abs(q[:, 2]) - 0.004 - rim_], axis=1)
        return (np.linalg.norm(np.maximum(e, 0), axis=1) + np.minimum(e.max(axis=1), 0) - 0.011) * 0.82

    reach = max(wide, high) * 1.4
    c._add([("head", skin, field)], None, root - reach, root + reach)
    c.weather(0.006, 20, 7, 3, True)
    for s in (-1, 1):
        ring_at = vec((s * wide * 0.5, high * 0.5))[:2]
        r = lambda p, ring_at=ring_at: np.hypot((local(p)[:, 0] - ring_at[0]) * 1.0, (local(p)[:, 1] - ring_at[1]) * 0.86)  # noqa: E731
        c.patch(lambda p, r=r: r(p) - wide * 0.36 + 0.03 * noise(p, 14, 3), dark)
        c.patch(lambda p, r=r: r(p) - wide * 0.28 + 0.02 * noise(p, 16, 5), bright)
        c.patch(lambda p, r=r: r(p) - wide * 0.1 + 0.01 * noise(p, 20, 5), dark)
    c.patch(lambda p: -d_outline(local(p)[:, :2], flat) - 0.016 + 0.01 * noise(p, 20, 4), edge)
    n = 19
    loop = np.vstack([flat, flat[:1]])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(loop, axis=0), axis=1))])
    for i in range(n * 4 // 3):
        x, y = (np.interp((i + 0.5) / (n * 4 // 3) * far[-1], far, loop[:, k]) for k in (0, 1))
        if y < -0.12 * high:
            continue
        z = -(0.95 * x**2 / wide * 0.5 + 0.12 * y - 0.5 * max(0, y - high * 0.5) ** 2 / high)
        p = root + way @ vec((x, y, z))
        d = way @ unit(vec((x / wide**2, (y - 0.3 * high) / high**2, 0)))
        m.solid("head", edge, lathe([(0.0175, -0.008), (0.0165, 0.004), (0.009, 0.016), (0, 0.022)], 9, 70, "z").moved(p, facing(d), (1, 0.55, 1)))


def _trike(name: str, skin: Mat, dark: Mat, pale: Mat, bright: Mat, small: bool, look: tuple[str, str] = ("open", "open")) -> Build:
    if small:
        b = quad(name, skin, high=0.47, long=0.16, chest=(0.155, 0.15, 0.15), rump=(0.16, 0.16, 0.17), stance=(0.68, 0.68), front=(0.075, 0.06, 0.05, 0.05), back=(0.085, 0.064, 0.05, 0.05), foot="round", size=0.056, yaw=38, belly=0.02, tris=8200, detail=150)
        at, down, h, long = (0, 0.47, 0.32), 14, 1.12, 0.45
    else:
        b = quad(name, skin, high=0.5, long=0.19, chest=(0.16, 0.16, 0.17), rump=(0.17, 0.18, 0.19), stance=(0.66, 0.66), front=(0.08, 0.062, 0.052, 0.05), back=(0.092, 0.068, 0.054, 0.05), foot="round", size=0.058, yaw=40, belly=0.02, tris=8200, detail=160)
        at, down, h, long = (0, 0.46, 0.38), 18, 1.0, 1.0
    m, c = b.m, b.c
    c.exact = False
    head(b, at, down, (0.098 * h, 0.098 * h, 0.115 * h), (0.2 * h, 0.03 * h, 0.082 * h, 0.05 * h), skin, wide=1.05, cheek=0.055 * h, neck=((0, 0.38, 0.2), 0.125, 0.1))
    beak_ = horn("#4c4030", 0.4)
    k = m.clay(k=0.014, detail=70, tris=1000, joint=0.006)
    k.tube("head", [tuple(b.on_head(0, 0.012 * h, 0.17 * h)), tuple(b.on_head(0, -0.012 * h, 0.225 * h)), tuple(b.on_head(0, -0.062 * h, 0.235 * h))], [0.034 * h, 0.026 * h, 0.005], beak_, 8)
    k.cut(lambda p: np.abs(p[:, 0]) * -1 + 0.04 * h, 0.01)
    jaw(b, (0, -0.07 * h, 0.02), (0, -0.075 * h, 0.17 * h), (0.045 * h, 0.028 * h), skin, open_=16, tongue=0.4, lip=dark)
    _frill(m, b, 0.215 * h, 0.23 * h, skin, bright, dark, pale)
    bone_ = horn("#d4c4a0", 0.42)
    for s in (-1, 1):
        root = b.on_head(s * 0.05 * h, 0.075 * h, 0.03 * h)
        q = 0.24 * long
        tusk(m, "head", [root - vec((0, 0.02, 0.012)), root + vec((s * 0.012, 0.32 * q, 0.26 * q)), root + vec((s * 0.03, 0.62 * q, 0.62 * q)), root + vec((s * 0.018, 0.74 * q, 1.0 * q))], 0.027 * h * (0.8 + 0.2 * long), bone_, root=0.6, tip=1.1, rings_=9 * long, seg=12, steps=16)
        c.ball("head", tuple(root), 0.032 * h, skin, k=0.02)
        tusk(m, "head", [b.on_head(s * 0.095 * h, -0.045 * h, 0.0), b.on_head(s * 0.13 * h, -0.066 * h, -0.004)], 0.018 * h, pale, tip=1.0, steps=4)
        m.solid("head", NOSE, sphere((0.007 * h, 0.011 * h, 0.012 * h), 9).moved(c.hit(b.on_head(s * 0.4, 0.0, 0.165 * h), (-s, 0, 0))[0]))
    tusk(m, "head", [b.on_head(0, 0.035 * h, 0.165 * h), b.on_head(0, 0.085 * h, 0.185 * h), b.on_head(0, (0.09 + 0.035 * long) * h, 0.21 * h)], 0.025 * h, bone_, root=0.6, tip=1.1, rings_=4, seg=12)
    y, z = (0.4, -0.3) if not small else (0.36, -0.27)
    tail(b, [(0, y, z + 0.06), (0, y - 0.08, z - 0.12), (0, y - 0.17, z - 0.26)], [0.11, 0.06, 0.01], skin, apart=False, k=0.07)
    for t in ("FL", "FR", "BL", "BR"):
        x, _, z = m.bones[f"leg{t}"].at
        s = 1 if x > 0 else -1
        foot = (s * (0.16 * 0.66 if t[0] == "F" else 0.17 * 0.66) if not small else s * 0.107, 0, (0.19 * 0.86 if not small else 0.16 * 0.86) if t[0] == "F" else (-0.19 * 0.9 - 0.02 if not small else -0.16 * 0.9 - 0.02))
        _nails(m, f"leg{t}", (foot[0], 0, foot[2]), 0.056, NAIL)
    c.weather(0.0085, 14, 3, 3, True)
    c.patch(lambda p: 0.03 + 0.07 * noise(p, 8, 6) - 0.35 * np.clip(p[:, 1] - 0.4, 0, 0.1), dark, on=("torso", "tail1", "tail2"))
    c.patch(lambda p: p[:, 1] - 0.25 + 0.03 * noise(p, 9, 2), pale, on="torso")
    r = np.random.default_rng(2)
    for i in range(44):  # Bigger scales here and there among the small ones.
        a, zz = r.uniform(-1.3, 1.3), r.uniform(-0.28, 0.24)
        try:
            p, n = c.hit((math.sin(a), 0.34 + math.cos(a), zz), (-math.sin(a), -math.cos(a), 0))
        except ValueError:
            continue
        q = r.uniform(0.007, 0.0145)
        m.solid("torso", dark if i % 3 else pale, lathe([(q, -0.002), (q * 0.8, q * 0.24), (q * 0.2, q * 0.5), (0, q * 0.5)], 8, 50, "z").moved(p, facing(n)))
    eyes(b, 0.075 * h * math.cos(math.radians(56)) - 0.045 * h * math.sin(math.radians(56)), 0.026 * h, 0.0185 * h * (1.25 if small else 1), side=56, iris="#a86c20", white="#3c2814", pupil=30, ring=66, lid=skin, rim=dark, out=0.42, deep=0.5, look=look, up=4)
    return b


@toy
def triceratops() -> Model:
    b = _trike("triceratops", scaly("#86684a", 0.56), scaly("#4c3826", 0.56), scaly("#c0a67c", 0.56), scaly("#b04c20", 0.52), False)
    b.m.pose("b", head=(-12, 0, 6), legFL=(-42, 0, 0), body=dict(r=(-5, 0, 0)), tail1=(0, 22, 0))
    return b.m


@toy
def baby_trike() -> Model:
    b = _trike("baby-trike", scaly("#a88c58", 0.52), scaly("#6c5434", 0.52), scaly("#d8c494", 0.52), scaly("#c88434", 0.5), True)
    b.m.pose("b", body=dict(r=(-14, 0, 0), t=(0, 0.05, 0)), legFL=(-44, 0, 0), legFR=(-30, 0, 0), legBL=(14, 0, 0), legBR=(14, 0, 0), head=(2, 0, 8), tail1=(0, 26, 0))
    return b.m


@toy
def dino_egg() -> Model:
    m = Model("dino-egg", yaw=0)
    shell, blotch, inside = Mat("#d8ccb0", rough=0.42, fuzz=0, stuff="leather"), Mat("#6c8884", rough=0.42, fuzz=0, stuff="leather"), Mat("#ece4d4", rough=0.4, fuzz=0)
    body = m.bone("body", (0, 0.15, 0))
    lid = m.bone("lid", (0, 0.58, -0.1), body)

    def egg(p: np.ndarray, r: float) -> np.ndarray:  # Fatter at the bottom.
        q = p - vec((0, 0.46, 0))
        wide = 0.27 * (1 - 0.32 * np.clip(q[:, 1] / 0.4, -0.4, 1)) * r
        return (np.sqrt((q[:, 0] / wide) ** 2 + (q[:, 1] / (0.375 * r)) ** 2 + (q[:, 2] / wide) ** 2) - 1) * 0.2

    r0 = np.random.default_rng(6)
    teeth = r0.uniform(-0.05, 0.05, 27)

    def crack(p: np.ndarray) -> np.ndarray:
        a = (np.arctan2(p[:, 0], p[:, 2]) / (2 * np.pi) + 0.5) * 26
        i = np.clip(a.astype(int), 0, 25)
        t = a - i
        edge = teeth[i] * (1 - t) + np.where(i == 25, teeth[0], teeth[np.minimum(i + 1, 26)]) * t
        return p[:, 1] - 0.56 - edge

    for bone, top in ((lid, 1), (body, -1)):
        c = m.clay(k=0.004, detail=110, tris=3400, joint=0.01)
        c._add([(bone, shell, lambda p: egg(p, 1.0))], None, vec((-0.33, 0.05, -0.33)), vec((0.33, 0.87, 0.33)))
        c.cut(lambda p: egg(p, 0.945), 0.002)
        c.cut(lambda p, top=top: top * crack(p), 0.001)
        c.weather(0.0022, 60, 5, 2)
        c.exact = False
        c.patch(lambda p: 0.022 + 0.06 * noise(p, 9, 3) + 0.03 * noise(p, 30, 4), blotch)
        c.patch(lambda p: 0.03 + 0.06 * noise(p, 26, 9), Mat("#6c5844", rough=0.45, fuzz=0, stuff="leather"))
        c.patch(lambda p: egg(p, 0.96), inside)
    baby = m.bone("baby", (0, 0.45, 0), body)
    m.bone("head", (0, 0.55, 0), baby)
    skin, dark, pale = scaly("#5c7c80", 0.4), scaly("#2c444c", 0.4), scaly("#bcc8b8", 0.4)
    c = m.clay(k=0.045, detail=120, tris=5600, joint=0.02)
    c.exact = False
    b = Build(m, c)
    c.limb(baby, (0, 0.36, -0.03), (0, 0.5, -0.02), 0.14, 0.1, skin)
    head(b, (0, 0.665, 0.02), 6, (0.088, 0.086, 0.095), (0.155, 0.022, 0.066, 0.045), skin, wide=1.1, cheek=0.04, neck=((0, 0.48, -0.02), 0.085, 0.07))
    jaw(b, (0, -0.055, 0.0), (0, -0.055, 0.115), (0.038, 0.026), skin, open_=17, shut=5, tongue=0.4, lip=dark)
    for i in range(7):
        p, _ = c.hit((0, 1.2, 0.07 - i * 0.026), (0, -1, 0))
        m.solid("head", dark, lathe([(0.009, -0.004), (0.007, 0.006), (0, 0.016)], 7, 60).moved(p, (-20, 0, 0), (0.6, 1, 1.2)))
    c.weather(0.0045, 22, 2, 3, True)
    c.patch(lambda p: 0.02 + 0.06 * noise(p, 13, 4) - 0.25 * np.clip(p[:, 1] - 0.69, 0, 0.1), dark, on="head")
    c.patch(lambda p: d_limb(p, (0, 0.42, 0.11), tuple(b.on_head(0, -0.07, 0.03)), 0.075, 0.035), pale)
    for s, t in LR:
        m.solid("head", NOSE, sphere((0.0055, 0.0055, 0.004), 7).moved(c.hit(b.on_head(s * 0.014, 0.0, 1), (0, 0, -1))[0]))
        a = m.bone(f"arm{t}", (s * 0.1, 0.5, 0.05), baby)
        c.limb(a, (s * 0.09, 0.49, 0.05), (s * 0.13, 0.525, 0.165), 0.032, 0.022, skin, k=0.02)
        for i in (-1, 0, 1):
            c.limb(a, (s * 0.13, 0.53, 0.17), (s * 0.133 + i * 0.016, 0.512, 0.2), 0.0125, 0.0085, skin, k=0.006)
    eyes(b, 0.028, 0.024, 0.029, side=38, iris="#b8842c", white="#3c2c18", pupil=36, ring=68, lid=skin, rim=dark, out=0.4, look=("open", "wide"))
    nest = m.clay(k=0.03, detail=80, tris=2400, joint=0.01)
    nest.ring("root", (0, 0.085, 0), 0.3, 0.085, Mat("#5c4424", rough=0.95, fuzz=0.3, stuff="hay"))
    nest.disc("root", (0, 0.05, 0), 0.31, 0.05, 0.03, Mat("#4c3820", rough=0.95, fuzz=0.3, stuff="hay"))
    nest.weather(0.03, 9, 2, 3)

    def stalk(g: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
        a, t = g.uniform(0, 6.283), g.uniform(-0.4, math.pi)
        r = 0.31 + math.cos(t) * 0.1
        w = a + 1.57 + g.normal(0, 0.35)
        return vec((math.sin(a) * r, 0.085 + math.sin(t) * 0.1, math.cos(a) * r)), vec((math.sin(w), g.normal(0, 0.16), math.cos(w)))

    straw(m, "root", 330, stalk, 0.26, Mat("#b89858", rough=0.8, fuzz=0.3, stuff="hay"), 3, 0.0036)
    m.solid("root", leafy("#5c7434"), leaves(*(lambda g: (np.array([stalk(g)[0] for _ in range(26)]), unit(g.normal(0, 1, (26, 3)) * vec((1, 0.4, 1)))))(np.random.default_rng(4)), 0.075, 3, "oval"))
    m.pose("a", baby=dict(t=(0, -0.1, 0), s=0.92))
    m.pose("b", lid=dict(r=(-16, 0, -28), t=(-0.03, 0.26, -0.03)), baby=dict(t=(0, 0.07, 0)))
    m.traits["wobbles"] = 1
    m.bright = {"baby"}
    return m


@toy
def brachiosaurus() -> Model:
    skin, dark, pale = scaly("#66705c", 0.55), scaly("#3c4438", 0.55), scaly("#b8b494", 0.55)
    b = quad("brachiosaurus", skin, high=0.45, long=0.16, chest=(0.135, 0.15, 0.15), rump=(0.13, 0.135, 0.15), stance=(0.66, 0.68), front=(0.066, 0.052, 0.042, 0.042), back=(0.07, 0.05, 0.04, 0.042), foot="round", size=0.049, yaw=52, belly=0.03, tris=11000, detail=190)
    m, c = b.m, b.c
    c.exact = False
    neck = m.bone("neck", (0, 0.42, 0.17), "body")
    del m.bones["head"]  # It hangs from the neck here, not from the body.
    m.bone("head", (0, 0.86, 0.3), neck)
    at = vec((0, 0.905, 0.345))
    b.skull, b.tilt = at, turn((12, 0, 0))
    c.tube(["torso", neck, neck, neck, "head"], [(0, 0.34, 0.1), (0, 0.46, 0.2), (0, 0.6, 0.245), (0, 0.76, 0.27), (0, 0.89, 0.32)], [0.125, 0.088, 0.062, 0.047, 0.04], skin, 24, k=0.07)
    c.ball("head", tuple(at), (0.046, 0.044, 0.062), skin, (12, 0, 0), k=0.02)
    c.ball("head", tuple(b.on_head(0, 0.032, 0.014)), (0.026, 0.03, 0.03), skin, k=0.024)
    c.limb("head", tuple(b.on_head(0, -0.012, 0.045)), tuple(b.on_head(0, -0.02, 0.1)), 0.034, 0.03, skin, k=0.02)
    lips(b, -0.03, 0.04, 0.0, smile=0.25, mat=Mat("#2c2c20", rough=0.5, fuzz=0), thick=0.0026)
    tail(b, [(0, 0.35, -0.24), (0, 0.24, -0.42), (0, 0.13, -0.58), (0, 0.13, -0.76)], [0.105, 0.058, 0.03, 0.006], skin, apart=False, steps=20, k=0.08)
    for t in ("FL", "FR", "BL", "BR"):
        s = 1 if t[1] == "L" else -1
        _nails(m, f"leg{t}", (s * (0.135 * 0.66 if t[0] == "F" else 0.13 * 0.68), 0, 0.1376 if t[0] == "F" else -0.164), 0.047)
    c.weather(0.0075, 15, 3, 3, True)
    lift = _above([(-0.76, 0.13), (-0.42, 0.24), (-0.2, 0.33), (0.2, 0.33)])
    c.patch(lambda p: 0.05 - lift(p) + 0.09 * noise(p, 7, 4), dark, on=("torso", "tail1", "tail2"))
    c.patch(lambda p: 0.02 + 0.03 * noise(p, 9, 6) - 0.03 * np.sin(p[:, 1] * 62 + 3 * noise(p, 6, 1)) - 0.25 * np.clip(0.25 - p[:, 2], 0, 0.1), dark, on=neck)
    c.patch(lambda p: lift(p) + 0.1 + 0.03 * noise(p, 8, 3), pale, on=("torso", "tail1"))
    c.patch(lambda p: 0.012 - (p[:, 2] - np.interp(p[:, 1], [0.4, 0.6, 0.76, 0.9], [0.25, 0.277, 0.294, 0.33])) + 0.02 * noise(p, 10, 2), pale, on=neck)
    _spine(c, m, 0.1, -0.7, 22, 0.02, dark)
    for s in (-1, 1):
        m.solid("head", NOSE, sphere((0.004, 0.0055, 0.004), 7).moved(c.hit(b.on_head(s * 0.013, 0.036, 0.4), -(b.tilt @ vec((0, 0, 1))))[0]))
    eyes(b, 0.038 * 0.4 - 0.012 * 0.91, 0.01, 0.0145, side=66, iris="#8c5c1c", white="#2c2014", pupil=34, ring=68, lid=skin, rim=dark, out=0.42, deep=0.4, look=("open", "soft"))
    twig = m.bone("leaves", (0, 0.86, 0.43), "head")
    line = curve([(-0.15, 0.885, 0.41), (0.0, 0.872, 0.44), (0.13, 0.9, 0.43), (0.2, 0.95, 0.42)], 14)
    m.solid(twig, Mat("#5c4830", rough=0.8, fuzz=0, stuff="bark"), rod([tuple(p) for p in line], [0.0075, 0.006, 0.003], 7, 14))
    g = np.random.default_rng(5)
    at_ = line[g.integers(0, 15, 60)] + g.normal(0, 0.004, (60, 3))
    m.solid(twig, leafy("#5c7c30"), leaves(at_.astype(F), unit(g.normal(0, 1, (60, 3)) + vec((0.3, 0.2, 0.1))), 0.07, 4, "oval"))
    m.only("b", twig)
    m.pose("a", neck=(10, 0, 0))
    m.pose("b", neck=(-14, 0, 0), head=(8, 0, 0), tail1=(0, 18, 0), tail2=(0, 18, 0))
    return m


@toy
def stegosaurus() -> Model:
    skin, dark, pale = scaly("#6a6c40", 0.55), scaly("#3a3c22", 0.55), scaly("#b8aa78", 0.55)
    b = quad("stegosaurus", skin, high=0.5, long=0.18, chest=(0.13, 0.135, 0.15), rump=(0.15, 0.17, 0.19), stance=(0.7, 0.68), front=(0.066, 0.05, 0.04, 0.04), back=(0.088, 0.058, 0.044, 0.044), foot="round", size=0.049, yaw=56, belly=0.03, tris=9000, detail=170)
    m, c = b.m, b.c
    c.exact = False
    head(b, (0, 0.33, 0.47), 14, (0.052, 0.05, 0.07), (0.15, 0.022, 0.044, 0.026), skin, wide=1.05, neck=((0, 0.36, 0.22), 0.1, 0.05))
    c.patch(lambda p: 0.112 - ((p - b.skull) @ b.tilt)[:, 2], horn("#4c4434", 0.4), on="head")
    lips(b, -0.034, 0.05, 0.02, smile=0.25, mat=Mat("#24241a", rough=0.5, fuzz=0), thick=0.003)
    tail(b, [(0, 0.38, -0.3), (0, 0.34, -0.48), (0, 0.32, -0.64), (0, 0.38, -0.78)], [0.12, 0.068, 0.038, 0.014], skin, apart=False, steps=18, k=0.08)
    c.weather(0.0075, 15, 3, 3, True)
    lift = _above([(-0.78, 0.38), (-0.48, 0.34), (-0.2, 0.33), (0.2, 0.34), (0.47, 0.33)])
    c.patch(lambda p: 0.06 - lift(p) + 0.1 * noise(p, 7, 4), dark, on=("torso", "tail1", "tail2"))
    c.patch(lambda p: lift(p) + 0.09 + 0.03 * noise(p, 8, 3), pale, on=("torso", "tail1"))
    horny, rust, bone_ = Mat("#a05a30", rough=0.55, fuzz=0, stuff="leather"), Mat("#6c2c18", rough=0.55, fuzz=0, stuff="leather"), horn("#d4c4a0", 0.4)
    kite = blob([(-0.2, -0.12), (-0.5, 0.42), (-0.24, 0.8), (0, 1.0), (0.3, 0.72), (0.46, 0.36), (0.2, -0.12), (0, -0.2)], 26)
    for i, (z, size) in enumerate(((0.36, 0.055), (0.3, 0.075), (0.235, 0.1), (0.16, 0.13), (0.075, 0.165), (-0.015, 0.19), (-0.11, 0.195), (-0.205, 0.175), (-0.295, 0.14), (-0.375, 0.108), (-0.45, 0.08), (-0.52, 0.06))):
        s = 1 if i % 2 else -1  # Two rows, taking turns.
        p, n = c.hit((s * 0.026, 1.2, z), (0, -1, 0))
        bone = "head" if z > 0.3 else "tail1" if z < -0.34 else "torso"
        bone = "tail2" if z < -0.46 else bone
        plate = m.clay(k=0.004, detail=72, tris=900, joint=0.006)
        plate.exact = False
        lean = math.degrees(math.atan2(n[2], n[1]))
        rot = (0, 90, 0)
        way = turn((lean * 0.9, 0, 0)) @ turn((0, 0, -s * 9)) @ turn(rot)
        plate.slab(bone, tuple(p - n * 0.012), kite * size * 1.12, 0.0075, horny, angles(way), soft=0.006, puff=0.035)
        plate.bumps.append(lambda q, p=p, way=way, size=size: 0.0035 * np.sin(np.arctan2(((q - p) @ way)[:, 0], ((q - p) @ way)[:, 1] + size * 0.3) * 34))
        plate.weather(0.006, 24, i, 3, True)
        plate.patch(lambda q, p=p, size=size: np.linalg.norm(q - p, axis=1) - size * 0.52 + 0.05 * size * 10 * noise(q, 16, 3) * 0.6, rust)
        plate.patch(lambda q, p=p, way=way, size=size: -d_outline(((q - p) @ way)[:, :2], kite * size * 1.12) - 0.007, bone_)
    for s in (-1, 1):  # The thagomizer.
        for z, q in ((-0.66, 0.13), (-0.735, 0.115)):
            p, _ = c.hit((s * 0.3, 0.33 + (0.02 if z > -0.7 else 0.04), z), (-s, 0, 0))
            tusk(m, "tail2", [p - vec((s * 0.012, 0, 0)), p + vec((s * q * 0.55, q * 0.32, -q * 0.12)), p + vec((s * q * 0.95, q * 0.78, -q * 0.32))], 0.0165, bone_, root=0.62, tip=1.1, rings_=4)
    for t in ("FL", "FR", "BL", "BR"):
        s = 1 if t[1] == "L" else -1
        _nails(m, f"leg{t}", (s * (0.13 * 0.7 if t[0] == "F" else 0.15 * 0.68), 0, 0.155 if t[0] == "F" else -0.182), 0.047)
    r = np.random.default_rng(4)
    for i in range(70):  # Chain mail under the throat.
        a, q = r.uniform(-0.9, 0.9), r.uniform(0.0, 1.0)
        mid = vec((0, 0.36, 0.24)) * (1 - q) + vec(b.skull) * q
        try:
            p, n = c.hit(mid + vec((math.sin(a), -math.cos(a), 0)) * 0.4, (-math.sin(a), math.cos(a), 0))
        except ValueError:
            continue
        m.solid("head" if p[2] > 0.27 else "torso", pale, sphere((0.0065, 0.0065, 0.0035), 6).moved(p, facing(n)))
    eyes(b, 0.045 * 0.42 - 0.016 * 0.9, 0.014, 0.0135, side=65, iris="#a8741c", white="#2c2014", pupil=32, ring=68, lid=skin, rim=dark, out=0.42, deep=0.4, look=("open", "wide"))
    m.pose("b", head=(-10, 0, 6), tail1=(0, 34, 0), tail2=(-10, 30, 0))
    return m


@toy
def ankylosaurus() -> Model:
    skin, dark, pale = scaly("#7c6448", 0.58), scaly("#4a3828", 0.58), scaly("#c0a67c", 0.58)
    armour, bone_ = Mat("#5c4c38", rough=0.52, fuzz=0, stuff="leather"), horn("#c8b48c", 0.42)
    b = quad("ankylosaurus", skin, high=0.4, long=0.17, chest=(0.2, 0.125, 0.17), rump=(0.215, 0.135, 0.19), stance=(0.78, 0.74), front=(0.07, 0.056, 0.048, 0.046), back=(0.078, 0.058, 0.048, 0.046), foot="round", size=0.054, yaw=52, belly=0.01, tris=8500, detail=160)
    m, c = b.m, b.c
    c.exact = False
    head(b, (0, 0.3, 0.4), 10, (0.1, 0.072, 0.092), (0.155, 0.02, 0.066, 0.045), skin, wide=1.25, cheek=0.04, neck=((0, 0.3, 0.2), 0.12, 0.085))
    lips(b, -0.045, 0.075, 0.0, smile=0.22, mat=Mat("#2c2018", rough=0.5, fuzz=0), thick=0.0034)
    tail(b, [(0, 0.3, -0.28), (0, 0.24, -0.46), (0, 0.22, -0.62), (0, 0.22, -0.74)], [0.12, 0.066, 0.04, 0.034], skin, apart=False, steps=16, k=0.08)
    club = m.clay(k=0.03, detail=70, tris=1500, joint=0.01)
    for s in (-1, 1):
        club.ball("tail2", (s * 0.05, 0.22, -0.78), (0.062, 0.05, 0.068), armour)
    club.ball("tail2", (0, 0.225, -0.835), (0.055, 0.045, 0.045), armour)
    club.weather(0.02, 16, 3, 3)
    c.weather(0.0085, 15, 3, 3, True)
    c.patch(lambda p: 0.02 + 0.08 * noise(p, 8, 4), dark, on=("torso", "tail1", "tail2"))
    c.patch(lambda p: p[:, 1] - 0.2 + 0.02 * noise(p, 9, 2), pale, on="torso")
    r = np.random.default_rng(5)

    def stud(p: np.ndarray, n: np.ndarray, size: float, high: float, bone: str) -> None:
        f = facing(unit(n + vec((0, 0, -0.12)))) @ turn((0, 0, r.uniform(-12, 12)))
        ridge = lathe([(size, -size * 0.3), (size * 0.96, size * 0.06), (size * 0.6, high * 0.55), (size * 0.16, high), (0, high)], 11, 46, "z")
        m.solid(bone, armour, ridge.moved(p, f, (0.82, 1.12, 1)).toned(float(r.uniform(0.75, 1.3))))

    for zi in range(9):  # Rows of bony studs all over its back.
        z = 0.27 - zi * 0.066
        for i in range(-4, 5):
            a = i * 0.29 + (0.145 if zi % 2 else 0)
            d = vec((math.sin(a) * 1.25, math.cos(a), 0))
            try:
                p, n = c.hit(vec((0, 0.22, z)) + d, -unit(d))
            except ValueError:
                continue
            if abs(a) > 1.3:
                continue
            stud(p, n, 0.028 - 0.0022 * abs(i) + r.uniform(-0.002, 0.003), 0.02 + 0.006 * (abs(i) % 2), "torso")
    for s in (-1, 1):
        for i in range(8):  # Spikes along its sides.
            z = 0.26 - i * 0.075
            p, n = c.hit((s, 0.285, z), (-s, 0, 0))
            q = 0.075 * (0.72 + 0.4 * math.sin((i + 1) / 9 * math.pi))
            tusk(m, "torso", [p - n * 0.014, p + n * q * 0.6 + vec((0, 0.004, -q * 0.1)), p + n * q + vec((0, 0.004, -q * 0.42))], 0.022, bone_, root=0.62, tip=1.1)
        for i in range(4):
            p, n = c.hit((s, 0.25 - i * 0.008, -0.38 - i * 0.08), (-s, 0, 0))
            tusk(m, "tail1" if i < 2 else "tail2", [p - n * 0.01, p + n * (0.05 - i * 0.007) + vec((0, 0, -0.02))], 0.0165 - i * 0.002, bone_, root=0.62, tip=1.1, steps=5)
        for x, y, z, dx, dy, dz in ((0.085, 0.05, -0.05, 0.075, 0.05, -0.06), (0.095, -0.035, -0.045, 0.07, -0.025, -0.05)):  # Four horns at the back of the skull.
            tusk(m, "head", [b.on_head(s * x * 0.86, y * 0.86, z), b.on_head(s * (x + dx * 0.6), y + dy * 0.6, z + dz * 0.4), b.on_head(s * (x + dx), y + dy, z + dz)], 0.026, bone_, root=0.62, tip=1.1)
        m.solid("head", NOSE, sphere((0.008, 0.006, 0.005), 8).moved(c.hit(b.on_head(s * 0.026, 0.0, 1), (0, 0, -1))[0]))
    for i in range(24):
        x, z = r.uniform(-0.085, 0.085), r.uniform(-0.05, 0.11)
        p, n = c.hit(b.on_head(x, 0.5, z), -(b.tilt @ UP))
        stud(p, n, r.uniform(0.012, 0.0175), 0.008, "head")
    for t in ("FL", "FR", "BL", "BR"):
        s = 1 if t[1] == "L" else -1
        _nails(m, f"leg{t}", (s * (0.2 * 0.78 if t[0] == "F" else 0.215 * 0.74), 0, 0.146 if t[0] == "F" else -0.173), 0.052)
    eyes(b, 0.09 * 0.6 - 0.055 * 0.8, 0.016, 0.0155, side=52, iris="#a86c1c", white="#2c2014", pupil=32, ring=68, lid=skin, rim=dark, out=0.44, deep=0.4, look=("open", "wide"))
    m.pose("b", head=(-10, 0, 6), tail1=(-24, 20, 0), tail2=(-22, 20, 0), body=dict(t=(0, 0.02, 0)))
    return m


@toy
def pteranodon() -> Model:
    down, dark, pale = coat("#8c5c3c", 0.02), coat("#4c3020", 0.02), coat("#dcc8a4", 0.022)
    skin = Mat("#a8623c", rough=0.5, fuzz=0.1, stuff="skin")
    m = Model("pteranodon", yaw=24)
    body = m.bone("body", (0, 0.35, 0))
    torso = m.bone("torso", (0, 0.35, 0), body)
    m.bone("head", (0, 0.48, 0.06), body)
    m.traits["flutters"] = 2.4
    c = m.clay(k=0.05, detail=130, tris=6000)
    c.ball(torso, (0, 0.34, -0.01), (0.078, 0.13, 0.085), down)
    c.limb(torso, (0, 0.3, -0.01), (0, 0.21, -0.03), 0.06, 0.03, down)
    b = Build(m, c, vec((0, 0.575, 0.1)), turn((8, 0, 0)))
    c.tube([torso, "head"], [(0, 0.42, 0.0), (0, 0.5, 0.035), (0, 0.565, 0.075)], [0.062, 0.042, 0.038], down, 8, k=0.04)
    c.ball("head", tuple(b.skull), (0.041, 0.044, 0.062), down, (8, 0, 0), k=0.03)
    beak_ = horn("#d8b070", 0.35)
    for bone, y0, y1, r0, open_ in (("beakU", 0.004, -0.018, 0.029, 0), ("beakD", -0.022, -0.034, 0.02, 15)):
        root = b.on_head(0, y0, 0.03)
        m.bone(bone, tuple(root), "head")
        q = m.clay(k=0.01, detail=90, tris=1000, joint=0.004)
        q.tube(bone, [tuple(root), tuple(b.on_head(0, (y0 + y1) / 2 + 0.004, 0.15)), tuple(b.on_head(0, y1, 0.3))], [r0, r0 * 0.62, 0.003], beak_, 10)
        q.cut(lambda p: 0.026 - np.abs(p[:, 0]) * 1.5, 0.01)
        q.patch(lambda p: d_ball(p, tuple(b.on_head(0, 0, 0.06)), 0.055) + 0.01 * noise(p, 20, 3), horn("#a8502c", 0.4))
        if open_:
            m.pose("b", beakD=(open_, 0, 0))
    crest = m.clay(k=0.012, detail=96, tris=1300, joint=0.006)
    crest.tube("head", [tuple(b.on_head(0, 0.014, 0.07)), tuple(b.on_head(0, 0.06, -0.02)), tuple(b.on_head(0, 0.125, -0.13)), tuple(b.on_head(0, 0.16, -0.24))], [0.017, 0.034, 0.026, 0.005], horn("#b0381c", 0.42), 14)
    crest.cut(lambda p: 0.0125 - np.abs(p[:, 0]), 0.008)
    crest.weather(0.005, 24, 3, 3, True)
    c.patch(lambda p: d_ball(p, (0, 0.33, 0.08), (0.055, 0.12, 0.06)) + 0.01 * noise(p, 15, 3), pale, on=torso)
    c.patch(lambda p: d_ball(p, tuple(b.on_head(0, 0.0, 0.05)), (0.06, 0.03, 0.035)) + 0.01 * noise(p, 18, 3), dark, on="head")
    web = Mat("#c08a60", rough=0.5, fuzz=0.2, stuff="leaf")
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.06, 0.42, 0), body)
        tip = m.bone(f"tip{t}", (s * 0.36, 0.475, 0.03), w)
        shoulder, elbow, wrist, finger, end = (s * 0.055, 0.425, 0.005), (s * 0.19, 0.415, -0.05), (s * 0.36, 0.475, 0.03), (s * 0.62, 0.52, -0.01), (s * 0.88, 0.45, -0.1)
        a = m.clay(k=0.014, detail=90, tris=1400, joint=0.012)
        a.limb(w, shoulder, elbow, 0.032, 0.022, down)
        a.limb(w, elbow, wrist, 0.022, 0.0155, down)
        a.trim(wrist, 0.12, 0.2, 0.1)
        m.comb(w, (s, 0, -0.4))
        m.solid(tip, skin, rod([wrist, finger, end], [0.0135, 0.009, 0.0025], 8, 16))
        for i in range(3):
            d = unit(vec((s * (0.3 - 0.3 * i), -0.5, 0.8)))
            p = vec(wrist) + d * 0.035
            m.solid(w, skin, rod([wrist, p], [0.009, 0.0065], 7, 3))
            tusk(m, w, [p, p + d * 0.014 - UP * 0.004, p + d * 0.016 - UP * 0.018], 0.0055, horn("#3c2c20", 0.3), steps=4, seg=6)
        # The inner web goes back to the hip, and the outer one hangs from one enormous finger.
        fin(m, w, [shoulder, elbow, wrist], [(s * 0.06, 0.2, -0.05), (s * 0.18, 0.235, -0.12), (s * 0.4, 0.3, -0.14)], web, rays=9, ripple=0.0014, dark=0.93, rows=8)
        fin(m, tip, [wrist, finger, end], [(s * 0.4, 0.3, -0.14), (s * 0.62, 0.385, -0.15), (s * 0.885, 0.448, -0.105)], web, rays=12, ripple=0.0014, dark=0.92, rows=8)
        fin(m, w, [(s * 0.03, 0.49, 0.03), (s * 0.05, 0.44, 0.03)], [(s * 0.34, 0.48, 0.045), (s * 0.19, 0.42, -0.04)], web, rays=5, ripple=0.002, dark=0.85, rows=6)
        g = m.bone(f"leg{t}", (s * 0.045, 0.23, -0.02), body)
        m.solid(g, skin, rod([(s * 0.04, 0.24, -0.02), (s * 0.055, 0.155, 0.0), (s * 0.05, 0.075, -0.05)], [0.02, 0.012, 0.008], 9, 8))
        for i in range(4):
            e = vec((s * 0.05 + (i - 1.5) * 0.011, 0.03, -0.035 + 0.004 * i))
            m.solid(g, skin, rod([(s * 0.05, 0.076, -0.05), e], [0.0065, 0.004], 6, 3))
            tusk(m, g, [e, e + vec((0, -0.012, 0.006))], 0.0036, horn("#3c2c20", 0.3), steps=3, seg=5)
    m.comb(torso, (0, -1, -0.2))
    m.comb("head", (0, -0.2, -1))
    eyes(b, 0.034 * 0.36 - 0.012 * 0.93, 0.012, 0.0155, side=68, iris="#d89c24", white="#3c2814", pupil=30, ring=68, lid=skin, rim=Mat("#2c1810", rough=0.4, fuzz=0), out=0.42, deep=0.4, look=("open", "open"))
    m.pose("a", body=(34, 0, 0), head=(-24, 0, 0))
    m.pose("b", body=(20, 0, 0), wingL=(0, 0, 28), wingR=(0, 0, -28), tipL=(0, 0, 16), tipR=(0, 0, -16), head=(-14, 0, 0))
    return m


@toy
def plesiosaur() -> Model:
    m = Model("plesiosaur", yaw=44)
    skin, dark, pale = wet("#48606c", 0.2), wet("#223440", 0.2), wet("#c4ccc4", 0.24)
    body = m.bone("body", (0, 0.2, 0))
    torso = m.bone("torso", (0, 0.2, 0), body)
    neck = m.bone("neck", (0, 0.24, 0.16), body)
    m.bone("head", (0, 0.76, 0.27), neck)
    m.traits["swims"] = 0.4
    c = m.clay(k=0.07, detail=190, tris=10000)
    c.exact = False
    c.ball(torso, (0, 0.17, -0.05), (0.17, 0.115, 0.28), skin)
    at = vec((0, 0.8, 0.315))
    b = Build(m, c, at, turn((10, 0, 0)))
    c.tube([torso, neck, neck, neck, "head"], [(0, 0.19, 0.08), (0, 0.29, 0.22), (0, 0.45, 0.262), (0, 0.63, 0.25), (0, 0.785, 0.285)], [0.115, 0.076, 0.055, 0.044, 0.041], skin, 26, k=0.07)
    c.ball("head", tuple(at), (0.048, 0.042, 0.066), skin, (10, 0, 0), k=0.02)
    c.limb("head", tuple(b.on_head(0, -0.004, 0.045)), tuple(b.on_head(0, -0.013, 0.125)), 0.036, 0.021, skin, k=0.02)
    jaw(b, (0, -0.026, 0.0), (0, -0.033, 0.112), (0.03, 0.018), skin, open_=14, tongue=0.4, lip=dark)
    row_of_teeth(b, [(0.03, -0.026, 0.05), (0.024, -0.028, 0.1), (0.008, -0.03, 0.142)], 0.012, lean=0.003)
    tail(b, [(0, 0.17, -0.28), (0, 0.13, -0.42), (0, 0.13, -0.56)], [0.085, 0.045, 0.01], skin, apart=False, k=0.07)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.14, 0.14, 0.1), body)
        g = m.clay(k=0.02, detail=90, tris=1500, joint=0.02)
        from_ = [(s * 0.12, 0.14, 0.1), (s * 0.25, 0.115, 0.1), (s * 0.36, 0.085, 0.03), (s * 0.43, 0.07, -0.06)]
        line = curve(from_, 12)
        for i, p in enumerate(line):
            w = np.interp(i / 12, [0, 0.35, 0.7, 1], [0.042, 0.06, 0.046, 0.012])
            g.ball(a, tuple(p), (0.03, 0.013, float(w)), skin, (0, s * (10 + i * 3.4), s * -10), k=0.014)
        g.patch(lambda p: 0.02 + 0.06 * noise(p, 12, 4), dark)
        g.exact = False
    c.weather(0.0055, 15, 3, 3, True)
    c.patch(lambda p: 0.2 - p[:, 1] + 0.1 * noise(p, 7, 4), dark, on=(torso, "tail1"))
    c.patch(lambda p: 0.02 + 0.07 * noise(p, 11, 5), dark, on=(neck, "head"))
    c.patch(lambda p: p[:, 1] - 0.115 + 0.02 * noise(p, 8, 2), pale, on=torso)
    c.patch(lambda p: 0.014 - (p[:, 2] - np.interp(p[:, 1], [0.25, 0.45, 0.63, 0.785], [0.215, 0.268, 0.256, 0.29])) + 0.02 * noise(p, 10, 2), pale, on=neck)
    for s in (-1, 1):
        m.solid("head", NOSE, sphere((0.0035, 0.004, 0.0035), 7).moved(c.hit(b.on_head(s * 0.012, 0.3, 0.095), -(b.tilt @ UP))[0]))
    eyes(b, 0.04 * 0.45 - 0.012 * 0.89, 0.014, 0.0155, side=63, iris="#c89c34", white="#1c2428", pupil=34, ring=68, lid=skin, rim=dark, out=0.42, deep=0.4, look=("open", "soft"))
    _pool(m, 0.46, 0.4)
    splash = m.bone("splash", (0, 0.1, 0))
    r = np.random.default_rng(3)
    for i in range(110):
        a, q = r.uniform(0, 6.283), r.uniform(0.36, 0.52)
        s = r.uniform(0.004, 0.013)
        m.solid(splash, WATER if i % 4 else FROTH, sphere((s, s * r.uniform(1, 2.2), s), 6).moved((math.sin(a) * q, r.uniform(0.04, 0.32) * r.random() + 0.03, math.cos(a) * q * 0.86)))
    m.only("b", splash)
    m.pose("b", neck=(-14, 0, 0), head=(4, 0, 6), body=dict(t=(0, 0.025, 0), r=(-8, 0, 0)), armL=(0, 0, 30), armR=(0, 0, -30))
    return m


def _pool(m: Model, rx: float, rz: float) -> None:
    """A round of rippled water, with foam where it meets whoever is swimming in it."""
    n, k = 26, 72
    r = np.linspace(0.0, 1.0, n + 1)
    a = np.linspace(0, 2 * np.pi, k + 1)
    x, z = r[:, None] * np.sin(a) * rx, r[:, None] * np.cos(a) * rz
    p = np.stack([x, np.zeros_like(x), z], axis=2).reshape(-1, 3).astype(F)
    far = r[:, None] * np.ones_like(a)
    h = 0.006 * np.sin(far * 34) * (1 - far * 0.5) + 0.02 * noise(p, 8, 3).reshape(far.shape)
    edge = np.clip((1 - far) / 0.16, 0, 1)
    y = 0.052 * edge * (2 - edge) + h * edge
    p = np.stack([x, y, z], axis=2)
    normal = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)) + vec((0, 1e-6, 0)))
    normal = np.where(normal[..., 1:] .sum(axis=2, keepdims=True) * 0 + normal[..., 1:2] < 0, -normal, normal)
    i, j = np.meshgrid(np.arange(n), np.arange(k), indexing="ij")
    q = (i * (k + 1) + j).ravel()
    f = np.concatenate([np.stack([q, q + k + 1, q + 1], 1), np.stack([q + k + 1, q + k + 2, q + 1], 1)])
    m.solid("root", Mat("#3c6470", rough=0.05, metal=0.1, fuzz=0), Solid(p.reshape(-1, 3).astype(F), normal.reshape(-1, 3).astype(F), f))
    g = np.random.default_rng(8)
    for i in range(170):
        b_, w, q = g.uniform(0, 6.283), 0.97 + g.normal(0, 0.028), g.uniform(0.003, 0.0105)
        m.solid("root", FROTH, sphere((q * 1.4, q * 0.7, q * 1.2), 5).moved((math.sin(b_) * rx * w, 0.01 + 0.05 * max(0.0, 1 - w) * 6, math.cos(b_) * rz * w)))


@toy
def parasaurolophus() -> Model:
    skin, dark, pale = scaly("#8c6a54", 0.5), scaly("#4c3228", 0.5), scaly("#d0b490", 0.5)
    b = _theropod("parasaurolophus", skin, dark, pale, open_=0, biped=0.5, snout=0.92)
    m, c = b.m, b.c
    m.solids = [(bone, mat, s) for bone, mat, s in m.solids if mat is not IVORY]  # A plant eater has no fangs.
    crest = m.clay(k=0.02, detail=110, tris=2600, joint=0.01)
    crest.exact = False
    red, cream = Mat("#a8341c", rough=0.45, fuzz=0, stuff="leather"), Mat("#d8a868", rough=0.45, fuzz=0, stuff="leather")
    crest.tube("head", [tuple(b.on_head(0, 0.03, 0.1)), tuple(b.on_head(0, 0.075, 0.02)), tuple(b.on_head(0, 0.13, -0.1)), tuple(b.on_head(0, 0.145, -0.22)), tuple(b.on_head(0, 0.115, -0.32))], [0.024, 0.04, 0.036, 0.031, 0.02], skin, 18)
    crest.cut(lambda p: 0.026 - np.abs(p[:, 0]) + 0.004, 0.014)
    crest.weather(0.005, 20, 3, 3, True)
    crest.patch(lambda p: 0.045 + ((p - b.skull) @ b.tilt)[:, 2] + 0.03 * noise(p, 12, 4), red)
    crest.patch(lambda p: 0.012 + 0.012 * np.cos(((p - b.skull) @ b.tilt)[:, 2] * 86) + 0.02 * noise(p, 14, 6), cream)
    # A broad bill like a duck's.
    bill = m.clay(k=0.02, detail=70, tris=1200, joint=0.006)
    bill.ball("head", tuple(b.on_head(0, -0.03, 0.2)), (0.054, 0.017, 0.045), horn("#4c4034", 0.4), (18, 0, 0))
    bill.ball("head", tuple(b.on_head(0, -0.01, 0.17)), (0.04, 0.03, 0.04), horn("#4c4034", 0.4), k=0.02)
    _spine(c, m, 0.12, -0.66, 26, 0.018, dark)
    toot = m.bone("toot", tuple(b.on_head(0, 0.12, -0.33)), "head")
    puff = m.clay(k=0.03, detail=60, tris=1400, joint=0.01)
    end = b.on_head(0, 0.13, -0.33)
    for i in range(9):  # Its breath, on a cool morning.
        t = i / 8
        puff.ball(toot, tuple(end + vec((0.03 * math.sin(i * 2.3), 0.05 + 0.2 * t, -0.03 - 0.09 * t + 0.02 * math.cos(i * 1.7)))), 0.022 + 0.04 * t, Mat("#e8e8e4", rough=1, fuzz=1, stuff="vapour"))
    m.only("b", toot)
    m.pose("b", head=(-22, 0, 0), armL=(-30, 0, 20), armR=(-30, 0, -20), tail1=(0, 20, 0))
    return m


@toy
def volcano() -> Model:
    m = Model("volcano", yaw=0)
    body = m.bone("body", (0, 0.0, 0))
    m.bone("torso", (0, 0, 0), body)
    m.bone("head", (0, 0.35, 0), body)
    rock, ash = Mat("#5c4840", rough=0.92, fuzz=0, stuff="rock"), Mat("#38302e", rough=0.95, fuzz=0, stuff="rock")
    turf, lava = Mat("#4c6028", rough=0.95, fuzz=0.4, stuff="moss"), Mat("#e8541c", rough=0.7, glow=0.85, fuzz=0, stuff="ember")
    c = m.clay(k=0.06, detail=180, tris=11500)
    c.exact = False
    b = Build(m, c, vec((0, 0.26, 0.05)), np.eye(3, dtype=F))
    c.limb("torso", (0, 0.02, 0), (0, 0.54, 0), 0.43, 0.15, rock)
    c.ball("torso", (0, 0.2, 0.2), (0.27, 0.19, 0.16), rock, k=0.1)
    for s in (-1, 1):
        c.ball("torso", (s * 0.095, 0.36, 0.235), (0.07, 0.026, 0.05), rock, (0, 0, s * -8), k=0.05)
    c.ball("torso", (0, 0.245, 0.36), (0.045, 0.05, 0.035), rock, k=0.04)
    flat = lambda p: d_ball(p, (0, 0.24, 0.36), (0.27, 0.15, 0.12))  # noqa: E731
    gully = lambda p: np.arctan2(p[:, 0], p[:, 2])  # noqa: E731
    calm = lambda p: np.clip(flat(p) / 0.06, 0.16, 1)  # noqa: E731
    c.bumps.append(lambda p: calm(p) * (0.03 * np.sin(gully(p) * 11 + 3 * noise(p, 3, 2)) * np.clip(1 - p[:, 1] * 1.5, 0.1, 1) * np.clip(p[:, 1] * 8, 0, 1) + 0.05 * noise(p, 6, 4, 4, True)))
    c.cut(lambda p: p[:, 1], 0.01)
    c.cut(lambda p: 0.63 + 0.05 * noise(p, 8, 3) - p[:, 1], 0.02)
    c.cut(lambda p: d_ball(p, (0, 0.66, 0), (0.125, 0.12, 0.12)), 0.02)
    c.patch(lambda p: 0.47 - p[:, 1] + 0.16 * noise(p, 7, 3), ash, on="torso")
    c.patch(lambda p: p[:, 1] - 0.13 + 0.14 * noise(p, 7, 5) + 0.06 * np.sin(gully(p) * 11 + 3 * noise(p, 3, 2)) * -1 - 0.4 * np.clip(0.02 - flat(p), -1, 0.0) * 0, turf, on="torso")

    def molten(p: np.ndarray) -> np.ndarray:  # Two streams wander down between the ridges, well away from the eyes.
        d = d_ball(p, (0, 0.63, 0), (0.135, 0.075, 0.13))
        for a0, low, seed in ((1.22, 0.16, 1), (-1.35, 0.26, 2), (2.7, 0.3, 3), (0.12, 0.47, 4)):
            a = gully(p) - a0 - 0.22 * np.sin(p[:, 1] * 15 + seed) - 0.5 * noise(p, 6, seed)
            a = (a + np.pi) % (2 * np.pi) - np.pi
            d = np.minimum(d, np.maximum(np.abs(a) * 0.3 - 0.018 - 0.05 * np.clip(p[:, 1] - 0.45, 0, 1), low - p[:, 1]))
        return d

    c.patch(lambda p: molten(p) - 0.014 + 0.02 * noise(p, 18, 2), Mat("#1c1614", rough=0.9, fuzz=0, stuff="rock"), on="torso")
    c.patch(lambda p: molten(p) + 0.014 * noise(p, 22, 6), lava, on="torso")
    m.solid("torso", lava, cylinder(0.105, 0.004, 0.001, 24).moved((0, 0.572, 0)))
    visage(b, 0.092, 0.05, 0.034, Mat("#665048", rough=0.9, fuzz=0, stuff="rock"), Mat("#241c1a", rough=0.9, fuzz=0, stuff="rock"), look=("soft", "wide"), iris="#a85c1c", side=8, mouth_y=-0.085, mouth=0.085, bone="torso")
    g = np.random.default_rng(3)
    for i in range(46):
        a, q = g.uniform(0, 6.283), g.uniform(0.86, 1.12)
        s = g.uniform(0.008, 0.028)
        m.solid("torso", rock, sphere((s, s * 0.7, s * 0.9), 6).moved((math.sin(a) * 0.46 * q, s * 0.4, math.cos(a) * 0.42 * q), (g.uniform(0, 90), g.uniform(0, 90), 0)).toned(float(g.uniform(0.7, 1.3))))
    spots = scatter(520, 0.52, 0.47, 5)
    ring_at = np.hypot(spots[:, 0] / 0.52, spots[:, 2] / 0.47)
    spots = spots[(ring_at > 0.8) & (ring_at < 1.02)]
    m.solid("torso", leafy("#5c7830"), blades(spots.astype(F), g.uniform(0.02, 0.05, len(spots)).astype(F), 0.0042, 0.4, 3))
    smoke, fire = m.bone("smoke", (0, 0.68, 0), body), m.bone("fire", (0, 0.6, 0), body)
    puff = m.clay(k=0.05, detail=80, tris=2600, joint=0.01)
    for i in range(16):
        t = i / 15
        puff.ball(smoke, (0.04 * math.sin(i * 2.1) * (1 + t) + 0.07 * t, 0.66 + 0.32 * t, 0.03 * math.cos(i * 1.6)), 0.05 + 0.055 * math.sin(min(1, t * 1.3) * 2.2), Mat("#a49c98", rough=1, fuzz=1, stuff="vapour"))
    for i in range(100):  # A fountain of lava, breaking into drops.
        a, u = i * 2.4, g.random()
        out, up = 0.04 + 0.3 * u, 0.3 * g.uniform(0.5, 1.15)
        t = g.uniform(0.2, 1.0)
        p = vec((math.sin(a) * out * t, 0.6 + up * 4 * t * (1 - t * 0.62) * 0.62, math.cos(a) * out * t * 0.8))
        d = unit(vec((math.sin(a) * out, up * 2.5 * (1 - 1.24 * t), math.cos(a) * out * 0.8)))
        s = g.uniform(0.006, 0.018) * (1.2 - 0.5 * t)
        m.solid(fire, Mat(("#ff8a2c", "#ffc05c", "#f0541c")[i % 3], rough=0.6, glow=0.95, fuzz=0), rod([p - d * s * 2.6, p, p + d * s * 1.6], [s * 0.25, s, s * 0.4], 6, 5))
    core = m.clay(k=0.03, detail=60, tris=900, joint=0.01)
    core.tube(fire, [(0, 0.57, 0), (0.01, 0.72, 0), (-0.005, 0.86, 0)], [0.085, 0.045, 0.012], Mat("#ffb04c", rough=0.6, glow=0.95, fuzz=0, stuff="ember"), 10)
    core.weather(0.03, 14, 3, 3)
    m.only("a", smoke)
    m.only("b", fire)
    m.pose("b", torso=dict(s=(1.04, 0.95, 1.04)))
    return m
