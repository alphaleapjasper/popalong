"""Small things that turn up in the middle of a scene."""
from kinds import *  # noqa: F403
from nature import *  # noqa: F403
from workshop import toy


@toy
def cat_branch() -> Model:
    """What the kitten is sitting on. It fits under the model called "kitten"."""
    m = plant("cat-branch", 0.0)
    line = wander((-0.62, -0.08, 0), (0.55, 0.05, 0), 14, 0.02, 4)
    line[:, 1] = np.interp(line[:, 0], [-0.62, -0.2, 0.2, 0.55], [-0.085, -0.055, -0.06, 0.05])
    wood = bark("#6c5844", along="x")
    m.solid(R, wood, limb(line, 0.062, 0.02, 14, lumps=0.14, seed=4))
    for i, (j, way) in enumerate(((10, (0.7, 0.6, 0.3)), (11, (0.6, -0.4, 0.5)), (3, (-0.3, 0.8, 0.4)), (12, (0.9, 0.3, -0.3)))):
        twig = wander(line[j], line[j] + unit(vec(way)) * 0.26, 6, 0.05, 20 + i)
        m.solid(R, wood, limb(twig, 0.013, 0.004, 6, lumps=0.2))
        m.solid(R, (SUMMER, SPRING)[i % 2], sprigs(twig, 15, 0.13, 40 + i, "oak", 0.9, 0.2))
    return m


@toy
def fire_pole() -> Model:
    """It goes with the model called "firefighter-slide", and reaches all the way up through the ceiling."""
    m = Model("fire-pole", yaw=0)
    m.solid(R, BRASS, cylinder(0.022, 1.2, 0.01, 28).moved((-0.19, 0.88, 0.26)))
    return m


@toy
def egg() -> Model:
    m, c = prop("egg", 90, 3000, 0.004)
    shell_ = Mat("#c89c78", rough=0.5, fuzz=0, stuff="leather")
    c.ball(R, (0, 0.36, 0), (0.33, 0.36, 0.33), shell_)
    c.ball(R, (0, 0.5, 0), (0.26, 0.42, 0.26), shell_, k=0.12)
    r = np.random.default_rng(4)
    for i in range(60):
        a, y, s = r.uniform(0, 6.28), r.uniform(0.05, 0.85), r.uniform(0.004, 0.018)
        p, n = c.hit((math.cos(a) * 2, y, math.sin(a) * 2), (-math.cos(a), 0, -math.sin(a)))
        c.spot(tuple(p), s, Mat("#9c6c4c", rough=0.5, fuzz=0, stuff="leather"))
    return m


@toy
def pearl() -> Model:
    m = Model("pearl", yaw=0)
    m.solid(R, Mat("#e8dcd8", rough=0.1, metal=0.25, fuzz=0), sphere(0.5, 40).moved((0, 0.5, 0)))
    return m


@toy
def grape() -> Model:
    m = Model("grape", yaw=0)
    skin = sphere((0.47, 0.5, 0.47), 40).moved((0, 0.5, 0))
    skin.tone = np.repeat((0.9 + 0.35 * np.clip(noise(skin.v, 5, 3, 3), -1, 1) + 0.25 * skin.n[:, 1])[:, None], 3, axis=1).astype(F)
    m.solid(R, Mat("#5c3464", rough=0.24, fuzz=0.4), skin)
    m.solid(R, bark("#6c5a3c"), limb(np.array([(0, 0.96, 0), (0.02, 1.04, 0), (0.05, 1.11, 0.01)], dtype=F), 0.034, 0.045, 9))
    return m


@toy
def ice_cream() -> Model:
    m, c = prop("ice-cream", 120, 3200, 0.004)
    wafer = Mat("#b87c40", rough=0.75, fuzz=0, stuff="leather")
    c.limb(R, (0, 0.02, 0), (0, 0.5, 0), 0.026, 0.19, wafer)
    c.cut(lambda p: 0.52 - p[:, 1], 0.004)
    lines = lambda p, s: np.abs(((p[:, 1] * 0.9 / 0.075 + s * np.arctan2(p[:, 0], p[:, 2]) * 2.546) % 1) - 0.5) * 0.075 - 0.007  # noqa: E731
    c.bumps.append(lambda p: -0.006 * np.clip(1 - np.minimum(lines(p, 1), lines(p, -1)) / 0.01, 0, 1))
    c.patch(lambda p: np.minimum(lines(p, 1), lines(p, -1)), Mat("#d09c5c", rough=0.75, fuzz=0, stuff="leather"))
    for y, r, hexed, seed in ((0.62, 0.235, "#cc8890", 2), (0.88, 0.19, "#a8c4a0", 5)):
        s = m.clay(k=0.02, detail=100, tris=3800)
        ice = Mat(hexed, rough=0.4, fuzz=0, stuff="coral")
        s.ball(R, (0, y, 0), (r, r * 0.92, r), ice)
        for i in range(11):
            a = i * math.tau / 11
            s.ball(R, (math.sin(a) * r * 0.86, y - r * 0.5 - 0.02 * (i % 3), math.cos(a) * r * 0.86), r * 0.24, ice, k=0.05)
        s.weather(0.024, 11, seed, 4, True)
    m.solid(R, Mat("#8c1420", rough=0.12, fuzz=0), sphere((0.066, 0.062, 0.066), 24).moved((0, 1.09, 0)))
    m.solid(R, STEM, rod([(0, 1.14, 0), (0.02, 1.2, 0), (0.07, 1.25, 0.01)], 0.006, 6, 8))
    return m


@toy
def hoop() -> Model:
    m = Model("hoop", yaw=0)
    for i in range(24):
        red = i % 2
        m.solid(R, Mat("#b03c2c" if red else "#e4dcc8", rough=0.36, fuzz=0, stuff="leather"), ring(0.47, 0.026, 6, 14, "z", 15).moved((0, 0.5, 0), (0, 0, i * 15)))
    return m


@toy
def quilt() -> Model:
    """A blanket with someone under it: a soft hump of patchwork, open at the front."""
    m, c = prop("quilt", 150, 9000, 0.03)
    base = fabric("#4c5c84")
    c.ball(R, (0, 0.1, -0.04), (0.6, 0.62, 0.5), base)
    c.disc(R, (0, 0.02, -0.02), 0.68, 0.03, 0.03, base)
    c.weather(0.055, 3.4, 5, 4)
    c.cut(lambda p: p[:, 1], 0.004)
    c.cut(lambda p: d_ball(p, (0, 0.0, 0.0), (0.54, 0.6, 0.44)), 0.004)
    around = lambda p: np.arctan2(p[:, 0], p[:, 2]) * 14 / math.tau  # noqa: E731
    seam = lambda p: np.minimum(np.abs(around(p) % 1 - 0.5), np.abs((p[:, 1] / 0.115) % 1 - 0.5))  # noqa: E731
    c.bumps.append(lambda p: -0.013 * np.sqrt(np.clip(0.5 - np.maximum(np.abs(around(p) % 1 - 0.5), np.abs((p[:, 1] / 0.115) % 1 - 0.5)), 0, 1)))
    for i, hexed in enumerate(("#b88c44", "#a04c50", "#5c8468", "#c8b48c", "#7c5474")):
        c.patch(lambda p, i=i: 0.5 - np.where((np.floor(around(p)) * 3 + np.floor(p[:, 1] / 0.115) * 2) % 6 == i, 1.0, 0.0), fabric(hexed))
    del seam
    return m


@toy
def acorn() -> Model:
    m, c = prop("acorn", 110, 3600, 0.006)
    nut = Mat("#94602c", rough=0.26, fuzz=0, stuff="wood")
    c.ball(R, (0, 0.36, 0), (0.27, 0.36, 0.27), nut)
    c.ball(R, (0, 0.015, 0), (0.03, 0.03, 0.03), nut, k=0.05)
    c.ball(R, (0, 0.66, 0), (0.32, 0.2, 0.32), Mat("#7c6444", rough=0.9, fuzz=0.2, stuff="scales"))
    c.cut(lambda p: np.maximum(np.abs(p[:, 1] - 0.5) - 0.02, 0.285 - np.hypot(p[:, 0], p[:, 2])), 0.01)
    c.tube(R, [(0, 0.8, 0), (0.01, 0.9, 0), (0.05, 0.98, 0)], [0.045, 0.026, 0.034], bark("#5c4a36"), 8)
    return m
