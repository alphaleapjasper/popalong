"""Dinosaurs and their neighbours."""
from kinds import *  # noqa: F403
from workshop import toy


def _dabs(c: Clay, mat: Mat, spots: Sequence[tuple[float, float, float, float]], on: str | tuple[str, ...]) -> None:
    for x, y, z, r in spots:
        for s in (-1, 1):
            c.spot((s * x, y, z), (0.09, r, r * 1.2), mat, on=on)


def _rex(name: str, small: bool) -> Build:
    green, dark, pale = clay("#6cc24a"), clay("#4a9a36"), clay("#f2eab0")
    m = Model(name, yaw=34)
    body = m.bone("body", (0, 0.32, 0))
    torso = m.bone("torso", (0, 0.32, 0), body)
    head = m.bone("head", (0, 0.58, 0.1), body)
    c = m.clay(k=0.07, detail=104, tris=6000)
    c.ball(torso, (0, 0.36, 0), (0.19, 0.225, 0.2), green)
    c.limb(torso, (0, 0.45, 0.03), (0, 0.6, 0.07), 0.15, 0.13, green)
    if small:
        c.ball(head, (0, 0.72, 0.13), (0.22, 0.2, 0.21), green)
        c.ball(head, (0, 0.66, 0.27), (0.16, 0.1, 0.12), green, k=0.05)
    else:
        c.ball(head, (0, 0.77, 0.12), (0.19, 0.17, 0.19), green)
        c.ball(head, (0, 0.725, 0.29), (0.165, 0.115, 0.16), green, k=0.06)
    add = Build(m, c, (0, 0.74, 0.2))
    add_tail(add, [(0, 0.28, -0.12), (0, 0.16, -0.32), (0, 0.13, -0.5), (0, 0.24, -0.64)], [0.16, 0.115, 0.07, 0.014], green, k=0.08)
    for s, t in LR:
        g = m.bone(f"leg{t}", (s * 0.13, 0.26, 0.0), body)
        c.ball(g, (s * 0.145, 0.22, 0.0), (0.1, 0.14, 0.13), green, k=0.04)
        c.limb(g, (s * 0.145, 0.16, 0.0), (s * 0.145, 0.05, 0.01), 0.075, 0.068, green, k=0.03)
        c.ball(g, (s * 0.15, 0.045, 0.06), (0.08, 0.046, 0.115), green, k=0.02)
        for i in (-1, 0, 1):
            c.ball(g, (s * 0.15 + i * 0.046, 0.03, 0.165), (0.022, 0.024, 0.03), clay("#fff6dc"), k=0.004)
        a = m.bone(f"arm{t}", (s * 0.13, 0.48, 0.12), body)
        c.tube([a], [(s * 0.13, 0.48, 0.12), (s * 0.19, 0.42, 0.19), (s * 0.15, 0.4, 0.27)], [0.05, 0.042, 0.036], green, 8, k=0.02)
        for i in (-1, 1):
            c.ball(a, (s * 0.15 + i * 0.018, 0.385, 0.305), (0.014, 0.014, 0.026), clay("#fff6dc"), k=0.004)
    for i in range(9):  # A ridge down the back.
        t = i / 8
        at = [(0, 0.92, 0.0), (0, 0.82, -0.08), (0, 0.7, -0.09), (0, 0.58, -0.13), (0, 0.47, -0.18), (0, 0.36, -0.25), (0, 0.28, -0.35), (0, 0.225, -0.45), (0, 0.24, -0.55)][i]
        bone = head if i < 2 else torso if i < 5 else "tail1" if i < 7 else "tail2"
        c.ball(bone, at, (0.022, 0.045 - 0.018 * t, 0.045 - 0.014 * t), dark, (-40 - 50 * t, 0, 0), k=0.012)
    c.spot((0, 0.34, 0.17), (0.125, 0.25, 0.13), pale, on=torso)
    _dabs(c, dark, [(0.17, 0.42, -0.06, 0.03), (0.2, 0.32, -0.02, 0.026), (0.14, 0.52, -0.04, 0.024)], torso)
    for s in (-1, 1):
        m.solid(head, clay("#3f8030"), sphere((0.014, 0.011, 0.009), 8).moved(c.hit((s * 0.05, 0.78 if not small else 0.71, 2), (0, 0, -1))[0]))
    return add


@toy
def trex() -> Model:
    b = _rex("trex", False)
    b.m.pose("b", head=(-16, 0, 0), armL=(-20, 0, 24), armR=(-20, 0, -24), legR=(-20, 0, 0), tail1=(0, 16, 0), tail2=(0, 14, 0))
    return b.face((0.115, 0.1, 0.034, 1.3, 26), (0.165, 0.0, 0.036, 34), (-0.055, 0.105, dict(teeth=True)), ("smile", "happy"))


@toy
def baby_rex() -> Model:
    b = _rex("baby-rex", True)
    m = b.m
    blanket = m.bone("blanket", (0.08, 0.3, 0.3), "body")
    spread = m.bone("cover", (0, 0.3, -0.1))
    cloth, starry = fur("#5a9fe0"), Mat("#ffe08a", rough=0.6, glow=0.2)
    c = m.clay(k=0.03, detail=48, tris=900, joint=0.01)
    for i in range(5):
        c.limb(blanket, (0.05 + i * 0.022, 0.41, 0.3), (0.0 + i * 0.045, 0.13 + 0.03 * (i % 2), 0.31 + 0.025 * (i % 2)), 0.034, 0.042, cloth, k=0.014)
    for x, y in ((0.05, 0.27), (0.13, 0.2), (0.1, 0.33)):
        c.spot((x, y, 0.35), 0.022, starry)
    d = m.clay(k=0.05, detail=78, tris=2400, joint=0.01)
    d.ball(spread, (0, 0.2, -0.12), (0.29, 0.22, 0.36), cloth)
    d.cut(lambda p: p[:, 1] - 0.03, 0.01)
    d.cut(lambda p: 0.16 - p[:, 2], 0.03)
    for i, (x, y, z) in enumerate(((0.12, 0.38, 0.05), (-0.1, 0.4, -0.06), (0.2, 0.26, -0.1), (-0.22, 0.24, 0.05), (0.02, 0.41, -0.2), (0.23, 0.2, 0.08))):
        d.spot((x, y, z), 0.032, starry)
    m.only("a", blanket)
    m.only("b", spread)
    m.pose("a", armL=(-20, 0, -20), armR=(-20, 0, 20))
    m.pose("b", body=dict(t=(0, -0.13, 0)), head=dict(t=(0, -0.41, 0.18), r=(4, 0, 6)), torso=dict(s=(1.0, 0.7, 1.05)), legL=dict(t=(0.02, -0.0, 0)), tail1=(0, 40, 0))
    return b.face((0.1, 0.03, 0.038, 1.25, 12), (0.16, -0.05, 0.038, 24), (-0.075, 0.055), ("smile", "sleep"))


def _trike(name: str, coat: str, frill: str, small: bool) -> Build:
    skin, fan, pale, horn = clay(coat), clay(frill), clay(mix(coat, "#fff4d0", 0.55)), clay("#fff3d8")
    b = quad(name, skin, body=(0.2, 0.19, 0.28), high=0.36, leg=(0.125, 0.15, 0.078), head_at=(0, 0.52, 0.32), head=(0.19 if not small else 0.21, 0.165 if not small else 0.185, 0.19), belly=pale, yaw=34)
    m, c = b.m, b.c
    c.ball("head", (0, 0.455, 0.47), (0.11, 0.09, 0.1), skin, k=0.05)
    ruff = m.clay(k=0.02, detail=84, tris=3000, joint=0.01)
    ruff.disc("head", (0, 0.61, 0.17), 0.29, 0.035, 0.03, fan, rot=(74, 0, 0))
    for i in range(11):
        a = math.radians(-118 + i * 23.6)
        ruff.ball("head", (math.sin(a) * 0.285, 0.61 + math.cos(a) * 0.275, 0.17 - math.cos(a) * 0.075), 0.045, pale, k=0.012)
    ruff.cut(lambda p: d_ball(p, (0, 0.52, 0.32), (0.17, 0.15, 0.17)), 0.004)
    long = 0.17 if not small else 0.09
    for s, _ in LR:
        c.limb("head", (s * 0.085, 0.63, 0.38), (s * 0.115, 0.64 + long, 0.4 + long * 0.75), 0.042, 0.01, horn, k=0.01)
    c.limb("head", (0, 0.53, 0.52), (0, 0.53 + long * 0.5, 0.56 + long * 0.25), 0.036, 0.01, horn, k=0.01)
    add_tail(b, [(0, 0.36, -0.22), (0, 0.27, -0.4), (0, 0.2, -0.56)], [0.12, 0.07, 0.014], skin, k=0.08)
    for s, t in LR:
        for n in "FB":
            z = 0.15 if n == "F" else -0.15
            for i in (-1, 0, 1):
                c.ball(f"leg{n}{t}", (s * 0.125 + i * 0.038, 0.024, z + 0.093), (0.02, 0.022, 0.018), horn, k=0.004)
    _dabs(c, clay(mix(coat, "#7a2e10", 0.35)), [(0.17, 0.46, 0.0, 0.03), (0.19, 0.38, -0.1, 0.034), (0.13, 0.5, -0.14, 0.026)], "torso")
    return b


@toy
def triceratops() -> Model:
    b = _trike("triceratops", "#f28a34", "#f8b25a", False)
    b.m.pose("b", head=(-12, 0, 6), legFL=(-42, 0, 0), body=dict(r=(-5, 0, 0)), tail1=(0, 22, 0))
    return b.face((0.105, 0.055, 0.033, 1.25, 18), (0.15, -0.035, 0.036, 26), (-0.105, 0.06), ("smile", "happy"))


@toy
def baby_trike() -> Model:
    b = _trike("baby-trike", "#ffc93e", "#ffe08a", True)
    b.m.pose("b", body=dict(r=(-14, 0, 0), t=(0, 0.05, 0)), legFL=(-44, 0, 0), legFR=(-30, 0, 0), legBL=(14, 0, 0), legBR=(14, 0, 0), head=(2, 0, 8), tail1=(0, 26, 0))
    return b.face((0.11, 0.045, 0.042, 1.25, 16), (0.165, -0.045, 0.04, 26), (-0.1, 0.055), ("smile", "happy"))


@toy
def dino_egg() -> Model:
    m = Model("dino-egg", yaw=0)
    shell, spot, straw = clay("#fdf3dc"), clay("#6db6ea"), Mat("#b98448", rough=0.95, fuzz=0.6)
    body = m.bone("body", (0, 0.15, 0))
    lid = m.bone("lid", (0, 0.58, -0.1), body)
    spots = ((0.12, 0.66, 0.2, 0.075), (-0.14, 0.52, 0.22, 0.085), (0.18, 0.4, 0.18, 0.07), (-0.05, 0.8, 0.12, 0.05), (0.02, 0.36, 0.28, 0.05), (-0.22, 0.72, 0.03, 0.05), (0.26, 0.56, 0.0, 0.06))

    def jag(p: np.ndarray) -> np.ndarray:
        return p[:, 1] - 0.56 - 0.035 * np.abs(((np.arctan2(p[:, 0], p[:, 2]) * 11 / (2 * np.pi)) % 1) * 2 - 1) * 2 + 0.035

    for bone, top in ((lid, 1), (body, -1)):
        c = m.clay(k=0.02, detail=84, tris=2600, joint=0.01)
        c.ball(bone, (0, 0.5, 0), (0.29, 0.37, 0.28), shell)
        c.cut(lambda p: d_ball(p, (0, 0.5, 0), (0.262, 0.342, 0.252)), 0.002)
        c.cut(lambda p, top=top: top * jag(p), 0.002)
        for x, y, z, r in spots:
            c.spot((x, y, z), (r, r, r * 1.4), spot)
    baby = m.bone("baby", (0, 0.45, 0), body)
    head = m.bone("head", (0, 0.55, 0), baby)
    b = m.clay(k=0.04, detail=64, tris=2200, joint=0.01)
    blue = clay("#5fb4e8")
    b.limb(baby, (0, 0.34, 0), (0, 0.56, 0), 0.15, 0.12, blue)
    b.ball(head, (0, 0.68, 0.03), (0.175, 0.16, 0.165), blue)
    b.ball(head, (0, 0.635, 0.16), (0.115, 0.078, 0.085), blue, k=0.04)
    for i in range(3):
        b.ball(head, (0, 0.835 - i * 0.045, -0.03 - i * 0.05), (0.018, 0.034, 0.034), clay("#3f8ec8"), k=0.01)
    f = Face(m, b, head, (0, 0.68, 0.03)).eyes(0.08, 0.025, 0.033, 1.25, 10).cheeks(0.125, -0.04, 0.03, 24).mouth(-0.07, 0.05)
    f.look("happy", "happy")
    nest = m.clay(k=0.008, detail=96, tris=4200, joint=0.01)
    nest.ring("root", (0, 0.1, 0), 0.3, 0.085, straw)
    nest.disc("root", (0, 0.07, 0), 0.3, 0.06, 0.03, clay("#8f5f34"))
    for i in range(34):
        a = i * 2.39996
        r, y = 0.36 + 0.05 * math.sin(i * 1.7), 0.12 + 0.07 * math.sin(i * 2.9)
        w = a + 1.35 + 0.3 * math.sin(i)
        nest.limb("root", (math.sin(a) * r - math.sin(w) * 0.14, y, math.cos(a) * r * 0.95 - math.cos(w) * 0.14), (math.sin(a) * r + math.sin(w) * 0.14, y + 0.03 * math.sin(i * 5), math.cos(a) * r * 0.95 + math.cos(w) * 0.14), 0.022, 0.014, straw if i % 3 else clay("#d9a860"), k=0.004)
    m.pose("a", baby=dict(t=(0, -0.09, 0), s=0.94))
    m.pose("b", lid=dict(r=(-16, 0, -28), t=(-0.03, 0.28, -0.02)), baby=dict(t=(0, 0.1, 0)))
    m.traits["wobbles"] = 1
    m.bright = {"baby"}
    return m


@toy
def brachiosaurus() -> Model:
    teal, dark, pale = clay("#35b5a2"), clay("#1f8f80"), clay("#c4f0dc")
    m = Model("brachiosaurus", yaw=52)
    body = m.bone("body", (0, 0.3, 0))
    torso = m.bone("torso", (0, 0.3, 0), body)
    neck = m.bone("neck", (0, 0.38, 0.17), body)
    head = m.bone("head", (0, 0.86, 0.3), neck)
    c = m.clay(k=0.07, detail=124, tris=6400)
    c.ball(torso, (0, 0.3, -0.02), (0.165, 0.155, 0.235), teal)
    c.tube([neck, neck, head], [(0, 0.34, 0.12), (0, 0.5, 0.24), (0, 0.72, 0.27), (0, 0.9, 0.31)], [0.115, 0.08, 0.062, 0.07], teal, 14, k=0.09)
    c.ball(head, (0, 0.92, 0.35), (0.1, 0.09, 0.115), teal, k=0.04)
    c.ball(head, (0, 0.89, 0.44), (0.075, 0.055, 0.07), teal, k=0.04)
    for s, t in LR:
        for z, n in ((0.12, "F"), (-0.14, "B")):
            g = m.bone(f"leg{n}{t}", (s * 0.1, 0.24, z), body)
            c.limb(g, (s * 0.1, 0.24, z), (s * 0.1, 0.05, z), 0.07, 0.058, teal, k=0.05)
            for i in (-1, 0, 1):
                c.ball(g, (s * 0.1 + i * 0.028, 0.02, z + 0.056), (0.015, 0.017, 0.014), clay("#fff3d8"), k=0.004)
    b = Build(m, c, (0, 0.92, 0.35))
    add_tail(b, [(0, 0.3, -0.18), (0, 0.2, -0.38), (0, 0.12, -0.56), (0, 0.15, -0.72)], [0.11, 0.07, 0.04, 0.01], teal, k=0.08)
    c.patch(lambda p: p[:, 1] - 0.21, pale, on=torso)
    _dabs(c, dark, [(0.13, 0.38, 0.02, 0.032), (0.14, 0.33, -0.12, 0.036), (0.12, 0.42, -0.08, 0.024)], torso)
    for y, z in ((0.55, 0.19), (0.68, 0.215), (0.8, 0.25)):
        c.spot((0, y, z), (0.05, 0.026, 0.035), dark, on=neck)
    leaves = m.bone("leaves", (0, 0.86, 0.5), head)
    m.solid(leaves, clay("#8a5a34"), rod([(-0.13, 0.855, 0.485), (0.0, 0.862, 0.505), (0.17, 0.9, 0.5)], 0.0095, 7, 6))
    g = m.clay(k=0.004, detail=56, tris=1000, joint=0.01)
    for x, a in ((0.17, -46), (0.12, 26), (0.13, -128), (-0.12, 70), (-0.1, 140)):
        g.slab(leaves, (x, 0.88 if x > 0 else 0.856, 0.5), leaf(0.1, 0.03), 0.006, clay("#5fae42"), (0, 0, a), puff=0.03)
    m.only("b", leaves)
    m.pose("a", neck=(10, 0, 0))
    m.pose("b", neck=(-14, 0, 0), head=(8, 0, 0), tail1=(0, 18, 0), tail2=(0, 18, 0))
    return b.face((0.055, 0.03, 0.022, 1.25, 28), (0.08, -0.015, 0.022, 36), (-0.036, 0.035), ("smile", "smile"))


@toy
def stegosaurus() -> Model:
    violet, plate, pale = clay("#9a6bd8"), clay("#ffcf5a"), clay("#e0ccf6")
    b = quad("stegosaurus", violet, body=(0.18, 0.21, 0.3), high=0.36, leg=(0.11, 0.16, 0.07), head_at=(0, 0.42, 0.45), head=(0.135, 0.12, 0.15), neck=(0.12, 0.1), belly=pale, yaw=56)
    m, c = b.m, b.c
    add_tail(b, [(0, 0.38, -0.24), (0, 0.32, -0.44), (0, 0.32, -0.62), (0, 0.42, -0.76)], [0.13, 0.08, 0.045, 0.02], violet, k=0.08)
    plates = m.clay(k=0.004, detail=110, tris=3600, joint=0.01)
    for i, (y, z, size, tilt) in enumerate(((0.52, 0.32, 0.1, -36), (0.58, 0.2, 0.15, -20), (0.6, 0.05, 0.19, -6), (0.59, -0.1, 0.18, 8), (0.52, -0.23, 0.14, 24), (0.42, -0.38, 0.1, 30))):
        bone = "head" if i == 0 else "tail1" if i == 5 else "torso"
        shape = blob([(-0.2, -0.1), (-0.4, 0.42), (0, 1.05), (0.4, 0.42), (0.2, -0.1), (0, -0.2)], 22) * size
        for s in (-1, 1):
            plates.slab(bone, (s * 0.045, y - 0.03, z + s * 0.03), shape, 0.015, plate, (0, 90, tilt), puff=0.05)
    for s in (-1, 1):
        for y, z in ((0.36, -0.66), (0.4, -0.74)):
            m.solid("tail2", clay("#fff3d8"), rod([(s * 0.02, y, z), (s * 0.1, y + 0.05, z - 0.03)], [0.02, 0.004], 8, 3))
    _dabs(c, clay("#7d50be"), [(0.15, 0.46, 0.08, 0.036), (0.165, 0.4, -0.06, 0.03), (0.13, 0.5, -0.12, 0.028)], "torso")
    m.pose("b", head=(-10, 0, 6), tail1=(0, 34, 0), tail2=(-10, 30, 0))
    return b.face((0.075, 0.035, 0.029, 1.25, 26), (0.105, -0.025, 0.028, 36), (-0.05, 0.05), ("smile", "happy"))


@toy
def ankylosaurus() -> Model:
    brown, plate, pale = clay("#c08a52"), clay("#8f5f38"), clay("#f2dcb0")
    b = quad("ankylosaurus", brown, body=(0.26, 0.17, 0.32), high=0.31, leg=(0.17, 0.19, 0.075), head_at=(0, 0.36, 0.42), head=(0.165, 0.135, 0.15), belly=pale, yaw=52)
    m, c = b.m, b.c
    add_tail(b, [(0, 0.32, -0.26), (0, 0.27, -0.46), (0, 0.27, -0.66)], [0.11, 0.06, 0.04], brown, k=0.08)
    c.ball("tail2", (0, 0.28, -0.74), (0.12, 0.09, 0.09), plate, k=0.02)
    for row, (y, r) in enumerate(((0.47, 0.03), (0.44, 0.12), (0.38, 0.2), (0.3, 0.255))):
        for i in range(6):
            z = 0.22 - i * 0.095 + (0.045 if row % 2 else 0)
            shrink = math.sqrt(max(0.2, 1 - (z / 0.36) ** 2))
            for s in ((-1, 1) if row else (0,)):
                p = vec((s * r * shrink, 0.31 + (y - 0.31) * shrink, z))
                d = p - vec((0, 0.2, z))
                d /= np.linalg.norm(d)
                c.limb("torso", p - d * 0.01, p + d * 0.05, 0.04, 0.008, plate, k=0.012)
    for s in (-1, 1):
        c.limb("head", (s * 0.13, 0.42, 0.36), (s * 0.2, 0.49, 0.32), 0.036, 0.008, plate, k=0.012)
    m.pose("b", head=(-10, 0, 6), tail1=(-24, 20, 0), tail2=(-22, 20, 0), body=dict(t=(0, 0.02, 0)))
    return b.face((0.085, 0.02, 0.031, 1.25, 20), (0.125, -0.035, 0.032, 30), (-0.06, 0.06), ("smile", "happy"))


@toy
def pteranodon() -> Model:
    coral, wing, pale = clay("#f2705a"), clay("#ffa88a"), clay("#ffe2c8")
    m = Model("pteranodon", yaw=24)
    body = m.bone("body", (0, 0.35, 0))
    torso = m.bone("torso", (0, 0.35, 0), body)
    head = m.bone("head", (0, 0.48, 0.08), body)
    m.traits["flutters"] = 2.4
    c = m.clay(k=0.05, detail=100, tris=4600)
    c.ball(torso, (0, 0.33, -0.02), (0.105, 0.15, 0.11), coral)
    c.limb(torso, (0, 0.4, 0.02), (0, 0.52, 0.08), 0.06, 0.055, coral)
    c.ball(head, (0, 0.56, 0.12), (0.115, 0.105, 0.115), coral, k=0.03)
    c.limb(head, (0, 0.62, 0.08), (0, 0.76, -0.12), 0.05, 0.012, clay("#d9503f"), k=0.03)
    c.limb(head, (0, 0.545, 0.2), (0, 0.53, 0.4), 0.05, 0.012, clay("#ffc66a"), k=0.02)
    c.spot((0, 0.32, 0.09), (0.07, 0.12, 0.07), pale, on=torso)
    for s, t in LR:
        w = m.bone(f"wing{t}", (s * 0.08, 0.4, 0), body)
        tip = m.bone(f"tip{t}", (s * 0.4, 0.48, -0.02), w)
        shape = blob([(0, 0.06), (0.32, 0.12), (0.78, 0.02), (0.55, -0.04), (0.42, -0.12), (0.28, -0.09), (0.14, -0.17), (0, -0.14)], 40) * vec((s, 1))
        g = m.clay(k=0.012, detail=96, tris=2000, joint=0.09)
        g.slab(w, (s * 0.07, 0.38, -0.02), shape, 0.012, wing, (-20, 0, 0), puff=0.015)
        g.limb(w, (s * 0.07, 0.43, -0.01), (s * 0.4, 0.5, 0.0), 0.028, 0.022, coral)
        g.limb(tip, (s * 0.4, 0.5, 0.0), (s * 0.84, 0.405, -0.03), 0.022, 0.008, coral)
        g.slab(tip, (s * 0.07, 0.38, -0.02), shape * vec((1, 1)), 0.0119, wing, (-20, 0, 0), puff=0.015)
        g.lumps[-1].pieces = [(tip, wing, lambda p, f=g.lumps[-1].pieces[0][2], s=s: np.maximum(f(p), 0.36 - s * p[:, 0]))]
        m.solid(body, clay("#ffc66a"), rod([(s * 0.05, 0.22, -0.02), (s * 0.055, 0.12, -0.03), (s * 0.06, 0.1, 0.02)], 0.016, 7, 6))
    m.pose("a", body=(34, 0, 0), head=(-24, 0, 0))
    m.pose("b", body=(20, 0, 0), wingL=(0, 0, 28), wingR=(0, 0, -28), tipL=(0, 0, 16), tipR=(0, 0, -16), head=(-14, 0, 0))
    return Build(m, c, (0, 0.56, 0.12)).face((0.055, 0.02, 0.025, 1.25, 26), (0.075, -0.02, 0.022, 38), None, ("blank", "glad"))


@toy
def plesiosaur() -> Model:
    m = Model("plesiosaur", yaw=44)
    blue, pale, dark = clay("#4a9fe0"), clay("#d6f0fb"), clay("#2f7fc0")
    body = m.bone("body", (0, 0.2, 0))
    torso = m.bone("torso", (0, 0.2, 0), body)
    neck = m.bone("neck", (0, 0.24, 0.16), body)
    head = m.bone("head", (0, 0.72, 0.26), neck)
    m.traits["swims"] = 0.4
    c = m.clay(k=0.07, detail=112, tris=5600)
    c.ball(torso, (0, 0.18, -0.04), (0.2, 0.15, 0.3), blue)
    c.tube([neck, neck, head], [(0, 0.22, 0.1), (0, 0.34, 0.26), (0, 0.56, 0.27), (0, 0.76, 0.25)], [0.11, 0.075, 0.06, 0.066], blue, 14, k=0.08)
    c.ball(head, (0, 0.81, 0.3), (0.11, 0.1, 0.125), blue, k=0.04)
    c.ball(head, (0, 0.77, 0.4), (0.08, 0.055, 0.07), blue, k=0.04)
    b = Build(m, c, (0, 0.81, 0.3))
    add_tail(b, [(0, 0.18, -0.26), (0, 0.14, -0.44), (0, 0.18, -0.58)], [0.1, 0.05, 0.014], blue, k=0.07)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.16, 0.14, 0.1), body)
        c.ball(a, (s * 0.29, 0.11, 0.06), (0.16, 0.026, 0.07), blue, (0, s * 26, s * -10), k=0.03)
    c.patch(lambda p: p[:, 1] - 0.13, pale, on=torso)
    c.patch(lambda p: 0.3 - p[:, 2], pale, on=neck)
    _dabs(c, dark, [(0.14, 0.26, 0.0, 0.034), (0.15, 0.22, -0.14, 0.03)], torso)
    sea = m.clay(k=0.03, detail=88, tris=2400, joint=0.01)
    wave = Mat("#5cc0f0", rough=0.12, glow=0.08, fuzz=0.0)
    sea.disc("root", (0, 0.03, 0), 0.5, 0.045, 0.04, wave)
    for i in range(22):
        a = i * 2 * math.pi / 22
        sea.ball("root", (math.sin(a) * 0.47, 0.05, math.cos(a) * 0.47), 0.05 + 0.014 * (i % 3), Mat("#e4f7ff", rough=0.3, glow=0.1), k=0.02)
    splash = m.bone("splash", (0, 0.1, 0))
    drops(m, splash, [(math.sin(a) * 0.46, 0.22 + 0.1 * (i % 3), math.cos(a) * 0.4) for i, a in enumerate(np.linspace(0, 6.28, 10, endpoint=False))], 0.03, WATER)
    m.only("b", splash)
    m.pose("b", neck=(-14, 0, 0), head=(4, 0, 6), body=dict(t=(0, 0.06, 0), r=(-8, 0, 0)), armL=(0, 0, 30), armR=(0, 0, -30))
    return b.face((0.065, 0.025, 0.026, 1.25, 24), (0.092, -0.025, 0.026, 36), (-0.05, 0.042), ("smile", "happy"))


@toy
def parasaurolophus() -> Model:
    pink, deep, pale = clay("#f58ab0"), clay("#e05a8a"), clay("#ffe0ea")
    b = _rex("parasaurolophus", False)
    # Same stance as T-rex, repainted and given a long hollow crest.
    m, c = b.m, b.c
    swap = {"#6cc24a": pink, "#4a9a36": deep, "#f2eab0": pale}
    for lump in c.lumps:
        lump.pieces = [(bone, swap.get(mat.hex, mat), f) for bone, mat, f in lump.pieces]
    for patch in c.patches:
        patch.mat = swap.get(patch.mat.hex, patch.mat)
    m.solids = [(bone, deep, s) for bone, _, s in m.solids]
    c.tube("head", [(0, 0.84, 0.2), (0, 0.98, 0.06), (0, 1.04, -0.14), (0, 1.0, -0.3)], [0.09, 0.07, 0.055, 0.04], deep, 12, k=0.05)
    toot = m.bone("toot", (0, 1.04, -0.32), "head")
    for i, (x, y, z) in enumerate(((0.1, 1.12, -0.3), (-0.08, 1.2, -0.34), (0.05, 1.28, -0.26))):
        m.solid(toot, Mat("#ffd23f", rough=0.4, glow=0.3), sphere((0.034, 0.026, 0.026), 10).moved((x, y, z), (0, 0, 20)), rod([(x + 0.03, y, z), (x + 0.03, y + 0.1, z), (x + 0.07, y + 0.08, z)], 0.008, 6, 4))
    m.only("b", toot)
    m.pose("b", head=(-22, 0, 0), armL=(-30, 0, 20), armR=(-30, 0, -20), tail1=(0, 20, 0))
    return b.face((0.115, 0.1, 0.034, 1.3, 26), (0.165, 0.0, 0.036, 34), (-0.055, 0.08), ("smile", "ooh"))


@toy
def volcano() -> Model:
    m = Model("volcano", yaw=0)
    body = m.bone("body", (0, 0.0, 0))
    m.bone("torso", (0, 0, 0), body)
    m.bone("head", (0, 0.35, 0), body)
    rock, dark, grass = clay("#a5634a"), clay("#7f4a3c"), clay("#6aa84a")
    lava = Mat("#ff7a2a", rough=0.4, glow=0.9, fuzz=0)
    c = m.clay(k=0.06, detail=96, tris=5200)
    c.limb("torso", (0, 0.05, 0), (0, 0.52, 0), 0.4, 0.17, rock)
    for i in range(9):
        a = i * 2 * math.pi / 9
        c.limb("torso", (math.sin(a) * 0.42, 0.02, math.cos(a) * 0.36), (math.sin(a) * 0.17, 0.55, math.cos(a) * 0.15), 0.1, 0.045, rock if i % 2 else dark, k=0.05)
    c.ball("torso", (0, 0.23, 0.2), (0.25, 0.17, 0.15), rock, k=0.08)
    c.cut(lambda p: p[:, 1], 0.01)
    c.cut(lambda p: 0.63 - p[:, 1], 0.03)
    c.cut(lambda p: d_ball(p, (0, 0.66, 0), (0.13, 0.12, 0.12)), 0.02)
    c.patch(lambda p: d_ball(p, (0, 0.63, 0), (0.17, 0.1 , 0.16)) + 0.035 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 5), lava, on="torso")
    for i in range(7):
        a = i * 2 * math.pi / 7 + 0.4
        c.ball("torso", (math.sin(a) * 0.46, 0.03, math.cos(a) * 0.4), (0.09, 0.055, 0.07), grass, k=0.012)
    smoke, fire = m.bone("smoke", (0, 0.72, 0), body), m.bone("fire", (0, 0.6, 0), body)
    puff = m.clay(k=0.03, detail=56, tris=1200, joint=0.01)
    for x, y, r in ((0.0, 0.72, 0.075), (0.08, 0.82, 0.095), (-0.03, 0.9, 0.08), (0.12, 0.95, 0.065)):
        puff.ball(smoke, (x, y, 0), r, Mat("#cfc7d4", rough=0.95, fuzz=1))
    for i in range(11):
        a = i * 2 * math.pi / 11
        r = 0.13 if i % 2 else 0.24
        m.solid(fire, Mat(("#ff5a2a", "#ffb52e", "#ffd84a")[i % 3], rough=0.4, glow=0.9, fuzz=0), rod([(0, 0.58, 0), (math.sin(a) * r * 0.5, 0.86, math.cos(a) * r * 0.4), (math.sin(a) * r * 1.3, 0.98 - 0.05 * (i % 2), math.cos(a) * r), (math.sin(a) * r * 1.9, 0.84, math.cos(a) * r * 1.4)], [0.05, 0.05, 0.036, 0.012], 8, 10))
    m.only("a", smoke)
    m.only("b", fire)
    m.pose("b", torso=dict(s=(1.04, 0.95, 1.04)))
    return Build(m, c, (0, 0.24, 0)).face((0.12, 0.02, 0.042, 1.25, 4), (0.205, -0.045, 0.046, 12), (-0.055, 0.075), ("calm", "happy"), bone="torso")
