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
WATER = Mat("#7fa8b0", rough=0.05, fuzz=0)
FROTH = Mat("#eef4f4", rough=0.7, fuzz=0.3, stuff="fleece")
MUD = Mat("#5c4028", rough=0.95, fuzz=0, stuff="soil")


# --- wheels --------------------------------------------------------------------------------------


def wheel(m: Model, name: str, at: Vec, r: float, wide: float, parent: str = "body", hub: Mat | None = None, tyre: Mat | None = None, axis: str = "x", nuts: int = 6, deep: float = 0.35) -> None:
    """A rubber tyre with a tread, on a steel rim with nuts. It turns about the x axis."""
    b = m.bone(name, at, parent)
    rubber = tyre or RUBBER
    m.solid(b, rubber, lathe([(r * 0.6, -wide * 0.9), (r * 0.74, -wide), (r * 0.9, -wide * 0.96), (r * 0.975, -wide * 0.8), (r, -wide * 0.5), (r, wide * 0.5), (r * 0.975, wide * 0.8), (r * 0.9, wide * 0.96), (r * 0.74, wide), (r * 0.6, wide * 0.9)], 40, 50, axis).moved(at))
    for i in range(30):
        a = i / 30 * 2 * math.pi
        for s in (-1, 1):
            m.solid(b, rubber, block((wide * 0.4, r * 0.014, r * 0.042), r * 0.006).moved(vec(at) + vec((s * wide * 0.46, math.cos(a) * r * 1.0, math.sin(a) * r * 1.0)), (math.degrees(a), 0, 0)))
    rim = hub or steel("#b8bcc0", 0.3)
    for s in (-1, 1):
        m.solid(b, rim, lathe([(0, 0), (r * 0.16, 0), (r * 0.2, -wide * deep * 0.3), (r * 0.42, -wide * deep), (r * 0.52, -wide * deep * 0.4), (r * 0.56, 0), (r * 0.63, wide * 0.02), (r * 0.64, -wide * 0.2)][::-1] if s < 0 else [(r * 0.64, -wide * 0.2), (r * 0.63, wide * 0.02), (r * 0.56, 0), (r * 0.52, -wide * deep * 0.4), (r * 0.42, -wide * deep), (r * 0.2, -wide * deep * 0.3), (r * 0.16, 0), (0, 0)], 32, 35, axis).moved(vec(at) + vec((s * wide * 0.88, 0, 0)), None, (s, 1, 1)))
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


@dataclass
class Look:
    """How somebody is built and dressed."""

    skin: str = "#d8a07c"
    hair: str = "#3c281c"
    iris: str = "#4a3420"
    beard: bool = False
    old: bool = False


def tresses(hex: str, long: float = 0.05) -> Mat:
    return Mat(hex, rough=0.5, fuzz=0.2, stuff="fur", hair=long)


def person(name: str, *, skin: str = "#d8a07c", hair: str = "#3c281c", iris: str = "#4a3420", top: Mat, sleeve: Mat | None = None, legs: Mat, shoes: Mat, hands: Mat | None = None, yaw: float = 18, style: str = "short", long_coat: bool = False, hat: float | None = None, look: tuple[str, str] = ("open", "open"), speaks: bool = True, frown: bool = False, stout: float = 1.0) -> Build:
    """Somebody about ten years old: a head one fifth of their height, clothes with folds in them, and hair that is really hair."""
    flesh = Mat(skin, rough=0.52, fuzz=0.12, stuff="skin")
    m = Model(name, yaw=yaw)
    trunk = m.bone("body", (0, 0.42, 0))
    torso = m.bone("torso", (0, 0.44, 0), trunk)
    head_ = m.bone("head", (0, 0.765, 0), trunk)
    c = m.clay(k=0.03, detail=120, tris=4800, joint=0.014)
    # Clothes hang from the shoulders and gather at the waist.
    c.limb(torso, (0, 0.49, 0), (0, 0.68, 0), 0.088 * stout, 0.092 * stout, top, k=0.04)
    c.ball(torso, (0, 0.7, 0), (0.118 * stout, 0.05, 0.068), top, k=0.035)
    c.ball(torso, (0, 0.5, 0.0), (0.1 * stout, 0.075, 0.086 * stout), top, k=0.03)
    if long_coat:
        c.limb(torso, (0, 0.5, 0), (0, 0.36, 0), 0.1 * stout, 0.124 * stout, top, k=0.03)
        c.cut(lambda p: p[:, 1] - 0.325 - 0.006 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 7), 0.006)
    c.bumps.append(lambda p: 0.0055 * noise(p * vec((1, 0.45, 1)), 15, 5, 2, True))
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.112 * stout, 0.7, 0), trunk)
        arm = m.clay(k=0.02, detail=74, tris=1700, joint=0.012)
        cloth = sleeve or top
        elbow, wrist = (s * (0.112 * stout + 0.045), 0.57, -0.006), (s * (0.112 * stout + 0.05), 0.452, 0.034)
        arm.limb(a, (s * 0.112 * stout, 0.7, 0), elbow, 0.042, 0.034, cloth)
        arm.limb(a, elbow, wrist, 0.034, 0.029, cloth)
        arm.bumps.append(lambda p: 0.005 * noise(p * vec((1, 0.7, 1)), 21, 8, 2, True))
        hand = m.clay(k=0.01, detail=60, tris=900, joint=0.008)
        h = vec(wrist) + vec((s * 0.002, -0.03, 0.01))
        glove = hands or flesh
        hand.limb(a, wrist, tuple(h), 0.017, 0.019, glove)
        hand.ball(a, tuple(h + vec((0, -0.012, 0.004))), (0.014, 0.024, 0.021), glove)
        for i in range(4):  # Fingers curl in, the way they do when nobody is thinking about them.
            z = (i - 1.5) * 0.0098
            k0, k1 = h + vec((s * 0.002, -0.03, 0.004 + z)), h + vec((-s * 0.004, -0.05 + 0.003 * abs(i - 1), 0.007 + z))
            hand.limb(a, tuple(k0), tuple(k1), 0.0064, 0.0058, glove, k=0.003)
            hand.limb(a, tuple(k1), tuple(k1 + vec((-s * 0.011, -0.007, 0.001))), 0.0058, 0.005, glove, k=0.002)
        hand.limb(a, tuple(h + vec((0, -0.008, 0.016))), tuple(h + vec((-s * 0.008, -0.03, 0.03))), 0.0075, 0.006, glove, k=0.004)
        g = m.bone(f"leg{t}", (s * 0.05 * stout, 0.44, 0), trunk)
        knee, ankle = (s * 0.056, 0.245, 0.012), (s * 0.056, 0.075, -0.008)
        c.limb(g, (s * 0.05 * stout, 0.44, 0), knee, 0.062 * stout, 0.044, legs, k=0.02)
        c.limb(g, knee, ankle, 0.044, 0.039, legs, k=0.014)
        boot = m.clay(k=0.014, detail=60, tris=900, joint=0.008)
        boot.limb(g, (s * 0.056, 0.1, -0.008), (s * 0.057, 0.04, -0.006), 0.036, 0.033, shoes)
        boot.ball(g, (s * 0.059, 0.032, 0.036), (0.034, 0.032, 0.056), shoes)
        boot.cut(lambda p: p[:, 1] - 0.012, 0.003)
        m.solid(g, Mat("#2a221c", rough=0.8, fuzz=0, stuff="leather"), sphere((0.0345, 0.014, 0.062), 16).moved((s * 0.0585, 0.009, 0.028)))
    b = Build(m, m.clay(k=0.02, detail=116, tris=5200, joint=0.01), vec((0, 0.875, 0.01)), np.eye(3, dtype=F))
    f = b.c
    f.limb(torso, (0, 0.71, -0.004), (0, 0.8, -0.002), 0.036, 0.034, flesh, k=0.02)
    f.ball(head_, (0, 0.893, -0.004), (0.079, 0.083, 0.09), flesh)
    f.ball(head_, (0, 0.842, 0.018), (0.061, 0.066, 0.066), flesh, k=0.05)
    f.ball(head_, (0, 0.803, 0.046), (0.026, 0.017, 0.024), flesh, k=0.03)
    for s in (-1, 1):
        f.ball(head_, (s * 0.034, 0.845, 0.06), (0.024, 0.022, 0.018), flesh, k=0.025)
        f.cut(lambda p, s=s: d_ball(p, (s * 0.031, 0.877, 0.096), (0.019, 0.012, 0.014)), 0.02)
        ear_ = m.clay(k=0.006, detail=44, tris=320, joint=0.004)
        ear_.ball(head_, (s * 0.081, 0.872, -0.004), (0.007, 0.023, 0.015), flesh, (0, s * 18, s * 8))
        ear_.cut(lambda p, s=s: d_ball(p, (s * 0.089, 0.874, 0.0), (0.006, 0.015, 0.009)), 0.004)
    f.limb(head_, (0, 0.884, 0.08), (0, 0.861, 0.096), 0.0065, 0.0105, flesh, k=0.016)
    for s in (-1, 1):
        f.ball(head_, (s * 0.0085, 0.8585, 0.09), 0.0068, flesh, k=0.008)
    rose = Mat(mix(skin, "#b8505a", 0.42), rough=0.38, fuzz=0, stuff="skin")
    droop = -1 if frown else 1
    f.ball(head_, (0, 0.8345, 0.0765), (0.0195, 0.0048, 0.01), rose, k=0.004)
    f.ball(head_, (0, 0.8265, 0.0755), (0.0165, 0.0056, 0.01), rose, k=0.004)
    f.patch(lambda p: np.maximum(np.maximum(np.abs(p[:, 1] - 0.8306 - droop * 4.5 * p[:, 0] ** 2) - 0.0013, np.abs(p[:, 0]) - 0.0225), -p[:, 2]), Mat(mix(skin, "#4c1c1c", 0.72), rough=0.5, fuzz=0))
    f.patch(lambda p: np.min([d_ball(p, (s * 0.044, 0.846, 0.07), 0.019) for s in (-1, 1)], axis=0) + 0.006 * noise(p, 60, 2), Mat(mix(skin, "#d05a50", 0.2), rough=0.52, fuzz=0.12, stuff="skin"))
    eyes(b, 0.0305, 0.0, 0.0148, side=7, iris=iris, white="#e2dcd2", pupil=22, ring=46, lid=flesh, rim=Mat(mix(skin, "#3c1c14", 0.6), rough=0.5, fuzz=0), look=look, out=0.36)
    brow = tresses(hair, 0.012)
    tilt = -0.0045 if frown else 0.002
    for s in (-1, 1):
        q = [f.hit((s * x, 0.9 + y, 1), (0, 0, -1))[0] for x, y in ((0.016, 0.0 - tilt), (0.031, 0.0055), (0.047, 0.0 + tilt * 0.4))]
        m.solid(head_, Mat(mix(hair, skin, 0.15), rough=0.7, fuzz=0.3, stuff="fur"), rod([tuple(p + vec((0, 0, 0.0008))) for p in q], [0.0022, 0.003, 0.0014], 6, 8))
    del brow
    if speaks:
        o = m.bone("mouth_open", (0, 0.829, 0.084), head_)
        m.solid(o, Mat("#4a1816", rough=0.4, fuzz=0), sphere((0.0145, 0.0125, 0.0052), 16).moved((0, 0.8285, 0.0835)))
        m.solid(o, IVORY, sphere((0.0112, 0.0032, 0.0052), 12).moved((0, 0.8365, 0.0848)))
        m.solid(o, rose, ring(1, 0.17, 22, 8, "z").moved((0, 0.8285, 0.0842), None, (0.0158, 0.0138, 0.013)))
        m.only("b", o)
    if style != "none":
        add_hair(b, hair, style, hat)
    return b


def add_hair(b: Build, hex: str, style: str, hat: float | None = None) -> None:
    """A scalp of hair, cut to a style. `hat` is how high it may go before it meets a hat."""
    m = b.m
    mat = tresses(hex, {"short": 0.032, "curly": 0.04, "bun": 0.03, "plaits": 0.03, "long": 0.05}.get(style, 0.035))
    h = m.clay(k=0.02, detail=80, tris=1900, joint=0.008)
    h.ball("head", (0, 0.898, -0.008), (0.0845, 0.0865, 0.0935), mat)
    if style == "short":
        h.ball("head", (0.012, 0.962, 0.046), (0.05, 0.02, 0.038), mat, (0, 0, -8))
    elif style == "curly":
        for i in range(22):
            a, y = i * 2.4, 0.915 + 0.05 * math.sin(i * 1.9)
            h.ball("head", (math.sin(a) * 0.075, y, math.cos(a) * 0.07 - 0.01), 0.026, mat, k=0.01)
    elif style == "bun":
        h.ball("head", (0, 0.99, -0.042), 0.034, mat, k=0.01)
    elif style == "plaits":
        for s, _ in LR:
            for i in range(9):
                h.ball("head", (s * (0.082 + 0.004 * math.sin(i * 1.5) + 0.002 * i), 0.85 - i * 0.0185, 0.012 + 0.0045 * (i % 2)), 0.0155 - i * 0.0005, mat, k=0.005)
            m.solid("head", fabric("#a83a34"), ring(0.0125, 0.0035, 14, 6).moved((s * 0.1, 0.686, 0.014)))
    elif style == "long":
        h.ball("head", (0, 0.83, -0.045), (0.08, 0.1, 0.055), mat, k=0.03)
    h.cut(lambda p: np.maximum(d_ball(p, (0, 0.85, 0.1), (0.07, 0.072, 0.085)), p[:, 1] - 0.927 + 0.006 * np.sin(p[:, 0] * 120)), 0.012)
    low = {"short": 0.852, "curly": 0.845, "bun": 0.84}.get(style)
    h.cut(lambda p: p[:, 1] - ((low or 0.0) + 0.02 * np.clip(-p[:, 2] / 0.09, -1, 1) * -1) if low else p[:, 1] - 0.66, 0.008)
    if hat:
        h.cut(lambda p: hat - p[:, 1], 0.006)
    m.comb("head", lambda p: np.stack([p[:, 0] * 5, np.where(p[:, 1] > 0.95, -0.25, -1.0), np.where(p[:, 1] > 0.94, 0.7, -0.15) * np.sign(p[:, 2] + 0.03)], axis=1))
    if style == "bun":
        h.trim((0, 0.99, -0.042), 0.036, 0.5, 0.01)


def beard(b: Build, hex: str, long: float = 0.045, moustache: bool = True, full: bool = True) -> None:
    mat = tresses(hex, long)
    c = b.m.clay(k=0.014, detail=70, tris=1100, joint=0.006)
    if full:
        c.ball("head", (0, 0.818, 0.036), (0.062, 0.05, 0.05), mat)
        c.cut(lambda p: 0.846 - p[:, 1] + 0.35 * np.abs(p[:, 0]) - 0.02, 0.01)
        c.cut(lambda p: d_ball(p, (0, 0.83, 0.09), (0.024, 0.0105, 0.05)), 0.005)
    if moustache:
        for s in (-1, 1):
            c.limb("head", (s * 0.004, 0.8455, 0.0845), (s * 0.026, 0.84, 0.071), 0.0065, 0.0035, mat, k=0.004)
