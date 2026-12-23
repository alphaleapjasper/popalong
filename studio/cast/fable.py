"""Heroes of the old stories. Many are the same animal in different moods, so each is made by one helper."""
from kinds import *  # noqa: F403
from workshop import toy

PINK = clay("#ffab9f")
CREAM = fur("#fff1dc")
RED = fur("#e23b34")


def _scarf(m: Model, y: float, r: float, mat: Mat, z: float = 0.0, side: int = 1, flying: bool = False) -> None:
    c = m.clay(k=0.02, detail=60, tris=1300, joint=0.02)
    c.ring("body", (0, y, z), r, 0.042, mat, rot=(6, 0, 0))
    t = m.bone("tail2" if "tail2" not in m.bones else "scarf", (side * r * 0.6, y, z + r * 0.7), "body")
    if flying:
        c.tube(t, [(-side * r * 0.4, y, z - r * 0.8), (-side * r * 1.6, y + 0.05, z - r * 1.6), (-side * r * 2.8, y + 0.0, z - r * 1.9)], [0.034, 0.05, 0.05], mat, 10)
    else:
        c.box(t, (side * r * 0.62, y - 0.1, z + r * 0.86), (0.045, 0.1, 0.02), 0.018, mat, rot=(-8, 0, side * 6))


# --- the hare and the tortoise -------------------------------------------------------------------


def _hare(name: str, flying: bool = False) -> Build:
    coat = fur("#b98258")
    b = stander(name, coat, CREAM, head=(0.185, 0.17, 0.165), head_y=0.66, body=(0.13, 0.19, 0.115), muzzle=(0.075, 0.055, 0.06), muzzle_mat=CREAM, muzzle_at=(0, -0.05, 0.145), limb=0.044)
    add_ears(b, "head", "long", coat, PINK, (0.075, 0.79, 0.0), (0.05, 0.3), tilt=-8)
    nose(b, (0, 0.632, 0.18), (0.021, 0.015, 0.012), clay("#8a4a44"))
    tail = b.m.bone("tail1", (0, 0.22, -0.11), "body")
    b.c.ball(tail, (0, 0.23, -0.14), 0.06, CREAM, k=0.02)
    _scarf(b.m, 0.5, 0.115, RED, flying=flying)
    return b


HARE = dict(eyes=(0.078, 0.02, 0.034, 1.3, 8), cheeks=(0.13, -0.045, 0.034, 22), mouth=(-0.08, 0.044))


@toy
def hare_ready() -> Model:
    b = _hare("hare-ready")
    b.m.pose("a", armL=(0, 0, -34), armR=(0, 0, 34))
    b.m.pose("b", armL=(0, 0, 88), armR=(0, 0, -88), legL=(-34, 0, 0), legR=(24, 0, 0), head=(-10, 0, 6))
    return b.face(HARE["eyes"], HARE["cheeks"], HARE["mouth"], ("smile", "happy"))


@toy
def hare_run() -> Model:
    b = _hare("hare-run", flying=True)
    m = b.m
    m.yaw = 62
    m.pose("a", body=(26, 0, 0), head=(-20, 0, 0), legL=(-52, 0, 0), legR=(46, 0, 0), armL=(52, 0, 20), armR=(-62, 0, -12), earL=(-34, 0, 0), earR=(-34, 0, 0))
    m.pose("b", body=dict(r=(48, 0, 0), t=(0, 0.06, 0)), head=(-40, 0, 0), legL=(48, 0, 0), legR=(66, 0, 0), armL=(-108, 0, 0), armR=(-96, 0, 0), earL=(-52, 0, 0), earR=(-52, 0, 0))
    m.traits["runs"] = 1
    return b.face(HARE["eyes"], HARE["cheeks"], HARE["mouth"], ("smile", "happy"))


@toy
def hare_nap() -> Model:
    b = _hare("hare-nap")
    m = b.m
    m.yaw = 0
    nap = dict(armL=(0, 0, 88), armR=(0, 0, -8), legL=(-10, 0, 14), legR=(-26, 0, -4), earL=(0, 0, -30), earR=(-20, 0, 8))
    for which, turn_ in (("a", 0), ("b", -7)):
        # Flat on his back in the grass, head to the left, one ankle over the other.
        m.pose(which, body=dict(r=(-16, 0, 72), t=(0.16, -0.02, 0.0)), head=(6, 0, 10 + turn_), **nap)
    m.pose("b", torso=dict(s=(1.08, 1.0, 1.16)))
    grass = m.clay(k=0.004, detail=96, tris=2400, joint=0.01)
    for i in range(30):
        a = i * 2.39996
        x, z = math.sin(a) * 0.52, math.cos(a) * 0.17 + 0.02
        grass.limb("root", (x, 0, z), (x + math.sin(i * 1.7) * 0.05, 0.1 + 0.05 * (i % 3), z + 0.02), 0.018, 0.004, clay("#5fae3e" if i % 2 else "#7cc850"), k=0.004)
    return b.face(HARE["eyes"], HARE["cheeks"], HARE["mouth"], ("calm", "snore"))


@toy
def hare_late() -> Model:
    b = _hare("hare-late")
    m = b.m
    m.pose("a", body=(14, 0, 0), head=(10, 0, -6), armL=(-20, 0, 6), armR=(-20, 0, -6), earL=(24, 0, -44), earR=(16, 0, 34))
    m.pose("b", armL=(-74, 0, -40), armR=(-74, 0, 40), head=(-6, 0, 4))
    sweat = m.bone("sweat", (0.2, 0.8, 0.1), "head")
    drops(m, sweat, [(0.23, 0.78, 0.08), (0.27, 0.68, 0.06)], 0.022, WATER)
    m.only("a", sweat)
    return b.face(HARE["eyes"], HARE["cheeks"], HARE["mouth"], ("worried", "happy"))


def _tortoise(name: str, upright: bool) -> Build:
    skin, shell, plate, rim, cap = clay("#8fbf5a"), clay("#5f7a3c"), clay("#86a552"), clay("#dcc58a"), clay("#3f86d8")
    if upright:
        b = stander(name, skin, clay("#e9dcae"), head=(0.19, 0.175, 0.17), head_y=0.68, body=(0.165, 0.19, 0.13), muzzle=None, limb=0.05)
        m, c = b.m, b.c
        back = m.clay(k=0.02, detail=84, tris=3000, joint=0.01)
        back.ball("body", (0, 0.33, -0.1), (0.235, 0.255, 0.17), shell)
        back.ball("body", (0, 0.33, -0.065), (0.25, 0.265, 0.06), rim, k=0.01)
        back.cut(lambda p: -0.02 - p[:, 2], 0.01)
        for x, y in ((0, 0.33), (0.11, 0.42), (-0.11, 0.42), (0.12, 0.24), (-0.12, 0.24), (0, 0.5), (0, 0.16)):
            z = -0.1 - 0.17 * math.sqrt(max(0, 1 - (x / 0.235) ** 2 - ((y - 0.33) / 0.255) ** 2))
            back.ball("body", (x, y, z + 0.02), (0.062, 0.066, 0.04), plate, k=0.006)
        top = 0.68
        middle = (0, 0.68, 0.03)
    else:
        b = quad(name, skin, body=(0.19, 0.1, 0.24), high=0.2, leg=(0.17, 0.17, 0.07), head_at=(0, 0.52, 0.36), head=(0.165, 0.155, 0.155), neck=(0.085, 0.08), yaw=52)
        m, c = b.m, b.c
        dome = m.clay(k=0.012, detail=88, tris=3400, joint=0.01)
        dome.ball("torso", (0, 0.24, -0.03), (0.275, 0.27, 0.32), shell)
        dome.cut(lambda p: p[:, 1] - 0.165, 0.01)
        dome.ball("torso", (0, 0.21, -0.03), (0.295, 0.045, 0.34), rim, k=0.01)
        for i in range(12):
            if i == 0:
                at = (0, 0.5, -0.03)
            else:
                ring_ = (5, 0.165, 0.2, 0.435) if i < 6 else (6, 0.245, 0.29, 0.32)
                a = (i - (1 if i < 6 else 6)) * 2 * math.pi / ring_[0] + (0 if i < 6 else 0.5)
                at = (math.sin(a) * ring_[1], ring_[3], -0.03 + math.cos(a) * ring_[2])
            dome.ball("torso", vec(at) * vec((0.93, 0.965, 0.95)), (0.068, 0.05, 0.072), plate, k=0.006)
        tail = m.bone("tail1", (0, 0.18, -0.32), "body")
        c.limb(tail, (0, 0.18, -0.28), (0, 0.13, -0.42), 0.045, 0.012, skin, k=0.03)
        middle = (0, 0.52, 0.36)
        top = 0.52
    hat = m.clay(k=0.02, detail=56, tris=1300, joint=0.01)
    x, _, z = middle
    r = 0.19 if upright else 0.165
    hat.ball("head", (x, top + r * 0.42, z - 0.01), (r * 1.04, r * 0.72, r * 1.04), cap)
    hat.disc("head", (x, top + r * 0.5, z + r * 0.78), r * 0.78, 0.014, 0.012, cap, rot=(10, 0, 0), k=0.02)
    hat.cut(lambda p: p[:, 1] - (top + r * 0.42) + (p[:, 2] - z) * 0.05, 0.004)
    hat.ball("head", (x, top + r * 1.14, z - 0.01), 0.02, clay("#fff6df"), k=0.004)
    return Build(m, c, middle)


@toy
def tortoise_ready() -> Model:
    b = _tortoise("tortoise-ready", False)
    b.m.yaw = 36
    b.m.pose("b", head=(-10, 0, 8), legFL=dict(r=(-100, 24, 0), t=(0, 0.04, 0.04)))
    return b.face((0.075, -0.015, 0.034, 1.2, 14), (0.115, -0.065, 0.032, 28), (-0.075, 0.055), ("smile", "happy"))


@toy
def tortoise_walk() -> Model:
    b = _tortoise("tortoise-walk", False)
    m = b.m
    m.pose("a", legFL=(-20, 0, 0), legBR=(-18, 0, 0), legFR=(16, 0, 0), legBL=(16, 0, 0))
    m.pose("b", legFL=(20, 0, 0), legBR=(20, 0, 0), legFR=(-24, 0, 0), legBL=(-22, 0, 0), head=dict(t=(0, 0.0, 0.05), r=(6, 0, 0)))
    sweat = m.bone("sweat", (0, 0.7, 0.3), "head")
    drops(m, sweat, [(0.2, 0.64, 0.3), (0.24, 0.56, 0.26)], 0.02, WATER)
    m.only("b", sweat)
    m.traits["walks"] = 1
    return b.face((0.075, -0.015, 0.034, 1.2, 14), (0.115, -0.065, 0.032, 28), (-0.075, 0.055), ("smile", "smile"))


def _cup(m: Model, bone: str, at: Vec, size: float) -> None:
    profile = [(0, 0), (0.34, 0), (0.34, 0.1), (0.12, 0.16), (0.09, 0.42), (0.3, 0.56), (0.4, 0.8), (0.43, 1.05), (0.37, 1.05), (0.32, 0.8), (0, 0.66)]
    m.solid(bone, GOLD, lathe([(x * size, y * size) for x, y in profile], 24, 46).moved(at))
    for s in (-1, 1):
        m.solid(bone, GOLD, rod([vec(at) + vec((s * x * size, y * size, 0)) for x, y in ((0.38, 0.92), (0.64, 0.86), (0.6, 0.62), (0.34, 0.62))], size * 0.055, 8, 12))


@toy
def tortoise_win() -> Model:
    b = _tortoise("tortoise-win", True)
    m = b.m
    cup = m.bone("cup", (0.255, 0.27, 0.06), "armL")
    _cup(m, cup, (0.27, 0.24, 0.1), 0.2)
    m.pose("a", armL=(-26, 0, -14))
    m.pose("b", armL=(0, 0, 88), cup=(0, 0, -88), armR=(0, 0, -88), head=(-10, 0, 6), legR=(-22, 0, 0))
    m.traits["glints"] = 1
    return b.face((0.088, -0.005, 0.038, 1.2, 8), (0.15, -0.055, 0.038, 20), (-0.06, 0.07), ("smile", "happy"))


@toy
def robin_flag() -> Model:
    back, red, white = fur("#7d6a64"), fur("#ea5a34"), fur("#fff6ea")
    b = bird("robin-flag", back, None, wing=fur("#6a5852"), tail=fur("#6a5852"), beak=gloss("#e8a03a"), beak_size=(0.034, 0.028, 0.06), feet=clay("#c98a4a"), body=(0.23, 0.215, 0.215), body_at=(0, 0.32, 0), head=(0.2, 0.185, 0.185), head_at=(0, 0.63, 0.05), wing_size=(0.11, 0.24))
    m, c = b.m, b.c
    c.spot((0, 0.24, 0.17), (0.17, 0.14, 0.14), white, on="torso")
    c.spot((0, 0.46, 0.18), (0.2, 0.18, 0.15), red, on=("torso", "head"))
    c.spot((0, 0.6, 0.19), (0.165, 0.1, 0.13), red, on="head")
    flag = m.bone("flag", (-0.25, 0.32, 0.05), "wingR")
    m.solid(flag, clay("#c98f52"), rod([(-0.3, 0.12, 0.1), (-0.3, 0.74, 0.1)], 0.014, 8, 2))
    red2, cream = clay("#e2342c"), clay("#fff6df")
    for i in range(4):
        for j in range(3):
            m.solid(flag, red2 if (i + j) % 2 else cream, block((0.034, 0.034, 0.008), 0.004, 1).moved((-0.335 - i * 0.066, 0.7 - j * 0.066, 0.1 + 0.014 * math.sin(i * 1.4))))
    m.pose("b", wingL=(0, 0, 80), wingR=(0, 0, -88), flag=(0, 0, 88), head=(-12, 0, 0), beakU=(-16, 0, 0), beakD=(20, 0, 0))
    return b.face((0.082, 0.02, 0.033, 1.2, 12), (0.13, -0.04, 0.032, 26), None, ("blank", "blank"))


@toy
def hedgehog_cheer() -> Model:
    from forest import _hedgehog

    b = _hedgehog("hedgehog-cheer", True)
    m = b.m
    for s, t in LR:
        pom = m.clay(k=0.008, detail=54, tris=1500, joint=0.004)
        at = (s * 0.29, 0.25, 0.09)
        pom.ball(f"arm{t}", at, 0.075, fur("#ffd23f"))
        for i in range(20):
            y = 1 - (i + 0.5) / 10
            a, q = i * 2.4, math.sqrt(max(0, 1 - y * y))
            d = vec((math.cos(a) * q, y, math.sin(a) * q))
            pom.limb(f"arm{t}", at, vec(at) + d * 0.125, 0.03, 0.012, fur("#ffd23f" if i % 2 else "#ffb82e"))
    m.pose("b", armL=(0, 0, 88), armR=(0, 0, -88), head=(-8, 0, -5), legL=(0, 0, 10), legR=(0, 0, -10))
    return b.face((0.08, 0.02, 0.034, 1.25, 8), (0.13, -0.045, 0.036, 20), (-0.095, 0.042), ("smile", "happy"))


@toy
def ladybird() -> Model:
    m = Model("ladybird", yaw=30)
    body = m.bone("body", (0, 0.2, 0))
    torso = m.bone("torso", (0, 0.2, 0), body)
    head = m.bone("head", (0, 0.4, 0.24), body)
    red, black = Mat("#ec3a30", rough=0.25, fuzz=0.15), Mat("#3a2c34", rough=0.45, fuzz=0.3)
    c = m.clay(k=0.04, detail=84, tris=3400)
    c.ball(torso, (0, 0.3, -0.06), (0.28, 0.2, 0.3), black)
    c.ball(head, (0, 0.42, 0.25), (0.2, 0.19, 0.17), black, k=0.02)
    c.ball(head, (0, 0.4, 0.3), (0.155, 0.13, 0.135), clay("#ffd9b8"), k=0.02)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.06, 0.5, 0.1), body)
        shell = m.clay(k=0.01, detail=72, tris=2200, joint=0.004)
        shell.ball(w, (0, 0.33, -0.08), (0.32, 0.25, 0.34), red)
        shell.cut(lambda p, s=s: s * p[:, 0] - 0.006, 0.01)
        shell.cut(lambda p: p[:, 1] - 0.27, 0.01)
        shell.cut(lambda p: d_ball(p, (0, 0.28, -0.08), (0.28, 0.22, 0.3)), 0.005)
        shell.cut(lambda p: 0.17 - p[:, 2], 0.01)
        for x, y, z in ((0.17, 0.52, 0.04), (0.12, 0.56, -0.14), (0.26, 0.4, -0.1), (0.15, 0.46, -0.32)):
            shell.spot((s * x, y, z), 0.058, black, on=w)
        under = m.bone(f"fly{t}", (s * 0.05, 0.46, 0.0), body)
        m.solid(under, Mat("#eaf6ff", rough=0.15, glow=0.15), sphere((0.17, 0.012, 0.075), 16).moved((s * 0.2, 0.44, -0.1), (0, s * 24, 0)))
        m.only("b", under)
        m.pose("b", **{f"wing{t}": (0, s * -52, s * 26)})
        for i in range(3):
            g = m.bone(f"leg{'FMB'[i]}{t}", (s * 0.18, 0.2, 0.12 - i * 0.15), body)
            m.solid(g, black, rod([(s * 0.18, 0.2, 0.12 - i * 0.15), (s * 0.3, 0.15, 0.14 - i * 0.17), (s * 0.33, 0.01, 0.15 - i * 0.18)], 0.02, 7, 8))
        m.solid(head, black, rod([(s * 0.07, 0.58, 0.26), (s * 0.1, 0.69, 0.3), (s * 0.16, 0.73, 0.32)], [0.012, 0.01], 7, 8), sphere(0.027, 10).moved((s * 0.165, 0.735, 0.325)))
    m.traits["flutters"] = 12
    return Build(m, c, (0, 0.41, 0.28)).face((0.07, 0.025, 0.032, 1.25, 8), (0.115, -0.035, 0.03, 20), (-0.05, 0.042), ("smile", "happy"))


@toy
def mole() -> Model:
    m = Model("mole", yaw=14)
    coat, soil = fur("#6a4d48"), Mat("#8a5a3a", rough=0.95, fuzz=0.6)
    body = m.bone("body", (0, 0.1, 0))
    torso = m.bone("torso", (0, 0.1, 0), body)
    m.bone("head", (0, 0.5, 0), body)
    c = m.clay(k=0.06)
    c.limb(torso, (0, 0.05, 0), (0, 0.5, 0), 0.2, 0.19, coat)
    c.ball("head", (0, 0.6, 0.01), (0.2, 0.19, 0.18), coat)
    c.ball("head", (0, 0.56, 0.16), (0.09, 0.065, 0.1), clay("#f0b8a4"), k=0.04)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.16, 0.38, 0.06), body)
        c.limb(a, (s * 0.17, 0.38, 0.06), (s * 0.28, 0.28, 0.13), 0.05, 0.05, coat, k=0.02)
        for i in (-1, 0, 1):
            c.limb(a, (s * 0.29, 0.27, 0.14), (s * (0.33 + i * 0.02), 0.22 + i * 0.035, 0.2), 0.034, 0.014, clay("#f0b8a4"), k=0.012)
        m.solid("head", INK, ring(0.062, 0.011, 20, 8, "z").moved((s * 0.075, 0.655, 0.178), (0, s * 12, 0)))
    m.solid("head", INK, rod([(-0.02, 0.66, 0.19), (0.02, 0.66, 0.19)], 0.009, 6, 2))
    b = Build(m, c, (0, 0.6, 0.01))
    nose(b, (0, 0.575, 0.26), (0.032, 0.025, 0.02), clay("#e8647a"))
    hill = mound(m, soil, 0.42, 0.2)
    hill.ring("root", (0, 0.14, 0), 0.22, 0.055, soil, k=0.05)
    m.pose("a", body=dict(t=(0, -0.28, 0)), armL=dict(r=(0, 0, 20)), armR=dict(r=(0, 0, -20)))
    m.pose("b", armL=(0, 0, 88), armR=(0, 0, -88), head=(-8, 0, 6))
    return b.face((0.075, 0.055, 0.03, 1.15, 8), (0.14, -0.04, 0.036, 22), (-0.115, 0.05), ("smile", "happy"))


@toy
def party_balloons() -> Model:
    m = Model("party-balloons", yaw=0)
    body = m.bone("body", (0, 0.12, 0))
    m.traits["floats"] = 1
    hues = ("#ef4a42", "#ffcc33", "#46aef0", "#6fc24a", "#a765dc")
    places = ((-0.36, 0.62, 0.0), (-0.19, 0.78, 0.07), (0.0, 0.88, -0.02), (0.19, 0.78, 0.07), (0.36, 0.62, 0.0))
    plain = m.bone
    for i, (hexed, (x, y, z)) in enumerate(zip(hues, places)):
        rubber = Mat(hexed, rough=0.12, fuzz=0.15)
        b = plain(f"arm{i}", (x * 0.1, 0.1, 0), "body")
        c = m.clay(k=0.05, detail=48, tris=1300, joint=0.01)
        c.ball(b, (x, y, z), (0.118, 0.135, 0.115), rubber)
        c.limb(b, (x, y - 0.1, z), (x, y - 0.15, z), 0.05, 0.016, rubber)
        m.solid(b, Mat("#fff6df", rough=0.6), rod([(x, y - 0.15, z), (x * 0.4, 0.34, z * 0.5), (0, 0.1, 0)], 0.0055, 5, 8))
        m.bone = lambda name, at, parent="root", i=i: plain(f"{name}{i}", at, parent)  # type: ignore[method-assign,misc]
        f = Face(m, c, b, (x, y, z)).eyes(0.036, 0.015, 0.017, 1.25).cheeks(0.066, -0.022, 0.017, 10).mouth(-0.028, 0.026)
        f.look("smile", "happy")
        m.bone = plain  # type: ignore[method-assign]
        m.pose("b", **{f"arm{i}": dict(r=(0, 0, -x * 30), t=(0, 0.02 * (i % 2), 0))})
    m.solid(body, clay("#ef4a42"), sphere((0.05, 0.025, 0.02), 10).moved((-0.04, 0.1, 0.01), (0, 0, 24)), sphere((0.05, 0.025, 0.02), 10).moved((0.04, 0.1, 0.01), (0, 0, -24)), sphere(0.02, 8).moved((0, 0.1, 0.015)))
    return m


# --- the fox and the grapes ----------------------------------------------------------------------


def _vest_fox(name: str) -> Build:
    orange, dark, green = fur("#f2792b"), fur("#5a3028"), clay("#3f8f4a")
    b = stander(name, orange, None, head=(0.21, 0.18, 0.175), head_y=0.67, muzzle=(0.082, 0.06, 0.1), muzzle_mat=CREAM, muzzle_at=(0, -0.065, 0.165), hand=dark, foot=dark, shirt=green, arm=orange)
    m, c = b.m, b.c
    add_ears(b, "head", "pointed", orange, CREAM, (0.125, 0.8, 0.02), (0.08, 0.165), tip=dark, tilt=-14)
    for s, _ in LR:
        c.spot((s * 0.16, 0.6, 0.14), (0.105, 0.075, 0.13), CREAM, on="head")
    c.patch(lambda p: np.maximum(np.abs(p[:, 0]) - 0.03 - (p[:, 1] - 0.3) * 0.32, np.maximum(0.3 - p[:, 1], -p[:, 2])), CREAM, on="torso")
    c.patch(lambda p: p[:, 1] - 0.225, orange, on="torso")
    add_tail(b, [(0, 0.2, -0.1), (0.13, 0.18, -0.26), (0.28, 0.3, -0.3), (0.32, 0.5, -0.24)], [0.05, 0.09, 0.1, 0.03], [orange, orange, orange, CREAM])
    nose(b, (0, 0.625, 0.24), (0.028, 0.021, 0.019))
    for y in (0.27, 0.33):
        p, n = c.hit((0.03, y, 1), (0, 0, -1))
        m.solid("torso", GOLD, sphere((0.012, 0.012, 0.007), 8).moved(p, facing(n)))
    return b


FOX = dict(eyes=(0.09, 0.02, 0.035, 1.25, 8), cheeks=(0.15, -0.045, 0.036, 22), mouth=(-0.11, 0.046))


@toy
def fox_hungry() -> Model:
    b = _vest_fox("fox-hungry")
    b.m.pose("a", head=(-14, 0, 6), armL=(-40, 0, -58), armR=(-40, 0, 58))
    b.m.pose("b", head=(-6, 0, -6), armL=(-66, 0, -66), armR=(0, 0, -34))
    return b.face(FOX["eyes"], FOX["cheeks"], FOX["mouth"], ("smile", "happy"))


@toy
def fox_jump() -> Model:
    b = _vest_fox("fox-jump")
    b.m.pose("a", body=dict(r=(8, 0, 0), t=(0, -0.035, 0)), legL=(-24, 0, 6), legR=(-24, 0, -6), armL=(44, 0, 18), armR=(44, 0, -18), head=(-26, 0, 0))
    b.m.pose("b", body=dict(t=(0, 0.1, 0), s=(0.97, 1.05, 0.97)), armL=(0, 0, 88), armR=(0, 0, -88), legL=(28, 0, 8), legR=(8, 0, -8), head=(-18, 0, 0), tail1=(-30, 0, 0))
    return b.face(FOX["eyes"], FOX["cheeks"], FOX["mouth"], ("smile", "happy"))


@toy
def fox_fall() -> Model:
    b = _vest_fox("fox-fall")
    m = b.m
    m.pose("a", body=dict(r=(-10, 0, -12), t=(0, 0.08, 0)), armL=(0, 0, 96), armR=(0, 0, -96), legL=(-40, 0, 12), legR=(20, 0, -10), head=(-6, 0, -8))
    m.pose("b", body=dict(t=(0, -0.115, 0)), legL=(-86, 22, 0), legR=(-86, -22, 0), armL=(-24, 0, 10), armR=(0, 0, -148), head=(8, 0, 10))
    stars = m.bone("spinstars", (0, 0.93, 0.02), "head")
    for i in range(4):
        a = i * math.pi / 2
        s = m.clay(k=0.004, detail=34, tris=260, joint=0.01)
        s.slab(stars, (math.sin(a) * 0.21, 0.95, math.cos(a) * 0.18), star(5, 0.055, 0.026), 0.014, Mat("#ffd23f", rough=0.4, glow=0.35), puff=0.05)
    m.traits["spinstars"] = "y"
    m.only("b", stars)
    return b.face(FOX["eyes"], FOX["cheeks"], FOX["mouth"], ("worried", "cry"))


@toy
def fox_cross() -> Model:
    b = _vest_fox("fox-cross")
    for which in "ab":
        b.m.pose(which, armL=(-62, 0, -72), armR=(-52, 0, 72))
    b.m.pose("a", head=(6, 0, 0))
    b.m.pose("b", head=(-22, 34, 0), body=(0, 12, 0))
    return b.face(FOX["eyes"], FOX["cheeks"], FOX["mouth"], ("cross", "calm"))


@toy
def fox_happy() -> Model:
    b = _vest_fox("fox-happy")
    m = b.m
    bunch = m.bone("bunch", (0, 0.42, 0.22), "body")
    g = m.clay(k=0.006, detail=60, tris=1700, joint=0.01)
    for i in range(12):
        y = 0.47 - (i // 4) * 0.055
        a = i * 2.2
        g.ball(bunch, (math.sin(a) * (0.055 - (i // 4) * 0.014), y, 0.24 + math.cos(a) * 0.04), 0.038, Mat("#9450cc", rough=0.22, fuzz=0.2))
    g.slab(bunch, (0, 0.5, 0.24), leaf(0.09, 0.03), 0.008, clay("#5aa83c"), (0, 0, -50), puff=0.03)
    m.only("b", bunch)
    m.pose("a", armL=(0, 0, 78), armR=(0, 0, -18))
    m.pose("b", armL=(-88, 0, -34), armR=(-88, 0, 34), head=(4, 0, 6))
    return b.face(FOX["eyes"], FOX["cheeks"], FOX["mouth"], ("happy", "glad"))


@toy
def grape_bunch() -> Model:
    m = Model("grape-bunch", yaw=0)
    purple = Mat("#8f49c8", rough=0.2, fuzz=0.25)
    top = m.bone("body", (0, 0.95, 0))
    m.bone("torso", (0, 0.8, 0), top)
    c = m.clay(k=0.006, detail=104, tris=6000, joint=0.05)
    for y, n, r in ((0.7, 7, 0.17), (0.59, 8, 0.19), (0.47, 7, 0.165), (0.35, 5, 0.12), (0.23, 4, 0.08), (0.11, 1, 0.0)):
        for i in range(n):
            a = (i + 0.4 * (n % 3)) * 2 * math.pi / n
            c.ball("torso", (math.sin(a) * r, y + 0.016 * (i % 2), math.cos(a) * r * 0.9), 0.083, purple)
        c.ball("torso", (0, y, 0), max(r * 0.8, 0.04), purple)
    v = m.clay(k=0.01, detail=96, tris=2600, joint=0.01)
    v.tube(top, [(-0.3, 0.95, 0), (-0.1, 0.92, 0.02), (0.08, 0.97, 0), (0.32, 0.93, 0)], 0.026, clay("#8a5a34"), 12)
    v.limb(top, (0, 0.94, 0.01), (0, 0.78, 0), 0.02, 0.018, clay("#7fae4a"))
    for x, a, size in ((-0.16, 128, 0.23), (0.14, -120, 0.25), (0.02, -20, 0.17)):
        v.slab(top, (x, 0.93, 0.05), blob([(0, 0), (0.34, 0.12), (0.3, 0.42), (0.52, 0.62), (0.2, 0.74), (0, 1.05), (-0.2, 0.74), (-0.52, 0.62), (-0.3, 0.42), (-0.34, 0.12)], 40) * size, 0.012, clay("#5fae42"), (-10, 0, a), puff=0.03)
    m.pose("b", torso=(0, 0, 9), body=(0, 0, -5))
    return m


@toy
def bee() -> Model:
    m = Model("bee", yaw=44)
    body = m.bone("body", (0, 0.42, 0))
    m.bone("torso", (0, 0.42, 0), body)
    head = m.bone("head", (0, 0.45, 0.2), body)
    gold, dark = fur("#ffc42e"), fur("#4a3230")
    c = m.clay(k=0.05, detail=84, tris=3600)
    c.ball("torso", (0, 0.42, -0.1), (0.26, 0.245, 0.31), gold)
    c.ball(head, (0, 0.46, 0.2), (0.23, 0.215, 0.2), gold, k=0.04)
    for z in (-0.02, -0.19, -0.34):
        c.patch(lambda p, z=z: np.abs(p[:, 2] - z) - 0.038, dark, on="torso")
    c.limb("torso", (0, 0.42, -0.38), (0, 0.42, -0.49), 0.045, 0.006, dark, k=0.02)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.08, 0.63, -0.04), body)
        m.solid(w, Mat("#eaf7ff", rough=0.12, glow=0.2), sphere((0.1, 0.17, 0.016), 18).moved((s * 0.15, 0.79, -0.08), (-24, s * 20, s * -30)))
        m.solid(head, dark, rod([(s * 0.07, 0.64, 0.24), (s * 0.09, 0.75, 0.29), (s * 0.14, 0.79, 0.33)], [0.013, 0.011], 7, 8), sphere(0.029, 10).moved((s * 0.145, 0.795, 0.335)))
        for i in range(2):
            m.solid(body, dark, rod([(s * 0.1, 0.22, 0.03 - i * 0.16), (s * 0.13, 0.13, 0.05 - i * 0.16)], 0.018, 7, 3))
    m.pose("b", body=(-10, 0, 8))
    m.traits["flutters"] = 26
    return Build(m, c, (0, 0.46, 0.2)).face((0.09, 0.02, 0.038, 1.25, 12), (0.145, -0.045, 0.038, 26), (-0.065, 0.052), ("smile", "happy"))


@toy
def crow() -> Model:
    black, wing = fur("#3d3a4c"), fur("#2e2b3c")
    b = bird("crow", black, None, wing=wing, tail=wing, beak=gloss("#ffb02e"), beak_size=(0.05, 0.042, 0.13), feet=clay("#f0a23a"), body=(0.2, 0.2, 0.215), body_at=(0, 0.34, 0), head=(0.18, 0.17, 0.17), head_at=(0, 0.66, 0.08), wing_size=(0.13, 0.28))
    for i in range(3):
        b.c.limb("head", (0.02 * (i - 1), 0.81, 0.06 - i * 0.02), (0.05 * (i - 1), 0.9, 0.0 - i * 0.02), 0.022, 0.008, black, k=0.012)
    squawk(b.m, 96)
    return b.face(dict(x=0.08, y=0.025, r=0.03, tall=1.2, side=16, white=1.35), (0.12, -0.035, 0.03, 30), None, ("blank", "blank"))


@toy
def squirrel_helper() -> Model:
    red = fur("#d9562e")
    b = sitter("squirrel-helper", red, CREAM, head=(0.21, 0.185, 0.18), muzzle=(0.075, 0.052, 0.055), muzzle_mat=CREAM, yaw=-14)
    m, c = b.m, b.c
    add_ears(b, "head", "pointed", red, CREAM, (0.115, 0.82, 0.03), (0.058, 0.15), tip=fur("#a8452a"), tilt=-6)
    add_tail(b, [(0, 0.08, -0.16), (0.06, 0.14, -0.36), (0.12, 0.5, -0.42), (0.13, 0.82, -0.3), (0.12, 0.8, -0.16)], [0.07, 0.13, 0.15, 0.13, 0.08], red, steps=18)
    nose(b, (0, 0.64, 0.22), (0.022, 0.016, 0.014))
    bunch = m.bone("bunch", (0, 0.36, 0.2), "body")
    g = m.clay(k=0.006, detail=60, tris=1700, joint=0.01)
    for i in range(12):
        a = i * 2.2
        g.ball(bunch, (math.sin(a) * (0.06 - (i // 4) * 0.014), 0.4 - (i // 4) * 0.06, 0.24 + math.cos(a) * 0.045), 0.042, Mat("#9450cc", rough=0.22, fuzz=0.2))
    branch = m.clay(k=0.02, detail=80, tris=1500, joint=0.01)
    branch.tube("root", [(-0.62, -0.05, 0), (-0.2, -0.03, 0.03), (0.2, -0.04, 0), (0.62, 0.0, -0.02)], [0.05, 0.06, 0.05, 0.03], clay("#8a5a34"), 12)
    for x, a in ((0.45, -30), (-0.45, 36), (0.3, 170)):
        branch.slab("root", (x, -0.02, 0.05), leaf(0.2, 0.06), 0.01, clay("#5fae42"), (0, 0, a), puff=0.04)
    for s, t in LR:
        m.pose("a", **{f"arm{t}": (-58, 0, s * -24)})
        m.pose("b", **{f"arm{t}": (-78, 0, s * 18)})
    m.pose("b", bunch=dict(t=(-0.28, -0.3, 0.12), r=(0, 0, -20)), head=(6, 0, 6))
    return b.face((0.088, 0.022, 0.036, 1.25, 8), (0.145, -0.05, 0.038, 20), (-0.085, 0.042), ("smile", "happy"))


# --- the lion and the mouse ----------------------------------------------------------------------


def _lion(name: str) -> Build:
    gold, mane, dark = fur("#f7b548"), fur("#d9662a"), fur("#c05a24")
    b = sitter(name, gold, CREAM, head=(0.215, 0.19, 0.185), muzzle=(0.1, 0.07, 0.07), muzzle_mat=CREAM, plump=1.06, yaw=18)
    m, c = b.m, b.c
    ruff = m.clay(k=0.035, detail=92, tris=4600, joint=0.02)
    hair = m.bone("mane", (0, 0.66, -0.02), "head")
    for i in range(16):  # Two rows of thick locks.
        a = i * 2 * math.pi / 16
        r = 0.255 + 0.02 * (i % 2)
        ruff.ball(hair, (math.sin(a) * r, 0.665 + math.cos(a) * r * 0.95, 0.03 if i % 2 else -0.0), (0.082, 0.105, 0.085), mane if i % 2 else dark, (0, 0, -math.degrees(a)))
    ruff.ball(hair, (0, 0.67, -0.06), (0.27, 0.26, 0.18), mane)
    for x in (-0.05, 0.03, 0.09):
        ruff.ball(hair, (x, 0.865, 0.13), (0.05, 0.07, 0.05), mane, (0, 0, -x * 300))
    add_ears(b, "head", "round", gold, CREAM, (0.17, 0.84, 0.06), (0.062, 0.062))
    tail = add_tail(b, [(0, 0.08, -0.17), (0.2, 0.07, -0.26), (0.36, 0.14, -0.14), (0.38, 0.27, -0.08)], [0.034, 0.03, 0.028], gold)
    c.ball(tail[1], (0.385, 0.31, -0.07), (0.052, 0.075, 0.052), mane, k=0.015)
    nose(b, (0, 0.65, 0.22), (0.034, 0.025, 0.02), clay("#8a4632"))
    return b


LION = dict(eyes=(0.09, 0.03, 0.035, 1.2, 8), cheeks=(0.15, -0.045, 0.036, 20), mouth=(-0.095, 0.06))


@toy
def lion_sleep() -> Model:
    b = _lion("lion-sleep")
    m = b.m
    for which, side in (("a", 6), ("b", -6)):
        curl(m, which, side=side)
        m.pose(which, torso=dict(s=(1.2, 0.86 if which == "b" else 0.8, 1.25)), head=dict(t=(0, -0.3, 0.15)))
    return b.face(LION["eyes"], LION["cheeks"], (-0.095, 0.055), ("sleep", "snore"))


@toy
def lion_roar() -> Model:
    b = _lion("lion-roar")
    b.m.pose("a", head=(6, 0, 0))
    b.m.pose("b", head=(-14, 0, 0), mane=dict(s=(1.16, 1.16, 1.1)), body=dict(s=(1.03, 1.05, 1.03)), armR=(-40, 0, -30))
    return b.face(LION["eyes"], LION["cheeks"], (-0.09, 0.085, dict(teeth=True)), ("cross", "roar"))


@toy
def lion_laugh() -> Model:
    b = _lion("lion-laugh")
    b.m.pose("b", head=(-14, 0, 8), armL=(-46, 0, -30), armR=(-46, 0, 30), body=(0, 0, -4))
    return b.face(LION["eyes"], LION["cheeks"], (-0.09, 0.075), ("smile", "laugh"))


@toy
def lion_net() -> Model:
    b = _lion("lion-net")
    m, c = b.m, b.c
    rope = Mat("#c9a068", rough=0.9, fuzz=0.6)
    net = m.bone("net", (0, 0.98, 0), "body")

    def drape(a: float, t: float) -> tuple[float, float, float]:
        r = 0.1 + 0.4 * t**0.6
        y = 1.02 - 1.0 * t**1.7
        return math.sin(a) * r * 1.04, max(y, 0.02), math.cos(a) * r * 0.98 + 0.03

    n = 14
    for way in (-1, 1):
        for i in range(n):
            a0 = i * 2 * math.pi / n
            m.solid(net, rope, rod([drape(a0 + way * t * 1.35, t) for t in np.linspace(0, 1, 9)], 0.0105, 5, 14))
    m.solid(net, rope, rod([drape(a, 1.0) for a in np.linspace(0, 2 * math.pi, 25)], 0.018, 6, 40))
    m.pose("a", head=(8, 0, -4))
    m.pose("b", head=(-6, 0, 8), armR=(-34, 0, -24), net=dict(s=(1.03, 1.02, 1.03)))
    return b.face(LION["eyes"], LION["cheeks"], (-0.095, 0.055), ("sad", "worried"))


def _grey_mouse(name: str, standing: bool = True) -> Build:
    grey = fur("#b4b0bc")
    b = stander(name, grey, CREAM, head=(0.2, 0.18, 0.175), head_y=0.64, body=(0.135, 0.17, 0.12), muzzle=(0.068, 0.052, 0.075), muzzle_mat=grey, muzzle_at=(0, -0.04, 0.16), hand=PINK, foot=PINK, limb=0.042)
    add_ears(b, "head", "round", grey, PINK, (0.19, 0.8, -0.01), (0.12, 0.12))
    add_tail(b, [(0, 0.17, -0.1), (0.13, 0.08, -0.26), (0.3, 0.1, -0.28), (0.4, 0.2, -0.2)], [0.024, 0.018, 0.01], PINK)
    nose(b, (0, 0.635, 0.24), (0.024, 0.019, 0.016), clay("#e8788a"))
    _scarf(b.m, 0.475, 0.11, RED)
    return b


MOUSE = dict(eyes=(0.082, 0.02, 0.036, 1.25, 8), cheeks=(0.135, -0.05, 0.034, 20), mouth=(-0.09, 0.042))


@toy
def mouse_run() -> Model:
    b = _grey_mouse("mouse-run")
    m = b.m
    m.yaw = 60
    m.pose("a", body=(20, 0, 0), head=(-14, 0, 0), legL=(-46, 0, 0), legR=(40, 0, 0), armL=(44, 0, 10), armR=(-56, 0, -10))
    m.pose("b", body=dict(t=(0, 0.05, 0)), armL=(0, 0, 88), armR=(0, 0, -88), legL=(-30, 0, 0), legR=(30, 0, 0), head=(-10, 0, 0))
    m.traits["runs"] = 1
    return b.face(MOUSE["eyes"], MOUSE["cheeks"], MOUSE["mouth"], ("smile", "happy"))


@toy
def mouse_plead() -> Model:
    b = _grey_mouse("mouse-plead")
    b.m.pose("a", armL=(-76, 0, -52), armR=(-76, 0, 52), head=(-10, 0, 5))
    b.m.pose("b", armL=(0, 0, 88), armR=(-30, 0, 26), head=(-8, 0, -6))
    return b.face(MOUSE["eyes"], MOUSE["cheeks"], MOUSE["mouth"], ("sad", "happy"))


@toy
def mouse_nibble() -> Model:
    b = _grey_mouse("mouse-nibble")
    m = b.m
    rope = Mat("#c9a068", rough=0.9, fuzz=0.6)
    whole, cut_ = m.bone("rope", (0, 0.5, 0.24), "root"), m.bone("ends", (0, 0.5, 0.24), "root")
    m.solid(whole, rope, rod([(0.3, 0.02, 0.16), (0.12, 0.34, 0.24), (0.06, 0.55, 0.26), (0.18, 0.98, 0.16)], 0.027, 8, 16))
    m.solid(cut_, rope, rod([(0.3, 0.02, 0.16), (0.2, 0.2, 0.22), (0.16, 0.32, 0.27)], 0.027, 8, 10), rod([(0.18, 0.98, 0.16), (0.12, 0.8, 0.2), (0.2, 0.66, 0.26)], 0.027, 8, 10))
    for i in range(8):
        a = i * 0.8
        for at, up in (((0.16, 0.33, 0.27), 1), ((0.2, 0.65, 0.26), -1)):
            m.solid(cut_, rope, rod([at, vec(at) + vec((math.sin(a) * 0.045, up * 0.05, math.cos(a) * 0.045))], [0.009, 0.004], 5, 2))
    m.only("a", whole)
    m.only("b", cut_)
    m.pose("a", armL=(-70, 0, -30), armR=(-78, 0, 40), head=(4, 8, 0))
    m.pose("b", armL=(0, 0, 88), armR=(0, 0, -88), head=(-8, 0, 0))
    return b.face(MOUSE["eyes"], MOUSE["cheeks"], MOUSE["mouth"], ("ooh", "happy"))


@toy
def lion_friends() -> Model:
    b = _lion("lion-friends")
    m = b.m
    grey = fur("#b4b0bc")
    pal = m.bone("pal", (0, 0.93, 0.02), "head")
    c = m.clay(k=0.025, detail=80, tris=3400, joint=0.012)
    c.ball(pal, (0, 0.99, 0.0), (0.07, 0.08, 0.06), grey)
    c.ball(pal, (0, 1.12, 0.02), (0.095, 0.085, 0.085), grey)
    c.ball(pal, (0, 1.1, 0.1), (0.032, 0.026, 0.035), grey)
    for s, _ in LR:
        round_ear(c, pal, s, (s * 0.09, 1.19, 0.0), 0.056, grey, PINK, 0.02)
        a = m.bone(f"paw{_}", (s * 0.055, 1.02, 0.01), pal)
        c.limb(a, (s * 0.055, 1.02, 0.01), (s * 0.12, 0.98, 0.05), 0.02, 0.022, PINK, k=0.01)
        c.ball(pal, (s * 0.04, 0.925, 0.04), (0.026, 0.02, 0.045), PINK, k=0.008)
        for mat, size, dz in ((INK, (0.016, 0.02, 0.01), 0.0), (SHINE, (0.006, 0.006, 0.004), 0.01)):
            p, n = c.hit((s * 0.038, 1.13, 1), (0, 0, -1))
            m.solid(pal, mat, sphere(size, 10).moved(p + vec((0, 0.006 if dz else 0, dz)), facing(n)))
    p, n = c.hit((0, 1.105, 1), (0, 0, -1))
    m.solid(pal, clay("#e8788a"), sphere((0.012, 0.009, 0.008), 8).moved(p, facing(n)))
    s_ = m.clay(k=0.01, detail=40, tris=420, joint=0.01)
    s_.ring(pal, (0, 1.045, 0.01), 0.058, 0.02, RED, rot=(6, 0, 0))
    m.pose("b", armL=(-20, 0, 116), armR=(-20, 0, -116), head=(-6, 0, 0), pawL=(0, 0, 88), pawR=(0, 0, -88))
    return b.face(LION["eyes"], LION["cheeks"], (-0.09, 0.07), ("smile", "happy"))


@toy
def meerkat() -> Model:
    tan, dark = fur("#dcae78"), fur("#6a4a3c")
    b = stander("meerkat", tan, CREAM, head=(0.155, 0.145, 0.15), head_y=0.78, body=(0.12, 0.26, 0.105), muzzle=(0.058, 0.048, 0.08), muzzle_mat=CREAM, muzzle_at=(0, -0.035, 0.135), limb=0.038)
    m, c = b.m, b.c
    c.limb("torso", (0, 0.4, 0), (0, 0.6, 0.0), 0.11, 0.09, tan)
    for s, t in LR:
        c.spot((s * 0.07, 0.79, 0.16), (0.055, 0.052, 0.12), dark, on="head")
    add_ears(b, "head", "round", dark, None, (0.135, 0.85, 0.0), (0.04, 0.04))
    add_tail(b, [(0, 0.17, -0.08), (0.1, 0.07, -0.22), (0.26, 0.05, -0.26), (0.38, 0.12, -0.2)], [0.04, 0.03, 0.018], [tan, tan, tan, dark])
    nose(b, (0, 0.765, 0.24), (0.022, 0.017, 0.014))
    for s, t in LR:
        m.pose("a", **{f"arm{t}": (-34, 0, s * -36)})
        m.pose("b", **{f"arm{t}": dict(r=(-118, 0, s * -34), t=(0, 0.13, 0.02))})
    m.pose("b", head=(12, 0, 0), body=dict(s=(1.02, 0.94, 1.02)))
    return b.face(dict(x=0.065, y=0.015, r=0.028, tall=1.2, side=10, white=1.18), (0.105, -0.04, 0.026, 24), (-0.075, 0.036), ("smile", "ooh"))


# --- the wolf ------------------------------------------------------------------------------------


@toy
def wolf() -> Model:
    grey, pale, dark = fur("#8b98ab"), fur("#eef1f5"), fur("#5a6478")
    b = quad("wolf", grey, body=(0.165, 0.165, 0.26), high=0.4, leg=(0.095, 0.16, 0.055), head_at=(0, 0.68, 0.3), head=(0.17, 0.155, 0.16), neck=(0.14, 0.11), belly=pale, yaw=40)
    m, c = b.m, b.c
    c.ball("head", (0, 0.63, 0.45), (0.08, 0.058, 0.11), pale, k=0.045)
    add_ears(b, "head", "pointed", grey, pale, (0.1, 0.8, 0.26), (0.062, 0.14), tip=dark, tilt=-10)
    for s, _ in LR:
        c.spot((s * 0.14, 0.62, 0.36), (0.08, 0.075, 0.12), pale, on="head")
        c.limb("head", (s * 0.14, 0.62, 0.26), (s * 0.23, 0.58, 0.2), 0.06, 0.02, pale, k=0.03)
    c.ball("head", (0, 0.5, 0.24), (0.12, 0.13, 0.1), pale, k=0.05)
    add_tail(b, [(0, 0.46, -0.24), (0, 0.42, -0.42), (0, 0.5, -0.58), (0, 0.6, -0.6)], [0.055, 0.09, 0.08, 0.02], [grey, grey, dark, pale], steps=14)
    nose(b, (0, 0.655, 0.55), (0.032, 0.024, 0.022))
    m.pose("a", head=dict(t=(0, -0.1, 0.05), r=(6, 0, 0)), body=(4, 0, 0))
    m.pose("b", body=dict(r=(-20, 0, 0), t=(0, 0.02, 0)), head=(-44, 0, 0), legBL=(18, 0, 0), legBR=(18, 0, 0), legFL=(20, 0, 0), legFR=(20, 0, 0), tail1=(24, 0, 0))
    return b.face(dict(x=0.075, y=0.035, r=0.03, tall=1.15, side=12), (0.13, -0.045, 0.03, 28), (-0.085, 0.045), ("smile", "ooh"))


@toy
def sheepdog() -> Model:
    white, black = fur("#fbf6ee"), fur("#3a3440")
    b = sitter("sheepdog", white, None, muzzle=(0.11, 0.08, 0.085), muzzle_mat=white, head=(0.225, 0.2, 0.19))
    m, c = b.m, b.c
    add_ears(b, "head", "floppy", black, None, (0.19, 0.81, 0.05), (0.12, 0.2))
    for s, _ in LR:
        c.spot((s * 0.17, 0.72, 0.08), (0.12, 0.16, 0.18), black, on="head")
    for i in range(9):  # A shaggy fringe and a fluffy chest.
        x = (i - 4) * 0.035
        c.limb("head", (x * 0.7, 0.86, 0.14), (x * 1.5, 0.79 - 0.01 * (i % 2), 0.235 - abs(x) * 0.5), 0.034, 0.014, white, k=0.015)
    for i in range(8):
        c.ball("torso", ((i % 3 - 1) * 0.06, 0.44 - (i // 3) * 0.06, 0.135), (0.05, 0.062, 0.045), white, k=0.02)
    c.spot((0, 0.24, -0.16), (0.24, 0.26, 0.17), black, on=("torso", "legL", "legR"))
    add_tail(b, [(0, 0.12, -0.18), (0.08, 0.14, -0.33), (0.13, 0.28, -0.38)], [0.06, 0.075, 0.04], [black, black, white])
    collar = m.clay(k=0.01, detail=46, tris=600, joint=0.01)
    collar.ring("body", (0, 0.505, 0.035), 0.135, 0.02, RED, rot=(10, 0, 0))
    m.solid("body", GOLD, sphere((0.03, 0.03, 0.014), 12).moved((0, 0.46, 0.185)))
    nose(b, (0, 0.65, 0.22), (0.036, 0.027, 0.022))
    m.pose("b", head=(-12, 0, -9), armL=(-20, 0, 122), earL=(0, 0, 26), earR=(0, 0, -26), tail1=(0, 0, 40))
    return b.face((0.09, 0.02, 0.036, 1.2, 6), (0.15, -0.055, 0.038, 20), (-0.105, 0.05), ("smile", "happy"))


@toy
def dalmatian() -> Model:
    white, black = fur("#fdfaf4"), fur("#38323c")
    b = sitter("dalmatian", white, None, muzzle=(0.1, 0.075, 0.085), muzzle_mat=white)
    m, c = b.m, b.c
    add_ears(b, "head", "floppy", black, None, (0.19, 0.82, 0.05), (0.1, 0.18))
    spots = [(0.1, 0.82, 0.18, 0.04), (-0.13, 0.78, 0.2, 0.05), (0.2, 0.62, 0.15, 0.032), (-0.02, 0.84, 0.14, 0.025), (-0.2, 0.6, 0.14, 0.028)]
    spots += [(0.07, 0.42, 0.15, 0.035), (-0.09, 0.36, 0.13, 0.028), (0.15, 0.28, 0.08, 0.04), (-0.18, 0.24, 0.04, 0.045), (0.02, 0.28, 0.17, 0.028), (0.22, 0.17, 0.14, 0.034), (-0.24, 0.14, 0.12, 0.03), (0.24, 0.1, 0.02, 0.03), (-0.1, 0.2, 0.17, 0.024), (0.1, 0.17, 0.19, 0.026)]
    for x, y, z, r in spots:
        c.spot((x, y, z), (r, r, 0.09), black)
    add_tail(b, [(0, 0.12, -0.18), (0.1, 0.14, -0.32), (0.18, 0.3, -0.34)], [0.036, 0.03, 0.016], white)
    collar = m.clay(k=0.01, detail=46, tris=600, joint=0.01)
    collar.ring("body", (0, 0.505, 0.035), 0.135, 0.02, RED, rot=(10, 0, 0))
    m.solid("body", GOLD, sphere((0.03, 0.03, 0.014), 12).moved((0, 0.46, 0.185)))
    nose(b, (0, 0.65, 0.23), (0.036, 0.027, 0.022))
    m.pose("b", head=(-14, 0, 9), armL=(-24, 0, 24), armR=(-24, 0, -24), body=(-6, 0, 0), earL=(0, 0, 30), earR=(0, 0, -30), tail1=(0, 0, 40))
    return b.face((0.09, 0.025, 0.036, 1.2, 6), (0.15, -0.05, 0.038, 20), (-0.105, 0.055), ("smile", "happy"))
