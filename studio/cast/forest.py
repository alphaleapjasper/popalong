"""Sleepy animals. Their second pose is fast asleep."""
from kinds import *  # noqa: F403
from workshop import toy

PINK = clay("#ffab9f")
CREAM = fur("#fff1dc")


def _asleep(b: Build, **kwargs) -> None:
    curl(b.m, **kwargs)
    for s, t in LR:
        if f"ear{t}" in b.m.bones:
            b.m.pose("b", **{f"ear{t}": (0, 0, s * -12)})


@toy
def fox() -> Model:
    orange, dark = fur("#f2792b"), fur("#5a3028")
    b = sitter("fox", orange, CREAM, paw=dark, head=(0.225, 0.19, 0.185), muzzle=(0.085, 0.062, 0.1), muzzle_mat=CREAM, muzzle_at=(0, -0.07, 0.18))
    m, c = b.m, b.c
    add_ears(b, "head", "pointed", orange, CREAM, (0.135, 0.81, 0.04), (0.085, 0.175), tip=dark, tilt=-14)
    for s, _ in LR:
        c.spot((s * 0.17, 0.59, 0.16), (0.11, 0.08, 0.14), CREAM, on="head")
    add_tail(b, [(0, 0.1, -0.16), (0.2, 0.1, -0.24), (0.36, 0.2, -0.16), (0.38, 0.4, -0.12)], [0.055, 0.1, 0.105, 0.03], [orange, orange, orange, CREAM])
    nose(b, (0, 0.63, 0.25), (0.029, 0.022, 0.02))
    _asleep(b)
    return b.face((0.095, 0.02, 0.036, 1.25, 8), (0.16, -0.05, 0.038, 22), (-0.115, 0.042), ("smile", "calm"))


def _bunny(name: str, coat: Mat, inner: Mat, belly: Mat, head: Vec = (0.215, 0.195, 0.185)) -> Build:
    b = sitter(name, coat, belly, head=head, muzzle=(0.075, 0.05, 0.05), muzzle_mat=belly, muzzle_at=(0, -0.055, 0.165))
    add_ears(b, "head", "long", coat, inner, (0.085, 0.81, 0.02), (0.056, 0.26))
    nose(b, (0, 0.638, 0.2), (0.02, 0.014, 0.012), clay("#f08a94"))
    tail = b.m.bone("tail1", (0, 0.12, -0.2), "body")
    b.c.ball(tail, (0, 0.13, -0.24), 0.07, belly, k=0.02)
    return b


@toy
def rabbit() -> Model:
    b = _bunny("rabbit", fur("#c9c4cf"), PINK, CREAM)
    _asleep(b)
    b.m.pose("b", earL=(-58, 0, -20), earR=(-58, 0, 20))
    return b.face((0.09, 0.02, 0.038, 1.25, 8), (0.15, -0.05, 0.04, 20), (-0.085, 0.04), ("smile", "calm"))


@toy
def bear() -> Model:
    brown, light = fur("#9a5f3a"), fur("#ecc79a")
    b = sitter("bear", brown, light, plump=1.14, head=(0.24, 0.205, 0.2), muzzle=(0.1, 0.075, 0.08), muzzle_mat=light)
    add_ears(b, "head", "round", brown, light, (0.18, 0.835, 0.03), (0.075, 0.075))
    nose(b, (0, 0.645, 0.24), (0.038, 0.028, 0.022))
    _asleep(b)
    b.m.pose("b", torso=dict(s=(1.12, 0.86, 1.14)), head=dict(t=(0, -0.27, 0.16)))
    return b.face((0.095, 0.035, 0.035, 1.2, 6), (0.16, -0.045, 0.042, 20), (-0.095, 0.048), ("smile", "sleep"))


@toy
def raccoon() -> Model:
    grey, dark, pale = fur("#a3a3b0"), fur("#4a4656"), fur("#f4efe8")
    b = sitter("raccoon", grey, pale, paw=dark, muzzle=(0.08, 0.058, 0.08), muzzle_mat=pale, muzzle_at=(0, -0.07, 0.175))
    c = b.c
    add_ears(b, "head", "round", grey, pale, (0.165, 0.825, 0.03), (0.07, 0.07))
    for s, _ in LR:
        c.spot((s * 0.12, 0.685, 0.17), (0.105, 0.068, 0.16), dark, (0, 0, s * -22), on="head")
        c.spot((s * 0.1, 0.785, 0.17), (0.1, 0.03, 0.12), pale, (0, 0, s * -14), on="head")
    add_tail(b, [(0, 0.1, -0.16), (0.2, 0.1, -0.26), (0.36, 0.2, -0.18), (0.39, 0.4, -0.12)], [0.06, 0.088, 0.09, 0.055], [grey, dark] * 5, steps=20)
    nose(b, (0, 0.635, 0.24), (0.028, 0.021, 0.018))
    _asleep(b, side=-8)
    return b.face(dict(x=0.095, y=0.02, r=0.032, tall=1.2, side=8, white=1.22), (0.165, -0.065, 0.036, 22), (-0.105, 0.042), ("smile", "calm"))


@toy
def squirrel() -> Model:
    red = fur("#d06236")
    b = sitter("squirrel", red, CREAM, head=(0.21, 0.185, 0.18), muzzle=(0.075, 0.052, 0.055), muzzle_mat=CREAM)
    m, c = b.m, b.c
    add_ears(b, "head", "pointed", red, CREAM, (0.115, 0.82, 0.03), (0.058, 0.15), tip=fur("#a8452a"), tilt=-6)
    add_tail(b, [(0, 0.08, -0.16), (0.05, 0.12, -0.36), (0.09, 0.5, -0.46), (0.11, 0.84, -0.4), (0.12, 0.9, -0.24)], [0.07, 0.13, 0.15, 0.13, 0.08], [red, red, fur("#e07a48"), red], steps=18)
    nut = m.bone("nut", (0, 0.3, 0.2), "body")
    m.solid(nut, clay("#c98a4a"), sphere((0.058, 0.07, 0.058), 14).moved((0, 0.29, 0.21)))
    m.solid(nut, clay("#7a4a2a"), sphere((0.066, 0.038, 0.066), 14).moved((0, 0.335, 0.21)), cylinder(0.01, 0.02, 0.004, 8).moved((0, 0.38, 0.21)))
    for s, t in LR:
        m.pose("a", **{f"arm{t}": dict(r=(-52, 0, s * -22), t=(0, -0.02, 0))})
    m.only("a", nut)
    nose(b, (0, 0.64, 0.22), (0.022, 0.016, 0.014))
    _asleep(b)
    m.pose("b", tail1=(4, 20, -16), tail2=(24, 0, 0))
    return b.face((0.088, 0.022, 0.036, 1.25, 8), (0.145, -0.05, 0.038, 20), (-0.085, 0.038), ("smile", "calm"))


@toy
def mouse() -> Model:
    brown = fur("#a2745a")
    b = sitter("mouse", brown, CREAM, head=(0.2, 0.18, 0.18), muzzle=(0.07, 0.055, 0.075), muzzle_mat=brown, muzzle_at=(0, -0.045, 0.165), plump=0.92)
    add_ears(b, "head", "round", brown, PINK, (0.19, 0.83, 0.01), (0.12, 0.12))
    add_tail(b, [(0, 0.06, -0.18), (0.2, 0.04, -0.24), (0.38, 0.05, -0.1), (0.42, 0.12, 0.06)], [0.026, 0.02, 0.012], PINK)
    nose(b, (0, 0.655, 0.24), (0.024, 0.019, 0.016), clay("#e8788a"))
    whiskers(b, (0.06, 0.62, 0.2), 0.11, Mat("#5a4038", rough=0.5))
    _asleep(b)
    return b.face((0.082, 0.02, 0.036, 1.25, 8), (0.135, -0.05, 0.036, 20), (-0.085, 0.036), ("smile", "calm"))


def _hedgehog(name: str, standing: bool) -> Build:
    spine, dark, cream = fur("#8a6248"), fur("#5f4234"), fur("#f8dfbb")
    if standing:
        b = stander(name, cream, None, muzzle=(0.065, 0.055, 0.085), muzzle_mat=cream, head=(0.19, 0.17, 0.165), head_y=0.6, body=(0.17, 0.19, 0.14))
    else:
        b = sitter(name, cream, None, muzzle=(0.065, 0.055, 0.085), muzzle_mat=cream, head=(0.19, 0.17, 0.165), plump=0.95)
    m, c = b.m, b.c
    y = 0.6 if standing else 0.67
    for bone, centre, size, count in (("head", (0, y + 0.01, -0.02), 0.2, 34), ("torso", (0, 0.3, -0.06), 0.22, 44)):
        coat = m.clay(k=0.015, detail=78, tris=4200, joint=0.004)
        coat.ball(bone, centre, (size * 0.98, size * 0.94, size * 0.8), spine)
        for i in range(count):
            v = 1 - (i + 0.5) * 2 / count
            a = i * 2.39996
            q = math.sqrt(1 - v * v)
            d = vec((math.cos(a) * q, v, math.sin(a) * q))
            if d[2] > 0.2 or (d[1] < -0.55):
                continue
            p = vec(centre) + d * size * 0.88
            coat.limb(bone, p, p + (d + vec((0, 0.18, -0.4))) * size * 0.42, 0.042, 0.008, spine if i % 2 else dark, k=0.012)
        coat.cut(lambda p, z=centre[2]: 0.075 + z - p[:, 2] + 0.02, 0.03)
    add_ears(b, "head", "round", cream, PINK, (0.15, y + 0.12, 0.07), (0.05, 0.05))
    nose(b, (0, y - 0.045, 0.24), (0.028, 0.022, 0.018))
    return b


@toy
def hedgehog() -> Model:
    b = _hedgehog("hedgehog", False)
    _asleep(b)
    return b.face((0.08, 0.02, 0.034, 1.25, 8), (0.13, -0.045, 0.036, 20), (-0.095, 0.038), ("smile", "calm"))


@toy
def owl() -> Model:
    brown, dark, cream, gold = fur("#a5714a"), fur("#7d5236"), fur("#fbe6c2"), gloss("#ffb52e")
    b = bird("owl", brown, None, wing=dark, beak=gold, beak_size=(0.034, 0.05, 0.045), feet=None, body=(0.265, 0.27, 0.225), body_at=(0, 0.3, 0), head=(0.265, 0.215, 0.21), head_at=(0, 0.66, 0.03), wing_size=(0.15, 0.36), yaw=16, k=0.09)
    m, c = b.m, b.c
    add_ears(b, "head", "pointed", dark, None, (0.175, 0.81, 0.04), (0.06, 0.13), tilt=-30)
    for s, t in LR:
        c.disc("head", (s * 0.108, 0.69, 0.2), 0.108, 0.03, 0.025, cream, rot=(84, 0, s * -20), k=0.015)
        for x in (-0.03, 0.0, 0.03):
            c.ball(f"leg{t}", (s * 0.1 + x, 0.028, 0.115), (0.02, 0.03, 0.055), gold, k=0.006)
    c.spot((0, 0.27, 0.19), (0.17, 0.2, 0.14), cream, on="torso")
    for row in range(4):  # Feathers on the tummy, in rows.
        for i in range(-2 + row // 2, 3 - row // 2):
            x = (i + (0.5 if row % 2 else 0)) * 0.066
            y = 0.4 - row * 0.066
            if abs(x) < 0.15:
                c.patch(lambda p, x=x, y=y: np.maximum(d_ball(p, (x, y, 0.22), (0.026, 0.026, 0.2)), p[:, 1] - y), clay("#dba874"), on="torso")
    m.pose("b", head=dict(t=(0, -0.045, 0.02), r=(12, 0, 6)), torso=dict(s=(1.06, 0.93, 1.04)), wingL=dict(r=(-8, 0, -4), t=(-0.02, -0.02, 0.03)), wingR=dict(r=(-8, 0, 4), t=(0.02, -0.02, 0.03)))
    return b.face(dict(x=0.105, y=0.035, r=0.056, tall=1.05, side=4), (0.21, -0.065, 0.04, 20), None, ("blank", "calm"))


@toy
def deer() -> Model:
    tan, cream, dark = fur("#c98a52"), fur("#ffeed6"), clay("#6a4030")
    b = quad("deer", tan, body=(0.15, 0.145, 0.22), high=0.43, leg=(0.085, 0.135, 0.047), head_at=(0, 0.8, 0.22), head=(0.155, 0.145, 0.145), neck=(0.095, 0.075), foot=dark, belly=cream, yaw=32)
    m, c = b.m, b.c
    c.ball("head", (0, 0.75, 0.35), (0.075, 0.06, 0.08), cream, k=0.04)
    for s, t in LR:
        ear = m.bone(f"ear{t}", (s * 0.13, 0.87, 0.18), "head")
        c.ball(ear, (s * 0.215, 0.905, 0.17), (0.105, 0.05, 0.026), tan, (0, 0, s * 24), k=0.025)
        c.spot((s * 0.22, 0.905, 0.195), (0.072, 0.028, 0.025), PINK, (0, 0, s * 24), on=ear)
        c.limb("head", (s * 0.05, 0.93, 0.18), (s * 0.06, 0.985, 0.17), 0.02, 0.014, dark, k=0.01)
        for i, (y, z) in enumerate(((0.52, 0.02), (0.5, -0.1), (0.44, -0.04), (0.45, -0.16), (0.53, -0.17), (0.43, 0.08))):
            c.spot((s * 0.13, y, z), (0.05, 0.02, 0.02), cream, on="torso")
    tail = m.bone("tail1", (0, 0.5, -0.2), "body")
    c.ball(tail, (0, 0.53, -0.23), (0.045, 0.06, 0.045), cream, (-20, 0, 0), k=0.02)
    nose(b, (0, 0.77, 0.42), (0.026, 0.02, 0.016))
    m.pose("b", body=dict(t=(0, -0.235, 0)), head=dict(t=(0, -0.16, 0.1), r=(16, 0, 14)), earL=(0, 0, -26), earR=(0, 0, 26))
    for s, t in LR:
        m.pose("b", **{f"legF{t}": dict(r=(-84, s * 8, 0), t=(0, -0.045, 0.02)), f"legB{t}": dict(r=(-80, s * 26, 0), t=(s * 0.03, -0.045, 0))})
    return b.face((0.088, 0.02, 0.036, 1.3, 20), (0.115, -0.045, 0.032, 32), (-0.085, 0.034), ("smile", "calm"))


@toy
def frog_sleepy() -> Model:
    from jungle import _frog

    b = _frog("frog-sleepy", clay("#3f9a55"), clay("#a9dba0"), clay("#2f8046"))
    m = b.m
    pad = m.clay(k=0.01, detail=70, tris=1200, joint=0.01)
    pad.disc("root", (0, 0.012, 0.03), 0.46, 0.016, 0.014, clay("#5fb85a"))
    pad.cut(lambda p: np.maximum(np.abs(p[:, 0] + (p[:, 2] - 0.05) * 0.9) - (p[:, 2] - 0.05) * 0.3, 0.12 - p[:, 2]), 0.01)
    lily = m.bone("lily", (-0.36, 0.03, 0.2))
    petals = m.clay(k=0.004, detail=56, tris=1300, joint=0.01)
    for i in range(10):
        a = i * 36
        tilt = 50 if i % 2 else 24
        petals.limb(lily, (-0.36, 0.035, 0.2), vec((-0.36, 0.035, 0.2)) + vec((math.sin(math.radians(a)) * math.cos(math.radians(tilt)), math.sin(math.radians(tilt)), math.cos(math.radians(a)) * math.cos(math.radians(tilt)))) * 0.11, 0.028, 0.012, clay("#ffb3cf" if i % 2 else "#ffd9e6"), k=0.004)
    petals.ball(lily, (-0.36, 0.06, 0.2), 0.026, clay("#ffd23f"))
    m.pose("a", body=dict(t=(0, 0.015, 0)))
    m.pose("b", body=dict(t=(0, 0.0, 0)), torso=dict(s=(1.08, 0.86, 1.08)), head=dict(t=(0, -0.07, 0.03), r=(8, 0, 7)))
    return b.face(dict(x=0.15, y=0.155, r=0.052, tall=1.12, side=6, white=1.3), (0.2, -0.045, 0.05, 16), (-0.06, 0.1), ("smile", "calm"))


@toy
def snail() -> Model:
    m = Model("snail", yaw=56)
    body = m.bone("body", (0, 0.1, 0))
    torso = m.bone("torso", (0, 0.1, 0), body)
    head = m.bone("head", (0, 0.2, 0.28), body)
    skin, shell, light = clay("#a8cf9a"), clay("#a469c8"), clay("#dcb2ee")
    c = m.clay(k=0.06)
    c.limb(torso, (0, 0.075, -0.4), (0, 0.095, 0.2), 0.05, 0.105, skin)
    c.tube([torso, head, head], [(0, 0.09, 0.15), (0, 0.13, 0.3), (0, 0.3, 0.36), (0, 0.42, 0.35)], [0.1, 0.105, 0.1, 0.12], skin, 12)
    c.ball(head, (0, 0.46, 0.35), (0.145, 0.135, 0.13), skin, k=0.05)
    c.cut(lambda p: p[:, 1] - 0.0, 0.01)
    for s, t in LR:
        stalk = m.bone(f"ear{t}", (s * 0.07, 0.56, 0.35), head)
        c.limb(stalk, (s * 0.07, 0.56, 0.35), (s * 0.11, 0.72, 0.35), 0.026, 0.02, skin, k=0.03)
        c.ball(stalk, (s * 0.115, 0.745, 0.355), 0.045, skin, k=0.01)
    spiral = m.clay(k=0.016, detail=104, tris=5200, joint=0.01)
    home = m.bone("shell", (0, 0.3, -0.08), body)
    turns = [(0, 0.36 + math.cos(a) * r, -0.08 - math.sin(a) * r) for a, r in ((t * 2 * math.pi * 2.3, 0.02 + 0.2 * (t**0.9)) for t in np.linspace(0, 1, 30))]
    spiral.tube(home, turns, [0.075, 0.1, 0.13, 0.15], [shell, light] * 9, 46)
    m.pose("b", head=dict(t=(0, -0.2, 0.09), r=(28, 0, 0)), earL=(30, 0, -34), earR=(30, 0, 34))
    return Build(m, c, (0, 0.46, 0.35)).face((0.055, 0.02, 0.028, 1.25, 16), (0.1, -0.04, 0.03, 30), (-0.05, 0.042), ("smile", "calm"))


@toy
def moon() -> Model:
    m = Model("moon", yaw=0)
    body = m.bone("body", (0, 0.5, 0))
    head = m.bone("head", (0, 0.5, 0), body)
    m.traits["floats"] = 1
    pale, crater, cloud = Mat("#fff0b8", rough=0.7, glow=0.34, fuzz=0.6), Mat("#ecd48c", rough=0.7, glow=0.22, fuzz=0.5), Mat("#dfe8ff", rough=0.9, glow=0.12, fuzz=1.0)
    c = m.clay(k=0.04, detail=96)
    c.ball(head, (0, 0.52, 0), 0.34, pale)
    for x, y, r in ((0.17, 0.72, 0.05), (-0.2, 0.68, 0.065), (0.02, 0.8, 0.036), (-0.24, 0.4, 0.04), (0.26, 0.5, 0.034), (0.1, 0.27, 0.05)):
        z = math.sqrt(max(0, 0.34**2 - x * x - (y - 0.52) ** 2))
        c.cut(lambda p, at=(x * 1.12, 0.52 + (y - 0.52) * 1.12, z * 1.12), r=r: d_ball(p, at, r * 1.15), 0.03)
        c.spot((x, y, z), r * 1.05, crater)
    puff = m.clay(k=0.018, detail=84, tris=2600, joint=0.01)
    for i, (x, y, z, r) in enumerate(((-0.34, 0.2, 0.08, 0.13), (-0.19, 0.16, 0.18, 0.125), (0.0, 0.13, 0.21, 0.115), (0.18, 0.15, 0.18, 0.125), (0.35, 0.2, 0.08, 0.135), (-0.47, 0.17, 0.02, 0.085), (0.48, 0.17, 0.02, 0.085))):
        puff.ball(body, (x, y, z), (r * 1.1, r, r), cloud)
    cap = m.bone("cap", (0, 0.78, 0), head)
    violet, trim = fur("#7a5fd0"), fur("#fff6df")
    hat = m.clay(k=0.02, detail=72, tris=2000, joint=0.03)
    t2 = m.bone("tail2", (0.2, 0.95, 0.02), cap)
    hat.tube([cap, cap, t2], [(-0.04, 0.72, 0.0), (0.04, 0.9, 0.0), (0.2, 0.97, 0.03), (0.35, 0.84, 0.07), (0.38, 0.72, 0.09)], [0.235, 0.15, 0.09, 0.05, 0.03], violet, 18)
    hat.ring(cap, (-0.05, 0.71, 0.0), 0.215, 0.04, trim, rot=(4, 0, 14), k=0.01)
    hat.ball(t2, (0.385, 0.68, 0.095), 0.055, trim, k=0.01)
    for x, y, z in ((-0.06, 0.84, 0.19), (0.1, 0.92, 0.13), (0.03, 0.78, 0.23)):
        hat.patch(lambda p, x=x, y=y: d_outline(p[:, :2] - vec((x, y)), star(5, 0.036, 0.016)) + np.where(p[:, 2] > 0, 0, 1), Mat("#ffe08a", rough=0.5, glow=0.5), on=cap)
    m.only("b", cap)
    m.pose("b", head=(0, 0, -6))
    return Build(m, c, (0, 0.52, 0)).face((0.12, 0.02, 0.043, 1.25, 6), (0.2, -0.065, 0.05, 14), (-0.09, 0.07), ("smile", "sleep"))
