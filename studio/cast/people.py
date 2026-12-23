"""Shepherds, bakers, firefighters and an astronaut."""
from kinds import *  # noqa: F403
from workshop import toy

STRAW = Mat("#e9b95a", rough=0.85, fuzz=0.6)


def _straw_hat(m: Model, ribbon: Mat, tilt: float = -8) -> None:
    h = m.clay(k=0.03, detail=72, tris=2000, joint=0.01)
    h.disc("head", (0, 0.84, -0.01), 0.33, 0.018, 0.016, STRAW, rot=(tilt, 0, 0))
    h.ball("head", (0, 0.86, -0.02), (0.185, 0.13, 0.17), STRAW)
    h.cut(lambda p: d_ball(p, (0, 0.66, 0.02), (0.2, 0.2, 0.18)), 0.01)
    h.patch(lambda p: np.maximum(np.abs(p[:, 1] - 0.885 + p[:, 2] * -0.12) - 0.022, np.hypot(p[:, 0], p[:, 2]) - 0.2), ribbon)


def _crook(m: Model, bone: str, x: float, z: float, tall: float = 0.86) -> None:
    m.solid(bone, clay("#a5673a"), rod([(x, 0.0, z), (x, tall * 0.55, z), (x, tall * 0.86, z), (x + 0.045, tall, z), (x + 0.12, tall * 0.96, z), (x + 0.12, tall * 0.85, z)], 0.019, 8, 26))


FACE = dict(eyes=(0.082, 0.005, 0.031, 1.3, 6), cheeks=(0.13, -0.06, 0.036, 16), mouth=(-0.085, 0.048))


def _shepherd(name: str) -> Build:
    b = person(name, hair="#5b3422", top=clay("#3f7fd0"), sleeve=clay("#fff3dc"), legs=clay("#8a5a3a"), shoes=clay("#7a4a2e"), style="curly", hat=0.84)
    m, c = b.m, b.c
    _straw_hat(m, clay("#2f63b0"))
    c.patch(lambda p: np.abs(p[:, 1] - 0.255) - 0.018, clay("#7a4a2e"), on="torso")
    return b


@toy
def shepherd() -> Model:
    b = _shepherd("shepherd")
    m = b.m
    crook = m.bone("crook", (-0.27, 0.27, 0.06))
    _crook(m, crook, -0.27, 0.06)
    m.pose("a", armR=(-14, 0, -12), head=(6, 0, -8), armL=dict(r=(-60, 0, 28)))
    m.pose("b", armL=(0, 0, 92), armR=(0, 0, -92), head=(-14, 0, 6))
    return b.face(FACE["eyes"], FACE["cheeks"], FACE["mouth"], ("smile", "yawn"))


@toy
def shepherd_shout() -> Model:
    b = _shepherd("shepherd-shout")
    b.m.pose("a", armL=(-104, 0, -46), armR=(-104, 0, 46), head=(-8, 0, 0))
    b.m.pose("b", armL=(-30, 0, 70), armR=(0, 0, -92), head=(-10, 0, 8), legR=(-26, 0, 0))
    return b.face(FACE["eyes"], FACE["cheeks"], (-0.085, 0.06), ("ooh", "happy"))


@toy
def shepherd_scared() -> Model:
    b = _shepherd("shepherd-scared")
    m = b.m
    crook = m.bone("crook", (-0.27, 0.27, 0.06))
    _crook(m, crook, -0.27, 0.06)
    m.pose("a", armR=(-14, 0, -12), armL=(-80, 0, -40), body=(6, 0, 0))
    m.pose("b", armL=(0, 0, 88), armR=(0, 0, -88), crook=dict(r=(0, 0, 70), t=(-0.12, -0.24, 0.02)), head=(-6, 0, 0))
    return b.face(FACE["eyes"], FACE["cheeks"], (-0.085, 0.056), ("worried", "cry"))


@toy
def shepherd_sorry() -> Model:
    b = _shepherd("shepherd-sorry")
    m = b.m
    _crook(m, m.bone("crook", (-0.29, 0.27, 0.04)), -0.29, 0.04)
    lamb = m.bone("lamb", (0.02, 0.33, 0.17), "body")
    wool, face = fur("#fffaf0"), clay("#fbe3d2")
    c = m.clay(k=0.012, detail=64, tris=1900, joint=0.01)
    for i in range(18):
        y = 1 - (i + 0.5) / 9
        a, q = i * 2.4, math.sqrt(max(0, 1 - y * y))
        c.ball(lamb, (0.0 + math.cos(a) * q * 0.1, 0.32 + y * 0.065, 0.18 + math.sin(a) * q * 0.06), 0.036, wool)
    c.ball(lamb, (0, 0.32, 0.18), (0.1, 0.07, 0.065), wool)
    c.ball(lamb, (0.115, 0.4, 0.21), (0.06, 0.06, 0.055), face, k=0.02)
    for x, y in ((0.08, 0.455), (0.115, 0.468), (0.15, 0.455)):
        c.ball(lamb, (x, y, 0.2), 0.03, wool)
    for s in (-1, 1):
        c.ball(lamb, (0.115 + s * 0.065, 0.41, 0.195), (0.034, 0.017, 0.015), face, (0, 0, s * -20))
        m.solid(lamb, INK, sphere((0.0095, 0.012, 0.006), 8).moved((0.115 + s * 0.024, 0.405, 0.262)))
    m.only("b", lamb)
    m.pose("a", head=(20, 0, 0), armL=(-52, 0, -54), armR=(-52, 0, 54))
    m.pose("b", armL=(-66, 0, -46), armR=(-66, 0, 46), head=(6, 0, -8))
    return b.face(FACE["eyes"], FACE["cheeks"], FACE["mouth"], ("sad", "glad"))


@toy
def baker() -> Model:
    white = clay("#fffaf0")
    b = person("baker", hair="#6a3c28", top=clay("#f4727a"), legs=clay("#f4727a"), shoes=clay("#e2504a"), style="bun", long_coat=True)
    m, c = b.m, b.c
    c.patch(lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 0.085 - (0.42 - p[:, 1]) * 0.25, p[:, 1] - 0.42), -p[:, 2]), white, on="torso")
    hat = m.clay(k=0.05, detail=64, tris=1900, joint=0.01)
    hat.disc("head", (0, 0.88, 0.0), 0.15, 0.055, 0.02, white, rot=(-6, 0, 0))
    for i in range(6):
        a = i * math.pi / 3
        hat.ball("head", (math.sin(a) * 0.095, 0.995, -0.01 + math.cos(a) * 0.09), 0.095, white, k=0.03)
    pin = m.bone("pin", (0.25, 0.26, 0.05), "armL")
    m.solid(pin, clay("#d9a066"), cylinder(0.038, 0.12, 0.015, 14).moved((0.26, 0.27, 0.08)), cylinder(0.016, 0.18, 0.012, 10).moved((0.26, 0.27, 0.08)))
    m.pose("a", body=(8, 0, 0), armL=(-60, 0, 8), armR=(40, 0, 0), legL=(-30, 0, 0), legR=(26, 0, 0), head=(-6, 0, 0))
    m.pose("b", armL=dict(r=(-10, 0, -34), t=(0.05, 0.0, 0)), armR=dict(r=(-10, 0, 34), t=(-0.05, 0, 0)), head=(4, 0, 0))
    m.only("a", pin)
    return b.face(FACE["eyes"], FACE["cheeks"], FACE["mouth"], ("smile", "cross"))


@toy
def farmer() -> Model:
    red, denim, green, beard = clay("#d9563f"), clay("#3d5f9a"), clay("#3f7f4a"), fur("#a5a0a0")
    b = person("farmer", hair="#a5a0a0", top=red, legs=denim, shoes=clay("#4f8f4a"), style="short", hat=0.83)
    m, c = b.m, b.c
    c.patch(lambda p: p[:, 1] - 0.27, denim, on="torso")
    c.patch(lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 0.075, p[:, 1] - 0.36), -p[:, 2]), denim, on="torso")
    for s in (-1, 1):
        c.patch(lambda p, s=s: np.abs(p[:, 0] - s * 0.066) - 0.018, denim, on="torso")
    whiskers_ = m.clay(k=0.03, detail=56, tris=1500, joint=0.01)
    for i in range(9):
        a = math.radians(-76 + i * 19)
        whiskers_.ball("head", (math.sin(a) * 0.165, 0.565 - math.cos(a) * 0.035, 0.03 + math.cos(a) * 0.13), (0.06, 0.082, 0.055), beard)
    whiskers_.ball("head", (0.05, 0.628, 0.198), (0.056, 0.024, 0.024), beard, (0, 0, -14), k=0.01)
    whiskers_.ball("head", (-0.05, 0.628, 0.198), (0.056, 0.024, 0.024), beard, (0, 0, 14), k=0.01)
    hat = m.clay(k=0.025, detail=64, tris=1700, joint=0.01)
    hat.disc("head", (0, 0.83, 0.0), 0.275, 0.018, 0.016, green, rot=(-8, 0, 0))
    hat.limb("head", (0, 0.86, -0.01), (0, 0.95, -0.02), 0.175, 0.13, green)
    hat.patch(lambda p: np.maximum(np.abs(p[:, 1] - 0.88) - 0.022, np.hypot(p[:, 0], p[:, 2]) - 0.21), clay("#2f5f38"))
    broom = m.bone("broom", (-0.24, 0.26, 0.05), "root")
    m.solid(broom, clay("#c98f52"), rod([(-0.3, 0.12, 0.1), (-0.24, 0.92, 0.02)], 0.017, 8, 2))
    m.solid(broom, STRAW, cylinder(0.085, 0.09, 0.02, 14, top=0.04).moved((-0.31, 0.085, 0.11), (6, 0, -5)))
    m.pose("a", armR=(-24, 0, -10), armL=(20, 0, 10), legL=(-20, 0, 0), legR=(18, 0, 0))
    m.pose("b", armL=dict(r=(-96, 0, -26), t=(0, 0.06, 0.04)), head=(-4, 24, 0), armR=(-24, 0, -10))
    return b.face(FACE["eyes"], (0.125, -0.035, 0.034, 16), None, ("blank", "blank"))


def _traveller(name: str, coat: bool = True) -> Build:
    red, shirt, gold = clay("#cf3b34"), clay("#fffaf0"), fur("#ffc93a")
    b = person(name, hair="#7a4a2e", top=red if coat else shirt, legs=clay("#3f4a66"), shoes=clay("#6a4030"), style="short", long_coat=coat)
    m, c = b.m, b.c
    if coat:
        c.patch(lambda p: np.maximum(np.abs(p[:, 0]) - 0.005, -p[:, 2]), clay("#9f2a26"), on="torso")
        for y in (0.22, 0.29, 0.36):
            p, n = c.hit((0.03, y, 1), (0, 0, -1))
            m.solid("torso", GOLD, sphere((0.013, 0.013, 0.008), 8).moved(p, facing(n)))
    scarf = m.clay(k=0.02, detail=56, tris=1000, joint=0.02)
    scarf.ring("body", (0, 0.487, 0.01), 0.1, 0.044, gold, rot=(6, 0, 0))
    tail = m.bone("tail2", (0.06, 0.48, 0.1), "body")
    scarf.box(tail, (0.066, 0.39, 0.125), (0.04, 0.095, 0.02), 0.018, gold, rot=(-6, 0, 4))
    lip = m.clay(k=0.012, detail=36, tris=420, joint=0.01)
    for s in (-1, 1):
        lip.ball("head", (s * 0.036, 0.637, 0.2), (0.042, 0.019, 0.02), fur("#5b3422"), (0, 0, s * -12))
    return b


MAN = dict(eyes=(0.082, 0.015, 0.031, 1.3, 6), cheeks=(0.13, -0.045, 0.036, 16), mouth=(-0.105, 0.036))


@toy
def traveller() -> Model:
    b = _traveller("traveller")
    m = b.m
    m.pose("a", armL=(-24, 0, 0), armR=(24, 0, 0), legL=(22, 0, 0), legR=(-22, 0, 0))
    m.pose("b", armL=(0, 0, 92), armR=(16, 0, 0), legL=(-18, 0, 0), legR=(18, 0, 0), head=(-6, 0, -6))
    m.traits["walks"] = 1
    return b.face(MAN["eyes"], MAN["cheeks"], MAN["mouth"], ("smile", "happy"))


@toy
def traveller_cold() -> Model:
    b = _traveller("traveller-cold")
    m = b.m
    m.pose("a", armL=(-84, 0, -52), armR=(-84, 0, 52), head=(10, 0, 0), body=(4, 0, -3))
    m.pose("b", armL=(-62, 0, -70), armR=(-62, 0, 70), head=(18, -14, 0), body=(8, 0, -10), tail2=(-50, 0, 70))
    m.traits["shivers"] = 1
    return b.face(MAN["eyes"], MAN["cheeks"], MAN["mouth"], ("worried", "sleep"))


@toy
def traveller_warm() -> Model:
    b = _traveller("traveller-warm", coat=False)
    m = b.m
    red = clay("#cf3b34")
    on = m.clay(k=0.03, detail=72, tris=2400, joint=0.012)
    worn = m.bone("coat", (0, 0.3, 0), "body")
    on.limb(worn, (0, 0.25, 0), (0, 0.41, 0), 0.152, 0.118, red)
    on.disc(worn, (0, 0.21, 0), 0.17, 0.075, 0.05, red, k=0.05)
    on.cut(lambda p: d_ball(p, (0, 0.52, 0.02), 0.1), 0.02)
    for s, t in LR:
        sl = m.bone(f"cuff{t}", (s * 0.115, 0.415, 0), f"arm{t}")
        sleeve = m.clay(k=0.02, detail=36, tris=420, joint=0.01)
        sleeve.limb(sl, (s * 0.115, 0.415, 0), (s * 0.215, 0.29, 0.03), 0.055, 0.058, red)
        m.only("a", sl)
    m.only("a", worn)
    held = m.bone("held", (0.24, 0.26, 0.05), "armL")
    drape = m.clay(k=0.03, detail=48, tris=800, joint=0.01)
    for i in range(5):  # A bundle of folds.
        drape.limb(held, (0.19 + i * 0.024, 0.3, 0.05), (0.165 + i * 0.036, 0.08 + 0.02 * (i % 2), 0.05 + 0.02 * (i % 2)), 0.034, 0.042, red if i % 2 else clay("#b8322c"), k=0.012)
    m.only("b", held)
    m.pose("a", armR=dict(r=(-100, 0, 20), t=(0, 0.06, 0.04)), armL=(-10, 0, -20))
    m.pose("b", armL=(-34, 0, 14), armR=(0, 0, -84), head=(-8, 0, 6))
    return b.face(MAN["eyes"], MAN["cheeks"], MAN["mouth"], ("smile", "laugh"))


@toy
def gardener() -> Model:
    b, m = _gardener("gardener")
    can = m.bone("can", (0.24, 0.27, 0.07), "armL")
    gold = shiny("#f2b632")
    m.solid(can, gold, cylinder(0.078, 0.07, 0.015, 20).moved((0.25, 0.21, 0.13)), rod([(0.29, 0.18, 0.18), (0.33, 0.26, 0.24), (0.36, 0.31, 0.28)], [0.024, 0.018], 8, 6), cylinder(0.04, 0.012, 0.006, 14).moved((0.366, 0.32, 0.29), (52, 34, 0)), rod([(0.2, 0.17, 0.07), (0.17, 0.24, 0.03), (0.22, 0.29, 0.1)], 0.012, 7, 8), rod([(0.19, 0.27, 0.1), (0.25, 0.345, 0.12), (0.31, 0.27, 0.16)], 0.012, 7, 10))
    pour = m.bone("pour", (0.36, 0.3, 0.3), "root")
    for i in range(5):
        x = 0.4 + i * 0.02
        m.solid(pour, WATER, rod([(0.38, 0.34, 0.3), (x + 0.03, 0.29, 0.33 + i * 0.012), (x + 0.07, 0.03, 0.36 + i * 0.02)], [0.011, 0.014], 7, 8))
    drops(m, pour, [(0.5, 0.08, 0.4), (0.42, 0.06, 0.45), (0.55, 0.04, 0.36)], 0.018, WATER)
    m.only("b", pour)
    m.pose("a", armL=(-30, 0, -6), armR=(-46, 0, 34))
    m.pose("b", armL=(-54, 0, 14), can=(26, 0, -10), armR=(-60, 0, 30), head=(6, 0, -5))
    return b.face(FACE["eyes"], FACE["cheeks"], FACE["mouth"], ("smile", "ooh"))


def _gardener(name: str) -> tuple[Build, Model]:
    green = clay("#4f9d4a")
    b = person(name, skin="#e8b48a", hair="#2e2428", top=clay("#fffaf0"), legs=green, shoes=shiny("#e23b34"), style="plaits")
    c = b.c
    c.patch(lambda p: p[:, 1] - 0.27, green, on="torso")
    c.patch(lambda p: np.maximum(np.maximum(np.abs(p[:, 0]) - 0.07, p[:, 1] - 0.36), -p[:, 2]), green, on="torso")
    for s in (-1, 1):
        c.patch(lambda p, s=s: np.abs(p[:, 0] - s * 0.06) - 0.017, green, on="torso")
        c.patch(lambda p: p[:, 1] - 0.115, shiny("#e23b34"), on=("legL", "legR"))
    return b, b.m


@toy
def gardener_seeds() -> Model:
    b, m = _gardener("gardener-seeds")
    seed, dark = clay("#4a3a36"), clay("#e8d8b8")
    heap, air = m.bone("heap", (0, 0.3, 0.22), "body"), m.bone("spinseeds", (0, 0.85, 0.05), "body")
    for i in range(11):
        r, a = 0.026 * math.sqrt(i), i * 2.4
        m.solid(heap, dark if i % 3 == 0 else seed, sphere((0.016, 0.028, 0.011), 8).moved((math.sin(a) * r, 0.315 - r * 0.1, 0.235 + math.cos(a) * r), (70, i * 40, 0)))
    for i in range(16):
        a, r = i * 2.4, 0.26 + 0.05 * (i % 3)
        m.solid(air, dark if i % 3 == 0 else seed, sphere((0.017, 0.03, 0.012), 8).moved((math.sin(a) * r, 0.8 + 0.06 * (i % 5), math.cos(a) * r * 0.7), (i * 50, i * 30, 0)))
    m.only("a", heap)
    m.only("b", air)
    m.traits["spinseeds"] = "y"
    m.pose("a", armL=(-66, 0, -50), armR=(-66, 0, 50), head=(6, 0, 0))
    m.pose("b", armL=(0, 0, 92), armR=(0, 0, -92), head=(-10, 0, 6))
    return b.face(FACE["eyes"], FACE["cheeks"], (-0.085, 0.056), ("smile", "happy"))


# --- firefighters --------------------------------------------------------------------------------

YELLOW, NAVY, STRIPE = clay("#f6bf2e"), clay("#33406a"), Mat("#e9f3f2", rough=0.3, glow=0.12)


def _firefighter(name: str, suit: Mat, trim: Mat, helmet: bool = True, hair: str = "#6a3c28", style: str = "bun") -> Build:
    b = person(name, hair=hair, top=suit, legs=suit, shoes=clay("#3a3640"), hands=trim, style=style, long_coat=True, hat=0.8 if helmet else None)
    m, c = b.m, b.c
    c.patch(lambda p: np.abs(p[:, 1] - 0.3) - 0.017, STRIPE, on="torso")
    c.patch(lambda p: np.abs(p[:, 1] - 0.205) - 0.013, STRIPE, on="torso")
    for s, t in LR:
        far = vec((s * 0.19, 0.325, 0.022))
        way = vec((s * 0.1, -0.125, 0.03)) / 0.163
        c.patch(lambda p, far=far, way=way: np.abs((p - far) @ way) - 0.013, STRIPE, on=f"arm{t}")
        c.patch(lambda p: np.abs(p[:, 1] - 0.12) - 0.012, STRIPE, on=f"leg{t}")
    if helmet:
        gold = shiny("#ffc93a")
        h = m.clay(k=0.025, detail=68, tris=2000, joint=0.01)
        h.ball("head", (0, 0.79, 0.0), (0.225, 0.175, 0.215), gold)
        h.disc("head", (0, 0.785, -0.015), 0.27, 0.018, 0.016, gold, rot=(8, 0, 0))
        h.limb("head", (0, 0.955, 0.13), (0, 0.96, -0.14), 0.026, 0.022, gold, k=0.03)
        h.cut(lambda p: p[:, 1] - 0.765 + p[:, 2] * 0.12, 0.004)
        h.cut(lambda p: d_ball(p, (0, 0.66, 0.05), (0.19, 0.185, 0.2)), 0.004)
        m.solid("head", NAVY, sphere((0.052, 0.062, 0.02), 6).moved((0, 0.875, 0.185), (-32, 0, 0)))
        m.solid("head", shiny("#ff7a2e"), sphere((0.022, 0.034, 0.014), 10).moved((0, 0.878, 0.2), (-32, 0, 0)))
    return b


@toy
def firefighter_pole() -> Model:
    b = _firefighter("firefighter-pole", YELLOW, NAVY, helmet=False)
    m = b.m
    pole = m.bone("pole", (0, 0.5, 0.17))
    m.solid(pole, GOLD, cylinder(0.026, 0.62, 0.01, 16).moved((-0.19, 0.6, 0.09)))
    m.only("a", pole)
    m.pose("a", body=dict(t=(0.06, 0.14, 0), r=(0, 0, 10)), armR=(-40, 0, -64), armL=(-80, 0, -84), legL=(-58, 0, -22), legR=(-34, 0, -16), head=(0, 0, -6))
    m.pose("b", armL=(-104, 0, -10), armR=(0, 0, 26), head=(-4, 0, 0))
    return b.face(FACE["eyes"], FACE["cheeks"], FACE["mouth"], ("happy", "smile"))


@toy
def firefighter_climb() -> Model:
    b = _firefighter("firefighter-climb", YELLOW, NAVY, hair="#4a2e24", style="short")
    m = b.m
    beard = m.clay(k=0.03, detail=48, tris=900, joint=0.01)
    for i in range(7):
        a = math.radians(-72 + i * 24)
        beard.ball("head", (math.sin(a) * 0.17, 0.575 - math.cos(a) * 0.015, 0.03 + math.cos(a) * 0.135), (0.055, 0.055, 0.045), fur("#4a2e24"))
    ladder = m.bone("ladder", (0, 0.3, -0.1), "root")
    for s in (-1, 1):
        m.solid(ladder, STEEL, block((0.02, 0.52, 0.02), 0.006).moved((s * 0.17, 0.46, -0.13), (-12, 0, 0)))
    for i in range(6):
        y = 0.06 + i * 0.165
        m.solid(ladder, STEEL, cylinder(0.016, 0.165, 0.004, 10, "x").moved((0, y, -0.13 - (y - 0.46) * 0.21)))
    m.pose("a", body=dict(t=(0, 0.17, 0.03)), armL=(20, 0, 34), armR=(20, 0, -34))
    m.pose("b", body=dict(t=(0, 0.21, 0.03)), armL=(0, 0, 92), armR=(20, 0, -34), legL=(-34, 0, 0), head=(-8, 0, -8))
    return b.face(FACE["eyes"], FACE["cheeks"], (-0.085, 0.045), ("smile", "happy"))


@toy
def firefighter_hose() -> Model:
    b = _firefighter("firefighter-hose", clay("#d8402f"), YELLOW, style="plaits")
    m = b.m
    hose = m.bone("hose", (0.1, 0.3, 0.2), "body")
    m.solid(hose, clay("#3a3640"), rod([(-0.42, 0.03, -0.08), (-0.3, 0.05, 0.12), (-0.14, 0.24, 0.16), (0.1, 0.33, 0.19), (0.27, 0.36, 0.22)], 0.032, 9, 20))
    m.solid(hose, GOLD, cylinder(0.034, 0.07, 0.01, 16, top=0.022).moved((0.34, 0.375, 0.235), (0, 0, -78)), cylinder(0.043, 0.014, 0.006, 16).moved((0.27, 0.36, 0.222), (0, 0, -78)))
    spray = m.bone("spray", (0.4, 0.4, 0.24), "body")
    for i in range(7):
        a = (i - 3) * 0.075
        m.solid(spray, WATER, rod([(0.41, 0.39, 0.24), (0.62, 0.5 + a * 0.7, 0.26 + math.sin(i * 2) * 0.04), (0.85, 0.5 + a * 1.5, 0.28 + math.sin(i * 2) * 0.08), (1.02, 0.36 + a * 2, 0.3 + math.sin(i * 2) * 0.1)], [0.014, 0.026, 0.024, 0.01], 7, 10))
    drops(m, spray, [(1.05, 0.44, 0.34), (0.96, 0.66, 0.24), (1.1, 0.28, 0.3), (0.98, 0.24, 0.38)], 0.026, WATER)
    m.only("b", spray)
    m.pose("a", armL=(-62, 0, 16), armR=(-58, 0, 40), legL=(-12, 0, 6), legR=(12, 0, -6))
    m.pose("b", armL=(-66, 0, 20), armR=(-60, 0, 40), body=(-6, 0, 4), legL=(-16, 0, 8), legR=(20, 0, -6))
    m.yaw = 6
    return b.face(FACE["eyes"], FACE["cheeks"], FACE["mouth"], ("smile", "happy"))


# --- the astronaut -------------------------------------------------------------------------------


def _astronaut(name: str, helmet: str) -> Build:
    white, orange, grey = clay("#f7f5f0"), clay("#ff7f3a"), clay("#a7b0c0")
    b = person(name, hair="#3a2420", top=white, legs=white, shoes=orange, hands=grey, style="plaits")
    m, c = b.m, b.c
    for s, t in LR:
        far, way = vec((s * 0.185, 0.33, 0.02)), vec((s * 0.1, -0.125, 0.03)) / 0.163
        c.patch(lambda p, far=far, way=way: np.abs((p - far) @ way) - 0.014, orange, on=f"arm{t}")
        c.patch(lambda p: np.abs(p[:, 1] - 0.13) - 0.014, orange, on=f"leg{t}")
    suit = m.clay(k=0.02, detail=56, tris=1500, joint=0.01)
    suit.ring("body", (0, 0.49, 0.01), 0.12, 0.042, orange, rot=(4, 0, 0))
    suit.box("body", (0, 0.36, -0.14), (0.115, 0.13, 0.06), 0.03, grey)
    suit.box("body", (0, 0.335, 0.115), (0.075, 0.05, 0.028), 0.016, grey)
    for i, hexed in enumerate(("#e8304a", "#ffd23f", "#46b0f0")):
        m.solid("body", Mat(hexed, rough=0.2, glow=0.4), sphere((0.013, 0.013, 0.009), 10).moved((-0.04 + i * 0.04, 0.345, 0.144)))
    hat = m.bone("helmet", (0, 0.7, 0), "head")
    shell = m.clay(k=0.02, detail=76, tris=2600, joint=0.01)
    shell.ball(hat, (0, 0.71, 0.0), (0.27, 0.265, 0.25), Mat("#f7f5f0", rough=0.25, fuzz=0.1))
    shell.cut(lambda p: d_ball(p, (0, 0.7, 0.0), (0.243, 0.24, 0.225)), 0.004)
    shell.cut(lambda p: d_ball(p, (0, 0.675, 0.21), (0.205, 0.175, 0.2)), 0.012)
    shell.cut(lambda p: p[:, 1] - 0.5, 0.01)
    shell.patch(lambda p: d_ball(p, (0, 0.675, 0.21), (0.225, 0.195, 0.22)), orange)
    for s in (-1, 1):
        shell.disc(hat, (s * 0.262, 0.7, 0.0), 0.06, 0.026, 0.014, orange, rot=(0, 0, 90))
    if helmet == "b":
        m.only("b", hat)
        spare = m.bone("spare", (0.26, 0.24, 0.1), "armL")
        g = m.clay(k=0.02, detail=56, tris=1500, joint=0.01)
        g.ball(spare, (0.28, 0.24, 0.13), 0.13, Mat("#f7f5f0", rough=0.25, fuzz=0.1))
        g.spot((0.3, 0.24, 0.24), (0.1, 0.085, 0.1), Mat("#5a7fc0", rough=0.06, glow=0.1))
        m.only("a", spare)
    return b


@toy
def astronaut() -> Model:
    b = _astronaut("astronaut", "b")
    b.m.pose("a", armL=(-20, 0, 8))
    b.m.pose("b", armL=(-50, 0, 58), armR=(-50, 0, -58), head=(-4, 0, 6))
    return b.face(FACE["eyes"], FACE["cheeks"], FACE["mouth"], ("smile", "happy"))


@toy
def astronaut_bounce() -> Model:
    b = _astronaut("astronaut-bounce", "both")
    m = b.m
    flag = m.bone("flag", (0.24, 0.27, 0.05), "armL")
    m.solid(flag, STEEL, rod([(0.25, 0.16, 0.06), (0.25, 0.72, 0.06)], 0.011, 8, 2))
    g = m.clay(k=0.01, detail=40, tris=420, joint=0.01)
    g.box(flag, (0.34, 0.65, 0.06), (0.09, 0.06, 0.012), 0.01, clay("#ff7f3a"), rot=(0, -8, 0))
    m.pose("a", armL=(-18, 0, 6))
    m.pose("b", armL=(0, 0, 70), armR=(0, 0, -92), legL=(-48, 0, 8), legR=(30, 0, -6), head=(-8, 0, 6), flag=(0, 0, -50))
    return b.face(FACE["eyes"], FACE["cheeks"], (-0.085, 0.056), ("smile", "happy"))
