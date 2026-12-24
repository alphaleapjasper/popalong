"""Coco the chameleon, and the bright things Coco copies."""
from growth import blades, bloom, crown, leafy, leaves, limb, petal, scatter, sprigs, wander
from kinds import *  # noqa: F403
from workshop import toy

SUMMER, STALK = leafy("#4c7030"), leafy("#64803a")


def _coco(name: str, skin: Mat, pale: Mat, dark: Mat, rainbow: bool = False) -> Model:
    """A chameleon: a casque on its head, eyes on turrets, mitten feet, and a tail like a watch spring."""
    m = Model(name, yaw=54)
    body = m.bone("body", (0, 0.36, 0))
    torso = m.bone("torso", (0, 0.36, 0), body)
    m.bone("head", (0, 0.5, 0.18), body)
    c = m.clay(k=0.05, detail=160, tris=11000, joint=0.022)
    b = Build(m, c)
    # Tall and narrow, like a leaf on edge.
    c.ball(torso, (0, 0.43, -0.04), (0.092, 0.165, 0.25), skin)
    c.ball(torso, (0, 0.36, 0.0), (0.105, 0.11, 0.2), skin)
    c.limb(torso, (0, 0.46, 0.14), (0, 0.5, 0.25), 0.1, 0.075, skin)
    at = vec((0, 0.535, 0.33))
    b.skull, b.tilt = at, turn((6, 0, 0))
    c.ball("head", tuple(at), (0.074, 0.082, 0.115), skin, (6, 0, 0), k=0.05)
    c.limb("head", tuple(b.on_head(0, -0.012, 0.05)), tuple(b.on_head(0, -0.018, 0.17)), 0.056, 0.03, skin, k=0.03)
    c.limb("head", tuple(b.on_head(0, 0.05, 0.0)), tuple(b.on_head(0, 0.175, -0.155)), 0.05, 0.014, skin, k=0.05)
    c.limb("head", tuple(b.on_head(0, -0.05, -0.02)), tuple(b.on_head(0, -0.048, 0.14)), 0.05, 0.026, skin, k=0.02)
    for s in (-1, 1):  # Ridges from the snout to the point of the casque.
        c.tube("head", [tuple(b.on_head(s * q[0], q[1], q[2])) for q in ((0.018, 0.03, 0.17), (0.05, 0.062, 0.07), (0.056, 0.09, -0.04), (0.008, 0.176, -0.15))], [0.009, 0.013, 0.012, 0.008], skin, 12, k=0.012)
    r = np.random.default_rng(3)
    for i in range(30):  # A crest of little teeth all along the back.
        t = i / 29
        p, _ = c.hit((0, 1.2, 0.2 - 0.5 * t), (0, -1, 0))
        c.limb(torso, p - vec((0, 0.01, 0)), p + vec((0, 0.024 * (1 - 0.6 * t), -0.012)), 0.0085, 0.002, pale, k=0.004)
    for i in range(12):
        p, _ = c.hit((0, -0.4, 0.42 - 0.026 * i), (0, 1, 0))
        c.limb("head" if i < 7 else torso, p + vec((0, 0.008, 0)), p - vec((0, 0.017, 0.006)), 0.0065, 0.002, pale, k=0.004)
    for s, t in LR:
        for z, n, lean in ((0.13, "F", 0.05), (-0.2, "B", -0.05)):
            g = m.bone(f"leg{n}{t}", (s * 0.07, 0.36, z), body)
            elbow, wrist = (s * 0.17, 0.235, z + lean), (s * 0.135, 0.075, z + 0.02)
            c.limb(g, (s * 0.06, 0.37, z), elbow, 0.044, 0.027, skin, k=0.03)
            c.limb(g, elbow, wrist, 0.027, 0.021, skin, k=0.012)
            for toe in (-1, 1):  # Toes grown together in bundles, for gripping twigs.
                c.limb(g, wrist, (s * 0.135 + toe * 0.036, 0.022, z + 0.05), 0.02, 0.0185, skin, k=0.01)
                for e in (-1, 0, 1):
                    tip = vec((s * 0.135 + toe * 0.043 + e * 0.009, 0.014, z + 0.072))
                    m.solid(g, CLAW, rod([tip, tip + vec((toe * 0.004, -0.008, 0.012))], [0.0042, 0.0008], 5, 2))
    spiral = [(0, 0.42, -0.26), (0, 0.36, -0.38), (0, 0.27, -0.47)]
    for i in range(20):
        a, q = i * 0.52, 0.125 * (1 - i / 21) ** 0.9
        spiral.append((0.012 * math.sin(i), 0.2 - math.cos(a) * q * -0.2 - math.sin(a) * q * 0.0 + q * math.cos(a + 1.4), -0.55 - q * math.sin(a + 1.4) * -1 + 0.02))
    t1 = m.bone("tail1", (0, 0.42, -0.24), body)
    t2 = m.bone("tail2", (0, 0.29, -0.45), t1)
    c.tube([t1, t1, t2, t2, t2], spiral, [0.068, 0.05, 0.036, 0.028, 0.02, 0.014, 0.009], skin, 60, k=0.03)
    if rainbow:
        for i, hexed in enumerate(("#c8741c", "#c8a828", "#4c8c34", "#2c6c94", "#64448c"), 1):  # Bands from nose to tail.
            c.patch(lambda p, i=i: p[:, 2] - (0.3 - i * 0.15) - 0.25 * (p[:, 1] - 0.4) + 0.03 * noise(p, 9, i), scaly(hexed, 0.46), on=(torso, "legFL", "legFR", "legBL", "legBR", t1, t2))
        c.patch(lambda p: 0.36 - p[:, 2] + (p[:, 1] - 0.55) * 0.5 + 0.02 * noise(p, 14, 2), scaly("#c8741c", 0.46), on="head")
    else:
        for i in range(5):
            c.patch(lambda p, i=i: np.abs(((p[:, 2] + 0.35 * (p[:, 1] - 0.4) + 0.03 * noise(p, 8, 3)) / 0.105) % 1 - 0.5) * 0.105 - 0.013 + 0.02 * noise(p, 13, 5), dark, on=(torso, t1))
        for s in (-1, 1):
            c.patch(lambda p, s=s: d_limb(p, (s * 0.1, 0.49, 0.16), (s * 0.1, 0.46, -0.18), 0.012, 0.009) + 0.008 * noise(p, 26, 4), pale, on=torso)
    lips(b, -0.034, 0.06, -0.02, smile=0.3, mat=Mat("#4c4438", rough=0.5, fuzz=0), thick=0.0034)
    # Each eye is a cone of skin with only the pupil showing, and looks wherever it likes.
    for s, t in LR:
        way = unit(vec((s * 0.86, 0.14, 0.5)))
        p = b.on_head(s * 0.058, 0.026, 0.045)
        e = m.bone(f"eye{t}", tuple(p), "head")
        f = facing(way)
        m.solid(e, replace(skin, stuff="scales"), sphere(0.05, 26).moved(p))
        for k in range(4):
            m.solid(e, dark if not rainbow else scaly("#c8a828", 0.46), ring(0.044 - 0.0085 * k, 0.0042, 28, 6, "z").moved(p + way * (0.026 + 0.0085 * k), f))
        m.solid(e, _iris(), sphere(0.0165, 18).moved(p + way * 0.0405))
        m.solid(e, Mat("#0c0a08", rough=0.04, fuzz=0), sphere((0.0094, 0.0094, 0.004), 14).moved(p + way * 0.0555, f))
        m.solid(e, GLINT, sphere(0.0024, 6).moved(p + way * 0.0592 + f @ vec((-0.003, 0.004, 0)), f))
    m.traits["blinks"] = ["eyeL", "eyeR"]
    tongue = m.bone("tongue", tuple(b.on_head(0, -0.034, 0.17)), "head")
    m.solid(tongue, TONGUE_WET, rod([b.on_head(0, -0.03, 0.12), b.on_head(0, -0.036, 0.24), b.on_head(0, -0.02, 0.32)], [0.013, 0.0095, 0.019], 12, 14), sphere((0.022, 0.024, 0.021), 14).moved(b.on_head(0, -0.018, 0.33)))
    if not rainbow:
        m.only("b", tongue)
        m.pose("b", head=(-6, 0, 7), tail2=(18, 0, 0))
    else:
        m.hidden["a"].add(tongue)
        m.hidden["b"].add(tongue)
        m.pose("b", body=dict(r=(-20, 0, 0), t=(0, 0.06, 0)), legFL=(-40, 0, 20), legFR=(-40, 0, -20), head=(6, 0, 8), tail2=(0, 0, 24))
    del r
    return m


def _iris() -> Mat:
    return Mat("#a87424", rough=0.06, fuzz=0)


@toy
def coco() -> Model:
    """Pale all over, because the app dyes this one whatever colour is wanted."""
    return _coco("coco", scaly("#ece6da", 0.46), scaly("#fcf8f0", 0.46), scaly("#a8a094", 0.46))


@toy
def coco_rainbow() -> Model:
    return _coco("coco-rainbow", scaly("#a82c20", 0.46), scaly("#e4d0a0", 0.46), scaly("#6c2018", 0.46), rainbow=True)


def froggy(name: str, green: Mat, pale: Mat, dark: Mat, look: tuple[str, str]) -> Build:
    """A frog, squatting: no neck, a wide mouth, and eyes on top."""
    m = Model(name, yaw=26)
    body = m.bone("body", (0, 0.2, 0))
    torso = m.bone("torso", (0, 0.2, 0), body)
    m.bone("head", (0, 0.4, 0.06), body)
    c = m.clay(k=0.06, detail=140, tris=9000, joint=0.024)
    b = Build(m, c, vec((0, 0.5, 0.14)), turn((-14, 0, 0)))
    c.ball(torso, (0, 0.25, -0.06), (0.19, 0.17, 0.24), green, (-34, 0, 0))
    c.ball(torso, (0, 0.33, 0.07), (0.17, 0.16, 0.14), green)
    c.ball("head", (0, 0.49, 0.13), (0.19, 0.105, 0.19), green, (-14, 0, 0), k=0.07)
    c.ball("head", tuple(b.on_head(0, -0.02, 0.12)), (0.125, 0.06, 0.09), green, (-14, 0, 0), k=0.05)
    for s, t in LR:
        c.ball("head", tuple(b.on_head(s * 0.105, 0.09, 0.02)), (0.064, 0.056, 0.064), green, k=0.035)
        a = m.bone(f"arm{t}", (s * 0.13, 0.3, 0.12), body)
        elbow, wrist = (s * 0.2, 0.17, 0.12), (s * 0.15, 0.045, 0.23)
        c.limb(a, (s * 0.125, 0.31, 0.11), elbow, 0.046, 0.036, green, k=0.03)
        c.limb(a, elbow, wrist, 0.036, 0.026, green, k=0.015)
        g = m.bone(f"leg{t}", (s * 0.15, 0.17, -0.12), body)
        knee, heel = (s * 0.26, 0.2, 0.1), (s * 0.22, 0.045, -0.12)
        c.limb(g, (s * 0.12, 0.17, -0.14), knee, 0.075, 0.056, green, k=0.03)
        c.limb(g, knee, heel, 0.05, 0.034, green, k=0.01)
        c.limb(g, heel, (s * 0.29, 0.024, 0.12), 0.026, 0.022, green, k=0.01)
        for bone, base, reach, deg in ((a, wrist, 0.095, (-46, -14, 18, 52)), (g, (s * 0.29, 0.024, 0.12), 0.14, (-40, -14, 10, 34, 60))):
            tips = []
            for d in deg:
                w = math.radians(d * s)
                tip = vec(base) + vec((math.sin(w) * reach, 0, math.cos(w) * reach))
                tip[1] = 0.013
                tips.append(tip)
                c.limb(bone, (base[0], 0.024, base[2]), tuple(tip), 0.0165, 0.0095, green, k=0.012)
                c.ball(bone, tuple(tip), (0.0165, 0.0105, 0.0165), green, k=0.006)
            if bone == g:
                for p, q in zip(tips, tips[1:]):
                    v = np.stack([vec((base[0], 0.02, base[2])), p, (p + q) / 2 * 0.72 + vec((base[0], 0.012, base[2])) * 0.28, q])
                    m.solid(bone, green, Solid(v.astype(F), np.tile(UP, (4, 1)).astype(F), np.array([(0, 1, 2), (0, 2, 3)])))
    c.weather(0.004, 24, 2, 2)
    c.patch(lambda p: d_ball(p, (0, 0.24, 0.16), (0.14, 0.2, 0.13)) + 0.02 * noise(p, 9, 3), pale, on=torso)
    to = np.linalg.inv(b.tilt)
    c.patch(lambda p: ((p - b.skull) @ to.T)[:, 1] + 0.052 + 0.12 * np.abs(p[:, 0]), pale, on="head")
    r = np.random.default_rng(6)
    for i in range(30):
        x, z = r.uniform(-0.2, 0.2), r.uniform(-0.28, 0.12)
        c.patch(lambda p, x=x, z=z, q=r.uniform(0.01, 0.028): np.maximum(d_ball(p * vec((1, 0.2, 1)), (x, 0.07, z), (q, 1, q * 1.2)) + 0.006 * noise(p, 26, 2), 0.2 - p[:, 1]), dark)
    lips(b, -0.044, 0.175, -0.06, smile=0.14, mat=Mat("#2c3420", rough=0.3, fuzz=0), thick=0.0042)
    for s in (-1, 1):
        m.solid("head", Mat("#1c2414", rough=0.4, fuzz=0), sphere((0.006, 0.004, 0.004), 7).moved(c.hit(b.on_head(s * 0.032, 0.6, 0.165), -(b.tilt @ vec((0, 1, 0))))[0]))
    eyes(b, 0.105, 0.092, 0.0445, side=34, iris="#b88c24", white="#b88c24", pupil=26, ring=74, lid=green, rim=Mat("#1c2414", rough=0.3, fuzz=0), look=look, out=0.5, up=8)
    return b


@toy
def frog_green() -> Model:
    b = froggy("frog-green", wet("#648c34", 0.2), wet("#dcdcac", 0.2), wet("#3c5c20", 0.2), ("open", "wide"))
    m = b.m
    m.pose("b", body=dict(r=(-14, 0, 0), t=(0, 0.1, 0)), legL=(30, 0, 14), legR=(30, 0, -14), armL=(-60, 0, 40), armR=(-60, 0, -40))
    return m


def _wing(m: Model, bone: str, at: Vec, outline: np.ndarray, base: str, rim: str, spots: Sequence[tuple[float, float, float]], root: Vec, flip: int) -> None:
    """A butterfly's wing: thinner than paper, with dark veins fanning out from the shoulder and a dusted edge."""
    from scipy.spatial import Delaunay

    g = np.random.default_rng(4)
    flat = np.vstack([outline] + [outline * k + vec(root)[:2] * (1 - k) for k in (0.95, 0.9, 0.82, 0.72, 0.6, 0.48, 0.36, 0.24, 0.12)])
    flat = np.vstack([flat, flat[len(outline):] * 0.97 + g.normal(0, 0.004, (len(flat) - len(outline), 2))])
    tri = Delaunay(flat).simplices
    tri = tri[d_outline(flat[tri].mean(axis=1).astype(F), outline.astype(F)) < 0]
    # Finer, so that the pattern is crisp.
    for _ in range(1):
        a, b, c = flat[tri[:, 0]], flat[tri[:, 1]], flat[tri[:, 2]]
        n = len(flat)
        k = len(tri)
        flat = np.vstack([flat, (a + b) / 2, (b + c) / 2, (c + a) / 2])
        ab, bc, ca = n + np.arange(k), n + k + np.arange(k), n + 2 * k + np.arange(k)
        tri = np.concatenate([np.stack(q, axis=1) for q in ((tri[:, 0], ab, ca), (ab, tri[:, 1], bc), (ca, bc, tri[:, 2]), (ab, bc, ca))])
    edge = -d_outline(flat.astype(F), outline.astype(F))
    d = flat - vec(root)[:2]
    a, q = np.arctan2(d[:, 1], np.abs(d[:, 0])), np.hypot(d[:, 0], d[:, 1])
    vein = np.minimum(np.abs(((a * 4.6 + 0.3 * q) % 1) - 0.5) * q / 4.6 * 6.28 / 6.28, 1)
    vein = np.exp(-((vein / 0.0036) ** 2)) * np.clip(q * 6, 0, 1)
    dark = np.clip(np.maximum(vein, np.clip((0.036 - edge + 0.012 * noise(np.hstack([flat, flat[:, :1] * 0]).astype(F), 26, 3)) / 0.012, 0, 1)), 0, 1)
    hue, black, white = np.array(Mat(base).rgb), np.array(Mat(rim).rgb), np.array(Mat("#f0e4cc").rgb)
    tone = hue * (0.78 + 1.0 * q[:, None]) * (1 - dark[:, None]) + black * dark[:, None]
    for x, y, r in spots:
        near = np.clip((r - np.hypot(flat[:, 0] - x * flip, flat[:, 1] - y)) / 0.004, 0, 1)[:, None]
        tone = tone * (1 - near) + white * near
    z = 0.05 * np.abs(flat[:, 0]) ** 1.5 + 0.006 * vein
    v = np.hstack([flat, z[:, None]]) + vec(at)
    mat = Mat("#ffffff", rough=0.7, fuzz=0.35, stuff="leaf")
    m.solid(bone, mat, Solid(v.astype(F), np.tile(vec((0, 0, 1)), (len(v), 1)), tri, np.clip(tone, 0, 1).astype(F)))


@toy
def butterfly() -> Model:
    m = Model("butterfly", yaw=0)
    body = m.bone("body", (0, 0.45, 0))
    m.bone("torso", (0, 0.4, 0), body)
    m.bone("head", (0, 0.58, 0), body)
    c = m.clay(k=0.02, detail=90, tris=2600)
    fluff, dark = coat("#4c3420", 0.026), coat("#241a14", 0.014)
    c.ball("torso", (0, 0.5, 0.01), (0.034, 0.07, 0.034), fluff)
    c.limb("torso", (0, 0.45, 0.005), (0, 0.24, -0.005), 0.025, 0.013, dark)
    c.ball("head", (0, 0.592, 0.016), (0.03, 0.026, 0.028), dark, k=0.01)
    c.weather(0.002, 40, 2, 2)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.024, 0.5, -0.006), body)
        up = blob([(0, 0.03), (0.12, 0.24), (0.32, 0.4), (0.45, 0.37), (0.44, 0.2), (0.36, 0.04), (0.18, -0.05), (0, -0.02)], 60) * vec((s, 1))
        low = blob([(0, 0.03), (0.2, 0.0), (0.33, -0.05), (0.36, -0.2), (0.27, -0.33), (0.15, -0.35), (0.05, -0.2)], 56) * vec((s, 1))
        dots = [(0.405 - 0.012 * abs(i - 3), 0.36 - i * 0.045, 0.0085) for i in range(7)] + [(0.33, 0.365, 0.013), (0.27, 0.335, 0.011)]
        _wing(m, w, (s * 0.02, 0.5, -0.004), up, "#c8641a", "#1c1410", dots, (0, 0.01, 0), s)
        dots2 = [(0.34 - 0.022 * max(0, i - 2) ** 1.25, -0.08 - i * 0.041, 0.0075) for i in range(7)]
        _wing(m, w, (s * 0.018, 0.46, -0.012), low, "#cc7424", "#1c1410", dots2, (0, 0.0, 0), s)
        m.solid("head", Mat("#1c1410", rough=0.5, fuzz=0), rod([(s * 0.008, 0.612, 0.02), (s * 0.05, 0.72, 0.03), (s * 0.095, 0.79, 0.026)], [0.0028, 0.0022, 0.0022], 6, 10), sphere((0.0055, 0.0105, 0.0055), 9).moved((s * 0.099, 0.797, 0.025), (0, 0, s * -30)))
        m.solid("head", Mat("#241a14", rough=0.1, fuzz=0), sphere((0.0125, 0.016, 0.014), 14).moved((s * 0.021, 0.596, 0.032)))
        m.solid("head", GLINT, sphere(0.0022, 6).moved((s * 0.021 - 0.003, 0.603, 0.0455)))
        for i in range(3):
            m.solid("torso", Mat("#1c1410", rough=0.5, fuzz=0), rod([(s * 0.012, 0.5 - i * 0.02, 0.035), (s * 0.05, 0.47 - i * 0.035, 0.07), (s * 0.055, 0.42 - i * 0.045, 0.062)], 0.0028, 5, 6))
    m.pose("a", wingL=(0, 22, 0), wingR=(0, -22, 0))
    m.pose("b", wingL=(0, -34, 8), wingR=(0, 34, -8))
    m.traits["flutters"] = 9
    return m


# --- fruit, just as it grows ---------------------------------------------------------------------


def _fruit(name: str, at: float, yaw: float = 8) -> Model:
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, 0.02, 0))
    m.bone("torso", (0, 0.02, 0), body)
    m.bone("head", (0, at, 0), body)
    m.pose("b", body=dict(s=(1.05, 0.96, 1.05), r=(0, 0, 7)))
    return m


def _leaf_on(m: Model, bone: str, at: Vec, way: Vec, long: float, wide: float, mat: Mat = SUMMER, curl_: float = 0.3) -> None:
    """One big leaf, close up: ribbed, folded and a little curled."""
    d = unit(vec(way))
    side = unit(np.cross(d, vec((0, 0.4, 1))))
    up = np.cross(side, d)
    u, t = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(0, 1, 21), indexing="ij")
    w = wide * np.sin(np.clip(0.03 + t * 0.95, 0, 1) ** 0.75 * np.pi) ** 0.85
    ribs = np.abs(np.sin((t * 8 - np.abs(u) * 2.2) * np.pi))
    lift = 0.3 * np.abs(u) * w - curl_ * long * t**2.2 + 0.006 * ribs * np.abs(u) + 0.01 * np.sin(t * 20 + u * 3) * np.abs(u) ** 2
    v = vec(at) + d * (t * long)[..., None] + side * (u * w)[..., None] + up * lift[..., None]
    f = np.array([q for a in range(12) for b in range(20) for q in ((a * 21 + b, (a + 1) * 21 + b, a * 21 + b + 1), (a * 21 + b + 1, (a + 1) * 21 + b, (a + 1) * 21 + b + 1))])
    n = unit(up - side * (u * 0.55)[..., None] + d * (0.5 * t)[..., None])
    tone = 0.92 + 0.5 * np.exp(-((u / 0.05) ** 2)) + 0.24 * np.exp(-((ribs / 0.16) ** 2)) * (np.abs(u) < 0.94)
    m.solid(bone, mat, Solid(v.reshape(-1, 3).astype(F), n.reshape(-1, 3).astype(F), f, (tone[..., None] * np.ones(3)).reshape(-1, 3).astype(F)))


def _blushed(solid: Solid, colours: Sequence[str], how) -> Solid:
    """Shades a fruit from one colour to the next. `how` gives a number from 0 to 1 at every point."""
    c = np.array([Mat(h).rgb for h in colours])
    u = np.clip(how(solid.v), 0, 0.999) * (len(c) - 1)
    i = u.astype(int)
    solid.tone = (c[i] * (1 - (u - i))[:, None] + c[np.minimum(i + 1, len(c) - 1)] * (u - i)[:, None]).astype(F)
    return solid


def _turned(profile, seg: int = 60, rows: int = 60) -> Solid:
    """A round fruit from a function: how wide it is at each height from 0 to 1."""
    t = np.linspace(0.0, 1.0, rows)
    pts = np.array([profile(q) for q in t])
    s = lathe([(max(x, 0.0), y) for x, y in pts], seg, 89)
    return s


@toy
def strawberry() -> Model:
    m = _fruit("strawberry", 0.45)
    c = m.clay(k=0.12, detail=130, tris=7000)
    skin = Mat("#b01c18", rough=0.2, fuzz=0, stuff="plain")
    c.ball("torso", (0, 0.56, 0), (0.275, 0.21, 0.25), skin)
    c.ball("torso", (0, 0.36, 0), (0.19, 0.22, 0.175), skin, k=0.16)
    c.ball("torso", (0, 0.2, 0), (0.09, 0.15, 0.085), skin, k=0.14)
    spots = []
    for i in range(210):
        y = 0.08 + 0.64 * (i + 0.5) / 210
        a = i * 2.39996
        d = vec((math.sin(a), 0, math.cos(a)))
        p, n = c.hit(vec((0, y, 0)) + d, -d)
        spots.append((p, n))
    every = np.array([p for p, _ in spots])
    c.bumps.append(lambda p: 0.0085 * np.exp(-((np.min(np.linalg.norm(p[:, None] - every[None], axis=2), axis=1) / 0.0125) ** 2)))
    c.patch(lambda p: 0.7 - p[:, 1] + 0.03 * noise(p, 9, 2), Mat("#d8b098", rough=0.3, fuzz=0))
    for p, n in spots:
        m.solid("torso", Mat("#d0a044", rough=0.4, fuzz=0), sphere((0.0062, 0.0105, 0.0042), 8).moved(p - n * 0.004, facing(n)))
    top = m.bone("tail1", (0, 0.76, 0), "body")
    for i in range(13):
        a = i * 2 * math.pi / 13 + 0.12 * math.sin(i * 5)
        _leaf_on(m, top, (0, 0.765, 0), (math.sin(a), 0.16 + 0.22 * (i % 3), math.cos(a)), 0.22 + 0.03 * (i % 2), 0.044, STALK, 0.42)
    m.solid(top, STALK, limb(curve([(0, 0.76, 0), (0.02, 0.86, 0), (0.07, 0.95, 0.01)], 8), 0.017, 0.013, 9))
    return m


@toy
def orange() -> Model:
    m = _fruit("orange", 0.45)
    c = m.clay(k=0.05, detail=130, tris=9000)
    peel = Mat("#d87414", rough=0.34, fuzz=0, stuff="leather")
    c.ball("torso", (0, 0.31, 0), (0.32, 0.305, 0.32), peel)
    c.cut(lambda p: d_ball(p, (0, 0.65, 0), 0.05), 0.05)
    c.weather(0.006, 6, 3, 2)
    c.bumps.append(lambda p: 0.0022 * noise(p, 42, 4, 1))
    t = m.bone("tail1", (0, 0.6, 0), "body")
    m.solid(t, STALK, limb(curve([(0, 0.585, 0), (0.005, 0.64, 0), (0.03, 0.7, 0)], 6), 0.013, 0.011, 9), sphere((0.03, 0.009, 0.03), 12).moved((0, 0.6, 0)))
    _leaf_on(m, t, (0.012, 0.65, 0.0), (0.9, 0.42, 0.35), 0.3, 0.075)
    _leaf_on(m, t, (0.0, 0.635, 0.0), (-0.75, 0.5, 0.3), 0.2, 0.05, leafy("#5c7c34"))
    # A second one, cut in half, leans against the first when it is tapped.
    half = m.bone("half", (0.32, 0.18, 0.24), "body")
    f = turn((-18, 26, 0))
    at = vec((0.32, 0.19, 0.26))
    m.solid(half, peel, lathe([(0.19 * math.sin(q), -0.19 * math.cos(q)) for q in np.linspace(0, math.pi / 2, 14)], 40, 80, "z").moved(at, f @ turn((0, 0, 0))))
    m.solid(half, Mat("#ecd8b0", rough=0.5, fuzz=0), cylinder(0.189, 0.003, 0.001, 44, "z").moved(at, f))
    for i in range(10):
        a = i * math.pi / 5
        wedge = blob([(0.012, 0), (0.06, -0.034), (0.15, -0.041), (0.168, 0), (0.15, 0.041), (0.06, 0.034)], 24)
        cen = np.vstack([wedge.mean(axis=0), wedge])
        tri = np.array([(0, j + 1, (j + 1) % 24 + 1) for j in range(24)])
        w = turn((0, 0, math.degrees(a)))
        v = (np.hstack([cen, np.r_[0.009, np.full(24, 0.004)][:, None]]) @ w.T) @ f.T + at
        m.solid(half, Mat("#e88c1c", rough=0.1, fuzz=0, stuff="leaf"), Solid(v.astype(F), np.tile(f[:, 2], (25, 1)).astype(F), tri, np.tile(np.r_[1.12, np.full(24, 0.94)][:, None], (1, 3)).astype(F)))
    m.only("b", half)
    return m


@toy
def pear() -> Model:
    m = _fruit("pear", 0.5)
    shape = lambda t: (0.262 * math.sin(math.pi * min(1, t**0.8)) ** 0.62 * (1 - 0.62 * max(0, t - 0.34) ** 1.0) * (1 - 0.0 * t) + 0.0, 0.78 * t)  # noqa: E731
    s = _turned(shape, 64, 70)
    s.v = (s.v + s.n * (0.012 * noise(s.v, 4, 3, 2))[:, None]).astype(F)
    speck = lambda v: np.clip(noise(v, 34, 5, 1) - 0.62, 0, 1) * 4  # noqa: E731
    s = _blushed(s, ("#5c7424", "#7c942c", "#94a438", "#a4a848"), lambda v: 0.5 + 0.35 * v[:, 0] / 0.26 + 0.18 * noise(v, 5, 2) - 0.25 * (v[:, 1] < 0.03))
    s.tone = np.clip(s.tone * (1 - 0.35 * np.minimum(speck(s.v), 1))[:, None], 0, 1).astype(F)
    m.solid("torso", Mat("#ffffff", rough=0.32, fuzz=0, stuff="leather"), s)
    t = m.bone("tail1", (0, 0.76, 0), "body")
    m.solid(t, Mat("#5c4428", rough=0.85, fuzz=0, stuff="bark"), limb(curve([(0, 0.74, 0), (0.01, 0.86, 0), (0.06, 0.96, 0.01)], 8), 0.015, 0.02, 9, lumps=0.15))
    _leaf_on(m, t, (0.02, 0.86, 0), (0.85, 0.35, 0.4), 0.26, 0.066)
    return m


@toy
def grapes() -> Model:
    m = _fruit("grapes", 0.5)
    r = np.random.default_rng(5)
    skin = Mat("#ffffff", rough=0.26, fuzz=0.35)
    t = m.bone("tail1", (0, 0.82, 0), "body")
    base = sphere(1, 16)
    n = 74
    for i in range(n):
        u = (i + 0.5) / n
        y = 0.78 - 0.74 * u**1.05
        wide = 0.235 * math.sin(math.pi * min(1, 0.24 + 0.72 * u)) ** 0.8 + 0.01
        a = i * 2.39996
        q = wide * (0.72 + 0.28 * r.random())
        big = r.uniform(0.058, 0.07)
        s = base.moved((math.sin(a) * q, y, math.cos(a) * q * 0.85), (r.uniform(-30, 30), 0, r.uniform(-30, 30)), (big, big * 1.12, big))
        # A blush of bloom on each, rubbed off where they touch.
        shade = np.array(Mat("#4c2454").rgb) * r.uniform(0.7, 1.35)
        haze = np.clip(0.3 + 0.8 * noise(s.v, 13, i % 9, 2), 0, 1)[:, None] * 0.34
        s.tone = (shade * (1 - haze) + np.array(Mat("#8c7ca8").rgb) * haze).astype(F)
        m.solid("torso", skin, s)
    wood = Mat("#7c6440", rough=0.85, fuzz=0, stuff="bark")
    m.solid(t, wood, limb(curve([(0, 0.72, 0), (0.0, 0.86, 0), (0.05, 0.97, 0)], 8), 0.013, 0.017, 9, lumps=0.2))
    _leaf_on(m, t, (0.01, 0.87, 0.02), (0.75, 0.25, 0.6), 0.3, 0.13, SUMMER, 0.35)
    m.solid(t, STALK, rod([(-0.01, 0.86, 0), (-0.1, 0.9, 0.05), (-0.15, 0.84, 0.09), (-0.12, 0.79, 0.12), (-0.09, 0.82, 0.14), (-0.12, 0.85, 0.15)], [0.006, 0.002], 6, 24))
    return m


@toy
def blueberries() -> Model:
    m = Model("blueberries", yaw=0)
    m.bone("body", (0, 0.3, 0))
    for i, (x, y, z, q) in enumerate(((-0.215, 0.215, 0.07, 0.215), (0.215, 0.21, 0.07, 0.21), (0.0, 0.555, -0.02, 0.2))):
        b = m.bone(f"berry{i}", (x, y - q, z), "body")
        c = m.clay(k=0.02, detail=90, tris=3600, joint=0.01)
        skin = Mat("#38456c", rough=0.62, fuzz=0.6)
        way = turn((22, 30 * (i - 1), -14 * (i - 1)))
        c.ball(b, (x, y, z), (q, q * 0.93, q), skin)
        crown_at = vec((x, y, z)) + way @ vec((0, q * 0.93, 0))
        c.cut(lambda p, at=crown_at, q=q: d_ball(p, at, (q * 0.3, q * 0.17, q * 0.3)), 0.02)
        for k in range(5):  # The little crown on top is what is left of the flower.
            a = k * 2 * math.pi / 5 + i
            foot = crown_at + way @ vec((math.sin(a) * q * 0.29, -0.012, math.cos(a) * q * 0.29))
            c.limb(b, tuple(foot), tuple(foot + way @ vec((math.sin(a) * 0.022, 0.034, math.cos(a) * 0.022))), 0.026, 0.006, skin, k=0.02)
        c.patch(lambda p, at=crown_at, q=q: d_ball(p, at, (q * 0.26, q * 0.17, q * 0.26)), Mat("#241c30", rough=0.8, fuzz=0))
        c.patch(lambda p, i=i: 0.32 - 0.6 * noise(p, 5, i + 3, 3), Mat("#28305c", rough=0.34, fuzz=0.3))
    t = m.bone("tail1", (0.0, 0.7, -0.05), "berry2")
    _leaf_on(m, t, (0.05, 0.68, -0.08), (0.8, 0.5, 0.2), 0.27, 0.075)
    _leaf_on(m, t, (-0.04, 0.68, -0.09), (-0.8, 0.45, 0.1), 0.23, 0.062, leafy("#5c7c34"))
    m.pose("b", berry0=(0, 0, 12), berry1=(0, 0, -12), berry2=dict(t=(0, 0.07, 0)))
    return m


def sunflower_head(m: Model, bone: str, at: Vec, way: Vec, r: float, seed: int = 1) -> None:
    """Two rows of petals round a disc of seeds that are set in spirals."""
    f = facing(vec(way))
    n = f[:, 2]
    p = vec(at)
    for row, (count, far, hexed) in enumerate(((19, 1.0, "#d8981c"), (19, 0.92, "#e4a824"))):
        bloom(m, tuple(p + n * r * 0.035 * row), tuple(n), count, r * far * 1.12, 0.72, 0.03 + 0.09 * row, petal(hexed), seed + row, "ray", bone=bone, twist=row * 0.165)
    m.solid(bone, Mat("#3c2414", rough=0.95, fuzz=0, stuff="moss"), sphere((r * 0.54, r * 0.54, r * 0.16), 30).moved(p + n * r * 0.05, f))
    i = np.arange(420)
    q, a = r * 0.53 * np.sqrt((i + 0.5) / 420), i * 2.39996
    lift = r * 0.05 + r * 0.15 * np.sqrt(np.clip(1 - (q / (r * 0.56)) ** 2, 0, 1))
    base = p + (np.stack([np.cos(a) * q, np.sin(a) * q, lift], axis=1)) @ f.T
    seedling = sphere((1, 1, 1.6), 6)
    size = r * (0.016 + 0.012 * q / (r * 0.53))
    v = (base[:, None] + (seedling.v @ f.T)[None] * size[:, None, None]).reshape(-1, 3)
    faces = (seedling.f[None] + (i * len(seedling.v))[:, None, None]).reshape(-1, 3)
    u = q / (r * 0.53)
    colour = np.where(u[:, None] > 0.72, vec((0.72, 0.5, 0.16)), np.where(u[:, None] > 0.42, vec((0.26, 0.14, 0.07)), vec((0.42, 0.4, 0.16)))) * np.random.default_rng(3).uniform(0.7, 1.3, (420, 1))
    m.solid(bone, Mat("#ffffff", rough=0.7, fuzz=0), Solid(v.astype(F), np.tile(seedling.n @ f.T, (420, 1)).astype(F), faces, np.repeat(np.clip(colour, 0, 1), len(seedling.v), axis=0).astype(F)))
    for k in range(18):  # Green scales behind.
        b_ = k * 0.349
        d = f @ vec((math.cos(b_), math.sin(b_), -0.24))
        m.solid(bone, STALK, leaves((p - n * r * 0.05)[None].astype(F), d[None], r * 0.68, 40 + k, "long", -n[None], 0.6, spin=0, wide=2.0))


@toy
def sunflower() -> Model:
    m = Model("sunflower", yaw=8)
    body = m.bone("body", (0, 0.05, 0))
    stem = m.bone("torso", (0, 0.05, 0), body)
    m.bone("head", (0, 0.66, 0), body)
    path = curve([(0, -0.02, -0.03), (0.02, 0.35, -0.04), (0, 0.68, -0.07), (0, 0.76, -0.05)], 14)
    hairy = Mat("#64803a", rough=0.8, fuzz=0.4, stuff="leaf", hair=0.012)
    c = m.clay(k=0.01, detail=130, tris=1700)
    for i in range(14):
        c.limb(stem if i < 11 else "head", tuple(path[i]), tuple(path[i + 1]), 0.018, 0.0165, hairy)
    for i, (s, y, a) in enumerate(((1, 0.2, 14), (-1, 0.3, -10), (1, 0.42, -30), (-1, 0.52, 24))):
        name = m.bone(f"arm{'L' if s > 0 else 'R'}", (s * 0.012, y, -0.035), body) if i < 2 else ("armL" if s > 0 else "armR")
        way = turn((0, a, 0)) @ vec((s, 0.35, 0.25))
        m.solid(name, STALK, rod([(s * 0.01, y, -0.035), vec((s * 0.01, y, -0.035)) + way * 0.06], [0.007, 0.005], 7, 2))
        _leaf_on(m, name, tuple(vec((s * 0.01, y, -0.035)) + way * 0.055), tuple(way), 0.27 - 0.035 * i, 0.095 - 0.012 * i, leafy("#4c6c2c"), 0.36)
    sunflower_head(m, "head", (0, 0.77, -0.015), (0, 0.16, 1), 0.225)
    m.pose("b", head=(-8, 0, 8), armL=(0, 0, 34), armR=(0, 0, -34))
    return m


# --- birds of the river --------------------------------------------------------------------------


@toy
def flamingo() -> Model:
    m = Model("flamingo", yaw=52)
    body = m.bone("body", (0, 0.5, 0))
    torso = m.bone("torso", (0, 0.5, 0), body)
    neck = m.bone("neck", (0, 0.54, 0.1), body)
    m.bone("head", (0, 0.89, 0.16), neck)
    pink, deep = plume("#e0948c", 0.032), quill("#d0605c")
    c = m.clay(k=0.05, detail=150, tris=6400, joint=0.018)
    b = Build(m, c, vec((0, 0.925, 0.175)), turn((34, 0, 0)))
    way = turn((-18, 0, 0))
    c.ball(torso, (0, 0.53, -0.03), (0.088, 0.1, 0.17), pink, (-18, 0, 0))
    c.ball(torso, (0, 0.5, -0.17), (0.05, 0.05, 0.09), pink, k=0.06)
    c.tube([neck, neck, neck, "head"], [(0, 0.545, 0.09), (0, 0.57, 0.2), (0, 0.67, 0.225), (0, 0.76, 0.15), (0, 0.87, 0.1), (0, 0.935, 0.13), (0, 0.925, 0.175)], [0.052, 0.034, 0.0265, 0.0235, 0.0225, 0.026, 0.03], pink, 32, k=0.03)
    c.ball("head", (0, 0.925, 0.175), (0.033, 0.036, 0.045), pink, (34, 0, 0), k=0.02)
    m.comb(torso, tuple(way @ vec((0, -0.1, -1))))
    for bone in (neck, "head"):
        m.comb(bone, (0, -1, 0.1))
    c.trim((0, 0.925, 0.19), 0.06, 0.4, 0.03)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.072, 0.575, 0.06), body)
        pad = m.clay(k=0.02, detail=60, tris=800, joint=0.01)
        pad.ball(w, (s * 0.084, 0.545, 0.0), (0.019, 0.066, 0.1), pink, (-18, s * -5, s * 6))
        u = np.linspace(0, 1, 12)
        starts = np.stack([(s * (0.092 + 0.004 * q), 0.59 - 0.1 * q, 0.02 - 0.05 * q) for q in u])
        dirs = np.stack([(s * -0.05, -0.36 - 0.3 * q, -1) for q in u])
        feathers(m, w, starts, dirs, 0.26 - 0.1 * u, 0.0225, [deep, quill("#e08880")], np.tile(vec((s, 0.35, 0)), (12, 1)), 0.05, seed=3)
        feathers(m, w, starts + vec((s * 0.006, 0.006, 0.02)), dirs, 0.13 - 0.04 * u, 0.02, [quill("#e09a90")], np.tile(vec((s, 0.4, 0)), (12, 1)), 0.05, seed=5)
        # The first few feathers are black, and only show when it flies.
        feathers(m, w, starts[:4] - vec((s * 0.006, 0.01, 0.02)), dirs[:4], np.full(4, 0.27), 0.021, [quill("#1c1818")], np.tile(vec((s, 0.35, 0)), (4, 1)), 0.05, seed=7)
        g = m.bone(f"leg{t}", (s * 0.036, 0.46, -0.02), body)
        shin = Mat("#c87c78", rough=0.55, fuzz=0, stuff="scales")
        c.limb(g, (s * 0.034, 0.47, -0.02), (s * 0.036, 0.4, -0.022), 0.034, 0.012, pink, k=0.03)
        m.solid(g, shin, rod([(s * 0.036, 0.42, -0.022), (s * 0.036, 0.235, -0.034), (s * 0.036, 0.225, -0.034), (s * 0.036, 0.015, 0.0)], [0.0095, 0.0085, 0.0085, 0.0075], 10, 12, smooth=False), sphere((0.0145, 0.018, 0.0145), 12).moved((s * 0.036, 0.229, -0.034)))
        tips = []
        for deg in (-34, 0, 34):
            a = math.radians(deg)
            tip = vec((s * 0.036 + math.sin(a) * 0.075, 0.006, math.cos(a) * 0.075))
            tips.append(tip)
            m.solid(g, shin, rod([(s * 0.036, 0.012, 0), tip], [0.0072, 0.004], 7, 3))
        for p, q in zip(tips, tips[1:]):
            m.solid(g, shin, Solid(np.stack([vec((s * 0.036, 0.009, 0)), p, (p + q) / 2 * 0.95, q]).astype(F), np.tile(UP, (4, 1)).astype(F), np.array([(0, 1, 2), (0, 2, 3)])))
    # The bill bends down in the middle, for sieving mud upside down.
    for half, s, far in (("beakU", 1, 1.0), ("beakD", -1, 0.94)):
        bone = m.bone(half, tuple(b.on_head(0, 0, 0.03)), "head")
        q = m.clay(k=0.004, detail=80, tris=900, joint=0.004)
        path = [tuple(b.on_head(0, y, z)) for y, z in ((0.0, 0.03), (0.004, 0.07), (-0.014, 0.105 * far), (-0.05, 0.12 * far), (-0.082, 0.116 * far))]
        q.tube(bone, path, [0.024, 0.021, 0.018, 0.0125, 0.005], horn("#e4c8b4", 0.36), 14)
        q.patch(lambda p: b.on_head(0, -0.032, 0.1)[1] - 0.0 - p[:, 1] < 0 if False else p[:, 1] - b.on_head(0, -0.02, 0.1)[1], horn("#1c1a1c", 0.3))
        line = lambda p: ((p - b.skull) @ np.linalg.inv(b.tilt).T)  # noqa: E731
        seam = lambda p: line(p)[:, 1] + 0.004 + 0.55 * np.clip(line(p)[:, 2] - 0.075, 0, 1) * 1.6  # noqa: E731
        q.cut((lambda p: seam(p)) if s > 0 else (lambda p: -seam(p)), 0.001)
    eyes(b, 0.02, 0.008, 0.0105, side=72, iris="#e0b43c", white="#e0b43c", pupil=30, ring=74, lid=hide("#d89088", 0.6), rim=Mat("#6c3c38", rough=0.5, fuzz=0), look=("open", "wide"))
    m.pose("a", legR=dict(r=(-4, 0, 0)))
    m.pose("b", wingL=(0, 0, 92), wingR=(0, 0, -92), neck=(-10, 0, 0), beakD=(12, 0, 0), legR=(-46, 0, 0))
    return m


@toy
def bluebird() -> Model:
    blue, rust, white = plume("#2c5ca4", 0.028), plume("#b8683c", 0.028), plume("#e4dcd0", 0.028)
    b = bird("bluebird", blue, body=(0.15, 0.15, 0.21), body_at=(0, 0.32, -0.01), lean=34, breast=rust, neck=(0.115, 0.1), head_at=(0, 0.575, 0.115), skull=0.108, wing=(quill("#1f4484"), quill("#2c5ca4"), quill("#1c3464")), wing_long=0.38, legs=Mat("#3c3430", rough=0.6, fuzz=0, stuff="scales"), leg_r=0.0105, toe=0.075, thigh=white, cover=blue, yaw=44)
    m = b.m
    b.c.patch(lambda p: p[:, 1] - 0.235 - 0.02 * noise(p, 12, 3) + 0.35 * np.clip(p[:, 2], -1, 0), white, on="torso")
    b.c.patch(lambda p: d_ball(p, (0, 0.5, 0.2), (0.07, 0.05, 0.08)) + 0.008 * noise(p, 26, 3), rust, on=("head", "torso"))
    beak(b, 0.062, 0.018, 0.02, horn("#2c2824", 0.36), y=-0.01, hook=0.3, open_=26)
    t = m.bone("tail1", (0, 0.27, -0.2), "body")
    u = np.linspace(-1, 1, 9)
    feathers(m, t, np.stack([(q * 0.035, 0.265, -0.18) for q in u]), np.stack([(q * 0.2, -0.3, -1) for q in u]), np.full(9, 0.26), 0.024, [quill("#1f4484"), quill("#2c5ca4")], np.tile(vec((0, 1, -0.2)), (9, 1)), 0.0)
    eyes(b, 0.075, 0.012, 0.0205, side=58, iris="#140e0a", white="#140e0a", pupil=40, ring=80, lid=hide("#28508c", 0.6), look=("open", "wide"))
    crow_out(m, 88)
    m.traits["flutters"] = 7
    return m
