"""Everything the cast shares that is not anatomy: people, wheels, metal, glass, water and faces in things that have none."""
from __future__ import annotations

from anatomy import *  # noqa: F403

# --- what things are made of ---------------------------------------------------------------------


def paintwork(hex: str, rough: float = 0.24) -> Mat:
    """Coach paint: glossy, with the odd scratch."""
    return Mat(hex, rough=rough, fuzz=0, stuff="metal")


def steel(hex: str = "#a8acb0", rough: float = 0.34) -> Mat:
    return Mat(hex, rough=rough, metal=0.92, fuzz=0, stuff="metal")


def timber(hex: str = "#9a7048", along: str = "y", rough: float = 0.62) -> Mat:
    return Mat(hex, rough=rough, fuzz=0, stuff="wood", along=along)


def boards(hex: str = "#9a7048", along: str = "y", rough: float = 0.75) -> Mat:
    return Mat(hex, rough=rough, fuzz=0, stuff="planks", along=along)


def fabric(hex: str, rough: float = 0.92) -> Mat:
    return Mat(hex, rough=rough, fuzz=0.45, stuff="cloth")


def knitted(hex: str) -> Mat:
    return Mat(hex, rough=0.95, fuzz=0.7, stuff="knit")


def hidebound(hex: str, rough: float = 0.5) -> Mat:
    return Mat(hex, rough=rough, fuzz=0, stuff="leather")


def render(hex: str) -> Mat:
    """Plaster on a wall."""
    return Mat(hex, rough=0.92, fuzz=0, stuff="plaster")


GLASS = Mat("#3c4c54", rough=0.04, metal=0.12, fuzz=0)
RUBBER = Mat("#232224", rough=0.82, fuzz=0, stuff="leather")
STEEL = steel()
CHROME = steel("#d4d6d8", 0.12)
IRON = steel("#3c3c3e", 0.5)
GOLD = steel("#d0a044", 0.24)
BRASS = steel("#b8924a", 0.32)
LAMP = Mat("#fff2d0", rough=0.08, glow=0.42, fuzz=0)
WATER = Mat("#a8c0c4", rough=0.03, metal=0.15, fuzz=0)
FROTH = Mat("#eef4f4", rough=0.7, fuzz=0.3, stuff="fleece")
MUD = Mat("#5c4028", rough=0.95, fuzz=0, stuff="soil")


# --- wheels --------------------------------------------------------------------------------------


def wheel(m: Model, name: str, at: Vec, r: float, wide: float, parent: str = "body", hub: Mat | None = None, tyre: Mat | None = None, axis: str = "x", nuts: int = 6, deep: float = 0.35, tread: bool = True) -> None:
    """A rubber tyre with a tread, on a steel rim with nuts. It turns about the x axis."""
    b = m.bone(name, at, parent)
    rubber = tyre or RUBBER
    m.solid(b, rubber, lathe([(r * 0.6, -wide * 0.9), (r * 0.74, -wide), (r * 0.9, -wide * 0.96), (r * 0.975, -wide * 0.8), (r, -wide * 0.5), (r, wide * 0.5), (r * 0.975, wide * 0.8), (r * 0.9, wide * 0.96), (r * 0.74, wide), (r * 0.6, wide * 0.9)], 34, 50, axis).moved(at))
    for i in range(30 if tread else 0):
        a = i / 30 * 2 * math.pi
        for s in (-1, 1):
            m.solid(b, rubber, block((wide * 0.4, r * 0.014, r * 0.042), 0, 0).moved(vec(at) + vec((s * wide * 0.46, math.cos(a) * r * 1.0, math.sin(a) * r * 1.0)), (math.degrees(a), 0, 0)))
    rim = hub or steel("#b8bcc0", 0.3)
    for s in (-1, 1):
        m.solid(b, rim, lathe([(0, 0), (r * 0.16, 0), (r * 0.2, -wide * deep * 0.3), (r * 0.42, -wide * deep), (r * 0.52, -wide * deep * 0.4), (r * 0.56, 0), (r * 0.63, wide * 0.02), (r * 0.64, -wide * 0.2)][::-1] if s < 0 else [(r * 0.64, -wide * 0.2), (r * 0.63, wide * 0.02), (r * 0.56, 0), (r * 0.52, -wide * deep * 0.4), (r * 0.42, -wide * deep), (r * 0.2, -wide * deep * 0.3), (r * 0.16, 0), (0, 0)], 26, 35, axis).moved(vec(at) + vec((s * wide * 0.88, 0, 0)), None, (s, 1, 1)))
        for i in range(nuts):
            a = i * 2 * math.pi / nuts
            m.solid(b, CHROME, cylinder(r * 0.036, wide * 0.09, 0.002, 6, "x").moved(vec(at) + vec((s * wide * 0.88, math.cos(a) * r * 0.29, math.sin(a) * r * 0.29)) - vec((s * wide * deep * 0.55, 0, 0))))


# --- earth and water -----------------------------------------------------------------------------


def drops(m: Model, bone: str, spots: Sequence[Vec], r: float, mat: Mat = WATER) -> None:
    """Splashes and tears."""
    for x, y, z in spots:
        m.solid(bone, mat, lathe([(0, -r), (r * 0.62, -r * 0.8), (r * 0.98, -r * 0.2), (r * 0.8, r * 0.4), (r * 0.34, r * 1.2), (0, r * 1.9)], 12, 80).moved((x, y, z)))


def mound(m: Model, mat: Mat = MUD, r: float = 0.34, high: float = 0.13, bone: str = "root", hole: float = 0) -> Clay:
    """A heap of crumbled earth."""
    c = m.clay(k=0.04, detail=110, tris=3600, joint=0.01)
    c.ball(bone, (0, 0.0, 0), (r, high, r * 0.82), mat)
    g = np.random.default_rng(int(r * 1000))
    for i in range(26):
        a, q = i * 2.4, r * g.uniform(0.25, 1.06)
        c.ball(bone, (math.sin(a) * q, high * max(0, 1 - (q / r) ** 2) * 0.9, math.cos(a) * q * 0.82), r * g.uniform(0.05, 0.13), mat, k=0.012)
    c.weather(0.022, 11, 3, 4)
    c.cut(lambda p: p[:, 1], 0.004)
    if hole:
        c.cut(lambda p: d_ball(p, (0, high * 1.1, 0), (hole, high * 0.8, hole * 0.8)), 0.03)
    for i in range(70):
        a, q = g.uniform(0, 6.28), r * g.uniform(0.5, 1.3)
        s = g.uniform(0.005, 0.018)
        m.solid(bone, mat, sphere((s, s * 0.75, s), 6).moved((math.sin(a) * q, max(0.0, high * (1 - (q / r) ** 2)) + s * 0.4, math.cos(a) * q * 0.82)).toned(g.uniform(0.7, 1.4)))
    return c


# --- faces on things -----------------------------------------------------------------------------


def visage(b: Build, x: float, y: float, r: float, skin: Mat, crease: Mat, *, look: tuple[str, str] = ("open", "open"), iris: str = "#5a3c20", side: float = 8, mouth_y: float = -0.1, mouth: float = 0.07, speaks: str | None = "b", bone: str = "head", white: str = "#e8e0d4", one: int = 0) -> None:
    """A gentle face, carved out of whatever the thing is made of: eyes with heavy lids, and a mouth that is only a fold."""
    m, c = b.m, b.c
    eyes(b, x, y, r, side=side, iris=iris, white=white, pupil=26, ring=50, lid=skin, rim=crease, look=look, out=0.34, bone=bone, one=one)
    at = b.skull

    def fold(p: np.ndarray) -> np.ndarray:
        q = p - at
        line = np.abs(q[:, 1] - mouth_y - 0.55 * q[:, 0] ** 2 / mouth) - 0.007 * np.clip(1.1 - np.abs(q[:, 0]) / mouth, 0, 1)
        return np.maximum(np.maximum(line, np.abs(q[:, 0]) - mouth), -q[:, 2])

    c.patch(fold, crease)
    if speaks:
        p, n = c.hit(at + vec((0, mouth_y, 2)), (0, 0, -1))
        o = m.bone("mouth_open", tuple(p), bone)
        f = facing(n)
        m.solid(o, crease, sphere((mouth * 0.62, mouth * 0.56, mouth * 0.14), 22).moved(p, f))
        m.solid(o, Mat("#3c1c14", rough=0.6, fuzz=0), sphere((mouth * 0.5, mouth * 0.44, mouth * 0.13), 20).moved(p + n * mouth * 0.05, f))
        m.solid(o, skin, ring(1, 0.17, 30, 9, "z").moved(p + n * mouth * 0.04, f, (mouth * 0.6, mouth * 0.54, mouth * 0.5)))
        if speaks in ("a", "b"):
            m.only(speaks, o)


# --- people --------------------------------------------------------------------------------------


def tresses(hex: str, long: float = 0.05) -> Mat:
    return Mat(hex, rough=0.46, fuzz=0.1, stuff="tress", hair=long)


def flesh_(hex: str) -> Mat:
    return Mat(hex, rough=0.5, fuzz=0.16, stuff="face")


def layer(b: Build, mat: Mat, thick: float, region: Callable[[np.ndarray], np.ndarray], low: Vec, high: Vec, *, bone: str = "torso", over: Clay | None = None, soft: float = 0.0014, detail: int = 110, tris: int = 1500) -> Clay:
    """Something worn on top of something else, following every fold of it. `region` is negative where there is cloth."""
    under = over or b.clothes
    c = b.m.clay(k=0.004, detail=detail, tris=tris, joint=0.012)
    c.exact = False
    c._add([(bone, mat, lambda p: under.distance(p) - thick)], None, low, high)
    c.cut(lambda p: -region(p), soft)
    lo, hi = vec(low), vec(high)
    c.cut(lambda p: np.minimum((p - lo).min(axis=1), (hi - p).min(axis=1)), soft)
    c.cut(lambda p: under.distance(p) + 0.006, 0.001)
    return c


def person(name: str, *, skin: str = "#d8a07c", hair: str = "#3c281c", iris: str = "#4a3420", top: Mat, sleeve: Mat | None = None, legs: Mat, shoes: Mat, hands: Mat | None = None, yaw: float = 18, style: str = "short", long_coat: bool = False, hat: float | None = None, look: tuple[str, str] = ("open", "open"), speaks: str | None = "b", frown: bool = False, stout: float = 1.0, bulk: float = 1.0, bend: tuple[float, float] = (19, 19), inward: float = 0.0) -> Build:
    """Somebody about ten years old: a head one fifth of their height, clothes with folds in them, and hair that is really hair."""
    flesh = flesh_(skin)
    m = Model(name, yaw=yaw)
    trunk = m.bone("body", (0, 0.42, 0))
    torso = m.bone("torso", (0, 0.44, 0), trunk)
    head_ = m.bone("head", (0, 0.765, 0), trunk)
    c = m.clay(k=0.03, detail=150, tris=5600, joint=0.014)
    # Clothes hang from the shoulders and gather at the waist.
    c.limb(torso, (0, 0.49, 0), (0, 0.68, 0), 0.088 * stout, 0.092 * stout, top, k=0.04)
    c.ball(torso, (0, 0.7, 0), (0.118 * stout, 0.05, 0.068), top, k=0.035)
    c.ball(torso, (0, 0.5, 0.0), (0.1 * stout, 0.075, 0.086 * stout), top, k=0.03)
    if long_coat:  # The skirt of a coat hangs free of the legs.
        d = m.clay(k=0.02, detail=110, tris=2600, joint=0.012)
        d.limb(torso, (0, 0.52, 0), (0, 0.4, 0), 0.1 * stout, 0.118 * stout, top)
        d.limb(torso, (0, 0.4, 0), (0, 0.3, 0), 0.118 * stout, 0.134 * stout, top)
        d.exact = False
        hang = lambda p: 0.0075 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 8 + 1) * np.clip((0.47 - p[:, 1]) * 7, 0, 1) + 0.005 * noise(p * vec((1, 0.45, 1)), 15, 5, 2, True)  # noqa: E731
        d.bumps.append(hang)
        d.cut(lambda p: p[:, 1] - 0.325, 0.004)
        d.cut(lambda p: np.minimum(d_limb(p, (0, 0.46, 0), (0, 0.4, 0), 0.109 * stout, 0.118 * stout), d_limb(p, (0, 0.4, 0), (0, 0.27, 0), 0.118 * stout, 0.138 * stout)) + hang(p) + 0.0085, 0.003)
    c.bumps.append(lambda p: 0.0075 * noise(p * vec((1, 0.55, 1)), 13, 5, 3, True) + 0.004 * np.sin(p[:, 1] * 95 + 4 * noise(p, 9, 2)) * np.exp(-(((p[:, 1] - 0.25) / 0.03) ** 2)) + 0.004 * np.sin(p[:, 1] * 110 + 4 * noise(p, 8, 3)) * np.exp(-(((p[:, 1] - 0.115) / 0.02) ** 2)))
    palms: dict[str, np.ndarray] = {}
    for (s, t), flex in zip(LR, bend):
        a = m.bone(f"arm{t}", (s * 0.112 * stout, 0.7, 0), trunk)
        arm = m.clay(k=0.02, detail=74, tris=1700, joint=0.012)
        cloth = sleeve or top
        elbow = vec((s * (0.112 * stout + 0.045), 0.57, -0.006))
        way = turn((0, -s * inward, s * 2)) @ turn((-flex, 0, 0))  # The forearm, the wrist and the hand all follow the elbow.
        put = lambda x, y, z: tuple(elbow + way @ vec((x, y, z)))  # noqa: E731
        arm.limb(a, (s * 0.112 * stout, 0.7, 0), tuple(elbow), 0.042 * bulk, 0.034 * bulk, cloth)
        arm.limb(a, tuple(elbow), put(0, -0.122, 0), 0.034 * bulk, 0.029 * bulk, cloth)
        arm.bumps.append(lambda p, elbow=elbow: 0.007 * bulk * noise(p * vec((1, 0.7, 1)), 18, 8, 3, True) + 0.0035 * np.sin((p[:, 1] + p[:, 2]) * 130 + 4 * noise(p, 12, 3)) * np.exp(-((np.linalg.norm(p - elbow, axis=1) / 0.045) ** 2)))
        arm.exact = False
        hand = m.clay(k=0.01, detail=60, tris=900, joint=0.008)
        glove, big = hands or flesh, 1.22 if hands else 1.0
        hand.limb(a, put(0, -0.118, 0), put(s * 0.002, -0.152, 0.002), 0.017 * big, 0.019 * big, glove)
        hand.ball(a, put(s * 0.002, -0.164, 0.004), (0.014 * big, 0.024, 0.021 * big), glove, tuple(angles(way)))
        for i in range(4):  # Fingers curl in, the way they do when nobody is thinking about them.
            zz = (i - 1.5) * 0.0098 * big
            hand.limb(a, put(s * 0.004, -0.182, 0.006 + zz), put(-s * 0.002, -0.202 + 0.003 * abs(i - 1), 0.009 + zz), 0.0064 * big, 0.0058 * big, glove, k=0.003)
            hand.limb(a, put(-s * 0.002, -0.202 + 0.003 * abs(i - 1), 0.009 + zz), put(-s * 0.013, -0.209 + 0.003 * abs(i - 1), 0.01 + zz), 0.0058 * big, 0.005 * big, glove, k=0.002)
        hand.limb(a, put(s * 0.002, -0.16, 0.018 * big), put(-s * 0.006, -0.182, 0.032 * big), 0.0075 * big, 0.006 * big, glove, k=0.004)
        palms[t] = vec(put(-s * 0.016, -0.18, 0.006))
        g = m.bone(f"leg{t}", (s * 0.05 * stout, 0.44, 0), trunk)
        knee, ankle = (s * 0.056, 0.245, 0.012), (s * 0.056, 0.075, -0.008)
        c.limb(g, (s * 0.05 * stout, 0.44, 0), knee, 0.062 * stout, 0.044 * bulk, legs, k=0.02)
        c.limb(g, knee, ankle, 0.044 * bulk, 0.039 * bulk, legs, k=0.014)
        boot = m.clay(k=0.014, detail=60, tris=900, joint=0.008)
        boot.limb(g, (s * 0.056, 0.1, -0.008), (s * 0.057, 0.04, -0.006), 0.036, 0.033, shoes)
        boot.ball(g, (s * 0.059, 0.032, 0.036), (0.034, 0.032, 0.056), shoes)
        boot.cut(lambda p: p[:, 1] - 0.012, 0.003)
        m.solid(g, Mat("#2a221c", rough=0.8, fuzz=0, stuff="leather"), sphere((0.0345, 0.014, 0.062), 16).moved((s * 0.0585, 0.009, 0.028)))
    b = Build(m, m.clay(k=0.02, detail=176, tris=8600, joint=0.01), vec((0, 0.875, 0.01)), np.eye(3, dtype=F))
    b.palms, b.clothes = palms, c
    f = b.c
    f.exact = False
    f.limb(torso, (0, 0.71, -0.006), (0, 0.8, -0.006), 0.034, 0.032, flesh, k=0.02)
    f.ball(head_, (0, 0.893, -0.006), (0.0765, 0.083, 0.09), flesh)
    f.ball(head_, (0, 0.848, 0.022), (0.0605, 0.058, 0.06), flesh, k=0.04)
    f.ball(head_, (0, 0.822, 0.034), (0.043, 0.03, 0.04), flesh, k=0.03)
    f.ball(head_, (0, 0.8065, 0.0585), (0.0175, 0.0125, 0.0145), flesh, k=0.022)
    for s in (-1, 1):
        f.ball(head_, (s * 0.036, 0.8465, 0.056), (0.0225, 0.0205, 0.0185), flesh, k=0.022)
        f.limb(head_, (s * 0.012, 0.8965, 0.08), (s * 0.044, 0.8985, 0.066), 0.0085, 0.0075, flesh, k=0.022)
        f.cut(lambda p, s=s: d_ball(p, (s * 0.0305, 0.8765, 0.0985), (0.0205, 0.0125, 0.0145)), 0.014)
        ear_ = m.clay(k=0.004, detail=60, tris=520, joint=0.004)
        ear_.exact = False
        ear_.ball(head_, (s * 0.0785, 0.8705, -0.006), (0.0065, 0.0235, 0.0145), flesh, (0, s * 22, s * 8))
        ear_.ball(head_, (s * 0.0745, 0.853, 0.0), (0.0055, 0.0075, 0.0062), flesh)
        ear_.cut(lambda p, s=s: d_ball(p, (s * 0.0865, 0.8735, -0.0015), (0.0065, 0.0155, 0.0088)), 0.003)
        ear_.blush(lambda p: d_ball(p, (s * 0.08, 0.87, 0), 0.02), mix(skin, "#a83c34", 0.4), 0.6, 0.02)
    f.limb(head_, (0, 0.8855, 0.0795), (0, 0.8625, 0.0945), 0.0052, 0.0082, flesh, k=0.013)
    f.ball(head_, (0, 0.8605, 0.0965), (0.0092, 0.0086, 0.0088), flesh, k=0.007)
    for s in (-1, 1):
        f.ball(head_, (s * 0.0092, 0.8578, 0.0905), (0.0062, 0.0058, 0.0075), flesh, k=0.0045)
        f.ball(head_, (s * 0.0065, 0.8385, 0.0832), (0.0112, 0.0042, 0.0072), flesh, k=0.0045)
    f.ball(head_, (0, 0.8287, 0.0812), (0.0136, 0.0053, 0.0078), flesh, k=0.0045)
    droop = -1 if frown else 1
    line = []
    for x in np.linspace(-0.0205, 0.0205, 13):  # Where the lips meet.
        y = 0.8337 + droop * 5.2 * x * x - 0.0009 * math.cos(x * 420) * (abs(x) < 0.0085)
        p, n = f.hit((x, y, 1), (0, 0, -1))
        line.append(p - n * 0.0004)
    m.solid(head_, Mat(mix(skin, "#3c0c10", 0.78), rough=0.6, fuzz=0), rod([tuple(p) for p in line], [0.0003, 0.0009, 0.0011, 0.0011, 0.0009, 0.0003], 6, 24))
    for s in (-1, 1):
        p, n = f.hit(vec((s * 0.0052, 0.846, 0.112)), unit(vec((0, 0.62, -0.78))))
        m.solid(head_, Mat(mix(skin, "#1c0808", 0.85), rough=0.8, fuzz=0), sphere((0.0026, 0.0017, 0.0008), 8).moved(p, facing(n)))
    rosy = mix(skin, "#c03c3c", 0.5)
    f.blush(lambda p: np.min([d_ball(p, (s * 0.0062, 0.8385, 0.0855), (0.0118, 0.0044, 0.012)) for s in (-1, 1)] + [d_ball(p, (0, 0.8287, 0.085), (0.0138, 0.0052, 0.012))], axis=0), mix(skin, "#a83440", 0.5), 0.85, 0.0032)
    f.blush(lambda p: np.min([d_ball(p, (s * 0.046, 0.849, 0.062), 0.017) for s in (-1, 1)], axis=0), rosy, 0.5, 0.034)
    f.blush(lambda p: d_ball(p, (0, 0.86, 0.1), 0.008), rosy, 0.4, 0.018)
    f.blush(lambda p: np.min([d_ball(p, (s * 0.031, 0.877, 0.075), (0.019, 0.013, 0.02)) for s in (-1, 1)], axis=0), mix(skin, "#6c3428", 0.42), 0.45, 0.014)
    eyes(b, 0.0305, 0.0012, 0.0146, side=6, iris=iris, white="#dcd6cc", pupil=21, ring=47, lid=flesh, rim=Mat(mix(skin, "#2c100c", 0.72), rough=0.5, fuzz=0), look=look, out=0.3, clay_=f)
    tilt = 0.0045 if frown else 0.0
    for s in (-1, 1):
        q = [f.hit((s * x, y, 1), (0, 0, -1))[0] for x, y in ((0.0145, 0.8995 + tilt), (0.03, 0.9045), (0.0475, 0.8985 - tilt * 0.6))]
        m.solid(head_, Mat(mix(hair, skin, 0.22), rough=0.8, fuzz=0.2, stuff="tress"), rod([tuple(p + vec((0, 0, 0.0002))) for p in q], [0.0013, 0.0024, 0.0007], 6, 10))
    if speaks:
        o = m.bone("mouth_open", (0, 0.829, 0.084), head_)
        m.solid(o, Mat("#4a1816", rough=0.4, fuzz=0), sphere((0.0145, 0.0125, 0.0052), 16).moved((0, 0.8285, 0.0835)))
        m.solid(o, IVORY, sphere((0.0112, 0.0032, 0.0052), 12).moved((0, 0.8365, 0.0848)))
        m.solid(o, flesh_(mix(skin, "#a83440", 0.45)), ring(1, 0.17, 22, 8, "z").moved((0, 0.8285, 0.0842), None, (0.0158, 0.0138, 0.013)))
        if speaks in ("a", "b"):
            m.only(speaks, o)
    if style != "none":
        add_hair(b, hair, style, hat)
    return b


def add_hair(b: Build, hex: str, style: str, hat: float | None = None) -> None:
    """A scalp of hair, cut to a style. `hat` is how high it may go before it meets a hat."""
    m = b.m
    curly = style == "curly"
    mat = wool(hex, 0.024) if curly else tresses(hex, {"short": 0.042, "bun": 0.05, "plaits": 0.05, "long": 0.09}.get(style, 0.04))
    h = m.clay(k=0.02, detail=110, tris=2600, joint=0.008)
    h.exact = False
    grow = 0.006 if curly else 0.0
    h.ball("head", (0, 0.8975, -0.01), (0.0805 + grow, 0.0845 + grow, 0.0915 + grow), mat)
    if style == "short":
        h.ball("head", (0.014, 0.963, 0.042), (0.046, 0.017, 0.036), mat, (0, 0, -8))
    elif curly:
        h.weather(0.016, 24, 5, 2)
    elif style == "bun":
        h.ball("head", (0, 0.982, -0.052), 0.031, mat, k=0.008)
        m.solid("head", fabric("#7c2c28"), ring(0.0265, 0.0042, 20, 8).moved((0, 0.965, -0.045), (-34, 0, 0)))
    elif style == "plaits":
        for s, _ in LR:
            for i in range(10):
                h.ball("head", (s * (0.079 + 0.0045 * math.sin(i * 1.57) + 0.0022 * i), 0.85 - i * 0.0175, 0.012 + 0.0045 * (i % 2)), (0.0135 - i * 0.0004, 0.0125, 0.0125 - i * 0.0004), mat, k=0.004)
            m.solid("head", fabric("#a83a34"), ring(0.0105, 0.0032, 16, 7).moved((s * 0.099, 0.686, 0.014)))
    elif style == "long":
        h.ball("head", (0, 0.83, -0.045), (0.078, 0.1, 0.05), mat, k=0.03)
    # The hairline: round the forehead, in front of the ears and down to the nape.
    h.cut(lambda p: np.maximum(d_ball(p, (0, 0.846, 0.1), (0.0685, 0.0745, 0.086)), p[:, 1] - 0.9285 + 0.004 * np.sin(p[:, 0] * 130)), 0.008)
    low = {"short": 0.846, "curly": 0.846, "bun": 0.85}.get(style, 0.0)
    if low:
        h.cut(lambda p: p[:, 1] - low + 0.024 * np.clip(-p[:, 2] / 0.09, -0.4, 1), 0.006)
    crown = vec((0.012, 0.985, -0.035))
    if style == "short":  # Cut above the eyebrows.
        h.mow(lambda p: np.maximum(0.02 - p[:, 2], p[:, 1] - 0.965), 0.42, 0.03)
    if hat:
        h.cut(lambda p: hat - p[:, 1], 0.004)
        h.mow(lambda p: hat - 0.03 - p[:, 1], 0.35, 0.02)
    if style == "bun":  # Drawn back and up.
        h.trim((0, 0.982, -0.052), 0.033, 0.35, 0.01)
        m.comb("head", lambda p: vec((0, 0.985, -0.06)) - p + vec((0, 0.02, 0)))
    elif style == "plaits":  # Parted in the middle, and then down each plait.
        m.comb("head", lambda p: np.where((p[:, 1] < 0.865)[:, None] & (np.abs(p[:, 0]) > 0.055)[:, None], vec((0, -1, 0)), np.stack([np.sign(p[:, 0] + 1e-6) * 0.8, -0.35 - 3 * np.clip(0.95 - p[:, 1], 0, 0.2), (0.0 - p[:, 2]) * 4], axis=1)))
        h.mow(lambda p: 0.024 - np.abs(np.abs(p[:, 0]) - 0.09), 1.0, 0.01)
        for s in (-1, 1):
            h.trim((s * 0.09, 0.77, 0.012), (0.035, 0.085, 0.035), 0.42, 0.01)
    else:
        m.comb("head", lambda p: (p - crown) * vec((1, 1, 1.15)) + vec((0.012, -0.03, 0.02)))


def beard(b: Build, hex: str, long: float = 0.045, moustache: bool = True, full: bool = True) -> None:
    mat = tresses(hex, long)
    c = b.m.clay(k=0.012, detail=80, tris=1300, joint=0.006)
    c.exact = False
    if full:
        c.ball("head", (0, 0.818, 0.036), (0.062, 0.05, 0.05), mat)
        c.cut(lambda p: 0.846 - p[:, 1] + 0.35 * np.abs(p[:, 0]) - 0.02, 0.01)
        c.cut(lambda p: d_ball(p, (0, 0.83, 0.09), (0.024, 0.0105, 0.05)), 0.005)
    if moustache:
        for s in (-1, 1):
            c.limb("head", (s * 0.003, 0.8465, 0.086), (s * 0.025, 0.84, 0.0745), 0.0052, 0.003, mat, k=0.004)


# --- holding things ------------------------------------------------------------------------------


def reach(b: Build, which: str, side: str, target: Vec, twist: float = 0.0) -> Callable[[Vec], np.ndarray]:
    """
    Points an arm so that the palm goes towards a place, in one of the two poses. What comes back turns a place in that pose
    into where to model it, so that a thing can be put into the hand.
    """
    bone = f"arm{side}"
    at, palm = vec(b.m.bones[bone].at), b.palms[side]
    a, d = unit(palm - at), unit(vec(target) - at)
    axis = np.cross(a, d)
    size = float(np.linalg.norm(axis))
    r = about(tuple(axis / size), math.degrees(math.atan2(size, float(a @ d)))) if size > 1e-5 else np.eye(3, dtype=F)
    r = (about(tuple(d), twist) @ r).astype(F)
    b.m.pose(which, **{bone: angles(r)})

    def back(p: Vec) -> np.ndarray:
        return at + r.T @ (vec(p) - at)

    back.turn = r.T  # type: ignore[attr-defined]
    back.palm = at + r @ (palm - at)  # type: ignore[attr-defined]
    return back


# --- shared by several stories -------------------------------------------------------------------

INNER = hide("#c89484", 0.6)


def scarf(m: Model, y: float, r: float, mat: Mat, z: float = 0.0, side: int = 1, flying: bool = False, thick: float = 0.024, bone: str = "body") -> None:
    """Knitted, wound once round the neck, with a fringe on the end."""
    c = m.clay(k=0.012, detail=80, tris=2000, joint=0.02)
    c.ring(bone, (0, y, z), r, thick, mat, rot=(8, 0, 0))
    c.ring(bone, (0, y - thick * 0.8, z + 0.006), r * 1.04, thick * 0.86, mat, rot=(3, 0, 5))
    c.weather(thick * 0.24, 22, 3, 2)
    t = m.bone("tail2" if "tail2" not in m.bones else "scarf", (side * r * 0.6, y, z + r * 0.7), bone)
    end = m.clay(k=0.008, detail=80, tris=1100, joint=0.02)
    if flying:
        path = curve([(-side * r * 0.4, y, z - r * 0.8), (-side * r * 1.6, y + 0.05, z - r * 1.9), (-side * r * 2.6, y + 0.0, z - r * 2.6), (-side * r * 3.3, y + 0.05, z - r * 3.4)], 12)
    else:
        path = curve([(side * r * 0.62, y, z + r * 0.8), (side * r * 0.72, y - 0.07, z + r * 1.02), (side * r * 0.8, y - 0.2, z + r * 1.0)], 10)
    for a, b in zip(path[:-1], path[1:]):
        mid = (a + b) / 2
        way = unit(b - a)
        across = unit(np.cross(way, vec((0.25, 0.1, 1)) if not flying else vec((0.2, 1, 0))))
        frame = np.stack([across, way, np.cross(across, way)], axis=1)
        end.box(t, tuple(mid), (thick * 1.45, float(np.linalg.norm(b - a)) * 0.75, thick * 0.28), thick * 0.26, mat, tuple(angles(frame)))
    tip, way = path[-1], unit(path[-1] - path[-2])
    across = unit(np.cross(way, vec((0.25, 0.1, 1)) if not flying else vec((0.2, 1, 0))))
    for i in range(9):
        p = tip + across * thick * 1.35 * (i - 4) / 4
        m.solid(t, mat, rod([p - way * 0.004, p + way * thick * 1.1 + across * 0.002 * math.sin(i * 3)], [thick * 0.12, thick * 0.08], 5, 2))


def bunny_head(b: Build, fur_: Mat, belly: Mat, look: tuple[str, str], at: Vec, neck: tuple, *, iris: str = "#4c3018", ear_long: float = 0.27, down: float = 10, big: float = 1.0, tip: Mat | None = None) -> None:
    head(b, at, down, (0.069 * big, 0.074 * big, 0.092 * big), (0.128 * big, 0.022, 0.046, 0.029), fur_, wide=1.3, cheek=0.034, neck=neck, k=0.04)
    jaw(b, (0, -0.05, 0.03), (0, -0.056, 0.094 * big), (0.024, 0.0135), belly, open_=11, tongue=0)
    lips(b, -0.043, 0.024, 0.07, smile=0.1, split=0.026)
    nosepad(b, (0, -0.012, 0), (0.0115, 0.0075, 0.008), PINK_NOSE)
    ear(b, (0.026 * big, 0.058 * big, -0.03), ear_long, 0.04, fur_, INNER, shape="long", tilt=9, turn_=30, lean=-12, cup=0.95, hair=0.4, tip=tip)
    whiskers(b, (0.024, -0.03, 0.09), 0.085, count=4)
    eyes(b, 0.05 * big, 0.016, 0.0225 * big, side=54, iris=iris, pupil=34, ring=74, lid=fur_, look=look)


def fire_helmet(m: Model, bone: str, at: Vec, q: float = 1.0) -> None:
    """A firefighter's helmet: ribs over the crown, a brim that is long behind, and a badge. `at` is the middle of the head."""
    put = lambda x, y, z: tuple(vec(at) + vec((x, y, z)) * q)  # noqa: E731
    shell_ = Mat("#c89c1c", rough=0.2, fuzz=0, stuff="leather")
    h = m.clay(k=0.014 * q, detail=120, tris=3600, joint=0.01)
    h.exact = False
    h.ball(bone, at, (0.1 * q, 0.098 * q, 0.114 * q), shell_)
    h.disc(bone, put(0, -0.001, -0.012), 0.132 * q, 0.0042 * q, 0.004 * q, shell_, rot=(9, 0, 0), k=0.02 * q)
    h.cut(lambda p: p[:, 1] - put(0, -0.016, 0)[1] + (p[:, 2] - put(0, 0, -0.012)[2]) * 0.16, 0.003 * q)
    h.cut(lambda p: d_ball(p, put(0, -0.028, 0.002), (0.093 * q, 0.09 * q, 0.105 * q)), 0.003 * q)
    for a in (-0.7, 0, 0.7):
        line = [put(math.sin(a) * 0.1 * math.sin(t) if a else 0.0, 0.1 * math.sin(t) * math.cos(a), 0.116 * math.cos(t)) for t in np.linspace(0.32, 2.8, 9)]
        m.solid(bone, shell_, rod(line, [0.003 * q, 0.0058 * q, 0.006 * q, 0.0058 * q, 0.003 * q], 8, 22))
    shield = blob([(-0.03, 0.02), (-0.016, 0.036), (0, 0.042), (0.016, 0.036), (0.03, 0.02), (0.026, -0.014), (0, -0.034), (-0.026, -0.014)], 26) * q
    mid = vec(put(0, 0.057, 0.104))
    plate = m.clay(k=0.003 * q, detail=60, tris=600, joint=0.004)
    plate.slab(bone, tuple(mid), shield, 0.0035 * q, hidebound("#8c1c14", 0.35), (-24, 0, 0), soft=0.003 * q)
    plate.patch(lambda p: -d_outline(((p - mid) @ turn((-24, 0, 0)))[:, :2], shield) - 0.004 * q, BRASS)
    m.solid(bone, BRASS, *(rod([put(math.sin(a) * 0.003, 0.057 + math.cos(a) * 0.003, 0.109), put(math.sin(a) * 0.014, 0.057 + math.cos(a) * 0.0129, 0.1095 - math.cos(a) * 0.006)], [0.0042 * q, 0.0022 * q], 6, 2) for a in np.arange(8) * math.pi / 4))
