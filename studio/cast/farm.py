"""Farm animals, and the sun they are trying to wake."""
from kinds import *  # noqa: F403
from workshop import toy

PINK = clay("#ffab9f")


@toy
def cow() -> Model:
    white, brown = fur("#fff3e0"), fur("#a8552e")
    b = quad("cow", white, body=(0.235, 0.22, 0.29), leg=(0.13, 0.155, 0.08), foot=clay("#5a3a34"))
    m, c = b.m, b.c
    c.ball("head", (0, 0.61, 0.385), (0.165, 0.115, 0.115), PINK, k=0.03)
    add_ears(b, "head", "side", brown, PINK, (0.19, 0.76, 0.2), (0.1, 0.05))
    for s, _ in LR:
        c.limb("head", (s * 0.09, 0.85, 0.2), (s * 0.12, 0.93, 0.2), 0.034, 0.014, clay("#f3dfb8"), k=0.012)
        m.solid("head", clay("#d0726a"), sphere((0.02, 0.026, 0.012), 10).moved((s * 0.062, 0.65, 0.49), (0, s * 18, 0)))
    c.ball("torso", (0, 0.2, -0.08), (0.08, 0.05, 0.07), PINK, k=0.03)
    tail = add_tail(b, [(0, 0.48, -0.27), (0, 0.42, -0.36), (0, 0.28, -0.38)], [0.026, 0.02], white)
    c.ball(tail[1], (0, 0.25, -0.38), (0.04, 0.06, 0.04), brown, k=0.02)
    c.spot((0.12, 0.78, 0.3), (0.115, 0.13, 0.2), brown, on="head")
    c.spot((-0.2, 0.5, -0.06), (0.15, 0.12, 0.13), brown, on="torso")
    c.spot((0.2, 0.45, -0.14), (0.14, 0.13, 0.12), brown, on="torso")
    c.spot((0.18, 0.36, 0.16), (0.09, 0.09, 0.09), brown, on=("torso", "legFL"))
    m.pose("b", head=(-16, 0, 6), earL=(0, 0, 14), earR=(0, 0, -14), tail1=(0, 0, 24))
    return b.face((0.098, 0.05, 0.036, 1.25, 8), (0.13, -0.045, 0.036, 22), (-0.115, 0.066), ("smile", "happy"))


@toy
def pig() -> Model:
    skin, dark = clay("#f79aa0"), clay("#e87884")
    b = quad("pig", skin, body=(0.25, 0.225, 0.28), high=0.36, leg=(0.13, 0.15, 0.078), head_at=(0, 0.62, 0.22), head=(0.235, 0.205, 0.19), foot=clay("#b8606a"))
    m, c = b.m, b.c
    c.disc("head", (0, 0.585, 0.42), 0.095, 0.05, 0.03, dark, rot=(90, 0, 0), k=0.02)
    for s, _ in LR:
        m.solid("head", clay("#a8485a"), sphere((0.018, 0.028, 0.01), 10).moved((s * 0.036, 0.587, 0.468)))
    add_ears(b, "head", "pointed", skin, dark, (0.145, 0.78, 0.2), (0.075, 0.13), tilt=-34)
    tail = add_tail(b, [(0, 0.42, -0.27), (0.04, 0.47, -0.32), (0.0, 0.5, -0.33), (-0.03, 0.46, -0.34), (0.01, 0.43, -0.37)], [0.024, 0.014], dark)
    del tail
    m.pose("b", head=(-12, 0, -7), earL=(0, 0, -16), earR=(0, 0, 16), body=dict(t=(0, 0.02, 0)))
    return b.face((0.1, 0.045, 0.037, 1.2, 8), (0.16, -0.03, 0.042, 20), (-0.135, 0.07), ("smile", "happy"))


def _fleece(c: Clay, bone: str, mat: Mat, spots: Sequence[Vec], r: float) -> None:
    for i, at in enumerate(spots):
        c.ball(bone, at, r * (0.92 + 0.16 * ((i * 7) % 5) / 4), mat, k=0.02)


def _sheep(name: str, wool: Mat, face: Mat, small: bool = False) -> Build:
    b = quad(name, face, body=(0.15, 0.14, 0.2), high=0.37, leg=(0.11, 0.13, 0.055), head_at=(0, 0.64, 0.24), head=(0.165, 0.17, 0.155), foot=clay("#6a4c48"))
    c = b.c
    spots = []
    for i in range(34):  # Curls spread evenly over the body.
        y = 1 - (i + 0.5) * 2 / 34
        a = i * 2.39996
        q = math.sqrt(1 - y * y)
        spots.append((math.cos(a) * q * 0.2, 0.4 + y * 0.165, math.sin(a) * q * 0.25 - 0.01))
    _fleece(c, "torso", wool, spots, 0.075)
    c.ball("torso", (0, 0.4, 0), (0.22, 0.19, 0.26), wool)
    crown = [(math.sin(a) * 0.12, 0.8 + 0.02 * math.cos(a * 3), 0.2 + math.cos(a) * 0.09) for a in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
    _fleece(c, "head", wool, [*crown, (0, 0.85, 0.19), (0.05, 0.84, 0.25), (-0.06, 0.84, 0.24)], 0.066 if not small else 0.075)
    add_ears(b, "head", "side", face, PINK, (0.14, 0.7, 0.2), (0.095, 0.042))
    for s, t in LR:
        b.m.pose("a", **{f"ear{t}": (0, 0, s * -22)})
    tail = b.m.bone("tail1", (0, 0.42, -0.25), "body")
    c.ball(tail, (0, 0.42, -0.31), (0.055, 0.06, 0.06), wool, k=0.03)
    return b


@toy
def sheep() -> Model:
    b = _sheep("sheep", fur("#fdf2dc"), clay("#f7d9bf"))
    nose(b, (0, 0.635, 0.3), (0.024, 0.017, 0.012), clay("#d98880"))
    b.m.pose("b", head=(-15, 0, 5), earL=(0, 0, 6), earR=(0, 0, -6), tail1=(0, 0, 20))
    return b.face((0.078, 0.025, 0.033, 1.25, 8), (0.112, -0.05, 0.034, 20), (-0.066, 0.052), ("smile", "happy"))


@toy
def lamb() -> Model:
    b = _sheep("lamb", fur("#fffaf0"), clay("#fbe3d2"), small=True)
    nose(b, (0, 0.635, 0.3), (0.024, 0.017, 0.012), clay("#e59a94"))
    b.m.pose("b", body=dict(r=(-16, 0, 0), t=(0, 0.06, 0)), legFL=(-46, 0, 0), legFR=(-30, 0, 0), legBL=(20, 0, 0), legBR=(20, 0, 0), head=(4, 0, 8))
    return b.face((0.08, 0.02, 0.038, 1.2, 8), (0.112, -0.055, 0.036, 20), (-0.07, 0.05), ("smile", "happy"))


@toy
def horse() -> Model:
    coat, mane, light = fur("#b0602f"), fur("#4b2a22"), clay("#f0d2ac")
    b = quad("horse", coat, body=(0.165, 0.155, 0.245), high=0.46, leg=(0.095, 0.15, 0.058), head_at=(0, 0.8, 0.27), head=(0.13, 0.13, 0.14), neck=(0.115, 0.09), foot=clay("#4b2a22"), yaw=36)
    m, c = b.m, b.c
    c.ball("head", (0, 0.735, 0.385), (0.1, 0.085, 0.09), light, k=0.05)
    c.spot((0, 0.86, 0.42), (0.035, 0.09, 0.09), light, on="head")
    add_ears(b, "head", "pointed", coat, PINK, (0.07, 0.9, 0.23), (0.036, 0.1), tilt=-8)
    for s, _ in LR:
        m.solid("head", clay("#8a5a44"), sphere((0.013, 0.019, 0.01), 8).moved((s * 0.042, 0.745, 0.468), (0, s * 20, 0)))
    for i in range(7):  # The mane runs from the forelock down the back of the neck.
        t = i / 6
        c.ball("head", (0.0, 0.95 - t * 0.36, 0.27 - 0.3 * t**0.8 + (0.06 if i == 0 else 0)), (0.05, 0.072, 0.065), mane, k=0.025)
    c.ball("head", (0.02, 0.91, 0.36), (0.045, 0.055, 0.045), mane, k=0.02)
    add_tail(b, [(0, 0.53, -0.23), (0, 0.5, -0.35), (0, 0.32, -0.4), (0, 0.2, -0.38)], [0.04, 0.06, 0.055, 0.02], mane)
    for s in ("FL", "FR", "BL", "BR"):
        c.patch(lambda p: p[:, 1] - 0.16, light, on=f"leg{s}")
        c.patch(lambda p: p[:, 1] - 0.072, clay("#4b2a22"), on=f"leg{s}")
    m.pose("b", head=(-26, 0, 0), tail1=(-26, 0, 14), legFL=(-24, 0, 0), body=dict(r=(-4, 0, 0)))
    return b.face((0.088, 0.022, 0.031, 1.3, 26), (0.1, -0.05, 0.03, 34), (-0.098, 0.045), ("smile", "happy"))


@toy
def dog() -> Model:
    brown, white = fur("#b5703f"), fur("#fff4e2")
    b = sitter("dog", brown, white, paw=white, muzzle=(0.115, 0.082, 0.085), muzzle_mat=white)
    m, c = b.m, b.c
    c.spot((0, 0.83, 0.2), (0.045, 0.16, 0.2), white, on="head")
    for i, (x, y) in enumerate(((0, 0.45), (-0.05, 0.4), (0.05, 0.4), (0, 0.34))):
        c.ball("torso", (x, y, 0.14), (0.055, 0.065, 0.04), white, k=0.02)
    add_ears(b, "head", "floppy", fur("#8a4e2c"), None, (0.19, 0.81, 0.06), (0.12, 0.2))
    add_tail(b, [(0, 0.12, -0.18), (0.04, 0.16, -0.31), (0.07, 0.28, -0.36)], [0.05, 0.05, 0.03], [brown, brown, white])
    nose(b, (0, 0.655, 0.2), (0.036, 0.027, 0.022))
    m.pose("b", head=(-12, 0, 9), armR=(-20, 0, -122), earL=(0, 0, 26), earR=(0, 0, -26), tail1=(0, 0, 40))
    return b.face((0.092, 0.03, 0.037, 1.2, 6), (0.155, -0.055, 0.04, 20), (-0.105, 0.05), ("smile", "happy"))


@toy
def cat() -> Model:
    coat, cream, dark = fur("#f0a04c"), fur("#fff3e0"), fur("#cf6f26")
    b = sitter("cat", coat, cream, paw=cream, muzzle=(0.085, 0.055, 0.055))
    m, c = b.m, b.c
    add_ears(b, "head", "pointed", coat, PINK, (0.135, 0.82, 0.04), (0.08, 0.14))
    for x, w in ((0, 0.018), (-0.06, 0.014), (0.06, 0.014)):
        c.spot((x, 0.86, 0.16), (w, 0.075, 0.2), dark, on="head")
    for s, _ in LR:
        for y in (0.68, 0.62):
            c.spot((s * 0.235, y, 0.08), (0.075, 0.012, 0.11), dark, on="head")
        for y in (0.4, 0.32, 0.24):
            c.spot((s * 0.21, y, -0.04), (0.1, 0.016, 0.16), dark, on=("torso", "legL", "legR"))
    add_tail(b, [(0.0, 0.08, -0.16), (0.16, 0.08, -0.26), (0.3, 0.12, -0.14), (0.31, 0.2, -0.05)], [0.042, 0.046, 0.044, 0.036], [coat, dark, coat, dark, coat, dark, coat, cream])
    nose(b, (0, 0.64, 0.2), (0.021, 0.015, 0.012), clay("#e07a7e"))
    whiskers(b, (0.07, 0.62, 0.2), 0.14, Mat("#fffaf0", rough=0.4))
    m.pose("b", head=(-14, 0, -8), tail1=(0, -34, 30), tail2=(0, 0, 40), earL=(0, 0, -8), earR=(0, 0, 8))
    return b.face((0.09, 0.018, 0.039, 1.25, 6), (0.152, -0.055, 0.038, 18), (-0.075, 0.045), ("smile", "happy"))


@toy
def hen() -> Model:
    coat, wing, red = fur("#c06a38"), fur("#8f4425"), clay("#e23b34")
    b = bird("hen", coat, fur("#e8a56a"), wing=wing, beak=gloss("#ffb52e"), feet=clay("#f5a02a"), tail=wing, head=(0.165, 0.17, 0.16), head_at=(0, 0.7, 0.09), body=(0.25, 0.24, 0.26))
    m, c = b.m, b.c
    for i, (z, r) in enumerate(((0.14, 0.042), (0.08, 0.052), (0.02, 0.042))):
        c.ball("head", (0, 0.875 + (0.012 if i == 1 else 0), z), (0.026, r, r * 0.9), red, k=0.012)
    for s in (-1, 1):
        c.ball("head", (s * 0.022, 0.592, 0.225), (0.024, 0.042, 0.02), red, k=0.01)
    for i in range(3):
        c.ball("tail1", (0, 0.46 + i * 0.05, -0.31 - i * 0.015), (0.055, 0.045, 0.1), wing if i % 2 else coat, (38 + i * 12, 0, 0), k=0.02)
    squawk(m)
    return b.face((0.085, 0.03, 0.033, 1.2, 18), (0.11, -0.035, 0.034, 30), None, ("blank", "blank"))


@toy
def rooster() -> Model:
    cream, orange, red = fur("#fbe3b8"), fur("#e2622a"), clay("#e02c2c")
    green, blue = fur("#2f7f4f"), fur("#20607a")
    b = bird("rooster", orange, fur("#f39a3e"), wing=fur("#b93a24"), beak=gloss("#ffb52e"), feet=clay("#f5a02a"), head=(0.13, 0.135, 0.13), head_at=(0, 0.76, 0.12), body=(0.2, 0.2, 0.225), body_at=(0, 0.35, 0), wing_size=(0.13, 0.25))
    m, c = b.m, b.c
    c.limb("head", (0, 0.5, 0.08), (0, 0.74, 0.11), 0.15, 0.1, cream, k=0.05)
    c.ball("head", (0, 0.762, 0.121), (0.134, 0.139, 0.134), cream)
    for z, y, r in ((0.19, 0.895, 0.038), (0.13, 0.925, 0.05), (0.06, 0.915, 0.05), (0.0, 0.875, 0.042)):
        c.ball("head", (0, y, z), (0.024, r, r * 0.8), red, k=0.01)
    for s in (-1, 1):
        c.ball("head", (s * 0.022, 0.65, 0.235), (0.023, 0.05, 0.02), red, k=0.01)
    t1 = m.bone("tail1", (0, 0.42, -0.16), "body")
    for i, mat in enumerate((red, green, orange, blue, green, red)):  # A fountain of feathers.
        x = (i - 2.5) * 0.034
        high = 0.78 - abs(i - 2.5) * 0.035
        c.tube(t1, [(x * 0.3, 0.42, -0.15), (x, high - 0.06, -0.27), (x * 1.6, high - 0.05, -0.39), (x * 2, 0.5, -0.46)], [0.034, 0.04, 0.034, 0.014], mat, 10, k=0.008)
    squawk(m, 60, -30)
    return b.face((0.072, 0.024, 0.029, 1.2, 20), (0.09, -0.03, 0.028, 32), None, ("blank", "blank"))


@toy
def chick() -> Model:
    down = fur("#ffd447")
    b = bird("chick", down, None, wing=fur("#ffc42a"), beak=gloss("#ff9a2e"), feet=clay("#ff9a2e"), body=(0.25, 0.23, 0.235), body_at=(0, 0.3, 0), head=(0.25, 0.235, 0.23), head_at=(0, 0.66, 0.04), wing_size=(0.1, 0.2), k=0.09)
    c = b.c
    for x, r in ((0, 0), (0.035, 24), (-0.035, -24)):
        c.limb("head", (x * 0.4, 0.87, 0.03), (x * 1.6, 0.97, 0.0), 0.024, 0.012, down, k=0.02)
    squawk(b.m, 86)
    return b.face((0.1, 0.03, 0.04, 1.2, 10), (0.165, -0.045, 0.045, 24), None, ("blank", "blank"))


def _duck(name: str, coat: Mat, wing: Mat) -> Build:
    b = bird(name, coat, None, wing=wing, beak=gloss("#ff9c33"), beak_size=(0.085, 0.034, 0.105), feet=clay("#ff8f2a"), tail=coat, body=(0.235, 0.215, 0.255), body_at=(0, 0.3, -0.02), head=(0.185, 0.18, 0.18), head_at=(0, 0.72, 0.08), neck=0.1, wing_size=(0.14, 0.24))
    return b


@toy
def duck() -> Model:
    b = _duck("duck", fur("#fffaf0"), fur("#f1e6d4"))
    b.c.limb("head", (0, 0.88, 0.06), (0.03, 0.95, 0.03), 0.022, 0.01, fur("#fffaf0"), k=0.02)
    squawk(b.m, 82)
    return b.face((0.085, 0.045, 0.036, 1.25, 12), (0.13, -0.015, 0.036, 28), None, ("blank", "blank"))


@toy
def puddle_duck() -> Model:
    b = _duck("puddle-duck", fur("#ffd447"), fur("#ffc42a"))
    m, c = b.m, b.c
    red = shiny("#e2342c")
    hat = m.clay(k=0.03, detail=56, tris=1300, joint=0.01)
    hat.ball("head", (0, 0.775, 0.06), (0.195, 0.17, 0.19), red)
    hat.disc("head", (0, 0.785, 0.075), 0.245, 0.016, 0.014, red, rot=(6, 0, 0), k=0.03)
    hat.cut(lambda p: p[:, 1] - 0.762 - (p[:, 2] - 0.06) * 0.1, 0.006)
    m.solid("root", WATER, cylinder(0.36, 0.012, 0.012, 32).moved((0, 0.012, 0.02), None, (1, 1, 0.8)))
    splash = m.bone("splash", (0, 0.02, 0))
    drops(m, splash, [(math.sin(a) * 0.4, 0.13 + 0.09 * (i % 3), math.cos(a) * 0.3) for i, a in enumerate(np.linspace(0, 6.28, 11, endpoint=False))], 0.032, WATER)
    m.only("b", splash)
    squawk(m, 84)
    m.pose("b", legL=(-34, 0, 0), body=dict(t=(0, 0.05, 0)))
    return b.face((0.085, 0.0, 0.034, 1.2, 12), (0.13, -0.05, 0.036, 28), None, ("blank", "blank"))


def _sunny(name: str, rays: str = "#ff9d2e", cap: bool = False) -> tuple[Model, Clay]:
    m = Model(name, yaw=0)
    body = m.bone("body", (0, 0.5, 0))
    m.bone("head", (0, 0.5, 0), body)
    c = m.clay(k=0.045, detail=96)
    gold, orange = Mat("#ffc83a", rough=0.55, glow=0.3, fuzz=0.5), Mat(rays, rough=0.55, glow=0.28, fuzz=0.5)
    c.ball("head", (0, 0.5, 0), (0.31, 0.3, 0.2), gold)
    ray = m.bone("spinrays", (0, 0.5, -0.03), body)
    for i in range(14):
        a = i * 2 * math.pi / 14
        far = 0.5 if i % 2 == 0 else 0.44
        c.limb(ray, (math.sin(a) * 0.27, 0.5 + math.cos(a) * 0.27, -0.05), (math.sin(a) * far, 0.5 + math.cos(a) * far, -0.05), 0.07, 0.016, orange, k=0.02)
    m.traits["spinrays"] = "z"
    if cap:
        blue, white = fur("#4a90d9"), fur("#fff8ea")
        hat = m.clay(k=0.02, detail=72, tris=1900, joint=0.03)
        t1 = m.bone("tail1", (0.08, 0.84, 0.0), "head")
        t2 = m.bone("tail2", (0.24, 0.86, 0.02), t1)
        hat.tube(["head", t1, t2], [(-0.06, 0.74, 0.02), (0.02, 0.88, 0.01), (0.18, 0.93, 0.03), (0.33, 0.8, 0.06), (0.37, 0.68, 0.08)], [0.2, 0.135, 0.085, 0.05, 0.03], [blue, white] * 5, 20)
        hat.ring("head", (-0.075, 0.72, 0.02), 0.175, 0.04, white, rot=(6, 0, 16), k=0.01)
        hat.ball(t2, (0.375, 0.64, 0.085), 0.055, white, k=0.01)
        m.traits["wags"] = 0.35
    m.traits["floats"] = 1
    return m, c


@toy
def sun_sleepy() -> Model:
    m, c = _sunny("sun-sleepy", cap=True)
    zed = m.bone("zed", (0.42, 0.95, 0.05), "body")
    for x, y, r in ((0.36, 0.92, 0.035), (0.47, 1.02, 0.05)):
        path = [(-1, 1, 0), (1, 1, 0), (-1, -1, 0), (1, -1, 0)]
        m.solid(zed, Mat("#ffffff", rough=0.4, glow=0.3), rod([(x + a * r, y + b * r, 0.05) for a, b, _ in path], r * 0.26, 7, 3, smooth=False))
    m.only("b", zed)
    m.pose("b", head=(0, 0, -7), body=dict(s=(1.03, 1.05, 1.03)))
    return Build(m, c, (0, 0.5, 0)).face((0.115, 0.0, 0.05, 1.1), (0.195, -0.085, 0.052, 10), (-0.1, 0.075), ("sleep", "snore"))


@toy
def sun_peek() -> Model:
    m, c = _sunny("sun-peek", cap=True)
    m.pose("b", head=(-10, 0, 8), body=dict(s=(1.05, 1.08, 1.05)))
    return Build(m, c, (0, 0.5, 0)).face((0.115, 0.01, 0.045, 1.2), (0.195, -0.08, 0.052, 10), (-0.09, 0.09), ("peek", "yawn"))


@toy
def sun_awake() -> Model:
    m, c = _sunny("sun-awake")
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.27, 0.42, 0.06), "body")
        arm = m.clay(k=0.02, detail=36, tris=420, joint=0.01)
        arm.limb(a, (s * 0.26, 0.42, 0.06), (s * 0.4, 0.3, 0.12), 0.036, 0.04, Mat("#ffb52e", rough=0.55, glow=0.25))
        arm.ball(a, (s * 0.42, 0.285, 0.13), 0.052, Mat("#ffb52e", rough=0.55, glow=0.25))
    cheer(m, lift=96)
    m.pose("b", body=dict(s=(1.05, 1.05, 1.05)))
    return Build(m, c, (0, 0.5, 0)).face((0.11, 0.04, 0.047, 1.25), (0.2, -0.05, 0.055, 10), (-0.075, 0.105), ("happy", "laugh"))
