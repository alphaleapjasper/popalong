"""Coco the chameleon, and the bright things Coco copies."""
from kinds import *  # noqa: F403
from workshop import toy

LEAF = clay("#4fa548")


def _coco(name: str, coat: Mat, dark: Mat, rainbow: bool = False) -> Model:
    m = Model(name, yaw=48)
    body = m.bone("body", (0, 0.3, 0))
    torso = m.bone("torso", (0, 0.3, 0), body)
    head = m.bone("head", (0, 0.46, 0.2), body)
    c = m.clay(k=0.055, detail=112, tris=6400)
    c.ball(torso, (0, 0.36, -0.02), (0.165, 0.19, 0.29), coat)
    c.ball(head, (0, 0.58, 0.29), (0.175, 0.165, 0.2), coat, k=0.05)
    c.limb(head, (0, 0.68, 0.24), (0, 0.8, 0.1), 0.1, 0.035, coat, k=0.06)
    c.ball(head, (0, 0.51, 0.42), (0.13, 0.08, 0.11), coat, k=0.05)
    for i in range(8):
        t = i / 7
        c.ball(torso, (0, 0.555 - 0.16 * t * t, 0.14 - t * 0.42), 0.034 - 0.012 * t, dark, k=0.012)
    for s, t in LR:
        c.ball(head, (s * 0.135, 0.63, 0.34), 0.092, coat, k=0.02)
        for z, n in ((0.16, "F"), (-0.17, "B")):
            g = m.bone(f"leg{n}{t}", (s * 0.12, 0.26, z), body)
            c.tube([g], [(s * 0.12, 0.28, z), (s * 0.23, 0.17, z), (s * 0.2, 0.04, z + 0.03)], [0.06, 0.05, 0.045], coat, 8, k=0.03)
            for toe in (-1, 1):
                c.ball(g, (s * 0.2 + toe * 0.03, 0.03, z + 0.075), (0.028, 0.026, 0.045), coat, k=0.01)
    t1 = m.bone("tail1", (0, 0.33, -0.28), body)
    t2 = m.bone("tail2", (0, 0.3, -0.5), t1)
    c.tube([t1, t2], [(0, 0.36, -0.24), (0, 0.3, -0.42), (0, 0.32, -0.58), (0, 0.46, -0.62), (0, 0.52, -0.5), (0, 0.44, -0.44), (0, 0.4, -0.51)], [0.095, 0.07, 0.055, 0.046, 0.036, 0.028, 0.02], coat, 26, k=0.04)
    if rainbow:
        hues = ("#ee4438", "#ff9430", "#ffd23f", "#4fb54a", "#3f8fe0", "#8f5fd6")
        for i, hexed in enumerate(hues[1:], 1):  # Bands from nose to tail.
            c.patch(lambda p, i=i: p[:, 2] - (0.36 - i * 0.155) - 0.25 * (p[:, 1] - 0.4), clay(hexed), on=(torso, "legFL", "legFR", "legBL", "legBR", t1, t2))
        c.patch(lambda p: 0.4 - p[:, 2] + (p[:, 1] - 0.55) * 0.4, clay("#ff9430"), on=head)
    else:
        for i, (y, z, r) in enumerate(((0.44, 0.06, 0.055), (0.36, -0.06, 0.06), (0.46, -0.14, 0.045), (0.28, 0.08, 0.04), (0.3, -0.2, 0.04))):
            for s in (-1, 1):
                c.spot((s * 0.15, y, z), (0.09, r, r * 1.15), dark, on=torso)
    white = Mat("#ffffff", rough=0.12, fuzz=0.0)
    for s, t in LR:
        eye = m.bone(f"eye{t}", (s * 0.165, 0.65, 0.385), head)
        look = vec((s * 0.62, 0.12, 0.78))
        frame = facing(look)
        centre = vec((s * 0.135, 0.63, 0.34)) + look / np.linalg.norm(look) * 0.045
        m.solid(eye, white, sphere(0.066, 18).moved(centre))
        m.solid(eye, INK, sphere((0.036, 0.038, 0.016), 16).moved(centre + frame[:, 2] * 0.056, frame))
        m.solid(eye, SHINE, sphere(0.012, 8).moved(centre + frame[:, 2] * 0.068 + vec((-0.012, 0.016, 0)), frame))
    m.traits["blinks"] = ["eyeL", "eyeR"]
    tongue = m.bone("tongue", (0, 0.47, 0.5), head)
    m.solid(tongue, TONGUE, rod([(0, 0.47, 0.48), (0, 0.45, 0.6), (0, 0.48, 0.68), (0, 0.55, 0.68)], [0.026, 0.024, 0.028, 0.036], 10, 14))
    if not rainbow:
        m.only("b", tongue)
    f = Face(m, c, head, (0, 0.55, 0.4)).cheeks(0.1, -0.03, 0.034, 42).mouth(-0.055, 0.085)
    f.eye_spec, f.made["eye"] = (0, 0, 0.01, 1, 0), []
    f.look("smile", "happy")
    m.traits["blinks"] = ["eyeL", "eyeR"]
    if rainbow:
        m.only("a", tongue)
        m.hidden["a"].add(tongue)
        m.pose("b", body=dict(r=(-20, 0, 0), t=(0, 0.06, 0)), legFL=(-40, 0, 20), legFR=(-40, 0, -20), head=(6, 0, 8), tail2=(0, 0, 24))
    else:
        m.pose("b", head=(-6, 0, 7), tail2=(18, 0, 0))
    return m


@toy
def coco() -> Model:
    """Plain white, because the app dyes this one whatever colour is wanted."""
    return _coco("coco", clay("#f6f1e8"), clay("#d9d2c8"))


@toy
def coco_rainbow() -> Model:
    return _coco("coco-rainbow", clay("#ee4438"), clay("#ffd23f"), rainbow=True)


@toy
def frog_green() -> Model:
    green, pale, dark = clay("#7ed04a"), clay("#d8f4a0"), clay("#5fb236")
    b = _frog("frog-green", green, pale, dark)
    m = b.m
    m.pose("b", body=dict(r=(-14, 0, 0), t=(0, 0.1, 0)), legL=(34, 0, 22), legR=(34, 0, -22), armL=(-60, 0, 50), armR=(-60, 0, -50))
    return b.face(dict(x=0.15, y=0.155, r=0.052, tall=1.12, side=6, white=1.3), (0.2, -0.045, 0.05, 16), (-0.05, 0.12), ("smile", "happy"))


def _frog(name: str, green: Mat, pale: Mat, dark: Mat) -> Build:
    m = Model(name, yaw=22)
    body = m.bone("body", (0, 0.2, 0))
    torso = m.bone("torso", (0, 0.2, 0), body)
    head = m.bone("head", (0, 0.42, 0.04), body)
    c = m.clay(k=0.06)
    c.ball(torso, (0, 0.28, -0.03), (0.23, 0.22, 0.2), green)
    c.ball(head, (0, 0.58, 0.04), (0.28, 0.2, 0.21), green, k=0.06)
    for s, t in LR:
        c.ball(head, (s * 0.15, 0.755, 0.07), 0.095, green, k=0.04)
        a = m.bone(f"arm{t}", (s * 0.14, 0.32, 0.1), body)
        c.limb(a, (s * 0.14, 0.33, 0.1), (s * 0.105, 0.07, 0.19), 0.052, 0.042, green, k=0.03)
        g = m.bone(f"leg{t}", (s * 0.2, 0.16, 0), body)
        c.ball(g, (s * 0.25, 0.14, 0.0), (0.105, 0.12, 0.17), green, k=0.04)
        for toe in (-1, 0, 1):
            c.limb(a, (s * 0.105, 0.04, 0.19), (s * 0.105 + toe * 0.042, 0.026, 0.265), 0.032, 0.022, green, k=0.012)
            c.limb(g, (s * 0.3, 0.034, 0.1), (s * 0.335 + toe * 0.058, 0.024, 0.2), 0.036, 0.026, green, k=0.012)
    c.spot((0, 0.3, 0.16), (0.15, 0.2, 0.12), pale, on=torso)
    c.patch(lambda p: p[:, 1] - 0.485, pale, on=head)
    for x, y, r in ((0.08, 0.78, 0.03), (-0.04, 0.8, 0.036), (0.24, 0.3, 0.036), (-0.25, 0.26, 0.04)):
        c.spot((x, y, 0.0 if y > 0.5 else 0.06), (r, r, 0.09), dark, on=(head, "legL", "legR"))
    return Build(m, c, (0, 0.58, 0.04))


@toy
def butterfly() -> Model:
    m = Model("butterfly", yaw=0)
    body = m.bone("body", (0, 0.45, 0))
    m.bone("torso", (0, 0.4, 0), body)
    head = m.bone("head", (0, 0.6, 0), body)
    orange, pale, dark, fluff = clay("#ff8f2e"), clay("#ffe0a0"), clay("#b0481e"), fur("#ffcf7a")
    c = m.clay(k=0.04, detail=80, tris=2600)
    c.ball("torso", (0, 0.4, 0.02), (0.085, 0.16, 0.085), fluff)
    c.ball(head, (0, 0.62, 0.04), (0.15, 0.135, 0.13), fluff, k=0.03)
    for y in (0.35, 0.28):
        c.patch(lambda p, y=y: np.abs(p[:, 1] - y) - 0.014, dark, on="torso")
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.06, 0.46, -0.02), body)
        up = blob([(0, 0), (0.12, 0.28), (0.34, 0.4), (0.46, 0.3), (0.42, 0.1), (0.24, -0.02)], 34) * vec((s, 1))
        low = blob([(0, 0.02), (0.26, 0.0), (0.36, -0.1), (0.3, -0.3), (0.16, -0.34), (0.05, -0.16)], 34) * vec((s, 1))
        g = m.clay(k=0.015, detail=84, tris=2400, joint=0.01)
        g.slab(w, (s * 0.05, 0.48, -0.03), up, 0.022, orange, puff=0.03)
        g.slab(w, (s * 0.05, 0.44, -0.035), low, 0.02, clay("#ffa94a"), puff=0.03)
        # A dark rim along the top edge.
        g.patch(lambda p, up=up, s=s: np.where(p[:, 1] > 0.5, 0, 1) - d_outline(p[:, :2] - vec((s * 0.05, 0.48)), up) - 0.03, dark, on=w)
        for x, y, r in ((0.32, 0.7, 0.06), (0.2, 0.62, 0.04), (0.27, 0.32, 0.055), (0.17, 0.24, 0.035)):
            g.spot((s * x, y, 0), (r, r, 0.2), pale, on=w)
        m.solid(head, dark, rod([(s * 0.05, 0.73, 0.04), (s * 0.08, 0.84, 0.05), (s * 0.15, 0.9, 0.06)], [0.011, 0.009], 7, 8))
        m.solid(head, orange, sphere(0.026, 10).moved((s * 0.155, 0.905, 0.06)))
    m.pose("a", wingL=(0, 22, 0), wingR=(0, -22, 0))
    m.pose("b", wingL=(0, -34, 8), wingR=(0, 34, -8), head=(-8, 0, 0))
    m.traits["flutters"] = 9
    return Build(m, c, (0, 0.62, 0.04)).face((0.058, 0.012, 0.028, 1.25, 8), (0.098, -0.035, 0.028, 22), (-0.042, 0.038), ("smile", "happy"))


@toy
def strawberry() -> Model:
    m = Model("strawberry", yaw=8)
    body = m.bone("body", (0, 0.45, 0))
    m.bone("torso", (0, 0.3, 0), body)
    m.bone("head", (0, 0.45, 0), body)
    c = m.clay(k=0.1)
    red, seed = Mat("#ee3438", rough=0.35, fuzz=0.2), clay("#ffd98a")
    c.ball("torso", (0, 0.6, 0), (0.285, 0.2, 0.24), red)
    c.ball("torso", (0, 0.4, 0), (0.2, 0.22, 0.18), red, k=0.14)
    c.ball("torso", (0, 0.27, 0), (0.12, 0.14, 0.11), red, k=0.12)
    buddy(m, c, red, wide=0.235, arm_y=0.46, foot_y=0.15)
    top = m.bone("tail1", (0, 0.78, 0), body)
    for i in range(7):
        a = i * 2 * math.pi / 7
        c.tube(top, [(0, 0.79, 0), (math.sin(a) * 0.13, 0.835, math.cos(a) * 0.11), (math.sin(a) * 0.25, 0.78, math.cos(a) * 0.21)], [0.045, 0.045, 0.012], LEAF, 7, k=0.012)
    c.limb(top, (0, 0.8, 0), (0.03, 0.93, 0), 0.03, 0.024, LEAF, k=0.02)
    for i in range(30):
        y = 0.74 - (i * 0.0165)
        a = i * 2.39996
        d = vec((math.sin(a), 0, math.cos(a)))
        if d[2] > 0.5 and 0.42 < y < 0.68:
            continue
        p, n = c.hit(vec((0, y, 0)) + d, -d)
        if c.owner(p) != "torso":
            continue
        m.solid("torso", seed, sphere((0.011, 0.02, 0.006), 7).moved(p + n * 0.002, facing(n)))
    cheer(m)
    return Build(m, c, (0, 0.56, 0)).face((0.09, 0.03, 0.042, 1.25, 6), (0.165, -0.04, 0.045, 16), (-0.065, 0.07), ("smile", "happy"), bone="torso")


def _round_fruit(name: str, skin: Mat, r: Vec, at: float, limb: Mat | None = None) -> tuple[Model, Clay]:
    m = Model(name, yaw=8)
    body = m.bone("body", (0, at, 0))
    m.bone("torso", (0, at - r[1] * 0.5, 0), body)
    m.bone("head", (0, at, 0), body)
    c = m.clay(k=0.05)
    c.ball("torso", (0, at, 0), r, skin)
    buddy(m, c, limb or skin, wide=r[0] * 0.95, arm_y=at - 0.03, foot_y=0.12)
    cheer(m)
    return m, c


def _stalk(m: Model, c: Clay, top: float, size: float = 0.2) -> None:
    t = m.bone("tail1", (0, top, 0), "body")
    c.limb(t, (0, top - 0.02, 0), (0.02, top + 0.09, 0), 0.022, 0.018, clay("#7a4a2a"), k=0.01)
    c.slab(t, (0.02, top + 0.045, 0.01), leaf(size, size * 0.27), 0.012, LEAF, (0, 0, -58), k=0.008, puff=0.04)


@toy
def orange() -> Model:
    m, c = _round_fruit("orange", Mat("#ff962a", rough=0.45, fuzz=0.3), (0.31, 0.3, 0.28), 0.45)
    _stalk(m, c, 0.75)
    return Build(m, c, (0, 0.47, 0)).face((0.105, 0.03, 0.045, 1.25, 6), (0.19, -0.045, 0.048, 14), (-0.07, 0.075), ("smile", "happy"), bone="torso")


@toy
def pear() -> Model:
    m, c = _round_fruit("pear", Mat("#a6d83e", rough=0.45, fuzz=0.3), (0.255, 0.235, 0.235), 0.36)
    c.ball("torso", (0, 0.62, 0), (0.15, 0.19, 0.145), Mat("#a6d83e", rough=0.45, fuzz=0.3), k=0.2)
    _stalk(m, c, 0.79, 0.17)
    return Build(m, c, (0, 0.44, 0)).face((0.085, 0.045, 0.038, 1.25, 6), (0.155, -0.03, 0.04, 14), (-0.055, 0.062), ("smile", "happy"), bone="torso")


@toy
def grapes() -> Model:
    m = Model("grapes", yaw=8)
    body = m.bone("body", (0, 0.5, 0))
    m.bone("torso", (0, 0.4, 0), body)
    m.bone("head", (0, 0.5, 0), body)
    purple = Mat("#9450cc", rough=0.24, fuzz=0.25)
    c = m.clay(k=0.022, detail=110, tris=6200)
    c.ball("torso", (0, 0.52, 0.02), (0.2, 0.22, 0.18), purple)
    for y, n, r in ((0.72, 7, 0.19), (0.58, 8, 0.23), (0.43, 7, 0.2), (0.29, 5, 0.14), (0.17, 3, 0.06)):
        for i in range(n):
            a = (i + (0.5 if n % 2 else 0)) * 2 * math.pi / n
            z = math.cos(a) * r * 0.85
            c.ball("torso", (math.sin(a) * r, y, z - (0.035 if z > 0.1 and 0.4 < y < 0.7 else 0)), 0.092, purple)
    buddy(m, c, purple, wide=0.27, arm_y=0.5, foot_y=0.1, feet=0.08)
    _stalk(m, c, 0.8)
    cheer(m)
    return Build(m, c, (0, 0.53, 0.02)).face((0.09, 0.03, 0.042, 1.25, 4), (0.17, -0.045, 0.042, 12), (-0.06, 0.07), ("smile", "happy"), bone="torso")


@toy
def blueberries() -> Model:
    m = Model("blueberries", yaw=0)
    m.bone("body", (0, 0.3, 0))
    blue = Mat("#4f66c8", rough=0.5, fuzz=0.75)
    dark = clay("#34438f")
    for i, (x, y, z, r) in enumerate(((-0.23, 0.28, 0.07, 0.215), (0.23, 0.28, 0.07, 0.215), (0.0, 0.6, -0.04, 0.215))):
        b = m.bone(f"berry{i}", (x, y - r, z), "body")
        c = m.clay(k=0.02, detail=60, tris=1900, joint=0.01)
        c.ball(b, (x, y, z), (r, r * 0.95, r * 0.95), blue)
        for q in range(5):
            a = q * 2 * math.pi / 5
            c.ball(b, (x + math.sin(a) * 0.055, y + r * 0.96, z + math.cos(a) * 0.05), (0.032, 0.022, 0.032), dark, k=0.012)
        if i < 2:
            for s in (-1, 1):
                c.ball(b, (x + s * 0.07, 0.035, z + 0.04), (0.045, 0.035, 0.06), blue, k=0.01)
        f = Face(m, c, b, (x, y, z))
        # Each berry has a face of its own, so its pieces need names of their own.
        plain = m.bone

        def named(name: str, at: Vec, parent: str | None = "root", i=i) -> str:
            return plain(f"{name}{i}", at, parent)

        m.bone = named  # type: ignore[method-assign]
        f.eyes(0.066, 0.02, 0.031, 1.25, 4).cheeks(0.118, -0.035, 0.032, 10).mouth(-0.048, 0.048)
        f.LOOKS = {"smile": ("eye", "smile"), "happy": ("eye", "open")}  # type: ignore[misc]
        f.look("smile", "happy")
        m.bone = plain  # type: ignore[method-assign]
    t = m.bone("tail1", (0.02, 0.8, -0.04), "berry2")
    g = m.clay(k=0.01, detail=48, tris=500, joint=0.01)
    g.slab(t, (0.03, 0.79, -0.04), leaf(0.26, 0.08), 0.012, LEAF, (0, 0, -52), puff=0.04)
    m.pose("b", berry0=(0, 0, 12), berry1=(0, 0, -12), berry2=dict(t=(0, 0.07, 0)))
    return m


@toy
def sunflower() -> Model:
    m = Model("sunflower", yaw=8)
    body = m.bone("body", (0, 0.05, 0))
    stem = m.bone("torso", (0, 0.05, 0), body)
    head = m.bone("head", (0, 0.6, 0), body)
    green = clay("#5aa83c")
    c = m.clay(k=0.02, detail=100, tris=5200)
    c.tube([stem, stem, head], [(0, 0, -0.03), (0.015, 0.3, -0.03), (0, 0.62, -0.03)], 0.03, green, 8)
    c.ball(head, (0, 0.72, 0.0), (0.155, 0.155, 0.075), clay("#7a4a28"))
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.02, 0.24 + (0.05 if s > 0 else 0), -0.02), body)
        c.slab(a, (s * 0.02, 0.24 + (0.05 if s > 0 else 0), -0.02), leaf(0.27, 0.085), 0.014, green, (8, 0, s * -58), puff=0.045)
    petals = m.clay(k=0.004, detail=110, tris=5200)
    for ring_, (n, far, hexed, z) in enumerate(((14, 0.28, "#ffb21e", -0.03), (14, 0.25, "#ffd02e", 0.005))):
        for i in range(n):
            a = (i + ring_ * 0.5) * 360 / n
            petals.slab(head, (0, 0.72, z), leaf(far, 0.052, 0.8), 0.011, clay(hexed), (0, 0, a), puff=0.05)
    for i in range(26):
        r, a = 0.028 * math.sqrt(i + 0.5), i * 2.39996
        if abs(math.cos(a) * r) < 0.075 and r < 0.115:
            continue
        m.solid(head, clay("#a86a36"), sphere(0.0105, 7).moved((math.sin(a) * r, 0.72 + math.cos(a) * r, 0.05 + 0.022 * math.cos(r * 9))))
    m.pose("b", head=(-8, 0, 8), armL=(0, 0, 40), armR=(0, 0, -40))
    return Build(m, c, (0, 0.72, 0)).face((0.055, 0.02, 0.027, 1.25), (0.1, -0.03, 0.027, 0), (-0.042, 0.045), ("smile", "happy"))


@toy
def flamingo() -> Model:
    m = Model("flamingo", yaw=46)
    body = m.bone("body", (0, 0.45, 0))
    torso = m.bone("torso", (0, 0.45, 0), body)
    neck = m.bone("neck", (0, 0.5, 0.1), body)
    head = m.bone("head", (0, 0.86, 0.1), neck)
    pink, deep, leg = clay("#ff8fb0"), clay("#f56a95"), clay("#f5839a")
    c = m.clay(k=0.04, detail=112)
    c.ball(torso, (0, 0.49, -0.03), (0.135, 0.13, 0.2), pink)
    c.limb(torso, (0, 0.5, -0.16), (0, 0.55, -0.27), 0.08, 0.03, deep, k=0.05)
    c.tube([neck, neck, head], [(0, 0.52, 0.1), (0, 0.6, 0.22), (0, 0.74, 0.16), (0, 0.88, 0.07), (0, 0.93, 0.14)], [0.066, 0.048, 0.042, 0.042, 0.05], pink, 18)
    c.ball(head, (0, 0.92, 0.15), (0.086, 0.082, 0.092), pink, k=0.03)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.12, 0.54, 0.02), body)
        c.ball(w, (s * 0.14, 0.5, -0.05), (0.034, 0.1, 0.16), deep, (0, 0, s * 8), k=0.015)
        g = m.bone(f"leg{t}", (s * 0.05, 0.4, 0), body)
        m.solid(g, leg, rod([(s * 0.05, 0.42, 0), (s * 0.05, 0.22, -0.02), (s * 0.05, 0.03, 0)], 0.015, 8, 8))
        m.solid(g, leg, sphere(0.024, 10).moved((s * 0.05, 0.22, -0.02)))
        m.solid(g, leg, sphere((0.04, 0.016, 0.055), 10).moved((s * 0.05, 0.018, 0.03)))
    beak = m.clay(k=0.01, detail=48, tris=700, joint=0.005)
    up = m.bone("beakU", (0, 0.9, 0.23), head)
    beak.tube(up, [(0, 0.9, 0.21), (0, 0.885, 0.29), (0, 0.82, 0.335)], [0.042, 0.036, 0.014], [clay("#fff0e4"), gloss("#3a2a34")], 8)
    m.pose("a", legR=dict(r=(-4, 0, 0)))
    m.pose("b", wingL=(0, 0, 92), wingR=(0, 0, -92), neck=(-10, 0, 0), beakU=(-14, 0, 0), legR=(-46, 0, 0))
    return Build(m, c, (0, 0.92, 0.15)).face((0.0, 0.02, 0.022, 1.2, 66), (0.0, -0.03, 0.02, 56), None, ("blank", "blank"))


@toy
def bluebird() -> Model:
    blue, pale, deep = fur("#4aa3ec"), fur("#fff0dc"), fur("#2f7ed0")
    b = bird("bluebird", blue, pale, wing=deep, tail=deep, beak=gloss("#ffa838"), feet=clay("#f0903a"), body=(0.215, 0.2, 0.23), body_at=(0, 0.31, 0), head=(0.2, 0.19, 0.19), head_at=(0, 0.62, 0.08), wing_size=(0.13, 0.24), yaw=38)
    for i in range(3):
        b.c.limb("head", (0, 0.79, 0.07 - i * 0.03), (0, 0.9 - i * 0.02, -0.01 - i * 0.05), 0.026, 0.01, deep, k=0.015)
    squawk(b.m, 92)
    b.m.traits["flutters"] = 7
    return b.face((0.085, 0.025, 0.035, 1.2, 14), (0.135, -0.035, 0.035, 28), None, ("blank", "blank"))
