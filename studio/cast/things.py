"""Sky, space, garden and household things. Nearly all of them have a face."""
from kinds import *  # noqa: F403
from workshop import toy

LEAF = clay("#5fae42")
SOIL = Mat("#8a5a3a", rough=0.95, fuzz=0.6)
STONE = clay("#b0855c")


def _plain(name: str, yaw: float = 0, y: float = 0.4) -> Model:
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, y, 0))
    m.bone("torso", (0, y, 0), body)
    m.bone("head", (0, y, 0), body)
    return m


def _pebbles(m: Model, r: float, count: int = 9) -> None:
    for i in range(count):
        a = i * 2.4
        m.solid("root", STONE if i % 2 else clay("#c9a27a"), sphere((0.03, 0.022, 0.028), 7).moved((math.sin(a) * r, 0.03 + 0.03 * ((i * 3) % 4) / 4, math.cos(a) * r * 0.8), (i * 20, i * 50, 0)))


# --- clouds --------------------------------------------------------------------------------------


def _cloud(name: str, coat: Mat, shade: Mat) -> tuple[Model, Clay]:
    m = _plain(name, 0, 0.45)
    m.traits["floats"] = 1
    c = m.clay(k=0.045, detail=104, tris=5200)
    for x, y, z, r in ((0, 0.52, 0, 0.29), (-0.27, 0.44, 0, 0.21), (0.27, 0.45, 0, 0.22), (-0.13, 0.7, -0.03, 0.18), (0.14, 0.72, -0.03, 0.17), (-0.45, 0.38, -0.02, 0.13), (0.45, 0.38, -0.02, 0.135), (-0.14, 0.32, 0.03, 0.17), (0.14, 0.31, 0.03, 0.17), (0.31, 0.3, 0, 0.13), (-0.31, 0.3, 0, 0.13)):
        c.ball("torso", (x, y, z), (r, r, r * 0.82), coat)
    c.patch(lambda p: p[:, 1] - 0.26 - 0.03 * np.sin(p[:, 0] * 14), shade, on="torso")
    return m, c


def _gust(m: Model, mat: Mat, leaves: bool = False) -> None:
    """Curls of wind, blown towards the left of the page."""
    w = m.bone("gust", (-0.3, 0.42, 0.26), "body")
    for i, (y, far, curl_) in enumerate(((0.5, 0.95, 0.09), (0.42, 1.1, 0.12), (0.34, 0.92, 0.1), (0.27, 0.78, 0.075))):
        end = -far
        dy = 0.05 - i * 0.045
        pts = [(-0.26, 0.42, 0.28), (-0.5, y, 0.3), (end + curl_, y + dy, 0.28), (end, y + dy + curl_ * 0.9, 0.27), (end + curl_ * 0.9, y + dy + curl_ * 1.5, 0.26), (end + curl_ * 1.2, y + dy + curl_ * 0.7, 0.26)]
        m.solid(w, mat, rod(pts, [0.012, 0.026, 0.03, 0.026, 0.02, 0.012], 8, 26))
    if leaves:
        g = m.clay(k=0.004, detail=44, tris=420, joint=0.01)
        for x, y, a in ((-0.62, 0.62, 40), (-0.8, 0.3, 110), (-0.98, 0.66, -20)):
            g.slab(w, (x, y, 0.32), leaf(0.13, 0.04), 0.01, LEAF, (0, 0, a), puff=0.04)
    m.only("b", w)


@toy
def rain_cloud() -> Model:
    m, c = _cloud("rain-cloud", fur("#b8c0d0"), fur("#9aa4b8"))
    rain = m.bone("rain", (0, 0.1, 0), "body")
    drops(m, rain, [(-0.32, 0.06, 0.05), (-0.16, -0.06, 0.1), (0.0, 0.05, 0.0), (0.16, -0.08, 0.1), (0.32, 0.04, 0.03), (-0.24, -0.2, 0.0), (0.06, -0.22, 0.05), (0.26, -0.21, 0.02)], 0.042, WATER)
    m.only("b", rain)
    m.traits["rains"] = 1
    return Build(m, c, (0, 0.48, 0)).face((0.105, 0.03, 0.04, 1.25), (0.19, -0.045, 0.046, 6), (-0.06, 0.07), ("smile", "happy"), bone="torso")


@toy
def wind() -> Model:
    m, c = _cloud("wind", fur("#7f98b8"), fur("#64799a"))
    _gust(m, Mat("#f2f8ff", rough=0.6, glow=0.15))
    m.pose("b", torso=dict(s=(1.08, 1.05, 1.1)), body=(0, 0, 4))
    f = Face(m, c, "torso", (0, 0.48, 0)).eyes(0.11, 0.05, 0.04, 1.25).cheeks(0.2, -0.035, 0.055, 6).mouth(-0.06, 0.08)
    # Bushy eyebrows, all the time.
    for s in (-1, 1):
        q, n = f._touches([s * 0.06, s * 0.12, s * 0.17], [0.13, 0.15, 0.135], 0)
        m.solid("torso", fur("#3f4f70"), rod(q + n * 0.012, [0.018, 0.03, 0.014], 8, 8))
    f.look("happy", "ooh")
    return m


@toy
def wind_puff() -> Model:
    m, c = _cloud("wind-puff", fur("#a9a4dc"), fur("#8d86c8"))
    _gust(m, Mat("#f2f0ff", rough=0.6, glow=0.15))
    m.pose("b", torso=dict(s=(1.1, 1.06, 1.14)), body=(0, 0, 5))
    return Build(m, c, (0, 0.48, 0)).face((0.105, 0.04, 0.038, 1.2), (0.19, -0.035, 0.07, 6), (-0.06, 0.07), ("worried", "ooh"), bone="torso")


@toy
def wind_friend() -> Model:
    m, c = _cloud("wind-friend", fur("#cfe8fa"), fur("#aed4f0"))
    _gust(m, Mat("#ffffff", rough=0.6, glow=0.15), leaves=True)
    return Build(m, c, (0, 0.48, 0)).face((0.105, 0.04, 0.04, 1.25), (0.19, -0.035, 0.05, 6), (-0.055, 0.065), ("smile", "ooh"), bone="torso")


# --- space ---------------------------------------------------------------------------------------


def _world(name: str, ground: Mat, rough: float = 0) -> tuple[Model, Clay]:
    m = _plain(name, 0, 0.5)
    m.traits["floats"] = 1
    c = m.clay(k=0.02, detail=104, tris=6200)
    c.ball("torso", (0, 0.5, 0), 0.46, ground)
    return m, c


def _land(p: np.ndarray, seed: float, scale: float = 5.0) -> np.ndarray:
    q = (p - vec((0, 0.5, 0))) * scale
    return (np.sin(q[:, 0] * 1.3 + seed) * np.cos(q[:, 1] * 1.1 + seed * 2) + np.sin(q[:, 2] * 1.5 + q[:, 1] * 0.8 + seed * 3) * 0.8 + np.sin(q[:, 0] * 2.7 + q[:, 2] * 2.1 + seed) * 0.35) / scale


@toy
def earth() -> Model:
    m, c = _world("earth", Mat("#3f97e8", rough=0.3, glow=0.12, fuzz=0.5))
    # Mostly sea, because the story says that the Earth looks small and blue. The face has the ocean to itself.
    lands = ((-0.33, 0.77, 0.27, 0.16), (-0.31, 0.24, 0.3, 0.12), (0.36, 0.7, 0.27, 0.14), (0.4, 0.4, 0.27, 0.1), (0.05, 0.6, -0.5, 0.24), (-0.4, 0.45, -0.3, 0.13))
    c.patch(lambda p: np.min([d_ball(p, (x, y, z), r) for x, y, z, r in lands], axis=0) - 0.24 * _land(p, 1.4, 5), Mat("#66bf4f", rough=0.7, glow=0.08, fuzz=0.6))
    c.patch(lambda p: 0.93 - p[:, 1] + 0.02 * np.sin(p[:, 0] * 22), Mat("#ffffff", rough=0.6, glow=0.1))
    sky = m.clay(k=0.02, detail=92, tris=1700, joint=0.01)
    ring_ = m.bone("spinsky", (0, 0.5, 0), "body")
    m.traits["spinsky"] = "y"
    for a, y in ((20, 0.8), (110, 0.72), (200, 0.3), (290, 0.62), (330, 0.2), (150, 0.14)):
        r = math.sqrt(max(0.05, 0.5**2 - (y - 0.5) ** 2))
        for d, s in ((-9, 0.045), (0, 0.062), (9, 0.05)):
            t = math.radians(a + d)
            sky.ball(ring_, (math.sin(t) * r, y, math.cos(t) * r), (s * 1.2, s * 0.75, s), Mat("#ffffff", rough=0.9, glow=0.12, fuzz=1))
    m.pose("b", body=(0, 0, 8))
    return Build(m, c, (0, 0.5, 0)).face((0.13, 0.04, 0.05, 1.25, 4), (0.22, -0.055, 0.052, 14), (-0.075, 0.085), ("smile", "wink"), bone="torso")


@toy
def mars() -> Model:
    m, c = _world("mars", Mat("#e0603a", rough=0.75, glow=0.12, fuzz=0.7))
    dark = Mat("#c04a2c", rough=0.8, glow=0.08, fuzz=0.6)
    c.patch(lambda p: 0.06 - _land(p, 4.1, 4), Mat("#ec7a4e", rough=0.75, glow=0.12, fuzz=0.7))
    for x, y, r in ((0.24, 0.76, 0.07), (-0.27, 0.72, 0.085), (0.02, 0.87, 0.045), (-0.33, 0.36, 0.05), (0.31, 0.3, 0.06), (0.02, 0.16, 0.07)):
        z = math.sqrt(max(0, 0.46**2 - x * x - (y - 0.5) ** 2))
        c.cut(lambda p, at=(x * 1.1, 0.5 + (y - 0.5) * 1.1, z * 1.1), r=r: d_ball(p, at, r * 1.1), 0.03)
        c.spot((x, y, z), r * 0.95, dark)
    dust = m.bone("smoke", (-0.42, 0.24, 0.15), "body")
    m.solid(dust, Mat("#ffb48a", rough=0.8, glow=0.1), rod([(-0.2, 0.1, 0.35), (-0.46, 0.12, 0.3), (-0.62, 0.26, 0.24), (-0.52, 0.36, 0.24), (-0.46, 0.27, 0.26)], [0.02, 0.05, 0.042, 0.03, 0.014], 9, 20))
    m.only("b", dust)
    m.pose("b", body=(0, 0, -8))
    return Build(m, c, (0, 0.5, 0)).face((0.13, 0.05, 0.05, 1.25, 4), (0.22, -0.05, 0.052, 14), (-0.07, 0.085), ("smile", "laugh"), bone="torso")


@toy
def saturn() -> Model:
    m, c = _world("saturn", Mat("#f6c65a", rough=0.6, glow=0.14, fuzz=0.6))
    band, pale = Mat("#e8a83e", rough=0.6, glow=0.1, fuzz=0.6), Mat("#ffe0a0", rough=0.6, glow=0.14, fuzz=0.6)
    for lump in c.lumps:
        lump.pieces = [("torso", lump.pieces[0][1], lambda p: d_ball(p, (0, 0.5, 0), 0.37))]
    for y, w, mat in ((0.72, 0.03, band), (0.62, 0.02, pale), (0.33, 0.03, band), (0.24, 0.02, pale)):
        c.patch(lambda p, y=y, w=w: np.abs(p[:, 1] - y) - w, mat)
    rings = m.bone("rings", (0, 0.5, 0), "body")
    for big, wide, hexed in ((0.51, 0.03, "#ffd98a"), (0.6, 0.042, "#f0a860"), (0.69, 0.026, "#ffe6b0")):
        m.solid(rings, Mat(hexed, rough=0.5, glow=0.2), lathe([(big - wide, -0.008), (big + wide, -0.008), (big + wide, 0.008), (big - wide, 0.008), (big - wide, -0.008)], 60).moved((0, 0.5, 0)))
    m.pose("a", rings=(16, 0, 14), body=(0, 0, 0))
    m.pose("b", rings=(24, 0, -10), body=(0, 0, 8))
    return Build(m, c, (0, 0.5, 0)).face((0.105, 0.1, 0.042, 1.25, 4), (0.18, 0.02, 0.044, 14), (0.0, 0.07), ("smile", "laugh"), bone="torso")


def _rocket(name: str) -> tuple[Model, Clay, Mat]:
    m = _plain(name, 0, 0.45)
    white, red = shiny("#fbf6ea"), shiny("#e8392f")
    c = m.clay(k=0.01, detail=112, tris=5200, joint=0.004)
    prof = [(0.0, 0.14), (0.15, 0.14), (0.185, 0.3), (0.19, 0.5), (0.16, 0.72), (0.09, 0.9), (0, 1.0)]
    ys, rs = [p[1] for p in prof], [p[0] for p in prof]

    def hull(p: np.ndarray) -> np.ndarray:
        r = np.interp(p[:, 1], ys, rs)
        side = (np.hypot(p[:, 0], p[:, 2]) - r) * 0.86
        return np.maximum(np.maximum(side, 0.15 - p[:, 1]), p[:, 1] - 0.985)

    c._add([("torso", white, hull)], None, (-0.2, 0.14, -0.2), (0.2, 1.0, 0.2))
    c.patch(lambda p: 0.775 - p[:, 1], red, on="torso")
    for i in range(4):
        a = i * 90 + 45
        fin = blob([(0.12, 0.42), (0.28, 0.24), (0.3, 0.02), (0.22, 0.06), (0.13, 0.16)], 26)
        c.slab("torso", (0, 0, 0), fin, 0.028, red, (0, a - 90, 0), k=0.015)
    m.solid("torso", STEEL, lathe([(0.09, 0.15), (0.12, 0.08), (0.1, 0.08), (0.075, 0.15)], 22))
    return m, c, red


@toy
def rocket() -> Model:
    m, c, _ = _rocket("rocket")
    m.solid("torso", STEEL, ring(0.062, 0.016, 24, 8, "z").moved((0, 0.36, 0.187)))
    m.solid("torso", Mat("#4a9fe8", rough=0.06, glow=0.2, fuzz=0), sphere((0.055, 0.055, 0.02), 18).moved((0, 0.36, 0.19)))
    fire = m.bone("fire", (0, 0.12, 0), "body")
    for r, h, hexed in ((0.085, 0.2, "#ff7a2a"), (0.05, 0.14, "#ffe05a")):
        m.solid(fire, Mat(hexed, rough=0.4, glow=0.95, fuzz=0), lathe([(0, -h), (r * 0.5, -h * 0.6), (r, -0.02), (r * 0.7, 0.03), (0, 0.04)], 16, 80).moved((0, 0.1, 0)))
    smoke = m.bone("smoke", (0, 0.04, 0))
    puff = m.clay(k=0.03, detail=72, tris=1700, joint=0.01)
    for i in range(11):
        a = i * 2.4
        puff.ball(smoke, (math.sin(a) * 0.32, 0.06 + 0.03 * (i % 3), math.cos(a) * 0.26), 0.11 + 0.02 * (i % 3), Mat("#f4eef4", rough=0.95, fuzz=1))
    m.only("b", fire, smoke)
    m.pose("b", body=dict(t=(0, 0.1, 0)))
    m.traits["rumbles"] = 1
    return Build(m, c, (0, 0.58, 0)).face((0.068, 0.03, 0.03, 1.25, 8), (0.115, -0.03, 0.03, 26), (-0.045, 0.045), ("smile", "happy"), bone="torso")


@toy
def rocket_fly() -> Model:
    m, c, _ = _rocket("rocket-fly")
    m.traits["hovers"] = 1
    m.solid("torso", STEEL, ring(0.062, 0.016, 24, 8, "z").moved((0, 0.7, 0.155), (-10, 0, 0)))
    m.solid("torso", Mat("#4a9fe8", rough=0.06, glow=0.2, fuzz=0), sphere((0.055, 0.055, 0.02), 18).moved((0, 0.7, 0.158), (-10, 0, 0)))
    fire = m.bone("fire", (0, 0.12, 0), "body")
    for r, h, hexed in ((0.1, 0.3, "#ff7a2a"), (0.06, 0.2, "#ffe05a")):
        m.solid(fire, Mat(hexed, rough=0.4, glow=0.95, fuzz=0), lathe([(0, -h), (r * 0.5, -h * 0.6), (r, -0.02), (r * 0.7, 0.03), (0, 0.04)], 16, 80).moved((0, 0.1, 0)))
    trail = m.bone("trail", (0, -0.2, 0), "body")
    g = m.clay(k=0.004, detail=64, tris=900, joint=0.01)
    for i, (x, y, r) in enumerate(((0.08, -0.26, 0.05), (-0.09, -0.36, 0.06), (0.07, -0.47, 0.05), (-0.04, -0.58, 0.04), (0.06, -0.66, 0.032))):
        g.slab(trail, (x, y, 0), star(5, r, r * 0.45), 0.014, Mat("#ffd84a", rough=0.4, glow=0.8, fuzz=0), (0, 0, i * 25), puff=0.05)
    m.only("b", trail)
    m.pose("a", body=(0, 0, -42), fire=dict(s=0.8))
    m.pose("b", body=(0, 0, -54), fire=dict(s=1.25))
    return Build(m, c, (0, 0.46, 0)).face((0.07, 0.03, 0.032, 1.25, 8), (0.12, -0.03, 0.032, 26), (-0.05, 0.05), ("smile", "happy"), bone="torso")


@toy
def satellite() -> Model:
    m = _plain("satellite", 0, 0.45)
    m.traits["floats"] = 1
    white, cell = shiny("#e9edf5"), Mat("#3f6fd8", rough=0.15, metal=0.2, glow=0.1, fuzz=0)
    c = m.clay(k=0.03, detail=80, tris=2600, joint=0.004)
    c.box("torso", (0, 0.44, 0), (0.19, 0.18, 0.16), 0.07, white)
    c.patch(lambda p: np.abs(p[:, 1] - 0.31) - 0.012, shiny("#ff8a3a"))
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.19, 0.44, 0), "body")
        m.solid(w, STEEL, cylinder(0.018, 0.05, 0.006, 10, "x").moved((s * 0.23, 0.44, 0)))
        m.solid(w, STEEL, block((0.21, 0.145, 0.01), 0.008).moved((s * 0.48, 0.44, 0)))
        for i in range(4):
            for j in range(2):
                m.solid(w, cell, block((0.043, 0.06, 0.008), 0.006, 1).moved((s * (0.33 + i * 0.099), 0.375 + j * 0.13, 0.007)))
    dish = m.bone("tail1", (0.1, 0.62, 0), "body")
    m.solid(dish, STEEL, rod([(0.1, 0.6, 0), (0.13, 0.7, 0)], 0.012, 8, 2))
    m.solid(dish, white, lathe([(0, 0), (0.06, 0.015), (0.1, 0.055), (0.092, 0.06), (0.055, 0.024), (0, 0.012)], 20).moved((0.13, 0.7, 0), (30, 0, -24)))
    m.solid("torso", STEEL, rod([(-0.08, 0.6, 0), (-0.08, 0.75, 0)], 0.01, 7, 2))
    m.solid("torso", Mat("#ff5a4a", rough=0.2, glow=0.7), sphere(0.03, 10).moved((-0.08, 0.77, 0)))
    waves = m.bone("waves", (0.17, 0.78, 0.04), "body")
    for i in range(3):
        r = 0.07 + i * 0.05
        m.solid(waves, Mat("#ffd23f", rough=0.4, glow=0.6), rod([(0.17 + math.sin(a) * r, 0.78 + math.cos(a) * r, 0.04) for a in np.linspace(math.radians(-15), math.radians(75), 6)], 0.012, 7, 8))
    m.only("b", waves)
    m.pose("a", body=(0, 0, -8))
    m.pose("b", body=(0, 0, 8), tail1=(0, 0, 14))
    return Build(m, c, (0, 0.44, 0)).face((0.072, 0.03, 0.03, 1.25), (0.125, -0.03, 0.03, 0), (-0.05, 0.048), ("smile", "happy"), bone="torso")


@toy
def robot() -> Model:
    m = Model("robot", yaw=14)
    grey, light, orange, dark = shiny("#aab4c6"), shiny("#dfe5ee"), shiny("#ff8a3a"), Mat("#33384a", rough=0.15, fuzz=0)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.2, 0), body)
    head = m.bone("head", (0, 0.52, 0), body)
    c = m.clay(k=0.006, detail=100, tris=4600, joint=0.004)
    c.box("torso", (0, 0.34, 0), (0.16, 0.15, 0.115), 0.05, grey)
    c.box(head, (0, 0.71, 0), (0.215, 0.165, 0.165), 0.075, light)
    c.box(head, (0, 0.7, 0.155), (0.17, 0.115, 0.022), 0.02, dark)
    c.limb(head, (0, 0.47, 0), (0, 0.55, 0), 0.06, 0.06, dark)
    for s, t in LR:
        c.disc(head, (s * 0.222, 0.7, 0), 0.055, 0.025, 0.014, orange, (0, 0, 90))
        a = m.bone(f"arm{t}", (s * 0.17, 0.42, 0), body)
        c.ball(a, (s * 0.185, 0.42, 0), 0.05, orange)
        c.tube(a, [(s * 0.19, 0.42, 0), (s * 0.24, 0.35, 0.02), (s * 0.25, 0.27, 0.04)], 0.032, grey, 6)
        c.ball(a, (s * 0.25, 0.235, 0.045), 0.048, light)
        g = m.bone(f"leg{t}", (s * 0.08, 0.2, 0), body)
        c.limb(g, (s * 0.08, 0.2, 0), (s * 0.08, 0.08, 0), 0.042, 0.042, dark)
        c.box(g, (s * 0.085, 0.042, 0.025), (0.066, 0.042, 0.09), 0.036, light)
        eye = m.bone(f"eye{t}", (s * 0.075, 0.725, 0.178), head)
        m.solid(eye, Mat("#ffd84a", rough=0.2, glow=0.95, fuzz=0), ring(0.032, 0.012, 20, 8, "z").moved((s * 0.075, 0.725, 0.182)))
        m.solid(head, Mat("#ff8f98", rough=0.4, glow=0.35), sphere((0.026, 0.02, 0.008), 10).moved((s * 0.13, 0.672, 0.178)))
    m.traits["blinks"] = ["eyeL", "eyeR"]
    f = Face(m, c, head, (0, 0.7, 0.1))
    f.eye_spec, f.made["eye"] = (0, 0, 0.01, 1, 0), []
    f.mouth(-0.04, 0.04)
    f.look("smile", "happy")
    m.solids = [(b, Mat("#ffd84a", rough=0.3, glow=0.8), s) if mat == LINE else (b, mat, s) for b, mat, s in m.solids]
    m.traits["blinks"] = ["eyeL", "eyeR"]
    m.solid("torso", light, block((0.095, 0.06, 0.012), 0.01).moved((0, 0.35, 0.116)))
    for i, hexed in enumerate(("#ff5a4a", "#ffd23f", "#4ac07a", "#46b0f0")):
        m.solid("torso", Mat(hexed, rough=0.2, glow=0.5), block((0.016, 0.016, 0.01), 0.006).moved((-0.06 + i * 0.04, 0.37, 0.13)))
    m.solid("torso", dark, block((0.075, 0.007, 0.006), 0.004).moved((0, 0.325, 0.128)))
    m.solid(head, grey, rod([(0, 0.86, 0), (0, 0.94, 0)], 0.013, 8, 2))
    bulb = m.bone("tail1", (0, 0.95, 0), head)
    m.solid(bulb, Mat("#ff5a4a", rough=0.15, glow=0.75, fuzz=0), sphere(0.036, 14).moved((0, 0.965, 0)))
    m.pose("b", armL=(0, 0, 104), armR=(0, 0, -104), head=(0, 0, 8), tail1=dict(s=1.4))
    return m


@toy
def alien() -> Model:
    m = Model("alien", yaw=0)
    green, pale, rock = clay("#8fe04a"), clay("#d2f59a"), Mat("#a9abb8", rough=0.9, fuzz=0.5)
    body = m.bone("body", (0, 0.1, 0))
    m.bone("torso", (0, 0.1, 0), body)
    head = m.bone("head", (0, 0.45, 0), body)
    c = m.clay(k=0.05)
    c.limb("torso", (0, 0.1, 0), (0, 0.42, 0), 0.15, 0.14, green)
    c.ball(head, (0, 0.6, 0), (0.25, 0.21, 0.2), green)
    c.spot((0, 0.3, 0.13), (0.1, 0.14, 0.08), pale, on="torso")
    for x, tilt in ((-0.12, -0.05), (0.0, 0.0), (0.12, 0.05)):
        c.limb(head, (x, 0.76, 0), (x + tilt, 0.9, 0.0), 0.024, 0.018, green, k=0.03)
        c.ball(head, (x + tilt * 1.2, 0.93, 0), 0.04, pale, k=0.01)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.14, 0.38, 0.04), body)
        c.limb(a, (s * 0.14, 0.38, 0.04), (s * 0.26, 0.28, 0.1), 0.042, 0.04, green, k=0.02)
        for i in (-1, 0, 1):
            c.ball(a, (s * (0.285 + 0.012 * abs(i)), 0.262 + i * 0.034, 0.11), 0.025, green, k=0.01)
    crater = m.clay(k=0.05, detail=80, tris=2400, joint=0.01)
    crater.ring("root", (0, 0.07, 0), 0.32, 0.12, rock)
    crater.cut(lambda p: p[:, 1], 0.006)
    for x, y, z, r in ((0.22, 0.1, 0.34, 0.06), (-0.27, 0.1, 0.28, 0.05), (0.02, 0.08, 0.42, 0.045), (-0.1, 0.17, 0.33, 0.035)):
        crater.cut(lambda p, at=(x, y, z), r=r: d_ball(p, at, r), 0.02)
    # Three eyes are better than two.
    for i, x in enumerate((-0.1, 0.0, 0.1)):
        y = 0.63 + (0.03 if i == 1 else 0)
        p, n = c.hit((x, y, 2), (0, 0, -1))
        e = m.bone(f"eye{'LMR'[i]}", p, head)
        fr = facing(n)
        m.solid(e, TEETH, sphere((0.05, 0.053, 0.026), 16).moved(p, fr))
        m.solid(e, INK, sphere((0.029, 0.034, 0.018), 14).moved(p + n * 0.013, fr))
        m.solid(e, SHINE, sphere(0.0095, 8).moved(p + n * 0.03 + vec((-0.008, 0.012, 0)), fr))
    m.traits["blinks"] = ["eyeL", "eyeM", "eyeR"]
    f = Face(m, c, head, (0, 0.6, 0)).cheeks(0.165, -0.04, 0.036, 14).mouth(-0.07, 0.07)
    f.eye_spec, f.made["eye"] = (0, 0, 0.01, 1, 0), []
    f.look("smile", "happy")
    m.pose("a", body=dict(t=(0, -0.26, 0)), armL=(0, 0, -30), armR=(0, 0, 30))
    m.pose("b", armL=(0, 0, 92), armR=(0, 0, -92), head=(0, 0, 7))
    return m


@toy
def count_light() -> Model:
    return _lampish("count-light", Mat("#a9b4c2", rough=0.3, fuzz=0.1), Mat("#ffd23f", rough=0.25, glow=0.9, fuzz=0.1), clay("#a5714a"), ("smile", "happy"))


def _lampish(name: str, off: Mat, on: Mat, base: Mat, look: tuple[str, str]) -> Model:
    """A lamp that really lights up: the lit shade takes the place of the dark one."""
    m = _plain(name, 0, 0.1)
    head = "head"
    m.bones[head].at[:] = (0, 0.4, 0)
    for bone, mat in (("dark", off), ("lit", on)):
        b = m.bone(bone, (0, 0.42, 0), head)
        c = m.clay(k=0.04, detail=76, tris=2400, joint=0.004)
        c.ball(b, (0, 0.6, 0), (0.32, 0.29, 0.28), mat)
        c.ball(b, (0, 0.46, 0), (0.345, 0.1, 0.3), mat)
        c.cut(lambda p: p[:, 1] - 0.4, 0.02)
        last = c
    m.solid("torso", base, lathe([(0, 0), (0.2, 0), (0.21, 0.03), (0.17, 0.07), (0.07, 0.1), (0.045, 0.2), (0.05, 0.4), (0, 0.4)], 26, 30))
    m.only("a", "dark")
    m.only("b", "lit")
    rays = m.bone("spinrays", (0, 0.58, -0.05), "body")
    for i in range(9):
        a = math.radians(-100 + i * 25)
        m.solid(rays, Mat("#ffe05a", rough=0.4, glow=0.9, fuzz=0), rod([(math.sin(a) * 0.42, 0.58 + math.cos(a) * 0.4, -0.05), (math.sin(a) * 0.53, 0.58 + math.cos(a) * 0.51, -0.05)], 0.024, 8, 2))
    m.only("b", rays)
    m.traits["lights"] = 1
    return Build(m, last, (0, 0.58, 0)).face((0.1, 0.02, 0.043, 1.25, 4), (0.175, -0.05, 0.046, 12), (-0.07, 0.07), look)


@toy
def lamp() -> Model:
    return _lampish("lamp", Mat("#e4d9a8", rough=0.6, fuzz=0.4), Mat("#ffdf6a", rough=0.4, glow=0.95, fuzz=0.3), clay("#4f8fb5"), ("sleep", "happy"))


@toy
def siren() -> Model:
    m = _plain("siren", 0, 0.1)
    m.traits["floats"] = 0.6
    glass = [("dark", Mat("#3f8fe8", rough=0.1, glow=0.2, fuzz=0)), ("lit", Mat("#5ab0ff", rough=0.1, glow=0.9, fuzz=0))]
    for bone, mat in glass:
        b = m.bone(bone, (0, 0.24, 0), "body")
        c = m.clay(k=0.05, detail=72, tris=2000, joint=0.004)
        c.limb(b, (0, 0.3, 0), (0, 0.6, 0), 0.29, 0.25, mat)
        c.cut(lambda p: p[:, 1] - 0.23, 0.01)
    m.solid("body", STEEL, lathe([(0, 0), (0.39, 0), (0.41, 0.03), (0.4, 0.08), (0.35, 0.13), (0.33, 0.24), (0, 0.24)], 32, 30))
    m.only("a", "dark")
    m.only("b", "lit")
    rays = m.bone("spinrays", (0, 0.5, -0.05), "body")
    for i in range(11):
        a = math.radians(-110 + i * 22)
        r = 0.09 if i % 2 else 0.14
        m.solid(rays, Mat("#ffe05a" if i % 2 else "#7ac4ff", rough=0.4, glow=0.95, fuzz=0), cylinder(0.034, r * 0.5, 0.01, 8, top=0.004).moved((math.sin(a) * 0.46, 0.5 + math.cos(a) * 0.46, -0.05), (0, 0, -math.degrees(a))))
    m.only("b", rays)
    m.traits["flashes"] = 1
    return Build(m, c, (0, 0.5, 0)).face((0.1, 0.03, 0.043, 1.25, 4), (0.17, -0.045, 0.046, 12), (-0.07, 0.07), ("smile", "happy"), bone="body")


@toy
def alarm_bell() -> Model:
    m = _plain("alarm-bell", 0, 0.8)
    red = shiny("#e8342c")
    c = m.clay(k=0.03, detail=84, tris=3000, joint=0.004)
    c.ball("torso", (0, 0.52, 0), (0.36, 0.36, 0.24), red)
    c.ball("torso", (0, 0.89, 0), (0.05, 0.05, 0.05), red, k=0.02)
    m.solid("torso", clay("#33406a"), block((0.2, 0.05, 0.12), 0.03).moved((0, 0.13, 0)))
    m.solid("torso", STEEL, sphere((0.07, 0.07, 0.07), 16).moved((0, 0.055, 0)))
    zap = m.bone("zap", (0, 0.5, 0), "body")
    for s in (-1, 1):
        for y, a in ((0.82, 38), (0.6, 78), (0.34, 112)):
            t = math.radians(a)
            d, side = vec((s * math.sin(t), math.cos(t), 0)), vec((math.cos(t) * s, -math.sin(t), 0))
            o = vec((0, 0.5, 0)) + d * 0.43
            m.solid(zap, Mat("#ffd23f", rough=0.3, glow=0.7), rod([o, o + d * 0.07 + side * 0.035, o + d * 0.09 - side * 0.03, o + d * 0.17], [0.024, 0.02, 0.016, 0.006], 7, 3, smooth=False))
    m.only("b", zap)
    m.pose("b", torso=(0, 0, 9))
    m.traits["shivers"] = 1
    return Build(m, c, (0, 0.5, 0)).face((0.12, 0.05, 0.048, 1.25, 4), (0.21, -0.05, 0.052, 10), (-0.075, 0.085), ("smile", "happy"), bone="torso")


# --- toys and household --------------------------------------------------------------------------


@toy
def ball() -> Model:
    m = _plain("ball", 0, 0.4)
    c = m.clay(k=0.01, detail=100, tris=5200)
    hues = [Mat(h, rough=0.25, fuzz=0.2) for h in ("#ffc93a", "#e8392f", "#fbf6ea", "#3f8fe8", "#fbf6ea", "#4fb54a")]
    c.ball("torso", (0, 0.45, 0), 0.44, hues[0])
    tilt = turn((14, 0, -16))
    for i, mat in enumerate(hues[1:], 1):
        def stripe(p: np.ndarray, i: int = i) -> np.ndarray:
            q = (p - vec((0, 0.45, 0))) @ tilt
            a = (np.arctan2(q[:, 0], q[:, 2]) / (2 * np.pi) * 6 + 0.5) % 6
            return (np.abs((a - i - 0.5 + 3) % 6 - 3) - 0.5) * np.maximum(np.hypot(q[:, 0], q[:, 2]), 0.02)

        c.patch(stripe, mat)
    c.spot(vec((0, 0.45, 0)) + tilt @ vec((0, 0.44, 0)), 0.09, hues[2])
    m.pose("b", torso=dict(s=(1.1, 0.86, 1.1)))
    return Build(m, c, (0, 0.45, 0)).face((0.115, 0.04, 0.047, 1.25, 4), (0.21, -0.045, 0.05, 12), (-0.07, 0.08), ("smile", "happy"), bone="torso")


@toy
def teddy() -> Model:
    honey, pale = fur("#c98a58"), fur("#f0cfa0")
    b = sitter("teddy", honey, pale, plump=1.05, head=(0.24, 0.21, 0.2), muzzle=(0.095, 0.072, 0.07), muzzle_mat=pale, yaw=0)
    m, c = b.m, b.c
    add_ears(b, "head", "round", honey, pale, (0.185, 0.845, 0.03), (0.08, 0.08))
    nose(b, (0, 0.645, 0.23), (0.034, 0.025, 0.02), clay("#6a3f30"))
    c.patch(lambda p: d_box(p, (0.11, 0.2, 0.18), (0.05, 0.05, 0.12), 0.012), fur("#a86c40"), on="torso")
    for i in range(4):
        q, n = c.hit((0.055 + i * 0.035, 0.258, 1), (0, 0, -1))
        m.solid("torso", LINE, rod([q + vec((0, -0.014, 0.004)), q + vec((0, 0.014, 0.004))], 0.0045, 5, 2))
    for s, t in LR:
        c.spot((s * 0.2, 0.05, 0.27), (0.045, 0.034, 0.03), pale, on=f"leg{t}")
        m.pose("a", **{f"leg{t}": (-22, s * 14, 0), f"arm{t}": (-18, 0, s * 34)})
        m.pose("b", **{f"leg{t}": (-22, s * 14, 0), f"arm{t}": (-34, 0, s * 96)})
    bow = m.clay(k=0.01, detail=48, tris=700, joint=0.01)
    red = fur("#e23b34")
    for s in (-1, 1):
        bow.ball("body", (s * 0.06, 0.49, 0.16), (0.062, 0.042, 0.026), red, (0, 0, s * 14))
    bow.ball("body", (0, 0.49, 0.17), 0.026, red)
    m.pose("b", head=(-8, 0, 6))
    return b.face((0.092, 0.03, 0.034, 1.2, 6), (0.155, -0.045, 0.04, 20), (-0.095, 0.046), ("smile", "happy"))


@toy
def toy_windmill() -> Model:
    m = Model("toy-windmill", yaw=0)
    body = m.bone("body", (0, 0.0, 0))
    m.solid(body, clay("#d9a066"), cylinder(0.024, 0.33, 0.01, 14).moved((0, 0.33, 0)), cylinder(0.1, 0.025, 0.015, 20).moved((0, 0.02, 0)))
    sails = m.bone("spinsails", (0, 0.68, 0.05), body)
    m.traits["spinsails"] = "z"
    c = m.clay(k=0.004, detail=96, tris=3600, joint=0.004)
    for i, hexed in enumerate(("#ef4a42", "#ffc93a", "#46a0ea", "#5fbf6a")):
        a = i * 90
        c.slab(sails, (0, 0.68, 0.05), blob([(0.0, 0.0), (0.03, 0.16), (0.02, 0.32), (0.16, 0.3), (0.24, 0.18), (0.1, 0.05)], 30), 0.014, clay(hexed), (0, 0, a), puff=0.05)
        c.slab(sails, (0, 0.68, 0.062), blob([(0.0, 0.0), (0.03, 0.15), (0.03, 0.29), (0.1, 0.17)], 22), 0.014, clay(mix(hexed, "#ffffff", 0.4)), (0, 0, a), puff=0.03)
    m.solid(sails, GOLD, sphere((0.042, 0.042, 0.03), 16).moved((0, 0.68, 0.085)))
    m.traits["whirls"] = 1
    return m


@toy
def coat_stand() -> Model:
    m = _plain("coat-stand", 0, 0.1)
    wood = clay("#a5673a")
    m.solid("body", wood, cylinder(0.024, 0.47, 0.01, 14).moved((0, 0.5, -0.05)), cylinder(0.16, 0.022, 0.014, 24).moved((0, 0.022, -0.02)), sphere(0.04, 12).moved((0, 0.99, -0.05)))
    # In the dark it looks like somebody. With the light on it is only a coat.
    sets = (("dark", "#3a4166", "#2c3252", "#3a4166"), ("lit", "#ff8a4a", "#3fb0a4", "#ffc93a"))
    for bone, coat, sleeve, hat in sets:
        b = m.bone(bone, (0, 0.5, 0), "body")
        c = m.clay(k=0.04, detail=92, tris=3000, joint=0.004)
        c.limb(b, (0, 0.24, 0), (0, 0.6, 0), 0.19, 0.135, clay(coat))
        for s in (-1, 1):
            c.limb(b, (s * 0.12, 0.61, 0), (s * 0.24, 0.32, 0.03), 0.07, 0.066, clay(sleeve), k=0.03)
        c.cut(lambda p: p[:, 1] - 0.15, 0.02)
        h = m.clay(k=0.02, detail=56, tris=1300, joint=0.004)
        h.disc(b, (0, 0.83, 0), 0.22, 0.018, 0.016, clay(hat), rot=(-8, 0, 0))
        h.limb(b, (0, 0.85, 0), (0, 0.93, -0.01), 0.135, 0.11, clay(hat))
        if bone == "lit":
            h.patch(lambda p: np.maximum(np.abs(p[:, 1] - 0.87) - 0.02, np.hypot(p[:, 0], p[:, 2]) - 0.17), clay("#ef4a42"))
            for y in (0.28, 0.38, 0.5):
                q, n = c.hit((0, y, 1), (0, 0, -1))
                m.solid(b, GOLD, sphere((0.017, 0.017, 0.01), 10).moved(q, facing(n)))
            f = Face(m, c, b, (0, 0.56, 0)).eyes(0.05, 0.03, 0.022, 1.25).cheeks(0.09, -0.02, 0.024, 10).mouth(-0.03, 0.036)
            f.look("happy", "happy")
        else:
            for s in (-1, 1):
                m.solid(b, Mat("#ffe9a0", rough=0.3, glow=0.95, fuzz=0), sphere((0.026, 0.032, 0.014), 12).moved((s * 0.055, 0.7, 0.058)))
            c.ball(b, (0, 0.7, -0.01), (0.13, 0.12, 0.07), clay("#22263f"), k=0.02)
    m.only("a", "dark")
    m.only("b", "lit")
    return m


@toy
def hat() -> Model:
    m = _plain("hat", 24, 0.1)
    felt, band = fur("#a5673a"), clay("#6a3f2a")
    c = m.clay(k=0.05, detail=88, tris=3000)
    c.disc("torso", (0, 0.13, 0), 0.5, 0.028, 0.024, felt)
    c.limb("torso", (0, 0.2, 0), (0, 0.5, 0), 0.29, 0.22, felt, k=0.06)
    c.cut(lambda p: d_ball(p, (0, 0.78, 0), (0.09, 0.13, 0.22)), 0.06)
    c.cut(lambda p: p[:, 1] - 0.09, 0.01)
    c.patch(lambda p: np.maximum(np.abs(p[:, 1] - 0.225) - 0.045, np.hypot(p[:, 0], p[:, 2]) - 0.36), band)
    f = m.bone("tail1", (0.24, 0.24, 0.12), "body")
    g = m.clay(k=0.006, detail=60, tris=900, joint=0.03)
    g.slab(f, (0.25, 0.22, 0.14), leaf(0.52, 0.07, 0.8), 0.012, clay("#4aa0c8"), (0, 14, -26), puff=0.03)
    g.patch(lambda p: 0.55 - p[:, 1], clay("#fff3dc"))
    m.pose("a", body=(0, 0, 0))
    m.pose("b", body=dict(r=(10, 0, -16), t=(0, 0.1, 0)), tail1=(0, 0, -14))
    return m


@toy
def flower_bud() -> Model:
    m = Model("flower-bud", yaw=0)
    body = m.bone("body", (0, 0, 0))
    head = m.bone("head", (0, 0.45, 0), body)
    pink, deep = clay("#ff8fa3"), clay("#f56f8a")
    c = m.clay(k=0.02, detail=84, tris=3000)
    c.tube([body, head], [(0, 0, -0.02), (0.015, 0.25, -0.02), (0, 0.5, 0)], 0.026, LEAF, 8)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.02, 0.08, 0), body)
        c.slab(a, (s * 0.02, 0.07, 0.0), leaf(0.4, 0.08), 0.013, LEAF, (6, 0, s * -36), puff=0.05)
    c.ball(head, (0, 0.67, 0), (0.17, 0.2, 0.15), pink)
    for i in range(6):
        a = i * 60 + 30
        t = math.radians(a)
        p = m.bone(f"petal{i}", (math.sin(t) * 0.09, 0.53, math.cos(t) * 0.08), head)
        g = m.clay(k=0.01, detail=44, tris=420, joint=0.02)
        back = math.cos(t) < 0.3
        g.ball(p, (math.sin(t) * 0.125, 0.7 if back else 0.6, math.cos(t) * 0.105), (0.1, 0.2 if back else 0.11, 0.035), deep if i % 2 else pink, (-math.cos(t) * 6, a, 0))
        m.pose("b", **{f"petal{i}": (math.cos(t) * 40, 0, -math.sin(t) * 40)})
    m.pose("b", armL=(0, 0, -16), armR=(0, 0, 16), head=dict(t=(0, 0.03, 0)))
    return Build(m, c, (0, 0.7, 0)).face((0.062, 0.02, 0.03, 1.25, 6), (0.11, -0.03, 0.03, 16), (-0.045, 0.045), ("sleep", "happy"))


@toy
def kite() -> Model:
    m = _plain("kite", 0, 0.6)
    m.traits["hovers"] = 1
    c = m.clay(k=0.004, detail=100, tris=3600, joint=0.004)
    whole = np.array([(0, 0.98), (0.32, 0.66), (0, 0.16), (-0.32, 0.66)], dtype=F)
    c.slab("torso", (0, 0, 0), whole, 0.02, clay("#ffc93a"), puff=0.08)
    c.patch(lambda p: np.maximum(p[:, 0], 0.66 - p[:, 1]), clay("#ef4a42"))
    c.patch(lambda p: np.maximum(-p[:, 0], 0.66 - p[:, 1]), clay("#ffc93a"))
    c.patch(lambda p: np.maximum(p[:, 0], p[:, 1] - 0.66), clay("#46a0ea"))
    c.patch(lambda p: np.maximum(-p[:, 0], p[:, 1] - 0.66), clay("#5fbf6a"))
    t1 = m.bone("tail1", (0, 0.16, 0), "body")
    t2 = m.bone("tail2", (0.1, -0.05, 0), t1)
    for bone, pts in ((t1, [(0, 0.17, 0), (0.05, 0.05, 0), (0.1, -0.05, 0)]), (t2, [(0.1, -0.05, 0), (0.05, -0.17, 0), (0.12, -0.3, 0)])):
        m.solid(bone, clay("#fff3dc"), rod(pts, 0.011, 7, 8))
    for bone, (x, y), hexed in ((t1, (0.055, 0.04), "#ef4a42"), (t2, (0.085, -0.09), "#ffc93a"), (t2, (0.07, -0.21), "#46a0ea")):
        for s in (-1, 1):
            m.solid(bone, clay(hexed), sphere((0.055, 0.03, 0.02), 10).moved((x + s * 0.045, y, 0), (0, 0, s * 20)))
    m.pose("a", body=(-14, 0, 10))
    m.pose("b", body=(-24, 0, -24), tail1=(0, 0, 34), tail2=(0, 0, 26))
    m.traits["wags"] = 1.4
    return Build(m, c, (0, 0.64, 0)).face((0.08, 0.02, 0.036, 1.25, 0), (0.145, -0.035, 0.034, 0), (-0.055, 0.055), ("smile", "happy"), bone="torso")


@toy
def traffic_light() -> Model:
    m = _plain("traffic-light", 0, 0.1)
    green = shiny("#3a7f56")
    c = m.clay(k=0.012, detail=92, tris=3400, joint=0.004)
    c.box("torso", (0, 0.57, 0), (0.15, 0.41, 0.1), 0.06, green)
    c.limb("torso", (0, 0.03, 0), (0, 0.3, 0), 0.04, 0.04, green)
    c.disc("torso", (0, 0.025, 0), 0.15, 0.025, 0.015, green)
    for s in (-1, 1):
        for y in (0.83, 0.62):
            c.ball("torso", (s * 0.165, y + 0.02, 0), (0.055, 0.045, 0.06), green, (0, 0, s * 30))
    lamps = (("red", 0.85, "#ff4a3a", "#7a2f2c"), ("amber", 0.655, "#ffb52e", "#7a5a24"), ("green", 0.46, "#4ae070", "#2c5a3a"))
    for name, y, bright, dim in lamps:
        for lit in (True, False):
            b = m.bone(f"{name}{'On' if lit else 'Off'}", (0, y, 0.1), "body")
            m.solid(b, Mat(bright if lit else dim, rough=0.12, glow=0.85 if lit else 0.0, fuzz=0), sphere((0.075, 0.075, 0.035), 20).moved((0, y, 0.095)))
            if name != "amber":  # Red to start with, green when tapped.
                m.only("a" if (name == "red") == lit else "b", b)
            elif lit:
                m.hidden["a"].add(b)
                m.hidden["b"].add(b)
        m.solid("torso", green, rod([(math.sin(a) * 0.085, y + math.cos(a) * 0.085, 0.13) for a in np.linspace(math.radians(-80), math.radians(80), 9)], 0.016, 8, 14))
    return Build(m, c, (0, 0.3, 0)).face((0.055, 0.025, 0.024, 1.25), (0.1, -0.02, 0.024, 0), (-0.03, 0.036), ("smile", "happy"), bone="torso")


@toy
def helmet_boots() -> Model:
    m = _plain("helmet-boots", 0, 0.45)
    gold, black, band = shiny("#ffc93a"), shiny("#3a3640"), shiny("#ffb52e")
    for s, t in LR:
        g = m.bone(f"leg{t}", (s * 0.17, 0.0, 0), "root")
        c = m.clay(k=0.05, detail=64, tris=1700, joint=0.004)
        c.limb(g, (s * 0.17, 0.11, -0.03), (s * 0.17, 0.4, -0.05), 0.11, 0.105, black)
        c.ball(g, (s * 0.18, 0.075, 0.09), (0.115, 0.085, 0.17), black)
        c.cut(lambda p: p[:, 1] - 0.0, 0.008)
        c.cut(lambda p: 0.44 - p[:, 1], 0.01)
        c.cut(lambda p, s=s: d_disc(p, (s * 0.17, 0.46, -0.05), 0.08, 0.1, 0.01), 0.004)
        c.patch(lambda p: np.abs(p[:, 1] - 0.4) - 0.028, band)
        c.patch(lambda p: p[:, 1] - 0.028, band)
        m.pose("b", **{f"leg{t}": dict(r=(0, 0, s * -14), t=(s * 0.06, 0.05 if s > 0 else 0.0, 0))})
    top = m.bone("tail1", (0, 0.5, 0), "root")
    h = m.clay(k=0.03, detail=84, tris=2800, joint=0.004)
    h.ball(top, (0, 0.58, -0.02), (0.33, 0.3, 0.32), gold)
    h.disc(top, (0, 0.575, 0.0), 0.43, 0.024, 0.02, gold)
    h.limb(top, (0, 0.88, 0.14), (0, 0.88, -0.2), 0.036, 0.03, gold, k=0.04)
    h.cut(lambda p: p[:, 1] - 0.555, 0.004)
    m.solid(top, black, sphere((0.095, 0.11, 0.03), 6).moved((0, 0.7, 0.27), (-24, 0, 0)))
    m.solid(top, Mat("#ff7a2e", rough=0.3, glow=0.4), sphere((0.042, 0.065, 0.02), 12).moved((0, 0.7, 0.295), (-24, 0, 0)))
    m.pose("b", tail1=dict(t=(0, 0.12, 0), r=(0, 0, 8)))
    return m


@toy
def hose() -> Model:
    m = _plain("hose", 0, 0.3)
    red = shiny("#e2342c")
    coil = [(math.sin(t * 2 * math.pi * 2.6) * (0.08 + 0.075 * t * 2.6), 0.36 + math.cos(t * 2 * math.pi * 2.6) * (0.08 + 0.075 * t * 2.6), 0) for t in np.linspace(0, 1, 40)]
    m.solid("torso", red, rod(coil, 0.048, 12, 90))
    neck = m.bone("arm1", (0.0, 0.62, 0.04), "body")
    m.solid(neck, red, rod([(-0.22, 0.45, 0.04), (-0.05, 0.7, 0.07), (0.16, 0.74, 0.07), (0.28, 0.76, 0.07)], 0.048, 12, 20))
    c = m.clay(k=0.02, detail=64, tris=1700, joint=0.004)
    c.limb(neck, (0.28, 0.76, 0.07), (0.4, 0.83, 0.07), 0.07, 0.08, GOLD)
    c.limb(neck, (0.42, 0.84, 0.07), (0.52, 0.9, 0.07), 0.066, 0.05, GOLD)
    c.disc(neck, (0.41, 0.835, 0.07), 0.094, 0.014, 0.01, GOLD, rot=(0, 0, -60))
    c.disc(neck, (0.53, 0.905, 0.07), 0.066, 0.016, 0.01, GOLD, rot=(0, 0, -60))
    jet = m.bone("jet", (0.55, 0.92, 0.07), neck)
    for i in range(6):
        a = (i - 2.5) * 0.07
        m.solid(jet, WATER, rod([(0.55, 0.915, 0.07), (0.68, 1.05 + a, 0.09), (0.84, 1.02 + a * 1.7, 0.1 + a * 0.6), (0.96, 0.8 + a * 2, 0.12 + a)], [0.018, 0.03, 0.024, 0.01], 7, 10))
    drops(m, jet, [(1.0, 0.72, 0.16), (0.92, 1.08, 0.08), (1.02, 0.9, 0.04)], 0.026, WATER)
    m.only("b", jet)
    m.pose("b", arm1=(0, 0, 14), body=(0, 0, -4))
    f = Face(m, c, neck, (0.345, 0.79, 0.07)).eyes(0.03, 0.022, 0.017, 1.25).cheeks(0.055, -0.012, 0.015).mouth(-0.018, 0.024)
    f.look("smile", "happy")
    return m


@toy
def flame() -> Model:
    m = _plain("flame", 0, 0.15)
    hot, warm, core = Mat("#ff7a2a", rough=0.45, glow=0.85, fuzz=0.1), Mat("#ffb02e", rough=0.45, glow=0.9, fuzz=0.1), Mat("#ffe05a", rough=0.45, glow=0.9, fuzz=0.1)
    fire = m.bone("fire", (0, 0.12, 0), "body")
    c = m.clay(k=0.07, detail=92, tris=4200)
    c.ball(fire, (0, 0.36, 0), (0.25, 0.23, 0.2), hot)
    for x, y, r, lean in ((0, 0.92, 0.12, 0.04), (-0.17, 0.7, 0.09, -0.05), (0.18, 0.74, 0.09, 0.05), (-0.27, 0.5, 0.06, -0.05), (0.28, 0.52, 0.06, 0.06)):
        c.limb(fire, (x * 0.6, 0.42, 0), (x + lean, y, 0), r, 0.012, hot)
    c.patch(lambda p: d_ball(p, (0, 0.38, 0.12), (0.2, 0.24, 0.16)) + 0.02 * np.sin(p[:, 0] * 24), warm)
    c.patch(lambda p: d_ball(p, (0, 0.33, 0.18), (0.14, 0.15, 0.12)), core)
    steam = m.bone("smoke", (0, 0.12, 0), "body")
    s = m.clay(k=0.05, detail=80, tris=2600)
    for x, y, r in ((0, 0.34, 0.22), (-0.16, 0.44, 0.13), (0.16, 0.46, 0.14), (0.0, 0.6, 0.15), (0.1, 0.75, 0.11), (-0.06, 0.84, 0.08)):
        s.ball(steam, (x, y, 0), (r, r, r * 0.85), Mat("#f0eef4", rough=0.95, fuzz=1))
    for i in range(7):
        a = i * 0.9
        m.solid("root", clay("#8a5a34"), cylinder(0.04, 0.17, 0.015, 10, "x").moved((math.sin(a) * 0.1, 0.05 + 0.028 * (i % 3), math.cos(a) * 0.08), (0, i * 52, 8)))
    for i in range(9):
        a = i * 0.7
        m.solid("root", STONE if i % 2 else clay("#9a94a4"), sphere((0.075, 0.055, 0.065), 8).moved((math.sin(a) * 0.34, 0.035, math.cos(a) * 0.28)))
    m.only("a", fire)
    m.only("b", steam)
    m.traits["flickers"] = 1
    Build(m, c, (0, 0.34, 0)).face((0.075, 0.02, 0.034, 1.25, 4), (0.135, -0.035, 0.034, 12), (-0.05, 0.055), ("smile", "smile"), bone=fire)
    plain = m.bone
    m.bone = lambda name, at, parent="root": plain(f"{name}Smoke", at, parent)  # type: ignore[method-assign,misc]
    f = Face(m, s, steam, (0, 0.36, 0)).eyes(0.075, 0.02, 0.034, 1.25, 4).cheeks(0.135, -0.035, 0.034, 12).mouth(-0.055, 0.05)
    f.look("ooh", "ooh")
    m.bone = plain  # type: ignore[method-assign]
    return m


# --- growing things ------------------------------------------------------------------------------


def _seed_shape(m: Model, dark: Mat, light: Mat, y: float, size: float) -> Clay:
    c = m.clay(k=0.06, detail=96, tris=4600)
    c.ball("torso", (0, y, 0), (0.22 * size, 0.27 * size, 0.17 * size), dark)
    c.limb("torso", (0, y + 0.1 * size, 0), (0, y + 0.36 * size, 0), 0.14 * size, 0.02 * size, dark)
    for i in range(-4, 5):
        c.patch(lambda p, i=i: np.abs(p[:, 0] - i * 0.062 * size * np.sqrt(np.clip(1.15 - ((p[:, 1] - y) / (0.36 * size)) ** 2, 0.02, 1))) - 0.0125 * size, light)
    return c


@toy
def seed() -> Model:
    m = _plain("seed", 0, 0.1)
    c = _seed_shape(m, clay("#5a4642"), clay("#f3e6cf"), 0.42, 1.25)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.24, 0.4, 0.04), "body")
        g = m.clay(k=0.01, detail=32, tris=300, joint=0.01)
        g.limb(a, (s * 0.23, 0.4, 0.04), (s * 0.35, 0.47, 0.08), 0.032, 0.036, clay("#c9a27a"))
        m.only("b", a)
    mound(m, SOIL, 0.42, 0.16)
    _pebbles(m, 0.36)
    m.pose("b", body=dict(t=(0, 0.05, 0)), armL=(0, 0, 14), armR=(0, 0, -14))
    # A paler face, so the eyes show up against the stripes.
    c.spot((0, 0.4, 0.2), (0.175, 0.125, 0.12), clay("#e9cfa8"))
    return Build(m, c, (0, 0.41, 0)).face((0.075, 0.03, 0.034, 1.25, 4), (0.125, -0.035, 0.032, 10), (-0.045, 0.05), ("sleep", "yawn"), bone="torso")


@toy
def seed_root() -> Model:
    m = _plain("seed-root", 0, 0.4)
    dirt = m.clay(k=0.05, detail=88, tris=3000, joint=0.01)
    dirt.disc("root", (0, 0.46, -0.13), 0.47, 0.1, 0.06, SOIL, rot=(90, 0, 0))
    for i in range(12):
        a = i * math.pi / 6
        dirt.ball("root", (math.sin(a) * 0.4, 0.46 + math.cos(a) * 0.42, -0.1), 0.1, SOIL)
    dirt.cut(lambda p: p[:, 1], 0.01)
    for i in range(12):
        a = i * 2.4
        m.solid("root", STONE if i % 2 else clay("#c9a27a"), sphere((0.032, 0.026, 0.02), 7).moved((math.sin(a) * 0.36, 0.46 + math.cos(a) * 0.36, -0.03), (0, 0, i * 40)))
    c = _seed_shape(m, clay("#c49a68"), clay("#7a5a40"), 0.56, 0.86)
    c.spot((0, 0.56, 0.16), (0.135, 0.1, 0.1), clay("#f0d9b4"))
    roots = m.bone("roots", (0, 0.36, 0), "body")
    white = clay("#fff3dc")
    m.solid(roots, white, rod([(0, 0.38, 0.0), (0.01, 0.24, 0.03), (0, 0.08, 0.03)], [0.032, 0.022, 0.008], 8, 10))
    for s in (-1, 1):
        m.solid(roots, white, rod([(0, 0.34, 0.01), (s * 0.12, 0.24, 0.04), (s * 0.27, 0.19, 0.03)], [0.026, 0.018, 0.006], 8, 10), rod([(0, 0.28, 0.02), (s * 0.08, 0.17, 0.04), (s * 0.17, 0.08, 0.03)], [0.02, 0.014, 0.005], 8, 10), rod([(s * 0.12, 0.24, 0.04), (s * 0.18, 0.15, 0.05), (s * 0.24, 0.1, 0.04)], [0.012, 0.004], 7, 6))
    m.pose("a", roots=dict(s=(0.3, 0.42, 0.6)))
    m.pose("b", roots=dict(s=1.0), body=dict(t=(0, 0.02, 0)))
    return Build(m, c, (0, 0.56, 0)).face((0.056, 0.025, 0.026, 1.25, 4), (0.095, -0.025, 0.025, 8), (-0.035, 0.036), ("smile", "glad"), bone="torso")


@toy
def sprout() -> Model:
    m = Model("sprout", yaw=0)
    body = m.bone("body", (0, 0.05, 0))
    stem = m.bone("torso", (0, 0.05, 0), body)
    head = m.bone("head", (0, 0.42, 0), stem)
    green, pale = clay("#7cc84a"), clay("#a8dc6a")
    c = m.clay(k=0.03, detail=88, tris=3000, joint=0.06)
    c.tube([stem, head], [(0, 0.02, 0), (0.01, 0.28, 0.01), (0, 0.62, 0)], [0.085, 0.075, 0.05], pale, 12)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.03, 0.62, 0), head)
        g = m.clay(k=0.012, detail=56, tris=900, joint=0.02)
        g.slab(a, (s * 0.03, 0.62, 0.0), leaf(0.42, 0.125, 0.7), 0.018, green, (6, 0, s * -58), puff=0.07)
        g.limb(a, (s * 0.04, 0.625, 0.03), (s * 0.3, 0.78, 0.045), 0.011, 0.005, pale)
    mound(m, SOIL, 0.36, 0.14)
    _pebbles(m, 0.3)
    m.pose("a", torso=dict(s=(1.1, 0.46, 1.1)), head=dict(s=(1, 1.35, 1)), armL=(0, 0, -34), armR=(0, 0, 92))
    m.pose("b", torso=dict(s=(1, 1.08, 1)), armL=(0, 0, 10), armR=(0, 0, -10))
    return Build(m, c, (0, 0.44, 0)).face((0.037, 0.025, 0.022, 1.25, 4), (0.055, -0.022, 0.018, 20), (-0.03, 0.028), ("glad", "happy"))


@toy
def sunflower_bud() -> Model:
    m = Model("sunflower-bud", yaw=0)
    body = m.bone("body", (0, 0.05, 0))
    stem = m.bone("torso", (0, 0.05, 0), body)
    head = m.bone("head", (0, 0.6, 0), body)
    green, dark = clay("#8cc84a"), clay("#5fa23a")
    c = m.clay(k=0.02, detail=104, tris=5200, joint=0.05)
    c.tube([stem, stem, head], [(0, 0.02, 0), (0.02, 0.32, 0), (0, 0.64, 0)], 0.042, green, 10)
    c.ball(head, (0, 0.76, 0), (0.155, 0.15, 0.135), green)
    for i in range(9):
        a = i * 40
        t = math.radians(a)
        c.limb(head, (math.sin(t) * 0.12, 0.8, math.cos(t) * 0.1 - 0.02), (math.sin(t) * 0.075, 0.98, math.cos(t) * 0.055 - 0.02), 0.045, 0.01, dark, k=0.012)
    c.ball(head, (0, 0.92, -0.01), (0.06, 0.08, 0.055), clay("#ffc93a"), k=0.004)
    for i, (y, s, size) in enumerate(((0.16, 1, 0.34), (0.22, -1, 0.34), (0.38, 1, 0.27), (0.45, -1, 0.27))):
        a = m.bone(f"arm{i}", (s * 0.03, y, 0), stem)
        g = m.clay(k=0.01, detail=52, tris=640, joint=0.01)
        g.slab(a, (s * 0.03, y, 0), leaf(size, size * 0.27, 0.65), 0.014, dark if i % 2 else green, (10, 0, s * -62), puff=0.05)
        m.pose("a", **{f"arm{i}": dict(r=(0, 0, s * -16), s=0.9)})
    mound(m, SOIL, 0.36, 0.13)
    _pebbles(m, 0.3)
    m.pose("b", torso=dict(s=(0.92, 1.9, 0.92)), head=dict(t=(0, 0.52, 0)))
    for i, y in enumerate((0.16, 0.22, 0.38, 0.45)):
        m.pose("b", **{f"arm{i}": dict(s=(1.1, 0.62, 1.1))})
    m.traits["grows"] = 1
    return Build(m, c, (0, 0.76, 0)).face((0.056, 0.0, 0.028, 1.25, 6), (0.1, -0.04, 0.027, 18), (-0.05, 0.04), ("smile", "happy"))


@toy
def worm() -> Model:
    m = Model("worm", yaw=16)
    pink, band = clay("#ff9ab0"), clay("#f57f9a")
    body = m.bone("body", (0, 0.05, 0))
    low = m.bone("torso", (-0.05, 0.1, 0), body)
    mid = m.bone("neck", (-0.06, 0.32, 0), low)
    head = m.bone("head", (0.02, 0.56, 0.04), mid)
    c = m.clay(k=0.06, detail=100, tris=4600, joint=0.07)
    c.tube([low, mid, head], [(0.02, 0.0, 0), (-0.1, 0.2, 0), (-0.06, 0.42, 0.02), (0.03, 0.62, 0.05)], [0.125, 0.12, 0.125, 0.15], pink, 14)
    c.ball(head, (0.03, 0.68, 0.06), (0.18, 0.18, 0.165), pink)
    for y in (0.16, 0.25, 0.34, 0.43):
        c.patch(lambda p, y=y: np.abs(p[:, 1] - y + p[:, 0] * 0.25) - 0.013, band, on=(low, mid))
    hill = mound(m, SOIL, 0.42, 0.15)
    hill.ring("root", (0, 0.1, 0), 0.17, 0.055, SOIL)
    _pebbles(m, 0.36)
    m.pose("a", torso=dict(r=(0, 0, 14), t=(0, -0.13, 0)), neck=(20, 0, -44), head=(-6, 0, 26))
    m.pose("b", head=(-6, 0, 6))
    return Build(m, c, (0.03, 0.68, 0.06)).face((0.075, 0.03, 0.034, 1.25, 8), (0.125, -0.035, 0.034, 20), (-0.055, 0.052), ("smile", "happy"))


@toy
def cat_tree() -> Model:
    grey, dark, pale = fur("#a4adbd"), fur("#7f899c"), fur("#f2f4f8")
    b = sitter("cat-tree", grey, pale, paw=pale, muzzle=(0.085, 0.055, 0.055))
    m, c = b.m, b.c
    m.yaw = 10
    add_ears(b, "head", "pointed", grey, clay("#ffab9f"), (0.135, 0.82, 0.04), (0.08, 0.14))
    for x, w in ((0, 0.018), (-0.06, 0.014), (0.06, 0.014)):
        c.spot((x, 0.86, 0.16), (w, 0.075, 0.2), dark, on="head")
    for s in (-1, 1):
        for y in (0.68, 0.62):
            c.spot((s * 0.235, y, 0.08), (0.075, 0.012, 0.11), dark, on="head")
    add_tail(b, [(0.0, 0.08, -0.16), (0.16, 0.06, -0.3), (0.3, 0.2, -0.3), (0.28, 0.42, -0.26)], [0.042, 0.046, 0.044, 0.03], [grey, dark] * 4)
    nose(b, (0, 0.64, 0.2), (0.021, 0.015, 0.012), clay("#e07a7e"))
    branch = m.clay(k=0.02, detail=88, tris=1700, joint=0.01)
    branch.tube("root", [(-0.6, -0.08, 0), (-0.2, -0.045, 0.06), (0.2, -0.05, 0.05), (0.55, 0.05, 0)], [0.075, 0.075, 0.06, 0.03], clay("#8a5a34"), 12)
    for x, y, a in ((0.45, 0.02, -30), (0.52, 0.04, -100), (-0.45, -0.04, 36), (0.3, -0.05, 170), (0.5, 0.05, 20)):
        branch.slab("root", (x, y, 0.05), leaf(0.24, 0.075), 0.012, LEAF, (0, 0, a), puff=0.04)
    m.pose("b", body=dict(t=(0, 0.12, 0)), armL=(-30, 0, 70), armR=(-30, 0, -70), head=(-8, 0, 6))
    return b.face((0.09, 0.018, 0.04, 1.25, 6), (0.152, -0.055, 0.038, 18), (-0.075, 0.045), ("worried", "happy"))


# --- big feelings --------------------------------------------------------------------------------


@toy
def elephant_happy() -> Model:
    blue, inner, pale = clay("#6fa4e6"), clay("#ffb8c0"), clay("#fff3dc")
    b = stander("elephant-happy", blue, None, head=(0.215, 0.195, 0.19), head_y=0.68, body=(0.19, 0.2, 0.165), muzzle=None, limb=0.066)
    m, c = b.m, b.c
    for s, t in LR:
        ear = m.bone(f"ear{t}", (s * 0.18, 0.72, -0.02), "head")
        c.ball(ear, (s * 0.33, 0.7, -0.04), (0.18, 0.19, 0.035), blue, (0, s * 18, 0), k=0.03)
        c.spot((s * 0.34, 0.69, 0.0), (0.13, 0.14, 0.036), inner, (0, s * 18, 0), on=ear)
        for i in (-1, 0, 1):
            c.ball(f"leg{t}", (s * 0.092 + i * 0.045, 0.025, 0.145), (0.02, 0.022, 0.014), pale, k=0.004)
        c.limb("head", (s * 0.09, 0.6, 0.17), (s * 0.12, 0.555, 0.25), 0.024, 0.012, pale, k=0.006)
    t1 = m.bone("trunk1", (0, 0.62, 0.2), "head")
    t2 = m.bone("trunk2", (0, 0.45, 0.33), t1)
    c.tube([t1, t2], [(0, 0.66, 0.16), (0, 0.6, 0.27), (0, 0.46, 0.33), (0, 0.34, 0.34), (0, 0.29, 0.41)], [0.095, 0.075, 0.058, 0.05, 0.044], blue, 16, k=0.05)
    for y in (0.41, 0.48, 0.55):
        c.patch(lambda p, y=y: np.maximum(np.abs(p[:, 1] - y) - 0.005, 0.3 - p[:, 2]), clay("#5588cc"), on=(t1, t2))
    tail = m.bone("tail1", (0, 0.26, -0.15), "body")
    c.limb(tail, (0, 0.27, -0.14), (0, 0.17, -0.22), 0.022, 0.014, blue, k=0.02)
    m.pose("b", armL=(0, 0, 92), armR=(0, 0, -92), legL=(-30, 0, 0), earL=(0, -30, 10), earR=(0, 30, -10), trunk1=(-56, 0, 0), trunk2=(-60, 0, 0), head=(-10, 0, 6))
    f = Face(m, c, "head", (0, 0.68, 0.03)).eyes(0.105, 0.03, 0.035, 1.25, 12).cheeks(0.155, -0.045, 0.036, 24)
    f.LOOKS = {**Face.LOOKS, "joy": ("arch",)}  # type: ignore[misc]
    f.look("blank", "joy")
    return m


@toy
def penguin_sad() -> Model:
    navy, white, orange = fur("#33406a"), fur("#fdfaf4"), gloss("#ffa02e")
    m = Model("penguin-sad", yaw=14)
    body = m.bone("body", (0, 0.1, 0))
    torso = m.bone("torso", (0, 0.1, 0), body)
    head = m.bone("head", (0, 0.48, 0), body)
    c = m.clay(k=0.08)
    c.ball(torso, (0, 0.3, 0), (0.22, 0.27, 0.19), navy)
    c.ball(head, (0, 0.66, 0.02), (0.22, 0.2, 0.19), navy)
    c.spot((0, 0.28, 0.15), (0.165, 0.24, 0.13), white, on=torso)
    for s, t in LR:
        c.spot((s * 0.085, 0.655, 0.18), (0.11, 0.125, 0.11), white, on=head)
        w = m.bone(f"arm{t}", (s * 0.19, 0.42, 0), body)
        c.ball(w, (s * 0.235, 0.3, 0.02), (0.04, 0.15, 0.08), navy, (0, 0, s * 14), k=0.02)
        g = m.bone(f"leg{t}", (s * 0.09, 0.06, 0.02), body)
        c.ball(g, (s * 0.095, 0.03, 0.08), (0.075, 0.03, 0.1), orange, k=0.006)
    c.limb(head, (0, 0.85, 0.02), (0.03, 0.91, 0), 0.02, 0.008, navy, k=0.02)
    p, _ = c.hit((0, 0.635, 2), (0, 0, -1))
    m.solid(head, orange, sphere((0.042, 0.03, 0.055), 14).moved(p + vec((0, 0, 0.012))))
    cone = m.bone("cone", (0.36, 0.05, 0.16))
    m.solid(cone, clay("#e0a860"), cylinder(0.07, 0.12, 0.01, 16, top=0.008).moved((0.44, 0.07, 0.16), (0, 0, -84)))
    s_ = m.clay(k=0.03, detail=48, tris=900, joint=0.01)
    ice = clay("#ff9ab5")
    s_.ball(cone, (0.3, 0.07, 0.17), 0.085, ice)
    s_.ball(cone, (0.26, 0.015, 0.2), (0.14, 0.022, 0.11), ice)
    s_.cut(lambda q: q[:, 1], 0.004)
    m.solid(cone, shiny("#e8304a"), sphere(0.03, 12).moved((0.27, 0.155, 0.19)))
    tear = m.bone("tear", (0.12, 0.62, 0.2), head)
    q, n = c.hit((0.125, 0.585, 2), (0, 0, -1))
    drops(m, tear, [q + n * 0.012], 0.019, WATER)
    m.only("a", cone, tear)
    m.pose("a", head=(12, 0, 0), body=(4, 0, 0))
    m.pose("b", armL=(0, 0, 74), armR=(0, 0, -74), head=(-4, 0, 6))
    f = Face(m, c, head, (0, 0.66, 0.02)).eyes(0.085, 0.03, 0.035, 1.25, 8).cheeks(0.145, -0.04, 0.036, 22).mouth(-0.095, 0.045)
    f.look("sad", "happy")
    return m


@toy
def tiger_angry() -> Model:
    orange, black, cream = fur("#ff9a3a"), fur("#3f3036"), fur("#fff3e0")
    b = stander("tiger-angry", orange, cream, head=(0.225, 0.195, 0.185), head_y=0.68, body=(0.16, 0.19, 0.14), muzzle=(0.1, 0.068, 0.06), muzzle_mat=cream, hand=cream, foot=cream)
    m, c = b.m, b.c
    add_ears(b, "head", "round", orange, cream, (0.165, 0.84, 0.01), (0.064, 0.064))
    for x, w, h in ((0, 0.02, 0.07), (-0.062, 0.016, 0.055), (0.062, 0.016, 0.055)):
        c.spot((x, 0.855, 0.15), (w, h, 0.2), black, on="head")
    for s, t in LR:
        for y in (0.7, 0.64):
            c.spot((s * 0.225, y, 0.06), (0.07, 0.014, 0.12), black, on="head")
        for y in (0.4, 0.33, 0.26):
            c.spot((s * 0.165, y, 0.0), (0.075, 0.014, 0.15), black, on="torso")
        for q in (0.35, 0.7):
            at = vec((s * (0.13 + 0.12 * q), 0.43 - 0.14 * q, 0.045 * q))
            c.patch(lambda p, at=at, s=s: np.abs((p - at) @ vec((s * 0.62, -0.76, 0.1))) - 0.011, black, on=f"arm{t}")
        c.patch(lambda p: np.abs(p[:, 1] - 0.14) - 0.012, black, on=f"leg{t}")
    add_tail(b, [(0, 0.18, -0.1), (0.14, 0.12, -0.25), (0.3, 0.2, -0.28), (0.33, 0.38, -0.22)], [0.036, 0.038, 0.034], [orange, black] * 4)
    nose(b, (0, 0.645, 0.22), (0.026, 0.018, 0.014), clay("#e07a6a"))
    steam = m.bone("smoke", (0, 0.86, 0), "head")
    puff = m.clay(k=0.02, detail=64, tris=1100, joint=0.01)
    for s in (-1, 1):
        for x, y, r in ((0.27, 0.86, 0.045), (0.33, 0.92, 0.055), (0.39, 0.87, 0.04)):
            puff.ball(steam, (s * x, y, 0), r, Mat("#ffffff", rough=0.95, fuzz=1))
    breath = m.bone("gust", (0.1, 0.62, 0.28), "head")
    for i, (y, far) in enumerate(((0.62, 0.24), (0.58, 0.3), (0.54, 0.22))):
        m.solid(breath, Mat("#e8f6ff", rough=0.6, glow=0.2), rod([(0.05, 0.6, 0.27), (far, y, 0.33), (far + 0.08, y + 0.03, 0.32), (far + 0.05, y + 0.06, 0.31)], [0.008, 0.014, 0.012, 0.006], 7, 12))
    m.only("a", steam)
    m.only("b", breath)
    m.pose("a", armL=(-24, 0, 14), armR=(-24, 0, -14), head=(6, 0, 0))
    m.pose("b", armL=(-56, 0, -52), armR=(-56, 0, 52), head=(-6, 0, 0))
    m.traits["fumes"] = 1
    return b.face((0.092, 0.025, 0.036, 1.2, 8), (0.155, -0.045, 0.04, 20), (-0.085, 0.046), ("cross", "calm"))


@toy
def bunny_scared() -> Model:
    white, inner = fur("#fdf9f4"), clay("#ffab9f")
    m = Model("bunny-scared", yaw=8)
    body = m.bone("body", (0, 0.1, 0))
    m.bone("torso", (0, 0.1, 0), body)
    head = m.bone("head", (0, 0.42, 0), body)
    c = m.clay(k=0.05)
    c.ball("torso", (0, 0.24, -0.02), (0.18, 0.21, 0.17), white)
    c.ball(head, (0, 0.55, 0.02), (0.21, 0.19, 0.18), white)
    b = Build(m, c, (0, 0.55, 0.02))
    add_ears(b, head, "long", white, inner, (0.085, 0.69, 0.0), (0.055, 0.27), tilt=-8)
    nose(b, (0, 0.525, 0.2), (0.021, 0.015, 0.012), clay("#f08a94"))
    cloth, starry = fur("#4f86d8"), Mat("#ffe08a", rough=0.6, glow=0.15)
    for bone, high, z in (("up", 0.49, 0.06), ("down", 0.3, 0.05)):
        q = m.bone(bone, (0, 0.1, 0))
        g = m.clay(k=0.05, detail=92, tris=3000, joint=0.01)
        g.ball(q, (0, 0.06, z), (0.44, high, 0.3), cloth)
        for i in range(7):  # Folds along the hem.
            a = (i - 3) * 0.13
            g.ball(q, (a, 0.05, 0.29 - abs(a) * 0.35), (0.075, 0.07, 0.07), cloth)
        g.cut(lambda p: p[:, 1], 0.01)
        g.cut(lambda p, high=high: d_ball(p, (0, high + 0.1, -0.16), (0.32, 0.17 if high > 0.4 else 0.2, 0.22)), 0.03)
        for i in range(13):
            x, y = 0.37 * math.sin(i * 2.4) * (1 - i / 40), 0.07 + (high - 0.12) * ((i * 5) % 13) / 13
            g.patch(lambda p, x=x, y=y: d_outline(p[:, :2] - vec((x, y)), star(5, 0.034, 0.015)) + np.where(p[:, 2] > 0.02, 0, 1), starry)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.13, 0.34, 0.12), body)
        arm = m.clay(k=0.01, detail=32, tris=360, joint=0.01)
        arm.limb(a, (s * 0.13, 0.34, 0.12), (s * 0.13, 0.42, 0.27), 0.042, 0.044, white)
        arm.ball(a, (s * 0.13, 0.43, 0.285), 0.05, white)
        m.pose("b", **{f"arm{t}": dict(r=(34, 0, s * 8), t=(0, -0.02, 0.0))})
    m.only("a", "up")
    m.only("b", "down")
    m.pose("a", head=(4, 0, 0), earL=(14, 0, -18), earR=(14, 0, 18))
    m.pose("b", head=(-6, 0, 6))
    return b.face((0.085, 0.035, 0.037, 1.3, 8), (0.145, -0.03, 0.036, 22), (-0.08, 0.044), ("worried", "happy"))
