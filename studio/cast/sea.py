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


def _fishy_eye(b: Build, x: float, y: float, r: float, iris: str, skin: Mat, bone: str = "torso", side: float = 76, pupil: float = 40, look: tuple[str, str] = ("open", "open")) -> None:
    eyes(b, x, y, r, side=side, iris=iris, white=iris, pupil=pupil, ring=78, lid=skin, rim=Mat("#2c1c14", rough=0.3, fuzz=0), out=0.4, deep=0.6, bone=bone, look=look)


@toy
def jellyfish() -> Model:
    """A compass jellyfish."""
    m = Model("jellyfish", yaw=0)
    body = m.bone("body", (0, 0.6, 0))
    m.bone("torso", (0, 0.6, 0), body)
    m.bone("head", (0, 0.6, 0), body)
    m.traits |= {"swims": 1, "strokes": "jellyfish"}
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
