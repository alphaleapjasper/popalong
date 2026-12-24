"""Everyone under the sea. Most of them swim, so they hang in the water instead of standing."""
from kinds import *  # noqa: F403
from workshop import toy


def _swimmer(name: str, yaw: float, y: float = 0.42, detail: int = 150, tris: int = 9000, k: float = 0.06) -> Build:
    m = Model(name, yaw=yaw)
    m.bone("body", (0, y, 0))
    m.bone("torso", (0, y, 0), "body")
    m.bone("head", (0, y, 0.14), "body")
    m.traits["swims"] = 1
    c = m.clay(k=k, detail=detail, tris=tris, joint=0.05)
    return Build(m, c, vec((0, y, 0.2)), np.eye(3, dtype=F))


def _blade(c: Clay, bone: str, path: Sequence[Vec], wide: Sequence[float], thick: float, flat: Vec, mat: Mat, steps: int = 12, k: float = 0.03) -> None:
    """A flipper: a line of flattened lumps, thin at the back edge. `flat` is which way its flat side looks."""
    line = curve(path, steps)
    flow = unit(np.gradient(line, axis=0))
    w = np.interp(np.linspace(0, 1, steps + 1), np.linspace(0, 1, len(wide)), wide)
    for i in range(steps + 1):
        y = unit(vec(flat) - flow[i] * float(vec(flat) @ flow[i]))
        z = np.cross(flow[i], y)
        rot = angles(np.stack([flow[i], y, z], axis=1))
        step = float(np.linalg.norm(line[min(i + 1, steps)] - line[max(i - 1, 0)]))
        c.ball(bone, tuple(line[i]), (step * 0.75 + 0.004, thick * (0.45 + 0.55 * w[i] / max(w)), w[i]), mat, tuple(rot), k=k if i < 2 else 0.012)


def _spray(m: Model, bone: str, at: Vec, spots: Sequence[Vec], r: float) -> None:
    drops(m, bone, [tuple(vec(at) + vec(q)) for q in spots], r, WATER)


@toy
def whale() -> Model:
    b = _swimmer("whale", 40, 0.4, 160, 11500, 0.1)
    m, c = b.m, b.c
    slate, pale = wet("#36424e", 0.3), wet("#c8c8c0", 0.36)
    c.tube(["head", "head", "torso", "torso", "torso"], [(0, 0.415, 0.6), (0, 0.43, 0.42), (0, 0.44, 0.2), (0, 0.43, -0.06), (0, 0.425, -0.3), (0, 0.44, -0.44)], [0.07, 0.165, 0.225, 0.25, 0.19, 0.11, 0.075], slate, 22, k=0.08)
    c.ball("head", (0, 0.345, 0.34), (0.215, 0.165, 0.3), slate, (6, 0, 0), k=0.07)
    c.ball("torso", (0, 0.3, 0.06), (0.22, 0.16, 0.26), slate, k=0.09)
    c.limb("head", (0, 0.505, 0.5), (0, 0.6, 0.12), 0.035, 0.05, slate, k=0.06)
    t1 = m.bone("tail1", (0, 0.435, -0.4), "body")
    t2 = m.bone("tail2", (0, 0.5, -0.56), t1)
    c.tube([t1, t2], [(0, 0.43, -0.34), (0, 0.46, -0.48), (0, 0.53, -0.6)], [0.13, 0.07, 0.045], slate, 8, k=0.07)
    for s, t in LR:
        _blade(c, t2, [(0, 0.535, -0.6), (s * 0.13, 0.565, -0.6), (s * 0.24, 0.6, -0.65), (s * 0.31, 0.63, -0.73)], [0.055, 0.085, 0.062, 0.014], 0.022, (0, 1, 0.3), slate)
        arm = m.bone(f"arm{t}", (s * 0.19, 0.33, 0.2), "body")
        _blade(c, arm, [(s * 0.17, 0.33, 0.2), (s * 0.29, 0.24, 0.16), (s * 0.4, 0.17, 0.05), (s * 0.47, 0.13, -0.08)], [0.055, 0.066, 0.056, 0.02], 0.02, (s * 0.5, 1, 0), slate)
        for i, (x, y, z) in enumerate(((0.27, 0.262, 0.237), (0.325, 0.222, 0.2), (0.375, 0.19, 0.142), (0.42, 0.162, 0.075))):
            c.ball(arm, (s * x, y, z), 0.016, slate, k=0.014)
    c.slab("torso", (0, 0.6, -0.27), blob([(-0.1, -0.02), (0.05, -0.02), (0.0, 0.045), (-0.07, 0.055)], 24), 0.016, slate, (0, -90, 0), k=0.035)

    def mouth(p: np.ndarray) -> np.ndarray:  # The long line of the jaw dips in the middle and curls up under the eye.
        z = np.clip((p[:, 2] - 0.12) / 0.5, 0, 1)
        return p[:, 1] - (0.355 + 0.075 * z - 0.05 * np.sin(z * np.pi) + 0.035 * np.exp(-((z / 0.13) ** 2)))

    def under(p: np.ndarray) -> np.ndarray:
        return np.where(p[:, 2] > 0.12, mouth(p), p[:, 1] - 0.355 + 0.32 * np.clip(0.12 - p[:, 2], 0, 1))

    def pleats(p: np.ndarray) -> np.ndarray:
        a = np.arctan2(p[:, 0], 0.5 - p[:, 1])
        return np.cos(a * 34) * np.clip(-under(p) * 40 - 0.3, 0, 1) * np.clip((p[:, 2] + 0.2) * 8, 0, 1)

    c.bumps.append(lambda p: -0.0062 * pleats(p))
    c.bumps.append(lambda p: 0.013 * np.exp(-((mouth(p) / 0.009) ** 2)) * np.clip((p[:, 2] - 0.12) * 40, 0, 1))
    c.patch(lambda p: under(p) + 0.035 + 0.035 * noise(p, 6, 3), pale, on=("head", "torso"))
    c.patch(lambda p: np.where(np.abs(p[:, 0]) > 0.2, vec((0, 1, 0))[1] * (c.slope(p)[:, 1] + 0.05), 1.0) if len(p) else p[:, 0], pale, on=("armL", "armR"))
    c.patch(lambda p: np.maximum(np.maximum(pleats(p) * -0.004 + 0.0022, 0.05 - p[:, 2] * 0.2), under(p) + 0.02), wet("#4c5358", 0.4), on=("head", "torso"))
    c.patch(lambda p: np.maximum(np.abs(mouth(p)) - 0.0042, 0.12 - p[:, 2]), wet("#161a1e", 0.3), on=("head", "torso"))
    r = np.random.default_rng(4)
    for i in range(34):  # Knobbles on the snout, each with a single hair in life.
        x, z = r.uniform(-0.13, 0.13), r.uniform(0.3, 0.6)
        p, n = c.hit((x, 1, z), (0, -1, 0))
        m.solid("head", slate, sphere((0.0125, 0.0085, 0.0125), 9).moved(p, facing(n) @ turn((90, 0, 0))).toned(1.15))
    for i in range(40):  # Barnacles, on the chin and the edges of the flippers.
        a, z = r.uniform(-0.9, 0.9), r.uniform(0.42, 0.66)
        try:
            p, n = c.hit((math.sin(a) * 0.5, 0.36 - math.cos(a) * 0.5, z - 0.05), (-math.sin(a), math.cos(a), 0))
        except ValueError:
            continue
        q = r.uniform(0.005, 0.0105)
        m.solid("head", Mat("#c8bca4", rough=0.8, fuzz=0, stuff="coral"), lathe([(q, 0), (q * 0.62, q * 0.9), (q * 0.4, q * 0.9), (q * 0.3, q * 0.4), (0, q * 0.3)], 9, 40, "z").moved(p, facing(n)))
    eyes(b, -0.035, -0.012, 0.022, side=84, iris="#3c2818", white="#8c8478", pupil=34, ring=66, lid=slate, rim=wet("#1c2228", 0.3), out=0.3, deep=0.8, look=("open", "soft"))
    for s in (-1, 1):
        m.solid("torso", wet("#12161a", 0.3), sphere((0.0065, 0.006, 0.026), 12).moved((s * 0.014, float(c.hit((s * 0.014, 1, 0.1), (0, -1, 0))[0][1]) + 0.001, 0.1), (4, s * 8, 0)))
    spout = m.bone("spout", (0, 0.68, 0.1), "body")
    for i in range(170):
        a, t = i * 2.4, (i + 0.5) / 170
        w = 0.026 + 0.2 * t**1.5
        q = 0.004 + 0.008 * r.random()
        m.solid(spout, WATER if i % 3 else FROTH, sphere((q, q * r.uniform(1.0, 2.6), q), 5).moved((math.sin(a) * w * r.uniform(0.3, 1), 0.68 + 0.4 * t - 0.3 * w * w, 0.09 + math.cos(a) * w * r.uniform(0.3, 1))))
    mist = m.clay(k=0.05, detail=60, tris=1400, joint=0.01)
    for i in range(7):
        t = i / 6
        mist.ball(spout, (0.03 * math.sin(i * 2.1), 0.7 + 0.34 * t, 0.09 + 0.03 * math.cos(i * 1.7)), 0.014 + 0.05 * t, Mat("#e8eef0", rough=1, fuzz=1, stuff="vapour"), k=0.05)
    m.only("b", spout)
    m.pose("b", body=dict(r=(-9, 0, 0)), tail1=(18, 0, 0), tail2=(20, 0, 0), armL=(0, 0, 24), armR=(0, 0, -24))
    return m


@toy
def dolphin() -> Model:
    b = _swimmer("dolphin", 58, 0.42, 150, 10000, 0.06)
    m, c = b.m, b.c
    grey, pale = wet("#5c6c78", 0.18), wet("#ccd2d2", 0.2)
    c.tube(["head", "torso", "torso", "torso"], [(0, 0.445, 0.36), (0, 0.45, 0.2), (0, 0.44, 0.0), (0, 0.43, -0.2), (0, 0.42, -0.34)], [0.085, 0.125, 0.145, 0.115, 0.075], grey, 18, k=0.05)
    c.ball("head", (0, 0.49, 0.35), (0.082, 0.07, 0.092), grey, k=0.04)
    c.tube("head", [(0, 0.425, 0.4), (0, 0.415, 0.5), (0, 0.418, 0.57)], [0.052, 0.035, 0.022], grey, 8, k=0.028)
    t1 = m.bone("tail1", (0, 0.42, -0.3), "body")
    t2 = m.bone("tail2", (0, 0.39, -0.48), t1)
    c.tube([t1, t2], [(0, 0.42, -0.27), (0, 0.4, -0.42), (0, 0.37, -0.57)], [0.095, 0.05, 0.03], grey, 10, k=0.06)
    for s, t in LR:
        _blade(c, t2, [(0, 0.37, -0.57), (s * 0.07, 0.368, -0.575), (s * 0.14, 0.362, -0.62), (s * 0.18, 0.358, -0.67)], [0.035, 0.052, 0.034, 0.008], 0.012, (0, 1, 0), grey)
        arm = m.bone(f"arm{t}", (s * 0.105, 0.36, 0.17), "body")
        _blade(c, arm, [(s * 0.1, 0.365, 0.17), (s * 0.165, 0.3, 0.14), (s * 0.21, 0.245, 0.07), (s * 0.23, 0.215, 0.01)], [0.036, 0.044, 0.03, 0.008], 0.013, (s, 0.8, 0), grey)
    c.slab("torso", (0, 0.565, -0.02), blob([(0.1, -0.02), (0.07, 0.03), (0.0, 0.11), (-0.09, 0.155), (-0.075, 0.09), (-0.07, 0.03), (-0.075, -0.02)], 34), 0.013, grey, (0, -90, 0), k=0.03)
    c.patch(lambda p: p[:, 1] - 0.375 - 0.06 * np.clip(p[:, 2], -0.6, 0.25) - 0.02 * np.sin(p[:, 2] * 12) + 0.012 * noise(p, 8, 2), pale, on=("torso", "head", t1))
    c.patch(lambda p: p[:, 1] - 0.41, pale, on="head")
    c.patch(lambda p: np.maximum(p[:, 1] - 0.47, np.abs(p[:, 1] - 0.43 + 0.25 * p[:, 2]) - 0.012 + 0.014 * noise(p, 9, 4)), wet("#7c8a92", 0.2), on="torso")
    mouth = lambda p: p[:, 1] - 0.414 - 0.55 * np.clip(0.42 - p[:, 2], 0, 1) ** 1.2 * 0.9  # noqa: E731
    c.bumps.append(lambda p: 0.007 * np.exp(-((mouth(p) / 0.005) ** 2)) * np.clip((p[:, 2] - 0.335) * 60, 0, 1))
    c.patch(lambda p: np.maximum(np.abs(mouth(p)) - 0.0028, 0.335 - p[:, 2]), wet("#2c343a", 0.3), on="head")
    eyes(b, -0.095, 0.034, 0.0145, side=82, iris="#2c1c12", white="#4c4440", pupil=38, ring=66, lid=grey, rim=wet("#2c343c", 0.24), out=0.34, deep=0.6, look=("open", "soft"))
    m.solid("head", wet("#1c2428", 0.3), sphere((0.013, 0.004, 0.0055), 10).moved(c.hit((0, 1, 0.26), (0, -1, 0))[0]))
    splash = m.bone("splash", (0, 0.2, -0.4), "root")
    r = np.random.default_rng(2)
    for i in range(60):
        a, q = r.uniform(0, 6.28), r.uniform(0.04, 0.24)
        s = r.uniform(0.006, 0.017)
        m.solid(splash, WATER if i % 4 else FROTH, sphere((s, s * r.uniform(1, 1.9), s), 7).moved((math.sin(a) * q, r.uniform(0.0, 0.3) * (1 - q * 2), -0.5 + math.cos(a) * q)))
    m.only("b", splash)
    m.pose("a", body=(4, 0, 0))
    m.pose("b", body=dict(r=(-44, 0, 0), t=(0, 0.06, 0)), tail1=(-24, 0, 0), tail2=(-22, 0, 0), head=(12, 0, 0), armL=(0, 0, 26), armR=(0, 0, -26))
    return m


def _fishy_eye(b: Build, x: float, y: float, r: float, iris: str, skin: Mat, bone: str = "torso", side: float = 76, pupil: float = 40, look: tuple[str, str] = ("open", "open")) -> None:
    eyes(b, x, y, r, side=side, iris=iris, white=iris, pupil=pupil, ring=78, lid=skin, rim=Mat("#2c1c14", rough=0.3, fuzz=0), out=0.4, deep=0.6, bone=bone, look=look)


@toy
def fish() -> Model:
    """A clownfish."""
    b = _swimmer("fish", 62, 0.42, 150, 8000, 0.05)
    m, c = b.m, b.c
    scale = lambda hexed: Mat(hexed, rough=0.2, fuzz=0, stuff="fishscale")  # noqa: E731
    orange, white, black = scale("#d4600c"), scale("#e8e6e0"), Mat("#14100e", rough=0.3, fuzz=0, stuff="skin")
    web = lambda hexed: Mat(hexed, rough=0.3, fuzz=0.1, stuff="leaf")  # noqa: E731
    b.skull = vec((0, 0.42, 0.14))
    c.ball("torso", (0, 0.425, 0.02), (0.108, 0.215, 0.3), orange)
    c.ball("torso", (0, 0.42, 0.17), (0.1, 0.165, 0.17), orange, k=0.06)
    c.limb("torso", (0, 0.42, -0.2), (0, 0.42, -0.33), 0.085, 0.052, orange, k=0.08)
    c.ball("torso", (0, 0.4, 0.325), (0.034, 0.03, 0.03), orange, k=0.025)
    t1 = m.bone("tail1", (0, 0.42, -0.3), "body")
    c.ball(t1, (0, 0.42, -0.34), (0.034, 0.078, 0.05), orange, k=0.03)
    band = lambda p, z, w: np.abs(p[:, 2] - z - 0.045 * np.cos((p[:, 1] - 0.42) * 7.5)) - w * (0.8 + 0.6 * np.abs(p[:, 1] - 0.42))  # noqa: E731
    for z, w in ((0.09, 0.036), (-0.13, 0.04)):
        c.patch(lambda p, z=z, w=w: band(p, z, w) - 0.011 + 0.006 * noise(p, 16, 2), black, on="torso")
        c.patch(lambda p, z=z, w=w: band(p, z, w) + 0.004 * noise(p, 16, 5), white, on="torso")
    c.patch(lambda p: np.abs(p[:, 2] + 0.335) - 0.029, black, on=("torso", t1))
    c.patch(lambda p: np.abs(p[:, 2] + 0.335) - 0.018, white, on=("torso", t1))
    c.bumps.append(lambda p: 0.006 * np.exp(-(((np.hypot(p[:, 1] - 0.4, p[:, 2] - 0.2) - 0.105) / 0.007) ** 2)) * (p[:, 2] < 0.2) * (np.abs(p[:, 0]) > 0.05))
    c.patch(lambda p: np.maximum(np.maximum(np.abs(p[:, 1] - 0.394 - 0.3 * (0.35 - p[:, 2])) - 0.0032, 0.312 - p[:, 2]), 0 * p[:, 0] - 1), black, on="torso")
    # Fins, each with a black hem and a thin white line inside it.
    top = [c.hit((0, 1.2, z), (0, -1, 0))[0] - vec((0, 0.012, 0)) for z in (0.17, 0.08, 0.0, -0.08, -0.16, -0.24)]
    fin(m, "torso", top, [(0, 0.62, 0.14), (0, 0.7, 0.06), (0, 0.68, -0.04), (0, 0.665, -0.13), (0, 0.67, -0.24), (0, 0.565, -0.33)], web("#d4600c"), rays=20, rim=web("#181210"), ragged=0.06, ripple=0.003)
    low = [c.hit((0, -0.4, z), (0, 1, 0))[0] + vec((0, 0.012, 0)) for z in (-0.06, -0.12, -0.18, -0.24)]
    fin(m, "torso", low, [(0, 0.13, -0.08), (0, 0.1, -0.17), (0, 0.15, -0.27), (0, 0.27, -0.33)], web("#d4600c"), rays=11, rim=web("#181210"), ragged=0.06, ripple=0.003)
    fin(m, t1, [(0, 0.352, -0.365), (0, 0.385, -0.38), (0, 0.42, -0.385), (0, 0.455, -0.38), (0, 0.488, -0.365)], [(0, 0.255, -0.5), (0, 0.3, -0.58), (0, 0.42, -0.605), (0, 0.54, -0.58), (0, 0.585, -0.5)], web("#d8680c"), rays=16, rim=web("#181210"), rim_at=0.86, ragged=0.05)
    for s, t in LR:
        arm = m.bone(f"arm{t}", (s * 0.094, 0.36, 0.1), "body")
        fin(m, arm, [(s * 0.1, 0.4, 0.1), (s * 0.106, 0.36, 0.09), (s * 0.1, 0.315, 0.1)], [(s * 0.2, 0.44, 0.0), (s * 0.235, 0.35, -0.07), (s * 0.19, 0.245, -0.01)], web("#d8680c"), rays=12, rim=web("#181210"), rim_at=0.85, ragged=0.05, frill=0.008)
        fin(m, "torso", [(s * 0.035, 0.235, 0.09), (s * 0.04, 0.222, 0.05), (s * 0.035, 0.215, 0.01)], [(s * 0.07, 0.12, 0.05), (s * 0.075, 0.1, -0.03), (s * 0.06, 0.15, -0.09)], web("#c8580c"), rays=7, rim=web("#181210"), rim_at=0.8, ragged=0.08)
    _fishy_eye(b, -0.09, 0.05, 0.034, "#c86414", orange, pupil=44)
    splash = m.bone("splash", (0, 0.2, 0), "root")
    r = np.random.default_rng(3)
    for i in range(40):
        a, q, s = r.uniform(0, 6.28), r.uniform(0.05, 0.26), r.uniform(0.006, 0.018)
        m.solid(splash, WATER, sphere((s, s * r.uniform(1, 1.8), s), 7).moved((math.sin(a) * q, r.uniform(0.0, 0.2), math.cos(a) * q)))
    m.only("b", splash)
    m.pose("b", body=dict(r=(-28, 0, 0)), tail1=(0, 28, 0), armL=(0, 40, 30), armR=(0, -40, -30))
    return m


@toy
def pufferfish() -> Model:
    b = _swimmer("pufferfish", 30, 0.4, 130, 8000, 0.06)
    m, c = b.m, b.c
    gold, pale, dark = wet("#b88c34", 0.32), wet("#ece4cc", 0.34), wet("#5c3c18", 0.34)
    web = Mat("#c8a048", rough=0.4, fuzz=0.1, stuff="leaf")
    b.skull = vec((0, 0.4, 0.02))
    c.ball("torso", (0, 0.4, 0.0), (0.245, 0.225, 0.26), gold)
    c.ball("torso", (0, 0.42, 0.14), (0.17, 0.13, 0.17), gold, k=0.07)
    for s in (-1, 1):
        c.ball("torso", (s * 0.125, 0.475, 0.19), 0.062, gold, k=0.05)
    t1 = m.bone("tail1", (0, 0.42, -0.24), "body")
    c.limb(t1, (0, 0.42, -0.2), (0, 0.43, -0.35), 0.09, 0.034, gold, k=0.07)
    fin(m, t1, [(0, 0.4, -0.35), (0, 0.43, -0.36), (0, 0.46, -0.35)], [(0, 0.33, -0.47), (0, 0.43, -0.51), (0, 0.53, -0.47)], web, rays=9, ragged=0.05)
    fin(m, "torso", [(0, 0.585, -0.17), (0, 0.55, -0.235)], [(0, 0.69, -0.25), (0, 0.62, -0.34)], web, rays=8, ragged=0.05)
    for s, t in LR:
        arm = m.bone(f"arm{t}", (s * 0.235, 0.39, 0.02), "body")
        fin(m, arm, [(s * 0.23, 0.44, 0.03), (s * 0.24, 0.39, 0.02), (s * 0.23, 0.34, 0.03)], [(s * 0.33, 0.5, -0.03), (s * 0.37, 0.39, -0.07), (s * 0.33, 0.28, -0.03)], web, rays=11, ragged=0.06, frill=0.01)
    c.patch(lambda p: p[:, 1] - 0.345 - 0.05 * p[:, 2] + 0.03 * noise(p, 8, 2), pale, on="torso")
    r = np.random.default_rng(9)
    for i in range(44):
        d = unit(r.normal(size=3))
        if d[1] < -0.02:
            continue
        p = vec((0, 0.4, 0)) + d * vec((0.25, 0.23, 0.27))
        c.patch(lambda p_, p=p, q=r.uniform(0.012, 0.026): d_ball(p_, tuple(p), q) + 0.008 * noise(p_, 30, 3), dark, on="torso")
    # A beak for crunching shells, in soft pale lips.
    p, n = c.hit((0, 0.385, 2), (0, 0, -1))
    m.solid("torso", wet("#d8b880", 0.3), ring(1, 0.27, 30, 10, "z").moved(p + n * 0.004, facing(n), (0.05, 0.032, 0.036)))
    m.solid("torso", IVORY, sphere((0.042, 0.0125, 0.017), 18).moved(p + n * 0.006 + vec((0, 0.0115, 0)), facing(n)), sphere((0.04, 0.0125, 0.016), 18).moved(p + n * 0.004 - vec((0, 0.0125, 0)), facing(n)))
    m.solid("torso", Mat("#2c1814", rough=0.5, fuzz=0), sphere((0.045, 0.006, 0.014), 14).moved(p + n * 0.003, facing(n)))
    _fishy_eye(b, -0.012, 0.082, 0.05, "#4c9484", gold, side=42, pupil=36)
    spikes = m.bone("spikes", (0, 0.4, 0.0), "torso")
    for i in range(230):
        y = 1 - (i + 0.5) * 2 / 230
        a = i * 2.39996
        q = math.sqrt(1 - y * y)
        d = unit(vec((math.cos(a) * q, y, math.sin(a) * q)))
        if d[2] > 0.6 and abs(d[1]) < 0.62 or d[2] < -0.86:
            continue
        try:
            p, n = c.hit(vec((0, 0.4, 0)) + d, -d)
        except ValueError:
            continue
        way = unit(n + vec((0, 0, -0.55)))
        long = 0.05
        m.solid(spikes, horn("#e4d8b4" if y < 0 else "#d0b878", 0.4), rod([p - n * 0.008, p + way * long * 0.5, p + way * long], [0.0058, 0.0036, 0.0006], 5, 3))
    m.pose("a", spikes=dict(s=0.93))
    m.pose("b", torso=dict(s=(1.32, 1.36, 1.24)), spikes=dict(s=1.03), armL=(0, 0, 30), armR=(0, 0, -30), tail1=dict(t=(0, 0, -0.06)))
    return m


@toy
def turtle() -> Model:
    """A green turtle, mid-stroke."""
    b = _swimmer("turtle", 48, 0.36, 150, 9000, 0.04)
    m, c = b.m, b.c
    skin, seam, under = Mat("#5c6034", rough=0.34, fuzz=0, stuff="scales"), Mat("#b8b078", rough=0.36, fuzz=0, stuff="scales"), Mat("#dccf9c", rough=0.4, fuzz=0, stuff="leather")
    at = vec((0, 0.46, 0.47))
    b.skull, b.tilt = at, turn((-4, 0, 0))
    c.tube(["torso", "head", "head"], [(0, 0.35, 0.2), (0, 0.38, 0.32), (0, 0.44, 0.44)], [0.1, 0.075, 0.066], skin, 8, k=0.04)
    c.ball("head", tuple(at), (0.076, 0.074, 0.1), skin, k=0.03)
    c.ball("head", tuple(b.on_head(0, -0.018, 0.075)), (0.05, 0.046, 0.05), skin, k=0.03)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.19, 0.34, 0.2), "body")
        _blade(c, a, [(s * 0.17, 0.34, 0.19), (s * 0.3, 0.33, 0.24), (s * 0.43, 0.3, 0.17), (s * 0.55, 0.27, 0.03)], [0.055, 0.062, 0.06, 0.018], 0.019, (0, 1, 0), skin, 14)
        g = m.bone(f"leg{t}", (s * 0.16, 0.33, -0.27), "body")
        _blade(c, g, [(s * 0.14, 0.33, -0.27), (s * 0.23, 0.315, -0.35), (s * 0.29, 0.3, -0.44)], [0.045, 0.056, 0.03], 0.016, (0, 1, 0), skin, 8)
    c.limb("torso", (0, 0.32, -0.33), (0, 0.31, -0.42), 0.035, 0.012, skin)

    c.exact = False
    for t in ("armL", "armR", "legL", "legR"):  # Paler towards the edges of the flippers and round the neck.
        c.patch(lambda p: 0.012 + 0.05 * noise(p, 15, 4), seam, on=t)
    c.patch(lambda p: 0.018 + 0.05 * noise(p, 17, 6), seam, on="head")
    c.patch(lambda p: d_ball(p, tuple(b.on_head(0, -0.075, 0.03)), (0.06, 0.05, 0.12)) + 0.01 * noise(p, 14, 3), under, on="head")
    c.patch(lambda p: p[:, 1] - 0.29 - 0.08 * np.abs(p[:, 0]) * 0, under, on="torso")
    lips(b, -0.026, 0.062, -0.0, smile=0.22, mat=Mat("#4c4424", rough=0.4, fuzz=0), thick=0.0036)
    m.solid("head", NOSE, *(sphere((0.0035, 0.003, 0.003), 7).moved(c.hit(b.on_head(s * 0.011, 0.012, 1), (0, 0, -1))[0]) for s in (-1, 1)))
    eyes(b, -0.012, 0.012, 0.0205, side=64, iris="#4c3418", white="#6c5430", pupil=38, ring=66, lid=skin, rim=Mat("#2c2818", rough=0.3, fuzz=0), out=0.38, deep=0.5, look=("soft", "open"))
    # The shell: five plates down the middle, four each side of them, and a rim.
    p0, size, way = vec((0, 0.36, -0.03)), (0.265, 0.175, 0.345), np.eye(3, dtype=F)
    centres = [(0, 1, z) for z in (1.15, 0.5, 0.0, -0.5, -1.15)] + [(s * 0.86, 0.72, z) for s in (-1, 1) for z in (0.78, 0.24, -0.28, -0.82)] + [(math.sin(a), 0.1, math.cos(a)) for a in np.arange(22) * 2 * math.pi / 22 + 0.14]
    plates = scutes(np.asarray(centres), p0, way, size)
    dome = m.clay(k=0.006, detail=140, tris=9500, joint=0.01)
    dome.exact = False
    horny = lambda hexed: Mat(hexed, rough=0.26, fuzz=0, stuff="leather")  # noqa: E731

    def shape(p: np.ndarray) -> np.ndarray:
        q = (p - p0) / vec(size)
        flat = np.maximum(np.linalg.norm(q * vec((1, 1, 1 - 0.1 * np.sign(1))), axis=1), 0)
        taper = 1 - 0.12 * np.clip(-q[:, 2], 0, 1) ** 2  # Narrower towards the tail, like a heart.
        r_ = np.sqrt((q[:, 0] / taper) ** 2 + q[:, 1] ** 2 + q[:, 2] ** 2)
        gap = plates(p)[1]
        del flat
        return (r_ - 1 + 0.03 - 0.03 * np.clip(gap / 0.07, 0, 1)) * min(size) * 0.8

    dome._add([("torso", horny("#4c5424"), shape)], None, p0 - 0.45, p0 + 0.45)
    dome.cut(lambda p: p[:, 1] - 0.335, 0.008)
    r = np.random.default_rng(5)
    c0 = unit(np.asarray(centres, dtype=F))

    def rays(p: np.ndarray) -> np.ndarray:  # Streaks that fan out from the back corner of every plate.
        q = unit((p - p0) / vec(size))
        near = np.argmin(-(q @ c0.T), axis=1)
        d = q - c0[near] + vec((0, 0, 0.16))
        a = np.arctan2(d[:, 0], d[:, 2])
        return 0.35 - np.abs(np.sin(a * 5 + near * 1.7)) - 0.8 * noise(p, 18, 4)

    dome.patch(lambda p: rays(p) * 0.02, horny("#a08434"))
    dome.patch(lambda p: (rays(p) + 0.55) * 0.02 + 0.006, horny("#2c2c14"))
    dome.patch(lambda p: plates(p)[1] - 0.034, horny("#c0ac6c"))
    c.ball("torso", (0, 0.335, -0.03), (0.235, 0.06, 0.315), under, k=0.02)
    del r
    m.comb("body", (0, 0, -1))
    m.pose("b", head=(-10, 0, 8), armL=(0, 0, 46), armR=(0, 0, -46), legL=(0, 0, 24), legR=(0, 0, -24), body=(-8, 0, 0))
    return m


@toy
def seahorse() -> Model:
    b = _swimmer("seahorse", 56, 0.45, 190, 17000, 0.03)
    m, c = b.m, b.c
    c.exact = False
    gold, dark = Mat("#b87c1c", rough=0.4, fuzz=0, stuff="skin"), Mat("#6c4010", rough=0.45, fuzz=0, stuff="skin")
    trunk = [(0, 0.76, 0.045), (0, 0.69, -0.025), (0, 0.6, -0.03), (0, 0.48, 0.035), (0, 0.37, 0.03), (0, 0.29, 0.0)]
    coil = [(0, 0.3, 0.0), (0, 0.2, -0.045), (0, 0.11, -0.035), (0, 0.05, 0.03), (0, 0.06, 0.11), (0, 0.13, 0.135), (0, 0.175, 0.09), (0, 0.15, 0.045), (0, 0.115, 0.065)]
    c.tube(["head", "torso", "torso", "torso"], trunk, [0.05, 0.056, 0.074, 0.106, 0.088, 0.05], gold, 22, k=0.02)
    t1, t2 = m.bone("tail1", (0, 0.29, 0), "body"), m.bone("tail2", (0, 0.1, -0.03), "body")
    m.bones["tail2"].parent = "tail1"
    c.tube([t1, t2, t2], coil, [0.052, 0.04, 0.032, 0.025, 0.019, 0.013, 0.008], gold, 34, k=0.012)
    at = vec((0, 0.8, 0.095))
    b.skull, b.tilt = at, turn((16, 0, 0))
    c.ball("head", tuple(at), (0.05, 0.062, 0.078), gold, (16, 0, 0), k=0.03)
    c.limb("head", tuple(b.on_head(0, -0.012, 0.05)), tuple(b.on_head(0, -0.022, 0.2)), 0.026, 0.0165, gold, k=0.03)
    c.ball("head", tuple(b.on_head(0, -0.021, 0.21)), (0.0225, 0.026, 0.016), gold, k=0.012)
    line = np.concatenate([curve(trunk, 80), curve(coil, 110)])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])

    def along(p: np.ndarray) -> np.ndarray:
        return far[np.linalg.norm(p[:, None] - line[None], axis=2).argmin(axis=1)]

    def rings_(p: np.ndarray) -> np.ndarray:
        s = along(p)
        step = np.interp(s, [0, 0.45, 0.8, 1.4], [0.036, 0.034, 0.024, 0.015])
        return np.cos(s / step * 2 * np.pi)

    c.bumps.append(lambda p: -0.0062 * np.clip(rings_(p) * 1.6 - 0.4, 0, 1) * (p[:, 1] < 0.755) * np.interp(p[:, 1], [0, 0.3, 0.5], [0.45, 0.6, 1]))
    c.patch(lambda p: np.where(p[:, 1] < 0.755, 0.35 - rings_(p) + 1.0 * noise(p, 14, 3), 1) * 0.01 + 0.004, Mat("#e0b454", rough=0.4, fuzz=0, stuff="skin"))
    c.patch(lambda p: 0.012 + 0.03 * noise(p, 10, 6), dark)
    for i, s_ in enumerate(np.arange(0.03, 0.56, 0.0355)):  # Little spines where the rings meet the ridges.
        p0 = line[np.searchsorted(far, s_)]
        bone = "head" if s_ < 0.05 else "torso"
        for x, z in ((0.7, 0.72), (-0.7, 0.72), (0.86, -0.5), (-0.86, -0.5)):
            d = unit(vec((x, 0, z)))
            p, n = c.hit(p0 + d * 0.4, -d)
            m.solid(bone, dark, rod([p - n * 0.004, p + n * 0.012], [0.0055, 0.0012], 6, 3))
    for i in range(6):  # The coronet.
        a = i * math.pi / 3
        root = b.on_head(math.sin(a) * 0.012, 0.055, -0.03 + math.cos(a) * 0.012)
        m.solid("head", dark, rod([root, root + b.tilt @ vec((math.sin(a) * 0.016, 0.034, math.cos(a) * 0.016 - 0.006))], [0.011, 0.003], 7, 3))
    web = Mat("#d8a83c", rough=0.4, fuzz=0.1, stuff="leaf")
    fin(m, "torso", [(0, 0.53, -0.05), (0, 0.47, -0.055), (0, 0.41, -0.05)], [(0, 0.585, -0.13), (0, 0.48, -0.17), (0, 0.38, -0.12)], web, rays=17, ragged=0.05, ripple=0.003, frill=0.006)
    for s, t in LR:
        arm = m.bone(f"arm{t}", (s * 0.042, 0.785, 0.05), "head")
        fin(m, arm, [(s * 0.043, 0.8, 0.05), (s * 0.045, 0.775, 0.042)], [(s * 0.085, 0.825, 0.0), (s * 0.09, 0.765, -0.015)], web, rays=9, ragged=0.05)
    eyes(b, -0.006, 0.012, 0.021, side=74, iris="#c88c1c", white="#b87c1c", pupil=30, ring=68, lid=gold, rim=dark, out=0.46, deep=0.5, look=("open", "soft"))
    m.pose("b", head=(-10, 0, 0), tail1=(-16, 0, 0), tail2=(-62, 0, 0), armL=(0, 30, 0), armR=(0, -30, 0))
    return m


@toy
def crab() -> Model:
    m = Model("crab", yaw=8)
    body = m.bone("body", (0, 0.35, 0))
    torso = m.bone("torso", (0, 0.35, 0), body)
    m.bone("head", (0, 0.4, 0.05), body)
    red, dark, cream = Mat("#a8331c", rough=0.26, fuzz=0, stuff="leather"), Mat("#6c1c14", rough=0.3, fuzz=0, stuff="leather"), Mat("#e8c8a0", rough=0.34, fuzz=0, stuff="leather")
    c = m.clay(k=0.05, detail=150, tris=7000, joint=0.02)
    c.exact = False
    b = Build(m, c, vec((0, 0.36, 0.1)), np.eye(3, dtype=F))
    c.ball(torso, (0, 0.375, 0.02), (0.29, 0.1, 0.19), red)
    c.ball(torso, (0, 0.335, 0.02), (0.235, 0.1, 0.17), cream, k=0.02)
    for s in (-1, 1):
        for i in range(5):  # Saw teeth along the front edge of the shell.
            a = math.radians(58 - i * 11)
            c.limb(torso, (s * math.cos(a) * 0.27, 0.38, 0.02 + math.sin(a) * 0.18), (s * math.cos(a) * 0.315, 0.392, 0.03 + math.sin(a) * 0.215), 0.017, 0.004, red, k=0.012)
    c.bumps.append(lambda p: 0.006 * np.exp(-((((np.abs(p[:, 0]) - 0.09 - 0.35 * (p[:, 2] - 0.02) ** 2 * 6)) / 0.012) ** 2)) * (p[:, 1] > 0.4))
    c.weather(0.005, 26, 3, 3)
    c.patch(lambda p: 0.004 + 0.03 * noise(p, 13, 5) + 0.05 * (0.4 - p[:, 1]), dark, on=torso)
    for i in range(26):
        g = np.random.default_rng(i)
        x, z = g.uniform(-0.2, 0.2), g.uniform(-0.1, 0.15)
        p, n = c.hit((x, 1, z), (0, -1, 0))
        m.solid(torso, cream, sphere((0.005, 0.005, 0.002), 6).moved(p, facing(n)))
    # Mouthparts, folded shut like a pair of doors.
    face = m.clay(k=0.008, detail=60, tris=900, joint=0.006)
    for s in (-1, 1):
        face.limb(torso, (s * 0.021, 0.368, 0.19), (s * 0.022, 0.302, 0.168), 0.02, 0.016, red)
        face.limb(torso, (s * 0.052, 0.366, 0.186), (s * 0.05, 0.31, 0.168), 0.013, 0.011, red)
    for s, t in LR:
        stalk = m.bone(f"ear{t}", (s * 0.075, 0.41, 0.17), body)
        c.limb(stalk, (s * 0.07, 0.4, 0.17), (s * 0.085, 0.475, 0.2), 0.02, 0.0165, red, k=0.02)
        ball = vec((s * 0.087, 0.5, 0.206))
        look = facing(unit(vec((s * 0.25, 0.05, 1))))
        m.solid(stalk, Mat("#14100e", rough=0.05, fuzz=0), sphere((0.027, 0.032, 0.027), 22).moved(ball))
        m.solid(stalk, red, sphere((0.0285, 0.03, 0.026), 18).moved(ball + vec((0, -0.012, -0.0075))))
        m.solid(stalk, GLINT, sphere((0.0045, 0.0045, 0.002), 7).moved(ball + look @ vec((-0.008, 0.014, 0.0232)), look))
        feeler = [(s * 0.03, 0.4, 0.2), (s * 0.055, 0.46, 0.25), (s * 0.11, 0.5, 0.29)]
        m.solid(torso, dark, rod(feeler, [0.0045, 0.003, 0.001], 6, 10))
        arm = m.bone(f"arm{t}", (s * 0.22, 0.35, 0.12), body)
        claw = m.bone(f"claw{t}", (s * 0.4, 0.37, 0.24), arm)
        a = m.clay(k=0.014, detail=80, tris=1700, joint=0.006)
        a.limb(arm, (s * 0.2, 0.345, 0.12), (s * 0.35, 0.3, 0.16), 0.038, 0.047, red)
        a.limb(arm, (s * 0.355, 0.31, 0.17), (s * 0.4, 0.365, 0.235), 0.044, 0.04, red, k=0.004)
        a.weather(0.006, 30, 4, 3)
        a.patch(lambda p: p[:, 1] - 0.285, cream)
        h = m.clay(k=0.02, detail=96, tris=3000, joint=0.006)
        h.ball(claw, (s * 0.42, 0.455, 0.26), (0.074, 0.105, 0.054), red, (0, 0, s * -10))
        h.tube(claw, [(s * 0.46, 0.51, 0.265), (s * 0.485, 0.585, 0.27), (s * 0.455, 0.65, 0.275)], [0.042, 0.03, 0.007], red, 8)
        h.weather(0.007, 28, 6, 3)
        h.patch(lambda p: 0.605 - p[:, 1] + 0.012 * noise(p, 20, 2), Mat("#2c1814", rough=0.24, fuzz=0, stuff="leather"))
        h.patch(lambda p: d_ball(p, (s * 0.41, 0.36, 0.28), (0.07, 0.05, 0.06)) + 0.02 * noise(p, 18, 3), cream)
        a.exact = h.exact = False
        thumb = m.bone(f"nip{t}", (s * 0.388, 0.535, 0.262), claw)
        q = m.clay(k=0.012, detail=56, tris=900, joint=0.006)
        q.tube(thumb, [(s * 0.392, 0.52, 0.264), (s * 0.378, 0.59, 0.27), (s * 0.42, 0.65, 0.275)], [0.03, 0.023, 0.006], red, 8)
        q.patch(lambda p: 0.605 - p[:, 1], Mat("#2c1814", rough=0.24, fuzz=0, stuff="leather"))
        for i in range(4):
            y = 0.54 + i * 0.026
            m.solid(claw, cream, sphere((0.0075, 0.0085, 0.009), 8).moved((s * (0.447 + 0.004 * i), y, 0.268)))
        m.pose("a", **{thumb: (0, 0, s * 12)})
        for i in range(4):
            n = "FMBH"[i]
            g = m.bone(f"leg{n}{t}", (s * 0.2, 0.32, 0.09 - i * 0.07), body)
            z0, z1 = 0.09 - i * 0.07, 0.17 - i * 0.16
            l = m.clay(k=0.008, detail=70, tris=950, joint=0.006)
            knee, wrist, tip = (s * (0.37 + 0.02 * (i % 3)), 0.375, z0 * 0.6 + z1 * 0.6), (s * (0.455 + 0.012 * (i % 3)), 0.2, z1), (s * (0.49 + 0.01 * (i % 3)), 0.012, z1 * 1.12)
            l.limb(g, (s * 0.19, 0.325, z0), knee, 0.03, 0.026, red)
            l.limb(g, knee, wrist, 0.0235, 0.0185, red, k=0.004)
            l.limb(g, wrist, tip, 0.0165, 0.0035, red, k=0.004)
            l.weather(0.005, 34, i, 3)
            l.exact = False
            l.patch(lambda p: p[:, 1] - 0.07 + 0.02 * noise(p, 20, 3), dark)
            l.patch(lambda p, knee=knee: d_ball(p, knee, 0.032), cream)
            for q_ in range(7):  # Bristles.
                u = (q_ + 1) / 8
                p0 = vec(wrist) * (1 - u) + vec(tip) * u
                m.solid(g, dark, rod([p0, p0 + vec((s * 0.018, 0.012, 0.004 * (-1) ** q_))], [0.0014, 0.0004], 4, 2))
    m.pose("b", armL=(0, 0, 24), armR=(0, 0, -24), clawL=(0, 0, -8), clawR=(0, 0, 8), nipL=(0, 0, -14), nipR=(0, 0, 14), body=dict(t=(0, 0.03, 0)))
    m.traits["blinks"] = []
    return m


@toy
def octopus() -> Model:
    m = Model("octopus", yaw=0)
    body = m.bone("body", (0, 0.4, 0))
    m.bone("torso", (0, 0.4, 0), body)
    m.bone("head", (0, 0.42, 0), body)
    c = m.clay(k=0.07, detail=170, tris=10500, joint=0.03)
    red, pale, dark = wet("#94402c", 0.3), wet("#e0b49c", 0.3), wet("#54201a", 0.3)
    b = Build(m, c, vec((0, 0.5, 0.02)), np.eye(3, dtype=F))
    c.ball("head", (0.02, 0.76, -0.07), (0.185, 0.225, 0.19), red, (-18, 0, -6))
    c.ball("head", (0, 0.52, 0.01), (0.15, 0.115, 0.14), red, k=0.09)
    c.limb("torso", (0, 0.42, 0), (0, 0.34, 0), 0.125, 0.15, red, k=0.07)
    for s in (-1, 1):
        c.ball("head", (s * 0.1, 0.585, 0.075), (0.056, 0.05, 0.056), red, k=0.045)
    r = np.random.default_rng(8)
    for i in range(8):
        a = (i + 0.5) * math.pi / 4
        x, z = math.sin(a), math.cos(a)
        name = m.bone(f"leg{i}", (x * 0.13, 0.33, z * 0.12), body)
        tip = m.bone(f"tip{i}", (x * 0.33, 0.12, z * 0.27), name)
        turn_ = (1 if i % 2 else -1) * 0.5
        px, pz = z, -x
        path = [(x * 0.1, 0.37, z * 0.1), (x * 0.2, 0.25, z * 0.18), (x * 0.3, 0.085, z * 0.27), (x * 0.4 + px * 0.05 * turn_, 0.03, z * 0.36 + pz * 0.05 * turn_), (x * 0.5 + px * 0.13 * turn_, 0.045, z * 0.42 + pz * 0.13 * turn_), (x * 0.5 + px * 0.23 * turn_, 0.075, z * 0.42 + pz * 0.23 * turn_), (x * 0.43 + px * 0.24 * turn_, 0.1, z * 0.36 + pz * 0.24 * turn_), (x * 0.42 + px * 0.18 * turn_, 0.09, z * 0.35 + pz * 0.18 * turn_)]
        wide = [0.075, 0.062, 0.05, 0.04, 0.03, 0.021, 0.013, 0.006]
        c.tube([name, tip, tip], path, wide, red, 30, k=0.022)
        line = curve(path, 60)
        flow = unit(np.gradient(line, axis=0))
        w = np.interp(np.linspace(0, 1, 61), np.linspace(0, 1, 8), wide)
        under = unit(np.cross(flow, np.cross(vec((x * 0.35, -1, z * 0.35)) + 0 * flow, flow)))
        side = np.cross(flow, under)
        j = 12.0
        while j < 57:  # Two rows of suckers, smaller and smaller.
            k_ = int(j)
            for q in (-1, 1):
                p = line[k_] + unit(under[k_] * 0.62 + side[k_] * q * 0.7) * w[k_] * 0.96
                o = unit(under[k_] * 0.62 + side[k_] * q * 0.7)
                s_ = w[k_] * 0.3
                m.solid(name if k_ < 20 else tip, pale, lathe([(s_, -s_ * 0.3), (s_, s_ * 0.35), (s_ * 0.7, s_ * 0.42), (s_ * 0.3, 0.0)], 7, 50, "z").moved(p, facing(o)))
            j += max(0.9, w[k_] * 62)
        if x > 0.3:
            m.pose("b", **{name: (0, 0, 26 + 10 * z), tip: (0, 0, 24)})
        elif x < -0.3:
            m.pose("b", **{name: (0, 0, -26 - 10 * z), tip: (0, 0, -24)})
    c.weather(0.008, 22, 3, 3)
    c.exact = False
    c.patch(lambda p: 0.012 + 0.04 * noise(p, 9, 4), dark)
    c.patch(lambda p: 0.022 + 0.06 * noise(p, 16, 7), wet("#c8846c", 0.3), on=("head", "torso"))
    c.patch(lambda p: p[:, 1] - 0.03 + 0.02 * noise(p, 12, 5), pale)
    for i in range(46):  # Skin raised in points, as octopuses do when they are pretending to be rock.
        d = unit(r.normal(size=3))
        try:
            p, n = c.hit(vec((0.01, 0.7, -0.03)) + d * 0.6, -d)
        except ValueError:
            continue
        if p[1] < 0.5 or (p[2] > 0.09 and abs(p[1] - 0.58) < 0.06):
            continue
        q = r.uniform(0.006, 0.013)
        m.solid("head", red, lathe([(q * 1.3, -0.002), (q * 0.7, q * 0.5), (q * 0.25, q * 1.3), (0, q * 1.5)], 8, 80, "z").moved(p, facing(n)).toned(r.uniform(0.8, 1.5)))
    eyes(b, 0.105, 0.09, 0.0355, side=30, iris="#d8a83c", white="#c89434", pupil=1, ring=80, lid=red, rim=dark, out=0.42, look=("soft", "open"), up=4)
    for s, t in LR:  # The pupil is a bar, always level.
        e = m.bones[f"eye{t}"]
        way = unit(vec((math.sin(math.radians(s * 30)), 0.03, math.cos(math.radians(s * 30)))))
        n = unit(c.slope(vec(e.at)[None] + way * 0.05)[0] * 0.55 + way * 0.45)
        m.solid(f"eye{t}", Mat("#0c0a08", rough=0.05, fuzz=0), sphere((0.022, 0.0085, 0.006), 18).moved(vec(e.at) + n * 0.0318, facing(n)))
    m.solid("head", red, lathe([(0.03, 0), (0.026, 0.05), (0.03, 0.07), (0.022, 0.07), (0.018, 0.02), (0, 0.02)], 18, 50, "z").moved((0.13, 0.5, 0.05), (0, 62, 0)))
    m.pose("b", head=(-6, 0, 6))
    return m


@toy
def jellyfish() -> Model:
    """A compass jellyfish."""
    m = Model("jellyfish", yaw=0)
    body = m.bone("body", (0, 0.6, 0))
    m.bone("torso", (0, 0.6, 0), body)
    m.bone("head", (0, 0.6, 0), body)
    m.traits["swims"] = 1
    glass = Mat("#ffffff", rough=0.12, glow=0.12, fuzz=0.25, stuff="leaf")
    seg, rows = 104, 26
    a = np.linspace(0, 2 * np.pi, seg + 1)
    t = np.linspace(0, 1, rows + 1)
    prof = curve([(0, 0.95, 0), (0.13, 0.925, 0), (0.235, 0.83, 0), (0.285, 0.7, 0), (0.29, 0.61, 0), (0.262, 0.565, 0)], rows)
    lobes = np.cos(a * 26)[None] * np.clip((t[:, None] - 0.86) / 0.14, 0, 1)
    rad = prof[:, :1] * (1 + 0.012 * np.cos(a * 26)[None] * t[:, None] ** 3)
    p = np.stack([np.sin(a)[None] * rad, prof[:, 1:2] - 0.016 * lobes - 0.014 * (np.clip(t[:, None] - 0.86, 0, 1) / 0.14), np.cos(a)[None] * rad * 0.94], axis=2)
    n = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
    n[0] = UP
    if (n[rows // 2, 0] @ vec((0, 0, 1))) < 0:
        n = -n
    # Sixteen brown rays in Vs, and a dark cap in the middle.
    base, brown, pink = np.array(Mat("#e8c4b4").rgb), np.array(Mat("#8c3c24").rgb), np.array(Mat("#d88c8c").rgb)
    phase = np.abs(((a * 16 / (2 * np.pi)) % 1) - 0.5) * 2
    width = 0.5 * t[:, None]
    ray = np.exp(-(((phase[None] - width) / 0.12) ** 2)) * np.clip((t[:, None] - 0.24) * 6, 0, 1)
    cap = np.exp(-(((t[:, None] - 0.0) / 0.13) ** 2)) + 0.55 * np.exp(-(((t[:, None] - 0.95) / 0.05) ** 2))
    dark = np.clip(ray * 0.8 + cap, 0, 1)[..., None]
    tone = (base * (1 - 0.35 * t[:, None, None]) + pink * 0.35 * t[:, None, None]) * (1 - dark) + brown * dark
    m.solid("torso", glass, Solid(p.reshape(-1, 3).astype(F), n.reshape(-1, 3).astype(F), _grid_(rows, seg), tone.reshape(-1, 3).astype(F)))
    inner = p * vec((0.93, 1, 0.93)) - vec((0, 0.018, 0)) * 1.0
    m.solid("torso", Mat("#c88478", rough=0.3, glow=0.1, fuzz=0.2, stuff="leaf"), Solid(inner.reshape(-1, 3).astype(F), -n.reshape(-1, 3).astype(F), _grid_(rows, seg)[:, ::-1]))
    g = np.random.default_rng(3)
    for i in range(7):
        w = (i + 0.5) * 2 * math.pi / 7
        x, z = math.sin(w) * 0.09, math.cos(w) * 0.085
        up = m.bone(f"leg{i}", (x, 0.62, z), body)
        low = m.bone(f"tip{i}", (x * 1.6, 0.34, z * 1.6), up)
        frill = Mat("#e4b8ac" if i % 2 else "#d49c94", rough=0.25, glow=0.08, fuzz=0.3, stuff="leaf")
        # Arms like ruffled lace, in two lengths so that each hangs from its own bone.
        sway = 0.05 * (1 if i % 2 else -1)
        for bone, y0, y1, w0, w1 in ((up, 0.7, 0.36, 0.05, 0.052), (low, 0.365, 0.04 + 0.05 * (i % 3), 0.052, 0.008)):
            k = 40
            y = np.linspace(y0, y1, k + 1)
            f = (0.7 - y) / 0.66
            mid = np.stack([x * (1 + f) + sway * np.sin(f * 5), y, z * (1 + f) + sway * 0.5 * np.cos(f * 4)], axis=1)
            half = np.interp(np.linspace(0, 1, k + 1), [0, 0.5, 1], [w0, (w0 + w1) / 2 * 1.1, w1])
            for q in (0, 1):
                d = vec((math.cos(w + q * 1.57), 0, -math.sin(w + q * 1.57)))
                e = vec((d[2], 0, -d[0]))
                u = np.linspace(-1, 1, 7)
                v = mid[:, None] + d * (half[:, None] * u[None])[..., None] + e * (0.02 * np.sin(y[:, None] * 95 + u[None] * 1.4 + q) * np.abs(u[None]) ** 1.5 * (half[:, None] / 0.05))[..., None]
                nn = unit(np.cross(np.gradient(v, axis=0), np.gradient(v, axis=1)))
                m.solid(bone, frill, Solid(v.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), _grid_(k, 6), (np.interp(np.abs(u), [0, 1], [0.75, 1.15])[None, :, None] * np.ones((k + 1, 7, 3))).reshape(-1, 3).astype(F)))
        for j in range(4):  # Tentacles, as fine as thread.
            q = w + (j - 1.5) * 0.21
            r_ = 0.272
            top = vec((math.sin(q) * r_, 0.57, math.cos(q) * r_ * 0.94))
            drift = g.uniform(-0.04, 0.04, 6)
            mid_ = [top, top + vec((drift[0], -0.13, drift[1])), top + vec((drift[2], -0.27, drift[3]))]
            end = [mid_[2], top + vec((drift[4], -0.4, drift[5])), top + vec((drift[1] * 1.4, -0.53 + 0.1 * g.random(), drift[0]))]
            m.solid(up, frill, rod(mid_, [0.0042, 0.0034, 0.003], 4, 8))
            m.solid(low, frill, rod(end, [0.003, 0.0024, 0.0008], 4, 8))
        m.pose("b", **{up: (z * 130, 0, x * 190), low: (0, 0, x * 260)})
    m.pose("b", body=dict(t=(0, 0.05, 0)), torso=dict(s=(1.12, 0.94, 1.12)))
    return m


def _grid_(nu: int, nv: int) -> np.ndarray:
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    a = (i * (nv + 1) + j).ravel()
    return np.concatenate([np.stack([a, a + nv + 1, a + 1], 1), np.stack([a + nv + 1, a + nv + 2, a + 1], 1)])


@toy
def starfish() -> Model:
    m = Model("starfish", yaw=0)
    body = m.bone("body", (0, 0.48, 0))
    m.bone("torso", (0, 0.48, 0), body)
    m.bone("head", (0, 0.48, 0), body)
    c = m.clay(k=0.07, detail=150, tris=9000)
    c.exact = False
    orange, deep, pale = Mat("#c8582c", rough=0.62, fuzz=0, stuff="leather"), Mat("#8c2c1c", rough=0.6, fuzz=0, stuff="leather"), Mat("#ecd0a4", rough=0.55, fuzz=0, stuff="coral")
    c.ball("torso", (0, 0.47, 0), (0.15, 0.15, 0.085), orange)
    g = np.random.default_rng(7)
    lines = []
    for i, name in enumerate(("top", "armL", "legL", "legR", "armR")):
        a = i * 2 * math.pi / 5
        x, y = math.sin(a), math.cos(a)
        bone = m.bone(name, (x * 0.16, 0.47 + y * 0.16, 0), body)
        bend = (0.0, 0.07, -0.05, 0.06, -0.06)[i]
        path = [(x * 0.08, 0.47 + y * 0.08, 0), (x * 0.25 + y * bend * 0.4, 0.47 + y * 0.25 - x * bend * 0.4, 0.004), (x * 0.42 + y * bend, 0.47 + y * 0.42 - x * bend, -0.006), (x * 0.5 + y * bend * 1.7, 0.47 + y * 0.5 - x * bend * 1.7, 0.012)]
        c.tube(bone, path, [0.105, 0.075, 0.05, 0.02], orange, 14, k=0.05)
        lines.append((bone, curve(path, 26), np.interp(np.linspace(0, 1, 27), [0, 0.33, 0.66, 1], [0.105, 0.075, 0.05, 0.02]), vec((y, -x, 0))))
    c.weather(0.008, 24, 3, 3)
    c.patch(lambda p: 0.02 + 0.05 * noise(p, 11, 6) - 0.4 * np.clip(0.03 - p[:, 2], 0, 0.1), deep)

    def knob(bone: str, at: np.ndarray, r: float) -> None:
        try:
            p, n = c.hit(at + vec((0, 0, 1)), (0, 0, -1))
        except ValueError:
            return
        m.solid(bone, pale, sphere((r, r, r * 0.85), 8).moved(p + n * r * 0.15).toned(g.uniform(0.8, 1.15)))

    for bone, line, w, side in lines:  # Rows of little knobs, a big one every so often, along each arm and beside it.
        for j in range(3, 26):
            knob(bone, line[j], w[j] * (0.2 if j % 2 else 0.12))
            for q in (-0.42, 0.42, -0.74, 0.74):
                if (j + int(q * 10)) % 2:
                    knob(bone, line[j] + side * w[j] * q + g.normal(0, 0.002, 3), w[j] * (0.1 if abs(q) < 0.5 else 0.085))
    for i in range(26):
        a, q = i * 2.4, 0.024 * math.sqrt(i)
        knob("torso", vec((math.sin(a) * q, 0.47 + math.cos(a) * q, 0)), 0.0085 if i % 3 else 0.013)
    m.pose("b", armL=(0, 0, 24), armR=(0, 0, -24), legL=(0, 0, 12), legR=(0, 0, -12), body=dict(t=(0, 0.04, 0)))
    return m


@toy
def clam() -> Model:
    """A giant clam, with a pearl."""
    m = Model("clam", yaw=14)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.2, 0), body)
    m.bone("head", (0, 0.2, 0), body)
    chalk, stain, nacre = Mat("#d4c8b0", rough=0.72, fuzz=0, stuff="coral"), Mat("#8c7c54", rough=0.8, fuzz=0, stuff="coral"), Mat("#ecd8d4", rough=0.12, metal=0.25, fuzz=0)
    FOLDS = 5

    def wave(p: np.ndarray) -> np.ndarray:  # Deep folds, fanning out from the hinge.
        a = np.arctan2(p[:, 0], p[:, 2] + 0.34)
        return np.cos(a * FOLDS * 2.05) * np.clip((p[:, 2] + 0.26) * 3.4, 0, 1)

    def shell(bone: str, up: int) -> None:
        c = m.clay(k=0.014, detail=150, tris=9000, joint=0.01)
        c.exact = False

        def body_(p: np.ndarray) -> np.ndarray:
            q = p - vec((0, 0.22, 0.02))
            grow = 1 + 0.1 * wave(p)
            r = np.sqrt((q[:, 0] / (0.4 * grow)) ** 2 + (q[:, 1] / (0.25 * grow)) ** 2 + (q[:, 2] / (0.3 * grow)) ** 2)
            return (r - 1) * 0.2

        def lip(p: np.ndarray) -> np.ndarray:  # Where the two halves meet, up and down like a zip.
            return up * (p[:, 1] - 0.22 - 0.045 * wave(p) * np.clip(np.hypot(p[:, 0] / 0.4, (p[:, 2] - 0.02) / 0.3), 0, 1.1) ** 3)

        c._add([(bone, chalk, body_)], None, vec((-0.48, -0.1, -0.36)), vec((0.48, 0.54, 0.42)))
        c.cut(lip, 0.006)
        c.cut(lambda p: body_(p) + 0.03, 0.01)
        far = lambda p: np.sqrt(p[:, 0] ** 2 + (p[:, 2] + 0.3) ** 2 + (p[:, 1] - 0.22) ** 2)  # noqa: E731
        c.bumps.append(lambda p: 0.007 * (((far(p) * 26 + 0.4 * noise(p, 6, 2)) % 1) - 0.5) * (body_(p) > -0.012))
        c.weather(0.006, 18, 2 + up, 4)
        c.patch(lambda p: 0.03 + 0.08 * noise(p, 7, 4) - 0.1 * np.clip(0.02 - p[:, 2], 0, 0.3), stain)
        c.patch(lambda p: body_(p) + 0.012, nacre)

    lid = m.bone("lid", (0, 0.22, -0.25), body)
    shell("torso", -1)
    shell(lid, 1)
    # The mantle: a velvety frill, blue and green, that never shows its edge.
    n, rows = 120, 10
    a = np.linspace(-1.95, 1.95, n + 1)
    for bone, up in (("torso", -1), (lid, 1)):
        rim = np.stack([np.sin(a) * 0.375, np.full(n + 1, 0.22), 0.02 + np.cos(a) * 0.285], axis=1)
        w = wave(rim)
        rim = rim * vec((1, 1, 1)) + np.stack([np.sin(a) * 0.028 * w, 0.045 * w, np.cos(a) * 0.028 * w], axis=1)
        t = np.linspace(0, 1, rows + 1)
        mid = vec((0, 0.22 + up * 0.09, 0.03))
        p = rim[:, None] * (1 - 0.42 * t[None, :, None]) + mid * 0.42 * t[None, :, None]
        p[..., 1] += up * 0.03 * np.sin(t * np.pi)[None] - up * 0.018 * np.exp(-((t / 0.25) ** 2))[None] + 0.009 * np.sin(a * 26)[:, None] * np.sin(t * np.pi)[None]
        nn = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
        if nn[n // 2, 4, 1] * -up < 0:
            nn = -nn
        blue, green, black = (np.array(Mat(h).rgb) for h in ("#1c4c9c", "#3c9c7c", "#101424"))
        speck = np.clip(noise(p.reshape(-1, 3).astype(F), 46, 5).reshape(n + 1, rows + 1) * 5, 0, 1)[..., None]
        hem = np.exp(-((t / 0.12) ** 2))[None, :, None]
        tone = (blue * (1 - speck) + green * speck) * (1 - hem) + black * hem
        m.solid(bone, Mat("#ffffff", rough=0.24, fuzz=0.5, stuff="skin"), Solid(p.reshape(-1, 3).astype(F), nn.reshape(-1, 3).astype(F), _grid_(n, rows), tone.reshape(-1, 3).astype(F)))
    flesh = m.clay(k=0.03, detail=60, tris=1200, joint=0.01)
    flesh.ball("torso", (0, 0.12, 0.02), (0.27, 0.07, 0.19), wet("#c89c8c", 0.2))
    flesh.weather(0.012, 14, 3, 3)
    m.solid("torso", Mat("#f0e8e4", rough=0.1, metal=0.35, fuzz=0.3), sphere(0.088, 34).moved((0, 0.245, 0.06)))
    m.pose("a", lid=(-3, 0, 0))
    m.pose("b", lid=(-58, 0, 0))
    return m


@toy
def chest() -> Model:
    m = Model("chest", yaw=24)
    body = m.bone("body", (0, 0.2, 0))
    lid = m.bone("lid", (0, 0.42, -0.24), body)
    oak = lambda hexed="#6c4828": timber(hexed, "x", 0.7)  # noqa: E731
    iron = steel("#4c4038", 0.56)
    r = np.random.default_rng(2)
    for i in range(4):  # Planks, a little uneven, with gaps between them.
        y, h = 0.068 + i * 0.1, 0.0485
        shade = lambda: r.uniform(0.75, 1.25)  # noqa: E731
        for z in (0.25, -0.25):
            m.solid(body, oak(), block((0.41, h, 0.016), 0.005, 2).moved((r.normal(0, 0.002), y, z + r.normal(0, 0.0015))).toned(shade()))
        for x in (-0.4, 0.4):
            m.solid(body, timber("#6c4828", "z", 0.7), block((0.016, h, 0.236), 0.005, 2).moved((x, y, 0)).toned(shade()))
    m.solid(body, oak("#4c3018"), block((0.385, 0.012, 0.236), 0.004).moved((0, 0.032, 0)))
    n = 9
    for i in range(n):  # The lid is a barrel of narrow staves.
        a0 = -math.pi / 2 + math.pi * (i + 0.5) / n
        z, y = math.sin(a0) * 0.243, 0.43 + math.cos(a0) * 0.215
        m.solid(lid, oak(), block((0.41, 0.012, 0.0445), 0.005, 2).moved((r.normal(0, 0.002), y, z), (math.degrees(a0), 0, 0)).toned(r.uniform(0.75, 1.25)))
    for x in (-0.4, 0.4):
        half = [(math.sin(t) * 0.232, math.cos(t) * 0.205) for t in np.linspace(-math.pi / 2, math.pi / 2, 19)]
        g = m.clay(k=0.004, detail=60, tris=700, joint=0.004)
        g.slab(lid, (x, 0.43, 0), np.asarray(half, dtype=F), 0.015, timber("#6c4828", "z", 0.7), (0, 90, 0), soft=0.004)
    for x in (-0.3, 0.3):  # Iron straps with rivets.
        for z in (0.268, -0.268):
            m.solid(body, iron, block((0.032, 0.195, 0.0035), 0.0015).moved((x, 0.218, z)))
        m.solid(body, iron, block((0.032, 0.0035, 0.268), 0.0015).moved((x, 0.022, 0)))
        band = [(math.sin(t) * 0.258, 0.43 + math.cos(t) * 0.231) for t in np.linspace(-math.pi / 2, math.pi / 2, 25)]
        for (z0, y0), (z1, y1) in zip(band, band[1:]):
            a0 = math.degrees(math.atan2(-(y1 - y0), z1 - z0))
            m.solid(lid, iron, block((0.032, 0.0032, 0.0165), 0.001).moved((x, (y0 + y1) / 2, (z0 + z1) / 2), (a0, 0, 0)))
        rivets = [(body, (x + q, y, 0.272), (0, 0, 1)) for q in (-0.017, 0.017) for y in (0.05, 0.13, 0.22, 0.31, 0.39)]
        rivets += [(lid, (x + q, 0.43 + math.cos(t) * 0.235, math.sin(t) * 0.262), (0, math.cos(t), math.sin(t))) for q in (-0.017, 0.017) for t in np.linspace(-1.4, 1.4, 7)]
        for bone, at, way in rivets:
            m.solid(bone, iron, sphere((0.0072, 0.0072, 0.005), 6).moved(at, facing(unit(vec(way)))).toned(1.5))
    for y, h in ((0.025, 0.018), (0.405, 0.014)):
        m.solid(body, iron, block((0.415, h, 0.0035), 0.0015).moved((0, y, 0.2695)), block((0.0035, h, 0.268), 0.0015).moved((0.418, y, 0)), block((0.0035, h, 0.268), 0.0015).moved((-0.418, y, 0)))
    m.solid(lid, iron, block((0.415, 0.013, 0.004), 0.0015).moved((0, 0.442, 0.262)))
    for x in (-0.424, 0.424):
        m.solid(body, iron, ring(0.045, 0.0085, 24, 9, "x").moved((x * 1.02, 0.25, 0)), block((0.004, 0.018, 0.04), 0.003).moved((x, 0.292, 0)))
    m.solid(lid, BRASS, block((0.045, 0.055, 0.005), 0.006).moved((0, 0.415, 0.278)))
    m.solid(lid, BRASS, cylinder(0.018, 0.004, 0.002, 20, "z").moved((0, 0.41, 0.284)))
    m.solid(lid, Mat("#0c0a08", rough=0.8, fuzz=0), cylinder(0.0065, 0.004, 0.001, 12, "z").moved((0, 0.415, 0.2862)), block((0.003, 0.0085, 0.004), 0.001).moved((0, 0.404, 0.2862)))
    loot = m.bone("loot", (0, 0.32, 0), body)
    pile = m.clay(k=0.01, detail=60, tris=900)
    pile.ball(loot, (0, 0.33, 0), (0.35, 0.12, 0.2), steel("#8c6418", 0.4))
    coin = steel("#d09c30", 0.2)
    disc = lathe([(0, 0.0028), (0.0175, 0.0028), (0.0195, 0.0046), (0.0225, 0.004), (0.0225, -0.004)][::-1], 10, 30)
    for i in range(140):
        a, q = i * 2.4, 0.0285 * math.sqrt(i + 0.3)
        x, z = math.sin(a) * q, math.cos(a) * q * 0.56
        if abs(x) > 0.355:
            continue
        y = 0.33 + 0.12 * math.sqrt(max(0, 1 - (x / 0.36) ** 2 - (z / 0.21) ** 2)) + 0.004
        m.solid(loot, coin if i % 7 else steel("#c8c8c4", 0.2), disc.moved((x, y, z), (r.normal(0, 24) + z * 110, r.uniform(0, 360), r.normal(0, 24) - x * 60), 1.25).toned(r.uniform(0.8, 1.1)))
    for (x, y, z), hexed, q in (((0.13, 0.468, 0.1), "#9c0c24", 0.03), ((-0.11, 0.476, 0.09), "#0c3c9c", 0.033), ((0.02, 0.49, -0.02), "#0c7c44", 0.034), ((-0.24, 0.437, 0.03), "#6c1c8c", 0.026), ((0.25, 0.43, 0.02), "#d8e4ec", 0.022)):
        gem = lathe([(0, -q), (q, -q * 0.12), (q, q * 0.08), (q * 0.62, q * 0.46), (0, q * 0.46)], 8, 5)
        m.solid(loot, Mat(hexed, rough=0.03, metal=0.35, glow=0.06, fuzz=0), gem.moved((x, y, z), (r.uniform(-25, 25), r.uniform(0, 90), r.uniform(-25, 25))))
    beads = curve([(-0.2, 0.46, 0.12), (-0.05, 0.478, 0.16), (0.08, 0.462, 0.2), (0.14, 0.44, 0.262), (0.165, 0.385, 0.285), (0.12, 0.3, 0.284), (0.06, 0.3, 0.284), (0.03, 0.36, 0.284)], 42)
    string = m.bone("beads", (0, 0.44, 0.2), body)
    m.only("b", string)
    for p in beads:
        m.solid(string, Mat("#ece4dc", rough=0.14, metal=0.3, fuzz=0.2), sphere(0.0092, 7).moved(p))
    m.pose("a", loot=dict(t=(0, -0.09, 0), s=0.96))
    m.pose("b", lid=(-74, 0, 0), body=dict(t=(0, 0.02, 0)))
    m.traits["glints"] = 1
    m.bright = {"loot"}
    return m
