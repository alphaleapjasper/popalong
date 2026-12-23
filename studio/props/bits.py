"""Small things that turn up in the middle of a scene."""
from nature import *  # noqa: F403
from workshop import toy


@toy
def cat_branch() -> Model:
    """What the kitten is sitting on. It fits under the model called "kitten"."""
    m, c = prop("cat-branch", 88, 1700, 0.02)
    c.tube(R, [(-0.6, -0.08, 0), (-0.2, -0.045, 0.06), (0.2, -0.05, 0.05), (0.55, 0.05, 0)], [0.075, 0.075, 0.06, 0.03], clay("#8a5a34"), 12)
    for x, y, a in ((0.45, 0.02, -30), (0.52, 0.04, -100), (-0.45, -0.04, 36), (0.3, -0.05, 170), (0.5, 0.05, 20)):
        c.slab(R, (x, y, 0.05), leaf(0.24, 0.075), 0.012, clay("#5fae42"), (0, 0, a), puff=0.04)
    return m


@toy
def fire_pole() -> Model:
    """It goes with the model called "firefighter-slide", and reaches all the way up through the ceiling."""
    m = Model("fire-pole", yaw=0)
    m.solid(R, GOLD, cylinder(0.026, 1.2, 0.01, 18).moved((-0.19, 0.88, 0.26)))
    return m


@toy
def egg() -> Model:
    m, c = prop("egg", 64, 900, 0.004)
    shell = clay("#fff1d8")
    c.ball(R, (0, 0.36, 0), (0.33, 0.36, 0.33), shell)
    c.ball(R, (0, 0.5, 0), (0.26, 0.42, 0.26), shell, k=0.12)
    for i in range(9):
        a, y = i * 2.4, 0.2 + 0.07 * i
        r = 0.32 - abs(y - 0.36) * 0.28
        c.spot((math.sin(a) * r, y, math.cos(a) * r), (0.055, 0.05, 0.055), clay("#f0b67a"))
    return m


@toy
def pearl() -> Model:
    m = Model("pearl", yaw=0)
    m.solid(R, Mat("#fdf3ff", rough=0.12, fuzz=0, glow=0.25), sphere(0.5, 26).moved((0, 0.5, 0)))
    m.solid(R, Mat("#ffffff", rough=0.1, fuzz=0, glow=0.9), sphere(0.09, 10).moved((-0.17, 0.72, 0.38)))
    return m


@toy
def grape() -> Model:
    m = Model("grape", yaw=0)
    m.solid(R, shiny("#8a4fc8"), sphere((0.47, 0.5, 0.47), 22).moved((0, 0.5, 0)))
    m.solid(R, Mat("#e6ccff", rough=0.15, fuzz=0, glow=0.5), sphere(0.085, 10).moved((-0.17, 0.7, 0.36)))
    m.solid(R, clay("#7a9a3a"), cylinder(0.05, 0.08, 0.015, 10).moved((0, 1.03, 0)))
    return m


@toy
def ice_cream() -> Model:
    m, c = prop("ice-cream", 84, 1700, 0.012)
    cone, pink, mint = clay("#e8a95c"), clay("#ff9fc0"), clay("#a8e6cf")
    c.limb(R, (0, 0.02, 0), (0, 0.5, 0), 0.03, 0.2, cone)
    lines = lambda p, s: np.abs(((p[:, 1] * 0.9 + s * p[:, 0]) / 0.17) % 1 - 0.5) * 0.17 - 0.014  # noqa: E731
    c.patch(lambda p: np.maximum(np.minimum(lines(p, 1), lines(p, -1)), p[:, 1] - 0.42), clay("#c98440"))
    c.ball(R, (0, 0.62, 0), (0.25, 0.22, 0.25), pink)
    for i in range(9):
        a = i * math.tau / 9
        c.ball(R, (math.sin(a) * 0.2, 0.5, math.cos(a) * 0.2), (0.075, 0.07, 0.075), pink, k=0.03)
    c.ball(R, (0, 0.88, 0), (0.2, 0.18, 0.2), mint)
    m.solid(R, shiny("#e2283c"), sphere(0.075, 16).moved((0, 1.09, 0)))
    return m


@toy
def hoop() -> Model:
    m, c = prop("hoop", 92, 2200, 0.004)
    ring = [(math.sin(i * math.tau / 24) * 0.46, 0.5 + math.cos(i * math.tau / 24) * 0.46, 0) for i in range(25)]
    c.tube(R, ring, [0.05] * 25, clay("#ff6f59"), 40)
    c.patch(lambda p: np.sin(np.arctan2(p[:, 0], p[:, 1] - 0.5) * 8) * 0.05, clay("#fff6df"))
    return m


@toy
def quilt() -> Model:
    """A blanket with someone under it: a soft hump of patchwork, open at the front."""
    m, c = prop("quilt", 108, 3400, 0.03)
    base = fur("#7d8fe0")
    c.ball(R, (0, 0.1, -0.04), (0.6, 0.62, 0.5), base)
    c.disc(R, (0, 0.04, -0.02), 0.66, 0.03, 0.03, base)
    c.cut(lambda p: p[:, 1], 0.004)
    c.cut(lambda p: d_ball(p, (0, 0.0, 0.0), (0.54, 0.6, 0.44)), 0.004)
    around = lambda p: np.arctan2(p[:, 0], p[:, 2])  # noqa: E731
    for i, mat in enumerate((fur("#ffd36b"), fur("#ff9fb2"), fur("#9fe0c0"))):
        c.patch(lambda p, i=i: 0.5 - np.where((np.floor(around(p) * 10 / math.tau) + np.floor(p[:, 1] / 0.16)) % 4 == i, 1.0, 0.0), mat)
    return m


@toy
def acorn() -> Model:
    m, c = prop("acorn", 64, 900, 0.01)
    c.ball(R, (0, 0.36, 0), (0.27, 0.36, 0.27), clay("#d99a4e"))
    c.ball(R, (0, 0.66, 0), (0.33, 0.2, 0.33), clay("#8a5a34"))
    c.limb(R, (0, 0.8, 0), (0.04, 0.97, 0), 0.05, 0.035, clay("#6b4426"))
    return m
